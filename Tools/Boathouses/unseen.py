"""Finds what nobody can see from any place where the player stands or walks, so that world.py can leave it out.

The game never lets the player off the ways in README.md. The backs of the sheds, the undersides of the stones and
the ground below the floors cost as much as anything else, and are in no picture. A triangle stays if some eye along the
ways sees a part of it, directly or in the water, or if the light from above meets it first, since it then throws shade.
"""
import math, random, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mesh import LONG, SHORT, TIMBER, GROUND, TILE, BARK, LEAF, GRANITE, BLADE
import land
SUN=(.3714,.2971,.8797)      # sun() in Lake.metal at dusk and here
EYE=1.525
# Every way the player goes, as (points, how far to either side one may stray, how close together). They are those of
# way(from:to:) in Boathouses.swift: whoever adds one there has to add it here and run world.py again, or there are holes.
WAYS=(([(-10.8,-15.2),(-10.1,-12),(-9.8,-6.5),(-8.6,-1.3)],.3,1.3),([(-10.8,-15.2),(-6.4,-11.9),(.8,-11.5),(5.35,-9.35)],.3,1.2),
    ([(-8.6,-1.3),(-6.6,-.75),(-4.4,-.42),(-1.2,-.70),(2.15,-.45)],.2,1.1),([(-4.4,-.45),(-2.9,-.95),(-2.5,-3.2),(-2.5,-9),(2.5,-10),(5.35,-9.35)],.25,1.1),
    ([(2.15,-.45),(-.6,-.8),(-2.3,-1.2),(-2.5,-3.6)],.2,1.1),([(-6.8,-17.2),(-1.5,-14.2),(3.2,-11.6),(5.35,-9.35)],.3,1.2),
    ([(5.35,-9.35),(5.15,-7.5),(4.9,-3),(4.85,1.2),(4.75,2.75)],.25,.7),([(4.9,-3),(5.3,-6.6),(6.3,-7.5)],.25,.8),([(5.35,-9.35),(6.2,-8.3),(6.3,-7.5)],.25,.7),
    # The walk is a curve through these points, and swings out where it is long between them.
    ([(-2.55,-3.8),(-2.85,-5.6),(-2.9,-7.2),(-2.6,-8.6)],.2,1.),([(-8,-13.3),(-3,-11.4),(3.2,-10.9)],.25,1.4),([(4.8,-9.7),(5.6,-9.1)],.25,.8),
    ([(6.2,-7.0),(6.0,-10),(6.0,-15.7)],.6,.8),([(7.25,-8.95),(6.2,-7.9)],.2,.7),([(-6.8,-17.2)],.25,1.),([(6.0,-15.7)],.5,1.))
def height(x,y):
    if 4<x<8.4 and y>-7.6:return .42 if y>-2.4 and x<5.45 else .5
    return .42 if y>0 else float(land.ground(x,y))
def eyes():
    rng=random.Random(5);out=[]
    for points,wide,step in WAYS:
        for a,b in zip(points,points[1:]) if len(points)>1 else [(points[0],points[0])]:
            n=max(1,round(math.dist(a,b)/step))
            for i in range(n+1):
                q=i/n;x,y=a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q
                for k in ((0,)if wide<.25 else (-1,1)):out.append((x+k*wide*rng.uniform(.5,1),y+wide*rng.uniform(-.6,.6),height(x,y)+EYE+rng.uniform(-.08,.08)))
    rng.shuffle(out);return out
