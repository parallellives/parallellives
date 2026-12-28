"""Leaf-cluster pictures: twigs with real leaves are modelled in 3D and rendered flat to small alpha atlases."""
import bpy, math, os, glob, numpy as np
from PIL import Image
import lib
from lib import SRC, WORK, lin
ACG = SRC+'acg/'

def leafset(n):
    """cut a leaf scan into single leaves -> [(u0,v0,u1,v1, stem_u)] with v up"""
    d = ACG+n+'/'; o = np.asarray(Image.open(glob.glob(d+'*_Opacity.jpg')[0]).convert('L').resize((256, 256), Image.BOX)) > 110; seen = np.zeros_like(o); out = []
    for y in range(256):
        for x in range(256):
            if o[y, x] and not seen[y, x]:
                st = [(y, x)]; seen[y, x] = 1; g = []
                while st:
                    a, b = st.pop(); g.append((a, b))
                    for c, e in ((a+1, b), (a-1, b), (a, b+1), (a, b-1)):
                        if 0 <= c < 256 and 0 <= e < 256 and o[c, e] and not seen[c, e]: seen[c, e] = 1; st.append((c, e))
                if len(g) > 350: g = np.array(g); y0, x0 = g.min(0)-1; y1, x1 = g.max(0)+2; b = g[g[:, 0] > g[:, 0].max()-4]; out.append((x0/256, 1-y1/256, x1/256, 1-y0/256, (b[:, 1].mean()+.5)/256))
    return d, out

