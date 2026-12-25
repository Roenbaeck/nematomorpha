"""Direct anybody on any ground with recorded movement.

An act is made in three steps. Pick recordings, place them and lay them over each other (a Take).
Settle that on the ground, with goals for hands, feet and eyes (Frames). Judge it and look at it.

    from acting import *
    def wade():
        him=Actor('tomas');t=clock(16)                                # 30 frames a second
        way_=Route((-3.4,-.6),(-3.0,1.2),(-2.1,3.8),(-1.62,5.83))
        a=him.go(t,way_,.2,12.5,'heavy')                              # sets off at .2 s, stands at 12.5 s
        last=float(way_.way[-1])
        a.over(him.turning(t,way_.xy[-1],last,pi/2,12.75),ease(12.45,12.8,t))
        return a.settle(stage(),look=dict(at=(0,6.2,.3),weight=ease(12.3,13.6,t),tilt=.2*ease(13,15,t)))

    judge('tomas.wade',wade())
    blender -b --factory-startup -P Tools/Cast/preview.py -- sheet.png tomas.wade --count 12 --view side,front

Places are metres in the world, as in Tools/Shallows/README.md. Heading 0 faces -y, pi/2 faces +x.
Somebody's own left is way(face+pi/2). `t` and every weight, place or angle may be one value or one
per frame. ease(a,b,t) goes from 0 to 1, gate(a,b,c,d,t) goes up and comes down again, curve(t,(time,
value),...) runs through values, passing(t,(time,place),...) moves a point from place to place.

GROUND  stage() is the beach and the lake bed. stage(True) also has the boards of the pier, and
stage(t>3.6) has them from then on. Feet follow the slope and stand still where they are planted.
The water does nothing by itself. Slow a wader down with `keys` in go, and pick a hand height.

WALKING  him.go(t,Route(...),start,stop,gait,keys=((time,speed),...)) stands, walks and stands. The
steps follow the distance, so give a speed near the gait's own: slow 1.06 m/s, heavy .81, careful .67,
steady 1.21, brisk 1.38, run 2.80, and backwards, bent over a load, drag and pull .45. The Route of a
drag is the way he goes, not the way he faces. `before` and `after` take other performances than quiet
standing. walk() is the bare walk. Up to 30 degrees of turn fit in the last step, more needs turning().
STANDING  him.waiting(t,at,face), or for a loop him.waiting(clock(13),at,face).looped(360) settled with
still=True, wrap=True. him.clip(name,seconds).stand(at,face) does the same with any recording.

    a.over(b,w,legs=0,pelvis=.3)    b over a. w is the share; legs, right, left, head, pelvis differ from it
    a.bow(.4,hips=.5)               bend forward; a.turn('chest+',yaw(.2)) turns the body from the chest up
    a.breathe(t,.014,.25)           for poses that would stand still. Whole breaths in a loop.
    a.steady(5,w)                   takes the tremble out of standing still. 18_08 needs it. wrap=True for a loop.

GOALS for settle
    hands=[dict(side=1,weight=w,at=(x,y,z),...)]  side 1 is left, -1 right. at=(x,y) lies on the ground,
        at=None keeps the hand where the recording has it, on the ground with frame='ground'.
        frame   'world', or a part of the body ('chest', 'pelvis', 'head', 'calf_l', 'heading'). There
                `at` is a point on Elin at rest, on her left side: shoulder (.16,-.02,1.27), hip (.09,0,.82),
                eyes (.03,-.14,1.50). It is mirrored for the right and moved to other bodies by itself.
                On a leg it is counted from the joint, and in 'heading' from the ground under the hips.
        touch   what is at that point: 'palm', 'heel', 'grip', 'tips' or 'wrist'
        finger, palm   which way they point. Leave both out for a loose wrist, the safest choice.
        elbow   [out, back, up]. Leave it out unless it looks wrong. curl 0 is flat, .8 a grip.
        reach   the body bows, turns and then bends its knees until the arm is no longer than this
                share. None keeps the body where it is. face=0 keeps it from turning. straight=True
                also raises it until the arms are straight.
    feet=[dict(side=1,weight=w,at=...,sole=,knee=)]   a foot anywhere, in the air too
    steps=[dict(side=1,t0=,t1=,at=(x,y),face=)]       chosen footprints between two times
    pins={1:[(frame,(x,y),face)]}                     moves the footprint that is down in that frame
    kneel=dict(l=w,r=w,back=.1)  the toes stay where they stood and the knees land .4 m in front. One
        knee a little before the other looks best. at={1:(x,y),-1:(x,y)} places the knees instead.
    sit=dict(weight=1)           height=(z,w) hips at a height       drop=.05 bent knees
    look=dict(at=(x,y,z) or yaw=,pitch=, weight=, tilt=, down=)      the neck gives up beyond 65 degrees

POSTURES
    kneeling     a=her.waiting(t,at,face).settle(stage(True),kneel=dict(r=ease(.4,1.6,t),l=ease(1.2,2.2,t)),
                     hands=[dict(side=s,weight=ease(1.9,2.6,t),at=(-.93,6.1-.17*s,DECK),finger=[-1,0,-.1],
                     palm=[0,0,-1],curl=.06) for s in(-1,1)])
    pressing     him.still(n).place(at,face), kneel=dict(weight=1,at={...},back=.02) with the knees .3 m from
                     the middle of the chest and the hips .42 m, both hands at the same point, 2 cm apart in
                     height, touch='heel', palm=[0,0,-1], reach=.998, straight=True, smooth=0, and hips=.75
                     for settle. pressing(t) is the rhythm, body.top((x,y)) the height of his chest.
    sitting      him.clip('82_05',seconds).stand(at,face), sit=dict(weight=1), hands at=None, frame='ground'
                     for propped hands. For arms on the knees bow(.35) and frame='calf_l', at=[-.02,-.10,.02].
    getting up   him.floor(clip,seconds,at,face,frame) plays rolling, crawling and rising as recorded. From a seat,
                     one recording onto hands and knees and another from there, together at frame 78:
                     one=him.floor('111_06',curve(t,(0,5),(2.6,8.3),(7.5,8.7)),at,face,78)
                     two=him.floor('140_01',curve(t,(0,2.5),(2,2.6),(6.2,5.4),(7.5,6.3)),at,face,78,stood=(4.6,6))
                     one.over(two,ease(2.2,3.2,t)).settle(stage()).after(seat,1.6,0).clear()
    lying        a,args=him.lie(t,at,head_to,up=True,ground=stage(),look=.5);a.settle(stage(),**args)
    floating     a,args=him.afloat(t,xy,head_to,up=True);a.settle(stage(),**args). `xy` may move. It is drawn
                     over the bed in the shallows. Sinking is depth going up to .8.
    held         settle the one who is held first, then body.at('upper_l',offset) is a goal for the hands
                     of the others, .85 m from his hips and .4 m to the side, going 'drag' and 'pull'.
    reaching     two goals under the water or the boards. The deeper the hands, the deeper the crouch.
                     Move them on different loops, or she stirs a pot.
    ladder       a,steps=her.climb(t,[(time,side,rung),...],out), hands at the rails with passing(), reach=.97,
                     face=0, touch='grip'. The last hold is on the boards; go(before=a) walks on from there.
    swimming     her.swim(t,route,distance), height=(-.26,1). distance=travel(t,route.length,(time,speed),...)
    in between   a.over(gone,w).settle(stage(),**fade(w,args,hands=[...])) goes from standing to floating.

JOINING  .into(loop) ends an act exactly in the first frame of a loop, .after(loop,i=frame) begins it in
one. Up to 10 cm it hardly shows, and poses further apart must at least resemble each other. Give settle
pins=loop.pins(0,len(t)-1) for the end or pins=loop.pins(-1,0) for the beginning, or the feet slide there.
An act that needs another calls its function. Keep the result with functools.cache.

JUDGE  Look at an act when a joint turns more than 45 degrees in a frame (something flips), feet slide more
than .06 m/s, hips or head jolt more than 30 mm, a joint is wrung more than 100 degrees, or a hand misses.
Fast fingers and a few centimetres into sand or water do not show. A flip is mostly a hand on the
wrong side, a palm that no wrist could turn so, or a target behind the shoulder.

RECORDINGS (work/mocap/cmu, seconds in the clip)
    standing    18_08 quiet 2.4-9.3; 40_10; 79_68 cold, hugs herself 1.5-8; 79_73 frightened, arms drawn in
    walking     07_04 slow; 91_14 stooped and sad, stands for 3 s; 77_28 careful, looks about; 81_18 brisk from 6.8
    turning     69_18 clockwise in steps, 69_16 the other way; 77_01 looks round, bends down
    running     49_04, 143_03 stands 1 s and runs, 127_25, 75_xx leaps; 82_02, 82_03 jumps down from a ledge
    bending     115_01 from the hips, both hands, 1.0-1.6; 77_08 squats and works on the ground 2-4 and 5.5-7;
                02_06 scoops with the right hand again and again; 26_09 picks up from a deep bend at 2
    hauling     81_08, 81_09 backwards from 7.2; 81_07 squats first
    ground      82_05 sits, knees up, right hand behind 1-6, left 13-17; 140_01 face down, hands and knees 2.5,
                one knee 3.5, up at 4.5; 111_06 sits to hands and knees 4.4-8.7 (markers slip at 6.4 and 9.6)
    chair       22_03 head bowed, hands in the lap or at the face; 143_18 sits down and gets up
    arms        143_25 waves the left arm 1-3, then both; 139_25 points the way; 79_70, 79_79, 137_28 talks with
                the hands; 80_45 cries, hands to the face
    ladder 14_34, 13_33    water 126_04 breaststroke, one stroke 2.05-3.22    jumping 16_xx
"""
from contextlib import contextmanager
from pathlib import Path
import copy, fcntl, hashlib, json, math, sys, tempfile
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/Opening'))
from math import pi
import numpy as np
from mocap import Clip, Track, even, frames as axes, runs, spin, turned, unit
from motion import ease, gate, mix, curve, HIP, TEMPLE, RIM
folder=root/'Sources/Kitchen/Stage/Pier'
RATE=30;DECK=.441
SIDE={-1:'_r',1:'_l'}
BONES=['pelvis','spine','chest','neck','head']+[b+s for s in('_r','_l') for b in 'clavicle upper fore twist hand fingers tips thigh calf foot toes'.split()]
B={b:i for i,b in enumerate(BONES)}
Z=np.array([0,0,1.])

# ---------------------------------------------------------------- numbers and rotations, one per frame

def clock(length):
    """The instants of an act. A loop of the same length leaves the last one out."""
    return np.arange(round(length*RATE)+1)/RATE
def soft(x,sigma,wrap=False):
    """Smooth along time."""
    x=np.asarray(x,float);n=int(4*sigma)+1
    if len(x)<2 or sigma<=0:return x
    k=np.exp(-.5*(np.arange(-n,n+1)/sigma)**2);k/=k.sum()
    p=np.pad(x,[(n,n)]+[(0,0)]*(x.ndim-1),mode='wrap' if wrap else 'edge')
    return sum(w*p[i:i+len(x)] for i,w in enumerate(k))
def each(x,n,*shape):
    """The same value for every frame, unless there is one for each already."""
    x=np.asarray(x,float)
    return np.broadcast_to(x if x.ndim==len(shape)+1 else x[None],(n,)+shape)
def mul(r,v):return np.einsum('...ab,...b->...a',r,np.asarray(v,float))
def back(r,v):return np.einsum('...ba,...b->...a',r,np.asarray(v,float))
def T(r):return np.swapaxes(r,-1,-2)
def dot(a,b):return (np.asarray(a)*np.asarray(b)).sum(-1)
def yaw(a):return spin('Z',np.asarray(a,float))
def nod(a):return spin('X',np.asarray(a,float))
def tip(a):return spin('Y',np.asarray(a,float))
def way(a):
    """The direction a heading faces."""
    a=np.asarray(a,float);return np.stack([np.sin(a),-np.cos(a),np.zeros_like(a)],-1)
def heading(d):
    d=np.asarray(d,float);return np.arctan2(d[...,0],-d[...,1])
def towards(p,q):
    """Heading from q to p."""
    return heading(np.asarray(p,float)[...,:2]-np.asarray(q,float)[...,:2])
def near(a,b):
    """The same angle as a, less than half a turn from b."""
    return b+(np.asarray(a,float)-b+pi)%(2*pi)-pi
def axes_of(x,y,z):return np.stack([x,y,z],-1)
def about(axis,a):
    axis=unit(np.asarray(axis,float));a=np.asarray(a,float)
    axis=np.broadcast_to(axis,a.shape+(3,));x,y,z=axis[...,0],axis[...,1],axis[...,2];o=np.zeros_like(x)
    k=np.stack([o,-z,y,z,o,-x,-y,x,o],-1).reshape(a.shape+(3,3))
    return np.eye(3)+np.sin(a)[...,None,None]*k+(1-np.cos(a))[...,None,None]*(k@k)
def swing(a,b):
    """Shortest rotation from one direction to another."""
    a,b=np.broadcast_arrays(unit(np.asarray(a,float)),unit(np.asarray(b,float)))
    axis=np.cross(a,b);s=np.linalg.norm(axis,axis=-1)
    spare=np.cross(a,np.where(np.abs(a[...,:1])<.8,[1.,0,0],[0,1.,0]))
    return about(np.where(s[...,None]<1e-7,spare,axis),np.arctan2(s,dot(a,b)))
