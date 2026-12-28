# The bench for the characters of Seoul and Bengaluru: a figure as plain arrays (points, weights, corners, colours), cut, joined, bent and painted, then written in the game's own format.
# Heads of the same sex share one layout of the face picture, so a face can be mixed from several and hair, clothes and faces can come from different figures.
import json, os, numpy as np
from PIL import Image, ImageFilter
W = os.environ.get('W', '.'); N = 1024 # working size of every picture
SKIP = ('Eye', 'Mouth', 'Lip', 'lip', 'Cheek', 'brow', 'Caninus', 'Masseter', 'MJaw', 'MNose', 'MTongue')
lin = lambda a: np.power(np.clip(a, 0, 1), 2.2); srgb = lambda a: np.power(np.clip(a, 0, 1), 1 / 2.2); LUM = np.array([.3, .59, .11]); lum = lambda a: a @ LUM
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
class Fig:
    def __init__(s, **k): s.__dict__.update(k)
    def copy(s): return Fig(**{k: (v.copy() if hasattr(v, 'copy') else v) for k, v in s.__dict__.items()})
    # only the triangles in mask m, and only the points they need
    def take(s, m):
        t = s.tri[m]; u, inv = np.unique(t, return_inverse=True); return Fig(co=s.co[u], w=s.w[u], tri=inv.reshape(-1, 3), uv=s.uv[m], n=s.n[m], part=s.part[m], rest=s.rest, par=s.par, names=s.names)
    def add(s, o):
        k = len(s.co); s.co = np.vstack([s.co, o.co]); s.w = np.vstack([s.w, o.w]); s.tri = np.vstack([s.tri, o.tri + k]); s.uv = np.concatenate([s.uv, o.uv]); s.n = np.concatenate([s.n, o.n]); s.part = np.concatenate([s.part, o.part]); return s
    def ix(s, name): return s.names.index(name)
    def joint(s, name): return s.rest[s.ix(name)][:3, 3]
def load(name): # parts: 0 body, 1 head, 2 hair (cut out with alpha), 3 and up: other materials, in their order
    z = np.load(f'{W}/npz/{name}.npz'); mats = [str(x).lower() for x in z['mats']]; names = [str(x).replace('Bip01 ', '') for x in z['names']]; nb = len(names); nv = len(z['co'])
    kind = []; e = 3
    for m in mats:
        k = 2 if 'opacity' in m else 1 if 'head' in m else 0 if 'body' in m or 'color' in m else None
        if k is None: k = e; e += 1
        kind.append(k)
    w = np.zeros((nv, nb), 'f4'); q = z['w']; np.add.at(w, (q[:, 0].astype(int), q[:, 1].astype(int)), q[:, 2].astype('f4')); w /= np.maximum(w.sum(1, keepdims=True), 1e-9); tl = z['tl']
    return Fig(co=z['co'].astype(float), w=w, tri=z['lv'][tl], uv=z['uv'][tl].astype(float), n=unit(z['n'][tl].astype(float)), part=np.array(kind)[z['tm']], rest=z['rest'].astype(float), par=z['par'].copy(), names=names)
# normals of the points from the surface, welded where points lie on each other
def surface(co, tri, weld=True):
    f = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]]); n = np.zeros_like(co); [np.add.at(n, tri[:, k], f) for k in range(3)]
    if weld: _, i = np.unique(np.round(co, 4), axis=0, return_inverse=True); i = i.reshape(-1); s = np.zeros((i.max() + 1, 3)); np.add.at(s, i, n); n = s[i]
    return unit(n)
# points moved: the shading normals turn with the surface
def move(f, co):
    a, b = surface(f.co, f.tri), surface(co, f.tri); f.n = unit(f.n + (b - a)[f.tri]); f.co = co; return f
