"""The south shore of Lomtjärn: the ground with its road, the track down to the landing and what the
ambulance did to it, then stones, reeds, trees and undergrowth.

The trees and the sprays of leaves are those of the beach, set on this ground instead.
"""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh, shore, roadside
from mesh import *
from shore import stalk, spray
# How high the ground lies, by the distance from the lake. The first four are in the script.
AWAY=np.array([-14,-8,-2.5,-.7,0,.4,1.6,8,13,17,30,45,66]);RISE=np.array([-2.2,-1.6,-.5,-.12,0,.08,.28,.55,.75,.95,1.9,3.3,5.4])
# How far each wheel of the ambulance ran from the middle of the track, and half the width of a rut.
RUT=.82;WIDE=.135
def line(x):
    """Where the lake begins. The same line as shore() in Lake.metal, with two low points further off."""
    x=np.asarray(x,float)
    return .05*np.sin(x*.41+2.4)+.04*np.sin(x*.97)+3.2*np.exp(-((x+27)/8.)**2)+3.9*np.exp(-((x-22)/7.)**2)-34*smooth(31,64,np.abs(x))
def middle(y):
    """The middle of the track, which slants a little on its way down."""
    return -10.2+.6*np.clip((np.asarray(y,float)+15.5)/14,0,1)
def road(x):
    """The middle of the road. Out of sight it bends away from the lake at both ends."""
    x=np.asarray(x,float);return -17-.020*np.maximum(0,-24-x)**2-.022*np.maximum(0,x-23)**2
def off(x,y):
    """How far a place is from the middle of the road."""
    x=np.asarray(x,float);slope=.040*np.maximum(0,-24-x)-.044*np.maximum(0,x-23);return np.abs(y-road(x))/np.sqrt(1+slope**2)
def wheel(x,y,s):
    """How far a place is from the rut on one side. The driver did not hold a straight line."""
    y=np.asarray(y,float);return x-middle(y)-s*RUT-.05*np.sin(y*.9+1.3)-.035*np.sin(y*2.3+.4)
def deep(y):
    """How far the wheels have sunk in, 1 being the most: where they stood and spun. Nothing on the road and the gravel."""
    y=np.asarray(y,float);return smooth(-15.2,-14.0,y)*(1-smooth(-3.1,-1.9,y))*(.56+.44*np.exp(-((y+6.6)/1.6)**2)+.26*np.exp(-((y+11.2)/1.0)**2)+.10*np.sin(y*1.7))
def ruts(x,y):
    """The two furrows, 6 to 9 cm deep, with soft edges and the soil pressed up a little along them."""
    h=0.;d=deep(y);x,y=np.asarray(x,float),np.asarray(y,float)
    for s in (-1,1):
        u=np.abs(wheel(x,y,s)+.018*fbm(x*3.,y*2.2,0,23));lump=fbm(x*5.,y*3.,0,21);tread=np.sin(y*2*pi/.105+s)*smooth(WIDE*.8,WIDE*.3,u)
        h=h-(.082+.022*lump+.004*tread)*(1-smooth(WIDE*.30,WIDE*1.85,u))+(.016+.030*np.maximum(0,lump))*np.exp(-((u-WIDE*2.1)/.10)**2)
    return h*d
# Where water has stayed in the ruts: which one, from, to.
POOLS=((1,-6.15,-5.05),(-1,-7.35,-6.55),(1,-11.75,-10.85),(-1,-11.35,-10.7),(-1,-4.6,-4.05))
def track(y,s):
    """The middle of one rut."""
    y=np.asarray(y,float);return middle(y)+s*RUT+.05*np.sin(y*.9+1.3)+.035*np.sin(y*2.3+.4)
def still(s,y0,kept={}):
    """The level of a pool, a little below where its lower end was."""
    if (s,y0) not in kept:
        y1=next(q[2] for q in POOLS if q[:2]==(s,y0));y=np.linspace(y1-.25,y1,6);kept[s,y0]=float((np.interp(line(track(y,s))-y,AWAY,RISE)-.082*deep(y)).mean())-.004
    return kept[s,y0]
def basin(x,y):
    """How much of the ground has been dug out: the gap between two sheds, and the slip inside the third."""
    a=smooth(2.44,2.66,x)*(1-smooth(4.2,4.3,x))*smooth(-3.72,-3.22,y);b=smooth(3.9,4.1,x)*(1-smooth(8.25,8.75,x-.25*smooth(-2.2,.4,y)))*smooth(-2.9,-2.45,y)
    return np.maximum(a,b)
