# Builds the characters of Seoul and Bengaluru.   W=<work folder with npz/ and tex/> bl/bin/python make.py <out folder> <id> ...
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); np.seterr(all='ignore')
from kit import *
import faces as F, heads as H, body as B, wear as G
FACE = np.clip(F.poly([(512, 130), (400, 135), (352, 200), (330, 330), (318, 420), (350, 520), (512, 560)], 14), 0, 1) # the part of the head picture that comes from the mix; round it the skin of the hair's owner is recoloured
def hairpaint(a, o, m): # o: (lightness, (r, g, b) tint, contrast); m: where there is hair
    L = lum(a); q = L[(m > .7) & (L > .0002)]; mid = np.median(q) if len(q) > 50 else .02; k, tint, con = o; t = (L / mid) ** con; t = np.where(t > 1, 1 + 1.3 * (1 - np.exp(-(t - 1) * .55)), t); lo = .5 if k > .03 else .2; t = lo + (1 - lo) * t if lo > .3 else np.maximum(t, lo); return np.clip(t[..., None] * k * np.array(tint), 0, 1)
class Person:
    def __init__(s, o):
        s.o = o; s.lids = []; sex = s.sex = o['sex']; bn, qn = o['body'], o.get('hair', o['body']); b, q = load(bn), load(qn); s.bn, s.qn = bn, qn; a = F.hairy(qn); s.f = H.graft(b, q, sex, F.hairy(bn), a, o.get('hood', 0)) if o.get('graft', qn != bn) else b.take(b.part < 3)
        if qn == 'Female_Adult_12': u = s.f.uv.mean(1) * N; s.f = s.f.take(~((s.f.part == 1) & (u[:, 0] > 326) & (u[:, 0] < 420) & (N - u[:, 1] > 815) & (N - u[:, 1] < 910))) # no ring in the lip
        s.f = s.f.take(~np.isin(s.f.part, (3, 4, 6, 7)) if not o.get('extra') else s.f.part >= 0)
        s.over = draw(s.f, np.isin(s.f.part, (1, 5)), H.ring(sex, o.get('hood', 0))(s.f.co)[s.f.tri][..., None])[0][..., 0]; s.nk = draw(s.f, s.f.part == 5, np.ones(s.f.tri.shape + (1,)), pad=8)[2]; s.up = draw(s.f, s.f.part == 1, np.ones(s.f.tri.shape + (1,)), pad=3)[2]
        if o.get('hairscale'): hs = o['hairscale']; v = np.unique(s.f.tri[s.f.part == 2]); e_ = s.f.joint('LEye'); c0 = np.array([0, e_[1] + .02, e_[2] - .055]); far = np.linalg.norm(s.f.co[v] - c0, axis=1); s.f.co[v] = c0 + (s.f.co[v] - c0) * (np.minimum(far, .098 + (far - .098) * hs) / far)[:, None]
        if o.get('shape'): s.f = H.shaped(s.f, o['shape'], a)
        if o.get('bend'): s.f = H.bend(s.f, o['bend'])
        if o.get('cut'): m = s.f.co[s.f.tri].mean(1); s.f = s.f.take(~((s.f.part == 2) & np.any([(m[:, 0] > c[0]) & (m[:, 0] < c[1]) & (m[:, 1] > c[2]) & (m[:, 1] < c[3]) & (m[:, 2] > c[4]) for c in o['cut']], 0)))
        s.head(a); s.torso()
    def head(s, a):
        o = s.o; f = o['face']; m = F.mix(f); a = np.where(F.Y < 175, 1 - (1 - a) * step(100, 175, F.Y) ** .5, a) if o.get('part', 1) else a; ear = F.oval(284, 345, 36, 62, .2); a = a * (1 - ear) if (a * ear).sum() / ear.sum() < .5 else a; a = a * step(.12, .32, blur(a, 9)); a = a * (1 - sum((F.oval(*q, .2, False) for q in o.get('clean', ())), 0 * a).clip(0, 1)); col = np.array(f['colour'], float); sk, tone, good = F.skin(s.qn); own = sk * (col / F.cheek(sk)); own = own * np.clip(col / np.maximum(blur(own, 26), .01), .5, 2.2) ** .8; g = blur(FACE, 10)[..., None]; k = own / np.maximum(blur(own, 40), 1e-4); full = m * g + (m * .5 + own * .5) * (1 - g) # the ears and the neck keep the detail of the hair's owner
        s.k = col / F.throat(s.bn) * .92 * o.get('neck', 1); bk = F.neck(s.bn) * s.k; nb_ = (F.Y > 545) & (F.Y < 625) & (np.abs(F.X - 512) < 130); bk = bk * np.clip(np.median(full[nb_], 0) / np.maximum(np.median(bk[nb_], 0), 1e-3), .6, 1.6); w = blur(np.where(s.up | s.nk, step(.055, .004, s.over), 0), 5); w = np.maximum(w, s.nk & ~s.up)[..., None]; full = full * (1 - w) + bk * w; a = a * (1 - blur((s.nk & ~s.up).astype(float), 1.5))
        raw = pic(s.qn, 'head_color')[..., :3]; hp = hairpaint(raw, o['tint'], a) if o.get('tint') else raw; full = full * (1 - a[..., None]) + hp * a[..., None]
        isl = (F.Y > 590) & (F.X < 372) & ~s.nk & (a < .5); src = pic(f.get('iris', f.get('eyes', f['skin'])), 'head_color')[..., :3]; r = np.hypot(F.X - 269.6, F.Y - 954.8); src = src * (1 - (1 - f.get('dark', .55)) * step(20, 17, r)[..., None]); full[isl] = src[isl]; lo = (F.Y > 600) & (F.X >= 372) & (lum(raw) > .0005) & (a > .5) & ~s.nk; full[lo] = hp[lo]; s.hc = full; s.ha = a
        if o.get('scarf') is not None: # a head scarf that belongs to the head: everything on the picture that is not skin
            keep = 1 - F.pieces(s.qn, lum(raw), lum(raw) * 0, -1); L = lum(raw); s.hc = full * keep[..., None] + np.array(o['scarf']) * np.clip(L / np.median(L[(keep < .1) & (L > .05)]), .12, 1.6)[..., None] * (1 - keep[..., None])
        if o.get('face_paint'): s.hc = o['face_paint'](s, s.hc)
        n1 = pic(f['skin'], 'head_normal', N, True)[..., :3]; ag = f.get('age'); n1 = n1 if not ag else n1 * (1 - F.OLD()[..., None] * min(ag[1], 1)) + pic(ag[0], 'head_normal', N, True)[..., :3] * F.OLD()[..., None] * min(ag[1], 1); n2 = pic(s.qn, 'head_normal', N, True)[..., :3]; nb = pic(s.bn, 'head_normal', N, True)[..., :3]; c = (FACE * (1 - a))[..., None]; s.hn = n1 * c + n2 * (1 - c); s.hn = s.hn * (1 - w * (1 - a[..., None])) + nb * w * (1 - a[..., None]); s.hn[isl] = n1[isl]
        h = pic(s.qn, 'opacity_color', 512); s.card = None
        if h is not None and (s.f.part == 2).any(): h = h if h.shape[2] == 4 else np.dstack([h, np.ones(h.shape[:2])]); s.card = np.dstack([hairpaint(h[..., :3], (o['tint'][0] * o.get('card', 1.3),) + tuple(o['tint'][1:]), h[..., 3]) if o.get('tint') else h[..., :3] if o.get('scarf') is None else np.array(o['scarf']) * np.clip(lum(h[..., :3]) / np.median(lum(h[..., :3])[h[..., 3] > .6]), .3, 1.5)[..., None], h[..., 3]])
    def torso(s):
        s.st = G.Strip(s.o.get('strip', 384)); s.f.strip = (s.st.h, G.SW); s.bc, s.bnm, s.skin = s.source(s.bn, s.o.get('bare', ''), s.f)
        if s.o.get('make'): s.o['make'](s)
        s.f.strip = (s.st.h, G.SW); s.c = B.Chart(s.f); s.c4 = B.Chart(s.f, 4) if (s.f.part == 4).any() else None; s.skin4 = None
        if s.o.get('paint'): s.o['paint'](s)
    def source(s, name, bare='', f=None, colour=None): # body picture of a figure with its skin in this person's colour
        a = pic(name, 'body_color')[..., :3]; f = f or load(name); c = B.Chart(f); m = B.bare(a, c, bare); h = (m > .6) & (c.limb == B.HAND); ref = np.median(a[h], 0) if h.sum() > 400 else F.throat(name); k = np.array(colour or s.o['face']['colour'], float) / ref * .88 * s.o.get('neck', 1); return a * (1 - m[..., None]) + a * k * m[..., None], pic(name, 'body_normal', N, True)[..., :3], m
    def add(s, *q): [s.f.add(x) for x in q]
    def drop(s, m): s.f = s.f.take(~m); s.f.strip = (s.st.h, G.SW)
    def piece(s, name, choose, scale=1., bare=''): # part of another figure's clothes: choose(fig, middle of the triangles, limb)
        f = load(name); f = f.take(f.part == 0); m = choose(f, G.mid(f), G.limbs(f)); c, n, _ = s.source(name, bare); q = G.borrow(s.st, f.take(m), c, n, scale); q.rest = s.f.rest; return q
    def save(s, out, **k):
        E = 0
        if (s.f.part == 4).any(): E = min(s.st.h, int(np.ceil((s.st.y + s.st.row + 2) / 32)) * 32); m = s.f.part == 4; s.f.uv[m, :, 1] = 1 - (1 - s.f.uv[m, :, 1]) * s.st.h / E; s.lids = [{**l, 'uv': np.array([l['uv'][0], 1 - (1 - l['uv'][1]) * s.st.h / E])} for l in s.lids]; s.st.c = s.st.c[:E]; s.st.n = s.st.n[:E] # only as much of the strip as is used
        c = np.concatenate([s.bc, s.hc], 1); n = np.concatenate([s.bnm, s.hn], 1)
        if E: c = np.vstack([c, s.st.c]); n = np.vstack([n, s.st.n])
        hs = (n.shape[1] // 2, n.shape[0] // 2); return write(s.f, out, c, np.asarray(Image.fromarray((np.clip(n, 0, 1) * 255).astype('uint8')).resize(hs, Image.LANCZOS)) / 255., s.card, E, lids=s.lids, **k)

# ---- on the face picture
def strokes(seed, along=6, across=1.0, slant=0.): # fine hair, lying mostly downwards
    g = np.random.default_rng(seed).normal(0, 1, (N, N)); g = blur(g, across); k = max(1, int(along)); g = sum(np.roll(g, (i, int(round(i * slant))), (0, 1)) for i in range(-k, k + 1)) / (2 * k + 1) ** .5; return g / g.std()
MOUSTACHE = [(512, 381), (480, 382), (456, 396), (446, 410), (452, 420), (470, 410), (492, 404), (512, 406)]; CHIN = [(512, 444), (486, 446), (470, 462), (474, 486), (512, 500)]
JAW = [(512, 440), (478, 444), (452, 428), (440, 408), (400, 428), (352, 420), (318, 350), (300, 352), (306, 430), (340, 490), (420, 535), (512, 552)]
def beard(areas, col, k=1.0, soft=5, seed=1, along=5, thin=.28): # areas: soft outlines on the face; k: how full
    def g(P, a): m = np.clip(sum(F.poly(q, soft) for q in areas), 0, 1) * (1 - F.poly([(512, 398), (476, 408), (462, 415), (478, 430), (512, 440)], 3)); s = strokes(seed, along, .75); t = np.clip(m * (k + thin * s) * step(0, .35, m), 0, 1)[..., None]; return a * (1 - t) + np.array(col) * (1 + .4 * strokes(seed + 7, along, .75))[..., None].clip(.3, 2.4) * t
    return g
def bindi(col=(.16, .004, .008), r=5, y=262): return lambda P, a: B.over(a, step(r + 1.2, r - 1.2, np.hypot(F.X - 512, F.Y - y)), np.array(col))
def lips(col, k=.6): return lambda P, a: a * (1 - k * F.LIPS[..., None] * 0) + 0 if k == 0 else B.over(a, k * np.clip(blur(F.poly([(512, 402), (490, 398), (462, 414), (486, 430), (512, 434)], 3), 1.5), 0, 1), np.array(col) * (lum(a) / np.median(lum(a)[(np.abs(F.Y - 422) < 6) & (np.abs(F.X - 512) < 20)]))[..., None].clip(.3, 2))
def brows(k=1.): # stronger eyebrows: the hairs that are there get darker
    def g(P, a): L = lum(a); d = np.clip((1 - blur(L, 1.2) / np.maximum(blur(L, 22), 1e-4)) * 5 - .15, 0, 1) * np.clip(blur(F.BROWS, 4), 0, 1) * step(274, 264, F.Y); return a * (1 - np.clip(d * k, 0, .85))[..., None]
    return g
def greybrows(col=(.30, .29, .27), k=.8): # the eyebrows of an old man
    def g(P, a): L = lum(a); d = np.clip((1 - blur(L, 1.2) / np.maximum(blur(L, 24), 1e-4)) * 3.2 - .1, 0, 1) * np.clip(blur(F.BROWS, 4), 0, 1) * step(274, 264, F.Y); d = np.clip(d * k * (.7 + .5 * strokes(9, 60, .75)), 0, .95)[..., None]; return a * (1 - d) + np.array(col) * (.75 + .5 * strokes(12, 60, .75))[..., None].clip(.3, 1.6) * d
    return g
def liner(k=.5): return lambda P, a: a * (1 - k * np.clip(F.oval(441, 281, 40, 9, .5) * 1., 0, 1) * step(300, 285, F.Y))[..., None]
def freckles(k=.25, seed=3): return lambda P, a: a * (1 - k * (step(1.6, 2.4, blur(np.random.default_rng(seed).normal(0, 1, (N, N)), 2.2) * 7.) * FACE)[..., None] * np.array([.6, .9, 1.]))
def both_(*q): return lambda P, a: a if not q else both_(*q[1:])(P, q[0](P, a))
