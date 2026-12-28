# Real map data (OpenStreetMap, ODbL) into tiles of 1 km for the game. usage: build.py city.json file.osm.pbf outdir
# x is metres east and z metres south of the origin; in the tiles both are decimetres from the tile's north-west corner.
import sys, json, math, gzip, os, re, time, zlib, collections
import osmium
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.strtree import STRtree
from shapely import make_valid

cfg, path, out = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
W, S, E, N = cfg['bbox']; LON, LAT = cfg['origin']; KX = 111320 * math.cos(math.radians(LAT)); KZ = 110990; T = 1000; t0 = time.time()
log = lambda *a: print(f'{time.time() - t0:6.1f}s', *a, flush=True)
xz = lambda lon, lat: ((lon - LON) * KX, (LAT - lat) * KZ)
inbox = lambda lon, lat: W <= lon <= E and S <= lat <= N
num = lambda v: (lambda m: float(m.group()) if m else None)(re.search(r'\d+(\.\d+)?', (v or '').replace(',', '.')))

ROAD = {'motorway': (1, 3), 'trunk': (2, 3), 'primary': (3, 3), 'secondary': (4, 2), 'tertiary': (5, 1), 'unclassified': (6, 1), 'residential': (7, 1), 'living_street': (8, 1), 'service': (9, 1), 'pedestrian': (10, 0), 'footway': (11, 0), 'path': (12, 0), 'steps': (13, 0), 'cycleway': (14, 0), 'track': (12, 0)}
for k in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary'): ROAD[k + '_link'] = (ROAD[k][0], 1)
KIND = {'house': 1, 'detached': 1, 'terrace': 1, 'bungalow': 1, 'semidetached_house': 1, 'residential': 2, 'apartments': 3, 'dormitory': 3, 'commercial': 4, 'office': 5, 'retail': 6, 'supermarket': 6, 'kiosk': 6, 'school': 7, 'university': 7, 'college': 7, 'kindergarten': 7, 'hospital': 8, 'hotel': 9, 'industrial': 10, 'warehouse': 10, 'factory': 10, 'church': 11, 'cathedral': 11, 'temple': 12, 'mosque': 13, 'train_station': 14, 'transportation': 14, 'public': 15, 'civic': 15, 'government': 15, 'roof': 16, 'shed': 17, 'garage': 17, 'garages': 17, 'greenhouse': 17, 'hut': 17, 'parking': 18, 'stadium': 19, 'sports_hall': 19, 'palace': 20, 'gate': 20}
GREEN = {('leisure', 'park'): 1, ('leisure', 'garden'): 1, ('landuse', 'grass'): 1, ('natural', 'wood'): 2, ('landuse', 'forest'): 2, ('natural', 'scrub'): 2, ('leisure', 'pitch'): 3, ('leisure', 'golf_course'): 1, ('landuse', 'cemetery'): 1, ('natural', 'sand'): 4, ('natural', 'beach'): 4, ('landuse', 'farmland'): 5, ('amenity', 'parking'): 6}
POI = ('shop', 'amenity', 'office', 'tourism', 'leisure', 'historic')
SKIP = {'bench', 'waste_basket', 'parking', 'parking_space', 'recycling', 'vending_machine', 'shelter', 'parking_entrance', 'bicycle_parking', 'grit_bin'}

def names(t):
    a = t.get('name:' + cfg['lang'][0]) or t.get('name'); b = t.get('name:en') or t.get('int_name') or (t.get('name') if t.get('name') != a and re.search('[A-Za-z]', t.get('name') or '') else None)
    return (a or b or '', b or '') if a or b else None

def floors(k, area, seed):  # no height known: a likely number of floors for this sort of building and footprint
    r = (zlib.crc32(str(seed).encode()) % 1000) / 1000; p = lambda a, b: a + int(r * (b - a + 1))
    if k in (16, 17): return 1
    if cfg['heights'] == 'seoul':
        if k == 1: return p(2, 3)
        if k in (2, 3): return p(4, 5) if area < 300 else p(5, 9) if area < 450 else p(12, 20)
        if k in (4, 5): return p(3, 5) if area < 180 else p(5, 9) if area < 600 else p(9, 16)
        if k in (7, 15): return p(3, 5)
        if k == 8: return p(5, 9)
        if k == 9: return p(6, 14)
        if k in (6, 10): return p(1, 3)
        if k in (11, 12, 14, 18, 19, 20): return p(1, 3)
        return p(2, 4) if area < 150 else p(3, 5) if area < 400 else p(4, 8)
    if k == 1: return p(1, 3)
    if k in (2, 3): return p(2, 4) if area < 300 else p(4, 6) if area < 700 else p(8, 14)
    if k in (4, 5): return p(2, 4) if area < 250 else p(4, 7) if area < 900 else p(6, 12)
    if k in (6, 7, 10, 11, 12, 13, 14, 15, 18, 19, 20): return p(1, 3)
    return p(1, 3) if area < 120 else p(2, 4) if area < 350 else p(3, 6)

