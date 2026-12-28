"""Cuts, cleans, loops and levels the field recordings, and synthesises what could not be sourced.
   usage: python recordings.py <cache with raw/apo and raw/usc> <wav outdir>"""
import sys, os, glob, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *; import dsp, soundfile as sf
RAW, OUT = sys.argv[1] + '/raw/', sys.argv[2]; os.makedirs(OUT, exist_ok=True)
FF = glob.glob(os.path.dirname(os.__file__) + '/../python*/site-packages/imageio_ffmpeg/binaries/ffmpeg*') or glob.glob(sys.prefix + '/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg*')
def load(p, ss=0, t=None, ch=1):
    f = glob.glob(RAW + p + '*'); f = [q for q in f if not q.endswith('.part')][0]
    c = [FF[0], '-v', 'error', '-ss', str(ss), '-i', f] + (['-t', str(t)] if t else []) + ['-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-']
    x = np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).astype(float).reshape(-1, ch); return x if ch > 1 else x[:, 0]
def denoise(x, noise_, amount=18, k=1.6):
    nf = 1024; w = dict(nperseg=nf, noverlap=nf * 3 // 4); S = signal.stft(x, SR, **w)[2]; N_ = np.abs(signal.stft(noise_, SR, **w)[2]); th = (np.sqrt((N_ ** 2).mean(1)) * k)[:, None]
    P = signal.convolve2d(np.abs(S) ** 2, np.ones((3, 3)) / 9, 'same', 'symm'); g = np.clip(1 - th ** 2 / (P + 1e-14), 0, 1); g = np.maximum(g, db(-amount)); y = signal.istft(S * g, SR, **w)[1]; return y[:len(x)]
def loop(x, L, xf):
    """equal-power crossfade of the material after L into the start: sample L-1 is then followed by its true neighbour"""
    n, m = int(round(L * SR)), int(xf * SR); assert len(x) >= n + m, (len(x) / SR, L, xf); y = x[:n].copy(); p = np.linspace(0, np.pi / 2, m); a, b = np.sin(p), np.cos(p)
    if x.ndim == 2: a, b = a[:, None], b[:, None]
    y[:m] = x[:m] * a + x[n:n + m] * b; return y
def level(y, target=-24, ceil=.6):
    st = y if y.ndim == 2 else y[:, None]; y = y * db(target - lufs(np.concatenate([st, st, st])[:max(len(st), 3 * SR)]))
    if np.abs(y).max() > ceil: z = y if y.ndim == 2 else np.stack([y, y], 1); w = np.concatenate([z, z, z]); w = limit(w, ceil, .003, .12)[len(z):2 * len(z)]; y = w if y.ndim == 2 else w[:, 0]
    return y
def even(x, th=-26, ratio=2.5): z = x if x.ndim == 2 else np.stack([x, x], 1); z = z * db(-20 - lufs(z)); z = comp(z, th, ratio, .4, 1.5, 6); return z if x.ndim == 2 else z[:, 0]
PAD = .25                                                       # periodic run-in and run-out around each loop, so encoder padding never matters
def save_loop(k, y): p = int(PAD * SR); sf.write(f'{OUT}/{k}.wav', np.concatenate([y[-p:], y, y[:p]]), SR, 'FLOAT'); print(f'loop {k:9s} {len(y)/SR:.3f}s', 'stereo' if y.ndim == 2 else 'mono')
def trim(x, th=-50, pre=.004, post=.02):
    e = np.abs(x); i = np.where(e > e.max() * db(th))[0]; return x[max(0, i[0] - int(pre * SR)):i[-1] + int(post * SR)]
def shot(x, pk=-3, a=.002, b=.02): x = fade(x - x.mean(), a, b); return x / np.abs(x).max() * db(pk)
def save_shots(k, l, slot=None):
    """variations share one file, each at the start of an equal slot"""
    if len(l) == 1: y = np.concatenate([np.zeros(int(.012 * SR)), l[0], np.zeros(int(.03 * SR))]); slot = None
    else:
        slot = slot or np.ceil((max(map(len, l)) / SR + .08) * 20) / 20; n = int(slot * SR); y = np.zeros(n * len(l))
        for i, s in enumerate(l): o = i * n + int(.03 * SR); y[o:o + len(s)] = s[:n - int(.03 * SR)]
    sf.write(f'{OUT}/{k}.wav', y, SR, 'FLOAT'); print(f'shot {k:9s} {len(y)/SR:.2f}s x{len(l)} slot {slot}')

def beds():
    # street: a city from a hotel roof in the morning, with cars passing on a brick circle laid underneath
    a = sos(load('apo/33756_38828', 78, 37, 2), 'highpass', 75, 3); a = a * db(-24 - lufs(a)); c = sos(load('apo/27212_31361', 88, 36, 2), 'highpass', 60, 2); c = c * db(-27 - lufs(c)); n = min(len(a), len(c))
    save_loop('street', level(loop(even(a[:n] + c[:n]), 28, 3)))
    x = sos(load('apo/33778_38858', 26, 31, 2), 'highpass', 110, 2); save_loop('crowd', level(loop(even(x), 22, 3)))
    x = sos(load('apo/40433_46173', 26, 38, 2), 'highpass', 220, 2); x = shelf(x, 1800, 2); x = x * db(-20 - lufs(x)); x = comp(x, -21, 3, .006, .25, 5); save_loop('park', level(loop(x, 26, 3.5), -26))
    # sea: slow breakers on a shingle beach over a second, wider surf recording, with gulls from a third
    s = sos(load('apo/72249_84369', 192.5, 36, 2), 'highpass', 60); s = shelf(s, 5500, -7); s = s * db(-24 - lufs(s)); w = sos(load('apo/44160_50230', 60, 36, 2), 'highpass', 120); s = s + w * db(-29.5 - lufs(w))
    g, q = load('apo/65021_75104', 134.2, 9.5, 2), load('apo/65021_75104', 113, 3, 2); g = np.stack([denoise(sos(g[:, i], 'highpass', 700, 3), sos(q[:, i], 'highpass', 700, 3), 20, 1.5) for i in (0, 1)], 1); g = fade(g, .6, 3); g = g + .3 * reverb(g, t60=1.2, seed=9); g = g / np.abs(g).max() * .13
    o = int(8 * SR); s[o:o + len(g)] += g; h = fade(g[int(1 * SR):int(5 * SR), ::-1] * .4, .4, 1.5); o = int(25 * SR); s[o:o + len(h)] += h; save_loop('sea', level(loop(s, 25, 4)))
    x = sos(sos(load('apo/13544_15798', 82, 25, 2), 'highpass', 55), 'lowpass', 6500); save_loop('night', level(loop(even(x), 18, 2.5), -27))
    x = sos(load('apo/61325_70532', 68, 26, 2), 'highpass', 380, 2); x = shelf(x, 1600, 4); save_loop('rain', level(loop(even(x), 16, 2.5)))
    x = sos(load('apo/39392_45021', 102, 30, 2), 'highpass', 90); save_loop('cafe', level(loop(x, 21, 3)))
    # riding in a tram
    x = sos(load('apo/14257_16597', 32, 20, 2), 'highpass', 38); save_loop('tram_in', level(loop(even(x), 12, 2.5)))

def positional():
    # tram heard from the pavement: three stretches of two real passes, joined into one steady roll
    X = [sos(load('apo/73166_85435', a, d), 'highpass', 45) for a, d in ((24.0, 6.0), (136.2, 5.6), (131.2, 3.4))]; X = [even(x * db(-22 - lufs(np.stack([x, x], 1))), -28, 3) for x in X]
    m = int(.9 * SR); p = np.linspace(0, np.pi / 2, m); y = X[0]
    for z in X[1:]: y = np.concatenate([y[:-m], y[-m:] * np.cos(p) + z[:m] * np.sin(p), z[m:]])
    save_loop('tram_run', level(loop(y, 10, 1.5), -20))
    x = sos(load('apo/13655_15925', 26, 17), 'highpass', 120); save_loop('fountain', level(loop(x, 10, 2), -21))

def picks(src, n, dur, ss=0, t=None, hp=90, lp=9000, dn=14, th=.22, gap=.3, noise_at=None, tail=.05, seed=0):
    """finds the cleanest n events in a recording: strong against what precedes them, similar in level and colour"""
    x = sos(sos(load(src, ss, t), 'highpass', hp, 3), 'lowpass', lp, 2); fr = int(.005 * SR); e = np.sqrt((x[:len(x) // fr * fr].reshape(-1, fr) ** 2).mean(1)); es = np.convolve(e, np.ones(3) / 3, 'same')
    q = np.argsort(np.convolve(e, np.ones(40) / 40, 'same')[20:-20])[0] + 20; nz = x[max(0, (q - 25) * fr):(q + 25) * fr] if noise_at is None else sos(sos(load(src, *noise_at), 'highpass', hp, 3), 'lowpass', lp, 2)
    pk, _ = signal.find_peaks(es, height=np.percentile(es, 99.5) * th, distance=int(gap / .005)); c = []
    for i in pk:
        a = i
        while a > 1 and es[a - 1] > es[i] * .12 and i - a < 24: a -= 1
        s = a * fr - int(.004 * SR); w = x[max(0, s):s + int(dur * SR)]
        if s < int(.12 * SR) or len(w) < dur * SR * .98: continue
        pre = np.sqrt((x[s - int(.1 * SR):s] ** 2).mean()); late = np.sqrt((w[int(len(w) * .75):] ** 2).mean()); f, P = signal.welch(w, SR, nperseg=1024); c.append((es[i] / (pre + .5 * late + 1e-9), s, np.log((f * P).sum() / P.sum()), np.log(es[i])))
    c = np.array(c); d = np.abs(c[:, 2] - np.median(c[:, 2])) / (c[:, 2].std() + 1e-9) + .6 * np.abs(c[:, 3] - np.median(c[:, 3])) / (c[:, 3].std() + 1e-9); o = np.argsort(-(np.log(c[:, 0]) - .35 * d))[:n]; out = []
    for i in sorted(o, key=lambda i: c[i, 1]):
        s = int(c[i, 1]); w = x[s - int(.15 * SR):s + int((dur + .1) * SR)]; w = denoise(w, nz, dn) if dn else w; w = w[int(.15 * SR):int((.15 + dur) * SR)]; out.append(fade(w, .002, dur * .45))
    print('   ', src[:60], 'events', len(c), 'snr', np.round(c[o, 0], 1)); return out
def match(l, pk=-4): r = [np.sqrt((x ** 2).sum()) for x in l]; m = np.median(r); l = [x * np.clip(m / q, .5, 2) for x, q in zip(l, r)]; g = db(pk) / max(np.abs(x).max() for x in l); return [x * g for x in l]
def steps():
    F = 'usc/RED-Footsteps_'; thump = lambda f, d, a: a * np.exp(-np.arange(int(.12 * SR)) / SR / d) * np.sin(2 * np.pi * f * np.arange(int(.12 * SR)) / SR) * np.minimum(1, np.arange(int(.12 * SR)) / 90)
    def add(l, f, d, a): return [(lambda y: (y.__setitem__(slice(0, len(th)), y[:len(th)] + th * np.abs(y).max()), y)[1])(x.copy()) for x in l for th in [thump(f, d, a)[:len(x)]]]
    save_shots('step_stone', match(picks(F + '4__R11-37', 5, .30, 6, 20, 110, 9000)))
    save_shots('step_asphalt', match(add([shelf(x, 3500, -4) for x in picks(F + '4__R27-45', 5, .24, .3, 14, 120, 6500)], 95, .022, .25)))
    save_shots('step_wood', match(picks(F + '2__R10-51', 5, .30, 12, 30, 55, 6500, th=.3)))
    save_shots('step_indoor', match([shelf(x, 3000, -3) for x in picks(F + '4__R30-17', 5, .30, 4, 38, 80, 7000)]))
    save_shots('step_grass', match(add([shelf(x, 3800, -4) for x in picks(F + '2__R10-45', 5, .34, 1, 46, 260, 7800, dn=16, gap=.4)], 80, .03, .3)))
    save_shots('step_sand', match(add(picks(F + '4__R19-19', 5, .36, .8, 11, 160, 5200, dn=12, gap=.4), 70, .035, .3)))

def one(src, a, d, hp=60, lp=16000, nz=None, dn=16, k=1.6, fa=.003, fb=.1, pk=-3, eq=None):
    x = sos(sos(load(src, max(0, a - .1), d + .2), 'highpass', hp, 3), 'lowpass', lp, 2)
    if nz: x = denoise(x, sos(sos(load(src, *nz), 'highpass', hp, 3), 'lowpass', lp, 2), dn, k)
    o = int(min(a, .1) * SR); x = x[o:o + int(d * SR)]; return shot(eq(x) if eq else x, pk, fa, fb)
def shots():
    B, V = 'usc/RED-Bells_Horns_Whistles__', 'apo/63719_73409'
    save_shots('horn', [one(V, 124.44, 1.25, 230, 12000, (118, 3), 22, 2, fb=.5)]); save_shots('horn2', [one(V, 116.46, .95, 230, 12000, (118, 3), 22, 2, fb=.45)])
    save_shots('car_door', [one('usc/SSE-VEHICLES__VEHDoor', 2.22, .62, 45, 12000, (3, .8), fb=.3)])
    a = one('usc/RED-Doors__R09-23', 5.36, .5, 70, 12000, (7, .9), fb=.12, pk=-12); b = one('usc/RED-Doors__R09-30', 4.66, .95, 45, 12000, (3.4, .8), fb=.4, pk=-3); y = np.zeros(int(1.6 * SR)); y[:len(a)] += a; o = int(.55 * SR); y[o:o + len(b)] += b; save_shots('door', [y])
    save_shots('bell_shop', [one(B + 'R04-62', 3.74, 2.7, 180, 14000, (12.2, .5), 12, 1.3, fb=1.3)]); save_shots('tram_bell', [one(B + 'R04-39', .27, 2.95, 250, 14000, (4.6, .5), 14, fb=1.4)])
    save_shots('wings', [one('usc/SSE-BELLS__BIRDMisc', 5.5, 1.75, 90, 12000, None, fa=.03, fb=.75)])
    x = sos(load('apo/26388_30478', 59.55, 17.5), 'highpass', 90, 2); save_shots('church', [shot(x, -3, .004, 5)])
    x = load('usc/RED-Crowds_Applause__R02-06', .15, 8.6); x = sos(x, 'highpass', 150, 2); m = np.arange(len(x)) / SR; x = x * np.interp(m, [0, 1.2, 5, 8.6], [.6, 1, 1, .35]); save_shots('applause', [shot(x, -4, .05, 1.6)])
    save_shots('shutter', [one('apo/CameraShutterSound', 1.17, .32, 200, 18000, (6.95, .3), fb=.08)]); save_shots('coin', [one('usc/RED-Foley_Props_1__R15-81', 1.39, .52, 900, 16000, None, fb=.22)])
    save_shots('bounce', match(picks('usc/SSE-SPORTS__SPRTCourt_Basketball_being', 4, .34, 0, 30, 60, 11000, dn=10, gap=.25), -3))
    save_shots('bark', [one('usc/RED-Animals_Dogs__R01-53', a, d, 160, 9000, (1.7, .6), 18, fb=.18) for a, d in ((.53, .42), (3.33, .75), (4.26, .55))])
    g = one('apo/66447_78829', 11.0, 2.4, 180, 12000, None, fa=.15, fb=.25, pk=-9); k = one('apo/47702_55860', 32.7, .5, 90, 13000, None, fb=.15, pk=-7); s = one('apo/47702_55860', 24.9, 3.6, 250, 13000, (31.5, .8), 14, fa=.1, fb=1.4, pk=-5)
    y = np.zeros(int(7 * SR)); [y.__setitem__(slice(int(o * SR), int(o * SR) + len(z)), y[int(o * SR):int(o * SR) + len(z)] + z) for o, z in ((0, g), (2.55, k), (3.2, s))]; save_shots('coffee', [y])
    r = np.random.default_rng(12)                                # a bite: brittle fractures over the recorded chewing
    def bite(d, k, soft): n = int(d * SR); y = np.zeros(n); [y.__setitem__(slice(i, i + 260), y[i:i + 260] + r.uniform(.2, 1) ** 2 * np.exp(-i / SR / (d * .4)) * np.exp(-np.arange(260) / r.uniform(12, 50)) * np.sin(2 * np.pi * r.uniform(700, 5200) * np.arange(260) / SR)) for i in (r.beta(1.1, 2.6, k) * (n - 300)).astype(int)]; return shot(sos(y, 'lowpass', soft), -4, .001, .05)
    lay = lambda a, b: shot(np.pad(a, (0, max(0, len(b) - len(a)))) + .45 * np.pad(b, (0, max(0, len(a) - len(b)))), -4)
    save_shots('crunch', [lay(bite(.2 + .05 * i, 60 + 15 * i, 7500 - 900 * i), z) for i, z in enumerate([one('usc/RED-Voices_Mixed__R15-28', a, d, 220, 11000, (10.9, .7), 12, fb=.12) for a, d in ((2.18, .5), (2.62, .7), (4.1, .55))])])

def murmur():
    # somebody talking a few metres away: real speech with everything above the first formant removed, so the melody of a voice stays and no word can be made out.
    # the consonants come back only as faint breath noise that follows the loudness of the original
    def m(src, a, d, f):
        x = sos(load(src, max(0, a - .1), d + .2), 'highpass', 90, 2); lo = sos(x, 'lowpass', f, 5); hi = sos(x, 'bandpass', (1500, 5000)); e = sos(np.abs(hi), 'lowpass', 18, 2); br = sos(noise(len(x)), 'bandpass', (1300, 4200)) * np.clip(e, 0, None)
        y = lo + br * .5 * np.sqrt((lo ** 2).mean()) / (np.sqrt((br ** 2).mean()) + 1e-9) * .22; y = y[int(.1 * SR):int((.1 + d) * SR)]; return shot(y, -4, .05, .14)
    dsp.rng = np.random.default_rng(7); W, D, M = 'usc/RED-Voices_Women__R21-20', 'usc/RED-Voices_Men_2__R18-48', 'usc/RED-Voices_Men_1__R21-52'
    save_shots('say_f', match([m(W, a, d, 620) for a, d in ((1.55, 1.6), (3.2, 1.65), (37.95, 1.6), (41.42, 1.3), (43.35, 1.65))], -4), 1.75)
    save_shots('say_m', match([m(s, a, d, 520) for s, a, d in ((D, 1.6, .75), (D, 2.85, 1.3), (D, 5.5, 1.5), (M, 33.05, 1.65), (M, 36.0, 1.65))], -4), 1.75)

def synth():
    dsp.rng = np.random.default_rng(99); T = lambda d: np.arange(int(d * SR)) / SR
    t = T(.62); env = np.interp(t, [0, .03, .1, .24, .34, .40], [0, .35, .8, 1, .5, 0]); x = svf(noise(len(t)), np.interp(t, [0, .32], [900, 2600]), 2.2, 'bp') * env * (.7 + .3 * np.sin(2 * np.pi * 31 * t) * np.sin(2 * np.pi * 13 * t)) + .3 * svf(noise(len(t)), 5200., 1, 'bp') * env
    for a, f, g in ((.12, 900, .25), (.19, 1300, .2), (.26, 1050, .2), (.47, 330, .55)): u = np.clip(t - a, 0, None); x += g * np.exp(-u / .018) * np.sin(2 * np.pi * (f * u + f * 5 * u * u)) * (t > a) * np.minimum(1, u / .003)
    save_shots('sip', [shot(x, -5, .01, .05)])
    t = T(.7); e = np.interp(t, [0, .22, .7], [0, 1, 0]) ** 1.8; save_shots('whoosh', [shot(svf(noise(len(t)), np.interp(t, [0, .24, .7], [350, 1900, 420]), .9, 'bp') * e + .25 * svf(noise(len(t)), 5200., .7, 'bp') * e ** 2, -4)])
    t = T(.4); save_shots('thud', [shot(np.sin(2 * np.pi * (58 * t + 1.6 * (1 - np.exp(-t / .02)))) * np.exp(-t / .045) + .5 * svf(noise(len(t)), 420., 1, 'bp') * np.exp(-t / .03) + .12 * svf(noise(len(t)), 2400., 1, 'bp') * np.exp(-t / .008), -3)])
    t = T(.38); e = np.exp(-t / .055) * np.minimum(1, t / .006); x = sos(sos(noise(len(t)), 'highpass', 1700), 'lowpass', 9000) * e; r = np.random.default_rng(5)       # nylon net: a swish and the cords ticking
    for _ in range(26): i = int(r.uniform(.004, .2) * SR); m = min(300, len(t) - i); x[i:i + m] += .55 * np.exp(-i / SR / .08) * np.exp(-np.arange(m) / 40) * np.sin(2 * np.pi * r.uniform(1500, 5200) * np.arange(m) / SR)
    save_shots('net', [shot(x, -5)])
    t = T(.14); save_shots('ui', [shot((np.sin(2 * np.pi * 1320 * t) + .35 * np.sin(2 * np.pi * 2640 * t)) * np.exp(-t / .022) + .3 * np.sin(2 * np.pi * 660 * t) * np.exp(-t / .03), -9)])
    def bl(f, d, pw=.25): n = int(d * SR); return (square(np.full(n, float(f)), n, pw) + 1 - 2 * pw) * np.exp(-np.arange(n) / SR / d * 2.2)
    save_shots('blip', [shot(lp4(bl(f, .09), 6500), -8) for f in (988, 1319, 1568)])
    y = np.zeros(int(1.1 * SR))
    for i, m in enumerate((72, 76, 79, 84, 88)): z = lp4(bl(mtof(m), .5 if i == 4 else .16), 7000) + .5 * glock(mtof(m), .5 if i == 4 else .3, .8)[:int((.5 if i == 4 else .16) * SR)]; z = fade(z, 0, .03); o = int(i * .085 * SR); y[o:o + len(z)] += z
    y += .2 * reverb(y, t60=.7, seed=2).mean(1); save_shots('win', [shot(y, -6, .002, .15)])
    # arcade hall: a dozen cabinets with their own little loops, one steady murmur of people underneath
    L = 16; n = L * SR; y = np.zeros(n + 3 * SR); r = np.random.default_rng(17); scales = ([0, 4, 7, 12, 16], [0, 3, 7, 10, 12], [0, 2, 4, 7, 9]); wrap = lambda o, z: [y.__setitem__((o + np.arange(len(z))) % n, y[(o + np.arange(len(z))) % n] + z)]
    for c in range(9):
        root = r.choice([60, 62, 64, 67, 69, 72, 74]); sc = scales[c % 3]; step = r.choice([.125, .1, .1667, .2]); lp = r.uniform(1800, 5200); g = r.uniform(.05, .15); tt = r.uniform(0, .5); pat = r.integers(0, 5, 8); pw = r.choice([.125, .25, .5])
        while tt < L - .3:
            on = r.uniform(.8, 2.6); k = 0
            while k * step < on: wrap(int((tt + k * step) * SR), lp4(bl(mtof(root + sc[pat[k % 8]] + (12 if r.random() < .12 else 0)), step * .9, pw), lp) * g); k += 1
            tt += on + r.uniform(.4, 2.5)
    for _ in range(9): f = r.uniform(300, 1500); d = r.uniform(.2, .6); tt = np.arange(int(d * SR)) / SR; wrap(int(r.uniform(0, L) * SR), lp4(square(f * 2 ** (r.choice([-2.5, 2, 3]) * tt / d), len(tt), .5) * np.exp(-tt / d * 2), 2800) * .07)
    for _ in range(6): o = r.uniform(0, L); [wrap(int((o + i * r.uniform(.05, .09)) * SR), modal(int(.2 * SR), [r.uniform(3800, 5200), r.uniform(6500, 9000)], [.05, .03], [.05, .03])) for i in range(r.integers(4, 11))]
    y = y[:n]; w = np.concatenate([y, y]); w = w + .5 * reverb(w, t60=.9, bright=4000, seed=6).mean(1); y = w[n:]; mm = sos(load('apo/39392_45021', 300, 20), 'highpass', 150); mm = loop(mm, L, 2); y = y / np.sqrt((y ** 2).mean()) * .05 + mm / np.sqrt((mm ** 2).mean()) * .02; save_loop('arcade', level(y, -22))
    # club heard from its doorway: eight bars of the house track, muffled by the room, with people inside
    x, _ = sf.read(sys.argv[1] + '/work/music/last_tram.wav'); x = x[24 * 2 * SR:32 * 2 * SR].mean(1); w = np.concatenate([x, x]); w = lp4(w, 420) + .10 * sos(w, 'lowpass', 2500); w = w + .35 * reverb(w, t60=.8, bright=2500, lowcut=80, seed=14).mean(1); y = w[len(x):]
    mm = sos(sos(load('apo/39392_45021', 420, 20), 'highpass', 200), 'lowpass', 2500); mm = loop(mm, L, 2); y = y / np.sqrt((y ** 2).mean()) * .1 + mm / np.sqrt((mm ** 2).mean()) * .012; save_loop('club', level(y, -21))
for f in (beds, positional, steps, shots, murmur, synth):
    if len(sys.argv) < 4 or f.__name__ in sys.argv[3:]: f()
