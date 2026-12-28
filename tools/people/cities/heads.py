# Heads: the hair of one figure on the body of another, and a face whose shape is mixed from several people and then bent further.
import numpy as np
from kit import *
import faces as F
PLANE = {'m': (1.545, -.28), 'f': (1.482, -.22)} # where the neck is joined: height, and how it leans with depth
def clip(f, sel, h, above): # cuts the chosen triangles along h(co) = 0; keeps the side above (h > 0) or below; the others stay as they are
    s = h(f.co) * (1 if above else -1); keep = ~sel; T, U, Nn, P = [], [], [], []; co, w = [f.co], [f.w]; new = {}; nv = len(f.co)
    def cut(a, b):
        nonlocal nv
        k = (min(a, b), max(a, b))
        if k not in new: t = s[k[0]] / (s[k[0]] - s[k[1]]); co.append((f.co[k[0]] * (1 - t) + f.co[k[1]] * t)[None]); w.append((f.w[k[0]] * (1 - t) + f.w[k[1]] * t)[None]); new[k] = nv; nv += 1
        return new[k]
    for t in np.where(sel)[0]:
        v = f.tri[t]; q = s[v] >= 0
        if q.all(): keep[t] = True; continue
        if not q.any(): continue
        pt = []
        for i in range(3):
            j = (i + 1) % 3
            if q[i]: pt.append((v[i], f.uv[t, i], f.n[t, i]))
            if q[i] != q[j]: r = s[v[i]] / (s[v[i]] - s[v[j]]); pt.append((cut(v[i], v[j]), f.uv[t, i] * (1 - r) + f.uv[t, j] * r, unit(f.n[t, i] * (1 - r) + f.n[t, j] * r)))
        for i in range(1, len(pt) - 1): a = (pt[0], pt[i], pt[i + 1]); T.append([p[0] for p in a]); U.append([p[1] for p in a]); Nn.append([p[2] for p in a]); P.append(f.part[t])
    g = Fig(co=np.vstack(co), w=np.vstack(w), tri=np.vstack([f.tri[keep], np.array(T, int).reshape(-1, 3)]), uv=np.concatenate([f.uv[keep], np.array(U).reshape(-1, 3, 2)]), n=np.concatenate([f.n[keep], np.array(Nn).reshape(-1, 3, 3)]), part=np.concatenate([f.part[keep], np.array(P, int)]), rest=f.rest, par=f.par, names=f.names); return g.take(np.ones(len(g.tri), bool))
def look(a, uv): x = np.clip((uv[..., 0] % 1.0001 * N).astype(int), 0, N - 1); y = np.clip(((1 - uv[..., 1] % 1.0001) * N).astype(int), 0, N - 1); return a[y, x]
def onto(p, f, sel): # nearest point of a surface (by its triangles' points and middles) and the normal there
    t = np.where(sel)[0]; c = np.concatenate([f.co[f.tri[t]].reshape(-1, 3), f.co[f.tri[t]].mean(1)]); n = np.concatenate([f.n[t].reshape(-1, 3), unit(f.n[t].mean(1))]); i, d = near(p, c, 3); k = 1 / (d + 1e-3); k /= k.sum(1, keepdims=True); nn = unit((n[i] * k[..., None]).sum(1)); q = c[i[:, 0]]; h = ((p - q) * nn).sum(1); return h, nn, d[:, 0]
def bent(f, D): return move(f, f.co + D)
# the shape of other people's faces, brought over by the common picture layout. shape: { name: share } (what is missing to 1 is the head's own)
def shaped(f, shape, hairy):
    hd = f.part == 1; v = np.unique(f.tri[hd]); uv = np.full((len(f.co), 2), np.nan); uv[f.tri[hd].reshape(-1)] = f.uv[hd].reshape(-1, 2); D = np.zeros((len(f.co), 3)); py = (1 - uv[:, 1]) * N; px = uv[:, 0] * N; skinny = np.zeros(len(f.co)); skinny[v] = 1 - look(hairy, uv[v]); inner = np.zeros(len(f.co), bool); inner[v] = (py[v] > 600) & (px[v] < 372)
    for n, k in shape.items():
        o = load(n); P, T, _ = at_uv(o, o.part == 1, uv[v], f.co[v]); d = P - f.co[v]; ok = np.isfinite(d).all(1) & (np.linalg.norm(np.nan_to_num(d), axis=1) < .035) & ((skinny[v] > .5) | inner[v]) & ((np.nan_to_num(py[v]) < 520) | inner[v]) & ((np.abs(px[v] - 512) < 330) | inner[v])
        e = np.zeros((len(f.co), 3)); good = v[ok]; e[good] = d[ok]; rest = np.setdiff1d(v, good); i, r = near(f.co[rest], f.co[good], 6); q = 1 / (r + .004); q /= q.sum(1, keepdims=True); e[rest] = (e[good][i] * q[..., None]).sum(1) * np.exp(-(r[:, :1] / .055) ** 2); D += e * k
    j = np.setdiff1d(np.arange(len(f.co)), np.unique(f.tri[~np.isin(f.part, (0,))])) # the body stays
    low = step(0, .05, f.co[:, 1] - (PLANE['m' if f.co[:, 1].max() > 1.76 else 'f'][0] - .015)); D *= low[:, None]; loose = np.setdiff1d(np.unique(f.tri[f.part == 2]), v)
    if len(loose): i, r = near(f.co[loose], f.co[v], 5); q = 1 / (r + .003); q /= q.sum(1, keepdims=True); D[loose] = (D[v][i] * q[..., None]).sum(1)
    D[v] = smooth(f, D, 2, .35)[v]; D[j] = 0; balls(f, D); bones(f, D); return bent(f, D)
