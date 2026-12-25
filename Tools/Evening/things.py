"""What has changed on the beach half an hour after the ambulance left: two vans on the grass, the
bathers' things moved up from the sand, cups along the counter, the siblings' chairs folded, the bar
across the road raised, the marks in the sand where the man lay, and the road home.

pier.py calls build() when everything else is finished and shaded. Every thing is extra: the game
shows it only when `PierShot.props` names it. The ones that stand on the ground bring a piece of it
along, laid just above the ground that is always there, with their own shade and marks in it.
"""
import math, random
from math import sin, cos, pi
import numpy as np
from mathutils import Vector
import mesh, furniture, ambulance, vans, shore, roadside
from mesh import *
from shore import ground, place, yard, KIOSK, TURN
from furniture import on, named, ZINC, WEAVE
PAPER=(.93,.91,.84);BAND=(.74,.22,.17);COFFEE=(.20,.105,.055);CANVAS=(1024,1792,512,256);BLUE=(0,1792,512,256);ORANGE=(512,1792,512,256)
WRAPPER=(257,2401,94,62)
# Where the vans stand: place and turn. A turn of 0 faces the lake.
POLICE=(6.40,-6.05,-.85);RESCUE=(3.75,-11.10,-.85)
# The way each of them came: down the road, then in a wide bend over the grass behind the bicycles.
def ahead(p,y,x=0.):return p[0]+x*cos(p[2])-y*sin(p[2]),p[1]+x*sin(p[2])+y*cos(p[2])
def lane(p,way,axle):return ambulance.bend([*way,ahead(p,axle),ahead(p,axle+3.2)],12)
OFF=[(2.6,-20.2),(1.75,-18.2),(1.02,-16.3)]
LANES=((lane(POLICE,[*OFF,(1.0,-14.4),(1.85,-12.7),(3.25,-11.1),(4.15,-9.4),ahead(POLICE,-2.6)],-1.45),.795),(lane(RESCUE,[*OFF,(1.10,-14.6),ahead(RESCUE,-3.0)],-1.42),.830))
def far(x,y,line):
    """How far each point is from a line. Nothing is near it beyond its ends."""
    q=np.asarray(line,float)[:,:2];best=np.full(np.shape(x),1e9);past=np.zeros(np.shape(x),bool);last=len(q)-2
    for i,(a,b) in enumerate(zip(q,q[1:])):
        d=b-a;L=d@d
        if L<1e-9:continue
        u=((x-a[0])*d[0]+(y-a[1])*d[1])/L;t=np.clip(u,0,1);r=np.hypot(x-a[0]-t*d[0],y-a[1]-t*d[1]);k=r<best
        best=np.where(k,r,best);past=np.where(k,(i==0)&(u<0)|(i==last)&(u>1),past)
    return np.where(past,9.,best)
