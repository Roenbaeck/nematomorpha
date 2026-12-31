"""The three boathouses, board by board: footings, cladding, doors, and three different old roofs.

Two stand on land and are locked. The third stands with one end in the lake and is open there, so it
has an inside: posts, rails, rafters, floor and stage. Its two southern doors are things of their own
that the game swings.
"""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh
from mesh import *
from shore import stalk
from land import ground
ONE=(-7.4,-3.4,-8.2,-1.7);TWO=(-1.6,2.4,-8.0,-1.5);THREE=(4.0,8.4,-7.6,1.8)
EAVE,RIDGE=2.9,4.3;FLOOR,STAGE=.50,.42
RED=(.560,.178,.120);TRIM=(.83,.815,.765);RAW=(.60,.555,.49);AGED=(.50,.475,.435);TAR=(.150,.118,.092);BLUE=(.125,.335,.545);IRON=(.135,.115,.10);RUST=(.36,.20,.125);ZINC=(.60,.62,.62);MOSS=(.36,.42,.17)
OLD=(1.02,.95,.86)          # tint for boards that show the photographed wood
def mix(a,b,t):return tuple(p+(q-p)*t for p,q in zip(a,b))
def stick(a,b,w,t,side,c,rng,m=BOARD,step=.5,ends=True,faces=(0,1,2,3)):
    """Sawn timber of any length. The picture of the wood is laid back and forth along it, and `c` may
    be a function of how far along one is. Faces: up from its width, down, and its two edges."""
    a,b=np.asarray(a,float),np.asarray(b,float);along=b-a;L=np.linalg.norm(along);along/=L
    s=np.asarray(side,float);s=s-along*np.dot(s,along);s/=np.linalg.norm(s);up=np.cross(along,s);row=rng.randrange(5);start=rng.uniform(0,1);k0=rng.uniform(0,20)
    cuts={round(q,5) for q in np.linspace(0,1,max(1,math.ceil(L/step))+1)}
    if m==BOARD:cuts|={round(f,5) for q in range(1,int(start+.41*L)+2) if .002<(f:=(q-start)/(.41*L))<.998}
    cuts=sorted(cuts);wood=lambda q:1-abs((start+.41*L*q)%2-1);tone=c if callable(c) else lambda q:c
    for i,(q,r,hw,ht) in enumerate(((s,up,w/2,t/2),(-s,-up,w/2,t/2),(up,-s,t/2,w/2),(-up,s,t/2,w/2))):
        if i not in faces:continue
        base=len(vtx)
        for j,f in enumerate(cuts):
            for e in (-1,1):
                p=a+along*L*f+q*hw*e+r*ht
                if m==BOARD:push(p,r,tone(f),uv(m,wood(f)),(row+.09+.80*(.5+.5*e*min(1,hw/.05)))*.0922)
                else:push(p,r,tone(f),m,k0)
            if j:k=base+2*j;tri.extend([[k-2,k-1,k+1],[k-2,k+1,k]])
    if not ends:return
    for p,n,f in ((a,-along,0.),(b,along,1.)):
        base=len(vtx)
        for e,g in ((-1,-1),(1,-1),(1,1),(-1,1)):
            if m==BOARD:push(p+s*w/2*e+up*t/2*g,n,shade(tone(f),.72),uv(m,wood(f)*.9+.02*(e+1)),(row+.45+.2*g)*.0922)
            else:push(p+s*w/2*e+up*t/2*g,n,shade(tone(f),.85),m,k0)
        tri.extend([[base,base+1,base+2],[base,base+2,base+3]])
def painted(rng,c,wear=.10,low=None,m=TIMBER):
    """The colour of an old painted board along its length: bare grey wood shows here and there."""
    k=[rng.random() for _ in range(9)];bare=mix(AGED,(.40,.37,.33),rng.random()*.5);tone=rng.uniform(.88,1.07)
    def tint(f):
        q=f*8;i=min(7,int(q));v=k[i]*(1-q+i)+k[i+1]*(q-i);t=wear*smooth(.45,.95,v)*2
        if low is not None:t=max(t,.75*math.exp(-f*low/.13)*(.4+.8*v))
        return shade(mix(c,bare,float(min(.85,t))),tone)
    return tint
