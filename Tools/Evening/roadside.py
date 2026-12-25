"""The road home beyond the gate: trees closer to it, grass along its edges, and a bend in the wood
where it leaves one's sight. In the scenes before nobody comes near, and the road simply runs up to
the crest. things.py builds this after everything else.
"""
import math, random
from math import sin, cos, pi
import numpy as np
from mathutils import Vector
import mesh, furniture, ambulance, shore
from mesh import *
from shore import ground, cover
from furniture import on, named, ZINC
# Where the road runs from the gate on. It leaves shore.ROAD at y -34 and turns west.
WAY=np.array(ambulance.bend([(2.9,-21.1),(4.2,-25),(4.72,-31),(4.92,-34),(4.72,-36.6),(3.85,-39.2),(2.1,-41.4),(-.5,-43),(-4,-43.9),(-9,-44.3),(-15,-44.5)],9))
DOWN=np.linspace(-34.2,-59,32);OLD_WAY=np.stack([np.interp(DOWN,shore.ROAD[::-1,1],shore.ROAD[::-1,0]),DOWN],-1)
# The sprays of leaves that belong here, as stretches of shore.sprays.
LEAVES=[]
def off(x,y,line=WAY):
    """How far each point is from the middle of the road."""
    x,y=np.asarray(x,float),np.asarray(y,float);best=np.full(np.broadcast(x,y).shape,1e3)
    for a,b in zip(line,line[1:]):
        d=b-a;t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/(d@d),0,1);best=np.minimum(best,np.hypot(x-a[0]-t*d[0],y-a[1]-t*d[1]))
    return best
def ribbon(soil,line,across,lift,weight):
    """A strip of ground along a line, just above the ground that is always there."""
    faces=np.array(tri[soil[0]:soil[1]]);tree=mesh.solid((soil,))
    q=np.asarray(line,float);d=np.gradient(q,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)
    X=q[:,None,0]-d[:,None,1]*across;Y=q[:,None,1]+d[:,None,0]*across;rows=[]
    for x,y in zip(X.ravel().tolist(),Y.ravel().tolist()):
        at,_,i,_=tree.ray_cast(Vector((x,y,30.)),Vector((0,0,-1.)))
        t=np.array([vtx[k] for k in faces[i]]);m=np.linalg.solve(np.c_[t[:,:2],np.ones(3)].T,[x,y,1.]);rows.append(m@t)
    v=np.array(rows);x,y=v[:,0].copy(),v[:,1].copy();w=weight(x,y,np.broadcast_to(np.abs(across),X.shape).ravel());v[:,2]+=lift*(1.5*np.minimum(1,w*1.4)-.5)
    # The ground there is made of long pieces. Its slope comes from the hill itself instead.
    e=.7;n=np.stack([-(ground(x+e,y)-ground(x-e,y))/(2*e),-(ground(x,y+e)-ground(x,y-e))/(2*e),np.ones(len(x))],-1);n/=np.linalg.norm(n,axis=1,keepdims=True)
    n=v[:,4:7]*(1-w[:,None])+n*w[:,None];v[:,4:7]=n/np.linalg.norm(n,axis=1,keepdims=True)
    # Two worn tracks with grass between them, soft edges, and forest floor where it used to go straight on.
    r=off(x,y);far=1-smooth(-31,-25,y);rough=noise(x*2.1,y*2.1,0,83)
    road=1-smooth(.62,1.28,r+.34*(rough-.5));middle=np.exp(-(r/.20)**2)*far*smooth(.28,.62,noise(x*1.3,y*1.3,0,85));verge=np.exp(-((r-1.45)/.42)**2)*(.35+.65*smooth(.3,.7,noise(x*.9,y*.9,0,87)))
    v[:,9]=v[:,9]*(1-w)+w*road*(1-.70*middle);v[:,10]*=1-w*np.maximum(.70*verge,.8*middle)
    v[:,7]*=1-.13*w*np.exp(-((r-.60)/.17)**2)*far
    first=len(vtx);vtx.extend(map(tuple,v.tolist()));rows,n=X.shape
    for j in range(rows-1):
        for i in range(n-1):k=first+j*n+i;tri.extend([[k,k+n+1,k+n],[k,k+1,k+n+1]])
