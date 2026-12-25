"""Things people use on the beach, each with a reason to stand where it does."""
import math, random
from contextlib import contextmanager
from pathlib import Path
from math import sin, cos, pi
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
import mesh
from mesh import *
from shore import ground, place
STEEL=(.10,.12,.12);ZINC=(.62,.65,.65);PINE=(1.22,1.14,1.0);OILED=(1.05,.86,.66)
# Triangles that belong to this day only, those that come with the ambulance, those that are gone by
# then, and the weave of the bags.
GATE=(2.55,-19.6,.38);TODAY=[];LATER=[];EARLIER=[];BLANKET=[];WEAVE=(1792,1792,256,256)
# The colour of Elin's sweatshirt, matched to the one she wears in Cast.bin.
GREY=(.765,.755,.735)
# Things with a name, which the game can take away, or show if they are extra: whether they are, and
# their stretches of triangles. A thing with a name can belong to today as well.
PROPS={}
@contextmanager
def named(name,extra=False):
    """Everything built inside belongs to the thing called `name`."""
    first=len(tri);yield
    PROPS.setdefault(name,(extra,[]))[1].append((first,len(tri)))
def on(x,y,a=0.,z=0.):
    """Stand on the ground at x, y. The front of a thing looks along its own y axis."""
    transform(x,y,float(ground(x,y))+z,a)
def bench(rng,x,y,a):
    """Three planks to sit on, two to lean against, on two cast frames."""
    on(x,y,a)
    for k in range(4):board((-.92,.02+k*.112,.455-.006*(3-k)),(.92,.02+k*.112,.455-.006*(3-k)),.100,.040,(0,1,.03),OILED,rng,seg=3)
    for z,b in ((.62,-.085),(.755,-.118),(.89,-.150)):board((-.92,b,z),(.92,b,z),.112,.034,(0,-.24,1),OILED,rng,seg=3)
    for s in (-.72,.72):
        pipe([(s,.36,-.06),(s,.36,.34),(s,.33,.415),(s,.22,.425),(s,.0,.42),(s,-.045,.46),(s,-.10,.68),(s,-.165,.95)],.019,STEEL,PLAIN,8)
        pipe([(s,-.16,-.06),(s,-.12,.20),(s,-.03,.41)],.019,STEEL,PLAIN,8)
        pipe([(s,.33,.13),(s,-.12,.17)],.013,STEEL,PLAIN,7)
        for q in ((.36,.0),(-.15,.0)):rod((s,q[0],-.02),(s,q[0],.035),.045,(.42,.41,.38),GRANITE,10)
        for z,b in ((.62,-.064),(.755,-.097),(.89,-.129)):rod((s,b,z),(s,b+.006,z),.011,ZINC,METAL,7)
def table(rng,x,y,a):
    """The usual picnic table with benches in one piece."""
    on(x,y,a)
    for k in range(6):board((-.98,-.355+k*.142,.735),(.98,-.355+k*.142,.735),.132,.040,(0,1,0),PINE,rng,seg=3)
    for s in (-1,1):
        for k in range(2):board((-.98,s*(.66+k*.138),.445),(.98,s*(.66+k*.138),.445),.128,.040,(0,1,0),PINE,rng,seg=3)
    for x_ in (-.68,.68):
        board((x_,-.82,.40),(x_,.82,.40),.095,.045,(0,0,1),PINE,rng);board((x_+.045,-.37,.69),(x_+.045,.37,.69),.095,.045,(0,0,1),PINE,rng)
        for s in (-1,1):board((x_+.045,s*.68,-.04),(x_+.045,s*.27,.70),.105,.045,(0,1,.5),PINE,rng)
        for s in (-1,1):rod((x_+.066,s*.44,.40),(x_+.074,s*.44,.40),.014,ZINC,METAL,7)
        board((x_,0,.42),(x_*.12,0,.70),.085,.040,(0,1,0),PINE,rng)
def leftovers(rng,x,y,a):
    """Two paper cups, a tray and a napkin somebody forgot on the table."""
    on(x,y,a)
    for p,h in (((.30,.12),.10),((.41,-.05),.085)):
        rod((*p,.757),(*p,.757+h),.030,(.93,.91,.84),PLAIN,14,.040);rod((*p,.757+h-.012),(*p,.757+h-.010),.036,(.35,.20,.12),PLAIN,14)
        rod((*p,.79),(*p,.815),.0345,(.74,.22,.17),PLAIN,14,.037)
    box((.02,.05,.765),(.26,.17,.014),(.90,.88,.80));box((.06,.06,.777),(.09,.07,.008),(.80,.25,.18))
