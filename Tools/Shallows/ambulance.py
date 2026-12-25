"""What the ambulance crew brings to the beach in the last stretch of scene 2: the van on the
road, their open bag, a defibrillator and a folded stretcher.

pier.py calls build() when the beach is finished and shaded, so nothing here darkens or moves
anything that is there at other times. Each thing brings a piece of the ground it stands on, with
its own shade baked in, and the game shows it all together. LATER in furniture.py lists them.
"""
import math
from contextlib import contextmanager
from math import sin, cos, pi
import numpy as np
from mathutils import Vector
import mesh, furniture
from mesh import *
from shore import ground
from furniture import on, ZINC, WEAVE
LEMON=(.930,.800,.102);BLUE=(.075,.245,.545);LIME=(.70,.93,.17);BLACK=(.055,.057,.062);RUBBER=(.036,.037,.040);SILVER=(.60,.62,.63)
WHITE=(.93,.93,.90);AMBER=(.95,.42,.05);LAMP=(.05,.20,.78)
TEXT=(1282,996,252,40);SCREEN=(1282,1044,252,166);STAR=(1538,1890,94,94);PANE=(1636,1890,154,94);PLATE=(769,705,126,30);NUMBER=(899,706,122,28)
FROST=(1672,1992,58,54);DEVICE=(1538,1990,128,56);LABEL=(1736,1992,54,54)
def curve(points,soft=.012):
    """A line through the points with its corners rounded off, as a function."""
    q=np.array(points,float);t=np.linspace(q[0,0],q[-1,0],1601);v=np.interp(t,q[:,0],q[:,1])
    k=np.exp(-.5*(np.arange(-60,61)*(t[1]-t[0])/soft)**2);k/=k.sum()
    v=np.convolve(np.concatenate([2*v[0]-v[60:0:-1],v,2*v[-1]-v[-2:-62:-1]]),k,'valid')
    return lambda z:np.interp(z,t,v)
# The body as level slices, each a rectangle with round corners. In the van's own axes: x to its
# right, y forward, z up from the road. How wide a slice is, where it ends in front and behind,
# and how deep its front corners are.
WIDE=curve([(.27,.945),(.36,.972),(.50,.988),(.74,.998),(1.05,1.),(1.30,.990),(1.60,.966),(1.95,.926),(2.18,.893),(2.32,.862),(2.42,.812),(2.50,.725),(2.55,.60),(2.58,.42),(2.595,.22),(2.60,0)],.010)
NOSE=curve([(.27,2.70),(.36,2.765),(.48,2.80),(.72,2.80),(.90,2.775),(.99,2.72),(1.05,2.60),(1.13,2.38),(1.21,2.14),(1.265,1.98),(1.32,1.915),(2.13,1.205),(2.26,1.06),(2.38,.90),(2.47,.70),(2.53,.46),(2.57,.16),(2.60,-.40)])
TAIL=curve([(.27,-2.75),(.42,-2.79),(1.2,-2.79),(2.2,-2.755),(2.42,-2.72),(2.51,-2.65),(2.57,-2.46),(2.60,-2.1)])
CORNER=curve([(.27,.42),(1.0,.43),(1.25,.46),(1.45,.42),(2.2,.38),(2.60,.42)],.03)
Q=2.7;AXLES=(1.80,-1.48);WHEEL=.350;ARCH=.425
# The heights at which the shell is cut, and the places along its sides beside the arches.
LEVELS=(.27,.31,.36,.43,.54,.68,.82,.92,.99,1.02,1.05,1.09,1.13,1.17,1.21,1.24,1.262,1.285,1.31,1.36,1.50,1.70,1.92,2.08,2.17,2.24,2.31,2.37,2.42,2.46,2.495,2.525,2.55,2.57,2.585,2.595,2.60)
STATIONS=(-2.66,-2.45,-2.2,-2.0,-.85,-.60,-.30,0,.3,.6,.9,1.15)
@contextmanager
def form(**shape):
    """Another van: everything here follows the shape given in place of the one above."""
    old={k:globals()[k] for k in shape};globals().update(shape)
    yield
    globals().update(old)
def bow(x,z):return NOSE(z)-CORNER(z)*(1-(1-np.clip(np.abs(x)/np.maximum(WIDE(z),1e-6),0,1)**Q)**(1/Q))
def stern(x,z):return TAIL(z)+.10*(1-(1-np.clip(np.abs(x)/np.maximum(WIDE(z),1e-6),0,1)**3)**(1/3))
def flank(y,z):
    f=np.clip((y-NOSE(z)+CORNER(z))/CORNER(z),0,1);b=np.clip((TAIL(z)+.10-y)/.10,0,1)
    return WIDE(z)*(1-f**Q)**(1/Q)*(1-b**3)**(1/3)