def quat(r):
    """Quaternions x, y, z, w of rotations."""
    r=np.asarray(r,float);a,b,c=r[...,0,0],r[...,1,1],r[...,2,2]
    q=np.stack([np.stack([1+a-b-c,r[...,0,1]+r[...,1,0],r[...,0,2]+r[...,2,0],r[...,2,1]-r[...,1,2]],-1),
                np.stack([r[...,0,1]+r[...,1,0],1-a+b-c,r[...,1,2]+r[...,2,1],r[...,0,2]-r[...,2,0]],-1),
                np.stack([r[...,0,2]+r[...,2,0],r[...,1,2]+r[...,2,1],1-a-b+c,r[...,1,0]-r[...,0,1]],-1),
                np.stack([r[...,2,1]-r[...,1,2],r[...,0,2]-r[...,2,0],r[...,1,0]-r[...,0,1],1+a+b+c],-1)],-2)
    k=np.stack([a-b-c,b-a-c,c-a-b,a+b+c],-1).argmax(-1)
    return unit(np.take_along_axis(q,k[...,None,None],-2)[...,0,:])
def matrix(q):
    x,y,z,w=np.moveaxis(unit(np.asarray(q,float)),-1,0)
    return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),
                     2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(x.shape+(3,3))
def partway(a,b,t):
    """From rotation a towards b, the short way."""
    q=quat(T(a)@b);q=np.where(q[...,3:]<0,-q,q);s=np.linalg.norm(q[...,:3],axis=-1)
    angle=2*np.arctan2(s,q[...,3]);t=np.asarray(t,float)
    return a@about(np.where(s[...,None]<1e-9,Z,q[...,:3]),np.broadcast_to(angle*t,angle.shape))
def apart(a,b):
    """Angle between rotations."""
    return np.arccos(np.clip((np.einsum('...ab,...ab->...',a,b)-1)/2,-1,1))
def tame(rel,firm=1.6,more=.4,lost=2.3):
    """A joint against its neighbour as one turn, axis times angle, never much over `firm`. What
    asks for more than `lost` loses its hold, so that nothing flips over to the other side."""
    q=quat(rel);q=np.where(q[...,3:]<0,-q,q);s=np.linalg.norm(q[...,:3],axis=-1);a=2*np.arctan2(s,q[...,3])
    held=np.where(a<firm,a,firm+more*np.tanh((a-firm)/more))*(1-ease(lost,3.05,a))
    return q[...,:3]*(held/np.maximum(s,1e-9))[...,None]
def turned_by(v):
    """The rotation of an axis times an angle."""
    return about(v,np.linalg.norm(v,axis=-1))
def winding(r,axis):
    """Angle of a rotation about an axis, from -pi to pi."""
    q=np.stack([r[...,2,1]-r[...,1,2],r[...,0,2]-r[...,2,0],r[...,1,0]-r[...,0,1]],-1)
    return 2*np.arctan2(dot(q,axis),1+np.trace(r,axis1=-2,axis2=-1)+1e-6)
def limb(a,b,c,origin,end,pole,relaxed,socket,through=None):
    """Two-bone reach, as in motion.py, for all frames at once."""
    l1,l2=np.linalg.norm(b-a),np.linalg.norm(c-b);v=end-origin
    d=np.clip(np.linalg.norm(v,axis=-1),abs(l1-l2)+.001,(l1+l2)*.9992);u=unit(v)
    x=(l1*l1-l2*l2+d*d)/(2*d);e=unit(pole-dot(pole,u)[...,None]*u)
    joint=origin+x[...,None]*u+np.sqrt(np.maximum(l1*l1-x*x,0))[...,None]*e;tip_=origin+u*d[...,None]
    along=unit(c-a);hinge=np.cross(u,e);rest=np.cross(along,unit(b-a-(b-a)@along*along))
    upper=axes(joint-origin,hinge)@axes(b-a,rest).T;lower=axes(tip_-joint,hinge)@axes(c-b,rest).T
    # Raising an arm sideways first keeps its natural roll small everywhere it can reach.
    go=back(socket,joint-origin)
    free=socket@(swing(b-a,go) if through is None else swing(through,go)@swing(b-a,through))
    axis=unit(joint-origin)
    return about(axis,(1-relaxed)*winding(upper@T(free),axis))@free,lower,joint,tip_

# ---------------------------------------------------------------- the ground

class Bed:
    """The beach and the bed of the lake exactly as drawn: the terrain mesh of shore.py, not
    the smooth formula behind it. Kept in a table with 4 cm between the points."""
    table=None;X=np.arange(-14,10.01,.04);Y=np.arange(-24,14.01,.04)
    @classmethod
    def load(cls):
        kept=root/'work/shallows/Ground.npz';source=root/'Tools/Opening/shore.py'
        if kept.exists() and kept.stat().st_mtime>source.stat().st_mtime:
            cls.table=np.load(kept)['z'].astype(float);return
        import shore
        x=shore.lines((-19,14),(-66,66),.27,1.07);y=shore.lines((-9.5,3.2),(-60,9),.27,1.10)
        X,Y=np.meshgrid(x,y);Y=Y+(shore.shore(X)-1.2)*np.exp(-np.maximum(0,-1-Y)/5.);H=shore.relief(X,Y)
        out=np.empty((len(cls.Y),len(cls.X)))
        for j,a in enumerate(cls.X):
            i=np.searchsorted(x,a)-1;k=(a-x[i])/(x[i+1]-x[i])
            out[:,j]=np.interp(cls.Y,Y[:,i]*(1-k)+Y[:,i+1]*k,H[:,i]*(1-k)+H[:,i+1]*k)
        kept.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(kept,z=out.astype('f4'));cls.table=out
    @classmethod
    def height(cls,x,y):
        if cls.table is None:cls.load()
        a=np.clip((np.asarray(x,float)-cls.X[0])/.04,0,len(cls.X)-1.001);b=np.clip((np.asarray(y,float)-cls.Y[0])/.04,0,len(cls.Y)-1.001)
        i,j=a.astype(int),b.astype(int);a=a-i;b=b-j;t=cls.table
        return (t[j,i]*(1-a)+t[j,i+1]*a)*(1-b)+(t[j+1,i]*(1-a)+t[j+1,i+1]*a)*b
def on_pier(x,y,edge=0.):
    x,y=np.asarray(x,float),np.asarray(y,float)
    return ((np.abs(x)<.985+edge)&(y>-1-edge)&(y<12.66+edge))|((x>0)&(x<5.9+edge)&(np.abs(y-11.67)<.985+edge))
def stage(up=False):
    """The set. `up` says whether the actor is on the boards, for the whole act or frame by frame."""
    def height(x,y,f=None):
        aboard=np.asarray(up)
        if aboard.ndim:aboard=aboard[np.clip(np.zeros(np.shape(x),int) if f is None else f,0,len(aboard)-1)]
        return np.where(aboard&on_pier(x,y,.05),DECK,Bed.height(x,y))
    height.up=up
    return height
def flat(x,y,f=None):return np.zeros(np.broadcast(x,y).shape)

# ---------------------------------------------------------------- ways of moving

class Route:
    """A smooth way through some points on the ground, by the distance along it."""
    def __init__(self,*points):
        p=np.array(points,float);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=len(p)
        # Natural cubic spline: the bend is zero at both ends.
        h=np.diff(k);a=np.eye(n);b=np.zeros((n,2))
        for i in range(1,n-1):
            a[i,i-1:i+2]=h[i-1],2*(h[i-1]+h[i]),h[i];b[i]=6*((p[i+1]-p[i])/h[i]-(p[i]-p[i-1])/h[i-1])
        m=np.linalg.solve(a,b);u=np.linspace(0,k[-1],max(200,int(k[-1]*100)));i=np.clip(np.searchsorted(k,u,'right')-1,0,n-2);H=h[i][:,None]
        l=(k[i+1]-u)[:,None];r=(u-k[i])[:,None]
        self.xy=(m[i]*l**3+m[i+1]*r**3)/(6*H)+(p[i]/H-m[i]*H/6)*l+(p[i+1]/H-m[i+1]*H/6)*r
        self.s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(self.xy,axis=0),axis=1))];self.length=self.s[-1]
        d=np.gradient(self.xy,axis=0);self.way=np.unwrap(heading(d))
    def at(self,s):
        s=np.asarray(s,float);xy=np.stack([np.interp(s,self.s,self.xy[:,i]) for i in(0,1)],-1);h=np.interp(s,self.s,self.way)
        return xy+way(h)[...,:2]*(np.minimum(s,0)+np.maximum(s-self.length,0))[...,None],h
def travel(t,length,*keys):
    """Distance covered over time, from (time, relative speed) pairs. The whole of it is `length`."""
    v=curve(t,*keys);d=np.r_[0,np.cumsum(.5*(v[1:]+v[:-1]))];return d*length/d[-1]
def passing(t,*keys,time=.4,arc=(0,0,.05)):
    """A point that rests at one place after another: pairs of time of arrival and place. In
    between it moves for `time` seconds along an arc."""
    out=np.tile(np.asarray(keys[0][1],float),(len(t),1))
    for (_,a),(b,q) in zip(keys,keys[1:]):
        w=ease(b-time,b,t)[:,None];out=np.where(t[:,None]>b-time,mix(a,q,w)+4*w*(1-w)*np.asarray(arc,float),out)
    return out

def pressing(t,count=8,length=131/RATE):
    """How far down the presses on his chest are, 0 to 1: `count` of them in a loop of `length`
    seconds, 110 a minute. Down fast, up a little slower. Everybody at SAND uses the same one."""
    beat=np.asarray(t,float)*count/length%1;return np.where(beat<.42,ease(0,.42,beat),1-ease(.42,.95,beat))

# Clip and one or two whole cycles in it, from the moment a foot passes under the hip.
GAITS=dict(slow=('07_04',1.58,3.01),heavy=('91_14',15.15,18.01),careful=('77_28',19.39,20.77),steady=('77_28',21.36,22.55),
           brisk=('81_18',7.51,8.63),run=('49_04',.51,1.23),drag=('81_08',7.18,9.42),pull=('81_09',7.67,10.07))