def earth(soil,name,weight,fine,lift,height=None,cover=None,shade=None,clear=False):
    """A piece of the ground once more, just above itself.

    `weight` is 1 inside and falls to 0 at the rim, `fine` how long an edge may be, `height` what is
    pressed into it, `cover` changes its colours and shade, `shade` the triangles that darken it,
    with how far and how many rays. `clear` leaves out what the things of today take from the sky."""
    T=np.array(tri[soil[0]:soil[1]]);low=T.min();V=np.array(vtx[low:T.max()+1]);Q=V[T-low];mid=Q.mean(1)
    near=np.concatenate([Q,mid[:,None]],1);keep=(weight(near[...,0],near[...,1])>0).any(1);Q=Q[keep]
    long=np.linalg.norm(Q[:,[1,2,0],:2]-Q[:,:,:2],axis=2).max(1);cuts=np.clip(np.ceil(long/fine(Q[:,:,0].mean(1),Q[:,:,1].mean(1))),1,14).astype(int)
    points=[];faces=[];at=0
    for n in np.unique(cuts):
        q=Q[cuts==n];ij=[(i,j) for i in range(n+1) for j in range(n+1-i)];where={k:m for m,k in enumerate(ij)}
        w=np.array([((n-i-j)/n,i/n,j/n) for i,j in ij]);points.append(np.einsum('kc,tcv->tkv',w,q).reshape(-1,12))
        f=[(where[i,j],where[i+1,j],where[i,j+1]) for i in range(n) for j in range(n-i)]+[(where[i+1,j],where[i+1,j+1],where[i,j+1]) for i in range(n) for j in range(n-i-1)]
        faces.append((np.arange(len(q))[:,None,None]*len(ij)+np.array(f)[None]+at).reshape(-1,3));at+=len(q)*len(ij)
    v=np.concatenate(points);f=np.concatenate(faces)
    _,one,back=np.unique(np.round(v[:,:2]*2000).astype(np.int64),axis=0,return_index=True,return_inverse=True);v=v[one];f=back.reshape(-1)[f]
    x,y=v[:,0].copy(),v[:,1].copy();w=weight(x,y);inside=w[f].max(1)>0;f=f[inside]
    if height is not None:
        e=.012;h=height(x,y);v[:,2]+=h*w;v[:,4:6]-=(np.stack([height(x+e,y)-h,height(x,y+e)-h],-1)/e*w[:,None])*.9;v[:,4:7]/=np.linalg.norm(v[:,4:7],axis=1,keepdims=True)
    v[:,2]+=lift*(1.4*np.minimum(1,w)-.4)
    if cover:cover(v,x,y,w)
    used,back=np.unique(f,return_inverse=True);v=v[used];w=w[used];first,start=len(vtx),len(tri)
    vtx.extend(map(tuple,v.tolist()));tri.extend((back.reshape(-1,3)+first).tolist())
    if clear:
        sky,today=clear;keep=np.array([vtx[i][7] for i in range(first,len(vtx))])
        mesh.settle(first,len(vtx),sky,today,24)
        for i,k in zip(range(first,len(vtx)),keep):q=vtx[i];vtx[i]=(*q[:7],q[7]*k,*q[8:])
    if shade:
        tree,deep,count=shade;fan=[Vector(d) for d in rays(count)]
        for i in range(first,len(vtx)):
            q=vtx[i];o=Vector((q[0],q[1],q[2]+.012));total=0.
            for d in fan:hit=tree.ray_cast(o,d,deep);total+=1. if hit[0] is None else (hit[3]/deep)**1.2*.7
            vtx[i]=(*q[:7],q[7]*(1-.80*(1-total/count)*float(smooth(.30,.85,w[i-first]))),*q[8:])
    furniture.PROPS.setdefault(name,(True,[]))[1].append((start,len(tri)));return len(tri)-start
def standing(make,rng,p,feet):
    """Builds a thing at its place and settles it on its feet."""
    first,t=len(vtx),len(tri);on(*p);make(rng);ambulance.seat(first,feet,NOTHING);return t,len(tri)
NOTHING=type('Nothing',(),{'ray_cast':staticmethod(lambda *a:(None,))})
def oblong(p,wide,back,front,rim):
    """1 inside a rectangle that stands at p, falling to 0 over `rim` outside it."""
    def weight(x,y):
        u=(x-p[0])*cos(p[2])+(y-p[1])*sin(p[2]);v=-(x-p[0])*sin(p[2])+(y-p[1])*cos(p[2])
        return 1-np.clip(np.hypot(np.maximum(0,np.abs(u)-wide),np.maximum(0,np.maximum(back-v,v-front)))/rim,0,1)**2
    return weight
def fresh(y):
    """The marks of the tyres are lost on the gravel of the road."""
    return smooth(-17.6,-14.6,y)
def ruts(v,x,y,w):
    """Where wheels have rolled, the grass lies flat and shows the soil."""
    grass=v[:,8].copy()
    for line,half in LANES:
        r=far(x,y,line);u=np.abs(r-half);k=(1-smooth(.075,.15,u))*w*fresh(y)*(.55+.45*smooth(.35,.62,noise(x*2.3,y*2.3,0,71)))
        v[:,8]=np.minimum(v[:,8],grass*(1-.52*k));v[:,10]=np.maximum(v[:,10],np.minimum(1,.85*k*(grass>.3)));v[:,7]*=1-k*(.12+.22*np.minimum(1,2*grass)*(1-v[:,9]))