def trim(a,b,w,t,side,rng,c=TRIM,wear=.16,low=None,step=.36):stick(a,b,w,t,side,painted(rng,c,wear,low),rng,TIMBER,step)
# The outer boards and the backs of the battens of the third shed. From inside one sees them only through the cracks
# between the boards, so unseen.py would miss them.
SEAMS=[]
def cladding(o,t,n,length,top,bottom,rng,holes=(),widths=(.145,.195),strip=.045,proud=.021,inner=False,slits=(),tone=1.,dry=1.):
    """Upright boards with a batten over every joint, painted red long ago.

    `inner` builds the side one sees from inside as well, 62 mm in and down to the height that `inner` gives: bare wood, with the backs of the battens in the
    joints. `slits` are places along the wall where a batten is gone and light comes through: place, from, to."""
    o,t,n=[np.array([*q,0.]) for q in (o,t,n)];at=lambda u,w,z:o+t*u+n*w+[0,0,z];U=rng.uniform
    edges=[0.]
    while edges[-1]<length-.09:edges.append(edges[-1]+U(*widths))
    edges=np.array(edges)*length/edges[-1];marks_=sorted({h for q in holes for h in q[:2]})
    # A joint falls where an opening begins, as a carpenter would have it.
    for h in marks_:
        if 0<h<length:k=1+int(np.argmin(np.abs(edges[1:-1]-h)));edges[k]=h
    slit={int(np.argmin(np.abs(edges-u))):(a,b) for u,a,b in slits}
    def spans(u0,u1,foot):
        """What is left of an upright strip beside, below and above the openings."""
        out_=[(foot,None)]
        for h0,h1,g0,g1 in holes:
            if u0>=h0-1e-4 and u1<=h1+1e-4:out_=[s for a,b in out_ for s in ([(a,g0)] if g0>a+.03 else [])+[(g1,b)]]
        return out_
    def paint(z,za,zb,c,k,own):
        """Weather: grey at the foot, where rain splashes, and in patches on the side of the weather."""
        z=np.asarray(z,float);foot=np.exp(-np.maximum(0,z-za)/.16)*own;patch=smooth(.12,.42,fbm(np.full(z.shape,k*3.1),z*1.6,k,3))*.42*dry;eave=smooth(.5,.0,zb-z)*.10
        f=np.clip(foot*.8+patch,0,.85)[...,None];grey=np.array(mix(AGED,(.44,.36,.31),own));return np.array(c)*(1-f)*(1-eave[...,None])+grey*f
    def panel(u0,u1,w,za,ends_,c,k,facing=1,colour=None,m=TIMBER,hem=0.):
        """`hem` is how much of each edge lies under a batten. Points just outside it keep the shade there from
        spreading over the whole board."""
        lo,hi=ends_
        if min(lo,hi)-za<.03:return
        N=max(1,math.ceil((max(lo,hi)-za)/.30));f=np.linspace(0,1,N+1);across=(0.,hem/(u1-u0),1-hem/(u1-u0),1.) if 0<hem<(u1-u0)*.45 else (0.,1.);pts=np.array([[at(u0+(u1-u0)*e,w,za+(lo+(hi-lo)*e-za)*q) for e in across] for q in f])
        grid(pts,np.broadcast_to(n*facing,pts.shape).copy(),colour if colour is not None else paint(pts[...,2],za,max(lo,hi),c,k,U(.35,1.)),m,k)
        return f
    for i,(a,b) in enumerate(zip(edges,edges[1:])):
        c=shade(RED,tone*U(.84,1.10));c=mix(c,(.50,.25,.19),U(0,.22));k=U(0,20);w=-.001-U(0,.003);g0=.004 if i in slit else .0015;g1=.004 if i+1 in slit else .0015
        foot=bottom((a+b)/2)+U(-.012,.016)
        for za,zb in spans(a,b,foot):
            up=(zb,zb) if zb is not None else (top(a),top(b));t0=len(tri);panel(a+g0,b-g1,w,za,up,c,k,hem=strip/2+.012)
            if inner:SEAMS.append((t0,len(tri)))
            if za==foot:quad([at(a,w,za),at(b,w,za),at(b,w-.024,za),at(a,w-.024,za)],shade(AGED,.45),TIMBER,k)
            if inner:
                bare=mix(RAW,AGED,U(0,1));v=shade(bare,U(.80,1.12));panel(a+g0,b-g1,-.062,min(za,inner((a+b)/2)) if za==foot else za,up,v,k,-1,v)
    for i,u in enumerate(edges):
        c=shade(RED,tone*U(.84,1.12));k=U(0,20);w0=strip*U(.9,1.1);a,b=max(0,u-w0/2),min(length,u+w0/2);foot=bottom(u)+U(-.03,.03)
        side=[(a,b)] if not any(h0+1e-3<b and a<h1-1e-3 for h0,h1,*_ in holes) else [(a,min(b,u)),(max(a,u),b)]
        for a_,b_ in side:
            if b_-a_<.004:continue
            for lo,hi in spans(a_,b_,foot):
                for lo,hi in ([(lo,slit[i][0]),(slit[i][1],hi)] if i in slit else [(lo,hi)]):
                    up=(hi,hi) if hi is not None else (top(a_),top(b_))
                    if panel(a_,b_,proud+U(-.002,.002),lo,up,c,k) is None:continue
                    for e,s in ((a_,-1),(b_,1)):
                        end=up[0] if s<0 else up[1];N=max(1,math.ceil((end-lo)/.6));pts=np.array([[at(e,-.002,lo+(end-lo)*q),at(e,proud,lo+(end-lo)*q)] for q in np.linspace(0,1,N+1)]);grid(pts,np.broadcast_to(t*s,pts.shape).copy(),shade(c,.93),TIMBER,k)
                    if inner:t0=len(tri);panel(a_,b_,-.003,lo,up,c,k,-1,shade(RAW,.62));SEAMS.append((t0,len(tri)))
        if i in slit:
            # The edges of both boards, seen through the slit.
            z0,z1=slit[i]
            for e,s in ((u-.004,1),(u+.004,-1)):pts=np.array([[at(e,-.062,z),at(e,0,z)] for z in np.linspace(z0,z1,4)]);grid(pts,np.broadcast_to(t*s,pts.shape).copy(),(.62,.54,.44),TIMBER,k)
    return edges
def nail(p,n,r,c):
    """The head of a nail: one flat hexagon."""
    n=np.asarray(n,float);s=np.cross(n,[0,1.,0] if abs(n[1])<.9 else [1.,0,0]);s/=np.linalg.norm(s);u=np.cross(n,s);base=len(vtx);[push(np.asarray(p,float)+(s*cos(q)+u*sin(q))*r,n,c,PLAIN,0) for q in np.arange(6)*pi/3];tri.extend([base,base+i,base+i+1] for i in range(1,5))
def slope(x,rect,lift=0.):x0,x1=rect[:2];m=(x0+x1)/2;return RIDGE-(RIDGE-EAVE)*np.abs(np.asarray(x,float)-m)/((x1-x0)/2)+lift
def footing(rng,rect,top,sides='SNWE',size=.42):
    """Squared stones laid dry below the sill, and darkness behind them."""
    x0,x1,y0,y1=rect;U=rng.uniform
    box(((x0+x1)/2,(y0+y1)/2,top-.32),(x1-x0-.36,y1-y0-.36,.62),(.05,.045,.04))
    for s in sides:
        a,b,axis,at=dict(S=(x0,x1,0,y0+.13),N=(x0,x1,0,y1-.13),W=(y0,y1,1,x0+.13),E=(y0,y1,1,x1-.13))[s];q=a+.02
        while q<b-.1:
            long=min(U(.6,1.35)*size,b-q)
            if b-q-long<.16:long=b-q
            c=(q+long/2,at) if axis==0 else (at,q+long/2);low=ground(*c)-.10
            if top-low>.13:
                courses=1 if top-low<.34 else 2;h=(top-low)/courses
                for k in range(courses):rock((c[0]+U(-.012,.012),c[1]+U(-.012,.012),low+h*(k+.5)),(long*.54,.15+U(-.01,.02),h*.56),rng,shade((.475,.465,.44),U(.72,1.15)),14,8,(pi/2 if axis else 0)+U(-.04,.04),.13,4,rng.choice((5,7)))
            q+=long+.008
def sill(rng,rect,z,c=RED):
    x0,x1,y0,y1=rect
    for a,b,side in (((x0,y0+.05,z),(x1,y0+.05,z),(0,1,0)),((x0,y1-.05,z),(x1,y1-.05,z),(0,1,0)),((x0+.05,y0,z),(x0+.05,y1,z),(1,0,0)),((x1-.05,y0,z),(x1-.05,y1,z),(1,0,0))):stick(a,b,.13,.15,side,shade(TAR,1.4),rng,TIMBER,.8)