def beyond(x,y):
    """0 where people walk, 1 a few metres outside it."""
    return smooth(0,4.,np.maximum.reduce([-12.4-x,x-9.8,-19.6-y,0*x]))
def relief(x,y):
    x,y=np.asarray(x,float),np.asarray(y,float);d=line(x)-y
    h=(np.interp(d-.12,AWAY,RISE)+np.interp(d+.12,AWAY,RISE)+2*np.interp(d,AWAY,RISE))/4;inland=smooth(.1,1.4,d);far=beyond(x,y);r=off(x,y)
    h=h+inland*(.007*fbm(x*1.6,y*1.6,0,3)+far*(1-smooth(2.6,1.5,r))*(.20*fbm(x*.30,y*.30,0,5)+.10*fbm(x*1.1,y*1.1,0,7)))
    # Two worn lines on the road with a low back between them, and a ditch on its upper side. The lines are hardly there:
    # sides any steeper shade themselves in the map of the light, and become black streaks.
    rolled=np.exp(-((r-.74)/.30)**2);h=h-.006*rolled+.008*np.exp(-(r/.36)**2)
    h=h-.20*np.exp(-((r-2.35)/.34)**2)*(y<road(x))-.05*np.exp(-((r-2.2)/.3)**2)*(y>road(x))*far
    h=h+ruts(x,y)
    for s,y0,y1 in POOLS:k=smooth(y0-.05,y0+.10,y)*(1-smooth(y1-.10,y1+.05,y))*(1-smooth(.105,.20,np.abs(wheel(x,y,s))));h=h*(1-k)+still(s,y0)*k
    # The doors of the third shed have scraped the gravel. It lies in a low ridge where they stop.
    for hx,s in ((4.80,1),(7.60,-1)):
        q=np.hypot(x-hx,y+7.6);sweep=smooth(-7.45,-7.75,y)*smooth(.35,.8,q);h=h-.010*sweep*(1-smooth(1.26,1.42,q))+.010*np.exp(-((q-1.47)/.075)**2)*sweep
    k=smooth(-7.95,-7.62,y)*smooth(4.5,4.75,x)*(1-smooth(7.65,7.9,x));h=h*(1-k)+np.minimum(h,.507)*k
    # Dug out below the floor of the third shed.
    k=smooth(4.05,4.25,x)*(1-smooth(8.15,8.35,x))*smooth(-7.58,-7.50,y);h=h*(1-k)+np.minimum(h,.24)*k
    k=basin(x,y);return h*(1-k)-.42*k
def growth(x,y):
    """Shares of grass, gravel and forest floor. Forest floor lies on top of grass, so it needs both."""
    x,y=np.asarray(x,float),np.asarray(y,float);d=line(x)-y;r=off(x,y);far=beyond(x,y)
    a,b=fbm(x*.9,y*.9,0,11),fbm(x*2.6,y*2.6,0,12)
    box_=lambda x0,x1,y0,y1,e:smooth(x0-e,x0+e,x+.25*b)*(1-smooth(x1-e,x1+e,x+.25*b))*smooth(y0-e,y0+e,y+.22*b+.12*a)*(1-smooth(y1-e,y1+e,y))
    way=1-smooth(1.5,2.0,r+.35*b);back=np.exp(-(r/.34)**2)*smooth(-.15,.35,a+.3*b)
    landing=box_(-14,-7.2,-2.7,2,.35);strip=box_(-7.8,2.7,-1.55,2,.10)
    # In front of the doors and where trailers go, more gravel than grass.
    apron=np.maximum(box_(-7.6,2.6,-9.9,-8.1,.45)*.62,box_(3.5,9.,-9.6,-7.6,.5)*.95)
    lane=sum(np.exp(-((np.abs(x-c-.35*np.sin(y*.35))-.72)/.22)**2) for c in (6.0,-5.2,.2))*smooth(-15.6,-15.0,y)*(1-smooth(-9.2,-8.2,y))*np.where(x>3,.62,.42)
    passage=box_(-3.05,-1.95,-8.8,-1.2,.22)*.66
    gravel=np.clip(np.maximum.reduce([way*(1-.62*back),landing,strip,apron*(1-.35*smooth(-.1,.5,a)),lane*(.6+.7*b),passage]),0,1)
    ends=np.minimum(1,smooth(-15.2,-14.2,y)*(1-smooth(-2.9,-1.9,y)));bare=sum(1-smooth(WIDE*.7,WIDE*2.2,np.abs(wheel(x,y,s))+.13*b) for s in (-1,1))*ends
    grass=np.where(gravel>0,1-.75*gravel,1.);wood=np.maximum(far*smooth(-.4,.25,a+.9*far-.35),.0)
    # Needles under the pines in the yard and along the track.
    for u,v,q in [*((t[1],t[2],1.5) for t in YARD)]:wood=np.maximum(wood,.85*np.exp(-(np.hypot(x-u,y-v)/q)**2))
    wood=np.maximum(wood,.55*smooth(-.15,.3,a)*smooth(-7.2,-8.6,x)*(1-smooth(-3,-2,y))*smooth(-15.4,-14.6,y))
    wood=np.maximum(wood*(1-way),bare);gravel=gravel*(1-.9*bare);grass=np.maximum(grass,.9*bare)
    edge=smooth(.02,.55,d+.25*b)*far+(1-far);grass=grass*edge;gravel=np.maximum(gravel,(1-edge)*.8)
    mud=np.minimum(1,1.5*deep(y))*sum(1-smooth(WIDE*.45,WIDE*1.35,np.abs(wheel(x,y,s))+.10*b) for s in (-1,1));grass=grass*(1-.86*mud);wood=wood*(1-mud);gravel=np.maximum(gravel,.42*mud)
    # The bare soil below the floor and at the edges of the dug water.
    k=np.clip(basin(x,y)*3,0,1);return grass*(1-k)+.7*k,gravel*(1-k),np.maximum(wood,k)
