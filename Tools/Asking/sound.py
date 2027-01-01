"""Build the sounds of "Something to ask them": a car that drives off, two people on a stone wall, a phone, a tobacco tin.

Almost everything here is smaller than a hand. Cloth, steps, wood, tin and the finishing come from the scenes
before (Tools/Closing/sound.py and those it takes from), and what a phone's loudspeaker does from voices.py beside
this file. The engine is made stroke by stroke: four cylinders that do not pull alike, a pipe that has gone thin,
and what the distance and the trees leave of them.

    python sound.py [name ...]        writes Stage/Asking/<name>.m4a and prints its level
    python sound.py check             measures the finished files
    python sound.py look [name ...]   draws them, in work/tmp/asking/voice/sound

Rummage takes its times from `maj.tin` in Hands.json, where the tin and its lid are in every picture. Run it
again when acts.py has written another. Until there is one it keeps to the times in README.md.
"""
from pathlib import Path
import importlib.util,json,os,sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
work=root/'work/tmp/asking/voice/sound';stage=root/'Sources/Kitchen/Stage/Asking'
work.mkdir(parents=True,exist_ok=True)
import numpy as np
from scipy.signal import fftconvolve,lfilter
def beside(name,path):
    spec=importlib.util.spec_from_file_location(name,path);it=importlib.util.module_from_spec(spec);spec.loader.exec_module(it);return it
k=beside('kiosk',root/'Tools/Closing/sound.py');os.environ['TMPDIR']=str(work.parent/'tmp')
s,e,w=k.s,k.e,k.w;e.work,e.stage=work,stage
globals().update({n:getattr(k,n) for n in 'hz times smooth band noise drift fade pitch Bed trees fabric bow flop finish struck stones groan rattle room even sounding grain frame knocked paper grass CHEST'.split()})
rng=e.rng

# The car, fifteen metres away behind us and to the left. Nobody looks round.
def engine(rpm,load):
    """Four cylinders, each with its own strength, through an old exhaust. `rpm` and `load` are curves."""
    n=len(rpm);turns=np.cumsum(rpm)/60/hz;stroke=np.floor(turns*2).astype(int);u=(turns*2)%1;own=np.array([1,.80,.93,.70])[stroke%4]*rng.uniform(.86,1.12,stroke[-1]+2)[stroke]
    bang=own*np.exp(-u*7.5)*(1-np.exp(-u*60));bang-=np.mean(bang);pipe=sum(a*even(sounding(bang,[(f,1,q)])) for f,a,q in [(61,.30,60),(104,.62,75),(157,.85,90),(243,.80,120),(398,.55,160),(642,.34,230),(1010,.17,320)])
    rasp=noise(n/hz,350,2600,1)[:n]*own*np.exp(-u*5)*.5;tappets=noise(n/hz,1500,5200,1)[:n]*np.exp(-((turns*4)%1)*9)*.16;fan=noise(n/hz,180,900,1)[:n]*.22
    return even(band(pipe,82,None))*(.55+.45*load)+(rasp*(.25+.9*load)+tappets+fan*rpm/1500)*.42