class Tile:
    def __init__(s): s.b, s.r, s.w, s.g, s.p, s.names, s.ix = [], [], [], [], [], [], {}
    def name(s, n):
        if not n: return -1
        if n not in s.ix: s.ix[n] = len(s.names); s.names.append(n)
        return s.ix[n]
tiles = collections.defaultdict(Tile)
key = lambda x, z: (math.floor(x / T), math.floor(z / T))
def rel(pts, k): o = []; [o.extend((round((x - k[0] * T) * 10), round((z - k[1] * T) * 10))) for x, z in pts]; return o

ways, use, water, green, build, poi, border, coast = [], collections.Counter(), [], [], [], [], None, []
metro = {'lines': [], 'stations': {}, 'exits': []}; C = collections.Counter()
def ring(r): return [xz(n.lon, n.lat) for n in r]
def poly(a):
    ps = []
    for o in a.outer_rings():
        q = ring(o)
        if len(q) > 3: ps.append(Polygon(q, [h for h in (ring(i) for i in a.inner_rings(o)) if len(h) > 3]))
    return ps

for o in osmium.FileProcessor(path).with_areas().with_filter(osmium.filter.EmptyTagFilter()):
    t = o.tags
    if o.is_node():
        if not inbox(o.lon, o.lat): continue
        x, z = xz(o.lon, o.lat); rw = t.get('railway')
        if rw in ('station', 'stop', 'halt'): metro['stations'][o.id] = [rw, names(t), round(x, 1), round(z, 1), t.get('name:ko-Hani') or t.get('name:zh') or t.get('name:hi') or '', t.get('station') or t.get('subway') or '']
        elif rw == 'subway_entrance': metro['exits'].append([t.get('ref') or '', round(x, 1), round(z, 1)])
        for k in POI:
            v = t.get(k)
            if v and v not in SKIP: poi.append((k + '=' + v, x, z, names(t), t.get('cuisine') or '')); break
        else:
            if t.get('natural') == 'tree': poi.append(('tree', x, z, None, ''))
            elif t.get('highway') in ('traffic_signals', 'crossing', 'bus_stop'): poi.append((t.get('highway'), x, z, names(t), ''))
    elif o.is_way():
        h = ROAD.get(t.get('highway'))
        if t.get('natural') == 'coastline' and cfg.get('sea'): coast.append([xz(n.lon, n.lat) for n in o.nodes if n.location.valid()])
        if not h or t.get('area') == 'yes': continue
        ns = [n for n in o.nodes if n.location.valid()]
        if len(ns) < 2 or not any(inbox(n.lon, n.lat) for n in (ns[0], ns[len(ns) // 2], ns[-1])): continue
        lanes = num(t.get('lanes')); one = {'yes': 1, '1': 1, '-1': -1}.get(t.get('oneway'), 1 if t.get('highway') == 'motorway' or t.get('junction') == 'roundabout' else 0)
        lanes = int(lanes) if lanes else h[1] * (1 if one or not h[1] else 2); w = num(t.get('width'))
        w = w if w and 1 < w < 60 else lanes * 3.2 + (1 if h[0] < 6 else .6) if h[0] <= 5 else {6: 6.5, 7: 6, 8: 5, 9: 4, 10: 6, 11: 2.2, 12: 1.6, 13: 2.4, 14: 2.4}[h[0]]
        fl = (1 if t.get('bridge') not in (None, 'no') else 0) | (2 if t.get('tunnel') not in (None, 'no') or t.get('indoor') == 'yes' else 0) | (4 if t.get('highway').endswith('_link') else 0)
        ids = [n.ref for n in ns]; ways.append((h[0], fl, one, lanes, w, int(num(t.get('layer')) or 0) * (-1 if (t.get('layer') or '').startswith('-') else 1), names(t), ids, [xz(n.lon, n.lat) for n in ns]))
        use.update(ids); use[ids[0]] += 1; use[ids[-1]] += 1
    elif o.is_relation():
        if t.get('type') == 'route' and t.get('route') in ('subway', 'light_rail', 'train', 'monorail'): metro['lines'].append([t.get('ref') or '', names(t), t.get('colour') or '', t.get('route'), [m.ref for m in o.members if m.type == 'n'], [m.ref for m in o.members if m.type == 'w' and not m.role.startswith('platform')]])
    elif o.is_area():
        bd = t.get('building')
        if bd and (t.get('location') == 'underground' or (t.get('layer') or '').startswith('-') or (num(t.get('building:levels')) == 0 and num(t.get('building:levels:underground')))): C['underground'] += 1; bd = None
        if t.get('boundary') == 'administrative' and t.get('name') == cfg['border'][0] and t.get('admin_level') == cfg['border'][1]: border = MultiPolygon(poly(o)).buffer(0); continue
        wet = t.get('natural') == 'water' or t.get('waterway') == 'riverbank'; gr = next((v for k, v in GREEN.items() if t.get(k[0]) == k[1]), 0)
        if not (bd and bd != 'no' or wet or gr):
            continue
        try: ps = poly(o)
        except Exception: C['bad area'] += 1; continue
        if bd and bd != 'no':
            for p in ps:
                c = p.centroid
                if not inbox(c.x / KX + LON, LAT - c.y / KZ) or p.area < 6: continue
                k = KIND.get(bd, 0); h = num(t.get('height')); lv = num(t.get('building:levels')); mh = num(t.get('min_height')) or 0; est = 0
                if not h or h > 600: h = lv * 3.2 + 1 if lv and lv < 130 else None
                if not h: h = floors(k, p.area, o.orig_id()) * 3.2 + 1; est = 1
                build.append((k, h, mh, est, names(t), p.simplify(.25)))
        elif wet: water += [p for p in ps if p.area > 60]
        elif gr: green += [(gr, p) for p in ps if p.area > 40]
if cfg.get('extra'): # houses from the second source, where OpenStreetMap has none
    have = STRtree([b[5] for b in build]); add = []
    for l in open(os.path.join(os.path.dirname(path), cfg['extra'])):
        i, h, fl, co = json.loads(l); p = Polygon([xz(*q) for q in co]); p = p if p.is_valid else p.buffer(0)
        if p.geom_type != 'Polygon' or p.area < 12: continue
        c = p.centroid
        if any(build[q][5].contains(c) for q in have.query(c)): C['extra, there already'] += 1; continue
        est = not h and not fl; h = h or (fl * 3.2 + 1 if fl else floors(0, p.area, i) * 3.2 + 1); add.append((0, h, 0, int(est), None, p.simplify(.4))); C['extra houses'] += 1
    build += add
if not border and cfg.get('borderFile'): # one outline, or a list of pieces: [[outline, hole, ...], ...]
    q = json.load(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), cfg['borderFile']))); border = (MultiPolygon([Polygon(p[0], p[1:]) for p in q]) if isinstance(q[0][0][0], list) else Polygon(q)).buffer(0)
