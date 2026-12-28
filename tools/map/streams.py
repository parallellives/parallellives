# Streams that the map only knows as lines (no outline) become water: as wide as the streets and houses beside them allow. Writes into the tiles that build.py made; what is water already stays as it is,
# so a second run changes nothing. Afterwards run extras.py again for the picture of the map. usage: streams.py city.json file.osm.pbf outdir widest name...
import sys, json, math, gzip, glob, os
import osmium
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
cfg, path, out, WIDE, NAMES = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3], float(sys.argv[4]), set(sys.argv[5:])
LON, LAT = cfg['origin']; KX = 111320 * math.cos(math.radians(LAT)); KZ = 110990; T = 1000; STEP = 4
lines = []
for o in osmium.FileProcessor(path).with_locations().with_filter(osmium.filter.KeyFilter('waterway')):
    if o.is_way() and o.tags.get('name') in NAMES and o.tags.get('tunnel') in (None, 'no') and o.tags.get('covered') in (None, 'no'): lines.append((o.tags.get('name'), [((n.lon - LON) * KX, (LAT - n.lat) * KZ) for n in o.nodes if n.location.valid()]))
zone = unary_union([LineString(p).buffer(60) for _, p in lines if len(p) > 1]); tiles = {}; roads, houses, water, woods = {}, [], [], []
for f in glob.glob(out + '/t/*.tile'):
    i, j = map(int, os.path.basename(f)[:-5].split('_'))
    if not zone.intersects(box(i * T, j * T, i * T + T, j * T + T)): continue
    d = tiles[i, j] = json.loads(gzip.decompress(open(f, 'rb').read())); at = lambda q: [(i * T + q[k] / 10, j * T + q[k + 1] / 10) for k in range(0, len(q), 2)]
    for r in d['r']:
        if not r[2] & 2: roads[r[0]] = (r[1], r[5] / 10, at(r[10]))
    for b in d['b']: houses.append(Polygon(at(next(q for q in b if isinstance(q, list)))).buffer(0))
    for w in d['w']: water.append(Polygon(at(w[0]), [at(q) for q in w[1:]]).buffer(0))
    for g in d['g']: woods += [Polygon(at(g[1])).buffer(0)] if g[0] == 2 else []
wet = unary_union(water) if water else Polygon(); segs = [(c, w, a, b) for c, w, p in roads.values() for a, b in zip(p, p[1:]) if a != b]; ST = STRtree([LineString([a, b]) for _, _, a, b in segs]); HT = STRtree(houses); FT = STRtree(woods); new = []
def room(x, z, dx, dz):  # how much room there is to the left and to the right of a point of the stream
    L = R = 2 if len(FT.query(Point(x, z), predicate='within')) else WIDE  # a brook in the woods is a narrow one
    here = LineString([(x - dz * -30, z + dx * -30), (x - dz * 30, z + dx * 30)])
    for k in ST.query(here):
        c, w, a, b = segs[k]; ex, ez = b[0] - a[0], b[1] - a[1]; l = math.hypot(ex, ez)
        if abs(ex * dx + ez * dz) / l < .8: continue  # it crosses: there will be a bridge
        s = here.intersection(LineString([a, b]))
        if s.is_empty or s.geom_type != 'Point': continue
        o = (s.x - x) * -dz + (s.y - z) * dx; e = abs(o) - (w / 2 + (3.2 if c <= 5 else .35)) - .6
        if c > 9 and e < 2.2: continue  # a path right in the stream gives way: it becomes a jetty
        if o > 0: L = min(L, e)
        else: R = min(R, e)
    for k in HT.query(here):
        s = here.intersection(houses[k])
        if s.is_empty: continue
        for x1, z1 in [q for g in getattr(s, 'geoms', [s]) for q in g.coords]:
            o = (x1 - x) * -dz + (z1 - z) * dx; e = abs(o) - 2
            if o > 0: L = min(L, e)
            else: R = min(R, e)
    return L, R
for name, p in lines:
    l = LineString(p); n = max(1, round(l.length / STEP)); pts = [l.interpolate(k / n, normalized=True) for k in range(n + 1)]; q = []
    for k, a in enumerate(pts):
        u, v = pts[max(0, k - 2)], pts[min(n, k + 2)]; dx, dz = v.x - u.x, v.y - u.y; m = math.hypot(dx, dz) or 1; dx /= m; dz /= m
        ok = cfg.get('bbox') and any(i * T <= a.x < i * T + T and j * T <= a.y < j * T + T for i, j in tiles) and not wet.contains(a); q.append((a.x, a.y, dx, dz, *(room(a.x, a.y, dx, dz) if ok else (0, 0))))
    run = []
    def close():
        global run
        if len(run) > 5:
            w = [tuple(min(run[t][s] for t in range(max(0, k - 2), min(len(run), k + 3))) for s in (4, 5)) for k in range(len(run))]; w = [tuple(sum(w[t][s] for t in range(max(0, k - 2), min(len(run), k + 3))) / len(range(max(0, k - 2), min(len(run), k + 3))) for s in (0, 1)) for k in range(len(run))]
            left = [(r[0] - r[3] * e[0], r[1] + r[2] * e[0]) for r, e in zip(run, w)]; right = [(r[0] + r[3] * e[1], r[1] - r[2] * e[1]) for r, e in zip(run, w)]; new.append((name, Polygon(left + right[::-1]).buffer(0)))
        run = []
    for r in q:
        if r[4] + r[5] >= 3.2 and r[4] > -4 and r[5] > -4: run.append(r)
        else: close()
    close()
W = unary_union([p for _, p in new]).buffer(.6).buffer(-.6); near = [h.buffer(1.2) for h in houses if h.intersects(W)]; W = W.difference(unary_union(near + ([wet.buffer(.05)] if not wet.is_empty else []))) if near or not wet.is_empty else W; W = W.simplify(.35); total = 0; done = set()
for (i, j), d in tiles.items():
    c = W.intersection(box(i * T, j * T, i * T + T, j * T + T))
    for g in getattr(c, 'geoms', [c]):
        if g.geom_type != 'Polygon' or g.area < 20: continue
        rel = lambda r: [v for x, z in r.coords[:-1] for v in (round((x - i * T) * 10), round((z - j * T) * 10))]; d['w'].append([rel(g.exterior)] + [rel(h) for h in g.interiors]); total += g.area; done.add((i, j))
for i, j in done: open(f'{out}/t/{i}_{j}.tile', 'wb').write(gzip.compress(json.dumps(tiles[i, j], ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
for n in sorted(NAMES): a = [p for m, p in new if m == n]; print(n, 'pieces', len(a), 'area', round(sum(p.area for p in a)), 'm2')
print('tiles changed', len(done), 'new water', round(total), 'm2')
