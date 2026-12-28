"""Auto-rickshaw of Bengaluru: green body, yellow hood, three wheels, open sides. The driver sits in front, up to three people behind.
`fork` is only the handlebar; it turns about its column. Nothing here is copied from a maker: proportions and parts are those all of them share."""
import vlib
from vlib import *
from bike import turned
vlib.PREVIEW['canvas'] = ((.83, .47, .012), 0, .62, 1); vlib.PREVIEW['seat'] = ((.085, .012, .014), 0, .6, 1)
if 'canvas' not in vlib.ORDER: vlib.ORDER.append('canvas')
FW, RW, WR = V(0, .205, 1.02), V(.545, .205, -.86), .205                              # wheels: front, rear left; radius

def sheet(m, mat, G, th=.010, inner='trim', crease=42, out=(0, 0, 0)):
    """a thin curved plate: G (rows, columns, 3) is its outer face, `out` a point inside: the outer face looks away from it"""
    G = np.array(G, float); nu, nv = G.shape[:2]; du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = nrm(np.cross(du, dv)); mid = G[nu // 2, nv // 2] - np.asarray(out, float); fl = (N[nu // 2, nv // 2] @ mid) < 0
    if fl: N = -N
    P = G.reshape(-1, 3); Q = (G - N * th).reshape(-1, 3); F = grid_faces(nu, nv, flip=False); i, j = min(nu // 2, nu - 2), min(nv // 2, nv - 2); a, b, c = P[list(F[i * (nv - 1) + j][:3])]; bad = np.cross(b - a, c - a) @ N[nu // 2, nv // 2] < 0
    if bad: F = [f[::-1] for f in F]
    m.soup(mat, P, F, crease)
    if th <= 0: return
    if inner: m.soup(inner, Q, [f[::-1] for f in F], crease)
    ed = [(i * nv, (i + 1) * nv) for i in range(nu - 1)] + [((nu - 1) * nv + j, (nu - 1) * nv + j + 1) for j in range(nv - 1)] + [((i + 1) * nv + nv - 1, i * nv + nv - 1) for i in reversed(range(nu - 1))] + [(j + 1, j) for j in reversed(range(nv - 1))]; PQ = np.vstack([P, Q]); n = len(P); E = [(i, j, j + n, i + n) for i, j in ed]
    if not bad: E = [f[::-1] for f in E]
    m.soup(mat, PQ, E, 30)

def bow(hw, z0, z1, n, e=.62, t0=-90, t1=90):
    """plan curve from one side round the end to the other: half width, where the sides end, where the middle is"""
    o = []
    for t in np.radians(np.linspace(t0, t1, n)): s, c = math.sin(t), max(0, math.cos(t)); o.append((hw * math.copysign(abs(s) ** e, s), z0 + (z1 - z0) * c ** e))
    return o
def zat(x, hw, z0, z1, e=.62): s = (abs(x) / hw) ** (1 / e); return z0 + (z1 - z0) * max(0, 1 - s * s) ** (e / 2)
NOSE = [(.335, .33, .62, 1.150), (.42, .42, .62, 1.195), (.52, .485, .62, 1.215), (.64, .535, .62, 1.205), (.76, .565, .62, 1.170), (.88, .580, .63, 1.115), (.985, .588, .64, 1.055)]
def nose_at(y):
    q = np.array(NOSE); return [float(np.interp(y, q[:, 0], q[:, i])) for i in (1, 2, 3)]
BACK = [(.40, .640, -1.235), (.50, .648, -1.270), (.64, .650, -1.290), (.80, .648, -1.296), (.955, .640, -1.290)]
HOOD = [(.945, -.105), (.93, -.05), (.88, -.016), (.70, 0), (.30, .008), (-.20, .010), (-.70, .004), (-1.02, -.006), (-1.16, -.028), (-1.235, -.075), (-1.26, -.13)]
def arch(z, dy, n, hw=.632, ye=1.505, yt=1.705): return [(hw * math.copysign(abs(math.sin(t)) ** .55, math.sin(t)), ye + dy + (yt - ye) * max(0, math.cos(t)) ** .55, z) for t in np.radians(np.linspace(-90, 90, n))]
def fender(m, mat, c, r, a0, a1, w, n=9, th=.006):
    G = [[V(*c) + V(x, (r + d) * math.sin(a), (r + d) * math.cos(a)) for x, d in ((-w / 2, -.022), (-w / 2 * .9, -.004), (-w / 2 * .5, .004), (0, .006), (w / 2 * .5, .004), (w / 2 * .9, -.004), (w / 2, -.022))] for a in np.radians(np.linspace(a0, a1, n))]; sheet(m, mat, G, th, out=c)
def panel(m, mat, n=14):
    """side of the rear body with the arch over the wheel, left one"""
    arcp = Point(RW[2], RW[1]).buffer(.262, n); P = Polygon([(-.40, .335), (-.425, .955), (-1.145, .955), (-1.145, .40), (-1.09, .335)]).difference(arcp); x = lambda y: .648 - .10 * (y - .72) ** 2 * (1 if y > .72 else 1.4)
    def to(q): return np.stack([x3(q[:, 1]), q[:, 1], q[:, 0]], 1)
    x3 = np.vectorize(x); flat_poly(m, mat, P, to, (1, 0, 0)); flat_poly(m, 'trim', P, lambda q: to(q) - V(.010, 0, 0), (-1, 0, 0))
    if n > 8:
        a = np.radians(np.linspace(28, 152, 18)); tube(m, 'trim', [(x(RW[1] + .266 * math.sin(t)) + .004, RW[1] + .266 * math.sin(t), RW[2] + .266 * math.cos(t)) for t in a], .011, 6); tube(m, 'trim', [(x(.335), .335, -.398), (x(.6), .6, -.410), (x(.955), .955, -.424), (x(.955), .958, -.70)], .010, 6); tube(m, 'chrome', [(x(.62) + .004, .62, -.44), (x(.62) + .004, .62, -1.13)], .0055, 5)
def hood(m, n, back=True):
    sheet(m, 'canvas', [arch(z, dy, n) for z, dy in HOOD], .010, out=(0, 1.3, -.2)); L = lambda y: float(np.interp(y, (.93, 1.62), (-1.300, -1.238))); hw = lambda y: float(np.interp(y, (.93, 1.62), (.652, .628)))
    def part(ys, t0, t1, k): sheet(m, 'canvas', [[(x, y, z) for x, z in bow(hw(y), -.72 + (.10 if y > 1.4 else 0) * (y - 1.4), L(y), k, .42, t0, t1)] for y in ys], .008, out=(0, 1.2, -.6))
    if n < 9: part((.93, 1.60), -90, 90, 7); return
    w = 14.6; part((.93, 1.02, 1.16), -90, 90, 2 * n + 1); part((1.43, 1.53, 1.61), -90, 90, 2 * n + 1); part((1.16, 1.30, 1.43), -90, -w, n); part((1.16, 1.30, 1.43), w, 90, n)
def wheel3(n=22):
    from wheels import tyre_prof
    m = Mesh(); a = .050; rr = .112; lathe(m, 'tire', tyre_prof(WR, .100, rr), n, 48); lathe(m, 'rim', [(.020, 0), (.024, .046), (.012, .058), (.004, .084), (.018, .098), (.036, .104), (.044, .114), (.040, .118)], n, 30); lathe(m, 'trim', [(.036, 0), (.034, .020), (.020, .024)], 10, 40)
    for k in range(4): c = math.pi * (k + .5) / 2; lathe(m, 'chrome', [(.029, 0), (.028, .007), (.018, .0075)], 6, 30, at=(0, .036 * math.cos(c), .036 * math.sin(c)))
    k = Mesh(); lathe(k, 'trim', [(.020, 0), (.020, .100), (.044, .112)], n, 30); m.merge(k, flipx=True); return m
def textures():
    """number plate as taxis and autos have it in Karnataka (black on yellow), and below it the line many drivers have painted on the back: 'the blessing of mother and father'"""
    from PIL import Image, ImageDraw, ImageFont
    p = os.path.expanduser('~/.cache/city-src/vehicles/plate_auto.png'); W, H = 1024, 512; im = Image.new('RGB', (W, H), (240, 180, 20)); d = ImageDraw.Draw(im); d.rounded_rectangle((10, 10, W - 11, 245), 26, outline=(20, 20, 22), width=8)
    d.text((W // 2, 132), 'KA 53 · 4172', font=ImageFont.truetype(FONT, 118), fill=(16, 16, 18), anchor='mm'); fk = os.path.expanduser(os.environ.get('KANNADA', '~/.cache/city-src/kannada.ttf')); d.rectangle((0, 256, W, H), fill=(236, 184, 24)); d.text((W // 2, 392), 'ಅಪ್ಪ ಅಮ್ಮನ ಆಶೀರ್ವಾದ', font=ImageFont.truetype(fk, 92, layout_engine=ImageFont.Layout.RAQM), fill=(30, 26, 90), anchor='mm'); im = im.resize((256, 128), Image.LANCZOS); im.save(p[:-3] + 'jpg', quality=90); vlib.TEX['plate'] = p[:-3] + 'jpg'
def white():
    """the plate of a vehicle that is not for hire: black on white"""
    from PIL import Image, ImageDraw, ImageFont
    p = os.path.expanduser('~/.cache/city-src/vehicles/plate_two.jpg'); im = Image.new('RGB', (1024, 512), (238, 238, 234)); d = ImageDraw.Draw(im); d.rounded_rectangle((14, 14, 1009, 497), 30, outline=(20, 20, 22), width=10); f = ImageFont.truetype(FONT, 190)
    for t, y in (('KA 05', 150), ('JN 2618', 362)): d.text((512, y), t, font=f, fill=(16, 16, 18), anchor='mm')
    im.resize((256, 128), Image.LANCZOS).save(p, quality=90); vlib.TEX['plate'] = p
def decal(m, c, w, h, v0, v1, tilt=0):
    R = rot('x', tilt); P = [V(*c) + R @ V(x * w / 2, y * h / 2, 0) for x, y in ((1, -1), (-1, -1), (-1, 1), (1, 1))]; m.add('plate', P, [R @ V(0, 0, -1)] * 4, [(0, 1, 2), (0, 2, 3)], [(0, v0), (1, v0), (1, v1), (0, v1)])

def build():
    b = Mesh(); mir = lambda f: (lambda q: (f(q), b.merge(q), b.merge(q, flipx=True)))(Mesh())
    # front: shield, mudguard, lamps, screen
    sheet(b, 'paint', [[(x, y, z) for x, z in bow(hw, z0, z1, 25)] for y, hw, z0, z1 in NOSE], .012, out=(0, .7, .3)); fender(b, 'paint', FW, .250, 12, 128, .170, 11); fender(b, 'trim', FW, .232, 128, 168, .150, 5)
    hw, z0, z1 = nose_at(.985); tube(b, 'trim', [(x, .990, z - .004) for x, z in bow(hw, z0, z1, 21)], .013, 6)
    for a, r in ((.40, .010), (.985, .0)): pass
    y = .790; hw, z0, z1 = nose_at(y); zf = z1; h0, h1 = V(0, y, zf - .06), V(0, y, zf + 1); turned(b, 'trim', h0, h1, [(0, .094), (.078, .104), (.088, .100), (.088, .086)], 28, 40); turned(b, 'chrome', h0, h1, [(.080, .090), (.096, .087), (.096, .078), (.080, .074)], 28, 40); turned(b, 'light_head', h0, h1, [(.082, .079), (.096, .062), (.104, .032), (.106, 0)], 28, 60)
    def side(q):
        z = zat(.375, hw, z0, z1); R = rot('y', 26); box(q, 'trim', (.375, y, z + .006), (.105, .062, .030), .010, R=R); box(q, 'light_ind', V(.375, y, z + .006) + R @ V(0, 0, .015), (.088, .046, .012), .008, R=R)
        z = zat(.30, *nose_at(.50)); 
        tube(q, 'trim', [(.565, .985, .775), (.560, 1.20, .775), (.552, 1.40, .800), (.545, 1.56, .835)], .0145, 7); tube(q, 'trim', [(.565, .985, .775), (.60, .75, .64), (.612, .50, .60), (.612, .33, .585)], .012, 6)   # front post and the edge of the shield
        tube(q, 'trim', [(.605, 1.53, .82), (.612, 1.535, .2), (.612, 1.535, -.72)], .0125, 6); tube(q, 'trim', [(.612, .335, -.402), (.622, .955, -.424), (.614, 1.53, -.60)], .0125, 6)   # rail of the hood, post behind the way in
        box(q, 'paint', (.600, .312, .095), (.052, .060, 1.00), .010); box(q, 'trim', (.600, .345, .095), (.056, .008, .98))   # sill
        tube(q, 'trim', [(.560, 1.17, .775), (.620, 1.20, .790), (.665, 1.215, .800)], .0055, 5); box(q, 'trim', (.700, 1.215, .800), (.105, .130, .022), .016, R=rot('y', -12)); box(q, 'chrome', V(.700, 1.215, .800) + rot('y', -12) @ V(0, 0, -.0125), (.088, .112, .003), R=rot('y', -12))   # mirror
        box(q, 'trim', (.44, .47, -.86), (.012, .28, .56)); box(q, 'light_tail', (.475, .815, zat(.475, .648, -1.14, -1.296, .5) - .006), (.092, .120, .028), .010, R=rot('y', 22)); box(q, 'light_ind', (.475, .725, zat(.475, .650, -1.14, -1.293, .5) - .004), (.092, .048, .026), .008, R=rot('y', 22))
        box(q, 'trim', (.33, .37, -1.33), (.030, .030, .10)); panel(q, 'paint')
        box(q, 'trim', RW * V(.72, 1, 1) + V(0, .02, .16), (.05, .05, .36), .012); tube(q, 'chrome', [(.36, .23, -.92), (.40, .48, -.98)], .020, 8)   # arm and damper of the rear wheel
    mir(side)
    P = []
    for v in np.linspace(0, 1, 5): yb = .995 + .575 * v; P.append([(x, yb, float(np.interp(v, (0, 1), (1.045, .865))) - (abs(x) / .54) ** 3.2 * float(np.interp(v, (0, 1), (.245, .040)))) for x in np.linspace(-.538, .538, 13)])
    sheet(b, 'glass', P, 0, out=(0, 1.2, 0)); G = np.array(P); tube(b, 'trim', G[-1], .012, 6); tube(b, 'trim', [(.16, 1.0, 1.052), (.05, 1.13, 1.018), (-.14, 1.33, .955)], .006, 5); box(b, 'trim', (.02, 1.17, 1.004), (.36, .012, .014), R=rot('z', 0))
    box(b, 'trim', (0, .945, .905), (.94, .060, .22), .020); box(b, 'interior', (0, .905, .80), (.86, .070, .06), .015)   # shelf behind the shield
    box(b, 'trim', (.285, 1.030, .845), (.130, .105, .090), .010); box(b, 'sign', (.285, 1.040, .7985), (.100, .042, .004)); turned(b, 'chrome', V(-.02, .995, .812), V(-.02, .995, -1), [(0, .046), (.012, .044), (.012, .038)], 18, 40); turned(b, 'sign', V(-.02, .995, .812), V(-.02, .995, -1), [(.010, .040), (.0105, 0)], 18, 40)
    # floor, driver's seat, partition
    box(b, 'floor', (0, .325, .33), (1.15, .026, .62)); box(b, 'floor', (0, .325, -.20), (1.17, .026, .50)); box(b, 'trim', (0, .285, .10), (.90, .060, 1.30)); box(b, 'floor', (0, .43, .86), (.62, .018, .26), R=rot('x', -38)); fender(b, 'trim', FW, .226, 60, 170, .17, 7)
    box(b, 'paint', (0, .455, .155), (.54, .235, .285), .012); box(b, 'interior', (0, .592, .160), (.640, .078, .370), .030, n=2); tube(b, 'trim', [(-.44, .34, -.045), (-.44, .98, -.055), (-.40, 1.10, -.060), (.40, 1.10, -.060), (.44, .98, -.055), (.44, .34, -.045)], .0135, 7, crease=60); box(b, 'interior', (0, .905, -.045), (.60, .25, .050), .022, n=2); box(b, 'trim', (0, .50, -.035), (.86, .32, .010))
    # bench, engine behind it, back
    box(b, 'paint', (0, .440, -.545), (1.20, .215, .020)); box(b, 'seat', (0, .562, -.775), (1.215, .088, .500), .034, n=2); box(b, 'seat', (0, .860, -1.090), (1.20, .500, .095), .036, R=rot('x', -7), n=2)
    for x in (-.2, .2): box(b, 'trim', (x, .608, -.775), (.006, .004, .44)); box(b, 'trim', V(x, .86, -1.09) + rot('x', -7) @ V(0, 0, .048), (.006, .42, .004), R=rot('x', -7))
    box(b, 'floor', (0, .955, -1.17), (1.24, .014, .22))
    sheet(b, 'paint', [[(x, y, z) for x, z in bow(hw, -1.14, z1, 27, .5)] for y, hw, z1 in BACK], .012, out=(0, .7, -.8)); tube(b, 'trim', [(x, .958, z) for x, z in bow(.640, -1.14, -1.290, 21, .5)], .012, 6)
    for i in range(5): box(b, 'trim', (0, .435 + i * .030, -1.262 - i * .0045), (.60, .015, .030), R=rot('x', 14))
    box(b, 'trim', (0, .33, -1.05), (.66, .20, .34), .03); tube(b, 'trim', [(-.56, .40, -1.26), (-.50, .37, -1.375), (.50, .37, -1.375), (.56, .40, -1.26)], .017, 8, crease=70); turned(b, 'chrome', V(-.24, .265, -1.14), V(-.24, .265, -2), [(0, .024), (.22, .024), (.22, .018), (.17, .017)], 12, 40); lathe(b, 'trim', [(-.40, .022), (.40, .022)], 8, 50, at=(0, .215, -.86))
    box(b, 'trim', (0, .665, -1.300), (.360, .110, .012)); decal(b, (0, .665, -1.3075), .345, .100, .52, 1); decal(b, (0, 1.045, -1.302), .80, .110, .02, .46, -5)
    # hood with a clear window at the back; lamp and speaker under it
    hood(b, 13); box(b, 'glass', (0, 1.295, -1.268), (.33, .285, .003), R=rot('x', -5), faces=('-z',)); q = V(0, 1.295, -1.268)
    tube(b, 'trim', [q + rot('x', -5) @ V(x, yy, -.004) for x, yy in rrect(.345, .295, .04, 3)], .007, 5, closed=True); box(b, 'interior', (0, 1.655, -.55), (.20, .024, .08), .008)
    for z in (.55, -.10, -.62, -1.02): tube(b, 'trim', [(x * .985, yy - .022, z) for x, yy, _ in arch(z, .005, 13)], .0085, 5, caps=False)
    # handlebar, turning about its column
    f = Mesh(); O = V(0, .930, .700); tube(b, 'trim', [(0, .36, .90), (0, .915, .705)], .030, 9); bar = [(-.335, 1.000, .590), (-.22, .992, .640), (-.08, .965, .690), (.08, .965, .690), (.22, .992, .640), (.335, 1.000, .590)]; tube(f, 'chrome', bar, .0125, 8, crease=60); box(f, 'trim', (0, .965, .700), (.15, .070, .075), .020)
    for s in (1, -1): tube(f, 'trim', [(s * .215, .991, .642), (s * .228, .992, .636), (s * .345, 1.001, .586)], (.018, .0175, .0185), 9); tube(f, 'trim', [(s * .19, .985, .672), (s * .25, .982, .672), (s * .33, .985, .636)], .0065, 5)
    # far model
    l = Mesh(); sheet(l, 'paint', [[(x, y, z) for x, z in bow(hw, z0, z1, 9)] for y, hw, z0, z1 in (NOSE[0], NOSE[2], NOSE[4], NOSE[6])], .012, out=(0, .7, .3)); fender(l, 'paint', FW, .250, 12, 128, .17, 4); hood(l, 7); sheet(l, 'paint', [[(x, y, z) for x, z in bow(hw, -1.14, z1, 9, .5)] for y, hw, z1 in (BACK[0], BACK[2], BACK[4])], .012, out=(0, .7, -.8))
    def far(q): panel(q, 'paint', 4); box(q, 'trim', (.60, .315, .095), (.05, .06, 1.0)); box(q, 'trim', (.556, 1.27, .795), (.026, .56, .03), R=rot('x', 5)); box(q, 'trim', (.617, 1.24, -.51), (.026, .58, .03), R=rot('x', -16)); box(q, 'trim', (.605, 1.53, .1), (.025, .025, 1.45)); lathe(q, 'tire', [(.05, .10), (.05, WR), (-.05, WR), (-.05, .10)], 12, 40, at=RW); lathe(q, 'rim', [(.04, 0), (.045, .105)], 12, 40, at=RW); box(q, 'trim', (.70, 1.215, .80), (.105, .13, .022)); box(q, 'light_tail', (.475, .80, -1.262), (.09, .13, .03), R=rot('y', 22))
    q = Mesh(); far(q); l.merge(q); l.merge(q, flipx=True); lathe(l, 'tire', [(.05, .0), (.05, WR), (-.05, WR), (-.05, 0)], 12, 40, at=FW); box(l, 'interior', (0, .47, .155), (.60, .30, .34)); box(l, 'interior', (0, .905, -.045), (.60, .25, .05)); box(l, 'seat', (0, .47, -.80), (1.2, .28, .52)); box(l, 'seat', (0, .86, -1.09), (1.2, .5, .09)); box(l, 'floor', (0, .325, .1), (1.16, .03, 1.1)); turned(l, 'light_head', V(0, y, zf), V(0, y, zf + 1), [(0, .095), (.036, 0)], 10, 60); sheet(l, 'glass', [P[0][::3], P[-1][::3]], 0, out=(0, 1.2, 0)); tube(l, 'trim', bar[::5], .016, 4)
    textures(); sc = Scene(); sc.mesh('body', b); sc.mesh('lod1', l); fk = Mesh().merge(f, at=-O); sc.mesh('fork', fk, at=O); w = wheel3(); o = sc.mesh('wheel_F', w, at=FW); sc.mesh('wheel_RL', w, at=RW, data=o.data); wr = Mesh().merge(w, flipx=True); sc.mesh('wheel_RR', wr, at=RW * V(-1, 1, 1))
    for n, p in dict(seat_driver=(0, .565, .165), seat_passenger=(0, .560, -.800), seat_RL=(.385, .560, -.800), seat_RR=(-.385, .560, -.800), lamp_F=(0, y, zf + .05), steer=O, grip_L=(.290, .998, .612), grip_R=(-.290, .998, .612)).items(): sc.empty(n, p)
    print('body', b.tris(), 'lod', l.tris(), 'wheel', w.tris(), 'bar', f.tris()); sc.export('auto.glb')
if __name__ == '__main__': build()
