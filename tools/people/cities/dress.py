# What people wear and carry, put on a Person (make.py): legs of another figure, skirts and tunics, padding, aprons, bags, lanyards, glasses, caps, scarves, plaits.
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
from kit import *
import body as B, wear as G, heads as H, faces as F
from cloth import C, weave, folds, stripe
LEGS = (B.HIP, B.THIGH, B.CALF, B.FOOT); TOP = (B.TORSO, B.HIP); FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../fonts/')
body = lambda P: P.f.part == 0
def limbs(P): return G.limbs(P.f)
def same(a, ch, at, tol=.55, side=1, r=.018, dark=.5): # the cloth that has the colour found at the place at = (x, y) on the front (side 1) or the back
    b = blur(a, 1.2); m = (np.hypot(ch.x - at[0], ch.y - at[1]) < r) & (ch.n[..., 2] * side > .2) & ch.wide; f = np.dstack([B.hue(b), np.log(lum(b) + .01) * dark]); ref = np.median(f[m], 0) if m.any() else f.mean((0, 1)); return blur(step(tol, tol * .55, np.linalg.norm(f - ref, axis=-1)), .8)
def split(P, a1, a2, r=.018, dark=.5, side=1): # two cloths side by side: 1 where the colour is nearer to that at a1 than to that at a2
    c = P.c; b = blur(P.bc, 1.); f = np.dstack([B.hue(b), np.log(lum(b) + .01) * dark]); L = []
    for at in (a1, a2): at = at if isinstance(at[0], tuple) else (at,); q = [np.median(f[(np.hypot(c.x - x, c.y - y) < r) & (c.n[..., 2] * side > .2) & c.wide], 0) for x, y in at]; L.append(np.min([np.linalg.norm(f - k, axis=-1) for k in q], 0))
    return blur(step(.44, .56, L[1] / (L[0] + L[1] + 1e-6)), .7)
def sort(P, *refs, r=.016, dark=.5, side=1): # several cloths side by side: a mask for each, by the nearest colour
    c = P.c; b = blur(P.bc, 1.); f = np.dstack([B.hue(b), np.log(lum(b) + .01) * dark]); L = []
    for at in refs: q = [np.median(f[(np.hypot(c.x - x, c.y - y) < r) & (c.n[..., 2] * side > .2) & c.wide], 0) for x, y in at]; L.append(np.min([np.linalg.norm(f - k, axis=-1) for k in q], 0))
    n = np.argmin(L, 0); m = [np.clip(blur((n == i).astype(float), 1.4) * 1.0, 0, 1) for i in range(len(refs))]; return m
def close(m, r=12): return np.maximum(m, np.clip((blur(m, r) - .5) * 5, 0, 1)) # streaks inside a mask are filled
def island(P, *at, side=1, part=0): # the pieces of the picture found at the places (x, y), front (side 1) or back; as a mask
    f = P.f; sel = np.where(f.part == part)[0]; I = G.islands(f.take(f.part == part)); m = f.co[f.tri[sel]]; k = set()
    for x, y in at:
        a, b, c = m[:, 0, :2], m[:, 1, :2], m[:, 2, :2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); d = np.where(np.abs(d) < 1e-12, 1e-12, d); u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d; w = 1 - u - v; q = np.where((u >= 0) & (v >= 0) & (w >= 0), (u * m[:, 0, 2] + v * m[:, 1, 2] + w * m[:, 2, 2]) * side, -9)
        if q.max() > -9: k.add(I[q.argmax()])
    s = np.zeros(len(f.tri), bool); s[sel[np.isin(I, list(k))]] = True; return draw(f, s, np.ones((len(f.tri), 3, 1)), pad=7)[2] * 1.
def grey(P, m): m = np.clip(m, 0, 1)[..., None]; P.bc = P.bc * (1 - m) + lum(P.bc)[..., None] * m # colours out first, so that none is left along the edges between two dyes
def dye(P, m, col, contrast=1., keep=0.): P.bc = B.dye(P.bc, np.clip(m, 0, 1), col, keep, contrast)
def cloth(P): return (P.c.wide * 1.) * (1 - P.skin)
def armlen(P): # along the arm, metres from the shoulder; and the length to the wrist
    o = np.zeros(P.c.x.shape); W_ = 0
    for s, sg in (('L', 1), ('R', -1)): a, b, c = (P.f.joint(f'{s} {k}') for k in ('UpperArm', 'Forearm', 'Hand')); d1, d2 = np.linalg.norm(b - a), np.linalg.norm(c - b); u1, u2 = unit(b - a), unit(c - b); side = np.sign(P.c.x) == np.sign(a[0]); t1 = (P.c.p - a) @ u1; t2 = (P.c.p - b) @ u2; o = np.where(side, np.where(t1 < d1, t1, d1 + np.maximum(t2, 0)), o); W_ = d1 + d2
    return o, W_
def lower(f, part=0): # the pieces that are trousers, shorts or skirt and everything below: by the pieces of the picture, so that the hem of what hangs over them stays whole
    m = f.part == part; q = f.take(m); I = G.islands(q); t = q.co[q.tri]; o = np.zeros(len(f.tri), bool); i = np.where(m)[0]; L = G.limbs(q)
    for k in np.unique(I): j = I == k; o[i[j]] = t[j][..., 1].min() < .80 and t[j][..., 1].max() < 1.14 and np.isin(L[j], LEGS).mean() > .6
    return o
def legs(P, name, top=None, scale=.62, paint=None, bare='', cut=None): # legs and shoes from another figure (top: only up to this height); paint(colours, chart, skin) works on its own picture first
    f = load(name); ch = B.Chart(f); c, n, sk = P.source(name, bare, f); m = G.mid(P.f); mine = lower(P.f)
    if top: mine = body(P) & np.isin(limbs(P), (B.CALF, B.FOOT)) & (m[:, 1] < (cut or top))
    if top: P.f = H.clip(P.f, mine | body(P) & np.isin(limbs(P), (B.CALF, B.FOOT)), lambda co: co[:, 1] - (cut or top), True) # a straight hem
    else: P.drop(mine)
    if paint: c = paint(c, ch, sk)
    q = lower(f) if not top else (f.part == 0) & np.isin(G.limbs(f), (B.CALF, B.FOOT)) & (G.mid(f)[:, 1] < top); q = G.borrow(P.st, f.take(q), c, n, scale); q.rest = P.f.rest; P.add(q)
