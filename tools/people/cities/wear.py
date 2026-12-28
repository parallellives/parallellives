# Clothes and things: pieces of other figures, cloth laid round the body, bags, caps, glasses. All of it is painted on a strip under the two squares of the picture (part 4).
import numpy as np
from kit import *
import body as B, heads as H
SW = 2 * N
class Strip:
    def __init__(s, high=384): s.h = high; s.c = np.zeros((high, SW, 3)) + .1; s.n = np.zeros((high, SW, 3)) + (.5, .5, 1.); s.x = s.y = 0; s.row = 0
    def room(s, w, h, right=False): # a free place, w x h pixels; left half: cloth, right half: anything
        w, h = int(np.ceil(w)), int(np.ceil(h))
        if s.x + w + 3 > SW: s.x = 0; s.y += s.row; s.row = 0
        assert s.y + h + 3 <= s.h, f'the strip is full: {w} x {h} at {s.x}, {s.y} of {s.h}'
        r = (s.x + 1, s.y + 1, w, h); s.x += w + 3; s.row = max(s.row, h + 3); return r
    def uv(s, r, u, v): return np.stack([(r[0] + .5 + np.asarray(u) * (r[2] - 1)) / SW, 1 - (r[1] + .5 + np.asarray(v) * (r[3] - 1)) / s.h], -1) # u, v in 0..1, v down
    def paint(s, r, c, n=None): # with a rim, for the smaller sizes of the picture
        x, y, w, h = r; X, Y = np.clip(np.arange(-1, w + 1), 0, w - 1), np.clip(np.arange(-1, h + 1), 0, h - 1); s.c[y - 1:y + h + 1, x - 1:x + w + 1] = c[Y][:, X]
        if n is not None: s.n[y - 1:y + h + 1, x - 1:x + w + 1] = n[Y][:, X]
def mid(f): return f.co[f.tri].mean(1)
def limbs(f): g = np.zeros((10, len(f.co))); [np.add.at(g, B.limb(n), f.w[:, k]) for k, n in enumerate(f.names)]; return np.array([g[:, t].sum(1).argmax() for t in f.tri])
def islands(f): # connected pieces of the picture layout
    key = np.column_stack([f.tri.reshape(-1), np.round(f.uv.reshape(-1, 2) * 4096).astype(int)]); _, i = np.unique(key, axis=0, return_inverse=True); i = i.reshape(-1, 3); p = np.arange(i.max() + 1)
    while True:
        m = p[i].min(1); q = p.copy(); [np.minimum.at(q, i[:, k], m) for k in range(3)]; q = q[q]
        if (q == p).all(): break
        p = q
    return p[i[:, 0]]
def borrow(st, f, c, n, scale=1.): # a piece of another figure (part 0) with its picture, c and n: its body picture and normals
    f = f.copy(); I = islands(f); L = []
    for k in np.unique(I): m = I == k; q = f.uv[m] % 1.00001; lo, hi = q.reshape(-1, 2).min(0), q.reshape(-1, 2).max(0); L.append((-(hi[1] - lo[1]), k, lo, hi))
    for _, k, lo, hi in sorted(L, key=lambda e: e[0]):
        m = I == k; x0, x1 = int(lo[0] * N) - 1, int(np.ceil(hi[0] * N)) + 1; y0, y1 = int((1 - hi[1]) * N) - 1, int(np.ceil((1 - lo[1]) * N)) + 1; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, N), min(y1, N); w, h = max(2, int((x1 - x0) * scale)), max(2, int((y1 - y0) * scale)); r = st.room(w, h)
        g = lambda a: np.dstack([np.asarray(Image.fromarray(a[y0:y1, x0:x1, j].astype('f4'), 'F').resize((w, h), Image.BOX if scale < 1 else Image.BILINEAR), float) for j in range(3)]); st.paint(r, g(c), g(n)); q = f.uv[m] % 1.00001; f.uv[m] = st.uv(r, (q[..., 0] * N - x0) / (x1 - x0), ((1 - q[..., 1]) * N - y0) / (y1 - y0))
    f.part[:] = 4; return f
def pad(f, sel): return np.concatenate([sel, np.zeros(len(f.tri) - len(sel), bool)]) if len(sel) < len(f.tri) else sel # a choice made before more was added
def like(co, f, sel, reach=.05, k=12): # weights for new points from the points of the body near them
    v = np.unique(f.tri[pad(f, sel)]); i, d = near(co, f.co[v], k); w = np.exp(-.5 * ((d - d[:, :1]) / reach) ** 2); w /= w.sum(1, keepdims=True); return (f.w[v][i] * w[..., None]).sum(1).astype('f4')