def corners(rng,rect,bottom,wide=.115):
    x0,x1,y0,y1=rect
    for x,sx in ((x0,-1),(x1,1)):
        for y,sy in ((y0,-1),(y1,1)):
            z=bottom(x,y);h=float(slope(x,rect))-.10
            trim((x-sx*(wide/2-.034),y+sy*.034,z),(x-sx*(wide/2-.034),y+sy*.034,h+.04),wide,.024,(1,0,0),rng,low=h-z,step=.22);trim((x+sx*.034,y-sy*(wide/2-.0),z),(x+sx*.034,y-sy*(wide/2-.0),h),wide,.024,(0,1,0),rng,low=h-z,step=.22)
OUT,GABLE=.34,.32           # how far a roof reaches past the walls at the eaves and at the gables
def eaves(rng,rect,c=TRIM,tail=.80,inside=False,boards=True):
    """Rafters, the boards on them as seen from below, and white boards along the gables."""
    x0,x1,y0,y1=rect;m=(x0+x1)/2;half=(x1-x0)/2;fall=(RIDGE-EAVE)/half;reach=half+OUT;U=rng.uniform
    for s in (-1,1):
        d=np.array([s,0,-fall])/math.hypot(1,fall);n=np.array([s*fall,0,1])/math.hypot(1,fall);e=lambda r,y,h:np.array([m,y,RIDGE])+d*r*math.hypot(1,fall)+n*h
        count=round((y1-y0+.1)/tail)
        for k in range(count+1):
            y=y0+.05+(y1-y0-.1)*k/count
            if inside:stick(e(.02,y,-.095),e(reach-.03,y,-.095),.12,.050,n,shade(OLD,U(.62,.82)),rng,step=.45)
            else:stick(e(half-.06,y,-.085),e(reach-.03,y,-.085),.10,.050,n,shade(TRIM,U(.70,.84)),rng,TIMBER,.4)
        if boards:
            # Boards across the rafters, as one sees them under the overhang.
            r=half-.08
            while r<reach-.02:b=min(reach,r+.155*U(.85,1.15));stick(e((r+b)/2,y0-GABLE+.03,-.024),e((r+b)/2,y1+GABLE-.03,-.024),b-r-.006,.020,d,shade((.66,.63,.57),U(.75,.95)),rng,TIMBER,.6,False,(0,1));r=b
        else:
            for r in np.arange(.16,reach,.42):stick(e(r,y0-GABLE+.04,-.022),e(r,y1+GABLE-.04,-.022),.075,.026,d,shade(OLD,U(.62,.85)),rng,step=.6)
        for y,q in ((y0-GABLE,-1),(y1+GABLE,1)):
            trim(e(-.012,y,-.045),e(reach+.02,y,-.045),.165,.024,n,rng,c,.30);trim(e(-.012,y+q*.022,.020),e(reach+.02,y+q*.022,.020),.075,.020,n,rng,c,.30)
        trim(e(reach+.012,y0-GABLE,-.055),e(reach+.012,y1+GABLE,-.055),.12,.022,n,rng,c,.30)
def frame_(rect,s):
    x0,x1,y0,y1=rect;m=(x0+x1)/2;half=(x1-x0)/2;fall=(RIDGE-EAVE)/half;k=math.hypot(1,fall);d=np.array([s/k,0,-fall/k]);n=np.array([s*fall/k,0,1/k]);return np.array([m,0,RIDGE]),d,n,(half+OUT)*k
SPROUTS=[]
def moss(rng,rect,s,lift,amount,seed,cell=.046,low=0.,thick=.046,near=None):
    """Cushions of moss on a roof, thickest towards the eaves. They have the picture of the forest floor on them
    and are lumpy, with ragged edges. `near` says where moss takes hold first: in the joints of what lies below."""
    o,d,n,long=frame_(rect,s);y0,y1=rect[2]-GABLE+.05,rect[3]+GABLE-.05;r=np.arange(.12,long-.02,cell);y=np.arange(y0,y1,cell);Y,R_=np.meshgrid(y,r)
    f=.85*fbm(Y*1.3,R_*1.5,s,seed,4)+.42*fbm(Y*5.5,R_*5.5,s,seed+3,3)+low*(R_/long-.55)+(near(Y,R_) if near else 0);h=np.clip(f-(1-amount),0,.20);keep=h>.002
    lump=np.abs(fbm(Y*7.5,R_*7.5,s,seed+5,2))*1.5;t=(h/.20)**.6*thick*(1.12-np.clip(lump,0,.75))
    P_=o+d*R_[...,None]+n*(lift+t-.012)[...,None]+np.stack([0*Y,Y,0*Y],-1);gy=np.gradient(t,axis=1)/cell;gr=np.gradient(t,axis=0)/cell;N_=n-np.array([0,1,0])*gy[...,None]-d*gr[...,None];N_/=np.linalg.norm(N_,axis=2,keepdims=True)
    # Shares as in the ground: grass everywhere, needles over it in places. The hollows between the cushions are dark.
    dry=np.clip(.10+.75*smooth(.50,.72,noise(Y*1.9,R_*1.9,0,seed+13))+.35*(noise(Y*8,R_*8,0,seed+7)-.5),0,.9);dark=np.clip(.50+.55*np.clip(h/.10,0,1)-.55*np.clip(lump-.42,0,.5),.3,1.)
    here=np.argwhere(keep[:-1,:-1]|keep[1:,:-1]|keep[:-1,1:]|keep[1:,1:]);name={};w=len(y)
    for i,j in here.tolist():
        q=[]
        for a,b in ((i,j),(i,j+1),(i+1,j+1),(i+1,j)):
            k=a*w+b
            if k not in name:
                name[k]=len(vtx);push(P_[a,b],N_[a,b],(1.,0.,float(dry[a,b])),GROUND,float(dark[a,b]))
                if t[a,b]>.012 and rng.random()<.11:SPROUTS.append((P_[a,b],n,s))
            q.append(name[k])
        tri.extend([[q[0],q[1],q[2]],[q[0],q[2],q[3]]])
def sprouts(rng):
    """Grass and the stalks of spores that stand up from the moss, so that it has no smooth outline."""
    U=rng.uniform
    for p,n,s in SPROUTS:
        for k in range(2):h=U(.018,.055);stalk(p+np.array([U(-.02,.02),U(-.02,.02),-.004]),h,(n[0]*h*.5+U(-.01,.01),U(-.012,.012)),shade(rng.choice(((.42,.45,.19),(.36,.42,.16),(.50,.40,.22))),U(.75,1.2)),rng,.0048,1,root=.7)