table=None
WEST,SOUTH=-66,-64
def lookup(x,y):
    """Height and cover at one place, from a table with 10 cm between the rows."""
    global table
    if table is None:X,Y=np.meshgrid(np.arange(WEST,66.1,.1),np.arange(SOUTH,8.1,.1));table=np.stack([relief(X,Y),*growth(X,Y)],-1)
    h,w=table.shape[:2];a,b=min(max((x-WEST)*10,0),w-1.01),min(max((y-SOUTH)*10,0),h-1.01);i,j=int(a),int(b);a-=i;b-=j;q=table[j:j+2,i:i+2]
    return (q[0,0]*(1-a)+q[0,1]*a)*(1-b)+(q[1,0]*(1-a)+q[1,1]*a)*b
def ground(x,y):return relief(x,y) if np.ndim(x) else float(lookup(x,y)[0])
def cover(x,y):return growth(x,y) if np.ndim(x) else lookup(x,y)[1:].tolist()
# The kits of the beach ask these for the height of the ground.
for kit in (shore,roadside):kit.ground,kit.cover=ground,cover
def terrain():
    transform(0,0,0);side=np.array([.18,.40,.53,.61,.67,.72,.77,.82,.87,.92,.97,1.03,1.11,1.24,1.44,1.7,2.05])
    near=np.concatenate([-side[::-1],[0],side])-9.9;step=.17;mid=np.arange(near[-1]+.2,10.3,step)
    out=lambda a,s,end,grow:(lambda q:q)(np.array(list(walk(a,s,end,grow))))
    x=np.concatenate([out(near[0],-.27,-66,1.075)[::-1],near,mid,out(mid[-1],step,66,1.075)])
    y=np.concatenate([out(-19.7,-.2,SOUTH,1.085)[::-1],np.arange(-19.7,-12.2,step),np.arange(-12.2,-3.7,.105),np.arange(-3.7,1.01,step),[1.3,1.8,2.6,4,6,8]]);X,Y=np.meshgrid(x,y)
    # Columns follow the ruts, and rows the edge of the lake.
    X=X+(middle(Y)+9.9)*(1-smooth(2.2,4.6,np.abs(X+9.9)));Y=Y+np.maximum(line(X),-5)*np.exp(-np.maximum(0,-Y)/3.)*smooth(-3.6,-2.0,Y)
    g,s,w=growth(X,Y);d=np.minimum(1,1.6*deep(Y))*sum(1-smooth(WIDE*.6,WIDE*1.7,np.abs(wheel(X,Y,k))) for k in (-1,1))
    first=len(vtx);mesh.sheet(np.stack([X,Y,relief(X,Y)],-1),np.stack([g,s,w],-1),GROUND,1.)
    # Fresh soil in the ruts is darker than old.
    d=(1-.60*np.clip(d,0,1)*(.75+.5*noise(X*9,Y*7,0,61))).ravel()
    for i,k in zip(range(first,len(vtx)),d):v=vtx[i];vtx[i]=(*v[:7],float(k),*v[8:])
    return first,len(vtx)