def sign(rng,x,y,a):
    """Name, address and rules on both faces, under a small roof."""
    on(x,y,a)
    for s in (-.66,.66):
        board((s,0,-.12),(s,0,2.38),.088,.088,(1,0,0),(.92,.84,.72),rng,seg=5)
    w,h,z=1.20,.80,1.82
    box((0,0,z),(w+.02,.030,h+.02),(.86,.86,.83))
    for s in (1,-1):picture([(s*w/2,s*.018,z+h/2),(-s*w/2,s*.018,z+h/2),(-s*w/2,s*.018,z-h/2),(s*w/2,s*.018,z-h/2)],(0,704,768,512))
    for z_ in (1.385,2.255):board((-.62,0,z_),(.62,0,z_),.055,.050,(0,0,1),(.92,.84,.72),rng,seg=3)
    for s in (-1,1):
        board((-.84,s*.085,2.385),(.84,s*.085,2.385),.20,.022,(0,1,-s*.42),(.80,.62,.50),rng,seg=4)
    board((-.86,0,2.440),(.86,0,2.440),.075,.022,(0,1,0),(.72,.56,.46),rng,seg=4)
    # Notices on their own board below, low enough for children.
    w,h,z=.62,.58,1.03
    box((0,.004,z),(w+.05,.032,h+.05),(.42,.30,.20))
    for s in (1,-1):picture([(s*w/2,.004+s*.020,z+h/2),(-s*w/2,.004+s*.020,z+h/2),(-s*w/2,.004+s*.020,z-h/2),(s*w/2,.004+s*.020,z-h/2)],(768,736,512,480),(.95,.95,.92))
    for s in (-1,1):board((s*.66,0,z),(s*.31,0,z),.05,.03,(0,0,1),(.92,.84,.72),rng)
def bicycle(x,y,a,paint,rng,basket=False,lean=.10,turn=.35):
    """Upright town bicycle, leaning on its stand. It rolls along its own x axis."""
    on(x,y,a);first=len(vtx)
    R_=.335;hub=(-.52,0,R_);tip=(.53,0,R_);black=(.055,.055,.06);chrome=(.70,.72,.72)
    def wheel(c,ax):
        o=np.array(c);u=np.array(ax,float);up=np.array([0,0,1.])
        ring=lambda r,n=30:[o+u*r*cos(q)+up*r*sin(q) for q in np.linspace(0,2*pi,n)]
        pipe(ring(R_-.016),.018,black,PLAIN,7);pipe(ring(R_-.042),.009,chrome,METAL,5)
        side=np.cross(u,up)
        rod(o-side*.045,o+side*.045,.020,chrome,METAL,8)
        for k in range(14):
            q=k*2*pi/14;rod(o+side*(.02 if k%2 else -.02),o+(u*cos(q)+up*sin(q))*(R_-.045),.0022,chrome,METAL,3)
        pipe([o+u*(R_+.022)*cos(q)+up*(R_+.022)*sin(q) for q in np.linspace(.55,2.9,14)],.013,paint,PLAIN,6)
    wheel(hub,(1,0,0));wheel(tip,(cos(turn),sin(turn),0))
    crank=(-.08,0,.29);seat=(-.24,0,.80);head=(.36,0,.84);neck=(.40,0,.66)
    for p,q,r in ((crank,seat,.016),(crank,neck,.017),((-.19,0,.62),(.385,0,.74),.015),(neck,head,.019),(hub,crank,.010),(hub,(-.20,0,.70),.009)):rod(p,q,r,paint,PLAIN,8)
    for s in (-.05,.05):rod((.395,s*.6,.68),(tip[0],s,R_),.011,paint,PLAIN,7)
    rod(seat,(-.27,0,.90),.012,chrome,METAL,7)
    ball((-.29,0,.93),(.135,.085,.035),(.16,.10,.07),PLAIN,12,6)
    bar=np.array([.34,0,.98]);c,s_=cos(turn),sin(turn)
    rod(head,bar,.012,chrome,METAL,7)
    pipe([bar+[c*q-s_*w,s_*q+c*w,z] for q,w,z in ((-.20,-.29,.05),(-.05,-.25,.06),(.05,-.12,.02),(.05,.12,.02),(-.05,.25,.06),(-.20,.29,.05))],.011,chrome,METAL,7)
    for w in (-.285,.285):rod(bar+[c*-.21-s_*w,s_*-.21+c*w,.05],bar+[c*-.10-s_*w*.95,s_*-.10+c*w*.95,.056],.016,black,PLAIN,8)
    ball(bar+[.07*c,.07*s_,-.12],(.04,.04,.04),chrome,METAL,10,6)
    pipe([(-.52,.0,.36),(-.62,0,.705),(-.30,0,.715)],.007,chrome,METAL,5)
    for w in (-.055,.055):rod((-.80,w,.715),(-.34,w,.715),.006,chrome,METAL,5)
    for q in np.linspace(-.78,-.36,6):rod((q,-.055,.715),(q,.055,.715),.005,chrome,METAL,4)
    for q in np.linspace(0,2*pi,3)[:2]:
        e=np.array([crank[0]+.165*cos(q+.6),.065*(1 if q<1 else -1),crank[2]+.165*sin(q+.6)]);rod((crank[0],e[1]*.8,crank[2]),e,.009,chrome,METAL,6);box(e+[0,.045*(1 if q<1 else -1),0],(.09,.07,.02),black)
    rod((crank[0],.04,crank[2]),(crank[0],.052,crank[2]),.092,(.30,.31,.31),PLAIN,18)
    rod((-.42,.05,.34),(-.36,.20,.0),.009,chrome,METAL,6);ball((-.86,0,.60),(.012,.03,.022),(.75,.10,.08),PLAIN,8,5)
    if basket:
        # Woven basket in front of the handlebars.
        o=bar+[c*.20,s_*.20,-.07]
        for z in np.linspace(-.12,.12,7):
            k=.80+.9*(z+.12);pipe([o+[c*.13*k*cos(q)-s_*.17*k*sin(q),s_*.13*k*cos(q)+c*.17*k*sin(q),z] for q in np.linspace(0,2*pi,17)],.011,shade((.62,.46,.27),rng.uniform(.85,1.1)),PLAIN,5)
        for q in np.linspace(0,2*pi,14)[:-1]:rod(o+[c*.104*cos(q)-s_*.136*sin(q),s_*.104*cos(q)+c*.136*sin(q),-.12],o+[c*.132*cos(q)-s_*.172*sin(q),s_*.132*cos(q)+c*.172*sin(q),.12],.007,(.50,.36,.20),PLAIN,4)
    spin(first,(0,0,0),(1,0,0),-lean)
