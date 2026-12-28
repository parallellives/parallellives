"""Road wheels: tyre with sidewall, alloy rim, brake disc. Built for the left side (+X outside)."""
from vlib import *

def tyre_prof(R, w, rr):
    """(axial, radius) from the outer bead over the tread to the inner bead"""
    h = R - rr; a = w / 2
    return [(a*.80, rr - .004), (a*.90, rr + .10*h), (a*1.0, rr + .42*h), (a*.985, rr + .70*h), (a*.90, R - .055*h - .004), (a*.72, R),
            (-a*.72, R), (-a*.90, R - .055*h - .004), (-a*.95, rr + .3*h)]

def wheel(R=.332, w=.225, rr=.232, style='five', n=30, dish=.018, mats=('rim', 'trim')):
    m = Mesh(); a = w / 2; rim, dark = mats
    lathe(m, 'tire', tyre_prof(R, w, rr), n, 48)
    # rim flange and barrel (seen from outside)
    lathe(m, rim, [(-a*.2, rr - .030), (a*.62, rr - .024), (a*.80, rr - .014), (a*.86, rr - .008), (a*.87, rr + .003), (a*.80, rr + .006)], n, 40)
    if style != 'bus': lathe(m, 'chrome', [(-a*.18, .0), (-a*.18, rr*.70)], 20, 30)                                 # brake disc
    if style != 'bus': lathe(m, 'trim', [(-a*.22, rr*.6), (-a*.22, rr - .028)], 20, 30)
    out = a * .80 - dish                                       # axial position of the hub face
    def spoke(a0, r0, r1, w0, w1, x0, x1, t0=.030, t1=.022, mat=rim, bend=0, mid=.5):
        """tapered beam with a crowned face; x = axial position of its face"""
        secs = []
        for u in (0, mid, 1):
            r = r0 + (r1 - r0) * u; wd = w0 + (w1 - w0) * u; x = x0 + (x1 - x0) * u ** 1.7; t = t0 + (t1 - t0) * u; b = bend * math.sin(math.pi * u)
            ring = [(x - t, -wd*.42), (x - .006, -wd*.5), (x, -wd*.30), (x, wd*.30), (x - .006, wd*.5), (x - t, wd*.42)]
            c, s = math.cos(a0), math.sin(a0)
            secs.append([(px, r * c - (py + b) * s, r * s + (py + b) * c) for px, py in ring])
        S = np.array(secs).reshape(-1, 3); F = [f for f in grid_faces(3, 6)]
        tri = S[list(F[2][:3])]
        if np.cross(tri[1] - tri[0], tri[2] - tri[0])[0] < 0: F = [f[::-1] for f in F]
        m.soup(mat, S, F, 32)
    e = a * .74
    if style == 'five':        # five split spokes
        for k in range(5):
            c = 2 * math.pi * k / 5 + math.pi / 2
            for sg in (-1, 1): spoke(c + sg * .155, .045, rr - .010, .036, .030, out, e, bend=sg * .004)
    elif style == 'ten':
        for k in range(10): spoke(2 * math.pi * k / 10, .045, rr - .010, .030, .026, out, e)
    elif style == 'blade':     # five broad blades with dark inserts
        for k in range(5):
            c = 2 * math.pi * k / 5 + math.pi / 2
            spoke(c, .04, rr - .010, .060, .098, out, e); spoke(c + math.pi / 5, .05, rr - .012, .030, .034, out - .014, e - .012, mat=dark)
    elif style == 'steel':     # plastic cover of a delivery van
        lathe(m, rim, [(out + .012, 0), (out + .012, .05), (out - .004, .075), (out - .004, rr * .62), (out + .010, rr * .74), (e, rr - .008)], n, 25)
        for k in range(8):
            c = 2 * math.pi * (k + .5) / 8; box(m, dark, (out + .001, .60 * rr * math.cos(c) * .93, .60 * rr * math.sin(c) * .93), (.012, .030, .020), R=rot('x', math.degrees(c)), faces=('+x', '-y', '+y', '-z', '+z'))
    elif style == 'bus':       # disc wheel with hand holes and exposed nuts; dish > 0 sits deep (rear axle)
        lathe(m, rim, [(out + .055, 0), (out + .050, .075), (out + .012, .095), (out, .125), (out + .004, rr * .60), (out + .012, rr * .74), (min(out + .02, e), rr * .90), (min(out + .02, e) - .02, rr - .012)], n, 30)
        for k in range(8):
            c = 2 * math.pi * (k + .5) / 8; box(m, 'trim', (out + .0055, .70 * rr * math.cos(c), .70 * rr * math.sin(c)), (.012, .052, .042), R=rot('x', math.degrees(c)), faces=('+x',))
        for k in range(10):
            c = 2 * math.pi * k / 10; lathe(m, 'chrome', [(out + .022, 0), (out + .020, .012), (out, .013)], 5, 30, at=(0, .150 * math.cos(c), .150 * math.sin(c)))
    if style not in ('steel', 'bus'):
        lathe(m, rim, [(out + .003, .034), (out + .002, .052), (out - .008, .062), (out - .03, .066)], 15, 40)
        lathe(m, dark, [(out + .007, 0), (out + .006, .026), (out + .001, .034)], 10, 40)
        for k in range(5):
            c = 2 * math.pi * (k + .5) / 5; lathe(m, 'trim', [(out + .0035, 0), (out + .0035, .0072)], 5, 40, at=(0, .047 * math.cos(c), .047 * math.sin(c)))
    return m

def wheel_lod(R, w, rr, n=14):
    m = Mesh(); a = w / 2
    lathe(m, 'tire', [(a*.92, rr), (a*.95, R), (-a*.95, R)], n, 50)
    lathe(m, 'rim', [(a*.93, 0), (a*.92, rr)], n, 60)
    return m