def away():
    """It turns over, catches, idles while somebody finds first gear, and takes the freezer with it over the roots
    and up the road. After eleven seconds there is only the wood."""
    d=16;t=times(d);n=len(t);b=Bed(d)
    # The starter: a whine that sinks every time a cylinder is pressed together, for a second and a bit.
    on=smooth(t,.16,.19)*(1-smooth(t,1.30,1.42));press=1-.30*np.maximum(0,np.sin(2*np.pi*np.cumsum(7.2+2.6*smooth(t,.2,1.3))/hz))**2
    whine=2*np.pi*np.cumsum(305*press*(1+.10*smooth(t,.2,1.3)))/hz;starter=(np.sin(whine)*.30+np.sin(2*whine+.7)*.34+np.sin(3*whine+1.9)*.16+noise(d,250,1900,1)[:n]*.35)*press**2*on
    rpm=np.interp(t,[0,1.18,1.36,1.62,2.1,2.7,3.5,3.95,4.3,5.6,7.1,7.42,7.75,9.6,12.5,16],[240,300,900,1750,1080,860,840,1250,1080,1500,2250,1500,1330,1750,2150,2200])*(1+.018*drift(d,5,-1,1)[:n]+.022*drift(d,14,-1,1)[:n]*(1-smooth(t,3.4,4.2)))
    load=np.interp(t,[0,1.3,1.55,2.1,3.5,3.9,4.4,7.05,7.2,7.6,7.9,13,16],[0,.2,.8,.15,.10,.55,.9,.85,.05,.10,.9,.8,.7]);run=smooth(t,1.22,1.50)
    car=engine(rpm,load)*run*(.30+.75*load)+starter*.80
    # How far away it is, and what the wood in between leaves of it.
    far=np.interp(t,[0,3.9,5.5,7.2,9,11,13,16],[15,15,17,22,33,50,70,104]);near=15/far;shade=smooth(far,24,60)
    def there(x,g=1):
        dull=band(x,None,560,1)*shade+band(x,None,2800,1)*(1-shade);return dull*near**1.15*g*(1-.35*shade)*(1-.45*smooth(far,62,100))*(1-.25*shade*drift(d,.9)[:n])
    b.lay(there(car,.26),0,1,-.52)
    # Tyres on needles, and from the seventh second on gravel.
    v=np.interp(t,[0,3.85,4.6,6.9,7.6,10,16],[0,0,1.1,2.6,2.7,5.2,7]);go=np.minimum(1,v/2.6);road=smooth(t,6.2,7.4)
    b.lay(there((noise(d,220,1600,1)[:n]*.06*(1-road)+(stones(d,go*900,700,3600)[:n]*.75+noise(d,300,2600,1)[:n]*.14)*road*(.6+.4*drift(d,9)[:n]))*go,1.1),0,1,-.50)
    # The trailer goes over the roots one wheel at a time. The freezer leans in its straps, and dry iron complains.
    lay=lambda x,at,g:b.lay(band(x,None,float(np.interp(np.interp(at,t,far),[15,30,70],[3400,1500,600])),1),at,g*float(np.interp(at,t,near))**1.15,-.52)
    lay(struck(.3,[(212,.4,40),(371,.4,50),(655,.25,70)],.10,300,2600,130,800),3.83,.7)                        # the coupling takes the pull
    for at,g in [(4.62,.8),(4.86,.5),(5.31,1),(5.58,.65),(6.12,.75),(6.33,.4),(7.02,.55),(8.1,.4),(8.45,.3),(9.6,.35)]:
        lay(struck(.5,[(62,.4,16),(94,.5,20),(141,.5,27),(223,.38,38),(377,.22,52)],.05,160,1300,70,260),at,1.5*g);lay(struck(.4,CHEST,.09,200,1900,90,450),at+.03,1.1*g);lay(rattle(.35,4),at+.05,.42*g)
        q=times(.55);lay(fade(groan(.55,np.sin(np.pi*q/.55)**1.5*g,18,40,((388,1,.986),(631,.7,.982),(1015,.35,.972))),.05,.15),at+rng.uniform(.10,.22),1.5*g)
    finish('Away',e.around(b,.16),-31,.35,(.02,1.6))

# On the wall.
def denim(d,go,grit=1):
    """Jeans that are drawn over rough stone."""
    n=len(times(d));go=np.asarray(go,float)[:n];return fabric(go,.8,.55,.3)[:n]+(noise(d,700,4200,1)[:n]*(.25+.75*drift(d,48)[:n])*.10+stones(d,go*140,1800,5600)[:n]*.35)*go*grit
def heel(force=1):
    q=times(.2);return fade(noise(.2,220,2300)*np.exp(-q*62)*.40+np.sin(2*np.pi*118*q)*np.exp(-q*40)*.18,.002,.06)*force
def palm(force=1):
    q=times(.12);return fade(noise(.12,200,1900)*np.exp(-q*75)*.55+np.sin(2*np.pi*165*q)*np.exp(-q*60)*.16,.0015,.04)*force
