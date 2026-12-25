"""Cut, sew and hang Elin's sweatshirt, and draw its sleeves out one step at a time.

The player holds it up by the shoulders in scene 3 and turns the sleeves, which are inside out.
Nothing here is drawn by hand: flat pieces of cloth are sewn together, held at the two shoulders and
left to hang until they come to rest. Sources/Kitchen/Sleeves.swift takes the result apart again.

    /usr/bin/python3 Tools/Evening/sleeves.py [--look folder] [--again]

It takes about a minute and a half. --look keeps the steps and two pictures in a folder, and --again
takes the hung sweatshirt from there, when only the sleeves have changed.

Metres. x to the right as the player sees it, y away from the player, z up. The hands hold it at
(-GRIP, 0, 0) and (GRIP, 0, 0). The front of the sweatshirt is turned to the player.
"""
from pathlib import Path
import json, math, sys, time
import numpy as np
root=Path(__file__).resolve().parents[2]
out=root/'Sources/Kitchen/Stage/Pier'
look=Path(sys.argv[sys.argv.index('--look')+1]) if '--look' in sys.argv else None
pi=math.pi

# The pattern. A loose sweatshirt for somebody of 1.70 m.
SHOULDER=.222;NECK=.090;SLOPE=.042;FRONT=.050;BACK=.024      # half widths, and how deep the neck is cut
PIT=(.258,-.238);HEM=-.600;RIB=.060                          # armpit, lower edge, its ribbing
AROUND=64;ALONG=84;CUFF=9                                    # a sleeve: columns, rows, rows of the cuff
LONG=.545;SHORT=.452                                         # its length from the shoulder and from the armpit
COLS=72;ARM=AROUND//2;ROWS=ARM+52                            # a panel of the body
HOOD=44;TALL=.315
GRIP=.214

def smooth(a,b,x):
    k=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return k*k*(3-2*k)
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)

def panel(front):
    """Places of the grid of one half of the body on the flat cloth: rows down, columns to the right."""
    xi=np.linspace(-1,1,COLS+1);deep=-FRONT if front else BACK-SLOPE*0
    x=np.abs(xi)*SHOULDER;k=np.clip(x/NECK,0,1)
    neck=deep+(SLOPE-deep)*(1-np.sqrt(np.maximum(0,1-k**2.4)))
    top=np.where(x<NECK,neck,SLOPE*(SHOULDER-x)/(SHOULDER-NECK))
    P=np.zeros((ROWS+1,COLS+1,2))
    for j in range(ROWS+1):
        if j<=ARM:
            t=j/ARM;w=SHOULDER-.016*math.sin(pi*min(1,t*1.15))+(PIT[0]-SHOULDER)*t**3
            z=top+(PIT[1]-top)*t
        else:
            z=np.interp(j,(ARM,ROWS-9,ROWS),(PIT[1],HEM+RIB,HEM))+0*top;t=(z[0]-PIT[1])/(HEM-PIT[1]);w=PIT[0]-.010*t*t
        P[j]=np.stack([xi*w,z],-1)
    return P
def girth(j):
    """How wide the sleeve is at a row. The ribbing of the cuff draws it in."""
    s=j/(ALONG-CUFF);ring=2*ringlength()
    w=ring+(.400-ring)*smooth(0,.22,s)+(.235-.400)*np.clip((s-.12)/.88,0,1)
    return np.where(j>ALONG-CUFF,.178,w-.022*smooth(.95,1.,s))
def ringlength():
    P=panel(True)[:ARM+1,-1];return float(np.linalg.norm(np.diff(P,axis=0),axis=-1).sum())
def reach(k):
    """The length of a sleeve along a column: 0 is on top, half way round is the armpit."""
    return SHORT+(LONG-SHORT)*(.5+.5*np.cos(2*pi*np.asarray(k)/AROUND))