def walk(a,s,end,grow):
    while (a<end)==(s>0):s*=grow;a+=s;yield a
def shaded(first,last,tree,count,reach=1.5):
    """How much sky each point of the ground sees past what stands on it."""
    from mathutils import Vector
    fan=[Vector(d) for d in rays(count)]
    for i in range(first,last):
        v=vtx[i]
        if abs(v[0])>24 or not -24<v[1]<3:continue
        o=Vector((v[0],v[1],v[2]+.04));total=0.
        for d in fan:hit=tree.ray_cast(o,d,reach)[3];total+=1. if hit is None else (hit/reach)**1.3*.8
        vtx[i]=(*v[:7],v[7]*(.30+.70*total/count),*v[8:])
# Trees that stand where people walk: kind, place, height, girth. From ROADSIDE nothing may stand before the
# third shed: that is the photograph in the paper.
YARD=(('pine',-13.1,-12.9,15.5,.21),('pine',-12.75,-5.4,14.2,.19),('pine',-.35,-14.75,15.0,.20),('birch',2.15,-14.65,11.2,.125),('pine',9.75,-12.7,14.6,.195),('birch',10.35,-10.1,10.6,.12),('birch',-13.5,-9.4,11.4,.13),
    ('pine',10.9,-5.2,13.8,.19),('birch',10.1,-1.1,9.2,.105),('birch',-6.95,-14.35,10.8,.12),('birch',-15.0,-2.2,9.4,.11),('pine',-16.2,-4.6,13.2,.185),('pine',12.6,-2.6,13.4,.185))
def clear(x,y,r=0.):
    """Whether something may grow here: not on the road, the track, the yard, the sheds, or the shingle at the landing
    with its logs, where the branches of a bush would lie across them."""
    if x>-14.7-r and y>-3.3:return y<9 and x>9.6+r and y<=float(line(x))-.35
    if off(x,y)<2.5+r:return False
    if y>float(line(x))-.35:return False
    return not (-12.4-r<x<9.6+r and y>-15.6)
def spruce(x,y,h,rng,low=.05,c=(.150,.205,.105),thick=1.):
    """A grown spruce, narrow and dark. Its branches hang, the lower ones furthest."""
    U=rng.uniform;z=float(ground(x,y));wide=h*U(.135,.17);shore.trunk([(x,y,z-.1),(x,y,z+.12*h),(x,y,z+.55*h),(x,y,z+h*.985)],[.0155*h,.0115*h,.0065*h,.004],(.36,.30,.255),9);n=int((34+11.5*h)*thick);turn=U(0,6.28)
    for k in range(n):
        q=low+(1-low)*(1-(1-(k+U(0,1))/n)**.80);a=turn+k*2.39996+U(-.3,.3);r=wide*(1-q)**.80*U(.35,1.05);p=(x+r*cos(a),y+r*sin(a),z+h*q*.985-.30*r+.05)
        spray(p,(.20+.42*(1-q))*U(.8,1.2)*min(1.2,.45+h*.075)*thick**-.5,(x,y,z+h*q+.55),shade(c,U(.72,1.18)*(.72+.42*q)),rng,.7)
    # The leading shoot.
    for k in range(4):spray((x+U(-.05,.05),y+U(-.05,.05),z+h*(.93+.022*k)),.20-.03*k,(x,y,z+h*.8),shade(c,1.2),rng,.2)
