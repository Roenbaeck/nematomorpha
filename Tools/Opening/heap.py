"""Drops Elin's sweatshirt, and keeps how it comes to lie in heap.npz, from which furniture.py builds it.

It is sewn from flat pieces like the one in Tools/Evening/sleeves.py, with a hood, laid on its back in
the air, let go and pushed together from the hem, as if a foot had moved it. One sleeve is drawn
halfway into itself and the other all the way into the body, because she pulled it off inside out.

    blender -b --factory-startup -P Tools/Opening/heap.py

It takes about a minute and is needed only when the fall itself changes. In heap.npz a metre is 20000.
x across the chest, y from the hem to the hood, z up from what it lies on.
"""
from pathlib import Path
import math, time, bpy
import numpy as np
from math import sin, cos, pi
W=.255;NECK=.088;PIT=.335;TOP=.570;SLOPE=.040;ACROSS=36;LOW=24;HIGH=17   # half widths, heights, cells
HOOD=.300;DEEP=.215                                                                 # its height, and from the back of the head to the face
LONG=.50;FOLD=(.035,.270)                                                           # a sleeve, and where each one turns into itself
def smooth(a,b,x):
    k=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return k*k*(3-2*k)
pts=[];quads=[]
def add(p):pts.append(np.asarray(p,float));return len(pts)-1
def weave(I):
    I=np.asarray(I)
    quads.extend(np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4).tolist())
def body(front):
    P=np.zeros((LOW+HIGH+1,ACROSS+1,3));xi=np.linspace(-1,1,ACROSS+1);x=abs(xi)*W
    k=np.clip(x/NECK,0,1);top=np.where(x<NECK,TOP-(.070 if front else .018)*np.sqrt(np.maximum(0,1-k**2.4)),TOP-SLOPE*(x-NECK)/(W-NECK))
    for j in range(len(P)):
        y=PIT*j/LOW if j<=LOW else PIT+(top-PIT)*(j-LOW)/HIGH
        wide=W-.012*sin(pi*max(0,j-LOW)/HIGH);belly=.034*np.sqrt(1-xi**2*.9999)+.004
        P[j]=np.stack([xi*wide,y+0*xi,(1 if front else -1)*belly],-1)
    return P
def garment():
    """Grids of points: front, back, hood, and for each sleeve its upper and its lower half."""
    f,b=body(True),body(False);F=np.zeros(f.shape[:2],int);B=F.copy()
    for j,i in np.ndindex(F.shape):
        F[j,i]=add(f[j,i]);sewn=(i in(0,ACROSS) and j<=LOW) or (j==LOW+HIGH and abs(f[j,i,0])>NECK-.001)
        if sewn:B[j,i]=F[j,i];pts[F[j,i]][2]=0
        else:B[j,i]=add(b[j,i])
    weave(F);weave(B[:,::-1])
    # The hood stands on the neck, from the middle of the front round the back to the middle again.
    n=[i for i in range(ACROSS+1) if abs(f[-1,i,0])<=NECK+.001];mid=n[len(n)//2]
    ring=[F[-1,i] for i in range(mid,n[-1]+1)]+[B[-1,i] for i in range(n[-1]-1,n[0],-1)]+[F[-1,i] for i in range(n[0],mid+1)]
    N=len(ring)-1;rows=22;H=np.zeros((rows+1,N+1),int);H[0]=ring;u=np.linspace(-1,1,N+1)
    for j in range(1,rows+1):
        t=j/rows;a=.105*(1-smooth(.55,1.,t))+.0015;low=.040+.075*smooth(.5,1.,t);open_=pi*(.99-.30*sin(pi*min(1,t*1.1))**.7)
        q=np.linspace(0,open_,400);line=np.stack([a*np.sin(q),-low*np.cos(q)],-1);s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))])
        size=(DEEP-.030*(1-smooth(0,.35,t)))/s[-1];s/=s[-1]
        for i,v in enumerate(u):
            if j==rows and i>N//2:H[j,i]=H[j,N-i];continue
            x,z=np.interp(abs(v),s,line[:,0])*size,np.interp(abs(v),s,line[:,1])*size
            base=pts[ring[i]];k=smooth(0,.30,t);y=TOP-.02+HOOD*t
            H[j,i]=add([(1-k)*base[0]-k*np.sign(v)*x,(1-k)*(base[1]+HOOD*t)+k*y,(1-k)*base[2]+k*(z+low*size)])
    weave(H)
    sleeves=[]
    for side,fold in zip((-1,1),FOLD):
        e=0 if side<0 else ACROSS;K=round(LONG/.0145);near=F[LOW:,e];far=B[LOW:,e];a0,a1=f[LOW,e],f[-1,e];angle=math.radians(38 if side>0 else 8);d=np.array([side*cos(angle),-sin(angle),0]);up=np.array([side*sin(angle),cos(angle),0])
        grids=[]
        for half,z_ in ((near,1),(far,-1)):
            S=np.zeros((HIGH+1,K+1),int);S[:,0]=half
            for k in range(1,K+1):
                l=k*LONG/K;inner=l>fold;at=fold-abs(l-fold);own=.5*(.225-.105*smooth(-.05,1.,l/LONG)-.022*smooth(.86,.90,l/LONG))
                # Where it runs back inside it has to be narrower than what is round it.
                if inner:own=min(own,.5*(.225-.105*smooth(-.05,1.,at/LONG))-.012*min(1,(l-fold)/.02)) if at>0 else min(own,.080)
                c=(a0+a1)/2*[1,1,0]+d*at
                for i in range(HIGH+1):
                    v=2*i/HIGH-1
                    if i in(0,HIGH) and z_<0:S[i,k]=grids[0][i,k];continue
                    p=c+up*own*v;edge=np.array([*(a0+(a1-a0)*i/HIGH)[:2],0]);q=max(smooth(0,.09,at),smooth(0,.05,l-fold))
                    p=(1-q)*(edge+d*at+0)+q*p;p[2]=z_*(.0075 if inner else .021)*math.sqrt(max(0,1-v*v));S[i,k]=add(p)
            grids.append(S);weave(S if side*z_>0 else S[::-1])
        sleeves.append(grids)
    return F,B,H,sleeves