def rack(rng,x,y,a):
    """Bent tubes set in the ground."""
    on(x,y,a)
    for k in range(5):
        q=k*.62;h=float(ground(*V((q,0,0))[:2]))-mesh.P[2]
        pipe([(q,-.36,h-.1),(q,-.36,h+.62),(q,-.30,h+.76),(q,-.16,h+.82),(q,.16,h+.82),(q,.30,h+.76),(q,.36,h+.62),(q,.36,h-.1)],.024,ZINC,METAL,9)
def cloth(rng,x,y,a,w,d,rect,thick=.012,fold=None,ruck=.022):
    """A towel that follows the ground, with folds and one corner turned over."""
    nx,ny=30,18;seed=rng.randrange(999)
    i,j=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1));u=(i-.5)*w;v=(j-.5)*d
    v=v+.030*np.sin(i*7+seed)+.012*np.sin(i*17+seed*2);u=u+.022*np.sin(j*6+seed*1.3)
    lift=thick+ruck*np.maximum(0,fbm(u*4.6+seed,v*3.2,0,seed))*1.6+.010*np.sin(u*9+v*5+seed)**2
    def lay(u,v,lift):
        X=x+u*cos(a)-v*sin(a);Y=y+u*sin(a)+v*cos(a);return np.stack([X,Y,ground(X,Y)+lift],-1)
    transform(0,0,0)
    r=np.array(rect)/2048.
    base,start=len(vtx),len(tri);mesh.sheet(lay(u,v,lift),(1,1,1),SIGN,0)
    s=(r[0]+r[2]*i).ravel();t=(r[1]+r[3]*j).ravel()
    for k in range(len(s)):
        q=vtx[base+k];up=1 if q[6]>0 else -1
        vtx[base+k]=(*q[:3],uv(SIGN,s[k]),q[4]*up,q[5]*up,q[6]*up,t[k],*q[8:])
    if fold:
        # The corner beyond a slanting line lies on top of the rest.
        n=np.array([cos(fold[0]),sin(fold[0])]);turn(base,start,np.stack([u,v],-1).reshape(-1,2),n,fold[1],lay)
def turn(base,start,flat,n,line,lay):
    """Cuts a cloth along a line, so far from its middle in the direction n, and turns what lies beyond
    it over, on top of the rest."""
    q=flat@n-line;own=tri[start:];del tri[start:];cut={};over=[]
    def at(i,j):
        # The same new point for both triangles that share an edge.
        k=(min(i,j),max(i,j))
        if k not in cut:
            i,j=k;f=q[i]/(q[i]-q[j]);cut[k]=len(vtx);vtx.append(tuple(np.array(vtx[base+i])*(1-f)+np.array(vtx[base+j])*f));places.append(flat[i]*(1-f)+flat[j]*f)
        return cut[k]
    places=list(flat)
    for t in own:
        far=[q[i-base]>0 for i in t]
        for side,to in ((False,tri),(True,over)):
            ring=[]
            for k in range(3):
                i,j=t[k]-base,t[(k+1)%3]-base
                if far[k]==side:ring.append(i+base)
                if far[k]!=far[(k+1)%3]:ring.append(at(i,j))
            to.extend([ring[0],ring[k],ring[k+1]] for k in range(1,len(ring)-1))
    # What is turned over gets points of its own, cut finer, so that it can follow what it lies on.
    under=solid(((start,len(tri)),));new={};places=np.array(places)
    def point(w):
        k=tuple(sorted((i,round(f,4)) for i,f in w if f>0))
        if k not in new:new[k]=(len(new),sum(places[i-base]*f for i,f in w),sum(np.array(vtx[i])*f for i,f in w))
        return new[k][0]
    fine=3;faces=[]
    for t in over:
        g={(i,j):point(((t[0],(fine-i-j)/fine),(t[1],i/fine),(t[2],j/fine))) for i in range(fine+1) for j in range(fine+1-i)}
        faces+=[(g[i,j],g[i+1,j],g[i,j+1]) for i in range(fine) for j in range(fine-i)]+[(g[i+1,j],g[i+1,j+1],g[i,j+1]) for i in range(fine) for j in range(fine-i-1)]
    _,p,rows=zip(*new.values());p=np.array(p);rows=np.array(rows);f=np.array(faces)
    beyond=np.maximum(0,p@n-line);u,v=(p-2*beyond[:,None]*n).T;P=lay(u,v,0*u)
    # A soft roll along the fold, and then its own weight on every wrinkle below.
    def height(X,Y):
        hit=under.ray_cast(Vector((X,Y,9.)),Vector((0,0,-1.)))[0];return hit[2] if hit else None
    # Felt for a little inside the fold, since a ray along the very edge may miss.
    below=np.array([h if (h:=height(*q)) is not None else z+.012 for *q,z in lay(u-.004*n[0],v-.004*n[1],0*u)]);links=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0)
    rest=below-P[:,2];soft=rest.copy()
    for pass_ in range(9):
        total,count=soft.copy(),np.ones(len(soft))
        for k in (0,1):np.add.at(total,links[:,k],soft[links[:,1-k]]);np.add.at(count,links[:,k],1)
        # Up onto the wrinkles first, then even.
        soft=np.maximum(rest,total/count) if pass_<5 else total/count
    P[:,2]+=rest+(soft-rest)*smooth(0,.05,beyond)+.017*(1-np.exp(-beyond/.05))
    N=np.zeros_like(P);c=np.cross(P[f[:,1]]-P[f[:,0]],P[f[:,2]]-P[f[:,0]]);c*=np.sign(c[:,2:]+1e-12)
    for k in range(3):np.add.at(N,f[:,k],c)
    N/=np.maximum(1e-12,np.linalg.norm(N,axis=1,keepdims=True));first=len(vtx);rows[:,:3]=P;rows[:,4:7]=N
    vtx.extend(map(tuple,rows.tolist()));tri.extend((f+first).tolist())
