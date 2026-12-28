# Tansy Island, drawn by hand in numbers: coast, hills, quays, streets, houses and fields. Writes the same tiles as build.py does for the real cities (see docs/places.md),
# with a height grid in each tile and the coast in index.json. usage: island.py outdir [picture.png]     needs numpy and shapely
# x is metres east and z metres south of the harbour square. The town and all shops lie on flat ground at 0; the sea is at -2.1 as in the first city.
import sys, json, math, gzip, os, random, collections
import numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, MultiLineString, box
from shapely.ops import unary_union, linemerge
from shapely.strtree import STRtree
from shapely import affinity, prepared, distance, points, contains_xy

out = sys.argv[1]; T, STEP, SEA, DEEP = 1000, 5, -2.1, -7.0; R = random.Random(20260); lerp = lambda a, b, t: a + (b - a) * t
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def curve(p, closed=False, step=9):  # a soft line through the points
    n = len(p); o = []
    for i in range(n if closed else n - 1):
        g = lambda k: p[k % n] if closed else p[max(0, min(n - 1, k))]
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); m = max(1, int(math.dist(b, c) / step))
        for q in range(m):
            t = q / m; f = [.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)]; o.append(tuple(f))
    if not closed: o.append(tuple(p[-1]))
    return o

# ---- the coast: points along the waterline, with what the shore is like from there to the next one ----
COAST = [(-975, 120, 'rock'), (-915, 15, 'rock'), (-805, -15, 'rock'), (-700, 35, 'rock'), (-610, 72, 'beach'), (-510, 48, 'beach'), (-425, -18, 'rock'), (-335, -70, 'rock'), (-240, -92, 'rock'), (-178, -66, 'quay'), (-168, -48, 'quay'), (0, -48, 'quay'), (170, -48, 'quay'), (186, -76, 'rock'), (262, -124, 'rock'), (352, -108, 'rock'), (436, -52, 'rock'), (520, 0, 'beach'), (640, 62, 'beach'), (757, 152, 'beach'), (846, 270, 'beach'), (886, 400, 'beach'), (872, 520, 'rock'), (912, 604, 'rock'), (862, 692, 'rock'), (742, 734, 'rock'), (612, 704, 'rock'), (500, 748, 'rock'), (380, 802, 'rock'), (250, 790, 'rock'), (140, 738, 'beach'), (0, 706, 'beach'), (-130, 716, 'beach'), (-250, 762, 'rock'), (-400, 748, 'rock'), (-540, 682, 'rock'), (-662, 592, 'rock'), (-762, 502, 'rock'), (-850, 402, 'rock'), (-896, 304, 'rock'), (-1000, 214, 'rock')]
land = Polygon(curve([c[:2] for c in COAST], True, 12)); assert land.is_valid
def shore(kind):  # the pieces of the coast that are of this kind, as lines
    n = len(COAST); L = []
    for i in range(n):
        if COAST[i][2] != kind: continue
        P = [COAST[k % n][:2] for k in range(i - 1 + n, i + 3 + n)]; full = curve(P, False, 12); a, b = Point(P[1]), Point(P[2]); ln = LineString(full); L.append(LineString([ln.interpolate(lerp(ln.project(a), ln.project(b), t / 12)) for t in range(13)]))
    return unary_union(L)
SHORE = {k: shore(k) for k in ('rock', 'beach', 'quay')}

# ---- quays and piers: straight strips with a level at each end. stone: solid down to the bottom; wood: planks on posts; float: a pontoon on the water; ramp: the way down to one ----
F = -1.45  # deck of the pontoons
DECKS = [dict(k='stone', a=(-168, -53), b=(170, -53), w=18, n='Tansy Quay'), dict(k='stone', a=(-163.5, -62), b=(-160, -196), w=9, n='West Mole'), dict(k='stone', a=(-162, -192), b=(-72, -262), w=9, n='West Mole'), dict(k='stone', a=(166, -62), b=(182, -205), w=8, n='East Mole'),
    dict(k='stone', a=(92, -62), b=(92, -148), w=9, n='Ferry Pier'),
    dict(k='ramp', a=(-20, -62), b=(-20, -73), w=2, y=(0, F)), dict(k='float', a=(-20, -73), b=(-20, -127), w=3, y=(F, F), n='Boat Pontoon'), dict(k='float', a=(-32, -88), b=(-21.5, -88), w=1.6, y=(F, F)), dict(k='float', a=(-18.5, -88), b=(-8, -88), w=1.6, y=(F, F)), dict(k='float', a=(-32, -104), b=(-21.5, -104), w=1.6, y=(F, F)), dict(k='float', a=(-18.5, -104), b=(-8, -104), w=1.6, y=(F, F)), dict(k='float', a=(-32, -120), b=(-21.5, -120), w=1.6, y=(F, F)), dict(k='float', a=(-18.5, -120), b=(-8, -120), w=1.6, y=(F, F)),
    dict(k='ramp', a=(-100, -62), b=(-100, -73), w=2, y=(0, F)), dict(k='float', a=(-100, -73), b=(-100, -112), w=3, y=(F, F), n='Fishermen’s Pontoon'),
    dict(k='wood', a=(742, 178), b=(792, 128), w=3.2, y=(0, -.6), n='Long Strand Jetty'), dict(k='wood', a=(-40, 690), b=(-44, 752), w=3.2, y=(0, -.6), n='South Bay Jetty')]
def strip(d): (x0, z0), (x1, z1) = d['a'], d['b']; l = math.dist(d['a'], d['b']); ux, uz = (x1 - x0) / l, (z1 - z0) / l; h = d['w'] / 2; return Polygon([(x0 - uz * h, z0 + ux * h), (x1 - uz * h, z1 + ux * h), (x1 + uz * h, z1 - ux * h), (x0 + uz * h, z0 - ux * h)])
STONE = unary_union([strip(d) for d in DECKS if d['k'] == 'stone'])

