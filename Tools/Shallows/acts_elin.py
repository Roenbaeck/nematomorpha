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
PALM=np.array([.040,-.395,1.120])               # her right hand, held in front of her, counted from her chest and mirrored by itself
FREE=LOOSE+.62                                  # he is pulled away from her, and what she held on to comes with her hand
RAISE,OPEN,FLINCH,SHAKE,CLEAN,BRUSH=7.0,8.05,9.95,10.38,11.65,12.2   # her closed hand comes up, opens, is thrust away, shaken, still again, and brushed
SHUT=.80                                        # as far as the fingers bend. Beyond that the little finger breaks out of the fist.
def beheld(t,still=1.):
    """Goals for her right hand, open in front of her. It turns a little, and the fingers never quite close."""
    p=2*pi*np.asarray(t,float)/8;turn=.16*np.sin(p)+.07*np.sin(3*p+1);n=len(p)
    finger=np.c_[.10-.10*np.sin(p+.7),-.86+0*p,.34+.08*np.sin(2*p)];palm=np.c_[-.25-turn,.42+.10*np.sin(p+2),.84+0*p]
    return dict(side=-1,frame='chest',at=PALM+np.c_[.008*np.sin(2*p+1),.006*np.sin(p),.010*np.sin(p+.4)+.004*np.sin(3*p)],finger=finger,palm=palm,touch='palm',curl=.02+.06*np.sin(p-.6)+.03*np.sin(3*p),reach=None,elbow=[.35,.25,-1.])
def held(right,**more):
    """Goals for the left hand under the right one, round its wrist. `right` holds goals for the right hand."""
    at=np.asarray(right['at'],float);wrist=at-unit(np.asarray(right['finger'],float))*.095
    return dict(dict(side=1,frame='chest',at=wrist*[-1,1,1]+[.012,.006,-.045],finger=[-.86,-.42,.10],palm=[.10,-.12,.95],touch='palm',curl=.62,reach=None,elbow=[.6,.2,-.9]),**more)
def caught(t):
    """Goals for her right hand from the moment he is gone. Something has stayed in it. She lifts it
    closed, opens it slowly, feels it move, flings it away and shakes it. Nothing is there."""
    t=np.asarray(t,float);n=len(t);k=ease(FLINCH,FLINCH+.34,t);q=np.clip((t-SHAKE)/(CLEAN-SHAKE),0,1)
    # Four throws from the elbow, each weaker than the one before. Down is quicker than up.
    turn=2*pi*3.75*q**.92;throw=np.sin(turn+.45*np.sin(turn))*(1-q)**.5*ease(SHAKE-.06,SHAKE+.08,t)*(1-ease(CLEAN-.12,CLEAN,t))
    close=np.array([.035,-.330,1.190]);out=np.array([.200,-.455,.955])
    lift=ease(RAISE,RAISE+1.05,t);near_=ease(OPEN+.6,OPEN+1.6,t);wince=gate(FLINCH-.13,FLINCH-.04,FLINCH,FLINCH+.12,t)
    at=close+np.outer(1-lift,[.08,-.08,-.36])+np.outer(near_,[0,.015,.015])+np.outer(wince,[0,.02,.012]);at=mix(at,out,k[:,None])+np.outer(throw,[.03,-.045,-.165])
    # The palm turns down by way of the midline, with the thumb on top, the only way a wrist goes.
    over=ease(FLINCH+.16,FLINCH+.52,t);row=lambda v:np.tile(np.array(v,float),(n,1));three=lambda a,b,c:mix(mix(row(a),row(b),k[:,None]),row(c),over[:,None])
    finger=three([-.02,-.92,.30],[-.05,-.90,-.20],[-.06,-.72,-.62])+np.outer(throw,[.04,.30,-.80])
    palm=three([-.35,.36,.84],[-.95,.05,.10],[-.50,.35,-.65])+np.outer(throw,[0,-.55,-.10])
    # The closed hand comes up with the knuckles on top, and turns over as it opens.
    shut=(1-ease(OPEN+.30,OPEN+1.35,t))[:,None];finger=mix(finger,np.array([-.30,-.94,.10]),shut);palm=mix(palm,np.array([-.45,.10,-.86]),shut)
    curl=curve(t,(OPEN,SHUT),(OPEN+.45,.66),(OPEN+.72,.62),(OPEN+1.45,.24),(OPEN+1.65,.16),(FLINCH-.13,.14),(FLINCH-.03,.46),(FLINCH+.20,-.10),(SHAKE,0),(CLEAN,.04))+.10*np.maximum(0,-throw)
    return dict(side=-1,frame='chest',at=at,finger=finger,palm=palm,touch='palm',curl=curl,reach=None,elbow=[.45,.25,-1.])
