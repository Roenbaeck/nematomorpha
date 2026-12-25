"""Give Elin her performance on the original fourteen-second sound clock.

Recorded human movement supplies the posture, weight and timing. mocap.py reads it and
fits it to the joints swimmer.py leaves in work/opening/Rig.json. This script edits the
recordings together, then settles them on the pier: feet stay where they are planted,
hands reach the goggles, the head finds the player, and gravity shapes the jump.

Writes Motion.bin, one palette of 28 matrices for each thirtieth of a second, and
Motion.json, which names the stretches. The last matrix carries the swing of her hair.
"""
from pathlib import Path
import json, math, sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from math import sin, cos, pi
import numpy as np
from mocap import Track, even, turned, runs, unit as units
root=Path(__file__).resolve().parents[2]
folder=root/'Sources/Kitchen/Stage/Pier'
rig=json.loads((root/'work/opening/Rig.json').read_text())
J={k:np.array(v,float) for k,v in rig['joints'].items()}
BONES=rig['bones']
DECK=.441
RATE=30
# Where she waits, and her heading there. Heading 0 faces -y, and the camera is at 1.96.
HOME=np.array([.14,9.65]);TAKE=1.96
LEG=np.linalg.norm(J['calf_l']-J['thigh_l'])+np.linalg.norm(J['foot_l']-J['calf_l'])

def unit(v):return np.asarray(v,float)/max(1e-9,np.linalg.norm(v))
def ease(a,b,x):
    t=np.clip((np.asarray(x,float)-a)/(b-a),0,1)
    return t*t*(3-2*t)
def gate(a,b,c,d,x):return ease(a,b,x)*(1-ease(c,d,x))
def mix(a,b,x):return np.asarray(a,float)*(1-x)+np.asarray(b,float)*x
def curve(t,*keys):
    """Smooth keyed value: pairs of time and value."""
    out=np.full(np.shape(t),keys[0][1],float)
    for (a,x),(b,y) in zip(keys,keys[1:]):out=np.where(t>a,x+(y-x)*ease(a,b,t),out)
    return out
def smooth(x,sigma,wrap=False):
    n=int(4*sigma)+1;k=np.exp(-.5*(np.arange(-n,n+1)/sigma)**2);k/=k.sum()
    x=np.asarray(x,float);p=np.pad(x,[(n,n)]+[(0,0)]*(x.ndim-1),mode='wrap' if wrap else 'edge')
    return np.apply_along_axis(lambda v:np.convolve(v,k,'valid'),0,p)
def yaw(a):return np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1.]])
def pitch(a):return np.array([[1.,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]])
def roll(a):return np.array([[cos(a),0,sin(a)],[0,1.,0],[-sin(a),0,cos(a)]])
def about(axis,a):
    x,y,z=unit(axis)
    k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+sin(a)*k+(1-cos(a))*(k@k)
def basis(a,b):
    """Orthonormal frame from a main direction and an approximate second one."""
    a=unit(a);b=unit(np.asarray(b,float)-np.dot(a,b)*a)
    return np.column_stack([a,b,np.cross(a,b)])
def swing(a,b):
    """Shortest rotation from one direction to another."""
    a,b=unit(a),unit(b)
    axis=np.cross(a,b);s=np.linalg.norm(axis)
    return np.eye(3) if s<1e-7 else about(axis,math.atan2(s,np.dot(a,b)))
def halfway(a,b,t):
    r=b@a.T
    angle=math.acos(min(1.,max(-1.,(np.trace(r)-1)/2)))
    if angle<1e-6:return a
    axis=np.array([r[2,1]-r[1,2],r[0,2]-r[2,0],r[1,0]-r[0,1]])
    return about(axis,angle*t)@a
class Bone:
    """A rigid transform carrying a rest joint to its place in the world."""
    def __init__(self,rest,place,r):
        self.r=r;self.t=np.asarray(place,float)-r@np.asarray(rest,float)
    def __call__(self,p):return self.r@np.asarray(p,float)+self.t
    def matrix(self):
        m=np.eye(4);m[:3,:3]=self.r;m[:3,3]=self.t
        return m
def winding(r,axis):
    """Angle of a rotation about an axis, from -pi to pi."""
    q=np.array([r[2,1]-r[1,2],r[0,2]-r[2,0],r[1,0]-r[0,1]])
    return 2*math.atan2(np.dot(q,axis),1+np.trace(r)+1e-6)