# ---- streets: class, width, lanes, name, points. Where two of them cross or touch they are joined ----
S = []; st = lambda c, w, n, *p, **o: S.append(dict(c=c, w=w, n=n, p=curve(list(p)) if o.get('soft', 1) else list(p), lanes=o.get('lanes', 2 if c <= 7 else 1 if c <= 8 else 0), f=o.get('f', 0)))
st(5, 6.5, 'Quay Street', (-168, -38), (-90, -38), (10, -38), (80, -38), (165, -38), soft=0)
st(5, 7, 'High Street', (10, -38), (9, 40), (15, 120), (11, 200), (-6, 262))
st(6, 6.5, 'Island Road', (-6, 262), (-22, 340), (6, 432), (-10, 530), (4, 638))
st(7, 5.6, 'Mill Road', (-168, -38), (-170, 62), (-164, 124), (-178, 205), (-240, 300))
st(8, 4.4, 'Net Lane', (-78, -38), (-72, 26), (-79, 66), (-78, 122))
st(8, 4.6, 'Salt Street', (-170, 62), (-79, 66), (10, 62))
st(8, 4.4, 'Chapel Lane', (-164, 124), (-78, 122), (15, 126))
st(10, 3.4, 'Cooper’s Row', (-169, 12), (-74, 14), (10, 10))
st(10, 3.2, 'Rope Walk', (-34, 12), (-36, 65), (-33, 123))
st(10, 3.0, 'Cat Alley', (-122, 13), (-124, 64), (-120, 123))
st(8, 4.6, 'Fish Row', (84, -38), (86, 22))
st(8, 5, 'Market Street', (10, 24), (86, 22), (168, 28))
st(8, 4.6, 'Well Street', (11, 92), (86, 94), (166, 100))
st(8, 4.4, 'Candle Lane', (86, 22), (86, 94))
st(7, 5.6, 'East Street', (165, -38), (168, 28), (166, 100), (178, 188))
st(7, 5.6, 'School Lane', (11, 196), (95, 198), (178, 188))
st(7, 5.6, 'Gorse Avenue', (-22, 338), (90, 342), (188, 296), (178, 188))
st(7, 5.6, 'Sunny Bank', (90, 342), (128, 420), (6, 432))
st(7, 5.6, 'Orchard Road', (-22, 340), (-128, 332), (-240, 300))
st(7, 5.6, 'Plum Tree Close', (-128, 332), (-138, 240), (-178, 205))
COASTROAD = [('East Cliff Road', [(165, -38), (232, -66), (330, -56), (424, 0), (505, 62)]), ('Strand Road', [(505, 62), (600, 122), (702, 212), (782, 312), (818, 420), (806, 532), (792, 612)]), ('South Cliff Road', [(792, 612), (722, 662), (602, 636), (500, 684), (380, 736), (250, 726), (150, 668)]), ('South Bay Road', [(150, 668), (70, 640), (4, 638), (-120, 652), (-250, 692)]), ('Farm Coast Road', [(-250, 692), (-400, 680), (-530, 612), (-642, 522), (-732, 432), (-800, 332), (-838, 240)]), ('North Coast Road', [(-838, 240), (-812, 112), (-706, 104), (-604, 136), (-500, 112), (-408, 46), (-318, -8), (-238, -34), (-168, -38)])]
whole = curve([p for i, (n, l) in enumerate(COASTROAD) for p in (l if not i else l[1:])]); 
for n, l in COASTROAD:
    i0, i1 = [min(range(len(whole)), key=lambda i: math.dist(whole[i], q)) for q in (l[0], l[-1])]; S.append(dict(c=6, w=6.5, n=n, p=whole[i0:i1 + 1], lanes=2, f=0))
st(8, 4.4, 'Lighthouse Road', (-838, 240), (-884, 190), (-912, 128))
st(8, 5.2, 'Signal Hill Road', (188, 296), (262, 336), (346, 312), (440, 330), (528, 384), (556, 474), (510, 566), (414, 574), (356, 514), (376, 452), (424, 440), (446, 470))
st(8, 4.4, 'Farm Lane', (-240, 300), (-338, 336), (-430, 392), (-520, 372), (-640, 318), (-800, 332))
st(8, 4.4, 'Camp Lane', (70, 640), (92, 580), (44, 532), (-10, 530))
st(12, 1.8, 'Hill Path', (446, 470), (510, 440), (548, 420), (640, 372), (716, 330), (754, 310), (782, 312))
st(12, 1.8, 'Cape Path', (-912, 128), (-930, 80), (-880, 40), (-800, 28), (-706, 104))
st(12, 1.8, 'Cliff Path', (500, 684), (470, 640), (430, 612), (414, 574))
st(12, 2.0, 'Dune Path', (505, 62), (548, 60), (650, 118), (735, 190), (800, 288), (838, 400), (818, 420))
st(11, 2.4, '', (92, -41), (92, -146), soft=0); st(11, 2.2, '', (-163, -38), (-163.5, -62), (-160.5, -194), (-76, -259), soft=0); st(11, 2.2, '', (165, -38), (166, -62), (181, -202), soft=0)
st(11, 2.2, '', (-20, -38), (-20, -56), soft=0); st(11, 2.2, '', (-100, -38), (-100, -56), soft=0); st(11, 2.6, 'Harbour Walk', (-163.5, -56), (-100, -56), (-20, -56), (10, -56), (92, -56), (166, -56), soft=0); st(11, 2.2, '', (10, -38), (10, -56), soft=0)
st(11, 2.4, '', (9, 40), (30, 46), (50, 58), (68, 76), (74, 94), soft=0); st(11, 2.4, '', (50, 58), (62, 40), (66, 22.5), soft=0); st(11, 2.4, '', (50, 58), (30, 74), (12, 82), soft=0)
st(11, 2, '', (-40, 640), (-40, 690), soft=0); st(11, 2, '', (4, 638), (-12, 672), (-40, 690), (-90, 690), (-170, 696), (-200, 672), soft=0); st(11, 2, '', (-40, 690), (40, 692), (120, 700), (150, 668), soft=0); st(11, 2, '', (742, 178), (735, 190), soft=0)
st(11, 2, '', (-604, 136), (-590, 104), (-540, 96), (-500, 112), soft=0)
# everything cut where streets meet
lines = [LineString(s['p']) for s in S]; J = []
for i, a in enumerate(lines):
    for k in range(i):
        b = lines[k]
        if a.distance(b) > .8: continue
        x = a.intersection(b); g = [q for q in getattr(x, 'geoms', [x]) if q.geom_type == 'Point' and not q.is_empty] if not x.is_empty else []
        for e, o in ((a, b), (b, a)):
            for q in (Point(e.coords[0]), Point(e.coords[-1])):
                if o.distance(q) < .8 and all(q.distance(h) > 1.5 for h in g): g.append(q)
        for q in g:
            q = Point(q.x, q.y)
            if all(q.distance(h) > 1.5 for h in J): J.append(q)