def hang(rng):
    """A towel over the wall by the yard, to dry."""
    place(-3.44,.95);r=np.array((0,1792,512,256))/2048.;nx,ny=34,12
    rows=[]
    for i in range(nx+1):
        q=(i/nx-.5)*1.42;edge=.285;side=np.sign(q);d=abs(q)
        row=[]
        for j in range(ny+1):
            v=(j/ny-.5)*.72;wave=.012*sin(v*17+q*2)+.007*sin(v*31)
            if d<edge:row.append((q,v,.452+.004*sin(v*13)))
            else:row.append((side*(edge+.010+wave*min(1,(d-edge)*5)+.02*(d-edge)),v*(1-.04*(d-edge)),.452-(d-edge)))
        rows.append(row)
    base=len(vtx);mesh.sheet(np.array(rows),(1,1,1),SIGN,0,flip=True)
    for k in range(len(vtx)-base):
        i,j=divmod(k,ny+1);q=vtx[base+k];vtx[base+k]=(*q[:3],uv(SIGN,r[0]+r[2]*i/nx),*q[4:7],r[1]+r[3]*j/ny,*q[8:])
def sandal(x,y,a,c,s):
    on(x,y,a,.006)
    out=[(.055*(1+.18*sin(q*1.0+.6*s))*cos(q),.135*sin(q)) for q in np.linspace(0,2*pi,18,endpoint=False)]
    pts=np.array([[(p[0],p[1],z) for p in out] for z in (0,.018)]);mesh.sheet(pts,shade(c,.7),PLAIN,0,wrap=True)
    base=len(vtx);[push((p[0],p[1],.018),(0,0,1),c,PLAIN,0) for p in out];tri.extend([[base,base+k,base+k+1] for k in range(1,17)])
    pipe([(-.05,.02,.02),(-.022,.052,.052),(0,.085,.022)],.008,shade(c,.45),PLAIN,5);pipe([(.05,.02,.02),(.022,.052,.052),(0,.085,.022)],.008,shade(c,.45),PLAIN,5)
def bag(rng,x,y,a,c,rect=None):
    """A soft tote that has slumped a little."""
    on(x,y,a);q=np.linspace(0,2*pi,26,endpoint=False);seed=rng.randrange(99)
    rows=[]
    for h,g in ((0,.92),(.03,1.0),(.12,1.02),(.22,.96),(.30,.90),(.335,.93),(.330,.86),(.22,.80)):
        k=1+.05*np.sin(q*3+h*20+seed);p=4
        r=1/(np.abs(np.cos(q))**p+np.abs(np.sin(q))**p)**(1/p)
        rows.append(np.stack([.23*g*r*np.cos(q)*k,.105*g*r*np.sin(q)*k,h+.018*np.sin(q*2+seed)*(h>.2)],-1))
    first=len(vtx);mesh.sheet(np.array(rows),c,SIGN,0,wrap=True);mesh.clad(first,26,WEAVE,7)
    # A sewn hem, and seams at both ends.
    for k in range(first,len(vtx)):
        j,i=divmod(k-first,26)
        if j in (4,5) or i in (0,13):v=vtx[k];vtx[k]=(*v[:8],*(e*.74 for e in v[8:11]),v[11])
    # One handle stands up, the other has fallen over the side.
    pipe([(.09*cos(q)*(1+.12*sin(q)),-.10+.012*sin(2*q),.30+.165*sin(q)) for q in np.linspace(0,pi,13)],.0065,shade(c,.62),PLAIN,6)
    pipe([(.09*cos(q)*(1+.10*sin(q)),.100+.050*sin(q),.315-.115*sin(q)+.030*sin(2*q)**2) for q in np.linspace(0,pi,13)],.0065,shade(c,.62),PLAIN,6)
    # A rolled towel sticks up.
    first=len(vtx);pipe([(-.15,.01,.23),(-.07,0,.292),(.05,-.01,.306),(.15,0,.26)],.050,(1,1,1),SIGN,14);mesh.clad(first,14,(512,1792,512,256) if c[0]<.5 else (0,1792,512,256),3)
