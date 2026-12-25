"""Blender scene and portable metre-scale mesh of pier and beach for the Metal player."""
from pathlib import Path
import math, os, random, json, struct, sys, time, zlib, bpy
from math import sin, cos, pi
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(Path(__file__).parent),str(root/'Tools/Shallows'),str(root/'Tools/Evening')]
sys.dont_write_bytecode=True
import mesh, shore, kiosk, furniture, ambulance, things
from mesh import *
out=root/'Sources/Kitchen/Stage/Pier'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rnd=random.Random(9214)
U=rnd.uniform
start=time.time()
pine=(.68,.56,.426); tar=(.23,.172,.12); rail=(.70,.73,.708); white=(.94,.907,.797)
fa=(.58,.155,.091); steel=(.08,.105,.104); yellow=(1.,.681,.06);orange=(.93,.243,.058)
def repair(y,z,l,w,h):
    """The one new board: planed spruce, square at the ends, its edges eased, on bright screws."""
    e=.003;u,v,du,dv=np.array((1794,1730,252,59))/2048
    # Round the board, across it and down, with the direction each strip faces.
    turn=[(-w/2+e,h/2),(w/2-e,h/2),(w/2,h/2-e),(w/2,-h/2),(-w/2,-h/2),(-w/2,h/2-e)]
    for a,b in zip(turn,turn[1:]+turn[:1]):
        n=np.array([0,a[1]-b[1],b[0]-a[0]])/math.hypot(b[0]-a[0],b[1]-a[1]);first=len(vtx)
        for s,q in ((0,a),(1,a),(1,b),(0,b)):push((l*(s-.5),y+q[0],z+q[1]),n,(.95,.95,.96) if n[2]>.1 else (.5,.48,.45),uv(SIGN,u+du*s),v+dv*(.5+q[0]/w if abs(n[1])<.9 else .35+q[1]))
        tri.extend([[first,first+1,first+2],[first,first+2,first+3]])
    for s in (-1,1):
        first=len(vtx)
        for q in turn:push((s*l/2,y+q[0],z+q[1]),(s,0,0),(.90,.82,.68),uv(SIGN,u+du*(.45+2.2*q[0])),v+dv*(.62+3*q[1]))
        tri.extend([[first,first+k,first+k+1] for k in range(1,5)])
        for dy in (-.052,.052):
            for r,lift,c,m in ((.0116,.0003,(.45,.38,.29),PLAIN),(.0098,.0022,(1.2,1.22,1.22),METAL),(.0030,.0026,(.10,.10,.10),PLAIN)):rod((s*.842,y+dy,z+h/2-.001),(s*.842,y+dy,z+h/2+lift),r,c,m,14,r*.92)
# Weathered L pier. A board texture is evaluated at world scale in Metal.
for seg in range(2):
    if seg:transform(.986,11.67,0,-pi/2)
    else:transform(0,-1.,0)
    count=25 if seg else 69
    for j in range(count):
        y=(j+.5)*.198
        color=shade(pine,U(.87,1.12))
        at,size,grain=(0,y,.395+U(-.002,.002)),(1.97+U(-.012,.012),.191,.09),U(0,20)
        # Out here the lake is a metre deep. The chance numbers are drawn all the same, so no other board changes.
        if not seg and j==34:repair(y,.3985,1.982,.187,.09);continue
        box(at,size,color,1+seg,grain)
        for x in [-.842,.842]:
            for dy in [-.051,.051]:
                rod((x,y+dy,.435),(x,y+dy,.443),.0062,steel,4,6)
    for x in [-.824,.824]:
        box((x,.099*count,.24),(.161,.198*count,.23),tar,3)
        for j in range(1,count,10):
            rod((x,j*.198,-.74),(x,j*.198,.34),.097,tar,3,12)
    box((0,.198*count,.289),(1.953,.076,.238),shade(pine,.59),3)
transform(0,0,0)
# Slightly askew polished ladder with dark wood rungs.
for j in range(2):
    y=6.85+j*.602
    sweep=[(.494,y,.445),(.505,y,.807)]
    sweep+=[(.851-.346*cos(q),y-.045*sin(q),.807+(.43-.047*j)*sin(q))
            for q in np.linspace(.0,pi,24)]
    sweep+=[(1.22,y+.07,-.82)]
    pipe(sweep,.025,rail,4,14)
    rod((.493,y,.435),(.493,y,.465),.068,rail,4,18)
    for i in range(3):rod((1.215,y,.344-.238*i),(1.215,y,.396-.238*i),.038,steel,4)
