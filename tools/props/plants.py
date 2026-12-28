from lib import *
import lib, gfx, leaves
from street import steel
prop = lib.prop

def radii(P, par, r0, tip=.011, e=2.35):
    n = len(P); ch = [[] for _ in range(n)]
    for i, p in enumerate(par):
        if p >= 0: ch[p].append(i)
    R = np.zeros(n)
    for i in range(n-1, -1, -1): R[i] = tip if not ch[i] else sum(R[c]**e for c in ch[i])**(1/e)
    k = math.log(r0/tip)/math.log(max(R[0]/tip, 1.01)); R = tip*(R/tip)**k; return R, ch

def wood(P, par, R, ch, rmin, sides, flare=.75, vs=1.1, skip=1):
    """branch chains -> tubes; children start inside their parent"""
    V = []; F = []; uv = []; st = [(0, None)]
    while st:
        i, pr = st.pop(); chain = [pr] if pr is not None else []; k = i; rs = [min(R[pr]*.92, R[i]*1.25)] if pr is not None else []
        while True:
            chain.append(k); rs.append(R[k]); c = [x for x in ch[k] if R[x] >= rmin]
            if not c: break
            c.sort(key=lambda x: -R[x]); st += [(x, k) for x in c[1:]]; k = c[0]
        if len(chain) < 2: continue
        idx = [0]+[q for q in range(1, len(chain)-1) if q % skip == 0 or q == 1]+[len(chain)-1]; idx = sorted(set(idx)); pts = np.array([P[chain[q]] for q in idx]); rr = np.array([rs[q] for q in idx]); n = sides(rr[min(1, len(rr)-1)])
        if pr is None: z = pts[:, 2]-pts[0, 2]; rr = rr*(1+flare*np.exp(-z/.22))
        rr[-1] *= .5; T = np.gradient(pts, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]; x = np.array([1., 0, 0]) if abs(T[0][0]) < .9 else np.array([0, 1., 0]); o = len(V); L = 0; rep = max(1, round(2*math.pi*rr[min(1, len(rr)-1)]/vs))
        for a in range(len(pts)):
            x = x-T[a]*x.dot(T[a]); x /= np.linalg.norm(x); y = np.cross(T[a], x); L += np.linalg.norm(pts[a]-pts[a-1]) if a else 0
            for j in range(n+1):
                t = 2*math.pi*j/n; lob = 1+(.16*math.sin(5*t+1)*math.exp(-(pts[a][2]-pts[0][2])/.18) if pr is None else 0); V.append((pts[a]+(x*math.cos(t)+y*math.sin(t))*rr[a]*lob, (x*math.cos(t)+y*math.sin(t)), j/n*rep, L/vs))
        for a in range(len(pts)-1):
            for j in range(n): q = o+a*(n+1)+j; F.append((q, q+1, q+n+2, q+n+1))
    p = Part([v[0] for v in V], F, 'bark', [(V[i][2], V[i][3]) for f in F for i in f]); p.nrm = np.array([V[i][1] for f in F for i in f]); p.atlas = p.uv; p.out = 'bark'; return p