CALM={'18_08':(2.4,9.3),'40_10':(0,5.8),'77_01':(0,1.6),'79_70':(0,1.2),'143_25':(0,.6),'143_03':(0,.9)}
TURNS=((2.5,-82),(3.42,-176),(5.0,-267),(6.75,-355))
class Moves:
    """What an Actor can do. Each returns a Take that can be laid over others and settled."""
    def clip(self,name,times,**k):return Take(self,name,times,**k)
    def quiet(self,t,start=2.4,name='18_08',**k):
        """Standing and listening, for as long as needed. 18_08 is calm from 2.4 to 9.3 s. The time
        turns round softly at either end, which nobody can tell in somebody who only sways."""
        a,b=CALM.get(name,(0,Clip(name).seconds));x=(start-a+np.asarray(t,float))/(b-a);x=x%2;x=np.where(x>1,2-x,x)
        x=np.where(x<.08,.04+x*x/.16,np.where(x>.92,.96-(1-x)**2/.16,x))
        return Take(self,name,a+(b-a)*x,**k)
    def waiting(self,t,at,face,start=2.4,name='18_08',sway=.8,wide=1.,frame=0,**k):
        """Standing at a place, with both footprints marked."""
        out=self.quiet(t,start,name,**k).stand(at,face,sway);out.marks=self.stances(at,face,frame,wide);return out
    def gait(self,name):
        """The cycle of a gait: clip, start, length, mirror, distance, travel heading, and when each foot passes."""
        clip,a,b=GAITS[name];c=Clip(clip);hip=.5*(c.at('LeftUpLeg')+c.at('RightUpLeg'))[:,:2];s=soft(hip,.33*c.rate);k=np.arange(len(hip))/c.rate
        i,j=round(a*c.rate),round(b*c.rate);go=unit(s[j]-s[i]);events=[]
        for side,foot in((1,'LeftFoot'),(-1,'RightFoot')):
            x=(c.at(foot)[:,:2]-hip)@go
            events+=[(k[q],side) for q in np.flatnonzero((x[:-1]>0)&(x[1:]<=0))]
        events.sort();a,side=min(events,key=lambda e:abs(e[0]-a));b=min((e for e,q in events if q==side),key=lambda e:abs(e-b));events=[((e-a)/(b-a),q) for e,q in events if a<=e<b-.01]
        i,j=(np.interp([a,b],k,range(len(k)))).round().astype(int)
        return clip,a,b-a,go,(s[j]-s[i])@go,events
    def walk(self,t,path,dist,gait='slow',first=None,last=None,turn=0.,mirror=False,stride=None,wide=1.):
        """Walk along a Route. `dist` is how far she has come in each frame, and the recorded steps
        keep up with it, so that a planted foot stands still. She starts and stops with one foot
        under her and the other passing: `first` and `last` (1 left, -1 right) say which carries
        her then. `turn` faces her away from the way she goes. A drag goes backwards by itself."""
        clip,a,P,go,L,events=self.gait(gait);flip=-1 if mirror else 1;events=[(e,q*flip) for e,q in events];m=len(events)
        go=go*[flip,1];probe=Take(self,clip,np.array([a]),mirror=mirror);k=probe.scale;total=float(np.max(dist))
        E=lambda i:events[i%m][0]+i//m
        i0=next(i for i in range(m) if first in(None,events[i][1]))
        want=total/(L*k*(stride or 1));counts=[c for c in range(1,400) if last in(None,events[(i0+c)%m][1])]
        count=min(counts,key=lambda c:abs(E(i0+c)-E(i0)-want));span=E(i0+count)-E(i0)
        phase=E(i0)+span*np.asarray(dist,float)/total;ratio=total/(span*L)
        cycle=np.floor(phase);u=a+P*(phase-cycle);W=min(.22,.3*P)
        c=Clip(clip);hip=.5*(c.at('LeftUpLeg')+c.at('RightUpLeg'))[:,:2]*[flip,1];side=np.array([-go[1],go[0]])
        xy,h=path.at(dist);travelled=float(heading(np.r_[go,0]))
        i,j=round(a*c.rate),round((a+P)*c.rate);drift=(hip[j]-hip[i])@side;middle=((hip[i:j+1]-hip[i])@side-drift*np.linspace(0,1,j+1-i)).mean()
        def piece(u,frac):
            out=Take(self,clip,u,mirror=mirror);q=(out.source[:,:2]-hip[round(a*c.rate)])
            along=q@go-L*frac;off=(q@side-drift*frac-middle)*k
            f=way(h)[:,:2];s=np.stack([-f[:,1],f[:,0]],1)
            # Feet keep their distance from the hips across the way, and stretch along it.
            out.place(xy+f*(along*ratio)[:,None]+s*off[:,None],out.face-travelled+h+turn)
            for g in(-1,1):
                d=out.foot[g][:,:2]-out.root[:,:2]
                out.foot[g][:,:2]+=f*(dot(d,f)*(ratio/k-1))[:,None]+s*(dot(d,s)*(wide-1))[:,None]
            return out
        out=piece(u,phase-cycle);w=ease(a+P-W,a+P,u)
        if w.max()>0:out.over(piece(u-P,phase-cycle-1),w)
        out.steps=count;out.ratio=ratio/k;out.marks={};return out
    def go(self,t,path,start,stop,gait='slow',before=None,after=None,ramp=.6,keys=None,**k):
        """From standing at one end of a Route to standing at the other. `before` and `after` are the
        performances around the walk, quiet standing if left out. They come placed and marked."""
        n=len(t);dist=travel(t,path.length,*(keys or((start,0),(start+ramp,1),(stop-ramp,1),(stop,0))))
        out=self.walk(t,path,dist,gait,**k);ends=[path.at(0.),path.at(path.length)];turn=k.get('turn',0.)
        if GAITS[gait][0] in('81_08','81_09'):turn=turn+pi
        a=before or self.waiting(t,ends[0][0],float(ends[0][1])+turn);b=after or self.waiting(t,ends[1][0],float(ends[1][1])+turn,3.6,frame=n-1)
        a.over(out,ease(start-.05,start+.5,t)).over(b,ease(stop-.55,stop+.15,t))
        for s in(-1,1):
            if before is None:a.hold[s][t<start]=True
            if after is None:a.hold[s][t>stop+.15]=True
        a.steps,a.ratio=out.steps,out.ratio;return a
    def turning(self,t,at,first,last,begin=0.,speed=1.,before=None,after=None):
        """Turn on the spot with real steps. Headings may differ by up to a whole turn."""
        size=np.degrees(last-first);mirror=bool(size>0);b,full=min(TURNS,key=lambda x:abs(abs(size)+x[1]));a=.95;end=begin+(b-a)/speed
        step=Take(self,'69_18',np.clip(a+(t-begin)*speed,a,b),mirror=mirror)
        whole=Take(self,'69_18',np.array([a,b]),mirror=mirror);share=(near(step.face,step.face)-whole.face[0])/(whole.face[1]-whole.face[0])
        shift=(step.root[:,:2]-whole.root[0,:2]);shift=shift-share[:,None]*(whole.root[1,:2]-whole.root[0,:2])
        step.place(np.asarray(at,float)+shift@turned(first-whole.face[0])[:2,:2].T,first+share*(last-first))
        out=before or self.waiting(t,at,first,3.2);rest=after or self.waiting(t,at,last,5.,frame=len(t)-1)
        out.over(step,ease(begin-.25,begin+.15,t)).over(rest,ease(end-.2,end+.35,t))
        for s in(-1,1):out.hold[s][t<begin-.05]=True;out.hold[s][t>end+.05]=True
        out.end=end;return out
    def climb(self,t,footholds,out,off=.27,swing=.78):
        """Climb with the legs of 14_34, facing away from `out`. `footholds` lists (time, side, place)
        for each landing of a foot, alternating sides, places in the world under the ball of the
        foot. A fourth coordinate says how far the hips stay behind that hold. The first two are
        where the feet already stand. `swing` is the share of a step that the foot is in the air.
        Returns the Take and the `steps` for settle. The last foothold lasts until its `t1` is
        set, and the foot below it lets go soon after, for a step onto the boards."""
        holds=[(a,s,np.asarray(p[:3],float),p[3] if len(p)>3 else off) for a,s,p in footholds];times=[h[0] for h in holds]
        o=unit(np.asarray(out,float)[:2]);face=float(heading(-np.r_[o,0]));A,Q=3.43,4.80;take=None;n=len(t);at=np.arange(n)
        for k in range(1,len(holds)):
            a,b=times[k-1],times[k];s=holds[k][1];u=A+(t-a)/max(.2,b-a)*(Q-A)
            # Outside its own step the recording lingers instead of running on into the next.
            u=np.where(u<A,A+.5*np.tanh((u-A)/.5),np.where(u>Q,Q+.25*np.tanh((u-Q)/.25),u));piece=Take(self,'14_34',u,mirror=s<0)
            piece.place([0,0],face+.5*(piece.face-Take(self,'14_34',np.array([A,Q]),mirror=s<0).face.mean()))
            take=piece if take is None else take.over(piece,ease(a-.16,a+.16,t))
        hips=[.5*(holds[max(0,k-1)][2]+holds[k][2])[:2]+o*.5*(holds[max(0,k-1)][3]+holds[k][3]) for k in range(len(holds))]
        xy=np.tile(hips[0],(n,1))
        for k in range(1,len(holds)):d=times[k]-times[k-1];xy=mix(xy,hips[k],ease(times[k]-.8*d,times[k]+.3*d,t)[:,None])
        take.place(soft(xy,2),take.face);steps=[]
        for k,(a,s,p,_) in enumerate(holds):
            later=[j for j in range(k+1,len(holds)) if holds[j][1]==s]
            steps.append(dict(side=s,t0=a,t1=times[later[0]]-swing*(times[later[0]]-times[later[0]-1]) if later else t[-1]+1 if k==len(holds)-1 else times[-1]+.2*(times[-1]-times[-2]),at=p,face=face))
        for s in(-1,1):
            # The recorded swing between two rungs, carried over to ours.
            mine=[q for q in steps if q['side']==s];nodes=sum([[q['t0'],min(q['t1'],t[-1]+2)] for q in mine],[]);rest=(self.J['toes'+SIDE[s]]-self.J['foot'+SIDE[s]])*[1,1,0]
            goal=sum([[q['at']-mul(yaw(face),rest)]*2 for q in mine],[]);f=np.clip(np.searchsorted(t,nodes),0,n-1);path=take.foot[s]
            take.foot[s]=np.stack([path[:,i]-np.interp(t,nodes,path[f,i])+np.interp(t,nodes,np.array(goal)[:,i]) for i in range(3)],1)
        take.aloft[:]=1;take.marks={};return take,steps
    def swim(self,t,path,dist,cycle=1.7,lift=.42,start=0.):
        """Breaststroke with the head up, from 126_04. Settle it with `height`, the hips near -.28."""
        out=Take(self,'126_04',2.05+(start+np.asarray(t)/cycle*1.17)%1.17);late=Take(self,'126_04',2.05+(start+np.asarray(t)/cycle*1.17)%1.17-1.17)
        w=ease(.85,1.17,(start+np.asarray(t)/cycle*1.17)%1.17);xy,h=path.at(dist)
        for x in(out,late):x.place(xy,h+.4*(x.face-x.face.mean()));x.free[:]=1
        out.over(late,w);axis=np.cross(Z,way(h))
        for k,g in dict(pelvis=.8,spine=1.,chest=1.1,neck=1.3,head=1.5).items():out.lean_(k,axis,-lift*g*np.ones(len(t)))
        for s in(-1,1):out.hang[s]=mul(about(axis,-lift*.8*np.ones(len(t))),out.hang[s])
        out.marks={};return out
    def still(self,n,face=0.,arms='18_08'):
        """One held pose, standing straight, to build a posture from that nobody recorded."""
        out=Take(self,arms,np.full(n,3.));J=self.J
        for k in out.TORSO:out.rot[k]=np.tile(np.eye(3),(n,1,1))
        out.root[:]=0;out.bob[:]=0;out.level[:]=J['pelvis'][2]-.012;out.face=np.zeros(n)
        for s in(-1,1):
            foot=J['foot'+SIDE[s]];out.foot[s]=np.tile(foot*[1,1,0],(n,1));out.sole[s]=np.tile(np.eye(3),(n,1,1));out.hold[s][:]=True
            out.knee[s]=np.tile([.15*s,-1.,0],(n,1));out.reach[s]=np.full(n,.99);out.fall[s]=np.full(n,foot[2]-J['pelvis'][2])
            out.hang[s]=np.tile(foot-.5*(J['thigh_l']+J['thigh_r']),(n,1))
        out.marks={};return out.place([0,0],face)
    def floor(self,name,times,at,face,frame=-1,ground=None,upright=(.66,.86),**k):
        """Sitting, crawling, rolling over and getting up, just as it was recorded, laid on the slope of
        our ground. `at` and `face` are where the hips are and point in that `frame`. The feet take hold again as the hips rise through `upright`, in shares of the
        leg. Afterwards call `clear` on the Frames."""
        out=self.clip(name,times,**k);r=turned(face-out.face[frame])[:2,:2]
        out.place(np.asarray(at,float)[:2]+(out.root[:,:2]-out.root[frame,:2])@r.T,out.face-out.face[frame]+face);n=len(out);G=ground or stage();f=np.arange(n);x,y=out.root[:,0],out.root[:,1]
        low=soft(1-ease(*upright,out.level/self.leg),2);d=.45;bed=G(x,y,f)
        up=unit(np.stack([(G(x-d,y,f)-G(x+d,y,f))/(2*d),(G(x,y-d,f)-G(x,y+d,f))/(2*d),np.ones(n)],1))
        slope=partway(np.broadcast_to(np.eye(3),(n,3,3)),swing(Z,soft(up,3)),low)
        for b in out.TORSO:out.rot[b]=slope@out.rot[b]
        for s in(-1,1):
            # Where the markers were hidden under the body a knee may bend backwards. Pass over that.
            q=unit(out.knee[s]);good=np.flatnonzero(q[:,1]<.4);wrong=runs(q[:,1]>=.4)
            for a,b in wrong:
                keep=good[(good<a-3)|(good>b+2)]
                if len(keep):
                    i=np.arange(max(0,a-3),min(n,b+3))
                    for x in(q,out.hang[s]):x[i]=np.stack([np.interp(i,keep,x[keep,c]) for c in range(3)],1)
            out.knee[s]=q;out.hang[s]=mul(slope,out.hang[s]);out.hold[s]=out.hold[s]&(low<.5)
        out.free=low;out.laid=low.copy();out.marks={};return out
    def lie(self,t,at,head_to,up=True,ground=None,roll=0.,look=0.,knees=None,spread=.16):
        """Lying on the back, or face down with `up` False. `head_to` is the heading from the hips to
        the head, `look` turns the face to a side. Returns the Take and arguments for settle."""
        n=len(t);G=ground or flat;out=self.still(n);knees=knees or((.02,.05) if up else(.004,.008));h=way(head_to);at=np.asarray(at,float)[:2];g=lambda d:float(G(at[0]+h[0]*d,at[1]+h[1]*d))
        side=1 if up else -1;J=self.J;trunk=J['chest'][2]-J['pelvis'][2]
        slope=lambda a,b:math.atan2(g(b)-g(a),b-a)
        def flat_(tilt,turn=0.):
            # The body's own axes: front to the sky or the ground, crown along the ground.
            z=np.array([h[0]*math.cos(tilt),h[1]*math.cos(tilt),math.sin(tilt)]);front=side*np.cross(np.cross(z,Z),z);y=-unit(front)
            return np.column_stack([np.cross(y,z),y,z])@yaw(turn)
        def under(bone,r):return float(self.below(bone,r[None])[0])
        base=flat_(slope(-.1,.1),roll);hips=under('pelvis',base);tilt=slope(0,trunk*2.2)
        for _ in range(4):
            r=flat_(tilt,roll);tilt=math.asin(np.clip((g(trunk*1.6)-g(0)+max(.05,under('chest',r))-hips)/(trunk*1.6),-.6,.6))
        chest=flat_(tilt,roll*.8);neck=flat_(tilt+.03,roll*.5+look*.4);skull=flat_(slope(trunk*2,trunk*3)+(.06 if up else -.02),look)
        for k,r in dict(pelvis=base,spine=partway(base,chest,.5),chest=chest,neck=neck,head=skull).items():out.rot[k][:]=r
        out.root[:,:2]=at;out.face[:]=head_to+(pi if up else 0);out.free[:]=0;feet=[];hands=[];low=-h[:2];across=np.cross(Z,h)[:2]*(1 if up else -1)
        for s in(-1,1):
            out.hold[s][:]=False;a=-across*s if up else across*s;a=(chest@np.array([1.,0,0]))[:2]*s
            p=at+low*(self.leg*(.985-knees[s>0]))+a*(abs(J['thigh_l'][0])+spread*(1.1 if s>0 else .9)*.6)
            toes=unit(np.r_[a*.75+low*.35,.62 if up else -.9]) if up else unit(np.r_[low*.92+a*.25,-.38])
            front=np.r_[toes[:2],toes[2]];shin=np.r_[low,0];sole_=axes(front,-shin if up else np.r_[0,0,1.]);rest=axes(np.array([0,-1.,0]),np.array([0,0,1.]))
            pose=sole_@rest.T;z=float(G(p[0],p[1]))+max(.03,float(self.below('foot'+SIDE[s],pose[None])[0]))
            feet.append(dict(side=s,at=np.r_[p,z],sole=pose,part='ankle',knee=chest@np.array([.35*s,-1.,0])))
            q=at+h[:2]*(trunk+J['upper_l'][2]-J['chest'][2]-self.arm*(.90 if s>0 else .80))+a*(abs(J['upper_l'][0])+(.16 if s>0 else .27))
            hands.append(dict(side=s,weight=1.,at=q,finger=np.r_[low*.8+a*(.3 if s>0 else .7),-.06],palm=np.r_[a*-.35,.9 if up else -.9],elbow=[1.,.2,-.1],curl=.42+.1*s,touch='wrist',reach=None,flex=.7))
            hands[-1]['at']=np.r_[q,float(G(*q))+.034]
        out.marks={};return out,dict(sit=dict(weight=1.,sink=.012),feet=feet,hands=hands)

    def afloat(self,t,at,head_to,ground=None,up=True,depth=.13,tilt=.16,droop=.38,look=.25,sway=1.,arms=True,seat=.10):
        """Limp at the surface, on the back or face down. `at` is the way of the hips and `head_to`
        the heading from the hips to the head, for every frame if they move. `depth` is how far
        the hips are under the water, `droop` how steeply the legs sink, and `seat` how high the
        middle of the hips rides over the bed. Without `arms` the hands are left to goals of your own. Returns the Take and arguments for settle."""
        n=len(t);t=np.asarray(t,float);G=ground or stage();out=self.still(n);J=self.J;h=way(each(head_to,n));at=each(at,n,np.shape(at)[-1])[:,:2]
        side=1 if up else -1;w=lambda rate,size,phase=0.:sway*size*np.sin(2*pi*(rate*t+phase))
        def body(tilt,turn=0.,roll=0.):
            z=h*np.cos(tilt)[:,None]+Z*np.sin(tilt)[:,None];y=-unit(side*np.cross(np.cross(z,Z),z));return axes_of(np.cross(y,z),y,z)@yaw(turn+0*t)@tip(roll+0*t)
        # Where the water gets too shallow the body is drawn over the bed.
        bed=lambda p,least:np.maximum(p[:,2],soft(G(p[:,0],p[:,1],np.arange(n)),4)+least)
        z=bed(np.c_[at,-depth+w(.21,.018)],seat);trunk=J['chest'][2]-J['pelvis'][2];ribs=at+h[:,:2]*trunk*1.3
        tilt=np.maximum(tilt,np.arcsin(np.clip((soft(G(ribs[:,0],ribs[:,1],np.arange(n)),4)+.14-z)/(trunk*1.15),-1,.7)))
        base=body(tilt*1.1+w(.19,.03));chest=body(tilt+w(.19,.03,.12),w(.11,.05));skull=chest@nod(-.16*side+w(.17,.03,.3))@yaw(look+w(.09,.10))@tip(.12*np.sign(look))
        for k,r in dict(pelvis=base,spine=partway(base,chest,.5),chest=chest,neck=partway(chest,skull,.45),head=skull).items():out.rot[k]=r
        out.root[:,:2]=at;out.face=np.array(each(head_to,n))+(pi if up else 0);out.free[:]=1;feet=[]
        a=mul(base,np.array([1.,0,0]))*[1,1,0]
        for s in(-1,1):
            out.hold[s][:]=False;d=droop*(1.12 if s>0 else .9)+w(.23,.05,.3*s);shin=-h*np.cos(d)[:,None]-Z*np.sin(d)[:,None]
            p=np.c_[at,z]+mul(base,J['thigh'+SIDE[s]]-J['pelvis'])+unit(shin+a*(s*.13+w(.13,.05,.2*s))[:,None])*self.leg*(.975 if s>0 else .955)
            p[:,2]=bed(p,.07)
            toes=unit(shin*.75+side*Z*.6+a*s*.45);pose=axes(toes,-shin)@axes(np.array([0,-1.,0]),np.array([0,0,1.])).T
            feet.append(dict(side=s,at=p,sole=pose,part='ankle',knee=mul(chest,np.array([.25*s,-1.,0]))))
        ribs=np.c_[at,z]+mul(base,J['spine']-J['pelvis'])+mul(out.rot['spine'],J['chest']-J['spine']);mine,hers,k=self.own['chest'];hands=[]
        for s in(-1,1) if arms else():
            p=ribs+mul(chest,(np.c_[.38+w(.15,.03,.4*s),.05+w(.21,.03,.2*s),.99+w(.12,.03,.1*s)]-hers)*k*[s,1,1]);p[:,2]=bed(p,.035)
            hands.append(dict(side=s,weight=1.,at=p,finger=mul(chest,np.array([.45*s,.12,-.8])),palm=mul(chest,np.array([-.2*s,-1,-.2])),elbow=[.8,.3 if up else -.3,.1],curl=.5,touch='wrist',flex=.8,reach=None))
        out.marks={};return out,dict(height=(z,1.),feet=feet,hands=hands)