def pants(P): f = P.f; return draw(f, lower(f) & (G.mid(f)[:, 1] > .0), np.ones((len(f.tri), 3, 1)), pad=7)[2] * (P.c.y > .10) # where trousers are, as a mask
def top(P, name, low=.93, scale=.7, paint=None, bare='', cut=None, extra=None): # jacket, shirt or dress of another figure over this one's legs
    f = load(name); ch = B.Chart(f); c, n, sk = P.source(name, bare, f)
    if paint: c = paint(c, ch, sk)
    m = G.mid(f); q = f.take((f.part == 0) & ((m[:, 1] > low) | np.isin(G.limbs(f), (B.HAND, B.FORE))) & (extra(f, m) if extra else True)); q = G.borrow(P.st, q, c, n, scale); q.rest = P.f.rest; L = limbs(P); P.drop(body(P) & ((G.mid(P.f)[:, 1] > (cut or low)) | np.isin(L, (B.HAND, B.FORE)))); P.add(q)
def puff(P, by=.014, areas=(B.TORSO, B.HIP, B.UPPER, B.FORE), high=1.47, low=.86, cuff=.05): # padding: the clothes stand off the body
    f = P.f; n = surface(f.co, f.tri); g = np.zeros((10, len(f.co))); [np.add.at(g, B.limb(k), f.w[:, i]) for i, k in enumerate(f.names)]; L = g.argmax(0); v = np.zeros(len(f.co), bool); v[np.unique(f.tri[body(P)])] = True; k = np.isin(L, areas) * v * step(high + .02, high - .05, f.co[:, 1]) * step(low, low + .02, f.co[:, 1]).clip(np.isin(L, (B.UPPER, B.FORE)) * 1.)
    for s in 'LR': h = f.joint(s + ' Hand'); a = f.joint(s + ' Forearm'); t = (h - f.co) @ unit(h - a); k = np.where(np.sign(f.co[:, 0]) == np.sign(h[0]), k * np.where(np.isin(L, (B.FORE, B.HAND)), step(.012, cuff, t), 1), k)
    P.f = move(P.f, f.co + n * (by * k)[:, None])
def quilt(P, m, gap=.085, depth=1., arm=True, seed=4, first=0.): # seams across body and sleeves, with the soft bulge between them
    s, _ = armlen(P); on_arm = P.c.on('upper fore'); t = np.where(on_arm > .5, s / gap, (P.c.y - first) / gap); d = np.abs((t + .5) % 1 - .5) * gap; h = 1 - np.exp(-(d / .014) ** 1.2); wr = B.noise(P.c.p * [90, 14, 90], 1, seed) - .5; wr = wr * np.exp(-(d / .03)); shade = 1 - .5 * np.exp(-(d / .0035) ** 2) - .10 * np.exp(-(d / .02) ** 2) + wr * .16; m = np.clip(m, 0, 1); P.bc = P.bc * (1 - m[..., None]) + P.bc * shade[..., None] * m[..., None]; nn = B.tonormal((h * 6 + wr * 4) * depth, 1.); P.bnm = P.bnm * (1 - m[..., None]) + nn * m[..., None]
def quilted(w, h, W_, H_, col, gap=.085, first=0., seed=9): # the same as a picture
    v = np.linspace(0, H_, h)[:, None] * np.ones((1, w)); u = np.linspace(0, W_, w)[None] * np.ones((h, 1)); d = np.abs(((v + first) / gap + .5) % 1 - .5) * gap; q = np.dstack([u * 90, v * 14, u * 0]); wr = (B.noise(q, 1, seed) - .5) * np.exp(-(d / .03)); s = 1 - .5 * np.exp(-(d / .0035) ** 2) - .1 * np.exp(-(d / .02) ** 2) + wr * .16; return np.array(col) * s[..., None], B.tonormal((1 - np.exp(-(d / .014) ** 1.2)) * 6 + wr * 4, 1.)
def tailored(f_, sel, ys, margin, grow, c=(0, 0), nt=48, band=.03): return G.hull(f_, sel, np.array(ys), nt, margin, band, 1.8, c, grow)
def drape(f, co, sel, still=0., split=.10): # how hanging cloth follows the legs: the hips above, more and more the thighs, below the knee the calves, softly divided between left and right. still: share that stays with the hips
    hy, ky = f.joint('L Thigh')[1], f.joint('L Calf')[1]; y = co[:, 1]; t = (hy + .07 - y) / (hy - ky); p = 1 - (1 - .06 - still) * step(0, .80, t); c = .92 * step(ky + .13, ky - .20, y) * (1 - still); l = step(-split, split, co[:, 0]); w = np.zeros((len(co), len(f.names)), 'f4')
    for s, k in (('L', l), ('R', 1 - l)): w[:, f.ix(s + ' Thigh')] = (1 - p) * k * (1 - c); w[:, f.ix(s + ' Calf')] = (1 - p) * k * c
    w[:, f.ix('Pelvis')] = p; u = step(hy + .02, hy + .12, y)[:, None]; return (w * (1 - u) + G.like(co, f, sel, .06) * u).astype('f4')
def slim(P, y0, y1, by=.014, front=False, parts=(0, 4)): # what is under a tunic gets thinner, so that it does not come through
    f = P.f; L = limbs(P); v = np.unique(f.tri[np.isin(f.part, parts) & np.isin(L, (B.HIP, B.THIGH, B.CALF))]); n = surface(f.co, f.tri); k = np.zeros(len(f.co)); k[v] = step(y0, y0 - .05, f.co[v, 1]) * step(y1, y1 + .06, f.co[v, 1]) * (step(-.02, .04, f.co[v, 2]) if front else 1); P.f = move(f, f.co - n * (by * k)[:, None])