for i in range(5):box((1.215,7.151,.378-.238*i),(.163,.645,.056),pine,1,i)
# Bollards, lifering and rope slung along the outer edge.
for x,y in [(-.876,1.71),(-.876,4.07),(-.875,12.4),(2.62,12.4),(5.62,12.4),(5.62,10.94)]:
    rod((x,y,-.4),(x,y,.80),.093,shade(pine,.74),3,18)
    rod((x,y,.78),(x,y,.806),.096,(.47,.50,.49),PLAIN,18);rod((x,y,.806),(x,y,.813),.096,(.47,.50,.49),PLAIN,18,.088)
    # Four turns of rope and a loose end.
    turn=np.linspace(.4,2*pi*4+1.2,58);pipe([(x+.103*cos(q),y+.103*sin(q),.640+.0215*q/(2*pi)) for q in turn],.0112,(.70,.59,.41),PLAIN,6)
    q=turn[-1];pipe([(x+.104*cos(q),y+.104*sin(q),.728),(x+.118*cos(q+.12),y+.118*sin(q+.12),.70),(x+.113*cos(q+.16),y+.113*sin(q+.16),.63),(x+.116*cos(q+.14),y+.116*sin(q+.14),.60)],.0105,(.74,.63,.45),PLAIN,6)
for a,b in zip([-.88,2.62],[2.62,5.62]):
    laid([(a+(b-a)*t,12.4,.69-.74*t*(1-t)) for t in np.linspace(0,1,40)],.0098,(.783,.692,.516))
# The lifering has a post of its own, bolted to the side of the pier.
box((-1.02,12.215,.90),(.095,.095,1.62),shade(fa,1.2),TIMBER)
rod((-1.02,12.215,1.71),(-1.02,12.215,1.745),.080,shade(fa,1.0),PLAIN,4,.02)
for z in (.20,.36):rod((-1.075,12.215,z),(-1.082,12.215,z),.016,rail,METAL,6)
def ringbuoy(centre,axis,R,r):
    # Turned to face both the walkway and anyone arriving along the pier.
    axis=np.array(axis)/np.linalg.norm(axis);up=np.array([0,0,1.]);side=np.cross(up,axis)
    def spine(a,q=R):return np.array(centre)+q*(side*cos(a)+up*sin(a))
    for k in range(8):
        tint=white if k%2 else orange
        first=len(vtx)
        for a in np.linspace(k*pi/4-.22,(k+1)*pi/4-.22,9):
            out_=side*cos(a)+up*sin(a)
            for b in np.linspace(0,2*pi,18,endpoint=False):
                n=out_*cos(b)+axis*sin(b)
                push(spine(a)+n*r,n,tint,0,0)
        for a in range(8):
            for b in range(18):
                p,q=first+a*18+b,first+a*18+(b+1)%18
                tri.extend([[p,q,q+18],[p,q+18,p+18]])
    # Grab line, tied at four points and slack between them.
    pipe([spine(a,R+r*.92+.030*sin(2*a+.44)**2)+axis*.012 for a in np.linspace(0,2*pi,49)],.0085,(.86,.79,.64),0,7)
ringbuoy((-.93,12.14,1.236),(.62,-.78,0),.315,.072)
rod((-.99,12.18,1.53),(-.90,12.09,1.55),.012,rail,METAL,7)

# Swimming area: one rope with floats, from the west shore round to the east shore.
transform(0,0,0)
def rope(corners,step=1.42):
    pts=[]
    for a,b in zip(corners,corners[1:]):
        a,b=np.array(a,float),np.array(b,float);n=max(2,round(np.linalg.norm(b-a)/step))
        side=np.array([b[1]-a[1],a[0]-b[0]])/np.linalg.norm(b-a)
        # Wind and waves bow every stretch a little.
        pts+=[a+(b-a)*k/n+side*(.45*sin(pi*k/n)+.10*sin(k*1.9)) for k in range(n)]
    return pts+[np.array(corners[-1],float)]
floats=rope([(-17.4,float(shore.shore(-17.4))+.35),(-18.2,18.6),(17.4,19.2),(16.2,float(shore.shore(16.2))+.35)])
sea=random.Random(515)
for j,(x,y) in enumerate(floats):
    if 0<j<len(floats)-1:
        c=orange if j%4 else white
        ball((x,y,.050),(.136,.136,.146),shade(c,sea.uniform(.88,1.04)),BUOY,16,10)
        rod((x,y,.180),(x,y,.222),.022,shade(c,.7),BUOY,8,.018)
    if j:
        a,b=floats[j-1],(x,y)
        pipe([(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,.016+.006*sin(3*pi*t)) for t in np.linspace(0,1,7)],.011,(.86,.82,.68),PLAIN,5)
