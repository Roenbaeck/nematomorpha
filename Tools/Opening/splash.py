"""Simulate the lake around Elin as she lands in it and comes back up.

Blender's liquid solver moves real water around solid shapes that follow the finished
performance in Motion.bin, with the pier standing beside her. Run ripples.py afterwards.
It turns the cached simulation in work/opening/splash into the Splash.bin the game plays.

    Blender -b --factory-startup --python-exit-code 1 -P splash.py -- [cells across]
"""
from pathlib import Path
import json, math, shutil, sys, time
import bpy
import numpy as np
from mathutils import Matrix
root=Path(__file__).resolve().parents[2]
stage=root/'Sources/Kitchen/Stage/Pier'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
CELLS=int(args[0]) if args else 120
cache=root/'work/opening/splash'
# The tank: 3.6 m square around the landing, 1.7 m deep, with room for the crown above.
START,END,FPS=10.80,14.0,60
SIDE=3.6;LOW=np.array([.35,7.65,-1.70]);HIGH=np.array([.35+SIDE,7.65+SIDE,1.10])
FRAMES=round((END-START)*FPS)+1

info=json.loads((stage/'Motion.json').read_text());rig=json.loads((root/'work/opening/Rig.json').read_text())
BONES=rig['bones'];J=dict(zip(BONES,np.array(info['rest'])))
first,count=info['sections']['take']
pose=np.fromfile(stage/'Motion.bin','<f4').reshape(-1,28,4,4).transpose(0,1,3,2)[first:first+count,:27]

for o in list(bpy.data.objects):bpy.data.objects.remove(o)
scene=bpy.context.scene;scene.render.fps=FPS;scene.frame_start=1;scene.frame_end=FRAMES
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'

def solid(name,verts,faces):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata([tuple(v) for v in verts],[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);scene.collection.objects.link(o);return o
def ball(name,centre,size,a=None,b=None,rings=14,steps=20):
    """An ellipsoid, or a capsule from a to b when both are given. In her rest pose."""
    verts=[];faces=[]
    if a is not None:
        a,b=np.asarray(a,float),np.asarray(b,float);w=(b-a)/np.linalg.norm(b-a)
        u=np.cross(w,[0,0,1.] if abs(w[2])<.9 else [0,1.,0]);u/=np.linalg.norm(u);v=np.cross(w,u)
    for i in range(rings+1):
        q=math.pi*(i/rings-.5)
        for k in range(steps):
            p=2*math.pi*k/steps
            if a is None:verts.append(np.asarray(centre)+np.asarray(size)*[math.cos(q)*math.cos(p),math.cos(q)*math.sin(p),math.sin(q)])
            else:verts.append((b if q>0 else a)+size*(math.cos(q)*(math.cos(p)*u+math.sin(p)*v)+math.sin(q)*w))
    for i in range(rings):
        for k in range(steps):
            m=(k+1)%steps;faces.append((i*steps+k,i*steps+m,(i+1)*steps+m,(i+1)*steps+k))
    faces.append(tuple(range(steps))[::-1]);faces.append(tuple(rings*steps+k for k in range(steps)))
    return solid(name,verts,faces)
def box(name,low,high):
    x,y,z=zip(low,high)
    return solid(name,[(x[i&1],y[i>>1&1],z[i>>2]) for i in range(8)],[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)])

# About 63 litres of her.
body=[(ball('hips',J['pelvis']+[0,.01,-.01],(.172,.125,.150)),'pelvis'),
      (ball('waist',(J['spine']+J['chest'])/2+[0,0,.01],(.140,.105,.150)),'spine'),
      (ball('ribs',(J['chest']+J['neck'])/2+[0,.005,-.01],(.165,.118,.190)),'chest'),
      (ball('throat',None,.056,J['neck'],J['head']),'neck'),
      (ball('skull',J['head']+[0,-.010,.085],(.082,.102,.125)),'head')]
