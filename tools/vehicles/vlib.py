"""Shared modelling library for the vehicles.

Idea: a body is a smooth implicit field f(x,y,z) (negative inside) assembled from profile splines.
Panels, glass, lamps, grilles and shut-lines are 2D artwork that is projected on that field and
triangulated with a constrained Delaunay triangulation, so every vertex gets the exact surface
normal and every panel edge is a real edge.

Game space: metres, Y up, +Z front, +X = the vehicle's left. Needs shapely + scipy
(uv pip install --target ~/.cache/city-src/vehicles/py shapely scipy).
"""
import sys, os, math
sys.path.append(os.path.expanduser('~/.cache/city-src/vehicles/py'))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import shapely
from shapely.affinity import translate
from shapely.geometry import Polygon, LineString, MultiLineString, Point, box as sbox
from shapely.ops import unary_union
from scipy.interpolate import CubicSpline, PchipInterpolator

V = lambda *a: np.array(a, float)
DEBUG = bool(os.environ.get('VDEBUG'))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'vehicles')

# ------------------------------------------------------------------ small maths

def nrm(v, axis=-1):
    return v / np.maximum(np.linalg.norm(v, axis=axis, keepdims=True), 1e-12)

def spl(pts, kind='c'):
    """profile spline, tabulated for speed (0.5 mm steps, linear extrapolation outside)"""
    g = _spl(pts, kind); a, b = min(p[0] for p in pts), max(p[0] for p in pts)
    if len(pts) == 1: return g
    lo, hi = a - .25 * (kind != 'p'), b + .25 * (kind != 'p'); n = int((hi - lo) / .0005) + 2; t = np.linspace(lo, hi, n); T = np.append(g(t), 0); T[-1] = 2 * T[-2] - T[-3]; k = (n - 1) / (hi - lo)
    ext = 0 if kind == 'p' else 1
    def h(x):
        u = (np.asarray(x, float) - lo) * k; i = np.clip(u, 0, n - 1).astype(np.int64)
        fr = u - i
        if not ext: fr = np.clip(fr, 0, 1) * ((u >= 0) & (u <= n - 1))
        return T[i] + (T[i + 1] - T[i]) * fr
    return h

def _spl(pts, kind='c'):
    p = np.array(sorted(pts), float)
    x, y = p[:, 0], p[:, 1]
    if len(x) == 1: return lambda t: np.full(np.shape(t), y[0])
    if kind == 'p' or len(x) < 3:
        g = PchipInterpolator(x, y) if len(x) > 2 else (lambda t: np.interp(t, x, y))
    else:
        g = CubicSpline(x, y, bc_type='natural')
    a, b = x[0], x[-1]
    if kind == 'p' or len(x) < 3:
        return lambda t: g(np.clip(t, a, b))
    sa, sb = float(g(a, 1)), float(g(b, 1))          # linear extrapolation
    def h(t):
        t = np.asarray(t, float); c = np.clip(t, a, b)
        return g(c) + np.where(t < a, (t - a) * sa, 0) + np.where(t > b, (t - b) * sb, 0)
    return h

def rmax(a, b, r, p=2.35):
    """rounded intersection, superelliptic fillet of size r"""
    r = np.maximum(r, 1e-5)
    u = np.maximum(a + r, 0); v = np.maximum(b + r, 0)
    return np.minimum(np.maximum(a, b), -r) + (u ** p + v ** p) ** (1 / p)

def rmin(a, b, r, p=2.2):
    r = np.maximum(r, 1e-5)
    u = np.maximum(r - a, 0); v = np.maximum(r - b, 0)
    return np.maximum(np.minimum(a, b), r) - (u ** p + v ** p) ** (1 / p)

def smax(a, b, k):
    k = np.maximum(k, 1e-5)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h ** 3 * k / 6

def bump(t, w):
    return np.exp(-(t / w) ** 2)

def sstep(a, b, t):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)

# ------------------------------------------------------------------ mesh container

class Mesh:
    def __init__(s): s.parts = {}
    def add(s, mat, P, N, T, uv=None):
        P = np.asarray(P, float).reshape(-1, 3); T = np.asarray(T, int).reshape(-1, 3)
        if len(T) == 0: return s
        N = nrm(np.asarray(N, float).reshape(-1, 3))
        uv = np.zeros((len(P), 2)) if uv is None else np.asarray(uv, float)
        s.parts.setdefault(mat, []).append((P, N, T, uv)); return s
    def soup(s, mat, P, F, crease=35, uv=None, R=None, at=None):
        """faces (tris/quads/ngons) with automatic smoothing below `crease` degrees"""
        P = np.asarray(P, float).reshape(-1, 3)
        if R is not None: P = P @ np.asarray(R).T
        if at is not None: P = P + np.asarray(at, float)
        T = []
        for f in F:
            for i in range(1, len(f) - 1): T.append((f[0], f[i], f[i + 1]))
        T = np.array(T, int)
        a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
        fn = np.cross(b - a, c - a); ar = np.linalg.norm(fn, axis=1); ok = ar > 1e-12
        T, fn, a, b, c = T[ok], nrm(fn[ok]), a[ok], b[ok], c[ok]
        key = np.unique(np.round(P, 5), axis=0, return_inverse=True)[1].reshape(-1)
        ang = []
        for u, v, w in ((a, b, c), (b, c, a), (c, a, b)):
            ang.append(np.arccos(np.clip((nrm(v - u) * nrm(w - u)).sum(1), -1, 1)))
        inc = {}
        for ti, t in enumerate(T):
            for k in range(3): inc.setdefault(key[t[k]], []).append((ti, ang[k][ti]))
        cc = math.cos(math.radians(crease))
        OP, ON, OT, OU, seen = [], [], [], [], {}
        for ti, t in enumerate(T):
            tri = []
            for k in range(3):
                n = np.zeros(3)
                for tj, w in inc[key[t[k]]]:
                    if fn[tj] @ fn[ti] >= cc: n += fn[tj] * w
                n = n / max(np.linalg.norm(n), 1e-12)
                kk = (key[t[k]], *np.round(n, 3), *(() if uv is None else np.round(uv[t[k]], 4)))
                if kk not in seen:
                    seen[kk] = len(OP); OP.append(P[t[k]]); ON.append(n)
                    OU.append((0, 0) if uv is None else uv[t[k]])
                tri.append(seen[kk])
            OT.append(tri)
        if OT: s.add(mat, OP, ON, OT, OU)
        return s
    def merge(s, o, R=None, at=None, flipx=False, remap=None):
        for m, L in o.parts.items():
            for P, N, T, uv in L:
                P, N, T = P.copy(), N.copy(), T.copy()
                if flipx: P[:, 0] *= -1; N[:, 0] *= -1; T = T[:, ::-1]
                if R is not None: P = P @ np.asarray(R).T; N = N @ np.asarray(R).T
                if at is not None: P = P + np.asarray(at, float)
                s.add((remap or {}).get(m, m), P, N, T, uv)
        return s
    def tris(s, mat=None): return sum(len(p[2]) for m, L in s.parts.items() for p in L if mat in (None, m))
    def joined(s):
        out = {}
        for m, L in s.parts.items():
            o = 0; Ps, Ns, Ts, Us = [], [], [], []
            for P, N, T, uv in L: Ps.append(P); Ns.append(N); Ts.append(T + o); Us.append(uv); o += len(P)
            out[m] = (np.vstack(Ps), np.vstack(Ns), np.vstack(Ts), np.vstack(Us))
        return out

