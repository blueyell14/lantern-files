"""Narration, word alignment, and the Lantern Files sound design.

House style (default for every video), modelled on narrated history documentaries:
  * the voice is the loudest thing at every moment;
  * one quiet, continuous ambience bed per setting, crossfaded, only where the setting really has a sound;
  * a few story cues (at most one per three lines), never on cuts or caption animations;
  * a calm, steady music bed that ducks smoothly under speech;
  * a short hush of near-silence after the biggest lines;
  * no whooshes, impacts, heartbeats, stingers or thunder cracks.
All audio is synthesized here: no samples, no third-party recordings.
"""
import re
from math import gcd
import numpy as np
from scipy import signal
from scipy.ndimage import minimum_filter1d

SR = 48000

def resample(x, a, b):
    """Band-limited resampling (no aliasing or imaging artifacts)."""
    g = gcd(int(a), int(b))
    return signal.resample_poly(x, int(b) // g, int(a) // g).astype("float32")

def trim(x, sr, thresh=.008):
    idx = np.where(np.abs(x) > thresh)[0]
    if not len(idx): return x
    return x[max(0, idx[0] - int(.03 * sr)):idx[-1] + int(.08 * sr)]

# ---------- numbers -> words (the voice model reads digits badly: "1872" came out as "18 - 72") ----------
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
_ORD = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}

