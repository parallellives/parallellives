# every figure -> plain arrays (positions, UVs, faces, weights, bones).   python dump.py <work>/fbx <work>/npz   (Blender as a Python module)
import bpy, sys, os, json
import numpy as np
from mathutils import Matrix
src, out = sys.argv[1:3]
C = Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
for f in sorted(os.listdir(src)):
    n = f[:-4]; o = f'{out}/{n}.npz'
    if os.path.exists(o): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.threads_mode = 'FIXED'; bpy.context.scene.render.threads = 1
    try: bpy.ops.import_scene.fbx(filepath=f'{src}/{f}')
    except Exception as e: print('FAIL', n, e, flush=True); continue
    arm = [q for q in bpy.data.objects if q.type == 'ARMATURE'][0]; me = max([q for q in bpy.data.objects if q.type == 'MESH'], key=lambda q: len(q.data.vertices)); others = [(q.name, len(q.data.vertices)) for q in bpy.data.objects if q.type == 'MESH' and q is not me]
    names = []
    def go(b): names.append(b.name); [go(c) for c in b.children]
    [go(b) for b in arm.data.bones if b.parent is None]
    A = C @ arm.matrix_world; rest = [np.array(A)] + [np.array(A @ arm.data.bones[k].matrix_local) for k in names]; par = [-1] + [names.index(arm.data.bones[k].parent.name) + 1 if arm.data.bones[k].parent else 0 for k in names]
    d = me.data; d.calc_loop_triangles(); nv, nl = len(d.vertices), len(d.loops)
    co = np.empty(nv * 3); d.vertices.foreach_get('co', co); M = np.array(C @ me.matrix_world); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    cn = np.array([l.vector[:] for l in d.corner_normals]) @ (M[:3, :3] / np.linalg.norm(M[:3, 0])).T
    uv = np.empty(nl * 2); d.uv_layers.active.data.foreach_get('uv', uv); lv = np.empty(nl, int); d.loops.foreach_get('vertex_index', lv)
    tl = np.array([t.loops[:] for t in d.loop_triangles]); tm = np.array([t.material_index for t in d.loop_triangles]); ps = np.array([p.loop_start for p in d.polygons]); pt = np.array([p.loop_total for p in d.polygons])
    gn = [g.name for g in me.vertex_groups]; ix = {k: i + 1 for i, k in enumerate(names)}; ix['Bip01'] = 0; vg = [(v.index, ix.get(gn[g.group], 0), g.weight) for v in d.vertices for g in v.groups]
    np.savez_compressed(o, co=co.astype('f4'), n=cn.astype('f4'), uv=uv.reshape(-1, 2).astype('f4'), lv=lv, tl=tl, tm=tm, ps=ps, pt=pt, w=np.array(vg), rest=np.array(rest), par=np.array(par), names=np.array(['Bip01'] + names), mats=np.array([m.name for m in d.materials]))
    print(n, nv, len(tl), [m.name for m in d.materials], len(names) + 1, others, flush=True)
