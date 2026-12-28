# the small people behind the windows of shops far away, for one city: 8 by 2, each cell one metre wide and two high (src/engine/mats.js, loadCrowd). Needs what see.mjs needs.
#   crowd.py plan <folder> seoul|blr      writes <folder>/crowd_<city>.json; then: node see.mjs <folder>/crowd_<city>.json
#   crowd.py join <folder> seoul|blr      cuts them out (what differs from the sky in the gaps between them) and writes assets/people/<city>/crowd.webp
import sys, json, os, math, numpy as np
from PIL import Image, ImageFilter
ROOT = os.path.abspath(os.path.dirname(__file__) + '/../../../..'); what, D, city = sys.argv[1:4]; S = 4
# id, movement, second, turn, colour of the clothes (index in dye.to, 0: as made)
WHO = dict(seoul=[('f29', 'wait1', 1, 50), ('m33', 'phone', 2, -60), ('f21', 'idle2', 1, 175, 2), ('m46', 'idle1', 2, 95), ('f22', 'text', 2, 20, 1), ('m23', 'idle3', 1, 200), ('f61', 'look', 2, -40, 1), ('m27', 'talk1', 1, 60), ('f17', 'idle1', 1, -150), ('m66', 'idle2', 2, 70, 2), ('f26', 'think', 2, 15), ('m18', 'text', 1, -80), ('f72', 'idle1', 3, 140, 1), ('m74', 'look2', 1, 30), ('f29', 'cup', 1, -110), ('m46', 'talk3', 2, -20)],
    blr=[('m27', 'text', 1, 40), ('f26', 'talk1', 2, -60, 1), ('m35', 'idle1', 1, 180, 2), ('f41', 'wait1', 2, 60, 3), ('m42', 'phone', 2, -30), ('f21', 'idle2', 1, 150, 2), ('m20', 'look', 1, 90, 1), ('f32', 'idle1', 2, -45, 3), ('m64', 'think', 2, 20), ('f32', 'idle3', 1, -160, 2), ('m25', 'talk3', 1, 75), ('f36', 'cup', 1, 10), ('m42', 'idle2', 3, 200, 2), ('f26', 'text', 2, 100, 4), ('m35', 'talk2', 1, -80, 4), ('m27', 'idle1', 3, 140)])[city]
if what == 'plan':
    import subprocess; dye = json.loads(subprocess.check_output(['node', '--input-type=module', '-e', f"const {{ CAST }} = await import('{ROOT}/content/cast.js'); console.log(JSON.stringify(Object.fromEntries(Object.entries(CAST).map(([k, v]) => [k, v.dye?.to || null]))))"])); ids = sorted({f'{city}/{q[0]}' for q in WHO}); row = lambda r: [dict(id=f'{city}/{q[0]}', x=j - 3.5, z=0, clip=q[1], t=q[2], yaw=q[3], lod=0, tint=dye[f'{city}/{q[0]}'][q[4]] if len(q) > 4 else [0, 0, 0]) for j, q in enumerate(WHO[r * 8:r * 8 + 8])]
    json.dump(dict(out=D, bare=1, w=512 * S, h=128 * S, people={i: dict(g=i.split('/')[1][0], hair=int(os.path.exists(f'{ROOT}/assets/people/{i}_h.webp'))) for i in ids}, shots=[dict(name=f'crowd_{city}{n}', cam=[0, .98, 40], at=[0, .98, 0], fov=2 * math.degrees(math.atan(1 / 40)), row=w) for n, w in (('0', row(0)), ('1', row(1)))]), open(f'{D}/crowd_{city}.json', 'w'))
else:
    P = [np.asarray(Image.open(f'{D}/crowd_{city}{n}.png').convert('RGB')).astype(float) / 255 for n in '01']; out = []
    for a in P:
        h, w = a.shape[:2]; c = w // 8; gap = np.stack([np.median(a[:, max(0, j * c - 7):j * c + 8], 1) for j in range(9)], 1); g = np.exp(-.5 * (np.arange(-12, 13) / 5) ** 2); g /= g.sum(); gap = sum(k * np.pad(gap, ((12, 12), (0, 0), (0, 0)), 'edge')[i:h + i] for i, k in enumerate(g)); x = np.arange(w) / c; j = np.minimum(x.astype(int), 7); t = (x - j)[None, :, None]; sky = gap[:, j] * (1 - t) + gap[:, j + 1] * t
        d = np.asarray(Image.fromarray((np.abs(a - sky).max(-1) * 255).astype('uint8')).filter(ImageFilter.MedianFilter(3))) > 11; free = ~d; out_ = np.zeros_like(d); out_[0] = free[0]; out_[:, 0] |= free[:, 0]; out_[:, -1] |= free[:, -1] # what the outside reaches is not a person: pale clothes keep no holes
        for _ in range(4 * h):
            n = out_.copy(); n[1:] |= out_[:-1]; n[:-1] |= out_[1:]; n[:, 1:] |= out_[:, :-1]; n[:, :-1] |= out_[:, 1:]; n &= free
            if (n == out_).all(): break
            out_ = n
        m = Image.fromarray((~out_ * 255).astype('uint8')).filter(ImageFilter.MinFilter(3)); m = np.asarray(m).astype(float)[..., None] / 255; q = np.concatenate([a * m, m], -1); k = w // 1024; q = q.reshape(256, h // 256, 1024, k, 4).mean((1, 3)) if h >= 256 else q; q[..., :3] /= np.maximum(q[..., 3:], 1e-3); out.append(q)
    q = np.vstack(out); o = np.asarray(Image.open(f'{ROOT}/assets/people/crowd.webp').convert('RGBA')).astype(float) / 255; mean = lambda q: (q[..., :3] ** 2)[q[..., 3] > .9].mean(); q[..., :3] *= (mean(o) / mean(q)) ** .5 # as light as the first city's
    im = Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype('uint8'), 'RGBA'); f = f'{ROOT}/assets/people/{city}/crowd.webp'; im.save(f, quality=84, method=6); print(im.size, os.path.getsize(f) // 1024, 'KB')