def woods(rng):
    transform(0,0,0);U=rng.uniform;leaf,dark,berry=(.300,.372,.140),(.205,.290,.115),(.250,.330,.130)
    plant=dict(pine=shore.pine,birch=shore.birch)
    for kind,x,y,h,r in YARD:plant[kind](x,y,h,r,rng)
    taken=[(t[1],t[2]) for t in YARD];free=lambda x,y,d:all((x-a)**2+(y-b)**2>d*d for a,b in taken)
    def put(count,area,gap,make,room=.4):
        n=0
        for _ in range(count*40):
            x,y=U(*area[:2]),U(*area[2:])
            if not clear(x,y,room) or not free(x,y,gap):continue
            taken.append((x,y));make(x,y);n+=1
            if n>=count:break
    kinds=lambda p,b,near:lambda x,y:(lambda t:shore.pine(x,y,U(11.5,17),U(.13,.20),rng,U(.46,.62)) if t<p else shore.birch(x,y,U(8,13),U(.08,.13),rng) if t<p+b else spruce(x,y,U(5,15)*near,rng,thick=.92))(rng.random())
    # A dense edge behind the road, thinner wood further in, and both ends of the shore.
    put(30,(-30,30,-24.5,-19.6),2.0,kinds(.40,.22,1.));put(30,(-40,40,-33,-24),2.3,kinds(.42,.12,1.))
    put(15,(-33,-12.6,-15,-.5),2.1,kinds(.40,.30,.8));put(15,(10,33,-15,-.5),2.1,kinds(.40,.30,.8))
    shore.ROUND=.6
    # In depth only the spruces close the view, and they are cheap.
    put(46,(-56,56,-50,-31),2.6,lambda x,y:spruce(x,y,U(8,16),rng,.02,thick=.78) if rng.random()<.72 else shore.pine(x,y,U(12,17),U(.13,.19),rng,.5))
    put(16,(-56,-30,-34,-6),2.6,lambda x,y:spruce(x,y,U(7,14),rng,.02,thick=.82));put(16,(30,56,-36,-6),2.6,lambda x,y:spruce(x,y,U(7,14),rng,.02,thick=.82));shore.ROUND=1.
    # Young spruces, rowan and bilberry between them.
    put(44,(-34,34,-31,-19.4),.9,lambda x,y:roadside.spruce(x,y,U(.7,3.2),rng,(.165,.225,.110)),.1);put(14,(-28,-12.7,-14.6,-1),.9,lambda x,y:roadside.spruce(x,y,U(.6,2.6),rng,(.165,.225,.110)));put(14,(10,28,-14.6,-1),.9,lambda x,y:roadside.spruce(x,y,U(.6,2.6),rng,(.165,.225,.110)))
    bush=lambda w0,w1,h0,h1,n,cs:lambda x,y:shore.bush(x,y,U(w0,w1),U(h0,h1),shade(rng.choice(cs),U(.7,1.12)),rng,n)
    put(120,(-32,32,-32,-19.3),.7,bush(.35,.8,.18,.45,11,(berry,dark)),0.);put(34,(-30,-12.6,-15,-.4),.7,bush(.35,.8,.18,.6,12,(berry,leaf)),0.);put(34,(10,30,-15,-.4),.7,bush(.35,.8,.18,.6,12,(berry,leaf)),0.)
    put(26,(-32,32,-31,-19.5),1.0,bush(.5,1.0,.8,1.9,16,(leaf,dark)),.1)
    put(80,(-62,62,-60,-44),1.4,bush(1.4,2.6,1.4,3.0,12,(dark,)),0.)
    # Alder and willow where the gravel ends, on both sides.
    for x,y,w,h in ((-15.4,-.9,.8,1.3),(-17.2,-.7,1.0,1.7),(-19.4,.1,1.0,1.5),(-22,1.3,1.1,1.8),(10.9,-.9,.7,1.1),(12.6,-.5,.9,1.5),(14.9,.3,1.0,1.6),(17.8,2.2,1.1,1.8),(9.7,-3.0,.55,.9),(3.15,-5.05,.42,.85)):shore.bush(x,y,w,h,shade(leaf,U(.8,1.1)),rng,int(16+16*w))
def snapped(rng,x,y,a,h=.74):
    """A young birch that the ambulance took with it. The top still hangs on by its bark."""
    U=rng.uniform;transform(0,0,0);z=ground(x,y);bark=(.80,.79,.70);d=np.array([cos(a),sin(a)]);foot=np.array([x,y,z-.08]);knee=foot+[.07*d[0],.07*d[1],h]
    shore.trunk([foot,foot+[.01,0,.12],foot*.4+knee*.6,knee],[.047,.036,.032,.030],bark,10)
    # Torn wood where it broke, fresh and pale.
    for k in range(9):q=2*pi*k/9;o=np.array([.020*cos(q),.020*sin(q),0]);rod(knee+o-[0,0,.05],knee+o*1.2+[d[0]*.05,d[1]*.05,U(.03,.15)],.009,shade((.92,.76,.50),U(.85,1.08)),PLAIN,4,.001)
    # From the break to the ground, then along it.
    long=3.9;path=[knee+[0,0,.02]]
    for t in np.linspace(.12,1,9):
        q=np.array([knee[0]+d[0]*long*t+.10*sin(t*5),knee[1]+d[1]*long*t+.12*sin(t*4)]);g=ground(*q);path.append(np.array([*q,max(g+.05+.05*(1-t),knee[2]-1.15*long*t*.42)]))
    shore.trunk(path,np.linspace(.030,.007,len(path)),bark,9)
    for k in range(15):
        t=.22+.78*(k+U(0,1))/15;i=t*(len(path)-1);j=min(int(i),len(path)-2);p=path[j]*(1-i+j)+path[j+1]*(i-j);b=a+rng.choice((-1,1))*U(.4,1.1);l=U(.35,.9)*(1.15-t*.6);tip=p+[l*cos(b),l*sin(b),U(-.02,.30)];tip[2]=max(tip[2],ground(*tip[:2])+.06)
        rod(p,tip,.008,(.36,.30,.25),TIMBER,4,.003)
        for q in np.linspace(.35,1.1,4):s=p*(1-q)+tip*q+[U(-.12,.12),U(-.12,.12),U(-.02,.12)];spray(s,U(.17,.27),p-[0,0,.4],shade((.345,.405,.118),U(.75,1.15)),rng,.5)