def fade(w,*args,**more):
    """Arguments for settle from `lie` or `afloat`, counting only as much as `w` says. Goals of
    your own go in by name and count in full: fade(w, args, hands=[...], look=...)."""
    out={}
    for a in args:
        for k,v in a.items():
            if k in('hands','feet'):out[k]=out.get(k,[])+[dict(g,weight=g.get('weight',1.)*w) for g in v]
            elif k=='height':out[k]=(v[0],v[1]*w)
            else:out[k]=dict(v,weight=v.get('weight',1.)*w)
    for k,v in more.items():out[k]=out.get(k,[])+list(v) if k in('hands','feet') else v
    return out

# ---------------------------------------------------------------- the people

RIGS={}
def rigs():
    if not RIGS:
        RIGS['elin']=json.loads((root/'work/opening/Rig.json').read_text())
        cast=root/'work/cast/rigs.json'
        if cast.exists():RIGS.update(json.loads(cast.read_text()))
    return RIGS
def mesh(who):
    """Vertices, joints, weights and the triangles of each part, from the files the game loads."""
    if who=='elin':
        info=json.loads((folder/'Swimmer.json').read_text());raw=np.memmap(folder/'Swimmer.bin','<u4','r')
        parts=info['parts'];rest=None
    else:
        info=json.loads((folder/'Cast.json').read_text());raw=np.memmap(folder/'Cast.bin','<u4','r')
        parts=info['people'][who]['parts'];rest=np.array(info['people'][who]['rest'])
    n=info['vertices'];index=raw[n*24:];tris=[(p['name'],np.array(index[p['first']:p['first']+p['count']]).reshape(-1,3)) for p in parts]
    used,inverse=np.unique(np.concatenate([t.ravel() for _,t in tris]),return_inverse=True)
    v=np.array(raw[:n*24].reshape(n,24)[used]);at=0;out=[]
    for name,t in tris:out.append((name,inverse[at:at+t.size].reshape(-1,3)));at+=t.size
    shift=np.array([0,8,16,24],'<u4')
    return dict(p=v[:,:3].view('<f4').astype(float),joint=(v[:,20:21]>>shift&255).astype(int),weight=(v[:,21:22]>>shift&255)/255.,parts=out,rest=rest)
class Actor(Moves):
    """Somebody's proportions, and how far the body reaches out around each joint."""
    cache={}
    def __new__(cls,who):
        if who not in cls.cache:cls.cache[who]=super().__new__(cls)
        return cls.cache[who]
    def __init__(self,who):
        if hasattr(self,'who'):return
        rig=rigs()[who];self.who=who
        J=self.J={k:np.array(v,float) for k,v in rig['joints'].items()}
        self.rest=np.array([J[b] for b in BONES])
        l=lambda a,b:np.linalg.norm(J[a]-J[b])
        self.thigh,self.shin=l('thigh_l','calf_l'),l('calf_l','foot_l');self.leg=self.thigh+self.shin
        self.arm=l('upper_l','fore_l')+l('fore_l','hand_l')
        e=J if who=='elin' else Actor('elin').J
        size=lambda a,b:l(a,b)/np.linalg.norm(e[a]-e[b])
        # Points given on Elin's body move to the same place on somebody else's.
        self.own=dict(pelvis=(J['pelvis'],e['pelvis'],l('upper_l','upper_r')/np.linalg.norm(e['upper_l']-e['upper_r'])),
                      chest=(J['chest'],e['chest'],size('neck','chest')),head=(J['head'],e['head'],1.))
        self.hand=l('fingers_l','hand_l')/np.linalg.norm(e['fingers_l']-e['hand_l'])
        self.skin=self.surface()
        near_=lambda b,axis,sign,z,wide:max([.04]+[sign*(p-J[b])[axis] for k in(b,'thigh'+b[-2:]) for p in self.skin.get(B[k],[]) if abs(p[2]-z)<wide])
        self.kneecap=min(.075,near_('calf_l',1,-1,J['calf_l'][2],.07))
        torso=np.concatenate([self.skin[B[b]] for b in('pelvis','spine')])
        self.wide=np.array([np.abs(torso[:,0]).max()+.045,max(.12,np.abs(torso[:,1]).max()+.01)])
    def surface(self):
        """Outermost points of the skin around each joint, enough to tell what touches the ground."""
        try:m=mesh(self.who)
        except (OSError,KeyError):
            size=dict(pelvis=.11,spine=.11,chest=.12,neck=.06,head=.11,clavicle=.07,upper=.045,fore=.04,hand=.025,fingers=.02,tips=.012,thigh=.07,calf=.05,foot=.04,toes=.017)
            ball=self.sphere(60);out={}
            for i,b in enumerate(BONES):
                r=size.get(b[:-2] if b[-2:] in('_r','_l') else b)
                out[i]=self.rest[i]+ball*(r or .03)
            return out
        keep=np.unique(np.concatenate([t.ravel() for name,t in m['parts'] if not any(w in name for w in('hair','groom','goggles','lens','features','blanket','apron','notebook','tee','watch','unfastened','pole','lamp'))]))
        p,joint=m['p'][keep],m['joint'][keep][np.arange(len(keep)),m['weight'][keep].argmax(1)];ball=self.sphere(150);out={}
        for i in range(27):
            q=p[joint==i]
            if len(q)>3:out[i]=q[np.unique((q@ball.T).argmax(0))]
        for i in range(27):out.setdefault(i,self.rest[i:i+1])
        return out
    @staticmethod
    def sphere(n):
        k=np.arange(n)+.5;z=1-2*k/n;a=pi*(1+5**.5)*k;r=np.sqrt(1-z*z)
        return np.stack([r*np.cos(a),r*np.sin(a),z],1)
    def below(self,bone,r):
        """How far the body around a joint reaches down from it, for its rotations."""
        q=self.skin[B[bone]]-self.J[bone]
        return -(np.einsum('fb,kb->fk',r[:,2,:],q)).min(1)
    def stance(self,at,face,s,wide=1.):
        """A waiting footprint: the ground under the ankle and the turn of the foot."""
        k=self.leg/.757;place=np.array([.112*s*k*wide,.020*k if s>0 else -.022*k,0])
        return np.asarray(at,float)[:2]+mul(yaw(face),place)[:2],face+(.24 if s>0 else -.13)
    def stances(self,at,face,f=0,wide=1.):return {s:[(f,)+self.stance(at,face,s,wide)] for s in(-1,1)}

# ---------------------------------------------------------------- a stretch of performance

