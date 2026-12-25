"""Cook one sample-accurate timeline for both forks and a lip track for Metal."""
from pathlib import Path
import numpy as np, soundfile as sf, json,subprocess
from scipy import signal
from perform import root,source
from articulation import curves
R=24000
out=root/'Sources/Kitchen/Stage'
work=root/'work'
takes=work/'recording/raw'
def ambience(name):
    file=source/'Sources/UnmakeGame/Ambience'/(name+'.m4a')
    return np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(file),'-ac','1','-ar',str(R),'-f','f32le','-']),dtype='<f4')
def rms(a):return np.mean(a*a)**.5
def seconds(t):return int(round(t*R))
def in_kitchen(a,who,ch):
    # Unequal early reflections from a wooden room, then a short diffuse decay.
    rng=np.random.default_rng(ch+111)
    impulse=rng.normal(size=7400)*.0023*np.exp(-np.arange(7400)/1100)
    impulse[:210]=0
    impulse[0]=(1 if ch==1 else .955) if who=='elin' else (1 if ch==0 else .96)
    for d,g in [(289,.091),(405,.062),(706,.037),(968,.054),(1420,.014)]:
        impulse[d+ch*57]=g
    return signal.fftconvolve(a,impulse)
def mix():
    master=np.zeros((80*R,2))
    cues=[]
    pauses=[1.55,.22,.33,.36,2.1,.38,.55,.3,.38,1.0,.38,1.6,.59,2.02]
    t=0
    for wait,(key,who,text) in zip(pauses,json.loads((root/'Tools/Audio/lines.json').read_text()),strict=True):
        t+=wait
        a,rate=sf.read(takes/(key+'.wav'));assert rate==R
        a=signal.sosfilt(signal.butter(2,70,'highpass',fs=R,output='sos'),a)
        a*=min(.103/max(.00001,rms(a)),.805/abs(a).max()) * (.78 if key in ['moving','opened','holding'] else .92)
        a[:240]*=np.linspace(0,1,240);a[-720:]*=np.linspace(1,0,720)
        mouth=curves(key,a) if who=='elin' else []
        cues.append(dict(id=key,actor=who,text=text,start=round(t,4),end=round(t+len(a)/R,4),lips=mouth))
        print(key,round(t,3),round(t+len(a)/R,3))
        for ch in [0,1]:
            snd=in_kitchen(a,who,ch)
            master[seconds(t):seconds(t)+len(snd),ch]+=snd
        t+=len(a)/R
    stop=t+.7
    t+=5.5
    master=master[:seconds(t)]
    idle=np.zeros((12*R,2))
    for name,gain in [('fridge',.0085),('motel',.00078)]:
        data=ambience(name);data=data/max(1e-6,rms(data))*gain
        bed=np.resize(data,len(master))
        if name=='fridge':
            bed*=np.clip((stop-np.arange(len(master))/R)/.16,0,1)
        for channel in [0,1]:
            room=np.roll(bed,channel*9)
            master[:,channel]+=room
            idle[:,channel]+=room[R:R+len(idle)]
    master[:R//3]*=np.linspace(0,1,R//3)[:,None]
    master[-2*R:]*=np.linspace(1,0,2*R)[:,None]
    scale=.865/np.max(abs(master))
    master*=scale
    # Keep the refrigerator on as long as the player is deciding what to say.
    idle[-R:]=idle[-R:]*np.linspace(1,0,R)[:,None]+idle[:R]*np.linspace(0,1,R)[:,None]
    sf.write(work/'idle.wav',idle[R:]*scale,R)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(work/'idle.wav'),'-c:a','alac',str(out/'Room.m4a')],check=True)
    sf.write(work/'scene.wav',master,R)
    # Lossless AAC-free transport keeps the cut and animation on the same samples.
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(work/'scene.wav'),'-c:a','alac',str(out/'Kitchen.m4a')],check=True)
    (out/'Cues.json').write_text(json.dumps({'duration':round(t,4),'lines':cues},ensure_ascii=False,indent=None)+'\n')
if __name__=='__main__':mix()