def pressed(x,y):
    h=np.zeros(np.shape(x))
    for line,half in LANES:
        r=far(x,y,line);u=np.abs(r-half);h=np.minimum(h,-.012*(1-smooth(.06,.13,u)))+.006*np.exp(-((u-.16)/.04)**2)
    return h*fresh(y)
def park(rng,soil,name,make,shape,p,lane,lift,quick):
    with ambulance.form(**shape):
        t=standing(make,rng,p,[(s*.80,a) for s in (-1,1) for a in shape['AXLES']]);long=-3.0,2.8
    furniture.PROPS.setdefault(name,(True,[]))[1].append(t);own=oblong(p,1.0,*long,1.0);line,half=lane
    def weight(x,y):return np.maximum(own(x,y),(1-np.clip((far(x,y,line)-half-.22)/.35,0,1)**2)*smooth(-18.6,-16.6,y))
    def fine(x,y):r=np.abs(far(x,y,line)-half);return np.where(r<.20,.13,.42)
    n=earth(soil,name,weight,fine,lift,pressed,ruts,(mesh.solid((t,)),1.5,18 if quick else 36));print(name,t[1]-t[0],'triangles, ground',n);return t
def cup(rng,h=.10,r=.040,used=.012):
    """A paper cup with a rolled rim, coffee dried along the inside."""
    q=np.linspace(0,2*pi,14,endpoint=False);base=r*.74;ring=lambda a,z:np.stack([a*np.cos(q),a*np.sin(q),np.full(14,z)],-1);R_=lambda z:base+(r-base)*z/h
    c=shade(PAPER,rng.uniform(.93,1.03));rows=[(base*.96,0,c),(base,.002,c),(R_(h*.30),h*.30,c),(R_(h*.302),h*.302,BAND),(R_(h*.56),h*.56,BAND),(R_(h*.562),h*.562,c),(r+.0022,h-.0005,c),(r+.0012,h+.0022,c),(r-.0012,h+.001,c),(R_(used+.016)-.0015,used+.016,shade(c,.74)),(R_(used+.004)-.0015,used+.004,(.42,.27,.16)),(R_(used)-.002,used,COFFEE),(.001,used,COFFEE)]
    mesh.sheet(np.array([ring(a,z) for a,z,_ in rows]),np.array([[k]*14 for *_,k in rows]),PLAIN,0,wrap=True)
def fallen(rng,p,a,h=.10,r=.040,dent=0.):
    """A cup on its side at p, its mouth towards a. `dent` is how far somebody has stepped on it."""
    first=len(vtx);cup(rng,h,r,.004);tilt=-math.atan2(r-r*.74,h)
    for i in range(first,len(vtx)):
        v=np.array(vtx[i]);q=mesh.R.T@(v[:3]-mesh.P);n=mesh.R.T@v[4:7]
        # Lying along x, resting on its rim and its foot.
        q=np.array([q[2]-h/2,q[1],-q[0]]);n=np.array([n[2],n[1],-n[0]]);c,s=cos(tilt),sin(tilt)
        q=np.array([q[0]*c+q[2]*s,q[1],-q[0]*s+q[2]*c+r*.87]);n=np.array([n[0]*c+n[2]*s,n[1],-n[0]*s+n[2]*c])
        if dent:q=q*[1,1+.45*dent,1-dent];n=n/[1,1+.45*dent,1-dent];n/=np.linalg.norm(n);q[2]+=.004*sin(q[0]*70+q[1]*40)+.004
        c,s=cos(a),sin(a);q=np.array([q[0]*c-q[1]*s,q[0]*s+q[1]*c,q[2]])+p;n=np.array([n[0]*c-n[1]*s,n[0]*s+n[1]*c,n[2]])
        vtx[i]=(*(mesh.R@q+mesh.P).tolist(),v[3],*(mesh.R@n).tolist(),*v[7:].tolist())
