"""python render.py scripts/<id>.json  ->  out/<id>/ (reel, cover, caption, QC report...)"""
import hashlib, json, multiprocessing, math, os, random, re, shutil, subprocess, sys, zipfile
from pathlib import Path
import numpy as np, soundfile as sf
from PIL import Image, ImageChops, ImageDraw
from reel import audio as A
from reel import look as L
from reel.art import CW, CH, AMBER, INK, font, noise
from reel.scenes import SCENES

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).parent
BRAND = "THE LANTERN FILES"
CAP_Y, CAP_W = 1370, 860                      # inside Reels safe area
VIDEO_VERSION = 4          # bump when frame-drawing code in this file changes (invalidates cached shots)
MAX_CUES = 8               # story cues per video, house limit (also at most one per three lines)
MAX_BEDS = 12
CAMERAS = {  # (zoom0, zoom1, x0, x1, y0, y1): zoom 1 = whole canvas
    "in": (1.02, 1.14, .5, .5, .5, .5), "out": (1.16, 1.02, .5, .5, .5, .5),
    "left": (1.11, 1.11, .72, .28, .5, .5), "right": (1.11, 1.11, .28, .72, .5, .5),
    "close": (1.28, 1.38, .5, .5, .46, .46), "rise": (1.12, 1.12, .5, .5, .7, .35)}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(f"{cmd[0]} failed:\n{r.stderr[-2000:]}")
    return r.stderr + r.stdout