def limb(a,b,c,origin,end,pole,relaxed,socket,through=None):
    """Two-bone reach. Both segments share the plane of the bend, so elbows and knees
    fold on their own axis. `relaxed` hands some of the upper roll back to the socket,
    measured in the socket's own frame so her heading never winds up a shoulder."""
    l1,l2=np.linalg.norm(b-a),np.linalg.norm(c-b)
    v=end-origin
    d=min(max(np.linalg.norm(v),abs(l1-l2)+.001),(l1+l2)*.9992)
    u=unit(v)
    x=(l1*l1-l2*l2+d*d)/(2*d)
    e=unit(pole-np.dot(pole,u)*u)
    joint=origin+x*u+math.sqrt(max(l1*l1-x*x,0))*e
    tip=origin+u*d
    along=unit(c-a)
    # The hinge axis stays well defined through a full bend. The elbow's direction does not.
    hinge=np.cross(u,e)
    rest=np.cross(along,unit(b-a-np.dot(b-a,along)*along))
    upper=basis(joint-origin,hinge)@basis(b-a,rest).T
    lower=basis(tip-joint,hinge)@basis(c-b,rest).T
    # Raising an arm sideways first keeps its natural roll small everywhere it can reach.
    way=socket.T@(joint-origin)
    free=socket@(swing(b-a,way) if through is None else swing(through,way)@swing(b-a,through))
    axis=unit(joint-origin)
    upper=about(axis,(1-relaxed)*winding(upper@free.T,axis))@free
    return Bone(a,origin,upper),Bone(b,joint,lower),tip

SIDE={-1:'_r',1:'_l'}
def stance(at,face,s):
    """Her waiting footprints, as the ground under the ankle and the turn of the foot."""
    place=np.array([.112*s,.020 if s>0 else -.022])
    return np.asarray(at)+yaw(face)[:2,:2]@place,face+(.24 if s>0 else -.13)

def feet(track,pins,still,wrap):
    """Lock each supporting foot to one place and spread the correction over the swing."""
    n=len(track.root);result={}
    for s in(-1,1):
        rest=J['toes'+SIDE[s]]-J['foot'+SIDE[s]];ankle=J['foot'+SIDE[s]]
        hold=track.hold[s].copy()|still
        for a,b in runs(~hold):
            if b-a<=2 and a>0 and b<n:hold[a:b]=True
        for a,b in runs(hold):
            if b-a<=1:hold[a:b]=False
        raw=track.foot[s]+[0,0,DECK+ankle[2]];sole=track.sole[s]
        front=-sole[:,:,1];tilt=-np.arcsin(np.clip(front[:,2],-1,1));turn=np.arctan2(front[:,0],-front[:,1])
        spot=raw.copy();rot=sole.copy();plants=[]
        for a,b in runs(hold):
            flat=np.exp(-(tilt[a:b]/.16)**2)+1e-3
            way=np.angle((np.exp(1j*turn[a:b])*flat).sum())
            ball=raw[a:b]+np.einsum('fab,b->fa',sole[a:b],rest)
            here=(ball[:,:2]*flat[:,None]).sum(0)/flat.sum()-(yaw(way)@(rest*[1,1,0]))[:2]
            for f,p,h in pins.get(s,[]):
                if a<=f<b:here,way=np.asarray(p,float),h
            plants.append((a,b,here,way))
            for i in range(a,b):
                # A long stance keeps the sole down except as she arrives and leaves.
                far=min(i-a if a>0 else 99,b-1-i if b<n else 99)
                e=tilt[i];e=math.copysign(max(0,abs(e)-.06),e)*(1-ease(5,10,far))
                e=max(-.42,min(1.05,e))
                pivot=ankle*[1,1,0]+rest*[1,1,0] if e>0 else ankle*[1,1,0]+[0,.035,0]
                level=yaw(way);rot[i]=level@pitch(e)
                spot[i]=np.r_[here,DECK]+level@(pivot-ankle*[1,1,0])+rot[i]@(ankle-pivot)
        # Between plants the recorded swing survives, eased from one footprint to the next.
        for a,b in runs(~hold):
            before=a-1 if a>0 else None;after=b if b<n else None
            if before is None and after is None:continue
            ends=[(spot[q]-raw[q],rot[q]@sole[q].T) if q is not None else None for q in(before,after)]
            first,last=ends[0] or ends[1],ends[1] or ends[0]
            for i in range(a,b):
                k=ease(0,1,(i-a+1)/(b-a+1))
                spot[i]=raw[i]+mix(first[0],last[0],k);rot[i]=halfway(first[1],last[1],k)@sole[i]
                # Bare toes clear the boards.
                for p in(rest,np.array([0,.03,-ankle[2]]),rest+[0,-.05,0]):
                    low=DECK+.004-(spot[i]+rot[i]@p)[2]
                    if low>0 and spot[i][2]>DECK*.5 and not track.airborne[i]:spot[i][2]+=low
        result[s]=(spot,rot,hold,plants)
    return result

