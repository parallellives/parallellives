"""City bus (12 m, low floor, doors on the right) and low-floor tram car (18 m, double ended, doors on both sides)."""
import copy, wheels, cabin as cb
from vlib import *
from car import Car, plate, _face

def flipz(L):
    """same artwork at the other end of the vehicle"""
    return [({'f': 'r', 'r': 'f'}.get(p[0], p[0]), p[1] if p[0] in 'fr' else -p[1], p[2] if p[0] != 't' else -p[2]) + tuple(p[3:]) for p in L]
rect = lambda z0, z1, y0, y1: [('s', z0, y0, 'c'), ('s', z1, y0, 'c'), ('s', z1, y1, 'c'), ('s', z0, y1, 'c')]

class Big(Car):
    def lining(s, m, floor, lod=False):
        """inner walls and ceiling with window and door openings"""
        S, W, T = s.S, s.W, s.T; z0, z1 = S['cab']; d = S.get('wall', .07)
        k = dict(tol=.02, angtol=40, minedge=.22, seed=1.2, rollw=0, invert=True, base='interior', base_wall=None, clean=.006, cleanang=45, cleanlen=9)
        g = s.outline.intersection(sbox(z1, floor, z0, 9)); g = Polygon(simplify(W, np.array(g.exterior.coords)[:-1], .008, 30, closed=True, maxlen=9)).buffer(0)
        for zc in S.get('arches', (S['zF'], S['zR'])):                  # not across the wheel openings
            a = np.radians(np.linspace(-30, 210, 40)); r = S['arch'] + .03; P = s.F.cast(np.stack([0 * a, S['wr'] + r * np.sin(a), zc + r * np.cos(a)], 1), [[1, 0, 0]]); g = g.difference(Polygon(simplify(W, W.inv(P), .01, 30, closed=True, maxlen=9)).buffer(0))
        for r in S.get('lining_cut', ()): g = g.difference(s.poly(r, .01, 40))
        R = [Region(p.simplify(.004), None, .012, 'interior', roll=False) for p in s.panes] + [Region(h, None, .055, 'trim', roll=False) for h in s.holes]
        trimmed(m, W, g, R, base_depth=d, **k)
        g = s.tout.intersection(sbox(0, z1, 2, z0)); g = Polygon(simplify(T, np.array(g.exterior.coords)[:-1], .008, 30, closed=True, maxlen=9)).buffer(0)
        trimmed(m, T, g, [], base_depth=d, **k)
    def sill(s, m, z0, z1, y, side=1):
        """threshold plate in a doorway: floor level out to the skin"""
        P, _ = s.surf('s', (z0 + z1) / 2, y + .02); x = P[0]
        box(m, 'chrome', (side * (x - .055), y - .012, (z0 + z1) / 2), (.105, .024, abs(z1 - z0)), faces=('+y', '+x', '-x'))
    def decal(s, m, mat, view, a0, a1, y0, y1, n=6, d=.004, side=1):
        """quad strip that follows the skin, uv 0..1; reads left to right when seen from outside"""
        A = np.linspace(a0, a1, n + 1); P, N, uv = [], [], []
        for i, a in enumerate(A):
            for j, y in enumerate((y0, y1)):
                p, nn = s.surf(view, abs(a) if view in 'fr' else a, y, d)
                if (view in 'fr' and a < 0) or side < 0: p = p * V(-1, 1, 1); nn = nn * V(-1, 1, 1)
                P.append(p); N.append(nn); uv.append((i / n, j))
        T = []
        for i in range(n): T += [(2*i, 2*i+2, 2*i+3), (2*i, 2*i+3, 2*i+1)]
        P, T = np.array(P), np.array(T); f = np.cross(P[T[0][1]] - P[T[0][0]], P[T[0][2]] - P[T[0][0]])
        if f @ N[0] < 0: T = T[:, ::-1]
        m.add(mat, P, N, T, uv)
    def leaf(s, w, y0, y1, d0=.024, d1=.052, low=.62, z=0.0, lower='paint'):
        """sliding door leaf in its own frame: origin on the floor line at the middle of the leaf, +X outside"""
        m = Mesh(); fr = .065; Y = [y0 + .008, y0 + low, y0 + low + .06, y1 - .34, y1 - .10, y1 - .008]; Z = [-w/2, -w/2 + fr, w/2 - fr, w/2]
        px = lambda y, d: s.surf('s', z, y)[0][0] - d; X0 = [px(y, d0) for y in Y]; X1 = [px(y, d1) for y in Y]
        for i in range(5):
            for j in range(3):
                mat = 'glass' if j == 1 and i in (2, 3) else lower if i == 0 else 'trim'
                q = [(X0[i], Y[i], Z[j]), (X0[i+1], Y[i+1], Z[j]), (X0[i+1], Y[i+1], Z[j+1]), (X0[i], Y[i], Z[j+1])]
                m.soup(mat, q, [(0, 1, 2, 3)], 20)
                if mat != 'glass': m.soup('trim', [(X1[i], Y[i], Z[j]), (X1[i+1], Y[i+1], Z[j]), (X1[i+1], Y[i+1], Z[j+1]), (X1[i], Y[i], Z[j+1])], [(3, 2, 1, 0)], 20)
            for j, sg in ((0, -1), (3, 1)):
                q = [(X0[i], Y[i], Z[j]), (X0[i+1], Y[i+1], Z[j]), (X1[i+1], Y[i+1], Z[j]), (X1[i], Y[i], Z[j])]; m.soup('trim', q, [(0, 1, 2, 3) if sg < 0 else (3, 2, 1, 0)], 20)
        for q in m.parts['trim']: pass
        m.parts = {k: [(P - V(0, y0, 0), N, T, uv) for P, N, T, uv in L] for k, L in m.parts.items()}
        return m
    def big_under(s, m, y, lod=False):
        """floor pan and wheel wells"""
        s.under(m, lod)

