"""What is left in the shop: half of it on the shelves, half of it in boxes. Room for thirty years, seen from half a metre.

The labels on tins and packets are those that signs.swift paints. Nothing here has the name of anything one can buy."""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh
from mesh import *
from joinery import *
from shore import place
from room import X0,X1,Y0,Y1,FLOOR,TOP,SHELVES,ABOVE,GHOST
LABEL=lambda i,j:(640+i*128+1,1216+j*144+1,126,142)
def label(p,r,h,rect,tint=(1,1,1),steps=22,a=0.,z0=0.,z1=1.):
    """A printed band round something upright. The tile goes round twice, so that every tin shows a front."""
    x,y,z=p;R_=np.array(rect)/2048;m=steps//2;s=np.linspace(0,1,m+1)
    for half in (0,pi):q=a+half+pi*s;pts=np.array([[(x+r*cos(t),y+r*sin(t),z+h*e) for t in q] for e in (z1,z0)]);n=np.array([[(cos(t),sin(t),0) for t in q]]*2);grid(pts,n,tint,uv(SIGN,R_[0]+R_[2]*s)[None]*np.ones((2,1)),(R_[1]+R_[3]*np.array([0,1.]))[:,None]*np.ones((1,m+1)))
def can(rng,x,y,z,r=.037,h=.108,rect=None,tint=(1,1,1),rust=.3):
    """A tin with its two seams, a pressed lid and a label. The label has slipped a little round every one."""
    metal=mix((.62,.62,.60),RUST,rust*rng.random());turned((x,y,z),(0,0,1),((0,r*.9),(0,r+.0012),(.0022,r+.0016),(.0045,r),(h-.0045,r),(h-.0022,r+.0016),(h,r+.0012),(h,r-.0015),(h-.0035,r-.002),(h-.0035,r*.72),(h-.0022,r*.70),(h-.0022,0)),metal,METAL,20)
    if rect:label((x,y,z),r+.0006,h,rect,shade(tint,rng.uniform(.88,1.)),20,rng.uniform(0,6),.055,.945)
def carton(rng,p,d,a,c=(.86,.84,.78),rect=None,open_=False):
    """A packet, standing at p turned by a. Its front is towards -y in its own frame."""
    first=len(vtx);w,t,h=d;slab((p[0],p[1],p[2]+h/2),(w,t,h),c,PLAIN,0,.0018,.3)
    if rect:
        x,y,z=p;e=.0009;b=.003
        printed(flat([(x-w/2+b,y-t/2-e,z+h-b),(x+w/2-b,y-t/2-e,z+h-b),(x+w/2-b,y-t/2-e,z+b),(x-w/2+b,y-t/2-e,z+b)]),rect,shade((1,1,1),rng.uniform(.88,1.)))
    mesh.spin(first,p,(0,0,1),a)
def jar(rng,x,y,z,r,h,fill,lid=(.72,.20,.15),full=.7):
    """A glass jar for sweets: what is in it shows, the glass itself only where it is thick."""
    glass=(.70,.76,.74);t=max(.012,h*full);turned((x,y,z),(0,0,1),((0,r*.85),(.004,r),(.007,r),(.008,r*.965)),glass,METAL,20);first=len(vtx);turned((x,y,z+.007),(0,0,1),((0,r*.955),(t-.007,r*.955),(t-.002,r*.80),(t,0)),fill,PLAIN,20)
    for i in range(first,len(vtx)):v=vtx[i];vtx[i]=(*v[:8],*shade(v[8:11],.72+.55*float(noise(v[0]*140,v[1]*140,v[2]*140,3))),v[11])
    for q in np.linspace(0,2*pi,14,endpoint=False)[::3]:rod((x+r*cos(q),y+r*sin(q),z+.006),(x+r*cos(q),y+r*sin(q),z+h*.86),.0011,glass,METAL,4)
    turned((x,y,z+h*.84),(0,0,1),((0,r*.98),(.003,r),(h*.03,r*.90),(h*.045,r*.86)),glass,METAL,20);turned((x,y,z+h*.875),(0,0,1),((0,r*.90),(.002,r*.93),(h*.11,r*.93),(h*.125,r*.88),(h*.118,r*.80),(h*.118,0)),lid,PLAIN,22)
def cups(rng,x,y,z,n,lean=0.,axis=(1,0,0),c=(.93,.925,.90),r=.040,band=(.62,.16,.13),lie=None):
    """A tower of paper cups, upside down, each a centimetre above the last."""
    first=len(vtx);h=.092
    for k in range(n):
        w=z+k*.0105;e=rng.uniform(-.0006,.0006);turned((x+e,y-e,w),(0,0,1),((-.0004,r+.0018),(.0028,r+.0018),(.0108,r-.0012)) if k<n-1 else ((0,r+.0018),(.0028,r+.0018),(.0034,r-.0003),(h,r*.70)),shade(c,rng.uniform(.96,1.02)),PLAIN,16)
    w=z+(n-1)*.0105;turned((x,y,w+.030),(0,0,1),((0,r*.93),(.016,r*.875)),band,PLAIN,20);turned((x,y,w+h),(0,0,1),((0,r*.70),(0,r*.66),(-.004,r*.655),(-.004,0)),shade(c,.95),PLAIN,20)
    if lie is not None:mesh.spin(first,(x,y,z),(0,1,0),pi/2);mesh.spin(first,(x,y,z),(0,0,1),lie)
    elif lean:mesh.spin(first,(x,y,z),axis,lean)
def roll(rng,p,axis,r=.052,h=.24,c=(.91,.90,.86),core=.020):
    """Paper on a roll, with a loose end."""
    o,d=np.asarray(p,float),unit(axis);turned(o,d,((0,core),(0,r*.6),(0,r-.001),(.0015,r),(h-.0015,r),(h,r-.001),(h,core),(h-.02,core*.95),(h-.02,0)),c,PLAIN,24,[(.52,.42,.30),c,c,c,c,c,(.55,.45,.32),(.36,.28,.20),(.1,.08,.06)]);s=unit(np.cross(d,[0,0,1.] if abs(d[2])<.9 else [1.,0,0]));u=np.cross(d,s);q=np.linspace(0,1.0,7);pts=np.array([[o+d*(e*h)+s*(r+.0008+.005*f**2)*cos(f*1.0+.6)+u*(r+.0008+.005*f**2)*sin(f*1.0+.6) for f in q] for e in (.002,.998)]);mesh.sheet(pts,shade(c,1.02),PLAIN,0)
