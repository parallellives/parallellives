"""Numbers and a picture for each track: loudness, peaks, octave balance, tuning, chroma per bar."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *; import soundfile as sf
def ana(p):
    x, sr = sf.read(p, always_2d=True); m = x.mean(1); up = signal.resample_poly(x, 4, 1, axis=0); tp = 20 * np.log10(np.abs(up).max())
    f, P = signal.welch(m, SR, nperseg=8192); bands = [(20, 45), (45, 90), (90, 180), (180, 355), (355, 710), (710, 1400), (1400, 2800), (2800, 5600), (5600, 11200), (11200, 20000)]
    B = [10 * np.log10(P[(f >= a) & (f < b)].sum() + 1e-15) for a, b in bands]; B = np.array(B) - max(B)
    w = int(3 * SR); st = [lufs(x[i:i + w]) for i in range(0, len(x) - w, w)]
    c = np.corrcoef(x[:, 0], x[:, 1])[0, 1] if x.shape[1] > 1 else 1; crest = tp - 10 * np.log10((m ** 2).mean() + 1e-12)
    clip = (np.abs(x) > .98).sum()
    # tuning: fractional semitone of strong spectral peaks
    nf = 1 << 15; ff, tt, S = signal.stft(m, SR, nperseg=nf, noverlap=nf // 2); S = np.abs(S); dev = []; wt = []
    for k in range(S.shape[1]):
        s = S[:, k]; pk, _ = signal.find_peaks(s, height=s.max() * .08)
        for i in pk:
            if 150 < ff[i] < 1800:
                a, b, d = np.log(s[i - 1:i + 2] + 1e-12); fr = ff[i] + (.5 * (a - d) / (a - 2 * b + d)) * ff[1]; q = 69 + 12 * np.log2(fr / 440); dev.append(q - round(q)); wt.append(s[i])
    dev = np.array(dev); wt = np.array(wt); mean = np.average(dev, weights=wt) * 100
    print(f"{os.path.basename(p):18s} {len(x)/SR:5.1f}s LUFS {lufs(x):.1f} (3s {min(st):.0f}..{max(st):.0f}) TP {tp:.1f} crest {crest:.1f} corr {c:.2f} clip {clip} dc {m.mean():.4f} tune {mean:+.1f}c"); print("     bands", ' '.join(f'{b:.0f}' for b in B))
for p in sys.argv[1:]: ana(p)
def chroma(p, q, beats):                                         # strongest pitch classes bar by bar
    x, _ = sf.read(p, always_2d=True); m = x.mean(1); L = int(beats * 60 / q * SR); nm = 'C Db D Eb E F Gb G Ab A Bb B'.split(); o = []
    for b in range(len(m) // L):
        s = m[b * L:(b + 1) * L] * np.hanning(L); X = np.abs(np.fft.rfft(s, 1 << 18)); f = np.fft.rfftfreq(1 << 18, 1 / SR); k = (f > 60) & (f < 1100); c = np.zeros(12); np.add.at(c, np.round(69 + 12 * np.log2(f[k] / 440)).astype(int) % 12, X[k] ** 2)
        o.append(f"{b}:" + ' '.join(nm[i] for i in np.argsort(-c)[:5] if c[i] > c.max() * .03))
    print(os.path.basename(p), ' | '.join(o))
