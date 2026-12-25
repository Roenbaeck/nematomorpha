"""Tomas: he wades out, stands and listens, and goes in under the pier. Later he is brought back.

How he is carried and where he lies is in together.py, because others have hold of him there.
"""
import sys;sys.dont_write_bytecode=True
from functools import cache
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from together import *

FACE=pi/2                                       # towards the pier
EDGE=-.985                                      # its west side; the beam behind it reaches down to z .125
def part(a,i,j):
    """Frames i to j of an act."""
    out=Frames(a.who,a.r[i:j],a.p[i:j],False,hair=a.hair[i:j],record=dict(a.record,misses=[(w,d,f-i) for w,d,f in a.record['misses']],
        loose={s:v[i:j] for s,v in a.record['loose'].items()},hold={s:v[i:j] for s,v in a.record['hold'].items()},
        plants={s:[(max(f,i)-i,min(f+n,j)-max(f,i),*q) for f,n,*q in v if f+n>i and f<j] for s,v in a.record['plants'].items()}),ground=a.ground);return out
def calmer(a,k):
    """Less of every movement, about the pose it moves around. For small movements only."""
    middle=even(a.r.mean(0));a.r=partway(np.broadcast_to(middle,a.r.shape),a.r,k);a.p=a.p.mean(0)+k*(a.p-a.p.mean(0));return a
def wading(a,deep,lean=.10,twist=.8,roll=.5):
    """Walking against water. The trunk leads, the hips turn further into each step, and the
    shoulders go with them instead of against them. `deep` says how much, 0 to 1."""
    base=np.unwrap(a.face);out=[];h=yaw(base);n=len(a);deep=np.array(np.broadcast_to(deep,(n,)),float)
    for part_,k in(('pelvis',1.),('spine',.7),('chest',.35)):
        r=T(h)@a.rot[part_];q=np.arctan2(r[:,1,0],r[:,0,0]);side=np.arcsin(np.clip(r[:,2,0],-1,1));q=q-soft(q,30);side=side-soft(side,30)
        if part_=='pelvis':turn,tip_=q,side
        a.rot[part_]=yaw(deep*twist*k*turn)@h@tip(-deep*roll*k*tip_)@T(h)@a.rot[part_]
    return a.bow(lean*deep,hips=.35)

@cache
def listen():
    """So still that it is wrong. The water moves him a little, and he breathes."""
    him=Actor('tomas');t=clock(13);a=him.waiting(t,SPOT,FACE,sway=.5,wide=1.15).steady(6).looped(360);t=t[:360];p=2*pi*t/12
    a.breathe(t,.016,.25)
    out=a.settle(stage(),still=True,wrap=True,curl=.34,look=dict(at=(-.35,5.99,.28),weight=1.,tilt=.26,live=.25))
    out=calmer(out,.45)
    # The lake leans on him: a slow sway about the ankles.
    x,y=.007*np.sin(p)+.003*np.sin(3*p+1),.010*np.sin(2*p+.6);share=np.clip((out.p[:,:,2]-Bed.height(*SPOT)-.10)/1.0,0,1.5)
    out.p[:,:,0]+=x[:,None]*share;out.p[:,:,1]+=y[:,None]*share;return out

