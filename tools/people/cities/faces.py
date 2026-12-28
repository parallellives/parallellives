# Faces: pictures of skin without hair, mixed from several people, so that nobody looks like the figure they were made from.
import numpy as np, os, functools
from PIL import Image, ImageDraw
from kit import *
X, Y = np.meshgrid((np.arange(N) + .5), (np.arange(N) + .5))
def poly(pts, r=8, mirror=True): # soft area from corner points (pixels of the 1024 picture)
    im = Image.new('L', (N, N), 0); d = ImageDraw.Draw(im); d.polygon([tuple(p) for p in pts], fill=255)
    if mirror: d.polygon([(1024 - x, y) for x, y in pts], fill=255)
    return np.clip(blur(np.asarray(im) / 255., r), 0, 1)
def oval(cx, cy, rx, ry, soft=.5, mirror=True):
    f = lambda x0: step(1 + soft, 1 - soft, np.hypot((X - x0) / rx, (Y - cy) / ry)); return np.maximum(f(cx), f(1024 - cx)) if mirror else f(cx)
# the head of the picture without mouth, eyes and loose things below
SHELL = lambda: ((Y < 545) | (np.abs(X - 512) < 330) & (Y < 700)).astype(float)
EYES = oval(441, 288, 62, 30, .25); BROWS = oval(437, 254, 78, 26, .3); NOSE = oval(512, 340, 62, 52, .3, False); LIPS = oval(512, 415, 72, 34, .25, False)
SAFE = [(384, 236), (512, 226), (512, 560), (400, 560), (330, 480), (300, 420), (330, 330), (380, 300)] # half of the area that never has hair on it
# name: how the picture of this person is to be read. safe: own half outline; side: only this half is clean (it is mirrored); up: hair may reach down to here (y); dark: hair is darker than this share of the skin
SRC = {
    'Female_Adult_03': dict(side='R', safe=[(512, 236), (560, 236), (600, 246), (608, 300), (640, 420), (655, 480), (640, 560), (512, 560)], makeup=1), 'Sports_Female_02': dict(side='R', safe=[(512, 226), (640, 236), (690, 330), (724, 420), (694, 480), (624, 560), (512, 560)]), 'Female_Adult_11': {}, 'Female_Adult_12': dict(dark=.5, safe=[(512, 318), (470, 316), (392, 322), (392, 420), (330, 470), (350, 520), (400, 560), (512, 560)]), 'Female_Party_02': {}, 'Female_Adult_15': dict(back=1), 'Female_Adult_08': dict(back=1), 'Female_Adult_14': dict(back=1), 'Female_Adult_13': dict(hair=[[(-9, -9), (530, -9), (530, 88), (458, 96), (405, 150), (352, 235), (320, 288), (277, 318), (228, 345), (203, 427), (128, 459), (-9, 437)], [(520, -9), (1033, -9), (1033, 459), (917, 478), (846, 437), (817, 332), (772, 300), (735, 308), (704, 270), (661, 192), (619, 150), (559, 107), (520, 85)]]), 'Male_Adult_14': dict(hair=[[(20, 110), (50, 40), (130, -5), (262, -5), (262, 70), (200, 150), (90, 150)], [(1004, 110), (974, 40), (894, -5), (762, -5), (762, 70), (824, 150), (934, 150)]])
}
def OLD(): return np.clip(poly(SAFE, 14) * (1 - oval(441, 290, 40, 20, .3)) * (1 - np.clip(blur(LIPS, 6), 0, 1)) * (1 - oval(512, 366, 44, 18, .3, False)), 0, 1)
def ramp(a): return step(.30, .62, a)
@functools.lru_cache(None)
def skin(name): # the person's skin with hair painted out: picture, tone (blurred), where it was real
    a = pic(name, 'head_color')[..., :3]; o = SRC.get(name, {}); L = lum(a); cheek = np.median(a[(np.abs(Y - 372) < 26) & ((np.abs(X - 400) < 22) | (np.abs(X - 624) < 22))], 0); safe = poly(o.get('safe', SAFE), 5, 'side' not in o); lit = L / lum(cheek)
    hue = np.abs(np.log((a[..., 0] + .004) / (a[..., 2] + .004)) - np.log(cheek[0] / cheek[2])); hair = np.maximum(ramp(1 - lit / o.get('dark', .62) * .62), step(.7, 1.3, hue) * step(.8, .5, lit)); hair = np.clip(blur((hair > .4).astype(float), 5) * 2.4, 0, 1) * (1 - safe); empty = (a.max(-1) < .004) | (Y > 545) & (np.abs(X - 512) > 330 - (Y - 545) * 1.2) | (Y > 690)
    good = (1 - hair) * (1 - np.clip(blur(empty.astype(float), 6) * 3, 0, 1)); good[(X < 110) | (X > 914)] = 0; b = fill(a, np.clip(good, 0, 1))
    if o.get('side') == 'R': m = step(500, 524, X); good = good * m + good[:, ::-1] * (1 - m); m = m[..., None]; b = b * m + b[:, ::-1] * (1 - m)
    if o.get('side') == 'L': m = step(524, 500, X)[..., None]; b = b * m + b[:, ::-1] * (1 - m)
    if o.get('makeup'): # eye shadow and lipstick back to skin colours
        t = blur(b, 60); l = lum(b)[..., None]; base = t / lum(t)[..., None]; k = (oval(441, 272, 74, 40, .35) * o['makeup'])[..., None]; b = b * (1 - k) + base * l ** .8 * lum(t)[..., None] ** .2 * k; k = LIPS[..., None] * .6 * o['makeup']; b = b * (1 - k) + base * np.array([1.12, .90, .92]) * l * 1.08 * k
    return b, blur(b, 46), good
