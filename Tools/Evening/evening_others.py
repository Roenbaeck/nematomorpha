"""Everybody else's acts in scene 3: johan, anders, maj, the officer, the two who search, nour and vera.

They are recorded movement, made with Tools/Cast/acting.py and listed in ACTS for Tools/Shallows/acts.py.
Places and times are in README.md, and what somebody holds and where. It follows one hand. `feet` writes when shoes and pole meet something, and where the lamp
points, for the sound and the light:

    blender -b --factory-startup -P Tools/Evening/evening_others.py -- feet
"""
import sys;sys.dont_write_bytecode=True
from functools import cache
from pathlib import Path
import json
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'Shallows'),str(here.parent/'Cast')]
from acting import *
from acts_others import gaze, restless, swinging, tremble, wading, loop, f_

def yard(x,y):return np.array([-9.2+.2079*x+.9781*y,-4.5-.9781*x+.2079*y])
def eyes(xy,height,ground=None):
    """Where somebody's eyes are who stands there."""
    return np.array([*xy,(float(Bed.height(*xy)) if ground is None else ground)+height])
MAJ=yard(.55,1.25);OFFICER=yard(-.55,1.65);ASKED=yard(.10,2.90)          # at the hatch
STAND_A=np.array([-9.55,.30]);STAND_B=np.array([-10.75,.70])            # on the sand before the wall
ELIN=np.array([-10.27,-1.05,1.68]);PLAYER=np.array([-10.97,-1.36,1.82]) # their eyes on the wall
CHAIRS=yard(-.2,1.35);HOMEWARD=np.array([-5.6,-3.6]);WAITS=np.array([-2.4,-6.2])
PIER=np.array([-.6,6.4,.5])
PHONE=np.array([-10.34,-.91,1.35]);OFFERED=np.array([-9.98,-.57,1.48])     # Elin's phone in elin.type, and held out in elin.show

# ---------------------------------------------------------------- what a hand holds

def grip(who,side=-1):
    """The middle of a closed fist, from the hand joint in the pose of the rig."""
    A=Actor(who);s=SIDE[side];return (A.J['ahead'+s]*.078+A.J['palm'+s]*.034)*A.hand
def thumb(who,side=-1):
    """Along a stick in the fist, out on the side of the thumb."""
    A=Actor(who);s=SIDE[side];return unit(np.cross(A.J['ahead'+s],A.J['palm'+s])*-side)
POLE=dict(tip=1.40,butt=1.10,radius=.0135,tilt=.7)     # metres from the right fist, and how far the pole leans from the thumb to the fingers
LAMP=dict(tilt=.5)
def page(A):
    """The notebook lies in the left palm: its middle, the way up the page and out of the page."""
    return (A.J['ahead_l']*.095+A.J['palm_l']*.030)*A.hand,A.J['ahead_l'],A.J['palm_l']
def nib(A):
    """The point of the pen, below the tips of thumb and first finger of the right hand."""
    return (A.J['ahead_r']*.118+A.J['palm_r']*.088+A.J['across_r']*.030)*A.hand

def by_chest(A,x,y,z):
    """A place in metres from somebody's own chest joint, as settle wants it: x out to the hand's own side."""
    mine,hers,k=A.own['chest'];p=[np.asarray(v,float) for v in(x,y,z)];n=max(q.size for q in p)
    return hers+np.stack([np.broadcast_to(q,(n,)) for q in p],-1)/k
def along(t,*keys):
    """A row of three numbers that goes from key to key: (time, (x, y, z))."""
    return np.stack([curve(t,*[(k,v[i]) for k,v in keys]) for i in range(3)],-1)
HIPS=.065                                       # where the hips stand, ahead of the ankles
def standing(who,t,at,face,clip,times,start=3.,wide=1.,sway=.7,still=.45,like=None):
    """On the spot: the weight of a long wait, under the performance of a recording. `like` is an
    act on whose footprints this one stands."""
    n=len(t);a=who.waiting(np.arange(n+45)/RATE,at,face,start,wide=wide).looped(n);a.over(who.clip(clip,times).stand(at,face,sway),1-still,legs=.55,pelvis=.55)
    # The weight stays over the feet: hips a little before the ankles, whoever was recorded.
    if like is not None:
        for s in(-1,1):
            xy,h=like.record['plants'][s][0][2:4];a.foot[s][:,:2]=xy;a.sole[s]=np.tile(yaw(h),(n,1,1));a.hold[s][:]=True
    f=way(face)[:2];q=a.settle(stage(),still=True);feet=.5*(q.at('foot_l')+q.at('foot_r'))[:,:2]
    a.root[:,:2]-=f*(np.mean((q.at('pelvis')[:,:2]-feet)@f)-HIPS);return a

def paced(who,name,a,b,way_,side=-1,**k):
    """The times in a recording from a to b at which a hand has come so far on its way, `way_` from 0 to 1.
    Somebody who was in a hurry there takes his time here."""
    u=np.linspace(a,b,60);q=who.clip(name,u,**k).stand([0,0],0).settle(flat,still=True);p=back(q.turn('chest'),q.at('hand'+SIDE[side])-q.at('chest'))
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1)+.002)];return np.interp(way_*s[-1],s,u)

# ---------------------------------------------------------------- the bench

BENCH=np.array([-3.7,-2.35]);TURNED=.06;LAKEWARDS=pi+TURNED
SEAT=float(Bed.height(*BENCH))+.468
def on_bench(u,v):
    """From the bench's own axes, u along it as x grows and v out from its back."""
    return BENCH+np.array([u*np.cos(TURNED)-v*np.sin(TURNED),u*np.sin(TURNED)+v*np.cos(TURNED)])
def seated():
    """The beach, with the planks of the bench where it stands."""
    def height(x,y,f=None):
        dx,dy=np.asarray(x,float)-BENCH[0],np.asarray(y,float)-BENCH[1];u=dx*np.cos(TURNED)+dy*np.sin(TURNED);v=dy*np.cos(TURNED)-dx*np.sin(TURNED)
        return np.where((np.abs(u)<.93)&(v>-.10)&(v<.40),SEAT,Bed.height(x,y))
    return height