def puddles(rng):
    """Brown water that has stayed in the lowest places of the ruts, a few millimetres over a bottom made level for it.
    Metal is the one material that mirrors the sky, and it mirrors far too much. A colour below nothing takes most of that
    away again."""
    transform(0,0,0);U=rng.uniform;mud=(-.92,-.98,-1.10)
    for s,y0,y1 in POOLS:
        m,l=(y0+y1)/2,(y1-y0)/2-.13;level=still(s,y0)+.006;q=np.linspace(0,2*pi,41)[:-1];seed=rng.randrange(99)
        r=1+.16*np.sin(3*q+seed)+.09*np.sin(5*q+2*seed)+.05*np.sin(9*q+seed);y=m+l*np.sin(q)*(.86+.14*np.cos(2*q))*r;x=track(y,s)+.098*np.cos(q)*r*(1-.35*np.abs(np.sin(q))**3);base=len(vtx);push((float(track(m,s)),m,level),(0,0,1),mud,METAL,0)
        for a,b in zip(x,y):push((a,b,level),(0,0,1),mud,METAL,0)
        tri.extend([base,base+1+i,base+1+(i+1)%40] for i in range(40))
def stones(rng):
    """Granite along the shore on both sides of the gravel, round the dug water, and a few in the wood."""
    transform(0,0,0);U=rng.uniform;grey=lambda:shade((.49,.48,.46),U(.78,1.15)) if rng.random()<.8 else shade((.51,.44,.40),U(.8,1.1))
    def one(x,y,r,N=16,M=9,sink=.12,flat=(.5,.8)):rock((x,y,ground(x,y)+r*sink),(r,r*U(.62,.95),r*U(*flat)),rng,grey(),N,M)
    # None may lie behind the snapped birch as seen from the doors: together they looked like an animal.
    for x,y,s in ((-14.6,-.15,.42),(-16.4,.5,.62),(-18.7,.9,.5),(-20.6,2.1,.8),(-24.5,3.1,.9),(-28.4,3.3,1.0),(8.95,.05,.34),(9.7,.55,.46),(11.4,.45,.55),(13.6,1.2,.7),(16.6,2.6,.8),(20.4,3.9,1.0),(24.6,3.7,.9),(-18.9,-10.9,.6),(14.2,-7.6,.9),(-6.2,-21.8,.7),(4.8,-22.6,.9),(17.5,-20.6,.6),(-19,-22,.8)):
        for k in range(rng.randrange(3,6)):r=s*(1 if not k else U(.25,.6));t=U(0,2*pi);q=0 if not k else s*U(.8,1.6);one(x+q*cos(t),y+q*sin(t),r)
    # The edge of the gravel by the gap is held by stones laid on one another, and so is the bank behind it.
    for k in range(9):y=-1.62+k*.215;one(2.60+U(-.03,.05),y+U(-.03,.03),U(.13,.20),14,8,U(-.35,.1))
    for k in range(8):y=-1.5+k*.235;rock((2.70+U(-.02,.05),y,-.02+U(-.03,.03)),(U(.13,.19),U(.12,.16),U(.10,.14)),rng,shade(grey(),.85),13,8)
    for k in range(15):x=2.52+k*.105+U(-.03,.03);one(x,-3.42+U(-.12,.10),U(.10,.21),13,8,U(-.1,.25))
    for k in range(10):one(U(2.55,3.9),U(-4.4,-3.6),U(.07,.17),11,7)
    for k in range(5):rock((2.62+U(-.02,.06),-3.1+k*.36,U(-.05,.06)),(U(.14,.2),U(.13,.18),U(.11,.16)),rng,shade(grey(),.85),13,8)
    for x,y,r in ((3.05,-2.35,.16),(3.5,-1.5,.12),(3.15,-.5,.19)):rock((x,y,-.05),(r,r*.8,r*.6),rng,shade(grey(),.8),14,8)
    # Pebbles at the water's edge and in the gravel.
    for k in range(330):
        x=U(-14.5,2.5);y=float(line(x))-abs(rng.gauss(0,.30))+.05;r=.012+.05*rng.random()**3
        if y>.02 and r<.03:continue
        rock((x,y,ground(x,y)+r*.2),(r,r*U(.6,1),r*U(.4,.7)),rng,grey(),*((6,4) if r>.03 else (5,3)),None,.12,1)
    for k in range(120):x=rng.choice((U(-22,-14),U(8.7,17)));y=float(line(x))-rng.gauss(.05,.35);r=.04+.16*rng.random()**2.5;one(x,y,r,9,6)
    for k in range(70):x,y=U(3.6,8.9),U(-9.3,-7.75);r=U(.008,.024);rock((x,y,ground(x,y)+r*.3),(r,r*.8,r*.6),rng,grey(),5,3,None,.1,1)
    # What the wheels threw up beside the ruts.
    for k in range(300):y=U(-14.6,-3);s=rng.choice((-1,1));x=float(track(y,s))+rng.gauss(0,.17);r=.008+.032*rng.random()**2;rock((x,y,ground(x,y)+r*.3),(r,r*.85,r*.7),rng,shade((.27,.215,.16),U(.7,1.2)) if rng.random()<.88 else grey(),5,3,None,.2,1)
