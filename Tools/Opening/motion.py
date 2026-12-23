"""Animate Elin on the original fourteen-second sound clock.

Reads the joint positions swimmer.py leaves in work/opening/Rig.json and writes 421
joint palettes. Runs in Blender's Python in about a second, so timing and poses can be
adjusted without rebuilding the mesh.

Feet are planted in world space and roll from heel to toe. Hands are given a wrist
position, a finger direction and a palm direction in the frame of her chest.
"""
from pathlib import Path
import json, math
from math import sin, cos, pi
import numpy as np
root=Path(__file__).resolve().parents[2]
out=root/'Sources/Kitchen/Stage/Pier/Motion.bin'
rig=json.loads((root/'work/opening/Rig.json').read_text())
J={k:np.array(v,float) for k,v in rig['joints'].items()}
BONES=rig['bones']
DECK=.441

def unit(v):return np.asarray(v,float)/max(1e-9,np.linalg.norm(v))
def ease(a,b,x):
    t=min(1.,max(0.,(x-a)/(b-a)))
    return t*t*(3-2*t)
def gate(a,b,c,d,x):return ease(a,b,x)*(1-ease(c,d,x))
def mix(a,b,x):return np.asarray(a,float)*(1-x)+np.asarray(b,float)*x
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
def limb(a,b,c,origin,end,pole,relaxed,socket):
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
    upper=halfway(socket@swing(b-a,socket.T@(joint-origin)),upper,1-relaxed)
    return Bone(a,origin,upper),Bone(b,joint,lower),tip
def track(t,points):
    for (a,x),(b,y) in zip(points,points[1:]):
        if t<=b:return mix(x,y,ease(a,b,t))
    return np.array(points[-1][1],float)

# Each foot: time it leaves, time it lands and the new plant. The first is where she waits.
PLANTS={-1:([.159,9.577],[(6.91,7.43,[-.192,9.015]),(7.93,8.43,[-.417,8.26]),(8.82,9.24,[-.04,8.66]),(9.5,9.91,[.672,9.169])]),
         1:([.161,9.783],[(7.41,7.96,[-.512,8.841]),(8.41,8.81,[-.644,8.435]),(9.1,9.59,[.264,9.27]),(9.76,10.13,[.742,9.588])])}
def foot(t,s):
    """Ground position, lift above the boards, and the roll of the foot (toe down is positive)."""
    here,steps=PLANTS[s]
    here=np.array(here,float)
    tilt=0.;lift=0.
    for off,on,there in steps:
        there=np.array(there,float)
        run=off>8.8
        push,brake=(.80,.02) if run else (.44,.22)
        if t<off:
            tilt+=push*ease(off-.17,off,t)
            break
        if t<on:
            q=(t-off)/(on-off)
            lift=sin(pi*q)**1.2*(.235 if run else .062)
            tilt=push*(1-ease(0,.62,q))-brake*ease(.55,1,q)+(.42*sin(pi*q)if run else 0)
            here=mix(here,there,ease(0,1,q))
            break
        tilt=-brake*(1-ease(on,on+.13,t))
        here=there
    return here,lift,tilt