# where a spot of picture layout uv lies on the figure (triangles T of it); of several, the one nearest to the point at
def at_uv(f, sel, uv, at=None, tol=.004):
    t = np.where(sel)[0]; A, B, C = (f.uv[t, k] for k in range(3)); d = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1]); ok = np.abs(d) > 1e-10; t, A, B, C, d = t[ok], A[ok], B[ok], C[ok], d[ok]; P = np.full((len(uv), 3), np.nan); T = np.full(len(uv), -1); Bc = np.zeros((len(uv), 3)); co = f.co[f.tri[t]]
    for i in range(0, len(uv), 200):
        q = uv[i:i + 200, None]; u = ((B[:, 1] - C[:, 1]) * (q[..., 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (q[..., 1] - C[:, 1])) / d; v = ((C[:, 1] - A[:, 1]) * (q[..., 0] - C[:, 0]) + (A[:, 0] - C[:, 0]) * (q[..., 1] - C[:, 1])) / d; w = 1 - u - v; m = np.minimum(np.minimum(u, v), w); size = np.sqrt(np.abs(d)); inside = m * size > -tol
        for j in range(len(q)):
            c = np.where(inside[j])[0]
            if not len(c): continue
            b = np.clip(np.stack([u[j, c], v[j, c], w[j, c]], -1), 0, 1); b /= b.sum(-1, keepdims=True); p = (b[..., None] * co[c]).sum(1); r = -np.minimum(m[j, c] * size[c], 0) * 5
            if at is not None: r = r + np.linalg.norm(p - at[i + j], axis=1)
            k = r.argmin(); P[i + j] = p[k]; T[i + j] = t[c[k]]; Bc[i + j] = b[k]
    return P, T, Bc
def near(a, b, k=4): # for each of a: the k nearest of b, and how far
    I = np.zeros((len(a), k), int); D = np.zeros((len(a), k))
    for i in range(0, len(a), 400): d = ((a[i:i + 400, None] - b[None]) ** 2).sum(-1); j = np.argpartition(d, k - 1, axis=1)[:, :k]; e = np.take_along_axis(d, j, 1); o = e.argsort(1); I[i:i + 400] = np.take_along_axis(j, o, 1); D[i:i + 400] = np.sqrt(np.take_along_axis(e, o, 1))
    return I, D
def smooth(f, v, n=10, k=.5, keep=None): # values on the points, evened out along the edges
    e = np.vstack([f.tri[:, [0, 1]], f.tri[:, [1, 2]], f.tri[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]]); c = np.bincount(e[:, 0], minlength=len(f.co)).astype(float); c[c == 0] = 1; v = v.astype(float).copy(); v0 = v.copy()
    for _ in range(n):
        s = np.zeros_like(v); np.add.at(s, e[:, 0], v[e[:, 1]]); v = v * (1 - k) + (s.T / c).T * k
        if keep is not None: v[keep] = v0[keep]
    return v
# ---- pictures: arrays N x N x 3 in linear light, row 0 on top
def pic(name, kind, size=N, raw=False):
    p = f'{W}/tex/{name}/{kind}.png'
    if not os.path.exists(p): return None
    im = Image.open(p); a = np.asarray(im.resize((size, size), Image.LANCZOS) if im.size != (size, size) else im).astype(float) / 255
    return a if raw or a.ndim < 3 else np.dstack([lin(a[..., :3]), a[..., 3:]]) if a.shape[2] == 4 else lin(a)
def blur(a, r): # wide blurs go through a smaller picture
    a = np.asarray(a, float); k = 1
    while r / k > 6 and k < 32: k *= 2
    def one(c):
        im = Image.fromarray(c.astype('f4'), 'F'); w, h = im.size
        if k > 1: im = im.resize((w // k, h // k), Image.BOX)
        x = np.asarray(im); R = max(1, int(round(r / k * 2.6))); g = np.exp(-.5 * (np.arange(-R, R + 1) / (r / k)) ** 2); g /= g.sum(); x = np.pad(x, R, 'edge'); x = sum(q * x[:, i:x.shape[1] - 2 * R + i] for i, q in enumerate(g)); x = sum(q * x[i:x.shape[0] - 2 * R + i] for i, q in enumerate(g)); im = Image.fromarray(x.astype('f4'), 'F')
        return np.asarray(im.resize((w, h), Image.BILINEAR) if k > 1 else im, float)
    return one(a) if a.ndim == 2 else np.dstack([one(a[..., i]) for i in range(a.shape[2])])
def fill(a, m): # carries the colours of the places where m is 1 over the rest, near ones first
    o = np.zeros_like(a) + np.median(a[m > .5], 0)
    for r in (96, 40, 16, 7, 3): k = blur(m, r); c = blur(a * (m[..., None] if a.ndim == 3 else m), r); g = np.clip(k * 40, 0, 1); v = (c.T / np.maximum(k.T, 1e-6)).T; g3 = g[..., None] if a.ndim == 3 else g; o = o * (1 - g3) + v * g3
    m3 = m[..., None] if a.ndim == 3 else m; return o * (1 - m3) + a * m3
def draw(f, sel, vals, size=N, pad=6): # values at the corners (nt,3,k) of the chosen triangles painted into the picture layout; gives the picture and where it is covered
    k = vals.shape[-1]; SH, SW = size if isinstance(size, tuple) else (size, size); O = np.zeros((SH, SW, k)); C = np.zeros((SH, SW), bool)
    for t in np.where(sel)[0]:
        q = f.uv[t] % 1.00001 * (SW, SH); x = q[:, 0] - .5; y = SH - q[:, 1] - .5; x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), SW - 1); y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), SH - 1); d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
        X, Y = np.arange(x0, x1 + 1)[None], np.arange(y0, y1 + 1)[:, None]; u = ((y[1] - y[2]) * (X - x[2]) + (x[2] - x[1]) * (Y - y[2])) / d; v = ((y[2] - y[0]) * (X - x[2]) + (x[0] - x[2]) * (Y - y[2])) / d; e = 1 - u - v; ok = (u > -.03) & (v > -.03) & (e > -.03)
        if ok.any(): O[y0:y1 + 1, x0:x1 + 1][ok] = (u[..., None] * vals[t, 0] + v[..., None] * vals[t, 1] + e[..., None] * vals[t, 2])[ok]; C[y0:y1 + 1, x0:x1 + 1] |= ok
    cov = C.copy()
    for _ in range(pad):
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): s = np.roll(C, (dy, dx), (0, 1)); m = ~C & s; O[m] = np.roll(O, (dy, dx), (0, 1))[m]; C = C | m
    return O, cov, C
