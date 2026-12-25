"""The far shore all the way round, and the sky up to straight overhead.

The painting shows half the horizon. Its trees are lifted off its sky, laid round the circle in
five overlapping stretches, and joined along gaps between the trees. The sky behind them is
put together from three stretches in the same way, with drawn clouds above it."""
import time
from pathlib import Path
import bpy
import numpy as np
from math import pi
root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
ROUND=4344          # columns for the whole circle: the painting keeps its own size
SCALE=832.6         # rows per radian of height, as in landscape() in Lake.metal
UP,DOWN=1308,60     # rows above and below the waterline
LINE=521            # the waterline in the painting
def load(p):
    im=bpy.data.images.load(str(p));im.colorspace_settings.name='Non-Color';w,h=im.size
    a=np.empty(w*h*4,'f');im.pixels.foreach_get(a);return a.reshape(h,w,4)[::-1,:,:3].astype(np.float32)
def save(a,p,quality=93):
    h,w=a.shape[:2];im=bpy.data.images.new('panorama',w,h);im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(np.concatenate([np.clip(a,0,1),np.ones((h,w,1))],2)[::-1].astype('f').ravel())
    im.file_format='JPEG' if str(p).endswith('jpg') else 'PNG';im.filepath_raw=str(p);im.save(quality=quality)
def smooth(a,b,x):
    q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def noise(x,y,seed):
    """Gradient noise, about -0.7 to 0.7."""
    i,j=np.floor(x).astype(int),np.floor(y).astype(int);u,v=x-i,y-j;total=0.
    s,t=u*u*u*(u*(u*6-15)+10),v*v*v*(v*(v*6-15)+10)
    for a in (0,1):
        for b in (0,1):
            h=((i+a)*374761393+(j+b)*668265263+seed*974634777)&0xffffffff
            h=((h^(h>>13))*1274126177)&0xffffffff;q=(h^(h>>16))/2**32*2*pi
            total=total+(s if a else 1-s)*(t if b else 1-t)*(np.cos(q)*(u-a)+np.sin(q)*(v-b))
    return total
def fbm(x,y,seed,octaves):
    total,size=0.,1.
    for k in range(octaves):
        total=total+size*noise(x,y,seed+k*31);size*=.52;x,y=1.61*x-1.21*y+3.7,1.21*x+1.61*y-1.9
    return total
def blur(a,r):
    """Three box passes, close to a Gaussian."""
    for axis in (0,1):
        for _ in range(3):
            n=a.shape[axis];p=np.pad(a,[(r+1,r) if k==axis else (0,0) for k in range(a.ndim)],'edge').cumsum(axis,dtype=np.float64)
            a=(np.take(p,range(2*r+1,n+2*r+1),axis)-np.take(p,range(n),axis))/(2*r+1)
    return a.astype(np.float32)
def fill(c,w):
    """Carries the known colours smoothly into the unknown ones, from coarse to fine."""
    if min(w.shape)<4:return np.broadcast_to((c*w[...,None]).sum((0,1))/max(1e-6,w.sum()),c.shape)
    h,k=w.shape;P=np.pad(c*w[...,None],((0,h%2),(0,k%2),(0,0)));Q=np.pad(w,((0,h%2),(0,k%2)))
    half=lambda a:(a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])/4
    q=half(Q);low=fill(half(P)/np.maximum(1e-6,q)[...,None],np.minimum(1,q*4))
    big=np.repeat(np.repeat(low,2,0),2,1)[:h,:k];return c*w[...,None]+blur(big,1)*(1-w[...,None])
def shift(a,columns,scale=1.,flip=False,start=0):
    """Lays columns `start`… of a on a strip of the given width, enlarged about the waterline."""
    x=start+np.arange(columns)/scale*(-1 if flip else 1);y=LINE+(np.arange(LINE+DOWN)-LINE)/scale
    x=np.clip(x,0,a.shape[1]-1.001);y=np.clip(y,0,a.shape[0]-1.001);i,j=x.astype(int),y.astype(int);u,v=(x-i),(y-j)
    extra=(1,)*(a.ndim-2);u=u.reshape(1,-1,*extra);v=v.reshape(-1,1,*extra)
    p=a[j];q=a[j+1];return ((p[:,i]*(1-u)+p[:,i+1]*u)*(1-v)+(q[:,i]*(1-u)+q[:,i+1]*u)*v).astype(np.float32)
