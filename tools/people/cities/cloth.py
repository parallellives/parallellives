# Whole garments: sari, dupatta, wrapped cloth, long coats, quilting; and the weaves, checks and borders on them.
import numpy as np
from kit import *
import body as B, wear as G, heads as H
def C(h, k=.55): a = lin(np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.) * k; return a * .9 + a @ LUM * .1 # 'rrggbb' as light; the game's exposure is bright, cloth in sunlight needs less
def weave(h, w, scale=2, k=.035, seed=1): r = np.random.default_rng(seed); a = r.normal(0, 1, (h, w)); return 1 + k * (blur(a, .7 * scale / 2) * 2.2 + r.normal(0, .35, (h, w)))
def folds(h, w, n, depth=1., seed=3, sway=.25): # soft folds running along the height: height picture, and the shade they throw
    r = np.random.default_rng(seed); v = np.linspace(0, 1, h)[:, None]; u = np.linspace(0, 1, w)[None]; a = 0
    for i in range(3): f = n * (i + 1) * (1 + r.uniform(-.15, .15)); a = a + np.sin(2 * np.pi * (f * (u + sway * .1 * np.sin(v * np.pi * r.uniform(.5, 1.6) + r.uniform(0, 6)))) + r.uniform(0, 6)) / (i + 1)
    a = a / 1.8 * depth; return a, 1 - .16 * depth * step(.2, -1, a) * 1.
