"""The closed kiosk: writes Objects.bin and Objects.json, everything new in this scene in the format of Pier.bin.

    Blender -b -t 4 --factory-startup --python-exit-code 1 --python Tools/Closing/world.py

The places are those of README.md in this folder. room.py builds the room, goods.py what is left in it, plants.py the geraniums, moving.py the
things the game moves, and outside.py the ramp, the barrier, the notice and what stands on wheels. The trailer is the one
from the boathouses. beach.py has taken the old inside away.

The light comes from the game, which knows the three openings of the room but not what stands in their way. So what is baked
here is a share: how much of the light from hatch, door and window gets to a place, past the counter and the fridge.

QUICK=1 bakes a coarse shade in a fraction of the time. OUT is another folder to write to.
"""
from pathlib import Path
import json, math, os, random, sys, time
from math import pi, sin, cos
import numpy as np
root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
# The others have modules called land and shore, too, and those are the ones they mean. This folder comes last.
sys.path[:0]=[str(root/'Tools/Opening'),str(root/'Tools/Shallows'),str(root/'Tools/Evening')];sys.path+=[str(root/'Tools/Boathouses'),str(here)];sys.dont_write_bytecode=True
import mesh, shore
# The land at the boathouses puts its own ground in the place of this one as soon as it is imported.
ground=shore.ground,shore.cover
import gear
shore.ground,shore.cover=ground
from mesh import *
from mathutils import Vector
import joinery, room, goods, plants, moving, outside
quick=bool(os.environ.get('QUICK'));start=time.time();count_=8 if quick else 24
out=Path(os.environ.get('OUT') or root/'Sources/Kitchen/Stage/Closing');out.mkdir(parents=True,exist_ok=True)
PROPS={}
def said(what):print(what,len(vtx),'vertices,',round(time.time()-start,1),'s',flush=True)
def thing(name,make,*args,reach=.8,extra=False):
    """Something the game moves, in a frame of its own. Only it shades itself."""
    transform(0,0,0);first,t=len(vtx),len(tri);make(*args);transform(0,0,0);mesh.occlude(first,len(vtx),mesh.solid(((t,len(tri)),)),count_,reach);PROPS[name]=(t,len(tri),extra);print(' ',name,len(vtx)-first,'vertices')