# 1. Trees off the sky. Leaves hold almost no blue, while sky and clouds are full of it.
art=load(here/'Lake.png')[:LINE+DOWN]
# A smudge at the end of the reeds makes way for the stones further along.
box=(slice(500,528),slice(340,384));u,v=np.linspace(-1,1,44)[None],np.linspace(-1,1,28)[:,None]
over_=((1-smooth(.66,.98,abs(u)))*(1-smooth(.6,.98,abs(v))))[...,None];art[box]=art[box]*(1-over_)+art[500:528,458:502]*over_
b=art[...,2];open_=(b>.60)&(np.arange(len(art))[:,None]<352)
trees=1-smooth(.48,.66,b);trees[352:]=1
clear=blur(open_.astype(np.float32),1)>.995;trees=np.where(clear,0,trees)
# Behind them: the sky known above the treetops, then the open sky from the middle of the picture at
# the same height. The slits between the tops are left out, since they would hang loose as scraps.
tops=np.where((~clear).any(0),(~clear).argmax(0),352).astype(np.float32)
low=np.array([tops[max(0,x-26):x+27].min() for x in range(len(tops))])
low=blur(np.pad(low,60,'edge')[None],14)[0,60:-60]-4
rows,cols=np.mgrid[0:len(art),0:art.shape[1]].astype(np.float32)
known=fill(art,(clear&(rows<low)).astype(np.float32))
at=lambda move:known[:,np.clip(np.arange(art.shape[1])+move,0,art.shape[1]-1)]
l,r=(1-smooth(560,680,cols))[...,None],smooth(1430,1550,cols)[...,None]
lent=at(620)*l+at(-760)*r+known*(1-l-r)
under=rows-low+26*fbm(cols/70,rows/40,41,4)
def broad(c,r):return blur(np.pad(c,((90,90),(90,90),(0,0)),'edge'),r)[90:-90,90:-90]
ka,le=broad(known,22),broad(lent,22);far_down=smooth(-95,-4,under)[...,None];detail=smooth(-34,-6,under)[...,None]
sky=ka*(1-far_down)+le*far_down+(known-ka)*(1-detail)+(lent-le)*detail
lifted=np.clip((art-sky*(1-trees[...,None]))/np.maximum(.25,trees[...,None]),0,1)
land=np.concatenate([lifted*trees[...,None],trees[...,None]],2)
# 2. Five stretches round the circle: first column, width, scale, mirrored, first column in the painting.
def stretch(at,width,scale,flip,start):
    out=np.zeros((LINE+DOWN,9000,4),np.float32);s=shift(land,width,scale,flip,start)
    if scale>1:s=np.clip(s+.7*(s-blur(s,1)),0,1)      # as crisp as its neighbours
    out[:,at:at+width]=s;return out,at,at+width
def gap(e,reach):
    """The cheapest way down through e, for every row the column it passes."""
    n=e.shape[1];cost=e.copy();back=np.zeros(e.shape,int);x=np.arange(n)
    for y in range(1,len(e)):
        best=np.full(n,1e9)
        for d in range(-reach,reach+1):
            prev=np.full(n,1e9);ok=(x+d>=6)&(x+d<n-6);prev[ok]=cost[y-1,x[ok]+d]+abs(d)*(.02+e[y,x[ok]]*.7)
            t=prev<best;best[t]=prev[t];back[y,t]=d
        cost[y]=e[y]+best
    q=6+int(np.argmin(cost[-1,6:-6]));path=np.zeros(len(e),int)
    for y in range(len(e)-1,-1,-1):path[y]=q;q=q+back[y,q]
    return path