def pseat(m, x, y, z, ry=0, w=.44, leg=True, lite=False):
    """moulded passenger seat: shell (trim) with pads (seat). y = height of the hip point, faces +Z then turned by ry"""
    R = rot('y', ry); o = V(x, y, z); b = -.085
    def ext(mat, prof, ww, caps, close=True):
        n = len(prof); P = [R @ V(sx * ww / 2, py, pz) + o for sx in (-1, 1) for pz, py in prof]
        F = [(n + i, n + (i + 1) % n, (i + 1) % n, i) for i in range(n if close else n - 1)]
        for c in caps: F += [tuple(c), tuple(n + i for i in c[::-1])]
        m.soup(mat, P, F, 48)
    ext('trim', [(.30, b - .035), (.30, b - .010), (-.12, b - .035), (-.235, b + .60), (-.262, b + .60), (-.165, b - .065)], w, [(0, 1, 2, 5), (2, 3, 4, 5)])
    pad = [(.285, b - .012), (.265, b + .018), (-.06, b + .002), (-.115, b + .05), (-.205, b + .56), (-.228, b + .575), (-.135, b - .02)]
    ext('seat', pad[:6], w - .05, (), False) if lite else ext('seat', pad, w - .05, [(0, 1, 2, 6), (2, 3, 6), (3, 4, 5, 6)])
    if leg: box(m, 'trim', R @ V(0, b - .20, -.02) + o, (.05, .30, .16), R=R, faces=('-x', '+x', '-z', '+z'))

def floor(m, y, hw, xi, ends, boxes):
    """floor plate (uv in metres) that leaves out the wheel boxes: boxes = z ranges outside |x| > xi"""
    zz = [ends[0]] + [z for b in boxes for z in b] + [ends[1]]; Q = [(-xi, xi, *ends)] + [(sx * xi, sx * hw, a, b) for a, b in zip(zz[::2], zz[1::2]) for sx in (1, -1)]
    for x0, x1, a, b in Q:
        x0, x1 = min(x0, x1), max(x0, x1); q = [(x0, y, a), (x1, y, a), (x1, y, b), (x0, y, b)]; m.add('floor', q, [(0, 1, 0)] * 4, [(0, 1, 2), (0, 2, 3)], [(p[0], p[2]) for p in q])

def pole(m, x, y0, y1, z, r=.0165): tube(m, 'pole', [(x, y0, z), (x, y1, z)], r, 6, caps=False, crease=70)
def strap(m, x, y, z, along='z'):
    """hanging grab handle"""
    box(m, 'trim', (x, y - .075, z), (.006, .15, .028) if along == 'z' else (.028, .15, .006), faces=('-x', '+x') if along == 'z' else ('-z', '+z'))
    a = np.radians([90, 210, 330]); c = V(x, y - .195, z); tube(m, 'pole', [c + (V(0, .058 * math.sin(t), .058 * math.cos(t)) if along == 'z' else V(.058 * math.cos(t), .058 * math.sin(t), 0)) for t in a], .009, 3, closed=True, crease=70)

BIG_LOOK = dict(interior=((.42, .43, .44), 0, .65, 1), floor=((.085, .09, .10), 0, .7, 1), seat=((.035, .11, .24), 0, .85, 1))   # light public-transport interior
# =============================================================================================== TRAM
TRAM = dict(
    box=True, half=1.35, maxlen=9, top_y0=1.0, div_y=3.20, plan_kind='p', zF=5.1, zR=-5.1, arches=(), wr=.3, tw=.12, track=.72, arch=.3, flare=0, wa=.6, wzf=7.30, wzr=-7.30, q0=2.0, wRc=.9, wRq=1.0,
    plan=[(-9, 1.205), (-7.8, 1.243), (-6.8, 1.25), (0, 1.25), (6.8, 1.25), (7.8, 1.243), (9, 1.205)],
    low=[(.10, -.045), (.2, -.022), (.4, -.004), (.6, 0), (.9, 0), (1.3, 0), (2.0, -.020), (2.6, -.066), (3.0, -.118), (3.4, -.18)],
    up=[(-3, 0), (0, 0), (3, 0)], crease_y=[(-9, .98), (9, .98)], crease_k=[(-9, 0), (9, 0)],
    front=[(.12, 8.60), (.25, 8.79), (.45, 8.93), (.75, 8.995), (1.0, 8.990), (1.3, 8.930), (1.8, 8.765), (2.3, 8.530), (2.7, 8.295), (3.0, 8.085), (3.4, 7.77)],
    front_plan=[(0, 0), (.4, .030), (.8, .142), (1.1, .305), (1.25, .42)], r_front=[(.2, .36), (3, .42)], r_rear=[(.2, .36), (3, .42)],
    front_creases=[([(0, 1.06), (.6, 1.06), (1.0, 1.08), (1.3, 1.12)], .20, .08, .85, 1.15)], rear_creases=[([(0, 1.06), (.6, 1.06), (1.0, 1.08), (1.3, 1.12)], .20, .08, .85, 1.15)],
    top=[(-9, 3.30), (0, 3.30), (9, 3.30)], crown=[(-9, .030), (9, .030)], r_top=[(-9, .20), (9, .20)], bottom=[(-9, .24), (-7.4, .16), (7.4, .16), (9, .24)], floor_y=.19, under_cuts=[7.6, -7.6],
    hood_edge=[('f', 0, 3.13), ('f', .45, 3.125), ('f', .75, 3.10), (.95, 7.55), (1.00, 7.1), (1.01, 6.5)], deck_edge=[(1.01, -6.5), (1.00, -7.1), (.95, -7.55), ('r', .75, 3.10), ('r', .45, 3.125), ('r', 0, 3.13)],
    ditch=[(-9, .13), (9, .13)], ditch_lim=.62, front_z=8.99, rear_z=-8.99, cab=(7.12, -7.12), wall=.075, roll_z=99, _k=1.0, ctol=.0055, cang=38, tol=.0100, top_tol=.025, budget=99999,
    crease_rows=(), ribs=[], top_rows=[[(x, 7.2), (x, 0), (x, -7.2)] for x in (.93, .80)], focus=[], lod_pillar=.04, lod_curve=(.03, 60), lod_tol=.05, lod_min=.5)
