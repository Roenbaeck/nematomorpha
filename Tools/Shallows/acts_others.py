"""Everybody else's acts in scene 2: sara, johan, anders, nour, medic and vera.

They are recorded movement, made with Tools/Cast/acting.py and listed in ACTS for acts.py. Where Tomas
is, and who has hold of what, comes from together.py. Places and times are in README.md.
"""
import sys;sys.dont_write_bytecode=True
from functools import cache
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1]/'Cast')]
from acting import *
import together

SPOT=np.array([-1.62,5.83]);WRONG=np.array([-3.40,4.30]);ACROSS=np.array([-2.15,5.10])
SHALLOWS=np.array([-4.90,3.40]);SHORE=np.array([-5.40,.20])
AT_SPOT=(-1.45,5.83,.5)                         # his chest, where he stood
EDGE=(-.72,6.10,1.0)                            # Elin on her knees above the place

def loop(seconds):
    """The instants of a loop, and the same with enough more to fold its end over its start."""
    n=round(seconds*RATE);return n,np.arange(n)/RATE,clock(seconds*1.25)
def gaze(t,*keys,time=.35):
    """Eyes rest on one thing after another. Heads turn quickly and then stay."""
    return passing(t,*keys,time=time,arc=(0,0,0))
def restless(t,period,seed,rates=(2,3,5),even_=1.):
    """An uneven swinging between about -1 and 1 that repeats after `period`."""
    r=np.random.default_rng(seed);a=np.array([k**-even_ for k in rates]);a/=a.sum()
    return sum(x*np.sin(2*pi*(k*t/period+p)) for k,x,p in zip(rates,a,r.uniform(0,1,len(rates))))
def f_(v):return np.r_[v,0.]
def tremble(a,t,period,size=.008,rate=5.4,seed=1):
    """Shivering: it comes and goes, mostly in the shoulders and the jaw."""
    k=round(rate*period);w=.55+.45*restless(t,period,seed,(1,2,3))
    for i,(part,g) in enumerate(dict(spine=.3,chest=1.,neck=1.1,head=1.3).items()):
        x=g*size*w;a.rot[part]=about(way(a.face),x*np.sin(2*pi*(k*t/period+.1*i)))@about(way(a.face+pi/2),.7*x*np.sin(2*pi*((k+1)*t/period+.2*i)))@a.rot[part]
    return a
def swinging(t,period,middle,size,seed):
    """Times in a recording for a loop: to and fro around a posture that is worth keeping."""
    return middle+size*restless(t,period,seed,(1,2,3),1.6)
def aside(face):return way(np.asarray(face,float)+pi/2)
def wading(a,t,w=1.,lean=.10,wide=.44,ahead=.24,swing=.55,twist=.55,lift=0.):
    """What the water does to a walk: the trunk leads, the hips turn into each step and the shoulders
    against it, and the arms are held out over the surface. Returns the goals for the hands."""
    w=.97*np.array(np.broadcast_to(np.asarray(w,float),(len(a),)));f=way(a.face)[:,:2];d=soft(dot(a.foot[1][:,:2]-a.foot[-1][:,:2],f),1.5)
    a.bow(lean*w,hips=.35);a.turn('pelvis',yaw(-twist*d*w));a.turn('chest',yaw(twist*.9*d*w));a.turn('spine',yaw(twist*.2*d*w))
    deep=np.maximum(0,-Bed.height(*a.root[:,:2].T));k=a.actor.leg/.806
    z=deep+np.interp(deep,[.2,.45,.7,1.],np.array([.50,.34,.22,.06])*k)+lift
    return [dict(side=s,weight=w,frame='heading',at=np.c_[np.full(len(a),wide*k+.03*s),-(ahead*k-s*swing*d),z+.04*s*np.tanh(4*d)],touch='palm',curl=.22,reach=None) for s in(-1,1)]

def stooping(who,u,at,face,wide=1.7,up=.62,wrap=False,bent=.80):
    """Bent over something on the ground, from 77_08 at the times `u`, but not as deep in the
    knees: `up` of it is taken back, and `bent` is the length of the legs. The feet stand apart."""
    n=len(u);a=who.clip('77_08',u).stand(at,face);a.over(who.waiting(np.arange(n)/RATE,at,face),up,legs=0,pelvis=up)
    for s in(-1,1):a.reach[s]=bent+.35*(a.reach[s]-a.reach[s].mean())
    a.marks=who.stances(at,face,0,wide);return a

# ---------------------------------------------------------------- Sara

@cache
def sara_stand():
    """Up to her knees, looking out over the lake with the evening sun on her."""
    her=Actor('sara');n,t,long=loop(10)
    a=her.clip('137_28',swinging(t,10,20.4,.9,12)).stand(SHALLOWS,3.75,.7);a.marks=her.stances(SHALLOWS,3.75,0,1.1);a.breathe(t,.014,.3)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=gaze(t,(0,(-9,14,.4)),(3.4,(-4,16,.6)),(6.6,(-6,7,0)),(9.4,(-9,14,.4)),time=.8),weight=.8))
FIRST,TURNED=3.75,2.25                          # the lake, and the pier
@cache
def sara_look():
    """She has turned to the pier. A man was standing there. She looks at the water, at Elin, and at the water."""
    her=Actor('sara');n,t,long=loop(8)
    a=her.clip('137_28',swinging(t,8,19.6,.7,21)).stand(SHALLOWS,TURNED,.7);a.marks=her.stances(SHALLOWS,TURNED,0,1.12);a.breathe(t,.016,.375)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=gaze(t,(0,AT_SPOT),(2.3,EDGE),(3.5,(-1.0,5.7,.1)),(5.3,(-1.9,4.6,0)),(6.7,AT_SPOT),time=.45),weight=.9))