class Cloth:
    """Points and the threads between them. Every thread is pulled back to its length, in groups that
    share no point, so that a whole group can be done at once."""
    def __init__(self,n):
        self.P=np.zeros((n,3));self.V=np.zeros((n,3));self.free=np.ones(n);self.edges=[];self.goal=np.zeros((n,3));self.pull=np.zeros(n)
        self.wind=np.zeros((n,3));self.after=[];self.puffs=[]
    def thread(self,a,b,length,give):
        a=np.ravel(a);b=np.ravel(b);keep=a!=b
        self.edges.append((a[keep],b[keep],np.broadcast_to(length,np.shape(keep)).ravel()[keep] if np.ndim(length) else np.full(keep.sum(),length),np.full(keep.sum(),give)))
    def grid(self,I,U,wrap=False,shear=.35,bend=.030,skip=None):
        """Threads for a grid of points I with places U on the flat cloth (or a function for lengths)."""
        def two(a,b,give):
            la=U(a,b) if callable(U) else np.linalg.norm(U.reshape(-1,U.shape[-1])[a.ravel()]-U.reshape(-1,U.shape[-1])[b.ravel()],axis=-1)
            self.thread(I.ravel()[a.ravel()],I.ravel()[b.ravel()],la,give)
        h,w=I.shape;K=np.arange(h*w).reshape(h,w)
        L=np.concatenate([K,K[:,:2]],1) if wrap else K;m=w if wrap else w-1
        two(K[:-1],K[1:],1.);two(L[:,:m],L[:,1:m+1],1.)
        two(L[:-1,:m],L[1:,1:m+1],shear);two(L[1:,:m],L[:-1,1:m+1],shear)
        two(K[:-2],K[2:],bend);m2=w if wrap else w-2
        two(L[:,:m2],L[:,2:m2+2],bend)
    def sew(self):
        a,b,l,g=[np.concatenate([e[k] for e in self.edges]) for k in range(4)]
        used=[0]*len(self.P);group=np.zeros(len(a),int)
        for n,(i,j) in enumerate(zip(a.tolist(),b.tolist())):
            busy=used[i]|used[j];c=((~busy)&(busy+1)).bit_length()-1
            used[i]|=1<<c;used[j]|=1<<c;group[n]=c
        self.groups=[]
        for c in range(group.max()+1):
            q=np.nonzero(group==c)[0];self.groups.append((a[q],b[q],l[q],g[q]))
    def tighten(self,times=1,firm=False):
        P=self.P;f=self.free
        for _ in range(times):
            for a,b,l,g in self.groups:
                d=P[b]-P[a];n=np.sqrt(np.einsum('ij,ij->i',d,d))+1e-9;w=f[a]+f[b]
                k=(n-l)/n/np.maximum(w,1e-6)*np.where(w>0,1.,0.)*(np.where(g>=1,1.,0.) if firm else g)
                d*=k[:,None];P[a]+=d*f[a][:,None];P[b]-=d*f[b][:,None]
    def puff(self,S,much):
        """Soft thick cloth keeps some air in a sleeve: a push outwards on its rows."""
        def push(h):
            Q=self.P[S];n=np.cross(np.roll(Q,-1,1)-np.roll(Q,1,1),np.gradient(Q,axis=0));m=Q.mean(1,keepdims=True)
            n=unit(n)*np.sign((n*(Q-m)).sum((1,2),keepdims=True));self.V[S[1:]]+=n[1:]*much*h*(1+.7*np.exp(-np.arange(1,len(S))/16))[:,None,None]
        self.puffs.append(push)
    def run(self,seconds,g=1.6,h=1/360,damp=3.,each=None):
        n=int(seconds/h)
        for t in range(n):
            self.V[:,2]-=g*h;self.V+=self.wind*h
            for f in self.puffs:f(h)
            self.V*=1-damp*h;self.V*=self.free[:,None]
            old=self.P.copy();self.P+=self.V*h
            if each:each(t/n)
            if self.pull.any():self.P+=(self.goal-self.P)*(self.pull*self.free)[:,None]
            self.tighten()
            if t%3==0:
                for f in self.after:f(self.P)
            self.V=(self.P-old)/h
            speed=np.linalg.norm(self.V,axis=1,keepdims=True);self.V*=np.minimum(1,1.5/np.maximum(speed,1e-9))

def apart(P,I,e,least,share=.5):
    """No fold falls over so far that one part of a sheet covers another: along e, every point of a
    row stays ahead of the one before it."""
    for k in (0,1):
        a,b=I[:,k:-1:2],I[:,k+1::2];n=min(a.shape[1],b.shape[1]);a,b=a[:,:n],b[:,:n]
        gap=np.einsum('ijk,ik->ij',P[b]-P[a],e) if e.ndim==2 else (P[b]-P[a])@e
        d=np.maximum(0,(least[:,k:-1:2][:,:n] if np.ndim(least) else least)-gap)*share
        w=d[...,None]*(e[:,None] if e.ndim==2 else e);P[a]-=w;P[b]+=w
UP=np.array([0,.43837,.89879])
CELL=.0085
def layers(front,back,gap):
    """Keeps one sheet behind another wherever they cover each other, seen from the player."""
    def push(P):
        a,b=P[front],P[back];lo=np.minimum(a.min(0),b.min(0))[[0,2]]-CELL;hi=np.maximum(a.max(0),b.max(0))[[0,2]]
        w=int((hi[0]-lo[0])/CELL)+3;h=int((hi[1]-lo[1])/CELL)+3
        def cell(q):
            c=((q[:,[0,2]]-lo)/CELL).astype(int);return c[:,1]*w+c[:,0]
        ia,ib=cell(a),cell(b);n=w*h
        na=np.bincount(ia,minlength=n);nb=np.bincount(ib,minlength=n)
        ya=np.bincount(ia,a[:,1],n)/np.maximum(na,1);yb=np.bincount(ib,b[:,1],n)/np.maximum(nb,1)
        over=np.where((na>0)&(nb>0),np.clip(ya+gap-yb,0,.01),0)*.5
        P[front,1]-=over[ia];P[back,1]+=over[ib]
    return push

def open_tube(S):
    """The same for a sleeve, on its near and on its far side, from its upper edge to its lower one."""
    half=AROUND//2;near=S[1:,:half+1];far=np.concatenate([S[1:,half:],S[1:,:1]],1)[:,::-1]
    k=np.arange(half+1);least=.0024*np.sin(k/half*pi)[None].repeat(len(near),0)*girth(np.arange(1,len(near)+1))[:,None]/.4
    def push(P):
        e=P[S[1:,half-3:half+4]].mean(1)-P[S[1:][:,[-3,-2,-1,0,1,2,3]]].mean(1);e=unit(e-.0)
        apart(P,near,e,least);apart(P,far,e,least)
    return push
