"""Doors that open. Takes the finished body apart along its door seams: `shell` is the car without the
doors, with sill, jambs and rubber seal; `leaf_FL` / `leaf_FR` are the doors, with edges, inner panel,
glass and mirror, standing on their hinge line (turn them about the vertical: left negative, right positive).
`leaf_RL` / `leaf_RR` are the back doors of a car that has S['door_r'], hung on the post in the middle.
S['door']: hinge (x, z), x_in (inner end of the sill), kick (height up to which the front jamb is closed), thick, b (0: the first seam runs all round the door), z0 (front wall of the footwell), floor."""
from vlib import *
from shapely.ops import split as shsplit

def outline(C, rear=False):
    """front (or back) door as a polygon in the unrolled side, with exactly the points the seams have in the body"""
    S, k = C.S, C.S.get('_k', 1); a = (S.get('ctol', .0028) * k, S.get('cang', 30) * k); L = [C.line(l, *a) for l in S['art']['seams'][:3]]
    D = Polygon(np.vstack([L[0], L[1][::-1]])).buffer(0)
    if S['door'].get('b', 2):
        b = L[2]; b = np.vstack([b[0] + nrm(b[0] - b[1]) * .06, b, b[-1] + nrm(b[-1] - b[-2]) * .06]); D = max(shsplit(D, LineString(b)).geoms, key=lambda g: -g.centroid.x if rear else g.centroid.x)
    return shapely.geometry.polygon.orient(D)

class Ring:
    """the edge of the door: nearest point, smoothed direction towards the middle of the door"""
    def __init__(s, D, r=.013):
        s.D = D; s.line = LineString(D.exterior.coords); n = int(s.line.length / .001); s.n = n; p = np.array([q.coords[0] for q in s.line.interpolate(np.arange(n) / n, normalized=True)]); s.p = p
        t = nrm(np.roll(p, -1, 0) - p); nn = np.stack([-t[:, 1], t[:, 0]], 1); k = int(r * 1000); w = np.hanning(2 * k + 3)[1:-1]; w /= w.sum(); pad = np.vstack([nn[-k:], nn, nn[:k]])
        a = np.stack([np.convolve(pad[:, i], w, 'valid') for i in (0, 1)], 1); s.I = a / np.maximum((a * a).sum(1), .42)[:, None]
    def at(s, uv):
        if uv.ndim == 3: p, I = s.at(uv.reshape(-1, 2)); return p.reshape(uv.shape), I.reshape(uv.shape)
        i = np.round(shapely.line_locate_point(s.line, shapely.points(uv)) / s.line.length * s.n).astype(int) % s.n; return s.p[i], s.I[i]
    def dist(s, uv): return shapely.distance(s.line, shapely.points(uv))

def soup_of(L):
    """mesh part list -> triangle soup (n, 3, 8): position, normal, uv"""
    P, N, T, uv = L; return np.concatenate([P[T], N[T], uv[T]], 2)
def to_mesh(m, mat, X):
    if not len(X): return
    v = X.reshape(-1, 8); q, inv = np.unique(np.ascontiguousarray(v).view([('', v.dtype)] * 8), return_inverse=True); q = q.view(v.dtype).reshape(-1, 8); m.add(mat, q[:, :3], q[:, 3:6], inv.reshape(-1, 3), q[:, 6:])

def cut(X, U, poly, eps, strip=0):
    """split triangles along the edge of a polygon; U: (n, 3, 2) their places in the unrolled side"""
    c = np.array(poly.exterior.coords)[:-1]; n = len(c); w = nrm(np.roll(c, -1, 0) - c); sharp = [(w[i] @ w[i - 1]) < .75 for i in range(n)]
    for i in range(n):
        a, b = c[i], c[(i + 1) % n]; a2, b2 = a - w[i] * strip * sharp[i], b + w[i] * strip * sharp[(i + 1) % n]           # at corners a little further, across the shut line
        L = np.linalg.norm(b - a)
        if L < 1e-6: continue
        d = (b - a) / L; f = d[0] * (U[..., 1] - a[1]) - d[1] * (U[..., 0] - a[0]); f = np.where(np.abs(f) < eps, 0, f)
        i = np.where((f.min(1) < 0) & (f.max(1) > 0) & ~((np.abs(f).max(1) < strip)))[0]
        if not len(i): continue
        hull = shapely.convex_hull(shapely.multipoints(U[i])); i = i[shapely.intersects(hull, LineString([a2, b2]))]
        if not len(i): continue
        keep = np.ones(len(X), bool); keep[i] = False; nx, nu = [], []
        for k in i:
            x = np.concatenate([X[k], U[k]], 1); g = f[k]; side = {1: [], -1: []}
            for j in range(3):
                p, q, gp, gq = x[j], x[(j + 1) % 3], g[j], g[(j + 1) % 3]
                if gp >= 0: side[1].append(p)
                if gp <= 0: side[-1].append(p)
                if gp * gq < 0:
                    if tuple(p[:3]) > tuple(q[:3]): p, q, gp, gq = q, p, gq, gp
                    m = p + (q - p) * (gp / (gp - gq)); m[3:6] = nrm(m[3:6]); side[1].append(m); side[-1].append(m)
            for l in side.values():
                for j in range(1, len(l) - 1): t = np.array([l[0], l[j], l[j + 1]]); nx.append(t[:, :8]); nu.append(t[:, 8:])
        X = np.concatenate([X[keep], np.array(nx)]); U = np.concatenate([U[keep], np.array(nu)])
    return X, U