def skin(face,a,z):
    """Points and normals on one face. `a` runs along the van on its sides and across it at the ends."""
    a,z=np.broadcast_arrays(np.asarray(a,float),np.asarray(z,float));e=.004
    f={'front':bow,'rear':stern}.get(face,flank)
    v=f(a,z);da=(f(a+e,z)-f(a-e,z))/(2*e);dz=(f(a,z+e)-f(a,z-e))/(2*e);one=np.ones_like(v)
    if face=='front':p,n=(a,v,z),(-da,one,-dz)
    elif face=='rear':p,n=(a,v,z),(da,-one,dz)
    else:s=1 if face=='right' else -1;p,n=(s*v,a,z),(s*one,-da,-dz)
    n=np.stack(n,-1);return np.stack(p,-1),n/np.linalg.norm(n,axis=-1,keepdims=True)
def panel(face,corners,c,m=PLAIN,off=.004,r=0.,n=(8,5),rect=None,mirror=False):
    """A panel that follows the body. The corners run from the top left, clockwise as one sees them."""
    a,b,d,e=[np.array(q,float) for q in corners]
    W=(np.linalg.norm(b-a)+np.linalg.norm(d-e))/2;H=(np.linalg.norm(e-a)+np.linalg.norm(d-b))/2
    t=np.linspace(0,1,n[1]+1)
    if r:q=r/H*(1-np.cos(np.linspace(0,pi/2,5)));t=np.concatenate([q,np.linspace(r/H,1-r/H,n[1]+1)[1:-1],1-q[::-1]])
    d_=np.minimum(t,1-t)*H;cut=np.where(d_<r,r-np.sqrt(np.maximum(0,r*r-(r-d_)**2)),0)/W
    s=cut[:,None]+np.linspace(0,1,n[0]+1)[None]*(1-2*cut[:,None]);t=np.broadcast_to(t[:,None],s.shape)
    at=(a*(1-s[...,None])+b*s[...,None])*(1-t[...,None])+(e*(1-s[...,None])+d*s[...,None])*t[...,None]
    p,k=skin(face,at[...,0],at[...,1])
    if rect is None:return grid(p+k*off,k,c,m,0)
    x,y,w,h=np.array(rect)/2048.
    return grid(p+k*off,k,c,uv(SIGN,x+w*(1-s if mirror else s)),y+h*t)
def framed(face,lo,hi,z0,z1):
    """Corners for panel() of an upright rectangle."""
    if face in ('front','left'):lo,hi=hi,lo
    return (lo,z1),(hi,z1),(hi,z0),(lo,z0)
def seam(face,points,w=.011,c=RUBBER,off=.0025,m=PLAIN):
    """A gap between two panels, or a thin strip."""
    q=np.array(points,float);long=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))])
    t=np.unique(np.concatenate([np.linspace(0,long[-1],max(2,int(long[-1]/.12)+1)),long]));q=np.stack([np.interp(t,long,q[:,k]) for k in (0,1)],-1)
    d=np.gradient(q,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);side=np.stack([-d[:,1],d[:,0]],-1)*w/2
    at=np.stack([q-side,q+side]);p,k=skin(face,at[...,0],at[...,1]);grid(p+k*off,k,c,m,0)
def pod(p,d,c,m=PLAIN,e=5.,N=16,M=6):
    """A box with soft edges. The larger `e`, the harder they are."""
    a=np.linspace(-pi/2,pi/2,M+1)[:,None];b=np.linspace(0,2*pi,N,endpoint=False)[None]
    # The poles are exactly points, which lets sheet() give them a direction.
    f=lambda q,k:np.where(np.abs(q)<1e-9,0,np.sign(q)*np.abs(q)**(2/k))
    n=np.stack([f(np.cos(a),e)*f(np.cos(b),e),f(np.cos(a),e)*f(np.sin(b),e),f(np.sin(a),e)*np.ones_like(b)],-1)
    mesh.sheet(n*np.array(d)+np.array(p,float),c,m,0,wrap=True)
def lathe(o,s,profile,c,m=PLAIN,steps=32):
    """Turned about an axis across the van. The profile gives how far out and how far from the axis."""
    q=np.linspace(0,2*pi,steps,endpoint=False)
    pts=np.array([[(o[0]+s*h,o[1]+r*cos(t),o[2]+r*sin(t)) for t in q] for h,r in profile])
    mesh.sheet(pts,c,m,0,wrap=True,flip=s<0)
def shell(paint=LEMON,top=.99,floor=((0,-.02,.33),(1.62,5.1,.10))):
    """The painted body, open where the wheels are. Below `top` its rows bend up over the arches."""
    low=LEVELS[0];edge=float((NOSE(np.linspace(low,top,30))-CORNER(np.linspace(low,top,30))).min())-.004
    arches=[a+ARCH*q for a in AXLES for q in (-1.003,*np.cos(np.linspace(pi-.10,.10,12)),1.003)]
    ys=np.array(sorted([*STATIONS,*arches,edge]));base=TAIL(top)+.10
    rise=np.max([np.where(np.abs(ys-a)<ARCH*1.001,WHEEL+np.sqrt(np.maximum(0,ARCH**2-(ys-a)**2)),low) for a in AXLES],0);rise=np.maximum(rise,low)
    rows=[]
    for z in LEVELS:
        w=float(WIDE(z));half=[(w*q,float(stern(w*q,z)),z) for q in (0,.3,.6,.80,.92,.975)]
        # Along the sides the rows bend up over the arches, and shift with the slope of the screen.
        yc=float(NOSE(z)-CORNER(z));y0=float(TAIL(z))+.10;y=ys if z<=top else y0+(ys-base)*(yc-.004-y0)/(edge-base)
        zs=np.where(z<top,rise+(z-low)*(top-rise)/(top-low),z)
        half+=[(float(flank(a,b)),float(a),float(b)) for a,b in zip(y,zs)]
        turn=np.array([.07,.14,.22,.30,.38,.47,.56,.66,.77,.88,1.])*pi/2
        half+=[(w*cos(q)**(2/Q) if q<pi/2-1e-6 else 0.,yc+float(CORNER(z))*sin(q)**(2/Q),z) for q in turn]
        rows.append(half+[(-x,b,c) for x,b,c in half[-2:0:-1]])
    mesh.sheet(np.array(rows),paint,PLAIN,0,wrap=True)
    # A dark floor. The road under a van gets no sky.
    box(*floor,(.05,.05,.05))