class Garment:
    """The whole sweatshirt. inside says whether the sleeves start out drawn into the body."""
    def __init__(self,inside):
        self.inside=inside
        n=0
        def take(h,w):
            nonlocal n
            I=np.arange(n,n+h*w).reshape(h,w);n+=h*w;return I
        F=take(ROWS+1,COLS+1);B=take(ROWS+1,COLS+1)
        # The shoulders and the sides are sewn: both halves share those points.
        x=np.abs(np.linspace(-1,1,COLS+1))*SHOULDER;sewn=x>=NECK-1e-6
        B[0,sewn]=F[0,sewn];B[ARM:,0]=F[ARM:,0];B[ARM:,-1]=F[ARM:,-1]
        self.F,self.B=F,B
        # A sleeve starts from the ring of points round its armhole: top, front, armpit, back.
        self.S=[]
        for side in (0,-1):
            S=take(ALONG+1,AROUND)
            S[0,:ARM+1]=F[:ARM+1,side];S[0,ARM+1:]=B[1:ARM,side][::-1]
            self.S.append(S)
        # The hood is one strip sewn to the neck from the middle of the front, round the back, to the
        # middle of the front again, and sewn together along its top.
        mid=COLS//2;half=int(np.nonzero(~sewn)[0].max())-mid+1
        neck=np.concatenate([F[0,mid:mid+half],B[0,mid-half:mid+half+1][::-1],F[0,mid-half+1:mid+1]])
        self.H=H=take(HOOD+1,len(neck));H[0]=neck;H[0,-1]=H[0,0]
        w=len(neck);H[-1,w//2+1:]=H[-1,:w-w//2-1][::-1]
        self.n=n;self.c=c=Cloth(n)
        self.flat=[panel(True),panel(False)]
        for I,U in zip((F,B),self.flat):
            V=U.copy();k=1-smooth(HEM+RIB-.008,HEM+RIB+.050,V[...,1]);V[...,0]*=1-.08*k
            c.grid(I,V)
        for S in self.S:c.grid(S,self.sleeve(),wrap=True,bend=.035)
        def hood(a,b):
            ja,ia=divmod(a.ravel(),w);jb,ib=divmod(b.ravel(),w)
            return np.hypot((ia-ib)*.56/(w-1),(ja-jb)*TALL/HOOD)
        c.grid(H,hood,bend=.03)
        c.sew()
        self.place()
    def sleeve(self):
        def length(a,b):
            ja,ia=divmod(a.ravel(),AROUND);jb,ib=divmod(b.ravel(),AROUND)
            d=np.abs(ia-ib);d=np.minimum(d,AROUND-d);wide=girth((ja+jb)/2)/AROUND*d
            far=np.abs(ja-jb)*(reach(ia)+reach(ib))/2/ALONG
            return np.hypot(wide,far)
        return length
    def ring(self,s,open_,turn):
        """Where the edge of an armhole is held: a tall opening, turned part of the way to the player."""
        k=np.arange(AROUND)/AROUND*2*pi
        up=np.cos(k);side=np.sin(k)
        c=np.array([s*(GRIP+.020),-.004,-.122]);a=turn
        t=np.array([-s*math.cos(a),-math.sin(a),0])
        return c+up[:,None]*[0,0,.112]+(side*open_)[:,None]*t
    def place(self):
        c=self.c;P=c.P
        for I,U,y in zip((self.F,self.B),self.flat,(-.010,.010)):
            edge=1-np.abs(np.linspace(-1,1,COLS+1))**6
            P[I.ravel()]=np.stack([U[...,0]*.95,y*edge+0*U[...,0],U[...,1]],-1).reshape(-1,3)
        if not self.inside:
            for S in self.S:c.puff(S,.85)
        for S,s in zip(self.S,(-1,1)):
            r=P[S[0]].copy();mid=np.array([s*.235,0,-.12])
            # Out and down at first, or folded over into the body along the edge of the armhole.
            d=unit(np.array([s*.55,-.35,-.8])) if not self.inside else unit(np.array([-s*.42,.0,-.90]))
            for j in range(1,ALONG+1):
                w=float(girth(j))/ringlength()/2;f=j/ALONG
                k=np.arange(AROUND)/AROUND*2*pi
                u=unit(np.array([.85*s,0,.5])) if not self.inside else unit(np.array([-s*.9,0,.42]))
                shape=np.cos(k)[:,None]*u*.095*w+np.sin(k)[:,None]*np.array([0,-1,0])*(.028 if not self.inside else .005)
                far=reach(np.arange(AROUND))*f
                q=mid+d*far[:,None]+shape
                P[S[j]]=r+(q-r)*min(1,j/9)
        # The hood has fallen back: up out of the neck, over the edge of the back, and down behind it.
        # Its two front edges start together and part on the way up.
        H=self.H;w=H.shape[1];phi=np.linspace(-1,1,w);base=P[H[0]];self.over=1.35*np.maximum(0,.006-base[:,2])
        front=smooth(.45,1.,np.abs(phi))
        for j in range(1,HOOD+1):
            far=j/HOOD*TALL;up=np.minimum(far,self.over);rest=far-up;bend=np.minimum(rest/.05,1)*pi
            z=base[:,2]+up+.016*np.sin(bend)-np.maximum(0,rest-.05)
            y=base[:,1]+(.016-base[:,1])*up/np.maximum(self.over,1e-3)*front+.016*(1-np.cos(bend))+.004
            x=base[:,0]*(1-.75*(far/TALL)**3)+np.sign(-phi)*front*np.minimum(far*.55,.055)*(1-(far/TALL)**3)
            P[H[j]]=np.stack([x,y,z],-1)
        # What the hands hold.
        flat=np.zeros((self.n,2));flat[self.F.ravel()]=self.flat[0].reshape(-1,2);flat[self.B.ravel()]=self.flat[1].reshape(-1,2)
        body=np.zeros(self.n,bool);body[self.F.ravel()]=1;body[self.B.ravel()]=1
        self.held=[]
        for s in (-1,1):
            near=np.hypot(flat[:,0]-s*(SHOULDER-.012),flat[:,1]-.0)
            h=np.nonzero(body&(near<.030))[0];self.held.append(h);c.free[h]=0
        self.start=P[np.concatenate(self.held)].copy()
        front=np.unique(self.F[:,3:-3]);back=np.unique(self.B[:,3:-3]);
        high=np.arange(HOOD+1)[:,None]/HOOD*TALL>self.over+.030;low=(np.arange(HOOD+1)[:,None]/HOOD*TALL<self.over-.004)&(np.arange(HOOD+1)[:,None]>2)
        hood=np.unique(self.H[high]);between=np.unique(self.H[low])
        for I in (self.F,self.B):
            c.after.append(lambda P,I=I:(apart(P,I[1:],np.array([1.,0,0]),.0016),apart(P,I.T[4:-4,::-1],UP,.0016)))
        c.after.append(layers(front,back,.007))
        c.after.append(layers(back,hood,.006));c.after.append(layers(front,between,.004));c.after.append(layers(between,back,.004))
        for S in self.S:
            f=S[2:,3:ARM-2].ravel();b=S[2:,ARM+3:-2].ravel()
            if not self.inside:c.after.append(open_tube(S))
            c.after.append(layers(f,b,.012 if not self.inside else .006))
            if self.inside:
                c.after.append(layers(front,f,.007));c.after.append(layers(b,back,.004));c.after.append(self.within(S))
            else:c.after.append(layers(np.concatenate([f,b]),front,.006))
        # The hood falls backwards.
        c.wind[hood]=[0,.5,0]
        # Where the hood lies over the edge of the back it is held up.
        far=np.arange(HOOD+1)[:,None]/HOOD*TALL-self.over;crest=np.unique(self.H[(far>-.004)&(far<.016)&(self.over>.022)]);edge=self.B[0]
        def rest(P):
            x=P[crest,0];up=np.interp(x,P[edge,0],P[edge,2])+.006;y=np.interp(x,P[edge,0],P[edge,1])+.002
            P[crest,2]+=np.maximum(0,up-P[crest,2])*.10;P[crest,1]+=(y-P[crest,1])*.10
        c.after.append(rest)
    def within(self,S):
        """A sleeve that is drawn in stays behind its armhole and between the seams of the sides."""
        s=-1 if S is self.S[0] else 1;seam=self.F[ARM:,0 if s<0 else -1];n=np.array([s*.85,-.53,0])
        rows=np.arange(1,ALONG+1);deep=.016-np.minimum(.0050*rows,.052)
        def push(P):
            Q=P[S[1:]];x=np.interp(-Q[...,2],-P[seam,2],s*P[seam,0])-.004-np.minimum(rows,8)[:,None]*.001
            Q[...,0]-=s*np.clip(s*Q[...,0]-x,0,.006)*(Q[...,2]<PIT[1]+.03)
            m=P[S[0]].mean(0);d=(Q-m)@n-deep[:,None]
            Q-=np.clip(d,0,.005)[...,None]*n*(Q[...,2]>=PIT[1]-.01)[...,None]
            P[S[1:]]=Q
        return push
    def hang(self,seconds=5.):
        c=self.c;h=np.concatenate(self.held);end=self.start.copy()
        side=np.sign(end[:,0]);end[:,0]=side*(GRIP+(np.abs(end[:,0])-SHOULDER+.012)*.8);end[:,1]*=.6
        rings=[(S[0],self.ring(s,.060 if self.inside else .046,.60 if self.inside else .85)) for S,s in zip(self.S,(-1,1))]
        k=np.arange(AROUND)/AROUND
        for I,g in rings:c.goal[I]=g;c.pull[I]=.060 if self.inside else .015
        def each(t):
            c.P[h]=self.start+(end-self.start)*smooth(0,.5,t)
        c.run(seconds*.4,each=each)
        c.run(seconds*.6,g=.35,each=lambda t:None)

EYE=np.array([0,-.773,.107]);DOWN=math.radians(26)
def view(sheets,name,size=(960,720),zoom=1.,at=(0,0)):
    """A quick look: shaded points of finely divided sheets, nearest first."""
    from PIL import Image
    w,h=size;depth=np.full(w*h,1e9);tone=np.zeros((w*h,3))
    for P,wrap,tint in sheets:
        if wrap:P=np.concatenate([P,P[:,:1]],1)
        n=np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0));n=unit(n)
        m=14
        def fine(A):
            for ax in (0,1):
                A=np.moveaxis(A,ax,0);t=np.linspace(0,len(A)-1,(len(A)-1)*m+1);i=np.minimum(t.astype(int),len(A)-2);f=(t-i).reshape(-1,1,1)
                A=np.moveaxis(A[i]*(1-f)+A[i+1]*f,0,ax)
            return A.reshape(-1,3)
        q,nn=fine(P),unit(fine(n))
        out_=np.einsum('ij,ij->i',nn,q-EYE)<0;l=np.abs(nn@unit(np.array([-.45,-.6,.65])))*.75+.2;l=l*np.where(out_,1,.55)
        r=q-EYE;far=r[:,1]*math.cos(DOWN)-r[:,2]*math.sin(DOWN);up=r[:,1]*math.sin(DOWN)+r[:,2]*math.cos(DOWN)
        k=h/2*zoom/.332/far;x=(w/2+(r[:,0]*k)-at[0]*h/2*zoom).astype(int);y=(h/2-up*k+at[1]*h/2*zoom).astype(int)
        ok=(x>=0)&(x<w)&(y>=0)&(y<h);i=(y*w+x)[ok];d=far[ok];o=np.argsort(-d)
        i,d,c=i[o],d[o],(l[ok][:,None]*tint)[o]
        near=np.full(w*h,1e9);near[i]=d;col=np.zeros((w*h,3));col[i]=c
        win=near<depth;depth[win]=near[win];tone[win]=col[win]
    Image.fromarray((np.clip(tone.reshape(h,w,3),0,1)**.6*255).astype('uint8')).save(name)

