"""Two motorbikes: a naked roadster (motorbike.glb) and a long, low cruiser (cruiser.glb). +X left, +Z front, ground at y = 0.
Nodes: body, fork (all that turns with the bar; origin on the steering axis), wheel_F, wheel_R, stand_leg, lod1 and empties.
`python bike.py [motorbike|cruiser]`"""
from vlib import *
from car import plate

# ------------------------------------------------------------------ surfaces through a net of control points
def _par(C, ax):
    d = np.sqrt(np.linalg.norm(np.diff(C, axis=ax), axis=2)).mean(1 - ax); return np.r_[0, np.cumsum(np.maximum(d, 1e-6))]
def net(m, mat, C, nu=16, nv=14, sym=False, thick=0, caps='', out=None):
    """smooth surface through control points C[i][j]. sym: every row runs from the middle of the bike round the left side
    back to the middle and is mirrored. thick: sheet with an inner side. caps: 'a' / 'b' close the first / last row. out: point it turns its back to"""
    C = np.array(C, float); a = _par(C, 0); f = CubicSpline(a, C, axis=0); C = f(np.linspace(0, a[-1], nu)) if nu else C
    if sym: M = np.array([-1, 1, 1]); C = np.concatenate([C[:, 1:2] * M, C, C[:, -2:-1] * M], 1)
    b = _par(C, 1); g = CubicSpline(b, C, axis=1); t = np.linspace(b[1], b[-2], nv) if sym else np.linspace(0, b[-1], nv); P = g(t); Dv = g(t, 1); Du = np.gradient(P, axis=0); N = np.cross(Du, Dv)
    if sym: P[:, [0, -1], 0] = 0; N[:, [0, -1], 0] = 0
    N = nrm(N); k = P.mean((0, 1)) * ([0, 1, 1] if sym else [1, 1, 1]) if out is None else np.asarray(out, float); sg = 1 if ((P - k) * N).sum() > 0 else -1; N = N * sg; n = P.shape[1]
    F = np.array([(q[0], q[i], q[i + 1]) for q in grid_faces(len(P), n) for i in (1, 2)])
    p, q = P.reshape(-1, 3), N.reshape(-1, 3); w = np.cross(p[F[:, 1]] - p[F[:, 0]], p[F[:, 2]] - p[F[:, 0]]); fl = (w * q[F].sum(1)).sum(1) < 0; F[fl] = F[fl][:, ::-1]; L = Mesh(); L.add(mat, p, q, F)
    if thick:
        i = p - q * thick; L.add(mat, i, -q, F[:, ::-1]); g2 = i.reshape(P.shape)
        for A, B, inn in ((P[0], g2[0], P[1]), (P[-1], g2[-1], P[-2]), (P[:, -1], g2[:, -1], P[:, -2])) + (() if sym else ((P[:, 0], g2[:, 0], P[:, 1]),)):
            Q = np.vstack([A, B]); r = len(A); FF = [(j, j + 1, r + j + 1, r + j) for j in range(r - 1)]; h = r // 2; e = np.cross(A[h] - A[h - 1], B[h] - A[h])
            if e @ (A[h] - inn[h]) < 0: FF = [x[::-1] for x in FF]
            L.soup(mat, Q, FF, 30)
    m.merge(L)
    if sym: m.merge(L, flipx=True)
    for c, row, nb in (('a', 0, 1), ('b', -1, -2)):
        if c in caps:
            r = P[row]; r = np.vstack([r, (r * [-1, 1, 1])[-2:0:-1]]) if sym else r; f0 = tuple(range(len(r))); e = np.zeros(3)
            for i in range(1, len(r) - 1): e = e + np.cross(r[i] - r[0], r[i + 1] - r[0])
            if e @ (P[row].mean(0) - P[nb].mean(0)) < 0: f0 = f0[::-1]
            m.soup(mat, r, [f0], 30)
    return P
def curve3(P, n):
    P = np.array(P, float); t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(P, axis=0), axis=1)))]; return CubicSpline(t, P, axis=0)(np.linspace(0, t[-1], n))
def pipe(m, mat, P, r, n=8, k=14, caps=True, crease=70):
    """round pipe on a smooth line; r: one radius or one for every control point"""
    Q = curve3(P, k); r = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(r)), r) if np.ndim(r) else r; tube(m, mat, Q, r, n, caps=caps, crease=crease)
def bar(m, mat, secs, crease=45, sides=1):
    """beam: (centre, width across x, height, corner) stations; the height stands square to the line"""
    c = np.array([s[0] for s in secs], float); S2 = []
    for i, (p, w, h, r) in enumerate(secs):
        t = nrm(c[min(i + 1, len(c) - 1)] - c[max(i - 1, 0)]); u = nrm(np.cross(t, (1, 0, 0))); x = nrm(np.cross(u, t)); S2.append([p + x * a + u * b for a, b in rrect(w, h, r, sides)])
    loft(m, mat, S2, crease)
def both(m, f):
    q = Mesh(); f(q); m.merge(q); m.merge(q, flipx=True)
def bolt(m, p, r=.007, h=.005, mat='chrome', sg=1, n=6): lathe(m, mat, [(h * sg, 0), (h * sg, r * .8), (0, r)][::1], n, 30, at=p) if sg > 0 else m.merge(Mesh().merge(_b(r, h, mat, n)), flipx=True, at=p)
def _b(r, h, mat, n): q = Mesh(); lathe(q, mat, [(h, 0), (h, r * .8), (0, r)], n, 30); return q
def cover(m, mat, prof, at, sg=1, n=28, crease=30, bolts=0, rb=0, xb=0):
    """round cover on the left (sg 1) or right side of the engine; prof: (outwards, radius) from the middle"""
    q = Mesh(); lathe(q, mat, list(prof) + [(0, 0)] * (prof[-1][0] == 0 < prof[-1][1]), n, crease)
    for i in range(bolts): a = 2 * math.pi * (i + .5) / bolts; q.merge(_b(.0065, .005, 'chrome', 6), at=(xb, rb * math.cos(a), rb * math.sin(a)))
    m.merge(q, flipx=sg < 0, at=at)
def disc(m, mat, r0, r1, t, n=40, wave=0, x=0, k=10):
    """brake disc or sprocket: ring with a wavy or toothed rim"""
    a = 2 * math.pi * np.arange(n) / n; R1 = r1 + wave * np.cos(a * k); P = []
    for sx in (1, -1): P += [(x + sx * t / 2, r0 * math.cos(b), r0 * math.sin(b)) for b in a] + [(x + sx * t / 2, r * math.cos(b), r * math.sin(b)) for b, r in zip(a, R1)]
    F = []
    for i in range(n): j = (i + 1) % n; F += [(i, n + i, n + j, j)[::1], (2*n + j, 3*n + j, 3*n + i, 2*n + i), (n + i, 3*n + i, 3*n + j, n + j), (j, 2*n + j, 2*n + i, i)]
    P = np.array(P); q = P[list(F[0][:3])]
    if np.cross(q[1] - q[0], q[2] - q[0])[0] < 0: F = [f[::-1] for f in F]
    m.soup(mat, P, F, 30)
def coil(m, mat, a, b, R, r, turns, n=9, k=5):
    a, b = np.asarray(a, float), np.asarray(b, float); d = nrm(b - a); u = nrm(np.cross(d, (1, 0, 0))); v = np.cross(d, u); T = np.linspace(0, 1, int(turns * n) + 1)
    tube(m, mat, [a + (b - a) * t + R * (u * math.cos(2 * math.pi * turns * t) + v * math.sin(2 * math.pi * turns * t)) for t in T], r, k, crease=80)
def rod(m, mat, a, b, r, n=10, crease=50, caps=True): tube(m, mat, [a, b], r, n, caps=caps, crease=crease)
def turned(m, mat, a, b, prof, n=16, crease=35):
    """turned part on the axis a -> b; prof: (distance along it, radius), first the end at a"""
    prof = [(prof[0][0], 0)] * (prof[0][1] > 0) + list(prof) + [(prof[-1][0], 0)] * (prof[-1][1] > 0)                          # both ends closed
    a, b = np.asarray(a, float), np.asarray(b, float); d = nrm(b - a); u = nrm(np.cross(d, (1, 0, 0) if abs(d[0]) < .9 else (0, 1, 0))); lathe(m, mat, prof[::-1], n, crease, R=np.stack([d, u, np.cross(d, u)], 1), at=a)

# ------------------------------------------------------------------ wheels
def tyre(m, R, w, rr, n=44, grooves=()):
    """motorcycle tyre: round across, with grooves running round it"""
    a = w / 2; h = R - rr; prof = [(a * .62, rr - .002), (a * .80, rr + .014), (a * .97, rr + h * .52)]; c = []
    for t in np.radians(np.linspace(62, -62, 13)): c.append((a * 1.0 * math.sin(t) / math.sin(math.radians(62)), R - (h * .36) * (1 - (math.cos(t) - math.cos(math.radians(62))) / (1 - math.cos(math.radians(62))))))
    out = []
    for x, r in c:
        g = next((g for g in grooves if abs(x - g * a) < a * .09), None)
        if g is None: out.append((x, r))
    for g in grooves: r = float(np.interp(-g * a, [-x for x, _ in c], [q for _, q in c])); out += [(g * a + .0035, r), (g * a + .0022, r - .0045), (g * a - .0022, r - .0045), (g * a - .0035, r)]
    out.sort(key=lambda p: -p[0]); prof += out + [(-x, r) for x, r in prof[::-1]]; lathe(m, 'tire', prof, n, 42)
def rim_ring(m, mat, w, rr, n=44, lip=None):
    a = w / 2; lathe(m, mat, [(-a * .66, rr + .004), (-a * .70, rr + .001), (-a * .66, rr - .010), (-a * .42, rr - .020), (-a * .26, rr - .031), (a * .26, rr - .031), (a * .42, rr - .020), (a * .66, rr - .010), (a * .70, rr + .001), (a * .66, rr + .004)], n, 38)
    if lip: both(m, lambda q: lathe(q, lip, [(a * .672, rr - .0105), (a * .712, rr - .003), (a * .705, rr + .0035)], n, 60))