def steel(o,s):
    """A plain rim with eight holes."""
    lathe(o,s,[(.094,.220),(.090,.210),(.050,.198),(.040,.165),(.062,.120),(.074,.085),(.078,.060)],SILVER,METAL);rod((o[0]+s*.06,*o[1:]),(o[0]+s*.092,*o[1:]),.060,(.42,.44,.45),METAL,18,.052)
    for k in range(8):t=k*pi/4+.2;c=np.array([o[0]+s*.052,o[1]+.162*cos(t),o[2]+.162*sin(t)]);rod(c,c+[s*.004,0,0],.027,(.03,.03,.03),PLAIN,10)
    for k in range(6):t=k*pi/3;c=np.array([o[0]+s*.070,o[1]+.088*cos(t),o[2]+.088*sin(t)]);rod(c,c+[s*.012,0,0],.009,(.35,.36,.37),METAL,6)
def wheels(track=.835,rim=steel):
    for y in AXLES:
        for s in (-1,1):
            # The housing, and a plastic lip round the arch.
            q=np.linspace(-.18,pi+.18,17);r=ARCH-.004
            pts=np.array([[(s*x,y+r*cos(t),WHEEL+r*sin(t)) for t in q] for x in (track+.14,.58)]);mesh.sheet(pts,(.035,.035,.036),PLAIN,0,flip=s<0)
            box((s*.575,y,.55),(.02,.86,.56),(.03,.03,.031))
            q=np.linspace(-.17,pi+.17,25);a=y+(ARCH+.004)*np.cos(q);z=WHEEL+(ARCH+.004)*np.sin(q)
            pipe([(s*(float(flank(b,c))-.004),b,c) for b,c in zip(a,z)],.022,BLACK,PLAIN,7)
            first=len(vtx);o=(s*track,y,WHEEL)
            lathe(o,s,[(-.10,.20),(-.108,.27),(-.10,.325),(-.075,WHEEL),(.075,WHEEL),(.10,.328),(.112,.285),(.106,.222),(.092,.214)],(.050,.050,.053))
            for h in (-.04,0,.04):lathe(o,s,[(h-.005,WHEEL+.0015),(h+.005,WHEEL+.0015)],(.02,.02,.02))
            rim(o,s)
            # The driver left the wheel turned a little.
            if y>0:mesh.spin(first,(o[0],y,WHEEL),(0,0,1),.16)
            box((s*(track+.025),y-ARCH-.02,.30),(.20,.012,.24),(.045,.045,.047))
def livery():
    """Two rows of blue and yellow-green along the sides and round the back, name and star."""
    for face in ('left','right'):
        a,b=-2.67,1.97;n=15;w=(b-a)/n
        for r in range(2):
            for k in range(n):
                z=.835+r*.155;panel(face,framed(face,a+k*w,a+(k+1)*w,z,z+.155),(BLUE,LIME)[(k+r)%2],off=.003,n=(3,1))
        for z in (.829,1.151):seam(face,[(a,z),(b,z)],.012,WHITE,.0032)
        panel(face,framed(face,-2.10,.02,2.045,2.045+.330),(1,1,1),rect=TEXT,n=(8,5),off=.003)
        panel(face,framed(face,-2.42,-1.92,1.42,1.92),(1,1,1),rect=STAR,off=.003)
        panel(face,framed(face,-1.62,-1.15,1.235,1.325),(1,1,1),rect=NUMBER,off=.003)
    # In reverse, for whoever sees the van in a mirror.
    panel('front',framed('front',-.60,.60,2.185,2.335),(1,1,1),rect=TEXT,mirror=True,off=.003,n=(12,5))
    panel('front',framed('front',-.66,.66,1.065,1.165),(1,1,1),rect=TEXT,mirror=True,off=.003,n=(12,6))
    for r in range(2):
        for k in range(6):
            z=.835+r*.155;panel('rear',framed('rear',-.93+k*.31,-.62+k*.31,z,z+.155),(BLUE,LIME)[(k+r)%2],off=.003,n=(3,1))
    panel('rear',framed('rear',-.60,.60,2.08,2.27),(1,1,1),rect=TEXT,off=.003)
