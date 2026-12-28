# Pieces for the players' own characters: heads without a colour (hair style x origin), faces without hair, hair as a layer of its own, and clothes without a head.
# The game puts them together (src/life/mix.js) and gives skin, hair and cloth their colours there.
#   W=<work folder> python pieces.py <out folder> faces|heads|clothes [name ...]       names as f_long, f_in, m_hoodie; without names all of that kind
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cast import *; from cast import A as CITY
REF = {'f': 'Sports_Female_02', 'm': 'Sports_Male_04'} # everybody's neck: whose throat all heads and all clothes are fitted to
TONE = (.62, .385, .275) # the skin colour of all pieces; the game multiplies it into the chosen one
EAR = {'f': 'Female_Adult_07', 'm': 'Business_Male_06'} # whose ears and throat the face pictures show
US_F = dict(shape={'Female_Adult_08': .5, 'Female_Adult_05': .3, 'Female_Adult_17': .2}, face=dict(tone={'Female_Adult_08': 1, 'Female_Adult_17': .5}, skin='Female_Adult_08', eyes='Female_Adult_08', nose='Female_Adult_17', lips='Female_Adult_08'))
US_M = dict(shape={'Male_Adult_02': .4, 'Business_Male_06': .35, 'Male_Adult_16': .25}, face=dict(tone={'Male_Adult_02': 1, 'Business_Male_06': .5}, skin='Male_Adult_02', eyes='Male_Adult_02', nose='Business_Male_06', lips='Male_Adult_02'))
FACES = {
    'f_us': dict(US_F, face_paint=lips((.40, .10, .09), .3)), 'm_us': US_M,
    'f_kr': dict(shape={'Female_Adult_03': .55, 'Female_Adult_11': .45}, bend=dict(chin=(0, -1, 0, 14), wing=(-.6, 0, 0, 7)), face=dict(tone={'Female_Adult_03': 1, 'Female_Adult_11': .6}, skin='Female_Adult_11', eyes='Female_Adult_03', nose='Female_Adult_03', lips='Female_Adult_11'), face_paint=lips((.42, .10, .09), .4)),
    'm_kr': dict(shape={'Male_Adult_09': .45, 'Business_Male_02': .3, 'Male_Adult_10': .25}, face=dict(tone={'Business_Male_02': 1, 'Male_Adult_09': .6}, skin='Male_Adult_09', eyes='Business_Male_02', nose='Male_Adult_09', lips='Business_Male_02'), face_paint=brows(.8)),
    'f_in': dict(shape={'Female_Party_02': .45, 'Female_Adult_10': .55}, bend=dict(chin=(0, -.5, 0, 14)), face=dict(tone={'Female_Adult_10': 1, 'Female_Party_02': 1}, skin='Female_Adult_10', eyes='Female_Party_02', nose='Female_Adult_10', lips='Female_Party_02', iris='Female_Adult_10'), face_paint=lips((.34, .08, .075), .4)),
    'm_in': dict(shape={'Male_Adult_21': .5, 'Male_Adult_15': .5}, bend=dict(jaw=(-.5, 0, 0, 20), wing=(.6, 0, 0, 8)), face=dict(tone={'Male_Adult_21': 1}, skin='Male_Adult_08', eyes='Male_Adult_21', nose='Male_Adult_08', lips='Male_Adult_10'), face_paint=brows(.6)),
}
def fc(sh, tone, skin, eyes, nose, lips_, bend=None, paint=None, **k): # short for one face: whose shape, whose colours, whose skin, eyes, nose and lips
    A_ = lambda n: n if '_' in n else ('Female_Adult_' if n[0] == 'f' else 'Male_Adult_') + n[1:]; o = dict(shape={A_(n): v for n, v in sh.items()}, face=dict(tone={A_(n): v for n, v in tone.items()}, skin=A_(skin), eyes=A_(eyes), nose=A_(nose), lips=A_(lips_), **k))
    if bend: o['bend'] = bend
    if paint: o['face_paint'] = paint
    return o
