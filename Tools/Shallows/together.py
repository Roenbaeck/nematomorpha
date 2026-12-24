"""What several people share in stretches found and sand: where Tomas is, and who has hold of him.

    from together import *
    him=carried()                                       his finished act, 14 s; lying() is the loop at SAND
    hold('johan',t)                                     dict(armpit=, wrist=, upper=, side=) to put the hands at
    me.go(t,escort('johan'),START,STOP,'drag',keys=HAUL)   walks backwards beside him at his pace
    pressing(t), heel(t)                                eight presses in 131 frames, and the point pressed on

He is brought in on his back, head first. The bringers walk backwards towards the shore, facing his
feet. Johan has his right arm and is on the side of the pier (+x), Sara has his left. Their inner
hand is under his armpit and the outer one round his wrist: Johan's left and right, Sara's right and
left. `t` may be one time or many. Points come back as (3,) or (n, 3) in the world.

    found   his hips go from (-2.10, 4.90) to (-3.10, 0.90) along PATH, fast at first and in tugs when
            the lake no longer carries him. Elin pushes at feet(t) until LOOSE.
    sand    hips at SAND, head at heading HEAD, a little towards the kiosk. His right side is the lake
            side, where the pier and the player are: Johan and later medic.near kneel there, facing
            LAKESIDE+pi. The face is turned to the left, away from the player.
"""
import sys;sys.dont_write_bytecode=True
from functools import cache
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Cast'))
from acting import *

SPOT=np.array([-1.62,5.83]);SAND=np.array([-3.30,-.35]);ELIN=np.array([.35,8.75])
HEAD=-.10                                       # heading from his hips to his head at SAND
LAKESIDE=HEAD+pi/2                              # the way from him to Johan
FOUND=14.;LOOP=131                              # seconds, frames
PATH=Route((-2.10,4.90),(-2.48,3.45),(-2.86,2.0),(-3.10,.90),SAND)
END=float(PATH.s[np.linalg.norm(PATH.xy-[-3.10,.90],axis=1).argmin()])
START,STOP,LOOSE=.5,13.6,4.7
# Relative speed. They get a new grip at 6 s and once more when he lies on the bottom.
HAUL=((START,0),(1.5,1.),(5.0,1.),(5.9,.55),(6.8,.9),(8.6,.62),(9.7,.18),(10.4,.62),(11.5,.5),(12.0,.15),(12.6,.5),(STOP,0))
AHEAD=dict(johan=.86,sara=.90);ASIDE=dict(johan=.46,sara=.43);ARM=dict(johan=-1,sara=1)
flank=lambda h:way(np.asarray(h,float)-pi/2)     # his left when he lies on his back, head at heading h

def along(t):
    """How far his hips have come along PATH in stretch found."""
    fine=clock(FOUND);return np.interp(t,fine,travel(fine,END,*HAUL))
def hips(t):
    """Place of his hips on the ground and the heading of his head."""
    return PATH.at(along(t))
def escort(who):
    """The way of a bringer's hips, for go with 'drag' or 'pull' and keys=HAUL."""
    xy,h=PATH.at(np.linspace(0,END,9));return Route(*(xy+way(h)[:,:2]*AHEAD[who]+flank(h)[:,:2]*ARM[who]*ASIDE[who]))

@cache
def carried():
    """Limp, on his back, drawn by the arms. The lake carries him until his heels and hips drag.
    Elin holds his feet up until she loses them."""
    t=clock(FOUND);n=len(t);him=Actor('tomas');xy,h=hips(t);J=him.J
    v=np.gradient(along(t))*RATE;tug=soft(np.gradient(v)*RATE,2);bed=Bed.height(*xy.T);shoal=soft(ease(-.62,-.08,bed),4)
    lag=soft(tug,3);tilt=.15+.34*shoal+.05*np.tanh(lag)
    a,more=him.afloat(t,xy,h+.05*np.sin(.9*t+.6)*(1-shoal),depth=.13-.05*shoal,tilt=tilt,droop=mix(-.17,.42-.16*shoal,ease(LOOSE,LOOSE+1.4,t)),look=1.40,sway=1-.7*shoal,arms=False,seat=.17)
    # The head hangs back between the bringers and rolls a little with every tug.
    roll=.05*np.sin(1.7*t)*np.interp(t,[0,.8],[.4,1])+.10*np.tanh(1.5*lag);a.turn('head',about(way(h),roll))
    hands=[]
    for s in(-1,1):
        # The wrists are at the hips of whoever pulls, above the water.
        p=np.c_[xy+way(h)[:,:2]*(.74+.015*np.tanh(lag))[:,None]+flank(h)[:,:2]*s*(.54 if s<0 else .45),np.maximum(bed+.42,.10)+.04*shoal+.012*np.sin(2.1*t+s)]
        hands.append(dict(side=s,weight=1.,at=p,elbow=[.7,.25,-.6],curl=1.05 if s<0 else .5,touch='wrist',flex=.8,reach=None))
    return a.settle(stage(),**{**more,'hands':hands}).clear()

