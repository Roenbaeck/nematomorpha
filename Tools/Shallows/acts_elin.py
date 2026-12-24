"""Elin: out of the water, watching, at the edge, searching, and then alone with her hand.

Everything she does is recorded movement, laid together and settled with Tools/Cast/acting.py.
"""
import sys;sys.dont_write_bytecode=True
from functools import cache
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from together import *
from acts_tomas import part, calmer

WATCH=float(towards(SPOT,ELIN))                 # where she faces at ELIN
HIM=(-1.62,5.83,.60)                            # his head
LOW,HIGH=6.85,7.452                             # the two rails of the ladder
rung=lambda i,y:(1.235,7.151+y,.406-.238*i)

def softer(a,sigma,w):
    """Take jerks out of the arms, such as those of the brisk walk. `w` says when."""
    w=np.broadcast_to(np.asarray(w,float),(len(a),))
    for s in(-1,1):a.arm[s]=unit(mix(a.arm[s],soft(a.arm[s],sigma),w[:,None,None]));a.hand[s]=partway(a.hand[s],even(soft(a.hand[s].reshape(-1,9),2*sigma).reshape(-1,3,3)),w)
    return a
def cold(her,u,at,face,frame=0,wide=.95):
    """Standing wet, one arm across the body and holding the other. From 79_68, with quiet legs."""
    n=len(u);legs=her.waiting(u,at,face,sway=.7,frame=frame,wide=wide);arms=her.clip('79_68',1.25+.45*(.5-.5*np.cos(2*pi*u/6.))+.12*np.sin(2*pi*u/4.)).stand(at,face)
    return legs.over(arms,.85,legs=0,pelvis=0,head=.3)

@cache
def watch():
    """She cannot take her eyes off him. Now and then she looks round at whoever is with her."""
    her=Actor('elin');u=clock(13);a=cold(her,u,ELIN,WATCH).steady(3).looped(360);t=u[:360];a.breathe(t,.016,1/3)
    round_=gate(2.5,2.95,3.75,4.4,t)
    a.turn('pelvis',yaw(-.10*round_));a.turn('spine',yaw(-.22*round_));a.turn('chest+',yaw(-.38*round_))
    eyes=mix(np.tile(HIM,(360,1)),np.tile([-1.9,9.6,1.35],(360,1)),round_[:,None])
    return a.settle(stage(True),still=True,wrap=True,look=dict(at=eyes,weight=.92,smooth=3,tilt=.05*np.sin(2*pi*t/12+2)))

