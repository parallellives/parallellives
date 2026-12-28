"""Trees that grow like real ones: the trunk forks into limbs, limbs carry branches, branches carry twigs, and the leaves sit on the twigs.
So there are gaps with sky behind them, wood shows between the leaves, and no crown is a ball. How dark it is inside a crown is worked out from the leaves themselves."""
from lib import *
import lib, leaves
from plants import wood, radii, barkset, twoside, write_tree
prop = lib.prop; Z = np.array([0, 0, 1.])
unit = lambda v: v/max(np.linalg.norm(v), 1e-9)

def across(d, r):
    """some direction at a right angle to d"""
    v = np.cross(d, r.normal(size=3)); return unit(v)

class Crown:
    """how far a tree reaches in every direction: an ellipsoid with dents and bulges"""
    def __init__(s, C, Rc, r, rough=.13): s.C = np.array(C, float); s.R = np.array(Rc, float); s.k = r.normal(size=(6, 3))*np.array([2.1, 2.1, 1.6]); s.f = r.uniform(0, 6.28, 6); s.rough = rough
    def rho(s, p): q = (p-s.C)/s.R; l = np.linalg.norm(q); return l/(1+s.rough*np.cos(s.k@unit(q)+s.f).sum()/2.4)
    def reach(s, p, d, most=30):
        """metres from p along d to the edge"""
        t = 0.
        while t < most and (s.rho(p+d*t) < 1 or t < .3): t += .15
        return t

class Skel:
    def __init__(s, r): s.r = r; s.P = []; s.par = []
    def add(s, p, k): s.P.append(np.array(p, float)); s.par.append(k); return len(s.P)-1
    def run(s, i, d, L, step, up=0., wob=.12, droop=0.):
        """a shoot from node i: it wanders a little, turns up to the light, and its own weight pulls the end down"""
        r = s.r; n = max(int(round(L/step)), 1); h = L/n; d = unit(d); out = [i]; w = r.normal(size=3)*wob
        for k in range(n): t = (k+1)/n; w = w*.6+r.normal(size=3)*wob; d = unit(d+w*h+Z*(up*(1-t)-droop*t)*h); i = s.add(s.P[i]+d*h, i); out.append(i)
        return out

