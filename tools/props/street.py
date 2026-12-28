from lib import *
import lib, gfx
prop = lib.prop
R = math.radians

def steel(n='steel', c='#4b4f52', **k):
    if k.get('metal', 0) < .85: k['metal'] = 0.
    return mat(n, c, **{**dict(rough=.45, metal=0., noise=.08, wear=.5, wcol='#8d9093', wmetal=.9, grime=.4, bump=.15), **k})

@prop
def lamp():
    pole = steel('pole', '#565b5e', rough=.42, metal=.7, ground=.25); lens = mat('lens', '#e9eef0', rough=.25, metal=0, noise=0, grime=.1, emis='#fff3dd'); dark = mat('dark', '#2b2e30', rough=.5, metal=.3)
    P = [cyl(.17, .025, 12, pole).set(lod='drop'), lathe([(.1, .02), (.1, .9), (.095, .95), (.078, 1.0), (.05, 7.7)], 12, pole, (False, True)).set(uvs=.35)]
    P.append(box(.09, .02, .42, dark, .004).at(y=-.095, z=.42).set(lod='drop'))
    for a in range(4): P.append(cyl(.014, .035, 6, dark).at(.135*math.cos(R(45+90*a)), .135*math.sin(R(45+90*a)), .02).set(lod='drop'))
    arm = [(0, 0, 7.6), (0, -.02, 7.8), (0, -.12, 7.93), (0, -.4, 7.985), (0, -1.0, 8.03), (0, -1.45, 8.06)]
    P.append(tube(arm, [.05, .05, .046, .042, .036, .034], 8, pole, up=(1, 0, 0)).set(uvs=.6))
    P.append(cyl(.058, .1, 10, dark).at(z=7.62).set(lod='drop'))
    # LED head: slim tapered slab, 1.4 to 2.15 m out
    hd = [(-.045, 0), (.045, 0), (.1, -.12), (.15, -.3), (.15, -.68), (.12, -.76), (-.12, -.76), (-.15, -.68), (-.15, -.3), (-.1, -.12)]
    def ring(z, s, dz=0): return [(x*s, -1.38+y*(1 if s > .9 else .96)-(0 if s > .9 else .015), z+dz*(y/-.76)) for x, y in hd]
    P.append(loft([ring(8.0, .92), ring(8.02, 1), ring(8.055, 1, .0), ring(8.1, .7, -.03)], dark, (True, True)).set(uvs=1.6))
    P.append(box(.24, .4, .012, lens, .004).at(y=-1.86, z=7.99).set(uvs=2, lod='keep'))
    for i in range(3): P.append(box(.17, .012, .03, dark).at(y=-1.72-.1*i, z=8.075).set(lod='drop'))
    finish('lamp', P, 512, 150, emis=True, q=(80, 78, 70), aod=.2)

@prop
def lamp_old():
    o = ph('street_lamp_01'); recolor('street_lamp_01', val=2.2); h = join(o); ground([h]); a, b = bounds(h); tfo(h, Matrix.Scale(4/b[2], 4))
    gi = [i for i, m in enumerate(h.data.materials) if m.name.endswith(('_glass', '_bulb'))]; G = np.array([h.data.vertices[v].co[:] for f in h.data.polygons if h.data.materials[f.material_index].name.endswith('_glass') for v in f.vertices])
    bm = bmesh.new(); bm.from_mesh(h.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in gi], context='FACES'); bm.to_mesh(h.data); bm.free()
    z0, z1 = G[:, 2].min(), G[:, 2].max(); w0 = np.abs(G[G[:, 2] < z0+.02][:, :2]).max(); w1 = np.abs(G[G[:, 2] > z1-.02][:, :2]).max(); print('NOTE', z0, z1, w0, w1)
    def glow(nd, mix, m, S, X):
        z = nd('ShaderNodeSeparateXYZ', inp={0: X['obj']}).outputs[2]; g = nd('ShaderNodeMapRange', inp={0: z, 1: z0, 2: z1, 3: .35, 4: 1.}).outputs[0]
        return dict(emis=nd('ShaderNodeCombineColor', inp={0: g, 1: m('MULTIPLY', g, .72), 2: m('MULTIPLY', g, .36)}).outputs[0], color=mix(g, lin('#7f7b70'), lin('#d9d2bd')))
    gl = mat('gl', rough=.18, noise=.05, grime=.3, fn=glow); P = [lowof(h, 1440, .012)]; k = .97
    q = Part([(-w0*k, -w0*k, z0), (w0*k, -w0*k, z0), (w1*k, -w1*k, z1), (-w1*k, -w1*k, z1)], [(0, 1, 2, 3)], gl, [(0, 0), (1, 0), (1, 1), (0, 1)]).set(lod='keep', uvs=1.5); P += [q]+[q.inst().rz(90*i) for i in (1, 2, 3)]
    P.append(Part([(-w0, w0, z0), (w0, w0, z0), (w0, -w0, z0), (-w0, -w0, z0)], [(0, 1, 2, 3)], gl, [(0, 0), (1, 0), (1, 1), (0, 1)]).set(lod='drop'))
    finish('lamp_old', P, 512, 260, emis=True)

@prop
def signal():
    pole = steel('pole', '#3d4246', ground=.3); blk = mat('blk', '#1d1f20', rough=.55, noise=.06, wear=.3, wcol='#55585a', bump=.1); hole = mat('hole', '#0c0d0d', rough=.7); yel = mat('yel', '#e0a920', rough=.45, wear=.3)
    white = mat('white', '#c9ccca', rough=.5)
    P = [cyl(.13, .03, 10, pole).set(lod='drop'), lathe([(.075, .02), (.075, 1.0), (.057, 1.06), (.057, 3.42), (.03, 3.46)], 10, pole, (False, True)).set(uvs=.4)]
    # vehicle head: centre lamps at 2.72, 3.02, 3.32 -> front -Y
    P.append(box(.34, .2, .98, blk, .02).at(y=-.24, z=2.53).set(uvs=1.2))
    bb = rounded(.6, 1.24, .1, 2, 0, 3.02); P.append(extrude(bb, .012, blk).at(y=-.2)); 
    bw = [extrude(rounded(.6, 1.24, .1, 2, 0, 3.02), .001, white)]  # border strip is painted by the thin plate below
    def visor(z, r=.125, d=.2):
        n = 9; a0, a1 = -35, 215; V = []; F = []
        for i in range(n+1):
            a = R(a0+(a1-a0)*i/n); c, s_ = math.cos(a), math.sin(a); L = d*(.55+.45*max(0, s_+.3)/1.3)
            for rr, yy in ((r, 0), (r, -L), (r-.006, -L), (r-.006, 0)): V.append((rr*c, yy, z+rr*s_))
        for i in range(n):
            for k in range(3): F.append((i*4+k, i*4+k+1, i*4+k+5, i*4+k+4))
        p = Part(V, F, blk); return fin(p).at(y=-.34)
    v = visor(3.32); P += [v, v.inst().at(z=-.3), v.inst().at(z=-.6)]
    ring = lathe([(.125, 0), (.125, .012), (.1, .012)], 14, hole, (False, False)).rx(90).at(y=-.338, z=3.32)
    P += [ring.set(lod='drop'), ring.inst().at(z=-.3).set(lod='drop'), ring.inst().at(z=-.6).set(lod='drop')]
    for z in (2.62, 3.36): P.append(box(.05, .2, .05, pole).at(y=-.1, z=z))
    # pedestrian head on the road side (-X), facing -X
    px = -.24
    P.append(box(.2, .3, .58, blk, .015).at(px, 0, 2.05).set(uvs=1.1)); P.append(box(.16, .05, .05, pole).at(-.1, 0, 2.2)); P.append(box(.16, .05, .05, pole).at(-.1, 0, 2.44))
    for z in (2.465, 2.205):
        for q in (box(.12, .012, .23, blk).at(px-.16, .125, z-.115), box(.12, .012, .23, blk).at(px-.16, -.125, z-.115), box(.12, .262, .012, blk).at(px-.16, 0, z+.115)): P.append(q)
    # push button
    P.append(box(.1, .1, .2, yel, .012).at(0, -.1, .98)); P.append(cyl(.022, .02, 8, steel('btn', '#b8bcbe', metal=1, rough=.3)).rx(90).at(0, -.145, 1.05).set(uvs=2, lod='drop')); P.append(quad(.075, .075, mat('sg', img=gfx.push(), noise=0)).at(0, -.1515, 1.085).set(uvs=3, lod='drop'))
    def disc(z): return lathe([(.1, 0), (.075, .012), (.04, .019), (0, .022)], 14, 'x', (False, False)).rx(90).at(0, -.342, z)
    def face(z): 
        q = quad(.225, .225, 'x'); q.rz(-90).at(px-.1015, 0, z-.1125); return q
    N = {}; sp = {}
    for n, z, c in (('red', 3.32, '#ff1d12'), ('amber', 3.02, '#ff9a10'), ('green', 2.72, '#13e07a')):
        p = disc(z); p.uv = np.concatenate([np.array([(p.V[i][0]/.2+.5, (p.V[i][2]-z)/.2+.5) for i in f]) for f in p.F]); p.atlas = p.uv; p.out = n; N[n] = [p]
        l = gfx.lens(c); sp[n] = dict(image=l, emimage=l, emissiveFactor=[0, 0, 0], pbrMetallicRoughness=dict(metallicFactor=0., roughnessFactor=.25))
    for n, z, c in (('dont', 2.465, '#ff2a18'), ('walk', 2.205, '#22e884')):
        p = face(z); p.atlas = p.uv; p.out = n; N[n] = [p]; l = gfx.man(n, c); sp[n] = dict(image=l, emimage=l, emissiveFactor=[0, 0, 0], pbrMetallicRoughness=dict(metallicFactor=0., roughnessFactor=.3))
    finish('signal', P, 512, 220, special=sp, nodes=N, aod=.15)

