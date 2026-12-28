# After join.py: the names of the new part of a place. usage: addnames.py <names.tile before> <index.json before> <names.tile made by names.py for the whole place> <where to write>
# What lay in the old tiles keeps its old entry; a street that goes on into the new part gets one entry for each part, unless both ends of it meet.
import sys, json, gzip, math
A, I, B, O = sys.argv[1:5]; rd = lambda f: json.loads(gzip.open(f).read()); a, b = rd(A), rd(B); old = {tuple(t) for t in json.load(open(I))['tiles']}; new = lambda q: (math.floor(q[1] / 1000), math.floor(q[2] / 1000)) not in old
p = [q for q in b['p'] if new(q)]; s = [q for q in b['s'] if new(q)]; print('old', len(a['p']), len(a['s']), 'new', len(p), len(s)); a['p'] += p; a['s'] += s
open(O, 'wb').write(gzip.compress(json.dumps(a, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
