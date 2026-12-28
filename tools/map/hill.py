# Hills in a city that is flat otherwise: python3 -I tools/map/hill.py <place>.hills.json <name in it> <geo.json> <heights.npy> <hill.json of the place> [picture.png]
# <place>.hills.json: box x0, z0, x1, z1; tops: x, z, level within, blended until this much further out; clear: no trees x, z, radius; climb: streets that go over the hill instead of ending it;
# tall: what the skin takes away is given back to the look of it; rock: bare rock where it is steeper than this (y of the normal); grain: metres between the crowns of its wood as you see it from far away
# geo.json: streets, houses and greens around it (tools/map/around.mjs). heights.npy: metres above the sea every 5 m over the box below (tools/map/dem.py).
# The hill is what rises above a skin stretched over its edge, so it begins at 0 at the streets and houses around it, which stay as they are.
import os, sys, json, heapq, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
spec, me_, geo, dem, out = sys.argv[1:6]; C = json.load(open(spec))[me_]; X0, Z0, X1, Z1 = C['box']; S = 5; TOPS = C['tops']; CLEAR = C.get('clear', []); CLIMB = set(C.get('climb', []))
g = json.load(open(geo)); up = lambda n: bool(n) and n[0] in CLIMB; H = np.load(dem); W, D = (X1 - X0) // S + 1, (Z1 - Z0) // S + 1; assert H.shape == (D, W), H.shape
def raster(draw, k=2):
    im = Image.new('L', (W * k, D * k)); d = ImageDraw.Draw(im); draw(d, lambda p: [((x - X0) / S * k + k / 2, (z - Z0) / S * k + k / 2) for x, z in p], k / S); return nd.maximum_filter(np.asarray(im), k)[k // 2::k, k // 2::k][:D, :W] > 0
def streets(d, f, m):
    for c, fl, ly, n, p, w in g['r']:
        if c <= 8 and not fl & 2 and not up(n): d.line(f(p), fill=255, width=max(1, round((w / 10 + 13) * m)), joint='curve')
def green(d, f, m):
    for k, *r in g['g']:
        if k in (1, 2, 3): d.polygon(f(r[0]), fill=255)
def water(d, f, m):
    for w in g.get('w', []): d.polygon(f(w[0]), fill=255)
road, park, wet = raster(streets), raster(green), nd.binary_dilation(raster(water), iterations=3); at = [(round((t[1] - Z0) / S), round((t[0] - X0) / S)) for t in TOPS]
lab, n = nd.label(~road); inside = np.isin(lab, [lab[p] for p in at]) & ~wet # everything you reach from the tops without crossing a street
houses = [b for b in g["b"] if b[2] < 24]; town = np.zeros((D, W), bool) # where houses stand close together the town goes on
cnt = np.zeros((D, W)); cent = [(sum(q[0] for q in b[4]) / len(b[4]), sum(q[1] for q in b[4]) / len(b[4])) for b in houses]
for x, z in cent:
    i, j = round((x - X0) / S), round((z - Z0) / S)
    if 0 <= i < W and 0 <= j < D: cnt[j, i] += 1
dens = nd.uniform_filter(cnt, 17) * 289; town = nd.binary_dilation(dens > 5, iterations=2); lab, n = nd.label(town); jj, ii = np.mgrid[:D, :W]
for q in range(1, n + 1): # a few pavilions on the top are not a town
    if min(np.hypot(ii[lab == q] * S + X0 - t[0], jj[lab == q] * S + Z0 - t[1]).min() for t in TOPS) < 200 and (lab == q).sum() * 25 < 9000: town[lab == q] = False
big = lambda d, f, m: [d.polygon(f(b[4]), fill=255) for b in houses if abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(b[4], b[4][1:] + b[4][:1]))) > 500]
if CLIMB: k = nd.binary_dilation(raster(big), iterations=3) & (nd.distance_transform_edt(inside & ~town) * S < 130); town |= k # large houses at the foot stay on level ground
region = inside & ~town; region = nd.binary_opening(region, iterations=3); lab, n = nd.label(region); region = np.isin(lab, [lab[p] for p in at]); region = nd.binary_fill_holes(region) & inside & ~wet if CLIMB else region
fill = np.zeros((D, W), bool) # small places enclosed by the hill, the loop at a pavilion say: they and their streets are part of it
if CLIMB:
    lab, n = nd.label(~region); size = np.bincount(lab.ravel()); fill = np.isin(lab, [q for q in range(1, n + 1) if size[q] * 25 < 30000]) & ~wet; region |= fill
