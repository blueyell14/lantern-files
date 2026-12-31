"""Frames + narration -> finished video. python finish.py <frames dir> <vo.wav> <out.mp4> [still frame numbers]"""
import sys, os, json, math, subprocess; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter
HERE = Path(__file__).resolve().parent; REPO = Path(os.environ.get('REPO', HERE.parent)); sys.path.insert(0, str(REPO))
import render as R
from reel import audio as A
from reel.art import font, AMBER, INK
W, H, FPS = 1080, 1920, 30
TL = json.load(open(HERE/'tl.json')); WORDS = [tuple(w) for w in TL['words']]; GROUPS = R.group_words(WORDS); N = int(TL['dur']*FPS)
T0 = next(w[0] for w in WORDS if w[2].lower().startswith('back') and w[4] == 1)+.1; T1 = 8.05
HOOK = "NOBODY\nKNOWS WHY"
VIG = None
def ease(x): x = min(1, max(0, x)); return x*x*(3-2*x)
def grade(im, f):
    global VIG
    a = np.asarray(im.resize((W, H), Image.LANCZOS), 'f')/255
    s = im.resize((W//4, H//4), Image.BILINEAR); b = np.asarray(s, 'f')/255; l = b.max(2, keepdims=True); b = b*np.clip((l-.62)/.38, 0, 1)
    g = sum(k*np.asarray(Image.fromarray((b*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BILINEAR), 'f')/255 for r, k in ((4, .30), (16, .30), (46, .35)))
    a = 1-(1-np.clip(a, 0, 1))*(1-np.clip(g*np.array([1, .86, .66]), 0, 1))
    a = np.power(np.clip(a, 0, 1), .86)                                        # lift the shadows for phones
    lum = a.mean(2, keepdims=True); a = np.clip(lum+(a-lum)*1.10, 0, 1)
    if VIG is None:
        y, x = np.mgrid[0:H, 0:W]; r = np.sqrt(((x-W/2)/(W*.80))**2+((y-H*.46)/(H*.68))**2); VIG = np.clip(1.06-.42*r**2.4, .45, 1)[..., None].astype('f')
    rng = np.random.default_rng(f); a = a*VIG+rng.normal(0, .010, (H, W, 1)).astype('f')
    return Image.fromarray((np.clip(a, 0, 1)*255).astype('uint8'))
def phone(im, t):
    """the viewer's own phone, filming the lighthouse today; it slides away when the trip starts"""
    out = ease((t-T0+.15)/.6)
    if out >= 1: return
    lay = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(lay); q = int(255*(1-out)); m = 70-out*60; c = (255, 255, 255, int(q*.9)); L = 92
    for x, y, sx, sy in ((m, 330-out*90, 1, 1), (W-m, 330-out*90, -1, 1), (m, 1545+out*90, 1, -1), (W-m, 1545+out*90, -1, -1)):
        d.line([(x+sx*L, y), (x, y), (x, y+sy*L)], fill=c, width=7, joint='curve')
    s = int(t); d.rounded_rectangle([W/2-112, 292, W/2+112, 352], 14, fill=(214, 38, 32, q)); d.text((W/2, 322), f"00:00:{s+4:02}", font=font(40), fill=(255, 255, 255, q), anchor='mm')
    if t % 1 < .6: d.ellipse([W/2-166, 308, W/2-138, 336], fill=(240, 50, 40, q))
    d.text((m+26, 1500+out*90), "TODAY", font=font(46), fill=(255, 255, 255, q), anchor='lm', stroke_width=3, stroke_fill=(5, 8, 15, q))
    x = W-m-120; y = 1500+out*90; d.rounded_rectangle([x, y-17, x+72, y+17], 8, outline=c, width=5); d.rounded_rectangle([x+9, y-8, x+44, y+8], 3, fill=c); d.rectangle([x+75, y-7, x+81, y+7], fill=c)
    im.paste(lay, (0, 0), lay)
def year(im, t):
    a, b = T0+.12, T1+1.5
    if not a < t < b: return
    u = ease((t-a)/(T1-.35-a)); y = round(2026-126*u); q = min(1, (t-a)/.2, (b-t)/.3); k = 1+.16*max(0, 1-abs(t-(T1-.35))/.14)*(t >= T1-.49)
    lay = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(lay); d.text((W/2, 520), str(y), font=font(int(250*k)), fill=(*(AMBER if y == 1900 else (255, 255, 255)), int(255*q)), anchor='mm', stroke_width=13, stroke_fill=(*INK[:3], int(255*q))); im.paste(lay, (0, 0), lay)
STATS = {'max_caption': 0}
def frame(a):
    src, f = a; t = f/FPS; p = f'{src}/{f:05}.png'; im = grade(Image.open(p).convert('RGB'), f); d = ImageDraw.Draw(im); phone(im, t); year(im, t)
    d.text((W/2, 225), "THE LANTERN FILES", font=font(36), fill=(235, 205, 160), anchor='mm', stroke_width=3, stroke_fill=INK)
    if t < 2.35:
        for i, s in enumerate(HOOK.split('\n')):
            k = 1+.10*max(0, 1-(t-.0)/.15) if f else 1; d.text((W/2, 560+i*150), s, font=font(int(140*k)), fill=AMBER if i else 'white', anchor='mm', stroke_width=11, stroke_fill=INK)
    live = [g for j, g in enumerate(GROUPS) if g[0][0]-.05 <= t < min(g[-1][1]+.45, GROUPS[j+1][0][0]-.05 if j+1 < len(GROUPS) else 1e9)]
    if live: R.draw_caption(im, live[0], t, STATS)
    return im.tobytes()
def audio(vo, path):
    v, sr = sf.read(vo, dtype='float32'); tot = len(v)/sr
    beds = [(0, 8.05, 'wind'), (8.05, 13.07, 'sea'), (13.07, 24.66, 'interior'), (24.66, 32.98, 'sea'), (32.98, tot, 'interior')]
    cues = [(T0+.25, 'bell', 1), (13.15, 'creak', 2)]; wave = next(w[1] for w in WORDS if w[2].lower().startswith('wave')); hush = [(wave+.05, 30.55), (tot-1.2, tot-.05)]
    st = A.mix(v, beds, cues, hush, tot, A.EXPRESSIVE); m, red = A.master(st, ceiling=-2.6); sf.write(path, m, A.SR, subtype='PCM_24'); return A.analyse(st, m, [c[0] for c in cues])
if __name__ == '__main__':
    src, vo, out = sys.argv[1:4]
    if len(sys.argv) > 4:
        for f in map(int, sys.argv[4].split(',')): Image.frombytes('RGB', (W, H), frame((src, f))).save(f'{out}_{f}.png')
        sys.exit()
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in audio(vo, out+'.wav').items()})
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-i', out+'.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-g', '60', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as ex:
        for b in ex.map(frame, [(src, f) for f in range(N)], chunksize=4): ff.stdin.write(b)
    ff.stdin.close(); sys.exit(ff.wait())
