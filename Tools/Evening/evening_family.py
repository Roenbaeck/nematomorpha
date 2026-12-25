"""Elin and Sara in scene 3: on the wall, on the way home, and the watch that will not close.

They are recorded movement, made with Tools/Cast/acting.py and listed in ACTS for acts.py in
Tools/Shallows. Places and times are in README.md beside this file.

    python3 evening_family.py       writes feet.json, the steps of elin.road for sound.py, and prints her way
"""
import sys;sys.dont_write_bytecode=True
from functools import cache
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'Shallows'),str(here.parent/'Cast')]
from acting import *

def yard(x,y):
    """The axes of the kiosk's yard, as in README.md."""
    return np.array([-9.2+.2079*x+.9781*y,-4.5-.9781*x+.2079*y])
def loop(seconds):
    """The instants of a loop, and the same with enough more to fold its end over its start."""
    n=round(seconds*RATE);return n,np.arange(n)/RATE,clock(seconds*1.25)
def gaze(t,eye,*keys,time=.55):
    """Eyes at `eye` rest on one thing after another: pairs of time of arrival and place, and a time of
    its own for a slow turn as a third. In between they go round, never through the head."""
    eye=np.asarray(eye,float);d=[np.asarray(k[1],float)-eye for k in keys];h=[float(heading(x)) for x in d];lift=[math.atan2(x[2],math.hypot(x[0],x[1])) for x in d];a=np.full(len(t),h[0]);b=np.full(len(t),lift[0]);at,low=h[0],lift[0]
    for k,x,y in zip(keys[1:],h[1:],lift[1:]):
        w=ease(k[0]-(k[2] if len(k)>2 else time),k[0],t);to=near(x,at);a=a+w*(to-at);b=b+w*(y-low);at,low=to,y
    return eye+2.*(way(a)*np.cos(b)[:,None]+Z*np.sin(b)[:,None])
def restless(t,period,seed,rates=(2,3,5),even_=1.):
    """An uneven swinging between about -1 and 1 that repeats after `period`."""
    r=np.random.default_rng(seed);a=np.array([k**-even_ for k in rates]);a/=a.sum()
    return sum(x*np.sin(2*pi*(k*t/period+p)) for k,x,p in zip(rates,a,r.uniform(0,1,len(rates))))
def swinging(t,period,middle,size,seed):
    """Times in a recording for a loop: to and fro around a posture that is worth keeping."""
    return middle+size*restless(t,period,seed,(1,2,3),1.6)

# ---------------------------------------------------------------- Elin on the wall

SEAT=yard(-3.44,-.40);FACE=pi+.21;TOP=1.06     # the middle of the slab under her, where she faces, and how high it is
F,L=way(FACE),way(FACE+pi/2)                    # ahead of her, and to her left
def spot(ahead,left,up):
    """A point counted from the seat, `up` from the top of the wall."""
    return np.r_[SEAT,TOP]+np.multiply.outer(np.asarray(ahead,float),F)+np.multiply.outer(np.asarray(left,float),L)+np.multiply.outer(np.asarray(up,float),Z)
def aim(ahead,left,up):
    """A direction in the same axes."""
    return np.multiply.outer(np.asarray(ahead,float),F)+np.multiply.outer(np.asarray(left,float),L)+np.multiply.outer(np.asarray(up,float),Z)
def granite(x,y,f=None):
    """The beach in front, and the slab she sits on."""
    x,y=np.asarray(x,float),np.asarray(y,float);d=(x-SEAT[0])*F[0]+(y-SEAT[1])*F[1]
    return np.where(np.abs(d)<.26,TOP,Bed.height(x,y))

HIP=.110                                        # how high the hips are above the granite
def seated(u,t,period,upright=0.,swing=1.):
    """Sitting on the edge with her legs hanging. The back and the head are those of 22_03 at the
    times `u`, straightened by `upright`. Returns the Take and the goals for her feet."""
    her=Actor('elin');n=len(t);a=her.clip('22_03',u);a.place(np.tile(SEAT+F[:2]*.045,(n,1)),FACE+.5*(a.face-a.face.mean()))
    a.bow(-np.asarray(upright,float)+0*t,hips=.25);a.free[:]=1;feet=[]
    for s in(-1,1):
        a.hold[s][:]=False
        # The shins hang from the edge and swing a little, each in its own time.
        p=2*pi*t/period;q=.06-.05*s+swing*(.035*np.sin(2*p+1.3*s)+.02*np.sin(3*p+2.1*s))
        hip=np.r_[SEAT+F[:2]*.045,TOP+HIP]+L*s*.094;knee=hip+aim(.372,.075*s+.012*np.sin(p+s),-.035)*(her.thigh/np.linalg.norm([.372,.075,.035]))
        shin=unit(aim(-np.sin(q),.03*s-.035*(s>0),-np.cos(q)));ankle=knee+shin*her.shin*.998
        toes=unit(aim(.80,.16*s,-.52+.10*np.sin(2*p+1.3*s-.6)));sole=axes(toes,-shin+aim(.3,0,0))@axes(np.array([0,-1.,0]),np.array([0,0,1.])).T
        feet.append(dict(side=s,at=ankle,sole=sole,part='ankle',knee=aim(.6,.10*s,.8)))
    return a,feet
def settled(a,feet,**k):
    return a.settle(granite,feet=feet,height=(TOP+HIP,1.),**k)

THUMB=np.array([.088,.040,-.056])               # the pad of her thumb from the wrist: along the hand, out of the palm, across
def open_hand(t,period,shut=0.):
    """Goals for her right hand, open in her lap with the back of it on her thigh."""
    p=2*pi*np.asarray(t,float)/period
    return dict(side=-1,weight=1.,at=spot(.335+.004*np.sin(p+1),-.046+0*p,.195+.003*np.sin(2*p)),finger=aim(.80,.52+.05*np.sin(p),-.10+.03*np.sin(2*p+1)),
        palm=aim(-.30+.05*np.sin(p+2),.12+0*p,.94+0*p),touch='palm',curl=.10+.05*np.sin(p-.6)+shut,reach=None,elbow=[.55,.35,-.75])
def thumb(right,along,across,lift=0.,roll=0.):
    """Goals for the left hand, which holds the edge of the right one with its thumb in the palm.
    `along` and `across` are where the pad of the thumb is, counted from the middle of the palm."""
    ahead=unit(right['finger']);up=unit(right['palm']-dot(right['palm'],ahead)[:,None]*ahead);side=np.cross(up,ahead)       # towards her little finger
    pad=right['at']+ahead*np.asarray(along)[...,None]+side*np.asarray(across)[...,None]+up*(.004+np.asarray(lift))[...,None]
    finger=unit(ahead*.80-side*.42-up*.10);palm=-side*.86+up*(.36+np.asarray(roll))[...,None];J=Actor('elin').J
    h=axes(finger,palm)@axes(J['ahead_l'],J['palm_l']).T;away=J['ahead_l']*THUMB[0]+J['palm_l']*THUMB[1]+unit(J['across_l'])*THUMB[2]
    return dict(side=1,weight=1.,at=pad-mul(h,away),finger=finger,palm=palm,touch='wrist',curl=.42,reach=None,elbow=[.7,.35,-.6])
