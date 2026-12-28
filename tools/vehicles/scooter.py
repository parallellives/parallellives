"""Rental kick e-scooter. `steer` is tilted so that its local Y is the steering axis; wheel_F and the grips are its children."""
from vlib import *

TILT = -14.0; O = V(0, .125, .445); WR = .125; HZ = -.445           # steering pivot, wheel radius, rear hub z

def tyre(m, r=WR, w=.054, n=26):
    a = w / 2; h = r - .038
    lathe(m, 'tire', [(a*.55, h), (a*.95, h + .010), (a, r - .016), (a*.72, r - .004), (0, r), (-a*.72, r - .004), (-a, r - .016), (-a*.95, h + .010), (-a*.55, h)], n, 50)
    for sg in (1, -1):
        k = Mesh(); lathe(k, 'rim', [(.020, .0), (.022, .020), (.010, .034), (.010, h - .012), (a*.62, h - .002), (a*.60, h + .002)], n, 32)
        for i in range(5):
            c = 2 * math.pi * i / 5; lathe(k, 'trim', [(.0115, 0), (.0115, .0105)], 6, 30, at=(0, .060 * math.cos(c), .060 * math.sin(c)))
        lathe(k, 'chrome', [(.050, 0), (.050, .009), (.020, .010)], 6, 30); m.merge(k, flipx=sg < 0)

def ring(w, h, r, y, z, x=0, n=2, tilt=0):
    R = rot('x', tilt); return [V(x, y, z) + R @ V(a, b, 0) for a, b in rrect(w, h, r, n)]
def ringy(w, d, r, y, z=0, n=2): return [(a, y, z + b) for a, b in rrect(w, d, r, n)]      # horizontal section
def arc(m, mat, c, r, a0, a1, w, n=9, th=.006):
    """mudguard: curved strip round an axle at c, angles from +Z towards +Y"""
    S = []
    for a in np.radians(np.linspace(a0, a1, n)):
        d = V(0, math.sin(a), math.cos(a)); S.append([V(*c) + d * rr + V(x, 0, 0) for x, rr in ((-w/2, r - .012), (-w/2*.92, r + th*.5), (-w/2*.5, r + th), (w/2*.5, r + th), (w/2*.92, r + th*.5), (w/2, r - .012), (w/2*.8, r - .002), (-w/2*.8, r - .002))])
    loft(m, mat, S, 40)

