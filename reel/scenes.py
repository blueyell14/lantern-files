"""Shot library. scene(args, rng) -> Shot(background, draw(canvas, t, progress), particles, fog)."""
import math, random
from dataclasses import dataclass
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from .art import *

@dataclass
class Shot:
    bg: Image.Image
    draw: callable
    particles: str = "dust"
    fog: float = 0.0

def put(c, sprite, x, y, angle=0):
    if angle:
        sprite = sprite.rotate(angle, Image.BICUBIC, expand=True)
    c.paste(sprite, (int(x - sprite.width / 2), int(y - sprite.height / 2)), sprite)

def waves(c, t, y0, storm=1.0):
    d = ImageDraw.Draw(c)
    cols = [(26, 58, 82), (17, 42, 64), (10, 27, 45), (6, 16, 30)]
    for i, col in enumerate(cols):
        base, amp = y0 + i * 130, (14 + 9 * i) * storm
        pts = [(x, base + amp * math.sin(x / (95 + 30 * i) + t * (1.3 + .35 * i) + i * 2)
                + amp * .4 * math.sin(x / 37 - t * 2.1)) for x in range(0, CW + 24, 24)]
        d.polygon(pts + [(CW, CH), (0, CH)], fill=col)
        d.line(pts, fill=tuple(v + 30 for v in col), width=4)

def moon(img, x, y, r=78):
    glow(img, x, y, r * 4.5, (150, 185, 215), 120)
    d = ImageDraw.Draw(img)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(228, 232, 222))
    for dx, dy, s in ((-25, -10, 18), (20, 24, 13), (16, -34, 9)):
        d.ellipse([x + dx - s, y + dy - s, x + dx + s, y + dy + s], fill=(208, 213, 207))

NIGHT = ((0, (5, 9, 22)), (.45, (22, 49, 78)), (.56, (62, 94, 112)), (1, (5, 12, 24)))
STORM = ((0, (6, 8, 14)), (.4, (32, 40, 56)), (.56, (70, 74, 84)), (1, (5, 8, 16)))
DUSK = ((0, (20, 18, 46)), (.4, (96, 52, 78)), (.55, (228, 128, 82)), (1, (12, 14, 30)))

def sea(a, rng):
    storm = a.get("storm", 0)
    bg = sky(STORM if storm else DUSK if a.get("dusk") else NIGHT, a.get("seed", 4), .3 if storm else .16)
    if not storm:
        moon(bg, a.get("moon_x", 850), 430)
    s = ship(); scale = a.get("scale", .95)
    s = s.resize((int(s.width * scale), int(s.height * scale)), Image.LANCZOS)
    def draw(c, t, p):
        x = a.get("x", 600) + a.get("drift", 90) * (p - .5)
        bob = math.sin(t * (2.2 if storm else 1.2))
        put(c, s, x, a.get("y", 960) + 14 * bob, (5 if storm else 1.8) * bob)
        waves(c, t, 1200, 2.4 if storm else 1)
        if storm and (t * 1.3) % 2.6 < .12:
            d = ImageDraw.Draw(c)
            d.line([(300, 0), (360, 260), (320, 300), (420, 620)], fill=(225, 235, 255), width=7)
    return Shot(bg, draw, "rain" if storm else "mist", a.get("fog", .5))

def fogship(a, rng):
    bg = sky(((0, (16, 24, 36)), (.55, (92, 110, 122)), (1, (10, 18, 28))), 9, .2)
    s = ship(sail=(120, 132, 146))
    def draw(c, t, p):
        k = a.get("start", .8) + .35 * p
        ss = s.resize((int(s.width * k), int(s.height * k)), Image.BILINEAR)
        fade = a.get("fade", 0) * p
        ss.putalpha(ss.getchannel("A").point(lambda v: int(v * (1 - fade * .92))))
        put(c, ss, 594, 990 + 10 * math.sin(t), 1.5 * math.sin(t * .9))
        waves(c, t, 1220, .8)
    return Shot(bg, draw, "mist", 1.0)

def deck(a, rng):
    """On board: mast, rails, ship's wheel; optional boarding sailors."""
    bg = sky(NIGHT, 12, .2); moon(bg, 300, 420, 64)
    d = ImageDraw.Draw(bg)
    for y in (1090, 1100):
        d.rectangle([0, 1180, CW, 1200], fill=(20, 40, 58))
    planks(bg, 1240, (48, 33, 27))
    d.rectangle([0, 1080, CW, 1112], fill=INK)
    for x in range(30, CW, 110):
        d.rectangle([x, 1100, x + 24, 1250], fill=INK)
    d.rectangle([150, 0, 205, 1280], fill=(12, 10, 14))
    d.line([150, 200, 0, 1090], fill=INK, width=6); d.line([205, 300, 700, 1090], fill=INK, width=6)
    def wheel_art(p):
        c = (15, 13, 17, 255)
        p.oval((60, 60, 440, 440), None, c, 34); p.oval((205, 205, 295, 295), c)
        for i in range(8):
            an = i * math.pi / 4
            p.line([(250, 250), (250 + 235 * math.cos(an), 250 + 235 * math.sin(an))], c, 18)
    wheel = rim(smooth((500, 500), wheel_art))
    man = person("man")
    def draw(c, t, p):
        if a.get("wheel"):
            glow(c, 640, 960, 340, AMBER, 70)
            put(c, wheel, 640, 1000, 28 * math.sin(t * 1.3) + 14 * math.sin(t * 3.1))
            ImageDraw.Draw(c).rectangle([622, 1200, 660, 1380], fill=INK)
        if a.get("sailors"):
            for i, (x, delay) in enumerate(((430, 0), (690, .18), (930, .34))):
                q = min(1, max(0, (p - delay) * 2.2))
                y = 1500 - 420 * (1 - (1 - q) ** 3) + 6 * math.sin(t * 3 + i)
                if q: put(c, man, x, y)
            glow(c, 470, 1060 - 120 * p + 10 * math.sin(t * 3), 260, AMBER, 150)
    return Shot(bg, draw, "mist", .45)

def family(a, rng):
    bg = sky(DUSK, 21, .2)
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 1180, CW, 1240], fill=(30, 34, 52))
    s = ship(sail=(200, 170, 150), torn=False).resize((560, 450), Image.LANCZOS)
    bg.paste(s, (560, 770), s)
    planks(bg, 1290, (38, 26, 26))
    cap = person("man"); wife = person("woman")
    child = person("woman").resize((160, 330), Image.LANCZOS)
    def draw(c, t, p):
        sway = 3 * math.sin(t * 1.7)
        put(c, cap, 330, 1030 + sway); put(c, wife, 570, 1045 - sway)
        put(c, child, 460, 1190 + 2 * sway)
        d = ImageDraw.Draw(c)
        for x, label, on in ((330, "CAPTAIN", .05), (570, "HIS WIFE", .3), (460, "AGE 2", .55)):
            if p > on:
                y = 1390 if label == "AGE 2" else 660
                d.text((x, y), label, font=font(52), fill=AMBER, anchor="mm", stroke_width=5, stroke_fill=INK)
    return Shot(bg, draw, "dust", .2)

def vanish(a, rng):
    """Ten figures fade out one by one."""
    bg = sky(((0, (4, 6, 14)), (.6, (30, 46, 66)), (1, (4, 6, 12))), 31, .25)
    man = person("man", light=(120, 190, 220)).resize((190, 393), Image.LANCZOS)
    spots = [(200 + i * 200, 850) for i in range(5)] + [(200 + i * 200, 1200) for i in range(5)]
    order = list(range(10)); rng.shuffle(order)
    def draw(c, t, p):
        left = 0
        for i, (x, y) in enumerate(spots):
            q = min(1, max(0, p * 1.35 * 10 - order[i] - 1))
            if q < 1:
                left += 1
                s = man.copy(); s.putalpha(s.getchannel("A").point(lambda v: int(v * (1 - q))))
                put(c, s, x, y - 60 * q)
        ImageDraw.Draw(c).text((594, 660), str(left), font=font(280), fill=AMBER, anchor="mm",
                               stroke_width=8, stroke_fill=INK)
    return Shot(bg, draw, "mist", .6)

def _room(seed, warm=(58, 36, 26)):
    bg = Image.new("RGB", (CW, CH), INK)
    planks(bg, 1420, warm, seed, vertical=True)
    planks(bg, 1420, (34, 21, 17), seed)
    return bg

def candle(c, x, y, t):
    d = ImageDraw.Draw(c)
    fl = math.sin(t * 17) * 4 + math.sin(t * 7.3) * 5
    glow(c, x, y - 40, 430 + fl * 4, AMBER, 115)
    d.rectangle([x - 22, y, x + 22, y + 130], fill=(214, 200, 164))
    d.polygon([(x - 17, y - 8), (x + fl, y - 72), (x + 17, y - 8), (x, y + 2)], fill=(255, 196, 92))
    d.ellipse([x - 7, y - 30, x + 7, y - 4], fill=(255, 244, 200))

def cabin(a, rng):
    bg = _room(5)
    d = ImageDraw.Draw(bg)
    d.ellipse([730, 440, 1010, 720], fill=(22, 18, 20)); d.ellipse([755, 465, 985, 695], fill=(38, 68, 96))
    d.rectangle([80, 1120, 1110, 1180], fill=(86, 52, 32))
    for x in (140, 1010):
        d.rectangle([x, 1180, x + 46, 1560], fill=(46, 28, 20))
    def things(p):
        # rag doll
        p.oval((40, 40, 130, 130), (196, 160, 128, 255))
        p.arc((35, 30, 135, 130), 180, 360, (130, 60, 44, 255), 24)
        p.oval((62, 75, 74, 87), INK); p.oval((96, 75, 108, 87), INK)
        p.poly([(85, 120), (150, 260), (20, 260)], (128, 62, 70, 255))
        # pipe, cup, folded cloth
        p.rect((220, 200, 330, 262), (112, 124, 128, 255), 10); p.arc((310, 210, 360, 250), 270, 90, (112, 124, 128, 255), 10)
        p.rect((420, 205, 620, 262), (176, 168, 150, 255), 14); p.line([(430, 232), (610, 232)], (130, 122, 108), 6)
    props = smooth((660, 270), things)
    def draw(c, t, p):
        c.paste(props, (170, 852), props)
        candle(c, 930, 990, t)
        d = ImageDraw.Draw(c); sway = 36 * math.sin(t * 1.1)
        d.line([430, 0, 430 + sway, 500], fill=(20, 18, 20), width=7)
        glow(c, 430 + sway, 540, 250, AMBER, 90)
        d.rounded_rectangle([395 + sway, 500, 465 + sway, 590], 16, fill=(255, 188, 88), outline=INK, width=8)
    return Shot(bg, draw, "dust", .1)

def pantry(a, rng):
    bg = _room(8, (48, 34, 28))
    d = ImageDraw.Draw(bg)
    for y in (760, 1080, 1400):
        d.rectangle([60, y, 1130, y + 34], fill=(88, 56, 34))
        x = 90
        while x < 1030:
            w, h = rng.randint(110, 190), rng.randint(140, 240)
            kind = rng.choice(["sack", "crate", "jar"])
            if kind == "sack":
                d.rounded_rectangle([x, y - h, x + w, y], 55, fill=(150, 128, 92))
                d.line([x + 30, y - h + 32, x + w - 30, y - h + 32], fill=(90, 70, 48), width=8)
            elif kind == "crate":
                d.rectangle([x, y - h, x + w, y], fill=(112, 76, 46), outline=(50, 32, 20), width=9)
                d.line([x, y - h, x + w, y], fill=(50, 32, 20), width=9)
            else:
                d.rounded_rectangle([x + 15, y - h, x + w - 15, y], 30, fill=(62, 92, 88), outline=(150, 180, 170), width=5)
                d.rectangle([x + 30, y - h - 22, x + w - 30, y - h + 6], fill=(60, 40, 28))
            x += w + 22
    def draw(c, t, p):
        candle(c, 1050, 540, t)
    return Shot(bg, draw, "dust")

def hold(a, rng):
    bg = _room(14, (38, 26, 24))
    b = barrel()
    for row, (y, n) in enumerate(((700, 5), (1000, 5), (1300, 5))):
        for i in range(n):
            bg.paste(b, (i * 250 - 40 + row % 2 * 90, y), b)
    shade = Image.new("RGB", bg.size, INK)
    bg = Image.blend(bg, shade, .22)
    big = barrel(380, 500)
    def draw(c, t, p):
        c.paste(big, (400, 930), big)
        glow(c, 240 + 25 * math.sin(t), 660, 560, AMBER, 95)
        if a.get("fumes"):
            for i in range(34):
                q = (t * .22 + i / 34) % 1
                x = 590 + math.sin(i * 7.1 + t) * 130 * q + (i % 5 - 2) * 40
                glow(c, x, 940 - 760 * q, 60 + 170 * q, (150, 220, 150), 95 * (1 - q))
            if p > .55:
                ImageDraw.Draw(c).text((594, 660), "?", font=font(330), fill=AMBER, anchor="mm",
                                       stroke_width=10, stroke_fill=INK)
    return Shot(bg, draw, "dust", .2)

def davits(a, rng):
    """Where the lifeboat should be."""
    bg = sky(NIGHT, 17, .2); moon(bg, 920, 380, 56)
    planks(bg, 1280, (44, 30, 26))
    d = ImageDraw.Draw(bg)
    for x, s in ((230, 1), (960, -1)):
        d.line([x, 1330, x, 760], fill=INK, width=38)
        d.arc([min(x, x + s * 220), 650, max(x, x + s * 220), 870], 180, 360, fill=INK, width=38)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        for i, x in enumerate((450, 740)):
            end = x + 45 * math.sin(t * 2 + i * 2)
            d.line([(x, 660), ((x + end) / 2 + 12, 870), (end, 1080)], fill=(170, 140, 96), width=13)
            for k in (-14, 0, 14):
                d.line([(end, 1080), (end + k, 1135)], fill=(170, 140, 96), width=5)
        pts = [(330, 1180), (860, 1180), (780, 1275), (410, 1275), (330, 1180)]
        for i in range(len(pts) - 1):          # dashed outline of the missing boat
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            n = int(math.hypot(x1 - x0, y1 - y0) // 45) + 1
            for k in range(n):
                u, v = k / n, (k + .55) / n
                if (i + k / n) / 4 <= p * 2:
                    d.line([x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, x0 + (x1 - x0) * v, y0 + (y1 - y0) * v], fill=AMBER, width=9)
    return Shot(bg, draw, "mist", .35)

def pump(a, rng):
    bg = _room(23, (34, 30, 32))
    def parts(p):
        iron, hi = (58, 64, 74, 255), (150, 162, 176, 255)
        p.rect((60, 150, 190, 640), iron, 18); p.line([(82, 170), (82, 620)], hi, 9)
        for y in (190, 380, 600): p.rect((40, y, 210, y + 30), (32, 34, 40, 255), 8)
        p.line([(125, 150), (125, 40)], iron, 26)
    body = rim(smooth((260, 660), parts), AMBER)
    def rod(p):
        p.rect((40, 20, 90, 480), (90, 96, 108, 255), 20); p.oval((15, 450, 115, 540), (90, 96, 108, 255))
    piston = rim(smooth((130, 560), rod), AMBER)
    def draw(c, t, p):
        glow(c, 600, 760, 620, AMBER, 80)
        c.paste(body, (330, 560), body)
        put(c, piston, 800, 1080, 74)
        d = ImageDraw.Draw(c)
        for x, y in ((650, 1230), (720, 1260), (905, 1215), (840, 1275)):
            d.ellipse([x, y, x + 42, y + 30], fill=(140, 150, 164), outline=INK, width=6)
        level = 1420 - 300 * p
        water = Image.new("RGBA", c.size, (0, 0, 0, 0)); w = ImageDraw.Draw(water)
        pts = [(x, level + 14 * math.sin(x / 90 + t * 3)) for x in range(0, CW + 30, 30)]
        w.polygon(pts + [(CW, CH), (0, CH)], fill=(30, 96, 120, 175))
        w.line(pts, fill=(140, 210, 220, 230), width=6)
        c.paste(water, (0, 0), water)
    return Shot(bg, draw, "drip")

def logbook(a, rng):
    bg = _room(27, (50, 30, 20))
    lines = a.get("text", ["Log", "25 November 1872"])
    def page(p):
        p.rect((0, 0, 900, 880), (70, 40, 26, 255), 24)
        p.rect((28, 28, 872, 852), (222, 204, 164, 255), 8)
        p.line([(450, 30), (450, 850)], (150, 128, 96), 6)
        r = random.Random(2)
        for side in (60, 485):
            for y in range(500, 810, 52):
                x = side
                while x < side + 330:
                    w = r.randint(22, 70)
                    p.line([(x, y), (x + w / 3, y - r.randint(3, 10)), (x + w * .66, y + 2), (x + w, y - 4)], (88, 66, 48), 3)
                    x += w + 16
    book = smooth((900, 880), page)
    def draw(c, t, p):
        im = book.copy(); d = ImageDraw.Draw(im)
        full = "\n".join(lines)
        shown = full[:int(len(full) * min(1, p * 1.8))]
        d.multiline_text((450, 260), shown, font=font(66), fill=(60, 22, 16), anchor="mm", align="center",
                         stroke_width=4, stroke_fill=(222, 204, 164))
        put(c, im.resize((738, 722), Image.LANCZOS), 594, 990, 2.5)
        candle(c, 1080, 1330, t)
    return Shot(bg, draw, "dust")

def chart(a, rng):
    """Old map: New York -> Azores."""
    bg = sky(((0, (172, 146, 104)), (1, (140, 112, 78))), 33, .22)
    d = ImageDraw.Draw(bg)
    for x in range(0, CW, 160): d.line([x, 0, x, CH], fill=(132, 106, 76), width=3)
    for y in range(0, CH, 160): d.line([0, y, CW, y], fill=(132, 106, 76), width=3)
    d.polygon([(0, 180), (250, 330), (210, 560), (330, 640), (240, 760), (110, 900), (150, 1150), (0, 1300)], fill=(92, 80, 52))
    d.polygon([(1188, 300), (930, 420), (1010, 620), (870, 700), (1000, 820), (890, 960), (1188, 1180)], fill=(92, 80, 52))
    for x, y in ((650, 850), (700, 880), (745, 845)):
        d.ellipse([x - 16, y - 10, x + 16, y + 12], fill=(68, 56, 36))
    for x, y, s in ((330, 725, "NEW YORK"), (690, 940, "AZORES"), (900, 540, "EUROPE"), (500, 1180, "ATLANTIC OCEAN")):
        d.text((x, y), s, font=font(52), fill=(52, 36, 24), anchor="mm")
    cx, cy = 900, 1330
    for i in range(8):
        an = i * math.pi / 4; r = 120 if i % 2 == 0 else 60
        d.line([cx, cy, cx + r * math.cos(an), cy + r * math.sin(an)], fill=(70, 44, 30), width=9)
    mini = ship().resize((170, 137), Image.LANCZOS)
    def point(u):
        return ((1 - u) ** 2 * 270 + 2 * u * (1 - u) * 480 + u * u * 690,
                (1 - u) ** 2 * 660 + 2 * u * (1 - u) * 560 + u * u * 850)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        end = min(1, p * 1.25)
        for k in range(int(end * 26)):
            x0, y0 = point(k / 26); x1, y1 = point((k + .55) / 26)
            d.line([x0, y0, x1, y1], fill=(140, 30, 26), width=11)
        x, y = point(end); put(c, mini, x, y - 40 + 4 * math.sin(t * 3))
        if end >= 1:
            r = 55 + 14 * math.sin(t * 5)
            d.ellipse([690 - r, 850 - r, 690 + r, 850 + r], outline=(150, 28, 24), width=9)
    return Shot(bg, draw, "dust")

def lifeboat(a, rng):
    bg = sky(STORM, 41, .3)
    s = ship(sail=(110, 116, 130)).resize((520, 418), Image.LANCZOS)
    def art(p):
        for x in (130, 205, 285, 360):
            p.oval((x - 25, 25, x + 25, 80), (10, 12, 20, 255)); p.poly([(x - 40, 140), (x, 68), (x + 40, 140)], (10, 12, 20, 255))
        p.poly([(20, 120), (500, 120), (420, 215), (100, 215)], (34, 22, 18, 255))
        p.line([(22, 124), (498, 124)], (130, 96, 66), 10)
    boat = rim(smooth((520, 230), art), (150, 190, 215))
    def draw(c, t, p):
        away = 150 * p if a.get("adrift") else 0
        put(c, s, 270 - away, 920 + 12 * math.sin(t), 3 * math.sin(t))
        waves(c, t, 1120, 1.8)
        bx, by = 680 + away, 1190 + 30 * math.sin(t * 2.2)
        d = ImageDraw.Draw(c)
        if a.get("adrift") and p > .45:
            d.line([(360 - away, 1030), (440 - away, 1200)], fill=(180, 150, 104), width=8)
            d.line([(bx - 250, by), (bx - 330, by + 90)], fill=(180, 150, 104), width=8)
        else:
            d.line([(360, 1030), ((360 + bx - 250) / 2, by + 70), (bx - 250, by)], fill=(180, 150, 104), width=8)
        put(c, boat, bx, by, 7 * math.sin(t * 2.2 + 1))
        waves(c, t + 2, 1330, 1.6)
    return Shot(bg, draw, "rain", .3)

@lru_cache(None)
def narrator_sprite(mouth, blink, pose):
    """The recurring host: 'the Lantern Keeper', hooded, face lit from below."""
    def f(p):
        cloak, deep = (24, 32, 52, 255), (8, 10, 18, 255)
        p.poly([(200, 560), (600, 560), (790, 1150), (800, 1500), (0, 1500), (10, 1150)], cloak)
        p.poly([(400, 40), (560, 110), (640, 300), (630, 520), (520, 660), (280, 660), (170, 520), (160, 300), (240, 110)], cloak)
        p.oval((228, 170, 572, 640), deep)
        p.oval((270, 240, 530, 590), (150, 100, 78, 255))
        p.poly([(262, 330), (280, 230), (400, 200), (520, 230), (540, 330), (470, 285), (330, 285)], deep)
        p.poly([(285, 470), (330, 545), (400, 575), (470, 545), (515, 470), (505, 540), (400, 605), (295, 540)], (214, 150, 104, 255))
        for x in (345, 455):
            if blink:
                p.arc((x - 30, 350, x + 30, 390), 10, 170, (255, 214, 150), 9)
            else:
                p.oval((x - 29, 352, x + 29, 392), (255, 232, 190, 255))
                p.oval((x - 12, 357, x + 12, 389), (60, 30, 18, 255))
                p.oval((x - 9, 361, x - 1, 369), (255, 255, 240, 255))
        lift = [0, 12, -8][pose]
        p.line([(305, 335 - lift), (385, 340 + lift / 2)], (30, 16, 14), 15)
        p.line([(415, 340 + lift / 2), (495, 335 - lift)], (30, 16, 14), 15)
        p.line([(402, 385), (388, 452), (415, 458)], (104, 62, 48), 9)
        if mouth == 0:
            p.arc((355, 470, 445, 515), 20, 160, (62, 24, 24), 9)
        else:
            h, w = [0, 22, 42, 66, 52][mouth], [0, 40, 48, 52, 30][mouth]
            p.oval((400 - w, 500 - h * .35, 400 + w, 500 + h * .75), (52, 16, 22, 255))
            if mouth in (2, 3): p.rect((400 - w * .6, 500 - h * .3, 400 + w * .6, 500 - h * .08), (226, 214, 190, 255), 4)
        hx, hy = [(150, 900), (95, 720), (240, 800)][pose]
        p.line([(230, 650), (90, 850), (hx, hy)], deep, 112); p.line([(230, 650), (90, 850), (hx, hy)], cloak, 92)
        p.oval((hx - 44, hy - 44, hx + 44, hy + 44), (170, 114, 86, 255))
        p.line([(570, 650), (720, 850), (660, 870)], deep, 112); p.line([(570, 650), (720, 850), (660, 870)], cloak, 92)
        p.line([(655, 870), (655, 915)], (90, 72, 50), 10)
        p.rect((600, 910, 710, 1075), (255, 190, 90, 255), 24, (60, 44, 30), 14)
        p.line([(655, 915), (655, 1070)], (110, 76, 40), 8)
        p.oval((615, 840, 700, 915), (170, 114, 86, 255))
    return rim(smooth((800, 1500), f), (120, 175, 215), 9, 5, .9)

def narrator(a, rng):
    bg = sky(((0, (4, 7, 18)), (.55, (26, 48, 70)), (1, (6, 10, 20))), 51, .3)
    moon(bg, 930, 340, 60)
    far = ship(sail=(90, 104, 124)).resize((360, 290), Image.LANCZOS)
    def draw(c, t, p):
        put(c, far, 210, 900 + 5 * math.sin(t))
        waves(c, t, 1010, .7)
        m = a.get("_mouth", 0)
        sp = narrator_sprite(m, (t % 3.4) < .12, a.get("pose", 0))
        bob = 7 * math.sin(t * 1.9) - 5 * (m > 1)
        put(c, sp, 594 + 5 * math.sin(t * .8), 1305 + bob, 1.3 * math.sin(t * 1.1))
        glow(c, 594 + 255, 1540 + bob, 520 + 14 * math.sin(t * 9), AMBER, 105)
        glow(c, 594, 1090 + bob, 260, AMBER, 34)
    return Shot(bg, draw, "embers", .25)

def theories(a, rng):
    bg = _room(61, (30, 26, 34))
    items = a.get("items", ["THEORY 1", "THEORY 2", "THEORY 3"])
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        for i, s in enumerate(items):
            q = min(1, max(0, p * 2.6 - i * .5))
            if not q: continue
            x = 594 + (1 - (1 - (1 - q) ** 3)) * 900; y = 640 + i * 260
            d.rounded_rectangle([x - 420, y - 95, x + 420, y + 95], 26, fill=(222, 204, 164), outline=AMBER, width=8)
            d.text((x, y), s, font=font(72), fill=(40, 24, 18), anchor="mm")
    return Shot(bg, draw, "embers", .2)

# --- extra settings so later scary / what-if stories are not stuck at sea ---
def forest(a, rng):
    bg = sky(((0, (4, 8, 16)), (.55, (30, 66, 66)), (1, (3, 10, 10))), 71, .25); moon(bg, 800, 480)
    d = ImageDraw.Draw(bg)
    for depth, col, base in ((0, (20, 44, 46), 1150), (1, (11, 26, 30), 1320), (2, (4, 10, 13), 1540)):
        for x in range(-60, CW + 100, 120):
            h, xx = rng.randint(380, 760), x + rng.randint(-40, 40)
            for k in range(5):
                y = base - h + k * h / 6; w = 30 + k * 25
                d.polygon([(xx, y - 60), (xx - w - 30, y + h / 4), (xx + w + 30, y + h / 4)], fill=col)
            d.rectangle([xx - 14, base - 90, xx + 14, CH], fill=col)
    man = person("man", light=AMBER).resize((200, 413), Image.LANCZOS)
    def draw(c, t, p):
        if a.get("figure"):
            x = 250 + 500 * p; put(c, man, x, 1260 + 8 * math.sin(t * 6)); glow(c, x + 70, 1270, 300, AMBER, 130)
        if a.get("eyes") and p > .35 and (t % 2.7) > .15:
            for x in (840, 900):
                glow(c, x, 1030, 40, (255, 70, 50), 230)
    return Shot(bg, draw, "mist", .9)

def house(a, rng):
    bg = sky(((0, (8, 6, 20)), (.6, (52, 44, 70)), (1, (6, 6, 12))), 81, .3); moon(bg, 250, 420)
    d = ImageDraw.Draw(bg)
    d.polygon([(270, 820), (594, 560), (920, 820)], fill=INK); d.rectangle([310, 810, 880, 1320], fill=(10, 9, 16))
    d.rectangle([760, 600, 830, 780], fill=INK)
    d.polygon([(0, 1330), (594, 1280), (CW, 1340), (CW, CH), (0, CH)], fill=(5, 6, 10))
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        for x, y, on in ((390, 900, 0), (700, 900, .35), (390, 1100, .65)):
            if p >= on:
                glow(c, x + 45, y + 60, 180, AMBER, 100)
                d.rectangle([x, y, x + 90, y + 130], fill=(255, 190, 90))
                d.line([x + 45, y, x + 45, y + 130], fill=INK, width=9); d.line([x, y + 65, x + 90, y + 65], fill=INK, width=9)
        d.rectangle([545, 1110, 645, 1320], fill=(34, 20, 16))
    return Shot(bg, draw, "mist", .8)

def space(a, rng):
    bg = sky(((0, (3, 3, 12)), (.6, (30, 16, 56)), (1, (6, 5, 18))), 91, .5)
    d = ImageDraw.Draw(bg)
    for _ in range(420):
        x, y, s = rng.randrange(CW), rng.randrange(CH), rng.choice([1, 2, 2, 3, 6])
        d.ellipse([x, y, x + s, y + s], fill=(235, 236, 255))
    def art(p):
        p.oval((20, 20, 620, 620), (52, 110, 150, 255))
        for b in ((120, 140, 330, 260), (300, 320, 500, 450), (150, 420, 260, 520)): p.oval(b, (72, 128, 96, 255))
    planet = rim(smooth((640, 640), art), (170, 220, 255), 16, 12)
    def draw(c, t, p):
        put(c, planet, 594, 930 - 50 * p, t * 3)
        if a.get("approach"):
            r = 40 + 190 * p
            glow(c, 970 - 260 * p, 380 + 260 * p, r * 1.6, (255, 120, 60), 220)
            ImageDraw.Draw(c).ellipse([970 - 260 * p - r / 2, 380 + 260 * p - r / 2, 970 - 260 * p + r / 2, 380 + 260 * p + r / 2], fill=(150, 90, 70))
    return Shot(bg, draw, "dust")

# --- lighthouse stories ---
def _tower():
    """Lighthouse with a keepers' house, 560x700; the lamp sits at (280, 92)."""
    def f(p):
        stone, dark = (84, 92, 106, 255), (14, 17, 26, 255)
        p.rect((330, 520, 550, 690), stone); p.poly([(318, 526), (350, 462), (530, 462), (562, 526)], dark)
        p.poly([(228, 150), (332, 150), (352, 690), (208, 690)], (112, 120, 134, 255))
        p.poly([(296, 150), (332, 150), (352, 690), (304, 690)], (70, 78, 92, 255))
        p.rect((206, 140, 354, 158), dark); p.rect((236, 52, 324, 142), (30, 36, 48, 255))
        for x in (236, 280, 324): p.line([(x, 52), (x, 142)], dark, 7)
        p.poly([(224, 56), (280, 8), (336, 56)], dark)
        for y in (260, 400): p.rect((262, y, 288, y + 46), dark, 6)
        p.rect((256, 610, 304, 690), dark, 8)
        for x in (380, 470): p.rect((x, 570, x + 40, 620), dark, 4)
    return rim(smooth((560, 700), f))

def _steamer():
    def f(p):
        c = (9, 11, 18, 255)
        p.poly([(20, 190), (500, 180), (455, 270), (70, 270)], c); p.rect((170, 120, 350, 190), c)
        p.rect((235, 40, 285, 125), c); p.line([(110, 190), (110, 50)], c, 9); p.line([(415, 190), (415, 50)], c, 9)
        for x in (190, 235, 280, 325): p.oval((x - 8, 144, x + 8, 160), (255, 196, 100, 255))
    return rim(smooth((520, 280), f), (130, 170, 210), 4, 3)

def lighthouse(a, rng):
    """Island lighthouse. lit: beam sweeps; steamer: a ship passes; rocket: the ship fires a signal."""
    bg = sky(NIGHT, 101, .28)
    if not a.get("lit"): moon(bg, 220, 420, 56)
    tower, ship_ = _tower(), _steamer()
    def draw(c, t, p):
        if a.get("lit"):
            ang = math.sin(t * .9) * .5
            beam = Image.new("L", c.size, 0); b = ImageDraw.Draw(beam)
            for s in (1, -1):
                for w, v in ((.13, 45), (.07, 70)):
                    b.polygon([(790, 602)] + [(790 + s * 1500 * math.cos(ang * .4 + k), 602 + 1500 * math.sin(ang * .4 + k)) for k in (-w, w)], fill=v)
            c.paste(Image.new("RGB", c.size, (255, 214, 140)), (0, 0), beam)
        d = ImageDraw.Draw(c)
        d.polygon([(330, 1330), (400, 1240), (520, 1200), (590, 1180), (1010, 1180), (1110, 1230), (CW, 1260), (CW, 1500), (300, 1500)], fill=(13, 18, 26))
        d.line([(330, 1330), (400, 1240), (520, 1200), (590, 1180), (1010, 1180), (1110, 1230), (CW, 1260)], fill=(62, 82, 98), width=7)
        c.paste(tower, (510, 510), tower)
        if a.get("lit"):
            glow(c, 790, 602, 330, AMBER, 220); d.ellipse([762, 574, 818, 630], fill=(255, 240, 200))
        if a.get("steamer"):
            x = 130 + 230 * p
            put(c, ship_, x, 1180 + 7 * math.sin(t * 1.3), 1.5 * math.sin(t))
            for k in range(6):
                glow(c, x - 18 * k, 1050 - 32 * k, 50 + 14 * k, (112, 120, 132), 80 - 11 * k)
        waves(c, t, 1270, .9)
        if a.get("rocket"):
            q = min(1, p * 1.7); rx, ry = 340 + 40 * q, 1080 - 520 * q
            if q < 1:
                d.line([(rx - 12, ry + 150), (rx, ry)], fill=(255, 210, 140), width=9); glow(c, rx, ry, 120, AMBER, 210)
            else:
                f = (p - 1 / 1.7) / (1 - 1 / 1.7)
                glow(c, rx, ry, 420, (255, 150, 90), 190 * (1 - f * .7))
                for k in range(12):
                    an, r = k * math.pi / 6, 60 + 130 * f
                    x, y = rx + r * math.cos(an), ry + r * math.sin(an) + 60 * f * f
                    d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(255, 214, 150))
    return Shot(bg, draw, "mist", a.get("fog", .45))

def lamproom(a, rng):
    """The great lens: clean, ready and unlit. Moonlit windows behind."""
    bg = sky(NIGHT, 103, .25); moon(bg, 250, 560, 60)
    d = ImageDraw.Draw(bg)
    for x in (20, 400, 790, 1168): d.rectangle([x - 14, 0, x + 14, 1500], fill=(11, 13, 20))
    for y in (330, 1000): d.rectangle([0, y - 10, CW, y + 10], fill=(11, 13, 20))
    planks(bg, 1480, (44, 34, 32), 9)
    def art(p):
        brass, glass = (150, 108, 56, 255), (112, 156, 172, 235)
        p.poly([(170, 20), (430, 20), (560, 250), (560, 530), (430, 760), (170, 760), (40, 530), (40, 250)], (30, 52, 68, 240))
        for i in range(5):
            h, k = 34, i * 46
            p.poly([(172 - k * .55, 40 + k), (428 + k * .55, 40 + k), (440 + k * .55, 40 + k + h), (160 - k * .55, 40 + k + h)], glass)
            p.poly([(160 - k * .55, 706 - k), (440 + k * .55, 706 - k), (428 + k * .55, 740 - k), (172 - k * .55, 740 - k)], glass)
        for r, col in ((130, glass), (104, (30, 52, 68, 255)), (82, glass), (56, (200, 226, 230, 255))):
            p.oval((300 - r, 390 - r, 300 + r, 390 + r), col)
        for x0, x1 in ((170, 40), (430, 560)): p.line([(x0, 20), (x1, 250), (x1, 530), (x0, 760)], brass, 14)
        p.rect((150, 4, 450, 28), brass, 6); p.rect((150, 752, 450, 786), brass, 6)
        p.poly([(220, 786), (380, 786), (440, 980), (160, 980)], (26, 30, 40, 255)); p.rect((130, 972, 470, 1010), brass, 8)
    lens = rim(smooth((600, 1010), art), (170, 210, 235), 7, 5)
    def draw(c, t, p):
        c.paste(lens, (294, 520), lens)
        x = 380 + 430 * p                                    # a glint of moonlight crosses the glass
        glow(c, x, 800, 170, (205, 232, 245), 120); glow(c, 594, 910, 300, (120, 170, 200), 45)
    return Shot(bg, draw, "dust", .1)

def keepers(a, rng):
    """Three figures on the cliff top; names appear, or they fade one by one."""
    bg = sky(((0, (10, 14, 28)), (.5, (58, 78, 96)), (.62, (120, 112, 104)), (1, (6, 10, 18))), 107, .3)
    d = ImageDraw.Draw(bg)
    d.polygon([(0, 1250), (300, 1215), (900, 1225), (CW, 1260), (CW, CH), (0, CH)], fill=(10, 14, 20))
    far = _tower().resize((240, 300), Image.LANCZOS); bg.paste(far, (640, 930), far)
    man = person("man"); names = a.get("names", [])
    def draw(c, t, p):
        for i, x in enumerate((260, 594, 928)):
            q = min(1, max(0, p * 3.6 - i - .3)) if a.get("fade") else 0
            s = man
            if q:
                s = man.copy(); s.putalpha(s.getchannel("A").point(lambda v: int(v * (1 - q))))
            if q < 1: put(c, s, x, 1010 - 40 * q + 3 * math.sin(t * 1.5 + i))
            if i < len(names) and p > .22 * i:
                ImageDraw.Draw(c).text((x, 650), names[i], font=font(60), fill=AMBER, anchor="mm", stroke_width=6, stroke_fill=INK)
    return Shot(bg, draw, "mist", .5)