def chair(rng,x,y,a,rect):
    """A low folding beach chair with striped canvas."""
    on(x,y,a);wood=(1.15,.95,.72);first=len(vtx)
    for s in (-.27,.27):
        board((s,.42,.0),(s,-.44,.80),.045,.024,(0,.7,.7),wood,rng);board((s*.88,-.46,.0),(s*.88,.40,.38),.045,.024,(0,-.5,.8),wood,rng)
        board((s*1.06,.30,.42),(s*1.06,-.26,.50),.05,.022,(1,0,0),wood,rng);rod((s*1.04,.24,.17),(s*1.04,.26,.42),.009,ZINC,METAL,6)
    for p in ((-.27,.27,-.43,.79),(-.24,.24,.38,.37),(-.24,.24,-.44,.02),(-.27,.27,.40,.02)):rod((p[0],p[2],p[3]),(p[1],p[2],p[3]),.013,(.70,.56,.38),PLAIN,8)
    r=np.array(rect)/2048.;base=len(vtx)
    path=np.array([(-.43,.78),(-.37,.60),(-.29,.44),(-.19,.31),(-.06,.245),(.08,.25),(.22,.30),(.38,.365)])
    pts=np.array([[(x_,p[0],p[1]-.02*(1-(x_/.25)**2)) for x_ in np.linspace(-.25,.25,9)] for p in path])
    mesh.sheet(pts,(1,1,1),SIGN,0)
    for k in range(len(vtx)-base):
        j,i=divmod(k,9);q=vtx[base+k];up=1 if q[6]>0 else -1
        vtx[base+k]=(*q[:3],uv(SIGN,r[0]+r[2]*i/8),q[4]*up,q[5]*up,q[6]*up,r[1]+r[3]*j/7,*q[8:])
    # All four feet rest on the sloping sand.
    front,back=[float(ground(*V((0,q,0))[:2])) for q in (.42,-.46)];mesh.spin(first,(0,0,0),(1,0,0),math.atan2(front-back,.88))
CAMP=(3.55,-.55);CHAIRS=((CAMP[0]+1.45,CAMP[1]+.42,-.10),(CAMP[0]+2.40,CAMP[1]+.30,.14))
def shaded(count):
    """Shades the siblings' blanket as if the sweatshirt were not on it. What the sweatshirt takes
    from it is in a copy of the cloth there, which goes away together with it. The blanket itself
    lies 2 mm lower under that copy."""
    (v,t,v_,t_),=BLANKET;heap=PROPS['sweatshirt'][1][0];raw=vtx[v:v_]
    def bake(tree):
        vtx[v:v_]=raw;occlude(v,v_,tree,count);return vtx[v:v_]
    dark=bake(solid());light=bake(solid(((0,heap[0]),(heap[1],None))));part=[q for q in tri[t:t_] if min(dark[i-v][8]/light[i-v][8] for i in q)<.99]
    rim={i for q in tri[t:t_] if q not in part for i in q}
    def lay():
        first,name=len(tri),{}
        with named('sweatshirt'):
            for q in part:
                for i in q:
                    if i not in name:name[i]=len(vtx);p=dark[i-v];vtx.append(p)
                tri.append([name[i] for i in q])
        for i in name:
            if i not in rim:p=vtx[i];vtx[i]=(*(p[k]-.002*p[k+4]*(1 if p[6]>0 else -1) for k in range(3)),*p[3:])
        TODAY.append((first,len(tri)))
        soften(heap,((t,t_),heap))
    return lay
def soften(heap,around,reach=.16,count=72,floor=.30):
    """Gives a soft thing with fine folds its own shade again, from short rays that start close to the
    cloth, and spreads it over a finger's breadth, so that no speckle is left of the few rays."""
    tree=solid(around);own=np.unique(np.array(tri[heap[0]:heap[1]]));v=np.array([vtx[i] for i in own]);p,n=v[:,:3],v[:,4:7];fan=rays(count);open_=np.zeros(len(v))
    for i in range(len(v)):
        o=Vector(p[i]+n[i]*.0035)
        for d in fan@frame(n[i]).T:hit=tree.ray_cast(o,Vector(d),reach)[3];open_[i]+=1. if hit is None else .75*(hit/reach)**1.2
    open_/=count;near=KDTree(len(v));[near.insert(q,i) for i,q in enumerate(p)];near.balance();even=np.zeros(len(v))
    for i in range(len(v)):
        j,d=zip(*((j,d) for _,j,d in near.find_range(p[i],.011)));j=np.array(j);w=np.exp(-(np.array(d)/.006)**2)*np.maximum(.001,n[j]@n[i])**2;even[i]=w@open_[j]/w.sum()
    for i,q,a in zip(own,v,even):
        bare=PLAINLY[tuple(np.round(q[:3],5))];s=math.sqrt(floor+(1-floor)*a);vtx[i]=(*vtx[i][:8],*(c*s for c in bare),vtx[i][11])
PLAINLY={}
def between(n,t):
    """Weights that read a smooth curve through n points at the places t."""
    t=np.clip(np.asarray(t,float),0,n-1);i=np.minimum(t.astype(int),n-2);f=t-i;W=np.zeros((len(t),n));k=np.arange(len(t))
    for o,w in zip((-1,0,1,2),((-f+2*f*f-f**3)/2,(2-5*f*f+3*f**3)/2,(f+4*f*f-3*f**3)/2,(f**3-f*f)/2)):
        j=i+o;np.add.at(W,(k,np.clip(j,0,n-1)),w*np.where(j<0,2,np.where(j>n-1,2,1)))
        # Beyond the ends the curve runs straight on.
        np.add.at(W,(k,np.where(j<0,1,np.where(j>n-1,n-2,0))),np.where((j<0)|(j>n-1),-w,0))
    return W