def band(p,n,w,h,name,rng,a=0.,right=None):
    """A strip of tape with a word on it, pressed on."""
    p,n=np.asarray(p,float),unit(n);r=unit(np.cross([0,0,1.],n)) if right is None else unit(right);u=np.cross(n,r);r,u=r*cos(a)+u*sin(a),u*cos(a)-r*sin(a);pts=np.array([[p+n*(.0012+.0010*abs(s)**4)+r*s*w/2+u*t*h/2 for s in np.linspace(-1,1,7)] for t in (1,0,-1)]);printed(pts,tile(name),(.98,.98,.98))
def box_(rng,p,d,a,open_=0,name=None,c=KRAFT,tape=True,inside=None,sag=0.):
    """A corrugated cardboard box, standing at p, turned by a, d its size. `open_` is how many of its four flaps stand up.

    The walls are 5 mm thick, dented, darker at the corners, with the seam of the board showing at every cut edge."""
    U=rng.uniform;w,l,h=d;first=len(vtx);seed=rng.randrange(999);t=.005;c=shade(c,U(.93,1.06));o=np.asarray(p,float)
    def tone(q):f=np.asarray(q,float);n=fbm(f[...,0]*7+seed,f[...,1]*7,f[...,2]*7,seed);return np.array(c)*(1+.10*n)[...,None]
    walls=[((-w/2,-l/2),(w/2,-l/2),(0,-1)),((w/2,-l/2),(w/2,l/2),(1,0)),((w/2,l/2),(-w/2,l/2),(0,1)),((-w/2,l/2),(-w/2,-l/2),(-1,0))]
    for i,(q0,q1,n) in enumerate(walls):
        q0,q1,n=np.array(q0),np.array(q1),np.array([*n,0.]);S_,Z=np.meshgrid(np.linspace(0,1,8),np.linspace(0,1,7));bulge=(.004*np.sin(pi*S_)*np.sin(pi*Z)+.006*fbm(S_*2.3+i*5,Z*2.3,0,seed)*np.sin(pi*S_)*(1 if open_==0 else .4+.6*(1-Z)))
        for off,face,k in ((0,1,1.),)+(((-t,-1,.90),) if open_ else ()):
            P2=np.stack([o[0]+q0[0]+(q1-q0)[0]*S_,o[1]+q0[1]+(q1-q0)[1]*S_,o[2]+.001+h*Z],-1)+n*(bulge+off)[...,None];cc=tone(P2)*k*(1-.22*np.exp(-np.minimum(S_,1-S_)/.02))[...,None]*(1-.25*np.exp(-Z*h/.02))[...,None];grid(P2,np.broadcast_to(n*face,P2.shape).copy(),cc,PLAIN,0)
        # Hand holes at the ends: a dark slot with a flap pushed in.
        if i in (1,3) and h>.2:q=o+[*((q0+q1)/2),h*.72]+n*.0062;s=np.array([*(q1-q0)/np.linalg.norm(q1-q0),0]);e=np.linspace(0,2*pi,17)[:-1];base=len(vtx);[push(q+s*(.034*np.sign(cos(f))*abs(cos(f))**.5)+np.array([0,0,1])*.013*sin(f),n,(.10,.075,.05),PLAIN,0) for f in e];tri.extend([base,base+j,base+j+1] for j in range(1,15))
    under=len(vtx);quad([o+[x*w/2,y*l/2,.001] for x,y in ((-1,1),(1,1),(1,-1),(-1,-1))],shade(c,.6))
    if open_:
        quad([o+[x*(w/2-t),y*(l/2-t),t+.001] for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))],shade(c,.72))
        rim=(.74,.62,.46)
        for (q0,q1,n) in walls:q0,q1,n=np.array(q0),np.array(q1),np.array([*n,0.]);quad([o+[*q0,h+.001],o+[*q1,h+.001],o+[*q1,h+.001]-n*t,o+[*q0,h+.001]-n*t],rim)
        for i,(q0,q1,n) in enumerate(walls[:open_] if open_<4 else walls):
            q0,q1,n=np.array([*q0,0.]),np.array([*q1,0.]),np.array([*n,0.]);long=(l if i%2==0 else w)*.5*.92;ang=U(.75,1.35) if i%2==0 else U(.35,.95);out=n*sin(ang)+np.array([0,0,1.])*cos(ang);nn=np.cross(unit(q1-q0),out);f=np.linspace(0,1,5);e=.006
            for off,s,k in ((0,1,1.),(-t*.8,-1,.93)):
                P2=np.array([[o+[0,0,h+.001]+q0+(q1-q0)*(g*(1-2*e)+e+(.012*v if g<.5 else -.012*v))+out*long*v+nn*(off-.010*v*v+.004*fbm(g*3,v*3,i,seed)) for g in np.linspace(0,1,6)] for v in f]);mesh.sheet(P2,tone(P2)*k*(1-.16*np.exp(-f/.05))[:,None,None],PLAIN,0,flip=s<0)
            P2=np.array([[o+[0,0,h+.001]+q0+(q1-q0)*(g*(1-2*e)+e+(.012 if g<.5 else -.012))+out*long+nn*(off-.010) for g in np.linspace(0,1,6)] for off in (.0,-t*.8)]);grid(P2,np.broadcast_to(out,P2.shape).copy(),rim,PLAIN,0)
    else:
        # Four flaps closed, a gap down the middle, brown tape over it.
        S_,T_=np.meshgrid(np.linspace(-1,1,7),np.linspace(0,1,4))
        for s in (-1,1):P2=np.stack([o[0]+S_*w/2,o[1]+s*(l/2-(l/2-.0012)*T_),o[2]+h+.001+.004*fbm(S_*2,T_*2,s,seed)-sag*T_*np.cos(S_*pi/2)],-1);cc=tone(P2)*(1-.20*np.exp(-T_*l/2/.012))[...,None]*(1-.18*np.exp(-(1-T_)*l/2/.006))[...,None];mesh.sheet(P2,cc,PLAIN,0,flip=s>0)
        if tape:
            x=np.linspace(-w/2-.0,w/2+.0,9);P2=np.array([[(o[0]+q,o[1]+s*.025,o[2]+h+.0028-sag*cos(q/w*pi)+.0012*sin(q*60)) for q in x] for s in (-1,1)]);mesh.sheet(P2,(.60,.44,.26),PLAIN)
            for s in (-1,1):P2=np.array([[(o[0]+s*(w/2+.0016+.003*q),o[1]+e*.025,o[2]+h+.001-.085*q) for e in (-s,s)] for q in (0,.5,1.)]);mesh.sheet(P2,(.60,.44,.26),PLAIN)
    if name:band(o+[U(-.02,.02),-l/2-.004,h*.60],(0,-1,0),min(w*.62,tile(name)[2]/tile(name)[3]*.030),.030,name,rng,U(-.05,.05))
    if inside:inside(o,w-2*t,l-2*t,h)
    mesh.spin(first,o,(0,0,1),a)