for s in('_l','_r'):
    body+=[(ball('thigh'+s,None,.080,J['thigh'+s],J['calf'+s]),'thigh'+s),
           (ball('calf'+s,None,.052,J['calf'+s],J['foot'+s]),'calf'+s),
           (ball('foot'+s,None,.040,J['foot'+s]+[0,.03,-.03],J['toes'+s]+[0,-.03,0]),'foot'+s),
           (ball('upper'+s,None,.046,J['upper'+s],J['fore'+s]),'upper'+s),
           (ball('fore'+s,None,.038,J['fore'+s],J['hand'+s]),'fore'+s),
           (ball('hand'+s,None,.034,J['hand'+s],J['tips'+s]),'hand'+s)]
def at(j,t):
    """Her bone between two recorded frames."""
    f=t*info['rate'];i=min(int(f),count-1);k=f-i;a=Matrix(pose[i,j].tolist());b=Matrix(pose[min(i+1,count-1),j].tolist())
    rest=J[BONES[j]];pa=a@Matrix.Translation(rest);pb=b@Matrix.Translation(rest)
    m=pa.to_quaternion().slerp(pb.to_quaternion(),k).to_matrix().to_4x4();m.translation=pa.translation.lerp(pb.translation,k)
    return m@Matrix.Translation(-rest)
for o,bone in body:
    o.rotation_mode='QUATERNION';j=BONES.index(bone);last=None
    for f in range(FRAMES):
        m=at(j,START+f/FPS);q=m.to_quaternion()
        if last and last.dot(q)<0:q.negate()
        o.location=m.translation;o.rotation_quaternion=q;last=q
        o.keyframe_insert('location',frame=f+1);o.keyframe_insert('rotation_quaternion',frame=f+1)
pier=[box('deck',(-.985,LOW[1]-1,.350),(.985,HIGH[1]+1,.440)),box('beam',(.744,LOW[1]-1,.125),(.904,HIGH[1]+1,.355)),
      box('across',(.986,10.685,.350),(HIGH[0]+1,12.65,.440)),box('crossbeam',(.986,10.766,.125),(HIGH[0]+1,10.926,.355))]
for k in range(1,70,10):
    y=-1+k*.198
    if LOW[1]-.2<y<HIGH[1]+.2:pier.append(ball('post',None,.097,(.824,y,-.74),(.824,y,.34)))
for k in range(1,25,10):
    x=.986+k*.198
    if x<HIGH[0]+.2:pier.append(ball('post',None,.097,(x,10.846,-.74),(x,10.846,.34)))

tank=box('tank',LOW,HIGH);water=box('water',LOW-[.2,.2,.2],(HIGH[0]+.2,HIGH[1]+.2,0.))
def fluid(o,kind):
    m=o.modifiers.new('fluid','FLUID');m.fluid_type=kind;return m
for o,_ in body:
    e=fluid(o,'EFFECTOR').effector_settings;e.effector_type='COLLISION';e.subframes=3
for o in pier:fluid(o,'EFFECTOR').effector_settings.effector_type='COLLISION'
f=fluid(water,'FLOW').flow_settings;f.flow_type='LIQUID';f.flow_behavior='GEOMETRY'
d=fluid(tank,'DOMAIN').domain_settings
d.domain_type='LIQUID';d.resolution_max=CELLS;d.use_mesh=False
d.flip_ratio=.97;d.particle_randomness=.12;d.particle_band_width=5;d.sys_particle_maximum=0
d.cfl_condition=2.;d.timesteps_max=12;d.use_collision_border_top=False
d.cache_type='ALL';d.cache_resumable=True;d.cache_data_format='UNI';d.cache_particle_format='UNI'
folder=cache/str(CELLS)
if folder.exists():shutil.rmtree(folder)
folder.mkdir(parents=True);d.cache_directory=str(folder);d.cache_frame_start=1;d.cache_frame_end=FRAMES
bpy.context.view_layer.objects.active=tank
(folder/'tank.json').write_text(json.dumps(dict(start=START,fps=FPS,frames=FRAMES,low=LOW.tolist(),high=HIGH.tolist(),cell=SIDE/CELLS)))
clock=time.time();bpy.ops.fluid.bake_all();print('simulated %d frames at %.1f cm in %.0f s'%(FRAMES,100*SIDE/CELLS,time.time()-clock))
