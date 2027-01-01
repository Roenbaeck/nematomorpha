"""What Maj tips out of her tobacco tin, the tin and its lid, and Elin's phone. All of it is looked at from 0.6 to 0.8 m, so nothing here is a plain
shape with a plain colour: edges are rolled or broken, enamel has gone where thumbs have been, and the floats have been against stones.
Each is built in a frame of its own, as README.md describes them."""
import math, random
from math import sin, cos, pi
import numpy as np
import bpy, mesh, places, tangle
from mesh import *
from joinery import unit, mix, turned, bent, triangles
SCREEN,LINE=18,19
TINPLATE=np.array((.545,.545,.520));DULL=np.array((.40,.385,.35));RUSTY=np.array((.34,.185,.105));GREEN=np.array((.060,.205,.150));CREAM=np.array((.830,.765,.590));INK=np.array((.055,.075,.065));RED=np.array((.60,.105,.065))
def lerp(a,b,t):t=np.asarray(t,float)[...,None];return np.asarray(a,float)*(1-t)+np.asarray(b,float)*t
def outline(w,d,r,n=7,along=(16,12)):
    """A rectangle with round corners from above, counter-clockwise, and the way out at each of its points."""
    p=[];c=((w/2-r,d/2-r,0),(-w/2+r,d/2-r,pi/2),(-w/2+r,-d/2+r,pi),(w/2-r,-d/2+r,3*pi/2))
    for i,(x,y,a) in enumerate(c):
        for q in np.linspace(0,pi/2,n):p.append((x+r*cos(a+q),y+r*sin(a+q),cos(a+q),sin(a+q)))
        u,v,b=c[(i+1)%4];q=p[-1];e=(u+r*cos(b),v+r*sin(b));k=along[i%2]
        for f in np.linspace(0,1,k+1)[1:-1]:p.append((q[0]+(e[0]-q[0])*f,q[1]+(e[1]-q[1])*f,cos(b),sin(b)))
    p=np.array(p);return p[:,:2],p[:,2:]
def loft(rim,profile,colour,m=PLAIN,flip=False):
    """A skin round an outline. `profile` runs over (how far in from the outline, height); a kink in it stays a kink."""
    q,o=rim;pts=np.array([np.column_stack([q-o*i,np.full(len(q),z)]) for i,z in profile]);mesh.sheet(pts,colour(pts),m,0,wrap=True,flip=flip)
def plate(rim,inset,z,up,colour,cell=.002,m=PLAIN,shape=None):
    """A flat piece inside an outline: a fine grid whose cells at the edge are drawn in to it. `shape` lifts it here and there."""
    q,o=rim;q=q-o*inset;w,d=q.max(0);r=np.hypot(*(q[0]-[q[0][0]-1e-9,q[0][1]]));nx,ny=int(2*w/cell),int(2*d/cell);X,Y=np.meshgrid(np.linspace(-w,w,nx+1),np.linspace(-d,d,ny+1))
    # Squares become a rounded rectangle: every point is drawn towards the middle by as much as the outline is nearer there.
    from_=np.arctan2(q[:,1],q[:,0]);k=np.argsort(from_);far=np.hypot(q[k,0],q[k,1]);a=np.arctan2(Y,X);R_=np.interp(a,from_[k],far,period=2*pi);box_=np.minimum(w/np.maximum(1e-9,np.abs(np.cos(a))),d/np.maximum(1e-9,np.abs(np.sin(a))));near=np.maximum(np.abs(X)/w,np.abs(Y)/d);f=1-(1-R_/box_)*near**6;X,Y=X*f,Y*f;Z=np.full(X.shape,float(z))
    if shape is not None:Z=Z+shape(X,Y)
    pts=np.stack([X,Y,Z],-1);mesh.sheet(pts,colour(pts),m,0,flip=up<0)
def rusting(X,Y,Z,seed,much=0.):
    """Rust as it comes through tin: pinpricks, some of which have grown together into spots with a dark middle. How much, and how dark."""
    k=.5+.50*fbm(X*42,Y*42,Z*42,seed,3)+.42*fbm(X*330,Y*330,Z*330,seed+1,3)+much;return smooth(.70,.80,k),smooth(.82,1.0,k)
def rusted(c,X,Y,Z,seed,much=0.,colour=(.40,.225,.125)):
    k,deep=rusting(X,Y,Z,seed,much);return lerp(lerp(c,colour,k*.85),(.20,.115,.075),deep*.8)
def score(rng,count,bright,z,wide=(.00016,.00036),long=(.006,.045),lean=None,area=(.050,.034),shape=None):
    """Scratches in tinplate, each a hair of one colour that lies on it. Points of a grid could not follow anything so thin."""
    U=rng.uniform
    for _ in range(count):
        x,y=U(-area[0],area[0]),U(-area[1],area[1]);a=U(0,pi) if lean is None else rng.gauss(*lean);l=U(*long)/2;bow=U(-3,3);w=U(*wide)/2;c=np.asarray(bright(rng));P_=[]
        for f in np.linspace(-1,1,7):
            u=f*l;v=bow*u*u;P_.append((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),w*min(1.,(1-abs(f))*4+.1)))
        q=np.array([[(px-sin(a)*e*h,py+cos(a)*e*h) for e in (-1,1)] for px,py,h in P_])
        if (np.abs(q[...,0])>.0565).any() or (np.abs(q[...,1])>.0405).any() or (np.hypot(q[...,0],q[...,1])>.0635).any():continue
        Z=np.full(q.shape[:2],z)
        if shape is not None:Z=Z+shape(q[...,0],q[...,1])
        grid(np.dstack([q,Z]),np.broadcast_to([0,0,1.],(7,2,3)).copy(),c,PLAIN)