TRAM['rear'] = [(y, -z) for y, z in TRAM['front']]; TRAM['rear_plan'] = TRAM['front_plan']
_DZ = 3.10; _DW = 1.36; _FL = .350; _DT = 2.42
_mask = [('f', 0, 1.165, 'c'), ('f', .60, 1.165), ('f', 1.02, 1.215), ('s', 8.05, 1.30), ('s', 7.50, 1.36, 'c'), ('s', 7.42, 1.45), ('s', 7.42, 2.60), ('s', 7.50, 2.72, 'c'), ('s', 7.62, 2.79), ('f', 1.03, 2.905), ('f', .80, 2.985), ('f', .50, 3.018), ('f', .25, 3.028), ('f', 0, 3.03, 'c')]
_hdr = ([('f', 0, 2.885), ('f', .45, 2.875), ('f', .85, 2.83), ('f', 1.05, 2.77), ('s', 7.7, 2.70), ('s', 7.3, 2.60)], .125)
_apil = ([('s', 8.16, 1.10), ('s', 8.02, 1.80), ('s', 7.80, 2.40), ('s', 7.58, 2.9)], .045)
_band = rect(7.20, -7.20, 1.04, 2.60)
_side_p = [([('s', z, .9), ('s', z, 2.8)], w) for z, w in ((5.55, .055), (3.98, .10), (2.22, .10), (.75, .055), (-.75, .055), (-2.22, .10), (-3.98, .10), (-5.55, .055))]
def _face_t(f):
    g = (lambda L: L) if f > 0 else flipz
    return [('intake', g([('f', .42, .800, 'c'), ('f', .80, .815), ('f', 1.02, .845), ('s', 8.22, .885, 'c'), ('s', 8.25, .960, 'c'), ('f', 1.02, .975), ('f', .80, .968), ('f', .46, .962, 'c')]), .040,
            [('light_head', .010, .010, g([('f', .46, .940), ('f', .80, .946), ('f', 1.02, .953), ('s', 8.26, .940)])), ('light_tail', .012, .012, g([('f', .42, .820), ('f', .80, .835), ('f', 1.02, .865), ('s', 8.25, .905)]))]),
        ('patch', g([('f', 0, .30, 'c'), ('f', .55, .30), ('f', .66, .36), ('f', .62, .56, 'c'), ('f', 0, .56, 'c')]), 'trim', -.012, ),
        ('hole', g(rect(6.44, 4.48, .177, .520)), .060), ('patch', g(rect(7.12, 6.44, .177, .33)), 'trim', 0, 'x'), ('patch', g(rect(4.48, 0, .177, .33)), 'trim', 0, 'x')]
TRAM['art'] = dict(
    bands=[(_mask, [_apil, _hdr], .055), (flipz(_mask), [(flipz(_apil[0]), .045), (flipz(_hdr[0]), _hdr[1])], .055), (_band, _side_p, .030)], rolled=0,
    seams=[[('s', z, .30), ('s', z, 1.035)] for z in (6.95, 4.02, 2.18, .7, -.7, -2.18, -4.02, -6.95)] + [[('s', 7.30, .62), ('s', 8.2, .64), ('f', .9, .64), ('f', 0, .64)], flipz([('s', 7.30, .62), ('s', 8.2, .64), ('f', .9, .64), ('f', 0, .64)]), [('s', 7.30, .20), ('s', 7.30, 3.13)], [('s', -7.30, .20), ('s', -7.30, 3.13)]],
    top_seams=[[(0, z), (.99, z)] for z in (7.3, -7.3)], soft=[[('s', 7.2, y), ('s', 0, y), ('s', -7.2, y)] for y in (.30, .46, 2.74, 2.92, 3.02, 3.08, 3.12)], face=_face_t(1) + _face_t(-1))
TRAM['lining_cut'] = [rect(6.45, 4.47, .1, .53), rect(-4.47, -6.45, .1, .53)]
TRAM['doors_L'] = TRAM['doors_R'] = [(c + _DW / 2, c - _DW / 2, _FL, _DT) for c in (_DZ, -_DZ)]