def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return {'x': np.array([[1,0,0],[0,c,-s],[0,s,c]]), 'y': np.array([[c,0,s],[0,1,0],[-s,0,c]]),
            'z': np.array([[c,-s,0],[s,c,0],[0,0,1]])}[ax]

# ------------------------------------------------------------------ primitive solids

def grid_faces(nu, nv, closeu=False, closev=False, flip=False):
    F = []
    for i in range(nu if closeu else nu - 1):
        for j in range(nv if closev else nv - 1):
            a, b = i * nv + j, ((i + 1) % nu) * nv + j
            c, d = ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv
            F.append((a, d, c, b) if flip else (a, b, c, d))
    return F

def loft(m, mat, secs, crease=35, closed=True, caps=True, flip=False, **k):
    """secs: list of equal-length rings (n,3); ring order counter-clockwise seen from the end"""
    S = np.array(secs, float); nu, nv = S.shape[:2]
    F = grid_faces(nu, nv, closev=closed, flip=flip); P = S.reshape(-1, 3)
    if caps and closed:
        r0 = list(range(nv)); r1 = [(nu - 1) * nv + j for j in range(nv)]
        F += [tuple(r0[::-1]) if flip else tuple(r0), tuple(r1) if flip else tuple(r1[::-1])]
        # orientation: make sure volume is positive
    P2 = P; T = [(f[0], f[i], f[i+1]) for f in F for i in range(1, len(f)-1)]
    if caps and closed:
        T = np.array(T); vol = np.einsum('ij,ij->i', P2[T[:,0]], np.cross(P2[T[:,1]], P2[T[:,2]])).sum()
        if vol < 0: F = [f[::-1] for f in F]
    return m.soup(mat, P, F, crease, **k)

def rrect(w, h, r, n=2):
    """rounded rectangle outline (ccw), centred"""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5); o = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); o.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(o)

