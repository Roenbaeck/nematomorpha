"""Turn the simulated lake into what the game plays back.

Reads the cache splash.py leaves in work/opening/splash and writes Splash.bin with
  the height of the lake around her, 30 times a second,
  foam, air under the surface and chop on the same grid,
  the rings that travel on outside the grid, as harmonics around the landing,
  and every drop in the air: where and when it starts, how fast, how big, how long.
Splash.json describes the layout. Drops leave the water where her body cuts
the surface, at the speed it cuts it. The solver's cells are too coarse to throw them.

    Blender -b --factory-startup --python-exit-code 1 -P ripples.py -- [cells across]
"""
from pathlib import Path
import gzip, json, math, sys
import numpy as np
root=Path(__file__).resolve().parents[2]
stage=root/'Sources/Kitchen/Stage/Pier'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
folder=root/'work/opening/splash'/(args[0] if args else '120')
tank=json.loads((folder/'tank.json').read_text())
LOW=np.array(tank['low']);DX=tank['cell'];START=tank['start'];FPS=tank['fps'];SIDE=tank['high'][0]-tank['low'][0]
STEPS=np.arange(tank['frames']);TIMES=START+STEPS/FPS
GRID=120;CELL=SIDE/GRID;RATE=30
rng=np.random.default_rng(9214)
info=json.loads((stage/'Motion.json').read_text());BONES=json.loads((root/'work/opening/Rig.json').read_text())['bones']
J=np.array(info['rest']);first,count=info['sections']['take']
pose=np.fromfile(stage/'Motion.bin','<f4').reshape(-1,28,4,4).transpose(0,1,3,2)[first:first+count,:27]
joints=np.einsum('fjab,jb->fja',pose[:,:,:3,:3],J)+pose[:,:,:3,3]

# --- the solver's files ---------------------------------------------------------------
def raw(name,k):
    b=gzip.open(folder/'data'/('%s_%04d.uni'%(name,k+1))).read();return np.frombuffer(b[4:28],'<i4'),b
def grid(name,k):
    h,b=raw(name,k);x,y,z=h[:3];return np.frombuffer(b[len(b)-x*y*z*4:],'<f4').reshape(z,y,x)
def particles(k):
    h,b=raw('pp',k);n=h[0];a=np.frombuffer(b[len(b)-n*16:],'<f4').reshape(n,4);flag=np.frombuffer(b[len(b)-n*16:],'<i4').reshape(n,4)[:,3]
    h,b=raw('pVel',k);v=np.frombuffer(b[len(b)-n*12:],'<f4').reshape(n,3);ok=(flag&1024)==0
    # The solver counts in cells and tenths of a unit. These are metres and metres a second.
    return a[ok,:3]*DX+LOW,v[ok]*DX*2.5
def blur(a,s):
    if s<=0:return a
    r=int(3*s+1);k=np.exp(-.5*(np.arange(-r,r+1)/s)**2);k/=k.sum()
    for ax in(0,1):
        p=[(0,0)]*a.ndim;p[ax]=(r,r);b=np.pad(a,p,'edge');a=sum(w*np.take(b,np.arange(a.shape[ax])+i,ax) for i,w in enumerate(k))
    return a
smoothstep=lambda a,b,x:(lambda k:k*k*(3-2*k))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def patch(h):
    """Carry the surface across the columns where a body stands in it."""
    bad=np.isnan(h);g=np.where(bad,0,h);w=(~bad).astype(float)
    while w.min()==0:
        q=np.pad(g*w,1,'edge');u=np.pad(w,1,'edge');take=lambda a:sum(a[1+i:a.shape[0]-1+i or None,1+j:a.shape[1]-1+j or None][:h.shape[0],:h.shape[1]] for i in(-1,0,1) for j in(-1,0,1))
        s,c=take(q),take(u);new=(w==0)&(c>0);g[new]=s[new]/c[new];w[new]=1
    return np.where(bad,blur(g,1.5),g)
