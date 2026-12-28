# Palms for Bengaluru: palm_royal (tall and straight, along avenues and in front of offices), palm_coco (leaning, in gardens and by the lakes) and areca (a tub or garden palm in many stems).
#   python3 tools/props/palms.py
import math, random, os
from glb import *
OUT = os.path.join(os.environ.get('PROPS_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/props'), '')
R = random.Random(7)
# one frond: from p, first up and out, then hanging; leaflets left and right. n pairs of them, w their length in the middle
def frond(g, p, a, up, L, droop, n, w, mat='leaf', wide=.05, v=.5, stem='stem'):
    P = []; q = p; e = up; st = 9
    for i in range(st + 1):
        P.append(q); t = i / st; d = (math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)); q = add(q, mul(d, L / st)); e -= droop / st * (.5 + t)
    if stem: g.tube(stem, P[:-1] if n < 8 else P, [.045 * (1 - .8 * i / st) for i in range(len(P[:-1] if n < 8 else P))], 3, False)
    side = (math.cos(a), 0, -math.sin(a))
    for i in range(n):
        t = (i + .8) / n; k = t * st; j = min(st - 1, int(k)); c = add(P[j], mul(sub(P[j + 1], P[j]), k - j)); d = norm(sub(P[j + 1], P[j])); l = w * math.sin(math.pi * min(1, .12 + t * .86)) ** .55 * (1 - .25 * t); up2 = norm(cross(side, d)); up2 = up2 if up2[1] > 0 else mul(up2, -1)
        for s in (1, -1):
            o = norm(add(add(mul(side, s), mul(d, .55 + .5 * t)), mul(up2, v * (.8 - t)))); tip = add(add(c, mul(o, l)), (0, -l * (.22 + .25 * R.random()), 0)); mid = add(add(c, mul(o, l * .5)), (0, l * .03, 0)); h = mul(d, wide); nn = norm(add(up2, mul(side, s * .35)))
            a0, a1 = sub(c, mul(h, .35)), add(c, mul(h, .35)); m0, m1 = sub(mid, h), add(mid, h); k0 = [g.vert(mat, x, nn) for x in (a0, m0, tip, m1, a1)]; g.ix(mat, k0[0], k0[1], k0[4], k0[1], k0[3], k0[4], k0[1], k0[2], k0[3])
LEAF = (.066, .128, .026, .8, 1); DRY = (.30, .20, .09, .9, 1)
def royal():
    m = Model(); H = 8.2
    prof = [(.30, 0), (.27, .3), (.22, 1.2), (.21, 3), (.235, 4.6), (.20, 6.4), (.15, H - .9)]; shaft = [(.15, H - .9), (.17, H - .7), (.165, H - .1), (.10, H + .55), (.05, H + .9)]
    for l, (n, fr, lf, wd, nl) in enumerate([(16, 17, 54, .034, 1), (8, 15, 26, .078, 1), (4, 11, 8, .27, 1)]):
        g = m.part(f'lod{l}'); g.lathe('bark', prof, n); g.lathe('shaft', shaft, n)
        for i in range(fr): R.seed(i * 7 + 3); ring = i % 3; frond(g, (0, H + .45, 0), i * 2.39996, [1.15, .62, .12][ring] + R.uniform(-.1, .1), R.uniform(2.9, 3.4), [2.0, 1.9, 1.5][ring], lf, .82, wide=wd, v=.7, stem='stem' if l < 2 else None)
    m.save(OUT + 'palm_royal.glb', { 'bark': (.40, .37, .33, .92), 'shaft': (.095, .17, .050, .5), 'leaf': LEAF, 'stem': (.16, .25, .07, .7) })
def coco():
    m = Model(); pts = [(1.5 * (i / 10) ** 1.8, 9.2 * i / 10 - .1, .25 * math.sin(i / 10 * 3)) for i in range(11)]; top = pts[-1]
    for l, (n, st, fr, lf, wd) in enumerate([(12, 1, 22, 56, .032), (7, 2, 18, 26, .075), (4, 5, 12, 8, .27)]):
        g = m.part(f'lod{l}'); q = pts[::st]; g.tube('bark', q, [.21 - .09 * min(1, i / (len(q) - 1) * 1.6) for i in range(len(q))], n, False)
        for i in range(fr): R.seed(i * 5 + 1); ring = i % 4; frond(g, add(top, (0, .05, 0)), i * 2.39996 + .4, [1.2, .7, .25, -.25][ring] + R.uniform(-.1, .1), R.uniform(3.3, 4.0), [1.8, 1.8, 1.6, 1.0][ring], lf, .9, wide=wd, v=.35, stem='stem' if l < 2 else None)
        if l < 2:
            for i in range(9): a = i * 2.4; g.lathe('nut', [(0, -.16), (.10, -.12), (.14, 0), (.10, .12), (0, .16)], 8 if l == 0 else 5, add(top, (math.cos(a) * .24, -.28 - .09 * (i % 3), math.sin(a) * .24)))
    m.save(OUT + 'palm_coco.glb', { 'bark': (.33, .28, .23, .95), 'leaf': LEAF, 'stem': (.24, .27, .08, .7), 'nut': (.26, .33, .08, .5) })
def areca():
    m = Model()
    for l, (n, fr, lf, wd) in enumerate([(7, 26, 22, .035), (4, 18, 8, .1), (3, 10, 4, .22)]):
        g = m.part(f'lod{l}')
        for i in range(fr):
            R.seed(i * 11 + 5); a = i * 2.39996; r = .06 + .16 * R.random(); b = (math.cos(a) * r, 0, math.sin(a) * r); h = R.uniform(.5, 1.5); p = (b[0] * 1.6, h, b[2] * 1.6)
            if l < 2: g.tube('stem', [b, p], [.022, .016], n if l == 0 else 3, False)
            frond(g, p, math.pi / 2 - a + R.uniform(-.5, .5), R.uniform(.75, 1.35), R.uniform(1.0, 1.5), 1.5, lf, .34, wide=wd, v=.5, stem='stem' if l < 2 else None)
    m.save(OUT + 'areca.glb', { 'leaf': (.085, .165, .032, .75, 1), 'stem': (.30, .33, .08, .6) })
royal(); coco(); areca()
