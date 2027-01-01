"""What everything in the closed kiosk is put together from: planed timber with its edges broken, boarding with grooves,
boxes and lathe work with soft edges, printed paper. All of it is looked at from half a metre, so nothing has the
knife edges that a plain box() would give it."""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh
from mesh import *
from tiles import TILES, TURNED
CREAM=(.835,.795,.665);DADO=(.455,.545,.515);WHITE=(.86,.855,.815);GREEN=(.10,.27,.21);RED=(.565,.150,.092);TRIM=(.90,.875,.79)
BARE=(.60,.52,.40);GREYED=(.46,.42,.36);STEEL=(.60,.62,.63);ZINC=(.55,.57,.57);BRASS=(.66,.52,.27);IRON=(.135,.125,.115);RUST=(.40,.215,.125);BLACK=(.060,.061,.065);DUST=(.47,.45,.415);KRAFT=(.655,.500,.335);PAPER=(.90,.885,.83);ENAMEL=(.885,.885,.855)
OLD=(1.02,.95,.86)
def mix(a,b,t):return tuple(p+(q-p)*t for p,q in zip(a,b))
def unit(v):v=np.asarray(v,float);return v/max(1e-9,np.linalg.norm(v))
def tile(name):return TILES[name]
def triangles(q,base=0):
    for a,b,c,d in q:tri.extend([[base+a,base+b,base+c],[base+a,base+c,base+d]])