def cups(rng):
    """Along the counter and on the paving. People stood here and waited."""
    U=rng.uniform;top=1.0225
    def at(x,y,h=.10,r=.040,used=.012,z=0.):place(x,y,top+z,U(0,6));cup(rng,h,r,used)
    for x,y,h in ((1.43,.33,.10),(1.345,.40,.085),(.955,.37,.10),(.80,.235,.10),(.60,.385,.085),(.18,.405,.10),(-.03,.31,.10),(-.235,.395,.085),(-1.115,.40,.10),(-1.32,.27,.10)):at(x,y,h,.040 if h>.09 else .036,rng.choice((.010,.018,.030)))
    # One stands in another. Three have been knocked over.
    at(.80,.235,.10,.040,.012,.014)
    for x,y,a in ((.405,.33,2.1),(-.425,.27,-.5),(-1.235,.375,1.15)):place(x,y,top);fallen(rng,(0,0,0),a)
    # Rings that others have left, and what ran out of a fallen one.
    for x,y,r,gap in ((.70,.30,.0300,5.2),(.075,.345,.0297,6.9),(.095,.318,.0300,3.6),(-1.20,.225,.0297,4.7)):
        place(x,y,1.0214,U(0,6));q=np.linspace(0,gap,30);w=.0016+.0009*np.sin(q*2.3+x*9)
        first=len(vtx);mesh.sheet(np.array([[(k*cos(t),k*sin(t),0) for t,k in zip(q,r+e*w)] for e in (-1,1)]),(.36,.235,.145),PLAIN,0,flip=True)
        for i in range(first,len(vtx)):v=vtx[i];vtx[i]=(*v[:4],0.,0.,1.,*v[7:])
    place(.375,.392,1.0213);q=np.linspace(0,2*pi,22,endpoint=False);o=[(.040*cos(t)*(1+.22*sin(2*t+.4)+.12*sin(5*t)),.024*sin(t)*(1+.18*cos(3*t))) for t in q];first=len(vtx);[push((*p,0),(0,0,1),(.34,.215,.13),PLAIN,0) for p in o];tri.extend([[first,first+k,first+k+1] for k in range(1,21)])
    # Wooden stirrers and a crumpled napkin.
    for x,y,a in ((.31,.215,.5),(-.13,.235,2.2)):place(x,y,top+.001,a);box((0,0,.0008),(.11,.006,.0018),(.80,.66,.46))
    # On the ground: two standing against the wall, one lying, one that has been stepped on.
    for x,y,h in ((1.32,.235,.10),(1.215,.30,.085)):place(x,y,.0215,U(0,6));cup(rng,h,.040 if h>.09 else .036)
    place(.22,.72,.0215);fallen(rng,(0,0,0),.7);place(-.30,1.03,.0215);fallen(rng,(0,0,0),2.6,dent=.55)
    for x,y,z,s in ((-.53,.185,top,.030),(1.05,.62,.0215,.034)):
        place(x,y,z);first=len(vtx);ball((0,0,s*.62),(s,s*.86,s*.62),(.93,.92,.89),PLAIN,14,9)
        for i in range(first,len(vtx)):
            v=vtx[i];q=np.array(v[:3])-mesh.V((0,0,s*.62));k=1+.36*float(fbm(q[0]*60+x*9,q[1]*60,q[2]*60,5));vtx[i]=(*(mesh.V((0,0,s*.62))+q*k).tolist(),*v[3:])
