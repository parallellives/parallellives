# Building outlines from Overture Maps for a box, into a local file. Reads only the parts of the files that cover it. usage: over.py out.parquet west south east north
import sys, time, json, urllib.request, duckdb
out = sys.argv[1]; W, S, E, N = map(float, sys.argv[2:6]); t = time.time(); base = '/'.join(out.split('/')[:-1]); REL = '2026-12-16.0'
col = json.load(urllib.request.urlopen(f'https://stac.overturemaps.org/{REL}/buildings/building/collection.json', timeout=40)); box = col['extent']['spatial']['bbox'][1:]; items = [l['href'] for l in col['links'] if l['rel'] == 'item']
hit = [i for i, b in enumerate(box) if b[0] <= E and b[2] >= W and b[1] <= N and b[3] >= S]; print(len(box), 'boxes', len(items), 'items', 'hits', hit, flush=True)
files = []
for i in hit:
    u = items[i] if items[i].startswith('http') else f'https://stac.overturemaps.org/{REL}/buildings/building/' + items[i].removeprefix('./'); a = json.load(urllib.request.urlopen(u, timeout=40))['assets']; h = next(v['href'] for v in a.values() if '.parquet' in v['href'] and ('amazonaws' in v['href'] or v['href'].startswith('s3'))); files.append(h.replace('s3://overturemaps-us-west-2/', 'https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/'))
print(files, flush=True); c = duckdb.connect(); c.execute(f"set extension_directory='{base}/../../env/duck'; set threads=6; set memory_limit='6GB'; set temp_directory=''"); c.execute('install httpfs; load httpfs')
c.execute(f"copy (select id, height, num_floors, class, subtype, is_underground, names.primary as name, list_transform(sources, lambda x: x.dataset) as src, geometry from read_parquet({files}) where bbox.xmin between {W} and {E} and bbox.ymin between {S} and {N}) to '{out}' (format parquet, compression zstd)")
print(round(time.time() - t), 's')
for r in c.execute(f"select src[1], count(*), count(height), count(num_floors) from '{out}' group by 1 order by 2 desc").fetchall(): print(r)