def brushing(t,right):
    """The left hand sweeps over the right palm, from the wrist and out over the fingers, twice."""
    t=np.asarray(t,float);s=ease(BRUSH+.05,BRUSH+.27,t)-ease(BRUSH+.30,BRUSH+.48,t)+ease(BRUSH+.50,BRUSH+.74,t);off=gate(BRUSH+.25,BRUSH+.33,BRUSH+.42,BRUSH+.50,t)
    ahead=unit(np.asarray(right['finger'],float))*[-1,1,1];at=np.asarray(right['at'],float)*[-1,1,1]+ahead*(-.045+.155*s)[:,None]+np.outer(1+1.6*off,[.012,0,.030])
    return dict(side=1,frame='chest',weight=gate(BRUSH-.40,BRUSH,BRUSH+.72,BRUSH+1.0,t),at=at,finger=[-.88,-.42,-.10],palm=[-.10,.05,-.95],touch='palm',curl=.12,reach=None,elbow=[.8,.2,-.6])
def alone(t,frame=0):
    """Knee-deep, with the weight on one leg. She breathes hard at first."""
    her=Actor('elin');a=her.waiting(t,ALONE,INWARD,frame=frame,wide=1.25,sway=.6).steady();a.bow(.05,hips=.3);return a
GAZE=dict(weight=.95,smooth=4,live=.3)
def palm_of(a_hand,t):
    """Where that hand is, for her eyes, close enough before she is settled."""
    f=way(INWARD);l=way(INWARD+pi/2);z=float(Bed.height(*ALONE));x,y,h=np.moveaxis(np.asarray(a_hand if np.ndim(a_hand) else PALM,float),-1,0)
    return np.r_[ALONE,z]+np.multiply.outer(.045-y,f)-np.multiply.outer(x,l)+np.multiply.outer(h-.055,Z)
@cache
def hand():
    """She has hold of her own wrist and looks at that hand. Nothing else moves her."""
    t=clock(8)[:240];a=alone(clock(9.5)).looped(240);a.breathe(t,.020,.375)
    mine=beheld(t);return a.settle(stage(),still=True,wrap=True,hands=[dict(mine,weight=1.),held(mine,weight=1.)],look=dict(at=palm_of(0,t),**GAZE))

