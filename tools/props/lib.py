"""Shared kit for the prop builder: modelling helpers, Cycles baking to one atlas, GLB writing.
Modelling space is Blender's: metres, Z up, front of the prop = -Y. Export turns that into Y up, +Z front."""
import bpy, bmesh, math, os, json, struct, io, random
import numpy as np
from mathutils import Vector, Matrix
from PIL import Image

SRC = os.path.expanduser('~/.cache/city-src/props/')
OUT = os.path.join(os.environ.get('PROPS_OUT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '../../assets/props')), '')
WORK = os.path.join(os.environ.get('PROPS_WORK') or SRC + 'work', '')   # pictures of leaves are kept here: give an empty folder to have them drawn anew
rng = random.Random(7)

# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type = 'CUDA'; p.get_devices()
        for d in p.devices: d.use = d.type == 'CUDA'
        s.cycles.device = 'GPU'
    except Exception as e:
        print('CPU bake', e)
    s.cycles.use_denoising = False
    s.world = bpy.data.worlds.new('w')
    MATS.clear(); GROUPS.clear()

def lin(c):
    """'#rrggbb' or (r,g,b) in sRGB 0..1 -> linear rgba"""
    if isinstance(c, str):
        c = c.lstrip('#'); c = [int(c[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c[:3]) + (1.,)

# ------------------------------------------------------------------ parts
class Part:
    """verts (n,3), faces list of index tuples, per-loop src uv, material name; plus flags"""
    def __init__(s, V, F, mat, uv=None):
        s.V = np.array(V, float).reshape(-1, 3); s.F = [tuple(int(i) for i in f) for f in F]; s.mat = mat
        s.uv = None if uv is None else np.array(uv, float).reshape(-1, 2)
        s.nrm = None; s.dup = None; s.lod = 'dec'; s.uvs = 1.0; s.out = None; s.fmat = None; s.keepuv = False
        s.col = None; s.atlas = None
    def copy(s):
        p = Part(s.V.copy(), list(s.F), s.mat, None if s.uv is None else s.uv.copy())
        for k in ('lod', 'uvs', 'out', 'keepuv'): setattr(p, k, getattr(s, k))
        p.nrm = None if s.nrm is None else s.nrm.copy(); p.fmat = None if s.fmat is None else list(s.fmat)
        return p
    def inst(s):
        """copy that shares the atlas space of the original"""
        p = s.copy(); p.dup = s.dup or s; return p
    def tf(s, M):
        M = np.array(M); s.V = s.V @ M[:3, :3].T + M[:3, 3]
        if s.nrm is not None:
            n = s.nrm @ np.linalg.inv(M[:3, :3]); s.nrm = n/np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        if np.linalg.det(M[:3, :3]) < 0:
            s._flip()
        return s
    def _flip(s):
        k = 0; uv = []; nr = []
        for f in s.F:
            n = len(f)
            if s.uv is not None: uv.append(s.uv[k:k+n][::-1])
            if s.nrm is not None: nr.append(s.nrm[k:k+n][::-1])
            k += n
        s.F = [f[::-1] for f in s.F]
        if uv: s.uv = np.concatenate(uv)
        if nr: s.nrm = np.concatenate(nr)
        s.flipped = not getattr(s, 'flipped', False)
    def at(s, x=0, y=0, z=0): s.V = s.V + np.array([x, y, z], float); return s
    def rx(s, d): return s.tf(Matrix.Rotation(math.radians(d), 4, 'X'))
    def ry(s, d): return s.tf(Matrix.Rotation(math.radians(d), 4, 'Y'))
    def rz(s, d): return s.tf(Matrix.Rotation(math.radians(d), 4, 'Z'))
    def sc(s, x, y=None, z=None):
        y = x if y is None else y; z = x if z is None else z
        return s.tf(np.diag([x, y, z, 1.]))
    def set(s, **k):
        for a, b in k.items(): setattr(s, a, b)
        return s
    def warp(s, fn):
        s.V = np.array([fn(*v) for v in s.V], float); return s

def boxuv(V, F, seed=None):
    """box projection in metres, u along the longest extent, random offset"""
    ext = V.max(0)-V.min(0) if len(V) else np.ones(3)
    r = rng if seed is None else random.Random(seed)
    o = (r.random()*3, r.random()*3); out = []
    for f in F:
        p = V[list(f)]; n = np.zeros(3)
        for i in range(len(p)): n += np.cross(p[i], p[(i+1) % len(p)])
        a = int(np.argmax(np.abs(n))); ax = [i for i in range(3) if i != a]
        if ext[ax[1]] > ext[ax[0]]: ax = ax[::-1]
        for q in p: out.append((q[ax[0]]+o[0], q[ax[1]]+o[1]+a*.37))
    return np.array(out)

def _bm_part(bm, mat):
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    V = np.array([v.co[:] for v in bm.verts]); F = [tuple(v.index for v in f.verts) for f in bm.faces]
    return Part(V, F, mat)

def fin(p):
    if p.uv is None: p.uv = boxuv(p.V, p.F)
    return p

def box(sx, sy, sz, mat, bevel=0, seg=1, base=True):
    """box centred in x,y; bottom at z=0 if base"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x*sx, v.co.y*sy, v.co.z*sz))
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, affect='EDGES', profile=.5)
    p = fin(_bm_part(bm, mat)); bm.free()
    return p.at(z=sz/2) if base else p

def open_box(sx, sy, sz, mat, faces='xXyYzZ'):
    """box with only the listed faces (x=-x X=+x y=-y(front) ...)"""
    p = box(sx, sy, sz, mat); keep = []; uv = []; k = 0
    c = {'x': (0, -1), 'X': (0, 1), 'y': (1, -1), 'Y': (1, 1), 'z': (2, -1), 'Z': (2, 1)}
    want = [c[f] for f in faces]
    for f in p.F:
        q = p.V[list(f)]; n = np.cross(q[1]-q[0], q[2]-q[1]); a = int(np.argmax(np.abs(n))); s_ = 1 if n[a] > 0 else -1
        if (a, s_) in want: keep.append(f); uv.append(p.uv[k:k+len(f)])
        k += len(f)
    p.F = keep; p.uv = np.concatenate(uv); return p

def lathe(prof, n, mat, cap=(True, True), a0=0, a1=360):
    """revolve [(r,z)...] listed bottom to top (outside faces out)"""
    full = abs(a1-a0) >= 360; V = []; F = []; uv = []; m = n if full else n+1
    L = [0]
    for i in range(1, len(prof)): L.append(L[-1]+math.dist(prof[i], prof[i-1]))
    R = max(r for r, z in prof) or 1; idx = []
    for r, z in prof:
        if r < 1e-6: idx.append([len(V)]*m); V.append((0, 0, z)); continue
        row = []
        for j in range(m):
            a = math.radians(a0+(a1-a0)*j/n); row.append(len(V)); V.append((r*math.cos(a), r*math.sin(a), z))
        idx.append(row)
    per = 2*math.pi*R*(a1-a0)/360
    for i in range(len(prof)-1):
        for j in range(n):
            k = (j+1) % m if full else j+1
            f = [idx[i][j], idx[i][k], idx[i+1][k], idx[i+1][j]]
            u = [(L[i], j/n*per), (L[i], (j+1)/n*per), (L[i+1], (j+1)/n*per), (L[i+1], j/n*per)]
            g = []; h = []
            for a_, b_ in zip(f, u):
                if a_ not in g: g.append(a_); h.append(b_)
            if len(g) > 2: F.append(tuple(g)); uv += h
    for e, on in ((0, cap[0]), (len(prof)-1, cap[1])):
        if on and prof[e][0] > 1e-6 and full:
            row = idx[e]; row = row[::-1] if e == 0 else row
            F.append(tuple(row)); uv += [(V[i][0], V[i][1]) for i in row]
    return Part(V, F, mat, uv)

def cyl(r, h, n, mat, r2=None, cap=(True, True), bevel=0):
    r2 = r if r2 is None else r2
    pr = [(r, 0), (r2, h)] if not bevel else [(r-bevel, 0), (r, bevel), (r2, h-bevel), (r2-bevel, h)]
    return lathe(pr, n, mat, cap)

def smooth_path(pts, n):
    """Catmull-Rom through points, n segments between each pair"""
    P = [np.array(p, float) for p in pts]; P = [2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; out = []
    for i in range(1, len(P)-2):
        for j in range(n):
            t = j/n; a, b, c, d = P[i-1:i+3]
            out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return out+[P[-2]]

def tube(pts, r, n, mat, cap=True, closed=False, flat=1.0, twist=0, up=None):
    """sweep a circle (or ellipse) along points; r number or list"""
    P = np.array(pts, float); m = len(P); rs = r if hasattr(r, '__len__') else [r]*m
    T = np.zeros_like(P)
    for i in range(m):
        a = P[(i-1) % m] if (closed or i > 0) else P[i]; b = P[(i+1) % m] if (closed or i < m-1) else P[i]
        T[i] = (b-a)/max(np.linalg.norm(b-a), 1e-9)
    x = np.array(up if up is not None else ((0, 0, 1.) if abs(T[0][2]) < .9 else (1., 0, 0)), float)
    V = []; F = []; uv = []; L = 0; Ls = []
    for i in range(m):
        x = x-T[i]*x.dot(T[i]); x /= max(np.linalg.norm(x), 1e-9); y = np.cross(T[i], x)
        if i: L += np.linalg.norm(P[i]-P[i-1])
        Ls.append(L); s_ = 1.0
        if 0 < i < m-1 or closed:   # mitre
            a = P[i]-P[(i-1) % m]; a = a/max(np.linalg.norm(a), 1e-9); s_ = min(1/max(abs(a.dot(T[i])), .5), 1.6)
        for j in range(n):
            t = 2*math.pi*(j+.5)/n+math.radians(twist); V.append(P[i]+(x*math.cos(t)*flat+y*math.sin(t))*rs[i]*(s_ if m < 12 else 1))
    R = max(rs)*2*math.pi
    for i in range(m if closed else m-1):
        k = (i+1) % m
        for j in range(n):
            q = (j+1) % n; F.append((i*n+j, i*n+q, k*n+q, k*n+j))
            e = Ls[k] if k else L+np.linalg.norm(P[0]-P[-1])
            uv += [(Ls[i], j/n*R), (Ls[i], (j+1)/n*R), (e, (j+1)/n*R), (e, j/n*R)]
    if cap and not closed:
        F.append(tuple(range(n))[::-1]); uv += [(V[i][0], V[i][1]) for i in F[-1]]
        F.append(tuple(range((m-1)*n, m*n))); uv += [(V[i][0], V[i][1]) for i in F[-1]]
    return Part(V, F, mat, uv)

def sphere(r, u, v, mat, z0=-1, z1=1):
    pr = []
    for i in range(v+1):
        a = math.asin(z0)+(math.asin(z1)-math.asin(z0))*i/v; pr.append((max(r*math.cos(a), 0) if abs(abs(a)-math.pi/2) > 1e-4 else 0, r*math.sin(a)))
    return lathe(pr, u, mat, (False, False))

def extrude(poly, d, mat, bevel=0, seg=1, both=True):
    """2D polygon in x,z (counter-clockwise seen from the front, -Y) given thickness d, centred on y"""
    bm = bmesh.new(); vs = [bm.verts.new((x, -d/2, z)) for x, z in poly]; f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.y > 0: f.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[f], use_keep_orig=True)
    for v in r['geom']:
        if isinstance(v, bmesh.types.BMVert): v.co.y += d
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel:
        e = [e for e in bm.edges if abs(e.verts[0].co.y-e.verts[1].co.y) < 1e-6]
        bmesh.ops.bevel(bm, geom=e, offset=bevel, segments=seg, affect='EDGES', profile=.5)
    p = fin(_bm_part(bm, mat)); bm.free(); return p

def loft(rings, mat, cap=(True, True), closed=True, uv=None):
    """skin equal-length rings"""
    k = len(rings[0]); V = np.concatenate([np.array(r, float) for r in rings]); F = []; m = k if closed else k-1
    for i in range(len(rings)-1):
        for j in range(m): F.append((i*k+j, i*k+(j+1) % k, (i+1)*k+(j+1) % k, (i+1)*k+j))
    if cap[0]: F.append(tuple(range(k))[::-1])
    if cap[1]: F.append(tuple(range((len(rings)-1)*k, len(rings)*k)))
    p = Part(V, F, mat); return fin(p)

def grid(fn, nu, nv, mat, thick=0):
    """surface from fn(u,v)->xyz with u,v in 0..1; src uv = u,v"""
    V = [fn(i/nu, j/nv) for j in range(nv+1) for i in range(nu+1)]; F = []; uv = []
    for j in range(nv):
        for i in range(nu):
            a = j*(nu+1)+i; F.append((a, a+1, a+nu+2, a+nu+1)); uv += [(i/nu, j/nv), ((i+1)/nu, j/nv), ((i+1)/nu, (j+1)/nv), (i/nu, (j+1)/nv)]
    return Part(V, F, mat, uv)

def quad(w, h, mat, uv=(0, 0, 1, 1)):
    """upright picture facing the front, bottom centre at the origin"""
    a, b, c, d = uv
    return Part([(-w/2, 0, 0), (w/2, 0, 0), (w/2, 0, h), (-w/2, 0, h)], [(0, 1, 2, 3)], mat, [(a, b), (c, b), (c, d), (a, d)])

def picbox(sx, sy, sz, mat, side, uv=(0, 0, 1, 1), sideuv=None):
    """box whose front shows a picture region, other faces plain material (or picture region sideuv)"""
    p = open_box(sx, sy, sz, side, 'xXYzZ'); q = quad(sx, sz, mat, uv).at(y=-sy/2); return [p, q]

def merge(parts, mat=None):
    """fuse parts (same material) into one Part"""
    V = []; F = []; uv = []; o = 0
    for p in parts:
        V.append(p.V); F += [tuple(i+o for i in f) for f in p.F]; uv.append(p.uv); o += len(p.V)
    q = Part(np.concatenate(V), F, mat or parts[0].mat, np.concatenate(uv)); q.lod = parts[0].lod; q.uvs = parts[0].uvs; q.out = parts[0].out
    return q

def rounded(w, h, r, n=3, cx=0, cz=0):
    """rounded rectangle outline, counter-clockwise"""
    out = []
    for sx, sz, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(n+1):
            a = math.radians(a0+90*i/n); out.append((cx+sx*(w/2-r)+r*math.cos(a), cz+sz*(h/2-r)+r*math.sin(a)))
    return out

def cushion(w, d, h, mat, r=.05, puff=.03, cuts=3, seed=None, wob=0., pinch=0.):
    """soft block centred on the origin; puff bulges top and bottom, pinch pulls the corners out (pillow)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True); R_ = random.Random(seed or 1); k = [R_.uniform(0, 6) for _ in range(6)]
    H = np.array([w/2, d/2, h/2])
    for v in bm.verts:
        q = np.array(v.co[:]); u = np.sign(q)*(1-(1-np.abs(q))**1.5); p = u*H; inner = np.clip(p, -(H-r), H-r); e = p-inner; L = np.linalg.norm(e)
        if L > 1e-9: p = inner+e/L*r*min(1, L/r*1.0 if (np.abs(q) > .999).sum() < 1 else 1)
        f = (1-q[0]**2)*(1-q[1]**2) if not pinch else (1-abs(q[0])**2.5)*(1-abs(q[1])**2.5)
        if pinch: p[2] = p[2]*(.12+.88*max(f, 0)**.45); s_ = 1+pinch*(abs(q[0])*abs(q[1]))**2-pinch*.6*(1-abs(q[0]*q[1])); p[0] *= s_; p[1] *= s_
        else: p[2] += np.sign(q[2])*puff*f*(abs(q[2]) > .3); p[1] += np.sign(q[1])*puff*.4*(1-q[0]**2)*(1-q[2]**2)*(abs(q[1]) > .99); p[0] += np.sign(q[0])*puff*.4*(1-q[1]**2)*(1-q[2]**2)*(abs(q[0]) > .99)
        if wob: p[2] += wob*math.sin(p[0]*17+k[0])*math.sin(p[1]*13+k[1])
        v.co = p
    p = fin(_bm_part(bm, mat)); bm.free(); return p

def subsurf(p, lv, mat=None):
    """Catmull-Clark smooth a part"""
    me = bpy.data.meshes.new('s'); me.from_pydata([tuple(v) for v in p.V], [], p.F); o = bpy.data.objects.new('s', me); bpy.context.collection.objects.link(o)
    m = o.modifiers.new('s', 'SUBSURF'); m.levels = lv; m.render_levels = lv
    q = from_obj(o, mat or p.mat); bpy.data.objects.remove(o); return q

def from_obj(o, mat, world=True):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    V = np.array([(o.matrix_world @ v.co if world else v.co)[:] for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]
    uv = None
    if me.uv_layers.active: uv = np.array([d.uv[:] for d in me.uv_layers.active.data])
    e.to_mesh_clear(); p = Part(V, F, mat, uv); return fin(p)

def part_obj(p, name='p', mats=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in p.V], [], p.F)
    if p.uv is not None and len(p.uv):
        l = me.uv_layers.new(name='src'); l.data.foreach_set('uv', p.uv.astype('f').ravel())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if mats and p.mat in MATS: me.materials.append(MATS[p.mat]['mat'])
    return o

def decimate(o, tris):
    """collapse an object to a triangle count, in place"""
    n = sum(len(p.vertices)-2 for p in o.data.polygons)
    if n <= tris: return o
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = tris/n; m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me; return o

# ------------------------------------------------------------------ materials
MATS = {}; GROUPS = {}
def _img(path, color=True):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; return im

def mat(name, color=None, tex=None, scale=1., rough=.5, metal=0., bump=0., bumpscale=60, noise=.05, nscale=2.5, rvar=.08,
        grime=.35, gdist=.05, gcol='#2e2822', wear=0., wcol='#b9b4aa', wmetal=None, wrough=.35, bev=.004, nrm=1., tint=None, sat=1., val=1.,
        img=None, alpha=False, emis=None, swap=False, ground=0., spots=0., scol='#4a3b2c', hue=.5, gray=False, texmix=1., fn=None):
    """one paintable material: flat colour, library texture or picture, with noise, grime in corners, worn edges, ground dirt"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    def nd(t, **k):
        n = N.new(t)
        for a, b in k.items():
            if a == 'inp':
                for i, v in b.items():
                    if hasattr(v, 'node'): L.new(v, n.inputs[i])
                    else: n.inputs[i].default_value = v
            else: setattr(n, a, b)
        return n
    def math_(op, a, b=0., clamp=False): return nd('ShaderNodeMath', operation=op, use_clamp=clamp, inp={0: a, 1: b}).outputs[0]
    def mix(f, a, b, bt='MIX'):
        n = nd('ShaderNodeMix', data_type='RGBA', blend_type=bt, inp={0: f, 6: a, 7: b}); return n.outputs[2]
    uvn = nd('ShaderNodeUVMap', uv_map='src').outputs[0]; obj = nd('ShaderNodeTexCoord').outputs['Object']; geo = nd('ShaderNodeNewGeometry')
    out = nd('ShaderNodeOutputMaterial'); bv = nd('ShaderNodeBevel', samples=8, inp={0: bev}).outputs[0]
    r_ = rough; nvec = bv; a_ = 1.; em = lin('#000000')
    if color is None: color = '#ffffff'
    c_ = lin(color) if not hasattr(color, 'node') else color
    if gray and tex:   # use the texture as a neutral detail layer over the given colour
        a = np.asarray(Image.open(f'{SRC}tex/{tex}/diff.jpg').convert('RGB').resize((64, 64)), float)/255; a = np.where(a < .04045, a/12.92, ((a+.055)/1.055)**2.4).mean((0, 1)); g_ = float(a @ np.array([.2126, .7152, .0722]))
        sat = 0; c_ = tuple(x/g_ for x in c_[:3])+(1.,)
    if tex:
        mp = nd('ShaderNodeMapping', inp={0: uvn, 3: (scale, scale, scale), 2: (0, 0, math.pi/2 if swap else 0)}).outputs[0]
        d = nd('ShaderNodeTexImage', image=_img(f'{SRC}tex/{tex}/diff.jpg'), inp={0: mp}).outputs[0]
        if sat != 1 or val != 1 or hue != .5: d = nd('ShaderNodeHueSaturation', inp={'Hue': hue, 'Saturation': sat, 'Value': val, 'Color': d}).outputs[0]
        c_ = mix(1., d, c_, 'MULTIPLY') if texmix >= 1 else mix(texmix, c_, mix(1., d, c_, 'MULTIPLY'))
        if os.path.exists(f'{SRC}tex/{tex}/rough.jpg'):
            t = nd('ShaderNodeTexImage', image=_img(f'{SRC}tex/{tex}/rough.jpg', False), inp={0: mp}).outputs[0]
            r_ = math_('ADD', math_('MULTIPLY', math_('SUBTRACT', t, .5), .7), rough, True)
        if nrm and os.path.exists(f'{SRC}tex/{tex}/nor.jpg'):
            t = nd('ShaderNodeTexImage', image=_img(f'{SRC}tex/{tex}/nor.jpg', False), inp={0: mp}).outputs[0]
            nm = nd('ShaderNodeNormalMap', uv_map='src', inp={0: nrm, 1: t}).outputs[0]
            df = nd('ShaderNodeVectorMath', operation='SUBTRACT', inp={0: nm, 1: geo.outputs['Normal']}).outputs[0]
            nvec = nd('ShaderNodeVectorMath', operation='NORMALIZE', inp={0: nd('ShaderNodeVectorMath', operation='ADD', inp={0: bv, 1: df}).outputs[0]}).outputs[0]
    if img:
        t = nd('ShaderNodeTexImage', image=_img(img), extension='EXTEND', inp={0: uvn}); c_ = mix(1., t.outputs[0], c_, 'MULTIPLY')
        if alpha: a_ = t.outputs[1]
    if noise:
        n1 = nd('ShaderNodeTexNoise', inp={0: obj, 'Scale': nscale, 'Detail': 6., 'Roughness': .65}).outputs[0]
        k = math_('ADD', 1-noise, math_('MULTIPLY', n1, 2*noise)); kk = nd('ShaderNodeCombineColor', inp={0: k, 1: k, 2: k}).outputs[0]
        c_ = mix(1., c_, kk, 'MULTIPLY')
        if rvar: r_ = math_('ADD', r_, math_('MULTIPLY', math_('SUBTRACT', n1, .5), rvar*2), True)
    if spots:
        n2 = nd('ShaderNodeTexNoise', inp={0: obj, 'Scale': nscale*5, 'Detail': 8., 'Roughness': .7}).outputs[0]
        s_ = nd('ShaderNodeMapRange', inp={0: n2, 1: .58, 2: .75, 3: 0., 4: spots}).outputs[0]; c_ = mix(s_, c_, lin(scol))
    m_ = metal
    if wear:
        dt = nd('ShaderNodeVectorMath', operation='DOT_PRODUCT', inp={0: nd('ShaderNodeBevel', samples=8, inp={0: bev*1.6}).outputs[0], 1: geo.outputs['Normal']}).outputs['Value']
        n3 = nd('ShaderNodeTexNoise', inp={0: obj, 'Scale': 22., 'Detail': 5.}).outputs[0]
        e = nd('ShaderNodeMapRange', inp={0: math_('ADD', math_('SUBTRACT', 1., dt), math_('MULTIPLY', math_('SUBTRACT', n3, .5), .5)), 1: .16, 2: .3, 3: 0., 4: wear}).outputs[0]
        c_ = mix(e, c_, lin(wcol)); r_ = math_('ADD', math_('MULTIPLY', r_, math_('SUBTRACT', 1., e)), math_('MULTIPLY', e, wrough))
        if wmetal is not None: m_ = math_('ADD', math_('MULTIPLY', math_('SUBTRACT', 1., e), metal), math_('MULTIPLY', e, wmetal))
    if grime:
        ao = nd('ShaderNodeAmbientOcclusion', samples=16, inp={'Distance': gdist}).outputs[1]
        g = nd('ShaderNodeMapRange', inp={0: ao, 1: .85, 2: .15, 3: 0., 4: grime}).outputs[0]
        c_ = mix(g, c_, lin(gcol))
    if ground:
        z = nd('ShaderNodeSeparateXYZ', inp={0: obj}).outputs[2]; n4 = nd('ShaderNodeTexNoise', inp={0: obj, 'Scale': 9., 'Detail': 6.}).outputs[0]
        g = nd('ShaderNodeMapRange', inp={0: math_('ADD', z, math_('MULTIPLY', n4, .25)), 1: .12, 2: .45, 3: ground, 4: 0.}).outputs[0]
        c_ = mix(g, c_, lin('#5b5246'))
    if bump:
        n5 = nd('ShaderNodeTexNoise', inp={0: obj, 'Scale': bumpscale, 'Detail': 4.}).outputs[0]
        nvec = nd('ShaderNodeBump', inp={'Strength': min(bump, 1.), 'Distance': .002, 'Height': n5, 'Normal': nvec}).outputs[0]
    if emis == 'color': em = c_
    elif emis is not None: em = lin(emis) if isinstance(emis, (str, tuple)) else emis
    S = dict(color=c_, rough=r_, metal=m_, alpha=a_, emis=em, normal=nvec)
    if fn: S.update(fn(nd, mix, math_, S, dict(uv=uvn, obj=obj, geo=geo, L=L, N=N)) or {})
    MATS[name] = dict(mat=m, S=S, out=out, alpha=alpha); _passes(MATS[name]); return name

def _passes(d):
    nt = d['mat'].node_tree; N = nt.nodes; L = nt.links; d['em'] = N.new('ShaderNodeEmission'); d['pb'] = N.new('ShaderNodeBsdfDiffuse')
    if hasattr(d['S']['normal'], 'node'): L.new(d['S']['normal'], d['pb'].inputs['Normal'])
    d['tex'] = N.new('ShaderNodeTexImage')

def setpass(which):
    for d in MATS.values():
        nt = d['mat'].node_tree; L = nt.links; o = d['out'].inputs[0]
        if which in ('normal', 'ao'): L.new(d['pb'].outputs[0], o); continue
        v = d['S'][which] if which != 'mask' else 1.; i = d['em'].inputs[0]
        for l in list(i.links): L.remove(l)
        if hasattr(v, 'node'): L.new(v, i)
        else: i.default_value = v if hasattr(v, '__len__') else (v, v, v, 1.)
        L.new(d['em'].outputs[0], o)

def wrap(m):
    """register an imported (Principled) material so that it can be baked"""
    nt = m.node_tree; N = nt.nodes; pb = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    g = lambda k: pb.inputs[k].links[0].from_socket if pb.inputs[k].links else (tuple(pb.inputs[k].default_value) if hasattr(pb.inputs[k].default_value, '__len__') else pb.inputs[k].default_value)
    S = dict(color=g('Base Color'), rough=g('Roughness'), metal=g('Metallic'), alpha=g('Alpha'), emis=lin('#000000'), normal=pb.inputs['Normal'].links[0].from_socket if pb.inputs['Normal'].links else None)
    k = m.name
    while k in MATS: k += '_'
    MATS[k] = dict(mat=m, S=S, out=out, alpha=False); _passes(MATS[k]); return k

def recolor(k, mul=None, sat=1., val=1., hue=.5):
    """grade an imported material"""
    d = MATS[k]; nt = d['mat'].node_tree; c = d['S']['color']
    h = nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; h.inputs['Value'].default_value = val; h.inputs['Hue'].default_value = hue
    if hasattr(c, 'node'): nt.links.new(c, h.inputs['Color'])
    else: h.inputs['Color'].default_value = c
    o = h.outputs[0]
    if mul:
        x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; nt.links.new(o, x.inputs[6]); x.inputs[7].default_value = lin(mul); o = x.outputs[2]
    d['S']['color'] = o

# ------------------------------------------------------------------ Poly Haven imports
def ph(i, pick=None):
    """import a library model; returns list of mesh objects (transforms applied, seams welded), materials registered"""
    old = set(bpy.data.objects); om = set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=f'{SRC}ph/{i}/{i}.gltf', merge_vertices=True)
    new = [o for o in bpy.data.objects if o not in old]; res = []
    for m in bpy.data.materials:
        if m not in om and m.use_nodes: wrap(m)
    bpy.context.view_layer.update()
    for o in new:
        if o.type != 'MESH': continue
        M = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix(); o.data = o.data.copy(); o.data.transform(M)
        if pick and not pick(o.name): bpy.data.objects.remove(o); continue
        res.append(o)
    for o in new:
        try:
            if o.type != 'MESH': bpy.data.objects.remove(o)
        except ReferenceError: pass
    bpy.context.view_layer.update(); return res

def join(objs, name='j'):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = name; return objs[0]

def bounds(objs):
    P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in (objs if isinstance(objs, (list, tuple)) else [objs])]); return P.min(0), P.max(0)

def tfo(o, M):
    for x in (o if isinstance(o, (list, tuple)) else [o]): x.data.transform(Matrix(M) if not isinstance(M, Matrix) else M)

def ground(objs, center=True):
    a, b = bounds(objs); tfo(objs, Matrix.Translation((-(a[0]+b[0])/2 if center else 0, -(a[1]+b[1])/2 if center else 0, -a[2])))

def lowof(high, tris, ext=.01, name='low', planar=None, voxel=None):
    """decimated twin of an object as a Part that will be baked from it"""
    o = high.copy(); o.data = high.data.copy(); bpy.context.collection.objects.link(o); o.data.materials.clear()
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); bm.to_mesh(o.data); bm.free()
    if voxel:
        r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    decimate(o, tris); p = from_obj(o, None); p.uv = np.zeros((sum(len(f) for f in p.F), 2)); bpy.data.objects.remove(o)
    p.high = high; p.ext = ext; return p

def standin(low, parts, ext=.02):
    """simple shape used only in lod1, baked from the detailed parts it replaces"""
    low.mat = None; low.lod = 'one'; low.uv = np.zeros((sum(len(f) for f in low.F), 2)); low.high = _obj(parts, 'H'); low.high.hide_render = True; low.ext = ext; return low

# ------------------------------------------------------------------ bake
def _obj(parts, name, mats=True):
    V = []; F = []; uv = []; mi = []; o = 0; names = []
    for p in parts:
        V.append(p.V); F += [tuple(i+o for i in f) for f in p.F]; o += len(p.V); uv.append(p.uv)
        if p.mat not in names: names.append(p.mat)
        mi += [names.index(p.mat)]*len(p.F)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in np.concatenate(V)], [], F)
    me.uv_layers.new(name='src').data.foreach_set('uv', np.concatenate(uv).astype('f').ravel()); me.uv_layers.new(name='atlas')
    if mats:
        for n in names: me.materials.append(MATS[n]['mat'] if n in MATS else None)
        me.polygons.foreach_set('material_index', mi)
    me.polygons.foreach_set('use_smooth', [True]*len(F))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob

def _sharp(me, ang):
    me.set_sharp_from_angle(angle=math.radians(ang))

def pushpull(im, mask):
    """fill empty texels from the baked ones"""
    lv = [(im*mask[..., None], mask.astype('f'))]
    while lv[-1][1].shape[0] > 1 and lv[-1][1].shape[1] > 1:
        a, w = lv[-1]; h, k = w.shape[0]//2, w.shape[1]//2
        A = a[:h*2, :k*2].reshape(h, 2, k, 2, -1).sum((1, 3)); W = w[:h*2, :k*2].reshape(h, 2, k, 2).sum((1, 3)); n = np.maximum(W, 1e-6)
        s_ = np.minimum(W, 1)/n; lv.append((A*s_[..., None], np.minimum(W, 1)))
    f = lv[-1][0]
    for a, w in lv[-2::-1]:
        f = f.repeat(2, 0).repeat(2, 1); g = np.zeros_like(a); g[:f.shape[0], :f.shape[1]] = f[:a.shape[0], :a.shape[1]]; f = a+g*(1-w[..., None])
    return f

def bake(parts, size=512, ang=35, aod=.25, floor=True, ss=2, samples=24, margin=None, aow=.55, alpha=False, emis=False, proj=66, rot=True, pack=None):
    """parts -> dict(parts with .atlas uvs, images). Unique parts get atlas space, instances borrow it."""
    refs = [p for p in parts if getattr(p, 'ref', None) is not None]
    baked = [p for p in parts if (p.out is None or GROUPS.get(p.out, {}).get('share')) and getattr(p, 'ref', None) is None]
    ghosts = []
    for p in refs:
        if p.ref not in ghosts: ghosts.append(p.ref)
    for i, p in enumerate(ghosts): p.V = p.V-p.V.mean(0)+np.array([i*6., 0, 60.])
    baked += ghosts
    U = [p for p in baked if p.dup is None]; D = [p for p in baked if p.dup is not None]
    uo = _obj(U, 'U'); me = uo.data
    bpy.ops.object.select_all(action='DESELECT'); uo.select_set(True); bpy.context.view_layer.objects.active = uo
    me.uv_layers['atlas'].active = True; me.uv_layers['atlas'].active_render = True
    sel = []
    for p in U: sel += [not p.keepuv]*len(p.F)
    me.polygons.foreach_set('select', sel)
    if any(sel):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.uv.smart_project(angle_limit=math.radians(proj), island_margin=0, area_weight=0, correct_aspect=False, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.zeros(len(me.loops)*2, 'f'); me.uv_layers['atlas'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    # texel density: scale every part's islands so that uv area matches surface area times its weight
    k = 0
    for p in U:
        n = sum(len(f) for f in p.F)
        if p.keepuv: uv[k:k+n] = p.uv
        A = B = 0; q = k
        for f in p.F:
            v = p.V[list(f)]; t = uv[q:q+len(f)]
            for i in range(1, len(f)-1):
                A += np.linalg.norm(np.cross(v[i]-v[0], v[i+1]-v[0])); e = t[i]-t[0]; g = t[i+1]-t[0]; B += abs(e[0]*g[1]-e[1]*g[0])
            q += len(f)
        uv[k:k+n] *= math.sqrt(A/max(B, 1e-12))*p.uvs; k += n
    tot = 0; q = 0
    for p in me.polygons:
        t = uv[q:q+len(p.vertices)]; q += len(p.vertices); tot += abs(sum(t[i-1][0]*t[i][1]-t[i][0]*t[i-1][1] for i in range(len(t))))/2
    uv *= math.sqrt(.6/max(tot, 1e-12))
    me.uv_layers['atlas'].data.foreach_set('uv', uv.ravel())
    me.polygons.foreach_set('select', [True]*len(me.polygons))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=rot, scale=True, margin_method='ADD', margin=(margin or 2.2/size), shape_method=pack or ('CONCAVE' if len(me.polygons) < 260 else 'AABB'))
    bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers['atlas'].data.foreach_get('uv', uv.ravel()); u2 = np.zeros(len(me.loops)*2, 'f'); me.uv_layers['atlas'].data.foreach_get('uv', u2); uv = u2.reshape(-1, 2)
    k = 0
    for p in U:
        n = sum(len(f) for f in p.F); p.atlas = uv[k:k+n].copy(); k += n
    for p in D:
        p.atlas = p.dup.atlas.copy()
        if getattr(p, 'flipped', False) != getattr(p.dup, 'flipped', False):
            k = 0; o = []
            for f in p.F: o.append(p.atlas[k:k+len(f)][::-1]); k += len(f)
            p.atlas = np.concatenate(o)
    for p in refs:   # local uv on the sheet -> atlas
        a = p.ref.atlas; o = a[0]; p.atlas = o+p.uv[:, :1]*(a[1]-o)+p.uv[:, 1:]*(a[3]-o)
    _sharp(me, ang)
    do = None
    if refs:
        m_ = mat('refocc', '#808080', noise=0, grime=0) if 'refocc' not in MATS else 'refocc'; q = [p.copy() for p in refs if p.lod != 'one']
        for p in q: p.mat = m_
        ro = _obj(q, 'R')
    D_ = [p for p in D if p.lod != 'one']
    if D_: do = _obj(D_, 'D'); _sharp(do.data, ang)
    fl = None
    if floor:
        s = 40; fm = bpy.data.meshes.new('fl'); z = min(p.V[:, 2].min() for p in baked+refs)-.0015; fm.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)]); fl = bpy.data.objects.new('fl', fm); bpy.context.collection.objects.link(fl)
    # objects to bake: self parts, and one low object per high source
    selfp = [p for p in U if not hasattr(p, 'high')]; hp = [p for p in U if hasattr(p, 'high')]; jobs = []
    so = None
    if hp:
        uo.hide_render = True
        if selfp:
            so = _obj(selfp, 'S'); so.data.uv_layers['atlas'].data.foreach_set('uv', np.concatenate([p.atlas for p in selfp]).ravel()); _sharp(so.data, ang); jobs.append((so, None, 0, 0))
        for p in hp:
            lo = _obj([p], 'L', False); lo.data.uv_layers['atlas'].data.foreach_set('uv', p.atlas.ravel()); _sharp(lo.data, ang); lo.hide_render = True
            bm_ = bpy.data.materials.new('low'); bm_.use_nodes = True; lo.data.materials.append(bm_); jobs.append((lo, p.high, p.ext, p.lod == 'one'))
    else: jobs.append((uo, None, 0, 0))
    sc = bpy.context.scene; sc.render.bake.margin = 0; sc.render.bake.use_clear = False; sc.render.bake.normal_space = 'TANGENT'
    sc.world.light_settings.distance = aod; S = size*ss; res = {}
    P = ['mask', 'color', 'rough', 'metal', 'normal', 'ao']+(['alpha'] if alpha else [])+(['emis'] if emis else [])
    for ps in P:
        im = bpy.data.images.new('bk_'+ps, S, S, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(np.zeros(S*S*4, 'f')); setpass(ps)
        sc.cycles.samples = {'ao': 48, 'mask': 1, 'normal': samples, 'metal': 4, 'alpha': 4, 'emis': 4}.get(ps, samples)
        for ob, hi, ext, solo in jobs:
            for o_ in [so, do]+[j[1] for j in jobs]:   # lod1 stand-ins see only what they are baked from
                if o_: o_.hide_render = o_ is not hi if solo else all(j[3] for j in jobs if j[1] is o_) and o_ not in (so, do)
            for m in ob.data.materials:
                nt = m.node_tree; t = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.name.startswith('BK')), None)
                if not t: t = nt.nodes.new('ShaderNodeTexImage'); t.name = 'BK'
                t.image = im; nt.nodes.active = t
                for n in nt.nodes: n.select = n == t
            ob.data.uv_layers['atlas'].active = True; ob.data.uv_layers['atlas'].active_render = True
            bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
            if hi: hi.select_set(True); ob.hide_render = False
            sc.render.bake.use_selected_to_active = bool(hi); sc.render.bake.cage_extrusion = ext; sc.render.bake.max_ray_distance = ext*2.5 if hi else 0
            bpy.ops.object.bake(type={'normal': 'NORMAL', 'ao': 'AO'}.get(ps, 'EMIT'), margin=0, use_clear=False)
            if hi: ob.hide_render = True
        a = np.zeros(S*S*4, 'f'); im.pixels.foreach_get(a); res[ps] = a.reshape(S, S, 4)[..., :3].copy(); bpy.data.images.remove(im)
    mk = res['mask'][..., 0] > .5
    def down(a, m):
        f = pushpull(a, m); return f.reshape(size, ss, size, ss, -1).mean((1, 3)) if ss > 1 else f
    n = res['normal']*2-1; bad = np.linalg.norm(n, axis=2) < .3; n[bad] = (0, 0, 1); n = down(n, mk); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-6)[..., None]
    n[..., 2] = np.maximum(n[..., 2], .15); n /= np.linalg.norm(n, axis=2)[..., None]
    ao = down(res['ao'][..., :1], mk); col = down(res['color'], mk)*(1-aow*(1-ao)**1.3)
    I = dict(color=col, normal=n*.5+.5, ao=ao, rough=down(res['rough'][..., :1], mk), metal=down(res['metal'][..., :1], mk), mask=mk)
    if alpha: I['alpha'] = down(res['alpha'][..., :1], mk) if ss > 1 else res['alpha'][..., :1]
    if emis: I['emis'] = down(res['emis'], mk)
    for o in (fl, do): 
        if o: bpy.data.objects.remove(o)
    if refs: bpy.data.objects.remove(ro)
    uo.hide_render = True
    return I

def srgb(a):
    a = np.clip(a, 0, 1); return np.where(a <= .0031308, a*12.92, 1.055*a**(1/2.4)-.055)

def pil(a):
    """float image, bottom row first -> PIL"""
    return Image.fromarray((np.clip(a, 0, 1)*255+.5).astype('u1')[::-1].copy())

def jpg(im, q, sub=2):
    b = io.BytesIO(); im.convert('RGB').save(b, 'JPEG', quality=q, subsampling=sub, optimize=True); return b.getvalue()

def pngpal(im, colors=256):
    """RGBA to a small palette PNG"""
    b = io.BytesIO(); im.convert('RGBA').quantize(colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(b, 'PNG', optimize=True); return b.getvalue()

# ------------------------------------------------------------------ meshes for export
def mesh_groups(parts, main, ang=35, tris=None):
    """-> {material: (pos, nrm, uv, idx, col)}; decimates to `tris` when given (dropping 'drop' parts first)"""
    parts = [p for p in parts if p.lod != ('drop' if tris is not None else 'one')]   # 'one' parts exist only in lod1
    groups = {}
    for p in parts: groups.setdefault(p.out or main, []).append(p)
    count = lambda ps: sum(len(f)-2 for p in ps for f in p.F)
    out = {}
    if tris is not None:
        fixed = count([p for p in parts if p.lod in ('keep', 'one')]); dyn = count([p for p in parts if p.lod == 'dec']); ratio = max((tris-fixed)/max(dyn, 1), .02)
    for g, ps in groups.items():
        res = []
        for sub in ('keep', 'dec') if tris is not None else (None,):
            q = [p for p in ps if sub is None or p.lod == sub or (sub == 'keep' and p.lod == 'one')]
            if not q: continue
            for custom in (False, True):
                r = [p for p in q if (p.nrm is not None) == custom]
                if not r: continue
                o = _obj(r, 'x', False); me = o.data
                uv = np.concatenate([p.atlas if p.atlas is not None else p.uv for p in r]); me.uv_layers['src'].data.foreach_set('uv', uv.astype('f').ravel()); me.uv_layers.remove(me.uv_layers['atlas'])
                if sub == 'dec' and ratio < 1 and not custom: decimate(o, max(int(count(r)*ratio), 2)); me = o.data
                _sharp(me, ang); me.calc_loop_triangles()
                nl = len(me.loops); vi = np.zeros(nl, 'i4'); me.loops.foreach_get('vertex_index', vi)
                co = np.zeros(len(me.vertices)*3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
                if custom: nr = np.concatenate([p.nrm for p in r]).astype('f')
                else: nr = np.zeros(nl*3, 'f'); me.corner_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3)
                uv = np.zeros(nl*2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
                cl = np.concatenate([p.col if p.col is not None else np.ones((sum(len(f) for f in p.F), 3)) for p in r]).astype('f') if custom and any(p.col is not None for p in r) else None
                ti = np.zeros(len(me.loop_triangles)*3, 'i4'); me.loop_triangles.foreach_get('loops', ti); res.append((co, nr, uv, ti, cl)); bpy.data.objects.remove(o)
        co = np.concatenate([r[0] for r in res]); nr = np.concatenate([r[1] for r in res]); uv = np.concatenate([r[2] for r in res]); of = 0; ti = []
        for r in res: ti.append(r[3]+of); of += len(r[0])
        ti = np.concatenate(ti); cl = None
        if any(r[4] is not None for r in res): cl = np.concatenate([r[4] if r[4] is not None else np.ones((len(r[0]), 3), 'f') for r in res])
        key = np.concatenate([np.round(co*1e5), np.round(nr*200), np.round(uv*8192)]+([np.round(cl*255)] if cl is not None else []), 1).astype('i8')
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); ti = inv[ti].reshape(-1, 3)
        ti = ti[(ti[:, 0] != ti[:, 1]) & (ti[:, 1] != ti[:, 2]) & (ti[:, 0] != ti[:, 2])]
        used = np.unique(ti); rm = np.zeros(len(first), 'i8'); rm[used] = np.arange(len(used)); ti = rm[ti]; first = first[used]
        c = co[first]; n = nr[first]; n = n/np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        y = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype('<f4')
        t = uv[first].astype('<f4').copy(); t[:, 1] = 1-t[:, 1]
        out[g] = (y(c), y(n), t, ti.astype('<u4').ravel(), None if cl is None else cl[first])
    return out

# ------------------------------------------------------------------ GLB
class Glb:
    def __init__(s, name):
        s.name = name; s.bin = bytearray(); s.j = dict(asset=dict(version='2.0', generator='port-calder props'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)]); s.mi = {}; s.tris = {}
    def view(s, b, target=None):
        while len(s.bin) % 4: s.bin.append(0)
        v = dict(buffer=0, byteOffset=len(s.bin), byteLength=len(b)); s.bin += b
        if target: v['target'] = target
        s.j['bufferViews'].append(v); return len(s.j['bufferViews'])-1
    def tex(s, data):
        web = data[8:12] == b'WEBP'; mime = 'image/webp' if web else 'image/png' if data[:4] == b'\x89PNG' else 'image/jpeg'
        s.j['images'].append(dict(bufferView=s.view(data), mimeType=mime)); k = len(s.j['images'])-1; s.j['textures'].append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=k))) if web else dict(source=k, sampler=0))
        if web: s.j['extensionsUsed'] = s.j['extensionsRequired'] = ['EXT_texture_webp']
        return dict(index=len(s.j['textures'])-1)
    def mat(s, name, **k):
        s.mi[name] = len(s.j['materials']); s.j['materials'].append(dict(name=name, **k))
    def acc(s, a, ct, ty, target, mm=False, norm=False):
        d = dict(bufferView=s.view(a.tobytes(), target), componentType=ct, count=len(a), type=ty)
        if norm: d['normalized'] = True
        if mm: d['min'] = [float(x) for x in a.min(0)]; d['max'] = [float(x) for x in a.max(0)]
        s.j['accessors'].append(d); return len(s.j['accessors'])-1
    def node(s, name, groups, t=None):
        pr = []; n = 0
        for m, (p, nr, uv, ix, cl) in groups.items():
            at = dict(POSITION=s.acc(p, 5126, 'VEC3', 34962, True), NORMAL=s.acc(nr, 5126, 'VEC3', 34962), TEXCOORD_0=s.acc(uv, 5126, 'VEC2', 34962))
            if cl is not None: at['COLOR_0'] = s.acc(np.concatenate([np.clip(cl*255+.5, 0, 255), np.full((len(cl), 1), 255)], 1).astype('u1'), 5121, 'VEC4', 34962, norm=True)
            small = len(p) < 65535; i = ix.astype('<u2' if small else '<u4'); ac = dict(bufferView=s.view(i.tobytes(), 34963), componentType=5123 if small else 5125, count=len(i), type='SCALAR'); s.j['accessors'].append(ac)
            pr.append(dict(attributes=at, indices=len(s.j['accessors'])-1, material=s.mi[m])); n += len(ix)//3
        s.j['meshes'].append(dict(name=name, primitives=pr)); nd = dict(name=name, mesh=len(s.j['meshes'])-1)
        if t is not None: nd['translation'] = [float(t[0]), float(t[2]), float(-t[1])]
        s.j['nodes'].append(nd); s.j['scenes'][0]['nodes'].append(len(s.j['nodes'])-1); s.tris[name] = n
    def save(s, path):
        for k in ('textures', 'images', 'samplers'):
            if not s.j['images']: s.j.pop(k, None)
        while len(s.bin) % 4: s.bin.append(0)
        s.j['buffers'] = [dict(byteLength=len(s.bin))]; j = json.dumps(s.j, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sIII4s', b'glTF', 2, 28+len(j)+len(s.bin), len(j), b'JSON')+j+struct.pack('<I4s', len(s.bin), b'BIN\0')+bytes(s.bin))

def pbr(g, name, I, q=(82, 80, 72), nsize=None, osize=None, alpha=False, cutoff=.5, extra=None, factor=None, share=None, nocolor=False):
    """add the baked material; share = texture refs from an earlier call"""
    if share: t = dict(share)
    else:
        S = I['color'].shape[0]; rs = lambda im, s_: im if not s_ or s_ == im.size[0] else im.resize((s_, s_), Image.LANCZOS)
        c = pil(srgb(I['color'])); t = {}
        if alpha: c.putalpha(pil(I['alpha'][..., 0])); t['c'] = g.tex(pngpal(c))
        else: t['c'] = g.tex(jpg(c, q[0]))
        if q[1]: t['n'] = g.tex(jpg(rs(pil(I['normal']), nsize), q[1], 0))
        t['o'] = g.tex(jpg(rs(pil(np.concatenate([I['ao'], np.clip(I['rough'], .04, 1), I['metal']], 2)), osize or S//2), q[2], 0))
        if 'emis' in I: t['e'] = g.tex(jpg(rs(pil(srgb(I['emis'])), min(S//2, 256)), 80))
    m = dict(pbrMetallicRoughness=dict(baseColorTexture=t['c'], metallicRoughnessTexture=t['o'], metallicFactor=1., roughnessFactor=1.), occlusionTexture=dict(t['o'], strength=.8))
    if 'n' in t: m['normalTexture'] = t['n']
    if 'e' in t: m['emissiveTexture'] = t['e']; m['emissiveFactor'] = [0, 0, 0]
    if factor: m['pbrMetallicRoughness']['baseColorFactor'] = list(factor)
    if alpha: m['alphaMode'] = 'MASK'; m['alphaCutoff'] = cutoff; m['doubleSided'] = True
    if extra: m.update(extra)
    g.mat(name, **m); return t

def finish(name, parts, size=512, lod1=None, special=None, ang=35, extra=None, emis=False, alpha=False, q=(82, 80, 72), osize=None, nsize=None, lodang=60, nodes=None, **bk):
    """bake, write lod0 (+lod1) and extra nodes. special: {material: glTF dict | 'share' | ('share',factor)}"""
    special = special or {}
    for k, v in special.items(): GROUPS[k] = dict(share=v == 'share' or isinstance(v, tuple))
    allp = parts+[p for v in (nodes or {}).values() for p in v]
    I = bake(allp, size=size, ang=ang, emis=emis, alpha=alpha, **bk)
    g = Glb(name); t = pbr(g, name, I, q=q, alpha=alpha, extra=extra, osize=osize, nsize=nsize)
    for k, v in special.items():
        if v == 'share': pbr(g, k, I, share=t, alpha=alpha, extra=extra)
        elif isinstance(v, tuple): pbr(g, k, I, share=t, alpha=alpha, factor=v[1], extra=dict(extra or {}, **(v[2] if len(v) > 2 else {})))
        else:
            v = json.loads(json.dumps(v)) if not any(isinstance(x, bytes) for x in v.values()) else dict(v); im = v.pop('image', None); em = v.pop('emimage', None)
            if im: v.setdefault('pbrMetallicRoughness', {})['baseColorTexture'] = g.tex(im)
            if em: v['emissiveTexture'] = g.tex(em)
            g.mat(k, **v)
    g.node('lod0', mesh_groups(parts, name, ang))
    if lod1: g.node('lod1', mesh_groups(parts, name, lodang, lod1))
    for k, v in (nodes or {}).items(): g.node(k, mesh_groups(v, name, ang))
    os.makedirs(OUT, exist_ok=True); g.save(OUT+name+'.glb')
    P = np.concatenate([p.V[np.unique(np.concatenate([list(f) for f in p.F]))] for p in parts if p.lod != 'one']); s_ = P.max(0)-P.min(0)
    print(f'DONE {name} tris {g.tris} size {s_.round(2)} z0 {P[:,2].min():.3f} KB {os.path.getsize(OUT+name+".glb")//1024}', flush=True); return I

GLASS = dict(pbrMetallicRoughness=dict(baseColorFactor=[.75, .85, .85, .18], metallicFactor=0., roughnessFactor=.04), alphaMode='BLEND')