def edges(tris, uv, ring, tol):
    """open edges of a set of triangles: points (n, 2, 3) and places (n, 2, 2) of those nearer than tol to the ring, or, with tol < 0, of the others"""
    P = tris[:, :, :3].reshape(-1, 3); key = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3); U = uv.reshape(-1, 2); at = {}; E = {}
    for t, k in enumerate(key):
        for j in range(3):
            a, b = int(k[j]), int(k[(j + 1) % 3]); at.setdefault(a, t * 3 + j)
            if a != b: E[(a, b)] = E.get((a, b), 0) + 1
    und = {}
    for (a, b), n in E.items(): und[(min(a, b), max(a, b))] = und.get((min(a, b), max(a, b)), 0) + n
    O = [(a, b) for (a, b) in E if und[(min(a, b), max(a, b))] == 1]
    ids = sorted({v for e in O for v in e}); d = dict(zip(ids, ring.dist(U[[at[v] for v in ids]]))) if ids else {}
    O = [(a, b) for a, b in O if (d[a] < tol and d[b] < tol if tol > 0 else d[a] > -tol or d[b] > -tol)]
    if not O: return np.zeros((0, 2, 3)), np.zeros((0, 2, 2))
    vs = sorted({v for e in O for v in e}); V3 = np.array([P[at[v]] for v in vs]); sub = {}                      # an edge that is whole on one side and divided on the other is no edge
    for a, b in O:
        A, B = P[at[a]], P[at[b]]; L = B - A; l2 = L @ L; t = (V3 - A) @ L / l2; e = np.linalg.norm(V3 - A - t[:, None] * L, axis=1); i = np.where((t > 1e-4) & (t < 1 - 1e-4) & (e < 6e-5))[0]
        c = [a] + [vs[k] for k in i[np.argsort(t[i])]] + [b]
        for p, q in zip(c, c[1:]):
            if p != q: sub.setdefault((min(p, q), max(p, q)), []).append((p, q))
    O = [l[0] for l in sub.values() if len(l) % 2]
    return np.array([[P[at[v]] for v in e] for e in O]), np.array([[U[at[v]] for v in e] for e in O])