def settle(track,pins={},still=False,look=None,goals=(),curl=None,flight=None,wrap=False,free=1.,clear=None):
    """Turn an edited performance into bone transforms."""
    n=len(track.root)
    if not hasattr(track,'float'):track.float=np.zeros(n)
    track.airborne=track.float>0
    ground=feet(track,pins,still,wrap)
    # The pelvis rides on the legs that carry her, bent as much as the performer bent them.
    total=np.full(n,.02);height=total*(DECK+J['pelvis'][2]-.012+track.bob);top=np.full(n,9.)
    for s in(-1,1):
        spot,_,hold,_=ground[s]
        w=smooth(hold.astype(float),1.3,wrap)*np.where(hold,1,.35)
        hip=np.einsum('fab,b->fa',track.rot['pelvis'],J['thigh'+SIDE[s]]-J['pelvis'])
        flat=np.linalg.norm(spot[:,:2]-track.root[:,:2]-hip[:,:2],axis=1)
        z=lambda r:spot[:,2]-hip[:,2]+np.sqrt(np.maximum((r*LEG)**2-flat**2,.02))
        height+=w*z(np.clip(track.reach[s],.5,.996));total+=w
        top=np.minimum(top,np.where(w>.3,z(.998),9.))
    height=smooth(np.minimum(height/total,top),1.2,wrap)
    base=np.c_[track.root[:,:2],height]
    if flight is not None:base=flight(base)
    chest=track.rot['chest'];out=[];record={}
    press={s:smooth(ground[s][2]*(1-track.float),.8,wrap) for s in(-1,1)}
    head=track.rot['head'];neck=track.rot['neck']
    if look is not None:
        aim_yaw,aim_pitch,weight=look
        near=np.einsum('fba,fbc->fac',chest,head)
        stray=np.einsum('fab,fbc->fac',near,np.transpose(even(smooth(near.reshape(n,9),24,wrap).reshape(n,3,3)),(0,2,1)))
        for i in range(n):
            free_yaw=math.atan2(chest[i,1,0],chest[i,0,0])
            turn=(aim_yaw[i]-free_yaw+pi)%(2*pi)-pi
            turn=1.15*math.tanh(turn/1.15)
            seen=yaw(free_yaw+turn)@pitch(aim_pitch[i])@halfway(np.eye(3),stray[i],.8)
            head[i]=halfway(head[i],seen,weight[i])
            neck[i]=halfway(chest[i],head[i],.46)
    for i in range(n):
        bones={}
        pelvis=Bone(J['pelvis'],base[i],track.rot['pelvis'][i])
        spine=Bone(J['spine'],pelvis(J['spine']),track.rot['spine'][i])
        ribs=Bone(J['chest'],spine(J['chest']),chest[i])
        nape=Bone(J['neck'],ribs(J['neck']),neck[i])
        skull=Bone(J['head'],nape(J['head']),head[i])
        bones.update(pelvis=pelvis,spine=spine,chest=ribs,neck=nape,head=skull)
        for s in(-1,1):
            side=SIDE[s];N=lambda name:J[name+side];out_=np.array([s,1.,1.])
            u,v,pole=track.arm[s][i]
            # Shoulder blades rise and slide forward with the arm.
            lift=.34*float(ease(-.75,1.25,math.asin(max(-1,min(1,u[2])))));slide=.20*max(0.,-u[1])
            collar=Bone(N('clavicle'),ribs(N('clavicle')),chest[i]@roll(-s*lift)@yaw(-s*slide))
            shoulder=collar(N('upper'))
            l1,l2=np.linalg.norm(N('fore')-N('upper')),np.linalg.norm(N('hand')-N('fore'))
            line=unit(u*l1+v*l2)
            # Two blended arms agree on where the elbow is, but not always on where it points.
            pole=(u-np.dot(u,line)*line)+.12*(pole-np.dot(pole,line)*line)
            wrist=shoulder+chest[i]@(u*l1+v*l2);pole=chest[i]@unit(pole);hand=chest[i]@track.hand[s][i]
            fold=curl[s][i] if curl else .3
            for g in goals:
                if g['side']!=s:continue
                w=float(g['weight'][i])
                if w<1e-4:continue
                frame={'head':skull,'chest':ribs,'pelvis':pelvis}[g['frame']]
                offset=np.array([g['drift'][i],0,.4*g['drift'][i]]) if 'drift' in g else 0
                if 'track' in g:
                    where,pose=g['track'][(s,i)];g=dict(g,wrist=where,**pose)
                wrist=mix(wrist,frame((np.asarray(g['wrist'])+offset)*out_),w)
                hand=halfway(hand,frame.r@basis(np.asarray(g['finger'])*out_,np.asarray(g['palm'])*out_)@basis(J['ahead'+side],J['palm'+side]).T,w)
                pole=mix(pole,frame.r@(unit(g['elbow'])*out_),w*g.get('steer',.8))
                # On the way the elbow swings outwards, so it never crosses the arm's own line.
                pole=pole+chest[i]@(np.array([1.3,.3,0])*out_)*4*w*(1-w)*.45
                fold=fold+(g['curl']-fold)*w
            # Keep hanging arms outside the hips and ribs.
            local=pelvis.r.T@(wrist-pelvis.t);wide=np.array([.232,.150])
            deep=np.hypot(*((local[:2]-[0,.0])/wide));band=float(gate(.45,.62,1.02,1.22,local[2]))
            if deep<1 and local[0]*s>0:local[0]+=s*band*(wide[0]*math.sqrt(max(0,1-(local[1]/wide[1])**2))-abs(local[0]))*free
            if clear is not None:
                # Arms swing beside her, not across her.
                least=clear[i];x=local[0]*s
                if least>0:local[0]=s*(x+band*(.5*(least+x+math.sqrt((least-x)**2+.004))-x))
            wrist=pelvis.r@local+pelvis.t
            upper,fore,tip=limb(N('upper'),N('fore'),N('hand'),shoulder,wrist,pole,.45,collar.r,np.array([s,0,-.25]))
            axis=unit(fore.r@(N('hand')-N('fore')));ahead=unit(J['ahead'+side])
            flex=math.acos(min(1.,max(-1.,np.dot(axis,hand@ahead))))
            if flex>1.0:hand=swing(hand@ahead,mix(axis,hand@ahead,1.0/flex))@hand
            relative=hand@fore.r.T
            spin=winding(relative,axis)
            # A forearm can only turn so far. Beyond that the whole hand gives way.
            held=1.35*math.tanh(spin/1.35)*(1-float(ease(1.9,2.9,abs(spin))))
            hand=about(axis,held-spin)@hand;spin=held
            palm=Bone(N('hand'),tip,hand)
            twist=Bone(N('fore'),fore(N('fore')),about(axis,spin*.62)@fore.r)
            across=J['across'+side]
            fingers=Bone(N('fingers'),palm(N('fingers')),hand@about(across,fold*.9))
            tips=Bone(N('tips'),fingers(N('tips')),fingers.r@about(across,fold*1.25))
            spot,rot,_,_=ground[s];end=spot[i];sole=rot[i]
            if track.float[i]>0:end=mix(end,np.r_[track.foot[s][i][:2],base[i,2]+track.fall[s][i]],track.float[i])
            knee=pelvis.r@units(track.knee[s][i])
            hip=pelvis(N('thigh'))
            thigh,calf,heel=limb(N('thigh'),N('calf'),N('foot'),hip,end,knee,.35,pelvis.r)
            loose=calf.r@pitch(.30);odd=math.acos(max(-1,min(1,(np.trace(sole@loose.T)-1)/2)))
            if odd>.85:sole=halfway(sole,halfway(loose,sole,.85/odd),1-press[s][i])
            foot=Bone(N('foot'),heel,sole)
            point=-math.asin(max(-1,min(1,sole[2,1]*-1)))
            # Toes stay on the boards while the heel comes up.
            bend=max(0,min(1.1,point))*press[s][i]
            toes=Bone(N('toes'),foot(N('toes')),sole@pitch(-bend-.08*(1-press[s][i])))
            for name,b in dict(clavicle=collar,upper=upper,fore=fore,twist=twist,hand=palm,fingers=fingers,tips=tips,
                               thigh=thigh,calf=calf,foot=foot,toes=toes).items():bones[name+side]=b
        out.append(np.array([bones[b].matrix() for b in BONES]))
    m=np.array(out);record['plants']={s:ground[s][3] for s in(-1,1)};record['hold']={s:ground[s][2] for s in(-1,1)}
    # The recordings have a little marker noise left. Take it off without rounding the accents.
    return tidy(m,wrap),record