def folded(rng):
    """The siblings' beach chairs, folded flat, leaning on the edge of the counter."""
    wood=(1.15,.95,.72);r=np.array(CANVAS)/2048.
    def one(x,y,turn,back):
        # Built standing upright: x across, y its thickness, z along the folded frame.
        place(x,y,.0195,turn);first=len(vtx)
        for s in (-1,1):
            board((s*.27,0,0),(s*.27,0,1.176),.045,.024,(0,1,0),wood,rng,seg=3);board((s*.238,.004,.10),(s*.238,.004,1.045),.045,.024,(0,1,0),wood,rng,seg=3)
            board((s*.286,.030,.43),(s*.286,.030,.99),.050,.022,(1,0,0),wood,rng);rod((s*.281,.018,.42),(s*.281,.018,.70),.009,ZINC,METAL,6);rod((s*.225,.004,.575),(s*.292,.004,.575),.011,ZINC,METAL,8)
        for z,w,y_ in ((1.162,.27,0),(.022,.27,0),(1.030,.238,.004),(.118,.238,.004)):rod((-w,y_,z),(w,y_,z),.013,(.70,.56,.38),PLAIN,8)
        # The canvas hangs from both of its bars in one deep fold.
        path=[(.016,1.166),(.034,1.12),(.052,.98),(.066,.80),(.074,.62),(.066,.50),(.046,.455),(.022,.49),(.012,.62),(.010,.82),(.012,.97),(.018,1.036)];base=len(vtx)
        pts=np.array([[(u*.238,a+.010*sin(b*9+u*2.2+x*7)*(1-abs(u)**3)*min(1,(1.166-b)*6),b+.016*sin(u*2.6+x*5)*(a>.04)) for u in np.linspace(-1,1,11)] for a,b in path]);mesh.sheet(pts,(1,1,1),SIGN,0)
        for k in range(len(vtx)-base):j,i=divmod(k,11);q=vtx[base+k];vtx[base+k]=(*q[:3],uv(SIGN,r[0]+r[2]*i/10),*q[4:7],r[1]+r[3]*j/(len(path)-1),*q[8:])
        mesh.spin(first,(0,-.012,0),(1,0,0),back)
    one(-1.10,.945,.03,.415);one(-.80,1.045,-.075,.400)
def hung(rng,p,rect,width,path,wave,seed,across=16,slant=0.):
    """A towel over a rail. The path is what it lies on, as (y, z) from one end to the other."""
    on(*p);q=np.array(path,float);s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]);t=np.linspace(0,s[-1],34);y,z=np.interp(t,s,q[:,0]),np.interp(t,s,q[:,1])
    d=np.gradient(np.stack([y,z],-1),axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);n=np.stack([d[:,1],-d[:,0]],-1)
    ends=np.minimum(1,np.abs(t-s[-1]*.5)/(s[-1]*.5)*1.6);rows=[]
    for i in range(34):
        u=np.linspace(-1,1,across+1);o=.004+wave*(.25+ends[i])*(1.2+np.sin(u*5.2+seed+t[i]*1.4)+.45*np.sin(u*11+seed*2+t[i]*3));side=.018*np.sin(t[i]*2.3+seed)+slant*(t[i]-s[-1]/2)
        rows.append(np.stack([u*width/2*(1-.05*ends[i]*abs(sin(t[i]*2+seed)))+side,y[i]+n[i,0]*(o+.006),z[i]+n[i,1]*(o+.006)+0*u],-1))
    r=np.array(rect)/2048.;base=len(vtx);mesh.sheet(np.array(rows),(1,1,1),SIGN,0,flip=True)
    for k in range(len(vtx)-base):i,j=divmod(k,across+1);v=vtx[base+k];vtx[base+k]=(*v[:3],uv(SIGN,r[0]+r[2]*(.02+.96*i/33)),*v[4:7],r[1]+r[3]*(.02+.96*j/across),*v[8:])
BENCHES=((-3.7,-2.35,.06),(4.9,-2.75,-.05))
def up(rng):
    """One towel over the back of the bench, between those who sit there. The other thrown across the
    bench by the siblings' blanket, one end on the ground. The bag and the sandals dropped in the grass."""
    x,y,a=BENCHES[0];mesh.transform(x,y,0,a);at=lambda u,v:tuple(V((u,v,0))[:2])
    hung(rng,(*at(-.05,0),a),ORANGE,.37,[(-.055,.500),(-.052,.62),(-.088,.76),(-.118,.905),(-.140,.958),(-.172,.962),(-.196,.905),(-.196,.76),(-.186,.55),(-.180,.36),(-.176,.24)],.007,1.7,10,.05)
    with_=(-5.02,-2.66,.95);furniture.bag(rng,*with_,(.80,.62,.30))
    furniture.sandal(-4.86,-2.20,2.5,(.72,.24,.18),1);first=len(vtx);furniture.sandal(-4.74,-1.98,.9,(.72,.24,.18),-1);mesh.spin(first,(.03,0,.03),(0,1,0),2.75)
    x,y,a=BENCHES[1];mesh.transform(x,y,0,a)
    hung(rng,(*at(-.30,0),a),BLUE,.74,[(.62,.030),(.47,.026),(.405,.10),(.392,.30),(.372,.46),(.30,.494),(.14,.488),(.03,.492),(-.015,.53),(-.055,.70),(-.105,.90),(-.135,.958),(-.172,.955),(-.190,.88),(-.186,.70)],.008,.6,16,.17)
