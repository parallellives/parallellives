"""The ferry between Calder Pier and Tansy Island: a fast catamaran, 30 m long and 8 m wide. Height 0 is the water, +Z the bow, +X the left side, where people come aboard.
Where the decks, walls, seats and stairs are is written a second time in src/play/ferry.js, for walking about on her: change both.
usage: ferry.py (Blender's Python, see boats.py)"""
from boats import *
vlib.PREVIEW.update(floor=((.16, .19, .24), 0, .9, 1)); vlib.ORDER[:] = list(vlib.PREVIEW)
D1, D2, BM = 2.10, 4.80, 4.0; CAB = (-5.8, 10.0); GATE = -9.5
# letters made of strokes, on a field 4 wide and 6 high
FONT = dict(M=[[(0, 0), (0, 6), (2, 2.6), (4, 6), (4, 0)]], A=[[(0, 0), (2, 6), (4, 0)], [(.75, 2.1), (3.25, 2.1)]], R=[[(0, 0), (0, 6), (2.6, 6), (3.7, 5.2), (3.7, 4), (2.6, 3.1), (0, 3.1)], [(2.2, 3.1), (4, 0)]], I=[[(0, 0), (0, 6)]], G=[[(3.9, 4.9), (3, 6), (1, 6), (0, 4.8), (0, 1.2), (1, 0), (3, 0), (4, 1.1), (4, 2.8), (2.3, 2.8)]], O=[[(1, 0), (0, 1.2), (0, 4.8), (1, 6), (3, 6), (4, 4.8), (4, 1.2), (3, 0), (1, 0)]], L=[[(0, 6), (0, 0), (3.6, 0)]], D=[[(0, 0), (0, 6), (2.4, 6), (4, 4.6), (4, 1.4), (2.4, 0), (0, 0)]], S=[[(3.9, 4.8), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3.1), (3, 2.9), (4, 2), (4, 1.1), (3, 0), (1, 0), (0, 1.2)]], P=[[(0, 0), (0, 6), (2.7, 6), (3.8, 5.2), (3.8, 3.7), (2.7, 2.8), (0, 2.8)]], H=[[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]], E=[[(3.7, 0), (0, 0), (0, 6), (3.7, 6)], [(0, 3.1), (3.2, 3.1)]])
def words(m, mat, t, at, u, n, h, w=.8):
    """text along u, standing up, on a wall that faces n; h: height of the letters"""
    k = h / 6; u, n, at = V(*u), V(*n), V(*at); x = 0; up = V(0, 1, 0)
    for c in t:
        if c == ' ': x += 3; continue
        for l in FONT[c]:
            g = LineString(l).buffer(w / 2, cap_style='square', join_style='mitre', mitre_limit=2); flat_poly(m, mat, g, lambda uv, x=x: at + np.outer((uv[:, 0] + x) * k, u) + np.outer(uv[:, 1] * k, up), n)
        x += (0 if c == 'I' else 4) + 1.7
    return (x - 1.7) * k
def rail(m, pts, y, h=1.05, step=1.5, lines=3, r=.018, n=6):
    P = [V(p[0], y, p[1]) for p in pts]; tube(m, 'white', [p + V(0, h, 0) for p in P], .026, n)
    for k in range(1, lines): tube(m, 'white', [p + V(0, h * k / lines, 0) for p in P], .012, 5)
    for a, b in zip(P, P[1:]):
        k = max(1, round(np.linalg.norm(b - a) / step))
        for i in range(k + (1 if b is P[-1] else 0)): p = a + (b - a) * i / k; tube(m, 'white', [p, p + V(0, h, 0)], r, n)
def slab(m, mat, poly, y0, y1, top=None, under=None, side=None):
    """a plate with this outline (x, z)"""
    p = Polygon(poly); f = lambda y: (lambda uv: np.stack([uv[:, 0], np.full(len(uv), y), uv[:, 1]], -1))
    if top: flat_poly(m, top, p, f(y1), (0, 1, 0))
    if under: flat_poly(m, under, p, f(y0), (0, -1, 0))
    c = np.array(p.exterior.coords)[:-1]; ccw = p.exterior.is_ccw
    for a, b in zip(c, np.roll(c, -1, 0)):
        d = b - a; o = (d[1], 0, -d[0]) if ccw else (-d[1], 0, d[0]); sheet(m, side or mat, [[(a[0], y0, a[1]), (b[0], y0, b[1])], [(a[0], y1, a[1]), (b[0], y1, b[1])]], o, 20)
