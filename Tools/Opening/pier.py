"""Blender scene and portable metre-scale pier mesh for the Metal player."""
from pathlib import Path
import math, random, json, struct, zlib, bpy
from math import sin, cos, pi
import numpy as np
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
out=root/'Sources/Kitchen/Stage/Pier'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rnd=random.Random(9214)
U=rnd.uniform
vtx=[];tri=[]
# position + material, normal + variation, colour + moving hatch flag
P=np.zeros(3);R=np.eye(3);hatch=False
def transform(x,y,z,a=0):
    global P,R
    P=np.array([x,y,z])
    R=np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
def V(p):return P+R@np.asarray(p)
def push(p,n,c,m,k):
    vtx.append((*V(p),m,*(R@np.array(n)),k,*c,float(hatch)))
def quad(p,c,m=0,k=0):
    a,b,d,e=[np.asarray(q) for q in p]
    n=np.cross(b-a,e-a)
    n=n/max(.000001,np.linalg.norm(n))
    s=len(vtx)
    for pt in (a,b,d,e):push(pt,n,c,m,k)
    tri.extend([[s,s+1,s+2],[s,s+2,s+3]])
def box(p,d,c,m=0,k=0):
    a,b,f=np.array(p)-np.array(d)*.5
    x,y,z=np.array(p)+np.array(d)*.5
    pts=[(a,b,f),(x,b,f),(x,y,f),(a,y,f),(a,b,z),(x,b,z),(x,y,z),(a,y,z)]
    for face in [[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]:
        quad([pts[i] for i in face],c,m,k)
def rod(a,b,r,c,m=0,steps=10,r2=None):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    s=axis.orthogonal().normalized()
    t=axis.cross(s); base=len(vtx)
    for j in range(steps):
        q=2*pi*j/steps
        n=s*cos(q)+t*sin(q)
        push(a+r*n,n,c,m,0)
        push(b+(r if r2 is None else r2)*n,n,c,m,0)
        u=base+2*j;v=base+2*((j+1)%steps)
        tri.extend([[u,v,v+1],[u,v+1,u+1]])
        if j>0 and j<steps-1:
            tri.extend([[base,v,u],[base+1,u+1,v+1]])
def pipe(points,r,c,m=0,steps=9):
    for a,b in zip(points,points[1:]):rod(a,b,r,c,m,steps)
def ball(p,d,c,m=0,N=12,M=7):
    start=len(vtx)
    for j in range(M+1):
        a=pi*(j/M-.5)
        for i in range(N):
            b=2*pi*i/N
            n=np.array([cos(a)*cos(b),cos(a)*sin(b),sin(a)])
            k=n/np.array(d)
            push(np.array(p)+n*d,k/max(.0001,np.linalg.norm(k)),c,m,0)
            if j:
                u=start+j*N+i;v=start+j*N+(i+1)%N
                tri.extend([[u-N,v-N,v],[u-N,v,u]])
def shade(c,f):return tuple(q*f for q in c)
pine=(.68,.56,.426); tar=(.23,.172,.12); rail=(.70,.73,.708); white=(.94,.907,.797)
fa=(.58,.155,.091); steel=(.08,.105,.104); yellow=(1.,.681,.06);orange=(.93,.243,.058)
# Weathered L pier. A board texture is evaluated at world scale in Metal.
for seg in range(2):
    if seg:transform(.986,11.67,0,-pi/2)
    else:transform(0,-1.,0)
    count=25 if seg else 69
    for j in range(count):
        y=(j+.5)*.198
        color=shade(pine,U(.87,1.12))
        if not seg and j==17:color=white
        box((0,y,.395+U(-.002,.002)),(1.97+U(-.012,.012),.191,.09),color,1+seg,U(0,20))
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
for x,y in [(-.876,1.71),(-.876,4.07),(-.875,12.26),(-.875,12.4),(2.62,12.4),(5.62,12.4),(5.62,10.94)]:
    rod((x,y,-.4),(x,y,.80),.093,shade(pine,.74),3,18)
    rod((x,y,.78),(x,y,.812),.095,rail,4,18)
    for k in range(4):rod((x,y,.634+k*.022),(x,y,.655+k*.022),.102,(.65,.53,.36),0,16)
for a,b in zip([-.88,2.62],[2.62,5.62]):
    pipe([(a+(b-a)*t,12.4,.69-.74*t*(1-t)) for t in np.linspace(0,1,18)],.017,(.783,.692,.516))
box((-.855,12.26,1.023),(.087,.087,1.223),shade(fa,1.2),3)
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
ringbuoy((-.79,12.215,1.236),(.62,-.78,0),.315,.072)
# Littoral zone. The raised band at the back becomes the forest floor.
levels=[(-45,4.2),(-8,1.1),(-2,.56),(0,.22),(1.23,.015),(2.05,-.092),(4.,-.52),(7.,-1.42)]
for (y,h),(b,k) in zip(levels,levels[1:]):
    quad([(-60,y,h),(60,y,h),(60,b,k),(-60,b,k)],(.793,.681,.484) if y>-8 else (.252,.311,.152),5)
for i in range(190):
    x=U(-35,35)
    if -15<x<9 and rnd.random()<.93:continue
    y=U(-4,1.45)
    r=U(.073,.573)
    ball((x,y,.16-.19*y),(r,U(.5,1.2)*r,.63*r),shade((.414,.386,.327),U(.62,1.28)),5,7,4)
# Kiosk with a hinged, sun-painted serving hatch. Its hinge is exported as
# metadata so both the live camera and the saved take use the same transform.
transform(-10,-2.38,.615,-.742)
box((0,-1.72,1.29),(4.34,3.37,2.58),fa,3)
box((0,-1.53,.031),(4.99,4.85,.13),tar,1)
for x in np.linspace(-2.11,2.11,40):
    box((x,-.018,1.29),(.098,.054,2.54),shade(fa,U(.83,1.11)),3,U(0,10))
for sign in [-1,1]:
    box((sign*2.174,-1.65,1.301),(.081,3.52,2.59),fa,3)
    box((sign*2.154,.017,1.27),(.144,.152,2.62),white,3)
    box((sign*1.336,.084,1.624),(.112,.147,1.48),white)
    for j in range(25):box((sign*2.233,-.14*j,1.296),(.036,.024,2.54),fa,3)
for y in [-3.61,.573]:
    quad([(-2.51,y,2.578),(0,y,3.785),(2.51,y,2.578),(0,y,2.572)],fa,3)
    for sign in [-1,1]:
        a=Vector((0,y,3.793));b=Vector((sign*2.59,y,2.584))
        rod(a,b,.096,white,0,6)
for s in [-1,1]:
    quad([(0,-3.69,3.80),(s*2.64,-3.69,2.53),(s*2.64,.62,2.53),(0,.62,3.80)],(.18,.21,.203),6)
    for j in range(22):
        y=.60-.198*j
        rod((0,y,3.817),(s*2.64,y,2.55),.025,steel,4,6)
box((0,.035,1.674),(2.62,.08,1.378),(.069,.052,.045))
box((0,.216,.974),(3.10,.64,.119),white,1)
for z in [1.32,1.882]:
    box((0,.084,z),(2.42,.156,.036),(.472,.298,.168))
    for j in range(11):
        x=-1.05+j*.207
        r=U(.04,.081)
        rod((x,.114,z+.026),(x,.114,z+U(.104,.244)),r,rnd.choice([fa,yellow,white,(.24,.49,.42)]))
box((0,.11,2.39),(2.852,.153,.127),white)
# A lettered board across the gable, below a stylised ice-cream sign.
box((0,.128,2.500),(2.94,.062,.150),white,3)
box((0,.606,2.716),(1.72,.040,.236),(.95,.92,.82),0)
for z in [2.594,2.838]:box((0,.622,z),(1.78,.050,.026),shade(fa,.72))
for x in [-.875,.875]:box((x,.622,2.716),(.030,.050,.262),shade(fa,.72))
LETTERS={'K':[((0,0),(0,1)),((0,.44),(.62,1)),((.17,.58),(.66,0))],'I':[((.3,0),(.3,1))],
         'O':[((.33+.33*cos(a),.5+.5*sin(a)),(.33+.33*cos(a+pi/8),.5+.5*sin(a+pi/8))) for a in np.arange(16)*pi/8],
         'S':[((.60,.84),(.42,.99)),((.42,.99),(.16,.97)),((.16,.97),(.04,.78)),((.04,.78),(.14,.58)),((.14,.58),(.50,.44)),
              ((.50,.44),(.62,.24)),((.62,.24),(.48,.03)),((.48,.03),(.18,.01)),((.18,.01),(.02,.17))]}
for k,letter in enumerate('KIOSK'):
    for (a,b),(c,d) in LETTERS[letter]:
        # Seen from the front, the kiosk's own x axis runs right to left.
        x=.665-k*.292
        rod((x-a*.160,.632,2.640+b*.152),(x-c*.160,.632,2.640+d*.152),.0215,(.10,.20,.17),0,6)
rod((0,.656,2.872),(0,.656,3.252),.020,(.921,.612,.26),0,14,.150)
for x,z,c in [(-.110,3.272,white),(.109,3.272,(1,.487,.426)),(0,3.434,(.84,.981,.78))]:
    ball((x,.66,z),(.145,.110,.136),c)
hinge=V((0,.236,2.356))
hatch=True
box((0,.229,1.69),(2.54,.085,1.336),yellow,7)
for z in [1.053,2.313]:box((0,.281,z),(2.49,.018,.041),(.96,.53,.014))
for x in [-1.17,1.17]:box((x,.282,1.695),(.043,.024,1.258),(.964,.53,.014))
rod((0,.268,1.699),(0,.291,1.699),.376,(1.,.922,.431),7,36)
for i in range(16):
    a=i*pi/8
    rod((.43*cos(a),.292,1.699+.43*sin(a)),(.577*cos(a),.292,1.699+.577*sin(a)),.03,(1.,.94,.465),7,6)
for x in [-.48,.48]:box((x,.307,1.098),(.192,.074,.047),steel,4)
hatch=False
for i in range(3):
    box((0,.954+i*.237,-.019-.091*i),(3.867,.232,.115),pine,1)
# Outskirts of the public beach, reeds, beach things and the swimming boundary.
transform(0,0,0)
for j in range(780):
    x=U(-23,22)
    if -15<x<6 and abs(x+5)>1.1:continue
    y=U(-.45,2)
    h=U(.12,.79)
    c=shade((.45,.49,.198),U(.62,1.35))
    p=(x,y,.11-y*.163)
    rod(p,(x+U(-.21,.16),y+.08,p[2]+h),.012,c,0,3,.0009)
for i in range(12):
    x=U(-19,16); y=U(-5,-1)
    if abs(x)<1.6 or -15<x<-6:continue
    transform(x,y,.213-.17*y,U(-.8,.8))
    box((0,0,.026),(1.54,.764,.034),rnd.choice([fa,(.16,.33,.41),white,(.74,.512,.123)]),0)
    for j in range(6):box((-.7+.064*j,0,.047),(.017,.764,.006),white)
for i in range(4):
    x=4.5-6*i
    transform(x,-2.16,.62)
    for y in [-.93,.93]:
        rod((0,y,-.28),(0,y,.292),.061,tar,3)
    box((0,0,.26),(.498,2.1,.066),pine,1)
    box((.253,0,.53),(.068,2.1,.209),pine,1)
    for y in [-.84,.84]:box((.242,y,.357),(.059,.069,.407),steel)
transform(0,0,0)
for j in range(30):
    x=-20+j*1.4;y=19+.32*sin(j*.47)
    ball((x,y,.045),(.138,.138,.152),orange if j%4 else white,8)
    if j:rod((x-1.4,19+.32*sin((j-1)*.47),.02),(x,y,.02),.013,white)
for x in [-19.,17.]:
    for j in range(9):
        ball((x,2+j*1.9,.04),(.13,.13,.15),orange,8)
# Shoreline trees. Each spray of leaves carries its own flat coordinates in the spare
# fractions of the material and variation numbers, and a normal borrowed from the crown.
ground=len(tri)
sprays=[]
def spray(p,d,crown,c,flat=.3):
    p=np.asarray(p,float)
    out_=p-np.asarray(crown,float)
    out_/=max(.01,np.linalg.norm(out_))
    n=np.array([U(-1,1),U(-1,1),U(-1,1)])+out_*.8+[0,0,flat]
    n/=np.linalg.norm(n)
    t=np.cross(n,[U(-1,1),U(-1,1),U(-.4,.4)]);t/=np.linalg.norm(t)
    b=np.cross(n,t)
    sprays.append((p,t*d,b*d*U(.62,.95),out_*.75+n*.25+[0,0,.25],c,rnd.randrange(1,60)))
for j in range(118):
    x,y=U(-36,36),U(-27,-5.7)
    if -14<x<-6 and y>-8:continue
    birch=rnd.random()<.58
    h=U(6,12.5) if birch else U(9,14.5)
    r=U(.075,.15) if birch else U(.13,.23)
    lean=(U(-.4,.5),U(-.2,.5))
    rod((x,y,.3),(x+lean[0],y+lean[1],h),r,(.80,.79,.70) if birch else (.302,.226,.176),9,11,r*.3)
    limbs=11 if birch else 9
    for l in range(limbs):
        a=l*2.4+U(-.4,.4)
        level=U(.36,.97) if birch else U(.58,.99)
        reach=(1.75 if birch else 1.9)*(1.15-level*.75)
        z=h*level
        at=lambda q:(x+lean[0]*q,y+lean[1]*q)
        fork=(*at(level),z)
        tip=(fork[0]+reach*cos(a),fork[1]+reach*sin(a),z+(.55 if birch else .12)*reach)
        rod(fork,tip,r*.23,tar if not birch else (.36,.31,.26),3,5,.012)
        crown=(*at(level),z-.5)
        warm=U(.78,1.28)
        for k in range(9 if birch else 10):
            f=U(.30,1.12)
            spread=.62 if birch else .46
            p=np.array(fork)*(1-f)+np.array(tip)*f+[U(-spread,spread),U(-spread,spread),U(-.55,.42) if birch else U(-.14,.24)]
            c=shade((.315,.405,.130),warm*U(.75,1.2)) if birch else shade((.150,.245,.125),warm*U(.75,1.2))
            spray(p,U(.40,.66) if birch else U(.42,.62),crown,c,.3 if birch else 1.3)
# Shrubs soften the edge of the sand. Keep the middle of the beach clear for the kiosk.
for j in range(560):
    x=U(-35,35)
    y=U(-12,-3.)
    if -15<x<-6 and y>-8:continue
    z=.50-y*.061
    c=shade((.300,.372,.140),U(.60,1.15))
    for k in range(7):
        spray((x+U(-.62,.62),y+U(-.45,.45),z+U(.02,.82)),U(.24,.44),(x,y,z-.15),shade(c,U(.8,1.2)),.5)
# Nearest to the take camera first, so leaves hidden behind other leaves are skipped early.
sprays.sort(key=lambda leaf:math.hypot(leaf[0][0]-5.,leaf[0][1]-11.7))
for p,t,b,n,c,seed in sprays:
    first=len(vtx)
    n=n/np.linalg.norm(n)
    for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]:
        push(p+t*u+b*v,n,c,10+.4*u,seed+.5+.4*v)
    tri.extend([[first,first+1,first+2],[first,first+2,first+3]])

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
# Blender holds a copy of the exact vertices consumed by the device.
data=np.array(vtx,dtype='<f4');indices=np.asarray(tri,dtype='<u4')
mesh=bpy.data.meshes.new('Talluddsbadet')
mesh.from_pydata(data[:,:3].tolist(),[],tri)
ob=bpy.data.objects.new('Friday · L pier and kiosk',mesh)
bpy.context.scene.collection.objects.link(ob)
ob.vertex_groups.new(name="Serving hatch").add(np.where(data[:,11]>.5)[0].tolist(),1.,'REPLACE')
col=mesh.color_attributes.new(name="Pigment",type='FLOAT_COLOR',domain='POINT')
col.data.foreach_set("color",np.column_stack([data[:,8:11]**2.2,np.ones(len(data))]).astype('f').ravel())
bpy.ops.wm.save_as_mainfile(filepath=str(root/'work/opening/Talluddsbadet.blend'))
(out/'Pier.bin').write_bytes(data.tobytes()+indices.tobytes())
(out/'Pier.json').write_text(json.dumps(dict(vertices=len(vtx),indices=indices.size,hinge=hinge.tolist(),parts=[
    dict(name='ground',first=0,count=ground*3),dict(name='foliage',first=ground*3,count=indices.size-ground*3)])))
print('Pier',data.shape,indices.shape,hinge)