def tiles(rng,rect):
    """Clay pantiles, a hundred years old. Some have slipped, some are newer than the rest."""
    U=rng.uniform;y0,y1=rect[2]-GABLE,rect[3]+GABLE;cols=round((y1-y0)/.212);w=(y1-y0)/cols
    for s in (-1,1):
        o,d,n,long=frame_(rect,s);courses=round(long/.325);length=long/courses
        for r in range(courses):
            for c in range(cols):
                t=U(.74,1.08);clay=np.array((.60,.315,.215))*t*(1,U(.92,1.1),U(.9,1.12))
                if rng.random()<.07:clay=np.array((.66,.33,.20))*U(.95,1.08)
                clay=clay*(1-.30*float(noise(c*.35,r*.5,s,17)));lift=U(0,.008);skew=U(-.006,.006);slip=U(.02,.07) if rng.random()<.025 else 0.;rows=[]
                for e,h in ((0.,.010),(length+.045,.040)):
                    row=[]
                    for i in range(7):
                        q=i/6;wave=.030*sin(pi*min(1,max(0,(q-.60)/.40)))-.013*sin(pi*min(1,q/.60))
                        row.append(o+[0,y1-w*(c+q*1.05),0]+d*(r*length+e+slip+skew*(q-.5))+n*(h+wave+lift))
                    rows.append(row)
                k=U(0,20);mesh.sheet(np.array(rows),tuple(clay),TILE,k,flip=s<0);lip=np.array([rows[1],[p-n*.020 for p in rows[1]]]);grid(lip,np.broadcast_to(d,lip.shape).copy(),shade(tuple(clay),.72),TILE,k)
    m=(rect[0]+rect[1])/2;y=y1+.01
    while y>y0+.1:
        c=tuple(np.array((.56,.30,.21))*U(.78,1.08));pts=np.array([[(m+r*cos(q),y-e,RIDGE-.012+r*.80*sin(q)+U(-.002,.002)) for q in np.linspace(-.12,pi+.12,10)] for e,r in ((0.,.125),(.40,.108))]);mesh.sheet(pts,c,TILE,U(0,20))
        cap=np.array([pts[0],pts[0]*[1,1,1]-[0,0,.022]]);grid(cap,np.broadcast_to([0,1.,0],cap.shape).copy(),shade(c,.7),TILE,0);y-=.365
    for s in (-1,1):
        step_=frame_(rect,s)[3];step_/=round(step_/.325);moss(rng,rect,s,.036,.84,40+s,low=.52,near=lambda Y,R_:.13*np.exp(-(((R_+.02)%step_)/.075)**2))
def felt(rng,rect):
    """Tarred boards with battens over the joints, patched with roofing felt and green with moss."""
    U=rng.uniform;y0,y1=rect[2]-GABLE-.01,rect[3]+GABLE+.01
    for s in (-1,1):
        o,d,n,long=frame_(rect,s);y=y0;k=0;joints=[]
        while y<y1-.03:
            w=min(U(.16,.215),y1-y);c=shade(mix(TAR,(.36,.34,.31),U(0,.55)),U(.85,1.2));e=long+U(-.012,.03)
            a=o+[0,y+w/2,0]+n*.008;stick(a,a+d*e,w-.006,.026,(0,1,0),c,rng,TIMBER,.42,faces=(1,2,3) if s>0 else (0,2,3));q=np.linspace(0,1,8);pts=np.array([[a+n*.013+d*e*f+[0,u,0] for u in (.003-w/2,.040-w/2,w/2-.040,w/2-.003)] for f in q]);grid(pts,np.broadcast_to(n,pts.shape).copy(),c,TIMBER,U(0,20))
            if y>y0+.02:
                e=long+U(-.03,.03);stick(o+[0,y,0]+n*.034,o+[0,y,0]+n*.034+d*e,.052*U(.9,1.1),.026,(0,1,0),shade(mix(TAR,(.40,.375,.34),U(0,.65)),U(.85,1.2)),rng,TIMBER,.42)
            joints.append(y);y+=w;k+=1
        # Two lengths of felt over the worst of it, nailed under laths.
        for a,b,r0,r1 in (((-6.9,-5.1,.55,2.35),(-3.6,-2.75,1.1,2.62)) if s<0 else ((-4.9,-3.0,.2,1.9),)):
            Y,R_=np.meshgrid(np.linspace(a,b,26),np.linspace(r0,r1,16));h=.052+.006*fbm(Y*4,R_*4,0,9)+.004*np.sin(Y*31);P_=o+d*(R_+.02*fbm(Y*3,R_*0,0,4))[...,None]+n*h[...,None]+np.stack([0*Y,Y,0*Y],-1)
            mesh.sheet(P_,np.array((.330,.332,.325))*(.8+.45*noise(Y*3,R_*2,0,5))[...,None],PLAIN,0,flip=s>0)
            for q in (r0+.05,r1-.05):stick(o+[0,a,0]+d*q+n*.063,o+[0,b,0]+d*q+n*.063,.038,.014,d,shade(AGED,.8),rng,TIMBER,.6)
        at=np.array(joints);moss(rng,rect,s,.030,.93,60+s,low=.62,thick=.060,near=lambda Y,R_:.16*np.exp(-(np.abs(Y[...,None]-at).min(-1)/.05)**2))
        stick(o+[0,y0,0]+d*.075+n*.062,o+[0,y1,0]+d*.075+n*.062,.17,.024,d,shade(TAR,1.7),rng,TIMBER,.6)
