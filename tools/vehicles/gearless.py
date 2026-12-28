"""A gearless scooter for two (gearless.glb), the everyday two-wheeler of an Indian city: flat floor, leg shield, lamp in the cowl of the bar, long seat with a grab rail. An own shape, no maker's.
Nodes as in bike.py: body, fork (all that turns with the bar), wheel_F, wheel_R, stand_leg, lod1 and empties; the feet of the rider rest on the floor."""
import vlib
from vlib import *
from bike import net, both, pipe, rod, turned, lamp_pod, mirror, lever_side, fender, stand, bar, wheel_lod, disc
from auto import sheet, decal, white
from wheels import tyre_prof
hF, hR, O = V(0, .222, .655), V(0, .218, -.600), V(0, .820, .395); ax = nrm(V(0, .92, -.40)); at = lambda t, x=0, z=0: O + ax * t + V(x, 0, z)      # wheel centres, steering axis

def wheel(R, w, hub, n=30):
    m = Mesh(); h = Mesh(); lathe(m, 'tire', tyre_prof(R, w, .150), n, 48)
    for sg in (0, 1):
        q = Mesh(); lathe(q, 'rim', [(.020, .040), (.022, .060), (.010, .070), (.008, .118), (.016, .126), (w * .36, .134), (w * .42, .146), (w * .38, .152)], n, 30); lathe(q, 'trim', [(.034, 0), (.034, .026), (.026, .034), (.020, .044)], 14, 40)
        for k in range(5): a = 6.2832 * k / 5; box(q, 'rim', (.011, .094 * math.cos(a), .094 * math.sin(a)), (.012, .034, .066), .003, R=np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]))
        m.merge(q, flipx=bool(sg))
    lathe(m, 'trim', [(-.012, .074), (.012, .074), (.012, .068), (-.012, .068)], n, 30); return m