class Doors:
    def __init__(s, C, S, rear=False):
        s.C, s.S, s.W, s.F, s.rear, s.two = C, S, C.W, C.F, rear, 'door_r' in S; O = s.O = dict(dict(thick=(.054, .026), x_in=.73, kick=S['belt0'] - .02, inset=.030), **S['door']); s.belt = S['belt0']; s.edge(outline(C, rear))
        if rear: O.update(kick=0, mirror=0, **S['door_r'])
        elif s.two: O.setdefault('rear', S['door_r']['hinge'][1] - .03)
    def edge(s, D):
        O = s.O; s.D = D; s.R = Ring(D); lo = D.bounds; u0, q0 = lo[0], lo[1]; g = s.D.buffer(-O['inset'], join_style='mitre', mitre_limit=2); s.Di = max(getattr(g.intersection(sbox(-9, q0 + O['inset'] + .006, 9, 9)), 'geoms', [g.intersection(sbox(-9, q0 + O['inset'] + .006, 9, 9))]), key=lambda k: k.area); s.Di = shapely.geometry.polygon.orient(s.Di.simplify(.0012)); s.Ri = Ring(s.Di)
    def grooves(s, skin):
        """the parts of the skin that are shut lines"""
        C, A = s.C, s.S['art']; L = unary_union([LineString(C.line(l)) for l in A['seams'] + A.get('seams_R', []) + A.get('seams_L', [])] + [LineString(s.W.inv(C.D3))]); shapely.prepare(L)
        return [a for a in skin.parts.get('trim', []) if np.percentile(shapely.distance(L, shapely.points(s.W.inv(a[0]))), 90) < .007]
    def refine(s, skin):
        """move the outline onto the middle of the seams as they really are in the mesh (they were simplified there)"""
        D = outline(s.C, s.rear); R = Ring(D); near = D.exterior.buffer(.014); G = []; shapely.prepare(near)
        for a in s.grooves(skin):
            U = s.W.inv(a[0][a[2]].reshape(-1, 3)).reshape(-1, 3, 2); d = R.dist(U.reshape(-1, 2)).reshape(-1, 3).max(1)
            for u in U[d < .013]:
                g = Polygon(u)
                if g.area > 1e-10: G.append(g.buffer(1e-5))
        Q = unary_union(G); n = nrm(R.I); p = R.p; off = np.full(len(p), np.nan)
        for i in range(0, len(p), 2):
            for l in lines_of(LineString([p[i] - n[i] * .012, p[i] + n[i] * .012]).intersection(Q)):
                t = (l - p[i]) @ n[i]; w = np.ptp(t)
                if .002 < w < .0085 and (np.isnan(off[i]) or abs(t.mean()) < abs(off[i])): off[i] = t.mean()
        ok = np.where(~np.isnan(off))[0]; k = len(p); o = np.interp(np.arange(k), np.r_[ok - k, ok, ok + k], np.r_[off[ok], off[ok], off[ok]]); far = np.min(np.abs(np.arange(k)[:, None] - np.r_[ok - k, ok, ok + k][None, :]), 1); o = o * np.clip(1 - (far - 12) / 20, 0, 1)
        w = np.hanning(13)[1:-1]; o = np.convolve(np.r_[o[-5:], o, o[:5]], w / w.sum(), 'valid'); s.edge(shapely.geometry.polygon.orient(Polygon(p + n * o[:, None]).buffer(0).simplify(.00035)))
    # depth of the door edge, and of the cabin lining, under a point of the skin
    def td(s, y): a, b = s.O['thick']; return b + (a - b) * (1 - sstep(s.belt - .10, s.belt + .02, np.asarray(y, float)))
    def ld(s, y): return np.interp(y, [.3, s.belt - .10, s.belt, 2], [.10, .085, .035, .035])
    def pt(s, uv, depth):
        if uv.ndim == 3: return s.pt(uv.reshape(-1, 2), depth).reshape(*uv.shape[:2], 3)
        P = s.W.lift(uv); N = s.F.normal(P); d = depth(P[:, 1]) if callable(depth) else depth; return P - N * np.asarray(d).reshape(-1, 1) if np.ndim(d) else P - N * d
    def on(s, z, y, off=0):
        """point of the inner door panel at (z, y), off metres towards the driver; and the way there"""
        uv = s.W.side(z, y)[None]; P = s.W.lift(uv); N = s.F.normal(P); return (P - N * (s.ld(P[0, 1]) + off))[0], -N[0]
    def band(s, m, mat, A, B, want, crease=32):
        """a quad between every pair of edges (n, 2, 3), each turned so that it faces want (n, 2, 3)"""
        n = len(A); P = np.concatenate([A, B], 1).reshape(-1, 3); w = np.broadcast_to(want, A.shape).mean(1); nn = np.cross(A[:, 1] - A[:, 0], (B[:, 0] + B[:, 1] - A[:, 0] - A[:, 1]) / 2); fl = (nn * w).sum(1) < 0
        m.soup(mat, P, [((4*i, 4*i+2, 4*i+3, 4*i+1) if fl[i] else (4*i, 4*i+1, 4*i+3, 4*i+2)) for i in range(n)], crease)
    def row(s, A): return np.stack([A[:-1], A[1:]], 1)
    def dir3(s, uv, I, e=.004):
        if uv.ndim == 3: return s.dir3(uv.reshape(-1, 2), I.reshape(-1, 2), e).reshape(*uv.shape[:2], 3)
        a, b = s.W.lift(uv), s.W.lift(uv + I * e); return nrm(b - a)

    def split(s, src, shell):
        """one side, always worked on as if it were the left one -> (what is left of the body, door); jambs, sill and such go into shell"""
        s.refine(src['skin']); C, S, O, A = s.C, s.S, s.O, s.S['art']; door, skin, lining = Mesh(), Mesh(), Mesh(); keep = {'d': ([], []), 's': ([], [])}
        gr = s.grooves(src['skin']); glass = []
        for mat, L in src['skin'].parts.items():
            for part in L:
                X = soup_of(part); U = s.W.inv(X[:, :, :3].reshape(-1, 3)).reshape(-1, 3, 2); x0, y0, x1, y1 = s.D.bounds
                far = (U[:, :, 0].max(1) < x0 - .02) | (U[:, :, 0].min(1) > x1 + .02) | (U[:, :, 1].min(1) > y1 + .02) | (U[:, :, 1].max(1) < y0 - .02); to_mesh(skin, mat, X[far]); X, U = X[~far], U[~far]
                if not len(X): continue
                X, U = cut(X, U, s.D, .0005, .0085 if any(part is g for g in gr) else .0042); c = U.mean(1); ins = shapely.contains_xy(s.D, c)
                if any(part is g for g in gr): ins |= s.R.dist(U.reshape(-1, 2)).reshape(-1, 3).max(1) < .0085
                to_mesh(door, mat, X[ins]); to_mesh(skin, mat, X[~ins])
                if mat == 'glass': glass += list(U[ins])
                for k, q in (('d', ins), ('s', ~ins)): keep[k][0].append(X[q]); keep[k][1].append(U[q])
        E = {k: edges(np.concatenate(v[0]), np.concatenate(v[1]), s.R, .0090) for k, v in keep.items()}
        # ---- cabin lining: the part behind the door becomes its inner panel
        lk = {'d': ([], []), 's': ([], [])}
        for mat, L in src['lining'].parts.items():
            for part in L:
                X = soup_of(part); P = X[:, :, :3].reshape(-1, 3); uv = s.W.inv(P)
                for _ in range(4): N = s.F.normal(s.W.lift(uv)); uv = s.W.inv(P + N * s.ld(P[:, 1])[:, None])
                U = uv.reshape(-1, 3, 2); zz = X[:, :, 2]; near = (zz.max(1) > s.Di.bounds[0] - .02) & (X[:, :, 1].min(1) < s.F.S['roof'][0][1] + 9); to_mesh(lining, mat, X[~near]); X, U = X[near], U[near]
                if not len(X): continue
                X, U = cut(X, U, s.Di, .0004); ins = shapely.contains_xy(s.Di, U.mean(1)); to_mesh(door, mat, X[ins]); to_mesh(lining, mat, X[~ins])
                for k, q in (('d', ins), ('s', ~ins)): lk[k][0].append(X[q]); lk[k][1].append(U[q])
        Li = {k: edges(np.concatenate(v[0]), np.concatenate(v[1]), s.Ri, .013) for k, v in lk.items()}
        i0 = O['inset']; s.gaps(E, Li)
        front = lambda I: np.clip((-nrm(I)[..., 0] - .55) / .3, 0, 1)[..., None]; nor = lambda b: s.F.normal(s.W.lift(b.reshape(-1, 2))).reshape(*b.shape[:2], 3)
        P0, U = E['s']; b, I = s.R.at(U); D3, N = s.dir3(b, I), nor(b); set_ = -.0015 - .021 * front(I)                       # the opening in the body
        r1, r2, r3 = s.pt(b + I * set_, .009), s.pt(b + I * set_, s.td), s.pt(b + I * (i0 + .004), s.td)
        e = ~(I[..., 0] > .55 * np.linalg.norm(I, axis=-1)).all(1) if s.two and not s.rear else np.ones(len(b), bool)                # where the two doors meet there is only the post behind them
        s.band(shell, 'paint', P0[e], r1[e], D3[e]); s.band(shell, 'paint', r1[e], r2[e], D3[e]); s.band(shell, 'paint', r2, r3, N)
        if s.rear:                                                                                                  # and its other half
            k = np.r_[0:len(s.R.p):12]; a, c = k, np.roll(k, -1); u = np.stack([s.R.p[a], s.R.p[c]], 1); J = np.stack([s.R.I[a], s.R.I[c]], 1); m = (J[..., 0] < -.55 * np.linalg.norm(J, axis=-1)).all(1); u, J = u[m], J[m]; s.band(shell, 'paint', s.pt(u - J * .002, s.td), s.pt(u + J * (i0 + .004), s.td), nor(u))
        if O.get('post'):                                                                                          # free-standing post between a fixed window and the door: its front and inner side
            m = (front(I)[..., 0] > .5).all(1) & (P0[:, :, 1] > O['post']).all(1) & (P0[:, :, 1] < O['post'] + .55).all(1); q, J, M, B = b[m], I[m], N[m], set_[m] - .005; w = lambda y: s.td(y) + .003
            f0, f1, f2 = s.pt(q + J * B, .004), s.pt(q + J * B, w), s.pt(q + J * (i0 + .006), w); s.band(shell, 'interior', f0, f1, -D3[m]); s.band(shell, 'interior', f1, f2, -M)
        P0, U = E['d']; b, I = s.R.at(U); D3, N = s.dir3(b, I), nor(b); td = lambda y: s.td(y) - .007                          # the edge of the door
        r1, r2, r3 = s.pt(b + I * .003, .005), s.pt(b + I * .005, td), s.pt(b + I * (i0 + .006), td)
        s.band(door, 'paint', P0, r1, -D3); s.band(door, 'paint', r1, r2, -D3); s.band(door, 'paint', r2, r3, -N)
        low = lambda b, I: ((nrm(I)[..., 0] < -.55) & (s.W.lift(b.reshape(-1, 2))[:, 1].reshape(b.shape[:-1]) < O['kick'])) | ((nrm(I)[..., 1] > .5) & (b[..., 1] < s.Di.bounds[1] + .12))
        for k, m in (('s', shell), ('d', door)):
            P0, U = Li[k]; b, I = s.Ri.at(U); D3 = s.dir3(b, I); r = s.pt(b, lambda y: s.td(y) - (.002 if k == 's' else .009)); q = ~low(b, I).all(1) if k == 's' else np.ones(len(b), bool)
            s.band(m, 'interior', P0[q], r[q], D3[q] * (1 if k == 's' else -1))
        P0, U = edges(np.concatenate(lk['d'][0]), np.concatenate(lk['d'][1]), s.Ri, -.016)                                  # window reveal of the door: out to the glass
        gl = unary_union([Polygon(u).buffer(1e-5) for u in glass]); c = np.array([p.centroid.coords[0] for p in getattr(gl, 'geoms', [gl])])
        if len(P0): N = nor(U); w = c[np.argmin(np.linalg.norm(U.mean(1)[:, None] - c[None], axis=2), 1)][:, None] - U; s.band(door, 'interior', P0, P0 + N * .0098, s.dir3(U, nrm(w)))
        # ---- sill and front jamb down to the floor
        c = np.array(s.Di.exterior.coords)[:-1]; c = np.vstack([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / .12) + 1))[:-1] for a, b in zip(c, np.roll(c, -1, 0))]); _, I = s.Ri.at(c); q = low(c, I); k = int(np.argmin(q)); c, I, q = np.roll(c, -k, 0), np.roll(I, -k, 0), np.roll(q, -k)
        i = np.where(q)[0]; a, e = max(i[0] - 1, 0), min(i[-1] + 1, len(c) - 1); c, I = c[a:e+1], I[a:e+1]; r = s.pt(c, lambda y: s.td(y) - .002); xi = O['x_in']; f = r.copy(); f[:, 0] = np.minimum(xi, r[:, 0]); D3 = s.dir3(c, I); s.band(shell, 'interior', s.row(r), s.row(f), s.row(D3))
        fl = O.get('floor', S.get('int', {}).get('floor', .3)); y0 = r[:, 1].min(); z0 = O.get('z0') or S['int']['z'][0]
        if fl > y0 + .0005: h = f[np.abs(f[:, 1] - y0) < .03]; g = h.copy(); g[:, 1] = fl; s.band(shell, 'interior', s.row(h), s.row(g), V(1, 0, 0))
        if O['kick'] > fl + .2: h = f[(I[:, 0] < -.4)]; g = h.copy(); g[:, 2] = z0; s.band(shell, 'interior', s.row(h), s.row(g), V(-1, 0, 0))
        zz = np.array([p[2] for p in f if abs(p[1] - y0) < .03]); xo = float(np.min(r[np.abs(r[:, 1] - y0) < .03, 0])); box(shell, 'chrome', ((xi + xo) / 2 + .004, y0 + .002, zz.mean()), (max(.02, (xo - xi) * .55), .005, np.ptp(zz) * .62), .002)      # tread plate
        # ---- the wheel arch where it reaches into the footwell, and the edge of the floor behind the door
        rt, wz, wy = S['arch'] + .030, S['zF'], S['wr']; za = wz - math.sqrt(max(rt ** 2 - (max(fl, wy) - wy) ** 2, 1e-6)); yt = wy + (math.sqrt(rt ** 2 - (wz - z0) ** 2) if z0 < wz else rt) if za < z0 else 0; xa = S['track'] - S['tw'] / 2 - .070
        if yt > fl + .01 and not s.rear: box(shell, 'interior', ((xa + xi + .06) / 2, (fl + yt) / 2, (za + z0) / 2), (xi + .06 - xa, yt - fl, z0 - za), faces=('-z', '-x', '+y'))
        zr = O.get('rear', max(S['int']['z'][1], S['zR'] + S['arch'] + .04) if 'int' in S else None)
        if zr is not None: zd = s.pt(np.array([[s.Di.bounds[0], .32]]), .05)[0, 2]; box(shell, 'interior', (xi + .045, fl - .004, (zd + zr) / 2), (.13, .004, zd - zr), faces=('+y',))
        # ---- rubber seal on the flange
        t = s.Ring_simple(s.D.buffer(-.021, join_style='round', quad_segs=2), .0035); tube(shell, 'trim', s.pt(t, lambda y: s.td(y) - .0035), .0062, 4, closed=True, crease=100)
        # ---- mirror and outside handle belong to the door
        q = Mesh(); O.get('mirror', 1) and C.mirror(q, *A['mirror']); C.handle(q, *A['handles'][s.rear]); rest = src['rest']; n = 0
        for mat, L in q.parts.items():
            for a in L:
                for b in list(rest.parts.get(mat, [])):
                    if b[0].shape == a[0].shape and np.allclose(a[0], b[0]): rest.parts[mat] = [z for z in rest.parts[mat] if z is not b]; n += 1
            if not rest.parts.get(mat, 1): del rest.parts[mat]
        assert n == sum(len(L) for L in q.parts.values()), 'mirror or handle not found'
        door.merge(q); s.trim(shell, door); return dict(skin=skin, lining=lining, rest=rest), door
    def Ring_simple(s, g, tol):
        r = simplify(s.W, np.array(Ring(g).p)[::4], tol, 22, closed=True, maxlen=.4); return r
    def gaps(s, E, Li):
        for k, v in (('body', E['s']), ('door', E['d']), ('body lining', Li['s']), ('door lining', Li['d'])): print('   %-12s' % k, 'edge', len(v[0]), 'pieces', round(np.linalg.norm(v[0][:, 1] - v[0][:, 0], axis=1).sum(), 2), 'm of', round(s.D.exterior.length if 'lining' not in k else s.Di.exterior.length, 2))

    # ---------------------------------------------------------------- fittings
    def span(s, y):
        """front and rear end of the inner panel at height y"""
        q = s.W.side(.5 * (s.D.bounds[0] + s.D.bounds[2]), y)[1]; g = s.Di.intersection(LineString([(-9, q), (9, q)])); return g.bounds[2], g.bounds[0]
    def pad(s, m, mat, z0, z1, y, h, out, sink=.012, n=6, taper=.35, dy=0, crease=48):
        """soft bar on the inner panel from z0 to z1 at height y: h high, out metres proud"""
        S2 = []
        for i, u in enumerate(np.linspace(0, 1, n)):
            k = min(1, taper + (1 - taper) * sstep(0, .16, u)) * min(1, taper + (1 - taper) * sstep(0, .16, 1 - u)); P, I = s.on(z0 + (z1 - z0) * u, y + dy * u); hh = h / 2 * (.72 + .28 * k)
            S2.append([P + I * a + V(0, b, 0) for a, b in ((-sink, -hh * .8), (out * k * .55, -hh * .96), (out * k * .94, -hh * .45), (out * k, hh * .30), (out * k * .86, hh * .92), (out * k * .30, hh), (-sink, hh))])
        loft(m, mat, S2, crease)
    def trim(s, shell, m):
        O, b = s.O, s.belt; ya = O.get('arm', b - .27); f, r = s.span(ya); s.pull = None
        fb, rb = s.span(b - .055); s.pad(m, 'trim', fb - .035, rb + .02, b - .058, .062, .030, taper=.8, sink=.03)                                # upper roll
        f1, r1 = s.span(b - .16); s.pad(m, 'trim', f1 - .06, r1 + .05, b - .150, .105, .022, taper=.8, n=5, sink=.03)                              # insert
        s.pad(m, 'interior', f - .17, r + .06, ya, .070, .062, n=8, sink=.03); z0, z1 = f - .30, f - .47                                           # arm rest
        P0, I = s.on(z0, ya + .030, .046); P1, _ = s.on(z1, ya + .030, .046); up = V(0, .040, 0)
        tube(m, 'trim', [P0 - up * .2, P0 + up * .75, P0 * .8 + P1 * .2 + up * 1.15, P0 * .2 + P1 * .8 + up * 1.15, P1 + up * .75, P1 - up * .2], (.010, .010, .0095, .0095, .010, .010), 6, crease=70); s.pull = (P0 + P1) / 2 + up * 1.1
        P, I = s.on(f - .235, ya + .036, .036); R = np.stack([nrm(np.cross((0, 1, 0), I)), V(0, 1, 0), I], 1); box(m, 'trim', P, (.095, .016, .048), .005, R=R)                       # window switches
        for k in (-1, 1): box(m, 'chrome', P + R @ V(k * .022, .010, .002), (.026, .006, .020), .002, R=R)
        zl = min(f - .20, f1 - .12); P, I = s.on(zl, b - .150, .024); R = np.stack([nrm(np.cross((0, 1, 0), I)), nrm(np.cross(I, nrm(np.cross((0, 1, 0), I)))), I], 1); box(m, 'trim', P, (.125, .052, .012), .010, R=R); box(m, 'chrome', P + R @ V(.006, .002, .014), (.088, .018, .010), .004, R=R)     # release lever
        yp = O.get('pocket', s.Di.bounds[1] + .095); fp, rp = s.span(yp); zf, zr = fp - .20, rp + .24; s.pad(m, 'trim', zf, zr, yp, .135, .054, n=5, taper=.75, sink=.03)                  # map pocket
        ys = yp + .055; fs, _ = s.span(ys); P, I = s.on(fs - .105, ys, 0); U = nrm(np.cross((0, 1, 0), I)); R = np.stack([I, U, nrm(np.cross(I, U))], 1); lathe(m, 'trim', [(.010, 0), (.010, .058), (.016, .066), (.013, .078), (-.010, .080)], 16, 35, R=R, at=P)                                        # loudspeaker
        lathe(m, 'chrome', [(.0165, .0655), (.0172, .0685), (.0150, .0715)], 16, 60, R=R, at=P)
        # latch, striker, hinges
        zh, yh = s.S['art']['handles'][s.rear]; uv = s.W.side(zh, yh - .01); q, I = s.R.at(np.array([[s.D.bounds[0] - .5, uv[1]]])); i = np.argmin(np.abs(s.R.p[:, 1] - uv[1]) + (s.R.I[:, 0] < .3) * 9); q, I = s.R.p[i:i+1], s.R.I[i:i+1]; N = s.F.normal(s.W.lift(q))[0]; D3 = s.dir3(q, I)[0]; R = np.stack([N, nrm(np.cross(D3, N)), D3], 1)
        d = float(s.td(yh)) * .52; P = s.pt(q + I * .006, d)[0]; box(m, 'chrome', P - D3 * .0005, (.030, .085, .004), R=R); box(m, 'trim', P - D3 * .0015, (.012, .040, .004), R=R)
        P = s.pt(q - I * .001, d)[0]; box(shell, 'trim', P + D3 * .001, (.032, .062, .004), R=R); tube(shell, 'chrome', [P + R @ V(-.008, -.020, 0), P + R @ V(-.008, -.018, .016), P + R @ V(-.008, .018, .016), P + R @ V(-.008, .020, 0)], .0032, 5, crease=60)
        hx, hz = O['hinge']; ylo, yhi = O.get('hinges', (s.Di.bounds[1] + .13, b - .14))
        for y in (ylo, yhi):
            e = [p for p in s.R.p[(s.R.I[:, 0] < -.5)] if abs(p[1] - y) < .03]; ze = max(p[0] for p in e) if e else hz + .04; xs = float(s.F.cast([[0, y, ze]], [[1, 0, 0]])[0][0])
            box(shell, 'trim', (hx - .012, y, ze + .010), (.034, .066, .030), .004); box(shell, 'trim', (hx, y, (hz + ze) / 2 + .004), (.013, .048, ze - hz + .012)); lathe(shell, 'chrome', [(-.030, 0), (-.030, .0075), (.030, .0075), (.030, 0)], 8, 40, axis='y', at=(hx, y, hz))
            box(m, 'trim', (hx + .002, y, hz - .012), (.026, .040, .030), .004)

