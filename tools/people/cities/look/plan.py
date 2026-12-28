# what to photograph, for see.mjs; run by look.sh. usage: plan.py name kind base [g:]id ...      kinds: face (front, half, side), body (front, back), lod
import sys, json, os
W = os.environ['W']; ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../assets/people'); name, kind, base = sys.argv[1:4]; ids = [a if ':' not in a else a.split(':')[1] for a in sys.argv[4:]]; g = {}
for a in sys.argv[4:]:
    s, i = a.split(':') if ':' in a else ('f' if a.split('/')[-1][0] in 'fF' or 'Female' in a else 'm', a); g[i] = s
hair = lambda i: int(any(os.path.exists(f'{b}/{i}_h.webp') for b in (base, ASSETS)))
P = dict(out=W + '/shot', base=base, people={i: dict(g=g[i], hair=hair(i)) for i in ids}, shots=[])
H = lambda i: 1.62 if g[i] == 'm' else 1.58
if kind == 'face':
    P.update(w=1560, h=520 * 1); P['shots'] = [dict(name=f'{name}_{k}', cam=[0, H(i), 2.6], at=[0, H(i), 0], fov=9.6, row=[dict(id=i, x=-.42, yaw=0), dict(id=i, x=0, yaw=42), dict(id=i, x=.42, yaw=88)]) for k, i in enumerate(ids)]
elif kind == 'faces': # many at once, front and half side
    n = len(ids); P.update(w=min(1600, 270 * n), h=640); sp = .36; x = [(k - (n - 1) / 2) * sp for k in range(n)]; asp = P['w'] / 320; import math; f = 2 * math.degrees(math.atan(.36 / 2 * n / asp * 1.0 / 5)); P['h'] = 320; P['shots'] = [dict(name=f'{name}_{k}', cam=[0, 1.61, 5], at=[0, 1.61, 0], fov=f, row=[dict(id=i, x=x[j], yaw=y) for j, i in enumerate(ids)]) for k, y in enumerate((0, 38))]
elif kind == 'body':
    n = len(ids); P.update(w=min(1800, 230 * n), h=470); P['shots'] = [dict(name=f'{name}_{k}', cam=[0, 1.0, 9], at=[0, .93, 0], fov=12.6, row=[dict(id=i, x=(j - (n - 1) / 2) * .95, yaw=y) for j, i in enumerate(ids)]) for k, y in enumerate((8, 188))]
if kind == 'backs': # backs of heads, up to 8
    import math; n = len(ids); sp = .36; x = [(k - (n - 1) / 2) * sp for k in range(n)]; P.update(w=min(1600, 270 * n), h=320); f = 2 * math.degrees(math.atan(.36 / 2 * n / (P['w'] / 320) / 5)); P['shots'] = [dict(name=f'{name}_{k}', cam=[0, 1.61, 5], at=[0, 1.61, 0], fov=f, row=[dict(id=i, x=x[j], yaw=y) for j, i in enumerate(ids)]) for k, y in enumerate((90, 180, 225))]
if kind == 'waist': P.update(w=800, h=600); P['shots'] = [dict(name=f'{name}_{k}{j}', cam=[0, .92, 5], at=[0, .92, 0], fov=5.2, row=[dict(id=i, x=0, yaw=y)]) for k, i in enumerate(ids) for j, y in enumerate((0, 40))]
if kind == 'chest': P.update(w=800, h=800); P['shots'] = [dict(name=f'{name}_{k}', cam=[0, 1.24, 5], at=[0, 1.24, 0], fov=6.87, row=[dict(id=i, x=0, yaw=0)]) for k, i in enumerate(ids)] # .6 m across
if kind == 'zoom': P.update(w=900, h=700); P['shots'] = [dict(name=f'{name}_{k}', cam=[0, 1.70, 5], at=[0, 1.70, 0], fov=3.4, row=[dict(id=i, x=0, yaw=90)]) for k, i in enumerate(ids)]
if kind == 'feet': n = len(ids); P.update(w=1500, h=520); P['shots'] = [dict(name=f'{name}_{k}', cam=[0, .5, 4], at=[0, .13, 0], fov=6.6, row=[dict(id=i, x=(j - (n - 1) / 2) * .40, yaw=y) for j, i in enumerate(ids)]) for k, y in enumerate((20, 200))]
if kind == 'acts': # the more unusual movements
    L = [('sprint', .3, 60), ('sit2', 3, 30), ('table1', 2, 60), ('crouch', 3, 50), ('squat', 1.8, 40), ('tumble', .8, 60), ('climb', .4, 120), ('dance2', 4, 20), ('umbrella', 2, 30), ('mount', 1.6, 70)]; n = len(L); P.update(w=2000, h=470); P['shots'] = [dict(name=f'{name}_{k}', cam=[0, 1.0, 9], at=[0, .93, 0], fov=12.6, row=[dict(id=i, x=(j - (n - 1) / 2) * .92, yaw=y, clip=c, t=t) for j, (c, t, y) in enumerate(L)]) for k, i in enumerate(ids)]
if kind == 'lods': # the three steps beside each other at the same size: rows of people, one picture a step
    n = len(ids); P.update(w=min(1800, 230 * n), h=470); P['shots'] = [dict(name=f'{name}_{k}', lod=k, cam=[0, 1.0, 9], at=[0, .93, 0], fov=12.6, row=[dict(id=i, x=(j - (n - 1) / 2) * .95, yaw=20, clip='walk1', t=.3) for j, i in enumerate(ids)]) for k in range(3)]
if kind == 'lodhead':
    import math; n = len(ids); sp = .36; x = [(k - (n - 1) / 2) * sp for k in range(n)]; P.update(w=min(1600, 270 * n), h=320); f = 2 * math.degrees(math.atan(.36 / 2 * n / (P['w'] / 320) / 5)); P['shots'] = [dict(name=f'{name}_{k}', lod=k, cam=[0, 1.61, 5], at=[0, 1.61, 0], fov=f, row=[dict(id=i, x=x[j], yaw=30) for j, i in enumerate(ids)]) for k in range(3)]
if kind == 'pose':
    seat = [.5, .44, .42, 0, .0, 0]; L = [('idle1', .5, 8), ('idle1', .5, 188), ('walk1', .28, 40), ('walk1', .88, 90), ('run', .2, 70), ('sit1', 1, 40), ('drive', 0, 62), ('text', 2, 25)]; n = len(L); P.update(w=1840, h=470); P['shots'] = [dict(name=f'{name}_{k}', cam=[0, 1.0, 9], at=[0, .93, 0], fov=12.6, row=[dict(id=i, x=(j - (n - 1) / 2) * 1.0, yaw=y, clip=c, t=t) for j, (c, t, y) in enumerate(L)]) for k, i in enumerate(ids)]
os.makedirs(W + '/plan', exist_ok=True); os.makedirs(W + '/shot', exist_ok=True); json.dump(P, open(f'{W}/plan/{name}.json', 'w'))