def rubbing(t,period,rub,looks,strokes):
    """Both hands. `rub` is how much the thumb moves, 0 to 1, `looks` how much it leaves the palm
    free, and `strokes` the number of times it goes to and fro in the loop."""
    turns=np.cumsum(rub*(1+.25*np.sin(4*pi*t/period)))/RATE;turns*=strokes/turns[-1];s=np.sin(2*pi*turns)*rub
    right=open_hand(t,period,.06*rub-.06*looks);left=thumb(right,.004+.024*s-.012*looks,.010+.010*np.cos(2*pi*turns)*rub+.034*looks,.014*looks,.10*s-.10*looks);left['curl']=.42-.10*looks
    return [right,left]
PALM=spot(.36,-.02,.20);EYE=spot(.10,0.,.64)   # what she looks at, and from where

@cache
def sit():
    """A little hunched, with one hand open in her lap. The other thumb rubs it, stops, and she looks."""
    n,t,_=loop(12);a,feet=seated(swinging(t,12,3.0,1.1,5),t,12,.27);a.breathe(t,.020,.25);looks=gate(4.7,5.6,7.6,8.6,t);a.bow(.07*looks,hips=.15)
    return settled(a,feet,wrap=True,still=True,hands=rubbing(t,12,1-gate(4.4,5.0,8.0,8.8,t),looks,9),look=dict(at=PALM,weight=.9,live=.5,tilt=.06*looks,down=-.22+.10*looks,smooth=4))

BEFORE=np.array([-9.75,.35,1.88]);BESIDE=np.r_[yard(-3.44,-1.08),1.82];HANDS=np.array([-10.75,-.95,1.45])    # the player's eyes before her and beside her, and hands
def turning_to(a,w,angle):
    """The body follows the eyes from the hips up, each part a little later than the head."""
    w=np.asarray(w,float);late=lambda k:soft(w,k)
    a.turn('pelvis',yaw(.10*angle*late(7)));a.turn('spine',yaw(.45*angle*late(5)));a.turn('chest+',yaw(angle*late(3)));return a
def up():
    """Somebody has come and stands before her. The thumb stops. She looks at the feet, and then up. She
    asks at 2.2 s and hears the answer from 4.2 to 7.7 s: her eyes stay on the player's until the last
    words, sink to the sand and come back. The player sits down any time after that."""
    t=clock(12);first=sit();then=restless(t-3,9,61,(1,2,3),1.3)*ease(2.,5.,t)
    a,feet=seated(swinging(np.minimum(t,1.5)*.8,12,3.0,1.1,5)+.5*ease(.6,3.,t)+.55*then,t,12,.27)
    # A breath stops while she waits for the answer, and goes out of her when she has it.
    a.breathe(t,.024*(1-.6*gate(3.6,4.2,5.2,6.4,t)),.25);sinks=ease(5.9,7.6,t);rise=ease(.75,1.9,t)
    a.bow(-.17*rise+.03*gate(.3,.7,.9,1.3,t)-.035*gate(3.3,4.2,5.2,6.2,t)+.075*sinks-.03*ease(8.4,9.8,t),hips=.25)
    turning_to(a,ease(.75,1.7,t)-.30*gate(6.3,7.2,8.1,9.0,t),-.24)
    # Her weight goes over to one side of the wall and back a little.
    k=ease(5.0,6.8,t)-.6*ease(9.2,10.8,t);a.turn('pelvis',about(F,.035*k));a.turn('chest+',about(F,-.030*soft(k,4)))
    # What she was rubbing she now covers.
    s=np.sin(2*pi*.85*t)*(1-ease(.45,.75,t))+.22*np.sin(2*pi*.55*(t-7.4))*gate(7.2,7.9,9.6,10.6,t);right=open_hand(t,12,.06+.24*ease(.7,1.6,t)+.07*sinks);left=thumb(right,.004+.024*s,.020-.012*ease(.4,.8,t),0*t,.10*s)
    # From one of the player's eyes to the other, down to the sand at their feet, up, and to the lake.
    one,two=BEFORE+[.035,.01,-.01],BEFORE+[-.04,-.01,.0]
    eyes=gaze(t,EYE,(0,PALM),(.95,(-9.85,.10,.55)),(1.75,BEFORE),(3.0,two,.22),(4.55,one,.22),(5.75,two+[0,0,-.03],.25),(7.05,(-9.45,.75,.12),.95),(8.75,BEFORE,.9),(10.1,two,.25),(11.6,(-6.0,9.,0.),.9),time=.6)
    return settled(a,feet,hands=[right,left],look=dict(at=eyes,weight=.92,live=.6,down=-.22*(1-ease(.4,1.2,t))+.03*gate(4.3,4.5,4.6,5.0,t),tilt=.05*rise-.06*gate(6.2,7.2,8.2,9.2,t),smooth=3)).after(first,.6,0)
@cache
def beside():
    """She looks out over the lake, at the pier, and now and then at whoever sits beside her."""
    n,t,_=loop(10);t=(t+4.)%10                 # begins with the lake, close to the end of `up`
    a,feet=seated(swinging(t,10,5.4,.45,8),t,10,.02);a.breathe(t,.022,.3)
    you=np.maximum(gate(-.6,.1,1.5,2.2,t),np.maximum(gate(6.0,6.6,7.9,8.6,t),gate(9.4,10.1,11.5,12.2,t)));turning_to(a,you,.42);turning_to(a,gate(2.6,3.3,5.2,6.0,t),-.22)
    rub=gate(2.8,3.2,5.3,5.9,t)
    eyes=gaze(t,EYE,(0,BESIDE),(2.1,(-13.,13.,.8)),(3.3,(-1.2,6.6,.3)),(5.4,(-6.0,9.,0.)),(6.5,BESIDE),(8.4,(-10.2,1.6,.1)),(9.98,BESIDE),time=.65)
    return settled(a,feet,wrap=True,still=True,hands=rubbing(t,10,.02+.98*rub,0*t,3),look=dict(at=eyes,weight=.92,live=.6,tilt=.05*np.sin(2*pi*t/10+1),smooth=3))