first=len(vtx)
kiosk.build(random.Random(77))
furniture.build(random.Random(4051))
last=len(vtx)
terrain,soil=len(vtx),len(tri)
shore.terrain()
terrain,soil=(terrain,len(vtx)),(soil,len(tri))
tree=solid()
print('built',len(vtx),round(time.time()-start,1))
kiosk.light(first,last,tree)
# Today's things get shade from everything, but leave none on what is also in the childhood picture.
(a,b),=furniture.TODAY;always=solid(((0,a),(b,None)));today=[min(map(min,tri[a:b])),max(map(max,tri[a:b]))+1]
lay=furniture.shaded(8 if os.environ.get('QUICK') else 20);cloth=furniture.BLANKET[0]
for i,j,t in ((first,today[0],always),(today[0],cloth[0],tree),(cloth[2],today[1],tree),(today[1],last,always)):occlude(i,j,t,8 if os.environ.get('QUICK') else 20)
shore.stones(random.Random(31));shore.reeds(random.Random(8))
print('stones and reeds',len(vtx),round(time.time()-start,1))
shore.woods(random.Random(2206))
mesh.settle(*terrain,solid(((0,a),(b,None))),solid(((a,b),)),10 if os.environ.get('QUICK') else 24)
lay()
# The ambulance arrives when everything else has its shade, and so leaves none behind.
ambulance.build(random.Random(112),soil,bool(os.environ.get('QUICK')))
# What has changed by the evening, which leaves no shade behind either.
things.build(random.Random(1942),soil,bool(os.environ.get('QUICK')))
# Everything after this is cut from the sheet of leaves, or grass that casts no shadow.
ground=len(tri)
shore.leaves();things.roadside.leaves(ground)
foliage=len(tri)
transform(0,0,0)
shore.lawn(random.Random(64),[(-1.75,-2.3,.75,.22,60),(1.35,-3.0,.26,.18,26),(3.2,-14.2,.32,.2,30),(-6.6,-10.6,.36,.2,40),(-13.9,-9.4,.34,.2,40),
    (-4.42,-2.35,.12,.16,14),(-3.0,-2.35,.12,.16,14),(4.2,-2.75,.12,.16,14),(5.6,-2.75,.12,.16,14),(9.2,-8.2,1.5,.2,120)])
print('grown',len(vtx),round(time.time()-start,1))
def leaflets(N=512):
    """A tiling sheet of leaves: coverage, tone and which way each one leans."""
    gen=np.random.default_rng(77)
    sheet=np.zeros((N,N,3));sheet[:,:,1]=.5;sheet[:,:,2]=.5
    for _ in range(330):
        cx,cy=gen.uniform(0,N,2);a=gen.uniform(0,2*pi);size=gen.uniform(17,29);tone=gen.uniform(0,1)
        R_=int(size)+2
        yy,xx=np.mgrid[-R_:R_+1,-R_:R_+1]
        u=(xx*cos(a)+yy*sin(a))/size;v=(yy*cos(a)-xx*sin(a))/size
        inside=np.clip((.50*np.maximum(0,1-u*u)**.8*(1-.22*u)-abs(v))*size*.9,0,1)
        vein=np.exp(-(v*size/1.3)**2)*.22
        ix=(int(cx)+xx)%N;iy=(int(cy)+yy)%N
        old=sheet[iy,ix]
        new=np.stack([np.ones_like(u),np.clip(.12+.76*tone+vein-.10*abs(u),0,1),np.clip(.5+v*1.1,0,1)],-1)
        mixed=old*(1-inside[...,None])+new*inside[...,None]
        mixed[...,0]=np.maximum(old[...,0],inside)
        sheet[iy,ix]=mixed
    return sheet
def png(path,rgb):
    rgb=np.clip(rgb*255+.5,0,255).astype('u1')
    h,w,_=rgb.shape
    chunk=lambda tag,data:struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    lines=b''.join(b'\0'+row.tobytes() for row in rgb)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+
                     chunk(b'IDAT',zlib.compress(lines,8))+chunk(b'IEND',b''))
png(out/'Leaves.png',leaflets())
def sheet(tall=2560):
    """Everything painted is placed as if the sheet were square. signs.swift has made it taller since."""
    data[np.isin(np.floor(data[:,3]+.5).astype(int),(SIGN,INSIDE)),7]*=2048/tall