def climb():
    """Swims up to the ladder, climbs it, wipes the water from her face and sees him."""
    her=Actor('elin');t=clock(16);L,R=-.09,.09;up=5.
    holds=[(up-.1,-1,(*rung(4,R),.45)),(up+.75,1,(*rung(3,L),.45)),(up+1.6,-1,(*rung(2,R),.45)),(up+2.45,1,(*rung(1,L),.45)),(up+3.3,-1,rung(0,R)),(up+4.15,1,(.74,7.151+L,DECK,.12))]
    a,steps=her.climb(t,holds,(1,0))
    rail=lambda y,z:np.array([1.20,y+.03,z]);loop=lambda y,q:np.array([.851-.346*math.cos(q),y,.807+.41*math.sin(q)])
    left=passing(t,(0,rail(LOW,.22)),(up+1.30,rail(LOW,.72)),(up+2.85,loop(LOW,2.3)),(up+4.1,loop(LOW,1.2)),time=.45,arc=(.03,-.05,.02))
    right=passing(t,(0,rail(HIGH,.30)),(up+.9,rail(HIGH,.75)),(up+2.1,loop(HIGH,2.6)),(up+3.55,loop(HIGH,1.7)),time=.45,arc=(.03,.05,.02))
    hands=[dict(side=s,at=p,weight=w,touch='grip',finger=[-.75,-.25*s,.55],palm=[-.15,s*1.,.0],elbow=[.8,.8,-.7],curl=.8,reach=.97,face=0)
        for s,p,w in((1,left,gate(4.5,5.1,up+4.3,up+4.75,t)),(-1,right,gate(4.35,4.95,up+4.1,up+4.55,t)))]
    # The right foot passes the left into the first step, on the inside of the ladder's post. She goes towards the end of the pier, and then turns to him.
    way_=Route((.80,7.14),(.32,7.22),(.20,7.9),(.35,8.4),ELIN);walk=her.go(t,way_,up+4.35,11.95,'slow',first=1,before=a,keys=((up+4.35,0),(up+5.5,.62),(11.0,1),(11.35,.95),(11.95,0)));steps[-1]['t1']=up+4.95;steps[-1]['face']=None
    last=float(way_.way[-1]);walk.over(her.turning(t,ELIN,last,near(WATCH,last),11.9,1.,after=cold(her,t,ELIN,WATCH,len(t)-1)),ease(11.75,12.1,t))
    # The strokes take her there. She glides up to the rails and lets her legs sink.
    water=Route((2.20,9.50),(2.42,8.45),(2.15,7.45),(1.90,7.15));swim=her.swim(t,water,travel(t,water.length,(0,.9),(3.2,1.),(4.3,.55),(5.,0)),cycle=1.75,start=.60)
    w=1-ease(4.15,5.25,t);walk.over(swim,w)
    # Water out of her eyes.
    wipe=gate(up+4.95,up+5.25,up+6.9,up+7.3,t);lift=her.clip('80_45',curve(t,(up+5.,.62),(up+5.95,2.2),(up+6.25,2.4),(up+7.2,.62)))
    lift.place(walk.root[:,:2],walk.face);walk.over(lift,.25*wipe,legs=0,pelvis=0,right=wipe,left=0)
    # First the friend at the end of the pier, who is looking past her. Then what is there to look at.
    eyes=passing(t,(0,(.6,7.1,.9)),(up+3.9,(.3,8.4,.6)),(up+5.1,(4.9,11.7,1.6)),(11.7,(.2,13.,1.5)),(12.3,(-4.,10.,1.)),(12.9,HIM),time=.6,arc=(0,0,0))
    # The top tread and the gap behind it are ground too, or her foot dives for the bed of the lake on its way over the edge.
    boards=stage(t>up+3.4)
    def ground(x,y,f=None):z=boards(x,y,f);return np.where((np.zeros(np.shape(x),int) if f is None else np.asarray(f))>(up+4.2)*RATE,np.maximum(z,np.where((np.asarray(x)<1.45)&(np.abs(np.asarray(y)-7.151)<.45),.406,z)),z)
    ground.up=boards.up
    return walk.settle(ground,steps=steps,hands=hands,height=(curve(t,(4.2,-.27),(5.15,.08))+.025*np.sin(2*pi*t/1.75)*w,1-ease(4.95,5.35,t)),
        look=dict(at=eyes,weight=.8*(1-gate(up+3.5,up+3.8,up+4.1,up+4.5,t)),smooth=5),pins=watch().pins(0,len(t)-1)).into(watch(),1.2)

EDGE_=np.array([-.30,6.15]);DOWN=float(towards(SPOT,(-.72,6.10)))     # where she stands before she kneels, and faces
PLACE=(-1.38,5.86,-.05)                         # the water where he went down
def kneeling(t,hold=1.,frame=0):
    """On her knees at the edge, leaning on her left hand. The other rests on her thigh."""
    her=Actor('elin');a=her.waiting(t,EDGE_,DOWN,frame=frame).steady();a.breathe(t,.024,.375);f=way(DOWN)[:2];l=way(DOWN+pi/2)[:2];n=len(t)
    a.turn('chest+',yaw(-.16*np.asarray(hold)+0*t));post=EDGE_+f*.655+l*.20
    return a,[dict(side=1,weight=hold,at=np.r_[post,DECK+.030],finger=[f[0]+.35*l[0],f[1]+.35*l[1],.32],palm=[.32*f[0],.32*f[1],-1],curl=-.12,elbow=[.8,.7,-.2],reach=.97),
        dict(side=-1,weight=hold,frame='thigh_l'[:-1]+'r',at=[.035,-.095,-.27],touch='palm',curl=.35,flex=.9)]