def scratches(X,Y,seed,count,wide=.00055,long=(.01,.05),lean=None):
    """Fine scratches on something flat, from 0 to 1 at each point. They fade at their ends."""
    r=random.Random(seed);t=np.zeros(X.shape)
    for _ in range(count):
        x,y=r.uniform(-.06,.06),r.uniform(-.044,.044);a=r.uniform(0,pi) if lean is None else r.gauss(*lean);l=r.uniform(*long)/2;u=(X-x)*cos(a)+(Y-y)*sin(a);v=-(X-x)*sin(a)+(Y-y)*cos(a)+r.uniform(-4,4)*u*u
        t=np.maximum(t,np.exp(-(v/(wide*r.uniform(.6,1.3)))**2)*np.clip((l-np.abs(u))/(l*.4),0,1)*r.uniform(.35,1.))
    return t
# --- Print ------------------------------------------------------------------------------------------------------
FACES={}
def letters(text,size,face='/System/Library/Fonts/Supplemental/Copperplate.ttc',space=1.):
    """The outlines of a word as flat triangles about its own middle, so that the print stays sharp however near one gets."""
    f=FACES.get(face) or FACES.setdefault(face,bpy.data.fonts.load(face));c=bpy.data.curves.new('t','FONT');c.body=text;c.font=f;c.size=size;c.align_x='CENTER';c.fill_mode='FRONT';c.resolution_u=3;c.space_character=space;o=bpy.data.objects.new('t',c);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();e.calc_loop_triangles();v=np.array([p.co[:2] for p in e.vertices]);t=[list(q.vertices) for q in e.loop_triangles];bpy.data.objects.remove(o)
    v[:,1]-=(v[:,1].max()+v[:,1].min())/2;v[:,0]-=(v[:,0].max()+v[:,0].min())/2;return v,t
def stamp(shape,at,colour,lay):
    """Lays flat triangles on a surface. `lay` gives the place and the way out for (across, up) on it."""
    v,t=shape;base=len(vtx)
    for x,y in v:p,n=lay(x+at[0],y+at[1]);push(p,n,colour,PLAIN,0)
    a,b,c=[np.array(vtx[base+i][:3]) for i in t[0]];n=np.array(vtx[base][4:7]);turn=np.cross(b-a,c-a)@n<0;tri.extend([[base+i for i in (q[::-1] if turn else q)] for q in t])
def ellipse(a,b,n=44,hole=None):
    q=np.linspace(0,2*pi,n,endpoint=False);v=np.column_stack([a*np.cos(q),b*np.sin(q)])
    if hole is None:return np.vstack([[0,0],v]),[[0,1+i,1+(i+1)%n] for i in range(n)]
    w=np.column_stack([(a-hole)*np.cos(q),(b-hole)*np.sin(q)]);return np.vstack([v,w]),[t for i in range(n) for t in ([i,(i+1)%n,n+(i+1)%n],[i,n+(i+1)%n,n+i])]
def gull(size):
    """A herring gull on a post, in as few strokes as the print of a tin can have."""
    body=np.array([(-1.02,.10),(-.60,.16),(-.25,.30),(.10,.42),(.32,.62),(.44,.80),(.58,.86),(.70,.80),(.90,.70),(.72,.66),(.66,.50),(.58,.22),(.36,-.02),(.10,-.12),(-.20,-.10),(-.62,.02)])*size;c=np.array([(0.10,.15)])*size
    v=np.vstack([c,body]);return v,[[0,1+i,1+(i+1)%len(body)] for i in range(len(body))]
def bar(x0,x1,y0,y1):return np.array([(x0,y0),(x1,y0),(x1,y1),(x0,y1)]),[[0,1,2],[0,2,3]]
def worn(X,Y,Z,seed,edge):
    """How far the enamel has gone, 0 to 1. `edge` is how near a place is to an edge of the tin."""
    k=.75*edge+.60*fbm(X*55,Y*55,Z*55+seed,seed,4)+.35*fbm(X*210,Y*210,Z*210,seed+3,2);return smooth(.50,.60,k)
def enamel(c,bare,X,Y,Z,seed):
    """Enamel, and what shows where it has gone: tinplate that has turned dull, and rust round the edge of it."""
    rim=np.clip(1-np.abs(bare-.5)*2,0,1);rust=smooth(.42,.62,.5+.6*fbm(X*90,Y*90,Z*90,seed+7,3));under=lerp(DULL,RUSTY,rust);dirt=1-.10*np.clip(fbm(X*30,Y*30,Z*30,seed+9,3)+.3,0,1);return (np.asarray(c)*dirt[...,None])*(1-bare[...,None])+under*bare[...,None]*(1-.18*rim[...,None])
