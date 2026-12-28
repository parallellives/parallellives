"""Cycles preview: render.py out.png glb [view ...]   (glb may be 'clay:<spec module>:<NAME>')"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import *
VIEWS = {
    'tf34': ((9.0, 1.9, 19.0), (0, 1.75, 2.2), 38), 'tr34': ((-9.0, 1.9, -19.0), (0, 1.75, -2.2), 38), 'csc': ((2.1, 1.3, 2.4), (0, .60, 0), 50), 'cscr': ((-2.0, 1.4, -2.4), (0, .60, 0), 50), 'cscs': ((4.0, .75, 0), (0, .60, 0), 60), 'csct': ((.65, 1.65, -.75), (0, 1.0, .25), 45),
    'zmir': ((2.3, 1.45, 2.3), (.80, .92, .85), 60), 'zlamp': ((2.3, 1.5, -3.3), (.62, .98, -1.95), 60), 'zcp': ((2.8, 1.5, -2.4), (.75, 1.05, -1.25), 60),
    'bseat': ((.2, 1.9, -3.6), (-1.0, .9, -5.4), 30), 'bseat2': ((0, 1.9, -1.5), (.2, .9, 2.5), 22),
    'btop': ((2.5, 8.5, 10.5), (0, 3.1, 6.6), 50), 'bfr': ((0, 2.2, 18), (0, 1.8, 8), 60), 'bfs': ((9, 3.2, 8), (0, 2.6, 7.6), 60),
    'barch': ((3.6, 1.0, 5.2), (1.2, .7, 3.3), 50), 'broof': ((5.5, 3.6, 13.5), (0, 2.9, 7.6), 50), 'bbog': ((3.4, 1.0, 7.0), (1.2, .5, 5.1), 45), 'bdoor': ((-4.2, 1.6, 5.8), (-1.2, 1.4, 4.0), 32), 'bdoorL': ((4.2, 1.6, 4.4), (1.2, 1.4, 3.1), 32),
    'sc': ((1.5, 1.15, 1.75), (0, .55, 0), 42), 'scs': ((3.2, .75, 0), (0, .58, 0), 60), 'scr': ((-1.2, 1.5, -1.6), (0, .55, 0), 42), 'sct': ((.45, 1.55, -.55), (0, 1.05, .25), 40),
    'bf34': ((8.5, 1.9, 14.5), (0, 1.55, 1.5), 40), 'bside': ((32, 1.8, 0), (0, 1.6, 0), 60), 'br34': ((-8.5, 1.9, -14.5), (0, 1.55, -1.5), 40), 'beye': ((4.6, 1.6, 6.8), (0, 1.5, 3.2), 24), 'bin': ((0, 1.95, -6.4), (0, 1.35, 3), 20), 'bin2': ((.3, 1.95, -1.0), (-.8, 1.0, 5), 20), 'bnose': ((3.0, 1.6, 12.4), (0, 1.5, 8.4), 34),
    'vf34': ((4.4, 1.6, 6.3), (0, 1.02, .3), 47), 'vside': ((12, 1.3, 0), (0, 1.12, 0), 68), 'vr34': ((4.5, 1.7, -6.3), (0, 1.05, -.3), 47), 'veye': ((3.6, 1.6, 4.6), (.2, 1.05, 1.4), 30), 'vR': ((-6.5, 1.6, 2.6), (0, 1.05, 0), 36),  # camera position, target, focal (mm, 36 sensor)
    'f34': ((3.6, 1.25, 5.0), (0, .62, .25), 50), 'side': ((9.5, 1.0, 0), (0, .68, 0), 62), 'r34': ((3.7, 1.35, -5.0), (0, .66, -.25), 50),
    'eye': ((2.6, 1.6, 3.6), (.1, .62, 1.0), 32), 'front': ((0, .95, 9), (0, .7, 0), 100), 'rear': ((0, .95, -9), (0, .7, 0), 100),
    'top': ((0.01, 11, 0.0), (0, 0, 0), 68), 'eyes': ((3.75, 1.6, -.3), (0, .75, .1), 26), 'eyer': ((2.5, 1.6, -3.6), (.1, .7, -1.0), 32),
    'hi': ((4.2, 3.0, 4.6), (0, .6, 0), 50), 'cab': ((1.9, 1.35, .75), (0, .85, .2), 28), 'nose': ((1.3, 1.0, 3.6), (.45, .55, 2.0), 45), 'tail': ((1.4, 1.1, -3.7), (.4, .7, -2.1), 45),
    'low': ((2.2, .35, 3.0), (.6, .4, 1.4), 40)}

def setup(res=(960, 600), spp=48, hdri='kloofendal_48d_partly_cloudy_puresky', strength=1.0, rotz=0):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type = 'CUDA'; p.get_devices()
        for d in p.devices: d.use = d.type == 'CUDA'
        print('devices', [(d.name, d.use) for d in p.devices])
        sc.cycles.device = 'GPU'
    except Exception as e: print('cpu', e)
    sc.cycles.samples = spp; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.expanduser(f'~/.cache/city-src/vehicles/hdri/{hdri}.hdr'))
    mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = math.radians(rotz)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], e.inputs['Vector'])
    nt.links.new(e.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = strength
    bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; mt = bpy.data.materials.new('ground'); mt.use_nodes = True
    b = mt.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.09, .09, .092, 1); b.inputs['Roughness'].default_value = .85
    g.data.materials.append(mt); return sc

def paint(col=(.10, .16, .24), clear=1):
    for name, (c, me, ro, al) in PREVIEW.items():
        mt = next((m for m in bpy.data.materials if m.name.split('.')[0] == name), None)
        if not mt: continue
        b = mt.node_tree.nodes.get('Principled BSDF')
        if name == 'paint': b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = .25; b.inputs['Roughness'].default_value = .38; b.inputs['Coat Weight'].default_value = clear; b.inputs['Coat Roughness'].default_value = .02
        if name in ('light_head', 'light_tail', 'light_ind'): b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .03

def shoot(sc, view, path):
    P, T, f = VIEWS[view] if isinstance(view, str) else view
    cam = bpy.data.objects.get('cam') or bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    a, b = Vector(g2b(np.array(P, float))), Vector(g2b(np.array(T, float))); cam.location = a; cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (b - a).to_track_quat('-Z', 'Y'); cam.data.lens = f; cam.data.clip_end = 200; sc.camera = cam
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def sheet(paths, out, cols=2):
    from PIL import Image
    I = [Image.open(p).convert('RGB') for p in paths]; w, h = I[0].size; r = -(-len(I) // cols); S = Image.new('RGB', (w * cols, h * r))
    for i, im in enumerate(I): S.paste(im, (i % cols * w, i // cols * h))
    S.save(out, quality=90)

if __name__ == '__main__':
    out, src, *vs = sys.argv[1:]; opt = dict(a.split('=') for a in vs if '=' in a); vs = [a for a in vs if '=' not in a] or ['f34', 'side', 'r34', 'eye']
    if src.startswith('clay:'):
        import importlib; from carfield import CarField; import car
        _, mod, nm = src.split(':'); S = getattr(importlib.import_module(mod), nm); sc = Scene(); sc.mesh('body', car.clay(S))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
        hide = opt.get('hide', 'lod1').split(',')
        for o in bpy.data.objects:
            if any(o.name == h or (o.parent and o.parent.name == h) for h in hide): o.hide_render = True
    paint(tuple(map(float, opt['col'].split(','))) if 'col' in opt else (.10, .16, .24))
    w = int(opt.get('w', 960)); sc = setup((w, int(w * .625)), int(opt.get('spp', 40)), opt.get('hdri', 'kloofendal_48d_partly_cloudy_puresky'), float(opt.get('str', 1)), float(opt.get('rot', 0)))
    tmp = [out[:-4] + f'_{v}.png' for v in vs]
    for v, p in zip(vs, tmp): shoot(sc, v, p)
    sheet(tmp, out, int(opt.get('cols', 2)))
    for p in tmp: os.remove(p)