def fig(f, co, tri, uv, w, part=4, n=None): n = surface(co, tri) if n is None else n; return Fig(co=co, w=w, tri=tri, uv=uv[tri] if len(uv) == len(co) else uv, n=n[tri] if len(n) == len(co) else n, part=np.full(len(tri), part), rest=f.rest, par=f.par, names=f.names)
def bone(f, co, name): w = np.zeros((len(co), len(f.names)), 'f4'); w[:, f.ix(name)] = 1; return w
def grid(nu, nv, closed=False, flip=False): # triangles of a net of nu x nv points
    a = np.arange(nu * nv).reshape(nu, nv); i = np.arange(nu if closed else nu - 1); j = (i + 1) % nu; A, Bb, C, D = a[i][:, :-1], a[j][:, :-1], a[j][:, 1:], a[i][:, 1:]; t = np.concatenate([np.stack([A, Bb, C], -1).reshape(-1, 3), np.stack([A, C, D], -1).reshape(-1, 3)]); return t[:, ::-1] if flip else t
def both(q, gap=.0012): # cloth that is seen from both sides
    b = q.copy(); n = surface(q.co, q.tri); b.co = q.co - n * gap; b.tri = q.tri[:, ::-1]; b.uv = q.uv[:, ::-1]; b.n = -q.n[:, ::-1]; return q.copy().add(b)
def lined(q, y): # the inside of cloth only below height y, where it can be seen
    m = q.co[q.tri].mean(1)[:, 1] < y; b = both(q.take(m), .002); return q.add(b.take(np.arange(len(b.tri)) >= m.sum()))
def closing(st, q, R, r, y): # the cloth that closes a skirt inside, a little above the hem: whoever falls over is not hollow from below. A fan; every detail step gets its own (kit.close). q: the skirt (points in rows, not lined yet), r: its place in the strip
    ny, nt = R.shape[:2]; ys = R[:, :, 1].mean(1); k = int(np.clip(np.searchsorted(-ys, -y), 1, ny - 1)); t = np.clip((ys[k - 1] - y) / max(ys[k - 1] - ys[k], 1e-6), 0, 1); a = np.arange(nt); i, j = (k - 1) * (nt + 1) + a, k * (nt + 1) + a; co = q.co[i] * (1 - t) + q.co[j] * t; w = q.w[i] * (1 - t) + q.w[j] * t; c = co.mean(0); d = (co - c) * [1, 0, 1]; co = co - unit(d) * .006
    p = st.c[r[1]:r[1] + r[3], r[0]:r[0] + r[2]]; e = np.abs(p - np.median(p, (0, 1))).sum(-1); v, u = np.unravel_index(e.argmin(), e.shape); return dict(co=np.vstack([co, c]), w=np.vstack([w, w.mean(0)]), uv=st.uv(r, u / max(r[2] - 1, 1), v / max(r[3] - 1, 1)))
def smoothn(q, turns=3): n = surface(q.co, q.tri); n = unit(smooth(q, n, turns)); return n
def shell(f, sel, cuts, off, turns=8): # a layer over the body: the chosen triangles, cut along functions that must be > 0, moved outwards by off (metres, number or function of the points)
    q = f.take(sel); q.part[:] = 4
    for h in cuts: q = H.clip(q, np.ones(len(q.tri), bool), h, True)
    # points on the same spot belong together, or the layer tears
    _, first, inv = np.unique(np.round(q.co, 4), axis=0, return_index=True, return_inverse=True); q.co, q.w, q.tri = q.co[first], q.w[first], inv.reshape(-1)[q.tri]; q = q.take((q.tri[:, 0] != q.tri[:, 1]) & (q.tri[:, 1] != q.tri[:, 2]) & (q.tri[:, 0] != q.tri[:, 2])); n = smoothn(q, turns); q.co = smooth(q, q.co, turns, .5) * .6 + q.co * .4; q.co = q.co + n * (off(q.co)[:, None] if callable(off) else off); q.n = surface(q.co, q.tri)[q.tri]; return q
def out_of(q, f, sel, gap=.004, turns=2): # pushes the points of q out of the body
    for _ in range(turns): h, n, d = H.onto(q.co, f, sel); m = (h < gap) & (d < .07); q.co[m] += n[m] * (gap - h[m])[:, None]
    q.n = surface(q.co, q.tri)[q.tri]; return q
