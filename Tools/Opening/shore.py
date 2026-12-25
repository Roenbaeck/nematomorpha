"""The cove: sand between two rocky points, lawn, path, stones, reeds and trees."""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh
from mesh import *
# The kiosk stands where the path from the road ends. Its hatch looks at the place where road,
# path and pier meet, and everybody passes.
KIOSK=(-9.2,-4.5);FACING=math.radians(12);YARD=.62
TURN=FACING-pi/2
def yard(x,y):
    """World to the kiosk's own axes: x to the south, y out through the hatch."""
    x,y=np.asarray(x,float)-KIOSK[0],np.asarray(y,float)-KIOSK[1]
    return x*cos(TURN)+y*sin(TURN),-x*sin(TURN)+y*cos(TURN)
def place(x,y,z=0.,a=0.):
    """Set the frame for something in the yard, in the kiosk's axes."""
    transform(KIOSK[0]+x*cos(TURN)-y*sin(TURN),KIOSK[1]+x*sin(TURN)+y*cos(TURN),YARD+z,TURN+a)
def shore(x):
    """Where the lake begins. Lake.metal repeats this line for the colour of the shallows."""
    x=np.asarray(x,float)
    return (1.18+.13*np.sin(x*.41+2.4)+.06*np.sin(x*.97)
        +4.4*np.exp(-((x+29)/14)**2)+5.0*np.exp(-((x-27)/10.5)**2)
        -34*smooth(31,64,np.abs(x)))
FAR=np.array([-9,-6.,-2.8,-.8,0,.45,1.5,3.2,6,9.5,20,60]);UP=np.array([-1.7,-1.42,-.52,-.105,0,.035,.19,.47,.70,.95,1.75,4.6])
ROAD=np.array([(0,-1.2),(-.5,-3.4),(-1.6,-6.),(-2.1,-9.),(-1.2,-13.),(1.8,-18.),(4.2,-25.),(5,-34.),(4.4,-45.),(5.2,-64.)])
def along(x,y,line,wide):
    x,y=np.asarray(x,float),np.asarray(y,float);best=np.full(np.broadcast(x,y).shape,1e3)
    for a,b in zip(line,line[1:]):
        d=b-a;t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/(d@d),0,1)
        best=np.minimum(best,np.hypot(x-a[0]-t*d[0],y-a[1]-t*d[1]))
    return 1-smooth(wide-.35,wide+.35,best)
