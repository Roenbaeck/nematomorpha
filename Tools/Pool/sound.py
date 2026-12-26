"""Small acoustic events, all on the same 24 kHz clock as the English dialogue."""
from pathlib import Path
import json
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
import subprocess
import soundfile as sf

root = Path(__file__).resolve().parents[2]
work = root/'work/pool'
out = root/'Sources/Kitchen/Stage/Pool'
hz = 24000
rng = np.random.default_rng(5508)
r = rng.uniform


def begin(d):
    global y
    y = np.zeros((round(d*hz),2))


def clock(d):
    return np.arange(round(d*hz))/hz


def add(start, x, gain, pan=0):
    a=round(start*hz)
    n=min(len(y)-a,len(x))
    if n<=0:return
    y[a:a+n] += (x[:n]*gain)[:,None]*np.sqrt([1-pan,1+pan])


def noise(d, lo, hi):
    x=sosfilt(butter(2,[lo,hi],fs=hz,btype='bandpass',output='sos'),rng.normal(size=len(clock(d))))
    return x/np.std(x)


def wash(a,d,lo,hi,g,p=0,tail=0):
    t=clock(d)
    add(a,noise(d,lo,hi)*np.sin(np.pi*t/d)**.75*np.exp(-tail*t/d),g,p)


def ring(a, f, d, g, p=0, sweep=0):
    t=clock(d)
    add(a,np.sin(2*np.pi*t*(f+sweep*t/d))*np.exp(-5*t/d)*np.minimum(1700*t,1),g,p)