def surface(k):
    """Top of the connected lake. Thin sheets and drops do not count."""
    phi,obs=grid('phi',k),grid('phiObs',k);nz=len(phi);wet=(phi<0)&(obs>=0);solid=obs<0;need=max(2,round(.075/DX))
    run=np.zeros(phi.shape[1:],int);begin=np.full(run.shape,-1);top=begin.copy()
    for z in range(nz-1,-1,-1):
        begin=np.where(wet[z]&(run==0),z,begin);run=np.where(wet[z],run+1,np.where(solid[z]&(run>0),run,0))
        top=np.where((run>=need)&(top<0),begin,top)
    t=top.clip(0,nz-2);y,x=np.indices(t.shape);a,b=phi[t,y,x],phi[t+1,y,x];b=np.where(b>0,b,.5)
    h=(t+.5+np.clip(a/(a-b),0,1))*DX+LOW[2]
    return patch(np.where((top<0)|solid[t+1,y,x],np.nan,h))
def resample(a,n=GRID):
    m=a.shape[0];q=(np.arange(n)+.5)*m/n-.5;i=np.clip(np.floor(q).astype(int),0,m-2);f=np.clip(q-i,0,1)
    f0=f.reshape((-1,)+(1,)*(a.ndim-1));a=a[i]*(1-f0)+a[i+1]*f0;f1=f.reshape((1,-1)+(1,)*(a.ndim-2));return a[:,i]*(1-f1)+a[:,i+1]*f1

cachefile=folder/'surface.npz'
if cachefile.exists():
    z=np.load(cachefile);height,drift=z['height'],z['drift']
else:
    height=np.zeros((len(STEPS),GRID,GRID));drift=np.zeros((len(STEPS),GRID,GRID,2))
    for k in STEPS:
        h=surface(k);p,v=particles(k);i=((p[:,:2]-LOW[:2])/DX).astype(int).clip(0,h.shape[0]-1);near=np.abs(p[:,2]-h[i[:,1],i[:,0]])<2*DX
        at=i[near,1]*h.shape[1]+i[near,0];n=np.bincount(at,minlength=h.size)+1e-3
        flow=np.stack([np.bincount(at,v[near,c],h.size)/n for c in(0,1)],-1).reshape(h.shape+(2,))
        height[k]=resample(h);drift[k]=resample(blur(flow,1.))
    height-=np.median(height[0]);np.savez_compressed(cachefile,height=height,drift=drift)
# The solver's cells leave a fine stair on a calm lake. Large shapes keep their edges.
height=np.concatenate([height[:1],height,height[-1:]]);height=.25*height[:-2]+.5*height[1:-1]+.25*height[2:]
calm=np.array([blur(h,1.9) for h in height]);steep=smoothstep(.03,.16,np.abs(calm));height=calm*(1-steep)+np.array([blur(h,.75) for h in height])*steep
axis=lambda c:LOW[c]+(np.arange(GRID)+.5)*CELL
GX,GY=np.meshgrid(axis(0),axis(1))

# --- rings that leave the tank ----------------------------------------------------------
# Deep water carries long waves faster than short ones, so one plunge becomes a train of rings.
CENTRE=np.array([2.10,9.47]);N=512;WIDE=16.;h=WIDE/N
WX,WY=np.meshgrid((np.arange(N)+.5)*h-WIDE/2,(np.arange(N)+.5)*h-WIDE/2);WR=np.hypot(WX,WY)
kx=2*np.pi*np.fft.fftfreq(N,h);KX,KY=np.meshgrid(kx,kx);K=np.hypot(KX,KY);OM=np.sqrt(9.81*K+7.3e-5*K**3)
eta=np.zeros((N,N));phi=np.zeros((N,N));cosw,sinw=np.cos(OM/FPS),np.sin(OM/FPS);wane=np.exp(-(.10+.00045*K**2)/FPS)
def into(a,x,y):
    u=((x-LOW[0])/CELL-.5).clip(0,GRID-1.001);v=((y-LOW[1])/CELL-.5).clip(0,GRID-1.001);i,j=u.astype(int),v.astype(int);f,g=u-i,v-j
    return (a[j,i]*(1-f)+a[j,i+1]*f)*(1-g)+(a[j+1,i]*(1-f)+a[j+1,i+1]*f)*g
