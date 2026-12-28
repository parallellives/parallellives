#!/usr/bin/env python3
# The two chefs of Sushi Suiren in Suwon: figures of Seoul (assets/people/seoul) in white jackets.
#   python3 tools/people/chefs.py     (needs Pillow and numpy)
# Writes assets/people/seoul/chef1_c.webp (from m27, whose shirt is white already: his apron turns white) and chef2_c.webp (from m46: his suit turns white). Shape, relief and hair stay those of the figures.
import json, os, pathlib, struct, numpy as np
from PIL import Image, ImageFilter
D = pathlib.Path(os.environ.get('PEOPLE') or pathlib.Path(__file__).resolve().parents[2] / 'assets/people')
W, H = 2048, 1024
HAND, FORE, UPPER, TORSO, HIP, THIGH, CALF, FOOT, HEAD = range(1, 10)
def part(n):
    if 'Finger' in n or 'Hand' in n: return HAND
    for k, v in (('Forearm', FORE), ('UpperArm', UPPER), ('Clavicle', TORSO), ('Spine', TORSO), ('Pelvis', HIP), ('Bip01', HIP), ('Thigh', THIGH), ('Calf', CALF), ('Foot', FOOT), ('Toe', FOOT)):
        if k in n: return v
    return HEAD
lin = lambda a: np.power(a, 2.2); srgb = lambda a: np.power(np.clip(a, 0, 1), 1 / 2.2)
def img(m): return Image.fromarray((np.clip(m, 0, 1) * 255).astype('uint8'))
def soft(m, r): return np.asarray(img(m).filter(ImageFilter.GaussianBlur(r))) / 255
def model(who):
    b = (D / f'{who}.bin').read_bytes(); n = struct.unpack('<I', b[:4])[0]; d = json.loads(b[4:4 + n]); L = d['lods'][0]; o = 4 + n; v = L['v']; at = lambda t, k, c: np.frombuffer(b, t, c, o + L['o'][k])
    return at('<u2', 0, v * 3).reshape(-1, 3) / 65535 * L['sc'] + np.array(L['lo']), at('<u2', 1, v * 2).reshape(-1, 2) / 65535, at('u1', 3, v * 4).reshape(-1, 4), at('u1', 4, v * 4).reshape(-1, 4) / 255, at('<u2', 5, L['i'][0]).reshape(-1, 3), np.array([part(q['n']) for q in d['bones']])
# which part of the body, and how high up (metres), for every spot of the picture
def chart(who):
    p, uv, j, w, ix, of = model(who); pw = np.zeros((len(p), 10)); [np.add.at(pw, (np.arange(len(p)), of[j[:, k]]), w[:, k]) for k in range(4)]; P = np.zeros((H, W), 'u1'); Y = np.zeros((H, W)); q = uv * [W, H] - .5
    for t in ix:
        a, b, c = q[t]; x0, y0 = np.maximum(np.floor(q[t].min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(q[t].max(0)).astype(int), [W - 1, H - 1]); det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-9 or x1 < x0 or y1 < y0: continue
        y, x = np.mgrid[y0:y1 + 1, x0:x1 + 1]; u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / det; v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / det; e = 1 - u - v; ok = (u > -.02) & (v > -.02) & (e > -.02)
        g = (u[..., None] * pw[t[0]] + v[..., None] * pw[t[1]] + e[..., None] * pw[t[2]]).argmax(-1); P[y0:y1 + 1, x0:x1 + 1][ok] = g[ok]; Y[y0:y1 + 1, x0:x1 + 1][ok] = (u * p[t[0], 1] + v * p[t[1], 1] + e * p[t[2], 1])[ok]
    for _ in range(26): # a little over the edge, for the smaller sizes of the picture
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): S, T = np.roll(P, (dy, dx), (0, 1)), np.roll(Y, (dy, dx), (0, 1)); m = (P == 0) & (S > 0); P[m] = S[m]; Y[m] = T[m]
    return P, Y
def white(l, m, to=(.86, .86, .83), keep=.55): # cloth where m is 1: white, with the folds it had
    lum = l @ np.array([.3, .59, .11]); med = np.median(lum[m > .5]); t = np.clip(lum / max(med, 1e-4), .15, 4); f = np.clip(np.power(t, keep) * .92, .35, 1.12)[..., None] * np.array(to); return l * (1 - m[..., None]) + f * m[..., None]
def load(who): return np.asarray(Image.open(D / f'seoul/{who}_c.webp').convert('RGB')).astype(float) / 255
def save(a, name): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8')).save(D / f'seoul/{name}_c.webp', quality=86, method=6); print(name, a.shape)
a = load('m27'); l = lin(a); m = np.zeros(a.shape[:2]); m[1024:] = 1; save(srgb(white(l, m)), 'chef1') # below line 1024 is the cloth that was added: the apron
a = load('m46'); l = lin(a); P, _ = chart('seoul/m46'); h = np.zeros(a.shape[:2]); left = np.arange(a.shape[1])[None, :] < 1024; h[:1024] = np.isin(P, (TORSO, UPPER, FORE, HIP, HEAD)) * left; hi = a.max(-1); sat = (hi - a.min(-1)) / np.maximum(hi, .02)
x = np.arange(a.shape[1])[None, :] / 2048; y = np.arange(a.shape[0])[:, None] / 1024; mid = (x > .16) & (x < .345) & (y < .84); arms = ((x < .15) | (x > .355)) & (x < .5) & (y > .425) & (y < .79)
skin = (a[..., 0] > a[..., 2] * 1.35) & (hi > .45); m = soft(((mid | arms) & ~skin & (hi > .012)).astype(float), 1.2); save(srgb(white(l, m, keep=.4)), 'chef2')