def number_words(n):
    if n < 20: return _ONES[n]
    if n < 100: return _TENS[n // 10] + ("-" + _ONES[n % 10] if n % 10 else "")
    if n < 1000: return _ONES[n // 100] + " hundred" + (" and " + number_words(n % 100) if n % 100 else "")
    for size, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= size:
            rest = n % size
            return number_words(n // size) + " " + name + ((" and " if rest < 100 else " ") + number_words(rest) if rest else "")

def year_words(n):
    """1872 -> eighteen seventy-two; 1900 -> nineteen hundred; 1905 -> nineteen oh five; 2008 -> two thousand eight."""
    if 2000 <= n < 2010: return "two thousand" + (" " + _ONES[n % 10] if n % 10 else "")
    hi, lo = divmod(n, 100)
    if n % 1000 == 0: return number_words(n)
    if lo == 0: return number_words(hi) + " hundred"
    return number_words(hi) + " " + ("oh " + _ONES[lo] if lo < 10 else number_words(lo))

def ordinal_words(n):
    w = number_words(n); head, _, last = w.rpartition("-" if "-" in w.split(" ")[-1] else " ")
    last = _ORD.get(last, last[:-1] + "ieth" if last.endswith("y") else last + "th")
    return (head + ("-" if "-" in w.split(" ")[-1] else " ") if head else "") + last

def speakable(text):
    """Rewrite digits the way a narrator says them. Captions keep the original text."""
    def repl(m):
        pre, raw, suf = m.group(1), m.group(2), (m.group(3) or "")
        n = int(raw.replace(",", ""))
        if suf.lower() in ("st", "nd", "rd", "th"): return ordinal_words(n)
        if pre == "$": return number_words(n) + (" dollar" if n == 1 else " dollars")
        is_year = 1000 <= n <= 2099 and "," not in raw and suf != "%"
        words = year_words(n) if is_year else number_words(n)
        if suf == "%": words += " percent"
        elif suf == "s" and is_year: words = words[:-1] + "ies" if words.endswith("y") else words + "s"
        return words
    return re.sub(r"(\$?)(\d[\d,]*\d|\d)(st|nd|rd|th|s(?=\W|$)|%)?", repl, text)

def plain(word):
    return re.sub(r"[^a-z' ]", " ", speakable(word).lower().replace("-", " ")).split()

_decoder = None

def align(voice, sr, words):
    """Forced alignment (PocketSphinx). Returns [(start, end)] per word, or None if it fails."""
    global _decoder
    from pocketsphinx import Decoder
    _decoder = _decoder or Decoder(samprate=16000, bestpath=False, loglevel="FATAL")
    tokens, owner = [], []
    for i, w in enumerate(words):
        for tok in plain(w):
            if _decoder.lookup_word(tok) is None: return None
            tokens.append(tok); owner.append(i)
    pcm = np.concatenate([np.zeros(3200), resample(voice, sr, 16000), np.zeros(3200)])
    pcm = (np.clip(pcm / (np.abs(pcm).max() + 1e-9) * .9, -1, 1) * 32767).astype("int16").tobytes()
    try:
        _decoder.set_align_text(" ".join(tokens))
        _decoder.start_utt(); _decoder.process_raw(pcm, full_utt=True); _decoder.end_utt()
        segs = [s for s in (_decoder.seg() or []) if not s.word.startswith(("<", "["))]
    except RuntimeError:
        return None
    if len(segs) != len(tokens): return None
    times = [None] * len(words)
    for seg, i in zip(segs, owner):
        a, b = max(0, seg.start_frame / 100 - .2), max(0, (seg.end_frame + 1) / 100 - .2)
        times[i] = (a, b) if times[i] is None else (times[i][0], b)
    return None if any(t is None for t in times) else times


# ---------- filters ----------
def band(x, lo=None, hi=None, order=2):
    """Zero-phase Butterworth high/low/band-pass along axis 0."""
    if lo and hi: sos = signal.butter(order, [lo, hi], "bandpass", fs=SR, output="sos")
    elif lo: sos = signal.butter(order, lo, "highpass", fs=SR, output="sos")
    elif hi: sos = signal.butter(order, hi, "lowpass", fs=SR, output="sos")
    else: return x
    return signal.sosfiltfilt(sos, x, axis=0).astype("float32")

def peq(x, f0, gain_db, q=1.0):
    """Peaking EQ (RBJ cookbook)."""
    A, w = 10 ** (gain_db / 40), 2 * np.pi * f0 / SR
    al = np.sin(w) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    return signal.lfilter(b, a, x, axis=0).astype("float32")

def high_shelf(x, f0, gain_db):
    A, w = 10 ** (gain_db / 40), 2 * np.pi * f0 / SR
    cs, al = np.cos(w), np.sin(w) / 2 * np.sqrt(2)
    sa = 2 * np.sqrt(A) * al
    b = [A * ((A + 1) + (A - 1) * cs + sa), -2 * A * ((A - 1) + (A + 1) * cs), A * ((A + 1) + (A - 1) * cs - sa)]
    a = [(A + 1) - (A - 1) * cs + sa, 2 * ((A - 1) - (A + 1) * cs), (A + 1) - (A - 1) * cs - sa]
    return signal.lfilter(b, a, x, axis=0).astype("float32")

def env(n, attack, release):
    """Raised-cosine fade in/out (smooth, no clicks)."""
    e = np.ones(n, "float32"); a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    if a: e[:a] *= .5 - .5 * np.cos(np.linspace(0, np.pi, a))
    if r: e[n - r:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, r))
    return e

def smooth_gain(target_db, hop, down, up):
    """One-pole smoothing of a dB target: `down` s to fall, `up` s to rise. Natural, never abrupt."""
    out = np.empty_like(target_db); kd, ku = np.exp(-hop / down), np.exp(-hop / up); cur = target_db[0]
    for i, v in enumerate(target_db):
        k = kd if v < cur else ku
        cur = k * cur + (1 - k) * v; out[i] = cur
    return out

# ---------- loudness (ITU-R BS.1770) ----------
_K1 = ([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585])
_K2 = ([1.0, -2.0, 1.0], [1, -1.99004745483398, 0.99007225036621])

def _power(x):
    k = signal.lfilter(*_K2, signal.lfilter(*_K1, x, axis=0), axis=0)
    return (k ** 2).sum(1) if k.ndim == 2 else k ** 2

def short_loudness(x, win=.4, hop=.1):
    """K-weighted loudness of each window (LUFS) and the window start times."""
    p = _power(x); w, h = int(win * SR), int(hop * SR)
    c = np.concatenate([[0], np.cumsum(p, dtype=np.float64)])
    starts = np.arange(0, max(1, len(p) - w + 1), h)
    ms = (c[np.minimum(starts + w, len(p))] - c[starts]) / w
    return -0.691 + 10 * np.log10(ms + 1e-12), starts / SR

def integrated(x):
    l, _ = short_loudness(x)
    l = l[l > -70]
    if not len(l): return -70.0
    mean = lambda v: -0.691 + 10 * np.log10(np.mean(10 ** ((v + .691) / 10)))
    g = l[l > mean(l) - 10]
    return float(mean(g))

# ---------- voice ----------
VOICE_RMS = .11   # every narration line is levelled to this before processing

def voice_chain(v):
    """Clean, natural, intelligible on a phone speaker: rumble cut, less boxiness,
    gentle presence, softer synthetic sibilance, then light 2.5:1 compression."""
    v = band(v, lo=85)
    v = peq(v, 280, -2.0, .9)
    v = peq(v, 3200, 2.5, .9)
    v = high_shelf(v, 9000, -2.5)
    hop = int(.005 * SR); n = len(v) // hop
    rms = np.sqrt(np.mean(v[:n * hop].reshape(n, hop) ** 2, 1) + 1e-12)
    db = 20 * np.log10(rms)
    gain = smooth_gain(-np.maximum(0, db - (20 * np.log10(VOICE_RMS) + 3)) * (1 - 1 / 2.5), .005, .01, .18)
    g = np.interp(np.arange(len(v)), np.arange(n) * hop + hop / 2, 10 ** (gain / 20))
    return (v * g).astype("float32")

def level(s):
    """Evens out an expressive (ElevenLabs) line before mixing: sets the level from the spoken parts only, lifts
    soft line endings by up to 6 dB and eases loud words, slowly enough that the delivery still sounds natural."""
    hop = int(.02 * SR); n = len(s) // hop
    if n < 10: return s
    rms = np.sqrt(np.mean(s[:n * hop].reshape(n, hop) ** 2, 1) + 1e-12)
    on = rms > .12 * np.percentile(rms, 95)
    ref = np.sqrt(np.mean(rms[on] ** 2)); s = s * (VOICE_RMS / ref); rms = rms * (VOICE_RMS / ref)
    k = 15                                                 # 0.3 s window either side, spoken frames only
    p = np.where(on, rms ** 2, 0.0); box = np.ones(2 * k + 1)
    local = np.sqrt(np.convolve(p, box)[k:k + n] / np.maximum(np.convolve(on * 1.0, box)[k:k + n], 1))
    want = np.clip(-.65 * 20 * np.log10(np.maximum(local, 1e-4) / VOICE_RMS), -5, 6)
    want = np.where(np.convolve(on * 1.0, box)[k:k + n] > 0, want, 0)
    want = np.convolve(np.pad(want, 6, "edge"), np.ones(13) / 13, "valid")[:n]
    g = np.interp(np.arange(len(s)), np.arange(n) * hop + hop / 2, 10 ** (want / 20))
    return (s * g).astype("float32")

# ---------- music: quiet, steady documentary underscore ----------
def music(sec, seed=11):
    """D minor pad (Dm-Bb-C-A, 8 s per chord), soft filtered strings-like tone, slow crossfades.
    No percussion, pulses, swells or risers: the level stays constant and the mix only ducks it."""
    n = int(sec * SR); t = np.arange(n, dtype=np.float32) / SR
    chords = [(73.42, 146.83, 220.00, 293.66, 349.23), (58.27, 116.54, 233.08, 293.66, 349.23),
              (65.41, 130.81, 196.00, 261.63, 329.63), (55.00, 110.00, 220.00, 277.18, 329.63)]
    amps = (.35, .9, .7, .55, .4)
    step, xf = 8.0, 3.0
    out = np.zeros((n, 2), np.float32); rng = np.random.default_rng(seed)
    for k in range(int(np.ceil(sec / step)) + 1):
        a, b = max(0, int((k * step - xf / 2) * SR)), min(n, int(((k + 1) * step + xf / 2) * SR))
        if a >= b: break
        tt = t[a:b]; e = env(b - a, .6 if k == 0 else xf, xf)
        for f, amp in zip(chords[k % 4], amps):
            for c, det in enumerate((1 - .0015, 1 + .0015)):          # slight detune = width
                vib = 1 + .0012 * np.sin(2 * np.pi * (.17 + .05 * c) * tt + rng.random() * 6)
                for h in range(1, 7):                                   # soft saw, rolled off
                    w = amp / h * np.exp(-h * f / 700)
                    if w < .01: break
                    out[a:b, c] += w * np.sin(2 * np.pi * f * det * h * tt * vib + rng.random() * 6) * e
    out = band(out, 70, 2400)
    out = peq(out, 2800, -4, .8)                                        # leave room for the voice
    return out / (np.sqrt(np.mean(out ** 2)) + 1e-9)

# ---------- ambience beds ----------
BEDS = {"none": None, "sea": 0, "wind": -2, "interior": -4, "storm": 1, "rain": 0, "forest": -3}

def _wobble(n, sec, rate, depth, seed):
    k = max(4, int(sec * rate) + 4); pts = np.random.default_rng(seed).random(k)
    x = np.interp(np.arange(n) / SR, np.linspace(0, sec, k), pts)
    return (1 - depth + depth * x).astype("float32")

def bed(kind, sec, seed):
    """Continuous stereo texture at unit RMS. L and R use different noise, so it is wide on
    headphones and still sums cleanly to mono on a phone speaker."""
    n = int(sec * SR)
    nz = lambda s: np.random.default_rng(s).standard_normal(n).astype("float32")
    chans = []
    for c in range(2):
        s = seed * 100 + c * 17
        if kind == "sea":
            x = band(nz(s), 250, 2200) * _wobble(n, sec, .35, .8, s + 1) ** 2 + band(nz(s + 2), 90, 300) * .45
        elif kind == "wind":
            x = band(nz(s), 300, 1400) * _wobble(n, sec, .25, .7, s + 3) + band(nz(s + 4), 900, 2600) * _wobble(n, sec, .4, .8, s + 5) * .35
        elif kind == "interior":                     # inside a wooden hull: muffled sea + room tone
            x = band(nz(s), 100, 450) * _wobble(n, sec, .3, .6, s + 6) + band(nz(s + 7), 400, 900) * .15
        elif kind in ("storm", "rain"):              # rain and wind; deliberately no thunder
            drops = (np.random.default_rng(s + 8).random(n) > .9993) * nz(s + 9)
            x = band(nz(s), 1500, 5500, 3) * .6 + band(drops, 2000, 6000, 3) * 3
            if kind == "storm": x = x + band(nz(s + 10), 250, 1200) * _wobble(n, sec, .3, .7, s + 11)
        elif kind == "forest":
            x = band(nz(s), 400, 3000) * _wobble(n, sec, .2, .6, s + 12) * .7
        else:
            x = np.zeros(n, "float32")
        chans.append(x)
    x = np.stack(chans, 1)
    return (x / (np.sqrt(np.mean(x ** 2)) + 1e-9)).astype("float32")

# ---------- story cues (used sparingly) ----------
def _stick_slip(seed, length, rate, body, bend=1.0):
    rng = np.random.default_rng(seed); n = int(length * SR); k = np.linspace(0, 1, n)
    f = rate[0] + (rate[1] - rate[0]) * np.sin(np.pi * k) ** 1.5 * bend
    ticks = np.diff(np.floor(np.cumsum(f / SR)), prepend=0) > 0
    imp = (ticks * (.6 + .4 * rng.random(n))).astype("float32")
    x = band(imp, *body, order=3) + band(imp, body[0] * 2.1, body[1] * 2.1) * .35
    return x * np.sin(np.pi * k) ** .8

def _thud(sec, f, seed):
    k = np.arange(int(sec * SR)) / SR
    x = np.sin(2 * np.pi * f * k) * np.exp(-k * 28) + band(np.random.default_rng(seed).standard_normal(len(k)), 120, 600) * np.exp(-k * 45) * .6
    return x.astype("float32")

def cue(name, seed):
    """Mono cue, peak-normalised. Allowed: creak, rope, steps, drip, knock, bell."""
    rng = np.random.default_rng(seed)
    if name == "creak":   x = _stick_slip(seed, .9, (40, 110), (420, 950), .8 + .2 * rng.random())
    elif name == "rope":  x = _stick_slip(seed, 1.4, (22, 55), (220, 520))
    elif name in ("steps", "knock"):
        gap, count, f = (.46, 4, 95) if name == "steps" else (.28, 3, 140)
        x = np.zeros(int((gap * count + .4) * SR), "float32")
        for i in range(count):
            th = _thud(.35, f * (1 + .06 * rng.standard_normal()), seed + i) * (.75 + .25 * rng.random())
            j = int(i * gap * (1 + .08 * rng.standard_normal()) * SR); x[j:j + len(th)] += th[:len(x) - j]
    elif name == "drip":
        x = np.zeros(int(1.8 * SR), "float32")
        for i, at in enumerate((.0, .62, 1.33)):
            k = np.arange(int(.18 * SR)) / SR; f = (850 + 120 * rng.random()) + 1700 * k / .18
            d = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-k * 38) * (1 - .25 * i)
            j = int(at * SR); x[j:j + len(d)] += d
    elif name == "bell":   # distant, soft
        k = np.arange(int(3 * SR)) / SR
        x = sum(a * np.sin(2 * np.pi * 587.3 * r * k) for r, a in ((1, 1), (2.0, .4), (2.76, .25), (5.4, .1))) * np.exp(-k * 1.6)
        x = band(x.astype("float32"), hi=2500)
    else:
        raise ValueError(f"unknown cue {name}")
    return (x / (np.abs(x).max() + 1e-9)).astype("float32")

CUES = ("creak", "rope", "steps", "drip", "knock", "bell")
CUE_LEVEL = {"creak": -12, "rope": -12, "steps": -10, "drip": -13, "knock": -10, "bell": -17}  # dB peak vs voice peak-ish

def reverb(x, seconds, wet, seed=3):
    n = int(seconds * SR); t = np.arange(n) / SR
    ir = band(np.random.default_rng(seed).standard_normal(n).astype("float32"), 200, 5000) * np.exp(-t * 6.9 / seconds)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    y = np.concatenate([x, np.zeros(n, "float32")])
    tail = np.zeros(len(y), "float32"); c = signal.fftconvolve(x, ir); tail[:len(c)] = c[:len(y)]
    return ((1 - wet) * y + wet * tail * 2.5).astype("float32")

# ---------- mix ----------
LEVELS = dict(music=-14.0, music_duck=-6.5, music_hush=-14.0,    # dB vs narration level
              bed=-19.5, bed_duck=-5.0, bed_hush=-8.0, cue_duck=-3.0)

# an expressive voice has softer moments, so everything under it sits lower and falls further in the silences
EXPRESSIVE = dict(LEVELS, music=-15.5, bed=-21.0, music_hush=-19.0, bed_hush=-15.0)

def speech_mask(voice, hop):
    h = int(hop * SR); n = len(voice) // h + 1
    v = np.pad(voice, (0, n * h - len(voice)))
    rms = np.sqrt(np.mean(v.reshape(n, h) ** 2, 1))
    return rms > VOICE_RMS * .1

def dilate(mask, back, fwd):
    """Extend True regions `back` frames earlier and `fwd` frames later."""
    out = mask.copy()
    for s in range(1, back + 1): out[:-s] |= mask[s:]
    for s in range(1, fwd + 1): out[s:] |= mask[:-s]
    return out

def mix(voice, sections, cues, hushes, total, levels=LEVELS):
    """voice: mono narration. sections: [(start, end, kind)]. cues: [(time, name, seed)].
    hushes: [(start, end)]. Returns stereo stems (voice, music, beds, cues)."""
    n = len(voice); hop = .01
    v = voice_chain(voice)
    if levels is EXPRESSIVE:            # round off the few sharpest syllables first, so the final limiter has little left to do
        vs = np.stack([v, v], 1)
        v = limiter(vs, integrated(vs) + 15.5, .05)[0][:, 0].astype("float32")
    speak = speech_mask(v, hop)
    # duck: starts 0.12 s before a word, holds through gaps under 0.35 s, so it never pumps
    ducked = dilate(speak, 12, 35)
    hush = np.zeros_like(ducked)
    for a, b in hushes: hush[int(a / hop):int(b / hop)] = True
    def automation(base, duck_db, hush_db, down, up):
        target = base + np.where(ducked, duck_db, 0.0) + np.where(hush, hush_db, 0.0)
        g = smooth_gain(target, hop, down, up)
        return np.interp(np.arange(n), np.arange(len(g)) * hop * SR, 10 ** (g / 20)).astype("float32")
    ref = VOICE_RMS
    outro = env(n, .6, 2.2)
    m = music(total + .01)[:n] * ref * (automation(levels["music"], levels["music_duck"], levels["music_hush"], .25, .9) * outro)[:, None]
    beds = np.zeros((n, 2), "float32"); xf = 1.5
    bed_gain = automation(levels["bed"], levels["bed_duck"], levels["bed_hush"], .3, 1.0) * outro
    for i, (a, b, kind) in enumerate(sections):
        if BEDS.get(kind) is None: continue
        s0, s1 = max(0.0, a - xf / 2), min(total, b + xf / 2)
        i0, i1 = int(s0 * SR), min(n, int(s1 * SR))
        x = bed(kind, (i1 - i0) / SR + .01, i + 1)[:i1 - i0] * 10 ** (BEDS[kind] / 20)
        k = i1 - i0; fi, fo = int((xf if a > 0 else .6) * SR), int(xf * SR)
        u = np.ones(k, "float32")                              # equal-power crossfades
        u[:fi] = np.sin(np.linspace(0, np.pi / 2, min(fi, k)))[:k] if fi else 1
        u[k - min(fo, k):] *= np.cos(np.linspace(0, np.pi / 2, min(fo, k)))
        beds[i0:i1] += x * u[:, None]
    beds *= (ref * bed_gain)[:, None]
    fx = np.zeros((n, 2), "float32")
    room = lambda t: next((kind for a, b, kind in sections if a <= t < b), "none")
    for t, name, seed in cues:
        x = cue(name, seed)
        x = reverb(x, .9, .25, seed) if room(t) == "interior" else reverb(x, 1.6, .15, seed)
        x *= ref * 3 * 10 ** (CUE_LEVEL[name] / 20)
        pan = .5 + .15 * np.random.default_rng(seed).uniform(-1, 1)
        i = int(t * SR); k = min(len(x), n - i)
        if k > 0: fx[i:i + k] += np.stack([x[:k] * np.sqrt(1 - pan), x[:k] * np.sqrt(pan)], 1) * np.sqrt(2)
    fx *= automation(0.0, levels["cue_duck"], 0.0, .2, .6)[:, None]
    vs = np.stack([v, v], 1)
    return vs.astype("float32"), m.astype("float32"), beds, fx

def limiter(x, ceiling_db=-2.0, release=.08):
    """Look-ahead true-peak limiter (4x oversampled detection). Returns signal and max reduction (dB)."""
    c = 10 ** (ceiling_db / 20)
    up = signal.resample_poly(x.astype("float32"), 4, 1, axis=0)
    pk = np.abs(up).max(1)[:len(x) * 4].reshape(-1, 4).max(1)
    need = minimum_filter1d(np.minimum(1, c / np.maximum(pk, 1e-9)), int(.005 * SR) * 2 + 1)
    step = SR // 1000; m = len(need) // step
    grid = need[:m * step].reshape(m, step).min(1)
    r = np.exp(-.001 / release); out = np.empty(m); cur = 1.0
    for i, v in enumerate(grid):
        cur = v if v < cur else r * cur + (1 - r) * v
        out[i] = cur
    g = np.interp(np.arange(len(x)), np.arange(m) * step, out).astype("float32")
    g = np.minimum(g, need)
    return x * g[:, None], float(-20 * np.log10(g.min()))

def master(stems, target=-14.0, ceiling=-2.0):
    """Sum stems, set integrated loudness to target, true-peak limit. Returns (mix, gain reduction dB)."""
    y = sum(stems)
    gain = target - integrated(y)
    for _ in range(3):
        out, gr = limiter(y * 10 ** (gain / 20), ceiling)
        err = target - integrated(out)
        if abs(err) < .15: break
        gain += err
    return out, gr

def analyse(stems, mixed, cue_times):
    """Objective checks on the mix (numbers, not taste)."""
    v, m, b, fx = stems
    bg = m + b + fx
    vI = integrated(v)
    vl, t = short_loudness(v); bl, _ = short_loudness(bg)
    speaking = vl > vI - 10
    gap = vl[speaking] - bl[speaking]
    mono = lambda x: np.repeat(x.mean(1, keepdims=True), 2, 1)
    phone = lambda x: band(mono(x), 300, 7000)      # small phone speaker: no bass, mono
    pvl, _ = short_loudness(phone(v)); pbl, _ = short_loudness(phone(bg))
    pgap = pvl[speaking[:len(pvl)]] - pbl[speaking[:len(pvl)]]
    fl, _ = short_loudness(bg, .1, .05)
    jumps = int(np.sum((fl[2:] - fl[:-2] > 10) & (fl[2:] > vI - 15)))
    ml, mt = short_loudness(mixed)
    quiet = (ml < vI - 18) & (vl[:len(ml)] < vI - 30)
    runs, cur = 0, 0
    for q in quiet:
        cur = cur + 1 if q else 0
        if cur == 3: runs += 1
    corr = float(np.corrcoef(mixed[:, 0], mixed[:, 1])[0, 1])
    spacing = min(np.diff(sorted(cue_times))) if len(cue_times) > 1 else 99.0
    return {
        "voice_over_background_median": float(np.median(gap)),
        "voice_over_background_p5": float(np.percentile(gap, 5)),
        "phone_voice_over_background_median": float(np.median(pgap)),
        "loudest_background_vs_voice": float(bl.max() - vI),
        "sudden_background_jumps": jumps,
        "silence_beats": runs,
        "mono_loss_db": float(integrated(mixed) - integrated(mono(mixed))),
        "stereo_correlation": corr,
        "clipped_samples": int(np.sum(np.abs(mixed) >= .999)),
        "min_cue_spacing_s": float(spacing),
    }

# ---------- narrator voice ----------
def voice_style(tts, spec):
    """'bm_george' or a blend such as 'bm_george*0.6+am_onyx*0.4'. Returns (style, lang)."""
    parts = [p.split("*") for p in spec.replace(" ", "").split("+")]
    names = [p[0] for p in parts]; weights = [float(p[1]) if len(p) > 1 else 1.0 for p in parts]
    style = sum(w * tts.get_voice_style(n) for n, w in zip(names, weights)) / sum(weights)
    return style, ("en-gb" if names[0].startswith("b") else "en-us")