def sit():
    """A hand on the stone, down, and both legs over the wall. The heels find it one after the other."""
    d=1.2;t=times(d);b=Bed(d);b.lay(palm(.8),.004,.8,.20);b.lay(denim(d,bow(t,(0,.05),(.10,.35),(.24,.85),(.34,.30),(.46,.60),(.62,.75),(.76,.25),(.95,.08),(1.2,0))),0,.8,0);b.lay(flop(1.1,78),.235,1,0)
    b.lay(heel(.55),.80,.9,.10);b.lay(heel(.35),.965,.9,-.08);finish('Sit',trees(b.x,.02),-31,.4,(.002,.12))
def rise():
    """Two hands push off, the legs come round, and the shoes take the weight on the grass."""
    d=1.2;t=times(d);b=Bed(d);b.lay(palm(.55),.004,.8,.20);b.lay(palm(.4),.055,.8,-.2);b.lay(denim(d,bow(t,(0,.12),(.12,.55),(.30,.80),(.44,.35),(.58,.45),(.72,.12),(1.2,0))),0,.8,0)
    b.lay(grass(.8),.44,1,.08);b.lay(grass(1),.70,1,-.07);b.lay(e.rub(.25),.86,.6,0);finish('Rise',trees(b.x,.02),-31,.4,(.002,.12))
SHELL=[(1460,.30,95),(2380,.34,120),(3720,.24,160),(5350,.14,220)]                 # glass and aluminium with a battery in between: stiff, and dead at once
def lay():
    """The lower edge first, then the whole back, and a finger lets go of it."""
    d=.55;b=Bed(d);case=lambda g:struck(.12,[(318,.40,70),(545,.42,85),(910,.30,105)],.12,500,3800,210,1500)*g+struck(.12,SHELL,.05,1500,7000,330,3400)*g*.42
    b.lay(case(.65),.003,.6,-.04);q=times(.09);b.lay(fade(noise(.09,900,5200,1)*np.sin(np.pi*q/.09)**2*.06*(.3+.7*drift(.09,120)),.004,.03),.03,.7,0);b.lay(case(1),.098,.6,.02);b.lay(case(.30),.121,.6,.04);b.lay(e.rub(.16)*.35,.25,.6,.1)
    finish('Lay',b.x,-31,.4,(.001,.1))
def touch():
    """The soft end of a finger on glass. One hears the phone more than the finger."""
    d=.20;b=Bed(d);b.lay(band(struck(.12,[(196,.45,75),(342,.40,90),(610,.20,120),(1240,.07,170)],.05,300,2400,230,650),None,3200,1),.003,.6,0);b.lay(struck(.05,[(420,.2,140),(760,.12,170)],.05,500,2600,300,900)*.14,.082,.6,0)
    finish('Touch',b.x,-33,.12,(.001,.06))
def flick():
    """The sleeve goes with the arm, the fingers last. Nothing falls off."""
    d=.62;t=times(d);b=Bed(d);b.lay(fabric(bow(t,(0,.08),(.08,.35),(.17,1),(.23,.45),(.34,.30),(.46,.10),(.62,0)),.5,.6,.35),0,.9,.10)
    air=np.exp(-((t-.195)/.030)**2)+.35*np.exp(-((t-.30)/.05)**2);b.lay(noise(d,420,2100,1)*air*.16+noise(d,1800,5200,1)*air**2*.05,0,1,.14)
    for at,g in [(.202,.8),(.211,.5),(.219,.6)]:b.lay(band(struck(.06,[(610,.3,130),(1050,.3,160),(1900,.12,220)],.10,700,4200,320,1600),None,4500,1),at,.16*g,.15)          # finger against finger
    finish('Flick',b.x,-34,.3,(.004,.10))

# The phone in her hand.
def voices():
    global V
    if 'V' not in globals():V=beside('voices',here/'voices.py')
    return V,V.STUDIO[1]
def spoken(x,hiss=-46,seed=9):
    """Down a line and out of the loudspeaker, with the breath of the line under it."""
    v,old=voices();r=np.random.default_rng(seed).normal(size=len(x));top=np.sqrt(np.mean(x[abs(x)>1e-4]**2));x=x+band(r,320,3200,1)/np.std(band(r,320,3200,1))*top*10**(hiss/20);y=old.resample_poly(old.resample_poly(band(x,295,3350,3),1,3),3,1)[:len(x)]
    for f,q,db in ((920,1.6,3.2),(1700,1.4,-2.2),(2850,1.8,4.4)):y=old.bell(y,f,q,db)
    return np.stack((y,)*2,1)