# ---------- script checks ----------
def cue_limit(data):
    return min(MAX_CUES, max(2, len(data["lines"]) // 3))

def check_script(path, data):
    missing = [k for k in ("topic", "category", "hook_type", "hook_text", "cover_title", "caption",
                           "hashtags", "sources", "lines") if not data.get(k)]
    if missing: raise ValueError(f"script is missing: {missing}")
    if data.get("status", "checked") not in ("draft", "checked", "rejected", "posted"):
        raise ValueError('status must be "draft", "checked", "rejected" or "posted"')
    if len(data["caption"]) > 125:
        raise ValueError(f"caption is {len(data['caption'])} characters; keep it to 125 or fewer (one or two short lines)")
    if data.get("ambience", "none") not in A.BEDS: raise ValueError(f"ambience must be one of {list(A.BEDS)}")
    if L.is_art(data): L.check(ROOT, Path(path).stem, data)
    cues = 0
    for i, line in enumerate(data["lines"], 1):
        for s in line["shots"]:
            if not L.is_art(data) and s["scene"] not in SCENES: raise ValueError(f"unknown scene {s['scene']}")
            if "sfx" in s:
                raise ValueError(f"line {i}: per-shot 'sfx' is retired; use the line's 'ambience' and an optional 'cue'")
            if s.get("ambience", "none") not in A.BEDS: raise ValueError(f"line {i}: unknown ambience {s['ambience']}")
        if line.get("ambience", "none") not in A.BEDS: raise ValueError(f"line {i}: unknown ambience {line['ambience']}")
        if not re.fullmatch(r"(\[[a-z ]{2,24}\]\s*)*", line.get("direction", "")):
            raise ValueError(f'line {i}: "direction" must be audio tags only, e.g. "[whispers]" or "[slowly] [sad]"')
        if line.get("cue"):
            cues += 1
            if line["cue"].get("sound") not in A.CUES: raise ValueError(f"line {i}: cue sound must be one of {A.CUES}")
    limit = cue_limit(data)
    if cues > limit: raise ValueError(f"{cues} story cues; the house style allows at most {limit} for {len(data['lines'])} lines")
    key = lambda s: set(re.findall(r"[a-z0-9]+", s.lower()))
    for other in sorted(Path(path).parent.glob("*.json")):
        if other.name == Path(path).name: continue
        t = json.loads(other.read_text()).get("topic", "")
        a, b = key(t), key(data["topic"])
        if a and len(a & b) / len(a | b) > .6:
            raise ValueError(f"duplicate topic: already covered by {other.name}")

# ---------- narration + timeline ----------
def narrate(data, tts):
    voice, words, shots, start = [np.zeros(int(.15 * A.SR), "float32")], [], [], .15
    aligned = 0
    for li, line in enumerate(data["lines"]):
        raw = line["say"].split()
        if L.is_art(data):
            clean, keys = map(list, zip(*map(L.split_mark, raw)))       # keys hold the caption colour
        else:
            keys = [w.startswith("*") for w in raw]
            clean = [w.replace("*", "") for w in raw]
        speed = line.get("speed", .98) * data.get("pace", 1.0)
        if getattr(tts, "engine", "kokoro") == "elevenlabs":
            near = lambda k: A.speakable(re.sub(r"[*~^]", "", data["lines"][k]["say"])) if 0 <= k < len(data["lines"]) else ""
            s, sr = tts.create(A.speakable(" ".join(clean)), speed=speed, direction=line.get("direction", ""),
                               before=near(li - 1), after=near(li + 1))
        else:
            style, lang = A.voice_style(tts, data.get("voice", "bm_george"))
            s, sr = tts.create(A.speakable(" ".join(clean)), voice=style, speed=speed, lang=lang)
        s = A.trim(s.astype("float32"), sr)
        times = A.align(s, sr, clean)
        if times: aligned += 1
        else:
            total = sum(len(w) + 2 for w in clean); t = 0; times = []
            for w in clean:
                d = len(s) / sr * (len(w) + 2) / total; times.append((t, t + d)); t += d
        s = A.resample(s, sr, A.SR)
        if getattr(tts, "engine", "kokoro") == "elevenlabs": s = A.level(s)
        s *= .11 * line.get("emphasis", 1) / (np.sqrt(np.mean(s ** 2)) + 1e-9)
        s *= A.env(len(s), .01, .04)
        pause = line.get("pause", .25)
        seg = np.concatenate([s, np.zeros(int(pause * A.SR), "float32")])
        dur = len(seg) / A.SR
        words += [(start + a, start + b, w, k, li) for (a, b), w, k in zip(times, clean, keys)]
        n = len(line["shots"])
        cuts = [start + dur * i / n for i in range(n + 1)]
        # cut on a word boundary when one is close
        for i in range(1, n):
            near = min((start + a for a, _ in times), key=lambda x: abs(x - cuts[i]))
            if abs(near - cuts[i]) < .5: cuts[i] = near
        for i, shot in enumerate(line["shots"]):
            shots.append(dict(shot, start=0 if not shots else cuts[i], end=cuts[i + 1], line=li, say=" ".join(clean)))
        voice.append(seg); start += dur
    hold = 1.6 if L.is_art(data) else 1.0
    tail = np.zeros(int(hold * A.SR), "float32"); voice.append(tail)
    shots[-1]["end"] = start + hold
    return np.concatenate(voice), words, shots, aligned / len(data["lines"])

def sound_plan(data, shots, words):
    """Ambience beds (merged across shots), story cues and hush windows, from the script."""
    line_bed, cur = {}, data.get("ambience", "none")
    for li, line in enumerate(data["lines"]):
        cur = line.get("ambience", cur); line_bed[li] = cur
    beds = []
    for sh in shots:
        kind = sh.get("ambience", line_bed[sh["line"]])
        if beds and beds[-1][2] == kind: beds[-1][1] = sh["end"]
        else: beds.append([sh["start"], sh["end"], kind])
    cues, hushes = [], []
    for li, line in enumerate(data["lines"]):
        lw = [w for w in words if w[4] == li]
        nxt = next((w[0] for w in words if w[4] == li + 1), shots[-1]["end"])
        c = line.get("cue")
        if c:
            at = c.get("at", "end")
            if at == "start": t = lw[0][0]
            elif at == "end": t = lw[-1][1] - .1
            else:
                hit = [w for w in lw if re.sub(r"\W", "", w[2]).lower() == at.lower()]
                if not hit: raise ValueError(f"line {li + 1}: cue word '{at}' is not in the line")
                t = hit[0][0]
            cues.append((max(0.0, t + c.get("offset", 0)), c["sound"], 1000 + li))
        if line.get("hush"): hushes.append((lw[-1][1] + .05, nxt - .05))
    return [tuple(x) for x in beds], cues, hushes

def mix(data, voice, shots, words, path):
    total = len(voice) / A.SR
    beds, cues, hushes = sound_plan(data, shots, words)
    stems = A.mix(voice, beds, cues, hushes, total, A.EXPRESSIVE if data.get("_engine") == "elevenlabs" else A.LEVELS)
    mixed, reduction = A.master(stems, ceiling=-2.6 if data.get("_engine") == "elevenlabs" else -2.0)
    sf.write(path, mixed, A.SR, subtype="PCM_24")
    stats = A.analyse(stems, mixed, [c[0] for c in cues])
    stats.update(limiter_db=reduction, cues=cues, beds=[b for b in beds if b[2] != "none"], hushes=hushes)
    return stats

def loudness(path):
    out = run(["ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af",
               "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    return json.loads(out[out.rindex("{"):out.rindex("}") + 1])

# ---------- captions ----------
def group_words(words):
    groups, g = [], []
    for w in words:
        g.append(w)
        size = sum(len(x[2]) + 1 for x in g)
        if len(g) == 3 or size > 15 or re.search(r"[.,?!:]$", w[2]):
            groups.append(g); g = []
        elif len(g) and w is words[-1]:
            groups.append(g); g = []
    if g: groups.append(g)
    return groups

def draw_caption(img, group, t, stats):
    d = ImageDraw.Draw(img)
    age = t - group[0][0]
    size = int(100 * (1 + .1 * max(0, 1 - age / .12)))
    texts = [w[2].upper().strip(",.:") for w in group]
    while True:
        f = font(size); space = d.textlength(" ", font=f) * 1.2
        widths = [d.textlength(s, font=f) for s in texts]
        total = sum(widths) + space * (len(texts) - 1)
        if total <= CAP_W or size <= 50: break
        size -= 4
    stats["max_caption"] = max(stats["max_caption"], total + 16)
    x = (W - total) / 2
    for (a, b, _, key, _), s, wd in zip(group, texts, widths):
        active = a <= t < b + .06
        color = AMBER if (key or active) else (255, 255, 255) if t >= a else (190, 196, 208)
        d.text((x, CAP_Y - (8 if active else 0)), s, font=f, fill=color, anchor="lm",
               stroke_width=9, stroke_fill=INK)
        x += wd + space

# ---------- picture ----------
def make_fog():
    n = noise(W * 2, 620, 210, 5) * .7 + noise(W * 2, 620, 80, 6) * .3
    ramp = np.sin(np.linspace(0, math.pi, 620))[:, None]
    a = np.clip((n - .35) * 1.6, 0, 1) * ramp * 135
    half = a[:, :W]
    a = np.concatenate([half, half[:, ::-1]], 1)       # seamless loop
    return Image.fromarray(a.astype("uint8"))

def make_vignette():
    y, x = np.mgrid[0:H, 0:W]
    r = np.sqrt(((x - W / 2) / (W * .78)) ** 2 + ((y - H * .46) / (H * .66)) ** 2)
    v = np.clip(1.1 - .62 * r ** 2.2, .25, 1)
    v[1200:1560] *= (1 - .16 * np.sin(np.linspace(0, math.pi, 360)))[:, None]   # caption legibility
    return Image.fromarray((np.stack([v * 252, v * 254, v * 255], 2)).astype("uint8"))

class Painter:
    def __init__(self):
        self.fog, self.vig = make_fog(), make_vignette()
        self.fogfill = Image.new("RGB", (W * 2, 620), (130, 158, 178))
        r = random.Random(3)
        self.parts = [(r.random(), r.random(), r.random()) for _ in range(150)]

    def atmosphere(self, img, kind, amount, t):
        if amount:
            off = int((t * 38) % (W * 2))
            mask = self.fog if amount > .7 else self.fog.point(lambda v: int(v * amount))
            for x in (-off, W * 2 - off):
                if x < W: img.paste(self.fogfill, (x, 1000), mask)
        d = ImageDraw.Draw(img, "RGBA")
        if kind == "rain":
            for a, b, c in self.parts:
                x, y = (a * W + t * 260) % W, (b * H + t * (1500 + 500 * c)) % H
                d.line([x, y, x - 9, y - 46], fill=(170, 195, 225, 90), width=2)
        elif kind in ("dust", "embers"):
            for a, b, c in self.parts[:60]:
                x = (a * W + 30 * math.sin(t * .7 + c * 9)) % W
                y = (b * H - t * (18 + 50 * c) * (3 if kind == "embers" else 1)) % H
                rad = 1.5 + 3 * c
                col = (255, 170, 80, int(70 + 130 * abs(math.sin(t * 2 + a * 9)))) if kind == "embers" else (255, 230, 190, 70)
                d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col)

    def frame(self, shot, spec, t, p):
        canvas = shot.bg.copy()
        shot.draw(canvas, t, p)
        z0, z1, x0, x1, y0, y1 = CAMERAS[spec.get("camera", "in")]
        e = p * p * (3 - 2 * p) * .5 + p * .5
        z = z0 + (z1 - z0) * e
        cw, ch = CW / z, CH / z
        left, top = (CW - cw) * (x0 + (x1 - x0) * e), (CH - ch) * (y0 + (y1 - y0) * e)
        if spec.get("shake"):
            left += max(0, 1 - p * 5) * 10 * math.sin(t * 70)
            left = min(max(left, 0), CW - cw)
        img = canvas.resize((W, H), Image.BILINEAR, box=(left, top, left + cw, top + ch))
        self.atmosphere(img, shot.particles, shot.fog, t)
        return ImageChops.multiply(img, self.vig)

def build_shot(spec, seed):
    args = dict(spec.get("args", {}))
    return SCENES[spec["scene"]](args, random.Random(seed)), args

def overlay_text(img, data, t):
    d = ImageDraw.Draw(img)
    d.text((W / 2, 235), BRAND, font=font(36), fill=(235, 205, 160), anchor="mm", stroke_width=3, stroke_fill=INK)
    if t < 2.4:
        for i, text in enumerate(data["hook_text"].split("\n")):
            size = 150
            while d.textlength(text, font=font(size)) > 900: size -= 4
            d.text((W / 2, 420 + i * 170), text, font=font(size), fill=AMBER if i else "white",
                   anchor="mm", stroke_width=11, stroke_fill=INK)

def render_video(data, shots, words, work):
    groups = group_words(words)
    painter, stats = Painter(), {"max_caption": 0}
    prev, segments, frame0 = None, [], 0
    for k, spec in enumerate(shots):
        f1 = round(spec["end"] * FPS)
        seg, last = work / f"shot{k:03}.mp4", work / f"shot{k:03}.png"
        segments.append(seg)
        if seg.exists() and last.exists():                       # resume after a crash
            prev, frame0 = Image.open(last).convert("RGB"), f1
            continue
        shot, args = build_shot(spec, k)
        tmp = work / f"tmp{k:03}.mp4"
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "21", "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-g", "60", str(tmp)],
            stdin=subprocess.PIPE)
        n = f1 - frame0
        for i in range(n):
            t = (frame0 + i) / FPS
            if spec["scene"] == "narrator":
                talking = [w for w in words if w[0] <= t < w[1]]
                if talking:
                    a, b, word, _, _ = talking[0]
                    letters = re.sub(r"[^a-z]", "", word.lower()) or "a"
                    ch = letters[min(len(letters) - 1, int((t - a) / (b - a + 1e-6) * len(letters)))]
                    args["_mouth"] = 3 if ch in "a" else 2 if ch in "ei" else 4 if ch in "ouw" else 0 if ch in "mbp" else 1
                else:
                    args["_mouth"] = 0
            img = painter.frame(shot, spec, t, i / max(1, n - 1))
            if prev is not None and i < 6:
                img = Image.blend(prev, img, (i + 1) / 7)
            clean = img
            img = img.copy()
            overlay_text(img, data, t)
            live = [g for j, g in enumerate(groups)
                    if g[0][0] - .05 <= t < min(g[-1][1] + .45, groups[j + 1][0][0] - .05 if j + 1 < len(groups) else 1e9)]
            if live: draw_caption(img, live[0], t, stats)
            ff.stdin.write(img.tobytes())
        ff.stdin.close()
        if ff.wait(): raise RuntimeError(f"ffmpeg failed on shot {k}")
        clean.save(last); tmp.rename(seg)
        prev, frame0 = clean, f1
    # measure every caption so the report is right even after a resume
    probe = Image.new("RGB", (W, H))
    for g in groups: draw_caption(probe, g, g[0][0] + .2, stats)
    return segments, stats, groups

def render_art_video(stem, data, shots, words, work):
    """The engraving look: stills with push-ins, hard cuts, coloured pop-in captions, dark end card."""
    groups, stats = L.group_words(words), {"max_caption": 0}
    cards = {i for i, line in enumerate(data["lines"]) if line.get("card")}
    segments, frame0, jobs = [], 0, []
    hook_end = max(2.4, min(3.2, next(w[0] for w in words if w[4] == 1)))
    def draw(k, spec, frame0, n, seg):
        shot, tmp = L.ArtShot(L.art_file(ROOT, stem, spec["img"]), dict(spec, carve=data["art"][spec["img"]].get("carve"))), work / f"tmp{k:03}.mp4"
        card = spec["line"] in cards; vig = L.vignette(card)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "eq=contrast=1.05:saturation=1.06,noise=alls=5:allf=t",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-maxrate", "11M", "-bufsize", "20M",
            "-pix_fmt", "yuv420p", "-g", "60", "-threads", "2", str(tmp)], stdin=subprocess.PIPE)
        for i in range(n):
            t = (frame0 + i) / FPS
            img = ImageChops.multiply(shot.frame(i / max(1, n - 1)), vig)
            if t < hook_end: L.hook(img, data["hook_text"], t)
            live = [g for j, g in enumerate(groups) if g[0][0] - .05 <= t < (groups[j + 1][0][0] - .05
                    if j + 1 < len(groups) and groups[j + 1][0][0] - g[-1][1] < .6 else g[-1][1] + (2 if j + 1 == len(groups) else .35))]
            if live and not spec.get("no_caption"): L.caption(img, live[0], t, {"max_caption": 0}, live[0][0][4] in cards)
            ff.stdin.write(img.tobytes())
        ff.stdin.close()
        if ff.wait(): raise RuntimeError(f"ffmpeg failed on shot {k}")
        tmp.rename(seg)
    for k, spec in enumerate(shots):
        f1 = round(spec["end"] * FPS)
        seg = work / f"shot{k:03}.mp4"; segments.append(seg)
        if not seg.exists(): jobs.append((k, spec, frame0, f1 - frame0, seg))
        frame0 = f1
    lanes = min(4, os.cpu_count() or 1)          # shots are independent, so each core takes every nth one
    ctx = multiprocessing.get_context("fork")
    procs = [ctx.Process(target=lambda part: [draw(*j) for j in part], args=(jobs[i::lanes],)) for i in range(lanes) if jobs[i::lanes]]
    for p in procs: p.start()
    for p in procs: p.join()
    if any(p.exitcode for p in procs): raise RuntimeError("a shot failed to render (see the error above)")
    probe = Image.new("RGB", (W, H))
    for g in groups: draw_caption(probe, g, g[0][0] + .2, stats)
    return segments, stats, groups