def cast_wheel(R, w, rr, hub=.075, spokes=5, mat='trim', lip='paint', grooves=(-.45, .0, .45)):
    m = Mesh(); tyre(m, R, w, rr, grooves=grooves); rim_ring(m, mat, w, rr, lip=lip); H = hub
    lathe(m, mat, [(H, 0), (H, .030), (H - .012, .036), (.030, .042), (-.030, .042), (-H + .012, .036), (-H, .030), (-H, 0)], 20, 35)
    for i in range(spokes):                                                            # forked spokes
        a = 2 * math.pi * i / spokes; c, s = math.cos(a), math.sin(a); f = lambda x, t, r: (x, r * c - t * s, r * s + t * c)
        root = [f(x, t, .038) for x, t in ((.021, -.014), (.021, .014), (-.021, .014), (-.021, -.014))]; k = .52 * rr
        for sg in (1, -1):
            S2 = [[f(x, t * .5 + sg * .007, .036) for x, t in ((.022, -.022), (.026, 0), (.022, .022), (-.022, .022), (-.026, 0), (-.022, -.022))],
                  [f(x, t + sg * .017, k) for x, t in ((.014, -.0085), (.018, 0), (.014, .0085), (-.014, .0085), (-.018, 0), (-.014, -.0085))],
                  [f(x, t + sg * .050, rr - .028) for x, t in ((.016, -.009), (.020, 0), (.016, .009), (-.016, .009), (-.020, 0), (-.016, -.009))]]
            loft(m, mat, S2, 38, caps=False)
    return m