F,B,H,sleeves=garment();P=np.array(pts)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def thing(name,p,q):
    m=bpy.data.meshes.new(name);m.from_pydata(np.asarray(p).tolist(),[],q);m.update();o=bpy.data.objects.new(name,m);scene.collection.objects.link(o);return o
def solid(o,friction,thick=.003):
    o.modifiers.new('c','COLLISION');c=o.collision;c.thickness_outer=thick;c.thickness_inner=.02;c.cloth_friction=friction;c.damping=.8
floor=thing('Blanket',[(-2,-2,0),(2,-2,0),(2,2,0),(-2,2,0)],[(0,1,2,3)]);solid(floor,25)
def settle(start,rest,frames,pinned=None,goal=None,ball=None,stiff=28.):
    """One stretch of its fall. Pinned points move to their goal over two thirds of the time."""
    o=thing('Sweatshirt',rest,quads);o.shape_key_add(name='Basis');s=o.shape_key_add(name='start');s.data.foreach_set('co',np.asarray(start).ravel());s.value=1
    if pinned is not None:
        g=o.vertex_groups.new(name='pin');g.add([int(i) for i in pinned],1.,'REPLACE')
        s=o.shape_key_add(name='go');q=np.array(rest);q[pinned]+=goal;s.data.foreach_set('co',q.ravel())
        s.value=0;s.keyframe_insert('value',frame=1);s.value=1;s.keyframe_insert('value',frame=int(frames*.66))
    m=o.modifiers.new('cloth','CLOTH');c=m.settings;c.quality=7;c.mass=.25;c.tension_stiffness=c.compression_stiffness=25;c.shear_stiffness=8;c.bending_stiffness=stiff;c.air_damping=1.5
    c.tension_damping=c.compression_damping=8;c.shear_damping=5;c.bending_damping=.8;c.rest_shape_key=o.data.shape_keys.key_blocks['Basis']
    if pinned is not None:c.vertex_group_mass='pin';c.pin_stiffness=5
    k=m.collision_settings;k.collision_quality=4;k.distance_min=.003;k.use_self_collision=True;k.self_distance_min=.0045;k.self_friction=8
    m.point_cache.frame_start=1;m.point_cache.frame_end=frames
    if ball is not None:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,radius=1,location=ball[0]);b=bpy.context.object;b.scale=ball[1];solid(b,2,.004)
    for f in range(1,frames+1):scene.frame_set(f)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();q=np.empty(len(rest)*3);e.vertices.foreach_get('co',q)
    bpy.data.objects.remove(o)
    if ball is not None:bpy.data.objects.remove(b)
    return q.reshape(-1,3)
start=time.time();P+=[0,0,.05];rest=P.copy()
# The neck stays where it is while the hem is pushed towards it, more on one side, and the top of the
# hood is laid down. A ball keeps the hood open until everything else has come to rest.
n=H.shape[1]//2;neck=[*B[-1,14:23]];hem=[*F[0],*B[0,1:-1]];crown=[*H[-1,n-2:n+1]];brow=[H[-1,0]]
x=rest[hem,0];goal=[np.tile([0,0,-.030],(len(neck),1)),np.stack([-.24*x+.07,.20-.16*x+.03*np.sin(x*9+1.6),-.022-(rest[hem,2]-.05)*.5],-1),
    np.stack([0*rest[crown,0]+.02,0*rest[crown,0],.012-rest[crown,2]],-1),[[.02,.04,.09-rest[brow[0],2]]]]
ball=((.01,TOP+.160,.062),(.084,.112,.050))
P=settle(P,rest,45,np.array(neck+hem+crown+brow),np.concatenate(goal),ball)
P=settle(P,rest,30,None,None,ball)
P=settle(P,rest,12)
# The point of the hood was held by a few threads and has puckered there. It evens out by itself in time.
Q=np.array(quads);link=np.unique(np.sort(np.concatenate([Q[:,[k,(k+1)%4]] for k in range(4)]),1),axis=0);much=np.zeros(len(P));much[H.ravel()]=np.repeat(smooth(13,20,np.arange(len(H))),H.shape[1])
for _ in range(14):
    total,count=np.zeros_like(P),np.zeros(len(P))
    for k in (0,1):np.add.at(total,link[:,k],P[link[:,1-k]]);np.add.at(count,link[:,k],1)
    P+=(total/count[:,None]-P)*(much*.5)[:,None]
print('settled',len(P),'points',round(time.time()-start,1),'s, from',P.min(0).round(3),'to',P.max(0).round(3))
def pack(I):return np.round(P[I]*20000).astype('<i2')
np.savez_compressed(Path(__file__).with_name('heap.npz'),front=pack(F),back=pack(B),hood=pack(H),sleeves=pack(np.array(sleeves)))