def cards(items, cells, C, Rc, ao=(.72, 1.), bend=.22, seed=1, flat=.55, zlo=None, tint=.10, upn=.5):
    """items: (centre-or-base point, dir up the card, facing normal, size, anchored?) -> leaf part with soft normals and inner darkening"""
    r = np.random.RandomState(seed); nx, ny = cells; V = []; F = []; uv = []; nr = []; cl = []; C = np.array(C); Rc = np.array(Rc)
    for p, d, n, s, base in items:
        d = d/np.linalg.norm(d); n = n-d*n.dot(d); n /= max(np.linalg.norm(n), 1e-6); x = np.cross(d, n); c = r.randint(nx*ny); u0, v0 = (c % nx)/nx, 1-(c//nx+1)/ny; e = .004; o = len(V); b0 = p if base else p-d*s*.5; fl = r.rand() < .5; t = 1+r.normal(size=3)*np.array([tint, tint*.6, tint*.7]); t = t*(1-tint*.8)*(1+r.normal()*tint*.7)
        for j in (0, 1):
            for i in (0, 1):
                q = b0+x*(i-.5)*s+d*j*s-n*bend*s*(((i+j) % 2)-.5)*1.0; V.append(q)
        F.append((o, o+1, o+3, o+2)); g = [(i+(1-2*i)*e*nx, j+(1-2*j)*e*ny) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]; uv += [(u0+((1-a) if fl else a)/nx, v0+b/ny) for a, b in g]
        for k in (o, o+1, o+3, o+2):
            q = V[k]; w = (q-C)/Rc; rho = np.linalg.norm(w); m = w/Rc; m = m/max(np.linalg.norm(m), 1e-6)*flat+n*(1-flat)*.9+np.array([0, 0, upn]); nr.append(m/np.linalg.norm(m)); a = np.clip((rho-.35)/.62, 0, 1); a = a*a*(3-2*a); h = np.clip((w[2]+1.0)/1.5, 0, 1); cl.append(np.clip((ao[0]+(ao[1]-ao[0])*a)*(.86+.14*h)*t, 0, 1))
    p = Part(V, F, 'leaf', uv); p.nrm = np.array(nr); p.col = np.array(cl); p.atlas = p.uv; p.out = 'leaf'; return twoside(p)

def twoside(p):
    """add the reversed faces on the same vertices, normals unchanged (so no double-sided material is needed)"""
    rv = lambda a: np.concatenate([a]+[a.reshape(-1, 4, a.shape[1])[:, ::-1].reshape(-1, a.shape[1])]); p.uv = rv(p.uv); p.nrm = rv(p.nrm); p.atlas = p.uv
    if p.col is not None: p.col = rv(p.col)
    p.F = p.F+[f[::-1] for f in p.F]; return p

def barkset(tex, n=256, val=1., sat=1., tint=(1, 1, 1), nq=70, acg=False):
    import glob
    if acg: a, b = glob.glob(SRC+f'acg/{tex}/*_Color.jpg')[0], glob.glob(SRC+f'acg/{tex}/*_NormalGL.jpg')[0]
    else: a, b = SRC+f'tex/{tex}/diff.jpg', SRC+f'tex/{tex}/nor.jpg'
    c = np.asarray(Image.open(a).convert('RGB').resize((n, n), Image.LANCZOS), float); g = c.mean(2, keepdims=True); c = np.clip((g+(c-g)*sat)*val*np.array(tint), 0, 255).astype('u1'); return jpg(Image.fromarray(c), 78), jpg(Image.open(b).convert('RGB').resize((n, n), Image.LANCZOS), nq, 0)

def picture(parts, leafim, barkim, name, size, C, half, zmax):
    """orthographic pictures of the finished tree, front and side -> RGBA sheet two cells wide"""
    sc = bpy.data.scenes.new('bill'); old = bpy.context.window.scene; bpy.context.window.scene = sc; sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 96; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.world = bpy.data.worlds.new('bw'); ob = []
    lp = f'{WORK}bl_{name}_{os.getpid()}.png'; bp = lp[:-4]+'b.jpg'; leafim.save(lp); open(bp, 'wb').write(barkim)
    for p in parts:
        me = bpy.data.meshes.new('b'); me.from_pydata([tuple(v) for v in p.V], [], p.F); me.uv_layers.new(name='uv').data.foreach_set('uv', p.uv.astype('f').ravel()); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); nz = p.nrm[:, 2:]; li = (.175*(1+nz)+np.where(nz > 0, .225+.482*nz, .225*(1+nz)))/.93   # soft sky and all-round sun, so that the flat picture keeps the shading of the tree
        ca.data.foreach_set('color', np.concatenate([(p.col if p.col is not None else np.full((len(p.uv), 3), .9))*li, np.ones((len(p.uv), 1))], 1).astype('f').ravel())
        m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; K = nt.links; N.clear(); t = N.new('ShaderNodeTexImage'); t.image = lib._img(lp if p.out == 'leaf' else bp); a = N.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; K.new(t.outputs[0], x.inputs[6]); K.new(a.outputs[0], x.inputs[7]); e = N.new('ShaderNodeEmission'); K.new(x.outputs[2], e.inputs[0]); o = N.new('ShaderNodeOutputMaterial'); g = N.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .4; K.new(t.outputs[1], g.inputs[0]); tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); K.new(g.outputs[0], mx.inputs[0]); K.new(tr.outputs[0], mx.inputs[1]); K.new(e.outputs[0], mx.inputs[2]); K.new(mx.outputs[0] if p.out == 'leaf' else e.outputs[0], o.inputs[0]); me.materials.append(m); q = bpy.data.objects.new('b', me); sc.collection.objects.link(q); ob.append(q)
    W, H = size; ims = []
    for k in (0, 1):
        cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = max(2*half, zmax); cd.clip_end = 200; cam = bpy.data.objects.new('c', cd); cam.rotation_euler = (math.pi/2, 0, math.pi/2*k); cam.location = (C[0], C[1]-60, zmax/2) if k == 0 else (C[0]+60, C[1], zmax/2); sc.collection.objects.link(cam); sc.camera = cam
        asp = 2*half/zmax; rx, ry = (int(W*2), int(H*2)); sc.render.resolution_x = rx; sc.render.resolution_y = ry; sc.render.pixel_aspect_x = asp*ry/rx if asp*ry/rx >= 1 else 1; sc.render.pixel_aspect_y = 1 if asp*ry/rx >= 1 else rx/(asp*ry); sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = lp[:-4]+f'r{k}.png'
        # blender fits ortho_scale to the larger of the two real extents
        cd.ortho_scale = max(2*half, zmax)/(1 if True else 1); bpy.ops.render.render(write_still=True, scene=sc.name); ims.append(Image.open(sc.render.filepath).convert('RGBA'))
    s = Image.new('RGBA', (W*4, H*2)); s.paste(ims[0], (0, 0)); s.paste(ims[1], (W*2, 0)); s = leaves.shrink(s, (W*2, H), 1.35); bpy.context.window.scene = old
    for q in list(sc.collection.objects): bpy.data.objects.remove(q)
    for f in (lp, bp, lp[:-4]+'r0.png', lp[:-4]+'r1.png'): os.remove(f)
    return s