def resting(a,hips,feet):
    """Hips on the bench and feet on the ground in front of it, wherever the recording had its chair."""
    n=len(a);f=way(a.face.mean())[:2];l=way(a.face.mean()+pi/2)[:2];a.root[:,:2]=hips+.6*(a.root[:,:2]-a.root[:,:2].mean(0))
    for s in(-1,1):a.foot[s][:,:2]=hips+f*feet[s][0]+l*s*feet[s][1];a.foot[s][:,2]=0;a.hold[s][:]=True;a.sole[s]=np.tile(yaw(a.face.mean()+s*feet[s][2]),(n,1,1))
    a.free[:]=0;return a
def elbows(free,on,hand,face):
    """Goals for two arms that rest on something at the elbow, from where the shoulders are."""
    A=free.actor;l1=np.linalg.norm(A.J['fore_l']-A.J['upper_l']);out=[]
    for s in(-1,1):
        S=free.at('upper'+SIDE[s]);E=on[s];W=hand[s];d=E-.5*(S+W);h=back(yaw(np.full(len(free),face)),d).mean(0)
        out.append(dict(side=s,weight=1,at=W,touch='wrist',elbow=h*[s,1,1],steer=1.,reach=None))
    return out

@cache
def johan_bench():
    """Elbows on his knees and his hands hanging between them. He looks at the sand, and once at the others."""
    him=Actor('johan');n,t,_=loop(10);face=LAKEWARDS-.05;hips=on_bench(-.650,.205);f,l=way(face),way(face+pi/2)
    def sat(b):
        a=him.clip('22_03',swinging(t,10,3.2,1.5,5)).place(hips,face);resting(a,hips,{1:(.47,.17,.16),-1:(.40,.19,.12)})
        a.bow(b,hips=.35);a.breathe(t,.020,.3);a.turn('chest+',yaw(.05*restless(t,10,4,(1,2))));return a
    # He leans until his shoulders are an upper arm away from his knees.
    l1=np.linalg.norm(him.J['fore_l']-him.J['upper_l']);l2=np.linalg.norm(him.J['hand_l']-him.J['fore_l']);b,step=.45,.35
    for _ in range(7):
        q=sat(b).settle(seated(),still=True,sit=dict(weight=1,sink=.012),wrap=True)
        knee={s:q.at('calf'+SIDE[s])+Z*.085-f*(.05+.03*(s>0)) for s in(-1,1)}
        far=np.mean([np.linalg.norm(q.at('upper'+SIDE[s])-knee[s],axis=1).mean() for s in(-1,1)]);b+=step*np.sign(far-l1*.985);step*=.62
    move=.05*restless(t,10,9,(1,2,3))[:,None]
    hang={s:knee[s]+l2*unit(f*(.62-.10*s)-l*s*(.50+.06*s)-Z*(.52+.10*s)+l*move*s+Z*move) for s in(-1,1)}
    hands=elbows(q,knee,hang,face)
    for g in hands:s=g['side'];g.update(finger=f*.42-l*s*.42-Z*.80,palm=-l*s*.85-f*.45-Z*.1,curl=.42+.08*s,face=0)
    see=gaze(t,(0,(*(hips+f[:2]*1.25),.45)),(3.6,(*(hips+f[:2]*1.0+l[:2]*.3),.45)),(5.9,(-1.75,5.6,.6)),(7.5,(*(hips+f[:2]*1.25),.45)),time=.8)
    return sat(b).settle(seated(),still=True,sit=dict(weight=1,sink=.012),hands=hands,look=dict(at=see,weight=.8),wrap=True)
@cache
def anders_bench():
    """Leaning back with his hands together over his stomach. The pier will not let go of his eyes."""
    him=Actor('anders');n,t,_=loop(12);face=LAKEWARDS+.10;hips=on_bench(.550,.125);f,l=way(face),way(face+pi/2)
    a=him.clip('22_03',swinging(t,12,1.1,.75,8)).place(hips,face);resting(a,hips,{1:(.42,.19,.26),-1:(.37,.17,.20)})
    a.over(him.clip('143_18',1.9+.12*np.sin(2*pi*t/12)).place(hips,face),.75,legs=0,pelvis=0,right=0,left=0)
    a.bow(-.17,hips=.55);a.breathe(t,.022,.25);k=.012*restless(t,12,6,(1,2,3));rub=.010*np.sin(2*pi*t*8/12)*gate(5.0,5.8,8.4,9.2,t)
    # Low on his stomach, one hand over the other, with the elbows heavy at his sides.
    lap=hips+f[:2]*.285;at=lambda x,y,z:np.c_[lap+l[:2]*x+f[:2]*y+np.c_[0*t,0*t],SEAT+z+k];rub_=np.c_[l[:2]*rub[:,None],0*t]
    hands=[dict(side=1,weight=1,at=at(.018,.0,.155),touch='palm',finger=-l*.93+f*.12-Z*.25,palm=-f*.72-Z*.60-l*.1,curl=.32,elbow=[.75,.55,-.7],reach=None),
           dict(side=-1,weight=1,at=at(-.022,.012,.186)+rub_,touch='palm',finger=l*.90+f*.10-Z*.32,palm=-f*.72-Z*.60+l*.1,curl=.30,elbow=[.75,.55,-.7],reach=None)]
    see=gaze(t,(0,PIER),(3.3,(-1.75,5.2,.6)),(6.4,(-4.4,-1.6,1.1)),(7.9,(-1.2,2.4,.4)),(10.2,PIER),time=.8)
    return a.settle(seated(),still=True,sit=dict(weight=1,sink=.014),hands=hands,look=dict(at=see,weight=.8),wrap=True)