def tidy(m,wrap):
    r=even(smooth(m[:,:,:3,:3].reshape(len(m),-1),.62,wrap).reshape(len(m),27,3,3))
    rest=np.array([J[b] for b in BONES])
    p=np.einsum('fjab,jb->fja',m[:,:,:3,:3],rest)+m[:,:,:3,3]
    p=smooth(p.reshape(len(m),-1),.62,wrap).reshape(len(m),27,3)
    m=m.copy();m[:,:,:3,:3]=r;m[:,:,:3,3]=p-np.einsum('fjab,jb->fja',r,rest)
    return m
def hair(m,wrap=False):
    """A sprung ponytail: how far its loose end trails the head, in metres."""
    k=BONES.index('head');tail=np.array([0,.12,1.36])
    p=m[:,k,:3,:3]@tail+m[:,k,:3,3]
    if wrap:p=np.concatenate([p,p,p])
    x=p[0].copy();v=np.zeros(3);swung=[];step=1/RATE/8
    for a,b in zip(p,np.r_[p[1:],p[-1:]]):
        swung.append(x-a)
        for j in range(8):
            goal=a+(b-a)*j/8
            v+=(150*(goal-x)-9*v+7.*(b-a)*RATE*0)*step;x=x+v*step
    d=np.array(swung);size=np.linalg.norm(d,axis=1,keepdims=True)
    d*=.17*np.tanh(size/.17)/np.maximum(size,1e-6)
    return d[len(m):2*len(m)] if wrap else d

# Hand poses that need to land exactly: where the wrist goes, where fingers and palm point.
TEMPLE=dict(frame='head',wrist=[.158,-.098,1.418],finger=[-.52,.34,.78],palm=[-.80,-.26,-.44],elbow=[.72,-.10,-1.],curl=.62)
RIM=dict(frame='head',wrist=[.150,-.168,1.372],finger=[-.46,.20,.86],palm=[-.84,.22,-.50],elbow=[.62,-.05,-1.],curl=.50)
HIP=dict(frame='pelvis',wrist=[.212,.022,.962],finger=[-.42,-.82,-.42],palm=[-.88,.34,-.22],elbow=[1.,.55,-.05],curl=.30,steer=1.)
def clip(name,times,**k):return Track(name,times,J,**k)
def seconds(a,b):return np.arange(round((b-a)*RATE)+1)/RATE+a
def towards(p,q=HOME):
    """Heading from q to p."""
    d=np.asarray(p,float)-q
    return math.atan2(d[0],-d[1])