def box(m, mat, c, s, bevel=0, R=None, crease=35, n=1, faces=None):
    """box, centre c, full size s, optional bevel"""
    x, y, z = np.array(s, float) / 2; c = np.asarray(c, float)
    if bevel <= 0:
        P = [(i*x, j*y, k*z) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        F = {'-x': (0,1,3,2), '+x': (4,6,7,5), '-y': (0,4,5,1), '+y': (2,3,7,6), '-z': (0,2,6,4), '+z': (1,5,7,3)}
        F = [F[k] for k in (faces or F)]
        return m.soup(mat, P, F, crease, R=R, at=c)
    b = min(bevel, x*.98, y*.98, z*.98)
    ring = lambda ins, zz: [(px, py, zz) for px, py in rrect(2*x - 2*ins, 2*y - 2*ins, max(b - ins, 1e-4), n)]
    secs = [ring(b, -z)] + [ring(0, -z + b)] + [ring(0, z - b)] + [ring(b, z)]
    return loft(m, mat, secs, crease=max(crease, 50), R=R, at=c)

def tube(m, mat, path, r, n=8, closed=False, caps=True, crease=40, up=None):
    P = np.asarray(path, float); L = len(P)
    r = np.broadcast_to(np.asarray(r, float), (L,))
    t = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)
    for i in range(L):
        if not closed and 0 < i < L - 1: t[i] = nrm(nrm(P[i] - P[i-1]) + nrm(P[i+1] - P[i]))
    t = nrm(t); u = np.asarray(up if up is not None else (0, 1, 0) if abs(t[0][1]) < .9 else (0, 0, 1), float)
    secs = []
    for i in range(L):
        u = nrm(u - t[i] * (u @ t[i])); w = np.cross(t[i], u)
        a = np.arange(n) * 2 * math.pi / n + math.pi / n
        secs.append(P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    if closed: secs.append(secs[0]); caps = False
    S = np.array(secs)
    F = grid_faces(len(secs), n, closev=True)
    # make outward
    a, b, c = S.reshape(-1, 3)[list(F[0][:3])]
    if np.cross(b - a, c - a) @ (a - P[0]) < 0: F = [f[::-1] for f in F]
    PP = S.reshape(-1, 3)
    if caps:
        e0, e1 = tuple(range(n)), tuple((len(secs) - 1) * n + j for j in range(n))
        for e, d in ((e0, -t[0]), (e1, t[-1])):
            q = PP[list(e[:3])]
            if np.cross(q[1] - q[0], q[2] - q[1]) @ d < 0: e = e[::-1]
            F.append(e)
    return m.soup(mat, PP, F, crease)

def lathe(m, mat, prof, n=32, crease=35, axis='x', a0=0, a1=360, R=None, at=None):
    """prof: list of (axial, radius); outward = left of travel direction handled by sign test"""
    full = abs(a1 - a0) >= 360; k = n if full else n + 1
    A = np.radians(a0 + (a1 - a0) * np.arange(k) / n); P = []
    for a in A:
        for x, r in prof: P.append((x, r * math.cos(a), r * math.sin(a)))
    F = grid_faces(k, len(prof), closeu=full, flip=True)
    P = np.array(P)
    if axis == 'y': P = P[:, [1, 0, 2]] * [1, 1, -1]
    if axis == 'z': P = P[:, [1, 2, 0]]
    return m.soup(mat, P, F, crease, R=R, at=at)

def cr(pts, step=.01, closed=False):
    """polyline through control points; points tagged with a third value 'c' are corners"""
    P = [np.array(p[:2], float) for p in pts]; C = [len(p) > 2 for p in pts]; n = len(P); out = []
    segs = n if closed else n - 1
    for i in range(segs):
        p1, p2 = P[i], P[(i+1) % n]; L = np.linalg.norm(p2 - p1)
        t1 = t2 = None
        if not C[i] and (closed or i > 0): p0 = P[i-1]; t1 = (p2 - p0); t1 = t1 / max(np.linalg.norm(t1), 1e-9) * L
        if not C[(i+1) % n] and (closed or i < n - 2): p3 = P[(i+2) % n]; t2 = (p3 - p1); t2 = t2 / max(np.linalg.norm(t2), 1e-9) * L
        d = p2 - p1
        if t1 is None and t2 is None: t1 = t2 = d
        elif t1 is None: t1 = 2 * d - t2 if False else 1.5 * d - .5 * t2
        elif t2 is None: t2 = 1.5 * d - .5 * t1
        k = max(1, int(L / step)); s = np.arange(k) / k
        h = np.stack([2*s**3 - 3*s**2 + 1, s**3 - 2*s**2 + s, -2*s**3 + 3*s**2, s**3 - s**2], 1)
        out.append(h @ np.array([p1, t1, p2, t2]))
    if not closed: out.append(P[-1][None])
    return np.vstack(out)

# ------------------------------------------------------------------ field surface

class Field:
    def __init__(s, f): s.f = f
    def __call__(s, P): return s.f(P[..., 0], P[..., 1], P[..., 2])
    def cast(s, O, D, tmax=3.0, n=72, near=None):
        """outermost surface point along each ray O + t D, t from tmax down to 0"""
        O = np.atleast_2d(O).astype(float); D = np.atleast_2d(D).astype(float)
        O, D = np.broadcast_arrays(O, D)
        k = len(O); lo, hi = np.zeros(k), np.full(k, float(tmax)); m = n
        for it in range(6):
            u = np.linspace(1, 0, m)[:, None]; ts = lo + (hi - lo) * u
            ins = s(O + D * ts[..., None]) <= 0
            idx = np.maximum(np.where(ins.any(0), np.argmax(ins, 0), m - 1), 1); j = np.arange(k)
            lo, hi = ts[idx, j], ts[idx - 1, j]; m = 12
        return O + D * ((lo + hi) / 2)[:, None]
    def normal(s, P, h=8e-4):
        P = np.atleast_2d(P); g = np.zeros_like(P)
        for k in range(3):
            e = np.zeros(3); e[k] = h; g[:, k] = s(P + e) - s(P - e)
        return nrm(g)

class Wrap:
    """parameter domain running round the body side: (s, q). Rays leave a racetrack skeleton
    (half width a, from zr to zf, height q0) and fan upwards above q0."""
    def __init__(s, F, a=.3, zf=1.8, zr=-1.8, q0=.55, Rc=.5, Rq=.6):
        s.F, s.a, s.zf, s.zr, s.q0, s.Rc, s.Rq = F, a, zf, zr, q0, Rc, Rq
        s.A = Rc * math.pi / 2
        s.smax = zf + s.A + a; s.smin = zr - s.A - a
    def rays(s, uv):
        u, q = uv[:, 0], uv[:, 1]; O = np.zeros((len(u), 3)); H = np.zeros((len(u), 3))
        th = np.clip((u - s.zf) / s.Rc, 0, math.pi/2) - np.clip((s.zr - u) / s.Rc, 0, math.pi/2)
        O[:, 2] = np.clip(u, s.zr, s.zf)
        O[:, 0] = s.a - np.maximum(u - s.zf - s.A, 0) - np.maximum(s.zr - s.A - u, 0)
        O[:, 1] = np.minimum(q, s.q0); O[np.abs(O[:, 0]) < 1e-7, 0] = 0
        H[:, 0] = np.cos(th); H[:, 2] = np.sin(th)
        end = np.abs(np.abs(th) - math.pi/2) < 1e-9; H[end, 0] = 0
        e = np.maximum(q - s.q0, 0) / s.Rq
        D = H * np.cos(e)[:, None]; D[:, 1] = np.sin(e)
        return O, D
    def inv(s, P):
        P = np.atleast_2d(P); x, y, z = P.T; dx = x - s.a
        front, rear = z > s.zf, z < s.zr
        dz = np.where(front, z - s.zf, np.where(rear, z - s.zr, 0.0))
        th = np.arctan2(np.abs(dz), np.maximum(dx, 0)); th = np.where(dz == 0, 0, th)
        sgn = np.where(front, 1, np.where(rear, -1, 0)); base = np.where(front, s.zf, np.where(rear, s.zr, z))
        u = base + sgn * (s.Rc * th + np.where(dx < 0, -dx, 0))
        rho = np.hypot(np.maximum(dx, 0), dz)
        q = np.where(y > s.q0, s.q0 + s.Rq * np.arctan2(y - s.q0, rho), y)
        return np.stack([u, q], 1)
    def lift(s, uv):
        O, D = s.rays(np.atleast_2d(np.asarray(uv, float))); return s.F.cast(O, D)
    # view helpers, all return uv
    def side(s, z, y): return s.inv(s.F.cast([[0, y, z]], [[1, 0, 0]]))[0]
    def front(s, x, y): return s.inv(s.F.cast([[x, y, s.zf * .8]], [[0, 0, 1]]))[0]
    def rear(s, x, y): return s.inv(s.F.cast([[x, y, s.zr * .8]], [[0, 0, -1]]))[0]
    def top(s, x, z): return s.inv(s.F.cast([[x, .2, z]], [[0, 1, 0]]))[0]
    def pts(s, L):
        """L: (view, a, b[, 'c']) -> uv control points"""
        o = []
        for p in L:
            v = {'s': s.side, 'f': s.front, 'r': s.rear, 't': s.top}[p[0]](p[1], p[2])
            o.append((v[0], v[1]) + tuple(p[3:4]))
        return o
    def curve(s, L, closed=False, step=.01): return cr(s.pts(L), step, closed)

class Top:
    """(x, z) domain with vertical rays"""
    def __init__(s, F, y0=.2): s.F, s.y0 = F, y0
    def rays(s, uv):
        O = np.stack([uv[:, 0], np.full(len(uv), s.y0), uv[:, 1]], 1); return O, np.broadcast_to([0., 1., 0.], O.shape)
    def inv(s, P): return np.atleast_2d(P)[:, [0, 2]]
    def lift(s, uv):
        O, D = s.rays(np.atleast_2d(np.asarray(uv, float))); return s.F.cast(O, D)

def simplify(dom, uv, tol=.0008, ang=11, maxlen=.6, closed=False):
    """Douglas-Peucker measured in 3D on the surface, plus a normal-deviation limit"""
    uv = np.asarray(uv, float)
    if closed: uv = np.vstack([uv, uv[:1]])
    P = dom.lift(uv); N = dom.F.normal(P); keep = {0, len(uv) - 1}; ca = math.cos(math.radians(ang))
    st = [(0, len(uv) - 1)]
    if closed: k = len(uv) // 2; keep.add(k); st = [(0, k), (k, len(uv) - 1)]
    while st:
        i, j = st.pop()
        if j - i < 2: continue
        a, b = P[i], P[j]; d = b - a; L = np.linalg.norm(d); q = P[i+1:j]
        t = np.clip(((q - a) @ d) / max(L*L, 1e-12), 0, 1); e = np.linalg.norm(q - a - t[:, None] * d, axis=1) / tol
        if L > maxlen: k = i + 1 + int(np.argmin(np.abs(t - .5))); bad = True
        else:
            bad = e.max() > 1 or N[i] @ N[j] < ca
            k = i + 1 + int(np.argmax(e)) if e.max() > .3 else (i + j) // 2
        if bad: keep.add(k); st += [(i, k), (k, j)]
    r = uv[sorted(keep)]
    return r[:-1] if closed else r

# ------------------------------------------------------------------ trimmed surface

class Region:
    """area of artwork. depth: metres below the surface (number or function of P). mat None = hole."""
    def __init__(s, poly, mat, depth=0, wall='trim', roll=True, along='n', name='', tag=None, groove=False):
        s.poly, s.mat, s.depth, s.wall, s.roll, s.along, s.name, s.tag = poly, mat, depth, wall, roll, along, name, tag; s.groove = groove

def lines_of(g):
    if g.is_empty: return []
    if g.geom_type in ('LineString', 'LinearRing'): return [np.array(g.coords)]
    if g.geom_type == 'Polygon': return [np.array(g.exterior.coords)] + [np.array(i.coords) for i in g.interiors]
    if hasattr(g, 'geoms'): return [l for q in g.geoms for l in lines_of(q)]
    return []

def seam(uv, w): return LineString(uv).buffer(w, cap_style='flat', join_style='mitre', mitre_limit=3)

def cdt(V2, E):
    v, e, f, _, _, _ = delaunay_2d_cdt([Vector((float(a), float(b))) for a, b in V2], [tuple(map(int, x)) for x in E], [], 0, 1e-6, True)
    T = [(q[0], q[i], q[i+1]) for q in f for i in range(1, len(q) - 1)]
    return np.array([(p.x, p.y) for p in v], float).reshape(-1, 2), np.array(T, int).reshape(-1, 3), e

def trimmed(m, dom, outline, regions, soft=(), tol=.0016, angtol=15, base='paint', rollw=.007, tilt=38,
            minedge=.03, iters=14, maxpts=4000, seed=.25, base_depth=0, base_wall='trim', invert=False, softclip=.022, sym=None, focus=(), clean=.0016, cleanang=26, cleanlen=.7):
    """outline: shapely polygon of the whole sheet. Returns info dict (loops for later use)."""
    F = dom.F
    regs = [Region(outline, base, base_depth, wall=base_wall)] + list(regions)
    # exclusive areas, later wins
    areas, cover = [None] * len(regs), None
    for i in range(len(regs) - 1, -1, -1):
        g = regs[i].poly.intersection(outline)
        areas[i] = g if cover is None else g.difference(cover)
        cover = g if cover is None else cover.union(g)
    L = [shapely.set_precision(outline.boundary, 1e-5)]
    for i, a in enumerate(areas[1:], 1):
        if not a.is_empty: L.append(a.boundary)
    deep = [regs[i].poly.intersection(outline) for i in range(1, len(regs)) if regs[i].roll and (regs[i].groove or callable(regs[i].depth) or regs[i].depth or regs[i].mat is None)]
    if deep and rollw:
        ring = unary_union(deep).buffer(rollw, join_style='mitre', mitre_limit=2.5).boundary
        L.append(ring.intersection(outline.buffer(-rollw * .6)))
    if len(soft):
        zone = outline.buffer(-softclip)
        if sym is not None: zone = zone.union(sym.intersection(outline.buffer(1e-6)))
        if deep: zone = zone.difference(unary_union(deep).buffer(softclip))
        for c in soft: L.append(LineString(c).intersection(zone))
    calm = [a.buffer(1e-6) for r, a in zip(regs, areas) if r.mat == 'glass' and not a.is_empty]; calm = unary_union(calm) if calm else None
    if calm: shapely.prepare(calm)
    net = unary_union([shapely.set_precision(g, 1e-5) for g in L if not g.is_empty])
    pts, idx, E = [], {}, []
    snap = 1.2e-3
    def vid(p):
        k = (round(p[0] / snap), round(p[1] / snap))
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                q = idx.get((k[0] + a, k[1] + b))
                if q is not None and np.hypot(pts[q][0] - p[0], pts[q][1] - p[1]) < snap: return q
        idx[k] = len(pts); pts.append((p[0], p[1])); return idx[k]
    for l in lines_of(net):
        ids = [vid(p) for p in l]
        E += [(a, b) for a, b in zip(ids, ids[1:]) if a != b]
    E = {(min(a, b), max(a, b)) for a, b in E}
    # drop vertices that carry no shape: re-simplify every chain between junctions, in 3D
    if clean:
        nb = {}
        for a, b in E: nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
        A = np.array(pts); P3 = dom.lift(A); N3 = F.normal(P3); seen, E2 = set(), set(); ca = math.cos(math.radians(cleanang))
        def run(c):
            st, keep = [(0, len(c) - 1)], {0, len(c) - 1}
            if c[0] == c[-1]: k = len(c) // 2; keep |= {k, len(c) // 4, 3 * len(c) // 4}; kk = sorted(keep); st = list(zip(kk, kk[1:]))
            while st:
                i, j = st.pop()
                if j - i < 2: continue
                a, b = P3[c[i]], P3[c[j]]; d = b - a; L = np.linalg.norm(d); q = P3[c[i+1:j]]
                e = np.linalg.norm(q - a - np.clip(((q - a) @ d) / max(L*L, 1e-12), 0, 1)[:, None] * d, axis=1)
                if e.max() > clean or N3[c[i]] @ N3[c[j]] < ca or L > cleanlen: k = i + 1 + int(np.argmax(e)); keep.add(k); st += [(i, k), (k, j)]
            r = [c[k] for k in sorted(keep)]; E2.update((min(a, b), max(a, b)) for a, b in zip(r, r[1:]) if a != b)
        node = [v for v in nb if len(nb[v]) != 2]
        for v0 in node + list(nb):
            for v1 in list(nb[v0]):
                if (v0, v1) in seen: continue
                if len(nb[v0]) == 2 and v0 not in node and any((v0, q) in seen or (q, v0) in seen for q in nb[v0]): continue
                c = [v0, v1]; seen |= {(v0, v1), (v1, v0)}
                while len(nb[c[-1]]) == 2 and c[-1] != v0:
                    q = next(q for q in nb[c[-1]] if q != c[-2]); seen |= {(c[-1], q), (q, c[-1])}; c.append(q)
                run(c)
        used = sorted({v for e in E2 for v in e}); mp = {v: i for i, v in enumerate(used)}
        pts = [pts[v] for v in used]; E = {(mp[a], mp[b]) for a, b in E2}
        # overlapping simplified chains: node them again
    E = list(E); nfix = len(pts)
    x0, y0, x1, y1 = outline.bounds
    G = np.array([(x, y) for x in np.arange(x0 + seed/2, x1, seed) for y in np.arange(y0 + seed/2, y1, seed)]).reshape(-1, 2)
    if len(G):
        d = shapely.distance(net, shapely.points(G)); ok = shapely.contains_xy(outline, G) & (d > seed * .3); G = G[ok]
    netp = net; shapely.prepare(outline); shapely.prepare(netp)
    pv = [np.array(pts), G]
    cosang = math.cos(math.radians(angtol))
    cache = {}
    def lift(V2):
        ks = [(round(a, 6), round(b, 6)) for a, b in V2]; miss = [i for i, k in enumerate(ks) if k not in cache]
        if miss:
            P = dom.lift(V2[miss]); N = F.normal(P)
            for i, p, n in zip(miss, P, N): cache[ks[i]] = (p, n)
        return np.array([cache[k][0] for k in ks]), np.array([cache[k][1] for k in ks])
    for it in range(iters + 1):
        allp = np.vstack(pv); V2, T, _ = cdt(allp, E)
        c = V2[T].mean(1); T = T[shapely.contains_xy(outline, c)]
        P, N = lift(V2); N[np.abs(P[:, 0]) < 1e-6, 0] = 0; N = nrm(N)
        if it == iters or len(allp) > maxpts: break
        A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
        el = np.stack([np.linalg.norm(A - B, axis=1), np.linalg.norm(B - C, axis=1), np.linalg.norm(C - A, axis=1)], 1)
        c = V2[T].mean(1); pc, nc = lift(c); mid = (A + B + C) / 3
        err = np.linalg.norm(pc - mid, axis=1)
        nm = nrm(N[T].sum(1)); nd = (nm * nc).sum(1)
        spread = np.minimum(np.minimum((N[T[:, 0]] * N[T[:, 1]]).sum(1), (N[T[:, 1]] * N[T[:, 2]]).sum(1)), (N[T[:, 0]] * N[T[:, 2]]).sum(1))
        area = np.linalg.norm(np.cross(B - A, C - A), axis=1) / 2; alt = 2 * area / np.maximum(el.max(1), 1e-9)
        score = np.maximum(err / tol, np.maximum((1 - nd) / (1 - math.cos(math.radians(angtol * .45))), (1 - spread) / (1 - math.cos(math.radians(angtol * 1.7)))))
        for g, k in focus: score = np.where(shapely.contains_xy(g, c), score * k, score)
        if calm: score = np.where(shapely.contains_xy(calm, c), score * .3, score)
        bad = np.where((score > 1) & (alt > minedge * .55) & (el.max(1) > minedge * 1.3))[0]
        if len(bad) == 0: break
        # insert at midpoint of the longest edge if it is far from the linework, otherwise the centroid
        k = el[bad].argmax(1); tb = T[bad]
        m2 = (V2[tb[np.arange(len(bad)), k]] + V2[tb[np.arange(len(bad)), (k + 1) % 3]]) / 2
        dm = shapely.distance(netp, shapely.points(m2)); cand = np.where((dm > minedge * .5)[:, None], m2, c[bad])
        dc = shapely.distance(netp, shapely.points(cand))
        order = np.argsort(-score[bad]); new = []
        size = el[bad].max(1)
        for o in order:
            if dc[o] < minedge * .33: continue
            p = cand[o]; rad = max(size[o] * .42, minedge * .6)
            if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > max(rad, r) ** 2 for q, r in new): new.append((p, rad))
        if not new: break
        pv.append(np.array([p for p, _ in new]))
    # zero-height triangles along the outline would bridge openings that reach the edge
    q0, q1, q2 = V2[T[:, 0]], V2[T[:, 1]], V2[T[:, 2]]; hh = np.abs((q1[:, 0] - q0[:, 0]) * (q2[:, 1] - q0[:, 1]) - (q1[:, 1] - q0[:, 1]) * (q2[:, 0] - q0[:, 0])) / np.maximum(np.max([np.hypot(*(q1 - q0).T), np.hypot(*(q2 - q1).T), np.hypot(*(q0 - q2).T)], axis=0), 1e-9)
    T = T[~((hh < 1e-4) & (shapely.distance(outline.boundary, shapely.points(V2[T].mean(1))) < 1e-3))]
    # classify
    c = V2[T].mean(1); aid = np.zeros(len(T), int)
    for i in range(1, len(regs)):
        if areas[i].is_empty: continue
        aid[shapely.contains_xy(areas[i].buffer(1e-6), c)] = i
    # slivers along the rim of an opening belong to the opening (they can be wide strips in 3D where the surface curls under)
    a2, b2, c2 = V2[T[:, 0]], V2[T[:, 1]], V2[T[:, 2]]; ar2 = np.abs((b2[:, 0] - a2[:, 0]) * (c2[:, 1] - a2[:, 1]) - (b2[:, 1] - a2[:, 1]) * (c2[:, 0] - a2[:, 0]))
    thin = ar2 / np.maximum(np.max([np.hypot(*(b2 - a2).T), np.hypot(*(c2 - b2).T), np.hypot(*(a2 - c2).T)], axis=0), 1e-9) < .004
    for i in range(1, len(regs)):
        if regs[i].mat is None and not areas[i].is_empty: aid[thin & shapely.contains_xy(areas[i].buffer(.004), c)] = i
    O, D = dom.rays(V2)
    # winding
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    area3 = np.linalg.norm(fn, axis=1)
    flip = (fn * N[T].sum(1)).sum(1) < 0; T[flip] = T[flip][:, ::-1]
    def depth(i, vs):
        d = regs[i].depth; return d(P[vs]) if callable(d) else np.full(len(vs), float(d))
    # edge adjacency
    ed = {}
    for ti, t in enumerate(T):
        for k in range(3): ed.setdefault((min(t[k], t[(k+1) % 3]), max(t[k], t[(k+1) % 3])), []).append((ti, t[k], t[(k+1) % 3]))
    steps, bound = [], []
    for (a, b), L2 in ed.items():
        if len(L2) == 2:
            (t0, p, q), (t1, _, _) = L2; i, j = aid[t0], aid[t1]
            if i == j: continue
            di = 9 if regs[i].mat is None else None; dj = 9 if regs[j].mat is None else None
            di = float(depth(i, np.array([p]))[0]) if di is None else di; dj = float(depth(j, np.array([p]))[0]) if dj is None else dj
            if regs[i].groove or regs[j].groove:
                if regs[j].groove and regs[i].groove: continue
                if regs[j].groove and regs[i].mat is not None: steps.append((i, j, p, q))
                elif regs[i].groove and regs[j].mat is not None: steps.append((j, i, q, p))
                continue
            if abs(di - dj) < 1e-6: continue
            if di < dj: steps.append((i, j, p, q))      # shallow i, triangle i has directed edge p->q
            else: steps.append((j, i, q, p))
        elif len(L2) == 1: bound.append((aid[L2[0][0]], L2[0][1], L2[0][2]))
    # tilt normals at the edge of recesses
    tiltN = {}
    for i, j, p, q in steps:
        if not regs[j].roll: continue
        e = nrm(P[q] - P[p])
        for v in (p, q):
            d = np.cross(e, N[v]); tiltN.setdefault((i, v), []).append(nrm(d))
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    pos = {}
    def dirs(i, vs): return -D[vs] if regs[i].along == 'ray' else -N[vs] if regs[i].along == 'n' else np.broadcast_to(np.asarray(regs[i].along, float), (len(vs), 3))
    for i, r in enumerate(regs):
        sel = np.where(aid == i)[0]
        if len(sel) == 0 or r.mat is None: continue
        vs, inv = np.unique(T[sel], return_inverse=True)
        PP = P[vs] + dirs(i, vs) * depth(i, vs)[:, None]; NN = N[vs].copy()
        for k, v in enumerate(vs):
            tl = tiltN.get((i, v))
            if tl is not None:
                d = nrm(np.sum(tl, 0)); NN[k] = nrm(NN[k] * ct + d * st)
        NN[np.abs(P[vs][:, 0]) < 1e-5, 0] = 0; NN = nrm(NN)                 # no crease on the centre line
        TT = inv.reshape(-1, 3)
        if invert: NN = -NN; TT = TT[:, ::-1]
        m.add(r.mat, PP, NN, TT, PP[:, [0, 1]])
        if DEBUG: print('   ', i, r.name or r.tag, r.mat, 'groove' if r.groove else '', len(TT))
    # walls
    wv = {}
    for i, j, p, q in steps:
        d = np.cross(nrm(P[q] - P[p]), N[p])
        for v in (p, q): wv.setdefault((i, j, v), []).append(d)
    byw = {}
    for i, j, p, q in steps:
        if regs[j].wall is None or regs[j].groove: continue
        dj = depth(j, np.array([p, q])); di = depth(i, np.array([p, q]))
        a, b = P[p] + dirs(i, np.array([p]))[0] * di[0], P[q] + dirs(i, np.array([q]))[0] * di[1]
        a2, b2 = P[p] + dirs(j, np.array([p]))[0] * dj[0], P[q] + dirs(j, np.array([q]))[0] * dj[1]
        na, nb = [nrm(np.sum(wv[(i, j, v)], 0)) for v in (p, q)]
        f = nrm(np.cross(nrm(P[q] - P[p]), N[p]))
        if na @ f < .75: na = f
        if nb @ f < .75: nb = f
        byw.setdefault(regs[j].wall, []).append((a, b, b2, a2, na, nb))
    if DEBUG: print('    walls', {k: 2 * len(v) for k, v in byw.items()}, 'fixed', nfix, 'free', len(V2) - nfix)
    for mat, qs in byw.items():
        PP, NN, TT = [], [], []
        for a, b, b2, a2, na, nb in qs:
            o = len(PP); PP += [a, b, b2, a2]; NN += [na, nb, nb, na]
            t = [(o, o+1, o+2), (o, o+2, o+3)]
            if np.cross(b - a, b2 - a) @ na < 0: t = [x[::-1] for x in t]
            TT += t
        m.add(mat, PP, NN, TT)
    info = dict(P=P, N=N, V2=V2, T=T, aid=aid, steps=steps, bound=bound, regs=regs, nfix=nfix)
    return info