class Take(Track):
    """A recording on somebody's proportions: a Track from mocap.py that also knows how high the
    hips are, and where the feet hang from them when they carry nothing."""
    SIDES='arm hand foot fall sole hold knee reach hang'.split();WHOLE='root bob level free laid aloft face'.split()
    def __init__(self,actor,clip,times,**k):
        super().__init__(clip,times,actor.J,**k);self.actor=actor
        c=Clip(clip);f=np.clip(np.asarray(times,float)*c.rate,0,len(c.p)-1.001);i=f.astype(int);w=(f-i)[:,None]
        mid=.5*(c.at('LeftUpLeg')+c.at('RightUpLeg'));mid=mid[i]*(1-w)+mid[i+1]*w
        if k.get('mirror'):mid=mid*[-1,1,1]
        foot=actor.J['foot_l'][2];self.hang={}
        drop=mid[:,2]-self.source[:,2]
        self.level=np.mean([self.foot[s][:,2]-self.fall[s] for s in(-1,1)],0)+drop*self.scale+foot
        # The recorded root sits well behind the hips. Ours is between them.
        aside=(mid-self.source)[:,:2];self.root[:,:2]+=aside;self.source=mid
        for s in(-1,1):
            self.foot[s][:,:2]+=aside*(1-self.scale);self.hang[s]=np.c_[self.foot[s][:,:2]-self.root[:,:2],self.fall[s]-drop*self.scale]
        self.free=np.zeros(len(self.root));self.laid=self.free.copy();self.aloft=self.free.copy();self.marks={}
    def __len__(self):return len(self.root)
    def copy(self):return copy.deepcopy(self)
    def place(self,xy,face):
        turn=turned(np.broadcast_to(np.asarray(face,float),(len(self),))-self.face)
        for s in(-1,1):self.hang[s]=mul(turn,self.hang[s])
        super().place(xy,face);self.face=np.array(self.face,float);return self
    def over(self,other,w,legs=None,right=None,left=None,head=None,pelvis=None):
        """Lay another performance over this one. `w` is its share, and the rest are shares of
        single parts of the body. The hips follow the legs unless `pelvis` says otherwise."""
        n=len(self);full=lambda x:np.array(np.broadcast_to(np.asarray(x,float),(n,)))
        w=full(w);legs,right,left,head=(w if x is None else full(x) for x in(legs,right,left,head));pelvis=legs if pelvis is None else full(pelvis)
        lerp=lambda a,b,k:a*(1-k.reshape((-1,)+(1,)*(a.ndim-1)))+b*k.reshape((-1,)+(1,)*(a.ndim-1))
        for k in self.TORSO:self.rot[k]=partway(self.rot[k],other.rot[k],dict(pelvis=pelvis,neck=head,head=head,spine=.5*(w+pelvis)).get(k,w))
        for s,k in((-1,right),(1,left)):
            self.arm[s]=unit(lerp(self.arm[s],other.arm[s],k));self.hand[s]=partway(self.hand[s],other.hand[s],k)
            self.sole[s]=partway(self.sole[s],other.sole[s],legs)
            for name in('foot','knee','reach','fall','hang'):
                d=getattr(self,name);d[s]=lerp(d[s],getattr(other,name)[s],legs)
            self.hold[s]=np.where(legs>.5,other.hold[s],self.hold[s])
        for name in('root','bob','level','free','laid','aloft'):setattr(self,name,lerp(getattr(self,name),getattr(other,name),pelvis))
        self.face=self.face+pelvis*(near(other.face,self.face)-self.face)
        for s in(-1,1):
            # Marked footprints count where their own performance leads.
            keep=lambda take,flag:[m for m in take.marks.get(s,[]) if flag[min(m[0],n-1)]]
            self.marks={**self.marks,s:keep(self,legs<=.5)+keep(other,legs>.5)}
        return self
    def cut(self,a,b):
        out=copy.copy(self)
        out.rot={k:v[a:b].copy() for k,v in self.rot.items()}
        for name in self.SIDES:setattr(out,name,{s:v[a:b].copy() for s,v in getattr(self,name).items()})
        for name in self.WHOLE:setattr(out,name,getattr(self,name)[a:b].copy())
        return out
    def looped(self,n):
        """Fold the frames after n over the start, so that frame n goes on as frame 0."""
        m=min(n,len(self)-n);k=ease(0,1,np.arange(m)/m)
        body=self.cut(0,n);head_=self.cut(n,n+m).over(self.cut(0,m),k)
        for k in self.TORSO:body.rot[k][:m]=head_.rot[k]
        for name in self.SIDES:
            for s in(-1,1):getattr(body,name)[s][:m]=getattr(head_,name)[s]
        for name in self.WHOLE:getattr(body,name)[:m]=getattr(head_,name)
        return body
    def turn(self,part,r):
        """Turn parts of the torso in the world: 'head', 'chest' and so on, or all from a part upwards with '+'."""
        names=self.TORSO[self.TORSO.index(part[:-1]):] if part[-1]=='+' else [part]
        for k in names:self.rot[k]=r@self.rot[k]
        return self
    def bow(self,a,hips=.4,to=0.):
        """Bend forward by an angle. `hips` is the share the pelvis takes, `to` turns the direction."""
        axis=np.cross(Z,way(self.face+to));a=np.broadcast_to(np.asarray(a,float),(len(self),))
        for k,share in dict(pelvis=hips,spine=.5*(1+hips),chest=1,neck=1,head=1).items():self.lean_(k,axis,a*share)
        return self
    def lean_(self,k,axis,a):
        r=about(axis,a);old=self.rot[k];self.rot[k]=r@old
        if k=='pelvis':
            # The knees keep pointing where they did.
            for s in(-1,1):self.knee[s]=back(self.rot[k],mul(old,self.knee[s]))
    def breathe(self,t,size=.012,rate=.27,phase=0.):
        """A slow breath in the ribs, for poses that would stand still otherwise."""
        a=size*np.sin(2*pi*(rate*np.asarray(t)+phase))
        for k,g in dict(spine=.4,chest=-1.,neck=.2,head=.3).items():self.lean_(k,np.cross(Z,way(self.face)),a*g)
        return self

    def steady(self,sigma=5.,w=1.,wrap=False):
        """Take the tremble of the markers out of somebody who stands still. `w` is the share, such as
        1 while she stands and 0 while she walks, whose accents it would round off."""
        n=len(self);w=np.array(np.broadcast_to(np.asarray(w,float),(n,)));turn=lambda r:partway(r,even(soft(r.reshape(n,9),sigma,wrap).reshape(n,3,3)),w)
        for k in self.TORSO:self.rot[k]=turn(self.rot[k])
        for s in(-1,1):self.hand[s]=turn(self.hand[s]);self.arm[s]=unit(mix(self.arm[s],soft(self.arm[s],sigma,wrap),w[:,None,None]))
        self.root=mix(self.root,soft(self.root,sigma,wrap),w[:,None]);self.bob=mix(self.bob,soft(self.bob,sigma,wrap),w);self.level=mix(self.level,soft(self.level,sigma,wrap),w);return self

    # ------------------------------------------------------------ from an edit to a body on the ground

    def footing(self,G,pins,steps,still,wrap):
        """Lock each supporting foot to one place on the ground and spread the correction over the swing."""
        n=len(self);f=np.arange(n);J=self.actor.J;result={}
        slope=lambda x,y,i:unit(np.array([float(G(x-.07,y,i)-G(x+.07,y,i))/.14,float(G(x,y-.07,i)-G(x,y+.07,i))/.14,1.]))
        for s in(-1,1):
            ankle=J['foot'+SIDE[s]];rest=J['toes'+SIDE[s]]-ankle;low=ankle*[1,1,0]
            hold=((self.hold[s]|still)&(self.free<.5)).copy();given={}
            mine=[q for q in steps if q['side']==s]
            if mine:
                spans=[(max(0,round(q['t0']*RATE)),min(n,round(q['t1']*RATE)+1)) for q in mine]
                hold[min(a for a,_ in spans):max(b for _,b in spans)]=False
                for (a,b),q in zip(spans,mine):
                    if b>a:hold[a:b]=True;hold[a-1:a]=False;hold[b:b+1]=False;given[a]=q
            roll=0
            if wrap and hold[0] and hold[-1] and not hold.all():roll=int(np.flatnonzero(~hold)[0])
            R_=lambda x:np.roll(x,-roll,0)
            hold=R_(hold);free=R_(self.free)
            for a,b in runs(~hold):
                if b-a<=2 and a>0 and b<n and not mine:hold[a:b]=True
            for a,b in runs(hold):
                if b-a<=1 and not mine:hold[a:b]=False
            under=soft(G(self.foot[s][:,0],self.foot[s][:,1],f),3,wrap)*(1-self.aloft)
            raw=R_(self.foot[s]+np.c_[np.zeros((n,2)),under+ankle[2]]);sole=R_(self.sole[s])
            front=-sole[:,:,1];tilt=-np.arcsin(np.clip(front[:,2],-1,1));turn=np.arctan2(front[:,0],-front[:,1])
            spot=raw.copy();rot=sole.copy();plants=[]
            for a,b in runs(hold):
                i=np.arange(a,b);q=given.get((a+roll)%n)
                calm=np.exp(-(tilt[a:b]/.16)**2)+1e-3;turned_=float(np.angle((np.exp(1j*turn[a:b])*calm).sum()))
                ball=raw[a:b]+mul(sole[a:b],rest);here=(ball[:,:2]*calm[:,None]).sum(0)/calm.sum()-mul(yaw(turned_),rest*[1,1,0])[:2]
                for g,p,h in pins.get(s,[]):
                    if a<=(g-roll)%n<b:here,turned_=np.asarray(p,float)[:2],(turned_ if h is None else h)
                if q:
                    # A foothold somewhere else than on the ground, such as a rung, under the ball of the foot.
                    turned_=q.get('face',turned_);turned_=turned_ if turned_ is not None else float(np.angle(np.exp(1j*turn[a:b]).sum()))
                    e=np.clip(tilt[a:b],-.35,.8) if q.get('pitch') is None else np.full(b-a,float(q['pitch']))
                    at=np.asarray(q['at'],float);at=at if len(at)==3 else np.r_[at,float(G(*at,(a+roll)%n))]
                    rot[a:b]=yaw(turned_)@nod(e);spot[a:b]=at+[0,0,J['toes'+SIDE[s]][2]]-mul(rot[a:b],rest)
                    plants.append(((a+roll)%n,b-a,at[:2],turned_,at[2]));continue
                m=(int(.5*(a+b))+roll)%n;h=float(G(*here,m));level=swing(Z,slope(*here,m))@yaw(turned_)
                plants.append(((a+roll)%n,b-a,here,turned_,h))
                # A long stance keeps the sole down except as the foot arrives and leaves.
                far=np.minimum(i-a if a>0 else 99,b-1-i if b<n else 99)
                e=np.sign(tilt[a:b])*np.maximum(0,np.abs(tilt[a:b])-.06)*(1-ease(5,10,far));e=np.clip(e,-.42,1.05)
                pivot=np.where((e>0)[:,None],low+rest*[1,1,0],low+[0,.035,0])
                rot[a:b]=level@nod(e);spot[a:b]=np.r_[here,h]+mul(level,pivot-low)+mul(rot[a:b],ankle-pivot)
            for a,b in runs(~hold):
                first,last=a-1 if a>0 else None,b if b<n else None
                if first is None and last is None:continue
                ends=[(spot[q]-raw[q],rot[q]@sole[q].T) if q is not None else None for q in(first,last)]
                p,q=ends[0] or ends[1],ends[1] or ends[0];k=ease(0,1,(np.arange(a,b)-a+1)/(b-a+1))
                spot[a:b]=raw[a:b]+p[0]*(1-k[:,None])+q[0]*k[:,None]
                rot[a:b]=partway(np.broadcast_to(p[1],(b-a,3,3)),np.broadcast_to(q[1],(b-a,3,3)),k)@sole[a:b]
                if not mine or b>max(q for _,q in spans):
                    # Toes and heels clear the ground, and rise for an edge before they come to it.
                    h=np.zeros(b-a)
                    for v in(rest,np.array([0,.03,-ankle[2]]),rest+[0,-.05,0]):
                        w=spot[a:b]+mul(rot[a:b],v);h=np.maximum(h,(G(w[:,0],w[:,1],(np.arange(a,b)+roll)%n)+.004-w[:,2])*(free[a:b]<.5))
                    q=np.pad(h,2,mode='edge');h=np.maximum(h,soft(np.max([q[i:i+b-a] for i in range(5)],0),1.));spot[a:b,2]+=h
            result[s]=(np.roll(spot,roll,0),np.roll(rot,roll,0),np.roll(hold,roll),plants)
        return result

    def settle(self,ground=None,pins={},steps=(),still=False,look=None,hands=(),feet=(),kneel=None,sit=None,height=None,
               curl=.28,clear=None,drop=0.,hips=.4,counter=.16,wrap=False,tidy=.62):
        """Put the performance on the ground and return Frames. The guide at the top explains the arguments."""
        n=len(self);f=np.arange(n);A=self.actor;J=A.J;G=ground or flat;rot={k:v.copy() for k,v in self.rot.items()}
        W=lambda x:np.array(np.broadcast_to(np.asarray(x,float),(n,)))
        root_=self.root.copy();knee={s:self.knee[s].copy() for s in(-1,1)};face=self.face
        pins={s:self.marks.get(s,[])+list(pins.get(s,[])) for s in(-1,1)};hands=[dict(g) for g in hands]
        foot=self.footing(G,pins,steps,still,wrap)
        spot={s:foot[s][0].copy() for s in(-1,1)};sole={s:foot[s][1].copy() for s in(-1,1)};hold={s:foot[s][2] for s in(-1,1)}
        press={s:soft(hold[s]*(1-self.free),.8,wrap) for s in(-1,1)};toe={s:None for s in(-1,1)}
        # Knees on the ground. The toes stay where they stood unless a place is given for the knee.
        down={s:np.zeros(n) for s in(-1,1)};K={}
        if kneel:
            flatfoot=kneel.get('toes','tuck')=='flat';phi=W(kneel.get('face',face));lean=2.62 if flatfoot else 1.15
            F=yaw(phi)@nod(np.full(n,lean));own=way(phi);home=[];share=[]
            for s in(-1,1):
                w=W(kneel.get('l' if s>0 else 'r',kneel.get('weight',0)));down[s]=w
                rest=J['toes'+SIDE[s]]-J['foot'+SIDE[s]];up=-mul(F,rest)
                splay=own if not kneel.get('splay') else way(phi+s*kneel['splay'])
                at=(kneel.get('at') or {}).get(s)
                toes_=spot[s]+mul(sole[s],rest)
                if at is not None:
                    kx=each(at,n,len(np.shape(at)) and np.shape(at)[-1])[:,:2];kz=G(kx[:,0],kx[:,1],f)+A.kneecap
                    ax=kx-splay[:,:2]*A.shin*.98
                else:
                    ax=toes_[:,:2]+up[:,:2];kx=ax+splay[:,:2]*A.shin*.98;kz=G(kx[:,0],kx[:,1],f)+A.kneecap
                az=G(ax[:,0]-up[:,0],ax[:,1]-up[:,1],f)+(.030 if flatfoot else J['toes'+SIDE[s]][2]+.004)+up[:,2]
                flat_=np.sqrt(np.maximum(A.shin**2-(kz-az)**2,.01))[:,None]
                if at is not None:ax=kx-splay[:,:2]*flat_
                else:kx=ax+splay[:,:2]*flat_
                K[s]=np.c_[kx,kz];heel=np.c_[ax,az]
                over=np.abs(kz-A.kneecap-G(root_[:,0],root_[:,1],f))*(w>.5)
                if over.max()>.25:i=int(over.argmax());print('   ! %s kneels over an edge with the knee at (%.2f, %.2f)'%(A.who,*kx[i]))
                home.append(mix(spot[s][:,:2]+own[:,:2]*.05,kx-own[:,:2]*W(kneel.get('back',.08))[:,None],w[:,None]));share.append(w)
                # The foot rolls over its toes, and lifts if the toes have to go somewhere else.
                there=heel-up;there[:,2]=heel[:,2]-up[:,2];gap=np.linalg.norm((there-toes_)[:,:2],axis=1)
                sole[s]=partway(sole[s],F,w);spot[s]=mix(toes_,there,w[:,None])+Z*(.24*w*(1-w)*np.minimum(1,gap/.2))[:,None]-mul(sole[s],rest)
                toe[s]=(w,yaw(phi)@nod(np.full(n,2.85 if flatfoot else .12)))
            k=np.maximum(*share);self.kneeling=k
            if kneel.get('ride',True):root_[:,:2]=mix(root_[:,:2],np.mean(home,0),k[:,None])
        if sit and sit.get('at') is not None:root_[:,:2]=mix(root_[:,:2],each(np.asarray(sit['at'])[...,:2],n,2),W(sit.get('weight',1))[:,None])
        legs={s:None for s in(-1,1)}
        for g in feet:
            s=g['side'];w=W(g.get('weight',1));at=np.asarray(g['at'],float)
            r=sole[s] if g.get('sole') is None else each(g['sole'],n,3,3)
            at=each(at,n,at.shape[-1]);at=at if at.shape[1]==3 else np.c_[at,G(at[:,0],at[:,1],f)]
            if g.get('part','ball')=='ball':at=at+[0,0,J['toes'+SIDE[s]][2]]-mul(r,J['toes'+SIDE[s]]-J['foot'+SIDE[s]])
            legs[s]=(w,at,r,None if g.get('knee') is None else each(g['knee'],n,3))
        def ride():
            """The pelvis rides on the legs that carry it, bent as much as the performer bent them."""
            R=rot['pelvis'];floor=G(root_[:,0],root_[:,1],f);total=np.full(n,.02);high=total*(floor+self.level);top=np.full(n,99.)
            for s in(-1,1):
                w=soft(hold[s].astype(float),1.3,wrap)*np.where(hold[s],1,.35)*(1-self.free)
                hip=mul(R,J['thigh'+SIDE[s]]-J['pelvis']);q=spot[s] if legs[s] is None else mix(spot[s],legs[s][1],legs[s][0][:,None])
                if legs[s] is not None:w=np.maximum(w,legs[s][0]*(1-self.free))
                far=np.linalg.norm(q[:,:2]-root_[:,:2]-hip[:,:2],axis=1)
                z=lambda r:q[:,2]-hip[:,2]+np.sqrt(np.maximum((r*A.leg)**2-far**2,.02))
                high+=w*z(np.clip(self.reach[s],.3,.996));total+=w;top=np.minimum(top,np.where(hold[s]|(w>.3),z(.997),99.))
            z=soft(high/total-W(drop),1.2,wrap)-self.low
            # Never higher than a planted foot can reach. The hips dip for it a few frames ahead.
            dip=np.maximum(0,z-top);r=np.pad(dip,3,mode='wrap' if wrap else 'edge');z=z-soft(np.max([r[i:i+n] for i in range(7)],0),1.4,wrap);self.dip=dip
            if kneel:
                a=[];b=[]
                for s in(-1,1):
                    hip=mul(R,J['thigh'+SIDE[s]]-J['pelvis']);far=np.linalg.norm(K[s][:,:2]-root_[:,:2]-hip[:,:2],axis=1)
                    a.append(down[s]*(K[s][:,2]+np.sqrt(np.maximum(A.thigh**2-far**2,1e-4))-hip[:,2]));b.append(down[s])
                w=np.maximum(*b);z=mix(z,(a[0]+a[1])/np.maximum(b[0]+b[1],1e-6),ease(0,1,w))
                # Low hips push a knee that is still on its way down through the ground. Raise them until it is free.
                for _ in range(10):
                    lack=np.zeros(n)
                    for s in(-1,1):
                        hip=np.c_[root_[:,:2],z]+mul(R,J['thigh'+SIDE[s]]-J['pelvis'])
                        joint=limb(J['thigh_l'],J['calf_l'],J['foot_l'],hip,spot[s],mix(unit(mul(R,knee[s])),unit(K[s]-hip),ease(0,.6,down[s])[:,None]),.35,R)[2]
                        lack=np.maximum(lack,(G(joint[:,0],joint[:,1],f)+A.kneecap-.012-joint[:,2])*(w>.02)*(down[s]<.97))
                    if lack.max()<.002:break
                    q=np.pad(lack,3,mode='wrap' if wrap else 'edge');z=z+soft(np.max([q[i:i+n] for i in range(7)],0),2.2,wrap)
            if sit:z=mix(z,floor+A.below('pelvis',R)-sit.get('sink',.008),W(sit.get('weight',1)))
            z=mix(z,floor+self.level,self.laid);base=np.c_[root_[:,:2],z]
            if callable(height):base=height(base)
            elif height is not None:base[:,2]=mix(z,W(height[0]),W(height[1]))
            return base
        def trunk(base):
            P={'pelvis':base}
            for a,b in('pelvis','spine'),('spine','chest'),('chest','neck'),('neck','head'):P[b]=P[a]+mul(rot[a],J[b]-J[a])
            return P
        def collar(s,P,u,more=0.):
            lift=.34*ease(-.75,1.25,np.arcsin(np.clip(u[:,2],-1,1)));slide=.20*np.maximum(0,-u[:,1])+more
            r=rot['chest']@tip(-s*lift)@yaw(-s*slide);p=P['chest']+mul(rot['chest'],J['clavicle'+SIDE[s]]-J['chest'])
            return r,p,p+mul(r,J['upper'+SIDE[s]]-J['clavicle'+SIDE[s]])
        # A shoulder slides forward for the last few centimetres of a long reach.
        stretch=lambda v:.25*np.clip((np.linalg.norm(v,axis=1)/A.arm-.93)/.07,0,1)
        self.low=np.zeros(n);base=ride();P=trunk(base)
        # The body follows hands that reach for something in the world.
        far=[g for g in hands if g.get('frame','world') in('world','ground') and g.get('at') is not None and g.get('reach',.95)]
        lengths={s:(np.linalg.norm(J['fore'+SIDE[s]]-J['upper'+SIDE[s]]),np.linalg.norm(J['hand'+SIDE[s]]-J['fore'+SIDE[s]])) for s in(-1,1)}
        def frame(g,P):
            """Turn a goal into a place for the wrist and an attitude for the hand, or None."""
            s=g['side'];side=SIDE[s];kind=g.get('frame','world' if 'at' in g else 'chest');flip=np.array([s,1.,1.])
            if kind in('world','ground'):o,r,flip=np.zeros((n,3)),np.broadcast_to(np.eye(3),(n,3,3)),np.ones(3)
            elif kind=='heading':o,r=np.c_[root_[:,:2],G(root_[:,0],root_[:,1],f)],yaw(face)
            else:o,r=P[kind],(rot if kind in rot else R)[kind]
            p=g.get('at') if 'at' in g else g.get('wrist');h=None
            if g.get('finger') is not None:
                finger=each(np.asarray(g['finger'],float)*flip,n,3);palm=each(np.asarray(g['palm'],float)*flip,n,3)
                h=r@axes(finger,palm)@axes(J['ahead'+side],J['palm'+side]).T
            if p is None:return None,h,o,r,flip
            p=np.asarray(p,float);p=each(p,n,p.shape[-1])
            if p.shape[1]==2:p=np.c_[p,G(p[:,0],p[:,1],f)]
            if kind in A.own:
                mine,hers,k=A.own[kind];p=(p-hers)*k*flip
            else:p=p*flip
            if 'drift' in g:p=p+np.asarray(g['drift'])[:,None]*np.array([1,0,.4])*flip
            return o+mul(r,p),h,o,r,flip
        TOUCH=dict(wrist=(0,0),palm=(.085,.022),grip=(.078,.034),heel=(.030,.030),tips=(.170,.004))
        def offset(g,h):
            a,b=TOUCH[g.get('touch','wrist' if 'wrist' in g else 'palm')];s=SIDE[g['side']]
            return mul(h,(J['ahead'+s]*a+J['palm'+s]*b)*A.hand)
        if far:
            aims=[];ask=np.zeros(n)
            for g in far:
                w=W(g['weight']);p,h,*_=frame(g,P);h=rot['chest']@self.hand[g['side']] if h is None else h
                aims.append((g,w,p-offset(g,h)));ask=np.maximum(ask,w)
            weight=np.sum([w for _,w,_ in aims],0);middle=np.sum([w[:,None]*p for _,w,p in aims],0)/np.maximum(weight,1e-6)[:,None]
            aside=(middle-root_)[:,:2]+way(face)[:,:2]*.12;aside=soft(np.where(weight[:,None]>1e-3,aside,way(face)[:,:2]*.12),2,wrap)
            axis=np.cross(Z,np.c_[unit(aside),np.zeros(n)]);share=dict(pelvis=hips,spine=.5*(1+hips),chest=1.,neck=1.,head=1.)
            kept={k:v.copy() for k,v in rot.items()};keep=root_.copy();old={s:mul(kept['pelvis'],knee[s]) for s in(-1,1)}
            standing=(1-(self.kneeling if kneel else 0))*(1-(W(sit.get('weight',1)) if sit else 0))*(1-self.free)
            # The shoulders turn to what the hands do, both together more than one alone.
            off=near(heading(aside),face)-face;off=.6*np.tanh(off/.6)*ease(.1,.3,np.linalg.norm(aside,axis=1))*ask*np.clip(.5*weight,0,1)
            off=soft(off,3,wrap)*max(g.get('face',1.) for g in far);kept={k:yaw(off*dict(pelvis=.35,spine=.65).get(k,1.))@v for k,v in kept.items()}
            def bend(a):
                nonlocal root_
                for k in kept:rot[k]=about(axis,a*share[k])@kept[k]
                root_=keep-np.cross(axis,Z)*(counter*np.sin(np.clip(a,0,pi/2))*standing)[:,None]
                for s in(-1,1):knee[s]=back(rot['pelvis'],old[s])
                return trunk(ride())
            grid=np.linspace(-.7,2.,28);zero=int(np.argmin(np.abs(grid)));exact=np.any([W(g['weight'])*bool(g.get('straight')) for g in far],0)
            up=kept['chest'][:,:,2];bent=np.arctan2(dot(up,-np.cross(axis,Z)),up[:,2]);most=np.maximum(0,1.62+.18*(1-standing)-bent);smooth=float(max(g.get('smooth',2.) for g in far))
            def lacking(P):
                m=np.full(n,-9.)
                for g,w,p in aims:
                    s=g['side'];_,_,shoulder=collar(s,P,self.arm[s][:,0])
                    if g.get('straight'):d=p-shoulder;_,_,shoulder=collar(s,P,unit(back(rot['chest'],d)),stretch(d)*w)
                    m=np.where(w>1e-3,np.maximum(m,np.linalg.norm(p-shoulder,axis=1)-g.get('reach',.95)*A.arm),m)
                return m
            for crouch in(True,False):
                miss=np.array([lacking(bend(np.full(n,a))) for a in grid]);need=np.zeros(n)
                for i in range(n):
                    m=miss[:,i];top=max(zero+1,int(np.searchsorted(grid,most[i]))+1)
                    if m[zero]>0:
                        k=np.flatnonzero(m[zero:top]<=0)
                        if len(k):j=zero+k[0];need[i]=grid[j-1]+(grid[j]-grid[j-1])*m[j-1]/(m[j-1]-m[j])
                        else:need[i]=min(most[i],grid[zero+m[zero:top].argmin()])
                    elif exact[i]:
                        k=np.flatnonzero(m[:zero+1]>0)
                        if len(k):j=k[-1];need[i]=grid[j]+(grid[j+1]-grid[j])*m[j]/(m[j]-m[j+1])
                need=soft(need*ease(0,1,ask),smooth,wrap)
                # Whoever reaches far down bends the knees as well as the back.
                if not crouch or standing.max()<.01:break
                self.low=soft(.09*A.leg*ease(.85,1.5,bent+need)*(need>.02)*ease(0,1,ask)*standing,3,wrap)
            for _ in range(6):
                m=np.maximum(0,lacking(bend(need)))*ask*standing
                if m.max()<.004:break
                q=np.pad(m,2,mode='wrap' if wrap else 'edge');self.low=soft(np.minimum(.42*A.leg,self.low+1.1*np.max([q[i:i+n] for i in range(5)],0)),2.,wrap)
            bend(need);base=ride();P=trunk(base);self.need=need
        if look is not None:
            w=W(look.get('weight',.92));chest=rot['chest'];rel=T(chest)@rot['head'];calm=even(soft(rel.reshape(n,9),24,wrap).reshape(n,3,3));stray=rel@T(calm)
            if look.get('at') is not None:
                at=each(look['at'],n,3);eye=P['head']+mul(rot['head'],np.array([0,-.06,.07]));d=at-eye
                d=soft(d/np.maximum(np.linalg.norm(d,axis=1),.3)[:,None],look.get('smooth',2.),wrap);front=way(np.arctan2(chest[:,1,0],chest[:,0,0]))
                # Straight down has no heading of its own. The chest decides there.
                aim=heading(d+front*(.5*ease(.6,1,np.abs(d[:,2])))[:,None]);dive=np.arctan2(-d[:,2],np.maximum(-.2,dot(d,way(aim))))
            else:aim=dive=np.zeros(n)
            if look.get('yaw') is not None:aim=W(look['yaw'])
            if look.get('pitch') is not None:dive=W(look['pitch'])
            aim=aim+W(look.get('aside',0));dive=dive+W(look.get('down',0))
            upright=np.arctan2(chest[:,1,0],chest[:,0,0]);turn=(aim-upright+pi)%(2*pi)-pi;turn=1.15*np.tanh(turn/1.15)
            seen=yaw(upright+turn)@nod(dive)@tip(W(look.get('tilt',0)))@partway(np.broadcast_to(np.eye(3),(n,3,3)),stray,look.get('live',.8))
            a=apart(chest,seen);seen=partway(chest,seen,np.minimum(1,1.3/np.maximum(a,1e-6)))
            rot['head']=partway(rot['head'],seen,w);rot['neck']=partway(chest,rot['head'],.46);P=trunk(base)
        R={k:v for k,v in rot.items()};chest=rot['chest'];record=dict(plants={s:foot[s][3] for s in(-1,1)},hold=hold,misses=[],loose={s:np.maximum.reduce([self.free,down[s],np.zeros(n) if legs[s] is None else legs[s][0]]) for s in(-1,1)})
        for s in(-1,1):
            side=SIDE[s];N=lambda name:J[name+side]
            goal=spot[s];pose=sole[s];bend_=mul(rot['pelvis'],knee[s]);p=press[s]
            hip=P['pelvis']+mul(rot['pelvis'],N('thigh')-J['pelvis'])
            if self.free.max()>0:
                mid=P['pelvis']+mul(rot['pelvis'],.5*(J['thigh_l']+J['thigh_r'])-J['pelvis']);goal=mix(goal,mid+self.hang[s],self.free[:,None])
            if legs[s] is not None:
                w,at,r,k=legs[s];goal=mix(goal,at,w[:,None]);pose=partway(pose,r,w);p=np.maximum(p,w)
                if k is not None:bend_=mix(unit(bend_),unit(k),w[:,None])
            if s in K:bend_=mix(unit(bend_),unit(K[s]-hip),ease(0,.6,down[s])[:,None])
            thigh,calf,kneecap,heel=limb(N('thigh'),N('calf'),N('foot'),hip,goal,bend_,.35*(1-self.free),rot['pelvis'])
            loose=calf@nod(np.full(n,.30+.35*self.free));firm=np.maximum(p,down[s])
            # An ankle that carries nothing gives way before it bends too far.
            pose=partway(loose@turned_by(tame(T(loose)@pose,.65,.2,1.9)),pose,firm)
            point=-np.arcsin(np.clip(-pose[:,2,1],-1,1))
            # Toes stay on the ground while the heel comes up.
            near_=hold[s]&(self.free<.5);r=np.pad(near_,3,mode='wrap' if wrap else 'edge');near_=np.maximum(p,soft(np.max([r[i:i+n] for i in range(7)],0),1.,wrap)*(1-self.free))
            toes=pose@nod(-np.clip(point,0,1.1)*near_-.08*(1-near_))
            if toe[s] is not None:toes=partway(toes,toe[s][1],toe[s][0])
            R.update({'thigh'+side:thigh,'calf'+side:calf,'foot'+side:pose,'toes'+side:toes})
            P.update({'thigh'+side:hip,'calf'+side:kneecap,'foot'+side:heel,'toes'+side:heel+mul(pose,N('toes')-N('foot'))})
        for s in(-1,1):
            side=SIDE[s];N=lambda name:J[name+side];l1,l2=lengths[s];u,v,out=(self.arm[s][:,i] for i in range(3))
            line=unit(u*l1+v*l2);pole0=mul(chest,unit((u-dot(u,line)[:,None]*line)+.12*(out-dot(out,line)[:,None]*line)))
            cr,cp,shoulder=collar(s,P,u);free_wrist=shoulder+mul(chest,u*l1+v*l2);hand0=chest@self.hand[s]
            more=0.;_,fore,_,_=limb(N('upper'),N('fore'),N('hand'),shoulder,free_wrist,pole0,.45,cr,np.array([.75*s,-.6,-.25]));relax=T(fore)@hand0
            mine=[g for g in hands if g['side']==s];now=u
            for g in mine:
                if g.get('at',0) is None:
                    # Hold on where the recording put the hand, or on the ground right below.
                    w=W(g['weight'])*(W(g['weight'])>.5)+1e-9;p=(free_wrist*w[:,None]).sum(0)/w.sum();finger=(mul(hand0,N('ahead'))*w[:,None]).sum(0)
                    if g.get('frame')=='ground':
                        g['finger']=g.get('finger',unit(finger*[1,1,0]));g['palm']=g.get('palm',[0,0,-1.]);p=p[:2]+unit(np.asarray(g['finger'],float))[:2]*.085*A.hand
                        # Within reach of the straight arm.
                        o=(shoulder*w[:,None]).sum(0)/w.sum();d=p-o[:2];z=o[2]-float(G(*p,int(w.argmax())));p=o[:2]+d*min(1,math.sqrt(max(.01,(.96*A.arm)**2-z*z))/np.linalg.norm(d))
                    else:g['touch']='wrist'
                    g['at']=p
            for turn_ in range(4 if mine else 1):
                pole=pole0;bent=tame(relax);fold=W(curl[s] if isinstance(curl,dict) else curl);most=np.zeros(n);stiff=np.zeros(n)
                cr,cp,shoulder=collar(s,P,now,more if turn_ else 0.);goal=shoulder+mul(chest,u*l1+v*l2)
                for g in mine:
                    w=W(g['weight'])
                    if w.max()<1e-4:continue
                    p,h,o,r,flip=frame(g,P);world=g.get('frame','world' if 'at' in g else 'chest') in('world','ground');aim=pole
                    if p is not None:p=p-offset(g,fore@relax if h is None else h)
                    if g.get('elbow') is not None:
                        e=mul(yaw(face) if world else r,unit(np.asarray(g['elbow'],float)*[s,1,1]));aim=mix(pole,e,g.get('steer',.8))
                    elif p is not None:
                        # An elbow points back beside the body, down and out in front of it, outwards
                        # under a raised arm and down under one that crosses the chest.
                        d=unit(back(chest,p-shoulder));e=mix([.35*s,1,-.2],[.6*s,.35,-1.],ease(-.95,-.4,d[:,2])[:,None])
                        e=mix(mix(e,[1.3*s,.3,-.3],ease(0,.6,d[:,2])[:,None]),[.1*s,-.2,-1.],ease(.4,.85,-s*d[:,0])[:,None])
                        aim=mul(chest,unit(e-dot(e,d)[:,None]*d)+.25*back(chest,pole0))
                    if h is not None:
                        # The hand turns on its own forearm, so blending never sends it round the wrong way.
                        there=limb(N('upper'),N('fore'),N('hand'),shoulder,goal if p is None else p,aim,.45,cr,np.array([.75*s,-.6,-.25]))[1]
                        bent=mix(bent,tame(T(there)@h),w[:,None])
                    if p is not None:goal=mix(goal,p,w[:,None])
                    # On the way the elbow swings outwards, so it never crosses the arm's own line.
                    pole=mix(pole,aim,w[:,None])+mul(chest,np.array([1.3*s,.3,0]))*(4*w*(1-w)*.45)[:,None]
                    if g.get('curl') is not None:fold=mix(fold,W(g['curl']),w)
                    if p is not None:most=np.maximum(most,w)
                    stiff=np.maximum(stiff,w*g.get('flex',1.5))
                # Hanging arms stay outside the hips and ribs.
                local=back(rot['pelvis'],goal-P['pelvis'])+J['pelvis'];k=A.leg/.757;z=local[:,2]/k
                band=gate(.45,.62,1.02,1.22,z)*(1-most);deep=np.hypot(local[:,0]/A.wide[0],local[:,1]/A.wide[1])
                put=(deep<1)&(local[:,0]*s>0);local[:,0]+=np.where(put,s*band*(A.wide[0]*np.sqrt(np.maximum(0,1-(local[:,1]/A.wide[1])**2))-np.abs(local[:,0])),0)
                if clear is not None:
                    least=W(clear);x=local[:,0]*s;local[:,0]=np.where(least>0,s*(x+band*(.5*(least+x+np.sqrt((least-x)**2+.004))-x)),local[:,0])
                goal=P['pelvis']+mul(rot['pelvis'],local-J['pelvis'])
                upper,fore,elbow,end=limb(N('upper'),N('fore'),N('hand'),shoulder,goal,pole,.45,cr,np.array([.75*s,-.6,-.25]))
                hand=fore@turned_by(bent);now=unit(mix(u,back(chest,elbow-shoulder)/l1,most[:,None]))
                more=stretch(goal-shoulder)*most
                # Of two straight arms, the nearer one draws its shoulder back.
                for g in mine:
                    if g.get('straight'):firm=np.clip((firm if turn_ else 0)+(np.linalg.norm(goal-shoulder,axis=1)/A.arm-g.get('reach',.95))*1.6,-.35,.35);more=mix(more,firm,W(g['weight']))
            axis=unit(mul(fore,N('hand')-N('fore')));ahead=mul(hand,unit(N('ahead')));flex=np.arccos(np.clip(dot(axis,ahead),-1,1));limit=np.maximum(1.,stiff)
            hand=np.where((flex>limit)[:,None,None],swing(ahead,mix(axis,ahead,np.minimum(1,limit/np.maximum(flex,1e-6))[:,None]))@hand,hand)
            turns=winding(hand@T(fore),axis)
            # A forearm can only turn so far. Beyond that the whole hand gives way.
            held=1.35*np.tanh(turns/1.35)*(1-ease(1.9,2.9,np.abs(turns)));hand=about(axis,held-turns)@hand
            across=N('across');fingers=hand@about(across,fold*.9);tips=fingers@about(across,fold*1.25)
            R.update({'clavicle'+side:cr,'upper'+side:upper,'fore'+side:fore,'twist'+side:about(axis,held*.62)@fore,'hand'+side:hand,'fingers'+side:fingers,'tips'+side:tips})
            knuckle=end+mul(hand,N('fingers')-N('hand'))
            P.update({'clavicle'+side:cp,'upper'+side:shoulder,'fore'+side:elbow,'twist'+side:elbow,'hand'+side:end,'fingers'+side:knuckle,'tips'+side:knuckle+mul(fingers,N('tips')-N('fingers'))})
            for g in mine:
                w=W(g['weight']);p,h,*_=frame(g,P)
                if w.max()>.98 and p is not None:
                    d=np.linalg.norm(end+offset(g,hand if h is None else h)-p,axis=1)*(w>.98);record['misses'].append((('left','right')[s<0],float(d.max()),int(d.argmax())))
        r=np.stack([R[b] for b in BONES],1);p=np.stack([P[b] for b in BONES],1)
        # The recordings have a little marker noise left. Take it off without rounding the accents.
        if tidy:r=even(soft(r.reshape(n,-1),tidy,wrap).reshape(n,27,3,3));p=soft(p,tidy,wrap)
        return Frames(A.who,r,p,wrap,record=record,ground=G)