def spoke_wheel(R, w, rr, hub=.07, n=40, grooves=(-.62, -.3, .3, .62)):
    m = Mesh(); tyre(m, R, w, rr, grooves=grooves); rim_ring(m, 'chrome', w, rr); H = hub
    lathe(m, 'chrome', [(H, 0), (H, .024), (H - .006, .028), (H - .014, .046), (H - .020, .046), (H - .026, .030), (-H + .026, .030), (-H + .020, .046), (-H + .014, .046), (-H + .006, .028), (-H, .024), (-H, 0)], 24, 35)
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n; sg = 1 if i % 2 else -1; lean = .52 * (1 if (i // 2) % 2 else -1); p = (sg * (H - .017), .040 * math.cos(a + lean), .040 * math.sin(a + lean)); q = (sg * .010, (rr - .024) * math.cos(a), (rr - .024) * math.sin(a))
        tube(m, 'chrome', [p, q], .0021, 3, caps=False, crease=90)
    return m
def brake(m, x, r0, r1, wave=0):
    """disc with its carrier"""
    disc(m, 'chrome', r0, r1, .0048, 60 if wave else 40, wave, x, 10); s = 1 if x > 0 else -1; k = Mesh()
    disc(k, 'trim', .024, .056, .008, 20, 0, 0)
    for i in range(6): a = 2 * math.pi * i / 6; c, q = math.cos(a), math.sin(a); f = lambda dx, t, r: (dx, r * c - t * q, r * q + t * c); loft(k, 'trim', [[f(dx, t, r) for dx, t in ((.004, -wd), (.004, wd), (-.004, wd), (-.004, -wd))] for r, wd in ((.052, .012), (r0 + .008, .008))], 40, caps=False); k.merge(_b(.006, .004, 'chrome', 6), at=(.004 * s, (r0 + .006) * c, (r0 + .006) * q))
    m.merge(k, at=(x - s * .003, 0, 0))
def wheel_lod(R, w, rr, mat='trim', n=16):
    m = Mesh(); a = w / 2; lathe(m, mat, [(-a * .70, rr + .002), (-a * .25, rr - .030), (a * .25, rr - .030), (a * .70, rr + .002)], n, 50); lathe(m, 'tire', [(a * .75, rr), (a, rr + (R - rr) * .5), (a * .55, R - .006), (0, R), (-a * .55, R - .006), (-a, rr + (R - rr) * .5), (-a * .75, rr)], n, 50)
    for sg in (1, -1): q = Mesh(); lathe(q, mat, [(a * .30, 0), (a * .30, rr * .32)], n // 2, 60); lathe(q, mat, [(a * .62, rr * .84), (a * .70, rr + .002)], n, 60); m.merge(q, flipx=sg < 0)
    for i in range(5):
        c, s = math.cos(2 * math.pi * i / 5), math.sin(2 * math.pi * i / 5); f = lambda x, t, r: (x, r * c - t * s, r * s + t * c); loft(m, mat, [[f(x, t, r) for x, t in ((.016, -.016), (.016, .016), (-.016, .016), (-.016, -.016))] for r in (.03, rr * .9)], 40, caps=False)
    return m

# ------------------------------------------------------------------ parts both bikes have
class Steer:
    """steering axis: t metres up along it from the foot, f forward of it, x to the left"""
    def __init__(s, hub, rake, off, head):
        a = math.radians(rake); s.up, s.fw = V(0, math.cos(a), -math.sin(a)), V(0, math.sin(a), math.cos(a)); s.A = np.asarray(hub, float) - s.fw * off; s.rake, s.off = rake, off; s.O = s.at((head - s.A[1]) / s.up[1]); s.R = np.stack([V(1, 0, 0), s.up, s.fw], 1)
    def at(s, t, f=0, x=0): return s.A + s.up * t + s.fw * f + V(x, 0, 0)
def lamp_pod(m, c, d, w=.062, h=.034, L=.040, round_=False):
    """indicator: body, amber lens towards d (+1 front, -1 rear)"""
    c = np.asarray(c, float); k = .5 if round_ else .42; S2 = [[c + V(a * q, b * q, d * z) for a, b in rrect(w, h, min(w, h) * k, 2)] for z, q in ((-L * .55, .35), (-L * .35, .8), (L * .2, 1), (L * .32, 1))]
    loft(m, 'chrome' if round_ else 'trim', S2, 45); S2 = [[c + V(a * q, b * q, d * z) for a, b in rrect(w, h, min(w, h) * k, 2)] for z, q in ((L * .30, .93), (L * .52, .86), (L * .62, .5))]; loft(m, 'light_ind', S2, 50)
def mirror(m, c, w, h, aim, mat='trim', k=.45, sides=3):
    """mirror head: shell and glass; aim: which way the glass looks"""
    c = np.asarray(c, float); n = nrm(np.asarray(aim, float)); u = nrm(np.cross((0, 1, 0), n)); v = np.cross(n, u); ring = lambda q, z: [c + u * a * q + v * b * q + n * z for a, b in rrect(w, h, min(w, h) * k, sides)]
    loft(m, mat, [ring(.45, -.030), ring(.82, -.022), ring(1, -.004), ring(1, .002)], 60); loft(m, 'trim', [ring(1.012, .001), ring(1.012, .004), ring(.95, .0044)], 40); r = np.array(ring(.92, .0046)); f = tuple(range(len(r))); e = np.cross(r[1] - r[0], r[5] - r[0]); m.soup('chrome', r, [f if e @ n > 0 else f[::-1]], 30)
def lever_side(m, g0, g1, sg, mat='trim', lv='rim', fwd=.052, drop=.012):
    """grip, switches and lever on one side: g0 inner, g1 outer end of the grip"""
    d = nrm(g1 - g0); L = np.linalg.norm(g1 - g0); q = [0, .03, .06, .5, .93, .97, 1]; turned(m, 'trim', g0, g1, [(0, .012), (0, .0200), (.006, .0200), (.008, .0162)] + [(.012 + i * (L - .03) / 9 + e, r) for i in range(9) for e, r in ((0, .0168), (.004, .0174))] + [(L - .008, .0180), (L - .002, .0180), (L, .0120)], 12, 40); turned(m, lv, g1, g1 + d, [(0, .008), (0, .0135), (.018, .0135), (.022, .010), (.022, 0)], 12, 40)
    F = nrm(np.cross(d * sg, (0, 1, 0))) * 1.0; F = F if F[2] > 0 else -F; p = g0 - d * .020; box(m, mat, p, (.034, .034, .040), .007, R=np.stack([d, np.cross(F, d), F], 1)); a = g0 - d * .046; box(m, mat, a + F * .014, (.022, .026, .040), .006, R=np.stack([d, np.cross(F, d), F], 1))
    u = V(0, -1, 0); pipe(m, lv, [a + F * .030, a + F * fwd + d * .020 + u * drop * .4, a + F * (fwd + .006) + d * (.06) + u * drop, a + F * fwd * .92 + d * .115 + u * drop, a + F * fwd * .80 + d * .165 + u * drop * .9], (.0070, .0072, .0062, .0056, .0062), 6, 9)
    return a, F
def caliper(m, hub, x, r, ang, mat='rim', s=1.0):
    """brake caliper over a disc at radius r; ang: degrees from the front, up"""
    a = math.radians(ang); d = V(0, math.sin(a), math.cos(a)); t = V(0, -d[2], d[1]); c = np.asarray(hub, float) + d * r + V(x, 0, 0); R = np.stack([V(1, 0, 0), d, t], 1)
    for sx in (1, -1): box(m, mat, c + V(sx * .0165, 0, 0), (.021, .050 * s, .098 * s), .008, R=R); [box(m, 'trim', c + V(sx * .0275, 0, 0) - t * z, (.003, .024 * s, .024 * s), .001, R=R) for z in (.024 * s, -.024 * s)]
    box(m, mat, c + d * .026 * s, (.050, .014, .084 * s), .004, R=R); return c
def chain_run(m, x, c0, r0, c1, r1, pitch=.0195, w=.011, h=.0125, mat='trim'):
    """roller chain round two sprockets: c0, c1 = (y, z)"""
    c0, c1 = np.array(c0, float), np.array(c1, float); d = c1 - c0; L = np.linalg.norm(d); e = d / L; n = V(-e[1], e[0]); b = math.asin((r1 - r0) / L); path = []
    for sg in (1, -1):
        k = n * sg * math.cos(b) - e * math.sin(b); path.append((c0 + k * r0, c1 + k * r1, k))
    def arc(c, r, k0, k1, ccw):
        a0, a1 = math.atan2(k0[1], k0[0]), math.atan2(k1[1], k1[0]); a1 += 2 * math.pi * math.ceil((a0 - a1) / (2 * math.pi)) if ccw else -2 * math.pi * math.ceil((a1 - a0) / (2 * math.pi)); return [c + r * V(math.cos(a), math.sin(a)) for a in np.linspace(a0, a1, 24)]
    (p0, p1, k0), (q0, q1, k1) = path; mid = math.atan2(e[1], e[0]); ccw = ((math.atan2(k1[1], k1[0]) - math.atan2(k0[1], k0[0])) % (2 * math.pi)) > ((mid - math.atan2(k0[1], k0[0])) % (2 * math.pi))
    P = np.array([p0] + arc(c1, r1, k0, k1, ccw) + arc(c0, r0, k1, k0, ccw)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; N = int(round(s[-1] / pitch / 2)) * 2; t = np.arange(N) * s[-1] / N; Q = np.stack([np.interp(t, s, P[:, i]) for i in (0, 1)], 1); Q2 = np.roll(Q, -1, 0)
    for i, (a, b2) in enumerate(zip(Q, Q2)):
        c = (a + b2) / 2; u = nrm(b2 - a); R = np.stack([V(1, 0, 0), V(0, u[1], -u[0]), V(0, *u)], 1); box(m, 'rim' if i % 2 else mat, (x, *c), (w if i % 2 else w * .72, h, pitch * .96), R=R, faces=('+x', '-x', '+y', '-y') + ('+z', '-z') * (i % 2))
def sprocket(m, x, r, teeth, mat='rim', r0=.034): disc(m, mat, r0, r, .005, teeth * 4, .004, x, teeth)
def peg(m, a, b, mat='trim'):
    turned(m, mat, a, b, [(0, .0115)] + [(.008 + i * .0125 + e, r) for i in range(int((np.linalg.norm(np.asarray(b) - a) - .012) / .0125)) for e, r in ((0, .0135), (.008, .0135), (.009, .0112))] + [(np.linalg.norm(np.asarray(b, float) - a), .0125), (np.linalg.norm(np.asarray(b, float) - a) + .003, 0)], 10, 35)
def fender(m, mat, c, r, a0, a1, prof, n=22, thick=.004):
    """mudguard round a wheel centre; prof: (x, radius offset) from the middle to the edge, or a function of the angle"""
    C = []
    for a in np.linspace(a0, a1, 9):
        t = math.radians(a); d = V(0, math.sin(t), math.cos(t)); C.append([np.asarray(c, float) + d * (r + dr) + V(x, 0, 0) for x, dr in (prof(a) if callable(prof) else prof)])
    q = Mesh(); C = np.array(C); M = np.concatenate([C[:, :0:-1] * [-1, 1, 1], C], 1); net(q, mat, M, n, 2 * len(C[0]) + 3, thick=thick, out=c); m.merge(q)
def stand(sc, piv, tip, mat='trim'):
    q = Mesh(); a, b = np.zeros(3), np.asarray(tip, float) - piv; d = nrm(b); turned(q, mat, V(-.012, 0, 0), V(.012, 0, 0), [(0, 0), (0, .014), (.024, .014), (.024, 0)], 10, 40); pipe(q, mat, [a, a + (b * .5) + V(-.006, 0, -.006), b - d * .012], (.0095, .0080, .0072), 7, 6); box(q, mat, b + V(0, .004, 0), (.044, .008, .030), .003); pipe(q, mat, [a + b * .72, a + b * .74 + V(.020, .006, .020), a + b * .74 + V(.050, .012, .032)], .0042, 5, 5)
    sc.mesh('stand_leg', q, at=piv); sc.empty('stand', tip); return q.tris()

# ------------------------------------------------------------------ the roadster
def roadster():
    hF, hR = V(0, .300, .72), V(0, .315, -.70); st = Steer(hF, 24.5, .030, .930); O = st.O; b, f = Mesh(), Mesh(); at = st.at
    # ---- frame: head, two light alloy beams, plates at the swing arm, tail tubes
    turned(b, 'trim', at(.625), at(.785), [(0, .020), (0, .037), (.012, .040), (.030, .034), (.130, .034), (.148, .040), (.160, .037), (.160, .020)], 18, 35)
    both(b, lambda q: bar(q, 'rim', [(V(.022, .918, .395), .050, .100, .014), (V(.068, .896, .335), .036, .100, .014), (V(.128, .838, .225), .030, .092, .013), (V(.157, .752, .085), .028, .086, .012), (V(.152, .650, -.060), .030, .082, .012), (V(.134, .545, -.165), .034, .090, .013), (V(.128, .455, -.212), .036, .100, .014), (V(.126, .372, -.205), .034, .080, .014)], 42, 2))
    both(b, lambda q: (pipe(q, 'trim', [V(.120, .650, -.100), V(.118, .735, -.260), V(.100, .800, -.440), V(.060, .845, -.700)], .0115, 7, 10), pipe(q, 'trim', [V(.124, .500, -.225), V(.120, .640, -.330), V(.102, .792, -.440)], .0100, 7, 7)))
    both(b, lambda q: ([bolt(q, V(.146, y, z), .012, .006) for y, z in ((.455, -.208),)], [bolt(q, V(x, y, z), .008, .006) for x, y, z in ((.172, .742, .070), (.168, .656, -.055), (.148, .392, -.205))]))
    # ---- engine: case, leaning cylinders with ribs, head, covers, sump, water pump
    prof = [(.205, .505), (.236, .420), (.214, .318), (.110, .256), (-.110, .252), (-.206, .312), (-.232, .420), (-.196, .508), (-.060, .552), (.090, .556)]
    loft(b, 'trim', [[(x, .40 + (y - .40) * k, (z) * k) for z, y in prof] for x, k in ((-.150, .82), (-.128, .97), (-.100, 1), (.100, 1), (.128, .97), (.150, .82))], 34)
    R = rot('x', 18); base = V(0, .520, .060); up = R @ V(0, 1, 0); box(b, 'trim', base + up * .060, (.250, .150, .180), .012, R=R)
    for i in range(6): box(b, 'rim', base + up * (.022 + i * .0175), (.262, .0052, .194), .0024, R=R)
    box(b, 'rim', base + up * .160, (.268, .068, .200), .014, R=R); box(b, 'trim', base + up * .212, (.262, .050, .170), .020, R=R, n=2)
    for x in (-.082, 0, .082): turned(b, 'rim', base + up * .232 + V(x, 0, 0), base + up * .30 + V(x, 0, 0), [(0, .020), (.008, .019), (.010, .013), (.022, .012), (.022, 0)], 10, 40)
    for x in (-.119, .119):
        for z in (-.070, .070): b.merge(_b(.0065, .005, 'chrome', 6), R=R @ rot('z', 90), at=base + up * .234 + R @ V(x, 0, z))
    cover(b, 'rim', [(.052, 0), (.052, .040), (.046, .046), (.046, .060), (.040, .074), (.022, .088), (-.02, .094)], (-.142, .402, -.070), -1, 30, 32, 9, .083, .026); cover(b, 'trim', [(.0535, 0), (.0535, .034), (.051, .038)], (-.142, .402, -.070), -1, 24, 30)
    cover(b, 'rim', [(.046, 0), (.046, .034), (.040, .040), (.040, .056), (.024, .076), (-.02, .082)], (.142, .402, .060), 1, 28, 32, 7, .071, .026); cover(b, 'trim', [(.0475, 0), (.0475, .028), (.045, .032)], (.142, .402, .060), 1, 20, 30)
    cover(b, 'trim', [(.030, 0), (.030, .030), (.020, .042), (-.02, .044)], (-.140, .330, .130), -1, 16, 32, 3, .036, .018)
    loft(b, 'trim', [[(x, .420 + a, -.150 + c) for c, a in rrect(w, h, .030, 2)] for x, w, h in ((.120, .120, .120), (.146, .112, .112), (.154, .090, .090))], 40); [bolt(b, V(.150, .420 + dy, -.150 + dz)) for dy, dz in ((.036, .038), (-.036, .038), (.036, -.038), (-.036, -.038))]
    loft(b, 'rim', [[(p, y, z + .010) for p, z in rrect(w, d, .030, 2)] for y, w, d in ((.262, .200, .250), (.232, .186, .230), (.216, .150, .190))], 40); [box(b, 'rim', (x, .222, .010), (.006, .022, .200), .002) for x in (-.06, -.03, 0, .03, .06)]
    turned(b, 'chrome', V(.052, .342, .205), V(.052, .330, .300), [(0, .036), (.052, .036), (.060, .031), (.062, 0)], 16, 40)      # oil filter
    # ---- radiator with fins, hoses, horn
    Rr = rot('x', -9); c = V(0, .600, .372); box(b, 'trim', c, (.330, .262, .026), .006, R=Rr); [box(b, 'interior', c + Rr @ V(0, y, .0135), (.268, .0035, .004), R=Rr, faces=('+z', '+y', '-y', '+x', '-x')) for y in np.linspace(-.112, .112, 15)]
    both(b, lambda q: box(q, 'rim', c + Rr @ V(.150, 0, .002), (.036, .270, .034), .010, R=Rr)); pipe(b, 'trim', [c + V(.140, .100, -.010), V(.168, .690, .270), V(.150, .660, .180)], .0140, 8, 8); pipe(b, 'trim', [c + V(-.140, -.110, -.010), V(-.172, .420, .300), V(-.158, .340, .170)], .0140, 8, 8)
    turned(b, 'trim', V(.075, .455, .345), V(.075, .455, .400), [(0, 0), (0, .020), (.018, .034), (.026, .036), (.028, .030), (.022, .010), (.022, 0)], 14, 35)
    # ---- exhaust: three pipes into one, box under the gearbox, short silencer
    for x in (-.082, 0, .082):
        turned(b, 'trim', V(x, .622, .195), V(x, .604, .262), [(-.010, .032), (.046, .032), (.052, .026)], 10, 35); pipe(b, 'chrome', [V(x, .612, .235), V(x, .560, .288), V(x * .98, .430, .306), V(x * .86, .305, .270), V(x * .55 - .008, .215, .170), V(x * .34 - .014, .190, .060)], .0185, 10, 15)
    pipe(b, 'chrome', [V(-.012, .190, .075), V(-.022, .188, .000), V(-.060, .196, -.090), V(-.108, .222, -.180)], (.034, .036, .026, .025), 12, 9); pipe(b, 'chrome', [V(-.104, .220, -.172), V(-.150, .262, -.255), V(-.176, .322, -.335)], .0250, 12, 8, caps=False)
    a, e = V(-.180, .334, -.350), V(-.205, .440, -.650); d = nrm(e - a); u = nrm(np.cross(d, (1, 0, 0))); x = np.cross(u, d); ring = lambda t, k, w=.094, h=.118: [a + d * t + x * p * k + u * q * k for p, q in rrect(w, h, .036, 3)]; L = np.linalg.norm(e - a)
    loft(b, 'trim', [ring(-.030, .40), ring(-.004, .74), ring(.018, .97), ring(.040, 1)], 45, caps=True); loft(b, 'chrome', [ring(.036, 1.012), ring(.050, 1.012)], 30); loft(b, 'rim', [ring(.050, 1), ring(L - .040, 1)], 45); loft(b, 'chrome', [ring(L - .044, 1.012), ring(L - .030, 1.012)], 30)
    loft(b, 'trim', [ring(L - .032, 1), ring(L, .90), ring(L + .014, .72)], 45); turned(b, 'chrome', e + d * .004 + u * .006, e + d * .1, [(-.004, .012), (-.004, .021), (.028, .024), (.029, .020), (.004, .017), (.004, 0)], 14, 35); loft(b, 'trim', [ring(.080, 1.03, .10, .05), ring(.180, 1.03, .10, .05)], 45)
    bar(b, 'trim', [(V(-.150, .520, -.400), .008, .034, .003), (V(-.182, .462, -.500), .008, .030, .003)])
    # ---- tank, cap, side panels, air ducts
    T = [(.352, [(0, .958), (.066, .952), (.100, .915), (.094, .860), (.056, .826), (0, .822)]), (.285, [(0, 1.004), (.086, .995), (.148, .946), (.156, .880), (.112, .822), (0, .802)]), (.150, [(0, 1.018), (.094, 1.008), (.166, .958), (.172, .888), (.126, .818), (0, .795)]), (.020, [(0, .986), (.080, .978), (.136, .930), (.130, .866), (.104, .808), (0, .792)]), (-.070, [(0, .905), (.056, .900), (.094, .872), (.100, .836), (.084, .796), (0, .786)]), (-.118, [(0, .846), (.042, .843), (.076, .830), (.084, .810), (.072, .788), (0, .782)])]
    net(b, 'paint', [[(x, y, z) for x, y in r] for z, r in T], 24, 20, sym=True, caps='ab')
    cp = V(0, 1.016, .165); turned(b, 'trim', cp, cp + V(0, 1, .02), [(-.01, .046), (.004, .046), (.007, .042), (.007, .0)], 24, 35); turned(b, 'chrome', cp, cp + V(0, 1, .02), [(.0065, .034), (.0105, .033), (.012, .024), (.012, 0)], 24, 35); box(b, 'trim', cp + V(0, .0125, .008), (.012, .002, .024), .0008)
    def panel(q):
        net(q, 'paint', [[(.118, .874, .486), (.140, .846, .496), (.138, .806, .480), (.122, .772, .456)], [(.146, .890, .400), (.176, .852, .404), (.172, .792, .384), (.150, .736, .356)], [(.160, .882, .270), (.186, .846, .262), (.182, .786, .240), (.164, .728, .210)], [(.158, .858, .130), (.176, .832, .116), (.174, .796, .100), (.164, .762, .086)], [(.150, .832, .010), (.159, .820, .002), (.159, .806, -.004), (.156, .794, -.006)]], 17, 11, thick=.005, out=(0, .8, .2))
        net(q, 'trim', [[(.124, .776, .452), (.134, .742, .444), (.128, .708, .430)], [(.152, .744, .360), (.166, .700, .350), (.156, .654, .336)], [(.164, .736, .222), (.172, .708, .212), (.164, .680, .202)]], 9, 7, thick=.005, out=(0, .7, .2)); [bolt(q, p, .007, .003) for p in (V(.183, .800, .350), V(.177, .815, .105))]
        box(q, 'trim', (.108, .862, .452), (.026, .060, .030), .008)
    both(b, panel)
    # ---- seats, tail, lamp, plate carrier
    net(b, 'interior', [[(x, y, z) for x, y in r] for z, r in [(-.066, [(0, .862), (.050, .858), (.080, .834), (.074, .800), (0, .792)]), (-.130, [(0, .820), (.078, .817), (.118, .796), (.112, .766), (0, .758)]), (-.215, [(0, .802), (.102, .802), (.152, .784), (.146, .752), (0, .746)]), (-.305, [(0, .810), (.106, .811), (.156, .793), (.146, .760), (0, .752)]), (-.362, [(0, .842), (.094, .843), (.138, .822), (.126, .784), (0, .774)])]], 16, 16, sym=True, caps='ab')
    net(b, 'interior', [[(x, y, z) for x, y in r] for z, r in [(-.362, [(0, .866), (.066, .864), (.098, .846), (.096, .820), (0, .812)]), (-.420, [(0, .880), (.086, .878), (.120, .860), (.114, .834), (0, .826)]), (-.540, [(0, .892), (.080, .890), (.110, .874), (.102, .850), (0, .844)]), (-.655, [(0, .902), (.050, .900), (.076, .888), (.070, .868), (0, .862)])]], 13, 14, sym=True, caps='ab')
    net(b, 'paint', [[(x, y, z) for x, y in r] for z, r in [(-.200, [(0, .770), (.118, .768), (.148, .748), (.128, .700), (0, .690)]), (-.300, [(0, .800), (.120, .798), (.154, .776), (.130, .716), (0, .705)]), (-.430, [(0, .845), (.112, .843), (.136, .818), (.108, .766), (0, .758)]), (-.590, [(0, .872), (.092, .870), (.112, .852), (.088, .812), (0, .806)]), (-.730, [(0, .892), (.060, .890), (.076, .878), (.060, .852), (0, .848)]), (-.790, [(0, .894), (.044, .892), (.056, .882), (.046, .866), (0, .862)])]], 20, 15, sym=True, caps='ab')
    loft(b, 'trim', [[(p * k, .878 + q * k, z) for p, q in rrect(.116, .034, .014, 2)] for z, k in ((-.782, .98), (-.796, 1), (-.800, .97))], 40); loft(b, 'light_tail', [[(p * k, .878 + q * k, z) for p, q in rrect(.102, .023, .010, 2)] for z, k in ((-.798, 1), (-.807, .94), (-.810, .7))], 50)
    both(b, lambda q: pipe(q, 'trim', [V(.120, .838, -.420), V(.134, .868, -.500), V(.122, .884, -.620), V(.074, .892, -.700)], .0085, 7, 9))
    bar(b, 'trim', [(V(0, .838, -.690), .090, .022, .008), (V(0, .800, -.770), .066, .020, .007), (V(0, .712, -.846), .056, .018, .006), (V(0, .640, -.888), .070, .012, .004)]); n = V(0, .36, -1); plate(b, V(0, .624, -.902), n, .236, .060); box(b, 'light_tail', V(0, .672, -.886), (.050, .012, .010), .003); box(b, 'light_tail', V(0, .574, -.880), (.040, .022, .006), .003)
    both(b, lambda q: (rod(q, 'trim', V(.02, .748, -.812), V(.098, .752, -.822), .0062, 6), lamp_pod(q, V(.118, .752, -.826), -1)))
    loft(b, 'trim', [[(p, y, z + q) for p, q in rrect(w, d, .020, 2)] for y, z, w, d in ((.585, -.085, .150, .085), (.640, -.095, .190, .110), (.780, -.105, .185, .120))], 40); loft(b, 'trim', [[(p, y0 + q, z) for p, q in rrect(w, .055, .012, 1)] for z, y0, w in ((-.150, .752, .170), (-.300, .735, .190), (-.460, .770, .170), (-.640, .818, .120))], 40)
    # ---- swing arm, shock absorber, chain, hugger
    for sg, xx in ((1, .136), (-1, .124)): bar(b, 'trim', [(V(sg * .086, .428, -.232), .052, .078, .016), (V(sg * (xx - .008), .416, -.300), .034, .080, .013), (V(sg * xx, .384, -.440), .028, .078, .012), (V(sg * xx, .340, -.610), .027, .058, .011), (V(sg * xx, .315, -.700), .026, .054, .012), (V(sg * xx, .309, -.752), .022, .040, .010)], 42, 2)
    box(b, 'trim', V(.004, .404, -.330), (.236, .066, .056), .016); rod(b, 'chrome', V(-.142, .315, -.70), V(.154, .315, -.70), .0095, 10); cover(b, 'chrome', [(.010, 0), (.010, .013), (0, .016)], (.150, .315, -.70), 1, 6, 30); cover(b, 'chrome', [(.010, 0), (.010, .013), (0, .016)], (-.137, .315, -.70), -1, 6, 30)
    s0, s1 = V(0, .448, -.292), V(0, .700, -.216); turned(b, 'chrome', s0, s1, [(0, .010), (.012, .011), (.110, .011), (.112, .024), (.255, .024), (.262, 0)], 12, 35); coil(b, 'paint', s0 + (s1 - s0) * .08, s0 + (s1 - s0) * .80, .034, .0058, 6.5); turned(b, 'trim', s0, s1, [(.012, 0), (.012, .042), (.020, .042), (.020, 0)], 16, 35); turned(b, 'trim', s0, s1, [(.212, 0), (.212, .042), (.222, .042), (.222, 0)], 16, 35)
    chain_run(b, .107, (.420, -.158), .036, (hR[1], hR[2]), .096); net(b, 'trim', [[(.094, .432, -.250), (.120, .436, -.250), (.122, .424, -.250)], [(.092, .440, -.450), (.120, .444, -.450), (.122, .430, -.450)], [(.094, .432, -.640), (.120, .436, -.640), (.122, .424, -.640)]], 8, 5, thick=.003, out=(.1, 0, -.4))
    fender(b, 'trim', hR, .329, 38, 112, [(0, 0), (.055, -.005), (.088, -.022), (.098, -.044)], 14, .004)
    c = caliper(b, hR, -.098, .098, 152, 'trim', .72); bar(b, 'trim', [(c + V(-.02, -.02, 0), .008, .030, .003), (V(-.118, .335, -.690), .010, .030, .003)])
    # ---- rests and pedals
    def rests(q):
        bar(q, 'rim', [(V(.146, .500, -.225), .010, .060, .004), (V(.156, .430, -.262), .011, .046, .004), (V(.160, .366, -.282), .012, .034, .004)]); peg(q, V(.162, .368, -.282), V(.244, .368, -.282)); box(q, 'trim', V(.156, .440, -.318), (.005, .110, .058), .002, R=rot('x', -16))
        bar(q, 'rim', [(V(.112, .700, -.335), .009, .034, .003), (V(.146, .600, -.420), .010, .028, .003), (V(.160, .508, -.482), .011, .028, .003)]); bar(q, 'rim', [(V(.120, .770, -.420), .009, .022, .003), (V(.150, .610, -.455), .009, .020, .003), (V(.160, .512, -.482), .010, .020, .003)]); peg(q, V(.162, .508, -.482), V(.232, .508, -.482))
    both(b, rests)
    pipe(b, 'rim', [V(.166, .366, -.262), V(.170, .352, -.170), V(.170, .356, -.112)], .0068, 6, 6); rod(b, 'trim', V(.168, .356, -.112), V(.212, .356, -.112), .0085, 8); rod(b, 'chrome', V(.160, .372, -.170), V(.158, .440, -.150), .0045, 6)
    pipe(b, 'rim', [V(-.166, .366, -.262), V(-.186, .345, -.170), V(-.186, .350, -.120)], .0068, 6, 6); box(b, 'rim', V(-.204, .352, -.116), (.046, .012, .024), .003); turned(b, 'trim', V(-.150, .470, -.300), V(-.150, .540, -.310), [(0, 0), (0, .013), (.050, .013), (.056, .010), (.058, 0)], 10, 40)
    # ---- steering part, in bike space
    LG = .112; both(f, lambda q: (turned(q, 'chrome', at(.030, .030, LG), at(1, .030, LG), [(0, .021), (.300, .021)], 16, 40), turned(q, 'rim', at(.280, .030, LG), at(1, .030, LG), [(0, .021), (0, .0300), (.012, .0310), (.022, .0290), (.560, .0275), (.566, .024), (.566, 0)], 18, 35), turned(q, 'trim', at(.846, .030, LG), at(1, .030, LG), [(0, .017), (.006, .016), (.008, 0)], 14, 35)))
    both(f, lambda q: (bar(q, 'trim', [(at(.105, .012, LG), .040, .046, .012), (at(.040, .024, LG), .050, .058, .014), (at(-.004, .030, LG), .044, .050, .014), (at(-.032, .030, LG), .034, .034, .012)]), bar(q, 'trim', [(at(.088, -.004, LG - .010), .018, .030, .005), (at(.108, -.062, LG - .022), .016, .080, .006)])))
    rod(f, 'chrome', V(-.132, *hF[1:]), V(.132, *hF[1:]), .0110, 12); cover(f, 'chrome', [(.008, 0), (.008, .014), (0, .017)], (.130, *hF[1:]), 1, 6, 30); cover(f, 'chrome', [(.008, 0), (.008, .014), (0, .017)], (-.130, *hF[1:]), -1, 6, 30)
    for sg in (1, -1): caliper(f, hF, sg * .079, .122, 146)
    for t, h in ((.602, .044), (.806, .030)):                                                                  # clamps
        sec = lambda x, w, d: [at(t + dy * h / 2, .012 + dz, x) for dz, dy in ((-w, -1), (d, -1), (d + .004, 0), (d, 1), (-w, 1), (-w - .004, 0))]; loft(f, 'trim', [sec(-LG - .036, .012, .040), sec(-LG, .024, .052), sec(-.055, .040, .036), sec(0, .046, .034), sec(.055, .040, .036), sec(LG, .024, .052), sec(LG + .036, .012, .040)], 40)
    turned(f, 'chrome', at(.815), at(1), [(0, .022), (.012, .022), (.014, .016), (.014, 0)], 6, 30); rod(f, 'trim', at(.60), at(.81), .018, 10)
    # bar with risers, grips, levers, switches
    c0 = at(.862, .018); both(f, lambda q: (bar(q, 'trim', [(at(.812, .016, .046), .032, .034, .010), (at(.858, .018, .046), .032, .038, .012)]), box(q, 'trim', at(.876, .018, .046), (.034, .018, .036), .006, R=st.R)))
    E = V(.386, c0[1] + .012, c0[2] - .118); g1 = V(.376, c0[1] + .0125, c0[2] - .1145); g0 = V(.262, c0[1] + .022, c0[2] - .070); Bp = curve3([V(-.262, *g0[1:]), V(-.170, c0[1] + .020, c0[2] - .030), V(-.085, *c0[1:]), V(.085, *c0[1:]), V(.170, c0[1] + .020, c0[2] - .030), V(.262, *g0[1:])], 27); tube(f, 'trim', [V(-g1[0], *g1[1:])] + list(Bp) + [g1], [.011] + [.011 + .003 * math.exp(-(p[0] / .11) ** 4) for p in Bp] + [.011], 10, crease=60)
    A = {}
    for sg in (1, -1): A[sg] = lever_side(f, g0 * V(sg, 1, 1), g1 * V(sg, 1, 1), sg)
    box(f, 'trim', A[-1][0] + V(0, .030, .024), (.044, .026, .036), .007); box(f, 'interior', A[-1][0] + V(0, .0445, .024), (.040, .004, .032), .0015)                                  # brake fluid
    pipe(f, 'trim', [A[-1][0] + V(0, 0, .045), V(-.15, 1.02, .455), V(-.10, .88, .490), at(.40, .075, -.085), at(.14, .030, -.098)], .0042, 5, 14, caps=False); pipe(f, 'trim', [A[1][0] + V(0, 0, .045), V(.15, 1.03, .445), V(.07, .92, .440), V(.045, .87, .415)], .0042, 5, 9, caps=False); pipe(f, 'trim', [A[-1][0] + V(.03, -.01, .012), V(-.13, 1.03, .425), V(-.05, .90, .430)], .0036, 5, 8, caps=False)
    # mirrors
    def mir(q): p = A[1][0] + V(-.004, .018, .012); pipe(q, 'trim', [p, p + V(.014, .052, .004), p + V(.052, .112, -.012), p + V(.090, .140, -.028)], .0058, 6, 8); turned(q, 'trim', p - V(0, .012, 0), p + V(0, .1, 0), [(0, 0), (0, .010), (.018, .010), (.020, 0)], 8, 35); mirror(q, p + V(.120, .154, -.034), .142, .074, (-.16, .02, -1), k=.38)
    both(f, mir)
    # headlamp: shield shape, two lenses, light bar, small screen, dash
    c = V(0, .966, .532); sh = lambda k, z, g=1.0: [c + V(x * k, y * k * g, z) for x, y in [(0, .078), (.052, .076), (.086, .062), (.098, .030), (.092, -.010), (.070, -.052), (.036, -.082), (0, -.088), (-.036, -.082), (-.070, -.052), (-.092, -.010), (-.098, .030), (-.086, .062), (-.052, .076)]]
    loft(f, 'trim', [sh(.45, -.090), sh(.80, -.066), sh(1.0, -.020), sh(1.03, .016), sh(1.0, .026), sh(.93, .022)], 40); loft(f, 'interior', [sh(.94, .012), sh(.94, .0225)], 30); 
    for dy, r in ((.026, .030), (-.036, .027)): turned(f, 'chrome', c + V(0, dy, .010), c + V(0, dy, 1), [(.010, r + .008), (.018, r + .008), (.0145, r)], 22, 40); turned(f, 'light_head', c + V(0, dy, .010), c + V(0, dy, 1), [(.012, r), (.020, r * .82), (.026, r * .45), (.0275, 0)], 22, 60)
    both(f, lambda q: tube(q, 'light_head', [p + V(0, 0, .0245 - .022) for p in [c + V(x, y, .022) for x, y in ((.044, .062), (.068, .052), (.078, .026), (.072, -.008), (.056, -.038))]], .0052, 6, crease=70))
    q = np.array(sh(.985, .027)); G = Mesh(); fan = tuple(range(14)); ctr = np.vstack([q, c + V(0, 0, .040)]); FF = [(i, (i + 1) % 14, 14) for i in range(14)]; e = np.cross(ctr[1] - ctr[0], ctr[14] - ctr[0]); G.soup('glass', ctr, [t if e[2] > 0 else t[::-1] for t in FF], 80); f.merge(G)
    both(f, lambda q: bar(q, 'trim', [(at(.700, .046, LG - .004), .014, .034, .005), (V(.092, .962, .520), .012, .030, .004)])); net(f, 'paint', [[(0, 1.052, .536), (.046, 1.050, .534), (.082, 1.034, .524), (.100, 1.004, .508)], [(0, 1.092, .496), (.048, 1.089, .493), (.086, 1.068, .482), (.106, 1.026, .468)], [(0, 1.122, .448), (.044, 1.118, .446), (.076, 1.098, .438), (.094, 1.060, .428)]], 9, 10, thick=.004, out=(0, .95, .40)); f.merge(_half(f))
    Rd = rot('x', -38); d0 = V(0, 1.092, .430); box(f, 'trim', d0, (.148, .086, .020), .010, R=Rd @ np.diag([1, 1, 1])); box(f, 'glass', d0 + Rd @ V(0, 0, -.0112), (.128, .068, .002), R=Rd, faces=('-z',)); bar(f, 'trim', [(at(.815, .050), .060, .012, .004), (d0 + V(0, -.012, .006), .050, .012, .004)])
    both(f, lambda q: (rod(q, 'trim', at(.640, .055, LG + .010), at(.640, .075, LG + .062), .0062, 6), lamp_pod(q, at(.640, .080, LG + .078), 1)))
    # front mudguard and its arms
    fender(f, 'paint', hF, .314, 44, 142, lambda a: [(0, .006), (.042, .001), (.066, -.014), (.072 - .016 * abs((a - 90) / 60) ** 3, -.040 + .012 * abs((a - 90) / 60) ** 2)], 22, .004); both(f, lambda q: bar(q, 'trim', [(V(.071, .588, .700), .006, .060, .002), (at(.262, .030, .088), .010, .050, .003), (at(.200, .026, .094), .010, .040, .003)]))
    wF = cast_wheel(.300, .120, .216, .082); [brake(wF, x, .098, .157, .0024) for x in (.079, -.079)]; wR = cast_wheel(.315, .180, .218, .092, grooves=(-.6, -.2, .2, .6)); brake(wR, -.098, .074, .112, .002); sprocket(wR, .107, .0935, 40); cover(wR, 'trim', [(.103, 0), (.103, .052), (.088, .060), (.05, .060)], (0, 0, 0), 1, 20, 35)
    # ---- far model
    l = Mesh(); l.merge(wheel_lod(.300, .120, .216), at=hF); l.merge(wheel_lod(.315, .180, .218), at=hR); net(l, 'paint', [[(x, y, z) for x, y in r[::1]] for z, r in T], 6, 7, sym=True, caps='ab')
    net(l, 'interior', [[(0, .846, -.08), (.09, .826, -.08), (0, .77, -.08)], [(0, .802, -.21), (.15, .782, -.21), (0, .74, -.21)], [(0, .850, -.37), (.13, .830, -.37), (0, .78, -.37)], [(0, .902, -.66), (.075, .884, -.66), (0, .85, -.66)]], 6, 5, sym=True, caps='ab'); net(l, 'paint', [[(0, .76, -.22), (.148, .745, -.22), (0, .69, -.22)], [(0, .84, -.43), (.134, .815, -.43), (0, .755, -.43)], [(0, .892, -.79), (.055, .880, -.79), (0, .862, -.79)]], 5, 5, sym=True, caps='ab')
    loft(l, 'trim', [[(x, y, z) for z, y in prof[::2] + [prof[-1]]] for x in (-.18, .18)], 40); box(l, 'rim', base + up * .11, (.262, .23, .19), R=R); box(l, 'trim', (0, .600, .372), (.34, .26, .03), R=Rr); both(l, lambda q: (bar(q, 'rim', [(V(.04, .90, .36), .04, .10, .01), (V(.157, .752, .085), .03, .09, .01), (V(.128, .40, -.21), .035, .09, .01)]), bar(q, 'trim', [(V(.10, .42, -.24), .03, .07, .01), (V(.130, .315, -.72), .027, .05, .01)]), net(q, 'paint', [[(.120, .87, .46), (.128, .77, .46)], [(.17, .895, .33), (.170, .72, .33)], [(.155, .84, .03), (.160, .79, .02)]], 4, 2, thick=.004, out=(0, .8, .2)), rod(q, 'chrome', at(.03, .03, LG), at(.30, .03, LG), .021, 6), rod(q, 'rim', at(.29, .03, LG), at(.85, .03, LG), .028, 6)))
    tube(l, 'chrome', [(0, .60, .26), (0, .42, .30), (-.01, .20, .10), (-.10, .22, -.18), (-.176, .32, -.33)], (.05, .05, .034, .025, .025), 6); loft(l, 'rim', [ring(0, .8), ring(.04, 1), ring(L, .95)], 60); tube(l, 'trim', [V(-.376, *g1[1:]), V(-.17, c0[1] + .02, c0[2] - .03), V(0, *c0[1:]), V(.17, c0[1] + .02, c0[2] - .03), V(.376, *g1[1:])], .015, 5); loft(l, 'trim', [sh(.5, -.08)[::2], sh(1, 0)[::2], sh(1, .02)[::2]], 40); r = [c + V(p * .9, q2 * .9, .024) for p, q2 in [(0, .078), (.086, .062), (.07, -.052), (0, -.088), (-.07, -.052), (-.086, .062)]]; e = np.cross(r[1] - r[0], r[2] - r[0]); l.soup('light_head', r, [tuple(range(6)) if e[2] > 0 else tuple(range(6))[::-1]]); box(l, 'light_tail', V(0, .878, -.80), (.10, .024, .02)); bar(l, 'trim', [(V(0, .84, -.70), .08, .02, .005), (V(0, .60, -.895), .20, .012, .004)])
    fender(l, 'paint', hF, .314, 44, 142, [(0, .006), (.066, -.014)], 6, .004); fender(l, 'trim', hR, .329, 38, 112, [(0, 0), (.088, -.022)], 5, .004); both(l, lambda q: (box(q, 'trim', V(.355, 1.235, .30), (.14, .07, .02)), rod(q, 'trim', V(.16, .368, -.28), V(.244, .368, -.28), .012, 4)))
    em = dict(seat_driver=(0, .802, -.215), seat_passenger=(0, .888, -.500), grip_L=(g0 + (g1 - g0) * .5), peg_L=(.206, .382, -.282), peg2_L=(.200, .521, -.482), lamp_F=(0, .966, .565), lamp_T=(0, .878, -.812), steer=O)
    return dict(body=b, fork=f, wF=wF, wR=wR, lod=l, hF=hF, hR=hR, O=O, em=em, piv=V(.112, .262, -.045), tip=V(.262, .050, .035), rake=24.5)
def _half(f):
    """the little screen is only built for the left half: mirror it"""
    P = f.parts['paint'][-6:]; m = Mesh(); q = Mesh(); q.parts['paint'] = [p for p in P if p[0][:, 1].min() > .98 and p[0][:, 0].min() > -1e-4]; return m.merge(q, flipx=True)

# ------------------------------------------------------------------ the cruiser
def cruiser():
    hF, hR = V(0, .335, .86), V(0, .330, -.79); st = Steer(hF, 32, .040, .885); O = st.O; b, f = Mesh(), Mesh(); at = st.at; tH = (O[1] - st.A[1]) / st.up[1]
    # ---- cradle frame
    turned(b, 'paint', at(tH - .085), at(tH + .085), [(0, .020), (0, .040), (.014, .042), (.030, .035), (.140, .035), (.156, .042), (.170, .040), (.170, .020)], 18, 35)
    both(b, lambda q: (pipe(q, 'trim', [V(.030, .842, .452), V(.072, .640, .425), V(.092, .400, .392), V(.098, .235, .330), V(.100, .190, .230), V(.100, .185, .000), V(.104, .200, -.260), V(.112, .300, -.345), V(.112, .480, -.360)], .0155, 8, 26), pipe(q, 'trim', [V(.112, .470, -.360), V(.120, .600, -.420), V(.128, .640, -.620), V(.132, .640, -.760)], .0140, 8, 11)))
    pipe(b, 'trim', [V(0, .880, .440), V(0, .800, .300), V(0, .735, .060), V(0, .690, -.200), V(0, .640, -.360)], .0240, 8, 12)
    # ---- V-twin: round case, two finned cylinders, rocker boxes, push rods, covers
    c = V(0, .345, .020); lathe(b, 'trim', [(.098, 0), (.098, .120), (.090, .136), (.070, .146), (-.070, .146), (-.090, .136), (-.098, .120), (-.098, 0)], 30, 32, at=c); loft(b, 'trim', [[(x, y, z) for z, y in ((-.100, .235), (-.330, .240), (-.350, .300), (-.345, .420), (-.290, .470), (-.120, .465))] for x in (-.092, .092)], 40); both(b, lambda q: [bolt(q, c + V(.098, .110 * math.cos(a), .110 * math.sin(a)), .007, .004) for a in np.radians((20, 65, 110, 155, 200, 245, 290, 335))])
    for tilt, x0 in ((24, .012), (-24, -.012)):
        R = rot('x', tilt); up = R @ V(0, 1, 0); p0 = c + up * .120 + V(x0, 0, 0); pt = lambda x, y, z: p0 + R @ V(x, y, z)
        loft(b, 'trim', [[pt(x, y, z) for x, z in rrect(.118, .118, .052, 3)] for y in (-.02, .165)], 50)
        for i in range(9): k = 1 - .012 * abs(i - 4); y = .010 + i * .0168; loft(b, 'trim', [[pt(x, y + dy, z) for x, z in rrect(.176 * k * e, .162 * k * e, .046, 2)] for dy, e in ((0, .985), (.0022, 1), (.0044, .985))], 40)
        for i in range(3): y = .168 + i * .0150; loft(b, 'rim', [[pt(x, y + dy, z) for x, z in rrect(.184 * e, .150 * e, .034, 2)] for dy, e in ((0, .985), (.0025, 1), (.0050, .985))], 40)
        loft(b, 'trim', [[pt(x, y, z) for x, z in rrect(.140, .112, .040, 2)] for y in (.160, .215)], 50); loft(b, 'chrome', [[pt(x, y, z) for x, z in rrect(w, d, .030, 3)] for y, w, d in ((.208, .172, .134), (.228, .172, .134), (.248, .160, .120), (.256, .128, .088))], 38)
        for x, z in ((.066, .046), (-.066, .046), (.066, -.046), (-.066, -.046)): b.merge(_b(.0075, .006, 'chrome', 6), R=R @ rot('z', 90), at=pt(x, .247, z))
        for dz in (.017, -.017): q0 = c + V(-.092, .060, (1 if tilt > 0 else -1) * .040 + dz); rod(b, 'chrome', q0, pt(-.084, .205, dz * 1.2), .0092, 8); turned(b, 'chrome', q0, pt(-.084, .205, dz * 1.2), [(.000, .0125), (.022, .0125), (.024, .009)], 8, 35)
        rod(b, 'trim', pt(.092, .180, .030), pt(.128, .200, .034), .0085, 8); pipe(b, 'trim', [pt(.128, .200, .034), pt(.135, .235, .02), V(.040, .705, .02)], .0045, 5, 6, caps=False)
    cover(b, 'chrome', [(.046, 0), (.046, .058), (.040, .070), (.026, .084), (-.01, .088)], (-.098, .340, .020), -1, 28, 32, 5, .072, .036); cover(b, 'trim', [(.0475, 0), (.0475, .044), (.045, .047)], (-.098, .340, .020), -1, 24, 30)
    # primary cover: long oval on the left, clutch cover on it
    ov = lambda k: [(math.cos(t) * r * k + zc, math.sin(t) * r * k) for zc, r, ts in ((.045, .086, np.linspace(-90, 90, 9)), (-.215, .100, np.linspace(90, 270, 9))) for t in np.radians(ts)]
    loft(b, 'chrome', [[(x, .335 + y, z) for z, y in ov(k)] for x, k in ((.094, 1), (.128, 1), (.140, .95), (.146, .86))], 40); cover(b, 'chrome', [(.014, 0), (.014, .052), (.008, .060), (-.004, .064)], (.146, .335, -.215), 1, 26, 32, 5, .056, .010); cover(b, 'chrome', [(.010, 0), (.010, .024), (-.002, .030)], (.146, .335, .045), 1, 18, 32)
    [bolt(b, V(.141, .335 + y * .92, z), .006, .004) for z, y in ov(1)[::3]]
    # air cleaner and carburettor on the right
    turned(b, 'trim', V(-.060, .560, .005), V(-.160, .560, .005), [(0, .030), (.070, .034), (.090, .034)], 14, 40); cover(b, 'chrome', [(.046, 0), (.046, .040), (.040, .064), (.028, .078), (.010, .082), (0, .080), (0, 0)], (-.140, .560, .005), -1, 32, 32); cover(b, 'paint', [(.0475, 0), (.0475, .036), (.045, .039)], (-.140, .560, .005), -1, 26, 32); cover(b, 'chrome', [(.052, 0), (.051, .010), (.047, .013)], (-.140, .560, .005), -1, 12, 40)
    # ---- exhaust: two long pipes on the right
    for i, (z0, y0, P) in enumerate(((.190, .500, [V(-.060, .500, .180), V(-.112, .478, .232), V(-.150, .380, .260), V(-.160, .270, .200), V(-.162, .240, .080), V(-.164, .238, -.120), V(-.166, .246, -.340)]), (-.150, .520, [V(-.060, .520, -.146), V(-.112, .500, -.190), V(-.152, .430, -.215), V(-.160, .356, -.250), V(-.163, .338, -.330)]))):
        pipe(b, 'chrome', P, .0215, 12, 22 if i == 0 else 13, caps=False); a = P[-1]; e = V(-.170, a[1] + .020, -.960 if i == 0 else -.860); L = np.linalg.norm(e - a); turned(b, 'chrome', a, e, [(-.020, .021), (.030, .036), (.060, .042), (L - .050, .046), (L, .048), (L, .040), (L - .06, .034), (L - .061, 0)], 20, 32); turned(b, 'trim', P[0], P[1], [(-.006, .030), (.012, .030), (.016, .022)], 12, 35)
    pipe(b, 'chrome', [V(-.186, .392, .254), V(-.196, .300, .200), V(-.196, .272, .090), V(-.196, .270, -.080)], (.012, .020, .020, .012), 8, 10)
    # ---- teardrop tank with dash, cap, badge
    T = [(.392, [(0, .862), (.036, .858), (.052, .838), (.044, .812), (0, .800)]), (.335, [(0, .908), (.080, .894), (.122, .846), (.098, .786), (0, .768)]), (.220, [(0, .935), (.098, .918), (.160, .852), (.128, .768), (0, .744)]), (.080, [(0, .918), (.090, .902), (.152, .836), (.122, .752), (0, .726)]), (-.060, [(0, .858), (.064, .846), (.108, .794), (.090, .732), (0, .706)]), (-.150, [(0, .788), (.030, .784), (.050, .762), (.044, .734), (0, .722)])]
    tk = net(b, 'paint', [[(x, y, z) for x, y in r] for z, r in T], 26, 22, sym=True, caps='ab'); net(b, 'chrome', [[(x * w, y, z) for x, y in ((0, h), (.020, h - .001), (.034, h - .010), (.036, h - .022))] for z, h, w in ((.345, .893, .4), (.260, .945, .95), (.140, .943, 1), (.020, .912, .85), (-.090, .830, .35))], 14, 7, sym=False, out=(0, .8, .1)); b.merge(_strip(b))
    turned(b, 'interior', V(0, .938, .215), V(0, .980, .200), [(.004, .040), (.012, .038), (.013, 0)], 24, 35); turned(b, 'chrome', V(0, .938, .215), V(0, .980, .200), [(0, .046), (.012, .045), (.016, .040), (.012, .038)], 24, 40)
    both(b, lambda q: (turned(q, 'chrome', V(.090, .902, .140), V(.130, .990, .140), [(-.01, .030), (.010, .030), (.016, .025), (.018, 0)], 18, 35), box(q, 'chrome', V(.1555, .858, .175), (.006, .026, .110), .0025, R=rot('z', 6) @ rot('y', 3))))
    # ---- saddle, passenger pad, fenders, side covers
    net(b, 'interior', [[(x, y, z) for x, y in r] for z, r in [(-.085, [(0, .772), (.050, .768), (.074, .748), (.060, .722), (0, .714)]), (-.150, [(0, .712), (.094, .714), (.140, .700), (.128, .664), (0, .652)]), (-.235, [(0, .690), (.120, .696), (.180, .686), (.168, .646), (0, .632)]), (-.320, [(0, .704), (.122, .712), (.182, .700), (.166, .652), (0, .640)]), (-.385, [(0, .766), (.094, .768), (.140, .744), (.120, .690), (0, .676)])]], 18, 18, sym=True, caps='ab')
    net(b, 'interior', [[(x, y, z) for x, y in r] for z, r in [(-.378, [(0, .768), (.060, .766), (.092, .748), (.090, .720), (0, .708)]), (-.450, [(0, .780), (.082, .778), (.118, .760), (.112, .728), (0, .714)]), (-.570, [(0, .776), (.078, .774), (.108, .756), (.100, .728), (0, .712)]), (-.680, [(0, .738), (.046, .736), (.072, .722), (.066, .704), (0, .694)])]], 14, 15, sym=True, caps='ab')
    fender(b, 'paint', hR, .362, 16, 176, lambda a: [(0, .012), (.058, .008), (.098, -.012), (.112, -.050), (.114, -.095 + .018 * float(sstep(120, 176, a)))], 30, .004)
    both(b, lambda q: (bar(q, 'chrome', [(V(.126, .634, -.540), .010, .024, .004), (V(.128, .648, -.660), .010, .034, .004), (V(.126, .636, -.810), .010, .030, .004), (V(.122, .592, -.935), .008, .018, .003)]), loft(q, 'paint', [[(x, .520 + y * k, -.255 + z * k) for z, y in rrect(.150, .170, .050, 3)] for x, k in ((.090, 1), (.122, 1), (.134, .90), (.138, .70))], 45), bolt(q, V(.138, .520, -.255), .010, .004)))
    box(b, 'trim', V(0, .682, -.575), (.110, .070, .130), .010)
    # tail lamp, plate, indicators
    tl = t = V(0, .628, -1.022); d = V(0, .18, -1); turned(b, 'chrome', t + V(0, 0, .055), t + V(0, 0, .055) + d, [(-.02, .020), (.010, .036), (.050, .042), (.056, .042), (.056, .036)], 20, 40); turned(b, 'light_tail', t + V(0, 0, .055), t + V(0, 0, .055) + d, [(.050, .038), (.064, .034), (.072, .020), (.074, 0)], 20, 60); bar(b, 'chrome', [(V(0, .560, -1.075), .060, .014, .004), (V(0, .535, -1.128), .060, .012, .004), (V(0, .480, -1.158), .050, .008, .003)]); box(b, 'chrome', V(0, .487, -1.158), (.244, .070, .004), .0015, R=rot('x', 19.8)); plate(b, V(0, .488, -1.163), V(0, .36, -1), .236, .060)
    rod(b, 'chrome', V(-.150, .560, -1.050), V(.150, .560, -1.050), .0075, 8); both(b, lambda q: lamp_pod(q, V(.165, .560, -1.056), -1, .056, .056, .056, True))
    # ---- swing arm, twin shocks, belt
    both(b, lambda q: (bar(q, 'trim', [(V(.112, .325, -.345), .034, .056, .012), (V(.128, .325, -.480), .026, .050, .010), (V(.132, .330, -.790), .026, .054, .012), (V(.132, .330, -.840), .020, .038, .009)], 42, 2),))
    both(b, lambda q: (turned(q, 'chrome', V(.156, .372, -.720), V(.150, .628, -.585), [(0, .010), (.010, .013), (.120, .013), (.122, .026), (.250, .028), (.262, .026), (.264, .013), (.290, .010)], 14, 35), coil(q, 'chrome', V(.156, .372, -.720) + V(-.0003, .015, -.008) * 1, V(.153, .505, -.650), .0255, .0050, 6), rod(q, 'trim', V(.120, .372, -.720), V(.168, .372, -.720), .010, 8), rod(q, 'trim', V(.120, .628, -.585), V(.162, .628, -.585), .010, 8), cover(q, 'chrome', [(.012, 0), (.012, .015), (0, .019)], (.144, .330, -.790), 1, 6, 30))); rod(b, 'chrome', V(-.146, .330, -.790), V(.146, .330, -.790), .0100, 10)
    S2 = []; B0, B1 = V(.110, .335, -.290), V(.110, .330, -.790); ang = lambda n, a0, a1: np.radians(np.linspace(a0, a1, n)); loop = [B0 + V(0, .046 * math.cos(a), .046 * math.sin(a)) for a in ang(7, 0, 180)] + [B1 + V(0, -.112 * math.cos(a), -.112 * math.sin(a)) for a in ang(15, 0, 180)]; loop = [p for p in loop]; loft(b, 'trim', [[p + V(dx, 0, 0) + nrm(p - (B0 if i < 7 else B1)) * dr for dx, dr in ((.011, 0), (.011, .005), (-.011, .005), (-.011, 0))] for i, p in list(enumerate(loop + loop[:1]))[::-1]], 50, caps=False)
    # ---- rests, floor boards forward, pedals, box for tools
    def rests(q):
        bar(q, 'trim', [(V(.100, .260, .320), .018, .040, .005), (V(.150, .262, .330), .020, .034, .005)]) ; box(q, 'chrome', V(.200, .268, .300), (.096, .012, .270), .005, R=rot('x', -7)); box(q, 'trim', V(.200, .2765, .301), (.082, .007, .250), .003, R=rot('x', -7)); [box(q, 'interior', V(.200, .2815 + (i - 4) * .0033, .301 + (i - 4) * .027), (.070, .003, .008), .001, R=rot('x', -7)) for i in range(9)]
        rod(q, 'trim', V(.105, .235, .250), V(.180, .258, .255), .010, 8); bar(q, 'trim', [(V(.112, .330, -.370), .014, .030, .004), (V(.150, .352, -.400), .014, .026, .004)]); peg(q, V(.150, .354, -.400), V(.232, .354, -.400))
    both(b, rests); pipe(b, 'chrome', [V(.150, .262, .330), V(.168, .300, .400), V(.170, .345, .455)], .0068, 6, 7); rod(b, 'trim', V(.168, .345, .455), V(.216, .345, .455), .0100, 8); pipe(b, 'chrome', [V(-.150, .262, .330), V(-.172, .300, .400), V(-.176, .335, .430)], .0068, 6, 7); box(b, 'trim', V(-.196, .342, .434), (.062, .012, .050), .004, R=rot('x', -40)); rod(b, 'chrome', V(.150, .268, .320), V(.146, .330, .080), .0050, 6)
    both(b, lambda q: pipe(q, 'chrome', [V(.030, .620, .440), V(.120, .600, .462), V(.235, .520, .455), V(.250, .400, .430), V(.180, .262, .400), V(.092, .240, .345)], .0145, 9, 18)); turned(b, 'chrome', V(0, .400, .420), V(0, .400, .500), [(0, 0), (0, .030), (.020, .042), (.030, .042), (.034, .034), (.030, 0)], 18, 35)   # engine guard, horn
    # ---- steering part
    LG = .118; both(f, lambda q: (turned(q, 'chrome', at(.300, .040, LG), at(1, .040, LG), [(0, .0205), (.360, .0205)], 16, 40), turned(q, 'chrome', at(-.030, .040, LG), at(1, .040, LG), [(0, .012), (0, .026), (.010, .031), (.300, .0305), (.312, .034), (.344, .034), (.350, .026), (.352, .020)], 18, 35), turned(q, 'chrome', at(tH - .130, .040, LG), at(1, .040, LG), [(0, .020), (0, .032), (.200, .032), (.204, .028)], 18, 35), turned(q, 'chrome', at(tH + .100, .040, LG), at(1, .040, LG), [(0, .024), (.008, .022), (.012, .012), (.013, 0)], 16, 40)))
    rod(f, 'chrome', V(-.140, *hF[1:]), V(.140, *hF[1:]), .0115, 12); both(f, lambda q: cover(q, 'chrome', [(.010, 0), (.010, .012), (0, .017)], (.150, *hF[1:]), 1, 12, 35))
    for t, h in ((tH - .104, .042), (tH + .094, .026)):
        sec = lambda x, w, dd: [at(t + dy * h / 2, .020 + dz, x) for dz, dy in ((-w, -1), (dd, -1), (dd + .004, 0), (dd, 1), (-w, 1), (-w - .004, 0))]; loft(f, 'chrome', [sec(-LG - .040, .010, .046), sec(-LG, .022, .060), sec(-.055, .046, .036), sec(0, .052, .032), sec(.055, .046, .036), sec(LG, .022, .060), sec(LG + .040, .010, .046)], 40)
    rod(f, 'trim', at(tH - .10), at(tH + .10), .019, 10); turned(f, 'chrome', at(tH + .104), at(2), [(0, .024), (.012, .024), (.016, .018), (.016, 0)], 6, 30); caliper(f, hF, .084, .118, 148, 'chrome')
    # wide bar pulled back
    c0 = at(tH + .165, .010); both(f, lambda q: turned(q, 'chrome', at(tH + .100, .008, .050), at(tH + .19, .010, .050), [(0, .017), (.048, .015), (.052, .020), (.078, .020), (.082, .012)], 14, 35)); g0, g1 = V(.352, c0[1] + .110, c0[2] - .165), V(.462, c0[1] + .098, c0[2] - .250)
    half = [V(0, *c0[1:]), V(.055, *c0[1:]), V(.110, c0[1] + .012, c0[2] - .004), V(.170, c0[1] + .070, c0[2] - .030), V(.250, c0[1] + .112, c0[2] - .086), g0]; P = [p * V(-1, 1, 1) for p in half[:0:-1]] + half; Bp = curve3(P, 35); tube(f, 'chrome', [g1 * V(-1, 1, 1)] + list(Bp) + [g1], .0127, 10, crease=60); A = {}
    for sg in (1, -1): A[sg] = lever_side(f, g0 * V(sg, 1, 1), g1 * V(sg, 1, 1), sg, 'chrome', 'chrome')
    pipe(f, 'trim', [A[-1][0] + V(.01, 0, .03), V(-.22, c0[1] + .06, c0[2] + .02), V(-.12, .900, .560), at(.36, .080, .060), at(.12, .020, .100)], .0045, 5, 16, caps=False); pipe(f, 'trim', [A[1][0] + V(-.01, 0, .03), V(.22, c0[1] + .06, c0[2] + .02), V(.09, .920, .540), V(.045, .800, .470)], .0045, 5, 12, caps=False); pipe(f, 'trim', [A[-1][0] + V(.03, -.01, .0), V(-.18, c0[1] + .05, c0[2] - .01), V(-.05, .880, .500)], .0038, 5, 10, caps=False)
    def mir(q): p = A[1][0] + V(0, .016, .006); pipe(q, 'chrome', [p, p + V(.006, .060, .004), p + V(.034, .120, -.006), p + V(.060, .140, -.016)], .0055, 6, 8); mirror(q, p + V(.090, .152, -.022), .110, .110, (-.16, .02, -1), 'chrome', .4999, 5)
    both(f, mir)
    # round headlamp, two small ones beside it, indicators
    h = at(tH - .01, .185); d = V(0, -.03, 1); turned(f, 'chrome', h - d * .085, h + d, [(0, 0), (.004, .030), (.022, .062), (.050, .082), (.080, .090), (.094, .094), (.100, .094), (.102, .086), (.094, .082)], 32, 40); turned(f, 'light_head', h - d * .085, h + d, [(.094, .083), (.106, .070), (.114, .044), (.117, .018), (.1175, 0)], 32, 60)
    both(f, lambda q: (bar(q, 'chrome', [(at(tH - .030, .060, LG - .010), .012, .036, .004), (h + V(.080, -.004, -.020), .012, .030, .004)]), rod(q, 'chrome', at(tH - .110, .078, .060), at(tH - .110, .092, .172), .0075, 8), turned(q, 'chrome', at(tH - .100, .070, .166), at(tH - .100, .070, .166) + V(0, -.03, 1), [(0, 0), (.004, .020), (.026, .040), (.044, .046), (.052, .046), (.053, .041), (.046, .038)], 20, 40), turned(q, 'light_head', at(tH - .100, .070, .166), at(tH - .100, .070, .166) + V(0, -.03, 1), [(.046, .039), (.056, .028), (.060, .012), (.0605, 0)], 20, 60), lamp_pod(q, at(tH - .150, .060, .176), 1, .050, .050, .050, True)))
    # front fender with braces
    fender(f, 'paint', hF, .362, 6, 158, lambda a: [(0, .012), (.044, .008), (.074, -.010), (.084, -.044), (.086, -.080 + .014 * abs((a - 82) / 76) ** 2)], 28, .004); both(f, lambda q: ([bar(q, 'chrome', [(at(.180, .030, .100), .007, .026, .002), (hF + V(.090, r * math.sin(a), r * math.cos(a)), .006, .022, .002)]) for a, r in ((math.radians(60), .330), (math.radians(120), .330))]))
    wF = spoke_wheel(.335, .130, .225, .072); brake(wF, .084, .092, .150); wR = spoke_wheel(.330, .180, .222, .092); brake(wR, -.100, .080, .126); disc(wR, 'chrome', .060, .112, .024, 60, .0015, .110, 60)
    caliper(b, hR, -.100, .108, 160, 'chrome', .8)
    # ---- far model
    l = Mesh(); l.merge(wheel_lod(.335, .130, .225, 'chrome'), at=hF); l.merge(wheel_lod(.330, .180, .222, 'chrome'), at=hR); net(l, 'paint', [[(x, y, z) for x, y in r] for z, r in T], 7, 7, sym=True, caps='ab'); net(l, 'interior', [[(0, .765, -.09), (.07, .745, -.09), (0, .71, -.09)], [(0, .69, -.235), (.18, .68, -.235), (0, .63, -.235)], [(0, .770, -.39), (.13, .74, -.39), (0, .68, -.39)], [(0, .740, -.68), (.07, .72, -.68), (0, .69, -.68)]], 6, 5, sym=True, caps='ab')
    fender(l, 'paint', hR, .362, 16, 176, [(0, .012), (.098, -.012), (.114, -.080)], 8, .004); fender(l, 'paint', hF, .362, 6, 158, [(0, .012), (.074, -.010), (.086, -.066)], 7, .004); lathe(l, 'trim', [(.10, 0), (.10, .146), (-.10, .146), (-.10, 0)], 10, 40, at=c); box(l, 'trim', (0, .35, -.23), (.19, .23, .22)); loft(l, 'chrome', [[(x, .335 + y, z) for z, y in ov(1)[::3]] for x in (.10, .14)], 40)
    for tilt in (24, -24): R = rot('x', tilt); box(l, 'trim', c + R @ V(0, .20, 0), (.176, .17, .162), R=R); box(l, 'chrome', c + R @ V(0, .335, 0), (.172, .09, .134), R=R)
    lathe(l, 'chrome', [(-.186, 0), (-.180, .07), (-.140, .082)][::-1], 10, 40, at=(0, .56, .005)); 
    for P, z1 in (([V(-.06, .50, .18), V(-.15, .38, .26), V(-.162, .24, .08), V(-.166, .246, -.34), V(-.17, .266, -.96)], 0), ([V(-.06, .52, -.146), V(-.152, .43, -.215), V(-.163, .338, -.33), V(-.17, .358, -.86)], 0)): tube(l, 'chrome', P, [.022] * (len(P) - 2) + [.034, .046], 6)
    both(l, lambda q: (rod(q, 'chrome', at(-.03, .04, LG), at(tH + .1, .04, LG), .030, 6), bar(q, 'trim', [(V(.112, .325, -.345), .03, .05, .01), (V(.132, .33, -.84), .024, .05, .01)]), rod(q, 'chrome', V(.156, .372, -.72), V(.15, .628, -.585), .027, 5), rod(q, 'trim', V(.09, .19, .28), V(.10, .19, -.30), .016, 4), rod(q, 'trim', V(.03, .84, .45), V(.095, .22, .32), .016, 4), box(q, 'trim', V(.200, .272, .300), (.096, .018, .27)), box(q, 'chrome', A[1][0] + V(.09, .168, -.016), (.11, .10, .025))))
    tube(l, 'chrome', [g1 * V(-1, 1, 1), g0 * V(-1, 1, 1), V(-.11, c0[1] + .012, c0[2]), V(.11, c0[1] + .012, c0[2]), g0, g1], .015, 5); turned(l, 'chrome', h - d * .085, h + d, [(0, 0), (.022, .062), (.10, .094)], 10, 50); turned(l, 'light_head', h - d * .085, h + d, [(.10, .09), (.112, 0)], 10, 60); turned(l, 'light_tail', tl, tl + V(0, .18, -1), [(0, .042), (.02, 0)], 8, 60); box(l, 'trim', V(0, .488, -1.158), (.24, .068, .01), R=rot('x', 19.8))
    em = dict(seat_driver=(0, .692, -.240), seat_passenger=(0, .780, -.500), grip_L=(g0 + (g1 - g0) * .5), peg_L=(.200, .286, .300), peg2_L=(.198, .367, -.400), lamp_F=h + V(0, 0, .035), lamp_T=tl + V(0, 0, -.022), steer=O)
    return dict(body=b, fork=f, wF=wF, wR=wR, lod=l, hF=hF, hR=hR, O=O, em=em, piv=V(.104, .190, .060), tip=V(.272, .048, .110), rake=32)
def _strip(b):
    """right half of the chrome strip on the tank"""
    p = b.parts['chrome'][-1]; m = Mesh(); m.add('chrome', p[0] * [-1, 1, 1], p[1] * [-1, 1, 1], p[2][:, ::-1]); return m

def make(name):
    D = {'motorbike': roadster, 'cruiser': cruiser}[name](); plate_tex(); sc = Scene(); sc.mesh('body', D['body']); sc.mesh('lod1', D['lod']); O = D['O']
    sc.mesh('fork', Mesh().merge(D['fork'], at=-O), at=O); sc.mesh('wheel_F', D['wF'], at=D['hF']); sc.mesh('wheel_R', D['wR'], at=D['hR']); stand(sc, D['piv'], D['tip'], 'trim' if name == 'motorbike' else 'chrome')
    for k, p in D['em'].items():
        sc.empty(k, p)
        if k.endswith('_L'): sc.empty(k[:-1] + 'R', np.asarray(p, float) * V(-1, 1, 1))
    al = np.vstack([p[0] for q in (D['body'], D['fork']) for L in q.parts.values() for p in L]); print(name, 'box', al.min(0).round(3), al.max(0).round(3), 'rake', D['rake'], {k: D['body'].tris(k) for k in D['body'].parts}); return sc.export(name + '.glb')
if __name__ == '__main__':
    for k in sys.argv[1:] or ('motorbike', 'cruiser'): make(k)