def tin(rng):
    """0.118 by 0.086 by 0.026, without its lid. Outside dark green enamel with a cream band, inside bare tinplate that has gone grey, sand in its corners."""
    rim=outline(.118,.086,.016,9,(30,20));H=.026
    def outside(p):
        X,Y,Z=p[...,0],p[...,1],p[...,2];corner=smooth(.066,.071,np.hypot(X,Y));near=np.maximum(np.exp(-Z/.0011),np.exp(-np.maximum(0,.0212-Z)/.0010));band=(np.abs(Z-.0118)<.0062);line=(np.abs(np.abs(Z-.0118)-.0072)<.0005);c=np.where(band[...,None],CREAM,GREEN);c=np.where(line[...,None],CREAM*.94,c);bare=worn(X,Y,Z,3,np.maximum(near*.95,corner*.55));c=enamel(c,bare,X,Y,Z,3)
        # The neck the lid slides over never had any paint.
        neck=smooth(.0214,.0216,Z)[...,None];return c*(1-neck)+(TINPLATE*(.95+.12*fbm(X*60,Y*60,Z*400,5))[...,None])*neck
    loft(rim,[(.0030,.0),(.0012,.0001),(.0004,.0005),(.0,.0013),*[(0,z) for z in (.0020,.0040,.00435,.0046,.0052,.0057,.0090,.0125,.0160,.0179,.0185,.0190,.0194,.0200)],(0,.0210),(.0004,.0214),(.0011,.0216),(.0012,.0222),(.0012,H-.0012),(.0010,H-.0006),(.0013,H-.0001),(.0018,H),(.0023,H-.0002),(.0025,H-.0007)],outside)
    def within(p):
        X,Y,Z=p[...,0],p[...,1],p[...,2];s=.5+.5*fbm(X*40,Y*40,Z*90,11,4);c=lerp(TINPLATE*.95,TINPLATE*.72,s);return rusted(c,X,Y,Z,12,.17*np.exp(-Z/.0025)-.03)
    loft(rim,[(.0025,H-.0007),(.0021,H-.0016),*[(.0021,z) for z in np.linspace(H-.003,.0040,9)],(.0024,.0022),(.0034,.0012),(.0050,.0010)],within)
    def bottom(p):
        X,Y,Z=p[...,0],p[...,1],p[...,2];c=within(p);far=np.maximum(smooth(.022,.054,np.abs(X)),smooth(.010,.040,np.abs(Y)));sand=smooth(.62,.80,.36+.40*fbm(X*36,Y*36,1.,21,3)+.40*fbm(X*300,Y*300,1.,25,2)+.42*far);grit=noise(X*1400,Y*1400,0,22);return lerp(c,np.array((.44,.36,.255)),sand*(.55+.45*grit))
    plate(rim,.0050,.0010,1,bottom,.0011);score(random.Random(24),110,lambda g:TINPLATE*g.uniform(1.05,1.32),.0010+.00012,area=(.046,.030));plate(rim,.0030,.0,-1,lambda p:lerp(DULL,RUSTY,smooth(.4,.6,.5+.6*fbm(p[...,0]*40,p[...,1]*40,2.,31,3))),.006)
    # The name on both long sides, the weight on the short ones.
    for s in (-1,1):
        lay=lambda x,y,s=s:((-s*x,s*(.0430+.00016),.0118+y),(0,s,0));stamp(letters('GRÅTRUT',.0104,space=1.14),(0,0),INK,lay)
        for e in (-1,1):stamp(bar(-.0055,.0055,-.0004,.0004),(e*.0360,0),RED,lay)
        lay=lambda x,y,s=s:((s*(.0590+.00016),s*x,.0118+y),(s,0,0));stamp(letters('50 GRAM',.0062,space=1.08),(0,0),INK,lay)
def lid(rng):
    """On its back. What is seen first is the inside: tinplate, bright where things have rubbed against it, a raised field in the middle. The name
    is on the outside, which one sees when it is lifted."""
    rim=outline(.120,.088,.017,9,(30,20));H=.009;o=.0004
    def outside(p):
        X,Y,Z=p[...,0],p[...,1],p[...,2];corner=smooth(.066,.072,np.hypot(X,Y));near=np.maximum(np.exp(-(Z-o)/.0010)*.95,np.exp(-np.maximum(0,H-.0011-Z)/.0008));bare=worn(X,Y,Z,41,np.maximum(near,.5*corner));return enamel(np.broadcast_to(GREEN,p.shape),bare,X,Y,Z,41)
    loft(rim,[(.0030,o),(.0012,o+.0001),(.0004,o+.0005),(0,o+.0013),*[(0,z) for z in (.0028,.0042,.0056,.0070)],(0,H-.0014),(-.0005,H-.0011),(-.0007,H-.0006),(-.0004,H-.0001),(.0002,H),(.0007,H-.0003)],outside)
    def face(p):
        X,Y=p[...,0],p[...,1];e=(X/.0465)**2+(Y/.0300)**2;c=np.where((e<1)[...,None],CREAM,GREEN);edge=np.maximum(smooth(.050,.0575,np.abs(X)),smooth(.034,.0415,np.abs(Y)))*.62;bare=worn(X,Y,0*X,43,edge);c=enamel(c,bare,X,Y,0*X,43);k=scratches(X,Y,44,46,.0005);return lerp(c,DULL*1.15,.6*k)
    plate(rim,.0030,o,-1,face,.0013)
    def inner(p):
        X,Y,Z=p[...,0],p[...,1],p[...,2];s=.5+.5*fbm(X*34,Y*34,Z*60,51,4);c=lerp(TINPLATE*1.10,TINPLATE*.86,s);edge=np.maximum(np.abs(X)/.0585,np.abs(Y)/.0425);return rusted(c,X,Y,Z,52,.16*smooth(.86,.99,edge)-.05)
    loft(rim,[(.0007,H-.0003),(.0009,H-.0009),(.0008,.0066),(.0008,.0050),(.0008,.0034),(.0011,.0020),(.0020,.0012),(.0036,.0009)],inner)
    # The field in the middle stands up by half a millimetre with a soft step round it.
    def raised(X,Y):q=np.maximum(np.abs(X)/.0480,np.abs(Y)/.0320);r=(np.abs(X/.0480)**5+np.abs(Y/.0320)**5)**.2;return -.00045*smooth(.94,1.03,r)*0+.00045*(1-smooth(.95,1.04,r))
    def floor(p):
        X,Y=p[...,0],p[...,1];c=inner(p);r=(np.abs(X/.0480)**5+np.abs(Y/.0320)**5)**.2;rub=smooth(.45,.7,.5+.6*fbm(X*22,Y*60,0,57,3));c=lerp(c,c*1.10,rub);return c*(1-.17*np.exp(-((r-1.05)/.035)**2)+.10*np.exp(-((r-.94)/.03)**2))[...,None]
    plate(rim,.0036,.0009,1,floor,.0010,shape=raised);r=random.Random(54);score(r,190,lambda g:TINPLATE*g.uniform(1.18,1.42),.0009+.00010,shape=raised);score(r,60,lambda g:TINPLATE*g.uniform(1.15,1.30),.0009+.00014,(.0002,.0005),(.02,.07),(.30,.35),shape=raised);score(r,70,lambda g:TINPLATE*g.uniform(.58,.76),.0009+.00012,(.0002,.0004),(.004,.030),shape=raised)
    lay=lambda x,y:((-x,y,o-.00016),(0,0,-1.));stamp(ellipse(.0480,.0315,60,.0008),(0,0),CREAM*.95,lay);stamp(ellipse(.0440,.0275,60,.0005),(0,0),GREEN,lay);stamp(gull(.0088),(0,.0095),INK,lay);stamp(bar(-.0024,.0022,-.0050,.0002),(.0016,.0066),INK*2.2,lay)
    stamp(letters('GRÅTRUT',.0130,space=1.10),(0,-.0038),RED,lay);stamp(letters('FINSKUREN PIPTOBAK',.0043,space=1.12),(0,-.0140),INK,lay);stamp(letters('50 GRAM',.0034,space=1.12),(0,-.0195),INK,lay);line(rng)
