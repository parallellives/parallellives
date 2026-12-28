"""Builds a passenger car from a spec dictionary: panels, glass, lamps, cabin, wheels, empties, lod."""
from carfield import *
import wheels, cabin

def edge_x(F, z, lim=.62):
    """x of the shoulder edge (where the top surface turns into the side) at station z"""
    x = np.linspace(.15, .97, 240); P = F.cast(np.stack([x, np.full(240, .1), np.full(240, z)], 1), [[0, 1, 0]], tmax=2.6)
    k = np.argmax(F.normal(P)[:, 1] < lim); return x[k]

def clay(S):
    F = CarField(S); m = Mesh(); W = Wrap(F, zf=S.get('wzf', 1.8), zr=S.get('wzr', -1.8))
    s = np.linspace(W.smin, W.smax, 420); q = np.linspace(.17, W.q0 + W.Rq * 1.45, 110)
    uv = np.stack(np.meshgrid(s, q, indexing='ij'), -1).reshape(-1, 2); P = W.lift(uv); N = F.normal(P)
    TT = np.array([(f[0], f[i], f[i+1]) for f in grid_faces(420, 110) for i in (1, 2)])
    n = np.cross(P[TT[:, 1]] - P[TT[:, 0]], P[TT[:, 2]] - P[TT[:, 0]]); fl = (n * N[TT[:, 0]]).sum(1) < 0; TT[fl] = TT[fl][:, ::-1]
    m.add('paint', P, N, TT); r = Mesh(); r.merge(m); r.merge(m, flipx=True)
    for zc in S.get('arches', (S['zF'], S['zR'])):
        for sg in (1, -1): lathe(r, 'tire', [(.11, 0), (.11, S['wr']), (-.11, S['wr']), (-.11, 0)], 32, at=(sg * S['track'], S['wr'], zc))
    return r

