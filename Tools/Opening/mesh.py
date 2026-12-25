"""Shared mesh builder for the beach. Metres, z up, the surface of the lake at zero.

Twelve numbers per vertex: position and material, normal and variation, colour and a flag
for the moving hatch. Materials 10 to 13 carry texture coordinates in the fraction of the
material number and in the variation.
"""
import math, random
from math import sin, cos, pi
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
PLAIN,LONG,SHORT,TIMBER,METAL,GROUND,TILE,HATCH,BUOY,BARK,LEAF,SIGN,INSIDE,BOARD,GLOW,GRANITE,BLADE=range(17)
vtx=[];tri=[]
P=np.zeros(3);R=np.eye(3);hatch=0.
def transform(x,y,z,a=0):
    global P,R
    P=np.array([x,y,z],float)
    R=np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
def moving(on):
    """Everything built while this is on swings with the serving hatch."""
    global hatch
    hatch=float(on)
def V(p):return P+R@np.asarray(p,float)
def push(p,n,c,m,k):
    x,y,z=p;a,b,d=n;co,si=float(R[0,0]),float(R[1,0])
    vtx.append((P[0]+co*x-si*y,P[1]+si*x+co*y,P[2]+z,m,co*a-si*b,si*a+co*b,d,k,*c,hatch))
def quad(p,c,m=0,k=0):
    a,b,d,e=[np.asarray(q,float) for q in p]
    n=np.cross(b-a,e-a)
    if np.dot(n,n)<1e-14:n=np.cross(d-b,e-b)
    n=n/max(1e-9,np.linalg.norm(n))
    s=len(vtx)
    for pt in (a,b,d,e):push(pt,n,c,m,k)
    tri.extend([[s,s+1,s+2],[s,s+2,s+3]])
def box(p,d,c,m=0,k=0):
    a,b,f=np.array(p)-np.array(d)*.5
    x,y,z=np.array(p)+np.array(d)*.5
    pts=[(a,b,f),(x,b,f),(x,y,f),(a,y,f),(a,b,z),(x,b,z),(x,y,z),(a,y,z)]
    for face in [[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]:
        quad([pts[i] for i in face],c,m,k)
def rod(a,b,r,c,m=0,steps=10,r2=None,caps=True):
    a,b=Vector(a),Vector(b);r2=r if r2 is None else r2
    axis=(b-a).normalized()
    s=axis.orthogonal().normalized()
    t=axis.cross(s); base=len(vtx)
    ring=[s*cos(2*pi*j/steps)+t*sin(2*pi*j/steps) for j in range(steps)]
    for j,n in enumerate(ring):
        push(a+r*n,n,c,m,0)
        push(b+r2*n,n,c,m,0)
        u=base+2*j;v=base+2*((j+1)%steps)
        tri.extend([[u,v,v+1],[u,v+1,u+1]])
    if not caps:return
    for p,q,d in ((a,r,-axis),(b,r2,axis)):
        if q<.008:continue
        base=len(vtx)
        for n in ring:push(p+q*n,d,c,m,0)
        tri.extend([[base,base+j,base+j+1] for j in range(1,steps-1)])
def pipe(points,r,c,m=0,steps=9):
    """A smooth tube through the points."""
    pts=[np.asarray(p,float) for p in points]
    side=None;base=len(vtx)
    for i,p in enumerate(pts):
        d=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)];d/=max(1e-9,np.linalg.norm(d))
        if side is None:side=np.array(Vector(d).orthogonal())
        side=side-d*np.dot(side,d);side/=max(1e-9,np.linalg.norm(side))
        up=np.cross(d,side)
        for j in range(steps):
            n=side*cos(2*pi*j/steps)+up*sin(2*pi*j/steps)
            push(p+n*r,n,c,m,0)
            if i:
                u=base+i*steps+j;v=base+i*steps+(j+1)%steps
                tri.extend([[u-steps,v-steps,v],[u-steps,v,u]])
    for e in (base,base+(len(pts)-1)*steps):tri.extend([[e,e+j,e+j+1] for j in range(1,steps-1)])