def chain(edges):
    """directed edges -> list of vertex chains"""
    nx = {}
    for a, b in edges: nx[a] = b
    starts = set(nx) - set(nx.values()); out = []
    while nx:
        s = starts.pop() if starts else next(iter(nx)); c = [s]
        while c[-1] in nx: c.append(nx.pop(c[-1]))
        out.append(c)
    return out

def flat_poly(m, mat, poly, to3d, n, holes_ok=True, uv=None):
    """triangulate a shapely polygon and place it with to3d(uv)->P"""
    pts, E = [], []
    for l in lines_of(poly):
        l = l[:-1]; o = len(pts); pts += [tuple(p) for p in l]; E += [(o + i, o + (i + 1) % len(l)) for i in range(len(l))]
    V2, T, _ = cdt(np.array(pts), E); c = V2[T].mean(1); T = T[shapely.contains_xy(poly, c)]
    P = to3d(V2); fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); fl = fn @ np.asarray(n, float) < 0; T[fl] = T[fl][:, ::-1]
    m.add(mat, P, np.broadcast_to(np.asarray(n, float), P.shape), T)

# ------------------------------------------------------------------ export

PREVIEW = dict(  # base colour (linear), metallic, roughness, alpha, emission
    paint=((1, 1, 1), 0, .35, 1), glass=((.012, .016, .018), 0, .03, .35), trim=((.014, .014, .015), 0, .55, 1),
    chrome=((.75, .76, .78), 1, .14, 1), tire=((.016, .016, .017), 0, .86, 1), rim=((.52, .53, .55), 1, .3, 1),
    light_head=((.92, .94, .96), 0, .12, 1), light_tail=((.42, .006, .008), 0, .16, 1), light_ind=((.85, .3, .02), 0, .2, 1),
    plate=((1, 1, 1), 0, .4, 1), interior=((.035, .036, .04), 0, .8, 1), floor=((.09, .095, .1), 0, .75, 1),
    seat=((.03, .07, .16), 0, .85, 1), pole=((.85, .55, .04), .0, .35, 1), sign=((.006, .006, .007), 0, .25, 1))
