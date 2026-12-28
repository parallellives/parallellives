from lib import *
import lib, gfx
prop = lib.prop

def bird(kind, S, rings, wc, wprof, wx, span, chord, tail, legs, beak, eye, cols, fn):
    """S overall scale; rings: (y, z, half width, half height) from the face to the tail root"""
    fe = mat('fe', cols['body'], rough=.75, noise=.06, nscale=25/S, grime=.1, gdist=.008, bump=.5, bumpscale=160, bev=.001, fn=fn); wg = mat('wg', img=gfx.wing_folded(kind), rough=.7, noise=.03, grime=.2, gdist=.012, bev=.001); wo = mat('wo', img=gfx.wing_open(kind), rough=.7, noise=.03, grime=0, bev=.001); tl = mat('tl', img=gfx.tailpic(kind), rough=.7, noise=.03, grime=.15, gdist=.01, bev=.001); lg = mat('lg', cols['leg'], rough=.6, noise=.12, nscale=60, grime=.2, gdist=.006, bev=.001); bk = mat('bk', rough=.35, noise=.05, grime=.1, gdist=.004, bev=.001, color=cols['beak'], fn=cols.get('beakfn')); ey = mat('ey', cols['iris'], rough=.08, noise=0, grime=0, bev=.0005, fn=lambda nd, mix, m, S_, X: dict(color=mix(nd('ShaderNodeMath', operation='LESS_THAN', inp={0: nd('ShaderNodeVectorMath', operation='LENGTH', inp={0: nd('ShaderNodeCombineXYZ', inp={0: nd('ShaderNodeSeparateXYZ', inp={0: X['uv']}).outputs[0], 1: 0.}).outputs[0]}).outputs['Value'], 1: .55}).outputs[0], S_['color'], lin('#050505'))))
    n = 12; C = [np.array([y, z]) for y, z, a, b in rings]; R = []
    for i, (y, z, a, b) in enumerate(rings):
        t = C[min(i+1, len(C)-1)]-C[max(i-1, 0)]; t = t/np.linalg.norm(t); nrm = np.array([-t[1], t[0]]); nrm = nrm if nrm[1] > 0 or abs(t[0]) < .4 and nrm[0] > 0 else -nrm
        R.append([(a*math.cos(2*math.pi*(j+.5)/n), y+nrm[0]*b*math.sin(2*math.pi*(j+.5)/n), z+nrm[1]*b*math.sin(2*math.pi*(j+.5)/n)) for j in range(n)])
    body = loft(R, fe, (True, True)); 
    # make sure the skin faces outwards
    f = body.F[5*n]; c = np.array([0, *C[5]]); q = body.V[list(f)]; 
    if np.dot(np.cross(q[1]-q[0], q[2]-q[0]), q.mean(0)-c) < 0: body._flip(); body.flipped = False
    body.set(uvs=1.0)
    def tailp(w0, w1, L, a, th=.004):
        y0, z0 = tail[0], tail[1]; ca, sa = math.cos(a), math.sin(a); xs = np.linspace(-1, 1, 5); V = []; 
        for k, (t, w) in enumerate(((0, w0), (.5, (w0+w1)/2), (1, w1))):
            for x in xs: V.append((x*w, y0+t*L*ca-(.06*L*x*x if t == 1 else 0), z0+t*L*sa-.012*S/.32*x*x*(1 if t else .6)+th*(1-t)))
        F = []; uv = []
        for k in range(2):
            for i in range(4): F.append((k*5+i, k*5+i+1, k*5+i+6, k*5+i+5)); uv += [(i/4, k/2), ((i+1)/4, k/2), ((i+1)/4, k/2+.5), (i/4, k/2+.5)]
        a_ = Part(V, F, tl, uv); g = a_.V[list(a_.F[0])]; 
        if np.cross(g[1]-g[0], g[2]-g[0])[2] < 0: a_._flip(); a_.flipped = False
        b_ = a_.copy(); b_._flip(); b_.flipped = False; b_.V = b_.V-np.array([0, 0, th*.6]); return [a_.set(uvs=1.1), b_.set(uvs=.6)]
    # folded wings
    nu, nv = 7, 4; V = []; F = []; uv = []
    for i in range(nu+1):
        u = i/nu; yc = wc[0][0]+(wc[1][0]-wc[0][0])*u; zc = wc[0][1]+(wc[1][1]-wc[0][1])*u+wc[2]*math.sin(math.pi*u); w = np.interp(u, *wprof); X = np.interp(u, *wx)
        for j in range(nv+1): v = j/nv*2-1; V.append((X*(math.cos(v*1.05) if v > 0 else math.cos(v*.75)), yc+(w*v*.35), zc+w*v))
    for i in range(nu):
        for j in range(nv): F.append((i*(nv+1)+j, (i+1)*(nv+1)+j, (i+1)*(nv+1)+j+1, i*(nv+1)+j+1)); uv += [(i/nu, j/nv), ((i+1)/nu, j/nv), ((i+1)/nu, (j+1)/nv), (i/nu, (j+1)/nv)]
    w1 = Part(V, F, wg, uv); g = w1.V[list(F[nv*2+2])]; 
    if np.cross(g[1]-g[0], g[2]-g[0])[0] < 0: w1._flip(); w1.flipped = False
    w2 = w1.inst().sc(-1, 1, 1); 
    # legs
    def leg(x):
        y, z, yb = legs['hip'][0], legs['hip'][1], legs['foot']; r = legs['r']; t = legs['toe']; q = [tube([(x, y, z), (x*1.05, yb+.004, r*1.2)], [r*1.5, r], 5, lg, cap=False)]
        for a, L in ((-32, 1), (0, 1.15), (32, 1), (180, .6)): s, c = math.sin(math.radians(a)), math.cos(math.radians(a)); q.append(Part([(x*1.05-r*.8*c, yb-r*.8*s*-1, r*.4), (x*1.05+r*.8*c, yb+r*.8*s*-1, r*.4), (x*1.05+s*t*L, yb-c*t*L, .0006), (x*1.05, yb, r*2.)], [(0, 1, 3), (0, 3, 2), (3, 1, 2)], lg))
        if legs.get('web'): q.append(Part([(x*1.05, yb, .0022), (x*1.05-t*.53, yb-t*.85, .0012), (x*1.05, yb-t*1.12, .0012), (x*1.05+t*.53, yb-t*.85, .0012)], [(0, 1, 2), (0, 2, 3)], lg))
        for p in q:   # every toe face looks up or outwards
            for i, f in enumerate(p.F):
                g = p.V[list(f)]; nn = np.cross(g[1]-g[0], g[2]-g[0])
                if len(f) == 3 and np.dot(nn, g.mean(0)-np.array([p.V[:, 0].mean(), p.V[:, 1].mean(), -.02])) < 0: p.F[i] = f[::-1]
            if p.uv is None: fin(p)
        return q
    L1 = leg(legs['x']); L2 = [p.inst().sc(-1, 1, 1) for p in L1]
    # beak and eyes
    by, bz, bl, bw, bh, bd = beak; B = loft([[(bw*math.cos(a), by, bz+bh*math.sin(a)) for a in np.arange(6)*math.pi/3], [(bw*.75*math.cos(a), by-bl*.55, bz-bd*.25+bh*.8*math.sin(a)) for a in np.arange(6)*math.pi/3], [(bw*.12*math.cos(a), by-bl, bz-bd+bh*.15*math.sin(a)) for a in np.arange(6)*math.pi/3]], bk, (False, True)); g = B.V[list(B.F[1])]
    if np.dot(np.cross(g[1]-g[0], g[2]-g[0]), g.mean(0)-np.array([0, by-bl*.3, bz])) < 0: B._flip(); B.flipped = False
    ex, eyy, ez, er = eye; E = lathe([(er, 0), (er*.6, er*.5), (0, er*.62)], 7, ey, (False, False)); E.uv = np.array([(math.hypot(E.V[i][0], E.V[i][1])/er, 0) for f in E.F for i in f]); E = E.ry(90).at(ex, eyy, ez); E2 = E.inst().sc(-1, 1, 1)
    stand = [body, w1, w2, B.set(uvs=1.5), E.set(uvs=2), E2]+tailp(*tail[2:6])+L1+L2
    # flying copy: body level, tail fanned, wings out, feet gone
    A = tail[6]; piv = np.array([0, *C[8]]); T = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(A), 4, 'X') @ Matrix.Translation(-piv); fl = [p.inst().tf(T) for p in (body, B, E, E2)]; tt = [p.tf(T) for p in tailp(tail[2]*1.2, tail[3]*1.9, tail[4], tail[5]+math.radians(-A)*0)]; fl += tt
    m = 9; X = [0, .1, .24, .38, .5, .62, .74, .85, .94, 1.]; le = np.interp(X, *chord['le']); te = np.interp(X, *chord['te']); hz = np.interp(X, *chord['h']); V = []; F = []; uv = []; y0, z0 = chord['root']; x0 = chord['x0']
    for i, x in enumerate(X):
        for j in range(3): t = j/2; V.append((x0+x*span, y0+(le[i]*(1-t)+te[i]*t), z0+hz[i]+chord['camber']*math.sin(math.pi*(1-t)*.8)))
    for i in range(m):
        for j in range(2): F.append((i*3+j, i*3+j+1, i*3+j+4, i*3+j+3)); uv += [(X[i], 1-j/2*.8), (X[i], 1-(j+1)/2*.8), (X[i+1], 1-(j+1)/2*.8), (X[i+1], 1-j/2*.8)]
        if i >= 1:   # feather tips
            a, b = i*3+2, i*3+5; d_ = chord['tip']*(1 if i < 5 else 1.5); k = len(V); mx = (V[a][0]+V[b][0])/2+d_*(.1 if i < 5 else .7); V.append((mx, (V[a][1]+V[b][1])/2+d_, (V[a][2]+V[b][2])/2-.002)); F.append((a, k, b)); uv += [(X[i], .2), ((X[i]+X[i+1])/2, .03), (X[i+1], .2)]
    a1 = Part(V, F, wo, uv); g = a1.V[list(a1.F[4])]
    if np.cross(g[1]-g[0], g[2]-g[0])[2] < 0: a1._flip(); a1.flipped = False
    a2 = a1.copy(); a2._flip(); a2.flipped = False; a2.V = a2.V-np.array([0, 0, .0025*S/.32]); a1.uvs = .9; a2.uvs = .5; fl += [a1, a2]+[p.inst().sc(-1, 1, 1) for p in (a1, a2)]
    return stand, fl

