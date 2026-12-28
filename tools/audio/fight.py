"""Gunshots, blows and falls for the weapons, cut from CC0 recordings (USC sound library on archive.org).
   usage: python fight.py <dir with the wav files> <wav outdir>"""
import sys, os, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *; import soundfile as sf
IN, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
def cut(p, at, dur, hp=45, rate=1., pre=.004, out=.45):
    f = [f for f in glob.glob(f'{IN}/*.wav') if p in f][0]; x, sr = sf.read(f, dtype='float64'); x = x if x.ndim == 1 else x.mean(1); r = sr*rate; n = int(dur*SR); t = at-pre+np.arange(int(n))/SR*rate
    x = np.interp(t, np.arange(len(x))/sr, x, 0, 0) if sr == SR else signal.resample_poly(x[int(max(0, at-pre)*sr):int((at-pre+dur*rate+.05)*sr)], int(SR), int(sr*rate))[:n]; x = sos(x, 'highpass', hp, 2); return fade(x, .001, dur*out)
def thump(dur, f0=55, f1=160, dec=.07, amp=.8): n = int(dur*SR); t = np.arange(n)/SR; return amp*np.sin(2*np.pi*np.cumsum(f0+(f1-f0)*np.exp(-t/.018))/SR)*np.exp(-t/dec)
def mix(*L): n = max(o+len(x) for o, x in L); y = np.zeros(n); [y.__setitem__(slice(o, o+len(x)), y[o:o+len(x)]+x) for o, x in L]; return y
def norm(x, pk=1.): return x/np.abs(x).max()*pk
def punchy(x, drive=2.2): return np.tanh(norm(x)*drive)/np.tanh(drive)
def save(k, l, pk=-3):
    l = [norm(x-x.mean(), db(pk)) for x in l]
    if len(l) == 1: y = np.concatenate([np.zeros(int(.012*SR)), l[0], np.zeros(int(.03*SR))]); slot = None
    else:
        slot = np.ceil((max(map(len, l))/SR+.08)*20)/20; n = int(slot*SR); y = np.zeros(n*len(l))
        for i, s in enumerate(l): o = i*n+int(.03*SR); y[o:o+len(s)] = s[:n-int(.03*SR)]
    sf.write(f'{OUT}/{k}.wav', y, SR, 'FLOAT'); print(f'{k:9s} {len(y)/SR:.2f}s x{len(l)} slot {slot}')