def folded(t,period,shut=.30):
    """Both hands in her lap, the left one laid in the open right one."""
    right=open_hand(t,period,shut-.10);right['at']=right['at']+aim(-.045,.045,-.004);up=unit(right['palm']);ahead=unit(right['finger']);p=2*pi*np.asarray(t,float)/period
    left=dict(side=1,weight=1.,at=right['at']+up*.012+ahead*(.012+.006*np.sin(2*p))[:,None],finger=aim(.55,-.80,-.12+.03*np.sin(p)),palm=-up+aim(.0,-.25,0),touch='palm',curl=.34+.05*np.sin(p+1),reach=None,elbow=[.75,.35,-.6])
    return [right,left]
TO_YOU=.46                                      # how far her chest turns to whoever sits beside her
@cache
def wait():
    """Turned to the one beside her, watching what is done with the sleeves."""
    n,t,_=loop(8);a,feet=seated(swinging(t,8,5.35,.40,14),t,8,.06,.7);a.breathe(t,.020,.25);turning_to(a,1+.05*np.sin(2*pi*t/8),TO_YOU)
    eyes=gaze(t,EYE,(0,HANDS),(3.0,HANDS+[-.03,.02,-.06]),(4.7,BESIDE),(6.3,HANDS),time=.6)
    return settled(a,feet,wrap=True,still=True,hands=folded(t,8),look=dict(at=eyes,weight=.92,live=.5,tilt=.07+.03*np.sin(2*pi*t/8),smooth=4))

CLOTH=np.array([-10.60,-.70,1.45])              # the sweatshirt that the player holds up by its shoulders
def pull():
    """She reaches out with both arms and takes the sweatshirt by the side that is next to her. It grows
    dark while she has just got hold of it, and it goes on unseen. The cloth hides whatever is behind it,
    so the left hand takes its edge, where the player sees it, and only the right one goes further in."""
    t=clock(2);n=len(t);first=wait();a,feet=seated(5.35+.5*ease(.1,1.6,t),t,8,.06,.7);a.breathe(t,.018,.25);out=ease(.05,.85,t)
    turning_to(a,1-.35*out,TO_YOU);a.bow(.02*out-.05*ease(1.1,1.9,t),hips=.35)
    comes=ease(1.05,1.9,t)[:,None];hands=[]
    for s,place,finger,palm,late in((1,(.375,.085,.375),(.80,.50,.12),(.42,-.80,-.25),0.),(-1,(.545,-.005,.335),(.95,.16,.10),(.05,.80,-.45),.10)):
        q=t-late;at=spot(*place)+aim(-.055,-.02,-.02)*comes
        hands.append(dict(side=s,weight=ease(.02,.78,q),at=at,finger=aim(*finger),palm=aim(*palm),touch='grip',curl=.10+.70*ease(.74,.95,q),reach=None if s>0 else .985,face=0,elbow=[.7,.1,-.75],steer=.6))
    rest=[dict(g,weight=1-ease(.10*(g['side']<0),.42+.10*(g['side']<0),t)) for g in folded(t,8)]
    eyes=mix(np.tile(HANDS,(n,1)),CLOTH+[.08,-.06,.02],ease(0,.5,t)[:,None])
    return settled(a,feet,hands=rest+hands,look=dict(at=eyes,weight=.92,live=.5,tilt=.07,smooth=3)).after(first,.4,0)

ONE=np.array([-9.55,.30,1.70]);TWO=np.array([-10.75,.70,1.86])      # the eyes of those who stand before her
def sleeved(t,period,rub=0.):
    """Goals for both fists in the cuffs, one forearm across the other, close to the body. The part
    `cuffs` is built round this pose. `rub` moves one over the other."""
    p=2*pi*np.asarray(t,float)/period;low=spot(.280+.006*np.sin(p),.0+0*p,.200+.004*np.sin(2*p+1));rub=rub+0*p
    return [dict(side=-1,weight=1.,at=low+aim(.0,-.010,.0)+aim(.0,.012*rub,.0),finger=aim(.42,.88+0*p,.05),palm=aim(-.55,.20+0*p,-.70),touch='palm',curl=.86,reach=None,elbow=[.75,.35,-.6]),
        dict(side=1,weight=1.,at=low+aim(.045,.020,.052)+aim(.0,-.018*rub,.004*rub),finger=aim(.42,-.88+0*p,-.05),palm=aim(-.45,-.20+0*p,-.80),touch='palm',curl=.80,reach=None,elbow=[.8,.35,-.55])]
@cache
def warm():
    """In the sweatshirt, with her hands drawn up into its sleeves. She listens to one and then to the other,
    and once, after Maj has told what the man asked, she looks down at the sand."""
    n,t,_=loop(24);p=2*pi*t/12;a,feet=seated(swinging(t,24,5.5,.40,22),t,24,-.02);a.breathe(t,.020,.3);to=1-2*(gate(4.6,5.2,6.4,7.0,t)+gate(14.1,14.8,22.6,23.4,t));turning_to(a,to,-.13)
    nod_=.10*(gate(4.0,4.2,4.25,4.6,t)+.7*gate(13.2,13.4,13.45,13.8,t)+.8*gate(17.0,17.2,17.25,17.6,t))
    eyes=gaze(t,EYE,(0,ONE),(4.9,TWO),(6.8,ONE),(10.2,(-10.15,1.1,.42)),(12.2,ONE),(14.4,TWO),(22.9,ONE),time=.60)
    return settled(a,feet,wrap=True,still=True,hands=sleeved(t,24,gate(2.0,2.4,3.2,3.8,t)*np.sin(2*pi*1.4*t)),look=dict(at=eyes,weight=.9,live=.6,down=nod_,tilt=.05*np.sin(p+2),smooth=3))
def names():
    """The three who went in tell each other their names. She looks at whoever speaks a moment after they
    begin: Johan 1.9, Sara 5.5, herself 6.8, Johan 8.7 to 12.6 s. At 13.4 s elin.type takes over."""
    t=clock(16);down=ease(12.9,13.8,t)
    a,feet=seated(mix(swinging(t,14,5.5,.45,22),4.6+0*t,ease(12.2,13.6,t)),t,16,-.02+.17*down,1-.3*down);a.breathe(t,.020,.3)
    him=gate(2.25,2.95,5.75,6.4,t)+gate(7.05,7.7,12.8,13.4,t)*(1-.45*gate(7.9,8.4,8.95,9.4,t));her=gate(-1,-.5,2.25,2.95,t)+gate(5.75,6.4,7.05,7.7,t);turning_to(a,her-him,-.15)
    # She sits up a little when she says her own name, and goes with his last words.
    a.bow(-.045*gate(6.4,6.8,7.6,8.4,t)+.035*gate(12.25,12.5,12.6,13.0,t),hips=.3)
    a.turn('chest+',about(F,.022*restless(t,16,63,(1,2,3))));eyes=gaze(t,EYE,(0,ONE),(1.1,PALM+[0,.12,.10],.6),(2.75,TWO,.55),(4.35,TWO+[.05,0,-.03],.25),(6.25,ONE,.50),(7.55,TWO,.50),(8.35,(-10.45,.45,.50),.55),(9.35,TWO,.50),(10.9,TWO+[-.05,0,-.02],.25),(11.8,TWO+[.04,0,.0],.25),(13.75,spot(SCREEN[0]+.06,-.01,SCREEN[2]+.02),.85))
    nods=.13*gate(12.3,12.5,12.55,12.9,t)+.05*gate(7.05,7.25,7.3,7.65,t)+.045*gate(10.3,10.5,10.55,10.9,t)
    return settled(a,feet,hands=sleeved(t,16,gate(3.2,3.6,4.3,4.9,t)*np.sin(2*pi*1.2*t)),look=dict(at=eyes,weight=.92,live=.6,down=nods+.33*down,tilt=.045*np.sin(2*pi*t/11+1)*(1-down),smooth=3))