def wade():
    him=Actor('tomas');early=36;t=np.arange(16*RATE+1+early)/RATE-early/RATE
    way_=Route((-3.72,-1.62),(-3.40,-.60),(-3.02,1.2),(-2.20,3.8),SPOT);s0=float(way_.s[np.linalg.norm(way_.xy-[-3.4,-.6],axis=1).argmin()]);L=way_.length
    # He is on his way when the film ends. The water slows him, the cold does not.
    keys=((-1.15,0),(-.55,.74),(2.8,.74),(4.5,.66),(7.,.56),(9.5,.50),(11.5,.47),(12.5,0))
    a=him.go(t,way_,-1.15,12.5,'slow',keys=keys,stride=.86,after=him.waiting(t,SPOT,float(way_.way[-1]),3.6,frame=len(t)-1,wide=1.1).steady())
    for s in(-1,1):a.hold[s][t>12.65]=True
    deep=ease(-.05,-.75,Bed.height(*way_.at(travel(t,L,*keys))[0].T))
    wading(a,deep*(1-ease(11.9,12.8,t)))
    last=float(way_.way[-1]);a.over(him.turning(t,SPOT,last,FACE,12.7,after=him.waiting(t,SPOT,FACE,5.,frame=len(t)-1,wide=1.15).steady()),ease(12.35,12.75,t))
    look=dict(at=np.where((t<11.5)[:,None],[-1.0,7.4,.3],[-.35,5.99,.28]),weight=.55+.45*ease(12.3,13.6,t),tilt=.26*ease(12.9,15.2,t),smooth=6,live=mix(.8,.3,ease(12.5,14.5,t)))
    rest=listen();out=a.settle(stage(),look=look,curl=.34,pins=rest.pins(0,len(t)-1)).into(rest,1.6);return part(out,early,len(t))

def trailing(ends,start,lengths,floor,roof):
    """A chain drawn by one end. `ends` is the way of the hands, `start` where shoulders and hips are
    at first. The arms are slack until they are straight, the trunk is stiff. It goes down first,
    under a `roof` that depends on how far in it is."""
    q=[np.array(p,float) for p in start];out=[]
    for lead in ends:
        for k,(l,stiff) in enumerate(lengths):
            p=q[k];p[2]=min(p[2],np.interp(p[0],*roof));d=p-lead;far=np.linalg.norm(d)
            if stiff or far>l:p=lead+d*l/far
            p[2]=max(min(p[2],np.interp(p[0],*roof)),float(Bed.height(p[0],p[1]))+floor[k]);q[k]=p;lead=p
        out.append(np.array(q))
    return np.array(out)
def dragged(ends,start,l,floor,sink):
    """A foot that stands until the leg above it is straight, and then follows and sinks."""
    p=np.array(start,float);out=[]
    for i,e in enumerate(ends):
        d=p-e;far=np.linalg.norm(d)
        if far>l:p=e+d*l/far
        if np.linalg.norm(p-start)>.02:p[2]-=sink
        p[2]=max(p[2],float(Bed.height(p[0],p[1]))+floor+.06*min(1,np.linalg.norm((p-start)[:2])/.5));out.append(p.copy())
    return np.array(out)

@cache
def reaching():
    """The first half of going under: down from the hips until the arms are in beneath the boards."""
    him=Actor('tomas');t=clock(9);rest=listen();a=him.waiting(t,SPOT,FACE,wide=1.15).steady();hands=[]
    down=curve(t,(.45,0),(1.25,.42),(2.25,1.16));a.bow(down,hips=.80);a.root[:,0]-=.27*np.sin(down);a.root[:,1]-=.18*ease(.5,2.2,t)
    for s in(-1,1):
        # One hand sets off before the other. Both come in under the beam, open and palms up.
        late=.14*(s<0);w=ease(.70+late,1.7+late,t);x=-1.10+.31*ease(1.2+late,2.2+.5*late,t);z=.30-.26*ease(.9+late,1.8+.5*late,t)-.02*ease(2.2,2.6,t)
        hands.append(dict(side=s,weight=w,at=np.c_[x,SPOT[1]-.13+.12*s+0*t,z],curl=.36-.16*ease(1.2,2.1,t)+.25*ease(2.25,2.6,t),touch='wrist',reach=None))
    look=dict(at=passing(t,(0,(-.35,5.99,.28)),(1.3,(-.6,5.80,.02)),time=1.),weight=1-.35*ease(.6,2.,t),tilt=.26-.12*ease(.9,2.2,t),smooth=4,live=.25)
    return a.settle(stage(),hands=hands,look=look,drop=.035*ease(.6,2.2,t),pins=rest.pins(0,0)).after(rest,.9,0)