def along(points,f):
    """A smooth path through a few points, by fraction of its length."""
    a,b,c=[np.array(p,float) for p in points];k=np.linspace(0,1,200)[:,None]
    q=(1-k)**2*a+2*k*(1-k)*b+k*k*c
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];s/=s[-1]
    f=np.clip(f,0,1);k=np.interp(f,s,k[:,0])[:,None]
    way=2*(1-k)*(b-a)+2*k*(c-b)
    return (1-k)**2*a+2*k*(1-k)*b+k*k*c,np.arctan2(way[:,0],-way[:,1])

def quiet(n,start):
    """Standing and listening, with her weight drifting from leg to leg."""
    t=np.arange(n)/RATE
    return clip('18_08',start+t)

def take():
    """The fourteen seconds that Mum's phone records."""
    t=np.arange(421)/RATE
    # Fussing with the goggles, then "Wait, wait. I need a proper run-up!" with both hands.
    her=quiet(421,4.2).stand(HOME,TAKE,.8)
    fuss=clip('79_84',np.clip(.62+t*1.05,0,4.6)).stand(HOME,TAKE,.7)
    her.over(fuss,.5*gate(0,.6,1.5,2.0,t),0,right=1-ease(1.5,2.,t),left=1-ease(1.35,1.85,t),head=0)
    says=clip('19_08',np.clip(t-1.22,0,5.8)).stand(HOME,TAKE,.75)
    her.over(says,ease(1.35,2.0,t),ease(1.35,2.,t),right=ease(1.62,2.1,t),left=ease(1.45,1.95,t))
    waits=clip('18_08',np.clip(12.95+(t-5),12.95,17.2)).stand(HOME,TAKE,.8)
    k=ease(5.0,5.85,t)
    her.over(waits,k,k,right=ease(5.05,5.8,t),left=ease(4.75,5.5,t))

    # She backs off without taking her eyes from the camera. A recorded walk, run backwards.
    BACK=np.array([-.50,8.42])
    clock=8.52-np.cumsum(ease(6.5,7.0,t))/RATE*1.0
    back=clip('81_01',np.clip(clock,6.15,8.52)).easy(1);gone=back.travelled()
    route,_=along([HOME,[-.12,9.02],BACK],gone/gone[-1])
    back.place(route,curve(t,(6.45,TAKE),(7.5,2.52),(8.7,2.42)))
    k=ease(6.45,6.95,t);her.over(back,k,k)

    # A short run-up, two-thirds of the width of the pier. That recording plays at half speed.
    LAUNCH=np.array([.80,9.507]);GO=10.12;PUSH=GO-.23
    # The splash is timed to this moment and place.
    WET=10.915-GO;AWAY=(np.array([1.832,9.411])-LAUNCH)/WET
    pace=1.155-(GO-t)*.5
    run=clip('75_01',np.clip(pace,.40,1.2),mirror=True,rate=.5,lift=.045,speed=.6);gone=run.travelled()
    start,stop=np.interp([8.86,GO],t,gone);fraction=(gone-start)/(stop-start)
    route,way=along([BACK,[.12,9.30],LAUNCH],fraction)
    run.place(route,mix(2.42,way,ease(8.9,9.5,t)))
    k=ease(8.62,9.02,t);her.over(run,k,k)

    # A leap from a ledge, two thirds of a second in the air like hers.
    dt=np.maximum(0,t-GO)
    leap=clip('82_04',np.clip(1.86+(t-GO)*.92,1.6,2.62),base=.77)
    # The cameras lost some markers at take-off and again at the top. Ease the body over it.
    for k in leap.TORSO:leap.rot[k]=even(smooth(leap.rot[k].reshape(421,9),2.6).reshape(421,3,3))
    glide=np.where(dt<WET,dt,WET+.35*(1-np.exp(-np.maximum(0,dt-WET)/.35)))
    drift=LAUNCH+AWAY*glide[:,None]+np.array([.095,.22])*ease(11.4,13.0,t)[:,None]
    leap.place(np.where((t>=GO)[:,None],drift,route),curve(t,(10.0,1.72),(10.75,1.96),(11.25,1.96),(12.6,2.262)))
    k=ease(GO-.24,GO+.04,t);her.over(leap,k,ease(GO-.32,GO-.12,t),right=k,left=0)
    # Her arms start from a second jump. The left one goes up once the first is clear again.
    fling=clip('75_03',np.clip(np.where(t<GO,.775+(t-GO)*.46,.775+(t-GO)*.27),.60,1.10),mirror=True,rate=.5)
    her.over(fling,0,0,right=ease(GO-.27,GO-.02,t),left=ease(GO-.32,GO-.02,t),head=0)
    late=1.86+(t-GO)*.92-2.36
    high=clip('82_04',np.clip(2.36+.5*(late+np.sqrt(late*late+.004)),1.6,2.62),base=.77);high.place(leap.root[:,:2],leap.face)
    her.over(high,0,0,right=0,left=ease(GO+.08,GO+.42,t),head=0)
    # In the lake the laugh comes from the ribs.
    up=t-12.9;laugh=clip('80_44',1.24+.5*(up+np.sqrt(up*up+.02))).stand([0,0],0)
    laugh.place(her.root[:,:2],curve(t,(11.25,1.96),(12.6,2.262)))
    k=ease(10.84,11.12,t);her.over(laugh,k,0,right=ease(11.2,11.7,t),left=ease(11.2,11.7,t),head=k)
    her.root[:,:2]=np.where((t>=GO)[:,None],drift,her.root[:,:2])
    for s in(-1,1):her.hold[s][:round(6.6*RATE)]=True;her.hold[s][t>GO+.02]=False
    her.float=ease(GO-.02,GO+.12,t)
    # Knees up at the top, one higher than the other, and legs long again for the water.
    for s,lift in((-1,.21),(1,.11)):her.fall[s]=her.fall[s]+lift*gate(GO+.03,GO+.32,10.58,10.88,t)

    def flight(base):
        base=base.copy();z0=1.39
        # The last step takes her weight, then the leg drives her up into the flight.
        a=int(np.searchsorted(t,PUSH));za,va=base[a,2],(base[a,2]-base[a-2,2])*RATE/2
        # Same moment and height at the surface whatever the push-off gave her.
        v=(.924-z0+4.9*WET**2)/WET
        fall=z0+v*dt-4.9*dt*dt
        T=GO-t[a];q=np.clip((t-t[a])/T,0,1)
        drive=(2*q**3-3*q**2+1)*za+(q**3-2*q**2+q)*T*va+(3*q**2-2*q**3)*z0+(q**3-q**2)*T*v
        base[a:,2]=drive[a:]
        k=WET+.205;zs=z0+v*k-4.9*k*k;vs=v-9.8*k;deep=-1.26
        sink=deep+(zs-deep)*np.exp(np.minimum(0,vs/(zs-deep)*(dt-k)))
        z=np.where(dt<k,fall,sink)
        # She kicks for the surface, comes out to the shoulders and settles.
        rise=curve(t,(12.38,0),(13.42,1.));top=-.375-.085*ease(13.35,13.8,t)+.014*np.sin((t-13.3)*4.6)*ease(13.4,13.8,t)
        z=mix(z,top,rise)
        base[t>GO,2]=z[t>GO]
        return base
    # Head: the player, the boards behind her, the edge, the camera again, then the water.
    camera=np.array([5.0,11.67])
    aim=np.array([towards(camera,p) for p in her.root[:,:2]])
    aim=aim+curve(t,(0,.05),(.5,.13),(1.35,.10),(1.75,0))+curve(t,(2.9,0),(3.3,-.30),(3.95,-.26),(4.35,0))
    aim=aim+curve(t,(8.75,0),(9.15,-.42),(9.75,-.36),(10.2,-.05))
    down=curve(t,(0,.05),(.45,.20),(1.3,.15),(1.75,-.03),(2.9,-.02),(3.3,.05),(4.3,-.03),(6.5,0),(7.0,.13),(7.7,.10),(8.3,.0),
               (8.8,.02),(9.2,.22),(9.75,.20),(10.2,-.06),(10.55,-.04),(10.85,.16),(11.3,.1),(12.5,-.30),(13.1,-.34),(13.5,-.24))
    weight=np.full(421,.92)-.25*ease(12.7,13.1,t)
    tap=dict(side=-1,weight=gate(.22,.62,1.40,2.02,t),drift=.006*np.sin(t*13)*gate(.6,.8,1.3,1.5,t),**TEMPLE)
    tug=dict(side=1,weight=gate(.30,.70,1.15,1.80,t),drift=.007*np.sin(t*11+1)*gate(.6,.8,1.1,1.3,t),**TEMPLE)
    goals=[tap,tug]
    # Treading water: broad, unhurried figures of eight just under the surface.
    for s in(-1,1):
        q=t*4.3+(.5 if s<0 else 0);w=ease(11.25,12.1,t)
        reach=np.stack([.40+.11*np.cos(q),-.24+.05*np.sin(2*q),1.045+.035*np.sin(q)],1)
        push=np.sin(q)
        her.arm[s]=her.arm[s].copy()
        for i in np.flatnonzero(w>0):
            goals_i=dict(finger=[.72,-.62,.05+.10*push[i]],palm=[.30*push[i],-.22,-1.])
            her.water=getattr(her,'water',{});her.water[(s,i)]=(reach[i],goals_i)
        goals.append(dict(side=s,weight=w,frame='chest',wrist=None,track=her.water,curl=.08,elbow=[.55,.7,-.75]))
        kick=t*3.7+(0 if s>0 else pi);w=ease(11.1,11.9,t)
        tread=np.stack([s*(.150+.03*np.cos(kick)),-.02+.17*np.sin(kick),-.66+.06*np.cos(kick)],1)
        facing=np.array([yaw(a) for a in curve(t,(11.25,1.96),(12.6,2.262))])
        world=np.einsum('fab,fb->fa',facing,tread)
        her.foot[s]=mix(her.foot[s],np.c_[her.root[:,:2]+world[:,:2],her.foot[s][:,2]],w[:,None])
        her.fall[s]=mix(her.fall[s],world[:,2],w)
        point=np.array([f@pitch(.75) for f in facing])
        her.sole[s]=even(her.sole[s]*(1-w[:,None,None])+point*w[:,None,None])
        her.knee[s]=mix(her.knee[s],np.array([.25*s,-1,0]),w[:,None])
    fist=.72*gate(8.85,9.3,9.95,10.2,t)
    curl={s:np.maximum(.26-.22*gate(1.8,2.1,5.2,5.7,t)-.45*gate(10.1,10.35,10.9,11.2,t)+.05*np.sin(t*1.3+s),0)+fist for s in(-1,1)}
    for s in(-1,1):curl[s]=curl[s]-.25*gate(10.15,10.4,10.85,11.1,t)
    pins={s:[(0,)+stance(HOME,TAKE,s)] for s in(-1,1)}
    return settle(her,pins,look=(aim,down,weight),goals=goals,curl=curl,flight=flight,clear=.225*gate(6.3,6.9,9.0,9.5,t))