# --- The line --------------------------------------------------------------------------------------------------
def course():
    """The way the clear line runs across the lid, from its far side to its near one. Nylon is stiff: it stands in a low bow from rim to rim, touches
    the floor in the middle only, and bends a little this way and that. Its ends hang out over the edge."""
    s=np.linspace(-1,1,241);y=.0445*s;bend=.0031*np.sin(1.35*pi*s+.4)+.0009*np.sin(3.1*pi*s+1.);z=.00165+(.0092-.00165)*np.abs(s)**2.5;mid=np.column_stack([-.0045+bend,y,z]);out_=[]
    for e in (0,-1):
        p=mid[e];d=unit(mid[e]-mid[1 if e==0 else -2]);way=np.array([d[0]*1.6,d[1],0.]);way/=np.linalg.norm(way);t=np.linspace(0,1,26)[1:];out_.append(np.array([p+way*(.017*q+.003*q*q)*np.array([1.,1.,0])+[(.004 if e else -.003)*q*q,0,.0085*(.25*q-1.12*q*q)] for q in t]))
    return np.vstack([out_[0][::-1],mid,out_[1]]),len(out_[0]),len(mid)
def line(rng):
    """A tube 0.45 mm thick. Where others have a colour it carries the way it runs, as 0.5 + 0.5 t in the frame of the lid. The shader shows it only
    while the lid is tilted between 17 and 48 degrees, fully from 25 to 38, and brightest where the way it runs stands across the light."""
    p,n,m=course();r=.000225;dark=np.array([1.,0,0]);k=n+158;a=np.linspace(0,2*pi,40);d=unit(p[k+1]-p[k-1]);u=unit(np.cross([0,0,1.],d));w=np.cross(d,u);w=w*np.sign(w[2])
    # An overhand knot, pulled nearly tight.
    knot=[p[k]+w*.0007+d*(.0011*np.sin(q)+.0003*np.sin(2*q))+u*.0010*np.cos(q)+w*.00055*np.sin(2*q+.6) for q in a]
    first=len(vtx);mesh.pipe(p,r,(0,0,0),LINE,7);t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];t[n:n+m]=glance(t[n:n+m]);t[:n]=dark;t[n+m:]=dark;paintline(first,np.repeat(t,7,0))
    first=len(vtx);mesh.pipe(knot,r,(0,0,0),LINE,6);paintline(first,np.repeat(dark[None],len(vtx)-first,0))
def glance(t):
    """The way it runs, drawn together a little, so that at 31.5 degrees the middle of it stands across the light, further up the part at the near rim
    and before that the one at the far rim. The numbers belong to GLINT in Lake.metal and to the eye of the player at the counter."""
    b=t[:,0]*.45;c=np.sqrt(1-b*b);lean=np.degrees(np.arctan2(t[:,2],t[:,1]))-np.degrees(np.arcsin(np.clip(.729*b,-.9,.9)));lean=12.*np.tanh(lean*.62/12.);f=np.radians(lean+AIM)+np.arcsin(.729*b);return np.column_stack([b,c*np.cos(f),c*np.sin(f)])
AIM=-1.5
def paintline(first,t):
    for i,d in enumerate(t,first):v=vtx[i];vtx[i]=(*v[:8],*(.5+.5*d),v[11])
# --- Floats ----------------------------------------------------------------------------------------------------
def body(profile,colour,rng,dents=0,deep=.0005,big=.0022,nu=60,nv=44,rough=0.,seed=1,m=PLAIN):
    """Off the lathe along x, then knocked about. profile gives (x, radius); colour(x, angle, how deep it is dented)."""
    q=np.array(profile,float);l=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(q,axis=0).T))]);t=np.unique(np.concatenate([np.linspace(0,l[-1],nu),l]));x,r=np.interp(t,l,q[:,0]),np.interp(t,l,q[:,1]);a=np.linspace(0,2*pi,nv,endpoint=False);X,A=np.meshgrid(x,a,indexing='ij');R_=np.repeat(r[:,None],nv,1);D=np.zeros(X.shape)
    for _ in range(dents):
        i=rng.randrange(len(x));c=np.array([x[i],r[i]*cos(b:=rng.uniform(0,2*pi)),r[i]*sin(b)]);w=rng.uniform(.4,1.)*big;s=rng.uniform(.5,2.2);h=np.sqrt(((X-c[0])/s)**2+(R_*np.cos(A)-c[1])**2+(R_*np.sin(A)-c[2])**2);D=np.maximum(D,smooth(1.,.45,h/w)*rng.uniform(.3,1.))
    if rough:R_=R_*(1+rough*fbm(X*300,np.cos(A)*3,np.sin(A)*3,seed,3))
    R_=np.maximum(1e-5,R_-deep*D);pts=np.stack([X,R_*np.cos(A),R_*np.sin(A)],-1);first=len(vtx);mesh.sheet(pts,colour(X,A,D),m,0,wrap=True);q=np.array([v[:7] for v in vtx[first:first+pts.shape[0]*nv]]);c=q[:,:3]-[(q[:,0].min()+q[:,0].max())/2,0,0]
    if (np.einsum('ij,ij->i',c,q[:,4:7])).sum()<0:
        for i in range(first,len(vtx)):v=vtx[i];vtx[i]=(*v[:4],-v[4],-v[5],-v[6],*v[7:])