nodes = [(q.x, q.y) for q in J]; node = lambda p: next((i for i, n in enumerate(nodes) if math.dist(n, p) < 1.5), None)
def nid(p):
    i = node(p)
    if i is None: nodes.append(p); i = len(nodes) - 1
    return i
EDGES = []
for s, l in zip(S, lines):
    at = sorted({0., l.length} | {l.project(q) for q in J if l.distance(q) < 1.5}); at = [d for i, d in enumerate(at) if not i or d - at[i - 1] > 1.2]; at[-1] = l.length
    for a, b in zip(at, at[1:]):
        m = [l.interpolate(a)] + [Point(c) for c in l.coords if a + 1.5 < l.project(Point(c)) < b - 1.5] + [l.interpolate(b)]; p = [(q.x, q.y) for q in m]; A, B = nid(p[0]), nid(p[-1])
        if A == B and LineString(p).length < 8: continue
        p[0], p[-1] = nodes[A], nodes[B]; EDGES.append(dict(s=s, p=p, a=A, b=B, line=LineString(p)))
ROADS = unary_union([e['line'].buffer(e['s']['w'] / 2 + (3.2 if e['s']['c'] <= 5 else 0), cap_style=2) for e in EDGES if e['s']['c'] <= 10])

# ---- the ground: a height every five metres ----
i0, i1, j0, j1 = -200, 200, -200, 200; gx, gz = np.meshgrid(np.arange(i0, i1 + 1) * STEP, np.arange(j0, j1 + 1) * STEP); pts = points(gx, gz); inland = contains_xy(land, gx, gz); d = distance(pts, land.exterior) * np.where(inland, 1, -1)
dr, db, dq = (distance(pts, SHORE[k]) for k in ('rock', 'beach', 'quay')); wr, wb = 1 / (dr + 1) ** 3, 1 / (db + 1) ** 3; kb = wb / (wb + wr)
def bump(x, z, h, r, sx=1, sz=1): q = np.hypot((gx - x) / sx, (gz - z) / sz) / r; return h * np.where(q < 1, (1 - q * q) ** 2, 0)
hill = bump(440, 480, 58, 330, 1.05, .9) + bump(590, 560, 7, 190) + bump(300, 640, 15, 200) + bump(-905, 130, 13, 170) + bump(-470, 400, 17, 330, 1.35, .8) + bump(-300, 600, 11, 240) + bump(-620, 480, 8, 200) + bump(20, 440, 9, 230) + bump(300, 60, 9, 190) + bump(-330, 90, 8, 190) + bump(700, 520, 9, 200) + bump(-700, 250, 7, 180)
hill += (np.sin(gx * .021 + 1) * np.sin(gz * .026 + 2) + .6 * np.sin(gx * .047 - gz * .031)) * .8 + 1.4; town = unary_union([box(-196, -90, 196, 226), Polygon([(-60, 200), (60, 200), (50, 290), (-50, 290)])]); hill = hill * smooth(distance(pts, town) / 95) * smooth((dq - 30) / 60)  # flat where the shops are
beach = np.where(d > 0, SEA + np.minimum(d * .078, 2.1) + np.maximum(0, np.minimum(d - 27, 12)) * .04, SEA + np.maximum(d * .075, -5)); rock = np.where(d > 0, SEA + np.minimum(d * .62, 2.1), SEA + np.maximum(d * .55, -5)); up = smooth((d - 6) / 60) * (1 - kb) + smooth((d - 30) / 80) * kb
H = beach * kb + rock * (1 - kb) + np.maximum(0, hill) * up; H = np.where(d < -60, np.minimum(H, lerp(-6, DEEP, smooth((-d - 60) / 60))), H)
WS, WY, WD = np.zeros_like(H), np.zeros_like(H), np.full_like(H, 1e9)
def pull(P, half):  # note how high this street wants the ground around it to be; near several streets the nearest counts most
    global WD; ln = LineString([q[:2] for q in P]); D = np.maximum(distance(pts, ln) - half, 0); m = D < 18; q = [ln.project(p) for p in pts[m]]; cum = np.array([ln.project(Point(c[:2])) for c in P]); y = np.interp(q, cum, [c[2] for c in P]); w = 1 / (D[m] + .4) ** 3; WS[m] += w; WY[m] += w * y; WD = np.minimum(WD, D)
def height(x, z): fx, fz = x / STEP - i0, z / STEP - j0; i, j = int(math.floor(fx)), int(math.floor(fz)); u, v = fx - i, fz - j; return (H[j, i] * (1 - u) * (1 - v) + H[j, i + 1] * u * (1 - v) + H[j + 1, i] * (1 - u) * v + H[j + 1, i + 1] * u * v)
# roads: smooth along their length, joined at the junctions; the ground is cut and filled to them
RY = {}
for rnd in range(420):
    if not rnd:
        for e in EDGES: l = e['line']; n = max(2, int(l.length / 6)); e['at'] = [l.length * i / n for i in range(n + 1)]; e['in'] = [town.contains(l.interpolate(a)) for a in e['at']]; e['y'] = [max(height(*l.interpolate(a).coords[0]), -.0 if e['s']['c'] <= 9 else -3) for a in e['at']]
    acc = collections.defaultdict(list)
    for e in EDGES: acc[e['a']] += [e['y'][0], e['y'][1]]; acc[e['b']] += [e['y'][-1], e['y'][-2]]
    for e in EDGES:
        y = e['y']; y[0] = sum(acc[e['a']]) / len(acc[e['a']]); y[-1] = sum(acc[e['b']]) / len(acc[e['b']]); y[1:-1] = [0 if e['in'][i] else (y[i - 1] + 2 * y[i] + y[i + 1]) / 4 for i in range(1, len(y) - 1)]; y[0] *= not e['in'][0]; y[-1] *= not e['in'][-1]
up_ = [e for e in EDGES if e['s']['n'] == 'Signal Hill Road']; total = sum(e['line'].length for e in up_); y0, y1, run = up_[0]['y'][0], float(H.max()) - 1.5, 0  # the road up the hill climbs evenly
for e in up_:
    for i, a in enumerate(e['at']): t = (run + a) / total; e['y'][i] = lerp(y0, y1, t + .035 * math.sin(6.283 * t))
    run += e['line'].length
H = np.minimum(H, np.where(np.hypot(gx - 446, gz - 476) < 26, y1, 1e9)); m_ = np.hypot(gx - 446, gz - 476) < 20; H[m_] = y1
for e in EDGES:
    if e['s']['c'] <= 9: q = [e['line'].interpolate(a) for a in e['at']]; pull([(p.x, p.y, y) for p, y in zip(q, e['y'])], e['s']['w'] / 2 + .5)