def player(a):
    """Where the player is on the walk, exactly as PierRenderer.swift moves the camera."""
    k=lambda x,y:ease(x,y,a)
    return np.stack([-.22-.30*k(0,1)+5.52*k(1,2),6.78+4.89*k(0,1)],-1)
def bearing(path):
    d=path-HOME
    return np.unwrap(np.arctan2(d[:,0],-d[:,1]))

def idle():
    """A long, unhurried wait that closes on itself. Heading 0, standing at the origin."""
    n,fold=432,27;t=np.arange(n+fold)/RATE
    her=clip('18_08',2.4+np.clip(t,0,6.8)).stand([0,0],0,.8)
    rest=clip('40_10',np.clip(t-5.9,0,5.8)).stand([0,0],0,.7);k=ease(5.9,7.1,t)
    her.over(rest,.45*k,k,right=ease(6.0,7.0,t),left=ease(5.7,6.9,t))
    rest=clip('18_08',12.95+np.clip(t-10.7,0,4.3)).stand([0,0],0,.8);k=ease(10.7,11.7,t)
    her.over(rest,k,k,right=ease(10.8,11.6,t),left=ease(10.6,11.5,t))
    # Once in every round she nudges the goggles back up her nose.
    nudge=clip('81_01',np.where(t<9.3,.85+np.clip(t-8.3,0,1.),4.05+np.clip(t-9.3,0,1.6))).stand([0,0],0,.6)
    her.over(nudge,.35*gate(8.3,8.8,9.6,10.4,t),0,right=gate(8.3,8.7,9.05,9.45,t),left=0,head=0)
    her=her.looped(n);t=t[:n]
    goals=[dict(side=1,weight=gate(1.6,2.5,7.2,8.1,t),**HIP),
           dict(side=-1,weight=gate(8.55,9.05,9.5,10.15,t),drift=.006*np.sin(t*12),**RIM)]
    # Mostly she watches the player. Once she looks out over the lake.
    aim=.62*gate(4.2,4.65,5.7,6.2,t)-.10*gate(11.4,11.9,12.9,13.4,t)
    down=-.02+.10*gate(8.6,8.95,9.6,10.1,t)-.03*gate(4.2,4.65,5.7,6.2,t)+.06*gate(11.4,11.9,12.9,13.4,t)
    curl={s:.27+.05*np.sin(2*pi*t/(n/RATE)*3+s) for s in(-1,1)}
    pins={s:[(0,)+stance([0,0],0,s)] for s in(-1,1)}
    return settle(her,pins,True,(aim,down,np.full(n,.92)),goals,curl,wrap=True)

