"""Splashes, swimming strokes and squealing tyres, synthesised from noise and short chirps (original, no recordings).
   usage: python water.py <wav outdir>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *; import soundfile as sf
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); R = np.random.default_rng(41)
def noise(d): return R.standard_normal(int(d * SR))
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)
def bubbles(d, n, f0, f1, amp, spread):
    y = np.zeros(int(d * SR))
    for _ in range(n):
        o = int(min(d - .06, abs(R.normal(0, spread)) + .015) * SR); l = R.uniform(.008, .035); m = int(l * 4 * SR); t = np.arange(m) / SR; f = R.uniform(f0, f1); s = np.sin(2 * np.pi * (f * t + f * R.uniform(1, 5) * t * t)) * np.exp(-t / l) * R.uniform(.3, 1) * amp; e = min(len(y), o + m); y[o:e] += s[:e - o]
    return y
def splash(d, big):
    n = int(d * SR); x = noise(d); t = np.arange(n) / SR; body = svf(x, 500 + 2300 * np.exp(-t / .10), .8, 'bp') * env(n, .006, .10 + .10 * big); fizz = sos(noise(d), 'highpass', 2600) * env(n, .05, .22 + .22 * big) * .24; low = np.sin(2 * np.pi * np.cumsum(62 + 70 * np.exp(-t / .03)) / SR) * env(n, .004, .07) * .9 * big
    y = body * 1.1 + fizz + low + bubbles(d, int(26 + 50 * big), 320, 1500, .16, .22 + .15 * big); f = int(.05 * SR); y[-f:] *= np.linspace(1, 0, f); return y
def stroke(d):
    n = int(d * SR); t = np.arange(n) / SR; x = noise(d); sw = np.exp(-((t - .16) / .09) ** 2); y = svf(x, 420 + 900 * sw, .9, 'bp') * sw * .8 + sos(noise(d), 'highpass', 3000) * np.exp(-((t - .22) / .12) ** 2) * .07 + bubbles(d, 14, 350, 1100, .15, .22); f = int(.05 * SR); y[-f:] *= np.linspace(1, 0, f); return y
def save(k, l, pk=-3):
    l = [x / np.abs(x).max() * db(pk) for x in l]
    if len(l) == 1: y = l[0]; slot = None
    else:
        slot = np.ceil((max(map(len, l)) / SR + .08) * 20) / 20; n = int(slot * SR); y = np.zeros(n * len(l))
        for i, s in enumerate(l): o = i * n + int(.03 * SR); y[o:o + len(s)] = s[:n - int(.03 * SR)]
    sf.write(f'{OUT}/{k}.wav', y, SR, 'FLOAT'); print(f'{k} {len(y) / SR:.2f}s x{len(l)} slot {slot} rms {20 * np.log10(np.sqrt((y ** 2).mean())):.1f}')
save('splash', [splash(1.25, b) for b in (1., .8, .9)]); save('stroke', [stroke(.55) for _ in range(3)], -8)
# rubber: a rough tone that wanders, its overtones, and the hiss under it; loops without a seam
d = 2.4; x = int(.3 * SR); n = int(d * SR) + x; t = np.arange(n) / SR
def wander(rate, amt): k = int(n / SR * rate) + 4; return np.interp(t, np.arange(k) / rate, R.standard_normal(k)) * amt
f = 905 * (1 + wander(9, .018) + wander(38, .012)); p = 2 * np.pi * np.cumsum(f) / SR; am = .72 + wander(24, .20) + wander(70, .12)
tone = np.sin(p) + .55 * np.sin(2 * p + .4) + .30 * np.sin(3 * p + 1) + .14 * np.sin(4.02 * p) + .5 * np.sin(p * 1.318 + wander(12, .8)); y = np.tanh(tone * am * .9) * .55 + svf(noise(n / SR)[:n], 1500 + wander(6, 200), .7, 'bp') * .5 + sos(noise(n / SR)[:n], 'lowpass', 260) * .5
w = np.linspace(0, 1, x); y[:x] = y[:x] * np.sqrt(w) + y[-x:] * np.sqrt(1 - w); save('skid', [y[:-x]], -6)