def cowl(C, m, S):
    """dark strip between the dashboard and the lower edge of the windscreen: with a door open one can see there"""
    (y0, z0), (y1, z1) = S['ws']; u = S.get('ws_lo', .03) + .050; c = S['ws_curve']; cc = c[0] + (c[1] - c[0]) * u; x = np.linspace(-.70, .70, 11); z = z0 + (z1 - z0) * u - cc * np.abs(x) ** 2.2
    P = C.T.lift(np.stack([np.abs(x), z], 1)); P[:, 0] = x; P[:, 1] -= .003; y, zd = S['door'].get('dash') or (S['int']['dash'][1] - .02, S['int']['dash'][0] + .40); Q = np.stack([x * 1.03, np.full(11, y), np.full(11, zd)], 1)
    b = np.stack([P[:-1], P[1:]], 1), np.stack([Q[:-1], Q[1:]], 1); Doors.band(None, m, 'interior', *b, V(0, .7, -.7)); e = P.copy(); e[:, 1] -= .10; Doors.band(None, m, 'interior', b[0], np.stack([e[:-1], e[1:]], 1), V(0, 0, -1))
def add(sc, C, S, sides, rest):
    L = [('F', Doors(C, S))] + ([('R', Doors(C, S, True))] if 'door_r' in S else []); cowl(C, rest, S); shell = Mesh(); M = {}
    for sd in (1, -1):
        src, one = sides[sd], Mesh()
        for k, D in L: src, M[k, sd] = D.split(src, one)
        for q in ('skin', 'lining', 'rest'): one.merge(src[q])
        shell.merge(one, flipx=sd < 0)
    shell.merge(rest); sc.mesh('shell', shell)
    for k, D in L:
        hx, hz = D.O['hinge']; h = V(hx, 0, hz); z, y = S['art']['handles'][D.rear]; P, N = C.surf('s', z, y + .004, .024)
        for sd, n in ((1, k + 'L'), (-1, k + 'R')):
            q = Mesh().merge(M[k, sd], at=-h); sc.mesh('leaf_' + n, q if sd > 0 else Mesh().merge(q, flipx=True), at=h * V(sd, 1, 1)); sc.empty('handle_' + n, P * V(sd, 1, 1)); sc.empty('pull_' + n, D.pull * V(sd, 1, 1))
    print('shell', shell.tris(), 'doors', {k + str(sd): m.tris() for (k, sd), m in M.items()}, {m: M['F', 1].tris(m) for m in M['F', 1].parts}); return shell, M