def write_tree(name, lods, leafim, bark, size=(256, 256), up=.45, cut=.4, lean=None):
    """lods: from close by to far away; the last step, a picture of the whole tree on two crossed cards, is made here"""
    lod0 = lods[0]; V = np.concatenate([p.V for p in lod0]); half = max(np.abs(V[:, 0]).max(), np.abs(V[:, 1]).max())*1.01; zmax = V[:, 2].max()*1.01
    bill = picture(lod0, leafim, bark[0], name, size, (0, 0), half, zmax); bp = []
    for k in (0, 1):
        for s in (1, -1):
            x = np.array([1., 0, 0]) if k == 0 else np.array([0, 1., 0]); n = np.array([0, -1., 0]) if k == 0 else np.array([1., 0, 0])
            # a leaning trunk: the side picture follows the lean up to the crown, so that both trunks meet
            Z = [(0, 0.), (lean[1], lean[0]), (zmax, lean[0])] if lean and k else [(0, 0.), (zmax, 0.)]
            for (z0, o0), (z1, o1) in zip(Z, Z[1:]):
                a, b = np.array([o0, 0, z0]), np.array([o1, 0, z1]); q = [a-x*half, a+x*half, b+x*half, b-x*half]; tv = lambda z: .003+.994*z/zmax; uv = [(k/2+.002, tv(z0)), (k/2+.498, tv(z0)), (k/2+.498, tv(z1)), (k/2+.002, tv(z1))]; nr = [(-x*.3 if i in (0, 3) else x*.3)+n*s*.08+np.array([0, 0, 1.]) for i in range(4)]; f = (0, 1, 2, 3) if s > 0 else (3, 2, 1, 0); p = Part(q, [f], name, [uv[i] for i in f]); p.nrm = np.array([nr[i]/np.linalg.norm(nr[i]) for i in f]); p.atlas = p.uv; p.out = name; bp.append(p)
    g = lib.Glb(name); lf = g.tex(leaves.web(leafim)); g.mat('bark', pbrMetallicRoughness=dict(baseColorTexture=g.tex(bark[0]), metallicFactor=0., roughnessFactor=.92), normalTexture=g.tex(bark[1]))
    g.mat('leaf', pbrMetallicRoughness=dict(baseColorTexture=lf, metallicFactor=0., roughnessFactor=.95), alphaMode='MASK', alphaCutoff=cut); g.mat(name, pbrMetallicRoughness=dict(baseColorTexture=g.tex(leaves.web(bill, 84)), metallicFactor=0., roughnessFactor=.9), alphaMode='MASK', alphaCutoff=.4)
    for i, ps in enumerate([*lods, bp]): g.node(f'lod{i}', lib.mesh_groups(ps, name, 180))
    g.save(lib.OUT+name+'.glb'); s = V.max(0)-V.min(0); print(f'DONE {name} tris {g.tris} size {s.round(2)} z0 {V[:,2].min():.3f} KB {os.path.getsize(lib.OUT+name+".glb")//1024}', flush=True)