# ---------------------------------------------------------------- finished frames

class Frames:
    """What the game plays: the rotation and the place of every joint in the world."""
    def __init__(self,who,r,p,loop=False,hair=None,record=None,ground=None):
        self.who=who;self.r=r;self.p=p;self.loop=loop;self.record=record;self.ground=ground;self.hair=self.swing_hair() if hair is None else hair
    def __len__(self):return len(self.p)
    @property
    def actor(self):return Actor(self.who)
    def at(self,joint,offset=(0,0,0)):
        """Path of a joint, or of a point fixed to it, given from the joint in the pose of the rig."""
        k=B[joint];return self.p[:,k]+mul(self.r[:,k],offset)
    def turn(self,joint):return self.r[:,B[joint]]
    def face(self,i=-1):return float(np.arctan2(self.r[i,0,1,0],self.r[i,0,0,0]))
    def spot(self,i=-1):return self.p[i,0,:2].copy()
    def pins(self,i=-1,f=0):
        """Where the feet stand in frame i, as pins for frame f of the act that goes on from here."""
        out={}
        for s in(-1,1):
            J=self.actor.J;rest=(J['toes'+SIDE[s]]-J['foot'+SIDE[s]])*[1,1,0];front=-self.r[i,B['foot'+SIDE[s]],:,1];h=float(heading(front))
            out[s]=[(f,self.p[i,B['toes'+SIDE[s]],:2]-mul(yaw(h),rest)[:2],h)]
        return out
    def top(self,at,i=0,wide=.07):
        """Height of the highest skin or clothes over a point, to rest a hand or a knee on."""
        try:m=mesh(self.who);v,j,w=m['p'],m['joint'],m['weight']
        except (OSError,KeyError):
            v=np.concatenate([self.actor.skin[k] for k in range(27)]);j=np.repeat(range(27),[len(self.actor.skin[k]) for k in range(27)])[:,None];w=np.ones(j.shape)
        p=sum(w[:,k:k+1]*(self.p[i][j[:,k]]+mul(self.r[i][j[:,k]],v-self.actor.rest[j[:,k]])) for k in range(j.shape[1]))
        near_=np.linalg.norm(p[:,:2]-np.asarray(at,float)[:2],axis=1)<wide
        return float(p[near_,2].max()) if near_.any() else float('nan')
    def clear(self,most=.25):
        """Lift the whole body where some part of it lies deeper than the skin gives, such as on
        uneven ground after `floor`. Standing feet are left alone."""
        n=len(self);need=np.zeros(n);f=np.arange(n)[:,None]
        for b in range(27):
            w=self.p[:,b][:,None]+np.einsum('fab,kb->fka',self.r[:,b],self.actor.skin[b]-self.actor.rest[b])
            if BONES[b][:4] not in('fing','tips'):need=np.maximum(need,(self.ground(w[...,0],w[...,1],np.broadcast_to(f,w.shape[:2]))-w[...,2]).max(1)-.006)
        q=np.pad(np.where(need>.012,np.minimum(need,most),0),4,mode='wrap' if self.loop else 'edge')
        self.p=self.p+Z*soft(np.max([q[i:i+n] for i in range(9)],0),2.5,self.loop)[:,None,None];return self
    def after(self,before,seconds=.5,i=-1):
        """Begin in frame i of what came before, and let the difference die away. For an act that is
        no loop. The feet slide if they stand elsewhere, so give settle the `pins` of the old act."""
        return self.bent(before,i,0,1-ease(0,seconds,np.arange(len(self))/RATE))
    def into(self,next_,seconds=.6,i=0):
        """End in frame i of what comes next, such as the first of a loop."""
        return self.bent(next_,i,-1,ease(len(self)-1-seconds*RATE,len(self)-1,np.arange(len(self),dtype=float)))
    def bent(self,other,i,mine,w):
        dp=other.p[i]-self.p[mine];dr=other.r[i]@T(self.r[mine]);k=w>0
        print('   %s joins with %.0f cm and %.0f degrees at most'%(other.who,100*np.linalg.norm(dp,axis=1).max(),np.degrees(apart(dr,np.eye(3)).max())))
        # Joints that hardly move go straight there, which keeps feet still. Far ones swing on their bones.
        far=float(ease(.10,.30,np.linalg.norm(dp,axis=1).max()));hips=self.p[:,0]+dp[0]*w[:,None];own=self.p-self.chain(self.r,self.p[:,0])
        theirs=other.p[i]-self.chain(other.r[i][None],other.p[i][None,0])[0];self.p=self.p+dp*w[:,None,None];self.r=self.r.copy()
        self.r[k]=partway(np.broadcast_to(np.eye(3),(k.sum(),27,3,3)),np.broadcast_to(dr,(k.sum(),27,3,3)),w[k][:,None])@self.r[k]
        self.p=mix(self.p,self.chain(self.r,hips)+mix(own,theirs,w[:,None,None]),far);self.hair=self.swing_hair();return self
    def chain(self,r,hips):
        """Where the joints are when every bone hangs from the one before it."""
        p=np.zeros((len(r),27,3));p[:,0]=hips;rest=self.actor.rest
        for b in range(1,27):
            name=BONES[b][:-2] if b>4 else BONES[b];a=dict(spine='pelvis',chest='spine',neck='chest',head='neck',clavicle='chest',upper='clavicle',fore='upper',
                twist='upper',hand='fore',fingers='hand',tips='fingers',thigh='pelvis',calf='thigh',foot='calf',toes='foot')[name]
            a=B[a if a in B else a+BONES[b][-2:]];p[:,b]=p[:,a]+mul(r[:,a],rest[b]-rest[a])
        return p
    def then(self,other):
        """One act after another."""
        return Frames(self.who,np.concatenate([self.r,other.r]),np.concatenate([self.p,other.p]),False,ground=self.ground)
    def matrices(self):
        m=np.zeros((len(self),27,4,4));m[:,:,:3,:3]=self.r;m[:,:,:3,3]=self.p-np.einsum('fjab,jb->fja',self.r,self.actor.rest);m[:,:,3,3]=1
        return m
    def swing_hair(self):
        """Sprung hair: how far its loose end trails the head, in metres. Elin's ponytail also hangs
        straight down when she bows her head or leans it back."""
        p=self.at('head',(0,.156,-.072));n=len(p);hang=np.zeros((n,3))
        if self.who=='elin':
            skull=self.r[:,B['head']];tail=np.array([0,.045,-.165]);hang=.85*(mul(yaw(heading(-skull[:,:,1])),tail)-mul(skull,tail))
        if self.loop:p=np.concatenate([p,p,p])
        x=p[0].copy();v=np.zeros(3);out=[];step=1/RATE/8
        for a,b in zip(p,np.r_[p[1:],p[-1:]]):
            out.append(x-a)
            for j in range(8):v+=(150*(a+(b-a)*j/8-x)-9*v)*step;x=x+v*step
        d=np.array(out);size=np.linalg.norm(d,axis=1,keepdims=True);d*=.17*np.tanh(size/.17)/np.maximum(size,1e-6)
        return (d[n:2*n] if self.loop else d)+hang