def glazing():
    # The windscreen in its black surround, wipers parked.
    panel('front',((.80,2.135),(-.80,2.135),(-.925,1.285),(.925,1.285)),RUBBER,off=.006,r=.09,n=(24,9))
    panel('front',((.765,2.105),(-.765,2.105),(-.875,1.345),(.875,1.345)),(1,1,1),off=.010,r=.075,n=(24,9),rect=SCREEN)
    for a,b in (((-.62,1.315),(.10,1.375)),((.12,1.315),(.80,1.40))):
        q=np.linspace(0,1,7);p,n=skin('front',a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q);pipe(p+n*.022,.009,BLACK,PLAIN,5)
        p,n=skin('front',(a[0]*.4+b[0]*.6,a[0]*.75+b[0]*.25),(a[1]*.4+b[1]*.6+.012,1.275));pipe(p+n*.030,.007,BLACK,PLAIN,5)
    for face in ('left','right'):
        a=[(.66,2.02),(1.17,2.02),(1.83,1.335),(.66,1.335)];b=[(.70,1.985),(1.145,1.985),(1.74,1.37),(.70,1.37)]
        if face=='left':a,b=[(q[1],q[0],q[3],q[2]) for q in (a,b)]
        panel(face,a,RUBBER,off=.005,r=.05);panel(face,b,(1,1,1),off=.009,r=.04,rect=PANE)
        # The treatment room has one window on each side.
        panel(face,framed(face,-.86,.14,1.40,2.0),RUBBER,off=.003,r=.07);panel(face,framed(face,-.825,.105,1.435,1.965),(1,1,1),off=.006,r=.055,rect=FROST)
        # Front door, sliding door and its rail.
        seam(face,[(.58,.40),(.58,2.06),(1.15,2.075)]);seam(face,[(.58,.40),(1.335,.40)]);seam(face,[(1.985,1.235),(1.985,.80)])
        if face=='right':
            seam(face,[(.50,.40),(.50,2.06),(-.98,2.06),(-.98,.40),(.50,.40)]);seam(face,[(-1.0,1.36),(-2.58,1.36)],.028,(.10,.10,.10),.004)
        else:seam(face,[(-.98,.40),(-.98,2.06)])
        for y,z in ((.74,1.235),)+(((-.84,1.235),) if face=='right' else ()):
            p,n=skin(face,y,z);s=np.sign(p[0]);pod(p+n*.012,(.018,.095,.021),BLACK,e=3,N=12,M=6)
        # Mirrors on short arms.
        s=1 if face=='right' else -1;p,_=skin(face,1.60,1.40)
        for z in (-.03,.10):pipe([p+[0,0,z],p+[s*.12,.03,z+.02],p+[s*.17,.04,z+.03]],.016,BLACK,PLAIN,7)
        pod(p+[s*.215,.045,.10],(.095,.060,.185),BLACK,e=3.4,N=16,M=10);pod(p+[s*.215,.020,.125],(.077,.045,.135),(.45,.52,.56),METAL,5,16,8);pod(p+[s*.215,.020,-.045],(.072,.045,.034),(.45,.52,.56),METAL,5,16,6)
        pod(p+[s*.225,.098,.125],(.050,.012,.013),AMBER,PLAIN,3,10,6)
        # Reflectors along the sill, lamps under the roof.
        for y in (-2.25,-.45,1.02):
            p,n=skin(face,y,.60);pod(p,(.008,.045,.018),AMBER,PLAIN,3,10,6)
        for y in (-2.20,.36):
            p,n=skin(face,y,2.40);pod(p+n*.012,(.030,.085,.034),(.16,.17,.18),PLAIN,4,12,6);pod(p+n*.032,(.020,.070,.025),WHITE,PLAIN,4,12,6)
