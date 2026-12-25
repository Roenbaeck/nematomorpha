"""Build the English dialogue and diegetic sounds. No score."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from foley import hz,layer,pier_sounds
import subprocess,json,math
root=Path(__file__).resolve().parents[2]
work=root/'work/opening'
stage=root/'Sources/Kitchen/Stage/Pier'
sources=root.parent/'GitHub/eyetheisles/AudioSources'
def source(path):
    x,sr=sf.read(path,always_2d=True)
    g=math.gcd(hz,sr)
    x=resample_poly(x,hz//g,sr//g,axis=0)
    if x.shape[1]==1:x=np.repeat(x,2,axis=1)
    return x/np.max(abs(x))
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
walk,drag,first,second,run=pier_sounds()
master('Walk',walk)
take=amb[:14*hz].copy()
layer(take,voice('runup'),1.88,.925,.18)
layer(take,drag,4.13,.171,-.39)
layer(take,first,5.59,.096,-.4)
layer(take,second,5.795,.096,-.4)
for t,step in run:
    layer(take,step,t,.125 if t<9 else .17,.2)
layer(take,source(Path(__file__).with_name('Splash.wav')),10.802,.81,.1)
master('Take',take)
def lips(x):
    rms=[np.sqrt(np.mean(chunk**2)) for chunk in np.array_split(x,round(len(x)*30/hz))]
    return np.clip(np.array(rms)*5.3-.073,0,.92).round(3).tolist()
(stage/'Speech.json').write_text(json.dumps(dict(intro=lips(intro),take=lips(take))))