@cache
def sara_turn():
    """Somebody calls from the pier. Two steps round, through water to her knees."""
    her=Actor('sara');t=clock(4);old,goal=sara_stand(),sara_look()
    idle=her.clip('137_28',swinging(t*.4,10,20.4,.9,12)).stand(SHALLOWS,FIRST,.7);idle.marks=her.stances(SHALLOWS,FIRST,0,1.1)
    a=her.turning(t,SHALLOWS,FIRST,TURNED,.5,1.05,before=idle,after=her.waiting(t,SHALLOWS,TURNED,5.,frame=len(t)-1,wide=1.12));a.breathe(t,.015,.3)
    a.over(her.clip('137_28',19.6+.1*t).stand(SHALLOWS,TURNED,.7),ease(1.4,2.4,t),legs=0,pelvis=0)
    see=gaze(t,(0,(-9,14,.4)),(.35,(-4,12,1.)),(.95,EDGE),(2.2,AT_SPOT),time=.32)
    out=a.settle(stage(),hands=wading(a,t,.8*gate(.35,.8,1.4,2.2,t),wide=.40),look=dict(at=see,weight=curve(t,(0,.8),(.5,.92),(4,.9))),pins={s:old.pins(0,0)[s]+goal.pins(0,len(t)-1)[s] for s in(-1,1)})
    return out.after(old,.6,0).into(goal,.8)
@cache
def sara_search():
    """Where he is not. Bent double, feeling over the bottom with both hands."""
    her=Actor('sara');n,t,_=loop(8);face=2.45;p=2*pi*t/8
    a=stooping(her,3.9+1.25*np.sin(p)+.3*np.sin(2*p+1),WRONG,face,wrap=True)
    f,l=way(face)[:2],aside(face)[:2];hands=[]
    for s in(-1,1):
        q=WRONG+f*(.42+.13*restless(t,8,3+s))[:,None]+l*(s*.19+.13*restless(t,8,20+s,(2,3,4)))[:,None]
        hands.append(dict(side=s,weight=1,at=np.c_[q,-.27+.06*restless(t,8,14+s,(3,5,7))],finger=mix(f_(f),-Z,.62),palm=mix(-Z,-f_(l)*s,.35),curl=.2))
    see=gaze(t,(0,(*(WRONG+f*1.),-.1)),(2.1,(*(WRONG+f*.9+l*.45),-.1)),(3.9,(*(WRONG+f*1.1-l*.4),-.1)),(5.6,AT_SPOT),(6.9,(*(WRONG+f*1.),-.1)))
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=see,weight=.85))

@cache
def sara_alarm():
    """He has been gone too long. She calls to Elin, then over her shoulder to the beach, and wades to the
    wrong place."""
    her=Actor('sara');t=clock(7.5);old,goal=sara_look(),sara_search();face=TURNED
    two=SHALLOWS+way(face)[:2]*.62;end=goal.spot(0);last=goal.face(0)
    # She sets out from the very posture of the loop.
    a=her.clip('137_28',swinging(t*.4,8,19.6,.7,21)).stand(SHALLOWS,face,.7);a.marks=her.stances(SHALLOWS,face,0,1.12)
    # Two steps towards the place, and there she stops and shouts.
    go1=her.go(t,Route(SHALLOWS,two),2.0,3.15,'careful',before=a,ramp=.35)
    way2=Route(two,two+(WRONG-two)*.5+[.02,-.05],WRONG);rest=stooping(her,4.15+0*t,WRONG,last)
    a=her.go(t,way2,4.55,6.7,'heavy',before=go1,after=rest,ramp=.35)
    call=her.clip('143_25',curve(t,(0,.3),(2.9,.6),(3.5,1.45),(4.9,2.45),(5.6,4.8),(7.5,5.2)),mirror=True).stand(two,face)
    up=gate(2.95,3.45,4.35,4.95,t);a.over(call,0,right=up)
    fear=gate(1.0,1.5,1.95,2.5,t);a.over(her.clip('79_73',3.2+.35*t).stand(two,face),0,right=.75*fear,left=.9*fear)
    # Dread lifts the ribs, and the call throws the body forward.
    a.breathe(t,.02,.42);a.bow(-.10*gate(1.1,1.7,1.85,2.0,t)+.10*gate(1.85,2.0,2.7,3.1,t),hips=.1)
    back_=gate(2.95,3.4,4.5,5.0,t);a.turn('pelvis',yaw(-.25*back_));a.turn('spine',yaw(-.45*back_));a.turn('chest+',yaw(-.75*back_))
    down=ease(6.4,7.3,t);wet=wading(a,t,(1-gate(2.95,3.3,4.4,4.8,t))*gate(1.9,2.4,6.1,6.7,t),wide=.40)
    f=goal.at('hand_l');hands=wet+[dict(side=s,weight=down,at=np.tile(goal.at('hand'+SIDE[s])[0],(len(t),1)),touch='wrist') for s in(-1,1)]
    see=gaze(t,(0,AT_SPOT),(1.62,(-1.1,5.6,0)),(1.98,(.2,8.4,1.7)),(2.75,AT_SPOT),(3.25,(-4.6,-1.4,1.4)),(3.95,(-3.2,-.8,1.2)),(4.6,AT_SPOT),(5.5,(*WRONG,-.1)),(6.6,(*(WRONG+way(2.45)[:2]*1.),-.1)),time=.3)
    out=a.settle(stage(),hands=hands,look=dict(at=see,weight=curve(t,(0,.9),(.4,.95),(6.6,.95),(7.4,.85))),pins={s:old.pins(0,0)[s]+goal.pins(0,len(t)-1)[s] for s in(-1,1)})
    return out.after(old,.7,0).into(goal,.7)

