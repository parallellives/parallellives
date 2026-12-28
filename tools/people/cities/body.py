# The body and its clothes: which spot of the picture lies where on the figure, and painting there (skin, dye, stripes, checks, borders) without seams.
import numpy as np, functools
from kit import *
import faces as F
HAND, FORE, UPPER, TORSO, HIP, THIGH, CALF, FOOT, NECK = range(1, 10); AREA = dict(hand=HAND, fore=FORE, upper=UPPER, torso=TORSO, hip=HIP, thigh=THIGH, calf=CALF, foot=FOOT, neck=NECK)
def limb(n):
    for k, v in (('Finger', HAND), ('Hand', HAND), ('Forearm', FORE), ('UpperArm', UPPER), ('Clavicle', TORSO), ('Spine', TORSO), ('Pelvis', HIP), ('Bip01', HIP), ('Thigh', THIGH), ('Calf', CALF), ('Foot', FOOT), ('Toe', FOOT)):
        if k in n: return v
    return NECK
class Chart: # for every spot of the body picture: place on the figure (metres), direction, limb
    def __init__(s, f, part=0, size=N):
        sel = f.part == part; size = size if part != 4 else getattr(f, 'strip', size); g = np.zeros((len(f.co), 10)); [np.add.at(g.T, limb(n), f.w[:, k]) for k, n in enumerate(f.names)]; v = np.concatenate([f.co[f.tri], f.n, g[f.tri]], -1); o, s.cov, s.wide = draw(f, sel, v, size, 14); s.p = o[..., :3]; s.n = unit(o[..., 3:6]); s.w = o[..., 6:]; s.limb = np.where(s.wide, s.w.argmax(-1), 0); s.x, s.y, s.z = s.p[..., 0], s.p[..., 1], s.p[..., 2]; s.f = f
    def on(s, names): return np.isin(s.limb, [AREA[k] for k in names.split()]).astype(float)
hue = lambda a: np.stack([np.log((a[..., 0] + .004) / (a[..., 1] + .004)), np.log((a[..., 1] + .004) / (a[..., 2] + .004))], -1)
def bare(a, c, areas='', reach=.42): # where the body picture shows skin: always the hands, and the areas named
    H = hue(blur(a, 1.5)); L = lum(a); hand = (c.limb == HAND) & (L > .10); ref = np.median(H[hand], 0); d = np.linalg.norm(H - ref, axis=-1); may = c.on('hand ' + areas); m = ((d < reach) & (L > .05)).astype(float) * may; m = step(.35, .65, blur(m, 2.5)); return np.where(c.limb == HAND, np.maximum(m, step(.9, .5, d)), m) * may
def dye(a, m, colour, keep=.0, contrast=1.0, ref=None): # cloth in mask m gets a colour; folds and weave stay. keep: how much of its own colour pattern stays
    L = lum(a); mid = ref or np.median(L[(m > .6) & (L > 1e-4)]) if (m > .6).any() else .2; t = np.maximum(L / max(mid, 1e-4), 1e-4)[..., None] ** contrast; c = np.array(colour, float); hi = 1 - np.power(np.clip(1 - c, 0, 1), np.maximum(t, 1) ** .8); new = np.where(t < 1, c * t, np.maximum(hi, c)); own = a / np.maximum(L, 1e-4)[..., None] / np.maximum(np.median((a / np.maximum(L, 1e-4)[..., None])[m > .6], 0), .05) if keep and (m > .6).any() else 1; new = new * (1 - keep + keep * own); return a * (1 - m[..., None]) + np.clip(new, 0, 1) * m[..., None]
def over(a, m, b): m = np.clip(m, 0, 1)[..., None]; return a * (1 - m) + b * m
def noise(p, s, seed=0): # soft value noise at points in space
    q = p * s; i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); r = 0
    for d in range(8):
        o = np.array([d & 1, d >> 1 & 1, d >> 2 & 1]); j = i + o; h = np.sin(j[..., 0] * 127.1 + j[..., 1] * 311.7 + j[..., 2] * 74.7 + seed * 17.3) * 43758.5453; r = r + (h - np.floor(h)) * np.prod(np.where(o, f, 1 - f), -1)
    return r
def tonormal(h, k, base=None): # a height picture (in units of a pixel) to a normal picture, laid over another
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * k; n = np.dstack([-dx, dy, np.ones_like(h)])
    if base is not None: b = base * 2 - 1; n = np.dstack([b[..., 0] / np.maximum(b[..., 2], .2) + n[..., 0], b[..., 1] / np.maximum(b[..., 2], .2) + n[..., 1], np.ones_like(h)])
    return unit(n) * .5 + .5