@cache
def peer():
    """She searches the water with her eyes, points down at the place and looks up at the others."""
    t=clock(8)[:240];p=2*pi*t/8;show=gate(1.45,2.05,3.7,4.35,t);jab=gate(2.2,2.38,2.4,2.62,t)+gate(2.75,2.93,2.95,3.2,t)
    eyes=passing(t,(0,(-1.60,5.5,-.1)),(1.7,PLACE),(2.8,(-3.4,4.3,1.1)),(3.9,PLACE),(5.0,(-1.35,6.6,-.1)),(6.3,(-1.15,5.2,-.1)),(7.7,(-1.60,5.5,-.1)),time=.6,arc=(0,0,0))
    def body():
        a,hands=kneeling(t);hands[1]['weight']=1-gate(1.35,1.75,4.0,4.5,t);a.root[:,1]+=.012*np.sin(p);a.turn('chest+',yaw(.05*np.sin(p+1)+.10*show));return a,hands
    rest=dict(still=True,wrap=True,kneel=dict(weight=1.,back=.12),hips=.55,look=dict(at=eyes,weight=.9,smooth=2.5))
    # A straight arm from the shoulder towards the place, and two small jabs with it.
    a,hands=body();shoulder=a.settle(stage(True),hands=hands,**rest).at('upper_r');a,hands=body();to=unit(np.array([-1.75,5.86,.05])-shoulder)
    aim=shoulder+to*(.415+.028*jab)[:,None]+Z*(.004*np.sin(23*p)*show-.02*jab)[:,None]
    hands.append(dict(side=-1,weight=show,at=aim,touch='wrist',curl=.10,reach=None,elbow=[.6,.3,-.7]))
    return a.settle(stage(True),hands=hands,**rest)

def edge():
    """He is gone. She does not believe it, and then she runs to the edge and goes down on her knees."""
    her=Actor('elin');t=clock(9);n=len(t);go=4.45;there=6.75
    way_=Route(ELIN,(.36,7.75),(.20,6.75),EDGE_);begin=cold(her,t,ELIN,WATCH).steady(4)
    # Her arms come loose, she leans towards him and takes half a step.
    begin.over(her.waiting(t,ELIN,WATCH,name='40_10',start=0).steady(4),ease(2.35,3.5,t),legs=0,pelvis=0)
    begin.bow(.13*gate(2.4,3.2,4.4,5.,t),hips=.7);begin.root[:,:2]+=way(WATCH)[:2]*(.055*gate(2.4,3.1,4.3,4.9,t))[:,None];begin.turn('chest+',yaw(.10*gate(3.2,3.8,4.2,4.8,t)))
    a=her.go(t,way_,go,there,'brisk',before=begin,after=her.waiting(t,EDGE_,DOWN,frame=n-1).steady(),ramp=.4)
    softer(a,2.,gate(4.5,4.9,6.4,6.8,t));last,hands=kneeling(t,ease(7.45,8.25,t));a.turn('chest+',yaw(-.16*ease(7.45,8.25,t)))
    eyes=passing(t,(0,HIM),(2.5,(-1.25,5.83,.15)),(3.5,(-1.15,5.83,-.05)),(5.2,(-1.35,5.95,0)),(8.3,(-1.55,5.6,-.1)),time=.8,arc=(0,0,0))
    out=a.settle(stage(True),kneel=dict(r=ease(6.55,7.65,t),l=ease(7.0,8.0,t),back=.12),hands=hands,hips=.55,look=dict(at=eyes,weight=.92,smooth=3),
        pins=watch().pins(0,0))
    return out.after(watch(),.8,0).into(peer(),1.)