@cache
def sara_reach():
    """At the place. The water stands to her ribs when she bends. Both arms go in under the boards, one of
    them as far as it will reach, with her cheek at the surface. Her hands come up empty."""
    her=Actor('sara');n,t,_=loop(8);at,face=SPOT+[-.05,.02],1.74;f,l=way(face)[:2],aside(face)[:2];p=2*pi*t/8
    a=stooping(her,3.9+1.1*np.sin(p+2)+.3*np.sin(2*p),at,face,1.45,.75,True,.93)
    up=gate(4.6,5.5,6.4,7.5,t);far=gate(2.0,2.8,3.6,4.3,t);hands=[]
    for s in(-1,1):
        q=at+f*(.60+.08*restless(t,8,31+s)+(.11 if s<0 else -.12)*far)[:,None]+l*(s*.17+.12*restless(t,8,41+s,(2,3,4))+(.10*far if s<0 else 0))[:,None]
        z=-.27+.06*restless(t,8,51+s,(3,5,7))+.06*far*(s<0)
        w=np.roll(up,2*s);clear_=at+f*(.40-.02*s)+l*(s*.13)
        hands.append(dict(side=s,weight=.97,at=mix(np.c_[q,z],np.r_[clear_,.17+.03*s],w[:,None]),curl=.2,elbow=[.7,.25,-.6]))
        hands.append(dict(side=s,weight=.97*w,at=np.r_[clear_,.17+.03*s],finger=f_(f*.9-l*s*.45),palm=[-.35*f[0],-.35*f[1],.9],curl=.42,elbow=[.7,.25,-.6]))
    under=f_(at+f*1.2);see=gaze(t,(0,under+[0,.2,-.1]),(2.3,f_(at+f*.6-l*.9)+[0,0,.15]),(4.0,under-[0,.2,.1]),(5.2,f_(at+f*.45)+[0,0,.1]),(6.3,(.6,5.75,-.1)),(7.6,under+[0,.2,-.1]),time=.45)
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=see,weight=.85))
@cache
def sara_cross():
    """A voice from the pier, and she understands how wrong she was. As fast as the water lets her."""
    her=Actor('sara');t=clock(7);old,goal=sara_search(),sara_reach();face,last=old.face(0),goal.face(0);at=goal.spot(0)
    way_=Route(old.spot(0),(-2.62,4.98),SPOT+[-.05,.02])
    a=her.go(t,way_,1.0,5.5,'heavy',before=stooping(her,4.15+.4*t,WRONG,2.45),after=her.waiting(t,SPOT+[-.05,.02],1.74,3.6,frame=len(t)-1,wide=1.45),keys=((1.0,0),(1.7,.9),(3.6,1.05),(4.7,.9),(5.5,0)))
    a.breathe(t,.02,.5);out=gate(.7,1.4,5.0,5.8,t);wet=wading(a,t,out,lean=.16,swing=.7,twist=.75)
    rest=[dict(side=s,weight=(1-ease(.35,1.0,t))*(1 if k==0 else 0)+ease(5.5,6.7,t)*(k==1),at=np.tile(x.at('hand'+SIDE[s])[0],(len(t),1)),touch='wrist') for s in(-1,1) for k,x in enumerate((old,goal))]
    see=gaze(t,(0,(*(WRONG+way(2.45)[:2]),-.1)),(.5,EDGE),(1.15,AT_SPOT),(1.7,EDGE),(2.5,(-1.2,5.83,0)),(5.6,(-.7,5.9,-.1)),time=.3)
    out=a.settle(stage(),hands=wet+rest,look=dict(at=see,weight=.9),pins={s:old.pins(0,0)[s]+goal.pins(0,len(t)-1)[s] for s in(-1,1)})
    return out.after(old,.5,0).into(goal,.7)

# ---------------------------------------------------------------- Johan

class Part:
    """The rest of a Route from some way along it."""
    def __init__(self,route,start,end=None):self.route=route;self.start=start;self.length=(end or route.length)-start
    def at(self,s):return self.route.at(np.asarray(s,float)+self.start)
@cache
def johan_stand():
    """On the sand after his swim, watching the lake."""
    him=Actor('johan');n,t,long=loop(10);face=2.75
    a=him.clip('40_10',2.9+2.5*np.sin(2*pi*long/20)).stand(SHORE,face);a.over(him.clip('137_28',19.9+.4*np.sin(long)),0,left=1)
    a=him.waiting(long,SHORE,face,3.).over(a,.6,legs=0,left=1);a=a.looped(n)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=gaze(t,(0,(-4.5,3.6,.8)),(2.6,(-1.4,6.2,.6)),(6.1,(-6.5,12,.2)),(8.4,(-4.5,3.6,.8)),time=.6),weight=.8))