def render_art_video(stem, data, shots, words, work):
    """The engraving look: stills with push-ins, hard cuts, coloured pop-in captions, dark end card."""
    groups, stats = L.group_words(words), {"max_caption": 0}
    cards = {i for i, line in enumerate(data["lines"]) if line.get("card")}
    segments, frame0 = [], 0
    hook_end = max(2.4, min(3.2, next(w[0] for w in words if w[4] == 1)))
    for k, spec in enumerate(shots):
        f1 = round(spec["end"] * FPS); n = f1 - frame0
        seg = work / f"shot{k:03}.mp4"; segments.append(seg)
        if not seg.exists():
            shot, tmp = L.ArtShot(L.art_file(ROOT, stem, spec["img"]), dict(spec, carve=data["art"][spec["img"]].get("carve"))), work / f"tmp{k:03}.mp4"
            card = spec["line"] in cards; vig = L.vignette(card)
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "eq=contrast=1.05:saturation=1.06,noise=alls=5:allf=t",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-maxrate", "11M", "-bufsize", "20M",
                "-pix_fmt", "yuv420p", "-g", "60", str(tmp)], stdin=subprocess.PIPE)
            for i in range(n):
                t = (frame0 + i) / FPS
                img = ImageChops.multiply(shot.frame(i / max(1, n - 1)), vig)
                if t < hook_end: L.hook(img, data["hook_text"], t)
                live = [g for j, g in enumerate(groups) if g[0][0] - .05 <= t < (groups[j + 1][0][0] - .05
                        if j + 1 < len(groups) and groups[j + 1][0][0] - g[-1][1] < .6 else g[-1][1] + (2 if j + 1 == len(groups) else .35))]
                if live: L.caption(img, live[0], t, stats, live[0][0][4] in cards)
                ff.stdin.write(img.tobytes())
            ff.stdin.close()
            if ff.wait(): raise RuntimeError(f"ffmpeg failed on shot {k}")
            tmp.rename(seg)
        frame0 = f1
    probe = Image.new("RGB", (W, H))
    for g in groups: L.caption(probe, g, g[0][0] + .4, stats, g[0][4] in cards)
    return segments, stats, groups