def shape():
    b, f = Mesh(), Mesh()
    # leg shield: a curved plate in front, its lining behind, floor
    G = [(.300, .150, .455, .395), (.40, .188, .478, .372), (.55, .214, .478, .350), (.68, .208, .455, .338), (.79, .170, .420, .335), (.860, .110, .392, .342)]
    sheet(b, 'paint', [[(hw * math.copysign(abs(math.sin(t)) ** .8, math.sin(t)), y, zb + (zf - zb) * math.cos(t) ** .7) for t in np.radians(np.linspace(-89, 89, 17))] for y, hw, zf, zb in G], .008, inner='interior', out=(0, .6, .2))
    net(b, 'interior', [[(0, .855, .345), (.070, .850, .335), (.098, .840, .345)], [(0, .70, .322), (.150, .70, .310), (.195, .69, .345)], [(0, .50, .322), (.160, .50, .312), (.205, .50, .355)], [(0, .335, .345), (.140, .335, .345), (.165, .335, .385)]], 10, 13, sym=True, thick=.006, out=(0, .6, .7))
    box(b, 'floor', (0, .318, .170), (.340, .022, .400), .008); box(b, 'paint', (0, .286, .170), (.365, .048, .420), .018, n=2); [box(b, 'trim', (x, .3305, .170), (.010, .004, .34)) for x in (-.12, -.06, 0, .06, .12)]
    box(b, 'trim', (0, .715, .305), (.050, .050, .030), .012); rod(b, 'chrome', V(0, .715, .300), V(0, .690, .268), .006, 8)                                              # the hook for a bag
    # body under the seat, seat, tail
    S = [(.010, .130, .300, .705), (-.10, .158, .285, .728), (-.28, .176, .300, .732), (-.48, .176, .360, .738), (-.66, .140, .470, .752), (-.80, .075, .585, .762), (-.845, .030, .640, .745)]
    net(b, 'paint', [[(0, y1, z), (w * .80, y1 - .004, z), (w, y1 - .10 * (y1 - y0) - .02, z), (w * 1.02, (y0 + y1) / 2 + .02, z), (w * .72, y0 + .02, z), (0, y0, z)] for z, w, y0, y1 in S], 24, 23, sym=True, caps='ab')
    T = [(.045, .060, .722, .744), (.0, .105, .722, .772), (-.12, .132, .724, .785), (-.27, .138, .726, .782), (-.40, .134, .732, .802), (-.54, .122, .742, .816), (-.65, .088, .752, .806), (-.69, .045, .760, .785)]
    net(b, 'interior', [[(0, y1, z), (w * .62, y1 - .003, z), (w * .97, y1 - .020, z), (w, y0 + .012, z), (0, y0, z)] for z, w, y0, y1 in T], 26, 19, sym=True, caps='ab')
    def side(q):
        pipe(q, 'trim', [(.112, .775, -.44), (.160, .800, -.52), (.150, .812, -.68), (.075, .815, -.785), (0, .816, -.800)], .0105, 8, 16, caps=False)                                                         # grab rail
        bar(q, 'trim', [((.172, .640, -.02), .004, .016, .002), ((.196, .625, -.30), .004, .020, .002), ((.176, .660, -.60), .004, .012, .002)]); lamp_pod(q, (.092, .662, -.815), -1, .050, .040, .034)
        box(q, 'trim', (.178, .300, -.245), (.060, .016, .072), .006); lamp_pod(q, (.120, .690, .452), 1, .058, .036, .030)
    both(b, side); turned(b, 'light_tail', V(0, .668, -.815), V(0, .650, -.870), [(0, .062), (.020, .058), (.034, .040), (.038, 0)], 22, 60)
    fender(b, 'trim', hR, .246, 40, 172, [(0, .010), (.050, .002), (.066, -.030)], 16, .004); box(b, 'trim', (0, .420, -.880), (.205, .112, .008), .002, R=rot('x', 14)); decal(b, (0, .420, -.8855), .190, .098, 0, 1, 14)
    # engine and gear case on the left, silencer on the right, damper
    K = Mesh(); loft(K, 'rim', [[(x, .222 + y * k, z) for y, z in [(math.sin(a) * (.074 + .020 * (math.cos(a) > 0)), -.40 + math.cos(a) * (.27 if math.cos(a) > 0 else .26)) for a in np.linspace(0, 6.2832, 25)[:-1]]] for x, k in ((.080, .92), (.088, 1), (.128, 1), (.138, .90))], 30); b.merge(K); [turned(b, 'trim', V(.137, .222, z), V(.146, .222, z), [(0, r), (.006, r * .96), (.007, 0)], 20, 40) for z, r in ((-.22, .058), (-.60, .050))]
    box(b, 'trim', (0, .245, -.23), (.17, .15, .22), .03); rod(b, 'chrome', V(.105, .250, -.640), V(.095, .560, -.560), .020, 12); rod(b, 'trim', V(.103, .30, -.627), V(.097, .50, -.575), .030, 10)
    tube(b, 'trim', [(-.05, .20, -.20), (-.13, .17, -.26), (-.150, .20, -.40)], .015, 8); loft(b, 'trim', [[V(-.158, .245 + (z + .40) * -.10, z) + V(math.cos(a) * .046 * k, math.sin(a) * .058 * k, 0) for a in np.linspace(0, 6.2832, 17)[:-1]] for z, k in ((-.36, .4), (-.40, .92), (-.45, 1), (-.72, 1), (-.79, .82), (-.80, .5))], 40); box(b, 'chrome', (-.206, .262, -.58), (.006, .060, .24), .003)
    # everything that turns: fork, mudguard, cowl with lamp and dials, bar
    rod(f, 'trim', at(-.38), at(.10), .026, 12); lo = hF + V(.075, 0, -.035)
    for sg in (1, -1): rod(f, 'trim', at(-.36, .055 * sg, .015), hF + V(.072 * sg, .10, -.040), .021, 10); rod(f, 'chrome', hF + V(.072 * sg, .12, -.048), hF + V(.066 * sg, .0, 0), .016, 10)
    fender(f, 'paint', hF, .252, -4, 150, lambda a: [(0, .016), (.046, .008), (.072, -.014), (.080, -.060 - .03 * math.sin(math.radians(max(0, a))))], 22, .004)
    C = [(.445, .055, .905, .985), (.425, .098, .872, 1.012), (.36, .128, .866, 1.040), (.28, .118, .878, 1.040), (.225, .080, .900, 1.018)]
    net(f, 'paint', [[(0, y1, z), (w * .70, y1 - .008, z), (w, (y0 + y1) / 2 + .015, z), (w * .74, y0 + .012, z), (0, y0, z)] for z, w, y0, y1 in C], 18, 19, sym=True, caps='ab')
    q = Mesh(); P = [[(x, .945 + y, .438 + d - abs(x) * .16) for x, y in rrect(.150 * k, .088 * k, .040 * k, 4)] for d, k in ((.0, 1.02), (.016, 1), (.024, .86), (.027, .5))]; loft(q, 'light_head', P, 60); f.merge(q); loft(f, 'chrome', [[(x, .945 + y, .432 + d - abs(x) * .16) for x, y in rrect(.166 * k, .104 * k, .046 * k, 4)] for d, k in ((-.01, .98), (.012, 1), (.014, .92))], 50)
    R = rot('x', -32); box(f, 'trim', V(0, 1.030, .265), (.150, .010, .080), .004, R=R); box(f, 'sign', V(0, 1.030, .265) + R @ V(0, .0058, 0), (.120, .002, .056), R=R)
    g0, g1 = V(.185, .985, .262), V(.325, .990, .215); tube(f, 'trim', [g0 * V(-1, 1, 1), V(-.10, .975, .285), V(.10, .975, .285), g0], .0115, 8)
    def hand(q): lever_side(q, g0, g1, 1, 'trim', 'chrome'); p = V(.150, 1.000, .285); pipe(q, 'chrome', [p, p + V(.020, .070, .004), p + V(.058, .135, -.004), p + V(.078, .165, -.010)], .0050, 6, 8); mirror(q, p + V(.104, .182, -.016), .116, .084, (-.14, .02, -1), 'trim', .42, 4)
    both(f, hand)
    # far model
    l = Mesh(); l.merge(wheel_lod(.222, .092, .150, 'rim', 12), at=hF); l.merge(wheel_lod(.218, .096, .150, 'rim', 12), at=hR); sheet(l, 'paint', [[(hw * math.sin(t), y, zb + (zf - zb) * math.cos(t)) for t in np.radians(np.linspace(-89, 89, 6))] for y, hw, zf, zb in (G[0], G[2], G[4], G[5])], .008, inner='interior', out=(0, .6, .2)); box(l, 'paint', (0, .30, .17), (.365, .06, .42))
    net(l, 'paint', [[(0, y1, z), (w, y1 - .03, z), (w, (y0 + y1) / 2, z), (0, y0, z)] for z, w, y0, y1 in S], 6, 7, sym=True, caps='ab'); net(l, 'interior', [[(0, y1, z), (w, y1 - .015, z), (w, y0, z), (0, y0, z)] for z, w, y0, y1 in T], 6, 7, sym=True, caps='ab'); fender(l, 'paint', hF, .252, -4, 150, [(0, .016), (.072, -.014), (.080, -.08)], 6, .004); net(l, 'paint', [[(0, y1, z), (w, (y0 + y1) / 2, z), (0, y0, z)] for z, w, y0, y1 in C], 5, 7, sym=True, caps='ab')
    box(l, 'light_head', (0, .945, .452), (.13, .076, .02)); box(l, 'light_tail', (0, .66, -.85), (.11, .07, .03)); box(l, 'trim', (0, .24, -.30), (.24, .14, .5)); rod(l, 'trim', at(-.36), hF, .035, 6); tube(l, 'trim', [g1 * V(-1, 1, 1), V(0, .975, .285), g1], .016, 5); both(l, lambda q: box(q, 'trim', V(.254, 1.182, .269), (.11, .08, .02))); rod(l, 'trim', V(-.158, .245, -.40), V(-.158, .21, -.80), .050, 6)
    em = dict(seat_driver=(0, .762, -.130), seat_passenger=(0, .790, -.470), grip_L=g0 + (g1 - g0) * .5, peg_L=(.105, .300, .215), peg2_L=(.190, .300, -.245), lamp_F=(0, .945, .47), lamp_T=(0, .66, -.86), steer=O)
    return b, f, l, em
def build():
    b, f, l, em = shape(); white(); sc = Scene(); sc.mesh('body', b); sc.mesh('lod1', l); sc.mesh('fork', Mesh().merge(f, at=-O), at=O); w1, w2 = wheel(.222, .092, 0), wheel(.218, .096, 0); sc.mesh('wheel_F', w1, at=hF); sc.mesh('wheel_R', w2, at=hR); stand(sc, V(.100, .200, -.060), V(.250, .030, -.020), 'trim')
    for k, p in em.items():
        sc.empty(k, p)
        if k.endswith('_L'): sc.empty(k[:-1] + 'R', np.asarray(p, float) * V(-1, 1, 1))
    al = np.vstack([p[0] for q in (b, f) for L in q.parts.values() for p in L]); print('box', al.min(0).round(3), al.max(0).round(3), 'body', b.tris(), 'fork', f.tris(), 'lod', l.tris(), 'wheel', w1.tris()); sc.export('gearless.glb')
if __name__ == '__main__': build()