def skirt(P, y0, y1, design, flare=.02, margin=.010, pleat=None, size=(420, 200), n=14, hide=None, even=30, power=1.2, reach=.09, both_=True, over=None, taper=.012, still=0., straight=False, bell=0): # a closed tube from waist y0 to hem y1. design(u, v, W metres, H metres) gives colour and normals; hide: legs below this height go
    f = P.f; L = limbs(P); m = G.mid(f); on = (np.isin(f.part, (0, 4))) & np.isin(L, (B.HIP, B.THIGH, B.CALF, B.TORSO, B.FOOT)) & (m[:, 1] < y0 + .15); ys = np.concatenate([np.linspace(y0, y0 - .10, 4), np.linspace(y0 - .16, y1, n - 4)]) if y0 - y1 > .4 else np.linspace(y0, y1, n); t = (y0 - ys) / (y0 - y1); hy = np.maximum(ys, .10); under = f.take(on & (m[:, 1] < y0 + .1)); R = tailored(under, np.ones(len(under.tri), bool), hy, margin, -taper * step(.10, 0, t) + flare * t ** power, nt=48); R[..., 1] = ys[:, None]
    if straight: # hangs like a column
        c = R[0].mean(0) * [1, 0, 1]
        for k in range(1, n): d = (R[k] - c) * [1, 0, 1]; r0 = np.linalg.norm(d, axis=1); r1 = np.linalg.norm((R[k - 1] - c) * [1, 0, 1], axis=1); q = np.clip(r0, r1 * (1 if ys[k] < .92 else .97), r1 * 1.012 + .001 if ys[k] < .85 else 9); R[k] = c + d * (q / np.maximum(r0, 1e-6))[:, None] + [0, ys[k], 0]
    if bell: # wider and wider
        c = R[0].mean(0) * [1, 0, 1]
        for k in range(1, n): d = (R[k] - c) * [1, 0, 1]; r0 = np.linalg.norm(d, axis=1); R[k] = c + d * (np.maximum(r0, np.linalg.norm((R[k - 1] - c) * [1, 0, 1], axis=1) + bell * (ys[k - 1] - ys[k])) / np.maximum(r0, 1e-6))[:, None] + [0, ys[k], 0]
    if pleat: a = np.arange(48) / 48 * 2 * np.pi; D = unit(R * [1, 0, 1]); R += D * (pleat[1] * np.sin(a * pleat[0])[None] * step(.05, .4, t)[:, None])[..., None]
    W_ = np.linalg.norm(np.diff(np.vstack([R[-1], R[-1][:1]]), axis=0), axis=1).sum(); c, nn = design(*np.meshgrid(np.linspace(0, 1, size[0]), np.linspace(0, 1, size[1])), W_, y0 - y1); r = P.st.room(*size); P.st.paint(r, c, nn); q = G.tube(P.st, f, R, r, reach, on, False, 0); q.w = drape(f, q.co, on, still); P.lids.append(G.closing(P.st, q, R, r, (y1 + .07 if hide is None else hide) - .015)); q = G.lined(q, max(y1 + .30, y1 + (y0 - y1) * .35)) if both_ else q; hide = y1 + .07 if hide is None else hide; P.drop(np.isin(f.part, (0, 4)) & np.isin(L, (B.HIP, B.THIGH, B.CALF)) & (m[:, 1] < y0 - .06) & (m[:, 1] > hide))
    P.add(q); return R
def plain(col, folds_=6, depth=1., seed=2, hem=.012, wv=.035, border=None, slit=0): # a cloth of one colour with soft folds and a sewn hem
    def g(u, v, W_, H_):
        h, w = u.shape; a, s = folds(h, w, folds_, depth, seed); c = np.array(col) * weave(h, w, k=wv, seed=seed)[..., None] * (1 - (1 - s) * step(0, .3, v))[..., None]; y = (1 - v) * H_; c = c * (1 - .22 * stripe(y, hem, hem + .003, .0012))[..., None]
        if border: c = B.over(c, step(border[1], border[1] - .003, y), np.array(border[0]) * weave(h, w)[..., None])
        return c, B.tonormal(a * step(0, .3, v) * 3, 1.)
    return g
def plaited(cols, n=16, seed=5): # box pleats in a tartan: cols = ground, dark band, thin line
    def g(u, v, W_, H_): x = u * W_; y = v * H_; t = (u * n) % 1; q = lambda k: (stripe((k / .09) % 1, .1, .45, .02) * .55)[..., None]; l = lambda k: stripe((k / .09) % 1, .70, .76, .015) * .6; c = np.zeros(u.shape + (3,)) + np.array(cols[0]); c = c * (1 - q(x)) + np.array(cols[1]) * q(x); c = c * (1 - q(y)) + np.array(cols[1]) * q(y); c = B.over(B.over(c, l(x), np.array(cols[2])), l(y), np.array(cols[2])); s = 1 - .45 * step(.10, 0, t) - .25 * step(.88, 1, t); return c * s[..., None], B.tonormal(step(0, .12, t) * 4 - 4 * step(.95, 1, t), 1.)
    return g