region[0] = region[-1] = False; region[:, 0] = region[:, -1] = False
# the skin: heights of the edge, stretched over the inside
edge = nd.gaussian_filter(H, 3); skin = edge.copy(); far = nd.distance_transform_edt(~region, return_indices=True)[1]; idx = nd.distance_transform_edt(region, return_distances=False, return_indices=True); skin[region] = edge[idx[0], idx[1]][region]
for s in (16, 8, 4, 2, 1): # rough first, then finer and finer
    k, m = skin[::s, ::s].copy(), region[::s, ::s]; r = m[1:-1, 1:-1]
    for _ in range(6000 if not CLIMB else 1500): k[1:-1, 1:-1][r] = ((k[:-2, 1:-1] + k[2:, 1:-1] + k[1:-1, :-2] + k[1:-1, 2:]) / 4)[r]
    if s > 1: v = nd.zoom(k, s, order=1, grid_mode=False)[:D, :W]; v = np.pad(v, ((0, D - v.shape[0]), (0, W - v.shape[1])), mode='edge'); skin[region] = v[region]
    else: skin = k
d = nd.distance_transform_edt(region) * S; Q = np.where(region, nd.gaussian_filter(H, 1.0) - skin, 0); Q = np.maximum(Q, 0) * C.get('tall', 1) * np.clip((d - 14) / 40, 0, 1) ** .7
# level ground under the tower
xx, zz = np.meshgrid(np.arange(W) * S + X0, np.arange(D) * S + Z0); free = np.ones((D, W))
for t in TOPS: r = np.hypot(xx - t[0], zz - t[1]); top = float(np.median(Q[r < t[2] + 10])); k = np.clip((r - t[2]) / t[3], 0, 1); free = np.minimum(free, k); k = k * k * (3 - 2 * k); Q = top * (1 - k) + Q * k; print('top', t[:2], round(top, 1), 'above the sea', round(float(H[r < t[2] + 10].max())))
# the park road climbs evenly: its heights are evened out along it, and the slope beside it follows
def way(d, f, m, all=True):
    for c, fl, ly, n, p, w in g['r']:
        m_ = p[len(p) // 2]; i, j = round((m_[0] - X0) / S), round((m_[1] - Z0) / S); lost = c < 9 and 0 <= i < W and 0 <= j < D and fill[j, i]
        if (c == 9 and all or up(n) or lost) and not fl & 2: d.line(f(p), fill=255, width=max(1, round((9 if c == 9 else w / 10 + 5) * m)), joint='curve')
if CLIMB: Q = np.minimum(Q, np.maximum(0, d - 10) * .8) # no cliffs at its foot
wy = raster(way); A = np.where(wy, Q, 0); m = wy.astype(float); kern = np.array([[.5, 1, .5], [1, 1, 1], [.5, 1, .5]])
nb = nd.convolve(m, kern, mode='constant')
for _ in range(320): A = np.where(wy, nd.convolve(A, kern, mode='constant') / np.maximum(nb, 1), 0)
if CLIMB: # and nowhere steeper than a mountain road is
    A[d <= 14] = 0; wr = raster(lambda *a: way(*a, all=False)); heap = [(A[j, i], j, i) for j, i in zip(*np.nonzero(wr))]; heapq.heapify(heap)
    while heap:
        h, j, i = heapq.heappop(heap)
        if h > A[j, i]: continue
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                y, x = j + a, i + b
                if (a or b) and 0 <= y < D and 0 <= x < W and wr[y, x] and A[y, x] > h + .13 * S * np.hypot(a, b) + 1e-6: A[y, x] = h + .13 * S * np.hypot(a, b); heapq.heappush(heap, (A[y, x], y, x))
dw, ix = nd.distance_transform_edt(~wy, return_indices=True); k = np.clip(1 - (dw * S - (6 if CLIMB else 4)) / (44 if CLIMB else 26), 0, 1); k = k * k * (3 - 2 * k) * free; Q = Q * (1 - k) + A[ix[0], ix[1]] * k
Q = nd.gaussian_filter(Q, .8) * (d > 14)
Q[Q < .05] = 0; cm = np.round(Q[::2, ::2] * 100).astype(int); print('highest', Q.max(), 'area', region.sum() * 25 / 1e4, 'ha')
gy, gx = np.gradient(Q, S); sl = np.degrees(np.arctan(np.hypot(gx, gy))); print('slope median', np.median(sl[region]), '95%', np.percentile(sl[region], 95), 'most', sl.max())
ins = [(b, c) for b, c in zip(houses, cent) if X0 < c[0] < X1 and Z0 < c[1] < Z1 and Q[round((c[1] - Z0) / S), round((c[0] - X0) / S)] > .5]; print('houses on it', len(ins), sorted((round(Q[round((c[1] - Z0) / S), round((c[0] - X0) / S)]), b[3][0] if b[3] else '') for b, c in ins)[-30:])
# where a tunnel begins at a street: [x, z, direction into it x, z, width, name]
end, tub, seen = {}, [], set()
for c, fl, ly, n, p, w in g['r']:
    k = (tuple(p[0]), tuple(p[-1]))
    if k in seen: continue
    seen.add(k)
    for a in k: end.setdefault((round(a[0], 1), round(a[1], 1)), []).append((c, fl))
    if fl & 2 and c <= (5 if CLIMB else 4) and sum(np.hypot(u[0] - v[0], u[1] - v[1]) for u, v in zip(p, p[1:])) > 100: tub += [(p, n, w), (p[::-1], n, w)]
mouths = []
for p, n, w in tub:
    e = end[(round(p[0][0], 1), round(p[0][1], 1))]; q = next((q for q in p[1:] if np.hypot(q[0] - p[0][0], q[1] - p[0][1]) > 12), p[-1]); l = np.hypot(q[0] - p[0][0], q[1] - p[0][1])
    if sum(f & 2 > 0 for c, f in e) == 1 and any(not f & 2 and c <= 5 for c, f in e) and X0 < p[0][0] < X1 and Z0 < p[0][1] < Z1 and Q[max(0, round((p[0][1] - Z0) / S) - 40):round((p[0][1] - Z0) / S) + 40, max(0, round((p[0][0] - X0) / S) - 40):round((p[0][0] - X0) / S) + 40].max() > 3: mouths.append([round(p[0][0], 1), round(p[0][1], 1), round(float(q[0] - p[0][0]) / float(l), 4), round(float(q[1] - p[0][1]) / float(l), 4), w / 10, n[0] if n else ''])
print('tunnels', mouths)
flat = cm.flatten(); o = {'id': me_, 'mouths': mouths, 'clear': [t[:3] for t in TOPS] + CLEAR, 'x': X0, 'z': Z0, 's': 2 * S, 'w': cm.shape[1], **{k: C[k] for k in ('rock', 'grain') if k in C}, 'd': [int(flat[0])] + [int(v) for v in np.diff(flat)]}
have = json.load(open(out)) if os.path.exists(out) else []; have = have if isinstance(have, list) else [{'id': 'namsan', **have, 'clear': [have['top']] + have['clear']}]; json.dump([h for h in have if h['id'] != me_] + [o], open(out, 'w'), separators=(',', ':'), ensure_ascii=False)
if len(sys.argv) > 6:
    Z = 3 if W < 400 else 1.5; v = np.clip(Q / Q.max(), 0, 1); im = np.stack([60 + 195 * v, 90 + 120 * v, 60 + 60 * v], -1); im[road] = [230, 230, 230]; im[town & ~road] = [150, 110, 100]; im = Image.fromarray(im.astype('uint8')).resize((int(W * Z), int(D * Z)), 0); q = ImageDraw.Draw(im); f = lambda p: [((x - X0) / S * Z, (z - Z0) / S * Z) for x, z in p]
    for b in houses: q.polygon(f(b[4]), outline=(20, 20, 20))
    for c, fl, ly, n, p, w in g['r']:
        q.line(f(p), fill=(255, 0, 255) if fl & 2 else (255, 230, 0) if c == 9 else (0, 200, 255) if c > 9 else (90, 90, 90))
    im.save(sys.argv[6])