k = np.where(WS > 0, 1 - smooth((WD - 3) / 14), 0); H = H * (1 - k) + np.where(WS > 0, WY / np.maximum(WS, 1e-9), 0) * k
flat = contains_xy(town, gx, gz) & (d > 12); H[flat & (np.abs(H) < .2)] = 0
land_q = contains_xy(box(-190, -46, 190, 0), gx, gz); H[land_q] = 0; basin = contains_xy(Polygon([(-164, -47), (-161, -196), (-74, -262), (60, -240), (182, -205), (168, -47)]).buffer(2), gx, gz) & (gz < -47); H[basin] = np.minimum(H[basin], -5.2)  # the harbour is dredged

# ---- houses ----
B, placed, plots = [], [], []; quay_keep = box(-175, -64, 175, -44.6); keep = []  # keep: ground nobody builds on
SQUARE = Polygon([(16.5, 29), (80, 27.5), (80.5, 87.5), (18, 88.5)]); keep.append(SQUARE)
FIELDS = [Polygon(p) for p in ([(-330, 352), (-425, 408), (-430, 520), (-330, 500), (-290, 420)], [(-452, 420), (-540, 398), (-600, 470), (-545, 560), (-450, 530)], [(-440, 548), (-540, 578), (-510, 600), (-400, 662), (-330, 660), (-330, 520)], [(-560, 380), (-640, 340), (-760, 356), (-700, 440), (-620, 470)], [(-360, 316), (-440, 370), (-520, 350), (-600, 306), (-560, 210), (-420, 200), (-350, 240)])]
PITCH = Polygon([(70, 226), (128, 224), (131, 262), (73, 264)]); CAMP = Polygon([(100, 520), (195, 540), (200, 640), (120, 640), (104, 580)]); SUMMIT = Point(446, 474).buffer(24); LIGHT = Point(-930, 128).buffer(7); YARDFARM = Polygon([(-470, 402), (-430, 400), (-420, 440), (-462, 446)]); POND = Polygon(curve([(-640, 200), (-610, 190), (-590, 215), (-612, 238), (-645, 228)], True, 5))
keep += [PITCH, CAMP, SUMMIT, LIGHT, POND] + FIELDS
KEEP = unary_union(keep); idx = []
def rect(cx, cz, w, dp, a): c, s = math.cos(a), math.sin(a); return Polygon([(cx + x * c - z * s, cz + x * s + z * c) for x, z in ((-w / 2, -dp / 2), (w / 2, -dp / 2), (w / 2, dp / 2), (-w / 2, dp / 2))])  # a: where its width runs; the front is at -dp/2
def fits(p, gap=0, sea=10, own=0): return not p.buffer(.04).intersects(ROADS) and (own or not p.intersects(KEEP)) and (not placed or min(p.distance(q) for q in placed) > gap) and land.contains(p) and p.distance(land.exterior) > sea and not p.intersects(quay_keep)
def house(p, k, fl, n=-1, poi=None, fh=2.8, a=0): placed.append(p); B.append(dict(p=p, k=k, h=fl * fh + .5, n=n, poi=poi, a=a)); return B[-1]
def row(name, side, wid, dep, back, gap, fl, k=1, t0=0, t1=1, prob=1., seagap=10, limit=99, plot=0):  # houses along one side of a street (1: on the right of its direction)
    P = [s for s in S if s['n'] == name][0]; l = LineString(P['p']); L = l.length; s = L * t0; n = 0
    while s < L * t1 and n < limit:
        w = R.uniform(*wid); dp = R.uniform(*dep)
        if s + w > L * t1 + 1: break
        m = l.interpolate(s + w / 2); e, f = l.interpolate(max(0, s)), l.interpolate(min(L, s + w)); ux, uz = f.x - e.x, f.y - e.y; q = math.hypot(ux, uz) or 1; ux /= q; uz /= q; nx, nz = -uz * side, ux * side; o = P['w'] / 2 + (3.3 if P['c'] <= 5 else 0) + R.uniform(*back); cx, cz = m.x + nx * (o + dp / 2), m.y + nz * (o + dp / 2)
        a = math.atan2(uz, ux) + (0 if side > 0 else math.pi); p = rect(cx, cz, w - .02, dp, a)
        if R.random() < prob and fits(p, .005 if gap[1] < 1 else 2.5, seagap):
            b = house(p, k, R.randint(*fl), a=a); b['street'] = name; b['front'] = (cx - nx * (dp / 2 - 1.5), cz - nz * (dp / 2 - 1.5)); b['nx'], b['nz'] = -nx, -nz; b['fd'] = o - P['w'] / 2 - .95 if plot else 0; b['pw'] = w + min(7, gap[0] * .75); n += 1
            if plot: plots.append((rect(cx + nx * 3, cz + nz * 3, w + 7, dp + 12 + o * .0, a), b))
            s += w + R.uniform(*gap)
        else: s += 2 if gap[1] < 1 else 4
def big(cx, cz, w, dp, deg, k, fl, name, poi=None, fh=3.2):
    p = rect(cx, cz, w, dp, math.radians(deg)); assert fits(p, 1.5, 6, 1), (name, 'does not fit', [str(q.centroid) for q in placed if q.distance(p) < 1.5], 'road', p.buffer(.25).intersects(ROADS), 'sea', p.distance(land.exterior)); a = math.radians(deg); b = house(p, k, fl, name, None, fh, a); b['poi'] = poi; b['front'] = (cx + math.sin(a) * (dp / 2 - 1.5), cz - math.cos(a) * (dp / 2 - 1.5)); b['nx'], b['nz'] = math.sin(a), -math.cos(a); return b
