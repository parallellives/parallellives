# Old walls (city wall, palace walls) from the map: python3 -B -I tools/map/walls.py <city.json> <file.osm.pbf> <geo.json of the area (around.mjs)> <walls.json of the city> <out.json>
# walls.json: palace: boxes x0, z0, x1, z1 where walls without a name belong to a palace; not: boxes that are left out, because a gate made by hand brings its own piece; skip: words in names that are no walls
# Every stretch is taken once, however often the map has it (outside, inside, outline). Where a street or a path goes through there is an opening.
import sys, json, math, osmium
city, pbf, geo, spec, out = sys.argv[1:6]; lon0, lat0 = json.load(open(city))['origin']; KX, KZ = 111320 * math.cos(math.radians(lat0)), 110990; C = json.load(open(spec)); W = []
inside = lambda p, b: b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]
class H(osmium.SimpleHandler):
    def way(s, w):
        t = w.tags; n = t.get('name', '')
        if 'highway' in t or 'building' in t or not (t.get('barrier') in ('city_wall', 'wall') or t.get('historic') == 'citywalls'): return
        fort = C['name'] in n and not any(k in n for k in C['skip'])
        if not fort and (n or t.get('barrier') != 'city_wall'): return
        try: p = [((q.lon - lon0) * KX, (lat0 - q.lat) * KZ) for q in w.nodes]
        except osmium.InvalidLocationError: return
        if fort or any(all(inside(q, b) for q in p) for b in C['palace']): W.append((not fort, p))
H().apply_file(pbf, locations=True); g = json.load(open(geo)); dist = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1]); STEP = 2
grid = {}
for c, fl, ly, n, p, w in g['r']:
    if fl & 2: continue
    for a, b in zip(p, p[1:]):
        m = max(1, int(dist(a, b) / 1.5))
        for k in range(m + 1): q = (a[0] + (b[0] - a[0]) * k / m, a[1] + (b[1] - a[1]) * k / m); grid.setdefault((int(q[0] // 20), int(q[1] // 20)), []).append((*q, max(w / 20 + 1.1, 1.9)))
road = lambda q: any((x - q[0]) ** 2 + (z - q[1]) ** 2 < r * r for i in (-1, 0, 1) for j in (-1, 0, 1) for x, z, r in grid.get((int(q[0] // 20) + i, int(q[1] // 20) + j), ()))
W.sort(key=lambda w: (w[0], -sum(dist(a, b) for a, b in zip(w[1], w[1][1:])))); have, res, no = {}, [], 0
for pal, p in W:
    pts, new = [], []
    for a, b in zip(p, p[1:]): m = max(1, round(dist(a, b) / STEP)); pts += [(a[0] + (b[0] - a[0]) * k / m, a[1] + (b[1] - a[1]) * k / m) for k in range(m)]
    pts.append(p[-1]); no += 1; run, L = [], 0; gap = 6 if pal else 16
    def end():
        global run
        if len(run) > 3:
            # straight stretches need no points between
            o = [run[0]]
            for i in range(1, len(run) - 1):
                a, b, q = o[-1], run[i + 1], run[i]; l = dist(a, b) or 1
                if abs((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) / l > .12 or l > 24: o.append(q)
            o.append(run[-1]); res.append([1 if pal else 0] + [round(v, 1) for q in o for v in q])
        run = []
    for i, q in enumerate(pts):
        if i: L += dist(pts[i - 1], q)
        k = (int(q[0] // 20), int(q[1] // 20)); twice = any(dist(q, (x, z)) < gap and (o != no or abs(l - L) > 4 * gap) for a in (-1, 0, 1) for b in (-1, 0, 1) for x, z, o, l in have.get((k[0] + a, k[1] + b), ()))
        if twice or road(q) or any(inside(q, b) for b in C['not']): end(); continue
        run.append(q); new.append((k, (*q, no, L)))
        have.setdefault(k, []).append((*q, no, L))
    end()
json.dump(res, open(out, 'w'), separators=(',', ':')); ln = lambda r: sum(math.hypot(r[i + 2] - r[i], r[i + 3] - r[i + 1]) for i in range(1, len(r) - 3, 2))
print('city wall', round(sum(ln(r) for r in res if not r[0])), 'm, palace walls', round(sum(ln(r) for r in res if r[0])), 'm, in', len(res), 'pieces')
