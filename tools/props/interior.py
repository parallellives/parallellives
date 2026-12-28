from lib import *
import lib, gfx
from street import steel
prop = lib.prop
R = math.radians
def pic(sheet, uv, w, h): return quad(w, h, None, uv).set(ref=sheet)

def refbox(sheet, uv, w, d, h, side=None, top=None):
    """product box: front shows the picture region, other faces are filled from slivers of it"""
    a, b, c, e = uv; V = [(-w/2, -d/2, 0), (w/2, -d/2, 0), (w/2, -d/2, h), (-w/2, -d/2, h), (-w/2, d/2, 0), (w/2, d/2, 0), (w/2, d/2, h), (-w/2, d/2, h)]
    F = [(0, 1, 2, 3), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7)]; s = side or (a+(c-a)*.02, b+(e-b)*.02, a+(c-a)*.06, e-(e-b)*.02); t = top or (a+(c-a)*.05, e-(e-b)*.05, c-(c-a)*.05, e-(e-b)*.01); U = []
    for q in (uv, s, s, t): U += [(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])]
    return Part(V, F, None, U).set(ref=sheet)

def flat(p, sheet, uv, w, h, d=0, neck=None):
    """cheap stand-in for a product, used only in lod1; p = the detailed one it replaces"""
    a, b, c, e = uv; p.lod = 'drop'
    if neck: V = [(-w/2, 0, 0), (w/2, 0, 0), (w/2, 0, h*.64), (w*.19, 0, h*.82), (w*.19, 0, h), (-w*.19, 0, h), (-w*.19, 0, h*.82), (-w/2, 0, h*.64)]; q = Part(V, [tuple(range(8))], None, [(a+(c-a)*(.5+x/w*.7), b+(e-b)*z/h) for x, y, z in V])
    else:
        q = quad(w, h, None, uv if not d else uv)
        if not d: q.uv = np.array([(a+(c-a)*(.5+(u-a)/(c-a)*.9-.45), v) for u, v in q.uv])
        if d: t = (a+(c-a)*.05, e-(e-b)*.05, c-(c-a)*.05, e-(e-b)*.01); q = Part(np.concatenate([q.V, [(w/2, d, h), (-w/2, d, h)]]), [(0, 1, 2, 3), (3, 2, 4, 5)], None, np.concatenate([q.uv, [(t[0], t[1]), (t[2], t[1]), (t[2], t[3]), (t[0], t[3])]]))
    return q.set(ref=sheet, lod='one')

def reflathe(sheet, uv, prof, n, rows):
    """can or bottle: rows = v position (0..1 inside the region) per profile point"""
    p = lathe(prof, n, None, (False, False)); a, b, c, e = uv; U = []; 
    for f in p.F:
        an = [math.atan2(p.V[i][1], p.V[i][0]) for i in f]; an = [x+math.pi/2 for x in an]; an = [(x+2*math.pi) % (2*math.pi) for x in an]
        if max(an)-min(an) > math.pi: an = [x-2*math.pi if x > math.pi else x for x in an]
        for i, x in zip(f, an):
            k = min(range(len(prof)), key=lambda q: abs(prof[q][1]-p.V[i][2])+abs(prof[q][0]-math.hypot(p.V[i][0], p.V[i][1]))); t = x/math.pi; t = t if t <= 1 else 2-t; U.append((a+(c-a)*(.5+.5*min(max((x if x < math.pi else x-2*math.pi)/(math.pi*.6), -1), 1)), b+(e-b)*rows[k]))
    p.uv = np.array(U); return p.set(ref=sheet)