BF, BM, OLD_ = 'Business_Female_0', 'Business_Male_0', 'Male_Adult_03'
FACES.update({ # more faces for each origin; the first of each is above
    'f_us2': fc({BF + '1': .7, 'Female_Party_02': .3}, {BF + '1': 1}, BF + '1', BF + '1', BF + '1', BF + '1', paint=lips((.36, .08, .075), .4)),
    'f_us3': fc({'f01': .6, 'f13': .4}, {'f01': 1}, 'f01', 'f01', 'f13', 'f01', dict(jaw=(2, 0, 0, 22), hollow=(1.8, 0, .6, 16), tip=(0, 1, 0, 9)), lips((.44, .13, .12), .3)),
    'f_us4': fc({'f12': .5, 'f14': .5}, {'f07': 1}, 'f07', 'f12', 'f07', 'f12', dict(angle=(-1.8, 0, 0, 20), chin=(0, -2, 1, 14), bone=(.8, 0, .6, 14)), lips((.42, .06, .06), .5)),
    'f_us5': fc({BF + '2': .6, 'f09': .4}, {'Medical_Female_02': 1}, 'Medical_Female_02', 'f09', 'f09', 'f09', dict(jaw=(1.5, -2, 0, 24), lid=(0, -.8, 0, 8), corner=(0, -1, 0, 9), under=(0, -1, .6, 9)), lips((.38, .10, .09), .4), age=(OLD_, 1.)),
    'm_us2': fc({'m12': .6, 'm18': .4}, {'m08': 1}, 'm08', 'm12', 'm18', 'm08'),
    'm_us3': fc({'m13': .5, 'm11': .5}, {'m13': 1}, 'm13', 'm11', 'm13', 'm11', dict(jaw=(2.5, 0, 0, 24), chin=(0, -1, 1.5, 14))),
    'm_us4': fc({'m06': .5, 'm01': .5}, {'m01': 1}, 'm01', 'm06', 'm01', 'm06', dict(jaw=(-2, 0, 0, 22), hollow=(-1, 0, 0, 14))),
    'm_us5': fc({'m03': .6, 'm14': .4}, {'m03': 1}, 'm03', 'm14', 'm03', 'm03', dict(jaw=(1.5, -2, 0, 24), lid=(0, -.8, 0, 8)), greybrows((.24, .23, .21), .6), age=(OLD_, .6)),
    'f_kr2': fc({'f11': .5, 'Sports_Female_02': .5}, {'f11': 1}, 'Sports_Female_02', 'f11', 'Sports_Female_02', 'f03', dict(angle=(2, 0, 0, 22), hollow=(1.2, 0, .5, 16), chin=(0, 1.5, -.5, 14)), lips((.50, .16, .14), .4)),
    'f_kr3': fc({'f03': .6, 'Sports_Female_02': .4}, {'f03': 1}, 'f11', 'f03', 'f11', 'f03', dict(chin=(0, -1.5, .5, 12), angle=(-2, 0, 0, 20)), both_(lips((.46, .02, .03), .75), liner(.5))),
    'f_kr4': fc({'f11': .5, 'f03': .5}, {'Sports_Female_02': 1, 'f03': 1}, 'Sports_Female_02', 'f03', 'f11', 'Sports_Female_02', dict(angle=(1, 0, 0, 20), wing=(-.8, 0, 0, 7), chin=(0, 1, 0, 14), bone=(1.2, .5, .6, 14)), lips((.48, .12, .11), .35)),
    'f_kr5': fc({'f03': .5, 'f11': .5}, {'f11': 1, 'f03': .5}, 'f11', 'f11', 'f11', 'f03', dict(jaw=(3, -2, 0, 24), hollow=(-1, -.5, -1, 16), lid=(0, -.8, 0, 8), corner=(0, -1, 0, 9), under=(0, -1.5, .8, 9)), lips((.40, .10, .09), .4), age=(OLD_, 1.1)),
    'm_kr2': fc({'m09': .4, BM + '2': .3, 'm10': .3}, {BM + '2': 1, 'm09': 1}, BM + '2', 'm10', 'm09', 'm09', dict(jaw=(-2, 0, 0, 20), bridge=(0, 0, -1, 10), chin=(0, -1, 0, 14)), brows(1.)),
    'm_kr3': fc({'m09': .6, 'm10': .4}, {'m09': 1}, 'm09', 'm10', BM + '2', 'm10', dict(jaw=(1, 0, 0, 20))),
    'm_kr4': fc({BM + '2': .3, 'm10': .45, 'm09': .25}, {'m10': 1, 'm09': 1}, 'm10', 'm09', 'm10', BM + '2', dict(jaw=(3, -1, 0, 26), hollow=(1.5, 0, 1, 18), under=(0, -1, .6, 9)), age=(OLD_, .4)),
    'm_kr5': fc({'m10': .5, 'm09': .5}, {'m10': 1}, 'm09', 'm10', 'm09', 'm09', dict(hollow=(-1.5, 0, -1.5, 16), jaw=(1, -2, 0, 22), chin=(0, 0, 1, 14)), greybrows((.12, .115, .11), .5), age=(OLD_, 1.)),
    'f_in2': fc({'f10': .7, 'f06': .3}, {'f10': 1, 'f06': 1}, 'f06', 'f10', 'f10', 'f06', dict(chin=(0, -1, .5, 13)), lips((.36, .08, .075), .4)),
    'f_in3': fc({'Female_Party_02': .6, 'f10': .4}, {'Female_Party_02': 1}, 'Female_Party_02', 'Female_Party_02', 'f10', 'Female_Party_02', dict(angle=(-1.5, 0, 0, 20)), iris='Female_Adult_10'),
    'f_in4': fc({'Female_Party_02': .4, 'f06': .6}, {'Female_Party_02': 1, 'f10': 1}, 'f06', 'Female_Party_02', 'f06', 'Female_Party_02', dict(jaw=(1.8, 0, 0, 22), hollow=(1.5, 0, .5, 16), wing=(.6, 0, 0, 8)), both_(lips((.40, .04, .05), .55), liner(.5)), iris='Female_Adult_10'),
    'f_in5': fc({'Female_Party_02': .5, 'f06': .5}, {'Female_Party_02': 1}, 'f06', 'f10', 'Female_Party_02', 'Female_Party_02', dict(jaw=(2.5, -1.5, 0, 24), hollow=(1, 0, 0, 16), wing=(1, 0, 0, 8), lid=(0, -.6, 0, 8)), iris='Female_Adult_10', age=(OLD_, .7)),
    'm_in2': fc({'m15': .6, 'm21': .4}, {BM + '6': 1}, BM + '6', 'm21', 'm07', 'm10', dict(bridge=(0, 0, 1, 10), jaw=(-1, 0, 0, 20))),
    'm_in3': fc({'m15': .5, BM + '5': .5}, {'m07': 1}, 'm07', 'm15', BM + '6', BM + '2', dict(jaw=(2.5, -.5, 0, 24), hollow=(1.2, 0, 0, 16))),
    'm_in4': fc({'m21': .5, 'm15': .5}, {'m06': 1}, 'm06', 'm15', 'm06', 'm10', dict(jaw=(2, -1, 0, 24), hollow=(-1, 0, 0, 16), wing=(1.2, 0, 0, 8), under=(0, -1, .5, 9)), age=(OLD_, .4)),
    'm_in5': fc({BM + '5': .4, 'm15': .6}, {'m14': 1}, 'm14', BM + '5', 'm14', 'm14', dict(jaw=(3, -2, 0, 26), hollow=(1.5, 0, 0, 18), under=(0, -1.5, 1, 9)), greybrows((.22, .21, .20), .7), age=(OLD_, 1.)),
})
F.SRC.update({ # fair hair is as light as skin: its outline by hand
    'Female_Adult_17': dict(hair=[[(-9, -9), (1033, -9), (1033, 395), (930, 440), (850, 430), (800, 330), (770, 300), (715, 262), (690, 190), (620, 145), (512, 122), (404, 145), (334, 190), (309, 262), (254, 300), (224, 330), (174, 430), (94, 440), (-9, 395)]]),
    'Female_Party_01': dict(hair=[[(-9, -9), (1033, -9), (1033, 480), (880, 470), (775, 380), (735, 300), (690, 180), (640, 112), (512, 96), (384, 112), (334, 180), (289, 300), (249, 380), (190, 440), (-9, 420)]]),
    'Sports_Male_03': dict(hair=[[(360, -9), (664, -9), (664, 128), (512, 122), (360, 128)]]),
})
CHEEKS = F.poly([(512, 430), (330, 400), (290, 385), (262, 420), (215, 560), (215, 740), (512, 740)], 8) # no beard and no necklace is taken over with the hair
HEADS = { # hair: whose it is
    'f_long': dict(hair='Female_Adult_08'), 'f_wavy': dict(hair='Female_Adult_15'), 'f_bob': dict(hair='Female_Adult_05'), 'f_layers': dict(hair='Female_Adult_14'), 'f_fringe': dict(hair='Female_Adult_03'), 'f_tail': dict(hair='Female_Adult_02'), 'f_tailfringe': dict(hair='Female_Adult_12', clean=[(198, 425, 26, 40), (260, 414, 12, 12), (764, 414, 12, 12)]), 'f_bun': dict(hair='Female_Adult_07'), 'f_topbun': dict(both=1, hair='Female_Adult_17'), 'f_pixie': dict(hair='Female_Adult_13'), 'f_curls': dict(hair='Female_Party_01'), 'f_afro': dict(hair='Female_Party_02'),
    'm_short': dict(hair='Business_Male_06'), 'm_buzz': dict(hair='Business_Male_05'), 'm_quiff': dict(hair='Male_Adult_07', clean=[(322, 350, 27, 66)]), 'm_side': dict(hair='Male_Adult_01'), 'm_back': dict(hair='Male_Adult_02'), 'm_wavy': dict(hair='Male_Adult_06'), 'm_full': dict(hair='Business_Male_01'), 'm_spiky': dict(hair='Business_Male_02'), 'm_tail': dict(hair='Male_Adult_09'), 'm_afro': dict(hair='Male_Adult_04'), 'm_locks': dict(hair='Sports_Male_03'), 'm_bald': dict(hair='Business_Male_06', none=1),
}
grey = lambda a, p, q=86: (os.makedirs(os.path.dirname(p), exist_ok=True), Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8'), 'L').convert('RGB').save(p, quality=q, method=6))
rgb = lambda a, p, q=86: (os.makedirs(os.path.dirname(p), exist_ok=True), Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8')).save(p, quality=q, method=6))
half = lambda a: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8')).resize((512, 512), Image.LANCZOS)) / 255.
def joined(sex, qn): return H.graft(load(REF[sex]), load(qn), sex, F.hairy(REF[sex]), F.hairy(qn))
def cover(f, sex): over = draw(f, np.isin(f.part, (1, 5)), H.ring(sex)(f.co)[f.tri][..., None])[0][..., 0]; nk = draw(f, f.part == 5, np.ones(f.tri.shape + (1,)), pad=8)[2]; up_ = draw(f, f.part == 1, np.ones(f.tri.shape + (1,)), pad=3)[2]; return over, nk, up_
SEAM = np.array(TONE) * .92 # what every neck and every body have in common where they meet
def meet(P): # the skin of the body gets the colour of the necks: as a whole, and exactly where it touches the neck
    f = P.f; sk = P.skin > .8; q = blur(P.bc, 2)
    if sk.sum() < 500: return
    g = np.repeat((SEAM / np.median(P.bc[sk], 0))[None, None], N, 0).repeat(N, 1); t = f.part == 0; k = {tuple(np.round(c, 3)) for c in f.co[np.unique(f.tri[f.part == 5])]}; at = f.co[np.unique(f.tri[t])]; at = at[[tuple(np.round(c, 3)) in k for c in at]]
    if len(at) > 3:
        pts = P.c.p[sk]; d = np.full(len(pts), 9.)
        for c in at: d = np.minimum(d, np.linalg.norm(pts - c, axis=1))
        near = d < .03
        if near.sum() > 150: w = np.zeros((N, N)); w[sk] = np.clip(1 - d / .16, 0, 1) ** 1.5; w = blur(w, 3)[..., None]; g = g * (1 - w) + SEAM / np.median(q[sk][near], 0) * w
    P.bc = P.bc * (1 + (np.clip(g, .6, 1.9) - 1) * np.clip(P.skin, 0, 1)[..., None])
def face(name, out): # the face of an origin without any hair, its fine relief, and where that relief counts
    sex = name[0]; o = FACES[name]; q, b = EAR[sex], REF[sex]; f = dict(o['face'], colour=TONE); over, nk, up_ = cover(joined(sex, q), sex); m = F.mix(f); col = np.array(TONE); sk = F.skin(q)[0]; own = sk * (col / F.cheek(sk)); own = own * np.clip(col / np.maximum(blur(own, 26), .01), .5, 2.2) ** .8; g = blur(FACE, 10)[..., None]; full = m * g + (m * .5 + own * .5) * (1 - g)
    bk = F.neck(b) * (col / F.throat(b) * .92); nb_ = (F.Y > 545) & (F.Y < 625) & (np.abs(F.X - 512) < 130); bk = bk * np.clip(np.median(full[nb_], 0) / np.maximum(np.median(bk[nb_], 0), 1e-3), .6, 1.6); w = blur(np.where(up_ | nk, step(.055, .004, over), 0), 5); w = np.maximum(w, nk & ~up_)[..., None]; full = full * (1 - w) + bk * w
    mid_ = nk & (np.abs(F.X - 512) < 260); end = np.percentile(F.Y[mid_], 97); low = mid_ & (F.Y > end - 80); assert low.sum() > 500; full = full * (1 + (SEAM / np.median(full[low], 0) - 1) * step(610, end - 60, F.Y)[..., None])
    isl = (F.Y > 590) & (F.X < 372) & ~nk; src = pic(f.get('iris', f.get('eyes', f['skin'])), 'head_color')[..., :3]; r = np.hypot(F.X - 269.6, F.Y - 954.8); src = src * (1 - (1 - f.get('dark', .55)) * step(20, 17, r)[..., None]); full[isl] = src[isl]
    if o.get('face_paint'): full = o['face_paint'](None, full)
    n1 = pic(f['skin'], 'head_normal', N, True)[..., :3]; nb = pic(b, 'head_normal', N, True)[..., :3]; e = pic(q, 'head_normal', N, True)[..., :3]; c = FACE[..., None]; n = (n1 * c + e * (1 - c)) * (1 - w) + nb * w; n[isl] = n1[isl]; rgb(srgb(full), f'{out}/{name}_c.webp'); rgb(half(n), f'{out}/{name}_n.webp', 88); k = np.maximum(FACE, w[..., 0]); k[isl] = 1; s = isl.astype(float)
    grey(np.asarray(Image.fromarray((np.hstack([k, 1 - s]) * 255).astype('uint8')).resize((1024, 512), Image.BOX)) / 255., f'{out}/{name}_k.webp'); print('face', name, flush=True)
def level(L, m, con=.9): q = L[(m > .7) & (L > .0002)]; mid = np.median(q) if len(q) > 50 else .02; t = (L / mid) ** con; t = np.where(t > 1, 1 + 1.3 * (1 - np.exp(-(t - 1) * .55)), t); return np.power(np.clip(t / 2.4, 0, 1), 1 / 2.2) # how light the hair is beside its own middle, as a picture
def single(f): # loose strands are in the source twice, back to back: one of each is enough, seen from both sides, and its light comes from outside
    t = np.where(f.part == 2)[0]
    if not len(t): return f
    k = f.ix('Head'); c0 = f.rest[k][:3, 3] + [0, .09, .01]; ey = f.w[:, [i for i, n in enumerate(f.names) if 'Eye' in n]].sum(1); t = t[ey[f.tri[t]].mean(1) < .3]; P = f.co[f.tri[t]]; m = P.mean(1); o = unit(m - np.column_stack([np.full(len(m), c0[0]), np.minimum(m[:, 1], c0[1]), np.full(len(m), c0[2])])); g = unit(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])); s = (g * o).sum(1)
    key = np.sort(np.unique(np.round(f.co, 4), axis=0, return_inverse=True)[1].reshape(-1)[f.tri[t]], 1); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1); best = np.full(inv.max() + 1, -9.); np.maximum.at(best, inv, s); first = np.zeros(len(t), bool); seen = set()
    for i in np.argsort(-s, kind='stable'):
        if inv[i] not in seen: seen.add(inv[i]); first[i] = True
    inw = first & (s < 0); a = t[inw]; f.tri[a] = f.tri[a][:, ::-1]; f.uv[a] = f.uv[a][:, ::-1]; q = f.co[f.tri[t]]; out = unit(q - np.stack([np.full(q.shape[:2], c0[0]), np.minimum(q[..., 1], c0[1]), np.full(q.shape[:2], c0[2])], -1)); G2 = np.where(s[:, None] < 0, -g, g)[:, None]; f.n[t] = unit(out * .75 + G2 * .35); keep = np.ones(len(f.tri), bool); keep[t[~first]] = False; return f.take(keep)