def fill(rng,x0,x1,y0,y1,z,kinds,space=.012,gaps=()):
    """Sets goods along a shelf from the left, the way they were left: in groups, some pushed back, the rest sold."""
    U=rng.uniform;x=x0
    for kind,count,rect in kinds:
        if kind=='gap':x+=count;continue
        for _ in range(count):
            y=y1-.055-U(0,.018)
            if kind=='can':r=.037;can(rng,x+r,y+U(-.01,.01),z,r,.108,rect);x+=2*r+space*U(.3,1.6)
            if kind=='stack':
                r=.037
                for k in range(2):can(rng,x+r+U(-.003,.003),y+U(-.003,.003),z+k*.1085,r,.108,rect)
                x+=2*r+space*U(.3,1.6)
            if kind=='pack':w=U(.098,.104);carton(rng,(x+w/2,y-.004,z),(w,.052,.150),U(-.10,.10),rect=rect);x+=w+space*U(.2,1.5)
            if kind=='tall':w=.082;carton(rng,(x+w/2,y-.008,z),(w,.058,.205),U(-.06,.06),rect=rect);x+=w+space*U(.2,1.3)
            if kind=='jar':jar(rng,x+.056,y-.012,z,.054,.185,rect,rng.choice(((.72,.20,.15),(.80,.78,.70),(.20,.34,.52))),U(.18,.74));x+=.118
            if kind=='cups':cups(rng,x+.042,y-.010,z,rect,U(-.02,.02));x+=.092
            if kind=='roll':roll(rng,(x+.055,y-.02,z),(0,0,1),.052,rect);x+=.118
def ledger(rng):
    """On the shelves. Where things have been sold or packed, a clean spot shows in the dust."""
    L=LABEL;x0,x1,zs,d=SHELVES[0];front=Y0+d
    # First built along x with the wall behind them to the south, then nothing has to be turned.
    # On the back wall the front of everything looks towards +y, so the row is built facing -y and turned round.
    def row(z,kinds,seed):first=len(vtx);r=random.Random(seed);place(0,0);fill(r,-(x1-.03),-(x0+.03),-front,-Y0+.0,z,kinds);mesh.spin(first,(0,0,0),(0,0,1),pi)
    row(zs[0],[('can',3,L(0,0)),('gap',.10,0),('pack',2,L(1,0)),('gap',.34,0),('jar',2,(.62,.12,.10)),('jar',1,(.86,.66,.18)),('gap',.22,0),('can',2,L(2,0)),('gap',.06,0),('can',1,L(2,0)),('gap',.18,0),('cups',2,14)],201)
    row(zs[1],[('gap',.12,0),('tall',3,L(3,0)),('gap',.42,0),('stack',2,L(0,1)),('can',1,L(0,1)),('gap',.30,0),('pack',4,L(1,1)),('gap',.16,0),('roll',2,.22)],202)
    row(zs[2],[('roll',3,.24),('gap',.55,0),('can',2,L(2,1)),('gap',.38,0),('cups',3,19),('gap',.12,0),('pack',1,L(3,1))],203)
    row(zs[3],[('gap',.60,0),('pack',3,L(0,2)),('gap',.52,0),('tall',2,L(1,2))],204)
    # Rings in the dust.
    r=random.Random(205)
    for z,n in zip(zs,(9,8,8,6)):
        for _ in range(n):x,y=r.uniform(x0+.08,x1-.08),r.uniform(Y0+.06,front-.05);ring(x,y,z+.0009,r.uniform(.034,.05),.0035,(.70,.67,.59))
    # Above the freezer: boxes of wafers, rolls, one jar. The front looks towards the room, to the north.
    y0,y1,zs,d=ABOVE
    r=random.Random(206)
    for z,items in ((zs[0],((-1.27,'wafers',.24,.19,.20),(-.98,None,.20,.17,.13),(-.44,'napkins',.26,.19,.17))),(zs[1],((-1.18,'cups',.30,.20,.24),(-.72,None,.24,.18,.15)))):
        for y,name,w,l,h in items:box_(r,(X1-.012-l/2,y,z),(w,l,h),-pi/2+r.uniform(-.06,.06),0,name)
    for y,k in ((-.72,16),(-.63,11)):cups(r,X1-.075,y,zs[0],k,.01)
    jar(r,X1-.10,-.285,zs[1],.058,.20,(.80,.34,.12),(.80,.78,.70),.22);roll(r,(X1-.10,-.42,zs[1]),(0,0,1),.052,.23)