log('read', len(ways), 'ways', len(build), 'buildings', len(water), 'waters', len(green), 'greens', len(poi), 'points', 'border', round(border.area / 1e6) if border else None, 'km2')

zone = border if border and cfg.get('exact') else border.buffer(400) if border else box(*xz(W, N), *xz(E, S)); from shapely.prepared import prep; Z = prep(zone); from shapely.geometry import Point; near = lambda x, z: Z.contains(Point(x, z))
for k, h, mh, est, n, p in build:
    c = p.centroid
    if not near(c.x, c.y): continue
    t = key(c.x, c.y); q = tiles[t]; q.b.append([k, round(h * 10), round(mh * 10), est, q.name(n), rel(p.exterior.coords[:-1], t)] + [rel(i.coords[:-1], t) for i in p.interiors]); C['buildings'] += 1; C['height ' + ('guessed' if est else 'known')] += 1
nid, eid = {}, 0
for c, fl, one, lanes, w, layer, n, ids, pts in ways:
    a = 0
    for i in range(1, len(ids)):
        if use[ids[i]] < 2 and i < len(ids) - 1: continue
        seg = pts[a:i + 1]; A, B = nid.setdefault(ids[a], len(nid)), nid.setdefault(ids[i], len(nid)); a = i; m = seg[len(seg) // 2]
        if not near(*m): continue
        for t in {key(*p) for p in seg}: q = tiles[t]; q.r.append([eid, c, fl, one, lanes, round(w * 10), layer, q.name(n), A, B, rel(seg, t)])
        eid += 1; C['road pieces'] += 1
if coast: # the sea: what lies to the right of the coastline, up to the edge of the map
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union, linemerge
    L = unary_union([LineString(c) for c in coast if len(c) > 1]); F = box(*zone.bounds).buffer(3000); parts = list(polygonize(unary_union([L.intersection(F), F.exterior]))); T_ = STRtree(parts); vote = collections.Counter()
    for c in coast:
        for a, b in zip(c, c[1:]):
            l = math.hypot(b[0] - a[0], b[1] - a[1])
            if l < 2: continue
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); n = (-(b[1] - a[1]) / l, (b[0] - a[0]) / l) # x east, z south: this points to the right of the way
            for s in (1, -1):
                for k in T_.query(Point(m[0] + n[0] * s, m[1] + n[1] * s), predicate='within'): vote[k] += s * l
    sea = [p for k, p in enumerate(parts) if vote[k] > 0]; log('sea', len(sea), 'of', len(parts), 'pieces', round(sum(p.area for p in sea) / 1e6), 'km2'); water += sea