# the big ones first
big(-52, 172, 13, 26, 180, 11, 2, 'St Brannoc’s Church', 'amenity=place_of_worship'); big(100, 212, 44, 13, 180, 7, 2, 'Tansy Island School', 'amenity=school'); big(-126, 170, 26, 13, 0, 8, 2, 'Harbour Clinic', 'amenity=clinic'); big(128, -53, 9, 9, 0, 15, 2, 'Harbour Office', 'office=harbour_master') if 0 else None
big(44, -17, 16, 12, 0, 15, 2, 'Harbour Office and Ferry Tickets', 'office=ferry'); big(-925, 146, 9, 7, 200, 1, 1, 'Keeper’s Cottage'); big(-446, 424, 17, 9, 12, 1, 2, 'Tansy Farm'); big(-470, 462, 24, 11, 12, 10, 1, 'Great Barn', None, 5); big(-424, 460, 14, 8, 100, 17, 1, '', None, 4)
big(-88, 672, 15, 9, 180, 6, 1, 'The Barefoot Bar', 'amenity=bar', 3.4); big(700, 236, 13, 9, 316, 6, 1, 'Strand Kiosk', 'amenity=cafe', 3.4); big(52, 604, 10, 7, 100, 6, 1, 'Camp Shop', 'shop=convenience', 3); big(-140, -20, 22, 13, 0, 10, 1, 'The Net Loft', None, 6)
for x, z in [(118, 536), (136, 540), (154, 544), (172, 548)]: big(x, z, 6, 4.6, 192, 17, 1, '', None, 2.6)
# streets of the town: house against house
row('Quay Street', 1, (7, 11), (10, 12), (.0, .0), (0, .0), (2, 3)); 
for side in (1, -1): row('High Street', side, (6.6, 10.5), (10, 12.5), (0, 0), (0, 0), (2, 3), t0=.06, t1=.86)
for n in ('Net Lane', 'Salt Street', 'Chapel Lane', 'Fish Row', 'Market Street', 'Well Street', 'Candle Lane'):
    for side in (1, -1): row(n, side, (5.8, 8.6), (7.5, 9.5), (.35, .5), (0, .6), (1, 3))
for n in ('Cooper’s Row', 'Rope Walk', 'Cat Alley'):
    for side in (1, -1): row(n, side, (5.2, 7.6), (6.5, 8.5), (.3, .4), (0, .8), (1, 2))
for side in (1, -1): row('Mill Road', side, (7, 9.5), (8, 9.5), (2.4, 3.2), (0, 5), (1, 2), t1=.72); row('East Street', side, (7, 9.5), (8, 9.5), (2.4, 3.2), (0, 5), (1, 2))
# houses with gardens
for n in ('Gorse Avenue', 'Sunny Bank', 'Orchard Road', 'Plum Tree Close', 'School Lane'):
    for side in (1, -1): row(n, side, (8.5, 12), (8, 10), (6, 8), (9, 15), (1, 2), plot=1)
for side in (1, -1): row('Island Road', side, (8.5, 12), (8, 10), (6, 9), (12, 24), (1, 2), plot=1, t1=.9); row('Mill Road', side, (8.5, 11), (8, 10), (6, 8), (9, 14), (1, 2), plot=1, t0=.72)
row('East Cliff Road', 1, (9, 13), (8, 10), (8, 11), (18, 34), (1, 2), plot=1); row('Strand Road', 1, (9, 13), (8, 10), (9, 13), (24, 46), (1, 2), plot=1, prob=.8); row('South Cliff Road', 1, (9, 12), (8, 10), (9, 12), (50, 90), (1, 2), plot=1, prob=.6); row('South Bay Road', 1, (8, 11), (8, 9), (8, 11), (22, 40), (1, 2), plot=1)
row('North Coast Road', 1, (9, 12), (8, 10), (8, 12), (46, 90), (1, 2), plot=1, prob=.7, seagap=14); row('Farm Coast Road', 1, (9, 12), (8, 10), (10, 14), (90, 160), (1, 2), plot=1, prob=.7); row('Farm Lane', 1, (9, 12), (8, 10), (7, 10), (110, 180), (1, 2), plot=1, t0=.1)

# ---- shops and places to eat: into houses with a front on a street of the right kind ----
SHOPS = [('Quay Street', 'amenity=restaurant', 'The Lobster Pot', 'seafood'), ('Quay Street', 'amenity=pub', 'The Anchor Rest', ''), ('Quay Street', 'shop=seafood', 'Pascoe & Daughters', ''), ('Quay Street', 'amenity=cafe', 'Slipway Coffee', ''), ('Quay Street', 'shop=boat', 'Tidewater Chandlery', ''), ('Quay Street', 'amenity=ice_cream', 'Two Scoops Under', ''), ('Quay Street', 'amenity=fast_food', 'Cod Almighty', 'fish_and_chips'), ('Quay Street', 'shop=bicycle', 'Wren’s Wheels', ''), ('Quay Street', 'tourism=gallery', 'The Tide Gallery', ''), ('Quay Street', 'shop=gift', 'Driftwood & Daughter', ''),
    ('High Street', 'shop=bakery', 'Early Tide Bakery', ''), ('High Street', 'shop=convenience', 'Island Stores', ''), ('High Street', 'shop=greengrocer', 'Marrow & Bean', ''), ('High Street', 'shop=butcher', 'Trewin the Butcher', ''), ('High Street', 'amenity=pharmacy', 'Tansy Pharmacy', ''), ('High Street', 'shop=books', 'The Foghorn Bookshop', ''), ('High Street', 'amenity=post_office', 'Island Post', ''), ('High Street', 'amenity=bank', 'Saltmarsh Savings', ''), ('High Street', 'shop=clothes', 'Oilskin & Wool', ''), ('High Street', 'shop=hardware', 'Nail & Bucket', ''), ('High Street', 'shop=hairdresser', 'Windswept', ''), ('High Street', 'amenity=restaurant', 'Nonna on the Rock', 'italian'), ('High Street', 'amenity=cafe', 'Kettle & Gull', ''), ('High Street', 'shop=music', 'Second Wind Records', ''), ('High Street', 'shop=florist', 'Thrift & Clover', ''), ('High Street', 'shop=wine', 'Cork and Barrel', ''),
    ('Market Street', 'shop=cheese', 'Rind', ''), ('Market Street', 'amenity=restaurant', 'Lantern Noodle House', 'noodle'), ('Market Street', 'shop=toys', 'Paper Boat Toys', ''), ('Well Street', 'shop=second_hand', 'Washed Up', ''), ('Well Street', 'shop=shoes', 'Left Foot Forward', ''), ('Well Street', 'amenity=cafe', 'The Well', ''), ('Candle Lane', 'shop=candles', 'Wick', ''), ('Candle Lane', 'shop=jewelry', 'Sea Glass', ''), ('Fish Row', 'shop=fishing', 'Hook, Line & Thermos', ''), ('Fish Row', 'amenity=restaurant', 'Smoke House', 'barbecue'), ('Net Lane', 'shop=tailor', 'Stitch in Time', ''), ('Salt Street', 'shop=laundry', 'Spin Drift', ''), ('Salt Street', 'craft=pottery', 'Crackpot Pottery', ''), ('Quay Street', 'tourism=hostel', 'The Crow’s Nest', '')]
