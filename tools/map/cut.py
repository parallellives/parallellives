# Cuts a box out of a large map file, with everything the cut pieces refer to. usage: cut.py in.osm.pbf out.osm.pbf west south east north
import sys, time, os
import osmium
src, dst = sys.argv[1:3]; W, S, E, N = map(float, sys.argv[3:7]); t0 = time.time(); n = [0, 0, 0]; ways = set()
if os.path.exists(dst): os.remove(dst)
with osmium.BackReferenceWriter(dst, ref_src=src, overwrite=True, relation_depth=1) as w:
    for o in osmium.FileProcessor(src).with_locations().with_filter(osmium.filter.EmptyTagFilter()):
        if o.is_node():
            if W <= o.lon <= E and S <= o.lat <= N: w.add_node(o); n[0] += 1
        elif o.is_way():
            for q in o.nodes:
                l = q.location
                if l.valid() and W <= l.lon <= E and S <= l.lat <= N: w.add_way(o); ways.add(o.id); n[1] += 1; break
        elif o.is_relation():
            t = o.tags; k = t.get('type')
            if k in ('multipolygon', 'route', 'boundary') and any(m.type == 'w' and m.ref in ways for m in o.members):
                if k == 'boundary' and int(t.get('admin_level') or 0) < 5: continue
                if k == 'route' and t.get('route') not in ('subway', 'light_rail', 'train', 'monorail'): continue
                w.add_relation(o); n[2] += 1
print(n, 'seconds', round(time.time() - t0), 'MB', round(os.path.getsize(dst) / 1e6, 1))