def share(path):
    """triangles of `shell` that are also in `body` use the body's vertices: a third smaller file"""
    import json, struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = bytearray(b[28 + n:]); DT = {5126: ('<f4', 4), 5123: ('<u2', 2), 5125: ('<u4', 4)}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}
    def acc(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; return np.frombuffer(bytes(B), DT[a['componentType']][0], a['count'] * K[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, K[a['type']])
    def put(arr, typ, ct, target, mm=False):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=arr.nbytes, target=target)); B.extend(arr.tobytes()); a = dict(bufferView=len(J['bufferViews']) - 1, componentType=ct, count=len(arr), type=typ)
        if mm: a['min'], a['max'] = arr.min(0).tolist(), arr.max(0).tolist()
        J['accessors'].append(a); return len(J['accessors']) - 1
    mesh = {nd['name']: J['meshes'][nd['mesh']] for nd in J['nodes'] if 'mesh' in nd}; bp = {p['material']: p for p in mesh['body']['primitives']}; out = []; was = len(b)
    for p in mesh['shell']['primitives']:
        q = bp.get(p['material']); keys = [k for k in ('POSITION', 'NORMAL', 'TEXCOORD_0') if k in p['attributes']]
        if q is None or any(k not in q['attributes'] for k in keys): out.append(p); continue
        R = lambda pr: np.round(np.hstack([acc(pr['attributes'][k]) for k in keys]).astype(np.float64) * 20000).astype(np.int64)
        A, Q = R(q), R(p); d = {tuple(r): i for i, r in enumerate(A)}; m = np.array([d.get(tuple(r), -1) for r in Q]); T = acc(p['indices']).reshape(-1, 3).astype(np.int64); ok = (m[T] >= 0).all(1)
        if ok.sum(): t = m[T[ok]].ravel(); out.append(dict(attributes=dict(q['attributes']), material=p['material'], indices=put(t.astype('<u2' if len(A) < 65535 else '<u4'), 'SCALAR', 5123 if len(A) < 65535 else 5125, 34963)))
        if (~ok).sum():
            vs, inv = np.unique(T[~ok], return_inverse=True); at = {k: put(acc(p['attributes'][k])[vs].astype('<f4'), {'POSITION': 'VEC3', 'NORMAL': 'VEC3', 'TEXCOORD_0': 'VEC2'}[k], 5126, 34962, k == 'POSITION') for k in keys}
            out.append(dict(attributes=at, material=p['material'], indices=put(inv.astype('<u2'), 'SCALAR', 5123, 34963)))
    mesh['shell']['primitives'] = out; J['buffers'] = [{'byteLength': len(B)}]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    while len(B) % 4: B.append(0)
    J['buffers'][0]['byteLength'] = len(B); j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B)); strip_uv(path, {'plate', 'sign', 'floor', 'seat'}); print('  shared vertices:', was // 1024, '->', os.path.getsize(path) // 1024, 'kB')