def coffee(rng):
    """The machine: a filter brewer for a shop, two warming plates, one jug, a flex tied up with tape."""
    x,y,z=-1.735,-.80,.98;dark=(.085,.086,.090);steel=(.60,.61,.60);U=rng.uniform
    slab((x,y,z+.030),(.36,.215,.045),steel,METAL,0,.006);slab((x-.115,y,z+.235),(.125,.205,.37),dark,PLAIN,0,.010);slab((x+.005,y,z+.385),(.350,.212,.095),steel,METAL,0,.010);slab((x+.005,y,z+.4345),(.31,.18,.006),dark,PLAIN,0,.002)
    for q in (-.15,.15):
        for e in (-.085,.085):turned((x+q,y+e,z),(0,0,1),((0,.012),(.008,.013)),(.05,.05,.05),PLAIN,10)
    # The filter holder with its handle, the plate, the jug with a brown ring in it.
    turned((x+.070,y,z+.338),(0,0,-1),((0,.066),(.004,.069),(.050,.052),(.062,.020),(.066,.016),(.066,0)),dark,PLAIN,24);bar((x+.128,y,z+.318),(x+.196,y,z+.312),.026,.015,(0,1,0),dark,rng,PLAIN,.005);turned((x+.070,y,z+.0525),(0,0,1),((0,.072),(.004,.071),(.004,.064),(.003,.062),(.003,0)),(.10,.10,.10),PLAIN,26)
    g=(.60,.62,.60);turned((x+.070,y,z+.058),(0,0,1),((0,.050),(.003,.060),(.025,.071),(.050,.072)),(.36,.22,.12),PLAIN,26);turned((x+.070,y,z+.058),(0,0,1),((.0505,.0715),(.085,.062),(.115,.049)),(.46,.42,.36),METAL,26);turned((x+.070,y,z+.058),(0,0,1),((.115,.050),(.117,.054),(.138,.055),(.141,.050),(.139,.044),(.139,0)),dark,PLAIN,24);pipe(bent([(x+.118,y,z+.186),(x+.158,y,z+.190),(x+.166,y,z+.110),(x+.140,y,z+.082)],5,.4),.0075,dark,PLAIN,8)
    for k,c in enumerate(((.55,.10,.08),(.12,.12,.12))):slab((x+.1805,y-.055+k*.034,z+.385),(.006,.024,.030),c,PLAIN,0,.002)
    turned((x+.1802,y+.055,z+.385),(1,0,0),((0,.010),(.004,.009),(.005,.006),(.005,0)),(.70,.30,.10),PLAIN,12);turned((x-.03,y,z+.4375),(0,0,1),((0,.050),(.005,.048),(.010,.018),(.022,.014),(.024,0)),dark,PLAIN,20)
    # The flex, wound up and taped, lying on the counter.
    o=np.array((x+.02,y+.195,z+.006));t=np.linspace(0,2*pi*4.6,120);k=t/t[-1];c=np.stack([o[0]+(.062+.006*np.sin(t*1.7))*np.cos(t),o[1]+(.036+.005*np.sin(t*2.3))*np.sin(t),o[2]+.012*k+.0025*np.sin(t*1.3)],-1);pipe(c,.0036,(.12,.12,.125),PLAIN,6);q=cord([(x-.17,y+.06,z+.05),(x-.18,y+.13,z+.012),(x-.06,y+.17,z+.006),tuple(c[0])],.0036,(.12,.12,.125),18);plug(c[-1]+[0,0,.006],(.7,.45,.02),(.12,.12,.125))
    first=len(vtx);pts=np.array([[(o[0]+e*.011,o[1]+.036+.017*cos(a),o[2]+.006+.014*sin(a)) for e in (-1,1)] for a in np.linspace(-.2,2*pi-.2,15)]);mesh.sheet(pts,(.83,.74,.53),PLAIN)
def counter(rng):
    """What stands on the worktop. The stretch before the window is clear, since Maj leans over it."""
    U=rng.uniform;top=.98;coffee(random.Random(211))
    # Cups, a tray with glasses upside down on a cloth, and a waffle iron with its flex taped round the handle.
    cups(rng,-1.93,-1.10,top,26,.012);cups(rng,-1.93,-1.19,top,17,-.01);cups(rng,-1.83,-1.145,top,9,.0,c=(.80,.66,.50),band=(.40,.26,.16))
    tx,ty=-1.72,-2.44;slab((tx,ty,top+.006),(.36,.27,.010),(.62,.33,.17),PLAIN,0,.004);[bar(a,b,.022,.010,(0,0,1),(.58,.30,.15),rng,PLAIN,.003) for a,b in (((tx-.18,ty-.135,top+.016),(tx+.18,ty-.135,top+.016)),((tx-.18,ty+.135,top+.016),(tx+.18,ty+.135,top+.016)),((tx-.18,ty-.135,top+.016),(tx-.18,ty+.135,top+.016)),((tx+.18,ty-.135,top+.016),(tx+.18,ty+.135,top+.016)))]
    for i in range(3):
        for j in range(2):
            if (i,j)==(2,0):continue
            x,y=tx-.115+i*.098,ty-.055+j*.105;turned((x,y,top+.0115),(0,0,1),((0,.031),(.003,.0325),(.060,.030),(.066,.0285),(.075,.0295),(.078,.030),(.078,.026),(.076,.024),(.076,0)),(.86,.855,.82),PLAIN,20);turned((x,y,top+.0115+.030),(0,0,1),((0,.0322),(.005,.0320)),(.26,.36,.50),PLAIN,20);h=x+.031;pipe(bent([(h,y,top+.026),(h+.022,y,top+.028),(h+.022,y,top+.062),(h-.001,y,top+.064)],5,.4),.0036,(.86,.855,.82),PLAIN,7)
    # A cloth, dried stiff over the edge of the worktop.
    y0,y1=-2.24,-2.02;S_,T_=np.meshgrid(np.linspace(0,1,17),np.linspace(0,1,21));over=T_*.42;edge=.155;x=np.where(over<edge,-1.38-edge+over,-1.38+.004+.006*np.sin(S_*13+1)*smooth(edge,edge+.1,over));z=np.where(over<edge,top+.0028+.003*np.abs(np.sin(S_*9)*np.sin(over*40)),top-(over-edge));r=.012;bend=smooth(edge-.02,edge+.02,over);z=z-.002*bend;y=y0+(y1-y0)*S_+.010*np.sin(over*9)*(S_-.5);pts=np.stack([x+.004*bend,y,z],-1);check=((np.floor(S_*8)+np.floor(over/.027))%2)[...,None];c=np.array((.80,.79,.74))*(1-check*.0)+0.;line=((np.abs((S_*5)%1-.5)<.10)|(np.abs((over/.05)%1-.5)<.14))[...,None];mesh.sheet(pts,np.where(line,np.array((.52,.22,.19)),c)*(.93+.10*fbm(S_*5,T_*8,0,7))[...,None],PLAIN,flip=True)
    # On the sill of the window: an enamel mug with two pens. The geranium beside it is in plants.py. The cone will lean against the mug.
    s=1.050;mug(rng,(-1.992,-1.600,s),(.86,.855,.82))
