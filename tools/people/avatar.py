# One Rocketbox avatar -> <id>.bin (mesh, 3 levels of detail, skeleton) + colour, normal and hair textures.
# Run: bl/bin/python avatar.py <src dir> <out dir> <id> [<id> ...]
import bpy, sys, json, os, glob
import numpy as np
from mathutils import Matrix
from PIL import Image
src,out=sys.argv[1:3]
ids=sys.argv[3:]
C=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
def find(i,n):
    g=glob.glob(f'{src}/{i}/{n}.*'); return Image.open(g[0]) if g else None
def order(arm):
    L=[]
    def go(b): L.append(b.name); [go(c) for c in b.children]
    [go(b) for b in arm.data.bones if b.parent is None]; return L
for i in ids:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=f'{src}/{i}/model.fbx')
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    ms=[o for o in bpy.data.objects if o.type=='MESH']; me=max(ms,key=lambda o:len(o.data.vertices))
    names=order(arm); idx={n:k+1 for k,n in enumerate(names)}; idx['Bip01']=0
    W=C@arm.matrix_world; rest=[W]+[W@arm.data.bones[n].matrix_local for n in names]
    par=[-1]+[idx[arm.data.bones[n].parent.name] if arm.data.bones[n].parent else 0 for n in names]
    rig=[]
    for k,m in enumerate(rest):
        l,q,s=m.decompose(); rig.append((l,q))
    bones=[]
    for k,(l,q) in enumerate(rig):
        if par[k]<0: lp,lq=l,q
        else:
            pl,pq=rig[par[k]]; lp=pq.inverted()@(l-pl); lq=pq.inverted()@q
        inv=(Matrix.Translation(l)@q.to_matrix().to_4x4()).inverted()
        bones.append(dict(n=(['Bip01']+names)[k].replace('Bip01 ',''),p=par[k],t=[round(x,5) for x in lp],r=[round(x,5) for x in (lq.x,lq.y,lq.z,lq.w)],i=[round(inv[r][c],5) for r in range(3) for c in range(4)]))
    # material -> part: 0 body/head atlas, 1 hair and lashes
    mats=[m.name.lower() for m in me.data.materials]
    for mod in list(me.modifiers): me.modifiers.remove(mod)
    MW=C@me.matrix_world
    def collapse(gname,lod):
        n=gname
        if n not in idx: return 0
        if lod>=1 and ('Eye' in n or 'M' in n.split(' ')[-1][:1] and n!='Bip01 Head' or any(x in n for x in ('Mouth','Lip','lip','Cheek','brow','Caninus','Masseter'))): n='Bip01 Head'
        if lod>=2 and 'Finger' in n: n=n.split(' Finger')[0]+' Hand'
        return idx[n]
    lods=[]; blob=[]; off=0
    ntri=sum(len(p.vertices)-2 for p in me.data.polygons)
    for lod,target in enumerate((1e9,2600,700)):
        ob=me.copy(); ob.data=me.data.copy(); bpy.context.collection.objects.link(ob); ob.parent=None; ob.matrix_world=Matrix.Identity(4)
        if ntri>target:
            m=ob.modifiers.new('d','DECIMATE'); m.ratio=target/ntri; m.use_collapse_triangulate=True
        dg=bpy.context.evaluated_depsgraph_get(); d=ob.evaluated_get(dg).to_mesh(); d.calc_loop_triangles()
        nv=len(d.vertices); nl=len(d.loops)
        co=np.empty(nv*3); d.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        cn=np.array([l.vector[:] for l in d.corner_normals]) if lod==0 else np.array([d.vertices[l.vertex_index].normal[:] for l in d.loops])
        uv=np.empty(nl*2); d.uv_layers.active.data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
        lv=np.empty(nl,int); d.loops.foreach_get('vertex_index',lv)
        M=np.array(MW); P=co@M[:3,:3].T+M[:3,3]; R=M[:3,:3]/np.linalg.norm(M[:3,0]); N=cn@R.T; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-6)
        J=np.zeros((nv,4),np.uint8); Wt=np.zeros((nv,4))
        gn=[g.name for g in ob.vertex_groups]
        for v in d.vertices:
            acc={}
            for g in v.groups:
                b=collapse(gn[g.group],lod); acc[b]=acc.get(b,0)+g.weight
            top=sorted(acc.items(),key=lambda x:-x[1])[:4] or [(0,1)]; s=sum(w for _,w in top) or 1
            for k,(b,w) in enumerate(top): J[v.index,k]=b; Wt[v.index,k]=w/s
        tri=[[],[]]; key={}; vv=[]
        for t in d.loop_triangles:
            mn=mats[t.material_index]; part=1 if 'opacity' in mn else 0; head='head' in mn
            r=[]
            for l in t.loops:
                u,w=uv[l]; 
                if part==0: u=(u%1.0 if not 0<=u<=1 else u)*0.5+(0.5 if head else 0); w=w%1.0 if not 0<=w<=1 else w
                k=(int(lv[l]),part,round(u,4),round(w,4))
                if lod==0: k+=tuple(int(x) for x in np.round(N[l]*20))
                if k not in key: key[k]=len(vv); vv.append((lv[l],u,w,N[l]))
                r.append(key[k])
            tri[part].append(r)
        ii=np.array([v[0] for v in vv]); PP=P[ii]; UU=np.array([[v[1],1-v[2]] for v in vv]); NN=np.array([v[3] for v in vv])
        lo=PP.min(0); hi=PP.max(0); sc=(hi-lo).max()
        w8=np.round(Wt[ii]*255).astype(int); w8[:,0]+=255-w8.sum(1)
        parts=[np.round((PP-lo)/sc*65535).astype('<u2'),np.round(np.clip(UU,0,1)*65535).astype('<u2'),np.round(NN*127).astype('i1'),J[ii].astype('u1'),w8.astype('u1'),np.array(tri[0]+tri[1],'<u2').reshape(-1)]
        rec=dict(v=len(vv),i=[len(tri[0])*3,len(tri[1])*3],lo=[round(float(x),5) for x in lo],sc=round(float(sc),6),o=[])
        for p in parts:
            b=p.tobytes(); b+=b'\0'*(-len(b)%4); rec['o'].append(off); blob.append(b); off+=len(b)
        lods.append(rec)
    head=json.dumps(dict(id=i,bones=bones,lods=lods),separators=(',',':')).encode(); head+=b' '*(-len(head)%4)
    open(f'{out}/{i}.bin','wb').write(np.array([len(head)],'<u4').tobytes()+head+b''.join(blob))
    # textures
    body,hd=find(i,'body_color'),find(i,'head_color'); assert not body or hd,i+': no head_color (some sources call it *_head_color_a)'
    if body:
        at=Image.new('RGB',(2048,1024)); at.paste(body.convert('RGB').resize((1024,1024),Image.LANCZOS),(0,0)); at.paste(hd.convert('RGB').resize((1024,1024),Image.LANCZOS),(1024,0)); at.save(f'{out}/{i}_c.webp',quality=84,method=6)
        bn,hn=find(i,'body_normal'),find(i,'head_normal')
        at=Image.new('RGB',(1024,512),(128,128,255)); 
        if bn: at.paste(bn.convert('RGB').resize((512,512),Image.LANCZOS),(0,0))
        if hn: at.paste(hn.convert('RGB').resize((512,512),Image.LANCZOS),(512,0))
        at.save(f'{out}/{i}_n.webp',quality=86,method=6)
        op=find(i,'opacity_color')
        if op: op.convert('RGBA').resize((512,512),Image.LANCZOS).save(f'{out}/{i}_h.webp',quality=82,method=6,exact=True)
    print(i,'bones',len(bones),mats,[(l['v'],[x//3 for x in l['i']]) for l in lods],'h',round(hi[1]-lo[1],2),'hip',bones[0]['t'],os.path.getsize(f'{out}/{i}.bin')//1024,'KB',flush=True)