# The openings of the room as Lake.metal has them: low and high corner, the way out, and the area that counts.
OPENINGS=(((-1.27,0.,1.04),(1.27,0.,2.36),(0.,1.,0.),3.35,1.03,(6,3)),((-2.12,-2.24,1.08),(-2.12,-1.40,1.90),(-1.,0.,0.),.69,1.04,(3,3)),((2.12,-2.30,.22),(2.12,-1.46,2.10),(1.,0.,0.),1.58,.81,(3,4)))
def daylight(first,last,tree):
    """Darkens everything in the room by the share of light it does not get. For each opening the shader works out what would fall in if nothing
    stood between. Rays to points spread over it say how much of that arrives, and short rays all round how much of what the boards hand on."""
    n_=len(vtx);fan=mesh.rays(6 if quick else 20);C=np.array(mesh.R);seen={};place=shore.place;place(0,0);R_,P_=mesh.R.copy(),mesh.P.copy()
    targets=[]
    for low,high,way,area,_,(a,b) in OPENINGS:
        low,high=np.array(low),np.array(high);i=0 if low[0]!=high[0] else 1;q=[]
        for u in (np.arange(a)+.5)/a:
            for v in (np.arange(b)+.5)/b:p=low+(high-low)*[u,u,v];q.append(p)
        targets.append(np.array(q))
    if quick:targets=[q[::3] for q in targets]
    for i in range(first,last):
        v=vtx[i];m=int(v[3]+.5)
        if m in (GROUND,GLOW,INSIDE):continue
        key=(*[round(q,2) for q in v[:3]],*[round(q,1) for q in v[4:7]]);a=seen.get(key)
        if a is None:
            w=np.array(v[:3]);n=np.array(v[4:7]);p=(w-P_)@R_;m_=n@R_;p1=p+m_*.12;o=Vector(w+n*.007);got=0.;all_=0.
            for (low,high,way,area,much,_),aim in zip(OPENINGS,targets):
                low,high=np.array(low),np.array(high);to=.55*.5*(low+high)+.45*np.clip(p,low,high)-p;r2=to@to+.05;d=to/math.sqrt(r2);k=area*(.35+.65*max(0.,min(1.,d@np.array(way))));e=k/(pi*r2+k)*max(0.,min(1.,(m_@d+.18)/1.18))*much
                if e<.002:all_+=e;continue
                see=0.;sum_=0.
                for q in aim:
                    l=q-p;s=l@l;c=max(0.,m_@l/math.sqrt(s))+.06;sum_+=c
                    if m_@l<=0:continue
                    g=R_@l;t=math.sqrt(s)
                    if tree.ray_cast(o,Vector(g/t),t-.03)[0] is None:see+=c
                got+=e*see/max(1e-6,sum_);all_+=e
            near_=0.
            for d in fan@mesh.frame(n).T:
                hit=tree.ray_cast(o,Vector(d),.9);near_+=1. if hit[0] is None else (hit[3]/.9)**.9*.9
            near_/=len(fan);back=.150*(.42+.55*math.exp(-1.1*max(0.,-p[1]))+.30*math.exp(-1.1*max(0.,2.1-p[0])))*(.80+.20*m_[2]);a=(got*(.55+.45*near_)+back*(.12+.88*near_)+.03*all_)/(all_*1.03+back);seen[key]=a=max(.03,min(1.,a))
        s=math.sqrt(a);vtx[i]=(*v[:8],v[8]*s,v[9]*s,v[10]*s,v[11])
def hull():
    """The kiosk as a plain box, so that ramp and step get the shade of a wall beside them. It is taken out again."""
    shore.place(0,0);t=len(tri);box((0,-1.71,1.6),(4.40,3.42,3.0),(1,1,1));for_=len(tri);transform(0,0,0);return t,for_
def old(pier):
    """The colours of the red board along the foot of the wall where beach.py has cut it, so that the new ends match."""
    n=json.loads((pier/'Pier.json').read_text())['vertices'];V_=np.fromfile(pier/'Pier.bin','<f4',count=12*n).reshape(-1,12);x,y=shore.yard(V_[:,0],V_[:,1]);z=V_[:,2]-shore.YARD;found=[]
    for a,b in ((-1.72,-1.20),(-2.60,-2.10)):m=(np.floor(V_[:,3]+.5)==TIMBER)&(np.abs(x-2.215)<.003)&(y>a)&(y<b)&(z>.155)&(z<.255)&(V_[:,4]*sin(shore.FACING)-V_[:,5]*cos(shore.FACING)>.7);q=V_[m];found.append((tuple(np.median(q[:,8:11],0).tolist()),float(np.median(q[:,7]))));print('  board',m.sum(),found[-1])
    return found
def extent(data,indices):
    """How long the piece is that each triangle belongs to."""
    label=np.arange(len(data))
    while True:
        low=label[indices].min(1);new=label.copy()
        for k in range(3):np.minimum.at(new,indices[:,k],low)
        new=new[new]
        if (new==label).all():break
        label=new
    low=np.full((len(data),3),1e9);high=-low
    for k in range(3):np.minimum.at(low[:,k],label,data[:,k]);np.maximum.at(high[:,k],label,data[:,k])
    return np.linalg.norm(high-low,axis=1)[label[indices[:,0]]]