def tone(t,f,a,z,rise=.006):return np.sin(2*np.pi*f*t)*smooth(t,a,a+rise)*(1-smooth(t,z-rise,z))
def ringing():
    """The Swedish ringing tone: 425 Hz, one second, and then five of nothing. The greeting begins where the file ends."""
    t=times(8.2);x=tone(t,425,.6,1.6)+tone(t,425,6.6,7.6);x=np.tanh(1.5*x)/1.5                    # a small loudspeaker that works hard adds its own third tone
    y=spoken(x*.5,-58);v,old=voices();y=np.stack([band(y[:,c],400,None,1) for c in (0,1)],1);q=times(.03)
    for at in (.02,8.165):i=int(at*hz);z=noise(.03,600,3000)*np.exp(-q*190)*.018;y[i:i+len(z)]+=z[:len(y)-i,None]                                             # the line opens, and somebody's machine takes the call
    finish('Ringing',y,-22,.35,(.004,.004))
def beep():
    t=times(.6);finish('Beep',spoken(np.tanh(1.3*tone(t,985,.05,.45,.004))*.5,-52),-21.5,.35,(.01,.02))
def over():
    """The breath of the line stops with a small click, and after it the phone says so."""
    d=.42;t=times(d);x=tone(t,480,.13,.20,.010)*.30+tone(t,480,.26,.33,.010)*.22;y=spoken(x,-30)*(1-.96*smooth(t,.055,.058))[:,None]+spoken(x,-70);q=times(.03);i=int(.055*hz);y[i:i+len(q)]+=(noise(.03,500,3000)*np.exp(-q*210)*.22)[:,None];finish('Over',y,-33,.25,(.004,.05))

# At the hatch. Dry wood that has had a varnish once.
TOP=[(148,.36,34),(236,.48,42),(371,.44,52),(560,.30,68),(880,.16,92)]
PLASTIC,CORK,BALL=[(1180,.45,75),(1930,.40,95),(3050,.22,130)],[(420,.45,115),(760,.35,140),(1350,.15,190)],[(2150,.40,110),(3480,.36,140),(5200,.18,190)]
def met(body,g=1,snap=.07):
    """A light thing meets the counter. It sounds more than the counter does."""
    return struck(.14,body,snap,900,5200,300,2600)*g+struck(.14,TOP,.02,300,1500,180,700)*g*.35
def slid(d,go,body,rate,skin):
    """It is pushed over the grain: it hops and turns a little, and the wood hisses under it."""
    n=len(times(d));hops=np.where(rng.random(n)<go*(.15+.85*drift(d,26)[:n]**1.6)*rate/hz,np.minimum(rng.exponential(1,n),2.5),0)*rng.choice([-1,1],n);x=even(sounding(hops,[(f,a,q*2.2) for f,a,q in body]+[(f,a*.35,q*2) for f,a,q in TOP]))*.020
    return x*np.minimum(1,go*3)+noise(d,1300,5600,1)[:n]*go*(.3+.7*drift(d,60)[:n])*skin
def slide(name,d,body,rate,skin,at,rolls=0):
    """A finger touches it, it goes, and it comes to rest."""
    t=times(d);b=Bed(d);go=bow(t,(0,.15),(.05,.75),(d*.42,1),(d*.68,.45),(d*.84,.10),(d,0));b.lay(met(body,.45),.003,.32,-.05);b.lay(slid(d,go,body,rate,skin),0,.9,0)
    for i in range(rolls):b.lay(met(body,.42*.72**i),.12+i*(.085+.012*i)+rng.uniform(-.008,.008),.32,.02*i)                                               # it is not round, and rocks as it rolls
    for u,g in at:b.lay(met(body,g),u,.32,.05)
    finish(name,room(b.x,.10),-33,.35,(.001,.08))