def stripe(x, a, b, soft): return step(a - soft, a + soft, x) * step(b + soft, b - soft, x)
def sari(P, main, border, blouse, motif=None, tail=None, waist=1.045, edge=.055, sleeve=None, seed=1, gold=None, low=1.14):
    # body: a figure in a close short-sleeved top. Skirt with pleats in front, the end drawn over the chest and the left shoulder, hanging at the back
    f, st = P.f, P.st; main, border, blouse = (np.array(c, float) for c in (main, border, blouse)); tail = border if tail is None else np.array(tail, float); L = G.limbs(f); m = G.mid(f); legs = np.isin(L, (B.HIP, B.THIGH, B.CALF)) & (f.part == 0) & (m[:, 1] < 1.10) | (L == B.FOOT) & (m[:, 1] > .10); under = f.take(np.isin(L, (B.HIP, B.THIGH, B.CALF, B.FOOT, B.TORSO)) & (f.part == 0) & (m[:, 1] < 1.2)); P.legs = under
    ys = np.concatenate([np.linspace(waist, .92, 5), np.linspace(.86, .055, 14)]); y01 = (waist - ys) / waist; R = G.hull(under, np.ones(len(under.tri), bool), np.maximum(ys, .10), 48, .010, .035, 1.6, grow=.006 + .030 * y01 ** 1.3); R[..., 1] = ys[:, None]; nt = R.shape[1]; a = (np.arange(nt) / nt * 2 * np.pi + np.pi) % (2 * np.pi) - np.pi
    pl = np.exp(-.5 * ((a - .10) / .22) ** 2); D = unit(R * [1, 0, 1] - [0, 0, -.01]); R += D * ((.009 * np.sin(a * 21) + .010) * pl * step(.02, .25, y01)[:, None] + .006 * np.sin(a * 5 + y01[:, None] * 3 + seed) * (1 - pl) * y01[:, None])[..., None]; back = np.cos(a) < -.3; R[..., 2] = np.where(back[None], R[..., 2] - .004, R[..., 2])
    w, h = 620, 300; r = st.room(w, h); u, v = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); ua = ((u + .5) % 1 - .5) * 2 * np.pi; pk = np.exp(-.5 * ((ua - .10) / .24) ** 2); hgt, sh = folds(h, w, 9, 1., seed); hp = np.sin(ua * 21); shade = sh * (1 - pk) + (1 - .30 * step(.1, -1, hp)) * pk; b = edge / waist; cl = main[None, None] * weave(h, w, seed=seed)[..., None]
    if motif: cl = motif(cl, u * 1.15, v * waist, border)
    e = step(1 - b - .004, 1 - b + .004, v)[..., None]; line = (stripe(v, 1 - b - .020, 1 - b - .013, .003) + stripe(v, 1 - b * .55, 1 - b * .42, .003))[..., None]; g = border if gold is None else np.array(gold, float); cl = cl * (1 - e) + border * weave(h, w, seed=seed + 1)[..., None] * e; cl = cl * (1 - line * .85) + g * line * .85; cl = cl * shade[..., None] * (1 - .25 * step(.12, 0, v))[..., None]; st.paint(r, cl, B.tonormal(hgt * (1 - pk) * 3 + hp * pk * 4, 1.0))
    skirt = G.tube(st, f, R, r, .10, legs | (L == B.FOOT) & (f.part == 0), inside=False, even=0); import dress; skirt.w = dress.drape(f, skirt.co, np.isin(L, (B.HIP, B.TORSO)) & (f.part == 0)); P.lids.append(G.closing(st, skirt, R, r, .115)); skirt = G.lined(skirt, .40)
    # the end: a band cut from the shape of the top
    zs = -.045; up = lambda c: np.where(c[:, 2] > zs, .0, 0); k = 1 / np.hypot(1, .98)
    hU = lambda c: (1 - step(zs - .03, zs + .03, c[:, 2])) * (c[:, 0] - .030) + step(zs - .03, zs + .03, c[:, 2]) * k * (1.250 + .98 * (c[:, 0] + .17) - c[:, 1] + .008)
    hL = lambda c: (1 - step(zs - .03, zs + .03, c[:, 2])) * (.172 - c[:, 0]) + step(zs - .03, zs + .03, c[:, 2]) * np.minimum(k * (c[:, 1] - (.985 + .92 * np.maximum(c[:, 0] + .10, 0))) + .008, .9); hD = lambda c: np.where(c[:, 2] > zs - .02, 1, c[:, 1] - 1.16)
    s = G.shell(f, np.isin(L, (B.TORSO, B.HIP, B.UPPER)) & (f.part == 0) & (m[:, 1] > .93) & (np.abs(m[:, 0]) < .235), [hU, hL, hD], lambda c: .013 + .010 * step(1.38, 1.45, c[:, 1]) + .004 * np.sin(hU(c) / np.maximum(hU(c) + hL(c), .02) * 2 * np.pi * 4), 5); a_, b_ = np.maximum(hU(s.co), 0), np.maximum(hL(s.co), 0); av = a_ / np.maximum(a_ + b_, 1e-4); front = s.co[:, 2] > zs; al = np.where(front, ((s.co[:, 0] + .17) * k + (s.co[:, 1] - 1.0) * .98 * k), .44 + (1.455 - s.co[:, 1])); W, HH = 1.35, 1.
    wb, hb = 640, 150; rb = st.room(wb, hb); u, v = np.meshgrid(np.linspace(0, 1, wb), np.linspace(0, 1, hb)); hp = np.sin(v * 2 * np.pi * 5 + .6 * np.sin(u * 5)); cl = main[None, None] * weave(hb, wb, seed=seed + 5)[..., None]
    if motif: cl = motif(cl, u * W, v * .30, border)
    e = np.maximum(step(.115, .095, v), step(.885, .905, v)); line = stripe(v, .14, .16, .006) + stripe(v, .84, .86, .006); en = step(.905, .915, u); cl = B.over(B.over(cl, e, border * weave(hb, wb)[..., None]), line * .85, g); cl = B.over(cl, en, tail * weave(hb, wb)[..., None]); [None for _ in ()]
    for x in (.93, .95, .985): cl = B.over(cl, stripe(u, x, x + .008, .002) * .85, g)
    cl = cl * (1 - .20 * step(.2, -1, hp) * step(1, .8, u))[..., None]; st.paint(rb, cl, B.tonormal(hp * 3.2 * step(1, .85, u), 1.)); s.uv = st.uv(rb, np.clip(al / W, 0, 1), av)[s.tri]; q = G.both(s, .0015)
    # what hangs down behind
    nu, nv = 13, 9; t = np.linspace(0, 1, nu); y = 1.215 - t * .50; X = np.linspace(.030, .172, nv); Pn = np.zeros((nu, nv, 3)); bk = f.co[np.unique(f.tri[(f.part == 0) & np.isin(L, (B.TORSO, B.HIP, B.THIGH))])]; both_ = np.vstack([bk, R.reshape(-1, 3), s.co[s.co[:, 2] < zs]])
    zz = np.array([[-(-both_[(np.abs(both_[:, 1] - yy) < .04) & (np.abs(both_[:, 0] - xx) < .035)][:, 2]).max() if ((np.abs(both_[:, 1] - yy) < .04) & (np.abs(both_[:, 0] - xx) < .035)).any() else -.12 for xx in X] for yy in y]); zz = np.minimum.accumulate(zz, 0); zz = (zz + np.roll(zz, 1, 1) + np.roll(zz, -1, 1)) / 3 if False else zz; Pn[..., 0] = X[None] * (1 - .10 * t[:, None]) + .004; Pn[..., 1] = y[:, None]; Pn[..., 2] = zz - .010 - .006 * np.sin(np.linspace(0, 1, nv) * 2 * np.pi * 2)[None] * step(0, .3, t)[:, None]; Pn[0] = np.where(np.isfinite(Pn[0]), Pn[0], 0)
    ww = G.like(Pn.reshape(-1, 3), f, np.isin(L, (B.TORSO, B.HIP)) & (f.part == 0), .06); hang = np.repeat(step(.95, .70, y), nv)[:, None]; sway = np.zeros_like(ww); sway[:, f.ix('Pelvis')] = .62; sway[:, f.ix('L Thigh')] = .26; sway[:, f.ix('R Thigh')] = .12; ww = ww * (1 - hang) + sway * hang; r2 = (rb[0] + int(.505 * wb), rb[1], int(.49 * wb), hb); tl = G.strap(st, f, Pn[:, ::-1] if False else Pn, r2, ww.astype('f4'))
    c0 = m; cov = (f.part == 0) & np.isin(L, (B.TORSO, B.HIP)) & (np.minimum(hU(m), hL(m)) > .035) & (hD(m) > .03) & (m[:, 1] < 1.36); P.drop(legs | cov); P.add(skirt, q, tl); P.sari = dict(blouse=blouse, low=low, waist=waist)