def grow(seed, C, Rc, trunk_r, fork, limbs, elev, lead=0., lean=(0, 0), step=.35, gap2=.55, ang2=52, len2=.62, gap3=.34, len3=(.35, .7), up=.25, droop=.12, wob=.16, rough=.13, bare=.26, flat=0., low=None):
    """-> nodes, parents, twigs [(point, direction, centre of its bough)]. fork: height of the first limbs; lead: how far the trunk itself goes on, as a share of the crown; elev: steepness of the lowest and the highest limb"""
    r = np.random.RandomState(seed); S = Skel(r); K = Crown(C, Rc, r, rough); top = K.C[2]+K.R[2]; H = fork+(top-fork)*lead; n = max(int(H/step), 4); ph = r.uniform(0, 6.28, 2); tr = []
    for t in np.linspace(0, 1, n+1): z = H*t; q = min(z/fork, 1.6); tr.append(S.add((lean[0]*q**1.5+trunk_r*.55*math.sin(q*4.1+ph[0])*min(q*2, 1), lean[1]*q**1.5+trunk_r*.55*math.sin(q*3.3+ph[1])*min(q*2, 1), z), len(S.P)-1))
    twigs = []; a = r.uniform(0, 6.28); on = [i for i in tr if S.P[i][2] >= fork-.01] or [tr[-1]]; arms = []
    for k in range(limbs):
        t = k/max(limbs-1, 1); i = on[min(int(t*len(on)), len(on)-1)] if lead else tr[-1-(k % 2 if n > 6 else 0)]; a += 2.39996+r.uniform(-.35, .35); e = math.radians(elev[0]+(elev[1]-elev[0])*t+r.uniform(-7, 7)); d = np.array([math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e)]); L = K.reach(S.P[i], d)*r.uniform(.84, .98)
        arms.append(S.run(i, d, L, step, up, wob, droop))
    if lead: arms.append(tr[-max(int((H-fork)/step*.5), 2):]+S.run(tr[-1], Z+r.normal(size=3)*.15, max(top-H, step)*.9, step, 0, wob)[1:])
    def sprout(c, i, d, L, gap, first=0.):
        """twigs along a branch, on both sides in turn, and one at its end"""
        l = c[max(int(len(c)*first), 1):]; m = max(int(L/gap), 1); side = across(d, r)
        for q in range(m):
            f = (q+.5+r.uniform(-.3, .3))/m*(len(l)-1); k = l[int(np.clip(f, 0, len(l)-1))]; e = unit(S.P[k]-S.P[S.par[k]]); s = np.cross(e, Z); s = unit(s)*(1 if q % 2 else -1) if np.linalg.norm(s) > .2 else side*(1 if q % 2 else -1); v = unit(e*.75+s*r.uniform(.5, 1.1)+Z*r.uniform(-.25, .5)+r.normal(size=3)*.2); twigs.append((k, v, r.uniform(*len3), c))
        k = c[-1]; twigs.append((k, unit(S.P[k]-S.P[S.par[k]]+r.normal(size=3)*.12), len3[1], c))
    for c in arms:
        tot = sum(np.linalg.norm(S.P[b]-S.P[a_]) for a_, b in zip(c, c[1:])); m = max(int(tot*(1-bare)/gap2), 1); roll = r.uniform(0, 6.28)
        for q in range(m):
            t = bare+(1-bare)*(q+.5+r.uniform(-.25, .25))/m; i = c[int(np.clip(t*(len(c)-1), 1, len(c)-1))]; e = unit(S.P[i]-S.P[S.par[i]]); roll += 2.4+r.uniform(-.5, .5); x = unit(np.cross(e, Z)) if abs(e[2]) < .95 else np.array([1., 0, 0]); y = np.cross(x, e); s = x*math.cos(roll)+y*math.sin(roll)*(1-flat); b = math.radians(ang2+r.uniform(-12, 12)); v = unit(e*math.cos(b)+unit(s)*math.sin(b)+Z*.12)
            L = min(K.reach(S.P[i], v)*r.uniform(.8, 1.0), len2*tot*(1.15-.75*t)*r.uniform(.75, 1.2))
            if L < .35: twigs.append((i, v, len3[1], c)); continue
            g = S.run(i, v, L, step*.8, up*.7, wob*1.3, droop*1.4); sprout(g, i, v, L, gap3)
        sprout(c, c[-1], S.P[c[-1]]-S.P[c[-2]], tot*(1-bare), gap3*1.5, bare+.1)
    P = np.array(S.P); T = [(P[k], v, l, P[c[len(c)//2]]*.5+P[c[-1]]*.5) for k, v, l, c in twigs]
    low = fork*.92 if low is None else low; T = [q for q in T if q[0][2]+min(q[1][2], 0)*q[2] > low]
    return P, S.par, T, K

def sprays(T, K, size, r, per=2.2, shelf=.5):
    """twigs -> pictures of leafy twigs standing on them: [(foot, direction up the picture, facing, size, centre of the bough)]"""
    it = []
    for p, v, l, c in T:
        n = int(per)+(r.rand() < per % 1)
        for k in range(n):
            s = size*r.uniform(.72, 1.15)*(.8+.35*l/.7); d = unit(v+r.normal(size=3)*(.18 if not k else .45)); d = unit(d*np.array([1, 1, .45 if d[2] < 0 else 1.])); out = unit(p-c+(p-K.C)*.35)
            nn = Z*1.0+out*.35+r.normal(size=3)*.35 if r.rand() < shelf else out*.8+Z*.35+r.normal(size=3)*.7   # some lie like shelves, the others face outwards
            it.append((p+v*l*r.uniform(-.1, .75)*(k > 0)-d*s*.06, d, nn, s, c))
    return it

def shade(it, cover=.42, cell=.4):
    """how much sky reaches each picture through all the others -> function(points) giving 0..1"""
    A = np.array([p+d*s*.5 for p, d, n, s, c in it]); lo = A.min(0)-3*cell; N = np.ceil((A.max(0)-lo)/cell).astype(int)+4; G = np.zeros(N)
    for (p, d, n, s, c) in it:
        for t in (.25, .5, .75): i = tuple(((p+d*s*t-lo)/cell).astype(int)); G[i] += s*s*cover/3/cell**3
    g = np.arange(18); z = 1-(g+.5)/18*1.15; a = 2.39996*g; D = np.stack([np.cos(a)*np.sqrt(np.clip(1-z*z, 0, 1)), np.sin(a)*np.sqrt(np.clip(1-z*z, 0, 1)), z], 1); W = .3+.7*np.clip(z, 0, 1)
    def f(q):
        q = np.asarray(q, float); o = np.zeros(len(q))
        for d, w in zip(D, W):
            s = np.zeros(len(q))
            for k in range(1, 13): i = ((q+d*cell*(k+.4)-lo)/cell).astype(int); ok = ((i >= 0) & (i < N)).all(1); s[ok] += G[tuple(i[ok].T)]*cell
            o += w*np.exp(-.42*s)
        return o/W.sum()
    return f

def foliage(it, cells, K, sky, seed=1, tint=.10, dark=.42, bend=.2, drop=.08, warm=(1.06, 1.02, .86)):
    r = np.random.RandomState(seed); nx, ny = cells; V = []; F = []; uv = []; N = []; T = []; hue = {}
    for p, d, n, s, c in it:
        n = unit(n-d*n.dot(d)); x = np.cross(d, n); q = r.randint(nx*ny); u0, v0 = (q % nx)/nx, 1-(q//nx+1)/ny; e = .004; o = len(V); fl = r.rand() < .5; key = tuple(np.round(c, 2)); hue.setdefault(key, r.normal(size=3)*np.array([.07, .035, .05])); t = (1+hue[key]+r.normal(size=3)*np.array([tint, tint*.55, tint*.6]))*(1+r.normal()*tint*.8)
        for j in (0, 1):
            for i in (0, 1): V.append(p+x*(i-.5)*s+d*j*s-n*bend*s*(((i+j) % 2)-.5)-Z*drop*s*j)
        F.append((o, o+1, o+3, o+2)); uv += [(u0+((1-a) if fl else a)/nx, v0+b/ny) for a, b in ((e*nx, e*ny), (1-e*nx, e*ny), (1-e*nx, 1-e*ny), (e*nx, 1-e*ny))]
        for k in (o, o+1, o+3, o+2): w = V[k]; m = unit(unit(w-c)*.55+unit((w-K.C)/K.R**2)*.5+n*(1 if n.dot(w-K.C) > 0 else -1)*.30+Z*.62); N.append(m); T.append(t)
    S = sky(np.array(V)); a = S[np.array([k for f in F for k in f])]; lo, hi = np.percentile(a, (4, 90)); a = np.clip((a-lo)/max(hi-lo, 1e-6), 0, 1); L = dark+(1-dark)*a[:, None]; col = L*np.array(T)*(1+(np.array(warm)-1)*a[:, None]**2)   # young leaves outside are lighter and warmer
    P = Part(V, F, 'leaf', uv); P.nrm = np.array(N); P.col = np.clip(col, 0, 1); P.atlas = P.uv; P.out = 'leaf'; return twoside(P)

def tree(name, seed, trunk_r, leaf, bark, size, cells=(2, 2), vs=1., wmin=.016, d1=.52, s1=1.28, d2=.17, s2=2.0, per=2.2, shelf=.5, tint=.10, dark=.42, bsize=(512, 512), lean=(0, 0), cover=.42, warm=(1.06, 1.02, .86), **o):
    P, par, T, K = grow(seed, trunk_r=trunk_r, lean=lean, **o); r = np.random.RandomState(seed+7); R, ch = radii(P, par, trunk_r, tip=.009); it = sprays(T, K, size, r, per, shelf); sky = shade(it, cover); u = r.permutation(len(it))/len(it)
    thick = lambda a, b, c, d: (lambda q: a if q > trunk_r*.6 else b if q > .06 else c if q > .03 else d); w = [wood(P, par, R, ch, wmin, thick(10, 6, 4, 3), vs=vs), wood(P, par, R, ch, max(trunk_r*.13, wmin*1.5), thick(7, 4, 3, 3), vs=vs, skip=2), wood(P, par, R, ch, max(trunk_r*.27, wmin*2.2), thick(5, 3, 3, 3), vs=vs, skip=3)]
    def some(share, big): return [(p+d*s*.5-d*s*big*.5, d, n+(p-K.C)*.12, s*big, c) for k, (p, d, n, s, c) in zip(u, it) if k < share]
    l = [foliage(it, cells, K, sky, seed, tint, dark, warm=warm), foliage(some(d1, s1), cells, K, sky, seed+1, tint*.8, dark, warm=warm), foliage(some(d2, s2), cells, K, sky, seed+2, tint*.6, dark, .14, .04, warm)]
    V = l[0].V; print(f'NOTE {name} sprays {len(it)} reach {np.percentile(np.hypot(V[:,0], V[:,1]), 98):.2f} top {V[:,2].max():.1f} bottom {V[:,2].min():.1f}', flush=True)
    write_tree(name, [[a, b] for a, b in zip(w, l)], leaf, bark, bsize, lean=(lean[0], o['fork']) if abs(lean[0]) > .3 else None)

def PLANE(): return leaves.tone(leaves.spray('x_plane', 'LeafSet010', 1, ls=.17, shoots=7, dense=1.15), 70, .66)
def LINDEN(): return leaves.tone(leaves.spray('x_linden', 'LeafSet004', 2, ls=.105, shoots=9, dense=1.1, tint=('#c4c9a4', '#f3efc0'), m=1.5), 66, .62)
def OAK(): return leaves.tone(leaves.spray('x_oak', 'LeafSet024', 3, ls=.088, shoots=10, dense=1.15, tint=('#9a9466', '#d6cb90'), m=1.1), 64, .56)
def YOUNG(): return leaves.tone(leaves.spray('x_young', 'LeafSet014', 9, ls=.14, shoots=7, dense=1.15, tint=('#8f9777', '#c9c898'), m=1.), 76, .72)

@prop
def tree_plane_a(): tree('tree_plane_a', 3, .19, PLANE(), barkset('Bark007', val=1.0, sat=.8, acg=True), .80, C=(0, 0, 5.8), Rc=(3.4, 3.2, 3.4), fork=2.6, limbs=8, elev=(24, 74), lead=.42, per=2.6, gap2=.42, gap3=.27)
@prop
def tree_plane_b(): tree('tree_plane_b', 8, .15, LINDEN(), barkset('bark_brown_02', val=1.05, sat=.55), .64, C=(0, 0, 5.0), Rc=(2.45, 2.35, 3.3), fork=2.1, limbs=16, elev=(20, 68), lead=.78, gap2=.36, gap3=.25, per=2.5, len2=.6, droop=.16)
@prop
def tree_plane_c(): tree('tree_plane_c', 14, .15, PLANE(), barkset('Bark007', val=.92, sat=.7, acg=True), .78, C=(.1, 0, 4.7), Rc=(3.0, 2.75, 2.45), fork=2.2, limbs=7, elev=(26, 70), lead=.25, lean=(.18, .1), per=2.6, gap2=.40, gap3=.26)
@prop
def tree_big(): tree('tree_big', 21, .36, OAK(), barkset('Bark012', val=.75, sat=.45, acg=True), .72, C=(0, 0, 8.0), Rc=(6.7, 6.4, 5.1), fork=3.1, limbs=11, elev=(15, 74), lead=.35, step=.5, gap2=.62, gap3=.40, len3=(.45, .95), per=4.6, wmin=.032, rough=.17, len2=.66, dark=.52)
@prop
def tree_young(): tree('tree_young', 5, .04, YOUNG(), barkset('sakura_bark', val=1.1, sat=.6), .5, C=(0, 0, 2.7), Rc=(1.05, 1.0, 1.45), fork=1.3, limbs=11, elev=(28, 70), lead=.8, step=.2, gap2=.26, gap3=.22, len3=(.16, .34), per=1.7, wmin=.007, vs=.5, bsize=(256, 512))
@prop
def tree_blossom(): tree('tree_blossom', 12, .12, leaves.blossom('blossom', 5), barkset('sakura_bark', val=.75, sat=.6), .50, C=(0, 0, 3.2), Rc=(2.6, 2.45, 1.95), fork=1.15, limbs=7, elev=(26, 68), lead=.2, step=.28, gap2=.32, gap3=.20, len3=(.2, .42), per=2.4, tint=.05, dark=.5, wmin=.011, vs=.7, warm=(1.02, 1., 1.))
@prop
def tree_pine(): tree('tree_pine', 4, .21, leaves.tone(leaves.needles('pine', 4), 62, .62), barkset('pine_bark', val=.95, sat=.75), .80, C=(.7, .1, 7.3), Rc=(3.8, 3.5, 1.45), fork=5.7, limbs=14, elev=(12, 58), lead=.3, lean=(.7, .1), step=.4, gap2=.36, gap3=.25, up=.34, droop=-.1, flat=.6, bare=.36, low=6.6, per=2.4, shelf=.3, wmin=.018, dark=.36)