# --- Timber ---------------------------------------------------------------------------------------------
def bar(a,b,w,t,side,c,rng,m=TIMBER,r=.0035,step=.30,ends=True):
    """Planed timber from a to b, w wide along `side` and t thick, its four long edges broken. `c` is a colour or a
    function of how far along one is. BOARD brings the photographed wood along its length."""
    a,b=np.asarray(a,float),np.asarray(b,float);d=b-a;L=np.linalg.norm(d);d/=L;s=np.asarray(side,float);s=unit(s-d*np.dot(s,d));u=np.cross(d,s);r=min(r,w*.3,t*.3);tone=c if callable(c) else lambda f:c
    x,y=w/2,t/2;ring=[(-x+r,y),(x-r,y),(x,y-r),(x,-y+r),(x-r,-y),(-x+r,-y),(-x,-y+r),(-x,y-r)];k=rng.uniform(0,20);row=rng.randrange(5);start=rng.uniform(0,1)
    cuts={round(q,5) for q in np.linspace(0,1,max(1,math.ceil(L/step))+1)}
    if m==BOARD:cuts|={round(f,5) for q in range(1,int(start+.41*L)+2) if .002<(f:=(q-start)/(.41*L))<.998}
    cuts=sorted(cuts);wood=lambda f:1-abs((start+.41*L*f)%2-1);round_=0.
    for i in range(8):
        p,q=ring[i],ring[(i+1)%8];e=np.array([q[0]-p[0],q[1]-p[1]]);l=np.linalg.norm(e)
        n=(u,s,-u,-s)[i//2] if i%2==0 else unit(s*np.sign(p[0]+q[0])+u*np.sign(p[1]+q[1]))
        base=len(vtx);v0=round_;round_+=l
        for j,f in enumerate(cuts):
            col=tone(f)
            if i%2:col=mix(col,shade(col,1.12),.7)
            for h,(g0,g1) in enumerate((p,q)):
                pt=a+d*L*f+s*g0+u*g1
                if m==BOARD:push(pt,n,col,uv(m,wood(f)),(row+.09+.80*min(1,max(0,((g0+x) if i in (0,1,3,4,5,7) else (g1+y))/max(w,.10))))*.0922)
                else:push(pt,n,col,m,k)
            if j:o=base+2*j;tri.extend([[o-2,o-1,o+1],[o-2,o+1,o]])
    if not ends:return
    for p,n,f in ((a,-d,0.),(b,d,1.)):
        base=len(vtx);col=shade(tone(f),.80)
        for g0,g1 in ring:
            if m==BOARD:push(p+s*g0+u*g1,n,col,uv(m,wood(f)*.9+.05*(g0/x+1)/2),(row+.40+.2*g1/y)*.0922)
            else:push(p+s*g0+u*g1,n,col,m,k)
        tri.extend([[base,base+j,base+j+1] for j in range(1,7)])
def paint(rng,c,wear=.10,under=BARE,lows=(),scale=1.):
    """The colour of an old painted length of wood: here and there it is worn through. `lows` are places along it, from 0
    to 1, that hands or feet have worn bare."""
    k=[rng.random() for _ in range(11)];tone=rng.uniform(.93,1.05);wood=mix(under,GREYED,rng.random())
    def tint(f):
        q=min(9.999,max(0,f*10*scale)%10);i=int(q);v=k[i]*(1-q+i)+k[i+1]*(q-i);t=wear*1.8*float(smooth(.5,.95,v))
        for at,wide,much in lows:t=max(t,much*math.exp(-((f-at)/wide)**2))
        return shade(mix(c,wood,min(.9,t)),tone*(.97+.06*v))
    return tint
def slab(p,d,c,m=PLAIN,k=0.,r=.004,n=None):
    """A box with its edges broken. `c` may be a function of a point. Its large faces are divided so that shade can lie on them."""
    p,d=np.asarray(p,float),np.asarray(d,float);h=d/2;r=min(r,*(h*.45));tone=c if callable(c) else lambda q:c;step=n or .16
    for i in range(3):
        j,l=(i+1)%3,(i+2)%3
        for s in (-1,1):
            na,nb=max(1,round(2*h[j]/step)),max(1,round(2*h[l]/step));A,B=np.linspace(-h[j]+r,h[j]-r,na+1),np.linspace(-h[l]+r,h[l]-r,nb+1);q=np.zeros((nb+1,na+1,3));q[...,i]=s*h[i];q[...,j],q[...,l]=np.meshgrid(A,B);n_=np.zeros(3);n_[i]=s
            grid(q+p,np.broadcast_to(n_,q.shape).copy(),np.array([[tone(v) for v in w] for w in q+p]) if callable(c) else c,m,k)
        # The four edges that run along this axis.
        for sj in (-1,1):
            for sl in (-1,1):
                a=np.zeros(3);a[j],a[l]=sj*h[j],sl*(h[l]-r);b=np.zeros(3);b[j],b[l]=sj*(h[j]-r),sl*h[l];n_=np.zeros(3);n_[j],n_[l]=sj,sl;e=np.zeros(3);e[i]=h[i]-r;base=len(vtx)
                for q in (a-e,a+e,b+e,b-e):push(p+q,unit(n_),shade(tone(p+q),1.05),m,k)
                triangles([(0,1,2,3)],base)
    for sx in (-1,1):
        for sy in (-1,1):
            for sz in (-1,1):
                s=np.array([sx,sy,sz],float);base=len(vtx)
                for i in range(3):q=s*(h-r);q[i]=s[i]*h[i];push(p+q,unit(s),tone(p+q),m,k)
                tri.append([base,base+1,base+2])
def turned(o,axis,profile,c,m=PLAIN,steps=24,tint=None,sharp=.35):
    """Off the lathe: (how far along the axis, radius). Where the profile bends sharply the edge stays an edge."""
    o,axis=np.asarray(o,float),unit(axis);s=unit(np.cross(axis,[0,0,1.] if abs(axis[2])<.9 else [1.,0,0]));u=np.cross(axis,s);q=np.linspace(0,2*pi,steps,endpoint=False);ring=s*np.cos(q)[:,None]+u*np.sin(q)[:,None];pts=np.array(profile,float);col=[c]*len(pts) if tint is None else tint
    for i in range(len(pts)-1):
        a,b=pts[i],pts[i+1];e=b-a
        if np.linalg.norm(e)<1e-7:continue
        slope=lambda e:unit([-e[1],e[0]])
        n=slope(e);ends=[]
        for j,k in ((i-1,0),(i+1,1)):
            other=slope(pts[j+1]-pts[j]) if 0<=j<len(pts)-1 and np.linalg.norm(pts[j+1]-pts[j])>1e-7 else n
            ends.append(unit(n+other) if np.dot(n,other)>1-sharp else n)
        base=len(vtx)
        for (h,r),nn,cc in ((a,ends[0],col[i]),(b,ends[1],col[i+1])):
            for w in ring:push(o+axis*h+w*r,axis*nn[0]+w*nn[1],cc,m,0)
        tri.extend([t for k in range(steps) for t in ([base+k,base+(k+1)%steps,base+steps+(k+1)%steps],[base+k,base+steps+(k+1)%steps,base+steps+k])])
# The sides of a groove are thinner than a pixel. A colour that changes across them overshoots there and leaves bright specks along the joints,
# so after the light has been baked their lower edge takes the colour of the upper one. Pairs of vertices: (lower, upper).
SEAMS=[]
def seams(base,rows,w):SEAMS.extend((base+i*w+a,base+i*w+b) for i in range(rows) for a,b in ((0,1),(w-1,w-2)))
def level(v):
    for a,b in SEAMS:v[a]=(*v[a][:8],*v[b][8:11],v[a][11])
def boarding(o,t,u,n,across,along,rng,colour,width=.105,holes=(),marks=(),step=.17,groove=.006,m=TIMBER,first=None):
    """Tongued and grooved boards. o is a corner, t runs across the boards and u along them, n towards the room.

    `holes` are openings and `marks` places where something hung or stood: (from, to, from, to) across and along, and for a
    mark what the colour is multiplied by. `colour` is a function of (across, along) and a number of the board's own."""
    o,t,u,n=[np.asarray(q,float) for q in (o,t,u,n)];U=rng.uniform;edges=[0. if first is None else first]
    while edges[-1]<across-width*.6:edges.append(edges[-1]+width*U(.985,1.015))
    edges=np.array(edges);edges=edges*across/edges[-1];rows=set(np.round(np.linspace(0,along,max(2,math.ceil(along/step)+1)),4))
    for h in holes:rows|={round(q,4) for q in h[2:4] if 0<q<along}
    for h in marks:rows|={round(q+e,4) for q in h[2:4] for e in (-.002,.002) if 0<q+e<along}
    rows=np.array(sorted(rows))
    for a,b in zip(edges,edges[1:]):
        g=min(groove*.55,(b-a)*.12);e=min(.0055,(b-a)*.2);cols={0.,g,g+e,b-a-g-e,b-a-g,b-a}
        for h in holes:cols|={round(q-a,5) for q in h[:2] if g<q-a<b-a-g}
        for h in marks:cols|={round(q-a+e,5) for q in h[:2] for e in (-.002,.002) if g<q-a+e<b-a-g}
        cols=np.array(sorted(cols));k=U(0,20);cup=U(-.0010,.0010);own=U(0,1);X=a+cols;deep=np.where((cols<=1e-9)|(cols>=b-a-1e-9),-groove,cup)
        A,Z=np.meshgrid(X,rows);pts=o+t*A[...,None]+u*Z[...,None]+n*np.broadcast_to(deep,A.shape)[...,None];c=np.array(colour(A,Z,own),float)
        for h in marks:c=c*np.where(((A>h[0])&(A<h[1])&(Z>h[2])&(Z<h[3]))[...,None],np.array(h[4],float),1.)
        c=c*np.where((cols<=g+1e-9)|(cols>=b-a-g-1e-9),.60,1.)[None,:,None];nn=np.broadcast_to(n,pts.shape).copy();nn[:,1]=unit(n-t*.5);nn[:,-2]=unit(n+t*.5);nn[:,0]=nn[:,1];nn[:,-1]=nn[:,-2];base=len(vtx);s=len(tri);w=len(X);seams(base,len(rows),w)
        if m==BOARD:
            # The sides of a groove keep the grain of its edge: seen from the side they would reach into the next plank of the texture.
            row=rng.randrange(5);start=U(0,1);uu=uv(BOARD,1-np.abs((start+.41*Z)%2-1));vv=(row+.16+.68*np.clip((A-a-g)/(b-a-2*g),0,1))*.0922;grid(pts,nn,c,uu,vv)
        else:grid(pts,nn,c,m,k)
        if holes:
            # Cells inside an opening go again.
            mid=[((X[j]+X[j+1])/2,(rows[i]+rows[i+1])/2) for i in range(len(rows)-1) for j in range(w-1)];keep=[]
            for q,(x,z) in enumerate(mid):
                if not any(h[0]<x<h[1] and h[2]<z<h[3] for h in holes):keep+=tri[s+2*q:s+2*q+2]
            del tri[s:];tri.extend(keep)
# --- Metal and small things ------------------------------------------------------------------------------
def screw(p,n,r=.0042,c=STEEL,slot=True):
    """A countersunk head with its slot."""
    p,n=np.asarray(p,float),unit(n);turned(p-n*.001,n,((0,r),(.0016,r*.92),(.0021,r*.6),(.0021,0)),c,PLAIN,8)
    if slot:s=unit(np.cross(n,[.3,.5,.8]));u=np.cross(n,s);quad([p+n*.0013+s*a*r*.85+u*b*r*.13 for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))],shade(c,.25))