EAST=np.array([1.45,5.70]);WEST=-pi/2         # her place on the other side, and facing the pier
def stooped(t,frame=0):
    """In the lake to her waist, turned to the pier and bent down until she sees in under the boards."""
    her=Actor('elin');p=2*pi*t/8;a=her.waiting(t,EAST,WEST,frame=frame,wide=1.5).steady();a.breathe(t,.028,.5)
    up=gate(3.0,3.9,4.4,5.2,t);far=gate(5.5,6.2,6.6,7.4,t);down=.86-.46*up+.10*far
    a.bow(down,hips=.68);a.root[:,0]+=.22*np.sin(down);a.root[:,1]+=.02*np.sin(p);a.turn('chest+',yaw(-.10+.12*np.sin(p+.5)-.14*far)@tip(-.12*(1-up)))
    sweep=np.c_[.82-.10*np.sin(2*p+.4)-.12*far+.12*up,5.85+.13*np.sin(p*2-1.1)+.04*np.sin(3*p),-.30-.07*np.sin(3*p+1)-.05*far+.06*up]
    other=np.c_[.90-.08*np.sin(3*p+2),5.42+.12*np.sin(2*p+2)-.04*np.sin(3*p),-.26-.06*np.sin(2*p)]
    # When she comes up to breathe she takes hold of the boards.
    hold=gate(2.9,3.7,4.4,5.2,t);left=mix(other,np.array([1.0,5.47,.505]),hold[:,None])+np.outer(4*hold*(1-hold),[.16,-.08,.05])
    hands=[dict(side=1,weight=1.,at=left,touch='palm',curl=.2+.1*hold,reach=None,elbow=[.9,.15,-.5]),
        dict(side=-1,weight=1.,at=sweep,touch='palm',curl=.18+.08*np.sin(2*p),reach=None)]
    eyes=passing(t,(0,(.1,5.7,-.12)),(1.7,(.0,6.4,-.12)),(3.5,(.5,3.9,.1)),(4.9,(.1,5.5,-.2)),(6.3,(-.3,6.0,-.2)),(7.8,(.1,5.7,-.12)),time=.7,arc=(0,0,0))
    return a,hands,dict(at=eyes,weight=.9,smooth=3),.07+.05*far
@cache
def search():
    """She looks in under the boards and feels about in the dark there, comes up for a moment and goes on."""
    t=clock(8)[:240];a,hands,look,drop=stooped(t);return a.settle(stage(),still=True,wrap=True,hands=hands,look=look,drop=drop)

