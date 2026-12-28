"""Puts the names of a newly built map into the tiles the game has, and leaves everything else as it is:
python -I rename.py <game tiles dir> <new build dir>   (roads and points have the same order in both; checked)"""
import gzip, json, os, sys
A, N = (os.path.join(d, 't') for d in sys.argv[1:3])
load = lambda p: json.loads(gzip.open(p).read())
changed = named = 0
for f in sorted(os.listdir(A)):
    x, y = load(os.path.join(A, f)), load(os.path.join(N, f))
    assert len(x['r']) == len(y['r']) and len(x['p']) == len(y['p']), f
    S, ix = [], {}

    def put(pair):
        k = tuple(pair)
        if k not in ix: ix[k] = len(S); S.append(list(pair))
        return ix[k]

    def take(t, s, i): return put(s[i]) if isinstance(i, int) and 0 <= i < len(s) else i
    same = len(x['b']) == len(y['b'])
    for a, b in zip(x['r'], y['r']):
        assert a[10] == b[10], f
        old = x['s'][a[7]] if 0 <= a[7] < len(x['s']) else None
        a[7] = take(y, y['s'], b[7])
        if old and not old[1] and S[a[7]][1]: named += 1
    for a, b in zip(x['p'], y['p']):
        assert a[:3] == b[:3], f
        a[3] = take(y, y['s'], b[3])
    for i, a in enumerate(x['b']): a[4] = take(y, y['s'], y['b'][i][4]) if same else take(x, x['s'], a[4])
    x['s'] = S
    raw = json.dumps(x, ensure_ascii=False, separators=(',', ':')).encode()
    with open(os.path.join(A, f), 'wb') as o: o.write(gzip.compress(raw, 9, mtime=0))
    changed += 1
print(changed, 'tiles,', named, 'streets now have an English name too')
