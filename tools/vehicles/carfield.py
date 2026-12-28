"""Body surface field for cars: assembled from profile splines given in a spec dictionary."""
from vlib import *

class CarField(Field):
    def __init__(s, S):
        s.S = S; g = lambda k, kind='c': spl(S[k], kind)
        s.plan, s.low, s.up, s.yc, s.kc = g('plan', S.get('plan_kind', 'c')), g('low'), g('up'), g('crease_y'), g('crease_k', 'p')
        s.zf, s.zr, s.pf, s.pr = g('front'), g('rear'), *[spl(S[k] + [(-a, b) for a, b in S[k] if a > 0]) for k in ('front_plan', 'rear_plan')]
        s.top, s.crown, s.rt = g('top'), g('crown', 'p'), g('r_top', 'p')
        s.rf, s.rr = g('r_front', 'p'), g('r_rear', 'p')
        s.gs, s.gp, s.roof, s.kb = [None] * 4 if S.get('box') else [*([None, None] if S.get('mono') else [g('gside'), g('gplan')]), g('roof'), g('blend', 'p')]
        s.bot = g('bottom', 'p')
        if S.get('box'): s._faces(S); super().__init__(lambda x, y, z: s.body(x, y, z)); return
        (wy0, wz0), (wy1, wz1) = S['ws']; (by0, bz0), (by1, bz1) = S.get('bl') or ((1, -9), (2, -8))
        s.w0, s.wn = (wy0, wz0), nrm(V(wz0 - wz1, wy1 - wy0))      # (ny, nz) outward
        s.b0, s.bn = (by0, bz0), nrm(V(bz1 - bz0, -(by1 - by0)))
        s.wl = np.hypot(wy1 - wy0, wz1 - wz0); s.bl = np.hypot(by1 - by0, bz1 - bz0)
        s._faces(S)
        super().__init__(s.f)
    def _faces(s, S):
        s.fc = {sg: [(spl(L + [(-a, b) for a, b in L if a > 0]), k, w, x0, x1) for L, k, w, x0, x1 in S.get(n, ())] for sg, n in ((1, 'front_creases'), (-1, 'rear_creases'))}
    def W(s, z, y):
        S = s.S; t = y - s.yc(z); w = s.plan(z) + s.low(y) + s.up(t)
        e = S.get('crease_e', .006); k = s.kc(z)
        w = w - k * (np.sqrt(t * t + e * e) - e) * bump(t, S.get('crease_w', .11))
        # second, lower feature line above the sill, only between the wheels
        if 'sill_y' in S:
            ys = S['sill_y'][0] + S['sill_y'][1] * (z - S['zF']); t2 = y - ys
            win = sstep(S['zR'] + .30, S['zR'] + .62, z) * (1 - sstep(S['zF'] - .62, S['zF'] - .30, z))
            w = w - win * S['sill_k'] * (np.sqrt(t2 * t2 + 6e-5) - .0077) * bump(t2, .10)
        for zc in S.get('arches', (S['zF'], S['zR'])) if S['flare'] else ():
            rho = np.hypot(z - zc, y - S['wr'])
            w = w + S['flare'] * bump(np.maximum(rho - S['arch'] - .012, 0) , S.get('flare_w', .06)) * sstep(S['wr'] - .22, S['wr'] + .02, y)
        if 'haunch' in S:
            a, zc, wz, hgt = S['haunch']; w = w + a * bump(z - zc, wz) * bump(t + hgt, .16)
        return w
    def T(s, x, z):
        y = s.top(z) - s.crown(z) * np.abs(x / .8) ** 2.2
        for x0, x1, z0, z1, a, wd in s.S.get('ribs', ()):      # soft creases on the bonnet: x at z0 -> x at z1
            u = (z - z0) / (z1 - z0); xc = x0 + (x1 - x0) * u; win = sstep(-.05, .12, u) * (1 - sstep(.75, 1.05, u))
            y = y + a * win * (1 - np.sqrt(((np.abs(x) - xc) / wd) ** 2 + .02)) * (np.abs(np.abs(x) - xc) < wd * .99)
        return y
    def G(s, z, y): return s.W(z, y) if s.S.get('mono') else s.gs(y) + s.gp(z)
    def body(s, x, y, z):
        S = s.S; x = np.abs(x)
        side = (x - s.W(z, y)) * .97
        h = 2e-3
        def face(prof, plan, sg):
            zz = prof(y); sl = (prof(y + h) - zz) / h
            d = (sg * (z - zz) + plan(x) * (1 + 0 * y)) / np.sqrt(1 + sl * sl)
            for (ln, k, w, x0, x1) in s.fc[sg]:        # (line y(x), strength, width, fade in x)
                t = y - ln(x); d = d + k * (np.sqrt(t * t + 5e-5) - .007) * bump(t, w) * (1 - sstep(x0, x1, x))
            return d
        fr = face(s.zf, s.pf, 1); re = face(s.zr, s.pr, -1)
        b = rmax(side, fr, s.rf(y)); b = rmax(b, re, s.rr(y))
        tt = y - s.T(x, z); sl = (s.top(z + h) - s.top(z - h)) / (2 * h)
        b = rmax(b, tt / np.sqrt(1 + sl * sl), s.rt(z))
        return rmax(b, s.bot(z) - y, .025)
    def tops(s, x, y, z):
        """windscreen, roof and backlight without the sides"""
        S = s.S; ax = np.abs(x)
        dy, dz = y - s.w0[0], z - s.w0[1]; u = (-dz * s.wn[0] + dy * s.wn[1]) / s.wl       # 0..1 up the screen
        cw = S['ws_curve'][0] + (S['ws_curve'][1] - S['ws_curve'][0]) * np.clip(u, 0, 1)
        ws = dy * s.wn[0] + (dz + cw * ax ** 2.2) * s.wn[1] + S.get('ws_bulge', .014) * ((2 * np.clip(u, -.2, 1.2) - 1) ** 2 - 1)
        rf = y - s.roof(z) + S['roof_crown'] * (ax / .55) ** 2.2
        if not S.get('bl'): return smax(ws, rf, S.get('k_ws', .05))
        dy, dz = y - s.b0[0], z - s.b0[1]; u = (dz * s.bn[0] - dy * s.bn[1]) / s.bl
        cb = S['bl_curve'][0] + (S['bl_curve'][1] - S['bl_curve'][0]) * np.clip(u, 0, 1)
        bl = dy * s.bn[0] + (dz - cb * ax ** 2.2) * s.bn[1] + S.get('bl_bulge', .012) * ((2 * np.clip(u, -.2, 1.2) - 1) ** 2 - 1)
        rf = y - s.roof(z) + S['roof_crown'] * (ax / .55) ** 2.2
        return smax(smax(ws, rf, S.get('k_ws', .05)), bl, S.get('k_bl', .06))
    def green(s, x, y, z):
        g = (np.abs(x) - s.G(z, y)) * .92
        g = rmax(g, s.tops(x, y, z), s.S.get('r_cant', .075), 2.2)
        if s.S.get('mono'): return np.maximum(rmax(g, (s.zr(y) - z + s.pr(np.abs(x))), s.S['r_tail'], 2.2), s.S['g_floor'] - y)
        if 'g_in' in s.S:                       # keep the cabin volume just inside the tailgate
            zz = s.zr(y); g = rmax(g, (zz - z + s.pr(np.abs(x))) * .95 + s.S['g_in'], .05)
        g = np.maximum(g, s.S.get('g_floor', .80) - y)
        return np.maximum(g, s.S.get('g_rear', -2.12) - z)
    def f(s, x, y, z):
        return rmin(s.body(x, y, z), s.green(x, y, z), s.kb(z))