def tram(fn='tram.glb'):
    import time; t0 = time.time(); S = TRAM; C = Big(S); body = Mesh(); fl = _FL; hw = 1.165
    h = Mesh(); C.sheets(h); a = h.tris(); C.lining(h, fl); b = h.tris(); C.under(h)
    for c in (_DZ, -_DZ): C.sill(h, c + _DW / 2, c - _DW / 2, fl)
    body.merge(h); body.merge(h, flipx=True); print('skin', a, 'lining', b - a, {k: h.tris(k) for k in h.parts})
    m = body; E = {}
    # floor (uv in metres), stops at the cab walls
    floor(m, fl, hw, .69, (7.12, -7.12), ((6.93, 3.97), (-3.97, -6.93)))
    ns = 0
    for ez in (1, -1):
        for sx in (1, -1):
            box(m, 'interior', (sx * .925, fl + .135, ez * 5.45), (.49, .27, 2.96), faces=('+y', '-x' if sx > 0 else '+x', '-z', '+z')); box(m, 'trim', (sx * 1.186, .44, ez * 5.46), (.004, .20, 2.02), faces=('+x' if sx > 0 else '-x',))       # wheel boxes under the seats
            box(m, 'floor', (sx * .925, fl + .272, ez * 5.45), (.49, .004, 2.96), faces=('+y',))
            for i in range(6):                                                                          # back to the wall, facing the aisle
                z = ez * (4.25 + .484 * i); pseat(m, sx * .905, fl + .27 + .44, z, -90 * sx, leg=False, lite=True); ns += 1; E[f'seat_{ns}'] = ((sx * .905, fl + .71, z), -90 * sx)
        m.soup('interior', C.section(ez * 7.13, .04, fl, 3.16, 9), [tuple(range(18))[::-ez]], 30); m.soup('interior', C.section(ez * 7.16, .04, fl, 3.16, 9), [tuple(range(18))[::ez]], 30); box(m, 'glass', (0, 1.72, ez * 7.108), (.62, .95, .004), faces=('-z' if ez > 0 else '+z',))
        for x in (-.40, .40): box(m, 'trim', (x, 1.40, ez * 7.112), (.012, 2.06, .006), faces=('-z' if ez > 0 else '+z', '-x', '+x'))
        # passenger display over the cab door
        zz = ez * 7.06; box(m, 'trim', (0, 2.62, ez * 7.085), (1.04, .20, .05)); w2, u = .49, ez
        m.add('sign', [(w2 * u, 2.54, zz), (-w2 * u, 2.54, zz), (-w2 * u, 2.70, zz), (w2 * u, 2.70, zz)], [(0, 0, -ez)] * 4, [(0, 1, 2), (0, 2, 3)] , [(0, 0), (1, 0), (1, 1), (0, 1)])
        # cab: desk, seat, back wall
        cb.loft_x(m, 'interior', [(ez * z, y) for z, y in ((7.72, 1.10), (8.35, 1.16), (8.62, 1.10), (8.62, .60), (8.05, .60), (7.80, .95))], (-1.02, -.7, .7, 1.02), 40)
        box(m, 'interior', (0, .47, ez * 7.85), (2.0, .01, 1.42), faces=('+y',));
        t = Mesh(); cb.seat(t, 0, 1.02, 7.62, .50, 'seat', recline=8); m.merge(t, R=rot('y', 0 if ez > 0 else 180))
        box(m, 'trim', (0, 1.22, ez * 8.10), (.5, .12, .05), .015)
    for sx in (1, -1):                                                                                  # seats between the doors
        for z in (2.02, 1.53, 1.04, -1.04, -1.53, -2.02):
            pseat(m, sx * .905, fl + .45, z, -90 * sx); ns += 1; E[f'seat_{ns}'] = ((sx * .905, fl + .45, z), -90 * sx)
        # standing bay in the middle: padded lean rail
        tube(m, 'pole', [(sx * 1.10, 1.22, .70), (sx * 1.02, 1.22, .64), (sx * 1.02, 1.22, -.64), (sx * 1.10, 1.22, -.70)], .016, 6, crease=70)
        # ceiling rails and straps
        tube(m, 'pole', [(sx * .52, 2.33, 6.95), (sx * .52, 2.33, 0), (sx * .52, 2.33, -6.95)], .0165, 6, crease=70)
        for z in (6.2, 5.0, 2.6, 1.7, .9, -.9, -1.7, -2.6, -5.0, -6.2): strap(m, sx * .52, 2.325, z)
        for z in (6.95, 3.9, 2.3, 0, -2.3, -3.9, -6.95): tube(m, 'pole', [(sx * .52, 2.33, z), (sx * .52, 3.14, z)], .012, 4, caps=False, crease=95)
        for ez in (1, -1):
            for z in (ez * 3.93, ez * 2.27):                                                            # screens beside the doors
                box(m, 'glass', (sx * .94, 1.32, z), (.40, .92, .010), faces=('-z', '+z')); pole(m, sx * .72, fl, 2.95, z)
                tube(m, 'pole', [(sx * .72, 1.80, z), (sx * 1.13, 1.80, z)], .013, 5, caps=False, crease=70)
        for z in (5.45,): 
            for ez in (1, -1): pole(m, sx * .62, fl, 2.98, ez * z)
    for z in (3.10, -3.10): pole(m, 0, fl, 3.18, z, .019)
    for sx in (1, -1):                                                                                  # ceiling light strips
        box(m, 'light_head', (sx * .78, 3.035, 0), (.09, .012, 13.6), faces=('-y',)); box(m, 'trim', (sx * .78, 3.043, 0), (.13, .012, 13.7), faces=('-y', '-x', '+x'))
    # bogies
    for ez in (1, -1):
        for dz in (.62, -.62):
            for sx in (1, -1):
                w = Mesh(); lathe(w, 'trim', [(.045, .0), (.034, .245)], 22, 35); lathe(w, 'chrome', [(.052, .243), (.052, .298), (-.01, .298)], 22, 35); m.merge(w, flipx=sx < 0, at=(sx * 1.05, .300, ez * 5.46 + dz))
        for sx in (1, -1):
            box(m, 'trim', (sx * 1.02, .36, ez * 5.46), (.10, .13, .60)); box(m, 'trim', (sx * 1.09, .43, ez * 5.46), (.05, .10, 1.7))
        box(m, 'trim', (0, .340, ez * 5.46), (1.36, .004, 1.98), faces=('-y',)); box(m, 'trim', (0, .30, ez * 5.46 + .0), (1.75, .20, 1.98), faces=('-x', '+x'))
        for zz, fc in ((5.46 + .99, '-z'), (5.46 - .99, '+z')): box(m, 'trim', (0, .26, ez * zz), (2.36, .165, .01), faces=(('-z', '+z')[fc == '+z'] if ez > 0 else ('+z', '-z')[fc == '+z'],))
    # roof equipment and pantograph
    for z, l, h2, w in ((4.6, 3.2, .30, 1.62), (.2, 3.4, .34, 1.70), (-5.2, 2.4, .28, 1.60)):
        box(m, 'paint', (0, 3.27 + h2 / 2, z), (w, h2, l), .06, n=1); 
        for q in (-.3, .3): box(m, 'trim', (0, 3.275 + h2, z + q * l), (w * .72, .012, l * .28), faces=('+y',))
    pz = -2.7; box(m, 'trim', (0, 3.34, pz), (1.1, .07, 1.0)); 
    for sx in (.38, -.38): tube(m, 'trim', [(sx, 3.40, pz + .35), (sx * .8, 3.86, pz - .60), (sx * .7, 4.22, pz + .20)], .020, 5, crease=40)
    for z in (.10, .30): tube(m, 'trim', [(-.86, 4.13, pz + z), (-.62, 4.24, pz + z), (.62, 4.24, pz + z), (.86, 4.13, pz + z)], .014, 4, crease=60)
    # signs, indicators, wipers
    C.decal(m, 'sign', 'f', -.60, .60, 2.79, 2.975, 6); C.decal(m, 'sign', 'r', .60, -.60, 2.79, 2.975, 6)
    for sx in (1, -1):
        a, b2 = (.98, .02) if sx > 0 else (.02, .98)
        C.decal(m, 'sign', 's', .55, -.55, 2.36, 2.56, 1, .003) if sx > 0 else C.decal(m, 'sign', 's', -.55, .55, 2.36, 2.56, 1, .003, side=-1)
        for ez in (1, -1):
            P, N = C.surf('s', ez * 7.42, .92, .002); box(m, 'light_ind', P * V(sx, 1, 1), (.012, .035, .13), 0, faces=('+x', '-x', '+y', '-y'))
            P, N = C.surf('s', ez * 7.62, 1.62, .05); tube(m, 'trim', [P * V(sx, 1, 1) + V(-sx * .05, 0, 0), P * V(sx, 1, 1) + V(sx * .07, .02, ez * .05)], .013, 4); box(m, 'trim', P * V(sx, 1, 1) + V(sx * .10, .02, ez * .06), (.13, .27, .06), .02)
    for v, ez in (('f', 1), ('r', -1)):
        for x0, x1 in ((.10, .62), (-.55, -.02)):
            pts = []
            for x, y in ((x0, 1.20), (x0 * .6 + x1 * .4, 1.50), (x1, 1.92)):
                P, N = C.surf(v, abs(x), y, .018); pts.append(P * V(1 if x >= 0 else -1, 1, 1))
            tube(m, 'trim', pts, (.012, .010, .006), 4)
    # ------------------------------------------------ lod
    for it in range(8):
        lod = Mesh(); h = Mesh(); C.sheets(h, lod=True); C.under(h, True); lod.merge(h); lod.merge(h, flipx=True)
        for sx in (1, -1): box(lod, 'interior', (sx * .92, .80, 0), (.48, .10, 13.8), faces=('+y', '-x', '+x')); box(lod, 'seat', (sx * 1.10, 1.02, 0), (.06, .5, 12), faces=('-x', '+x', '+y'))
        box(lod, 'floor', (0, fl, 0), (2.3, .01, 14.2), faces=('+y',))
        for ez in (1, -1): box(lod, 'interior', (0, 1.6, ez * 7.13), (2.2, 2.5, .02), faces=('-z', '+z'))
        for z, l, h2, w in ((4.6, 3.2, .30, 1.62), (.2, 3.4, .34, 1.70), (-5.2, 2.4, .28, 1.60)): box(lod, 'paint', (0, 3.27 + h2 / 2, z), (w, h2, l), faces=('+y', '-x', '+x', '-z', '+z'))
        box(lod, 'interior', (0, 3.05, 0), (2.0, .01, 14.2), faces=('-y',))
        for v, a, b2 in (('f', -.60, .60), ('r', .60, -.60)): C.decal(lod, 'sign', v, a, b2, 2.79, 2.975, 2, .012)
        for v in 'fr':
            for a, b2 in ((.46, 1.0), (-.46, -1.0)): C.decal(lod, 'light_head', v, a, b2, .925, .962, 2, .012); C.decal(lod, 'light_tail', v, a, b2, .815, .855, 2, .012)
        if lod.tris() <= 1195: break
        c = S['lod_curve']; S['lod_curve'] = (c[0] * 1.2, c[1] * 1.05); S['lod_tol'] *= 1.25; S['lod_min'] *= 1.15
    sign_tex('8  HARBOUR'); PREVIEW.update(BIG_LOOK); sc = Scene(); sc.mesh('body', body); sc.mesh('lod1', lod)
    lw = _DW / 2 - .004; L = C.leaf(lw, fl, _DT); LR = Mesh().merge(L, flipx=True); d = {}
    for i, c in enumerate((_DZ, -_DZ), 1):
        for nm, sx in (('L', 1), ('R', -1)):
            E[f'door_{nm}{i}'] = ((sx * 1.25, fl, c), 90 * sx)
            for k, o in (('a', 1), ('b', -1)):
                ob = sc.mesh(f'leaf_{nm}{i}{k}', L if sx > 0 else LR, at=(0, fl, c + o * _DW / 4), data=d.get(sx)); d[sx] = ob.data
    j = 0
    for z in (6.2, 4.6, 3.1, 1.9, .55, -.55, -1.9, -3.1, -4.6, -6.2):
        for x in ((.25, -.25) if abs(z) != 3.1 else (.42, -.42)): j += 1; E[f'stand_{j}'] = ((x, fl, z), 0)
    E['seat_driver'] = ((0, 1.02, 7.62), 0); E['lamp_L'] = ((.80, .93, 8.86), 0); E['lamp_R'] = ((-.80, .93, 8.86), 0)
    for k, (p, r) in E.items(): sc.empty(k, p, roty=r)
    print({k: body.tris(k) for k in body.parts}, 'leaf', L.tris(), 'lod', lod.tris(), round(time.time() - t0, 1), 's'); return sc.export(fn)