def join(a,b,outline=4.):
    """b continues a. The seam follows gaps in the trees through the columns they share. The more
    the outline counts, the further it goes round a crown against the sky."""
    (A,a0,a1),(B,b0,b1)=a,b;l,r=b0,a1;P,Q=A[:,l:r],B[:,l:r];p,q=P[...,3],Q[...,3]
    soft=lambda c:blur(c,2)
    e=outline*np.abs(soft(p)-soft(q))+np.minimum(p,q)*(np.abs(soft(P[...,:3])-soft(Q[...,:3])).sum(2)*2.+.25*(soft(P[...,:3]).sum(2)+soft(Q[...,:3]).sum(2)))+.002
    e[470:]*=3      # stones and reeds at the water are easily seen cut
    path=gap(e,8 if outline>4 else 5);n=r-l
    # Against the sky a crown ends raggedly.
    rows=np.arange(len(e));edge=np.abs(soft(p)-soft(q))[rows,path];path=path+edge*(9*noise(rows/3.1,rows*0+.5,61)+7*noise(rows/8.3,rows*0+.5,62))
    left=(np.arange(n)[None]<path[:,None]).astype(np.float32);left=blur(left,1)[...,None]
    out=A.copy();out[:,l:r]=P*left+Q*(1-left);out[:,r:]=B[:,r:];print('seam',l+path[::58].astype(int),flush=True)
    return out,a0,b1
# Columns count from straight south, going west, north and east. The strip starts inside the first
# stretch and runs once round, so its ends are the same trees.
start=time.time();SEAM=4300
hill=stretch(3830,1600,1.,True,1600)
stand=stretch(5309,745,1.16,True,1885)        # tall trees in front of the far side of the hill
front=stretch(5680,1922,1.,False,250)         # the painting as it is
far=stretch(7524,814,1.,False,296)    # its left part again, falling away to the valley
again=stretch(8174,520,1.,True,1600)
strip=hill
for part in (stand,front,far):strip=join(strip,part)
strip=join(strip,again,14.)
shore=np.roll(strip[0][:,SEAM:SEAM+ROUND],SEAM,1)
print('shore',round(time.time()-start,1),flush=True)
# 3. The sky. Height over the horizon in radians, and direction from north.
H=UP+DOWN;rise=(UP-.5-np.arange(H))/SCALE;theta=(np.arange(ROUND)+.5)/ROUND*2*pi-pi
R,T=np.meshgrid(np.clip(rise,0,pi/2),theta,indexing='ij')
def cover(at,width,scale,flip,start):
    """A stretch of painted sky: colours, and for every point how many rows it lies under the painting's edge."""
    x=np.clip(start+np.arange(width)/scale*(-1 if flip else 1),0,2170.99);y=LINE-np.clip(rise,0,2)*SCALE/scale-.5
    v=np.clip(y,0,LINE-.01);i,j=x.astype(int),v.astype(int);u=(x-i)[None,:,None];v=(v-j)[:,None,None];p,q=sky[j],sky[j+1]
    c=(p[:,i]*(1-u)+p[:,i+1]*u)*(1-v)+(q[:,i]*(1-u)+q[:,i+1]*u)*v
    return c.astype(np.float32),np.repeat((y*scale)[:,None],width,1).astype(np.float32),at
def field(c,inside=1.):
    """The sky as if it held no clouds. Near the horizon, where it is never clear, just its broad colours."""
    n=min(300,c.shape[1]);clear_=(c[...,2]-c[...,0]>.13)*(R[:,:1]>.2)*inside;p=np.concatenate([c[:,-n:],c,c[:,:n]],1) if c.shape[1]==ROUND else c
    m=np.broadcast_to(clear_,c.shape[:2]).astype(np.float32)
    if p is not c:m=np.concatenate([m[:,-n:],m,m[:,:n]],1)
    f=blur(fill(p,m),9);f=f[:,n:-n] if p is not c else f
    k=smooth(.2,.32,R[:,:1])[...,None];return f*k+broad(c,26)*(1-k)