def balls(f, D): # an eyeball stays round: it moves in one piece, as far as the lids round it do
    for e in ('REye', 'LEye'): m = f.w[:, f.ix(e)] > .5; c = f.joint(e) + [0, 0, .012]; lid = (f.w[:, [f.ix(e + 'BlinkTop'), f.ix(e + 'BlinkBottom')]].sum(1) > .3) & ~m; D[m] = D[lid].mean(0) if lid.any() else 0
def bones(f, D): # the small bones of the face go with the skin they move
    for k, n in enumerate(f.names):
        if any(q in n for q in SKIP): w = f.w[:, k] * (f.w[:, k] > .2); s = w.sum(); f.rest[k][:3, 3] += (D * w[:, None]).sum(0) / s if s > 0 else 0
# places on the face, in pixels of the picture; the right hand ones are their mirror
SPOT = dict(eye=(442, 290), inner=(470, 293), outer=(411, 292), lid=(442, 278), brow=(438, 256), nasion=(512, 280), bridge=(512, 312), tip=(512, 346), wing=(479, 361), base=(512, 374), corner=(462, 415), upper=(512, 402), lower=(512, 430), chin=(512, 470), jaw=(352, 468), angle=(300, 440), bone=(372, 332), hollow=(385, 400), temple=(345, 250), fore=(512, 200), under=(442, 315), fold=(440, 385))
def bend(f, o): # o: { spot: (dx outwards, dy up, dz forwards in millimetres, reach in millimetres) }
    hd = (f.part == 1); D = np.zeros((len(f.co), 3)); v = np.unique(f.tri[f.part > 0]); ref = f.co[np.unique(f.tri[hd])]
    for k, (x, y, z, r) in o.items():
        px, py = SPOT[k.rstrip('_0123456789')]; uv = np.array([[px / N, 1 - py / N], [1 - px / N, 1 - py / N]]); P, _, _ = at_uv(f, hd, uv, np.array([[-.03 if px < 505 else 0, f.co[:, 1].max() - .15, .1], [.03 if px < 505 else 0, f.co[:, 1].max() - .15, .1]]))
        if abs(px - 512) < 5: P = P[:1]
        for p in P: s = np.sign(p[0]) if len(P) == 2 else 0; g = np.exp(-.5 * (np.linalg.norm(f.co[v] - p, axis=1) / (r / 1000)) ** 2); D[v] += g[:, None] * np.array([x * s, y, z]) / 1000
    if 'width' in o: pass
    balls(f, D); bones(f, D); return bent(f, D)
def ring(sex, hood=0): y0, k = PLANE[sex]; return lambda c: c[..., 1] - (y0 + k * c[..., 2]) - hood # height over the join
def graft(body, hair, sex, hairy_b, hairy_h, hood=0): # body figure with the head of another; hairy_*: where their pictures show hair. The body's own neck becomes part 5
    h = ring(sex, hood); b = body.copy(); q = hair.copy(); b.part[b.part > 2] += 3 if (b.part == 5).any() else 0; isb = b.part == 1; dark = lambda f, a: np.where(f.part == 1, look(a, f.uv.mean(1)), 0) > .5; mid = b.co[b.tri].mean(1)
    import wear; I = wear.islands(b.take(isb)); n = np.bincount(I); own = np.zeros(len(b.tri), bool); own[np.where(isb)[0]] = I != n.argmax() # knots and tails of its hair are pieces of their own
    b.part[(b.part == 2) | own | isb & dark(b, hairy_b) | (b.part > 2) & (mid[:, 1] > PLANE[sex][0] - .06)] = -1; b = b.take(b.part >= 0); b = clip(b, b.part == 1, lambda c: h(c) - .028, False); b.part[b.part == 1] = 5
    q = q.take(np.isin(q.part, (1, 2))); dk = dark(q, hairy_h); isq = np.where(q.part == 1)[0]; I = wear.islands(q.take(q.part == 1)); part = np.bincount(I, dk[isq]) / np.maximum(np.bincount(I), 1); dk[isq] |= part[I] > .45; hr = dk | (q.part == 2); # a piece of the picture that is mostly hair is hair as a whole, bright strands too
    q = clip(q, ~hr, h, True); nb = b.part == 5
    # the two necks overlap by three centimetres: the lower one runs up under the upper one
    if nb.any():
        r = np.unique(q.tri[q.part == 1]); d = h(q.co[r]); r = r[(d < .05)]; d = h(q.co[r]); e, n, far = onto(q.co[r], b, nb); k = (1 - step(.004, .05, d)) * (far < .02); q.co[r] -= n * ((e - .0004) * k)[:, None]
        v = np.unique(b.tri[nb]); d = h(b.co[v]); m = d > .001; e, n, far = onto(b.co[v[m]], q, q.part == 1); b.co[v[m]] -= n * (np.maximum(e + .0045 * step(.0, .014, d[m]), 0) * (far < .03))[:, None]
    b.rest = b.rest.copy()
    for i, n in enumerate(b.names):
        if any(s in n for s in SKIP): b.rest[i] = hair.rest[hair.ix(n)]
    q.rest, q.par, q.names = b.rest, b.par, b.names; return b.add(q)
