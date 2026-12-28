# What a place needs besides its tiles: names of its parts, a picture of the whole city for the map screen (its main roads for finding the way: main.mjs).
# usage: extras.py <file.osm.pbf> <folder with index.json and t/> <metres per pixel>
import sys, json, gzip, math, os
import osmium
from PIL import Image, ImageDraw
pbf, out, mpp = sys.argv[1], sys.argv[2], float(sys.argv[3]); ix = json.load(open(out + '/index.json')); lon0, lat0 = ix['origin']; kx = 111320 * math.cos(math.radians(lat0)); kz = 110990
tiles = [tuple(t) for t in ix['tiles']]; have = set(tiles)
LEVEL = {'city': 1, 'borough': 2, 'town': 2, 'suburb': 3, 'quarter': 4, 'neighbourhood': 5, 'village': 4, 'hamlet': 5}
areas = []
for o in osmium.FileProcessor(pbf, osmium.osm.NODE).with_filter(osmium.filter.KeyFilter('place')):
    v = LEVEL.get(o.tags.get('place')); n = o.tags.get('name')
    if not v or not n: continue
    x, z = (o.lon - lon0) * kx, (lat0 - o.lat) * kz
    if (math.floor(x / 1000), math.floor(z / 1000)) in have: areas.append([round(x), round(z), v, n, o.tags.get('name:en') or ''])
json.dump(areas, open(out + '/areas.json', 'w'), ensure_ascii=False, separators=(',', ':'))
i0, i1 = min(t[0] for t in tiles), max(t[0] for t in tiles) + 1; j0, j1 = min(t[1] for t in tiles), max(t[1] for t in tiles) + 1
W, H = round((i1 - i0) * 1000 / mpp), round((j1 - j0) * 1000 / mpp); im = Image.new('RGB', (W, H), '#e4dfd2'); d = ImageDraw.Draw(im)
def read(i, j): return json.load(gzip.open(f'{out}/t/{i}_{j}.tile'))
def pts(p, i, j): return [(((i - i0) * 1000 + p[k] / 10) / mpp, ((j - j0) * 1000 + p[k + 1] / 10) / mpp) for k in range(0, len(p), 2)]
D = {t: read(*t) for t in tiles}; GREEN = {1: '#a9c98f', 2: '#9fc088', 3: '#b9d49e', 4: '#f0dfb2', 5: '#d8d6a8', 6: '#d4d2cc'}
for (i, j), t in D.items(): d.rectangle([(i - i0) * 1000 / mpp, (j - j0) * 1000 / mpp, (i - i0 + 1) * 1000 / mpp, (j - j0 + 1) * 1000 / mpp], fill='#e9e4d8')
for (i, j), t in D.items():
    for g in t['g']:
        if len(g[1]) >= 6: d.polygon(pts(g[1], i, j), fill=GREEN.get(g[0], '#b9d49e'))
for (i, j), t in D.items():
    for w in t['w']:
        if len(w[0]) >= 6: d.polygon(pts(w[0], i, j), fill='#a9d3dc')
        for h in w[1:]:
            if len(h) >= 6: d.polygon(pts(h, i, j), fill='#e9e4d8')
for lev in (7, 6, 5, 4, 3, 2, 1):
    for (i, j), t in D.items():
        for r in t['r']:
            if r[1] != lev or r[2] & 2 and lev > 2: continue
            w = max(1, round(r[5] / 10 / mpp)) + (1 if lev <= 4 else 0); d.line(pts(r[10], i, j), fill='#ffffff' if lev > 2 else '#f5d9a0', width=w, joint='curve')
im.save(out + '/map.webp', quality=72, method=5)
ix['map'] = {'x': i0 * 1000, 'z': j0 * 1000, 'm': mpp}; json.dump(ix, open(out + '/index.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(areas), 'names', W, 'x', H, 'picture', os.path.getsize(out + '/map.webp') // 1024, 'KB')