def front():
    """Bumper, grille, lamps and bonnet."""
    # A dark bumper that wraps round to the wheels.
    z=np.array([.262,.275,.30,.40,.52,.590,.612,.618]);off=np.array([-.02,.012,.022,.026,.026,.022,.010,-.01]);rows=[]
    for a,o in zip(z,off):
        w,yc,c=float(WIDE(a)),float(NOSE(a)-CORNER(a)),float(CORNER(a))
        half=[(float(flank(b,a))+o,b,a) for b in (AXLES[0]+ARCH+.012,)]+[((w+o)*cos(q)**(2/Q) if q<pi/2-1e-6 else 0.,yc+(c+o)*sin(q)**(2/Q),a) for q in np.linspace(0,1,13)*pi/2]
        rows.append(half+[(-x,b,e) for x,b,e in half[-2::-1]])
    mesh.sheet(np.array(rows),(.105,.108,.112),PLAIN,0)
    panel('front',framed('front',-.50,.50,.315,.425),(.025,.025,.027),off=.029,r=.03)
    for k in range(3):seam('front',[(-.47,.342+k*.028),(.47,.342+k*.028)],.007,(.11,.11,.115),.032)
    panel('front',framed('front',-.26,.26,.468,.578),(1,1,1),off=.031,rect=PLATE,n=(4,1))
    for s in (-1,1):
        p,n=skin('front',s*.66,.375);rod(p+n*.024,p+n*.032,.052,(.03,.03,.03),PLAIN,16);rod(p+n*.030,p+n*.036,.040,(.78,.80,.80),METAL,16)
    panel('front',((.52,.930),(-.52,.930),(-.44,.655),(.44,.655)),(.030,.031,.033),off=.004,r=.035,n=(10,4))
    for k in range(4):
        z=.700+k*.058;w=.435+(z-.655)*.29;seam('front',[(-w,z),(w,z)],.017,(.50,.52,.53),.011,METAL)
    p,n=skin('front',0,.79);rod(p+n*.012,p+n*.020,.062,SILVER,METAL,22);rod(p+n*.019,p+n*.023,.047,(.10,.11,.12),PLAIN,22)
    for s in (-1,1):
        # Headlamps reach round the corners, with the day lights on.
        q=[(s*.925,.985),(s*.555,.915),(s*.545,.715),(s*.930,.755)]
        if s<0:q=[q[1],q[0],q[3],q[2]]
        panel('front',q,(.045,.047,.050),off=.004,r=.045,n=(10,5))
        for x,z,r in ((.665,.815,.066),(.815,.850,.058)):
            p,n=skin('front',s*x,z);rod(p+n*.002,p+n*.010,r,(.80,.82,.83),METAL,20,r*.92);ball(p+n*.006,(r*.62,.022,r*.62),(1.12,1.12,1.06),PLAIN,14,7)
        seam('front',[(s*x,.9035+(x-.575)*.20) for x in np.linspace(.575,.905,9)],.016,(1.25,1.25,1.20),.013)
        p,n=skin('front',s*.912,.805);pod(p+n*.004,(.018,.030,.024),AMBER,PLAIN,3,10,6)
        seam('front',[(s*.865,1.00),(s*.82,1.10),(s*.79,1.262)])
    seam('front',[(-.865,1.0),(.865,1.0)],.010)
    panel('front',((.90,1.300),(-.90,1.300),(-.88,1.262),(.88,1.262)),BLACK,off=.009,n=(20,2))
def rear():
    seam('rear',[(0,.50),(0,2.36)]);seam('rear',[(-.86,.50),(-.86,2.10),(-.78,2.36),(.78,2.36),(.86,2.10),(.86,.50),(-.86,.50)])
    for s in (-1,1):
        q=framed('rear',*sorted((s*.09,s*.74)),1.38,2.0);panel('rear',q,RUBBER,off=.003,r=.06);q=framed('rear',*sorted((s*.12,s*.71)),1.41,1.97);panel('rear',q,(1,1,1),off=.006,r=.05,rect=FROST)
        for z0,z1,c in ((1.34,1.62,(.70,.07,.05)),(1.23,1.33,AMBER),(1.17,1.22,WHITE)):
            p,n=skin('left' if s<0 else 'right',-2.735,(z0+z1)/2);pod(p,(.040,.050,(z1-z0)/2),c,PLAIN,4,12,8)
    pod((0,-2.83,.46),(.92,.10,.075),(.10,.10,.105),PLAIN,6);panel('rear',framed('rear',-.26,.26,.60,.71),(1,1,1),off=.006,rect=PLATE,n=(4,1))
    pod(skin('rear',-.10,1.22)[0]+[0,-.012,0],(.022,.018,.10),BLACK,PLAIN,3,12,8)
def roof():
    pod((0,-1.35,2.625),(.42,.52,.055),(.86,.87,.84),PLAIN,5)
    for k in range(5):box((0,-1.60+k*.10,2.683),(.60,.03,.006),(.20,.21,.21))
    pipe([(.30,-.20,2.58),(.30,-.24,2.72),(.30,-.32,3.02)],.004,BLACK,PLAIN,5);rod((.30,-.20,2.575),(.30,-.20,2.61),.025,BLACK,PLAIN,10,.016)
    # Light bars at the front and at the back.
    for y,w in ((.36,.73),(-2.42,.62)):
        for s in (-1,1):pod((s*w*.70,y,2.560),(.045,.08,.045),BLACK,PLAIN,4,12,6)
        pod((0,y,2.600),(w,.150,.026),(.12,.125,.13),PLAIN,6,28,6)
        for s in (-1,1):pod((s*w*.62,y,2.660),(w*.36,.140,.055),LAMP,PLAIN,5,24,8)
        pod((0,y,2.655),(w*.255,.135,.048),(.62,.65,.66),PLAIN,5,20,8)
def flashers(rng):
    """The blue lamps that are lit. They are a thing of their own, so the game can make them flash."""
    lit=(.30,.62,1.34)
    for y,w,d in ((.36,.73,1),(-2.42,.62,-1)):
        for s in (-1,1):
            for k in range(4):
                x=s*w*(.36+.17*k);pod((x,y+d*.138,2.662),(w*.070,.010,.032),lit,GLOW,4,8,4);pod((x,y,2.712),(w*.070,.095,.006),shade(lit,.8),GLOW,4,8,4)
    for s in (-1,1):p,n=skin('front',s*.30,.79);pod(p+n*.020,(.060,.012,.022),lit,GLOW,4,8,4)
