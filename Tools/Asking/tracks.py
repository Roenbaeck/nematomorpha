"""Where the trailer has stood and rolled off: two wheel tracks in the grass from the back door to the road, straws that lie flat along them, trodden
ground at the ramp. The ground of the beach is laid over itself once more with less grass and a little more shade in it, so that its pattern runs on.
The silver car gets its own shade on the ground back, which left together with that of Nils's car."""
import json, math
from math import sin, cos, pi
import numpy as np
import mesh, shore, outside, cars
from mesh import *
from mathutils import Vector
def way(root):
    """The middle of the axle, from where it stood at the door. It goes out as it came in: first the last scene's own path backwards, then between the
    trees to the road, where the tail of Nils's car was. Past the table at the path there is no room for it, nor beside the silver car."""
    came=np.array(json.loads((root/'Sources/Kitchen/Stage/Closing/Moves.json').read_text())['trailer']['frames'])[::-1,:2];p=np.vstack([came[::6],[(-7.62,-11.78),(-7.12,-12.55),(-6.95,-13.6),(-6.72,-15.0),(-5.95,-16.45),(-4.4,-17.4),(-2.4,-18.0),(-.9,-18.5),(.3,-19.0)]]);p=p[np.concatenate([[True],np.linalg.norm(np.diff(p,axis=0),axis=1)>.01])];d=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]);t=np.arange(0,d[-1],.09);q=np.column_stack([np.interp(t,d,p[:,k]) for k in (0,1)])
    for _ in range(60):q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4
    return q
def bed(earth):
    """The ground as it is drawn: a function from places to height, shade and cover. The formula of shore.py runs a few millimetres off its triangles."""
    tree=mesh.solid((earth,));T=tri[earth[0]:earth[1]]
    def at(X,Y):
        out_=np.zeros((*X.shape,5))
        for i in np.ndindex(X.shape):
            hit=tree.ray_cast(Vector((X[i],Y[i],9.)),Vector((0,0,-1.)),20.);a,b,c=[np.array(vtx[k]) for k in T[hit[2]]];M=np.column_stack([b[:2]-a[:2],c[:2]-a[:2]]);u,v=np.linalg.solve(M,np.array((X[i],Y[i]))-a[:2]);q=a*(1-u-v)+b*u+c*v;out_[i]=(q[2],q[7],*q[8:11])
        return out_
    return at
def build(rng,root,quick):
    r=np.random.default_rng(7);q=way(root);T=np.gradient(q,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];side=np.column_stack([-T[:,1],T[:,0]]);x,y=outside.CARS[0]
    low,high=q.min(0)-1.4,q.max(0)+1.4;m=(low+high)/2;earth=outside.soil(root,[(x,y,4.2)]);wide_=outside.soil(root,[(*m,float((high-low).max()/2))]);at=bed(wide_)
    a=(len(tri),len(vtx));line=shore.ROAD;k=int(np.argmin(np.abs(line[:,1]-y)));d=line[k-1]-line[k+1];d=d/np.linalg.norm(d);cars.park(cars.silver,cars.ROUND,x,y,math.atan2(-d[0],d[1]));t=len(tri);outside.under(earth,a,.7,1.1,3,8 if quick else 40);shade=tri[t:];transform(0,0,0)
    laid_=len(tri)
    # Two tyres 0.155 wide. Straws give way a little beyond them.
    wide=.150;v=np.linspace(-1,1,9)
    for e in (-1,1):
        c=q+side*e*.80;n=len(c);u=np.arange(n)*.09;X=c[:,0,None]+side[:,0,None]*v*wide;Y=c[:,1,None]+side[:,1,None]*v*wide;G=at(X,Y);Z,own,S=G[...,0],G[...,1],G[...,2:]
        # Deep where it stood for a while, light where it only passed, and gone where the ground is hard.
        press=.72+.30*noise(u*.9,e*3.,0,3)+.45*np.exp(-(u/.5)**2);press*=smooth(0,.25,u)*smooth(0,.6,u[-1]-u);tyre=np.exp(-(v/.60)**4)[None]*press[:,None]*(1-.75*smooth(.35,.8,S[...,1]));edge=(1-np.abs(v)**4)[None]
        col=S.copy();bare=tyre*np.exp(-(u/1.6)**2)[:,None];col[...,0]=S[...,0]*(1-.10*tyre-.26*bare);col[...,2]=np.clip(S[...,2]+.62*tyre*S[...,0],0,1);dark=1-.50*tyre;Z=Z+.0085*edge-.005*(1-edge)-.003*tyre;first=len(vtx);mesh.sheet(np.stack([X,Y,Z],-1),col,GROUND,0)
        for i in range(n):
            for j in range(9):w=vtx[first+i*9+j];nz=w[6];vtx[first+i*9+j]=(*w[:4],*(w[4:7] if nz>0 else (-w[4],-w[5],-w[6])),float(dark[i,j]*own[i,j]),*w[8:11],0.)
        # Straws pressed flat, their tips the way it went.
        for _ in range(int(n*17)):
            i=r.integers(2,n-2);g=float(S[i,4,0]+S[i,4,2])
            if r.random()>g*press[i]:continue
            o=r.normal(0,.070);p=c[i]+side[i]*o+T[i]*r.uniform(-.045,.045);a_=math.atan2(T[i,1],T[i,0])+r.normal(0,.35);l=r.uniform(.05,.13);w=r.uniform(.0012,.0026);d=np.array([cos(a_),sin(a_)]);s=np.array([-d[1],d[0]]);bend_=r.uniform(-.25,.25);tone=r.uniform(.8,1.15);col_=np.array((.40,.44,.19))*(1-(b:=r.random()))+np.array((.60,.53,.31))*b
            pts=np.array([[[*(p+d*l*(f-.5)+s*(bend_*l*f*f+h*w*(1-.8*f))),float(Z[i,4])+.010+.004*math.sin(f*pi)] for h in (-1,1)] for f in (0,.35,.7,1.)]);mesh.sheet(pts,col_*tone,PLAIN,0,flip=True)
    del tri[earth[0]:laid_];tri[earth[0]:earth[0]]=shade