def mug(rng,p,c,r=.040,h=.082):
    turned(p,(0,0,1),((0,r*.94),(.003,r),(h-.003,r),(h,r+.0014),(h+.001,r),(h,r-.0018),(.010,r-.0024),(.010,0)),c,PLAIN,26,[c,c,c,(.12,.16,.30),(.12,.16,.30),(.12,.16,.30),shade(c,.7),shade(c,.45)]);x,y,z=p;q=1.9;d=np.array([cos(q),sin(q),0]);o=np.array(p,float);pipe(bent([o+d*r+[0,0,h*.80],o+d*(r+.026)+[0,0,h*.80],o+d*(r+.024)+[0,0,h*.30],o+d*r+[0,0,h*.22]],5,.4),.0042,c,PLAIN,8)
    for k,(a,cc) in enumerate(((.8,(.14,.28,.52)),(2.6,(.66,.56,.20)))):e=np.array([cos(a),sin(a),0]);a_=o-e*.018+[0,0,.012];b=o+e*(r-.006)+[0,0,h+.052+.012*k];rod(a_,b,.0038,cc,PLAIN,8);rod(b,b+unit(b-a_)*.008,.0030,shade(cc,.5),PLAIN,8,.0022)
    for a,zz in ((4.4,.012),(5.1,.060)):turned(o+np.array([cos(a)*r,sin(a)*r,zz]),(cos(a),sin(a),0),((0,.0042),(.0006,.0030),(.0006,0)),(.07,.07,.08),PLAIN,7)
def outer(rng):
    """On the outer counter, where the opening has rods and boxes: the sauces, the napkins, the plates that the hatch locks into, and the
    feet of its two stays. beach.py takes the old ones away."""
    U=rng.uniform;z=1.0212
    for x,c in ((-.98,(.70,.085,.060)),(-.89,(.86,.60,.065)),(-.80,(.33,.165,.095))):
        y=.36+U(-.006,.006);cap=shade(c,.90);turned((x,y,z),(0,0,1),((0,.026),(.003,.0305),(.008,.0315),(.050,.0315),(.056,.0296),(.088,.0296),(.094,.0315),(.112,.0315),(.124,.0290),(.131,.0225),(.133,.0170)),c,PLAIN,26,[shade(c,.8)]*2+[c]*9);turned((x,y,z+.1325),(0,0,1),((0,.0200),(.0015,.0212),(.013,.0205),(.0155,.0165),(.019,.0118),(.052,.0046),(.056,.0036),(.056,.0018),(.050,.0014)),cap,PLAIN,22,[cap]*6+[shade(cap,.7)]*3)
        for k in range(14):a=k*2*pi/14;rod((x+.0207*cos(a),y+.0207*sin(a),z+.1345),(x+.0202*cos(a),y+.0202*sin(a),z+.1445),.0011,shade(cap,.85),PLAIN,4)
        # What ran down has dried, and there is a ring where the bottle stood before.
        a=U(3.6,5.6);pipe([(x+(q+.0008)*cos(a+e),y+(q+.0008)*sin(a+e),z+h) for q,h,e in ((.0062,.176,0),(.0110,.154,.05),(.0205,.146,.02),(.0305,.121,.1),(.0318,.100,.08))],.0016,shade(c,.55),PLAIN,5);ring(x+U(-.02,.02),y-U(.02,.05),z+.0006,.030,.003,mix(c,(.40,.33,.25),.7))
    # Napkins between two sheets of steel, the uppermost pulled half out.
    x,y=-.62,.35;c=(.60,.61,.60);first=len(vtx);slab((x,y,z+.004),(.150,.116,.006),c,METAL,0,.002)
    for s in (-1,1):
        q=[(-.075,.004),(.075,.004),(.075,.078),(.066,.094),(-.066,.094),(-.075,.078)]
        for off,k in ((s*.058,s),(s*.0565,-s)):base=len(vtx);[push((x+a,y+off,z+b),(0,k,0),c,METAL,0) for a,b in q];tri.extend([base,base+j,base+j+1] for j in range(1,5))
        pipe([(x+a,y+s*.0573,z+b) for a,b in [*q,q[0]]],.0014,c,METAL,6)
    for k in range(17):o=y-.051+.0060*k;slab((x+U(-.0015,.0015),o,z+.050+U(-.001,.002)),(.128,.0050,.086),shade((.91,.90,.86),U(.90,1.03)),PLAIN,0,.0016)
    A,B=np.meshgrid(np.linspace(-1,1,9),np.linspace(0,1,8));pts=np.stack([x+A*.060+.010*B,y-.012+.034*B**1.6+.004*np.sin(A*4+B*3)*B,z+.088+.052*B-.030*B**3+.004*np.sin(A*5)*B],-1);mesh.sheet(pts,(.93,.92,.885),PLAIN);mesh.sheet(pts+[0,.0008,0],(.84,.83,.79),PLAIN,flip=True);mesh.spin(first,(x,y,z),(0,0,1),.10)
    for s in (-1,1):
        p=np.array((s*.48,.130,z+.0015));slab(p,(.120,.046,.004),ZINC,METAL,0,.0012);slab(p+[0,0,.0021],(.052,.013,.0006),(.035,.035,.035),PLAIN,0,.0002)
        for e in (-.046,.046):screw(p+[e,0,.0021],(0,0,1),.0052,(.52,.52,.50))
        # A strap iron on the jamb with a bolt through the end of the stay.
        p=np.array((s*1.264,.035,1.362));slab(p,(.004,.030,.090),ZINC,METAL,0,.001);turned(p,(-s,0,0),((0,.0060),(.044,.0060),(.044,.0110),(.050,.0110),(.052,.0085),(.052,0)),(.48,.49,.48),METAL,10);turned(p+[-s*.014,0,0],(-s,0,0),((0,.0165),(.003,.0165),(.003,0)),(.48,.49,.48),METAL,14)
        for e in (-.032,.032):screw(p+[-s*.002,0,e],(-s,0,0),.0045)