@cache
def johan_beach():
    """Earlier, further along the sand, with nothing on his mind."""
    him=Actor('johan');n,t,long=loop(10);at=np.array([-7.0,.15]);face=2.95
    a=him.clip('40_10',2.9+2.5*np.sin(2*pi*long/20+1.1)).stand(at,face);a.over(him.clip('137_28',19.9+.4*np.sin(long)),0,left=1)
    a=him.waiting(long,at,face,5.).over(a,.6,legs=0,left=1);a=a.looped(n)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=gaze(t,(0,(-9,15,.5)),(3.1,(.3,9.,1.5)),(6.4,(-12,12,.2)),(8.7,(-9,15,.5)),time=.7),weight=.75))
@cache
def johan_reach():
    """Beside her with the lake to his hips, sweeping the bottom. Up for air, and down again."""
    him=Actor('johan');n,t,_=loop(8);at,face=ACROSS,1.45;f,l=way(face)[:2],aside(face)[:2];p=2*pi*t/8
    a=stooping(him,3.9+1.2*np.sin(p+4)+.3*np.sin(2*p+3),at,face,1.6,.6,True,.86);up=gate(.9,1.7,2.3,3.3,t);hands=[]
    for s in(-1,1):
        q=at+f*(.50+.15*restless(t,8,61+s))[:,None]+l*(s*.22+.17*restless(t,8,71+s,(2,3,4)))[:,None];z=-.36+.07*restless(t,8,81+s,(3,5,7))
        hands.append(dict(side=s,weight=.97,at=mix(np.c_[q,z],np.r_[at+f*.42+l*s*.30,.06-.05*s],np.roll(up,-2*s)[:,None]),curl=.2,elbow=[.7,.3,-.6]))
    see=gaze(t,(0,f_(at+f*1.1)-[0,0,.1]),(1.3,(-1.1,5.75,.1)),(2.2,(-1.55,5.9,.5)),(3.0,f_(at+f*1.1-l*.4)-[0,0,.1]),(5.2,f_(at+f*1.1+l*.5)-[0,0,.1]),(7.6,f_(at+f*1.1)-[0,0,.1]),time=.4)
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=see,weight=.85))
@cache
def johan_run():
    """From the sand at a run until the lake takes his legs, and then the slow rest of the way."""
    him=Actor('johan');t=clock(7);old,goal=johan_stand(),johan_reach()
    way_=Route(old.spot(0),(-4.80,1.45),(-3.80,3.20),(-2.80,4.50),ACROSS);d=travel(t,way_.length,(.45,0),(1.1,2.5),(1.9,2.9),(2.25,1.7),(2.6,1.15),(4.6,.9),(5.3,0))
    j=3.75;k=float(np.interp(j,d,t));run=him.walk(t,Part(way_,0,j),np.minimum(d,j),'run',last=1);wade=him.walk(t,Part(way_,j),d-j,'heavy',first=1);print('   runs %d steps at %.2f, wades %d at %.2f from %.2f s'%(run.steps,run.ratio,wade.steps,wade.ratio,k))
    a=him.waiting(t,SHORE,2.75,3.);a.over(run,ease(.4,.9,t)).over(wade,ease(k-.16,k+.16,t));a.over(him.waiting(t,ACROSS,1.45,3.6,wide=1.6,frame=len(t)-1),ease(4.8,5.45,t))
    # The water stops his shins and the rest of him goes on.
    a.bow(.20*gate(1.75,2.2,2.4,3.0,t),hips=.3);a.breathe(t,.02,.55)
    wet=wading(a,t,gate(k-.25,k+.1,4.9,5.6,t),lean=.15,swing=.75,twist=.7,lift=.10*gate(1.6,2.1,2.4,3.1,t))
    rest=[dict(side=s,weight=ease(5.2,6.5,t),at=np.tile(goal.at('hand'+SIDE[s])[0],(len(t),1)),touch='wrist') for s in(-1,1)]
    see=gaze(t,(0,(-4.5,3.6,.8)),(.35,AT_SPOT),(3.9,(-1.3,5.8,.1)),(5.6,f_(ACROSS+way(1.45)[:2]*1.1)-[0,0,.1]),time=.3)
    out=a.settle(stage(),hands=wet+rest,look=dict(at=see,weight=.88),pins={s:old.pins(0,0)[s]+goal.pins(0,len(t)-1)[s] for s in(-1,1)})
    return out.after(old,.5,0).into(goal,.7)

# ---------------------------------------------------------------- the two of them with Tomas

def glances(eye,yaw_,pitch,*others):
    """Yaw and pitch for `look`: ahead as given, and turned to each of the `others` by its share. That is
    a place, or a yaw and a pitch when it is somewhere behind."""
    y,p=np.array(yaw_,float),np.array(pitch,float)
    for w,q in others:
        if len(q)==3:d=np.asarray(q,float)-eye;q=heading(d),np.arctan2(-d[:,2],np.linalg.norm(d[:,:2],axis=1))
        y=y+w*(near(q[0],y)-y);p=p+w*(q[1]-p)
    return dict(yaw=y,pitch=p)
def astride(a,least):
    """Keep the feet on their own sides of the hips, where a recording lets them cross."""
    l=way(a.face+pi/2)[:,:2]
    for s in(-1,1):x=s*dot(a.foot[s][:,:2]-a.root[:,:2],l);a.foot[s][:,:2]+=l*(s*(.5*(least+x+np.sqrt((least-x)**2+.0016))-x))[:,None]
    return a