def rest(first,tilt=0.,roll=0.):
    """Turns what lies along x about itself, tips it, and puts its lowest point on the ground."""
    transform(0,0,0);mesh.spin(first,(0,0,0),(1,0,0),roll);mesh.spin(first,(0,0,0),(0,1,0),tilt);low=min(v[2] for v in vtx[first:])
    for i in range(first,len(vtx)):v=vtx[i];vtx[i]=(v[0],v[1],v[2]-low,*v[3:])
def round_(a,b,n,p=2.):
    """Half an oval from its tip at x a to its thickest at x 0, radius b."""
    return [(a*cos(q)**(2/p),b*sin(q)**(2/p)) for q in np.linspace(0,pi/2,n)]
def float1(rng):
    """Red above, white below, with the seam of its two halves. A clip of wire at one end, a red button at the other. Scraped down to paler plastic."""
    first=len(vtx);R_=.0108;red=np.array((.66,.085,.060));white=np.array((.86,.845,.79))
    def c(X,A,D):
        s=fbm(X*260,np.cos(A)*4,np.sin(A)*4,61,4);q=np.where((X>0)[...,None],red,white)*(1+.05*s)[...,None];q=lerp(q,np.where((X>0)[...,None],(.74,.36,.30),(.70,.67,.58)),np.clip(D*1.1,0,.85));grime=np.exp(-(X/.0007)**2)*.55+.16*smooth(.05,.4,s)*(X<0)+.35*np.exp(-((np.abs(X)-.0140)/.0012)**2);return lerp(q,(.20,.17,.12),np.clip(grime,0,.8))
    half=round_(-.0145,R_,15,2.15);prof=[*half[:-1],(-.0004,R_),(-.0002,R_-.0003),(.0002,R_-.0003),(.0004,R_),*[(-x,r) for x,r in half[::-1][1:]]];body(prof,c,rng,46,.00038,.0021,74,60)
    body([(.0138,0),(.0138,.0034),(.0150,.0037),(.0185,.0036),(.0194,.0030),(.0196,.0)],lambda X,A,D:lerp(red*.92,(.72,.34,.28),np.clip(D+.5*np.exp(-((X-.0190)/.0006)**2),0,.8)),rng,8,.0003,.0014,22,26);body([(-.0138,0),(-.0138,.0030),(-.0165,.0028),(-.0182,.0020),(-.0184,0)],lambda X,A,D:np.broadcast_to(white*.90,(*X.shape,3))*(1-.2*D)[...,None],rng,4,.0002,.001,16,22)
    # The clip: a hook of brass wire that has turned brown.
    w=(.33,.25,.13);mesh.pipe(bent([(-.0180,.0006,0),(-.0215,.0006,0),(-.0240,.0016,.0002),(-.0236,.0032,.0004),(-.0212,.0031,.0004),(-.0202,.0018,.0003)],6,.45),.00038,w,PLAIN,7);mesh.pipe(bent([(.0194,-.0006,0),(.0208,-.0010,0),(.0211,.0004,0),(.0205,.0013,0),(.0194,.0010,0)],5,.45),.00036,w,PLAIN,7)
    rest(first,.10,.9)
def cork(X,Y,Z,seed,c=(.60,.415,.250)):
    """Light and dark grains and the long dark pores of cork."""
    s=noise(X*950,Y*950,Z*950,seed);g=noise(X*420,Y*420,Z*420,seed+1);p=smooth(.70,.80,noise(X*170,Y*520,Z*520,seed+2));q=lerp(np.array(c)*.80,np.array(c)*1.14,.5*s+.5*g);return lerp(q,(.20,.115,.060),.80*p)
def float2(rng):
    """Cork, turned to a slim spindle, varnish gone from its belly, the thin end dipped in orange and white. A quill through it with an eye of wire."""
    first=len(vtx);R_=.0088;orange=np.array((.80,.235,.045));white=np.array((.85,.83,.76))
    def c(X,A,D):
        Y,Z=np.cos(A)*.0088,np.sin(A)*.0088;q=cork(X,Y,Z,71);wet=smooth(-.012,.010,X+.004*fbm(X*90,Y*300,Z*300,73));q=q*(np.array((.90,.80,.66))*wet[...,None]+(1-wet[...,None])*1.04);e=.0006*fbm(X*0+1,np.cos(A)*3,np.sin(A)*3,74);a_=smooth(-.0004,.0,X-.0135+e);b=smooth(-.0004,.0,X-.0100+e)*(1-a_);chip=smooth(.40,.48,.5*D+.5+.6*fbm(X*230,Y*230,Z*230,75,3)-.5+.14);k=np.maximum(a_,b)*(1-smooth(.55,.7,D+.45*fbm(X*300,Y*300,Z*300,76,3)));q=lerp(q,np.where((a_>.5)[...,None],orange,white)*(.95+.10*fbm(X*120,Y*120,Z*120,77))[...,None],k);q=lerp(q,np.array((.055,.052,.05)),.9*np.exp(-((X-.0100+e)/.00045)**2)*k);return lerp(q,np.array((.68,.50,.32)),np.clip(D,0,1)*(1-k)*.5)
    prof=[(-.0265,.0),(-.0265,.0024),(-.0255,.0032),(-.0225,.0047),(-.0170,.0068),(-.0110,.0082),(-.0050,.0088),(.0005,.0085),(.0060,.0074),(.0110,.0060),(.0160,.0046),(.0200,.0036),(.0222,.0028),(.0228,.0018),(.0228,0)];body(prof,c,rng,34,.0006,.0023,92,52,.012,78)
    mesh.pipe([(-.0350,.0002,.0),(-.0265,0,0)],.0011,(.70,.62,.42),PLAIN,9);mesh.pipe([(.0225,0,0),(.0290,.0001,.0001),(.0342,.0004,0)],.0010,(.74,.22,.05),PLAIN,9);ball((.0344,.0004,0),(.0012,.00105,.00105),(.80,.26,.06),PLAIN,9,6);mesh.pipe([(-.0318+.0004*q,.0012*cos(q*2*pi),.0012*sin(q*2*pi)) for q in np.linspace(0,5,60)],.00022,(.30,.23,.13),PLAIN,5);a=np.linspace(0,2*pi,16);mesh.pipe([(-.0322+.0012*cos(q),.0026+.0013*sin(q),.0) for q in a],.00026,(.30,.23,.13),PLAIN,5)
    rest(first,-.035,2.1)