def enter():
    """Up from her knees and across the boards. She goes down over the other edge sideways, with her
    hands on it, and stands in the lake with her face to the pier."""
    her=Actor('elin');t=clock(7);n=len(t);a,hands=kneeling(t,1-ease(.35,.85,t));hands=hands[:2]
    way_=Route(EDGE_,(.02,5.88),(.42,5.80),(.74,5.72));first=float(way_.way[0]);last=float(way_.way[-1])
    turn=her.turning(t,EDGE_,DOWN,near(first,DOWN),.72,1.25)
    a.over(her.go(t,way_,1.70,3.30,'brisk',before=turn,ramp=.35),ease(.55,1.1,t));softer(a,2.,gate(1.7,2.,3.2,3.6,t))
    # From here her hands carry her as much as her feet do.
    slide=her.waiting(t,EAST,0.,wide=1.2).steady();w=ease(3.0,3.45,t)
    face=curve(t,(3.2,last),(4.0,.35),(5.1,WEST));hips_=np.stack([curve(t,(3.0,.74),(3.8,.80),(4.35,1.15),(4.65,1.38),(4.95,1.43),(6.6,1.61)),curve(t,(3.0,5.72),(4.3,5.76),(5.4,5.71)),
        curve(t,(3.05,DECK+.80),(3.85,DECK+.34),(4.30,DECK+.10),(4.92,-.34),(5.15,-.38),(5.9,-.24),(6.8,-.24))],1)
    slide.place(hips_[:,:2],face);slide.bow(curve(t,(3.0,.1),(3.8,.62),(4.2,.62),(4.6,.26),(5.3,.25),(6.6,.80)),hips=.6);a.over(slide,w,legs=0,pelvis=w)
    end,late,look,drop=stooped(np.maximum(0,t-7.)+0*t,n-1);a.over(end,ease(5.5,6.7,t))
    on=lambda *k:passing(t,*k,time=.40,arc=(0,0,.01))
    hands+=[dict(side=-1,weight=gate(3.45,4.38,6.0,6.6,t),at=on((0,(.62,5.50,DECK+.022)),(4.80,(.93,5.84,DECK+.03)),(5.25,(1.18,5.92,DECK-.04)),(5.62,(1.16,5.94,-.02)),(6.1,late[1]['at'][-1])),touch='palm',palm=[0,0,-1],finger=[-.8,-.5,0],curl=.12,reach=None,elbow=[.9,.4,-.3]),
        dict(side=1,weight=gate(3.75,4.48,6.1,6.7,t),at=on((0,(.74,5.36,DECK+.022)),(4.80,(.95,5.50,DECK+.03)),(5.75,(1.18,5.47,DECK-.04)),(6.12,(1.16,5.45,-.02)),(6.6,late[0]['at'][-1])),touch='palm',palm=[0,0,-1],finger=[-1,.1,0],curl=.2,reach=None,elbow=[.9,.4,-.3])]
    hands+=[dict(g,weight=g['weight']*ease(5.7,6.6,t)) for g in late]
    feet=[]
    for s,keys in((1,((3.50,None),(3.92,(1.18,5.66,DECK-.02)),(4.45,(1.30,5.62,-.10)),(4.95,(1.347,5.502,-.909)))),(-1,((3.88,None),(4.28,(1.32,5.98,DECK-.06)),(4.72,(1.43,5.93,-.42)),(5.02,(1.302,5.894,-1.019))))):
        # The footprints on the boards stay until the leg goes over the edge.
        J=her.J;spot,h=her.stance(way_.xy[-1],last,s);ball=np.r_[spot+mul(yaw(h),(J['toes'+SIDE[s]]-J['foot'+SIDE[s]])*[1,1,0])[:2],DECK];keys=((keys[0][0],ball),)+keys[1:]
        at=np.stack([curve(t,*[(q,p[c]) for q,p in keys]) for c in range(3)],1);air=gate(keys[0][0],keys[0][0]+.3,4.6,keys[-1][0],t)
        feet.append(dict(side=s,weight=gate(keys[0][0]-.05,keys[0][0]+.05,5.6,6.3,t),at=at,sole=yaw(face+(.33 if s>0 else -.02))@nod(.75*air),knee=way(face)+Z*.2))
    for f in feet:
        s=f['side'];a.hold[s][(t>(3.6 if s>0 else 3.92))&(t<5.5)]=False;a.marks[s]=a.marks[s]+[(round(3.4*RATE),)+her.stance(way_.xy[-1],last,s)]
    eyes=passing(t,(0,(-1.60,5.5,-.1)),(1.0,(-2.4,3.4,.8)),(1.9,(.8,5.7,.4)),(3.3,(1.5,5.3,-.2)),(4.5,(.2,5.4,.4)),(5.9,(.1,5.7,-.12)),time=.6,arc=(0,0,0))
    kneel=dict(l=1-ease(.45,1.25,t),r=1-ease(.15,.95,t),back=.12)
    out=a.settle(stage(t<4.),kneel=kneel,hands=hands,feet=feet,height=(hips_[:,2],w*(1-ease(5.7,6.6,t))),hips=.55,look=dict(at=eyes,weight=.9,smooth=3),drop=drop*ease(5.6,6.6,t),
        pins=dict(peer().pins(0,0)))
    return out.after(peer(),.5,0).into(search(),.9)

ALONE=np.array([-2.0,3.8]);INWARD=-.12          # where she stops, and faces the shore
PALM=np.array([.035,-.425,1.195])               # her right hand in front of her, counted from her chest and mirrored by itself
def beheld(t,still=1.):
    """Goals for a hand held out in front of her. It turns a little, and the fingers never quite close."""
    p=2*pi*np.asarray(t,float)/8;turn=.16*np.sin(p)+.07*np.sin(3*p+1);n=len(p)
    finger=np.c_[.30-.10*np.sin(p+.7),-.66+0*p,.60+.08*np.sin(2*p)];palm=np.c_[.25-turn,.62+.10*np.sin(p+2),.74+0*p]
    return dict(side=-1,frame='chest',at=PALM+np.c_[.008*np.sin(2*p+1),.006*np.sin(p),.010*np.sin(p+.4)+.004*np.sin(3*p)],finger=finger,palm=palm,touch='palm',curl=-.05+.06*np.sin(p-.6)+.03*np.sin(3*p),reach=None,elbow=[.35,.25,-1.])
def alone(t,frame=0):
    """Knee-deep, with the weight on one leg. She breathes hard at first."""
    her=Actor('elin');a=her.waiting(t,ALONE,INWARD,frame=frame,wide=1.25,sway=.6).steady();a.bow(.05,hips=.3);return a
GAZE=dict(weight=.95,smooth=4,live=.3)
def palm_of(a_hand,t):
    """Where that hand is, for her eyes, close enough before she is settled."""
    f=way(INWARD);l=way(INWARD+pi/2);z=float(Bed.height(*ALONE));return np.r_[ALONE,z]+f*.47-l*.03+Z*1.14