@prop
def espresso_machine():
    ss = steel('ss', '#c6c9ca', metal=1, rough=.22, bump=.05, wear=0); bk = mat('bk', '#1b1c1d', rough=.4, noise=.05); cr = mat('cr', '#a63a28', rough=.25, noise=.04, wear=.15, wcol='#e8c9b8'); wd = mat('wd', '#ffe9cc', tex='walnut_veneer', scale=4, rough=.4); wh = mat('wh', '#efece4', rough=.25, noise=.03); hole = mat('hole', '#0a0a0a', rough=.8, noise=0); g = mat('g', img=gfx.gauge(), rough=.2, noise=0); lab = mat('lab', img=gfx.machine(), rough=.3, noise=.02)
    lt = mat('lt', '#e7f3ff', noise=0, grime=0, emis='#cfe6ff')
    side = [(-.26, .05), (.22, .05), (.24, .12), (.24, .42), (.2, .5), (-.18, .5), (-.24, .44), (-.24, .36), (-.12, .33), (-.1, .13), (-.26, .1)]
    s = extrude([(x, z) for x, z in side], .03, cr, .006).rz(-90); P = [s.at(-.375)]; P.append(s.inst().at(.75))
    P += [box(.72, .34, .3, ss, .01).at(0, .06, .13), box(.72, .44, .075, ss, .012).at(0, .0, .36), box(.72, .42, .03, ss, .008).at(0, .01, .465), box(.72, .46, .06, bk, .008).at(0, -.02, .045)]
    P += [box(.72, .02, .085, bk, .006).at(0, -.225, .365), quad(.2, .05, lab).at(0, -.2355, .382).set(uvs=3), box(.6, .01, .012, lt).at(0, -.2, .354).set(uvs=2)]
    # drip tray: slats over a dark pan
    P.append(box(.68, .2, .004, hole).at(0, -.14, .106)); t = box(.68, .008, .008, ss).at(0, -.23, .11); P += [t]+[t.inst().at(0, .022*i) for i in range(1, 9)]
    for i, x in enumerate((-.17, .17)):
        gr = [lathe([(.036, .262), (.042, .28), (.042, .335), (.05, .345), (.05, .36)], 10, ss, (True, False)).at(x, -.155), lathe([(.032, .232), (.037, .24), (.037, .262)], 10, ss, (True, False)).at(x, -.155), tube([(x, -.19, .25), (x, -.24, .247)], .009, 6, ss), tube([(x, -.235, .247), (x, -.27, .245), (x, -.355, .238), (x, -.37, .238)], [.011, .015, .016, .011], 8, wd), tube([(x-.012, -.155, .235), (x-.018, -.155, .215)], .006, 5, ss), tube([(x+.012, -.155, .235), (x+.018, -.155, .215)], .006, 5, ss)]
        if i == 0: g0 = gr; P += gr
        else: P += [p.inst().at(.34) for p in g0]
        for k in range(4): P.append(cyl(.0105, .006, 8, wh).rx(90).at(x-.045+.03*k, -.234, .422).set(lod='drop'))
    c = lathe([(.02, 0), (.034, .03), (.037, .055), (.034, .055), (.02, .012), (0, .01)], 10, wh, (True, False)).at(-.17, -.155, .118); P += [c, c.inst().at(.34)]
    for x in (-.3, .3): P += [cyl(.017, .03, 8, bk).rx(90).at(x, -.23, .42), tube([(x, -.2, .36), (x, -.23, .33), (x*1.01, -.245, .2), (x*1.01, -.25, .15)], .006, 6, ss)]
    P += [quad(.05, .05, g).at(-.045, -.236, .325).set(uvs=2)] if False else [lathe([(.026, 0), (.026, .01), (.0, .011)], 12, bk, (False, False)).rx(90).at(0, -.231, .335), quad(.046, .046, g).at(0, -.2425, .312).set(uvs=3)]
    # cup rail and cups on top
    P.append(tube([(-.35, .2, .54), (-.35, -.17, .54), (.35, -.17, .54), (.35, .2, .54)], .006, 5, ss)); 
    for x, y in ((-.35, .2), (-.35, -.17), (.35, -.17), (.35, .2), (0, -.17)): P.append(tube([(x, y, .49), (x, y, .54)], .005, 4, ss, cap=False).set(lod='drop'))
    cu = lathe([(.041, 0), (.037, .028), (.025, .055), (.0, .056)], 8, wh, (False, False)).at(-.3, -.11, .496); P.append(cu)
    for i in range(16):
        a, b = i % 8, i//8
        if i and i not in (3, 13): P.append(cu.inst().at(.0855*a, .09*b, 0))
    for i in (1, 5, 9): P.append(cu.inst().at(.0855*(i % 8), .09*(i//8), .024))
    for x in (-.31, .31):
        for y in (-.18, .16): P.append(cyl(.02, .05, 8, bk).at(x, y))
    P.append(quad(.3, .12, lab).rz(180).at(0, .2305, .22).set(uvs=1.6))
    finish('espresso_machine', P, 512, 420, aod=.1, emis=True)

@prop
def pastry_case():
    w = mat('w', '#fff3e2', tex='oak_veneer_01', sat=.72, scale=1.0, rough=.5, noise=.1, grime=.4); dk = steel('dk', '#24282a', rough=.45); mb = mat('mb', '#e9e7e2', rough=.25, noise=.05, grime=.15); ss = steel('ss', '#c3c6c7', metal=1, rough=.3); lt = mat('lt', '#fff6e2', noise=0, grime=0, emis='#ffe6bd'); tag = mat('tag', img=gfx.tags(), rough=.7, noise=.02, grime=0)
    W, D = 1.3, .72; P = [box(W, D, .5, w, .006).at(z=.08), box(W-.08, D-.1, .08, dk), box(W+.02, D+.02, .035, mb, .006).at(z=.58)]
    fl = box(.034, .012, .46, w).at(-W/2+.05, -D/2-.006, .1); P += [fl]+[fl.inst().at(.0632*i) for i in range(1, 20)]; P.append(lib.standin(quad(1.26, .46, None).at(0, -D/2-.008, .1).set(uvs=.5), [P[0]]+P[3:23], .03)); [p.set(lod='drop') for p in P[3:23]]
    for z in (.86, 1.1): P += [box(W-.06, D-(.18 if z < 1 else .28), .012, mb).at(0, .06 if z < 1 else .1, z).set(uvs=.7), box(W-.06, .012, .02, ss).at(0, -D/2+(.147 if z < 1 else .236), z-.004)]
    P += [box(W, .3, .03, dk, .006).at(0, .2, 1.32), box(W-.1, .03, .012, lt).at(0, .07, 1.306).set(uvs=2)]
    for x in (-W/2+.012, W/2-.012): P += [box(.02, .02, .72, ss).at(x, D/2-.02, .61)]
    P += [box(W-.02, .02, .7, ss).at(0, D/2-.012, .615)]
    # glass: sloped front with a bend, ends
    pr = [(-D/2+.012, .615), (-D/2+.02, 1.12), (-D/2+.06, 1.24), (-D/2+.14, 1.32), (.06, 1.34)]; V = []; F = []
    for y, z in pr: V += [(-W/2, y, z), (W/2, y, z)]
    for i in range(4): F.append((2*i, 2*i+1, 2*i+3, 2*i+2))
    P.append(fin(Part(V, F, 'g')).set(out='pastry_case_glass'))
    for x, s in ((-W/2, 1), (W/2, -1)):
        V = [(x, y, z) for y, z in pr]+[(x, D/2-.02, 1.34), (x, D/2-.02, .615)]; f = tuple(range(7)); P.append(fin(Part(V, [f if s < 0 else f[::-1]], 'g')).set(out='pastry_case_glass'))
    def high(name, pick, tris, size, ext=.006, uvs=2.):
        os_ = ph(name); h = [o for o in os_ if pick in o.name][0]
        for o in os_:
            if o != h: o.hide_render = True
        ground([h]); a, b = bounds(h); s = size/max(b[0]-a[0], b[1]-a[1]); h.data.transform(Matrix.Scale(s, 4)); p = lowof(h, tris, ext).set(uvs=uvs); return p, h
    def base(p, h, x, y, z): h.data.transform(Matrix.Translation((x, y, z))); p.at(x, y, z); p.o = (x, y, z); return p
    def cp(p, x, y, z, a=0, s=1.): return p.inst().at(-p.o[0], -p.o[1], -p.o[2]).sc(s).rz(a).at(x, y, z)
    cr = base(*high('croissant', 'croissant', 60, .15), -.52, -.12, .872); bu = base(*high('hamburger_buns', '02', 48, .1), .52, -.1, .872); ck = base(*high('strawberry_chocolate_cake', 'straw', 260, .25, .008, 1.7), -.42, -.12, .622); cc = base(*high('carrot_cake', 'carrot', 180, .25, .008, 1.4), .42, -.12, .622)
    P += [cr, bu, ck, cc]; rr = random.Random(3)
    plate = lathe([(.08, 0), (.15, .012), (.0, .013)], 14, mb, (False, False)).at(-.42, -.12, .614); P += [plate, plate.inst().at(.84)]
    for i in range(1, 12): P.append(cp(cr, -.52+.135*(i % 4)+rr.uniform(-.01, .01), -.12+.13*(i//4), .872+(.0 if i < 12 else .04), rr.uniform(-15, 15)))
    for i in range(1, 12): P.append(cp(bu, .52-.115*(i % 4), -.1+.125*(i//4), .872, rr.randint(0, 360)))
    # jam tarts, muffins, baguettes, cookies
    jam = mat('jam', '#a11d2b', rough=.12, noise=.2, nscale=60, grime=0, bump=.5); cru = mat('cru', '#c98d4b', rough=.65, noise=.25, nscale=30, grime=.3, bump=.6); cho = mat('cho', '#4a2b1b', rough=.6, noise=.25, nscale=40, bump=.8, grime=.3); pap = mat('pap', '#e6ddca', rough=.8, noise=.05); bread = mat('bread', '#c08a4c', rough=.6, noise=.3, nscale=18, grime=.2, bump=.5, spots=.5, scol='#e5cfa6'); lem = mat('lem', '#f2cf4a', rough=.15, noise=.08, grime=0)
    t1 = [lathe([(.035, 0), (.046, .02), (.038, .016)], 9, cru, (False, False)), lathe([(.041, .016), (0, .018)], 9, jam, (False, False))]; t2 = [t1[0], lathe([(.041, .016), (0, .019)], 9, lem, (False, False))]
    mf = [lathe([(.026, 0), (.036, .04)], 8, pap, (False, False)), lathe([(.036, .038), (.044, .05), (.034, .072), (0, .082)], 8, cho, (False, False))]
    def lay(S, xs, ys, z):
        first = True
        for y in ys:
            for x in xs:
                for p in S:
                    if first and p.dup is None and not getattr(p, 'used', 0): q = p; p.used = 1; p.o = (x, y, z); P.append(p.at(x, y, z))
                    else: P.append(p.inst().at(-p.o[0], -p.o[1], -p.o[2]).at(x, y, z))
                first = False
    lay(t1, [-.55, -.44, -.33], [0, .12, .24], 1.112); lay(t2, [-.2, -.09], [0, .12, .24], 1.112); lay(mf, [.08, .19], [0, .12, .24], 1.112)
    bg = sphere(1, 7, 5, bread).warp(lambda x, y, z: (x*.17, y*.038, z*.034)).at(.44, .0, 1.143); P += [bg]+[bg.inst().at(0, .085*i) for i in (1, 2, 3)]
    pl = box(.24, .3, .008, dk).at(-.08, .1, .615); P.append(pl); 
    for i in range(6): P.append(cp(cr, -.13+.12*(i % 2), .0+.105*(i//2), .624, 90, .85))
    for i, (x, y, z) in enumerate(((-.42, -.3, .616), (-.08, -.3, .616), (.42, -.3, .616), (-.32, -.205, .873), (.33, -.205, .873), (-.44, -.115, 1.113), (-.14, -.115, 1.113), (.14, -.115, 1.113), (.44, -.115, 1.113))):
        P.append(quad(.075, .045, tag, ((i % 3)/3, 1-(i//3+1)/3, (i % 3+1)/3, 1-(i//3)/3)).rx(-18).at(x, y, z).set(uvs=2.2, lod='drop'))
    finish('pastry_case', P, 1024, 640, special=dict(pastry_case_glass=lib.GLASS), aod=.15, emis=True, q=(78, 74, 66))

@prop
def bar_stool():
    w = mat('w', '#fff0dc', tex='walnut_veneer', scale=1.6, rough=.4, noise=.12, grime=.35, sat=.85); st = steel('st', '#1f2223', rough=.45, ground=.0); br = steel('br', '#b08a4e', metal=1, rough=.35)
    P = [lathe([(.15, .72), (.172, .73), (.178, .745), (.172, .758), (.14, .762), (0, .752)], 20, w, (True, False)).set(uvs=1.4), cyl(.1, .015, 12, st).at(z=.706)]
    L = tube([(.075, 0, .71), (.13, 0, .45), (.2, 0, .0)], .0125, 6, st).rz(45); P += [L]+[L.inst().rz(90*i) for i in (1, 2, 3)]
    P.append(tube([(.155*math.cos(2*math.pi*i/20), .155*math.sin(2*math.pi*i/20), .27) for i in range(20)], .008, 5, br, closed=True))
    finish('bar_stool', P, 256, None, aod=.12)

FAB = dict(rough=.9, noise=.06, grime=.55, gcol='#2a2622', gdist=.06, bev=.006)
@prop
def sofa():
    f = mat('f', '#8d968f', tex='poly_wool_herringbone', gray=True, scale=2.2, **FAB); f2 = mat('f2', '#c27a45', tex='jogging_melange', gray=True, scale=3, **FAB); f3 = mat('f3', '#e3dccb', tex='jogging_melange', gray=True, scale=3, **FAB); w = mat('w', '#f0dcc4', tex='walnut_veneer', scale=2, rough=.45)
    P = [box(2.04, .84, .17, f, .03, 2).at(0, .01, .14), box(1.72, .2, .42, f, .05, 2).at(0, .34, .3)]
    a = cushion(.17, .86, .44, f, .06, .015, 2).at(-.955, .0, .37); P += [a, a.inst().sc(-1, 1, 1)]
    s = cushion(.86, .68, .17, f, .055, .035, 2, 2, .004).at(-.432, -.08, .395).set(uvs=1.2); P += [s, s.inst().sc(-1, 1, 1)]
    b = cushion(.84, .43, .17, f, .06, .05, 3, 3, .006).rx(75).at(-.43, .2, .665).set(uvs=1.2); P += [b, b.inst().sc(-1, 1, 1)]
    p = cushion(.44, .44, .17, f2, .03, 0, 3, 4, .004, .12).rx(66).rz(14).at(-.66, .03, .67); P.append(p); P.append(cushion(.42, .42, .16, f3, .03, 0, 3, 5, .004, .12).rx(64).rz(-20).at(.67, .04, .66))
    l = lathe([(.014, 0), (.022, .15)], 6, w).at(-.93, -.34); P += [l]+[l.inst().at(x, y) for x, y in ((1.86, 0), (0, .68), (1.86, .68))]
    finish('sofa', P, 512, 280, aod=.2, ang=50)

@prop
def armchair():
    o = ph('mid_century_lounge_chair'); h = join(o); ground([h]); s = .98/1.169; h.data.transform(Matrix.Scale(s, 4)); recolor('mid_century_lounge_chair', val=1.15)
    finish('armchair', [lowof(h, 1190, .015).set(lod='drop'), lowof(h, 260, .03, voxel=.012).set(lod='one', uvs=.55)], 512, 260, ang=45)

@prop
def bed():
    f = mat('f', '#6f7c84', tex='poly_wool_herringbone', gray=True, scale=2.2, **FAB); wh = mat('wh', '#eceae4', tex='jogging_melange', gray=True, scale=2.4, rough=.92, noise=.03, grime=.45, gcol='#6d6a66', gdist=.05, nrm=.4); du = mat('du', '#d9dcd6', tex='jogging_melange', gray=True, scale=2.2, rough=.92, noise=.04, grime=.6, gcol='#77766f', gdist=.05, nrm=.4); th = mat('th', '#b5693f', tex='knitted_fleece', gray=True, scale=2., rough=.95, noise=.08, grime=.5, nrm=1.5); w = mat('w', '#fff3e2', tex='oak_veneer_01', sat=.75, scale=1.2, rough=.5)
    P = [box(1.68, 2.08, .16, f, .025, 2).at(0, 0, .13), box(1.62, 2.02, .22, wh, .05, 2).at(0, 0, .28)]
    P.append(box(1.76, .09, 1.08, f, .03, 2).at(0, 1.075, .1).set(lod='keep')); 
    for x in (-.44, .44): P.append(cushion(.85, .74, .075, f, .035, .018, 2).rx(90).at(x, 1.02, .77))
    l = box(.06, .06, .14, w).at(-.76, -.96); P += [l]+[l.inst().at(x, y) for x, y in ((1.52, 0), (0, 1.9), (1.52, 1.9))]
    # duvet: drape a real cloth over the mattress, use it as the high version
    bpy.ops.mesh.primitive_cube_add(size=1); c = bpy.context.object; c.scale = (1.66, 2.06, .5); c.location = (0, 0, .25); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bv = c.modifiers.new('b', 'BEVEL'); bv.width = .06; bv.segments = 3; co = c.modifiers.new('c', 'COLLISION'); c.collision.thickness_outer = .012; c.collision.cloth_friction = 12
    nx, ny = 84, 74; Vv = []; rr = np.random.RandomState(4)
    for j in range(ny+1):
        for i in range(nx+1): x = -1.12+2.24*i/nx; y = -1.22+1.85*j/ny; Vv.append((x, y, .56+.03*math.sin(x*5+1)*math.sin(y*4)+.015*math.sin(x*13+y*9)+.004*rr.normal()))
    me = bpy.data.meshes.new('cl'); me.from_pydata(Vv, [], [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]); q = bpy.data.objects.new('cl', me); bpy.context.collection.objects.link(q)
    m = q.modifiers.new('cloth', 'CLOTH'); m.settings.quality = 5; m.settings.mass = .4; m.settings.tension_stiffness = 60; m.settings.compression_stiffness = 40; m.settings.bending_stiffness = 1.5; m.settings.tension_damping = 25; m.settings.shrink_min = -.03; m.settings.time_scale = .8; m.collision_settings.distance_min = .012; m.point_cache.frame_end = 45
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = 45
    for i in range(1, 46): sc.frame_set(i); 
    dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(q.evaluated_get(dg)); q.modifiers.clear(); q.data = me2; V2 = np.array([v.co[:] for v in me2.vertices]); print('NOTE cloth', V2.min(0), V2.max(0)); bpy.data.objects.remove(c)
    so = q.modifiers.new('s', 'SOLIDIFY'); so.thickness = .035; so.offset = 1; ss_ = q.modifiers.new('ss', 'SUBSURF'); ss_.levels = 1; ss_.render_levels = 1
    lowsrc = from_obj(q, du); tx = bpy.data.textures.new('n', 'CLOUDS'); tx.noise_scale = .16; d = q.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = .022; d.mid_level = .5
    dg = bpy.context.evaluated_depsgraph_get(); mh = bpy.data.meshes.new_from_object(q.evaluated_get(dg)); hi = bpy.data.objects.new('hi', mh); bpy.context.collection.objects.link(hi); bpy.data.objects.remove(q)
    for pl in mh.polygons: pl.use_smooth = True
    if not mh.uv_layers: mh.uv_layers.new(name='src')
    u = mh.uv_layers.active; u.name = 'src'; vi = [l.vertex_index for l in mh.loops]; u.data.foreach_set('uv', np.array([(mh.vertices[i].co.x, mh.vertices[i].co.y+mh.vertices[i].co.z*.7) for i in vi], 'f').ravel()); mh.materials.clear(); mh.materials.append(MATS[du]['mat'])
    q = lowof(hi, 1080, .03).set(uvs=1.1); q.V[:, 2] = np.maximum(q.V[:, 2], .02); P.append(q)
    pw = cushion(.7, .46, .2, wh, .03, 0, 3, 6, .008, .1).rx(24).at(-.4, .76, .6).set(uvs=1.1); P += [pw, pw.inst().at(.8, 0, 0)]; P += [cushion(.62, .42, .17, du, .03, 0, 3, 8, .008, .1).rx(48).at(.38, .55, .67), cushion(.62, .42, .17, f, .03, 0, 3, 9, .008, .1).rx(48).at(-.38, .55, .67)]
    # throw folded over the foot end
    xs = [(-.99, .3), (-.955, .5), (-.88, .585), (-.6, .607), (0, .61), (.6, .607), (.88, .585), (.955, .5), (.99, .3)]; V = []; F = []; uv = []
    for j, y in enumerate((-.98, -.86, -.7, -.55, -.44)):
        for i, (x, z) in enumerate(xs): V.append((x+.012*math.sin(y*9+i), y+.02*math.sin(x*7), z+.012*math.sin(x*11+y*13)+(.012 if 0 < j < 4 else -.02)))
    n = len(xs)
    for j in range(4):
        for i in range(n-1): F.append((j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i)); uv += [(xs[i][0], j*.13), (xs[i+1][0], j*.13), (xs[i+1][0], j*.13+.13), (xs[i][0], j*.13+.13)]
    P.append(Part(V, F, th, uv).at(z=.012))
    finish('bed', P, 1024, 480, aod=.25, ang=55, q=(76, 74, 62), osize=256)

@prop
def wardrobe():
    w = mat('w', '#fff3e2', tex='oak_veneer_01', sat=.7, val=1.05, scale=.9, rough=.5, noise=.08, grime=.45, bev=.003); wh = mat('wh', '#e6e4de', rough=.45, noise=.04, grime=.45, bev=.003); dk = steel('dk', '#2a2c2d'); 
    P = [box(1.6, .58, 2.06, w, .004).at(0, .01, .06), box(1.52, .5, .06, dk).at(0, .02)]
    d = box(.525, .02, 1.98, wh, .003); P += [d.at(-.53, -.29, .1), d.inst().at(0+.53+.53, 0, 0) if False else d.inst().at(1.06), box(.525, .02, 1.98, w, .003).at(0, -.29, .1)]
    for x in (-.29, .29, .23): P.append(box(.014, .03, .42, dk, .003).at(x, -.31, .9))
    finish('wardrobe', P, 512, None, aod=.12)

@prop
def desk():
    w = mat('w', '#fff0dc', tex='walnut_veneer', sat=.85, scale=.9, rough=.45, noise=.1, grime=.35, val=.95); st = steel('st', '#22262a', rough=.45); wh = mat('wh', '#dddcd6', rough=.45, noise=.04, grime=.4)
    P = [box(1.4, .7, .032, w, .005).at(z=.708).set(uvs=1.3)]
    for x in (-.64, .64): P += [box(.04, .04, .708, st).at(x, -.3), box(.04, .04, .708, st).at(x, .3), box(.04, .56, .04, st).at(x, 0, .02), box(.04, .56, .04, st).at(x, 0, .668)]
    P += [box(1.24, .04, .04, st).at(0, .3, .668), box(1.24, .02, .3, wh).at(0, .3, .36), box(.4, .58, .42, wh, .005).at(.4, 0, .28)]
    for i in range(3): P += [box(.388, .016, .128, w, .002).at(.4, -.296, .288+.137*i), box(.1, .02, .01, st).at(.4, -.308, .385+.137*i)]
    finish('desk', P, 512, None, aod=.15)

@prop
def desk_chair():
    k = mat('k', '#232527', rough=.55, noise=.05, grime=.3); f = mat('f', '#59636b', tex='jogging_melange', gray=True, scale=3, **FAB); ms = mat('ms', '#383d41', tex='poly_wool_herringbone', gray=True, scale=5, rough=.8, noise=.05, grime=.4); al = steel('al', '#b5b9ba', metal=1, rough=.35)
    P = []; leg = tube([(.02, 0, .1), (.16, 0, .095), (.3, 0, .075)], [.034, .027, .02], 6, al, flat=.7, up=(0, 0, 1)); c = lathe([(.029, -.026), (.029, .026)], 7, k).rx(90).at(.3, 0, .03); y = box(.03, .034, .05, k).at(.3, 0, .035)
    for i in range(5): P += [(p if i == 0 else p.inst().rz(72*i)) for p in (leg, c, y)]
    P += [cyl(.045, .07, 8, k).at(z=.07), cyl(.025, .26, 8, al).at(z=.13), box(.26, .3, .04, k, .01).at(0, .02, .39)]
    P.append(cushion(.5, .48, .085, f, .035, .012, 3).warp(lambda x, y_, z: (x, y_, z-.03*max(0, (-y_-.12)/.12)**2+.025*(x/.25)**2)).at(0, -.01, .47).set(uvs=1.2))
    # curved mesh back in a frame
    def bk(u, v): x = (u-.5)*(.46-.08*abs(v-.45)); z = .56+.55*v; return (x, .215+.055*v+.05*math.sin(v*3.1)*-.7-.10*(abs(u-.5)*2)**2*-.0-.06*(abs(u-.5)*2)**2+.03, z)
    a = grid(bk, 6, 6, ms); a.uv = a.uv*np.array([.46, .55]); b = Part(a.V+np.array([0, .012, 0]), [q[::-1] for q in a.F], ms, np.concatenate([a.uv[i:i+4][::-1] for i in range(0, len(a.uv), 4)])); P += [a, b]
    n = 6; fr = [bk(i/n, 0) for i in range(n)]+[bk(1, i/n) for i in range(n)]+[bk(1-i/n, 1) for i in range(n)]+[bk(0, 1-i/n) for i in range(n)]; P.append(tube([(x, y_+.006, z) for x, y_, z in fr], .013, 5, k, closed=True))
    P.append(tube([(0, .12, .41), (0, .27, .43), (0, .31, .56), (0, .295, .8)], [.03, .03, .026, .02], 6, k, up=(1, 0, 0), flat=1.3))
    for s in (-1, 1):
        q = [tube([(.2, .02, .41), (.285, .02, .44), (.295, .03, .64)], .015, 5, k, flat=1.4), box(.075, .26, .028, k, .01).at(.29, .0, .64)]
        if s < 0: ar = q; P += q; sb = lib.standin(box(.075, .26, .028, None).at(.29, .0, .64), [q[1]], .012); q[1].lod = 'drop'; P.append(sb)
        else: P += [p.inst().sc(-1, 1, 1).set(lod=p.lod) for p in ar]; P.append(sb.inst().sc(-1, 1, 1).set(lod='one'))
    finish('desk_chair', P, 512, 230, aod=.12, ang=45)

def shade(prof, n, m, th=.004):
    out = lathe(prof, n, m, (False, False)); inn = lathe([(r-th, z) for r, z in prof], n, m, (False, False)); inn._flip(); inn.flipped = False; return [out, inn]

@prop
def floor_lamp():
    li = mat('li', '#efe5d0', tex='jogging_melange', gray=True, scale=3, rough=.9, noise=.03, grime=.1, emis='#ffd9a3'); w = mat('w', '#fff0dc', tex='walnut_veneer', sat=.85, scale=1.5, rough=.45); br = steel('br', '#b08d52', metal=1, rough=.3)
    P = shade([(.23, 1.22), (.17, 1.52)], 20, li); P[1].lod = 'drop'
    L = tube([(.03, 0, 1.2), (.27, 0, 0)], [.013, .010], 6, w).rz(-90); P += [L, L.inst().rz(120), L.inst().rz(240), cyl(.045, .03, 12, br, bevel=.005).at(z=1.185), cyl(.008, .18, 6, br).at(z=1.21), lathe([(0, 1.36), (.03, 1.38), (.036, 1.41), (.02, 1.45), (0, 1.46)], 8, mat('b', '#fff4dc', noise=0, grime=0, emis='#ffe7bf'), (False, False)).set(lod='drop')]
    for i in range(3): P.append(tube([(0, 0, 1.39), (.186, 0, 1.39)], .003, 3, br, cap=False).rz(120*i).set(lod='drop'))
    P.append(tube([(.13*math.cos(2*math.pi*i/12), .13*math.sin(2*math.pi*i/12), .69) for i in range(12)], .005, 4, br, closed=True))
    finish('floor_lamp', P, 256, None, emis=True, aod=.1)

@prop
def pendant():
    o = mat('o', '#2f4a4a', rough=.35, noise=.05, wear=.25, wcol='#c9b48a'); i_ = mat('i', '#f4ead2', rough=.45, noise=.02, grime=.1, emis='#ffe2b0'); br = steel('br', '#b08d52', metal=1, rough=.3); k = mat('k', '#1b1b1b', rough=.7); b = mat('b', '#fff4dc', noise=0, grime=0, emis='#fff0d0')
    pr = [(.2, 0), (.196, .055), (.163, .12), (.1, .172), (.04, .2)]; P = [lathe(pr, 16, o, (False, False)), ]
    q = lathe([(r-.004, z) for r, z in pr], 16, i_, (False, False)); q._flip(); q.flipped = False; P.append(q)
    P += [lathe([(.04, .195), (.034, .24), (.012, .26), (.0, .262)], 8, br, (False, False)), tube([(0, 0, .25), (0, 0, 1.18)], .004, 4, k, cap=False).set(uvs=.5), lathe([(.05, 1.18), (.05, 1.2)], 10, br, (True, False)), lathe([(0, .055), (.032, .075), (.036, .1), (.018, .14), (.015, .18)], 6, b, (False, False))]
    finish('pendant', P, 256, None, emis=True, aod=.08, floor=False)

SCREEN = dict(pbrMetallicRoughness=dict(baseColorFactor=[.02, .022, .026, 1], metallicFactor=0., roughnessFactor=.12))
@prop
def tv():
    k = mat('k', '#1a1b1c', rough=.4, noise=.04, grime=.3); P = [box(1.24, .03, .715, k, .004).at(0, 0, .07).set(lod='keep'), box(.7, .045, .38, k, .008).at(0, .03, .12)]
    for x in (-.42, .42): P += [tube([(x, .0, .09), (x, -.13, .006)], .009, 5, k), tube([(x, .0, .09), (x, .13, .006)], .009, 5, k)]
    s = quad(1.214, .683, 's').at(0, -.0155, .087).set(out='screen'); P.append(s)
    finish('tv', P, 256, None, special=dict(screen=SCREEN), aod=.08)

@prop
def fridge():
    def brush(nd, mix, m, S, X):
        n = nd('ShaderNodeTexNoise', inp={0: nd('ShaderNodeMapping', inp={0: X['obj'], 3: (400., 400., 3.)}).outputs[0], 'Scale': 1., 'Detail': 2.}).outputs[0]; return dict(rough=m('ADD', .27, m('MULTIPLY', n, .16)), color=mix(m('MULTIPLY', n, .25), S['color'], lin('#8b8f91')))
    ss = mat('ss', '#c4c8ca', metal=1, rough=.33, noise=.04, grime=.4, bev=.008, fn=brush); g = mat('g', '#6b6f71', rough=.5, noise=.05); dk = mat('dk', '#1b1d1e', rough=.6); h = steel('h', '#d7dadb', metal=1, rough=.2); nt = mat('nt', img=gfx.notes(), rough=.8, noise=.02, grime=0)
    P = [box(.6, .58, 1.82, g, .006).at(0, .035, .03), box(.56, .5, .03, dk).at(0, .03), box(.6, .06, 1.12, ss, .012, 2).at(0, -.29, .06).set(uvs=1.1, lod='keep'), box(.6, .06, .64, ss, .012, 2).at(0, -.29, 1.2).set(lod='keep')]
    for z, L in ((.62, .5), (1.24, .36)): P += [tube([(-.25, -.32, z), (-.25, -.365, z+.02), (-.25, -.365, z+L-.02), (-.25, -.32, z+L)], .0095, 6, h)]
    P += [quad(.3, .3, nt).at(.09, -.3215, 1.36).set(uvs=1.8)]
    finish('fridge', P, 512, None, aod=.1)

def shelfrow(P, make, x0, x1, y, z, gap=.004):
    pass

@prop
def shop_shelf():
    m = mat('m', '#d9dcda', rough=.45, noise=.05, grime=.45, wear=.25, wcol='#8f9492'); dk = steel('dk', '#30363a', rough=.5); sheet = quad(1, 1, mat('sh', img=gfx.products(), rough=.45, noise=.03, grime=0)).set(uvs=.95); px = mat('px', img=gfx.pricestrip(), rough=.5, noise=.03, grime=0)
    P = [box(1.2, .06, 1.52, m).at(z=.08).set(uvs=.5), box(1.2, .84, .1, dk).set(uvs=.4), box(1.24, .1, .05, dk).at(z=1.58).set(uvs=.5)]
    for x in (-.61, .61): P.append(box(.025, .09, 1.6, dk).at(x).set(uvs=.4, lod='drop'))
    zs = [.12, .5, .86, 1.2]; sh = {}
    for i, z in enumerate(zs):
        d = .39 if i == 0 else .32
        s = box(1.19, d, .025, m).at(0, -.03-d/2, z-.025).set(uvs=.45); P.append(s); P.append(s.inst().rz(180))
        q = quad(1.19, .035, px).at(0, -.031-d, z-.03) if i < 2 else P[-0] if False else quad(1.19, .035, px).at(0, -.031-d, z-.03); q.uvs = .7; 
        if i: q.dup = sh['q']
        else: sh['q'] = q
        P.append(q.set(lod='drop')); P.append(q.inst().rz(180).set(lod='drop'))
    C = lambda i: ((i % 6)/6+.002, 1-(i//6+1)/4+.002, (i % 6+1)/6-.002, 1-(i//6)/4-.002)
    # rows: (kind, sheet cell, width, depth, height)
    B = {0: (.19, .06, .28), 1: (.19, .06, .28), 2: (.15, .05, .21), 3: (.15, .05, .21), 4: (.12, .07, .15), 5: (.12, .07, .15), 6: (.1, .07, .19), 7: (.1, .07, .19), 18: (.17, .07, .24), 19: (.17, .07, .24), 20: (.13, .08, .2), 21: (.13, .08, .2)}
    can = {8: (.037, .11), 9: (.037, .11), 10: (.037, .11), 11: (.045, .085), 12: (.045, .085), 13: (.037, .11)}; bot = {14: (.036, .25), 15: (.036, .25), 16: (.038, .22), 17: (.038, .22), 22: (.045, .27), 23: (.045, .27)}
    rr = random.Random(8); plan = [[(22, 23, 14, 15), (0, 1, 18), (8, 9, 10, 13), (6, 7, 4)], [(18, 19, 0), (16, 17, 14), (11, 12, 8, 9), (2, 3, 5)]]
    for side in (0, 1):
        for lv, z in enumerate(zs):
            x = -.575; items = plan[side][lv]; k = 0; front = -.03-(.39 if lv == 0 else .32)+.03; H = (zs[lv+1] if lv < 3 else 1.6)-z-.05
            while x < .55:
                it = items[k % len(items)]; k += 1; n = rr.choice((2, 3)) if it in B else rr.choice((3, 4))
                for _ in range(n):
                    if it in B: w, d, h = B[it]; h = min(h, H); p = refbox(sheet, C(it), w, .2, h); st = w
                    elif it in can:
                        r, h = can[it]; p = reflathe(sheet, C(it), [(r, 0), (r, h), (r*.0, h)], 7, (0, .97, .99)).rz(rr.uniform(-9, 9)); st = r*2; 
                        if lv in (2,) and h*2 < H: q = p.inst if False else reflathe(sheet, C(it), [(r, 0), (r, h), (0, h)], 7, (0, .97, .99)).at(x+r+.002, front+.045, z+h).set(lod='drop'); P.append(q)
                    else: r, h = bot[it]; h = min(h, H); p = reflathe(sheet, C(it), [(r, 0), (r, h*.62), (r*.38, h*.8), (r*.36, h), (0, h)], 7, (0, .74, .82, .97, .98)); st = r*2
                    if x+st > .59: break
                    if rr.random() > .05:
                        yy = front+(.1 if it in B else .045)+rr.uniform(0, .015); P.append(p.at(x+st/2, yy, z)); q = flat(p, sheet, C(it), st*(1 if it in B else .96), h*(2 if it in can and lv == 2 and h*2 < H else 1), .2 if it in B else 0, it in bot)
                        P.append(q.at(x+st/2, yy-(.1 if it in B else 0), z))
                    x += st+.005
                x += .008
            if side: 
                pass
        if side == 0: mark = len(P)
    for p in P[mark:]:
        p.rz(180)
    finish('shop_shelf', P, 1024, 560, aod=.12, q=(80, 66, 62), nsize=512, osize=256)

@prop
def drinks_fridge():
    wh = mat('wh', '#e3e6e6', rough=.4, noise=.04, grime=.4); dk = steel('dk', '#1d2022', rough=.4); inn = mat('inn', '#eef3f5', rough=.5, noise=.02, grime=.35, emis='#8fa3ad'); ss = steel('ss', '#c9cdce', metal=1, rough=.3); hd = mat('hd', img=gfx.fridgehead(), rough=.3, noise=.02, grime=0, emis='color'); sheet = quad(1, .75, mat('sh', img=gfx.bottles(), rough=.2, noise=.02, grime=0)).set(uvs=.62)
    W, D, H = .66, .68, 1.98; P = [open_box(W, D, H-.08, wh, 'xXYZ').at(0, 0, .08).set(uvs=.55), box(W-.04, D-.06, .08, dk).at(0, .02).set(uvs=.5), box(W+.003, .05, .2615, dk, .006).at(0, -D/2+.02, 1.72), quad(W-.05, .2, hd).at(0, -D/2-.0065, 1.75).set(uvs=1.2)]
    # inside, seen through the door
    i_ = open_box(.58, .54, 1.5, inn, 'xXYzZ'); i_._flip(); i_.flipped = False; P.append(i_.at(0, .0, .2).set(uvs=.5)); P += [box(W+.003, .05, .13, dk, .005).at(0, -D/2+.02, .08)]
    for x in (-1, 1): P.append(box(.045, .05, 1.52, dk, .005).at(x*(W/2-.021), -D/2+.02, .2))
    P.append(tube([(W/2-.045, -D/2-.005, .75), (W/2-.045, -D/2-.05, .78), (W/2-.045, -D/2-.05, 1.22), (W/2-.045, -D/2-.005, 1.25)], .009, 6, ss)); P.append(box(W-.09, .006, 1.52, 'g').at(0, -D/2+.012, .2).set(out='drinks_fridge_glass'))
    zs = [.21, .55, .85, 1.13, 1.41]; s = None
    for z in zs[1:]: q = box(.57, .5, .012, ss).at(0, .0, z-.012) if s is None else s.inst().at(0, 0, z-zs[1]); s = s or q; P.append(q.set(uvs=.35))
    C = lambda i: ((i % 6)/6+.002, 1-(i//6+1)/2+.002, (i % 6+1)/6-.002, 1-(i//6)/2-.002); rr = random.Random(5)
    pet = lambda r, h: ([(r*.9, 0), (r, h*.06), (r, h*.6), (r*.4, h*.84), (r*.42, h), (0, h)], (0, .05, .62, .86, .97, .99)); cn = lambda r, h: ([(r*.85, 0), (r, h*.06), (r, h*.92), (r*.8, h), (0, h*.985)], (0, .05, .93, .985, .995))
    rows = [[(0, 'b', .043, .3), (1, 'b', .043, .3)], [(2, 'b', .036, .24), (3, 'b', .036, .24), (4, 'b', .036, .24)], [(5, 'c', .033, .125), (6, 'c', .033, .125), (7, 'c', .033, .125)], [(8, 'b', .032, .23), (9, 'b', .032, .23)], [(10, 'c', .033, .125), (11, 'c', .033, .125), (5, 'c', .033, .125)]]
    for lv, z in enumerate(zs):
        its = rows[lv]; r = its[0][2]; n = int(.55/(2*r+.006)); n -= n % len(its) if n % len(its) and len(its) < 3 else 0; st = .55/n
        for k in range(n):
            it, kind, r, h = its[k*len(its)//n]; 
            for dpt in (0, 1):
                if dpt and lv in (0,): continue
                if rr.random() < .04: continue
                pr, ro = (pet if kind == 'b' else cn)(r, h); 
                if dpt: pr = [pr[1], pr[2], pr[3], (0, pr[3][1])]; ro = [ro[1], ro[2], ro[3], ro[3]]
                P.append(reflathe(sheet, C(it), pr, 6 if not dpt else 4, ro).rz(rr.uniform(-15, 15)).at(-.275+st*(k+.5), -.19+dpt*(2*r+.012), z).set(lod='drop'))
                if not dpt: P.append(flat(P[-1], sheet, C(it), 2*r, h*(2 if kind == 'c' and lv == 2 else 1), 0, kind == 'b').at(-.275+st*(k+.5), -.19, z))
                if kind == 'c' and not dpt and lv == 2: P.append(reflathe(sheet, C(it), pr, 6, ro).at(-.275+st*(k+.5), -.19, z+h).set(lod='drop'))
    finish('drinks_fridge', P, 1024, 470, special=dict(drinks_fridge_glass=lib.GLASS), aod=.2, emis=True, q=(80, 66, 62), nsize=512, osize=256)

@prop
def cash_register():
    k = mat('k', '#26292b', rough=.45, noise=.05, grime=.35); wh = mat('wh', '#d8dad8', rough=.4, noise=.04, grime=.4); scr = mat('scr', img=gfx.pos(), rough=.15, noise=0, grime=0, emis='color'); pp = mat('pp', '#f2f0ea', rough=.8, noise=.02); kp = mat('kp', img=gfx.keypad(), rough=.4, noise=0, grime=.1); s2 = mat('s2', img=gfx.pos(1), rough=.2, noise=0, grime=0, emis='color')
    P = [box(.41, .42, .1, k, .006).at(0, .0, .006), box(.39, .012, .075, k, .003).at(0, -.213, .018), cyl(.009, .006, 8, wh).rx(90).at(0, -.218, .068)]
    P += [box(.2, .16, .014, wh, .005).at(-.06, .06, .106), tube([(-.06, .09, .115), (-.06, .08, .2), (-.06, .03, .26)], .022, 8, wh, up=(1, 0, 0), flat=1.6)]
    t = [box(.36, .022, .24, wh, .007, 2).at(0, 0, 0), quad(.335, .212, scr).at(0, -.0118, .014).set(uvs=1.8, lod='keep')]; P += [p.rx(-22).at(-.06, -.015, .165) for p in t]
    P += [box(.12, .14, .115, k, .01, 2).at(.27, .06, .0), box(.1, .008, .004, wh).at(.27, .0, .115).set(lod='drop'), Part([(.232, .03, .114), (.308, .03, .114), (.308, .02, .165), (.232, .02, .165), (.232, .045, .195), (.308, .045, .195)], [(0, 1, 2, 3), (3, 2, 5, 4), (3, 2, 1, 0), (4, 5, 2, 3)], pp, np.tile([(0, 0), (.07, 0), (.07, .05), (0, .05)], (4, 1)))]
    c = [box(.075, .15, .02, k, .006), box(.066, .05, .002, s2).at(0, .04, .02), box(.066, .075, .002, kp).at(0, -.03, .02)]
    a = box(.066, .05, .001, k); c[1] = Part([(-.033, .015, .021), (.033, .015, .021), (.033, .065, .021), (-.033, .065, .021)], [(0, 1, 2, 3)], s2, [(0, 0), (1, 0), (1, 1), (0, 1)]).set(uvs=2.4); c[2] = Part([(-.033, -.068, .021), (.033, -.068, .021), (.033, .01, .021), (-.033, .01, .021)], [(0, 1, 2, 3)], kp, [(0, 0), (1, 0), (1, 1), (0, 1)]).set(uvs=2.4)
    P += [p.rx(18).at(.27, -.12, .035) for p in c]+[box(.06, .09, .04, k).at(.27, -.1, .0)]
    finish('cash_register', P, 512, None, aod=.08, emis=True)

@prop
def arcade():
    sd = mat('sd', img=gfx.arcside(), rough=.45, noise=.05, grime=.3, wear=.2, wcol='#7b7b7b'); k = mat('k', '#17181b', rough=.5, noise=.05, grime=.3); tr = mat('tr', '#e0b63a', rough=.4, noise=.04); mq = mat('mq', img=gfx.marquee(), rough=.3, noise=0, grime=0, emis='color'); cp = mat('cp', img=gfx.arcpanel(), rough=.45, noise=.04, grime=.25); st = steel('st', '#a9adaf', metal=1, rough=.35); coin = mat('coin', img=gfx.coindoor(), rough=.5, noise=.04, grime=.3, emis='#000000')
    pr = [(-.36, 0), (.36, 0), (.36, 1.78), (.02, 1.8), (-.34, 1.76), (-.33, 1.56), (-.12, 1.5), (-.2, 1.02), (-.42, .94), (-.42, .84), (-.33, .78)]; W = .66
    def side(x, s):
        V = [(x, y, z) for y, z in pr]; uv = [((y+.43)/.8 if s < 0 else 1-(y+.43)/.8, z/1.8) for y, z in pr]; f = tuple(range(len(pr))); return Part(V, [f[::-1] if s < 0 else f], sd, uv[::-1] if s < 0 else uv).set(uvs=.8)
    P = [side(-W/2, -1), side(W/2, 1)]
    ed = pr+[pr[0]]; V = []; F = []
    for x0, x1 in ((-W/2, -W/2+.02), (W/2-.02, W/2)):
        for (a, b), (c, d) in zip(ed, ed[1:]): o = len(V); V += [(x0, a, b), (x1, a, b), (x1, c, d), (x0, c, d)]; F.append((o+3, o+2, o+1, o))
    P.append(fin(Part(V, F, tr)).set(uvs=.8)); 
    def strip(a, b, m, inset=.012, uv=None):
        (y0, z0), (y1, z1) = a, b; n = np.array([z1-z0, -(y1-y0)]); n = n/np.linalg.norm(n)*-1; w = W/2-.02; q = [(-w, y0-n[0]*-inset, z0-n[1]*-inset), (w, y0-n[0]*-inset, z0-n[1]*-inset), (w, y1-n[0]*-inset, z1-n[1]*-inset), (-w, y1-n[0]*-inset, z1-n[1]*-inset)]; return Part(q, [(0, 1, 2, 3)], m, uv or [(0, 0), (1, 0), (1, 1), (0, 1)])
    P += [strip((-.36, 0), (-.33, .78), k, -.02), strip((-.33, .78), (-.42, .84), k, -.02), strip((-.42, .84), (-.42, .94), k, -.012), strip((-.42, .94), (-.2, 1.02), cp, -.012).set(uvs=1.7), strip((-.2, 1.02), (-.12, 1.5), k, -.05), strip((-.12, 1.5), (-.33, 1.56), k, -.012), strip((-.33, 1.56), (-.34, 1.76), mq, -.012).set(uvs=1.6), strip((-.34, 1.76), (.02, 1.8), k, -.012), strip((.02, 1.8), (.36, 1.78), k, -.012), Part([(-W/2, .355, 0), (W/2, .355, 0), (W/2, .355, 1.77), (-W/2, .355, 1.77)], [(3, 2, 1, 0)], k, [(0, 0), (1, 0), (1, 2), (0, 2)]).set(uvs=.4)]
    # screen with bezel, leaning back
    a = np.array([-.2, 1.02]); b = np.array([-.12, 1.5]); d_ = (b-a)/np.linalg.norm(b-a); n = np.array([-d_[1], d_[0]]); q = lambda x, t, o: (x, *(a+d_*t+n*o))
    P.append(Part([q(-.225, .06, -.035), q(.225, .06, -.035), q(.225, .435, -.035), q(-.225, .435, -.035)], [(0, 1, 2, 3)], 's', [(0, 0), (1, 0), (1, 1), (0, 1)]).set(out='screen'))
    B = [q(-.31, .0, -.01), q(.31, .0, -.01), q(.31, .485, -.01), q(-.31, .485, -.01), q(-.225, .06, -.034), q(.225, .06, -.034), q(.225, .435, -.034), q(-.225, .435, -.034)]; P.append(fin(Part(B, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], k)))
    # controls on the sloped panel
    a2 = np.array([-.42, .94]); b2 = np.array([-.2, 1.02]); dd = (b2-a2)/np.linalg.norm(b2-a2); nn = np.array([-dd[1], dd[0]]); an = math.degrees(math.atan2(dd[1], dd[0])); pos = lambda x, t: (x, *(a2+dd*t-nn*.0+nn*-.008))
    for x in (-.2, .1):
        j = [cyl(.022, .006, 10, k), cyl(.006, .055, 6, st), sphere(.017, 10, 6, mat('jr%d' % (x > 0), '#c62b22' if x < 0 else '#2467b5', rough=.2, noise=0, grime=0)).at(z=.065)]; P += [p.rx(an).at(*pos(x, .1)) for p in j]
        bt = None
        for i in range(4):
            c = ('#f0b429', '#e8e6e0', '#c62b22', '#2467b5')[i]; p = lathe([(.0145, 0), (.0145, .007), (.011, .01), (0, .01)], 9, mat('bt%d%d' % (i, x > 0), c, rough=.25, noise=0, grime=0), (False, False)); P.append(p.rx(an).at(*pos(x+.075+.04*(i % 2), .085+.04*(i//2))))
    P += [quad(.3, .4, coin).at(0, -.3355-.018+.0, .2).set(uvs=1.3)]; P[-1].rx(0)
    P[-1].V[:, 1] = [(-.36+.03*z/.78)-.004+.02 for z in P[-1].V[:, 2]]
    finish('arcade', P, 512, 210, special=dict(screen=SCREEN), aod=.2, emis=True)

@prop
def bookshelf():
    w = mat('w', '#fff3e2', tex='oak_veneer_01', sat=.72, scale=1.0, rough=.5, noise=.1, grime=.55, gdist=.1); sheet = quad(1, .5, mat('sh', img=gfx.spines(), rough=.6, noise=0, grime=0)).set(uvs=.62); pg = mat('pg', '#e8dfc8', rough=.85, noise=.08); cer = mat('cer', '#3f6d74', rough=.25, noise=.1); wh = mat('wh', '#e8e3d8', rough=.5, noise=.05)
    W, D, H = .9, .3, 1.95; P = [box(.025, D, H, w).at(-W/2+.0125).set(uvs=.7), box(.025, D, H, w).at(W/2-.0125).set(uvs=.7), box(W-.05, .012, H-.06, w).at(0, D/2-.006, .05).set(uvs=.3)]; zs = [.06, .43, .8, 1.17, 1.54]
    s = box(W-.05, D-.014, .022, w).at(0, -.006, .038).set(uvs=.6); P.append(s); P += [s.inst().at(0, 0, z-.06) for z in zs[1:]]+[s.inst().at(0, 0, H-.022-.038)]
    rr = random.Random(12); N = 30; pages = quad(.1, .1, pg).set(uvs=.8); 
    def book(t, d, h, i): 
        a = (i % N)/N; u = (a+.001, .01, a+1/N-.001, .99); p = refbox(sheet, u, t, d, h, side=(a+.002, .3, a+.006, .4), top=(a+.002, .3, a+.006, .4)); return p
    def tops(t, d, h): return Part([(-t/2+.003, -d/2+.004, h+.0004), (t/2-.003, -d/2+.004, h+.0004), (t/2-.003, d/2, h+.0004), (-t/2+.003, d/2, h+.0004)], [(0, 1, 2, 3)], None, [(.1, .1), (.9, .1), (.9, .9), (.1, .9)]).set(ref=pages, lod='drop')
    k = 0
    for lv, z in enumerate(zs):
        x = -W/2+.03; end = W/2-.03; gapat = rr.uniform(-.1, .2) if lv in (1, 3) else (rr.uniform(.1, .3) if lv == 4 else 9)
        while x < end-.02:
            if x > gapat: x += .2 if lv != 4 else .27; gapat = 9; continue
            t = rr.uniform(.018, .042); h = rr.uniform(.2, .3); d = rr.uniform(.15, .2)
            if x+t > end: break
            b = book(t, d, h, k).set(lod='drop'); q = quad(t+.0008, h, None, tuple(b.uv[0])+tuple(b.uv[2])).set(ref=sheet, lod='one'); P += [b.at(x+t/2, -.03, z), tops(t, d, h).at(x+t/2, -.03, z), q.at(x+t/2, -.03-d/2, z)]; x += t+.0008; k += rr.randint(1, 7)
        if lv in (1, 3, 4):
            pass
    # a leaning book, a stack lying flat, a vase, a small frame
    v = lathe([(.03, 0), (.055, .04), (.06, .09), (.03, .15), (.024, .19), (.03, .205)], 12, cer, (False, False)); 
    P += [v.at(.0, -.03, zs[4]) if False else v.at(.31, -.04, zs[4])]
    finish('bookshelf', P, 512, 290, aod=.15, nsize=256)

@prop
def rug():
    m = mat('m', img=gfx.rug(), rough=.95, noise=.08, nscale=9, grime=.15, bump=1., bumpscale=260); f = mat('f', '#e4d8c0', rough=.95, noise=.3, nscale=120, bump=1., bumpscale=200)
    P = [Part([(-1.05, -.7, .011), (1.05, -.7, .011), (1.05, .7, .011), (-1.05, .7, .011)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])]
    for s in (-1, 1): P.append(Part([(1.05*s, -.7*s, .011), (1.12*s, -.7*s, .003), (1.12*s, .7*s, .003), (1.05*s, .7*s, .011)], [(0, 1, 2, 3)], f, [(0, 0), (.07, 0), (.07, 1.4), (0, 1.4)]))
    for s in (-1, 1): P.append(Part([(-1.05*s, .7*s*-1, .0), (1.05*s, -.7*s, .0), (1.05*s, -.7*s, .011), (-1.05*s, -.7*s, .011)], [(0, 1, 2, 3)], f, [(0, 0), (2, 0), (2, .01), (0, .01)]))
    finish('rug', P, 1024, None, aod=.02, aow=0, q=(74, 60, 50), nsize=256, osize=128)

@prop
def mirror():
    w = mat('w', '#fff3e2', tex='oak_veneer_01', sat=.75, scale=1.2, rough=.5, grime=.4); g = mat('g', '#f2f5f5', rough=.03, metal=1, noise=0, grime=0); k = mat('k', '#3a3530', rough=.8)
    W, H = .62, 1.72; P = [box(.045, .035, H, w, .003).at(-W/2+.0225), box(.045, .035, H, w, .003).at(W/2-.0225), box(W-.09, .035, .045, w).at(z=H-.045), box(W-.09, .035, .045, w), quad(W-.09, H-.09, g).at(0, -.004, .045).set(uvs=.3), Part([(-W/2+.02, .012, .02), (W/2-.02, .012, .02), (W/2-.02, .012, H-.02), (-W/2+.02, .012, H-.02)], [(3, 2, 1, 0)], k, [(0, 0), (.6, 0), (.6, 1.7), (0, 1.7)]).set(uvs=.3)]
    finish('mirror', P, 256, None, aod=.05)

@prop
def coffee_cup():
    c = mat('c', '#f3f0e8', rough=.65, noise=.03, grime=.2); s = mat('s', img=gfx.sleeve(), rough=.85, noise=.05, grime=.1); l = mat('l', '#2a2624', rough=.4, noise=.04, grime=.3); n = 16
    P = [lathe([(.028, 0), (.0286, .004), (.0395, .104)], n, c, (True, False)), lathe([(.0315, .03), (.0375, .08)], n, s, (False, False)).set(uvs=1.6), lathe([(.0415, .101), (.042, .107), (.0385, .109), (.037, .12), (.034, .122), (.032, .117), (0, .117)], n, l, (False, False)), box(.012, .004, .0012, mat('h', '#080707', noise=0, grime=0)).at(0, -.024, .117)]
    q = P[1]; q.uv = np.array([((math.atan2(q.V[i][1], q.V[i][0])/(2*math.pi)+.75) % 1, (q.V[i][2]-.03)/.05) for f in q.F for i in f]); u = q.uv.reshape(-1, 4, 2)
    for f in u:
        if f[:, 0].max()-f[:, 0].min() > .5: f[f[:, 0] < .5, 0] += 1
    q.uv = u.reshape(-1, 2)
    finish('coffee_cup', P, 256, None, aod=.03)

@prop
def mug():
    c = mat('c', '#4c7f86', rough=.22, noise=.08, nscale=30, grime=.25, gdist=.02); i_ = mat('i', '#eee9dd', rough=.25, noise=.03, grime=.3, gdist=.03); cf = mat('cf', '#2b170d', rough=.08, noise=.1, grime=0); n = 16
    P = [lathe([(.034, 0), (.04, .006), (.041, .085), (.0395, .088)], n, c, (True, False)), lathe([(0, .07), (.0365, .07)], n, cf, (False, False)), lathe([(.0365, .07), (.0375, .086), (.0395, .088)], n, i_, (False, False))]
    q = P[2]; q._flip(); q.flipped = False; q = P[1]; q.F = [f if np.cross(q.V[f[1]]-q.V[f[0]], q.V[f[2]]-q.V[f[1]])[2] > 0 else f[::-1] for f in q.F]
    P.append(tube([(.039, 0, .07), (.055, 0, .073), (.068, 0, .06), (.068, 0, .036), (.056, 0, .02), (.038, 0, .018)], .0052, 6, c, cap=False, flat=1.0, up=(0, 1, 0)))
    finish('mug', P, 256, None, aod=.03, ang=50)

@prop
def phone():
    k = mat('k', '#1b1d20', rough=.3, noise=.03, grime=.1, bev=.0015); s = mat('s', img=gfx.lock(), rough=.08, noise=0, grime=0, emis='color'); l = mat('l', '#0a0b0d', rough=.1, noise=0, grime=0)
    P = [extrude(rounded(.072, .15, .011, 3, 0, .075), .0078, k), quad(.067, .145, s).at(0, -.00395, .0025).set(uvs=1.6), box(.026, .0022, .03, k).at(-.02, .0045, .113)]
    for z in (.121, .136): P.append(lathe([(.0045, .0005), (0, .0008)], 8, l, (False, False)).rx(-90).at(-.02, .0056, z))
    finish('phone', P, 256, None, aod=.01, emis=True, floor=False)

@prop
def umbrella():
    c = mat('c', '#23476b', tex='jogging_melange', gray=True, scale=6, rough=.75, noise=.04, grime=.3, nrm=.4, gdist=.05); st = steel('st', '#c5c9ca', metal=1, rough=.3); w = mat('w', '#ffe9cc', tex='walnut_veneer', scale=5, rough=.35)
    n = 16; R0 = .53; V = [(0, 0, .86)]; F = []; uv = []; rg = [(.3, .84, 0), (.7, .765, .012), (1., .655, .03)]
    for k, (r, z, sg) in enumerate(rg):
        for j in range(n): a = 2*math.pi*j/n; rib = j % 2 == 0; q = 1 if rib else 1-.075*r; V.append((R0*r*q*math.cos(a), R0*r*q*math.sin(a), z+(0 if rib else sg*.5)))
    for j in range(n): q = (j+1) % n; F.append((1+j, 1+q, 0)); uv += [(j*.1, .3), (j*.1+.1, .3), (j*.1+.05, 0)]
    for k in range(2):
        for j in range(n): q = (j+1) % n; F.append((1+(k+1)*n+j, 1+(k+1)*n+q, 1+k*n+q, 1+k*n+j)); uv += [(j*.1, .6+.3*k), (j*.1+.1, .6+.3*k), (j*.1+.1, .3+.3*k), (j*.1, .3+.3*k)]
    top = Part(V, F, c, uv); bot = Part(np.array(V)-np.array([0, 0, .004]), [f[::-1] for f in F], c, uv).set(uvs=.6)
    P = [top, bot, tube([(0, 0, .13), (0, 0, .9)], .006, 6, st).set(uvs=.8), cyl(.004, .035, 5, st, r2=.002).at(z=.885), tube([(0, 0, .2), (0, 0, .055), (0, .01, .02), (0, .035, .01), (0, .058, .022), (0, .066, .05)], [.011, .012, .012, .012, .012, .011], 7, w)]
    for j in range(8): a = 45*j; P += [tube([(.02, 0, .61), (.3, 0, .787)], .002, 3, st, cap=False).rz(a), tube([(.02, 0, .835), (.37, 0, .745), (.52, 0, .645)], .002, 3, st, cap=False).rz(a)]
    finish('umbrella', P, 256, None, aod=.1, floor=False, ang=30)

@prop
def guitar():
    sp = mat('sp', '#ffe2ad', tex='white_maple_veneer', scale=3.2, rough=.22, noise=.06, grime=.12, fn=lambda nd, mix, m, S, X: dict(color=mix(nd('ShaderNodeMapRange', inp={0: nd('ShaderNodeVectorMath', operation='DISTANCE', inp={0: X['obj'], 1: (0, -.052, .315)}).outputs['Value'], 1: .049, 2: .0495, 3: 1., 4: 0.}).outputs[0], mix(nd('ShaderNodeMapRange', inp={0: nd('ShaderNodeMath', operation='ABSOLUTE', inp={0: m('SUBTRACT', nd('ShaderNodeVectorMath', operation='DISTANCE', inp={0: X['obj'], 1: (0, -.052, .315)}).outputs['Value'], .058)}).outputs[0], 1: .004, 2: .0045, 3: 1., 4: 0.}).outputs[0], S['color'], lin('#3a2015')), lin('#070504'))))
    mh = mat('mh', '#f0b890', tex='walnut_veneer', scale=2.6, rough=.25, noise=.08, grime=.2, val=.75); eb = mat('eb', '#241812', rough=.45, noise=.12, nscale=12); fb = mat('fb', img=gfx.frets(), rough=.45, noise=.05, grime=.1); wh = mat('wh', '#eee6d2', rough=.4, noise=.03); br = steel('br', '#c9a55c', metal=1, rough=.3); st = steel('st', '#c9b58a', metal=1, rough=.35)
    half = [(0, 0), (.07, .004), (.135, .03), (.178, .085), (.19, .145), (.178, .205), (.145, .255), (.122, .295), (.124, .335), (.14, .38), (.135, .43), (.1, .468), (.05, .484), (0, .487)]
    sm = [q[:2] for q in smooth_path([(x, z, 0) for x, z in half], 2)]; out = [tuple(p) for p in sm]+[(-x, z) for x, z in sm[-2:0:-1]]; out = [(float(x), float(z)) for x, z in out]
    n = len(out); d = lambda z: .052-.012*z/.487; V = [(x, -d(z), z) for x, z in out]+[(x, d(z), z) for x, z in out]; f = Part(V[:n], [tuple(range(n))], sp); k = Part(V[n:], [tuple(range(n))[::-1]], mh); s = Part(V, [(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)], mh)
    P = [fin(f).set(uvs=1.4), fin(k), fin(s)]; e = [(x*1.012, z) for x, z in out]
    bind = Part([(x*1.004, -d(z)-.0012, z*1.004-.001) for x, z in out]+[(x*1.004, -d(z)+.006, z*1.004-.001) for x, z in out], [(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)], wh); P.append(fin(bind).set(lod='drop'))
    P += [tube([(0, -.034, .47), (0, -.036, .86)], [.03, .024], 8, mh, up=(1, 0, 0), flat=1.0, cap=False).warp(lambda x, y, z: (x, max(y, -.046), z)), box(.055, .008, .46, eb).at(0, -.048, .4), quad(.053, .458, fb).at(0, -.0525, .401).set(uvs=1.6)]
    P += [extrude([(-.027, .86), (.027, .86), (.037, .9), (.033, 1.02), (.0, 1.03), (-.033, 1.02), (-.037, .9)], .016, mh, .002).rx(0).warp(lambda x, y, z: (x, y-.04+(z-.86)*.22, z)), box(.05, .008, .006, wh).at(0, -.05, .857)]
    P += [box(.15, .012, .03, eb, .004).at(0, -.0555, .13), box(.075, .006, .004, wh).at(0, -.063, .143), Part([(-.0, -.0512, .22), (.0, -.0512, .22), (.0, -.0512, .22)], [(0, 1, 2)], eb, [(0, 0)]*3) if False else extrude([(.05, .17), (.115, .19), (.1, .25), (.055, .28), (.052, .22)], .001, eb).at(0, -.0512).set(lod='drop')]
    for i in range(6): x0 = -.0275+.011*i; x1 = -.019+.0076*i; w_ = .0009; P.append(Part([(x0-w_, -.064, .143), (x0+w_, -.064, .143), (x1+w_, -.055, .858), (x1-w_, -.055, .858)], [(0, 1, 2, 3)], st, [(0, 0), (.002, 0), (.002, .7), (0, .7)]).set(lod='drop', uvs=1.5))
    for i in range(6): s = -1 if i < 3 else 1; z = .9+.036*(i % 3); P += [cyl(.0045, .018, 6, br).rx(90).at(s*.024, -.03+(z-.86)*.22, z).set(lod='drop'), box(.016, .006, .012, br).at(s*.045, -.03+(z-.86)*.22+.006, z-.006).set(lod='drop')]
    finish('guitar', P, 512, 200, aod=.05, floor=False, ang=40)

@prop
def croissant():
    h = join(ph('croissant')); ground([h]); finish('croissant', [lowof(h, 298, .004)], 256, None, aod=.03)

@prop
def sandwich():
    br = mat('br', '#e9cd9a', rough=.9, noise=.14, nscale=70, bump=1., bumpscale=220, grime=.15, gdist=.01, bev=.002); cr = mat('cr', '#a8672e', rough=.65, noise=.2, nscale=50, bump=.7, bumpscale=160, grime=.15); le = mat('le', '#7fae3c', rough=.45, noise=.25, nscale=50, bump=.8, bumpscale=90, grime=.45, gdist=.008); to = mat('to', '#c8321f', rough=.2, noise=.2, nscale=60, grime=.3, gdist=.008); ch = mat('ch', '#f0b53c', rough=.4, noise=.05, grime=.3, gdist=.008); hm = mat('hm', '#d98d80', rough=.4, noise=.2, nscale=45, grime=.3, gdist=.008)
    # a wedge standing on its crust, cut face forward (+Z); layers run front to back
    T = [(-.068, 0), (.068, 0), (.071, .004), (.004, .078), (-.004, .078), (-.071, .004)]; P = []
    def slab(y, t, m, s=1., dz=0): return extrude([(x*s, z*s+dz) for x, z in T], t, m, .0025 if m in ('br',) else 0).at(0, y)
    def wavy(y, m, a, s, sd): 
        n = 26; o = []; pts = T+[T[0]]; L = [math.dist(p, q) for p, q in zip(pts, pts[1:])]; tot = sum(L)
        for i in range(n):
            t = tot*i/n; k = 0
            while t > L[k]: t -= L[k]; k += 1
            f = t/L[k]; x = pts[k][0]+(pts[k+1][0]-pts[k][0])*f; z = pts[k][1]+(pts[k+1][1]-pts[k][1])*f; o.append((x*s, .036+(z-.036)*s, y+a*math.sin(i*2.1+sd)))
        V = [(x, yy-.0012, max(z, .0005)) for x, z, yy in o]+[(x, yy+.0012, max(z, .0005)) for x, z, yy in o]; F = [(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)]; c = len(V); V += [(0, y-.001, .035), (0, y+.001, .035)]; F += [(i, (i+1) % n, c) for i in range(n)]+[(n+(i+1) % n, n+i, c+1) for i in range(n)]; return fin(Part(V, F, m))
    P += [slab(-.0225, .014, br), slab(.0225, .014, br), slab(-.0105, .003, ch, 1.03), slab(-.005, .005, to, .96, .001), slab(.0105, .004, hm, 1.02), slab(.0065, .003, hm, 1.0)]; P.append(wavy(.0015, le, .0022, 1.09, 0))
    # crust on the short outer sides only
    for y in (-.0225, .0225): P.append(box(.137, .0146, .0035, cr).at(0, y, -.0002))
    finish('sandwich', P, 256, None, aod=.015, ang=40, q=(91, 86, 80))

def garment(kind, m, seed, W=.44, L=.72, flare=1.0, sl=.55, m2=None):
    """clothes on a hanger, seen side-on along the rail: width runs in y, thickness in x, hangs down from z = 0"""
    r = random.Random(seed); n = 12; ph_ = [r.uniform(0, 6) for _ in range(4)]; P = []; rows = [(0, .13, .05, 0), (.02, W*.96, .062, .15), (.12, W*1.0, .075, .08), (.3, W*(.95 if kind != 'dress' else .84), .066, 0), (.62, W*(.97 if kind != 'dress' else 1.0*flare), .07, 0), (1., W*(1. if kind != 'dress' else 1.12*flare), .078, 0)]
    V = []; 
    for k, (t, w, th, sh) in enumerate(rows):
        for j in range(n):
            a = 2*math.pi*(j+.5)/n; c, s = math.cos(a), math.sin(a); y = w/2*math.copysign(abs(s)**.75, s); x = th/2*math.copysign(abs(c)**.8, c); f = (.012+.012*(kind == 'dress'))*t*math.sin(5*a+ph_[0]+t*1.2)+.006*t*math.sin(9*a+ph_[1]); V.append((x+f*(1 if c > 0 else -1)*.9+.01*math.sin(t*4+ph_[2]), y, -.02-L*t-sh*max(0, abs(y)-.06)*1.6))
    F = []; uv = []
    for k in range(5):
        for j in range(n): q = (j+1) % n; F.append((k*n+j, (k+1)*n+j, (k+1)*n+q, k*n+q)); uv += [(V[a][1]+(.5 if V[a][0] > 0 else 0), V[a][2]) for a in F[-1]]
    F.append(tuple(range(n))); uv += [(V[a][1], V[a][0]) for a in F[-1]]; F.append(tuple(range(5*n, 6*n))[::-1]); uv += [(V[a][1], V[a][0]) for a in F[-1]]
    P.append(Part(V, F, m, uv))
    if sl:
        for s in (-1, 1):
            y0 = s*(W/2-.012); q = tube([(0, y0-s*.03, -.075), (.0, y0+s*.018, -.13), (.012*r.uniform(-1, 1), y0+s*.03, -.3), (.015*r.uniform(-1, 1), y0+s*.022, -.13-sl)], [.036, .042, .036, .03], 6, m, cap=True, up=(1, 0, 0)); P.append(q)
    return P

@prop
def clothes_rack():
    st = steel('st', '#1f2223', rough=.4); w = mat('w', '#fff0dc', tex='walnut_veneer', scale=2.5, rough=.45); hk = steel('hk', '#c3c7c8', metal=1, rough=.3)
    F = lambda n, c, t, sc=2.5, **k: mat(n, c, tex=t, gray=True, scale=sc, **{**FAB, 'grime': .5, 'gdist': .04, **k})
    ck = lambda nd, mix, m, S, X: dict(color=mix(nd('ShaderNodeMath', operation='LESS_THAN', inp={0: m('FRACT', m('MULTIPLY', nd('ShaderNodeSeparateXYZ', inp={0: X['uv']}).outputs[0], 34.)), 1: .3}).outputs[0], S['color'], lin('#3f6186')))
    M = [mat('m0', '#ffffff', tex='denim_fabric', scale=1.2, rough=.85, grime=.5, val=.9), F('m1', '#efece4', 'jogging_melange', fn=ck), F('m2', '#b04a34', 'knitted_fleece', 2.5, nrm=1.4), F('m3', '#d9b24a', 'jogging_melange'), F('m4', '#2f3d38', 'poly_wool_herringbone', 2), mat('m5', '#ffffff', tex='gingham_check', scale=2.2, rough=.85, grime=.5), F('m6', '#c9a9a0', 'jogging_melange'), F('m7', '#39404f', 'jogging_melange')]
    P = [tube([(-.78, 0, .1), (-.78, 0, 1.52), (.78, 0, 1.52), (.78, 0, .1)], .0145, 8, st, up=(0, 1, 0)).set(uvs=.5), box(1.5, .34, .022, w).at(z=.17).set(uvs=.8, lod='keep')]
    for x in (-.78, .78): P += [box(.035, .5, .035, st).at(x, 0, .065), lathe([(.03, -.012), (.03, .012)], 8, st).rx(90).at(x, -.22, .032), lathe([(.03, -.012), (.03, .012)], 8, st).rx(90).at(x, .22, .032)]
    kinds = [('jacket', 0, .47, .62, 1, .54), ('shirt', 1, .45, .72, 1, .5), ('knit', 2, .46, .62, 1, .52), ('dress', 3, .38, 1.02, 1.05, 0), ('coat', 4, .48, 1.0, 1, .58), ('shirt', 5, .44, .7, 1, .22), ('dress', 6, .37, 1.08, 1.15, 0), ('tee', 7, .44, .66, 1, .17)]
    U = {}; hg = None; order = [0, 1, 6, 2, 4, 5, 3, 7, 1, 2, 6]; rr = random.Random(4)
    for i, k in enumerate(order):
        x = -.6+1.2*i/(len(order)-1); r_ = rr.uniform(-9, 9); y_ = rr.uniform(-.012, .012)
        if k not in U: kd, m, W, L, fl, sl = kinds[k]; g = garment(kd, M[m], 10+k, W, L, fl, sl); U[k] = [q.copy() for q in g]; src = g; U[k] = (g, [q.V.copy() for q in g]); new = g
        else: new = [q.inst() for q in U[k][0]]; [setattr(q, 'V', v.copy()) for q, v in zip(new, U[k][1])]
        P += [q.rz(r_).at(x, y_, 1.44) for q in new]
        h = [tube([(0, 0, -.02), (0, 0, .05), (0, .018, .085), (0, 0, .098), (0, -.018, .082)], .0028, 4, hk)] if hg is None else [q.inst() for q in hg]
        if hg is None: hg = h; hv = [q.V.copy() for q in h]
        else: [setattr(q, 'V', v.copy()) for q, v in zip(h, hv)]
        P += [q.rz(r_).at(x, y_, 1.44).set(lod='drop') for q in h]
    finish('clothes_rack', P, 1024, 560, aod=.1, ang=60, q=(76, 72, 60), osize=256)

@prop
def mannequin():
    d = np.load(SRC+'hbm/female.npz'); V = d['V'].copy(); F = [tuple(int(i) for i in f if i >= 0) for f in d['F']]; ss = lambda a, b, x: np.clip((x-a)/(b-a), 0, 1)**2*(3-2*np.clip((x-a)/(b-a), 0, 1)); X, Y, Z = V.T.copy(); ax = np.abs(X)
    # bring the arms closer to the body
    gap = np.interp(Z, [.69, .77, .85, .93, 1.01, 1.09, 1.15], [.29, .27, .245, .208, .17, .152, .14]); w = np.where(Z < 1.15, (ax > gap)*1., ss(.12, .2, ax)); a = np.radians(8.)*w; s = np.sign(X); dx = ax-.165; dz = Z-1.31; arm = w > .5
    V[:, 0] = s*(.165+dx*np.cos(a)+dz*np.sin(a)); V[:, 2] = 1.31-dx*np.sin(a)+dz*np.cos(a)
    sc = 1.085; V *= sc; Z0 = Z*sc
    def obj(sel, off, it, m, noise=0, name='x', cuts=()):
        use = [f for f in F if all(sel[i] for i in f)]; ids = sorted({i for f in use for i in f}); mp = {i: j for j, i in enumerate(ids)}; me = bpy.data.meshes.new(name); me.from_pydata([tuple(V[i]) for i in ids], [], [tuple(mp[i] for i in f) for f in use]); bm = bmesh.new(); bm.from_mesh(me)
        fa = bm.faces.layers.int.new('arm'); bm.faces.ensure_lookup_table()
        for i, f in enumerate(use): bm.faces[i][fa] = int(arm[list(f)].mean() > .5)
        for co, no, wh in cuts:   # straight hems
            fs = [f for f in bm.faces if wh is None or (f[fa] == abs(wh) and (abs(wh) == 0 or f.calc_center_median().x*wh > 0))]; g = list({x for f in fs for x in (*f.verts, *f.edges, f)}); bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=Vector(no).normalized(), clear_outer=True)
        bm.normal_update(); lb = {v for e in bm.edges if e.is_boundary for v in e.verts}
        if it:
            for _ in range(it): bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v not in lb], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.normal_update(); rr = [(v, v.normal.copy()) for v in bm.verts]
        for v, n in rr: o = off(v.co) if callable(off) else off; v.co += n*o+n*noise*(math.sin(v.co.z*55+v.co.x*40)*math.sin(v.co.x*35-v.co.z*22+v.co.y*30))
        if off:   # hem turned inwards
            be = [e for e in bm.edges if e.is_boundary]; r = bmesh.ops.extrude_edge_only(bm, edges=be); nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]; bm.normal_update()
            cen = {}
            for v in nv: 
                g = [u for u in nv if (u.co-v.co).length < .22]; cc = sum((u.co for u in g), Vector())/len(g); v.co += (cc-v.co).normalized()*.018
        bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); p = from_obj(o, m); bpy.data.objects.remove(o); p.uv = boxuv(p.V, p.F, 3); h = part_obj(p, name)
        for pl in h.data.polygons: pl.use_smooth = True
        return h
    sk = mat('sk', '#e9e5dd', rough=.38, noise=.03, grime=.2, bev=.001); kn = mat('kn', '#c26a3d', tex='knitted_fleece', gray=True, scale=3, **{**FAB, 'bev': .001, 'nrm': 1.6, 'bump': .3}); tr = mat('tr', '#38424f', tex='poly_wool_herringbone', gray=True, scale=3, **{**FAB, 'bev': .001}); st = steel('st', '#c5c9ca', metal=1, rough=.3)
    ar = lambda sx, z: ((sx*(.165+(1.31-z)*.30)*sc, .02, z*sc), (sx*.30, -.08, -1.), sx)   # plane across the forearm
    N = [(1.35, -.004, .066, .062), (1.385, -.012, .055, .056), (1.42, -.024, .05, .055), (1.447, -.04, .054, .068), (1.475, -.055, .064, .084), (1.51, -.058, .0725, .093), (1.55, -.054, .0745, .096), (1.59, -.05, .068, .089), (1.622, -.047, .05, .066), (1.64, -.045, .024, .032)]; n = 14
    hd = loft([[(rx*math.cos(2*math.pi*j/n)*sc, (y+ry*math.sin(2*math.pi*j/n))*sc, z*sc) for j in range(n)] for z, y, rx, ry in N], sk, (False, True))
    han = obj(arm & (Z0 < .93*sc), 0, 0, sk); ft = obj(Z0 < .125*sc, 0, 0, sk)
    jm = obj(((~arm) & (Z0 > .84*sc) & (Z0 < 1.44*sc)) | (arm & (Z0 > .80*sc)), lambda c: .016+.012*max(0, min(1, (1.05-c.z)/.12))*(abs(c.x) < .2), 14, kn, .0035, cuts=[((0, 0, .885*sc), (0, 0, -1), 0), ((0, 0, 1.392*sc), (0, -.45, 1), 0), ar(1, .875), ar(-1, .875)])
    ts = obj((~arm) & (Z0 < 1.0*sc) & (Z0 > .06*sc), lambda c: .004+.006*max(0, min(1, (.98-c.z)/.1))+.017*max(0, min(1, (.75-c.z)/.6)), 8, tr, .003, cuts=[((0, 0, .93*sc), (0, 0, 1), None), ((0, 0, .1*sc), (0, 0, -1), None)])
    P = [hd, lowof(jm, 940, .015), lowof(ts, 560, .015), lowof(han, 310, .004), lowof(ft, 170, .006)]; P[0].uvs = .7; P[1].uvs = 1.1
    P += [cyl(.19, .012, 24, st, bevel=.004), tube([(.0, .13, .01), (.0, .13, .35), (.09, .075, .38)], .007, 6, st)]
    finish('mannequin', P, 512, 420, aod=.1, ang=60, lodang=70)