def float3(rng):
    """An orange ball no bigger than a cherry, on a stick that has been chewed at one end."""
    first=len(vtx);R_=.0084;orange=np.array((.84,.285,.050))
    def c(X,A,D):s=fbm(X*200,np.cos(A)*3,np.sin(A)*3,81,4);q=orange*(1+.07*s)[...,None];q=lerp(q,(.88,.60,.38),np.clip(D*1.1,0,.9));q=lerp(q,(.30,.17,.08),np.clip(.75*np.exp(-((np.abs(X)-.0081)/.0007)**2)+.22*smooth(.15,.45,s),0,.8));return lerp(q,(.86,.83,.74),.85*np.exp(-(X/.0009)**4)*(1-np.clip(D*2,0,1)))
    half=round_(-R_,R_,16);body([*half,*[(-x,r) for x,r in half[::-1][1:]]],c,rng,30,.00042,.0020,56,56)
    wood=lambda X,A,D:lerp(np.array((.62,.45,.25)),(.38,.25,.13),smooth(.35,.7,noise(X*260,np.cos(A)*5,np.sin(A)*5,83)))*(1-.3*np.clip(D,0,1))[...,None]
    body([(-.0140,0),(-.0140,.0011),(-.0137,.0014),(.0,.0015),(.0131,.0014),(.0138,.0010),(.0139,0)],wood,rng,26,.00035,.0011,60,18,.05,84);rest(first,.16,.4)
# --- The cord --------------------------------------------------------------------------------------------------
def cord(rng):
    """Thin green nylon rope of three strands. tangle.py has let it fall. Its ends have been melted with a lighter."""
    S=places.SPOTS;o=S['cord']
    def capsule(n,L,r):x,y,a=S[n][:3];h=L/2-r;return ((x-o[0]-cos(a)*h,y-o[1]-sin(a)*h,r+places.TRAY),(x-o[0]+cos(a)*h,y-o[1]+sin(a)*h,r+places.TRAY),r)
    l=S['lid'];p,told=tangle.settle([capsule('float1',.045,.0108),capsule('float2',.070,.0088),capsule('float3',.018,.0085)],((l[0]-o[0],l[1]-o[1]),l[2],.060,.044,.0093),0.,places.TRAY);print('   cord',told)
    d=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]);t=np.arange(0,d[-1],.0017);q=np.column_stack([np.interp(t,d,p[:,k]) for k in range(3)])
    for _ in range(2):q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4
    T=np.gradient(q,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];u=np.cross(T[0],[.3,.2,1.]);side=[]
    for a in T:u=u-a*(a@u);u=u/np.linalg.norm(u);side.append(u)
    side=np.array(side);up=np.cross(T,side);c=np.array((.085,.300,.165));s=len(q)
    # Paler where it has lain in the sun, brown where it has lain in the lake.
    pale=smooth(.40,.72,noise(t*17,3.,0,91))[:,None];dirt=smooth(.55,.80,noise(t*31,8.,0,92))[:,None];tone=c*(1-pale*.45)+np.array((.30,.46,.33))*pale*.45;tone=tone*(1-dirt*.45)+np.array((.17,.17,.10))*dirt*.45
    for k in range(3):
        a=2*pi*(t/.0092+k/3);line_=q+.00078*(side*np.cos(a)[:,None]+up*np.sin(a)[:,None]);first=len(vtx);mesh.pipe(line_,.00088,(0,0,0),PLAIN,6);f=(.90,1.,1.10)[k]
        for i in range(s):
            for j in range(6):v=vtx[first+i*6+j];vtx[first+i*6+j]=(*v[:8],*(tone[i]*f),0.)
    # Three knots that nobody will get out again.
    for at in (.21,.52,.83):
        i=int(at*s);g=np.linspace(0,1,34);first=len(vtx);a=np.linspace(0,2*pi*1.7,34);j=np.clip(i+((g-.5)*5).round().astype(int),0,s-1);m=(q[i]+(g[:,None]-.5)*T[i]*.0056)+(side[i]*np.cos(a)[:,None]+up[i]*np.sin(a)[:,None])*(.0029*np.sin(np.clip(g*1.1,0,1)*pi)[:,None]**.35+.0002);mesh.pipe(m,.00150,tuple(tone[i]*1.02),PLAIN,8)
    for e,way in ((0,-1),(-1,1)):ball(q[e]+T[e]*way*.0004,(.0021,.0021,.0021),(.070,.135,.070),PLAIN,10,7)
# --- Metal ------------------------------------------------------------------------------------------------------
def eye(p,r,w,c,axis=(0,0,1),n=14):
    p=np.asarray(p,float);a=unit(axis);s=unit(np.cross(a,[.31,.52,.81]));u=np.cross(a,s);mesh.pipe([p+(s*cos(q)+u*sin(q))*r for q in np.linspace(0,2*pi,n)],w,c,PLAIN,6)
