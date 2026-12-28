"""Interior furniture shared by the road vehicles. +X left, +Z front."""
from vlib import *

def cushion(m, mat, secs, crease=50):
    """secs: (centre(3), width, thickness, tilt deg about x) -> rounded slab lofted through the sections"""
    S = []
    for c, w, t, tl in secs:
        r = rrect(w, t, min(w, t) * .42, 1); R = rot('x', tl)
        S.append([np.asarray(c, float) + R @ V(px, py, 0) for px, py in r])
    loft(m, mat, S, crease)

def seat(m, x, y, z, w=.50, mat='interior', head=True, recline=20):
    """y = hip height above ground, z = hip"""
    base = y - .13
    # squab: sections along z
    S = []
    for dz, dy, ww, t in ((-.17, -.01, .84, .11), (-.08, 0, 1.0, .15), (.30, .04, .97, .15), (.385, .025, .80, .08)):
        r = rrect(w * ww, t, .045, 1); S.append([(x + px, base + dy + py, z + dz) for px, py in r])
    loft(m, mat, S, 55)
    a = math.radians(recline); up = V(0, math.cos(a), -math.sin(a)); n = V(0, math.sin(a), math.cos(a)); o = V(x, base + .03, z - .13); S = []
    for u, ww, t, b in ((0, .80, .10, 0), (.10, .95, .14, 0), (.48, .98, .14, .003), (.66, .74, .10, -.01), (.70, .6, .05, -.012)):
        r = rrect(w * ww, t, .045, 1); S.append([o + up * u + n * (py + b) + V(px, 0, 0) for px, py in r])
    loft(m, mat, S, 55)
    if head:
        S = []
        for u, ww, t in ((0, .22, .06), (.04, .27, .10), (.14, .27, .10), (.185, .20, .05)):
            r = rrect(ww, t, .04, 1); S.append([o + up * .72 + V(px, u, py + .02 - u * .12) for px, py in r])
        loft(m, mat, S, 60)
    box(m, 'trim', (x, base - .12, z + .08), (w * .8, .13, .40), faces=('-x', '+x', '-z', '+z'))

def steering(m, c, r=.185, tilt=24, n=16):
    R = rot('x', -tilt); c = np.asarray(c, float)       # wheel plane faces the driver (-z) leaning back
    a = np.arange(n) * 2 * math.pi / n
    tube(m, 'trim', [c + R @ V(r * math.cos(t), r * math.sin(t), 0) for t in a], .0150, 4, closed=True, crease=70)
    box(m, 'trim', c + R @ V(0, -.01, .012), (.15, .11, .04), .02, R=R)
    for q in ((.115, .0, .08, .03), (-.115, .0, .08, .03)): box(m, 'trim', c + R @ V(q[0], q[1], .010), (.11, .03, .016), R=R)
    box(m, 'trim', c + R @ V(0, -.115, .010), (.035, .13, .016), R=R)
    tube(m, 'trim', [c + R @ V(0, 0, .02), c + R @ V(0, -.05, .22)], .035, 6, caps=False)

def loft_x(m, mat, prof, xs, crease=35, caps=True):
    """extrude a (z, y) profile over x; prof may be a function of x"""
    S = [[(x, y, z) for z, y in (prof(x) if callable(prof) else prof)] for x in xs]
    loft(m, mat, S, crease, caps=caps)