TEX = {}   # material -> image path

def material(name):
    mt = bpy.data.materials.get(name)
    if mt: return mt
    c, me, ro, al = PREVIEW[name]; mt = bpy.data.materials.new(name); mt.use_nodes = True
    b = mt.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = me
    b.inputs['Roughness'].default_value = ro; b.inputs['Alpha'].default_value = al
    if al < 1: mt.surface_render_method = 'BLENDED'
    mt.use_backface_culling = al >= 1
    if name in TEX:
        t = mt.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX[name])
        mt.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return mt

ORDER = list(PREVIEW)
g2b = lambda P: np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)     # game -> blender axes

class Scene:
    def __init__(s): bpy.ops.wm.read_factory_settings(use_empty=True); s.count = {}
    def empty(s, name, at=(0, 0, 0), parent=None, rotdeg=None, roty=0):
        """roty: degrees about the vertical; the empty's local +Z is the direction a person faces"""
        o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); s._place(o, at, parent, rotdeg)
        if roty: o.rotation_euler = (0, 0, math.radians(roty))
        return o
    def _place(s, o, at, parent, rotdeg=None):
        o.location = Vector(g2b(np.asarray(at, float)))
        if rotdeg:      # rotation about game X in degrees = rotation about blender X
            o.rotation_euler = (math.radians(rotdeg), 0, 0)
        if parent: o.parent = parent
    def mesh(s, name, m, at=(0, 0, 0), parent=None, data=None, rotdeg=None):
        if data is None:
            J = m.joined(); mats = [k for k in ORDER if k in J]; me = bpy.data.meshes.new(name)
            Ps, Ns, Ts, Us, mi, o = [], [], [], [], [], 0
            for i, k in enumerate(mats):
                P, N, T, U = J[k]; Ps.append(P); Ns.append(N); Ts.append(T + o); Us.append(U); mi += [i] * len(T); o += len(P)
                me.materials.append(material(k))
            P, N, T, U = map(np.vstack, (Ps, Ns, Ts, Us)); P, N = g2b(P), g2b(N)
            # drop degenerate triangles
            ar = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); ok = ar > 2e-9
            T = T[ok]; mi = np.array(mi)[ok]
            me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype('f').ravel())
            me.loops.add(len(T) * 3); me.loops.foreach_set('vertex_index', T.astype('i').ravel())
            me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T) * 3, 3, dtype='i'))
            me.polygons.foreach_set('material_index', mi.astype('i')); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
            uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', U[T.ravel()].astype('f').ravel())
            me.update(calc_edges=True); me.validate(clean_customdata=False)
            if len(me.polygons) != len(T): print('  ! validate removed', len(T) - len(me.polygons), 'faces in', name)
            loops = np.zeros(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', loops)
            me.normals_split_custom_set([tuple(n) for n in N[loops]])
        else: me = data
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); s._place(o, at, parent, rotdeg)
        s.count[name] = len(me.polygons); return o
    def export(s, fn):
        os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, fn)
        bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_yup=True, export_apply=False, export_normals=True,
            export_tangents=False, export_materials='EXPORT', export_image_format='AUTO', export_animations=False, export_skins=False,
            export_morph=False, export_extras=False, export_cameras=False, export_lights=False, use_selection=False)
        strip_uv(p, {'plate', 'sign', 'floor', 'seat'})
        print(fn, round(os.path.getsize(p) / 1024), 'kB', s.count)
        return p