def bringing(who,gait,others,ahead,aside_,least=.10,drop=.07,**gait_):
    """Backwards towards the sand in short heavy steps, bent over him, one hand under his arm and the
    other round his wrist. The back takes every tug a moment before he follows. The legs stay outside his arm."""
    me=Actor(who);t=clock(together.FOUND);grip=together.hold(who,t);inner=1 if who=='johan' else -1
    xy,h=together.PATH.at(np.linspace(0,together.END,9));out_=together.ARM[who]
    way_=Route(*(xy+way(h)[:,:2]*ahead+together.flank(h)[:,:2]*out_*aside_))
    def held(at,face,f):
        q=me.clip('81_08',5.4+.35*np.sin(1.1*t),mirror=gait_.get('mirror',False)).stand(at,face,.6);q.marks=me.stances(at,face,f,1.5);return q
    first,last=(float(way_.way[i])+pi for i in(0,-1))
    a=me.go(t,way_,together.START,together.STOP,gait,keys=together.HAUL,before=held(way_.xy[0],first,0),after=held(way_.xy[-1],last,len(t)-1),**gait_);astride(a,least)
    for s in(-1,1):a.hold[s][(t<together.START)|(t>together.STOP+.15)]=True
    v=soft(np.gradient(together.along(t))*RATE,3);pull=np.tanh(6*soft(np.gradient(v)*RATE,4))
    a.bow(-.10*pull-.10*ease(0,.5,v),hips=.6);a.breathe(t,.022,.6)
    hands=[dict(side=inner,weight=1,at=grip['armpit'],touch='palm',curl=.5,reach=.97,smooth=4,face=.5),
           dict(side=-inner,weight=1,at=grip['wrist'],touch='grip',curl=.85,reach=.97,smooth=4,face=.5)]
    eye=np.c_[a.root[:,:2]-way(h.mean())[:2]*.55,np.interp(t,[0,14],[.45,.85])];h=together.hips(t)[1]
    return a.settle(stage(),hands=hands,drop=drop+.02*pull,look=dict(**glances(eye,h+pi+inner*(.42+.1*np.sin(.9*t)),.95+0*t,*others(t)),weight=.85))
@cache
def johan_bring():
    """He has the heavy side, shouts that they have him, and looks over his shoulder for the shore."""
    return bringing('johan','drag',lambda t:[(gate(.4,.9,1.9,2.4,t),(.2,4.6,1.6)),(.9*(gate(4.7,5.2,5.6,6.2,t)+gate(9.1,9.6,10.0,10.6,t)),(pi-1.5,.12))],1.14,.56,least=.15,drop=.17)
@cache
def sara_bring():
    """She has his other arm. Her eyes go to his face and to Elin, who has stopped."""
    return bringing('sara','drag',lambda t:[(gate(7.8,8.3,9.6,10.2,t),(-2.0,3.8,.9)),(.8*gate(2.3,3.1,3.5,4.4,t),(pi+1.25,.25))],1.10,.51,least=.15,drop=.13,mirror=True,stride=1.08)

# ---------------------------------------------------------------- on the sand

def skull():return together.head(0,together.lying())
LAKESIDE=way(together.HEAD+pi/2)                # from him to Johan, and later to the first of the crew
def presses(who,back_,spread,look):
    """Kneeling beside him with straight arms and locked hands. The hips do the work, eight times in the loop."""
    me=Actor(who);t=np.arange(together.LOOP)/RATE;n=len(t);b=together.breastbone()[:2];up=way(together.HEAD)[:2];L=LAKESIDE[:2];face=float(heading(-L));p=together.heel(t);z=np.r_[0,0,1.]
    a=me.still(n).place(b+L*(back_+.12),face)
    # Weariness: he sways a little from press to press, and the breath goes in twice.
    a.turn('chest+',tip(.02*np.sin(2*pi*t/t[-1])));a.breathe(t,.015,2*RATE/n)
    hands=[dict(side=s,weight=1,at=p+z*(.02*(s>0)),touch='heel',finger=f_(-L*.9+up*s*.35)-z*.05,palm=-z,elbow=[1,.1,.1],curl=.15+.35*(s>0),reach=.998,straight=True,smooth=0) for s in(-1,1)]
    # One knee at the shoulder and one at the waist, with the arm that lies there between them.
    knees={s:b+L*back_+up*spread[s>0] for s in(-1,1)}
    return a.settle(stage(),kneel=dict(weight=1,at=knees,back=.02,toes='flat' if who=='medic' else 'tuck'),hands=hands,hips=.75,look=look(t),wrap=True)
@cache
def johan_press():
    """A hundred and ten a minute. He looks at his hands, and once at the face."""
    return presses('johan',.34,(-.37,.15),lambda t:dict(at=gaze(t,(0,(*together.breastbone()[:2]-LAKESIDE[:2]*.15,.35)),(2.3,skull()),(3.4,(*together.breastbone()[:2]-LAKESIDE[:2]*.15,.35)),time=.5),weight=.85))
@cache
def medic_near():
    """One of the crew has taken over, in the same rhythm."""
    return presses('medic',.35,(-.38,.14),lambda t:dict(at=(*together.breastbone()[:2]-LAKESIDE[:2]*.2,.35),weight=.85))
