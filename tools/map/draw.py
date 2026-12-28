# Draws tiles from above, to look at them. usage: draw.py outdir lon lat metres picture.png
import sys, json, gzip, math, os
from PIL import Image, ImageDraw
d, lon, lat, R, dst = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
ix = json.load(open(d + '/index.json')); LON, LAT = ix['origin']; cx = (lon - LON) * 111320 * math.cos(math.radians(LAT)); cz = (LAT - lat) * 110990; P = 1400; k = P / (2 * R); im = Image.new('RGB', (P, P), (236, 232, 222)); D = ImageDraw.Draw(im); L = []
for i in range(math.floor((cx - R) / 1000), math.floor((cx + R) / 1000) + 1):
    for j in range(math.floor((cz - R) / 1000), math.floor((cz + R) / 1000) + 1):
        f = f'{d}/t/{i}_{j}.tile'
        if os.path.exists(f): L.append((i, j, json.loads(gzip.open(f).read())))
def pts(a, i, j): return [((i * 1000 + a[q] / 10 - cx + R) * k, (j * 1000 + a[q + 1] / 10 - cz + R) * k) for q in range(0, len(a), 2)]
G = {1: (196, 220, 170), 2: (160, 196, 140), 3: (170, 210, 180), 4: (240, 226, 170), 5: (222, 220, 170), 6: (214, 214, 214)}
for i, j, t in L:
    for g in t['g']: D.polygon(pts(g[1], i, j), fill=G[g[0]])
for i, j, t in L:
    for w in t['w']: D.polygon(pts(w[0], i, j), fill=(140, 180, 215))
for i, j, t in L:
    for r in t['r']:
        if r[2] & 2: continue
        D.line(pts(r[10], i, j), fill=(250, 214, 120) if r[1] < 4 else (255, 255, 255) if r[1] < 10 else (200, 170, 150), width=max(1, round(r[5] / 10 * k)))
for i, j, t in L:
    for b in t['b']:
        h = min(b[1] / 10, 120) / 120; q = pts(b[5], i, j)
        if len(q) > 2: D.polygon(q, fill=(int(200 - 120 * h), int(150 - 90 * h), int(140 - 20 * h)), outline=(90, 80, 80))
im.save(dst); print(dst, len(L), 'tiles', sum(len(t['b']) for _, _, t in L), 'buildings')