def cut(items, put):
    for kind, p in items:
        p = p if p.is_valid else make_valid(p)
        if not p.intersects(zone): continue
        p = p.simplify(.6); x0, z0, x1, z1 = p.bounds
        for i in range(math.floor(x0 / T), math.floor(x1 / T) + 1):
            for j in range(math.floor(z0 / T), math.floor(z1 / T) + 1):
                c = p.intersection(box(i * T, j * T, i * T + T, j * T + T))
                for g in getattr(c, 'geoms', [c]):
                    if g.geom_type == 'Polygon' and g.area > 20 and (not border or zone.intersects(g)): put((i, j), kind, [rel(g.exterior.coords[:-1], (i, j))] + [rel(h.coords[:-1], (i, j)) for h in g.interiors])
cut([(0, p) for p in water], lambda t, k, r: tiles[t].w.append(r)); cut(green, lambda t, k, r: tiles[t].g.append([k] + r))
for k, x, z, n, cu in poi:
    if near(x, z): t = key(x, z); q = tiles[t]; q.p.append([k, *rel([(x, z)], t), q.name(n)] + ([cu] if cu else [])); C['points'] += 1
log('tiled', len(tiles))

os.makedirs(out + '/t', exist_ok=True); size = []; raw = 0
for (i, j), q in tiles.items():
    d = json.dumps({'b': q.b, 'r': q.r, 'w': q.w, 'g': q.g, 'p': q.p, 's': q.names}, ensure_ascii=False, separators=(',', ':')).encode(); raw += len(d); z = gzip.compress(d, 9, mtime=0); size.append((len(z), i, j)); open(f'{out}/t/{i}_{j}.tile', 'wb').write(z)
metro['tracks'] = {}
json.dump(metro, open(out + '/metro.raw.json', 'w'), ensure_ascii=False)
edge = [[round(x), round(z)] for x, z in max(getattr(border, 'geoms', [border]), key=lambda g: g.area).simplify(20).exterior.coords] if border else []
json.dump({'id': cfg['id'], 'origin': cfg['origin'], 'tile': T, 'border': edge, 'tiles': sorted([i, j] for i, j in tiles), 'nodes': len(nid), 'edges': eid, 'source': '© OpenStreetMap contributors, ODbL 1.0'}, open(out + '/index.json', 'w'), separators=(',', ':'))
size.sort(); log(dict(C)); log('files', len(size), 'packed MB', round(sum(s[0] for s in size) / 1e6, 1), 'raw MB', round(raw / 1e6, 1), 'middle KB', size[len(size) // 2][0] // 1000, 'largest', size[-3:]); log('lines', len(metro['lines']), 'stations', len(metro['stations']), 'exits', len(metro['exits']))