@prop
def bench():
    w = mat('w', '#c9b8a2', tex='teak_veneer', scale=1.1, rough=.6, sat=.62, val=.62, noise=.16, nscale=5, grime=.5, bev=.006, wear=.25, wcol='#a89a86', wmetal=0, wrough=.7, bump=.2); m = steel('m', '#2c3133', rough=.5, metal=.5)
    # side profile (y back+, z), slats along x
    P = []; pts = [(-.235, .415), (-.15, .435), (-.06, .432), (.03, .425), (.115, .425)]; ang = [-14, -3, 3, 4, 2]
    first = None
    for (y, z), a in zip(pts, ang):
        s_ = box(1.8, .078, .032, w, .006) if first is None else first.inst(); 
        if first is None: first = s_; s_.rx(a).at(0, y, z)
        else: s_.at(0, -pts[0][0], -pts[0][1]).rx(a-ang[0]).at(0, y, z)
        P.append(s_)
    f2 = None
    for y, z, a in ((.19, .53, 78), (.215, .625, 76), (.24, .72, 75), (.264, .815, 74)):
        s_ = box(1.8, .078, .03, w, .006).rx(a).at(0, y, z); P.append(s_) if f2 is None else P.append(f2.inst().at(0, -f2o[0], -f2o[1]).at(0, y, z)); 
        if f2 is None: f2 = s_; f2o = (y, z)
    # cast frames
    def frame(x):
        sec = lambda pts, r: tube([(x, q[0], q[1]) for q in smooth_path([(a, b, 0) for a, b in pts], 2)], r, 6, m, up=(1, 0, 0), flat=1.5)
        A = [sec([(-.25, .02), (-.235, .2), (-.2, .36), (-.24, .405)], .02), sec([(.2, .02), (.15, .2), (.15, .4), (.2, .55), (.285, .86)], .02), sec([(-.22, .4), (-.05, .413), (.15, .405)], .018)]
        A += [sec([(-.215, .4), (-.24, .53), (-.2, .63), (.0, .65), (.215, .63)], .017)]
        A += [box(.07, .1, .02, m, .004).at(x, -.25), box(.07, .1, .02, m, .004).at(x, .2)]; return A
    fr = frame(-.72); P += fr; P += [p.inst().at(x=1.44) for p in fr]; P.append(tube([(-.72, .15, .3), (.72, .15, .3)], .012, 6, m).set(lod='drop'))
    finish('bench', P, 512, 260, aod=.12)

@prop
def bin():
    st = steel('st', '#3a4043', rough=.5, metal=.4, ground=.3); w = mat('w', '#b59a7c', tex='teak_veneer', scale=1.3, sat=.7, val=.7, rough=.6, noise=.15, grime=.5, ground=.25); inn = mat('inn', '#141514', rough=.8); lab = mat('lab', img=gfx.binlabel(), noise=.04, rough=.5)
    P = [cyl(.2, .05, 16, st).set(lod='drop'), lathe([(.232, .05), (.232, .8)], 20, st, (True, False)).set(uvs=.5)]
    s0 = box(.056, .018, .68, w).at(0, -.245, .1); P.append(s0)
    for i in range(1, 20): P.append(s0.inst().rz(18*i))
    P.append(lib.standin(lathe([(.251, .1), (.251, .78)], 10, None, (False, False)).set(uvs=.6), P[1:22], .03))
    for p in P[1:22]: p.lod = 'drop'
    P += [lathe([(.262, .8), (.262, .84), (.22, .85), (.2, .7)], 20, st, (False, False)), lathe([(.2, .71), (0, .7)], 16, inn, (False, False)).set(lod='drop')]
    post = box(.09, .018, .2, st).at(0, -.225, .84); P += [post]+[post.inst().rz(90*i) for i in range(1, 4)]
    P += [lathe([(.18, 1.028), (.27, 1.028), (.272, 1.05), (.255, 1.085), (.16, 1.12), (0, 1.132)], 20, st, (True, False)), quad(.075, .16, lab).at(0, -.2355, .86).set(uvs=2)]
    finish('bin', P, 512, 170, aod=.15)

@prop
def hydrant():
    o = ph('fire_hydrant'); print('NOTE', [(x.name, len(x.data.polygons), bounds(x)) for x in o])
    a = [x for x in o]
    h = join([x for x in a if 'aged' not in x.name and 'chain' not in x.name]); a = [x for x in bpy.data.objects if x.type == 'MESH']
    for x in a:
        if x != h: x.hide_render = True
    ground([h]); tfo(h, Matrix.Scale(.78/bounds(h)[1][2], 4)); print('NOTE', bounds(h)); finish('hydrant', [lowof(h, 1450, .012).set(lod='drop'), lowof(h, 290, .03, voxel=.011).set(lod='one', uvs=.55)], 512, 290)

@prop
def bollard():
    st = steel('st', '#33383b', ground=.35, rough=.5, metal=.4); ref = mat('ref', '#e8e6df', rough=.3, wear=.2)
    P = [lathe([(.095, 0), (.095, .03), (.062, .05), (.06, .74)], 12, st, (False, False)).set(uvs=.8), lathe([(.0605, .74), (.0605, .82)], 12, ref, (False, False)), lathe([(.06, .82), (.06, .88), (.071, .895), (.071, .93), (0, .96)], 12, st, (False, False))]
    finish('bollard', P, 256, None, aod=.1)

@prop
def bike_rack():
    st = steel('st', '#9aa0a3', metal=1, rough=.32, wear=0, bump=.1, ground=.2, spots=.1)
    pts = [(-.4, 0, 0), (-.4, 0, .64), (-.347, 0, .757), (-.23, 0, .81), (.23, 0, .81), (.347, 0, .757), (.4, 0, .64), (.4, 0, 0)]
    h = tube(pts, .025, 6, st, up=(0, 1, 0), cap=False).rz(90); f = cyl(.065, .012, 8, st, cap=(False, True)); P = []
    f1 = f.at(0, -.4)
    for i, x in enumerate((-.75, 0, .75)):
        P.append((h if i == 0 else h.inst()).at(x) if i == 0 else h.inst().at(x+.75)); 
        for y in (0, .8): P.append(f1.at(x) if i == 0 and y == 0 else f1.inst().at(x+.75, y))
    finish('bike_rack', P, 256, None, aod=.1)

