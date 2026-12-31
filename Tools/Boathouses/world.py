"""The boathouses at Lomtjärn: writes World.bin and World.json, in the format of Pier.bin.

The places are those of README.md in this folder. land.py makes the ground and what grows on it, sheds.py the
three buildings, gear.py boats, trailer and tackle, and cars.py the two cars. The light comes from
the game. Only the soft shade in corners and under things is baked here, and inside the third shed no more than
that, since the shader works out what falls in at its two ends.

What nobody can see from the player's ways is left out, see unseen.py.

QUICK=1 gives a coarser shade and keeps everything, in a fraction of the time. KEEP=1 only keeps everything, and OUT
is another folder to write to.
"""
from pathlib import Path
import json, os, random, sys, time
from math import pi
import numpy as np
root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
# The beach has a shore.py, too, and it is that one the others mean.
sys.path[:0]=[str(root/'Tools/Opening'),str(root/'Tools/Shallows'),str(root/'Tools/Evening')];sys.path.append(str(here));sys.dont_write_bytecode=True
import mesh, shore, land, sheds, gear, cars, unseen
from mesh import *
quick=bool(os.environ.get('QUICK'));rays_=8 if quick else 24;start=time.time()
out=Path(os.environ.get('OUT') or root/'Sources/Kitchen/Stage/Boathouses');out.mkdir(parents=True,exist_ok=True)
PROPS={}
def said(what):print(what,len(vtx),'vertices,',round(time.time()-start,1),'s',flush=True)
def thing(name,make,*args):
    """Something the game moves, in a frame of its own. Only it shades itself."""
    transform(0,0,0);first,t=len(vtx),len(tri);make(*args);transform(0,0,0);mesh.occlude(first,len(vtx),mesh.solid(((t,len(tri)),)),rays_,.8);PROPS[name]=(t,len(tri))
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
def blocks(data,indices,bounds):
    """Sorts the triangles into blocks, so that each pass can skip what it does not need. The roles are those of pier.py."""
    centre=data[indices][:,:,:3].mean(1);kind=np.floor(data[indices[:,0],3]+.5).astype(int);role=np.where(kind==GROUND,1,0);role[extent(data,indices)<.15]=2
    # Small squares where one walks, wedges further off. What is inside the third shed stays together.
    x,y=centre[:,0]-0,centre[:,1]+8;r=np.hypot(x,y);sector=np.floor((np.arctan2(y,x)+pi)/(pi/12)).astype(int);ring=np.digitize(r,(16,24,36));cell=np.where(ring>0,sector*10+ring,1000+np.floor((x+20)/5).astype(int)*10+np.floor((y+20)/5).astype(int))
    names=list(PROPS)
    for i,name in enumerate(names):a,b=PROPS[name];cell[a:b]=3000+i
    order=[];parts=[];at=0
    for name,(a,b) in bounds.items():
        t=np.arange(a,b);keys=[cell[t],role[t]]
        # Leaves are cut out of their cards, so the nearest are drawn first and hide the rest.
        if name=='foliage':cell[t]=sector[t];keys=[r[t],cell[t],role[t]]
        t=t[np.lexsort(keys)];mark=role[t]*10000+cell[t];edges=[0,*(np.flatnonzero(np.diff(mark))+1),len(t)];found=[]
        for i,j in zip(edges,edges[1:]):
            q=data[indices[t[i:j]]][:,:,:3].reshape(-1,3);k=int(mark[i]%10000);found.append({**dict(first=int(at+i)*3,count=int(j-i)*3,low=(q.min(0)-(.02 if k>=3000 else .1)).round(3).tolist(),high=(q.max(0)+(.02 if k>=3000 else .1)).round(3).tolist(),role=int(role[t[i]]),today=False),**({'prop':names[k-3000]} if k>=3000 else {})})
        parts.append(dict(name=name,first=int(at)*3,count=len(t)*3,blocks=found));order.append(t);at+=len(t)
    indices=indices[np.concatenate(order)]
    # Vertices follow in the order they are used.
    used,where,back=np.unique(indices,return_index=True,return_inverse=True);rank=np.empty(len(used),int);rank[np.argsort(where)]=np.arange(len(used));return data[used[np.argsort(where)]],rank[back].reshape(-1,3).astype('<u4'),parts