class Clump:
    def __init__(s, seed): s.r = np.random.RandomState(seed); s.V = []; s.F = []; s.uv = []; s.c = []; s.m = []
    def add(s, V, F, uv, col, m):
        o = len(s.V); s.V += [tuple(v) for v in V]; s.F += [tuple(i+o for i in f) for f in F]; s.uv += uv; s.c += [col if not callable(col) else col(i) for f in F for i in f]; s.m += [m]*len(F)
    def frame(s, d, n):
        d = np.array(d, float); d /= np.linalg.norm(d); n = np.array(n, float); n = n-d*n.dot(d); n /= max(np.linalg.norm(n), 1e-6); return np.cross(d, n), d, n
    def leaf(s, p, d, n, L, box, col, fold=.18, curl=.25, m=0):
        x, y, z = s.frame(d, n); u0, v0, u1, v1, us = box; asp = (u1-u0)/(v1-v0); su = (us-u0)/(u1-u0); V = []; F = []; uv = []; nx, ny = 2, 4
        for j in range(ny+1):
            for i in range(nx+1): a, b = i/nx, j/ny; q = (a-su)*asp*L; V.append(np.array(p)+x*q+y*(b*L)*(1-.12*curl*b)+z*(abs(q)*fold*2-curl*L*b*b*.6))
        for j in range(ny):
            for i in range(nx): k = j*(nx+1)+i; F.append((k, k+1, k+nx+2, k+nx+1)); uv += [(u0+(u1-u0)*a/nx, v0+(v1-v0)*b/ny) for a, b in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
        s.add(V, F, uv, col, m)
    def stick(s, pts, r0, r1, col, m=1):
        P = np.array(pts, float); V = []; F = []; n = len(P)
        for i in range(n):
            t = P[min(i+1, n-1)]-P[max(i-1, 0)]; t /= np.linalg.norm(t); a = np.array([-t[1], t[0], 0]); a /= max(np.linalg.norm(a), 1e-6); r = r0+(r1-r0)*i/(n-1); V += [P[i]-a*r, P[i]+a*r+np.array([0, 0, 0]), P[i]+np.array([0, 0, r])]
        for i in range(n-1):
            for a, b in ((0, 2), (2, 1)): F.append((i*3+a, i*3+b, i*3+3+b, i*3+3+a))
        s.add(V, F, [(0, 0)]*(4*len(F)), col, m)

def render(clumps, name, size, cells, img=None, ss=2, aod=.12, aos=.75, up=.25):
    """clumps placed on a cells=(nx,ny) sheet, one unit each -> RGBA PIL picture (cached)"""
    cache = f'{WORK}leaf_{name}.png'
    if os.path.exists(cache) and not os.environ.get('FRESH'): return Image.open(cache).convert('RGBA')
    sc = bpy.data.scenes.new('leaf'); w = bpy.context.window
    old = bpy.context.scene; bpy.context.window.scene = sc
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 64; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.world = bpy.data.worlds.new('lw')
    objs = []; mats = []
    for k in range(2):
        m = bpy.data.materials.new('leafm%d' % k); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear(); at = N.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; em = N.new('ShaderNodeEmission'); out = N.new('ShaderNodeOutputMaterial'); ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = aod; ao.samples = 8
        mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0; mr.inputs[2].default_value = 1; mr.inputs[3].default_value = 1-aos; mr.inputs[4].default_value = 1; L.new(ao.outputs[1], mr.inputs[0])
        g = N.new('ShaderNodeNewGeometry'); dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; dt.inputs[1].default_value = (-.25, .75, .6); L.new(g.outputs['Normal'], dt.inputs[0]); li = N.new('ShaderNodeMapRange'); li.inputs[1].default_value = -.4; li.inputs[2].default_value = 1; li.inputs[3].default_value = 1-up; li.inputs[4].default_value = 1+up*.4; L.new(dt.outputs['Value'], li.inputs[0])
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(mr.outputs[0], mu.inputs[0]); L.new(li.outputs[0], mu.inputs[1]); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; L.new(at.outputs[0], mx.inputs[6])
        if k == 0 and img:
            t = N.new('ShaderNodeTexImage'); t.image = lib._img(glob.glob(img+'*_Color.jpg')[0]); o = N.new('ShaderNodeTexImage'); o.image = lib._img(glob.glob(img+'*_Opacity.jpg')[0], False); L.new(t.outputs[0], mx.inputs[7]); tr = N.new('ShaderNodeBsdfTransparent'); ms = N.new('ShaderNodeMixShader'); L.new(o.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs[0])
        else: mx.inputs[7].default_value = (1, 1, 1, 1); L.new(em.outputs[0], out.inputs[0])
        cc = N.new('ShaderNodeVectorMath'); cc.operation = 'SCALE'; L.new(mx.outputs[2], cc.inputs[0]); L.new(mu.outputs[0], cc.inputs['Scale']); L.new(cc.outputs[0], em.inputs[0]); mats.append(m)
    nx, ny = cells
    for i, c in enumerate(clumps):
        me = bpy.data.meshes.new('c'); me.from_pydata([(x+i % nx, y+ny-1-i//nx, z) for x, y, z in c.V], [], c.F); me.uv_layers.new(name='uv').data.foreach_set('uv', np.array(c.uv, 'f').ravel()); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', np.array([(*q[:3], 1) for q in c.c], 'f').ravel()); me.materials.append(mats[0]); me.materials.append(mats[1]); me.polygons.foreach_set('material_index', c.m); me.polygons.foreach_set('use_smooth', [True]*len(c.F)); o = bpy.data.objects.new('c', me); sc.collection.objects.link(o)
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = max(nx, ny); cam = bpy.data.objects.new('cam', cd); cam.location = (nx/2, ny/2, 5); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.resolution_x = size[0]*ss; sc.render.resolution_y = size[1]*ss; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = f'{WORK}leaf_{name}_{os.getpid()}_raw.png'; sc.render.film_transparent = True
    bpy.ops.render.render(write_still=True, scene=sc.name)
    im = Image.open(sc.render.filepath).convert('RGBA'); os.remove(sc.render.filepath); im = shrink(im, size); im.save(cache); bpy.context.window.scene = old
    for o in list(sc.collection.objects): bpy.data.objects.remove(o)
    bpy.data.scenes.remove(sc); return im

def shrink(im, size, boost=1.25):
    """alpha-weighted downsize, colours bled under the transparent parts, alpha slightly fattened for mip-mapping"""
    a = np.asarray(im, float)/255; k = im.width//size[0]; al = a[..., 3:]; c = a[..., :3]; h, w = size[1], size[0]; pa = (c*al).reshape(h, k, w, k, 3).mean((1, 3)); A = al.reshape(h, k, w, k, 1).mean((1, 3)); col = pa/np.maximum(A, 1e-4); m = np.clip(A[..., 0]*1.0, 0, 1)
    f = lib.pushpull(col, np.where(m > .08, 1., 0.)); A = np.clip(A*boost, 0, 1); return Image.fromarray((np.clip(np.concatenate([f, A], 2), 0, 1)*255+.5).astype('u1'))

def tone(im, target, sat=1.):
    """bring the mean colour (visible part, sRGB 0..255) to a wanted brightness, softening the green"""
    a = np.asarray(im, float).copy(); v = a[..., 3] > 128; c = a[..., :3]; g = c.mean(2, keepdims=True); c = g+(c-g)*sat; m = c[v].mean(); c = 255*np.clip(c/255, 0, 1)**(math.log(target/255)/math.log(m/255)); a[..., :3] = np.clip(c, 0, 255); return Image.fromarray((a+.5).astype('u1'))

def web(im, q=80):
    """RGBA picture -> WebP, with the colours under the transparent parts kept (they matter when it is made smaller)"""
    import io; b = io.BytesIO(); im.convert('RGBA').save(b, 'WEBP', quality=q, alpha_quality=92, method=6, exact=True); return b.getvalue()

def pal(im, k=255):
    """RGBA picture -> palette PNG by k-means (small, still smooth)"""
    a = np.asarray(im.convert('RGBA'), 'f').reshape(-1, 4).copy(); W = np.array([1, 1.2, .8, 1.3], 'f'); vis = a[:, 3] > 6; a[a[:, 3] < 7, 3] = 0; a[a[:, 3] > 248, 3] = 255; r = np.random.RandomState(1); hid = a[~vis]; hm = hid[:, :3].mean(0) if len(hid) else np.zeros(3)
    q = a[vis]*W; smp = q[r.choice(len(q), min(24000, len(q)), replace=False)]; C = smp[r.choice(len(smp), k, replace=False)].copy()
    def near(x, C): return np.concatenate([np.argmin(((b**2).sum(1)[:, None]-2*b@C.T+(C**2).sum(1)[None]), 1) for b in np.array_split(x, max(len(x)//20000, 1))])
    for _ in range(14):
        i = near(smp, C); n = np.bincount(i, minlength=k); s = np.stack([np.bincount(i, smp[:, j], minlength=k) for j in range(4)], 1); C = np.where(n[:, None] > 0, s/np.maximum(n, 1)[:, None], smp[r.randint(0, len(smp), k)])
    idx = np.zeros(len(a), 'u1'); idx[vis] = near(q, C)+1; P = np.concatenate([[[*hm, 0]], C/W]); P = np.clip(P+.5, 0, 255).astype('u1'); o = Image.fromarray(idx.reshape(im.height, im.width), 'P'); o.putpalette(P[:, :3].tobytes()); import io; b = io.BytesIO(); o.save(b, 'PNG', transparency=P[:, 3].tobytes(), optimize=True); return b.getvalue()

# ------------------------------------------------------------------ recipes
def twigs(c, n_side, L=.86, spread=48, lean=0.):
    """a main twig with side twigs from the bottom middle of the cell; returns points where leaves sit: (p, dir)"""
    r = c.r; sites = []; bend = r.uniform(-.1, .1)+lean; main = [np.array([.5+bend*math.sin(t*2.2)*.8, .02+L*t, .02*math.sin(3*t)]) for t in np.linspace(0, 1, 9)]; c.stick(main, .008, .003, lin('#5b4a34')[:3])
    for i in range(2, 9): d = main[i]-main[i-1]; sites.append((main[i], d))
    for k in range(n_side):
        t = .12+.78*k/max(n_side-1, 1); i = int(t*8); p = main[i]+(main[min(i+1, 8)]-main[i])*(t*8-i); s = 1 if k % 2 else -1; a = math.radians(spread+r.uniform(-12, 12)-18*t); l = (.46-.2*abs(t-.35)-.1*t)*r.uniform(.85, 1.1); d = np.array([s*math.sin(a), math.cos(a), r.uniform(-.25, .35)]); q = [p+d*l*u+np.array([0, -.05*u*u, 0]) for u in np.linspace(0, 1, 6)]; c.stick(q, .005, .002, lin('#64563a')[:3])
        for j in range(1, 6): sites.append((q[j], d))
    return sites

def leafy(name, sets, seed, size=(1024, 1024), cells=(2, 2), n_side=13, ls=.13, per=4, tint=('#5d7a35', '#8aa24e'), face=.9, m=1.35, spread=48, keep=None, L=.8):
    d, B = leafset(sets); B = [B[i] for i in keep] if keep else B; C = []; base = np.array(lin('#ffffff')[:3])
    a, b = (np.array(lin(t)[:3]) for t in tint)
    for i in range(cells[0]*cells[1]):
        c = Clump(seed*10+i); r = c.r
        for p, dr in twigs(c, n_side, L, spread):
            for k in range(per):
                s = r.choice([-1, 1]); th = math.radians(r.uniform(20, 85))*s; dd = np.array([dr[0]*math.cos(th)-dr[1]*math.sin(th), dr[0]*math.sin(th)+dr[1]*math.cos(th), 0]); dd /= np.linalg.norm(dd); dd = dd+np.array([0, -.25, r.uniform(-.45, .45)]); n = np.array([r.normal()*.5, r.normal()*.45+.25, face]); l = ls*r.uniform(.72, 1.15); col = (a+(b-a)*r.beta(1.6, 1.6))*m
                q = p+np.array([0, 0, r.uniform(-.06, .08)]); e = q+dd/np.linalg.norm(dd)*l
                if not (.02 < e[0] < .98 and .02 < e[1] < .985): dd = np.array([.5, .5, 0])-q*np.array([1, 1, 0])+np.array([0, .2, .3]); l *= .85
                c.leaf(q, dd, n, l, B[r.randint(len(B))], tuple(col), r.uniform(.05, .3), r.uniform(.05, .5))
        C.append(c)
    return render(C, name, size, cells, d)

_unit = lambda v: v/max(np.linalg.norm(v), 1e-9)
def spray(name, sets, seed, ls=.12, shoots=7, dense=1., tint=('#7f8a5c', '#b9bd86'), m=1.1, spread=50, size=(1024, 1024), cells=(2, 2), keep=None, L=.8, sag=.25, fold=.25):
    """one twig from the lower edge up, side shoots left and right in turn, a leaf at every knot: single leaves with air between them, as they grow"""
    d, B = leafset(sets); B = [B[i] for i in keep] if keep else B; C = []; a, b = (np.array(lin(t)[:3]) for t in tint)
    for i in range(cells[0]*cells[1]):
        c = Clump(seed*10+i); r = c.r; bend = r.uniform(-.16, .16); wood_ = lin('#6a5a42')[:3]; main = [np.array([.5+bend*math.sin(t*2.4)*.7, .015+L*t, .03*math.sin(3*t)]) for t in np.linspace(0, 1, 13)]; c.stick(main, .0075, .0025, wood_); K = []
        for k in range(shoots):
            t = .10+.80*(k+r.uniform(-.25, .25))/max(shoots-1, 1); j = int(np.clip(t*12, 0, 11)); p = main[j]; s = 1 if (k+i) % 2 else -1; an = math.radians(spread+r.uniform(-14, 12)-20*t); l = (.50-.30*abs(t-.38)-.16*t)*r.uniform(.8, 1.12); e = np.array([s*math.sin(an), math.cos(an), r.uniform(-.2, .3)]); q = [p+e*l*u+np.array([0, -sag*l*u*u*.5+.04*l*math.sin(5*u+k), 0]) for u in np.linspace(0, 1, 7)]; c.stick(q, .0045, .0018, wood_); K.append((q, l))
        K.append((main[5:], L*.6))
        for q, l in K:
            n = max(int(round(l/(ls*.42)*dense)), 3); q = np.array(q)
            for k in range(n+1):
                f = (k+.7)/(n+.7)*(len(q)-1); j = min(int(f), len(q)-2); p = q[j]+(q[j+1]-q[j])*(f-j); e = _unit(q[j+1]-q[j]); end = k == n; an = 0 if end else math.radians(r.uniform(38, 72))*(1 if k % 2 else -1); w = np.array([e[0]*math.cos(an)-e[1]*math.sin(an), e[0]*math.sin(an)+e[1]*math.cos(an), 0]); w = _unit(w+np.array([0, -sag*r.uniform(.2, 1.1), r.uniform(-.35, .35)])); g = ls*(.62+.5*min(k/(n*.6), 1))*r.uniform(.8, 1.15); z = np.array([r.normal()*.42, r.normal()*.38+.15, 1.]); h = r.beta(1.5, 1.7); col = (a+(b-a)*h)*m*r.uniform(.82, 1.12); p = p+np.array([0, 0, r.uniform(-.05, .06)]); x = p+w*g
                if not (.015 < x[0] < .985 and .015 < x[1] < .985): continue
                c.leaf(p, w, z, g, B[r.randint(len(B))], tuple(col), r.uniform(.08, fold), r.uniform(.1, .55))
        C.append(c)
    return render(C, name, size, cells, d, aod=.07, aos=.6, up=.22)

def needles(name, seed, size=(1024, 1024), cells=(2, 2)):
    """pine sprays: round bursts of long needles at the ends of a few short twigs"""
    C = []; a, b = (np.array(lin(q)[:3]) for q in ('#2f4422', '#8fa256'))
    for i in range(cells[0]*cells[1]):
        c = Clump(seed*10+i); r = c.r; tips = [(np.array([.5+r.uniform(-.05, .05), .82, .05]), .165)]
        for s, y, R in ((-.75, .72, .15), (.75, .75, .15), (-1.35, .53, .15), (1.35, .56, .15), (0, .62, .15), (-1.2, .3, .14), (1.2, .33, .14), (-.45, .45, .15), (.5, .42, .15), (0, .27, .14)): tips.append((np.array([.5+s*r.uniform(.2, .27)+(0 if s else r.uniform(-.08, .08)), y+r.uniform(-.05, .05), r.uniform(-.1, .1)]), R*r.uniform(.9, 1.1)))
        for k, (t, R) in enumerate(tips):
            p0 = np.array([.5, .02 if k == 0 else max(t[1]-.2, .06), 0]); c.stick([p0+(t-p0)*u+np.array([0, -.03*math.sin(u*3.1), 0]) for u in np.linspace(0, 1, 6)], .007, .004, lin('#5e4630')[:3]); ax = t-p0; ax /= np.linalg.norm(ax)
            for _ in range(150):
                q = r.normal(size=3)+ax*.75; q /= np.linalg.norm(q); st = t-ax*r.uniform(0, .1); l = R*r.uniform(.72, 1.05); e = st+q*l+np.array([0, -.012, 0])
                if not (.012 < e[0] < .988 and .012 < e[1] < .985): continue
                w = np.cross(q, [0, 0, 1]); w /= max(np.linalg.norm(w), 1e-3); w *= .0028; h = np.clip(.5+q[2]*.45+r.normal()*.12, 0, 1); m = (st+e)/2; lo = tuple(a*(.45+.5*h)); hi = tuple((a+(b-a)*h)*r.uniform(.85, 1.15)); cs = (lo, lo, hi, hi, hi)
                c.add([st-w*.7, st+w*.7, m+w, e, m-w], [(0, 1, 2, 3, 4)], [(0, 0)]*5, lambda n, cs=cs: cs[n], 1)
        C.append(c)
    return render(C, name, size, cells, None, aod=.05, aos=.55)

def petals(c, p, n, R, k, col, col2, w=.62, cup=.35, notch=True):
    """one open flower facing n"""
    r = c.r; n = np.array(n, float); n /= np.linalg.norm(n); x = np.cross(n, [.3, 1, .2]); x /= np.linalg.norm(x); y = np.cross(n, x); a0 = r.uniform(0, 6)
    for i in range(k):
        a = a0+2*math.pi*i/k; d = x*math.cos(a)+y*math.sin(a); s = np.cross(n, d); V = [p+d*R*.08, p+d*R*.5+s*R*w*.42+n*R*cup*.25, p+d*R*.95+s*R*w*.34+n*R*cup*.6, p+d*R*(.88 if notch else 1.05)+n*R*cup*.62, p+d*R*.95-s*R*w*.34+n*R*cup*.6, p+d*R*.5-s*R*w*.42+n*R*cup*.25, p+d*R*.5+n*R*cup*.12]; g = r.uniform(.88, 1.08)
        c.add(V, [(0, 1, 6), (1, 2, 3, 6), (6, 3, 4, 5), (0, 6, 5)], [(0, 0)]*14, lambda q: tuple((np.array(col2) if q in (0, 6) else np.array(col))*g), 1)
    V = [p+n*R*.12]+[p+(x*math.cos(t)+y*math.sin(t))*R*.17+n*R*.06 for t in np.arange(6)*math.pi/3]; return V

def blossom(name, seed, size=(1024, 1024), cells=(2, 2)):
    d, B = leafset('LeafSet014'); C = []
    for i in range(cells[0]*cells[1]):
        c = Clump(seed*10+i); r = c.r; pk = [np.array(lin(q)[:3]) for q in ('#f7d5de', '#f3c1cf', '#fbe9ec', '#eeb0c3')]
        for p, dr in twigs(c, 9, .84, 50):
            for k in range(r.randint(2, 5)):
                q = p+r.normal(size=3)*np.array([.045, .045, .04]); R = r.uniform(.036, .05); q[:2] = np.clip(q[:2], .05, .95); n = np.array([r.normal()*.6, r.normal()*.5+.15, .8]); V = petals(c, q, n, R, 5, pk[r.randint(4)], lin('#dd7f9d')[:3], .85, .35); c.add(V, [(0, a+1, (a+1) % 6+1) for a in range(6)], [(0, 0)]*18, lin('#d9a045')[:3], 1)
            if r.rand() < .22: c.leaf(p, np.array([r.normal(), .6, .2]), [r.normal()*.4, .2, 1], .1, B[r.randint(len(B))], tuple(np.array(lin('#a08a55')[:3])*1.4))
        C.append(c)
    return render(C, name, size, cells, d, aod=.06, aos=.45, up=.15)

def meadow(name, size=(512, 512), cells=(2, 2)):
    """flower-bed cells: daisies, red tulip-like cups, lavender, low foliage"""
    d, B = leafset('LeafSet020'); C = []; gr = lambda r: tuple(np.array(lin('#6f8f45')[:3])*r.uniform(.7, 1.25))
    for i in range(cells[0]*cells[1]):
        c = Clump(77+i); r = c.r
        for k in range(46 if i != 3 else 95): x = r.uniform(.12, .88); a = r.uniform(-.7, .7); c.leaf([x, -.01, r.uniform(-.2, .2)], [a, 1, r.uniform(-.3, .5)], [r.normal()*.5, 0, 1], r.uniform(.22, .42) if i != 3 else r.uniform(.3, .62), B[r.randint(len(B))], tuple(np.array(lin('#6c8a45')[:3])*r.uniform(1., 1.7)), .2, r.uniform(.1, .7))
        n = (15, 11, 19, 0)[i]
        for k in range(n):
            x0 = .1+.8*(k+.5)/n; x1 = np.clip(x0+r.uniform(-.1, .1), .1, .9); h = r.uniform(.5, .88); z = r.uniform(-.1, .25); st = [np.array([x0+(x1-x0)*t*t, h*t, z]) for t in np.linspace(0, 1, 6)]; c.stick(st, .005, .004, gr(r)); p = st[-1]
            if i == 0:
                V = petals(c, p, [r.normal()*.5, .55, .8], r.uniform(.06, .08), 13, np.array(lin('#f6f4ee')[:3]), lin('#e9e4d2')[:3], .34, .12, False); c.add(np.array(V)+np.array([0, 0, .004]), [(0, a+1, (a+1) % 6+1) for a in range(6)], [(0, 0)]*18, lin('#e7ac24')[:3], 1)
            elif i == 1:
                q = np.array(lin(('#c92f2b', '#d9543a', '#b3203a', '#e9853f')[r.randint(4)])[:3])
                for lay in range(2): petals(c, p-np.array([0, .035-.012*lay, 0]), [r.normal()*.12, 1, .32], .075, 4, q*(1.-.15*lay), q*.6, .95, 1.15, False)
            else:
                for j in range(26): t = j/26; q = p+np.array([r.normal()*.014*(1.2-t), -.27*(1-t)+.02, r.normal()*.014]); petals(c, q, r.normal(size=3)+np.array([0, .4, .5]), .019*(1.15-.5*t), 4, np.array(lin(('#8a78c4', '#7463b0', '#a08fd6')[r.randint(3)])[:3]), lin('#5b4a94')[:3], .9, .3, False)
        C.append(c)
    return render(C, name, size, cells, d, aod=.1, aos=.7, up=.2)

def grass(name, size=(512, 256), cells=(2, 1)):
    d, B = leafset('Foliage001'); C = []
    B = [b for b in B if b[3]-b[1] > .5]
    for i in range(2):
        c = Clump(31+i); r = c.r
        for k in range(75): x = .5+r.normal()*.13; a = (x-.5)*2.2+r.normal()*.22; c.leaf([x, -.02, r.uniform(-.12, .12)], [a, 1, r.uniform(-.2, .5)], [r.normal()*.6, 0, 1], r.uniform(.45, .92), B[r.randint(len(B))], tuple(np.array(lin(('#93a660', '#7f9a50', '#b1ab6c')[r.choice(3, p=[.45, .4, .15])])[:3])*r.uniform(1.5, 2.5)), .1, r.uniform(.15, .95))
        C.append(c)
    return render(C, name, size, cells, d, aod=.1, aos=.7)
