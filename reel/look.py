"""The "engraving" look (blue's house style since Dec 2026): illustrated stills in art/<script>/<key>.jpg,
hard cuts, slow push-ins, and pop-in captions with coloured danger/mystery words.
A script uses it by having an "art" block and "img" shots; scripts without one keep the drawn scenes."""
import re
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from .art import font

W, H, FPS = 1080, 1920, 30
VERSION = 1
AW, AH = 1296, 2304                    # stills are scaled to this once, then cropped per frame
ORANGE, RED, PURPLE, WHITE = (255, 140, 26), (229, 57, 58), (176, 92, 255), (255, 255, 255)
MARKS = {"*": ORANGE, "~": RED, "^": PURPLE}      # *number/key word*  ~danger~  ^mystery^
MAX_IMAGES, MAX_SHOT, CAP_BOTTOM, CAP_W = 24, 3.2, 1235, 930
# camera: (zoom start, zoom end, x start, x end, y start, y end) as centre of the crop
CAMERAS = {"in": (1.0, 1.08, .5, .5, .5, .5), "out": (1.10, 1.0, .5, .5, .5, .5),
           "left": (1.10, 1.10, .60, .40, .5, .5), "right": (1.10, 1.10, .40, .60, .5, .5),
           "close": (1.45, 1.56, .5, .5, .42, .42), "rise": (1.12, 1.12, .5, .5, .62, .40)}

def is_art(data):
    return bool(data.get("art"))

def art_file(root, stem, key):
    return Path(root) / "art" / stem / f"{key}.jpg"

def check(root, stem, data):
    art = data["art"]
    if len(art) > MAX_IMAGES: raise ValueError(f"{len(art)} images; the limit is {MAX_IMAGES} per video")
    for k, a in art.items():
        if not re.fullmatch(r"[a-z0-9_]{2,24}", k): raise ValueError(f"art key '{k}': use a-z, 0-9 and _ only")
        if len(a.get("prompt", "")) < 20: raise ValueError(f"art '{k}' needs a real prompt")
        if a.get("carve") and not (a["carve"].get("text") and len(a["carve"].get("box", [])) == 4):
            raise ValueError(f"art '{k}': carve needs text and box [x, y, w, h]")
    used, prev = set(), None
    for i, line in enumerate(data["lines"], 1):
        for s in line["shots"]:
            if s.get("img") not in art: raise ValueError(f"line {i}: every shot needs an \"img\" that is a key in \"art\" (got {s.get('img')})")
            if s.get("camera", "in") not in CAMERAS: raise ValueError(f"line {i}: camera must be one of {list(CAMERAS)}")
            this = (s["img"], s.get("camera", "in"))
            if this == prev: raise ValueError(f"line {i}: same image and camera twice in a row")
            used.add(s["img"]); prev = this
    if set(art) - used: raise ValueError(f"art never shown (do not pay for it): {sorted(set(art) - used)}")
    if data.get("status") == "checked":
        missing = [k for k in art if not art_file(root, stem, k).exists()]
        if missing: raise ValueError(f"status is checked but these images are missing (run make_art.py): {missing}")

def split_mark(word):
    """'~gone.~' -> ('gone.', RED)"""
    for m, col in MARKS.items():
        if word.startswith(m): return word.replace(m, ""), col
    return word, None