def bend(points,n=5):
    """More points along a line, so that it runs in curves."""
    q=np.array(points,float);q=np.concatenate([2*q[:1]-q[1:2],q,2*q[-1:]-q[-2:-1]]);t=np.linspace(0,1,n,endpoint=False)[:,None];out=[]
    for a,b,c,d in zip(q,q[1:],q[2:],q[3:]):out.append(b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a))))
    return [*np.concatenate(out),q[-2]]
def soft(rows,n,rect,c,flip=False):
    """Woven cloth over a stack of outlines."""
    first=len(vtx);mesh.sheet(np.array(rows),c,SIGN,0,wrap=True,flip=flip);mesh.clad(first,n,rect,len(rows)-1)
def cushion(p,d,c,rng,e=4.5,n=22):
    """A stuffed pouch: bulging sides, a seam round the middle."""
    q=np.linspace(0,2*pi,n,endpoint=False);f=lambda v:np.sign(v)*np.abs(v)**(2/e);seed=rng.uniform(0,9);rows=[]
    for h,g in ((-1,.02),(-1,.86),(-.72,.98),(0,1.02),(.62,.98),(.94,.84),(1.0,.55),(1.0,.02)):
        rows.append(np.stack([p[0]+d[0]*g*f(np.cos(q))*(1+.03*np.sin(3*q+seed)),p[1]+d[1]*g*f(np.sin(q))*(1+.03*np.sin(2*q+seed*2)),p[2]+d[2]*h+.05*d[2]*np.sin(2*q+seed)*(h>.5)],-1))
    soft(rows,n,WEAVE,c)
def rucksack(rng):
    """The emergency bag, unzipped and folded open flat: the packed half and the lid with its pockets."""
    red=(.86,.115,.075);dark=(.40,.045,.035);n=36;q=np.linspace(0,2*pi,n,endpoint=False);f=lambda v:np.sign(v)*np.abs(v)**(2/6)
    def tray(y,w,d,h,lean):
        o=np.stack([w*f(np.cos(q)),d*f(np.sin(q))],-1)
        def ring(g,z):wave=1+.012*np.sin(5*q+lean)*(z>.05);return np.stack([o[:,0]*g*wave,y+o[:,1]*g*wave,np.full(n,z)+.008*np.sin(3*q+lean)*(z>.05)],-1)
        soft([ring(*v) for v in ((.90,0),(1.0,.018),(1.03,h*.45),(1.0,h),(.965,h+.004),(.94,h*.95),(.92,.022),(.02,.022))],n,WEAVE,red)
        # The zip runs along the edge, a reflecting band round the side.
        edge=ring(.985,h+.003);pipe([*edge,edge[0]],.0055,(.09,.09,.095),PLAIN,5)
        for k in (.52,) if h<.1 else (.60,):mesh.sheet(np.array([ring(1.034-.03*max(0,v-.45)/.55,h*v) for v in (k-.012/h,k,k+.012/h)]),(.86,.88,.86),PLAIN,0,wrap=True)
    tray(-.175,.235,.165,.150,.4);tray(.175,.232,.160,.055,1.7)
    # Pouches packed by colour, a small oxygen cylinder down one side.
    for x,y,w,d,h,c in ((-.145,-.110,.070,.078,.060,(.16,.36,.68)),(.005,-.110,.068,.078,.064,(.16,.55,.30)),(-.145,-.262,.070,.062,.058,(.92,.76,.14)),(.005,-.262,.068,.062,.055,(.88,.88,.84))):
        cushion((x,y,.024+h),(w,d,h),c,rng);box((x,y,.026+2*h),(w*1.0,.026,.004),WHITE);pipe([(x-.025,y+.03,.022+2*h),(x,y+.034,.036+2*h),(x+.025,y+.03,.022+2*h)],.004,(.08,.08,.08),PLAIN,5)
    rod((.150,-.300,.088),(.150,-.100,.088),.052,(.90,.91,.89),PLAIN,20);ball((.150,-.100,.088),(.052,.045,.052),(.90,.91,.89),PLAIN,16,8);rod((.150,-.070,.088),(.150,-.030,.088),.020,ZINC,METAL,10);rod((.150,-.255,.088),(.150,-.215,.088),.0527,(.12,.42,.24),PLAIN,20)
    rod((.128,-.036,.088),(.176,-.036,.088),.013,(.10,.10,.11),PLAIN,8)
    # The lid: mesh pockets, one of them emptied on the ground beside it.
    for x,w,c in ((-.115,.095,(.20,.21,.23)),(.100,.105,(.22,.23,.25))):cushion((x,.175,.050),(w,.115,.026),c,rng,6);seam_=[(x-w*.9,.215,.076),(x,.215,.081),(x+w*.9,.215,.076)];pipe(seam_,.0045,(.80,.81,.80),PLAIN,5)
    picture([(-.150,.160,.0795),(-.090,.160,.0795),(-.090,.100,.0790),(-.150,.100,.0790)],LABEL);vtx[-4:]=[(*v[:4],0.,0.,1.,*v[7:]) for v in vtx[-4:]]
    # Shoulder straps and the handle lie out on the ground behind it.
    for s in (-1,1):pipe(bend([(s*.10,-.335,.05),(s*.15,-.40,.035),(s*.19,-.46,.018),(s*.12,-.50,.014),(s*.04,-.43,.02)]),.013,dark,PLAIN,6)
    pipe(bend([(-.05,-.342,.09),(-.045,-.385,.10),(.045,-.385,.10),(.05,-.342,.09)],4),.009,BLACK,PLAIN,6)
    # A pair of torn wrappers.
    for x,y,a in ((-.31,.12,.5),(-.33,-.16,2.1)):
        c,s=cos(a),sin(a);g=np.linspace(-1,1,5);X,Y=np.meshgrid(g*.055,g*.035);Z=.006+.010*np.abs(np.sin(X*60+Y*40+a));grid_=np.stack([x+X*c-Y*s,y+X*s+Y*c,Z],-1);mesh.sheet(grid_,(.88,.90,.90),PLAIN,0)
