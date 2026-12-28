# Heights above the sea every 5 m for tools/map/hill.py: python3 -I tools/map/dem.py <folder with z14 tiles x_y.png> <lon0> <lat0> <x0> <z0> <x1> <z1> <out.npy>
# Tiles: https://s3.amazonaws.com/elevation-tiles-prod/terrarium/14/<x>/<y>.png (Mapzen terrain tiles, see SOURCES.md). lon0, lat0: origin in the place's index.json
import sys, os, math, numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
d, lon0, lat0, x0, z0, x1, z1, out = sys.argv[1], *map(float, sys.argv[2:8]), sys.argv[8]
T = {tuple(map(int, f[:-4].split('_'))): np.asarray(Image.open(os.path.join(d, f)).convert('RGB')).astype(float) for f in os.listdir(d) if f.endswith('.png') and f[0].isdigit()}
xs, ys = sorted({k[0] for k in T}), sorted({k[1] for k in T}); G = np.block([[T[x, y][..., 0] * 256 + T[x, y][..., 1] + T[x, y][..., 2] / 256 - 32768 for x in xs] for y in ys])
X, Z = np.meshgrid(np.arange(x0, x1 + 1, 5), np.arange(z0, z1 + 1, 5)); lon = lon0 + X / (111320 * math.cos(math.radians(lat0))); lat = np.radians(lat0 - Z / 110990); n = 2 ** 14
px = ((lon + 180) / 360 * n - xs[0]) * 256 - .5; py = ((1 - np.log(np.tan(lat) + 1 / np.cos(lat)) / math.pi) / 2 * n - ys[0]) * 256 - .5; np.save(out, map_coordinates(G, [py, px], order=1).astype('f4'))