def sweatshirt(x,y,a):
    """Elin's, as heap.py has let it fall, on its back with the hood towards a. One sleeve is drawn
    halfway into itself and the other all the way in, so that only its armhole is left."""
    (_,t,_,t_),=BLANKET;under=solid(((t,t_),))
    lies=np.load(Path(__file__).with_name('heap.npz'));up=np.array([cos(a),sin(a)]);side=np.array([-up[1],up[0]])
    def place(q):
        q=q/20000.;o=np.array([x,y])+(q[...,1:2]-.40)*up+q[...,:1]*side;z=np.array([under.ray_cast(Vector((*k,9.)),Vector((0,0,-1.)))[0][2] for k in o.reshape(-1,2)]).reshape(q.shape[:2])
        return np.concatenate([o,(z+q[...,2]+.002)[...,None]],-1)
    front,back,hood=[place(lies[k].astype(float)) for k in ('front','back','hood')];sleeves=[[place(q) for q in s] for s in lies['sleeves'].astype(float)]
    transform(0,0,0);start,first=len(tri),len(vtx);grey=np.array(GREY);low=4
    def at(G,r,c):return np.einsum('ki,ijv,kj->kv',between(len(G),r),G,between(G.shape[1],c))
    def facing(G,way,r,c,e=.12):
        n=np.cross(at(G,np.asarray(r)+e,c)-at(G,np.asarray(r)-e,c),at(G,r,np.asarray(c)+e)-at(G,r,np.asarray(c)-e))*way;return n/np.maximum(1e-12,np.linalg.norm(n,axis=1,keepdims=True))
    def piece(G,way,r,c,lift=0.,rib=False,inside=True,tone=1.):
        """Part of a panel, finer than it was sewn, and the wrong side of the cloth behind it."""
        q=np.einsum('ri,ijv,cj->rcv',between(len(G),r),G,between(G.shape[1],c));du=np.gradient(q,axis=1);dv=np.gradient(q,axis=0);n=np.cross(dv,du)*way;m=np.linalg.norm(n,axis=2)
        # Where the cloth is folded to nothing, the points around tell which way it faces.
        for j,i in np.argwhere(m<1e-3*np.median(m)):n[j,i]=n[max(0,j-1):j+2,max(0,i-1):i+2].sum((0,1))
        n/=np.maximum(1e-12,np.linalg.norm(n,axis=2,keepdims=True))
        k=1+.09*(noise(np.asarray(c)[None]*2.9,np.asarray(r)[:,None]*2.9,0,way+5)-.5)+.10*(noise(np.asarray(c)[None]*.5,np.asarray(r)[:,None]*.5,3,way+5)-.5);out=n;q=q+n*np.asarray(lift)[...,None]
        if rib:
            # Three cords of knit to every two cells, with deep valleys between them.
            w=np.asarray(c)*3*pi;d=du/np.maximum(1e-9,np.linalg.norm(du,axis=2,keepdims=True));k=k*(.86+.15*np.cos(w));out=n+d*(np.sin(w)*.45)[None,:,None];out/=np.linalg.norm(out,axis=2,keepdims=True);q=q+n*(np.cos(w)*.0010)[None,:,None]
        mesh.grid(q,out,grey*(k*tone)[...,None],PLAIN,0)
        if inside:mesh.grid(q-n*.0030,-n,grey*(k*tone*1.03)[...,None],PLAIN,0)
    def steps(a,b,fine):return np.linspace(a,b,round((b-a)*fine)+1)
    def seam(G,way,r,c,R=.0011,tone=.62,lift=.0004,n=3):pipe(at(G,r,c)+facing(G,way,r,c)*lift,R,tuple(grey*tone),PLAIN,n)
    rows,cols=front.shape[0]-1,front.shape[1]-1
    for G,way in ((front,1),(back,-1)):
        piece(G,way,steps(0,low,1),steps(0,cols,6),rib=True);piece(G,way,steps(low,rows,1.5),steps(0,cols,1.5))
        c=steps(0,cols,1);seam(G,way,0*c,c,.0024,.92,-.0015,5);seam(G,way,0*c+low,c,.0016,.55,.0002)
    for k,s in enumerate(sleeves):
        for G,way in zip(s,((-1,1) if k==0 else (1,-1))):
            r,c=G.shape[0]-1,G.shape[1]-1;piece(G,way,steps(0,r,1.5),steps(0,c,1.5),inside=False);q=steps(0,r,1);seam(G,way,q,0*q+.05,.0016,.55,.0002);seam(G,way,q,0*q+.75,.0009,.72)
    r,c=hood.shape[0]-1,hood.shape[1]-1;piece(hood,1,steps(0,r,2),steps(0,c,2));q=steps(0,r,2)
    for e,m in ((0,1.35),(c,c-1.35)):seam(hood,1,q,0*q+e,.0034,1.,-.0015,6);seam(hood,1,q,0*q+m,.0010,.66)
    # The pocket on the front, with its two slanting openings.
    r=np.linspace(low+.6,low+11.4,23);half=np.interp(r,(low+.6,low+4.2,low+11.4),(10.6,10.6,6.6));mid=cols/2;u=np.linspace(-1,1,41)
    R=np.repeat(r[:,None],41,1);C=mid+half[:,None]*u[None];q=at(front,R.ravel(),C.ravel());n=facing(front,1,R.ravel(),C.ravel());rim=np.minimum(np.minimum((1-abs(u))[None]*half[:,None],R-r[0]),r[-1]-R);q=(q+n*(.0012+.0050*smooth(0,.7,rim.ravel()))[:,None]).reshape(23,41,3)
    d=np.cross(np.gradient(q,axis=0),np.gradient(q,axis=1));d/=np.linalg.norm(d,axis=2,keepdims=True);mesh.grid(q,d,grey*(1.02-.30*(1-smooth(0,.5,rim)))[...,None],PLAIN,0)
    for s in (-1,1):q=np.linspace(low+4.2,low+11.4,17);seam(front,1,q,mid+s*(np.interp(q,(low+4.2,low+11.4),(10.6,6.6))+.12),.0022,.42,.0006);seam(front,1,q,mid+s*(np.interp(q,(low+4.2,low+11.4),(10.6,6.6))-1.5),.0009,.70,.0062)
    # The cord comes out of the hem of the hood on both sides.
    for s,far,out in ((-1,9.6,2.6),(1,12.4,.8)):
        q=np.linspace(0,1,22);R=rows-.2-far*q;C=mid+s*(.9+out*q+.55*np.sin(q*7+s));p=at(front,R,C)+facing(front,1,R,C)*(.0036+.0052*(R<low+11.4))[:,None];pipe(p,.0025,tuple(grey*1.08),PLAIN,6);ball(p[-1],(.0040,.0040,.0040),tuple(grey*.95),PLAIN,8,5)
    seen(start,first)