@prop
def postbox():
    c = mat('c', '#1f6f73', rough=.38, noise=.07, wear=.45, wcol='#8f9a98', grime=.45, ground=.25); d = mat('d', '#123f43', rough=.45); blk = mat('blk', '#0b0c0c', rough=.8, noise=0); lab = mat('lab', img=gfx.postlabel(), noise=.03, rough=.4); br = steel('br', '#b89a55', metal=1, rough=.35)
    n = 8; prof = [(-.26, 0), (.26, 0)]; pr = [(.26, 1.02)]+[(.26*math.cos(R(180*i/n)), 1.02+.26*math.sin(R(180*i/n))) for i in range(1, n)]+[(-.26, 1.02)]
    body = [(-.26, .22), (.26, .22)]+pr; P = [extrude(body, .46, c, .012)]
    P += [extrude([(x*1.06, .0+z*1.0+(.012 if z > 1.0 else 0)) for x, z in [(-.26, 1.0), (.26, 1.0)]+pr], .05, d, .006).at(y=-.215)]
    for x in (-.2, .2):
        for y in (-.17, .17): P.append(box(.06, .06, .23, d, .004).at(x, y))
    P.append(box(.36, .03, .035, blk).at(0, -.236, .98)); P.append(extrude([(-.2, .0), (.2, 0), (.2, .05), (-.2, .05)], .05, c, .006).rx(-28).at(0, -.262, 1.02))
    P.append(box(.4, .008, .56, c, .004).at(0, -.232, .32)); P.append(quad(.36, .18, lab, (0, .5, 1, 1)).at(0, -.2425, .765+.0).set(uvs=1.8)); P.append(quad(.17, .2, lab, (0, 0, .45, .5)).at(-.06, -.2375, .46).set(uvs=1.8)); P.append(cyl(.02, .015, 8, br).rx(90).at(.15, -.236, .56).set(lod='drop'))
    P.append(box(.5, .4, .02, d).at(z=.2))
    finish('postbox', P, 512, 150, aod=.12)

@prop
def utility_box():
    o = ph('utility_box_02'); h = join(o); ground([h]); a, b = bounds(h); print('NOTE', a, b)
    finish('utility_box', [lowof(h, 480, .02)], 512, None)

@prop
def news_box():
    c = mat('c', '#c8472b', rough=.42, noise=.08, wear=.5, wcol='#a59f97', grime=.5, ground=.3); d = mat('d', '#2a2c2d', rough=.5, wear=.3); pap = mat('pap', img=gfx.newspaper(), noise=.03, rough=.35); lab = mat('lab', img=gfx.newslabel(), noise=.04, rough=.4); coin = steel('coin', '#a3a7a8', metal=1, rough=.35)
    P = [box(.46, .4, .02, d).at(z=.34), box(.3, .26, .3, d, .01).at(z=.04), box(.44, .4, .04, d, .008)]
    P += [extrude([(-.2, .36), (.2, .36), (.2, 1.12), (.13, 1.2), (-.2, 1.2)], .48, c, .014).rz(90) if False else box(.48, .4, .84, c, .014).at(z=.36)]
    P += [box(.4, .012, .4, d, .004).at(0, -.203, .72), quad(.345, .345, pap).at(0, -.2105, .747).set(uvs=1.6), quad(.42, .28, lab).at(0, -.2015, .4).set(uvs=1.5), box(.05, .035, .02, coin, .004).at(0, -.215, 1.13), box(.14, .1, .14, coin, .008).at(.12, -.06, 1.19), box(.004, .3, .4, c).at(-.241, 0, .6)]
    P.append(tube([(-.09, -.205, .705), (-.09, -.24, .705), (.09, -.24, .705), (.09, -.205, .705)], .007, 5, coin))
    finish('news_box', P, 512, None, aod=.12)

@prop
def cone():
    o = mat('o', '#e5481a', rough=.55, noise=.1, grime=.5, wear=.3, wcol='#c98b72', bump=.2, ground=.3); wh = mat('wh', '#e9e7e1', rough=.35, noise=.08); k = mat('k', '#26272a', rough=.7)
    P = [box(.36, .36, .03, k, .006), lathe([(.135, .03), (.125, .05), (.0905, .28)], 14, o, (False, False)), lathe([(.0915, .28), (.0635, .46)], 14, wh, (False, False)), lathe([(.0625, .46), (.028, .7), (.022, .705), (.0, .69)], 14, o, (False, False))]
    finish('cone', P, 256, None, aod=.1)

@prop
def barrier():
    o = mat('o', '#e2551b', rough=.5, noise=.1, grime=.5, wear=.3, wcol='#d49a78', bump=.15, ground=.25); k = mat('k', '#232425', rough=.75, noise=.1); st = mat('st', img=gfx.stripes(), rough=.3, noise=.08, grime=.2)
    P = [box(1.9, .045, .05, o, .01).at(z=.93), box(1.9, .045, .05, o).at(z=.16)]
    P += [box(.05, .045, .82, o).at(x, 0, .16) for x in (-.925, .925)]
    P += [box(1.82, .03, .22, o, .006).at(z=.68), quad(1.8, .19, st).at(0, -.0155, .695).set(uvs=1.5), quad(1.8, .19, st).rz(180).at(0, .0155, .695).set(uvs=1.2)]
    v = box(.035, .035, .5, o).at(-.68, 0, .2); P.append(v); P += [v.inst().at(.2267*i) for i in range(1, 7)]
    f = box(.13, .62, .06, k, .012).at(-.72); P += [f, f.inst().at(1.44)]; g = box(.06, .06, .14, k, .006).at(-.72, 0, .05); P += [g, g.inst().at(1.44)]
    P += [tube([(-.12, 0, .97), (-.12, 0, 1.02), (.12, 0, 1.02), (.12, 0, .97)], .012, 5, o)]
    finish('barrier', P, 512, None, aod=.1)

@prop
def crate():
    w = mat('w', '#f2dcb8', tex='white_maple_veneer', scale=1.4, rough=.75, noise=.2, nscale=6, grime=.5, gcol='#5a4630', spots=.25, scol='#8a6a45', sat=1.1, val=.95, bump=.3, bev=.004)
    P = []; W, D, H = .6, .4, .32
    s = box(W, .012, .085, w).at(0, -D/2, .012); P.append(s)
    P += [s.inst().at(0, 0, .103*i) for i in (1, 2)]+[s.inst().at(0, D, .103*i) for i in (0, 1, 2)]
    e = box(.012, D-.012, .085, w).at(-W/2+.006, 0, .012); P.append(e); P += [e.inst().at(W-.012 if j else 0, 0, .103*i) for j in (0, 1) for i in range(3) if i or j]
    p = box(.03, .03, H-.01, w).at(-W/2+.027, -D/2+.021, .01); P += [p]+[p.inst().at(a, b) for a, b in ((W-.054, 0), (0, D-.042), (W-.054, D-.042))]
    b = box(W-.02, .085, .01, w).at(0, -.14, .004); P += [b]+[b.inst().at(0, .093*i) for i in (1, 2, 3)]
    finish('crate', P, 512, None, aod=.12)