def carve(im, spec):
    """Letters cut into the picture by code, because the image model misspells words.
    spec: {"text": "CROATOAN", "box": [x, y, w, h] as 0-1 of the image, "vertical": true}"""
    x, y, w, h = (v * d for v, d in zip(spec["box"], (im.width, im.height, im.width, im.height)))
    text = spec["text"].upper(); d = ImageDraw.Draw(im, "RGBA")
    n = len(text) if spec.get("vertical") else 1
    size = int((h / n) * (.80 if n > 1 else .9)); probe = max(text, key=lambda c: d.textlength(c, font=font(200))) if n > 1 else text
    while d.textlength(probe, font=font(size)) > w: size -= 2
    rng = np.random.default_rng(5)
    for i, part in enumerate(text if n > 1 else [text]):
        cx, cy = x + w / 2 + rng.integers(-3, 4), y + h * (i + .5) / n + rng.integers(-3, 4)
        e = max(2, size // 22)
        d.text((cx - e, cy - e), part, font=font(size), fill=(12, 5, 10, 255), anchor="mm")       # shadowed upper edge
        d.text((cx, cy), part, font=font(size), fill=(255, 224, 172, 255), anchor="mm")           # pale, freshly cut wood
    return im

class ArtShot:
    def __init__(self, path, spec):
        im = Image.open(path).convert("RGB")
        if spec.get("carve"): im = carve(im, spec["carve"])
        k = max(AW / im.width, AH / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        x, y = (im.width - AW) // 2, (im.height - AH) // 2
        self.im = im.crop((x, y, x + AW, y + AH))
        self.cam = list(CAMERAS[spec.get("camera", "in")])
        if spec.get("focus"):                              # [x, y] 0-1: what the camera looks at
            fx, fy = spec["focus"]; self.cam[2:] = [fx, fx, fy, fy]
        self.shake = spec.get("shake")

    def frame(self, p):
        z0, z1, x0, x1, y0, y1 = self.cam
        e = 1 - (1 - p) ** 2
        z = z0 + (z1 - z0) * e
        w, h = AW / z, AH / z
        left = min(max((x0 + (x1 - x0) * e) * AW - w / 2, 0), AW - w)
        top = min(max((y0 + (y1 - y0) * e) * AH - h / 2, 0), AH - h)
        return self.im.resize((W, H), Image.BICUBIC, box=(left, top, left + w, top + h))

@lru_cache(None)
def vignette(dark=False):
    y, x = np.mgrid[0:H, 0:W]
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2) / 1.414
    v = 1 - .6 * np.clip((r - .45) / .55, 0, 1)
    if dark: v = v * .55
    return Image.fromarray(np.repeat((v * 255)[..., None], 3, 2).astype("uint8"))

def group_words(words, cards=()):
    groups, g = [], []
    for i, w in enumerate(words):
        g.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        size = sum(len(x[2]) + 1 for x in g)
        end = nxt is None or nxt[4] != w[4] or re.search(r"[.?!:]$", w[2])
        if end or len(g) == 4 or size + len(nxt[2]) > 23 or (re.search(r",$", w[2]) and len(g) > 1):
            groups.append(g); g = []
    return groups

@lru_cache(64)
def block(words, size, width):
    """words: ((text, colour), ...) -> RGBA picture of a centred, outlined, wrapped caption, and its text width."""
    f, stroke = font(size), max(6, size // 11)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    sp = probe.textlength(" ", font=f) * 1.15
    lines, cur, cw = [], [], 0
    for t, c in words:
        w = probe.textlength(t, font=f)
        if cur and cw + sp + w > width: lines.append((cur, cw)); cur, cw = [], 0
        cw += (sp if cur else 0) + w; cur.append((t, c, w))
    lines.append((cur, cw))
    lh, pad = int(size * 1.2), stroke + 14
    widest = max(l[1] for l in lines)
    img = Image.new("RGBA", (int(widest) + 2 * pad, lh * len(lines) + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for ci in range(2):                                     # outlines first so they never cover letters
        for i, (ws, lw) in enumerate(lines):
            x = pad + (widest - lw) / 2; y = pad + lh * i + lh / 2
            for t, c, w in ws:
                if ci == 0: d.text((x, y), t, font=f, fill=(0, 0, 0), anchor="lm", stroke_width=stroke, stroke_fill=(0, 0, 0))
                else: d.text((x, y), t, font=f, fill=c, anchor="lm")
                x += w + sp
    return img, widest

def fit(words, size, width):
    while size > 50:
        img, widest = block(words, size, width)
        if widest <= width: return img, widest
        size -= 6
    return block(words, size, width)

def pop(age, strong):
    """Scale of a caption that springs in over ~0.2 s."""
    lo = .72 if strong else .86
    if age >= .3: return 1.0
    x = max(0.0, age) / .3
    return 1 + (lo - 1) * float(np.exp(-6 * x) * np.cos((9 if strong else 6) * x))

def paste(img, pic, cx, cy, scale):
    if scale != 1: pic = pic.resize((max(1, int(pic.width * scale)), max(1, int(pic.height * scale))), Image.BILINEAR)
    img.paste(pic, (int(cx - pic.width / 2), int(cy - pic.height / 2)), pic)

def caption(img, group, t, stats, card=False):
    words = tuple((re.sub(r"[,.:]$", "", w[2]).upper() if not w[2].endswith("?") else w[2].upper(), w[3] or WHITE) for w in group)
    strong = card or any(w[3] for w in group)
    pic, widest = fit(words, 150 if card else 128 if strong else 104, CAP_W)
    stats["max_caption"] = max(stats["max_caption"], widest)
    s = pop(t - group[0][0] + .05, strong)
    cy = H / 2 if card else CAP_BOTTOM - pic.height / 2
    paste(img, pic, W / 2, cy, s)

def hook(img, text, t):
    rows = text.split("\n")
    y = 300
    for i, row in enumerate(rows):
        pic, _ = fit(((row, ORANGE if i else WHITE),), 158, 940)
        paste(img, pic, W / 2, y + pic.height / 2, pop(t + .05, True)); y += pic.height - 34