# The phone lies on the flat fingers of her right hand, counted from the wrist (hand_r): its middle .110 along
# ahead_r and .010 along across_r, which is towards the thumb. Its back is .038 out along palm_r and the glass .046.
SCREEN=(.300,-.030,.285)                        # ahead, left and up from the seat, the middle of the palm under it
def phone(t,period):
    """Goals for the right hand, holding a phone to be read."""
    p=2*pi*np.asarray(t,float)/period
    return dict(side=-1,weight=1.,at=spot(SCREEN[0]+.003*np.sin(p+1),SCREEN[1]+0*p,SCREEN[2]+.004*np.sin(2*p)),finger=aim(.78+0*p,.50,.36+.02*np.sin(p)),palm=aim(-.52+0*p,.16,.84),touch='palm',curl=.03,reach=None,elbow=[.45,.25,-.9])
TIP=np.array([.093,.059,-.024])                 # the end of her first finger from the wrist, as it is bent when she types
def tapping(t,right,strokes):
    """Goals for the left hand over the screen. The finger goes from one letter to the next, and dips at each of them."""
    n=len(t);ahead=unit(right['finger']);up=unit(right['palm']-dot(right['palm'],ahead)[:,None]*ahead);side=np.cross(up,ahead)
    r=np.random.default_rng(3);keys=[(k,(r.uniform(-.026,.026),r.uniform(.004,.045))) for k in strokes];keys.append((strokes[0]+8,keys[0][1]));x=curve(t,*[(k-.03,q[0]) for k,q in keys]);y=curve(t,*[(k-.03,q[1]) for k,q in keys])
    dip=np.zeros(n)
    for k in strokes:dip=np.maximum(dip,gate(k-.09,k-.005,k+.03,k+.13,t))
    away=1-np.clip(sum(gate(k-.55,k-.2,k+.25,k+.7,t) for k in strokes),0,1)
    pad=right['at']+ahead*(.018+y)[:,None]+side*(x+.03*away)[:,None]+up*(.036+.016*(1-dip)+.018*away)[:,None]
    finger=unit(side*-.76+ahead*.46-up*.20);palm=-up*.95-side*.20;J=Actor('elin').J
    h=axes(finger,palm)@axes(J['ahead_l'],J['palm_l']).T;off=J['ahead_l']*TIP[0]+J['palm_l']*TIP[1]+unit(J['across_l'])*TIP[2]
    return dict(side=1,weight=1.,at=pad-mul(h,off),finger=finger,palm=palm,touch='wrist',curl=.45+.05*dip,reach=None,elbow=[.8,.3,-.6])
LETTERS=(.35,.62,.86,1.25,1.47,1.95,2.2,2.41,2.9,3.12,4.6,4.85,5.05,5.5,5.72,6.1,6.75,7.0,7.3)
def typing(t):
    a,feet=seated(swinging(t,8,4.6,.8,31),t,8,.17,.7);a.breathe(t,.018,.25);right=phone(t,8);return a,feet,right,tapping(t,right,LETTERS)
@cache
def type_():
    """She types in names and numbers. For a moment she stops and thinks."""
    n,t,_=loop(8);a,feet,right,left=typing(t)
    return settled(a,feet,wrap=True,still=True,hands=[right,left],look=dict(at=spot(SCREEN[0]+.06,-.01,SCREEN[2]+.02),weight=.92,live=.5,down=-.12,tilt=.05*np.sin(2*pi*t/8),smooth=4))
def show():
    """She holds the phone out for a number to be put in, waits, and takes it back."""
    t=clock(4);n=len(t);first=type_();a,feet,right,left=typing(np.minimum(t,.3));out=gate(.25,1.05,2.75,3.6,t);turning_to(a,out,-.36);a.bow(.17*out-.05*gate(1.4,1.9,2.4,2.8,t),hips=.4)
    tap=sum(gate(k-.06,k,k+.03,k+.12,t) for k in TAPS)
    there=spot(.575+0*t,-.445+.004*np.sin(3*t),.425+.006*np.sin(2.2*t)-.005*tap)
    right=dict(right,elbow=mix(np.tile([.45,.25,-.9],(n,1)),np.tile([-.35,.05,-.95],(n,1)),out[:,None]),steer=1.,at=mix(right['at'],there,out[:,None])+Z*(.05*4*out*(1-out)*.5)[:,None],finger=mix(right['finger'],aim(.80+0*t,-.58,-.12),out[:,None]),palm=mix(right['palm'],aim(-.10+0*t,.05,.98),out[:,None]))
    # The other hand sinks into her lap meanwhile.
    rest=gate(.3,1.0,3.15,3.9,t);lap=spot(.285+0*t,.085,.185);left=dict(left,at=mix(left['at'],lap,rest[:,None])+Z*(.03*4*rest*(1-rest))[:,None],finger=mix(left['finger'],aim(.72+0*t,-.62,-.18),rest[:,None]),palm=mix(left['palm'],aim(.05+0*t,-.12,-.99),rest[:,None]))
    see=spot(SCREEN[0]+.06,-.01,SCREEN[2]+.02);eyes=gaze(t,EYE,(0,see),(.95,ONE),(1.75,spot(.60,-.45,.42)),(2.6,ONE),(3.55,see),time=.5)
    return settled(a,feet,hands=[right,left],look=dict(at=eyes,weight=.92,live=.5,down=-.12*(1-out),smooth=3)).after(first,.3,0).into(first,.5)

# ---------------------------------------------------------------- Elin on the road