def judge(name,a,quiet=False):
    """Numbers that expose awkward movement before anyone has to look at it, in one line."""
    n=len(a);A=a.actor;J=A.J;r,p=a.r,a.p;notes=[]
    q=np.concatenate([r,r[:1]]) if a.loop else r;turn=np.degrees(apart(q[1:],q[:-1]));f,j=np.unravel_index(turn.argmax(),turn.shape)
    fast='%s %.0f deg at %.2f'%(BONES[j],turn[f,j],f/RATE)
    if a.loop:
        jump=np.linalg.norm(p[0]-p[-1],axis=1).max();usual=np.linalg.norm(np.diff(p,axis=0),axis=2).max()
        if jump>1.5*usual+.002:notes.append('loop jumps %.0f mm'%(jump*1000))
    slip=0.
    if a.record:
        for s in(-1,1):
            # A foot rolls over its heel and then its toes, so one of them stands still at a time.
            k=B['foot'+SIDE[s]];heel=p[:,k]+mul(r[:,k],np.array([0,.035,-J['foot'+SIDE[s]][2]]));ball=p[:,B['toes'+SIDE[s]]]
            for first,count,*_ in a.record['plants'][s]:
                i=np.arange(first+2,first+count-3)
                if count>8:slip=max(slip,(np.minimum(*[np.linalg.norm(np.diff(q[i%n,:2],axis=0),axis=1) for q in(heel,ball)])*(a.record['loose'][s][i[1:]%n]<.02)).max()*RATE)
    jolt=max((1000*np.linalg.norm(np.diff(p[:,B[b]],2,axis=0),axis=1).max(),b,np.linalg.norm(np.diff(p[:,B[b]],2,axis=0),axis=1).argmax()) for b in('pelvis','head')) if n>2 else(0,'head',0)
    if jolt[0]>30:notes.append('%s jolts at %.2f'%(jolt[1],jolt[2]/RATE))
    twist=[]
    for side in SIDE.values():
        for x,y,z in(('clavicle','upper','fore'),('upper','fore','hand'),('fore','hand','fingers')):
            rel=T(r[:,B[x+side]])@r[:,B[y+side]];k=np.degrees(winding(rel,unit(J[z+side]-J[y+side])));k=(k+180)%360-180;i=np.abs(k).argmax();twist.append((abs(k[i]),y+side,i))
    twist=max(twist)
    span=[]
    for side in SIDE.values():
        for x,y in(('upper','fore'),('fore','hand'),('thigh','calf'),('calf','foot')):
            l=np.linalg.norm(p[:,B[x+side]]-p[:,B[y+side]],axis=1)-np.linalg.norm(J[x+side]-J[y+side]);span.append((abs(l).max(),x+side))
    span=max(span);deep=[];inside=[]
    if a.ground is not None:
        for b in range(27):
            q=A.skin[b]-A.rest[b];w=p[:,b][:,None]+np.einsum('fab,kb->fka',r[:,b],q);i=np.arange(n)[:,None]
            d=a.ground(w[...,0],w[...,1],np.broadcast_to(i,w.shape[:2]))-w[...,2]
            boards=on_pier(w[...,0],w[...,1])&(w[...,2]>.35)&(w[...,2]<DECK) if hasattr(a.ground,'up') else np.zeros(d.shape,bool)
            into=np.where(boards,DECK-w[...,2],0);d=np.where(d>.35,0,d)
            k=np.unravel_index(d.argmax(),d.shape);deep.append((d[k],BONES[b],k[0]));k=np.unravel_index(into.argmax(),d.shape);inside.append((into[k],BONES[b],k[0]))
        deep=max(deep);inside=max(inside)
        if deep[0]>.015:notes.append('%s %.0f mm into the ground at %.2f'%(deep[1],deep[0]*1000,deep[2]/RATE))
        if inside[0]>.015 and inside[1:]!=deep[1:]:notes.append('%s %.0f mm into the boards at %.2f'%(inside[1],inside[0]*1000,inside[2]/RATE))
    if a.record:
        for hand,d,f in a.record['misses']:
            if d>.012:notes.append('%s hand misses by %.0f mm at %.2f'%(hand,d*1000,f/RATE))
    if span[0]>.015:notes.append('%s stretches %.0f mm'%(span[1],span[0]*1000))
    if turn.max()>45:notes.append('fast')
    if slip>.06:notes.append('slides')
    if twist[0]>100:notes.append('wrung')
    if not quiet:print('%-14s %4d frames%s  fastest %s  slip %.3f m/s  jolt %.0f mm  twist %s %.0f deg at %.2f  bones %.0f mm  %s'%(name,n,' loop' if a.loop else '',fast,slip,jolt[0],twist[1],twist[0],twist[2]/RATE,span[0]*1000,('! '+', '.join(notes)) if notes else 'ok'),flush=True)
    return dict(fast=float(turn.max()),slip=slip,jolt=jolt[0],twist=twist[0],stretch=span[0],notes=notes)

