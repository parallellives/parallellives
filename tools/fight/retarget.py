"""Moves Mesh2Motion's CC0 fight animations onto the Rocketbox skeleton and writes them in the game's clip format.
   python retarget.py <dir with m2m glb files> <assets/people> <out dir> [fight|act]      writes fight_m / fight_f (or act_m / act_f) .bin and .json
   Rule for every bone: take how far it has turned from the source's rest pose and apply that to our rest pose,
   after swinging our arms and legs so that both rest poses point the same way."""
import json, struct, sys, os
import numpy as np
SRC, PPL, OUT = sys.argv[1:4]; SET = (sys.argv[4:] or ['fight'])[0]
# name in the game: file, loop, first second, last second
CLIPS = {
 'guard': ('fighting-idle', 1), 'jab': ('fighting-left-jab', 0), 'cross': ('fighting-right-jab', 0), 'hook': ('melee-hook', 0), 'kick': ('kick-front', 0), 'kick2': ('kick-side', 0), 'spin': ('kick-roundhouse', 0),
 'hithead': ('hit-head', 0), 'hitchest': ('hit-chest', 0), 'stagger': ('hit-knockback', 0), 'fallA': ('death-a', 0), 'fallB': ('death-b', 0), 'fallC': ('death-c', 0), 'fallD': ('death-d', 0), 'getup': ('laytoidle', 0), 'block': ('defend', 0),
 'aim1': ('pistol-aim-neutral', 1), 'gun1': ('pistol-idle', 1), 'shoot1': ('pistol-shoot', 0), 'reload1': ('pistol-reload', 0), 'gun2': ('rifle-idle', 1), 'shoot2': ('rifle-fire', 0), 'reload2': ('rifle-reload', 0), 'run2': ('rifle-run', 1), 'walk2h': ('rifle-walk', 1),
 'swing': ('two-handed-horizontal-swing', 0), 'slam': ('two-handed-overhead-slam', 0), 'bat': ('one-hand-weapon-idle', 1), 'slash': ('sword-regular-a', 0), 'throw': ('grenade-throw', 0), 'door': ('open-door', 0),
 'strafeL': ('strafe-left', 1), 'strafeR': ('strafe-right', 1), 'back': ('walk-backwards', 1), 'hurt': ('idle-hurt', 1), 'limp': ('walk-injured', 1), 'plead': ('reject', 0), 'aim2': ('rifle-fire', 1, 1.05, 1.18), 'cover': ('melee-hook', 1, 0, .02),
}
ACT = {
 'swim': ('swim-fwd', 1), 'swim2': ('swim-2', 1), 'tread': ('swim-idle', 1), 'drive': ('driving', 1), 'sitin': ('sitting-enter', 0), 'sitout': ('sitting-exit', 0), 'push': ('push', 1), 'pickup': ('pick-up', 0), 'grab': ('pickup-table', 0), 'interact': ('interact', 0), 'eat': ('consume', 0),
 'dodgeB': ('dodge-back', 0), 'dodgeL': ('dodge-left', 0), 'dodgeR': ('dodge-right', 0), 'roll': ('roll', 0), 'boot': ('kick-breach', 0), 'kick3': ('kick-spin', 0), 'stab': ('dagger-stab', 0), 'slashes': ('one-hand-slash-combo', 0), 'slashB': ('sword-regular-b', 0), 'slashC': ('sword-regular-c', 0),
 'jump1': ('jump-start', 0), 'jump2': ('jump-air', 1), 'jump3': ('jump-land', 0), 'mount': ('mount-idle', 1), 'cross2': ('punch-cross', 0), 'jab2': ('punch-jab', 0), 'hook2': ('melee-hook-rec', 0), 'dizzy': ('dizzy', 1), 'spent': ('tired-hunched', 1), 'insult': ('insult', 0), 'angry': ('angry', 0), 'confused': ('confused', 0),
 'greet': ('greeting', 0), 'yes': ('yes', 0), 'folded': ('idle-foldarms', 1), 'knife': ('knife-throw', 0), 'fall': ('freefall', 1), 'land': ('land-three-point', 0), 'tumble': ('tumbling', 1), 'climb': ('climbup-1m-rm', 0), 'carry': ('walk-carry', 1), 'thrust': ('spear-thrust', 0), 'chop': ('chop-tree', 0), 'shake': ('idle-shakeoff', 0), 'fist': ('victory-fist-pump', 0), 'squat': ('crouch-idle', 1),
}
if SET == 'act': CLIPS = ACT
FPS = 30
def qm(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a, float), -1, 0); bx, by, bz, bw = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz], -1)
def inv(q): return np.asarray(q, float) * [-1, -1, -1, 1]
def rot(q, v): q = np.asarray(q, float); v = np.asarray(v, float); u = q[..., :3]; w = q[..., 3:]; t = 2*np.cross(u, v); return v + w*t + np.cross(u, t)
def between(a, b):
    a = a/np.linalg.norm(a); b = b/np.linalg.norm(b); c = np.cross(a, b); q = np.array([*c, 1+a@b]); return q/np.linalg.norm(q)
