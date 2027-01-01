"""The green cord from Maj's tin. It is let fall over the floats and the lid and comes to rest there, so that every loop really passes over or
under the next one and nothing runs through anything. Plain numbers, no Blender."""
import math, random
from math import sin, cos, pi
import numpy as np
def settle(solids,rim,floor,inside,radius=.0017,long=1.75,seed=3,steps=1700,wide=.053):
    """`solids` are capsules (a, b, r) that lie under it, `rim` the lid as (middle, turn, half width, half depth, height), all in the cord's
    own frame with the counter at -inside. `floor` is the height of the counter, `inside` that of the floor of the lid."""
    rng=np.random.default_rng(seed);step=.0040;n=int(long/step);s=np.linspace(0,1,n);U=rng.uniform
    def wander(k,a):return sum(a/(1+.6*i)*np.sin(2*pi*(k*(i+1)*.7*s+U()))for i in range(3))
    # Loops of all sizes on their way down, as they come out of a tin they have lain in for years.
    turn=2*pi*(9.5*s+.22*wander(3,1.)+U());size=.027+.015*wander(4,1.);p=np.stack([size*np.cos(turn)+wander(2.3,.012),size*.85*np.sin(turn)+wander(2.9,.010),.026+.052*s+.016*wander(8,1.)],1)
    old=p.copy();rest=step;pairs=np.triu_indices(n,6);capsules=[(np.array(a,float),np.array(b,float),r) for a,b,r in solids];o,a,hw,hd,high=rim;c_,s_=cos(a),sin(a)
    for k in range(steps):
        r=radius*min(1.,.25+k/(steps*.45));speed=(p-old)*(.965 if k<steps*.8 else .60);old=p.copy();p=p+np.clip(speed,-.0012,.0012);p[:,2]-=.000016*(k<steps*.88)
        for _ in range(6):
            for q in (0,1):
                i=np.arange(q,n-1,2);d=p[i+1]-p[i];l=np.linalg.norm(d,axis=1)[:,None];m=d*(1-rest/np.maximum(l,1e-9))*.5;p[i]+=m;p[i+1]-=m
            # Nylon is stiff: it takes no tight bend, and it holds itself up on its own loops.
            for g,least in ((2,1.96),(5,4.55),(10,7.3)):
                d=p[g:]-p[:-g];l=np.linalg.norm(d,axis=1)[:,None];m=d*np.minimum(0,1-least*rest/np.maximum(l,1e-9))*.36;p[:-g]+=m;p[g:]-=m
        for _ in range(1 if k<steps*.88 else 5):
            i,j=pairs;d=p[i]-p[j];near=(np.abs(d)<2*r).all(1);i,j,d=i[near],j[near],d[near];l=np.linalg.norm(d,axis=1);w=(l<2*r)&(l>1e-9);i,j,d,l=i[w],j[w],d[w],l[w]
            m=(d/l[:,None])*((2*r-l)*.42)[:,None];np.add.at(p,i,m);np.add.at(p,j,-m)
        for u,v,e in capsules:
            f=np.clip(((p-u)@(v-u))/((v-u)@(v-u)),0,1)[:,None];d=p-(u+(v-u)*f);l=np.linalg.norm(d,axis=1);w=l<e+r;p[w]+=d[w]/l[w,None]*(e+r-l[w])[:,None]
        x=(p[:,0]-o[0])*c_+(p[:,1]-o[1])*s_;y=-(p[:,0]-o[0])*s_+(p[:,1]-o[1])*c_;out=np.maximum(np.abs(x)-hw,np.abs(y)-hd)
        # Over the rim, on the floor of the lid within it, and on the counter outside.
        base=np.where(out<-.0035,inside,np.where(out<.0025,high,floor))+r;p[:,2]=np.maximum(p[:,2],np.where(np.abs(out+.0005)<.006,np.minimum(base,p[:,2]+.0006),base))
        l=np.hypot(p[:,0],p[:,1]);w=l>wide-r;p[w,:2]*=((wide-r)/l[w])[:,None]
        if k>steps*.5:held=p[:,2]<base+.001;p[held,:2]=old[held,:2]+(p[held,:2]-old[held,:2])*.5
    d=np.linalg.norm(p[pairs[0]]-p[pairs[1]],axis=1);return p,dict(points=n,height=round(float(p[:,2].max()+r),4),low=round(float(p[:,2].min()-r),4),wide=round(float(np.hypot(p[:,0],p[:,1]).max()+r),4),closest=round(float(d.min()/(2*r)),3),speed=float(np.abs(p-old).max()))