def rusty(n,seed):
    s=noise(np.arange(n)*.45,seed,0,95);return [tuple(lerp((.30,.165,.090),(.17,.115,.080),k)) for k in s]
def hook(points,r,seed,point=.005):
    """A fishing hook: wire that thins to a point, with a barb cut up from it."""
    p=bent(points,7,.5);c=rusty(len(p),seed);base=len(vtx);mesh.pipe(p,r,(0,0,0),PLAIN,7);l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))])
    for i in range(len(p)):
        f=min(1.,.12+(l[-1]-l[i])/point)
        for j in range(7):v=vtx[base+i*7+j];o=np.array(v[:3])-p[i];vtx[base+i*7+j]=(*(p[i]+o*f),*v[3:8],*c[i],0.)
    d=unit(p[-1]-p[-3]);i=int(np.argmin(np.abs(l-(l[-1]-point*.75))));b=p[i];w=unit(p[len(p)//2]-b);w=unit(w-d*(w@d));rod(b,b-d*point*.40+w*point*.28,r*.55,c[i],PLAIN,5,r*.08)
def spoon(rng):
    """A small spoon of brass, beaten by hand and gone brown, the red paint half off. A treble hook that has rusted into its ring."""
    first=len(vtx);n,k=46,18;t=np.linspace(0,1,n);x=.0085+t*-.0330;w=.0062*np.sin(pi*np.clip(t*.93+.045,0,1)**.80)**.72;sag=-.0030*np.sin(pi*t)+.0012*np.sin(2*pi*t);v=np.linspace(-1,1,k)
    for s in (1,-1):
        X=np.repeat(x[:,None],k,1);Y=w[:,None]*v[None];Z=sag[:,None]+.0024*(v[None]**2)*(w[:,None]/.0062)-(.0004 if s<0 else -.0004)*(1-.8*np.abs(v[None])**6);beat=noise(X*620,Y*620,0,101);Z=Z+.00016*beat*(1-np.abs(v[None])**4)
        brown=smooth(.40,.66,.5+.6*fbm(X*150,Y*150,s,102,4));c=lerp((.62,.47,.21),(.27,.195,.105),brown*.85);c=c*(1+.12*(beat-.5))[...,None];paint_=smooth(.0004,-.0004,X+.0128-.10*Y)*(1-smooth(.46,.58,.5+.62*fbm(X*260,Y*260,s,103,3)));c=lerp(c,(.60,.095,.055),paint_) if s>0 else c;c=lerp(c,(.70,.56,.30),.5*np.abs(v[None])**10*np.ones(X.shape));mesh.sheet(np.stack([X,Y,Z],-1),c,PLAIN,0,flip=s<0)
    f=lambda q:np.array([np.interp(-q,-x,x),0,np.interp(-q,-x,sag)]);a,b=f(.0066),f(-.0226);eye(a+[.0021,0,.0002],.0024,.00034,(.40,.36,.28),(0.12,1,.1));eye(b+[-.0021,0,.0004],.0024,.00036,(.27,.18,.11),(.1,1,-.1))
    # A barrel swivel in front, the treble behind.
    barrel(a+[.0068,.0006,-.0004],.25);o=b+[-.0046,.0003,.0];d=unit([-1,.10,-.02]);eye(o,.0010,.00036,(.24,.15,.09),(0,.2,1));s_=unit(np.cross(d,[0,0,1.]));u_=np.cross(s_,d)
    for i in range(3):q=2*pi*i/3+.5;w_=s_*cos(q)+u_*sin(q);h=o+d*.0010;hook([h+w_*.0002,h+d*.0070+w_*.0003,h+d*.0098+w_*.0020,h+d*.0090+w_*.0044,h+d*.0056+w_*.0046],.00042,110+i,.0030)
    transform(0,0,0);low=min(v[2] for v in vtx[first:])
    for i in range(first,len(vtx)):v=vtx[i];vtx[i]=(v[0]+.007,v[1],v[2]-low,*v[3:])
def barrel(p,a,c=(.42,.34,.20),z=1.):
    """A swivel: a little barrel between two eyes that turn in it."""
    p=np.asarray(p,float);d=np.array([cos(a),sin(a),0]);turned(p-d*.0024,d,((0,0),(0,.0008),(.0006,.0013),(.0016,.0016),(.0032,.0016),(.0042,.0013),(.0048,.0008),(.0048,0)),c,PLAIN,12)
    for s in (-1,1):q=p+d*s*.0024;rod(q,q+d*s*.0010,.0004,shade(c,.8),PLAIN,6);eye(q+d*s*.0023,.0013,.00036,shade(c,.86),(-sin(a)*.3,cos(a)*.3,1))
def swivels(rng):
    """A bit of cork with two hooks stuck in it side by side, three split shot, a pear-shaped sinker and three swivels, as they have come to lie."""
    U=rng.uniform;w,d,h=.036,.021,.0078;o=np.array([-.004,-.006,0.])
    # The cork has been broken off something: a block with uneven faces.
    N,M=120,50;a=np.linspace(0,2*pi,N,endpoint=False);b=np.linspace(-pi/2,pi/2,M);B,A=np.meshgrid(b,a,indexing='ij');f=lambda q,k:np.sign(q)*np.abs(q)**(2/k);X=w/2*f(np.cos(B),9)*f(np.cos(A),8);Y=d/2*f(np.cos(B),9)*f(np.sin(A),8);Z=h/2+h/2*f(np.sin(B),9);e=1+.07*fbm(X*120,Y*120,Z*120,121,3)+.012*noise(X*900,Y*900,Z*900,124);X,Y=X*e,Y*e;top=smooth(h*.6,h,Z);pit=smooth(.62,.78,noise(X*330,Y*330,0,122));Z=np.maximum(0,Z-top*(.0008*pit+.0007*noise(X*90,Y*90,0,125)));pts=np.stack([X,Y,Z],-1)+o;mesh.sheet(pts,cork(X,Y,Z,123,(.60,.42,.255))*((.82+.18*top)*(1-.38*pit*top))[...,None],PLAIN,0,wrap=True)
    for k,(x,lean) in enumerate(((-.0085,.10),(.0030,-.16))):
        q=o+[x,.0025,h-.0008];s=np.array([sin(lean),cos(lean),0]);u=np.array([cos(lean),-sin(lean),0]);z=np.array([0,0,1.]);hook([q-s*.0120+z*.0016,q-s*.0040+z*.0018,q+s*.0020+z*.0026,q+s*.0046+z*.0022,q+s*.0044-z*.0002,q+s*.0032-z*.0016],.00050,130+k,.0030);eye(q-s*.0131+z*.0016,.0012,.00042,(.24,.15,.09),u*.2+z)
    for x,y,r in ((.0185,.0050,.0036),(.0225,-.0035,.0030),(.0150,.0125,.0033)):
        first=len(vtx);n_=20;ball((x,y,r*.96),(r,r,r*.97),(.33,.335,.34),PLAIN,n_,13);a=U(0,pi)
        # The slit in the shot, bitten shut by somebody's teeth.
        for i in range(first,len(vtx)):v=vtx[i];q=np.array(v[:3])-[x,y,r*.96];g=abs(q[0]*sin(a)-q[1]*cos(a));k=.42 if g<r*.13 and q[2]>0 else .88+.24*float(noise(q[0]*900,q[1]*900,q[2]*900,141));vtx[i]=(*v[:8],*(np.array(v[8:11])*k),0.)
    turned((-.0195,.0100,.0033),unit([.90,.42,.0]),((-.0060,0),(-.0056,.0016),(-.0040,.0028),(-.0010,.0033),(.0022,.0026),(.0050,.0014),(.0066,.0010),(.0066,0)),(.30,.305,.31),PLAIN,20);q=np.array((-.0195,.0100,.0033))+unit([.90,.42,0])*.0076;eye(q,.0012,.00036,(.42,.34,.20),(.1,.2,1))
    for x,y,a in ((-.0030,.0125,.5),(.0075,.0100,-.35),(-.0265,-.0040,1.3)):barrel((x,y,.0017),a)
# --- The phone --------------------------------------------------------------------------------------------------
def phone(rng):
    """Elin's phone on its back: a dark case with a lip round the glass, scuffed at its corners, a speaker slit and a camera above the screen."""
    W,L,T=.0715,.147,.008;rim=outline(W,L,.0105,10,(8,20));dark=np.array((.045,.052,.058))
    def case(p):X,Y,Z=p[...,0],p[...,1],p[...,2];corner=smooth(.0765,.0800,np.hypot(X,Y));s=fbm(X*120,Y*120,Z*200,151,4);k=np.clip(.55*corner*smooth(-.1,.4,s)+.30*np.exp(-((Z-T)/.0006)**2)*smooth(-.1,.3,s),0,.7);return lerp(dark*(1+.10*s)[...,None],(.17,.18,.185),k)
    loft(rim,[(.0045,.0),(.0024,.0002),(.0011,.0009),(.0003,.0020),(0,.0033),(0,.0050),(.0002,.0063),(.0007,.0073),(.0012,.0078),(.0017,T),(.0022,.00795),(.0025,.0076),(.0026,.0072)],case);plate(rim,.0045,.0,-1,lambda p:np.broadcast_to(dark,p.shape),.01)
    # The glass, black round the picture. The picture is a face of its own just above it.
    glass=lambda p:np.broadcast_to(np.array((.020,.021,.024)),p.shape);z=.0074;plate(rim,.0026,z,1,glass,.006);w,h=.0655/2,.1164/2;q=np.array([[(x,y,z+.00012) for x in np.linspace(-w,w,5)] for y in np.linspace(h,-h,9)]);u,v=np.meshgrid(np.linspace(0,1,5),np.linspace(0,1,9));grid(q,np.broadcast_to([0,0,1.],q.shape).copy(),(1,1,1),uv(SCREEN,u),v)
    a=np.linspace(-pi/2,pi/2,9);slot=np.array([*[(.0055+.0007*cos(q),.0007*sin(q)) for q in a],*[(-.0055-.0007*cos(q),-.0007*sin(q)) for q in a]]);lay=lambda x,y:((x,y+.0655,z+.00012),(0,0,1.));stamp((np.vstack([[0,0],slot]),[[0,1+i,1+(i+1)%len(slot)] for i in range(len(slot))]),(0,0),(.085,.088,.092),lay);stamp(ellipse(.0014,.0014,18),(-.0125,0),(.050,.056,.075),lay);stamp(ellipse(.0006,.0006,12),(-.0125,0),(.012,.014,.022),lambda x,y:((x,y+.0655,z+.0002),(0,0,1.)))
    # Buttons under the rubber: sound on the left, power on the right.
    for x,y,l in ((-1,.034,.010),(-1,.021,.010),(1,.028,.011)):pts=np.array([[(x*(W/2+.0005*cos(q)*min(1.,6*(1-abs(f)))-.0001),y+f*l/2,.0042+.0013*sin(q)) for f in np.linspace(-1,1,9)] for q in np.linspace(-pi/2,pi/2,7)]);mesh.sheet(pts,dark*1.25,PLAIN,0,flip=x<0)
    slab_=[(-.0045,.0045)]
    for a_,b_ in slab_:q=[(a_,-L/2-.0001,.0030),(b_,-L/2-.0001,.0030),(b_,-L/2-.0001,.0054),(a_,-L/2-.0001,.0054)];quad(q,(.012,.012,.013))