@cache
def sara_kneel():
    """At his head, with her back to the pier. Both hands hold his head still. She cannot stop shaking."""
    her=Actor('sara');n,t,_=loop(6);crown=skull()[:2];up=way(together.HEAD)[:2];L=LAKESIDE[:2];out=unit(up*.80+L*.60)
    at=crown+out*.50;face=float(heading(-out));f,l=way(face),way(face+pi/2)
    a=her.still(n).place(at,face);a.over(her.clip('79_73',swinging(t,6,3.6,.9,4)).stand(at,face),.35,legs=0,pelvis=0,right=0,left=0)
    a.bow(.30,hips=.3);a.breathe(t,.028,.5);tremble(a,t,6,.007)
    v=together.lying();ears=sorted((v.at('head',(s*.085,-.01,.07))[0] for s in(-1,1)),key=lambda p:p@l)
    hands=[dict(side=s,weight=1,at=ears[s>0]+Z*.01,touch='palm',finger=f*.8-Z*.5,palm=-s*l*.9-Z*.25,curl=.25,reach=.92) for s in(-1,1)]
    eye=np.r_[at+f[:2]*.12,1.0]*np.ones((n,1));down=np.r_[crown,.5]-eye[0]
    see=glances(eye,np.full(n,face+.05),np.full(n,1.0),(gate(2.2,2.6,3.5,4.0,t),(-2.95,-.75,1.25)))
    return a.settle(stage(),kneel=dict(weight=1,at={s:at+f[:2]*.16+l[:2]*s*.13 for s in(-1,1)},back=.26),hands=hands,look=dict(**see,weight=.85),wrap=True)
@cache
def medic_far():
    """The other of the crew, on his far side, busy with the bag. A look over the shoulder at the presses."""
    me=Actor('medic');n,t,_=loop(8);at=np.array([-3.97,-.30]);bag=np.array([-4.33,-.84]);face=float(towards(bag,at));f,l=way(face)[:2],way(face+pi/2)[:2];ground=float(Bed.height(*bag))
    a=me.still(n).place(at,face);a.over(me.clip('77_08',swinging(t,8,5.9,.8,6)).stand(at,face),.3,legs=0,pelvis=0,right=0,left=0);a.breathe(t,.016,.375)
    turn_=gate(4.0,4.6,5.9,6.7,t);a.turn('chest+',yaw(.45*turn_))
    left=passing(t,(0,(*(bag+l*.10),ground+.17)),(1.5,(*(bag+l*.02+f*.08),ground+.14)),(2.9,(*(bag+l*.14-f*.04),ground+.19)),(4.3,(*(at+f*.44+l*.12),ground+.40)),(6.8,(*(bag+l*.10),ground+.17)),time=.7,arc=(0,0,.08))
    right=passing(t,(0,(*(bag-l*.12),ground+.16)),(.9,(*(bag-l*.16+f*.06),ground+.13)),(2.2,(*(bag-l*.06),ground+.18)),(3.6,(*(bag-l*.10+f*.05),ground+.14)),(4.6,(*(at+f*.42-l*.08),ground+.42)),(7.2,(*(bag-l*.12),ground+.16)),time=.6,arc=(0,0,.09))
    hands=[dict(side=s,weight=1,at=p,touch='grip',curl=.55,elbow=[1,.3,-.4],reach=.95) for s,p in((1,left),(-1,right))]
    see=gaze(t,(0,(*bag,ground)),(4.4,(-3.36,-.80,.5)),(5.2,(-2.95,-.75,1.2)),(6.0,(*(at+f*.36),ground+.4)),(6.8,(*bag,ground)),time=.45)
    return a.settle(stage(),kneel=dict(weight=1,at={s:at+f*.14+l*s*.15 for s in(-1,1)},back=.24,toes='flat'),hands=hands,hips=.5,look=dict(at=see,weight=.85),wrap=True)

# ---------------------------------------------------------------- afterwards

@cache
def sara_shiver():
    """On her feet, with the blanket held together at her chest."""
    her=Actor('sara');n,t,_=loop(8);at=np.array([-6.,.10]);face=1.35
    a=her.clip('79_68',swinging(t,8,5.0,.9,3)).stand(at,face);a.marks=her.stances(at,face,0,.95);tremble(a,t,8,.011);a.breathe(t,.02,.5)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=gaze(t,(0,(-3.4,-.4,.4)),(3.1,(-3.9,1.2,-.6)),(5.4,(-3.0,.2,.7)),(7.5,(-3.4,-.4,.4)),time=.6),weight=.75))
@cache
def sara_answer():
    """I was, and him, and a girl. One hand comes out of the blanket and points."""
    her=Actor('sara');t=clock(3);n=len(t);at=np.array([-6.,.10]);face=1.35;old=sara_shiver()
    a=her.clip('79_68',5.0+.3*np.sin(t)).stand(at,face);a.marks=her.stances(at,face,0,.95);tremble(a,t,8,.011)
    w=gate(.55,1.15,1.95,2.8,t);a.turn('chest+',yaw(-.22*w))
    point_=dict(side=-1,weight=w,frame='chest',at=(.12,-.34,1.20),finger=[.70,-.70,-.02],palm=[-.5,-.35,-.8],curl=.32,touch='palm',reach=None)
    see=gaze(t,(0,(-3.4,-.4,.4)),(.35,(-3.6,-.4,1.0)),(1.0,(-5.2,-1.3,.9)),(1.95,(-3.6,-.4,1.0)),(2.6,(-2.75,1.75,1.4)),time=.3)
    return a.settle(stage(),still=True,hands=[point_],look=dict(at=see,weight=.85),pins=old.pins(0,0)).after(old,.6,0)