@cache
def hand():
    """She looks at her hand. Nothing else moves her."""
    t=clock(8)[:240];a=alone(clock(9.5)).looped(240);a.breathe(t,.020,.375)
    return a.settle(stage(),still=True,wrap=True,hands=[dict(beheld(t),weight=1.)],look=dict(at=palm_of(0,t),**GAZE))

def fallback():
    """She pushes at his feet. They slip away from her, she wades on, slows down and stops, and forgets
    the others. Then she lifts one hand out of the water, with the fingers apart, and looks at it."""
    her=Actor('elin');t=clock(FOUND);n=len(t);l,r=feet(t);mid=.5*(l+r);xy,h=hips(t);back_=-way(h)[:,:2];gone=LOOSE+.25
    # Her way is that of his feet, a step behind, until she loses them.
    push=mid[:,:2]+back_*.52;i=round(gone*RATE);v=np.linalg.norm(np.diff(push[:i],axis=0),axis=1).mean()*RATE
    way_=Route(push[0],push[i//2],push[i],(-2.13,4.12),ALONE);s=np.array([way_.s[np.linalg.norm(way_.xy-q,axis=1).argmin()] for q in push[:i+1]]);left_=way_.length-s[-1]
    # From there her speed dies away, unevenly: one more try, and then no more.
    u=t[i:]-t[i];pace=curve(u,(0,1.),(.7,.62),(1.25,.80),(1.9,.45),(7.5-t[i],0));d=np.r_[0,np.cumsum(.5*(pace[1:]+pace[:-1]))];dist=np.maximum.accumulate(np.r_[s[:-1],s[-1]+d*left_/d[-1]]);dist-=dist[0];dist*=way_.length/dist[-1]
    a=her.waiting(t,push[0],float(way_.way[0]),wide=1.3);walk=her.walk(t,way_,soft(dist,3),'slow',stride=.72);end=alone(t,n-1)
    a.over(walk,ease(START-.1,START+.4,t)).over(end,ease(6.95,7.65,t));soft_=1-ease(6.8,7.6,t);tired=gate(0,.1,7.,11,t)
    # At first her face is in the water, looking along him towards his collar.
    deep=-Bed.height(*a.root[:,:2].T);low=1-ease(LOOSE-.1,LOOSE+1.5,t);dip=1-ease(1.5,2.8,t);a.bow(np.interp(deep,[.5,.7,.9,1.1],[.92,.80,.58,.40])*low+.10*soft_,hips=.6);a.root[:,:2]+=back_*(.10*low)[:,None];a.breathe(t,.030*np.maximum(.4,tired),.62)
    for s_ in(-1,1):a.hold[s_][t<START]=True
    hands=[]
    for s_,foot,late in((1,l,.40),(-1,r,0.)):
        # Under his heels. One hand loses hold before the other, and they come after him empty.
        grip=foot+np.c_[back_*.045,np.full(n,-.055)];off=1-ease(LOOSE+late-.12,LOOSE+late+.35,t)
        hands.append(dict(side=s_,weight=off,at=grip,touch='palm',curl=.55,reach=None))
        # Wading, the hands lie out on the water.
        z=np.maximum(deep+.03,.75);w=(1-off)*(1-ease(7.4,8.3,t) if s_>0 else 1-ease(7.9,8.7,t))
        hands.append(dict(side=s_,weight=w,frame='heading',at=np.c_[.33+.03*np.sin(2.6*t),-.26+.07*np.sin(3.1*t+s_*1.3),z],touch='palm',curl=.25,reach=None))
    show=ease(8.35,9.75,t);held=beheld(t-FOUND);rise=np.c_[.05*(1-show),.05*(1-show),-.30*(1-show)]
    hands.append(dict(held,at=held['at']+rise,curl=held['curl']+.35*(1-ease(8.9,10.2,t)),weight=ease(8.05,8.95,t)))
    down=np.r_[ALONE+way(INWARD)[:2]*.40-way(INWARD+pi/2)[:2]*.10,-.02]
    eyes=mix(mid,point(carried(),'chest',t),.35*ease(1,3,t)[:,None]);eyes=mix(eyes,down,ease(5.6,7.4,t)[:,None]);eyes=mix(eyes,palm_of(0,t),ease(8.3,9.7,t)[:,None])
    out=a.settle(stage(),hands=hands,hips=.55,look=dict(at=eyes,**{**GAZE,'live':mix(.8,.3,ease(6,8,t))}),drop=.05*soft_+.05*low+.10*dip,pins=hand().pins(0,n-1))
    return out.into(hand(),1.2)

SHORE=np.array([-2.75,1.75]);ASTRAY=1.20         # at the edge of the lake, away from the others, facing the pier
YOU=(-.60,2.20,1.85)
def rubbing(t):
    """Her thumb goes over the fingers, as if something were still there. Then it stops, and she looks."""
    p=2*pi*np.asarray(t,float)/10;busy=1-gate(5.6,6.3,8.0,8.8,np.asarray(t,float)%10);n=len(p);rub=np.sin(2*pi*1.3*np.asarray(t,float))*busy
    finger=np.c_[-.52+.05*np.sin(p),-.62+0*p,.36+.05*np.sin(2*p)+.03*rub];palm=np.c_[-.42+.10*np.sin(p+1)+.05*rub,.35+0*p,.82-.18*busy]
    return dict(side=-1,frame='chest',at=np.array([.05,-.30,1.165])+np.c_[.006*np.sin(p),.004*np.sin(2*p)+.004*rub,.008*np.sin(p+2)],finger=finger,palm=palm,touch='palm',curl=.10+.36*busy+.10*rub,reach=None,elbow=[.35,.25,-1.])
def ashore(t,look,palm=1.,frame=0):
    """Dripping at the edge of the lake, her left arm round herself."""
    her=Actor('elin');n=len(t);a=her.waiting(t,SHORE,ASTRAY,start=3.1,frame=frame,wide=.9,sway=.8).steady();a.bow(.07,hips=.2)
    round_=dict(side=1,weight=1.,frame='chest',at=[-.075,-.135,1.045],finger=[-.95,.05,.12],palm=[.05,1,.05],touch='palm',curl=.22,reach=None,elbow=[.8,.1,-.7])
    return a,[dict(rubbing(t),weight=palm),round_]
@cache
def shore():
    """By herself, with her back to the others, and her hand again."""
    t=clock(10)[:300];p=2*pi*t/10;a,hands=ashore(clock(11.5),None);a=a.looped(300);_,hands=ashore(t,None);a.breathe(t,.022,.4)
    # A shiver goes through her now and then.
    a.turn('chest+',yaw(.012*np.sin(2*pi*7*t)*gate(4.3,4.6,5.0,5.5,t)))
    z=float(Bed.height(*SHORE));mine=np.r_[SHORE,z]+way(ASTRAY)*.36-way(ASTRAY+pi/2)*.04+Z*1.12
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=mine,weight=.95,smooth=4,live=.3))
def lookup():
    """She hears her name. The fingers stop first, and then she looks up."""
    t=clock(3);still=np.minimum(t,.35+.25*np.tanh(np.maximum(0,t-.35)/.25));a,_=ashore(t,None);_,hands=ashore(still,None);k=ease(1.2,2.5,t);a.breathe(t,.022,.4)
    hands[0]['curl']=hands[0]['curl']+.22*k;hands[0]['at']=hands[0]['at']+np.outer(k,[0,.05,-.05]);a.turn('chest+',yaw(.14*ease(.8,2.2,t)))
    z=float(Bed.height(*SHORE));mine=np.r_[SHORE,z]+way(ASTRAY)*.36-way(ASTRAY+pi/2)*.04+Z*1.12
    first=shore();return a.settle(stage(),still=True,hands=hands,look=dict(at=passing(t,(0,mine),(1.95,YOU),time=1.25,arc=(0,0,.0)),weight=.95,smooth=3,live=.3),pins=first.pins(0,0)).after(first,.7,0)

ACTS={'elin.climb':(False,climb),'elin.watch':(True,watch),'elin.edge':(False,edge),'elin.peer':(True,peer),'elin.enter':(False,enter),'elin.search':(True,search),
    'elin.fallback':(False,fallback),'elin.hand':(True,hand),'elin.shore':(True,shore),'elin.lookup':(False,lookup)}