RADII=np.arange(400)*.02;ANG=np.arange(64)/64*2*np.pi;rings=[]
hold=1-smoothstep(.75,1.15,WR)
for k in STEPS:
    # Inside, the simulation leads. Outside, the waves run free.
    inner=np.where(WR<1.6,into(height[k],WX+CENTRE[0],WY+CENTRE[1]),0);eta=eta*(1-hold)+np.clip(inner,-.25,.25)*hold
    E,P=np.fft.fft2(eta),np.fft.fft2(phi)
    # eta and the scaled potential turn into each other at each wave's own frequency.
    E,P=(E*cosw+P*sinw)*wane,(P*cosw-E*sinw)*wane;eta,phi=np.fft.ifft2(E).real,np.fft.ifft2(P).real
    if k%2==0:
        px,py=np.outer(RADII,np.cos(ANG))+WIDE/2,np.outer(RADII,np.sin(ANG))+WIDE/2
        u,v=(px/h-.5).clip(0,N-1.01),(py/h-.5).clip(0,N-1.01);i,j=u.astype(int),v.astype(int);f,g=u-i,v-j
        s=(eta[j,i]*(1-f)+eta[j,i+1]*f)*(1-g)+(eta[j+1,i]*(1-f)+eta[j+1,i+1]*f)*g
        rings.append(np.stack([s.mean(1)]+[2*(s*q).mean(1) for q in(np.cos(ANG),np.sin(ANG),np.cos(2*ANG),np.sin(2*ANG))],-1))
rings=np.array(rings)

# --- water in the air ---------------------------------------------------------------------
G9=9.81
def flight(p,v,tau,t):
    """Small drops feel the air. The shader uses the same expression."""
    e=(1-np.exp(-t/tau))*tau;q=p+v*e[:,None];q[:,2]=p[:,2]+(v[:,2]+G9*tau)*e-G9*tau*t;return q
def level(x,y,t):
    f=np.clip((t-START)*FPS,0,len(STEPS)-1.001);i=f.astype(int);u=((x-LOW[0])/CELL-.5).clip(0,GRID-1.001).astype(int);w=((y-LOW[1])/CELL-.5).clip(0,GRID-1.001).astype(int)
    return height[i,w,u]
def wobble(seed,a,t,rough=.55,top=46):
    """Smooth, irregular variation around a rim (a) and along time (t), roughly -1..1.
    Neighbours get nearly the same value, so water thrown by it stays together in sheets
    and gathers into ropes where the speeds converge."""
    r=np.random.default_rng(seed);s=0;total=0
    for m in(1,2,3,4,6,8,11,15,20,27,36,46):
        if m>top:break
        k=m**-rough;total+=k*k;s=s+k*r.choice((-1,1))*np.cos(m*a+r.uniform(0,6.28)+r.normal()*5.5*m**.8*t)
    return s/math.sqrt(total*.5+1e-9)/1.6
def size(n,middle,spread,low=.0007,high=.0062):
    return np.exp(rng.normal(math.log(middle),spread,n)).clip(low,high)
# share is how much of the crown a part throws. Only the broad parts push up whole sheets.
limbs=[('pelvis',None,.165,1.35,1.),('chest',None,.150,.95,.7),('foot_l','toes_l',.050,.9,1.),('foot_r','toes_r',.050,.9,1.),
       ('thigh_l','calf_l',.085,.55,.5),('thigh_r','calf_r',.085,.55,.5),('calf_l','foot_l',.05,.25,0.),('calf_r','foot_r',.05,.25,0.),
       ('hand_l','tips_l',.035,.8,.3),('hand_r','tips_r',.035,.8,.3),('fore_l','hand_l',.04,.35,0.),('fore_r','hand_r',.04,.35,0.),('head',None,.095,.35,.2)]