@prop
def picnic_table():
    w = mat('w', '#cfc2b0', tex='white_oak_veneer', scale=.7, rough=.78, sat=.6, val=.72, noise=.2, nscale=4, grime=.5, spots=.25, bump=.35, bev=.006); m = steel('m', '#8a8d8e', metal=1)
    P = []; t = box(1.8, .135, .038, w, .005).at(0, -.29, .71); P.append(t); P += [t.inst().at(0, .145*i) for i in range(1, 5)]
    s = box(1.8, .125, .038, w, .005).at(0, -.76, .42); P.append(s); P += [s.inst().at(0, .135), s.inst().rz(180), s.inst().rz(180).at(0, -.135)]
    for i, x in enumerate((-.62, .62)):
        L = box(.09, .04, .88, w, .004).rz(90).rx(29).at(x, -.52, -.02) if False else box(.04, .09, .775, w, .004).rx(-31).at(x, -.62, .0235)
        P.append(L); P.append(L.inst().sc(1, -1, 1)); P.append(box(.04, 1.62, .09, w, .004).at(x+.04, 0, .33)); P.append(box(.04, .7, .09, w, .004).at(x+.04, 0, .62))
    P.append(box(.04, .09, .75, w).rx(0).ry(50).at(-.6, 0, .3) if False else box(.55, .09, .04, w).ry(38).at(-.36, 0, .49)); P.append(box(.55, .09, .04, w).ry(-38).at(.36, 0, .49))
    finish('picnic_table', P, 512, 150, aod=.25)

@prop
def manhole():
    o = ph('water_manhole_cover'); h = join(o); ground([h]); a, b = bounds(h); print('NOTE', a, b)
    s = .7/(b[0]-a[0]); tfo(h, Matrix.Scale(s, 4)); a, b = bounds(h); tfo(h, Matrix.Diagonal((1, 1, .016/b[2], 1)))
    n = 32; p = lathe([(.35, 0), (.347, .016), (0, .016)], n, None, (False, False)); p.uv = np.zeros((sum(len(f) for f in p.F), 2)); p.high = h; p.ext = .02
    p.F = [f for f in p.F]; finish('manhole', [p], 512, None, floor=False, ang=50)

@prop
def aircon():
    o = ph('exterior_aircon_unit'); h = [x for x in o if not x.name.endswith('rusted')][0]
    for x in o:
        if x != h: x.hide_render = True
    # sit it on its brackets, drop the hanging drain hose
    bm = bmesh.new(); bm.from_mesh(h.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.002 or (v.co.z < .115 and -.56 < v.co.x < -.4 and v.co.y < .08)], context='VERTS'); bm.to_mesh(h.data); bm.free()
    tfo(h, Matrix.Translation((.5, 0, 0)))
    def low(*a, **k): p = box(*a, None, **k); return p
    B = low(.765, .205, .48, bevel=.012).at(0, -.006, .117); P = [B, low(.035, .13, .18).at(.391, -.01, .415), low(.03, .05, .06).at(.39, .005, .165)]
    for x in (-.255, .255): P += [low(.032, .37, .03).at(x, .02, .085), low(.028, .03, .1).at(x, .195, .0)]
    q = merge(P); q.mat = None; q.uv = np.zeros((sum(len(f) for f in q.F), 2)); q.high = h; q.ext = .03
    a, b = bounds(h); print('NOTE', a, b)
    # the wall side is at +Y: shift so that the back touches y = 0 plane half depth
    finish('aircon', [q], 512, None, floor=False)

@prop
def trash_bags():
    o = ph('trashbag'); h = join(o); ground([h]); a, b = bounds(h); print('NOTE', a, b); s = .62/b[2]; tfo(h, Matrix.Scale(s, 4))
    p = lowof(h, 298, .02); P = [p.at(-.32, .05), p.inst().at(.32, -.05).rz(130).sc(.92).at(.34, .1), p.inst().at(.32, -.05).sc(1.1, 1, .72).rz(250).at(.0, -.34)]
    h.data.transform(Matrix.Translation((-.32, .05, 0)))
    finish('trash_bags', P, 512, 180, ang=60)

@prop
def railing():
    c = mat('c', '#dfe6e4', rough=.42, noise=.07, wear=.5, wcol='#8a5634', wmetal=0, wrough=.8, grime=.45, gcol='#6b4a30', spots=.12, scol='#8a5230', bump=.15, ground=.15)
    P = []; post = lathe([(.075, 0), (.075, .02), (.045, .035), (.034, .06), (.032, .5), (.042, .52), (.042, .55), (.032, .57), (.03, .98), (.052, 1.0), (.058, 1.045), (.04, 1.09), (0, 1.11)], 8, c, (False, False)).at(-1)
    P.append(post.set(lod='dec')); # one post per section, sections tile every 2 m
    P += [tube([(-1, 0, 1.03), (1, 0, 1.03)], .027, 8, c, cap=False), tube([(-1, 0, .54), (1, 0, .54)], .018, 6, c, cap=False), tube([(-1, 0, .14), (1, 0, .14)], .018, 6, c, cap=False)]
    b = tube([(-.8, 0, .14), (-.8, 0, .54)], .009, 4, c, cap=False); P.append(b); P += [b.inst().at(.2*i) for i in range(1, 9)]
    finish('railing', P, 512, None, aod=.08)

# ------------------------------------------------------------------ second batch
@prop
def tram_stop():
    st = steel('st', '#4a5054', rough=.4, metal=.6, ground=.15); wh = mat('wh', '#d9dbd8', rough=.5, noise=.05, grime=.4); w = mat('w', '#c9b8a2', tex='teak_veneer', scale=1.1, rough=.55, sat=.7, val=.8, noise=.12, grime=.5)
    sign = mat('sign', img=gfx.tramsign(), rough=.35, noise=.03, grime=.1, emis='color'); mp = mat('mp', img=gfx.trammap(), rough=.3, noise=.03, grime=.1); dot = mat('dot', '#e8ecec', rough=.6)
    P = []; W = 4.0
    for x in (-1.93, 0, 1.93): P.append(box(.07, .09, 2.42, st, .008).at(x, .6)); P.append(box(.05, 1.35, .07, st).at(x, -.03, 2.38))
    P.append(box(.07, .09, 2.42, st, .008).at(1.93, -.5))
    # roof: shallow slab with drip edge
    P += [box(4.12, 1.6, .05, wh, .012).at(0, -.08, 2.45), box(4.16, .05, .16, st, .008).at(0, -.88, 2.4), box(4.16, .04, .12, st).at(0, .73, 2.42), box(.04, 1.56, .12, st).at(-2.06, -.07, 2.42), box(.04, 1.56, .12, st).at(2.06, -.07, 2.42)]
    P.append(quad(1.7, .13, sign, (0, 0, 1, 1)).at(-.9, -.9065, 2.415).set(uvs=2.2))
    g = lambda w_, h_, x, y, z, r=0: box(w_, .012, h_, 'g').rz(r).at(x, y, z).set(out='tram_stop_glass')
    P += [g(1.82, 2.05, -.965, .6, .2), g(1.82, 2.05, .965, .6, .2), g(.98, 2.05, 1.93, .05, .2, 90)]
    for x in (-.965, .965): P += [box(1.86, .04, .05, st).at(x, .6, .17), box(1.86, .04, .05, st).at(x, .6, 2.24)]
    P += [box(.04, 1.02, .05, st).at(1.93, .05, .17), box(.04, 1.02, .05, st).at(1.93, .05, 2.24)]
    for x in (-.965, .965): P.append(box(1.78, .002, .06, dot).at(x, .591, 1.35)) 
    P.append(box(.002, .94, .06, dot).at(1.921, .05, 1.35))
    # bench
    s_ = box(2.5, .085, .035, w, .006).at(.3, .14, .44); P += [s_, s_.inst().at(0, .1), s_.inst().at(0, .2)]
    for x in (-.7, 1.3): P.append(box(.05, .32, .04, st).at(x, .24, .4)); P.append(box(.05, .06, .42, st).at(x, .3))
    for x in (-.35, .3, .95): P.append(tube([(x, .1, .47), (x, .1, .62), (x, .34, .62), (x, .34, .47)], .012, 5, st).set(lod='drop'))
    # route map
    P += [box(.56, .03, .82, st, .008).at(.95, .575, .98).set(lod='keep'), quad(.5, .76, mp).at(.95, .5595, 1.01).set(uvs=2.2)]
    # ad panel closing the left end
    P += [box(.15, 1.3, 2.2, st, .015).at(-1.93, .02, .12), box(.1, 1.1, .12, st).at(-1.93, .02)]
    for s2 in (1, -1):
        q = quad(1.14, 1.9, 'a').rz(90*s2).at(-1.93+.0765*s2, .02, .27); q.out = 'ad'; q.lod = 'keep'; P.append(q)
    finish('tram_stop', P, 512, 250, special=dict(tram_stop_glass=lib.GLASS, ad=dict(image=gfx.poster(), pbrMetallicRoughness=dict(metallicFactor=0., roughnessFactor=.25))), aod=.35, emis=True)