def reeds(rng):
    """Reed on both sides, sedge along the edge, and water lilies where it is shallow."""
    transform(0,0,0);U=rng.uniform
    for x0,x1,count,tall,far in ((-25,-15.2,690,1.5,2.4),(10.2,20.5,640,1.5,2.3),(-40,-31,150,1.6,2),(30,39,150,1.6,2),(8.9,10.4,60,1.0,1.2)):
        for j in range(count):
            x=U(x0,x1);y=float(line(x))+rng.triangular(-.3,far,.6);thick=float(noise(x*.8,y*.8,0,31))
            if thick<U(.18,.62):continue
            h=tall*U(.55,1.1)*(.7+.5*thick);c=shade(rng.choice(((.44,.49,.22),(.55,.53,.29),(.36,.44,.20))),U(.75,1.15));p=(x,y,max(-.02,ground(x,y)));lean=(U(-.12,.16)*h,U(-.12,.12)*h);stalk(p,h,lean,c,rng,.0078,3)
            for k in range(rng.randrange(2,5)):q=U(.25,.8);at=(p[0]+lean[0]*q*q,p[1]+lean[1]*q*q,p[2]+h*q);a=U(0,2*pi);stalk(at,h*U(.12,.26),(cos(a)*h*U(.16,.3),sin(a)*h*U(.16,.3)),shade(c,U(.9,1.2)),rng,.010,2)
            if rng.random()<.35:
                at=np.array([p[0]+lean[0],p[1]+lean[1],p[2]+h*.98])
                for k in range(3):stalk(at-np.array([0,0,.10*k]),.17,(U(.02,.09),U(-.03,.03)),(.42,.33,.25),rng,.016,2)
    for k in range(170):
        a=rng.random()<.5;x=U(-24,-14.6) if a else U(10.5,19);y=float(line(x))+rng.triangular(.8,5.5,2.6);r=U(.055,.115);t=U(0,2*pi)
        if noise(x*.7,y*.7,0,37)<.46:continue
        base=len(vtx);c=shade((.30,.40,.17) if rng.random()<.85 else (.48,.42,.18),U(.8,1.15));push((x,y,.012),(0,0,1),c,PLAIN,0);q=np.linspace(t+.14,t+2*pi-.14,15)
        for e in q:push((x+r*cos(e),y+r*sin(e)*.94,.010+.003*sin(3*e)),(.05*cos(e),.05*sin(e),1),shade(c,.9),PLAIN,0)
        tri.extend([base,base+i,base+i+1] for i in range(1,15))