# ---- things with a shape of their own. co: list of rings (n x 3)
def loft(rings, cap=(False, False)):
    R = np.array(rings); nr, k = R.shape[:2]; co = R.reshape(-1, 3); t = grid(nr, k + 0)[:, :]; a = np.arange(nr * k).reshape(nr, k); T = []
    for i in range(nr - 1):
        for j in range(k): p, q = a[i, j], a[i, (j + 1) % k]; r, s = a[i + 1, (j + 1) % k], a[i + 1, j]; T += [[p, q, r], [p, r, s]]
    for e, on in ((0, cap[0]), (nr - 1, cap[1])):
        if on: co = np.vstack([co, R[e].mean(0)]); c = len(co) - 1; T += [[a[e, (j + 1) % k], a[e, j], c] if e == 0 else [a[e, j], a[e, (j + 1) % k], c] for j in range(k)]
    return co, np.array(T)
def box(c, size, r=.03, seg=3): # a box with round edges; every face gets the whole picture 0..1 upright, seen from outside
    s = np.array(size) / 2; co, T, U, k = [], [], [], 0
    for ax in range(3):
        for sg in (-1, 1):
            u, v = {0: (2, 1), 1: (0, 2), 2: (0, 1)}[ax]; g, h = (np.concatenate([np.linspace(-s[i], -s[i] + r, seg), np.linspace(s[i] - r, s[i], seg)]) for i in (u, v)); P = np.zeros((len(g), len(h), 3)); P[..., ax] = sg * s[ax]; P[..., u] = g[:, None]; P[..., v] = h[None]; t = grid(len(g), len(h)); q = P.reshape(-1, 3); nn = np.cross(q[t[0, 1]] - q[t[0, 0]], q[t[0, 2]] - q[t[0, 0]])
            if nn[ax] * sg < 0: t = t[:, ::-1]
            mir = {0: -sg, 1: 1, 2: sg}[ax]; a = np.zeros(P.shape[:2] + (2,)); a[..., 0] = (mir * g[:, None] / s[u] + 1) / 2; a[..., 1] = (1 - h[None] / s[v]) / 2; co.append(q); T.append(t + k); U.append(a.reshape(-1, 2)); k += len(q)
    co = np.vstack(co); i = np.clip(co, -(s - r), s - r); return i + unit(co - i) * r + np.array(c), np.vstack(T), np.vstack(U)
def surf(f, sel, X_, Y_, side=1): # depth of the outermost surface at places x, y, seen from the front (side 1) or the back (-1); nan beside it
    t = f.co[f.tri[pad(f, sel)]]; X_, Y_ = np.asarray(X_, float), np.asarray(Y_, float); p = np.stack([X_.reshape(-1), Y_.reshape(-1)], 1); A, B_, C_ = t[:, 0], t[:, 1], t[:, 2]; d = (B_[:, 1] - C_[:, 1]) * (A[:, 0] - C_[:, 0]) + (C_[:, 0] - B_[:, 0]) * (A[:, 1] - C_[:, 1]); d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    u = ((B_[:, 1] - C_[:, 1]) * (p[:, None, 0] - C_[:, 0]) + (C_[:, 0] - B_[:, 0]) * (p[:, None, 1] - C_[:, 1])) / d; v = ((C_[:, 1] - A[:, 1]) * (p[:, None, 0] - C_[:, 0]) + (A[:, 0] - C_[:, 0]) * (p[:, None, 1] - C_[:, 1])) / d; w = 1 - u - v; z = u * A[:, 2] + v * B_[:, 2] + w * C_[:, 2]; z = np.where((u > -1e-3) & (v > -1e-3) & (w > -1e-3), z * side, -np.inf).max(1); return np.where(np.isfinite(z), z * side, np.nan).reshape(X_.shape)
