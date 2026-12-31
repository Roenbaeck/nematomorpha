"""Boats, the trailer, and what one keeps in a boathouse and leaves lying about outside it."""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh, ambulance
from mesh import *
from ambulance import pod
from sheds import turnedto, stick, painted, trim, mix, strap, OLD, RAW, AGED, TAR, IRON, RUST, ZINC, TRIM, MOSS, FLOOR, STAGE, THREE, slope
from land import ground
WOOD=(.80,.66,.47);VARNISH=(.86,.63,.38);ROPE=(.74,.66,.49);NYLON=(.62,.70,.72);RUBBER=(.055,.056,.060);GALV=(.56,.58,.585)
def pole(a,b,r,c,m=BOARD,steps=9,r2=None):
    """A round length of wood with the grain along it. The picture goes half way round and back."""
    a,b=np.asarray(a,float),np.asarray(b,float);L=np.linalg.norm(b-a);d=(b-a)/L;s=np.cross(d,[0,0,1.] if abs(d[2])<.9 else [1.,0,0]);s/=np.linalg.norm(s);u=np.cross(d,s);n=max(1,math.ceil(L/.45));first=len(vtx);h=abs(hash((round(float(a[0]),3),round(float(b[1]),3))))%997/997
    q=np.linspace(0,2*pi,steps,endpoint=False);mesh.sheet(np.array([[a+d*L*f+(s*cos(t)+u*sin(t))*(r+((r if r2 is None else r2)-r)*f) for t in q] for f in np.linspace(0,1,n+1)]),shade(c,1.55),BOARD,0,wrap=True);along(first,steps,n,L,h)
    for p,g,k in ((a,-d,r),(b,d,r if r2 is None else r2)):base=len(vtx);[push(p+(s*cos(t)+u*sin(t))*k,g,shade(c,1.2),uv(BOARD,.5),.045) for t in q];tri.extend([base,base+i,base+i+1] for i in range(1,steps-1))
def along(first,steps,n,L,h):
    """Lays the picture of the wood lengthwise on a round thing that was built ring by ring."""
    row=int(h*5)
    for i in range(first,len(vtx)):j,k=divmod(i-first,steps);v=vtx[i];w=h*7+.41*L*j/n;vtx[i]=(*v[:3],uv(BOARD,1-abs(w%2-1)),*v[4:7],(row+.2+.6*abs(2*k/steps-1))*.0922,*v[8:])
def turned(o,axis,profile,c,m=PLAIN,steps=28,tint=None):
    """A thing off the lathe. The profile runs along the axis as (how far, radius)."""
    o,axis=np.asarray(o,float),np.asarray(axis,float);axis=axis/np.linalg.norm(axis);s=np.cross(axis,[0,0,1.] if abs(axis[2])<.9 else [1.,0,0]);s/=np.linalg.norm(s);u=np.cross(axis,s);q=np.linspace(0,2*pi,steps,endpoint=False)
    pts=np.array([[o+axis*h+s*r*cos(t)+u*r*sin(t) for t in q] for h,r in profile]);mesh.sheet(pts,c if tint is None else np.array([[k]*steps for k in tint]),m,0,wrap=True)
# --- The boat -----------------------------------------------------------------------------------------
def hull(L,B,deep=.15,sheer=(.52,.39,.74)):
    """Half the breadth, the keel and the upper edge along a boat with a square stern, from -1 to 1."""
    wide=lambda v:B/2*np.where(v<-.05,1-.36*np.abs((v+.05)/.95)**2.0,np.maximum(0,1-np.abs((v+.05)/1.05)**2.35)**.80)
    top=lambda v:np.where(v<0,sheer[1]+(sheer[0]-sheer[1])*np.abs(v)**2,sheer[1]+(sheer[2]-sheer[1])*np.abs(v)**2.1)
    low=lambda v:-deep+.13*np.clip(-v,0,1)**2.4+.13*np.clip((v-.62)/.38,0,1)**2.2
    def at(v,s,o=0.):
        """A point of the skin: v along the boat, s from the keel to the upper edge, o outwards."""
        b,k,t=wide(v),low(v),top(v);full=.52+.30*np.clip(np.abs(v+.1),0,1)**2+.42*smooth(-.45,-1.,v);x=b*np.sin(np.clip(s,0,1)**full*pi/2)**(1.05);z=k+(t-k)*s**(1.62-.45*np.clip(v,0,1)**2);return x,z
    return wide,top,low,at