B={b:i for i,b in enumerate(BONES)}
def bone(name,t):
    f=np.clip(t*info['rate'],0,count-1.001);i=int(f);return joints[i,B[name]]*(1-f+i)+joints[i+1,B[name]]*(f-i)
drops=[]
def throw(p,v,r,sheet,froth,t):
    n=len(p);drops.append(np.c_[p,np.broadcast_to(t,n),v,r,np.broadcast_to(sheet,n),np.broadcast_to(froth,n)])
SUB=1/480
for a,b,girth,share,sheets in limbs:
    seed=sum(map(ord,a))
    # Walk along the limb in short pieces. Each piece splashes as it crosses the lake.
    pieces=[0.] if b is None else np.linspace(0,1,5)
    for u in pieces:
        span=(lambda t:bone(a,t)) if b is None else (lambda t,u=u:bone(a,t)*(1-u)+bone(b,t)*u)
        reach=girth*(1.3 if b is None else 1.0);t=10.86
        while t<11.32:
            c=span(t);d=(span(t+.004)-span(t-.004))/.008;sink=-d[2];part=c[2]/reach
            if -2.8<part<1 and sink>.6:
                # Water leaves fastest as a shape first touches. The rim it opens keeps feeding
                # slower water into the foot of the sheet, which holds the crown to the lake.
                spent=(1-part)/3.8;wide=girth*(math.sqrt(max(.05,1-part*part*.9)) if part>0 else 1+.16*min(1,-part));flow=share*wide*sink/len(pieces)
                n=rng.poisson(flow*SUB*230000*(1-.72*spent**.6)*(1. if sheets else max(0.,1-2*spent)))
                if n:
                    ang=rng.uniform(0,2*np.pi,n);when=t+rng.uniform(0,SUB,n)
                    broad,fine,side,open_=(wobble(seed+k,ang,when*g,rough) for k,g,rough in((0,1,1.0),(1,1.6,.35),(2,1.6,.35),(3,1,.8)))
                    toward=np.stack([np.cos(ang),np.sin(ang)],1);across=np.stack([-np.sin(ang),np.cos(ang)],1)
                    lead=toward@(d[:2]/max(.3,np.linalg.norm(d[:2])))
                    keep=rng.uniform(0,1,n)<np.clip(.50+.46*broad+.34*fine+.18*lead,.01,1)
                    ang,when,broad,fine,side,open_,lead=[q[keep] for q in(ang,when,broad,fine,side,open_,lead)];toward,across=toward[keep],across[keep];n=len(ang)
                    kind=rng.uniform(0,1,n)<.62*sheets
                    # Loose drops scatter. Sheets keep the pace of the water next to them.
                    loose=np.where(kind,.012,.085)*rng.normal(size=(3,n))
                    strength=np.clip(.60+.24*broad+.11*fine+.10*lead,.12,1.2)*(1-.90*spent**.8)
                    up=sink*(1.02*strength+loose[0]);out=sink*((.235+.10*open_+.05*fine+.07*lead)*(.42+.85*strength)+loose[1]);turn=sink*(.055*side+loose[2])
                    v=np.c_[toward*np.maximum(out,.05)[:,None]+across*turn[:,None]+d[:2]*.28,np.maximum(up,.1)]
                    p=np.c_[c[:2]+toward*(wide*1.10+rng.uniform(0,.012,n))[:,None],np.zeros(n)];p[:,2]=level(p[:,0],p[:,1],when).clip(-.12,.10)
                    # The rim of a sheet sheds the fine spray, so the fastest water is the finest.
                    r=np.where(kind,size(n,.0024,.42),size(n,.0013,.55)*np.clip(1.5-.6*strength,.7,1.5))
                    throw(p,v,r,np.where(kind,1.,0.),np.where(kind,.15,.62)+.16*np.clip(fine,-.6,1),when)
            t+=SUB