shot = lambda x, a=.8, d=.05, f=150, drive=2.2: punchy(norm(x)+np.pad(thump(min(.3, len(x)/SR), 50, f, d, a), (0, max(0, len(x)-int(min(.3, len(x)/SR)*SR))))[:len(x)], drive)
save('gun1', [shot(cut('G35-02', t, .62), .7) for t in (9.51, 11.14, 13.74, 16.59)])
save('gun2', [shot(cut('G35-02', t, .34, rate=1.18), .5, .035, 190) for t in (9.51, 15.55, 16.59, 20.38)])
save('gun3', [shot(cut('G35-17', t, .55), .8, .05, 170, 2.6) for t in (2.33, 4.28, 6.23, 8.17)])
save('gun4', [shot(cut('R11-57', t, 1.5, 35), 1.1, .10, 120, 2.6) for t in (.24, 4.19)])
save('gun5', [shot(cut('R11-59', .48, 1.35, 35), 1.0, .08, 130, 2.6)])
save('boom', [punchy(mix((0, norm(cut('Bazooka', .01, 2.6, 25))), (0, norm(cut('G35-15', 3.10, 1.9, 25))*.8), (0, thump(1.2, 32, 95, .32, 1.3))), 2.2)])
save('reload', [mix((0, norm(cut('Loading_a_clip', 1.36, .22, 200))*.7), (int(.62*SR), norm(cut('Loading_a_clip', 4.55, .5, 150))), (int(1.25*SR), norm(cut('R12-24', .14, .5, 200))*.8))], -6)
save('pump', [cut('R12-24', .13, .62, 150), cut('Cocking_bolt', .18, .7, 150)], -6)
save('dry', [cut('G35-04', 3.68, .10, 300), cut('G35-04', 4.66, .13, 300)], -12)
save('zing', [cut('R18-09', .10, .9, 500), cut('R18-09', 3.27, .9, 500)], -9)
rng_ = np.random.default_rng(5); I = []
for k in range(4): n = int(.22*SR); t = np.arange(n)/SR; x = sos(rng_.standard_normal(n), 'bandpass', [700+200*k, 7500], 2)*(np.exp(-t/.012)+.18*np.exp(-t/.06)); [x.__setitem__(slice(o, o+300), x[o:o+300]+rng_.standard_normal(300)*np.exp(-np.arange(300)/60)*.25*rng_.random()) for o in rng_.integers(int(.02*SR), n-400, 7)]; I.append(fade(x+thump(.22, 90, 260, .02, .5), .001, .1))
save('impact', I, -8)
save('punch', [punchy(cut('R19-27', t, .32), 1.5) for t in (3.10, 5.50, 7.96)]+[punchy(cut('R15-23', t, .28), 1.5) for t in (1.32, 3.00)], -4)
save('whack', [punchy(mix((0, norm(cut('PIPE', t, .30))), (0, norm(cut('R19-27', u, .3))*.6)), 1.6) for t, u in ((.52, 3.10), (2.15, 5.5), (3.51, 7.96))], -3)
save('fall', [cut('G24-11', 2.63, .5), cut('G24-02', 8.27, .6), cut('G24-02', .36, .5)], -5)
save('oof', [cut('R15-29', t, d, 120, r) for t, d, r in ((.84, .24, 1.), (5.70, .28, 1.), (6.23, .28, 1.), (13.52, .46, 1.))], -5)
save('scream', [cut('Woman_screams', t, d, 250) for t, d in ((19.66, .5), (20.69, .6), (24.41, .6), (17.79, 1.0))], -6)
# blades, metal, glass, rockets and fire: noise and resonances made here, on top of recorded blows where flesh is hit
rn = np.random.default_rng(11); T_ = lambda d: np.arange(int(d*SR))/SR; noise = lambda d: rn.standard_normal(int(d*SR))
def sweep(d, f0, f1, q=1.4, peak_at=.4, w=.16): t = T_(d); f = f0+(f1-f0)*np.clip(t/d, 0, 1); return svf(noise(d), f, q, 'bp')*np.exp(-((t/d-peak_at)/w)**2)
def ring(d, fs, dec, seed=0): t = T_(d); r = np.random.default_rng(seed); return sum(np.sin(2*np.pi*f*t+r.uniform(0, 6))*np.exp(-t/(dec*(1.6-.12*i)))/(1+.35*i) for i, f in enumerate(fs))
def wet(d, seed): r = np.random.default_rng(seed); t = T_(d); x = np.zeros(len(t)); [x.__setitem__(slice(o, o+n), x[o:o+n]+sos(r.standard_normal(n), 'bandpass', [500+r.uniform(0, 900), 3200], 2)*np.hanning(n)*r.uniform(.3, 1)) for o, n in [(int(r.uniform(0, max(.01, d-.05))*SR), int(r.uniform(.008, .03)*SR)) for _ in range(9)] if o+n < len(x)]; return x*np.exp(-t/.09)
save('swish', [sweep(.30, a, b, 1.1, .45, .20) for a, b in ((1500, 5200), (1900, 6200), (1300, 4300))], -6)
save('slice', [mix((0, norm(sweep(.20, 5200, 1500, .9, .16, .14))*.75), (int(.018*SR), norm(cut('R15-23', u, .22))*.62), (int(.03*SR), norm(wet(.22, k))*.42)) for k, u in ((1, 1.32), (2, 3.0), (3, 1.32))], -4)
save('stab', [mix((0, norm(cut('R15-23', u, .22))*.85), (int(.012*SR), norm(wet(.24, 20+k))*.6), (0, norm(sweep(.10, 3800, 1700, .9, .2, .2))*.35)) for k, u in ((1, 3.0), (2, 1.32))], -5)
save('clang', [punchy(mix((0, norm(cut('PIPE', t, .34, rate=r))), (0, norm(ring(.5, [f*q for q in (1, 2.32, 3.86, 5.1)], .07, k))*.42)), 1.4) for k, (t, r, f) in enumerate(((.52, 1.2, 1240), (2.15, 1.32, 1480), (3.51, 1.12, 1090)))], -4)
save('draw', [mix((0, norm(sweep(.34, 2600, 6800, 2.2, .5, .22))*.6), (int(.13*SR), norm(ring(.4, [3150, 4710, 6890], .10, 3))*.22))], -9)
save('cock', [cut('38_colt', .10, .55, 200)], -8)
save('tick', [ring(.07, [2350, 4700], .012, 1)], -10)
G_ = np.zeros(int(.95*SR)); r_ = np.random.default_rng(4)
for k in range(34): o = int(abs(r_.normal(0, .16))*SR); g = ring(.35, [r_.uniform(2600, 7600), r_.uniform(5200, 11500)], r_.uniform(.012, .05), k)*r_.uniform(.2, 1); G_[o:o+len(g)] += g[:len(G_)-o]
save('glass', [mix((0, norm(G_)*.8), (0, norm(sos(noise(.09), 'highpass', 2500)*np.exp(-T_(.09)/.018))*.8), (0, norm(cut('R15-23', 1.32, .18))*.3))], -3)
save('launch', [punchy(mix((0, norm(cut('Bazooka', .01, 1.5, 40))), (0, norm(sweep(1.3, 2800, 500, .7, .12, .26))*.55)), 1.8)], -2)
F_ = sos(noise(2.3), 'bandpass', [90, 900], 2)*(.7+.3*np.sin(2*np.pi*3.1*T_(2.3))); r_ = np.random.default_rng(9)
for k in range(70): o = int(r_.uniform(0, 2.25)*SR); n = int(r_.uniform(.002, .011)*SR); F_[o:o+n] += (sos(r_.standard_normal(n), 'highpass', 900)*np.exp(-np.arange(n)/(n/4))*r_.uniform(1, 5))[:len(F_)-o]
E_ = np.minimum(1, np.minimum(T_(2.3)/.12, (2.3-T_(2.3))/.35)); save('fire', [F_*E_], -5)
