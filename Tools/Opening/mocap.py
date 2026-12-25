"""Read recorded movement and express it on Elin's skeleton.

The recordings are BVH conversions of the Carnegie Mellon motion capture library, kept
outside the repository in work/mocap/cmu. See README.md for the clip list and the terms.
Everything here is in metres with z up. A figure at rest faces -y, as Elin does.
"""
from pathlib import Path
import math
import numpy as np
folder=Path(__file__).resolve().parents[2]/'work/mocap/cmu'
UNIT=.0254/.45
# BVH is y up and faces +z.
TURN=np.array([[1.,0,0],[0,0,-1.],[0,1.,0]])

def spin(axis,a):
    c,s=np.cos(a),np.sin(a);o,l=np.zeros_like(a),np.ones_like(a)
    rows=dict(X=[l,o,o,o,c,-s,o,s,c],Y=[c,o,s,o,l,o,-s,o,c],Z=[c,-s,o,s,c,o,o,o,l])[axis]
    return np.stack(rows,-1).reshape(a.shape+(3,3))

class Clip:
    """Joint positions and world rotations, both [frame, joint], at the recorded 120 Hz."""
    cache={}
    def __new__(cls,name):
        if name not in cls.cache:cls.cache[name]=super().__new__(cls)
        return cls.cache[name]
    def __init__(self,name):
        if hasattr(self,'names'):return
        head,body=(folder/(name+'.bvh')).read_text().split('MOTION',1)
        names,parents,offsets,channels,stack=[],[],[],[],[]
        for line in head.splitlines():
            w=line.split()
            if not w:continue
            if w[0] in('ROOT','JOINT'):
                parents.append(stack[-1] if stack else -1);names.append(w[1]);current=len(names)-1
            elif w[0]=='End':
                parents.append(stack[-1]);names.append(names[stack[-1]]+'End');channels.append([]);current=len(names)-1
            elif w[0]=='{':stack.append(current)
            elif w[0]=='}':stack.pop()
            elif w[0]=='OFFSET':offsets.append([float(x) for x in w[1:4]])
            elif w[0]=='CHANNELS':channels.append(w[2:])
        lines=body.strip().splitlines()
        # The first frame is the skeleton's own rest pose.
        data=np.array([l.split() for l in lines[2:] if l.strip()],float)[1:]
        self.name=name;self.names=names;self.rate=1/float(lines[1].split()[-1])
        self.index={n:i for i,n in enumerate(names)}
        n=len(data);R=np.zeros((n,len(names),3,3));P=np.zeros((n,len(names),3));rest=np.zeros((len(names),3))
        at=0
        for i,(p,o,c) in enumerate(zip(parents,np.array(offsets),channels)):
            local=np.broadcast_to(np.eye(3),(n,3,3)).copy();move=np.broadcast_to(o,(n,3)).copy()
            for channel in c:
                v=data[:,at];at+=1
                if channel.endswith('position'):move[:,'XYZ'.index(channel[0])]+=v
                else:local=local@spin(channel[0],np.radians(v))
            if p<0:R[:,i]=local;P[:,i]=move
            else:
                R[:,i]=R[:,p]@local
                P[:,i]=P[:,p]+np.einsum('fab,fb->fa',R[:,p],move);rest[i]=rest[p]+o
        assert at==data.shape[1],name
        self.p=P@TURN.T*UNIT;self.r=TURN@R@TURN.T;self.rest=rest@TURN.T*UNIT
        self.seconds=(n-1)/self.rate
    def at(self,joint):return self.p[:,self.index[joint]]

def even(r):
    """Restore orthonormal axes after averaging rotations."""
    u,_,v=np.linalg.svd(r)
    flip=np.linalg.det(u@v)<0
    u=u.copy();u[flip,:,2]*=-1
    return u@v
def unit(v):return v/np.maximum(1e-9,np.linalg.norm(v,axis=-1,keepdims=True))
def frames(a,b):
    """Axes from a main direction and an approximate second one, per row."""
    a=unit(np.asarray(a,float));b=np.asarray(b,float)
    b=unit(b-(a*b).sum(-1,keepdims=True)*a)
    return np.stack([a,b,np.cross(a,b)],-1)
def turned(a):
    """Rotation about the vertical for an array of angles."""
    return spin('Z',np.asarray(a,float))
def runs(flag):
    edge=np.flatnonzero(np.diff(np.r_[0,np.asarray(flag,int),0]))
    return list(zip(edge[::2],edge[1::2]))