class Car:
    def __init__(s, S):
        s.S = S; s.F = CarField(S)
        s.W = Wrap(s.F, a=S.get('wa', .3), zf=S.get('wzf', S['zF'] + S['arch'] + .02), zr=S.get('wzr', S['zR'] - S['arch'] - .02), q0=S.get('q0', .55), Rc=S.get('wRc', .5), Rq=S.get('wRq', .6)); s.T = Top(s.F, S.get('top_y0', .2))

    # ---------------------------------------------------------------- artwork
    def poly(s, L, tol=.0008, ang=11, step=.01):
        q = simplify(s.W, s.W.curve(L, True, step), tol, ang, closed=True, maxlen=s.S.get('maxlen', .6)); return Polygon(q).buffer(0) if len(q) > 2 else Polygon()
    def line(s, L, tol=.0008, ang=11):
        return simplify(s.W, s.W.curve(L), tol, ang, maxlen=s.S.get('maxlen', .6))
    def division(s, tol, ang):
        """3D line that separates the top sheet from the side sheets, front centre to rear centre"""
        S = s.S
        if 'div_y' in S:                                                # box-shaped vehicles: a level line round the roof edge
            W, n = s.W, 60; u = np.concatenate([np.linspace(W.smax, W.zf, 160)[:-1], np.linspace(W.zf, W.zr, 60), np.linspace(W.zr, W.smin, 160)[1:]]); lo, hi = np.full(len(u), W.q0), np.full(len(u), W.q0 + W.Rq * 1.5)
            for _ in range(26): q = (lo + hi) / 2; up = W.lift(np.stack([u, q], 1))[:, 1] > S['div_y']; hi = np.where(up, q, hi); lo = np.where(up, lo, q)
            P = W.lift(np.stack([u, (lo + hi) / 2], 1)); P[0, 0] = P[-1, 0] = 0
            P = s.T.lift(simplify(s.T, P[:, [0, 2]], tol, ang, maxlen=S.get('maxlen', .6))); P[0, 0] = P[-1, 0] = 0
            return P
        hood, deck = [[p if not isinstance(p[0], str) else (*s.surf(*p[:3])[0][[0, 2]], *p[3:]) for p in S[k]] for k in ('hood_edge', 'deck_edge')]
        A = cr(hood, .01)                                               # (x, z): front centre -> fender -> screen base
        z0, z1 = A[-1][1], deck[0][1]; zz = np.linspace(z0, z1, 120)[1:-1]; off = spl(S['ditch'], 'p')
        G = np.array([edge_x(s.F, z, S.get('ditch_lim', .62)) for z in zz])
        G = np.convolve(np.pad(G, 4, 'edge'), np.ones(9) / 9, 'valid')
        M = np.stack([G - off(zz), zz], 1); B = cr(deck, .01)
        w = np.clip(np.arange(len(M)) / 7, 0, 1)[:, None]; M[:, 0] = (A[-1][0] * (1 - w) + M[:, :1] * w)[:, 0]
        w = np.clip(np.arange(len(M))[::-1] / 7, 0, 1); M[:, 0] = B[0][0] * (1 - w) + M[:, 0] * w
        uv = simplify(s.T, np.vstack([A, M, B]), tol, ang, maxlen=S.get('maxlen', .6)); P = s.T.lift(uv); P[0, 0] = P[-1, 0] = 0
        return P
    def bottom(s, tol, ang):
        W, F = s.W, s.F; u = np.linspace(W.smin, W.smax, 300); P = W.lift(np.stack([u, np.full(300, .30)], 1))
        q = F.bot(P[:, 2]) + .012
        return simplify(W, np.stack([u, q], 1), tol, ang, maxlen=s.S.get('maxlen', .7))

    def bar(s, m, uv, clip, mat, hw, d2, dep):
        """slat inside a recess: follows the skin at depth d2, runs back to the floor of the recess"""
        for l in lines_of(LineString(uv).intersection(clip.buffer(.001))):
            if len(l) < 2: continue
            P = s.W.lift(l); N = s.F.normal(P); t = nrm(np.gradient(P, axis=0)); up = np.cross(N, t); up *= np.sign(up[0][1])
            P[np.abs(P[:, 0]) < 1e-5, 0] = 0
            S2 = np.stack([P - up * hw - N * dep, P - up * hw - N * d2, P + up * hw - N * d2, P + up * hw - N * dep], 1); F = grid_faces(len(P), 4); q = S2.reshape(-1, 3)[list(F[1][:3])]
            if np.cross(q[1] - q[0], q[2] - q[0]) @ N[0] < 0: F = [f[::-1] for f in F]
            m.soup(mat, S2.reshape(-1, 3), F, 25)

    def rows(s, ctol, lod=False):
        """feature-line rows: polylines that follow the crease, the sill line and the shoulder, so long thin
        triangles run along the car and the reflections stay clean"""
        S, W, F = s.S, s.W, s.F; o = []
        def add(yf, a, b):
            z = np.linspace(a, b, 160); y = yf(z); P = F.cast(np.stack([0 * z, y, z], 1), [[1, 0, 0]]); o.append(simplify(W, W.inv(P), ctol * 1.4, 16, maxlen=.6))
        lo, hi = W.zr - .12, W.zf + .10; r0, r1 = S.get('row_z', (lo, hi))
        if lod:
            for d in (-.05, .02): add(lambda z: F.yc(z) + d, r0, r1)
            return o
        for d in S.get('crease_rows', (-.09, -.035, -.011, .011, .050)): add(lambda z: F.yc(z) + d, r0, r1)
        if 'sill_y' in S:
            for d in (-.075, -.014, .014, .075): add(lambda z: S['sill_y'][0] + S['sill_y'][1] * (z - S['zF']) + d, S['zR'] + S['arch'] + .03, S['zF'] - S['arch'] - .03)
        Du = W.inv(s.D3); fz = (s.D3[:, 2] > S.get('roll_z', .9)) & (s.D3[:, 2] < W.zf + .15)
        for d in (.020, .050) if fz.sum() > 2 else (): o.append(simplify(W, Du[fz] - V(0, d), ctol, 20))
        for zc in S.get('arches', (S['zF'], S['zR'])):                                  # ring round the wheel arch flare
            r = S['arch'] + (S.get('arch_clad', 0) + .030 if 'arch_clad' in S else .040); a = np.radians(np.linspace(-14 if 'arch_clad' not in S else 0, 194 if 'arch_clad' not in S else 180, 60)); y = S['wr'] + r * np.sin(a)
            P = F.cast(np.stack([0 * a, y, zc + r * np.cos(a)], 1), [[1, 0, 0]]); o.append(simplify(W, W.inv(P), ctol * 1.2, 20))
        for sg, view in ((1, 'f'), (-1, 'r')):
            for ln, k, w, x0, x1 in F.fc[sg]:
                for d in (-.045, -.013, .013, .045): o.append(s.line([(view, x, float(ln(x)) + d) for x in np.linspace(0, x1 - .03, 9)], ctol, 24))
        return o + [s.line(l, ctol, 20) for l in s.S['art'].get('soft', [])]

    def sheets(s, m, lod=False, side=1):
        """outer skin of the +X half. side=-1 builds the parts that only exist on the car's right"""
        S, W, F = s.S, s.W, s.F; A = S['art']
        ctol, cang = S.get('lod_curve', (.020, 58)) if lod else (S.get('ctol', .0028) * S.get('_k', 1), S.get('cang', 30) * S.get('_k', 1))
        D3 = s.division(ctol, cang); Bt = s.bottom(ctol, cang); Duv = W.inv(D3); s.D3 = D3; s.div = D3[:, 2] >= S.get('div_z', -9)
        Duv[0, 0], Duv[-1, 0] = W.smax, W.smin; Bt[0, 0], Bt[-1, 0] = W.smin, W.smax
        def mid(u, q0, q1): return simplify(W, np.stack([np.full(120, u), np.linspace(q0, q1, 120)], 1), ctol * .8, cang * .8, maxlen=.5)[1:-1]
        out = Polygon(np.vstack([Bt, mid(W.smax, Bt[-1, 1], Duv[0, 1]), Duv, mid(W.smin, Duv[-1, 1], Bt[0, 1])])).buffer(0)
        R = []; P = lambda k: s.poly(A[k], ctol, cang)
        add = lambda *a, **k: R.append(Region(*a, **k))
        gap = S.get('gap', .0026)
        if not lod or S.get('stripe_lod'):
            for k, mat in S.get('stripes', ()): add(P(k), mat, 0)
        if not lod:
            nets = [s.line(l, ctol, cang) for l in A['seams'] + (A.get('seams_R', []) if side < 0 else A.get('seams_L', []))]
            nr = A.get('rolled', 3); hood = s.div & (D3[:, 2] > S.get('roll_z', .9))
            add(unary_union([seam(l, gap) for l in nets[nr:]] + [seam(Duv[s.div], gap)]), 'trim', 0, groove=True, roll=False)
            add(unary_union([seam(l, gap) for l in nets[:nr]] + [seam(Duv[hood], gap)]), 'trim', 0, groove=True)
            for k, l in (('fuel', A.get('fuel')),):
                if l and side == A.get('fuel_side', -1): g = s.poly(l, ctol, cang).buffer(-.004, join_style='mitre', mitre_limit=1.6).buffer(.004, join_style='mitre', mitre_limit=1.6); add(g.buffer(gap * .8, join_style='mitre', mitre_limit=1.6).difference(g.buffer(-gap * .8, join_style='mitre', mitre_limit=1.6)), 'trim', 0, groove=True)
            if 'handles' in A:
                for z, y in A['handles']:
                    add(s.poly([('s', z + .075, y + .026), ('s', z - .075, y + .026), ('s', z - .100, y), ('s', z - .075, y - .028), ('s', z + .075, y - .028), ('s', z + .100, y)], .003, 40), 'paint', .016, 'paint', roll=False)
        for k, mat, dep in S.get('claddings', ()): add(unary_union([P(k)] + [translate(P(k), 0, -d) for d in (.02, .04, .06, .08, .10)]), mat, 0 if lod else dep, mat, roll=False)
        # wheel openings
        for zc in S.get('arches', (S['zF'], S['zR'])):
            a = np.radians(np.linspace(-60, 240, 200)); r = S['arch']; q = W.q0
            pts = np.array([(zc + r * math.cos(t), S['wr'] + r * math.sin(t)) for t in a]); P3 = F.cast(np.stack([np.zeros(200), pts[:, 1], pts[:, 0]], 1), [[1, 0, 0]])
            uv = simplify(W, W.inv(P3), .012 if lod else .0016, 60 if lod else 14); g = Polygon(uv)
            if 'arch_clad' in S and not lod: add(g.buffer(S['arch_clad'], join_style='round', quad_segs=8).simplify(.0025), 'trim', -.006, 'trim', roll=False)
            elif 'arch_clad' in S: add(g.buffer(S['arch_clad'] * .9).simplify(.012), 'trim', 0)
            if lod: add(g, 'trim', 0)
            else: add(g, None, .055, 'trim' if 'arch_clad' in S else 'paint', along='ray', tag='arch')
        # side glass: black band with panes, split by pillars
        s.panes = []; dlo = Polygon()
        bands = A.get('bands_R' if side < 0 and 'bands_R' in A else 'bands') or [(A['dlo'], A['pillars'], A.get('seal', .013))]
        for bl_, pil, seal in bands:
            d = s.poly(bl_, ctol, cang); add(d, 'trim', 0); dlo = dlo.union(d)
            if lod: gl = d.buffer(-seal).simplify(.02); pil = [q for q in pil if q[1] >= S.get('lod_pillar', .03)]
            else: gl = d.buffer(-seal, join_style='round', quad_segs=2)
            for l, w in pil: gl = gl.difference(seam(s.line(l, ctol, cang), w))
            s.panes += [(g if lod else g.buffer(-.012, join_style='mitre').buffer(.012, join_style='round', quad_segs=1)) for g in (gl.geoms if hasattr(gl, 'geoms') else [gl]) if g.area > .004]
        if 'belt' in A and not lod: add(s.poly(A['belt'], ctol, cang), A.get('belt_mat', 'trim'), -.004, A.get('belt_mat', 'trim'))
        for p in s.panes: add(p, 'glass', 0, roll=False)
        s.holes = []
        for z0, z1, y0, y1 in (S.get('doors_R', ()) if side < 0 else S.get('doors_L', ())):         # passenger doors
            g = s.poly([('s', z0, y0, 'c'), ('s', z1, y0, 'c'), ('s', z1, y1, 'c'), ('s', z0, y1, 'c')], ctol, 40)
            if lod: add(g, 'trim', 0); add(g.buffer(-.09, join_style='mitre'), 'glass', 0, roll=False); continue
            add(g, None, .030, 'trim'); s.holes.append(g)
        # front and rear faces
        s.lamps = []
        for it in A['face']:
            kind, L = it[0], it[1]; g = s.poly(L, ctol, cang)
            if kind.endswith('_R'):
                if side > 0: continue
                kind = kind[:-2]
            if kind == 'intake':
                if lod and it[2] < .04: continue
                dep = it[2]; add(g, 'trim', dep if not lod else 0, 'trim')
                if not lod:
                    for mat, hw, d2, pts in it[3]: s.bar(m, s.line(pts, .004, 40), g, mat, hw, d2, dep)
            elif kind == 'head':
                if lod: add(g, 'light_head', 0); continue
                add(g, 'trim', it[2], 'trim'); gi = g.buffer(-.005); s.lamps.append(g)
                for mat, d2, gg in it[3]: add(s.poly(gg, ctol, 18).intersection(gi), mat, d2, 'trim' if mat != 'chrome' else 'chrome', roll=False)
            elif kind == 'tail':
                if not lod: add(g, 'trim', .004, 'trim')
                add(g.buffer(-.009, join_style='mitre') if not lod else g, 'light_tail', 0 if lod else .001, 'light_tail', roll=False)
                if not lod:
                    for mat, d2, gg in it[2]: add(s.poly(gg, ctol, 18).intersection(g.buffer(-.014)), mat, d2, mat if d2 < 0 else 'trim', roll=False)
            elif kind == 'hole':
                if not lod: g = unary_union([g, translate(g, 0, -.03), translate(g, 0, -.06)])       # open at the bottom
                add(g, 'trim' if lod else None, 0 if lod else it[2], 'trim')
            elif kind == 'patch':
                if lod and (len(it) > 4 or it[2] == 'paint'): continue
                if len(it) > 4: g = unary_union([g, translate(g, 0, -.010), translate(g, 0, -.020)])      # runs out over the lower edge
                add(g, it[2], 0 if lod else it[3], it[2], roll=len(it) < 5)
        # B pillar etc. are part of dlo. go
        kw = dict(tol=S.get('lod_tol', .022), angtol=48, minedge=S.get('lod_min', .24), seed=.9, rollw=0, clean=.012, cleanang=50, cleanlen=S.get('maxlen', .7)) if lod else dict(cleanlen=S.get('maxlen', .7), tol=S.get('tol', .0042) * S.get('_k', 1), angtol=S.get('angtol', 22) * S.get('_k', 1), minedge=.06 * S.get('_k', 1), seed=.32)
        soft = s.rows(ctol, lod)
        s.info = trimmed(m, W, out, R, soft=soft, sym=sbox(W.smin - 1, 0, W.smin + .06, 3).union(sbox(W.smax - .06, 0, W.smax + 1, 3)), focus=() if lod else S.get('focus', [(sbox(W.zf + .08, .2, W.zf + .7, .72), 1.6), (sbox(W.zr - .75, .3, W.zr - .05, .95), 1.6)]), **kw)
        if not lod:
            for g in s.lamps: trimmed(m, W, g, [], base='glass', base_depth=.0012, tol=.003, angtol=16, seed=.2, minedge=.05)
        # ---- top sheet
        T = s.T; duv = D3[:, [0, 2]]; tz = np.linspace(duv[-1][1], duv[0][1], 400); tm = simplify(T, np.stack([0 * tz, tz], 1), ctol * .7, cang * .55, maxlen=S.get('maxlen', .45))[1:-1]; tout = Polygon(np.vstack([duv, tm])).buffer(0)
        R = []; Tp = lambda L, t=ctol, a=cang: Polygon(simplify(T, cr(L, .01, True), t, a, closed=True)).buffer(0)
        add = lambda *a, **k: R.append(Region(*a, **k))
        if not lod:
            nt = [seam(duv[s.div], gap)] + [seam(simplify(T, cr(l, .01), ctol, cang), gap) for l in A.get('top_seams', [])]; add(unary_union(nt), 'trim', 0, groove=True, roll=False)
            add(seam(duv[hood], gap), 'trim', 0, groove=True)
        inner = lambda d: tout.buffer(-d, join_style='mitre').union(sbox(0, -9, .05, 9).intersection(tout)) if d else tout
        xs = np.linspace(0, .9, 60)
        def station(kind, u):      # line across the car at fraction u up the screen, as (x, z)
            (y0, z0), (y1, z1) = S[kind]; c = S[kind + '_curve']; cc = c[0] + (c[1] - c[0]) * np.clip(u, 0, 1); sg = 1 if kind == 'ws' else -1
            return np.stack([xs, z0 + (z1 - z0) * u - sg * cc * xs ** 2.2], 1)
        def band(kind, u0, u1): return Polygon(np.vstack([simplify(T, station(kind, u0), ctol, cang), simplify(T, station(kind, u1), ctol, cang)[::-1]])).buffer(0)
        if S.get('box'):
            trimmed(m, T, tout, R, sym=sbox(-1, -99, .06, 99), soft=[] if lod else [simplify(T, cr(l, .01), ctol, 20, maxlen=9) for l in S.get('top_rows', [])], **kw); s.dlo, s.outline, s.tout = dlo, out, tout; return
        c0, c1 = S['cowl']                                         # z extents of the cowl in front of the screen
        cow = Polygon(np.vstack([np.stack([xs, c0 - c1 * xs ** 2.2], 1), station('ws', S.get('ws_lo', .03) + .02)[::-1]])).buffer(0)
        cow = cow.simplify(.004 if lod else .0015)
        if not lod: add(cow.intersection(inner(.010)), 'trim', .012, 'trim')
        wl, wh = S.get('ws_lo', .03), S.get('ws_hi', .985); bl, bh = S.get('bl_lo', .03), S.get('bl_hi', .96)
        add(band('ws', wl, wh).intersection(inner(0 if lod else .006)), 'trim', 0)
        s.wsg = band('ws', wl + .045, wh - .035).intersection(inner(.02 if lod else .030)); add(s.wsg, 'glass', 0, roll=False)
        s.blg = None
        if S.get('bl'): add(band('bl', bl, bh).intersection(inner(0 if lod else .006)), 'trim', 0)
        if S.get('bl'): s.blg = band('bl', bl + .05, bh - .05).intersection(inner(.02 if lod else .034)); add(s.blg, 'glass', 0, roll=False)
        for it in A.get('top_patches', ()):
            if lod and it[3:]: continue
            add(Tp(it[0]).intersection(inner(.008)), it[1], 0 if lod else it[2], it[1])
        if not lod: kw['tol'] = S.get('top_tol', .0022)
        trimmed(m, T, tout, R, sym=sbox(-1, -9, .06, 9), soft=[] if lod else [simplify(T, cr(l, .01), ctol, 20, maxlen=S.get('maxlen', .6)) for l in S.get('top_rows', [])], **kw)
        s.dlo, s.outline, s.tout = dlo, out, tout

    def shell(s, m):
        """inner lining, so the cabin is closed when seen through the glass"""
        S, W, T = s.S, s.W, s.T; z0, z1 = S['cab']; k = dict(tol=.024, angtol=48, minedge=.24, seed=.8, clean=.006, cleanang=45, rollw=0, invert=True, base='interior', base_wall=None)
        lim = sbox(z1, .30, z0, 9); g = s.outline.intersection(lim)
        d = lambda P: np.interp(P[:, 1], [.3, S['belt0'] - .10, S['belt0'], 2], [.10, .085, .035, .035])
        g = Polygon(simplify(W, np.array(g.exterior.coords)[:-1], .008, 30, closed=True)).buffer(0)
        trimmed(m, W, g, [Region(p.simplify(.004), None, .010, 'interior', roll=False) for p in s.panes], base_depth=d, **k)
        g = s.tout.intersection(sbox(0, S['parcel'][0], 1, z0 - .02)); g = Polygon(simplify(T, np.array(g.exterior.coords)[:-1], .008, 30, closed=True)).buffer(0)
        trimmed(m, T, g, [Region(p.simplify(.004), None, .006, 'interior', roll=False) for p in (s.wsg, s.blg) if p is not None], base_depth=.034, **k)

    def under(s, m, lod=False):
        S, F = s.S, s.F; y = S.get('floor_y', .20); zz = np.linspace(S['front_z'] - .035, S['rear_z'] + .035, 70)
        yf = lambda z: np.maximum(y, F.bot(z) + .035)
        x = np.linspace(0, S.get('half', 1), 200); pts = []
        for z in zz:
            f = F(np.stack([x, np.full(200, yf(z)), np.full(200, z)], 1)); k = np.argmax(f > 0)
            if f[0] < 0: pts.append((x[k] - .010, z))
        g = Polygon([(0, pts[0][1])] + pts + [(0, pts[-1][1])]).buffer(0).simplify(.03 if lod else .006).buffer(0)
        xi = S['track'] - S['tw'] / 2 - .055; r = S['arch'] + .014
        for zc in S.get('arches', (S['zF'], S['zR'])): g = g.difference(sbox(xi, zc - math.sqrt(r*r - (S['wr']-y)**2), 2, zc + math.sqrt(r*r - (S['wr']-y)**2)))
        if lod: g = g.simplify(.02)
        cuts = [9, -9] if lod else [9] + S.get('under_cuts', [-1.86, -2.1]) + [-9]
        for a, b in zip(cuts, cuts[1:]):
            q = g.intersection(sbox(-1, b, 2, a))
            for q in (q.geoms if hasattr(q, 'geoms') else [q]):
                if q.area > 1e-4: flat_poly(m, 'trim', q, lambda uv: np.stack([uv[:, 0], yf(uv[:, 1]) if not lod else np.full(len(uv), y + .03), uv[:, 1]], 1), (0, -1, 0))
        if lod: return
        for zc in S.get('arches', (S['zF'], S['zR'])):                                    # wheel tubs
            n = 11; a0 = math.degrees(math.asin((y - S['wr']) / r)); a = np.radians(np.linspace(a0, 180 - a0, n + 1))
            xo = float(F.W(np.array([zc]), np.array([S['wr'] + S['arch']]))[0]) - .042; P, N, Tt = [], [], []
            for t in a:
                for xx in (xo, xi): P.append((xx, S['wr'] + r * math.sin(t), zc + r * math.cos(t))); N.append((0, -math.sin(t), -math.cos(t)))
            for i in range(n): q = (2*i, 2*i+1, 2*i+3, 2*i+2); Tt += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
            P = np.array(P); Tt = np.array(Tt); fn = np.cross(P[Tt[0][1]] - P[Tt[0][0]], P[Tt[0][2]] - P[Tt[0][0]])
            if fn @ np.array(N[0]) < 0: Tt = Tt[:, ::-1]
            m.add('trim', P, N, Tt)
            ring = [(xi, S['wr'] + r * math.sin(t), zc + r * math.cos(t)) for t in a]
            m.add('trim', ring, [(1, 0, 0)] * len(ring), [(0, i, i + 1) for i in range(1, len(ring) - 1)])
            m.parts['trim'][-1] = _face(m.parts['trim'][-1])

    def section(s, z, d, y0, y1, n=9):
        """cross-section polygon of the body at z, d metres inside the skin"""
        yy = np.linspace(y0, y1, n); P = s.F.cast(np.stack([0 * yy, yy, 0 * yy + z], 1), [[1, 0, 0]]); x = P[:, 0] - d
        return [(a, b, z) for a, b in zip(x, yy)] + [(-a, b, z) for a, b in zip(x[::-1], yy[::-1])]

    # ---------------------------------------------------------------- bolt-on parts (+X side)
    def surf(s, view, a, b, d=0):
        """point and normal on the surface, lifted d metres off it"""
        O, D = {'s': ((0, b, a), (1, 0, 0)), 'f': ((a, b, s.W.zf * .8), (0, 0, 1)), 'r': ((a, b, s.W.zr * .8), (0, 0, -1)), 't': ((a, s.T.y0, b), (0, 1, 0))}[view]
        P = s.F.cast([O], [D]); N = s.F.normal(P); return P[0] + N[0] * d, N[0]
    def handle(s, m, z, y):
        secs = []
        for u in (-1, -.8, 0, .8, 1):
            P, N = s.surf('s', z + .098 * u, y + .004); h = .0125 - .003 * abs(u) ** 3; lift = .021 * (1 - abs(u) ** 5 * .85); t = .0065
            secs.append([P + N * (lift + b) + V(0, a, 0) for a, b in ((-h, -t), (-h * .9, t * .4), (-h*.4, t), (h * .4, t), (h * .9, t * .4), (h, -t))])
        loft(m, s.S['art'].get('handle_mat', 'paint'), secs, 50)
    def parts(s, m):
        S, A = s.S, s.S['art']
        for z, y in A.get('handles', ()): s.handle(m, z, y)
        for x, y, r, mat, ring in A.get('projectors', ()):
            P, N = s.surf('f', x, y, -A.get('proj_depth', .030)); at = P
            lathe(m, ring, [(-.012, r * .56), (.004, r * 1.05), (-.03, r * 1.22)], 8, 40, axis='z', at=at)
            lathe(m, mat, [(.002, 0), (-.010, r * .60)], 8, 70, axis='z', at=at)
        if 'mirror' in A: s.mirror(m, *A['mirror'])
        if 'exhaust' in A:
            x, y, r, w = A['exhaust']; z = s.surf('r', x, max(y, S['bottom'][0][1] + .03))[0][2]
            ring = lambda k, zz: [(x + px, y + py, zz) for px, py in rrect(w * k, 2 * r * k, r * k * .98, S.get('ex_n', 1))]
            S2 = np.array([ring(.86, z + .10), ring(.88, z - .012), ring(1, z - .015), ring(1, z + .10)]).reshape(-1, 3); nv = len(S2) // 4
            F = grid_faces(4, nv, closev=True); q = S2[list(F[2 * nv][:3])]
            if np.cross(q[1] - q[0], q[2] - q[0]) @ (q[0] - V(x, y, q[0][2])) < 0: F = [f[::-1] for f in F]
            m.soup('chrome', S2, F, 40); box(m, 'trim', (x, y, z + .095), (w * .9, r * 1.8, .004), faces=('-z',))
    def mirror(s, m, x, y, z, w=.215, h=.150, d=.115):
        """door mirror: egg shaped shell, dark base and arm, glass, side repeater"""
        n = 10; secs = []                                      # sections from the back edge (glass side) forward
        for u, k, dy in ((0, .97, 0), (.10, 1.0, 0), (.42, .97, .002), (.74, .78, .004), (.95, .42, .006)):
            r = []
            for i in range(n):
                a = 2 * math.pi * i / n; c, q = math.cos(a), math.sin(a); e = 2 / 2.9
                px = np.sign(c) * abs(c) ** e * w / 2 * k; py = np.sign(q) * abs(q) ** e * h / 2 * k * (1 - .16 * px / w)
                r.append((x + px - .018 * u, y + py + dy, z + d * u - .10 * (px / w + .5) * .32))
            secs.append(r)
        S2 = np.array(secs); P = S2.reshape(-1, 3); F = grid_faces(len(secs), n, closev=True); q = P[list(F[n][:3])]
        if np.cross(q[1] - q[0], q[2] - q[0]) @ (q[0] - V(x, y, z)) < 0: F = [f[::-1] for f in F]
        Fp = [f for f in F if np.mean([P[i][1] for i in f]) > y - h * .30]; Ft = [f for f in F if f not in Fp]
        m.soup('paint', P, Fp + [tuple(range((len(secs)-1)*n, len(secs)*n))], 60); m.soup('trim', P, Ft, 60)
        back = S2[0]; ctr = back.mean(0); ins = ctr + (back - ctr) * .90 + V(0, 0, .008); gl = ctr + (back - ctr) * .90 + V(0, 0, .006)
        def face(mat, A, B=None):
            if B is None: PP, FF = A, [tuple(range(n))]
            else: PP = np.vstack([A, B]); FF = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            t = [PP[k] for k in FF[0][:3]]
            if np.cross(t[1] - t[0], t[2] - t[0])[2] > 0: FF = [f[::-1] for f in FF]
            m.soup(mat, PP, FF, 30)
        face('trim', back, ins); face('chrome', gl)
        # repeater strip on the leading face
        st = []
        for k in range(1, 4):
            p0 = S2[k][0]; st += [p0 + (S2[k][1] - p0) * .34 + V(.0016, 0, .0012), p0 + (S2[k][n-1] - p0) * .02 + V(.0016, 0, .0012)]
        st = np.array(st); FF = [(2*k, 2*k+1, 2*k+3, 2*k+2) for k in range(2)]; q = st[list(FF[0][:3])]
        if np.cross(q[1] - q[0], q[2] - q[0])[0] < 0: FF = [f[::-1] for f in FF]
        m.soup('light_ind', st, FF, 70)
        # arm to the door
        xb = float(s.F.cast([[0, y - h * .42, z + .02]], [[1, 0, 0]])[0][0])
        tube(m, 'trim', [(xb - .03, y - h * .56, z + .055), ((x - w * .42 + xb) / 2 + .01, y - h * .47, z + .05), (x - w * .16, y - h * .36, z + .045)], [.036, .026, .028], 6)