SAND=(-3.30,-.35)
WHEELS=ambulance.bend([(-2.72,-1.02),(-2.30,-1.02),(-1.70,-1.12),(-1.05,-1.42),(-.62,-2.05),(-.52,-2.95)],10)
def prints(rng):
    """Soles, bare feet and knees around the place where he lay: place, turn, half length, half width, depth."""
    out=[]
    # Knees and toes of those who knelt, where the acts put them.
    for (kx,ky),(tx,ty) in (((-2.97,-.42),(-2.42,-.45)),((-3.01,-.94),(-2.46,-.97)),((-3.12,-1.30),(-2.92,-1.63)),((-3.34,-1.45),(-3.14,-1.77)),((-4.17,-.33),(-3.88,.10)),((-3.92,-.50),(-3.62,-.06))):
        a=math.atan2(ty-ky,tx-kx);out.append((kx,ky,a+.5,.115,.095,.017));out.append((tx+.03,ty+.02,a+1.2,.075,.050,.012))
    # Heels where he was drawn up out of the lake, and the two at his feet.
    out+=[(-3.02,.55,1.5,.07,.05,.018),(-3.44,.56,1.6,.07,.05,.018)]
    U=rng.uniform
    def walk(points,step,half,size,depth):
        q=np.array(ambulance.bend(points,14));s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))])
        for k,t in enumerate(np.arange(U(0,step),s[-1],step)):
            p=np.array([np.interp(t,s,q[:,0]),np.interp(t,s,q[:,1])]);e=np.array([np.interp(t+.05,s,q[:,0]),np.interp(t+.05,s,q[:,1])])-p
            if np.linalg.norm(e)<1e-6:continue
            a=math.atan2(e[1],e[0]);o=half*(1 if k%2 else -1);out.append((p[0]-sin(a)*o,p[1]+cos(a)*o,a+U(-.16,.16),*size,depth*U(.7,1.2)))
    boot=(.150,.052);bare=(.125,.044)
    for points in ([(-.55,-2.3),(-1.2,-1.45),(-2.2,-1.15),(-2.6,-.7)],[(-2.3,.35),(-1.9,-.7),(-1.1,-1.3),(-.5,-2.2)],[(-4.75,-1.35),(-4.1,-1.35),(-3.7,-1.75)],[(-4.9,-.75),(-4.7,.05),(-3.9,.45),(-2.9,.75),(-2.2,.2),(-2.0,-.6)],[(-2.35,-1.35),(-2.0,-.55),(-2.35,.25)]):walk(points,.62,.10,boot,.017)
    for points in ([(-2.9,1.0),(-2.55,.45),(-2.2,-.2),(-1.6,-1.2)],[(-3.5,1.0),(-3.9,.4),(-4.6,-.1),(-5.1,-.7),(-5.3,-1.2)],[(-2.5,1.05),(-3.1,.85),(-3.7,.95),(-4.4,.75),(-5.0,.35)]):walk(points,.56,.09,bare,.013)
    for k in range(58):
        a=U(0,2*pi);r=.55+.95*math.sqrt(rng.random());out.append((SAND[0]-.05+r*cos(a)*.95,SAND[1]-.32+r*sin(a),U(0,2*pi),*(boot if k%3 else bare),U(.008,.017)))
    return out