def wave(t,f,phase=0):return sin(t*f+phase)+.42*sin(t*f*1.63+1.3+phase)
def pose(t):
    swim=ease(11.25,12.6,t)
    air=gate(10.14,10.44,10.74,11.15,t)
    run=gate(8.66,9.12,10.0,10.2,t)
    walk=gate(6.73,7.2,8.4,8.85,t)
    fiddle=gate(.17,.9,2.95,3.6,t)
    squat=gate(9.86,10.07,10.1,10.23,t)
    idle=1-max(ease(6.5,7.2,t),swim)
    explain=gate(3.45,4.05,4.85,5.5,t)
    laugh=gate(12.7,13.0,14.4,15.,t)
    settle=wave(t,1.05)

    # Travel. The path, launch point and flight are the ones the camera was framed for.
    face=1.96+.03*wave(t,1.1)*idle+.423*gate(6.08,7.25,9.87,10.28,t)+.303*swim
    xy=track(t,[(6.85,[.14,9.65]),(7.47,[-.112,9.4]),(8.08,[-.33,9.0]),(8.73,[-.555,8.37]),(9.0,[-.424,8.58])])
    if t>9:xy=mix(xy,[.88,9.5],min(1,(t-9)/1.22))
    dt=max(0,t-10.22)
    if dt>0:xy=np.array([.88,9.5])+np.array([1.37,-.128])*min(dt,1.05)+np.array([.095,.22])*swim
    z=DECK-.017-.021*walk-.050*run+.026*run*cos((t-9.16)*18.3)-.150*squat+dt*2.94-4.9*dt*dt
    if dt>1.01:z=-1.62-.135*gate(11.23,11.7,12.3,12.84,t)+.352*ease(12.81,13.38,t)+.028*swim*sin((t-13.17)*5.2)
    heading=yaw(face)

    # Weight rests on her right leg while she waits. The hips lead and the ribs answer.
    sway=.006*settle*idle
    stride=walk*sin(6.4*(t-7.3))+run*cos(9.5*(t-9.34))
    base=np.r_[xy,z]
    lean=.012+.05*walk+.27*run+.40*squat+.13*swim-.10*air
    hips=heading@yaw(.13*idle+.10*stride)@roll(.052*idle+.02*stride)@pitch(.4*lean-.02)
    pelvis=Bone(J['pelvis'],base+heading@(J['pelvis']+[-.026*idle+sway,.0,0]),hips)
    breath=sin(t*2.3)
    ribs=heading@yaw(.03*idle-.17*stride)@roll(-.045*idle-.01*stride-.05*explain)@pitch(lean+.012*breath+.035*fiddle)
    spine=Bone(J['spine'],pelvis(J['spine']),halfway(hips,ribs,.5))
    chest=Bone(J['chest'],spine(J['chest']),ribs)
    look=heading@yaw(.03*wave(t,.83,2.)*idle-.17*walk-.115*run-.10*fiddle-.30*explain*gate(4.05,4.3,4.6,4.95,t))
    look=look@roll(.055*idle+.05*sin(t*1.7)*idle+.05*laugh*sin(t*3.1))
    look=look@pitch(.012+.16*fiddle+.02*sin(t*3.7)*idle-.06*air-.40*swim-.09*laugh*sin((t-12.9)*3.3)+.06*run)
    neck=Bone(J['neck'],chest(J['neck']),halfway(ribs,look,.42))
    head=Bone(J['head'],neck(J['head']),look)

    bones={'pelvis':pelvis,'spine':spine,'chest':chest,'neck':neck,'head':head}
    for s in (-1,1):
        side='_l' if s>0 else '_r'
        N=lambda name:J[name+side]
        out_=np.array([s,1.,1.])
        # Arms hang with loose elbows and thumbs forward.
        arc=-s*stride
        wrist=np.array([.252,-.040-.13*walk*arc+.004*breath,.853+.018*abs(arc)*walk])
        aim=lambda point,palm:basis(np.asarray(point)*out_,np.asarray(palm)*out_)
        grip=aim([.03,-.20-.25*walk*arc,-1.],[-1.,.18,-.05])
        elbow=np.array([.42,1.,-.1])
        curl,reach,firm=.10,0.,1.
        def blend(k,w,p,q,e,c,r=0.):
            nonlocal wrist,grip,elbow,curl,reach,firm
            firm=min(firm,1-3.6*k*(1-k))
            wrist=mix(wrist,w,k);grip=halfway(grip,aim(p,q),k)
            # Swing the elbow outwards on the way, so it never passes through the arm's own line.
            elbow=mix(elbow,e,k)+4*k*(1-k)*np.array([1.5,.35,0])
            curl=curl+(c-curl)*k;reach=reach+(r-reach)*k
        if s>0:
            # Her left hand rests on her hip, except when it helps with the strap.
            rest=(1-gate(.35,1.0,2.9,3.7,t))*(1-ease(5.9,6.7,t))
            blend(rest,[.212,.022,.962],[-.42,-.82,-.42],[-.88,.34,-.22],[1.,.55,-.05],.30)
            blend(gate(1.62,2.2,2.75,3.4,t),[.262,-.262,1.205+.012*sin(t*9)],[.02,-.22,1.],[-.18,-1.,-.24],[.75,.35,-1.],-.10)
        else:
            blend(explain,[.395,-.085,1.075+.02*sin(t*5)],[.86,-.34,.12],[.12,-.52,.85],[.25,.75,-1.],.02)
        # A pinch at the temple. The strap slips, she works it back.
        pull=fiddle if s<0 else gate(.55,1.2,1.45,2.05,t)
        tug=.006*sin(15*t)*gate(.9,1.2,2.6,2.9,t)
        blend(pull,[.158+tug,-.098,1.418+.5*tug],[-.52,.34,.78],[-.80,-.26,-.44],[.72,-.10,-1.],.62,.10)
        # Running: bent elbows driving from hip to ribs.
        ahead=.5+.5*arc
        blend(run,mix([.225,.115,1.005],[.135,-.262,1.135],ahead),mix([.05,-.75,-.62],[-.22,-.66,.70],ahead),
              [-1.,.0,-.12],[.45,1.,-.45],.75)
        blend(squat,[.262,.235,1.055],[.12,.45,-1.],[-1.,-.12,0],[.30,.62,.65],.05,.15)
        flutter=.03*sin(t*17+s)
        blend(air,[.435+.03*s,-.125,1.600+.055*s+flutter],[.50,-.16,.86],[-.10,-1.,-.28],[.35,.35,-1.],-.30,1.)
        scull=t*4.4+(0 if s>0 else .7)
        blend(swim,[.375+.085*cos(scull),-.300+.05*sin(scull*.5),1.050+.045*sin(scull)],[.72,-.62,.05+.18*sin(scull)],
              [.10*cos(scull),-.25,-1.],[.45,.75,-.8],-.05,.10)
        raise_=.10*pull+.50*air*(1+.12*s)+.10*explain*(s<0)-.05*rest_if(s,t)+.035*laugh*max(0,sin((t-12.9)*21))
        collar=Bone(N('clavicle'),chest(N('clavicle')),ribs@roll(-s*raise_)@yaw(-s*.16*(run*arc+.35*pull)))
        frame=ribs
        target=chest(J['chest'])+frame@(wrist*out_-J['chest'])
        upper,fore,tip=limb(N('upper'),N('fore'),N('hand'),collar(N('upper')),target,frame@(elbow*out_),.45,collar.r)
        hand_r=frame@grip@basis(J['ahead'+side],J['palm'+side]).T
        # A travelling hand trails the forearm and only takes up its pose on arrival.
        hand_r=halfway(fore.r,hand_r,firm)
        # Never bend a wrist beyond a comfortable range.
        hinge=swing(J['ahead'+side],N('hand')-N('fore'))
        axis=unit(fore.r@(N('hand')-N('fore')))
        flex=math.acos(min(1.,max(-1.,np.dot(axis,hand_r@unit(J['ahead'+side])))))
        if flex>1.05:hand_r=swing(hand_r@J['ahead'+side],mix(axis,hand_r@unit(J['ahead'+side]),1.05/flex))@hand_r
        hand=Bone(N('hand'),tip,hand_r)
        relative=hand_r@fore.r.T
        q=np.array([relative[2,1]-relative[1,2],relative[0,2]-relative[2,0],relative[1,0]-relative[0,1]])
        spin=2*math.atan2(np.dot(q,axis)/2,1+np.trace(relative)-1+1e-6) if np.trace(relative)>-.99 else 0
        twist=Bone(N('fore'),fore(N('fore')),about(axis,max(-1.3,min(1.3,spin))*.62)@fore.r)
        across=J['across'+side]
        fingers=Bone(N('fingers'),hand(N('fingers')),hand_r@about(across,curl*.9))
        tips=Bone(N('tips'),fingers(N('tips')),fingers.r@about(across,curl*1.25))

        plant,lift,tilt=foot(t,s)
        flat=heading@yaw(s*(.10+.16*idle*(s>0)))
        # Rotate about the ball of the foot so the toes stay on the boards.
        ankle,ball=N('foot'),N('toes')
        pivot=ball*[1,1,0] if tilt>0 else ankle*[1,1,0]+[0,.035,0]
        sole=flat@pitch(tilt)
        stand=np.r_[plant,DECK+lift]+flat@(pivot-ankle*[1,1,0])+sole@(ankle-pivot)
        off=ease(9.99,10.24,t) if s<0 else ease(10.17,10.33,t)
        # In the air: right knee forward, left leg trailing. In the water: slow scissors.
        kick=t*4.1+(0 if s>0 else pi)
        fly=np.array([.118,-.115,.435]) if s<0 else np.array([.150,.355,.285])
        tread=np.array([.155,-.03+.15*sin(kick),.16+.05*cos(kick)])
        # Legs straighten in time to meet the surface feet first.
        tuck=air*(1-ease(10.60,10.90,t))
        loose=mix(mix([.105,.05,.072],fly,tuck),tread,swim)*out_
        place=mix(stand,base+heading@loose,off)
        knee=heading@np.array([s*(.10+.10*air),-1.,0])
        thigh,calf,end=limb(N('thigh'),N('calf'),N('foot'),pelvis(N('thigh')),place,knee,.35,pelvis.r)
        shin=swing(N('foot')-N('calf'),end-calf(N('calf')))
        drop=halfway(flat@pitch(.05),shin@pitch(.95 if s>0 else .62),.85)
        sole=halfway(sole,drop,off)
        footbone=Bone(ankle,end,sole)
        toe_r=flat if tilt>0 and off<.01 else halfway(flat if tilt>0 else sole,sole@pitch(.18*air),off)
        toes=Bone(ball,footbone(ball),toe_r)
        for name,b in dict(clavicle=collar,upper=upper,fore=fore,twist=twist,hand=hand,fingers=fingers,tips=tips,
                           thigh=thigh,calf=calf,foot=footbone,toes=toes).items():bones[name+side]=b
    return np.array([bones[b].matrix() for b in BONES])