def corrugated(rng,rect):
    """Galvanised sheets, dull with age, with rust along their laps and round the nails."""
    U=rng.uniform;y0,y1=rect[2]-GABLE-.02,rect[3]+GABLE+.02;pitch=.076
    for s in (-1,1):
        o,d,n,long=frame_(rect,s);y=y0;k=0
        while y<y1-.05:
            w=min(.87,y1-y);tone=U(.80,1.08);warm=U(0,.35);rows=((0.,long*.52),(long*.48,long+.02+U(-.012,.012)));
            for i,(a,b) in enumerate(rows):
                ys=np.linspace(y,y+w+(.045 if y+w<y1-.05 else 0),max(8,int(w/pitch*5)));rs=np.linspace(a,b,5);Y,R_=np.meshgrid(ys,rs);h=.0095*np.cos(2*pi*(Y-y0)/pitch)+.012+.0035*(1-i)+.002*(k%2)+.006*fbm(Y*.9,R_*.9,k,8)
                P_=o+d*R_[...,None]+n*h[...,None]+np.stack([0*Y,Y,0*Y],-1)
                rust=np.clip(smooth(.05,.50,fbm(Y*2.1+k*3,R_*.9,s,21)+warm*.5)*.8+.75*np.exp(-((R_-b)/.10)**2)*(.4+noise(Y*9,R_,0,3))+.5*np.exp(-((Y-y)/.03)**2),0,.92)[...,None]
                c=np.array((.565,.575,.57))*tone*(.86+.25*noise(Y*3,R_*1.3,k,6))[...,None];c=c*(1-rust)+np.array((.43,.255,.165))*(.75+.5*noise(Y*11,R_*7,k,16))[...,None]*rust;c=c*(1+.10*np.cos(2*pi*(Y-y0)/pitch))[...,None]
                mesh.sheet(P_,c,PLAIN,0,flip=s>0)
                # From below: the zinc has kept better there, but it is brown at every lap.
                j=slice(None,None,2);under=P_[::2,j]-n*.0075;mesh.sheet(under,(c*.55+np.array((.20,.19,.175)))[::2,j]*.92,PLAIN,0,flip=s<0)
            for r in (.18,.60,1.02,1.44,1.86,2.28,2.70):
                if r<long-.05:
                    for q in np.arange(y+pitch*1.0,y+w-.02,pitch*3):p=o+d*r+[0,y0+round((q-y0)/pitch)*pitch,0]+n*.024;nail(p+n*.003,n,.011,(.38,.27,.21))
            y+=w;k+=1
        bend=[(.17,.028),(.10,.030),(.03,.045),(0,.052)];pts=np.array([[o+[0,q,0]+d*r+n*h for q in np.linspace(y0-.01,y1+.01,14)] for r,h in bend]);mesh.sheet(pts,(.50,.49,.475),PLAIN,0,flip=s<0)
def strap(rng,p,along,out_,long,w=.042,c=IRON):
    """A forged hinge: a strap that narrows to a spade, with nails, and the pin it turns on."""
    p,a,o=[np.asarray(q,float) for q in (p,along,out_)];up=np.array([0,0,1.])
    prof=((0,w/2),(long*.72,w*.36),(long*.86,w*.30),(long*.90,w*.62),(long*.95,w*.62),(long,w*.10))
    pts=np.array([[p+a*u+up*h*e+o*.005 for u,h in prof] for e in (-1,1)]);k=np.dot(np.cross(up,a),o);grid(pts,np.broadcast_to(o,pts.shape).copy(),c,PLAIN,0)
    for e in (-1,1):q=np.array([[p+a*u+up*h*e+o*z for u,h in prof] for z in (0,.005)]);grid(q,np.broadcast_to(up*e,q.shape).copy(),shade(c,.8),PLAIN,0)
    for u in np.linspace(.12,.82,4)*long:rod(p+a*u+o*.004,p+a*u+o*.010,.009,shade(c,1.25),PLAIN,7,.005)
    rod(p-up*w*.75+o*.002,p+up*w*.75+o*.002,.013,shade(c,.9),PLAIN,9)
def pull(p,out_,c=IRON,h=.17):
    """A bent iron to hold on to."""
    p,o=np.asarray(p,float),np.asarray(out_,float);up=np.array([0,0,1.])
    pipe([p-up*h/2,p-up*h/2+o*.030,p-up*h*.36+o*.050,p+up*h*.36+o*.050,p+up*h/2+o*.030,p+up*h/2],.0085,shade(c,1.2),PLAIN,8)
    for e in (-1,1):rod(p+up*h/2*e,p+up*h/2*e+o*.004,.024,c,PLAIN,10)
def turnedto(p,n,c,m,k):
    """A flat piece that faces n, whichever way round its corners come."""
    a=[np.asarray(q,float) for q in p[:3]];quad(p if np.cross(a[1]-a[0],a[2]-a[0])@np.array(n,float)>0 else p[::-1],c,m,k)
def leaf(rng,w,h,s,outside=RED,inside=None,t=.05,boards=8,wear=1.):
    """A plank door in its own frame: the hinge line at x 0, the leaf along x towards s, its outer face at y 0."""
    U=rng.uniform;edges=[0.]
    while len(edges)<=boards:edges.append(edges[-1]+U(.85,1.15))
    edges=np.array(edges)*w/edges[-1];thick=.028
    for a,b in zip(edges,edges[1:]):
        x=s*(a+b)/2;foot=U(0,.010);c=shade(mix(outside,(.50,.25,.19),U(0,.2)),U(.86,1.08));k=U(0,20);wood=mix(AGED,(.45,.40,.34),U(0,1));N=9;z=np.linspace(foot,h-U(0,.006),N+1);x0,x1=s*(a+.0015),s*(b-.0015)
        bare=np.clip(np.exp(-(z-foot)/.10)*.85+.40*smooth(.10,.45,fbm(np.full(N+1,k),z*1.8,k,5))*wear,0,.9)[:,None,None]
        pts=np.array([[(x0,U(0,.0015),q),(x1,0,q)] for q in z]);grid(pts,np.broadcast_to([0,-1.,0],pts.shape).copy(),np.broadcast_to(np.array(c)*(1-bare)+np.array(wood)*bare,(N+1,2,3)),TIMBER,k)
        if inside is None:continue
        # Old blue, thin where hands and weather have been at it, but blue all the way.
        q=shade(inside,U(.86,1.12));q=mix(q,(.30,.46,.58),U(0,.35));bare=np.clip(np.exp(-(z-foot)/.09)*.70+.62*smooth(.16,.46,fbm(np.full(N+1,k+5),z*2.3,k,7))*wear,0,.8)[:,None,None]
        pts=np.array([[(x0,thick,e),(x1,thick,e)] for e in z]);grid(pts,np.broadcast_to([0,1.,0],pts.shape).copy(),np.broadcast_to(np.array(q)*(1-bare)+np.array(shade(wood,.95))*bare,(N+1,2,3)),TIMBER,k)
        for e,n in ((x0,-s),(x1,s)):turnedto([(e,0,foot),(e,thick,foot),(e,thick,h),(e,0,h)],(n,0,0),shade(q,.7),TIMBER,k)
        for e,n in ((foot,-1),(h,1)):turnedto([(x0,0,e),(x1,0,e),(x1,thick,e),(x0,thick,e)],(0,0,n),shade(wood,.8),TIMBER,k)
    if inside is None:return
    tone=lambda:painted(rng,shade(mix(inside,(.22,.42,.58),U(0,.3)),U(.92,1.1)),.30)
    for z in (.26,h/2+.02,h-.24):stick((s*.03,thick+.011,z),(s*(w-.03),thick+.011,z),.135,.022,(0,0,1),tone(),rng,TIMBER,.3)
    for z0,z1 in ((.35,h/2-.07),(h/2+.11,h-.33)):stick((s*.07,thick+.010,z0),(s*(w-.07),thick+.010,z1),.115,.020,(0,0,1),tone(),rng,TIMBER,.3)
    for z in (.26,h/2+.02,h-.24):
        for a,b in zip(edges,edges[1:]):
            for e in (-.03,.03):rod((s*(a+b)/2,thick+.021,z+e),(s*(a+b)/2,thick+.0245,z+e),.006,(.28,.24,.22),PLAIN,6,.004)