def tunic(P, y0, y1, design, flare=.03, slit=.86, margin=.012, size=(300, 230), sides=True, even=10, gap=8, n=13, open_=0, still=0., thin=.021): # front and back of a kurta below the waist: closed to the slit, open beneath
    f = P.f; L = limbs(P); m = G.mid(f); on = np.isin(f.part, (0, 4)) & np.isin(L, (B.HIP, B.THIGH, B.CALF, B.TORSO)); ys = np.linspace(y0, y1, n); t = (y0 - ys) / (y0 - y1); R = tailored(f, on & (m[:, 1] < y0 + .1), ys, margin, -.010 * step(.12, 0, t) + flare * t, nt=52); y = lambda v: y0 + (y1 - y0) * v; op = lambda v: gap * step(slit, slit - .10, y(v)) - 3 * step(slit - .02, slit + .05, y(v)); W_ = np.linalg.norm(np.diff(np.vstack([R[-1], R[-1][:1]]), axis=0), axis=1).sum() / 2; slim(P, y0, y1, thin); f = P.f; X_, Y_ = np.meshgrid(np.linspace(0, 1, size[0]), np.linspace(0, 1, size[1]))
    for k, a in enumerate((0, 180)):
        c, nn = design(X_, Y_, W_, y0 - y1); r = P.st.room(*size); P.st.paint(r, c, nn); s = on & (m[:, 2] > -.045) if k == 0 else on & (m[:, 2] < .025)
        if k == 0 and open_: [P.add(G.panel(P.st, f, R, (r[0] + (r[2] // 2 if i else 0), r[1], r[2] // 2, r[3]), (lambda v, i=i: -90 + op(v)) if not i else (lambda v: open_), (lambda v: -open_) if not i else (lambda v: 90 - op(v)), s, even=even, n=7, hang=lambda co: drape(f, co, on, still))) for i in (0, 1)]
        else: P.add(G.panel(P.st, f, R, r, lambda v: a - 90 + op(v), lambda v: a + 90 - op(v), s, even=even, n=12, hang=lambda co: drape(f, co, on, still)))
    return R
def apron(P, col, y0=1.30, y1=.50, wide=80, bib=34, strap=None, size=(230, 260), seed=3):
    f = P.f; L = limbs(P); m = G.mid(f); on = np.isin(f.part, (0, 4)) & np.isin(L, (B.HIP, B.THIGH, B.CALF, B.TORSO)); tor = body(P) & np.isin(L, (B.TORSO, B.HIP)); ys = np.linspace(y0, y1, 15); y = lambda v: y0 + (y1 - y0) * v; R = tailored(f, on & (np.abs(m[:, 0]) < .30), ys, .013, .008 * step(1.0, .6, ys), nt=52); w = lambda v: bib + (wide - bib) * step(1.16, 1.02, y(v)); X_, Y_ = np.meshgrid(np.linspace(0, 1, size[0]), np.linspace(0, 1, size[1])); a, s = folds(size[1], size[0], 3, .6, seed); c = np.array(col) * weave(size[1], size[0], k=.05)[..., None] * (1 - (1 - s) * step(.3, .6, Y_))[..., None]; yy = y0 - Y_ * (y0 - y1); pk = (np.maximum(np.maximum(np.abs(X_ - .5) - .26, 0) / .26, np.maximum(np.abs(yy - .86) - .075, 0) / .075)); line = np.maximum(stripe(np.maximum(np.abs(X_ - .5) / .27, np.abs(yy - .86) / .08), .98, 1.02, .012), stripe(X_, .497, .503, .002) * (np.abs(yy - .86) < .078)); c = c * (1 - .4 * line)[..., None]; e = np.minimum(np.minimum(X_, 1 - X_) * .5, np.minimum(Y_, 1 - Y_) * .8); c = c * (1 - .28 * stripe(e, .010, .013, .0012))[..., None]; sel = body(P) & np.isin(L, (B.TORSO, B.NECK)); r = P.st.room(*size); P.st.paint(r, c, B.tonormal(a * step(.3, .6, Y_) * 2, 1.)); P.add(G.panel(P.st, f, R, r, lambda v: -w(v), lambda v: w(v), on & (m[:, 2] > -.02), even=6, n=13, hang=lambda co: np.where(co[:, 1:2] > 1.05, G.like(co, f, on, .05), drape(f, co, on, .05)))); rs = G.flat(P.st, strap or np.array(col) * .8)
    slim(P, .99, y1, .020, True, (0,))
    f = P.f; v = np.unique(f.tri[body(P) & np.isin(limbs(P), (B.TORSO, B.HIP, B.THIGH))]); q = f.co.copy(); q[v, 2] -= .018 * step(1.03, .96, q[v, 1]) * step(.79, .85, q[v, 1]) * step(.0, .05, q[v, 2]); P.f = move(f, q) # the hem of the shirt goes straight back: its own normals point down
    ch = f.joint('Neck')[1]; z = G.surf(f, on, [.075], [y0 - .01])[0]
    for s in (1, -1): P.add(G.ribbon(P.st, P.f, sel, [(.072 * s, y0 - .005, z + .004), (.085 * s, y0 + .08, z), (.085 * s, ch + .00, .02), (.06 * s, ch + .035, -.06), (0, ch + .025, -.085)], .022, rs, .006)); P.add(G.ribbon(P.st, P.f, tor, [(.17 * s, 1.03, .05), (.18 * s, 1.03, -.04), (.10 * s, 1.03, -.12), (-.004 * s, 1.025, -.14)], .026, rs, .007, n=12))
    [P.add(G.both(G.ribbon(P.st, P.f, tor, [(.004 * s, 1.03, -.15), (.03 * s, .97, -.17), (.035 * s, .86, -.17)], .024, rs, .012, n=6), .002)) for s in (1, -1)]
def pack(P, col, trim=None, size=(.29, .42, .14), y=None, laptop=True, pocket=True, straps=True, text=None, r=.045, bone='Spine2'): # a backpack on both shoulders
    f = P.f; L = limbs(P); tor = np.isin(f.part, (0, 4)) & np.isin(L, (B.TORSO, B.HIP)); ch = f.joint('Neck')[1]; y = y or ch - .06 - size[1] / 2; trim = np.array(col) * .45 if trim is None else np.array(trim); back = np.nanmin(G.surf(f, tor, *np.meshgrid(np.linspace(-.09, .09, 5), np.linspace(y - size[1] * .3, y + size[1] * .35, 6)), -1)); cz = back - size[2] / 2 + .012; co, T, uv = G.box((0, y, cz), size, r); w, h = 150, 210; X_, Y_ = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); c = np.array(col) * weave(h, w, k=.06)[..., None]; c = c * (1 - .35 * step(.93, 1, Y_))[..., None]; z = np.maximum(stripe(Y_ - .10 * (1 - np.sin(np.clip(X_, 0, 1) * np.pi) ** .5), .085, .10, .004), 0); c = B.over(c, z, trim); c = c * (1 - .3 * stripe(np.abs(X_ - .5), .455, .465, .003))[..., None]; rr = P.st.room(w, h)
    if text: t = letters(text, (int(w * .8), int(h * .22)), 'archivo-700.woff2'); a = np.zeros((h, w)); yy, xx = int(h * .33), (w - t.shape[1]) // 2; a[yy:yy + t.shape[0], xx:xx + t.shape[1]] = t; c = B.over(c, a, C('ffffff'))
    P.st.paint(rr, c); wt = np.zeros((len(co), len(f.names)), 'f4'); wt[:, f.ix(bone)] = 1; q = G.thing(P.st, f, co, T, wt, rr, uv); P.packz = cz - size[2] / 2; parts = [q]
    if pocket: s2 = (size[0] * .82, size[1] * .42, .05); co, T, uv = G.box((0, y - size[1] * .22, cz - size[2] / 2 - .012), s2, .02); parts.append(G.thing(P.st, f, co, T, wt[:len(co)] if len(co) <= len(wt) else np.repeat(wt[:1], len(co), 0), rr, uv))
    if straps:
        rs = G.flat(P.st, trim); sel = np.isin(f.part, (0, 4)) & np.isin(L, (B.TORSO, B.UPPER)); low = y - size[1] * .42; sh = .105 if P.sex == 'm' else .088
        for s in (1, -1): parts.append(G.ribbon(P.st, f, sel, [(s * (sh - .02), y + size[1] * .40, back - .01), (s * sh, ch - .035, -.05), (s * (sh + .012), ch - .07, .07), (s * (sh + .025), ch - .20, .12), (s * (sh + .045), low + .10, .07), (s * (sh + .035), low + .02, -.05), (s * size[0] * .42, low, back - .02)], [.05, .055, .055, .05, .03, .022, .022], rs, .009, n=34))
    P.add(*parts)
def letters(t, box, font): # writing as a mask
    F_ = FONTS + font; n = 10
    while True:
        f = ImageFont.truetype(F_, n + 2); q = f.getbbox(t)
        if q[2] - q[0] > box[0] or q[3] - q[1] > box[1]: break
        n += 2
    f = ImageFont.truetype(F_, n); q = f.getbbox(t); im = Image.new('L', (q[2] - q[0] + 2, q[3] - q[1] + 2)); ImageDraw.Draw(im).text((1 - q[0], 1 - q[1]), t, 255, f); return np.asarray(im) / 255.
def lanyard(P, col, card='ffffff', y=None, head='2a5ca8', logo=None): # a band round the neck with an identity card
    f = P.f; L = limbs(P); tor = np.isin(f.part, (0, 4)) & np.isin(L, (B.TORSO, B.HIP, B.NECK)); ch = f.joint('Neck')[1]; y = y or ch - .36; r = G.flat(P.st, col); g = .008; m = P.sex == 'm'; a = .070 if m else .058; z = np.nan_to_num(G.surf(f, tor, [0], [y])[0], nan=.1)
    for s in (1, -1): P.add(G.ribbon(P.st, f, tor, [(0, ch + .012, -.10), (s * a * .9, ch + .012, -.055), (s * a, ch - .008, .02), (s * a * .75, ch - .09, .10), (s * .022, y + .10, z + .01), (s * .004, y + .01, z + .01)], .013, r, g, n=22))
    w, h = 54, 80; X_, Y_ = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); c = np.zeros((h, w, 3)) + C(card, .8); c = B.over(c, (Y_ < .22) * 1., C(head)); ph = (np.abs(X_ - .5) < .2) & (np.abs(Y_ - .45) < .16); c = B.over(c, ph * 1., C('8a9aa8')); c = B.over(c, (np.hypot(X_ - .5, (Y_ - .42) * 1.4) < .1) * 1., np.array(P.o['face']['colour']) * .6); [None for _ in ()]
    for yy, ww in ((.70, .32), (.78, .24), (.86, .28)): c = B.over(c, ((np.abs(Y_ - yy) < .018) & (np.abs(X_ - .5) < ww)) * .7, C('404850'))
    rr = P.st.room(w, h); P.st.paint(rr, c); co, T, uv = G.box((0, y - .035, z + .011), (.056, .086, .004), .0015, 2); wt = np.repeat(G.like(np.array([[0, y, z]]), f, tor, .05), len(co), 0); P.add(G.thing(P.st, f, co, T, wt, rr, uv))
def glasses(P, col='101010', kind='square', rad=.0015, w=.0245, h=.0185, drop=.004):
    f = P.f; hd = f.part == 1; e = (f.joint('LEye') + f.joint('REye') * [-1, 1, 1]) / 2; y0 = e[1] - drop; nz = np.nanmax(G.surf(f, hd, [0, 0], [y0 + .004, y0 + .008])); brow = np.nanmax(G.surf(f, hd, [.03, .035, .04], [y0 + h * .9] * 3)); z0 = max(nz + .002, brow + .004); p = {'square': 3.6, 'round': 2., 'soft': 2.7}[kind]; cx = e[0] + .001; hp = f.co[np.unique(f.tri[hd])]; side = np.abs(hp[(np.abs(hp[:, 1] - y0) < .012) & (hp[:, 2] < .025) & (hp[:, 2] > -.012)][:, 0]); xs = np.quantile(side, .60) + .0015; zz = lambda x: z0 - (np.abs(x) / .07) ** 2 * .013; r = P.st.room(10, 10, True); P.st.paint(r, np.zeros((10, 10, 3)) + C(col)); L = []; a = np.linspace(0, 2 * np.pi, 21)[:-1]; ell = lambda t: np.sign(t) * np.abs(t) ** (2 / p)
    for s in (1, -1): x = s * cx + w * ell(np.cos(a)); y = y0 + h * ell(np.sin(a)) * np.where(np.sin(a) > 0, .95, 1); L.append(G.wire(np.stack([x, y, zz(x)], 1), rad, 4, True)); ox = s * (cx + w); hy = y0 + h * .45; L.append(G.wire([(ox, hy, zz(ox)), (s * (abs(ox) + min(.003, max(xs - abs(ox), .001))), hy + .001, zz(ox) - .006), (s * xs, hy + .001, .02), (s * (xs + .002), hy, -.022), (s * (xs + .001), hy - .012, -.040)], rad * 1.0, 4))
    b = cx - w; L.append(G.wire([(-b, y0 + h * .35, zz(b)), (0, y0 + h * .48, zz(0) + .001), (b, y0 + h * .35, zz(b))], rad, 4)); [P.add(G.thing(P.st, f, co, T, 'Head', r)) for co, T in L]
def middle(P): # the middle of the skull
    f = P.f; e = f.joint('LEye'); p = f.co[np.unique(f.tri[np.isin(f.part, (1, 2))])]; q = p[(p[:, 1] > e[1]) & (np.abs(p[:, 0]) < .03)]; return np.array([0, e[1] + .030, (np.quantile(q[:, 2], .02) + q[:, 2].max()) / 2]), e
def under(P, low, c, edge=2.): # the loose hair under a cap goes
    f = P.f; m = G.mid(f) - c; az = np.degrees(np.arctan2(m[:, 0], m[:, 2])); el = np.degrees(np.arctan2(m[:, 1], np.hypot(m[:, 0], m[:, 2]))); lim = np.array([low(a) for a in az]); P.drop((f.part == 2) & (el > lim - edge))
def cap(P, col, brim='532', length=.075, front=17., back=-6., margin=.007, half=62, droop=.35, kind='ball', seed=3, squash=None, logo=None): # a baseball cap; kind flat: flat cap, bucket: hat with a brim all round
    c, e = middle(P); low = lambda a: front + (back - front) * step(20, 150, abs(a)) if kind != 'bucket' else front * .5 + 0 * a; under(P, low, c); w, h = 260, 70; u, v = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); cl = np.array(col) * weave(h, w, k=.05, seed=seed)[..., None]; seams = stripe(np.abs((u * 6) % 1 - .5), .485, .6, .006) if kind == 'ball' else 0 * u; cl = cl * (1 - .35 * seams - .3 * stripe(v, .86, .875, .005) - .15 * step(.2, 0, v))[..., None]
    if logo is not None: cl = logo(cl, u, v)
    r = P.st.room(w, h); P.st.paint(r, cl); sq = None if squash is None else squash; q = G.dome(P.st, P.f, r, c, low, margin, squash=sq); rb = P.st.room(60, 24); bc = np.array(col if brim == '532' else brim) * weave(24, 60, k=.05)[..., None]; P.st.paint(rb, bc * (1 - .25 * stripe(np.linspace(0, 1, 24)[:, None] * np.ones((1, 60)), .3, .34, .03) - .25 * stripe(np.linspace(0, 1, 24)[:, None] * np.ones((1, 60)), .6, .64, .03))[..., None]); P.add(q, G.brim(P.st, P.f, rb, q.rim, 180 if kind == 'bucket' else half, length, droop, 27 if kind == 'bucket' else 15)); return q
def visor(P, col, length=.085, front=20., half=80, droop=.16, tint=None): # a sun visor: a band and a wide shade
    c, e = middle(P); low = lambda a: front - 26 * step(20, 150, abs(a)); r = P.st.room(40, 12); P.st.paint(r, np.zeros((12, 40, 3)) + np.array(col)); full = G.dome(P.st, P.f, r, c, low, .006, nv=8); n = 27; k = full.co[:n * 2]; rim = full.rim; up = rim + (k[n:2 * n] - rim) * (.028 / np.linalg.norm(k[n:2 * n] - rim, axis=1).mean()); co = np.vstack([rim, up]); u, v = np.meshgrid(np.arange(n) / (n - 1), [1, 0]); q = G.fig(P.f, co, G.grid(2, n), P.st.uv(r, u, v).reshape(-1, 2), G.bone(P.f, co, 'Head')); s = (surface(co, q.tri) * (co - c)).sum(1).mean()
    if s < 0: q.tri = q.tri[:, ::-1]; q.uv = q.uv[:, ::-1]; q.n = surface(co, q.tri)[q.tri]
    rb = P.st.room(60, 30); P.st.paint(rb, np.zeros((30, 60, 3)) + np.array(col if tint is None else tint) * weave(30, 60, k=.03)[..., None]); P.add(q, G.brim(P.st, P.f, rb, rim, half, length, droop, 17))
def helmet(P, col, stripe_='ffffff', text=None): # an open scooter helmet
    c, e = middle(P); c = c - [0, .012, 0]; low = lambda a: 22 - 60 * step(38, 72, abs(a)); under(P, lambda a: -45, c); w, h = 260, 110; u, v = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); az = ((u + .5) % 1 - .5) * 360; cl = np.zeros((h, w, 3)) + np.array(col); cl = B.over(cl, stripe(np.abs(az), 0, 9, 1.5) * step(.0, .1, v) + stripe(np.abs(np.abs(az) - 180), -1, 9, 1.5) * step(0, .1, v), C(stripe_)); cl = B.over(cl, stripe(v, .95, 1.01, .008), C('151515'))
    if text: t = letters(text, (50, 17), 'archivo-700.woff2'); [cl.__setitem__((slice(52, 52 + t.shape[0]), slice(int(x) - t.shape[1] // 2, int(x) - t.shape[1] // 2 + t.shape[1])), B.over(cl[52:52 + t.shape[0], int(x) - t.shape[1] // 2:int(x) - t.shape[1] // 2 + t.shape[1]], t, C(stripe_))) for x in (w * .325, w * .675)]
    r = P.st.room(w, h); P.st.paint(r, cl); q = G.dome(P.st, P.f, r, c, low, .021, nu=32, nv=9); P.add(G.both(q, .014)); rs = G.flat(P.st, C('151515')); j = P.f.joint('Head')[1]; hd = P.f.part == 1; x = q.rim
    for s in (1, -1): i = np.argmin(np.abs(np.arange(33) / 32 * 360 - (95 if s > 0 else 265))); p = x[i]; P.add(G.ribbon(P.st, P.f, np.isin(P.f.part, (1,)), [p * [.94, 1, 1], (p[0] * .72, p[1] - .055, .012), (0, j - .035 + .0, .030)], .016, rs, .003, w='Head'))
def scarf(P, col, tail=.26, thick=(.024, .044), y=None, design=None, side=1, wide=.09): # wound once round the neck, one end hanging in front
    f = P.f; ch = f.joint('Neck')[1]; y = y or ch + .012; a = np.arange(28) / 28 * 2 * np.pi; sel = np.isin(f.part, (0, 1, 5, 4)); p = f.co[np.unique(f.tri[sel])]; p = p[(np.abs(p[:, 1] - y) < .02) & (np.abs(p[:, 0]) < .12)]; c = np.array([0, y, (p[:, 2].max() + p[:, 2].min()) / 2]); D = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); R = np.quantile(np.clip((p - c) @ D.T, 0, .12), .97, axis=0); R = R * .5 + .25 * (np.roll(R, 2) + np.roll(R, -2)); mid = c + D * (R + thick[0] * .30)[:, None] + np.array([0, 1, 0]) * (-.020 * np.cos(a) + .008 * np.sin(a * 2 + .6))[:, None]; k = 8; b = np.arange(k + 1) / k * 2 * np.pi; w, h = 300, 60; u, v = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); cl = np.array(col) * weave(h, w, k=.08, scale=3)[..., None]
    if design: cl = design(cl, u * .9, v * .22)
    fo = np.sin(v * 2 * np.pi * 4 + np.sin(u * 14) * .8); r = P.st.room(w, h); P.st.paint(r, cl * (1 - .22 * step(.2, -1, fo))[..., None], B.tonormal(fo * 2.4, 1.)); mid = np.vstack([mid, mid[:1]]); a_ = np.append(a, 0) * 2; D = np.vstack([D, D[:1]]); co = (mid[:, None] + D[:, None] * (np.cos(b)[None, :, None] * thick[0] * (1 + .22 * np.sin(b[None] * 3 + a_[:, None] * 1.5))[..., None]) + np.array([0, 1, 0]) * (np.sin(b)[None, :, None] * thick[1])).reshape(-1, 3); uu, vv = np.meshgrid(np.linspace(0, 1, 29), np.linspace(0, 1, k + 1), indexing='ij'); q = G.fig(f, co, G.grid(29, k + 1), P.st.uv(r, uu, vv).reshape(-1, 2), G.like(co, f, np.isin(f.part, (0, 1, 5)), .05))
    if (q.n.mean(1) * (co[q.tri].mean(1) - np.repeat(mid, 9, 0)[q.tri[:, 0]])).sum() < 0: q.tri = q.tri[:, ::-1]; q.uv = q.uv[:, ::-1]; q.n = surface(co, q.tri)[q.tri]
    L = limbs(P); tor = np.isin(f.part, (0, 4)) & np.isin(L, (B.TORSO, B.HIP)); P.add(q)
    if tail: z = mid[0][2]; t = G.ribbon(P.st, f, tor, [(side * .030, y - .01, z + .014), (side * .040, y - .07, z + .016), (side * .045, y - .07 - tail * .5, .14), (side * .048, y - .07 - tail, .14)], [wide * .7, wide, wide * 1.05, wide * 1.1], (r[0], r[1], 120, h), .012, n=12, across=4); P.add(G.both(t, .006))
def plait(P, col, y1=1.10, rad=.017, side=0., y0=None): # a plait down the back
    f = P.f; ch = f.joint('Neck')[1]; y0 = y0 or ch + .075; L = limbs(P); sel = np.isin(f.part, (0, 1, 4, 5)); hd = f.co[np.unique(f.tri[np.isin(f.part, (1, 2))])]; zb = hd[np.abs(hd[:, 1] - y0) < .02][:, 2].min(); tor = np.isin(f.part, (0, 4)) & np.isin(L, (B.TORSO,)); ys = np.linspace(y0, y1, 30); zs = G.surf(f, tor, np.full(30, side), ys, -1); zs = np.where(np.isfinite(zs), zs, zb); t = np.linspace(0, 1, 30); zs = np.minimum(zs, zb * (1 - step(0, .35, t)) + zs * step(0, .35, t)) - rad * .75; zs = np.convolve(np.pad(zs, 3, 'edge'), np.ones(7) / 7, 'valid'); p = np.stack([side * step(0, .4, t) + 0 * t, ys, zs], 1); k = 7; b = np.arange(k + 1) / k * 2 * np.pi; rr = rad * (1 - .35 * t) * (1 + .20 * np.sin(t * (y0 - y1) / .034 * 2 * np.pi)); rr[-1] *= .3; co = (p[:, None] + np.stack([np.cos(b), 0 * b, np.sin(b) * .8], 1)[None] * rr[:, None, None]).reshape(-1, 3); w, h = 64, 200; u, v = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); x = np.abs((u * 2) % 1 - .5) * 2; q = np.sin((v * (y0 - y1) / .034 + x * .9) * 2 * np.pi); fine = blur(np.random.default_rng(3).normal(0, 1, (h, w)), .8); cl = np.array(col) * (1 + .35 * q + .5 * fine)[..., None]; r = P.st.room(w, h); P.st.paint(r, np.clip(cl, 0, 1), B.tonormal(q * 2.5 + fine, 1.)); uu, vv = np.meshgrid(np.linspace(0, 1, k + 1), t); wt = G.like(co, f, sel, .05); hw = G.bone(f, co, 'Head'); s = np.repeat(step(.42, .12, t), k + 1)[:, None]; q = G.fig(f, co, G.grid(30, k + 1), P.st.uv(r, uu, vv).reshape(-1, 2), (wt * (1 - s) + hw * s).astype('f4'))
    if (q.n.mean(1) * (co[q.tri].mean(1) - np.repeat(p, k + 1, 0)[q.tri[:, 0]])).sum() < 0: q.tri = q.tri[:, ::-1]; q.uv = q.uv[:, ::-1]; q.n = surface(co, q.tri)[q.tri]
    P.add(q)
def studs(P, col='d8a848', rad=.0042, drop=0.):
    f = P.f; hd = f.part == 1; uv = np.array([[285 / N, 1 - 383 / N], [1 - 285 / N, 1 - 383 / N]]); y = f.joint('LEye')[1] - .03; p, _, _ = at_uv(f, hd, uv, np.array([[-.075, y, 0], [.075, y, 0]])); r = P.st.room(8, 8); P.st.paint(r, np.zeros((8, 8, 3)) + C(col, .8))
    for q in p:
        if np.isfinite(q).all(): co, T, uv_ = G.box(q + [np.sign(q[0]) * .002, -drop, .0], (rad * 2, rad * 2 + drop, rad * 2), rad * .95, 2); P.add(G.thing(P.st, f, co, T, 'Head', r))
def text(P, t, at, size, col, side=1, font='archivo-700.woff2'): # writing on the body picture: middle at = (x, y) metres, size (w, h) metres
    m = letters(t, (900, 300), font); c = P.c; sx = size[0] / m.shape[1]; h = m.shape[0] * sx; u = ((c.x - at[0]) * side / size[0] + .5) * m.shape[1]; v = (.5 - (c.y - at[1]) / h) * m.shape[0]; ok = (u >= 0) & (u < m.shape[1] - 1) & (v >= 0) & (v < m.shape[0] - 1) & (c.n[..., 2] * side > .15) & c.wide; a = np.zeros(c.x.shape); a[ok] = blur(m, 1.5)[v[ok].astype(int), u[ok].astype(int)]; P.bc = B.over(P.bc, a, np.array(col))
def erase(P, x, y, side=1, r=6, ch=None, a=None, n=None): # prints and badges go: the cloth round the box is drawn over them
    c = ch or P.c; m = (c.x > x[0]) & (c.x < x[1]) & (c.y > y[0]) & (c.y < y[1]) & (c.n[..., 2] * side > -.2) & c.wide; m = np.clip(blur(m.astype(float), 2) * 2.2, 0, 1); ring = np.clip(blur((m > .1).astype(float), r) * 6, 0, 1); src = (c.wide * (1 - (m > .02)) * (ring > .02)).astype(float)
    if a is not None: g = fill(a, src); return a * (1 - m[..., None]) + g * m[..., None]
    g = fill(P.bc, src); g = g * (1 + (B.noise(c.p, 420, 3) - .5) * .10)[..., None]; P.bc = P.bc * (1 - m[..., None]) + g * m[..., None]; P.bnm = P.bnm * (1 - .8 * m[..., None]) + np.array([.5, .5, 1]) * .8 * m[..., None]
def bits(P, x, y, size=.11): # small separate things on the clothes (pens, name plates, badges) go: those that lie wholly in the box
    f = P.f; sel = np.where(f.part == 0)[0]; q = f.take(f.part == 0); I = G.islands(q); t = q.co[q.tri]; out = np.zeros(len(f.tri), bool)
    for k in np.unique(I):
        m = I == k; lo, hi = t[m].min((0, 1)), t[m].max((0, 1))
        if lo[0] >= x[0] and hi[0] <= x[1] and lo[1] >= y[0] and hi[1] <= y[1] and (hi - lo).max() < size: out[sel[m]] = True
    P.drop(out); return out.sum()

def spread(P): # the body picture as if the clothes were laid flat: metres across, metres down; for checks and prints
    c = P.c; s, _ = armlen(P); arm = c.on('upper fore') > .5; a = np.arctan2(c.x, c.z + .02) * .155; b = np.arctan2(c.p[..., 2] + .02, c.y - (1.36 - .62 * (np.abs(c.x) - .2))) * .055; return np.where(arm, b, a), np.where(arm, s, 1.5 - c.y)
def check(P, m, cols, size=.05, wide=.32, line=None): # woven checks on the clothes: broad bands that darken each other and a thin line
    u, v = spread(P); f = lambda t: step(-.03, .03, np.abs((t / size) % 1 - .5) - .5 + wide); a, b = f(u), f(v); P.bc = B.over(P.bc, m * a * .55, np.array(cols[0]) * 1.); P.bc = B.over(P.bc, m * b * .55, np.array(cols[0]) * 1.)
    if line is not None or len(cols) > 1: g = lambda t: step(.06, .02, np.abs((t / size + .5) % 1 - .5) * 1.); P.bc = B.over(P.bc, m * np.maximum(g(u), g(v)) * .7, np.array(cols[1]))
def printed(P, m, fn, bg=None): # a print: fn(cloth, u, v, colour) as the ones in cloth.py
    u, v = spread(P); P.bc = P.bc * (1 - m[..., None]) + fn(P.bc, u, v, bg) * m[..., None]
def shawl(P, col, border=None, wide=.13, drop=1.02, gap=.012, design=None, seed=6, dip=1.27, fold=5): # a dupatta: in front from shoulder to shoulder, both ends hang down behind
    f = P.f; L = limbs(P); tor = np.isin(f.part, (0, 4, 5)) & np.isin(L, (B.TORSO, B.HIP, B.NECK, B.UPPER)); ch = f.joint('Neck')[1]; h = [(.105, drop, -.15), (.11, ch - .22, -.16), (.112, ch - .07, -.12), (.112, ch - .035, -.03), (.10, ch - .075, .06), (.055, dip + .035, .13), (0, dip, .14)]; g = h + [(-x, y, z) for x, y, z in h[-2::-1]]; w, h_ = 700, 96; u, v = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h_)); fo = np.sin(v * 2 * np.pi * fold + .7 * np.sin(u * 9)); c = np.array(col) * weave(h_, w, k=.05, seed=seed)[..., None]
    if design: c = design(c, u * 2., v * .3, border)
    if border is not None: e = np.maximum(np.maximum(step(.09, .07, v), step(.91, .93, v)), np.maximum(step(.035, .03, u), step(.965, .97, u))); c = B.over(c, e, np.array(border) * weave(h_, w)[..., None])
    c = c * (1 - .24 * step(.2, -1, fo))[..., None]; r = P.st.room(w, h_); P.st.paint(r, c, B.tonormal(fo * 2.6, 1.)); q = G.ribbon(P.st, f, tor, g, [wide, wide * .9, wide * .55, wide * .5, wide * .62, wide * .8, wide * .9, wide * .8, wide * .62, wide * .5, wide * .55, wide * .9, wide], r, gap, n=46, across=6, reach=.05); q = G.out_of(q, f, tor, gap * .6); P.add(G.both(q, .003))