POI = []; taken = set()
for street, kind, name, food in SHOPS:
    c = [b for b in B if b.get('street') == street and id(b) not in taken and abs(height(*b['front'])) < .01 and b['p'].area > 38]
    if not c: print('no house for', name); continue
    want = .55 if kind == 'tourism=hostel' else R.random(); c.sort(key=lambda b: abs(LineString([s for s in S if s['n'] == street][0]['p']).project(Point(b['front'])) - want * 200)); b = c[0]; taken.add(id(b)); b['n'] = name; b['k'] = 6 if kind.startswith('shop') else 4; b['h'] = max(b['h'], 2 * 2.8 + .9); POI.append((kind, *b['front'], name, food))
for b in B:
    if b['poi']: POI.append((b['poi'], *b['front'], b['n'], ''))
TREES = []; ROADT = prepared.prep(ROADS.buffer(1.4)); HT = STRtree(placed); INLAND = prepared.prep(land.buffer(-9))
def tree(x, z, kind='tree'):
    p = Point(x, z)
    if INLAND.contains(p) and not ROADT.contains(p) and not len(HT.query(p.buffer(1.6), predicate='intersects')): TREES.append((x, z)); POI.append((kind, x, z, '', ''))
# pads: the ground under each house is level, on the side of its door at the height of the plot
for b in B: b['y'] = float(np.mean([height(*q) for q in b['p'].exterior.coords[:-1]]))
tr = STRtree([b['p'] for b in B]); by = [[j for j in tr.query(b['p'].buffer(5)) if B[j]['p'].distance(b['p']) < 5] for b in B]
for _ in range(12):  # houses close together share a level
    for b, y in zip(B, [float(np.mean([B[j]['y'] for j in n])) for n in by]): b['y'] = y