def necks(sex): # where in the head picture the throat of any clothes' owner lies
    p = f'{W}/necks_{sex}.npy'
    if not os.path.exists(p):
        o = np.zeros((N, N), bool)
        for b in sorted({CLOTHES[k]['body'] for k in CLOTHES if k[0] == sex}):
            f = load(b); t = np.where(f.part == 1)[0]; I = G.islands(f.take(f.part == 1)); m = np.zeros(len(f.tri), bool); m[t[I == np.bincount(I).argmax()]] = True; m &= H.ring(sex)(f.co)[f.tri].min(1) < .03; o |= draw(f, m, np.ones(f.tri.shape + (1,)), pad=6)[2]
        np.save(p + f'.{os.getpid()}.npy', o); os.replace(p + f'.{os.getpid()}.npy', p)
    return np.load(p)
def head(name, out, faces=None):
    sex = name[0]; o = HEADS[name]; q = o['hair']; a0 = F.hairy(q); f = joined(sex, q); over, nk, up_ = cover(f, sex); f = f.take(np.isin(f.part, (1, 2, 5)))
    if q == 'Female_Adult_12': u = f.uv.mean(1) * N; f = f.take(~((f.part == 1) & (u[:, 0] > 326) & (u[:, 0] < 420) & (N - u[:, 1] > 815) & (N - u[:, 1] < 910)))
    on = np.where(f.part == 1)[0]; I = G.islands(f.take(f.part == 1)); big = np.bincount(I).argmax(); m = f.co[f.tri].mean(1); hi = H.ring(sex)(f.co)[f.tri].max(1); drop = np.zeros(len(f.tri), bool); C1 = pic(q, 'head_color')[..., :3]; face_ = np.zeros(len(f.tri), bool); face_[on[I == big]] = True
    for k in np.unique(I): # beads and earrings go: pieces that lie in front below the throat, and blue or green ones
        t = on[I == k]; c = np.median(H.look(C1, f.uv[t].mean(1)), 0)
        if k != big and (hi[t].max() < 0 or len(t) <= 40 and hi[t].max() < .1 and np.abs(f.co[f.tri[t]][..., 0]).min() > .055 or hi[t].max() < .05 and m[t][:, 2].mean() > .01 or c[1] > c[0] * 1.02 and c.max() > .02): drop[t] = True
    a0 = a0 * (1 - draw(f, face_, np.ones(f.tri.shape + (1,)), pad=3)[2] * np.maximum(CHEEKS, step(500, 530, F.Y))); f = f.take(~drop); own = np.zeros(len(f.tri), bool); on = np.where(f.part == 1)[0]; I = G.islands(f.take(f.part == 1)); own[on[I != np.bincount(I).argmax()]] = True; free = necks(sex) & (F.Y > 500) & ~draw(f, own, np.ones(f.tri.shape + (1,)), pad=2)[2]; free |= necks(sex) & (F.Y > 500) & (np.abs(F.X - 512) < 250); f = f if o.get('both') else single(f)
    a = np.where(F.Y < 175, 1 - (1 - a0) * step(100, 175, F.Y) ** .5, a0) if o.get('part', 1) else a0; ear = F.oval(284, 345, 36, 62, .2); a = a * (1 - ear) if (a * ear).sum() / ear.sum() < .5 else a; a = a * step(.12, .32, blur(a, 9)); a = a * (1 - sum((F.oval(*k, .2, False) for k in o.get('clean', ())), 0 * a).clip(0, 1)); a = a * (1 - blur((nk & ~up_).astype(float), 1.5)); raw = pic(q, 'head_color')[..., :3]; L = lum(raw)
    isl = (F.Y > 590) & (F.X < 372) & ~nk & (a < .5); a = np.where(isl, 0, a); lo = (F.Y > 600) & (F.X >= 372) & ~nk; a = np.where(lo, (a > .5) & (L > .0005), a)
    a = np.where(free, 0, a)
    if o.get('none'): a = a * 0
    if faces is None or 'layer' in faces:
        grey(np.vstack([np.maximum(level(L, a), .42) * (a > .004) + .65 * (a <= .004), a]), f'{out}/{name}_l.webp', 84); nr = pic(q, 'head_normal', N, True)[..., :3]; rgb(half(blur(nr, 14) if o.get('none') else nr), f'{out}/{name}_n.webp', 86); h = pic(q, 'opacity_color', 512)
        if h is not None and (f.part == 2).any() and not o.get('none'): h = h if h.shape[2] == 4 else np.dstack([h, np.ones(h.shape[:2])]); t = np.maximum(.54, level(fill(lum(h[..., :3]), (h[..., 3] > .35).astype(float)) if (h[..., 3] > .35).any() else lum(h[..., :3]), h[..., 3], .55)); ey = f.w[:, [i for i, n in enumerate(f.names) if 'Eye' in n]].sum(1); la = draw(f, (f.part == 2) & (ey[f.tri].mean(1) > .3), np.ones(f.tri.shape + (1,)), 512, 3)[2]; grey(np.vstack([t, h[..., 3], la]), f'{out}/{name}_h.webp', 84) # below: where the eyelashes are, which stay dark
    r = {}
    for k in FACES:
        if k[0] != sex or k[-1].isdigit() or faces and k[2:] not in faces: continue # one shape for each origin; the game bends it (src/life/shape.js)
        g = f.copy(); g.part[g.part == 5] = 9; p = FACES[k]; g = H.shaped(g, p['shape'], a0)
        if p.get('bend'): g = H.bend(g, p['bend'])
        g = g.take(np.isin(g.part, (1, 2))); g.strip = 0; r[k[2:]] = write(g, f'{out}/{name}_{k[2:]}', None, None, tris=(1e9, 1150, 260))
    print('head', name, q, r, flush=True)
