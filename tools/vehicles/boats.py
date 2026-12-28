"""Boats: a motorboat for six and a water scooter for two. Height 0 is the water they float in, +Z the bow, +X the left side.
usage: boats.py motorboat|jetski (Blender's Python with numpy, scipy and shapely, see vlib.py). The ferry is in ferry.py."""
from vlib import *
import vlib
vlib.PREVIEW.update(hull=((.80, .80, .77), 0, .2, 1), teak=((.33, .185, .085), 0, .5, 1), caulk=((.02, .018, .016), 0, .7, 1), bottom=((.035, .05, .07), 0, .4, 1), cushion=((.72, .67, .58), 0, .62, 1), lining=((.52, .52, .49), 0, .5, 1), mat=((.075, .08, .085), 0, .8, 1),
    orange=((.85, .16, .02), 0, .5, 1), name=((1, 1, 1), 0, .35, 1), deck=((.13, .25, .24), 0, .7, 1), steel=((.60, .61, .62), 1, .3, 1), white=((.82, .83, .82), 0, .35, 1), light_red=((.42, .006, .008), 0, .16, 1), light_green=((.01, .36, .10), 0, .16, 1), light_room=((1, .93, .78), 0, .4, 1))
vlib.ORDER[:] = list(vlib.PREVIEW)
def half(h): m = Mesh(); m.merge(h); m.merge(h, flipx=True); return m
def sheet(m, mat, rows, out, crease=35):
    """a skin over rows of points; out: which way it faces, roughly"""
    P = np.array(rows, float); nu, nv = P.shape[:2]; F = grid_faces(nu, nv); Q = P.reshape(-1, 3); s = 0
    for a, b, c, d in F: s += np.cross(Q[c] - Q[a], Q[d] - Q[b]) @ np.asarray(out, float)
    return m.soup(mat, Q, [f[::-1] for f in F] if s < 0 else F, crease)