def frame(a, b):  # rotation whose x follows a and whose y is as close as possible to b
    x = a/np.linalg.norm(a); z = np.cross(x, b); z /= np.linalg.norm(z); y = np.cross(z, x); m = np.stack([x, y, z], 1); w = np.sqrt(max(0, 1+m[0,0]+m[1,1]+m[2,2]))/2
    if w > 1e-3: return np.array([(m[2,1]-m[1,2])/(4*w), (m[0,2]-m[2,0])/(4*w), (m[1,0]-m[0,1])/(4*w), w])
    i = int(np.argmax(np.diag(m))); j, k = (i+1) % 3, (i+2) % 3; s = np.sqrt(1+m[i,i]-m[j,j]-m[k,k])*2; q = np.zeros(4); q[i] = s/4; q[j] = (m[j,i]+m[i,j])/s; q[k] = (m[k,i]+m[i,k])/s; q[3] = (m[k,j]-m[j,k])/s; return q
def slerp(a, b, t):
    d = (a*b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); q = a*(1-t)+b*t; return q/np.linalg.norm(q, axis=-1, keepdims=True)
class Src:
    def __init__(s, f):
        d = open(f, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; s.j = json.loads(d[20:20+n]); s.b = d[28+n:]; N = s.j['nodes']; s.name = [x.get('name') for x in N]; s.ix = {n: i for i, n in enumerate(s.name)}; s.par = [-1]*len(N)
        for i, x in enumerate(N):
            for c in x.get('children', []): s.par[c] = i
        s.t0 = np.array([x.get('translation', [0, 0, 0]) for x in N], float); s.r0 = np.array([x.get('rotation', [0, 0, 0, 1]) for x in N], float); s.order = []
        def go(i): s.order.append(i); [go(c) for c in N[i].get('children', [])]
        [go(i) for i in range(len(N)) if s.par[i] < 0]
    def acc(s, i):
        a = s.j['accessors'][i]; v = s.j['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]; T = {5126: np.float32, 5122: np.int16, 5123: np.uint16}[a['componentType']]; o = v.get('byteOffset', 0)+a.get('byteOffset', 0); r = np.frombuffer(s.b, T, a['count']*k, o).reshape(-1, k).astype(float); return r/32767 if a['componentType'] == 5122 else r
    def anim(s, a=0, b=None):
        A = s.j['animations'][0]; ch = {}
        for c in A['channels']: S = A['samplers'][c['sampler']]; ch[(c['target']['node'], c['target']['path'])] = (s.acc(S['input'])[:, 0], s.acc(S['output']))
        T = max(k[-1] for k, _ in ch.values()); b = T if b is None else b; T = b-a; n = max(2, int(round(T*FPS))+1); tt = np.linspace(a, b, n); R = np.repeat(s.r0[None], n, 0); P = np.repeat(s.t0[None], n, 0)
        for (nd, path), (k, v) in ch.items():
            if path == 'scale': continue
            i = np.clip(np.searchsorted(k, tt, 'right')-1, 0, max(0, len(k)-2)); j = np.minimum(i+1, len(k)-1); w = np.clip((tt-k[i])/np.maximum(k[j]-k[i], 1e-6), 0, 1)[:, None]
            if path == 'rotation': R[:, nd] = slerp(v[i], v[j], w)
            else: P[:, nd] = v[i]*(1-w)+v[j]*w
        return T, R, P
    def fk(s, R, P):
        G = np.zeros_like(R); X = np.zeros_like(P)
        for i in s.order:
            p = s.par[i]
            if p < 0: G[:, i] = R[:, i]; X[:, i] = P[:, i]
            else: G[:, i] = qm(G[:, p], R[:, i]); X[:, i] = X[:, p]+rot(G[:, p], P[:, i])
        return G, X
F = {'0': 'thumb', '1': 'index', '2': 'middle', '3': 'ring', '4': 'pinky'}
MAP = {'': 'pelvis', 'Spine': 'spine_01', 'Spine1': 'spine_02', 'Spine2': 'spine_03', 'Neck': 'neck_01', 'Head': 'head'}; NEXT = {}
for S, s in (('L', 'l'), ('R', 'r')):
    for a, b, c, d in (('Clavicle', 'clavicle', None, None), ('UpperArm', 'upperarm', 'Forearm', 'lowerarm'), ('Forearm', 'lowerarm', 'Hand', 'hand'), ('Hand', 'hand', 'Finger2', 'middle_01'), ('Thigh', 'thigh', 'Calf', 'calf'), ('Calf', 'calf', 'Foot', 'foot'), ('Foot', 'foot', None, None), ('Toe0', 'ball', None, None)):
        MAP[f'{S} {a}'] = f'{b}_{s}'
        if c: NEXT[f'{S} {a}'] = (f'{S} {c}', f'{d}_{s}')
    for k, n in F.items():
        for q, u, nx in (('', '01', '1'), ('1', '02', '2'), ('2', '03', None)):
            MAP[f'{S} Finger{k}{q}'] = f'{n}_{u}_{s}'
            if nx: NEXT[f'{S} Finger{k}{q}'] = (f'{S} Finger{k}{nx}', f'{n}_0{int(u)+1}_{s}')
rest = Src(f'{SRC}/rest-pose.glb'); _, R, P = rest.anim(); SG, SX = rest.fk(R[:1], P[:1]); SG, SX = SG[0], SX[0]
for g, body in (('m', 'm02'), ('f', 'f01')):
    raw = open(f'{PPL}/{body}.bin', 'rb').read(); info = json.loads(raw[4:4+struct.unpack('<I', raw[:4])[0]]); B = info['bones']; nm = [b['n'] for b in B]; pa = [b['p'] for b in B]; bx = {n or '': i for i, n in enumerate(nm)}; bx[''] = 0
    meta0 = json.load(open(f'{PPL}/clips_{g}.json')); bones = meta0['bones']; stand = meta0['clips']['idle1']['y']; TG = np.zeros((len(B), 4)); TX = np.zeros((len(B), 3))
    for i, b in enumerate(B):
        if pa[i] < 0: TG[i] = b['r']; TX[i] = b['t']
        else: TG[i] = qm(TG[pa[i]], b['r']); TX[i] = TX[pa[i]]+rot(TG[pa[i]], b['t'])
    ref = {}
    for n, sn in MAP.items():
        i = bx[n]; A = np.array([0, 0, 0, 1.])
        if n in NEXT:
            tn, s2 = NEXT[n]; dt = TX[bx[tn]]-TX[i]; ds = SX[rest.ix[s2]]-SX[rest.ix[sn]]
            if n.endswith('Hand'): S = n[0]; q = S.lower(); A = qm(frame(ds, SX[rest.ix['index_01_'+q]]-SX[rest.ix['pinky_01_'+q]]), inv(frame(dt, TX[bx[S+' Finger1']]-TX[bx[S+' Finger4']])))
            else: A = between(dt, ds)
        elif n.endswith('2') and 'Finger' in n: A = qm(ref[n[:-1]+'1'], inv(TG[bx[n[:-1]+'1']]))
        ref[n] = qm(A, TG[i])
    hipS = SX[rest.ix['pelvis']][1]; blob = []; off = 0; clips = {}
    for name, (f, loop, *cut) in CLIPS.items():
        s = Src(f'{SRC}/{f}.glb'); T, R, P = s.anim(*cut); G, X = s.fk(R, P); n = len(R); W = np.zeros((n, len(bones), 4)); glob = {}
        for bn in MAP: glob[bn] = qm(qm(G[:, s.ix[MAP[bn]]], inv(SG[rest.ix[MAP[bn]]])), ref[bn])
        def world(i):  # world turn of a bone of ours, following the hierarchy for bones the source does not have
            k = '' if i == 0 else nm[i]
            if k in glob: return glob[k]
            glob[k] = qm(world(pa[i]), np.array(B[i]['r'])); return glob[k]
        for k, bn in enumerate(bones):
            if k == 0: W[:, 0] = glob['']; continue
            i = bx[bn]; W[:, k] = qm(inv(world(pa[i])), world(i))
        hip = X[:, s.ix['pelvis']]*(stand/hipS); hip[:, 0] -= hip[0, 0]; hip[:, 2] -= hip[0, 2]
        if loop: hip[:, 0] -= hip[:, 0].mean(); hip[:, 2] -= hip[:, 2].mean(); W = W[:-1] if n > 4 else W; hip = hip[:len(W)]
        W /= np.linalg.norm(W, axis=-1, keepdims=True)
        for i in range(1, len(W)): sg = np.sign((W[i]*W[i-1]).sum(-1, keepdims=True)); sg[sg == 0] = 1; W[i] *= sg
        v = 0.; feet = [X[:, s.ix['ball_'+q]] for q in 'lr']
        if loop and name in ('strafeL', 'strafeR', 'back', 'run2', 'walk2h', 'limp', 'carry'):  # ground speed: how fast the planted foot slides under the body
            a = 0 if 'strafe' in name else 2; sl = [abs(np.diff(ft[:, a]))[(ft[1:, 1] < ft[:, 1].min()+.03)]*FPS for ft in feet]; v = float(np.median(np.concatenate(sl)))*stand/hipS
        q = np.round(W*32767).astype('<i2').tobytes(); h = np.round(hip*8000).clip(-32767, 32767).astype('<i2').tobytes(); clips[name] = dict(n=len(W), fps=FPS, loop=bool(loop), q=off, h=off+len(q), v=[0, round(v, 3)], y=round(float(hip[:, 1].mean()), 4)); blob += [q, h]; off += len(q)+len(h)
        if g == 'm': print(name, len(W), 'speed', round(v, 2), 'hip', hip[:, 1].min().round(2), hip[:, 1].max().round(2))
    open(f'{OUT}/{SET}_{g}.bin', 'wb').write(b''.join(blob)); json.dump(dict(bones=bones, clips=clips), open(f'{OUT}/{SET}_{g}.json', 'w'), separators=(',', ':')); print(g, off//1024, 'KB', 'rest hip', round(hipS, 3), 'stand', stand)