def make_art_cover(stem, data, path):
    c = data.get("cover") or {}
    key = c.get("img") or next(iter(data["art"]))
    img = ImageChops.multiply(L.ArtShot(L.art_file(ROOT, stem, key), dict(c, camera="in", carve=data["art"][key].get("carve"))).frame(0), L.vignette())
    rows = [tuple([(t, L.ORANGE if i else L.WHITE)]) for i, t in enumerate(data["cover_title"].split("\n"))]
    y = 760
    for row in rows:
        pic, _ = L.fit(row, 190, 960); L.paste(img, pic, W / 2, y + pic.height / 2, 1); y += pic.height - 40
    img.save(path, quality=93)

def make_cover(data, path):
    shot, _ = build_shot(data.get("cover", {"scene": "fogship"}), 1)
    img = Painter().frame(shot, {"camera": "close"}, 1.0, .4)
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 390, W, 790], fill=(4, 7, 14, 165))
    for i, text in enumerate(data["cover_title"].split("\n")):
        size = 170
        while d.textlength(text, font=font(size)) > 940: size -= 4
        d.text((W / 2, 500 + i * 185), text, font=font(size), fill=AMBER if i else "white",
               anchor="mm", stroke_width=8, stroke_fill=INK)
    d.text((W / 2, 1600), BRAND, font=font(54), fill=(235, 205, 160), anchor="mm", stroke_width=4, stroke_fill=INK)
    img.save(path, quality=93)