def quarters(a, rng):
    """Keepers' room: unmade bunk and a stopped clock. focus: 'clock', 'bed' or 'oilskins'."""
    bg = _room(109, (44, 44, 48)); d = ImageDraw.Draw(bg)
    focus = a.get("focus", "bed")
    def clock(p):
        p.oval((10, 10, 410, 410), (70, 44, 28, 255)); p.oval((42, 42, 378, 378), (222, 210, 178, 255))
        for k in range(12):
            an = k * math.pi / 6
            p.line([(210 + 130 * math.cos(an), 210 + 130 * math.sin(an)), (210 + 152 * math.cos(an), 210 + 152 * math.sin(an))], INK, 9)
        p.line([(210, 210), (150, 150)], INK, 17); p.line([(210, 210), (250, 92)], INK, 11); p.oval((194, 194, 226, 226), INK)
    def bunk(p):
        wood = (92, 60, 38, 255)
        p.rect((0, 40, 44, 470), wood, 6); p.rect((836, 130, 880, 470), wood, 6); p.rect((20, 300, 860, 372), wood, 6)
        p.rect((44, 236, 836, 306), (176, 170, 156, 255), 26); p.rect((62, 178, 262, 258), (206, 200, 184, 255), 34)
        p.poly([(330, 240), (400, 168), (500, 214), (590, 150), (700, 206), (830, 190), (846, 400), (740, 352), (640, 440), (560, 340), (420, 330)], (62, 80, 104, 255))
        for q in ([(400, 180), (450, 320)], [(590, 164), (600, 330)], [(700, 214), (740, 340)]): p.line(q, (38, 50, 68, 255), 8)
    def coat(p):
        oil, deep = (164, 128, 56, 255), (104, 78, 34, 255)
        p.line([(210, 0), (210, 60)], (30, 28, 30, 255), 14)
        p.poly([(130, 70), (290, 70), (350, 160), (390, 450), (326, 460), (300, 260), (330, 720), (90, 720), (120, 260), (94, 460), (30, 450), (70, 160)], oil)
        p.line([(210, 80), (210, 715)], deep, 9); p.poly([(150, 70), (270, 70), (210, 140)], deep)
        for y in (220, 340, 460, 580): p.oval((224, y, 246, y + 22), deep)
    if focus == "oilskins":
        d.rectangle([150, 560, 1040, 600], fill=(80, 54, 36))
        for x in (330, 594, 858): d.rectangle([x - 10, 590, x + 10, 650], fill=(26, 26, 32))
        s = rim(smooth((420, 730), coat), AMBER); pos = (384, 630)
    elif focus == "clock":
        s = rim(smooth((420, 420), clock), AMBER); s = s.resize((620, 620), Image.LANCZOS); pos = (284, 600)
    else:
        small = smooth((420, 420), clock).resize((230, 230), Image.LANCZOS); bg.paste(small, (200, 560), small)
        s = rim(smooth((880, 480), bunk), AMBER); pos = (150, 1010)
    def draw(c, t, p):
        glow(c, 880, 760, 620, AMBER, 60)
        c.paste(s, pos, s)
        candle(c, 1080, 1290, t)
    return Shot(bg, draw, "dust", .1)

def slate(a, rng):
    """A chalk slate. text: lines written up as the shot runs (done: already written)."""
    bg = _room(113, (50, 34, 26)); full = "\n".join(a.get("text", ["15 December", "1900"]))
    def board(p):
        p.rect((0, 0, 840, 720), (106, 70, 42, 255), 20); p.rect((42, 42, 798, 678), (34, 42, 48, 255), 6)
        for y in (190, 330, 470, 610): p.line([(70, y), (770, y)], (54, 64, 70, 255), 4)
    base = rim(smooth((840, 720), board), AMBER)
    def draw(c, t, p):
        im = base.copy(); d = ImageDraw.Draw(im)
        d.multiline_text((420, 330), full[:int(len(full) * (1 if a.get("done") else min(1, .25 + p * 1.6)))], font=font(84), fill=(222, 226, 220), anchor="mm", align="center", spacing=34)
        put(c, im, 594, 960, -2); candle(c, 1070, 1300, t)
    return Shot(bg, draw, "dust")

def landing(a, rng):
    """Cliff landing: twisted rails, shifted block. buoy: torn ropes high above the sea; men: two keepers on the rocks;
    wave: the imagined big wave takes them."""
    bg = sky(STORM if a.get("wave") or a.get("men") else NIGHT, 117, .3)
    d = ImageDraw.Draw(bg)
    rock = [(CW, 420), (900, 470), (820, 640), (700, 700), (660, 900), (470, 960), (400, 1130), (330, 1500), (CW, 1500)]
    d.polygon(rock, fill=(30, 36, 46)); d.line(rock[:-1], fill=(88, 104, 120), width=8)
    r = random.Random(5)
    for _ in range(26):
        x, y = r.randint(720, 1150), r.randint(720, 1400)
        d.line([x, y, x + r.randint(-60, 40), y + r.randint(40, 130)], fill=(18, 22, 30), width=7)
    iron = (128, 136, 148)
    if a.get("buoy"):
        for x in (900, 1010, 1120): d.line([x, 470, x, 330], fill=iron, width=14)
        d.line([(890, 345), (CW, 330)], fill=iron, width=12)
    else:
        for x, dx, y in ((500, -50, 950), (580, 46, 925), (670, -74, 890), (720, 60, 700), (800, 24, 650)):
            d.line([(x, y), (x + dx * .3, y - 80), (x + dx, y - 150)], fill=iron, width=16, joint="curve")
        d.line([(450, 805), (530, 850), (626, 770), (600, 735), (690, 640), (780, 560), (824, 500)], fill=iron, width=13, joint="curve")
        d.polygon([(760, 1010), (960, 960), (1000, 1110), (800, 1165)], fill=(112, 118, 126)); d.polygon([(760, 1010), (960, 960), (930, 925), (738, 972)], fill=(156, 162, 168))
        d.line([(700, 1190), (800, 1165)], fill=(150, 158, 166), width=9)
    man = person("man", light=(150, 190, 215)).resize((120, 248), Image.LANCZOS)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("buoy"):
            for x in (930, 1060):
                sw = 26 * math.sin(t * 2 + x)
                d.line([(x, 345), (x + sw * .5, 430), (x + sw, 530)], fill=(186, 150, 100), width=11)
            d.line([(560, 470), (560, 1270)], fill=AMBER, width=8)
            for y, s in ((470, 1), (1270, -1)): d.polygon([(560, y), (538, y + 36 * s), (582, y + 36 * s)], fill=AMBER)
            d.text((330, 830), "110 FEET", font=font(96), fill=AMBER, anchor="mm", stroke_width=8, stroke_fill=INK)
        if a.get("men") or (a.get("wave") and p < .62):
            for x in (760, 870): put(c, man, x, 590 if x > 800 else 600)
        if a.get("wave"):
            q = min(1, p * 1.35); e = q * q * (3 - 2 * q)
            top, x0 = 1250 - 900 * e, -500 + 780 * e
            crest = [(0, CH), (0, top + 160), (x0 * .4 + 120, top + 40), (x0 + 330, top), (x0 + 560, top + 70), (x0 + 660, top + 210),
                     (x0 + 560, top + 170), (x0 + 480, top + 260), (x0 + 560, top + 520), (x0 + 860, 1330), (CW, 1400), (CW, CH)]
            d.polygon(crest, fill=(24, 62, 84)); d.line(crest[1:10], fill=(196, 216, 224), width=16, joint="curve")
            for k in range(26):
                x = x0 + 380 + (k * 53 % 420); y = top - 20 + (k * 37 % 260) - 50 * math.sin(t * 5 + k)
                s = 6 + k % 5 * 4; d.ellipse([x - s, y - s, x + s, y + s], fill=(206, 224, 230))
        waves(c, t, 1290, 2 if a.get("wave") or a.get("men") else 1.1)
    return Shot(bg, draw, "rain" if a.get("wave") or a.get("men") else "mist", .35)

# --- ring stories (what if Earth had rings) ---
RING = (226, 218, 198)

def _ring_band(size, cx, cy, rx, ry, width, seed, alpha=1.0):
    """A banded, grainy ring drawn as concentric ellipses on a transparent layer."""
    im = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = random.Random(seed)
    for k in range(int(width)):
        f = k / width
        a = (70 + 120 * abs(math.sin(f * 11.0 + 1.3)) * (1 - abs(f - .45) * 1.2)) * alpha
        if .62 < f < .67: a *= .15                                 # a gap in the ring
        col = tuple(int(v * (.82 + .18 * math.sin(f * 7))) for v in RING) + (int(max(0, a)),)
        e = rx + k, ry + k * ry / rx
        d.ellipse([cx - e[0], cy - e[1], cx + e[0], cy + e[1]], outline=col, width=2)
    px = im.load()
    for _ in range(int(rx * 6)):                                   # rubble grain
        an = r.random() * 2 * math.pi; k = r.random() * width
        x, y = int(cx + (rx + k) * math.cos(an)), int(cy + (ry + k * ry / rx) * math.sin(an))
        if 0 <= x < size[0] and 0 <= y < size[1]: px[x, y] = (250, 244, 228, int(200 * alpha))
    return im

def _hills(d, ice=False):
    far, near = ((150, 170, 190), (196, 210, 222)) if ice else ((16, 22, 34), (6, 9, 16))
    d.polygon([(0, 1330), (180, 1250), (420, 1300), (640, 1220), (900, 1290), (CW, 1240), (CW, CH), (0, CH)], fill=far)
    d.polygon([(0, 1460), (260, 1390), (560, 1450), (820, 1380), (CW, 1440), (CW, CH), (0, CH)], fill=near)
    if not ice:                                                    # a small village for scale
        for x, h in ((300, 70), (380, 90), (470, 64), (760, 80), (850, 60)):
            d.rectangle([x, 1420 - h, x + 66, 1440], fill=near); d.polygon([(x - 8, 1420 - h), (x + 33, 1380 - h), (x + 74, 1420 - h)], fill=near)

def ringsky(a, rng):
    """Imagined: Earth's ring arching across the sky over hills and a village.
    day: daylight; shadow: the ring's shade sweeps over the land; fall: pieces streak down; ice: a frozen world."""
    day, ice = a.get("day"), a.get("ice")
    if day: stops = ((0, (58, 110, 170)), (.6, (150, 190, 220)), (1, (40, 60, 80)))
    elif ice: stops = ((0, (12, 20, 40)), (.6, (70, 98, 130)), (1, (20, 30, 46)))
    else: stops = ((0, (4, 6, 18)), (.58, (24, 40, 70)), (1, (4, 8, 16)))
    bg = sky(stops, 121, .18 if day else .22)
    d = ImageDraw.Draw(bg)
    if not day:
        for _ in range(300):
            x, y, s = rng.randrange(CW), rng.randrange(1250), rng.choice([1, 2, 2, 3, 5])
            d.ellipse([x, y, x + s, y + s], fill=(230, 232, 250))
    band = _ring_band((CW, CH), 700, 1560, 980, 900, 130, 7, .75 if day else 1)
    bg.paste(band, (0, 0), band)
    if not day:
        for k in range(30): glow(bg, 700 + 1045 * math.cos(-2.6 + k * .06), 1560 + 960 * math.sin(-2.6 + k * .06), 90, RING, 26)
    _hills(d, ice)
    if not day and not ice:
        for x, h in ((300, 70), (380, 90), (760, 80)):
            d.rectangle([x + 22, 1440 - h + 26, x + 44, 1440 - h + 50], fill=AMBER)
    def draw(c, t, p):
        if a.get("shadow"):
            edge = -300 + 1700 * min(1, p * 1.2)
            m = Image.new("L", c.size, 0); md = ImageDraw.Draw(m)
            md.polygon([(-200, 0), (edge, 0), (edge - 420, CH), (-200, CH)], fill=195)
            m = m.filter(ImageFilter.GaussianBlur(40))
            c.paste(Image.new("RGB", c.size, (4, 6, 14)), (0, 0), m)
        if a.get("fall"):
            d = ImageDraw.Draw(c)
            for k in range(5):
                q = (t * .55 + k * .37) % 1.6
                if q > 1: continue
                x0, y0 = 120 + k * 230, 620 + 60 * (k % 3)
                x, y = x0 + 200 * q, y0 + 600 * q
                d.line([(x - 70, y - 220), (x, y)], fill=(255, 214, 160), width=6)
                glow(c, x, y, 60, (255, 170, 90), 200)
    return Shot(bg, draw, "mist" if ice else "dust", .35 if ice else .15)

@lru_cache(None)
def _globe(ancient=False):
    def art(p):
        p.oval((10, 10, 690, 690), (40, 92, 140, 255))
        blobs = ((90, 150, 330, 300), (300, 330, 520, 470), (420, 120, 600, 260), (140, 430, 300, 590)) if ancient else \
                ((120, 140, 330, 260), (300, 320, 500, 450), (150, 420, 260, 520), (430, 160, 590, 300))
        for b in blobs: p.oval(b, (98, 120, 86, 255))
    g = smooth((700, 700), art)
    y, x = np.mgrid[0:700, 0:700] / 700
    shade = np.clip((x * .8 + y * .5 - .55) * 2.2, 0, .85)          # night side, lower right
    dark = Image.fromarray((shade * 255).astype("uint8"))
    g.paste(Image.new("RGB", g.size, (4, 6, 14)), (0, 0), ImageChops.multiply(dark, g.getchannel("A")))
    return rim(g, (170, 220, 255), -10, -8)

def ringworld(a, rng):
    """Earth from space. ring: the full ring; shadow: its shade on the globe; approach: an asteroid closes in and cracks;
    form: debris spreads into a ring; rain: pieces fall back to the surface. tilt: degrees (default 20)."""
    bg = sky(((0, (3, 3, 12)), (.6, (18, 14, 40)), (1, (4, 4, 14))), 131, .4)
    d = ImageDraw.Draw(bg)
    for _ in range(380):
        x, y, s = rng.randrange(CW), rng.randrange(CH), rng.choice([1, 2, 2, 3, 5])
        d.ellipse([x, y, x + s, y + s], fill=(232, 234, 255))
    globe, tilt = _globe(a.get("ancient", False)), a.get("tilt", 20)
    G = (594, 980)
    if a.get("shadow"):
        globe = globe.copy(); m = Image.new("L", globe.size, 0)
        ImageDraw.Draw(m).ellipse([-160, 420, 860, 560], fill=170)
        m = ImageChops.multiply(m.filter(ImageFilter.GaussianBlur(14)), globe.getchannel("A"))
        globe.paste(Image.new("RGB", globe.size, (3, 4, 10)), (0, 0), m)
    ring = None
    if a.get("ring") or a.get("shadow") or a.get("rain"):
        full = _ring_band((1400, 1400), 700, 700, 450, 92, 120, 11)
        back = full.copy(); back.paste((0, 0, 0, 0), (0, 700, 1400, 1400))
        front = full.copy(); front.paste((0, 0, 0, 0), (0, 0, 1400, 700))
        ring = [im.rotate(tilt, Image.BICUBIC) for im in (back, front)]
    def rock(c, x, y, s, ang):
        im = smooth((s * 2, s * 2), lambda p: p.poly([(s * .2, s * .7), (s * .9, s * .1), (s * 1.8, s * .5), (s * 1.6, s * 1.6), (s * .6, s * 1.8)], (120, 92, 76, 255)))
        put(c, rim(im, (255, 200, 150), 3, 2), x, y, ang)
    def draw(c, t, p):
        cosT, sinT = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        def ell(an, r=1.0):
            x, y = 520 * r * math.cos(an), 108 * r * math.sin(an)
            return G[0] + x * cosT + y * sinT, G[1] - x * sinT + y * cosT
        if ring: c.paste(ring[0], (G[0] - 700, G[1] - 700), ring[0])
        n = 70; frags = []
        if a.get("form"):
            sweep = 2 * math.pi * min(1, .15 + p * 1.1)
            for i in range(n):
                an = -1.0 + sweep * i / n; x, y = ell(an, .95 + .1 * ((i * 37) % 10) / 10)
                frags.append((math.sin(an), x, y, 5 + (i * 13) % 9))
            for s_, x, y, r in frags:
                if s_ < 0: glow(c, x, y, r * 2.2, RING, 150); ImageDraw.Draw(c).ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=RING)
        put(c, globe, G[0], G[1], 0)
        if ring: c.paste(ring[1], (G[0] - 700, G[1] - 700), ring[1])
        for s_, x, y, r in frags:
            if s_ >= 0: glow(c, x, y, r * 2.2, RING, 150); ImageDraw.Draw(c).ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=RING)
        if a.get("approach"):
            q = min(1, p * 1.3); x, y = 1080 - 420 * q, 260 + 360 * q
            if q < .8: rock(c, x, y, int(70 + 30 * q), t * 20)
            else:
                f = (q - .8) / .2 + (p - 1 / 1.3) * 2 * (p > 1 / 1.3)
                for k in range(7):
                    an = k * 2 * math.pi / 7 + .4
                    rock(c, x + 90 * f * math.cos(an), y + 70 * f * math.sin(an), 26 + (k * 7) % 18, t * 30 + k * 40)
                glow(c, x, y, 160, (255, 150, 90), int(160 * (1 - min(1, f))))
        if a.get("rain"):
            d = ImageDraw.Draw(c)
            for k in range(9):
                q = (t * .7 + k * .29) % 1.4
                if q > 1: continue
                sx, sy = ell(-.4 + k * .35)
                x, y = sx + (G[0] - sx) * .5 * q, sy + (G[1] + 120 - sy) * .5 * q
                d.line([(sx + (x - sx) * .6, sy + (y - sy) * .6), (x, y)], fill=(255, 210, 150), width=5)
                glow(c, x, y, 36, (255, 160, 90), 190)
    return Shot(bg, draw, "dust")

def craters(a, rng):
    """Map of an ancient Earth: the 30-degree band around the equator and 21 craters that pop up inside it.
    band: shade the band; far: mark the land farther out as empty."""
    bg = sky(((0, (14, 30, 52)), (1, (10, 22, 40))), 141, .2)
    d = ImageDraw.Draw(bg)
    r = random.Random(17)
    lands = [[(80, 520), (420, 470), (520, 700), (460, 1000), (520, 1250), (380, 1500), (140, 1420), (60, 1000)],
             [(640, 380), (1060, 430), (1120, 760), (980, 980), (1100, 1290), (900, 1660), (700, 1520), (760, 1120), (620, 800)]]
    for poly in lands:
        d.polygon(poly, fill=(92, 104, 78)); d.line(poly + [poly[0]], fill=(140, 150, 110), width=6)
    for y in range(300, 1800, 150): d.line([0, y, CW, y], fill=(40, 60, 84), width=2)
    for x in range(0, CW, 150): d.line([x, 300, x, 1800], fill=(40, 60, 84), width=2)
    EQ, BAND = 1040, 300
    pts = []
    while len(pts) < 21:
        x, y = r.randint(90, 1110), r.randint(EQ - BAND + 30, EQ + BAND - 30)
        if any(_inside(x, y, poly) for poly in lands): pts.append((x, y))
    def draw(c, t, p):
        d = ImageDraw.Draw(c, "RGBA")
        if a.get("band"):
            q = min(1, p * 2)
            d.rectangle([0, EQ - BAND * q, CW, EQ + BAND * q], fill=(255, 190, 92, 46))
            for y in (EQ - BAND * q, EQ + BAND * q): d.line([0, y, CW, y], fill=AMBER + (220,), width=6)
            if q >= 1:
                d.text((40, EQ - BAND - 50), "30° NORTH", font=font(54), fill=AMBER, anchor="lm", stroke_width=5, stroke_fill=INK)
                d.text((40, EQ + BAND + 50), "30° SOUTH", font=font(54), fill=AMBER, anchor="lm", stroke_width=5, stroke_fill=INK)
        if a.get("far"):
            for y0, y1 in ((300, EQ - BAND), (EQ + BAND, 1800)):
                d.rectangle([0, y0, CW, y1], fill=(4, 8, 16, int(120 * min(1, p * 2))))
            d.text((594, 560), "NO CRATERS", font=font(110), fill=(235, 235, 240), anchor="mm", stroke_width=8, stroke_fill=INK)
            d.text((594, 1530), "NO CRATERS", font=font(110), fill=(235, 235, 240), anchor="mm", stroke_width=8, stroke_fill=INK)
        d.line([0, EQ, CW, EQ], fill=(240, 230, 210, 230), width=5)
        d.text((CW - 40, EQ - 34), "EQUATOR", font=font(48), fill=(240, 230, 210), anchor="rm", stroke_width=5, stroke_fill=INK)
        shown = 21 if a.get("done") else min(21, int(p * 1.4 * 21) + 1)
        for i, (x, y) in enumerate(pts[:shown]):
            s = 22
            d.ellipse([x - s, y - s, x + s, y + s], fill=(40, 26, 20), outline=(255, 150, 90), width=6)
            if i == shown - 1 and not a.get("done"): glow(c, x, y, 90, (255, 150, 90), 150)
        if a.get("count", True):
            d.text((594, 1940), f"{shown} CRATERS", font=font(96), fill=AMBER, anchor="mm", stroke_width=8, stroke_fill=INK)
    return Shot(bg, draw, "dust")


# --- echo story (original fiction) ---
def _rings(c, x, y, p, inward=False, n=4, color=AMBER, reach=760, start=0.0):
    """Sound rings: spread out from (x, y), or close in on it (inward). start: progress at which they begin."""
    if p < start: return
    q = (p - start) / max(.01, 1 - start)
    lay = layer(); d = ImageDraw.Draw(lay)
    for i in range(n):
        k = (q * 1.6 + i / n) % 1
        if inward: k = 1 - k
        r = 60 + reach * k; al = int(245 * (1 - k) ** .6 * min(1, q * 5))
        d.arc([x - r, y - r * .55, x + r, y + r * .55], -70, 70,
              fill=color + (al,), width=14)
    lay = lay.filter(ImageFilter.GaussianBlur(2)); c.paste(lay, (0, 0), lay)

def _treeline(d, rng, base, col, hmin, hmax, step=70):
    for x in range(-40, CW + 80, step):
        h, xx = rng.randint(hmin, hmax), x + rng.randint(-20, 20)
        for k in range(4):
            y = base - h + k * h / 5; w = 12 + k * 14
            d.polygon([(xx, y - 30), (xx - w - 16, y + h / 4), (xx + w + 16, y + h / 4)], fill=col)
        d.rectangle([xx - 6, base - 40, xx + 6, base + 40], fill=col)

def echo(a, rng):
    """A girl on a ledge calls across a valley to the woods. call: rings go out from her; answer: rings come back
    from the trees; early: the answer arrives before her call. text: a word in the trees; label: big words at top."""
    night = a.get("night")
    bg = sky(NIGHT if night else DUSK, 131, .22)
    if night: moon(bg, 860, 420, 64)
    d = ImageDraw.Draw(bg)
    d.polygon([(0, 1000), (260, 930), (520, 980), (820, 900), (CW, 960), (CW, 1300), (0, 1300)], fill=(26, 30, 48))
    _treeline(d, random.Random(133), 1010, (14, 20, 30), 150, 300)
    d.polygon([(0, 1240), (CW, 1180), (CW, CH), (0, CH)], fill=(10, 14, 22))
    near = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    _treeline(ImageDraw.Draw(near), random.Random(137), 1300, (6, 9, 15, 255), 380, 620, 130)
    bg.paste(near.crop((760, 0, CW, CH)), (760, 0), near.crop((760, 0, CW, CH)))
    d.polygon([(0, 1400), (300, 1370), (700, 1390), (CW, 1420), (CW, CH), (0, CH)], fill=(5, 7, 12))
    girl = person("woman", light=AMBER).resize((250, 516), Image.LANCZOS)
    gx, gy, tx, ty = 380, 1150, 640, 820
    def draw(c, t, p):
        if a.get("girl", True): put(c, girl, gx, gy + 3 * math.sin(t * 1.3))
        if a.get("early"):
            _rings(c, gx + 60, gy - 170, p, inward=True, color=(200, 220, 255))
            _rings(c, gx + 60, gy - 170, p, start=.6)
        else:
            if a.get("call"): _rings(c, gx + 60, gy - 170, p)
            if a.get("answer"): _rings(c, gx + 60, gy - 170, p, inward=True, color=(200, 220, 255))
        dd = ImageDraw.Draw(c)
        if a.get("text") and p > .15:
            al = min(1, (p - .15) * 3)
            col = tuple(int(v * al + 20 * (1 - al)) for v in (200, 220, 255))
            dd.text((tx, ty), a["text"], font=font(80), fill=col, anchor="mm", stroke_width=5, stroke_fill=INK)
        if a.get("label"):
            dd.multiline_text((594, 520), a["label"], font=font(96), fill=AMBER, anchor="mm", align="center",
                              spacing=20, stroke_width=7, stroke_fill=INK)
    return Shot(bg, draw, "mist", .55 if night else .35)

def window(a, rng):
    """Her bedroom at night: a window onto the dark trees. girl: she stands at the glass; voice: rings come out of
    the trees toward the window; text: words outside in the trees."""
    bg = _room(141, (40, 36, 46))
    d = ImageDraw.Draw(bg)
    wx0, wy0, wx1, wy1 = 254, 420, 934, 1260
    out = sky(NIGHT, 143, .2, size=(wx1 - wx0, wy1 - wy0)); moon(out, 520, 180, 54)
    od = ImageDraw.Draw(out)
    _treeline(od, random.Random(145), 640, (12, 20, 28), 220, 420, 90)
    od.rectangle([0, 640, out.width, out.height], fill=(10, 16, 22))
    _treeline(od, random.Random(147), 840, (5, 9, 13), 300, 520, 150)
    bg.paste(out, (wx0, wy0))
    frame = (70, 50, 40)
    d.rectangle([wx0 - 30, wy0 - 30, wx1 + 30, wy1 + 30], outline=frame, width=30)
    d.line([(594, wy0), (594, wy1)], fill=frame, width=18); d.line([(wx0, 840), (wx1, 840)], fill=frame, width=18)
    d.rectangle([wx0 - 80, wy1 + 20, wx1 + 80, wy1 + 70], fill=(84, 60, 46))
    girl = person("woman", light=(150, 180, 230)).resize((260, 537), Image.LANCZOS)
    def draw(c, t, p):
        if a.get("voice"): _rings(c, 700, 900, p, inward=True, color=(200, 220, 255), reach=420)
        if a.get("text") and p > .2:
            al = min(1, (p - .2) * 3)
            col = tuple(int(v * al + 12 * (1 - al)) for v in (200, 220, 255))
            ImageDraw.Draw(c).text((594, 700), a["text"], font=font(78), fill=col, anchor="mm", stroke_width=5, stroke_fill=INK)
        glow(c, 594, 700, 520, (120, 150, 210), 40)
        if a.get("girl"): put(c, girl, 594, 1330 + 3 * math.sin(t * 1.2))
        candle(c, 1060, 1330, t)
    return Shot(bg, draw, "dust", .15)

# --- lost colony stories ---
def _post(p, x, top, base, col, w=22):
    p.poly([(x - w, base), (x - w, top + 30), (x, top), (x + w, top + 30), (x + w, base)], col)

def settlement(a, rng):
    """A clearing by the woods. people: houses standing, windows lit, settlers in the yard; baby: a mother holding a
    newborn (lit); default: empty, the houses taken apart into bare frames and plank piles. palisade: the log wall
    behind. label: big words at top."""
    lived = a.get("people") or a.get("baby")
    bg = sky(DUSK if lived else NIGHT, 151, .2)
    if not lived: moon(bg, 880, 430, 60)
    d = ImageDraw.Draw(bg)
    _treeline(d, random.Random(153), 1040, (12, 20, 26), 200, 380, 80)
    d.polygon([(0, 1060), (CW, 1030), (CW, CH), (0, CH)], fill=(24, 26, 24) if lived else (14, 17, 20))
    if a.get("palisade", True):
        def wall(p):
            for i, x in enumerate(range(20, CW, 48)):
                _post(p, x, 40 + (i * 37) % 30, 300, (44, 34, 28, 255) if lived else (26, 24, 26, 255), 22)
            p.line([(0, 150), (CW, 150)], (20, 14, 12, 255), 10)
        wl = smooth((CW, 300), wall); bg.paste(wl, (0, 800), wl)
    houses = ((250, 1150), (860, 1120), (560, 1250))
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        for i, (x, y) in enumerate(houses):
            s = 1 + (y - 1120) / 600
            hw, hh = 170 * s, 170 * s
            if lived:
                d.polygon([(x - hw - 30, y - hh), (x, y - hh - 140 * s), (x + hw + 30, y - hh)], fill=(40, 28, 22))
                d.rectangle([x - hw, y - hh, x + hw, y], fill=(56, 40, 30))
                wx = x - 60 * s
                glow(c, wx + 30 * s, y - hh / 2, 150 * s, AMBER, 90)
                d.rectangle([wx, y - hh / 2 - 35 * s, wx + 60 * s, y - hh / 2 + 35 * s], fill=(255, 190, 90))
                d.rectangle([x + 40 * s, y - 110 * s, x + 100 * s, y], fill=(24, 16, 12))
            else:
                for dx in (-hw, -hw / 3, hw / 3, hw):
                    d.line([(x + dx, y), (x + dx, y - hh * (.55 + .4 * ((i + dx) % 2)))], fill=(72, 60, 52), width=int(16 * s))
                d.line([(x - hw, y - hh * .55), (x + hw * .2, y - hh * .55)], fill=(72, 60, 52), width=int(12 * s))
                for k in range(4):
                    yy = y + 40 * s - k * 18 * s
                    d.line([(x + hw * .2 - k * 8, yy), (x + hw + 120 * s - k * 14, yy - 10)], fill=(84, 66, 52), width=int(14 * s))
        if a.get("people"):
            for k, (x, kind) in enumerate(((150, "man"), (420, "woman"), (720, "man"), (1010, "woman"))):
                put(c, _settler(kind), x, 1420 + 4 * math.sin(t * 1.4 + k), 0)
        if a.get("baby"):
            put(c, _settler("woman", 1.3), 594, 1390 + 3 * math.sin(t * 1.2))
            glow(c, 600, 1240, 140, (255, 225, 170), 200)
            d.ellipse([560, 1215, 640, 1265], fill=(236, 220, 196))
        if a.get("label") and p > .1:
            d.multiline_text((594, 560), a["label"], font=font(96), fill=AMBER, anchor="mm", align="center",
                             spacing=20, stroke_width=7, stroke_fill=INK)
    return Shot(bg, draw, "embers" if lived else "mist", .2 if lived else .6)

@lru_cache(None)
def _settler(kind, k=1.0):
    return person(kind).resize((int(190 * k), int(393 * k)), Image.LANCZOS)

def carving(a, rng):
    """Letters carved into wood, lit by a lantern. on: wall (the log palisade) or tree (one big trunk, letters
    stacked). text: the word, cut in as the shot runs (done: already cut). cross: a carved cross beside it
    (the agreed distress sign). nocross: an empty dashed space where the cross would be. label: words at top."""
    tree = a.get("on") == "tree"
    bg = sky(NIGHT, 161, .2)
    d = ImageDraw.Draw(bg)
    if tree:
        _treeline(d, random.Random(163), 1300, (10, 16, 22), 300, 600, 110)
        def trunk(p):
            p.poly([(130, 0), (470, 0), (500, 1500), (100, 1500)], (58, 44, 34, 255))
            r = random.Random(5)
            for _ in range(40):
                x = r.randint(140, 460); y = r.randint(0, 1450)
                p.line([(x, y), (x + r.randint(-6, 6), y + r.randint(60, 200))], (38, 28, 22, 255), 5)
        tr = rim(smooth((600, 1500), trunk), (120, 150, 190)); bg.paste(tr, (294, 300), tr)
    else:
        def wall(p):
            r = random.Random(9)
            for x in range(0, CW + 140, 132):
                col = (62 + r.randint(-8, 8), 46, 34, 255)
                _post(p, x + 60, 320 + r.randint(-30, 30), 1700, col, 62)
                for _ in range(10):
                    gx, gy = x + r.randint(20, 100), r.randint(400, 1650)
                    p.line([(gx, gy), (gx + r.randint(-4, 4), gy + r.randint(60, 180))], (40, 30, 22, 255), 4)
            p.line([(0, 600), (CW, 600)], (26, 18, 14, 255), 14)
        wl = rim(smooth((CW, 1700), wall), (120, 150, 190)); bg.paste(wl, (0, 200), wl)
    word = a.get("text", "CRO" if tree else "CROATOAN")
    lines = "\n".join(word) if tree else word
    size = 150 if tree else 175
    def draw(c, t, p):
        n = len(word) if a.get("done") else min(len(word), int(len(word) * min(1, .15 + p * 1.5)) + 1)
        shown = "\n".join(word[:n]) if tree else word[:n]
        glow(c, 594, 1000, 700, AMBER, 90)
        d = ImageDraw.Draw(c)
        x, y = 594, 1000
        kw = dict(font=font(size), anchor="mm", align="center", spacing=10)
        d.multiline_text((x + 5, y + 6), shown, fill=(196, 150, 104), **kw)
        d.multiline_text((x, y), shown, fill=(22, 14, 10), **kw)
        if a.get("cross") or a.get("nocross"):
            cx, cy = 594, 1430 if not tree else 1560
            if a.get("cross"):
                for an in (0, 90, 180, 270):
                    r_ = math.radians(an); s_ = .38
                    pts = [(cx, cy), (cx + 110 * math.cos(r_ - s_), cy + 110 * math.sin(r_ - s_)),
                           (cx + 110 * math.cos(r_ + s_), cy + 110 * math.sin(r_ + s_))]
                    d.polygon([(px + 4, py + 5) for px, py in pts], fill=(196, 150, 104)); d.polygon(pts, fill=(22, 14, 10))
            elif p > .2:
                for k in range(16):
                    an = k * math.pi / 8
                    d.arc([cx - 120, cy - 120, cx + 120, cy + 120], math.degrees(an), math.degrees(an) + 12,
                          fill=(255, 220, 160), width=8)
        if a.get("label") and p > .1:
            d.multiline_text((594, 430), a["label"], font=font(96), fill=AMBER, anchor="mm", align="center",
                             spacing=20, stroke_width=7, stroke_fill=INK)
        candle(c, 1040, 1700, t)
    return Shot(bg, draw, "dust", .25)

def coastmap(a, rng):
    """Old map of the Carolina coast: mainland, Roanoke, the long island of Croatoan (Hatteras).
    route: croatoan | inland | england draws a red path from Roanoke. patch: a paper patch on the mainland;
    lift: the patch peels away to show a small fort sign."""
    bg = sky(((0, (172, 146, 104)), (1, (140, 112, 78))), 167, .22)
    d = ImageDraw.Draw(bg)
    for x in range(0, CW, 160): d.line([x, 0, x, CH], fill=(132, 106, 76), width=3)
    for y in range(0, CH, 160): d.line([0, y, CW, y], fill=(132, 106, 76), width=3)
    land, dark = (92, 80, 52), (52, 36, 24)
    d.polygon([(0, 300), (420, 340), (520, 560), (470, 760), (560, 900), (500, 1120), (560, 1330), (430, 1600),
               (0, 1680)], fill=land)
    d.ellipse([600, 820, 700, 1010], fill=land)                                   # Roanoke
    d.polygon([(880, 420), (910, 430), (900, 1000), (1000, 1300), (980, 1330), (870, 1020)], fill=land)
    d.polygon([(1000, 1300), (1020, 1320), (760, 1560), (740, 1545)], fill=land)  # Croatoan / Hatteras
    for x, y, s, sz in ((700, 760, "ROANOKE", 48), (1010, 1430, "CROATOAN", 48), (1010, 1490, "(HATTERAS)", 38),
                        (230, 1000, "MAINLAND", 52), (980, 1800, "ATLANTIC", 52)):
        d.text((x, y), s, font=font(sz), fill=dark, anchor="mm")
    cx, cy = 260, 1850
    for i in range(8):
        an = i * math.pi / 4; r = 110 if i % 2 == 0 else 55
        d.line([cx, cy, cx + r * math.cos(an), cy + r * math.sin(an)], fill=(70, 44, 30), width=9)
    start = (650, 915)
    ends = {"croatoan": ((800, 1180), (960, 1310)), "inland": ((470, 700), (180, 640)),
            "england": ((900, 860), (1180, 700))}
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        px, py = 180, 640
        if a.get("patch"):
            q = min(1, max(0, (p - .25) * 2)) if a.get("lift") else 0
            if a.get("lift") or q == 0:
                d.rectangle([px - 50, py - 50, px + 50, py + 50], outline=(120, 30, 26), width=8)
                d.line([px - 40, py + 40, px, py - 45, px + 40, py + 40, px - 40, py + 40], fill=(120, 30, 26), width=8)
            if q < 1:
                lay = layer(); ld = ImageDraw.Draw(lay)
                ld.rectangle([px - 95, py - 95 - 240 * q, px + 95, py + 95 - 240 * q], fill=(214, 194, 150, int(255 * (1 - q))),
                             outline=(120, 96, 66, int(255 * (1 - q))), width=6)
                c.paste(lay, (0, 0), lay)
            if q >= 1 or not a.get("lift"):
                glow(c, px, py, 160, (255, 220, 160), 60 if q < 1 else 120)
        r = a.get("route")
        if r in ends:
            (mx, my), (ex, ey) = ends[r]
            end = min(1, p * 1.3)
            pt = lambda u: ((1 - u) ** 2 * start[0] + 2 * u * (1 - u) * mx + u * u * ex,
                            (1 - u) ** 2 * start[1] + 2 * u * (1 - u) * my + u * u * ey)
            for k in range(int(end * 24)):
                x0, y0 = pt(k / 24); x1, y1 = pt((k + .55) / 24)
                d.line([x0, y0, x1, y1], fill=(140, 30, 26), width=11)
            if end >= 1:
                rr = 55 + 14 * math.sin(t * 5)
                d.ellipse([ex - rr, ey - rr, ex + rr, ey + rr], outline=(150, 28, 24), width=9)
        d.ellipse([start[0] - 16, start[1] - 16, start[0] + 16, start[1] + 16], fill=(150, 28, 24))
    return Shot(bg, draw, "dust")

