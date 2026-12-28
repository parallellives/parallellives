# Puts a newly built area (build.py with "exact": 1 and an outline of its own) into a place the game has already. usage: join.py <folder of the place> <folder of the new area>
# Streets that go over the seam use the same nodes on both sides, so cars, people and the way finder go straight on. What both sides have (a strip of 70 m) stays as it is in the place. A second run changes nothing.
import sys, json, gzip, glob, os, math, collections
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
A, N = sys.argv[1:3]; T = 1000; read = lambda f: json.loads(gzip.open(f).read()); at = lambda f: tuple(map(int, os.path.basename(f)[:-5].split('_')))
ix = json.load(open(A + '/index.json')); nx = json.load(open(N + '/index.json')); assert ix['origin'] == nx['origin'] and ix['tile'] == nx['tile']; have = {tuple(t) for t in ix['tiles']}; C = collections.Counter()
ends = lambda r, i, j: [(i * T * 10 + r[10][k], j * T * 10 + r[10][k + 1]) for k in (0, len(r[10]) - 2)]
nid, twins, top = {}, set(), [0, 0]
for i, j in sorted(have):
    for r in read(f'{A}/t/{i}_{j}.tile')['r']:
        a, b = ends(r, i, j); nid[a] = r[8]; nid[b] = r[9]; twins.add((r[8], r[9], len(r[10]))); top = [max(top[0], r[8], r[9]), max(top[1], r[0])]
print('there are', len(have), 'tiles', top[0] + 1, 'nodes', top[1] + 1, 'pieces of street'); nodes, edges = {}, {}; new = sorted(at(f) for f in glob.glob(N + '/t/*.tile')); D = {}
for t in new: # first all nodes: those the place has already keep their number
    D[t] = d = read(f'{N}/t/{t[0]}_{t[1]}.tile')
    for r in d['r']:
        for n, p in zip(r[8:10], ends(r, *t)):
            q = next((nid[p[0] + a, p[1] + b] for a in (0, 1, -1) for b in (0, 1, -1) if (p[0] + a, p[1] + b) in nid), None)
            if q is not None: nodes[n] = q; C['nodes on the seam'] += n not in edges; edges.setdefault(n, 1)
edges = {}
for t in new:
    for r in D[t]['r']:
        for k in (8, 9):
            if r[k] not in nodes: top[0] += 1; nodes[r[k]] = top[0]
pts = lambda q, i=0, j=0: [(q[k] / 10, q[k + 1] / 10) for k in range(0, len(q), 2)]
def shape(q): p = Polygon(pts(q[0]), [pts(h) for h in q[1:]]); return p if p.is_valid else p.buffer(0)
def less(rows, old, kind): # new water or green without what is there
    if not old: return rows
    U = unary_union([shape(q[kind:]).buffer(.15) for q in old]); out = []
    for q in rows:
        g = shape(q[kind:]).difference(U)
        for p in getattr(g, 'geoms', [g]):
            if p.geom_type == 'Polygon' and p.area > 20: rel = lambda r: [v for x, z in r.coords[:-1] for v in (round(x * 10), round(z * 10))]; out.append(q[:kind] + [rel(p.exterior)] + [rel(h) for h in p.interiors])
    return out
for t in new:
    d = D[t]; o = read(f'{A}/t/{t[0]}_{t[1]}.tile') if t in have else {'b': [], 'r': [], 'w': [], 'g': [], 'p': [], 's': []}; S = {tuple(s): k for k, s in enumerate(o['s'])}
    def name(k):
        if k < 0: return -1
        s = tuple(d['s'][k])
        if s not in S: S[s] = len(o['s']); o['s'].append(list(s))
        return S[s]
    hs = [shape([next(v for v in b if isinstance(v, list))]) for b in o['b']]; tr = STRtree(hs) if hs else None
    for b in d['b']:
        c = shape([b[5]]).representative_point()
        if tr is not None and any(hs[k].contains(c) for k in tr.query(c)): C['houses twice'] += 1; continue
        b[4] = name(b[4]); o['b'].append(b); C['houses'] += 1
    for r in d['r']:
        a, b = nodes[r[8]], nodes[r[9]]
        if (a, b, len(r[10])) in twins: C['streets twice'] += 1; continue
        if r[0] not in edges: top[1] += 1; edges[r[0]] = top[1]; C['streets'] += 1
        r[0] = edges[r[0]]; r[7] = name(r[7]); r[8] = a; r[9] = b; o['r'].append(r)
    o['w'] += less(d['w'], o['w'], 0); o['g'] += less(d['g'], o['g'], 1); seen = {(p[0], p[1], p[2]) for p in o['p']}
    for p in d['p']:
        if tuple(p[:3]) in seen: C['points twice'] += 1; continue
        p[3] = name(p[3]); o['p'].append(p); C['points'] += 1
    open(f'{A}/t/{t[0]}_{t[1]}.tile', 'wb').write(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0)); have.add(t)
ix.update(tiles=sorted(map(list, have)), nodes=top[0] + 1, edges=top[1] + 1); json.dump(ix, open(A + '/index.json', 'w'), ensure_ascii=False, separators=(',', ':')); print(dict(C)); print('now', len(have), 'tiles', top[0] + 1, 'nodes', top[1] + 1, 'pieces')