def seen(start,first):
    """Leaves out what no eye above the ground can see of what was built last."""
    tree=solid(((start,len(tri)),));f=np.array(tri[start:]);v=np.array([q[:7] for q in vtx[first:]]);n=v[:,4:7];look=[d for d in rays(90) if d[2]>.14];free=np.zeros(len(v),bool)
    for i in range(len(v)):
        o=v[i,:3]+n[i]*.0015
        for d in look:
            if d@n[i]>.02 and tree.ray_cast(Vector(o+d*.0008),Vector(d),1.)[0] is None:free[i]=True;break
    keep=free[f-first].any(1);print('sweatshirt',len(f),'triangles,',int(keep.sum()),'to be seen')
    used,back=np.unique(f[keep],return_inverse=True);rows=[vtx[i] for i in used];del vtx[first:];del tri[start:]
    vtx.extend(rows);tri.extend((back.reshape(-1,3)+first).tolist());PLAINLY.update({tuple(np.round(q[:3],5)):q[8:11] for q in rows})
def camp(rng):
    """Where the player and Elin have their things: blanket, chairs, speaker, sweatshirt."""
    (x,y),a=CAMP,.16
    with named('camp'):
        first=len(vtx),len(tri);cloth(rng,x,y,a,2.0,1.6,(1536,1216,512,512),.014,(-2.4,.86),.030);BLANKET.append((*first,len(vtx),len(tri)))
    with named('chairs'):
        for x_,y_,a_ in CHAIRS:chair(rng,x_,y_,a_,(1024,1792,512,256))
    with named('camp'):
        on(x-.45,y+.28,.5,.03)
        # Bluetooth speaker, a rounded cylinder with a cloth grille.
        rod((-.10,0,.045),(.10,0,.045),.044,(.13,.26,.30),PLAIN,18)
        for s in (-1,1):rod((s*.10,0,.045),(s*.112,0,.045),.044,(.86,.36,.12),PLAIN,18,.036)
        pipe([(-.09,.0,.088),(-.05,.02,.11),(.05,.02,.11),(.09,0,.088)],.005,(.86,.36,.12),PLAIN,5)
    with named('sweatshirt'):sweatshirt(x+.42,y-.30,.62)
    with named('camp'):
        bag(rng,x-1.30,y-.62,.4,(.20,.30,.36))
        sandal(x-1.25,y+.35,.3,(.24,.38,.44),1);sandal(x-1.12,y+.38,.1,(.24,.38,.44),-1)
def barrier(rng,x,y,a):
    """The gate on the road in: a counterweighted steel bar."""
    on(x,y,a)
    for s in (-1.9,1.9):
        h=float(ground(*V((s,0,0))[:2]))-mesh.P[2];box((s,0,h+.48),(.12,.12,1.1),(.30,.33,.33));rod((s,0,h-.05),(s,0,h+.05),.18,(.5,.49,.46),GRANITE,14)
    first=len(tri)
    with named('bar'):bar()
    EARLIER.append((first,len(tri)))
def bar():
    """Closed until somebody runs up to meet the ambulance. ambulance.py builds it once more, raised."""
    for k in range(9):rod((-1.9+k*.4222,0,.95),(-1.9+(k+1)*.4222,0,.95),.045,(.90,.74,.12) if k%2 else (.12,.12,.12),PLAIN,12)
    box((-2.32,0,.95),(.42,.22,.30),(.30,.33,.33));rod((-1.95,0,.95),(-2.2,0,.95),.045,(.12,.12,.12),PLAIN,10)
    rod((.2,.052,.95),(.2,.060,.95),.17,(.93,.92,.88),PLAIN,22);rod((.2,.060,.95),(.2,.064,.95),.125,(.78,.12,.10),PLAIN,22);box((.2,.066,.95),(.19,.006,.045),(.93,.92,.88))