def ball(p,d,c,m=0,N=12,M=7):
    start=len(vtx)
    for j in range(M+1):
        a=pi*(j/M-.5)
        for i in range(N):
            b=2*pi*i/N
            n=np.array([cos(a)*cos(b),cos(a)*sin(b),sin(a)])
            k=n/np.array(d)
            push(np.array(p)+n*d,k/max(.0001,np.linalg.norm(k)),c,m,0)
            if j:
                u=start+j*N+i;v=start+j*N+(i+1)%N
                tri.extend([[u-N,v-N,v],[u-N,v,u]])
def sheet(pts,c,m=0,k=0,wrap=False,flip=False):
    """A smooth surface through a grid of points. Colours may vary from point to point."""
    pts=np.asarray(pts,float);h,w=pts.shape[:2]
    if wrap:
        du=np.roll(pts,-1,1)-np.roll(pts,1,1)
    else:du=np.gradient(pts,axis=1)
    dv=np.gradient(pts,axis=0)
    n=np.cross(du,dv);n/=np.maximum(1e-9,np.linalg.norm(n,axis=2,keepdims=True))
    # Where a row has shrunk to a point, it faces the way the next row does on average.
    for a,b in ((0,1),(-1,-2)):
        lost=np.linalg.norm(n[a],axis=1)<.5
        if lost.any():q=n[b].mean(0);n[a][lost]=q/max(1e-9,np.linalg.norm(q))
    if flip:n=-n
    return grid(pts,n,c,m,k,wrap)
def grid(pts,n,c,m=0,k=0,wrap=False):
    h,w=pts.shape[:2];base=len(vtx)
    world=pts@R.T+P;n=n@R.T
    data=np.empty((h,w,12))
    data[...,:3]=world;data[...,3]=m;data[...,4:7]=n;data[...,7]=k;data[...,8:11]=c;data[...,11]=hatch
    vtx.extend(map(tuple,data.reshape(-1,12).tolist()))
    i,j=np.mgrid[0:h-1,0:w if wrap else w-1]
    a=base+i*w+j;b=base+i*w+(j+1)%w
    tri.extend(np.stack([np.stack([a,b,b+w],-1),np.stack([a,b+w,a+w],-1)],2).reshape(-1,3).tolist())
def shade(c,f):return tuple(q*f for q in c)
# Texture coordinates in the spare fractions.
def uv(m,u):return m+.8*(u-.5)
def picture(corners,rect,tint=(1,1,1),m=SIGN,split=(1,1),size=2048.):
    """Part of the painted sheet on a flat panel. Corners run from the picture's top left, clockwise."""
    a,b,d,e=[np.asarray(q,float) for q in corners]
    n=np.cross(d-a,b-a);n/=np.linalg.norm(n)
    x,y,w,h=np.array(rect)/size
    nu,nv=split;base=len(vtx)
    for j in range(nv+1):
        for i in range(nu+1):
            s,t=i/nu,j/nv
            push((a*(1-s)+b*s)*(1-t)+(e*(1-s)+d*s)*t,n,tint,uv(m,x+w*s),y+h*t)
            if i and j:
                q=base+j*(nu+1)+i;r=q-nu-1
                tri.extend([[r-1,r,q],[r-1,q,q-1]])
def board(a,b,w,t,side,c,rng,m=BOARD,seg=1):
    """Sawn timber from a to b. `side` is the direction of its width."""
    a,b=np.asarray(a,float),np.asarray(b,float)
    along=b-a;L=np.linalg.norm(along);along/=L
    s=np.asarray(side,float);s=s-along*np.dot(s,along);s/=np.linalg.norm(s)
    up=np.cross(along,s)
    row=rng.randrange(5);start=rng.uniform(0,max(.01,1-min(1,L*.41)))
    k0=rng.uniform(0,20)
    for q,r,hw,ht in [(s,up,w/2,t/2),(-s,-up,w/2,t/2),(up,-s,t/2,w/2),(-up,s,t/2,w/2)]:
        base=len(vtx)
        for i in range(seg+1):
            for e in (-1,1):
                p=a+along*L*i/seg+q*hw*e+r*ht
                if m==BOARD:
                    v=(row+.09+.80*(.5+.5*e*min(1,hw/.05)))*.0922
                    push(p,r,c,uv(m,min(1,start+.41*L*i/seg)),v)
                else:push(p,r,c,m,k0)
            if i:
                j=base+2*i;tri.extend([[j-2,j-1,j+1],[j-2,j+1,j]])
    for p,n in [(a,-along),(b,along)]:
        base=len(vtx)
        for e,f in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            if m==BOARD:push(p+s*w/2*e+up*t/2*f,n,shade(c,.8),uv(m,start+.01*(e+1)),(row+.45+.2*f)*.0922)
            else:push(p+s*w/2*e+up*t/2*f,n,c,m,k0)
        tri.extend([[base,base+1,base+2],[base,base+2,base+3]])