# ---------------------------------------------------------------- the files of the game

ROW=np.dtype([('joint',[('q','<i2',4),('p','<f4',3)],27),('hair','<f4',3)])
@contextmanager
def alone(where):
    """One reader or writer of a folder's acts at a time, since several people work on them at once."""
    with open(Path(tempfile.gettempdir())/('acts-%s.lock'%hashlib.md5(str(where.resolve()).encode()).hexdigest()[:12]),'w') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        yield
def save(acts,where=folder,keep=True):
    """Write Acts.bin and Acts.json. Acts that are there already stay, unless they are replaced.
    `keep` may also be the names that are allowed to stay."""
    where=Path(where);where.mkdir(parents=True,exist_ok=True);assert ROW.itemsize==552;fresh={}
    for name,a in acts.items():
        row=np.zeros(len(a),ROW);q=quat(a.r);q[0]*=np.where(q[0,:,3:]<0,-1,1)
        for i in range(1,len(q)):q[i]*=np.where(dot(q[i],q[i-1])[:,None]<0,-1,1)
        row['joint']['q']=np.round(q*32767);row['joint']['p']=a.p;row['hair']=a.hair
        assert np.isfinite(a.p).all() and np.isfinite(q).all() and np.isfinite(a.hair).all(),name
        fresh[name]=(dict(who=a.who,loop=bool(a.loop)),row)
    with alone(where):
        every={}
        if keep and (where/'Acts.json').exists():
            info,rows=raw(where);every={k:(dict(who=a['who'],loop=a['loop']),rows[a['first']:a['first']+a['count']]) for k,a in info['acts'].items() if keep is True or k in keep}
        every.update(fresh);index={};first=0
        for name,(a,row) in every.items():index[name]=dict(who=a['who'],first=first,count=len(row),loop=a['loop']);first+=len(row)
        for name,data in(('Acts.bin',b''.join(row.tobytes() for _,row in every.values())),('Acts.json',json.dumps(dict(rate=RATE,acts=index)).encode())):
            (where/(name+'.new')).write_bytes(data);(where/(name+'.new')).replace(where/name)
def raw(where):return json.loads((where/'Acts.json').read_text()),np.fromfile(where/'Acts.bin',ROW)
def load(where=folder):
    """Read the acts back, as Frames by name."""
    where=Path(where);out={}
    with alone(where):info,rows=raw(where)
    for name,a in info['acts'].items():
        row=rows[a['first']:a['first']+a['count']]
        out[name]=Frames(a['who'],matrix(row['joint']['q'].astype(float)),row['joint']['p'].astype(float),a['loop'],hair=row['hair'].astype(float))
    return out