def write_plant(name, parts0, parts1, leafim, extra=None, cut=.4, q=255, tris1=None):
    """plants without a trunk: one material `leaf` (plus baked ones supplied in extra)"""
    g = lib.Glb(name); g.mat('leaf', pbrMetallicRoughness=dict(baseColorTexture=g.tex(leaves.web(leafim) if leafim.width > 512 else leaves.pal(leafim, q)), metallicFactor=0., roughnessFactor=.92), alphaMode='MASK', alphaCutoff=cut)
    if extra: extra(g)
    g.node('lod0', lib.mesh_groups(parts0, name, 40))
    if parts1: g.node('lod1', lib.mesh_groups(parts1, name, 60, tris1))
    g.save(lib.OUT+name+'.glb'); V = np.concatenate([p.V for p in parts0]); print(f'DONE {name} tris {g.tris} size {(V.max(0)-V.min(0)).round(2)} z0 {V[:,2].min():.3f} KB {os.path.getsize(lib.OUT+name+".glb")//1024}', flush=True)

def BEECH(): return leaves.tone(leaves.leafy('beech', 'LeafSet024', 3, ls=.082, n_side=18, per=6, tint=('#a4aa94', '#d6d5b6'), m=1.05), 66, .70)
def LAUREL(): return leaves.tone(leaves.spray('x_laurel', 'LeafSet022', 6, ls=.15, shoots=9, dense=1.3, tint=('#a3a488', '#d6d3ab'), m=1.0), 64, .64)
def bush(C, Rc, n, size, r, base=True):
    """cards over the upper part of an ellipsoid"""
    it = []; C = np.array(C); Rc = np.array(Rc)
    for i in range(n): z = 1-1.55*(i+.5)/n; a = 2.39996*i; d = np.array([math.cos(a)*math.sqrt(max(1-z*z, 0)), math.sin(a)*math.sqrt(max(1-z*z, 0)), z]); p = C+d*Rc*r.uniform(.62, .95); t = np.cross(d, r.normal(size=3)); t = t/max(np.linalg.norm(t), 1e-6)+np.array([0, 0, 1.0]); it.append((p, t, d+r.normal(size=3)*.35+np.array([0, 0, .2]), size*r.uniform(.8, 1.2), False))
    return it

@prop
def shrub():
    r = np.random.RandomState(3); im = LAUREL(); a = bush((0, 0, .5), (.62, .58, .52), 330, .34, r)+[((r.normal()*.1, r.normal()*.1, .0), np.array([r.normal()*.6, r.normal()*.6, 1]), r.normal(size=3), .55, True) for _ in range(12)]; b = bush((0, 0, .5), (.6, .56, .5), 26, .85, r)
    for L in (a, b): L[:] = [(np.array([p[0], p[1], max(p[2], .2*s)]), t, n, s, k) if not k else (np.array(p, float), t, n, s, k) for p, t, n, s, k in L]
    P = [cards(a, (2, 2), (0, 0, .5), (.66, .62, .56), ao=(.45, 1), seed=1), cards(b, (2, 2), (0, 0, .5), (.66, .62, .56), ao=(.5, 1), seed=2)]
    for p in P: p.V[:, 2] = np.maximum(p.V[:, 2], 0)
    write_plant('shrub', [P[0]], [P[1]], im)