def wanted(data,indices,fixed,loose,always=()):
    """True for every triangle that has to stay. `fixed` are the ranges of solid things that never move, and `loose` those
    of leaves and grass, which hide nothing. `always` stay without a test."""
    start=time.time();P=data[:,:3].astype(float);keep=np.ones(len(indices),bool);solid=np.concatenate([np.arange(a,b) for a,b in fixed]);kind=np.floor(data[indices[:,0],3]+.5).astype(int)
    solid=solid[~np.isin(kind[solid],(BLADE,LEAF))];all_=[tuple(p) for p in P.tolist()];tree=BVHTree.FromPolygons(all_,indices[solid].tolist());cast=tree.ray_cast;E=eyes();print('eyes',len(E),flush=True)
    rng=np.random.default_rng(3)
    def test(ids,shares):
        """Which of these triangles an eye sees at the places given by `shares`. Walls, stones and ground have a
        front. Other things may be thin, and are tried from both sides."""
        thin=~np.isin(kind[ids],(LONG,SHORT,TIMBER,GROUND,TILE,BARK,GRANITE))
        T=P[indices[ids]];q=np.einsum('kj,njc->nkc',shares,T);n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);n/=np.maximum(1e-12,np.linalg.norm(n,axis=1,keepdims=True));m=data[indices[ids],4:7].astype(float).sum(1);n*=np.sign((n*m).sum(1)+1e-9)[:,None];found=np.zeros(len(ids),bool)
        for x,y,z in E:
            for low in (False,True):
                left=np.flatnonzero(~found);o=np.array((x,y,-z if low else z))
                if not len(left):return found
                for k in range(len(shares)):
                    left=left[~found[left]];p=q[left,k];d=p-o;r=np.linalg.norm(d,axis=1);d/=r[:,None];ok=thin[left]|((d*n[left]).sum(1)<.12)
                    if low:
                        # What the water shows starts on its way from the water, not from the eye below it.
                        ok&=(p[:,2]>.0)&(r<60);t=z/np.maximum(1e-6,d[:,2]);w=o+d*t[:,None];ok&=w[:,1]>land.line(w[:,0])-.1-3.4*((w[:,0]>2.4)&(w[:,0]<4.1))-2.4*((w[:,0]>4.1)&(w[:,0]<8.3));from_=w+[0,0,.004]
                    left,p,d=left[ok],p[ok],d[ok]
                    if low:from_=from_[ok];r=np.linalg.norm(p-from_,axis=1)
                    else:from_=np.broadcast_to(o,p.shape);r=r[ok]
                    # A sample counts as seen when nothing is hit until just before it.
                    for i,a,b,l in zip(left.tolist(),from_.tolist(),d.tolist(),r.tolist()):
                        if l<.1 or cast(a,b,l-.012-.002*l)[0] is None:found[i]=True
        return found
    T=P[indices];size=np.maximum.reduce([np.linalg.norm(T[:,a]-T[:,b],axis=1) for a,b in ((0,1),(1,2),(2,0))])
    corners=np.array([[1/3]*3,[.90,.05,.05],[.05,.90,.05],[.05,.05,.90]]);more=np.concatenate([corners,[[.46,.46,.08],[.46,.08,.46],[.08,.46,.46],[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]],rng.dirichlet((1,1,1),3)])
    for ids,shares in ((solid[size[solid]<.10],corners),(solid[size[solid]>=.10],more)):keep[ids]=test(ids,shares);print('seen',int(keep[ids].sum()),'of',len(ids),round(time.time()-start),'s',flush=True)
    # The first thing the light meets throws the shade.
    dark=solid[~keep[solid]&(kind[solid]!=GROUND)&((size[solid]>.15)|(T[solid,:,2].min(1)>1.6))];c=P[indices[dark]].mean(1)
    for i,p in zip(dark.tolist(),c.tolist()):
        if cast(Vector(p)+Vector(SUN)*.006,SUN,40)[0] is None:keep[i]=True
    # Neighbours on the same smooth surface stay with what is seen, so that no edge can show.
    touched=np.zeros(len(P),bool);touched[indices[solid[keep[solid]]].ravel()]=True;keep[solid]|=touched[indices[solid]].any(1)
    for a,b in always:keep[a:b]=True
    # Leaves and blades go one plant at a time: a card or a blade is a handful of triangles that share their points.
    for a,b in loose:
        ids=np.arange(a,b);label=np.arange(len(P))
        for _ in range(12):
            low=label[indices[ids]].min(1)
            for k in range(3):np.minimum.at(label,indices[ids,k],low)
        own=label[indices[ids,0]];found=test(ids,corners);some=np.zeros(len(P),bool);some[own[found]]=True;keep[ids]=some[own];print('plants',int(keep[ids].sum()),'of',len(ids),round(time.time()-start),'s',flush=True)
    return keep
