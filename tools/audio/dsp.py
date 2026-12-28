"""Small offline synthesis toolkit (numpy + numba) used by music.py and sfx.py."""
import numpy as np, numba as nb
from scipy import signal
SR = 44100
rng = np.random.default_rng(7)
mtof = lambda m: 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)
db = lambda d: 10 ** (d / 20)

# ---------- filters ----------
@nb.njit(fastmath=True, cache=True)
def _svf(x, fc, q, mode):
    y = np.empty_like(x); a = b = 0.0
    for i in range(len(x)):
        g = np.tan(np.pi * min(fc[i], 20000.0) / 44100.0); k = 1.0 / q
        h = 1.0 / (1.0 + g * (g + k)); v3 = x[i] - b
        v1 = h * a + g * h * v3; v2 = b + g * h * a + g * g * h * v3
        a = 2 * v1 - a; b = 2 * v2 - b
        y[i] = v2 if mode == 0 else (x[i] - k * v1 - v2 if mode == 1 else k * v1)
    return y
def svf(x, fc, q=0.707, mode='lp'):
    fc = np.broadcast_to(np.asarray(fc, float), x.shape[:1]).astype(np.float64).copy(); m = {'lp': 0, 'hp': 1, 'bp': 2}[mode]
    if x.ndim == 2: return np.stack([_svf(x[:, c].astype(np.float64).copy(), fc, q, m) for c in range(x.shape[1])], 1)
    return _svf(x.astype(np.float64).copy(), fc, q, m)
def lp4(x, fc, q=1.0): return svf(svf(x, fc, 0.541), fc, 1.306 * q)
def sos(x, kind, f, order=2): return signal.sosfilt(signal.butter(order, f, kind, fs=SR, output='sos'), x, axis=0)
def shelf(x, f, gain, high=True):
    A = db(gain / 2); w = 2 * np.pi * f / SR; c, s = np.cos(w), np.sin(w); al = s / 2 * np.sqrt(2); r = 2 * np.sqrt(A) * al
    if high: b = [A*((A+1)+(A-1)*c+r), -2*A*((A-1)+(A+1)*c), A*((A+1)+(A-1)*c-r)]; a = [(A+1)-(A-1)*c+r, 2*((A-1)-(A+1)*c), (A+1)-(A-1)*c-r]
    else: b = [A*((A+1)-(A-1)*c+r), 2*A*((A-1)-(A+1)*c), A*((A+1)-(A-1)*c-r)]; a = [(A+1)+(A-1)*c+r, -2*((A-1)+(A+1)*c), (A+1)+(A-1)*c-r]
    return signal.lfilter(b, a, x, axis=0)
def peak(x, f, gain, q=1.0):
    A = db(gain / 2); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    return signal.lfilter([1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A], x, axis=0)

# ---------- oscillators ----------
@nb.njit(fastmath=True, cache=True)
def _blep(f, ph, kind, pw):
    y = np.empty(len(f)); p = ph
    for i in range(len(f)):
        d = f[i] / 44100.0
        def_ = 0.0
        t = p
        if t < d: u = t / d; def_ = u + u - u * u - 1.0
        elif t > 1 - d: u = (t - 1) / d; def_ = u * u + u + u + 1.0
        if kind == 0: y[i] = 2 * p - 1 - def_
        else:
            v = 1.0 if p < pw else -1.0; v += def_
            t = p + 1 - pw; t -= np.floor(t); e = 0.0
            if t < d: u = t / d; e = u + u - u * u - 1.0
            elif t > 1 - d: u = (t - 1) / d; e = u * u + u + u + 1.0
            y[i] = v - e
        p += d
        if p >= 1: p -= 1
    return y
def saw(f, n=None, ph=None): f = np.broadcast_to(f, n if n else np.shape(f)).astype(float).copy(); return _blep(f, rng.random() if ph is None else ph, 0, .5)
def square(f, n=None, pw=.5, ph=None): f = np.broadcast_to(f, n if n else np.shape(f)).astype(float).copy(); return _blep(f, rng.random() if ph is None else ph, 1, pw)
def sine(f, n=None, ph=0.0): f = np.broadcast_to(f, n if n else np.shape(f)).astype(float); return np.sin(2 * np.pi * (np.cumsum(f) / SR + ph))
def noise(n): return rng.standard_normal(n)

# ---------- envelopes ----------
def adsr(n, a, d, s, r, hold=None):
    """n total samples; the release starts at `hold` seconds (default: end - r)"""
    t = np.arange(n) / SR; h = (n / SR - r) if hold is None else hold
    e = np.where(t < a, t / max(a, 1e-5), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4) * 3))
    k = min(int(h * SR), n - 1); e[k:] = e[k] * np.exp(-(t[k:] - t[k]) / max(r, 1e-4) * 5); return e