@cache
def johan_names():
    """He says who he is, and that he would like to hear from them. In between a hand goes to the back of his neck."""
    him=Actor('johan');t=clock(26);n=len(t);face=-.02
    a=standing(him,t,STAND_B,face,'137_28',swinging(t,26,27.6,1.1,31),3.4,1.05);a.breathe(t,.018,.25)
    # The left hand opens a little while he talks, as it did in the recording.
    for first,last,at in((1.7,4.0,6.5),(8.5,12.3,8.5)):a.over(him.clip('137_28',np.clip(at+t-first,at,at+last-first+.4)).stand(STAND_B,face),0,left=gate(first-.1,first+.5,last-.1,last+.6,t))
    # All of the way up and down is recorded. Only up there is the hand led from his ear to his neck.
    neck=him.clip('40_10',np.where(t<6.5,paced(him,'40_10',19.0,19.85,ease(4.8,6.0,t)),paced(him,'40_10',20.9,21.75,ease(6.95,8.45,t)))).stand(STAND_B,face);up=gate(4.6,5.0,8.2,8.9,t)
    a.over(neck,.15*up,legs=0,pelvis=0,right=.74*up,left=0);there=gate(5.1,6.15,6.9,7.85,t);a.turn('neck',nod(.10*there))
    rub=.012*np.sin(2*pi*(t-6)*1.1)*there
    hold=dict(side=-1,weight=.97*there,frame='head',at=np.c_[.066+.4*rub,.040+.9*rub,np.full(n,1.400)],touch='palm',finger=[-.50,.82,.22],palm=[-.86,-.48,-.10],curl=.42,elbow=[.80,-.50,-.25],reach=None)
    a.turn('chest+',yaw(curve(t,(5.5,0),(6.1,.16),(6.9,.16),(7.5,0),(19.4,0),(20.2,.12))))
    sara=eyes(STAND_A,1.52);see=gaze(t,(0,ELIN),(5.3,(*(STAND_B+[.5,-1.1]),.75)),(6.05,sara),(7.3,ELIN),(11.95,sara),(13.75,ELIN),(16.6,PHONE),(20.0,OFFERED),time=.42)
    return a.settle(stage(),still=True,curl=.40,hands=[hold],look=dict(at=see,weight=.85,down=.06*gate(12.1,12.3,12.35,12.6,t)))
@cache
def johan_leave():
    """The two are on their way home. He looks at Sara, at the pier and at the road, and does not know how to go."""
    him=Actor('johan');n,t,_=loop(10);face=1.22
    a=standing(him,t,STAND_B,face,'137_28',swinging(t,10,27.9,1.2,35),4.1,1.1);a.breathe(t,.018,.3)
    a.turn('chest+',yaw(curve(t,(3.5,0),(4.4,.24),(6.0,.24),(7.0,-.14),(8.9,-.14),(9.8,0))+.03*restless(t,10,36,(1,2,3))))
    see=gaze(t,(0,eyes(STAND_A,1.52)),(4.0,PIER),(6.5,eyes(WAITS,1.5)),(9.4,eyes(STAND_A,1.52)),time=.55)
    return a.settle(stage(),still=True,wrap=True,curl=.40,look=dict(at=see,weight=.85))

# ---------------------------------------------------------------- Maj

def maj_stands(t,at,face,clip,times,start,wide=1.05,**k):
    her=Actor('maj');a=standing(her,t,at,face,clip,times,start,wide,.6,**k);return her,a
def edge(her,s,t,w=1.,give=0.):
    """A hand that lies on the side of the apron with a fold of it between the fingers."""
    return dict(side=s,weight=w,frame='chest',at=by_chest(her,.158+0*t,-.200-.02*np.asarray(give),-.262+.03*np.asarray(give)),touch='palm',finger=[-.42,-.26,-.87],palm=[-.42,.90,-.08],curl=.46,elbow=[1,.45,-.45],reach=None)
def speaking(her,talk,w,places,fingers,palms,lively=.75):
    """The right hand while she talks. The recording says how it moves, and `places` where, so that
    her arm stays in front of her stomach."""
    q=talk.settle(stage(),still=True,wrap=True);own=back(q.turn('chest'),q.at('hand_r')-q.at('chest'))*[-1,1,1];beat=np.clip(own-soft(own,14,True),-.06,.06)
    p=places+lively*beat;p[:,1]=np.minimum(p[:,1],-.300+.12*np.clip(p[:,2]-.02,0,1))
    return dict(side=-1,weight=w,frame='chest',at=by_chest(her,*p.T),touch='palm',finger=fingers,palm=palms,curl=.26+.10*np.clip(beat[:,2]*20,-1,1),elbow=[.9,.15,-.55],reach=.97)
