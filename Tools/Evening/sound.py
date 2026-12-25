"""Build the sounds of scene 3: the lake at dusk, a small speaker, cloth, steps and two phones.

Water, steps and breath come from scene 2 (Tools/Shallows/sound.py). The siblings left
the speaker playing Lars Rönnbäck's "Beach music.wav". Only the mono speaker mix ships.

    python sound.py [name ...]        writes Stage/Evening/<name>.m4a and prints its level
    python sound.py check             measures the finished files, and the loops where they meet
    python sound.py look [name ...]   draws them, in work/evening/sound
"""
from pathlib import Path
import importlib.util,json,re,subprocess,sys
import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d
from scipy.signal import butter,fftconvolve,lfilter,resample_poly,sosfilt
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('water',root/'Tools/Shallows/sound.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
from_scene_2='hz times smooth band noise drift fade pitch Bed slosh patter lap laps texture sand board breath trees scramble flat read isles'.split()
globals().update({k:getattr(w,k) for k in from_scene_2})
work=root/'work/evening/sound';stage=root/'Sources/Kitchen/Stage/Evening'
rng=w.rng

# Finishing.
def ringed(f,x):
    """Runs a filter round a ring until it has settled."""
    n=len(x);return f(np.concatenate((x,x)))[n:]
def measure(x,rate=hz):
    """Loudness as the ear weighs it (ITU-R BS.1770), both ears together. Mono counts as the same in both."""
    x=np.asarray(x,float);x=np.stack((x,x),1) if x.ndim==1 else x
    def shelf(f,g,q):
        k=np.tan(np.pi*f/rate);v=10**(g/20);b=v**.4996667741545416;a0=1+k/q+k*k
        return np.array([(v+b*k/q+k*k)/a0,2*(k*k-v)/a0,(v-b*k/q+k*k)/a0,1,2*(k*k-1)/a0,(1-k/q+k*k)/a0])
    k=np.tan(np.pi*38.13547087602444/rate);q=.5003270373238773;a0=1+k/q+k*k
    y=sosfilt(np.stack((shelf(1681.974450955533,3.999843853973347,.7071752369554196),[1,-2,1,1,2*(k*k-1)/a0,(1-k/q+k*k)/a0])),x,axis=0)
    n=int(.4*rate);y=np.concatenate((y,np.zeros((max(0,n-len(y)),2))));c=np.cumsum(np.concatenate((np.zeros((1,2)),y*y)),0);at=np.arange(0,len(y)-n+1,n//4);p=((c[at+n]-c[at])/n).sum(1)+1e-12
    l=-.691+10*np.log10(p);on=l>-70
    if not on.any():return -70.
    on&=l>-.691+10*np.log10(p[on].mean())-10;return -.691+10*np.log10(p[on].mean())
def hold(x,ceiling,ends):
    """Turns the sound down for a moment round every peak above the ceiling. Bending the wave itself would add a click."""
    k=int(.0025*hz);far=dict(size=2*k+1,mode='nearest' if ends else 'wrap');p=maximum_filter1d(abs(x) if x.ndim==1 else abs(x).max(1),**far);g=np.minimum(1,ceiling/np.maximum(p,1e-9))
    g=np.convolve(np.pad(g,k,'edge' if ends else 'wrap'),np.hanning(2*k+1)/k,'valid');return x*(g if x.ndim==1 else g[:,None])
def finish(name,x,target,ceiling=.7,ends=(.004,.05)):
    """Sets the loudness, holds back the sharpest peaks and writes the file. No ends on a loop."""
    x=np.array(x,float);low=lambda y:band(y,28,11000,1)
    x=ringed(low,x) if not ends else low(x);x-=x.mean(0)
    if ends:x=fade(x,*ends) if x.ndim==1 else np.stack([fade(x[:,c],*ends) for c in (0,1)],1)
    for _ in range(4):x=hold(x*10**((target-measure(x))/20),ceiling,ends)
    work.mkdir(parents=True,exist_ok=True);stage.mkdir(parents=True,exist_ok=True);wav=work/(name+'.wav');sf.write(wav,x,hz,subtype='FLOAT')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(wav),'-c:a','alac','-sample_fmt','s16p','-map_metadata','-1',str(stage/(name+'.m4a'))],check=True)
    print(f'{name:7s} {len(x)/hz:7.3f} s  {"mono  " if x.ndim==1 else "stereo"}  {measure(x):6.1f} LUFS  peak {20*np.log10(abs(x).max()):5.1f} dBFS',flush=True)
def around(b,level=.05,**more):
    """The echo from the trees, run round the ring as well."""
    n=len(b.x);return trees(np.tile(b.x,(2,1)),level,**more)[n:] if b.ring else trees(b.x,level,**more)