def fade(x, a=.002, b=.01):
    x = x.copy(); na, nb_ = int(a * SR), int(b * SR)
    if na: x[:na] = (x[:na].T * np.linspace(0, 1, na)).T
    if nb_: x[-nb_:] = (x[-nb_:].T * (.5 + .5 * np.cos(np.linspace(0, np.pi, nb_)))).T
    return x

# ---------- plucked string: extended Karplus-Strong, two polarisations ----------
@nb.njit(fastmath=True, cache=True)
def _ks(ex, n, D, s, g, rel, g2):
    y = np.zeros(n); N = int(D) - 1; fr = D - N          # Lagrange-3 around N..N+2, 1<=fr<2
    a = -(fr - 1) * (fr - 2) * (fr - 3) / 6; b = fr * (fr - 2) * (fr - 3) / 2; c = -fr * (fr - 1) * (fr - 3) / 2; d = fr * (fr - 1) * (fr - 2) / 6
    last = 0.0
    for i in range(n):
        v = 0.0
        if i >= N: v += a * y[i - N]
        if i >= N + 1: v += b * y[i - N - 1]
        if i >= N + 2: v += c * y[i - N - 2]
        if i >= N + 3: v += d * y[i - N - 3]
        w = (1 - s) * v + s * last; last = v
        y[i] = w * (g if i < rel else g2) + (ex[i] if i < len(ex) else 0.0)
    return y
def string(f, dur, vel=.8, t60=3.0, thf=.35, pick=.13, soft=.35e-3, noisy=.25, rel=.12, hold=None, det=.4):
    """dur: seconds rendered; hold: time of the note-off; t60 at the fundamental, thf at 4 kHz; soft: width of the finger or pick contact"""
    n = int(dur * SR); hold = dur if hold is None else hold; out = np.zeros(n)
    w0, wh = 2 * np.pi * f / SR, 2 * np.pi * 4000 / SR
    soft = soft * (1.35 - .5 * vel)
    for det_c, tk, amp in ((-det, 1.0, .62), (det, .45, .38)):
        fk = f * 2 ** (det_c / 1200); g = 10 ** (-3 / (fk * t60 * tk)); m = 10 ** (-3 / (fk * thf * tk)) / g
        q = min((1 - min(m, 1) ** 2) / (2 * (1 - np.cos(wh))), .25); s = (1 - np.sqrt(max(0, 1 - 4 * q))) / 2
        g /= np.sqrt(1 - 2 * s * (1 - s) * (1 - np.cos(w0)))
        D = SR / fk - np.arctan2(s * np.sin(w0), 1 - s + s * np.cos(w0)) / w0
        L = max(4, int(soft * SR)); pulse = np.hanning(L + 2)[1:-1]; P = int(SR / fk) + L
        ex = np.zeros(P); ex[:L] = pulse
        nz = np.convolve(noise(P), pulse / pulse.sum(), 'same') * np.exp(-np.arange(P) / P * 4); ex += noisy * nz * 1.2
        k = max(1, int(SR / fk * pick)); e2 = np.zeros(P + k); e2[:P] += ex; e2[k:] -= ex * .95
        out += amp * _ks(e2, n, D, s, min(g, .99999), int(hold * SR), 10 ** (-3 / (fk * rel)))
    out -= signal.lfilter([.002], [1, -.998], out)
    return fade(out * vel ** 1.2 * (.5 + .5 * min(1, f / 220)), 0, .03)
def body_ir(seed=3, dur=.25, modes=((98, 22, 1.0), (196, 26, .9), (262, 24, .35), (392, 28, .45), (480, 26, .3), (590, 30, .28))):
    r = np.random.default_rng(seed); t = np.arange(int(dur * SR)) / SR; h = np.zeros_like(t)
    ms = list(modes) + [(f, r.uniform(25, 45), .16 * (700 / f) ** .4 * r.uniform(.4, 1.2)) for f in np.exp(r.uniform(np.log(700), np.log(6000), 46))]
    for f, q, a in ms: h += a * np.exp(-np.pi * f / q * t) * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * f / 600
    h = h / np.sqrt((h ** 2).sum()); return h
BODY = body_ir()
def body(x, wet=.5): return x * (1 - wet * .4) + wet * signal.fftconvolve(x, BODY)[:len(x)] * 1.1