def column(at,when,spread,n,speed,width,seed):
    """The hole closes over her head and throws a rough, leaning column straight up."""
    q=rng.uniform(0,1,n)**1.25;lag=spread*q;ang=rng.uniform(0,2*np.pi,n);rad=np.sqrt(rng.uniform(0,1,n));tt=when+lag
    broad,fine,side=wobble(seed,ang,lag*2,.8,20),wobble(seed+1,ang,lag*3,.3),wobble(seed+2,ang,lag*3,.3)
    keep=rng.uniform(0,1,n)<np.clip(.55+.45*broad+.25*fine,.03,1);kind=rng.uniform(0,1,n)<.36
    toward=np.stack([np.cos(ang),np.sin(ang)],1);across=np.stack([-np.sin(ang),np.cos(ang)],1)
    scatter=np.where(kind,.03,.20)*rng.normal(size=(3,n))
    up=speed*(1-.90*q)*(1-.45*rad**2)*(.80+.22*broad+.16*fine)+scatter[0];out=.04+.50*rad*(.55+.6*broad+.35*fine)+scatter[1]
    v=np.c_[toward*out[:,None]+across*(.22*side*rad+scatter[2])[:,None]+[.20,.05],np.maximum(.25,up)]
    p=np.c_[np.asarray(at)+toward*(rad*width*(1+.25*broad))[:,None],np.zeros(n)];p[:,2]=level(p[:,0],p[:,1],tt).clip(-.15,.2)
    r=np.where(kind,size(n,.0026,.4),size(n,.0014,.55));k=keep
    throw(p[k],v[k],r[k],np.where(kind,1.,0.)[k],np.where(kind,.46,.74)[k],tt[k])
column((2.12,9.43),11.31,.32,11000,4.7,.060,41)
column((2.01,9.51),11.37,.22,2600,3.1,.050,57)
column((2.21,9.37),11.42,.20,1900,2.5,.045,73)
# She breaks the surface: water slides off her hair and shoulders, a little is thrown forward.
def shed(t0,t1,n):
    t=rng.uniform(t0,t1,n);c=np.array([bone('head',x) for x in t])+[0,-.0,.06];s=np.array([(bone('head',x+.01)-bone('head',x-.01))/.02 for x in t])
    ang=rng.uniform(0,2*np.pi,n);out=np.stack([np.cos(ang),np.sin(ang)],1);ok=(c[:,2]>-.05)
    p=np.c_[c[:,:2]+out*rng.uniform(.05,.13,n)[:,None],np.maximum(c[:,2]-rng.uniform(.0,.16,n),0.02)];v=np.c_[s[:,:2]+out*rng.gamma(2,.22,n)[:,None],s[:,2]*rng.uniform(.2,1.1,n)+rng.uniform(0,.9,n)]
    throw(p[ok],v[ok],size(ok.sum(),.0017,.5),0.,.30,t[ok])
shed(12.93,13.45,2600)
D=np.concatenate(drops)
tau=np.clip(D[:,7]/.0030,.22,2.2)*np.where(D[:,8]>.4,1.7,1.)*.75
# Find where every drop meets the lake again, or a board of the pier.
life=np.full(len(D),np.nan);land=np.zeros((len(D),2))
for q in np.arange(1,140)/60:
    p=flight(D[:,:3],D[:,4:7],tau,np.full(len(D),q));low=(p[:,2]<level(p[:,0],p[:,1],D[:,3]+q)-.004)&np.isnan(life)&(q>.03)
    board=((p[:,0]<.985)|(p[:,1]>10.685))&(p[:,2]<.44)&(p[:,2]>.12)&np.isnan(life)
    life[low|board]=q;land[low]=p[low,:2];land[board]=np.nan
ok=np.isfinite(life);D,tau,life,land=D[ok],tau[ok],life[ok],land[ok]
order=np.argsort(D[:,3]);D,tau,life,land=D[order],tau[order],life[order],land[order]

# --- foam, air and chop ---------------------------------------------------------------------
foam=np.zeros((GRID,GRID));air=np.zeros((GRID,GRID));chop=np.zeros((GRID,GRID));maps=[]
down=D[:,3]+life;weight=(D[:,7]/.004)**2*.55+.12;hit=np.isfinite(land[:,0])
def carry(a,k,dt=1/FPS):
    return into(a,GX-drift[k,...,0]*dt,GY-drift[k,...,1]*dt)