@prop
def parasol():
    cl = mat('cl', '#e9e6df', tex='jogging_melange', gray=True, scale=2, rough=.85, noise=.05, grime=.35, nrm=.6, gdist=.12, bev=.001); wd = mat('wd', '#cdb79a', tex='teak_veneer', scale=1.2, rough=.5, sat=.8, val=.85); st = steel('st', '#c4c7c8', metal=1, rough=.35); con = mat('con', '#8f8f8b', tex='brushed_concrete', gray=True, rough=.85, ground=.2)
    P = [box(.52, .52, .07, con, .012), cyl(.035, .32, 8, st).at(z=.07), cyl(.021, 2.3, 8, wd, cap=(False, True)).at(z=.1).set(uvs=.6), cyl(.032, .05, 8, st).at(z=1.95)]
    n = 24; rings = [(0.02, 2.56), (.55, 2.42), (1.05, 2.27), (1.5, 2.11)]; V = []; F = []; uv = []
    def pt(j, r, z, k):
        a = 2*math.pi*j/n; rib = j % 3 == 0; s_ = .955 if not rib else 1.0; return (r*math.cos(a)*(1 if rib else .955+.0), r*math.sin(a)*(1 if rib else .955), z-(0 if rib else .035*k))
    for k, (r, z) in enumerate(rings+[(1.505, 1.93)]):
        for j in range(n):
            p = pt(j, r, z, min(k, 3)); V.append(p if k < 4 else (p[0], p[1], p[2]-(.0 if j % 3 else -.02)))
    for k in range(4):
        for j in range(n): q = (j+1) % n; F.append((k*n+j, k*n+q, (k+1)*n+q, (k+1)*n+j)[::-1] if False else ((k+1)*n+j, (k+1)*n+q, k*n+q, k*n+j)); uv += [(j/8, k*.5+.5), ((j+1)/8, k*.5+.5), ((j+1)/8, k*.5), (j/8, k*.5)]
    c = Part(V, F, cl, uv); c.out = 'cloth'; P.append(c.set(uvs=.9)); P.append(lathe([(.09, 2.545), (.05, 2.58), (.0, 2.6)], 8, wd, (False, False)))
    for i in range(8):
        a = 45*i; t = tube([(.02, 0, 2.5), (1.46, 0, 2.085)], .009, 3, wd, cap=False).rz(a); P.append(t.set(lod='drop')); P.append(tube([(.03, 0, 1.98), (.75, 0, 2.28)], .008, 3, wd, cap=False).rz(a).set(lod='drop'))
    finish('parasol', P, 512, None, special=dict(cloth=('share', [.86, .78, .62, 1], dict(doubleSided=True))), aod=.25, floor=True, proj=45)

@prop
def cafe_table():
    mb = mat('mb', '#e6e3dd', rough=.25, noise=.05, grime=.2, fn=lambda nd, mix, m, S, X: dict(color=mix(nd('ShaderNodeMapRange', inp={0: nd('ShaderNodeTexNoise', inp={0: X['obj'], 'Scale': 5., 'Detail': 9., 'Roughness': .7, 'Distortion': 1.6}).outputs[0], 1: .52, 2: .6, 3: 0., 4: .35}).outputs[0], S['color'], lin('#7d7c7c')))); st = steel('st', '#2b2f31', rough=.45, metal=.5, ground=.15); br = steel('br', '#a9824a', metal=1, rough=.35)
    P = [lathe([(.352, .73), (.349, .738), (0, .74)], 22, mb, (False, False)).set(uvs=1.3), lathe([(.02, .7), (.35, .705), (.354, .731)], 22, br, (False, False)), lathe([(.2, 0), (.2, .015), (.07, .045), (.03, .09), (.026, .62), (.06, .7), (.16, .704)], 12, st, (False, False))]
    finish('cafe_table', P, 256, None, aod=.15)

@prop
def cafe_chair():
    st = steel('st', '#22282a', rough=.42, metal=.4, ground=.15); w = mat('w', '#d9bd92', tex='teak_veneer', scale=1.4, rough=.45, sat=.9, val=.95, noise=.12, nscale=6, grime=.45)
    P = []
    def bar(x, a, b, w_=.024, t=.01): return tube([(x, *a), (x, *b)], w_/2*1.414, 4, st, up=(0, 1, 0), flat=1.0).warp(lambda X, Y, Z: (x+(X-x)*t/w_, Y, Z))
    A = tube([(.19, -.215, .012), (.19, .13, .5), (.19, .245, .86)], .0155, 6, st, up=(1, 0, 0), flat=.7); B = tube([(.165, .23, .012), (.165, -.2, .455)], .0155, 6, st, up=(1, 0, 0), flat=.7); S_ = tube([(.176, -.21, .447), (.176, .17, .447)], .013, 4, st, up=(1, 0, 0), flat=.7)
    P += [A, A.inst().at(-.38), B, B.inst().at(-.33), S_, S_.inst().at(-.352)]
    for y, z, x in ((-.15, .1, .19), (.18, .064, .165), (.24, .84, .19)): P.append(tube([(-x, y, z), (x, y, z)], .009, 5, st))
    s_ = box(.4, .052, .016, w, .004).at(0, -.18, .455); P.append(s_); P += [s_.inst().at(0, .0655*i) for i in range(1, 6)]
    k = box(.4, .055, .014, w, .004).rx(73).at(0, .205, .71); P += [k, k.inst().at(0, .029, .09), k.inst().at(0, -.029, -.09)]
    finish('cafe_chair', P, 512, 170, aod=.12)

@prop
def chalkboard():
    w = mat('w', '#fff3e2', tex='oak_veneer_01', sat=.8, scale=1.2, rough=.55, noise=.12, grime=.45, ground=.15); b = mat('b', img=gfx.chalk(), rough=.85, noise=.06, grime=.15); st = steel('st', '#9b9b98', metal=1)
    P = []; W, H = .62, 1.12
    def leaf(s_):
        L = [box(.05, .024, H, w, .004).at(-W/2+.025), box(.05, .024, H, w, .004).at(W/2-.025), box(W-.1, .022, .055, w).at(z=H-.055), box(W-.1, .022, .055, w).at(z=.13), quad(W-.1, H-.24, b).at(0, -.004, .185).set(uvs=1.6)]
        return L
    a = leaf(0); P += [p.rx(-12).at(0, -.235) for p in a]; P += [p.inst().rz(180) for p in a]; P.append(tube([(-W/2+.02, 0, H*.985), (W/2-.02, 0, H*.985)], .01, 5, st))
    finish('chalkboard', P, 512, None, aod=.12)