def flowers(P, y=None, r=.045, col='f4f1e4'): # a string of jasmine round the knot of hair
    f = P.f; hd = f.co[np.unique(f.tri[f.part == 2])] if (f.part == 2).any() else f.co[np.unique(f.tri[f.part == 1])]; ch = f.joint('Neck')[1]; b = hd[(hd[:, 1] > ch + .03) & (hd[:, 1] < ch + .16)]; z = b[:, 2].min(); k = b[b[:, 2] < z + .045]; c = np.array([k[:, 0].mean(), k[:, 1].mean(), z + .040]); a = np.linspace(-1.25 * np.pi, .25 * np.pi, 19); R = .92 * max(r * .8, np.quantile(np.hypot(k[:, 0] - c[0], k[:, 1] - c[1]), .8)); co, T = G.wire(np.stack([c[0] + R * np.cos(a), c[1] + R * np.sin(a), c[2] + .004 * np.sin(a * 5)], 1), .0075, 6); rr = P.st.room(60, 60); g = np.random.default_rng(5).normal(0, 1, (60, 60)); g = blur(g, 1.4); g = g / g.std(); P.st.paint(rr, C(col, .8) * np.clip(1 + .22 * g, .45, 1.2)[..., None]); P.add(G.thing(P.st, f, co, T, 'Head', rr))