@cache
def johan_sit():
    """On the sand with his arms on his knees. There is nothing left in him."""
    him=Actor('johan');n,t,_=loop(8);at=np.array([-5.2,-1.3]);face=1.95
    def sat():
        a=him.clip('82_05',swinging(t,8,2.1,.35,2)).stand(at,face);a.bow(.30,hips=.2);return a.breathe(t,.026,.375) or a
    # The forearms lie across the knees and the hands hang. The knees are where the legs alone put them.
    f,l=way(face),way(face+pi/2);knee=sat().settle(stage(),still=True,sit=dict(weight=1),wrap=True)
    on=[dict(side=s,weight=1,at=knee.at('calf'+SIDE[s])+f*(.15-.02*s)-l*s*.05+Z*(.035+.012*s),touch='wrist',finger=f*.45-l*s*.25-Z*.85,palm=-f*.8-Z*.4-l*s*.3,curl=.35,elbow=[1,.2,-.25],reach=.93,face=0) for s in(-1,1)]
    return sat().settle(stage(),still=True,sit=dict(weight=1),hands=on,look=dict(at=gaze(t,(0,(-4.5,-.9,.42)),(3.6,(-3.3,-.5,.4)),(6.0,(-4.5,-.9,.42)),time=.8),weight=.75,down=.1),wrap=True)

# ---------------------------------------------------------------- the others on the beach

TOWEL=np.array([-2.75,-.55]);CALL=np.array([-2.35,.45])
@cache
def anders_sit():
    """On his towel, propped on one hand and the other arm over his knee, with nothing better to look at than a man in a shirt."""
    him=Actor('anders');n,t,_=loop(12);long=np.arange(n+60)/RATE;face=2.55
    def sat():
        a=him.clip('82_05',2.2+.35*np.sin(2*pi*long/12)).stand(TOWEL,face).looped(n);a.bow(-.20,hips=.35);return a.breathe(t,.016,.25) or a
    f,l=way(face)[:2],way(face+pi/2)[:2];free=sat().settle(stage(),still=True,sit=dict(weight=1),wrap=True)
    # The right hand lies as far behind the shoulder as the arm is long, flat on a beach that slopes.
    ground=lambda q:np.r_[q,float(Bed.height(*q))];S=free.at('upper_r').mean(0);out=unit(-l*.5-f);at=S[:2]
    for _ in range(4):at=S[:2]+out*np.sqrt(max(.0004,(.965*him.arm)**2-(S[2]-ground(at)[2]-.03)**2))
    finger=unit(-l*.6-f*.8);finger,side=(unit(ground(at+.16*q)-ground(at)) for q in(finger,np.array([-finger[1],finger[0]])))
    prop=dict(side=-1,weight=1,at=ground(at)+Z*.012,touch='heel',finger=finger,palm=-np.cross(finger,side),curl=.08,reach=None)
    over=dict(side=1,weight=1,at=free.at('calf_l')+f_(f*.12-l*.05)+Z*.05,touch='wrist',finger=f_(f*.5-l*.25)-Z*.8,palm=f_(-f*.8-l*.3)-Z*.4,curl=.35,elbow=[1,.2,-.25],reach=.95,face=0)
    return sat().settle(stage(),still=True,wrap=True,sit=dict(weight=1),hands=[prop,over],
        look=dict(at=gaze(t,(0,(-2.0,4.2,1.)),(4.1,(-2.6,2.4,1.1)),(6.8,(.4,8.8,1.6)),(9.3,(-2.0,4.2,1.)),time=.7),weight=.85))
@cache
def anders_rise():
    """Over onto his hands and knees, up on one stiff leg, and down to the edge of the lake."""
    him=Actor('anders');t=clock(7.5);seat,goal=anders_sit(),anders_call();at=seat.spot(0);face=seat.face(0)
    one=him.floor('111_06',curve(t,(0,5),(2.0,8.3),(7.5,8.7)),at,face,60);two=him.floor('140_01',curve(t,(0,2.5),(1.6,2.6),(4.9,5.4),(7.5,6.3)),at,face,60,stood=(4.6,6))
    a=one.over(two,ease(1.7,2.5,t));k=round(4.75*RATE);here=a.root[k,:2].copy();h=float(a.face[k]);last=near(goal.face(0),h)
    way_=Route(here,here+(CALL-here)*.5+way(h)[:2]*.05,CALL);b=him.go(t,way_,4.65,6.9,'heavy',ramp=.4,after=him.waiting(t,CALL,last,3.6,frame=len(t)-1))
    a.over(b,ease(4.55,5.05,t));a.breathe(t,.018,.45)
    out=a.settle(stage(),look=dict(at=gaze(t,(0,(-2.0,4.2,1.)),(3.9,(-3.6,4.0,.6)),(5.0,AT_SPOT),time=.4),weight=.85*ease(0,.3,t)*(1-gate(.8,1.4,3.0,3.8,t))),pins=goal.pins(0,len(t)-1))
    return out.after(seat,1.4,0).into(goal,.7).clear()
@cache
def anders_call():
    """At the edge of the lake, arms hanging. Now and then a hand goes over his mouth."""
    him=Actor('anders');n,t,_=loop(10);face=2.85
    a=him.clip('137_28',swinging(t,10,27.6,1.3,5)).stand(CALL,face,.7);a.marks=him.stances(CALL,face,0,1.15);a.breathe(t,.02,.4)
    w=gate(3.6,4.4,6.6,7.6,t);a.turn('neck',nod(.10*w))
    mouth=dict(side=-1,weight=.97*w,frame='head',at=np.c_[.005+.012*np.sin(2*pi*t/2.5),np.full(n,-.135),1.415+.012*np.sin(2*pi*t/1.25)],touch='palm',finger=[-.45,.1,.85],palm=[0,1,.1],curl=.35,elbow=[.5,-.3,-1],reach=None)
    return a.settle(stage(),still=True,wrap=True,hands=[mouth],look=dict(at=gaze(t,(0,(-3.2,4.4,.5)),(2.4,AT_SPOT),(5.0,(.3,2.2,1.9)),(6.9,(-1.0,5.9,.6)),(9.3,(-3.2,4.4,.5)),time=.4),weight=.85))