def curve(P, n): # n points evenly along a soft line through P
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(Q) - 2): t = np.linspace(0, 1, 24, endpoint=False)[:, None]; a, b, c, d = Q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    o = np.vstack(o + [P[-1:]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); return np.stack([np.interp(s, L, o[:, k]) for k in range(3)], 1), L[-1]
def ribbon(st, f, sel, guide, width, r, gap=.004, n=None, w=None, reach=.035, lay=1., across=2): # a band laid on the body along a line; lay 0: it hangs free where the line says
    p, L = curve(guide, n or max(4, int(np.ceil(L_(guide) / .035)))); nn = None
    for _ in range(3): h, nn, d = H.onto(p, f, sel); p = p - nn * ((h - gap) * lay * (d < .09))[:, None]
    if lay: q = p.copy(); q[1:-1] = p[1:-1] * .5 + (p[:-2] + p[2:]) * .25; h, nn, d = H.onto(q, f, sel); p = q - nn * (np.minimum(h - gap, 0) * lay)[:, None]; p[1:-1] = p[1:-1] * .5 + (p[:-2] + p[2:]) * .25; nn[1:-1] = unit(nn[1:-1] + nn[:-2] + nn[2:])
    t = unit(np.gradient(p, axis=0)); b = unit(np.cross(t, nn)); wd = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(np.atleast_1d(width))), np.atleast_1d(width)); k = np.linspace(-.5, .5, across); P_ = p[:, None] + b[:, None] * (wd[:, None] * k[None])[..., None]; P_ = P_ + (nn[:, None] * edge(P_, f, sel, gap)[..., None] if lay else 0); ww = w(f, P_.reshape(-1, 3)) if callable(w) else bone(f, P_.reshape(-1, 3), w) if isinstance(w, str) else like(P_.reshape(-1, 3), f, sel, reach); q = strap(st, f, P_, r, ww, False); m = (q.n.mean(1) * nn[np.minimum(q.tri[:, 0] // across, len(nn) - 1)]).sum(1).mean()
    if m < 0: q.tri = q.tri[:, ::-1]; q.uv = q.uv[:, ::-1]; q.n = surface(q.co, q.tri)[q.tri]
    return q
def edge(P_, f, sel, gap): h, _, d = H.onto(P_.reshape(-1, 3), f, sel); h = np.where(d < .06, np.clip(gap * .8 - h, 0, .03), 0).reshape(P_.shape[:2]); g = h.max(1); g[1:-1] = np.maximum(g[1:-1], (g[:-2] + g[2:]) * .5); return np.maximum(h, g[:, None] * .6) # how far a band has to come out so that its edges do not sink in
def L_(g): g = np.array(g, float); return np.linalg.norm(np.diff(g, axis=0), axis=1).sum()
def flat(st, col, w=12, h=12, k=.05, seed=2): # a place of one cloth colour
    r = st.room(w, h); g = np.random.default_rng(seed).normal(0, k, (h, w)); st.paint(r, np.zeros((h, w, 3)) + np.array(col) * (1 + g[..., None])); return r
def hull(f, sel, ys, nt=48, margin=.012, band=.03, soft=2.2, c=(0, 0), grow=None): # cloth stretched round everything chosen at each height: rings of nt points, from the front over the left side of the figure
    t = f.co[f.tri[sel]]; g = np.array([(i, j, 6 - i - j) for i in range(7) for j in range(7 - i)]) / 6.; co = np.einsum('gk,tkd->gtd', g, t).reshape(-1, 3); a = np.arange(nt) / nt * 2 * np.pi; D = np.stack([np.sin(a), np.cos(a)], 1); S = []
    for y in ys: q = co[np.abs(co[:, 1] - y) < band]; q = q if len(q) > 6 else co[np.argsort(np.abs(co[:, 1] - y))[:40]]; S.append(((q[:, [0, 2]] - c) @ D.T).max(0))
    S = np.array(S); g = np.exp(-.5 * (np.arange(-5, 6) / soft) ** 2); g /= g.sum(); S = sum(w * np.roll(S, k - 5, 1) for k, w in enumerate(g)); S = S + margin
    if grow is not None: S = S + np.asarray(grow)[:, None]
    dS = (np.roll(S, -1, 1) - np.roll(S, 1, 1)) / (4 * np.pi / nt); T = np.stack([np.cos(a), -np.sin(a)], 1); P = S[..., None] * D[None] + dS[..., None] * T[None] + np.array(c); R = np.zeros((len(ys), nt, 3)); R[..., 0] = P[..., 0]; R[..., 1] = np.asarray(ys)[:, None]; R[..., 2] = P[..., 1]; return R
def tube(st, f, R, r, reach=.09, sel=None, inside=True, even=14): # rings to cloth, painted from place r of the strip: round u, from top to bottom v
    ny, nt = R.shape[:2]; Q = np.concatenate([R, R[:, :1]], 1); co = Q.reshape(-1, 3); t = grid(ny, nt + 1); u, v = np.meshgrid(np.arange(nt + 1) / nt, np.linspace(0, 1, ny)); w = like(co, f, np.ones(len(f.tri), bool) if sel is None else sel, reach, 40); q = fig(f, co, t, st.uv(r, u, v).reshape(-1, 2), w); n = surface(co, t)
    a = np.arange(ny * (nt + 1)).reshape(ny, nt + 1); W = w.reshape(ny, nt + 1, -1)[:, :nt].astype(float)
    for _ in range(even): W = W * .4 + .15 * (np.roll(W, 1, 1) + np.roll(W, -1, 1)) + .15 * (W[np.maximum(np.arange(ny) - 1, 0)] + W[np.minimum(np.arange(ny) + 1, ny - 1)]) # the cloth evens out the bend of the knee
    q.w = np.concatenate([W, W[:, :1]], 1).reshape(len(co), -1).astype('f4')
    if (n * (co - co.mean(0)) * [1, 0, 1]).sum() < 0: q.tri = q.tri[:, ::-1]; q.uv = q.uv[:, ::-1]; q.n = surface(co, q.tri)[q.tri]
    return both(q) if inside else q
def strap(st, f, P, r, w=None, two=True, reach=.05, sel=None): # a net of points nu x nv (along, across) as cloth
    nu, nv = P.shape[:2]; co = P.reshape(-1, 3); t = grid(nu, nv); u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); w = like(co, f, np.ones(len(f.tri), bool) if sel is None else sel, reach) if w is None else w; q = fig(f, co, t, st.uv(r, u, v).reshape(-1, 2), w); return both(q) if two else q
def thing(st, f, co, tri, bones_, r, uv=None): # a hard thing on one bone, with the picture at place r
    w = bone(f, co, bones_) if isinstance(bones_, str) else bones_
    if uv is not None: return fig(f, co, tri, st.uv(r, uv[:, 0], uv[:, 1]), w)
    lo, hi = co.min(0), co.max(0); k = (co - lo) / np.maximum(hi - lo, 1e-6); return fig(f, co, tri, st.uv(r, .1 + .8 * k[:, 0], .9 - .8 * k[:, 1]), w)

def panel(st, f, R, r, a0, a1, sel, reach=.07, n=9, two=True, even=8, hang=None): # part of rings R between the angles a0(v)..a1(v) (degrees, 0 is the front, 90 her left), as a hanging piece
    ny, nt = R.shape[:2]; v = np.linspace(0, 1, ny); A0, A1 = (np.array([a(x) if callable(a) else a for x in v]) for a in (a0, a1)); u = np.linspace(0, 1, n); ang = (A0[:, None] * (1 - u) + A1[:, None] * u) / 360 * nt; i = np.floor(ang).astype(int); t = (ang - i)[..., None]; j = np.arange(ny)[:, None]; P_ = R[j, i % nt] * (1 - t) + R[j, (i + 1) % nt] * t; co = P_.reshape(-1, 3); w = like(co, f, sel, reach, 24).reshape(ny, n, -1).astype(float)
    for _ in range(even): w = w * .5 + .125 * (w[:, np.maximum(np.arange(n) - 1, 0)] + w[:, np.minimum(np.arange(n) + 1, n - 1)] + w[np.maximum(np.arange(ny) - 1, 0)] + w[np.minimum(np.arange(ny) + 1, ny - 1)])
    q = fig(f, co, grid(ny, n), st.uv(r, np.broadcast_to(u, (ny, n)), np.broadcast_to(v[:, None], (ny, n))).reshape(-1, 2), hang(co) if hang else w.reshape(len(co), -1).astype('f4'))
    if (q.n.mean(1) * (co[q.tri].mean(1) - R.mean((0, 1))) * [1, 0, 1]).sum() < 0: q.tri = q.tri[:, ::-1]; q.uv = q.uv[:, ::-1]; q.n = surface(co, q.tri)[q.tri]
    return both(q, .002) if two else q
def dome(st, f, r, c, low, margin=.006, nu=26, nv=8, sel=None, squash=None, tilt=0): # a shell round the head seen from its middle c, down to the elevation low(azimuth) in degrees; azimuth 0 is the front
    sel = np.isin(f.part, (1, 2)) if sel is None else sel; p = f.co[np.unique(f.tri[sel])]; p = p[p[:, 1] > c[1] - .06] - c; L = np.linalg.norm(p, axis=1); D = p / L[:, None]; az = np.arange(nu + 1) / nu * 360; P_ = np.zeros((nv, nu + 1, 3)); E = np.array([[low(a) + (90 - low(a)) * (1 - (1 - k / (nv - 1)) ** 1.0) for a in ((az + 180) % 360 - 180)] for k in range(nv)]); d = np.stack([np.sin(np.radians(az)) * np.cos(np.radians(E)), np.sin(np.radians(E)), np.cos(np.radians(az)) * np.cos(np.radians(E))], -1); g = (d.reshape(-1, 3) @ D.T); ok = g > .955; R = np.where(ok, L * (.6 + .4 * step(.955, .99, g)), 0).max(1).reshape(nv, nu + 1); R = np.maximum(R, .085)
    for _ in range(3): R[:, :-1] = R[:, :-1] * .5 + .25 * (np.roll(R[:, :-1], 1, 1) + np.roll(R[:, :-1], -1, 1)); R[:, -1] = R[:, 0]; R = R * .5 + .25 * (R[np.maximum(np.arange(nv) - 1, 0)] + R[np.minimum(np.arange(nv) + 1, nv - 1)])
    R[-1] = R[-1].mean(); co = d * (R + margin)[..., None]
    if squash: co = squash(co)
    co = co + c; u, v = np.meshgrid(np.arange(nu + 1) / nu, 1 - np.arange(nv) / (nv - 1)); q = fig(f, co.reshape(-1, 3), grid(nv, nu + 1), st.uv(r, u, v).reshape(-1, 2), bone(f, co.reshape(-1, 3), 'Head')); m = (surface(q.co, q.tri) * (q.co - c)).sum(1).mean()
    if m < 0: q.tri = q.tri[:, ::-1]; q.uv = q.uv[:, ::-1]; q.n = surface(q.co, q.tri)[q.tri]
    q.n = smoothn(q, 1)[q.tri]; q.rim = co[0]; return q
def brim(st, f, r, rim, half, length, droop=.35, n=15, curl=.012, back=0): # rim: the lowest ring of a dome; from the front to half degrees on both sides
    nu = len(rim) - 1; a = np.linspace(-half, half, n); i = (a % 360) / 360 * nu; j = np.floor(i).astype(int) % nu; t = (i - np.floor(i))[:, None]; p = rim[j] * (1 - t) + rim[(j + 1) % nu] * t; c = rim[:-1].mean(0); full = half >= 179; w = np.ones(n) if full else np.clip(np.cos(np.radians(a / half * 90)), 0, 1) ** .6; d = np.stack([np.sin(np.radians(a)) * (1 if full else .55), 0 * a, np.cos(np.radians(a))], 1); d = unit(d) if full else unit(d * [1, 1, 1]); L = []
    for k in np.linspace(0, 1, 4): L.append(p + d * (length * w * k)[:, None] + np.array([0, 1, 0]) * (-droop * length * k * (.6 + .4 * k) * w - curl * np.abs(a / half) ** 2 * k * (0 if full else 1))[:, None] - d * .003)
    P_ = np.array(L); u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, 4)); q = fig(f, P_.reshape(-1, 3), grid(4, n), st.uv(r, u, v).reshape(-1, 2), bone(f, P_.reshape(-1, 3), 'Head'))
    if q.n[..., 1].mean() < 0: q.tri = q.tri[:, ::-1]; q.uv = q.uv[:, ::-1]; q.n = surface(q.co, q.tri)[q.tri]
    return both(q, .003)
def wire(P_, rad, k=4, closed=False): # a thin round bar along points
    P_ = np.array(P_, float); n = len(P_); t = unit((np.roll(P_, -1, 0) - np.roll(P_, 1, 0)) if closed else np.gradient(P_, axis=0)); up = np.where(np.abs(t[:, [1]]) > .9, [[1., 0, 0]], [[0, 1., 0]]); a = unit(np.cross(t, up)); b = np.cross(t, a); an = np.arange(k) / k * 2 * np.pi; R = P_[:, None] + (a[:, None] * np.cos(an)[None, :, None] + b[:, None] * np.sin(an)[None, :, None]) * rad; co = R.reshape(-1, 3); i = np.arange(n * k).reshape(n, k); T = []
    for x in range(n if closed else n - 1):
        for y in range(k): p, q, r_, s_ = i[x, y], i[x, (y + 1) % k], i[(x + 1) % n, (y + 1) % k], i[(x + 1) % n, y]; T += [[p, q, r_], [p, r_, s_]]
    T = np.array(T); nn = surface(co, T); return co, (T if (nn * (co - np.repeat(P_, k, 0))).sum() > 0 else T[:, ::-1])