for k in STEPS:
    t=TIMES[k];foam,air,chop=(carry(a,k) for a in(foam,air,chop))
    foam=blur(foam,.16)*math.exp(-1/FPS/.95);air=blur(air,.42)*math.exp(-1/FPS/1.25);chop=blur(chop,.55)*math.exp(-1/FPS/.42)
    now=hit&(down>=t)&(down<t+1/FPS);i=((land[now]-LOW[:2])/CELL).astype(int).clip(0,GRID-1);fall=np.zeros((GRID,GRID));np.add.at(fall,(i[:,1],i[:,0]),weight[now]);fall=blur(fall,1.0)
    foam+=.020*fall;air+=.012*fall;chop+=.035*fall
    # The air she drags down comes back up as a churning white patch that thins out.
    if 11.22<t<13.0:
        since=t-11.22;rise=since/.16*math.exp(1-since/.16)*.55+.45*math.exp(-((since-.62)/.42)**2)+.10*math.exp(-since/.9);wide=.20+.16*smoothstep(0,.9,since)
        far=np.hypot(GX-2.10-.05*since,GY-9.45);q=np.arctan2(GY-9.45,GX-2.10)
        lumpy=np.clip(.55+.75*wobble(301,GX*7+GY*3,GY*1.1-GX*.5+since*.5,.5)*wobble(302,GY*6-GX*4,GX*.9+since*.4,.4)+.35*wobble(303,q,far*1.3+since*.3,.6),0,1.6)
        source=np.exp(-(far/(wide*(1+.22*wobble(304,q,since*.2,.9,8))))**4)*lumpy*rise
        foam+=.066*source;air+=.070*source;chop+=.055*source
    # Air dragged down along her sides, then released when the hole falls shut.
    gy,gx=np.gradient(height[k],CELL);steepness=np.clip(np.hypot(gx,gy)-.55,0,2.5)
    if t<11.9:foam+=.050*steepness;air+=.022*steepness;chop+=.03*steepness
    elif t>12.9:foam+=.020*steepness;chop+=.03*steepness
    if k%2==0:maps.append(np.stack([1-np.exp(-foam),1-np.exp(-air),1-np.exp(-chop)],-1))
maps=np.array(maps)

# --- pack --------------------------------------------------------------------------------------
frames=len(maps);H=np.clip(np.rint(height[::2]*32767),-32767,32767).astype('<i2')
M=np.zeros(maps.shape[:3]+(4,),'u1');M[...,:3]=np.rint(maps.clip(0,1)*255)
Q=np.zeros((2,)+rings.shape[:2]+(4,),'<f2');Q[0]=rings[...,:4];Q[1,...,0]=rings[...,4]
L=np.zeros((len(D),12),'<f4');L[:,:3]=D[:,:3];L[:,3]=D[:,3];L[:,4:7]=D[:,4:7];L[:,7]=D[:,7];L[:,8]=life;L[:,9]=D[:,8];L[:,10]=D[:,9];L[:,11]=tau
with open(stage/'Splash.bin','wb') as f:
    for a in(H,M,Q,L):f.write(a.tobytes())
(stage/'Splash.json').write_text(json.dumps(dict(grid=GRID,frames=frames,rate=RATE,start=START,low=[round(x,4) for x in LOW[:2]],side=round(SIDE,4),centre=CENTRE.tolist(),radii=len(RADII),spacing=.02,drops=len(D))))
print('%d drops, highest %.2f m, surface %.2f to %.2f m, rings %.3f m at 2.5 m, %.1f MB'%(len(D),max(flight(D[:,:3],D[:,4:7],tau,q*life)[:,2].max() for q in(.3,.4,.5,.6)),height.min(),height.max(),np.abs(rings[:,125,0]).max(),(stage/'Splash.bin').stat().st_size/1e6))
