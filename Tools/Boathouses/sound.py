"""Build the sounds at the boathouses: still air, three kinds of ground, a door, a trailer, an oar.

It is so quiet here that every sound stands alone. They are therefore heavier, shorter and drier than on
the beach, and most of what the player hears is nothing. Water, recorded steps and the finishing come
from the scenes before (Tools/Evening/sound.py and Tools/Shallows/sound.py). Wood, iron and rubber are
sums of damped tones that a body of that size and make would have, struck by noise.

    python sound.py [name ...]        writes Stage/Boathouses/<name>.m4a and prints its level
    python sound.py check             measures the finished files, and the loops where they meet
    python sound.py look [name ...]   draws them, in work/tmp/boathouses/voice/sound
"""
from pathlib import Path
import importlib.util,json,os,sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
work=root/'work/tmp/boathouses/voice/sound';stage=root/'Sources/Kitchen/Stage/Boathouses'
work.mkdir(parents=True,exist_ok=True);os.environ['TMPDIR']=str(work.parent/'tmp')
import numpy as np
from scipy.signal import fftconvolve,lfilter
spec=importlib.util.spec_from_file_location('evening',root/'Tools/Evening/sound.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
w=e.w;e.work,e.stage=work,stage
globals().update({k:getattr(e,k) for k in 'hz times smooth band noise drift fade pitch Bed trees isles ringed round_bed fabric bow flop finish'.split()})
rng=e.rng

# When the nine steps of Evening/Path land. The same steps on other ground, so that the walk can change ground in mid stride.
STEPS=(.3044,.8190,1.3599,1.8759,2.4166,2.9338,3.4598,3.9845,4.5047)

def struck(d,tones,snap=0,lo=300,hi=4000,quick=160,give=900):
    """A body that is struck once. `tones` are (Hz, strength, how fast it dies), `snap` the noise of the
    contact, and `give` how hard the two meet: low for rubber and flesh, high for iron."""
    t=times(d);x=sum(a*np.sin(2*np.pi*f*rng.uniform(.985,1.015)*t+rng.uniform(-.4,.4))*np.exp(-t*q) for f,a,q in tones)*(1-np.exp(-t*give))
    return fade(x+noise(d,lo,hi)*np.exp(-t*quick)*(1-np.exp(-t*give*3))*snap*4,.0006,min(.12,d*.3))
def shed(x,level=.2,length=.24):
    """The inside of a boathouse: boards on three sides, close, and two open ends that let most of it out."""
    n=int(length*1.6*hz);t=np.arange(n)/hz;out=np.array(x)
    for ch in range(2):
        r=np.random.default_rng(60+ch);h=band(r.normal(size=n)*np.exp(-t*6.9/length)*(t>.006),180,3400,1);h*=.75/np.sqrt(np.sum(h*h))
        for at,g in [(.0047,.42),(.0079,-.30),(.0113,.26),(.0171,-.19),(.0236,.14)]:h[int((at+.0009*ch)*hz)]+=g
        out[:,ch]+=fftconvolve(x.mean(1),h)[:len(x)]*level
    return out
def ringshed(x,level=.2):n=len(x);return shed(np.tile(x,(2,1)),level)[n:]
def stones(d,rate,lo=900,hi=5200,size=1):
    """Gravel that is pressed together: grains that jump and grate. `rate` is a curve, grains a second."""
    n=len(times(d));rate=np.broadcast_to(rate,n)[:n];hits=np.where(rng.random(n)<rate/hz,np.minimum(rng.exponential(1,n),2.4),0)*rng.choice([-1,1],n);hits=np.convolve(hits,np.hanning(5)/1.6,'same');out=np.zeros(n)      # stone on stone takes a fifth of a millisecond
    for _ in range(6):
        f=np.exp(rng.uniform(np.log(lo),np.log(hi)))/size;r=np.exp(-2*np.pi*rng.uniform(180,520)/size/hz);part=hits*(drift(d,400)[:n]<.4);out+=lfilter([1-r],[1,-2*r*np.cos(2*np.pi*f/hz),r*r],part)
    return band(out,.55*lo/size,None)              # a pebble has nothing deep in it
def groan(d,force,slow=38,quick=74,tones=((212,1,.985),(347,.7,.982),(588,.5,.975),(905,.25,.96))):
    """Old iron turning in old iron: it sticks and lets go, unevenly, and the door sounds with it.
    `force` is a curve. The quicker it turns, the closer the jerks."""
    n=len(times(d));f=np.asarray(force,float)[:n];pace=(slow+(quick-slow)*f)*(1+.5*drift(d,17,-1,1)[:n]+.3*drift(d,60,-1,1)[:n]);beat=np.diff(np.floor(np.cumsum(pace)/hz),prepend=0)>0
    x=band(np.where(beat,rng.uniform(.45,1,n),0)*f,None,1500,1)*3;out=np.zeros(n)      # rust and grease: no jerk is sharp
    for hzed,a,k in tones:out+=a*lfilter([1-k],[1,-2*k*np.cos(2*np.pi*hzed*rng.uniform(.97,1.03)/hz),k*k],x)
    return out*(.35+.65*drift(d,9)[:n])+noise(d,700,3000)[:n]*np.convolve(x,np.exp(-np.arange(240)/50),'full')[:n]*.12

# The lake.
def drop():
    """One drop from a gutter or an oar, into water that lies quite still."""
    r=rng.uniform(1.3,2.3);y=np.zeros(int(.3*hz));y[:int(.003*hz)]+=noise(.003,1500,8000)*.25;b=w.bubble(r,.05);i=int(rng.uniform(.014,.024)*hz);b=b[:len(y)-i];y[i:i+len(b)]+=b*.6;return fade(y,.0004,.05)
def fly(d,f=196):
    """One insect that passes by. Two wings, never quite the same tone twice."""
    t=times(d);u=t/d;tone=f*(1+.05*np.tanh((.5-u)*7)+.022*(drift(d,5,-1,1)+.5*drift(d,13,-1,1)));p=2*np.pi*np.cumsum(tone)/hz
    x=sum(a*np.sin(k*p+k*k) for k,a in [(1,.35),(2,1),(3,.55),(4,.45),(5,.22),(6,.18),(8,.08)]);near=1/(1+((u-.5)/.13)**2);return fade(band(x*(.75+.25*drift(d,23)),180,None,1)*near,.4,.4)
def tarn():
    """Nothing much. The pines on the other side breathe a little, twice in a minute and a half more than
    otherwise. A drop. Once an insect goes by."""
    d=88;b=Bed(d,True);t=np.arange(len(b.x))/hz
    far=round_bed(isles/'wind_in_trees.wav',d,9);turn=lambda k,p:np.sin(2*np.pi*(t*k/d+p))
    # The recording has gusts. Here there is no wind, so they are evened out to a third.
    k=np.exp(-.5*(np.minimum(t,d-t)/1.1)**2);k/=k.sum();even=np.fft.irfft(np.fft.rfft((far**2).mean(1))*np.fft.rfft(k),len(t));far=far*((even+.02*even.mean())/even.mean())[:,None]**-.36
    breath=.62+.20*turn(2,.1)+.14*turn(5,.37)+.10*turn(9,.71)
    b.x+=ringed(lambda y:band(y,160,1500,1),far)*breath[:,None]*.9
    # What is left of the forest when nothing moves in it, softer and all around.
    for ch in (0,1):
        y=band(rng.normal(size=len(t)),200,900,1);b.x[:,ch]+=ringed(lambda z:band(z,200,900,1),y)*.0045
    # Drops, never evenly. Each a ring somewhere else on the water.
    for at,g,pan in [(5.3,.7,-.35),(17.9,.4,.5),(21.2,.55,.42),(38.6,.8,.1),(52.4,.35,-.6),(66.1,.6,-.2),(68.0,.3,-.22),(81.7,.5,.55)]:b.lay(drop(),at,g*.11,pan,.4)
    # From the left behind to the right in front, four seconds.
    x=fly(5.2);k=np.linspace(-.75,.7,len(x));s=np.stack((x*np.sqrt(1-k),x*np.sqrt(1+k)),1)*.0095;i=int(43.8*hz);b.x[i:i+len(s)]+=s
    finish('Tarn',b.x,-42,.3,None)
def cluck(force=1):
    """Water under the bottom of a boat: a pocket of air is shut in and lets go."""
    d=.55;out=np.zeros(int(d*hz));t=.02
    for i in range(int(rng.integers(2,5))):
        y=w.bubble(rng.uniform(7,15),rng.uniform(.08,.2))*rng.uniform(.4,1)*(.8**i);k=int(t*hz);y=y[:len(out)-k];out[k:k+len(y)]+=y*.35;t+=rng.uniform(.05,.14)
    return fade(band(out,None,1500,1)+w.slosh(d,.10,.8,.3,.03)[:len(out)],.004,.12)*force
def nudge(force=1):
    """Two hundred kilos of boat that come to rest against a tyre, without hurry."""
    x=struck(.7,[(52,.55,14),(84,.6,17),(131,.5,21),(212,.34,28),(330,.18,38),(505,.07,54)],.05,170,900,48,110);q=times(.34)
    rub=band(noise(.34,240,1100)*np.sin(np.pi*q/.34)**2*(.3+.7*drift(.34,55)),None,1300)*.12;i=int(.05*hz);x[i:i+len(rub)]+=rub;return x*force
def boat():
    d=34;b=Bed(d,True)
    for at,g in [(1.2,1),(6.9,.5),(11.8,.85),(19.7,.65),(24.1,.38),(29.6,.9)]:
        b.lay(nudge(g),at,.8,.05,.2);b.lay(cluck(.6+.4*g),at+rng.uniform(.45,.9),.5,rng.uniform(-.1,.3),.3)
        # The rope tightens a little afterwards.
        q=times(.5);b.lay(fade(groan(.5,np.sin(np.pi*q/.5)**2*.5,24,40,((460,1,.97),(780,.6,.96),(1240,.3,.94)))*.5,.05,.15),at+rng.uniform(1.6,2.2),.22*g,-.2)
    for at in (3.9,9.2,15.4,16.6,22.0,27.1,32.3):b.lay(cluck(rng.uniform(.35,.8)),at,.5,rng.uniform(-.2,.4),.3)
    for at in (8.1,14.1,26.0):b.lay(w.slosh(1.4,.07,.9,.45,.03),at,.6,rng.uniform(-.2,.3),.3)
    finish('Boat',ringshed(b.x,.35),-38,.3,None)

# Steps.
def needle(force=1):
    """A sole on wet needles over sand: hardly anything, then a twig."""
    x=band(w.pick(w.path),70,1500,1);d=.5;n=int(d*hz);y=np.zeros(n);x=x[:n];y[:len(x)]=x*.75;t=times(d)
    soft=.8*np.exp(-((t-.06)/.028)**2)+.55*np.exp(-((t-.19)/.05)**2);y+=noise(d,900,4800,1)*soft*.10*(.35+.65*drift(d,70)[:n])+stones(d,soft*260,1500,4200)*.35
    y+=np.sin(2*np.pi*(62*t-46*t*t))*np.exp(-np.maximum(0,t-.035)*27)*smooth(t,.025,.045)*.13
    if rng.random()<.34:
        k=int(rng.uniform(.05,.2)*hz);c=struck(.05,[(rng.uniform(1300,2300),.5,150),(rng.uniform(2600,3900),.3,210)],.10,1500,6000,320,3000)*rng.uniform(.10,.22);y[k:k+len(c)]+=c
    return fade(y,.006,.1)*force
def shingle(force=1):
    """The strip by the water: stones the size of walnuts, a little wet, that turn under the foot."""
    x=band(w.pick(w.path),105,6800);d=.62;n=int(d*hz);y=np.zeros(n);x=x[:n];y[:len(x)]=x*.6;t=times(d);toe=.045+.17*.85
    load=1.0*np.exp(-((t-.045)/.018)**2)+.42*np.exp(-((t-.11)/.045)**2)+.8*np.exp(-((t-toe)/.042)**2)*(.7+.6*rng.random())+.07*np.exp(-(t-toe)/.1)*(t>toe)
    y+=stones(d,load*520,800,3600,1.15)*.95+stones(d,load*420,2800,8200)*1.25+noise(d,500,3600)*load*.09
    for _ in range(int(rng.integers(2,5))):                          # whole stones that knock together
        k=int(max(.01,rng.choice([.045,toe])+rng.normal(0,.03))*hz);f=rng.uniform(950,2100);c=struck(.06,[(f,.6,150),(f*1.62,.35,190),(f*2.6,.2,260)],.10,1200,6000,400,4000)*rng.uniform(.05,.14);y[k:k+len(c)]+=c[:n-k]
    y+=np.sin(2*np.pi*(70*t-60*t*t))*np.exp(-np.maximum(0,t-.04)*30)*(t>.03)*.10
    return fade(y,.006,.10)*force
def plank(force=1):
    """Shoes on thick boards with air and water under them."""
    x=w.pick(w.planks);d=.5;y=np.zeros(int(d*hz));n=min(len(x),len(y));y[:n]+=band(x[:n],None,2600,1)*.95;t=times(d);s=np.maximum(0,t-.035)
    y+=sum(a*np.sin(2*np.pi*f*rng.uniform(.94,1.06)*s)*np.exp(-s*k)*(t>.035) for f,k,a in [(71,17,.17),(118,24,.13),(187,33,.08),(301,48,.04)])
    a=rng.uniform(.12,.16);q=np.maximum(0,t-a);y+=noise(d,300,2200)*np.exp(-q*75)*(t>a)*.13+np.sin(2*np.pi*104*q)*np.exp(-q*30)*(t>a)*.05
    if rng.random()<.3:
        g=groan(.22,np.sin(np.pi*times(.22)/.22)**2,55,90,((285,1,.982),(430,.6,.978),(690,.3,.96)));k=int(.1*hz);y[k:k+len(g)]+=g*.45
    return fade(y,.003,.08)*force
def walk(name,step,level,room,lead=.045):
    b=Bed(5)
    for i,at in enumerate(STEPS):b.lay(step(rng.uniform(.85,1.1)),at-lead,1,.07*(-1)**i);b.lay(e.rub(.2)*.5,.30+i/1.9+.20,.5,-.05*(-1)**i)
    finish(name,room(b.x),level,.26,(.02,.12))
def needles():walk('Needles',needle,-34,lambda x:trees(x,.02))
def shingles():walk('Shingle',shingle,-31,lambda x:trees(x,.02))
def planks():walk('Planks',plank,-31,lambda x:shed(x,.30),.060)

# The door. Two leaves of thick boards, 2.3 m high, on iron straps. Each weighs as much as a man.
LEAF=[(61,.42,19),(96,.50,22),(149,.62,27),(224,.62,33),(338,.54,41),(492,.38,52),(698,.24,66),(1010,.12,88)]
def rattle(d,count,force=1):
    """The hasp and the handle, iron on iron on wood."""
    out=np.zeros(int(d*hz));at=.0
    for i in range(count):
        c=struck(.13,[(740,.5,60),(1290,.45,75),(2140,.35,95),(3380,.2,130)],.08,1500,6500,260,3500)*rng.uniform(.5,1)*.62**i;k=int(at*hz);c=c[:len(out)-k];out[k:k+len(c)]+=c;at+=rng.uniform(.028,.06)
    return out*force
def knock():
    """A shoulder, or a trailer, against the inside. The leaf gives a centimetre and comes back."""
    b=Bed(.9);b.lay(band(struck(.7,LEAF,.17,190,1300,62,420),None,1500,1),.004,1,.04)
    b.lay(band(struck(.5,[(f*1.12,a,q*1.2) for f,a,q in LEAF],.16,240,1700,90,650),None,2100,1),.128,.46,.0)
    b.lay(rattle(.4,4),.134,.09,.12);b.lay(stones(.3,170*np.exp(-times(.3)*14))*.5,.02,.5,-.05)
    finish('Knock',shed(b.x,.16),-27,.5,(.001,.15))
def catch():
    """Drawn a hand's breadth, and then the lowest board digs in and it stands."""
    b=Bed(1.0);t=times(.42);press=bow(t,(0,.5),(.05,.7),(.16,.75),(.27,1),(.33,.9),(.36,0),(.42,0))
    b.lay(fade(stones(.42,press*1500,700,3400,1.2)*1.0+stones(.42,press*600,2600,7800)*.8+noise(.42,260,1500)*press*.22*(.4+.6*drift(.42,60)),.004,.05),0,1,0)
    b.lay(groan(.42,press*.8),0,.5,.05)
    b.lay(struck(.6,LEAF,.10,150,1300,85,380),.325,.62,.02);b.lay(rattle(.3,3),.335,.05,.05);b.lay(stones(.35,300*np.exp(-times(.35)*13))*.8,.36,.6,-.04)
    finish('Catch',trees(b.x,.02),-26,.5,(.003,.15))
def drag():
    """Lifted, it hangs in its irons. They groan, and only the edge still brushes over the stones."""
    d=1.5;b=Bed(d);t=times(d);go=bow(t,(0,.35),(.12,.8),(.5,1),(.9,.8),(1.2,.45),(1.42,0),(1.5,0))
    b.lay(groan(d,go),0,.75,.12);b.lay(groan(d,go*.7,29,55,((148,1,.980),(263,.8,.978),(431,.4,.972))),0,.42,.05)
    b.lay(fade(stones(d,go*260*(.2+.8*drift(d,7)),900,4200)*.7+noise(d,220,1300)*go*.085*(.3+.7*drift(d,26)),.004,.1),0,1,-.05)
    b.lay(band(noise(d,60,190)*go*.10*(.4+.6*drift(d,11)),None,260),0,1,0)
    finish('Drag',trees(b.x,.02),-29,.4,(.004,.15))
def swing(d,begins=.95):
    """How fast each leaf turns, 0 to 1, from Doors.json, which acts.py writes. The game starts the sound
    `begins` seconds after Elin has set her foot against the door. Also when they give and when they stand."""
    kept=json.loads((stage/'Doors.json').read_text());rate=kept['rate'];out=[]
    for leaf in ('west','east'):
        a=np.array(kept[leaf],float);v=np.maximum(0,np.gradient(a))*rate;at=np.arange(len(a))/rate-begins;moves=np.flatnonzero(v>.02*v.max());out.append((np.interp(times(d),at,v/v.max()),at[moves[0]],at[moves[-1]]))
    return out
def free():
    """A foot against the door, a hand's breadth of gravel, and it gives. Both leaves go round together, quicker
    and quicker, and come to rest against the grass. Run again when Doors.json changes."""
    d=2.5;b=Bed(d);t=times(d);(west,gives,_),(east,_,_)=both=swing(d)
    load=bow(t,(0,.35),(gives*.6,.7),(gives,1),(gives+.03,0),(d,0))
    b.lay(fade(stones(d,load*900,700,3000,1.2)*.42+noise(d,150,900)*load*.12*(.4+.6*drift(d,40)),.003,.1),0,1,0);b.lay(groan(d,load,20,34,((171,1,.978),(266,.8,.975),(418,.5,.97))),0,.8,.05)
    b.lay(struck(.7,LEAF,.18,170,1900,70,800),gives,.95,0);b.lay(struck(.12,[(480,.5,45),(770,.4,60),(1180,.3,80)],.2,600,4500,140,4000),gives+.004,.34,-.05);b.lay(rattle(.4,5),gives+.02,.09,.08)
    for k,((go,_,stands),pan) in enumerate(zip(both,(-.32,.32))):
        drags=(.16+.9*drift(d,6)**1.4)*go**.7*(1-.35*go)                    # the quicker it goes, the lighter it lies on the ground
        b.lay(fade(stones(d,drags*1100,750,3800,1.1)*.62+stones(d,drags*400,2600,7800)*.5+noise(d,240,1500)*drags*.12*(.4+.6*drift(d,31)),.004,.1),0,1,pan)
        b.lay(groan(d,go*(.6+.4*drift(d,3)),24,64),0,.5,pan*.8);b.lay(noise(d,45,190,1)*go**2*.13*(.6+.4*drift(d,7)),0,1,pan*.5)
        at=stands-.07+.05*k;b.lay(band(struck(.4,LEAF,.10,150,1100,90,150),None,1100,1),at,.34,pan);b.lay(rattle(.25,3),at+.02,.05,pan)
    finish('Free',trees(b.x,.03),-25,.5,(.002,.12))

# The trailer.
def haul():
    """Five turns of the wheels at .62 m a second. Fifty planks or as many hollows, and stones all the way."""
    turns,size=5,.29;d=turns*2*np.pi*size/.62;b=Bed(d,True);n=len(b.x);t=np.arange(n)/hz;joints=65
    slow=.62+.24*np.sin(2*np.pi*(2*t/d+.2))+.14*np.sin(2*np.pi*(7*t/d+.6))
    ground=lambda lo,hi:ringed(lambda y:band(y,lo,hi,1),rng.normal(size=n))
    for side,pan in ((0,-.34),(1,.34)):
        # The roll of a rubber tyre, never even: small stones lift it.
        g=np.interp(t,np.linspace(0,d,int(d*21)+1),(lambda v:np.append(v,v[0]))(rng.uniform(.35,1,int(d*21))))
        b.x+=(ground(60,230)*g*.055+ground(210,780)*g*slow*.050+ground(700,2400)*g*slow*.007)[:,None]*np.sqrt([1-pan,1+pan])
        for k in range(joints):                                          # over the joint between two boards, or into a hollow
            at=(k+.5*side*.7+rng.uniform(-.16,.16))*d/joints;b.lay(struck(.3,[(74,.5,26),(118,.55,32),(187,.5,40),(296,.36,52),(460,.2,70)],.05,180,1300,90,260),at,.12*rng.uniform(.35,1),pan)
        y=stones(d,(35+110*slow)*g,900,3800,1.1)[:n];y[:480]*=np.linspace(0,1,480);y[-480:]*=np.linspace(1,0,480);b.x+=(y*.13)[:,None]*np.sqrt([1-pan,1+pan])
    # The bed is loose on its frame, and one hub is dry.
    for k in range(17):b.lay(struck(.22,[(158,.6,34),(247,.45,42),(420,.25,60),(980,.08,90)],.07,400,2600,150,900),rng.uniform(0,d),.07*rng.uniform(.3,1),rng.uniform(-.3,.3))
    for k in range(9):b.lay(rattle(.2,2),rng.uniform(0,d),.012*rng.uniform(.4,1),rng.uniform(-.2,.2))
    for k in range(turns):
        q=times(.34);b.lay(fade(groan(.34,np.sin(np.pi*q/.34)**2,46,80,((620,1,.985),(1010,.5,.98))),.04,.1),(k+.62)*d/turns+rng.uniform(-.05,.05),.16*rng.uniform(.5,1),.3)
    finish('Haul',ringshed(b.x,.10),-28,.4,None)
def bumped():
    """A tyre against a post. The rubber takes it, the frame does not."""
    b=Bed(1.0);b.lay(struck(.6,[(68,.50,19),(109,.58,23),(172,.55,29),(263,.42,37),(395,.26,48),(580,.13,64)],.15,160,1000,58,330),.003,1,.12)
    b.lay(struck(.5,[(141,.4,28),(218,.5,34),(336,.42,44),(545,.24,60),(820,.12,85)],.06,300,2000,110,900),.021,.55,.10)      # the post answers
    b.lay(struck(.4,[(174,.5,30),(389,.35,42),(866,.2,60),(1540,.1,85)],.10,500,3500,150,2200),.055,.24,-.04);b.lay(rattle(.4,4),.06,.05,-.05)   # and the frame
    q=times(.2);b.lay(fade(noise(.2,300,1500)*np.sin(np.pi*q/.2)**2*(.2+.8*drift(.2,75))*.18,.01,.06),.03,1,.12);b.lay(stones(.16,300*np.exp(-times(.16)*24))*.6,.03,.4,.1)
    finish('Bump',shed(b.x,.22),-26,.5,(.001,.15))
# An oar of spruce, 2.6 m long and as thick as a wrist, sounds like a free beam of that length.
# Hands and the floor lie against it, so it does not ring.
OAR=[(82,.25,30),(160,.5,34),(265,.7,40),(395,.7,48),(552,.6,58),(734,.48,70),(942,.36,84),(1180,.26,100),(1440,.18,120),(1990,.10,160)]
def stow():
    """It comes up with a scrape, is carried over the side in a second, and is put down on the bed: the blade, then
    the rest. The game lays it down 1.35 s after the sound begins."""
    b=Bed(1.5);q=times(.55);lift=bow(q,(0,.3),(.05,.7),(.16,1),(.30,.6),(.44,.15),(.55,0))
    b.lay(struck(.4,OAR,.05,300,2600,150,800),.003,.20,.08);b.lay(fade(noise(.55,330,2300)*lift*.24*(.25+.75*drift(.55,48))+groan(.55,lift*.5,60,110,((265,1,.98),(552,.6,.97),(942,.3,.95)))*.5,.004,.08),0,.8,.10)
    b.lay(struck(.3,OAR,.09,300,3200,170,1300),1.13,.52,.12);b.lay(struck(.3,[(118,.5,28),(187,.4,36),(296,.25,46)],0,quick=100,give=300),1.13,.34,.10)      # the bed of the trailer answers
    b.lay(struck(.25,[(f*1.01,a,g) for f,a,g in OAR],.10,350,3600,180,1500),1.265,.42,-.04);b.lay(struck(.15,OAR,.05,350,3000,220,1300),1.335,.12,-.04)
    finish('Stow',shed(b.x,.26),-27,.5,(.002,.10))
def buzz():
    """Two short ones through a pocket. The cloth and what else lies there tremble with it."""
    b=Bed(1.05);d=.36
    for at in (.0,.52):
        t=times(d);on=smooth(t,0,.022)*(1-smooth(t,d-.045,d));p=2*np.pi*np.cumsum(158+9*np.exp(-t/.03)-5*smooth(t,d-.06,d))/hz
        x=np.sin(p)+.5*np.sin(2*p+.7)+.16*np.sin(3*p+1.9)+.07*np.sin(5*p);cloth=noise(d,500,2300)*np.maximum(0,np.sin(p))**3*.35
        b.lay(band(x*.30+cloth*.30,None,1500,1)*on,at+.004,1,.10)
    finish('Buzz',np.stack((b.x[:,0],b.x[:,1]),1),-28,.5,(.002,.05))

# Not `Oar`: that and Nils's line `oar` would be one file on a disk that takes capitals and small letters as equal.
SOUNDS=dict(Tarn=tarn,Boat=boat,Needles=needles,Shingle=shingles,Planks=planks,Knock=knock,Catch=catch,Drag=drag,Free=free,Haul=haul,Bump=bumped,Stow=stow,Buzz=buzz)
DRAW={}
e.NAMES=set(SOUNDS);e.LOOPS={'Tarn','Boat','Haul'}
if __name__=='__main__':
    if sys.argv[1:]==['check']:sys.exit(e.check())
    if sys.argv[1:2]==['look']:sys.exit(e.look(sys.argv[2:]))
    for name,make in SOUNDS.items():
        if len(sys.argv)<2 or name in sys.argv[1:]:
            rng=e.rng=w.rng=np.random.default_rng(DRAW.get(name,2031+sum(map(ord,name))));make()