def defibrillator(rng):
    """The size of a lunch box, standing with its screen turned up. Its leads are plugged in and coiled."""
    first=len(vtx)
    pod((0,0,.082),(.148,.078,.080),(.20,.215,.225),PLAIN,6,28,12)
    for x in (-.132,.132):pod((x,0,.082),(.024,.084,.086),(.46,.62,.12),PLAIN,4,16,10)
    # The face, set back in its rim.
    pod((0,.064,.084),(.114,.020,.066),(.10,.105,.11),PLAIN,8,20,8)
    picture([(.104,.0848,.136),(-.104,.0848,.136),(-.104,.0848,.036),(.104,.0848,.036)],DEVICE,(1.25,1.25,1.25))
    pipe(bend([(-.095,0,.155),(-.090,0,.194),(-.06,0,.206),(.06,0,.206),(.090,0,.194),(.095,0,.155)],3),.011,(.10,.10,.105),PLAIN,8)
    mesh.spin(first,(0,-.06,0),(1,0,0),.22)
    q=np.linspace(0,2*pi*2.3,46);pipe([(-.150,.01,.05),(-.19,.03,.02),*[(-.235-.004*t+.062*cos(t),.045+.052*sin(t),.008+.0022*t) for t in q[4:]]],.0042,(.10,.10,.11),PLAIN,5)
    pipe(bend([(-.150,-.02,.05),(-.20,-.05,.014),(-.27,-.09,.008),(-.33,-.04,.007),(-.36,.03,.007)]),.0042,(.78,.79,.77),PLAIN,5)
def stretcher(rng):
    """A carrying stretcher folded in half, belts and all."""
    cloth_=(.90,.40,.07);tube=(.70,.72,.73);L,W=.50,.255
    for k,z in enumerate((.075,.150)):
        for s in (-1,1):
            pipe([(-L,s*W,z),(L,s*W,z)],.017,tube,METAL,10)
            rod((L,s*W,z),(L+.125,s*W,z),.021,BLACK,PLAIN,10)
            for x in (-L+.10,L-.14):
                if not k:pipe([(x,s*W,z),(x,s*(W-.005),.012),(x+.07,s*(W-.005),.012),(x+.07,s*W,z)],.010,tube,METAL,7)
            pod((-L-.012,s*W,.1125),(.030,.022,.060),(.16,.165,.17),PLAIN,4,12,8)
        for x in (-L+.03,0,L-.03):rod((x,-W,z-.012),(x,W,z-.012),.010,tube,METAL,8)
        x=np.linspace(-L+.02,L-.02,15);y=np.linspace(-1,1,11);X,Y=np.meshgrid(x,y);sag=(1-Y**2)*(.016+.010*np.sin(X*9+k*2))
        up=np.stack([X,Y*(W+.004),z+.020-sag*(1 if k==0 else .7)+.010*(np.abs(Y)<.9)],-1);first=len(vtx);mesh.sheet(up,cloth_,SIGN,0)
        r=np.array(WEAVE)/2048.;u=np.broadcast_to(np.linspace(.03,.97,15),X.shape).ravel();v=np.broadcast_to(np.linspace(.03,.50,11)[:,None],X.shape).ravel()
        for i in range(first,len(vtx)):e=vtx[i];vtx[i]=(*e[:3],uv(SIGN,r[0]+r[2]*u[i-first]),*e[4:7],r[1]+r[3]*v[i-first],*e[8:])
    # Two belts drawn tight round the bundle, with their buckles on top.
    for x in (-.24,.22):
        loop=[(-W-.021,.10),(-W-.018,.166),(-W+.02,.188),(-.12,.180),(.12,.180),(W-.02,.188),(W+.018,.166),(W+.021,.10),(W+.018,.060),(W-.02,.050),(-W+.02,.050),(-W-.018,.060)]
        band=np.array([[(x+e,a,b) for a,b in loop] for e in (-.024,.024)]);mesh.sheet(band,(.07,.07,.075),PLAIN,0,wrap=True)
        pod((x,-.03,.183),(.030,.036,.009),(.55,.57,.58),METAL,4,12,6);pipe(bend([(x,.01,.186),(x+.02,.09,.186),(x+.06,.15,.188),(x+.05,.20,.192)],4),.007,(.07,.07,.075),PLAIN,5)