def blocks(data,indices,own):
    """Sorts the triangles into blocks, so that each pass can skip what it does not need. The roles are those of pier.py: 0 casts a shadow, 1 is
    ground or lies on it, 2 is small."""
    centre=data[indices][:,:,:3].mean(1);kind=np.floor(data[indices[:,0],3]+.5).astype(int);role=np.where(kind==GROUND,1,0);role[(extent(data,indices)<.15)&(role==0)]=2
    x,y=shore.yard(centre[:,0],centre[:,1]);hut=(np.abs(x)<2.17)&(y>-3.42)&(y<.05)
    # The room in four quarters, everything outside by its place on the beach.
    cell=np.where(hut,(x>0)*1+(y>-1.7)*2,100+np.floor((centre[:,0]+20)/5).astype(int)*10+np.floor((centre[:,1]+20)/5).astype(int));names=list(PROPS)
    for i,name in enumerate(names):a,b,_=PROPS[name];cell[a:b]=3000+i
    t=np.lexsort([cell,role]);mark=role[t]*10000+cell[t];edges=[0,*(np.flatnonzero(np.diff(mark))+1),len(t)];found=[]
    for i,j in zip(edges,edges[1:]):
        q=data[indices[t[i:j]]][:,:,:3].reshape(-1,3);k=int(mark[i]%10000);m=.02 if k>=3000 else .1;found.append(dict(first=int(i)*3,count=int(j-i)*3,low=(q.min(0)-m).round(3).tolist(),high=(q.max(0)+m).round(3).tolist(),role=int(role[t[i]]),today=False,**({'prop':names[k-3000]} if k>=3000 else {}),**({'extra':True} if k>=3000 and PROPS[names[k-3000]][2] else {})))
    own=own[t];indices=indices[t];used,where,back=np.unique(indices,return_index=True,return_inverse=True);rank=np.empty(len(used),int);rank[np.argsort(where)]=np.arange(len(used));data=data[used[np.argsort(where)]];indices=rank[back].reshape(-1,3).astype('<u4')
    return data,indices,[dict(name='ground',first=0,count=indices.size,blocks=apart('greencar',own,data,indices,found))]
def apart(name,own,data,indices,found):
    """Gives some triangles a name. They were made last, so they stand at the end of each block, and nothing has to change its place."""
    out_=[]
    for b in found:
        a,z=b['first']//3,(b['first']+b['count'])//3;k=z-int(own[a:z].sum());assert own[k:z].all()
        for s,e,more in ((a,k,{}),(k,z,dict(prop=name))):
            if e==s:continue
            q=data[indices[s:e]][:,:,:3].reshape(-1,3);box_={} if e-s==z-a else dict(low=(q.min(0)-.1).round(3).tolist(),high=(q.max(0)+.1).round(3).tolist());out_.append({**b,**box_,**more,'first':3*s,'count':3*(e-s)})
    return out_
