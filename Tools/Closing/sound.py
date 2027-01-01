"""Build the sounds of the last thing in the kiosk: a beach with nobody on it, a room of thin boards, a freezer on castors.

Everything here is small and close, or it is work. Water, wind, recorded steps and the finishing come from the
scenes before (Tools/Boathouses/sound.py and those it takes from). What rolls is worked out from the ground it
rolls over: the floor has a grain, and every castor reads it at the speed that Moves.json gives it. Wood, wire,
tin and coins are sums of damped tones that a body of that size and make would have. Paper is a great many
very short cracks of very different strength.

    python sound.py [name ...]        writes Stage/Closing/<name>.m4a and prints its level
    python sound.py check             measures the finished files, and the loops where they meet
    python sound.py look [name ...]   draws them, in work/tmp/kiosk/voice/sound

Rolling and Freezer take the ways of the two things from Moves.json and the feet of the two men from Acts.bin.
Run them again when acts.py has written others.
"""
from pathlib import Path
import importlib.util,json,os,sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
work=root/'work/tmp/kiosk/voice/sound';stage=root/'Sources/Kitchen/Stage/Closing'
work.mkdir(parents=True,exist_ok=True)
import numpy as np
from scipy.signal import fftconvolve,lfilter
spec=importlib.util.spec_from_file_location('boats',root/'Tools/Boathouses/sound.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
os.environ['TMPDIR']=str(work.parent/'tmp')
e,w=s.e,s.w;e.work,e.stage=work,stage
globals().update({k:getattr(s,k) for k in 'hz times smooth band noise drift fade pitch Bed trees isles ringed round_bed fabric bow flop finish struck stones groan rattle STEPS'.split()})
rng=e.rng

# The room: 4.16 by 3.18 by 2.40 m, thin boards, cardboard, one side a third open.
def room(x,level=.22,length=.17):
    """What the kiosk adds: the answer of each side within a hundredth of a second, and hardly anything after that."""
    n=int(length*1.7*hz);t=np.arange(n)/hz;out=np.array(x,float)
    for ch in range(2):
        r=np.random.default_rng(80+ch);h=band(r.normal(size=n)*np.exp(-t*6.9/length)*(t>.005),190,2900,1);h*=.62/np.sqrt(np.sum(h*h))
        for at,g in [(.0038,.46),(.0061,-.33),(.0088,.27),(.0112,.20),(.0149,-.16),(.0190,.11)]:h[int((at+.0007*ch)*hz)]+=g
        out[:,ch]+=fftconvolve(x.mean(1),h)[:len(x)]*level
    return out
def ringroom(x,level=.22):n=len(x);return room(np.tile(x,(2,1)),level)[n:]

# The beach on a Monday.
def swash(force=1):
    """A wave as high as a hand comes up over the sand and runs back through it."""
    d=rng.uniform(2.1,3.1);t=times(d);top=rng.uniform(.5,.8);up=np.where(t<top,(t/top)**1.6,np.exp(-(t-top)/rng.uniform(.38,.55)))*smooth(d-t,0,.6)
    up*=1+.25*drift(d,7,-1,1)[:len(t)];back=np.exp(-((t-top-.55)/.42)**2)*smooth(d-t,0,.6)
    x=band(w.texture(d,.8,w.shore),150,1500,1)*up*.9+band(w.texture(d,1.05,w.shore),900,6000,1)*up**1.5*.42
    x+=noise(d,1800,7000,1)*back*.045*(.6+.4*drift(d,40)[:len(t)]);b=w.bubbles(d,34*np.roll(up,int(.12*hz)),.7,4.5,1.7)[:len(t)]*.16;x[:len(b)]+=b;return fade(x,.05,.3)*force
def tick(force=1):
    """The end of a rope against a hollow post, or the hem of a tarpaulin. The wind does it, so it is never the same twice."""
    f=rng.uniform(.9,1.12);return struck(.16,[(410*f,.30,52),(735*f,.42,60),(1190*f,.30,78),(1980*f,.13,110)],.06,500,3200,200,700)*force
def evened(x,over,much):
    """Gusts and large waves of a recording, held back a little. `over` seconds count as one."""
    n=len(x);t=np.arange(n)/hz;k=np.exp(-.5*(np.minimum(t,n/hz-t)/over)**2);k/=k.sum();p=np.fft.irfft(np.fft.rfft((x**2).mean(1))*np.fft.rfft(k),n);return x*((p+.02*p.mean())/p.mean())[:,None]**(-much/2)
def beach(b):
    """Everything that is out there, on a ring. Indoors it is the same minute."""
    d=len(b.x)/hz;t=np.arange(len(b.x))/hz;turn=lambda k,p:np.sin(2*np.pi*(t*k/d+p))
    shore=evened(evened(round_bed(isles/'near_shore_water.wav',d,5.2),1.6,.55),.12,.25);swell=.64+.12*turn(11,.1)+.10*turn(17,.45)+.06*turn(7,.8)
    b.x+=(.30*ringed(lambda y:band(y,100,None,1),shore)+.62*ringed(lambda y:band(y,100,1300,1),shore))*swell[:,None]*.40
    at=1.1
    while at<d-1.2:b.lay(swash(rng.uniform(.6,1)),at,.100,rng.uniform(-.45,.45),rng.uniform(-.5,.5));at+=rng.uniform(2.5,4.9)
    # The pines behind the kiosk. The gusts of the recording are evened out, and a slow breath put in their place.
    far=evened(round_bed(isles/'wind_in_trees.wav',d,9),1.1,.66)
    breath=.62+.12*turn(3,.2)+.10*turn(5,.65)+.08*turn(8,.35);b.x+=ringed(lambda y:band(y,170,2300,1),far)*breath[:,None]*.34
    # Something ticks when the air moves, twice or three times, and then for a long while not at all.
    at=2.7
    while at<d-2.5:
        g=rng.uniform(.40,.68)*np.interp(at,t,breath)/.6;u=at
        for _ in range(int(rng.choice([1,1,2,2,3]))):b.lay(tick(g*rng.uniform(.5,1)),u,.030,.38+rng.uniform(-.03,.03),.5);u+=rng.uniform(.19,.55)
        at=u+rng.uniform(2.6,7.5)
LONG=64
def shut():
    b=Bed(LONG,True);beach(b);finish('Shut',e.around(b,.10),-39,.3,None)
def creak(force=1):
    """A board that gives under somebody who only shifts their weight."""
    d=rng.uniform(.28,.55);q=times(d);f=rng.uniform(.85,1.2);return fade(groan(d,np.sin(np.pi*q/d)**2*rng.uniform(.5,.9),17,32,((168*f,1,.985),(251*f,.7,.98),(392*f,.35,.972),(640*f,.12,.96)))[:len(q)],.05,.12)*force
def hut():
    """The same minute heard from the floor of the kiosk. It comes in by the hatch and the door and has lost its top
    and its width on the way. The boards answer to those who stand on them."""
    global rng
    b=Bed(LONG,True);kept=rng;rng=e.rng=w.rng=s.rng=np.random.default_rng(seed('Shut'));beach(b);rng=e.rng=w.rng=s.rng=kept
    mid=b.x.mean(1)[:,None];x=mid+(b.x-mid)*.45;x=.80*ringed(lambda y:band(y,90,650,1),x)+.20*ringed(lambda y:band(y,90,2300,1),x);x=ringroom(x,.38)
    n=len(x);still=np.stack([ringed(lambda y:band(y,55,260,1),rng.normal(size=n)) for _ in (0,1)],1);x+=still/still.std()*.0011      # the air of a small room
    own=Bed(LONG,True);at=3.4
    while at<LONG-3:
        own.lay(creak(rng.uniform(.35,.9)),at,.040,rng.uniform(-.5,.5))
        if rng.random()<.45:own.lay(struck(.2,[(96,.5,34),(151,.45,42),(244,.25,55)],.02,150,700,90,130),at+rng.uniform(.15,.4),.028*rng.uniform(.4,1),rng.uniform(-.4,.4))
        at+=rng.uniform(5.2,11.5)
    finish('Hut',x+ringroom(own.x,.4),-42,.3,None)

# Steps.
def grass(force=1):
    """A shoe on short, dry grass over sand: it brushes in, the ground takes the weight, and the blades come up again."""
    x=band(w.pick(w.path),75,1100,1);d=.52;n=int(d*hz);y=np.zeros(n);x=x[:n];y[:len(x)]=x*.70;t=times(d)
    brush=.75*np.exp(-((t-.032)/.020)**2)+.50*np.exp(-((t-.125)/.055)**2)+.62*np.exp(-((t-.215)/.050)**2)*(.6+.6*rng.random());blades=(.25+.75*drift(d,75)[:n])*(.45+.55*drift(d,23)[:n])
    y+=noise(d,1100,5200,1)*brush*blades*.21+noise(d,420,1900,1)*brush*blades*.11
    hits=np.where(rng.random(n)<brush*150/hz,rng.exponential(1,n),0)*rng.choice([-1,1],n)          # single stalks
    for f in rng.uniform(1300,3900,4):r=np.exp(-2*np.pi*rng.uniform(350,800)/hz);y+=lfilter([1-r],[1,-2*r*np.cos(2*np.pi*f/hz),r*r],hits)*.16
    y+=np.sin(2*np.pi*(64*t-48*t*t))*np.exp(-np.maximum(0,t-.035)*28)*smooth(t,.025,.045)*.12
    return fade(y,.006,.1)*force
FLOOR=[(68,.17,19),(104,.16,23),(163,.12,30),(247,.075,41),(371,.040,55)]
def indoors(force=1):
    """The same shoe on the floor of the kiosk: thin boards on joists, with sand under the sole."""
    x=w.pick(w.planks);d=.5;n=int(d*hz);y=np.zeros(n);k=min(len(x),n);y[:k]+=band(x[:k],None,3000,1)*.85;t=times(d);u=np.maximum(0,t-.035)
    y+=sum(a*np.sin(2*np.pi*f*rng.uniform(.95,1.05)*u)*np.exp(-u*q)*(t>.035) for f,a,q in FLOOR)
    a=rng.uniform(.13,.17);v=np.maximum(0,t-a);y+=noise(d,350,2600)*np.exp(-v*70)*(t>a)*.12+np.sin(2*np.pi*118*v)*np.exp(-v*32)*(t>a)*.045
    y+=stones(d,(np.exp(-((t-.05)/.03)**2)+.8*np.exp(-((t-a-.02)/.03)**2))*170,2200,7000)[:n]*.22
    if rng.random()<.34:
        g=creak(.5);k=int(.09*hz);g=g[:n-k];y[k:k+len(g)]+=g*.55
    return fade(y,.003,.09)*force
def walk(name,step,level,place,lead=.045):
    b=Bed(5)
    for i,at in enumerate(STEPS):b.lay(step(rng.uniform(.85,1.1)),at-lead,1,.07*(-1)**i);b.lay(e.rub(.2)*.5,.30+i/1.9+.20,.5,-.05*(-1)**i)
    finish(name,place(b.x),level,.26,(.02,.12))
def lawn():walk('Grass',grass,-33,lambda x:x)
def boards():walk('Boards',indoors,-31,lambda x:room(x,.30),.050)

# Things that roll. Moves.json holds them in world metres, thirty times a second.
def moves(name):
    """x, y and turn of the trailer or the freezer at every sample, in the axes of the kiosk."""
    m=json.loads((stage/'Moves.json').read_text())[name];a=np.array(m['frames'],float);at=np.arange(len(a))/m['rate']
    t=times(at[-1]);X,Y,turn=[np.interp(t,at,np.unwrap(a[:,c]) if c==3 else a[:,c]) for c in (0,1,3)];X,Y=X+9.2,Y+4.5
    return t,.2079*X-.9781*Y,.9781*X+.2079*Y,turn+1.3614
ROW=np.dtype([('joint',[('q','<i2',4),('p','<f4',3)],27),('hair','<f4',3)])         # as in Tools/Cast/acting.py
def landings(act):
    """(seconds, yard x, metres, side) of every step in an act: a foot that has been on its way and stands."""
    a=json.loads((stage/'Acts.json').read_text())['acts'][act];p=np.fromfile(stage/'Acts.bin',ROW)[a['first']:a['first']+a['count']]['joint']['p'].astype(float);out=[]
    for side,(foot,toes) in enumerate(((14,15),(25,26))):
        q=(p[:,foot]+p[:,toes])/2;v=np.hypot(*np.gradient(q[:,:2],axis=0).T)*30;on=np.r_[False,v>.22,False];d=np.flatnonzero(np.diff(on.astype(int)))
        for i,j in zip(d[::2],d[1::2]):
            if j>=len(q):continue
            far=np.hypot(*(q[j,:2]-q[max(0,i-1),:2]));k=j-1
            while k>i and v[k]<.35:k-=1
            if far>.05:out.append(((k+.5)/30,float(.2079*(q[j,0]+9.2)-.9781*(q[j,1]+4.5)),float(far),side))
    return sorted(out)
def rolls(x,y,turn,at,quiet=.02):
    """How far a wheel at `at` in the thing's own frame has gone, and how fast it goes."""
    c,q=np.cos(turn),np.sin(turn);px,py=x+c*at[0]-q*at[1],y+q*at[0]+c*at[1];k=int(.05*hz);smoothed=lambda v:np.convolve(np.pad(v,k,'edge'),np.hanning(2*k+1)/k,'valid')
    v=np.hypot(np.gradient(smoothed(px)),np.gradient(smoothed(py)))*hz;v=np.where(v<.004,0,v);return px,py,np.cumsum(v)/hz,v
def grain(gone,fine):
    """The roughness of the ground as a wheel meets it: the same bumps, quicker or slower. Nothing when it stands."""
    r=rng.normal(size=int(gone[-1]/fine)+8);u=gone/fine;i=u.astype(int);f=u-i;f=f*f*(3-2*f);x=r[i]*(1-f)+r[i+1]*f;return x-lfilter([.003],[1,-.997],x)
def even(x):return x/(np.sqrt(np.mean(x*x))+1e-12)
def sounding(x,tones):
    """What a floor or a box makes of it. `tones` are (Hz, strength, how fast it dies)."""
    out=np.zeros(len(x))
    for f,a,q in tones:r=np.exp(-q/hz);out+=a*lfilter([1-r],[1,-2*r*np.cos(2*np.pi*f*rng.uniform(.98,1.02)/hz),r*r],x)
    return out
CHEST=[(84,.50,24),(133,.55,28),(204,.42,34),(318,.28,44),(476,.16,60),(790,.07,85)]     # a steel box full of foam, with a lid
def bump(force,box=1,snap=.10):
    """A castor meets an edge. The boards take it, and the freezer with everything loose in it answers."""
    x=struck(.5,[(92,.5,22),(148,.5,28),(236,.34,38),(402,.18,52),(690,.08,75)],snap,250,1900,120,500);b=struck(.5,CHEST,.03,200,1200,70,260)*box*.7;k=int(.006*hz);x[k:]+=b[:-k];return x*force
def freezer():
    """Four castors, a floor, a quarter turn, a threshold, two boards and the grass. Two men with it."""
    t,x,y,turn=moves('freezer');d=len(t)/hz;b=Bed(d);n=len(t);spin=abs(np.convolve(np.gradient(turn)*hz,np.hanning(2401)/1200,'same'));load=0
    for i,at in enumerate([(-.24,.50),(.24,.50),(-.24,-.50),(.24,-.50)]):
        px,py,gone,v=rolls(x,y,turn,at);floor=1-smooth(px,2.08,2.10);lawn=smooth(px,3.33,3.40);planks=(1-floor)*(1-lawn);pan=(i%2-.5)*.3;go=(np.minimum(v,.6)/.25)**.7
        # The wheel on wood: a dull hum, the grain in it, and once a turn the flat place that every old castor has.
        rough=grain(gone,.0009);fine=grain(gone,.00006);turns=1+.4*np.sin(2*np.pi*gone/.235+i*1.7)+.25*np.sin(4*np.pi*gone/.235+i)
        for ground,tones,g in ((floor,[(104,.16,30),(163,.26,38),(247,.30,48),(371,.30,62),(545,.24,85),(812,.15,120)],1),(planks,[(98,.22,24),(151,.34,28),(233,.36,36),(362,.28,50),(585,.16,75)],1.35)):
            b.lay((even(sounding(rough,tones))*.021+even(band(fine,260,2600,1))*.0130)*g*go*turns*ground,0,1,pan)
        b.lay((noise(d,900,4600,1)[:n]*.030*(.25+.75*drift(d,30)[:n])+noise(d,90,300,1)[:n]*.050*drift(d,9,.4,1)[:n])*lawn*np.minimum(1,v/.25),0,1,pan)
        # From one floorboard to the next. They lie along x, 119 mm wide.
        for k in np.flatnonzero(np.diff(np.floor((py+3.30)/.119))!=0):
            if v[k]>.02 and floor[k]>.5:b.lay(struck(.16,[(142,.35,50),(217,.45,58),(339,.38,70),(560,.22,95),(930,.09,130)],.06,300,2200,170,1100),k/hz,.125*min(1,v[k]/.22)*rng.uniform(.35,1),pan)
        # The strip of brass, the threshold, and the end of the ramp.
        for k in np.flatnonzero((px[:-1]<2.095)&(px[1:]>=2.095)):b.lay(bump(.5,.4,.2),k/hz,.24*rng.uniform(.8,1.1),pan)
        for k in np.flatnonzero((px[:-1]<2.17)&(px[1:]>=2.17)):b.lay(bump(1),k/hz-.004,.50*rng.uniform(.85,1.05),pan);b.lay(rattle(.3,3),k/hz+.02,.045,pan);b.lay(bump(.5,.5),k/hz+.13,.34,pan)
        for k in np.flatnonzero((px[:-1]<3.35)&(px[1:]>=3.35)):b.lay(band(bump(1,.7,.02),None,500,1),k/hz,.32,pan)
        load=load+v/4
    # The box hums along, and its lid and what is under it tremble a little.
    b.lay((even(sounding(grain(np.cumsum(load)/hz,.0012),CHEST))*.011+even(sounding(grain(np.cumsum(load)/hz,.0004),[(1180,.4,90),(1730,.3,110),(2560,.2,140)]))*drift(d,3)[:n]**3*.010)*(np.minimum(load,.6)/.25)**.8,0,1,0)
    # Castors that have to turn round their pins scrub over the boards.
    scrub=np.clip(spin/.45,0,1)*(1-smooth(x,1.9,2.2))*(load>.01);b.lay(groan(d,scrub*(.25+.75*drift(d,1.7)[:n]**1.5),46,95,((247,1,.984),(371,.7,.98),(655,.35,.972),(1040,.12,.96)))[:n]*.20,0,1,0)
    for a in np.flatnonzero(np.diff((load>.02).astype(int))==1)/hz:b.lay(bump(.4,1,.03),a,.30,0)          # it lets go of the place where it stood
    for k,at in enumerate((.002,.30,.66)):b.lay(e.rub(.34)*.42,at,1,.12*(-1)**k)          # they set off
    # They come in, take hold, and walk with it. Each foot sounds of what it lands on.
    for who,near_,pan in (('nils',.62,.12),('anders',.58,-.12)):
        for at,px,far,side in landings(who+'.wheel'):
            f=np.interp(far,[.08,.35,1.2],[.32,.78,.95])*rng.uniform(.9,1.08);b.lay(grass(f*.95) if px>3.32 else indoors(f*(1 if px<2.2 else 1.12)),at-.045,near_,pan+.05*(-1)**side)
    for at,g,pan in ((3.42,.8,-.14),(3.72,1,-.05),(3.98,.9,.15),(9.05,.5,-.14),(11.0,.45,-.10)):b.lay(band(struck(.3,CHEST,.05,250,1500,110,300),None,1600,1),at,.26*g,pan)          # hands on the lid
    # As far as it is out, the room lets go of it.
    gone=smooth(t,*np.interp([2.1,3.0],np.maximum.accumulate(x)+np.arange(n)*1e-9,t))[:,None];x2=room(b.x,.34);finish('Freezer',x2*(1-gone)+b.x*gone*.9,-29,.4,(.01,.35))
def rolling():
    """A small trailer over grass. The tyres hardly make a sound, the empty bed on its springs a little."""
    t,x,y,turn=moves('trailer');d=len(t)/hz;b=Bed(d);n=len(t);mean=0
    for i,side in enumerate((-.62,.62)):
        _,_,gone,v=rolls(x,y,turn,(side,0));pan=.30*(-1)**i;go=np.minimum(1,v/.45);mean=mean+v/2;at=np.arange(0,gone[-1]+.4,.085);lumps=np.interp(gone,at,rng.uniform(.25,1,len(at)))
        b.lay((even(noise(d,70,240,1)[:n])*lumps*.016+even(noise(d,240,900,1)[:n])*lumps*go*.013+even(noise(d,1100,4800,1)[:n]*(.2+.8*drift(d,34)[:n]))*go*lumps*.0085)*go,0,1,pan)
        b.lay(even(sounding(grain(gone,.006),[(97,.35,24),(158,.4,30),(251,.3,40),(397,.2,55)]))*go*.012,0,1,pan)
        for k in np.flatnonzero(np.diff(np.floor(gone/rng.uniform(.33,.41)))!=0):                     # a tussock
            if v[k]>.08 and rng.random()<.75:b.lay(struck(.3,[(88,.4,26),(131,.5,32),(196,.40,42),(310,.22,56)],.03,150,900,80,200),k/hz,.13*rng.uniform(.3,1),pan);b.lay(struck(.2,[(231,.4,38),(385,.35,46),(640,.2,62),(1130,.08,90)],.05,400,2400,150,900),k/hz+.03,.085*rng.uniform(.2,1),pan*.4)
    for k in np.flatnonzero(np.diff(np.floor(np.cumsum(mean)/hz/1.82+.35))!=0):                          # one hub is dry
        q=times(.32);b.lay(fade(groan(.32,np.sin(np.pi*q/.32)**2,44,76,((612,1,.985),(990,.5,.98))),.04,.1),k/hz,.055*min(1,mean[k]/.4),.25)
    for k in range(6):b.lay(rattle(.2,2),rng.uniform(.6,9),.014*rng.uniform(.4,1),rng.uniform(-.2,.2))
    for k in (np.flatnonzero(mean>.02)[0],np.flatnonzero(mean>.02)[-1]):                                      # the bed leans on its springs, one way and then the other
        b.lay(struck(.35,[(118,.4,26),(187,.5,32),(296,.35,42),(520,.2,60),(980,.08,85)],.04,250,1800,110,500),k/hz,.20,.05);b.lay(rattle(.3,3),k/hz+.03,.03,-.1)
    for who,near_,pan in (('nils',.60,.18),('anders',.60,-.18)):
        for at,_,far,side in landings(who+'.roll'):b.lay(grass(np.interp(far,[.08,.4,1.2],[.32,.80,1.])*rng.uniform(.9,1.08)),max(0,at-.045),near_,pan+.04*(-1)**side)
    b.lay(struck(.3,[(163,.4,34),(268,.5,42),(441,.35,55),(905,.12,85)],.04,250,1500,100,350),9.74,.16,.2)     # a boot on the drawbar
    b.lay(noise(d,300,1800,1)[:n]*(1-smooth(t,.35,.6))*.012*(.3+.7*drift(d,22)[:n]),0,1,.1)               # his hand leaves the handle
    finish('Rolling',b.x,-31,.3,(.01,.25))

# Small things, near by.
def paper(d,move,rate=900,lo=700,hi=6500,slide=.05):
    """Paper that bends. `move` is a curve. It cracks in flurries, most of it faintly and now and then a little louder.
    Every crack is a fold a few millimetres long that lets go: a breath of noise, two or three thousandths of a second."""
    n=len(times(d));m=np.asarray(move,float)[:n];flurry=.15+1.7*drift(d,15)[:n]**2.2;hits=np.where(rng.random(n)<m*flurry*rate*2.6/hz,np.minimum(.10*(1+rng.pareto(1.9,n)),.62),0)*rng.choice([-1,1],n);out=np.zeros(n+hz//20);which=rng.integers(0,14,n)
    for k in range(14):
        q=times(.012);f=np.exp(rng.uniform(np.log(lo),np.log(hi)));fold=band(rng.normal(size=len(q)+480),f/1.7,min(11000,f*1.7),1)[480:]*np.exp(-q*rng.uniform(380,1100))*(1-np.exp(-q*9000));out[:n+len(q)-1]+=fftconvolve(hits*(which==k),fold/np.sqrt(np.sum(fold*fold)))
    return out[:n]*.55+noise(d,900,6200,1)[:n]*m*slide*(.25+.75*drift(d,45)[:n])
def stems():
    """A bunch of flowers in paper, drawn aside on its string. Leaves and paper, and the wire round them against the board."""
    d=1.05;t=times(d);b=Bed(d);go=bow(t,(0,.35),(.06,.9),(.22,1),(.45,.55),(.62,.7),(.80,.25),(1.05,0))
    b.lay(paper(d,go,820,650,5200,.045),0,.9,.05);leaves=noise(d,1300,5600,1)*go*(.12+.88*drift(d,38))*(.3+.7*drift(d,110));b.lay(leaves*.13+noise(d,300,1100,1)*go*drift(d,19)*.05,0,1,-.05)
    for at,g in [(.05,.5),(.31,.3),(.66,.35)]:b.lay(struck(.12,[(330,.4,60),(610,.3,75),(1050,.15,100)],.05,400,2200,160,500),at,.09*g,.05)
    finish('Stems',band(b.x,None,4200,1),-33,.4,(.004,.15))
def frame(lo,hi,count,ring,power=.25):
    """The tones of one thing made of welded wire or thin plate: many, unevenly spaced, most of them in pairs that beat."""
    f=np.exp(np.sort(rng.uniform(np.log(lo),np.log(hi),count)));a=rng.uniform(.2,1,count)*(f/lo)**-power;q=(ring+f/110)*rng.uniform(.7,1.5,count)
    return [(h*k,g*p,r) for h,g,r in zip(f,a,q) for k,p in ((1,1),(rng.uniform(1.004,1.018),rng.uniform(.3,.8)))]
def knocked(tones,force=1,snap=.04,d=.42,lo=900,hi=6000,quick=260,give=1600):
    """One contact somewhere on it. Another place each time, so other tones."""
    total=np.sqrt(sum(a*a for _,a,_ in tones));p=rng.uniform(0,1,len(tones))**1.5*2;return struck(d,[(f,a*k/total,q) for (f,a,q),k in zip(tones,p)],snap,lo,hi,quick,give)*force
def basket():
    """One wire basket goes down into another: it catches on the rim, slides, and sits."""
    d=.95;b=Bed(d);one,two=frame(260,6200,20,24),frame(290,6600,20,20)
    for at,g,pan in [(.004,.42,.10),(.049,.24,-.08),(.112,.32,.06),(.168,.20,-.05)]:b.lay(knocked(one,g),at,.55,pan);b.lay(knocked(two,g*.7),at,.55,pan)
    b.lay(knocked(one,.95,.06),.236,.55,.02);b.lay(knocked(two,.9,.06),.2375,.55,-.02);late=.236                                # it sits, and trembles until all the wires agree
    for g in .62*np.exp(-np.arange(11)/3.6):late+=rng.uniform(.012,.034);b.lay(knocked(one if rng.random()<.5 else two,g*rng.uniform(.4,1.1),.03),late,.55,rng.uniform(-.1,.1))
    q=times(.24);hits=np.where(rng.random(len(q))<np.sin(np.pi*q/.24)**1.4*420/hz,rng.exponential(1,len(q)),0)*rng.choice([-1,1],len(q));b.lay(fade(even(sounding(hits,[(h,a,r*2) for h,a,r in two]))*.012,.01,.05),.02,1,0)        # wire along wire
    b.lay(struck(.3,[(109,.42,30),(176,.42,36),(281,.24,48)],.02,150,700,80,220),.238,.40,0)                                    # and the floor under it
    finish('Basket',room(b.x,.24),-29,.4,(.001,.15))
SHELF=[(131,.44,25),(214,.55,30),(337,.50,37),(522,.36,48),(803,.22,64),(1240,.10,90)]
def hook():
    """A small steel hook is lifted out of its eye. Then the shelf hangs down, and meets the boards of the wall
    .46 s after the sound begins."""
    d=1.05;b=Bed(d);q=times(.10);steel=lambda g:struck(.10,[(1720,.30,85),(2890,.38,100),(4310,.24,135),(6150,.12,180)],.05,1800,7500,320,2600)*g
    b.lay(steel(.55),.003,.42,.05);b.lay(fade(noise(.10,1500,5600,1)*np.sin(np.pi*q/.10)**2*(.2+.8*drift(.10,130))*.10,.004,.03),.010,.5,.05);b.lay(steel(.8),.098,.42,.04);b.lay(steel(.25),.150,.4,.05)
    q=times(.28);b.lay(fade(groan(.28,(q/.28)**1.3,40,82,((512,1,.982),(845,.5,.975),(1390,.2,.96))),.04,.02),.17,.16,0)                             # its hinges
    b.lay(struck(.5,SHELF,.12,250,2300,110,800),.46,.80,0);b.lay(struck(.5,s.LEAF,.02,120,700,70,260),.463,.45,.03);b.lay(struck(.35,[(f*1.06,a,k*1.3) for f,a,k in SHELF],.10,300,2300,130,900),.571,.30,0);b.lay(struck(.25,[(f*1.1,a,k*1.5) for f,a,k in SHELF],.08,300,2300,150,900),.640,.11,0)
    for at,g in [(.466,.4),(.50,.25),(.575,.2)]:b.lay(steel(g),at,.28,.06)
    finish('Hook',room(b.x,.26),-28,.45,(.001,.15))
DOOR=[(79,.42,20),(127,.52,24),(193,.55,30),(291,.44,38),(446,.28,50),(702,.14,68),(1080,.06,95)]
def halfway():
    """The leaf comes round and is stopped by the edge of the shelf, wood against wood. The handle rattles once."""
    b=Bed(.85);b.lay(struck(.6,DOOR,.13,220,1900,95,700),.003,.85,.04);b.lay(struck(.5,SHELF,.10,300,2300,120,900),.005,.42,-.06)
    b.lay(struck(.4,[(f*1.07,a,q*1.3) for f,a,q in DOOR],.10,250,1900,110,800),.142,.24,.03);b.lay(struck(.3,[(f*1.1,a,q*1.5) for f,a,q in DOOR],.06,250,1500,120,700),.231,.08,.03);b.lay(rattle(.35,4),.010,.075,.10);b.lay(rattle(.2,2),.150,.03,.10)
    finish('Halfway',room(b.x,.26),-27,.5,(.001,.15))
def wide():
    """The leaf goes all the way round. It lies against the wall 1.16 s after the sound begins."""
    d=1.5;b=Bed(d);t=times(d);go=bow(t,(0,.30),(.10,.70),(.40,1),(.80,.85),(1.08,.55),(1.16,0),(1.5,0))
    b.lay(groan(d,go*(.35+.65*drift(d,4)),19,48,((338,1,.984),(553,.7,.98),(907,.35,.97),(1480,.12,.955)))*.50,0,1,-.08);b.lay(noise(d,60,260,1)*go**2*.060*drift(d,7,.4,1)+noise(d,350,1500,1)*go*.030*(.3+.7*drift(d,28)),0,1,0)
    b.lay(band(struck(.35,DOOR,.07,180,1300,85,380),None,1500,1),1.16,.34,.04);b.lay(rattle(.3,3),1.166,.045,.12);b.lay(band(struck(.25,[(f*1.08,a,q*1.4) for f,a,q in DOOR],.05,180,1100,95,300),None,1300,1),1.262,.09,.04)
    finish('Wide',room(b.x,.26),-29,.45,(.004,.10))
def sheet():
    """A drawing is taken up off the floor: a nail under the edge, it slides, it bends, it hangs from the hand."""
    d=.95;t=times(d);b=Bed(d);b.lay(fade(noise(.09,1100,5200,1)*np.sin(np.pi*times(.09)/.09)**1.5*(.2+.8*drift(.09,150))*.12,.002,.03),.002,.9,.05)
    b.lay(paper(d,bow(t,(0,.1),(.08,.35),(.20,.30),(.30,.9),(.44,.45),(.60,.65),(.72,.2),(.95,0)),430,480,5200,.050),0,1,0);sway=bow(t,(0,0),(.26,.1),(.36,1),(.55,.5),(.68,.6),(.85,.1),(.95,0))
    b.lay(sounding(noise(d,150,1400,1)*sway*(.15+.85*drift(d,17)**2),[(213,.5,55),(367,.5,70),(610,.35,95)])*.55,0,.6,0)            # a sheet that bends has a voice of its own
    finish('Sheet',band(room(b.x,.20),None,6500,1),-34,.35,(.002,.15))
COINS=[[(4980,.40,60),(5030,.25,64),(7760,.32,80),(10300,.15,110)],[(5870,.40,64),(5935,.30,70),(9080,.26,92)],[(4310,.42,55),(4352,.22,60),(6890,.34,74),(9870,.16,105)]]
def coin(force=1,held=1):
    """Two coins meet between fingers. They are too small for low tones, and skin takes the ring out of them."""
    a,b=rng.choice(3,2,replace=False);return struck(.16,[(f,g*rng.uniform(.4,1),q*held) for f,g,q in COINS[a]+COINS[b]],.06,2200,9500,460,5200)*force
def onfloor(force=1):
    x=struck(.10,[(540*rng.uniform(.9,1.1),.30,85),(910*rng.uniform(.9,1.1),.30,105),(1620*rng.uniform(.9,1.1),.22,140)],.07,800,5000,320,2200);return (x+coin(.22,2.0)[:len(x)])*force
def coins():
    """One, two, and the third, which lay further away."""
    d=1.45;b=Bed(d)
    for at,long,g in [(.002,.13,.8),(.42,.10,.6),(.93,.16,1)]:                    # a nail pushes it over the boards until it tips up
        q=times(long);go=np.sin(np.pi*np.minimum(1,q/long))**1.2;hits=np.where(rng.random(len(q))<go*(.2+.8*drift(long,60)[:len(q)])*700/hz,rng.exponential(1,len(q)),0)*rng.choice([-1,1],len(q))
        b.lay(fade(even(sounding(hits,[(910,.3,160),(1620,.4,200),(2700,.4,280),(4310,.3,260),(6890,.2,300)]))*.016+even(noise(long,1500,6200,1)*go)*.005,.002,.03),at,g,.04)
    for at,g in [(.012,.35),(.128,.5),(.43,.3),(.515,.4),(.95,.45),(1.075,.35)]:b.lay(onfloor(g),at,.36,.05)
    for at,g in [(.60,.55),(.632,.25),(1.18,.7),(1.207,.4),(1.262,.22),(1.33,.10)]:b.lay(coin(g,1.5),at,.18,0)
    finish('Coins',room(b.x,.18),-35,.35,(.001,.10))
def tin():
    """Three coins into a tin with others in it. They fall a hand's breadth."""
    d=.95;b=Bed(d);plate=frame(380,6400,17,24,.35)
    def falls(at,g,pan):
        for late,k in ((0,1),(rng.uniform(.045,.062),.36),(rng.uniform(.084,.105),.17),(rng.uniform(.118,.140),.08),(rng.uniform(.145,.165),.05)):b.lay(knocked(plate,k*g,.05,.45,1200,7000,320,2800),at+late,.5,pan);b.lay(coin(k*g*.40,1.2),at+late,.5,pan)
    falls(.002,.80,.02);falls(.071,.62,-.03);falls(.198,1,.03);b.lay(struck(.2,[(148,.4,45),(236,.3,55)],.0,quick=80,give=250),.20,.10,0)
    finish('Tin',room(b.x,.20),-31,.4,(.001,.15))
def sleeve():
    """Waxed paper round a wafer, between two fingers. It gives twice."""
    d=.72;t=times(d);b=Bed(d);b.lay(paper(d,bow(t,(0,.5),(.05,.9),(.14,.3),(.26,.15),(.36,.8),(.46,.4),(.56,.1),(.72,0)),520,900,5600,.030),0,1,.03)
    for at,g in [(.055,.5),(.375,.35)]:b.lay(struck(.05,[(1480,.3,170),(2360,.25,220)],.05,1200,5000,350,2500),at,.10*g,0)         # the wafer inside
    finish('Sleeve',band(room(b.x,.16),None,7000,1),-37,.3,(.002,.12))
def sill():
    """The point of the cone touches painted wood, the rim comes to rest against the frame, and the hand lets go."""
    d=.62;b=Bed(d);wafer=lambda g:struck(.09,[(870,.28,105),(1430,.34,125),(2320,.20,170),(3650,.08,230)],.05,900,4800,260,1300)*g
    b.lay(wafer(.9)+band(struck(.09,[(226,.36,60),(385,.28,75)],0,quick=90,give=400),None,1500,1)*.7,.003,.5,.0);b.lay(wafer(.35),.041,.5,.02);b.lay(wafer(.55),.205,.5,-.05);b.lay(wafer(.18),.238,.5,-.05)
    t=times(d);b.lay(paper(d,bow(t,(0,.35),(.05,.15),(.18,.2),(.24,.4),(.33,.1),(.40,.45),(.47,.1),(.62,0)),260,1000,5200,.016),0,.42,0)
    finish('Sill',room(b.x,.22),-37,.3,(.001,.12))
def ratchet():
    """Out in the yard, in the time of nils.strap: once a second the handle goes over, tooth by tooth, and lightly back.
    From 8.6 to 12.4 s of every fourteen he lets go of it, feels along the strap and tries it with a pull."""
    d=28;b=Bed(d,True);steel=frame(560,5200,11,52,.2);pawl=lambda g:knocked(steel,g,.06,.13,900,5200,260,2200)
    for begins in (0,14):
        for k in (*range(9),12.0,13):
            at=begins+k+rng.uniform(-.02,.02);force=np.interp(k,[0,8,12,13],[.55,1,.35,.45])*rng.uniform(.85,1.1)*(.35 if k==8 else 1);teeth=int(rng.choice([3,4,4])) if k!=8 else 2
            for j in range(teeth):                                       # over: the ends of the way are slow, the middle quick
                u=at+np.arccos(1-2*(j+.7)/(teeth+.4))/(2*np.pi)+rng.uniform(-.006,.006);b.lay(pawl(rng.uniform(.75,1.05)*(.7+.4*force)),u,.30,.12);b.lay(struck(.2,[(121,.4,38),(205,.4,46),(334,.2,60)],0,quick=80,give=300),u+.002,.03+.09*force,.12)
            q=times(.44);b.lay(fade(groan(.44,np.sin(np.pi*q/.44)**2*force,28,52,((284,1,.975),(451,.6,.97),(760,.2,.955)))[:len(q)],.05,.08),at+.04,.12,.12)       # webbing over an edge of steel
            for j in range(teeth+1):b.lay(pawl(rng.uniform(.16,.30)),at+.5+np.arccos(1-2*(j+.5)/(teeth+1.2))/(2*np.pi)+rng.uniform(-.008,.008),.30,.12)
        q=times(.5)
        for u,g in ((9.55,.5),(10.15,.35)):b.lay(fade(noise(.5,300,1900,1)*np.sin(np.pi*q/.5)**2*(.2+.8*drift(.5,60))*.05,.03,.1),begins+u+rng.uniform(-.1,.1),g*rng.uniform(.7,1.2),.12)     # a hand along it
        at=begins+rng.uniform(10.7,11.0);b.lay(struck(.4,[(97,.5,15),(146,.35,20),(233,.2,30)],.03,200,1200,60,220),at,.13,.10);b.lay(band(struck(.35,CHEST,.03,150,900,70,220),None,900,1),at+.02,.06,.05)     # and a pull
        if rng.random()<.8:b.lay(grass(.5),begins+rng.uniform(9.7,11.6),.16,.15)
    x=ringed(lambda y:band(y,95,2700,1),b.x);finish('Ratchet',e.around(e_bed(x),.05,near=.05),-38,.16,None)
def e_bed(x):
    b=Bed(len(x)/hz,True);b.x=x;return b

SOUNDS=dict(Shut=shut,Hut=hut,Grass=lawn,Boards=boards,Stems=stems,Rolling=rolling,Basket=basket,Hook=hook,Halfway=halfway,Wide=wide,Freezer=freezer,Sheet=sheet,Coins=coins,Tin=tin,Sleeve=sleeve,Sill=sill,Ratchet=ratchet)
DRAW={}
def seed(name):return DRAW.get(name,3108+sum(map(ord,name)))
e.NAMES=set(SOUNDS);e.LOOPS={'Shut','Hut','Ratchet'}
if __name__=='__main__':
    if sys.argv[1:]==['check']:sys.exit(e.check())
    if sys.argv[1:2]==['look']:sys.exit(e.look(sys.argv[2:]))
    for name,make in SOUNDS.items():
        if len(sys.argv)<2 or name in sys.argv[1:]:
            rng=e.rng=w.rng=s.rng=np.random.default_rng(seed(name));make()