def greet():
    """"They're prescription now." She taps the frame, chin up."""
    t=np.arange(99)/RATE
    her=clip('18_08',4.0+t).stand([0,0],0,.8)
    show=clip('81_01',np.where(t<1.45,.98+np.clip(t,0,1.45),4.2+np.clip(t-1.45,0,1.7))).stand([0,0],0,.6)
    her.over(show,.5*gate(0,.5,1.7,2.6,t),0,right=1-ease(.75,1.2,t),left=0,head=0)
    calm=clip('18_08',12.95+t).stand([0,0],0,.8);her.over(calm,0,0,right=ease(.75,1.2,t),left=0,head=0)
    tap=.010*np.sin((t-.62)*19)*gate(.62,.72,1.15,1.3,t)
    goals=[dict(side=-1,weight=gate(.16,.62,1.36,2.0,t),drift=tap,**RIM)]
    aim=.10*gate(.2,.6,1.3,1.8,t)-.06*gate(1.5,1.9,2.4,2.9,t)
    down=-.02-.09*gate(.25,.7,1.6,2.3,t)
    # A small nod on the last word.
    down=down+.07*gate(1.62,1.76,1.80,2.05,t)
    curl={s:np.full(99,.27) for s in(-1,1)}
    pins={s:[(0,)+stance([0,0],0,s)] for s in(-1,1)}
    return settle(her,pins,True,(aim,down,np.full(99,.92)),goals,curl)