def hut(rng,x,y,a):
    """Changing hut in the same red as the kiosk."""
    import kiosk
    on(x,y,a,.02);W,D,H=1.25,1.6,2.12;top=lambda u:H
    # A low footing takes up the slope.
    for s in (-1,1):
        box((0,s*(D/2-.07),-.10),(2*W-.06,.14,.44),(.50,.485,.45),GRANITE,3);box((s*(W-.07),0,-.10),(.14,D-.06,.44),(.50,.485,.45),GRANITE,3)
    for o,t,n,l in (((W,D/2),(-1,0),(0,1),2*W),((-W,D/2),(0,-1),(-1,0),D),((W,-D/2),(0,1),(1,0),D),((-W,-D/2),(1,0),(0,-1),2*W)):
        kiosk.cladding(o,t,n,l,top,rng,[(.18,1.0,.2,1.95),(1.5,2.32,.2,1.95)] if n==(0,1) else (),.10)
    for c in (-.66,.66):
        for k in range(5):kiosk.plank((c-.33+k*.164,D/2-.02,.12),(c-.33+k*.164,D/2-.02,1.94),.158,.03,(1,0,0),rng,kiosk.GREEN,TIMBER)
        for s in (-.43,.43):kiosk.plank((c+s,D/2+.036,.10),(c+s,D/2+.036,2.0),.07,.026,(1,0,0),rng)
        kiosk.plank((c-.47,D/2+.038,1.99),(c+.47,D/2+.038,1.99),.09,.028,(0,0,1),rng)
        rod((c+.24,D/2+.0,1.02),(c+.24,D/2+.05,1.02),.018,ZINC,METAL,8)
    for sx in (-1,1):
        for s in (-1,1):kiosk.plank((sx*(W-.04),s*(D/2+.036),.08),(sx*(W-.04),s*(D/2+.036),H),.10,.024,(1,0,0),rng);kiosk.plank((sx*(W+.034),s*(D/2-.05),.08),(sx*(W+.034),s*(D/2-.05),H),.10,.024,(0,1,0),rng)
    n=np.array([0,-.24,1])/math.hypot(.24,1)
    for k in range(13):
        x_=-W-.22+k*(2*W+.44)/12
        board((x_,-D/2-.28,H+.02-.0),(x_,D/2+.34,H+.02+.24*(D+.62)),.235,.022,(1,0,0),(.42,.44,.42),rng,PLAIN);rod((x_,-D/2-.28,H+.035),(x_,D/2+.34,H+.035+.24*(D+.62)),.022,(.42,.44,.42),PLAIN,6)
    for s in (-1,1):
        pts=[(s*(W-.01),-D/2,H-.02),(s*(W-.01),D/2,H-.02),(s*(W-.01),D/2,H+.02+.24*(D+.28)),(s*(W-.01),-D/2,H+.02+.24*.28)];quad(pts if s>0 else pts[::-1],shade(kiosk.RED,.9),TIMBER)
        kiosk.plank((s*(W+.22),-D/2-.30,H+.0),(s*(W+.22),D/2+.36,H+.24*(D+.66)),.13,.022,(0,0,1),rng)
    quad([(-W,D/2+.01,H),(W,D/2+.01,H),(W,D/2+.01,H+.24*(D+.30)),(-W,D/2+.01,H+.24*(D+.30))][::-1],shade(kiosk.RED,.9),TIMBER)
def build(rng):
    # Benches look out over the lake from the edge of the grass, with their backs to the path.
    bench(rng,-3.7,-2.35,.06);bench(rng,4.9,-2.75,-.05);bench(rng,9.6,-2.3,.10)
    # Tables stand on the grass between hatch, path and road.
    table(rng,-8.1,-9.1,.30);table(rng,-4.4,-10.5,.32)
    sign(rng,-1.75,-2.3,pi+.10)
    # Bicycles by the road, before the grass begins.
    a=-.10;rack(rng,-.35,-8.9,a)
    for k,(paint,basket,lean,turn) in enumerate((((.13,.27,.36),True,.09,.38),((.62,.12,.10),False,-.07,-.30),((.88,.86,.76),True,.10,.22))):
        bicycle(-.35+k*1.24+.17,-8.9-.05-k*.12,a+pi/2+.04*k,paint,rng,basket,lean,turn)
    from kiosk import bin
    on(1.35,-3.0);bin(rng)
    # Towels where bathers left them a moment ago.
    first=len(tri)
    with named('towels'):leftovers(rng,-8.1,-9.1,.30)
    with named('towels'):towels(rng)
    hang(rng)
    camp(rng)
    TODAY.append((first,len(tri)))
    barrier(rng,*GATE);hut(rng,9.2,-8.2,-.12)
def towels(rng):
    cloth(rng,-4.75,-.35,.34,1.55,.78,(0,1792,512,256),.012,(.9,.72));bag(rng,-4.80,-.10,1.0,(.80,.62,.30));sandal(-5.55,-.62,.7,(.72,.24,.18),1);sandal(-5.42,-.72,.5,(.72,.24,.18),-1)
    cloth(rng,-2.75,-.55,1.22,1.5,.75,(512,1792,512,256),.012,(2.2,.70))