def bench(m, x0, x1, z, y, face=1, mat='teak', back=True):
    for q in (0, .15, .30): box(m, mat, ((x0 + x1) / 2, y + .45, z + face * (q - .10)), (x1 - x0, .032, .125), .006)
    if back:
        for h in (.62, .78): box(m, mat, ((x0 + x1) / 2, y + h, z - face * (.20 + (h - .62) * .25)), (x1 - x0, .11, .028), .006)
    for x in np.linspace(x0 + .25, x1 - .25, max(2, round((x1 - x0) / 1.4))): box(m, 'steel', (x, y + .22, z + face * .05), (.05, .43, .34)); box(m, 'steel', (x, y + .64, z - face * .235), (.05, .46, .04))
def hulls(m, n):
    """two slender hulls, sharp at the bow"""
    for sg in (1, -1):
        Z = np.r_[np.linspace(-14.6, 6, n // 2, endpoint=False), np.linspace(6, 15, n - n // 2)]; w = spl([(-14.6, .92), (0, 1.0), (7, .92), (11, .62), (13.6, .28), (15, .03)], 'p'); k = spl([(-14.6, -.55), (-10, -.95), (0, -1.15), (9, -1.12), (13, -.95), (15, -.70)], 'p'); C = sg * 2.95
        def row(y, f): return [(C + s * w(z) * f, y if not callable(y) else y(z), z) for z in Z for s in (1,)]
        for s in (1, -1):
            q = lambda y, f: [(C + s * w(z) * f, y(z) if callable(y) else y, z - (0 if z < 14 else .10 * (y(z) if callable(y) else y) * 0)) for z in Z]
            sheet(m, 'bottom', [q(k, .02), q(lambda z: k(z) * .82, .55), q(lambda z: k(z) * .45, .92), q(.12, 1.0)], (s * .5, -1, 0), 30); sheet(m, 'white', [q(.12, 1.0), q(.24, 1.01)], (s, 0, 0), 30); sheet(m, 'paint', [q(.24, 1.01), q(.8, 1.03), q(1.36, 1.05)], (s, 0, 0), 30)
        e = [(C + s * w(-14.6) * f, y, -14.6) for s, f, y in ((1, 1.05, 1.36), (1, 1.0, .12), (1, .92, -.25), (1, .55, -.45), (-1, .55, -.45), (-1, .92, -.25), (-1, 1.0, .12), (-1, 1.05, 1.36))]; m.soup('paint', e, [tuple(range(8))], 20)
        if m.parts['paint'][-1][1][0][2] > 0: m.parts['paint'].pop(); m.soup('paint', e, [tuple(range(8))[::-1]], 20)
DECK = [(-4, -14.4), (4, -14.4), (4, 9.6), (3.55, 12.2), (2.5, 13.7), (0, 14.2), (-2.5, 13.7), (-3.55, 12.2), (-4, 9.6)]
UPPER = [(-2.25, -12.6), (4, -12.6), (4, 8.9), (3.4, 9.7), (-3.4, 9.7), (-4, 8.9), (-4, -8.0), (-2.25, -8.0)]
def wall(m, a, b, y0, y1, n, panes, sill, head, glass='glass', inner='lining', post=.07, thick=.10, frame='trim'):
    """a wall from a to b (x, z) with a band of windows; n: outwards; panes: how many"""
    A, B = V(a[0], 0, a[1]), V(b[0], 0, b[1]); u = B - A; L = np.linalg.norm(u); u = u / L; N = V(n[0], 0, n[1]); at = lambda s, y, o: A + u * s + V(0, y, 0) + N * o
    for o, mat, nn in ((0, 'white', N), (-thick, inner, -N)):
        for s0, s1, h0, h1 in [(0, L, y0, sill), (0, L, head, y1)] + [(L * i / panes - (post if i else 0), L * i / panes + (post if i < panes else 0), sill, head) for i in range(panes + 1)]: sheet(m, mat, [[at(s0, h0, o), at(s1, h0, o)], [at(s0, h1, o), at(s1, h1, o)]], nn, 20)
    for i in range(panes):
        s0, s1 = L * i / panes + post, L * (i + 1) / panes - post; sheet(m, glass, [[at(s0, sill, -.045), at(s1, sill, -.045)], [at(s0, head, -.045), at(s1, head, -.045)]], N, 20)
        for (p, q) in (((s0, sill), (s1, sill)), ((s1, sill), (s1, head)), ((s1, head), (s0, head)), ((s0, head), (s0, sill))): sheet(m, frame, [[at(p[0], p[1], 0), at(q[0], q[1], 0)], [at(p[0], p[1], -thick), at(q[0], q[1], -thick)]], V(0, 0, 0) + (at(L * (i + .5) / panes, (sill + head) / 2, 0) - at((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0)), 20)
def ferry():
    b = Mesh(); hulls(b, 40)
    # the deck that joins them: its edge, the tunnel between the hulls, the floor
    slab(b, 'white', DECK, 1.36, D1, None, 'bottom'); d_ = Polygon(DECK).buffer(-.04); cab = Polygon([(-3.9, CAB[0]), (3.9, CAB[0]), (3.9, CAB[1] - .4), (3.3, CAB[1]), (-3.3, CAB[1]), (-3.9, CAB[1] - .4)]); f = lambda y: (lambda uv: np.stack([uv[:, 0], np.full(len(uv), y), uv[:, 1]], -1)); up = (0, 1, 0)
    flat_poly(b, 'white', Polygon(DECK).difference(Polygon(DECK).buffer(-.16)), f(D1), up); flat_poly(b, 'deck', Polygon(DECK).buffer(-.16).difference(cab), f(D1 + .002), up); flat_poly(b, 'floor', cab, f(D1 + .004), up); [tube(b, 'trim', [(x, 1.62, z) for x, z in L], .07, 7) for L in ([(4.02, -14.3), (4.02, 9.5), (3.58, 12.15), (2.5, 13.72), (0, 14.22), (-2.5, 13.72), (-3.58, 12.15), (-4.02, 9.5), (-4.02, -14.3)],)]
    for z in (-13, -6, 1, 7): [lathe(b, 'trim', [(-.42, .02), (-.36, .15), (.36, .15), (.42, .02)], 10, 40, axis='y', at=(4.17, 1.15, z))]
    # the cabin
    Y0, Y1, S0, H0 = D1, D2 - .14, 2.98, 4.16; wall(b, (3.9, CAB[0]), (3.9, CAB[1] - .4), Y0, Y1, (1, 0), 9, S0, H0); wall(b, (-3.9, CAB[0]), (-3.9, CAB[1] - .4), Y0, Y1, (-1, 0), 9, S0, H0); wall(b, (-3.3, CAB[1]), (3.3, CAB[1]), Y0, Y1, (0, 1), 4, S0, H0); q = .5547; [wall(b, (sg * 3.9, CAB[1] - .4), (sg * 3.3, CAB[1]), Y0, Y1, (sg * q, .832), 1, S0, H0) for sg in (1, -1)]
    for sg in (1, -1): wall(b, (sg * 1.0, CAB[0]), (sg * 3.9, CAB[0]), Y0, Y1, (0, -1), 2, S0, H0); box(b, 'steel', (sg * .97, (Y0 + 2.22 + Y0) / 2, CAB[0] + .05), (.06, 2.22, .14)); box(b, 'glass', (sg * 1.35, Y0 + 1.1, CAB[0] + .16), (.70, 2.15, .03))
    sheet(b, 'white', [[(-1, Y0 + 2.22, CAB[0]), (1, Y0 + 2.22, CAB[0])], [(-1, Y1, CAB[0]), (1, Y1, CAB[0])]], (0, 0, -1)); sheet(b, 'lining', [[(-1, Y0 + 2.22, CAB[0] + .1), (1, Y0 + 2.22, CAB[0] + .1)], [(-1, Y1, CAB[0] + .1), (1, Y1, CAB[0] + .1)]], (0, 0, 1)); box(b, 'steel', (0, Y0 + 2.22, CAB[0] + .05), (2.0, .06, .14))
    sheet(b, 'paint', [[(x, y, z) for x, z in ((3.915, CAB[0]), (3.915, CAB[1] - .39))] for y in (4.28, 4.50)], (1, 0, 0)); sheet(b, 'paint', [[(-x, y, z) for x, z in ((3.915, CAB[0]), (3.915, CAB[1] - .39))] for y in (4.28, 4.50)], (-1, 0, 0))
    # upper deck: a slab with the opening for the stairs
    slab(b, 'white', UPPER, Y1, D2, None, 'white'); u = Polygon(UPPER); flat_poly(b, 'white', u.difference(u.buffer(-.14)), f(D2), up); flat_poly(b, 'deck', u.buffer(-.14), f(D2 + .002), up)
    for x, z in ((3.7, -12.3), (.4, -12.3), (3.7, -7.0), (-2.05, -12.3)): tube(b, 'white', [(x, D1, z), (x, Y1, z)], .055, 10)
    # lights in the ceilings
    for z in (-4, -1, 2, 5, 8): [box(b, 'light_room', (x, Y1 - .012, z), (.16, .02, 1.2)) for x in (-1.75, 1.75)]
    for z in (-10.8, -7.6): box(b, 'light_room', (1.6, Y1 - .012, z), (.9, .02, .16))
    # stairs on the right hand side of the aft deck: from z -12.4 up to -8.0
    n = 13
    for i in range(n): y = D1 + (D2 - D1) * (i + 1) / n; z = -12.2 + 4.2 * (i + .5) / n; box(b, 'deck', (-3.05, y - .02, z), (1.02, .04, .34)); box(b, 'light_room' if i in (0, 12) else 'steel', (-3.05, y - .035, z - .165), (1.02, .045, .012))
    for x in (-3.58, -2.52): R = [(x, D1 + .02, -12.35), (x, D2 - .05, -7.95)]; sheet(b, 'white', [[V(*R[0]) + V(0, -.02, 0), V(*R[1]) + V(0, -.25, 0)], [V(*R[0]) + V(0, .26, 0), V(*R[1]) + V(0, .06, 0)]], (1, 0, 0)); sheet(b, 'white', [[V(*R[0]) + V(0, -.02, 0), V(*R[1]) + V(0, -.25, 0)], [V(*R[0]) + V(0, .26, 0), V(*R[1]) + V(0, .06, 0)]], (-1, 0, 0)); tube(b, 'steel', [(x, D1, -12.4), (x, D1 + 1.0, -12.4), (x, D2 + 1.0, -8.05), (x, D2, -8.05)], .022, 7); [tube(b, 'steel', [(x, D1 + 2.7 * t, -12.4 + 4.35 * t), (x, D1 + 2.7 * t + 1.0, -12.4 + 4.35 * t)], .013, 5) for t in (.2, .4, .6, .8)]
    # rails: main deck aft with the gate, foredeck, upper deck
    rail(b, [(3.86, CAB[0]), (3.86, GATE + .92)], D1); rail(b, [(3.86, GATE - .92), (3.86, -14.25), (-3.86, -14.25), (-3.86, CAB[0])], D1); rail(b, [(3.86, 9.55), (3.42, 12.12), (2.42, 13.55), (0, 14.05), (-2.42, 13.55), (-3.42, 12.12), (-3.86, 9.55)], D1)
    rail(b, [(-2.32, -8.05), (-2.32, -12.46), (3.86, -12.46), (3.86, 3.1), (2.6, 3.1)], D2); rail(b, [(-3.86, -8.05), (-3.86, 3.1), (-2.6, 3.1)], D2); rail(b, [(3.86, 3.1), (3.86, 8.8), (3.35, 9.56), (-3.35, 9.56), (-3.86, 8.8), (-3.86, 3.1)], D2, .55, 1.9, 2)
    # wheelhouse
    W0, W1 = D2, 7.0; wall(b, (2.55, 3.2), (2.55, 7.4), W0, W1, (1, 0), 3, 5.7, 6.72); wall(b, (-2.55, 3.2), (-2.55, 7.4), W0, W1, (-1, 0), 3, 5.7, 6.72); wall(b, (-1.75, 8.3), (1.75, 8.3), W0, W1, (0, 1), 3, 5.6, 6.72); [wall(b, (sg * 2.55, 7.4), (sg * 1.75, 8.3), W0, W1, (sg * .747, .664), 1, 5.6, 6.72) for sg in (1, -1)]; wall(b, (-2.55, 3.2), (2.55, 3.2), W0, W1, (0, -1), 4, 5.9, 6.72)
    box(b, 'trim', (1.5, D2 + 1.0, 3.17), (.78, 1.96, .03), .01); box(b, 'chrome', (1.2, D2 + 1.0, 3.14), (.03, .14, .05)); roof = [(-2.75, 2.7), (2.75, 2.7), (2.8, 7.6), (1.9, 8.75), (-1.9, 8.75), (-2.8, 7.6)]; slab(b, 'white', roof, W1, W1 + .16, 'white', 'white'); box(b, 'lining', (0, 5.35, 7.45), (3.3, .75, .75), .04); [box(b, 'sign', (x, 5.80, 7.36), (.55, .28, .02), R=rot('x', 28)) for x in (-1, 0, 1)]; box(b, 'cushion', (-.5, 5.35, 6.2), (.55, .12, .5), .04); box(b, 'cushion', (-.5, 5.75, 5.95), (.55, .75, .10), .04); lathe(b, 'trim', [(4.8, .22), (4.84, .06), (5.3, .05)], 10, axis='y', at=(-.5, 0, 6.2)); tube(b, 'trim', [(-.5 + .19 * math.cos(a), 5.78 + .19 * math.sin(a) * .9, 6.98 - .19 * math.sin(a) * .35) for a in np.linspace(0, 6.283, 17)[:-1]], .014, 6, closed=True)
    # mast: radar, lamps, aerials; horn; flag
    for sg in (1, -1): tube(b, 'white', [(sg * .7, W1 + .1, 3.4), (sg * .25, 9.0, 3.0)], .05, 8)
    tube(b, 'white', [(0, 8.4, 3.1), (0, 10.3, 2.8)], .04, 8); box(b, 'white', (0, 9.0, 3.05), (1.0, .06, .3)); box(b, 'white', (0, 9.22, 3.1), (1.7, .11, .16), .03); lathe(b, 'white', [(9.02, .10), (9.18, .10)], 12, axis='y', at=(0, 0, 3.1)); [lathe(b, mt, [(0, .05), (.09, .06), (.13, .02)], 10, axis='y', at=p) for mt, p in (('light_head', (0, 10.3, 2.8)), ('light_red', (2.62, W1 + .16, 7.5)), ('light_green', (-2.62, W1 + .16, 7.5)))]; [tube(b, 'trim', [(x, W1 + .15, z), (x, W1 + 2.6, z - .3)], .010, 5) for x, z in ((2.2, 3.1), (-2.2, 3.1), (-1.9, 3.2))]; [lathe(b, 'chrome', [(8.3, .03), (8.65, .04), (8.8, .10)], 12, axis='z', at=(x, W1 + .28, 0)) for x in (-.9, -.7)]
    tube(b, 'white', [(0, D1, -14.2), (0, 5.4, -14.9)], .022, 7); fl = [[(0, 5.3 - .75 * v - .10 * u, -14.88 - 1.1 * u + .05 * v), ] for u in (0, 1) for v in (0, 1)]; F = [[(.05 * math.sin(u * 7), 5.25 - .72 * v - .14 * u, -14.88 - 1.15 * u) for u in np.linspace(0, 1, 7)] for v in (0, .5, 1)]; [sheet(b, mt, R_, (sd, 0, 0), 60) for sd in (1, -1) for mt, R_ in (('paint', F[:2]), ('orange', F[1:]))]
    # seats in the cabin: rows of two, four and two, facing forward
    def seat(m, x, z): box(m, 'cushion', (x, D1 + .42, z), (.49, .10, .46), .03); box(m, 'paint', (x, D1 + .78, z - .27), (.49, .66, .09), .03, R=rot('x', -10)); box(m, 'cushion', (x, D1 + .76, z - .215), (.42, .50, .04), .015, R=rot('x', -10))
    for r in range(6):
        z = 7.9 - r * 1.05
        for x in (-3.42, -2.88, -.81, -.27, .27, .81, 2.88, 3.42): seat(b, x, z)
        for x, w in ((-3.15, .9), (0, 1.9), (3.15, .9)): box(b, 'steel', (x, D1 + .20, z), (w, .06, .10)); [box(b, 'steel', (x + s * w * .32, D1 + .10, z), (.05, .20, .34)) for s in (1, -1)]
    # the counter where the fare is paid and tea is sold, tables across from it
    box(b, 'white', (2.55, D1 + .50, -1.35), (2.3, 1.0, .55), .02); box(b, 'teak', (2.5, D1 + 1.02, -1.38), (2.5, .05, .72), .015); box(b, 'paint', (2.55, D1 + .5, -1.64), (2.2, .5, .012)); box(b, 'white', (3.62, D1 + .55, -.1), (.42, 1.1, 1.9), .02); box(b, 'trim', (3.6, D1 + 1.3, .15), (.34, .42, .46), .03); box(b, 'chrome', (3.42, D1 + 1.27, .15), (.02, .26, .36)); box(b, 'sign', (3.60, D1 + 1.75, -.5), (.02, .42, .7)); [lathe(b, 'white', [(0, .028), (.08, .036), (.081, .0)], 10, axis='y', at=(x, D1 + 1.045, -1.5)) for x in (1.7, 1.82, 1.94)]; box(b, 'mat', (2.9, D1 + 1.14, -1.35), (.34, .20, .26), .02)
    for z in (-3.9, -1.4): box(b, 'teak', (-3.0, D1 + .73, z), (1.55, .045, .70), .02); tube(b, 'steel', [(-3.0, D1, z), (-3.0, D1 + .72, z)], .04, 8); [box(b, 'cushion', (-3.0, D1 + .42, z + s * .78), (1.6, .10, .44), .03) or box(b, 'paint', (-3.0, D1 + .74, z + s * 1.02), (1.6, .62, .08), .03) for s in (1, -1)]; [box(b, 'steel', (x, D1 + .19, z + s * .82), (.05, .38, .36)) for x in (-3.6, -2.4) for s in (1, -1)]
    # benches in the open air; things of a ship
    bench(b, -2.0, 3.2, -13.7, D1, 1)
    for z in (1.5, .1, -1.3, -2.7, -4.1): bench(b, .75, 3.45, z, D2, 1); bench(b, -3.45, -.75, z, D2, 1)
    bench(b, .75, 3.45, -5.5, D2, 1); bench(b, -1.6, 3.2, -11.9, D2, 1)
    for x, z, y in ((3.93, -7.4, D1), (-3.93, -10.9, D1), (3.93, -9.6, D2), (-3.93, -3, D2)): lathe(b, 'orange', [(-.06 + .045 * math.cos(a), .31 + .055 * math.sin(a)) for a in np.linspace(0, 6.283, 11)], 18, axis='x', at=(x + (.06 if x > 0 else .06), y + .62, z)); [box(b, 'white', (x, y + .62 + .31 * s, z + .31 * c_), (.10, .13 if c_ == 0 else .10, .10 if c_ == 0 else .13)) for s, c_ in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    for z in (-7.4, -8.9): lathe(b, 'white', [(z - .62, .02), (z - .60, .30), (z + .60, .30), (z + .62, .02)], 14, 40, axis='z', at=(2.9, D2 + .45, 0)); [lathe(b, 'steel', [(z + o - .03, .31), (z + o + .03, .31)], 14, axis='z', at=(2.9, D2 + .45, 0)) for o in (-.3, .3)]; box(b, 'steel', (2.9, D2 + .08, z), (.5, .16, 1.0))
    box(b, 'white', (1.3, D2 + .34, -8.2), (1.1, .68, 2.2), .05); box(b, 'mat', (1.3, D2 + .70, -8.2), (.8, .04, 1.8)); lathe(b, 'steel', [(.0, .16), (.35, .12), (.42, .20), (.46, .20), (.47, .0)], 14, axis='y', at=(0, D1, 12.6)); [cleat(b, (sg * 3.0, D1 + .01, z)) for sg in (1, -1) for z in (12.0, -13.6)]; box(b, 'white', (0, D1 + .2, 11.2), (1.2, .4, .9), .05)
    names = {}
    for kind, t in (('ferry', 'MARIGOLD'), ('ferry2', 'SAMPHIRE')):
        n_ = names[kind] = Mesh()
        for sg, uu in ((1, (0, 0, -1)), (-1, (0, 0, 1))): words(n_, 'white', t, (sg * (2.95 + 1.055), .62, 7.2 if sg > 0 else 2.0), uu, (sg, 0, 0), .52)
        words(n_, 'trim', t, (1.05, 1.60, -14.41), (-1, 0, 0), (0, 0, -1), .26)
    # from far away
    l = Mesh(); hulls(l, 8); slab(l, 'white', DECK, 1.36, D1, 'deck', 'bottom'); cb = [(-3.9, CAB[0]), (3.9, CAB[0]), (3.9, 9.6), (3.3, 10), (-3.3, 10), (-3.9, 9.6)]
    for y0, y1, m_ in ((D1, S0, 'white'), (S0, H0, 'mat'), (H0, Y1, 'white')): slab(l, m_, cb, y0, y1)
    slab(l, 'white', UPPER, Y1, D2, 'deck', 'white'); wh = [(-2.55, 3.2), (2.55, 3.2), (2.55, 7.4), (1.75, 8.3), (-1.75, 8.3), (-2.55, 7.4)]; [slab(l, m_, wh, y0, y1) for y0, y1, m_ in ((D2, 5.7, 'white'), (5.7, 6.72, 'mat'), (6.72, W1, 'white'))]; slab(l, 'white', roof, W1, W1 + .16, 'white', 'white'); sheet(l, 'deck', [[(-3.56, D1, -12.4), (-2.54, D1, -12.4)], [(-3.56, D2, -8), (-2.54, D2, -8)]], (0, 1, -1)); tube(l, 'white', [(0, 7, 3.2), (0, 10.3, 2.8)], .06, 4); box(l, 'white', (0, 9.22, 3.1), (1.7, .11, .16)); [box(l, 'light_room', (sg * 3.92, 3.57, z), (.02, 1.0, 1.4)) for sg in (1, -1) for z in np.arange(-4.9, 9.6, 1.71)]; lathe(l, 'light_head', [(0, .08), (.16, .08)], 6, axis='y', at=(0, 10.3, 2.8))
    for z in (1.5, .1, -1.3, -2.7, -4.1, -5.5): box(l, 'teak', (2.1, D2 + .5, z), (2.7, .5, .3)); box(l, 'teak', (-2.1, D2 + .5, z), (2.7, .5, .3))
    for P in ([(3.86, 3.1), (3.86, -12.46), (-2.32, -12.46), (-2.32, -8.05)], [(-3.86, -8.05), (-3.86, 3.1)]): tube(l, 'white', [(x, D2 + 1.05, z) for x, z in P], .035, 4)
    for P in ([(3.86, 9.55), (3.42, 12.12), (0, 14.05), (-3.42, 12.12), (-3.86, 9.55)], [(3.86, -10.5), (3.86, -14.25), (-3.86, -14.25), (-3.86, -5.8)]): tube(l, 'white', [(x, D1 + 1.05, z) for x, z in P], .035, 4)
    sc = Scene(); sc.mesh('body', b); sc.mesh('lod1', l); [sc.mesh('name_' + k, m) for k, m in names.items()]; sc.empty('seat_driver', (-.5, 5.41, 6.2)); sc.empty('seat_passenger', (1, 5.41, 6.2)); sc.empty('door_driver', (4, D1, GATE)); print('body', b.tris(), 'lod', l.tris())
    export(sc, 'ferry.glb')
if __name__ == '__main__': ferry()