def padlock(p,out_,c=(.50,.42,.24)):
    """Hasp, staple and lock."""
    p,o=np.asarray(p,float),np.asarray(out_,float);side=np.cross([0,0,1.],o);box(p+o*.006,np.abs(side)*.16+np.abs(o)*.006+[0,0,.040],IRON);box(p+side*.095+o*.004,np.abs(side)*.05+np.abs(o)*.008+[0,0,.075],shade(IRON,1.2))
    q=p+side*.050;pipe([q+o*.012+[0,0,.012],q+o*.030+[0,0,.016],q+o*.034+[0,0,-.004],q+o*.030+[0,0,-.030]],.006,shade(IRON,1.3),PLAIN,7);pipe([q+o*.030+side*e*.016+[0,0,z] for e,z in ((-1,-.055),(-1,-.018),(-.6,-.004),(.6,-.004),(1,-.018),(1,-.055))],.0045,ZINC,METAL,7)
    box(q+o*.030+[0,0,-.078],np.abs(side)*.052+np.abs(o)*.020+[0,0,.048],c,PLAIN)
def locked(rng,rect,foot,wide,tall):
    """The double doors of the first two sheds, shut since the summer began."""
    x0,x1,y0,_=rect;m=(x0+x1)/2;y=y0-.030;gap=.012
    for s in (-1,1):
        transform(m-s*(wide/2-.006),y+U_(rng,.006),foot+U_(rng,.012));first=len(vtx);leaf(rng,wide/2-gap/2-.006,tall,s,boards=6)
        for a,z in ((0,.32),(0,tall-.34)):strap(rng,(0,-.001,z),(s,0,0),(0,-1,0),wide*.36)
        pull((s*(wide/2-.13),-.002,1.03),(0,-1,0));spin(first,(0,0,0),(0,1,0),s*.004)
        transform(0,0,0)
        trim((m+s*(wide/2+.055),y0-.034,foot-.03),(m+s*(wide/2+.055),y0-.034,foot+tall+.02),.11,.028,(1,0,0),rng,low=tall)
    trim((m-wide/2-.13,y0-.036,foot+tall+.072),(m+wide/2+.13,y0-.036,foot+tall+.072),.12,.030,(0,0,1),rng);trim((m-wide/2-.15,y0-.056,foot+tall+.140),(m+wide/2+.15,y0-.056,foot+tall+.140),.085,.018,(0,1,-.3),rng)
    # A bar across both leaves holds them together, with the lock on it.
    padlock((m-.03,y-.004,foot+1.16),(0,-1,0));stick((m-wide/2+.02,y+.022,foot-.055),(m+wide/2-.02,y+.022,foot-.055),.05,.10,(0,1,0),shade(TAR,1.8),rng,TIMBER,.6)
def U_(rng,a):return rng.uniform(-a,a)
def shed(rng,rect,foot,roof,style,door,lake=()):
    """A closed shed on land."""
    transform(0,0,0);x0,x1,y0,y1=rect;m=(x0+x1)/2;under=lambda x:float(slope(x,rect))-.055;hem=lambda x,y:max(foot-.06,ground(x,y)+.05)
    wide,tall=door;hole=(m-wide/2-x0,m+wide/2-x0,foot-.2,foot+tall)
    footing(rng,rect,foot-.10);sill(rng,rect,foot-.05)
    low=lambda f:lambda u:max(foot-.10,ground(*f(u))+.03)
    cladding((x0,y0),(1,0),(0,-1),x1-x0,lambda u:under(x0+u),low(lambda u:(x0+u,y0-.05)),rng,[hole],**style);cladding((x0,y1),(1,0),(0,1),x1-x0,lambda u:under(x0+u),low(lambda u:(x0+u,y1+.05)),rng,lake,**style)
    for x,n in ((x0,-1),(x1,1)):cladding((x,y0),(0,1),(n,0),y1-y0,lambda u:EAVE-.03,low(lambda u:(x+n*.05,y0+u)),rng,**style)
    corners(rng,rect,lambda x,y:max(foot-.12,ground(x,y)+.02));eaves(rng,rect);transform(0,0,0);roof(rng,rect);locked(rng,rect,foot,wide,tall);transform(0,0,0)
def pane(rng,rect,x,z,w,h):
    """A small old window towards the lake: four panes, one of them cracked long ago, dust behind."""
    y=rect[3]+.004;picture([(x+w/2,y,z+h/2),(x-w/2,y,z+h/2),(x-w/2,y,z-h/2),(x+w/2,y,z-h/2)],(1640,1893,146,86),(.62,.66,.68))
    for s in (-1,1):trim((x+s*(w/2+.035),y+.024,z-h/2-.07),(x+s*(w/2+.035),y+.024,z+h/2+.07),.085,.03,(1,0,0),rng,wear=.35);trim((x-w/2-.07,y+.026,z+s*(h/2+.035)),(x+w/2+.07,y+.026,z+s*(h/2+.035)),.085,.03,(0,0,1),rng,wear=.35)
    trim((x,y+.012,z-h/2),(x,y+.012,z+h/2),.030,.022,(1,0,0),rng,wear=.35);trim((x-w/2,y+.012,z),(x+w/2,y+.012,z),.030,.022,(0,0,1),rng,wear=.35);trim((x-w/2-.10,y+.060,z-h/2-.085),(x+w/2+.10,y+.060,z-h/2-.085),.10,.022,(0,1,-.2),rng,wear=.4)
