"""Alan a little higher and less raspy, from the approved recording (timing untouched, so mouths and captions still match).
python voice.py in.wav out.wav [semitones 2.0] [smooth 0-1]"""
import sys, numpy as np, soundfile as sf, pyworld as pw
from scipy.ndimage import median_filter, gaussian_filter1d
from scipy.signal import stft, istft
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent)); from reel import audio as A
def smoother(x, sr, semi=2.0, k=1.0):
    x = x.astype('d'); f, tt = pw.harvest(x, sr, f0_floor=45, f0_ceil=230, frame_period=5); f = pw.stonemask(x, f, tt, sr)
    sp = pw.cheaptrick(x, f, tt, sr, f0_floor=45); ap = pw.d4c(x, f, tt, sr, threshold=.5, fft_size=(sp.shape[1]-1)*2); v = f > 0; ix = np.where(v)[0]
    g = np.interp(np.arange(len(f)), ix, f[ix]); s = gaussian_filter1d(median_filter(np.clip(g, np.median(f[ix])*.8, np.median(f[ix])*1.75), 25), 4); g = s if k > .5 else g+(s-g)*k                 # rasp = the pitch jittering from pulse to pulse
    base = np.median(g); lo = base*.92; g = np.where(g < lo, lo-(lo-g)*(1-.75*k), g)                                             # and dropping into a creak at line ends
    sp = np.exp(gaussian_filter1d(np.log(sp), 1.2*k+1e-3, axis=0)); ap = np.where(v[:, None], ap**(1+.45*k), ap)                 # steadier tone, a little less breath noise
    r = 2**(semi/12); m = sp.shape[1]; q = 2**(semi*.35/12); sp = np.stack([np.interp(np.arange(m)/q, np.arange(m), row) for row in sp])   # vocal tract follows only slightly, so he stays Alan
    return pw.synthesize(np.where(v, g*r, 0), np.ascontiguousarray(sp), np.ascontiguousarray(ap), sr, 5)[:len(x)]
if __name__ == '__main__':
    x, sr = sf.read(sys.argv[1]); semi = float(sys.argv[3]) if len(sys.argv) > 3 else 2.; k = float(sys.argv[4]) if len(sys.argv) > 4 else 1.
    y = np.pad(smoother(x, sr, semi, k), (0, 0)); y = np.pad(y, (0, len(x)-len(y))).astype('f')
    y = A.peq(y, 3400, -1.8, .8); y = A.high_shelf(y, 7500, -2.0)
    y *= np.sqrt(np.mean(x**2)/np.mean(y**2)); sf.write(sys.argv[2], y, sr)