# ---- writing
def close(l, n, e): # the closing cloth of a skirt (wear.closing) with n corners, seen from below
    k = len(l['co']) - 1; i = np.append(np.arange(0, k, k // n), k); co, w = l['co'][i], l['w'][i]; m = len(i) - 1; a = np.arange(m); t = np.stack([a, (a + 1) % m, np.full(m, m)], 1); up = np.cross(co[t[0, 1]] - co[t[0, 0]], co[m] - co[t[0, 0]])[1] > 0; t = t[:, ::-1] if up else t; return co, t, np.tile([l['uv'][0], l['uv'][1] * e], (m, 3, 1)), np.tile([0., -1, 0], (m, 3, 1)), w
def write(f, out, color, normal, hair=None, strip=0, lids=(), tris=(1e9, 2600, 700), q=(84, 86, 82), lods=True):
    import bpy
    f = f.copy(); f.part[f.part == 5] = 1; keep = f.part >= 0; f = f.take(keep); nb = len(f.names); face = np.array([any(k in n for k in SKIP) for n in f.names]); head = f.ix('Head'); tidy = f.w.copy(); tidy[tidy < .004] = 0; f.w = tidy / np.maximum(tidy.sum(1, keepdims=True), 1e-9)
    g = [(np.array(m[:3, 3]), rotq(m[:3, :3])) for m in f.rest]; bones = []
    for k, (l, r) in enumerate(g):
        if f.par[k] < 0: t, rr = l, r
        else: pl, pr = g[f.par[k]]; t = rotv(qinv(pr), l - pl); rr = qmul(qinv(pr), r)
        R = qmat(r); inv = np.hstack([R.T, (-R.T @ l)[:, None]]); bones.append(dict(n=f.names[k], p=int(f.par[k]), t=[round(float(x), 5) for x in t], r=[round(float(x), 5) for x in rr], i=[round(float(x), 5) for x in inv.reshape(-1)]))
    # corners to the shared picture: body left, head right, hair on its own
    UV = f.uv.copy(); b, h = f.part == 0, f.part == 1; UV[~(f.part == 2)] = np.where((UV[~(f.part == 2)] < 0) | (UV[~(f.part == 2)] > 1), UV[~(f.part == 2)] % 1., UV[~(f.part == 2)]); UV[b, :, 0] = UV[b, :, 0] * .5; UV[h, :, 0] = UV[h, :, 0] * .5 + .5; e = strip / (N + strip); UV[b | h, :, 1] = e + UV[b | h, :, 1] * (1 - e); UV[f.part == 4, :, 1] *= e; grp = (f.part == 2).astype(int); L = []; blob = []; off = 0; nt = len(f.tri)
    for lod, goal in enumerate(tris if lods else tris[:1]):
        if nt <= goal: co, tri, uv, no, pt, w = f.co, f.tri, UV, f.n, grp, f.w
        else: co, tri, uv, no, pt, w = shrink(bpy, f, UV, grp, goal / nt)
        for l in lids: c_, t_, u_, n_, w_ = close(l, (24, 12, 8)[lod], e); tri = np.vstack([tri, t_ + len(co)]); co = np.vstack([co, c_]); uv = np.concatenate([uv, u_]); no = np.concatenate([no, n_]); pt = np.append(pt, np.zeros(len(t_), int)); w = np.vstack([w, w_])
        w = w.copy()
        if lod >= 1: w[:, head] += w[:, face].sum(1); w[:, face] = 0
        if lod >= 2:
            for k, n in enumerate(f.names):
                if 'Finger' in n: w[:, f.ix(n.split(' Finger')[0] + ' Hand')] += w[:, k]; w[:, k] = 0
        J = np.argsort(-w, axis=1, kind='stable')[:, :4]; V = np.take_along_axis(w, J, 1); V /= np.maximum(V.sum(1, keepdims=True), 1e-9); V8 = np.round(V * 255).astype(int); V8[:, 0] += 255 - V8.sum(1); J[V8 == 0] = 0
        c = tri.reshape(-1); key = np.column_stack([c, np.repeat(pt, 3), np.round(uv.reshape(-1, 2) * 8192).astype(int), np.round(no.reshape(-1, 3) * (20 if lod == 0 else 5)).astype(int)]); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); PP = co[c[first]]; UU = uv.reshape(-1, 2)[first]; NN = no.reshape(-1, 3)[first]; J2, V2 = J[c[first]], V8[c[first]]; T = inv.reshape(-1, 3); order = np.concatenate([np.where(pt == 0)[0], np.where(pt == 1)[0]]); T = T[order]
        # points in the order they are used: kinder to the graphics card
        u, i0 = np.unique(T.reshape(-1), return_index=True); rank = np.empty(len(first), int); o = u[np.argsort(i0)]; rank[o] = np.arange(len(o)); T = rank[T]; PP, UU, NN, J2, V2 = PP[o], UU[o], NN[o], J2[o], V2[o]; assert len(o) < 65536
        lo = PP.min(0); sc = (PP.max(0) - lo).max(); parts = [np.round((PP - lo) / sc * 65535).astype('<u2'), np.round(np.clip(np.column_stack([UU[:, 0], 1 - UU[:, 1]]), 0, 1) * 65535).astype('<u2'), np.round(unit(NN) * 127).astype('i1'), J2.astype('u1'), V2.astype('u1'), T.astype('<u2').reshape(-1)]
        rec = dict(v=len(PP), i=[int((pt == 0).sum()) * 3, int((pt == 1).sum()) * 3], lo=[round(float(x), 5) for x in lo], sc=round(float(sc), 6), o=[])
        for p in parts: x = p.tobytes(); x += b'\0' * (-len(x) % 4); rec['o'].append(off); blob.append(x); off += len(x)
        L.append(rec)
    if not lods: L = L * 3
    os.makedirs(os.path.dirname(out), exist_ok=True); hd = json.dumps(dict(id=os.path.basename(out), bones=bones, lods=L), separators=(',', ':')).encode(); hd += b' ' * (-len(hd) % 4); open(out + '.bin', 'wb').write(np.array([len(hd)], '<u4').tobytes() + hd + b''.join(blob)); im = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8'))
    if color is None: return dict(tri=[sum(l['i']) // 3 for l in L], v=[l['v'] for l in L], kb=round(os.path.getsize(out + '.bin') / 1024)) # only the shape (pieces.py)
    im(srgb(color)).save(out + '_c.webp', quality=q[0], method=6); im(normal).save(out + '_n.webp', quality=q[1], method=6)
    if hair is not None: im(np.dstack([srgb(hair[..., :3]), hair[..., 3]])).save(out + '_h.webp', quality=q[2], method=6, exact=True)
    size = sum(os.path.getsize(out + e) for e in ('.bin', '_c.webp', '_n.webp', '_h.webp') if os.path.exists(out + e) and (e != '_h.webp' or hair is not None)); return dict(tri=[sum(l['i']) // 3 for l in L], v=[l['v'] for l in L], kb=round(size / 1024))
def shrink(bpy, f, UV, grp, ratio): # fewer triangles, by Blender's decimate (processor only)
    import bmesh
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(map(float, p)) for p in f.co], [], [tuple(map(int, t)) for t in f.tri]); ob = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(ob); ul = me.uv_layers.new(name='u'); lp = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lp); assert (lp == f.tri.reshape(-1)).all(), 'faces were dropped'
    ul.data.foreach_set('uv', UV.reshape(-1).astype('f4')); [me.materials.append(bpy.data.materials.new(str(k))) for k in range(2)]; me.polygons.foreach_set('material_index', grp.astype('i4')); me.polygons.foreach_set('use_smooth', np.ones(len(grp), bool)); used = np.where(f.w.max(0) > 0)[0]
    for k in used:
        vg = ob.vertex_groups.new(name=str(k)); i = np.where(f.w[:, k] > 0)[0]; [vg.add([int(j)], float(f.w[j, k]), 'REPLACE') for j in i]
    m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = True; dg = bpy.context.evaluated_depsgraph_get(); d = ob.evaluated_get(dg).to_mesh(); d.calc_loop_triangles(); nv = len(d.vertices); co = np.empty(nv * 3); d.vertices.foreach_get('co', co); co = co.reshape(-1, 3); uv = np.empty(len(d.loops) * 2); d.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); T = np.array([t.loops[:] for t in d.loop_triangles]); pt = np.array([t.material_index for t in d.loop_triangles]); lv = np.empty(len(d.loops), int); d.loops.foreach_get('vertex_index', lv); w = np.zeros((nv, len(f.names)), 'f4')
    for v in d.vertices:
        for g in v.groups: w[v.index, used[g.group]] = g.weight
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9); w[w.sum(1) == 0, 0] = 1; tri = lv[T]; n = np.nan_to_num(surface(co, tri))[tri]; e = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]]); l = np.linalg.norm(e, axis=1, keepdims=True); e = np.where(l > 1e-12, e / np.maximum(l, 1e-12), [0, 1, 0])[:, None]; n = np.where((n * e).sum(-1, keepdims=True) > .15, n, e) # strands with a back of their own: the two sides cancel out where they share corners
    bpy.data.objects.remove(ob); return co, tri, uv[T], n, pt, w
# ---- turns
def rotq(m):
    m = m / np.linalg.norm(m, axis=0, keepdims=True); t = np.trace(m); q = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], 1 + t]) if t > 0 else None
    if q is None: i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; q = np.zeros(4); q[i] = 1 + m[i, i] - m[j, j] - m[k, k]; q[j] = m[j, i] + m[i, j]; q[k] = m[k, i] + m[i, k]; q[3] = m[k, j] - m[j, k]
    return q / np.linalg.norm(q)
def qmul(a, b): ax, ay, az, aw = a; bx, by, bz, bw = b; return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])
def qinv(q): return np.array([-q[0], -q[1], -q[2], q[3]])
def qmat(q): x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
def rotv(q, v): return qmat(q) @ v
def turn(axis, deg): a = np.radians(deg) / 2; u = np.asarray(axis, float); u = u / np.linalg.norm(u); return qmat(np.append(u * np.sin(a), np.cos(a)))