FEET_MAJ,FEET_OFFICER=2.55,.66                  # they stand half turned to the beach, so either may turn without a step
@cache
def maj_tell():
    """What he asked her. The right hand explains and shows where he stood. Then both hold on to the apron."""
    n,t,_=loop(10);her,a=maj_stands(t,MAJ,FEET_MAJ,'137_28',swinging(t,10,20.6,.8,41),2.8)
    talk=her.clip('80_44',curve(t,(0,6.75),(.5,6.5),(1.3,5.62),(2.2,5.98),(2.9,6.30),(3.6,6.05),(4.6,5.45),(5.3,5.05),(6.2,6.6),(10,6.75))).stand(MAJ,FEET_MAJ)
    w=gate(.3,1.0,6.5,7.4,t);a.over(talk,.3*w,legs=0,pelvis=.1*w,right=.6*w);a.breathe(t,.020,.3);a.turn('chest+',yaw(.34+.05*restless(t,10,2,(1,2,3))-.10*gate(3.2,3.9,4.7,5.3,t)))
    # Two beats while she tells it, out towards the lake where he stood, and to herself: he asked her.
    tell=(.17,-.385,-.09);places=along(t,(0,tell),(1.1,tell),(1.7,(.13,-.40,-.05)),(2.3,(.19,-.385,-.11)),(2.8,(.17,-.40,-.07)),(3.7,(.30,-.42,.03)),(4.5,(.29,-.42,.02)),(5.3,(.03,-.262,.085)),(6.3,(.03,-.262,.080)),(7.2,(.15,-.32,-.18)),(10,tell))
    fingers=along(t,(0,(-.30,-.94,.12)),(2.9,(-.30,-.94,.12)),(3.7,(.35,-.92,.12)),(4.5,(.35,-.92,.12)),(5.3,(-.88,-.20,.32)),(6.3,(-.88,-.20,.32)),(7.2,(-.3,-.6,-.7)),(10,(-.30,-.94,.12)))
    palms=along(t,(0,(-.55,.05,.83)),(2.9,(-.55,.05,.83)),(3.7,(-.45,.0,.89)),(4.5,(-.45,.0,.89)),(5.3,(-.10,.97,.10)),(6.3,(-.10,.97,.10)),(7.2,(-.7,.5,.1)),(10,(-.55,.05,.83)))
    give=.5+.5*restless(t,10,17,(2,3,5));hands=[edge(her,1,t,1.,give),edge(her,-1,t,1-ease(.2,.9,t)+ease(6.6,7.6,t),1-give),speaking(her,talk,w,places,fingers,palms)]
    see=gaze(t,(0,eyes(OFFICER,1.66)),(3.4,(-3.5,2.0,.8)),(4.7,eyes(OFFICER,1.66)),(7.0,(*(MAJ+[.55,.95]),.75)),(8.4,eyes(OFFICER,1.66)),time=.4)
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=see,weight=.88-.15*gate(6.9,7.3,8.2,8.7,t)))
@cache
def maj_turn():
    """The same feet. Shoulders and eyes have come round to the player, and a hand opens to ask."""
    n,t,_=loop(8);her,a=maj_stands(t,MAJ,FEET_MAJ,'137_28',swinging(t,8,20.9,.7,43),4.2,like=maj_tell())
    w=gate(.8,1.5,3.7,4.7,t);talk=her.clip('80_44',curve(t,(0,6.6),(1.2,5.9),(2.3,5.5),(3.4,5.8),(4.6,6.6),(8,6.6))).stand(MAJ,FEET_MAJ)
    a.over(talk,.3*w,legs=0,pelvis=0,right=.6*w);a.breathe(t,.020,.375);a.turn('spine',yaw(-.10+0*t));a.turn('chest+',yaw(-.30+.04*restless(t,8,3,(1,2,3))));give=.5+.5*restless(t,8,19,(2,3,5))
    places=along(t,(0,(.17,-.36,-.14)),(1.0,(.17,-.36,-.14)),(1.8,(.22,-.405,-.04)),(2.5,(.19,-.39,-.08)),(3.2,(.23,-.405,-.05)),(4.4,(.16,-.33,-.17)),(8,(.17,-.36,-.14)))
    out=speaking(her,talk,w,places,[-.12,-.97,.12],[-.45,.05,.88])
    hands=[edge(her,1,t,1.,give),edge(her,-1,t,1-ease(.7,1.3,t)+ease(4.0,4.9,t),1-give),out]
    see=gaze(t,(0,eyes(ASKED,1.75)),(4.8,eyes(OFFICER,1.66)),(6.3,eyes(ASKED,1.75)),time=.4)
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=see,weight=.88))
@cache
def maj_wall():
    """Before the two on the wall. Her hands wring a towel that is not there."""
    n,t,_=loop(10);face=float(towards(ELIN,STAND_A))+.02;her,a=maj_stands(t,STAND_A,face,'137_28',swinging(t,10,28.1,1.0,47),5.);a.breathe(t,.022,.3);a.bow(.07,hips=.4)
    p=2*pi*t/10;slow=.55+.45*restless(t,10,29,(1,2,3));w=.42*np.sin(6*p+.8*np.sin(p))*slow;up=.020*np.sin(3*p+1);out=np.zeros(n)
    turn_=lambda v,a_:np.stack([np.full(n,v[0]),v[1]*np.cos(a_)-v[2]*np.sin(a_),v[1]*np.sin(a_)+v[2]*np.cos(a_)],1)
    # One hand lies over the other fist, and they turn against each other.
    hands=[dict(side=1,weight=1,frame='chest',at=by_chest(her,.030+.012*np.sin(5*p),-.315+out,-.155+up),finger=turn_((-.88,-.25,-.10),w),palm=turn_((-.20,.62,-.75),w),curl=.62,touch='palm',elbow=[1,.25,-.6],reach=None),
           dict(side=-1,weight=1,frame='chest',at=by_chest(her,.012-.012*np.sin(5*p),-.350+out,-.120+up),finger=turn_((-.88,-.10,-.35),-w),palm=turn_((-.15,.80,-.55),-w),curl=.55,touch='palm',elbow=[1,.25,-.6],reach=None)]
    see=gaze(t,(0,ELIN),(3.0,PLAYER),(5.6,(*(STAND_A+way(face)[:2]*.75),.75)),(7.1,ELIN),(9.0,ELIN),time=.5)
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=see,weight=.88))
@cache
def maj_call():
    """Beside the folded chairs. She raises a hand and calls, and looks at them when it has come down to the apron again. Once is enough, so the loop is long."""
    n,t,_=loop(12);face=1.60;her,a=maj_stands(t,CHAIRS,face,'137_28',swinging(t,12,20.7,.8,53),3.2);a.breathe(t,.020,.25)
    up=gate(.4,.8,3.2,3.9,t);way_=lambda *u:paced(her,'143_25',*u,mirror=True)
    wave=her.clip('143_25',np.where(t<1.35,way_(.35,1.4,ease(.45,1.35,t)),1.4+np.clip(t-1.35,0,1.)),mirror=True).stand(CHAIRS,face).over(her.clip('143_25',way_(4.4,4.95,ease(2.2,3.6,t)),mirror=True).stand(CHAIRS,face),ease(2.1,2.45,t))
    a.over(wave,.2*up,legs=0,pelvis=0,right=up);a.bow(-.05*up,hips=.2);a.turn('chest+',yaw(.10*up+.22*gate(3.2,4.0,4.4,5.2,t)));give=.5+.5*restless(t,12,37,(2,3,5))
    q=a.settle(stage(),still=True,wrap=True);own=back(q.turn('chest'),q.at('hand_r')-q.at('chest'))*[-1,1,1];held=gate(.85,1.35,2.15,2.75,t)
    hail=dict(side=-1,weight=.96*held,frame='chest',at=by_chest(her,own[:,0]+.02,own[:,1]-.03,own[:,2]+.03),touch='wrist',finger=[.16,-.22,.96],palm=[-.10,-.97,-.20],curl=.16,elbow=[1,.1,-.6],reach=.97)
    hands=[edge(her,1,t,1.,give),edge(her,-1,t,1-ease(.3,.8,t)+ease(3.0,4.2,t),1-give),hail]
    see=gaze(t,(0,eyes(HOMEWARD,1.75)),(3.7,(*(CHAIRS+[.35,.80]),1.50)),(5.0,eyes(HOMEWARD,1.75)),(9.0,eyes(WAITS,1.5)),(11.2,eyes(HOMEWARD,1.75)),time=.55);nod_=.10*gate(7.2,7.4,7.45,7.8,t)+.06*gate(7.8,7.95,8.0,8.3,t)
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=see,weight=.88,down=nod_))