DIM=[]              # stretches of vertices that belong to the inside of the third shed
def third(rng):
    """Nils's shed, with an inside."""
    transform(0,0,0);U=rng.uniform;rect=THREE;x0,x1,y0,y1=rect;m=6.2;under=lambda x:float(slope(x,rect))-.055
    wet=lambda y:.17 if y>-3.0 else .30 if y>-3.6 else max(.40,ground(x0-.06,y)+.02)
    S=dict(widths=(.155,.225),strip=.050,proud=.022,tone=.98)
    cladding((x0,y0),(1,0),(0,-1),4.4,lambda u:under(x0+u),lambda u:.46,rng,inner=lambda u:.44,holes=[(.78,3.62,-1,2.87)],**S)
    cladding((x0,y1),(1,0),(0,1),4.4,lambda u:under(x0+u),lambda u:.17,rng,inner=lambda u:.17,holes=[(.35,3.95,-1,2.75)],**S)
    cladding((x0,y0),(0,1),(-1,0),y1-y0,lambda u:EAVE-.03,lambda u:wet(y0+u),rng,inner=lambda u:.44 if y0+u<-2.4 else .12,slits=((1.55,.95,2.35),(3.10,.5,1.65),(4.35,1.15,2.75),(5.95,.6,2.0),(7.9,1.2,2.6)),**S)
    cladding((x1,y0),(0,1),(1,0),y1-y0,lambda u:EAVE-.03,lambda u:wet(y0+u),rng,inner=lambda u:.44 if y0+u<-2.4 else .12,slits=((.95,1.3,2.6),(2.55,.6,1.9),(4.75,1.0,2.7),(6.6,.5,1.8)),**S)
    corners(rng,rect,lambda x,y:.40 if y<0 else .15);eaves(rng,rect,inside=True,boards=False)
    corrugated(rng,rect)
    # Trims round both openings. Towards the lake they are bare.
    for x in (4.722,7.678):trim((x,y0-.036,.46),(x,y0-.036,2.90),.115,.026,(1,0,0),rng,low=2.4)
    trim((4.62,y0-.038,2.945),(7.78,y0-.038,2.945),.125,.030,(0,0,1),rng);trim((4.60,y0-.060,3.018),(7.80,y0-.060,3.018),.09,.018,(0,1,-.3),rng)
    for x in (4.295,8.005):trim((x,y1+.036,.16),(x,y1+.036,2.80),.105,.026,(1,0,0),rng,low=2.6)
    trim((4.22,y1+.038,2.805),(8.08,y1+.038,2.805),.12,.030,(0,0,1),rng)
    # Sills on stone where there is ground, on piles where there is water.
    for x in (x0+.10,x1-.10):
        stick((x,y0+.02,.36),(x,y1-.02,.36),.14,.14,(1,0,0),shade(TAR,1.5),rng,TIMBER,.7)
        for y in (-2.9,-1.3,.25,1.68):rod((x,y,-.8),(x,y,.30),.085,shade(TAR,1.25),TIMBER,10)
        y=y0+.2
        while y<-3.5:long=U(.32,.5);rock((x,y+long/2,.16),(.16,long*.52,.17),rng,shade((.475,.465,.44),U(.7,1.1)),14,8,U_(rng,.05),.14,4,6);y+=long
    for x in (4.35,8.05):rock((x,y0+.14,.32),(.30,.17,.16),rng,shade((.475,.465,.44),U(.8,1.1)),14,8,0,.14,4,6)
    # The threshold: a worn oak beam with an iron along its edge.
    stick((4.60,y0+.075,.435),(7.80,y0+.075,.435),.19,.13,(0,1,0),shade((.80,.72,.60),.80),rng,step=.4);box((6.2,y0-.014,.487),(2.8,.008,.030),RUST)
    first=len(vtx);inside(rng);DIM.append((first,len(vtx)))
    lakedoor(rng)
def inside(rng):
    U=rng.uniform;x0,x1,y0,y1=THREE;wood=lambda a=.68,b=.92:shade(OLD,U(a,b))
    # The frame stands 62 mm in, against the bare back of the boards.
    ys=(-7.44,-5.95,-4.42,-2.88,-1.30,.25,1.66)
    for x,s in ((x0+.112,1),(x1-.112,-1)):
        for y in ys:stick((x,y,.42),(x,y,2.76),.10,.10,(1,0,0),wood(),rng,step=.4)
        stick((x,y0+.07,2.80),(x,y1-.07,2.80),.10,.10,(1,0,0),wood(),rng,step=.5)
        stick((x-s*.022,y0+.07,1.60),(x-s*.022,y1-.07,1.60),.075,.05,(0,0,1),wood(),rng,step=.5)
        for a,b in (((ys[0]+.05,1.72),(ys[1]-.08,2.72)),((ys[6]-.05,1.72),(ys[5]+.08,2.72)),((ys[3]-.05,.62),(ys[2]+.08,1.52))):stick((x-s*.02,*a),(x-s*.02,*b),.09,.045,(0,1,-1),wood(),rng,step=.4)
    # Across the ends: posts beside the openings, the head above them, and what stands on it to the ridge.
    for y,xs,z,s in ((y0+.112,(4.73,7.67),2.93,1),(y1-.112,(4.285,8.015),2.83,-1)):
        for x in xs:stick((x,y,.16 if y>0 else .44),(x,y,z),.10,.10,(1,0,0),wood(),rng,step=.4)
        stick((x0+.07,y,z),(x1-.07,y,z),.12,.10,(0,0,1),wood(),rng,step=.5)
        for x in (5.3,6.2,7.1):stick((x,y,z+.05),(x,y,float(slope(x,THREE))-.17),.075,.10,(1,0,0),wood(),rng,step=.4)
    # Tie beams from wall to wall. Things that are seldom needed lie on them.
    for y in ys[1:-1]:stick((x0+.065,y+.075,2.90),(x1-.065,y+.075,2.90),.14,.05,(0,0,1),wood(),rng,step=.5)
    stick((6.2,y0+.08,RIDGE-.13),(6.2,y1-.08,RIDGE-.13),.14,.03,(0,0,1),wood(),rng,step=.6)
    # Floor boards run the way the trailer rolls. Below them it is dark.
    quad([(4.06,y0+.15,.452),(8.34,y0+.15,.452),(8.34,-2.40,.452),(4.06,-2.40,.452)],(.035,.03,.028));x=4.075;k=0
    while x<8.31:
        w=min(U(.165,.225),8.325-x)
        if 8.325-x-w<.06:w=8.325-x
        cut=(-5.2,-4.42)[k%2]+U(-.02,.02);worn=.10*math.exp(-((x+w/2-6.2)/.9)**2)
        for a,b in ((y0+.165,cut-.003),(cut+.003,-2.405)):stick((x+w/2,a,FLOOR-.016),(x+w/2,b,FLOOR-.016),w-.007,.032,(-1,0,0),shade(OLD,U(.70,.90)+worn),rng,step=.42,faces=(0,2,3))
        x+=w;k+=1
    for y in (y0+.24,-5.2,-4.42,-2.50):
        for x in np.arange(4.17,8.3,.20):
            for e in (-.02,.02):nail((x+U(-.01,.01),y+e,FLOOR+.0012),(0,0,1),.0045,(.25,.21,.19))
    # The stage along the west wall and out over the lake.
    y=-2.395
    while y<3.19:
        w=min(U(.125,.155),3.20-y);y_=y+w/2;a=4.075 if y_<1.72 else 4.25;fresh=U(.98,1.16) if y>1.75 else U(.74,.94);stick((a+U(0,.012),y_,STAGE-.018),(5.45+U(-.012,.010),y_,STAGE-.018),w-.008,.036,(0,1,0),shade((.98,.955,.92),fresh),rng,step=.4)
        for x in (4.42,5.30):
            for e in (-.03,.03):nail((x,y_+e,STAGE+.0015),(0,0,1),.005,(.26,.23,.21))
        y+=w
    for x in (4.42,5.32):stick((x,-2.40,STAGE-.105),(x,3.14,STAGE-.105),.135,.07,(0,0,1),shade(TAR,1.6),rng,TIMBER,.6)
    for x in (4.42,5.32):
        for y in (-1.3,.35,1.95,3.02):rod((x,y,-.9),(x,y,.33),.072,shade(TAR,1.3),TIMBER,10)
    # A post at the end to tie a boat to, with rope on it.
    rod((5.33,3.10,-.9),(5.33,3.10,.98),.062,shade(AGED,.86),TIMBER,12);rod((5.33,3.10,.98),(5.33,3.10,.995),.062,AGED,TIMBER,12,.045);q=np.linspace(0,6*pi,44);pipe([(5.33+.069*cos(t),3.10+.069*sin(t),.70+.016*t/(2*pi)*1.25) for t in q],.0085,(.66,.60,.46),PLAIN,6)
    # The head of the slip: upright planks below the edge of the floor, green where the water stands.
    x=5.46
    while x<8.28:
        w=U(.14,.19);w=min(w,8.30-x);slime=lambda f:mix((.16,.19,.10),(.30,.265,.22),min(1,f*1.5));stick((x+w/2,-2.385,-.25),(x+w/2,-2.385,.455),w-.005,.03,(1,0,0),slime,rng,TIMBER,.15);x+=w
    stick((5.45,-2.41,FLOOR-.04),(8.32,-2.41,FLOOR-.04),.06,.085,(0,1,0),wood(.7,.8),rng,step=.5)
    # A ledge along the east wall, and a rail to fend the boat off.
    stick((8.215,-2.38,.405),(8.215,1.72,.405),.23,.035,(1,0,0),wood(.75,.85),rng,step=.45);stick((8.10,-2.38,.33),(8.10,1.72,.33),.10,.05,(0,0,1),shade(TAR,1.7),rng,TIMBER,.6)
