# Motion clips -> one compact file. Run: bl/bin/python clips.py <src dir> <out dir> <m|f>
# Each frame stores, for 53 bones, the bone's rotation relative to its parent (int16 quaternion) plus the hip position.
import bpy, sys, json, math, struct
import numpy as np
from mathutils import Matrix, Quaternion, Vector
sys.path.insert(0, __file__.rsplit('/',1)[0])
from cast import clips
src, out, g = sys.argv[-3:]
SIDE=['Clavicle','UpperArm','Forearm','Hand']+[f'Finger{a}{b}' for a in range(5) for b in ('','1','2')]
CORE=['Pelvis','Spine','Spine1','Spine2','Neck','Head']+[f'{s} {n}' for s in 'LR' for n in SIDE]+[f'{s} {n}' for s in 'LR' for n in ('Thigh','Calf','Foot','Toe0')]
C=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))   # Blender Z-up -> Y-up
def rigid(m):
    l,q,s=m.decompose(); return l,q
meta={}; blob=[]; off=0
for name,(path,fps,maxs,loop) in clips(g).items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.ops.import_scene.fbx(filepath=f'{src}/{g}_{name}.fbx')
    except Exception as e: print('FAIL',name,e); continue
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; sc=bpy.context.scene
    f0,f1=[int(round(x)) for x in arm.animation_data.action.frame_range]
    n=f1-f0; dur=n/30; end=min(dur,maxs) if maxs else dur
    nf=max(2,int(round(end*fps))) + (0 if loop and end==dur else 1)
    pose=np.zeros((nf,len(CORE)+1,4)); hip=np.zeros((nf,3))
    for i in range(nf):
        t=f0+i*30/fps; sc.frame_set(int(t),subframe=t-int(t))
        l,q=rigid(C@arm.matrix_world); hip[i]=l; pose[i,0]=(q.x,q.y,q.z,q.w)
        for j,b in enumerate(CORE):
            pb=arm.pose.bones['Bip01 '+b]
            m=pb.matrix if pb.parent is None else pb.parent.matrix.inverted()@pb.matrix
            q=m.decompose()[1]; pose[i,j+1]=(q.x,q.y,q.z,q.w)
    # straight-line travel becomes a speed; the rest of the hip motion stays
    vel=[0,0]
    if path.startswith('all_animations_max_motextr_xy/'):
        sc.frame_set(f0); a=(C@arm.matrix_world).translation.copy(); sc.frame_set(f1); b=(C@arm.matrix_world).translation.copy()
        vel=[(b.x-a.x)/dur,(b.z-a.z)/dur]
        for i in range(nf): hip[i,0]-=vel[0]*i/fps; hip[i,2]-=vel[1]*i/fps
    if loop: hip[:,0]-=hip[:,0].mean(); hip[:,2]-=hip[:,2].mean()
    # clips that were cut short, or do not quite meet: ease the tail into the first frame
    if loop:
        k=min(int(fps*0.8),nf//3); gap=np.abs(pose[-1]-pose[0]).max()
        if end<dur or gap>0.15:
            for a in range(k):
                w=(a+1)/(k+1); w=w*w*(3-2*w); i=nf-k+a
                s=np.sign((pose[i]*pose[0]).sum(-1,keepdims=True)); pose[i]=pose[i]*(1-w)+pose[0]*s*w
                hip[i]=hip[i]*(1-w)+hip[0]*w
    for i in range(1,nf):
        s=np.sign((pose[i]*pose[i-1]).sum(-1,keepdims=True)); s[s==0]=1; pose[i]*=s
    pose/=np.linalg.norm(pose,axis=-1,keepdims=True)
    q=np.round(pose*32767).astype('<i2').tobytes(); h=np.round(hip*8000).clip(-32767,32767).astype('<i2').tobytes()
    meta[name]=dict(n=nf,fps=fps,loop=loop,q=off,h=off+len(q),v=[round(x,4) for x in vel],y=round(float(hip[:,1].mean()),4)); blob+=[q,h]; off+=len(q)+len(h)
    print(name,nf,fps,'v',[round(x,2) for x in vel],'hip',[round(float(x),2) for x in hip[0]],flush=True)
open(f'{out}/clips_{g}.bin','wb').write(b''.join(blob))
json.dump(dict(bones=['']+CORE,clips=meta),open(f'{out}/clips_{g}.json','w'),separators=(',',':'))
