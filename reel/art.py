"""Drawing primitives. Everything is original and procedural: no stock images."""
import math, random
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

CW, CH = 1188, 2112            # working canvas (10% larger than output, for camera moves)
AMBER = (255, 190, 92)
INK = (7, 10, 18)
FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"

@lru_cache(None)
def font(size):
    return ImageFont.truetype(str(FONTS / "Anton-Regular.ttf"), size)

def noise(w, h, cell, seed):
    rng = np.random.default_rng(seed)
    small = (rng.random((h // cell + 2, w // cell + 2)) * 255).astype("uint8")
    return np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC), float) / 255

def sky(stops, seed=1, clouds=0.18, size=(CW, CH)):
    w, h = size
    ys = np.linspace(0, 1, h)
    pos = [s[0] for s in stops]
    col = np.stack([np.interp(ys, pos, [s[1][i] for s in stops]) for i in range(3)], 1)
    a = np.repeat(col[:, None, :], w, 1)
    n = noise(w, h, 260, seed) * .65 + noise(w, h, 90, seed + 1) * .35
    a = a * (1 + (n[..., None] - .5) * 2 * clouds)
    a += (noise(w, h, 3, seed + 2)[..., None] - .5) * 9      # painterly grain
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))

@lru_cache(256)
def glow_sprite(r, color, strength):
    y, x = np.mgrid[-r:r, -r:r] / r
    a = np.clip(1 - np.sqrt(x * x + y * y), 0, 1) ** 2 * strength
    return Image.fromarray(a.astype("uint8")), Image.new("RGB", (2 * r, 2 * r), color)

def glow(img, x, y, r, color=AMBER, strength=200):
    mask, fill = glow_sprite(int(r), color, int(strength))
    img.paste(fill, (int(x - r), int(y - r)), mask)

def layer():
    return Image.new("RGBA", (CW, CH), (0, 0, 0, 0))