def surface(soil):
    side=np.array([-3.2,-2.4,-1.9,-1.5,-1.22,-1.0,-.80,-.60,-.40,-.20]);wide=np.concatenate([side,[0],-side[::-1]])
    ribbon(soil,OLD_WAY,np.array([-2.9,-2.1,-1.4,-.7,0,.7,1.4,2.1,2.9]),.012,lambda x,y,r:(1-smooth(2.0,2.9,r))*(1-smooth(-35.6,-34.4,y)))
    ribbon(soil,WAY,wide,.022,lambda x,y,r:(1-smooth(2.2,3.2,r))*(1-smooth(-26.5,-22.5,y)))
def spruce(x,y,h,rng,c=(.185,.245,.120)):
    """A young spruce with branches down to the ground."""
    U=rng.uniform;z=float(ground(x,y));wide=h*U(.21,.27);rod((x,y,z-.1),(x,y,z+h*.97),.012*h,(.30,.24,.19),BARK,6,.004,False);n=int(20+13*h);turn=U(0,6.28)
    for k in range(n):
        q=(k+U(0,1))/n;q=1-(1-q)**.72;a=turn+k*2.4+U(-.3,.3);r=wide*(1-q)**.85*U(.45,1.);p=(x+r*cos(a),y+r*sin(a),z+.12+h*q*.97-.25*r)
        shore.spray(p,(.16+.30*(1-q))*U(.8,1.15)*min(1.25,.55+h*.16),(x,y,z+h*q+.35),shade(c,U(.75,1.15)*(.70+.45*q)),rng,.9)
def tuft(x,y,h,rng,c):
    U=rng.uniform;z=float(ground(x,y))+.005
    for k in range(rng.randrange(5,8)):
        a=U(0,2*pi);r=U(0,.07);l=h*U(.25,.8);shore.stalk((x+r*cos(a),y+r*sin(a),z),h*U(.6,1.15),(l*cos(a),l*sin(a)),shade(c,U(.75,1.25)),rng,.0045*U(.7,1.4),2,root=.75)
def boxes(rng):
    """Letterboxes on their rail, and the name of the road above them. The houses begin here."""
    on(3.02,-36.30,-.20);wood=(.62,.54,.44)
    for s in (-.74,.74):box((s,0,.52),(.085,.085,1.24),shade(wood,.9),TIMBER,s)
    box((0,0,1.10),(1.66,.11,.05),wood,TIMBER,3)
    for k,(x,c) in enumerate(((-.54,(.10,.20,.15)),(-.18,(.42,.13,.105)),(.18,(.42,.43,.42)),(.54,(.08,.09,.10)))):
        h=(.33,.36,.31,.34)[k];z=1.125;box((x,0,z+h/2),(.265,.17,h),c)
        # The lid slopes forward and reaches a little over the edge.
        a,b=z+h+.045,z+h+.005;quad([(x-.142,.115,b),(x+.142,.115,b),(x+.142,-.095,a),(x-.142,-.095,a)][::-1],shade(c,1.25));quad([(x-.142,.115,b-.018),(x+.142,.115,b-.018),(x+.142,.115,b),(x-.142,.115,b)][::-1],shade(c,.8))
        for s in (-1,1):quad([(x+s*.1325,.085,z+h-.02),(x+s*.1325,-.085,z+h-.02),(x+s*.1325,-.085,a-.004),(x+s*.1325,.085,b-.002)][::s],c)
        picture([(x+.056,.0865,z+.19),(x-.056,.0865,z+.19),(x-.056,.0865,z+.106),(x+.056,.0865,z+.106)],(1121+64*k,2401,62,46))
    rod((-1.12,-.04,-.1),(-1.12,-.04,2.34),.028,ZINC,METAL,10);box((-1.12,0,2.18),(.86,.020,.215),(.80,.81,.80),METAL)
    picture([(-.692,.0115,2.286),(-1.548,.0115,2.286),(-1.548,.0115,2.074),(-.692,.0115,2.074)],(353,2401,382,94))