@prop
def rooftop_vent():
    gal = steel('gal', '#a7abac', metal=.9, rough=.45, spots=.18, scol='#7c5a3e', wear=.2, ground=.25)
    def slits(nd, mix, m, S, X):
        s = nd('ShaderNodeSeparateXYZ', inp={0: X['obj']}); a = m('ARCTAN2', s.outputs[1], s.outputs[0]); t = m('FRACT', m('ADD', m('MULTIPLY', a, 18/(2*math.pi)), m('MULTIPLY', s.outputs[2], 3.2)))
        h = nd('ShaderNodeMapRange', inp={0: t, 1: 0., 2: .8, 3: 0., 4: 1.}).outputs[0]; g = nd('ShaderNodeMapRange', inp={0: t, 1: .78, 2: .84, 3: 0., 4: .9}).outputs[0]
        return dict(color=mix(g, S['color'], lin('#1a1a1a')), normal=nd('ShaderNodeBump', inp={'Strength': 1., 'Distance': .02, 'Height': h, 'Normal': S['normal']}).outputs[0])
    tb = mat('tb', '#b3b7b8', metal=.9, rough=.4, noise=.08, grime=.3, fn=slits)
    P = [box(.62, .62, .06, gal, .008), box(.5, .5, .28, gal, .01).at(z=.06), lathe([(.25, .34), (.19, .4), (.17, .42), (.17, .56)], 14, gal, (False, False))]
    pr = [(.19, .55)]+[(.17+.13*math.sin(R(180*i/6)), .57+.36*i/6) for i in range(0, 7)]
    P += [lathe([(.17, .555), (.2, .56), (.2, .58)], 14, gal, (False, False)), lathe(pr[1:], 16, tb, (False, False)).set(uvs=1.4), lathe([(.19, .92), (.185, .945), (.05, .975), (0, .98)], 14, gal, (False, False))]
    finish('rooftop_vent', P, 512, None, aod=.15)

@prop
def water_tank():
    w = mat('w', '#b9a894', tex='weathered_planks', scale=.55, rough=.82, noise=.22, nscale=1.2, grime=.45, spots=.2, val=1.35, sat=.75, bev=.01); st = steel('st', '#4c4742', rough=.65, metal=.4, spots=.45, scol='#6d4026', ground=.0, bev=.01); hoop = steel('hoop', '#6b6058', rough=.6, metal=.5, spots=.4, scol='#74442a', bev=.01); rf = mat('rf', '#7d8182', rough=.6, metal=.3, noise=.15, spots=.35, scol='#6f4a34', bev=.01)
    n = 20; z0 = 2.2; h = 2.6; P = [lathe([(1.3, z0), (1.22, z0+h)], n, w, (False, False)).set(lod='keep'), lathe([(0, z0+.01), (1.3, z0)], n, w, (False, False)).set(lod='drop', uvs=.4), lathe([(1.36, z0+h-.03), (1.36, z0+h+.03), (.12, z0+h+.72), (0, z0+h+.76)], n, rf, (False, False)), lathe([(1.2, z0+h-.04), (1.36, z0+h-.03)], n, rf, (False, False)).set(lod='drop')]
    for i, f in enumerate((.05, .2, .36, .54, .74, .93)):
        r = 1.3-.08*f+.012; P.append(lathe([(r, z0+h*f-.03), (r, z0+h*f+.03)], n, hoop, (False, False)).set(lod='drop'))
    b = box(2.6, .14, .2, st).at(0, -.8, 1.92); P += [b, b.inst().at(0, .8), b.inst().at(0, 1.6)]; j = box(2.5, .09, .08, w).rz(90).at(-1.05, 0, 2.12); P += [j]+[j.inst().at(.42*i) for i in range(1, 6)]
    L = box(.13, .13, 1.95, st).at(-.95, -.95); P += [L]+[L.inst().at(a, b) for a, b in ((1.9, 0), (0, 1.9), (1.9, 1.9))]
    x = tube([(-.95, -.95, .15), (.95, -.95, 1.8)], .028, 4, st, cap=False); 
    for k in range(4): P += [(x if k == 0 else x.inst().rz(90*k)), x.inst().sc(-1, 1, 1).rz(90*k)]
    f = box(.32, .32, .04, st).at(-.95, -.95); P += [f]+[f.inst().at(a, b) for a, b in ((1.9, 0), (0, 1.9), (1.9, 1.9))]
    P += [box(.05, .04, 3.0, st).at(-.2, -1.4, 1.95), box(.05, .04, 3.0, st).at(.2, -1.4, 1.95)]; r_ = box(.4, .025, .025, st).at(0, -1.4, 2.1); P += [r_.set(lod='drop')]+[r_.inst().at(z=.3*i).set(lod='drop') for i in range(1, 10)]
    P.append(tube([(.5, 0, 0), (.5, 0, 2.1)], .06, 6, st, cap=False))
    finish('water_tank', P, 512, 170, aod=.5)

@prop
def hoop():
    st = steel('st', '#3b4347', rough=.5, metal=.4, ground=.25); bd = mat('bd', img=gfx.backboard(), rough=.35, noise=.05, grime=.25, bev=.006); o = mat('o', '#d9481c', rough=.4, metal=.2, noise=.06, wear=.4, wcol='#6d5a50'); fr = mat('fr', '#cfd3d4', rough=.4, noise=.05); pad = mat('pad', '#1d3f73', rough=.6, noise=.06, bump=.1)
    by = -1.2; P = [lathe([(.085, 0), (.085, 2.9), (.08, 3.0)], 12, st, (False, True)).set(uvs=.5), box(.4, .4, .03, st, .006), box(.26, .26, 1.7, pad, .04, 2).at(z=.12).set(uvs=.7)]
    P += [tube([(0, 0, 2.85), (0, -.25, 3.3), (0, by+.1, 3.42)], .05, 8, st, up=(1, 0, 0)), tube([(0, -.02, 2.3), (0, by+.1, 3.1)], .035, 6, st, up=(1, 0, 0)), box(.5, .05, .06, st).at(0, by+.075, 3.39), box(.5, .05, .06, st).at(0, by+.075, 3.07), box(.06, .05, .5, st).at(-.22, by+.075, 3.0), box(.06, .05, .5, st).at(.22, by+.075, 3.0)]
    P += [open_box(1.8, .04, 1.05, fr, 'xXzZY').at(0, by+.025, 2.9), quad(1.8, 1.05, bd).at(0, by+.005, 2.9).set(uvs=1.2)]
    ry = by-.151-.2286; ring = tube([(.2376*math.cos(2*math.pi*i/20), .2376*math.sin(2*math.pi*i/20), 0) for i in range(20)], .009, 6, o, closed=True).at(0, ry, 3.05); P += [ring, box(.18, .16, .02, o).at(0, by-.075, 3.03), box(.2, .012, .14, o).at(0, by-.002, 2.94)]
    V = []; F = []; uv = []; n = 12; rr = [(.236, 3.045), (.19, 2.93), (.155, 2.8), (.15, 2.64)]
    for r, z in rr: V += [(r*math.cos(2*math.pi*i/n), ry+r*math.sin(2*math.pi*i/n), z) for i in range(n)]
    for k in range(3):
        for i in range(n): q = (i+1) % n; F.append(((k+1)*n+i, (k+1)*n+q, k*n+q, k*n+i)); uv += [(i, 1-(k+1)/3), (i+1, 1-(k+1)/3), (i+1, 1-k/3), (i, 1-k/3)]
    net = Part(V, F, 'n', uv); net.out = 'hoop_net'; P.append(net)
    print('NOTE rim centre x 0 y 3.05 z', -ry); finish('hoop', P, 512, 210, special=dict(hoop_net=dict(image=gfx.net(), alphaMode='MASK', alphaCutoff=.4, doubleSided=True, pbrMetallicRoughness=dict(metallicFactor=0., roughnessFactor=.8))), aod=.2)