def trodden(rng):
    """The height of the sand there, as a function."""
    P_=prints(rng)
    def height(x,y):
        shape=np.shape(x);x,y=np.ravel(x),np.ravel(y)
        q=np.hypot((x-SAND[0]+.05)/1.35,(y-SAND[1]+.35)/1.45);h=.012*fbm(x*5.1,y*5.1,0,41)*np.exp(-q**4)+.006*fbm(x*13,y*13,0,43)*np.exp(-q**4)
        # His back and legs, flattened by many hands.
        ax=(x+3.35)*.995+(y+.72)*.10;ay=(y+.72)*.995-(x+3.35)*.10;h=h-.020*np.exp(-(ax/.215)**4-(ay/.47)**4)+.010*np.exp(-((np.hypot(ax/.215,ay/.47)-1.32)/.22)**2)
        for x0 in (-3.08,-3.42):h=h-.010*np.exp(-((x-x0-.04*(y-.1)*(1 if x0>-3.2 else -.6))/.070)**4)*np.exp(-((y-.12)/.40)**4)
        # Two shallow furrows from the edge of the lake.
        for x0 in (-3.03,-3.20):h=h-.008*np.exp(-((x-x0+.02*np.sin(y*7))/.040)**2)*smooth(.50,.70,y)*(1-smooth(.95,1.10,y))
        for px,py,a,l,w,d in P_:
            near=(np.abs(x-px)<.30)&(np.abs(y-py)<.30)
            if not near.any():continue
            u=(x[near]-px)*cos(a)+(y[near]-py)*sin(a);v=-(x[near]-px)*sin(a)+(y[near]-py)*cos(a);v=v/(1-.16*np.cos(u/l*2.6)) if l>.1 else v
            r=(np.abs(u/l)**2.6+np.abs(v/w)**2.6)**(1/2.6)*(1+.22*fbm(x[near]*11+px*7,y[near]*11,0,47));h[near]=np.where(r<1.02,h[near]*.45,h[near])-d*(1-smooth(.62,1.05,r))+d*.38*np.exp(-((r-1.22)/.20)**2)
        # The wheels of the stretcher, on its way to the ambulance.
        r=far(x,y,WHEELS);soft=1-smooth(-1.75,-2.35,y);h=h+soft*(-.010*(1-smooth(.012,.032,np.abs(r-.27)))+.004*np.exp(-((np.abs(r-.27)-.045)/.016)**2))
        return np.maximum(h,-.018).reshape(shape)
    return height
def traces(rng,soil,sky,today,quick):
    """The sand where the man lay and was treated, up to the road. It also covers the shade that the
    towels leave there, and keeps the smooth oblongs they were lying on."""
    height=trodden(random.Random(219))
    towel=(-4.75,-.35,.34),(.775,.39)
    def weight(x,y):
        a=np.hypot((x+3.45)/2.45,(y+.42)/1.60);b=far(x,y,WHEELS)
        return np.maximum(1-np.clip((a-.80)/.20,0,1)**2,(1-np.clip((b-.36)/.30,0,1)**2)*(1-smooth(-1.9,-2.6,y)))*(1-smooth(-.06,.12,y-shore.shore(x)+.10))
    def fine(x,y):
        r=np.hypot(x-SAND[0],y-SAND[1]+.3);b=np.abs(far(x,y,WHEELS)-.27)
        return np.where(b<.070,.033,np.where(r<1.2,.048,.110))
    def cover(v,x,y,w):
        # Turned sand is a little darker in its hollows, and damp where wet people knelt.
        h=height(x,y);v[:,7]*=1-w*np.clip(-h*10,0,.19);v[:,8]*=1-.65*w*np.exp(-np.hypot((x-SAND[0])/1.5,(y-SAND[1]+.4)/1.5)**4)
    def smoothed(x,y):
        (x0,y0,a),(l,b)=towel;u=(x-x0)*cos(a)+(y-y0)*sin(a);s=-(x-x0)*sin(a)+(y-y0)*cos(a);k=np.exp(-(np.abs(u/l)**8+np.abs(s/b)**8))
        r=(np.abs(u/l)**8+np.abs(s/b)**8)**.125;h=height(x,y);return h*(1-.75*k)-.006*k+.006*np.exp(-((r-1.05)/.05)**2)
    n=earth(soil,'traces',weight,fine,.022,smoothed,cover,None,(sky,today));print('traces, ground',n)
    with named('traces',True):
        # A wrapper, half trodden into the sand, and the strip that was torn off it.
        for x,y,a,w,d,k in ((-4.02,.18,.55,.115,.075,1.),(-2.28,-1.12,2.2,.060,.017,.3)):
            on(x,y,a);g=np.linspace(-1,1,9);X,Y=np.meshgrid(g*w/2,-g*d/2);Z=.030+.009*np.sin(X*70+a)*np.cos(Y*50)+.012*k*np.maximum(0,X/w*2-.35)**1.4;r=np.array(WRAPPER)/2048.
            base=len(vtx);mesh.sheet(np.stack([X,Y,Z],-1),(.96,.97,.97),SIGN,0,flip=True)
            for q in range(len(vtx)-base):j,i=divmod(q,9);v=vtx[base+q];vtx[base+q]=(*v[:3],uv(SIGN,r[0]+r[2]*i/8),*v[4:7],r[1]+r[3]*j/8*k,*v[8:])