# =============================================================================================== BUS
BFL = .34; B1, B2 = (4.72, 1.20), (.55, 1.28)
BUS = dict(
    box=True, half=1.35, maxlen=9, top_y0=1.0, div_y=2.985, plan_kind='p', zF=3.30, zR=-2.65, wr=.480, tw=.285, track=1.115, arch=.560, flare=0, rim_r=.292, wa=.6, wzf=5.30, wzr=-5.35, q0=2.0, wRc=.8, wRq=1.0,
    plan=[(-6, 1.262), (-5.2, 1.275), (0, 1.275), (5.0, 1.275), (6, 1.245)],
    low=[(.25, -.050), (.35, -.022), (.5, -.005), (.7, 0), (1.0, 0), (1.6, 0), (2.2, -.012), (2.7, -.044), (3.0, -.084), (3.3, -.14)],
    up=[(-3, 0), (0, 0), (3, 0)], crease_y=[(-9, .98), (9, .98)], crease_k=[(-9, 0), (9, 0)],
    front=[(.25, 5.880), (.35, 5.935), (.5, 5.978), (.75, 6.0), (1.0, 5.996), (1.5, 5.962), (2.1, 5.895), (2.6, 5.815), (2.9, 5.752), (3.2, 5.67)],
    front_plan=[(0, 0), (.4, .012), (.8, .058), (1.1, .128), (1.3, .20)], r_front=[(.2, .20), (3, .22)], r_rear=[(.2, .15), (3, .14)],
    rear=[(.25, -5.90), (.40, -5.965), (.6, -5.995), (.9, -6.0), (1.6, -5.990), (2.4, -5.955), (2.9, -5.915), (3.2, -5.885)], rear_plan=[(0, 0), (.6, .006), (1.0, .022), (1.3, .045)],
    front_creases=[([(0, .565), (.6, .565), (1.0, .575), (1.3, .59)], .18, .06, .85, 1.10)],
    top=[(-9, 3.05), (0, 3.05), (9, 3.05)], crown=[(-9, .026), (9, .026)], r_top=[(-9, .15), (9, .15)], bottom=[(-6, .36), (-4.2, .27), (4.4, .27), (6, .31)], floor_y=.285, under_cuts=[5.0, -4.2, -5.2],
    hood_edge=[('f', 0, 3.005), ('f', .6, 3.000), ('f', .95, 2.975), (1.075, 5.42), (1.085, 5.0), (1.085, 4.4)], deck_edge=[(1.085, -4.6), (1.085, -5.4), ('r', 1.08, 2.965), ('r', .90, 2.985), ('r', .5, 3.0), ('r', 0, 3.005)],
    ditch=[(-9, .09), (9, .09)], front_z=6.0, rear_z=-6.0, cab=(5.55, -5.62), wall=.07, roll_z=99, ctol=.004, tol=.006, top_tol=.02, budget=99999,
    crease_rows=(), ribs=[], top_rows=[[(x, 5.3), (x, 0), (x, -5.4)] for x in (1.01, .90)], focus=[], lod_pillar=.04, lod_curve=(.03, 60), lod_tol=.05, lod_min=.5, lod_out=.028)
