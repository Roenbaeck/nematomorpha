"""The sounds of the pier, shared by the jump and the return to the kiosk."""
import numpy as np
from scipy.signal import butter,sosfilt
hz=24000
def times(duration):return np.arange(int(hz*duration))/hz
def silence(duration):return np.zeros((int(hz*duration),2))
def layer(x,s,at,gain=1,pan=0):
    i=int(hz*at)
    x[i:i+len(s)]+=s[:len(x)-i]*gain*np.sqrt([1-pan,1+pan])

def pier_sounds():
    rng=np.random.default_rng(625)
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
    t=times(1.34)
    drag=noise(1.34,195,2640)*np.sin(np.pi*t/1.34)**2*(.64+.31*np.sin(32*t)+.21*np.cos(174*t))
    drag+=.048*np.sin(1270*t+166*t*t)*np.sin(np.pi*t/1.34)**4
    first,second=hit(True),hit(True)
    # Keep drawing from the same random stream for the run-up on the boards.
    run=[(t,hit(False)) for t in (7.39,7.92,8.39,8.77,9.21,9.57,9.89,10.12)]
    return walk,np.stack((drag,drag),1),first,second,run