def slide1():slide('Slide1',.62,PLASTIC,330,.030,[(.49,.30),(.535,.14)],3)
def slide2():slide('Slide2',.70,CORK,210,.045,[(.57,.22)],0)
def slide3():slide('Slide3',.52,BALL,420,.018,[(.36,.34),(.402,.18),(.431,.09)],2)
def strands(d,go):
    """Thin nylon cord over itself and over wood: a dry, soft rush, and knots that catch."""
    n=len(times(d));go=np.asarray(go,float)[:n];x=noise(d,1500,6800,1)[:n]*go*(.10+.90*drift(d,34)[:n]**1.5)*(.4+.6*drift(d,120)[:n])*.13+noise(d,400,1600,1)[:n]*go*drift(d,18)[:n]*.05
    hits=np.convolve(np.where(rng.random(n)<go*130/hz,np.minimum(rng.exponential(1,n),2),0)*rng.choice([-1,1],n),np.hanning(9)/3,'same')         # nylon is soft: no knot clicks
    for f in rng.uniform(1500,4300,5):r=np.exp(-2*np.pi*rng.uniform(300,700)/hz);x+=lfilter([1-r],[1,-2*r*np.cos(2*np.pi*f/hz),r*r],hits)*.16
    return x
def tangle():
    d=.80;t=times(d);b=Bed(d);b.lay(strands(d,bow(t,(0,.35),(.06,.8),(.26,1),(.44,.6),(.60,.35),(.80,0))),0,1,0)
    for at,g in [(.09,.5),(.21,.35),(.31,.6),(.47,.3)]:b.lay(band(struck(.10,[(330,.4,90),(610,.35,110),(1120,.18,150)],.05,500,2600,220,900),None,3200,1),at,.24*g,rng.uniform(-.1,.1))          # the knots
    finish('Tangle',room(b.x,.10),-35,.3,(.003,.10))
PLATE=None
def plate():
    """The lid: 120 by 88 mm of thin tinplate with a rolled edge. One and the same wherever it is heard."""
    global PLATE
    if PLATE is None:
        kept=k.rng;k.rng=np.random.default_rng(77);PLATE=frame(620,6800,15,34,.3);k.rng=kept
    return PLATE
def dragged(d,go,tones,g=1):
    """An edge of tin over wood: it chatters, and the whole plate sings with it, held by two fingers."""
    n=len(times(d));go=np.asarray(go,float)[:n];hits=np.where(rng.random(n)<go*(.1+.9*drift(d,30)[:n]**1.8)*620/hz,np.minimum(rng.exponential(1,n),2.2),0)*rng.choice([-1,1],n);return (even(sounding(hits,[(f,a,q*3.2) for f,a,q in tones]))*.017*np.minimum(1,go*3)+noise(d,1200,5200,1)[:n]*go*(.3+.7*drift(d,70)[:n])*.020)*g
def lid():
    """It comes up on its long edge and is drawn a finger's breadth towards us. It is not put down again."""
    # Two fingers and a thumb keep it from ringing.
    d=1.0;t=times(d);b=Bed(d);held=[(f,a*(f/1500)**.45,q*3.4) for f,a,q in plate()];b.lay(knocked(held,.22,.07,.12,1200,6500,320,2600),.003,.5,0);b.lay(dragged(d,bow(t,(0,.1),(.12,.55),(.30,.9),(.46,.35),(.62,.7),(.78,.25),(1,0)),held),0,1,0)
    for at,g in [(.19,.16),(.41,.12),(.66,.14)]:b.lay(knocked(held,g,.05,.12,1200,6500,340,2600),at,.5,.03)
    finish('Lid',room(b.x,.10),-34,.3,(.001,.12))
def pocket():
    """A hand in a cotton apron, something hard against a button, and out."""
    d=1.5;t=times(d);b=Bed(d);b.lay(fabric(bow(t,(0,.15),(.10,.55),(.28,.35),(.46,.8),(.66,.95),(.80,.4),(.95,.15),(1.12,.25),(1.5,0)),.75,.5,.45),0,.9,-.03);b.lay(flop(.55,130),.84,.9,0)
    b.lay(struck(.12,[(545,.35,95),(980,.3,115),(1720,.2,150)],.06,700,4200,260,1700),.50,.10,.04);b.lay(struck(.10,SHELL,.05,1500,6000,330,3000),.735,.055,.05);b.lay(e.rub(.3)*.7,1.06,.8,.06);finish('Pocket',room(b.x,.12),-34,.3,(.004,.14))