_vp = lambda z, w: ([('s', z, .9), ('s', z, 2.9)], w)
_fm = [('f', 0, 1.035, 'c'), ('f', .8, 1.035), ('f', 1.07, 1.055), ('s', 5.62, 1.10, 'c'), ('s', 5.56, 1.25), ('s', 5.52, 2.70), ('s', 5.56, 2.84, 'c'), ('f', 1.06, 2.90), ('f', .8, 2.925), ('f', 0, 2.935, 'c')]
_fh = ([('f', 0, 2.795), ('f', .8, 2.785), ('f', 1.06, 2.765), ('s', 5.6, 2.75), ('s', 5.45, 2.74)], .150)
_rw = [('r', 0, 1.74, 'c'), ('r', .80, 1.74, 'c'), ('r', .90, 1.76), ('r', .965, 1.84), ('r', .965, 2.80), ('r', .90, 2.87), ('r', .80, 2.89, 'c'), ('r', 0, 2.89, 'c')]
_rh = ([('r', 0, 2.775), ('r', .35, 2.775), ('r', .7, 2.773), ('r', .95, 2.770), ('r', 1.08, 2.768)], .130)
_hop = ([('s', 3.98, 2.27), ('s', -5.3, 2.27)], .011)
_bsk = [('s', .30, 0)]
BUS['art'] = dict(rolled=0,
    bands=[(_fm, [_fh], .045), (_rw, [_rh], .040), (rect(5.36, 4.16, 1.00, 2.62), [], .040), (rect(4.06, -5.42, 1.12, 2.62), [_vp(z, .050) for z in (2.55, 1.02, -.52, -2.05, -3.65)] + [_hop], .030)],
    bands_R=[(_fm, [_fh], .045), (_rw, [_rh], .040), (rect(5.42, -5.42, 1.12, 2.62), [_vp(4.72, .69), _vp(.55, .73), _vp(2.55, .050)] + [_vp(z, .050) for z in (-1.75, -3.4)] + [_hop], .030)],
    seams=[[('s', z, .29), ('s', z, 1.09)] for z in (4.08, -1.98, -3.36, -4.4)] + [[('s', 5.45, .29), ('s', 5.45, 2.99)], [('s', -5.50, .37), ('s', -5.50, 2.99)],
        [('s', -3.36, .93), ('s', -5.50, .93)], [('r', 0, 1.56), ('r', .96, 1.56, 'c'), ('r', .965, .64, 'c'), ('r', 0, .635)], [('s', 5.45, .60), ('s', 5.62, .605), ('f', 1.02, .60)]],
    seams_L=[[('s', 2.62, .93), ('s', -1.98, .93)]] + [[('s', z, .28), ('s', z, .93)] for z in (2.62, 1.5, .35, -.8)], seams_R=[[('s', 2.62, .93), ('s', 1.24, .93)], [('s', -.14, .93), ('s', -1.98, .93)]] + [[('s', z, .28), ('s', z, .93)] for z in (2.62, 1.9, -.95)],
    top_seams=[[(0, z), (1.08, z)] for z in (5.42, -5.45)], soft=[[('s', 5.3, y), ('s', 0, y), ('s', -5.35, y)] for y in (.36, .50, 2.74, 2.86, 2.92, 2.965, 2.988)] + [[('r', x, .60), ('r', x, 1.7), ('r', x, 2.93)] for x in (1.105, 1.165, 1.213)] + [[('s', z, .60), ('s', z, 1.7), ('s', z, 2.93)] for z in (-5.885, -5.81)],
    projectors=[(.800, .735, .052, 'light_head', 'chrome'), (.955, .742, .052, 'light_head', 'chrome')], proj_depth=.035,
    face=[
        ('head', [('f', .62, .655, 'c'), ('f', .90, .650), ('f', 1.10, .668), ('s', 5.60, .700, 'c'), ('s', 5.56, .835, 'c'), ('f', 1.10, .845), ('f', .90, .838), ('f', .68, .825, 'c')], .055,
            [('light_head', .012, [('f', .62, .818, 'c'), ('f', .90, .828), ('f', 1.10, .836), ('s', 5.57, .826), ('s', 5.575, .800, 'c'), ('f', 1.10, .812), ('f', .90, .804), ('f', .62, .796, 'c')]),
             ('light_ind', .020, [('s', 5.70, .705, 'c'), ('s', 5.60, .712, 'c'), ('s', 5.59, .790, 'c'), ('s', 5.69, .795, 'c')])]),
        ('intake', [('f', 0, .850, 'c'), ('f', .44, .850, 'c'), ('f', .52, .895), ('f', .50, .945, 'c'), ('f', 0, .950, 'c')], .035, [('trim', .008, .008, [('f', 0, y), ('f', .56, y)]) for y in (.882, .918)]),
        ('patch', [('f', 0, .325, 'c'), ('f', .8, .325), ('f', 1.02, .33), ('s', 5.55, .305, 'c'), ('s', 5.55, .40, 'c'), ('f', 1.08, .425), ('f', .8, .430), ('f', 0, .430, 'c')], 'trim', -.006),
        ('intake', [('r', 0, .74, 'c'), ('r', .84, .74, 'c'), ('r', .84, 1.20, 'c'), ('r', 0, 1.20, 'c')], .035, [('trim', .016, .006, [('r', 0, y), ('r', .9, y)]) for y in (.785, .845, .905, .965, 1.025, 1.085, 1.145)]),
        ('patch', [('r', 0, .375, 'c'), ('r', .8, .375), ('r', 1.12, .372), ('s', -5.55, .345, 'c'), ('s', -5.55, .46, 'c'), ('r', 1.13, .555), ('r', .8, .56), ('r', 0, .56, 'c')], 'trim', -.010),
        ('tail', [('r', 1.030, .80, 'c'), ('r', 1.15, .80), ('r', 1.195, .82, 'c'), ('r', 1.195, 1.52, 'c'), ('r', 1.15, 1.55), ('r', 1.030, 1.55, 'c')],
            [('light_ind', .004, [('r', 1.0, 1.30, 'c'), ('r', 1.22, 1.30, 'c'), ('r', 1.22, 1.43, 'c'), ('r', 1.0, 1.43, 'c')]), ('chrome', .004, [('r', 1.0, 1.04, 'c'), ('r', 1.22, 1.04, 'c'), ('r', 1.22, 1.15, 'c'), ('r', 1.0, 1.15, 'c')])])])