def gate(rng):
    """The bar at the top of the road, raised to let the van through."""
    first=len(vtx);furniture.bar();mesh.spin(first,(-1.9,0,.95),(0,1,0),-1.32)
def seat(first,feet,lies):
    """Tilt what was built since `first` so that all its feet rest on the slope, or on the towel that lies there."""
    p=np.array([(*mesh.V((x,y,0))[:2],0) for x,y in feet])
    for q in p:
        z=float(ground(*q[:2]));hit=lies.ray_cast(Vector((q[0],q[1],z+.12)),Vector((0,0,-1)),.2)[0];q[2]=z if hit is None else max(z,hit[2])
    a,b,c=np.linalg.lstsq(np.c_[p[:,:2],np.ones(len(p))],p[:,2],rcond=None)[0];n=np.array([-a,-b,1.]);n/=np.linalg.norm(n)
    axis=np.cross([0,0,1.],n);s=np.linalg.norm(axis);o=mesh.P.copy();lift=a*o[0]+b*o[1]+c-o[2]
    if s>1e-6:mesh.spin(first,(0,0,0),mesh.R.T@axis,math.asin(s))
    for i in range(first,len(vtx)):v=vtx[i];vtx[i]=(*v[:2],v[2]+lift,*v[3:])
def footing(soil,first,reach,deep,parts,count,lift=.009):
    """The ground under a thing, laid over the ground that is always there, with the shade of the thing on it."""
    own=np.array([v[:2] for v in vtx[first[1]:]]);low,high=own.min(0)-reach,own.max(0)+reach
    tree=mesh.solid(((first[0],None),));fan=[Vector(d) for d in rays(count)];seen={}
    for t in tri[soil[0]:soil[1]]:
        q=np.array([vtx[i] for i in t]);mid=q[:,:2]
        if (mid.max(0)<low).any() or (mid.min(0)>high).any():continue
        name={}
        for i in range(parts+1):
            for j in range(parts+1-i):
                v=(q[0]*(parts-i-j)+q[1]*i+q[2]*j)/parts;key=(round(v[0],3),round(v[1],3));at=seen.get(key)
                if at is None:
                    o=Vector((v[0],v[1],v[2]+.012));total=0.
                    for d in fan:hit=tree.ray_cast(o,d,deep);total+=1. if hit[0] is None else (hit[3]/deep)**1.2*.7
                    # Towards its edge the patch dips into the ground, and its shade has faded before that.
                    e=np.maximum(0,np.maximum(low+reach-v[:2],v[:2]-high+reach)).max()/reach;edge=1-min(1,e)**2
                    v[7]*=1-.80*(1-total/count)*float(smooth(.36,.90,edge));v[2]+=lift*(1.4*edge-.4)
                    at=seen[key]=len(vtx);vtx.append(tuple(v.tolist()))
                name[i,j]=at
        for i in range(parts):
            for j in range(parts-i):
                tri.append([name[i,j],name[i+1,j],name[i,j+1]])
                if i+j<parts-1:tri.append([name[i+1,j],name[i+1,j+1],name[i,j+1]])
def van(rng):
    shell();wheels();livery();glazing();front();rear();roof()
# Where each thing stands: the function, place and turn, what touches the ground, then for the
# shade how far it reaches out, how high it looks, how finely the ground is cut and how many rays.
VAN=(-1.70,-10.40,.215)
THINGS=[('ambulance',van,VAN,[(s*.84,y) for s in (-1,1) for y in AXLES],(.9,1.5,2,40)),
    ('flashers',flashers,VAN,[(s*.84,y) for s in (-1,1) for y in AXLES],None),
    ('rucksack',rucksack,(-4.42,-.97,.47),[(-.2,-.3),(.2,-.3),(-.2,.3),(.2,.3)],(.30,.40,5,32)),
    ('defibrillator',defibrillator,(-4.44,-.42,-1.25),[(-.12,-.06),(.12,-.06),(-.12,.06),(.12,.06)],(.24,.32,6,32)),
    ('gate',gate,furniture.GATE,None,None),
    ('stretcher',stretcher,(-4.60,-1.70,.30),[(-.4,-.25),(.36,-.25),(-.4,.25),(.36,.25)],(.30,.40,5,32))]
def build(rng,soil,quick=False):
    """`soil` is the stretch of triangles that make up the ground."""
    lies=mesh.solid();start=len(vtx)
    for name,make,(x,y,a),feet,shade_ in THINGS:
        t,v=len(tri),len(vtx);on(x,y,a);make(rng);feet and seat(v,feet,lies);size=len(tri)-t
        if shade_:reach,deep,parts,count=shade_;footing(soil,(t,v),reach,deep,parts,count//2 if quick else count)
        furniture.LATER.append((t,len(tri)));print(name,size,'triangles, ground',len(tri)-t-size)
    mesh.occlude(start,len(vtx),mesh.solid(),8 if quick else 20)