def cheek(a): return np.median(a[(np.abs(Y - 372) < 26) & ((np.abs(X - 400) < 22) | (np.abs(X - 624) < 22))], 0)
def mix(o): # o: { tone: {name: share}, skin: name, eyes: name, nose: name, lips: name, colour: (r, g, b) }: a face nobody has
    T = sum(w * skin(n)[1] / lum(cheek(skin(n)[1])) for n, w in o['tone'].items()) / sum(o['tone'].values()); R = lambda n: skin(n)[0] / np.maximum(skin(n)[1], 1e-4); base = o['skin']; r = R(base); m = lambda k: k[..., None]
    for part, area in (('eyes', np.maximum(EYES, BROWS)), ('nose', NOSE), ('lips', LIPS)):
        n = o.get(part)
        if n and n != base: k = m(np.clip(blur(area * step(.5, .9, blur(skin(n)[2], 5)), 7), 0, 1)); r = r * (1 - k) + R(n) * k
    if o.get('age'): # lines of an older face: (name, how strong)
        n, k = o['age']; q = R(n); q = q / np.maximum(blur(q, 18), .05); r = r * np.clip(q, .45, 1.5) ** (k * m(OLD()))
    a = T * r; c = cheek(a); want = np.array(o['colour'], float); return a * (want / c)
@functools.lru_cache(None)
def hairy(name): # where the picture of the head shows hair, 0 to 1, with its loose ends
    a = pic(name, 'head_color')[..., :3]; o = SRC.get(name, {}); L = lum(a); c = np.median(a[(np.abs(Y - 372) < 26) & ((np.abs(X - 400) < 22) | (np.abs(X - 624) < 22))], 0); dark = o.get('dark', .62); h = 1 - step(dark * .42, dark * .86, L / lum(c)); hue = np.abs(np.log((a[..., 0] + .004) / (a[..., 2] + .004)) - np.log(c[0] / c[2])); h = np.maximum(h, step(300, 330, np.abs(X - 512)) * step(470, 440, Y)) if o.get('back') else h; h = np.maximum(h, sum(poly(q, 9, False) for q in o['hair']).clip(0, 1)) if o.get('hair') else h; h = np.maximum(h, np.clip((blur(h * 1., 12) - .55) * 5, 0, 1) * (Y < 480)); o_ = np.where(Y > 600, (np.abs(X - 512) > 372 - 230 + (X < 372) * 999).astype(float) * 0 + ((X > 372) & (L < lum(c) * .3)), h * (1 - poly(o.get('safe', SAFE), 4))); return np.maximum(o_, pieces(name, L / lum(c), hue))
def pieces(name, l, hue, share=.3): # strands that have a piece of the picture for themselves are hair from edge to edge
    import wear; from kit import draw; f = load(name); on = np.where(f.part == 1)[0]; I = wear.islands(f.take(f.part == 1)); big = np.bincount(I).argmax(); o = np.zeros((N, N)); like = ((l < .50) | (hue > .45)).astype(float)
    for k in np.unique(I):
        t = on[I == k]; u = f.uv[t].reshape(-1, 2) * N; x0, x1 = u[:, 0].min(), u[:, 0].max(); y0, y1 = N - u[:, 1].max(), N - u[:, 1].min(); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if k == big or max(x1 - x0, y1 - y0) < 60 and len(t) > 30 or cy > 600 and cx < 172 or cy > 850 and 200 < cx < 350 and x1 - x0 > 90 and abs(x1 - x0 - y1 + y0) < 30: continue # the face, beads, mouth, eye
        sel = np.zeros(len(f.tri), bool); sel[t] = True; m = draw(f, sel, np.ones(f.tri.shape + (1,)), pad=5)[2]
        if like[m].mean() > share: o[m] = 1
    return o

def neck(name): # the neck and chest of the picture, painted over where hair fell on them
    a = pic(name, 'head_color')[..., :3]; h = np.clip(blur((hairy(name) > .35).astype(float), 5) * 2.4, 0, 1) * (Y < 700); e = np.clip(blur((a.max(-1) < .004).astype(float), 3) * 3, 0, 1); g = np.clip((1 - h) * (1 - e) * (Y > 420), 0, 1) * (Y < 720); b = fill(a, g); L = lum(b); q = blur(L, 26); d = np.clip(blur((np.abs(L / np.maximum(q, 1e-3) - 1) > .13).astype(float), 3) * 2.5, 0, 1); return fill(b, np.clip(g * (1 - d), 0, 1)) # without necklaces and stubble

@functools.lru_cache(None)
def throat(name): a = neck(name); m = (Y > 545) & (Y < 625) & (np.abs(X - 512) < 130) & (lum(a) > .02); return np.median(a[m], 0) # the colour of the skin below the chin, in full light
