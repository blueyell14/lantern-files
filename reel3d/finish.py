"""3D frames + narration -> the finished, quality-checked video package in out/<id>/ (same files as render.py makes).
python reel3d/finish.py scripts/<id>.json <frames dir>        or add --still 10,200 to save single finished frames"""
import json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import render as R
from reel import audio as A
from reel.art import font, AMBER, INK
W, H, FPS = 1080, 1920, 30
G = {}                                   # filled by setup() in every worker
def ease(x): x = min(1, max(0, x)); return x*x*(3-2*x)
def setup(path, src):
    path = Path(path); D = json.loads(path.read_text()); T = json.loads((ROOT/"work"/f"{path.stem}-3d"/"tl.json").read_text()); words = [tuple(w) for w in T["words"]]
    y, x = np.mgrid[0:H, 0:W]; r = np.sqrt(((x-W/2)/(W*.80))**2+((y-H*.46)/(H*.68))**2)
    G.update(src=src, D=D, T=T, words=words, shots=T["shots"], groups=R.group_words(words), n=int(T["dur"]*FPS), vig=np.clip(1.06-.42*r**2.4, .45, 1)[..., None].astype("f"), stats={"max_caption": 0})
def grade(im, f):
    a = np.asarray(im.resize((W, H), Image.LANCZOS), "f")/255
    b = np.asarray(im.resize((W//4, H//4), Image.BILINEAR), "f")/255; l = b.max(2, keepdims=True); b = b*np.clip((l-.62)/.38, 0, 1)
    g = sum(k*np.asarray(Image.fromarray((b*255).astype("uint8")).filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BILINEAR), "f")/255 for r, k in ((4, .30), (16, .30), (46, .35)))
    a = 1-(1-np.clip(a, 0, 1))*(1-np.clip(g*np.array([1, .86, .66]), 0, 1)); a = np.power(np.clip(a, 0, 1), .86)      # glow; lift the shadows for phones
    lum = a.mean(2, keepdims=True); a = np.clip(lum+(a-lum)*1.10, 0, 1)*G["vig"]+np.random.default_rng(f).normal(0, .010, (H, W, 1)).astype("f")
    return Image.fromarray((np.clip(a, 0, 1)*255).astype("uint8"))
def layer(im, draw):
    lay = Image.new("RGBA", (W, H)); draw(ImageDraw.Draw(lay)); im.paste(lay, (0, 0), lay)
def phone(im, t, a, b):
    """The viewer's own phone filming the place today. It slides away as the shot after it begins."""
    out = ease((t-b+.25)/.5); q = int(255*(1-out)); m = 70-out*60; c = (255, 255, 255, int(q*.9)); L = 92
    if out >= 1: return
    def dr(d):
        for x, y, sx, sy in ((m, 330-out*90, 1, 1), (W-m, 330-out*90, -1, 1), (m, 1545+out*90, 1, -1), (W-m, 1545+out*90, -1, -1)): d.line([(x+sx*L, y), (x, y), (x, y+sy*L)], fill=c, width=7, joint="curve")
        d.rounded_rectangle([W/2-112, 292, W/2+112, 352], 14, fill=(214, 38, 32, q)); d.text((W/2, 322), f"00:00:{int(t-a)+4:02}", font=font(40), fill=(255, 255, 255, q), anchor="mm")
        if t % 1 < .6: d.ellipse([W/2-166, 308, W/2-138, 336], fill=(240, 50, 40, q))
        d.text((m+26, 1500+out*90), "TODAY", font=font(46), fill=(255, 255, 255, q), anchor="lm", stroke_width=3, stroke_fill=(5, 8, 15, q)); x = W-m-120; y = 1500+out*90
        d.rounded_rectangle([x, y-17, x+72, y+17], 8, outline=c, width=5); d.rounded_rectangle([x+9, y-8, x+44, y+8], 3, fill=c); d.rectangle([x+75, y-7, x+81, y+7], fill=c)
    layer(im, dr)
def year(im, t, a, b, y0, y1):           # the counter lands on the year just before the shot ends and stays a moment
    e = b+1.1; land = b-.35
    if not a+.1 < t < e: return
    u = ease((t-a-.1)/(land-a-.1)); y = round(y0+(y1-y0)*u); q = min(1, (t-a-.1)/.2, (e-t)/.3); k = 1+.16*max(0, 1-abs(t-land)/.14); s = str(y) if y > 0 else f"{-y} BC"; z = 250 if len(s) < 5 else 165
    layer(im, lambda d: d.text((W/2, 520), s, font=font(int(z*k)), fill=(*(AMBER if y == y1 else (255, 255, 255)), int(255*q)), anchor="mm", stroke_width=13, stroke_fill=(*INK[:3], int(255*q))))
def weather(im, t, kind):
    r = np.random.default_rng(3).random((170, 3))
    def dr(d):
        for a, b, c in r:
            if kind == "rain": x, y = (a*W+t*260) % W, (b*H+t*(1500+500*c)) % H; d.line([x, y, x-9, y-46], fill=(170, 195, 225, 90), width=2)
            else: x, y = (a*W+60*np.sin(t*.8+c*9)+t*40) % W, (b*H+t*(110+170*c)) % H; s = 2+5*c; d.ellipse([x-s, y-s, x+s, y+s], fill=(235, 242, 255, int(110+110*c)))
    layer(im, dr)
def titles(im, D, t):
    d = ImageDraw.Draw(im); d.text((W/2, 225), R.BRAND, font=font(36), fill=(235, 205, 160), anchor="mm", stroke_width=3, stroke_fill=INK)
    if t < 2.4:
        for i, s in enumerate(D["hook_text"].split("\n")):
            z = 140
            while d.textlength(s, font=font(z)) > 900: z -= 4
            d.text((W/2, 540+i*150), s, font=font(z), fill=AMBER if i else "white", anchor="mm", stroke_width=11, stroke_fill=INK)
def frame(f):
    t = f/FPS; im = grade(Image.open(f"{G['src']}/{f:05}.png").convert("RGB"), f); S = G["shots"]; now = next((s for s in S if s["start"] <= t < s["end"]), S[-1])
    if now.get("weather", "none") != "none": weather(im, t, now["weather"])
    for i, s in enumerate(S):
        if s.get("phone") and s["start"] <= t < s["end"]+.25: phone(im, t, s["start"], s["end"])
        if s.get("travel"): year(im, t, s["start"], s["end"], *s["travel"])
    titles(im, G["D"], t); gs = G["groups"]; live = [g for j, g in enumerate(gs) if g[0][0]-.05 <= t < min(g[-1][1]+.45, gs[j+1][0][0]-.05 if j+1 < len(gs) else 1e9)]
    if live: R.draw_caption(im, live[0], t, G["stats"])
    return im.tobytes()
def cover(path, D):
    k = D.get("cover", {}).get("shot", 1)-1; s = G["shots"][min(k, len(G["shots"])-1)]; f = int((s["start"]+(s["end"]-s["start"])*D.get("cover", {}).get("moment", .6))*FPS)
    im = grade(Image.open(f"{G['src']}/{min(f, G['n']-1):05}.png").convert("RGB"), 0); d = ImageDraw.Draw(im, "RGBA")
    for i, x in enumerate(D["cover_title"].split("\n")):
        z = 170
        while d.textlength(x, font=font(z)) > 940: z -= 4
        d.text((W/2, 440+i*180), x, font=font(z), fill=AMBER if i else "white", anchor="mm", stroke_width=13, stroke_fill=INK)
    d.text((W/2, 1600), R.BRAND, font=font(54), fill=(235, 205, 160), anchor="mm", stroke_width=4, stroke_fill=INK); im.save(path, quality=93)
def main(path, src, still=None):
    setup(path, src); D, T = G["D"], G["T"]; sid = Path(path).stem; w = ROOT/"work"/f"{sid}-3d"
    if still:
        for f in still: Image.frombytes("RGB", (W, H), frame(f)).save(w/f"still_{f:05}.png")
        return
    lost = [f for f in range(G["n"]) if not os.path.exists(f"{src}/{f:05}.png")]
    if lost: raise SystemExit(f"{len(lost)} of {G['n']} frames are missing (first: {lost[:5]})")
    if T["draft"]: raise SystemExit("these timings are guesses; run prepare.py without --draft")
    out = ROOT/"out"/sid; out.mkdir(parents=True, exist_ok=True); D["_engine"] = "elevenlabs"; v, _ = sf.read(w/"vo.wav", dtype="float32"); shots = [dict(s, scene=f"{s['place']} (3D)", camera=json.dumps(s.get("cam", "push"))) for s in T["shots"]]
    au = R.mix(D, v, shots, G["words"], w/"mix.wav"); rate = min(12., 85*8/T["dur"]); video = out/"reel.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-i", str(w/"mix.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", f"{rate:.1f}M", "-bufsize", f"{2*rate:.1f}M", "-pix_fmt", "yuv420p", "-g", "60", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(video)], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(os.cpu_count(), initializer=setup, initargs=(str(path), src)) as ex:
        for b in ex.map(frame, range(G["n"]), chunksize=4): ff.stdin.write(b)
    ff.stdin.close()
    if ff.wait(): raise SystemExit("ffmpeg failed")
    probe = Image.new("RGB", (W, H)); [R.draw_caption(probe, g, g[0][0]+.2, G["stats"]) for g in G["groups"]]
    cover(out/"cover.jpg", D); checks, _ = R.quality_control(video, out/"cover.jpg", D, shots, G["words"], T["rate"], G["stats"], au); ok = R.package(D, out, shots, checks, G["groups"], au)
    lic = out/"sources_and_licenses.md"; lic.write_text(lic.read_text().replace("generated by reel/art.py and reel/scenes.py", "3D scenes built by reel3d/ and drawn with Blender (GPL, used as a tool)"))
    for n, r, p in checks: print("ok  " if p else "FAIL", n, "-", r)
    if not ok: raise SystemExit("quality control failed; see qc_report.md")
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else None)