def follow(a,b):
    """b continues a, along a line through clear sky or from cloud into cloud. The broad colours
    change over slowly and the clouds quickly."""
    (P,p,l),(Q,q,m)=a,b;n=l+P.shape[1]-m;A,B=P[:,-n:],Q[:,:n];first=int(UP-.76*SCALE)
    ab,bb=field(A),field(B);e=np.abs(blur(A,4)-blur(B,4)).sum(2)+.8*(np.abs(A-ab)+np.abs(B-bb)).sum(2)+.01
    e+=.6*np.exp(-np.minimum(np.arange(n),n-1-np.arange(n))/18.)[None]
    path=gap(e[first:UP],3);path=np.r_[np.full(first,path[0]),path,np.full(H-UP,path[-1])]
    path=blur(path[:,None].astype(np.float32),6)[:,0];x=np.arange(n)[None]-path[:,None]
    room=min(190.,n*.45);slow=1-smooth(-room,room,x);slow=slow*(1-smooth(n-24,n-1,np.arange(n)))[None]+0;slow=np.maximum(slow,1-smooth(0,24,np.arange(n))[None])
    quick=1-smooth(-15,15,x+22*fbm(np.arange(n)[None]/38,np.arange(H)[:,None]/38,51,4))
    mix=ab*slow[...,None]+bb*(1-slow[...,None])+(A-ab)*quick[...,None]+(B-bb)*(1-quick[...,None])
    print('sky',m+path[first:UP:90].astype(int),flush=True)
    return np.concatenate([P[:,:-n],mix,Q[:,n:]],1),np.concatenate([p[:,:-n],p[:,-n:]*slow+q[:,:n]*(1-slow),q[:,n:]],1),l
# Overhead: clouds on a level sheet far above, so that they shrink towards the horizon as real ones do.
far_=np.minimum(6.,np.cos(R)/np.maximum(.08,np.sin(R)));X,Y=far_*np.sin(T),far_*np.cos(T)
def cloud(X,Y):
    wx,wy=.30*fbm(X*1.3+9,Y*1.3,5,3),.30*fbm(X*1.3,Y*1.3+7,6,3)
    return fbm((X+wx)*1.25+2.3,(Y+wy)*1.25+.4,11,8)+.45*noise(X*.55+4,Y*.55,3)
high=R>.65
d=np.full(R.shape,-1.,np.float32);lit=np.zeros(R.shape,np.float32)
d[high]=cloud(X[high],Y[high]);sx,sy=.81/.875,-.33/.875
lit[high]=d[high]-cloud(X[high]+.055*sx,Y[high]+.055*sy)
body=smooth(.10,.46,d)*smooth(.66,.84,R)      # above what the player can see, for the lake to mirror
thick=smooth(.28,.85,d);glow=np.clip(.62+lit*1.5-.50*thick,0,1)[...,None]
clean=art[:14][(art[:14,:,2]-art[:14,:,0]>.17)].mean(0)          # the blue at the painting's upper edge
q=smooth(.55,1.4,R)[...,None];blue=clean*(1-q)+np.array([.497,.652,.808])*q
def drawn(blue):return blue*(1-.93*body[...,None])+(np.array([.655,.690,.745])*(1-glow)+np.array([.985,.915,.822])*glow)*.93*body[...,None]
print('overhead',round(time.time()-start,1),flush=True)
torn=fbm(X*3.2,Y*3.2,29,5)
# The painting over the lake, then behind the player its right half, larger, and its middle. The
# last runs on into the first, where the cloud that the painting cuts off meets another cloud.
round_=cover(1086,2172,1.,False,0)
for part in (cover(2960,1705,1.2,False,749),cover(4494,1300,1.1,False,629),cover(5430,640,1.,False,0)):round_=follow(round_,part)
START=1700;turn=lambda a:np.roll(a[:,START-1086:START-1086+ROUND],START,1)
painted,roof=turn(round_[0]),turn(round_[1])
# The blue goes on upwards from the painting and the clouds end raggedly.
w=smooth(4,58,roof-14+torn*46)[...,None]
up=smooth(.66,1.,R)[...,None];over=drawn(field(painted,(roof>6)&(roof<150))*(1-up)+blue*up)
dome=over*(1-w)+painted*w
# 4. Trees in front of the sky.
out=dome.astype(np.float32);k=UP-LINE;a=shore[...,3:]
out[k:]=shore[...,:3]+out[k:]*(1-a)
# Half a step of noise keeps the smooth blue from showing bands.
out+=(np.random.default_rng(4).random(out.shape,np.float32)-.5)/255*(rise>.5)[:,None,None]
save(out,root/'Sources/Kitchen/Stage/Pier/Panorama.png');print('done',out.shape,round(time.time()-start,1))