def fitneck(f, sex): # the throat of the clothes' owner takes the shape that all heads expect
    r = load(REF[sex]); nb = r.part == 1; h = H.ring(sex); v = np.unique(f.tri[f.part == 5]); co = f.co.copy()
    if len(v): d = h(co[v]); e, n, far = H.onto(co[v], r, nb); co[v] -= n * ((e * step(-.055, -.004, d) + .0045 * step(0., .014, d)) * (far < .04))[:, None]
    return move(f, co)
def wear_(P, high=.93): c = P.c; return skin_(P) * c.wide * (c.y > high) * (1 - (c.on('fore hand') if 'fore' in P.o.get('bare', '') else c.on('hand') * 0)) # everything above the belt that is cloth, without the watch
def trousers(P): return D.pants(P) * skin_(P)
def shoes(P, y=.10): return P.c.on('foot calf') * (P.c.y < y)
HEM = dict(f_vest=.92, f_top=.91, f_shirt=.97, f_jumper=.95, f_blazer=.98, f_hoodie=.91, f_strap=.95, f_suit=.87, f_coat=.68, f_sport=1.01, f_leather=.91, m_tee=.87, m_shirt=.89, m_polo=.88, m_henley=.89, m_hoodie=.90, m_denim=.95, m_jumper=.94, m_cardigan=.84, m_argyle=.94, m_track=.92, m_office=1., m_suit=.77, m_sport=.92, m_coat=.63) # where the top ends, in metres above the ground
def split(P, name): # cloth above and below the hem; sleeves always belong to the top, a watch to nothing
    c = P.c; y = HEM[name]; arm = c.on('fore upper hand'); sk = skin_(P) * c.wide; ax = np.abs(c.x); wrist = np.percentile(ax[c.on('fore') > 0], 95); watch = np.maximum(c.on('hand'), c.on('fore') * (ax > wrist - .09)) if 'fore' in P.o.get('bare', '') else 0
    gap = (np.abs(c.x) < .05) * (c.n[..., 2] > .3) * (c.y < .93) * (1 - arm) if name == 'm_coat' else 0; up = np.where((c.y > y) | (arm > 0), 1., 0.) * (1 - gap); return sk * up * (1 - watch), sk * (1 - up) * (1 - arm) * (1 - shoes(P))
