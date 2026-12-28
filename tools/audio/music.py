"""Original music for the three radio stations and the busker. Composed and rendered offline.
   usage: python music.py outdir [name ...]      writes 44.1 kHz wav files"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *; import dsp, soundfile as sf
N = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def note(s): a = s[1:].count('b'); h = s.count('#'); return 12 * (int(s[-1]) + 1) + N[s[0]] - a + h
def line(s, vel=.7):
    """'C5:1 Eb5:.5 r:2' -> [(beat, dur, midi, vel)], '!' accents, '?' ghosts"""
    b = 0; out = []
    for w in s.replace('|', ' ').split():
        p, d = w.split(':'); v = vel * (1.18 if '!' in p else .7 if '?' in p else 1); p = p.strip('!?'); d = float(d)
        if p != 'r': out.append((b, d, note(p), min(1, v)))
        b += d
    return out
class Song:
    last = None
    def __init__(s, bpm, bars, beats=4, swing=0, tail=3, seed=1):
        dsp.rng = np.random.default_rng(seed); s.r = np.random.default_rng(seed + 50); s.q = 60 / bpm; s.beats = beats; s.swing = swing; s.dur = bars * beats * s.q + tail; s.b = {}; Song.last = s
    def bus(s, k): return s.b.setdefault(k, Bus(s.dur))
    def t(s, bar, beat, hum=.004):
        x = bar * s.beats + beat; e = x * 4; f = e % 2          # swing the off 16ths
        if s.swing: e = e - f + (f * (1 + s.swing) if f <= 1 else 1 + s.swing + (f - 1) * (1 - s.swing))
        return max(0, e / 4 * s.q + s.r.normal(0, hum))
    def v(s, v, h=.06): return float(np.clip(v * (1 + s.r.normal(0, h)), .05, 1))
    def put(s, k, y, bar, beat, g=1, pan=0, hum=.004): s.bus(k).add(y, s.t(bar, beat, hum), g, pan)
    def mel(s, k, seq, bar, fn, g=1, pan=0, tr=0, hum=.006, leg=1.0):
        for b, d, m, v in seq: s.put(k, fn(mtof(m + tr), d * s.q * leg, s.v(v)), bar, b, g, pan, hum)
def pick_rr(l, s): return l[s.r.integers(len(l))]

# voices -----------------------------------------------------------------
ep = lambda f, d, v: rhodes(f, d + .35, v, hold=d)
nylon = lambda f, d, v: body(string(f, min(d + 1.0, 3.5), v, t60=2.8 * (196 / f) ** .3, thf=.26, soft=.42e-3, noisy=.28, pick=.15, hold=d, rel=.13), .55)
steel = lambda f, d, v: body(string(f, min(d + 1.2, 4), v, t60=4.6 * (196 / f) ** .3, thf=.42, soft=.2e-3, noisy=.3, pick=.12, hold=d, rel=.14), .5)
def jazzgtr(f, d, v):
    y = string(f, d + .4, v, t60=3.2 * (220 / f) ** .3, thf=.12, soft=.8e-3, noisy=.12, pick=.24, hold=d, rel=.09); n = len(y)
    return np.tanh(lp4(y, 2600) * 2.2) * .62
def upright(f, d, v):
    y = string(f, d + .25, v, t60=1.9, thf=.045, soft=2.2e-3, noisy=.12, pick=.2, hold=d, rel=.09, det=1.2); n = len(y); t = np.arange(n) / SR
    y = y * 1.0 + .35 * np.exp(-t / .5) * np.sin(2 * np.pi * f * t) * np.minimum(1, t / .012) * v * (t < d + .2) * np.where(t > d, np.exp(-(t - d) / .04), 1)
    y += .05 * v * np.exp(-t / .012) * svf(noise(n), 420., 1., 'bp'); return svf(y, 1500.)

def chords(s, k, prog, bar, fn, hits, g=1, pan=0, strum=.012, spread=.3):
    """prog: list of (bar offset, beat from, beats, [midi]); hits: list of (beat, dur, vel) inside each bar"""
    for off, b0, nb_, ms in prog:
        for hb, hd, hv in hits:
            if b0 <= hb < b0 + nb_:
                for i, m in enumerate(ms): y = fn(mtof(m), hd * s.q, s.v(hv)); s.bus(k).add(y, s.t(bar + off, hb) + i * strum * s.r.uniform(.6, 1.3), g, pan + spread * (i / (len(ms) - 1) - .5) if len(ms) > 1 else pan)

# ------------------------------------------------------------------ Harbour FM
def low_tide():
    s = Song(76, 24, swing=.22, tail=3.0, seed=11); Q = s.q
    Db, C7, Fm, Ebm, Ab13 = [53, 56, 60, 63], [52, 56, 58, 61], [51, 55, 56, 60], [54, 58, 61, 65], [54, 58, 60, 65]
    Bbm, Eb13, AbM = [56, 60, 61, 65], [55, 60, 61, 65], [55, 58, 60, 63]
    A = [(0, 0, 4, Db), (1, 0, 4, C7), (2, 0, 4, Fm), (3, 0, 2, Ebm), (3, 2, 2, Ab13)]; B = [(0, 0, 4, Bbm), (1, 0, 4, Eb13), (2, 0, 4, AbM), (3, 0, 4, C7)]
    form = [(2, A), (6, A), (10, B), (14, A), (18, A)]; intro = [(0, 0, 4, Db), (1, 0, 4, C7)]
    lay = [(0, 1.45, .55), (1.75, .5, .4), (2.5, 1.4, .5)]; soft = [(0, 3.6, .5)]
    chords(s, 'ep', intro, 0, ep, [(0, 1.9, .55), (2, 1.9, .42)], .55); s.mel('ep', line('r:1.5 C5:.5 Eb5:.5 F5:.5 Ab5:1 | r:.5 E5:.5 Db5:.5 Bb4:.5 Ab4:2', .5), 0, ep, .5, .2); s.mel('bass', line('Db2:3.8 r:.2 | C2:2.8 r:.2 C2:.5 E2:.5', .6), 0, upright, .9)
    for b, p in form: chords(s, 'ep', p, b, ep, lay if b != 18 else [(0, 1.9, .5), (2, 1.9, .42)], .5)
    chords(s, 'ep', [(0, 0, 4, Bbm), (1, 0, 4, [55, 58, 60, 63, 67])], 22, ep, soft, .5)
    bas = {id(A): 'Db2:1.5 r:.25 Db2?:.25 Ab2:1 F2:.5 Db2:.5 | C2:1.5 r:.25 C2?:.25 G2:1 Bb2:.5 E2:.5 | F2:1.5 r:.25 F2?:.25 C3:1 Ab2:.5 F2:.5 | Eb2:1.5 Bb2:.5 Ab1:1.25 r:.25 C2:.5',
           id(B): 'Bb1:1.5 r:.25 Bb1?:.25 F2:1 Ab2:.5 A2:.5 | Eb2:1.5 r:.25 Eb2?:.25 Bb2:1 G2:.5 Eb2:.5 | Ab1:1.5 r:.25 Ab1?:.25 Eb2:1 G2:.5 Ab2:.5 | C2:1.5 r:.25 C2?:.25 E2:1 G2:.5 Bb2:.5'}
    for b, p in form: s.mel('bass', line(bas[id(p)], .72), b, upright, 1.0, 0, leg=.93)
    s.mel('bass', line('Bb1:3.6 r:.4 | Ab1:3.8', .6), 22, upright, 1)
    mA1 = 'r:1 C5:.5 Eb5:.5 F5!:1 Eb5:.5 C5:.5 | Db5:1.5 C5:.5 Ab4:1.5 r:.5 | G4:.5 Ab4:.5 C5!:1 Eb5:1.5 C5:.5 | Db5:1 Bb4:1 C5:1.5 r:.5'
    mA2 = 'r:.5 F5:.5 Ab5!:1 G5:.5 F5:.5 Eb5:1 | E5:1 Db5:.5 Bb4:.5 Ab4:1.5 r:.5 | r:.5 C5:.5 Eb5:.5 G5!:.5 F5:1 Eb5:.5 C5:.5 | Db5:.75 Eb5:.25 F5:1 C5:1.75 r:.25'
    mB = 'F5!:1.5 Eb5:.5 Db5:1 C5:1 | C5:1.5 Db5:.5 Bb4:1.75 r:.25 | Eb5!:1.5 C5:.5 Bb4:1 G4:1 | Ab4:1 Bb4:1 Db5:1 E5:1'
    vb = lambda f, d, v: vibes(f, d + 1.2, v, hold=d + .25, hard=.35)
    s.mel('mel', line(mA1, .6), 2, vb, .55, .15); s.mel('mel', line(mA2, .62), 6, vb, .55, .15)
    s.mel('gtr', line(mB, .72), 10, jazzgtr, .62, -.12); s.mel('mel', line(mA2, .66), 14, vb, .55, .15); s.mel('gtr', line(mA1, .5), 14, jazzgtr, .22, -.25, tr=-12)
    s.mel('gtr', line(mA1, .66), 18, jazzgtr, .58, -.12); s.mel('mel', line('F5:1.5 Eb5:.5 C5:2 | G4:.5 C5:.5 Eb5:1 G5:2', .5), 22, vb, .5, .15)
    K = [kick(.4, 51.9, 130, .03, .13, .12, 1.8) for _ in range(3)]; S = [snare(.3, .9, .75, .1, 172, 5200) for _ in range(4)]; H = [hat(.06, seed=i) for i in range(4)]; O = hat(open_=True, seed=2); G = [brush(.12) for _ in range(3)]
    for b in range(2, 22):
        fill = b in (5, 13, 21); quiet = b >= 18
        for x, v in ((0, 1), (1.75, .5), (2.5, .85)) if b % 2 == 0 else ((0, 1), (.75, .45), (2.25, .55), (2.5, .85)): s.put('dr', pick_rr(K, s), b, x, .8 * s.v(v), 0)
        for x in (1, 3): s.put('dr', pick_rr(S, s), b, x + .018, .52 * s.v(1), .05, .002)
        if fill: [s.put('dr', pick_rr(S, s), b, x, .52 * v, .05) for x, v in ((3.5, .5), (3.75, .7))]
        elif s.r.random() < .6: s.put('dr', pick_rr(S, s), b, 1.75 if b % 2 else 3.75, .1, .05)
        for i in range(8 if quiet else 16):
            x = i / 2 if quiet else i / 4
            if x >= 4: break
            if quiet or i % 2 == 0 or s.r.random() < .42: s.put('dr', pick_rr(H, s), b, x, .17 * s.v(1 if i % 4 == 2 else .62 if i % 2 == 0 else .35, .15), .3)
        if b % 4 == 3: s.put('dr', O, b, 3.5, .12, .3)
    for b in (14, 6): s.put('dr', ride(2), b, 0, .16, -.35)
    n = int(s.dur * SR); t = np.arange(n) / SR
    crk = np.zeros((n, 2)); k = s.r.integers(0, n - 60, int(s.dur * 9)); [crk.__setitem__((slice(i, i + 40), slice(None)), crk[i:i + 40] + (s.r.choice([-1, 1]) * s.r.pareto(2.5) * .010 * np.exp(-np.arange(40) / s.r.uniform(2, 9)))[:, None] * [s.r.uniform(.3, 1), s.r.uniform(.3, 1)]) for i in k]
    hiss = np.stack([sos(sos(s.r.standard_normal(n), 'highpass', 900), 'lowpass', 6500, 1) for _ in (0, 1)], 1) * .0022; crk = np.clip(crk, -.09, .09)
    e = s.bus('ep').x; e = np.tanh(svf(shelf(e, 1500, 5), 5200.) * 1.3) / 1.3; tr = .16 * np.sin(2 * np.pi * 4.1 * t); e = np.stack([e[:, 0] * (1 + tr), e[:, 1] * (1 - tr)], 1); e = chorus(e, .5, mix=.3)
    ba = comp(s.bus('bass').x, -20, 3, .01, .12); dr = s.bus('dr').x; dr = np.tanh(sos(dr, 'lowpass', 7800) * 1.5) / 1.35; me = shelf(s.bus('mel').x + s.bus('gtr').x, 1800, 4)
    rv = reverb(e * .16 + me * .34 + dr * .05, t60=1.5, bright=3500, seed=4) + delay(me * .22, Q * .75, .35)
    mix = wow(e * .95 + ba * .95 + me + dr * .95 + rv, .0011) ; mix = shelf(sos(mix, 'lowpass', 12500, 1), 8000, -2) + 2.2 * crk + hiss
    mix = shelf(peak(mix, 2400, 4.5, .55), 85, -2, False); fo = np.interp(t, [0, .3, s.dur - 3.6, s.dur - .1], [0, 1, 1, 0]); return master(mix * fo[:, None], -16.5)

def slow_ferry():
    s = Song(104, 42, 3, tail=3.0, seed=23); Q = s.q
    V = dict(Bb=[57, 60, 62, 65], Gm=[58, 62, 65, 69], Cm=[58, 62, 63, 67], F13=[57, 62, 63, 67], Dm=[57, 60, 65], G7=[59, 65, 68], Am5=[55, 60, 63, 67], D7=[54, 60, 63, 69], C13=[58, 64, 69], Eb=[55, 58, 62, 65], Ed=[55, 58, 61, 64], BbF=[58, 62, 65, 69], F7=[57, 63, 66])
    form = 'Bb Bb Gm Gm Cm F13 Dm G7 Cm Cm Am5 D7 Gm C13 Cm F7'.split(); root = dict(Bb='Bb1', Gm='G1', Cm='C2', F13='F1', Dm='D2', G7='G1', Am5='A1', D7='D2', C13='C2', Eb='Eb2', Ed='E2', BbF='F2', F7='F1')
    fifth = dict(Bb='F2', Gm='D2', Cm='G2', F13='C2', Dm='A2', G7='D2', Am5='Eb2', D7='A2', C13='G2', Eb='Bb2', Ed='Bb2', BbF='Bb2', F7='C2'); seq = ['Eb', 'Ed', 'BbF', 'F7'] + form + form + ['Eb', 'Ed', 'BbF', 'G7', 'Cm', 'F7']
    for i, c in enumerate(seq):
        v = .42 if i < 4 else .46; hits = [(0, 1.3, v), (1.5, .4, v * .75)] if i % 2 == 0 else [(.5, .4, v * .8), (1.5, 1.3, v)]
        if i < 4 or i >= 40: hits = [(0, 2.8, .45)]
        chords(s, 'ep', [(0, 0, 3, V[c])], i, ep, hits, .5, spread=.45)
        nxt = root[seq[i + 1]] if i + 1 < len(seq) else 'Bb1'; r_, f_ = note(root[c]), note(fifth[c]); ap = note(nxt) + (1 if i % 3 else -1)
        if i < 4: b = [(0, 2.8, r_, .6)]
        elif i % 2: b = [(0, .95, r_, .72), (1, .95, f_, .55), (2, .9, ap, .58)]
        else: b = [(0, 1.9, r_, .72), (2, .9, f_, .55)] if i % 4 else [(0, 1.45, r_, .72), (1.5, .45, f_, .45), (2, .9, r_ + 12 if r_ < 34 else f_, .55)]
        s.mel('bass', b, i, upright, 1.0)
    chords(s, 'ep', [(0, 0, 3, [57, 60, 62, 67])], 42, ep, [(0, 5, .42)], .5, strum=.05); s.mel('bass', line('Bb1:5', .6), 42, upright)
    m1 = 'D5:2 C5:1 | r:.5 Bb4:.5 A4:1 F4:1 | Bb4:2 A4:1 | G4:2.5 r:.5 | Eb5!:2 D5:1 | C5:1 A4:1 G4:1 | F4:1 A4:1 C5:1 | B4!:1.5 Ab4:1.5 | G4:1 C5:1 Eb5:1 | G5!:2 F5:1 | Eb5:2 C5:1 | F#4:1 A4:1 Eb5:1 | D5:2 Bb4:1 | E5:2 D5:1 | Eb5:1 D5:1 C5:1 | A4:2 r:1'
    m2 = 'F5!:1 D5:.5 C5:.5 D5:1 | Bb4:1.5 A4:.5 F4:1 | r:.5 G4:.5 Bb4:.5 D5:.5 F5:1 | D5:2.5 r:.5 | r:.5 C5:.5 Eb5:.5 G5:.5 Bb5!:1 | A5:1 G5:.5 F5:.5 D5:1 | F5:1.5 E5:.5 C5:1 | Ab5:1 F5:.5 D5:.5 B4:1 | C5:.5 D5:.5 Eb5:1 G5:1 | F5:.5 Eb5:.5 D5:1 C5:1 | Eb5!:1.5 D5:.5 C5:1 | A4:.5 C5:.5 Eb5:1 F#5:1 | G5!:2 D5:1 | E5:1 D5:.5 Bb4:.5 A4:1 | G4:.5 Bb4:.5 D5:1 Eb5:1 | C5:1.5 A4:.5 r:1'
    co = 'G5!:2 F5:1 | E5:2 Db5:1 | D5:1.5 F5:.5 Bb4:1 | B4:1 D5:1 F5:1 | Eb5:1.5 D5:.5 G4:1 | A4:1 C5:1 Eb5:1 | D5:4'
    vb = lambda f, d, v: vibes(f, d + 1.4, v, hold=d + .3, hard=.4)
    s.mel('gtr', line(m1, .72), 4, jazzgtr, .68, -.15, leg=.96); s.mel('vib', line(m2, .6), 20, vb, .55, .22); s.mel('gtr', line(co, .68), 36, jazzgtr, .66, -.15)
    s.mel('gtr', line('r:12 | Bb3:1 C4:1 D4:1 | r:3 | r:.5 G4:.5 F4:1 Eb4:1', .4), 20, jazzgtr, .35, -.2)
    for b in range(4, 42):                                       # brushes: a swirl, taps on 2 and 3, feathered kick, ride later
        s.put('dr', brush(Q * 1.5, .5), b, 0, .16, -.1); s.put('dr', brush(Q * 1.3, .4), b, 1.5, .13, .15)
        for x, v in ((1, .5), (2, .62)): s.put('dr', snare(.2, .35, .5, .05, 205, 6500), b, x, .2 * s.v(v), .05)
        s.put('dr', kick(.3, 52, 90, .02, .1, .03, 1), b, 0, .3 * s.v(.8), 0)
        if b >= 20:
            for x, v in ((0, .8), (1, .7), (1.67, .4), (2, .75)): s.put('dr', ride(5), b, x, .11 * s.v(v), .35)
        else: s.put('dr', hat(.05, seed=3), b, 1, .12, .3); s.put('dr', hat(.05, seed=3), b, 2.67, .06, .3)
    s.put('dr', cym(3, 350, 9000, 150, 1.1, .1, 8), 42, 0, .12, .2); s.put('dr', cym(2.4, 350, 9000, 150, .9, .1, 8), 20, 0, .1, .2)
    t = np.arange(int(s.dur * SR)) / SR; tr = .2 * np.sin(2 * np.pi * 3.7 * t); e = s.bus('ep').x; e = shelf(np.stack([e[:, 0] * (1 + tr), e[:, 1] * (1 - tr)], 1), 1500, 4); ba = comp(s.bus('bass').x, -20, 3, .01, .15)
    me = shelf(s.bus('gtr').x + s.bus('vib').x, 1800, 3); dr = s.bus('dr').x; rv = reverb(e * .2 + me * .3 + dr * .3 + ba * .04, t60=1.9, bright=4500, seed=8)
    mix = e * .85 + ba + me + dr * 1.15 + rv; return master(mix * np.interp(t, [0, .02, s.dur - 2, s.dur - .05], [0, 1, 1, 0])[:, None], -17, tilt=1)

# ------------------------------------------------------------------ Night Line
def last_tram(full=True):
    s = Song(120, 40, swing=.10, tail=1.5, seed=31); Q = s.q; n = int(s.dur * SR); t = np.arange(n) / SR
    Ch = [[56, 60, 63, 67], [56, 60, 61, 65], [56, 60, 63, 65], [55, 58, 62, 65]]; R = [29, 34, 37, 36]      # Fm9 Bbm9 Dbmaj9 Cm11
    def stab(f, d, v): m = int((d + .5) * SR); tt = np.arange(m) / SR; x = sum(saw(f * 2 ** (c / 1200), m) for c in (-7, 6)) * .3 + .35 * square(f / 1, m, .35) * .5 + .3 * np.sin(2 * np.pi * f * tt); return lp4(x, 700 + 5200 * v * np.exp(-tt / .16), .9) * adsr(m, .003, .22, .35, .16, d) * v
    hits = [(.75, .28, .75), (1.5, .35, .9), (2.75, .25, .7), (3.5, .2, .55)]
    for b in range(40):
        g = np.interp(b, [0, 4, 20, 23, 24, 36, 40], [.5, .9, .9, .55, 1, 1, .5]); hh = hits if b % 2 == 0 else hits[:3] + [(3.25, .4, .85)]
        if b >= 39: hh = [(0, 1.5, .6)]
        chords(s, 'stab', [(0, 0, 4, Ch[b % 4])], b, stab, [(a, d, v * g) for a, d, v in hh], .34, strum=0, spread=.5)
    def bass(f, d, v): m = int((d + .12) * SR); tt = np.arange(m) / SR; x = .55 * saw(f, m, ph=0) + .35 * square(f, m, .5, 0); return (lp4(x, 170 + 900 * v * np.exp(-tt / .09), 1.0) * 1.0 + .55 * np.sin(2 * np.pi * f * tt)) * adsr(m, .004, .25, .7, .05, d) * v
    pat = [(.5, .45, 0, .8), (1.5, .22, 0, .7), (1.75, .5, 12, .6), (2.5, .45, 0, .85), (3.25, .2, 7, .55), (3.5, .4, 10, .7)]; pat2 = [(.5, .45, 0, .8), (1.25, .2, 0, .5), (1.5, .5, 0, .8), (2.5, .45, 12, .7), (3, .2, 10, .55), (3.5, .45, 7, .75)]
    for b in range(4, 38):
        if 20 <= b < 24: s.mel('bass', [(0, 3.7, R[b % 4], .55)], b, bass, .5); continue
        s.mel('bass', [(x, d, R[b % 4] + o - (12 if R[b % 4] + o > 45 else 0), v) for x, d, o, v in (pat if b % 2 == 0 else pat2)], b, bass, .62, hum=.002)
    pl = lambda f, d, v: vibes(f, .9, v, depth=0, hard=1.4) * .7 + string(f, .9, v, t60=.9, thf=.2, soft=.5e-3) * .5
    A = 'r:.75 C5:.5 Eb5:.75 G5!:1 F5:.5 Eb5:.5 | r:.75 Db5:.5 F5:.75 Ab5!:1 G5:.5 F5:.5 | r:.75 C5:.5 Eb5:.75 F5!:1 Eb5:.5 C5:.5 | Bb4:.75 C5:.75 D5:.5 F5:1 G5:1'; B = 'Ab5!:1.5 G5:.5 F5:.75 Eb5:.75 C5:.5 | F5!:1.5 Eb5:.5 Db5:.75 C5:.75 Ab4:.5 | Eb5!:1.5 F5:.5 C5:.75 Ab4:.75 C5:.5 | D5:1 Eb5:.5 F5:.5 G5:1.5 r:.5'
    for b, m, v in ((12, A, .55), (16, A, .6), (20, B, .4), (24, A, .62), (28, B, .66), (32, B, .62)): s.mel('mel', line(m, v), b, pl, .5, -.1, hum=.002)
    def pad(ms, d, v): m = int(d * SR); x = np.zeros((m, 2)); [x.__setitem__((slice(None), c), x[:, c] + saw(mtof(k) * 2 ** (dt / 1200), m)) for k in ms for c, dt in ((0, -9), (0, 4), (1, 9), (1, -4))]; return x * v / len(ms) * adsr(m, .5, 1, .9, .7)[:, None]
    for b in range(8, 40, 2):
        for k in (0, 1): s.bus('pad').add(pad([c - 12 if i == 0 else c for i, c in enumerate(Ch[(b + k) % 4])] + [Ch[(b + k) % 4][1] + 12], 2 * Q * 2 + .7, .22), s.t(b + k, 0, 0))
    pd = s.bus('pad').x; pd = lp4(pd, np.interp(t / (4 * Q), [8, 16, 20, 23.8, 24, 36, 40], [800, 1600, 1500, 5500, 2200, 2800, 600]))
    K = kick(.42, 43.65, 185, .024, .17, .22, 1.7); C = [clap(.24) * .8 + snare(.24, .2, .7, .07, 210) * .4 for _ in range(3)]; H = [hat(.05, seed=i) for i in range(3)]; O = hat(open_=True, seed=6); SH = [shaker(.08) for _ in range(4)]; RM = [rim(1650), rim(1900)]; kt = []
    for b in range(40):
        four = b < 20 or b >= 24
        if four:
            for x in range(4):
                if b == 39 and x: break
                s.put('kick', K, b, x, .9, 0, 0); kt.append((b * 4 + x) * Q)
        if (4 <= b < 20 or 24 <= b < 38):
            for x in (1, 3): s.put('dr', pick_rr(C, s), b, x, .42, 0, .001)
        if b >= 2 and four and b < 39: [s.put('dr', O[:int(.2 * SR)], b, x + .5, .2 * s.v(1), .15, .001) for x in range(4)]
        if (b >= 8 and four and b < 38) or 22 <= b < 24: [s.put('dr', pick_rr(SH, s), b, i / 4, .16 * s.v([.6, .35, 1, .45][i % 4], .12), -.35, .002) for i in range(16)]
        if 24 <= b < 36: [s.put('dr', pick_rr(H, s), b, x, .1 * s.v(1), .4, .002) for x in (.25, .75, 1.75, 2.25, 3.25, 3.75)]
        if b >= 12 and four and b < 38: [s.put('dr', RM[i % 2], b, x, .14 * s.v(v), .45 - .9 * (i % 2)) for i, (x, v) in enumerate(((.75, .8), (2.25, .6), (3.5, 1), (3.75, .5)))]
        if b in (19, 35): [s.put('dr', snare(.2, .5, .6, .07), b, 3 + i / 4, .22 * v, .1) for i, v in enumerate((.4, .6, .8, 1))]
    r = int(2 * 4 * Q * SR); nz = svf(noise(r), np.geomspace(400, 9000, r), 1.5, 'bp') * np.linspace(0, 1, r) ** 2; s.bus('fx').add(nz, 22 * 4 * Q, .16); [s.bus('fx').add(cym(3, 400, 11000, 160, 1.0, .5, 4), b * 4 * Q, .22, .1) for b in (4, 12, 24, 32)]
    kt = np.array(kt); sc = np.ones(n)
    for k in kt: i = int(k * SR); m = min(int(.34 * SR), n - i); sc[i:i + m] = np.minimum(sc[i:i + m], 1 - .72 * (1 - np.clip(np.arange(m) / m, 0, 1) ** .8) ** 1.4)
    st = chorus(s.bus('stab').x, .4, mix=.4); me = s.bus('mel').x; dr = s.bus('dr').x; ba = sos(s.bus('bass').x, 'highpass', 32)
    st = svf(st, np.interp(t / (4 * Q), [0, 4, 12, 20, 23.9, 24, 36, 39], [700, 2400, 5000, 5000, 1500, 7000, 6000, 900]))
    dl = delay(me * .45 + st * .14, .75 * Q, .45, 7, 3000); rv = reverb(st * .22 + me * .3 + dr * .09 + pd * .3 + s.bus('fx').x * .4, t60=2.4, bright=5000, seed=3)
    S = sc[:, None]; st = shelf(st, 2500, 4); mix = s.bus('kick').x * .72 + ba * .75 * S ** 1.1 + st * 1.75 * S + pd * .85 * S + shelf(me, 2500, 4) * .95 * (.5 + .5 * S) + dr * 1.55 + (dl + rv) * (.35 + .65 * S) + s.bus('fx').x * S
    return master(mix * np.interp(t, [0, .005, s.dur - 1.5, s.dur - .05], [0, 1, 1, 0])[:, None], -14.5, tilt=.5)

def coast_road():
    s = Song(98, 32, tail=2.2, seed=41); Q = s.q; n = int(s.dur * SR); t = np.arange(n) / SR
    A = [([54, 57, 61, 64], 30), ([54, 57, 61, 62], 26), ([52, 57, 59, 61], 33), ([52, 56, 59, 64], 28)]; B = [([54, 57, 59, 62], 35), ([52, 56, 59, 61], 37), ([54, 57, 61, 62], 38), ([54, 57, 59, 64], 28)]
    pr = [A[i % 4] for i in range(12)] + [B[i % 4] for i in range(8)] + [A[i % 4] for i in range(12)]; pr[19] = ([52, 56, 59, 64], 28)
    def pad(ms, d, v): m = int(d * SR); x = np.zeros((m, 2)); [x.__setitem__((slice(None), c), x[:, c] + saw(mtof(k) * 2 ** (dt / 1200), m)) for k in ms for c, dt in ((0, -8), (0, 5), (1, 8), (1, -5))]; return x * v / len(ms) * adsr(m, .25, 1, .92, .5)[:, None]
    for b, (c, r_) in enumerate(pr): s.bus('pad').add(pad([c[0] - 12] + c, 4 * Q + .5, .5), b * 4 * Q)
    s.bus('pad').add(pad([42, 54, 57, 61, 64], 4 * Q + 1.5, .5), 32 * 4 * Q)
    pd = lp4(s.bus('pad').x, np.interp(t / (4 * Q), [0, 4, 12, 18, 20, 28, 32], [700, 1500, 1900, 2600, 2000, 2600, 700]) * (1 + .12 * np.sin(2 * np.pi * .11 * t))); pd = chorus(pd, .45, .0028, mix=.6)
    def bass(f, d, v): m = int((d + .05) * SR); tt = np.arange(m) / SR; x = saw(f * 1.003, m) * .4 + saw(f * .997, m) * .4 + .35 * square(f / 2 if f > 60 else f, m, .5, 0); return np.tanh(lp4(x, 220 + 1700 * v * np.exp(-tt / .07), 1.15) * 1.4) * adsr(m, .003, .2, .55, .03, d) * v
    for b, (c, r_) in enumerate(pr):
        if b < 4 and b % 4 < 2 and b < 2: continue
        for i in range(8): o = 12 if i in (3, 6) else 0; s.mel('bass', [(i / 2, .36, r_ + o + (12 if r_ < 28 else 0), .85 if i % 2 == 0 else .68)], b, bass, .5, hum=.001)
    s.mel('bass', [(0, 3, 30, .8)], 32, bass, .5)
    arp = lambda f, d, v: (lambda m, x: lp4(x, 600 + 3200 * v * np.exp(-np.arange(m) / SR / .1), 1.1) * adsr(m, .002, .1, .15, .06, d) * v)(int((d + .15) * SR), square(f, int((d + .15) * SR), .3) * .6 + saw(f * 1.004, int((d + .15) * SR)) * .4)
    for b, (c, r_) in enumerate(pr):
        if b < 2 or 12 <= b < 16: continue
        L = [c[0], c[1], c[2], c[3], c[2] + 12, c[3], c[2], c[1]]
        for i in range(16): s.mel('arp', [(i / 4, .2, L[i % 8] + 12, .55 + .25 * (i % 4 == 0))], b, arp, .24, .35 * np.sin(i * .8), hum=.001)
    def lead(seq, b0, g, tr=0):                                  # one continuous voice with glide, vibrato and an open filter
        m = int((seq[-1][0] + seq[-1][1]) * Q * SR) + int(.4 * SR); f = np.zeros(m); a = np.zeros(m); cur = None
        for b, d, k, v in seq:
            i, j = int(b * Q * SR), int((b + d) * Q * SR); f[i:] = mtof(k + tr); a[i:max(i + 1, j - int(.03 * SR))] = v; a[j - int(.03 * SR):] = 0
        f = np.exp(signal.lfilter([1 - np.exp(-1 / .022 / SR)], [1, -np.exp(-1 / .022 / SR)], np.log(f / f[0]))) * f[0]; a = signal.lfilter([.0018], [1, -.9982], a); tt = np.arange(m) / SR
        vb = signal.lfilter([5e-5], [1, -.99995], (a > .3) * 1.0); f = f * 2 ** (np.sin(2 * np.pi * 5.4 * tt) * 16 * vb / 1200)
        x = saw(f * 1.004, m, 0) * .4 + saw(f * .996, m, .4) * .4 + square(f, m, .5, 0) * .3; s.bus('lead').add(lp4(x, 900 + 3600 * a, 1.0) * a, b0 * 4 * Q, g, 0)
    l1 = line('C#5!:1.5 B4:.5 A4:1 F#4:1 | A4:1.5 B4:.5 C#5:2 | E5!:1.5 C#5:.5 B4:1 A4:1 | B4:3 r:1 | C#5!:1.5 E5:.5 F#5:2 | E5:1 C#5:1 A4:2 | B4:1 C#5:1 E5:2 | G#5!:1.5 F#5:.5 E5:1.5 r:.5', .7)
    l2 = line('D5!:1.5 C#5:.5 F#5:2 | E5:1 G#4:1 B4:2 | F#5!:1.5 E5:.5 C#5:1 A4:1 | B4:2 E5:1 F#5:1 | D5!:1 F#5:1 A5:2 | G#5:1.5 F#5:.5 E5:1 C#5:1 | F#5!:1.5 E5:.5 D5:1 C#5:1 | B4:2 G#4:1 E5:1', .72)
    lead(l1, 4, .3); lead(l2, 12, .3); lead(l1, 20, .33); lead([(b, d, m - 4 if (m % 12) not in (1, 8) else m - 3, v) for b, d, m, v in l1], 20, .14); lead(line('C#5:1.5 B4:.5 A4:1 F#4:1 | A4:1.5 B4:.5 C#5:2 | B4:2 A4:2 | G#4:3 r:1 | F#4:3.5', .55), 28, .26)
    K = kick(.4, 46.25, 205, .02, .14, .35, 2.0); S = [snare(.32, 1.1, .9, .12, 196, 9500) + .5 * clap(.32) for _ in range(3)]; H = [hat(.05, seed=i + 20) for i in range(3)]; O = hat(open_=True, seed=26)
    tom = lambda f: kick(.5, f, f * 1.7, .05, .17, .15, 1.4)
    for b in range(2, 32):
        if b < 4: [s.put('kick', K, b, x, .85, 0, 0) for x in (0, 2)]; continue
        for x in ((0, 2, 2.5) if b % 2 == 0 else (0, 1.5, 2)): s.put('kick', K, b, x, .9, 0, 0)
        if not 12 <= b < 14: [s.put('sn', pick_rr(S, s), b, x, .62, 0, .001) for x in (1, 3)]
        [s.put('dr', pick_rr(H, s), b, i / 2, .19 * s.v(.8 if i % 2 == 0 else 1), .25, .001) for i in range(8)]; s.put('dr', O, b, 3.5, .14, .25)
        if b in (3, 11, 19, 27): [s.put('sn', tom(f), b, x, .5, p, .001) for x, f, p in ((2.5, 165, -.4), (2.75, 165, -.3), (3, 125, 0), (3.25, 125, .1), (3.5, 92, .4), (3.75, 92, .4))]
    [s.bus('dr').add(cym(3.2, 380, 12000, 170, 1.1, .45, 9), b * 4 * Q, .24, -.2) for b in (4, 12, 20, 28, 32)]; s.put('kick', K, 32, 0, .9)
    sn = s.bus('sn').x; room = reverb(sn, t60=1.1, bright=7000, seed=12, pre=.004); g = np.zeros(n)                     # gated room on the snare
    for b in range(4, 32):
        for x in (1, 3): i = int((b * 4 + x) * Q * SR); j = min(n, i + int(.27 * SR)); g[i:j] = 1
        if b in (11, 19, 27): g[int((b * 4 + 2.5) * Q * SR):int((b * 4 + 4.2) * Q * SR)] = 1
    room = np.tanh(room * 1.6) * signal.lfilter([.004], [1, -.996], g)[:, None] * .55
    le = s.bus('lead').x; ar = s.bus('arp').x; dl = delay(le * .4 + ar * .3, .75 * Q, .42, 7, 3200); rv = reverb(le * .28 + ar * .15 + pd * .18 + s.bus('dr').x * .1 + sn * .08, t60=2.6, bright=5500, seed=5)
    kick_ = s.bus('kick').x; duck = comp(np.ones((n, 2)), -30, 2.2, .004, .14, 4, key=kick_)
    mix = kick_ * 1.0 + s.bus('bass').x * duck + pd * .85 * duck + ar + le + sn * .9 + room + s.bus('dr').x + dl + rv
    return master(mix * np.interp(t, [0, .3, s.dur - 2.6, s.dur - .05], [0, 1, 1, 0])[:, None], -14.5, tilt=1)

# ------------------------------------------------------------------ Kitchen Radio
def cinnamon():
    s = Song(130, 40, tail=2.6, seed=53); Q = s.q; n = int(s.dur * SR); t = np.arange(n) / SR
    C = dict(G=([59, 62, 66, 69], 'G2', 'D2'), Bm=([57, 62, 66], 'B2', 'F#2'), E7=([56, 62, 65], 'E2', 'B2'), Am=([55, 60, 64, 71], 'A2', 'E2'), D13=([60, 66, 71], 'D3', 'A2'), D7=([60, 63, 66], 'D3', 'A2'), Bb=([56, 62, 67], 'Bb2', 'F2'), G69=([59, 64, 69], 'G2', 'D2'), Eb=([55, 62, 65], 'Eb3', 'Bb2'))
    F = 'G G Bm E7 Am Am D13 D7 Bm Bb Am D13 G69 Eb Am D7'.split(); seq = ['Am', 'D13', 'G69', 'D7'] + F + F + ['Am', 'D7', 'G69', 'G69']
    pat = ([0, 3, 6], [2, 5, 7])                                  # chord hits in eighths, a two-bar clave
    for i, c in enumerate(seq):
        ms, r_, f_ = C[c]; nx = C[seq[min(i + 1, 39)]][0]
        for e in pat[i % 2]:
            v = .62 if e in (0, 3, 2) else .54; q = nx if e == 7 else ms; d = .42 if e != 7 else .9
            for k, m in enumerate(q): s.bus('gtr').add(nylon(mtof(m), d * Q if i < 39 else 4, s.v(v)), s.t(i, e / 2) + k * s.r.uniform(.002, .008), .56, -.28)
            if i == 39: break
        for x, p, v in ((0, r_, .72), (2, f_, .6)): s.mel('gtr', [(x, 1.7, note(p), v)], i, nylon, .5, -.28)
        lo = lambda p: note(p) - 12 if note(p) - 12 >= 28 else note(p)
        if i >= 4: s.mel('bass', [(0, 1.35, lo(r_), .72), (1.5, .42, lo(f_), .5), (2, 1.35, lo(f_), .66), (3.5, .42, lo(C[seq[min(i + 1, 39)]][1]) if i % 2 else lo(f_), .5)] if i < 39 else [(0, 4, lo(r_), .7)], i, upright, .95)
    m1 = 'r:1 B4:.5 D5:.5 F#5!:1 E5:1 | D5:2.5 B4:.5 A4:1 | r:1 D5:.5 F#5:.5 A5!:1 F#5:1 | F5:1.5 D5:.5 G#4:2 | r:.5 B4:.5 C5:.5 E5:.5 G5!:1 E5:1 | D5:1.5 C5:.5 B4:2 | r:1 B4:.5 C5:.5 E5:1 F#5:1 | Eb5!:1.5 C5:.5 A4:2'
    m2 = 'C#5:1.5 D5:.5 F#5:1 A5!:1 | G5:1.5 F5:.5 D5:2 | E5:1.5 G5:.5 B5!:1 G5:1 | F#5:1 E5:1 C5:1 B4:1 | D5!:1.5 E5:.5 B4:2 | G4:.5 Bb4:.5 D5:1 F5:1 D5:1 | C5:1.5 B4:.5 G4:1 E4:1 | F#4:1 A4:1 C5:1 Eb5:1'
    ld = lambda f, d, v: nylon(f, d, min(1, v * 1.15)) * 1.15; fl = lambda f, d, v: flute(f, d * .94, v, slide=.35)
    s.mel('lead', line(m1, .74), 4, ld, .82, .18, hum=.009); s.mel('lead', line(m2, .76), 12, ld, .82, .18, hum=.009); s.mel('fl', line(m1, .62), 20, fl, .5, .2, hum=.009); s.mel('fl', line(m2, .64), 28, fl, .5, .2, hum=.009)
    s.mel('lead', line('r:2 G4:.5 B4:.5 D5:1 | r:4 | r:2 A4:.5 D5:.5 F#5:1 | r:4 | r:2 E4:.5 G4:.5 B4:1 | r:4 | r:4 | F#4:1 A4:1 C5:1 Eb5:1', .5), 20, ld, .55, -.05)
    s.mel('lead', line('B4:1.5 C5:.5 E5:1 G5:1 | F#5:1 Eb5:1 C5:1 A4:1 | B4:1 D5:1 E5:1 A5:1 | G5:4', .66), 36, ld, .8, .18); s.mel('fl', line('r:12 | B5:3.6', .42), 36, fl, .4, .2)
    SH = [shaker(.1) for _ in range(5)]; RM = [rim(1500), rim(1530)]; KK = kick(.3, 49, 90, .02, .1, .02, 1)
    for b in range(2, 39):
        for i in range(8): s.put('dr', pick_rr(SH, s), b, i / 2 - .02, .22 * s.v([1, .55, .75, .55][i % 4], .1), .4); s.put('dr', pick_rr(SH, s), b, i / 2 + .23, .22 * .3 * s.v(1, .2), .4)
        if b >= 4:
            for e in ((0, 3, 6) if b % 2 == 0 else (2, 5)): s.put('dr', pick_rr(RM, s), b, e / 2, .2 * s.v(.9), -.45)
            for x, v in ((0, .7), (1.5, .4), (2, .8), (3.5, .4)): s.put('dr', KK, b, x, .34 * s.v(v), 0)
        if b >= 20: [s.put('dr', ride(7), b, x, .055 * s.v(1), .5) for x in (0, 1, 2, 3)]
    tri = modal(int(1.2 * SR), [2480, 5120, 7730, 10400], [.4, .5, .4, .2], [.5, .4, .3, .2]) * .3; [s.put('dr', tri, b, 3 if b % 4 == 3 else 1, .12, .6) for b in range(20, 38, 2)]
    g = s.bus('gtr').x; l = s.bus('lead').x; f = s.bus('fl').x; g = sos(g, 'highpass', 90); l = comp(l, -20, 2.5, .008, .12) * 1.25; ba = comp(s.bus('bass').x, -20, 3, .01, .12)
    rv = reverb(g * .16 + l * .24 + f * .34 + s.bus('dr').x * .14, t60=1.35, bright=6500, seed=21, size=.8); dl = delay((l + f) * .1, Q * 1.5, .3, 4)
    mix = shelf(g, 5000, 3) * 1.0 + shelf(l, 4500, 3) + f + ba * .9 + s.bus('dr').x + rv + dl; return master(mix * np.interp(t, [0, .003, s.dur - 1.6, s.dur - .05], [0, 1, 1, 0])[:, None], -16, tilt=2)

def open_window():
    s = Song(106, 33, tail=2.6, seed=67); Q = s.q; n = int(s.dur * SR); t = np.arange(n) / SR
    # voicings string by string (low to high), capo-less open shapes in C
    C = dict(C=[48, 52, 55, 60, 64], GB=[47, 50, 55, 62, 67], Am=[45, 52, 57, 60, 64], F=[41, 53, 57, 60, 64], CE=[40, 52, 55, 60, 67], Dm=[50, 57, 62, 65, 69], G=[43, 50, 55, 59, 67], Gs=[43, 50, 55, 60, 62], Em=[40, 52, 55, 59, 64], Fm=[41, 53, 56, 60, 67])
    A = 'C GB Am F CE Dm G G'.split(); B = 'Am Em F C Dm Em F Gs'.split(); seq = ['C', 'F', 'C', 'Gs'] + A + B + A + ['F', 'Fm', 'C', 'G', 'C']
    trav = [(0, 0, .75), (.5, 3, .5), (1, 2, .6), (1.5, 4, .62), (2, 1, .68), (2.5, 3, .52), (3, 2, .58), (3.5, 4, .5)]
    for b, c in enumerate(seq):
        v = C[c]
        if b == 32: [s.mel('gtr', [(k * .09, 6, m, .7)], b, steel, .55, -.2) for k, m in enumerate(v)]; break
        for x, k, ve in trav: s.mel('gtr', [(x, 1.9 if k < 2 else 1.4, v[k], ve)], b, steel, .55, -.22, hum=.005)
        if b >= 12:                                             # second guitar strums from the bridge on
            for x, up, ve in ((0, 0, .55), (1, 0, .4), (1.5, 1, .32), (2.5, 1, .36), (3, 0, .46), (3.5, 1, .3)):
                for i, m in enumerate((v[1:][::-1] if up else v[1:])): s.bus('str').add(steel(mtof(m + 12 if m < 55 else m), .5 * Q if x != 3.5 else .3 * Q, s.v(ve)), s.t(b, x) + i * .009, .24, .5)
        r_ = v[0] - 12 if v[0] - 12 >= 28 else v[0]
        if b >= 4: s.mel('bass', [(0, 1.4, r_, .7), (1.5, .45, r_, .45), (2, 1.4, r_ + 7 if r_ < 36 else r_, .62), (3.5, .4, r_, .45)], b, upright, .95)
    s.mel('bass', line('C2:5', .7), 32, upright, .95)
    m1 = 'E5:1 G5!:1 E5:.5 D5:.5 C5:1 | D5:1.5 B4:.5 G4:2 | C5:1 E5:1 A5!:1 G5:1 | F5:.5 E5:.5 C5:1 A4:1.5 r:.5 | G4:.5 C5:.5 E5:1 G5!:1 E5:1 | F5:1.5 E5:.5 D5:1 A4:1 | B4:1 D5:1 G5!:1.5 F5:.5 | D5:3 r:1'
    m2 = 'E5!:1.5 C5:.5 A4:1 C5:1 | B4:1.5 G4:.5 E4:2 | A4:1 C5:1 F5!:1 E5:1 | G5:2.5 r:.5 E5:1 | F5!:1.5 E5:.5 D5:1 F5:1 | E5:1.5 D5:.5 B4:2 | C5:1 F5:1 A5!:1 G5:1 | G5:1 F5:.5 D5:.5 C5:1 D5:1'
    wh = lambda f, d, v: flute(f * 2, d * .92, v * .8, slide=.6); gl = lambda f, d, v: glock(f * 2, 1.6, v)
    s.mel('gk', line(m1, .55), 4, gl, .42, .3); s.mel('wh', line(m1, .5), 4, wh, .32, .1); s.mel('wh', line(m2, .6), 12, wh, .38, .1); s.mel('gk', line(m1, .6), 20, gl, .45, .3); s.mel('wh', line(m1, .62), 20, wh, .38, .1); s.mel('gk', line('A5:1 C5:1 F5:1 A5:1 | Ab5:1 F5:1 C5:1 Ab4:1 | G4:1 C5:1 E5:1 G5:1 | F5:1 D5:1 B4:1 G4:1 | C5:4', .5), 28, gl, .42, .3)
    s.mel('wh', line('C5:4 | C5:4 | G5:3.5', .45), 28, wh, .3, .1)
    KK = kick(.35, 49, 120, .025, .12, .08, 1.2); CL = [clap(.25) for _ in range(4)]; TB = [cym(.16, 6000, 14000, 40, .035, .5, i) for i in range(4)]
    for b in range(4, 32):
        for x in ((0, 2) if b < 12 else (0, 1.5, 2)): s.put('dr', KK, b, x, .55 * s.v(.8 if x != 1.5 else .5), 0)
        if b >= 12 and b < 30: [s.put('dr', pick_rr(CL, s), b, x, .24, .12 * (-1) ** i, .008) for i, x in enumerate((1, 3)) for _ in (0, 1)]
        for i in range(8): s.put('dr', pick_rr(TB, s), b, i / 2, .2 * s.v([.4, .3, 1, .35][i % 4], .12), -.4)
    g = sos(s.bus('gtr').x, 'highpass', 70); st = sos(s.bus('str').x, 'highpass', 180); me = s.bus('gk').x + s.bus('wh').x; ba = comp(s.bus('bass').x, -20, 3, .01, .12); g = comp(g, -20, 2, .012, .14) * 1.2
    rv = reverb(g * .15 + st * .15 + me * .3 + s.bus('dr').x * .16, t60=1.4, bright=7000, seed=31, size=.8); mix = shelf(g, 5000, 2) + st + me * .95 + ba * .9 + s.bus('dr').x + rv
    return master(mix * np.interp(t, [0, .003, s.dur - 1.6, s.dur - .05], [0, 1, 1, 0])[:, None], -16, tilt=2)

# ------------------------------------------------------------------ the busker
def busker():
    s = Song(74, 18, tail=1.6, seed=71); Q = s.q
    # thumb: (string bass, alternate); fingers fill; melody on top. E minor, 16ths flowing
    P = [('E2', 'B2', [55, 59, 64]), ('C3', 'G2', [55, 60, 64]), ('G2', 'D3', [55, 59, 62]), ('D3', 'A2', [57, 62, 66]), ('E2', 'B2', [55, 59, 64]), ('C3', 'G2', [55, 60, 64]), ('A2', 'E3', [57, 60, 64]), ('B2', 'F#2', [57, 59, 63]),
         ('C3', 'G2', [55, 60, 64]), ('D3', 'A2', [57, 62, 66]), ('B2', 'F#2', [57, 62, 66]), ('E2', 'B2', [55, 59, 64]), ('A2', 'E3', [57, 60, 64]), ('D3', 'A2', [57, 60, 66]), ('G2', 'D3', [55, 59, 62]), ('B2', 'F#2', [57, 59, 63]), ('C3', 'G2', [55, 59, 64]), ('E2', 'B2', [55, 59, 64])]
    M = 'B4!:1.5 G4:.5 F#4:.5 G4:.5 B4:1 | E5!:1.5 D5:.5 B4:1 G4:1 | B4:1.5 A4:.5 G4:.5 A4:.5 B4:1 | A4!:2 F#4:1 D4:1 | B4!:1.5 G4:.5 F#4:.5 G4:.5 B4:1 | E5:1 G5!:1 E5:.5 D5:.5 B4:1 | C5:1.5 B4:.5 A4:1 E4:1 | F#4:1 A4:.5 B4:.5 D#5:2 | \
         G5!:1.5 F#5:.5 E5:1 D5:1 | F#5:1.5 E5:.5 D5:1 A4:1 | D5:1 F#5!:1 D5:.5 C#5:.5 B4:1 | G4:1 B4:1 E5:2 | E5!:1.5 D5:.5 C5:1 A4:1 | C5:1 B4:.5 A4:.5 F#4:1 D4:1 | B4:1.5 G4:.5 D4:1 G4:1 | F#4:1 B4:1 A4:.5 F#4:.5 D#4:1 | E4!:1.5 G4:.5 B4:1 E5:1 | r:1 B4:3'
    rit = lambda b, x: np.interp(b * 4 + x, [0, 60, 66, 72], [0, 0, .22, .85])       # slows down at the end
    def go(b, x, m, d, v, soft=.3e-3):
        f = mtof(m); y = string(f, min(d * Q + 1.5, 4.5), s.v(v, .05), t60=5.0 * (196 / f) ** .35, thf=.75, soft=soft, noisy=.3, pick=.14, hold=d * Q, rel=.16); s.bus('g').add(body(y, .6), s.t(b, x, .006) + rit(b, x), .7, 0)
    for b, (r_, a_, f_) in enumerate(P):
        if b == 17: [go(b, i * .12, m, 5, .6 - .03 * i) for i, m in enumerate([40, 47, 52, 55, 59])]; continue
        go(b, 0, note(r_), 2.2, .78, .5e-3); go(b, 2, note(a_), 1.8, .62, .5e-3)
        for x, k, v in ((.5, 0, .36), (1, 1, .42), (1.5, 2, .34), (2.5, 1, .36), (3, 0, .4), (3.5, 2, .32)): go(b, x, f_[k], 1.2, v)
        if s.r.random() < .55: go(b, 1.75, f_[1], .8, .24)
    for b, d, m, v in line(M, .78): go(int(b // 4), b % 4, m, d * 1.05, v, .2e-3)
    x = s.bus('g').x; n = len(x); thump = np.zeros(n); t = np.arange(int(.2 * SR)) / SR; th = np.exp(-t / .03) * np.sin(2 * np.pi * 92 * t) + .2 * np.exp(-t / .006) * svf(noise(len(t)), 700., 1, 'bp')
    for b in range(4, 16):
        for bt in (1, 3): i = int(s.t(b, bt) * SR); thump[i:i + len(th)] += th * .05 * s.v(1)
    x = x + thump[:, None]; x = shelf(peak(comp(x, -22, 2.5, .01, .15), 220, -2, 1), 5000, 5); x = x + reverb(x * .10, t60=.9, bright=6000, seed=41, size=.6)
    m = x.mean(1); m = sos(np.stack([m, m], 1), 'highpass', 65); m = limit(m * db(-17 - lufs(m)), .8); return fade(m[:, 0], .002, 1.2)

TRACKS = dict(low_tide=low_tide, slow_ferry=slow_ferry, last_tram=last_tram, coast_road=coast_road, cinnamon=cinnamon, open_window=open_window, busker=busker)
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for k in sys.argv[2:] or TRACKS:
        x = TRACKS[k](); sf.write(f'{out}/{k}.wav', x, SR, 'PCM_24'); print(k, f'{len(x)/SR:.1f}s', 'stems', {n: round(float(lufs(b.x)), 1) for n, b in Song.last.b.items()}, flush=True)