def clearskin(P, a=.11): # tattoos and marks on bare arms go
    m = P.skin * P.c.on('fore upper'); L = lum(P.bc); g = np.clip(m, 0, 1); q = blur(L * g, 16) / np.maximum(blur(g, 16), .02); d = np.clip(blur(((L / np.maximum(q, 1e-3) < 1 - a) * (g > .6)).astype(float), 4) * 3, 0, 1); f = fill(P.bc, np.clip(g * (1 - d), 0, 1)); P.bc = P.bc * (1 - d[..., None]) + f * d[..., None]

def wide_sleeves(P, by=.045): # the soft curve under the arm of a jeogori
    f = P.f; v = np.zeros(len(f.co), bool); v[np.unique(f.tri[body(P)])] = True; g = np.zeros((10, len(f.co))); [np.add.at(g, B.limb(k), f.w[:, i]) for i, k in enumerate(f.names)]; arm = (g[B.UPPER] + g[B.FORE]).clip(0, 1) * v; n = surface(f.co, f.tri); D_ = np.zeros_like(f.co)
    for s in 'LR': a, b, c = (f.joint(f'{s} {k}') for k in ('UpperArm', 'Forearm', 'Hand')); u = unit(c - a); L = np.linalg.norm(c - a); t = (f.co - a) @ u / L; side = np.sign(f.co[:, 0]) == np.sign(a[0]); k = arm * side * np.sin(np.clip((t - .12) / .84, 0, 1) * np.pi) ** .8; D_ += n * (k * .012)[:, None] + np.array([0, -1, 0]) * (k * by * step(.1, -.9, n[:, 1]))[:, None]
    P.f = move(f, f.co + D_)