def poscol(nd, mix, m, X): 
    s = nd('ShaderNodeSeparateXYZ', inp={0: X['obj']}); return s.outputs[0], s.outputs[1], s.outputs[2]

@prop
def pigeon():
    rings = [(-.1265, .2335, .004, .005), (-.120, .2365, .0125, .0125), (-.104, .240, .0175, .0195), (-.086, .236, .0185, .0215), (-.0735, .219, .0175, .0225), (-.068, .196, .0225, .028), (-.060, .168, .036, .042), (-.036, .140, .047, .052), (.0, .118, .051, .050), (.042, .102, .046, .042), (.082, .088, .032, .028), (.112, .078, .017, .013)]
    def fn(nd, mix, m, S, X):
        x, y, z = poscol(nd, mix, m, X); mr = lambda v, a, b, c=0., d=1.: nd('ShaderNodeMapRange', inp={0: v, 1: a, 2: b, 3: c, 4: d}).outputs[0]; n = nd('ShaderNodeTexNoise', inp={0: X['obj'], 'Scale': 70., 'Detail': 3.}).outputs[0]; zz = m('ADD', z, m('MULTIPLY', m('SUBTRACT', n, .5), .022))
        ir = mix(mr(nd('ShaderNodeTexNoise', inp={0: X['obj'], 'Scale': 38.}).outputs[0], .42, .58), lin('#2f6b57'), lin('#6b4a78')); c = mix(mr(zz, .158, .172), lin('#8d95a1'), ir); c = mix(mr(zz, .205, .218), c, lin('#4f5661')); c = mix(m('MULTIPLY', mr(y, .055, .07), mr(z, .085, .1)), c, lin('#dfe2e4')); k = m('MULTIPLY', mr(zz, .155, .175), mr(zz, .222, .205)); return dict(color=c, rough=m('SUBTRACT', .75, m('MULTIPLY', k, .4)), metal=m('MULTIPLY', k, .35))
    cere = lambda nd, mix, m, S, X: dict(color=mix(nd('ShaderNodeMath', operation='GREATER_THAN', inp={0: poscol(nd, mix, m, X)[1], 1: -.1305}).outputs[0], lin('#3a3638'), lin('#d9d5cf')))
    st, fl = bird('pigeon', .32, rings, ((-.058, .152), (.165, .074), .006), ([0, .12, .35, .6, .82, 1], [.014, .036, .046, .036, .018, .003]), ([0, .12, .35, .6, .82, 1], [.036, .050, .0555, .047, .026, .008]), .27, dict(le=([0, .35, .5, 1], [-.045, -.075, -.07, .02]), te=([0, .4, .6, 1], [.07, .068, .062, .04]), h=([0, .4, 1], [0, .035, .02]), root=(-.02, .145), x0=.03, camber=.008, tip=.014), (.105, .080, .017, .030, .10, math.radians(-15), 24), dict(hip=(.012, .085), foot=.008, x=.02, r=.0028, toe=.026), (-.1255, .2335, .021, .0038, .0045, .005), (.0168, -.106, .2425, .0042), dict(body='#8d95a1', leg='#b8493f', beak='#3a3638', iris='#d8641e', beakfn=cere), fn)
    finish('pigeon', st, 512, 130, nodes=dict(fly=fl), aod=.04, aow=.25, floor=False, ang=60, q=(82, 74, 64), nsize=256, osize=128)