def finish(name, peak, hall=0):
    if hall:
        t=clock(1.7)
        for ch in range(2):
            h=noise(1.7,170,2900)*np.exp(-4.65*t)*(t>.032)
            y[:,ch]+=fftconvolve(y[:,ch],h/np.linalg.norm(h))[:len(y)]*hall
    n=min(1930,len(y)//6)
    y[-n:]*=np.linspace(1,0,n)[:,None]
    y[:146]*=np.linspace(0,1,146)[:,None]
    wav=work/(name+'.wav')
    sf.write(wav,y*(peak/np.max(abs(y))),hz)
    subprocess.run(['ffmpeg','-v','error','-y','-i',wav,'-c:a','alac',out/(name+'.m4a')],check=True)


def splash(a,g,p):
    wash(a,.61,114,980,.48*g,p,3)
    wash(a+.07,.72,760,2910,.24*g,p,2.4)
    for _ in range(64):
        v=r(0,.61)
        k=g*np.exp(-4*v)
        f=r(370,1880)
        ring(a+v,f,r(.018,.056),k*r(.028,.23),p,f*.42)
        wash(a+v,.032,400,2800,.042*k,p)


def feet(start,n):
    for i in range(n):
        t=start+i*.537+r(-.016,.016)
        p=.26*(-1)**i
        wash(t,.254,42,110,.75,p,4)
        wash(t+.029,.13,190,887,.35,p,3.8)
        wash(t+.062,.2,920,2840,.081,p,1.8)
        ring(t,87,.188,.19,p,-23)


begin(21)
for ch in [-.84,.84]:
    wash(-0.,21,80,395,.18,ch)
    wash(0,21,1550,3930,.025,ch)
    for a in [.05,7,14]:
        wash(a,6.99,76,290,.137,ch)
for a in [1.43,4.78,15.51,16.28]:
    for j in range(4):
        ring(a+.183*j,r(2700,3400),.17,.102,-.64,780-420*j)
finish('Street',.047)
begin(8)
t=clock(7.7)
for ch in [-.7,.7]:
    x=t+.3*ch
    f=73+12*np.tanh(x*.56)
    engine=sum(np.sin(np.cumsum(f)*2*np.pi*k/hz)/k for k in [1,2,3,6])
    add(.005,(engine*.32+noise(7.7,63,360)*.38+noise(7.7,575,3025)*.064)*
        (np.minimum(1,t*3+.4)*np.exp(-x*.428)),.37,ch)
finish('Bus',.15)
begin(25)
for ch in [-.85,.85]:
    for a in range(0,25,5):
        wash(a,6.36,88,534,.042,ch)
    wash(0,25,98,480,.045,ch)
    wash(0,25,660,1980,.011,ch)
    for k in range(14):splash(.392+1.734*k+r(-.24,.24),r(.09,.36),ch)
t=clock(25)
add(0,np.sin(2*np.pi*t*99.94)+np.sin(2*np.pi*t*149.8),.017)
for a in [6.8,20.72]:
    ring(a,1140,.38,.098,-.54,-239)
    ring(a+.28,1200,.2,.11,-.54,190)
finish('Hall',.094,1.06)
begin(3)
splash(.09,1,-.28)
splash(.48,.43,.34)
splash(1.09,.21,.53)
finish('Turn',.25,1.1)
begin(4.4)
feet(.02,7)
finish('Walk',.184,.29)
begin(2.5)
feet(.043,3)
finish('Step',.161,.32)
begin(2.83)
for a in [.071,.221,1.678,1.781]:
    ring(a,201,.396,.5)
    ring(a,470,.141,.32)
    wash(a,.133,78,1740,.62,0,3.2)
wash(.26,1.34,180,560,.031)
ring(.29,612,.405,.074,.21,78)
finish('Doors',.263,.48)
begin(1.51)
for a in [.03,.42,.76]:
    wash(a,.55,618,4830,.3,0,.8)
    wash(a+.18,.36,158,560,.55)
    ring(a+.1,934,.084,.093,.34,162)
finish('Wipe',.099,.28)
begin(1.66)
for i in range(27):
    wash(.067+i*.021,.023,620,2830,.14)
wash(.036,.652,155,790,.2)
wash(.26,1.1,560,3110,.13)
for i in range(5):ring(r(.7,1.1),r(1290,2750),.226,.114)
finish('Zip',.189,.23)
begin(4.67)
for a in [.11,.24,.63,.79,1.256]:
    for k in [933,1384,3073,3701]:
        ring(a,k*r(.99,1.01),.31,r(.099,.234),-.31)
    wash(a,.071,112,1920,.412,-.31,1.3)
wash(1.34,3,78,294,.098,-.28)
wash(1.65,2.76,1200,4800,.04,-.31)
for i in range(122):ring(r(1.56,4.16),r(334,1090),.056,.048,-.26,158)
finish('Coin',.25,.44)
begin(2.36)
wash(.13,.41,411,3482,.056)
wash(.43,.88,563,2340,.163)
for i in range(68):ring(r(.535,1.21),r(275,846),.041,.046,0,172)
wash(1.27,.14,90,280,.46)
ring(1.32,137,.209,.231,0,58)
wash(1.6,.6,421,2130,.078)
finish('Sip',.131,.21)


# People shifting behind the player at the counter. Soft jackets and shoes,
# a locker key on a spring band. Leave a gap for the attendant to speak.
begin(8.68)
for a,p in [(1.52,-.72),(2.03,-.33),(4.97,.46),(5.59,.66),(6.37,-.63)]:
    wash(a,.184,57,351,.334,p,3.8)
    wash(a+.07,.206,400,960,.048,p,1.98)
    wash(a-.13,.537,740,2900,.037,p)
    ring(a+.086,142,.283,.127,p,-32)
for a in [2.67,2.77,3.28,5.91,6.12,6.49]:
    for freq in [1460,1846,3150]:
        ring(a,freq*r(.94,1.06),r(.09,.246),.026,-.73)
wash(5.58,1.31,206,1266,.069,.76)
wash(6.31,1.13,765,3410,.07,-.63,1.5)
finish('Queue',.09,.36)

# First length, heard from behind the glass. Pan each impact across the
# window, leaving the turn and the call to Elin on their own tracks.
begin(6.6)
for x, _, time, force in json.loads((out/'Impacts.json').read_text()):
    if time > 5.9: break
    pan = np.clip((x-5)*.11,-.41,.63)
    splash(time, .38+.74*force, pan)
    wash(time,.24,1340,4760,.092*force,pan,2.4)
finish('Crawl',.128,.72)

# Follow the swimmer for a length from her approach to the starting blocks
# (lap second 19.2). Keep her near the centre as we walk beside her.
begin(22.8)
for x, _, time, force in json.loads((out/'Impacts.json').read_text()):
    if not 19.2 <= time < 42:
        continue
    a = time-19.2
    pan = np.clip((x-(18.9-(time-26)*1.107))*.15, -.31, .31)
    gain = .62 if 4.7 < a < 19.65 else .37
    splash(a, gain*(.32+.77*force), pan)
    wash(a, .28, 820, 3690, .076*force, pan, 2.4)
finish('Return', .097, .76)