# ---------------------------------------------------------------- the officer

def noting(him,t,write,low=0.):
    """The notebook in his left palm and the pen over it. `write` is when he writes, and `low` lets both sink.
    With the two goals comes the place of the point: along the page to his right, up it, and out of it."""
    n=len(t);J=him.J;write=np.asarray(write,float);low=low+0*t
    middle,along_,out=page(him);up=np.stack([.03+0*t,.52-.10*low,.85+0*t],-1);ahead=np.stack([-.62+0*t,-.76+0*t,.12-.10*low],-1)
    H=axes(ahead,up)@axes(J['ahead_l'],J['palm_l']).T;at=np.stack([.085+0*t,-.330+.03*low,-.045-.115*low],-1)
    k=him.own['chest'][2];hers=him.own['chest'][1];wrist=at-mul(H,middle)
    # His fingers lie straight under the pad, and the thumb beside it.
    left=dict(side=1,weight=1,frame='chest',at=hers+wrist/k,touch='wrist',finger=ahead,palm=up,curl=-.34,elbow=[.8,.35,-.75],reach=None)
    # The pen runs along a line and hops back to the next. In between his hand rests on the edge of the pad.
    line=(t/1.15)%1;row=.012*np.sin(2*pi*np.floor(t/1.15)/5);jot=.0035*np.sin(2*pi*round(4.6*n/RATE)*t/(n/RATE))
    run=np.where(line<.86,line/.86,1-(line-.86)/.14)-.5;hop=.010*np.sin(pi*np.clip((line-.86)/.14,0,1))
    on=np.stack([.040*run,row+jot,.0035+hop],-1);off=np.tile([.046,-.012,.020],(n,1));spot=soft(mix(off,on,write[:,None]),.7,True)
    f,q=np.array([.50,-.72,-.48]),np.array([.86,.30,-.42]);R=axes(f,q)@axes(J['ahead_r'],J['palm_r']).T;w=at+mul(lines(up),spot)-R@nib(him)
    right=dict(side=-1,weight=1,frame='chest',at=hers+w*[-1,1,1]/k,touch='wrist',finger=f*[-1,1,1],palm=q*[-1,1,1],curl=.70,elbow=[1,.25,-.55],reach=None)
    return [left,right],spot
def lines(up):
    """Axes of the page for somebody who writes: to his right, up the page, out of it."""
    x=unit(np.cross(up,np.cross([-1.,0,0],up)));return axes_of(x,np.cross(up,x),up)
def writes(a,t,write,low=0.,**k):
    """Settle him with the notebook. Hands give way a little, so the pen is led again until its point is where it should be on the page."""
    him=a.actor;hands,spot=noting(him,t,write,low);middle,_,out=page(him)
    for i in range(4):
        q=a.settle(stage(),still=True,wrap=True,hands=hands,**k)
        if i==3:return q
        chest=q.turn('chest');up=back(chest,mul(q.turn('hand_l'),out));miss=back(chest,q.at('hand_l',middle)-q.at('hand_r',nib(him)))+mul(lines(up),spot)
        hands[1]['at']=hands[1]['at']+soft(miss,.7,True)*[-1,1,1]/him.own['chest'][2]
def officer(t,at,face,clip,times,start,wide=1.15,**k):
    him=Actor('police');return him,standing(him,t,at,face,clip,times,start,wide,.6,**k)
@cache
def police_listen():
    """He lets her talk. A few words go into the notebook, and he looks up again."""
    n,t,_=loop(10);him,a=officer(t,OFFICER,FEET_OFFICER,'137_28',swinging(t,10,27.4,1.0,61),4.6);a.breathe(t,.014,.2)
    write=gate(1.5,1.9,3.3,3.6,t)+gate(6.3,6.7,8.4,8.7,t);a.turn('spine',yaw(-.15+0*t));a.turn('chest+',yaw(-.34+.05*restless(t,10,6,(1,2,3))));a.bow(.02+.03*write,hips=.15)
    her=eyes(MAJ,1.48);book=f_(OFFICER+way(FEET_OFFICER-.34)[:2]*.46)+Z*1.84
    see=gaze(t,(0,her),(1.55,book),(3.6,her),(6.35,book),(8.7,her),time=.35);nod_=.10*gate(4.3,4.5,4.55,4.8,t)+.07*gate(4.85,5.0,5.05,5.3,t)
    return writes(a,t,write,look=dict(at=see,weight=.9-.16*write,down=nod_))
@cache
def police_turn():
    """The same feet. His shoulders come round a little and his head the rest of the way to the player. The pen waits."""
    n,t,_=loop(8);him,a=officer(t,OFFICER,FEET_OFFICER,'137_28',swinging(t,8,27.9,.8,67),6.,like=police_listen());a.breathe(t,.014,.25)
    write=gate(4.3,4.7,5.9,6.2,t);low=.4*(1-gate(3.7,4.4,6.0,6.8,t));a.turn('spine',yaw(.09+0*t));a.turn('chest+',yaw(.20+.04*restless(t,8,7,(1,2,3))));a.bow(.01+.03*write,hips=.15)
    you=eyes(ASKED,1.75);book=f_(OFFICER+way(FEET_OFFICER+.2)[:2]*.46)+Z*1.84
    see=gaze(t,(0,you),(4.3,book),(6.1,you),time=.35);nod_=.10*gate(2.2,2.4,2.45,2.75,t)
    return writes(a,t,write,low,look=dict(at=see,weight=.9-.16*write,down=nod_))