@cache
def anders_stand():
    """Higher up, out of the way. His hands come up and go down again with nothing to do."""
    him=Actor('anders');n,t,_=loop(10);at=np.array([-4.6,-2.6]);face=2.55
    a=him.clip('80_45',swinging(t,10,.75,.40,7)).stand(at,face,.7);a.marks=him.stances(at,face,0,1.15);a.bow(.05,hips=.1);a.breathe(t,.018,.3)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=gaze(t,(0,(-3.2,-.4,.4)),(3.8,(-2.2,3.6,.5)),(6.0,(-3.2,-.4,.4)),(8.0,(-4.2,-1.4,.4)),(9.6,(-3.2,-.4,.4)),time=.6),weight=.85))
BIKES=np.array([1.15,-7.90])
@cache
def nour_bikes():
    """In front of the bicycles, arms drawn in, stretching to see what goes on at the pier."""
    me=Actor('nour');n,t,long=loop(10);face=3.05
    a=me.clip('79_73',swinging(t,10,2.4,.9,9)).stand(BIKES,face,.7);a.marks=me.stances(BIKES,face,0,1.);a.breathe(t,.016,.3)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=gaze(t,(0,(-.6,5.,1.)),(3.2,(-2.4,.4,1.2)),(5.4,(.2,1.,1.9)),(8.8,(-.6,5.,1.)),time=.4),weight=.85))
@cache
def nour_run():
    """Two quick nods, round on the heel, past the bicycles and up the road."""
    me=Actor('nour');t=clock(6);old=nour_bikes();first=3.05
    way_=Route(BIKES,(-.35,-7.72),(-1.55,-8.55),(-1.95,-10.3),(-1.55,-12.4),(-.55,-14.6),(.75,-16.6),(1.95,-18.5));go=float(way_.way[0])
    turn_=me.turning(t,BIKES,first,near(go,first+.5),.5,1.9)
    pace=((1.0,0),(1.6,2.2),(2.4,2.95),(6.,3.0));a=me.go(t,way_,1.0,9.,'run',before=turn_,keys=pace,ramp=.5)
    nod_=.22*gate(.05,.18,.22,.36,t)+.17*gate(.38,.5,.54,.7,t)
    out=a.settle(stage(),pins=old.pins(0,0),look=dict(at=mix(np.tile([.1,-.6,2.],(len(t),1)),np.c_[way_.at(np.minimum(way_.length,3+travel(t,way_.length,*pace)))[0],2.3+0*t],ease(.75,1.2,t)[:,None]),weight=.9*(1-ease(1.6,2.4,t)*.5),down=nod_))
    return out.after(old,.5,0)
@cache
def vera_beach():
    """Earlier, at ease where the grass begins, with the sun on her face."""
    her=Actor('vera');n,t,_=loop(10);at=np.array([-11.,.10]);face=3.3
    a=her.clip('137_28',swinging(t,10,27.6,1.1,17)).stand(at,face,.7);a.marks=her.stances(at,face,0,1.05);a.breathe(t,.013,.3)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=gaze(t,(0,(-13,16,.6)),(3.6,(-4.9,3.6,.9)),(6.0,(-10,18,1.)),(9.0,(-13,16,.6)),time=.7),weight=.75))
@cache
def vera_watch():
    """On the grass, one arm across her and her fingers at her mouth."""
    her=Actor('vera');n,t,_=loop(10);at=np.array([-7.2,-1.6]);face=2.2
    a=her.clip('80_45',swinging(t,10,4.4,1.3,11)).stand(at,face,.7);a.marks=her.stances(at,face,0,1.05);a.breathe(t,.014,.3)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=gaze(t,(0,(-2.4,3.2,.6)),(3.7,(-3.4,-.3,.6)),(6.2,(-1.6,5.4,.6)),(9.0,(-2.4,3.2,.6)),time=.5),weight=.8))

ACTS={'sara.stand':(True,sara_stand),'sara.turn':(False,sara_turn),'sara.look':(True,sara_look),'sara.alarm':(False,sara_alarm),'sara.search':(True,sara_search),'sara.cross':(False,sara_cross),'sara.reach':(True,sara_reach),
      'sara.bring':(False,sara_bring),'sara.kneel':(True,sara_kneel),'sara.shiver':(True,sara_shiver),'sara.answer':(False,sara_answer),
      'johan.beach':(True,johan_beach),'johan.stand':(True,johan_stand),'johan.run':(False,johan_run),'johan.reach':(True,johan_reach),'johan.bring':(False,johan_bring),'johan.press':(True,johan_press),'johan.sit':(True,johan_sit),
      'anders.sit':(True,anders_sit),'anders.rise':(False,anders_rise),'anders.call':(True,anders_call),'anders.stand':(True,anders_stand),
      'nour.bikes':(True,nour_bikes),'nour.run':(False,nour_run),'medic.near':(True,medic_near),'medic.far':(True,medic_far),'vera.beach':(True,vera_beach),'vera.watch':(True,vera_watch)}