BUS['doors_R'] = [(c + w / 2, c - w / 2, BFL, 2.44) for c, w in (B1, B2)]

def bus(fn='bus.glb'):
    import time; t0 = time.time(); S = BUS; C = Big(S); body = Mesh(); fl = BFL; hw = 1.20; E = {}; m = body
    for sd in (1, -1):
        h = Mesh(); C.sheets(h, side=sd); a = h.tris(); C.lining(h, fl); C.under(h); C.parts(h); print('half', sd, a, h.tris() - a)
        if sd < 0:
            for c, w in (B1, B2): C.sill(h, c + w / 2, c - w / 2, fl)
        body.merge(h, flipx=sd < 0)
    floor(m, fl, hw, .72, (5.62, -5.62), ((3.92, 2.68), (-2.03, -3.27)))
    for zc in (3.30, -2.65):
        for sx in (1, -1): box(m, 'interior', (sx * .96, .72, zc), (.50, .78, 1.24), faces=('+y', '-x' if sx > 0 else '+x', '-z', '+z'))
    box(m, 'interior', (0, 1.02, -5.32), (2.40, 1.38, .60), faces=('+z', '+y')); box(m, 'floor', (0, fl + .11, -4.36), (2.40, .22, 1.36), faces=('+y', '+z'))
    ns = 0
    def put(x, y, z, ry=0, leg=True):
        nonlocal ns
        pseat(m, x, y, z, ry, leg=leg); ns += 1; E[f'seat_{ns}'] = ((x, y, z), ry)
    for z in (2.18, 1.43, .68, -.07, -.82, -1.57):
        for x in (.94, .48): put(x, fl + .46, z)
    for z in (2.18, 1.50, -.82, -1.57):
        for x in (-.94, -.48): put(x, fl + .46, z)
    for z in (-3.62,):
        for x in (.94, .48, -.94, -.48): put(x, fl + .46, z)
    for x in (.96, .48, 0, -.48, -.96): put(x, fl + .22 + .46, -4.70, leg=False)
    box(m, 'interior', (0, fl + .33, -4.74), (2.40, .22, .56), faces=('+y', '+z'))
    # driver's place
    box(m, 'interior', (.72, fl + .10, 4.86), (.94, .20, 1.42), faces=('+y', '-x', '-z'))
    cb.loft_x(m, 'interior', [(5.14, 1.10), (5.34, 1.14), (5.62, 1.12), (5.62, .5), (5.30, .5), (5.20, .92)], (.12, .3, 1.1, 1.19), 40)
    cb.loft_x(m, 'interior', [(5.42, 1.00), (5.62, 1.02), (5.62, .5), (5.46, .5)], (-1.15, .12), 40)
    box(m, 'trim', (.70, 1.17, 5.32), (.42, .08, .16), .03); cb.steering(m, (.70, 1.13, 5.06), .225, 62); cb.seat(m, .70, 1.02, 4.62, .50, 'seat', recline=8)
    box(m, 'interior', (.72, 1.10, 4.10), (.94, 1.50, .035), faces=('+z', '-z', '-x')); box(m, 'glass', (.72, 2.20, 4.10), (.94, .66, .012), faces=('+z', '-z')); pole(m, .25, fl, 2.95, 4.10)
    box(m, 'glass', (.25, 1.55, 4.62), (.012, .80, .92), faces=('+x', '-x')); box(m, 'interior', (.25, .82, 4.62), (.03, .64, .92), faces=('+x', '-x', '+y'))
    for sx in (1, -1):
        z0 = 3.9; tube(m, 'pole', [(sx * .45, 2.29, z0), (sx * .45, 2.29, 0), (sx * .45, 2.29, -4.9)], .0165, 6, crease=70)
        for z in (3.9, 2.5, 1.1, -.45, -1.95, -3.3, -4.9): tube(m, 'pole', [(sx * .45, 2.29, z), (sx * .45, 2.95, z)], .012, 4, caps=False, crease=95)
        for z in (3.3, 2.9, 1.8, .85, .2, -1.2, -2.4, -2.9): strap(m, sx * .45, 2.285, z)
        for z in (2.52, 1.09, -.42, -1.95, -3.30): pole(m, sx * .245, fl, 2.95, z)
        box(m, 'light_head', (sx * .80, 2.90, -.2), (.10, .012, 9.4), faces=('-y',)); box(m, 'trim', (sx * .80, 2.908, -.2), (.14, .012, 9.5), faces=('-y', '-x', '+x'))
    for z in (4.03, 1.27, -.17): box(m, 'glass', (-.92, 1.30, z), (.46, .90, .010), faces=('-z', '+z')); pole(m, -.68, fl, 2.93, z)
    box(m, 'trim', (0, 2.74, 5.50), (1.9, .30, .06), faces=('-z', '-y'))
    m.add('sign', [(.45, 2.66, 5.465), (-.45, 2.66, 5.465), (-.45, 2.82, 5.465), (.45, 2.82, 5.465)], [(0, 0, -1)] * 4, [(0, 1, 2), (0, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    # roof units
    for z, l, h2, w in ((1.55, 3.9, .24, 1.86), (-2.95, 2.3, .27, 1.70)):
        box(m, 'paint', (0, 3.02 + h2 / 2, z), (w, h2, l), .06)
        for q in (-.3, 0, .3): box(m, 'trim', (0, 3.027 + h2, z + q * l), (w * .7, .012, l * .20), faces=('+y',))
    # signs, plates, lamps, mirrors, wipers
    C.decal(m, 'sign', 'f', -.76, .76, 2.68, 2.90, 6); C.decal(m, 'sign', 'r', .40, -.40, 2.68, 2.86, 2); C.decal(m, 'sign', 's', 3.05, 3.95, 2.33, 2.57, 1, .003, side=-1)
    for y, v in ((.500, 'f'), (.655, 'r')): P, N = C.surf(v, 0, y, .014); plate(m, P, N)
    for sx in (1, -1):
        for z in (4.02, 1.2 if sx > 0 else -1.0, -4.45): P, N = C.surf('s', z, .60, .003); box(m, 'light_ind', P * V(sx, 1, 1), (.014, .035, .11), faces=('+x', '-x', '+y', '-y'))
        for v in 'fr': P, N = C.surf(v, .92, 2.952 if v == 'f' else 2.93, .004); box(m, 'light_ind' if v == 'f' else 'light_tail', P * V(sx, 1, 1), (.10, .025, .03), faces=('+y', '-y', '+z', '-z'))
        a = V(sx * 1.13, 2.80, 5.74); q = V(sx * 1.38, 2.62, 6.02) if sx < 0 else V(sx * 1.42, 2.34, 5.90)                                # mirror arms
        tube(m, 'trim', [a, (a + q) / 2 + V(sx * .06, .10, .06), q], .020, 6); c = q - V(0, .22, .01); box(m, 'trim', c, (.21, .40, .11), .045, n=2)
        box(m, 'chrome', c - V(0, 0, .0565), (.165, .34, .002), faces=('-z',))
    for x0, x1 in ((.08, .78), (-.86, -.16)):
        pts = []
        for x, y in ((x0, 1.075), (x0 * .55 + x1 * .45, 1.36), (x1, 1.72)):
            P, N = C.surf('f', abs(x), y, .020); pts.append(P * V(1 if x >= 0 else -1, 1, 1))
        tube(m, 'trim', pts, (.014, .011, .007), 4)
    # leaves: two per door
    leaves = [(f'leaf_R{i}{k}', c + o * w / 4, w) for i, (c, w) in enumerate((B1, B2), 1) for k, o in (('a', 1), ('b', -1))]
    for it in range(9):
        lod = Mesh()
        for sd in (1, -1): h = Mesh(); C.sheets(h, lod=True, side=sd); C.under(h, True); lod.merge(h, flipx=sd < 0)
        box(lod, 'floor', (0, fl, 0), (2.3, .01, 11), faces=('+y',)); box(lod, 'interior', (0, 2.93, 0), (2.1, .01, 11), faces=('-y',))
        for x in (.72, -.72): box(lod, 'seat', (x, 1.0, -.8 if x > 0 else -2.7), (.9, .55, 6.0 if x > 0 else 3.8), faces=('+y', '-x', '+x', '+z', '-z'))
        for z, l, h2, w in ((1.55, 3.9, .24, 1.86), (-2.95, 2.3, .27, 1.70)): box(lod, 'paint', (0, 3.02 + h2 / 2, z), (w, h2, l), faces=('+y', '-x', '+x', '-z', '+z'))
        C.decal(lod, 'sign', 'f', -.76, .76, 2.68, 2.90, 2, .012)
        wl = wheels.wheel_lod(S['wr'], S['tw'], S['rim_r'], 14)
        for zc in (S['zF'], S['zR']):
            for sg in (1, -1): lod.merge(wl, flipx=sg < 0, at=(sg * (S['track'] + S['lod_out']), S['wr'], zc))
        if lod.tris() <= 1195: break
        c = S['lod_curve']; S['lod_curve'] = (c[0] * 1.2, c[1] * 1.05); S['lod_tol'] *= 1.25; S['lod_min'] *= 1.15
    sign_tex('12  OLD TOWN'); plate_tex(); PREVIEW.update(BIG_LOOK); sc = Scene(); sc.mesh('body', body); sc.mesh('lod1', lod); d = {}
    for nm, z, w in leaves:
        if w not in d: L = Mesh().merge(C.leaf(w / 2 - .004, fl, 2.44, z=.5), flipx=True); d[w] = sc.mesh(nm, L, at=(0, fl, z)).data
        else: sc.mesh(nm, None, at=(0, fl, z), data=d[w])
    WF, WR = wheels.wheel(S['wr'], S['tw'], S['rim_r'], 'bus', n=26, dish=-.01), wheels.wheel(S['wr'], S['tw'], S['rim_r'], 'bus', n=26, dish=.10)
    for nm, w, sg, zc in (('wheel_FL', WF, 1, S['zF']), ('wheel_FR', WF, -1, S['zF']), ('wheel_RL', WR, 1, S['zR']), ('wheel_RR', WR, -1, S['zR'])):
        sc.mesh(nm, w if sg > 0 else Mesh().merge(w, flipx=True), at=(sg * S['track'], S['wr'], zc))
    E['door_R1'], E['door_R2'] = ((-1.275, fl, B1[0]), -90), ((-1.275, fl, B2[0]), -90); E['door_driver'] = ((-1.85, 0, B1[0]), 90)
    for j, (x, z) in enumerate([(-.55, 4.7), (-.1, 3.7), (0, 3.0), (0, 2.2), (0, 1.4), (-.65, .75), (-.65, .25), (0, .5), (0, -.5), (0, -1.4), (0, -2.3), (0, -3.1)], 1): E[f'stand_{j}'] = ((x, fl, z), 0)
    E['seat_driver'] = ((.70, 1.02, 4.62), 0); E['seat_passenger'] = E['seat_13']; E['lamp_L'] = ((.88, .74, 5.90), 0); E['lamp_R'] = ((-.88, .74, 5.90), 0)
    for k, (p, r) in E.items(): sc.empty(k, p, roty=r)
    print({k: body.tris(k) for k in body.parts}, 'lod', {k: lod.tris(k) for k in lod.parts}, round(time.time() - t0, 1), 's'); return sc.export(fn)

if __name__ == '__main__':
    for k in sys.argv[1:] or ['tram', 'bus']: globals()[k]()
