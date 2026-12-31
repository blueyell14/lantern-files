"""Narration and timings for a 3D script, saved in work/<id>-3d/: vo.wav and tl.json (words, shots, mouth).
python reel3d/prepare.py scripts/<id>.json            uses the recordings in voice/<id>/ (made by record_voice.py)
python reel3d/prepare.py scripts/<id>.json --draft    no voice needed: guesses the timing, for previews only"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import render as R
from reel import audio as A
from reel.eleven import ALAN, ElevenTTS
FPS = 30

class Recorded(ElevenTTS):
    def _request(self, say, *a): raise SystemExit(f"no recording for this line: {say!r}. Run python record_voice.py scripts/<id>.json and commit voice/")
class Guess:                         # about Alan's reading speed
    engine = "elevenlabs"
    def create(self, text, speed=1.0, **k):
        n = int(24000 * (.12 + .0595 * len(text) / speed)); return np.random.default_rng(1).normal(0, .05, n).astype("float32"), 24000

def mouth(v, words, n):
    """How open his mouth is in every frame: loudness of the voice, shaped by the letter being spoken."""
    b = A.band(v, 200, 3500); hop = A.SR / FPS; e = np.array([np.sqrt(np.mean(b[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-12) if (i + 1) * hop <= len(b) else 0 for i in range(n)])
    e = np.clip(e / (np.percentile(e[e > 1e-4], 93) + 1e-9), 0, 1) ** .8
    for i in range(n):
        t = (i + .5) / FPS; w = next((w for w in words if w[0] <= t < w[1]), None)
        if not w: e[i] *= .3; continue
        s = "".join(c for c in w[2].lower() if c.isalpha()) or "a"; c = s[min(len(s) - 1, int((t - w[0]) / (w[1] - w[0] + 1e-6) * len(s)))]
        e[i] *= {**dict.fromkeys("mbp", .12), **dict.fromkeys("a", 1.), **dict.fromkeys("o", .95), **dict.fromkeys("eiy", .75), **dict.fromkeys("uw", .6), **dict.fromkeys("fv", .35)}.get(c, .6)
    return np.convolve(np.pad(e, 1, "edge"), [.2, .6, .2], "valid")

def main(path, draft=False):
    path = Path(path); data = json.loads(path.read_text()); R.check_script(path, data)
    if data.get("look") != "3d": raise SystemExit(f'{path.name} has no "look": "3d"')
    out = ROOT / "work" / f"{path.stem}-3d"; out.mkdir(parents=True, exist_ok=True)
    if draft: tts = Guess(); real = A.align; A.align = lambda *a: None
    else: tts = Recorded("none", ALAN, ROOT / "voice_cache"); tts.takes = ROOT / "voice" / path.stem
    v, words, shots, rate = R.narrate(data, tts)
    if draft: A.align = real; v = v * 0
    else:                                 # the voice blue approved on 2026-12-31: a little higher, less raspy, same timing
        from reel3d.voice import approved
        v = approved(v, A.SR)
    n = int(len(v) / A.SR * FPS) + 1
    m = [max(0., .45 + .4 * np.sin(i * 1.9)) * any(w[0] <= i / FPS < w[1] for w in words) for i in range(n)] if draft else mouth(v, words, n)
    sf.write(out / "vo.wav", v, A.SR, subtype="FLOAT")
    (out / "tl.json").write_text(json.dumps(dict(words=words, shots=shots, dur=len(v) / A.SR, rate=rate, draft=draft, mouth=[round(float(x), 3) for x in m])))
    low, top = R.length_limits(data); sec = len(v) / A.SR
    print(f"{path.stem}: {sec:.1f} s{' (guessed)' if draft else ''}, {len(shots)} shots, longest {max(s['end'] - s['start'] for s in shots):.1f} s, {int(n)} frames")
    for i, s in enumerate(shots, 1): print(f"  shot {i:2} {s['start']:5.1f}-{s['end']:4.1f}  {s['place']:<10} {s['say'][:70]}" + ("   <-- TOO LONG (max 4.8 s): split it" if s["end"] - s["start"] > 4.7 else ""))
    if draft and not low - 3 <= sec <= top + 4: print(f"  <-- likely outside the {low}-{top} s limit")

if __name__ == "__main__": main(sys.argv[1], "--draft" in sys.argv)