def ballmesh(r, n):
    """sphere made of six curved squares, each with its own cell of a 3 x 2 atlas"""
    fr = [((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (1, 0, 0), (0, -1, 0))]
    pad = .012; V = []; F = []; uv = []
    def d(f, a, b): c, u, v = (np.array(q, float) for q in fr[f]); q = c+u*np.tan((a*2-1)*np.pi/4)[..., None]+v*np.tan((b*2-1)*np.pi/4)[..., None]; return q/np.linalg.norm(q, axis=-1, keepdims=True)
    cell = lambda f: ((f % 3)/3+pad, (f//3)/2+pad, 1/3-2*pad, .5-2*pad)
    for f in range(6):
        o = len(V); x0, y0, w, h = cell(f)
        for j in range(n+1):
            for i in range(n+1): V.append(d(f, np.array(i/n), np.array(j/n))*r)
        for j in range(n):
            for i in range(n):
                F.append((o+j*(n+1)+i, o+j*(n+1)+i+1, o+(j+1)*(n+1)+i+1, o+(j+1)*(n+1)+i)); uv += [(x0+w*a/n, y0+h*b/n) for a, b in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
    p = Part(V, F, 'x', uv); p.atlas = p.uv; nr = []
    for q in p.F: nr += [p.V[i]/r for i in q]
    p.nrm = np.array(nr); return p, d, cell

def ballprop(name, r, n, S, fn):
    """fn(directions) -> colour(linear), rough, height(m)"""
    p, d, cell = ballmesh(r, n); ss = 3; N = S*ss; g = (np.arange(N)+.5)/N; U, V = np.meshgrid(g, g); fc = np.minimum((U*3).astype(int), 2)+3*np.minimum((V*2).astype(int), 1); col = np.zeros((N, N, 3)); ro = np.zeros((N, N, 1)); nm = np.zeros((N, N, 3)); e = 1.2/N
    for f in range(6):
        m = fc == f; x0, y0, w, h = cell(f); a = (U[m]-x0)/w; b = (V[m]-y0)/h; D = d(f, a, b); c, rg, H = fn(D); col[m] = c; ro[m] = rg[:, None]
        Du = d(f, a+e/w, b); Dv = d(f, a, b+e/h); hu = (fn(Du)[2]-H)/(np.linalg.norm(Du-D, axis=1)*r); hv = (fn(Dv)[2]-H)/(np.linalg.norm(Dv-D, axis=1)*r); q = np.stack([-hu, -hv, np.ones_like(hu)], 1); nm[m] = q/np.linalg.norm(q, axis=1)[:, None]
    dn = lambda a: a.reshape(S, ss, S, ss, -1).mean((1, 3)); nn = dn(nm); nn /= np.linalg.norm(nn, axis=2)[..., None]
    I = dict(color=dn(col), rough=dn(ro), metal=np.zeros((S, S, 1)), ao=np.ones((S, S, 1)), normal=nn*.5+.5); p.V = p.V+np.array([0, 0, r]); g_ = lib.Glb(name); lib.pbr(g_, name, I, q=(84, 84, 70), osize=S//2); g_.node('lod0', lib.mesh_groups([p], name, 180)); g_.save(lib.OUT+name+'.glb'); print('DONE', name, g_.tris, 'KB', os.path.getsize(lib.OUT+name+'.glb')//1024)

def smoothn(D, f, seed):
    """cheap smooth noise on directions"""
    r = np.random.RandomState(seed); s = 0
    for _ in range(6): k = r.normal(size=3)*f; s = s+np.sin(D @ k+r.uniform(0, 6.28))
    return s/6

@prop
def ball():
    r = .12
    def fn(D):
        x, y, z = D[:, 0], D[:, 1], D[:, 2]; k = np.abs(np.sqrt((x/.58)**2+(z/.86)**2+1e-9)-1)*.62; d_ = np.minimum(np.minimum(np.abs(x), np.abs(z)), k); w = .022; t = np.clip((d_-w)/.012, 0, 1); t = t*t*(3-2*t)
        a = np.array(lib.lin('#b4531f')[:3]); b = np.array(lib.lin('#1c1512')[:3]); n = 1+.16*smoothn(D, 5, 1)+.08*smoothn(D, 22, 2); peb = (np.sin(D @ np.array([170, 60, 20.]))*np.sin(D @ np.array([-40, 160, 50.]))*np.sin(D @ np.array([30, -50, 165.])))
        return (a*(1-t[:, None])*0+b*(1-t[:, None])+a*t[:, None]*n[:, None]*(1+.12*peb[:, None])), .62-.1*n*t+.12*(1-t), .0011*t+.00022*peb*t
    ballprop('ball', r, 6, 384, fn)

@prop
def football():
    g = (1+5**.5)/2; ic = np.array([(0, a, b*g) for a in (1, -1) for b in (1, -1)]+[(a, b*g, 0) for a in (1, -1) for b in (1, -1)]+[(b*g, 0, a) for a in (1, -1) for b in (1, -1)], float); ic /= np.linalg.norm(ic, axis=1)[:, None]
    hx = []
    for i in range(12):
        for j in range(i):
            for k in range(j):
                if ic[i]@ic[j] > .4 and ic[j]@ic[k] > .4 and ic[i]@ic[k] > .4: q = ic[i]+ic[j]+ic[k]; hx.append(q/np.linalg.norm(q))
    C = np.concatenate([ic/2.32744, np.array(hx)/2.26728])*2.32744; q = Matrix.Rotation(.5, 3, 'X') @ Matrix.Rotation(.3, 3, 'Z'); C = C @ np.array(q).T
    def fn(D):
        s = np.sort(D @ C.T, axis=1); f = np.argmax(D @ C.T, axis=1); d_ = s[:, -1]-s[:, -2]; t = np.clip((d_-.012)/.03, 0, 1); t = t*(2-t); pent = f < 12; n = 1+.07*smoothn(D, 4, 3)+.05*smoothn(D, 14, 4)
        c = np.where(pent[:, None], np.array(lib.lin('#20262b')[:3]), np.array(lib.lin('#e2e0da')[:3]))*n[:, None]; dirt = np.clip(smoothn(D, 6, 9)-.25, 0, 1)[:, None]*.5; c = c*(1-dirt)+np.array(lib.lin('#7d6b50')[:3])*dirt; c = c*(.35+.65*np.clip(d_/.02, 0, 1)[:, None]); return c, .42+.1*(1-t), .0016*t
    ballprop('football', .11, 6, 384, fn)

@prop
def food_cart():
    red = mat('red', '#b5402c', rough=.4, noise=.07, wear=.4, wcol='#c9b9a4', grime=.45, ground=.25, bev=.008); ss = steel('ss', '#b9bdbe', metal=1, rough=.32, bump=.1); w = mat('w', '#fff3e2', tex='oak_veneer_01', sat=.75, scale=1.1, rough=.5, noise=.12, grime=.4); dk = steel('dk', '#2a2d2e', rough=.5)
    cv = mat('cv', img=gfx.awning(), rough=.85, noise=.05, grime=.25); sg = mat('sg', img=gfx.cartsign(), rough=.45, noise=.04, grime=.2); mn = mat('mn', img=gfx.cartmenu(), rough=.8, noise=.04, grime=.1); rub = mat('rub', '#1d1d1d', rough=.8)
    P = [box(2.1, .85, .62, red, .015).at(z=.34), box(2.16, .91, .035, w, .006).at(z=.96), box(2.06, .81, .025, dk).at(z=.32)]
    P += [box(2.02, .012, .05, w).at(0, -.43, .9), box(2.02, .012, .05, w).at(0, -.43, .36), quad(1.5, .42, sg).at(0, -.4275, .44).set(uvs=2.4)]
    # wheels: two big spoked ones, two small ones and a push handle
    rim = lathe([(.27, -.02), (.3, -.02), (.3, .02), (.27, .02), (.27, -.02)], 20, rub, (False, False)).rx(90); hub = cyl(.035, .1, 8, dk).rx(90).at(0, .05); sp = tube([(0, 0, 0), (.275, 0, 0)], .008, 4, dk, cap=False)
    wh = [rim, hub]+[sp if i == 0 else sp.inst().ry(45*i) for i in range(8)]
    for x, y in ((-.62, -.47), (-.62, .47)):
        for p in wh: P.append((p.inst() if (x, y) != (-.62, -.47) else p.inst()).at(x, y, .3))
    for p in wh: p.V = p.V+np.array([-.62, -.47, .3]) if False else p.V
    P = [p for p in P]; base = wh; 
    P = [p for p in P if p.dup not in base]+[p.at(-.62, -.47, .3) for p in base]; P += [p.inst().at(0, .94, 0) for p in base]
    s = lathe([(.075, -.018), (.09, -.018), (.09, .018), (.0, .018)], 12, rub, (True, False)).rx(90); P += [s.at(.78, -.3, .09), s.inst().at(0, .6)]; f = box(.05, .04, .2, dk).at(.78, -.3, .13); P += [f, f.inst().at(0, .6)]
    P.append(tube([(1.05, -.32, .85), (1.28, -.32, .9), (1.32, -.32, .9), (1.32, .32, .9), (1.28, .32, .9), (1.05, .32, .85)], .016, 6, ss))
    # frame, awning
    po = tube([(-.98, -.38, .99), (-.98, -.38, 2.2)], .017, 6, ss, cap=False); P += [po, po.inst().at(1.96), po.inst().at(0, .76), po.inst().at(1.96, .76)]
    n = 14; V = []; F = []; uv = []; X = np.linspace(-1.2, 1.2, n+1); pr = [(.62, 2.08), (.62, 2.2), (0, 2.5), (-.72, 2.2), (-.72, 2.08)]
    L = [0]; 
    for a, b in zip(pr, pr[1:]): L.append(L[-1]+math.dist(a, b))
    for k, (y, z) in enumerate(pr):
        for i, x in enumerate(X): V.append((x, y, z-(.0 if 0 < k < 4 else 0)-(.03*math.sin(math.pi*((i/n*14) % 1)) if 0 else 0)))
    for k in range(4):
        for i in range(n): a = k*(n+1)+i; F.append((a+1, a, a+n+1, a+n+2)); uv += [((i+1)/n, L[k]/L[-1]), (i/n, L[k]/L[-1]), (i/n, L[k+1]/L[-1]), ((i+1)/n, L[k+1]/L[-1])]
    top = Part(V, F, cv, uv); low = Part([(x, y, z-.012) for x, y, z in V], [f[::-1] for f in F], cv, np.concatenate([np.array(uv[i*4:i*4+4])[::-1] for i in range(len(F))])).set(uvs=.6); P += [top.set(uvs=1.1, lod='keep'), low.set(lod='drop')]
    # scallops
    V = []; F = []; uv = []
    for y, s_ in ((-.721, 1), (.621, -1)):
        for i in range(n):
            o = len(V); x0, x1 = X[i], X[i+1]; xs = [x0, x0+(x1-x0)*.2, (x0+x1)/2, x1-(x1-x0)*.2, x1]; zs = [2.08, 2.03, 2.012, 2.03, 2.08]
            V += [(a, y, b) for a, b in zip(xs, zs)]; f = (o, o+1, o+2, o+3, o+4); u = [((a+1.2)/2.4, .02+(b-2.01)*.3) for a, b in zip(xs, zs)]; F.append(f if s_ > 0 else f[::-1]); uv += u if s_ > 0 else u[::-1]
    P.append(Part(V, F, cv, uv).set(lod='drop', uvs=.8))
    for x in (-.98, .98): 
        for sy in (1, -1): g = Part([(x*1.224, .62*sy-.05, 2.2), (x*1.224, -.05, 2.5), (x*1.224, -.05, 2.2)], [(0, 1, 2)], cv, [(0, .1), (.06, .1), (.06, .3)]); P += [g, Part(g.V, [(2, 1, 0)], cv, [(0, .1), (.06, .1), (.06, .3)])]
    P.append(tube([(-1.18, -.05, 2.47), (1.18, -.05, 2.47)], .014, 5, ss)); 
    for y in (-.7, .6): P.append(tube([(-1.19, y, 2.19), (1.19, y, 2.19)], .013, 5, ss))
    # worktop: grill, pots, glass, bottles, buns, cups, menu
    P += [box(.62, .5, .13, ss, .01).at(-.6, .1, .99), box(.56, .42, .015, dk, .004).at(-.6, .1, 1.12)]
    bun = ph('hamburger_buns'); hb = [x for x in bun if x.name.endswith('01')][0]
    for x in bun:
        if x != hb: x.hide_render = True
    ground([hb]); hb.data.transform(Matrix.Scale(1.0, 4)); bl = lowof(hb, 64, .006).set(uvs=2.5); T0 = (-.78, .0, 1.137); hb.data.transform(Matrix.Translation(T0)); bl.at(*T0); P.append(bl)
    rr = random.Random(5)
    for i in range(1, 14):
        x, y = (-.78+.13*(i % 4), .0+.125*(i//4)) if i < 12 else (.05+.12*(i-12), .2); P.append(bl.inst().at(-T0[0], -T0[1], -T0[2]).rz(rr.randint(0, 360)).at(x, y, 1.137 if i < 12 else 1.02))
    tr = box(.46, .3, .02, ss, .004).at(.12, .18, .995); P.append(tr)
    for i in range(6): P.append(bl.inst().at(-T0[0], -T0[1], -T0[2]).rz(50*i).at(-.02+.125*(i % 3), .12+.12*(i//3), 1.018))
    pot = [lathe([(.13, 0), (.135, .02), (.135, .2), (.142, .205)], 14, ss, (False, False)).at(.62, .16, .995), lathe([(.142, .2), (.1, .225), (.02, .235), (.02, .26), (0, .262)], 14, ss, (False, False)).at(.62, .16, .995)]; P += pot+[p.inst().at(.27, 0, 0) for p in pot]
    for i, c in enumerate(('#c23b22', '#d9a514', '#e9e2cf', '#4d7a3a')): m_ = mat('b%d' % i, c, rough=.35, noise=.03, grime=.2); P.append(lathe([(.028, 0), (.03, .01), (.03, .12), (.022, .145), (.006, .19), (0, .19)], 8, m_, (False, False)).at(-.18+.075*i, -.3, .995).set(uvs=1.4))
    cu = mat('cu', '#e8e2d4', rough=.7, noise=.04, grime=.4); P += [lathe([(.03, 0), (.043, .3)], 10, cu, (False, True)).at(.98-.12*i, -.28, .995) for i in range(2)]
    nap = box(.13, .1, .11, ss, .008).at(.55, -.3, .995); P += [nap, box(.1, .07, .02, cu).at(.55, -.3, 1.105)]
    P += [box(.5, .03, .62, w, .006).at(.0, .39, 1.45), quad(.44, .56, mn).at(0, .3735, 1.48).set(uvs=2.2)]
    b = lathe([(.018, 0), (.02, -.02), (.045, -.06), (.05, -.09), (.03, -.12), (0, -.125)][::-1], 8, mat('bulb', '#fff1cf', rough=.2, noise=0, grime=0, emis='#ffd28a'), (False, False)); 
    for i in range(6): P.append((b if i == 0 else b.inst().at(1.05, .69, -2.18)).at(-1.05+.42*i, -.69, 2.18)) if i else P.append(b.at(-1.05, -.69, 2.18))
    g = lambda w_, d_, h_, x, y, z, r=0: box(w_, d_, h_, 'g').rx(r).at(x, y, z).set(out='food_cart_glass')
    P += [g(1.1, .008, .3, -.55, -.24, .995, 0), g(1.1, .22, .008, -.55, -.13, 1.29)]
    P += [box(.02, .24, .3, ss).at(-1.11+.0, -.13, .995), box(.02, .24, .3, ss).at(.01, -.13, .995)]
    P += [cyl(.13, .42, 14, mat('gas', '#3f6e8c', rough=.45, wear=.3, grime=.5), bevel=.04).at(.45, .15, .0)] if False else []
    finish('food_cart', P, 1024, 640, special=dict(food_cart_glass=lib.GLASS), aod=.25, emis=True, q=(78, 76, 66))