# Smooth noise on whole arrays.
def noise(x,y,z=0.,seed=0):
    x,y,z=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float),np.asarray(z,float))
    i,j,k=np.floor(x).astype(np.int64),np.floor(y).astype(np.int64),np.floor(z).astype(np.int64)
    f,g,h=x-i,y-j,z-k
    f,g,h=[q*q*(3-2*q) for q in (f,g,h)]
    def value(a,b,c):
        q=(a*374761393+b*668265263+c*2147483647+seed*1274126177)&0xffffffff
        q=((q^(q>>13))*1274126177)&0xffffffff
        return ((q^(q>>16))&0xffffff)/0xffffff
    def flat(c):
        return ((value(i,j,c)*(1-f)+value(i+1,j,c)*f)*(1-g)+(value(i,j+1,c)*(1-f)+value(i+1,j+1,c)*f)*g)
    return flat(k)*(1-h)+flat(k+1)*h
def fbm(x,y,z=0.,seed=0,octaves=3):
    total=0.;size=.5
    for o in range(octaves):
        total=total+size*(noise(np.asarray(x)*2**o,np.asarray(y)*2**o,np.asarray(z)*2**o,seed+o*17)-.5)
        size*=.5
    return total*2
def smooth(a,b,x):
    q=np.clip((np.asarray(x,float)-a)/(b-a),0,1)
    return q*q*(3-2*q)
def rock(p,d,rng,c,N=18,M=11,turn=None,rough=.24,planes=8,square=None):
    """A boulder, or with `square` a roughly hewn block."""
    a=np.linspace(-pi/2,pi/2,M+1)[:,None];b=np.linspace(0,2*pi,N,endpoint=False)[None,:]
    n=np.stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)*np.ones_like(b)],-1)
    seed=rng.randrange(1,9999)
    r=1/(np.abs(n)**square).sum(-1)**(1/square) if square else np.ones(n.shape[:2])
    # A few flat faces, the way granite breaks, and a worn surface on top of them.
    for _ in range(planes):
        q=np.array([rng.gauss(0,1),rng.gauss(0,1),rng.gauss(0,.8)]);q/=np.linalg.norm(q)
        far=rng.uniform(.70,.96) if not square else rng.uniform(1.05,1.35)
        r=np.minimum(r,far/np.maximum(.05,n@q))
    r=r*(1+rough*fbm(n[...,0]*1.7+seed*.13,n[...,1]*1.7,n[...,2]*1.7+3,seed,4))
    pts=n*r[...,None]*np.asarray(d,float)
    t=rng.uniform(0,2*pi) if turn is None else turn
    pts=pts@np.array([[cos(t),-sin(t),0],[sin(t),cos(t),0],[0,0,1]]).T+np.asarray(p,float)
    sheet(pts,c,GRANITE,rng.uniform(0,20),wrap=True)
def spin(first,p,axis,angle):
    """Turn everything built since `first` about a line through p, in the current frame."""
    axis=R@np.asarray(axis,float);axis/=np.linalg.norm(axis);o=V(p)
    K=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
    T=np.eye(3)+sin(angle)*K+(1-cos(angle))*K@K
    for i in range(first,len(vtx)):
        q=np.array(vtx[i]);q[:3]=T@(q[:3]-o)+o;q[4:7]=T@q[4:7];vtx[i]=tuple(q.tolist())