def packing(rng):
    """The box on the ledge that Maj fills, half full. The side towards the hatch has room for an A4 sheet on its edge."""
    p=(-.62,-.24,1.0155);U=rng.uniform
    def inside(o,w,l,h):
        # Crumpled newspaper at the bottom, china wrapped in it, a pile of price cards. All of it stays on the side of the room.
        z=o[2]+.006;A,B=np.meshgrid(np.linspace(-w/2+.001,w/2-.001,20),np.linspace(-l/2+.001,l/2-.034,12));hgt=.050+.050*np.abs(fbm(A*13,B*13,0,3,3))+.030*np.abs(fbm(A*31,B*31,0,5,2));edge=np.minimum(np.minimum(A+w/2,w/2-A),np.minimum(B+l/2,l/2-.034-B));hgt=hgt*smooth(-.005,.03,edge);pts=np.stack([o[0]+A,o[1]+B,z+hgt],-1);ink=(noise(A*90,B*9,0,2)>.55)[...,None]*.16;mesh.sheet(pts,np.array((.80,.785,.73))*(1-ink)*(.86+.22*fbm(A*20,B*20,0,8))[...,None],PLAIN)
        for x,y,zz,r in ((-.095,-.045,.090,.043),(-.005,-.065,.085,.045),(-.055,.030,.092,.040)):
            first=len(vtx);turned((o[0]+x,o[1]+y,z+zz-.040),(0,0,1),((0,r*.6),(.004,r*.92),(.066,r),(.070,r+.001),(.070,r-.004),(.012,r-.006),(.012,0)),(.87,.865,.84),PLAIN,22,[(.87,.865,.84)]*3+[(.26,.36,.50)]*2+[(.72,.71,.68)]*2);h=np.array([o[0]+x+r*.7,o[1]+y-r*.7,z+zz]);d=np.array([.7,-.7,0]);pipe(bent([h+[0,0,.018],h+d*.024+[0,0,.018],h+d*.022-[0,0,.018],h-[0,0,.022]],5,.4),.0038,(.87,.865,.84),PLAIN,7);mesh.spin(first,(o[0]+x,o[1]+y,z+zz-.03),(U(-1,1),U(-1,1),0),U(-.35,.35))
        # Two saucers on edge, and a bundle of cards in a rubber band.
        for k in range(3):first=len(vtx);turned((o[0]+.052+k*.009,o[1]-.040,z+.118),(1,.05,.12),((0,.0),(0,.030),(.003,.034),(.011,.066),(.0125,.0665),(.0135,.066),(.006,.034),(.004,0)),(.87,.865,.84),PLAIN,24)
        slab((o[0]+.128,o[1]-.030,z+.095),(.060,.105,.034),(.86,.84,.76),PLAIN,0,.001);slab((o[0]+.128,o[1]-.030,z+.095),(.0615,.006,.0355),(.60,.36,.22),PLAIN,0,.001)
    box_(rng,p,(.375,.262,.248),.02,4,'till',inside=inside)
def change(rng):
    """The tin for small change: once for pastilles, its lid long gone, worn to the metal round the rim."""
    x,y,z,r,h=.20,-.17,1.0155,.045,.072;turned((x,y,z),(0,0,1),((0,r*.93),(.0015,r),(.004,r),(h-.010,r),(h-.008,r+.0012),(h-.001,r+.0012),(h,r),(h-.0005,r-.0016),(.0035,r-.0018),(.0035,0)),(.55,.55,.52),METAL,28);body=(.085,.205,.175);gold=(.60,.45,.20);turned((x,y,z),(0,0,1),((.004,r+.0005),(.0095,r+.0005),(.0095,r+.0005),(.0115,r+.0005),(.0115,r+.0005),(.049,r+.0005),(.049,r+.0005),(.051,r+.0005),(.051,r+.0005),(.0605,r+.0005)),body,PLAIN,40,[body,body,gold,gold,body,body,gold,gold,body,mix(body,(.45,.45,.42),.5)])
    for k in range(9):a=k*2*pi/9;q=np.linspace(0,2*pi,11);base=len(vtx);[push((x+(r+.0009)*cos(a+.17*e*cos(v)),y+(r+.0009)*sin(a+.17*e*cos(v)),z+.030+.0105*e*sin(v)),(cos(a),sin(a),0),gold,PLAIN,0) for e in (1.,.72) for v in q[:-1]];tri.extend(t for m in range(10) for t in ([base+m,base+(m+1)%10,base+10+(m+1)%10],[base+m,base+10+(m+1)%10,base+10+m]))
    U=rng.uniform
    for k in range(17):
        a,d=U(0,6.3),(r-.017)*math.sqrt(U(0,1));c=rng.choice(((.66,.66,.65),(.66,.66,.65),(.72,.55,.26),(.52,.30,.19)));q=.0126 if c[0]>.7 or c[2]>.6 else .0098;first=len(vtx);o=(x+d*cos(a),y+d*sin(a),z+.0045+.0016*k*.55);turned(o,(0,0,1),((0,q-.0004),(.0003,q),(.0014,q),(.0017,q-.0004),(.0017,q-.0016),(.0013,q-.0018),(.0013,0)),c,METAL,20);mesh.spin(first,o,(U(-1,1),U(-1,1),0),U(-.28,.28))