def lakedoor(rng):
    """The one wide door towards the lake, opened all the way round and hooked to the east wall."""
    U=rng.uniform;transform(8.4,1.86,.24,-pi/2);w,h=3.58,2.46;first=len(vtx);x=0.
    # Its own frame: along the wall from the corner, y away from it.
    while x<w-.02:
        b=min(U(.16,.22),w-x)
        if w-x-b<.07:b=w-x
        c=mix(AGED,RAW,U(0,.7));low=lambda f,c=c,k=U(.6,1.2):shade(mix(c,(.27,.27,.19),float(.75*math.exp(-f*6)*k)),k*.25+.75);stick((x+b/2,.066,U(0,.02)),(x+b/2,.066,h),b-.006,.026,(1,0,0),low,rng,TIMBER,.28);x+=b
    for z in (.30,h/2,h-.28):stick((.05,.090,z),(w-.05,.090,z),.15,.026,(0,0,1),shade(mix(AGED,RAW,U(0,.7)),U(.85,1.05)),rng,TIMBER,.4)
    for a,b,p,q in ((.08,w/2,.38,h/2-.08),(w/2,w-.08,h/2-.08,.38),(.08,w/2,h/2+.08,h-.36),(w/2,w-.08,h-.36,h/2+.08)):stick((a,.089,p),(b,.089,q),.125,.024,(0,0,1),shade(mix(AGED,RAW,U(0,.7)),U(.85,1.05)),rng,TIMBER,.4)
    for z in (.30,h-.28):strap(rng,(-.02,.106,z),(1,0,0),(0,1,0),.95,.055)
    # The hook at its free end.
    pipe([(w+.10,.012,1.05),(w+.10,.060,1.05),(w+.07,.112,1.06),(w-.05,.118,1.065),(w-.07,.106,1.05)],.0065,shade(IRON,1.3),PLAIN,7);pull((w-.22,.106,1.05),(0,1,0));transform(0,0,0)
def nilsdoor(rng,s):
    """One of the two that the game moves. s is 1 for the west leaf, -1 for the east one."""
    transform(0,0,0);leaf(rng,1.39,2.32,s,RED,BLUE,boards=8)
    for z in (.26,2.08):
        strap(rng,(0,-.001,z),(s,0,0),(0,-1,0),.86,.048)
        rod((-s*.012,-.004,z-.055),(-s*.012,-.004,z+.055),.012,IRON,PLAIN,9)
    pull((s*1.22,-.002,1.02),(0,-1,0));pull((s*1.22,.028,1.02),(0,1,0),shade(IRON,1.1),.15)
    if s>0:
        # A staple for the lock, and the hook inside.
        box((1.35,-.006,1.20),(.05,.010,.07),IRON);pipe([(1.35,-.010,1.215),(1.35,-.032,1.215),(1.35,-.032,1.185),(1.35,-.010,1.185)],.005,shade(IRON,1.3),PLAIN,6)
    else:
        # The hasp hangs down, with the open lock on it.
        box((-1.34,-.007,1.20),(.05,.012,.06),IRON);box((-1.335,-.013,1.115),(.036,.005,.13),shade(IRON,1.15));pipe([(-1.35,-.022,1.065),(-1.35,-.022,1.095),(-1.335,-.024,1.108),(-1.32,-.022,1.095),(-1.32,-.022,1.085)],.0042,ZINC,METAL,6);box((-1.335,-.024,1.040),(.048,.018,.045),(.50,.42,.24))
        rod((-1.28,.040,.62),(-1.28,.040,1.02),.010,shade(IRON,1.1),PLAIN,8);pipe([(-1.28,.040,1.02),(-1.25,.055,1.03),(-1.23,.055,1.02)],.009,shade(IRON,1.1),PLAIN,7)
def build(rng):
    shed(random.Random(311),ONE,.60,tiles,dict(widths=(.135,.18),strip=.044),(2.50,2.12))
    # The second is clad with wide boards laid on one another.
    shed(random.Random(322),TWO,.62,felt,dict(widths=(.19,.235),strip=.105,proud=.024,tone=.93,dry=1.35),(2.44,2.10),[(1.55,2.35,1.62,2.24)])
    pane(random.Random(9),TWO,.35,1.93,.80,.62)
    third(random.Random(333))
