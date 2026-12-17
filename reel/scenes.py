"""Shot library. scene(args, rng) -> Shot(background, draw(canvas, t, progress), particles, fog)."""
import math, random
from dataclasses import dataclass
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter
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

SCENES = {f.__name__: f for f in (sea, fogship, deck, family, vanish, cabin, pantry, hold, davits, pump,
                                  logbook, chart, lifeboat, narrator, theories, forest, house, space)}