# ---------- keys and mallets ----------
def rhodes(f, dur, vel=.7, hold=None, bark=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; hold = dur if hold is None else hold
    td = 5.2 * (220 / f) ** .5
    tine = np.exp(-t * 6.9 / (td * 2.2)) * (.35 + .65 * np.exp(-t * 6.9 / td))
    x = np.sin(2 * np.pi * f * t) * tine
    ov = sum(a * np.exp(-t / d) * np.sin(2 * np.pi * f * r * t + p) for r, a, d, p in ((7.1, .055, .16, .3), (17.3, .012, .05, 1.)) if f * r < 15000)
    drive = .35 + 1.25 * vel * bark; u = drive * (x + ov * (.4 + vel)) + .38       # offset pickup: asymmetric field gives the bark
    y = u / (1 + 1.4 * u * u) ** .75; y0 = .38 / (1 + 1.4 * .38 ** 2) ** .75; y = (y - y0)
    y += .02 * vel * np.exp(-t / .006) * svf(noise(n), 1800., 1., 'bp')
    y -= signal.lfilter([.003], [1, -.997], y)
    e = np.minimum(1, t / .0015); k = int(hold * SR)
    if k < n: e[k:] *= np.exp(-(t[k:] - hold) / .07)
    return fade(y * e * (.45 + .55 * vel) * .9, 0, .03)
def vibes(f, dur, vel=.7, hold=None, trem=5.2, depth=.25, hard=.5):
    n = int(dur * SR); t = np.arange(n) / SR; hold = dur if hold is None else hold; y = np.zeros(n)
    for r, a, d in ((1, 1, 3.4 * (440 / f) ** .4), (3.98, .22 * hard * (.5 + vel), .7), (9.9, .07 * hard * vel, .12), (1.004, .12, 2.)):
        if f * r < 16000: y += a * np.exp(-t * 6.9 / (d * 2)) * np.sin(2 * np.pi * f * r * t)
    y += .05 * vel * np.exp(-t / .004) * svf(noise(n), 1200., .8, 'bp')
    y *= 1 - depth * (.5 + .5 * np.sin(2 * np.pi * trem * t + rng.uniform(0, 6))) * np.minimum(1, t / .15)
    k = int(hold * SR)
    if k < n: y[k:] *= np.exp(-(t[k:] - hold) / .12)
    return y * np.minimum(1, t / .001) * vel * .5
def glock(f, dur, vel=.6):
    n = int(dur * SR); t = np.arange(n) / SR
    return vel * .4 * sum(a * np.exp(-t / d) * np.sin(2 * np.pi * f * r * t) for r, a, d in ((1, 1, .7), (2.76, .45, .28), (5.4, .2, .1), (8.9, .08, .04)) if f * r < 18000) * np.minimum(1, t / .0008)
def flute(f, dur, vel=.7, slide=0):
    n = int((dur + .12) * SR); t = np.arange(n) / SR; v = np.clip((t - .22) / .35, 0, 1)
    fm = f * 2 ** ((v * 14 * np.sin(2 * np.pi * 5.1 * t) - slide * 100 * np.exp(-t / .05) + 4 * signal.lfilter([.0006], [1, -.9994], noise(n)) * 8) / 1200)
    p = 2 * np.pi * np.cumsum(fm) / SR; am = 1 + v * .13 * np.sin(2 * np.pi * 5.1 * t + .8)
    e = np.interp(t, [0, .045, .12, dur * .8 + .05, dur, dur + .11], [0, .75, 1, .92, .8, 0])
    h = np.sin(p) + .32 * vel * np.sin(2 * p + .4) + .16 * vel * np.sin(3 * p + 1) + .05 * vel ** 2 * np.sin(4 * p)
    nz = svf(noise(n), np.clip(fm * 2, 200, 9000), 2.0, 'bp') * .05 + svf(noise(n), 5200., .7, 'bp') * .012
    ch = np.exp(-t / .03) * svf(noise(n), np.clip(fm * 3, 200, 12000), 3., 'bp') * .12
    return (h * e * am + nz * e * (1.2 - .4 * vel) + ch) * vel * .42

# ---------- drums ----------
def modal(n, freqs, amps, decs, ph=None):
    t = np.arange(n) / SR; y = np.zeros(n)
    for f, a, d in zip(freqs, amps, decs):
        m = min(n, int(d * 9 * SR)); y[:m] += a * np.exp(-t[:m] / d) * np.sin(2 * np.pi * f * t[:m] + rng.uniform(0, 6.28))
    return y
def kick(dur=.45, f0=50, f1=170, sweep=.028, dec=.16, click=.25, drive=1.4):
    n = int(dur * SR); t = np.arange(n) / SR; f = f0 + (f1 - f0) * np.exp(-t / sweep) + 260 * np.exp(-t / .004)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / dec) * np.minimum(1, t / .0008)
    y += click * np.exp(-t / .004) * svf(noise(n), 3200., .7, 'bp'); return fade(np.tanh(y * drive) / np.tanh(drive), 0, .05)
