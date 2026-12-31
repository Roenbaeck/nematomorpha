"""Build the sounds of scene 2: water, boards, sand, breath, phone, siren and crew. No score.

The water is cut from recordings (the shore of Eye the Isles, the splash of the opening) and
given its gurgle by thousands of small bubbles, each a damped sine that rises as it nears the
surface. Steps are recordings too. The rest is synthesised here. Loops are laid out on a ring,
so whatever runs past the end carries on at the start.

    python sound.py [name ...]        writes Stage/Shallows/<name>.m4a and prints its level
    python sound.py feet              when the feet lift and land in the acts, to compare with the lists below

The recordings are looked for in the author's other games, in the folders beside this one or where GAMES says.
"""
from pathlib import Path
import json,math,os,re,subprocess,sys
import numpy as np
import soundfile as sf
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly,fftconvolve,lfilter
root=Path(__file__).resolve().parents[2]
work=root/'work/shallows';stage=root/'Sources/Kitchen/Stage/Shallows'
games=Path(os.environ.get('GAMES',root.parent));isles=games/'eyetheisles/AudioSources'
hz=24000
rng=np.random.default_rng(1852)

def times(d):return np.arange(int(round(hz*d)))/hz
def smooth(x,a,b):
    x=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return x*x*(3-2*x)
def band(x,lo,hi,order=2):
    if lo and hi:s=butter(order,[lo,hi],fs=hz,output='sos',btype='bandpass')
    else:s=butter(order,lo or hi,fs=hz,output='sos',btype='highpass' if lo else 'lowpass')
    return sosfilt(s,x,axis=0)
def noise(d,lo,hi,order=2):
    x=band(rng.normal(size=len(times(d))),lo,hi,order);return x/np.std(x)*.25
def drift(d,rate,low=0,high=1):
    """A slow random curve from low to high, about `rate` turns a second."""
    n=max(4,int(d*rate)+4);y=rng.uniform(low,high,n);t=times(d)*rate;i=np.minimum(t.astype(int),n-2);f=t-i
    return y[i]+(y[i+1]-y[i])*(f*f*(3-2*f))
def read(path,start=0,length=None,low=None):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(start),*(['-t',str(length)] if length else []),'-i',str(path),
                        '-af','pan=mono|c0=c0','-ar',str(hz),'-f','f32le','-'],check=True,capture_output=True).stdout
    x=np.frombuffer(raw,'<f4').astype(float)
    return band(x,low,None) if low else x