def nettles(rng,spots):
    """Upright stems with pairs of toothed leaves, crosswise all the way up."""
    U=rng.uniform;transform(0,0,0)
    for x0,y0,rx,ry,n in spots:
        for k in range(n):
            a=U(0,2*pi);q=math.sqrt(rng.random());x,y=x0+rx*q*cos(a),y0+ry*q*sin(a);h=U(.35,.95)*(1.1-.35*q);z=ground(x,y);lean=np.array([U(-.10,.10),U(-.10,.10)])*h;c=shade((.25,.35,.145),U(.75,1.2));stalk((x,y,z),h,lean,shade((.36,.40,.22),U(.8,1.1)),rng,.004,3)
            turn=U(0,pi)
            for i in range(int(4+h*9)):
                f=.22+.78*(i+1)/(5+h*9);p=np.array([x+lean[0]*f*f,y+lean[1]*f*f,z+h*f]);l=(.085+.035*sin(f*pi))*U(.8,1.2)*(1.15-.45*f)
                for s in (0,pi):
                    # Heart-shaped, hanging, folded a little along the middle, with a long tip.
                    b=turn+i*pi/2+s;d=np.array([cos(b),sin(b),-.30]);w=np.array([-sin(b),cos(b),.35])*l;u=np.array([sin(b),-cos(b),.35])*l;low=np.array([0,0,-.10*l]);n_=(cos(b)*.3,sin(b)*.3,.9);base=len(vtx)
                    for e,g in ((p,.62),(p+d*l*.22+w*.31,1.),(p+d*l*.58+w*.22+low,1.04),(p+d*l*1.05+low*3,1.12),(p+d*l*.58+u*.22+low,.92),(p+d*l*.22+u*.31,.88)):push(e,n_,shade(c,g*(.7+.4*f)),BLADE,.35+.6*f)
                    tri.extend([[base,base+1,base+5],[base+1,base+2,base+4],[base+1,base+4,base+5],[base+2,base+3,base+4]])
def tuft(rng,x,y,h,n,c,wide=.0036,parts=2,spread=.05):
    U=rng.uniform;z=ground(x,y)-.01
    for k in range(n):a=U(0,2*pi);r=U(0,spread);l=h*U(.15,.75);stalk((x+r*cos(a),y+r*sin(a),z),h*U(.55,1.15),(l*cos(a),l*sin(a)),shade(c,U(.75,1.25)),rng,wide*U(.7,1.4),parts,root=.72)
def lawn(rng,walls,keep):
    """Rough grass in the yard, longer along walls and round what stands in the way of a scythe."""
    transform(0,0,0);U=rng.uniform;green=((.34,.42,.18),(.40,.46,.21),(.30,.39,.16),(.53,.50,.27),(.46,.46,.24))
    put=0
    for _ in range(60000):
        x,y=U(-13.5,11),U(-20.2,-.2)
        if 2.3<x<8.6 and y>-7.7 or -7.5<x<-3.3 and y>-8.3 or -1.7<x<2.5 and y>-8.1:continue
        g,s,w=cover(x,y);k=g*(1-.95*s)*(1-.72*w)
        if min(abs(float(wheel(x,y,e))) for e in (-1,1))<.19 and -14.6<y<-2.4:continue
        if rng.random()>.30*k**1.6+.05*(s>.3)*(s<.8):continue
        tall=1+.9*float(smooth(.52,.72,noise(x*.55,y*.55,0,51)));tuft(rng,x,y,U(.055,.13)*tall,5,rng.choice(green) if w<.5 else rng.choice(green[1:]),wide=.0046,parts=1 if tall<1.3 else 2);put+=1
        if put>4000:break
    # Along the foot of the walls.
    for (x0,y0),(x1,y1),out,n,h in walls:
        for k in range(n):t=U(0,1);tuft(rng,x0+(x1-x0)*t+U(0,1)*out[0],y0+(y1-y0)*t+U(0,1)*out[1],h*U(.5,1.25),7,rng.choice(green),.0042,2,.06)
    for x,y,r,h,n in keep:
        for j in range(n):a=U(0,2*pi);q=r*U(.95,1.3);tuft(rng,x+q*cos(a),y+q*sin(a),h*U(.6,1.2),8,rng.choice(green),.0040)
    # Edges of the road and the wood behind it. Sedge by the lake.
    for k in range(800):
        x=U(-26,26);s=rng.choice((-1,1,1));y=float(road(x))-s*U(1.62,3.1)
        if y>-15.2 and -12<x<9.6 and rng.random()<.5:continue
        # Pressed flat where a car stands on it.
        tuft(rng,x,y,U(.10,.30)*(.3 if min(abs(x+14.6),abs(x-12.6))<2.5 and -19.2<y<-17.2 else 1),6,rng.choice(green),.0052,2,.08)
    for k in range(420):
        x=rng.choice((U(-24,-14.2),U(8.8,20)));y=float(line(x))-U(-.12,.75);tuft(rng,x,y,U(.18,.42),8,rng.choice(green[2:]),.0044,2,.06)