def collar(P, col, y=None, wide=.024, over=.0, low=.20, side=1): # the crossed white band of a hanbok
    f = P.f; L = limbs(P); tor = np.isin(f.part, (0, 4, 5)) & np.isin(L, (B.TORSO, B.NECK)); ch = f.joint('Neck')[1]; r = G.flat(P.st, col); a = .060 if P.sex == 'm' else .050
    for s in (1, -1): q = G.ribbon(P.st, f, tor, [(0, ch + .006, -.11), (s * a * .75, ch + .006, -.075), (s * a * 1.02, ch - .015, .02), (s * a * .62, ch - .07, .09), (-s * .014 * side, ch - .13, .12), (-s * .030, ch - low * (1 if s == side else .78), .13)], [wide, wide, wide, wide, wide, wide * .8], r, .010 if s == side else .008, n=22); P.add(q)
def ties(P, col, at=(.035, 1.24), long=.42, wide=.034): # the long ribbon that closes it: a loop and two ends
    f = P.f; L = limbs(P); tor = np.isin(f.part, (0, 4)) & np.isin(L, (B.TORSO, B.HIP, B.THIGH)); r = G.flat(P.st, col, 30, 12); x, y = at
    for g, w_ in (([(x, y, .16), (x + .012, y - long * .5, .17), (x + .010, y - long, .18)], wide), ([(x - .012, y, .16), (x - .030, y - long * .42, .17), (x - .034, y - long * .82, .18)], wide), ([(x, y + .004, .165), (x - .05, y + .012, .165), (x - .098, y - .004, .16)], wide * 1.1)): q = G.ribbon(P.st, f, tor, g, [w_ * .6, w_, w_], r, .010, n=9); P.add(G.both(q, .002))