def till(rng):
    """Where the till stood: a clean rectangle, four marks from its feet, the hole for its flex, and a roll of paper."""
    z=1.0156;U=rng.uniform;q=[(.60,-.205),(.90,-.205),(.90,-.030),(.60,-.030)]
    for a,b in zip(q,q[1:]+q[:1]):a,b=np.array([*a,z]),np.array([*b,z]);d=unit(b-a);n=np.array([-d[1],d[0],0]);quad([a-n*.002,b-n*.002,b+n*.002,a+n*.002],(.27,.21,.15))
    roll(rng,(1.02,-.135,1.0158),(0,0,1),.036,.057,(.93,.925,.90),.008);t=np.linspace(0,1,22);o=np.array((1.02,-.135,1.0158));pts=np.array([[o+[.036*cos(2.0+f*1.0)-.17*f-.02*sin(f*8)*f,.036*sin(2.0+f*1.0)-.035*f+.022*sin(f*7)*f,h] for f in t] for h in (.057,.0008)]);mesh.sheet(pts,(.93,.925,.90),PLAIN)
    # A bell for when nobody is at the hatch, and a felt pen.
    turned((-.02,-.135,1.0156),(0,0,1),((0,.038),(.006,.038),(.008,.034),(.010,.034)),(.10,.10,.105),PLAIN,24);turned((-.02,-.135,1.0256),(0,0,1),((0,.034),(.010,.0325),(.022,.025),(.030,.013),(.032,.005),(.038,.0045),(.042,.0055),(.044,.003),(.044,0)),(.68,.68,.66),METAL,26);rod((.40,-.165,1.0212),(.505,-.120,1.0212),.0052,(.09,.09,.10),PLAIN,10);rod((.505,-.120,1.0212),(.540,-.105,1.0212),.0058,(.60,.12,.10),PLAIN,10)
def pedal(rng):
    """The bin: enamel gone dull, a black bag folded over its rim, the lid up against the wall."""
    x,y,r,h=-1.00,-.42,.128,.45-.012;z=FLOOR;c=(.70,.71,.69);turned((x,y,z),(0,0,1),((0,r-.002),(.0,r+.004),(.020,r+.004),(.022,r-.001),(h-.05,r),(h-.014,r),(h-.012,r+.003),(h,r+.003)),(.69,.70,.68),METAL,34,[(.10,.10,.10)]*3+[c]*5)
    q=np.linspace(0,2*pi,41);U=rng.uniform;wave=lambda t,s:.004*np.sin(t*5+s)+.003*np.sin(t*11+s*2);rows=[]
    for dr,dz,a in ((.0065,-.115,1.),(.0070,-.05,.8),(.0060,-.004,.4),(.003,.005,.3),(-.003,.003,.4),(-.012,-.06,1.2),(-.018,-.20,2.),(-.03,-.30,2.),(-.12,-.33,1.)):rows.append(np.stack([x+(r+dr+a*wave(q,dz*9))*np.cos(q),y+(r+dr+a*wave(q,dz*9))*np.sin(q),z+h+dz+(.016*np.sin(q*3+1)+.010*np.sin(q*7) if dz==-.115 else 0*q)],-1))
    mesh.sheet(np.array(rows),(.085,.087,.092),PLAIN,0,flip=True)
    # In it: a crumpled cup, card, coffee filters.
    cups(rng,x-.03,y+.02,z+h-.30,1,.9,(.4,1,0));first=len(vtx);slab((x+.045,y-.02,z+h-.285),(.10,.13,.02),KRAFT,PLAIN,0,.002);mesh.spin(first,(x+.045,y-.02,z+h-.285),(1,.5,0),.5);ball((x+.01,y-.05,z+h-.29),(.045,.04,.022),(.52,.40,.27),PLAIN,10,6)
    # The lid stands up behind, on its hinge. Pedal in front.
    first=len(vtx);turned((x,y,z+h+.004),(0,0,1),((0,r+.004),(.010,r+.004),(.022,r-.012),(.030,r*.6),(.033,0)),c,METAL,34);turned((x,y,z+h+.003),(0,0,1),((0,r+.003),(.004,r-.006),(.012,r*.5),(.014,0)),(.14,.14,.145),PLAIN,34);mesh.spin(first,(x,y+r+.006,z+h),(1,0,0),-1.55);slab((x,y+r+.008,z+h-.01),(.07,.016,.03),(.12,.12,.12),PLAIN,0,.004);bar((x,y-r+.01,z+.016),(x,y-r-.045,z+.012),.05,.008,(1,0,0),(.12,.12,.12),rng,PLAIN,.003,.05)
def stool(rng,x,y,a):
    """Three turned legs with a ring between them, a round seat polished by overalls."""
    place(x,y,FLOOR,a);h=.62;wood=(1.16,.98,.72);first=len(vtx);turned((0,0,h-.034),(0,0,1),((0,.13),(.004,.150),(.012,.158),(.022,.158),(.030,.152),(.033,.140),(.0315,.06),(.0310,0)),wood,PLAIN,30,[(.40,.28,.17)]*2+[(.52,.37,.22)]*3+[(.58,.42,.26)]*3)
    for k in range(3):t=k*2*pi/3;d=np.array([cos(t),sin(t),0]);turned(d*.205,np.array([0,0,h-.030])+d*-.115,((0,.0125),(.012,.0145),(.16,.0185),(.20,.0155),(.23,.0185),(.42,.0190),(h-.03,.0150)),(.46,.33,.20),PLAIN,14)
    for k in range(3):t,s=k*2*pi/3,(k+1)*2*pi/3;p=lambda t:np.array([cos(t)*(.205-.115*.34),sin(t)*(.205-.115*.34),.205]);rod(p(t),p(s),.0095,(.44,.31,.19),PLAIN,10)
    place(0,0)
def broom(rng):
    """Against the shelves: a broom, bristles down and worn to one side."""
    a=np.array((-1.30,-2.845,FLOOR+.075));b=np.array((-1.335,-3.018,1.482));d=unit(b-a);turned(a,d,((0,.0135),(.10,.0125),(1.0,.0120),(1.36,.0120),(1.375,.0095),(1.377,0)),(.62,.49,.33),PLAIN,12);s=np.array([1.,0,0]);s=unit(s-d*np.dot(s,d));n=np.cross(d,s);bar(a-s*.145-d*.005,a+s*.145-d*.005,.050,.030,n,(.60,.18,.13),rng,PLAIN,.006,.1);U=rng.uniform
    for i in range(34):
        for j in range(4):q=a+s*(-.138+.0084*i+U(-.002,.002))+n*(-.018+.012*j)-d*.018;l=.062+.010*sin(i*.2)+U(-.004,.004);e=q-d*l+s*(.010*(i/17-1)+.012)+n*(.006*(j-1.5)+U(-.004,.004));e[2]=max(e[2],FLOOR+.002);pipe([q,(q+e)/2-s*.002,e],.0017,shade((.55,.42,.24),U(.75,1.15)),PLAIN,3)