# The two power-off notes and the response of the speaker on the blanket.
def tone(m):return 440*2**((m-69)/12)
def bump(x,f,gain,q,rate):
    """Raises (or lowers) the stretch around one frequency by `gain` decibels."""
    a=10**(gain/40);o=2*np.pi*f/rate;c=np.sin(o)/(2*q);return lfilter(np.array([1+c*a,-2*np.cos(o),1-c*a])/(1+c/a),np.array([1+c/a,-2*np.cos(o),1-c/a])/(1+c/a),x)
def cone(x,rate):
    """What the little speaker makes of it: nothing deep, a boxy middle, a dull top."""
    x=sosfilt(butter(4,205,fs=rate,output='sos',btype='highpass'),x)
    for f,g,q in [(255,3,1.5),(540,4,1.),(1450,-2,1.),(3300,2.5,1.4)]:x=bump(x,f,g,q,rate)
    return sosfilt(butter(2,9000,fs=rate,output='sos'),sosfilt(butter(1,6200,fs=rate,output='sos'),x))
def squeezed(x,rate,over=5):
    """Its amplifier turns itself down when the drums hit, and lets go again."""
    e=np.maximum(abs(x),lfilter([.02],[1,-.98],abs(x))*2);k=np.exp(-1/(.11*rate));step=256;p=e[:len(e)//step*step].reshape(-1,step).max(1);g=np.zeros(len(p));h=0
    for i,v in enumerate(p):h=max(v,h*k**step);g[i]=h
    top=np.percentile(g,60);g=np.minimum(1,(top/np.maximum(g,1e-9))**(1-1/over));return x*np.interp(np.arange(len(x)),(np.arange(len(g))+.2)*step,g)
def outdoors(x,rate):
    """On a blanket in the grass, 3 to 6 m away: a duller copy from the ground, and what the kiosk and the wood send back."""
    n=int(.55*rate);t=np.arange(n)/rate;h=np.zeros(n);h[0]=1;r=np.random.default_rng(77);soft=butter(1,2600,fs=rate,output='sos');back=np.zeros(n)
    back[int(.0013*rate)]+=.42
    for a,g in [(.047,.075),(.071,.05),(.118,.06),(.163,.035)]:back[int(a*rate)]+=g
    back+=r.normal(size=n)*np.where(t>.05,np.exp(-(t-.05)/.12),0)*.0016*np.sqrt(48000/rate);return fftconvolve(x,h+sosfilt(soft,back))[:len(x)]
def music():
    """Play the complete master through the same cabinet, amplifier and outdoor reflections."""
    song,rate=sf.read(root/'Beach music.wav',always_2d=True)
    x=cone(song.mean(axis=1),rate)
    x=squeezed(np.tanh(2.2*x)/2.2,rate)
    x=outdoors(x,rate)
    finish('Music',resample_poly(x,hz,rate),-25,.45,(.005,.06))
def click():
    """The button gives, and two notes fall. The tune has to stop at .05 s."""
    b=np.zeros(int(1.25*hz))
    def lay(x,at,g=1):i=int(at*hz);b[i:i+len(x)]+=x*g
    for at,g,f in [(.045,1,1),(.155,.6,1.25)]:                      # down and up again
        q=times(.06);lay(fade((noise(.06,900,6500)*np.exp(-q*230)*1.1+np.sin(2*np.pi*430*f*q)*np.exp(-q*95)*.30+np.sin(2*np.pi*1720*f*q)*np.exp(-q*190)*.16)*(1-np.exp(-q*5000)),.0003,.02),at,.55*g)
    for at,m,d in [(.20,81,.17),(.37,74,.42)]:
        q=times(d+.2);y=(np.sin(2*np.pi*tone(m)*q)+.30*np.sin(4*np.pi*tone(m)*q)+.12*np.sin(6*np.pi*tone(m)*q))*smooth(q,0,.008)*np.where(q<d*.45,1,np.exp(-(q-d*.45)/(d*.30)));lay(fade(y,.003,.05),at,.30)
    finish('Click',outdoors(cone(b,hz),hz),-26,.5)

# The evening.
def round_bed(path,d,piece,low=None):
    """A recording of any length on a ring of d seconds, both ears, from long pieces laid over each other."""
    x,rate=sf.read(path,always_2d=True);x=resample_poly(x,1,rate//hz,axis=0);n=int(d*hz);out=np.zeros((n,2));g=int(piece*hz);count=round(n/(g*.62));e=np.sin(np.pi*(np.arange(g)+.5)/g)**.75
    for i in range(count):
        a=rng.integers(0,len(x)-g);y=x[a:a+g]*e[:,None];y=y[:,::-1] if rng.random()<.5 else y;np.add.at(out,(int(i*n/count)+np.arange(g))%n,y)
    return out/np.sqrt(np.mean(out**2))*.05
def robin(which):
    """A few thin silver notes and a trickle down, as robins sing at the end of the summer."""
    x=np.zeros(int(3*hz));t0=.05
    for f0,f1,d,g,sway,rate in [[(6300,6250,.16,.7,0,1),(5150,5100,.13,.8,0,1),(6800,5200,.10,.6,0,1),(4700,3900,.30,1,260,27),(3500,3300,.16,.8,0,1),(4300,3000,.24,.8,340,19)],
                                [(5600,5650,.22,.8,0,1),(4400,4300,.09,.7,0,1),(4400,4250,.09,.7,0,1),(5900,4600,.18,.8,200,31),(3700,2900,.34,1,240,23)],
                                [(6900,6900,.12,.5,0,1),(6100,6000,.12,.6,0,1),(5200,5250,.20,.8,0,1),(3300,4100,.12,.8,0,1),(4600,3200,.36,1,380,17),(5400,5300,.08,.5,0,1)]][which]:
        t=times(d);u=t/d;f=f0+(f1-f0)*u+sway*np.sin(2*np.pi*rate*t);y=np.sin(2*np.pi*np.cumsum(f)/hz)*np.sin(np.pi*u)**.6*(1-.45*(sway>0)*(.5+.5*np.sin(2*np.pi*rate*t+1)));i=int(t0*hz);x[i:i+len(y)]+=y*g;t0+=d+rng.uniform(.03,.07)
    return x[:int((t0+.05)*hz)]
def chink(f=3150):
    t=times(.07);return np.sin(2*np.pi*(f*t+1400*t*np.exp(-t*60)))*np.exp(-t*52)*(1-np.exp(-t*900))+.35*np.sin(2*np.pi*2*f*t)*np.exp(-t*80)*(1-np.exp(-t*900))
def cricket(b,start,stop,every,f,pan,gain):
    t=start
    while t<stop:
        x=np.zeros(int(.16*hz));q=times(.024);n=3 if rng.random()<.8 else 4
        for i in range(n):
            y=(np.sin(2*np.pi*(f*q-900*q*q)+rng.uniform(0,6))+.5*noise(.024,f*.85,min(11000,f*1.4)))*np.sin(np.pi*q/.024)**.8*(.55+.15*i);k=int(i*.034*hz);x[k:k+len(y)]+=y
        b.lay(x,t,gain*rng.uniform(.8,1.05)*smooth(t,start,start+3)*(1-.7*smooth(t,stop-2,stop)),pan);t+=every*rng.uniform(.95,1.07)
def dusk():
    d=48;b=Bed(d,True)
    # The shore of the opening, slower, further off and with less on top. Its waves come and go.
    shore=round_bed(isles/'near_shore_water.wav',d,5.2);swell=.62+.38*np.sin(2*np.pi*(np.arange(len(shore))/hz*5/d))+.18*np.sin(2*np.pi*(np.arange(len(shore))/hz*11/d+.3))
    b.x+=(.42*ringed(lambda y:band(y,90,None,1),shore)+.75*ringed(lambda y:band(y,90,1500,1),shore))*swell[:,None]*.62
    # The recording holds its breath between two waves. A little water runs on underneath.
    for ch in (0,1):
        y=band(texture(d+1,.8),110,2400,1);e=np.linspace(0,np.pi/2,hz);y[:hz]=y[:hz]*np.sin(e)+y[-hz:]*np.cos(e);b.x[:,ch]+=y[:-hz]*.028
    wind=round_bed(isles/'wind_in_trees.wav',d,9);b.x+=ringed(lambda y:band(y,120,2200,1),wind)*.085
    t=.7
    while t<d-.5:b.lay(lap(),t,rng.uniform(.10,.24),rng.uniform(-.5,.5),rng.uniform(-.5,.5));t+=rng.uniform(1.3,3.6)
    # Birds in the wood, further away than the water. A blackbird goes to roost and scolds a little.
    far=Bed(d,True)
    for at,which,pan,g in [(4.6,0,-.45,1),(12.9,1,-.45,.85),(31.2,2,-.40,1),(39.9,0,-.45,.7)]:far.lay(pitch(robin(which),rng.uniform(.97,1.03)),at,.022*g,pan)
    for i in range(7):far.lay(chink(rng.uniform(3050,3250)),21.3+i*.31+rng.uniform(-.03,.05),.026*(.6+.4*np.sin(np.pi*(i+.5)/7)),.35)
    b.x+=ringed(lambda y:band(y,900,6800,1),around(far,.42,near=.07,length=.7,lo=900,hi=5200))
    cricket(b,.5,20.5,.74,5150,.55,.022);cricket(b,24.4,46.2,.77,5080,.55,.022);cricket(b,9.4,28.8,1.02,5650,-.62,.010)
    # Those who are still here, out of earshot.
    raw=read(isles/'freesound/861594__bassimat__people-chatting-in-the-square-of-scorrano-puglia-italy.wav',2,36,140)
    talk=Bed(d,True)
    for pan,shift in ((-.35,0),(-.15,9)):
        m=np.concatenate((scramble(flat(raw,.5),(.16,.34)),scramble(flat(raw[::-1],.5),(.16,.34))))[:int((d+1)*hz)];m=band(band(m,190,820),None,1100);u=np.arange(len(m))/hz
        m*=np.clip(np.sin(2*np.pi*(u-shift)/d*3)+.35*np.sin(2*np.pi*(u-shift)/d*7)+.25,0,1)*(.5+.5*drift(d+1,1.2,0,1)[:len(m)]);k=hz;e=np.linspace(0,np.pi/2,k);m[:k]=m[:k]*np.sin(e)+m[-k:]*np.cos(e);talk.lay(m[:-k],0,.09,pan)
    b.x+=around(talk,.25);finish('Dusk',b.x,-36,.4,None)
def steps(act):
    """(lifts, lands, metres) of every step in an act, from what evening_family.py and evening_others.py wrote down."""
    for name in ('feet.json','feet_others.json'):
        p=Path(__file__).with_name(name);kept=json.loads(p.read_text()) if p.exists() else {}
        if act not in kept:continue
        if isinstance(kept[act],list):return [(u,v,.6) for u,v in kept[act]]
        out=[]
        for foot in ('left','right'):
            own=sorted((q for q in kept[act]['steps'] if q['foot']==foot),key=lambda q:q['time'])
            out+=[(a['lifts'],b['time'],float(np.hypot(b['at'][0]-a['at'][0],b['at'][1]-a['at'][1]))) for a,b in zip(own[-1:]+own,own)]
        return sorted(out,key=lambda q:q[1])
    raise SystemExit('No steps of '+act+'. Run evening_family.py and evening_others.py feet first.')
def knock(low):
    """The pole against wood. Below the surface it is duller, and the water takes the ring out of it."""
    q=times(.5);u=rng.uniform(.93,1.07);y=sum(a*np.sin(2*np.pi*h*u*q+a*9)*np.exp(-q*c*(1.5 if low else 1)) for h,a,c in [(143,.5,17),(262,.5,24),(415,.34,33),(790,.16,55),(1310,.07,80)])*(1-np.exp(-q*900))+noise(.5,500,3200)*np.exp(-q*130)*.35
    return fade(band(y,None,900,1) if low else y,.0008,.1)
def search():
    b=Bed(24,True)
    for a,z,far in steps('rescue.wade'):
        k=smooth(far,.05,.55);d=(z-a)+.7;b.lay(slosh(d,(.26+.38*k)*rng.uniform(.88,1.12),.8+.3*k,.5*(z-a)/d+.08,.10),a-.04,1);b.lay(slosh(.8,.10+.12*k,.9,.4,.05),z+.1,1)
        if k>.5:b.lay(patter(.6,16,.7),z,1)
    places=json.loads(Path(__file__).with_name('feet_others.json').read_text())['rescue.wade']['pole']
    for p in places:
        t=p['time'];low=p['at'][2]<-.05;b.lay(slosh(.7,.24,.6,.4,.16),t-.35,1);b.lay(knock(low),t,.34 if low else .30);b.lay(knock(low),t+rng.uniform(.14,.20),.12)
        if not low:                                                # and along the beam
            q=times(.6);y=(noise(.6,240,1700)*.8+noise(.6,700,3600)*.2)*np.sin(np.pi*q/.6)**1.3*(.35+.65*drift(.6,42));b.lay(fade(y,.02,.08),t+.25,.26)
    for t in (1.0,2.3,4.6,13.5,23.6):b.lay(slosh(rng.uniform(.9,1.3),rng.uniform(.14,.22),.7,.45,.08),t,1)      # the pole on its way through the water
    for _,z,far in steps('rescue.pier'):
        k=.4+.6*smooth(far,.05,.5);b.lay(band(board('sandal',k*rng.uniform(.80,1)),None,1300),z-.035,.52);b.lay(band(noise(.1,180,700)*np.sin(np.pi*times(.1)/.1)**2,None,900),z+.18,.05*k)
    b.lay(band(texture(24,.7),90,1100,1)*.045*drift(24,1.3,.4,1),0,1)          # he is never quite still
    laps(b,0,23.4,.20,(.8,2.1));x=around(b,.05).mean(1);k=int(.0061*hz);x=x+.2*np.roll(x,k)-.1*np.roll(x,int(.0137*hz))
    finish('Search',x,-33,.3,None)

# Steps on the road.
def gravel(force=1,loose=1,light=0,slow=1):
    """A sole on fine gravel: the recorded step, and single stones that grate and jump under heel and toe."""
    x=band(w.pick(w.path),105 if not light else 150,7200);d=.62;n=int(d*hz);y=np.zeros(n);x=x[:n];y[:len(x)]=x*.8;t=times(d);toe=.045+.17*slow
    e=.9*np.exp(-((t-.045)/.017)**2)+.35*np.exp(-((t-.045-.09*slow)/.05)**2)+.7*np.exp(-((t-toe)/.04)**2)*(.7+.6*rng.random())+.09*np.exp(-(t-toe)/.09)*(t>toe)
    hits=np.where(rng.random(n)<e*620/hz,rng.exponential(1,n),0)*rng.choice([-1,1],n);grit=0
    for _ in range(4):
        f=rng.uniform(1300,2600) if rng.random()<.5 else rng.uniform(2600,6200);r=np.exp(-2*np.pi*rng.uniform(280,620)/hz);grit=grit+lfilter([1-r],[1,-2*r*np.cos(2*np.pi*f/hz),r*r],hits)
    y+=grit*.42*loose+noise(d,600,4200)*e*.10*loose+np.sin(2*np.pi*(70*t-60*t*t))*np.exp(-np.maximum(0,t-.04)*30)*(t>.03)*.10*(1-.5*light)
    return fade(y,.006,.10)*force
def path():
    """The player on gravel, 1.9 steps a second like the sway of the picture. The first lands at .30 s."""
    b=Bed(5)
    for i in range(9):b.lay(gravel(rng.uniform(.85,1.1),.9,slow=.8),.30+i/1.9+rng.uniform(-.012,.012)-.045,1,.07*(-1)**i);b.lay(rub(.2)*.5,.30+i/1.9+.20,.5,-.05*(-1)**i)
    finish('Path',trees(b.x,.03),-31,.26,(.02,.12))
def beach():
    """The same steps on sand."""
    b=Bed(5)
    for i in range(9):b.lay(sand(rng.uniform(.8,1.05)),.30+i/1.9+rng.uniform(-.012,.012)-.05,1,.07*(-1)**i);b.lay(rub(.2)*.6,.30+i/1.9+.20,.5,-.05*(-1)**i)
    finish('Sand',trees(b.x,.02),-33,.26,(.02,.12))
def rub(d,force=1):
    """Clothes against each other in passing."""
    return fade(noise(d,350,3000)*np.sin(np.pi*times(d)/d)**2*(.5+.5*drift(d,30))*.12,.01,.03)*force
def road():
    """Two on the way home. The lake stays behind, and the trees close in on both sides."""
    d=27;b=Bed(d);t=times(d);wood=smooth(t,6.5,15);feet=[z for _,z,_ in steps('elin.road')]
    gone=(1-.93*smooth(t,0,19));lake=w.Bed(d);shore=round_bed(isles/'near_shore_water.wav',d,5.2);lake.x+=(shore*(1-smooth(t,2,13))[:,None]*.5+band(shore,90,900,1)*.7)*gone[:,None]*.62
    laps(lake,.4,14,.22,(1.6,3.4),.3);b.x+=lake.x
    hush=round_bed(isles/'wind_in_trees.wav',d,9);b.x+=band(hush,150,1500,1)*(.05+.09*wood)[:,None]
    walk=Bed(d);near=Bed(d);beats=np.array(feet);last=beats[-1]
    for i,z in enumerate(feet):                                      # Elin, on the left and a little ahead
        k=smooth(z,6.5,15);x=gravel(rng.uniform(.70,.86)*(1-.22*k),.85-.5*k,1,.9);x=band(x,None,7200-3200*k,1);walk.lay(x,z-.045,1,-.36+.05*(-1)**i,.15)
        if rng.random()<.5:walk.lay(rub(.24,.5),z+.22,1,-.34)
    lag=np.interp(np.arange(len(feet)),[0,len(feet)*.3,len(feet)*.62,len(feet)],[.30,.58,.36,.66])
    for i,z in enumerate(feet):                                      # the player behind her, in a time of their own
        gap=(beats[i+1]-z) if i+1<len(feet) else np.median(np.diff(beats));a=z+gap*(lag[i]+rng.uniform(-.03,.03))
        if a>d-.7:break
        k=smooth(a,6.5,15);x=gravel(rng.uniform(.9,1.08)*(1-.22*k),.95-.55*k,0,1);x=band(x,None,8200-3600*k,1);near.lay(x,a-.045,1,.05+.08*(-1)**i)
        if rng.random()<.45:near.lay(rub(.22,.8),a+.2,1,.05)
    # Open sky behind them at first, then trunks: a short, close answer to every step.
    both=walk.x+near.x;b.x+=both+(trees(both,.05)-both)*(1-wood)[:,None]+(trees(both,.13,.018,.16,300,2200)-both)*wood[:,None]
    # A small bird leaves its branch. It goes away from them, up to the right.
    at=BIRD;q=times(.5);leaves=np.where(rng.random(len(q))<90*np.exp(-q/.10)/hz,rng.exponential(1,len(q)),0);leaves=band(lfilter([1],[1,-1.2,.55],leaves),1100,6500);b.lay(fade(leaves,.002,.1),at,.28,.42);b.lay(fade(noise(.2,250,1500)*np.exp(-times(.2)*32),.004,.06),at+.01,.16,.42)
    u=at+.10
    for i in range(15):
        k=i/14;y=noise(.062,320,2600-900*k,1)*np.sin(np.pi*times(.062)/.062)**1.6;b.lay(y,u,.25*(1-k)**1.5*(1.2 if i<2 else 1),.42+.35*k);u+=.066+.018*k+rng.uniform(-.004,.004)
    finish('Road',b.x,-31,.26,(.3,.9))
BIRD=22.7

# Cloth and small things.
def fabric(speed,weight=.5,rough=.5,crumple=.5):
    """Cotton moving over itself. `speed` is a curve from 0 to 1, a sample long each."""
    s=np.asarray(speed,float);n=len(s);d=n/hz;low,mid,top=[noise(d+.01,a,z,1)[:n] for a,z in [(130,650),(420,1900),(1500,6200)]]
    # It never slides evenly. Folds catch and let go some ten times a second, the threads far quicker.
    folds=1.5*drift(d,12)[:n]**2.6+.8*drift(d,31)[:n]**3;m=(.07+1.2*folds)*(.4+.6*drift(d,85)[:n])
    x=low*s**.8*weight*1.1*(.35+.65*m)+(mid*s*.66+top*s**1.5*.30*rough)*m;hits=np.where(rng.random(n)<s*(40+330*folds)/hz,rng.exponential(1,n)**1.4,0)*rng.choice([-1,1],n)
    for f,k in [(rng.uniform(380,700),.94),(rng.uniform(900,1700),.91),(rng.uniform(1900,3000),.87)]:x+=lfilter([1-k],[1,-2*k*np.cos(2*np.pi*f/hz),k*k],hits)*.42*crumple
    return x
def bow(t,*points):
    """A curve through (time, height)."""
    a=np.array(points);y=np.interp(t,a[:,0],a[:,1]);k=int(.012*hz);return np.convolve(np.pad(y,k,'edge'),np.hanning(2*k+1)/k,'valid')
def flop(force=1,f=95):
    """Heavy cloth comes to rest against something."""
    t=times(.3);return fade((np.sin(2*np.pi*(f*t-60*t*t))*np.exp(-t*26)*.30+noise(.3,140,900)*np.exp(-t*34)*.5)*(1-np.exp(-t*160)),.004,.08)*force
def cloth():
    d=1.35;t=times(d);b=Bed(d);b.lay(fabric(bow(t,(0,0),(.06,.55),(.16,.30),(.26,.75),(.40,.30),(.52,.85),(.72,.60),(.88,.22),(1.05,.30),(1.3,0)),.7,.45,.6),0,1,.03);b.lay(flop(.7),.30,1,0);b.lay(flop(.45,120),.92,1,.05)
    q=times(.7);b.lay(fade(band(lfilter([1],[1,-.9,.5],np.where(rng.random(len(q))<150*np.exp(-q/.18)/hz,rng.exponential(1,len(q)),0)),2200,8000),.01,.1),.55,.035,.05)     # sand falls off it
    finish('Cloth',trees(b.x,.02),-31,.22,(.01,.12))
def sleeve():
    """The hand finds the cuff, draws, and the sleeve turns inside itself until it slips out."""
    d=.9;t=times(d);pull=bow(t,(0,0),(.04,.25),(.12,.18),(.22,.55),(.40,.75),(.56,.95),(.66,1),(.72,.35),(.80,.12),(.88,0));x=fabric(pull,.75,.55,.45)
    # The narrower it gets, the higher it sounds. The ribs of the cuff go by one after another.
    u=smooth(t,.12,.68);x=band(x,None,2600,1)*(1-u)+band(x,260,None,1)*u*1.15;ribs=np.cumsum(70+190*u)/hz;tick=(np.diff(np.floor(ribs),prepend=0)>0)*rng.uniform(.5,1,len(t))*pull*(t>.30)*(t<.70);x+=lfilter([1],[1,-1.45,.72],tick)*.05
    y=flop(.95,150);i=int(.665*hz);k=min(len(y),len(x)-i);x[i:i+k]+=y[:k];q=times(.12);puff=noise(.12,300,1700)*np.sin(np.pi*q/.12)**2*.34;i=int(.655*hz);x[i:i+len(puff)]+=puff
    finish('Sleeve',np.stack((x,x),1),-28,.5,(.006,.08))
def pull():
    """Up over the head, arms through, and a tug at the hem. Starts when her hands lift it, .8 s into elin.pull."""
    d=2.5;b=Bed(d);t=times(d)
    b.lay(fabric(bow(t,(0,0),(.12,.35),(.34,.60),(.55,.85),(.72,.45),(.98,0),(2.5,0)),.6,.5,.5),0,1,0)
    x=fabric(bow(t,(0,0),(.55,0),(.72,.75),(.95,.95),(1.12,.60),(1.30,.35),(1.75,.12),(2.1,0),(2.5,0)),1,.3,.7);b.lay(band(x,None,1300,1)*1.35,0,1,0)      # over her ears
    for a,pan in [(1.12,-.18),(1.42,.18)]:
        q=times(.42);b.lay(fabric(bow(q,(0,0),(.08,.5),(.24,.95),(.33,.4),(.42,0)),.6,.7,.4),a,.9,pan);b.lay(flop(.45,140),a+.30,1,pan)
    q=times(.5);b.lay(fabric(bow(q,(0,0),(.07,.85),(.15,.35),(.26,.7),(.36,.2),(.5,0)),.8,.45,.5),1.92,.9,0);b.lay(flop(.8,85),2.02,1,0)
    if w.lungs:b.lay(breath(.45,True,.5,'woman'),1.62,.55,0)
    finish('Pull',trees(b.x,.02),-28,.25,(.02,.12))
def watch():
    """A fold-over clasp: it slips along its catch, and closes."""
    b=np.zeros(int(.62*hz))
    def metal(d,parts,snap):
        t=times(d);return fade(sum(a*np.sin(2*np.pi*f*rng.uniform(.985,1.015)*t+rng.uniform(0,6))*np.exp(-t*q) for f,a,q in parts)+noise(d,2200,10000)*np.exp(-t*420)*snap,.0003,.03)
    for at,g in [(.05,.16),(.085,.10),(.135,.20)]:y=metal(.05,[(3900,.4,210),(6100,.3,260),(8300,.2,320)],.7)*g;i=int(at*hz);b[i:i+len(y)]+=y
    t=times(.09);y=noise(.09,2400,7600)*np.sin(np.pi*t/.09)**2*.05*(.3+.7*drift(.09,160));i=int(.12*hz);b[i:i+len(y)]+=y
    y=metal(.22,[(2350,.42,75),(3780,.34,95),(5420,.26,120),(7650,.14,170),(960,.30,140)],1.5)*.8;i=int(.215*hz);b[i:i+len(y)]+=y
    y=metal(.12,[(2900,.3,130),(4700,.25,160),(690,.35,150)],.6)*.28;i=int(.243*hz);b[i:i+len(y)]+=y
    t=times(.09);i=int(.22*hz);b[i:i+len(t)]+=np.sin(2*np.pi*185*t)*np.exp(-t*70)*.10*(1-np.exp(-t*600))
    finish('Watch',trees(np.stack((b,b),1),.015),-33,.5,(.002,.06))
def sit():
    """Two small steps, a hand on the stone, and down. Heels against the wall."""
    b=Bed(2.1);b.lay(sand(.55),0,1,.05);b.lay(sand(.5),.42,1,-.05)
    q=times(.12);b.lay(fade(noise(.12,200,1900)*np.exp(-q*75)*.55+np.sin(2*np.pi*165*q)*np.exp(-q*60)*.16,.002,.04),.76,.8,.22)      # the hand
    t=times(.9);b.lay(fabric(bow(t,(0,0),(.12,.35),(.30,.85),(.42,.30),(.60,.45),(.75,.15),(.9,0)),.8,.6,.3)+noise(.9,700,3800)*bow(t,(0,0),(.25,0),(.34,.5),(.55,.25),(.7,0),(.9,0))*.14*(.3+.7*drift(.9,48)),.80,.8,0)
    b.lay(flop(1.25,78),1.08,1,0)
    for a,g,pan in [(1.52,.5,.10),(1.69,.32,-.08)]:q=times(.2);b.lay(fade(noise(.2,220,2300)*np.exp(-q*62)*.40+np.sin(2*np.pi*118*q)*np.exp(-q*40)*.18,.002,.06),a,g,pan)
    if w.lungs:b.lay(breath(.55,True,.45,'man'),1.22,.6,0)
    finish('Sit',trees(b.x,.03),-31,.5,(.01,.15))
def radio():
    """Two voices on the officer's radio, taken apart until nothing can be made out."""
    x=np.zeros(int(2.0*hz));sos=butter(3,[430,2900],fs=hz,output='sos',btype='bandpass')
    for who,a,z,at,g in [('operator',2.3,3.35,.14,1),('medic',.5,1.0,1.36,.75)]:
        v,_=sf.read(root/'Tools/Audio/voices'/(who+'.wav'));v=v[int(a*hz):int(z*hz)];v=scramble(v/np.sqrt(np.mean(v*v))*.16,(.045,.085));i=int(at*hz);v=v[:len(x)-i];x[i:i+len(v)]+=v*g
    t=times(2.0);gate=np.zeros(len(t))
    for a,z in [(.05,1.24),(1.31,1.93)]:gate=np.maximum(gate,smooth(t,a,a+.004)*(1-smooth(t,z-.003,z)))
    y=sosfilt(sos,np.tanh((x+rng.normal(size=len(x))*.024*(.8+.4*drift(2,9)))*3)/3)*gate
    for z in (1.24,1.93):n=int(.065*hz);i=int(z*hz)-n;y[i:i+n]+=band(rng.normal(size=n)*.09,700,2900)
    for a in (.05,1.31):q=times(.02);i=int(a*hz);y[i:i+len(q)]+=noise(.02,900,3000)*np.exp(-q*220)*.5
    finish('Radio',trees(np.stack((y,y),1),.03),-29,.4,(.004,.05))
def files(only=()):return [p for p in sorted(stage.glob('*.m4a')) if p.stem in NAMES and (not only or p.stem in only)]
def check():
    """Decodes what the game will play."""
    for p in files():
        raw=subprocess.run(['ffmpeg','-v','error','-i',str(p),'-f','f32le','-'],check=True,capture_output=True).stdout;info=json.loads(subprocess.run(['ffprobe','-v','error','-show_streams','-of','json',str(p)],check=True,capture_output=True).stdout)['streams'][0]
        x=np.frombuffer(raw,'<f4').astype(float).reshape(-1,info['channels']);peak=abs(resample_poly(x,4,1,axis=0)).max();line=f'{p.stem:7s} {info["codec_name"]} {info["sample_rate"]} {info["channels"]}ch {len(x)/hz:7.3f} s {measure(x if x.shape[1]==2 else x[:,0]):6.1f} LUFS  true peak {20*np.log10(peak):6.1f}  DC {abs(x.mean(0)).max():.5f}'
        if p.stem in LOOPS:
            y=x.mean(1);n=hz//2;edge=np.concatenate((y[-n:],y[:n]));bands=[(120,400),(400,1200),(1200,4000),(4000,10000)]
            def levels(z):return np.array([10*np.log10(np.mean(band(z,*q)[200:]**2)+1e-14) for q in bands])
            jump=levels(edge[n:])-levels(edge[:n]);usual=np.array([levels(y[i+n:i+2*n])-levels(y[i:i+n]) for i in range(0,len(y)-2*n,n)]);step=abs(y[0]-y[-1]);d2=abs(np.diff(edge,2))[n-3:n+2].max()
            line+=f'\n        seam: step {step:.5f} (99.9% inside {np.percentile(abs(np.diff(y)),99.9):.5f}), bend {d2:.5f} ({np.percentile(abs(np.diff(y,2)),99.9):.5f}); half a second before and after differ by '+' '.join(f'{a:+.1f}' for a in jump)+' dB, elsewhere up to '+' '.join(f'{a:.1f}' for a in np.percentile(abs(usual),95,axis=0))
        print(line,flush=True)
def look(only):
    for p in files(only):
        x,_=sf.read(work/(p.stem+'.wav'));g=-20*np.log10(abs(x).max())-.5
        subprocess.run(['ffmpeg','-y','-v','error','-i',str(p),'-lavfi',f'aformat=channel_layouts=mono,volume={g}dB,asplit[a][b];[a]showwavespic=s=1500x140:colors=white,format=rgb24[w];[b]showspectrumpic=s=1500x420:legend=0:scale=log:drange=85:color=magma,format=rgb24[s];[w][s]vstack',str(work/(p.stem+'.png'))],check=True)
SOUNDS=dict(Dusk=dusk,Music=music,Click=click,Cloth=cloth,Watch=watch,Sit=sit,Sleeve=sleeve,Pull=pull,Radio=radio,Search=search,Sand=beach,Path=path,Road=road)
# Of ten draws, the one in which a speech recogniser made out the least.
DRAW=dict(Radio=2)
NAMES=set(SOUNDS);LOOPS={'Dusk','Music','Search'}
if __name__=='__main__':
    if sys.argv[1:]==['check']:sys.exit(check())
    if sys.argv[1:2]==['look']:sys.exit(look(sys.argv[2:]))
    for name,make in SOUNDS.items():
        if len(sys.argv)<2 or name in sys.argv[1:]:
            rng=w.rng=np.random.default_rng(DRAW.get(name,1942+sum(map(ord,name))));make()