def turning(first,last,begin,speed,a,b,walk):
    """She follows the player round: eyes, then shoulders, then two or three real steps."""
    t=np.arange(110)/RATE;end=begin+(b-a)/speed
    her=quiet(110,3.2).stand(HOME,first,.8)
    step=clip('69_18',np.clip(a+(t-begin)*speed,a,b))
    share=(step.face-step.face[0])/(step.face[-1]-step.face[0])
    shift=step.root[:,:2]-step.root[0,:2];shift=shift-share[:,None]*shift[-1]
    step.place(HOME+shift@turned(first-step.face[0])[:2,:2].T,first+share*(last-first))
    k=ease(begin-.25,begin+.15,t);her.over(step,k,k)
    calm=clip('18_08',12.95+np.clip(t,0,4.2)).stand(HOME,last,.8)
    k=ease(end-.15,end+.35,t);her.over(calm,k,k)
    for s in(-1,1):
        her.hold[s][:round((begin-.05)*RATE)]=True;her.hold[s][round((end+.05)*RATE):]=True
    eyes=bearing(player(walk+t/3.64));eyes=eyes+round((first-eyes[0])/(2*pi))*2*pi
    # The head leads the chest but the eyes never outrun what a neck can do.
    down=np.full(110,-.02)-.05*gate(.9,1.4,2.0,2.6,t)
    curl={s:np.full(110,.27) for s in(-1,1)}
    pins={s:[(0,)+stance(HOME,first,s),(109,)+stance(HOME,last,s)] for s in(-1,1)}
    return settle(her,pins,look=(smooth(eyes,3),down,np.full(110,.95)),curl=curl)
OUT=-.125;PAST=-2.826;BACK_=TAKE-2*pi
def follow():return turning(OUT,PAST,1.05,1.18,1.2,4.05,0)
def across():return turning(PAST,BACK_,.95,1.0,1.2,2.95,1)

def judge(name,m,record,wrap=False):
    """Numbers that expose awkward movement before anyone has to look at it."""
    r=m[:,:,:3,:3];rest=np.array([J[b] for b in BONES])
    p=np.einsum('fjab,jb->fja',r,rest)+m[:,:,:3,3]
    turnings=np.einsum('fjab,fjab->fj',r[1:],r[:-1]);angle=np.degrees(np.arccos(np.clip((turnings-1)/2,-1,1)))
    f,j=np.unravel_index(angle.argmax(),angle.shape)
    slip=0
    for s in(-1,1):
        ball=p[:,BONES.index('toes'+SIDE[s])]
        for a,b,_,_ in record['plants'][s]:
            if b-a>6:slip=max(slip,np.linalg.norm(np.diff(ball[a+2:b-2,:2],axis=0),axis=1).max()*RATE)
    print('%-7s %4d frames, fastest %s %.0f deg at %d, planted foot drifts %.3f m/s'%(name,len(m),BONES[j],angle[f,j],f,slip))
    for s in(-1,1):print('   feet'+SIDE[s],' '.join('%.2f-%.2f(%.2f,%.2f)'%(a/RATE,b/RATE,*h) for a,b,h,_ in record['plants'][s]))
    return p
def wring(m):
    for side in 'rl':
        for a,b,c in [('clavicle','upper','fore'),('upper','fore','hand'),('pelvis','thigh','calf'),('thigh','calf','foot')]:
            tag='' if a=='pelvis' else '_'+side
            r=np.einsum('fba,fbc->fac',m[:,BONES.index(a+tag),:3,:3],m[:,BONES.index(b+'_'+side),:3,:3])
            q=np.stack([r[:,2,1]-r[:,1,2],r[:,0,2]-r[:,2,0],r[:,1,0]-r[:,0,1]],1)
            w=np.sqrt(np.maximum(1e-9,1+np.trace(r,axis1=1,axis2=2)))
            k=np.degrees(2*np.arctan2(q@unit(J[c+'_'+side]-J[b+'_'+side])/(2*w),w/2));k=(k+180)%360-180
            if abs(k).max()>80:print('   wring',b+'_'+side,'%.0f..%.0f'%(k.min(),k.max()),'at',k.argmin(),k.argmax())

if __name__=='__main__':
    sections={};blocks=[];start=0
    for name,make,wrap in[('take',take,False),('idle',idle,True),('greet',greet,False),('follow',follow,False),('across',across,False)]:
        m,record=make();assert np.isfinite(m).all() and abs(np.linalg.det(m[:,:,:3,:3])-1).max()<1e-6
        judge(name,m,record);wring(m)
        tail=np.zeros((len(m),1,4,4));tail[:,0,:3,0]=hair(m,wrap)
        blocks.append(np.concatenate([m,tail],1));sections[name]=[start,len(m)];start+=len(m)
    np.concatenate(blocks).transpose(0,1,3,2).astype('<f4').tofile(folder/'Motion.bin')
    (folder/'Motion.json').write_text(json.dumps(dict(rate=RATE,sections=sections,rest=[[round(x,5) for x in J[b]] for b in BONES])))