def curve(P, n):
    P = np.array(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return CubicSpline(t, P, bc_type='natural')(np.linspace(0, t[-1], n))
def planks(m, x0, x1, z0, z1, y, w=.085, edge=None, up=.004, n=1):
    """teak with dark lines, x0..x1 across; edge(z): half width there"""
    k = max(1, round((x1 - x0) / w)); w = (x1 - x0) / k; Z = np.linspace(z0, z1, n + 1)
    f = (lambda x, z: x) if edge is None else (lambda x, z: math.copysign(min(abs(x), edge(z)), x)); Y = y if callable(y) else (lambda x, z: y)
    sheet(m, 'caulk', [[(f(x, z), Y(f(x, z), z) + up * .4, z) for z in Z] for x in np.linspace(x0, x1, k + 1)], (0, 1, 0), 60)
    for i in range(k):
        a, b = x0 + w * i + .004, x0 + w * (i + 1) - .004; R = [[(f(x, z), Y(f(x, z), z) + up, z) for z in Z] for x in (a, b)]
        if max(abs(R[1][q][0] - R[0][q][0]) for q in range(len(Z))) > .01: sheet(m, 'teak', R, (0, 1, 0), 60)
def cushion(m, c, s, r=.045, R=None, mat='cushion', pipe='paint'):
    box(m, mat, c, s, r, R=R, n=2)
    if pipe:
        x, y, z = np.array(s) / 2; ax = int(np.argmin(s)); o = [i for i in range(3) if i != ax]; L = []
        for a, b in rrect(2 * [x, y, z][o[0]] - .004, 2 * [x, y, z][o[1]] - .004, r * 1.2, 2):
            p = [0, 0, 0]; p[o[0]] = a; p[o[1]] = b; p[ax] = (x, y, z)[ax] - r * .75; L.append(p)
        L = np.array(L) if R is None else np.array(L) @ np.asarray(R).T; tube(m, pipe, L + np.asarray(c, float), .006, 5, closed=True)
def cleat(m, p, a=0): R = rot('y', a); q = lambda *v: np.asarray(p, float) + R @ np.array(v, float); tube(m, 'chrome', [q(0, .035, -.07), q(0, .042, -.04), q(0, .042, .04), q(0, .035, .07)], (.006, .010, .010, .006), 6); [tube(m, 'chrome', [q(0, 0, s * .025), q(0, .04, s * .025)], .008, 6) for s in (1, -1)]
def export(sc, fn, keep=('name', 'sign')):
    s = vlib.strip_uv; vlib.strip_uv = lambda p, k: s(p, set(keep)); r = sc.export(fn); vlib.strip_uv = s; return r

# ------------------------------------------------------------------ motorboat
def motorboat():
    ky = spl([(0, -.42), (.47, -.44), (.66, -.40), (.82, -.20), (.93, .10), (1, .56)], 'p'); cx = spl([(0, 1.0), (.32, 1.04), (.56, 1.0), (.72, .82), (.85, .52), (.94, .24), (1, .012)], 'p'); cy = spl([(0, -.12), (.45, -.10), (.65, -.02), (.82, .17), (.93, .38), (1, .60)], 'p')
    gx = spl([(0, 1.10), (.28, 1.19), (.54, 1.18), (.71, 1.03), (.84, .76), (.93, .46), (.98, .20), (1, .02)], 'p'); gy = spl([(0, .60), (.45, .64), (.7, .73), (1, .88)], 'p'); Z0 = -3.05
    zk, zc, zg = (lambda t: Z0 + 6.12 * t), (lambda t: Z0 + 6.30 * t), (lambda t: Z0 + 6.52 * t); tg = lambda z: (z - Z0) / 6.52; GX, GY = (lambda z: float(gx(tg(z)))), (lambda z: float(gy(tg(z)))); WIN, BACK, FL, SIDE = 1.02, -2.02, .03, .17
    def hull(m, n):
        T = np.r_[np.linspace(0, .6, n // 2, endpoint=False), .6 + .4 * np.linspace(0, 1, n - n // 2) ** .85]; K = [(0, ky(t), zk(t)) for t in T]; C = [(cx(t), cy(t), zc(t)) for t in T]
        mid = [(cx(t) * .52, ky(t) + (cy(t) - ky(t)) * .50 - .012, zk(t) * .48 + zc(t) * .52) for t in T]; C2 = [(cx(t) + .035 * (1 - t ** 6), cy(t) + .004, zc(t)) for t in T]; sheet(m, 'hull', [K, mid, C], (0, -1, 0), 24); sheet(m, 'hull', [C, C2], (0, -1, 0), 20)
        for z in (.34, .70): sheet(m, 'hull', [[(cx(t) * z + d, ky(t) + (cy(t) - ky(t)) * z - .010 + e, zk(t) * (1 - z) + zc(t) * z) for t in T[:int(len(T) * .8)]] for d, e in ((-.03, .012), (.012, -.018), (.018, .012))], (0, -1, 0), 20)
        top = lambda f: [(cx(t) + .035 * (1 - t ** 6) + (gx(t) - cx(t) - .035 * (1 - t ** 6)) * f ** (1 + .7 * t ** 3), cy(t) + (gy(t) - cy(t)) * f, zc(t) + (zg(t) - zc(t)) * f) for t in T]
        for a, b, mat, k in ((0, .16, 'hull', 2), (.16, .66, 'paint', 5), (.66, .70, 'chrome', 2), (.70, 1, 'paint' if False else 'hull', 3)): sheet(m, mat, [top(f) for f in np.linspace(a, b, k)], (1, 0, 0), 40)
        return top(1)
    b = Mesh(); h = Mesh(); G = np.array(hull(h, 44)); tube(h, 'trim', G + (.004, -.004, 0), .026, 8); tube(h, 'chrome', G + (.028, -.004, .004), .010, 6)
    # the edge you sit on when nobody tells you not to, and the sides of the cockpit
    zs = np.linspace(-2.95, WIN, 26); r0 = [(GX(z) - .004, GY(z) + .004, z) for z in zs]; r1 = [(GX(z) - .03, GY(z) + .030, z) for z in zs]; r2 = [(GX(z) - SIDE + .02, GY(z) + .034, z) for z in zs]; r3 = [(GX(z) - SIDE, GY(z) + .012, z) for z in zs]; sheet(h, 'hull', [r0, r1, r2, r3], (0, 1, 0), 50)
    zi = [z for z in zs if z > BACK - .05]; sheet(h, 'lining', [[(GX(z) - SIDE - d, y(z), z) for z in zi] for d, y in ((0, lambda z: GY(z) + .012), (-.02, lambda z: GY(z) - .10), (-.02, lambda z: .34), (.03, lambda z: .30), (.05, lambda z: FL))], (-1, 0, 0), 30)
    sheet(h, 'cushion', [[(GX(z) - SIDE + .014 - o, y, z) for z in np.linspace(-1.95, .55, 12)] for y, o in ((.50, 0), (.485, .035), (.40, .045), (.36, 0))], (-1, 0, 0), 60)
    # foredeck: a soft crown, teak let into it, a hatch, rails
    zf = WIN - .06 + (3.45 - WIN) * np.linspace(0, 1, 18) ** .8; cr_ = lambda x, z: GY(z) + .012 + .085 * (1 - (x / max(GX(z), .02)) ** 2) * min(1, GX(z) / .7); sheet(h, 'hull', [[(GX(z) * f - .002, cr_(GX(z) * f, z) - (.01 if f == 1 else 0), z) for z in zf] for f in (1, .97, .88, .7, .5, .3, .12, 0)], (0, 1, 0), 40)
    d = Mesh(); planks(d, -.84, .84, 1.28, 2.85, cr_, .12, lambda z: max(.03, GX(z) - .15), .006, 14); b.merge(d)
    box(b, 'trim', (0, cr_(0, 1.75) + .012, 1.75), (.50, .030, .46), .012); box(b, 'glass', (0, cr_(0, 1.75) + .031, 1.75), (.42, .012, .38), .004)
    for sg in (1, -1):
        P = curve([(sg * (GX(1.5) - .09), cr_(GX(1.5) - .09, 1.5), 1.46), (sg * (GX(1.6) - .08), GY(1.6) + .20, 1.62), (sg * (GX(2.3) - .07), GY(2.3) + .22, 2.3), (sg * (GX(2.95) - .06), GY(2.95) + .22, 2.95), (sg * .06, GY(3.3) + .21, 3.36), (0, GY(3.3) + .21, 3.38)], 26); tube(b, 'chrome', P, .0125, 8, caps=False)
        for z in (1.95, 2.45, 2.92): x = GX(z) - .075; tube(b, 'chrome', [(sg * x, cr_(x, z) - .01, z), (sg * x, GY(z) + .215, z)], .0095, 6)
        cleat(b, (sg * (GX(-2.7) - .09), GY(-2.7) + .034, -2.7)); cleat(b, (sg * (GX(.2) - .085), GY(.2) + .034, .2)); box(b, 'light_red' if sg > 0 else 'light_green', (sg * .15, GY(3.15) + .045, 3.12), (.05, .035, .09), .012); box(b, 'chrome', (sg * .15, GY(3.15) + .022, 3.12), (.062, .012, .105), .004)
    cleat(b, (0, cr_(0, 3.0), 2.98))
    # stern: the flat back, the engine cover with its cushion, the bathing platform
    ring = [(0, ky(0), Z0), (cx(0) * .52, ky(0) + (cy(0) - ky(0)) * .5 - .012, Z0), (cx(0), cy(0), Z0), (cx(0) + .035, cy(0) + .004, Z0), (gx(0), gy(0), Z0), (gx(0) - .03, gy(0) + .03, Z0 + .02), (0, gy(0) + .05, Z0 + .02)]; h.soup('hull', ring, [(0, 6, 5, 4, 3, 2, 1)], 20); s_ = h.parts['hull'][-1]
    if s_[1][0][2] > 0: h.parts['hull'].pop(); h.soup('hull', ring, [(0, 1, 2, 3, 4, 5, 6)], 20)
    sheet(h, 'hull', [[(x, GY(z) + .034 + .016 * (1 - (x / 1.1) ** 2), z) for z in (-3.03, -2.92, -2.80)] for x in (1.06, .7, .35, 0)], (0, 1, 0), 40)
    cushion(b, (0, .655, -2.42), (1.74, .11, .78), .04); box(b, 'lining', (0, .34, -2.41), (1.84, .58, .80)); box(b, 'cushion', (0, .72, -2.75), (1.70, .10, .15), .045)
    box(b, 'chrome', (0, .40, -3.056), (.62, .10, .008), .003); box(b, 'trim', (0, .40, -3.060), (.58, .07, .006), .002)
    lp = [(-.96, .10, -3.03), (-.98, .10, -3.40), (-.86, .10, -3.56), (.86, .10, -3.56), (.98, .10, -3.40), (.96, .10, -3.03)]; pl = Polygon([(p[0], p[2]) for p in lp]); F = lambda y: (lambda uv: np.stack([uv[:, 0], np.full(len(uv), y), uv[:, 1]], -1)); flat_poly(b, 'hull', pl, F(.10), (0, 1, 0)); flat_poly(b, 'bottom', pl, F(.02), (0, -1, 0)); sheet(b, 'trim', [[(x, y, z) for x, _, z in lp] for y in (.018, .102)], (0, 0, -1), 60)
    planks(b, -.90, .90, -3.50, -3.08, .102, .10, lambda z: .90 if z > -3.4 else .84, .006, 2); tube(b, 'chrome', [(.52, .11, -3.10), (.52, .13, -3.50), (.52, .10, -3.60), (.52, -.18, -3.62)], .013, 6); tube(b, 'chrome', [(.80, .11, -3.10), (.80, .13, -3.50), (.80, .10, -3.60), (.80, -.18, -3.62)], .013, 6)
    for y in (-.02, -.16): tube(b, 'chrome', [(.52, y, -3.615), (.80, y, -3.615)], .013, 6)
    for sg in (1, -1): tube(b, 'chrome', curve([(sg * .98, .60, -3.04), (sg * .98, .66, -3.10), (sg * .98, .52, -3.13), (sg * .98, .40, -3.06)], 10), .011, 6); box(b, 'light_tail', (sg * .80, .47, -3.055), (.10, .05, .012), .004)
    box(b, 'trim', (0, -.20, -3.12), (.26, .30, .22), .05); loft(b, 'trim', [[(x * k, y, -3.18 + z * k) for x, z in rrect(.10, .34, .045, 2)] for y, k in ((-.30, 1.1), (-.62, .85), (-.78, .5))], 45); lathe(b, 'chrome', [(-3.50, .0), (-3.44, .035), (-3.36, .05), (-3.30, .05)], 12, 40, axis='z', at=(0, -.62, 0))
    for i in range(3):
        a = i * 2.094; P0 = V(0, -.62, -3.40); u = V(math.cos(a), math.sin(a), 0); w = V(-math.sin(a), math.cos(a), 0); sheet(b, 'chrome', [[P0 + u * r + w * s * c + V(0, 0, s * c * .7) for r, c in ((.04, .03), (.10, .07), (.17, .06), (.20, .015))] for s in (-1, 1)], (0, 0, -1), 60); sheet(b, 'chrome', [[P0 + u * r + w * s * c + V(0, 0, s * c * .7 + .004) for r, c in ((.04, .03), (.10, .07), (.17, .06), (.20, .015))] for s in (-1, 1)], (0, 0, 1), 60)
    tube(b, 'chrome', [(-1.0, .63, -2.86), (-1.0, 1.36, -2.92)], .009, 6); lathe(b, 'light_head', [(0, .012), (.03, .026), (.06, .022), (.075, .0)], 10, 50, axis='y', at=(-1.0, 1.36, -2.92))
    # cockpit
    planks(b, -.98, .98, BACK, 1.0, FL, .10, lambda z: GX(z) - SIDE - .05, .005, 6)
    for x in (-.50, .50):
        lathe(b, 'chrome', [(0, .15), (.015, .15), (.03, .055), (.22, .05), (.23, .12), (.25, .12)], 18, 40, axis='y', at=(x, FL + .005, .02)); box(b, 'hull', (x, .335, .02), (.50, .10, .48), .04); cushion(b, (x, .415, .03), (.47, .12, .46), .045); R = rot('x', -9)
        box(b, 'hull', (x, .66, -.245), (.51, .56, .10), .04, R=R, n=2); cushion(b, (x, .665, -.198), (.45, .50, .10), .042, R=R); box(b, 'paint', (x, .80, -.145), (.24, .10, .012), .005, R=R)
        for sg in (1, -1): box(b, 'hull', (x + sg * .245, .46, -.06), (.05, .13, .36), .022, n=2)
    box(b, 'lining', (0, .17, -1.56), (1.86, .30, .56)); cushion(b, (0, .375, -1.545), (1.86, .13, .58), .045); [box(b, 'caulk', (x, .442, -1.545), (.008, .004, .54)) for x in (-.31, .31)]; Rb = rot('x', -14); cushion(b, (0, .635, -1.90), (1.86, .44, .12), .05, R=Rb); [box(b, 'caulk', (x, .635, -1.838), (.008, .40, .004), R=Rb) for x in (-.31, .31)]
    # dashboard, wheel, dials, the screen
    ds = lambda y, z: [(x * (GX(z) - SIDE - .015), y - .03 * abs(x) ** 3, z - .10 * abs(x) ** 2) for x in np.linspace(-1, 1, 15)]; sheet(b, 'lining', [ds(.90, 1.0), ds(.895, .88), ds(.86, .78)], (0, 1, 0), 40); sheet(b, 'mat', [ds(.86, .78), ds(.835, .745), ds(.70, .70), ds(.60, .74)], (0, 0, -1), 40); sheet(b, 'lining', [ds(.60, .74), ds(.58, .80), ds(.08, .98)], (0, 0, -1), 40)
    sheet(b, 'teak', [[(x, y, z - .10 * abs(x / .95) ** 2 - .008) for x in np.linspace(-.80, .80, 12)] for y, z in ((.80, .738), (.72, .712))], (0, 0, -1), 60)
    Rw = rot('x', -28); W0 = V(-.50, .665, .60); an = np.linspace(0, 2 * math.pi, 28, endpoint=False); tube(b, 'trim', [W0 + Rw @ V(math.cos(a) * .185, math.sin(a) * .185, 0) for a in an], .0135, 8, closed=True)
    for a in (90, 210, 330): r = math.radians(a); tube(b, 'chrome', [W0 + Rw @ V(0, 0, .03), W0 + Rw @ V(math.cos(r) * .09, math.sin(r) * .09, .018), W0 + Rw @ V(math.cos(r) * .18, math.sin(r) * .18, 0)], .008, 6)
    lathe(b, 'chrome', [(.05, 0), (.045, .03), (-.005, .035), (-.012, .0)], 12, 40, axis='z', R=Rw, at=W0); tube(b, 'trim', [W0 + Rw @ V(0, 0, .04), W0 + V(0, .03, .16)], .025, 8)
    for x, y, r in ((-.62, .765, .036), (-.50, .775, .045), (-.38, .765, .036), (-.26, .755, .026)): Rd = rot('x', -20); lathe(b, 'chrome', [(0, r), (-.012, r), (-.012, r - .006)], 18, 40, axis='z', R=Rd, at=(x, y, .715 - .1 * (x / .95) ** 2)); lathe(b, 'sign', [(-.009, 0), (-.0085, r - .006)], 18, 40, axis='z', R=Rd, at=(x, y, .715 - .1 * (x / .95) ** 2))
    box(b, 'chrome', (-.90, .62, .44), (.03, .06, .06), .01); tube(b, 'chrome', [(-.90, .64, .44), (-.90, .80, .50)], .010, 6); lathe(b, 'trim', [(-.02, .012), (0, .022), (.03, .012)], 10, 50, axis='y', at=(-.90, .81, .505))
    B0 = [(0, .925, 1.13), (.45, .915, 1.07), (.80, .87, .86), (.965, .80, .48), (1.03, .715, -.02)]; B1 = [(0, 1.27, .86), (.44, 1.262, .80), (.76, 1.21, .60), (.92, 1.09, .28), (1.00, .80, -.10)]; n = 25; c0, c1 = curve(B0, n), curve(B1, n)
    for sg in (1, -1):
        m = (sg, 1, 1); sheet(b, 'glass', [c0 * m, c1 * m], (0, .3, 1), 60); sheet(b, 'glass', [c0 * m - (0, .001, .004), c1 * m - (0, .001, .004)], (0, -.3, -1), 60); tube(b, 'chrome', c1 * m, .011, 7); tube(b, 'trim', c0 * m, .014, 6)
        for i in (0, 12): tube(b, 'chrome', [c0[i] * m, c1[i] * m], .009 if i else .011, 6)
        lathe(b, 'chrome', [(0, .05), (.006, .05), (.008, .036)], 14, 40, axis='y', at=(sg * .86, FL + .0, -1.0)); box(b, 'chrome', (sg * (GX(-.9) - SIDE - .0), .46, -.75), (.012, .03, .22), .005)
    b.merge(half(h)); b.merge(Mesh())
    # further away
    l = Mesh(); q = Mesh(); g = np.array(hull(q, 14)); tube(q, 'trim', g, .026, 4); zz = np.linspace(-2.95, WIN, 7); sheet(q, 'hull', [[(GX(z), GY(z), z) for z in zz], [(GX(z) - SIDE, GY(z) + .03, z) for z in zz]], (0, 1, 0)); sheet(q, 'lining', [[(GX(z) - SIDE, GY(z) + .03, z) for z in zz], [(GX(z) - SIDE - .05, FL, z) for z in zz]], (-1, 0, 0)); zf = np.linspace(WIN - .06, 3.4, 7); sheet(q, 'hull', [[(GX(z) * f, cr_(GX(z) * f, z), z) for z in zf] for f in (1, .5, 0)], (0, 1, 0)); h = q; h.soup('hull', ring, [(0, 1, 2, 3, 4, 5, 6)], 20)
    if h.parts['hull'][-1][1][0][2] > 0: h.parts['hull'].pop(); h.soup('hull', ring, [(0, 6, 5, 4, 3, 2, 1)], 20)
    l.merge(half(h)); sheet(l, 'teak', [[(x, FL, z) for z in (BACK, 1.0)] for x in (-.95, .95)], (0, 1, 0)); box(l, 'cushion', (0, .5, -2.42), (1.74, .42, .8), faces=('+y', '+z')); box(l, 'cushion', (0, .28, -1.54), (1.86, .32, .58), faces=('+y', '+z')); box(l, 'cushion', (0, .62, -1.90), (1.86, .44, .12), R=Rb); box(l, 'lining', (0, .60, .86), (1.8, .56, .24)); box(l, 'teak', (0, .07, -3.30), (1.9, .07, .5))
    for x in (-.5, .5): box(l, 'cushion', (x, .36, .02), (.48, .2, .46)); box(l, 'cushion', (x, .66, -.22), (.48, .54, .12), R=rot('x', -9))
    for sg in (1, -1): sheet(l, 'glass', [c0[::6] * (sg, 1, 1), c1[::6] * (sg, 1, 1)], (0, .3, 1)); tube(l, 'chrome', c1[::6] * (sg, 1, 1), .011, 4); box(l, 'light_tail', (sg * .80, .47, -3.055), (.10, .05, .012))
    lid = Mesh(); zl = np.linspace(-2.76, WIN, 14); sheet(lid, 'trim', [[(sg * (GX(z) - SIDE), min(GY(z) - .06, .52), z) for z in zl] for sg in (-1, 1)], (0, 1, 0), 60)
    sc = Scene(); sc.mesh('body', b); sc.mesh('lod1', l); sc.mesh('lid', lid); sc.empty('seat_driver', (-.50, .50, .02)); sc.empty('seat_passenger', (.50, .50, .02)); sc.empty('seat_RR', (-.62, .47, -1.53)); sc.empty('seat_RL', (.62, .47, -1.53)); sc.empty('seat_TR', (0, .47, -1.53)); sc.empty('door_driver', (-1.5, 0, 0)); sc.empty('platform', (0, .11, -3.3)); print('body', b.tris(), 'lod', l.tris()); export(sc, 'motorboat.glb')

# ------------------------------------------------------------------ water scooter
def jetski():
    ky = spl([(0, -.30), (.45, -.31), (.68, -.24), (.86, -.02), (1, .34)], 'p'); cx = spl([(0, .46), (.3, .48), (.55, .46), (.75, .33), (.9, .15), (1, .01)], 'p'); cy = spl([(0, -.06), (.5, -.05), (.75, .06), (.9, .20), (1, .36)], 'p'); gx = spl([(0, .52), (.2, .57), (.55, .56), (.74, .44), (.9, .23), (1, .02)], 'p'); gy = spl([(0, .15), (.5, .16), (.75, .26), (1, .44)], 'p'); z = lambda t, e: -1.50 + (3.0 + e) * t
    def hull(m, n):
        T = np.r_[np.linspace(0, .6, n // 2, endpoint=False), .6 + .4 * np.linspace(0, 1, n - n // 2) ** .85]; K = [(0, ky(t), z(t, 0)) for t in T]; M = [(cx(t) * .5, (ky(t) + cy(t)) / 2 - .008, z(t, .04)) for t in T]; C = [(cx(t), cy(t), z(t, .08)) for t in T]; top = lambda f: [(cx(t) + (gx(t) - cx(t)) * f, cy(t) + (gy(t) - cy(t)) * f, z(t, .08 + .08 * f)) for t in T]
        sheet(m, 'hull', [K, M, C], (0, -1, 0), 24); sheet(m, 'hull', [top(0), top(.35)], (1, 0, 0), 30); sheet(m, 'paint', [top(.35), top(.7), top(1)], (1, 0, 0), 30); return top(1), T
    b, h = Mesh(), Mesh(); G, T = hull(h, 34); G = np.array(G); tube(h, 'trim', G, .022, 7)
    zz = lambda t: z(t, .16); GX = lambda q: float(gx((q + 1.5) / 3.16)); GY = lambda q: float(gy((q + 1.5) / 3.16))
    # the body between your knees: half width and height along the boat, on a deck with room for the feet
    bw = spl([(-1.44, .30), (-1.25, .33), (-.9, .23), (-.3, .185), (.15, .19), (.42, .27), (.75, .35), (1.05, .33), (1.35, .20), (1.56, .05)], 'p'); by = spl([(-1.44, .34), (-1.25, .50), (-.9, .66), (-.3, .64), (.15, .68), (.42, .86), (.62, .84), (.95, .68), (1.3, .53), (1.56, .45)], 'p'); wy = lambda q: .17 if q < .5 else .17 + (GY(q) - .16) * min(1, (q - .5) / .4)
    def body(m, n):
        Z = np.linspace(-1.44, 1.56, n); f = np.linspace(0, 90, 9 if n > 20 else 5); w = lambda q, a: bw(q) * math.cos(math.radians(a)) ** .62; y = lambda q, a: wy(q) + (by(q) - wy(q)) * math.sin(math.radians(a)) ** .62; R = [[(w(q, a), y(q, a), q) for q in Z] for a in f]; k = 3 if n > 20 else 2
        sheet(m, 'hull', R[:k + 1], (1, .3, 0), 50); sheet(m, 'paint', R[k:], (.3, 1, 0), 50); sheet(m, 'mat', [[(GX(q) - .012, GY(q) + .012, q) for q in Z], [(max(bw(q) + .02, GX(q) - .10), GY(q) + .015, q) for q in Z], [(max(bw(q), min(GX(q) - .13, bw(q) + .12)), wy(q), q) for q in Z], [(bw(q) - .01, wy(q) + .004, q) for q in Z]], (0, 1, 0), 40); e = [(w(-1.44, a), y(-1.44, a), -1.44) for a in f] + [(0, .17, -1.44)]; m.soup('hull', e, [tuple(range(len(e)))], 20)
        if m.parts['hull'][-1][1][0][2] > 0: m.parts['hull'].pop(); m.soup('hull', e, [tuple(range(len(e)))[::-1]], 20)
        e = [(0, ky(0), -1.5), (cx(0), cy(0), -1.5), (gx(0), gy(0), -1.5), (gx(0) - .03, gy(0) + .012, -1.44), (0, .17, -1.44)]; m.soup('bottom', e, [(0, 1, 2, 3, 4)], 20)
        if m.parts['bottom'][-1][1][0][2] > 0: m.parts['bottom'].pop(); m.soup('bottom', e, [(4, 3, 2, 1, 0)], 20)
    body(h, 44)
    for i in range(9): q = -.85 + i * .115; box(h, 'trim', (bw(q) + (GX(q) - .1 - bw(q)) / 2, .178, q), (max(.05, GX(q) - .15 - bw(q)), .008, .03))
    for a, c in (((.60, .92), .0), ): sheet(h, 'trim', [[(bw(q) * k + .004, wy(q) + (by(q) - wy(q)) * s + .003, q) for q in np.linspace(*a, 8)] for k, s in ((.985, .22), (.93, .42))], (1, .3, 0), 50)
    b.merge(half(h))
    # saddle in two steps
    sy = spl([(.30, .74), (.18, .775), (-.25, .79), (-.42, .815), (-.55, .865), (-.95, .87), (-1.10, .83)], 'p'); sw = spl([(.30, .13), (.1, .15), (-.3, .19), (-.6, .185), (-.95, .20), (-1.10, .17)], 'p'); Z = np.linspace(.30, -1.10, 24); loft(b, 'mat', [[(x * sw(q) / .2, sy(q) - .085 + y, q) for x, y in rrect(.40, .20, .075, 4)] for q in Z], 50); loft(b, 'seat', [[(x * sw(q) / .2, sy(q) + .006 + y, q) for x, y in rrect(.25, .05, .022, 3)] for q in Z[2:-2]], 50); [box(b, 'paint', (0, sy(q) + .030, q), (.26 * sw(q) / .2, .006, .018), .002) for q in (.10, -.44, -.62)]
    # bars, dials, a small screen, mirrors
    S0 = V(0, .90, .42); loft(b, 'mat', [[(x * k, y0, .42 + zq + d * k) for x, d in rrect(.22, .24, .07, 3)] for y0, k, zq in ((.80, 1.25, .02), (.90, 1.0, 0), (.965, .8, -.02), (.985, .55, -.03))], 50); box(b, 'sign', (0, .984, .37), (.10, .006, .07), .002, R=rot('x', -24)); box(b, 'trim', (0, .976, .372), (.135, .02, .10), .008, R=rot('x', -24))
    R = [[(x * k, y + .10 * (1 - (x / .24) ** 2) * u, .56 + .16 * (1 - (x / .26) ** 2) - .13 * u) for x in np.linspace(-.24, .24, 11)] for y, k, u in ((.80, 1, 0), (.91, .92, .5), (1.02, .74, 1))]; sheet(b, 'trim', R, (0, .3, 1), 60); sheet(b, 'trim', [[(x, y, q - .006) for x, y, q in r] for r in R], (0, -.3, -1), 60)
    for sg in (1, -1):
        tube(b, 'chrome', [(0, .945, .40), (sg * .10, .955, .40), (sg * .20, .99, .36), (sg * .40, 1.0, .27)], .0125, 8); g0, g1 = V(sg * .26, .995, .332), V(sg * .40, 1.0, .27); tube(b, 'trim', [g0, g0 + (g1 - g0) * .06, g0 + (g1 - g0) * .5, g1], (.021, .018, .0185, .021), 9); tube(b, 'trim', [(sg * .23, .985, .37), (sg * .27, .985, .40), (sg * .35, .99, .345)], .006, 5)
        tube(b, 'trim', [(sg * .22, .84, .66), (sg * .33, .94, .62)], .010, 6); box(b, 'paint', (sg * .36, .97, .61), (.12, .07, .045), .02, R=rot('y', sg * -12), n=2); box(b, 'chrome', (sg * .355, .97, .586), (.10, .052, .006), .003, R=rot('y', sg * -12)); box(b, 'light_red' if sg > 0 else 'light_green', (sg * .13, .53, 1.43), (.05, .022, .06), .008)
    tube(b, 'chrome', curve([(.15, .80, -1.05), (.16, .86, -1.20), (0, .87, -1.25), (-.16, .86, -1.20), (-.15, .80, -1.05)], 16), .012, 7); lathe(b, 'trim', [(-1.62, .06), (-1.62, .085), (-1.50, .10), (-1.44, .10)], 16, 40, axis='z', at=(0, -.12, 0)); box(b, 'mat', (0, .163, -1.42), (.80, .02, .20), .006); tube(b, 'chrome', [(-.18, -.03, -1.53), (-.18, -.16, -1.58), (.18, -.16, -1.58), (.18, -.03, -1.53)], .010, 6); box(b, 'light_tail', (0, .30, -1.448), (.16, .03, .010), .003); box(b, 'hull', (0, .39, 1.60), (.10, .04, .05), .014)
    l, q = Mesh(), Mesh(); g, _ = hull(q, 12); tube(q, 'trim', g, .022, 4); body(q, 12); l.merge(half(q)); loft(l, 'mat', [[(x * sw(k) / .2, sy(k) - .085 + y, k) for x, y in rrect(.40, .20, .075, 1)] for k in Z[::5]], 50); box(l, 'mat', (0, .90, .42), (.22, .18, .22)); sheet(l, 'trim', [r[::2] for r in R[::2]], (0, .3, 1))
    for sg in (1, -1): tube(l, 'trim', [(0, .945, .40), (sg * .20, .99, .36), (sg * .40, 1.0, .27)], .015, 4); box(l, 'paint', (sg * .36, .97, .61), (.12, .07, .045))
    sc = Scene(); sc.mesh('body', b); sc.mesh('lod1', l); [sc.empty(n, p) for n, p in dict(seat_driver=(0, .76, -.18), seat_passenger=(0, .82, -.68), steer=(0, .93, .41), grip_L=(.33, .998, .30), grip_R=(-.33, .998, .30), peg_L=(.31, .12, .12), peg_R=(-.31, .12, .12), peg2_L=(.33, .12, -.42), peg2_R=(-.33, .12, -.42), door_driver=(1, 0, 0), platform=(0, .17, -1.42)).items()]; print('body', b.tris(), 'lod', l.tris()); export(sc, 'jetski.glb')
if __name__ == '__main__': [globals()[n]() for n in (sys.argv[1:] or ['motorboat', 'jetski']) if n in ('motorboat', 'jetski')]