@cache
def police_wall():
    """Before the wall. He looks down at the two of them, from one to the other, and writes a little."""
    n,t,_=loop(10);face=.06;him,a=officer(t,STAND_B,face,'137_28',swinging(t,10,27.6,1.0,71),3.4,1.2);a.breathe(t,.014,.3)
    write=gate(6.6,7.0,8.3,8.6,t);low=.4*(1-gate(6.0,6.7,8.4,9.2,t));a.turn('chest+',yaw(.05*restless(t,10,9,(1,2,3))));a.bow(.05+.03*write,hips=.3)
    book=f_(STAND_B+way(face)[:2]*.46)+Z*1.36
    see=gaze(t,(0,ELIN),(3.3,PLAYER),(6.6,book),(8.5,ELIN),time=.45);nod_=.09*gate(4.6,4.8,4.85,5.15,t)
    return writes(a,t,write,low,look=dict(at=see,weight=.9-.16*write,down=nod_))

VAN=np.array([5.62,-4.42])                      # on the grass, .8 m from the left side of his van
@cache
def police_van():
    """The van behind him. He finishes his notes, and his eyes go back to the lake."""
    n,t,_=loop(10);face=3.80;him,a=officer(t,VAN,face,'137_28',swinging(t,10,27.8,.9,73),5.2,1.1);a.breathe(t,.014,.3)
    write=gate(.5,.9,3.3,3.6,t)+gate(7.0,7.4,9.3,9.7,t);low=.5*gate(3.7,4.6,6.2,7.0,t);a.turn('chest+',yaw(-.16*gate(3.6,4.6,6.0,6.9,t)+.04*restless(t,10,12,(1,2,3))));a.bow(.04+.03*write,hips=.3)
    book=f_(VAN+way(face)[:2]*.46)+Z*(float(Bed.height(*VAN))+1.2);see=gaze(t,(0,book),(4.0,(-1.2,6.2,.4)),(5.5,(1.5,14.,.3)),(6.8,book),time=.5)
    return writes(a,t,write,low,look=dict(at=see,weight=.88-.14*write))

# ---------------------------------------------------------------- by the bicycles

NOUR=np.array([.95,-7.75]);VERA=np.array([.10,-7.95])
@cache
def nour_stand():
    """Arms round themself. They went for help and came back, and there is nothing left to run for."""
    me=Actor('nour');n,t,_=loop(10);face=3.75
    a=standing(me,t,NOUR,face,'79_68',swinging(t,10,7.0,.75,81),3.2,.95,.7,.3)
    a.bow(-.10,hips=.2);a.breathe(t,.020,.3);tremble(a,t,10,.003)
    see=gaze(t,(0,PIER),(3.9,f_(NOUR+6*(VERA-NOUR))+Z*2.42),(6.2,(.2,-6.6,1.0)),(8.0,PIER),time=.7)
    return a.settle(stage(),still=True,wrap=True,look=dict(at=see,weight=.85))
@cache
def vera_stand():
    """Beside Nour, looking the same way. A hand finds the shoulder next to her and stays a while."""
    her=Actor('vera');n,t,_=loop(10);face=2.62;other=nour_stand();w=gate(2.6,3.7,7.6,8.7,t)
    a=standing(her,t,VERA,face,'137_28',swinging(t,10,28.3,1.0,83),4.4,1.05);a.breathe(t,.016,.2)
    a.turn('chest+',yaw(-.16*w))
    top=other.at('upper_l').mean(0)+[-.015,.005,.062]
    over=dict(side=-1,weight=.97*w,at=top+Z*(.004*np.sin(2*pi*t*3/10))[:,None],touch='palm',finger=[.86,.10,-.12],palm=[-.12,-.1,-.98],curl=.30,elbow=[.8,.2,-.6],reach=.94,face=.6)
    see=gaze(t,(0,(-1.0,5.5,.6)),(2.7,f_(VERA+6*(NOUR-VERA))+Z*2.50),(5.6,(-1.0,5.5,.6)),(7.4,f_(VERA+6*(NOUR-VERA))+Z*2.50),(9.0,(-1.0,5.5,.6)),time=.7)
    return a.settle(stage(),still=True,wrap=True,hands=[over],look=dict(at=see,weight=.85))

# ---------------------------------------------------------------- the two who search

LENGTH=24.
def chain(first,*parts):
    """Full-length performances one after another. Each begins in the stance in which the last one ends."""
    a=first
    for b,when in parts:a.over(b,ease(when-.08,when+.08,np.arange(len(a))/RATE))
    return a
def turns(me,t,at,first,last,begin,speed,wide=1.):
    """Real steps round on the spot, with the waiting before and after it marked for the feet."""
    k=round(begin*RATE);e=min(len(t)-1,round((begin+3.5/speed)*RATE))
    return me.turning(t,at,first,last,begin,speed,before=me.waiting(t,at,first,3.2,frame=max(0,k-8),wide=wide),after=me.waiting(t,at,last,3.2,frame=e,wide=wide))
def walks(me,t,a,b,gait,start,stop,turn,wide=1.,**k):
    route=Route(a,.5*(np.asarray(a)+b)+[.015,0],b);h=float(route.way[0]),float(route.way[-1])
    return me.go(t,route,start,stop,gait,before=me.waiting(t,a,h[0]+turn,3.2,frame=max(0,round(start*RATE)-4),wide=wide),after=me.waiting(t,b,h[1]+turn,3.2,frame=min(len(t)-1,round(stop*RATE)+10),wide=wide),turn=turn,**k)

NEAR,FAR=np.array([-1.75,4.85]),np.array([-1.75,6.35])    # the lake is .72 and 1.14 m deep there
def rod(who='rescue',tilt=POLE['tilt']):
    """Along the pole towards its tip, in the pose of the rig: across the palm, a little towards the fingers."""
    return np.cos(tilt)*thumb(who)+np.sin(tilt)*Actor(who).J['ahead_r']