def ankles(P): P.bc = B.over(P.bc, P.c.on('calf foot') * step(.050, .062, P.c.y), np.array(P.o['face']['colour']) * P.o.get('neck', 1) * .85)
def choli(P): # the top becomes a blouse, the skin shows below it
    o = P.sari; c = P.c; ankles(P); t = c.on('torso upper hip') * (1 - P.skin); L = lum(P.bc); P.bc = B.dye(P.bc, t, o['blouse'], contrast=.7); b = t * step(o['low'] + .004, o['low'] - .004, c.y) * (np.abs(c.x) < .24); sk = np.array(P.o['face']['colour']) * P.o.get('neck', 1) * .92; f = blur(L, 3); f = np.clip(f / np.median(f[b > .5]), .75, 1.2) if (b > .5).any() else f; P.bc = B.over(P.bc, b, sk * f[..., None]); P.bnm = P.bnm * (1 - .7 * b[..., None]) + np.array([.5, .5, 1]) * .7 * b[..., None]; hem = t * stripe(c.y, o['low'], o['low'] + .012, .002); P.bc = P.bc * (1 - .35 * hem[..., None])
def dots(size=.0045, step_=.055, colour=None): # small woven figures, set like the five on a die
    def g(cl, x, y, border):
        c = border if colour is None else np.array(colour, float); q = 0
        for o in (0, .5): dx = (x / step_ + o) % 1 - .5; dy = (y / step_ + o) % 1 - .5; q = q + step(1.25, .8, np.hypot(dx, dy * .8) * step_ / size)
        return B.over(cl, np.clip(q, 0, 1) * .85, c)
    return g
def checks(step_=.04, width=.0016, colour=None, k=.7):
    def g(cl, x, y, border): c = border if colour is None else np.array(colour, float); a = lambda t: step(width * 1.4, width * .6, np.abs((t / step_) % 1 - .5) * step_); return B.over(cl, np.maximum(a(x), a(y)) * k, c)
    return g

def veshti(col, line, gold): # the white wrapped cloth of the south: a narrow border at the hem and down the open edge in front
    def g(u, v, W_, H_): h, w = u.shape; a, s = folds(h, w, 7, 1., 5); y = (1 - v) * H_; x = np.abs(u - .06) * W_; c = np.array(col) * weave(h, w, k=.03)[..., None] * (1 - (1 - s) * .9)[..., None]; e = np.maximum(step(.022, .018, y), step(.012, .009, x)); c = B.over(c, e, np.array(line)); c = B.over(c, np.maximum(stripe(y, .024, .032, .0015), stripe(x, .013, .019, .0015)), np.array(gold)); c = c * (1 - .35 * step(.030, .020, x) * step(.018, .022, x))[..., None]; return c, B.tonormal(a * 3, 1.)
    return g