def rays(count):
    k=np.arange(count)+.5;z=np.sqrt(1-k/count);a=k*2.39996323
    s=np.sqrt(1-z*z)
    return np.stack([s*np.cos(a),s*np.sin(a),z],-1)
def frame(n):
    s=np.cross(n,[0,0,1] if abs(n[2])<.9 else [1,0,0]);s/=np.linalg.norm(s)
    return np.stack([s,np.cross(n,s),n],-1)
def occlude(first,last,tree,count=20,reach=1.1,floor=.22,skip=()):
    """Darken what stands close to something else, as the open sky would leave it."""
    fan=rays(count);seen={}
    for i in range(first,last):
        v=vtx[i];m=int(v[3]+.5)
        if m in skip or m in (INSIDE,GLOW,GROUND) or v[11]>0:continue
        key=tuple(round(q,2) for q in v[:3])+tuple(round(q,1) for q in v[4:7])
        a=seen.get(key)
        if a is None:
            n=np.array(v[4:7]);o=Vector(np.array(v[:3])+n*.012)
            total=0.
            for d in fan@frame(n).T:
                hit=tree.ray_cast(o,Vector(d),reach)
                total+=1. if hit[0] is None else (hit[3]/reach)**1.4*.8
            a=seen[key]=floor+(1-floor)*total/count
        s=math.sqrt(a)
        vtx[i]=(*v[:8],v[8]*s,v[9]*s,v[10]*s,v[11])
def settle(first,last,tree,today,count=18,reach=.75):
    """How much sky each point of the ground sees past whatever always stands there, and in the
    last column how much of that the things in `today` take, scaled to stay clear of the hatch."""
    fan=[Vector(d) for d in rays(count)]
    for i in range(first,last):
        v=vtx[i]
        if abs(v[0])>36 or v[1]<-24:continue
        o=Vector((v[0],v[1],v[2]+.02));total=0.;taken=0.
        for d in fan:
            hit=tree.ray_cast(o,d,reach)
            free=1. if hit[0] is None else (hit[3]/reach)**1.4*.8
            hit=today.ray_cast(o,d,reach)
            total+=free;taken+=0. if hit[0] is None else max(0.,free-(hit[3]/reach)**1.4*.8)
        always=.36+.64*total/count
        vtx[i]=(*v[:7],always,*v[8:11],.45*(.64*taken/count)/always)
def laid(points,r,c,lay=.08,steps=5):
    """Rope: three strands twisted round one another."""
    pts=np.asarray(points,float);step=np.linalg.norm(np.diff(pts,axis=0),axis=1);s=np.concatenate([[0],np.cumsum(step)])
    t=np.linspace(0,s[-1],max(2,round(s[-1]/(lay*.28))));line=np.stack([np.interp(t,s,pts[:,k]) for k in range(3)],-1)
    d=np.gradient(line,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)
    side=np.cross(d,[0,0,1.]);side/=np.maximum(1e-6,np.linalg.norm(side,axis=1,keepdims=True));up=np.cross(side,d)
    for k in range(3):
        a=2*pi*(t/lay+k/3);pipe(line+r*(side*np.cos(a)[:,None]+up*np.sin(a)[:,None]),r*1.02,shade(c,(.90,1.,1.08)[k]),PLAIN,steps)
def clad(first,columns,rect,rows,size=2048.):
    """Lays a tile of the painted sheet round the tube or sheet that begins at vertex `first`."""
    r=np.array(rect)/size
    for i in range(first,len(vtx)):
        j,k=divmod(i-first,columns);v=vtx[i];u=1-abs(2*((2*k/columns)%1)-1)
        vtx[i]=(*v[:3],uv(SIGN,r[0]+r[2]*(.02+.96*u)),*v[4:7],r[1]+r[3]*(.02+.96*min(1,j/rows)),*v[8:])
def solid(ranges=((0,None),)):
    """Everything built so far, or some stretches of it, as something light can be blocked by."""
    return BVHTree.FromPolygons([v[:3] for v in vtx],[t for a,b in ranges for t in tri[a:b]],all_triangles=True)