class Way:
    """The ground along the road, further inland than acting.Bed reaches. The triangles are as large as
    they are drawn there, so it keeps to their very corners. Blender makes the table once, for work/."""
    table=None;X=(-6.,9.);Y=(-36.,-3.)
    @classmethod
    def load(cls):
        kept=root/'work/evening/Road.npz';source=root/'Tools/Opening/shore.py'
        if not kept.exists() or kept.stat().st_mtime<source.stat().st_mtime:
            import shore
            x=shore.lines((-19,14),(-66,66),.27,1.07);y=shore.lines((-9.5,3.2),(-60,9),.27,1.10);x=x[(x>cls.X[0]-1)&(x<cls.X[1]+1)];y=y[(y>cls.Y[0]-3)&(y<cls.Y[1]+1)]
            X,Y=np.meshgrid(x,y);Y=Y+(shore.shore(X)-1.2)*np.exp(-np.maximum(0,-1-Y)/5.);kept.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(kept,x=x,y=Y,z=shore.ground(X,Y))
        cls.table=[np.load(kept)[k].astype(float) for k in 'xyz']
    @classmethod
    def height(cls,x,y):
        if cls.table is None:cls.load()
        X,Y,H=cls.table;x,y=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float));shape=x.shape;x=x.ravel();y=y.ravel()
        j=np.clip(np.searchsorted(X,x)-1,0,len(X)-2);u=(x-X[j])/(X[j+1]-X[j]);i=np.clip(np.searchsorted(Y[:,len(X)//2],y)-1,0,len(Y)-2)
        low=Y[i,j]*(1-u)+Y[i,j+1]*u;high=Y[i+1,j]*(1-u)+Y[i+1,j+1]*u;v=(y-low)/(high-low);a,b,c,d=H[i,j],H[i,j+1],H[i+1,j+1],H[i+1,j]
        return np.where(u>=v,a+(b-a)*u+(c-b)*v,a+(d-a)*v+(c-d)*u).reshape(shape)
def gravel(x,y,f=None):return Way.height(x,y)

ROAD=Route((-1.6,-6.),(-2.1,-9.),(-1.2,-13.),(1.8,-18.),(4.2,-25.),(5,-34.),(4.4,-45.))     # as in shore.py
PACE=.78;HOME=27.                               # metres a second, and seconds. A tired walk, but a walk.
APART,AHEAD=.75,.35                             # Elin from the player: to the left, and in front
END=float(ROAD.s[np.abs(ROAD.xy[:,1]+31.).argmin()])                                          # where the player is when it goes dark
def player_on_road(t):
    """Where the player walks, 0.39 m to the right of the middle of the road, and the way he or she goes.
    A little behind her at first, level with her while they talk, as following() in Evening.swift has it."""
    t=np.asarray(t,float);beside=ease(5.2,9.6,t)*(1-.75*ease(20.,26.5,t));xy,h=ROAD.at(END-PACE*(HOME-t+1.25-2.1*beside));return xy-way(h+pi/2)[...,:2]*.39,h
class Beside:
    """Elin's own line, along the player's and APART from it."""
    def __init__(self,start,length):self.start=start;self.length=length
    def at(self,s):xy,h=ROAD.at(self.start+np.asarray(s,float));return xy+way(h+pi/2)[...,:2]*(APART-.39),h
POCKET=np.array([.084,-.146,.864])              # her left palm in the front pocket, on her body as it is modelled
def pocketed(t,walk):
    """Goals for both hands in the front pocket. They go with the cloth, which follows her belly and a
    little of each thigh, so `walk` is the same walk with the arms anywhere. The pocket is built round
    the hands in the first picture; there they are further out, and then have room in it."""
    J=Actor('elin').J;p=2*pi*np.asarray(t,float);room=.009*(1-ease(.05,.9,t));goals=[]
    for s in(-1,1):
        cloth=dict(pelvis=.40,spine=.38);cloth['thigh'+SIDE[s]]=.22
        at=POCKET*[s,1,1]+np.c_[s*.003*np.sin(p/5.3+s),-room+.001*np.sin(p/3.1+2*s),.004*np.sin(p/4.1+1.7*s)]
        place=sum(w*walk.at(b,at-J[b]) for b,w in cloth.items())
        turned=lambda v:unit(sum(w*mul(walk.turn(b),np.array(v)*[s,1,1]) for b,w in cloth.items()))
        goals.append(dict(side=s,weight=1.,at=place,finger=turned([-.80,-.06,-.56]),palm=turned([-.05,1.,.02]),touch='palm',curl=.30,reach=None,elbow=[.80,.80,-.40]))
    return goals
LOOKS=(9.5,12.,19.)                             # at the ground, at the player, ahead again
@cache
def road():
    """Home. She walks with her hands in the pocket and looks at the road, then at whoever walks
    beside her while she asks, and then ahead again."""
    her=Actor('elin');t=clock(HOME);n=len(t);a_,b_,c_=LOOKS
    # As she asks she falls back by half a step.
    lead=AHEAD+.15-.20*gate(b_-1.6,b_+.8,c_-.6,c_+3.2,t);s=END-PACE*(HOME-t)+lead;start=float(s[0])
    a=her.walk(t,Beside(start,float(s[-1]-start)),s-s[0],'heavy');a.breathe(t,.012,.27);print('   %d steps, %.2f of the recorded length'%(a.steps,a.ratio))
    you,h=player_on_road(t);eye=np.c_[you,Way.height(*you.T)+1.72]
    # While she waits for an answer she looks once at where she sets her feet.
    drops=gate(16.1,16.9,17.3,18.2,t);asks=gate(b_-.55,b_+.45,c_-.2,c_+1.,t)-.55*drops;turning_to(a,asks,-.56);a.bow(-.05+.05*gate(a_-.4,a_+.8,b_-.5,b_+.4,t),hips=.2)
    # Ahead is a point on the road some way off, and the ground a few steps in front of her. The head
    # goes from one to the other by its angles, so that it takes its time over every one of them.
    line=lambda d:np.c_[ROAD.at(s+d)[0]+way(h+pi/2)[:,:2]*.2,Way.height(*(ROAD.at(s+d)[0]).T)]
    down=gate(a_-.7,a_+.5,b_-.7,b_+.4,t)+.9*drops+.45*gate(3.2,3.9,5.0,5.8,t)+.35*gate(22.4,23.1,24.0,24.8,t)
    head=a.root[:,:2];head=np.c_[head,Way.height(*head.T)+1.50]
    def angles(at):
        d=at-head;return heading(d),np.arctan2(-d[:,2],np.linalg.norm(d[:,:2],axis=1))
    (yaw_,pitch),(low,deep),(aside,up_)=angles(line(9.)+Z*1.05),angles(line(1.9)+Z*.05),angles(eye)
    yaw_=yaw_+down*(near(low,yaw_)-yaw_);yaw_=yaw_+asks*(near(aside,yaw_-1.)-yaw_);pitch=pitch+down*(deep-pitch);pitch=pitch+asks*(up_-pitch)
    # The recorded steps throw the head back once in every round, hence so little of it.
    look=dict(yaw=yaw_,pitch=pitch,weight=.90,live=.2,tilt=-.05*asks,smooth=3)
    return a.settle(gravel,hands=pocketed(t,a.settle(gravel,look=look)),look=look)
WAITS=np.array([-2.40,-6.20]);FROM_YARD=np.array([-5.60,-3.60,2.37])      # where she waits, and the player's eyes
@cache
def ready():
    """On the road already, half turned to go, her arms crossed. She looks back at the player."""
    her=Actor('elin');n,t,long=loop(8);face=-1.15;p=2*pi*t/8
    a=her.waiting(long,WAITS,face,2.9,sway=1.,wide=.95).steady(3).looped(n);arms=her.clip('79_68',swinging(t,8,3.2,.7,41)).stand(WAITS,face);a.over(arms,.55,legs=0,pelvis=0,head=.3,right=1,left=1)
    # The weight goes from one leg to the other, and the shoulders against it.
    k=way(face+pi/2)[:2];a.root[:,:2]+=WAITS+way(face)[:2]*.020+k*.012-a.root[:,:2].mean(0);a.root[:,:2]+=np.outer(.022*np.sin(p)+.006*np.sin(2*p+1),k);a.turn('pelvis',about(way(face),.035*np.sin(p)));a.turn('chest+',about(way(face),-.02*np.sin(p-.3)))
    away=gate(4.3,4.9,5.7,6.4,t);a.breathe(t,.018,.25);a.turn('spine',yaw(-.14*(1-away)));a.turn('chest+',yaw(-.30*(1-soft(away,4,True))));a.bow(.05,hips=.2)
    # The right arm lies over the left one: that hand on her sleeve, and the other tucked in under it.
    hands=[dict(side=-1,weight=1.,frame='chest',at=np.c_[-.168+.004*np.sin(p),np.full(n,-.142),1.120+.004*np.sin(2*p)],finger=[-.84,.42,.34],palm=[.36,.92,-.10],touch='palm',curl=.36,reach=None,elbow=[.75,-.15,-.75]),
        dict(side=1,weight=1.,frame='chest',at=np.c_[np.full(n,-.125),np.full(n,-.128),1.045+.004*np.sin(2*p+.5)],finger=[-.95,.28,.02],palm=[.22,.97,.05],touch='palm',curl=.30,reach=None,elbow=[.8,.0,-.7])]
    eye=np.r_[WAITS,float(Bed.height(*WAITS))+1.5];eyes=gaze(t,eye,(0,FROM_YARD),(4.75,(-1.6,-12.,1.6)),(6.35,FROM_YARD),time=.6)
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=eyes,weight=.92,live=.6,tilt=.05+.03*np.sin(p+1),smooth=3))
# ---------------------------------------------------------------- Sara

SARA=np.array([-3.55,-1.45]);YOU=np.array([-2.55,-.95]);STAND_A=np.array([-9.55,.30]);JOHAN=np.array([-10.75,.70,1.80])
SEEN=np.r_[YOU,float(Bed.height(*YOU))+1.75]    # the player's eyes when they stand before her
S_FACE=float(towards(YOU,SARA));SF,SL=way(S_FACE),way(S_FACE+pi/2);FLOOR=float(Bed.height(*SARA))
def by_sara(ahead,left,up):
    """A point counted from the ground under Sara, as `spot` for Elin."""
    return np.r_[SARA,FLOOR]+np.multiply.outer(np.asarray(ahead,float),SF)+np.multiply.outer(np.asarray(left,float),SL)+np.multiply.outer(np.asarray(up,float),Z)
def hers(ahead,left,up):
    return np.multiply.outer(np.asarray(ahead,float),SF)+np.multiply.outer(np.asarray(left,float),SL)+np.multiply.outer(np.asarray(up,float),Z)
def shiver(t,period,seed,size=1.,rate=5.4):
    """A tremble that swells and dies away, for a hand: three small numbers in every frame."""
    k=round(rate*period);w=size*(.55+.45*restless(t,period,seed,(1,2,3)));r=np.random.default_rng(seed).uniform(0,1,3)
    return np.stack([w*np.sin(2*pi*((k+i)*t/period+r[i])) for i in range(3)],1)
def cold(t,period,at,face,middle,size,seed,upright=.14,shake=.008):
    """Standing in the blanket and shivering, from 79_68 around the time `middle`."""
    her=Actor('sara');a=her.clip('79_68',swinging(t,period,middle,size,seed)).stand(at,face,.7);a.marks=her.stances(at,face,0,.95);a.bow(-upright,hips=.2);a.breathe(t,.020,round(.5*period)/period)
    w=.55+.45*restless(t,period,seed,(1,2,3));k=round(5.4*period)
    for i,(part,g) in enumerate(dict(spine=.3,chest=1.,neck=1.1,head=1.3).items()):
        a.rot[part]=about(way(face),g*shake*w*np.sin(2*pi*(k*t/period+.1*i)))@about(way(face+pi/2),.7*g*shake*w*np.sin(2*pi*((k+1)*t/period+.2*i)))@a.rot[part]
    return a
def from_wrist(side,finger,palm,local):
    """How far a point of the hand is from the wrist: along the hand, out of the palm, and towards the thumb."""
    J=Actor('sara').J;tag=SIDE[side];h=axes(finger,palm)@axes(J['ahead'+tag],J['palm'+tag]).T;k=Actor('sara').hand
    return k*mul(h,J['ahead'+tag]*local[0]+J['palm'+tag]*local[1]-side*unit(J['across'+tag])*local[2])
PINCH=(.082,.054,.042)                          # between the thumb and the first finger

@cache
def watch():
    """She cannot get the strap to close. Twice it slips from her fingers, and she looks up."""
    n,t,_=loop(8);a=cold(t,8,SARA,S_FACE,4.4,.6,51);low=gate(6.0,6.6,7.0,7.8,t)
    left=dict(side=1,weight=1.,at=by_sara(.345+.006*np.sin(2*pi*t/8),.070+0*t,1.035-.03*low+.010*np.sin(4*pi*t/8))+.004*shiver(t,8,3),finger=hers(.42+0*t,-.88,.06),palm=hers(-.50+.06*np.sin(2*pi*t/8+1),-.10,.84),touch='wrist',curl=.42+.05*np.sin(2*pi*t/4),reach=None,elbow=[.45,.35,-.9])
    # The strap is on the inside of the wrist. The fingers of the other hand hold it, press, and slip.
    slip=gate(2.45,2.56,2.75,3.6,t)+gate(5.75,5.85,6.2,7.7,t);press=gate(.9,1.5,2.35,2.5,t)+gate(4.1,4.6,5.65,5.8,t);twist=.10*np.sin(2*pi*1.25*t)*press
    finger=hers(.50+0*t,.62+.3*twist,-.52);palm=hers(-.30+twist,-.30-.0*t,-.80)
    pad=left['at']+left['palm']*.034+hers(-.010+.012*np.sin(2*pi*t*.75)*press-.03*slip,-.012-.055*slip,-.004*press+.018*slip)+.0045*shiver(t,8,9)
    pad=pad+hers(.034,.012,-.022)               # the wrists do not turn quite as far as they are asked to
    right=dict(side=-1,weight=1.,at=pad-from_wrist(-1,finger,palm,PINCH),finger=finger,palm=palm,touch='wrist',curl=.62-.20*slip+.06*press,reach=None,elbow=[.7,.30,-.7])
    see=left['at'].mean(0)+Z*.03;eyes=gaze(t,by_sara(.18,0,1.52),(0,see),(6.55,SEEN),(7.85,see),time=.5)
    return a.settle(stage(),still=True,wrap=True,hands=[left,right],look=dict(at=eyes,weight=.88,live=.6,smooth=3,down=-.10))
def closed(t,period,w=.22):
    """Goals for both hands, which draw the blanket together before her chest. They only lead the
    recorded arms part of the way: the wool hangs on the upper arms, and would bulge."""
    p=2*pi*t/period
    return [dict(side=1,weight=w,frame='chest',at=np.c_[.006+.004*np.sin(p),np.full(len(t),-.166),1.185+.006*np.sin(2*p)],touch='palm',curl=.62,reach=None,elbow=[.30,.12,-1.],steer=.85),
        dict(side=-1,weight=w,frame='chest',at=np.c_[.020+.004*np.sin(p+1),np.full(len(t),-.152),1.130+.006*np.sin(2*p+1)],touch='palm',curl=.66,reach=None,elbow=[.30,.12,-1.],steer=.85)]
WRIST=(.470,.030,1.05)                          # held out: ahead of her, to her left, above the ground she stands on
@cache
def hold():
    """She holds the wrist out as still as she can. The other hand keeps the blanket together."""
    n,t,_=loop(6);p=2*pi*t/6;a=cold(t,6,SARA,S_FACE,4.9,.45,52,upright=.10,shake=.006);a.turn('chest+',yaw(TWIST))
    left=dict(side=1,weight=1.,at=by_sara(WRIST[0]+.004*np.sin(p),WRIST[1]+0*t,WRIST[2]+.005*np.sin(p+1))+.0032*shiver(t,6,4),finger=hers(.93+0*t,-.34,.04),palm=hers(-.10+0*t,-.18+.04*np.sin(p),.97),touch='wrist',curl=.36+.04*np.sin(p),reach=None,elbow=[.1,.3,-1.],steer=1.)
    see=left['at'].mean(0);eyes=gaze(t,by_sara(.18,0,1.52),(0,see),(2.5,SEEN),(4.3,see),time=.5)
    return a.settle(stage(),still=True,wrap=True,hands=[left,closed(t,6)[1]],look=dict(at=eyes,weight=.88,live=.6,smooth=3,down=-.08))
TWIST=-.16                                      # her chest against her hips in sara.hold, where `openblanket` was hung. Far from it her shoulder shows through
def clasped(t,period,seed=7,left=1.,right=1.):
    """Goals for both hands: the bare left forearm held against her, and the right hand round its wrist and
    the watch. The arms stay where `openblanket` has them, so the wool hangs as it does in sara.hold."""
    p=2*pi*np.asarray(t,float)/period;q=shiver(t,period,seed)*.0022;at=np.c_[.004+.004*np.sin(p),-.182+.002*np.sin(2*p+1),1.105+.006*np.sin(p+2)]+q
    return [dict(side=1,weight=left,frame='chest',at=at,finger=[-.92,-.14,.36],palm=[-.14,.97,-.12],touch='wrist',curl=.40+.05*np.sin(p+.7),reach=None,elbow=[.45,.25,-1.],steer=.9),
        dict(side=-1,weight=right,frame='chest',at=(at+[.030,.0,-.010])*[-1,1,1],finger=[-.62,.10,.76],palm=[.10,.98,-.05],touch='grip',curl=.66+.06*np.sin(2*p),reach=None,elbow=[.45,.25,-1.],steer=.9)]
@cache
def thank():
    """She holds the arm with the watch against her, and the other hand round it. She speaks, and looks once
    towards the wall."""
    n,t,_=loop(8);a=cold(t,8,SARA,S_FACE,5.0,.55,53,upright=.10);there=gate(3.6,4.2,5.0,5.7,t);a.turn('pelvis',yaw(.06*there));a.turn('spine',yaw(.10*there));a.turn('chest+',yaw(TWIST+.13*soft(there,3,True)))
    nods=.09*gate(1.1,1.3,1.35,1.65,t)+.06*gate(1.75,1.95,2.,2.3,t)+.08*gate(6.6,6.8,6.85,7.2,t);a.bow(.04*gate(.9,1.5,2.2,2.9,t),hips=.2)
    eyes=gaze(t,by_sara(.18,0,1.52),(0,SEEN),(2.9,SEEN),(4.1,spot(.1,0.,.62)),(5.6,SEEN),time=.55)
    return a.settle(stage(),still=True,wrap=True,hands=clasped(t,8),look=dict(at=eyes,weight=.9-.3*there,live=.6,smooth=3,down=nods,tilt=.05*np.sin(2*pi*t/8)))

NEAR=STAND_A+way(float(towards(SEAT,STAND_A)))[:2]*.05     # her place, a little closer, so that the phone is within her reach
S_WALL=float(towards(SEAT,NEAR))-.10                        # facing the wall, turned a little to Johan
SHOWN=18.5;TAPS=(1.55,1.85,2.05,2.35,2.6)                   # when elin.show begins in the stretch `numbers`, and the taps in it
def fingertip(curl):
    """The end of her left first finger, counted from the wrist as the hand is modelled, when the hand is bent by `curl`."""
    J=Actor('sara').J;m=mesh('sara');k=(m['weight']*(m['joint']==B['tips_l'])).sum(1)>.6;p=m['p'][k];q=p-J['hand_l'];side=-q@unit(J['across_l']);k=(side>.014)&(side<.034);far=p[k][(q[k]@unit(J['ahead_l'])).argmax()]
    c=np.asarray(curl,float);f=about(J['across_l'],c*.9);e=f@about(J['across_l'],c*1.25);return J['fingers_l']-J['hand_l']+mul(f,J['tips_l']-J['fingers_l'])+mul(e,far-J['tips_l'])
def typed(t,eye):
    """The goal for her left hand while Elin holds the phone out to her, and where its glass is. The finger
    meets it at every one of the TAPS, wherever elin.show has it by then."""
    J=Actor('elin').J;a=show();i=np.clip(np.round((t-SHOWN)*RATE).astype(int),0,len(a)-1);h=a.turn('hand_r')[i];ahead,across,up=(mul(h,unit(J[k+'_r'])) for k in('ahead','across','palm'))
    glass=a.at('hand_r')[i]+ahead*.110+across*.010+up*.046;q=t-SHOWN;keys=((.8,(.012,.002)),(1.55,(.010,-.012)),(1.85,(-.006,.004)),(2.05,(-.006,-.010)),(2.35,(.010,.013)),(2.6,(.024,.004)),(3.2,(.03,.0)))
    x,y=(curve(np.clip(q+.03,.8,3.2),*[(k,v[c]) for k,v in keys]) for c in(0,1));dip=np.max([gate(k-.10,k-.01,k+.03,k+.13,q) for k in TAPS],0)
    there=glass+ahead*x[:,None]+across*y[:,None]+up*(.013+.020*(1-dip))[:,None];go=unit((glass-eye)*[1,1,0]);curl=.34+.05*dip
    finger=go*.96-Z*(.16+.05*dip)[:,None];palm=-Z*.95-go*.16+np.cross(Z,go)*-.16;J=Actor('sara').J
    return dict(side=1,weight=gate(.62,1.42,2.74,3.55,q),at=there-mul(axes(finger,palm)@axes(J['ahead_l'],J['palm_l']).T,fingertip(curl)),finger=finger,palm=palm,touch='wrist',curl=curl,reach=None,elbow=[.55,.2,-.9]),glass
def names_():
    """Before the wall, still cold, the arm with the watch held against her. She looks at whoever speaks, says
    her own name to Elin at 5.5 s, and at 19.2 s leans over the phone to put her number in."""
    t=clock(26);a=cold(t,13,NEAR,S_WALL,5.0,.6,54,upright=.20,shake=.005);eye=np.r_[NEAR,float(Bed.height(*NEAR))+1.47]+way(S_WALL)*.32;her=spot(.12,0.,.62);lap=spot(SCREEN[0],SCREEN[1],SCREEN[2])
    him=gate(2.05,2.85,4.35,5.1,t)+gate(8.95,9.7,12.55,13.3,t)+gate(23.6,24.4,25.6,26.5,t);a.turn('pelvis',yaw(-.08*him));a.turn('spine',yaw(-.15*soft(him,2)));a.turn('chest+',yaw(TWIST-.22*soft(him,4)))
    # She leans over from the hips, the left shoulder first.
    left,glass=typed(t,eye);busy=gate(18.85,19.75,21.3,22.5,t);a.bow(.12*busy,hips=.6);a.turn('spine',yaw(-.08*busy));a.turn('chest+',yaw(-.10*busy))
    eyes=gaze(t,eye,(0,her),(2.7,JOHAN),(5.05,her),(7.9,spot(.35,.0,.25),.6),(9.55,JOHAN),(13.2,her),(14.7,lap),(15.9,her,.5),(16.9,lap),(24.2,JOHAN),(25.7,her),time=.6);at=mix(eyes,glass,(ease(18.6,19.1,t)*(1-ease(21.5,22.2,t)))[:,None]);at=mix(at,np.tile(her,(len(t),1)),gate(21.5,22.2,23.5,24.1,t)[:,None])
    nods=.08*gate(5.45,5.65,5.7,6.05,t)+.08*gate(7.2,7.4,7.45,7.85,t)+.07*gate(12.0,12.2,12.25,12.6,t)+.07*gate(16.0,16.2,16.25,16.6,t)
    held=clasped(t,13);held[0]['weight']=1-gate(18.95,19.5,21.7,22.7,t);held[1]['weight']=1-gate(19.0,19.7,21.9,22.8,t)
    return a.settle(stage(),still=True,hands=[held[0],left,held[1],dict(closed(t,13)[1],weight=.22*busy)],look=dict(at=at,weight=.9,live=.6,smooth=3,down=nods,tilt=.04*np.sin(2*pi*t/9)))

@cache
def leave():
    """The two siblings have got up and gone. She and Johan look at each other, she looks out over the lake,
    at the wall where they sat, and then after them, towards the road."""
    n,t,_=loop(10);face=float(towards(SEAT,STAND_A))-.42;a=cold(t,10,STAND_A,face,5.0,.6,56,upright=.21,shake=.005);eye=np.r_[STAND_A,float(Bed.height(*STAND_A))+1.47]+way(face)*.30
    # The lake is to the right of her and the road to the left, so all of her turns, from the hips up.
    lake=gate(2.9,4.0,4.6,5.7,t);road_=gate(5.7,7.2,8.6,9.9,t);a.turn('pelvis',yaw(-.10*lake+.20*road_));a.turn('spine',yaw(-.14*soft(lake,3,True)+.36*soft(road_,3,True)));a.turn('chest+',yaw(TWIST-.20*soft(lake,5,True)+.46*soft(road_,5,True)))
    k=way(face+pi/2);a.root[:,:2]+=np.outer(.024*soft(road_-.6*lake,4,True),k[:2]);after_=np.array([-2.4,-6.2,2.2]);him=JOHAN+[0,0,.02]
    eyes=gaze(t,eye,(0,him),(1.9,him+[.03,0,-.05],.3),(3.9,(-18.,8.,.3),.85),(5.9,spot(.1,.1,.35),.95),(7.2,after_,.95),(8.2,after_+[.4,-1.,0],.7),(9.95,him,1.15))
    return a.settle(stage(),still=True,wrap=True,hands=clasped(t,10,11),look=dict(at=eyes,weight=.94,live=.6,smooth=3,down=.06*gate(1.9,2.1,2.15,2.5,t),tilt=.04*np.sin(2*pi*t/10)))

def write_feet():
    """When her feet leave the ground and land, for sound.py, and where the player walks, once a second."""
    a=road();on=[[(q[0]/RATE,(q[0]+q[1])/RATE) for q in side] for side in a.record['plants'].values()];steps=sorted((round(p[1],2),round(q[0],2)) for side in on for p,q in zip(side,side[1:]))
    where=here/'feet.json';kept=json.loads(where.read_text()) if where.exists() else {};kept['elin.road']=steps;where.write_text(json.dumps(kept)+'\n')
    print('lands at '+' '.join('%.2f'%q for _,q in steps));sec=np.arange(0,HOME+.1,3.);xy,h=player_on_road(sec)
    for q,p,g in zip(sec,xy,h):print('%4.0f s  player at (%.2f, %.2f)  heading %.3f  ground %.2f   Elin at (%.2f, %.2f)'%(q,*p,g,float(Way.height(*p)),*a.p[min(len(a)-1,round(q*RATE)),0,:2]))

ACTS={'elin.sit':(True,sit),'elin.up':(False,up),'elin.beside':(True,beside),'elin.wait':(True,wait),'elin.pull':(False,pull),'elin.warm':(True,warm),'elin.names':(False,names),'elin.type':(True,type_),'elin.show':(False,show),'elin.ready':(True,ready),'elin.road':(False,road),
    'sara.watch':(True,watch),'sara.hold':(True,hold),'sara.thank':(True,thank),'sara.names':(False,names_),'sara.leave':(True,leave)}

if __name__=='__main__':write_feet()