def near_road(x,y):
    best=99.
    for a,b in zip(ROAD.tolist(),ROAD[1:].tolist()):
        dx,dy=b[0]-a[0],b[1]-a[1];t=min(1,max(0,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
        best=min(best,math.hypot(x-a[0]-t*dx,y-a[1]-t*dy))
    return best
def level(x,y):
    """How much of the ground here belongs to the levelled yard."""
    a,b=yard(x,y)
    # The wall holds the edge towards the beach. Sand has drifted up against its foot, more and
    # more towards the end, where yard and beach run together in one slope.
    drift=np.where(a>-3.44,1.,(.30+.66*smooth(-1.6,1.9,b))*(1-smooth(-.1,1.7,-3.44-a)))
    # Bathers have trodden the last metres flat, so the sand slopes as gently here as elsewhere.
    return (1-smooth(3.0,4.2,a))*drift*smooth(-5.4,-4.4,b)*(1-smooth(2.9,5.6,b))*np.clip((shore(x)-y-.4)/2.4,0,1)**2
def relief(x,y):
    x,y=np.asarray(x,float),np.asarray(y,float);d=shore(x)-y
    h=(np.interp(d-.12,FAR,UP)+np.interp(d+.12,FAR,UP)+2*np.interp(d,FAR,UP))/4
    inland=smooth(.2,1.6,d)
    h=h+inland*(.05*fbm(x*.9,y*.9,0,3)+.10*smooth(3,9,d)*fbm(x*.23,y*.23,0,5))
    # Bare rock lifts the ends of the cove.
    for cx,cy,r,top in [(-29,2.2,6.,.75),(27.5,3.0,5.5,.85)]:
        h=h+top*np.exp(-((x-cx)/r)**2-((y-cy)/(r*.55))**2)*smooth(-.2,1.4,d)
    k=level(x,y)
    return h*(1-k)+YARD*k
def growth(x,y):
    x,y=np.asarray(x,float),np.asarray(y,float);d=shore(x)-y
    bathing=smooth(-17,-13.5,x)*(1-smooth(12,16,x))
    edge=.75+2.35*bathing+1.0*np.exp(-(x/2.4)**2)+.6*fbm(x*.55,y*.55,0,11)
    grass=smooth(-.35,.45,d-edge+.55*fbm(x*2.1,y*2.1,0,12))
    a,b=yard(x,y)
    gravel=np.maximum(along(x,y,ROAD,.92)*smooth(3.4,4.6,d),
        (1-smooth(2.9,3.7,a+.5*fbm(x*1.3,y*1.3,0,8)))*smooth(-3.3,-3.2,a-1.6*smooth(1.8,3.6,b))*smooth(-3.6,-2.6,b)*(1-smooth(3.7,4.9,b+.7*fbm(x*1.1,y*1.1,0,9))))
    path=along(x,y,np.array([KIOSK+np.array([3.9,.9]),(-2.6,-3.6),(-.6,-3.4)]),.75)
    # The short cut from the road to the hatch, the stand for bicycles, and a trail to the hut.
    worn=np.maximum(along(x,y,np.array([(-1.95,-7.6),(-6.3,-4.7)]),.5),along(x,y,np.array([(-1.5,-8.9),(2.2,-9.1)]),.8))
    trail=.5*along(x,y,np.array([(-.8,-4.2),(4.6,-5.3),(8.6,-6.9)]),.35)
    gravel=np.maximum(np.maximum(gravel,path*smooth(2.6,3.6,d)),np.maximum(worn,trail))
    wood=smooth(12.5,16.5,d+3*fbm(x*.21,y*.21,0,14)+.10*np.abs(x))
    return grass,gravel,wood
table=None
def lookup(x,y):
    """Height and cover at one point, from a table with 10 cm between the rows."""
    global table
    if table is None:
        X,Y=np.meshgrid(np.arange(-66,66.1,.1),np.arange(-62,9.1,.1))
        table=np.stack([relief(X,Y),*growth(X,Y)],-1)
    a,b=min(max((x+66)*10,0),1318.99),min(max((y+62)*10,0),708.99);i,j=int(a),int(b);a-=i;b-=j
    q=table[j:j+2,i:i+2]
    return (q[0,0]*(1-a)+q[0,1]*a)*(1-b)+(q[1,0]*(1-a)+q[1,1]*a)*b
def ground(x,y):return relief(x,y) if np.ndim(x) else float(lookup(x,y)[0])
def cover(x,y):
    """Shares of grass, gravel and forest floor."""
    return growth(x,y) if np.ndim(x) else lookup(x,y)[1:].tolist()
def lines(inner,outer,step,grow):
    a,b=inner;mid=list(np.arange(a,b+step*.5,step));q=step;x=mid[-1];right=[]
    while x<outer[1]:q*=grow;x+=q;right.append(x)
    q=step;x=mid[0];left=[]
    while x>outer[0]:q*=grow;x-=q;left.append(x)
    return np.array(left[::-1]+mid+right)
def terrain():
    x=lines((-19,14),(-66,66),.27,1.07);y=lines((-9.5,3.2),(-60,9),.27,1.10)
    X,Y=np.meshgrid(x,y)
    # Rows follow the waterline, so the edge of the lake stays smooth.
    Y=Y+(shore(X)-1.2)*np.exp(-np.maximum(0,-1-Y)/5.)
    Z=ground(X,Y);g,s,w=cover(X,Y)
    transform(0,0,0)
    mesh.sheet(np.stack([X,Y,Z],-1),np.stack([g,s,w],-1),GROUND,1.)
def stones(rng):
    transform(0,0,0);U=rng.uniform
    grey=lambda:shade((.47,.455,.43),U(.78,1.15)) if rng.random()<.75 else shade((.50,.42,.375),U(.8,1.1))
    # Smooth slabs run into the lake at both points.
    for x,y,a,b,h,t in [(-28.5,4.6,3.4,1.9,.75,.2),(-32.2,3.4,2.9,2.0,1.0,.5),(-24.8,3.9,1.9,1.2,.48,-.2),(-30.2,1.6,2.6,1.7,1.2,.1),(-26.6,2.3,1.6,1.1,.8,.7),
                        (26.4,5.6,3.1,2.0,.8,-.2),(30.6,4.6,3.0,2.2,1.1,-.5),(22.9,4.7,1.8,1.1,.5,.3),(28.2,2.9,2.4,1.6,1.25,0),(24.3,2.6,1.5,1.0,.8,.9)]:
        rock((x,y,float(ground(x,y))-.18*h),(a,b,h),rng,grey(),40,19,t,.17,9)
    # Boulders in groups, large ones first with smaller ones against them.
    groups=[(-21.8,.2,.62),(-26.6,2.3,.9),(-18.0,-1.6,.5),(-25.2,4.7,.7),(17.2,1.7,.75),(19.8,3.2,.95),(15.3,-1.8,.55),(21.6,1.2,.6),(-34,1,.9),(33,2.6,.9),(-13.6,-7.6,.55),(11.8,-6.4,.6),(-20,-8,.8)]
    for x,y,s in groups:
        for k in range(rng.randrange(3,6)):
            r=s*(1 if not k else U(.22,.55));t=U(0,2*pi);q=0 if not k else s*U(.8,1.5)
            a,b=x+q*cos(t),y+q*sin(t)
            rock((a,b,float(ground(a,b))+r*.12),(r,r*U(.62,.95),r*U(.5,.78)),rng,grey(),17,10)
    # Cobbles washed up along the ends of the sand, and stones just under and above the water.
    for j in range(330):
        x=rng.choice([-1,1])*U(0,17)
        x=-15.5+x*.75 if x<0 else 13.4+x*.75
        y=float(shore(x))-abs(rng.gauss(0,.42))+U(-.28,.12)
        r=.035+.13*rng.random()**3
        rock((x,y,float(ground(x,y))+r*.15),(r,r*U(.6,1),r*U(.4,.7)),rng,grey(),7,5,None,.16,2)
    for j in range(64):
        x=U(-13,12)
        if abs(x)<1.4:continue
        y=float(shore(x))-U(-.05,.5);r=U(.014,.04)
        rock((x,y,float(ground(x,y))+r*.2),(r,r*.8,r*.6),rng,grey(),6,4,None,.1,1)
def stalk(p,h,lean,c,rng,wide=.007,parts=3,m=BLADE,root=.55):
    """A bent blade that narrows to a point. The variation carries how far up it one is."""
    t=rng.uniform(0,2*pi);s=np.array([cos(t),sin(t),0])*wide
    p=np.asarray(p,float);l=np.array([lean[0],lean[1],0.])
    n=(sin(t)*.6,-cos(t)*.6,.8)
    base=len(vtx)
    for i in range(parts):
        q=i/parts;at=p+np.array([0,0,h*q])+l*q*q
        for e in (-1,1):push(at+s*e*(1-.55*q),n,shade(c,root+(1.05-root)*q),m,q)
        if i:
            j=base+2*i;tri.extend([[j-2,j-1,j+1],[j-2,j+1,j]])
    push(p+np.array([0,0,h*(1-.35*math.hypot(*lean)/max(h,.01))])+l,n,shade(c,1.1),m,1.)
    j=base+2*parts;tri.append([j-2,j-1,j])
def reeds(rng):
    """Beds of reed where nobody bathes, rooted in the shallows."""
    transform(0,0,0);U=rng.uniform
    for x0,x1,count,tall in [(-23.8,-17.3,620,1.55),(13.6,21.0,560,1.5),(-40,-33.5,160,1.6),(33,40,160,1.6)]:
        for j in range(count):
            x=U(x0,x1);y=float(shore(x))+rng.triangular(-.35,2.1,.5)
            thick=float(noise(x*.8,y*.8,0,31))
            if thick<U(.18,.62):continue
            h=tall*U(.55,1.1)*(.7+.5*thick)
            c=shade(rng.choice([(.47,.50,.21),(.56,.53,.26),(.38,.45,.19)]),U(.75,1.2))
            p=(x,y,max(-.02,float(ground(x,y))));lean=(U(-.10,.26)*h,U(-.12,.12)*h)
            stalk(p,h,lean,c,rng,.0075,4)
            for k in range(rng.randrange(2,5)):
                q=U(.25,.8);at=(p[0]+lean[0]*q*q,p[1]+lean[1]*q*q,p[2]+h*q)
                a=U(0,2*pi);stalk(at,h*U(.12,.26),(cos(a)*h*U(.16,.3),sin(a)*h*U(.16,.3)),shade(c,U(.9,1.2)),rng,.010,3)
            if rng.random()<.42:
                at=np.array([p[0]+lean[0],p[1]+lean[1],p[2]+h*.98])
                for k in range(3):stalk(at-np.array([0,0,.10*k]),.17,(U(.02,.09),U(-.03,.03)),(.40,.31,.22),rng,.016,2)
def lawn(rng,keep):
    """Tufts of grass: ragged along the sand, longer around everything that stands in the way."""
    transform(0,0,0);U=rng.uniform
    green=[(.36,.45,.17),(.42,.49,.20),(.31,.41,.15),(.54,.52,.26)]
    def tuft(x,y,h,n,wide=.0035,g=1.):
        z=float(ground(x,y))-.01;c=rng.choice(green) if g>U(.15,.45) else (.60,.54,.32)
        for k in range(n):
            a=U(0,2*pi);r=U(0,.05);l=h*U(.15,.75)
            stalk((x+r*cos(a),y+r*sin(a),z),h*U(.55,1.15),(l*cos(a),l*sin(a)),shade(c,U(.75,1.25)),rng,wide*U(.7,1.4),1 if g>.93 else 2,root=.80)
    put=0
    gen=np.random.default_rng(rng.randrange(9999))
    xs,ys=gen.uniform(-24,20,60000),gen.uniform(-9,4.5,60000);ds=shore(xs)-ys
    for x,y,d in zip(xs.tolist(),ys.tolist(),ds.tolist()):
        if d<.45 or d>9.5:continue
        g,s,w=[float(q) for q in cover(x,y)]
        rim=math.exp(-((g-.45)/.28)**2)*(1-s)*min(1,max(0,(g-.06)*5))
        if rng.random()>.10*g*(1-s)+.60*rim+.10*(s>.15)*(s<.7):continue
        tuft(x,y,U(.05,.11)+.10*rim*U(.4,1.2)*(1+.8*(abs(x)>13)),9,.0035,g)
        put+=1
        if put>5200:break
    for x,y,r,h,n in keep:
        for j in range(n):
            a=U(0,2*pi);q=r*U(.92,1.25)
            tuft(x+q*cos(a),y+q*sin(a),h*U(.6,1.2),9,.0035,.9)
sprays=[];ROUND=1.
def spray(p,d,crown,c,rng,flat=.3,fine=1.):
    U=rng.uniform
    p=np.asarray(p,float);out_=p-np.asarray(crown,float)
    out_/=max(.01,np.linalg.norm(out_))
    n=np.array([U(-1,1),U(-1,1),U(-1,1)])+out_*.8+[0,0,flat];n/=np.linalg.norm(n)
    t=np.cross(n,[U(-1,1),U(-1,1),U(-.4,.4)]);t/=np.linalg.norm(t)
    b=np.cross(n,t)
    sprays.append((p,t*d,b*d*U(.62,.95),out_*.75+n*.25+[0,0,.25],c,rng.randrange(1,60)))
def trunk(points,radii,c,steps=12,m=BARK):
    pts=[np.asarray(p,float) for p in points];a=np.linspace(0,2*pi,int(steps*ROUND),endpoint=False)
    ring=np.stack([np.cos(a),np.sin(a),0*a],-1)
    mesh.sheet(np.stack([p+ring*r for p,r in zip(pts,radii)]),c,m,0,wrap=True)
def crest(at,h,x,y,c,low,wide,n,flat):
    """Leaves around the top of the trunk, so that it does not end as a bare stick."""
    own=random.Random(f'{x:.3f} {y:.3f}');U=own.uniform
    for k in range(n):
        q=low+(1.015-low)*(k+U(0,1))/n;w=wide*(1.12-q)/(1.12-low);p=at(q)+[U(-w,w),U(-w,w),U(-.1,.1)]
        spray(p,U(.62,1.)*(.16+w),at(q)-[0,0,.5],shade(c,U(.8,1.3)),own,flat)
    return U(0,2*pi)
def birch(x,y,h,r,rng):
    U=rng.uniform;z=float(ground(x,y));lean=np.array([U(-.5,.5),U(-.3,.5),0]);sway=np.array([U(-.2,.2),U(-.2,.2),0])
    at=lambda q:np.array([x,y,z-.1])+lean*q*q+sway*sin(q*pi)+[0,0,h*q]
    qs=[0,.02,.06,.15,.3,.45,.6,.75,.9,1.];trunk([at(q) for q in qs],[r*(1.5 if q<.01 else 1.18 if q<.03 else 1-.88*q) for q in qs],(.80,.79,.70),12)
    turn=crest(at,h,x,y,(.345,.405,.118),.80,.46,11,.3)
    for l in range(13):
        q=U(.30,.96) if l else .90;a=turn+l*2.4+U(-.4,.4);reach=1.9*(1.15-q*.72)*h/10
        fork=at(q);tip=fork+[reach*cos(a),reach*sin(a),.55*reach]
        rod(fork,tip,r*.2,(.36,.31,.26),TIMBER,5,.01)
        # Short branches at the top carry small sprays close by, so that none hangs loose in the sky.
        warm=U(.78,1.28);crown=fork-[0,0,.5];near=min(1,(reach/1.5)**1.3)
        for k in range(10):
            f=(.30+.78*(k+U(0,1))/10)*(.55+.45*near);p=fork*(1-f)+tip*f+np.array([U(-.62,.62),U(-.62,.62),U(-.75,.42)])*near
            spray(p,U(.40,.66)*(.45+.55*near),crown,shade((.345,.405,.118),warm*U(.75,1.2)),rng,.3)
def pine(x,y,h,r,rng,low=.56):
    U=rng.uniform;z=float(ground(x,y));lean=np.array([U(-.5,.6),U(-.4,.4),0]);sway=np.array([U(-.25,.25),U(-.25,.25),0])
    at=lambda q:np.array([x,y,z-.1])+lean*q*q+sway*sin(q*pi)+[0,0,h*q]
    qs=[0,.015,.05,.13,.25,.4,.55,.7,.85,1.];trunk([at(q) for q in qs],[r*(1.6 if q<.01 else 1.2 if q<.02 else 1-.8*q) for q in qs],(.40,.325,.275),14)
    # Dead stubs below the crown.
    for k in range(5):
        q=U(.2,low);a=U(0,6.28);rod(at(q),at(q)+[.5*cos(a),.5*sin(a),U(-.1,.15)],.018,(.30,.25,.21),TIMBER,5,.006)
    turn=crest(at,h,x,y,(.198,.240,.100),.93,.42,7,1.3)
    for l in range(13):
        q=low+(1-low)*(l+.5)/13;a=turn+l*2.4+U(-.4,.4);reach=2.5*(1.12-q*.72)*h/12
        fork=at(q);tip=fork+[reach*cos(a),reach*sin(a),.16*reach]
        rod(fork,tip,r*.24,(.34,.24,.17),TIMBER,5,.012)
        warm=U(.78,1.28);crown=fork-[0,0,.5]
        for k in range(12):
            # One after the other along the branch. Towards its thin end they sit close around it.
            f=.34+.72*(k+U(0,1))/12;wide=1-.45*f;p=fork*(1-f)+tip*f+np.array([U(-.6,.6),U(-.6,.6),U(-.24,.40)])*wide
            spray(p,U(.40,.62),crown,shade((.198,.240,.100),warm*U(.75,1.2)),rng,1.3)
def bush(x,y,w,h,c,rng,n=16,low=1.):
    U=rng.uniform;z=float(ground(x,y))
    for k in range(n):
        a=U(0,2*pi);q=math.sqrt(rng.random());up=rng.random()**low
        p=(x+w*q*cos(a),y+w*q*sin(a),z+.08+h*up*(1-.55*q*q))
        spray(p,U(.20,.36)*min(1,.6+h*.5),(x,y,z-.2),shade(c,U(.75,1.2)*(.72+.45*up)),rng,.5)
def woods(rng):
    transform(0,0,0);U=rng.uniform
    # Old pines that the place is named after, standing where people walk among them.
    for x,y,h,r in [(-13.9,-9.4,14.5,.20),(-6.6,-10.6,15.5,.215),(3.2,-14.2,13.6,.19),(10.6,-11.2,12.6,.185),(-17.6,-6.4,13.2,.18),(12.4,-5.2,13.8,.19),(-3.9,-13.4,15,.20),
                    (36.5,-2.5,11.5,.20),(39.2,-4.6,12.4,.21),(-20.6,-7.8,12.8,.18),(25.4,.6,12.0,.21),(29.4,.8,11.0,.19),(22.2,-2.4,12.6,.21),(32.5,-1.2,12.5,.21)]:
        pine(x,y,h,r,rng)
    for x,y,h,r in [(-11.6,-11.2,10.5,.12),(-16.2,-9.8,11.2,.13),(6.2,-13.4,11,.13),(9.8,-9.6,10,.115),(-9.2,-12.6,11.4,.13),(16.4,-3.6,9.6,.11),(19.2,-.8,8.6,.10)]:
        birch(x,y,h,r,rng)
    put=0
    while put<112:
        x,y=U(-42,42),U(-34,-11.5)
        g,s,w=[float(q) for q in cover(x,y)]
        if s>.02 or near_road(x,y)<2.2 or w<U(.2,.9):continue
        if rng.random()<.50:birch(x,y,U(7,12.5),U(.08,.14),rng)
        else:pine(x,y,U(9.5,15),U(.12,.19),rng,U(.42,.6))
        put+=1
    leafy=(.300,.372,.140);dark=(.21,.30,.12)
    put=0
    while put<330:
        x,y=U(-42,42),U(-38,-3)
        g,s,w=[float(q) for q in cover(x,y)]
        if s>.02 or near_road(x,y)<2.1 or w<U(.05,1.):continue
        bush(x,y,U(.45,1.0),U(.35,1.25),shade(rng.choice([leafy,dark]),U(.7,1.15)),rng,14);put+=1
    # A thicket on the crest hides where the ground ends. The road slips through it.
    put=0
    while put<180:
        x,y=U(-64,64),U(-54,-47)
        if near_road(x,y)<2.0:continue
        bush(x,y,U(1.2,2.1),U(1.5,2.8),shade(rng.choice([leafy,dark]),U(.6,.95)),rng,22,2.5);put+=1
    # Willow and alder scrub where the sand ends, a few bushes behind the kiosk.
    for x,y,w,h in [(-18.6,-.6,.9,1.3),(-20.2,-1.4,1.1,1.6),(-22.4,.3,.9,1.1),(-24.4,.8,1.0,1.4),(-19.6,.9,.6,.8),(14.8,-1.0,.9,1.2),(16.6,-.3,1.0,1.5),(18.4,.8,.9,1.2),(20.8,1.4,1.0,1.4),
                    (-13.7,-6.6,.75,1.15),(-13.0,-7.8,.9,1.45),(-15.4,-5.2,.8,1.1)]:
        bush(x,y,w,h,shade(leafy,U(.8,1.1)),rng,int(20+18*w))
def leaves():
    transform(0,0,0)
    for p,t,b,n,c,seed in sprays:
        first=len(vtx);n=n/np.linalg.norm(n)
        for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]:push(p+t*u+b*v,n,c,10+.4*u,seed+.5+.4*v)
        tri.extend([[first,first+1,first+2],[first,first+2,first+3]])