def _face(p):
    P, N, T, uv = p; f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); fl = (f * N[T[:, 0]]).sum(1) < 0; T = T.copy(); T[fl] = T[fl][:, ::-1]; return (P, N, T, uv)

def plate(m, c, n, w=.46, h=.115, R=None):
    """number plate with uv 0..1, centre c, facing n"""
    n = nrm(np.asarray(n, float)); u = nrm(np.cross((0, 1, 0), n)); v = np.cross(n, u); c = np.asarray(c, float)
    box(m, 'trim', c - n * .004, (w + .02, h + .02, .008), R=np.stack([u, v, n], 1))
    P = [c + n * .002 + u * a * w / 2 + v * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.add('plate', P, [n] * 4, [(0, 1, 2), (0, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])

def build(S, fn, extra=None):
    import time; t0 = time.time(); C = Car(S)
    for it in range(4):                       # loosen the tolerances until the body fits its budget
        body = Mesh(); rest = Mesh(); sides = {}
        for sd in (1, -1):
            h = Mesh(); C.sheets(h, side=sd); q = {'skin': Mesh().merge(h)}; n = Mesh(); C.shell(n); q['lining'] = n; h.merge(n); n = Mesh(); C.under(n); C.parts(n); q['rest'] = n; h.merge(n); body.merge(h, flipx=sd < 0); sides[sd] = q
        S['cabin'](C, rest, S)
        if extra: extra(C, rest, S)
        body.merge(rest)
        if body.tris() <= S.get('budget', 11990): break
        S['_k'] = S.get('_k', 1) * (1 + 1.6 * (body.tris() / S.get('budget', 11990) - 1) + .02)
    for it in range(9):
        lod = Mesh(); h = Mesh(); C.sheets(h, lod=True); C.under(h, lod=True); lod.merge(h); lod.merge(h, flipx=True)
        S['cabin_lod'](C, lod, S)
        wl = wheels.wheel_lod(S['wr'], S['tw'], S['rim_r'])
        for zc in S.get('arches', (S['zF'], S['zR'])):
            for sg in (1, -1): lod.merge(wl, flipx=sg < 0, at=(sg * (S['track'] + S.get('lod_out', .034)), S['wr'], zc))
        if extra: extra(C, lod, S, lod=True)
        if lod.tris() <= 1195: break
        c = S.get('lod_curve', (.020, 58)); S['lod_curve'] = (c[0] * 1.2, min(c[1] * 1.06, 80)); S['lod_tol'] = S.get('lod_tol', .022) * 1.25; S['lod_min'] = S.get('lod_min', .24) * 1.12
    plate_tex(); sc = Scene(); sc.mesh('body', body); sc.mesh('lod1', lod)
    w = wheels.wheel(S['wr'], S['tw'], S['rim_r'], S['wheel_style']); wr = Mesh().merge(w, flipx=True); d = {}
    for nm, sg, zc in (('wheel_FL', 1, S['zF']), ('wheel_FR', -1, S['zF']), ('wheel_RL', 1, S['zR']), ('wheel_RR', -1, S['zR'])):
        o = sc.mesh(nm, w if sg > 0 else wr, at=(sg * S['track'], S['wr'], zc), data=d.get(sg)); d[sg] = o.data
    for k, p in S['empties'].items(): sc.empty(k, p)
    if 'door' in S:                          # front doors that open: the body without them, and the two doors on their hinges
        import doors; doors.add(sc, C, S, sides, rest)
    print('k', round(S.get('_k', 1), 3), {k: body.tris(k) for k in body.parts}, 'lod', {k: lod.tris(k) for k in lod.parts}, round(time.time() - t0, 1), 's')
    p = sc.export(fn)
    if 'door' in S: import doors; doors.share(p)
    return p