def wire(points,r,c,m=PLAIN,steps=6):pipe(points,r,c,m,steps)
def bent(points,n=6,soft=.35):
    """Rounds the corners of a line."""
    p=[np.asarray(q,float) for q in points];out=[p[0]]
    for a,b,c in zip(p,p[1:],p[2:]):
        u=b+(a-b)*min(.5,soft);v=b+(c-b)*min(.5,soft);out+=[u*(1-t)**2+2*b*t*(1-t)+v*t*t for t in np.linspace(0,1,n)]
    return np.array(out+[p[-1]])
def cord(points,r=.0035,c=(.80,.79,.74),n=40,steps=6):
    """A flex that lies the way it wants to: a smooth line through the points."""
    p=np.asarray(points,float);d=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]);t=np.linspace(0,d[-1],n);m=np.gradient(p,d,axis=0);i=np.clip(np.searchsorted(d,t,side='right')-1,0,len(p)-2);h=d[i+1]-d[i];s=((t-d[i])/h)[:,None];h=h[:,None]
    q=(2*s**3-3*s**2+1)*p[i]+(s**3-2*s**2+s)*h*m[i]+(3*s**2-2*s**3)*p[i+1]+(s**3-s**2)*h*m[i+1];pipe(q,r,c,PLAIN,steps);return q