def fallback():
    """She pushes at his feet. They slip away from her, she wades on, slows down and stops, and forgets
    the others. Her right hand has stayed closed around something. She raises it, opens it, starts
    back, shakes it and brushes it off, but the hand still feels it."""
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
        # The right one is drawn after him a little longer, closed, and then comes free.
        tow=ease(LOOSE-.15,LOOSE+.35,t)*(s_<0);grip=foot+np.c_[back_*(.045+.13*tow)[:,None],-.055+.02*tow];off=1-(ease(LOOSE+late-.12,LOOSE+late+.35,t) if s_>0 else ease(FREE-.03,FREE+.30,t))
        hands.append(dict(side=s_,weight=off,at=grip,touch='palm',curl=.55 if s_>0 else .55+(SHUT-.55)*ease(LOOSE-.7,LOOSE,t),reach=None))
        # Wading, the hands lie out on the water.
        z=np.maximum(deep+.03,.75);w=(1-off)*(1-ease(RAISE+.15,RAISE+.95,t) if s_>0 else 1-ease(RAISE,RAISE+.7,t))
        # The right one stays closed, held low in front of her.
        hands.append(dict(side=s_,weight=w,frame='heading',at=np.c_[.33+.03*np.sin(2.6*t),-.26+.07*np.sin(3.1*t+s_*1.3),z] if s_>0 else np.c_[.36+.02*np.sin(2.6*t),-.22+.04*np.sin(3.1*t-1.3),deep+.12],touch='palm',curl=.25 if s_>0 else SHUT,reach=None,**({} if s_>0 else dict(finger=[-.12,-.62,-.78],palm=[-.35,.70,-.60]))))
    mine=caught(t);after=beheld(t-FOUND);last_=ease(CLEAN-.05,CLEAN+.45,t);hands.append(dict(mine,weight=ease(RAISE,RAISE+.7,t)*(1-last_)));hands.append(dict(after,weight=last_))
    hands.append(held(mine,weight=ease(RAISE+.2,RAISE+1.05,t)*(1-ease(FLINCH-.02,FLINCH+.22,t))));hands.append(brushing(t,after));hands.append(held(after,weight=ease(BRUSH+.72,BRUSH+1.15,t)))
    # What she held on to gives way, and she sways back. Later she starts back from her own hand, and the other arm goes out for balance.
    give=gate(FREE,FREE+.22,FREE+.30,FREE+1.1,t);start=ease(FLINCH+.02,FLINCH+.42,t)*(1-.8*ease(FLINCH+.6,CLEAN+.3,t));lean=ease(OPEN+.2,OPEN+1.5,t)*(1-ease(FLINCH-.02,FLINCH+.25,t))
    a.bow(.13*lean-.19*start-.07*give,hips=.35);a.turn('chest+',yaw(.20*start));a.root[:,:2]+=back_[-1]*(.080*soft(start,2)+.03*soft(give,2))[:,None]
    hands.append(dict(side=1,weight=.8*start*(1-ease(BRUSH-.5,BRUSH-.1,t)),frame='chest',at=[.40,-.18,.98],touch='palm',curl=.12,reach=None))
    # Her eyes: his feet, then after him, her closed hand, what lies in it, him again up on the sand, and her hand.
    him=point(carried(),'chest',t);eyes=mix(mid,him,(.35*ease(1,3,t)+.65*ease(LOOSE+.2,LOOSE+1.1,t))[:,None]);eyes=mix(eyes,palm_of(mix(mine['at'],after['at'],last_[:,None]),t),ease(RAISE-.25,RAISE+.65,t)[:,None])
    eyes=mix(eyes,him,gate(CLEAN-.30,CLEAN+.05,CLEAN+.40,CLEAN+.75,t)[:,None])
    out=a.settle(stage(),hands=hands,hips=.55,look=dict(at=eyes,**{**GAZE,'live':mix(.8,.3,ease(6,8,t))}),drop=.05*soft_+.05*low+.10*dip,pins=hand().pins(0,n-1))
    return out.into(hand(),.9)

SHORE=np.array([-2.75,1.75]);ASTRAY=1.20         # at the edge of the lake, away from the others, facing the pier
YOU=(-.60,2.20,1.85)
def busy(t):return 1-gate(3.5,4.3,8.5,9.5,np.asarray(t,float)%10)
def rubbing(t):
    """Her right hand, open in front of her."""
    p=2*pi*np.asarray(t,float)/10
    return dict(side=-1,frame='chest',at=np.array([.035,-.315,1.135])+np.c_[.006*np.sin(p),.004*np.sin(2*p),.008*np.sin(p+2)],finger=np.c_[-.20+.05*np.sin(p),-.88+0*p,.28+.05*np.sin(2*p)],
        palm=np.c_[-.30+.10*np.sin(p+1),.36+0*p,.84+0*p],touch='palm',curl=.12+.06*np.sin(p-.6),reach=None,elbow=[.35,.25,-1.])
def stroking(t,right):
    """The left hand rubs the palm of the right one, nine times in ten seconds, as if something were still there."""
    s_=np.sin(2*pi*.9*np.asarray(t,float));ahead=unit(np.asarray(right['finger'],float))*[-1,1,1]
    at=np.asarray(right['at'],float)*[-1,1,1]+ahead*(.035+.042*s_)[:,None]+[.010,0,.030]
    return dict(side=1,frame='chest',at=at,finger=[-.88,-.42,-.10],palm=[-.10,.05,-.95],touch='palm',curl=.12+.06*s_,reach=None,elbow=[.8,.2,-.6])
def wiping(t):
    """Twice, hard, down her thigh. When she looks again it is still there."""
    t=np.asarray(t,float)%10;down=ease(5.75,6.20,t)-ease(6.24,6.52,t)+ease(6.55,7.05,t);off=gate(6.20,6.34,6.42,6.55,t)
    return dict(side=-1,weight=gate(5.15,5.72,7.1,8.0,t),frame='pelvis',at=thigh(down,off),finger=[.02,-.12,-.99],palm=[-.35,.92,-.05],touch='palm',curl=.0,reach=.985,face=0,elbow=[.8,.5,-.4])