def calendar(rng):
    """From some bank, with a lake on it. She has crossed out the days, and put a ring round one."""
    x,y,z=-1.66,Y1-.0045,1.86;w=.32;printed(flat([(x-w/2,y,z+.215),(x+w/2,y,z+.215),(x+w/2,y,z+.012),(x-w/2,y,z+.012)],4,3),tile('lake'),(.95,.94,.92));A,B=np.meshgrid(np.linspace(-1,1,9),np.linspace(0,1,8));pts=np.stack([x+A*w/2,y-.0025-.016*B**2.2-.004*np.sin(A*2)*B,z-.004-.215*B],-1);printed(pts,tile('month'),(.98,.975,.95),back=(.82,.80,.74))
    slab((x,y+.0018,z+.105),(w+.006,.003,.225),(.80,.78,.72),PLAIN,0,.001);slab((x,y-.0008,z+.004),(w+.004,.006,.014),(.12,.26,.40),PLAIN,0,.002);rod((x,Y1,z+.232),(x,Y1-.014,z+.236),.0014,STEEL,PLAIN,6);t=np.linspace(0,2*pi,13);pipe([(x+.007*sin(q),y-.001,z+.225+.007*cos(q)) for q in t],.0009,STEEL,METAL,4)
    # The pen hangs beside it on a string.
    p=np.array((x-w/2-.045,Y1-.010,z+.20));cord([p,p+[.004,0,-.12],p+[-.002,-.002,-.24]],.0008,(.80,.78,.70),14,4);rod(p+[-.002,-.002,-.24],p+[.004,-.003,-.375],.0040,(.13,.24,.50),PLAIN,9);rod(p+[.004,-.003,-.375],p+[.0045,-.003,-.386],.0032,(.75,.72,.62),PLAIN,8,.0008)
def stacked(rng):
    """Boxes under the shelves of the back wall, a crate of empties, and what still has to go."""
    b=random.Random(221);box_(b,(-1.70,-3.04,FLOOR),(.46,.36,.34),.03,0,'cups');box_(b,(-1.69,-3.05,FLOOR+.342),(.42,.33,.27),-.06,0,'wafers',sag=.004)
    box_(b,(-.88,-3.06,FLOOR),(.44,.37,.30),pi-.05,0,'keep');box_(b,(-.86,-3.07,FLOOR+.302),(.37,.30,.22),pi+.09,2,'napkins',inside=lambda o,w,l,h:[roll(b,(o[0]-.10+.105*k,o[1]+.02*(k%2),o[2]+.008),(0,0,1),.050,h*.86) for k in range(3)])
    bottles(random.Random(222),-.40,-3.07,FLOOR,.06)
    # Flattened boxes behind the counter's end, tied with string.
    for k in range(5):first=len(vtx);slab((-1.34,-3.262+k*.0085,FLOOR+.36),(.50-.03*(k%3),.0065,.70-.05*(k%2)),shade(KRAFT,.88+.05*(k%3)),PLAIN,0,.001);mesh.spin(first,(-1.34,-3.262,FLOOR),(1,0,0),.05)
def bottles(rng,x,y,z,a):
    """A plastic crate with a handful of empties in it."""
    place(x,y,z,a);w,d,h=.40,.30,.235;c=(.52,.13,.095);dark=shade(c,.72)
    for s in (-1,1):
        for k,zz in enumerate((.028,.105,.215)):bar((-w/2+.004,s*(d/2-.006),zz),(w/2-.004,s*(d/2-.006),zz),(.050,.040,.040)[k],.010,(0,0,1),c,rng,PLAIN,.003,.2);bar((s*(w/2-.006),-d/2+.004,zz),(s*(w/2-.006),d/2-.004,zz),(.050,.040,.034)[k],.010,(0,0,1),c,rng,PLAIN,.003,.2)
        for x_ in np.linspace(-w/2+.012,w/2-.012,7):bar((x_,s*(d/2-.006),.01),(x_,s*(d/2-.006),h-.004),.014,.012,(1,0,0),dark,rng,PLAIN,.002,.3)
        for y_ in np.linspace(-d/2+.05,d/2-.05,4):bar((s*(w/2-.006),y_,.01),(s*(w/2-.006),y_,h-.004),.014,.012,(0,1,0),dark,rng,PLAIN,.002,.3)
    slab((0,0,.008),(w-.02,d-.02,.008),dark,PLAIN)
    for i in range(1,5):bar((-w/2+i*w/5,-d/2+.01,.08),(-w/2+i*w/5,d/2-.01,.08),.10,.004,(0,0,1),dark,rng,PLAIN,.001,.3)
    for j in range(1,4):bar((-w/2+.01,-d/2+j*d/4,.08),(w/2-.01,-d/2+j*d/4,.08),.10,.004,(0,0,1),dark,rng,PLAIN,.001,.3)
    for i in range(5):
        for j in range(4):
            if rng.random()<.45:continue
            g=rng.choice(((.10,.17,.10),(.10,.17,.10),(.23,.12,.05)));o=(-w/2+(i+.5)*w/5,-d/2+(j+.5)*d/4,.013);turned(o,(0,0,1),((0,.026),(.004,.030),(.125,.030),(.160,.022),(.195,.0135),(.222,.0128),(.224,.0145),(.232,.0145),(.233,.0095),(.20,.009),(.20,0)),g,METAL,14,[g]*8+[(.02,.02,.02)]*3)
    place(0,0)
def build(rng,basket):
    outer(random.Random(230));ledger(random.Random(231));counter(random.Random(232));packing(random.Random(233));change(random.Random(234));till(random.Random(235));pedal(random.Random(236));stool(random.Random(237),-.98,-2.60,.4);broom(random.Random(238));calendar(random.Random(239));stacked(random.Random(240))
    # The first basket, in the corner by the fridge.
    place(.22,-2.92,FLOOR,.03);basket(random.Random(241));place(0,0)