def plug(p,d,c=(.80,.79,.74)):
    """A two-pin plug with the earth contacts at its sides."""
    p,d=np.asarray(p,float),unit(d);turned(p,d,((0,.004),(.006,.009),(.022,.0165),(.036,.0185),(.040,.0185),(.040,0)),c,PLAIN,14);s=unit(np.cross(d,[0,0,1.] if abs(d[2])<.9 else [1.,0,0]))
    for e in (-1,1):rod(p+d*.040+s*e*.0095,p+d*.058+s*e*.0095,.0024,STEEL,METAL,7)
def socket(p,n,c=(.84,.82,.75),two=False):
    p,n=np.asarray(p,float),unit(n);up=np.array([0,0,1.]);s=np.cross(up,n)
    for k in ((-.037,.037) if two else (0,)):
        q=p+s*k;ax=np.abs(s)*.078+np.abs(n)*.012+up*.078;slab(q+n*.006,ax,c,PLAIN,0,.004);turned(q+n*.012,n,((0,.0265),(.003,.0255),(.003,.0215),(-.010,.0205),(-.010,0)),shade(c,.93),PLAIN,20)
        for e in (-1,1):turned(q+n*.0025+s*e*.0095,n,((0,.0028),(.0006,0)),(.03,.03,.03),PLAIN,8)
def printed(P_,rect,tint=(1,1,1),flip=False,turn=False,mirror=False,back=None,lift=.0005):
    """Paper with a tile of the sheet on it. P_ is a grid of points, from the top left row by row. `back` is the colour of its other side."""
    P_=np.asarray(P_,float);h,w=P_.shape[:2];du,dv=np.gradient(P_,axis=1),np.gradient(P_,axis=0);n=np.cross(dv,du);n/=np.maximum(1e-9,np.linalg.norm(n,axis=2,keepdims=True));s,t=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h));x,y,W,H=np.array(rect)/2048
    if mirror:s=1-s
    # Tiles that lie on their side have their top to the left and their left edge at the bottom.
    a,b=(t,1-s) if turn else (s,t);grid(P_,n,tint,uv(SIGN,x+W*a),y+H*b)
    if back is not None:grid(P_-n*lift,-n,back,PLAIN,0)
    return n
def flat(corners,na=2,nb=2):
    """A grid over a flat piece. Its corners run from the top left, clockwise."""
    a,b,d,e=[np.asarray(q,float) for q in corners];s,t=np.meshgrid(np.linspace(0,1,na+1),np.linspace(0,1,nb+1));s,t=s[...,None],t[...,None];return (a*(1-s)+b*s)*(1-t)+(e*(1-s)+d*s)*t
def ring(x,y,z,r,w,c):
    """A stain in the shape of a ring, lying on something level."""
    q=np.linspace(0,2*pi,23);pts=np.array([[(x+(r+e)*cos(t),y+(r+e)*sin(t),z) for t in q] for e in (-w/2,w/2)]);grid(pts,np.broadcast_to([0,0,1.],pts.shape).copy(),c,PLAIN)
def outward(first):
    """Turns the normals of a closed piece built since `first` away from its middle."""
    q=np.array([v[:3] for v in vtx[first:]]);o=q.mean(0)
    for i,p in enumerate(q,first):
        v=vtx[i]
        if np.dot(p-o,v[4:7])<0:vtx[i]=(*v[:4],-v[4],-v[5],-v[6],*v[7:])
def move(first,d):
    d=mesh.R@np.asarray(d,float)
    for i in range(first,len(vtx)):v=vtx[i];vtx[i]=(v[0]+d[0],v[1]+d[1],v[2]+d[2],*v[3:])
def tinted(first,f,only=None):
    """Colours what was built since `first` once more: f gives a factor or a colour and how much of it, by place in the current frame."""
    if len(vtx)==first:return
    q=np.array(vtx[first:]);p=(q[:,:3]-mesh.P)@mesh.R;n=q[:,4:7]@mesh.R;c,t=f(p,n);t=np.broadcast_to(t,len(p))[:,None];kind=np.floor(q[:,3]+.5).astype(int);ok=np.ones(len(p),bool) if only is None else np.isin(kind,only);q[ok,8:11]=(q[:,8:11]*(1-t)+np.asarray(c,float)*t)[ok];vtx[first:]=list(map(tuple,q.tolist()))