@prop
def gull():
    rings = [(-.243, .358, .006, .008), (-.232, .363, .019, .020), (-.205, .369, .027, .030), (-.175, .364, .029, .034), (-.150, .343, .029, .037), (-.135, .312, .037, .045), (-.118, .272, .056, .064), (-.075, .232, .072, .077), (-.010, .205, .077, .073), (.065, .185, .068, .061), (.135, .168, .046, .040), (.19, .156, .024, .017)]
    def fn(nd, mix, m, S, X):
        x, y, z = poscol(nd, mix, m, X); mr = lambda v, a, b, c=0., d=1.: nd('ShaderNodeMapRange', inp={0: v, 1: a, 2: b, 3: c, 4: d}).outputs[0]; n = nd('ShaderNodeTexNoise', inp={0: X['obj'], 'Scale': 40., 'Detail': 3.}).outputs[0]; zz = m('ADD', z, m('MULTIPLY', m('SUBTRACT', n, .5), .02))
        back = m('MULTIPLY', m('MULTIPLY', mr(zz, .245, .262), mr(y, -.085, -.065)), mr(y, .14, .12)); return dict(color=mix(back, S['color'], lin('#a9b3be')))
    red = lambda nd, mix, m, S, X: dict(color=mix(nd('ShaderNodeMath', operation='LESS_THAN', inp={0: nd('ShaderNodeVectorMath', operation='DISTANCE', inp={0: X['obj'], 1: nd('ShaderNodeCombineXYZ', inp={0: poscol(nd, mix, m, X)[0], 1: -.276, 2: .344}).outputs[0]}).outputs['Value'], 1: .0075}).outputs[0], S['color'], lin('#c63a22')))
    st, fl = bird('gull', .55, rings, ((-.115, .255), (.30, .165), .010), ([0, .12, .35, .6, .82, 1], [.022, .055, .066, .046, .021, .003]), ([0, .12, .35, .6, .82, 1], [.054, .076, .083, .066, .032, .006]), .62, dict(le=([0, .35, .5, 1], [-.075, -.135, -.125, .05]), te=([0, .4, .6, 1], [.095, .075, .06, .07]), h=([0, .4, 1], [0, .085, .03]), root=(-.03, .245), x0=.045, camber=.012, tip=.016), (.18, .160, .025, .040, .13, math.radians(-12), 20), dict(hip=(.0, .15), foot=-.006, x=.03, r=.0042, toe=.05, web=1), (-.240, .358, .054, .0065, .0095, .010), (.0262, -.212, .374, .0056), dict(body='#f1f1ee', leg='#d99a8e', beak='#e8b43a', iris='#ead27a', beakfn=red), fn)
    finish('gull', st, 512, 130, nodes=dict(fly=fl), aod=.06, aow=.25, floor=False, ang=60, q=(82, 74, 64), nsize=256, osize=128)