def around(d,side,roll,tilt=POLE['tilt']):
    """Fingers and palm of a fist round a pole that points along d, rolled about the pole."""
    level=unit(np.cross(Z,d));under=-np.cross(d,level);u=np.cos(roll)[:,None]*level+np.sin(roll)[:,None]*under
    f,h=np.sin(tilt)*d+np.cos(tilt)*u,np.cos(tilt)*d-np.sin(tilt)*u;return f,np.cross(h,f)*-side
@cache
def rescue_wade():
    """Up along the pier in the lake and back. At both ends he stands and feels under the boards."""
    me=Actor('rescue');n=round(LENGTH*RATE);t=clock(LENGTH+1.4);T=np.arange(n)/RATE;IN=1.05;OUT,HOME=pi-.14,.14;w=1.2
    a=chain(turns(me,t,NEAR,IN,OUT,4.7,.85,w),(walks(me,t,NEAR,FAR,'heavy',6.9,10.7,-.14,w),6.9),(turns(me,t,FAR,OUT,IN,10.9,.85,w),10.85),
            (turns(me,t,FAR,IN,HOME,15.7,.85,w),14.6),(walks(me,t,FAR,NEAR,'heavy',17.4,21.2,.14,w),17.4),(turns(me,t,NEAR,HOME,IN,21.4,.85,w),21.35))
    a=a.looped(n);a.breathe(T,.014,.25)
    go=gate(6.7,7.4,10.3,11.0,T)+gate(17.2,17.9,20.8,21.5,T);wading(a,T,.8*go,lean=.09,swing=0,twist=.5)
    out=gate(4.9,6.8,10.9,12.8,T);home=gate(15.8,17.3,21.4,23.2,T);ends=1-out-home
    # The pole goes past his right side, a forearm below the shoulder, and the left hand carries it farther ahead.
    f,r=way(a.face)[:,:2],way(a.face-pi/2)[:,:2];q=a.settle(stage(),wrap=True,hips=.35);top=soft(.5*(q.at('upper_r')+q.at('upper_l'))[:,2],4,True)
    push=.07*restless(T,LENGTH,3,(5,7,9))*(1-.6*go)
    height=top-.30+.02*restless(T,LENGTH,5,(4,6,7))
    G=soft(np.c_[a.root[:,:2]+f*(.15+push)[:,None]+r*(.21-.04*home)[:,None],height],3,True)
    # It swings between the piles, knocks against them and against the beam, and goes steeply past the one at 6.14.
    phi=curve(T,(0,.10),(1.3,-.44),(2.7,.28),(3.9,.55),(5.2,.60),(6.9,1.32),(8.0,1.12),(9.0,1.38),(10.4,1.25),(11.8,.85),(12.8,.20),(13.7,.80),(14.5,.17),(15.4,.70),(16.0,.70),(17.1,-.80),(17.6,-1.05),(18.9,-1.20),(19.8,-.90),(20.6,-.35),(21.4,-.20),(22.3,-.33),(23.1,-.05),(24,.10))
    dip=curve(T,(0,.50),(1.2,.44),(2.4,.70),(3.6,.40),(5.4,.62),(6.8,.55),(9.0,.62),(10.4,.55),(12.2,.42),(13.4,.62),(14.6,.36),(15.6,.50),(16.4,1.05),(16.9,1.0),(17.6,.58),(19.6,.60),(21.0,.56),(22.6,.42),(24,.50))
    a.turn('chest+',yaw(-.20*out+.26*home+.18*np.clip(phi-(IN-pi/2),-1,1)*ends))
    d=np.stack([np.cos(dip)*np.cos(phi),np.cos(dip)*np.sin(phi),-np.sin(dip)],-1);roll=np.full(n,2.36)
    fr,pr=around(d,-1,roll);right=dict(side=-1,weight=1,at=G,touch='grip',finger=fr,palm=pr,curl=.85,reach=None,smooth=4)
    see=mix(G+d*1.15,np.c_[a.root[:,:2]+f*1.8,0*T],(.5*go)[:,None]);look=dict(at=see,weight=.85)
    # The left hand takes hold of the pole where the right one really carries it.
    for k in range(2):
        q=a.settle(stage(),wrap=True,hands=[right]+([left] if k else []),look=look,hips=.35)
        G_=q.at('hand_r',grip('rescue'));D=mul(q.turn('hand_r'),rod());far=.32+.03*restless(T,LENGTH,21,(2,3))
        fl,pl=around(D,1,np.full(n,2.45));left=dict(side=1,weight=1,at=G_+D*far[:,None],touch='grip',finger=fl,palm=pl,curl=.72,reach=.97,smooth=2)
    return a.settle(stage(),wrap=True,hands=[right,left],look=look,hips=.35)

START,END=np.array([.30,5.0]),np.array([.30,9.0])
def beam(tilt=LAMP['tilt']):
    """Where the lamp in his right hand shines, in the pose of the rig."""
    return rod('rescue',tilt)
def hang():
    """The way from the handle down to the lamp itself, in the pose of the rig. It leans at most 20 degrees while he walks."""
    n=Actor('rescue').J['palm_r'];return unit(unit(np.cross(n,beam()))+n)