def smooth(size, fn, scale=2):
    """Draw at 2x, shrink: clean anti-aliased edges."""
    im = Image.new("RGBA", (size[0] * scale, size[1] * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fn(Pen(d, scale))
    return im.resize(size, Image.LANCZOS)

class Pen:
    def __init__(s, d, k): s.d, s.k = d, k
    def pts(s, p): return [(x * s.k, y * s.k) for x, y in p]
    def box(s, b): return [v * s.k for v in b]
    def poly(s, p, f): s.d.polygon(s.pts(p), fill=f)
    def line(s, p, f, w): s.d.line(s.pts(p), fill=f, width=int(w * s.k), joint="curve")
    def oval(s, b, f, o=None, w=0): s.d.ellipse(s.box(b), fill=f, outline=o, width=int(w * s.k))
    def rect(s, b, f, r=0, o=None, w=0):
        s.d.rounded_rectangle(s.box(b), r * s.k, fill=f, outline=o, width=int(w * s.k))
    def arc(s, b, a0, a1, f, w): s.d.arc(s.box(b), a0, a1, fill=f, width=int(w * s.k))
    def text(s, xy, t, size, f, anchor="mm"):
        s.d.text((xy[0] * s.k, xy[1] * s.k), t, font=font(int(size * s.k)), fill=f, anchor=anchor)

def rim(sprite, color=(130, 170, 210), dx=5, dy=4, amount=.85):
    """Backlight: tint the edge facing the light."""
    a = sprite.getchannel("A")
    shifted = Image.new("L", a.size, 0); shifted.paste(a, (dx, dy))
    edge = np.clip(np.asarray(a, float) - np.asarray(shifted, float), 0, 255) * amount
    out = sprite.copy()
    out.paste(Image.new("RGB", a.size, color), (0, 0), Image.fromarray(edge.astype("uint8")))
    out.putalpha(a)
    return out

# ---------- reusable objects ----------
@lru_cache(None)
def ship(sail=(150, 158, 172), torn=True):
    def f(p):
        hull = (10, 12, 20, 255)
        p.poly([(30, 560), (770, 540), (710, 650), (640, 680), (150, 680), (80, 640)], hull)
        p.line([(40, 565), (765, 546)], (70, 82, 100), 8)
        p.line([(660, 545), (850, 440)], hull, 12)
        for x, top in ((230, 90), (470, 30)):
            p.line([(x, 560), (x, top)], hull, 16)
            for i, (y, half) in enumerate(((top + 40, 75), (top + 170, 110), (top + 320, 135))):
                p.line([(x - half - 15, y), (x + half + 15, y)], hull, 9)
                belly = 34
                pts = [(x - half, y + 6), (x + half, y + 6), (x + half - 8, y + 105), (x + belly, y + 122)]
                pts += [(x - 20, y + 80), (x - 45, y + 112)] if torn and i == 1 else []
                pts += [(x - half + 8, y + 105)]
                p.poly(pts, sail + (235,))
                p.line([(x, y + 6), (x + belly, y + 115)], (105, 112, 128, 255), 4)
        p.poly([(478, 32), (560, 52), (478, 72)], (120, 40, 40, 255))
        p.line([(230, 90), (850, 440)], hull, 3); p.line([(470, 30), (40, 555)], hull, 3)
    return rim(smooth((870, 700), f))

def person(kind="man", color=(12, 15, 24), light=(255, 176, 90)):
    """Silhouette figure, 300x620."""
    def f(p):
        c = color + (255,)
        p.line([(125, 420), (110, 600)], c, 42); p.line([(175, 420), (195, 600)], c, 42)
        if kind == "woman":
            p.poly([(105, 200), (195, 200), (255, 590), (45, 590)], c)
        else:
            p.poly([(92, 205), (208, 205), (225, 450), (75, 450)], c)
        p.line([(105, 225), (65, 340), (72, 410)], c, 34); p.line([(195, 225), (235, 340), (228, 410)], c, 34)
        p.oval((95, 80, 205, 205), c)
        if kind == "man":
            p.poly([(82, 112), (218, 112), (190, 98), (182, 62), (118, 62), (110, 98)], c)
        if kind == "woman":
            p.oval((165, 70, 230, 135), c)
    return rim(smooth((300, 620), f), light, 6, 3, .8)

def barrel(w=240, h=320, lit=(176, 112, 62)):
    def f(p):
        p.poly([(30, 10), (w - 30, 10), (w - 4, h / 2), (w - 30, h - 10), (30, h - 10), (4, h / 2)], (74, 44, 28, 255))
        for i in range(1, 6):
            x = 30 + i * (w - 60) / 6
            p.line([(x, 14), (x + (x - w / 2) * .18, h / 2), (x, h - 14)], (48, 28, 18, 255), 4)
        for y in (38, 90, h - 90, h - 38):
            p.line([(16, y), (w - 16, y)], (28, 30, 36, 255), 17)
        p.line([(44, 24), (22, h / 2), (44, h - 24)], lit + (200,), 9)
    return smooth((w, h), f)

def planks(img, y0, base=(52, 32, 24), seed=3, vertical=False):
    d, r = ImageDraw.Draw(img), random.Random(seed)
    step = 120
    if vertical:
        for x in range(0, img.width, step):
            v = r.randint(-9, 9)
            d.rectangle([x, 0, x + step, y0], fill=tuple(max(0, c + v) for c in base))
            d.line([x, 0, x, y0], fill=(14, 9, 8), width=7)
            for _ in range(9):
                gx, gy = x + r.randint(10, 108), r.randint(0, y0)
                d.line([gx, gy, gx + r.randint(-5, 5), gy + r.randint(50, 190)],
                       fill=tuple(int(c * .65) for c in base), width=3)
    else:
        horizon = y0
        d.rectangle([0, horizon, img.width, img.height], fill=base)
        for i in range(-10, 21):
            d.line([img.width / 2 + i * 55, horizon, img.width / 2 + i * 330, img.height], fill=(16, 10, 9), width=6)
