# What does the map data hold inside a box? usage: count.py file.osm.pbf west south east north [name]
import sys, json, collections, time
import osmium

path, w, s, e, n = sys.argv[1], *map(float, sys.argv[2:6])
t0 = time.time()
C = collections.Counter()
road = collections.Counter()
roadkm = collections.Counter()
btag = collections.Counter()
names = collections.Counter()
stations = {}
find = [x.lower() for x in sys.argv[6:]]
found = []
inside = lambda lon, lat: w <= lon <= e and s <= lat <= n

fp = osmium.FileProcessor(path).with_locations().with_filter(osmium.filter.EmptyTagFilter())
for o in fp:
    t = o.tags
    if o.is_node():
        if not inside(o.lon, o.lat):
            continue
        for k in ('shop', 'amenity', 'office', 'tourism', 'railway', 'highway', 'natural'):
            v = t.get(k)
            if v:
                C['node ' + k] += 1
                if k == 'amenity' and v in ('restaurant', 'cafe', 'bar', 'pub', 'fast_food', 'nightclub'):
                    C['food ' + v] += 1
        if t.get('railway') == 'station':
            stations[t.get('name:en') or t.get('name') or '?'] = 1
        p = (o.lon, o.lat)
    elif o.is_way():
        try:
            a = o.nodes[0]
            if not a.location.valid() or not inside(a.lon, a.lat):
                continue
            p = (a.lon, a.lat)
        except Exception:
            continue
        h = t.get('highway')
        if h:
            road[h] += 1
            try:
                roadkm[h] += osmium.geom.haversine_distance(o.nodes) / 1000
            except Exception:
                pass
            if t.get('name'):
                C['named road'] += 1
        if t.get('building'):
            C['building'] += 1
            C['building points'] += len(o.nodes)
            if t.get('height'):
                C['building with height'] += 1
            elif t.get('building:levels'):
                C['building with levels'] += 1
            if t.get('name'):
                C['building with name'] += 1
            btag[t.get('building')] += 1
        if t.get('railway'):
            C['rail ' + t.get('railway')] += 1
        if t.get('natural') == 'water' or t.get('waterway') == 'riverbank':
            C['water area'] += 1
        if t.get('leisure') == 'park':
            C['park'] += 1
    else:
        if t.get('building'):
            C['building relation (whole file)'] += 1
        continue
    if find:
        nm = ' '.join(v for k, v in ((x.k, x.v) for x in t) if k.startswith('name')).lower()
        for f in find:
            if f in nm:
                found.append((f, t.get('name:en') or t.get('name'), t.get('name'), round(p[1], 5), round(p[0], 5), t.get('building') or t.get('highway') or t.get('railway') or t.get('office') or t.get('amenity') or ''))

print('seconds', round(time.time() - t0))
for k, v in sorted(C.items()):
    print(f'{k:34}{v}')
print('roads km', round(sum(roadkm.values())))
print({k: (v, round(roadkm[k])) for k, v in road.most_common(18)})
print('building kinds', btag.most_common(12))
print('stations', len(stations))
for f in found[:60]:
    print(f)