def snare(dur=.35, tone=1.0, wires=1.0, dec=.11, f=188, bright=7500):
    n = int(dur * SR); t = np.arange(n) / SR
    y = tone * modal(n, [f, f * 1.72, f * 2.31, f * 2.9], [.75, .42, .2, .12], [.075, .05, .035, .02])
    w = sos(sos(noise(n), 'highpass', 1100), 'lowpass', bright) * (np.exp(-t / dec) * .55 + .45 * np.exp(-t / .025)); y += wires * .42 * w
    y += .3 * np.exp(-t / .0022) * sos(noise(n), 'highpass', 2500); return fade(np.tanh(y * 1.3), 0, .05)
def cym(dur, lo, hi, k, dec, nz=.4, seed=None):
    n = int(dur * SR); r = np.random.default_rng(seed if seed is not None else rng.integers(1e9)); t = np.arange(n) / SR
    f = np.exp(r.uniform(np.log(lo), np.log(hi), k)); y = modal(n, f, r.uniform(.3, 1, k) * (f / lo) ** -.1, dec * r.uniform(.5, 1.3, k) * (lo / f) ** .25)
    y = y / np.sqrt(k) + nz * sos(noise(n), 'highpass', lo) * np.exp(-t / dec / .8); return fade(y * .6, 0, min(.05, dur / 4))
def hat(dur=.07, open_=False, seed=11): return cym(.42 if open_ else dur, 5200, 15500, 70, .13 if open_ else .02, .5, seed)
def ride(seed=5): n = int(1.6 * SR); y = cym(1.6, 480, 12500, 130, .55, .1, seed) * .5; t = np.arange(n) / SR; return y + .5 * np.exp(-t / .004) * svf(noise(n), 5200., 1., 'bp') + .25 * modal(n, [3150, 4720], [1, .6], [.09, .06])
def rim(f=1750): n = int(.12 * SR); return fade(modal(n, [f, f * 1.48, f * .47, 3900], [1, .5, .5, .25], [.011, .008, .018, .004]) * .7, 0, .03)
def shaker(dur=.09, vel=1.0): n = int(dur * SR); t = np.arange(n) / SR; return vel * .5 * sos(sos(noise(n), 'highpass', 4800), 'lowpass', 13000) * np.interp(t, [0, dur * .35, dur], [0, 1, 0]) ** 1.6
def clap(dur=.3):
    n = int(dur * SR); t = np.arange(n) / SR; e = sum(np.where(t >= d, np.exp(-(t - d) / .006), 0) for d in (0, .010, .021)) + np.where(t >= .03, np.exp(-(t - .03) / .055), 0) * .8
    return fade(svf(noise(n), 1500., .9, 'bp') * e * .8 + .25 * sos(noise(n), 'highpass', 3500) * e * .5, 0, .05)
def brush(dur=.25, up=.3): n = int(dur * SR); t = np.arange(n) / SR; return .4 * sos(sos(noise(n), 'highpass', 1500), 'lowpass', 8500) * np.interp(t, [0, dur * up, dur], [0, 1, 0]) ** 1.5

# ---------- mix and master ----------
class Bus:
    def __init__(s, dur): s.x = np.zeros((int(dur * SR), 2))
    def add(s, y, t, g=1.0, pan=0.0):
        i = int(round(t * SR))
        if i < 0: y = y[-i:]; i = 0
        y = y[:max(0, len(s.x) - i)]
        if y.ndim == 1: a = (pan + 1) * np.pi / 4; y = np.stack([y * np.cos(a), y * np.sin(a)], 1) * 1.2
        s.x[i:i + len(y)] += y * g; return s
def reverb_ir(t60=1.6, pre=.015, bright=5500, lowcut=180, seed=1, size=1.0):
    r = np.random.default_rng(seed); n = int((t60 * 1.15 + pre) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2))
    for lo, hi, k in ((lowcut, 500, 1.05), (500, 1500, 1.0), (1500, 4000, .78), (4000, 11000, .5)):
        for c in range(2):
            b = signal.sosfilt(signal.butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), r.standard_normal(n)); out[:, c] += b * 10 ** (-3 * t / (t60 * k)) * (1 if hi <= bright * 2 else .6)
    out *= np.clip(t / (.02 * size), 0, 1)[:, None] ** .7; e = np.zeros((n, 2))
    for i in range(14): d = r.uniform(.004, .055) * size; e[int(d * SR), i % 2] += r.choice([-1, 1]) * np.exp(-d / .04) * .9
    e = sos(e, 'lowpass', 6500, 1); out = out / np.sqrt((out ** 2).sum(0)) + .5 * e / np.sqrt((e ** 2).sum(0)); p = int(pre * SR); return np.concatenate([np.zeros((p, 2)), out])[:n] * .75