def hedge_part(n, size, r, W=2., D=.62, H=1.15, core=True, seed=1):
    """clipped hedge: cards pressed onto the faces of a box, tiles end to end along x"""
    it = []; A = [(0, W*H), (1, W*H), (2, W*D)]; tot = sum(a for _, a in A); 
    for f, a in A:
        m = int(n*a/tot); nx = max(int(round(math.sqrt(m*(W/(H if f < 2 else D))))), 1); ny = max(m//nx, 1)
        for i in range(nx):
            for j in range(ny):
                x = -W/2+W*(i+.5+r.uniform(-.3, .3))/nx; v = (j+.5+r.uniform(-.3, .3))/ny
                if f < 2: s = -1 if f == 0 else 1; p = np.array([x, s*(D/2-.05), .02+(H-.1)*v]); nn = np.array([0, s, .2])
                else: p = np.array([x, -D/2+.08+(D-.16)*v, H-.06]); nn = np.array([0, 0, 1.])
                x_ = r.uniform(-.8, .8); t = np.array([x_, .0, 1.]) if f < 2 else np.array([math.cos(9*x_), math.sin(9*x_), 0]); it.append((p, t, nn+r.normal(size=3)*.24, size*r.uniform(.8, 1.15), False))
    for s in (-1, 1):   # loosely closed ends, hidden when sections touch
        for _ in range(max(int(n*.05), 3)): it.append((np.array([s*(W/2-.12), r.uniform(-.2, .2), r.uniform(.15, H-.2)]), np.array([.1*r.normal(), r.normal()*.5, 1]), np.array([s, 0, .25])+r.normal(size=3)*.2, size, False))
    it = [(np.array([np.clip(p[0], -W/2+.13, W/2-.13), p[1], p[2]]), t, nn, s, b) for p, t, nn, s, b in it]
    p = cards(it, (2, 2), (0, 0, H*.45), (W*3, D*.62, H*.62), ao=(.5, 1), seed=seed, flat=.35, tint=.07, upn=.3); p.V[:, 2] = np.clip(p.V[:, 2], 0, None); return p

@prop
def hedge():
    im = BEECH(); r = np.random.RandomState(5); im = im.copy()
    a = hedge_part(560, .33, r); b = hedge_part(64, .8, r, seed=2)
    # dark inner block so that no light shows through
    k = Part([(-.9, -.14, 0), (.9, -.14, 0), (.9, .14, 0), (-.9, .14, 0), (-.9, -.14, .98), (.9, -.14, .98), (.9, .14, .98), (-.9, .14, .98)], [(0, 1, 5, 4), (2, 3, 7, 6), (4, 5, 6, 7), (1, 2, 6, 5), (3, 0, 4, 7)], 'leaf', [(.20, .62), (.30, .62), (.30, .72), (.20, .72)]*5); k.nrm = np.repeat(np.array([(0, -.8, .6), (0, .8, .6), (0, 0, 1), (.8, 0, .6), (-.8, 0, .6)]), 4, 0); k.col = np.full((20, 3), .3); k.atlas = k.uv; k.out = 'leaf'
    write_plant('hedge', [a, k], [b, k], im)

@prop
def flowers():
    im = leaves.meadow('meadow'); r = np.random.RandomState(9); it = []; W, D = 1.3, .8
    def lay(n, s0, s1, seed):
        V = []; q = []
        for i in range(n):
            x = -W/2+.1+(W-.2)*((i*.618+.1) % 1); y = -D/2+.1+(D-.2)*(i+.5)/n; a = r.uniform(0, math.pi); d = np.array([r.normal()*.12, r.normal()*.12, 1]); nn = np.array([math.sin(a), -math.cos(a), .1]); q.append((np.array([x, y, -.01]), d, nn, r.uniform(s0, s1), True))
        return q
    a = lay(58, .42, .58, 1); b = lay(13, .62, .7, 2); P = []
    for L, sd in ((a, 3), (b, 4)): p = cards(L, (2, 2), (0, 0, .05), (1.1, .8, .5), ao=(.8, 1.), seed=sd, tint=.05, flat=.3, upn=1.2, bend=.1); p.V[:, 2] = np.maximum(p.V[:, 2], 0); P.append(p)
    e = Part([(-W/2, -D/2, .004), (W/2, -D/2, .004), (W/2, D/2, .004), (-W/2, D/2, .004)], [(0, 1, 2, 3)], 'soil', [(0, 0), (1.6, 0), (1.6, 1), (0, 1)]); 
    write_plant('flowers', [P[0]], [P[1]], im)

@prop
def grass_tuft():
    im = leaves.tone(leaves.grass('grass'), 68, .8); r = np.random.RandomState(2); it = [(np.array([r.normal()*.05, r.normal()*.05, -.01]), np.array([r.normal()*.15, r.normal()*.15, 1]), np.array([math.cos(a), math.sin(a), 0.1]), r.uniform(.34, .46), True) for a in np.arange(7)*math.pi/7*1.0]
    p = cards(it, (2, 1), (0, 0, 0), (.4, .4, .5), ao=(.9, 1.), seed=2, flat=.2, upn=1.3, bend=.12, tint=.06); p.V[:, 2] = np.maximum(p.V[:, 2], 0); write_plant('grass_tuft', [p], None, im, q=160)

@prop
def planter():
    c = mat('c', '#aeaca5', tex='brushed_concrete', gray=True, scale=.9, rough=.85, noise=.12, nscale=3, grime=.4, ground=.3, spots=.12, scol='#6f6b60', bev=.01, bump=.2); so = mat('so', '#6f6152', tex='raked_dirt', scale=1.4, rough=.95, noise=.25, nscale=9, grime=.3); W, H = 1.05, .56
    def ring(w, z): return [(-w, -w, z), (w, -w, z), (w, w, z), (-w, w, z)]
    P = [loft([ring(W/2-.05, 0), ring(W/2, .06), ring(W/2, H), ring(W/2-.07, H), ring(W/2-.07, H-.09)], c, (False, False)), quad(.9, .9, so, (0, 0, .9, .9)).rx(-90).at(0, -.45, H-.08)]
    P[1].V[:, 1] = P[1].V[:, 1]; q = P[1]; f = q.V[list(q.F[0])]
    if np.cross(f[1]-f[0], f[2]-f[0])[2] < 0: q._flip(); q.flipped = False
    I = bake(P, size=256, aod=.2); im = LAUREL(); r = np.random.RandomState(6)
    a = bush((0, 0, .9), (.56, .56, .5), 150, .42, r)+[((r.uniform(-.3, .3), r.uniform(-.3, .3), .48), np.array([r.normal()*.5, r.normal()*.5, 1]), r.normal(size=3), .5, True) for _ in range(16)]; b = bush((0, 0, .9), (.52, .52, .46), 28, .78, r)
    A = [cards([(np.array(p), t, n, s, k) for p, t, n, s, k in L], (2, 2), (0, 0, .95), (.62, .62, .6), ao=(.5, 1), seed=i) for i, L in enumerate((a, b))]
    for p in A: k = (np.abs(p.V[:, :2]).max(1) < W/2-.05); p.V[k, 2] = np.maximum(p.V[k, 2], H-.1); p.V[~k, 2] = np.maximum(p.V[~k, 2], H-.02)
    write_plant('planter', [*P, A[0]], [P[0], A[1]], im, lambda g: lib.pbr(g, 'planter', I))

@prop
def plant_pot():
    pc = mat('pc', '#d9d5cb', rough=.55, noise=.06, nscale=8, grime=.35, bump=.25, bumpscale=90, bev=.006); so = mat('so', '#4d4034', tex='raked_dirt', scale=2.5, rough=.95, noise=.25, nscale=20); w = mat('w', '#fff3e2', tex='oak_veneer_01', sat=.75, scale=2, rough=.5); st = mat('st', '#6d7a45', rough=.7, noise=.15, nscale=8, grime=.3); n = 18
    P = [lathe([(.15, .1), (.2, .13), (.225, .42), (.222, .44), (.205, .44), (.2, .39)], n, pc, (True, False)), lathe([(.202, .395), (0, .4)], n, so, (False, False))]
    for a in range(4): P.append(box(.026, .026, .16, w).rx(6).at(0, -.17, 0).rz(45+90*a)) if a == 0 else P.append(P[2].inst().rz(90*a))
    r = np.random.RandomState(4); d, B = leaves.leafset('LeafSet018'); import glob
    S = 256; c = np.asarray(Image.open(glob.glob(d+'*_Color.jpg')[0]).convert('RGB').resize((512, 512), Image.LANCZOS), 'f'); o = np.asarray(Image.open(glob.glob(d+'*_Opacity.jpg')[0]).convert('L').resize((512, 512), Image.LANCZOS)); c = np.clip(c*np.array([.52, .66, .62]), 0, 255); im = leaves.shrink(Image.fromarray(np.dstack([c, o]).astype('u1')), (S, S), 1.1)
    V = []; F = []; uv = []; nr = []; cl = []; stems = []; N = 26; lowV = []
    for i in range(N):
        t = i/(N-1); a = 2.39996*i+r.uniform(-.25, .25); el = .25+1.15*t**.8+r.uniform(-.08, .08); h = .55+.75*t+r.uniform(-.06, .06); out = np.array([math.cos(a), math.sin(a), 0]); b = np.array([.05*math.cos(a), .05*math.sin(a), .39]); p = b+out*(.42*(1-.62*t)+.03)+np.array([0, 0, h-.39+.05]); mid = b*.45+p*.55+np.array([0, 0, .13])-out*.03
        q = [tuple(b), tuple(mid), tuple(p)]; stems.append(tube([tuple(x) for x in smooth_path(q, 2)], [.009, .008, .007, .006, .005], 3, st, cap=False)); L = r.uniform(.34, .5)*(1-.15*t); el2 = math.radians(18+58*t); dr = out*math.cos(el2)+np.array([0, 0, math.sin(el2)]); x = np.cross(dr, [0, 0, 1.]); x /= np.linalg.norm(x); z = np.cross(x, dr); u0, v0, u1, v1, us = B[i % len(B)]; asp = (u1-u0)/(v1-v0); o_ = len(V); nx, ny = 2, 4; g = r.uniform(.78, 1.0)
        for j in range(ny+1):
            for k in range(nx+1): s, y = k/nx-.5, j/ny; V.append(p-dr*.01+x*s*asp*L*1.05+dr*y*L*(1-.1*y)+z*(abs(s)*.14*L-(.42-.2*t)*L*y*y)); 
        for j in range(ny):
            for k in range(nx): m = o_+j*(nx+1)+k; f = (m, m+1, m+nx+2, m+nx+1); F.append(f); uv += [(u0+(u1-u0)*e/nx, v0+(v1-v0)*w_/ny) for e, w_ in ((k, j), (k+1, j), (k+1, j+1), (k, j+1))]; fn = np.cross(V[f[1]]-V[f[0]], V[f[3]]-V[f[0]]); fn /= np.linalg.norm(fn); fn = fn*(1 if fn[2] > 0 else -1); fn = fn+np.array([0, 0, .5])+out*.2; nr += [fn/np.linalg.norm(fn)]*4; cl += [np.array([g, g, g*.95])*(.62+.38*(w_/ny if 0 else (j+e_)/ny)) for e_ in (0, 0, 1, 1)]
    lf = Part(V, F, 'leaf', uv); lf.nrm = np.array(nr); lf.col = np.array(cl); lf.out = 'leaf'
    # average the normals along each leaf so that it shades smoothly
    acc = {}; idx = [i for f in F for i in f]
    for i, m in zip(idx, lf.nrm): acc[i] = acc.get(i, 0)+m
    lf.nrm = np.array([acc[i]/np.linalg.norm(acc[i]) for i in idx]); lo = Part(np.array(V), [(o_*15+a, o_*15+a+2, o_*15+b+2, o_*15+b) for o_ in range(N) for a, b in ((0, 6), (6, 12))], 'leaf'); lk = {}
    for i, u, m, c_ in zip(idx, uv, lf.nrm, cl): lk[i] = (u, m, c_)
    li = [i for f in lo.F for i in f]; lo.uv = np.array([lk[i][0] for i in li]); lo.nrm = np.array([lk[i][1] for i in li]); lo.col = np.array([lk[i][2] for i in li]); lo.out = 'leaf'; twoside(lf); twoside(lo)
    for i, s in enumerate(stems[1:]): s.dup = stems[0]
    Q = P+stems; I = bake(Q, size=256, aod=.12); write_plant('plant_pot', Q+[lf], [P[0], P[1], lo.set(lod='keep')]+P[2:6]+stems[::3], im, lambda g: lib.pbr(g, 'plant_pot', I), q=128, tris1=400)