def plate_tex():
    """made-up number plate, drawn here"""
    from PIL import Image, ImageDraw, ImageFont
    p = os.path.expanduser('~/.cache/city-src/vehicles/plate.jpg'); W, H = 256, 64
    im = Image.new('RGB', (W * 4, H * 4), (236, 238, 234)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, W*4 - 9, H*4 - 9), 26, outline=(24, 28, 34), width=7); d.rectangle((16, 16, 104, H*4 - 17), fill=(18, 92, 104))
    f = ImageFont.truetype(FONT, 150); d.text((560, 130), 'PC 47·218', font=f, fill=(22, 24, 28), anchor='mm')
    d.ellipse((38, 60, 82, 104), outline=(240, 240, 235), width=6); d.arc((38, 120, 82, 164), 0, 180, fill=(240, 240, 235), width=6)
    im.resize((W, H), Image.LANCZOS).save(p, quality=88); TEX['plate'] = p
def sign_tex(text, fg=(255, 176, 40), bg=(9, 9, 10), W=384, H=64, size=92):
    """default destination display; the game may put its own text on the 0..1 uv"""
    from PIL import Image, ImageDraw, ImageFont
    p = os.path.expanduser(f'~/.cache/city-src/vehicles/sign_{text.split()[0].lower()}.png')
    im = Image.new('RGB', (W * 2, H * 2), bg); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, size)
    d.text((W, H + 2), text, font=f, fill=fg, anchor='mm'); im = im.resize((W, H), Image.LANCZOS); im.save(p[:-3] + 'jpg', quality=88); TEX['sign'] = p[:-3] + 'jpg'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def strip_uv(path, keep):
    """drop TEXCOORD_0 from primitives whose material does not use it, and repack the buffer"""
    import json, struct
    b = open(path, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); B = b[20 + jl + 8:]
    for me in J['meshes']:
        for pr in me['primitives']:
            if 'material' in pr and J['materials'][pr['material']]['name'] not in keep: pr['attributes'].pop('TEXCOORD_0', None)
    used = sorted({a for me in J['meshes'] for pr in me['primitives'] for a in [*pr['attributes'].values(), pr['indices']]})
    ma = {o: i for i, o in enumerate(used)}
    for me in J['meshes']:
        for pr in me['primitives']: pr['attributes'] = {k: ma[v] for k, v in pr['attributes'].items()}; pr['indices'] = ma[pr['indices']]
    J['accessors'] = [J['accessors'][i] for i in used]
    uv = sorted({a['bufferView'] for a in J['accessors']} | {i['bufferView'] for i in J.get('images', []) if 'bufferView' in i}); mv = {o: i for i, o in enumerate(uv)}; out = bytearray(); BV = []
    for o in uv:
        v = J['bufferViews'][o]; s0 = v.get('byteOffset', 0); d = B[s0:s0 + v['byteLength']]
        while len(out) % 4: out.append(0)
        v = dict(v, byteOffset=len(out)); out += d; BV.append(v)
    while len(out) % 4: out.append(0)
    for a in J['accessors']: a['bufferView'] = mv[a['bufferView']]
    for i in J.get('images', []): i['bufferView'] = mv[i['bufferView']]
    J['bufferViews'] = BV; J['buffers'] = [{'byteLength': len(out)}]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(j) + 8 + len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