def under():
    """He reaches in under the boards with both hands, as if somebody were there, and is drawn in
    after them. Hands, shoulders, hips and shoes pass the same place one after another."""
    him=Actor('tomas');J=him.J;t=clock(9);n=len(t);first=reaching();i0=round(2.30*RATE);g=t[i0:]-t[i0]
    middle=lambda b:.5*(first.at(b+'_l')+first.at(b+'_r'));w0,s0=(middle(b)[i0] for b in('hand','upper'));p0=first.p[i0,0]
    # The way of his hands under the pier. It bends so that he lies along it, and not across.
    way3=np.array([w0,(-.42,5.67,-.13),(.05,5.68,-.55),(.48,5.95,-.86),(.52,6.90,-1.11),(.42,7.90,-1.30)]);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(way3,axis=0),axis=1))]
    fine=np.linspace(0,k[-1],400);path=soft(np.stack([np.interp(fine,k,way3[:,c]) for c in range(3)],1),14);path[0]=w0;s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    d=travel(g,s[-1],(0,0),(.22,.10),(.62,1.),(1.3,1.),(2.4,.45),(4.2,0));hand=np.stack([np.interp(d,s,path[:,c]) for c in range(3)],1)
    trunk=J['upper_l'][2]-J['pelvis'][2]
    q=trailing(hand,[s0,p0],[(him.arm*.985,0),(trunk,1)],(.25,.14),([-1.22,-.98],[.12,-.05]))
    lead=lambda x,first_:np.concatenate([np.tile(first_,(i0,)+(1,)*np.ndim(first_)),x]);q=lead(q,np.array([s0,p0]));hand=lead(hand,w0);S,P=(soft(q[:,c],2.5) for c in(0,1))
    a=him.still(n);z=unit(S-P);y=unit(Z-dot(z,Z)[:,None]*z);body=axes_of(np.cross(y,z),y,z)        # face down: the back is up
    # The head goes down between the arms before it comes to the beam.
    up=.26*ease(3.3,3.9,t);neck=body@nod(.10+.20*gate(2.4,2.75,3.2,4,t)-up)
    for part_,r in dict(pelvis=body,spine=body,chest=body,neck=neck,head=neck@nod(.12+.30*gate(2.35,2.7,3.2,4,t)-up)@tip(.10)).items():a.rot[part_]=np.array(r)
    a.root[:,:2]=P[:,:2];a.face=np.unwrap(heading(z));a.free[:]=1;feet=[];hands=[];across=unit(body[:,:,0]*[1,1,.3])
    w=ease(t[i0]+.02,t[i0]+.42,t)
    for s_ in(-1,1):
        tag=SIDE[s_];hip=P+mul(body,J['thigh'+tag]-J['pelvis']);a.hold[s_][:]=False;stood=first.at('foot'+tag)[i0]
        A=lead(dragged(hip[i0:],stood,him.leg*.985,.085,.006),stood);A=soft(A,2.);gap=np.linalg.norm(A-stood,axis=1);loose=ease(.0,.30,gap)
        shin=unit(A-hip);toes=unit(shin*.85-Z*.35+across*s_*.30);pose=axes(toes,-shin)@axes(np.array([0,-1.,0]),Z).T
        feet.append(dict(side=s_,weight=1.,at=A,sole=partway(first.turn('foot'+tag),pose,loose),part='ankle',knee=mix(first.turn('pelvis')@np.array([.1*s_,-1.,.1]),mul(body,np.array([.2*s_,-1.,.1])),w[:,None])))
        hands.append(dict(side=s_,weight=1.,at=hand+across*s_*mix(.12,.15,ease(3,4,t))[:,None],curl=.5,touch='wrist',reach=None,flex=.8))
    gone=a.settle(stage(),height=(P[:,2],1.),feet=feet,hands=hands)
    out=Frames('tomas',partway(first.r,gone.r,w[:,None]),mix(first.p,gone.p,w[:,None,None]),record=dict(first.record,hold={k:v&(t<2.6) for k,v in first.record['hold'].items()},loose={k:np.maximum(v,t>2.6) for k,v in first.record['loose'].items()}),ground=stage())
    return out

ACTS={'tomas.wade':(False,wade),'tomas.listen':(True,listen),'tomas.under':(False,under),'tomas.carried':(False,carried),'tomas.lying':(True,lying)}