def reverb(x, **k): h = reverb_ir(**k); m = x if x.ndim == 2 else np.stack([x, x], 1); return np.stack([signal.fftconvolve(m[:, c], h[:, c])[:len(m)] for c in range(2)], 1)
def delay(x, t, fb=.4, n=7, lp=3500, ping=True):
    out = np.zeros_like(x); d = int(t * SR); y = x.copy()
    for k in range(1, n):
        y = sos(y, 'lowpass', lp, 1) * fb; z = y[:, ::-1] if ping and k % 2 else y
        if k * d < len(x): out[k * d:] += z[:len(x) - k * d]
    return out
def chorus(x, rate=.6, depth=.0022, base=.011, mix=.5):
    n = len(x); m = x if x.ndim == 2 else np.stack([x, x], 1); t = np.arange(n); out = m.copy()
    for c in range(2):
        for v in (0, .5): d = (base + depth * np.sin(2 * np.pi * (rate * (1 + .13 * v) * t / SR + c * .25 + v))) * SR; out[:, c] += mix * np.interp(t - d, t, m[:, c], left=0)
    return out / (1 + mix)
def wow(x, depth=.0009, rate=.55, flut=.00012, frate=6.3):
    n = len(x); t = np.arange(n) / SR; w = signal.lfilter([1e-4], [1, -.9999], noise(n)); w /= np.abs(w).max() + 1e-9
    p = np.arange(n) + SR * (depth * np.sin(2 * np.pi * rate * t) + depth * .8 * w + flut * np.sin(2 * np.pi * frate * t)); return np.stack([np.interp(p, np.arange(n), x[:, c]) for c in range(2)], 1)
@nb.njit(fastmath=True, cache=True)
def _comp(l, th, ratio, a, r, knee):
    g = np.empty(len(l)); e = 0.0
    for i in range(len(l)):
        o = l[i] - th; w = 0.0
        if o > knee: w = o * (1 - 1 / ratio)
        elif o > -knee: w = (o + knee) ** 2 / (4 * knee) * (1 - 1 / ratio)
        e = (a if w > e else r) * (e - w) + w; g[i] = -e
    return g
def comp(x, th=-18, ratio=2, att=.02, rel=.15, knee=4, key=None):
    k = x if key is None else key; p = np.abs(k).max(1) if k.ndim == 2 else np.abs(k); l = 20 * np.log10(p + 1e-6)
    return x * db(_comp(l, th, ratio, np.exp(-1 / att / SR), np.exp(-1 / rel / SR), knee))[:, None]
def limit(x, ceil=.84, look=.004, rel=.08):
    up = signal.resample_poly(x, 2, 1, axis=0); p = np.abs(up).max(1); p = np.maximum(p[::2], p[1::2])[:len(x)]
    need = np.minimum(1, ceil / (p + 1e-9)); L = int(look * SR); from scipy.ndimage import minimum_filter1d, uniform_filter1d
    m = minimum_filter1d(need, 2 * L + 1); g = _rel(m, np.exp(-1 / rel / SR)); return x * uniform_filter1d(g, L)[:, None]
@nb.njit(cache=True)
def _rel(m, r):
    g = np.empty_like(m); e = 1.0
    for i in range(len(m)): e = m[i] if m[i] < e else 1 - (1 - e) * r if 1 - (1 - e) * r < m[i] else m[i]; g[i] = e
    return g
def lufs(x):
    import pyloudnorm; return pyloudnorm.Meter(SR).integrated_loudness(x)
def master(x, target=-16, ceil=.82, glue=True, tilt=0):
    x = sos(x, 'highpass', 30); m, s = x.mean(1), (x[:, 0] - x[:, 1]) / 2; s = sos(s, 'highpass', 140); x = np.stack([m + s, m - s], 1)
    if tilt: x = shelf(x, 5000, tilt)
    x = x * db(target - lufs(x))
    if glue: x = comp(x, -14, 2, .025, .18, 5)
    for _ in range(3): x = limit(np.tanh(x * db(target - lufs(x)) * .7) / .7, ceil)
    return x