shore.place(0,0)
hinge=V(kiosk.HINGE)
data=np.array(vtx,dtype='<f4');sheet();indices=np.asarray(tri,dtype='<u4')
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
    """Sorts the triangles into blocks, so that each pass can skip what it does not need.

    Role 0 casts shadows, is reflected and is seen. Role 1 casts no shadow that matters: the
    ground and the lit shop. Role 2 is so small that only the direct view shows it."""
    centre=data[indices][:,:,:3].mean(1);kind=np.floor(data[indices[:,0],3]+.5).astype(int)
    role=np.where(np.isin(kind,(GROUND,INSIDE,GLOW)),1,0);role[extent(data,indices)<.15]=2
    x,y=centre[:,0]-1,centre[:,1]-9;r=np.hypot(x,y);sector=np.floor((np.arctan2(y,x)+pi)/(pi/12)).astype(int)
    ring=np.digitize(r,(13,22,34))
    cell=np.where(ring>0,sector*10+ring,1000+np.floor((x+18)/6).astype(int)*10+np.floor((y+18)/6).astype(int))
    hatch_=(data[indices][:,:,11]>.5).any(1);cell[hatch_]=2000;role[hatch_]=0
    # Some stretches of triangles are only there at times. Each is a block by itself, with the reason.
    labels=[]
    def label(stretches,**why):
        for a,b in stretches:
            first=cell[a]-3000;cell[a:b]=3000+len(labels);labels.append({**(labels[first] if 0<=first<len(labels) else {}),**why})
    # What people have brought today is not there in the childhood picture. What comes with the
    # ambulance is there in the last stretch only, and by then the bar across the road is open.
    label(furniture.TODAY,today=True);label(furniture.LATER,later=True);label(furniture.EARLIER,earlier=True)
    for name,(extra,stretches) in furniture.PROPS.items():label(stretches,prop=name,**({'extra':True} if extra else {}))
    order=[];parts=[];at=0
    for name,(a,b) in bounds.items():
        t=np.arange(a,b);keys=[cell[t],role[t]]
        # Leaves are cut out of their cards, so the nearest to the pier are drawn first and hide the rest.
        if name=='foliage':cell[t]=np.where(cell[t]<3000,sector[t],cell[t]);keys=[r[t],cell[t],role[t]]
        t=t[np.lexsort(keys)];mark=role[t]*10000+cell[t]
        edges=[0,*(np.flatnonzero(np.diff(mark))+1),len(t)];found=[]
        for i,j in zip(edges,edges[1:]):
            q=data[indices[t[i:j]]][:,:,:3].reshape(-1,3);low,high=q.min(0)-.1,q.max(0)+.1
            if mark[i]%10000==2000:low,high=np.array(hinge)-1.95,np.array(hinge)+1.95
            why=labels[mark[i]%10000-3000] if mark[i]%10000>=3000 else {}
            found.append({**dict(first=int(at+i)*3,count=int(j-i)*3,low=low.round(3).tolist(),high=high.round(3).tolist(),role=int(role[t[i]]),today=False),**why})
        parts.append(dict(name=name,first=int(at)*3,count=len(t)*3,blocks=found));order.append(t);at+=len(t)
    indices=indices[np.concatenate(order)]
    # Vertices follow in the order they are used.
    used,where,back=np.unique(indices,return_index=True,return_inverse=True)
    rank=np.empty(len(used),int);rank[np.argsort(where)]=np.arange(len(used))
    return data[used[np.argsort(where)]],rank[back].reshape(-1,3).astype('<u4'),parts
data,indices,parts=blocks(data,indices,dict(ground=(0,ground),foliage=(ground,foliage),grass=(foliage,len(tri))))
# Blender holds a copy of the exact vertices consumed by the device.
model=bpy.data.meshes.new('Talluddsbadet')
model.from_pydata(data[:,:3].tolist(),[],indices.tolist())
ob=bpy.data.objects.new('Friday · L pier and kiosk',model)
bpy.context.scene.collection.objects.link(ob)
ob.vertex_groups.new(name="Serving hatch").add(np.where(data[:,11]>.5)[0].tolist(),1.,'REPLACE')
col=model.color_attributes.new(name="Pigment",type='FLOAT_COLOR',domain='POINT')
col.data.foreach_set("color",np.column_stack([data[:,8:11]**2.2,np.ones(len(data))]).astype('f').ravel())
if not os.environ.get('QUICK'):bpy.ops.wm.save_as_mainfile(filepath=str(root/'work/opening/Talluddsbadet.blend'))
(out/'Pier.bin').write_bytes(data.tobytes()+indices.tobytes())
(out/'Pier.json').write_text(json.dumps(dict(vertices=len(data),indices=indices.size,hinge=hinge.tolist(),facing=shore.TURN,parts=parts)))
print('Pier',data.shape,indices.shape,hinge,{p['name']:len(p['blocks']) for p in parts},
      'triangles by role',[sum(b['count']//3 for p in parts for b in p['blocks'] if b['role']==k) for k in range(3)])