def plank(p,n,k,c):
    """One strip of the square stern, n pointing fore or aft. Three boards make it up."""
    base=len(vtx);v=((k//3)*2+.10+.27*(k%3))*.0922
    for j,q in enumerate(p):push(q,(0,n,0),c,uv(BOARD,.5+.41*q[0]),v+(.27*.0922 if j>1 else 0))
    tri.extend([[base,base+1,base+2],[base,base+2,base+3]])
def grain(make,pts,c,L,rng,flip):
    """A plank that bends: rows across it, columns along it. The picture of the wood follows its length."""
    first=len(vtx);h,w=pts.shape[:2]
    if w>40:make(pts,c,PLAIN,0,flip=flip);return
    make(pts,c,BOARD,0,flip=flip);row=rng.randrange(5);start=rng.random()
    for i in range(first,len(vtx)):j,k=divmod(i-first,w);v=vtx[i];q=start+.41*L*k/(w-1);vtx[i]=(*v[:3],uv(BOARD,1-abs(q%2-1)),*v[4:7],(row+.12+.74*j/(h-1))*.0922,*v[8:])
def boat(rng,L=4.1,B=1.42,out=shade(TAR,1.5),inn=(.95,.86,.71),strakes=6,sole=.062,seats=((-.36,.27),(.18,.26)),rim=WOOD,own=True,fine=34):
    """Clinker-built: every strake laps over the one below. +y towards the bow, the waterline at 0."""
    U=rng.uniform;wide,top,low,at=hull(L,B);V_=np.linspace(-1,.985,fine);y=lambda v:v*L/2
    for s in (-1,1):
        for k in range(strakes):
            a,b=k/strakes,(k+1)/strakes;tone=U(.88,1.14);rows=[]
            q=np.array([a-.018 if k else .0,(a+b)/2,b]);proud=(.018,.009,.0)
            xs,zs=[],[]
            for f in q:x,z=at(V_,f);xs.append(x);zs.append(z)
            X=np.array(xs);Z=np.array(zs);dx,dz=np.gradient(X,axis=0),np.gradient(Z,axis=0);l=np.maximum(1e-6,np.hypot(dx,dz));N_=np.stack([dz/l,-dx/l],-1);o=np.array(proud)[:,None]
            P_=np.stack([s*(X+N_[...,0]*o),np.broadcast_to(y(V_),X.shape),Z+N_[...,1]*o],-1);worn=noise(V_[None]*7+k*3,q[:,None]*9,s,5)
            c=np.array(out)*tone*(.86+.30*worn)[...,None];c=c*np.array((1.06,1.,.62))[:,None,None];foot=smooth(.02,-.06,Z)[...,None];c=c*(1-.4*foot)+np.array((.17,.20,.12))*.4*foot;grain(mesh.sheet,P_,c,L,rng,s<0)
            # The lower edge of the strake, which throws a thin shadow.
            if k:pts=np.stack([P_[0],P_[0]-np.stack([s*N_[0,:,0],0*V_,N_[0,:,1]],-1)*.015],0);grid(pts,np.broadcast_to([0,0,-1.],pts.shape).copy(),shade(out,.20),TIMBER,0)
            t=.013;P_=np.stack([s*(X-N_[...,0]*(t-o)),np.broadcast_to(y(V_),X.shape),Z-N_[...,1]*(t-o)],-1);c=np.array(inn)*U(.86,1.1)*(.84+.28*noise(V_[None]*6+k,q[:,None]*7,s,8))[...,None];grain(mesh.sheet,P_,c,L,rng,s>0)
        # Upper edge: a strip outside and one inside.
        x,z=at(V_,1.);p=np.stack([s*x,y(V_),z],-1)
        for o,w in ((.014,.022),(-.022,.020)):
            q=p+np.stack([s*o*np.ones_like(x),0*x,-.012*np.ones_like(x)],-1);rows=[q+np.array([s*e*w/2,0,h]) for e,h in ((-1,-.022),(-1,.020),(1,.020),(1,-.022))];c=[shade(rim,U(.85,1.0))]*4;mesh.sheet(np.array([rows[0],rows[1]]),c[0],TIMBER,1,flip=s>0);mesh.sheet(np.array([rows[1],rows[2]]),shade(rim,1.08),TIMBER,2,flip=s>0);mesh.sheet(np.array([rows[2],rows[3]]),c[0],TIMBER,3,flip=s>0)
        # Bent ribs, close together.
        for v in np.linspace(-.90,.80,15):
            f=np.linspace(.10,.985,8);x,z=at(np.full(8,v),f);pts=np.stack([s*np.maximum(.0,x-.020),np.full(8,y(v)),z+.006],-1);side=np.array([0,.014,0]);inw=np.array([[-s*.009,0,.004]]);mesh.sheet(np.array([pts-side,pts-side+inw,pts+side+inw,pts+side]),shade(inn,U(.50,.64)),TIMBER,U(0,9),flip=s>0)
        # Knees under the thwarts, and a block with a pin for the oar.
        for v in (-.02,):
            x,z=at(np.array([v]),1.);x,z=float(x[0]),float(z[0]);box((s*(x-.004),y(v),z+.026),(.050,.26,.036),shade(rim,.85),TIMBER,3);
            for e in (-.045,.045):rod((s*(x-.004),y(v)+e,z+.04),(s*(x-.004),y(v)+e,z+.135),.0085,shade(VARNISH,.85),PLAIN,8)
    # The square stern: a thick board of three planks set into the hull, with a cap, the stem and the keel.
    f=np.linspace(0,1,9);x,z=at(np.full(9,-1.),f);h=float(low(np.array(-1.)));stern=y(-1.)
    for o,n,c in ((-.012,-1,out),(.020,1,inn)):
        for k in range(8):plank([(-x[k],stern+o,z[k]),(x[k],stern+o,z[k]),(x[k+1],stern+o,z[k+1]),(-x[k+1],stern+o,z[k+1])],n,k,shade(c,(.86,.96,.90,1.02,.93,1.05,.97,1.0)[k]*(1.06 if own else 2.1)))
    for s in (-1,1):
        for k in range(8):stick((s*x[k],stern-.016,z[k]),(s*x[k+1],stern-.016,z[k+1]),.034,.016,(0,0,1) if k>4 else (s,0,0),shade(out,.62) if own else shade(rim,.80),rng,TIMBER,.4)
    b=float(x[-1]);t=float(z[-1]);stick((-b-.01,stern+.004,t+.004),(b+.01,stern+.004,t+.004),.055,.036,(0,1,0),shade(rim,.95),rng,TIMBER,.4)
    stem=[(0,y(.80),float(low(np.array(.80)))-.02),(0,y(.93),float(low(np.array(.93)))+.02),(0,y(.985)+.02,.12),(0,y(1.0)+.035,.36),(0,y(1.0)+.045,float(top(np.array(1.)))+.05)]
    for p,q in zip(stem,stem[1:]):stick(p,q,.062,.050,(0,1,-.3),shade(out,.60),rng,TIMBER,.3)
    stick((0,stern,h-.018),(0,y(.82),float(low(np.array(.82)))-.018),.045,.05,(1,0,0),shade(out,.56),rng,TIMBER,.5)
    ring=np.linspace(0,2*pi,13);pipe([(0,y(1.0)+.075+.026*cos(q),float(top(np.array(1.)))-.10+.026*sin(q)) for q in ring],.005,IRON,PLAIN,6)
    if not own:return at,y,top
    # Bottom boards lie above the waterline, so that the lake never shows inside.
    g=np.linspace(-.955,.84,26);s_=np.linspace(.02,1,60);half=[]
    for v in g:x,z=at(np.full(60,v),s_);half.append(float(np.interp(sole-.020,z,x)))
    half=np.array(half);pts=np.array([[(e*w,y(v),sole-.022) for e in (-1,1)] for v,w in zip(g,half)]);mesh.sheet(pts,(.045,.040,.034),PLAIN,0)
    for i,c0 in enumerate(np.arange(-.44,.45,.11)):
        ok=[v for v,w in zip(g,half) if abs(c0)+.055<w+.03]
        if ok:stick((c0,y(ok[0])+.01,sole-.006),(c0,y(ok[-1])-.01,sole-.006),.098,.014,(-1,0,0),shade(OLD,U(.62,.82)),rng,step=.45)
    for v,z in seats:x,_=at(np.array([v]),.66);_,_=0,0;w=float(np.interp(z,at(np.full(60,v),s_)[1],at(np.full(60,v),s_)[0]))-.012;stick((-w,y(v),z),(w,y(v),z),.235,.030,(0,1,0),shade(OLD,U(.86,1.0)),rng,step=.35);[box((e*(w-.05),y(v),z-.045),(.09,.05,.06),shade(inn,.56),TIMBER,2) for e in (-1,1)]
    v=-.80;w=float(np.interp(.30,at(np.full(60,v),s_)[1],at(np.full(60,v),s_)[0]))-.012;stick((-w,y(v)-.06,.30),(w,y(v)-.06,.30),.36,.026,(0,1,0),shade(OLD,.9),rng,step=.35)
    # One oar on the thwarts, a bailer, and the painter coiled in the bow.
    first=len(vtx);oar(rng);spin(first,(0,0,0),(0,0,1),.085);move(first,(.24,-1.42,.312));spin(first,(.24,-1.42,.312),(1,0,0),.045)
    pod((-.28,-.55,sole+.055),(.085,.11,.055),(.70,.22,.13),PLAIN,3.2,16,8);pod((-.28,-.55,sole+.085),(.074,.098,.030),(.20,.07,.05),PLAIN,3.2,16,6)
    coil(rng,(.05,1.26,sole+.012),.17,ROPE,.010,5)
    pipe([(0,y(1.)+.05,float(top(np.array(1.)))-.10),(.02,y(.95),.62),(.06,y(.80),.40),(.12,y(.70),.10),(.16,1.30,sole+.03)],.0085,ROPE,PLAIN,6)
def move(first,d):
    d=mesh.R@np.asarray(d,float)
    for i in range(first,len(vtx)):v=vtx[i];vtx[i]=(v[0]+d[0],v[1]+d[1],v[2]+d[2],*v[3:])
def oar(rng,tip=(.86,.84,.78)):
    """From the end of the blade along +y to the grip, 2.6 long. Worn varnish, a leather where the pin sits."""
    prof=((0,.050,.0055),(.015,.063,.007),(.10,.068,.008),(.34,.066,.010),(.52,.050,.014),(.64,.030,.020),(.74,.0225,.0225),(1.30,.0235,.0235),(1.78,.0245,.0245),(2.36,.0230,.0230),(2.40,.0165,.0165),(2.57,.0170,.0170),(2.60,.0120,.0120));q=np.linspace(0,2*pi,12,endpoint=False)
    f=lambda a,e:np.sign(a)*np.abs(a)**(2/e);rows,tint=[],[]
    for y,w,t in prof:
        e=2.0+2.2*max(0,1-y/.55);rows.append(np.stack([w*f(np.cos(q),e),np.full(12,y),t*f(np.sin(q),e)],-1));worn=.5+.5*sin(y*7);c=mix(VARNISH,(.66,.60,.51),.35+.3*worn)
        if y<.16:c=mix(tip,c,smooth(.09,.16,y))
        if y>2.37:c=(.70,.60,.46)
        tint.append([tuple(c)]*12)
    first=len(vtx);mesh.sheet(np.array(rows),np.array(tint)*1.5,BOARD,0,wrap=True,flip=True)
    # As in along(), but the rings of an oar are not evenly spaced.
    for i in range(first,len(vtx)):j,k=divmod(i-first,12);v=vtx[i];vtx[i]=(*v[:3],uv(BOARD,1-abs((.3+.41*prof[j][0])%2-1)),*v[4:7],(2.2+.6*abs(k/6-1))*.0922,*v[8:])
    for y,r,g in ((0,0,-1),(2.6,1,1)):base=len(vtx);[push(p,(0,g,0),(.66,.60,.50),TIMBER,3) for p in rows[-1 if r else 0]];tri.extend([base,base+i,base+i+1] for i in range(1,11))
    turned((0,1.62,0),(0,1,0),((0,.0245),(.004,.0275),(.23,.0275),(.234,.0245)),(.33,.215,.135),PLAIN,14)
    turned((0,1.845,0),(0,1,0),((0,.024),(.002,.036),(.016,.036),(.018,.024)),(.30,.19,.12),PLAIN,14)
# --- Rope, nets, tins -------------------------------------------------------------------------------------
def coil(rng,p,r,c,t=.008,n=6,flat=True):
    """Rope laid down in rings."""
    p=np.asarray(p,float);q=np.linspace(0,2*pi*n,n*15);k=q/(2*pi*n);U=rng.uniform;a=U(0,6);pts=np.stack([p[0]+(r*(1-.30*k)+.012*np.sin(q*1.7+a))*np.cos(q),p[1]+(r*(1-.30*k)+.012*np.cos(q*2.3+a))*np.sin(q),p[2]+t+t*1.5*(k*n%3)*.8+.004*np.sin(q*.7)],-1);pipe(pts,t,c,PLAIN,6)
def hank(rng,p,out_,r,c,t=.008,n=5,drop=1.55):
    """Rope hung over a peg, longer than it is wide, tied round the middle."""
    p,o=np.asarray(p,float),np.asarray(out_,float);side=np.cross([0,0,1.],o);U=rng.uniform
    for k in range(n):
        q=np.linspace(0,2*pi,24);w=r*(.62+.10*k)*U(.9,1.1);h=r*drop*U(.88,1.12);d=.012+.011*k+U(0,.006);a=U(-.15,.15)
        pts=np.array([p+side*(w*sin(e)*(1-.55*cos(e)*.5)*(.55+.45*(1-cos(e))/1.)+a*h*(1-cos(e))*.12)+np.array([0,0,1.])*(-h*(1-cos(e)))+o*(d+.010*sin(3*e+k)) for e in q]);pipe(pts,t,shade(c,U(.86,1.1)),PLAIN,5)
    z=p-np.array([0,0,r*.62]);q=np.linspace(0,2*pi*3,40);pipe([z+side*(r*.36*cos(e))+o*(.034+.034*sin(e))+np.array([0,0,1.])*(.018*e/(2*pi)-.02) for e in q],t*.9,shade(c,.92),PLAIN,5)
def hook(p,out_,c=IRON,l=.075):
    p,o=np.asarray(p,float),np.asarray(out_,float);pipe([p-o*.01,p+o*l*.7,p+o*l+[0,0,.012],p+o*l*1.05+[0,0,.034]],.0055,c,PLAIN,7)
def peg(p,out_,l=.11):p,o=np.asarray(p,float),np.asarray(out_,float);pole(p-o*.02,p+o*l+[0,0,.02],.0115,shade(RAW,.85),BOARD,8,.010)
def net(rng,a,b,drop,out_,c=NYLON,gather=.5,floats=True,cell=.085):
    """A net hung up by its upper line between two points, in loose folds."""
    a,b,o=[np.asarray(q,float) for q in (a,b,out_)];L=np.linalg.norm(b-a);n=int(L/gather/cell/1.4);m=int(drop/cell);U=rng.uniform;s=np.linspace(0,1,n+1);seed=rng.randrange(99)
    X,Y=np.meshgrid(s,np.linspace(0,1,m+1));sag=.10*L*np.sin(pi*X)*(.6+.4*np.sin(X*9+seed)**2);w=.028+.030*Y
    fold=np.sin(X*L*46+seed+2.2*np.sin(Y*3+X*5))*w+.030*fbm(X*7,Y*3,0,seed);P_=a+(b-a)*(X+.012*np.sin(Y*5+X*30))[...,None]+o*(.05+fold)[...,None]+np.array([0,0,1.])*(-sag-Y*drop*(.86+.22*noise(X*4,Y*0,0,seed+1)))[...,None]
    for i in range(0,n+1):pipe(P_[::2,i] if m>7 else P_[:,i],.0011,shade(c,U(.8,1.15)),PLAIN,3)
    for j in range(1,m+1):pipe(P_[j,::2],.0010,shade(c,U(.8,1.1)),PLAIN,3)
    pipe(P_[0],.0045,shade(ROPE,.9),PLAIN,6)
    if floats:
        for i in range(1,n,3):p=P_[0,i]+[0,0,-.016];ball(p,(.018,.018,.034),shade((.62,.44,.27) if i%2 else (.80,.80,.74),U(.85,1.1)),PLAIN,9,6)
def tin(rng,p,r,h,c,label=None,lid=None,rust=.3):
    """A tin or a jar. `label` is a tile of the painted sheet round it."""
    x,y,z=p
    if label:
        first=len(vtx);q=np.linspace(0,2*pi,16,endpoint=False)+rng.uniform(0,6);mesh.sheet(np.array([[(x+r*cos(t),y+r*sin(t),z+h*e) for t in q] for e in (1,.5,0)]),c,SIGN,0,wrap=True,flip=True);mesh.clad(first,16,label,2)
    else:rod((x,y,z),(x,y,z+h),r,c,PLAIN,16)
    for e in (.004,h-.004):rod((x,y,z+e-.003),(x,y,z+e+.003),r+.0016,shade((.52,.47,.42),1-rust*.4),PLAIN,16)
    rod((x,y,z+h),(x,y,z+h+.004),r*.96,lid or (.42,.38,.34),PLAIN,16)
LABEL=lambda i,j:(640+i*128+1,1216+j*144+1,126,142)
def handled(p,q,r,c,rng):pole(p,q,r,shade(c,rng.uniform(.85,1.1)),BOARD,9,r*.92)
# --- The trailer --------------------------------------------------------------------------------------------
def trailer(rng):
    """A home-made boat trailer: angle iron, a flat bed of planks, low boards round it and two rollers.
    It ends in a coupling, and over that in a cross handle to pull it by."""
    U=rng.uniform;transform(0,0,0);iron=GALV
    for s in (-1,1):
        stick((s*.57,-1.22,.485),(s*.57,1.12,.485),.060,.045,(0,0,1),shade(iron,U(.9,1.05)),rng,PLAIN,.6);stick((s*.55,1.10,.480),(s*.035,1.86,.480),.055,.040,(0,0,1),shade(iron,.95),rng,PLAIN,.4)
        # Springs and the ends of the axle.
        for k in range(4):pts=[(s*.60,y,.430-.012*k+.075*(y/.36)**2*(1 if abs(y)<=.36-.06*k else 1)) for y in np.linspace(-.36+.07*k,.36-.07*k,7)];pipe(pts,.011,shade(IRON,1.4),PLAIN,5)
        rod((s*.52,0,.29),(s*.715,0,.29),.030,shade(IRON,1.5),PLAIN,12);box((s*.60,0,.335),(.06,.09,.10),shade(IRON,1.4))
        for y in (-.35,.35):box((s*.60,y,.468),(.045,.05,.06),shade(IRON,1.4))
        # Mudguards.
        q=np.linspace(-.02,pi+.02,17);w=(.705,.890);R_=.345;pts=np.array([[(s*x,R_*cos(e),.29+R_*sin(e)) for e in q] for x in w]);mesh.sheet(pts,(.075,.077,.080),PLAIN,0,flip=s<0);mesh.sheet(pts*[1,.985,1]-[0,0,.004],(.05,.05,.05),PLAIN,0,flip=s>0)
        for x in w:pipe([(s*x,R_*cos(e),.29+R_*sin(e)) for e in q],.006,(.09,.092,.095),PLAIN,5)
        for y in (-.24,.24):rod((s*.58,y,.50),(s*.72,y,.535),.009,shade(IRON,1.5),PLAIN,6)
    rod((-.70,0,.29),(.70,0,.29),.026,shade(IRON,1.5),PLAIN,12)
    for y in (-1.16,-.42,.40,1.06):stick((-.58,y,.482),(.58,y,.482),.05,.045,(0,0,1),shade(iron,U(.85,1.0)),rng,PLAIN,.6)
    # Drawbar: a square tube with a coupling, a jockey wheel folded up, and the handle.
    stick((0,.40,.455),(0,2.28,.455),.060,.060,(1,0,0),shade(iron,.98),rng,PLAIN,.5);pod((0,2.34,.475),(.045,.115,.048),(.16,.165,.17),PLAIN,3.4,16,9);pod((0,2.41,.445),(.040,.050,.035),(.12,.125,.13),PLAIN,2.6,14,8);pipe([(0,2.30,.52),(0,2.36,.545),(0,2.28,.575),(0,2.18,.565)],.010,(.62,.13,.10),PLAIN,8)
    rod((0,2.12,.485),(0,2.50,.612),.017,shade(IRON,1.5),PLAIN,10);rod((0,2.50,.605),(0,2.55,.62),.017,shade(IRON,1.5),PLAIN,10);rod((-.27,2.55,.62),(.27,2.55,.62),.0155,shade(iron,1.05),PLAIN,14)
    for s in (-1,1):rod((s*.145,2.55,.62),(s*.275,2.55,.62),.0195,RUBBER,PLAIN,14);rod((s*.275,2.55,.62),(s*.283,2.55,.62),.0225,RUBBER,PLAIN,14)
    rod((.075,1.62,.30),(.075,1.62,.72),.021,shade(iron,1.05),PLAIN,12);box((.045,1.62,.47),(.05,.07,.06),shade(IRON,1.4));rod((.075,1.62,.72),(.075,1.62,.745),.013,IRON,PLAIN,8);pipe([(.075,1.62,.745),(.075,1.70,.75),(.075,1.72,.79)],.008,shade(IRON,1.4),PLAIN,7)
    first=len(vtx);tyre(rng,(.075,1.56,.262),.075,.045,.036);spin(first,(.075,1.62,.30),(1,0,0),.0)
    # Planks across the bed, and the boards round it.
    y=-1.245
    while y<1.14:
        w=min(U(.125,.150),1.15-y)
        if 1.15-y-w<.05:w=1.15-y
        stick((-.665,y+w/2,.538),(.665,y+w/2,.538),w-.006,.026,(0,1,0),shade(OLD,U(.72,.94)),rng,step=.33);y+=w
    green=(.235,.300,.235)
    for s in (-1,1):
        for k,z in enumerate((.612,.728)):trim((s*.664,-1.25,z),(s*.664,1.15,z),.110,.022,(0,0,1),rng,green,.34)
        for y in (-1.19,-.02,1.09):stick((s*.642,y,.545),(s*.642,y,.785),.045,.022,(0,1,0),shade(OLD,U(.7,.85)),rng,step=.3)
    for y,z1 in ((-1.24,.728),(1.14,.728)):
        for z in (.612,z1):trim((-.652,y,z),(.652,y,z),.110,.022,(0,0,1),rng,green,.34)
    for s in (-1,1):
        for y in (-1.252,1.152):box((s*.655,y,.67),(.055,.004,.20),shade(IRON,1.3));box((s*.677,y-.028*np.sign(y),.67),(.004,.055,.20),shade(IRON,1.3))
    # Rollers for the keel, on brackets just inside both ends.
    for y in (-1.02,.86):
        turned((-.24,y,.625),(1,0,0),((0,.010),(.001,.046),(.03,.050),(.17,.032),(.24,.027),(.31,.032),(.45,.050),(.479,.046),(.48,.010)),(.115,.165,.215),PLAIN,20);rod((-.29,y,.625),(.29,y,.625),.011,ZINC,METAL,8)
        for s in (-1,1):box((s*.272,y,.590),(.008,.060,.085),shade(iron,.95));box((s*.285,y,.555),(.05,.075,.006),shade(iron,.95))
    # Lamps and reflectors behind, and a strap left on one side.
    for s in (-1,1):box((s*.50,-1.262,.475),(.20,.030,.085),(.12,.12,.125));box((s*.53,-1.279,.475),(.115,.008,.070),(.50,.055,.045));box((s*.435,-1.279,.475),(.055,.008,.070),(.76,.36,.07));box((s*.655,1.158,.60),(.045,.006,.030),(.80,.80,.76))
    pts=np.array([[(x,y+e,z) for x,z in ((-.690,.60),(-.688,.79),(-.650,.795),(-.638,.76),(-.632,.62),(-.55,.556),(-.42,.556))] for y,e in ((-.55,-.020),(-.55,.020))]);mesh.sheet(pts,(.76,.33,.10),PLAIN,0,flip=True)
def tyre(rng,o,R_,w,rim,c=(.060,.060,.063)):
    turned((o[0]-w/2,o[1],o[2]),(1,0,0),((0,rim),(-.0+w*.02,R_*.80),(w*.10,R_*.95),(w*.25,R_),(w*.75,R_),(w*.90,R_*.95),(w*.98,R_*.80),(w,rim)),c,PLAIN,26);rod((o[0]-w*.38,o[1],o[2]),(o[0]+w*.38,o[1],o[2]),rim*1.02,shade(GALV,.9),PLAIN,18)
def trailerwheel(rng,s):
    """In its own hub: x along the axle, s towards the outside. Radius .29, width .16."""
    transform(0,0,0);R_,w=.290,.160;rubber=(.062,.062,.065)
    prof=[(-.066,.170),(-.078,.200),(-.080,.235),(-.074,.268),(-.060,.284),(-.052,R_),(.052,R_),(.060,.284),(.074,.268),(.080,.235),(.078,.200),(.066,.170)];turned((0,0,0),(1,0,0),prof,rubber,PLAIN,40)
    # Tread: blocks round the edge, in two rows that do not face each other.
    for k in range(40):
        for e in (-1,1):
            t=(k+.25*(e+1))*2*pi/40;d=np.array([0,cos(t),sin(t)]);u=np.array([0,-sin(t),cos(t)]);a=np.array([e*.010,0,0]);b=np.array([e*.054,0,0]);p=[a-u*.0145,a+u*.0145,b+u*.0165,b-u*.0125];low=.2865;quad([q+d*(R_+.0018) for q in p][::e],shade(rubber,1.12),PLAIN)
    for x in (-.018,.018):turned((x-.003,0,0),(1,0,0),((0,R_+.0005),(.006,R_+.0005)),(.02,.02,.02),PLAIN,40)
    # The rim, painted long ago, with rust where the rain stays.
    face=s*.045;pale=(.70,.69,.64);tint=[pale,shade(pale,.94),mix(pale,RUST,.55),pale,shade(pale,.96),mix(pale,RUST,.35),pale];turned((0,0,0),(s,0,0),((.070,.176),(.060,.168),(.028,.160),(.024,.125),(.046,.095),(.050,.060),(.050,.004)),pale,PLAIN,32,tint);turned((0,0,0),(-s,0,0),((.070,.176),(.060,.168),(.010,.160),(.004,.004)),(.30,.27,.24),PLAIN,32)
    for k in range(4):t=k*pi/2+.4;p=np.array([s*.047,.078*cos(t),.078*sin(t)]);rod(p,p+[s*.014,0,0],.0095,shade(IRON,1.7),PLAIN,6)
    for k in range(8):t=k*pi/4+.1;p=np.array([s*.0255,.140*cos(t),.140*sin(t)]);rod(p,p+[s*.0025,0,0],.013,(.035,.03,.03),PLAIN,10)
    turned((0,0,0),(s,0,0),((.050,.040),(.066,.040),(.074,.032),(.076,.004)),shade(GALV,1.05),PLAIN,16);rod((s*.050,.160,.0),(s*.074,.162,.0),.0045,(.05,.05,.05),PLAIN,6)
# --- What is kept in the shed ----------------------------------------------------------------------------------
def fender(rng,x,y,z):
    """The old tyre on the edge of the stage. It hangs from two turns of rope."""
    R_,r=.285,.082;q=np.linspace(0,2*pi,34,endpoint=False);e=np.linspace(0,2*pi,14,endpoint=False);f=lambda v,k:np.sign(v)*np.abs(v)**(2/k)
    pts=np.array([[(x+r*1.0*f(cos(b),2.8),y+(R_-r+r*f(sin(b),2.6))*cos(a),z+(R_-r+r*f(sin(b),2.6))*sin(a)) for a in q] for b in e]);pts=np.concatenate([pts,pts[:1]]);mesh.sheet(pts,np.array((.075,.076,.078))*(.8+.5*noise(np.linspace(0,9,34)[None]*np.ones((15,1)),np.linspace(0,4,15)[:,None],0,3))[...,None],PLAIN,0,wrap=True,flip=True)
    for d in (-.05,.05):pipe([(5.36,y+d*1.4,STAGE+.012),(5.47,y+d,STAGE+.012),(x-.005,y+d*.6,z+R_-.02),(x+r+.008,y+d*.5,z+R_-.09),(x+.0,y+d*.4,z+R_-2*r-.012),(x-r-.004,y+d*.4,z+R_-.08),(5.462,y+d*.6,STAGE-.03),(5.45,y+d*.9,STAGE+.010)],.0085,ROPE,PLAIN,6)
    rod((5.355,y-.10,STAGE+.012),(5.355,y+.10,STAGE+.012),.013,IRON,PLAIN,8)
def lifejacket(rng,p,out_,c=(.88,.36,.10)):
    """Orange, faded, the kind with a collar. It hangs from a hook by the loop in its neck."""
    p,o=np.asarray(p,float),np.asarray(out_,float);side=np.cross([0,0,1.],o);first=len(vtx);frame=lambda u,w,h:p+side*u+o*w+np.array([0,0,h])
    def cushion(u,w,h,a,b,d,k=1.):
        base=len(vtx);M,N=8,14;g=lambda v,e:np.sign(v)*np.abs(v)**(2/e);rows=[]
        for i in range(M+1):
            t=pi*(i/M-.5);rows.append([frame(u+a*g(cos(t),3.2)*g(cos(q),3.2),w+d*g(cos(t),2.4)*g(sin(q),2.4)*(1+.10*sin(q*3+h*20)),h+b*g(sin(t),4.)) for q in np.linspace(0,2*pi,N,endpoint=False)])
        mesh.sheet(np.array(rows),shade(c,k),SIGN,0,wrap=True,flip=o[0]<0 or o[1]<0);mesh.clad(base,N,(1792,1792,256,256),M)
    for s in (-1,1):cushion(s*.105,.075,-.36,.088,.215,.046,.95 if s<0 else 1.02);cushion(s*.135,.070,-.115,.055,.085,.040,1.0)
    cushion(0,.050,-.085,.125,.085,.036,.92)
    for h in (-.30,-.46):q=np.array([[frame(u,.128,h+e) for u in np.linspace(-.19,.19,5)] for e in (-.016,.016)]);grid(q,np.broadcast_to(o,q.shape).copy(),(.10,.105,.12),PLAIN,0);box(frame(.0,.133,h),np.abs(side)*.055+np.abs(o)*.012+[0,0,.040],(.07,.07,.075))
    pipe([frame(0,.02,.0),frame(-.015,.03,-.02),frame(0,.04,-.04),frame(.015,.03,-.02),frame(0,.02,.0)],.004,(.1,.1,.11),PLAIN,5)
    pipe([frame(.02,.12,-.56),frame(.03,.10,-.68),frame(.01,.11,-.76)],.0035,(.78,.76,.70),PLAIN,4)
def outboard(rng,p,out_):
    """A small old outboard motor, clamped to a plank on the wall."""
    p,o=np.asarray(p,float),np.asarray(out_,float);at=lambda w,u,h:p+o*w+np.cross([0,0,1.],o)*u+np.array([0,0,h]);grey=(.44,.48,.50);first=len(vtx)
    def blob(w,u,h,d,c,e=3.):q=at(w,u,h);pod(q,np.abs(o)*d[0]+np.abs(np.cross([0,0,1.],o))*d[1]+[0,0,d[2]],c,PLAIN,e,18,10)
    blob(.17,0,.20,(.135,.095,.105),(.16,.30,.42),3.4);blob(.17,0,.10,(.125,.088,.030),(.80,.80,.76),4.);blob(.16,0,.31,(.05,.05,.02),(.10,.10,.11),2.5);blob(.17,0,.045,(.09,.07,.045),grey)
    rod(at(.17,0,.03),at(.17,0,-.56),.034,grey,PLAIN,14,.026);blob(.17,0,-.36,(.13,.055,.010),grey,3.);blob(.18,0,-.62,(.115,.030,.034),shade(grey,.92),2.4)
    pts=[at(.13,0,-.62),at(.22,0,-.62),at(.17,0,-.80),at(.12,0,-.78)];blob(.16,0,-.71,(.050,.007,.085),shade(grey,.85),2.6);rod(at(.29,0,-.62),at(.325,0,-.62),.026,shade(grey,.8),PLAIN,12,.012)
    for k in range(3):t=k*2*pi/3;q=at(.300,.058*cos(t),-.62+.058*sin(t));pod(q,np.abs(o)*.010+np.abs(np.cross([0,0,1.],o))*(.018+.030*abs(cos(t)))+[0,0,.018+.030*abs(sin(t))],(.62,.52,.30),PLAIN,2.4,12,7)
    pipe([at(.24,0,.10),at(.29,.07,.15),at(.27,.20,.19),at(.22,.38,.20)],.014,(.10,.10,.11),PLAIN,9)
    for u in (-.06,.06):box(at(.055,u,-.03),np.abs(o)*.075+np.abs(np.cross([0,0,1.],o))*.022+[0,0,.13],shade(grey,.8));rod(at(.0,u,-.07),at(.10,u,-.07),.008,ZINC,METAL,8);rod(at(.10,u-.03,-.07),at(.10,u+.03,-.07),.006,ZINC,METAL,7)
def trap(rng,p,axis,r=.15,l=.46,c=(.10,.13,.12)):
    """A crayfish trap: three hoops with netting."""
    p,a=np.asarray(p,float),np.asarray(axis,float);s=np.cross(a,[0,0,1.]);s/=np.linalg.norm(s);u=np.cross(s,a);ring=lambda h,k=1.:[p+a*h+(s*cos(q)+u*sin(q))*r*k for q in np.linspace(0,2*pi,17)]
    for h in (-l/2,0,l/2):pipe(ring(h),.0042,(.50,.52,.50),PLAIN,5)
    for i in range(16):q=i*pi/8;d=s*cos(q)+u*sin(q);d2=s*cos(q+.38)+u*sin(q+.38);pipe([p-a*l/2+d*r,p+d2*r*.95,p+a*l/2+d*r],.0013,c,PLAIN,3);pipe([p-a*l/2+d2*r,p+d*r*.95,p+a*l/2+d2*r],.0013,c,PLAIN,3)
    for e in (-1,1):
        for k in (.72,.45):pipe([p+a*(e*(l/2-.10*(1-k)))+(s*cos(q)+u*sin(q))*r*k for q in np.linspace(0,2*pi,13)],.0013,c,PLAIN,3)
        for i in range(8):q=i*pi/4;d=s*cos(q)+u*sin(q);rod(p+a*e*l/2+d*r,p+a*e*(l/2-.06)+d*r*.42,.0013,c,PLAIN,3)
def crate(rng,p,a,c=(1,1,1),w=.40,d=.30,h=.24):
    """The kind of crate that bottles come in."""
    transform(*p,a);r=(1536,1728,256,160)
    for q in ([(w/2,d/2,h),(-w/2,d/2,h),(-w/2,d/2,0),(w/2,d/2,0)],[(-w/2,-d/2,h),(w/2,-d/2,h),(w/2,-d/2,0),(-w/2,-d/2,0)],[(-w/2,d/2,h),(-w/2,-d/2,h),(-w/2,-d/2,0),(-w/2,d/2,0)],[(w/2,-d/2,h),(w/2,d/2,h),(w/2,d/2,0),(w/2,-d/2,0)]):picture(q,r,c)
    red=tuple(np.array((.62,.15,.11))*c);box((0,0,.03),(w-.01,d-.01,.02),shade(red,.5));
    for s in (-1,1):box((0,s*(d/2-.004),h-.012),(w+.012,.018,.024),red);box((s*(w/2-.004),0,h-.012),(.018,d+.004,.024),red);turnedto([(s*(w/2-.012),-d/2,0),(s*(w/2-.012),d/2,0),(s*(w/2-.012),d/2,h),(s*(w/2-.012),-d/2,h)],(-s,0,0),shade(red,.45),PLAIN,0);turnedto([(-w/2,s*(d/2-.012),0),(w/2,s*(d/2-.012),0),(w/2,s*(d/2-.012),h),(-w/2,s*(d/2-.012),h)],(0,-s,0),shade(red,.45),PLAIN,0)
def bucket(rng,p,c,r=.135,h=.27,m=PLAIN):
    x,y,z=p;turned((x,y,z),(0,0,1),((0,.004),(.0,r*.76),(h,r),(h+.008,r+.008),(h+.008,r-.004),(h-.01,r-.006),(.02,r*.74),(.02,.004)),c,m,20,[shade(c,k) for k in (.8,.92,1.,1.05,1.,.75,.45,.42)])
    q=np.linspace(0,pi,13);a=rng.uniform(0,3);pipe([(x+(r+.004)*cos(e)*cos(a)-.6*r*sin(e)*sin(a),y+(r+.004)*cos(e)*sin(a)+.6*r*sin(e)*cos(a),z+h-.01-.05*sin(e)) for e in q],.0028,(.45,.46,.46),PLAIN,5)
def workbench(rng):
    """Narrow, along the east wall just inside the doors, with a vice and what a motor needs."""
    U=rng.uniform;x0,x1,y0,y1=7.86,8.30,-7.10,-5.62;z=FLOOR+.86
    for k in range(3):stick((x0+.074+k*.146,y0,z-.02),(x0+.074+k*.146,y1,z-.02),.142,.042,(-1,0,0),shade(OLD,U(.62,.82)),rng,step=.35)
    for y in (y0+.07,y1-.07):
        for x in (x0+.06,x1-.03):stick((x,y,FLOOR),(x,y,z-.04),.075,.065,(1,0,0),shade(OLD,U(.6,.8)),rng,step=.4)
        stick((x0+.02,y,z-.09),(x1,y,z-.09),.09,.035,(0,0,1),shade(OLD,.7),rng)
    stick((x0+.03,y0+.03,z-.095),(x0+.03,y1-.03,z-.095),.10,.028,(0,0,1),shade(OLD,.75),rng,step=.4)
    for k in range(2):stick((x0+.10+k*.19,y0+.05,FLOOR+.24),(x0+.10+k*.19,y1-.05,FLOOR+.24),.17,.022,(-1,0,0),shade(OLD,.68),rng,step=.5)
    # The vice at the northern end.
    v=np.array([x0+.06,y1-.24,z]);c=(.16,.21,.245);box(v+[.04,0,.02],(.17,.12,.04),c);pod(v+[.03,0,.085],(.085,.045,.05),c,PLAIN,4);box(v+[-.045,0,.118],(.022,.115,.045),(.38,.39,.40),METAL);box(v+[-.085,0,.118],(.022,.115,.045),(.38,.39,.40),METAL);pod(v+[-.115,0,.085],(.035,.042,.048),c,PLAIN,4);rod(v+[-.15,0,.075],v+[-.215,0,.075],.013,(.45,.46,.47),METAL,10);rod(v+[-.205,-.085,.050],v+[-.205,.085,.10],.0065,(.5,.51,.52),METAL,8)
    # On the bench and under it.
    tin(rng,(8.14,-6.98,z),.048,.13,(.92,.92,.92),LABEL(1,1));tin(rng,(8.03,-6.88,z),.050,.12,(.85,.85,.85),LABEL(3,0));tin(rng,(8.19,-6.79,z),.036,.10,(.42,.45,.44));tin(rng,(8.16,-6.68,z),.055,.075,(.26,.31,.30));tin(rng,(8.22,-6.56,z),.042,.15,(.66,.60,.42))
    for k in range(9):a=U(-.3,.3);p=np.array([8.03+U(-.02,.02),-6.88+U(-.02,.02),z+.12]);q=p+[U(-.05,.05),U(-.05,.05),U(.06,.15)];rod(p-[0,0,.06],q,.0045,shade(rng.choice(((.55,.40,.22),(.62,.16,.12),(.35,.36,.37),(.80,.62,.22))),U(.8,1.1)),PLAIN,6)
    transform(8.10,-6.32,z,1.35);box((0,0,.055),(.36,.17,.11),(.155,.30,.24));box((0,0,.118),(.365,.175,.016),(.19,.35,.28));pipe([(-.07,0,.126),(-.07,0,.155),(.07,0,.155),(.07,0,.126)],.006,(.5,.51,.5),PLAIN,7);box((.0,-.090,.095),(.05,.008,.035),(.55,.56,.55));transform(0,0,0)
    pod((8.02,-6.05,z+.018),(.085,.115,.018),(.62,.57,.49),PLAIN,2.2,14,6);pod((8.05,-6.03,z+.038),(.05,.07,.014),(.55,.50,.43),PLAIN,2.2,12,6)
    crate(rng,(8.09,-6.72,FLOOR+.252),pi/2+.05,(.55,.62,.60));transform(0,0,0);bucket(rng,(8.06,-6.17,FLOOR+.252),(.20,.24,.26));bucket(rng,(8.10,-6.86,FLOOR),(.55,.56,.56));tin(rng,(8.12,-6.45,FLOOR),.095,.24,(.34,.36,.35));tin(rng,(7.98,-5.92,FLOOR),.075,.20,(.60,.34,.14))
def shelves(rng):
    """Two boards over the bench on iron brackets, full of tins, reels and jars of screws."""
    U=rng.uniform
    for z,a,b in ((1.96,-6.95,-5.30),(2.30,-6.95,-5.30)):
        stick((8.175,a,z-.012),(8.175,b,z-.012),.215,.024,(-1,0,0),shade(OLD,U(.62,.75)),rng,step=.4)
        for y in (a+.15,(a+b)/2+.1,b-.15):rod((8.278,y,z-.20),(8.278,y,z-.025),.007,IRON,PLAIN,6);rod((8.275,y,z-.18),(8.095,y,z-.028),.006,IRON,PLAIN,6);rod((8.275,y,z-.029),(8.08,y,z-.029),.006,IRON,PLAIN,6)
        y=a+.08
        while y<b-.08:
            t=rng.random();x=8.17+U(-.03,.03)
            if t<.30:r=U(.035,.05);tin(rng,(x,y+r,z),r,U(.09,.14),(.88,.88,.86),LABEL(*rng.choice(((1,1),(2,1),(1,3),(3,1),(3,0),(5,2)))));y+=2*r+U(.008,.05)
            elif t<.62:r=U(.035,.055);tin(rng,(x,y+r,z),r,U(.07,.16),shade(rng.choice(((.45,.47,.44),(.24,.33,.38),(.62,.55,.38),(.52,.22,.15),(.25,.31,.23))),U(.8,1.1)));y+=2*r+U(.008,.05)
            elif t<.80:
                # A jar with what was left over in it.
                r=.034;rod((x,y+r,z),(x,y+r,z+.055),r,shade((.46,.40,.33),U(.7,1.2)),PLAIN,14);rod((x,y+r,z+.055),(x,y+r,z+.095),r,(.58,.63,.62),PLAIN,14);rod((x,y+r,z+.095),(x,y+r,z+.108),r*.96,rng.choice(((.68,.56,.22),(.58,.17,.14),(.62,.63,.62))),PLAIN,14);y+=2*r+U(.008,.03)
            elif t<.92:w=U(.10,.18);h=U(.05,.10);box((x,y+w/2,z+h/2),(U(.12,.17),w,h),shade(rng.choice(((.56,.44,.30),(.40,.42,.40),(.30,.35,.38))),U(.85,1.1)));y+=w+U(.01,.05)
            else:y+=U(.05,.14)
def tackle(rng):
    """Along the walls, on pegs and hooks, clear of where people walk."""
    U=rng.uniform;w,e=4.062,8.338;east,west=(-1,0,0),(1,0,0)
    # West wall: rods, a landing net, ropes, a bow saw, oilskin, a permit pinned to the post.
    for k,(y,l,c) in enumerate(((-7.28,2.05,(.16,.14,.12)),(-7.17,2.2,(.42,.28,.15)),(-7.05,1.9,(.20,.22,.20)))):
        a,b=np.array([w+.17,y,FLOOR+.02]),np.array([w+.085,y+.05,FLOOR+.02+l]);rod(a,a+(b-a)*.22,.0125,(.60,.47,.32),PLAIN,9);rod(a+(b-a)*.22,b,.0065,c,PLAIN,7,.0022);p=a+(b-a)*.25;turned(p+[.052,-.022,0],(0,1,0),((0,.006),(.001,.028),(.012,.030),(.030,.030),(.043,.028),(.044,.006)),(.13,.135,.14),PLAIN,14);rod(p,p+[.03,0,0],.006,(.4,.41,.42),METAL,6)
        for q in (.45,.62,.78,.92):r=a+(b-a)*q;pipe([r+[.007+.007*cos(t),0,.007*sin(t)] for t in np.linspace(0,2*pi,9)],.0011,(.5,.5,.5),METAL,4)
    stick((w+.055,-7.36,2.02),(w+.055,-6.95,2.02),.05,.03,(0,0,1),shade(OLD,.7),rng)
    y=-6.55;peg((w,y,2.28),west);pipe([(w+.07+.02*sin(q),y+.19*cos(q)*(1-.12*sin(q)),1.98+.23*sin(q)) for q in np.linspace(-pi/2,3*pi/2,26)],.0055,(.50,.51,.50),PLAIN,7);pole((w+.055,y,1.75),(w+.075,y,1.02),.012,shade(WOOD,.8),BOARD,9)
    for i in range(12):q=-pi/2+i*pi/6;p=np.array([w+.07,y+.18*cos(q),1.98+.22*sin(q)]);m=np.array([w+.13,y+.04*cos(q),1.70+.05*sin(q)]);pipe([p,p*.45+m*.55+[.035,0,-.05],m],.0012,(.20,.27,.22),PLAIN,3)
    for y,z,r,c,t in ((-5.62,2.06,.17,ROPE,.0085),(-5.25,1.98,.13,(.24,.36,.52),.006),(-3.72,2.05,.19,(.60,.58,.50),.0105)):hook((w,y,z),west);hank(rng,(w+.045,y,z+.006),west,r,c,t)
    y=-4.72;hook((w,y,2.22),west);p=lambda a,b,d=.045:(w+d,y+a,b);pipe([p(-.36,1.92),p(-.35,2.10),p(-.20,2.19),p(.20,2.19),p(.35,2.10),p(.36,1.92)],.0105,(.66,.30,.12),PLAIN,8);pts=np.array([[p(q,1.915+e,.045) for q in np.linspace(-.36,.36,10)] for e in (-.011,.011)]);grid(pts,np.broadcast_to([1.,0,0],pts.shape).copy(),(.52,.50,.47),PLAIN,0)
    # An oilskin on its nail, long and empty.
    y=-6.02;hook((w,y,2.12),west);q=np.linspace(0,2*pi,30,endpoint=False);rows=[]
    for z,a,b,k in ((2.10,.045,.030,.1),(2.04,.13,.045,.2),(1.94,.21,.055,.3),(1.70,.225,.060,.6),(1.40,.235,.062,.9),(1.16,.25,.066,1.),(1.10,.252,.068,1.)):rows.append([(w+.070+b*(sin(t)+.42*k*sin(t*5+z*3)),y+a*cos(t)*(1+.05*k*sin(t*7)),z+.012*sin(t*3)*k) for t in q])
    mesh.sheet(np.array(rows),np.array((.50,.46,.205))*(.82+.3*noise(np.arange(30)[None]*.5,np.arange(7)[:,None]*1.1,0,2))[...,None],PLAIN,0,wrap=True)
    for s in (-1,1):pipe([(w+.07,y+s*.17,2.0),(w+.085,y+s*.245,1.80),(w+.09,y+s*.262,1.52),(w+.095,y+s*.255,1.42)],.045,(.46,.42,.19),PLAIN,10)
    for h in (1.88,1.66,1.44,1.24):rod((w+.135,y+.01,h),(w+.142,y+.01,h),.010,(.12,.12,.11),PLAIN,9)
    picture([(4.232-.057,-4.42+.066,1.80),(4.232-.057,-4.42-.066,1.80),(4.232-.057,-4.42-.066,1.625),(4.232-.057,-4.42+.066,1.625)] if False else [(4.1635,-4.42-.045,1.80),(4.1635,-4.42+.045,1.80),(4.1635,-4.42+.045,1.67),(4.1635,-4.42-.045,1.67)],(1138,762,125,176),(.80,.78,.70))
    # Beyond the floor, over the stage: a net over its pegs, a boat hook along the rail, an old lantern.
    for y in (-2.55,-2.05,-1.55,-1.05):peg((w,y,2.42),west,.10)
    net(rng,(w+.06,-2.60,2.43),(w+.06,-1.0,2.43),1.02,west,(.40,.50,.47));net(rng,(w+.075,-2.45,2.42),(w+.075,-1.35,2.42),.74,west,(.62,.64,.58),.55,False)
    pole((w+.105,-.85,1.70),(w+.105,1.45,1.715),.0165,shade(WOOD,.85),BOARD,10);pipe([(w+.105,1.43,1.715),(w+.105,1.60,1.72),(w+.105,1.64,1.73)],.010,IRON,PLAIN,7,);pipe([(w+.105,1.50,1.717),(w+.105,1.55,1.685),(w+.105,1.50,1.655),(w+.105,1.46,1.665)],.007,IRON,PLAIN,6)
    for y in (-.6,1.2):hook((w+.03,y,1.68),west,IRON,.085)
    y=.62;hook((w,y,2.20),west);x=w+.085;turned((x,y,1.86),(0,0,1),((0,.004),(0,.058),(.045,.060),(.055,.030),(.066,.040),(.12,.052),(.165,.038),(.18,.030),(.20,.046),(.225,.030),(.24,.004)),(.40,.42,.40),PLAIN,16,[shade(q,k) for q,k in (((.36,.20,.13),.9),((.36,.20,.13),1.),((.40,.24,.16),1.),((.34,.2,.14),1.),((.62,.68,.67),1.),((.66,.72,.71),1.),((.6,.66,.65),1.),((.35,.21,.14),1.),((.38,.22,.15),1.),((.33,.19,.13),1.),((.33,.19,.13),1.))]);pipe([(x,y-.062,1.92),(x,y-.068,2.08),(x,y,2.20),(x,y+.068,2.08),(x,y+.062,1.92)],.003,IRON,PLAIN,5)
    # Low by the wall: boots, a can, a coil on the floor. All of it within 40 cm of the boards.
    for k,(x,y,a) in enumerate(((4.27,-5.02,.25),(4.29,-4.86,-.12))):
        transform(x,y,FLOOR,a);c=(.16,.215,.165);rows=[(0,.046,.13,.045),(.02,.050,.135,.045),(.06,.045,.115,.03),(.10,.046,.060,-.02),(.18,.052,.056,-.035),(.30,.058,.060,-.038),(.335,.060,.062,-.038)];q=np.linspace(0,2*pi,18,endpoint=False);mesh.sheet(np.array([[(o+l*cos(t)*(1.,.8)[cos(t)<0],b*sin(t),z) for t in q] for z,b,l,o in rows]),c,PLAIN,0,wrap=True);mesh.sheet(np.array([[(o+l*.9*cos(t),b*.9*sin(t),z-d) for t in q] for (z,b,l,o),d in ((rows[-1],0),(rows[-1],.12))]),shade(c,.35),PLAIN,0,wrap=True,flip=True);box((.03,0,.008),(.27,.095,.018),(.08,.08,.075));transform(0,0,0)
    coil(rng,(4.33,-3.45,FLOOR),.17,(.58,.54,.44),.0115,6);tin(rng,(4.24,-3.92,FLOOR),.10,.26,(.30,.36,.40));fuelcan(rng,(4.29,-5.45,FLOOR),1.45,(.24,.31,.24))
    # East wall beyond the bench: life jackets, hooks with ropes, a hayfork, the outboard.
    y=-4.95;hook((e,y,2.13),east);lifejacket(rng,(e-.03,y,2.125),east);hook((e,y+.42,2.10),east);lifejacket(rng,(e-.03,y+.42,2.095),east,(.80,.52,.14))
    y=-3.86;stick((e-.055,y-.30,1.52),(e-.055,y+.30,1.52),.17,.05,(0,0,1),shade(OLD,.7),rng);outboard(rng,(e-.10,y,1.52),east)
    for y,z,r,c,t in ((-3.22,2.10,.16,(.70,.62,.44),.0085),(-2.62,2.04,.18,(.66,.67,.62),.009),(-2.30,2.12,.12,(.68,.30,.15),.006)):hook((e,y,z),east);hank(rng,(e-.045,y,z+.006),east,r,c,t)
    for y,k in ((-5.40,0),(-5.30,1)):
        p=np.array([e-.16,y,FLOOR]);q=np.array([e-.075,y+.03,FLOOR+1.72]);handled(p+(q-p)*.24,q,.0145,WOOD,rng)
        if k:
            m=p+(q-p)*.24;[pipe([m+[0,s*.0,0],m+[-.005,s*.07,-.05],m+[-.012,s*.085,-.20],m+[-.01,s*.078,-.36]],.0055,IRON,PLAIN,6) for s in (-1,-.33,.33,1)]
        else:first=len(vtx);pod(p+[0,0,.20],(.012,.095,.155),shade(IRON,1.6),PLAIN,3.6,16,8)
    # Over the slip: fenders and a drying keep net, and buoys in a row.
    for y,c in ((-1.6,(.86,.42,.13)),(-1.32,(.84,.83,.76)),(-1.05,(.86,.42,.13)),(-.55,(.62,.18,.13))):hook((e,y,2.2),east);z=1.78+.09*sin(y*9);pipe([(e-.05,y,2.2),(e-.09,y,z+.13)],.0035,ROPE,PLAIN,5);ball((e-.105,y,z),(.082,.082,.105),shade(c,U(.82,1.)),PLAIN,16,10);rod((e-.105,y,z+.09),(e-.105,y,z+.135),.018,shade(c,.7),PLAIN,8)
    for y in (.0,.45,.9,1.35):peg((e,y,2.38),east,.10)
    net(rng,(e-.06,-.05,2.39),(e-.06,1.42,2.39),.95,east,(.52,.47,.36))
def loft(rng):
    """Up on the tie beams."""
    U=rng.uniform;z=2.975
    for x,l,y,w in ((4.72,3.3,-6.1,.17),(4.93,3.9,-6.2,.20),(5.10,3.2,-5.98,.14),(4.80,3.0,-6.05,.19)):
        up=.028 if x==4.80 else 0;stick((x,y,z+.012+up),(x+U(-.05,.05),y+l,z+.012+up),w,.025,(1,0,0),shade(OLD,U(.7,.95)),rng,step=.5)
    first=len(vtx);oar(rng);spin(first,(0,0,0),(0,0,1),.05);move(first,(5.42,-6.15,z+.028));first=len(vtx);oar(rng,(.55,.20,.14));spin(first,(0,0,0),(0,0,1),-.03);move(first,(5.58,-6.05,z+.028))
    # Skis from another time, and a sheaf of poles for the nets.
    for x in (7.20,7.31):pts=[(x+.02*(y+4),y,z+.012+max(0,.35*(y+3.35))**2*1.8) for y in np.linspace(-5.75,-3.0,12)];[pipe([np.array(p)+[e,0,0] for p in pts],.0135,shade((.50,.30,.17),U(.8,1.1)),TIMBER,6) for e in (-.018,0,.018)];box((x,-4.5,z+.045),(.07,.10,.035),(.12,.11,.10))
    for k in range(7):x=7.50+.045*k+U(-.01,.01);pole((x,-6.15+U(-.1,.1),z+.02+.03*(k%2)),(x+U(-.06,.06),-2.75+U(-.2,.2),z+.02+.03*(k%2)),.0155,shade((.46,.38,.29),U(.8,1.2)),BOARD,7,.010)
    for x,y,h in ((6.02,-5.65,.16),(6.36,-5.66,.16),(6.19,-5.67,.44),(6.70,-5.63,.16)):trap(rng,(x,y,z+h),(0,1,0),.15,.44,rng.choice(((.10,.14,.12),(.08,.09,.10),(.14,.22,.16))))
    for x in (5.98,6.42,6.74):stick((x,-6.02,z+.004),(x,-4.30,z+.004),.10,.022,(1,0,0),shade(OLD,U(.65,.85)),rng,step=.5)
    crate(rng,(6.25,-4.72,z+.014),.1,(.60,.56,.52));transform(0,0,0)
    # A net bundled over a beam, its corks hanging down.
    y=-2.88+.075
    for k in range(26):
        x=5.55+U(0,.55);a=U(.18,.42);b=U(.15,.38);d=.045+U(0,.022);pipe([(x+U(-.04,.04),y-d-.02,2.90-a),(x,y-d,2.86),(x+U(-.02,.02),y-.02,2.985+U(0,.02)),(x+U(-.03,.03),y+d,2.87),(x+U(-.05,.05),y+d+.015,2.90-b)],U(.0035,.0065),shade((.36,.43,.40),U(.75,1.2)),PLAIN,5)
    for k in range(7):x=5.57+U(0,.52);ball((x,y-.075-U(0,.02),2.62+U(-.08,.14)),(.020,.020,.036),shade((.62,.44,.27),U(.8,1.1)),PLAIN,9,6)
def fuelcan(rng,p,a,c=(.62,.13,.095)):
    """Sheet metal, pressed with a cross, three handles on top."""
    transform(*p,a);w,d,h=.345,.165,.45;f=lambda v,e:np.sign(v)*np.abs(v)**(2/e);q=np.linspace(0,2*pi,28,endpoint=False);rows=[np.stack([w/2*g*f(np.cos(q),7),d/2*g*f(np.sin(q),7),np.full(28,z)],-1) for z,g in ((.0,.90),(.006,.96),(.03,1.),(h-.05,1.),(h-.012,.95),(h,.84),(h,.02))];worn=(.86+.22*noise(np.arange(28)[None]*.7,np.arange(7)[:,None]*1.7,0,rng.randrange(99)))[...,None];mesh.sheet(np.array(rows),np.array(c)*worn,PLAIN,0,wrap=True)
    for s in (-1,1):
        for u,v in (((-.12,.08),(.12,.35)),((.12,.08),(-.12,.35))):rod((u[0],s*(d/2-.001),u[1]),(v[0],s*(d/2-.001),v[1]),.008,shade(c,.92),PLAIN,6)
    for y in (-.045,0,.045):pipe([(-.045,y,h-.005),(-.040,y,h+.035),(.085,y,h+.035),(.095,y,h-.005)],.008,shade(c,.9),PLAIN,7)
    rod((-.115,0,h-.02),(-.130,0,h+.035),.028,shade(c,.75),PLAIN,14);rod((-.130,0,h+.035),(-.134,0,h+.050),.031,shade(IRON,1.3),PLAIN,14);transform(0,0,0)
# --- Outside ---------------------------------------------------------------------------------------------------
def upturned(rng,x,y,a):
    """A smaller boat lies keel up on two trestles beside the first shed, its paint flaking."""
    U=rng.uniform;g=ground(x,y);transform(x,y,g,a);first=len(vtx);_,_,top=boat(random.Random(77),3.55,1.22,(.40,.485,.44),(.50,.45,.37),6,own=False,fine=66,rim=(.74,.72,.64))
    spin(first,(0,0,0),(0,1,0),pi);move(first,(0,0,.98))
    # Flaked down to the wood, most along the laps and near the keel, and green where it never dries.
    for i in range(first,len(vtx)):
        v=vtx[i];m=int(v[3]+.5)
        if (m==PLAIN or m==BOARD) and v[9]>v[8] and v[6]>-.35:
            n=float(.6*noise(v[0]*9,v[1]*5,v[2]*11,41)+.4*noise(v[0]*31,v[1]*17,v[2]*37,42));t=float(smooth(.52,.60,n+.05*v[6]))*.85;w=(.52,.485,.43);m_=float(smooth(.50,.72,.6*noise(v[0]*3,v[1]*3,v[2]*2,43)+.4*noise(v[0]*21,v[1]*21,v[2]*21,44)))*.55*max(0,v[6]);c=[p*(1-t)+q*t for p,q in zip(v[8:11],w)];vtx[i]=(*v[:8],*(p*(1-m_)+q*m_ for p,q in zip(c,(.27,.33,.17))),v[11])
    for q in (-.98,1.02):
        lift=.985-float(top(np.array(q/1.775)));h=ground(*V((0,q,0))[:2])-g
        stick((-.64,q,lift-.045),(.64,q,lift-.045),.085,.075,(0,0,1),shade(OLD,U(.62,.8)),rng,step=.4)
        for s in (-1,1):
            for e in (-1,1):stick((s*.50,q+e*.02,lift-.08),(s*.60,q+e*.24,h-.04),.07,.035,(1,0,0),shade(OLD,U(.6,.8)),rng,step=.4)
            stick((s*.555,q-.13,.26),(s*.555,q+.13,.26),.06,.022,(0,0,1),shade(OLD,.7),rng)
    transform(0,0,0)
def ladder(rng,a,b,side,rungs=11,w=.40):
    """Two poles with rungs, from a to b."""
    a,b,s=[np.asarray(q,float) for q in (a,b,side)];s=s/np.linalg.norm(s);U=rng.uniform
    for e in (-1,1):p=a+s*e*w/2;q=b+s*e*w/2*.86;stick(p,q,.068,.034,np.cross(s,b-a),shade((.92,.88,.80),U(.74,.88)),rng,step=.45)
    for k in range(rungs):t=(k+.6)/rungs;p=a+(b-a)*t;h=w/2*(1-.14*t)+.012;pole(p-s*h,p+s*h,.0145,shade((.66,.58,.47),U(.75,1.05)),BOARD,8)
def stack(rng,x,y,l=3.3):
    """Boards for a floor that has not been laid, on bearers, under a sheet weighed down with stones."""
    U=rng.uniform;g=ground(x,y)
    for q in (-l*.36,0,l*.36):h=ground(x,y+q);box((x,y+q,(h+g+.13)/2-.02),(.92,.10,g+.13-h+.04),shade(AGED,.6),TIMBER,q)
    for r in range(6):
        z=g+.13+.016+r*.050;w=.165
        for k in range(5):stick((x-.36+k*.18+U(-.012,.012),y-l/2+U(-.09,.09),z),(x-.36+k*.18+U(-.012,.012),y+l/2+U(-.12,.12),z),w,.030,(1,0,0),shade((1.0,.955,.88) if r<4 else OLD,U(.70,.92)),rng,step=.6,faces=(0,1,2,3) if r==5 else (2,3))
        if r<5:
            for q in (-l*.38,-.1,l*.36):box((x+U(-.01,.01),y+q,z+.025),(.86,.030,.020),shade(RAW,.7),TIMBER,q)
    # The cover: two short sheets of old roofing.
    z=g+.13+6*.050
    for y0,y1,a,h in ((-1.75,.12,.02,.008),(-.02,1.72,-.03,.022)):
        Y,X=np.meshgrid(np.linspace(y0,y1,12),np.linspace(-.54,.54,64));Z=z+h+.0095*np.cos(X*2*pi/.076)-.055*(X/.54)**4+.012*fbm(Y*1.2,X*1.2,0,31);n=fbm(X*3,Y*1.6,0,33)[...,None];k=smooth(-.02,.40,n)*.85;c=np.array((.52,.525,.515))*(1-k)+np.array((.43,.25,.16))*k;mesh.sheet(np.stack([x+X*cos(a)-Y*sin(a),y+Y*cos(a)+X*sin(a),Z],-1),c*(1+.09*np.cos(X*2*pi/.076))[...,None],PLAIN,0,flip=True)
    for u,v,r in ((-.18,-1.1,.13),(.22,-.35,.15),(-.10,.55,.12),(.15,1.25,.14)):rock((x+u,y+v,z+.022+r*.42),(r,r*.8,r*.55),rng,shade((.49,.48,.45),U(.8,1.1)),14,9)
def barrel(rng,x,y,c=(.20,.30,.37)):
    """For rain, at the corner of the second shed. Rust has come through the paint."""
    z=ground(x,y);r,h=.285,.86;q=np.linspace(0,2*pi,30,endpoint=False);prof=((.0,.97),(.02,1.),(.27,1.),(.285,1.035),(.30,1.),(.56,1.),(.575,1.035),(.59,1.),(h-.02,1.),(h,1.02),(h+.004,.98),(h-.012,.95),(h-.10,.945));t=np.array([0,1,3,3.2,3.4,6,6.2,6.4,9,9.3,9.5,9.6,10])
    rust=np.clip(smooth(.44,.70,noise(np.cos(q)[None]*2.2+5,np.sin(q)[None]*2.2+t[:,None]*.35,0,61))+.5*np.isin(np.arange(13),(3,6,9))[:,None]*.6,0,.92)[...,None];col=np.array(c)*(1-rust)+np.array((.40,.225,.14))*rust;mesh.sheet(np.array([[(x+r*g*cos(e),y+r*g*sin(e),z+a) for e in q] for a,g in prof]),col,PLAIN,0,wrap=True)
    rod((x,y,z+h-.11),(x,y,z+h-.10),r*.945,(-.86,-.88,-.92),METAL,30)
def bench(rng,x,y,w=1.5):
    """A plank on two stumps against the wall, where one sits and looks at the lake."""
    U=rng.uniform
    for s in (-1,1):p=(x+s*w*.36,y);z=ground(*p);rod((*p,z-.06),(*p,z+.36),.125,shade((.42,.35,.29),U(.85,1.1)),BARK,14,.118);rod((*p,z+.36),(*p,z+.362),.112,(.62,.52,.39),PLAIN,14)
    z=ground(x,y)+.385;stick((x-w/2,y,z),(x+w/2,y+.02,z),.255,.045,(0,1,0),shade(OLD,.86),rng,step=.3)
def outside(rng):
    U=rng.uniform;transform(0,0,0)
    upturned(rng,-8.10,-6.05,.03)
    # The ladder lies on edge along the wall of the first shed, over the nettles. Two pegs carry it.
    x=-3.4;ladder(rng,(x+.085,-6.95,1.36),(x+.085,-3.15,1.34),(0,0,1),12,.36)
    for y in (-6.2,-3.9):pole((x+.02,y,1.155),(x+.16,y,1.175),.014,shade(RAW,.8),BOARD,8)
    stack(rng,3.18,-6.30);barrel(rng,2.02,-8.38);bench(rng,-5.35,-1.545)
    fuelcan(rng,(1.52,-8.24,ground(1.52,-8.24)),.35);bucket(rng,(-4.35,-1.53,ground(-4.35,-1.53)),(.50,.52,.52))
    # Leaning on the walls: old oars, a boathook, a spade, poles behind the barrel.
    for x,y,tip,lean in ((-6.75,-1.44,(.60,.22,.15),0.),(-6.55,-1.43,(.86,.84,.78),.045)):first=len(vtx);oar(rng,tip);spin(first,(0,0,0),(1,0,0),pi/2+.072);spin(first,(0,0,0),(0,1,0),lean);move(first,(x,y,ground(x,y)-.01))
    # An iron ring in a stone at the landing, with an end of rope, and logs to roll boats on.
    p=np.array([-12.9,-1.05]);z=ground(*p);rock((*p,z+.05),(.34,.27,.20),rng,(.50,.49,.47),22,13);pipe([(p[0]+.03+.05*cos(q),p[1],z+.262+.045*sin(q)) for q in np.linspace(0,2*pi,15)],.0075,shade(RUST,.8),PLAIN,6);rod((p[0]+.03,p[1],z+.19),(p[0]+.03,p[1],z+.23),.012,shade(RUST,.8),PLAIN,7)
    laid([(p[0]+.03+t*.9+.08*sin(t*7),p[1]+.05+t*.75+.07*sin(t*5),max(ground(p[0]+.03+t*.9,p[1]+.05+t*.75)+.012,.0)+.23*max(0,1-t*5)) for t in np.linspace(0,1,24)],.0075,(.55,.56,.46),.07,4)
    for x,y,a,l in ((-12.0,-.55,.06,1.5),(-11.95,-1.35,-.03,1.45),(-12.05,-2.1,.05,1.5)):d=np.array([cos(a),sin(a)])*l/2;q=np.array([x,y]);e=lambda s:(*(q+d*s),ground(*(q+d*s))+.022);pole(e(-1),e(1),.052,shade((.52,.47,.40),U(.8,1.05)),BOARD,12,.047)
    # What was pushed under the wheels yesterday, now pressed into the ruts, and torn spruce twigs.
    from land import middle,wheel,RUT
    for y,s,l,a in ((-6.95,1,1.30,.03),(-6.05,-1,1.05,-.06),(-8.35,-1,.80,.16)):x=float(middle(y))+s*RUT+.05*sin(y*.9+1.3)+.035*sin(y*2.3+.4);d=np.array([-sin(a),cos(a)])*l/2;p,q=np.array([x,y])-d,np.array([x,y])+d;stick((*p,ground(*p)+.030),(*q,ground(*q)+.022),.165,.028,(1,0,0),shade(OLD,U(.55,.72)),rng,step=.3)
    # Offcuts and a stone against each of the doors that must not swing.
    for x,y in ((-5.45,-8.42),(.55,-8.23)):r=.13;rock((x,y,ground(x,y)+.05),(r,r*.8,r*.7),rng,shade((.49,.48,.45),U(.8,1.1)),14,9)
def build(rng):
    transform(0,0,0);outside(random.Random(501))
def indoors(rng):
    transform(0,0,0);fender(random.Random(1),5.545,-.35,.22);first=len(vtx);workbench(random.Random(62));move(first,(0,.16,0));shelves(random.Random(63));tackle(random.Random(64));loft(random.Random(65));transform(0,0,0)