TIMES=dict(lift=1.7,up=2.7,off=3.95,down=5.0,tips=5.85,empty=6.8,knock=7.2,put=8.4)
def told():
    """When she does what, how far over the tin is in every picture, and how long it all takes: from where the tin
    and its lid are in Hands.json. As the script has it while there is no such file."""
    act=stage/'Hands.json'
    if not act.exists():return dict(TIMES),None,9.
    rows=json.loads(act.read_text())['maj.tin'];tin,cap=(np.array(rows[k],float) for k in ('tin','lid'));rate=30.;fast=lambda p:np.r_[0,np.linalg.norm(np.diff(p[:,:3],axis=0),axis=1)]*rate
    over=1-2*(tin[:,3]**2+tin[:,4]**2);a,c=fast(tin),fast(cap);gap=np.linalg.norm(tin[:,:3]-cap[:,:3],axis=1);last=lambda q:int(np.flatnonzero(q)[-1])+1;first=lambda q,n=0:n+int(np.flatnonzero(q[n:])[0]);m={}
    m['lift']=first(a>.05);m['up']=first(a<.10,m['lift']+9);m['off']=first(gap>gap[0]+.003,m['up']);m['down']=last(c>.05);m['tips']=first(over<.8,m['down']);m['empty']=last(over<0)
    m['put']=last(a>.05);k=m['empty']+3;m['knock']=k+int(np.argmin(tin[k:k+int(.55*rate),2]))
    return {n:i/rate for n,i in m.items()},over,(len(tin)-1)/rate
