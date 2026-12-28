# Lakes that were missing in the map file (their outline was incomplete there), from OpenStreetMap's own search: puts them into the tiles that build.py made. Water that is there already stays, houses and
# the carriageways of streets that touch them are left out, so a second run changes nothing. Afterwards extras.py for the picture of the map. usage: lakes.py city.json lakes.json outdir
# lakes.json: { "name": [[outline, hole, ...], ...] } with [lon, lat] points
import sys, json, math, gzip, glob, os
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
cfg, lakes, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]; LON, LAT = cfg['origin']; KX = 111320 * math.cos(math.radians(LAT)); KZ = 110990; T = 1000
P = lambda r: [((x - LON) * KX, (LAT - y) * KZ) for x, y in r]; W = {n: unary_union([Polygon(P(p[0]), [P(h) for h in p[1:]]).buffer(0) for p in l]) for n, l in lakes.items()}; done = 0
for f in glob.glob(out + '/t/*.tile'):
    i, j = map(int, os.path.basename(f)[:-5].split('_')); sq = box(i * T, j * T, i * T + T, j * T + T); l = [w.intersection(sq) for w in W.values() if w.intersects(sq)]
    if not l: continue
    d = json.loads(gzip.decompress(open(f, 'rb').read())); at = lambda q: [(i * T + q[k] / 10, j * T + q[k + 1] / 10) for k in range(0, len(q), 2)]
    w = unary_union(l); off = [Polygon(at(q[0]), [at(h) for h in q[1:]]).buffer(.05) for q in d['w']] + [Polygon(at(next(q for q in b if isinstance(q, list)))).buffer(1) for b in d['b']] + [LineString(at(r[10])).buffer(r[5] / 20 + 1.2) for r in d['r'] if r[1] <= 6 and not r[2] & 3]
    w = w.difference(unary_union(off)).simplify(.4) if off else w.simplify(.4); n = 0
    for g in getattr(w, 'geoms', [w]):
        if g.geom_type != 'Polygon' or g.area < 40: continue
        rel = lambda r: [v for x, z in r.coords[:-1] for v in (round((x - i * T) * 10), round((z - j * T) * 10))]; d['w'].append([rel(g.exterior)] + [rel(h) for h in g.interiors if Polygon(h).area > 20]); n += g.area
    if n: done += 1; open(f, 'wb').write(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0)); print(i, j, round(n), 'm2')
print('tiles changed', done)