@cache
def lying():
    """On his back on the sand. The breastbone gives with every press and the rest of him hardly moves."""
    t=np.arange(LOOP)/RATE;him=Actor('tomas')
    a,more=him.lie(t,SAND,HEAD,ground=stage(),look=.95)
    # His right arm lies out from the body, between the knees of whoever presses.
    h,side=way(HEAD)[:2],way(HEAD+pi/2)[:2];q=SAND+h*.245+side*.60
    more['hands'][0].update(at=np.r_[q,float(Bed.height(*q))+.034],finger=np.r_[side*.95-h*.30,-.04],palm=[0,0,1.])
    out=a.settle(stage(),wrap=True,**more).clear()
    push=pressing(t);late=np.roll(push,2)
    for part,d in dict(chest=.046,neck=.012,clavicle_l=.016,clavicle_r=.016).items():out.p[:,B[part]]-=Z*(d*(push if part=='chest' else late))[:,None]
    return out

def point(act,joint,t,offset=(0,0,0)):
    """Where a joint of an act, or a point fixed to it, is at any time."""
    p=act.at(joint,offset);x=np.asarray(t,float)*RATE
    if act.loop:x=x%len(p);p=np.concatenate([p,p[:1]])
    return np.stack([np.interp(x,range(len(p)),p[:,i]) for i in range(3)],-1)
def hold(who,t,act=None):
    """The arm that `who` has: goals for the hands, and `side`, the way from his chest to them."""
    act=act or carried();s=ARM[who];tag=SIDE[s];J=act.actor.J;u,f,w=J['upper'+tag],J['fore'+tag],J['hand'+tag];h=hips(t)[1]
    return dict(armpit=point(act,'upper'+tag,t,(f-u)*.30)-Z*.055,upper=point(act,'upper'+tag,t,(f-u)*.55),wrist=point(act,'fore'+tag,t,(w-f)*.90),side=flank(h)*s)
def feet(t,act=None):
    """The ankles, left and right, for Elin's hands."""
    act=act or carried();return point(act,'foot_l',t),point(act,'foot_r',t)
def head(t,act=None):return point(act or carried(),'head',t,(0,-.02,.09))
def chest(t,act=None):return point(act or carried(),'chest',t,(0,-.10,.10))
@cache
def breastbone():
    """Where the heel of the hand goes at SAND between two presses: on the skin or the shirt."""
    out=lying();J=out.actor.J;k=.45;xy=out.p[0,B['chest'],:2]*(1-k)+out.p[0,B['neck'],:2]*k
    return np.r_[xy,out.top(xy,0,.05)]
def heel(t):
    """That point as it goes down and up, 46 mm. Eight times in LOOP frames, first down from t 0."""
    return breastbone()-Z*.046*pressing(t)[...,None]

if __name__=='__main__':
    a,b=carried(),lying();judge('tomas.carried',a);judge('tomas.lying',b);print('breastbone',breastbone().round(3),'sand',float(Bed.height(*breastbone()[:2]).round(3)))
    for q in(0,2,4,LOOSE,6,7.5,9,11,14):
        j=hold('johan',q);s=hold('sara',q);print('%4.1f  hips %s  depth %.2f  head %s  armpit %s  wrist %s | armpit %s  wrist %s  feet %s'%(q,hips(q)[0].round(2),-Bed.height(*hips(q)[0]),head(q).round(2),j['armpit'].round(2),j['wrist'].round(2),s['armpit'].round(2),s['wrist'].round(2),np.mean(feet(q),0).round(2)))
