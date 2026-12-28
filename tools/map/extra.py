# The houses OpenStreetMap does not have, from an over.py file: one line of json each. usage: extra.py in.parquet out.jsonl
import sys, json, duckdb
from shapely import from_wkb
c = duckdb.connect(); n = 0
try: rows = c.execute(f"select id, height, num_floors, ST_AsWKB(geometry) from '{sys.argv[1]}' where src[1] <> 'OpenStreetMap' and not coalesce(is_underground, false)").fetchall()
except Exception: rows = c.execute(f"select id, height, num_floors, geometry::blob from '{sys.argv[1]}' where src[1] <> 'OpenStreetMap' and not coalesce(is_underground, false)").fetchall()
with open(sys.argv[2], 'w') as f:
    for i, h, fl, g in rows:
        g = from_wkb(bytes(g))
        for p in getattr(g, 'geoms', [g]):
            if p.geom_type == 'Polygon' and p.area > 0: f.write(json.dumps([i, h, fl, [[round(x, 7), round(y, 7)] for x, y in p.exterior.coords]]) + '\n'); n += 1
print(n, 'houses')