# Trees: kind, place, height, girth. The nearest stand a good two metres from the middle of the road.
TREES=(
    # Along the way there, on both sides.
    (('pine',5.55,-21.9,13.5,.17),('birch',.35,-23.4,10.4,.11),('birch',7.35,-25.4,11.2,.12),('pine',1.35,-26.9,14.2,.18),('pine',7.75,-28.5,13.,.165),('birch',1.75,-29.6,9.8,.10),('birch',7.95,-31.4,10.6,.115)),
    # Inside the bend.
    (('pine',1.55,-32.6,13.6,.17),('birch',1.0,-34.9,10.8,.115),('pine',-.7,-36.4,14.,.18),('birch',.95,-37.6,9.6,.10),('pine',-2.5,-39.6,13.,.17),('birch',-5.6,-40.6,10.2,.11)),
    # Beyond it, closing the view.
    (('pine',7.7,-35.2,14.4,.18),('birch',7.3,-38.0,11.,.12),('pine',6.7,-40.6,13.2,.17),('pine',5.0,-43.0,14.6,.185),('birch',3.4,-44.3,10.8,.115),('pine',1.3,-45.7,13.4,.17),('pine',-2.2,-46.6,14.,.18),('birch',8.9,-42.2,11.6,.12)))
SPRUCES=(((6.75,-23.7,2.1),(1.05,-25.1,1.5),(7.1,-27.0,1.4),(1.6,-28.1,2.3),(7.35,-30.2,2.6)),
    ((1.75,-33.8,2.9),(.6,-35.8,2.2),(1.55,-36.7,1.6),(-.9,-38.3,3.4),(-1.9,-37.8,2.7),(-3.9,-40.5,3.0),(.1,-39.4,1.9),(-7.6,-41.2,3.3)),
    ((7.2,-36.6,2.3),(6.6,-39.0,3.6),(6.2,-41.9,4.4),(4.5,-41.7,2.5),(3.9,-43.3,4.0),(2.3,-44.0,3.1),(.7,-45.0,4.2),(-1.2,-45.6,3.3),(-3.4,-46.2,4.3),(-6.0,-46.6,3.8),(-9.0,-46.9,4.2),(5.6,-44.4,4.6),(7.9,-43.6,4.0),(9.2,-39.6,3.8)))
def build(rng,soil):
    U=rng.uniform;transform(0,0,0);first=len(tri)
    with named('roadside',True):surface(soil)
    transform(0,0,0);n=len(tri)-first
    for trees,young,(low,high) in zip(TREES,SPRUCES,((-31.5,-21.5),(-41,-31.5),(-46,-34))):
        # Trunks further off need fewer sides.
        leaf=len(shore.sprays);shore.ROUND=1. if trees is TREES[0] else .7
        with named('roadside',True):
            for kind,x,y,h,r in trees:
                if kind=='pine':shore.pine(x,y,h,r,rng,U(.44,.58))
                else:shore.birch(x,y,h,r,rng)
            for x,y,h in young:spruce(x,y,h,rng)
            put=0
            while put<13:
                x,y=U(-9,11),U(low,high)
                if not 2.35<float(off(x,y))<5.8:continue
                shore.bush(x,y,U(.4,.8),U(.3,.85),shade(rng.choice(((.300,.372,.140),(.21,.30,.12))),U(.7,1.05)),rng,14);put+=1
        LEAVES.append((leaf,len(shore.sprays)))
    shore.ROUND=1.
    # Grass that the cars leave standing at the edges.
    with named('roadside',True):
        put=0
        while put<230:
            x,y=U(-3,8),-17.5-27*rng.random()**1.25
            r=float(off(x,y) if y<-21.5 else shore.near_road(x,y))
            if not .98<r<1.9 or rng.random()>1.25-.55*(r-.9)/1.:continue
            tuft(x,y,U(.10,.26),rng,rng.choice(((.36,.45,.17),(.42,.49,.20),(.31,.41,.15),(.54,.52,.26))));put+=1
    with named('roadside',True):boxes(rng)
    print('roadside',len(tri)-first,'triangles, of them ground',n,'leaves',2*(LEAVES[-1][1]-LEAVES[0][0]))
def leaves(first):
    """`first` is the triangle at which shore.leaves() begins. It makes two of every spray."""
    furniture.PROPS['roadside'][1].extend((first+2*a,first+2*b) for a,b in LEAVES)