def main():
    # What stands still.
    terrain=land.terrain();soil=len(tri);said('ground')
    sheds.build(random.Random(1));said('sheds');gear.build(random.Random(2));gear.indoors(random.Random(3));said('gear');cars.build();said('cars')
    land.stones(random.Random(31));land.puddles(random.Random(32));said('stones')
    # The doors, the boat and the trailer are elsewhere for the most part, so they leave no shade.
    tree=mesh.solid();mesh.occlude(terrain[1],len(vtx),tree,rays_,1.1);land.shaded(*terrain,tree,10 if quick else 28);said('shade')
    for name,make,args in (('doorwest',sheds.nilsdoor,(random.Random(41),1)),('dooreast',sheds.nilsdoor,(random.Random(42),-1)),('trailer',gear.trailer,(random.Random(43),)),('wheelleft',gear.trailerwheel,(random.Random(44),-1)),('wheelright',gear.trailerwheel,(random.Random(45),1)),('boat',gear.boat,(random.Random(46),)),('oar',gear.oar,(random.Random(47),))):thing(name,make,*args)
    said('things that move')
    land.reeds(random.Random(8));land.woods(random.Random(2206));land.snapped(random.Random(12),-11.78,-9.0,2.75);ground=len(tri)
    shore.leaves();foliage=len(tri);said('trees')
    walls=[((-7.4,-8.24),(-3.4,-8.24),(0,-.16),46,.13),((-7.46,-8.2),(-7.46,-1.7),(-.16,0),80,.22),((-3.34,-8.2),(-3.34,-1.7),(.14,0),64,.18),((-1.66,-8.0),(-1.66,-1.5),(-.14,0),64,.18),((-1.6,-8.05),(2.4,-8.05),(0,-.16),44,.14),((2.46,-8.0),(2.46,-3.8),(.2,0),60,.24),((3.94,-7.6),(3.94,-3.7),(-.2,0),60,.24),((8.46,-7.6),(8.46,-.3),(.24,0),90,.26),((-7.4,-1.64),(-3.4,-1.64),(0,.10),30,.10),((-1.6,-1.44),(2.3,-1.44),(0,.10),30,.10)]
    land.nettles(random.Random(55),((-3.12,-6.6,.20,.75,25),(-3.14,-3.6,.18,.9,23),(-1.86,-4.6,.16,1.1,21),(3.0,-4.5,.50,.55,40),(3.75,-3.75,.22,.35,11),(2.75,-7.7,.25,.3,7),(8.85,-5.6,.35,1.3,24)))
    land.lawn(random.Random(64),walls,[(-8.10,-7.1,.5,.16,16),(-8.10,-5.0,.5,.16,16),(3.18,-6.3,.65,.2,26),(2.02,-8.38,.32,.15,12),*((t[1],t[2],t[4]*1.3,.15,14) for t in land.YARD)])
    sheds.sprouts(random.Random(65));said('grass')
    data=np.array(vtx,dtype='<f4');indices=np.asarray(tri,dtype='<u4');data[:,11]=0
    # signs.swift has made the painted sheet taller since its tiles were placed.
    data[np.isin(np.floor(data[:,3]+.5).astype(int),(SIGN,INSIDE)),7]*=2048/2560
    ends=dict(ground=(0,ground),foliage=(ground,foliage),grass=(foliage,len(tri)))
    if not quick and not os.environ.get('KEEP'):
        fixed=[(0,min(a for a,_ in PROPS.values())),(max(b for _,b in PROPS.values()),ground)];keep=unseen.wanted(data,indices,fixed,(ends['foliage'],ends['grass']),sheds.SEAMS);count=np.concatenate([[0],np.cumsum(keep)])
        for name,(a,b) in PROPS.items():PROPS[name]=(int(count[a]),int(count[b]))
        indices=indices[keep];ends={k:(int(count[a]),int(count[b])) for k,(a,b) in ends.items()}
    data,indices,parts=blocks(data,indices,ends)
    assert np.isfinite(data).all()
    (out/'World.bin').write_bytes(data.tobytes()+indices.tobytes());(out/'World.json').write_text(json.dumps(dict(vertices=len(data),indices=indices.size,hinge=[0.,0.,0.],facing=0.,parts=parts)))
    for p in parts:print(p['name'],p['count']//3,'triangles,',len(np.unique(indices[p['first']//3:(p['first']+p['count'])//3])),'vertices,',len(p['blocks']),'blocks')
    for name in PROPS:q=[b for p in parts for b in p['blocks'] if b.get('prop')==name];print(name,np.min([b['low'] for b in q],0).round(2),np.max([b['high'] for b in q],0).round(2),sum(b['count']//3 for b in q),'triangles')
    said('written')
if __name__=='__main__':main()