onroad = contains_xy(ROADS.buffer(1), gx, gz)
for b in B:
    x0, z0, x1, z1 = b['p'].buffer(9).bounds; w = np.s_[int(z0 // STEP) - j0:int(z1 // STEP) - j0 + 2, int(x0 // STEP) - i0:int(x1 // STEP) - i0 + 2]; near = (distance(pts[w], b['p']) < 4.2) & ~onroad[w]
    if abs(b['y']) > .02 or np.abs(H[w][near]).max(initial=0) > .02: H[w] = np.where(near, b['y'], H[w])
for b in B: b['y'] = float(np.mean([height(*q) for q in b['p'].exterior.coords[:-1]]))

# ---- grass, sand, rock, fields, paving: kinds of tools/map/build.py, and 7 paving, 8 rock, 9 a ploughed field, 10 gravel ----
G = []; near = lambda k, a: SHORE[k].buffer(a); free = lambda p: p.difference(ROADS.buffer(.0)); beachland = near('beach', 40).intersection(land); sand = unary_union([beachland, near('beach', 95).difference(land)]).difference(near('rock', 9)).buffer(6).buffer(-12).buffer(6)
G.append((4, sand)); rocks = unary_union([Point(q.x + R.uniform(-4, 4), q.y + R.uniform(-4, 4)).buffer(R.uniform(5, 15), 3) for l in getattr(linemerge(SHORE['rock']), 'geoms', [linemerge(SHORE['rock'])]) for q in [l.interpolate(a) for a in np.arange(0, l.length, 5)]]); G.append((8, rocks.union(near('rock', 40).difference(land.buffer(2)).difference(near('beach', 60))).difference(box(-196, -64, 196, 20)))); oldtown = Polygon([(-172, -44), (172, -44), (172, 106), (16, 104), (15, 130), (-168, 128)]); G.append((7, oldtown)); G.append((11, PITCH)); G.append((1, CAMP)); G.append((10, SUMMIT)); G.append((10, YARDFARM)); G.append((7, Polygon([(-68, 150), (-28, 150), (-26, 214), (-70, 214)]))); G.append((7, Polygon([(76, 201), (124, 199.5), (126, 222), (76, 222)]))); G.append((6, box(-142, 128, -106, 160).intersection(Polygon([(-142, 132), (-106, 128), (-106, 160), (-142, 160)])))); G.append((6, Polygon([(724, 262), (752, 236), (768, 252), (742, 280)]))); G.append((6, Polygon([(-150, 668), (-116, 662), (-114, 680), (-148, 686)])))
for i, f in enumerate(FIELDS): G.append(((9, 5, 5, 9, 1)[i], f.buffer(-3).difference(ROADS.buffer(3)).difference(unary_union(placed).buffer(5))))
WOODS = [Polygon(curve(p, True)) for p in ([(330, 340), (420, 350), (490, 400), (490, 450), (420, 420), (340, 400), (300, 370)], [(560, 380), (640, 390), (690, 450), (660, 540), (590, 560), (575, 480)], [(250, 420), (340, 470), (350, 560), (260, 600), (190, 540), (200, 460)], [(-250, 420), (-200, 380), (-120, 390), (-110, 470), (-180, 540), (-250, 510)], [(-420, 120), (-330, 130), (-300, 190), (-360, 215), (-430, 180)])]
for w in WOODS: G.append((2, w.difference(ROADS.buffer(2)).difference(unary_union(placed).buffer(6))))
for g, b in plots:
    for _ in range(R.randint(1, 3)): t = R.uniform(0, 1); q = g.exterior.interpolate(t, normalized=True); tree(q.x, q.y, 'tree=garden')
for t in np.arange(0, 1, .0125): q = LineString(whole).interpolate(float(t), normalized=True); (R.random() < .45) and tree(q.x + R.uniform(6, 9) * R.choice((-1, 1)), q.y + R.uniform(6, 9) * R.choice((-1, 1)), 'tree=road')
for x, z in ((26, 36), (72, 34), (27, 82), (73, 82), (-60, 204), (-34, 204)): tree(x, z, 'tree=square')
for x, z, k, n in [(-930, 128, 'man_made=lighthouse', 'Tansy Light'), (446, 480, 'tourism=viewpoint', 'Signal Hill'), (50, 58, 'amenity=fountain', 'Market Cross'), (150, 600, 'tourism=camp_site', 'South Bay Camping'), (738, 257, 'amenity=parking', ''), (-130, 672, 'amenity=parking', '')]: POI.append((k, x, z, n, ''))

# ---- garden walls, hedges and fences: 1 dry stone, 2 hedge, 3 white pickets, 4 a field fence ----
FENCES = []; solid = unary_union([p.buffer(.5) for p in placed]); keepoff = unary_union([ROADS.buffer(.45), solid, unary_union([e['line'].buffer(e['s']['w'] / 2 + .3) for e in EDGES if e['s']['c'] > 10])]); fenced = []
def fence(k, l, gap=None):
    l = l.difference(keepoff); l = l.difference(gap) if gap is not None else l
    for q in fenced: l = l.difference(q)
    for q in getattr(l, 'geoms', [l]):
        if q.geom_type == 'LineString' and q.length > 1.2: q = q.simplify(.3); FENCES.append((k, q)); 
    fenced.append(l.buffer(.8))
for b in B:
    if not b.get('fd'): continue
    f = b['front']; nx, nz = b['nx'], b['nz']; ux, uz = -nz, nx; m = (f[0] + nx * 1.5, f[1] + nz * 1.5); at = lambda u, v: (m[0] + ux * u + nx * v, m[1] + uz * u + nz * v); hw = b['pw'] / 2; k = R.choice((1, 1, 2, 2, 3, 3, 0)); path = Polygon([at(-.65, 0), at(.65, 0), at(.65, b['fd'] + 1.2), at(-.65, b['fd'] + 1.2)]); G.append((7, path))
    if k: fence(k, LineString([at(-hw, -9), at(-hw, b['fd']), at(hw, b['fd']), at(hw, -9)]), path.buffer(.12))
for i, f in enumerate(FIELDS): l = f.exterior; gate = Point(l.interpolate(R.uniform(0, 1), normalized=True)).buffer(2.4); fence((1, 4, 4, 1, 1)[i], LineString(l.coords), gate)
fence(1, LineString([(-70, 149), (-26, 149), (-24, 215), (-72, 215), (-70, 149)]), box(-54, 146, -50, 152).union(box(-26, 176, -22, 180))); fence(4, LineString(list(PITCH.buffer(3, join_style=2).exterior.coords)), box(96, 218, 104, 230))
# ---- checks ----
bad = 0
def check(n, ok, x=''):
    global bad
    bad += not ok; print('  ok  ' if ok else '  FAIL', n, x)
tr = STRtree(placed); over = [(i, j) for i, p in enumerate(placed) for j in tr.query(p) if j > i and p.intersection(placed[j]).area > .3]; check('no house inside another', not over, over[:5]); check('no house on a street', not [p for p in placed if p.intersection(ROADS).area > .1]); PATHS = unary_union([e['line'].buffer(e['s']['w'] / 2) for e in EDGES if e['s']['c'] > 10]); check('no house on a path', not [p for p in placed if p.intersects(PATHS)], [tuple(map(round, p.centroid.coords[0])) for p in placed if p.intersects(PATHS)]); check('no house in the sea', all(land.contains(p) for p in placed)); wet = [b['y'] for b in B if b['y'] < -.06]; check('every house stands on dry ground', not wet, wet[:5]); tilt = [round(max(height(*q) for q in b['p'].exterior.coords) - min(height(*q) for q in b['p'].exterior.coords), 2) for b in B]; check('the ground under the houses is level', max(tilt) < 1, ('most', max(tilt), 'over 0.3 m:', sum(t > .3 for t in tilt)))
low = [(e['s']['n'], round(min(height(*q.coords[0]) for q in [e['line'].interpolate(t, normalized=True) for t in np.linspace(0, 1, 30)]), 2)) for e in EDGES if e['s']['c'] <= 9]; check('roads are above the sea', min(l[1] for l in low) > -.3, min(low, key=lambda l: l[1])); steep = 0
for e in EDGES:
    if e['s']['c'] > 9: continue
    q = np.arange(0, e['line'].length, 6); y = [height(*e['line'].interpolate(a).coords[0]) for a in q]; g = max([abs(b - a) / 6 for a, b in zip(y, y[1:])] or [0]); steep = max(steep, g); e['g'] = g
worst = max((e for e in EDGES if 'g' in e), key=lambda e: e['g']); check('no road steeper than 14 %', steep < .14, (round(steep * 100, 1), worst['s']['n'], [tuple(round(v) for v in worst['p'][i]) for i in (0, -1)], [tuple(map(round, worst['line'].interpolate(a).coords[0])) + (round(height(*worst['line'].interpolate(a).coords[0]), 1), round(float(np.interp(a, worst['at'], worst['y'])), 1)) for a in np.arange(0, worst['line'].length, 6) if abs(height(*worst['line'].interpolate(a + 6).coords[0]) - height(*worst['line'].interpolate(a).coords[0])) > .7][:8])); seen = {EDGES[0]['a']}; grow = True
while grow:
    grow = False
    for e in EDGES:
        if (e['a'] in seen) != (e['b'] in seen): seen |= {e['a'], e['b']}; grow = True
used = {n for e in EDGES for n in (e['a'], e['b'])}; check('one network of streets', used == seen, (len(seen), len(used), [tuple(map(round, nodes[n])) for n in used - seen][:6]))
print(dict(houses=len(B), streets=len(EDGES), nodes=len(used), shops=len([p for p in POI if p[0].split('=')[0] in ('shop', 'amenity', 'craft', 'tourism') and p[3]]), trees=len(TREES), length=round(land.bounds[2] - land.bounds[0]), width=round(land.bounds[3] - land.bounds[1]), hectares=round(land.area / 1e4), top=round(float(H.max()), 1)))

# ---- tiles ----
key = lambda x, z: (math.floor(x / T), math.floor(z / T)); tiles = {(i, j): dict(b=[], r=[], w=[], g=[], p=[], s=[], f=[]) for i in (-1, 0) for j in (-1, 0)}
def rel(p, t): return [v for x, z in p for v in (round((x - t[0] * T) * 10), round((z - t[1] * T) * 10))]
def name(t, n):
    if not n or n == -1: return -1
    s = tiles[t]['s']
    if [n, n] not in s: s.append([n, n])
    return s.index([n, n])
for b in B: c = b['p'].centroid; t = key(c.x, c.y); tiles[t]['b'].append([b['k'], round(b['h'] * 10), 0, 0, name(t, b['n']), rel(b['p'].exterior.coords[:-1], t)])
for i, e in enumerate(EDGES):
    s = e['s']
    for t in {key(*p) for p in e['p']}: tiles[t]['r'].append([i, s['c'], s['f'], 0, s['lanes'], round(s['w'] * 10), 0, name(t, s['n']), e['a'], e['b'], rel(e['p'], t)])
C = 250
for k, p in G:
    for q in getattr(p, 'geoms', [p]):
        if q.geom_type != 'Polygon' or q.area < 12: continue
        q = q.simplify(.25); x0, z0, x1, z1 = q.bounds
        for i in range(math.floor(x0 / C), math.floor(x1 / C) + 1):
            for j in range(math.floor(z0 / C), math.floor(z1 / C) + 1):
                t = (i // 4, j // 4)
                if t not in tiles: continue
                c = q.intersection(box(i * C, j * C, i * C + C, j * C + C))
                for g in getattr(c, 'geoms', [c]):
                    if g.geom_type == 'Polygon' and g.area > 1: tiles[t]['g'].append([k, rel(g.exterior.coords[:-1], t)] + [rel(h.coords[:-1], t) for h in g.interiors])
for k, q in FENCES:
    for t in {key(*q.interpolate(.5, normalized=True).coords[0])}: tiles[t]['f'].append([k, rel(q.coords, t)])
tiles[key(*POND.centroid.coords[0])]['w'].append([rel(list(POND.exterior.coords)[:-1], key(*POND.centroid.coords[0]))])
for k, x, z, n, food in POI: t = key(x, z); tiles[t]['p'].append([k, *rel([(x, z)], t), name(t, n)] + ([food] if food else []))
os.makedirs(out + '/t', exist_ok=True); size = 0
for (i, j), q in tiles.items():
    a, b = (j * T // STEP) - j0, (i * T // STEP) - i0; n = T // STEP + 1; h = np.rint(H[a:a + n, b:b + n] * 100).astype(int); e = h.copy(); e[:, 1:] -= h[:, :-1]; e[1:, 0] -= h[:-1, 0]; q['h'] = dict(step=STEP, n=n, d=e.flatten().tolist())  # centimetres, each the difference to the one before it (the first of a row: to the row above)
    z = gzip.compress(json.dumps(q, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0); size += len(z); open(f'{out}/t/{i}_{j}.tile', 'wb').write(z)
r1 = lambda p: [round(v, 1) for v in p]; ring = [v for q in land.simplify(.6).exterior.coords[:-1] for v in r1(q)]; b0 = land.simplify(3)
json.dump([[x, z, 3, n, n] for x, z, n in [(0, -30, 'Tansy Harbour'), (-90, 60, 'Old Town'), (48, 58, 'Market Square'), (120, 60, 'Old Town'), (10, 180, 'High Street'), (-60, 190, 'St Brannoc’s'), (90, 330, 'Gorse Hill'), (-150, 300, 'Orchard End'), (446, 474, 'Signal Hill'), (330, 460, 'Signal Wood'), (620, 470, 'Signal Wood'), (770, 260, 'Long Strand'), (650, 90, 'Long Strand'), (330, -80, 'East Cliff'), (10, 690, 'South Bay'), (-120, 690, 'South Bay'), (150, 590, 'South Bay Camping'), (420, 730, 'South Cliff'), (820, 640, 'Gannet Head'), (-440, 440, 'Tansy Farm'), (-600, 420, 'Tansy Farm'), (-400, 600, 'Farm Coast'), (-920, 130, 'Lighthouse Point'), (-560, 90, 'Pebble Cove'), (-760, 60, 'North Cape'), (-300, 20, 'North Shore'), (0, 520, 'South Fields'), (-130, -160, 'West Mole'), (175, -140, 'East Mole')]], open(out + '/areas.json', 'w'), ensure_ascii=False, separators=(',', ':')); json.dump(dict(id='island', origin=[0, 0], tile=T, tiles=sorted(list(t) for t in tiles), nodes=len(nodes), edges=len(EDGES), coast=dict(land=[ring], base='grass', bed=DEEP, step=STEP, decks=[dict(k=d['k'], a=r1(d['a']), b=r1(d['b']), w=d['w'], y=list(d.get('y', (0, 0))), **({'n': d['n']} if 'n' in d else {})) for d in DECKS]), source='our own work'), open(out + '/index.json', 'w'), ensure_ascii=False, separators=(',', ':')); print('packed kB', round(size / 1000), 'index', os.path.getsize(out + '/index.json') // 1000)
# the shape of the island for whoever sees it from far away: heights every 40 m in decimetres, houses as boxes [x, z, half width, half depth, turn * 100, foot, top] in metres
F_ = 40; fx0, fz0, fx1, fz1 = [round(v / F_) for v in (land.bounds[0] - F_, land.bounds[1] - F_, land.bounds[2] + F_, land.bounds[3] + F_)]; W_ = unary_union([p for k, p in G if k == 1]) if any(k == 1 for k, _ in G) else None; hs, wood = [], []
for j in range(fz0, fz1 + 1):
    for i in range(fx0, fx1 + 1): x, z = i * F_, j * F_; hs.append(round(height(x, z) * 10) if land.buffer(12).contains(Point(x, z)) else -30); wood.append(1 if W_ is not None and W_.contains(Point(x, z)) else 0)
def obb(p): q = p.minimum_rotated_rectangle.exterior.coords; a, b, c = q[0], q[1], q[2]; w, d = math.dist(a, b), math.dist(b, c); m = p.centroid; return [round(m.x), round(m.y), round(w / 2, 1), round(d / 2, 1), round(math.atan2(-(b[1] - a[1]), b[0] - a[0]) * 100)]
json.dump(dict(step=F_, x0=fx0, z0=fz0, n=fx1 - fx0 + 1, m=fz1 - fz0 + 1, h=hs, wood=''.join(map(str, wood)), b=[obb(b['p']) + [round(height(b['p'].centroid.x, b['p'].centroid.y), 1), round(height(b['p'].centroid.x, b['p'].centroid.y) + b['h'], 1)] for b in B]), open(out + '/far.json', 'w'), separators=(',', ':'))
np.save(os.path.join(os.path.dirname(sys.argv[2]) if len(sys.argv) > 2 else '/tmp', 'H.npy'), H) if len(sys.argv) > 2 else None
if len(sys.argv) > 2:
    json.dump(dict(land=[list(land.exterior.coords)], roads=[[e['s']['c'], e['s']['w'], e['p']] for e in EDGES], houses=[[b['k'], list(b['p'].exterior.coords), b['n'] if b['n'] != -1 else ''] for b in B], greens=[[k, [list(q.exterior.coords) for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon']] for k, g in G], decks=[list(strip(d).exterior.coords) for d in DECKS], trees=TREES), open(sys.argv[2], 'w'))
sys.exit(1 if bad else 0)