def rest_if(s,t):return (1-ease(5.9,6.7,t)) if s>0 else 0.

motion=np.stack([pose(i/30) for i in range(421)])
assert np.isfinite(motion).all()
rotation=motion[:,:,:3,:3]
assert abs(np.linalg.det(rotation)-1).max()<1e-6
# Catch pops: no joint should turn more than about 40 degrees between two frames.
turned=np.einsum('fjab,fjab->fj',rotation[1:],rotation[:-1])
angle=np.arccos(np.clip((turned-1)/2,-1,1))
worst=np.unravel_index(angle.argmax(),angle.shape)
for f,j in np.argwhere(angle>math.radians(38)):print('  quick',BONES[j],f,round(math.degrees(angle[f,j])))
# Wringing between neighbouring joints about the limb itself. Beyond 100 degrees cloth collapses.
def wring(parent,child,axis):
    r=np.einsum('fba,fbc->fac',rotation[:,BONES.index(parent)],rotation[:,BONES.index(child)])
    q=np.stack([r[:,2,1]-r[:,1,2],r[:,0,2]-r[:,2,0],r[:,1,0]-r[:,0,1]],1)
    w=np.sqrt(np.maximum(1e-9,1+np.trace(r,axis1=1,axis2=2)))
    return np.degrees(2*np.arctan2(q@unit(axis)/(2*w),w/2))
for side in 'rl':
    for a,b,c in [('clavicle','upper','fore'),('upper','fore','hand'),('pelvis','thigh','calf'),('thigh','calf','foot')]:
        tag='' if a=='pelvis' else '_'+side
        k=wring(a+tag,b+'_'+side,J[c+'_'+side]-J[b+'_'+side])
        k=(k+180)%360-180
        print('  wring',b+'_'+side,'%.0f..%.0f'%(k.min(),k.max()),'at',k.argmin(),k.argmax())
print('MOTION',motion.shape,'fastest joint',BONES[worst[1]],'frame',worst[0],round(math.degrees(angle.max()),1),'deg')
motion.transpose(0,1,3,2).astype('<f4').tofile(out)