def main():
    stage=root/'Sources/Kitchen/Stage';drop=[]
    # The room first, by itself: nothing outside has any part in its light but the openings.
    shore.place(0,0);room.build(random.Random(1));said('room');goods.build(random.Random(2),moving.basket);said('goods');plants.build(random.Random(3));said('plants');inside=len(vtx);transform(0,0,0);tree=mesh.solid();daylight(0,inside,tree);said('light in the room')
    # Outside: a piece of the old ground under each thing carries its shade.
    r=random.Random
    ends=[(outside.VAN[0],outside.VAN[1],4.6),*[(*c,4.2) for c in outside.CARS],(-10.2,-7.4,2.6),(-1.4,-2.3,1.2)];earth=outside.soil(root,ends);drop.append(earth);turf=len(vtx);wall=hull();drop.append(wall);parts,rays_=(3,10) if quick else (4,40)
    first=(len(tri),len(vtx));outside.step(r(301),old(stage/'Pier'));outside.ramp(r(302));transform(0,0,0);tree=mesh.solid(((earth[0],None),));mesh.occlude(first[1],len(vtx),tree,count_,.8);outside.under(earth,first,.55,.7,parts,rays_)
    first=len(vtx);b=len(tri);outside.barrier(r(303));transform(-.0,.35,.40);t=len(tri);box((0,0,0),(2,2,.08),(1,1,1));drop.append((t,len(tri)));transform(0,0,0);mesh.occlude(first,len(vtx),mesh.solid(((b,None),)),count_,.8)
    first=(len(tri),len(vtx));outside.notice(r(304));transform(0,0,0);first=(len(tri),len(vtx));outside.wilted(r(305));transform(0,0,0);mesh.occlude(first[1],len(vtx),mesh.solid(((earth[0],earth[1]),(first[0],None))),count_,.5);outside.under(earth,first,.25,.35,parts,rays_);said('door, pier and sign')
    first=outside.parked(r(306));mesh.occlude(first[1],len(vtx),mesh.solid(((earth[0],earth[1]),(first[0],None))),count_,1.1);outside.under(earth,first,.9,1.4,3,rays_)
    # The green one is Nils's, who has gone by the next scene. The two stand so close that the shade on the ground belongs to both, so it goes with
    # him, and Asking/world.py lays a new one under the silver car.
    both=outside.road();aside=[(both[1][0],len(tri))]
    for first in both:mesh.occlude(first[1],len(vtx),mesh.solid(((earth[0],earth[1]),(first[0],None))),count_,1.0);t=len(tri);outside.under(earth,first,.7,1.1,3,rays_);aside.append((t,len(tri)))
    transform(0,0,0);said('van and cars')
    for name,make,args,more in (('flowers',moving.flowers,(r(41),),dict(reach=.20)),('door',moving.door,(r(42),),dict(reach=.25)),('shelf',moving.shelf,(r(43),),dict(reach=.2)),('freezer',moving.freezer,(r(44),),dict(reach=.5)),('trolley',moving.trolley,(r(45),),dict(reach=.4)),*[(f'basket{k+1}',moving.basket,(r(46+k),),dict(reach=.15)) for k in range(3)],
        ('drawing',moving.drawing,(r(50),),dict(reach=.05)),('coins',moving.coins,(r(51),),dict(reach=.02)),('cone',moving.cone,(r(52),),dict(reach=.06)),('trailer',gear.trailer,(r(43),),{}),('wheelleft',gear.trailerwheel,(r(44),-1),{}),('wheelright',gear.trailerwheel,(r(45),1),{}),('strap',moving.strap,(r(53),),dict(reach=.1,extra=True))):thing(name,make,*args,**more)
    said('things that move')
    joinery.level(vtx);data=np.array(vtx,dtype='<f4');indices=np.asarray(tri,dtype='<u4');kind=np.floor(data[:,3]+.5).astype(int);data[kind!=GROUND,11]=0
    # The painted sheet has grown taller since its tiles were placed. What was read from Pier.bin has only ground in it.
    data[np.isin(kind,(SIGN,INSIDE)),7]*=2048/2560
    keep=np.ones(len(indices),bool)
    for a,b in drop:keep[a:b]=False
    q=data[indices][:,:,:3];keep&=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-11
    number=np.concatenate([[0],np.cumsum(keep)])
    for name,(a,b,e) in PROPS.items():PROPS[name]=(int(number[a]),int(number[b]),e)
    own=np.zeros(len(keep),bool)
    for a,b in aside:own[a:b]=True
    data,indices,parts=blocks(data,indices[keep],own[keep]);assert np.isfinite(data).all()
    (out/'Objects.bin').write_bytes(data.tobytes()+indices.tobytes());(out/'Objects.json').write_text(json.dumps(dict(vertices=len(data),indices=indices.size,hinge=[0.,0.,0.],facing=0.,parts=parts))+'\n')
    for name in PROPS:q=[b for b in parts[0]['blocks'] if b.get('prop')==name];print(' ',name,np.min([b['low'] for b in q],0).round(3),np.max([b['high'] for b in q],0).round(3),sum(b['count']//3 for b in q),'triangles')
    print(len(data),'vertices,',len(indices),'triangles,',len(parts[0]['blocks']),'blocks');said('written')
if __name__=='__main__':main()