def build():
    b = Mesh()
    # deck: battery box, rubber mat, side rails
    loft(b, 'paint', [ring(.11, .050, .018, .150, .275), ring(.150, .072, .024, .146, .235), ring(.172, .086, .026, .142, .16), ring(.176, .088, .026, .140, -.10), ring(.170, .084, .026, .141, -.235), ring(.120, .060, .020, .146, -.285)], 48)
    loft(b, 'trim', [[(x * k, .1845 + y, z) for x, y in ((.071, 0), (.067, .0055), (-.067, .0055), (-.071, 0))] for z, k in ((.205, .72), (.165, 1), (-.225, 1), (-.262, .72))], 30, closed=False)
    for i in range(9): box(b, 'trim', (0, .1905, .140 - i * .042), (.118, .003, .013), faces=('+y', '-z', '+z'))
    for sg in (1, -1):
        box(b, 'chrome', (sg * .0885, .150, -.035), (.004, .016, .34), faces=('+x', '-x', '+y', '-y')); box(b, 'light_ind', (sg * .089, .128, .13), (.004, .016, .055), faces=('+x', '-x', '+y', '-y'))
    # neck: swept beam from the deck up to the head tube
    H = O + rot('x', TILT) @ V(0, .245, 0); P = [V(0, .148, .225), V(0, .170, .290), V(0, .235, .342), V(0, .325, .368), H + V(0, -.012, -.012)]
    S = []
    for i, (p, w, h) in enumerate(zip(P, (.120, .096, .078, .068, .060), (.058, .070, .070, .066, .070))):
        t = nrm(P[min(i+1, 4)] - P[max(i-1, 0)]); up = nrm(np.cross(t, (1, 0, 0))); S.append([p + V(a, 0, 0) + up * q for a, q in rrect(w, h, .022, 2)])
    loft(b, 'paint', S, 50)
    R = rot('x', TILT); lathe(b, 'trim', [(.292, .030), (.292, .037), (.284, .040), (.206, .040), (.198, .037), (.198, .030)], 14, 40, axis='y', R=R, at=O)
    # rear arms, mudguard, tail lamp, kick stand
    for sg in (1, -1):
        S = [[V(sg * x, y, z) + V(a, q, 0) for a, q in rrect(.014, h, .005, 1)] for x, y, z, h in ((.052, .148, -.262, .056), (.052, .140, -.33, .046), (.050, .128, -.40, .040), (.050, .125, -.462, .034))]; loft(b, 'trim', S, 40)
        lathe(b, 'chrome', [(.062, 0), (.062, .012), (.050, .013)], 8, 30, at=(0, .125, HZ)) if sg > 0 else None
    arc(b, 'trim', (0, .125, HZ), WR + .012, 38, 172, .070, 9); box(b, 'trim', (0, .232, HZ - .098), (.052, .036, .030), .008, R=rot('x', 40)); box(b, 'light_tail', (0, .234, HZ - .1145), (.044, .026, .008), .003, R=rot('x', 28))
    box(b, 'plate', (0, .150, HZ - .149), (.001, .001, .001)) if False else None
    tube(b, 'trim', [(.080, .105, .02), (.115, .060, .045), (.150, .012, .075)], (.009, .008, .008), 6); box(b, 'trim', (.153, .006, .077), (.030, .010, .022), .003)
    # ---- steering part in its own tilted frame (local Y = steering axis)
    s = Mesh(); hub = R.T @ V(0, 0, .012)
    for sg in (1, -1):                                                                                      # fork legs
        S = [[(sg * x + a, y, z + q) for a, q in rrect(.016, d, .006, 1)] for x, y, z, d in ((.046, hub[1] - .018, hub[2], .034), (.046, .06, hub[2] - .002, .036), (.044, .125, hub[2] - .006, .042), (.034, .172, -.002, .046))]; loft(s, 'trim', S, 45)
    lathe(s, 'chrome', [(.060, 0), (.060, .012), (-.060, .012), (-.060, 0)], 8, 30, at=hub)
    loft(s, 'trim', [ringy(.090, .052, .016, .160), ringy(.092, .056, .018, .178), ringy(.070, .064, .020, .196)], 45)
    arc(s, 'trim', hub, WR + .012, 20, 140, .066, 8)
    loft(s, 'paint', [ringy(.066, .070, .022, .294), ringy(.066, .072, .022, .33), ringy(.058, .062, .020, .60), ringy(.054, .056, .019, .90), ringy(.056, .062, .019, .985)], 50)      # stem
    box(s, 'trim', (0, .315, 0), (.072, .012, .078), .004); box(s, 'chrome', (.036, .335, -.004), (.012, .055, .022), .005)      # folding latch
    loft(s, 'trim', [ringy(.060, .068, .018, .978, 0), ringy(.074, .085, .022, 1.00, .004), ringy(.080, .100, .024, 1.045, .002), ringy(.074, .094, .022, 1.078, -.006), ringy(.050, .060, .016, 1.088, -.008)], 50)
    box(s, 'light_head', (0, 1.030, .0525), (.040, .030, .010), .006, n=2); box(s, 'chrome', (0, 1.030, .0505), (.050, .040, .006), .004)
    box(s, 'sign', (0, 1.0905, -.012), (.052, .003, .052), R=rot('x', -6), faces=('+y',))
    bar = [(-.285, 1.045, -.040), (-.16, 1.050, -.020), (-.06, 1.050, -.004), (.06, 1.050, -.004), (.16, 1.050, -.020), (.285, 1.045, -.040)]
    tube(s, 'chrome', bar, .0112, 8, crease=60)
    for sg in (1, -1):
        g0, g1 = V(sg * .168, 1.0498, -.0212), V(sg * .287, 1.045, -.0403); d = g1 - g0; tube(s, 'trim', [g0, g0 + d * .04, g0 + d * .10, g0 + d * .5, g0 + d * .94, g1], (.0185, .0195, .0165, .0172, .0170, .0190), 10, crease=50)
        lv = [V(sg * .135, 1.046, -.004), V(sg * .165, 1.036, .034), V(sg * .215, 1.030, .036), V(sg * .268, 1.026, .022)]; tube(s, 'trim', lv, (.009, .0075, .0065, .0060), 5); box(s, 'trim', (sg * .138, 1.049, -.014), (.030, .030, .036), .007, R=rot('y', sg * 8))
        tube(s, 'trim', [(sg * .128, 1.042, .004), (sg * .085, 1.005, .052), (sg * .030, .965, .046), (sg * .018, .92, .030)], .0032, 4, caps=False, crease=95)
    lathe(s, 'chrome', [(.012, 0), (.011, .009), (.004, .017), (-.004, .018)], 10, 60, axis='y', at=(.098, 1.078, -.012)); box(s, 'light_ind', (-.150, 1.072, -.014), (.022, .010, .020), .003)
    box(s, 'plate', (0, .72, -.0330), (.046, .080, .003), faces=('-z',)); w = Mesh(); tyre(w)
    # ---- lod
    l = Mesh(); L2 = Mesh(); lathe(l, 'tire', [(.026, .085), (.026, WR), (-.026, WR), (-.026, .085)], 12, 40); lathe(l, 'rim', [(.022, 0), (.022, .087)], 12, 40); lathe(l, 'rim', [(-.022, .087), (-.022, 0)], 12, 40)
    lod = Mesh(); lod.merge(l, at=(0, .125, HZ)); lod.merge(l, at=O + R @ hub); box(lod, 'paint', (0, .142, -.02), (.172, .086, .54)); box(lod, 'trim', (0, .188, -.02), (.140, .008, .46), faces=('+y',))
    tube(lod, 'paint', [P[0], P[2], P[4]], .036, 6); tube(lod, 'paint', [O + R @ V(0, .17, 0), O + R @ V(0, 1.03, 0)], .031, 6); box(lod, 'trim', O + R @ V(0, 1.04, 0), (.076, .09, .09), R=R)
    for sg in (1, -1): tube(lod, 'trim', [O + R @ V(0, 1.05, -.004), O + R @ V(sg * .285, 1.045, -.040)], .015, 4); tube(lod, 'trim', [O + R @ V(sg * .045, 0, .012), O + R @ V(sg * .035, .19, 0)], .015, 4); tube(lod, 'trim', [(sg * .05, .148, -.27), (sg * .05, .125, HZ)], .015, 4)
    arc(lod, 'trim', (0, .125, HZ), WR + .012, 45, 165, .066, 4)
    sc = Scene(); plate_tex(); sc.mesh('body', b); sc.mesh('lod1', lod); st = sc.mesh('steer', s, at=O, rotdeg=TILT)
    o = sc.mesh('wheel_F', w, at=hub, parent=st); sc.mesh('wheel_R', w, at=(0, .125, HZ), data=o.data)
    sc.empty('grip_L', (.230, 1.048, -.031), st); sc.empty('grip_R', (-.230, 1.048, -.031), st); sc.empty('deck', (0, .1935, -.03)); sc.empty('door_driver', (.45, 0, -.05))
    print('body', b.tris(), 'steer', s.tris(), 'wheel', w.tris(), 'lod', lod.tris(), 'steer mats', list(s.parts)); sc.export('scooter.glb')
if __name__ == '__main__': build()
