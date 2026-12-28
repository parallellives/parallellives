# Adds one more old wall to a city's walls.json, taken from lines that were cut out of the map before: python3 -I tools/map/fort.py <lines.jsonl: [kind, x, z, tags, points in metres]> <name of the wall> <tiles folder> <walls.json> [x,z,r of a gate made by hand ...]
# Where a street or a path goes through there is an opening, as in walls.py.
import sys, json, math, gzip, os
src, name, tiles, out, *gates = sys.argv[1:]; gates = [tuple(map(float, g.split(','))) for g in gates]; dist = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1]); lines = []
for l in open(src):
    k, x, z, t, g = json.loads(l)
    if k == 'w' and t.get('barrier') == 'city_wall' and t.get('name') == name: lines.append(g)
xs = [p[0] for l in lines for p in l]; zs = [p[1] for l in lines for p in l]; grid = {}
for i in range(int(min(xs) // 1000), int(max(xs) // 1000) + 1):
    for j in range(int(min(zs) // 1000), int(max(zs) // 1000) + 1):
        f = os.path.join(tiles, f'{i}_{j}.tile')
        if not os.path.exists(f): continue
        for r in json.loads(gzip.open(f).read())['r']:
            if r[2] & 2: continue # tunnels
            P = r[10]; p = [(P[n] / 10 + i * 1000, P[n + 1] / 10 + j * 1000) for n in range(0, len(P) - 1, 2)]
            for a, b in zip(p, p[1:]):
                m = max(1, int(dist(a, b) / 1.5))
                for n in range(m + 1): q = (a[0] + (b[0] - a[0]) * n / m, a[1] + (b[1] - a[1]) * n / m); grid.setdefault((int(q[0] // 20), int(q[1] // 20)), []).append((*q, max(r[5] / 20 + 1.1, 1.9)))
road = lambda q: any((x - q[0]) ** 2 + (z - q[1]) ** 2 < r * r for i in (-1, 0, 1) for j in (-1, 0, 1) for x, z, r in grid.get((int(q[0] // 20) + i, int(q[1] // 20) + j), ()))
W = [w for w in json.load(open(out)) if not (min(xs) - 5 < w[1] < max(xs) + 5 and min(zs) - 5 < w[2] < max(zs) + 5)]; before = len(W); total = 0
def end(run):
    global total
    if len(run) < 4: return
    o = [run[0]]
    for i in range(1, len(run) - 1):
        a, b, q = o[-1], run[i + 1], run[i]; l = dist(a, b) or 1
        if abs((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) / l > .12 or l > 24: o.append(q)
    o.append(run[-1]); total += sum(dist(a, b) for a, b in zip(o, o[1:])); W.append([0] + [round(v, 1) for q in o for v in q])
for p in lines:
    pts = []
    for a, b in zip(p, p[1:]): m = max(1, round(dist(a, b) / 2)); pts += [(a[0] + (b[0] - a[0]) * k / m, a[1] + (b[1] - a[1]) * k / m) for k in range(m)]
    pts.append(tuple(p[-1])); run = []
    for q in pts:
        if road(q) or any(dist(q, g) < g[2] for g in gates): end(run); run = []
        else: run.append(q)
    end(run)
json.dump(W, open(out, 'w'), separators=(',', ':')); print(len(lines), 'lines,', len(W) - before, 'pieces,', round(total), 'm of wall')