PARTS='rot arm hand foot fall sole hold knee reach'.split()
class Track:
    """A stretch of performance on Elin's proportions, before feet and hands are settled.

    Torso rotations and the pelvis are in the world. Arms are directions in the frame of
    the chest, so a gesture survives being laid over another body. Feet keep the recorded
    path of the ankle and whether they carry weight. `rate` corrects recordings that play
    too fast, and `base` is the height of a ledge she starts from. `stood` names seconds when
    the performer stood, for recordings that start or end on the floor.
    """
    TORSO='pelvis spine chest neck head'.split()
    def __init__(self,clip,times,joints,mirror=False,rate=1.,lift=.05,speed=.42,base=0.,stood=None):
        c=Clip(clip);times=np.asarray(times,float)
        f=np.clip(times*c.rate,0,len(c.p)-1.001);i=f.astype(int);k=(f-i)[:,None]
        flip=np.diag([-1.,1,1]) if mirror else np.eye(3)
        def P(j):return (c.p[i,c.index[j]]*(1-k)+c.p[i+1,c.index[j]]*k)@flip
        def R(j):
            a=c.index[j]
            return flip@even(c.r[i,a]*(1-k[...,None])+c.r[i+1,a]*k[...,None])@flip
        J=self.joints=joints;ground=np.percentile(np.minimum(c.at('LeftToeBase')[:,2],c.at('RightToeBase')[:,2]),4)
        self.rot=dict(pelvis=R('Hips'),spine=even(.4*R('Hips')+.6*R('Spine')),chest=R('Spine1'),
                      neck=even(.5*R('Neck')+.5*R('Neck1')),head=R('Head'))
        self.fall={};self.arm={};self.hand={};self.foot={};self.sole={};self.hold={};self.knee={};self.reach={}
        hips=P('Hips');leg=[np.linalg.norm(c.rest[c.index['LeftLeg']]-c.rest[c.index['LeftUpLeg']]),
                            np.linalg.norm(c.rest[c.index['LeftFoot']]-c.rest[c.index['LeftLeg']])]
        self.scale=(np.linalg.norm(J['calf_l']-J['thigh_l'])+np.linalg.norm(J['foot_l']-J['calf_l']))/sum(leg)
        chest=self.rot['chest'];pelvis=self.rot['pelvis']
        for s in(-1,1):
            name=('Left' if (s>0)!=mirror else 'Right')
            u=unit(P(name+'ForeArm')-P(name+'Arm'));v=unit(P(name+'Hand')-P(name+'ForeArm'))
            # The elbow's hinge is fixed in the recorded upper arm, so it is steady even when straight.
            out=np.einsum('fab,b->fa',R(name+'Arm'),np.array([0,.87,-.5]))
            self.arm[s]=np.stack([np.einsum('fba,fb->fa',chest,x) for x in(u,v,out)],1)
            side='_l' if s>0 else '_r'
            fit=frames([s,0.,0],[0,0,-1.])@frames(J['ahead'+side],J['palm'+side]).T
            self.hand[s]=np.einsum('fba,fbc->fac',chest,R(name+'Hand')@fit)
            ankle,toe,knee,hip=(P(name+x) for x in('Foot','ToeBase','Leg','UpLeg'))
            line=unit(ankle-hip);bend=knee-hip;bend=bend-(bend*line).sum(1)[:,None]*line
            self.knee[s]=np.einsum('fba,fb->fa',pelvis,bend+.03*np.einsum('fab,b->fa',pelvis,np.array([0,-1.,0])))
            # Recorded joints sit a little inside the body, so a straight leg reads as bent.
            most=np.percentile(np.linalg.norm(c.at(name+'Foot')-c.at(name+'UpLeg'),axis=1),90)
            self.reach[s]=np.minimum(1,np.linalg.norm(ankle-hip,axis=1)/most)*.996
            # Learn what a flat foot looks like in this recording from its quietest moments.
            A,T=c.at(name+'Foot'),c.at(name+'ToeBase')
            q=max(1,int(c.rate*.05))
            pace=lambda x:np.linalg.norm(np.gradient(x,axis=0),axis=1)*c.rate*rate
            slow=pace(T)+pace(A)+8*np.abs(A[:,2]-np.percentile(A[:,2],20))+4*np.abs(T[:,2]-ground)
            if stood:slow[:int(stood[0]*c.rate)]=slow[int(stood[1]*c.rate)+1:]=99
            calm=np.argsort(slow)[:max(8,len(slow)//25)]
            flat=even(np.mean(c.r[calm,c.index[name+'Foot']],0)[None])[0];flat=flip@flat@flip
            way=(np.mean(T[calm]-A[calm],0))@flip
            toward=turned(math.atan2(way[0],-way[1]))
            self.sole[s]=R(name+'Foot')@flat.T@toward
            low=np.mean(A[calm,2])
            self.foot[s]=ankle.copy();self.foot[s][:,2]=(ankle[:,2]-low-base)*self.scale
            self.fall[s]=(ankle[:,2]-hips[:,2])*self.scale
            quiet=np.minimum(pace(T),pace(A))<speed
            near=np.minimum(T[:,2]-np.mean(T[calm,2]),A[:,2]-low)-base<lift
            self.hold[s]=(quiet&near)[np.clip(np.round(f).astype(int),0,len(quiet)-1)]
        self.root=hips.copy();self.root[:,2]=0
        self.bob=(hips[:,2]-np.percentile(c.at('Hips')[:,2],50))*self.scale
        for s in(-1,1):self.foot[s][:,:2]=self.root[:,:2]+(self.foot[s][:,:2]-self.root[:,:2])*self.scale
        across=pelvis[:,:,0];self.face=np.unwrap(np.arctan2(across[:,1],across[:,0]))
        self.source=hips
    def easy(self,s):
        """Let a hand hang from its forearm, for recordings whose wrist marker sat askew."""
        side='_l' if s>0 else '_r';v=self.arm[s][:,1]
        rest=frames(self.joints['ahead'+side],self.joints['palm'+side])
        self.hand[s]=frames(v,np.broadcast_to([-1.*s,.30,-.1],v.shape))@rest.T
        return self
    def travelled(self):
        step=np.linalg.norm(np.diff(self.root[:,:2],axis=0),axis=1)
        return np.r_[0,np.cumsum(step)]
    def place(self,xy,face):
        """Carry the performance to a new path and heading. `face` is the pelvis heading."""
        xy=np.broadcast_to(np.asarray(xy,float),(len(self.root),2));turn=turned(np.asarray(face)-self.face)
        turn=np.broadcast_to(turn,(len(self.root),3,3))
        for k in self.TORSO:self.rot[k]=turn@self.rot[k]
        for s in(-1,1):
            self.sole[s]=turn@self.sole[s]
            z=self.foot[s][:,2].copy()
            self.foot[s]=np.einsum('fab,fb->fa',turn,self.foot[s]-self.root)
            self.foot[s][:,:2]+=xy;self.foot[s][:,2]=z
        self.root=np.c_[xy,np.zeros(len(xy))];self.face=self.face*0+face
        return self
    def stand(self,at,face,sway=1.):
        """Keep her on one spot. The weight still shifts between the recorded feet."""
        middle=np.mean([(self.foot[s][:,:2]).mean(0) for s in(-1,1)],0)
        base=self.face.mean();r=turned(face-base)[:2,:2]
        return self.place(np.asarray(at)+(self.root[:,:2]-middle)@r.T*sway,self.face-base+face)
    def over(self,other,torso,legs=None,right=None,left=None,head=None):
        """Lay another performance over this one with a weight per part of the body."""
        legs,right,left,head=(torso if x is None else x for x in(legs,right,left,head))
        w=lambda x,n:np.asarray(np.broadcast_to(x,(len(self.root),)),float).reshape((-1,)+(1,)*n)
        blend=lambda a,b,k:even(a*(1-w(k,2))+b*w(k,2))
        for k in self.TORSO:self.rot[k]=blend(self.rot[k],other.rot[k],head if k in('neck','head') else torso)
        for s,k in((-1,right),(1,left)):
            self.arm[s]=unit(self.arm[s]*(1-w(k,2))+other.arm[s]*w(k,2))
            self.hand[s]=blend(self.hand[s],other.hand[s],k)
            self.foot[s]=self.foot[s]*(1-w(legs,1))+other.foot[s]*w(legs,1)
            self.sole[s]=blend(self.sole[s],other.sole[s],legs)
            self.knee[s]=self.knee[s]*(1-w(legs,1))+other.knee[s]*w(legs,1)
            self.reach[s]=self.reach[s]*(1-w(legs,0))+other.reach[s]*w(legs,0)
            self.fall[s]=self.fall[s]*(1-w(legs,0))+other.fall[s]*w(legs,0)
            self.hold[s]=np.where(w(legs,0)>.5,other.hold[s],self.hold[s])
        self.root=self.root*(1-w(torso,1))+other.root*w(torso,1)
        self.bob=self.bob*(1-w(torso,0))+other.bob*w(torso,0)
        return self
    def looped(self,n):
        """Fold the tail over the start so frame n continues as frame 0."""
        k=np.linspace(0,1,len(self.root)-n);k=k*k*(3-2*k)
        import copy
        tail,body=copy.deepcopy(self),copy.deepcopy(self)
        def cut(t,a,b):
            for name in PARTS:
                d=getattr(t,name)
                for key in d:d[key]=d[key][a:b]
            t.root,t.bob=t.root[a:b],t.bob[a:b]
            return t
        fold=cut(copy.deepcopy(self),0,len(k));cut(tail,n,None);cut(body,0,n)
        tail.over(fold,k)
        for name in PARTS:
            for key in getattr(body,name):getattr(body,name)[key][:len(k)]=getattr(tail,name)[key]
        body.root[:len(k)]=tail.root;body.bob[:len(k)]=tail.bob
        return body
