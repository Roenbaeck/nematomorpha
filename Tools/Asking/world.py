"""What is new at the kiosk half an hour later: writes Asking/Objects.bin and Objects.json, in the format of Closing/Objects.

    Blender -b -t 4 --factory-startup --python-exit-code 1 --python Tools/Asking/world.py

small.py builds what lies on the counter and on the wall, tangle.py lets the cord fall over it, tracks.py presses the grass where the trailer has
been. places.py says where everything lies. The world itself is that of the last scene; Nils's car has a name in there (`greencar`), so that it can
be left out.

QUICK=1 bakes a coarse shade in a fraction of the time. ONLY=lid,cord builds just those. OUT is another folder to write to.
"""
from pathlib import Path
import json, math, os, random, sys, time
import numpy as np
root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
# The others have modules called land, places and world, too. This folder comes first, and the last scene's own places are not needed.
sys.path[:0]=[str(root/'Tools/Opening'),str(root/'Tools/Shallows'),str(root/'Tools/Evening')];sys.path+=[str(root/'Tools/Boathouses'),str(root/'Tools/Closing')];sys.path.insert(0,str(here));sys.dont_write_bytecode=True
import mesh, shore
# The cars bring the ground of the boathouses with them, which would take the place of this one.
ground=shore.ground,shore.cover
import land
shore.ground,shore.cover=ground
from mesh import *
from mathutils import Vector
import places, small, tracks
quick=bool(os.environ.get('QUICK'));only=[q for q in os.environ.get('ONLY','').split(',') if q];start=time.time();out=Path(os.environ.get('OUT') or root/'Sources/Kitchen/Stage/Asking');out.mkdir(parents=True,exist_ok=True)
PROPS={}
def soft(first,last,tree,count,reach,floor=.20,ground=None):
    """How much of the sky each point sees past the thing itself. mesh.occlude() starts 12 mm off the surface, which is further than most of these
    things are thick. `ground` is the height of what they lie on: it takes the light from below."""
    fan=mesh.rays(count)
    for i in range(first,last):
        v=vtx[i];m=int(v[3]+.5)
        if m in (small.SCREEN,small.LINE,GROUND):continue
        n=np.array(v[4:7]);o=np.array(v[:3])+n*reach*.012;q=Vector(o);total=0.
        for d in fan@mesh.frame(n/max(1e-9,np.linalg.norm(n))).T:
            hit=tree.ray_cast(q,Vector(d),reach);far=reach if hit[0] is None else hit[3];free=1. if hit[0] is None else (far/reach)**1.2*.75
            if ground is not None and d[2]<-.02:t=(o[2]-ground)/-d[2];free=min(free,.55*min(1.,max(0.,t)/reach)+.18)
            total+=free
        s=math.sqrt(floor+(1-floor)*total/count);vtx[i]=(*v[:8],v[8]*s,v[9]*s,v[10]*s,v[11])
def thing(name,make,seed,reach,ground=None,count=None):
    if only and name not in only:return
    transform(0,0,0);first,t=len(vtx),len(tri);make(random.Random(seed));transform(0,0,0)
    # The clear line throws no shade: until the lid is held right it is not drawn at all, and a streak under it would give it away.
    clear=[i for i in range(t,len(tri)) if int(vtx[tri[i][0]][3]+.5)==small.LINE];parts=((t,clear[0]),(clear[-1]+1,len(tri))) if clear else ((t,len(tri)),)
    if clear:assert clear[-1]-clear[0]+1==len(clear)
    if reach:soft(first,len(vtx),mesh.solid([q for q in parts if q[1]>q[0]]),count or (8 if quick else 26),reach,ground=ground)
    PROPS[name]=(t,len(tri));print(' ',name,len(vtx)-first,'vertices,',len(tri)-t,'triangles',round(time.time()-start,1),'s',flush=True)
def main():
    if not only or 'tracks' in only:t=len(tri);tracks.build(random.Random(7),root,quick);PROPS['tracks']=(t,len(tri));print('  tracks',len(tri)-t,'triangles',round(time.time()-start,1),'s',flush=True)
    for name,make,reach,ground in (('phone',small.phone,.006,None),('tin',small.tin,.030,0.),('lid',small.lid,.012,None),('float1',small.float1,.012,0.),('float2',small.float2,.012,0.),('float3',small.float3,.010,0.),('cord',small.cord,.014,0.),('spoon',small.spoon,.008,0.),('swivels',small.swivels,.009,0.)):thing(name,make,sum(map(ord,name)),reach,ground)
    data=np.array(vtx,dtype='<f4');indices=np.asarray(tri,dtype='<u4');kind=np.floor(data[:,3]+.5).astype(int);data[kind!=GROUND,11]=0;q=data[indices][:,:,:3];keep=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-13;blocks=[];order=[];at=0
    for name,(a,b) in PROPS.items():
        for role in (0,1,2):
            # The trodden ground takes shade and casts none. The rest is small, but near enough to throw one.
            t=np.arange(a,b)[keep[a:b]];ground=kind[indices[t,0]]==GROUND;t=t[ground if role==1 else ~ground if (role==2)==(name=='tracks') else np.zeros(len(t),bool)]
            if not len(t):continue
            q=data[indices[t]][:,:,:3].reshape(-1,3);m=.1 if name=='tracks' else .02;order.append(t);blocks.append(dict(first=at,count=3*len(t),low=(q.min(0)-m).round(4).tolist(),high=(q.max(0)+m).round(4).tolist(),role=role,today=False,prop=name,extra=True));at+=3*len(t)
    indices=indices[np.concatenate(order)];used,back=np.unique(indices,return_inverse=True);data=data[used];indices=back.reshape(-1,3).astype('<u4');assert np.isfinite(data).all()
    (out/'Objects.bin').write_bytes(data.tobytes()+indices.tobytes());(out/'Objects.json').write_text(json.dumps(dict(vertices=len(data),indices=indices.size,hinge=[0.,0.,0.],facing=0.,parts=[dict(name='ground',first=0,count=indices.size,blocks=blocks)]))+'\n')
    for b in blocks:print(f"  {b['prop']:8} role {b['role']}",np.array(b['low'])+(.1 if b['prop']=='tracks' else .02),np.array(b['high'])-(.1 if b['prop']=='tracks' else .02),b['count']//3)
    print(len(data),'vertices,',len(indices),'triangles',round(time.time()-start,1),'s')
if __name__=='__main__':main()