# ---------- package + QC ----------
def quality_control(video, cover, data, shots, words, align_rate, stats, au):
    info = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(video)]))
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    dur, mb = float(info["format"]["duration"]), int(info["format"]["size"]) / 1e6
    loud = loudness(video)
    black = run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", "blackdetect=d=0.1:pix_th=0.08", "-an", "-f", "null", "-"])
    first = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video), "-frames:v", "1", "-f", "rawvideo",
                            "-pix_fmt", "gray", "-"], capture_output=True).stdout
    bright = float(np.frombuffer(first, "uint8").mean())
    longest = max(s["end"] - s["start"] for s in shots)
    art = L.is_art(data)
    lo, hi, shot_max, cap_max = (35, 60, L.MAX_SHOT, L.CAP_W) if art else (45, 90, 4.8, CAP_W + 20)
    checks = [
        ("Resolution 1080x1920", f"{v['width']}x{v['height']}", (v["width"], v["height"]) == (W, H)),
        ("Frame rate 30", v["r_frame_rate"], v["r_frame_rate"] == "30/1"),
        ("H.264 yuv420p", f"{v['codec_name']} {v['pix_fmt']}", v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p"),
        ("AAC audio", f"{a['codec_name']} {a['sample_rate']} Hz", a["codec_name"] == "aac"),
        (f"Duration {lo}-{hi} s", f"{dur:.1f} s", lo <= dur <= hi),
        ("File size under 100 MB", f"{mb:.1f} MB", mb < 100),
        ("Loudness -15 to -13 LUFS", loud["input_i"], -15 <= float(loud["input_i"]) <= -13),
        ("True peak at most -1 dBTP", loud["input_tp"], float(loud["input_tp"]) <= -1),
        ("Voice over background during speech (median)", f"{au['voice_over_background_median']:.1f} dB",
         au["voice_over_background_median"] >= 15),
        ("Voice over background, quietest 5% of speech", f"{au['voice_over_background_p5']:.1f} dB",
         au["voice_over_background_p5"] >= 10),
        ("Phone speaker test (mono, 300 Hz-7 kHz)", f"{au['phone_voice_over_background_median']:.1f} dB",
         au["phone_voice_over_background_median"] >= 13),
        ("Background never close to voice level", f"loudest moment {au['loudest_background_vs_voice']:.1f} dB vs voice",
         au["loudest_background_vs_voice"] <= -6),
        ("No sudden background jumps", str(au["sudden_background_jumps"]), au["sudden_background_jumps"] == 0),
        ("Silence beats (0.6 s+ near-quiet)", str(au["silence_beats"]), au["silence_beats"] >= 2),
        ("Mono compatibility", f"{au['mono_loss_db']:.2f} dB loss", au["mono_loss_db"] <= 1.0),
        ("No clipped samples", str(au["clipped_samples"]), au["clipped_samples"] == 0),
        ("Limiter working lightly", f"max {au['limiter_db']:.1f} dB", au["limiter_db"] <= 6),
        ("Story cues within house limit", f"{len(au['cues'])} cues, {len(au['beds'])} ambience beds, 0 transition sounds",
         len(au["cues"]) <= cue_limit(data) and len(au["beds"]) <= MAX_BEDS),
        ("Story cues at least 6 s apart", f"{au['min_cue_spacing_s']:.1f} s" if len(au["cues"]) > 1 else "n/a",
         au["min_cue_spacing_s"] >= 6),
        ("No black segments", "none" if "black_start" not in black else "found", "black_start" not in black),
        ("First frame not blank", f"mean brightness {bright:.0f}/255", bright > 18),
        ("Speech starts within 0.6 s", f"{words[0][0]:.2f} s", words[0][0] <= .6),
        (f"Longest shot at most {shot_max} s", f"{longest:.1f} s over {len(shots)} shots", longest <= shot_max),
        ("Captions inside safe width", f"max {stats['max_caption']:.0f} px", stats["max_caption"] <= cap_max),
        ("Word alignment on 80%+ of lines", f"{align_rate:.0%}", align_rate >= .8),
        ("Cover is 1080x1920", "x".join(map(str, Image.open(cover).size)), Image.open(cover).size == (W, H)),
        ("Sources listed", str(len(data["sources"])), bool(data["sources"])),
        ("Short caption", f"{len(data['caption'])} chars", len(data["caption"]) <= 125),
        ("At most 5 hashtags", str(len(data["hashtags"])), len(data["hashtags"]) <= 5)]
    return checks, dur

LICENSES = """## Assets and software
| Item | Use | License |
|---|---|---|
{art_row}
| Music, ambience, story cues | synthesized by reel/audio.py | original; no samples or recordings |
{voice_rows}
| espeak-ng (via phonemizer) | pronunciation, used as a tool | GPL-3.0 |
| PocketSphinx + bundled en-us model | word timing | BSD-style |
| Anton font (assets/fonts/OFL.txt) | captions, titles | SIL OFL 1.1 |
| Pillow / NumPy / SciPy / soundfile | drawing and audio processing | MIT-CMU / BSD / BSD / BSD |
| FFmpeg + x264 | encoding | LGPL/GPL |
"""

ART_ROWS = {False: "| Animation and art | generated by reel/art.py and reel/scenes.py | original; no third-party images |",
            True: "| Illustrations | AI-generated with FLUX.1 dev on Replicate (make_art.py) | commercial use of outputs allowed |"}

VOICE_ROWS = {
    "kokoro": "| Kokoro-82M voice model | narration | Apache-2.0 |\n| kokoro-onnx | runs the model | MIT |",
    "elevenlabs": "| ElevenLabs text to speech | narration (AI voice; label the post as AI) | "
                  "commercial use under the account's paid plan |"}

def package(data, out, shots, checks, groups, au):
    tags = " ".join(data["hashtags"])
    (out / "caption.txt").write_text(f"{data['caption']}\n\n{tags}\n")
    (out / "post.md").write_text(
        f"# {data['topic']}\n\n## Caption (also in caption.txt)\n{data['caption']}\n\n{tags}\n\n"
        f"## Keywords\n{', '.join(data.get('keywords', []))}\n\n## Pinned comment\n{data.get('pinned_comment', '')}\n\n"
        f"## Call to action\n{data.get('cta', '')}\n\n## AI disclosure\nNarration {'and illustrations are' if L.is_art(data) else 'is'} AI-generated{'' if L.is_art(data) else ' and the art is computer-animated'}. "
        "Turn on Instagram's AI label when posting.\n\n## Before posting\nWatch once with sound. Set cover.jpg as the cover.\n")
    (out / "sources_and_licenses.md").write_text("## Story sources\n" + "\n".join(f"- {s}" for s in data["sources"]) + "\n\n" + LICENSES.replace("{art_row}", ART_ROWS[L.is_art(data)]).replace("{voice_rows}", VOICE_ROWS.get(data.get("_engine", "kokoro"))))
    bed_at = lambda t: next((k for a, b, k in au["beds"] if a <= t < b), "none")
    (out / "storyboard.md").write_text("| # | Time | Scene | Camera | Ambience | Narration |\n|---|---|---|---|---|---|\n" + "\n".join(
        f"| {i+1} | {s['start']:.1f}-{s['end']:.1f} | {s.get('scene') or s['img']} | {s.get('camera','in')} | {bed_at((s['start'] + s['end']) / 2)} | {s['say']} |"
        for i, s in enumerate(shots)) + "\n\n## Story cues\n" + "".join(f"- {t:.1f} s: {name}\n" for t, name, _ in au["cues"]) +
        "\n## Silence beats after\n" + "".join(f"- {a:.1f}-{b:.1f} s\n" for a, b in au["hushes"]))
    stamp = lambda x: f"{int(x//3600):02}:{int(x//60%60):02}:{int(x%60):02},{int(x*1000%1000):03}"
    (out / "captions.srt").write_text("".join(
        f"{i+1}\n{stamp(g[0][0])} --> {stamp(g[-1][1])}\n{' '.join(w[2] for w in g)}\n\n" for i, g in enumerate(groups)))
    ok = all(c[2] for c in checks)
    (out / "qc_report.md").write_text(f"# Quality control: {'PASS' if ok else 'FAIL'}\n\n| Check | Result | OK |\n|---|---|---|\n" + "\n".join(
        f"| {n} | {r} | {'yes' if p else 'NO'} |" for n, r, p in checks) +
        "\n\nAutomated checks do not judge taste or facts. Watch the video before posting.\n")
    with zipfile.ZipFile(out / f"{out.name}-package.zip", "w") as z:
        for f in sorted(out.iterdir()):
            if f.suffix != ".zip": z.write(f, f.name)
    return ok

def kokoro():
    from kokoro_onnx import Kokoro
    return Kokoro(str(ROOT / "models/kokoro-v1.0.onnx"), str(ROOT / "models/voices-v1.0.bin"))

def main(path, tts):
    path = Path(path); data = json.loads(path.read_text())
    check_script(path, data)
    out = ROOT / "out" / path.stem; out.mkdir(parents=True, exist_ok=True)
    sound_keys = ("ambience", "cue", "hush")
    strip = lambda d: {k: v for k, v in d.items() if k not in sound_keys}
    try:
        voice, words, shots, align_rate = narrate(data, tts)
    except Exception as e:
        if getattr(tts, "engine", "kokoro") != "elevenlabs": raise
        print(f"::warning::ElevenLabs failed ({e}); using the free Kokoro voice for this video")
        tts = kokoro()
        voice, words, shots, align_rate = narrate(data, tts)
    engine = getattr(tts, "engine", "kokoro"); data["_engine"] = engine
    if engine == "elevenlabs": print(f"voice: {tts.label()}, {tts.chars} new characters sent")
    key = json.dumps({"lines": [dict(strip(l), shots=[strip(s) for s in l["shots"]]) for l in data["lines"]],
                      "pace": data.get("pace"), "voice": data.get("voice"), "hook": data["hook_text"],
                      "engine": engine, "v": VIDEO_VERSION, "art": data.get("art"), "look": L.VERSION if L.is_art(data) else 0}, sort_keys=True).encode()
    # cached shots are only reused if the narration timing (and so every caption and cut) is identical
    timeline = json.dumps([[round(w[0], 3), round(w[1], 3), w[2]] for w in words] +
                          [[round(s["start"], 3), round(s["end"], 3)] for s in shots]).encode()
    deps = ([ROOT / "reel" / "look.py"] + [L.art_file(ROOT, path.stem, k) for k in data["art"]] if L.is_art(data)
            else [ROOT / "reel" / "art.py", ROOT / "reel" / "scenes.py"])
    digest = hashlib.sha1(key + timeline + b"".join(p.read_bytes() for p in deps)).hexdigest()[:10]
    work = ROOT / "work" / f"{path.stem}-{digest}"; work.mkdir(parents=True, exist_ok=True)
    au = mix(data, voice, shots, words, work / "mix.wav")
    segments, stats, groups = (render_art_video(path.stem, data, shots, words, work) if L.is_art(data)
                               else render_video(data, shots, words, work))
    (work / "list.txt").write_text("".join(f"file '{s.resolve()}'\n" for s in segments))
    video = out / "reel.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-i", str(work / "mix.wav"),
         "-c:v", "copy", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest",
         "-movflags", "+faststart", str(video)])
    if L.is_art(data): make_art_cover(path.stem, data, out / "cover.jpg")
    else: make_cover(data, out / "cover.jpg")
    checks, dur = quality_control(video, out / "cover.jpg", data, shots, words, align_rate, stats, au)
    ok = package(data, out, shots, checks, groups, au)
    for n, r, p in checks: print("ok  " if p else "FAIL", n, "-", r)
    if not ok: raise SystemExit("quality control failed; see qc_report.md")
    if not os.environ.get("KEEP_WORK"): shutil.rmtree(work)

if __name__ == "__main__":
    if sys.argv[1] == "--check":          # script-only validation: no voice model needed
        for p in sys.argv[2:]:
            d = json.loads(Path(p).read_text()); check_script(p, d)
            words = sum(len(l["say"].split()) for l in d["lines"])
            cues = sum(1 for l in d["lines"] if l.get("cue"))
            print(p, "ok,", words, "words,", cues, "story cues (limit", cue_limit(d), "), status:", d.get("status", "checked"))
        raise SystemExit
    from reel.eleven import from_env
    tts = from_env(ROOT) or kokoro()
    for p in sys.argv[1:]: main(p, tts)
