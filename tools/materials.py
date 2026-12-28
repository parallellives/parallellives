# Street and building surfaces: CC0 scans from Poly Haven and ambientCG -> two WebP files per layer:
#   <name>_a.webp colour (with a little baked occlusion), <name>_b.webp  R,G = normal, B = roughness
import json,os,sys,urllib.request,zipfile,io,concurrent.futures as cf
import numpy as np
from PIL import Image
CACHE=sys.argv[1]; OUT=sys.argv[2]
L=[ # name, source, size to store, metres per tile (None = ask the library), desaturate, gain
 ('asphalt','ac:Asphalt031',1024,3.2,.8,.72),('slabs','concrete_pavement',1024,None,.72,1.28),('granite','granite_tile_03',1024,None,.5,1.35),('setts','cobblestone_pavement',1024,None,.35,1.25),
 ('brick_red','red_brick',1024,None,.1,1.1),('brick_dark','red_brick_03',1024,None,.15,1.05),('brick_buff','yellow_brick',1024,None,.2,1.15),('brick_pale','white_sandstone_bricks_03',1024,None,.35,1.1),
 ('ashlar','sandstone_blocks_08',1024,None,.35,1.15),('plaster','ac:PaintedPlaster017',1024,3.0,1,1),('concrete','concrete_wall_008',1024,None,.5,1.1),('cladding','marble_01',1024,None,.35,1.1),
 ('ribbed','corrugated_iron_02',512,None,.8,1.4),('planks','wood_planks',1024,None,.2,1.1),('parquet','herringbone_parquet',1024,None,.15,1.1),('tiles','ac:Tiles133A',512,1.5,1,1),
 ('slate','grey_roof_01',1024,None,.6,1.3),('clay','clay_roof_tiles_02',512,None,.15,1),('grass','ac:Grass004',1024,2.2,.1,1.15),('sand','ac:Ground054',512,2.5,.1,1),
 ('carpet','ac:Carpet015',512,1.5,1,1),('smooth',None,256,2.0,0,1)]
UA={'User-Agent':'texture-fetch/1.0'}
ph=json.load(open(f'{CACHE}/../ph_tex.json'))
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=50).read()
def one(a):
    name,src,size,tile,des,gain=a
    if src is None:
        r=np.random.default_rng(3); n=r.normal(0,1,(size,size))
        col=np.full((size,size,3),250.)+n[...,None]*1.2; b=np.zeros((size,size,3)); b[...,:2]=128+r.normal(0,1.2,(size,size,2)); b[...,2]=128+n*3
        Image.fromarray(col.clip(0,255).astype('u1')).save(f'{OUT}/{name}_a.webp',quality=80); Image.fromarray(b.clip(0,255).astype('u1')).save(f'{OUT}/{name}_b.webp',quality=90); return name,tile
    d=f'{CACHE}/{name}'; os.makedirs(d,exist_ok=True); im={}
    if src.startswith('ac:'):
        z=f'{d}/a.zip'
        if not os.path.exists(z): open(z,'wb').write(get(f'https://ambientcg.com/get?file={src[3:]}_1K-JPG.zip'))
        zf=zipfile.ZipFile(z)
        for k,s in (('c','_Color'),('n','_NormalGL'),('r','_Roughness'),('o','_AmbientOcclusion')):
            m=[x for x in zf.namelist() if s in x]; 
            if m: im[k]=Image.open(io.BytesIO(zf.read(m[0])))
    else:
        if not os.path.exists(f'{d}/files.json'): open(f'{d}/files.json','wb').write(get('https://api.polyhaven.com/files/'+src))
        fj=json.load(open(f'{d}/files.json'))
        for k,ks in (('c',('Diffuse','diff','col_01','Color')),('n',('nor_gl',)),('r',('Rough','rough')),('o',('AO','ao'))):
            q=[x for x in ks if x in fj]
            if not q: continue
            u=fj[q[0]]['1k']['jpg']['url']; p=f'{d}/{k}.jpg'
            if not os.path.exists(p): open(p,'wb').write(get(u))
            im[k]=Image.open(p)
        if tile is None: tile=round(ph[src]['dimensions'][0]/1000,3) if ph[src].get('dimensions') else 2.0
    f=lambda k,m: np.asarray(im[k].convert(m).resize((size,size),Image.LANCZOS),float)
    c=f('c','RGB'); g=c.mean(-1,keepdims=True); c=c*(1-des)+g*des
    if 'o' in im: c*=0.55+0.45*f('o','L')[...,None]/255
    c=c*gain
    b=np.zeros((size,size,3)); b[...,:2]=f('n','RGB')[...,:2]; b[...,2]=f('r','L') if 'r' in im else 200
    Image.fromarray(c.clip(0,255).astype('u1')).save(f'{OUT}/{name}_a.webp',quality=80,method=6); Image.fromarray(b.clip(0,255).astype('u1')).save(f'{OUT}/{name}_b.webp',quality=82,method=6)
    return name,tile,[int(x) for x in c.reshape(-1,3).mean(0)]
with cf.ThreadPoolExecutor(12) as ex: res=list(ex.map(one,L))
json.dump([[r[0],r[1]] for r in res],open(f'{OUT}/layers.json','w'))
for r in res: print(*r, os.path.getsize(f'{OUT}/{r[0]}_a.webp')//1024, os.path.getsize(f'{OUT}/{r[0]}_b.webp')//1024)
