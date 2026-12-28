"""Draws the weapon symbols of the interface from the models: python icons.py <dir with glb> <out.webp>. One row per weapon, white on transparent."""
import sys, json, struct, numpy as np
from PIL import Image, ImageDraw
D, OUT = sys.argv[1:3]; W, H, K = 192, 64, 4; NAMES = 'fists knuckles knife machete katana bat crowbar hammer axe golf pistol heavy revolver micro smg sawnoff shotgun combat assault carbine lmg rifle launcher grenade molotov pipebomb'.split() # the order of content/weapons.js
STAND = 'knife machete katana bat crowbar hammer axe golf'.split() # these stand up in the hand: lay them down
FRONT = ['knuckles']
def tris(f):
    d = open(f, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+n]); b = d[28+n:]; out = []
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; T = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a['componentType']]; k = {'SCALAR': 1, 'VEC3': 3}[a['type']]; return np.frombuffer(b, T, a['count']*k, v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, k)
    for m in j['meshes'][:1]:
        for p in m['primitives']: out.append(acc(p['attributes']['POSITION'])[acc(p['indices'])[:, 0].astype(int)].reshape(-1, 3, 3))
    return np.concatenate(out)
im = Image.new('L', (W*K, H*K*len(NAMES)))
for r, n in enumerate(NAMES):
    c = Image.new('L', (W*K, H*K)); g = ImageDraw.Draw(c)
    if n == 'fists':
        s = H*K/64; x0 = W*K/2-30*s; R = lambda a, b, c_, d, q, f=255: g.rounded_rectangle([x0+a*s, b*s, x0+c_*s, d*s], q*s, fill=f)
        R(0, 22, 20, 52, 6); R(14, 14, 58, 56, 12); [R(18+i*10, 9, 27+i*10, 34, 4.5) for i in range(4)]; [g.line([x0+(17.5+i*10)*s, 13*s, x0+(17.5+i*10)*s, 31*s], fill=0, width=int(1.6*s)) for i in range(1, 4)]; g.line([x0+20*s, 36*s, x0+44*s, 36*s], fill=0, width=int(1.8*s)); R(16, 33, 42, 44, 5); g.arc([x0+34*s, 32*s, x0+46*s, 46*s], -80, 90, fill=0, width=int(1.6*s))
    else:
        t = tris(f'{D}/{n}.glb'); q = np.stack([t[..., 2], -t[..., 1]], -1)
        if n in STAND: q = np.stack([t[..., 1], t[..., 0] if n == 'bat' else t[..., 2]], -1); a = .32 if n == 'bat' else .16; q = q@np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        if n in FRONT: q = np.stack([t[..., 1], -t[..., 2]], -1)
        lo, hi = q.reshape(-1, 2).min(0), q.reshape(-1, 2).max(0); k = min((W-8)*K/(hi-lo)[0], (H-6)*K/(hi-lo)[1], 700*K*(2.2 if n in FRONT else 1)); q = (q-(lo+hi)/2)*k+np.array([W*K/2, H*K/2])
        for f in q: g.polygon([tuple(v) for v in f], fill=255, outline=255)
    im.paste(c, (0, r*H*K))
im = im.resize((W, H*len(NAMES)), Image.LANCZOS); o = Image.new('RGBA', im.size, (255, 255, 255, 0)); o.putalpha(im); o.save(OUT, lossless=True); print(OUT, o.size)
