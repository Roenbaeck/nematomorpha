"""Build the English dialogue and diegetic sounds. No score."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter,sosfilt,resample_poly
import subprocess,json,math
root=Path(__file__).resolve().parents[2]
work=root/'work/opening'
stage=root/'Sources/Kitchen/Stage/Pier'
sources=root.parent/'GitHub/eyetheisles/AudioSources'
rng=np.random.default_rng(625)
hz=24000
def times(duration):return np.arange(int(hz*duration))/hz
def silence(duration):return np.zeros((int(hz*duration),2))
def source(path):
    x,sr=sf.read(path,always_2d=True)
    g=math.gcd(hz,sr)
    x=resample_poly(x,hz//g,sr//g,axis=0)
    if x.shape[1]==1:x=np.repeat(x,2,axis=1)
    return x/np.max(abs(x))
def layer(x,s,at,gain=1,pan=0):
    i=int(hz*at)
    x[i:i+len(s)]+=s[:len(x)-i]*gain*np.sqrt([1-pan,1+pan])
def master(name,x):
    sf.write(work/(name+'.wav'),x,hz)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(work/(name+'.wav')),
                    '-c:a','alac',str(stage/(name+'.m4a'))],check=True)
    print(name,len(x)/hz,abs(x).max())
def loop(path,duration):
    x=source(sources/path)
    m=int(.55*hz)
    t=np.linspace(0,np.pi/2,m)[:,None]
    x[:m]=x[:m]*np.sin(t)+x[-m:]*np.cos(t)
    return np.tile(x[:-m],(int(hz*duration/(len(x)-m))+2,1))[:int(hz*duration)]
amb=loop('near_shore_water.wav',25)*.169+loop('wind_in_trees.wav',25)*.061
m=hz
k=np.linspace(0,np.pi/2,m)[:,None]
amb[:m]=amb[:m]*np.sin(k)+amb[-m:]*np.cos(k)
amb=amb[:-m]
master('Ambience',amb)
def voice(name):
    v=source(work/'voice/raw'/(name+'.wav'))
    return v*.76
intro=voice('prescription')
master('Goggles',intro)
approval=voice('approval')
master('Approval',approval)
def noise(duration,low,hi):
    t=times(duration)
    x=sosfilt(butter(3,[low,hi],fs=hz,output='sos',btype='bandpass'),rng.normal(size=len(t)))
    return x/np.max(abs(x))
def hit(hard):
    t=times(.34)
    f=rng.uniform(.86,1.08)*(2.24 if hard else 1)
    drum=sum(w*np.sin(2*np.pi*t*f*n)*np.exp(-t*d) for n,d,w in
             [(92,22,.77),(171,38,.51),(312,27,.56),(742,58,.21)])
    crack=noise(.34,300,7800)*np.exp(-t*79)*(1.3 if hard else .75)
    x=(1-np.exp(-1500*t))*(drum+crack)
    if not hard:x+=noise(.34,450,4600)*np.exp(-((t-.085)/.044)**2)*.24
    return np.stack((x,x),1)
walk=silence(3.64)
for j in range(7):
    layer(walk,hit(False),.09+.494*j,rng.uniform(.109,.145),(-1)**j*.166)
master('Walk',walk)
take=amb[:14*hz].copy()
layer(take,voice('runup'),1.88,.925,.18)
t=times(1.34)
drag=noise(1.34,195,2640)*np.sin(np.pi*t/1.34)**2*(.64+.31*np.sin(32*t)+.21*np.cos(174*t))
drag+=.048*np.sin(1270*t+166*t*t)*np.sin(np.pi*t/1.34)**4
layer(take,np.stack((drag,drag),1),4.13,.171,-.39)
for t in [5.59,5.795]:layer(take,hit(True),t,.096,-.4)
for t in [7.39,7.92,8.39,8.77,9.21,9.57,9.89,10.12]:
    layer(take,hit(False),t,.125 if t<9 else .17,.2)
layer(take,source(Path(__file__).with_name('Splash.wav')),10.802,.81,.1)
master('Take',take)
def lips(x):
    rms=[np.sqrt(np.mean(chunk**2)) for chunk in np.array_split(x,round(len(x)*30/hz))]
    return np.clip(np.array(rms)*5.3-.073,0,.92).round(3).tolist()
(stage/'Speech.json').write_text(json.dumps(dict(intro=lips(intro),take=lips(take))))
