# source figures (Microsoft Rocketbox, MIT) -> <work>/fbx/<figure>.fbx and <work>/tex/<figure>/*.png at 1024 px; a large TGA is thrown away at once. No Blender.
#   python -I get.py <work> list            every figure there is, with its size
#   python -I get.py <work> <figure> ...    about 6 MB each on disk; the pictures that come through the line are 25 to 160 MB each before compression
import json, os, sys, subprocess, re
from PIL import Image
W = sys.argv[1]; RAW = 'https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/'; TREE = 'https://api.github.com/repos/microsoft/Microsoft-Rocketbox/git/trees/master?recursive=1'; [os.makedirs(f'{W}/{d}', exist_ok=True) for d in ('fbx', 'tex', 'tmp', 'npz')]
curl = lambda url, to: subprocess.run(['curl', '-sS', '--fail', '--compressed', '-A', 'asset-fetch', '-m', '120', '-o', to, url]).returncode
if not os.path.exists(W + '/tree.json') and curl(TREE, W + '/tree.json'): sys.exit('no list of files')
F, X = {}, {}
for e in json.load(open(W + '/tree.json'))['tree']:
    p = e['path']; q = p.split('/')
    if not p.startswith('Assets/Avatars/') or len(q) < 6: continue
    if q[4] == 'Textures' and p.lower().endswith(('.tga', '.png', '.jpg')): F.setdefault(q[3], []).append((p, e.get('size', 0)))
    if q[4] == 'Export' and p.lower().endswith('.fbx') and 'facial' not in p.lower(): X[q[3]] = p
if sys.argv[2:] == ['list']: [print(n, round(sum(s for _, s in F.get(n, [])) / 1e6), 'MB of pictures') for n in sorted(X)]; sys.exit()
for n in sys.argv[2:]:
    if n not in X: print('there is no', n); continue
    d = f'{W}/tex/{n}'; os.makedirs(d, exist_ok=True); fbx = f'{W}/fbx/{n}.fbx'
    if not os.path.exists(fbx) and curl(RAW + X[n], fbx): print('FAIL', X[n]); continue
    for p, _ in sorted(set(F.get(n, []))):
        b = os.path.basename(p).lower(); m = re.match(r'[mf]\d+(?:_[a-z])?_(.+)\.\w+$', b); k = m.group(1) if m else b.rsplit('.', 1)[0]; o = f'{d}/{k}.png'; tmp = f'{W}/tmp/{os.getpid()}.' + p.rsplit('.', 1)[1]
        if 'specular' in k or os.path.exists(o): continue
        if curl(RAW + p, tmp): print('FAIL', p, flush=True); continue
        im = Image.open(tmp); im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') and 'opacity' in k else 'RGB'); s = min(1024, im.width); im.resize((s, s * im.height // im.width), Image.LANCZOS).save(o, compress_level=3); os.remove(tmp)
    print(n, sorted(os.listdir(d)), flush=True)