@cache
def rescue_pier():
    """Out along the boards and back. The lamp stays on the lake, first to his left and then to his right."""
    me=Actor('rescue');n=round(LENGTH*RATE);t=clock(LENGTH+1.4);T=np.arange(n)/RATE;W=1.5*pi
    a=chain(turns(me,t,START,W,pi,.9,1.),(walks(me,t,START,END,'heavy',2.45,8.7,.10),2.45),(turns(me,t,END,pi,W-.15,8.9,1.),8.8),
            (turns(me,t,END,W-.15,2*pi,13.2,1.),11.5),(walks(me,t,END,START,'heavy',14.8,21.0,-.10),14.8),(turns(me,t,START,2*pi,W,21.2,1.),21.1))
    a=a.looped(n);a.breathe(T,.013,.25)
    out=gate(1.0,2.8,9.0,10.9,T);home=gate(13.3,15.0,21.3,23.2,T);west=1-out-home;a.turn('spine',yaw(-.12*home));a.turn('chest+',yaw(.22*out-.34*home))
    f,r=way(a.face)[:,:2],way(a.face-pi/2)[:,:2];q=a.settle(stage(True),wrap=True);top=soft(.5*(q.at('upper_r')+q.at('upper_l'))[:,2],4,True)
    at=soft(np.c_[a.root[:,:2]+f*(.32*out+.30*west+.26*home)[:,None]+r*(.20*out+.28*west+.37*home)[:,None],top-(.36*out+.42*west+.45*home)+.015*restless(T,LENGTH,15,(5,9,11))],3,True)
    spot=lit(a,T);want=unit(spot-at);d=want
    # A wrist gives way a little, so he is asked for more until the light falls where he looks.
    for k in range(3):
        fr,pr=around(d,-1,2.85*out+2.36*west+1.90*home,LAMP['tilt'])
        q=a.settle(stage(True),wrap=True,hands=[dict(side=-1,weight=1,at=at,touch='grip',finger=fr,palm=pr,curl=.9,reach=None,smooth=4)],look=dict(at=spot,weight=.85))
        more=.7*(want-mul(q.turn('hand_r'),beam()));d=soft(unit(want+(d-want+more)/np.maximum(1,np.linalg.norm(d-want+more,axis=1)/.32)[:,None]),2,True)
    return q
def lit(a,T):
    """The place on the lake that he lights up: beyond the edge, a little ahead of him, never quite still."""
    y=a.root[:,1]-np.where(np.cos(a.face)<0,.75,1.5)*np.cos(a.face)+.50*restless(T,LENGTH,11,(3,4,7));x=-3.1+.65*restless(T,LENGTH,13,(2,5,7))
    return soft(np.c_[x,y,0*T],4,True)

ACTS={'johan.names':(False,johan_names),'johan.leave':(True,johan_leave),'johan.bench':(True,johan_bench),'anders.bench':(True,anders_bench),
      'maj.tell':(True,maj_tell),'maj.turn':(True,maj_turn),'maj.wall':(True,maj_wall),'maj.call':(True,maj_call),
      'police.listen':(True,police_listen),'police.turn':(True,police_turn),'police.wall':(True,police_wall),'police.van':(True,police_van),
      'rescue.wade':(True,rescue_wade),'rescue.pier':(True,rescue_pier),'nour.stand':(True,nour_stand),'vera.stand':(True,vera_stand)}

# ---------------------------------------------------------------- for the sound and the light

PILES=[(x*.824,.198+1.98*k) for x in(-1,1) for k in range(1,6)];PILE=.097
def reached(q):
    """How far the pole is from the wood in each frame, and which wood: a pile, or the beam along the edge of the boards."""
    c=q.at('hand_r',grip('rescue'));d=mul(q.turn('hand_r'),rod());u=np.linspace(-POLE['butt'],POLE['tip'],251);p=c[:,None]+u[:,None]*d[:,None];found=[]
    for x,y in PILES:
        a=np.where(p[...,2]<.355,np.hypot(p[...,0]-x,p[...,1]-y)-PILE,9)-POLE['radius'];k=a.argmin(1);found.append((a.min(1),p[np.arange(len(p)),k],'pile %.2f'%y))
    # The two beams and the boards on them, as one block with its underside at the beams'.
    for x in(-.8245,.8245):
        o=np.stack([np.abs(p[...,0]-x)-.0805,np.abs(p[...,2]-.24)-.115],-1);a=np.linalg.norm(np.maximum(o,0),axis=-1)+np.minimum(o.max(-1),0)-POLE['radius'];k=a.argmin(1);found.append((a.min(1),p[np.arange(len(p)),k],'beam'))
    return found
def feet():
    """feet_others.json, and Lamp.json for the game."""
    out={}
    for name,act in(('rescue.wade',rescue_wade),('rescue.pier',rescue_pier)):
        q=act();n=len(q);steps=[]
        for s in(-1,1):
            for first,count,xy,_,z in q.record['plants'][s]:
                if count>=n-2:continue
                steps.append(dict(time=round(first%n/RATE,2),lifts=round((first+count)%n/RATE,2),foot='left' if s>0 else 'right',at=[round(float(v),2) for v in(*xy,z)]))
        out[name]=dict(length=LENGTH,steps=sorted(steps,key=lambda v:v['time']))
    q=rescue_wade();n=len(q);meets=[]
    for d,p,what in reached(q):
        for i in range(n):
            w=d[np.arange(i-8,i+9)%n]
            if d[i]<.012 and d[i]==w.min() and not any(m['what']==what and abs(m['time']-i/RATE)<.5 for m in meets):meets.append(dict(time=round(i/RATE,2),what=what,at=[round(float(v),2) for v in p[i]]))
    out['rescue.wade']['pole']=sorted(meets,key=lambda v:v['time'])
    (here/'feet_others.json').write_text(json.dumps(out,indent=1).replace('\n    ',' ').replace('\n   ]',' ]').replace('\n   }',' }')+'\n')
    q=rescue_pier();i=np.arange(0,len(q),6);c=q.at('hand_r',grip('rescue'));d=mul(q.turn('hand_r'),beam());hits=c-d*(c[:,2]/d[:,2])[:,None]
    J=Actor('rescue').J;rows=[[round(float(v),3) for v in(k/RATE,*c[k],*d[k],*hits[k,:2])] for k in i]
    (here.parents[1]/'Sources/Kitchen/Stage/Evening/Lamp.json').write_text(json.dumps(dict(act='rescue.pier',length=LENGTH,joint='hand_r',hand=[round(float(v),5) for v in J['hand_r']],lamp=[round(float(v),5) for v in J['hand_r']+grip('rescue')],
        beam=[round(float(v),5) for v in beam()],hang=[round(float(v),5) for v in hang()],columns=['time','x','y','z','dx','dy','dz','water x','water y'],rows=rows)).replace('"rows": [','"rows": [\n').replace('], [','],\n[').replace('"joint"','\n"joint"').replace('"columns"','\n"columns"').replace(']]}',']]}\n'))
    for m in out['rescue.wade']['pole']:print(m)
    print({k:len(v['steps']) for k,v in out.items()})
if __name__=='__main__' and 'feet' in sys.argv:feet()
