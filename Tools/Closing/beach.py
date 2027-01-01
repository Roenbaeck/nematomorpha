"""The beach once more, for a day when the kiosk can be entered: writes Beach.bin and Beach.json.

    /usr/bin/python3 Tools/Closing/beach.py

The vertices stay in Pier/Pier.bin, which nobody changes. Beach.bin holds only its triangles again, as uint32, in an
order of its own: what the new scene takes away or moves lies in blocks with a name, so that the game can leave it out.

    hutinside   everything of shop() in kiosk.py: walls, floor, ceiling, goods, fridge, freezer, counter and lamps,
                and what is too coarse for somebody who stands inside: the geranium and the other things on the
                counter of the hatch, and the flowers in the box under the window
    hutdoor     the green back door with its handle, the stone step before it and the red board across its foot
    hutpane     the painted picture behind the window towards the lake
    table       the picnic table between the road and the back of the kiosk

The stone step would stand right through the ramp, and the board at the foot of the wall runs across the doorway, 5 cm
over the floor. world.py builds both again, as they have to be once somebody goes in and out there.
"""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parents[2];pier=root/'Sources/Kitchen/Stage/Pier';out=root/'Sources/Kitchen/Stage/Closing'
PLAIN,TILE,METAL,SIGN,INSIDE,BOARD,GLOW,GRANITE,TIMBER=0,6,4,11,12,13,14,15,3
# As in kiosk.py and furniture.py: half the width of the hut, its depth, and where the table stands.
W,DEPTH=2.17,3.42;TABLE=(-8.1,-9.1,.30)
def yard(p):
    """World to the kiosk's own axes, as yard() in shore.py, with z from the level of the yard."""
    a=np.radians(12)-np.pi/2;x,y=p[...,0]+9.2,p[...,1]+4.5;return np.stack([x*np.cos(a)+y*np.sin(a),-x*np.sin(a)+y*np.cos(a),p[...,2]-.62],-1)
def within(q,low,high):
    """Which triangles lie inside a box with all three corners."""
    return ((q>=np.array(low))&(q<=np.array(high))).all((1,2))
def wanted(p,kind,colour):
    """A name for each triangle, or none. Told by place and material alone."""
    q=yard(p);name=np.full(len(p),'',dtype='<U12')
    room=np.isin(kind,(INSIDE,GLOW))&within(q,(-2.3,-DEPTH-.05,-.1),(2.3,.05,2.75));name[room]='hutinside'
    r,g,b=np.moveaxis(colour,-1,0);plant=((b<.45*g)&(r<.66*g))|(r>2.2*g)
    small=np.isin(kind,(PLAIN,TILE,METAL));counter=np.zeros(len(p),bool)
    for low,high in (((1.0,.12,1.0205),(1.40,.48,1.50)),((-1.03,.31,1.0205),(-.75,.41,1.23)),((-.70,.285,1.0195),(-.54,.415,1.15)),((-.545,.10,1.0195),(-.415,.16,1.037)),((.415,.10,1.0195),(.545,.16,1.037))):counter|=small&within(q,low,high)
    box=(kind==PLAIN)&plant&within(q,(-W-.30,-2.40,.96),(-W+.02,-1.24,1.36));name[counter|box]='hutinside'
    pane=(kind==SIGN)&within(q,(-W-.02,-2.27,1.05),(-W+.03,-1.37,1.93));name[pane]='hutpane'
    leaf=(kind==TIMBER)&within(q,(W-.02,-2.325,.21),(W+.025,-1.435,2.11));handle=(kind==METAL)&within(q,(W+.02,-1.68,1.05),(W+.11,-1.50,1.11))
    step=(kind==GRANITE)&within(q,(W+.02,-2.42,-.01),(W+.66,-1.34,.16))
    foot=(kind==TIMBER)&within(q,(W+.02,-2.60,.15),(W+.05,-1.26,.26));name[leaf|handle|step|foot]='hutdoor'
    x,y=p[...,0]-TABLE[0],p[...,1]-TABLE[1];c,s=np.cos(TABLE[2]),np.sin(TABLE[2]);t=np.stack([x*c+y*s,-x*s+y*c,p[...,2]],-1)
    name[np.isin(kind,(BOARD,METAL))&within(t,(-1.03,-.90,.4),(1.03,.90,1.9))]='table';return name,dict(counter=counter,box=box,leaf=leaf,handle=handle,step=step,foot=foot)
def main():
    layout=json.loads((pier/'Pier.json').read_text());count=layout['vertices'];V=np.fromfile(pier/'Pier.bin','<f4',count=12*count).reshape(-1,12);old=np.fromfile(pier/'Pier.bin','<u4',offset=48*count).reshape(-1,3);assert old.size==layout['indices']
    kind=np.floor(V[old[:,0],3]+.5).astype(int);name,found=wanted(V[old][:,:,:3].astype(float),kind,V[old[:,0],8:11])
    order=[];parts=[];at=0
    for part in layout['parts']:
        blocks=[];taken={};first=at
        for b in part['blocks']:
            t=np.arange(b['first']//3,(b['first']+b['count'])//3)
            # What has a name already is somebody else's to take away.
            own=np.zeros(len(t),bool) if b.get('prop') else name[t]!=''
            for n in np.unique(name[t][own]):taken.setdefault((str(n),b['role']),[]).append(t[own&(name[t]==n)])
            t=t[~own]
            if len(t):blocks.append({**b,'first':3*at,'count':3*len(t)});order.append(t);at+=len(t)
        for (n,role),t in sorted(taken.items()):
            t=np.concatenate(t);p=V[old[t]][:,:,:3].reshape(-1,3);blocks.append(dict(first=3*at,count=3*len(t),low=(p.min(0)-.1).round(3).tolist(),high=(p.max(0)+.1).round(3).tolist(),role=role,today=False,prop=n));order.append(t);at+=len(t);print(n,'role',role,len(t),'triangles',blocks[-1]['low'],blocks[-1]['high'])
        parts.append(dict(name=part['name'],first=3*first,count=3*(at-first),blocks=blocks))
    order=np.concatenate(order);new=old[order]
    # Every triangle is there, once, with the same corners in the same order, and in the part it was in.
    assert len(order)==len(old) and (np.bincount(order,minlength=len(old))==1).all()
    key=lambda t:np.sort(t.astype(np.uint64)@np.array([1<<42,1<<21,1],np.uint64));assert (key(new)==key(old)).all()
    for a,b in zip(parts,layout['parts']):assert (a['name'],a['first'],a['count'])==(b['name'],b['first'],b['count']) and sum(q['count'] for q in a['blocks'])==a['count']
    assert all(b['first']==a['first']+a['count'] for p in parts for a,b in zip(p['blocks'],p['blocks'][1:]))
    print({k:int(v.sum()) for k,v in found.items()},'by hand');out.mkdir(parents=True,exist_ok=True)
    (out/'Beach.bin').write_bytes(new.astype('<u4').tobytes());(out/'Beach.json').write_text(json.dumps({**layout,'parts':parts})+'\n');print(len(new),'triangles, none lost,',sum(len(p['blocks']) for p in parts),'blocks')
if __name__=='__main__':main()