def fade(x,a=.004,b=.02):
    x=np.array(x,float);i,j=max(1,int(a*hz)),max(1,int(b*hz));i=min(i,len(x)//2);j=min(j,len(x)//2)
    x[:i]*=np.linspace(0,1,i);x[-j:]*=np.linspace(1,0,j);return x
def pitch(x,k):
    """Play faster (k above 1) or slower."""
    return np.interp(np.arange(0,len(x)-1,k),np.arange(len(x)),x)
class Bed:
    """A stereo stretch that sounds are laid into. A ring joins its end to its start."""
    def __init__(s,duration,ring=False):s.x=np.zeros((int(round(hz*duration)),2));s.ring=ring
    def lay(s,x,at,gain=1,pan=0,wide=0):
        """`pan` runs from -1, left, to 1. `wide` gives one ear a late, faint copy. No short delays:
        a phone adds its two speakers together, and they would hollow out the sound."""
        n=len(s.x);k0=int(hz*(.011+.02*abs(wide)));dry=np.asarray(x)*gain;soft=np.zeros(len(dry)+k0);soft[:len(dry)]=dry;soft[k0:]+=dry*.8*abs(wide)
        for ch,k in enumerate(np.sqrt([1-pan,1+pan])):
            i=int(round(hz*at));x=soft if wide and (ch==0)==(wide>0) else dry
            if s.ring:
                np.add.at(s.x[:,ch],(i+np.arange(len(x)))%n,x*k)
            elif i<n:
                a=max(0,-i);b=min(len(x),n-i)
                if b>a:s.x[i+a:i+b,ch]+=x[a:b]*k

# Water. Flattened recordings give the texture, an envelope gives the movement.
def flat(x,w=.09):
    n=int(w*hz);e=np.sqrt(np.convolve(x*x,np.hanning(n)/np.hanning(n).sum(),'same'))
    return x/(e+.15*np.sqrt(np.mean(x*x)))*.2
shore=flat(read(isles/'near_shore_water.wav',low=110))
# Elin laughs from 2.1 s. Nothing of that belongs here.
spray=flat(read(root/'Tools/Opening/Splash.wav',.08,1.82,low=110))
def texture(d,k=1,which=None):
    """Recorded water of any length, from overlapping pieces that never repeat in step."""
    n=len(times(d));out=np.zeros(n+hz);i=0
    while i<n:
        src=which if which is not None else (shore if rng.random()<.5 else spray)
        g=int(rng.uniform(.28,.5)*hz);a=rng.integers(0,len(src)-int(g*max(k,1)*1.12)-2)
        y=pitch(src[a:a+int(g*k*1.1)+2],k*rng.uniform(.93,1.08))[:g];w=np.sin(np.pi*np.arange(len(y))/len(y))**2
        out[i:i+len(y)]+=y*w;i+=g//2
    return out[:n]
def bubble(r,rise):
    """One bubble of radius r millimetres, after Minnaert and van den Doel."""
    f=3260/r;d=130/r+.0072*(r/1000)**-1.5
    t=times(min(.34,6.5/d));ph=2*np.pi*(f*t+.5*f*rise*d*t*t)
    return np.sin(ph)*np.exp(-d*t)*(1-np.exp(-t*f*1.6))
def bubbles(d,rate,small=.7,large=7,slope=1.7,rise=.045):
    """A cloud. `rate` is bubbles a second, as a number or a curve over the length."""
    n=len(times(d));rate=np.broadcast_to(rate,n);out=np.zeros(n+hz//2)
    at=np.flatnonzero(rng.random(n)<rate/hz)
    for i in at:
        u=rng.random();a,b=small**(1-slope),large**(1-slope);r=(a+(b-a)*u)**(1/(1-slope))
        y=bubble(r,rise*rng.uniform(.3,1.7))*(r/large)**.9*rng.uniform(.15,1)**1.6;out[i:i+len(y)]+=y
    return out
def slosh(d,force=1,depth=.5,peak=.32,bright=.5):
    """Water pushed aside once. `depth` adds weight below 400 Hz, `bright` the spray on top."""
    t=times(d);p=peak*d;e=np.where(t<p,(t/p)**1.7,np.exp(-(t-p)/(d*.21)))*smooth(d-t,0,d*.2)
    e*=1+.38*(drift(d,13,-1,1)+.6*drift(d,29,-1,1))
    low=band(texture(d,.62),70,460,1)*e**.9*2.2*depth
    mid=band(texture(d,.8),260,2700,1)*e*.8
    top=band(texture(d,1.05),1300,8600,1)*e**1.7*bright*.85
    x=low+mid+top;b=bubbles(d,(26+150*force)*np.roll(e,int(.08*hz))**1.3,.8,4+7*depth,1.75)*.34
    out=np.zeros(max(len(x),len(b)));out[:len(x)]+=x;out[:len(b)]+=b
    return fade(out,.01,.12)*force
def patter(d,rate,force=1):
    """Drops that fall back on the surface."""
    t=times(d);return bubbles(d,rate*np.exp(-t/(d*.36)),.55,2.4,1.5,.05)*.24*force
def lap(force=1):
    """A small wave against a post, or against someone standing still."""
    d=rng.uniform(.55,.95);x=slosh(d,.4*force,.55,rng.uniform(.25,.5),.16);y=bubbles(d*.7,rng.uniform(5,17),2,8,1.6,.05)*.23*force
    x[:len(y)]+=y[:len(x)];return x
def drop(on='water',force=1):
    if on=='water':
        r=rng.uniform(1.1,2.6);y=np.zeros(int(.16*hz));b=bubble(r,.05)[:int(.12*hz)];i=int(rng.uniform(.012,.024)*hz)
        y[:int(.003*hz)]+=noise(.003,1500,9000)*.35;y[i:i+len(b)]+=b*.7;return fade(y,.0004,.03)*force*.4
    t=times(.07);f=rng.uniform(480,900)
    return fade(noise(.07,900,7000)*np.exp(-t*330)*.8+np.sin(2*np.pi*f*t)*np.exp(-t*95)*.14,.0004,.02)*force*.4
def laps(b,a,z,gain,every=(.8,2),pan=.35):
    t=a
    while t<z:b.lay(lap(),t,gain*rng.uniform(.5,1),rng.uniform(-pan,pan),rng.uniform(-.4,.4));t+=rng.uniform(*every)

# Feet, from recordings of real steps.
def onsets(x,gap,level):
    e=np.sqrt(np.convolve(x*x,np.ones(240)/240,'same'));out=[];i=0
    while i<len(e):
        if e[i]>level*e.max():out.append(i);i+=int(gap*hz)
        else:i+=60
    return out
def bank(path,start,length,gap,level,size,low):
    x=read(path,start,length,low);cuts=[]
    for i in onsets(x,gap,level):
        a=max(0,i-int(.035*hz));y=x[a:a+int(size*hz)]
        if len(y)==int(size*hz):cuts.append(fade(y/np.sqrt(np.mean(y*y)+1e-12)*.09,.006,.09))
    return cuts
# "Better Boots Dirt Path" by goochiano, freesound.org/s/632363, CC0.
path=bank(games/'worldfarther/.build/recorded-world-audio/sources/dirt-boots.mp3',20,24,.42,.3,.46,90)
planks=[c for c in np.split(read(games/'eyetheisles/EyeTheIsles/Resources/Audio/steps_wood.wav',low=70)[:int(3.2*hz)],8)]
planks=[fade(c/np.sqrt(np.mean(c*c))*.09,.004,.08) for c in planks]
def pick(cuts):
    y=cuts[rng.integers(len(cuts))];return pitch(y,rng.uniform(.93,1.07))
def sand(force=1,wet=0,shoe=True):
    """A step on sand: the sole sinks, then grains slide under it."""
    x=band(pick(path),None,2600 if shoe else 1500)*(1 if shoe else .7);d=len(x)/hz;t=times(d)[:len(x)]
    e=np.exp(-((t-.07)/.05)**2)+.8*np.exp(-((t-.21)/.07)**2)
    x=x+noise(d,700,3600)[:len(x)]*e*.26*(.5+.5*drift(d,60,0,1)[:len(x)])+np.sin(2*np.pi*(74*t-70*t*t))*np.exp(-t*30)*.10*(t>.03)
    if wet:
        s=band(texture(d,1),260,3000)*e*.5;b=bubbles(d,60*e,.8,4)*.25;x=x+s[:len(x)]*wet+b[:len(x)]*wet
    return fade(x,.008,.08)*force
def board(kind='bare',force=1,wet=0):
    """A step on the pier. Bare soles land softly and stick, sandals slap once more against the heel."""
    x=pick(planks);d=.42;y=np.zeros(int(d*hz));n=min(len(x),len(y));t=times(d)
    body=band(x[:n],None,900 if kind=='bare' else 2400);y[:n]+=body*(1.15 if kind=='bare' else 1)
    y+=sum(w*np.sin(2*np.pi*f*rng.uniform(.95,1.05)*np.maximum(0,t-.035))*np.exp(-np.maximum(0,t-.035)*k)*(t>.035) for f,k,w in [(96,24,.13),(171,34,.07),(288,46,.035)])
    if kind=='bare':
        y+=noise(d,380,2600)*np.exp(-np.maximum(0,t-.038)*85)*(t>.036)*.22
    else:
        a=rng.uniform(.105,.14);y+=noise(d,900,5200)*np.exp(-np.maximum(0,t-a)*120)*(t>a)*.24+noise(d,250,1200)*np.exp(-np.maximum(0,t-a)*70)*(t>a)*.10
    if wet:
        y+=band(noise(d,700,6500),None,6500)*np.exp(-np.maximum(0,t-.036)*130)*(t>.034)*.36*wet
        k=rng.uniform(.17,.23);y+=noise(d,1400,5200)*np.exp(-((t-k)/.022)**2)*.05*wet;b=bubbles(.3,30,.6,2.2,1.5)[:len(y)];y[:len(b)]+=b*.10*wet
    return fade(y,.002,.06)*force

# Breath. voices.py lets the design model pant without a word. Here the breaths are cut apart.
def breaths(name):
    x,_=sf.read(work/'voice/styles'/(name+'.wav'));x=band(x,150,None);n=int(.03*hz);l=10*np.log10(np.convolve(x*x,np.ones(n)/n,'same')+1e-12);top=np.percentile(l,97);out=[];into=[];i=0
    on=l>top-38
    while i<len(x):
        if not on[i]:i+=1;continue
        j=i
        while j<len(x) and on[j]:j+=1
        # A strong breath out may run straight into a faint one in.
        y=x[i:j];loud=l[i:j]>top-17;k=len(y)
        if loud.any():
            k=len(loud)-int(np.argmax(loud[::-1]));o=y[:k]
            if len(o)>.12*hz:out.append(fade(o/np.sqrt(np.mean(o*o))*.1,.012,.05))
        rest=y[k:] if loud.any() else y
        if len(rest)>.14*hz:into.append(fade(rest/np.sqrt(np.mean(rest*rest))*.1,.03,.06))
        i=j+1
    return out,into
lungs={k:breaths(n) for k,n in dict(man='breathman',woman='breathwoman',effort='effortman').items()} if (work/'voice/styles/effortman.wav').exists() else {}
def breath(d,out=True,force=1,who='man'):
    """One breath, stretched or cut to about d seconds. Harder breaths are brighter."""
    own=lungs[who][0 if out else 1] or lungs['man'][1];y=own[rng.integers(len(own))];k=np.clip(len(y)/(d*hz),.82,1.22);y=pitch(y,k)
    if not out:y=band(y,420,None,1)*1.5
    n=min(len(y),int(d*1.15*hz));y=fade(y[:n],.02,min(.12,n/hz/3));return band(y,None,2600+4200*min(1,force))*force
def panting(b,a,z,period,force,who,pan,wide=0):
    """In and out until z. `period` and `force` may change along the way, given as (start, end)."""
    t=a
    while t<z:
        u=(t-a)/(z-a);p=(period[0]+(period[1]-period[0])*u)*rng.uniform(.9,1.12);f=(force[0]+(force[1]-force[0])*u)*rng.uniform(.75,1.15)
        b.lay(breath(p*.42,False,f*.55,who),t,1,pan,wide);b.lay(breath(p*.5,True,f,who),t+p*.46,1,pan,wide);t+=p

def trees(x,level=.05,near=.09,length=.5,lo=250,hi=2600):
    """What comes back from the wood round the cove, a little later and duller, different in each ear."""
    out=np.array(x);n=int((near+length)*hz);t=np.arange(n)/hz
    for ch in range(2):
        r=np.random.default_rng(40+ch).normal(size=n)*np.where(t>near,np.exp(-(t-near)/(length*.28)),0);r=band(r,lo,hi);r/=np.sqrt(np.sum(r*r))
        out[:,ch]+=fftconvolve(x.mean(1),r)[:len(x)]*level
    return out

def loudness(path):
    log=subprocess.run(['ffmpeg','-hide_banner','-i',str(path),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    tail=log[log.rindex('Summary'):];return float(re.search(r'I:\s+(-?[\d.]+)',tail)[1]),float(re.search(r'Peak:\s+(-?[\d.]+|-inf)',tail)[1])
def master(name,x,target,ceiling=.8,ends=(.02,.25)):
    """Set the loudness, hold back the sharpest peaks and write it. No ends on a loop."""
    x=band(np.array(x),None,10500) if not ends else x
    if ends:x=np.stack([fade(x[:,c],*ends) for c in (0,1)],1)
    work.mkdir(parents=True,exist_ok=True);stage.mkdir(parents=True,exist_ok=True);wav=work/(name+'.wav')
    for _ in range(3):
        sf.write(wav,x,hz,subtype='FLOAT');now,_=loudness(wav);x=x*10**((target-now)/20);x=ceiling*np.tanh(x/ceiling) if abs(x).max()>ceiling*.55 else x
    sf.write(wav,x,hz,subtype='FLOAT');out=stage/(name+'.m4a')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(wav),'-c:a','alac','-sample_fmt','s16p','-map_metadata','-1',str(out)],check=True)
    i,p=loudness(out);seam=abs(x[0]-x[-1]).max() if not ends else 0
    print(f'{name:8s} {len(x)/hz:7.3f} s  {i:6.1f} LUFS  peak {p:5.1f} dBFS'+(f'  step at the seam {seam:.4f}, largest inside {abs(np.diff(x,axis=0)).max():.4f}' if not ends else ''),flush=True)

# The scene. Times count from the start of each stretch, as in README.md. Feet are (lifts, lands)
# in seconds, read from record['plants'] of the acts in acts_elin, acts_tomas and acts_others.
def stride(b,step,force,deep,pan,side,bright=None):
    """A leg brought forward through water. The water is loudest in the middle of the swing."""
    lift,land=step;d=(land-lift)+.45;bright=.62-.5*deep if bright is None else bright
    b.lay(slosh(d,force,.15+.8*deep,.5*(land-lift)/d,bright),lift,1,pan,side);b.lay(patter(.7,55*(1-deep)+8,force),lift+.6*(land-lift),1-.5*deep,pan)
def wade():
    """Tomas over the sand and out to SPOT, without a break in his step."""
    b=Bed(16)
    # Dry sand, the wet edge, then ankle, knee and hip.
    for t,w in [(.02,0),(.63,0),(1.50,.5)]:b.lay(sand(.55,wet=w),t-.03,1,.30)
    feet=[(1.63,2.43),(2.50,3.30),(3.43,4.30),(4.37,5.27),(5.40,6.40),(6.53,7.53),(7.70,8.80),(8.97,10.10),(10.27,11.50),(11.70,12.30)]
    for i,f in enumerate(feet):
        deep=smooth(f[1],2.2,10);stride(b,f,(.60+.12*deep)*(1-.4*smooth(f[1],8.5,12.3))*rng.uniform(.9,1.08),deep,.28-.013*f[1],.3*(-1)**i)
        if deep<.3:b.lay(sand(.35*(1-deep),wet=1),f[1]-.03,1,.28)
    b.lay(slosh(1.5,.34,.9,.4,.08),12.7,1,.12);b.lay(slosh(1.7,.24,.85,.45,.05),13.4,1,.06)   # he turns to face the pier
    laps(b,.4,15.2,.20);laps(b,12.9,15.3,.42,(.5,1.1),.2)
    master('Wade',trees(b.x,.05),-31)
def climb():
    """Elin swims to the ladder, comes up it and stands dripping on the boards."""
    b=Bed(16)
    for i,t in enumerate([.63,2.37,4.13]):                          # breaststroke
        s=(-1)**i;b.lay(slosh(1.35,.62,.5,.32,.36),t-.43,1,-.38+.05*t,.25*s);b.lay(slosh(1,.26,.8,.4,.08),t+.55,1,-.36+.05*t);b.lay(patter(.6,50,.7),t+.1,1,-.34+.05*t)
    def rail(f,force):
        t=times(.5);x=sum(w*np.sin(2*np.pi*f*k*t+rng.uniform(0,6))*np.exp(-t*q) for k,q,w in [(1,19,.5),(2.76,30,.32),(5.4,48,.17),(8.93,80,.08)])
        return fade((x*.5+noise(.5,600,5000)*np.exp(-t*110)*1.1)*(1-np.exp(-t*1800))*.23*force,.0008,.1)
    # Hands on wet steel, feet on wooden rungs, and the water that comes up with her.
    for t,f in [(4.53,.7),(4.97,.9),(5.93,.75),(6.37,.7),(7.13,.75),(7.90,.7),(8.60,.65),(9.17,.55)]:b.lay(rail(rng.uniform(170,240),f),t-.02,1,-.05+rng.uniform(-.04,.04))
    for t,f in [(5.73,.3),(6.60,.6),(7.47,.9),(8.30,.9)]:b.lay(board('bare',f,1),t-.03,1,-.03);b.lay(rail(rng.uniform(120,150),.16*f),t)
    b.lay(slosh(1.5,.75,.7,.35,.45),5.15,1,-.08);b.lay(slosh(1.1,.42,.5,.3,.4),6.1,1,-.06)
    t=times(9.5);run=smooth(t,.1,.9)*np.exp(-np.maximum(0,t-1.4)/1.75);w=np.zeros(len(t))
    w+=band(texture(9.5,1.25),1100,7600)*run*.26*(.6+.4*drift(9.5,9))
    x=bubbles(9.5,150*run,.6,3.2,1.6,.05)*.20;x[:len(w)]+=w;b.lay(x,5.6,1,-.04,.2)
    for t,f in [(9.13,.95),(10.40,.8),(11.0,.9),(11.5,.8),(11.77,.45),(12.70,.5),(13.27,.4)]:b.lay(board('bare',f*1.9,1),t-.03,1,rng.uniform(-.06,.08));b.lay(patter(.4,30,.5),t+.1,1,.02)
    t=8.6
    while t<15.6:b.lay(drop('wood' if rng.random()<.72 else 'water',rng.uniform(.4,1)),t,1.5,rng.uniform(-.12,.14));t+=rng.exponential(.06+.052*max(0,t-9.2))+.02
    panting(b,9.7,14.8,(1.25,1.9),(.42,.16),'woman',.03);laps(b,.3,15.2,.20)
    master('Climb',trees(b.x,.04),-29)
def under():
    """He is drawn in under the boards. A slosh, a gulp of air, bubbles that thin out, the lake."""
    b=Bed(9);laps(b,.1,1.6,.30,(.5,1),.2)
    b.lay(slosh(1.5,.32,.8,.55,.06),.85,1,-.05)                     # he bends forward
    b.lay(slosh(.8,.50,.6,.35,.22),2.38,1,.02,.2);b.lay(slosh(.75,.42,.7,.4,.14),2.52,1,-.04,-.2)
    b.lay(slosh(1.7,1.25,1.25,.42,.16),2.62,1.1,0,.3)               # and is gone
    t=times(1.5);sway=np.exp(-((t-.72)/.34)**2);b.lay(band(texture(1.5,.4),45,210)*sway*2.6,2.7)
    # The water closes: one large bubble under the planks, then its followers.
    for at,r,g in [(3.56,24,.62),(3.67,16,.46),(3.86,19,.36),(4.13,12,.26),(4.38,15,.20)]:b.lay(bubble(r,.12),at,g,rng.uniform(-.1,.1))
    t=times(4.2);b.lay(bubbles(4.2,115*np.exp(-t/.85)+5*np.exp(-t/2.2),1.1,10,1.45,.06)*.42,3.5,1,0,.4)
    b.lay(slosh(1.9,.42,.9,.3,.06),3.75,1,.05);b.lay(slosh(2,.22,.8,.35,.04),4.9,1,-.12);laps(b,5.8,8.3,.26,(.7,1.4))
    # Under the pier the hollow space colours it a little.
    x=b.x;k=int(.0061*hz);x[k:]+=x[:-k]*.24;k=int(.0137*hz);x[k:]-=x[:-k]*.13
    # Elin runs over the boards to the edge and drops to her knees, above it all. Times from elin.edge.
    e=Bed(9)
    for t,f in [(5.0,.8),(5.47,.95),(5.93,1),(6.40,.9),(6.57,.6)]:e.lay(board('bare',f*.62,.8),t-.03,1,rng.uniform(-.08,.05))
    for t,f in [(7.1,.8),(7.45,.6)]:e.lay(band(board('bare',f*.75,.3),None,1500),t,1,.04)
    master('Under',x+e.x,-26)
def wait():
    """Sara turns round in the shallows. Then the lake goes back to what it was, and nothing comes up."""
    b=Bed(16)
    for f,pan in [((1.13,1.30),.34),((1.63,1.85),.33)]:stride(b,f,.62,.45,pan,.3*(-1)**(pan<.34),.5)
    # Small waves under the boards, further and further apart, and water that drips from Elin.
    laps(b,.4,5.5,.34,(.7,1.4));laps(b,6,14.6,.22,(1.7,3.2),.25)
    x=b.x;k=int(.0061*hz);x[k:]+=x[:-k]*.24;k=int(.0137*hz);x[k:]-=x[:-k]*.13
    t=.3
    while t<13:b.lay(drop('wood' if rng.random()<.6 else 'water',rng.uniform(.3,.8)),t,1.1,rng.uniform(-.1,.1));t+=rng.exponential(.25+.09*t)+.05
    master('Wait',trees(b.x,.05),-34)
def alarm():
    """Sara comes closer, stops, and wades on to look."""
    b=Bed(7.5)
    for f,k,pan in [((2.23,2.80),.85,.30),((4.80,5.20),.7,.26),((5.37,6.10),.7,.22),((6.33,6.53),.4,.20)]:stride(b,f,k,.45,pan,.3 if k==.8 else -.3,.5)
    for t in (6.36,6.44):b.lay(slosh(.8,.32,.5,.2,.4),t,1,.20)      # her hands
    laps(b,.1,6.8,.30);laps(b,2.9,4.7,.4,(.5,.9),.4)
    master('Alarm',trees(b.x,.06),-31)
def telephone(x,level=.0035):
    """Through the small speaker of a phone, with a trace of line noise."""
    d=len(x)/hz;x=x+rng.normal(size=len(x))*level*(.7+.6*drift(d,3));s=butter(4,[300,3400],fs=hz,output='sos',btype='bandpass')
    x=sosfilt(s,x);x=x+.32*sosfilt(butter(2,[1100,2300],fs=hz,output='sos',btype='bandpass'),x);return np.tanh(x*1.5)/1.5
def dial():
    """One, one, two. A click, and one ring as it sounds in Sweden, 425 Hz, before somebody answers."""
    t=times(2.2);x=np.zeros(len(t))
    for at,f in [(.08,1209),(.31,1209),(.58,1336)]:x+=.17*(np.sin(2*np.pi*697*t)+np.sin(2*np.pi*f*t))*smooth(t,at,at+.006)*smooth(-t,-at-.115,-at-.105)
    for at in [.86,1.98]:i=int(at*hz);y=noise(.05,500,3000)*np.exp(-times(.05)*140)*.5;x[i:i+len(y)]+=y
    x+=.21*np.sin(2*np.pi*425*t)*smooth(t,1.02,1.035)*smooth(-t,-1.98,-1.965)
    x=telephone(x*1.15,.006*1);x*=smooth(t,0,.02);master('Dial',np.stack((x,x),1),-23,ends=(.01,.05))
def cross():
    """Sara wades to SPOT, Elin goes over the boards and in on the other side, Johan runs out."""
    b=Bed(7)
    for i,f in enumerate([(1.23,1.80),(1.93,2.57),(2.77,3.27),(3.40,3.97),(4.10,4.70),(4.83,5.33)]):stride(b,f,.78*(.8 if i==5 else 1),.55+.05*i,.02+.03*(-1)**i,.3*(-1)**i,.36)
    # Elin: up from her knees, over the boards, down on the edge, and in. She slides, it is not a dive.
    for t,f in [(.40,.3),(1.0,.35),(2.30,.95),(3.0,1),(3.17,.8),(3.85,.5),(4.1,.3),(4.25,.3)]:b.lay(board('bare',f,.9),t-.03,1,-.02-.09*t)
    b.lay(slosh(.7,.5,.4,.4,.4),4.33,1,-.34)
    x=read(root/'Tools/Opening/Splash.wav',.62,1.35,low=60);x=pitch(x,.9);t=times(len(x)/hz)[:len(x)]
    b.lay(fade(band(x,None,4600)*np.minimum(1,t/.08)*np.exp(-np.maximum(0,t-.42)/.33),.01,.2),4.55,.46,-.34,.3)
    b.lay(slosh(1.4,1.05,1.2,.28,.3),4.42,1,-.34,-.3);b.lay(bubbles(1.6,140*np.exp(-times(1.6)/.45),.9,11,1.5)*.34,4.85,1,-.32);b.lay(patter(1.1,90),5.0,1,-.34)
    for t in [5.55,6.15]:b.lay(slosh(.85,.42,.7,.35,.22),t,.8,-.3,.2)
    for t in [.40,.67,1.0]:b.lay(sand(1.1,shoe=False),t,.9,.46-.05*t)
    b.lay(sand(1,1,False),1.10,.9,.41)
    for i,(t,u) in enumerate([(1.13,0),(1.60,.12),(1.93,.3)]):b.lay(slosh(.55+.15*u,1.15,.3+.6*u,.22,1-.5*u),t-.06,1,.40-.05*t,.3*(-1)**i);b.lay(patter(.6,130-60*u),t+.12,1,.40-.05*t)
    for i,f in enumerate([(1.95,2.53),(2.40,2.90),(3.0,3.43),(3.60,4.03),(4.13,4.70),(4.83,5.13)]):stride(b,f,1.05-.07*i,.5+.08*i,.40-.05*f[1],.3*(-1)**i,.55-.07*i)
    for t,q in [(5.65,.28),(5.95,.02),(6.2,.26)]:b.lay(slosh(.9,.42,.6,.25,.34),t,1,q)      # hands go down
    panting(b,3.9,6.8,(.95,.8),(.24,.34),'man',.14)
    master('Cross',trees(b.x,.06),-24.5)
def search():
    """Three people feel along the bottom and find nothing."""
    b=Bed(8,True)
    for who,pan,lung,start,gap in [('sara',-.04,'woman',.2,1.45),('johan',.30,'man',.75,1.2),('elin',-.42,'woman',1.1,1.72)]:
        t=start;far=.6 if who=='elin' else 1
        while t<start+8-gap*.55:
            f=rng.uniform(.5,1)*far
            b.lay(slosh(rng.uniform(.75,1.25),f,rng.uniform(.6,1),rng.uniform(.25,.5),rng.uniform(.12,.42)),t,1,pan+rng.uniform(-.06,.06),rng.uniform(-.4,.4))
            if rng.random()<.6:b.lay(patter(.7,60,f),t+rng.uniform(.3,.6),1,pan)
            if rng.random()<.4:b.lay(slosh(.6,f*.6,.5,.3,.4),t+rng.uniform(.35,.6),1,pan)
            t+=gap*rng.uniform(.8,1.2)
        if who!='elin':panting(b,start+.4,start+7.6,(1.12,1.12),(.24,.24),lung,pan)
    b.lay(bubbles(8,7,1.5,8,1.5)*.2,0);laps(b,0,7.5,.2)
    master('Search',wet(b),-26,ends=None)
def wet(b):
    """The echo from the trees, run round the ring as well."""
    n=len(b.x);return trees(np.tile(b.x,(2,1)),.05)[n:]
def run():
    """The player along the pier in sandals."""
    b=Bed(5);t=.06;i=0
    while t<4.75:
        b.lay(board('sandal',rng.uniform(.82,1.08)),t,1,.10*(-1)**i);b.lay(noise(.16,180,900)*np.sin(np.pi*times(.16)/.16)**2*.035,t+.16,1,-.05*(-1)**i);t+=rng.uniform(.335,.365);i+=1
    panting(b,1.3,4.9,(.72,.68),(.12,.22),'man',0);master('Run',trees(b.x,.03),-27)
def found():
    """Johan and Sara haul him in backwards. Slower at the sand, where he gets heavy."""
    b=Bed(14);t=times(13.2)
    pull=np.interp(t,[0,.5,1.5,5,5.9,6.8,8.6,9.7,10.4,11.5,12,12.6,13.2],[0,0,1,1,.55,.9,.62,.18,.62,.5,.15,.5,.1]);shallow=smooth(t,6,10)
    x=(band(texture(13.2,.72),90,900)*(1.1-.7*shallow)+band(texture(13.2,1),700,4800)*(.24+.30*shallow))*pull**.8*(.5+.5*drift(13.2,1.6))
    b.lay(x*.62,0,1,.02,.5)
    johan=[(.90,1.73),(2.10,2.77),(2.93,3.60),(3.97,4.63),(4.80,5.50),(6.13,6.97),(7.13,7.97),(8.53,10.27),(10.50,11.77),(12.87,13.40)]
    sara=[(.73,.83)]+johan                                         # in step with him, on the other side
    for lung,pan,start,feet in [('effort',.16,.1,johan),('woman',-.14,.52,sara)]:
        for i,f in enumerate(feet):
            u=smooth(f[1],3.5,8)
            if f[1]<9:stride(b,(f[0]+.06*(lung=='woman'),f[1]+.06*(lung=='woman')),(.95-.4*u)*rng.uniform(.88,1.1),.8-.7*u,pan,.3*(-1)**i,.22+.42*u)
            if f[1]>7:b.lay(sand(.85,1,False),f[1]-.04+.05*(lung=='woman'),1,pan)
        panting(b,start+.3,13.4,(1.12,.9),(.34,.62),lung,pan*.9)
    # Elin behind them, until she stops.
    for i,f in enumerate([(.67,1.67),(1.80,2.77),(2.90,3.80),(3.90,4.83),(4.93,6.27),(6.47,7.33)]):stride(b,f,.33,.85,-.05,-.5*(-1)**i)
    # She starts back from her own hand (acts_elin.py: FLINCH), shakes it and brushes it off. The drops reach the lake a moment after each throw.
    b.lay(breath(.30,False,1.25,'woman'),9.98,1,.2);b.lay(breath(.62,True,.62,'woman'),10.55,1,.2);b.lay(breath(.40,False,.6,'woman'),11.6,1,.2);b.lay(breath(.8,True,.5,'woman'),12.05,1,.2)
    for a,g in [(10.43,.98),(10.75,.85),(11.08,.67),(11.44,.41)]:
        for _ in range(int(3+6*g)):b.lay(drop('water',g*rng.uniform(.45,1.15)),a+rng.uniform(.14,.40),1.25,.2+rng.uniform(-.12,.12))
    for a in (12.26,12.70):
        q=times(.24);b.lay(fade(noise(.24,700,5200)*np.sin(np.pi*q/.24)**1.5*.16,.01,.04),a,1,.2)
    for a,g in [(10.15,.6),(11.0,.7),(12.35,.75)]:                  # wet weight on wet sand
        q=times(.5);y=band(texture(.5,.8),120,1500)*np.sin(np.pi*q/.5)**1.4*.55+noise(.5,500,3000)*np.sin(np.pi*q/.5)**2*.10*(.4+.6*drift(.5,50));b.lay(fade(y,.02,.1),a,g,.02)
        b.lay(np.sin(2*np.pi*(66*q-40*q*q))*np.exp(-q*17)*.16,a+.04,g)
    laps(b,8,13.4,.24);master('Found',trees(b.x,.05),-24.5)
def press():
    """Eight presses, 110 a minute, on wet cloth and sand, and the breath of the one who presses."""
    d=131/30;b=Bed(d,True);p=d/8                                    # as long as johan.press
    for i in range(8):
        a=i*p+.15;q=times(.42);g=rng.uniform(.9,1.06)               # his weight is all the way down .23 s into each
        thud=np.sin(2*np.pi*(62*q-34*q*q))*np.exp(-q*19)*(1-np.exp(-q*160))*.42
        cloth=(noise(.42,260,1500)*.34+band(texture(.42,.8),500,3400)*.30)*np.exp(-((q-.06)/.05)**2)+band(texture(.42,1.1),900,4200)*np.exp(-((q-.27)/.045)**2)*.16
        grit=noise(.42,900,4600)*np.exp(-((q-.05)/.04)**2)*.09*(.3+.7*drift(.42,90))
        b.lay(fade(thud+cloth+grit,.004,.08),a+.02,g,0);b.lay(bubbles(.3,24,1,4)*.12,a+.05,g,0)
        b.lay(breath(.23,True,.34*rng.uniform(.75,1.1),'effort'),a+.05,1,.04)
        if i%2:b.lay(breath(.22,False,.16),a+.30,1,.04)
    master('Press',wet(b),-28,ends=None)
def siren():
    """Two tones, far off behind the trees and coming nearer. The driver turns it off at the gate."""
    d=16;t=times(d);off=14.6;near=(t/off).clip(0,1)
    beat=1.12;ph=(t%beat)/beat;hi=smooth(ph,.0,.035)*(1-smooth(ph,.5,.535))
    f=(438+(586-438)*hi)*(1+.006*np.sin(2*np.pi*.11*t))*(1.021-.004*near)          # coming towards us
    p=2*np.pi*np.cumsum(f)/hz;x=sum(np.sin(p*k+.3*k)*a for k,a in [(1,.62),(2,.5),(3,.85),(4,.32),(5,.45),(6,.16),(7,.2)])
    x=np.tanh(x*.9);x=band(x,380,3600)*smooth(-t,-off-.012,-off)*smooth(t,0,1.6)
    # Far away only the lower partials get through, and the trunks shade it as the road turns.
    far=band(x,None,850);mid=band(x,None,1900);x=far*(1-smooth(near,.1,.75))+mid*smooth(near,.1,.75)*(1-smooth(near,.78,1)*.55)+x*smooth(near,.78,1)*.55
    x*=10**((-19+19*near**1.35)/20)*(.62+.38*drift(d,1.1))*(1-.35*np.exp(-((t-8.6)/.8)**2))
    s=np.stack((x*(.80+.2*near),x*(1.05-.2*near)),1)*.5;echo=trees(s,.8,.05,1,250,1900)-s;master('Siren',s*(.42+.38*near[:,None])+echo*(1.05-.35*near[:,None]),-27,ends=(.3,.4))
def scramble(x,size=(.07,.15)):
    """Speech with its pieces out of order. The voice stays, the words go."""
    out=np.zeros(len(x)+hz);i=0
    while i<len(x):
        g=int(rng.uniform(*size)*hz);a=rng.integers(0,len(x)-g-1);y=x[a:a+g][::-1 if rng.random()<.5 else 1];k=min(len(y),len(out)-i);out[i:i+k]+=(y*np.sin(np.pi*np.arange(g)/g)**.8)[:k];i+=int(g*.62)
    return out[:len(x)]
def crew():
    """The ambulance crew at work, a radio, and people who talk quietly further up the beach."""
    d=20;b=Bed(d,True)
    # "People Chatting in the Square of Scorrano" by bassimat, freesound.org/s/861594, CC0. Italian, so it is taken apart.
    raw=read(isles/'freesound/861594__bassimat__people-chatting-in-the-square-of-scorrano-puglia-italy.wav',2,42,140)
    for pan in (-.5,.45):
        m=scramble(flat(raw,.5),(.16,.34));m=band(m,170,1150)[:int(21*hz)];m*=.55+.45*drift(21,.5)[:len(m)];k=hz;w=np.linspace(0,np.pi/2,k)
        m[:k]=m[:k]*np.sin(w)+m[int(20*hz):int(20*hz)+k]*np.cos(w);b.lay(m[:int(20*hz)],0,.20,pan)
    def velcro(d,force=1):
        n=len(times(d));u=np.arange(n)/n;hits=np.where(rng.random(n)<(420+900*u)/hz,rng.exponential(1,n),0)*(.35+.65*np.sin(np.pi*u)**.6)
        x=lfilter([1],[1,-1.32,.66],hits)*.5;return fade(band(x,900,5200),.004,.02)*force*.21
    def zipper(d,up=1,force=1):
        n=len(times(d));u=np.arange(n)/n;rate=(95+190*(u if up>0 else 1-u))*(1+.16*drift(d,24,-1,1)[:n]);c=np.cumsum(rate)/hz;hits=(np.diff(np.floor(c),prepend=0)>0)*rng.uniform(.5,1,n)
        x=lfilter([1],[1,-1.05,.74],hits)+rng.normal(size=n)*.03;return fade(band(x,1200,5600)*np.sin(np.pi*u)**.5,.01,.03)*force*.24
    def cloth(d,force=1):
        return fade(noise(d,400,4200)*np.sin(np.pi*times(d)/d)**1.5*(.25+.75*drift(d,16))*.17,.02,.05)*force
    case=read(games/'unmakemyday/auditions/foley-2026-12-24/sources/case.wav',low=90);case/=abs(case).max();grip=[case[int(a*hz):int(z*hz)] for a,z in [(.30,.62),(.55,1.05),(2.32,2.95)]]
    for t,x,g,pan in [(.7,velcro(.42),.8,-.12),(1.35,cloth(.7),.9,-.1),(2.3,zipper(.55),.75,.16),(3.0,fade(grip[1]),.12,.18),(4.4,cloth(.9),.8,-.14),(5.3,velcro(.22),.6,-.10),(5.62,velcro(.30),.7,-.1),
                      (7.1,fade(grip[0]),.13,.14),(7.9,sand(.5),.8,-.2),(8.5,sand(.5),.7,-.24),(9.6,cloth(.8),.9,.1),(10.5,zipper(.38,-1),.6,.15),(11.6,fade(grip[2]),.09,.2),(12.5,velcro(.5),.62,-.14),
                      (13.3,cloth(.6),.8,-.1),(14.9,sand(.5),.8,.2),(15.5,sand(.45),.7,.24),(16.4,fade(grip[1]),.10,.12),(17.2,cloth(1),.8,.05),(18.4,zipper(.62),.65,-.16),(19.3,velcro(.26),.6,.1)]:
        b.lay(x,t,g,pan)
    # A radio on somebody's shoulder. The operator and the medic, cut up until nothing can be made out.
    for t,who,a,z,pan in [(3.5,'operator',.4,2.1,.22),(6.1,'medic',.5,1.5,.22),(13.9,'operator',2.2,4.4,.22)]:
        v,_=sf.read(root/'Tools/Audio/voices'/(who+'.wav'));v=v[int(a*hz):int(z*hz)];v=scramble(v/np.sqrt(np.mean(v*v))*.16,(.06,.12))
        q=np.zeros(len(v)+int(.32*hz));q[int(.12*hz):int(.12*hz)+len(v)]=v;hiss=rng.normal(size=len(q))*.028;q=band(np.tanh((q+hiss)*3)/3,480,2700,3)
        n=int(.09*hz);q[-n:]+=band(rng.normal(size=n)*.10,700,2900);b.lay(fade(q,.004,.012),t,.42,pan)
    laps(b,0,19.4,.10);master('Crew',wet(b),-31,ends=None)

def feet():
    """Reads the finished performances. Takes a minute."""
    sys.dont_write_bytecode=True;sys.path[:0]=[str(root/'Tools/Shallows'),str(root/'Tools/Cast')];import acts_elin,acts_tomas,acts_others
    every={**acts_elin.ACTS,**acts_tomas.ACTS,**acts_others.ACTS}
    for name in ['tomas.wade','elin.climb','sara.turn','sara.alarm','sara.cross','johan.run','elin.enter','johan.bring','sara.bring','elin.fallback']:
        on=[[(q[0]/30,(q[0]+q[1])/30) for q in side] for side in every[name][1]().record['plants'].values()]
        print(name,*['(%.2f,%.2f)'%f for f in sorted((a[1],b[0]) for side in on for a,b in zip(side,side[1:]))],flush=True)

if __name__=='__main__':
    if sys.argv[1:]==['feet']:sys.exit(feet())
    for name,make in dict(Wade=wade,Climb=climb,Under=under,Wait=wait,Alarm=alarm,Dial=dial,Cross=cross,Search=search,Run=run,Found=found,Press=press,Siren=siren,Crew=crew).items():
        if len(sys.argv)<2 or name in sys.argv[1:]:
            rng=np.random.default_rng(1852+sum(map(ord,name)));make()