def sheets(g):
    P=g.c.P
    return [(P[g.F],False,(.8,.8,.8)),(P[g.B],False,(.75,.7,.65)),(P[g.H],False,(.7,.75,.8))]+[(P[S],True,(.8,.76,.8)) for S in g.S]
class Turn:
    """One sleeve on its way out. The part that is out already hangs, with the rest inside it, and the
    fold at its end is drawn outwards and down. What is still inside follows from the rest."""
    def __init__(self,sleeve,s,rings,front):
        self.s=s;self.rings=rings;c=self.c=Cloth((ALONG+1)*AROUND);self.front=front
        self.I=np.arange(c.P.shape[0]).reshape(ALONG+1,AROUND)
        c.grid(self.I,sleeve,wrap=True,bend=.035);c.sew();self.all=c.groups
        self.row=0;c.free[:]=1;c.free[self.I[0]]=0
        self.frames=[]
    def ring(self,p):
        a,b=self.rings;return a+(b-a)*smooth(0,1,p)
    def show(self,j):
        """Rows as far as j are out."""
        n=(j+1)*AROUND
        self.c.groups=[(a[q],b[q],l[q],g[q]) for a,b,l,g in self.all for q in [np.maximum(a,b)<n]];self.row=j
    def step(self,a,b,rows,seconds,pull):
        c,I,s=self.c,self.I,self.s;P=c.P
        top=min(ALONG,rows+3)
        for j in range(self.row+1,top+1):
            # The next rows go on from the fold in the direction of the last ones.
            if j<3:
                r=self.ring(a);m=r.mean(0);d=unit(np.array([s*.60,-.70,-.25]))
                P[I[j]]=r+(m-r)*.06*j+d*reach(np.arange(AROUND)).mean()/ALONG*j
            else:
                d=P[I[j-1]].mean(0)-P[I[j-3]].mean(0);P[I[j]]=P[I[j-1]]+unit(d)*reach(np.arange(AROUND))[:,None]/ALONG
            c.V[I[j]]=c.V[I[max(1,j-1)]].mean(0)
        self.show(top)
        k=np.arange(AROUND)/AROUND*2*pi;c.free[:]=0;c.free[:(top+1)*AROUND]=1;c.free[I[0]]=0
        cross=I[1:rows+1,:AROUND//2],I[1:rows+1,AROUND//2:]
        def each(t):
            p=a+(b-a)*t;r=self.ring(p);P[I[0]]=r;m=r.mean(0)
            deep=math.radians(30+50*(1-(1-min(1,p/.66))**2));d=unit(np.array([s*math.cos(deep),-.62*math.cos(deep)-.26*float(smooth(0,.25,p)-smooth(.40,.80,p)),-math.sin(deep)]))
            tip=I[max(1,rows-2):top+1];away=(m+d*(reach(16)*rows/ALONG*.925+.004)-P[I[rows]].mean(0))*pull*.10
            P[tip]+=away
            if pull:
                # The fold stands open. It is two layers thick and does not fall together.
                q=P[I[max(1,rows-1)]];young=1-float(smooth(3,18,rows));axis=unit(unit(np.array([s*.62,-.75,-.10]))*young+(1-young)*unit(P[I[rows]].mean(0)-P[I[max(0,rows-4)]].mean(0)))
                e=np.array([0,0,1.])-axis*axis[2];e=unit(e);f=np.cross(axis,e)*(1 if s<0 else 1)
                old=P[I[rows]];cc=old.mean(0);w=float(girth(rows))/2/pi*.97
                # The right way round for this side: the front of the ring is towards the player.
                if f[1]>0:f=-f
                goal=cc+(np.cos(k)[:,None]*e*(1.12+.28*young)+np.sin(k)[:,None]*f*(.88-.18*young))*w
                for n,j in enumerate(range(top,max(0,rows-6),-1)):P[I[j]]+=(goal-cc+P[I[j]].mean(0)-P[I[j]])*.07*pull*(1-n/12)
            # What is inside keeps the two sides apart.
            u,v=P[cross[0]],P[cross[1]];e=v-u;n=np.linalg.norm(e,axis=-1,keepdims=True)+1e-6
            least=(.020*pull+.010)*np.minimum(1,np.abs(np.sin((np.arange(AROUND//2)+.5)/AROUND*2*pi))*1.6+.2)[None,:,None]
            w=e/n*np.maximum(0,least-n)*.25;P[cross[0]]-=w;P[cross[1]]+=w
        c.after=[open_tube(I[:top+1]),layers_on(I[2:top+1].ravel(),self.front,.007)];c.puffs=[];c.puff(I[:top+1],.72+.55*pull)
        c.run(seconds,g=1.0 if pull else .8,damp=4.,each=each)
    def record(self,rows):
        P=self.c.P[self.I].copy();top=min(ALONG,rows+3)
        P[top+1:]=P[top];self.frames.append(P)
def layers_on(moving,still,gap):
    """The same against a sheet that stays where it is, for a sleeve that hangs before the body."""
    lo=still.min(0)[[0,2]]-.02;w=int((still[:,0].max()+.02-lo[0])/CELL)+3;h=int((still[:,2].max()+.02-lo[1])/CELL)+3
    c=((still[:,[0,2]]-lo)/CELL).astype(int);i=c[:,1]*w+c[:,0]
    n=np.bincount(i,minlength=w*h);y=np.where(n>0,np.bincount(i,still[:,1],w*h)/np.maximum(n,1),9.)
    def push(P):
        q=P[moving];c=((q[:,[0,2]]-lo)/CELL).astype(int);ok=(c[:,0]>=0)&(c[:,0]<w)&(c[:,1]>=0)&(c[:,1]<h)
        i=np.where(ok,c[:,1]*w+np.clip(c[:,0],0,w-1),0);i=np.clip(i,0,w*h-1)
        d=np.where(ok,np.clip(q[:,1]-(y[i]-gap),0,.004),0);P[moving,1]-=d
    return push
STEP=3
def turn(g_in,g_out,side):
    """Every third row is a frame. The last ones let go of the cuff and let the sleeve fall."""
    s=(-1,1)[side];P,Q=g_in.c.P,g_out.c.P;S=g_in.S[side]
    t=Turn(g_in.sleeve(),s,(P[S[0]],Q[S[0]]),Q[np.unique(g_in.F)])
    n=ALONG//STEP;total=n+REST;a=0.
    t.c.P[t.I[0]]=P[S[0]];t.show(0);t.record(0)
    for f in range(1,total+1):
        b=f/total;rows=min(ALONG,f*STEP)
        t.step(a,b,rows,.55 if f<=n else .55*(f-n),float(1-smooth(.74,.90,b)));t.record(rows);a=b
    # Before the first step only the ring is there. The rest starts as it goes on.
    F=np.array(t.frames);F[0,1:]=F[0,:1]+(F[1,1:]-F[1,:1])*.9;return F
REST=4

# What is sewn on, and what the picture needs to know about every point.

def even(P,times=1):
    """Takes the last small dents out of a sheet. Its edges stay."""
    P=P.copy()
    for _ in range(times):P[1:-1,1:-1]=P[1:-1,1:-1]*.5+(P[:-2,1:-1]+P[2:,1:-1]+P[1:-1,:-2]+P[1:-1,2:])*.125
    return P
def calm(P):
    """The same for a sleeve. Near the armhole, where most cloth gathers, its folds are soft and round."""
    P=P.copy();j=np.arange(1,len(P)-1)
    for n in range(9):
        k=np.where(n<2+7*(1-smooth(16,42,j)),.5,0)[:,None,None]
        P[1:-1]+=k*((np.roll(P,1,1)+np.roll(P,-1,1))[1:-1]*.3+(P[:-2]+P[2:])*.2-P[1:-1])
    return P
def normals(P,wrap,way):
    a=(np.roll(P,-1,1)-np.roll(P,1,1)) if wrap else np.gradient(P,axis=1)
    return unit(np.cross(a,np.gradient(P,axis=0)))*way
POCKET=((.102,-.338),(.158,-.452),(.158,HEM+RIB))
def pocket(F,flat):
    """The pocket on the front: a second layer that is open along its two slanting sides."""
    rows,cols=30,44;out_=[];lanes=[]
    N=normals(F,False,-1)
    for i in range(rows+1):
        z=POCKET[0][1]+(POCKET[2][1]-POCKET[0][1])*i/rows
        w=np.interp(-z,[-q[1] for q in POCKET],[q[0] for q in POCKET]);x=np.linspace(-w,w,cols+1)
        # The same place on the front: the row by its height, the column by its width.
        r=float(np.interp(-z,-flat[:,COLS//2,1],np.arange(ROWS+1)));a=min(int(r),ROWS-1);f=r-a
        line=F[a]*(1-f)+F[a+1]*f;up=N[a]*(1-f)+N[a+1]*f;at=flat[a,:,0]*(1-f)+flat[a+1,:,0]*f
        q=np.stack([np.interp(x,at,line[:,k]) for k in range(3)],-1);n=unit(np.stack([np.interp(x,at,up[:,k]) for k in range(3)],-1))
        side=w-np.abs(x);open_=1 if z>POCKET[1][1] else 0
        edge=min((POCKET[0][1]-z),z-POCKET[2][1]);puff=.0022+.0035*smooth(0,.05,edge)+(.0045*np.exp(-side/.018) if open_ else -.0012*np.exp(-side/.006))*smooth(0,.012,edge)
        out_.append(q+n*puff[:,None]);lanes.append(np.stack([x,z+0*x,np.where(open_,side,.5),np.minimum(edge,side if not open_ else 9)+0*x],-1))
    return np.array(out_),np.array(lanes)
def cords(g,F):
    """Two cords come out of the hem of the hood and hang down over the front."""
    from scipy.interpolate import LinearNDInterpolator
    f=F[2:-6,6:-6].reshape(-1,3);cover=LinearNDInterpolator(f[:,[0,2]],f[:,1]);H=g.c.P[g.H];w=H.shape[1];out_=[]
    for s,(col,long,drift) in ((-1,(w-3,.255,.010)),(1,(2,.285,-.006))):
        base=H[5,col];n=58;q=[];x,z=base[0],base[2];x=s*max(.022,abs(x));top=F[0,COLS//2,2]
        for i in range(n+1):
            t=i/n;zz=z+.004-t*long-.0;xx=x+s*.016*float(smooth(0,.5,t))+drift*t*t+.0035*math.sin(t*7+s)*t
            y=cover(xx,min(zz,top-.012));y=float(y) if np.isfinite(y) else base[1]
            q.append((xx,y-.0045,zz))
        q=np.array(q);q[:4,1]=np.minimum(q[:4,1],base[1]-.004)
        for _ in range(6):q[1:-1,1]=np.minimum(q[1:-1,1],q[:-2,1]*.5+q[2:,1]*.5)
        q[1:-1]=q[1:-1]*.5+(q[:-2]+q[2:])*.25
        out_.append(q)
    return out_
def tube(q,s):
    d=unit(np.gradient(q,axis=0));side=unit(np.cross(d,[0,1.,0]));up=np.cross(side,d);k=np.arange(10)/10*2*pi;t=np.linspace(0,1,len(q))
    r=.0027+.0012*np.exp(-((t-.955)/.020)**2)-.0016*smooth(.975,1,t)
    P=q[:,None]+(np.cos(k)[None,:,None]*side[:,None]*1.15+np.sin(k)[None,:,None]*up[:,None]*.85)*r[:,None,None]
    far=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))])
    c=np.stack([np.broadcast_to(k/2/pi*.017,P.shape[:2]),np.broadcast_to(far[:,None],P.shape[:2]),np.ones(P.shape[:2]),np.broadcast_to(1-t[:,None],P.shape[:2])],-1)
    return P,c
SKY=[]
for _i in range(30):
    _z=(_i+.5)/30*1.55-.55;_a=_i*2.39996;_r=math.sqrt(max(0,1-_z*_z));SKY.append((_r*math.cos(_a),_r*math.sin(_a),_z))
SKY=np.array(SKY);SKY=SKY[SKY[:,1]<.55]
def shade(sheets_,wanted):
    """How much of the sky each point sees, on the outside and on the inside of the cloth. Every
    direction gets a small map of what lies nearest to it."""
    def fine(P,wrap):
        if wrap:P=np.concatenate([P,P[:,:1]],1)
        for ax in (0,1):
            A=np.moveaxis(P,ax,0);B=np.stack([A[:-1],A[:-1]*.5+A[1:]*.5],1).reshape(-1,*A.shape[1:]);P=np.moveaxis(np.concatenate([B,A[-1:]]),0,ax)
        return P.reshape(-1,3)
    solid=np.concatenate([fine(P,w) for P,w,_ in sheets_]);cell=.0052;size=260
    pts=[(P.reshape(-1,3),normals(P,w,way).reshape(-1,3)) for P,w,way in [sheets_[i] for i in wanted]]
    got=[[np.zeros(len(p)),np.zeros(len(p)),np.zeros(len(p))] for p,_ in pts]
    for d in SKY:
        a=unit(np.cross(d,[.3,.2,1.]));b=np.cross(d,a)
        def at(q):return np.clip((q@a+.67)/cell,0,size-1).astype(int)*size+np.clip((q@b+.67+.25*b[2])/cell,0,size-1).astype(int)
        near=np.full(size*size,-9.);np.maximum.at(near,at(solid),solid@d)
        for (p,n),g in zip(pts,got):
            c=n@d;w=np.abs(c)*(1+.6*d[2]);seen=near[at(p+n*np.sign(c)[:,None]*.004)]<p@d+.0085+.004*(1-np.abs(c))
            for side in (0,1):
                k=(c>0) if side==0 else (c<0);g[side]+=w*k*seen
            g[2]+=w
    out_=[]
    for (p,n),g in zip(pts,got):
        full=[sum(np.maximum(0,sgn*(n@d))*(1+.6*d[2]) for d in SKY) for sgn in (1,-1)]
        out_.append([np.clip(g[i]/np.maximum(full[i],1e-6),0,1) for i in (0,1)])
    return out_
def soften(a,shape,wrap):
    a=a.reshape(shape).copy()
    for _ in range(3):
        q=np.pad(a,((1,1),(0,0)),'edge');q=np.pad(q,((0,0),(1,1)),'wrap' if wrap else 'edge');a=(q[1:-1,1:-1]*2+q[:-2,1:-1]+q[2:,1:-1]+q[1:-1,:-2]+q[1:-1,2:])/6
    return a
SPAN=.80
def pack(P,a,b):
    q=np.zeros((P.size//3,4),'<i2');q[:,:3]=np.round(np.clip(P.reshape(-1,3)/SPAN,-1,1)*32767)
    q[:,3]=(np.round(a.ravel()*255).astype(int)|np.round(b.ravel()*255).astype(int)<<8).astype(np.uint16).view(np.int16)
    return q.tobytes()
def hide(g):
    """Moves what lies inside the body clear of its front and its back."""
    from scipy.interpolate import LinearNDInterpolator
    P=g.c.P;F,B=even(P[g.F]),even(P[g.B])
    f,b=[LinearNDInterpolator(q.reshape(-1,3)[:,[0,2]],q.reshape(-1,3)[:,1]) for q in (F,B)]
    for S in g.S:
        for j in range(4,ALONG+1):
            q=P[S[j]];k=min(1,(j-3)/6);lo,hi=f(q[:,[0,2]])+.007*k,b(q[:,[0,2]])-.005*k;lo=np.where(np.isfinite(lo),lo,-9);hi=np.where(np.isfinite(hi),hi,9)
            q[:,1]=np.maximum(np.minimum(q[:,1],hi),lo);P[S[j]]=q
def way_down(F,flat,tubes):
    """Where each cord lies on the flat front, for its shadow."""
    N=F.reshape(-1,3);U=flat.reshape(-1,2);out_=[];ends=[]
    for P,_ in tubes:
        q=P.mean(1);near=[]
        for a in q[4:]:
            i=np.argsort(((N[:,[0,2]]-a[[0,2]])**2).sum(1))[:4];w=1/(((N[i][:,[0,2]]-a[[0,2]])**2).sum(1)+1e-6);near.append((U[i]*w[:,None]).sum(0)/w.sum())
        near=np.array(near);out_.append(near);ends.append(near[-1,1])
    top=min(n[0,1] for n in out_);return top,ends,[np.interp(-np.linspace(top,e,8),-n[:,1],n[:,0]) for n,e in zip(out_,ends)]
def write(g_in,g_out,T):
    hide(g_in)
    # Only what is out. The rows behind it lie on top of each other.
    T=[np.array([np.concatenate([calm(P[:n]),P[n:]]) for P,n in zip(t,[min(ALONG+1,max(3,f*STEP+4)) for f in range(len(t))])]) for t in T]
    flat=[panel(True),panel(False)];states=[];ways=[]
    for g in (g_in,g_out):
        P=g.c.P;F,B,H=even(P[g.F]),even(P[g.B]),even(P[g.H],2)
        pk,pl=pocket(F,flat[0]);tubes=[tube(q,s) for q,s in zip(cords(g,F),(-1,1))]
        states.append([('front',F,False,-1,0),('back',B,False,1,0),('hood',H,False,1,1),('pocket',pk,False,-1,2)]+[('cord',t[0],True,1,3) for t in tubes])
        lanes=[pl]+[t[1] for t in tubes]
        ways.append(way_down(F,flat[0],tubes))
    def body(U,front):
        x,z=U[...,0],U[...,1];edge=np.abs(U[:,-1,0])[:,None]-np.abs(x)
        top=U[0,:,1][None,:]-z;return np.stack([x,z,z-(HEM+RIB),np.minimum(edge,top)],-1)
    h=g_in.H.shape;u,v=np.meshgrid(np.linspace(-.28,.28,h[1]),np.linspace(0,TALL,h[0]));lanes=[body(flat[0],1),body(flat[1],0),np.stack([u,v,np.minimum(.28-np.abs(u),TALL),v],-1)]+lanes
    # The shade of the two states, with the sleeves in place.
    shades=[]
    for g,st,fr in zip((g_in,g_out),states,(None,-1)):
        extra=[(T[i][fr] if fr else g.c.P[g.S[i]],True,(-1,1)[i]) for i in (0,1)]
        every=[(q[1],q[2],q[3]) for q in st]+extra;r=shade(every,range(len(every)))
        shades.append([[soften(x,every[i][0].shape[:2],every[i][1]) for x in r[i]] for i in range(len(every))])
    data=b'';names=[];first=0
    for i,(name,P,wrap,way,kind) in enumerate(states[0]):
        names.append(dict(name=name,rows=P.shape[0],columns=P.shape[1],wrap=wrap,way=way,kind=kind,first=first));first+=P.shape[0]*P.shape[1]
    for st,sh in zip(states,shades):
        for (name,P,*_),(a,b) in zip(st,sh):data+=pack(P,a,b)
    for c in lanes:data+=c.astype('<f4').tobytes()
    # The sleeves: as they lie inside the body, then one step after another on their way out.
    for i in (0,1):
        n=len(st);a,b=shades[0][n+i];data+=pack(g_in.c.P[g_in.S[i]],a,b)
        for f,P in enumerate(T[i]):
            # Rows that are not out yet lie on top of each other and would darken the rest.
            n=min(ALONG+1,max(2,f*STEP+4));r=shade([(q[1],q[2],q[3]) for q in states[1]]+[(P[:n],True,(-1,1)[i])],[len(states[1])])[0]
            now=[soften(x,(n,AROUND),True) for x in r];data+=pack(P,*[np.concatenate([x,x[-1:].repeat(ALONG+1-n,0)]) for x in now])
    (out/'Sleeves.bin').write_bytes(data)
    (out/'Sleeves.json').write_text(json.dumps(dict(span=SPAN,vertices=first,sheets=names,around=AROUND,along=ALONG,cuff=CUFF,step=STEP,frames=len(T[0]),
        hung=[round(float(x),4) for x in np.mean([[w[0],*w[1]] for w in ways],0)],cords=[[round(float(x),4) for x in np.mean([w[2][i] for w in ways],0)] for i in (0,1)],
        girth=[round(float(x),5) for x in girth(np.arange(ALONG+1))],long=LONG,short=SHORT))+'\n')
    print('written',len(data),first)

if __name__=='__main__':
    if look:look.mkdir(exist_ok=True,parents=True)
    both=[]
    for inside in (True,False):
        t=time.time();g=Garment(inside);kept=look and look/('in.npy' if inside else 'out.npy')
        if '--again' in sys.argv and kept and kept.exists():g.c.P=np.load(kept)
        else:g.hang(4.)
        if look:np.save(kept,g.c.P);view(sheets(g),str(kept.with_suffix('.png')))
        a,b,l,s=[np.concatenate([e[k] for e in g.c.groups]) for k in range(4)]
        d=np.linalg.norm(g.c.P[a]-g.c.P[b],axis=1);k=s>=1
        print('hung',round(time.time()-t,1),'length',np.percentile(d[k]/l[k],[1,50,99]).round(3),flush=True);both.append(g)
    t=time.time();turned=[turn(*both,side) for side in (0,1)];print('turned',round(time.time()-t,1),flush=True)
    write(*both,turned)