def _inside(x, y, poly):
    n, ok = len(poly), False
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: ok = not ok
    return ok

# --- dried-up sea stories (what if the Mediterranean dried up) ---
SALT = (226, 224, 214)
SEA_BLUE = (34, 92, 128)

def _tag(d, x, y, s, size=64, anchor="mm", fill=AMBER):
    d.multiline_text((x, y), s, font=font(size), fill=fill, anchor=anchor, align="center", spacing=14,
                     stroke_width=7, stroke_fill=INK)

def saltbasin(a, rng):
    """The dry sea floor: a white salt desert between the old shores. ship: a stranded ship; level: the old sea level
    as a dashed line, with a depth arrow; bones: fish skeletons; lakes: brine pools; thick: a cut through the salt;
    walker: a small figure with a lantern; flood: a wall of water on the horizon. label: big words at top."""
    dusk = a.get("dusk")
    bg = sky(((0, (18, 26, 52)), (.42, (120, 92, 104)), (.55, (226, 160, 112)), (1, (60, 50, 60))) if dusk else
             ((0, (28, 62, 98)), (.4, (112, 146, 166)), (.55, (206, 206, 196)), (1, (90, 96, 104))), 181, .16)
    d = ImageDraw.Draw(bg)
    HZ = 1090
    for col, pts in (((104, 92, 98), [(0, 760), (150, 780), (240, 900), (380, 940), (470, 1050), (640, HZ), (0, HZ)]),
                     ((92, 80, 88), [(CW, 720), (1060, 760), (980, 890), (850, 930), (780, 1040), (600, HZ), (CW, HZ)])):
        d.polygon(pts, fill=col)                                   # the old shores, now cliffs
        for k in range(1, 4): d.line([(x, y + 34 * k) for x, y in pts[:-2] if y + 34 * k < HZ], fill=tuple(int(v * .8) for v in col), width=6)
    ground = sky(((0, (238, 232, 216)), (.35, (206, 206, 202)), (1, (112, 122, 138))), 183, .1, (CW, CH - HZ))
    bg.paste(ground, (0, HZ))
    r = random.Random(185); rows = []
    for j in range(9):                                             # cracked salt plates in perspective
        y = HZ + 14 + 1000 * (j / 8) ** 1.9; w = 60 + 40 * j * 1.6
        rows.append([(x + (j % 2) * w / 2 + r.uniform(-.16, .16) * w, y + r.uniform(-.1, .1) * w * .5) for x in np.arange(-w, CW + 2 * w, w)])
    crack = (140, 142, 148)
    for j, row in enumerate(rows):
        d.line(row, fill=crack, width=2 + j // 2)
        if j + 1 < len(rows):
            for pt in row:
                q = min(rows[j + 1], key=lambda s: abs(s[0] - 594 - (pt[0] - 594) * 1.25))
                d.line([pt, q], fill=crack, width=2 + j // 2)
    if a.get("lakes"):
        for x, y, w, h in ((330, 1190, 230, 26), (850, 1260, 280, 40), (420, 1440, 330, 66)):
            d.ellipse([x - w - 14, y - h - 8, x + w + 14, y + h + 8], fill=(246, 242, 230))
            d.ellipse([x - w, y - h, x + w, y + h], fill=(56, 128, 140))
            d.ellipse([x - w * .8, y - h * .8, x + w * .5, y + h * .1], fill=(96, 164, 168))
    if a.get("bones"):
        def fish(p):
            c = (92, 86, 88, 255)
            p.line([(150, 110), (520, 110)], c, 13)
            p.poly([(30, 112), (110, 40), (170, 70), (170, 150), (110, 180)], c); p.oval((84, 82, 112, 110), SALT + (255,))
            for i in range(7):
                x, h = 205 + i * 42, 78 - i * 8
                p.line([(x, 110), (x + 26, 110 - h)], c, 9); p.line([(x, 110), (x + 26, 110 + h)], c, 9)
            p.poly([(505, 110), (600, 35), (572, 110), (600, 185)], c)
        f = smooth((620, 220), fish)
        for x, y, k, an in ((560, 1250, 1.25, 8), (240, 1130, .4, -12), (930, 1125, .45, 170)):
            put(bg, f.resize((int(620 * k), int(220 * k)), Image.LANCZOS), x, y, an)
    if a.get("thick"):
        d.rectangle([0, 1130, CW, CH], fill=(236, 232, 220))
        for k in range(9):
            y = 1160 + k * 50
            d.line([(x, y + 8 * math.sin(x / 90 + k * 1.7)) for x in range(0, CW + 30, 30)], fill=(188, 190, 192), width=7)
        d.polygon([(0, 1600), (300, 1580), (700, 1610), (CW, 1585), (CW, CH), (0, CH)], fill=(74, 58, 52))
    s = None
    if a.get("ship"):
        s = ship(sail=(150, 142, 132)).resize((900, 724), Image.LANCZOS).rotate(9, Image.BICUBIC, expand=True)
        m = Image.new("L", bg.size, 0); ImageDraw.Draw(m).ellipse([170, 1215, 1080, 1345], fill=150)
        bg.paste(Image.new("RGB", bg.size, (52, 58, 76)), (0, 0), m.filter(ImageFilter.GaussianBlur(16)))
        put(bg, s, 610, 950)
        d.polygon([(150, 1350), (240, 1290), (420, 1268), (640, 1262), (860, 1240), (1010, 1262), (1100, 1330)], fill=(224, 220, 208))
    man = person("man").resize((120, 248), Image.LANCZOS)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("flood"):
            top = HZ - 40 - 330 * p
            pts = [(x, top + 26 * math.sin(x / 70 + t * 4) + 12 * math.sin(x / 23 - t * 6)) for x in range(0, CW + 24, 24)]
            d.polygon(pts + [(CW, HZ + 50 + 60 * p), (0, HZ + 50 + 60 * p)], fill=(26, 74, 104))
            d.line(pts, fill=(214, 230, 234), width=16, joint="curve")
            for k in range(46):
                x = (k * 97 + 20 * math.sin(t * 3 + k)) % CW; y = HZ + 45 + 60 * p + 18 * math.sin(t * 5 + k * 2)
                g = 18 + k % 5 * 9; d.ellipse([x - g, y - g, x + g, y + g], fill=(212, 226, 230))
        if a.get("walker"):
            put(c, man, 230 + 90 * p, 1330 + 4 * math.sin(t * 6)); glow(c, 280 + 90 * p, 1350, 150, AMBER, 170)
        if a.get("level"):
            y0 = 640
            for x in range(0, CW, 74): d.line([x, y0, x + 44, y0], fill=(150, 214, 236), width=10)
            _tag(d, 594, y0 - 62, "OLD SEA LEVEL", 66, fill=(190, 230, 244))
            y1 = y0 + 20 + (1210 - y0 - 20) * min(1, p * 1.8)
            d.line([(594, y0 + 10), (594, y1)], fill=AMBER, width=13)
            d.polygon([(594, y1 + 30), (560, y1 - 22), (628, y1 - 22)], fill=AMBER)
            if p > .4: _tag(d, 830, 930, a["level"], 92)
        if a.get("thick"):
            d.line([(230, 1150), (230, 1570)], fill=AMBER, width=12)
            for y, k in ((1140, 1), (1580, -1)): d.polygon([(230, y), (200, y + 40 * k), (260, y + 40 * k)], fill=AMBER)
        if a.get("label") and p > .05: _tag(d, 594, 560, a["label"], 104)
    return Shot(bg, draw, "dust", .12)

_MED = [(172, 1008), (232, 960), (330, 925), (372, 845), (430, 790), (520, 765), (590, 785), (640, 880), (700, 950), (748, 1012),
        (772, 955), (690, 835), (668, 780), (722, 798), (800, 915), (832, 1000), (872, 1042), (880, 940), (920, 888), (962, 925),
        (952, 1000), (1010, 1032), (1090, 1018), (1112, 1060), (1096, 1165), (1000, 1192), (900, 1180), (800, 1192), (740, 1160),
        (690, 1172), (640, 1112), (592, 1092), (586, 1010), (556, 985), (430, 1000), (300, 1022), (220, 1052), (172, 1036)]
_ISLES = [[(655, 1015), (735, 1020), (722, 1058), (690, 1050)], [(548, 880), (580, 880), (578, 945), (552, 945)],
          [(556, 830), (574, 826), (576, 868), (558, 868)], [(868, 1090), (950, 1092), (948, 1108), (870, 1106)],
          [(1030, 1078), (1080, 1066), (1072, 1092), (1036, 1098)]]

def medmap(a, rng):
    """Map of the Mediterranean and its one gateway. closed: a bar drops across Gibraltar; dry: the blue turns to salt as
    the shot runs (done: already dry); lakes: brine lakes remain; refill: water sweeps back in from the Atlantic.
    label: big words at top."""
    up = lambda pts: [(x, 1000 + (y - 1000) * 1.45) for x, y in pts]
    bg = sky(((0, (150, 128, 92)), (1, (128, 104, 72))), 191, .22)
    d = ImageDraw.Draw(bg)
    d.polygon([(0, 0), (90, 0), (120, 520), (60, 760), (110, 930), (174, 1000), (174, 1052), (96, 1140), (40, 1400), (0, 1500)], fill=SEA_BLUE)
    med, isles = up(_MED), [up(i) for i in _ISLES]
    mask = Image.new("L", bg.size, 0); md = ImageDraw.Draw(mask)
    md.polygon(med, fill=255)
    for i in isles: md.polygon(i, fill=0)
    blue = Image.new("RGB", bg.size, SEA_BLUE)
    salt = sky(((0, (236, 232, 220)), (1, (214, 212, 204))), 193, .12)
    wet = bg.copy(); wet.paste(blue, (0, 0), mask)
    dry = bg.copy(); dry.paste(salt, (0, 0), mask)
    if a.get("lakes"):
        lk = Image.new("L", bg.size, 0); ld = ImageDraw.Draw(lk)
        for x, y, w, h in ((470, 890, 52, 40), (640, 960, 30, 34), (800, 1160, 74, 40), (985, 1175, 66, 34)): ld.ellipse([x - w, y - h, x + w, y + h], fill=255)
        dry.paste(Image.new("RGB", bg.size, (56, 128, 140)), (0, 0), ImageChops.multiply(lk, mask))
    gx, gy = 172, 1032
    tag = Image.new("RGBA", (260, 70), (0, 0, 0, 0))
    ImageDraw.Draw(tag).text((130, 35), "ATLANTIC", font=font(44), fill=(200, 222, 232), anchor="mm"); tag = tag.rotate(90, expand=True)
    for im in (wet, dry):
        e = ImageDraw.Draw(im)
        e.line(med + [med[0]], fill=(62, 46, 30), width=6)
        for i in isles: e.line(i + [i[0]], fill=(62, 46, 30), width=5)
        for x, y, s, z in ((330, 560, "EUROPE", 74), (520, 1420, "AFRICA", 74)):
            e.text((x, y), s, font=font(z), fill=(52, 36, 24) if z > 50 else (200, 222, 232), anchor="mm")
        put(im, tag, 78, 560)
    far = 1000
    def draw(c, t, p):
        if a.get("dry"):
            c.paste(wet, (0, 0)); q = 1 if a.get("done") else min(1, p * 1.25)
            c.paste(dry, (0, 0), Image.new("L", c.size, int(255 * q)))
        elif a.get("refill"):
            c.paste(dry, (0, 0)); m = Image.new("L", c.size, 0); r = 40 + far * min(1, p * 1.15)
            ImageDraw.Draw(m).ellipse([gx - r, gy - r, gx + r, gy + r], fill=255)
            c.paste(wet, (0, 0), m.filter(ImageFilter.GaussianBlur(10)))
        else: c.paste(wet, (0, 0))
        d = ImageDraw.Draw(c)
        if a.get("closed"):
            q = min(1, p * 3) if not a.get("dry") else 1
            d.line([(gx + 4, gy - 80), (gx + 4, gy - 80 + 160 * q)], fill=(170, 34, 26), width=26)
        if a.get("gate") or a.get("closed"):
            r = 104 + 10 * math.sin(t * 5)
            d.ellipse([gx - r, gy - r, gx + r, gy + r], outline=AMBER, width=12)
            _tag(d, 300, 1230, "GIBRALTAR", 62)
        if a.get("label") and p > .05: _tag(d, 594, 420, a["label"], 104)
    return Shot(bg, draw, "dust")

def breach(a, rng):
    """The gateway seen from inside the empty basin: high rock with the Atlantic behind it. Default: the water breaks
    through as the shot runs. shut: the rock holds; open: already pouring; rise: the basin fills. label: words at top."""
    bg = sky(((0, (12, 20, 38)), (.4, (74, 98, 118)), (.5, (150, 160, 158)), (1, (18, 24, 36))), 201, .28)
    r = random.Random(203); streaks = [(r.uniform(-1, 1), r.random()) for _ in range(44)]
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        o = 0 if a.get("shut") else 1 if a.get("open") or a.get("rise") else min(1, max(0, (p - .12) * 1.7))
        d.rectangle([0, 790, CW, 1000], fill=(30, 78, 108))                        # the Atlantic, held high
        for k in range(4): d.line([(x, 802 + k * 24 + 5 * math.sin(x / 60 + t * 2 + k)) for x in range(0, CW + 30, 30)], fill=(84, 134, 158), width=4)
        d.polygon([(0, 1560), (CW, 1560), (CW, CH), (0, CH)], fill=(206, 206, 202))    # salt floor
        sill = 900 + 60 * o; half = 60 + 130 * o
        rock, edge = (58, 50, 54), (132, 116, 108)
        d.polygon([(0, 960), (CW, 960), (CW, 1640), (0, 1640)], fill=(46, 40, 46))
        if o:                                                                      # the fall
            top, bot = 810, 1580
            d.polygon([(594 - half, top), (594 + half, top), (594 + half * 1.5, bot), (594 - half * 1.5, bot)], fill=(70, 128, 154))
            for k, (u, f0) in enumerate(streaks):
                f = (t * 1.1 + f0) % 1
                y0 = top + (bot - top) * f; y1 = min(bot, y0 + 170)
                w = lambda y: half * (1 + .5 * (y - top) / (bot - top)) * .94
                d.line([(594 + u * w(y0), y0), (594 + u * w(y1), y1)], fill=(206, 226, 232), width=7 + k % 4 * 3)
        left = [(0, 640), (150, 660), (300, 760), (400, 850), (594 - half, sill - 20), (594 - half * 1.25, 1200), (594 - half * 1.6, 1600), (0, 1640)]
        right = [(CW, 600), (1040, 640), (900, 750), (800, 850), (594 + half, sill - 20), (594 + half * 1.25, 1200), (594 + half * 1.6, 1600), (CW, 1640)]
        if not o:
            d.polygon([(500, 880), (700, 880), (760, 1640), (430, 1640)], fill=rock); d.line([(500, 884), (700, 884)], fill=edge, width=8)
        for poly in (left, right):
            d.polygon(poly, fill=rock); d.line(poly[:5], fill=edge, width=9, joint="curve")
        q = random.Random(205)
        for _ in range(34):
            x, y = q.choice([q.randint(20, 340), q.randint(850, 1160)]), q.randint(860, 1540)
            d.line([(x, y), (x + q.randint(-40, 40), y + q.randint(40, 120))], fill=(40, 34, 40), width=7)
        if o:
            lvl = 1580 - (460 * p if a.get("rise") else 0)
            wet = [(x, lvl + 14 * math.sin(x / 80 + t * 3)) for x in range(0, CW + 30, 30)]
            if a.get("rise") or a.get("open") or p > .5:
                d.polygon(wet + [(CW, CH), (0, CH)], fill=(30, 84, 114)); d.line(wet, fill=(150, 196, 210), width=7)
            for k in range(30):
                s = (26 + k % 6 * 13) * o; x = 594 + (k * 61 % 520 - 260) * (.6 + .5 * o) + 12 * math.sin(t * 4 + k)
                y = lvl - 6 + 22 * math.sin(t * 5 + k * 1.7); d.ellipse([x - s, y - s * .7, x + s, y + s * .7], fill=(214, 228, 232))
            glow(c, 594, lvl - 60, 330, (214, 228, 232), 90 * o)
        if a.get("label") and p > .05: _tag(d, 594, 470, a["label"], 104)
    return Shot(bg, draw, "mist", .3)

def gorge(a, rng):
    """The Nile's lost canyon: layered walls, a thin river far below the sea-level line. depth: words on the arrow."""
    bg = sky(((0, (40, 52, 84)), (.3, (190, 140, 104)), (.42, (236, 184, 124)), (1, (40, 28, 30))), 211, .18)
    d = ImageDraw.Draw(bg)
    TOP, BOT = 720, 1560
    cols = [(150, 104, 72), (128, 86, 62), (108, 70, 54), (88, 56, 48), (68, 44, 42), (50, 34, 36)]
    d.polygon([(0, TOP + 40), (420, TOP + 60), (594, TOP + 150), (770, TOP + 60), (CW, TOP + 40), (CW, CH), (0, CH)], fill=(166, 118, 92))   # hazy far wall
    d.polygon([(0, TOP + 330), (520, TOP + 380), (670, TOP + 370), (CW, TOP + 330), (CW, CH), (0, CH)], fill=(124, 84, 72))
    for k, col in enumerate(cols):                                 # stepped walls, darker with depth
        y = TOP + k * (BOT - TOP) / 6; x = 270 + k * 46
        for s in (1, -1):
            e = lambda v: v if s == 1 else CW - v
            d.polygon([(e(0), y), (e(x - 24), y), (e(x + 10), y + 140), (e(x + 10), CH), (e(0), CH)], fill=col)
            d.line([(e(0), y), (e(x - 24), y)], fill=tuple(v + 34 for v in col), width=8)
    d.polygon([(480, 1500), (708, 1500), (790, CH), (398, CH)], fill=(44, 110, 128))
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        for k in range(9):
            f = (k / 9 + t * .16) % 1; y = 1500 + 600 * f; w = 60 + 90 * f
            d.line([(594 - w + 20 * math.sin(k * 3), y), (594 + w * .4, y + 6)], fill=(132, 188, 194), width=int(4 + 7 * f))
        if a.get("depth"):
            for x in range(0, CW, 74): d.line([x, TOP - 30, x + 44, TOP - 30], fill=(190, 230, 244), width=10)
            _tag(d, 594, TOP - 92, "SEA LEVEL", 66, fill=(190, 230, 244))
            y1 = TOP + (1440 - TOP) * min(1, p * 1.6)
            d.line([(594, TOP - 20), (594, y1)], fill=AMBER, width=13); d.polygon([(594, y1 + 34), (558, y1 - 20), (630, y1 - 20)], fill=AMBER)
            if p > .35: _tag(d, 594, 1000, a["depth"], 104)
        else: _tag(d, 594, 560, "THE NILE", 104)
    return Shot(bg, draw, "dust", .15)

def shoreline(a, rng):
    """A house on the coast while the ocean climbs. mark: words beside the rising arrow."""
    bg = sky(DUSK, 221, .2); d = ImageDraw.Draw(bg)
    d.polygon([(CW, 860), (980, 880), (800, 960), (620, 1120), (380, 1330), (200, 1560), (CW, 1700)], fill=(40, 34, 44))
    d.line([(CW, 860), (980, 880), (800, 960), (620, 1120), (380, 1330), (200, 1560)], fill=(150, 100, 84), width=8)
    d.rectangle([700, 850, 900, 1060], fill=(20, 18, 28)); d.polygon([(674, 854), (800, 740), (926, 854)], fill=(12, 11, 18))
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        glow(c, 800, 940, 170, AMBER, 120); d.rectangle([770, 905, 830, 975], fill=(255, 190, 90))
        lvl = 1400 - 380 * min(1, p * 1.15)
        waves(c, t, lvl, .9)
        d.line([(200, 1400), (200, lvl - 10)], fill=AMBER, width=13); d.polygon([(200, lvl - 50), (164, lvl + 4), (236, lvl + 4)], fill=AMBER)
        _tag(d, 330, 860, a.get("mark", ""), 104)
    return Shot(bg, draw, "mist", .3)

# --- the island nobody drew (original scary story) ---
PAPER, INKC, LANDC = (214, 194, 150), (36, 24, 18), (150, 128, 88)
ISLE_Y = 960

def _isle_x(miles):
    return 470 + miles * 180            # 3 miles out at x=1010, 0 = at the harbor mouth

@lru_cache(None)
def _ink_island(wet=False):
    def f(p):
        pts = [(20, 70), (60, 30), (120, 22), (170, 40), (210, 34), (240, 70), (226, 112), (180, 132), (120, 124),
               (70, 138), (30, 116)]
        p.poly(pts, INKC + (255,))
        for x in range(50, 220, 26): p.line([(x, 46), (x - 22, 120)], (70, 50, 38, 255), 4)
        p.line(pts + [pts[0]], (20, 12, 10, 255), 6)
        if wet: p.oval((150, 46, 196, 66), (120, 110, 100, 200))
    return smooth((260, 160), f)

def _paper(seed, coast=True):
    bg = Image.new("RGB", (CW, CH), INK); planks(bg, CH, (48, 30, 22), seed, vertical=True)
    sheet = sky(((0, (222, 202, 158)), (1, (196, 172, 128))), seed, .16, size=(1060, 1500))
    d = ImageDraw.Draw(sheet)
    for x in range(0, 1060, 150): d.line([x, 0, x, 1500], fill=(176, 152, 112), width=3)
    for y in range(0, 1500, 150): d.line([0, y, 1060, y], fill=(176, 152, 112), width=3)
    ox, oy = 64, 300
    if coast:
        shore = [(0, 0), (250, 0), (300, 160), (240, 330), (330, 520), (380, 610), (300, 700), (360, 860), (280, 1060),
                 (330, 1260), (260, 1500), (0, 1500)]
        d.polygon(shore, fill=LANDC); d.line(shore[1:-1], fill=INKC, width=7)
        d.arc([300, 560, 460, 760], 250, 20, fill=INKC, width=9)       # breakwater, mouth to the east
        for i, (x, y) in enumerate(((130, 560), (190, 610), (110, 660), (210, 690), (150, 740), (90, 610), (230, 560))):
            d.rectangle([x - 18, y - 14, x + 18, y + 14], fill=INKC); d.polygon([(x - 24, y - 12), (x, y - 34), (x + 24, y - 12)], fill=INKC)
        d.text((150, 840), "THE TOWN", font=font(46), fill=INKC, anchor="mm")
    d.text((760, 1320), "OPEN SEA", font=font(54), fill=(120, 96, 66), anchor="mm")
    cx, cy = 860, 260
    for i in range(8):
        an = i * math.pi / 4; r = 100 if i % 2 == 0 else 50
        d.line([cx, cy, cx + r * math.cos(an), cy + r * math.sin(an)], fill=(110, 76, 52), width=8)
    bg.paste(sheet, (ox, oy))
    return bg

def harborchart(a, rng):
    """Maren's harbor chart on her desk. island: miles out (3..0) of the inked island; creep: [from, to] slides it
    during the shot; ink: it draws itself in; wet: fresh-ink shine; scrape: a knife scrapes it away; erase: it fades out;
    fade: the coast and town fade off the paper; blank: no coast at all; boat: a dotted route out to the island;
    lamp: a candle beside the chart; label: words over the map."""
    full, empty = _paper(171), _paper(171, coast=False)
    bg = empty if a.get("blank") else full
    isl, wisl = _ink_island(), _ink_island(True)
    knife = smooth((420, 60), lambda p: (p.rect((0, 18, 140, 42), (60, 40, 30, 255), 8),
                                          p.poly([(140, 14), (410, 26), (400, 34), (140, 46)], (200, 206, 214, 255))))
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("fade"):
            q = min(1, max(0, (p - .1) * 1.6))
            c.paste(Image.blend(full, empty, q).crop((0, 0, CW, CH)), (0, 0))
            d = ImageDraw.Draw(c)
        miles = a.get("island")
        if a.get("creep"):
            m0, m1 = a["creep"]; e = min(1, p * 1.3); e = e * e * (3 - 2 * e); miles = m0 + (m1 - m0) * e
        if miles is not None:
            x = _isle_x(miles); sp = wisl if a.get("wet") else isl
            alpha = 1.0
            if a.get("ink"): alpha = min(1, .1 + p * 1.6)
            if a.get("erase"): alpha = 1 - min(1, max(0, (p - .3) * 2.2))
            if a.get("scrape"): alpha = 1 - min(1, p * 1.3) * .85
            if alpha > 0:
                s2 = sp.copy(); s2.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
                if a.get("ink") and p < .6:
                    w = int(s2.width * min(1, .2 + p * 1.6)); s2 = s2.crop((0, 0, w, s2.height)); put(c, s2, x - (sp.width - w) / 2, ISLE_Y)
                else: put(c, s2, x, ISLE_Y)
            if a.get("wet"): glow(c, x + 40, ISLE_Y - 30, 60, (255, 250, 230), 70)
            if a.get("scrape"):
                r = random.Random(5)
                for k in range(int(min(1, p * 1.3) * 18)):
                    yy = ISLE_Y - 60 + r.randint(0, 120); xx = x - 110 + r.randint(0, 60)
                    d.line([(xx, yy), (xx + 160, yy - 20)], fill=(236, 224, 196), width=5)
                put(c, knife, x + 60 - 120 * math.sin(p * 9) * .5, ISLE_Y - 10 + 40 * math.sin(p * 4), -12)
        if a.get("boat") and miles is not None:
            sx, ex = 450, _isle_x(miles) - 60; end = min(1, p * 1.4)
            for k in range(int(end * 14)):
                x0 = sx + (ex - sx) * k / 14; d.line([x0, 1060, x0 + (ex - sx) / 28, 1060], fill=(140, 30, 26), width=10)
            bx = sx + (ex - sx) * end
            d.polygon([(bx - 34, 1030), (bx + 34, 1030), (bx + 22, 1052), (bx - 22, 1052)], fill=(140, 30, 26))
        if a.get("lamp"): candle(c, 1040, 1700, t)
        if a.get("label") and p > .08: _tag(d, 594, 560, a["label"], 104)
    return Shot(bg, draw, "dust")

def _townline(d, x0, base, col, lit=None, alpha=255):
    r = random.Random(9)
    for i in range(9):
        x = x0 + i * 74; h = r.randint(90, 170); y = base - (i % 3) * 30
        d.rectangle([x, y - h, x + 64, y], fill=col); d.polygon([(x - 8, y - h + 2), (x + 32, y - h - 50), (x + 72, y - h + 2)], fill=col)
        if lit and i % 2 == 0: d.rectangle([x + 20, y - h + 30, x + 42, y - h + 60], fill=lit)
    d.rectangle([x0 + 300, base - 330, x0 + 350, base - 60], fill=col)          # church tower
    d.polygon([(x0 + 290, base - 330), (x0 + 325, base - 420), (x0 + 360, base - 330)], fill=col)

def harbor(a, rng):
    """The fishing town from the water's edge. gone: the town and its hill fade away, leaving open sea; dawn: early light;
    boats: small rowboats tied at the pier."""
    stops = DUSK if a.get("dawn") else NIGHT
    sea_only = sky(stops, 181, .2)
    town = sea_only.copy(); d = ImageDraw.Draw(town)
    d.polygon([(0, 760), (420, 820), (760, 960), (900, 1080), (0, 1080)], fill=(14, 16, 26))
    _townline(d, 40, 900, (14, 16, 26), (255, 190, 90))
    d.rectangle([600, 1040, 1000, 1062], fill=(40, 30, 26))
    for x in range(620, 1000, 90): d.rectangle([x, 1040, x + 14, 1120], fill=(30, 22, 20))
    boat = smooth((200, 70), lambda p: p.poly([(0, 10), (200, 10), (160, 66), (40, 66)], (20, 16, 18, 255)))
    def draw(c, t, p):
        if a.get("gone"):
            q = min(1, max(0, (p - .15) * 1.6)); c.paste(Image.blend(town, sea_only, q), (0, 0))
        else:
            c.paste(town, (0, 0))
            for x, y in ((380, 820), (230, 760), (530, 840)): glow(c, x, y, 120, AMBER, 50)
        if a.get("boats") and not a.get("gone"):
            for i, x in enumerate((700, 880)): put(c, boat, x, 1110 + 8 * math.sin(t * 1.6 + i), 2 * math.sin(t + i))
        waves(c, t, 1080, .8)
    return Shot(bg=town if not a.get("gone") else sea_only, draw=draw, particles="mist", fog=a.get("fog", .45))

def isle(a, rng):
    """Out on the water. boat: a rowboat with two fishermen; island: an island on the horizon; lights: its windows lit
    (the town, far out at sea); dawn: grey early light."""
    bg = sky(DUSK if a.get("dawn") else NIGHT, 191, .2)
    if not a.get("dawn"): moon(bg, 880, 420, 56)
    d = ImageDraw.Draw(bg)
    if a.get("island") or a.get("lights"):
        d.polygon([(250, 1000), (380, 900), (560, 870), (760, 900), (900, 1000)], fill=(10, 12, 22))
        _townline(d, 300, 960, (10, 12, 22), (255, 196, 100) if a.get("lights") else None)
    def art(p):
        p.poly([(10, 140), (330, 140), (280, 210), (60, 210)], (24, 18, 18, 255))
        for x in (110, 230):
            p.oval((x - 24, 30, x + 24, 78), (10, 12, 20, 255)); p.poly([(x - 40, 142), (x, 70), (x + 40, 142)], (10, 12, 20, 255))
        p.line([(150, 120), (330, 200)], (110, 84, 60, 255), 8)
    rowboat = rim(smooth((340, 220), art), (190, 170, 160) if a.get("dawn") else (150, 190, 215))
    def draw(c, t, p):
        if a.get("lights"):
            for x in (330, 480, 630, 780): glow(c, x, 880, 90, AMBER, 70)
        waves(c, t, 1000, .7)
        if a.get("boat"): put(c, rowboat, 560 + 40 * p, 1230 + 14 * math.sin(t * 1.8), 3 * math.sin(t * 1.5))
        waves(c, t + 2, 1330, .9)
    return Shot(bg, draw, "mist", a.get("fog", .7 if a.get("dawn") else .4))

def mapdesk(a, rng):
    """Maren's room: a window over the harbor, her desk with the chart, a candle. dawn: grey light in the window;
    knife: a blade in her hand; empty: she is not there."""
    bg = _room(201, (46, 34, 30))
    d = ImageDraw.Draw(bg)
    wx0, wy0, wx1, wy1 = 300, 380, 890, 980
    out = sky(DUSK if a.get("dawn") else NIGHT, 203, .2, size=(wx1 - wx0, wy1 - wy0))
    if not a.get("dawn"): moon(out, 430, 150, 44)
    od = ImageDraw.Draw(out)
    od.rectangle([0, 400, out.width, out.height], fill=(16, 36, 56))
    for y in range(420, out.height, 40): od.line([0, y, out.width, y], fill=(34, 62, 86), width=3)
    bg.paste(out, (wx0, wy0))
    frame = (70, 50, 40)
    d.rectangle([wx0 - 26, wy0 - 26, wx1 + 26, wy1 + 26], outline=frame, width=26)
    d.line([(595, wy0), (595, wy1)], fill=frame, width=16); d.line([(wx0, 680), (wx1, 680)], fill=frame, width=16)
    d.rectangle([60, 1220, 1130, 1300], fill=(86, 56, 38)); d.rectangle([90, 1300, 140, 1700], fill=(60, 40, 28))
    d.rectangle([1050, 1300, 1100, 1700], fill=(60, 40, 28))
    d.polygon([(380, 1150), (1000, 1150), (1060, 1240), (320, 1240)], fill=PAPER)
    d.polygon([(380, 1150), (470, 1150), (450, 1240), (320, 1240)], fill=LANDC)
    d.ellipse([560, 1180, 640, 1214], fill=INKC)
    her = person("woman", light=AMBER).resize((300, 620), Image.LANCZOS)
    def draw(c, t, p):
        if not a.get("empty"): put(c, her, 230, 1180 + 3 * math.sin(t * 1.1))
        if a.get("knife"):
            dd = ImageDraw.Draw(c); x = 330 + 30 * math.sin(t * 6)
            dd.line([(x, 1110), (x + 150, 1160)], fill=(210, 216, 224), width=10); glow(c, x + 120, 1150, 40, (255, 255, 255), 120)
        candle(c, 900, 1080, t)
    return Shot(bg, draw, "dust", .1)

# --- Tunguska, 1908 ---
MORNING = ((0, (52, 82, 120)), (.35, (150, 150, 158)), (.52, (240, 190, 134)), (1, (24, 28, 36)))

def _log(d, x0, y0, x1, y1, w, col, lit):
    """A fallen trunk with a light top edge and a torn root end at (x0, y0)."""
    d.line([(x0, y0), (x1, y1)], fill=col, width=w)
    d.line([(x0, y0 - w * .3), (x1, y1 - w * .3)], fill=lit, width=max(2, w // 5))
    for k in (-1, 0, 1):
        s = 1 if x1 > x0 else -1
        d.line([(x0, y0), (x0 - s * w * 1.3, y0 + k * w)], fill=col, width=max(3, w // 3))

def taiga(a, rng):
    """Endless Siberian forest under a big sky. fireball: it crosses the sky trailing smoke; flash: a white burst;
    split: a farmer on his chair as the sky tears open (before: not yet; thrown: he is knocked off it); nightglow: a night sky that will
    not go dark; burst: an asteroid breaks apart high up; label: words beside the height arrow."""
    night = a.get("nightglow")
    stops = ((0, (18, 30, 62)), (.3, (52, 104, 128)), (.52, (196, 206, 150)), (1, (10, 18, 26))) if night else MORNING
    bg = sky(stops, 231, .2); d = ImageDraw.Draw(bg)
    d.polygon([(0, 1120), (300, 1040), (620, 1090), (900, 1020), (CW, 1080), (CW, 1400), (0, 1400)], fill=(74, 78, 92) if not night else (36, 56, 66))
    _treeline(d, random.Random(233), 1230, (40, 50, 58) if not night else (20, 36, 44), 130, 240, 52)
    d.rectangle([0, 1250, CW, CH], fill=(24, 32, 38) if not night else (12, 22, 28))
    _treeline(d, random.Random(235), 1450, (14, 20, 26), 200, 330, 84)
    d.rectangle([0, 1470, CW, CH], fill=(9, 13, 18))
    farm = a.get("split")
    if farm:
        d.polygon([(0, 1290), (CW, 1250), (CW, CH), (0, CH)], fill=(26, 24, 26))
        d.rectangle([800, 990, 1188, 1300], fill=(44, 32, 28)); d.polygon([(750, 1000), (980, 830), (1188, 960), (1188, 1000)], fill=(28, 22, 24))
        d.rectangle([900, 1090, 990, 1300], fill=(20, 15, 15))
    chair = rim(smooth((170, 230), lambda p: (p.line([(30, 10), (30, 220)], (24, 16, 14, 255), 14), p.line([(140, 120), (140, 220)], (24, 16, 14, 255), 14),
                 p.line([(24, 122), (148, 122)], (24, 16, 14, 255), 16), p.line([(30, 30), (30, 90)], (60, 40, 30, 255), 20))), (255, 200, 140))
    man = person("man", light=(255, 214, 160)).resize((210, 434), Image.LANCZOS)
    def sit(p):
        k = (12, 15, 24, 255)
        p.poly([(40, 120), (128, 120), (136, 290), (30, 290)], k); p.line([(80, 280), (200, 284)], k, 46); p.line([(196, 284), (200, 420)], k, 34)
        p.line([(190, 424), (236, 424)], k, 24); p.line([(110, 150), (150, 230), (190, 256)], k, 24)
        p.oval((44, 30, 132, 118), k); p.poly([(30, 58), (146, 58), (120, 46), (114, 16), (62, 16), (56, 46)], k)
    seated = rim(smooth((250, 440), sit), (255, 214, 160))
    def fire(c, x, y, r):
        glow(c, x, y, r * 4, (255, 170, 80), 220); glow(c, x, y, r * 2, (255, 240, 200), 255)
        ImageDraw.Draw(c).ellipse([x - r * .6, y - r * .6, x + r * .6, y + r * .6], fill=(255, 250, 232))
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if night:
            for i in range(4):
                glow(c, 150 + i * 300 + 40 * math.sin(t * .5 + i), 950 - 60 * (i % 2), 420, (222, 232, 160), 60 + 25 * math.sin(t + i))
        if a.get("fireball"):
            q = min(1, p * 1.1); x, y = 1080 - 760 * q, 380 + 440 * q
            for k in range(22):
                f = k / 22; r = 16 + 46 * f
                sx, sy = x + (1130 - x) * f, y + (340 - y) * f + 8 * math.sin(k * 2 + t)
                glow(c, sx, sy, r * 2, (74, 66, 72), 170)
            fire(c, x, y, 46)
        if a.get("flash"):
            q = max(0, 1 - abs(p - .3) * 1.5)
            glow(c, 400, 760, 1150, (255, 246, 220), 90 + 165 * q); fire(c, 400, 760, 80 + 110 * q)
        if a.get("burst"):
            q = min(1, p * 2.6); x, y = 1050 - 456 * q, 330 + 330 * q
            if q < 1:
                glow(c, x, y, 190, (255, 150, 70), 220); d.polygon([(x - 50, y + 6), (x - 16, y - 44), (x + 40, y - 36), (x + 54, y + 14), (x + 6, y + 50)], fill=(92, 66, 58))
            else:
                k = min(1, (p - .385) * 1.8); fire(c, 594, 660, 90 + 60 * k)
                for i in range(14):
                    an = i * 2.4; r = 130 + (190 + 23 * (i % 5)) * k; s = 13 * (1 - .8 * k)
                    ex, ey = 594 + r * math.cos(an), 660 + r * math.sin(an) * .8
                    d.ellipse([ex - s, ey - s, ex + s, ey + s], fill=(255, 190, 110))
            if a.get("wave") and p > .4:
                k = (p - .4) / .6
                for i in range(3):
                    r = 220 + 620 * max(0, k - i * .16)
                    d.arc([594 - r, 660 - r, 594 + r, 660 + r], 35, 145, fill=(255, 226, 176), width=12)
            if a.get("label") and p > .3:
                d.line([(170, 1230), (170, 700)], fill=AMBER, width=12)
                for yy, s in ((672, -1), (1258, 1)): d.polygon([(170, yy), (138, yy - s * 48), (202, yy - s * 48)], fill=AMBER)
                _tag(d, 594, 990, a["label"], 120)
        if farm:
            q = min(1, p * 2.4)
            q = 1 if a.get("thrown") else 0 if a.get("before") else min(1, p * 1.8)
            if q:                                            # a tear of light, wide at the top, opening downward
                bot = 1060 * q; w = lambda y: 10 + 150 * q * (1 - y / 1120) ** 1.2
                for y in range(0, int(bot), 110): glow(c, 560, y, 210 + w(y) * 1.4, (255, 190, 100), 105)
                ys = [y for y in range(0, int(bot), 60)] + [bot]; jag = lambda y, k: 13 * math.sin(y * .045 + k)
                for col, f in (((255, 206, 120), 1), ((255, 248, 226), .62)):
                    d.polygon([(560 - w(y) * f + jag(y, 0), y) for y in ys] + [(560 + w(y) * f + jag(y, 2), y) for y in reversed(ys)], fill=col)
            if a.get("thrown"):
                k = min(1, p * 2.2); e = 1 - (1 - k) ** 2
                put(c, chair, 420 - 60 * e, 1310, 80 * e); put(c, man, 470 + 200 * e, 1180 - 110 * math.sin(math.pi * k) + 110 * e, -78 * e)
            else:
                put(c, chair, 390, 1290); put(c, seated, 440, 1215 + 2 * math.sin(t * 2))
    return Shot(bg, draw, "dust", a.get("fog", .15))

def poles(a, rng):
    """Under the blast: bare trunks still upright like telegraph poles, every other tree flat around them.
    kulik: an explorer with a lantern-lit pack looks up at them; flat: only fallen trees, no poles."""
    bg = sky(((0, (38, 48, 70)), (.36, (128, 122, 132)), (.5, (226, 178, 132)), (1, (30, 28, 32))), 241, .24)
    d = ImageDraw.Draw(bg); r = random.Random(243)
    d.polygon([(0, 1090), (280, 1020), (640, 1060), (940, 1000), (CW, 1050), (CW, 1300), (0, 1300)], fill=(98, 90, 98))
    d.polygon([(0, 1150), (CW, 1130), (CW, CH), (0, CH)], fill=(66, 56, 56))
    for row in range(9):                                     # fallen trunks, bigger toward us
        y = 1170 + row * row * 9 + row * 26; w = 9 + row * 4
        for x in range(-100, CW + 160, 100 + row * 22):
            xx = x + r.randint(-40, 40); s = 1 if xx > 594 else -1; ln = 90 + row * 34
            v = 52 - row * 4
            _log(d, xx, y + r.randint(-14, 14), xx + s * ln, y + r.randint(6, 26) + row * 3, w, (v, v - 10, v - 12), (150 - row * 6, 122 - row * 6, 102 - row * 6))
    if not a.get("flat"):
        for x, top, base, w in ((330, 800, 1230, 20), (470, 740, 1250, 24), (850, 770, 1240, 22), (990, 850, 1215, 16), (190, 860, 1210, 16),
                                (640, 660, 1330, 34), (400, 690, 1400, 38), (890, 640, 1420, 42)):
            lean = r.randint(-12, 12)
            d.polygon([(x - w / 2 + lean, top), (x + w * .1 + lean, top - 34), (x + w / 2 + lean, top + 14), (x + w * .8, base), (x - w * .8, base)], fill=(30, 24, 28))
            d.line([(x + w * .38 + lean, top + 16), (x + w * .6, base - 4)], fill=(222, 172, 124), width=max(4, w // 5))
            for k in range(4):                               # snapped branch stubs
                y = top + 70 + k * (base - top) / 6; s = 1 if k % 2 else -1
                d.line([(x + lean * .6, y), (x + lean * .6 + s * w * 1.1, y - 12)], fill=(30, 24, 28), width=max(4, w // 4))
    man = person("man", light=(255, 200, 140)).resize((190, 393), Image.LANCZOS)
    def draw(c, t, p):
        glow(c, 594, 1010, 620, (255, 214, 160), 60)
        if a.get("kulik"):
            x = 180 + 330 * p; put(c, man, x, 1290 + 6 * abs(math.sin(t * 5)))
        if a.get("label") and p > .25: _tag(ImageDraw.Draw(c), 594, 520, a["label"], 120)
    return Shot(bg, draw, "dust", .35)

def fallmap(a, rng):
    """The blast zone from straight above: every fallen tree points away from the middle. butterfly: the shape lights up;
    label: big words; crater: a dashed ring marks where a crater should be."""
    bg = sky(((0, (58, 66, 54)), (1, (44, 50, 44))), 251, .3); d = ImageDraw.Draw(bg); r = random.Random(253)
    cx, cy = 594, 980
    def reach(an):                                           # butterfly outline: two wings, narrow body
        return 200 + 370 * abs(math.cos(an)) ** .7 * (1 + .25 * math.cos(4 * an + math.pi)) + 40 * math.sin(an)
    shape = [(cx + reach(k * math.pi / 60) * math.cos(k * math.pi / 60), cy + 1.55 * reach(k * math.pi / 60) * math.sin(k * math.pi / 60)) for k in range(120)]
    for _ in range(1500):                                    # living forest outside
        x, y = r.randint(0, CW), r.randint(0, CH)
        if not _inside(x, y, shape):
            s = r.randint(12, 24); g = r.randint(0, 16)
            d.ellipse([x - s, y - s, x + s, y + s], fill=(20 + g, 42 + g, 36 + g)); d.ellipse([x - s * .5, y - s * .6, x + s * .2, y], fill=(40 + g, 66 + g, 52 + g))
    d.polygon(shape, fill=(112, 92, 72))
    for _ in range(1100):
        x, y = r.randint(0, CW), r.randint(200, 1800)
        dx, dy = x - cx, y - cy; m = math.hypot(dx, dy)
        if m < 95 or not _inside(x, y, shape): continue
        ux, uy = dx / m, dy / m; ln = r.randint(34, 58)
        if not _inside(x + ux * ln, y + uy * ln, shape): continue
        d.line([(x, y), (x + ux * ln, y + uy * ln)], fill=(52, 38, 32), width=9)
        d.line([(x, y - 2), (x + ux * ln, y + uy * ln - 2)], fill=(204, 172, 134), width=3)
    for k in range(14):
        an = k * 2.4; q = 16 + 5 * k; d.ellipse([cx + q * math.cos(an) - 8, cy + q * math.sin(an) - 8, cx + q * math.cos(an) + 8, cy + q * math.sin(an) + 8], fill=(36, 26, 24), outline=(214, 180, 140), width=3)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("butterfly"):
            n = max(2, int(120 * min(1, p * 1.7))); d.line((shape + shape[:1])[:n + 1], fill=AMBER, width=14, joint="curve")
        elif a.get("crater"):
            for k in range(18):
                an = k * math.pi / 9 + t * .2
                d.arc([cx - 190, cy - 190, cx + 190, cy + 190], math.degrees(an), math.degrees(an) + 11, fill=(255, 236, 210), width=13)
            glow(c, cx, cy, 230, (255, 220, 170), 70)
        else:
            for k in range(12):                              # arrows run outward
                an = k * math.pi / 6; q = 120 + 210 * ((p * 1.5 + (k % 3) * .1) % 1)
                x, y = cx + q * math.cos(an), cy + q * math.sin(an); px, py = -math.sin(an), math.cos(an)
                d.polygon([(x + 46 * math.cos(an), y + 46 * math.sin(an)), (x + 24 * px, y + 24 * py), (x - 24 * px, y - 24 * py)], fill=AMBER)
        if a.get("label"): _tag(d, 594, 610, a["label"], 116)
    return Shot(bg, draw, "dust", 0)

def bog(a, rng):
    """A bog cut open from the side. full: brim full of dark water; drain: the water sinks; stump: an old tree stump on the
    bottom; lake: clear blue lake instead, with rock: a buried chunk (a disputed idea, so it is drawn as a dashed outline)."""
    lake = a.get("lake")
    bg = sky(NIGHT if a.get("night") else MORNING, 261, .2); d = ImageDraw.Draw(bg)
    _treeline(d, random.Random(263), 960, (40, 50, 54), 120, 230, 56)
    d.polygon([(0, 960), (CW, 960), (CW, CH), (0, CH)], fill=(58, 42, 34))
    for k, col in enumerate(((78, 84, 54), (70, 52, 40), (54, 40, 34), (42, 32, 30), (32, 26, 28))):
        y = 950 + (0, 40, 230, 440, 660)[k]
        d.polygon([(0, y), (300, y + 12), (700, y - 8), (CW, y + 8), (CW, CH), (0, CH)], fill=col)
    rr = random.Random(265)
    for _ in range(90):
        x, y = rr.randint(0, CW), rr.randint(1030, 2080); s = rr.randint(4, 13); d.ellipse([x - s, y - s * .7, x + s, y + s * .7], fill=(92, 74, 60))
    depth = 1400
    bowl = [(150, 956), (210, 1120), (330, 1290), (480, depth - 20), (594, depth), (710, depth - 20), (860, 1290), (980, 1120), (1040, 956)]
    d.polygon(bowl, fill=(30, 26, 28)); d.line(bowl, fill=(128, 98, 72), width=10, joint="curve")
    mask = Image.new("L", (CW, CH), 0); ImageDraw.Draw(mask).polygon(bowl, fill=255)
    def art(p):
        c = (112, 78, 54, 255)
        p.poly([(110, 60), (230, 50), (245, 210), (310, 280), (30, 280), (92, 210)], c)
        p.poly([(110, 60), (92, 210), (30, 280), (120, 280)], (76, 52, 40, 255))
        p.line([(60, 262), (8, 292)], c, 22); p.line([(280, 262), (332, 292)], c, 22)
        p.oval((106, 28, 234, 82), (204, 164, 116, 255))
        for k in (12, 26, 40): p.oval((106 + k, 28 + k * .42, 234 - k, 82 - k * .42), None, (126, 88, 60), 4)
    stump = smooth((340, 300), art)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("stump"):
            glow(c, 594, 1290, 330, AMBER, 130); put(c, stump, 594, 1262)
        if lake or a.get("full") or a.get("drain"):
            lvl = 985 + (400 * min(1, p * 1.15) if a.get("drain") else 0)
            col = (40, 104, 136) if lake else (46, 58, 48)
            w = Image.new("L", (CW, CH), 0); wd = ImageDraw.Draw(w)
            wd.polygon([(x, lvl + 5 * math.sin(x / 60 + t * 2)) for x in range(0, CW + 30, 30)] + [(CW, CH), (0, CH)], fill=215)
            c.paste(Image.new("RGB", (CW, CH), col), (0, 0), ImageChops.multiply(w, mask))
            if a.get("drain"):
                d.line([(1010, 900), (900, 900), (720, min(1370, lvl + 60))], fill=(150, 112, 74), width=24, joint="curve")
                d.line([(1010, 900), (1188, 920)], fill=(150, 112, 74), width=24)
        if a.get("rock"):
            pts = [(500, 1560), (560, 1486), (650, 1500), (704, 1570), (650, 1640), (545, 1640)]
            glow(c, 600, 1565, 240, (255, 170, 90), 90 + 50 * math.sin(t * 3))
            for k in range(6):
                (x0, y0), (x1, y1) = pts[k], pts[(k + 1) % 6]
                for j in (0, .5): d.line([(x0 + (x1 - x0) * j, y0 + (y1 - y0) * j), (x0 + (x1 - x0) * (j + .3), y0 + (y1 - y0) * (j + .3))], fill=(255, 206, 140), width=11)
        if a.get("label") and p > .2: _tag(d, 594, 560, a["label"], 116)
    return Shot(bg, draw, "dust", .1)

# --- solar storm stories (1859, and an imagined one today) ---
AURORA_SKY = ((0, (10, 10, 34)), (.4, (30, 38, 72)), (.6, (54, 66, 84)), (1, (8, 12, 24)))

def _aurora(c, t, box=(0, 180, CW, 1200), strength=1.0):
    """Moving curtains of light, green at the foot and red at the top, added onto the sky inside box."""
    x0, y0, x1, y1 = box; w, h = (x1 - x0) // 8, (y1 - y0) // 8
    X, Y = np.meshgrid(np.arange(w) * 8 + x0, np.linspace(0, 1, h)); out = np.zeros((h, w, 3))
    for k, (foot, amp, freq, gain) in enumerate(((.62, .10, 150, .8), (.80, .08, 210, 1.0), (.95, .05, 120, .6))):
        edge = foot + amp * np.sin(X / freq + t * (.5 + .13 * k) + k * 2.1) + amp * .5 * np.sin(X / (freq * .37) - t * .7)
        up = edge - Y                                         # distance above the curtain's foot
        body = np.where(up > 0, np.exp(-up * 3.4), np.exp(up * 34))
        rays = .62 + .38 * np.sin(X / 17 + 3 * np.sin(X / 90 + t * .4) + t * 1.1 + k)
        top = np.clip(up * 2.3, 0, 1)[..., None]
        out += (body * rays * gain * strength)[..., None] * ((1 - top) * np.array([70, 225, 140]) + top * np.array([225, 60, 105]))
    out *= np.clip(Y * 7, 0, 1)[..., None]
    im = Image.fromarray(np.clip(out, 0, 255).astype("uint8")).resize((x1 - x0, y1 - y0), Image.BICUBIC)
    c.paste(ImageChops.add(c.crop(box), im), (x0, y0))

def _stars(img, seed, y1, n=160):
    d, r = ImageDraw.Draw(img), random.Random(seed)
    for _ in range(n):
        x, y, s = r.randrange(CW), r.randrange(y1), r.choice([1, 2, 2, 3])
        d.ellipse([x, y, x + s, y + s], fill=(225, 230, 250))

def telegraph(a, rng):
    """An 1859 telegraph desk: key, paper tape, battery jars, a window full of aurora. The battery wire hangs loose, cut off
    from the key (plugged: still joined). tape: dots and dashes run out; sky: glow creeps along the line from the window;
    sparks: the key spits sparks; fire: the paper tape burns; label: big words."""
    bg = _room(301, (62, 44, 38)); d = ImageDraw.Draw(bg)
    wx0, wy0, wx1, wy1 = 300, 640, 890, 1010
    out = sky(AURORA_SKY, 303, .2, size=(wx1 - wx0, wy1 - wy0)); bg.paste(out, (wx0, wy0))
    d.rectangle([60, 1330, CW - 60, 1392], fill=(116, 74, 46)); d.rectangle([60, 1330, CW - 60, 1342], fill=(172, 118, 74))
    for x in (110, 1010): d.rectangle([x, 1392, x + 60, 1900], fill=(62, 40, 30))
    def key_art(p):
        brass, dark, lit = (188, 136, 62, 255), (92, 62, 32, 255), (246, 206, 126, 255)
        p.rect((10, 190, 430, 232), (54, 34, 26, 255), 8); p.line([(16, 194), (424, 194)], (120, 80, 52), 5)
        p.poly([(196, 192), (216, 118), (250, 118), (270, 192)], dark)
        p.rect((362, 150, 392, 192), dark); p.rect((60, 156, 92, 192), dark)
    base = smooth((440, 240), key_art)
    def lever_art(p):
        p.line([(40, 60), (420, 40)], (188, 136, 62, 255), 20); p.line([(40, 53), (420, 33)], (250, 214, 140), 5)
        p.oval((8, 14, 92, 50), (30, 22, 24, 255)); p.oval((20, 18, 60, 32), (96, 78, 72, 255)); p.oval((212, 34, 242, 64), (246, 206, 126, 255))
    lever = smooth((440, 110), lever_art)
    def jar_art(p):
        p.rect((10, 40, 130, 230), (74, 112, 116, 255), 16, (168, 204, 200), 6)
        p.rect((22, 104, 118, 222), (50, 84, 120, 255), 8); p.rect((50, 14, 66, 180), (190, 120, 74, 255)); p.rect((80, 14, 96, 180), (170, 178, 184, 255))
        p.line([(28, 60), (28, 200)], (214, 238, 234), 6)
    jar = smooth((140, 240), jar_art)
    frame = (92, 64, 48)
    def draw(c, t, p):
        _aurora(c, t, (wx0, wy0, wx1, wy1), 1.1)
        d = ImageDraw.Draw(c)
        d.rectangle([wx0 - 24, wy0 - 24, wx1 + 24, wy1 + 24], outline=frame, width=24)
        d.line([(595, wy0), (595, wy1)], fill=frame, width=14); d.line([(wx0, 825), (wx1, 825)], fill=frame, width=14)
        d.rectangle([wx0 - 50, wy1 + 20, wx1 + 50, wy1 + 54], fill=(112, 78, 56))
        glow(c, 595, 900, 560, (110, 210, 160), 46); glow(c, 400, 1230, 420, AMBER, 90)
        line = [(250, 1286), (160, 1210), (150, 1060), (210, 960), (wx0 - 6, 930)]      # the long line leaves by the window
        d.line(line, fill=(34, 24, 24), width=11, joint="curve"); d.line([(x - 2, y - 3) for x, y in line], fill=(198, 140, 86), width=4, joint="curve")
        if a.get("sky"):
            for k in range(4):
                q = (t * .55 + k / 4) % 1 * (len(line) - 1); i = min(int(q), len(line) - 2); f = q - i
                x, y = [line[-1 - i][j] + (line[-2 - i][j] - line[-1 - i][j]) * f for j in (0, 1)]
                glow(c, x, y, 66, (120, 255, 180), 235)
        for x in (800, 930): c.paste(jar, (x, 1092), jar)
        d.line([(866, 1108), (936, 1080), (988, 1108)], fill=(198, 140, 86), width=8)
        if a.get("plugged"): d.line([(620, 1290), (700, 1318), (770, 1240), (856, 1108)], fill=(198, 140, 86), width=10, joint="curve")
        else:                                                # two loose ends, a clear gap
            sw = 7 * math.sin(t * 1.6)
            d.line([(856, 1108), (806, 1070), (766, 1100), (752 + sw, 1176)], fill=(214, 152, 92), width=10, joint="curve")
            d.line([(620, 1300), (668, 1318), (704, 1300)], fill=(214, 152, 92), width=10, joint="curve")
            for x, y in ((752 + sw, 1180), (708, 1298)):
                glow(c, x, y, 40, AMBER, 190); d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 226, 160))
        beat = a.get("tape", True) and math.sin(t * 13) + math.sin(t * 7.7) > .1
        c.paste(base, (220, 1102), base); put(c, lever, 440, 1212, 2.6 if beat else -.6)
        if beat: glow(c, 595, 1262, 90, (170, 255, 200), 220)
        # paper tape falls off the desk front, marks moving along it
        tx0, tx1, ty = 330, 880, 1424
        d.polygon([(tx0, ty), (tx1, ty - 6), (tx1, ty + 62), (tx0, ty + 68)], fill=(234, 220, 184)); d.line([(tx0, ty + 68), (tx1, ty + 62)], fill=(150, 128, 96), width=5)
        if a.get("tape", True):
            x, k, off = tx0 - 80, 0, (t * 120) % 288
            pat = (54, 14, 14, 54, 14, 54)
            while x + off < tx1 - 60:
                w = pat[k % 6]
                if x + off > tx0 + 8: d.rounded_rectangle([x + off, ty + 24, x + off + w, ty + 40], 7, fill=(52, 34, 30))
                x += w + 14; k += 1
        if a.get("sparks"):
            r = random.Random(int(t * 12)); glow(c, 600, 1250, 230, (190, 220, 255), 150 + r.randint(0, 100))
            for _ in range(7):
                an, ln = r.uniform(-3.0, -.1), r.randint(70, 190); x, y = 600 + ln * .5 * math.cos(an), 1250 + ln * .5 * math.sin(an)
                d.line([(600, 1250), (x + r.randint(-18, 18), y), (600 + ln * math.cos(an), 1250 + ln * math.sin(an))], fill=(236, 244, 255), width=6)
        if a.get("fire"):
            grow = .45 + .75 * min(1, p * 1.5)
            for k in range(7):
                x = 640 + (k - 3) * 42 * grow; hh = (150 + 50 * math.sin(k * 2.3)) * grow * (1 + .18 * math.sin(t * 11 + k * 1.9))
                for s, col in ((1, (226, 92, 40)), (.62, (255, 168, 62)), (.3, (255, 236, 170))):
                    d.polygon([(x - 34 * s * grow, ty + 34), (x + 9 * math.sin(t * 9 + k), ty + 34 - hh * s), (x + 34 * s * grow, ty + 34)], fill=col)
            glow(c, 640, ty - 60, 380 * grow, (255, 140, 60), 150)
        if a.get("label") and p > .15: _tag(d, 594, 545, a["label"], 110)
    return Shot(bg, draw, "embers" if a.get("fire") else "dust", 0)

def aurora(a, rng):
    """Night sky on fire with northern lights over hills and a telegraph line. paper: a newspaper held up, readable; camp:
    miners in the mountains, tents and a breakfast pan on the fire; label: big words."""
    bg = sky(AURORA_SKY, 311, .15); _stars(bg, 313, 1000); r = random.Random(315)
    base = bg.copy(); land = layer(); d = ImageDraw.Draw(land)
    if a.get("camp"):
        d.polygon([(0, 1130), (170, 860), (290, 1000), (480, 740), (640, 960), (790, 820), (980, 1040), (1100, 930), (CW, 1010), (CW, CH), (0, CH)], fill=(26, 32, 52, 255))
        for x, y, w in ((480, 740, 70), (790, 820, 50), (170, 860, 46)): d.polygon([(x, y), (x - w, y + w * 1.5), (x - w * .2, y + w * 1.1), (x + w * .3, y + w * 1.6), (x + w, y + w * 1.4)], fill=(150, 196, 190, 255))
    else:
        d.polygon([(0, 1190)] + [(x, 1150 + 50 * math.sin(x / 190) + 22 * math.sin(x / 70)) for x in range(0, CW + 30, 30)] + [(CW, CH), (0, CH)], fill=(20, 32, 42, 255))
    d.polygon([(0, 1330), (400, 1300), (800, 1322), (CW, 1290), (CW, CH), (0, CH)], fill=(11, 17, 26, 255))
    if a.get("camp"):
        for x in (210, 985):
            d.polygon([(x - 170, 1390), (x, 1130), (x + 170, 1390)], fill=(128, 112, 92, 255)); d.polygon([(x - 44, 1390), (x, 1160), (x + 44, 1390)], fill=(34, 26, 28, 255))
    else:
        for k in range(6):                                    # telegraph poles marching to the horizon
            x, y, h = 1090 - 190 * k + 9 * k * k, 1400 - 36 * k, 520 * .72 ** k
            d.line([(x, y), (x, y - h)], fill=(8, 10, 16, 255), width=max(5, int(22 * .72 ** k))); d.line([(x - h * .16, y - h * .9), (x + h * .16, y - h * .9)], fill=(8, 10, 16, 255), width=max(4, int(14 * .72 ** k)))
            if k:
                px, py, ph = prev
                for s in (-.16, .16): d.line([(px + ph * s, py - ph * .9), ((px + x) / 2, (py - ph * .9 + y - h * .9) / 2 + h * .12), (x + h * s, y - h * .9)], fill=(14, 18, 26, 255), width=4)
            prev = (x, y, h)
    man = person("man", light=(140, 240, 180)).resize((210, 434), Image.LANCZOS)
    paper = None
    if a.get("paper"):
        def art(p):
            p.poly([(20, 40), (330, 20), (330, 560), (20, 580)], (232, 224, 196, 255)); p.poly([(330, 20), (640, 40), (640, 580), (330, 560)], (214, 206, 180, 255))
            p.text((175, 78), "THE DAILY", 46, (40, 32, 34)); p.text((485, 78), "NEWS", 46, (40, 32, 34))
            for x0 in (44, 188, 352, 496):
                for k in range(17): p.line([(x0, 130 + k * 25), (x0 + (120 if k % 5 != 4 else 70), 130 + k * 25)], (92, 82, 78), 7)
            for x in (6, 604): p.oval((x, 330, x + 52, 440), (176, 122, 92, 255))
        paper = smooth((660, 600), art)
    def draw(c, t, p):
        _aurora(c, t, (0, 180, CW, 1200), 1.15); c.paste(land, (0, 0), land)
        if a.get("camp"):
            glow(c, 594, 1370, 420 + 14 * math.sin(t * 9), (255, 150, 70), 170); dd = ImageDraw.Draw(c)
            put(c, man, 400, 1240 + 3 * math.sin(t * 1.7)); put(c, man, 800, 1240 - 3 * math.sin(t * 1.5))
            for k in range(5):
                x = 594 + (k - 2) * 26; hh = 90 + 26 * math.sin(t * 10 + k * 2)
                dd.polygon([(x - 24, 1430), (x + 6 * math.sin(t * 8 + k), 1430 - hh), (x + 24, 1430)], fill=(255, 160 + 14 * k, 70))
            dd.line([(520, 1440), (670, 1424)], fill=(70, 46, 34), width=20); dd.line([(520, 1424), (670, 1440)], fill=(88, 58, 42), width=20)
            dd.line([(660, 1336), (770, 1300)], fill=(58, 60, 70), width=14); dd.ellipse([520, 1316, 670, 1356], fill=(58, 60, 70)); dd.ellipse([534, 1318, 656, 1344], fill=(30, 32, 40))
            for x in (570, 618): dd.ellipse([x - 21, 1319, x + 21, 1343], fill=(246, 244, 234)); dd.ellipse([x - 8, 1325, x + 8, 1337], fill=(255, 190, 60))
        if paper: put(c, paper, 594, 1120 + 5 * math.sin(t * 1.4), 1.2 * math.sin(t))
        if a.get("label") and p > .15: _tag(ImageDraw.Draw(c), 594, 545, a["label"], 120)
    return Shot(base, draw, "dust", 0)

def _disc_sun(size):
    y, x = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]; rr = np.sqrt(x * x + y * y)
    n = noise(size, size, 34, 321) * .6 + noise(size, size, 11, 322) * .4
    lum = np.clip(1.06 - .42 * rr ** 3, 0, 1)[..., None] * (.84 + .32 * n[..., None])
    rgb = np.clip(lum * np.array([255, 178, 74]), 0, 255).astype("uint8")
    im = Image.fromarray(rgb).convert("RGBA"); im.putalpha(Image.fromarray((np.clip((1 - rr) * size / 4, 0, 1) * 255).astype("uint8")))
    return im

def sunspots(a, rng):
    """The Sun up close with a dark group of sunspots. flash: a white burst from the spots; cloud: a storm cloud swells off the
    Sun toward us; label: big words."""
    bg = sky(((0, (6, 4, 14)), (.55, (40, 16, 26)), (1, (8, 5, 14))), 325, .3); _stars(bg, 327, CH, 240)
    glow(bg, 594, 1010, 840, (255, 120, 50), 170)
    sun = _disc_sun(900); d = ImageDraw.Draw(sun); r = random.Random(329)
    for x, y, s in ((500, 380, 50), (584, 412, 34), (438, 432, 24), (548, 462, 18), (626, 366, 14), (470, 330, 12)):
        pts = lambda k: [(x + k * s * (1 + .16 * math.sin(i * 2.2 + s)) * math.cos(i * .524), y + .8 * k * s * (1 + .16 * math.cos(i * 1.7 + s)) * math.sin(i * .524)) for i in range(12)]
        d.polygon(pts(1.45), fill=(176, 92, 34, 255)); d.polygon(pts(.85), fill=(48, 20, 16, 255))
    def draw(c, t, p):
        put(c, sun, 594, 1010); fx, fy = 660, 960
        if a.get("flash"):
            q = max(0, min(1, (p - .22) * 7)) * (1 - .45 * max(0, p - .5))
            glow(c, fx, fy, 60 + 480 * q, (255, 255, 255), 255 * q)
            if q:
                dd = ImageDraw.Draw(c)
                for x, y, w in ((622, 940, 78), (696, 984, 56)): dd.ellipse([x - w * q, y - w * .5 * q, x + w * q, y + w * .5 * q], fill=(255, 255, 255))
        if a.get("cloud"):
            for k in range(16):
                an = k * .3927 + .3 * math.sin(t * .7 + k); rr = (60 + 470 * p) * (.75 + .25 * math.sin(k * 2.7))
                glow(c, fx + rr * math.cos(an), fy + rr * math.sin(an), 110 + 230 * p, (255, 110 + 8 * (k % 6), 70), 150)
            glow(c, fx, fy, 120 + 420 * p, (255, 226, 170), 200)
        if a.get("label") and p > .15: _tag(ImageDraw.Draw(c), 594, 480, a["label"], 120)
    return Shot(bg, draw, "embers", 0)

def orbitmap(a, rng):
    """The Sun and Earth's orbit from above (not to scale). storm: a cloud bursts out across the orbit line on the left; Earth is
    safe on the right, unless hit: then the cloud bursts out toward Earth. ghost: a dashed ring around Earth; label: words."""
    bg = sky(((0, (5, 5, 16)), (.5, (20, 18, 44)), (1, (5, 5, 16))), 331, .35); _stars(bg, 333, CH, 320)
    cx, cy, R = 594, 1010, 400; d = ImageDraw.Draw(bg)
    for k in range(60): d.arc([cx - R, cy - R, cx + R, cy + R], k * 6, k * 6 + 3.4, fill=(130, 150, 196), width=6)
    globe = _globe().resize((170, 170), Image.LANCZOS); sun = _disc_sun(210)
    home = math.radians(364); path = home if a.get("hit") else math.radians(214)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("storm"):
            q = min(1, p * 1.25); far = 90 + 440 * q
            for k in range(26):
                an = path + ((k % 9) - 4) * .085 + .03 * math.sin(t * 2 + k); rr = far * (1 - .1 * (k % 3) - .16 * abs((k % 9) - 4) / 4)
                glow(c, cx + rr * math.cos(an), cy + rr * math.sin(an), 60 + 80 * q, (255, 104 + 9 * (k % 5), 66), 170)
        glow(c, cx, cy, 300, (255, 160, 70), 200); put(c, sun, cx, cy)
        an = home + .05 * p
        ex, ey = cx + R * math.cos(an), cy + R * math.sin(an); d = ImageDraw.Draw(c)
        glow(c, ex, ey, 170, (120, 190, 255), 120); put(c, globe, ex, ey)
        _tag(d, ex, ey + 130, "EARTH", 58, fill=(200, 226, 255))
        if a.get("ghost"):
            for k in range(10): d.arc([ex - 104, ey - 104, ex + 104, ey + 104], k * 36 + t * 20, k * 36 + 20 + t * 20, fill=(255, 240, 214), width=9)
        if a.get("label") and p > .15: _tag(d, 594, 500, a["label"], 104)
    return Shot(bg, draw, "dust", 0)

def citynight(a, rng):
    """A city of today at night. glow: aurora overhead; out: the lights go off block by block; dark: already out;
    label: big words (an imagined scene unless the label gives a real date)."""
    bg = sky(((0, (10, 12, 32)), (.45, (36, 42, 74)), (.62, (84, 72, 92)), (1, (8, 10, 18))), 341, .15); _stars(bg, 343, 700, 90)
    land = layer(); d = ImageDraw.Draw(land); r = random.Random(345); wins = []
    for row, (base, lo, hi, col) in enumerate(((1330, 260, 560, (32, 38, 62)), (1480, 200, 470, (19, 23, 40)), (CH, 660, 880, (10, 12, 24)))):
        x = -30 - row * 25
        while x < CW:
            w, h = r.randint(110, 190), r.randint(lo, hi); top = base - h
            wins = [q for q in wins if not (x - 17 < q[1] < x + w and q[2] > top - 25)]   # hidden behind this block
            d.rectangle([x, top, x + w, CH], fill=col + (255,)); d.line([(x + 2, top), (x + 2, CH)], fill=tuple(v + 22 for v in col) + (255,), width=4)
            if r.random() < .3: d.line([(x + w / 2, top), (x + w / 2, top - 70)], fill=col + (255,), width=7)
            for wy in range(top + 26, min(CH, base if row < 2 else 1900) - 26, 46):
                for wx in range(x + 18, x + w - 26, 34):
                    if r.random() < .58: wins.append((row, wx, wy, x, (255, 206, 120) if r.random() < .75 else (190, 220, 255)))
            x += w + r.randint(0, 14)
    lit = {}
    for row, wx, wy, bx, col in wins:                         # one overlay per block group, so groups switch off in turn
        g = (bx // 240 + row) % 5; lay = lit.setdefault(g, layer()); ImageDraw.Draw(lay).rectangle([wx, wy, wx + 17, wy + 25], fill=col + (255,))
    def draw(c, t, p):
        if a.get("glow"): _aurora(c, t, (0, 180, CW, 1200), .95)
        c.paste(land, (0, 0), land); on = 0
        for g, lay in lit.items():
            alive = not a.get("dark") and (not a.get("out") or p < .18 + .13 * g or (p < .22 + .13 * g and int(t * 24) % 2))
            if alive: c.paste(lay, (0, 0), lay); on += 1
        if on: glow(c, 594, 1300, 760, (255, 176, 96), 14 * on)
        if a.get("label") and p > .15: _tag(ImageDraw.Draw(c), 594, 560, a["label"], 120)
    return Shot(bg, draw, "dust", .15)

def modernthing(a, rng):
    """One everyday thing of today, imagined in the storm. kind: tap (it runs dry), phone (a map that loses its position) or
    transformer (a big grid transformer, sparking, then dark). label: big words."""
    kind = a.get("kind", "tap"); r = random.Random(351)
    if kind == "tap":
        bg = sky(((0, (62, 78, 92)), (1, (30, 40, 52))), 353, .1); d = ImageDraw.Draw(bg)
        for y in range(0, 1360, 150):
            for x in range(-80 if (y // 150) % 2 else 0, CW, 220): d.rounded_rectangle([x + 5, y + 5, x + 215, y + 145], 10, fill=(78 + r.randint(-5, 5), 98 + r.randint(-5, 5), 112))
        d.rectangle([0, 1360, CW, CH], fill=(54, 46, 46)); d.rounded_rectangle([210, 1340, 980, 1420], 30, fill=(196, 204, 208)); d.polygon([(250, 1420), (940, 1420), (860, 1700), (330, 1700)], fill=(150, 160, 166))
        def art(p):
            m, hi, lo = (150, 162, 174, 255), (232, 240, 246), (84, 94, 108, 255)
            p.line([(420, 700), (420, 250)], lo, 96); p.line([(420, 700), (420, 250)], m, 78); p.line([(440, 250), (150, 210)], lo, 92); p.line([(440, 250), (150, 210)], m, 74)
            p.line([(150, 205), (150, 330)], lo, 84); p.line([(150, 205), (150, 326)], m, 66); p.oval((372, 190, 468, 300), m); p.oval((105, 165, 195, 255), m)
            p.line([(420, 190), (420, 110)], lo, 34); p.line([(330, 100), (510, 100)], m, 40); p.line([(330, 92), (510, 92)], hi, 8)
            p.line([(396, 680), (396, 300)], hi, 10); p.line([(400, 226), (160, 192)], hi, 10)
        thing = smooth((560, 720), art)
    elif kind == "phone":
        bg = sky(((0, (18, 22, 44)), (.6, (44, 48, 78)), (1, (14, 16, 30))), 355, .2); d = ImageDraw.Draw(bg)
        def art(p):
            p.rect((10, 10, 610, 1090), (18, 20, 28, 255), 80, (120, 130, 150), 8); p.rect((40, 60, 580, 1040), (60, 82, 92, 255), 46)
            for q in ([(40, 300), (580, 420)], [(40, 720), (580, 640)], [(190, 62), (250, 1038)], [(440, 62), (400, 1038)]): p.line(q, (198, 204, 196), 30)
            p.poly([(262, 460), (404, 486), (404, 640), (262, 664)], (88, 130, 96, 255)); p.poly([(462, 700), (578, 684), (578, 960), (450, 960)], (64, 116, 156, 255))
            p.rect((230, 28, 390, 48), (40, 44, 56, 255), 10)
        thing = smooth((620, 1100), art)
    else:
        bg = sky(((0, (12, 14, 34)), (.5, (44, 46, 78)), (.62, (88, 74, 88)), (1, (12, 14, 24))), 357, .2); d = ImageDraw.Draw(bg)
        for x, s in ((170, 1.0), (1030, .8)):
            top = 1330 - 640 * s
            for sx in (-1, 1): d.line([(x + sx * 90 * s, 1330), (x + sx * 14, top)], fill=(16, 18, 32), width=12)
            for k in range(6):
                y0, y1 = 1330 - k * 106 * s, 1330 - (k + 1) * 106 * s; w0, w1 = 90 * s * (1 - k / 6.6), 90 * s * (1 - (k + 1) / 6.6)
                d.line([(x - w0, y0), (x + w1, y1)], fill=(16, 18, 32), width=6); d.line([(x + w0, y0), (x - w1, y1)], fill=(16, 18, 32), width=6)
            for k in (0, 1): d.line([(x - 130 * s, top + 40 + 110 * k * s), (x + 130 * s, top + 40 + 110 * k * s)], fill=(16, 18, 32), width=11)
        for y0, y1 in ((730, 858), (840, 946)): d.line([(300, y0), (594, y0 + 130), (926, y1)], fill=(16, 18, 32), width=6, joint="curve")
        d.rectangle([0, 1330, CW, CH], fill=(24, 26, 38))
        def art(p):
            m, lo, hi = (96, 110, 122, 255), (54, 62, 76, 255), (176, 192, 200)
            p.rect((60, 230, 640, 600), m, 16, (40, 46, 58), 8)
            for k in range(9): p.rect((92 + k * 60, 270, 124 + k * 60, 560), lo, 6); p.line([(94 + k * 60, 272), (94 + k * 60, 556)], hi, 4)
            p.rect((40, 590, 660, 640), lo, 8); p.rect((90, 130, 330, 200), m, 34, (40, 46, 58), 6); p.line([(210, 200), (210, 240)], lo, 30)
            for x in (400, 490, 580):
                p.line([(x, 236), (x, 70)], (150, 84, 58, 255), 26)
                for k in range(5): p.line([(x - 30, 100 + k * 30), (x + 30, 100 + k * 30)], (196, 118, 80, 255), 13)
                p.oval((x - 13, 44, x + 13, 74), hi)
        thing = smooth((700, 650), art)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if kind == "tap":
            if p < .3: d.rounded_rectangle([446, 1000, 474, 1376], 10, fill=(170, 214, 234))           # still running
            else:
                q = ((t * 1.1) % 1) ** 2 if p < .8 else -1
                if 0 <= q: y = 1000 + 350 * q; d.ellipse([446, y - 20, 474, y + 16], fill=(186, 226, 244)); d.polygon([(449, y - 8), (460, y - 40), (471, y - 8)], fill=(186, 226, 244))
            put(c, thing, 590, 1020)
        elif kind == "phone":
            glow(c, 594, 1010, 760, (120, 170, 230), 90); put(c, thing, 594, 1030, 1.2 * math.sin(t * .8)); d = ImageDraw.Draw(c)
            jump = random.Random(int(t * 5)); x, y = 594 + jump.randint(-190, 190) * min(1, p * 2), 1040 + jump.randint(-240, 240) * min(1, p * 2)
            if p < .7 or int(t * 8) % 2: glow(c, x, y, 130, (90, 170, 255), 200); d.ellipse([x - 30, y - 30, x + 30, y + 30], fill=(70, 150, 255), outline=(255, 255, 255), width=8)
            if p > .45: d.rounded_rectangle([374, 1190, 814, 1310], 26, fill=(196, 56, 48)); d.text((594, 1250), "NO SIGNAL", font=font(76), fill=(255, 246, 236), anchor="mm")
        else:
            put(c, thing, 594, 1120); rr = random.Random(int(t * 14))
            if p < .75:
                glow(c, 684, 880, 330, (170, 210, 255), 120 + rr.randint(0, 110)); d = ImageDraw.Draw(c)
                for _ in range(6):
                    x, y = rr.choice((644, 734, 824)), 860; pts = [(x, y)]
                    for _ in range(3): x, y = x + rr.randint(-70, 70), y - rr.randint(10, 56); pts.append((x, y))
                    d.line(pts, fill=(238, 246, 255), width=6)
            else:
                for k in range(10): glow(c, 734 + 60 * math.sin(k * 2 + t), 880 - 44 * k, 70 + 12 * k, (96, 98, 112), 120 - 8 * k)
        if a.get("label") and p > .15: _tag(ImageDraw.Draw(c), 594, 545, a["label"], 120)
    return Shot(bg, draw, "dust", 0)

# --- snow stories ---
SNOWNIGHT = ((0, (6, 9, 22)), (.35, (24, 40, 70)), (.5, (58, 78, 108)), (1, (10, 16, 30)))
SNOWDAWN = ((0, (34, 40, 70)), (.3, (110, 96, 126)), (.45, (226, 164, 140)), (1, (60, 66, 96)))

def _snow(img, y0, dawn=False, seed=211):
    """A snowy ground from y0 down: bright at the horizon, darker near the viewer."""
    top, low = ((206, 206, 224), (112, 124, 160)) if dawn else ((128, 150, 186), (44, 58, 92))
    img.paste(sky(((0, top), (1, low)), seed, .12, size=(CW, CH - y0)), (0, y0))

def _flakes(c, t, n=70, seed=5):
    d, r = ImageDraw.Draw(c), random.Random(seed)
    for _ in range(n):
        a, b, s = r.random(), r.random(), r.random()
        x = (a * CW + 40 * math.sin(t * .8 + s * 9)) % CW; y = (b * CH + t * (60 + 90 * s)) % CH; q = 2 + 4 * s
        d.ellipse([x - q, y - q, x + q, y + q], fill=(222, 230, 244))

def _prints(d, x0, y0, x1, y1, s0, s1, upto=1.0, col=(26, 36, 66), away=False):
    """Boot prints in perspective from the far end (x0, y0, size s0) to the near end (x1, y1, size s1).
    They point at the viewer; away: they point into the distance and appear from the near end."""
    y, k = y0, 0
    while y < y1:
        u = (y - y0) / (y1 - y0); s = s0 + (s1 - s0) * u
        if (u >= 1 - upto) if away else (u <= upto):
            x = x0 + (x1 - x0) * u + (s * .62 if k % 2 else -s * .62)
            f = -1 if away else 1
            for dy, w, h in ((.16, .30, .36), (-.42, .23, .19)):       # sole, heel
                cy = y + f * dy * s
                d.ellipse([x - w * s, cy - h * s + s * .06, x + w * s, cy + h * s + s * .06], fill=(214, 224, 242))
                d.ellipse([x - w * s, cy - h * s, x + w * s, cy + h * s], fill=col)
        y += s * 1.25; k += 1

def _ada(c, x, y, h, t, lantern=True):
    s = person("woman", light=AMBER).resize((int(h * .484), int(h)), Image.LANCZOS)
    put(c, s, x, y + 3 * math.sin(t * 1.3))
    if lantern:
        lx, ly = x + h * .22, y + h * .2
        glow(c, lx, ly, h * .8 + 8 * math.sin(t * 9), AMBER, 130)
        ImageDraw.Draw(c).rounded_rectangle([lx - h * .035, ly - h * .05, lx + h * .035, ly + h * .05], 6,
                                            fill=(255, 214, 130), outline=INK, width=4)

def snowdoor(a, rng):
    """The front of a lone cabin in snow. trails: lines of prints leading out from the door (0-7); grow: they appear
    during the shot; bell: a bell hangs on the door; night; ada: she stands on the step; label: big words at top."""
    night = a.get("night")
    bg = sky(SNOWNIGHT if night else SNOWDAWN, 201, .2); d = ImageDraw.Draw(bg)
    _treeline(d, random.Random(203), 1060, (14, 22, 36) if night else (62, 64, 92), 260, 460, 90)
    _snow(bg, 1130, not night)
    d = ImageDraw.Draw(bg)
    d.rectangle([170, 640, 1018, 1170], fill=(40, 28, 28))
    for y in range(640, 1170, 53): d.line([170, y, 1018, y], fill=(20, 14, 16), width=7)
    d.rectangle([820, 420, 900, 620], fill=(34, 28, 34)); d.rectangle([808, 400, 912, 430], fill=(214, 222, 238))
    d.polygon([(100, 660), (330, 470), (858, 470), (1088, 660)], fill=(196, 206, 226) if night else (232, 228, 238))
    d.polygon([(100, 660), (1088, 660), (1070, 690), (118, 690)], fill=(120, 136, 170))
    for x in (236, 806):                                              # windows
        glow(bg, x + 73, 860, 210, AMBER, 110)
        d.rectangle([x, 780, x + 146, 940], fill=(250, 184, 92), outline=(22, 14, 14), width=12)
        d.line([x + 73, 780, x + 73, 940], fill=(22, 14, 14), width=9); d.line([x, 860, x + 146, 860], fill=(22, 14, 14), width=9)
    d.rectangle([474, 740, 714, 1170], fill=(20, 13, 14)); d.rectangle([492, 758, 696, 1170], fill=(104, 60, 40))
    for x in (560, 628): d.line([x, 758, x, 1170], fill=(64, 36, 26), width=6)
    for y in (830, 1080): d.rectangle([492, y, 696, y + 16], fill=(26, 24, 30))
    d.ellipse([660, 960, 686, 986], fill=(210, 170, 96))
    d.polygon([(440, 1160), (748, 1160), (790, 1215), (398, 1215)], fill=(178, 190, 214))
    n = a.get("trails", 1)
    order = [594, 300, 890, 60, 1130, -190, 1380][:n]
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        for i, x in enumerate(order):
            q = min(1, max(0, p * 1.8 - i * .1)) if a.get("grow") else 1
            _prints(d, 594 + (x - 594) * .16, 1236, x, 2080, 26, 118, q)
        if a.get("bell"):
            sw = 5 * math.sin(t * .9); glow(c, 594, 900, 130, AMBER, 90)
            d.line([594, 850, 594 + sw, 885], fill=(20, 14, 14), width=7)
            d.polygon([(576 + sw, 885), (612 + sw, 885), (636 + sw, 950), (552 + sw, 950)], fill=(232, 186, 88))
            d.ellipse([582 + sw, 942, 606 + sw, 966], fill=(150, 104, 44))
        if a.get("ada"): _ada(c, 594, 1010, 380, t, bool(night))
        _flakes(c, t)
        if a.get("label"): _tag(d, 594, 545, a["label"], 110)
    return Shot(bg, draw, "none", .15)

def snowfield(a, rng):
    """Looking out over the snow to the woods. reach: gate, field or trees, how far the prints have got; label.
    behind: the view back from where she stands instead, one line of prints coming down from the woods to her;
    ada: she stands at the near end with her lantern; walk: she follows the prints toward the trees."""
    night = a.get("night")
    bg = sky(SNOWNIGHT if night else SNOWDAWN, 221, .2)
    if night: moon(bg, 880, 420, 60)
    d = ImageDraw.Draw(bg)
    _treeline(d, random.Random(223), 860, (24, 36, 56) if night else (92, 90, 120), 170, 300, 60)
    _treeline(d, random.Random(225), 900, (10, 17, 30) if night else (50, 54, 82), 240, 430, 100)
    _snow(bg, 890, not night, 227); d = ImageDraw.Draw(bg)
    if not a.get("behind"):
        for x in list(range(-20, 500, 86)) + list(range(720, CW + 60, 86)):
            d.rectangle([x, 1130, x + 18, 1262], fill=(44, 32, 34)); d.rectangle([x - 3, 1120, x + 21, 1134], fill=(228, 232, 244))
        for x0, x1 in ((-20, 500), (700, CW)):
            for y in (1160, 1210): d.rectangle([x0, y, x1, y + 13], fill=(56, 40, 40))
        for x in (478, 692): d.rectangle([x, 1070, x + 30, 1275], fill=(34, 24, 28)); d.rectangle([x - 6, 1056, x + 36, 1074], fill=(228, 232, 244))
    far, fx, fs = {"gate": (1175, 594, 44), "field": (1020, 600, 26), "trees": (905, 606, 13)}[a.get("reach", "trees")]
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("behind"):
            _prints(d, 640, 905, 594, 2080, 12, 120)
            if a.get("ada"): _ada(c, 594, 1290, 560, t)
        else:
            _prints(d, fx, far, 594, 2080, fs, 120, 1 if a.get("walk") or a.get("still") else min(1, .25 + p * 1.1), away=True)
            if a.get("walk"):
                q = .15 + .55 * p; y = 1330 - 400 * q; _ada(c, 598, y, 420 - 300 * q, t)
        _flakes(c, t, seed=9)
        if a.get("label"): _tag(d, 594, 545, a["label"], 110)
    return Shot(bg, draw, "none", .12)

def _sole(p, x, y, k, col, heel=None):
    """A boot sole seen from above, toe up. (x, y) is its middle, k its half length."""
    p.poly([(x - .34 * k, y - .5 * k), (x + .34 * k, y - .5 * k), (x + .25 * k, y + .25 * k), (x - .25 * k, y + .25 * k)], col)
    p.oval((x - .38 * k, y - k, x + .38 * k, y - .1 * k), col)
    p.oval((x - .29 * k, y + .3 * k, x + .29 * k, y + k), heel or col)

def bootprint(a, rng):
    """Straight down at the snow. Default: one deep print. fit: her boot comes down and fills it exactly;
    feet: a line of prints that ends in the pair of boots she is standing in; label."""
    night = a.get("night"); bg = Image.new("RGB", (CW, CH)); _snow(bg, 0, not night, 231)
    deep = (24, 34, 62) if night else (58, 68, 108)
    lip = (150, 172, 208) if night else (240, 240, 250)
    def pr(p, x, y, k):
        _sole(p, x + k * .03, y + k * .05, k * 1.05, lip + (255,)); _sole(p, x, y, k, deep + (255,))
        for i in range(5): p.line([(x - .27 * k, y - (.8 - i * .15) * k), (x + .27 * k, y - (.8 - i * .15) * k)], tuple(v + 20 for v in deep) + (255,), .035 * k)
    def boot(p, x, y, k):
        _sole(p, x, y, k, (74, 44, 32, 255)); _sole(p, x, y, k * .9, (112, 68, 46, 255))
        for i in range(4): p.line([(x - .15 * k, y - (.42 - i * .13) * k), (x + .15 * k, y - (.36 - i * .13) * k)], (222, 200, 160, 255), .035 * k)
        p.oval((x - .26 * k, y + .12 * k, x + .26 * k, y + .8 * k), (30, 20, 22, 255))
    if a.get("feet"):
        art = smooth((CW, CH), lambda p: [pr(p, 594 + (105 if i % 2 else -105), 1860 - i * 235, 125) for i in range(4)], 1)
        bg.paste(art, (0, 0), art)
        pair = smooth((560, 440), lambda p: (boot(p, 165, 220, 165), boot(p, 395, 220, 165)))
        def draw(c, t, p):
            glow(c, 594, 800, 640 + 10 * math.sin(t * 9), AMBER, 90); put(c, pair, 594, 800)
            _flakes(c, t, 40)
            if a.get("label"): _tag(ImageDraw.Draw(c), 594, 470, a["label"], 110)
        return Shot(bg, draw, "none", 0)
    art = smooth((CW, CH), lambda p: pr(p, 594, 920, 330), 1); bg.paste(art, (0, 0), art)
    b = smooth((400, 760), lambda p: boot(p, 200, 380, 330))
    def draw(c, t, p):
        if a.get("fit"):
            q = min(1, p * 2.2); q = q * q * (3 - 2 * q); z = 1.35 - .35 * q
            put(c, b.resize((int(400 * z), int(760 * z)), Image.BILINEAR), 594 + 240 * (1 - q), 920 + 330 * (1 - q))
        _flakes(c, t, 40)
        if a.get("label") and p > .4: _tag(ImageDraw.Draw(c), 594, 470, a["label"], 110)
    return Shot(bg, draw, "none", 0)

def bolted(a, rng):
    """Inside the cabin, facing the front door and its big iron bolt. bell: a bell hangs from the door;
    ada: she sits by the fire, watching it; dawn: pale light under the door; label."""
    bg = _room(241, (62, 40, 30)); d = ImageDraw.Draw(bg)
    d.rectangle([300, 480, 888, 1440], fill=(22, 14, 13)); d.rectangle([330, 510, 858, 1440], fill=(100, 60, 40))
    for x in (436, 541, 647, 752): d.line([x, 510, x, 1440], fill=(58, 34, 25), width=8)
    for y in (610, 1270): d.rectangle([330, y, 858, y + 46], fill=(74, 44, 31))
    d.rectangle([600, 900, 780, 1000], fill=(30, 32, 40)); d.rectangle([850, 890, 950, 1010], fill=(30, 32, 40))
    d.rectangle([560, 926, 935, 974], fill=(150, 158, 172)); d.rectangle([560, 926, 935, 938], fill=(206, 212, 222))
    d.rectangle([640, 965, 672, 1040], fill=(150, 158, 172))
    if a.get("dawn"): d.rectangle([330, 1424, 858, 1440], fill=(236, 220, 214))
    def draw(c, t, p):
        d = ImageDraw.Draw(c); fl = math.sin(t * 11) * 6 + math.sin(t * 6.1) * 8
        glow(c, 700, 940, 620 + fl * 3, AMBER, 95)
        if a.get("bell"):
            d.line([460, 640, 460, 700], fill=(20, 14, 14), width=9)
            d.polygon([(432, 700), (488, 700), (530, 810), (390, 810)], fill=(232, 186, 88)); d.ellipse([442, 798, 478, 834], fill=(150, 104, 44))
            d.line([(438, 706), (402, 804)], fill=(255, 226, 150), width=7)
        if a.get("ada"):
            put(c, _seated(), 230, 1290); glow(c, 40, 1500, 560 + fl * 4, (255, 140, 60), 150)
        if a.get("label") and p > .12: _tag(d, 594, 400, a["label"], 100)
    return Shot(bg, draw, "dust", 0)

@lru_cache(None)
def _seated(light=AMBER, color=(16, 14, 22)):
    """A woman sitting in a high chair, side on, facing right."""
    def f(p):
        k = color + (255,); w = (52, 32, 26, 255)
        p.rect((60, 150, 100, 640), w, 10); p.rect((60, 400, 330, 440), w, 8); p.rect((300, 420, 330, 640), w, 6)
        p.oval((130, 60, 235, 175), k); p.oval((105, 60, 165, 125), k)
        p.poly([(130, 180), (215, 175), (240, 410), (110, 410)], k)
        p.poly([(120, 350), (330, 360), (385, 610), (270, 610), (240, 430), (120, 420)], k)
        p.line([(180, 230), (235, 330), (310, 352)], k, 34)
    return rim(smooth((420, 660), f), light, 6, 3, .8)

def firewindow(a, rng):
    """Outside a cabin window at night, looking in: a woman sits by the fire. watcher: Ada stands at the glass with
    her back to us; knock: rings on the glass; empty: nobody in the chair; label."""
    bg = Image.new("RGB", (CW, CH), INK); d = ImageDraw.Draw(bg)
    for y in range(0, 1560, 104):
        d.rectangle([0, y, CW, y + 104], fill=(36 + y % 5, 28, 34)); d.line([0, y, CW, y], fill=(14, 11, 16), width=12)
    x0, y0, x1, y1 = 194, 500, 994, 1230
    d.rectangle([x0, y0, x1, y1], fill=(122, 66, 38))
    for x in range(x0, x1, 100): d.line([x, y0, x, y1], fill=(88, 46, 28), width=6)
    d.rectangle([720, 720, 994, 1230], fill=(74, 62, 62)); d.rectangle([770, 860, 994, 1230], fill=(24, 12, 12))
    d.rectangle([700, 700, 994, 736], fill=(54, 34, 26)); d.rectangle([x0, 1190, x1, y1], fill=(60, 34, 24))
    _snow(bg, 1560, False, 251)
    who = _seated((255, 176, 90), (30, 20, 26))
    front = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); fd = ImageDraw.Draw(front)
    fd.rectangle([x0 - 34, y0 - 34, x1 + 34, y1 + 34], outline=(24, 17, 18, 255), width=36)
    fd.rectangle([584, y0, 604, y1], fill=(24, 17, 18, 255)); fd.rectangle([x0, 676, x1, 694], fill=(24, 17, 18, 255))
    fd.rounded_rectangle([x0 - 70, y1 + 8, x1 + 70, y1 + 62], 26, fill=(206, 216, 236, 255))
    def draw(c, t, p):
        d = ImageDraw.Draw(c); fl = math.sin(t * 13) * 12
        for k, (w, h, col) in enumerate(((88, 230, (226, 96, 40)), (58, 160, (255, 168, 66)), (30, 90, (255, 232, 160)))):
            d.polygon([(890 - w, 1200), (890 - w * .5, 1200 - h * .6), (890 + fl * (1 + k * .3), 1200 - h - fl), (890 + w * .6, 1200 - h * .55), (890 + w, 1200)], fill=col)
        glow(c, 890, 1120, 560 + fl * 2, (255, 170, 80), 150)
        if not a.get("empty"): put(c, who.resize((336, 528), Image.LANCZOS), 470, 960)
        c.paste(front, (0, 0), front)
        glow(c, 594, 900, 760, AMBER, 46)
        if a.get("knock"): _rings(c, 690, 1080, p, color=(255, 236, 200), reach=300)
        if a.get("watcher"): put(c, person("woman", light=AMBER).resize((436, 900), Image.LANCZOS), 800, 1530 + 3 * math.sin(t * 1.2))
        _flakes(c, t, 60, 13)
        if a.get("label") and p > .12: _tag(d, 594, 400, a["label"], 110)
    return Shot(bg, draw, "none", .1)

def snowwood(a, rng):
    """Bare trunks and snow at night. ada: she walks in, lantern lit, along the prints; light: a small warm light far
    between the trees; cabin: the light is a cabin window; prints: False for untouched snow; label."""
    bg = sky(SNOWNIGHT, 261, .25); d = ImageDraw.Draw(bg); r = random.Random(263)
    _treeline(d, r, 960, (30, 44, 68), 300, 520, 80); _snow(bg, 950, False, 265); d = ImageDraw.Draw(bg)
    def trunk(d, x, w, base, col):
        d.polygon([(x - w, base), (x - w * .7, 0), (x + w * .7, 0), (x + w, base)], fill=col)
        d.line([x - w * .8, base - 6, x - w * .55, 0], fill=tuple(min(255, v + 34) for v in col), width=max(3, int(w * .18)))
        for k in range(4):
            y = 260 + k * 170 + (x * 7) % 90; s = 1 if k % 2 else -1
            d.line([x, y, x + s * w * 5, y - w * 3], fill=col, width=int(w * .35))
        d.ellipse([x - w * 1.7, base - w * .4, x + w * 1.7, base + w * .5], fill=(118, 138, 176))
    for x, w, b, col in ((330, 16, 1010, (26, 36, 56)), (820, 18, 1020, (26, 36, 56)), (1010, 14, 1000, (26, 36, 56)), (140, 15, 1000, (26, 36, 56)),
                         (210, 34, 1200, (15, 21, 36)), (960, 38, 1220, (15, 21, 36))): trunk(d, x, w, b, col)
    near = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); nd = ImageDraw.Draw(near)
    for x, w in ((40, 74), (1160, 82)): nd.polygon([(x - w, CH), (x - w * .8, 0), (x + w * .8, 0), (x + w, CH)], fill=(6, 9, 18, 255))
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("prints", True): _prints(d, 604, 975, 594, 2080, 14, 118, away=True)
        if a.get("light") or a.get("cabin"):
            if a.get("cabin"):
                d.rectangle([470, 800, 738, 965], fill=(18, 15, 22)); d.polygon([(440, 806), (520, 710), (688, 710), (768, 806)], fill=(170, 186, 214))
                glow(c, 660, 880, 260, AMBER, 170); d.rectangle([632, 850, 690, 912], fill=(255, 200, 110)); d.rectangle([520, 850, 580, 965], fill=(84, 48, 34))
                d.line([661, 850, 661, 912], fill=INK, width=6)
            else:
                glow(c, 604, 890, 190 + 14 * math.sin(t * 3), AMBER, 220); d.ellipse([594, 880, 614, 900], fill=(255, 230, 170))
        if a.get("ada"):
            q = p * .6; _ada(c, 600 + 6 * math.sin(t * 4), 1240 - 170 * q, 460 - 170 * q, t)
        c.paste(near, (0, 0), near); _flakes(c, t, 60, 17)
        if a.get("label"): _tag(d, 594, 545, a["label"], 110)
    return Shot(bg, draw, "none", .3)

# --- New England's Dark Day, 1780 ---
PINKDAWN = ((0, (70, 74, 112)), (.35, (196, 130, 138)), (.52, (246, 176, 140)), (1, (40, 34, 42)))
PALLED = ((0, (18, 13, 14)), (.35, (52, 35, 22)), (.54, (104, 68, 34)), (1, (14, 11, 12)))
REDNIGHT = ((0, (12, 8, 14)), (.4, (44, 20, 26)), (.55, (92, 40, 36)), (1, (12, 9, 13)))

def _village(img, dark):
    """A New England green: meetinghouse with a steeple, saltbox houses, a rail fence. dark: windows are drawn lit."""
    wall, side, roof, land, near = ((52, 40, 34), (38, 29, 27), (22, 16, 18), (26, 20, 18), (12, 10, 12)) if dark else \
                                   ((196, 176, 164), (150, 128, 126), (84, 62, 66), (92, 84, 74), (44, 40, 42))
    pane = (255, 196, 96) if dark else (92, 88, 104)
    d = ImageDraw.Draw(img)
    d.polygon([(0, 1080), (320, 1030), (700, 1070), (CW, 1020), (CW, 1300), (0, 1300)], fill=side if dark else (124, 116, 104))
    _treeline(d, random.Random(403), 1130, near if dark else (74, 78, 76), 120, 240, 66)
    d.polygon([(0, 1190), (CW, 1170), (CW, CH), (0, CH)], fill=land)
    d.polygon([(560, 1250), (630, 1250), (860, CH), (330, CH)], fill=tuple(v + 14 for v in land))       # path to the door
    for x, w in ((60, 270), (880, 270)):                                                                # saltbox houses
        d.rectangle([x, 1050, x + w, 1230], fill=wall); d.polygon([(x - 20, 1056), (x + w * .4, 930), (x + w + 20, 1056)], fill=roof)
        d.rectangle([x + w * .34, 890, x + w * .48, 980], fill=roof); d.rectangle([x + w * .42, 1130, x + w * .6, 1230], fill=roof)
        for wx in (x + 34, x + w - 78):
            if dark: glow(img, wx + 22, 1128, 110, AMBER, 110)
            d.rectangle([wx, 1100, wx + 44, 1156], fill=pane); d.line([wx + 22, 1100, wx + 22, 1156], fill=roof, width=5)
    d.rectangle([420, 940, 770, 1255], fill=wall); d.polygon([(396, 946), (595, 800), (794, 946)], fill=roof)
    d.rectangle([540, 660, 650, 860], fill=wall); d.polygon([(528, 664), (595, 440), (662, 664)], fill=roof)
    d.rectangle([572, 700, 618, 780], fill=roof)
    for wx in (452, 684):
        if dark: glow(img, wx + 27, 1070, 150, AMBER, 130)
        d.rounded_rectangle([wx, 1010, wx + 54, 1130], 26, fill=pane); d.line([wx + 27, 1010, wx + 27, 1130], fill=roof, width=5)
    if dark: glow(img, 595, 1190, 170, AMBER, 150)
    d.rectangle([548, 1100, 642, 1255], fill=(255, 206, 120) if dark else roof)
    for x in range(-20, CW, 150):
        if not 420 < x < 740: d.rectangle([x, 1290, x + 20, 1400], fill=near)
    for y in (1312, 1354):
        d.line([(0, y), (440, y)], fill=near, width=11); d.line([(760, y), (CW, y)], fill=near, width=11)

def common(a, rng):
    """The village green on 19 May 1780. pink: dawn with a pink sun; dim: morning light dies to black as the shot runs;
    default: dark as night with lit windows. candles: townspeople hold candles; crowd: they walk to the meetinghouse;
    redmoon: a red moon overhead; label: big words at top."""
    dark = sky(REDNIGHT if a.get("redmoon") else PALLED, 405, .5); _village(dark, True)
    day = None
    if a.get("pink") or a.get("dim"):
        day = sky(PINKDAWN, 407, .22)
        glow(day, 890, 640, 420, (255, 150, 150), 190); ImageDraw.Draw(day).ellipse([800, 550, 980, 730], fill=(255, 176, 172))
        _village(day, False)
    folk = [person(k, light=AMBER).resize((200, 413), Image.LANCZOS) for k in ("man", "woman")]
    def draw(c, t, p):
        if a.get("dim"): c.paste(Image.blend(day, dark, min(1, max(0, (p - .08) * 1.25))), (0, 0))
        if a.get("redmoon"):
            glow(c, 880, 640, 420, (255, 70, 40), 150); d = ImageDraw.Draw(c); d.ellipse([786, 546, 974, 734], fill=(206, 62, 38))
            for x, y, s in ((850, 610, 28), (910, 660, 20), (866, 690, 14)): d.ellipse([x - s, y - s, x + s, y + s], fill=(176, 48, 32))
        if a.get("candles"):
            for i, (x, y) in enumerate(((190, 1330), (430, 1390), (760, 1400), (1000, 1330))):
                put(c, folk[i % 2], x, y + 3 * math.sin(t * 1.3 + i)); hx, hy = x + 80, y + 20 + 3 * math.sin(t * 1.3 + i)
                glow(c, hx, hy - 40, 190 + 12 * math.sin(t * 11 + i), AMBER, 190); d = ImageDraw.Draw(c)
                d.rectangle([hx - 8, hy - 20, hx + 8, hy + 30], fill=(226, 212, 176))
                d.polygon([(hx - 9, hy - 22), (hx + 2 * math.sin(t * 15 + i), hy - 58), (hx + 9, hy - 22)], fill=(255, 232, 170))
        if a.get("crowd"):
            for i in range(9):
                q = (i / 9 + p * .3) % 1; k = 1 - .62 * q                       # smaller as they near the door
                x = 595 + (1 - q) * (-330 + 82 * i); y = 1420 - 220 * q
                f = folk[i % 2]; put(c, f.resize((int(200 * k), int(413 * k)), Image.BILINEAR), x, y + 5 * k * abs(math.sin(t * 5 + i)))
        if a.get("label") and p > .12: _tag(ImageDraw.Draw(c), 594, 560, a["label"], 110)
    return Shot(day if a.get("pink") else dark, draw, "dust", .15 if day and a.get("pink") else .35)

def nightsigns(a, rng):
    """Living things fooled by the dark. show: flowers (petals fold), bird (sings on a branch), rooster (crows on a
    fence, with a frog by the pond). label: big words at top."""
    show = a.get("show", "flowers")
    bg = sky(PALLED, 411, .5); d = ImageDraw.Draw(bg)
    _treeline(d, random.Random(413), 1150, (26, 19, 18), 180, 340, 80); d.rectangle([0, 1170, CW, CH], fill=(18, 15, 15))
    glow(bg, 594, 960, 700, (210, 140, 70), 90)
    k = (10, 9, 13, 255)
    if show == "bird":
        d.line([(0, 1150), (420, 1090), (800, 1110), (CW, 1010)], fill=k[:3], width=44, joint="curve")
        for x, y, s in ((180, 1120, -1), (330, 1090, 1), (930, 1060, -1), (1060, 1040, 1)):
            d.line([(x, y), (x + 50, y + s * 90)], fill=k[:3], width=14); d.ellipse([x + 10, y + s * 90 - 44, x + 100, y + s * 90 + 44], fill=(24, 22, 20))
    def bird(p):
        p.poly([(40, 330), (150, 190), (300, 170), (330, 270), (230, 350), (130, 350)], k); p.oval((230, 70, 380, 220), k)
        p.poly([(366, 110), (450, 84), (374, 146)], k); p.poly([(374, 150), (444, 168), (360, 182)], k)
        p.line([(210, 340), (206, 420)], k, 10); p.line([(250, 335), (250, 420)], k, 10); p.oval((306, 116, 328, 138), (255, 214, 130, 255))
    def rooster(p):
        p.poly([(150, 210), (90, 90), (20, 70), (8, 170), (50, 270), (130, 340)], k)                      # tail
        p.poly([(110, 250), (260, 270), (330, 130), (396, 130), (410, 300), (350, 420), (230, 450), (140, 380)], k)
        p.oval((318, 60, 412, 160), k); p.poly([(404, 78), (470, 34), (412, 112)], k); p.poly([(408, 116), (464, 124), (400, 142)], k)
        p.poly([(326, 74), (330, 18), (356, 50), (374, 8), (390, 50), (416, 30), (404, 84)], (176, 48, 36, 255))
        p.oval((386, 146, 418, 200), (176, 48, 36, 255)); p.oval((366, 86, 382, 102), (255, 214, 130, 255))
        for x in (240, 290): p.line([(x, 430), (x, 540)], (120, 78, 40, 255), 12)
    def frog(p):
        g = (44, 56, 34, 255)
        p.oval((30, 70, 270, 210), g); p.oval((180, 30, 320, 150), g); p.oval((226, 6, 280, 60), g); p.oval((240, 18, 268, 46), (255, 214, 130, 255))
        p.poly([(40, 150), (0, 216), (150, 216)], g); p.line([(230, 180), (250, 216), (300, 216)], g, 18); p.oval((214, 120, 316, 200), (150, 146, 92, 255))
    if show == "bird": sp = rim(smooth((470, 430), bird), (255, 190, 110))
    if show == "rooster":
        for y in (1190, 1290): d.rectangle([0, y, 800, y + 34], fill=(40, 28, 24))
        for x in (90, 380, 680): d.rectangle([x, 1130, x + 50, 1500], fill=(34, 24, 22))
        d.ellipse([720, 1330, 1300, 1520], fill=(56, 44, 34)); d.ellipse([770, 1350, 1260, 1490], fill=(84, 62, 40))
        sp, fr = rim(smooth((480, 550), rooster), (255, 190, 110)), rim(smooth((330, 220), frog), (255, 190, 110))
    def draw(c, t, p):
        if show == "flowers":
            q = min(1, p * 1.25); q = q * q * (3 - 2 * q); lay = layer(); d = ImageDraw.Draw(lay)
            for i, (x, y, s) in enumerate(((594, 930, 1.35), (270, 1060, .95), (930, 1080, 1.0))):
                sway = 8 * math.sin(t * 1.2 + i)
                d.line([(x, y + 40), (x + 14, y + 260), (x, 1700)], fill=(52, 66, 42, 255), width=int(20 * s))
                d.polygon([(x + 6, y + 380), (x + 150 * s, y + 250), (x + 30, y + 460)], fill=(58, 74, 46, 255))
                for j in (-3, 3, -2, 2, -1, 1, 0):                                 # outer petals first; they swing shut
                    an = math.radians(j * (30 * (1 - q) + 5 * q)); L, w = 230 * s, (62 - 10 * q) * s
                    ux, uy = math.sin(an), -math.cos(an); bx, by = x + sway * .3, y + 40
                    pts = [(bx + ux * L * f + uy * w * g, by + uy * L * f - ux * w * g) for f, g in
                           ((0, .2), (.3, .85), (.6, 1), (.85, .6), (1, 0), (.85, -.6), (.6, -1), (.3, -.85), (0, -.2))]
                    v = 1 - .1 * abs(j) - .22 * q
                    d.polygon(pts, fill=(int(226 * v), int(120 * v), int(112 * v), 255), outline=(96, 40, 46, 255))
                if q < .8: r = 34 * s * (1 - q); d.ellipse([x - r, y + 10 - r, x + r, y + 10 + r], fill=(250, 200, 110, 255))
                d.ellipse([x - 34 * s, y + 14, x + 34 * s, y + 74], fill=(58, 74, 46, 255))
            c.paste(lay, (0, 0), lay)
        elif show == "bird":
            _rings(c, 800, 850, p, reach=330); put(c, sp, 594, 905 + 4 * math.sin(t * 9))
        else:
            put(c, sp, 400, 925 + 5 * math.sin(t * 7), 3 * math.sin(t * 3)); _rings(c, 640, 740, p, reach=300)
            put(c, fr, 960, 1310 + 5 * math.sin(t * 8))
        if a.get("label") and p > .1: _tag(ImageDraw.Draw(c), 594, 540, a["label"], 120)
    return Shot(bg, draw, "dust", .25)

def council(a, rng):
    """Connecticut's council chamber, black windows. stand: one man rises and stays; candles: candles light along the table."""
    bg = _room(421, (58, 42, 34)); d = ImageDraw.Draw(bg)
    for x in (150, 790):
        d.rectangle([x - 22, 520, x + 270, 960], fill=(84, 60, 44)); d.rectangle([x, 542, x + 248, 938], fill=(8, 7, 10))
        d.line([x + 124, 542, x + 124, 938], fill=(84, 60, 44), width=14)
        for y in (674, 806): d.line([x, y, x + 248, y], fill=(84, 60, 44), width=12)
    def man(p):
        k = (13, 12, 18, 255)
        p.poly([(60, 220), (240, 220), (276, 620), (24, 620)], k); p.oval((95, 84, 205, 214), k); p.line([(66, 250), (28, 400), (60, 520)], k, 38)
        p.line([(234, 250), (272, 400), (240, 520)], k, 38); h = (150, 142, 134, 255); p.oval((90, 62, 210, 170), h); p.rect((80, 118, 116, 196), h, 16); p.rect((184, 118, 220, 196), h, 16); p.oval((106, 92, 194, 210), k)
        p.poly([(126, 214), (174, 214), (162, 300), (138, 300)], (190, 176, 150, 255))
    him = rim(smooth((300, 620), man), (255, 190, 104), 6, 3, .9)
    seats = ((130, 1090), (330, 1060), (860, 1060), (1060, 1090))
    table = smooth((CW, 420), lambda p: (p.poly([(60, 40), (1128, 40), (1230, 190), (-40, 190)], (104, 68, 44, 255)), p.rect((-40, 188, 1230, 240), (62, 40, 28, 255)),
                                         p.rect((60, 240, 120, 420), (46, 30, 22, 255)), p.rect((1070, 240, 1130, 420), (46, 30, 22, 255))))
    paper = [(240, 1310), (430, 1340), (760, 1330), (900, 1300)]
    def draw(c, t, p):
        n = 5 if not a.get("candles") else 1 + int(min(1, p * 1.6) * 4)
        glow(c, 594, 1050, 700, AMBER, 46 + (14 * n if a.get("candles") else 0))
        for i, (x, y) in enumerate(seats): put(c, him, x, y + (3 if a.get("stand") else 7) * math.sin(t * 1.5 + i * 2), 0 if a.get("stand") else 2.5 * math.sin(t * 1.2 + i))
        if a.get("stand"): put(c, him.resize((390, 806), Image.LANCZOS), 594, 1010 - 60 * min(1, p * 3))
        else: put(c, him, 594, 1070 + 4 * math.sin(t * 1.4))
        c.paste(table, (0, 1230), table); d = ImageDraw.Draw(c)
        for x, y in paper: d.polygon([(x, y), (x + 80, y - 8), (x + 96, y + 34), (x + 8, y + 42)], fill=(216, 200, 164))
        for x in ([594, 380, 810, 190, 1000][:n] if a.get("candles") else [190]): candle(c, x, 1190, t + x)
    return Shot(bg, draw, "dust", .1)

def sootwater(a, rng):
    """Rain falling into a barrel of water, black flecks of soot spreading on it. river: a river running past instead. label."""
    bg = sky(PALLED, 431, .45); d = ImageDraw.Draw(bg); r = random.Random(433)
    if a.get("river"):
        _treeline(d, random.Random(435), 1000, (24, 18, 18), 180, 330, 70); d.rectangle([0, 1010, CW, CH], fill=(30, 25, 22))
        d.polygon([(480, 1010), (680, 1010), (1130, 1700), (1188, CH), (0, CH), (60, 1700)], fill=(104, 96, 88))
    else:
        d.rectangle([0, 1250, CW, CH], fill=(26, 20, 18)); b = barrel(860, 900).resize((860, 900)); bg.paste(b, (164, 960), b)
        d.ellipse([170, 850, 1018, 1130], fill=(48, 34, 28)); d.ellipse([206, 876, 982, 1104], fill=(112, 104, 94))
    flecks = [(r.random(), r.random(), r.uniform(.5, 1.3), r.random()) for _ in range(120)]
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("river"):
            for u, v, s, w in flecks:
                q = (v + t * .09) % 1; y = 1010 + 690 * q ** 1.4; half = 100 + 435 * (y - 1010) / 690
                x = 594 + (u - .5) * 1.7 * half + 8 * math.sin(t * 2 + w * 9); k = (4 + 15 * q) * s
                if w < .3: d.line([(x - k * 4, y), (x + k * 4, y)], fill=(150, 140, 126), width=4)
                else: d.ellipse([x - k * 1.5, y - k * .5, x + k * 1.5, y + k * .5], fill=(14, 12, 13))
        else:
            for i in range(6):
                q = (t * .7 + i / 6) % 1; x, y = 594 + 260 * math.sin(i * 2.4), 990 + 62 * math.cos(i * 1.7)
                d.ellipse([x - 110 * q, y - 30 * q, x + 110 * q, y + 30 * q], outline=(164, 154, 138), width=4)
            for i, (u, v, s, w) in enumerate(flecks[:int(30 + 90 * p)]):
                an, rr = u * 6.283 + .12 * t, math.sqrt(v) * .93; k = 9 * s
                x, y = 594 + 380 * rr * math.cos(an), 990 + 106 * rr * math.sin(an); d.ellipse([x - k * 1.4, y - k * .6, x + k * 1.4, y + k * .6], fill=(14, 12, 13))
            for u, v, s, w in flecks[:46]:                                        # dirty drops on their way down
                x = 210 + u * 770; y = (v * 960 + t * (900 + 300 * w)) % 960
                d.line([(x, y), (x - 4, y + 40)], fill=(20, 17, 18) if w < .5 else (168, 158, 142), width=5)
        if a.get("label") and p > .12: _tag(d, 594, 620, a["label"], 150)
    return Shot(bg, draw, "none", .1)

def blazingstar(a, rng):
    """A guess from 1780: a blazing star slides in front of the Sun and blots it out (drawn as an idea, not a fact). label."""
    bg = sky(((0, (8, 6, 16)), (.5, (46, 28, 30)), (1, (8, 6, 12))), 441, .35); _stars(bg, 443, CH, 220); sun = _disc_sun(620)
    def draw(c, t, p):
        glow(c, 594, 960, 640, (255, 170, 80), int(200 * (1 - .6 * p))); put(c, sun, 594, 960)
        q = min(1, p * 1.25); x, y = 1090 - 496 * q, 640 + 320 * q; d = ImageDraw.Draw(c)
        for k in range(16):                                                        # the tail trails back the way it came
            f = k / 16; glow(c, x + 520 * f, y - 335 * f, 150 * (1 - f) + 40, (150, 196, 255), 120 * (1 - f) + 10)
        glow(c, x, y, 520, (120, 176, 255), 255); d = ImageDraw.Draw(c); d.ellipse([x - 262, y - 262, x + 262, y + 262], fill=(16, 14, 26), outline=(170, 206, 255), width=10)
        if a.get("label") and p > .12: _tag(d, 594, 520, a["label"], 110)
    return Shot(bg, draw, "dust", 0)

def treerings(a, rng):
    """A cut slice of trunk with growth rings. count: a marker sweeps in ring by ring; scar: a black fire scar sits on one
    ring, glowing; label: big words at top; year: words beside the scar."""
    bg = _room(451, (44, 34, 32)); d = ImageDraw.Draw(bg); glow(bg, 594, 980, 760, AMBER, 70)
    cx, cy = 594, 980
    def blob(rr, wob=1.0): return [(cx + rr * (1 + wob * (.035 * math.sin(3 * u + .6) + .022 * math.sin(7 * u))) * math.cos(u),
                                    cy + rr * (1 + wob * (.035 * math.sin(3 * u + .6) + .022 * math.sin(7 * u))) * math.sin(u)) for u in [i * math.pi / 90 for i in range(180)]]
    d.polygon(blob(462), fill=(50, 34, 26)); d.polygon(blob(432), fill=(196, 146, 92)); r = random.Random(453); rr = 420
    while rr > 14:
        d.polygon(blob(rr), fill=(198 + r.randint(-10, 8), 148 + r.randint(-10, 8), 94 + r.randint(-8, 6)), outline=None)
        d.line(blob(rr) + blob(rr)[:1], fill=(126, 82, 48), width=r.choice((3, 4, 6))); rr -= r.randint(12, 21)
    for u, L in ((.9, 330), (3.9, 240)): d.line([(cx, cy), (cx + L * math.cos(u), cy + L * math.sin(u))], fill=(92, 58, 36), width=6)
    mark = blob(268)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("count"):
            for k in range(1 + int(min(1, p * 1.3) * 7)):
                b = blob(420 - 25 * k); d.line(b + b[:1], fill=(255, 226, 160), width=7 if k == int(min(1, p * 1.3) * 7) else 3)
        if a.get("scar"):
            seg = mark[146:172]; q = min(1, p * 2.5)
            a0, a1 = 5.02, 5.62; rim_ = [(cx + 466 * math.cos(a0 + (a1 - a0) * k / 8), cy + 466 * math.sin(a0 + (a1 - a0) * k / 8)) for k in range(9)]
            d.polygon([seg[6], seg[13], seg[20]] + rim_[::-1], fill=(30, 18, 16)); d.line(seg[2:-2], fill=(30, 18, 16), width=26, joint="curve")
            mx, my = seg[13]; glow(c, mx, my, 150 + 14 * math.sin(t * 6), (255, 104, 44), 190 * q)
            d.line(mark + mark[:1], fill=(255, 140, 70), width=6)
            if a.get("year") and p > .2: _tag(d, 594, 600, a["year"], 170)
        if a.get("label") and p > .12: _tag(d, 594, 480, a["label"], 100)
    return Shot(bg, draw, "dust", .05)

def smokemap(a, rng):
    """Old-style map from Ontario to New England. trees mark the Algonquin Highlands; mark: a red ring on New England instead; fire: flames there; smoke: the smoke
    drifts southeast and covers New England as the shot runs (covered: already there); label: big words at top. Not to scale."""
    bg = sky(((0, (178, 152, 110)), (1, (146, 118, 82))), 461, .22); d = ImageDraw.Draw(bg); land, dark, water = (112, 98, 64), (52, 36, 24), (126, 132, 124)
    for x in range(0, CW, 160): d.line([x, 0, x, CH], fill=(136, 110, 78), width=3)
    for y in range(0, CH, 160): d.line([0, y, CW, y], fill=(136, 110, 78), width=3)
    d.polygon([(0, 0), (1188, 0), (1188, 860), (1090, 900), (1030, 980), (985, 1040), (1000, 1110), (1070, 1130), (1062, 1090), (1090, 1130), (1050, 1170), (930, 1185),
               (800, 1230), (760, 1290), (700, 1420), (660, 1560), (590, 1720), (610, 1880), (540, CH), (0, CH)], fill=land)
    d.polygon([(330, 1130), (420, 1085), (560, 1090), (580, 1120), (470, 1150), (350, 1160)], fill=water)                 # Lake Ontario
    d.polygon([(90, 1300), (300, 1200), (330, 1220), (140, 1330)], fill=water)                                             # Lake Erie
    d.polygon([(110, 700), (190, 760), (230, 900), (190, 960), (130, 860), (80, 780)], fill=water)                         # Georgian Bay
    d.line([(575, 1095), (700, 960), (850, 830), (1000, 700), (1188, 600)], fill=water, width=16, joint="curve")          # St Lawrence
    for x, y, s, sz in ((480, 640, "ONTARIO", 74), (850, 1100, "NEW", 50), (850, 1155, "ENGLAND", 50), (960, 1400, "ATLANTIC", 60)):
        d.text((x, y), s, font=font(sz), fill=dark, anchor="mm")
    fx, fy = 410, 860; r = random.Random(463)
    puffs = [(r.random(), r.uniform(-1, 1), r.uniform(.7, 1.3), r.random() * 6) for _ in range(46)]
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("mark"):
            q = 175 + 10 * math.sin(t * 5); d.ellipse([870 - q, 1100 - q, 870 + q, 1100 + q], outline=(150, 28, 24), width=11)
        for dx, dy, s in () if a.get("mark") else ((-70, 26, .8), (64, 30, .85), (0, 0, 1.15)):
            for k in range(3): w = (26 + 16 * k) * s; y = fy + dy - 96 * s + 34 * k * s; d.polygon([(fx + dx, y - 46 * s), (fx + dx - w, y + 30 * s), (fx + dx + w, y + 30 * s)], fill=(38, 50, 34))
        if a.get("fire"):
            glow(c, fx, fy - 30, 250 + 14 * math.sin(t * 9), (255, 110, 40), 230)
            for i, dx in enumerate((-84, -30, 26, 82)):
                h = 110 + 26 * math.sin(t * 10 + i * 2)
                for w, hh, col in ((38, h, (222, 74, 30)), (22, h * .66, (255, 176, 70))):
                    d.polygon([(fx + dx - w, fy + 34), (fx + dx - w * .6, fy + 34 - hh * .5), (fx + dx + 6 * math.sin(t * 12 + i), fy + 34 - hh), (fx + dx + w * .7, fy + 34 - hh * .45), (fx + dx + w, fy + 34)], fill=col)
        if a.get("smoke"):
            reach = 1 if a.get("covered") else min(1, .12 + p * 1.15); lay = Image.new("L", (CW // 4, CH // 4), 0); m = ImageDraw.Draw(lay)
            for u, v, s, w in puffs:
                f = ((u + .05 * t) % 1) * reach; rad = (60 + 150 * f) * s
                x = fx + 470 * f + v * 30 * f; y = fy - 60 + 260 * f + v * 170 * f + 8 * math.sin(t + w)
                m.ellipse([(x - rad) / 4, (y - rad * .8) / 4, (x + rad) / 4, (y + rad * .8) / 4], fill=178)
            m = lay.filter(ImageFilter.GaussianBlur(7)).resize((CW, CH), Image.BICUBIC); c.paste(Image.new("RGB", (CW, CH), (34, 27, 26)), (0, 0), m)
        if a.get("label") and p > .12: _tag(ImageDraw.Draw(c), 594, 480, a["label"], 100)
    return Shot(bg, draw, "dust", 0)

# --- the night the Moon went out ---
def _fullmoon(c, x, y, r, k=1.0):
    """A big full moon at brightness k: 1 is lit, 0 is gone (only sky left)."""
    if k <= .02: return
    glow(c, x, y, int(r * 3.4), (150, 185, 225), int(150 * k))
    s = int(r * 2 + 4); face = smooth((s, s), lambda p: (
        p.oval((2, 2, s - 2, s - 2), (232, 234, 222, 255)),
        [p.oval((s * (.5 + u) - s * q, s * (.5 + v) - s * q, s * (.5 + u) + s * q, s * (.5 + v) + s * q), (204, 208, 202, 255))
         for u, v, q in ((-.17, -.15, .13), (.12, -.2, .09), (.05, .12, .12), (-.2, .17, .07), (.24, .05, .06))]))
    if k < 1: face.putalpha(face.getchannel("A").point(lambda v: int(v * k)))
    put(c, face, x, y)

MOONLESS = ((0, (6, 10, 26)), (.5, (20, 34, 62)), (.62, (34, 52, 80)), (1, (6, 10, 22)))

def moonout(a, rng):
    """The full Moon over the sea (or hills: over a village) goes out like a lamp. gone: it is already dark; lit: it stays lit."""
    bg = sky(MOONLESS, 401, .16); _stars(bg, 402, 1200, 260)
    X, Y, R = 594, a.get("y", 960), a.get("r", 165)
    if a.get("hills"):
        d = ImageDraw.Draw(bg); _hills(d)
        for x, h in ((300, 70), (380, 90), (760, 80)): d.rectangle([x + 22, 1466 - h, x + 44, 1490 - h], fill=AMBER)
    def draw(c, t, p):
        k = 0 if a.get("gone") else 1 if a.get("lit") or p < .42 else (.35 if .47 < p < .5 else 0) if p > .45 else .5
        _fullmoon(c, X, Y, R, k)
        if not k:                                                   # a faint dark ring where it was
            for j in range(18): ImageDraw.Draw(c).arc([X - R, Y - R, X + R, Y + R], j * 20 + t * 6, j * 20 + 9 + t * 6, fill=(96, 116, 150), width=4)
        if not a.get("hills"):
            waves(c, t, 1240, .8)
            if k:
                d = ImageDraw.Draw(c)
                for j in range(15):
                    y = 1262 + j * 24; w = (50 + j * 11) * (.7 + .3 * math.sin(t * 3 + j * 1.7))
                    d.line([X - w, y, X + w, y], fill=tuple(int(v * k) + 30 for v in (170, 186, 200)), width=6)
    return Shot(bg, draw, "dust", .12)

def tidewall(a, rng):
    """A harbor wall with tide marks: the high tide line and water that stops at less than half of it. sun: the Sun, now the only pull."""
    sun = a.get("sun")
    bg = sky(DUSK if sun else MOONLESS, 411, .18); d = ImageDraw.Draw(bg)
    if not sun: _stars(bg, 412, 1000, 200)
    HI, LO = 700, 1330
    if sun: glow(bg, 330, 500, 520, (255, 170, 90), 210); put(bg, _disc_sun(230), 330, 500)
    d.rectangle([700, 560, CW, CH], fill=(48, 46, 56)); d.rectangle([680, 520, CW, 580], fill=(70, 66, 76))
    for j, y in enumerate(range(580, 1700, 84)):
        d.line([700, y, CW, y], fill=(28, 28, 38), width=6)
        for x in range(700 + (j % 2) * 90, CW, 180): d.line([x, y, x, y + 84], fill=(28, 28, 38), width=6)
    d.rectangle([700, HI, CW, 1700], fill=None); weed = random.Random(5)
    for _ in range(170):
        x, y = weed.randint(700, CW), weed.randint(HI, 1500); d.line([x, y, x + 4, y + weed.randint(12, 40)], fill=(44, 70, 56), width=7)
    d.rectangle([760, 620, 850, 1700], fill=(214, 206, 184))
    for j in range(13): d.line([760, 640 + j * 60, 760 + (60 if j % 2 else 90), 640 + j * 60], fill=(40, 34, 34), width=8)
    def draw(c, t, p):
        top = LO - (LO - HI) * .4 * min(1, p * 1.5)
        waves(c, t, int(top), .6); d = ImageDraw.Draw(c)
        for x in range(0, CW, 66): d.line([x, HI, x + 38, HI], fill=AMBER, width=9)
        _tag(d, 330 if not sun else 480, HI - 66 if not sun else HI + 70, "OLD HIGH TIDE", 70)
        if not sun:
            d.line([600, HI + 30, 600, top - 34], fill=(240, 236, 226), width=10)
            for y, s in ((HI + 24, 1), (top - 28, -1)): d.polygon([(600, y), (574, y + 40 * s), (626, y + 40 * s)], fill=(240, 236, 226))
            _tag(d, 330, (HI + top) / 2, "MISSING\nWATER", 92, fill=(240, 236, 226))
    return Shot(bg, draw, "dust", .1)

@lru_cache(None)
def _hatchling():
    def f(p):
        c, s = (74, 92, 82, 255), (44, 58, 56, 255)
        for q in ([(52, 60), (10, 18), (0, 44), (36, 84)], [(128, 60), (170, 18), (180, 44), (144, 84)],
                  [(58, 150), (26, 186), (46, 192), (78, 164)], [(122, 150), (154, 186), (134, 192), (102, 164)]): p.poly(q, c)
        p.oval((68, 6, 112, 58), c); p.oval((42, 40, 138, 170), s)
        p.line([(90, 44), (90, 166)], c, 6)
        for y in (78, 108, 138): p.line([(50, y), (130, y)], c, 5)
    return rim(smooth((180, 200), f), (170, 200, 220), 4, 4, .9)

def hatchlings(a, rng):
    """Baby turtles on a night beach. moonlit: a bright path on the water and they crawl to it; otherwise dark, and they scatter."""
    lit = a.get("moonlit")
    bg = sky(NIGHT if lit else MOONLESS, 421, .15); _stars(bg, 422, 700, 150); d = ImageDraw.Draw(bg)
    sand = sky(((0, (112, 106, 102) if lit else (62, 66, 80)), (1, (54, 50, 52) if lit else (34, 36, 48))), 423, .2)
    m = Image.new("L", bg.size, 0); ImageDraw.Draw(m).polygon([(0, 1010), (400, 985), (820, 1020), (CW, 990), (CW, CH), (0, CH)], fill=255)
    if lit: _fullmoon(bg, 594, 520, 95)
    d.rectangle([0, 760, CW, 1060], fill=(24, 52, 78) if lit else (14, 26, 46))
    kids = [(420, 1240, 1.0), (640, 1170, .8), (790, 1330, 1.1), (300, 1420, 1.15), (560, 1400, 1.0), (930, 1200, .8)]
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        for j in range(9):
            y = 780 + j * 27; w = ((30 + j * 14) if lit else 60) * (.75 + .25 * math.sin(t * 3 + j * 2)); x = 594 if lit else (j * 397 + 20 * t) % CW
            d.line([x - w, y, x + w, y], fill=(206, 220, 226) if lit else (38, 58, 86), width=7)
        c.paste(sand, (0, 0), m); d = ImageDraw.Draw(c)
        for i, (x, y, k) in enumerate(kids):
            sp = _hatchling(); sp = sp.resize((int(130 * k), int(145 * k)), Image.LANCZOS)
            turn = 0 if lit else (95, -70, 160, -130, 40, -100)[i]
            go = 110 * p; an = math.radians(turn); dx, dy = -math.sin(an) * go, -math.cos(an) * go
            if lit: dx = (594 - x) * .2 * p
            for q in range(6): d.ellipse([x + dx * q / 6 - 24, y + dy * q / 6 + 34, x + dx * q / 6 + 24, y + dy * q / 6 + 42], fill=(80, 76, 76) if lit else (46, 48, 62))
            put(c, sp, x + dx, y + dy, turn + 7 * math.sin(t * 9 + i * 2))
    return Shot(bg, draw, "dust", .08)

def nightlife(a, rng):
    """Night animals with no Moon. show: "moth" (it circles, lost) or "owl" (eyes on a branch, prey unseen)."""
    bg = sky(MOONLESS, 431, .22); _stars(bg, 432, 1300, 190); d = ImageDraw.Draw(bg)
    if a.get("show") == "owl":
        d.line([(-20, 1290), (500, 1235), (CW + 20, 1270)], fill=(12, 13, 20), width=56, joint="curve"); d.line([(860, 1250), (1100, 1010)], fill=(12, 13, 20), width=26)
        def f(p):
            c = (52, 46, 50, 255); q = (84, 72, 68, 255)
            p.poly([(70, 60), (110, 100), (290, 100), (330, 60), (350, 190), (350, 480), (200, 640), (50, 480), (50, 190)], c)
            p.oval((60, 110, 205, 260), q); p.oval((195, 110, 340, 260), q)
            for r in range(5):
                for k in range(5 - r % 2): p.arc((100 + k * 42 + (r % 2) * 21, 300 + r * 46, 142 + k * 42 + (r % 2) * 21, 344 + r * 46), 0, 180, q, 6)
            p.poly([(184, 218), (216, 218), (200, 270)], (190, 150, 90, 255))
            for x in (150, 230): p.line([(x, 600), (x, 650)], (190, 150, 90, 255), 16)
        owl = rim(smooth((400, 680), f), (110, 140, 180), 6, 4, .8)
        def draw(c, t, p):
            put(c, owl, 560, 940); d = ImageDraw.Draw(c); look = 14 * math.sin(t * 1.4)
            wide = 1 if (t % 2.9) > .13 else .08
            for x in (492, 628):
                glow(c, x, 785, 110, AMBER, 90); d.ellipse([x - 46, 785 - 46 * wide, x + 46, 785 + 46 * wide], fill=(250, 190, 80))
                if wide == 1: d.ellipse([x - 27 + look, 758, x + 27 + look, 812], fill=(10, 9, 14))
        return Shot(bg, draw, "mist", .3)
    def moth(flap):
        w = .35 + .65 * abs(flap)
        def f(p):
            for s in (-1, 1):
                X = lambda v: 220 + s * v * w
                p.poly([(X(8), 130), (X(200), 40), (X(212), 120), (X(120), 215), (X(10), 200)], (188, 172, 146, 255))
                p.poly([(X(8), 190), (X(120), 212), (X(130), 300), (X(60), 330), (X(8), 250)], (150, 132, 112, 255))
                p.oval(sorted((X(120), X(160)))[:1] + [96] + sorted((X(120), X(160)))[1:] + [136], (70, 54, 50, 255))
                p.line([(220 + s * 6, 108), (220 + s * 46, 50)], (188, 172, 146, 255), 5)
            p.oval((204, 98, 236, 290), (112, 94, 82, 255))
        return smooth((440, 360), f, 1)
    def draw(c, t, p):
        pos = lambda u: (594 + 270 * math.cos(u * 1.9), 900 + 210 * math.sin(u * 2.9))
        d = ImageDraw.Draw(c)
        for j in range(1, 26):
            x, y = pos(t - j * .05); d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(150, 160, 190))
        x, y = pos(t); glow(c, x, y, 260, (150, 165, 200), 90); put(c, moth(math.sin(t * 17)), x, y, 18 * math.sin(t * 2.3))
    return Shot(bg, draw, "dust", .15)

def eclipse(a, rng):
    """A total solar eclipse: black Moon, white corona. never: the Moon fades out and the plain Sun is left. label: words."""
    bg = sky(((0, (12, 14, 34)), (.6, (44, 42, 74)), (.72, (150, 92, 74)), (1, (8, 9, 18))), 441, .18); _stars(bg, 442, 1100, 110)
    d = ImageDraw.Draw(bg); d.polygon([(0, 1430), (300, 1360), (620, 1410), (930, 1350), (CW, 1400), (CW, CH), (0, CH)], fill=(6, 7, 14))
    X, Y, R = 594, 880, 200; sun = _disc_sun(2 * R)
    yy, xx = np.mgrid[-500:500, -500:500]; rr = np.hypot(xx, yy) / R; an = np.arctan2(yy, xx)
    ray = .7 + .3 * np.sin(an * 7 + 1) * np.sin(an * 3) + .12 * np.sin(an * 31)
    cor = np.where(rr > .96, np.exp(-(rr - .96) * 3.1 / ray), 0) * np.clip((2.45 - rr) * 2, 0, 1)
    corona = Image.fromarray(np.clip(cor * 255, 0, 255).astype("uint8"))
    white = Image.new("RGB", corona.size, (240, 242, 255))
    def draw(c, t, p):
        k = 1 - min(1, max(0, p - .3) * 2.4) if a.get("never") else 1
        if k < 1:
            glow(c, X, Y, 560, (255, 176, 90), int(230 * (1 - k))); s = sun.copy(); s.putalpha(s.getchannel("A").point(lambda v: int(v * (1 - k)))); put(c, s, X, Y)
        if k > 0:
            c.paste(white, (X - 500, Y - 500), corona.point(lambda v: int(v * k * (.93 + .07 * math.sin(t * 5)))))
            disc = Image.new("L", (2 * R, 2 * R), 0); ImageDraw.Draw(disc).ellipse([2, 2, 2 * R - 2, 2 * R - 2], fill=int(255 * k)); c.paste(Image.new("RGB", disc.size, (8, 8, 16)), (X - R, Y - R), disc)
        if a.get("label"): _tag(ImageDraw.Draw(c), X, 500, a["label"], 100)
    return Shot(bg, draw, "dust", 0)

def leaning(a, rng):
    """Earth from space with its axis drawn in. The Moon circles it and holds the lean steady. wobble: no Moon, and the axis swings.
    spin: the young Earth turning fast. label: words."""
    bg = sky(((0, (3, 3, 12)), (.6, (20, 18, 46)), (1, (4, 4, 14))), 451, .4); _stars(bg, 452, CH, 340)
    globe = _globe(bool(a.get("spin"))).resize((520, 520), Image.LANCZOS); X, Y = 594, 960
    def draw(c, t, p):
        d = ImageDraw.Draw(c); wob, spin = a.get("wobble"), a.get("spin")
        tilt = 23.5 + (30 * p ** .6 * math.sin(p * 9.5) if wob else 0); r = math.radians(tilt)
        ux, uy = math.sin(r), -math.cos(r); mo = t * .9 + 2.4
        mx, my = X + 470 * math.cos(mo), Y + 130 * math.sin(mo)
        if not wob and not spin:
            for k in range(48): d.arc([X - 470, Y - 130, X + 470, Y + 130], k * 7.5, k * 7.5 + 4, fill=(120, 136, 176), width=5)
            if math.sin(mo) < 0: _fullmoon(c, mx, my, 48)
        for v in range(-1250, 1250, 90):                           # the upright, for comparison
            if abs(v) < 430: d.line([X, Y + v, X, Y + v + 44], fill=(110, 122, 156), width=5)
        glow(c, X, Y, 430, (110, 170, 230), 90); put(c, globe, X, Y, (t * 260 if spin else -tilt))
        d = ImageDraw.Draw(c)
        for s0, s1 in ((262, 420), (-420, -262)): d.line([X + ux * s0, Y + uy * s0, X + ux * s1, Y + uy * s1], fill=AMBER, width=14)
        if wob: d.arc([X - 420, Y - 420, X + 420, Y + 420], -122, -8, fill=(255, 120, 90), width=8)
        elif not spin: d.arc([X - 370, Y - 370, X + 370, Y + 370], -90, -90 + 23.5, fill=AMBER, width=9)
        if spin:
            for k in range(3): d.arc([X - 320 - k * 26, Y - 320 - k * 26, X + 320 + k * 26, Y + 320 + k * 26], t * 330 + k * 50, t * 330 + k * 50 + 95, fill=(190, 212, 240), width=9 - 2 * k)
        elif not wob and math.sin(mo) >= 0: _fullmoon(c, mx, my, 48)
        if a.get("label"): _tag(ImageDraw.Draw(c), X, 440, a["label"], 96)
    return Shot(bg, draw, "dust", 0)

def climates(a, rng):
    """One valley, one tree, three climates: green, then snow, then dry land, wiping across as p runs."""
    def view(stops, far, near, leaf, seed):
        im = sky(stops, seed, .15); d = ImageDraw.Draw(im)
        d.polygon([(0, 1080), (260, 900), (470, 1040), (760, 840), (1000, 1010), (CW, 930), (CW, CH), (0, CH)], fill=far)
        d.polygon([(0, 1240), (380, 1170), (800, 1220), (CW, 1160), (CW, CH), (0, CH)], fill=near)
        trunk = (44, 32, 28); d.polygon([(560, 1250), (578, 940), (612, 940), (634, 1250)], fill=trunk)
        for x, y in ((430, 820), (760, 800), (520, 740), (680, 720), (594, 700)): d.line([(594, 970), (x, y)], fill=trunk, width=16)
        r = random.Random(9)
        if leaf:
            for _ in range(130):
                an, q = r.random() * 6.28, r.random() ** .5; x, y, s = 594 + 235 * q * math.cos(an), 780 + 150 * q * math.sin(an), r.randint(22, 44)
                v = r.randint(-14, 14); d.ellipse([x - s, y - s, x + s, y + s], fill=tuple(k + v for k in leaf))
        return im
    A_ = view(((0, (52, 96, 150)), (.5, (150, 190, 206)), (1, (60, 90, 70))), (66, 100, 92), (62, 104, 58), (70, 122, 62), 461)
    B_ = view(((0, (72, 90, 118)), (.5, (166, 182, 200)), (1, (120, 134, 154))), (176, 190, 206), (220, 228, 236), (212, 222, 232), 463)
    C_ = view(((0, (140, 92, 62)), (.5, (232, 176, 110)), (1, (120, 76, 50))), (150, 100, 66), (190, 138, 84), None, 465)
    d = ImageDraw.Draw(C_); r = random.Random(4)
    for _ in range(26):
        x, y = r.randint(0, CW), r.randint(1260, 1800); d.line([(x, y), (x + r.randint(30, 90), y + r.randint(-20, 20)), (x + r.randint(90, 170), y + r.randint(10, 50))], fill=(110, 72, 46), width=6)
    def draw(c, t, p):
        for im, s in ((B_, .16), (C_, .56)):
            q = min(1, max(0, (p - s) / .26))
            if q: c.paste(im.crop((0, 0, max(1, int(CW * q)), CH)), (0, 0))
            if 0 < q < 1: ImageDraw.Draw(c).line([CW * q, 0, CW * q, CH], fill=(255, 240, 214), width=8)
    return Shot(A_, draw, "dust", .1)

def mooncrash(a, rng):
    """The young Earth, glowing hot, and a world the size of Mars closing in; it hits at mid-shot. part: 1 is only the approach, 2 picks up
    from there and hits. birth: the wreckage gathers into the Moon."""
    bg = sky(((0, (10, 5, 14)), (.55, (44, 20, 34)), (1, (8, 4, 12))), 471, .45); _stars(bg, 472, CH, 260)
    def ball(size, base, crack, seed):
        r = random.Random(seed)
        def f(p):
            p.oval((4, 4, size - 4, size - 4), base)
            for _ in range(15):
                an, q = r.random() * 6.28, r.random() * .4; x, y = size * (.5 + q * math.cos(an)), size * (.5 + q * math.sin(an)); pts = [(x, y)]
                for _ in range(3):
                    x += r.uniform(-.1, .1) * size; y += r.uniform(-.1, .1) * size; pts.append((x, y))
                p.line(pts, crack, size * .014)
        return rim(smooth((size, size), f), (255, 190, 130), 9, 7)
    earth, mars = ball(560, (104, 50, 40, 255), (255, 150, 70, 255), 3), ball(290, (132, 84, 66, 255), (214, 130, 84, 255), 8); X, Y = 480, 1020
    bits = [(rng.random() * 6.28, rng.uniform(.8, 1.25), rng.randint(6, 20)) for _ in range(90)]
    def draw(c, t, p):
        if a.get("part"): p = .32 * p if a["part"] == 1 else .32 + .68 * p
        glow(c, X, Y, 520, (255, 110, 50), 130)
        if a.get("birth"):
            put(c, earth, X, Y); q = min(1, p * 1.25); mx, my = 930, 640
            for an, k, s in bits:
                an2 = an + t * .5; x, y = X + 470 * k * math.cos(an2), Y - 60 + 330 * k * math.sin(an2)
                e = q ** 1.6; x, y = x + (mx - x) * e, y + (my - y) * e; ImageDraw.Draw(c).ellipse([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=(226, 160, 112))
            _fullmoon(c, mx, my, 20 + 85 * q, min(1, .2 + q)); return
        hit = .55; q = min(1, p / hit); x, y = 1040 - 330 * q ** 1.4, 420 + 400 * q ** 1.4
        put(c, mars, x, y, t * 8); put(c, earth, X, Y)
        if p > hit:
            f = (p - hit) / (1 - hit); glow(c, 690, 830, int(260 + 420 * f), (255, 210, 140), int(255 * (1 - .4 * f))); d = ImageDraw.Draw(c)
            for an, k, s in bits:
                an2 = -.75 + (an - 3.14) * .42; r = 60 + 620 * f * (s / 20 + k - .6); bx, by = 690 + r * math.cos(an2), 830 + r * math.sin(an2)
                d.ellipse([bx - s, by - s, bx + s, by + s], fill=(255, 190 - s * 3, 100))
    return Shot(bg, draw, "embers", 0)

def moondrift(a, rng):
    """Earth below, the Moon above, slowly moving away (not to scale). label: words beside the arrow. far: it starts farther out."""
    bg = sky(((0, (3, 3, 12)), (.6, (16, 20, 48)), (1, (4, 4, 14))), 481, .4); _stars(bg, 482, CH, 360)
    globe = _globe().resize((640, 640), Image.LANCZOS)
    def draw(c, t, p):
        e = p * p * (3 - 2 * p); x, y = 594 + (120 if a.get("far") else 40) * e, (800 if a.get("far") else 930) - (60 if a.get("label") else 190) * e; r = 120 - 22 * e
        glow(c, 594, 1660, 620, (110, 170, 230), 110); put(c, globe, 594, 1660); d = ImageDraw.Draw(c)
        y0 = 800 if a.get("far") else 930
        for k in range(16): d.arc([594 - 125, y0 - 125, 594 + 125, y0 + 125], k * 22.5, k * 22.5 + 12, fill=(120, 136, 176), width=6)
        _fullmoon(c, x, y, r)
        if a.get("label"): _tag(ImageDraw.Draw(c), 594, 430, a["label"], 100)
    return Shot(bg, draw, "dust", 0)

def lunarmirror(a, rng):
    """On the Moon: a mirror panel left on the gray ground, Earth in a black sky. beam: a laser flashes up from Earth and back."""
    bg = sky(((0, (4, 5, 14)), (.5, (12, 15, 32)), (1, (8, 8, 14))), 491, .2); _stars(bg, 492, 1150, 240)
    ground = sky(((0, (120, 122, 128)), (.55, (150, 152, 156)), (1, (60, 62, 70))), 493, .3); g = ImageDraw.Draw(ground); r = random.Random(6)
    for _ in range(34):
        x, y = r.randint(0, CW), r.randint(1240, 1950); s = r.randint(14, 70); g.ellipse([x - s, y - s * .35, x + s, y + s * .35], fill=(98, 100, 108)); g.arc([x - s, y - s * .35, x + s, y + s * .35], 0, 180, fill=(186, 188, 192), width=5)
    m = Image.new("L", bg.size, 0); ImageDraw.Draw(m).polygon([(0, 1200), (300, 1150), (640, 1185), (940, 1130), (CW, 1170), (CW, CH), (0, CH)], fill=255); bg.paste(ground, (0, 0), m)
    glow(bg, 860, 600, 300, (110, 170, 230), 120); put(bg, _globe().resize((230, 230), Image.LANCZOS), 860, 600)
    def f(p):
        p.poly([(60, 330), (120, 330), (110, 430), (40, 430)], (70, 72, 80, 255)); p.poly([(330, 330), (390, 330), (420, 430), (350, 430)], (70, 72, 80, 255))
        p.poly([(70, 60), (400, 20), (440, 320), (30, 350)], (196, 198, 204, 255))
        for i in range(6):
            for j in range(5):
                x, y = 100 + i * 52 + j * -3, 82 + j * 50 - i * 5; p.oval((x, y, x + 40, y + 38), (70, 104, 140, 255), (228, 240, 250, 255), 4)
    panel = smooth((470, 440), f)
    def draw(c, t, p):
        put(c, panel, 380, 1190)
        if a.get("beam", True):
            q = (p * 2.2) % 1; a0, b0 = (860, 600), (390, 1160); back = int(p * 2.2) % 2; s, e = (b0, a0) if back else (a0, b0)
            x, y = s[0] + (e[0] - s[0]) * q, s[1] + (e[1] - s[1]) * q; ImageDraw.Draw(c).line([s, (x, y)], fill=(120, 255, 160), width=9)
            glow(c, x, y, 90, (120, 255, 160), 220)
            if back: glow(c, *b0, 230, (170, 255, 200), int(200 * (1 - q)))
    return Shot(bg, draw, "dust", 0)

# ---------- Carroll A. Deering ----------
GALE = ((0, (14, 20, 34)), (.4, (52, 66, 86)), (.56, (128, 138, 146)), (1, (10, 18, 28)))

@lru_cache(None)
def _schooner(sail=(176, 176, 172), light=(150, 180, 210)):
    """Five-masted schooner, bow to the right, 1120x780."""
    def f(p):
        hull = (12, 14, 22, 255)
        xs = [150, 310, 470, 630, 790]
        for i, x in enumerate(xs):
            top, w = 40 + 6 * abs(i - 2), 132
            p.line([(x, 620), (x + 6, top)], hull, 11)
            p.poly([(x - 6, 235), (x - w + 22, 185), (x - w, 588), (x - 6, 592)], sail + (240,))      # gaff sail
            p.line([(x - 4, 240), (x - w + 14, 180)], hull, 7); p.line([(x - 2, 594), (x - w - 8, 590)], hull, 8)
            p.line([(x - 45, 225), (x - 55, 588)], (112, 114, 118, 255), 3)
            p.line([(x - 88, 208), (x - 98, 586)], (112, 114, 118, 255), 3)
            p.poly([(x, top + 22), (x - w + 34, 172), (x - 6, 222)], tuple(int(v * .84) for v in sail) + (235,))
        for x0, y0, x1 in ((806, 120, 930), (812, 210, 1005), (820, 320, 1075)):                          # jibs
            p.poly([(x0, y0), (x1, 590 - (x1 - 930) * .28), (x0 + 35, 600)], tuple(int(v * .92) for v in sail) + (235,))
        p.line([(796, 46), (1100, 540)], hull, 4)
        p.poly([(10, 600), (300, 622), (650, 622), (960, 590), (925, 690), (870, 750), (90, 750), (40, 700)], hull)
        p.line([(940, 602), (1105, 538)], hull, 13)
        p.line([(16, 612), (300, 634), (650, 634), (950, 603)], (96, 108, 124, 255), 7)
        p.rect((70, 576, 170, 625), hull, 5); p.rect((660, 585, 740, 628), hull, 5)
    return rim(smooth((1120, 780), f), light)

def schooner(a, rng):
    """The Deering: mode aground | sailing | storm | blast."""
    mode = a.get("mode", "aground")
    bg = sky(STORM if mode == "storm" else DUSK if mode == "sailing" else GALE, a.get("seed", 61), .3)
    k = a.get("scale", .88)
    s = _schooner((214, 178, 150), (255, 190, 130)) if mode == "sailing" else _schooner()
    s = s.resize((int(1120 * k), int(780 * k)), Image.LANCZOS)
    x0, y0 = a.get("x", 585), a.get("y", 960)
    r = random.Random(8)
    bits = [(r.uniform(-1, 1), r.uniform(.5, 1.3), r.uniform(14, 46), r.uniform(-300, 300)) for _ in range(46)]
    base = y0 + 330 * k
    def draw(c, t, p):
        if mode == "aground":
            waves(c, t, base - 95, 1.1)
            put(c, s, x0, y0 + 2 * math.sin(t * 1.4), 5 + .5 * math.sin(t * 1.1))
            d = ImageDraw.Draw(c)
            d.polygon([(0, base + 70), (250, base + 18), (640, base + 2), (980, base + 26), (CW, base + 60), (CW, CH), (0, CH)], fill=(58, 66, 70))
            for j in range(3):                                   # surf rolling over the sandbar
                y = base + 12 + j * 74
                pts = [(x, y + 13 * math.sin(x / 60 + t * (1.6 + .3 * j) + j * 2) + 8 * math.sin(x / 23 - t * 2.4)) for x in range(0, CW + 20, 20)]
                d.polygon(pts + [(CW, y + 60 + j * 14), (0, y + 60 + j * 14)], fill=((40, 66, 82), (28, 52, 70), (18, 38, 54))[j])
                d.line(pts, fill=(196, 212, 216), width=11 - 2 * j)
            d.rectangle([0, base + 210, CW, CH], fill=(18, 38, 54))
        elif mode == "blast":
            waves(c, t, base - 95, 1.2)
            q = min(1, max(0, (p - .22) / .6))
            if q < .25: put(c, s, x0, y0, 5)
            if q > 0:
                glow(c, x0, base - 170, 260 + 620 * q, (255, 176, 88), 250 * (1 - q) + 20)
                d = ImageDraw.Draw(c)
                for i in range(70):                              # billowing spray and smoke
                    u = (i * 37 % 70) / 70; rise = (1 - (1 - q) ** 3) * 760 * u
                    x = x0 + math.sin(i * 2.4) * (90 + 190 * u) * (.5 + .7 * q); rad = (46 + 70 * u) * (.5 + .6 * q)
                    v = 70 + int(80 * u) + (i * 29) % 26
                    d.ellipse([x - rad, base - rise - rad, x + rad, base - rise + rad], fill=(v, v + 6, v + 13))
                for vx, vy, size, spin in bits:
                    x = x0 + vx * 560 * q; y = base - 120 - vy * 900 * q + 760 * q * q; an = math.radians(spin * q * 2)
                    dx, dy = size * math.cos(an), size * math.sin(an)
                    d.line([x - dx, y - dy, x + dx, y + dy], fill=(20, 16, 18), width=13)
            waves(c, t, base - 5, 1.5)
        else:
            storm = mode == "storm"; bob = math.sin(t * (2 if storm else 1.1))
            put(c, s, x0 + a.get("drift", 80) * (p - .5), y0 + (18 if storm else 8) * bob, (6 if storm else 1.2) * bob)
            waves(c, t, base - 70, 2.4 if storm else .9)
    return Shot(bg, draw, "rain" if mode == "storm" else "mist", .55 if mode != "sailing" else .25)

def galley(a, rng):
    """Ship's kitchen: iron stove, pots steaming, plates laid. cold=True lets the fire and steam die."""
    bg = _room(66, (62, 42, 32)); d = ImageDraw.Draw(bg)
    d.ellipse([800, 610, 1010, 820], fill=(24, 18, 18)); d.ellipse([824, 634, 986, 796], fill=(74, 98, 118))
    d.rectangle([60, 700, 560, 726], fill=(96, 62, 38))
    for x in (100, 210, 320, 430):
        d.rounded_rectangle([x, 616, x + 74, 700], 14, fill=(150, 146, 132), outline=INK, width=6)
        d.arc([x + 58, 634, x + 104, 682], 270, 90, fill=(150, 146, 132), width=11)
    d.rectangle([640, 0, 730, 1010], fill=(26, 27, 33)); d.line([654, 0, 654, 1010], fill=(84, 88, 100), width=8)
    d.rectangle([110, 1000, 860, 1052], fill=(44, 46, 54)); d.line([110, 1003, 860, 1003], fill=(130, 136, 148), width=7)
    d.rectangle([140, 1052, 830, 1470], fill=(28, 29, 36))
    for x in (160, 760): d.rectangle([x, 1470, x + 50, 1530], fill=(20, 20, 26))
    d.rounded_rectangle([520, 1100, 790, 1400], 16, fill=(38, 40, 48), outline=(84, 88, 100), width=7)
    d.rectangle([500, 1230, 530, 1262], fill=(130, 136, 148))
    d.rectangle([890, 1190, CW, 1232], fill=(104, 66, 40)); d.rectangle([960, 1232, 1010, 1560], fill=(58, 36, 26))
    for x in (985, 1130):
        d.ellipse([x - 78, 1160, x + 78, 1200], fill=(206, 204, 192), outline=(120, 118, 108), width=5)
    def pots(p):
        p.rect((10, 80, 270, 260), (84, 90, 104, 255), 26); p.rect((0, 66, 280, 94), (128, 136, 152, 255), 12)
        p.line([(34, 110), (34, 236)], (170, 178, 194), 9)
        p.rect((345, 130, 565, 260), (120, 70, 44, 255), 22); p.line([(560, 160), (680, 140)], (74, 46, 32), 20)
        p.line([(368, 150), (368, 240)], (206, 140, 92), 8)
        p.oval((350, 116, 560, 150), (196, 148, 84, 255), (74, 44, 30), 7)
    sprite = smooth((690, 270), pots)
    cold = a.get("cold")
    def draw(c, t, p):
        d = ImageDraw.Draw(c); fire = 0 if cold else 1
        d.rounded_rectangle([190, 1110, 470, 1300], 14, fill=(16, 14, 18), outline=(84, 88, 100), width=7)
        if fire:
            for i in range(8):
                x = 222 + i * 31; h = 70 + 40 * math.sin(t * 9 + i * 1.9) + 20 * math.sin(t * 15 + i)
                d.polygon([(x - 26, 1290), (x + 4 * math.sin(t * 8 + i), 1290 - h), (x + 26, 1290)], fill=(255, 150 + i % 3 * 24, 62))
            glow(c, 330, 1210, 460 + 18 * math.sin(t * 11), (255, 160, 80), 150)
            d = ImageDraw.Draw(c)
        for x in (250, 330, 410): d.line([x, 1112, x, 1298], fill=(28, 29, 36), width=13)
        c.paste(sprite, (150, 742), sprite)
        if fire:
            for i in range(26):
                q = (t * .3 + i / 26) % 1; left = i % 2
                x = (290 if left else 600) + 55 * math.sin(i * 3.3 + t * .9 + q * 4) * (.4 + q)
                glow(c, x, (800 if left else 850) - 420 * q, 44 + 95 * q, (226, 226, 220), 105 * (1 - q))
        d = ImageDraw.Draw(c); sway = 34 * math.sin(t * 1.1)     # lamp swings with the hull
        d.line([905, 0, 905 + sway, 470], fill=(20, 18, 20), width=7)
        glow(c, 905 + sway, 520, 430, AMBER, 95 if fire else 60)
        d.rounded_rectangle([868 + sway, 470, 942 + sway, 570], 16, fill=(255, 188, 88), outline=INK, width=8)
    return Shot(bg, draw, "dust", .08)

def lightship(a, rng):
    """The Deering passes the Cape Lookout lightship. focus=shout: a lone figure calls out; focus=crew: men idling."""
    focus = a.get("focus")
    bg = sky(DUSK, 71, .22)
    if focus:
        d = ImageDraw.Draw(bg)
        d.rectangle([0, 1130, CW, 1300], fill=(40, 48, 66))
        for x, w in ((90, 24), (1040, 24)): d.rectangle([x, 0, x + w * 2, 1300], fill=(16, 13, 18))
        d.polygon([(138, 130), (640, 40), (640, 640), (138, 690)], fill=(196, 160, 138))
        d.line([(138, 692), (660, 640)], fill=(16, 13, 18), width=16)
        planks(bg, 1290, (54, 36, 30))
        d.rectangle([0, 1120, CW, 1146], fill=(18, 15, 20))
        for x in range(20, CW, 120): d.rectangle([x, 1140, x + 22, 1300], fill=(18, 15, 20))
    man, woman = person("man"), None
    small = _schooner((214, 178, 150), (255, 190, 130)).resize((760, 529), Image.LANCZOS)
    def boat(p):
        red = (142, 44, 38, 255)
        p.poly([(10, 250), (600, 250), (560, 380), (60, 380)], red); p.line([(10, 254), (600, 254)], (226, 120, 90), 9)
        p.rect((180, 180, 420, 252), (196, 186, 166, 255), 8)
        for x in (215, 285, 355): p.oval((x, 200, x + 32, 232), INK)
        p.line([(300, 180), (300, 60)], (20, 18, 24), 16); p.rect((266, 20, 334, 80), (255, 214, 130, 255), 10, INK, 7)
        p.text((300, 316), "CAPE LOOKOUT", 58, (240, 232, 214, 255))
    ls = smooth((620, 400), boat)
    def draw(c, t, p):
        if focus == "shout":
            glow(c, 594, 800, 520, (255, 190, 130), 120)
            big = man.resize((420, 868), Image.LANCZOS); put(c, big, 594, 1130 + 5 * math.sin(t * 1.6))
            d = ImageDraw.Draw(c)
            for i in range(3):                                   # the call going out
                q = (t * .8 + i / 3) % 1; rad = 90 + 260 * q
                d.arc([660 - rad, 800 - rad, 660 + rad, 800 + rad], -32, 32, fill=(255, int(214 - 90 * q), int(140 - 60 * q)), width=int(15 - 9 * q))
        elif focus == "crew":
            for i, (x, y, k) in enumerate(((220, 1060, .9), (420, 1120, 1.02), (790, 1070, .92), (980, 1130, 1.04), (610, 1160, 1.08))):
                m = man.resize((int(300 * k), int(620 * k)), Image.BILINEAR)
                if i % 2: m = m.transpose(Image.FLIP_LEFT_RIGHT)
                put(c, m, x + 26 * math.sin(t * .8 + i * 1.7), y, 1.5 * math.sin(t * 1.3 + i))
        else:
            put(c, small, 330 + 330 * p, 880 + 6 * math.sin(t), 1.2 * math.sin(t * .9))
            waves(c, t, 1085, .8)
            glow(c, 760, 1025, 380 + 60 * math.sin(t * 2.4), (255, 214, 130), 150)
            put(c, ls, 760, 1180 + 9 * math.sin(t * 1.3), 1.6 * math.sin(t * 1.1))
            d = ImageDraw.Draw(c)
            pts = [(x, 1330 + 14 * math.sin(x / 80 + t * 1.6)) for x in range(0, CW + 24, 24)]
            d.polygon(pts + [(CW, CH), (0, CH)], fill=(16, 30, 48)); d.line(pts, fill=(96, 84, 96), width=5)
    return Shot(bg, draw, "mist", .2)

def noanchor(a, rng):
    """Bow of the ship: the chain hangs from the hull with nothing on it."""
    bg = sky(DUSK, 74, .22); d = ImageDraw.Draw(bg)
    d.polygon([(0, 560), (760, 640), (980, 560), (880, 900), (700, 1420), (0, 1560)], fill=(24, 24, 36))
    d.line([(0, 566), (760, 646), (978, 566)], fill=(190, 130, 104), width=12)
    for k in range(1, 6): d.line([(0, 560 + k * 165), (900 - k * 48, 640 + k * 130)], fill=(36, 36, 52), width=6)
    d.line([(940, 590), (CW, 470)], fill=(20, 18, 28), width=34)
    d.ellipse([600, 740, 700, 830], fill=INK, outline=(150, 112, 96), width=13)
    def draw(c, t, p):
        waves(c, t, 1330, .9); d = ImageDraw.Draw(c); sw = 34 * math.sin(t * 1.5)
        for i in range(8):
            u = i / 8; x, y = 650 + sw * u * u, 800 + i * 44
            box = [x - 20, y, x + 20, y + 56] if i % 2 else [x - 9, y, x + 9, y + 56]
            d.rounded_rectangle(box, 16, outline=(196, 178, 164), width=11)
        x, y = 650 + sw, 1240                                    # dashed ghost of the missing anchor
        glow(c, x, y, 230, AMBER, 60); d = ImageDraw.Draw(c)
        for k in range(5): d.line([x, y - 70 + k * 40, x, y - 48 + k * 40], fill=AMBER, width=11)
        for k in range(9): d.arc([x - 110, y - 90, x + 110, y + 118], 10 + k * 18, 20 + k * 18, fill=AMBER, width=11)
        d.line([x - 58, y - 44, x - 18, y - 44], fill=AMBER, width=11); d.line([x + 18, y - 44, x + 58, y - 44], fill=AMBER, width=11)
    return Shot(bg, draw, "mist", .15)

def messcabin(a, rng):
    """The captain's cabin, turned over."""
    bg = _room(77, (54, 36, 30)); d = ImageDraw.Draw(bg)
    d.ellipse([800, 520, 1030, 750], fill=(22, 18, 20)); d.ellipse([826, 546, 1004, 724], fill=(66, 88, 108))
    d.rectangle([90, 860, 640, 1420], fill=(84, 52, 34), outline=(40, 24, 18), width=10)      # chest, drawers pulled out
    for i, out in enumerate((60, 10, 92)):
        y = 890 + i * 175
        d.rectangle([125, y, 605, y + 140], fill=(18, 12, 12))
        d.polygon([(125 - out * .5, y + 40 + out * .4), (605 + out * .5, y + 40 + out * .4), (605 + out * .5, y + 140 + out * .4), (125 - out * .5, y + 140 + out * .4)], fill=(112, 70, 44), outline=(40, 24, 18))
        d.ellipse([350, y + 76 + out * .4, 382, y + 108 + out * .4], fill=(206, 164, 92))
    d.polygon([(250, 900), (420, 890), (440, 1040), (330, 1010), (240, 1060)], fill=(170, 160, 142))   # shirt hanging out
    def chair(p):
        c = (120, 74, 46, 255)
        p.rect((40, 230, 300, 268), c, 6)
        for x in (52, 262): p.rect((x, 268, x + 24, 470), c, 6)
        for x in (52, 262): p.rect((x, 20, x + 24, 240), c, 6)
        for y in (40, 100, 160): p.rect((60, y, 280, y + 24), c, 5)
    ch = rim(smooth((340, 490), chair), AMBER).rotate(78, Image.BICUBIC, expand=True)
    bg.paste(ch, (570, 1170), ch)
    r = random.Random(4); d = ImageDraw.Draw(bg)
    for _ in range(17):
        x, y, an = r.randint(60, 1100), r.randint(1450, 1700), r.uniform(-.7, .7)
        w, h = 74, 42; co, si = math.cos(an), math.sin(an)
        d.polygon([(x + u * w * co - v * h * si, y + (u * w * si + v * h * co) * .7) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], fill=(206, 194, 164), outline=(96, 80, 62))
        d.line([x - 40 * co, y - 28 * si, x + 40 * co, y + 28 * si], fill=(110, 92, 72), width=5)
    drift = [(r.uniform(150, 1040), r.uniform(0, 1), r.uniform(0, 6)) for _ in range(4)]
    def draw(c, t, p):
        d = ImageDraw.Draw(c); sway = 46 * math.sin(t * 1.2)
        d.line([700, 0, 700 + sway, 560], fill=(20, 18, 20), width=7)
        glow(c, 700 + sway, 610, 640, AMBER, 125); d = ImageDraw.Draw(c)
        d.rounded_rectangle([662 + sway, 560, 738 + sway, 664], 16, fill=(255, 188, 88), outline=INK, width=8)
    return Shot(bg, draw, "dust", .08)

def bottlenote(a, rng):
    """A bottle in the surf; note=True opens the letter, hoax=True stamps it."""
    note = a.get("note") or a.get("hoax")
    bg = sky(MORNING, 81, .16) if not note else sky(((0, (120, 104, 82)), (1, (74, 60, 46))), 82, .3)
    d = ImageDraw.Draw(bg)
    if not note: d.polygon([(0, 1270), (500, 1210), (CW, 1250), (CW, CH), (0, CH)], fill=(150, 126, 94))
    def glass(p):
        g = (70, 126, 108, 225)
        p.rect((130, 50, 520, 210), g, 60); p.poly([(500, 62), (610, 104), (610, 156), (500, 198)], g); p.rect((600, 100, 690, 160), g, 10)
        p.rect((680, 106, 740, 154), (150, 104, 66, 255), 8)
        p.rect((190, 92, 480, 168), (232, 216, 176, 255), 34); p.line([(210, 130), (460, 130)], (150, 126, 92), 6)
        p.line([(170, 74), (490, 74)], (196, 236, 220, 255), 11)
    b = smooth((760, 260), glass).rotate(14, Image.BICUBIC, expand=True)
    def paper(p):
        p.poly([(20, 40), (780, 10), (800, 700), (400, 726), (10, 690)], (228, 210, 168, 255))
        for y in (240, 470): p.line([(22, y), (790, y - 12)], (190, 168, 126), 5)
        r = random.Random(9)
        for y in (110, 175, 520, 585, 645):
            x = 80
            while x < 690:
                w = r.randint(24, 80); p.line([(x, y), (x + w / 3, y - r.randint(4, 12)), (x + w * .7, y + 3), (x + w, y - 4)], (74, 62, 60), 5); x += w + 22
        p.text((400, 345), "SHIP CAPTURED", 104, (62, 34, 30, 255))
    sheet = smooth((820, 740), paper) if note else None
    def stamp(p):
        p.rect((14, 14, 606, 246), (236, 214, 176, 255), 26, (186, 34, 28, 255), 20); p.text((310, 126), "HOAX", 190, (186, 34, 28, 255))
    st = smooth((620, 260), stamp).rotate(13, Image.BICUBIC, expand=True)
    def draw(c, t, p):
        if note:
            put(c, sheet, 594, 960, -3)
            if a.get("hoax") and p > .12:
                k = 1 + .5 * max(0, 1 - (p - .12) / .1)
                put(c, st.resize((int(st.width * k), int(st.height * k)), Image.BILINEAR), 610, 990)
            return
        d = ImageDraw.Draw(c); run = 1210 + 34 * math.sin(t * 1.1)
        d.polygon([(0, 1090), (CW, 1090), (CW, 1250), (0, 1250)], fill=(64, 92, 108))
        pts = [(x, run + 16 * math.sin(x / 90 + t) + 7 * math.sin(x / 31 - t * 2)) for x in range(0, CW + 24, 24)]
        d.polygon([(0, 1140)] + pts + [(CW, 1140)], fill=(92, 122, 132)); d.line(pts, fill=(236, 236, 226), width=15)
        d.ellipse([260, 1330, 930, 1392], fill=(104, 84, 62))
        put(c, b, 594, 1260)
        glow(c, 440, 1190, 190, (255, 240, 200), 70 + 40 * math.sin(t * 2))
    return Shot(bg, draw, "dust", .1 if note else .25)

def shoalmap(a, rng):
    """North Carolina coast; route=True: the long way home from Brazil."""
    route = a.get("route"); land, ink = (92, 80, 52), (52, 36, 24)
    bg = sky(((0, (172, 146, 104)), (1, (140, 112, 78))), 84, .22); d = ImageDraw.Draw(bg)
    for v in range(0, CH, 160):
        d.line([v, 0, v, CH], fill=(132, 106, 76), width=3); d.line([0, v, CW, v], fill=(132, 106, 76), width=3)
    if route:
        d.polygon([(0, 0), (430, 0), (380, 330), (410, 520), (330, 640), (250, 760), (265, 940), (205, 960), (170, 800), (0, 770)], fill=land)
        d.polygon([(330, 1330), (520, 1290), (700, 1330), (830, 1420), (1010, 1500), (1100, 1600), (1000, 1800), (900, CH), (300, CH), (250, 1600)], fill=land)
        for x, y, w in ((330, 1010, 150), (520, 1060, 90), (640, 1075, 50)): d.ellipse([x, y, x + w, y + 30], fill=land)
        d.ellipse([782, 1180, 812, 1220], fill=ink)
        for x, y, s in ((205, 520, "VIRGINIA"), (610, 1215, "BARBADOS"), (720, 1480, "BRAZIL")):
            d.text((x, y), s, font=font(66), fill=ink, anchor="mm", stroke_width=5, stroke_fill=(150, 122, 86))
        pts = [(1060, 1560), (1070, 1420), (950, 1280), (800, 1190), (760, 980), (640, 780), (500, 640), (405, 530)]
    else:
        d.polygon([(0, 0), (720, 0), (770, 300), (700, 480), (640, 700), (560, 860), (420, 960), (330, 1130), (170, 1260), (0, 1330)], fill=land)
        d.line([(800, 0), (850, 330), (905, 600), (935, 830), (760, 940), (600, 1080), (520, 1230), (400, 1290)], fill=land, width=26, joint="curve")
        for i in range(9):
            for j in range(3): d.ellipse([950 + i * 21 + j * 5, 850 + i * 17 + j * 30, 958 + i * 21 + j * 5, 858 + i * 17 + j * 30], fill=ink)
        for x, y, s in ((330, 560, "NORTH\nCAROLINA"), (690, 1330, "CAPE LOOKOUT")):
            d.multiline_text((x, y), s, font=font(72), fill=ink if y > 900 else (206, 180, 132), anchor="mm", align="center", stroke_width=4, stroke_fill=(150, 122, 86) if y > 900 else (70, 58, 38))
        d.text((900, 730), "CAPE HATTERAS", font=font(66), fill=ink, anchor="rm", stroke_width=5, stroke_fill=(170, 146, 104))
    mini = _schooner().resize((230, 160), Image.LANCZOS)
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if route:
            end = min(1, p * 1.2) * (len(pts) - 1); x, y = pts[0]
            for k in range(int(end * 5) + 1):
                u = min(end, k / 5); i = min(int(u), len(pts) - 2); f = u - i
                x, y = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
                d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=(150, 30, 26))
            m = mini.transpose(Image.FLIP_LEFT_RIGHT); put(c, m, x + 30, y - 70)
        else:
            q = min(1, p * 3)
            for k in range(2):
                r = 40 + (t * 70 + k * 60) % 120; d.ellipse([1030 - r, 925 - r, 1030 + r, 925 + r], outline=(170, 34, 28), width=8)
            w = 34 * q
            for s in (-1, 1): d.line([1030 - w, 925 - s * w, 1030 + w, 925 + s * w], fill=(170, 34, 28), width=18)
    return Shot(bg, draw, "dust")

def casefiles(a, rng):
    """Five folders land on a desk. empty=True: one open folder with nothing in it."""
    bg = sky(((0, (62, 42, 30)), (1, (36, 24, 20))), 88, .22); d = ImageDraw.Draw(bg)
    for y in range(0, CH, 210): d.line([0, y, CW, y + 14], fill=(26, 17, 15), width=7)
    def folder(p):
        p.rect((20, 14, 260, 80), (176, 138, 84, 255), 14); p.rect((10, 50, 670, 450), (204, 166, 104, 255), 12, (92, 68, 44, 255), 6)
        p.rect((150, 170, 530, 320), (234, 222, 190, 255), 6, (120, 96, 70, 255), 5)
        for y in (215, 245, 275): p.line([(185, y), (495, y)], (130, 110, 86), 6)
    fo = smooth((680, 460), folder)
    def opened(p):
        p.rect((10, 10, 470, 660), (204, 166, 104, 255), 14, (92, 68, 44, 255), 6); p.rect((470, 10, 930, 660), (216, 180, 118, 255), 14, (92, 68, 44, 255), 6)
        p.rect((520, 60, 885, 612), (236, 226, 198, 255), 4)
        p.text((702, 330), "?", 330, (150, 34, 28, 255))
        p.text((240, 330), "CAUSE:", 110, (74, 50, 34, 255))
    op = smooth((940, 670), opened)
    def draw(c, t, p):
        glow(c, 300, 560, 900, AMBER, 95)
        if a.get("empty"): put(c, op, 594, 980, -2); return
        for i in range(5):
            q = min(1, max(0, (p - i * .13) * 6))
            if q: put(c, fo, 594 + (i % 2 * 2 - 1) * 60, 800 + i * 118 - 700 * (1 - q) ** 2, (-7, 5, -3, 8, -4)[i])
        n = min(5, sum(p > i * .13 for i in range(5)))
        ImageDraw.Draw(c).text((594, 640), f"{n} DEPARTMENTS" if n > 1 else "1 DEPARTMENT", font=font(104), fill=AMBER, anchor="mm", stroke_width=9, stroke_fill=INK)
    return Shot(bg, draw, "dust")

def suspects(a, rng):
    """One theory per shot: show = mutiny | pirates | rum. (Storm uses schooner.)"""
    show = a.get("show", "mutiny"); bg = sky(NIGHT, 91, .24); d = ImageDraw.Draw(bg)
    man = person("man"); crate = None
    if show == "mutiny":
        planks(bg, 1290, (44, 31, 27)); d.rectangle([540, 0, 610, 1300], fill=(12, 10, 14))
    if show == "rum":
        bg = _room(93, (40, 30, 28)); b = barrel(300, 400)
        for x, y in ((-40, 700), (240, 700), (820, 720), (-90, 1060), (170, 1080), (760, 1080), (980, 1050)): bg.paste(b, (x, y), b)
    other = ship(sail=(66, 68, 80)).transpose(Image.FLIP_LEFT_RIGHT).resize((560, 450), Image.LANCZOS)
    ours = _schooner().resize((820, 571), Image.LANCZOS)
    def bottle(p):
        for i in range(4):
            x = 60 + i * 105
            p.rect((x, 110, x + 76, 300), (74, 110, 72, 255), 16); p.rect((x + 24, 40, x + 52, 130), (74, 110, 72, 255), 6); p.line([(x + 14, 130), (x + 14, 270)], (170, 214, 160), 7)
        p.rect((10, 210, 500, 440), (126, 84, 48, 255), 6, (50, 32, 20, 255), 9)
        for y in (285, 360): p.line([(14, y), (496, y)], (50, 32, 20), 8)
    cr = smooth((510, 450), bottle)
    def draw(c, t, p):
        if show == "mutiny":
            glow(c, 300, 960, 420, AMBER, 120)
            put(c, man, 250, 1090 + 3 * math.sin(t * 2))
            for i, x in enumerate((740, 890, 1040)): put(c, man, x - 70 * p, 1080 + (i % 2) * 50 + 5 * math.sin(t * 3 + i))
        elif show == "pirates":
            put(c, ours, 470, 860 + 6 * math.sin(t), math.sin(t)); waves(c, t, 1070, .9)
            put(c, other, 1010 - 190 * p, 1070 + 9 * math.sin(t * 1.3), -2 * math.sin(t * 1.2))
            d = ImageDraw.Draw(c); pts = [(x, 1290 + 18 * math.sin(x / 85 + t * 1.8)) for x in range(0, CW + 24, 24)]
            d.polygon(pts + [(CW, CH), (0, CH)], fill=(9, 22, 38)); d.line(pts, fill=(48, 72, 94), width=5)
        else:
            glow(c, 594, 800, 700, AMBER, 120); put(c, cr, 594, 1130)
        label = {"mutiny": "MUTINY?", "pirates": "PIRATES?", "rum": "RUM RUNNERS?"}[show]
        ImageDraw.Draw(c).text((594, 560), label, font=font(140), fill=AMBER, anchor="mm", stroke_width=10, stroke_fill=INK)
    return Shot(bg, draw, "mist" if show != "rum" else "dust", .3 if show != "rum" else .1)

# --- the gap in the stars (fiction) ---
STARNIGHT = ((0, (6, 10, 30)), (.35, (14, 26, 58)), (.56, (34, 60, 98)), (1, (5, 8, 16)))
WOODLINE = 1170                                     # the tree tops start here; the thing stands behind them
GAPSTAGE = {1: (760, 190), 2: (830, 325), 3: (860, 385), 4: (900, 560), 5: (960, 680), 6: (1020, 800)}   # size, height

def _gap_shape(stage):
    """Head and shoulders as a polygon. Each stage is bigger and stands higher over the trees: it is coming closer."""
    lo = int(stage); u = stage - lo; a, b = GAPSTAGE[lo], GAPSTAGE[min(6, lo + 1)]
    size, high = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
    half = [(.22 * math.sin(k * math.pi / 16), .25 - .25 * math.cos(k * math.pi / 16)) for k in range(14)]
    half += [(.105, .50), (.12, .56), (.22, .60), (.38, .635), (.48, .68), (.535, .76), (.56, .88), (.60, 1.3)]
    top = WOODLINE - high
    return [(594 + x * size, top + y * size) for x, y in half] + [(594 - x * size, top + y * size) for x, y in reversed(half)]

def _inside(x, y, poly):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: hit = not hit
    return hit

@lru_cache(None)
def _gap_stars():
    """(x, y, radius, night it goes out). Exactly nine go out on night 1 and thirty in all by night 2."""
    r = random.Random(401); shapes = {k: _gap_shape(k) for k in GAPSTAGE}; out = []; n = {1: 0, 2: 0}
    for _ in range(40000):
        x, y = r.uniform(20, CW - 20), r.uniform(60, WOODLINE - 12)
        k = next((s for s in shapes if _inside(x, y, shapes[s])), 9)
        if k in n and (n[k] >= {1: 9, 2: 21}[k] or y > WOODLINE - (45 if k == 1 else 18)): continue
        if k not in n and sum(q[3] not in n for q in out) >= 230: continue
        if any(math.hypot(x - q[0], y - q[1]) < (44 if k == 1 else 37 if k == 2 else 38) for q in out): continue
        out.append((x, y, 9 if k == 1 else r.choice((4, 5, 6)) if k < 9 else r.choice((3, 4, 5, 7)), k))
        if k in n: n[k] += 1
    return tuple(out)

def _star(c, x, y, s, t, k=1.0):
    tw = k * (.82 + .18 * math.sin(t * 2.3 + x))
    if tw <= .03: return
    glow(c, x, y, s * 5, (170, 200, 255), 150 * tw)
    ImageDraw.Draw(c).ellipse([x - s * tw, y - s * tw, x + s * tw, y + s * tw], fill=(240, 243, 255))

@lru_cache(None)
def _sheep():
    def f(p):
        for x in (62, 92, 150, 180): p.line([(x, 120), (x, 172)], (16, 16, 26), 12)
        for x, y, q in ((60, 85, 42), (100, 65, 46), (145, 70, 46), (180, 92, 40), (120, 105, 48)): p.oval((x - q, y - q, x + q, y + q), (172, 180, 200, 255))
        p.oval((196, 58, 250, 118), (24, 24, 36, 255)); p.poly([(200, 74), (178, 62), (206, 60)], (24, 24, 36, 255))
    return smooth((260, 180), f)

@lru_cache(None)
def _dog():
    def f(p):
        k = (14, 14, 22, 255)
        p.poly([(60, 210), (70, 120), (120, 70), (165, 90), (170, 210)], k); p.oval((105, 30, 175, 100), k)
        p.poly([(160, 50), (212, 72), (206, 90), (160, 92)], k); p.poly([(108, 48), (120, 8), (142, 40)], k)
        p.line([(66, 200), (26, 206), (12, 188)], k, 14)
    return rim(smooth((230, 220), f), AMBER, 5, 3, .8)

def _nightwood(cloudy=.12):
    """The background sky and the tree sprite that goes in front of the thing."""
    bg = sky(STARNIGHT, 403, cloudy)
    trees = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); d = ImageDraw.Draw(trees)
    _treeline(d, random.Random(405), WOODLINE + 150, (13, 24, 38, 255), 130, 185, 58)
    _treeline(d, random.Random(407), WOODLINE + 290, (7, 14, 24, 255), 200, 300, 92)
    d.rectangle([0, WOODLINE + 140, CW, CH], fill=(7, 14, 24, 255))
    return bg, trees

def stargap(a, rng):
    """Stars over the forest, some missing. night: 0-6, how much sky the dark shape covers (0 = every star is there);
    out: the newest stars go out during the shot; mark: rings where they were; shade: 0-1, how visible the shape is;
    trace: an amber line is drawn round the gap; grow: the shape swells from the night before; clouds: ordinary clouds
    drift over; eyes: two new stars open in the middle ("open": already there); blink: and shut; watch: Maren in front with her lantern, sheep around her; label."""
    night = a.get("night", 0); bg, trees = _nightwood(); stars = _gap_stars()
    puff = Image.fromarray((np.clip(noise(CW * 2, 520, 240, 9) * 1.7 - .55, 0, 1) * np.sin(np.linspace(0, math.pi, 520))[:, None] * 235).astype("uint8")).filter(ImageFilter.GaussianBlur(26))
    d = ImageDraw.Draw(trees); hill = [(0, 1420), (330, 1365), (740, 1360), (CW, 1410)]
    d.polygon(hill + [(CW, CH), (0, CH)], fill=(24, 40, 50, 255)); d.line(hill, fill=(62, 88, 104, 255), width=6)
    for x, y in ((130, 1500), (310, 1590), (1060, 1510), (930, 1630), (150, 1700)): put(trees, _sheep(), x, y)
    def draw(c, t, p):
        at = night
        if a.get("grow"): at = night - 1 + min(1, p * 1.25)
        if night and a.get("shade"):
            m = Image.new("L", (CW // 2, CH // 2), 0)
            ImageDraw.Draw(m).polygon([(x / 2, y / 2) for x, y in _gap_shape(max(1, at))], fill=int(255 * a["shade"]))
            c.paste((3, 4, 11), (0, 0), m.resize((CW, CH), Image.BILINEAR))
        d = ImageDraw.Draw(c); lost = 0
        shape = _gap_shape(max(1, at)) if a.get("grow") else None
        for i, (x, y, s, k) in enumerate(stars):
            gone = 0.0
            if shape: gone = float(_inside(x, y, shape))
            elif k < night or (k == night and not a.get("out")): gone = 1.0
            elif k == night: lost += 1; gone = min(1, max(0, (p - .06 - .055 * (lost % 9)) * 9))
            if gone < 1: _star(c, x, y, s, t, 1 - gone)
            if gone and a.get("mark") and k <= night:
                q = min(1, gone * 1.2); r = (24 if night == 1 else 14) + 26 * (1 - q)
                d.ellipse([x - r, y - r, x + r, y + r], outline=AMBER, width=7 if night == 1 else 4)
        if a.get("trace"):
            pts = [q for q in _gap_shape(night) if q[1] < WOODLINE + 60]; pts = pts[len(pts) // 2:] + pts[:len(pts) // 2]
            pts = pts[:max(2, int(len(pts) * min(1, p * 1.7)))]; d.line(pts, fill=AMBER, width=9, joint="curve")
        if a.get("clouds"):
            off = int(80 + t * 60); c.paste(Image.new("RGB", puff.size, (96, 112, 146)), (-off, 560), puff)
        if a.get("eyes"):
            o = 1 if a["eyes"] == "open" else min(1, max(0, (p - .12) * 5)); top = WOODLINE - GAPSTAGE[night][1]; ey = top + .25 * GAPSTAGE[night][0]
            if a.get("blink"): o = 1 - max(0, 1 - abs(p - .48) / .11)
            for x in (594 - 74, 594 + 74):
                glow(c, x, ey, 105, (190, 215, 255), 200 * o)
                if o > .04: d.ellipse([x - 19, ey - 19 * o, x + 19, ey + 19 * o], fill=(248, 250, 255))
                elif a.get("blink"): d.line([x - 19, ey, x + 19, ey], fill=(60, 74, 104), width=4)
        c.paste(trees, (0, 0), trees)
        if a.get("watch"): _ada(c, 594, 1500, 560, t)
        if a.get("label"): _tag(d, 594, 420, a["label"], 110)
    return Shot(bg, draw, "none", .12)

def flock(a, rng):
    """The hill pasture under the stars: Maren, her sheep, her dog. count: stars light up amber one by one with numbers;
    afraid: the sheep crowd against the near fence and the dog faces away from the woods; label."""
    bg, trees = _nightwood(); scared = a.get("afraid"); night = a.get("night", 0)
    for x, y, s, k in _gap_stars():
        if k > night: _star(bg, x, y, s, 0)
    if scared:
        m = Image.new("L", (CW, CH), 0); ImageDraw.Draw(m).polygon(_gap_shape(night), fill=45); bg.paste((3, 4, 11), (0, 0), m)
    bg.paste(trees, (0, 0), trees); d = ImageDraw.Draw(bg)
    d.polygon([(0, 1400), (300, 1350), (700, 1345), (CW, 1390), (CW, CH), (0, CH)], fill=(24, 40, 50))
    d.line([(0, 1400), (300, 1350), (700, 1345), (CW, 1390)], fill=(62, 88, 104), width=6)
    sh = _sheep(); spots = ([(150, 1560), (360, 1600), (830, 1590), (1040, 1550), (250, 1690), (480, 1710), (720, 1715), (960, 1690)] if scared
                            else [(150, 1470), (330, 1560), (1040, 1480), (900, 1590), (170, 1680)])
    picks = sorted((q for q in _gap_stars() if q[3] == 9 and 480 < q[1] < 900 and 150 < q[0] < 1040), key=lambda q: q[0])[::6][:7]
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        for i, (x, y) in enumerate(spots):
            q = sh if (i % 2 or scared) else sh.transpose(Image.FLIP_LEFT_RIGHT)
            put(c, q, x + (3 * math.sin(t * 9 + i * 2) if scared else 0), y + 2 * math.sin(t * 1.5 + i))
        if scared:
            glow(c, 594, 1560, 330, AMBER, 90); put(c, _dog().resize((276, 264), Image.LANCZOS), 594, 1545 + 2 * math.sin(t * 7))
            for x in range(-10, CW, 150): d.rectangle([x, 1720, x + 26, CH], fill=(30, 22, 24))
            for y in (1770, 1870): d.rectangle([0, y, CW, y + 24], fill=(44, 32, 32))
        else:
            _ada(c, 594, 1400, 470, t); put(c, _dog(), 800, 1550)
        if a.get("count"):
            for i, (x, y, s, _) in enumerate(picks):
                if p * 1.2 > i / len(picks):
                    d.ellipse([x - 24, y - 24, x + 24, y + 24], outline=AMBER, width=5)
                    d.text((x, y - 58), str(i + 1), font=font(56), fill=AMBER, anchor="mm", stroke_width=5, stroke_fill=INK)
        if a.get("label"): _tag(d, 594, 420, a["label"], 110)
    return Shot(bg, draw, "none", .12)

def starpage(a, rng):
    """Her drawing of that same sky: ink dots are stars, empty rings are missing ones. night: 0-6 as in stargap;
    line: a line is drawn round the gap (done: already there); held: she holds it up against the real sky; label."""
    night = a.get("night", 1); held = a.get("held"); shape = [q for q in _gap_shape(max(1, night)) if q[1] < WOODLINE]
    shape = shape[len(shape) // 2:] + shape[:len(shape) // 2]
    K = .78; W0, H0 = 960, 920; pt = lambda x, y: (W0 / 2 + (x - 594) * K, 50 + (y - 300) * K)
    def page(p):
        p.poly([(6, 14), (W0 - 12, 4), (W0 - 4, H0 - 10), (14, H0 - 2)], (222, 208, 172, 255))
        p.poly([(W0 - 90, H0 - 8), (W0 - 4, H0 - 90), (W0 - 84, H0 - 82)], (188, 170, 132, 255))
        for x, y, s, k in _gap_stars():
            x, y = pt(x, y)
            if not (40 < x < W0 - 40 and 40 < y < H0 - 40): continue
            if k <= night: p.oval((x - 10, y - 10, x + 10, y + 10), None, (150, 52, 40), 3)
            else: p.oval((x - s * 1.2, y - s * 1.2, x + s * 1.2, y + s * 1.2), (46, 38, 44, 255))
        r = random.Random(411); x = 40
        while x < W0 - 70:                                  # ink trees along the bottom
            h = r.randint(90, 150); y = pt(0, WOODLINE)[1] + 92
            p.line([(x, y), (x + 24, y - h), (x + 48, y)], (46, 38, 44), 6); x += 44
    sheet = smooth((W0, H0), page)
    if held: bg, trees = _nightwood(); bg.paste(trees, (0, 0), trees)
    else: bg = _room(413, (44, 32, 28))
    for q in (_gap_stars() if held else ()): 
        if q[3] > night: _star(bg, q[0], q[1], q[2], 0)
    hand = smooth((200, 260), lambda p: (p.line([(100, 260), (100, 130)], (24, 26, 40), 96), p.oval((48, 50, 152, 160), (176, 122, 92, 255)), p.oval((70, 10, 116, 110), (190, 134, 100, 255))))
    def draw(c, t, p):
        im = sheet.copy(); d = ImageDraw.Draw(im); pts = [pt(x, y) for x, y in shape]
        if a.get("line") or a.get("done"):
            n = len(pts) if a.get("done") else max(2, int(len(pts) * min(1, p * 1.5)))
            if a.get("done"):
                f = Image.new("L", im.size, 0); ImageDraw.Draw(f).polygon(pts, fill=95); im.paste((40, 26, 30, 255), (0, 0), f)
            d.line(pts[:n], fill=(150, 40, 30, 255), width=11, joint="curve")
            if n < len(pts):
                x, y = pts[n - 1]; d.line([(x, y), (x + 78, y - 150)], fill=(70, 44, 32, 255), width=20); d.line([(x, y), (x + 14, y - 27)], fill=(24, 20, 24, 255), width=14)
        y = 930 + (5 * math.sin(t * 1.4) if held else 0); glow(c, 594, 1300, 760, AMBER, 70)
        put(c, im, 594, y, 0 if held else 1.6)
        if held:
            for x in (150, 1038): put(c, hand, x, y + 440)
        else: candle(c, 1090, 1370, t)
        if a.get("label"): _tag(ImageDraw.Draw(c), 594, 400, a["label"], 110)
    return Shot(bg, draw, "dust", .05)

# --- the green Sahara (what if the desert turned green again) ---
SAND, GRASS, OCHRE = (206, 150, 88), (88, 122, 62), (112, 40, 24)

def _curve(pts, n=8):
    """A smooth closed outline through a few points (Catmull-Rom)."""
    out, m = [], len(pts)
    for i in range(m):
        a, b, c, e = (pts[(i + k) % m] for k in (-1, 0, 1, 2))
        for j in range(n):
            u = j / n
            out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - e[k]) * u * u
                                   + (3 * b[k] - a[k] - 3 * c[k] + e[k]) * u ** 3) for k in (0, 1)))
    return out

@lru_cache(None)
def _beast(kind, col=OCHRE):
    """Animal silhouettes facing left: hippo, giraffe, elephant, cow. All drawn on a 640x560 sheet, feet at y 540."""
    def f(p):
        k = col + (255,)
        leg = lambda x, y, w, lean=0: p.poly([(x - w / 2, y), (x + w / 2, y), (x + w / 2 + lean, 540), (x - w / 2 + lean, 540)], k)
        if kind == "hippo":
            for x in (262, 330, 500, 556): leg(x, 420, 56)
            p.poly(_curve([(600, 330), (560, 235), (440, 200), (310, 214), (232, 222), (170, 238), (112, 290), (52, 320), (34, 370),
                           (62, 412), (130, 418), (190, 408), (240, 440), (330, 476), (450, 482), (560, 460), (604, 400)]), k)
            p.oval((196, 188, 234, 236), k); p.oval((150, 222, 186, 252), k); p.oval((46, 300, 82, 334), k)
            p.line([(600, 330), (622, 390)], k, 14)
        elif kind == "giraffe":
            for x, q in ((250, -8), (290, 6), (410, -4), (446, 10)): leg(x, 330, 22, q)
            p.poly(_curve([(452, 300), (420, 262), (330, 240), (268, 190), (214, 60), (190, 34), (176, 60), (206, 150), (232, 260), (244, 340), (330, 366), (430, 362)]), k)
            p.poly(_curve([(214, 34), (170, 28), (110, 62), (112, 82), (160, 84), (208, 76)]), k)
            p.line([(196, 34), (192, 6)], k, 9); p.line([(210, 36), (210, 10)], k, 9); p.line([(450, 296), (474, 390)], k, 9)
        elif kind == "elephant":
            for x in (258, 330, 470, 536): leg(x, 390, 58)
            p.poly(_curve([(576, 330), (556, 200), (440, 140), (320, 150), (230, 120), (150, 150), (112, 230), (92, 340), (84, 450), (104, 500),
                           (124, 470), (128, 380), (160, 320), (220, 330), (260, 420), (400, 440), (550, 430)]), k)
            p.line([(150, 300), (92, 330), (54, 312)], (226, 206, 170), 13); p.line([(574, 280), (600, 380)], k, 10)
            p.line(_curve([(236, 170), (300, 190), (312, 270), (262, 318), (228, 260)])[:34], tuple(int(v * .6) for v in col), 8)
        else:
            for x in (270, 312, 470, 508): leg(x, 390, 24)
            p.poly(_curve([(540, 320), (520, 266), (400, 262), (290, 250), (210, 226), (150, 250), (120, 302), (150, 318), (214, 310), (262, 390), (400, 420), (520, 404)]), k)
            p.line(_curve([(206, 230), (170, 190), (176, 130), (214, 104), (190, 150), (196, 196)])[:26], k, 11); p.line([(538, 300), (556, 420)], k, 9)
    return smooth((640, 560), f)

def _fit(im, w, flip=False):
    im = im.resize((int(w), int(im.height * w / im.width)), Image.LANCZOS)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im

@lru_cache(None)
def _artist(col=OCHRE):
    """A thin rock-art figure with a stick."""
    return smooth((200, 340), lambda p: (p.oval((78, 10, 122, 62), col + (255,)), p.line([(100, 50), (104, 190)], col, 30), p.line([(104, 185), (66, 330)], col, 17),
                  p.line([(104, 185), (146, 330)], col, 17), p.line([(100, 90), (40, 140), (30, 70)], col, 13), p.line([(102, 90), (160, 130)], col, 13), p.line([(26, 20), (36, 250)], col, 7)))

def rockart(a, rng):
    """A sandstone wall with ochre drawings (our own drawing, not a copy of a real panel). focus: hippo (one big one) or
    herd (elephant, giraffe, hippo, people, cattle); draw: the picture appears stroke by stroke, left to right;
    sand: drifts climb the wall; hand: a hand beside it; label."""
    bg = sky(((0, (92, 58, 40)), (.3, (176, 112, 70)), (.62, (214, 148, 92)), (1, (92, 56, 40))), 501, .3); d = ImageDraw.Draw(bg); r = random.Random(503)
    for k in range(8):                                             # rock layers
        y = 150 + k * 215; pts = [(x, y + 24 * math.sin(x / 210 + k * 2) + r.randint(-7, 7)) for x in range(0, CW + 60, 60)]
        d.line(pts, fill=(136, 84, 54), width=7, joint="curve"); d.line([(x, yy + 9) for x, yy in pts], fill=(226, 168, 112), width=4)
    for _ in range(16):
        x, y = r.choice([r.randint(0, 170), r.randint(1010, CW)]), r.randint(200, 1500); d.line([(x, y), (x + r.randint(-30, 30), y + 70), (x + r.randint(-50, 50), y + 150)], fill=(112, 68, 46), width=6)
    art = layer()
    if a.get("focus", "hippo") == "hippo": put(art, _fit(_beast("hippo"), 860), 604, 1000)
    else:
        for kind, w, x, y, fl in (("elephant", 520, 330, 800, 0), ("giraffe", 640, 850, 800, 0), ("hippo", 400, 780, 1210, 0), ("cow", 330, 250, 1200, 1)): put(art, _fit(_beast(kind), w, fl), x, y)
        for x, y in ((470, 1170), (560, 1200)): put(art, _artist(), x, y)
    worn = np.clip((noise(CW, CH, 46, 505) * .6 + noise(CW, CH, 5, 507) * .4 - .24) * 4.2, .12, 1) * .95      # flaked paint
    alpha = np.asarray(art.getchannel("A"), float) * worn; art.putalpha(Image.fromarray(alpha.astype("uint8")))
    if not a.get("draw"): bg.paste(art, (0, 0), art)
    palm = smooth((330, 420), lambda p: (p.poly(_curve([(90, 240), (240, 230), (262, 330), (220, 420), (120, 420), (80, 330)]), (74, 44, 34, 255)),
                  [p.line([(x0, 270), (x1, y1)], (74, 44, 34), 38) for x0, x1, y1 in ((110, 78, 110), (150, 140, 70), (190, 200, 84), (226, 262, 130))], p.line([(92, 330), (24, 240)], (74, 44, 34), 40)))
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        if a.get("draw"):
            m = Image.new("L", c.size, 0); e = 120 + 1050 * min(1, p * 1.3)
            ImageDraw.Draw(m).rectangle([0, 0, e, CH], fill=255); c.paste(art, (0, 0), ImageChops.multiply(m.filter(ImageFilter.GaussianBlur(26)), art.getchannel("A")))
            if p < .8: put(c, palm, e + 40, 1080 + 60 * math.sin(p * 30), -14)
        if a.get("hand"): put(c, palm, 960, 1290 - 60 * min(1, p * 2), -10)
        glow(c, 600, 940, 800, (255, 206, 130), 70 + 6 * math.sin(t * 5))
        lift = 330 * min(1, p * 1.1) if a.get("sand") else 0
        for k, col in enumerate(((184, 130, 76), (206, 152, 92))):
            d.polygon([(x, 1610 + 110 * k - lift * (1 - .3 * k) + 40 * math.sin(x / 260 + k * 2)) for x in range(0, CW + 40, 40)] + [(CW, CH), (0, CH)], fill=col)
        if a.get("label") and p > .05: _tag(d, 594, 470, a["label"], 110)
    return Shot(bg, draw, "dust", .05)

def _acacia(d, x, y, k, dark=(40, 52, 32), leaf=(66, 96, 48)):
    d.line([(x, y), (x - 6 * k, y - 110 * k)], fill=dark, width=int(16 * k))
    for q in (-70, -20, 40, 80): d.line([(x - 6 * k, y - 90 * k), (x + q * k, y - 172 * k)], fill=dark, width=max(2, int(8 * k)))
    for q, h, w in ((-70, 176, 80), (10, 200, 110), (84, 178, 74)): d.ellipse([x + (q - w) * k, y - (h + 26) * k, x + (q + w) * k, y - (h - 24) * k], fill=leaf)

def _desert(green):
    """The same plain, twice: dunes, or grass with a big lake."""
    bg = sky(((0, (44, 92, 140)), (.36, (150, 184, 184)), (.47, (236, 210, 158)), (1, (60, 80, 50))) if green else
             ((0, (70, 74, 112)), (.34, (206, 146, 108)), (.47, (248, 200, 134)), (1, (120, 78, 50))), 511, .16)
    d = ImageDraw.Draw(bg); glow(bg, 900, 800, 420, (255, 224, 160), 190); d.ellipse([846, 746, 954, 854], fill=(255, 240, 200))
    d.polygon([(0, 960), (120, 900), (210, 780), (330, 770), (380, 880), (520, 930), (700, 970), (CW, 985), (CW, 1300), (0, 1300)], fill=(92, 98, 84) if green else (160, 104, 74))
    ground = sky(((0, (132, 156, 84)), (.4, (86, 122, 58)), (1, (38, 62, 36))) if green else ((0, (232, 176, 108)), (.4, (206, 148, 86)), (1, (120, 76, 46))), 513, .14, (CW, CH - 980)); bg.paste(ground, (0, 980))
    r = random.Random(515)
    if green:
        d.ellipse([-120, 1090, 1010, 1400], fill=(150, 160, 96)); d.ellipse([-100, 1098, 990, 1388], fill=(58, 122, 144)); d.ellipse([40, 1110, 800, 1220], fill=(120, 172, 178))
        for x, y, k in ((90, 1050, .7), (420, 1030, .5), (640, 1034, .55), (1090, 1160, 1.5)): _acacia(d, x, y, k)
        for _ in range(420):
            x, y = r.randint(0, CW), r.randint(1400, CH); h = 20 + (y - 1380) * .1; d.line([(x, y), (x + r.randint(-12, 12), y - h)], fill=r.choice([(116, 150, 70), (60, 92, 46), (150, 160, 84)]), width=5)
    else:
        for k, (y, col) in enumerate(((1090, (222, 164, 98)), (1240, (206, 146, 84)), (1440, (184, 126, 72)), (1680, (150, 98, 58)))):
            f = lambda x: y + 60 * math.sin(x / (230 + 40 * k) + k * 1.9) + 24 * math.sin(x / 90 + k)
            top = [(x, f(x)) for x in range(0, CW + 30, 30)]; d.polygon(top + [(CW, CH), (0, CH)], fill=col); d.line(top, fill=tuple(min(255, v + 34) for v in col), width=7, joint="curve")
            for j in range(1, 5): d.line([(x, yy + 26 * j + 5 * math.sin(x / 24 + j)) for x, yy in top[::1]], fill=tuple(int(v * .92) for v in col), width=4)
    return bg

def sahara(a, rng):
    """One plain in the Sahara. state: dry (default), green, greening or drying (one fades into the other as the shot runs).
    animals: hippos in the lake, giraffe and elephant; people: a camp with cattle; empty: the same camp, cold and left behind;
    walkers: a line of people leaving; label."""
    st = a.get("state", "dry"); dry, wet = (None if st == "green" else _desert(False)), (None if st == "dry" else _desert(True)); mix = st in ("greening", "drying")
    dark = (34, 34, 30); hut = smooth((300, 220), lambda p: (p.poly(_curve([(20, 214), (50, 90), (150, 24), (250, 90), (280, 214), (150, 222)]), (92, 70, 48, 255)),
                                                              [p.line([(150, 24), (x, 214)], (64, 46, 34), 6) for x in (60, 105, 195, 240)], p.poly([(118, 216), (128, 130), (172, 130), (182, 216)], (26, 20, 20, 255))))
    ribs = smooth((300, 220), lambda p: ([p.line(_curve([(x0, 214), (x0 + (150 - x0) * .35, 100), (150, 30), (150, 30)])[:20], (74, 50, 38), 11) for x0 in (24, 84, 216, 276)], p.line([(60, 120), (240, 120)], (74, 50, 38), 8)))
    folk = [rim(_artist(dark), (255, 226, 160), -5, 3, .8)]; folk.append(_fit(folk[0], 170, True))
    def draw(c, t, p):
        if mix:
            q = min(1, max(0, (p - .1) * 1.4)); c.paste(wet if st == "greening" else dry, (0, 0), Image.new("L", c.size, int(255 * q)))
        green = {"dry": 0, "green": 1}.get(st, (q if st == "greening" else 1 - q) if mix else 0); d = ImageDraw.Draw(c)
        if green > .6:
            for k in range(9): y = 1130 + k * 27; x = (k * 173 + t * 26) % 760 + 60; d.line([(x, y), (x + 90 + 5 * k, y)], fill=(176, 212, 206), width=4)
        if a.get("animals"):
            for kind, w, x, y, fl in (("giraffe", 520, 960, 1190, 0), ("elephant", 330, 760, 1010, 0)): put(c, _fit(_beast(kind, dark), w, fl), x + 14 * p, y + 3 * math.sin(t * 2 + x))
            for x, y, w in ((270, 1200, 300), (560, 1290, 400)):         # only the back and head show
                h = _fit(_beast("hippo", dark), w); h = h.crop((0, 0, h.width, int(h.height * .7))); yy = y + 5 * math.sin(t * 1.4 + x); put(c, h, x - 20 * p, yy)
                d.line([(x - w * .6, yy + h.height / 2), (x + w * .6, yy + h.height / 2)], fill=(176, 212, 206), width=7)
        if a.get("people"):
            for x, y in ((960, 1330), (1110, 1390)): put(c, hut, x, y)
            put(c, folk[0], 640, 1360 + 2 * math.sin(t * 2)); put(c, folk[1], 770, 1380); glow(c, 850, 1480, 130, (255, 170, 80), 190 + 40 * math.sin(t * 11))
            for x, y, w in ((210, 1420, 380), (430, 1480, 420)): put(c, _fit(_beast("cow", (64, 40, 30)), w, True), x + 10 * p, y)
        if a.get("empty"):
            put(c, ribs.resize((480, 352), Image.LANCZOS), 760, 1190); put(c, ribs, 360, 1130)
            for k in range(7): an = k * .9; d.ellipse([500 + 74 * math.cos(an) - 22, 1420 + 26 * math.sin(an) - 15, 500 + 74 * math.cos(an) + 22, 1420 + 26 * math.sin(an) + 15], fill=(86, 66, 54))
            for k in range(26): x, y = (k * 131 + t * 420) % (CW + 200) - 100, 1080 + (k * 67) % 480; d.line([(x, y), (x + 90, y - 6)], fill=(240, 200, 140), width=3)
        if a.get("walkers"):
            for k in range(6): put(c, _artist((44, 28, 26)).resize((130 - 9 * k, 221 - 15 * k), Image.LANCZOS), 300 + 120 * k + 50 * p, 1240 - 22 * k + 4 * abs(math.sin(t * 5 + k)))
        if a.get("label") and p > .05: _tag(d, 594, 500, a["label"], 110)
    return Shot(wet if st in ("green", "drying") else dry, draw, "dust", .05)

_AFRICA = [(300, 560), (400, 520), (520, 500), (610, 512), (622, 560), (700, 590), (760, 566), (860, 580), (905, 590), (930, 660), (985, 770), (1040, 870), (1120, 876),
           (1080, 960), (980, 1070), (930, 1170), (950, 1290), (880, 1390), (850, 1480), (770, 1600), (680, 1660), (610, 1640), (590, 1540), (550, 1400), (580, 1270),
           (530, 1160), (510, 1060), (440, 1030), (330, 1060), (240, 1020), (170, 930), (150, 850), (170, 760), (220, 660)]
_SAHARA = [(230, 660), (300, 590), (420, 570), (610, 600), (700, 640), (880, 630), (915, 700), (960, 790), (860, 850), (700, 840), (520, 860), (350, 850), (180, 830), (190, 740)]

def africamap(a, rng):
    """Map of Africa with the Sahara marked. green: 0-1 how green it is; to: it changes to this; lakes: big lakes shown;
    rain: the rain belt climbs north into it; count: it flips green and dry again and again while a counter runs to this
    number; ring: an amber outline; label. Shapes are simplified and lakes are not to scale."""
    bg = sky(((0, (30, 62, 84)), (1, (16, 36, 54))), 521, .2); d = ImageDraw.Draw(bg)
    for k in range(9): d.line([(0, 200 + k * 220), (CW, 200 + k * 220)], fill=(44, 82, 102), width=3); d.line([(60 + k * 140, 0), (60 + k * 140, CH)], fill=(44, 82, 102), width=3)
    land, zone = _curve(_AFRICA, 5), _curve(_SAHARA, 6)
    m = Image.new("L", bg.size, 0); ImageDraw.Draw(m).polygon(land, fill=255); tex = sky(((0, (128, 118, 72)), (.5, (96, 116, 62)), (1, (120, 112, 70))), 523, .2); bg.paste(tex, (0, 0), m)
    d.line(land + land[:2], fill=(232, 214, 170), width=7, joint="curve")
    z = Image.new("L", bg.size, 0); ImageDraw.Draw(z).polygon(zone, fill=255); soft = ImageChops.multiply(z.filter(ImageFilter.GaussianBlur(14)), m)
    sandy, lush = sky(((0, (226, 172, 104)), (1, (206, 148, 84))), 525, .2), sky(((0, (78, 136, 62)), (1, (62, 118, 52))), 527, .3)
    ld = ImageDraw.Draw(lush)
    for x, y, w, h in ((640, 790, 74, 40), (420, 720, 40, 22), (300, 780, 30, 18), (790, 720, 34, 20), (540, 650, 26, 15)): ld.ellipse([x - w, y - h, x + w, y + h], fill=(64, 150, 190), outline=(190, 226, 232), width=5)
    g0, g1 = a.get("green", 0), a.get("to", a.get("green", 0)); total = a.get("count")
    def draw(c, t, p):
        q = min(1, p * 1.25); g = g0 + (g1 - g0) * q
        if total: g = .5 - .5 * math.cos(p * 7 * 2 * math.pi)
        c.paste(Image.blend(sandy, lush, g), (0, 0), soft); d = ImageDraw.Draw(c)
        if a.get("rain"):
            y0 = 1050 - 330 * q
            for k in range(34):
                x = 200 + (k * 113) % 720; y = y0 - 70 + (k * 47 + t * 260) % 230; d.line([(x, y), (x - 10, y + 44)], fill=(160, 214, 240), width=7)
            for x in (330, 594, 858): d.line([(x, 1170), (x, y0 + 150)], fill=AMBER, width=13); d.polygon([(x, y0 + 100), (x - 34, y0 + 156), (x + 34, y0 + 156)], fill=AMBER)
        if a.get("ring"): d.line(zone + zone[:2], fill=AMBER, width=10, joint="curve")
        if total: _tag(d, 594, 420, f"{int(total * min(1, p * 1.2))}+ TIMES", 130)
        elif a.get("label") and p > .05: _tag(d, 594, 420, a["label"], 110)
        elif a.get("name", True): _tag(d, 594, 420, "SAHARA", 110, fill=(255, 244, 220))
    return Shot(bg, draw, "dust")

def wobble(a, rng):
    """Earth leaning like a spinning top: its axis slowly draws a circle. label: words at top (one trip round)."""
    bg = sky(((0, (3, 3, 12)), (.6, (18, 14, 40)), (1, (4, 4, 14))), 531, .4); d = ImageDraw.Draw(bg)
    for _ in range(320): x, y, s = rng.randrange(CW), rng.randrange(CH), rng.choice([1, 2, 2, 3, 5]); d.ellipse([x, y, x + s, y + s], fill=(232, 234, 255))
    def art(p):
        p.oval((8, 8, 552, 552), (40, 92, 140, 255)); s = .5
        p.poly([(280 + (x - 594) * .42, 262 + (y - 900) * .36) for x, y in _curve(_AFRICA, 4)], (104, 126, 70, 255)); p.poly([(280 + (x - 594) * .42, 262 + (y - 900) * .36) for x, y in _curve(_SAHARA, 4)], (222, 170, 104, 255))
        p.poly(_curve([(150, 90), (240, 40), (360, 44), (440, 100), (330, 110), (230, 116)]), (96, 118, 88, 255))
    g = smooth((560, 560), art); yy, xx = np.mgrid[0:560, 0:560] / 560; sh = Image.fromarray((np.clip((xx * .8 + yy * .5 - .6) * 2, 0, .75) * 255).astype("uint8"))
    g.paste(Image.new("RGB", g.size, (4, 6, 14)), (0, 0), ImageChops.multiply(sh, g.getchannel("A"))); g = rim(g, (170, 220, 255), -8, -7)
    G = (594, 1040)
    def draw(c, t, p):
        an = -2.4 + p * 5.6; dx, dy = 190 * math.cos(an), 52 * math.sin(an); top = (G[0] + dx, G[1] - 440 + dy); d = ImageDraw.Draw(c)
        d.ellipse([G[0] - 190, G[1] - 492, G[0] + 190, G[1] - 388], outline=(120, 110, 100), width=5)
        d.line([(G[0] + 190 * math.cos(-2.4 + 5.6 * p * k / 40), G[1] - 440 + 52 * math.sin(-2.4 + 5.6 * p * k / 40)) for k in range(41)], fill=AMBER, width=12, joint="curve")
        d.line([top, (2 * G[0] - top[0], 2 * G[1] - top[1])], fill=(236, 226, 206), width=13)
        put(c, g, G[0], G[1], -math.degrees(math.atan2(dx, 440))); glow(c, top[0], top[1], 70, AMBER, 230); d.line([top, (G[0] + dx * .62, G[1] - 440 * .62 + dy * .62)], fill=(236, 226, 206), width=13)
        if a.get("label") and p > .05: _tag(d, 594, 430, a["label"], 110)
    return Shot(bg, draw, "dust")

def lakeroad(a, rng):
    """Imagined, near future: a desert highway that runs straight into a new lake. eyes: something surfaces and looks; label."""
    bg = _desert(True); d = ImageDraw.Draw(bg); d.rectangle([0, 1000, CW, 1330], fill=(52, 112, 136)); d.rectangle([0, 1000, CW, 1040], fill=(130, 178, 180))
    for x, y, k in ((90, 1010, .6), (1080, 1012, .7)): _acacia(d, x, y, k)
    d.polygon([(0, 1330), (CW, 1330), (CW, CH), (0, CH)], fill=(196, 152, 92)); d.polygon([(470, 1250), (718, 1250), (1100, CH), (88, CH)], fill=(54, 54, 62))
    d.polygon([(440, 1215), (748, 1215), (764, 1290), (424, 1290)], fill=(50, 94, 114))
    for y, h, w in ((1320, 40, 7), (1420, 60, 11), (1560, 90, 16), (1750, 130, 24)): d.polygon([(594 - w, y), (594 + w, y), (594 + w * 1.4, y + h), (594 - w * 1.4, y + h)], fill=(240, 214, 130))
    r = random.Random(541)
    for _ in range(170):
        x, y = r.choice([r.randint(0, 300), r.randint(900, CW)]), r.randint(1340, 1760); d.line([(x, y), (x + r.randint(-14, 14), y - r.randint(30, 80))], fill=r.choice([(96, 134, 62), (62, 98, 48)]), width=6)
    d.line([(960, 1500), (960, 1170)], fill=(70, 72, 80), width=18); d.polygon([(960, 1010), (1062, 1186), (858, 1186)], fill=(188, 44, 32)); d.polygon([(960, 1054), (1026, 1168), (894, 1168)], fill=(244, 236, 214))
    put(bg, _fit(_beast("hippo", (22, 22, 26)), 96), 960, 1118)
    head = smooth((420, 190), lambda p: (p.poly(_curve([(20, 170), (50, 96), (120, 74), (210, 68), (300, 74), (370, 96), (400, 170), (210, 196)]), (58, 48, 50, 255)),
                  [p.oval((x - 26, 40, x + 26, 92), (58, 48, 50, 255)) for x in (118, 302)], [p.oval((x - 17, 58, x + 17, 112), (80, 62, 60, 255)) for x in (62, 358)], [p.oval((x - 14, 104, x + 14, 126), (26, 20, 24, 255)) for x in (176, 244)]))
    def draw(c, t, p):
        d = ImageDraw.Draw(c)
        for k in range(13): x = (k * 197 + t * 30) % (CW + 160) - 80; y = 1050 + (k * 43) % 220; d.line([(x, y), (x + 100, y)], fill=(150, 196, 200), width=4)
        if a.get("eyes"):
            up = min(1, max(0, (p - .1) * 3)); h = int(190 * up)
            if h > 4:
                put(c, head.crop((0, 0, 420, h)), 594, 1200 - h / 2 + 4 * math.sin(t * 2))
                if up == 1 and not .55 < p < .62:
                    for x in (502, 686): d.ellipse([x - 13, 1062 + 4 * math.sin(t * 2), x + 13, 1088 + 4 * math.sin(t * 2)], fill=AMBER)
            for k in (0, 1): w = 230 + 90 * ((t * .5 + k * .5) % 1); d.ellipse([594 - w, 1200 - w * .13, 594 + w, 1200 + w * .13], outline=(176, 212, 210), width=5)
        if a.get("label") and p > .05: _tag(d, 594, 500, a["label"], 110)
    return Shot(bg, draw, "dust", .05)

SCENES = {f.__name__: f for f in (sea, fogship, deck, family, vanish, cabin, pantry, hold, davits, pump,
                                  logbook, chart, lifeboat, narrator, theories, forest, house, space,
                                  lighthouse, lamproom, keepers, quarters, slate, landing,
                                  ringsky, ringworld, craters, echo, window,
                                  settlement, carving, coastmap,
                                  saltbasin, medmap, breach, gorge, shoreline,
                                  harborchart, harbor, isle, mapdesk,
                                  taiga, poles, fallmap, bog,
                                  telegraph, aurora, sunspots, orbitmap, citynight, modernthing,
                                  snowdoor, snowfield, bootprint, bolted, firewindow, snowwood,
                                  common, nightsigns, council, sootwater, blazingstar, treerings, smokemap,
                                  moonout, tidewall, hatchlings, nightlife, eclipse, leaning, climates,
                                  mooncrash, moondrift, lunarmirror,
                                  schooner, galley, lightship, noanchor, messcabin, bottlenote, shoalmap,
                                  casefiles, suspects,
                                  stargap, flock, starpage,
                                  rockart, sahara, africamap, wobble, lakeroad)}