def thigh(down,off=0.):
    """Where the palm lies on her right thigh, from the hip (0) and down (1)."""
    down=np.asarray(down,float);return np.c_[.145+.010*down+.02*off,-.118-.012*down-.045*off,.850-.185*down]
def ashore(t,look,palm=1.,frame=0):
    """Dripping at the edge of the lake, her left arm round herself."""
    her=Actor('elin');n=len(t);a=her.waiting(t,SHORE,ASTRAY,start=3.1,frame=frame,wide=.9,sway=.8).steady();a.bow(.07,hips=.2)
    round_=dict(side=1,weight=1.,frame='chest',at=[-.075,-.135,1.045],finger=[-.95,.05,.12],palm=[.05,1,.05],touch='palm',curl=.22,reach=None,elbow=[.8,.1,-.7])
    rub,wipe=rubbing(t),wiping(t);w=busy(t);return a,[dict(rub,weight=palm*(1-wipe['weight'])),wipe,dict(round_,weight=1-w),dict(stroking(t,rub),weight=w)]
@cache
def shore():
    """By herself, with her back to the others. She rubs her hand, looks, wipes it on her leg and looks again."""
    t=clock(10)[:300];p=2*pi*t/10;a,hands=ashore(clock(11.5),None);a=a.looped(300);_,hands=ashore(t,None);a.breathe(t,.022,.4)
    # A shiver goes through her now and then.
    a.turn('chest+',yaw(.012*np.sin(2*pi*7*t)*gate(4.3,4.6,5.0,5.5,t)))
    z=float(Bed.height(*SHORE));mine=np.r_[SHORE,z]+way(ASTRAY)*.36-way(ASTRAY+pi/2)*.04+Z*1.12
    leg=np.r_[SHORE,z]+way(ASTRAY)*.24-way(ASTRAY+pi/2)*.16+Z*.75;a.bow(.10*hands[1]['weight'],hips=.6)
    return a.settle(stage(),still=True,wrap=True,hands=hands,look=dict(at=mix(np.tile(mine,(300,1)),leg,.7*gate(5.35,5.9,6.9,7.6,t)[:,None]),weight=.95,smooth=4,live=.3))
def lookup():
    """She wipes the hand on her leg once more, hears her name and stops with it pressed there. Then she looks up."""
    t=clock(3);still=np.minimum(t,.35+.25*np.tanh(np.maximum(0,t-.35)/.25));a,_=ashore(t,None);_,hands=ashore(still,None);a.breathe(t,.022,.4)
    down=ease(.62,1.12,t);on=ease(.05,.62,t);wipe=dict(wiping(t),weight=on);wipe['at']=thigh(.9*down);wipe['curl']=.0;hands[2]['weight']=np.maximum(hands[2]['weight'],on);hands[3]['weight']=hands[3]['weight']*(1-on)
    hands[0]['weight']=1-on;hands[1]=wipe;a.bow(.10*on*(1-.6*ease(1.3,2.4,t)),hips=.6);a.turn('chest+',yaw(.14*ease(.9,2.2,t)))
    z=float(Bed.height(*SHORE));mine=np.r_[SHORE,z]+way(ASTRAY)*.36-way(ASTRAY+pi/2)*.04+Z*1.12;leg=np.r_[SHORE,z]+way(ASTRAY)*.24-way(ASTRAY+pi/2)*.16+Z*.75
    first=shore();return a.settle(stage(),still=True,hands=hands,look=dict(at=passing(t,(0,mine),(.55,mix(mine,leg,.7)),(2.0,YOU),time=1.1,arc=(0,0,.0)),weight=.95,smooth=3,live=.3),pins=first.pins(0,0)).after(first,.4,0)

ACTS={'elin.climb':(False,climb),'elin.watch':(True,watch),'elin.edge':(False,edge),'elin.peer':(True,peer),'elin.enter':(False,enter),'elin.search':(True,search),
    'elin.fallback':(False,fallback),'elin.hand':(True,hand),'elin.shore':(True,shore),'elin.lookup':(False,lookup)}