def bared(soil,sky,today):
    """The sand under the siblings' chairs, once they have been taken away."""
    def weight(x,y):return np.maximum.reduce([1-np.clip((np.hypot((x-a)/1.05,(y-b)/1.25)-.50)/.50,0,1)**2 for a,b,_ in furniture.CHAIRS])*(1-smooth(-.06,.12,y-shore.shore(x)+.10))
    feet=[]
    for a,b,t in furniture.CHAIRS:feet+=[(a+u*cos(t)-v*sin(t),b+u*sin(t)+v*cos(t)) for u,v in ((-.27,.42),(.27,.42),(-.238,-.46),(.238,-.46))]
    def height(x,y):
        h=np.zeros(np.shape(x))
        for a,b in feet:r=np.hypot((x-a)/.045,(y-b)/.030);h=h-.012*(1-smooth(.6,1.1,r))+.005*np.exp(-((r-1.5)/.4)**2)
        for x0,y0 in ((4.72,.62),(5.02,.55),(5.62,.52),(5.93,.60)):r=np.hypot((x-x0)/.055,(y-y0)/.12);h=h-.007*(1-smooth(.6,1.15,r))
        return h
    return earth(soil,'folded',weight,lambda x,y:np.where(np.minimum.reduce([np.hypot(x-a,y-b) for a,b in feet])<.16,.040,.30),.007,height,None,None,(sky,today))
def build(rng,soil,quick=False):
    """`soil` is the stretch of triangles that make up the ground."""
    start=len(vtx);a,b=furniture.TODAY[0];count=8 if quick else 20;first=len(tri)
    # The world as it is then: without the ambulance, and without what has been moved.
    gone=sorted([*furniture.LATER,*furniture.EARLIER,*furniture.TODAY[1:],*(q for name in ('towels','chairs') for q in furniture.PROPS[name][1])]);left=[];at=0
    for i,j in gone:
        if i>at:left.append((at,i))
        at=max(at,j)
    left.append((at,first));sky=mesh.solid([(max(i,q),min(j,r)) for i,j in left for q,r in ((0,a),(b,first)) if max(i,q)<min(j,r)]);today=mesh.solid([(max(i,a),min(j,b)) for i,j in left if max(i,a)<min(j,b)])
    park(rng,soil,'police',vans.police,vans.LOW,POLICE,LANES[0],.011,quick);park(rng,soil,'rescuevan',vans.rescue,vans.LONG,RESCUE,LANES[1],.019,quick)
    for name,make in (('cups',cups),('folded',folded),('up',up)):
        with named(name,True):make(rng)
        print(name,len(tri)-furniture.PROPS[name][1][-1][0],'triangles')
    with named('barup',True):on(*furniture.GATE);ambulance.gate(rng)
    # Shade under what lies in the grass, and on the sand where the chairs stood.
    t=furniture.PROPS['up'][1][-1];bag=lambda x,y:np.maximum(1-np.clip((np.hypot(x+5.0,y+2.5)-.45)/.30,0,1)**2,1-np.clip((np.hypot((x-4.55)/.75,(y+2.35)/.55)-.7)/.3,0,1)**2)
    earth(soil,'up',bag,lambda x,y:np.full(np.shape(x),.075),.009,None,None,(mesh.solid((t,)),.40,24))
    bared(soil,sky,today);traces(rng,soil,sky,today,quick);roadside.build(random.Random(2026),soil)
    mesh.occlude(start,len(vtx),mesh.solid([*left,(first,len(tri))]),count)