def rummage():
    """Down behind the counter among cardboard and boards. A tin that comes up with things in it, the lid that does
    not want to, the lid on the wood, and then everything out over both."""
    m,over,d=told();b=Bed(d);low=Bed(d);tin=frame(470,6200,17,26,.35);t=times(d);n=len(t)
    # Below: what one hears is the counter as much as what is moved.
    low.lay(fabric(bow(t,(0,.10),(.25,.6),(.6,.35),(.95,.15),(1.5,.25),(m['lift'],.2),(m['lift']+.45,.65),(m['up']+.05,.1),(d,0)),.8,.5,.5),0,.7,0)
    for at,g in [(.62,.5),(.93,.35),(1.18,.6),(1.36,.25),(1.63,.4)]:low.lay(struck(.3,[(124,.45,30),(197,.5,36),(312,.4,46),(505,.22,62)],.10,250,1900,120,700),at,.40*g,rng.uniform(-.2,.2))
    q=times(.42);low.lay(fade(even(noise(.42,260,1500,1)*np.sin(np.pi*q/.42)**1.3*(.2+.8*drift(.42,40)))*.030,.03,.1),1.02,1,-.1);low.lay(paper(.5,np.sin(np.pi*times(.5)/.5)**2,240,350,2600,.05),.70,.5,.1)          # a cardboard box is pushed aside
    low.lay(dragged(.24,np.sin(np.pi*times(.24)/.24)**1.5,tin,.8),m['lift']-.17,.9,0);low.lay(knocked(tin,.55,.05),m['lift']+.05,.5,0)                          # there it is
    b.x+=np.stack([band(low.x[:,c],None,1500,1) for c in (0,1)],1)*.8
    def inside(at,g,much=5):
        for _ in range(much):b.lay(met([PLASTIC,CORK,BALL][rng.integers(3)],rng.uniform(.2,.6)*g),at+rng.uniform(0,.16),.16,rng.uniform(-.08,.08));b.lay(knocked(tin,rng.uniform(.10,.28)*g,.03),at+rng.uniform(0,.18),.45,0)
    inside(m['lift']+.30,.8);inside(m['up']-.12,1);inside(m['off']-.52,.55,3)
    # A lid that has been pressed on for thirty years. It creaks at one end, and then at the other it lets go.
    q=times(.44);b.lay(fade(groan(.44,(q/.44)**1.4,60,150,((1240,1,.965),(2130,.6,.955),(3350,.3,.94))),.03,.015),m['off']-.45,.16,.03);b.lay(knocked(plate(),.55,.09,.42,1200,6500,280,3000),m['off'],.5,.03);b.lay(knocked(tin,.4,.05),m['off']+.004,.5,-.02);b.lay(struck(.2,[(212,.5,48),(340,.35,60)],0,quick=80,give=400),m['off'],.12,0)
    # It lies down on its back: one corner, then all of it, and it rocks.
    for late,g in [(0,.55),(.072,.70),(.128,.32),(.172,.18),(.206,.10)]:b.lay(knocked(plate(),g,.07,.4,1200,6500,300,2800),m['down']+late,.5,.04);b.lay(struck(.2,TOP,.05,300,1900,170,900),m['down']+late,.22*g,.04)
    # Everything comes out. The small things first, then the tangle, which has held the rest back.
    # They slide when the tin leans, and take a sixth of a second down to the lid. She shakes it, so they come in bursts.
    a,z=m['tips'],m['empty'];leans=bow(t,(0,0),(a,0),(a+.25,1),(z,1),(z+.05,0),(d,0)) if over is None else np.clip(.55-np.interp(t,np.arange(len(over))/30,over),0,1.1)*(t<z+.1);go=leans*bow(t,(0,1),(a+.35,1),(z-.10,.45),(z+.05,.1),(d,0));fall=np.interp(t-.17,t,go,left=0)
    b.lay(strands(d,fall),0,.9,0);hits=np.where(rng.random(n)<go*90/hz,rng.exponential(1,n),0)*rng.choice([-1,1],n);b.lay(even(sounding(hits,[(f,g,q*1.6) for f,g,q in tin]))*.020*np.minimum(1,go*3),0,1,0)
    at=a+.20
    while at<z+.16:
        if fall[min(n-1,int(at*hz))]<.10:at+=.02;continue
        body=[PLASTIC,CORK,BALL][rng.integers(3)];g=rng.uniform(.35,1);pan=rng.uniform(-.14,.14);first=plate() if rng.random()<.6 else None
        for late,f in ((0,1),(rng.uniform(.05,.09),.42),(rng.uniform(.11,.16),.18)):
            if first:b.lay(knocked(first,g*f*.8,.06,.3,1200,6500,320,2800),at+late,.55,pan)
            b.lay(met(body,g*f),at+late,.62,pan)
        at+=rng.uniform(.030,.10)/(.35+fall[min(n-1,int(at*hz))])
    b.lay(met(BALL,.35),z+.20,.3,-.12);b.lay(met(BALL,.18),z+.25,.3,-.13)                                     # one of them rolls on
    b.lay(knocked(tin,.8,.08),m['knock'],.55,-.03);b.lay(struck(.3,TOP,.10,300,2200,130,1000),m['knock'],.42,-.03);b.lay(met(BALL,.35),m['knock']+.07,.3,0)
    b.lay(knocked(tin,.55,.05),m['put'],.5,-.08);b.lay(struck(.3,TOP,.06,300,1800,140,800),m['put'],.36,-.08);b.lay(knocked(tin,.2,.03),m['put']+.06,.5,-.08);b.lay(e.rub(.3)*.5,m['put']+.16,.6,0)
    b.lay(e.rub(.3)*.6,.002,.8,0);finish('Rummage',room(b.x,.18),-29,.4,(.002,.2))

SOUNDS=dict(Away=away,Sit=sit,Rise=rise,Lay=lay,Touch=touch,Flick=flick,Ringing=ringing,Beep=beep,Over=over,Pocket=pocket,Rummage=rummage,Slide1=slide1,Slide2=slide2,Slide3=slide3,Tangle=tangle,Lid=lid)
DRAW={}
def seed(name):return DRAW.get(name,3112+sum(map(ord,name)))
e.NAMES=set(SOUNDS);e.LOOPS=set()
if __name__=='__main__':
    if sys.argv[1:]==['check']:sys.exit(e.check())
    if sys.argv[1:2]==['look']:sys.exit(e.look(sys.argv[2:]))
    for name,make in SOUNDS.items():
        if len(sys.argv)<2 or name in sys.argv[1:]:
            rng=e.rng=w.rng=s.rng=k.rng=np.random.default_rng(seed(name));make()