def noprint(x, y): return lambda P: (setattr(P, 'c', B.Chart(P.f)), D.erase(P, x, y))
CLOTHES = { # body: whose clothes they are; bare: where they show skin; dyes 0: only in their own colours
    'f_tee': dict(body='Female_Party_02', bare='fore upper torso thigh calf foot', legs=(.05, .70), top=lambda P: wear_(P, .862), low=lambda P: skin_(P) * P.c.wide * (P.c.y < .862) * (P.c.y > .55) * (1 - P.c.on('fore hand'))), 'f_vest': dict(body='Female_Adult_13', bare='fore upper torso'), 'f_top': dict(body='Female_Adult_17', bare='fore upper torso'), 'f_shirt': dict(body='Female_Adult_01', bare='fore torso'), 'f_jumper': dict(body='Female_Adult_02', bare='thigh calf foot torso', legs=(.05, .60)), 'f_blazer': dict(body='Female_Adult_05', bare='foot'), 'f_hoodie': dict(body='Female_Adult_12', bare='thigh calf', legs=(.12, .54), make=noprint((-.16, .16), (1.18, 1.40))),
    'f_strap': dict(body='Female_Party_01', bare='fore upper torso thigh calf', legs=(.40, .74), low=lambda P: trousers(P) * (P.c.y > .55)), 'f_suit': dict(body='Business_Female_01', bare='torso foot'), 'f_coat': dict(body='Medical_Female_02', make=lambda P: D.bits(P, (0, .22), (1.1, 1.45)), paint=f29, bare='torso'), 'f_dress': dict(body='Female_Adult_11', bare='torso thigh calf', legs=(.34, .60), top=lambda P: skin_(P) * P.c.wide * (P.c.y > .60), low=lambda P: skin_(P) * P.c.wide * (P.c.y < .58)), 'f_sport': dict(body='Sports_Female_02', bare='fore upper torso'), 'f_leather': dict(body='Female_Adult_07', bare='torso'),
    'f_kurti': dict(CITY['blr/f26'], make=kurti(C('c08a1e'), .62, K.dots(.0055, .05, C('7a2d1a'))), dyes=0), 'f_salwar': dict(CITY['blr/f32'], make=lambda P: (kurti(C('2f4f7f'), .50, K.dots(.004, .042, C('c9d2dc')), (C('c9a14a'), .018), flare=.05)(P), D.shawl(P, C('d9d2c2'), C('2f4f7f'))), dyes=0), 'f_sari': dict(CITY['blr/f41'], make=lambda P: K.sari(P, C('8f2440'), C('c39a3e'), C('2f5b45'), K.dots(.005, .06, C('d6a94a')), gold=C('c9a14a')), dyes=0), 'f_hanbok': dict(CITY['seoul/f24'], dyes=0),
    'm_tee': dict(body='Male_Adult_09', bare='fore upper', make=noprint((-.17, .17), (1.15, 1.46))), 'm_shirt': dict(body='Male_Adult_11', bare='fore upper'), 'm_polo': dict(body='Male_Adult_01', bare='fore upper calf thigh'), 'm_henley': dict(body='Male_Adult_06', bare='fore'), 'm_hoodie': dict(body='Male_Adult_04'), 'm_denim': dict(body='Male_Adult_12'), 'm_jumper': dict(body='Male_Adult_02'), 'm_cardigan': dict(body='Male_Adult_07'), 'm_argyle': dict(body='Male_Adult_13'), 'm_track': dict(body='Male_Adult_10'),
    'm_office': dict(body='Business_Male_06'), 'm_suit': dict(body='Business_Male_02'), 'm_sport': dict(body='Sports_Male_04', bare='fore upper calf thigh torso'), 'm_coat': dict(CITY['seoul/m33']), 'm_padded': dict(CITY['seoul/m18'], dyes=0),
    'm_chinos': dict(CITY['blr/m35'], make=lambda P: D.legs(P, 'Male_Adult_14'), dyes=0), 'm_kurta': dict(body='Male_Adult_15', bare='foot', top=lambda P: skin_(P) * P.c.wide * (P.c.y > .09), low=lambda P: P.skin * 0), 'm_hanbok': dict(CITY['seoul/m25'], dyes=0),
}
def clothes(name, out):
    sex = name[0]; o = {k: v for k, v in CLOTHES[name].items() if k in ('body', 'bare', 'make', 'paint', 'top', 'low', 'dyes', 'strip')}; o.update(sex=sex, hair=REF[sex], graft=True, face=dict(FACES[sex + '_us']['face'], colour=TONE), tint=BLACK); P = Person(o); P.f = P.f.take(np.isin(P.f.part, (0, 4, 5))); five = np.where(P.f.part == 5)[0]; I = G.islands(P.f.take(P.f.part == 5)) if len(five) else five; loose = np.zeros(len(P.f.tri), bool); loose[five[[(I == k).sum() < 40 for k in I]] if len(five) else five] = True; P.f = P.f.take(~loose); P.f.strip = (P.st.h, G.SW); fitneck(P.f, sex); E = 0; f = P.f; hand = P.c.on('hand') * P.c.wide
    if P.skin[hand > 0].mean() < .75: a = pic(P.bn, 'body_color')[..., :3]; q = blur(hand, 1.5)[..., None]; P.bc = P.bc * (1 - q) + a * np.array(TONE) / np.median(a[hand > 0], 0) * .88 * q; P.skin = np.maximum(P.skin, q[..., 0]); print(name, 'hands by their place') # very dark hands are not found by their colour
    if 'legs' in CLOTHES[name]: # knees are redder than other skin and would pass for cloth
        a = pic(P.bn, 'body_color')[..., :3]; y0, y1 = CLOTHES[name]['legs']; s = blur(a, 2); q = P.c.on('thigh calf foot') * P.c.wide * (P.c.y > y0) * (P.c.y < y1) * (s[..., 0] > s[..., 2] * 1.5) * (lum(s) > .06); q = step(.35, .65, blur(q, 2.5)); P.bc = P.bc * (1 - q[..., None]) + a * np.array(TONE) / np.median(a[q > .9], 0) * .88 * q[..., None]; P.skin = np.maximum(P.skin, q)
    meet(P)
    if (f.part == 4).any(): E = min(P.st.h, int(np.ceil((P.st.y + P.st.row + 2) / 32)) * 32); m = f.part == 4; f.uv[m, :, 1] = 1 - (1 - f.uv[m, :, 1]) * P.st.h / E; P.lids = [{**l, 'uv': np.array([l['uv'][0], 1 - (1 - l['uv'][1]) * P.st.h / E])} for l in P.lids]
    r = write(f, f'{out}/{name}', None, None, strip=E, lids=P.lids, tris=(1e9, 1500, 460)); both = split(P, name) if name in HEM else None; tr = np.clip(both[1] if both and not o.get('low') else o['low'](P) if o.get('low') else trousers(P) * (1 - shoes(P)), 0, 1); tp = np.clip(both[0] if both and not o.get('top') else o['top'](P) if o.get('top') else wear_(P) * (1 - tr), 0, 1); L = lum(P.bc); mid = lambda m: round(float(np.median(L[(m > .6) & (L > 1e-4)])) if (m > .6).sum() > 200 else .2, 4)
    small = lambda a: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).resize((512, 512), Image.BOX)) / 255.
    rgb(srgb(P.bc), f'{out}/{name}_c.webp', 84); rgb(half(P.bnm), f'{out}/{name}_n.webp', 84); grey(np.vstack([small(P.skin), small(tp), small(tr)]), f'{out}/{name}_k.webp', 82)
    if E: rgb(srgb(P.st.c[:E]), f'{out}/{name}_x.webp', 84); n = P.st.n[:E]; rgb(np.asarray(Image.fromarray((np.clip(n, 0, 1) * 255).astype('uint8')).resize((n.shape[1] // 2, n.shape[0] // 2), Image.LANCZOS)) / 255., f'{out}/{name}_y.webp', 84)
    json.dump(dict(strip=E, mid=[mid(tp), mid(tr)], dyes=[int(o.get('dyes', 1) and (m > .6).sum() > 4000) for m in (tp, tr)]), open(f'{out}/{name}.json', 'w')); print('clothes', name, r, 'strip', E, flush=True)
BEARDS = dict(stubble=([MOUSTACHE, JAW, CHIN], .26, 8, 5), moustache=([MOUSTACHE], .95, 4, 2), goatee=([MOUSTACHE, CHIN], .95, 4, 8), short=([MOUSTACHE, JAW, CHIN], .72, 7, 6), full=([MOUSTACHE, MOUSTACHE, JAW, JAW, CHIN], 1.25, 7, 11))
def beards(k, out): # hair on the face as a layer of its own: how light it is, and how dense
    a, full, soft, seed = BEARDS[k]; z = np.zeros((N, N, 3)); t = 1 - beard(a, (0., 0., 0.), full, soft, seed)(None, z + 1)[..., 0]; l = beard(a, (1., 1., 1.), full, soft, seed)(None, z)[..., 0] / np.maximum(t, .02); l = np.where(t > .02, l * .75, .6)
    grey(np.asarray(Image.fromarray((np.clip(np.vstack([np.clip(l / 2.4, 0, 1) ** (1 / 2.2), t]), 0, 1) * 255).astype('uint8')).resize((512, 1024), Image.BOX)) / 255., f'{out}/m_beard_{k}.webp', 84); print('beard', k, flush=True)
def index(out): # what there is, for the game
    t = {k: json.load(open(f'{out}/{k}.json')) for k in CLOTHES if os.path.exists(f'{out}/{k}.json')}; json.dump(dict(heads={k: dict(cards=os.path.exists(f'{out}/{k}_h.webp')) for k in HEADS}, clothes=t), open(f'{out}/mix.json', 'w'), separators=(',', ':'))
if __name__ == '__main__':
    out, kind, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    if kind == 'index': index(out)
    else: [dict(faces=face, heads=head, clothes=clothes, beards=beards)[kind](n, out) for n in names or dict(faces=FACES, heads=HEADS, clothes=CLOTHES, beards=BEARDS)[kind]]
