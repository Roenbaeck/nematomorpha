"""Build everybody around Elin in scenes 2 and 3 from CC0 bodies, garments and hair.

Everyone is the same smooth body with other proportions, on Elin's 27 joints. Each
person gets a body, clothes, eyes and hair, and the joints their movements are fitted
to. Some have extra parts, which are only worn at times. Elin has nothing else here: her
own body comes from Tools/Opening/swimmer.py. Tools/Shallows/README.md and
Tools/Evening/README.md say who they are, the first also how the files are laid out.

    blender -b --factory-startup -P Tools/Cast/cast.py [-- --rigs | maj johan.tee ... --acts folder --to folder]

A name builds that person anew, a name with a part only that extra part. The rest stays in
the file as it is, byte for byte. The pictures of scene 2 depend on that: name only
those who are new.

Some parts are made on a pose of the act they are worn in: throw (elin.sit), pocket
(elin.road), cuffs (elin.warm) and openblanket (sara.hold). The two blankets of scene 3 also
make room for the other poses they are worn in: all of elin.up, elin.beside and elin.wait and the
beginning of elin.pull, and sara.watch, sara.thank, sara.names and sara.leave. Build them again
when one of those acts changes. An act that does not exist yet is left out. --acts folder reads
the acts from somewhere else than the folder of the game.
"""
from pathlib import Path
import bpy, bmesh, json, math, sys
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import numpy as np
root=Path(__file__).resolve().parents[2]
work=root/'work/cast'
out=root/'Sources/Kitchen/Stage/Pier'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
acts_from=Path(args[args.index('--acts')+1]) if '--acts' in args else out

SIDE=['clavicle','upper','fore','twist','hand','fingers','tips','thigh','calf','foot','toes']
BONES=['pelvis','spine','chest','neck','head']+[b+'_'+s for s in 'rl' for b in SIDE]
B={name:i for i,name in enumerate(BONES)}

# Shape keys per person. age_old is a person of ninety, and it is mild: the older ones get
# more of it than their years. The keys know no stomachs, so belly pushes one out, in metres.
PEOPLE={
 'tomas':dict(height=1.79,belly=.018,shape=dict(gender_male=1,age_old=.72,weight_max=.25,muscle_min=.25,
     face_nose_length_incr=.35,face_nose_width_incr=.2,face_jaw_width_incr=.12,face_cheekbones_incr=.25,face_lips_decr=.5,face_ear_size_incr=.35,face_eye_size_decr=.25)),
 'sara':dict(height=1.68,shape=dict(gender_female=1,age_old=.15,weight_max=.12,muscle_max=.10,breast_cup_min=.25,
     face_nose_length_incr=.2,face_jaw_width_incr=.15,face_chin_incr=.1,face_lips_incr=.1,face_cheekbones_incr=.35,face_mouth_width_incr=.25)),
 'johan':dict(height=1.84,belly=.012,shape=dict(gender_male=1,age_old=.22,weight_max=.60,muscle_max=.70,proportions_ideal=.2,
     face_jaw_width_incr=.35,face_chin_incr=.25,face_nose_width_incr=.25,face_nose_height_incr=.3,face_eye_spacing_incr=.15,face_eye_size_decr=.15)),
 'anders':dict(height=1.76,belly=.05,shape=dict(gender_male=1,age_old=.80,weight_max=1.,muscle_min=.42,
     face_jaw_width_incr=.55,face_nose_width_incr=.6,face_ear_size_incr=.4,face_chin_decr=.2,face_lips_decr=.25)),
 'nour':dict(height=1.72,shape=dict(gender_male=.62,gender_female=.38,weight_min=.45,muscle_min=.25,breast_cup_min=1,
     face_nose_length_incr=.3,face_nose_height_incr=.35,face_eye_size_incr=.4,face_lips_incr=.35,face_jaw_width_decr=.2,face_chin_incr=.15)),
 'medic':dict(height=1.78,shape=dict(gender_male=1,age_old=.18,weight_max=.10,muscle_max=.22,
     face_jaw_width_incr=.2,face_nose_length_decr=.2,face_cheekbones_incr=.3)),
 'vera':dict(height=1.66,belly=.012,shape=dict(gender_female=1,age_old=.32,weight_max=.75,muscle_min=.25,breast_cup_max=.10,
     face_nose_width_incr=.25,face_jaw_width_incr=.3,face_eye_spacing_decr=.2,face_lips_decr=.3)),
 # Scene 3, Tools/Evening/README.md
 'maj':dict(height=1.62,belly=.045,shape=dict(gender_female=1,age_old=.85,weight_max=.95,muscle_min=.35,breast_cup_max=.25,
     face_nose_width_incr=.35,face_nose_length_incr=.2,face_jaw_width_incr=.35,face_cheekbones_incr=.2,face_lips_decr=.35,face_ear_size_incr=.2)),
 'police':dict(height=1.83,belly=.012,shape=dict(gender_male=1,age_old=.40,weight_max=.30,muscle_max=.40,
     face_jaw_width_incr=.25,face_chin_incr=.3,face_nose_length_incr=.25,face_nose_height_incr=.2,face_eye_spacing_decr=.1,face_lips_decr=.2)),
 'rescue':dict(height=1.80,shape=dict(gender_male=1,age_old=.15,weight_max=.15,muscle_max=.35,face_jaw_width_incr=.15)),
}

def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-9)
def smooth(a,b,x):
    k=np.clip((x-a)/(b-a),0,1)
    return k*k*(3-2*k)
def turn(axis,a):
    x,y,z=unit(np.asarray(axis,float))
    c,s=math.cos(a),math.sin(a)
    k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+s*k+(1-c)*(k@k)

class Asset:
    """One mesh of a glTF file: positions for every shape, weights, texture places."""
    def __init__(self,o):
        m=o.data
        def get(data,field,width,kind):
            a=np.empty(width*len(data),kind);data.foreach_get(field,a)
            return a.reshape(-1,width)
        self.keys={k.name:get(k.data,'co',3,'f').astype(float) for k in m.shape_keys.key_blocks}
        self.base=self.keys.pop('Basis')
        self.keys={k:v-self.base for k,v in self.keys.items()}
        m.calc_loop_triangles()
        self.tris=get(m.loop_triangles,'vertices',3,'i').astype(int)
        self.material=get(m.loop_triangles,'material_index',1,'i')[:,0]
        self.uv=np.zeros((len(self.base),2))
        self.uv[get(m.loops,'vertex_index',1,'i')[:,0]]=get(m.uv_layers.active.data,'uv',2,'f')
        self.uv[:,1]=1-self.uv[:,1]
        self.group={g.name:g.index for g in o.vertex_groups}
        self.raw=np.zeros((len(self.base),len(self.group)))
        for i,v in enumerate(m.vertices):
            for g in v.groups:self.raw[i,g.group]=g.weight
    def weight(self,name):return self.raw[:,self.group[name]]
    def shaped(self,shape):
        p=self.base.copy()
        for name,d in self.keys.items():
            if name.startswith('corr_'):
                a,b=name[5:].split('__');w=shape.get(a,0)*shape.get(b,0)
            else:w=shape.get(name,0)
            if w:p+=w*d
        return p
def load(path):
    """Read a glTF file once. Its meshes stay out of the scene afterwards."""
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new=[o for o in bpy.data.objects if o not in before]
    found={o.name.split('.')[0]:Asset(o) for o in new if o.type=='MESH' and o.data.shape_keys}
    for o in new:bpy.data.objects.remove(o)
    return found
bpy.ops.wm.read_factory_settings(use_empty=True)
human=load(root/'work/base_body.glb')
body=human['Body']

# Where the joints sit in Elin's body before it is posed, from swimmer.py. Everyone
# else's joints are carried along by the skin around them.
ELIN={'gender_female':1.,'face_jaw_width_decr':.12,'face_chin_incr':.12,'face_nose_width_decr':.16,
      'face_eye_tilt_incr':.12,'face_lips_incr':.28,'face_cheekbones_incr':.32,'face_mouth_width_incr':.09,
      'muscle_min':.34,'weight_min':.27,'breast_cup_min':.75}
LANDMARKS={'pelvis':([0,0,.824],.10),'spine':([0,.018,.93],.09),'chest':([0,.008,1.052],.09),'neck':([0,-.008,1.352],.05),'head':([0,-.036,1.432],.06)}
for s,sign in (('r',-1),('l',1)):
    for name,at,near in (('clavicle',[.022,-.021,1.290],.06),('upper',[.160,-.018,1.271],.05),('fore',[.315,-.018,1.09],.035),
                         ('hand',[.427,-.155,.963],.025),('thigh',[.094,-.005,.823],.07),('calf',[.135,-.037,.447],.045),('foot',[.171,-.022,.066],.035)):
        LANDMARKS[name+'_'+s]=([sign*at[0],at[1],at[2]],near)
elin=body.shaped(ELIN)
ELIN_HAND=np.linalg.norm([.0274,.0618,.0463])
def carried(p):
    """Move each landmark with the affine map that takes the skin near it from Elin to p."""
    joints={}
    for name,(at,near) in LANDMARKS.items():
        at=np.array(at,float)
        own=np.ones(len(p))
        if name[-2:] in ('_r','_l'):own=(elin[:,0]*at[0]>0)*1.
        w=own*np.exp(-((elin-at)**2).sum(1)/(2*near*near))
        # A joint in the middle of the limb must not lean on whichever wall is nearer.
        k=np.flatnonzero(w>1e-3*w.max());w=w[k]
        x=elin[k]-at
        a=np.column_stack([x,np.ones(len(k))])
        c=(a*w[:,None]).T@a+np.diag([1e-7*w.sum()]*3+[0])
        d=np.linalg.solve(c,(a*w[:,None]).T@(p[k]-elin[k]))
        joints[name]=at+d[3]
        if name[-2:] not in ('_r','_l'):joints[name][0]=0
    return joints

def rigged(shape,height,belly=0):
    """The posed body, its joints, and the function that puts any fitted mesh on it."""
    def stomach(p):
        x,y,z=p.T
        middle=1.03
        bulge=np.exp(-((z-middle)/np.where(z<middle,.10,.15))**2)*np.exp(-(x/.135)**4)*smooth(.03,-.07,y)
        q=p.copy();q[:,1]-=belly*bulge
        q[:,0]+=np.sign(x)*belly*.35*np.exp(-((z-middle)/.11)**2)*smooth(.05,.12,abs(x))*(1-smooth(.19,.22,abs(x)))
        return q
    p=stomach(body.shaped(shape))
    scale=height/np.ptp(p[:,2])
    floor=p[:,2].min()
    joints=carried(p)
    def between(a,b):
        w=body.weight(a)*body.weight(b)
        return (p*w[:,None]).sum(0)/w.sum()
    bends=[]
    # Relax the hands. Each knuckle bends in a chain, and the fingers close up a little.
    for s in 'rl':
        joints['twist_'+s]=joints['fore_'+s].copy()
        joints['toes_'+s]=between('foot_'+s,'ball_'+s)
        wrist=joints['hand_'+s]
        knuckles={f:[between('hand_'+s,f+'_01_'+s)]+[between(f'{f}_0{i}_{s}',f'{f}_0{i+1}_{s}') for i in (1,2)]
                  for f in ('index','middle','ring','pinky')}
        ahead=unit(knuckles['middle'][1]-wrist)
        across=unit(knuckles['pinky'][0]-knuckles['index'][0])
        palm=unit(np.cross(ahead,across))
        w=body.weight('thumb_03_'+s)
        if np.dot(palm,(p*w[:,None]).sum(0)/w.sum()-wrist)<0:palm=-palm
        across=unit(np.cross(palm,ahead))
        bend=np.sign(np.dot(turn(across,.1)@ahead,palm))
        for f,close,amounts in [('index',.5,(.16,.30,.19)),('middle',0,(.24,.37,.23)),
                                ('ring',.5,(.31,.42,.27)),('pinky',.55,(.37,.45,.30))]:
            flat=knuckles[f][2]-knuckles[f][0];flat=flat-palm*np.dot(flat,palm)
            reference=knuckles['middle'][2]-knuckles['middle'][0]
            reference=reference-palm*np.dot(reference,palm)
            spread=math.atan2(np.dot(np.cross(flat,reference),palm),np.dot(flat,reference))*close
            m=np.eye(4)
            for i,(center,a) in enumerate(zip(knuckles[f],amounts)):
                r=turn(across,bend*a)
                if i==0:r=turn(palm,spread)@r
                step=np.eye(4);step[:3,:3]=r;step[:3,3]=center-r@center
                m=m@step
                bends.append((f'{f}_0{i+1}_{s}',m))
        joints['fingers_'+s]=np.mean([k[0] for k in knuckles.values()],axis=0)
        joints['tips_'+s]=np.mean([k[1] for k in knuckles.values()],axis=0)
        joints['ahead_'+s]=ahead;joints['palm_'+s]=palm;joints['across_'+s]=across*bend
    def place(asset,change=None):
        q=stomach(asset.shaped(shape if change is None else {**shape,**change}))
        moved=q.copy()
        for name,m in bends:
            w=asset.weight(name)[:,None]
            if w.any():moved+=w*(q@m[:3,:3].T+m[:3,3]-q)
        return (moved-[0,0,floor])*scale
    for name in BONES:joints[name]=(joints[name]-[0,0,floor])*scale
    return joints,place

rigs={name:rigged(person['shape'],person['height'],person.get('belly',0)) for name,person in PEOPLE.items()}
(work/'rigs.json').write_text(json.dumps({name:dict(bones=BONES,joints={k:np.round(v,5).tolist() for k,v in joints.items()},height=PEOPLE[name]['height'])
    for name,(joints,_) in rigs.items()},indent=1))
print('RIGS',list(rigs))
if '--rigs' in args:sys.exit()

SKIN,CLOTH,HAIR,EYE=16,17,18,19
WEAVE,CHECK,DENIM,VISIBLE,LEATHER,SWIM,WOOL,STRIPES,RIB=range(9)
scene=bpy.context.scene
wardrobe={k:next(iter(load(work/f'clothing_{k}.glb').values())) for k in ('shirt','jeans','shoes','tshirt','shorts','jacket')}
styles={k:next(iter(load(work/f'hair_{k}.glb').values())) for k in ('short02','short04','bob02')}

def condense(asset,q,joints):
    """The source skeleton's weights on Elin's 27 joints. The lower half of each forearm
    goes to a twist joint, which takes up part of the wrist's roll."""
    rig=np.zeros((len(q),len(BONES)))
    for name,i in asset.group.items():
        w=asset.raw[:,i];s=name[-1];stem=name[:-2]
        if name in ('Root','pelvis'):rig[:,0]+=w
        elif name in ('spine_01','spine_02'):rig[:,1]+=w
        elif name=='spine_03':rig[:,2]+=w
        elif name=='neck_01':rig[:,3]+=w
        elif name=='head':rig[:,4]+=w
        elif stem=='lowerarm':
            a,b=joints['fore_'+s],joints['hand_'+s]
            t=smooth(.12,.94,((q-a)@(b-a))/np.dot(b-a,b-a))
            rig[:,B['fore_'+s]]+=w*(1-t);rig[:,B['twist_'+s]]+=w*t
        else:
            target={'clavicle':'clavicle','upperarm':'upper','hand':'hand','thigh':'thigh','calf':'calf','foot':'foot','ball':'toes'}.get(stem)
            if target is None:target='hand' if stem.startswith('thumb') else ('fingers' if stem.endswith('01') else 'tips')
            rig[:,B[target+'_'+s]]+=w
    return rig/np.maximum(1e-8,rig.sum(1,keepdims=True))
def welded(q):
    return np.unique(np.round(q,5),axis=0,return_inverse=True)[1].ravel()
def surface_normals(p,t,group=None):
    """Smooth normals that ignore texture seams."""
    group=welded(p) if group is None else group
    face=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
    n=np.zeros((group.max()+1,3))
    for i in range(3):np.add.at(n,group[t[:,i]],face)
    return unit(n[group])
def tree(p,t):
    return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def islands(n,t):
    label=np.arange(n)
    while True:
        low=label[t].min(1);new=label.copy()
        for i in range(3):np.minimum.at(new,t[:,i],low)
        if (new==label).all():return np.unique(label,return_inverse=True)[1].ravel()
        label=new
def flatten(p,t,w,joints):
    """Lay each panel flat, in metres. The first coordinate runs across the cloth and the
    second down along the limb it covers, so checks hang straight on body and sleeves."""
    down=np.tile([0,0,-1.],(len(BONES),1))
    for s in 'rl':
        for names,a,b in ((('upper',),'upper','fore'),(('fore','twist','hand'),'fore','hand'),(('thigh',),'thigh','calf'),(('calf',),'calf','foot')):
            for name in names:down[B[name+'_'+s]]=unit(joints[b+'_'+s]-joints[a+'_'+s])
    n=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
    double=np.maximum(np.linalg.norm(n,axis=1),1e-12);n=n/double[:,None]
    along=(w@down)[t].mean(1);along=unit(along-n*(along*n).sum(1,keepdims=True));across=np.cross(n,along)
    g=np.stack([np.cross(n,p[t[:,2]]-p[t[:,1]]),np.cross(n,p[t[:,0]]-p[t[:,2]]),np.cross(n,p[t[:,1]]-p[t[:,0]])],1)/double[:,None,None]
    def gather(v):return sum(np.bincount(t[:,i],v[:,i],len(p)) for i in range(3))
    def apply(x):
        grad=(x[t][:,:,None]*g).sum(1)
        return gather((g*grad[:,None]).sum(2)*double[:,None])
    diagonal=np.maximum(gather((g*g).sum(2)*double[:,None]),1e-9)
    result=[]
    for want in (across,along):
        x=np.zeros(len(p));r=gather((g*want[:,None]).sum(2)*double[:,None]);z=r/diagonal;d=z.copy();rz=r@z
        for _ in range(900):
            q=apply(d);a=rz/max(d@q,1e-30);x+=a*d;r-=a*q
            if np.abs(r).max()<1e-8:break
            z=r/diagonal;new=r@z;d=z+new/rz*d;rz=new
        result.append(x)
    st=np.column_stack(result)
    for i,k in enumerate([np.flatnonzero(label==j) for label in [islands(len(p),t)] for j in range(label.max()+1)]):
        middle=k[(abs(p[k,0])<.06)]
        st[k,0]-=np.median(st[middle,0]-p[middle,0]) if len(middle)>8 else 0
        st[k,1]-=np.median(st[k,1]+p[k,2])
    return st
def slice_at(data,t,f):
    """Insert an exact line where f is zero. Every column of data is carried along."""
    f=np.where(abs(f)<4e-4,0,f)
    sign=np.sign(f)[t]
    crossing=(sign.min(1)<0)&(sign.max(1)>0)
    result=[t[~crossing]];extra=[];cut={}
    def middle(a,b):
        k=(min(a,b),max(a,b))
        if k not in cut:
            u=f[k[0]]/(f[k[0]]-f[k[1]])
            cut[k]=len(data)+len(extra);extra.append(data[k[0]]*(1-u)+data[k[1]]*u)
        return cut[k]
    new=[]
    for tri in t[crossing].tolist():
        loop=[]
        for a,b in zip(tri,tri[1:]+tri[:1]):
            loop.append((a,f[a]))
            if f[a]*f[b]<0:loop.append((middle(a,b),0.))
        for side in (1,-1):
            part=[i for i,v in loop if v*side>=0]
            new+=[[part[0],part[i],part[i+1]] for i in range(1,len(part)-1)]
    if extra:data=np.concatenate([data,np.array(extra)]);f=np.concatenate([f,np.zeros(len(extra))])
    if new:result.append(np.array(new))
    return data,np.concatenate(result),f
def compact(data,t):
    used,index=np.unique(t,return_inverse=True)
    return data[used],index.reshape(-1,3)

def activate(o):
    for x in bpy.context.selected_objects:x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active=o
def sheet(name,p,t,w,st,quads=True):
    """A Blender mesh with the weights as groups and the texture place on each corner."""
    m=bpy.data.meshes.new(name)
    m.from_pydata(p.tolist(),[],t.tolist())
    o=bpy.data.objects.new(name,m)
    scene.collection.objects.link(o)
    for b in BONES:o.vertex_groups.new(name=b)
    for j in range(len(BONES)):
        for i in np.flatnonzero(w[:,j]>.002):o.vertex_groups[j].add([int(i)],float(w[i,j]),'REPLACE')
    m.uv_layers.new(name='UV').data.foreach_set('uv',st[t.ravel()].astype('f').ravel())
    activate(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=2e-5)
    if quads:bpy.ops.mesh.tris_convert_to_quads(face_threshold=1.,shape_threshold=1.,uvs=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for f in m.polygons:f.use_smooth=True
    return o
def modify(o,kind,**settings):
    m=o.modifiers.new(kind.title(),kind)
    for k,v in settings.items():setattr(m,k,v)
    activate(o);bpy.ops.object.modifier_apply(modifier=m.name)
def coords(o):
    a=np.empty(3*len(o.data.vertices),dtype='f')
    o.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3).astype(float)
def put(o,a):
    o.data.vertices.foreach_set('co',a.astype('f').ravel());o.data.update()
def normals(o):
    a=np.empty(3*len(o.data.vertices),dtype='f')
    o.data.vertices.foreach_get('normal',a)
    return a.reshape(-1,3).astype(float)
def edges(o):
    a=np.empty(2*len(o.data.edges),dtype=int)
    o.data.edges.foreach_get('vertices',a)
    return a.reshape(-1,2)
def relax(e,a,steps,amount=.5,fixed=None):
    degree=np.bincount(e.ravel(),minlength=len(a))[:,None]
    for _ in range(steps):
        total=np.zeros_like(a)
        np.add.at(total,e[:,0],a[e[:,1]]);np.add.at(total,e[:,1],a[e[:,0]])
        b=a+(total/np.maximum(1,degree)-a)*amount
        if fixed is not None:b[fixed]=a[fixed]
        a=b
    return a
def boundary(o):
    count={}
    for f in o.data.polygons:
        for e in f.edge_keys:count[e]=count.get(e,0)+1
    return np.array([e for e,n in count.items() if n==1])
def grouped(o):
    w=np.zeros((len(o.data.vertices),len(BONES)))
    for i,v in enumerate(o.data.vertices):
        for g in v.groups:
            if g.group<len(BONES):w[i,g.group]=g.weight
    return w/np.maximum(1e-8,w.sum(1,keepdims=True))
def padded(p,n,t,layers):
    """The body filled out to the clothes it already wears. It has no waistbands or hems of
    its own for the next garment to catch on."""
    far=np.zeros(len(p))
    for worn,_ in layers:
        for i,(v,d) in enumerate(zip(p,n)):
            q,m,_,l=worn.ray_cast(Vector(v-d*.003),Vector(d),.05)
            if q is not None and Vector(d).dot(m)>0:far[i]=max(far[i],l-.003)
    group=welded(p);e=group[np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])]
    best=np.zeros(group.max()+1);np.maximum.at(best,group,far)
    return p+n*np.maximum(best,relax(e,best[:,None],8)[:,0])[group][:,None]
def bridged(p,t,steps,amount=1.):
    """Fill the hollows that cloth would span: the groove of the spine, the lacing of a shoe."""
    group=welded(p);a=np.zeros((group.max()+1,3));a[group]=p
    a=relax(group[np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])],a,steps)[group]
    out_=((a-p)*surface_normals(a,t,group)).sum(1)
    return p+(a-p)*(smooth(-.0005,.002,out_)*amount)[:,None]
def clear(q,form,margin):
    """Lift cloth that touches what is beneath it."""
    q=q.copy()
    for i,v in enumerate(q):
        at,n,_,_=form.find_nearest(Vector(v),.06)
        if at is None:continue
        n=np.array(n);at=np.array(at)
        if (v-at)@n<margin:q[i]=at+n*margin
    return q
def pressed(o,steps):
    """Even out the hems and take the sharpest creases from the cloth."""
    a=coords(o);b=boundary(o);inner=np.setdiff1d(np.arange(len(a)),b)
    a=relax(b,a,12,.5,fixed=inner)
    return relax(edges(o),a,steps,.5,fixed=np.unique(b))
SOLVER=1  # Raise this after changing the cloth settings to discard cached drapes.
def drape(o,pinned,frames,loose,bend,under,mass=.15):
    """Let the garment settle with a little spare cloth, then leave it in place."""
    from hashlib import sha1
    state=[coords(o),pinned]+[coords(x) for x in under]
    key=sha1(b''.join(np.round(x,6).tobytes() for x in state)+repr((frames,loose,bend,mass,SOLVER)).encode()).hexdigest()[:16]
    saved=work/f'drape-{key}.npy'
    if saved.exists():return np.load(saved)
    pin=o.vertex_groups.new(name='pin')
    for i in np.flatnonzero(pinned>.01):pin.add([int(i)],float(pinned[i]),'REPLACE')
    m=o.modifiers.new('Drape','CLOTH')
    c=m.settings
    c.quality=7;c.mass=mass;c.air_damping=2.5
    c.tension_stiffness=c.compression_stiffness=11;c.shear_stiffness=3;c.bending_stiffness=bend
    c.tension_damping=c.compression_damping=9;c.shear_damping=6
    c.shrink_min=c.shrink_max=-loose
    c.vertex_group_mass='pin';c.pin_stiffness=1.4
    m.collision_settings.collision_quality=3
    m.collision_settings.distance_min=.0022
    m.point_cache.frame_start=1;m.point_cache.frame_end=frames
    for x in under:
        if not any(q.type=='COLLISION' for q in x.modifiers):
            x.modifiers.new('Contact','COLLISION')
            x.collision.thickness_outer=.0025;x.collision.cloth_friction=9
    for f in range(1,frames+1):scene.frame_set(f)
    result=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a=np.empty(3*len(result.data.vertices),dtype='f')
    result.data.vertices.foreach_get('co',a)
    a=a.reshape(-1,3).astype(float)
    o.modifiers.remove(m);o.vertex_groups.remove(pin)
    scene.frame_set(0)
    assert np.isfinite(a).all()
    np.save(saved,a)
    return a
def triangles(o):
    """Positions, normals, weights, texture places and triangles, split at texture seams."""
    m=o.data;m.calc_loop_triangles()
    t=np.empty(3*len(m.loop_triangles),dtype=int);m.loop_triangles.foreach_get('vertices',t)
    corner=np.empty(3*len(m.loop_triangles),dtype=int);m.loop_triangles.foreach_get('loops',corner)
    st=np.empty(2*len(m.loops),dtype='f');m.uv_layers.active.data.foreach_get('uv',st);st=st.reshape(-1,2)[corner]
    u,first,index=np.unique(np.column_stack([t,np.round(st*8192).astype(int)]),axis=0,return_index=True,return_inverse=True)
    v=u[:,0]
    return coords(o)[v],normals(o)[v],grouped(o)[v],st[first].astype(float),index.reshape(-1,3)

def vertices(p,n,w,kind):
    """p kind | normal ao | uv | jaw | smile | four joints | four weights | blink y z"""
    a=np.zeros((len(p),30))
    a[:,:3]=p;a[:,3]=kind;a[:,4:7]=unit(n);a[:,7]=1
    ids=np.argsort(-w,axis=1)[:,:4]
    w=np.take_along_axis(w,ids,axis=1)
    a[:,20:24]=ids;a[:,24:28]=w/np.maximum(1e-8,w.sum(1,keepdims=True))
    return a
def pack(a):
    """96 bytes a vertex. Joint numbers and weights share two integers."""
    data=np.zeros((len(a),24),dtype='<f4')
    data[:,:20]=a[:,:20]
    j=a[:,20:24].astype('<u4')
    w=np.floor(a[:,24:28]*255+.5).astype(int)
    w[:,0]+=255-w.sum(1)
    w=np.clip(w,0,255).astype('<u4')
    shift=np.array([0,8,16,24],dtype='<u4')
    data[:,20]=np.bitwise_or.reduce(j<<shift,axis=1).astype('<u4').view('<f4')
    data[:,21]=np.bitwise_or.reduce(w<<shift,axis=1).astype('<u4').view('<f4')
    data[:,22:24]=a[:,28:30]
    return data

# What everybody wears, from the inside out. Colours are in linear light.
WEAR={
 'tomas':[('shoes',dict(colour=(.105,.050,.024),sole=(.030,.020,.014),sock=(.030,.031,.034))),
          ('jeans',dict(pattern=WEAVE,colour=(.050,.052,.058),drape=(26,.034,.12),press=2)),
          ('shirt',dict(pattern=CHECK,colour=(.600,.640,.690),drape=(44,.075,.025),longer=.060,wider=.006))],
 'sara':[('suit',dict(pattern=SWIM,colour=(.010,.018,.052)))],
 'johan':[('shorts',dict(pattern=SWIM,colour=(.330,.062,.026),drape=(40,.080,.02),wider=.010,waist=.040,cling=.9))],
 'anders':[('shorts',dict(pattern=SWIM,colour=(.170,.255,.370),drape=(40,.070,.02),wider=.008,waist=.034,cling=.9))],
 'nour':[('shoes',dict(colour=(.60,.60,.57),sole=(.55,.54,.50),sock=(.55,.55,.55))),
         ('jeans',dict(pattern=DENIM,colour=(.070,.110,.195),drape=(26,.036,.12),press=2)),
         ('tshirt',dict(pattern=WEAVE,colour=(.480,.270,.035),drape=(30,.012,.08),wider=.004,longer=.03))],
 'medic':[('shoes',dict(colour=(.012,.012,.013),sole=(.010,.010,.010),sock=(.012,.012,.013))),
          ('jeans',dict(pattern=WEAVE,colour=(.012,.052,.032),tapes=1,drape=(26,.036,.14),press=2,wider=.004)),
          ('tshirt',dict(pattern=WEAVE,colour=(.012,.045,.030))),
          ('jacket',dict(pattern=VISIBLE,colour=(.640,.800,.030),tapes=1,drape=(26,.045,.35)))],
 'vera':[('shorts',dict(pattern=WEAVE,colour=(.440,.345,.215),drape=(30,.020,.10))),
         ('tshirt',dict(pattern=WEAVE,colour=(.760,.755,.735),drape=(30,.012,.08),wider=.004))],
 'maj':[('shoes',dict(colour=(.040,.030,.026),sole=(.022,.020,.019),sock=(.050,.050,.055))),
        ('jeans',dict(pattern=WEAVE,colour=(.026,.028,.036),drape=(26,.034,.12),press=2,wider=.004)),
        ('shirt',dict(pattern=STRIPES,colour=(.700,.715,.730),drape=(44,.060,.030),wider=.008,rolled=.90)),
        ('apron',dict(pattern=WEAVE,colour=(.014,.052,.030)))],
 'police':[('shoes',dict(colour=(.012,.012,.013),sole=(.010,.010,.010),sock=(.012,.012,.013))),
           ('jeans',dict(pattern=WEAVE,colour=(.013,.018,.034),drape=(26,.036,.14),press=2,wider=.005)),
           ('shirt',dict(pattern=WEAVE,colour=(.016,.023,.046),drape=(44,.060,.030),wider=.005,ends=-.022)),
           ('tshirt',dict(pattern=VISIBLE,colour=(.660,.760,.026),drape=(30,.016,.16),wider=.009,ends=.022,vest=1,room=.006))],
 'rescue':[('shoes',dict(colour=(.012,.012,.013),sole=(.010,.010,.010),sock=(.012,.012,.013))),
           ('drysuit',dict(pattern=SWIM,colour=(.620,.068,.018)))],
}
# Parts that are only drawn when somebody wears them.
EXTRA={'johan':['tee'],'anders':['tee'],'sara':['blanket','openblanket','watch','unfastened'],'rescue':['pole','lamp'],'elin':['sweatshirt','pocket','cuffs','throw','phone']}
TEES={'johan':dict(pattern=WEAVE,colour=(.062,.086,.150),drape=(34,.012,.05),wider=.003,longer=.030,sleeves=.075,room=.0075),
      'anders':dict(pattern=WEAVE,colour=(.600,.575,.505),drape=(34,.022,.05),wider=.006,longer=.045,sleeves=.085,room=.0075)}
def boundary_distance(p,o):
    """Distance from each point to the nearest hem."""
    b=boundary(o);q=coords(o)
    line=np.concatenate([q[b[:,0]]*(1-t)+q[b[:,1]]*t for t in np.linspace(0,1,5)])
    k=KDTree(len(line))
    for i,v in enumerate(line):k.insert(Vector(v),i)
    k.balance()
    return np.array([k.find(Vector(v))[2] for v in p])
def cloth(o,pattern,colour,rim=.0022,bands=(),trims=()):
    """Turn a finished garment into vertices, with its hems folded over. Bands are reflective tape.
    A trim is a field, or a distance from the hem, with a colour and a pattern of its own."""
    line=o.copy();line.data=o.data.copy()
    outer=normals(o)
    if rim:modify(o,'SOLIDIFY',thickness=rim,offset=-1,use_rim=True,use_rim_only=True)
    p,n,w,st,t=triangles(o)
    # The fold at a hem does not bend the light on the face of the cloth.
    near=KDTree(len(outer))
    for i,v in enumerate(coords(line)):near.insert(Vector(v),i)
    near.balance()
    for i,v in enumerate(p):
        _,j,d=near.find(Vector(v))
        if d<1e-6:n[i]=outer[j]
    taped=np.zeros(len(t),bool)
    for field in bands:
        # Cut the cloth along both edges of the tape, then give the tape points of its own.
        data=np.concatenate([p,n,w,st],1)
        data,t2,f=slice_at(data,t,field(p,w))
        centre=data[t2][:,:,:3].mean(1);old=p[t].mean(1)
        near=KDTree(len(old))
        for i,v in enumerate(old):near.insert(Vector(v),i)
        near.balance()
        was=np.array([taped[near.find(Vector(v))[1]] for v in centre]) if taped.any() else np.zeros(len(t2),bool)
        taped=was|(f[t2].min(1)>=0)&(f[t2].max(1)>0)
        t=t2;p,n,w,st=data[:,:3],unit(data[:,3:6]),data[:,6:33],data[:,33:]
    band=np.zeros(len(p))
    if taped.any():
        used,index=np.unique(t[taped],return_inverse=True)
        t=t.copy();t[taped]=index.reshape(-1,3)+len(p)
        p,n,w,st=[np.concatenate([x,x[used]]) for x in (p,n,w,st)];band=np.concatenate([band,np.ones(len(used))])
        t=np.concatenate([t[~taped],t[taped]])
    mark=np.zeros(len(p),int)
    for i,(field,*_) in enumerate(trims,1):
        data,t,f=slice_at(np.column_stack([p,n,w,st,band,mark]),t,field(p,w) if callable(field) else field-boundary_distance(p,line))
        on=(f[t].min(1)>=0)&(f[t].max(1)>0)&(data[t][:,:,36].max(1)<.5)
        used,index=np.unique(t[on],return_inverse=True);t[on]=index.reshape(-1,3)+len(data)
        data=np.concatenate([data,data[used]]);p,n,w,st=data[:,:3],unit(data[:,3:6]),data[:,6:33],data[:,33:35]
        band,mark=data[:,35].round(),data[:,36].round().astype(int);mark[len(data)-len(used):]=i
    a=vertices(p,n,w,CLOTH)
    a[:,8:10]=st;a[:,10]=np.where(band>0,VISIBLE,pattern);a[:,11]=band;a[:,12:15]=p
    a[:,16:19]=colour(p) if callable(colour) else colour
    a[:,19]=np.minimum(.08,boundary_distance(p,line))
    for i,(_,c,own) in enumerate(trims,1):
        a[mark==i,16:19]=c;a[mark==i,10]=own;a[mark==i,11]=0
    bpy.data.objects.remove(line)
    return a,t

def garment(name,look,joints,place,k,under,follow):
    """One garment on one person, draped over whatever is worn beneath it."""
    asset=wardrobe[name];q=place(asset);t=asset.tris
    w=condense(asset,q,joints);n=surface_normals(q,t)
    if name=='shoes':
        q[:,2]=np.maximum(q[:,2],0)
        sock=(asset.uv[:,0]>.82)&(asset.uv[:,1]<.28)
        c=np.where((q[:,2]<.022*k)[:,None],look['sole'],look['colour']);c[sock]=look['sock']
        st=flatten(q,t,w,joints)
        a=vertices(q,n,w,CLOTH);a[:,8:10]=st;a[:,10]=np.where(sock,WOOL,LEATHER)
        a[:,12:15]=q;a[:,16:19]=c;a[:,19]=.08
        o=sheet('Shoes',q,t,w,st)
        return a,t,o
    centre=q[:,2].min()
    if look.get('longer'):
        # The tail of the shirt, a little shorter at the sides.
        low=smooth(centre+.26*k,centre,q[:,2])*(w[:,[B['fore_r'],B['twist_r'],B['hand_r'],B['fore_l'],B['twist_l'],B['hand_l']]].sum(1)<.05)
        side=smooth(.07,.17,abs(q[:,0]))*(look.get('sleeves') is None)
        q[:,2]-=look['longer']*low*(1-.45*side)*(1+.5*(q[:,1]<0)*(1-side)*(name=='shirt'))
    if look.get('sleeves'):
        # Longer and narrower sleeves, which hang from the shoulder.
        for s in 'rl':
            a,b=joints['upper_'+s],joints['fore_'+s];d=unit(b-a);l=(q-a)@d;on=smooth(.03*k,.15*k,l)*(w[:,[B['upper_'+s],B['fore_'+s]]].sum(1)>.4)
            q+=((a+l[:,None]*d-q)*.10+look['sleeves']*k*d)*on[:,None]
    if name in ('jacket','shirt'):q=buttoned(asset,q,1.36 if name=='shirt' else 1.315);n=surface_normals(q,t)
    if look.get('wider'):q=q+n*look['wider']
    st=flatten(q,t,w,joints)
    if look.get('waist'):
        data=np.concatenate([q,w,st],1)
        top=q[:,2].max()-look['waist']
        data,t,f=slice_at(data,t,top+.10*data[:,1]-data[:,2])
        data,t=compact(data,t[f[t].min(1)>=0])
        q,w,st=data[:,:3],data[:,3:30],data[:,30:]
    if look.get('rolled') or look.get('ends') or look.get('vest'):
        data=np.concatenate([q,w,st],1)
        for field in trimmed(look,joints,k):
            data,t,f=slice_at(data,t,field(data[:,:3],data[:,3:30]))
            data,t=compact(data,t[f[t].min(1)>=0])
        q,w,st=data[:,:3],data[:,3:30],data[:,30:]
    o=sheet(name,q,t,w,st)
    modify(o,'SUBSURF',levels=1,boundary_smooth='ALL')
    form,solid,shoes=under
    a=clear(coords(o),form,.0045)
    if name in ('tshirt','shirt','jacket'):
        # Take up what the cloth had to spare in the small of the back.
        flat=relax(edges(o),a,14,.5,fixed=np.unique(boundary(o)))
        side=joints['upper_l'][0]
        a=clear(a+(flat-a)*((1-smooth(joints['neck'][2]-.26*k,joints['neck'][2]-.18*k,a[:,2]))*(1-smooth(.85*side,1.05*side,abs(a[:,0])))*(smooth(-.01*k,.03*k,a[:,1]-joints['spine'][1]) if name=='jacket' else 1))[:,None],form,.0045)
    if name=='shirt' and not look.get('rolled'):a=cuffed(a,form,joints)
    if name=='jacket':
        # Narrower sleeves towards the hand.
        for s in 'rl':
            e,h=joints['fore_'+s],joints['hand_'+s];t=((a-e)@(h-e))/np.dot(h-e,h-e)
            on=smooth(.25,.95,t)*(a[:,0]*e[0]>0)*(abs(a[:,0])>abs(e[0]));a+=(e+t[:,None]*(h-e)-a)*(.36*on)[:,None]
    if name in ('jeans','shorts'):
        # The waistband sits on the skin all the way round.
        for i in np.flatnonzero(a[:,2]>a[:,2].max()-.10*k):
            at,_,_,_=form.find_nearest(Vector(a[i]),.09)
            if at is None:continue
            gap=(Vector(a[i])-at).length;close=smooth(.085*k,.030*k,a[:,2].max()-a[i,2]+.10*(a[i,1]-a[:,1].max())*(name=='shorts'))
            a[i]=np.array(at)+(a[i]-np.array(at))*(1-close*(1-min(gap,.0045)/gap))
    put(o,a)
    if look.get('drape'):
        frames,loose,bend=look['drape']
        pin=held(name,a,o,joints,k)
        if look.get('rolled') or look.get('ends'):
            # Tucked in at the belt, and tight where the sleeves are rolled up.
            away=boundary_distance(a,o);low=(look.get('ends') or 0)+.03*k;arm=np.max([smooth(.55,.75,((a-joints['upper_'+s])@(joints['fore_'+s]-joints['upper_'+s]))/((joints['fore_'+s]-joints['upper_'+s])**2).sum())*(a[:,0]*joints['fore_'+s][0]>0) for s in 'rl'],0)
            pin=np.maximum(pin,(1-smooth(.004*k,.030*k,away))*np.maximum((a[:,2]<low)*(look.get('ends') is not None),arm*(look.get('rolled') is not None)))
        put(o,drape(o,pin,frames,loose,bend,[solid]))
        # Gathers run out softly where the cloth is sewn on.
        near=relax(edges(o),np.minimum(1,pin*(1-pin)*8)[:,None],4)
        a=coords(o);put(o,a+(relax(edges(o),a,16)-a)*np.minimum(1,near*1.9))
        put(o,clear(pressed(o,look.get('press',1)),form,look.get('room',.004)))
        if look.get('over'):put(o,clear(relax(edges(o),clear(coords(o),look['over'],.006),1,.5,fixed=np.unique(boundary(o))),look['over'],.0045))
        if look.get('cling'):
            # Lying on the front of the thighs, so that the legs do not gape when somebody sits down.
            a=coords(o);n=normals(o);e=edges(o)
            on=relax(e,(smooth(.25,-.45,n[:,1])*smooth(joints['thigh_l'][2]-.02*k,joints['thigh_l'][2]-.12*k,a[:,2])*smooth(.030*k,.065*k,abs(a[:,0])))[:,None],5)[:,0]
            for i in np.flatnonzero(on>.02):
                at,_,_,_=form.find_nearest(Vector(a[i]),.12)
                if at is None:continue
                gap=(Vector(a[i])-at).length;a[i]+=(np.array(at)-a[i])*on[i]*look['cling']*max(0,1-.009/max(gap,1e-6))
            put(o,clear(relax(e,a,2,.5,fixed=np.unique(boundary(o))),form,.004))
        if shoes:put(o,clear(coords(o),shoes,.0035));put(o,pressed(o,0));put(o,clear(coords(o),shoes,.003))
    # All layers bend with the body beneath them, so that none shows through another.
    arms=[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand')]
    g=relax(edges(o),follow(coords(o),relax(edges(o),grouped(o),2)[:,arms].sum(1)>.5),3)
    if name=='shirt':
        # The seam under the arm opens softly when the arms are drawn up over the head.
        a=coords(o);near=np.min([np.linalg.norm(a-joints['upper_'+s]-[0,0,-.07*k],axis=1) for s in 'rl'],0)
        g=g+(relax(edges(o),g,30)-g)*(1-smooth(.09*k,.20*k,near))[:,None]
    for j in range(len(BONES)):
        o.vertex_groups[j].remove(list(range(len(g))))
        for i in np.flatnonzero(g[:,j]>.004):o.vertex_groups[j].add([int(i)],float(g[i,j]),'REPLACE')
    if look.get('vest'):return *cloth(o,look['pattern'],look['colour'],bands=tapes('vest',joints,k,tree(*mesh_of(o)),look['ends']),trims=[(.009*k,(.012,.017,.034),WEAVE)]),o
    v,f=cloth(o,look['pattern'],look['colour'],bands=tapes(name,joints,k,tree(*mesh_of(o))) if look.get('tapes') else ())
    return v,f,o
def trimmed(look,joints,k):
    """Where a garment is cut, as fields that are positive on what is kept."""
    arms=[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand')];top=joints['upper_l'];fields=[]
    if look.get('ends'):fields.append(lambda p,w:p[:,2]-look['ends'])
    if look.get('rolled'):
        def sleeve(p,w):
            t=np.max([((p-joints['upper_'+s])@(joints['fore_'+s]-joints['upper_'+s]))/((joints['fore_'+s]-joints['upper_'+s])**2).sum()-9*(p[:,0]*joints['fore_'+s][0]<0) for s in 'rl'],0)
            return np.where(w[:,arms].sum(1)>.4,(look['rolled']-t)*.27*k,.05)
        fields.append(sleeve)
    if look.get('vest'):
        def hole(p,w):
            side=(.44-w[:,arms].sum(1))*.14*k*smooth(top[2]-.055*k,top[2]-.10*k,p[:,2])-9*(p[:,2]>top[2]-.055*k)
            return np.maximum(top[0]+.012*k-abs(p[:,0]),side)
        fields+=[hole,lambda p,w:np.where(p[:,1]<top[1],top[2]-.045*k+1.15*abs(p[:,0])-p[:,2],.05)]
    return fields
def tapes(name,joints,k,surface,end=0):
    """Where the reflective tape runs, as fields that are positive on it."""
    half=.025*k;top=joints['upper_l'][2]
    arms=[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand')]
    def limb(a,b,at,names):
        def field(p,w):
            f=np.full(len(p),-1.)
            for s in 'rl':
                u,v=joints[a+'_'+s],joints[b+'_'+s];length=np.linalg.norm(v-u)
                on=w[:,[B[x+'_'+s] for x in names]].sum(1)
                f=np.where(on>.5,half-abs((p-u)@(v-u)/length-at*length),f)
            return f
        return field
    if name=='jeans':return [limb('calf','foot',at,('calf','foot')) for at in (.40,)]
    trunk=lambda p,w:w[:,arms].sum(1)<(.5 if name!='vest' else 2)
    level=lambda z:lambda p,w:np.where(trunk(p,w),half-abs(p[:,2]-z),-1.)
    low,high=top-.40*k,top-.23*k
    if name=='vest':low,high=end+.055*k,end+.175*k
    def brace(p,w):
        f=np.where(trunk(p,w),np.minimum(half-abs(abs(p[:,0])-(.115 if name!='vest' else .137)*k),p[:,2]-high-half),-1.) if name!='vest' else np.minimum(np.minimum(half-abs(abs(p[:,0])-.137*k),p[:,2]-high-half),joints['upper_l'][1]+.045*k-p[:,1])
        # Not on the collar, which has another layer beneath it.
        for i in np.flatnonzero((p[:,2]>top-.06*k)&(abs(p[:,0])<.18*k)):
            d=surface.find_nearest(Vector(p[i]))[1]
            if surface.ray_cast(Vector(p[i])-d*.002,-d,.035)[0]:f[i]=-1
        return f
    if name=='vest':return [level(low),level(high),brace]
    return [level(low),level(high),brace,limb('upper','fore',.62,('upper',)),limb('fore','hand',.52,('fore','twist','hand'))]
def cuffed(a,form,joints):
    """Close the cuffs round the wrists."""
    a=a.copy()
    for s in 'rl':
        e,h=joints['fore_'+s],joints['hand_'+s]
        t=((a-e)@(h-e))/np.dot(h-e,h-e)
        for i in np.flatnonzero((t>.66)&(a[:,0]*e[0]>0)&(abs(a[:,0])>abs(e[0]))):
            at,n,_,_=form.find_nearest(Vector(a[i]),.08)
            if at is None:continue
            gap=(Vector(a[i])-at).length
            a[i]=np.array(at)+(a[i]-np.array(at))*(1-smooth(.66,.80,t[i])*(1-min(gap,.0065+.004*smooth(.92,.80,t[i]))/gap))
    return a
def held(name,a,o,joints,k):
    """Where the cloth is sewn tight: waistband, collar and cuffs."""
    z=a[:,2]
    # The collar keeps its shape: everything close to the neck opening.
    low=bool(name in ('jeans','shorts'))
    rim=np.unique(boundary(o));rim=a[rim[(a[rim,2]>(z.max()-.10*k if low else joints['neck'][2]-.085*k))&(low|(abs(a[rim,0])<.13*k))]]
    away=np.sqrt(np.array([((rim-v)**2).sum(1).min() for v in a]))
    if low:return 1-smooth(.022*k,.045*k,away)
    pin=1-smooth(*((.030*k,.050*k) if name=='shirt' else (.075*k,.11*k) if name=='jacket' else (.004*k,.018*k)),away)
    sewn=lambda low,high:np.maximum.reduce([smooth(low,high,((a-joints['fore_'+s])@(joints['hand_'+s]-joints['fore_'+s]))/((joints['hand_'+s]-joints['fore_'+s])**2).sum())*(a[:,0]*joints['fore_'+s][0]>0)*(abs(a[:,0])>abs(joints['fore_'+s][0])) for s in 'rl'])
    # Jersey clings a little.
    if name=='tshirt':pin=np.maximum(pin,.18)
    if name=='jacket':pin=np.maximum(np.maximum(pin,sewn(.55,.90)),.40*(1-smooth(.03*k,.06*k,abs(a[:,0])))*(a[:,1]<0))
    if name=='jacket':pin=np.maximum(pin,.22*(a[:,1]>joints['spine'][1]))
    if name=='shirt':
        # The buttoned edge is two layers thick and hangs straight.
        pin=np.maximum(pin,.45*(1-smooth(.014*k,.034*k,abs(a[:,0])))*(a[:,1]<joints['chest'][1]-.06*k))
        pocket=smooth(.030*k,.046*k,a[:,0])*(1-smooth(.128*k,.145*k,a[:,0]))*smooth(.19*k,.17*k,joints['upper_l'][2]-z)*smooth(.035*k,.05*k,joints['upper_l'][2]-z)*(a[:,1]<joints['chest'][1]-.05*k)
        pin=np.maximum.reduce([pin,.5*pocket,sewn(.50,.86)])
    return pin
def seam(asset,high):
    """Pairs of points facing each other across the open front of a garment."""
    group=welded(asset.base);t=group[asset.tris]
    e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1)
    u,n=np.unique(e,axis=0,return_counts=True)
    first=np.zeros(group.max()+1,int);first[group]=np.arange(len(group))
    rim=first[np.unique(u[n==1])];q=asset.base[rim]
    front=rim[(abs(q[:,0])<.075)&(q[:,1]<-.06)&(q[:,2]<high)&(q[:,2]>q[:,2].min()+.004)]
    front=front[np.argsort(-asset.base[front,2])]
    pairs=[]
    while len(front)>1:
        a=front[0];z=abs(asset.base[front[1:],2]-asset.base[a,2]);j=1+int(z[:3].argmin())
        if z[j-1]<.006 and abs(asset.base[front[j],0]-asset.base[a,0])>.003:
            pairs.append(sorted((a,front[j]),key=lambda i:asset.base[i,0]));front=np.delete(front,[0,j])
        else:front=front[1:]
    return [(np.flatnonzero(group==group[a]),np.flatnonzero(group==group[b])) for a,b in pairs]
def buttoned(asset,q,high):
    """Bring the two fronts of a shirt or jacket together and sew them."""
    q=q.copy();pairs=seam(asset,high)
    z=np.array([q[a[0],2] for a,_ in pairs]);left=np.array([q[a[0],0] for a,_ in pairs]);right=np.array([q[b[0],0] for _,b in pairs])
    order=np.argsort(z)
    for sign,edge in ((-1,left),(1,right)):
        if edge.mean()*sign<.012:continue
        # The jacket hangs open. Draw each front across, less and less towards the side.
        gap=np.interp(q[:,2],z[order],abs(edge)[order])*(1-smooth(z.max()+.01,z.max()+.10,q[:,2]))
        x=q[:,0]*sign
        move=gap*(1-smooth(0,.11,x-gap))*(x>-.02)*(q[:,1]<.02)
        q[:,0]-=sign*np.where(x>0,move,0)
    for a,b in pairs:q[np.concatenate([a,b])]=(q[a[0]]+q[b[0]])/2
    return q

def conceal(p,n,t,outer,reach,margin,gap=.0045,back=.004,deeper=0):
    """Drop what another garment hides, and pull the rest in under it."""
    tree_,o=outer
    hit=np.full(len(p),np.nan);at=np.zeros_like(p)
    for i,(v,d) in enumerate(zip(p,n)):
        q,m,_,far=tree_.ray_cast(Vector(v-d*back),Vector(d),reach)
        if q is not None and Vector(d).dot(m)>-.1:hit[i]=far-back;at[i]=q
    covered=~np.isnan(hit)
    edge=np.zeros(len(p));edge[covered]=boundary_distance(at[covered],o)
    hidden=covered&(edge>margin)
    q=p-n*np.where(covered,np.clip(gap+deeper*np.minimum(edge,.03)-hit,0,back+.006),0)[:,None]
    return q,t[~hidden[t].all(1)],np.where(covered,hit,1.)

# Skin beside Elin's, hair, and eyes. Rough is how much the chin is unshaven.
LOOKS={
 'tomas':dict(skin=(.93,.80,.72),ruddy=.8,rough=.30,hair='short04',colour=(.085,.066,.050),grey=.62,iris=(.75,.95,1.25)),
 'sara':dict(skin=(1.,.93,.88),ruddy=.5,rough=0,hair='bob02',close=.55,colour=(.290,.200,.112),grey=0,wet=1,iris=(.95,1.15,1.0)),
 'johan':dict(skin=(.90,.76,.66),ruddy=.7,rough=.42,hair='short02',close=.60,colour=(.165,.103,.053),grey=.08,iris=(.8,1.,1.3)),
 'anders':dict(skin=(.94,.70,.60),ruddy=1.2,rough=.12,hair='short04',colour=(.400,.390,.370),grey=.6,iris=(.8,1.,1.2)),
 'nour':dict(skin=(.66,.55,.47),ruddy=.25,rough=.10,hair='short02',close=.50,colour=(.014,.011,.010),grey=0,iris=(.55,.30,.15)),
 'medic':dict(skin=(.95,.84,.77),ruddy=.5,rough=.20,hair='short04',close=.85,colour=(.060,.037,.021),grey=0,iris=(.7,.6,.45)),
 'vera':dict(skin=(.97,.86,.79),ruddy=.6,rough=0,hair='bob02',close=.85,parted=1,colour=(.090,.047,.023),grey=.12,iris=(.7,.55,.35)),
 'maj':dict(skin=(.96,.80,.71),ruddy=.85,rough=0,hair='bob02',close=.78,parted=1,colour=(.120,.117,.113),grey=.62,iris=(.8,1.,1.25),
     years={'head':{'head-age-incr':1.,'head-fat-incr':.22},'neck':{'neck-double-incr':.70},'chin':{'chin-jaw-drop-incr':.75},'mouth':{'mouth-angles-down':.25,'mouth-laugh-lines-in':1.,'mouth-upperlip-volume-decr':.6,'mouth-lowerlip-volume-decr':.4},
            'eyes':{'eye-bag-out':.7,'eye-bag-incr':.5,'eye-eyefold-down':.55},'cheek':{'cheek-inner-decr':.35,'cheek-trans-down':.7}},wrinkles=1.),
 'police':dict(skin=(.93,.80,.71),ruddy=.6,rough=.34,hair='short02',close=.42,colour=(.052,.037,.027),grey=.42,iris=(.7,.75,.70),
     years={'head':{'head-age-incr':.35},'mouth':{'mouth-laugh-lines-in':.35},'eyes':{'eye-bag-out':.25,'eye-eyefold-down':.25}},wrinkles=.45),
 'rescue':dict(skin=(.92,.80,.72),ruddy=.6,rough=.25,hair=None,colour=(.060,.040,.026),grey=0,iris=(.7,.7,.6)),
}
def gauss(q,at,size):
    return np.exp(-((q-np.asarray(at,float))**2/np.asarray(size,float)**2).sum(1))
def complexion(p,uv,look,k,male):
    """Colour beside Elin's skin, and short hair. The face is found on the texture sheet,
    where it lies on its side: u runs down the face and v across it."""
    face=np.column_stack([uv[:,0],abs(uv[:,1]-.5176)])
    on=(uv[:,0]>.70)&(uv[:,1]>.30)&(uv[:,1]<.74)
    c=np.tile(np.array(look['skin'],float),(len(p),1))
    # The photographed eyelids are red with cold. Ease that.
    c*=1+.9*(on*gauss(face,(.838,.0345),(.016,.026)))[:,None]*[.04,.14,.18]
    ruddy=on*(gauss(face,(.862,.052),(.022,.030))+.9*gauss(face,(.868,0),(.016,.016))+.5*gauss(face,(.845,.146),(.03,.03)))
    c*=1+look['ruddy']*ruddy[:,None]*[.05,-.20,-.17]
    lips=on*(1-smooth(.75,1.25,np.hypot((face[:,0]-.911)/.0155,face[:,1]/.0225)))
    if male:c*=1-lips[:,None]*[.16,.02,.02]
    inside=(uv[:,0]>.745)&(uv[:,1]>.855)
    c=np.where(inside[:,None],c*[.42,.20,.18],c)
    cheek=np.interp(face[:,1],[0,.018,.040,.070,.105,.135,.150],[.884,.884,.900,.906,.893,.862,.850])
    beard=on*smooth(cheek-.006,cheek+.010,face[:,0])*(1-smooth(.955,.985,face[:,0]))*(1-smooth(.138,.150,face[:,1]))*(1-lips)
    beard*=1-.35*gauss(face,(.885,.060),(.02,.02))
    return c,look['rough']*beard

# The strands of the three hairstyles, the brows and the lashes share one sheet.
SHEET=(1024,2048)
TILES={'short02':(0,0,1024,640),'short04':(0,640,1024,640),'bob02':(0,1280,1024,640),'eyebrow':(0,1920,512,128),'eyelash':(512,1920,512,128)}
def tile(name,uv):
    """Move texture places from a file's own image to its part of the sheet."""
    low,high=CROPS[name];x,y,w,h=TILES[name];pad=5
    at=(uv-low)/(high-low)
    return (at*[w-2*pad,h-2*pad]+[x+pad,y+pad])/SHEET
CROPS={}
for name,asset in {**styles,'eyebrow':human['Eyebrows'],'eyelash':human['Eyelashes']}.items():
    CROPS[name]=(asset.uv.min(0)-.004,asset.uv.max(0)+.004)
def hair_sheet():
    import struct,zlib
    full=np.zeros((SHEET[1],SHEET[0],4))
    for name,(x,y,w,h) in TILES.items():
        image=next(i for i in bpy.data.images if i.name.split('.')[0]==('hair_'+name if name in styles else name))
        W,H=image.size
        a=np.empty(W*H*4,dtype='f');image.pixels.foreach_get(a)
        a=a.reshape(H,W,4)[::-1].astype(float)
        if name=='short02':a[int(.965*H):,int(.84*W):,3]=0  # the maker's stamp
        grey=a[...,:3].mean(2)*a[...,3];cover=a[...,3]
        low,high=CROPS[name];pad=5
        total=np.zeros((h,w,2))
        for dx in (.125,.375,.625,.875):
            for dy in (.125,.375,.625,.875):
                u=(low[0]+(np.arange(w)+dx-pad)/(w-2*pad)*(high[0]-low[0]))*W-.5
                v=(low[1]+(np.arange(h)+dy-pad)/(h-2*pad)*(high[1]-low[1]))*H-.5
                i,j=np.floor(v).astype(int),np.floor(u).astype(int);fy,fx=(v-i)[:,None],(u-j)[None]
                for ii,wy in ((i,1-fy),(i+1,fy)):
                    for jj,wx in ((j,1-fx),(j+1,fx)):
                        ok=((ii>=0)&(ii<H))[:,None]*((jj>=0)&(jj<W))[None]
                        ii_,jj_=np.clip(ii,0,H-1)[:,None],np.clip(jj,0,W-1)[None]
                        total+=(wy*wx*ok)[...,None]*np.stack([grey[ii_,jj_],cover[ii_,jj_]],-1)/16
        alpha=total[...,1];value=total[...,0]/np.maximum(alpha,1e-4)
        solid=alpha>.03
        level=(value*alpha).sum()/alpha.sum()
        if name not in styles:value=level+(value-level)*.25
        value=np.where(solid,value/level*.62,0);weight=solid*1.
        # Bleed the brightness outwards, so that smaller mip levels show no dark rims.
        for _ in range(24):
            grown=sum(np.roll(value*weight,s,a) for s in (1,-1) for a in (0,1));near=sum(np.roll(weight,s,a) for s in (1,-1) for a in (0,1))
            fill=(weight==0)&(near>0);value=np.where(fill,grown/np.maximum(near,1),value);weight=np.where(fill,1.,weight)
        value=np.where(weight>0,value,.62)
        full[y:y+h,x:x+w,:3]=value[...,None];full[y:y+h,x:x+w,3]=alpha
    data=np.clip(full*255+.5,0,255).astype('u1')
    def chunk(tag,payload):return struct.pack('>I',len(payload))+tag+payload+struct.pack('>I',zlib.crc32(tag+payload))
    # Each row stores its difference from the row above, which packs tighter.
    up=np.concatenate([data[:1],data[1:]-data[:-1]])
    rows=b''.join(b'\2'+r.tobytes() for r in up)
    (target/'Hair.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',*SHEET,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b''))
    return full[...,3]

HEAD=np.eye(len(BONES))[B['head']]
def groom(look,joints,place,k,skull,style=None):
    """The hair as cards on the head. Wet hair lies flat and gathers into tails."""
    style=style or look['hair']
    asset=styles[style];q=place(asset);t=asset.tris
    bob=style=='bob02';soaked=look.get('wet')
    top,low=q[:,2].max(),q[:,2].min()
    near=[skull.find_nearest(Vector(v)) for v in q]
    at=np.array([h[0][:] for h in near]);away=np.array([h[1][:] for h in near]);lift=np.array([(v-a)@d for v,a,d in zip(q,at,away)])
    # How far each point is down its strand, from the crown to the ends.
    crown=np.array([joints['head'][0],joints['head'][1]+.02*k,top])
    tip=smooth(.035*k,.215*k if bob else .15*k,np.linalg.norm(q-crown,axis=1))
    if look.get('close'):q=q-away*(np.maximum(0,lift-.003*k)*(1-look['close']))[:,None]
    if look.get('parted'):
        # The long fringe is brushed aside, clear of the eye.
        c=joints['head'];x,y=(q-c)[:,:2].T;part=.26
        angle=np.arctan2(x,-y)-part;radius=np.hypot(x,y);aside=.95*smooth(c[2]+.125*k,c[2]+.045*k,q[:,2])
        angle=np.where((angle<0)&(angle>-2.),-aside+angle*(1-aside/2.),angle)+part
        radius=radius*(1-.13*aside*(angle<part)*(angle>part-2.2));q[:,0]=c[0]+radius*np.sin(angle);q[:,1]=c[1]-radius*np.cos(angle)
    if bob and soaked:q,t=wet(q,t,at,away,lift,tip,joints,k)
    n=surface_normals(q,t)
    # Cards lit like a rounded head of hair instead of flat strips.
    round_=unit(q-(crown-[0,0,.10*k]));n*=np.where((n*round_).sum(1,keepdims=True)<0,-1,1)
    n=unit(n*.55+round_*.45)
    a=vertices(q,n,np.tile(HEAD,(len(q),1)),HAIR)
    a[:,8:10]=tile(style,asset.uv)
    c=np.tile(np.array(look['colour'],float),(len(q),1))
    # Grey comes in at the temples first.
    side=smooth(.035*k,.075*k,abs(q[:,0]))*smooth(top-.05*k,top-.13*k,q[:,2])
    grey=look['grey']*(.45+.55*side)
    c=c*(1-grey[:,None])+np.array([.36,.35,.335])*grey[:,None]
    a[:,16:19]=c*(1+.22*(tip[:,None]-.5)*(1-look.get('wet',0)));a[:,19]=tip
    # Under layers lie in the shade of the ones above.
    whole=tree(q,t)
    for i,(v,d) in enumerate(zip(q,n)):
        for turn_ in (0,.5,-.5):
            r=unit(d+turn_*np.cross(d,[0,0,1.]))
            if whole.ray_cast(Vector(v+r*.0025),Vector(r),.05)[0]:a[i,7]-=.17
    # Cards are cut from larger sheets. Leave out what is only air.
    air=np.zeros(len(t))
    for u in np.array([[1,1,1],[4,1,1],[1,4,1],[1,1,4],[2,2,0.1],[2,.1,2],[.1,2,2]],float):
        at=np.einsum('i,tij->tj',u/u.sum(),a[t][:,:,8:10])*SHEET
        air=np.maximum(air,cover[np.clip(at[:,1].astype(int),0,SHEET[1]-1),np.clip(at[:,0].astype(int),0,SHEET[0]-1)])
    return compact(a,t[air>.05])
def wet(q,t,at,away,lift,tip,joints,k):
    """The lengths of a wet bob: flat against head and neck, in uneven tails. The front is
    combed back, so its fringe goes and the sheet starts from under the hair behind the temples."""
    c=joints['head']+np.array([0,.012*k,0])
    x,y=(q-c)[:,:2].T
    angle=np.arctan2(x,-y)
    side=smooth(1.15,1.75,abs(angle))
    height=np.minimum(lift,(.0015+.0025*side)*k+lift*.40*side)
    q=q+(at+away*height[:,None]-q)*(.92-.30*smooth(.6,1,tip))[:,None]
    x,y=(q-c)[:,:2].T
    angle=np.arctan2(x,-y);r=np.hypot(x,y)
    for count,phase,depth in ((19,.4,.60),(31,2.1,.40)):
        angle=angle-depth*smooth(.40,1.,tip)*np.sin(angle*count+phase)/count
    q=q.copy();q[:,0]=c[0]+r*np.sin(angle);q[:,1]=c[1]-r*np.cos(angle)
    q[:,2]+=.011*k*smooth(.7,1,tip)*(np.sin(angle*19+1.9)+.6*np.sin(angle*8+.7))
    return q,t[(abs(angle)[t]>1.18).all(1)]

def swimsuit(p,w,joints,k):
    """A plain one-piece, cut from the body along smooth lines."""
    arm=w[:,[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand')]].sum(1)
    hip,shoulder=joints['thigh_l'][2],joints['upper_l'][2]
    inside=(p[:,2]>hip-.16*k)&(p[:,2]<shoulder+.12*k)&(arm<.75)
    t=body.tris[inside[body.tris].all(1)]
    data,t=compact(np.concatenate([p,w,body.uv],1),t)
    o=sheet('Suit',data[:,:3],t,data[:,3:30],data[:,30:])
    modify(o,'SUBSURF',levels=1,boundary_smooth='ALL')
    a=raw=coords(o)
    # The lining bridges hollows and hides the shape beneath: the cloth follows a much
    # smoother body, and the skin behind it is left out.
    e=edges(o);rim=np.unique(boundary(o));out_=normals(o)
    panel=smooth(-.10,-.50,out_[:,1])*smooth(hip+.02*k,hip+.10*k,a[:,2])*(1-smooth(shoulder-.10*k,shoulder-.02*k,a[:,2]))
    lined=relax(e,a,34,.5,fixed=rim)
    beyond=np.maximum(0,((a-lined)*out_).sum(1))
    lined=lined+out_*(.0015+.55*relax(e,beyond[:,None],40))
    plain=relax(e,a,3,.5,fixed=rim);plain+=out_*np.maximum(0,((a-plain)*out_).sum(1))[:,None]
    a=plain+(lined-plain)*relax(e,panel[:,None],6)
    a=relax(e,a,3,.5,fixed=rim);a+=(raw-a)*smooth(shoulder-.09*k,shoulder-.03*k,raw[:,2])[:,None]
    a+=out_*.0030;at_edge=(relax(e,panel[:,None],6)[:,0]<.15)[:,None]
    put(o,np.where(at_edge,clear(a,tree(p,body.tris),.0026),a))
    q,_,g,_,t=triangles(o)
    bpy.data.objects.remove(o)
    data,t,f=slice_at(np.concatenate([q,g],1),t,cutting(q,p,joints))
    data,t=compact(data,t[f[t].min(1)>=0])
    return data[:,:3],data[:,3:],t
def cutting(q,p,joints):
    """How far each point is inside the edges of the swimsuit, in metres."""
    hip,shoulder=joints['thigh_l'][2],joints['upper_l'][2]
    x=abs(q[:,0])/joints['upper_l'][0];m=shoulder-hip;h=(q[:,2]-hip)/m
    behind=smooth(joints['spine'][1]-.035,joints['spine'][1]+.025,q[:,1])
    crotch=(p[(abs(p[:,0])<.006)&(p[:,2]<hip+.02),2].min()-hip)/m-.05
    hole=.60+.67*smooth(1.04,.70,h)-.05*behind*smooth(.6,.9,h)
    scoop=.845*(1-behind)+.66*behind
    neck=scoop+(1.32-scoop)*(x/.41)**2.6
    front=crotch+(.17-crotch)*smooth(.10,1.05,x)**.85;back=crotch+(.17-crotch)*smooth(.34,1.05,x)
    leg=front*(1-behind)+back*behind
    return np.minimum(np.minimum((hole-x)*joints['upper_l'][0],(neck-h)*m/(1+3.2*np.clip(x/.41,0,1)**1.6)),(h-leg)*m*.8)

def pose(joints,world):
    """Matrices for a pose given as each joint's own turn in the world."""
    parent={'pelvis':None,'spine':'pelvis','chest':'spine','neck':'chest','head':'neck'}
    for s in 'rl':
        parent.update({'clavicle_'+s:'chest','upper_'+s:'clavicle_'+s,'fore_'+s:'upper_'+s,'twist_'+s:'fore_'+s,'hand_'+s:'twist_'+s,'fingers_'+s:'hand_'+s,'tips_'+s:'fingers_'+s,
                       'thigh_'+s:'pelvis','calf_'+s:'thigh_'+s,'foot_'+s:'calf_'+s,'toes_'+s:'foot_'+s})
    turns={};places={};m=np.zeros((len(BONES),4,4))
    for b in sorted(BONES,key=lambda b:len(chain(b,parent))):
        up=parent[b]
        turns[b]=np.array(world[b]) if b in world else (turns[up] if up else np.eye(3))
        places[b]=joints[b] if up is None else places[up]+turns[up]@(joints[b]-joints[up])
        m[B[b],:3,:3]=turns[b];m[B[b],:3,3]=places[b]-turns[b]@joints[b];m[B[b],3,3]=1
    return m
def chain(b,parent):
    c=[]
    while b:c.append(b);b=parent[b]
    return c
def swing(a,b):
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())
def skinned(m,w,p):
    return np.einsum('ij,jkl,il->ik',w,m,np.column_stack([p,np.ones(len(p))]))[:,:3]
def huddled(joints):
    """The pose the blanket is draped over: the start of sara.shiver once Acts.bin exists,
    otherwise arms folded tight."""
    if (out/'Acts.json').exists():
        act=json.loads((out/'Acts.json').read_text())['acts'].get('sara.shiver')
        if act:
            row=np.fromfile(out/'Acts.bin',np.uint8,552,offset=552*act['first'])[:540].reshape(27,20)
            q=row[:,:8].copy().view('<i2')/32767.;at=row[:,8:].copy().view('<f4').astype(float)
            m=np.zeros((27,4,4));m[:,3,3]=1
            for i,(x,y,z,w) in enumerate(q):m[i,:3,:3]=np.array(Quaternion((w,x,y,z)).normalized().to_matrix())
            # Turn her to face -y, over the spot where the blanket is hung.
            side=m[0,:3,:3]@[1,0,0];turn_=np.array(Matrix.Rotation(-math.atan2(side[1],side[0]),3,'Z'))
            for i,b in enumerate(BONES):
                m[i,:3,:3]=turn_@m[i,:3,:3];place=turn_@(at[i]-at[0])+joints['pelvis']
                m[i,:3,3]=place-m[i,:3,:3]@joints[b]
            return m
    world={}
    for s,x in (('r',-1),('l',1)):
        upper=unit(np.array([x*.16,-.30,-.94]));fore=unit(np.array([-x*.74,-.46,.34+.10*x]))
        world['upper_'+s]=swing(joints['fore_'+s]-joints['upper_'+s],upper)
        world['fore_'+s]=world['twist_'+s]=world['hand_'+s]=swing(joints['hand_'+s]-joints['fore_'+s],fore)
    return pose(joints,world)
def blanket(p,w,t,joints,k,colour):
    """Wool round the shoulders, open in front. It is hung on the folded arms, then carried
    back to the rest pose so that it hangs right again once the arms are folded."""
    m=huddled(joints);q=skinned(m,w,p)
    # Thicker hands, so that no finger finds its way between two points of the cloth.
    fingers=w[:,[B[b+'_'+s] for s in 'rl' for b in ('hand','fingers','tips')]].sum(1)
    q=q+surface_normals(q,t)*(.010*k*smooth(.3,.7,fingers))[:,None]
    solid=tree(q,t)
    trunk=m[B['chest']]@np.append(joints['chest'],1)
    axis=np.array([trunk[0],trunk[1]-.01*k])
    rows,cols=46,96
    top=(m[B['neck']]@np.append(joints['neck'],1))[2]+.030*k;bottom=joints['calf_l'][2]+.17*k
    z=np.linspace(top,bottom,rows);fall=np.linspace(0,1,rows)[:,None]
    # She holds it together at the chest. It falls open above and below.
    hold=top-.17*k
    gap=.10+.75*smooth(.0,.17*k,z-hold)+.30*smooth(0,.55*k,hold-z)
    angle=np.linspace(-1,1,cols)[None]*(math.pi-gap[:,None])+.06*fall
    reach=np.full((rows,cols),.05)
    for i in range(rows):
        for j in range(cols):
            d=np.array([math.sin(angle[i,j]),math.cos(angle[i,j]),0])
            hit=solid.ray_cast(Vector((axis[0]+d[0]*.8,axis[1]+d[1]*.8,z[i])),Vector(-d),.8)[0]
            if hit:reach[i,j]=math.hypot(hit.x-axis[0],hit.y-axis[1])
    r=np.maximum.accumulate(reach,axis=0)
    # Heavy wool spans the hollows between arm and back.
    for _ in range(6):
        wide=r.copy()
        for step in (2,5):wide[:,step:-step]=np.maximum(wide[:,step:-step],(r[:,2*step:]+r[:,:-2*step])/2)
        r=wide
    for _ in range(4):r=np.pad(r,1,'edge');r=(r[1:-1,1:-1]*2+r[:-2,1:-1]+r[2:,1:-1]+r[1:-1,:-2]+r[1:-1,2:])/6
    r=np.maximum.accumulate(r,axis=0)+.013*k
    # Folds of uneven width start where the cloth leaves the shoulders.
    warp=angle+.35*np.sin(angle*1.7+.8)+.12*np.sin(angle*4.1)+.10*fall*np.sin(angle*3+2)
    fold=.55*np.maximum(np.sin(warp*6.3+1.1),-.35)+.33*np.sin(warp*10.7+.3+1.5*fall)+.18*np.sin(warp*17.+2.)
    r=r+smooth(.10,.75,fall)*k*.026*fold+.030*k*fall
    drop=(.030*np.sin(angle*1.3+.6)+.012*np.sin(angle*3.7))*k*fall
    g=np.stack([axis[0]+r*np.sin(angle),axis[1]+r*np.cos(angle),z[:,None]-drop],-1)
    # The upper edge is turned down once, like the collar of a shawl.
    turns=np.linspace(0,1,9)[1:]
    lead=[];full=.12+.88*(1-smooth(1.0,2.3,abs(angle[0])))
    for u in turns:
        a=min(u/.45,1)*math.pi;out_=.009*k*(1-math.cos(a));up=.011*k*math.sin(a);down_=max(0,u-.45)/.55*.060*k*(1+.25*np.sin(angle[0]*2.3+1))
        ring=g[0]+np.stack([np.sin(angle[0]),np.cos(angle[0]),np.zeros(cols)],-1)*((out_+.45*down_)*full)[:,None]
        ring[:,2]+=(up-down_*.9)*full;lead.append(ring)
    g=np.concatenate([np.array(lead[::-1]),g]);rows=len(g)
    down=np.concatenate([np.zeros((1,cols)),np.cumsum(np.linalg.norm(np.diff(g,axis=0),axis=2),0)])
    across=np.concatenate([np.zeros((rows,1)),np.cumsum(np.linalg.norm(np.diff(g,axis=1),axis=2),1)],1);across-=across[:,cols//2:cols//2+1]
    i=np.arange(rows*cols).reshape(rows,cols)
    quad=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,3)
    # It follows the trunk and the upper arms, never the hands or the knees.
    follow=np.zeros((len(q),len(BONES)));follow[:]=w
    for s in 'rl':
        follow[:,B['upper_'+s]]+=.5*w[:,[B[b+'_'+s] for b in ('fore','twist','hand','fingers','tips')]].sum(1)
        for b in ('fore','twist','hand','fingers','tips'):follow[:,B[b+'_'+s]]=0
        follow[:,0]+=.75*w[:,[B[b+'_'+s] for b in ('thigh','calf','foot','toes')]].sum(1)
        follow[:,B['thigh_'+s]]*=.25
        for b in ('calf','foot','toes'):follow[:,B[b+'_'+s]]=0
    follow[:,2]+=follow[:,3]+follow[:,4];follow[:,3:5]=0
    body_=np.flatnonzero((q[:,2]>bottom-.1)&(q[:,2]<top+.1))
    flat=g.reshape(-1,3);gw=np.zeros((len(flat),len(BONES)))
    for s in range(0,len(flat),400):
        d=((flat[s:s+400,None]-q[body_][None])**2).sum(2);d=np.exp(-(d-d.min(1,keepdims=True))/(2*(.055*k)**2));gw[s:s+400]=d@follow[body_]
    gw/=gw.sum(1,keepdims=True)
    st=np.column_stack([across.ravel(),down.ravel()])
    under=sheet('Under',q,t,w,np.zeros((len(q),2)))
    o=sheet('Blanket',flat,quad,gw,st)
    a=coords(o)
    free=np.repeat(smooth(12/54,30/54,np.linspace(0,1,rows)),cols);k_=KDTree(len(flat))
    for i,v in enumerate(flat):k_.insert(Vector(v),i)
    k_.balance();was=np.array([k_.find(Vector(v))[1] for v in a]);free=free[was];lapel=was//cols<=len(lead)
    a=drape(o,1-.85*free,24,.0,.8,[under],mass=.45)
    for _ in range(3):a=relax(edges(o),clear(a,solid,.012),1)
    put(o,clear(a,solid,.009))
    turned=KDTree(len(a))
    for i,v in enumerate(coords(o)):turned.insert(Vector(v),i)
    turned.balance()
    modify(o,'SOLIDIFY',thickness=.006,offset=-1,use_rim=True,use_rim_only=True)
    v,n,g_,uv,f=triangles(o)
    # The strip that is turned over shows the other side of the wool.
    over=lapel[[turned.find(Vector(x))[1] for x in v]][f].all(1);used,index=np.unique(f[over],return_inverse=True)
    f=np.concatenate([f[~over],index.reshape(-1,3)[:,::-1]+len(v)])
    v,n,g_,uv=np.concatenate([v,v[used]]),np.concatenate([n,-n[used]]),np.concatenate([g_,g_[used]]),np.concatenate([uv,uv[used]])
    near=boundary_distance(v,line_of(flat,quad))
    part=vertices(v,n,g_,CLOTH);part[:,8:10]=uv;part[:,10]=WOOL;part[:,16:19]=colour;part[:,19]=np.minimum(.08,near)
    shade(part,f,[(skinned(m,w,p),t)])
    # Back to the rest pose through each point's own blend of joints.
    ids=part[:,20:24].astype(int);blend=np.einsum('ij,ijkl->ikl',part[:,24:28],m[ids])
    back=np.linalg.inv(blend)
    part[:,:3]=np.einsum('ikl,il->ik',back,np.column_stack([v,np.ones(len(v))]))[:,:3]
    part[:,4:7]=unit(np.einsum('ilk,il->ik',blend[:,:3,:3],part[:,4:7]))
    part[:,12:15]=part[:,:3]
    bpy.data.objects.remove(o);bpy.data.objects.remove(under)
    return part,f
GREY=(.215,.220,.232)
def through(acts,joints,far=.03):
    """Poses all the way through the acts a garment is worn in: a new one whenever some joint has moved
    three centimetres, looked at ten times a second. An act may come with the second it ends at. Acts
    that are not made yet are left out."""
    index=json.loads((acts_from/'Acts.json').read_text());rate=index['rate'];made=index['acts'];rest=np.array([joints[b] for b in BONES]);poses=[]
    for act,until in [a if isinstance(a,tuple) else (a,999) for a in acts]:
        last=None
        for x in range(0,min(made[act]['count'],round(until*rate)) if act in made else 0,3):
            m=posed(act,x/rate,joints)[0];at=np.einsum('ijk,ik->ij',m[:,:3,:3],rest)+m[:,:3,3]
            if last is None or np.linalg.norm(at-last,axis=1).max()>far:poses.append(m);last=at
    print('  poses',len(poses),flush=True);return poses
def hung(solid,middle,top,bottom,gaps,rows,cols,off,cling,shape):
    """Points for wool that hangs from the shoulders, row by row and even along the cloth. It is measured
    round an upright line, `middle` at each height, and falls straight from whatever sticks out
    farthest above. `gaps` is how far each front edge lies from the middle of the front, at each height."""
    zs=np.linspace(top(np.zeros(1))[0],bottom,260);turns=np.linspace(-math.pi,math.pi,240,endpoint=False);reach=np.full((260,240),.05);dz=zs[0]-zs[1];mid=middle(zs)
    for i,z in enumerate(zs):
        for j,x in enumerate(turns):
            d=np.array([math.sin(x),math.cos(x),0]);h=solid.ray_cast(Vector((mid[i,0]+d[0]*.8,mid[i,1]+d[1]*.8,z)),Vector(-d),.8)[0]
            if h:reach[i,j]=math.hypot(h.x-mid[i,0],h.y-mid[i,1])
    def fall(r):
        for i in range(1,len(r)):r[i]=np.maximum(r[i],r[i-1]-cling(abs(turns))*dz)
        return r
    r=fall(reach)
    # Heavy wool spans the hollows between arm and back.
    for _ in range(6):
        for step in (5,12,18):r=np.maximum(r,(np.roll(r,step,1)+np.roll(r,-step,1))/2)
    for i in range(16):
        e=np.pad(r,((1,1),(0,0)),'edge');r=(e[:-2]+2*r+e[2:])/4
        if i%4==0:r=(np.roll(r,1,1)+2*r+np.roll(r,-1,1))/4
    r=fall(r)+off;g=np.zeros((rows,cols,3))
    for j,u in enumerate(np.linspace(-1,1,cols)):
        z=np.linspace(top(np.array([u*math.pi]))[0],bottom,400);angle=u*(math.pi-gaps(z,u));low=(zs[0]-z)/(zs[0]-bottom)
        a=(zs[0]-z)/dz;i=np.clip(a.astype(int),0,258);a=a-i;b=(angle+math.pi)/(2*math.pi)*240;n=np.floor(b).astype(int);b=b-n;n%=240;n1=(n+1)%240
        l=(r[i,n]*(1-b)+r[i,n1]*b)*(1-a)+(r[i+1,n]*(1-b)+r[i+1,n1]*b)*a;out_,drop=shape(angle,low);l=l+out_;c=middle(z)
        line=np.column_stack([c[:,0]+l*np.sin(angle),c[:,1]+l*np.cos(angle),z-drop]);long=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
        g[:,j]=np.stack([np.interp(np.linspace(0,long[-1],rows),long,line[:,x]) for x in range(3)],-1)
    return g
def roomy(rest,w,f,p,t,body_w,poses,margin,ring,reach=.06,rounds=12):
    """Lift the cloth, in its rest pose, until nothing beneath it comes through in any of the poses. An arm
    that reaches right out through it may do so: no point goes farther than `reach` at a time."""
    blends=[np.einsum('ij,jkl->ikl',w,m) for m in poses];solids=[tree(skinned(m,body_w,p),t) for m in poses];e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0);rest=rest.copy();inner=np.setdiff1d(np.arange(len(rest)),ring);tight=margin
    for turn_ in range(rounds):
        soft=turn_<rounds-2;margin=tight*(1.35 if soft else 1)
        most=np.zeros(len(rest));push=np.zeros_like(rest)
        for blend,solid in zip(blends,solids):
            c=np.einsum('ikl,il->ik',blend[:,:3],np.column_stack([rest,np.ones(len(rest))]));n=surface_normals(c,f);move=np.zeros_like(c)
            for i,(v,d) in enumerate(zip(c,n)):
                v=Vector(v);d=Vector(d);at,face,_,far=solid.ray_cast(v,d,.12)
                if at is not None and face.dot(d)>.15:move[i]=d*min(far+margin[i],reach if soft else reach/2);continue
                at,face,_,far=solid.find_nearest(v,margin[i])
                if at is not None:
                    far=(v-at).dot(face)
                    if far<margin[i]:move[i]=face*(margin[i]-far)
            size=np.linalg.norm(move,axis=1);on=size>most;most[on]=size[on];push[on]=np.einsum('ikl,ik->il',blend[on][:,:3,:3],move[on])
        print('  through the wool',int((most>margin).sum()),'near',int((most>.001).sum()),'most %.3f'%most.max(),flush=True)
        # Wide and soft, so that it bulges and does not dent. The last times closer to where it must.
        if soft:rest+=2.*relax(e,push,30);rest=relax(e,rest,1,.4);rest=relax(ring,rest,6,.5,fixed=inner)
        else:rest+=1.6*relax(e,push,2);rest=relax(ring,rest,3,.5,fixed=inner)
    return rest
def wool(g,gw,p,t,w,m,poses,under,pinned,others,colour=GREY,margin=.012,stone=None,kept=None):
    """Wool from a grid of points in the pose m: it settles, makes room for every other pose and gets a
    rolled hem all the way round."""
    rows,cols=g.shape[:2];flat,f=grid(g);mid=g.mean((0,1));q=skinned(m,w,p)
    away_=(flat[f].mean(1)-mid)*[1,1,0];n=np.cross(flat[f[:,1]]-flat[f[:,0]],flat[f[:,2]]-flat[f[:,0]])
    if (n*away_).sum()<0:f=f[:,::-1]
    # Even joints from point to point, and no more than four, as in the game.
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0);gw=relax(e,gw,60,fixed=kept);ids=np.argsort(-gw,1)[:,:4];four=np.zeros_like(gw);np.put_along_axis(four,ids,np.take_along_axis(gw,ids,1),1);gw=four/four.sum(1,keepdims=True)
    o=sheet('Wool',flat,f,gw,flat[:,:2]);a=coords(o);near=KDTree(len(a))
    for i,v in enumerate(a):near.insert(Vector(v),i)
    near.balance();here=np.array([near.find(Vector(v))[1] for v in flat]);pin=np.zeros(len(a));pin[here]=pinned.ravel()
    a=drape(o,pin,24,.0,.8,under,mass=.45)[here];bpy.data.objects.remove(o)
    rim=np.r_[np.arange(cols),np.arange(1,rows)*cols+cols-1,(rows-1)*cols+np.arange(cols-2,-1,-1),np.arange(rows-2,0,-1)*cols];ring=np.column_stack([rim,np.roll(rim,-1)]);inner=np.setdiff1d(np.arange(len(a)),rim)
    a=relax(ring,a,8,.5,fixed=inner);a=relax(e,a,3,.5,fixed=rim)
    blend=np.einsum('ij,jkl->ikl',gw,m);rest=np.einsum('ikl,il->ik',np.linalg.inv(blend),np.column_stack([a,np.ones(len(a))]))[:,:3];room=np.full(len(a),margin);room[rim]+=.004
    rest=roomy(rest,gw,f,p,t,w,[m]+poses,room,ring);a=skinned(m,gw,rest)
    if stone is not None:a=stone(a)
    n=surface_normals(a,f);g=a.reshape(rows,cols,3);down=np.concatenate([np.zeros((1,cols)),np.cumsum(np.linalg.norm(np.diff(g,axis=0),axis=2),0)]);across=np.concatenate([np.zeros((rows,1)),np.cumsum(np.linalg.norm(np.diff(g,axis=1),axis=2),1)],1);across-=across[:,cols//2:cols//2+1]
    part=vertices(a,n,gw,CLOTH);part[:,8:10]=np.column_stack([across.ravel(),down.ravel()]);part[:,19]=np.minimum(.08,boundary_distance(a,line_of(a,f)))
    # The hem: the edge rolled over and sewn, as thick as a pencil.
    b=a[rim];turning=np.column_stack([np.arange(len(b)),np.roll(np.arange(len(b)),-1)]);along=unit(relax(turning,unit(np.roll(b,-1,0)-np.roll(b,1,0)),4));up=unit(relax(turning,n[rim],6));up=unit(up-along*(up*along).sum(1,keepdims=True));out_=np.cross(along,up)
    turns=np.linspace(0,2*np.pi,8,endpoint=False);far=np.r_[0,np.cumsum(np.linalg.norm(np.diff(b,axis=0),axis=1))]
    away=(np.cos(turns)[None,:,None]*out_[:,None]+np.sin(turns)[None,:,None]*up[:,None]);v=b[:,None]+away*.0048;v=v.reshape(-1,3);away=away.reshape(-1,3);i=np.arange(len(rim)*8).reshape(-1,8);i1=np.roll(i,-1,0);j=np.roll(i,-1,1);j1=np.roll(i1,-1,1)
    h=np.stack([i,i1,j,i1,j1,j],-1).reshape(-1,3);c=np.cross(v[h[:,1]]-v[h[:,0]],v[h[:,2]]-v[h[:,0]])
    if (c*away[h[:,0]]).sum()<0:h=h[:,::-1]
    roll=vertices(v,away,np.repeat(gw[rim],8,0),CLOTH);roll[:,8:10]=np.column_stack([np.repeat(far,8),np.tile(turns*.0048,len(rim))]);roll[:,19]=.005
    made=np.concatenate([part,roll]);f=np.concatenate([f,h+len(part)]);made[:,10]=WOOL;made[:,16:19]=colour;shade(made,f,others)
    return [(unposed(made,m),f)]
def hanging(g,q,follow,near):
    """The joints of the skin closest to each point of the cloth, blended over a hand's breadth."""
    flat=g.reshape(-1,3);use=np.flatnonzero((follow.sum(1)>.05)&(q[:,2]>flat[:,2].min()-.1)&(q[:,2]<flat[:,2].max()+.1));gw=np.zeros((len(flat),len(BONES)))
    for i in range(0,len(flat),400):
        d=((flat[i:i+400,None]-q[use][None])**2).sum(2);gw[i:i+400]=np.exp(-(d-d.min(1,keepdims=True))/(2*near**2))@follow[use]
    return gw/gw.sum(1,keepdims=True)
def openblanket(p,w,t,joints,k):
    """Sara's blanket in scene 3, drawn back from her left arm so that the wrist is free. From the nape
    its edge crosses the top of the shoulder and falls behind the arm."""
    m=posed('sara.hold',0,joints)[0];q=skinned(m,w,p);place=lambda b:(m[B[b]]@np.append(joints[b],1))[:3];own=lambda *names:w[:,[B[n] for n in names]].sum(1)
    left=own('fore_l','twist_l','hand_l','fingers_l','tips_l');solid=tree(q,t[(left<.35)[t].all(1)&(own('head')<.5)[t].all(1)])
    neck,chest,hips=place('neck'),place('chest'),place('pelvis');elbow=place('fore_l')[2];elbow_=place('fore_r')[2];shoulder=place('upper_l')[2];bottom=joints['calf_l'][2]+.17*k;nape=neck[2]+.030*k
    middle=lambda z:np.column_stack([np.interp(z,[hips[2],chest[2],neck[2]],[x[0] for x in (hips,chest,neck)]),np.interp(z,[hips[2],chest[2],neck[2]],[hips[1],chest[1]-.01*k,neck[1]])])
    top=lambda x:nape-.022*k*smooth(1.2,2.4,abs(x))
    right=lambda z:np.interp(z,[bottom,elbow-.10*k,elbow+.10*k,shoulder-.06*k,shoulder+.03*k,nape],[.52,.47,.43,.37,.42,.74]);left_=lambda z:np.interp(z,[bottom,elbow-.02*k,shoulder-.12*k,shoulder-.03*k,shoulder+.03*k,nape],[1.36,1.52,1.46,1.24,1.08,.95])
    def shape(angle,low):
        warp=angle+.35*np.sin(angle*1.7+.8)+.12*np.sin(angle*4.1)+.10*low*np.sin(angle*3+2);fold=.55*np.maximum(np.sin(warp*6.3+1.1),-.35)+.33*np.sin(warp*10.7+.3+1.5*low)+.18*np.sin(warp*17.+2.)
        return smooth(.10,.70,low)*k*.032*fold*(1-.5*smooth(.9,1.5,angle))+.030*k*low,(.030*np.sin(angle*1.3+.6)+.012*np.sin(angle*3.7))*k*low
    g=hung(solid,middle,top,bottom,lambda z,u:left_(z) if u>0 else right(z),62,108,.014*k,lambda x:0*x,shape)
    # On the shoulders it moves as they do. Below, it hangs from them and follows the trunk.
    follow=w.copy();lower=q[:,2]<shoulder-.10*k
    for s in 'rl':
        follow[:,B['upper_'+s]]+=.5*own(*[b+'_'+s for b in ('fore','twist','hand','fingers','tips')]);follow[:,0]+=.75*own(*[b+'_'+s for b in ('thigh','calf','foot','toes')]);follow[:,B['thigh_'+s]]*=.25
        for b in ('fore','twist','hand','fingers','tips','calf','foot','toes'):follow[:,B[b+'_'+s]]=0
    follow[:,2]+=follow[:,3]+follow[:,4];follow[:,3:5]=0;follow[lower&(own('upper_l')+left>.3)]=0;gw=hanging(g,q,follow,.045*k).reshape(62,108,-1)
    for j,u in enumerate(np.linspace(-1,1,108)):
        from_=np.argmax(g[:,j,2]<shoulder-.10*k+(elbow_-shoulder+.08*k)*(1-smooth(-.42,-.12,u)));x=smooth(0,1,np.linspace(0,1,62-from_))[:,None];gw[from_:,j]=gw[from_,j]*(1-x)+gw[-1,j]*x
    gw=gw.reshape(-1,len(BONES))
    under=sheet('Under',q,t,w,np.zeros((len(q),2)));free=np.repeat(smooth(.16,.55,np.linspace(0,1,62)),108)
    return wool(g,gw,p,t,w,m,through(('sara.watch','sara.hold','sara.thank','sara.names','sara.leave'),joints),[under],1-.85*free,[(q,t)])
def line_of(p,t):
    o=bpy.data.objects.new('Line',bpy.data.meshes.new('Line'));o.data.from_pydata(p.tolist(),[],t.tolist())
    return o

FAN=[]
for j in range(24):
    z=1-(2*j+1)/24;a=j*2.39996323
    FAN.append(Vector((math.cos(a)*math.sqrt(1-z*z),math.sin(a)*math.sqrt(1-z*z),z)))
def shade(a,t,others=()):
    """Soft contact shading: how much of the sky each point sees within a hand's breadth."""
    points=[a[:,:3]]+[p for p,_ in others];faces=[t]
    for (_,f),first in zip(others,np.cumsum([len(p) for p in points])):faces.append(f+first)
    solid=tree(np.concatenate(points),np.concatenate(faces))
    for i,v in enumerate(a):
        normal=Vector(v[4:7]);start=Vector(v[:3])+normal*.0015;hits=0.
        for ray in FAN:
            r=ray+normal
            if r.length<.05:continue
            d=solid.ray_cast(start,r.normalized(),.09)[3]
            if d is not None:hits+=1-.7*d/.09
        v[7]=max(.18,1-hits/24)

def buttons(o,joints,k,colour):
    """The buttoned edge of the shirt, seven buttons and a breast pocket, laid on the finished drape."""
    t_=tree(*mesh_of(o));q=coords(o);w=grouped(o);near=KDTree(len(q))
    for i,v in enumerate(q):near.insert(Vector(v),i)
    near.balance()
    made=[]
    def lay(x,z,lift):
        h=t_.ray_cast(Vector((x,-.6,z)),Vector((0,1,0)),.7)
        return (np.array(h[0])+unit(np.array(h[1])+[0,-.4,0])*lift) if h[0] is not None and h[0].y<joints['chest'][1]-.05*k else None
    def strip(xs,zs,lifts):
        g=[[lay(x,z,l) for x,l in zip(xs,lifts)] for z in zs]
        g=np.array([r for r in g if all(c is not None for c in r)])
        rows,cols=g.shape[:2]
        i=np.arange(rows*cols).reshape(rows,cols)
        f=np.stack([i[:-1,:-1],i[1:,:-1],i[:-1,1:],i[:-1,1:],i[1:,:-1],i[1:,1:]],-1).reshape(-1,3)
        p=g.reshape(-1,3);n=surface_normals(p,f)
        if n[:,1].mean()>0:f=f[:,::-1];n=-n
        return p,n,f
    def add(p,n,f,colour,pattern,hem):
        g=np.array([w[near.find(Vector(v))[1]] for v in p])
        a=vertices(p,n,g,CLOTH);a[:,12:15]=p;a[:,10]=pattern;a[:,16:19]=colour;a[:,19]=hem
        a[:,8]=p[:,0];a[:,9]=-p[:,2]
        made.append((a,f))
    front=[v for v in q if abs(v[0])<.012*k and v[1]<0]
    low=min(v[2] for v in front)+.004*k;high=low+.012*k
    while lay(0,high+.004,0) is not None and high<joints['neck'][2]:high+=.004
    xs=np.array([-.0165,-.0162,-.013,0,.013,.0162,.0165])*k;lifts=np.array([-.001,.0016,.0021,.0021,.0021,.0016,-.001])
    zs=np.linspace(high-.004*k,low+.003*k,58)
    p,n,f=strip(xs,zs,lifts);add(p,n,f,colour,CHECK,np.tile(np.array([0,.0005,.0035,.0165,.0035,.0005,0]),len(p)//7))
    for z in np.linspace(high-.030*k,low+.085*k,6):
        c=lay(0,z,.0021)
        if c is None:continue
        h=t_.ray_cast(Vector((0,-.6,z)),Vector((0,1,0)),.7)[1]
        d=unit(np.array(h[:]));u=unit(np.cross(d,[0,0,1.]));v=np.cross(d,u);ang=np.linspace(0,2*np.pi,10,endpoint=False)
        ring=lambda r,l:c+d*l+r*(np.cos(ang)[:,None]*u+np.sin(ang)[:,None]*v)
        p=np.concatenate([ring(.0058,0),ring(.0056,.0018),ring(.0040,.0014),[c+d*.0012]])
        i=np.arange(10);j=(i+1)%10
        f=np.concatenate([np.stack([i+a,j+a,i+a+10],1) for a in (0,10)]+[np.stack([j+a,j+a+10,i+a+10],1) for a in (0,10)]+[np.stack([i+20,j+20,np.full(10,30)],1)])
        n=surface_normals(p,f)
        if (n@d).mean()<0:f=f[:,::-1];n=-n
        add(p,n,f,(.52,.50,.46),LEATHER,.08)
    # Breast pocket on his left.
    chest=joints['upper_l'][2]-.055*k
    xs=np.concatenate([[.046],np.linspace(.0465,.1275,9),[.128]])*k;zs=np.concatenate([[chest],np.linspace(chest-.0005,chest-.118*k,11),[chest-.1185*k]])
    lifts=np.concatenate([[-.001],np.full(9,.0016),[-.001]])
    p,n,f=strip(xs,zs,lifts)
    x,z=p[:,0],p[:,2]
    hem=np.minimum(np.minimum(abs(x-xs[0]),abs(x-xs[-1])),np.minimum(abs(z-zs[0])*.25,abs(z-zs[-1])))
    add(p,n,f,colour,CHECK,np.minimum(hem,.08))
    return made
def flap(o,joints,k,colour):
    """The flap over the zip of the jacket, with the tape running on across it."""
    t_=tree(*mesh_of(o));q=coords(o);w=grouped(o);near=KDTree(len(q))
    for i,v in enumerate(q):near.insert(Vector(v),i)
    near.balance()
    across=np.linspace(-.036,.036,13)*k
    def front(z):
        hits=[t_.ray_cast(Vector((x,-.6,z)),Vector((0,1,0)),.7)[0] for x in across]
        return np.array([h.y if h else np.nan for h in hits])
    low=q[(abs(q[:,0])<.02*k)&(q[:,1]<0),2].min()+.004*k;high=joints['neck'][2]-.115*k
    zs=np.linspace(low,high,64);y=np.array([front(z) for z in zs])
    # Where the fronts part the flap goes straight on from one to the other.
    y=np.minimum(y,np.nanmin(y,axis=1)[:,None]+.006*k);y=np.where(np.isnan(y),np.nanmin(y,axis=1)[:,None],y)
    raw=y.copy()
    for _ in range(5):y[1:-1]=(y[:-2]+2*y[1:-1]+y[2:])/4;y[:,1:-1]=(y[:,:-2]+2*y[:,1:-1]+y[:,2:])/4
    y=np.minimum(y,raw)
    top=joints['upper_l'][2];half=.025*k;tape=[(top-.40*k-half,top-.40*k+half),(top-.23*k-half,top-.23*k+half)]
    cuts=[low,*tape[0],*tape[1],high];made=[]
    xs=np.array([-.0295,-.029,-.026,-.013,0,.013,.026,.029,.0295])*k;lifts=np.array([-.002,.0045,.0060,.0064,.0064,.0064,.0060,.0045,-.002])
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        rows=max(2,int((b-a)/.012));z=np.linspace(a,b,rows+1)
        g=np.array([[[x,np.interp(x,across,[np.interp(h,zs,c) for c in y.T])-l,h] for x,l in zip(xs,lifts)] for h in z])
        if i==len(cuts)-2:g=np.concatenate([g,(g[-1]+[0,.006,.0005])[None]])
        r,c=g.shape[:2];j=np.arange(r*c).reshape(r,c)
        f=np.stack([j[:-1,:-1],j[:-1,1:],j[1:,:-1],j[:-1,1:],j[1:,1:],j[1:,:-1]],-1).reshape(-1,3)
        p=g.reshape(-1,3);n=surface_normals(p,f)
        if n[:,1].mean()>0:f=f[:,::-1];n=-n
        v=vertices(p,n,np.array([w[near.find(Vector(x))[1]] for x in p]),CLOTH)
        v[:,12:15]=p;v[:,8]=p[:,0];v[:,9]=-p[:,2];v[:,10]=VISIBLE;v[:,11]=i%2;v[:,16:19]=colour
        v[:,19]=np.tile(np.minimum(.08,np.array([0,.0005,.0035,.0165,.03,.0165,.0035,.0005,0])),r)
        made.append((v,f))
    return made
def cords(o,joints,k,colour):
    """The drawstring of a pair of swimming shorts, tied and hanging."""
    t_=tree(*mesh_of(o));q=coords(o);front=q[(abs(q[:,0])<.02*k)&(q[:,1]<joints['pelvis'][1])];top=front[:,2].max()-.014*k
    # It moves with the cloth it lies on.
    g=grouped(o);cloth_=KDTree(len(q))
    for i,v in enumerate(q):cloth_.insert(Vector(v),i)
    cloth_.balance()
    made=[]
    for s,length,bow in ((-1,.075,.010),(1,.092,.014)):
        u=np.linspace(0,1,12)
        x=s*(.003+bow*np.sin(u*2.2)+.003*np.sin(u*8))*k;z=top-length*k*u
        line=[]
        for a,b in zip(x,z):
            h=t_.ray_cast(Vector((a,-.6,b)),Vector((0,1,0)),.8)[0]
            line.append([a,(h.y if h else -.1)-.0022,b])
        line=np.array(line)
        d=unit(np.gradient(line,axis=0));u_=unit(np.cross(d,[0,-1.,.02]));v_=np.cross(d,u_)
        a=np.linspace(0,2*np.pi,6,endpoint=False)
        p=(line[:,None]+.0018*(u_[:,None]*np.cos(a)[None,:,None]+v_[:,None]*np.sin(a)[None,:,None])).reshape(-1,3)
        i=np.arange(12*6).reshape(12,6);j=np.roll(i,-1,1)
        f=np.stack([i[:-1],j[:-1],i[1:],j[:-1],j[1:],i[1:]],-1).reshape(-1,3)
        n=unit(p-np.repeat(line,6,0));v=vertices(p,n,np.repeat([np.mean([g[i] for _,i,_ in cloth_.find_n(Vector(x),6)],0) for x in line],6,0),CLOTH)
        v[:,10]=WEAVE;v[:,12:15]=p;v[:,16:19]=colour;v[:,19]=.08;v[:,7]=.9;v[:,8]=np.tile(a*.0018,12);v[:,9]=np.repeat(-line[:,2],6)
        made.append((v,f))
    return made
def mesh_of(o):
    m=o.data;m.calc_loop_triangles()
    t=np.empty(3*len(m.loop_triangles),dtype=int);m.loop_triangles.foreach_get('vertices',t)
    return coords(o),t.reshape(-1,3)

# Loose pieces: straps, belts, pockets, letters and things in the hand.
def dresser(o):
    """Finds what a loose piece moves with: the joints of the cloth right beneath it."""
    q=coords(o);g=grouped(o);near=KDTree(len(q))
    for i,v in enumerate(q):near.insert(Vector(v),i)
    near.balance()
    return lambda p:np.array([np.mean([g[i] for _,i,_ in near.find_n(Vector(v),5)],0) for v in p])
def piece(p,f,w,colour,pattern=WEAVE,hem=.08,band=0,st=None,n=None):
    """Points and outward triangles as vertices. The joints are one name, an array or a dresser."""
    if isinstance(w,str):w=np.tile(np.eye(len(BONES))[B[w]],(len(p),1))
    elif callable(w):w=w(p)
    a=vertices(p,surface_normals(p,f) if n is None else n,w,CLOTH)
    a[:,8:10]=np.column_stack([p[:,0]+.7*p[:,1],-p[:,2]]) if st is None else st
    a[:,10]=pattern;a[:,11]=band;a[:,12:15]=p;a[:,16:19]=colour;a[:,19]=hem
    return a,f
def grid(g,closed=False):
    """Triangles over a grid of points. The second axis may go round."""
    r,c=g.shape[:2];i=np.arange(r*c).reshape(r,c)
    a=i if closed else i[:,:-1];b=np.roll(i,-1,1) if closed else i[:,1:]
    return g.reshape(-1,3),np.stack([a[:-1],b[:-1],a[1:],b[:-1],b[1:],a[1:]],-1).reshape(-1,3)
def facing(p,f,away):
    """Turn the triangles so that they look away from a point, or along a direction for each."""
    n=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);c=p[f].mean(1)
    return f[:,::-1] if (n*away(c)).sum()<0 else f
def even(path,step):
    path=np.asarray(path,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    u=np.linspace(0,d[-1],max(3,int(round(d[-1]/step))+1))
    return np.column_stack([np.interp(u,d,x) for x in path.T]),u
def ribbon(path,width,surface,lift=.0022,step=.012,snug=1.,steady=2):
    """A flat band that lies on whatever is beneath it. Points, triangles and texture places."""
    path,u=even(path,step);hit=[surface.find_nearest(Vector(v)) for v in path]
    n=np.array([h[1][:] for h in hit]);path=path+(np.array([h[0][:] for h in hit])-path)*snug
    for _ in range(4):n[1:-1]=unit(n[:-2]+2*n[1:-1]+n[2:])
    for _ in range(steady):path[1:-1]=(path[:-2]+2*path[1:-1]+path[2:])/4
    side=unit(np.cross(n,np.gradient(path,axis=0)));xs=np.array([-.505,-.49,-.25,0,.25,.49,.505])*width;rise=np.array([-.3,1,1,1,1,1,-.3])*lift
    g=path[:,None]+side[:,None]*xs[None,:,None]
    if snug:
        for i in range(len(g)):
            for j in range(len(xs)):
                at,m,_,_=surface.find_nearest(Vector(g[i,j]+n[i]*.012))
                if at is not None:g[i,j]+=(np.array(at)+n[i]*0-g[i,j])*snug
    for _ in range(2):g[1:-1]=(g[:-2]+2*g[1:-1]+g[2:])/4
    g+=n[:,None]*rise[None,:,None]
    p,f=grid(g);f=facing(p,f,lambda c:n[np.minimum((np.arange(len(c))//(2*(len(xs)-1))),len(n)-1)])
    return p,f,np.column_stack([np.tile(xs,len(path)),np.repeat(u,len(xs))]),np.tile(np.minimum(.08,.5*width-abs(xs)).clip(0),len(path))
def cord(path,radius,sides=7,step=.01):
    path,u=even(path,step);d=unit(np.gradient(path,axis=0));a=unit(np.cross(d,[.21,.13,.97]));b=np.cross(d,a);turns=np.linspace(0,2*np.pi,sides,endpoint=False)
    r=np.interp(np.linspace(0,1,len(path)),np.linspace(0,1,len(np.atleast_1d(radius))),np.atleast_1d(radius))
    g=path[:,None]+r[:,None,None]*(a[:,None]*np.cos(turns)[None,:,None]+b[:,None]*np.sin(turns)[None,:,None])
    p,f=grid(g,True);k=len(p);p=np.concatenate([p,path[[0,-1]]]);i=np.arange(sides);j=(i+1)%sides;m=k-sides
    f=np.concatenate([f,np.stack([i,j,np.full(sides,k)],1)[:,::-1],np.stack([i+m,j+m,np.full(sides,k+1)],1)])
    along=np.concatenate([path[np.minimum(np.arange((len(path)-1)*sides*2)//(2*sides),len(path)-1)],np.repeat(path[[0,-1]]-d[[0,-1]]*[[-1],[1]]*.01,sides,0)])
    return p,facing(p,f,lambda c:c-along)
def brick(size,bevel=.004,steps=2,frame=np.eye(3),at=(0,0,0)):
    """A box with rounded edges. The columns of the frame are its own axes."""
    b=bmesh.new();bmesh.ops.create_cube(b,size=1.)
    for v in b.verts:v.co=Vector(np.array(v.co)*size)
    bmesh.ops.bevel(b,geom=b.edges[:],offset=min(bevel,.45*min(size)),segments=steps,profile=.5,affect='EDGES')
    bmesh.ops.triangulate(b,faces=b.faces[:]);b.verts.index_update()
    p=np.array([v.co[:] for v in b.verts]);f=np.array([[v.index for v in t.verts] for t in b.faces]);b.free()
    n=np.sign(p)*np.maximum(0,abs(p)-(np.array(size)/2-bevel));n=unit(n+1e-6*np.sign(p))
    p=p@np.asarray(frame).T+at;f=facing(p,f,lambda c:c-np.asarray(at))
    return p,f,n@np.asarray(frame).T
def turned(profile,sides,frame,at):
    """A body of revolution: pairs of radius and height along the third axis of the frame."""
    a=np.linspace(0,2*np.pi,sides,endpoint=False);profile=np.asarray(profile,float)
    g=np.stack([profile[:,:1]*np.cos(a),profile[:,:1]*np.sin(a),np.repeat(profile[:,1:],sides,1)],-1)@np.asarray(frame).T+at
    p,f=grid(g,True);middle=np.asarray(at)+np.outer(profile[:,1],np.asarray(frame)[:,2])
    # The sides of a profile that runs from the bottom to the top look away from the axis.
    n=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);out_=p[f].mean(1)-np.repeat(middle[:-1],2*sides,0).reshape(-1,3);out_=out_-(out_@np.asarray(frame)[:,2])[:,None]*np.asarray(frame)[:,2]
    return p,f[:,::-1] if (n*out_).sum()<0 else f
def round_the(z,solid,axis,columns=72,height=.02,span=(-math.pi,math.pi),far=.6):
    """How far a body reaches from an axis at one height, as a band drawn round it would lie."""
    a=np.linspace(*span,columns,endpoint=abs(span[1]-span[0]-2*math.pi)>1e-6);r=np.zeros(columns)
    for i,x in enumerate(a):
        d=np.array([math.sin(x),-math.cos(x),0])
        for dz in (-height,0,height):
            h=solid.ray_cast(Vector((axis[0]+d[0]*far,axis[1]+d[1]*far,z+dz)),Vector(-d),far)[0]
            if h:r[i]=max(r[i],math.hypot(h.x-axis[0],h.y-axis[1]))
    p=r[:,None]*np.column_stack([np.sin(a),-np.cos(a)])
    for _ in range(3):
        # A tight band spans hollows.
        for step in (1,2,4,7):
            m=(np.roll(p,step,0)+np.roll(p,-step,0))/2;q=np.linalg.norm(m,axis=1);r_=np.linalg.norm(p,axis=1);p*=np.maximum(1,q/np.maximum(r_,1e-6))[:,None]
    r=np.linalg.norm(p,axis=1)
    for _ in range(2):r=np.maximum(r,(np.roll(r,1)+np.roll(r,-1))/2)
    return a,r
def lettering(text,height,across,middle,direction,surface,lift=.0014,weight=.022,shear=(0,0)):
    """A word laid on cloth, in metres. `across` runs along the line and `direction` into the cloth."""
    c=bpy.data.curves.new('Word','FONT');c.body=text;c.align_x='CENTER';c.align_y='CENTER';c.resolution_u=4;c.dimensions='2D';c.fill_mode='BOTH';c.offset=weight;c.space_character=1.10
    o=bpy.data.objects.new('Word',c);scene.collection.objects.link(o);bpy.context.view_layer.update()
    m=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    b=bmesh.new();b.from_mesh(m);bmesh.ops.triangulate(b,faces=b.faces[:]);bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-4)
    bmesh.ops.dissolve_limit(b,angle_limit=.02,verts=b.verts[:],edges=b.edges[:]);bmesh.ops.triangulate(b,faces=b.faces[:])
    tall=np.ptp([v.co.y for v in b.verts]);k=height/tall
    for _ in range(3):
        long=[e for e in b.edges if e.calc_length()*k>.012]
        if not long:break
        bmesh.ops.subdivide_edges(b,edges=long,cuts=1);bmesh.ops.triangulate(b,faces=b.faces[:])
    b.verts.index_update();q=np.array([v.co[:2] for v in b.verts])*k;f=np.array([[v.index for v in t.verts] for t in b.faces]);b.free();bpy.data.objects.remove(o)
    q-=(q.min(0)+q.max(0))/2;across,direction=unit(np.array(across,float)),unit(np.array(direction,float));up=np.array([0,0,1.])
    p=[];n=[]
    for x,y in q:
        at=np.asarray(middle,float)+across*x+up*y;h=surface.ray_cast(Vector(at-direction*.3),Vector(direction),.6)
        p.append(np.array(h[0]) if h[0] is not None else at);n.append(np.array(h[1]) if h[0] is not None else -direction)
    n=unit(np.array(n)-direction*.6);p=np.array(p)+n*lift
    return p,facing(p,f,lambda c:-direction+0*c),n

def bent(x,limit):
    """Bridge hollows along the first axis the way taut cloth does."""
    for _ in range(8):
        for s in limit:
            if len(x)>2*s:x[s:-s]=np.maximum(x[s:-s],(x[2*s:]+x[:-2*s])/2)
    return x
def apron(q,t,w,arms,joints,k,settings,skin,below):
    """A bib apron: a sheet from the chest to the calves, a loop round the neck, strings and a bow."""
    solid=tree(q,t[arms[t].max(1)<.35]);axis=np.array([0,joints['spine'][1]-.01*k])
    top=joints['upper_l'][2]-.105*k;waist=joints['spine'][2]+.085*k;bottom=joints['calf_l'][2]-.10*k;rows,cols=48,45
    z=np.r_[np.linspace(top,waist-.05*k,22)[:-1],np.linspace(waist-.05*k,bottom,rows-21)]
    skirt=smooth(waist+.075*k,waist-.015*k,z)[:,None];u=np.linspace(-1,1,cols)[None]
    half=(.116+.030*smooth(top,waist+.08*k,z))[:,None]*k;fall=smooth(waist,bottom,z)[:,None]
    angle=u*(np.arcsin(np.minimum(.95,half/(.205*k)))*(1-skirt)+(1.28+.10*fall)*skirt)
    r=np.zeros((rows,cols))
    for i in range(rows):
        for j in range(cols):
            d=np.array([math.sin(angle[i,j]),-math.cos(angle[i,j]),0])
            h=solid.ray_cast(Vector((axis[0]+d[0]*.8,axis[1]+d[1]*.8,z[i])),Vector(-d),.8)[0]
            r[i,j]=math.hypot(h.x-axis[0],h.y-axis[1]) if h else np.nan
    for i in range(rows):r[i]=np.where(np.isnan(r[i]),np.nanmin(r[i]) if np.isfinite(r[i]).any() else np.nan,r[i])
    for i in range(1,rows):r[i]=np.where(np.isnan(r[i]),r[i-1],r[i])
    # The cloth hangs from the chest to the stomach and from there straight down.
    close=r.copy()
    for _ in range(4):e=np.pad(close,1,'edge');close=(e[1:-1,1:-1]*2+e[:-2,1:-1]+e[2:,1:-1]+e[1:-1,:-2]+e[1:-1,2:])/6
    r=bent(r,(1,2,4,7,11));r=bent(r.T,(1,2,4,8)).T;low=z<waist;r[low]=np.maximum.accumulate(r[low],axis=0)
    for _ in range(3):e=np.pad(r,1,'edge');r=np.maximum(r,(e[1:-1,1:-1]*2+e[:-2,1:-1]+e[2:,1:-1]+e[1:-1,:-2]+e[1:-1,2:])/6)
    # Its sides are drawn in to the hips by the strings.
    r=r+(close-r)*smooth(.70,1.,abs(u))*skirt*(1-.75*fall)
    warp=angle+.22*np.sin(angle*1.9+.7)
    r=r+(.009-.003*skirt)*k+fall*k*(.019*np.sin(warp*5.3+.5)+.012*np.sin(warp*9.1+2.)+.010)+.004*k*fall*np.sin(angle*3+z[:,None]*21)
    g=np.stack([axis[0]+r*np.sin(angle),axis[1]-r*np.cos(angle),np.repeat(z[:,None],cols,1)],-1)
    # The strings draw the corners up a little, and the hem hangs lower in the middle.
    g[...,2]+=.018*k*skirt*(1-fall)*abs(u)**3+.012*k*fall*u*u
    flat,f=grid(g);f=facing(flat,f,lambda c:c-np.array([0,axis[1],0])*[1,1,0]-c*[0,0,1])
    down=np.r_[np.zeros((1,cols)),np.cumsum(np.linalg.norm(np.diff(g,axis=0),axis=2),0)];across=np.c_[np.zeros((rows,1)),np.cumsum(np.linalg.norm(np.diff(g,axis=1),axis=2),1)];across-=across[:,cols//2:cols//2+1]
    follow=w.copy()
    for s in 'rl':
        for b in ('clavicle','upper','fore','twist','hand','fingers','tips'):follow[:,2]+=follow[:,B[b+'_'+s]];follow[:,B[b+'_'+s]]=0
        for b in ('calf','foot','toes'):follow[:,B['thigh_'+s]]+=.35*follow[:,B[b+'_'+s]];follow[:,0]+=.65*follow[:,B[b+'_'+s]];follow[:,B[b+'_'+s]]=0
        # A skirt goes only part of the way with each leg.
        follow[:,0]+=.40*follow[:,B['thigh_'+s]];follow[:,B['thigh_'+s]]*=.60
    use=np.flatnonzero((arms<.3)&(q[:,2]>bottom-.1)&(q[:,2]<top+.12));gw=np.zeros((len(flat),len(BONES)))
    for s in range(0,len(flat),400):
        d=((flat[s:s+400,None]-q[use][None])**2).sum(2);d=np.exp(-(d-d.min(1,keepdims=True))/(2*(.05*k)**2));gw[s:s+400]=d@follow[use]
    gw/=gw.sum(1,keepdims=True)
    o=sheet('Apron',flat,f,gw,np.column_stack([across.ravel(),down.ravel()]));a=coords(o)
    near=KDTree(len(flat))
    for i,v in enumerate(flat):near.insert(Vector(v),i)
    near.balance();was=np.array([near.find(Vector(v))[1] for v in a])
    pin=np.maximum(np.repeat(smooth(.05*k,.0,top-z),cols),(np.repeat(1-smooth(.02*k,.06*k,abs(z-waist)),cols))*(abs(np.tile(u[0],rows))>.72))[was]
    put(o,drape(o,np.clip(pin+.12,0,1),24,.004,.55,[skin],mass=.30))
    # What still lies too close is moved straight out, and all round it with it, so that no dents show.
    a=pressed(o,2);e=edges(o);out_=unit((a-[0,axis[1],0])*[1,1,0]);r=np.linalg.norm((a-[0,axis[1],0])[:,:2],axis=1);need=np.zeros(len(a))
    for surface,room in ((solid,.0075),(tree(*mesh_of(below)),.0055)):
        for i,(v,d) in enumerate(zip(a,out_)):
            h=surface.ray_cast(Vector(v+d*.045),Vector(-d),.2)[0]
            if h:need[i]=max(need[i],math.hypot(h.x,h.y-axis[1])+room-r[i])
    for _ in range(10):need=np.maximum(need,relax(e,need[:,None],1)[:,0])
    put(o,a+out_*relax(e,need[:,None],2)[:,:1])
    v,f=cloth(o,settings['pattern'],settings['colour'],rim=.0016)
    on=tree(*mesh_of(o));own=dresser(o);both=dresser(below);under=below_tree=tree(*mesh_of(below));made=[];colour=np.array(settings['colour'])
    a=coords(o);corner=lambda s:a[np.argmax(a[:,2]*1.+s*a[:,0]*.35)]
    waistline=lambda s:a[np.argmin(np.linalg.norm(a-[s*.5,axis[1]+.12,waist],axis=1))]
    # The loop goes up over both shoulders and under the collar.
    n_=joints['neck']
    for s in (1,-1):
        c=corner(s);p,f_,st,hem=ribbon([c+[-s*.012*k,-.002,-.040*k],c+[-s*.010*k,0,0],[s*.098*k,c[1]*.75-.02*k,c[2]+.055*k],[s*.078*k,-.055*k,n_[2]-.040*k],[s*.070*k,-.030*k,n_[2]-.016*k]],.022*k,under,.0042)
        made.append(piece(p,f_,both,colour*1.05,st=st,hem=hem))
    # Strings round the back, and the bow.
    ends=[waistline(s) for s in (1,-1)];back=axis[1]+.5
    ring=[]
    for x in np.linspace(math.atan2(ends[0][0],-(ends[0][1]-axis[1]))-.10,2*math.pi-math.atan2(ends[0][0],-(ends[0][1]-axis[1]))+.10,40):
        d=np.array([math.sin(x),-math.cos(x),0]);h=solid.ray_cast(Vector((axis[0]+d[0]*.8,axis[1]+d[1]*.8,ends[0][2]*.5+ends[1][2]*.5)),Vector(-d),.8)[0]
        ring.append(h[:] if h else ring[-1])
    p,f_,st,hem=ribbon(ring,.020*k,under,.0045);made.append(piece(p,f_,both,colour*1.05,st=st,hem=hem))
    knot=np.array(ring[len(ring)//2]);h=under.find_nearest(Vector(knot));knot=np.array(h[0]);out_=np.array([0,1.,0])
    p,f_,n=brick((.026*k,.013,.022*k),.006,2,at=knot+out_*.010);made.append(piece(p,f_,both,colour,n=n))
    for s in (1,-1):
        turn_=np.linspace(0,1,15);bow=np.stack([s*k*(.010+.062*np.sin(np.pi*turn_)**.8),.012+.012*np.sin(2*np.pi*turn_),k*(-.030*np.sin(np.pi*turn_)-.012*np.sin(2*np.pi*turn_)*1.+.002)],-1)+knot
        tail=np.stack([s*k*(.006+.030*turn_+.006*np.sin(turn_*5+s)),.013+.004*np.sin(turn_*7),-k*(.012+(.20 if s>0 else .17)*turn_)],-1)+knot
        for line in (bow,tail):
            g_=np.array([[c_+[x*(.30 if line is bow else 1.)*(1 if line is tail else 1),0,x*(1. if line is bow else .1)] for x in np.linspace(-.009,.009,3)*k] for c_ in line])
            if line is tail:g_[...,1]=np.maximum(g_[...,1],np.array([[ (lambda h:h[0].y+.009 if h[0] is not None else -1)(under.ray_cast(Vector((x_[0],.6,x_[2])),Vector((0,-1,0)),.8)) for x_ in r_] for r_ in g_]))
            p,f_=grid(g_);f_=facing(p,f_,lambda c:out_+0*c);w_=np.tile(both(knot[None]),(len(p),1));made+=[piece(p,f_,w_,colour*1.05),piece(p,f_[:,::-1],w_,colour*.9)]
    # A wide pocket across the front, sewn down the middle.
    xs=np.concatenate([[-.135],np.linspace(-.1345,.1345,19),[.135]])*k;zs=waist-.10*k-np.concatenate([[0],np.linspace(.0005,.165*k,10),[.1655*k]])
    def front(x,z_):
        h=on.ray_cast(Vector((x,-.8,z_)),Vector((0,1,0)),.9);return np.array(h[0]) if h[0] is not None else None
    g_=np.array([[front(x,z_) for x in xs] for z_ in zs]);lift=np.full(g_.shape[:2],.0030);lift[[0,-1]]=-.001;lift[:,[0,-1]]=-.001;lift[1]=.0065;lift[2]=.0050
    g_[...,1]-=lift;p,f_=grid(g_);f_=facing(p,f_,lambda c:np.array([0,-1.,0])+0*c)
    x,z_=p[:,0],p[:,2];hem=np.minimum(np.minimum(abs(abs(x)-.135*k),np.repeat(abs(zs-zs[0]),len(xs))*.45),np.minimum(np.repeat(abs(zs-zs[-1]),len(xs)),abs(x)+.0118))
    made.append(piece(p,f_,own,colour*1.03,hem=np.minimum(.08,hem),st=np.column_stack([x,-z_])))
    return v,f,o,made
def rolls(o,joints,k,colour,pattern):
    """Shirt sleeves turned up twice above the elbow."""
    q=coords(o);solid=tree(*mesh_of(o));own=dresser(o);made=[]
    for s in 'rl':
        a,b=joints['upper_'+s],joints['fore_'+s];d=unit(b-a);length=np.linalg.norm(b-a);u=unit(np.cross(d,[0,1.,0]));v=np.cross(d,u)
        rim=q[np.unique(boundary(o))];end=np.max([(x-a)@d for x in rim if x[0]*a[0]>0 and np.linalg.norm(np.cross(x-a,d))<.10*k and (x-a)@d>.4*length and (x-a)@d<1.2*length])
        turns=np.linspace(0,2*np.pi,44,endpoint=False);r=np.zeros((4,44))
        for i,l in enumerate(np.linspace(end-.052*k,end-.006*k,4)):
            for j,x in enumerate(turns):
                y=np.cos(x)*u+np.sin(x)*v;h=solid.ray_cast(Vector(a+d*l+y*.13),Vector(-y),.13)[0]
                r[i,j]=np.linalg.norm(np.array(h)-a-d*l) if h else np.nan
        r=np.nanmax(r,0);r=np.where(np.isnan(r),np.nanmedian(r),r)
        for _ in range(3):r=np.maximum(r,(np.roll(r,1)+np.roll(r,-1)+np.roll(r,3)+np.roll(r,-3))/4)
        for _ in range(2):r=(np.roll(r,1)+2*r+np.roll(r,-1))/4
        wave=.0016*np.sin(turns*3+1)+.0010*np.sin(turns*7)
        # Seen in section: up on the outside from the lower edge, and in again at the top.
        section=[(-.012,-.0060),(-.004,-.0035),(.002,.0020),(.001,.0062),(-.008,.0076),(-.026,.0070),(-.0265,.0040),(-.030,.0052),(-.047,.0046),(-.0500,.0030),(-.0505,-.0010)]
        g=np.array([a+d*(end+z*k+wave[:,None]*(.4+.6*(z<-.02)))+(r+lift+.003)[:,None]*(np.cos(turns)[:,None]*u+np.sin(turns)[:,None]*v) for z,lift in section])
        p,f=grid(g,True);middle=a+d*(end-.02*k);f=facing(p,f,lambda c:c-middle-((c-middle)@d)[:,None]*d)
        st=np.column_stack([np.tile(turns*r.mean(),len(section)),np.repeat([z for z,_ in section],44)]);hem=np.repeat([.08,.08,.0,.004,.012,.03,.0,.004,.02,.0,.0],44)
        flat=own(p);g_=relax(np.array([[i,(i//44)*44+(i+1)%44] for i in range(len(p))]),flat,14);made.append(piece(p,f,g_/g_.sum(1,keepdims=True),colour,pattern,hem=hem,st=st))
    return made
def belt(z,width,thick,solid,axis,own,colour,pattern=LEATHER,columns=88,wide=0):
    """A belt all the way round, with rounded edges."""
    a,r=round_the(z,solid,axis,columns,width*.4)
    section=[(-.5,-.004),(-.5,.35*thick),(-.42,thick),(.42,thick),(.5,.35*thick),(.5,-.004)]
    g=np.array([np.column_stack([axis[0]+(r+wide+l)*np.sin(a),axis[1]-(r+wide+l)*np.cos(a),np.full(len(a),z+h*width)]) for h,l in section])
    p,f=grid(g,True);f=facing(p,f,lambda c:(c-[axis[0],axis[1],0])*[1,1,0])
    at=lambda x,out_=0:np.array([axis[0]+(np.interp(x,a,r)+wide+out_)*math.sin(x),axis[1]-(np.interp(x,a,r)+wide+out_)*math.cos(x),z])
    def frame(x):
        d=at(x+.12)-at(x-.12);side=unit(d);return np.column_stack([side,[0,0,1.],np.cross(side,[0,0,1.])])
    return piece(p,f,own,colour,pattern,hem=.08),at,frame
def drysuit(q,t,w,joints,k,settings,skin,follow):
    """A suit in one piece from the neck to the ankles, loose, with black seals and patches."""
    top=joints['neck'][2]+.052*k;knee=joints['calf_l'];wrist=lambda p:np.max([((p-joints['fore_'+s])@(joints['hand_'+s]-joints['fore_'+s]))/((joints['hand_'+s]-joints['fore_'+s])**2).sum()-9*(p[:,0]*joints['fore_'+s][0]<0)-9*(abs(p[:,0])<abs(joints['fore_'+s][0])) for s in 'rl'],0)
    data=np.concatenate([q,w],1);use=(q[:,2]<top+.05)&(q[:,2]>.02);f=t[use[t].all(1)]
    for field in (lambda p:top-p[:,2]+.45*(p[:,1]-joints['neck'][1])*(p[:,2]>top-.1),lambda p:(1.02-wrist(p))*.25,lambda p:p[:,2]-.105*k):
        data,f,d=slice_at(data,f,field(data[:,:3]));data,f=compact(data,f[d[f].min(1)>=0])
    o=sheet('Drysuit',data[:,:3],f,data[:,3:30],np.zeros((len(data),2)),quads=False)
    b=bmesh.new();b.from_mesh(o.data);rim={v for e in b.edges if len(e.link_faces)<2 for v in e.verts}
    bmesh.ops.remove_doubles(b,verts=[v for v in b.verts if v not in rim],dist=.0125*k)
    bmesh.ops.subdivide_edges(b,edges=[e for e in b.edges if e.calc_length()>.024*k],cuts=1);bmesh.ops.triangulate(b,faces=b.faces[:]);b.to_mesh(o.data);b.free()
    for x in o.data.polygons:x.use_smooth=True
    p,f=mesh_of(o);st=flatten(p,f,grouped(o),joints)
    loops=np.empty(len(o.data.loops),dtype=int);o.data.loops.foreach_get('vertex_index',loops);o.data.uv_layers.active.data.foreach_set('uv',st[loops].astype('f').ravel())
    form=tree(q,t);e=edges(o);rim=np.unique(boundary(o));away=boundary_distance(p,o)
    a=p+normals(o)*(.004+.021*smooth(.01,.11,away))[:,None]*k;a=clear(relax(e,a,22,.5,fixed=rim),form,.008);put(o,a)
    put(o,drape(o,1-smooth(.004,.05*k,away),26,.075,.05,[skin]));put(o,clear(pressed(o,1),form,.005))
    arms=[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand')]
    g=relax(edges(o),follow(coords(o),relax(edges(o),grouped(o),2)[:,arms].sum(1)>.5),3)
    for j in range(len(BONES)):
        o.vertex_groups[j].remove(list(range(len(g))))
        for i in np.flatnonzero(g[:,j]>.004):o.vertex_groups[j].add([int(i)],float(g[i,j]),'REPLACE')
    black=(.014,.014,.015);chest=joints['upper_l'][2];leg=lambda p:np.max([np.min([.060*k-abs(p[:,0]-joints['calf_'+s][0]),.098*k-abs(p[:,2]-joints['calf_'+s][2]),(.148*k-abs(p[:,0]-joints['calf_'+s][0])-abs(p[:,2]-joints['calf_'+s][2]))*.7,joints['calf_'+s][1]-.012*k-p[:,1]],0) for s in 'rl'],0)
    limb=lambda a,b,at,names,half=.024*k:lambda p,w:np.max([np.where(w[:,[B[x+'_'+s] for x in names]].sum(1)>.5,half-abs((p-joints[a+'_'+s])@unit(joints[b+'_'+s]-joints[a+'_'+s])-at*np.linalg.norm(joints[b+'_'+s]-joints[a+'_'+s])),-1.) for s in 'rl'],0)
    trunk=lambda p,w:np.where(w[:,arms].sum(1)<.5,.024*k-abs(p[:,2]-chest+.225*k),-1.)
    def zip_(p,w):
        # From one shoulder to the other hip.
        a,b=np.array([-.112*k,chest-.070*k]),np.array([.090*k,chest-.340*k]);d=unit(b-a);q=p[:,[0,2]]-a;u=q@d
        return np.where((p[:,1]<joints['chest'][1])&(w[:,arms].sum(1)<.5),np.minimum(.0125*k-abs(q[:,0]*d[1]-q[:,1]*d[0]),np.minimum(u,np.linalg.norm(b-a)-u)),-1.)
    v,f=cloth(o,settings['pattern'],settings['colour'],bands=[trunk,limb('upper','fore',.60,('upper',)),limb('calf','foot',.42,('calf','foot'))],
        trims=[(lambda p,w:p[:,2]-joints['neck'][2]+.030*k-.25*abs(p[:,0]),black,LEATHER),(lambda p,w:(wrist(p)-.80)*.25,black,LEATHER),(lambda p,w:.185*k-p[:,2],black,LEATHER),
               (lambda p,w:leg(p),black,SWIM),(zip_,black,LEATHER)])
    return v,f,o,[]
def helmet(joints,k,skull,colour):
    """A rescue helmet: a shell over the head, cut out round the ears, with a chin strap."""
    c=joints['head']+np.array([0,-.004,.088])*k;rows,cols=26,56;turns=np.linspace(-np.pi,np.pi,cols,endpoint=False)
    lower=lambda a:np.interp(abs(a),[0,.55,1.05,1.45,1.95,2.4,np.pi],[.020,.012,-.010,-.012,-.046,-.052,-.054])*k
    r=np.zeros((rows,cols));tilt=np.zeros((rows,cols))
    for j,a in enumerate(turns):
        low=math.asin(np.clip(lower(a)/(.118*k),-1,1))
        for i,l in enumerate(np.linspace(low,math.pi/2,rows)):
            tilt[i,j]=l;d=np.array([math.sin(a)*math.cos(l),-math.cos(a)*math.cos(l),math.sin(l)])
            h=skull.ray_cast(Vector(c+d*.3),Vector(-d),.3)[0];r[i,j]=np.linalg.norm(np.array(h)-c) if h else np.nan
    r=np.where(np.isnan(r),np.nanmedian(r),r)
    for _ in range(30):e=np.pad(np.pad(r,((0,0),(1,1)),'wrap'),((1,1),(0,0)),'edge');r=(e[1:-1,1:-1]*2+e[:-2,1:-1]+e[2:,1:-1]+e[1:-1,:-2]+e[1:-1,2:])/6
    r=np.maximum(r,.098*k)+.021*k;r[-1]=r[-1].mean()
    # Three ridges from front to back, and a slight brim.
    x=np.sin(turns)[None]*np.cos(tilt);r+=.0065*k*(np.exp(-(x/.10)**4)+np.exp(-((abs(x)-.44)/.09)**4))*smooth(.42,.62,tilt)
    r+=(.005+.017*smooth(1.25,.55,abs(turns))[None])*k*smooth(.13,0,np.linspace(0,1,rows))[:,None]
    d=np.stack([np.sin(turns)[None]*np.cos(tilt),-np.cos(turns)[None]*np.cos(tilt),np.sin(tilt)],-1);g=c+d*r[...,None]
    inner=c+d[:4]*(r[:4]-np.array([.004,.014,.020,.022])[:,None]*k)[...,None];g=np.concatenate([inner[::-1],g])
    p,f=grid(g,True);f=facing(p,f,lambda q:q-c);made=[piece(p,f,'head',colour,LEATHER)]
    # A dark band round it, and the strap under the chin.
    a=np.array([g[4+7,j]+d[7,j]*.0012 for j in range(cols)]+[g[4+7,0]+d[7,0]*.0012]);b=np.array([g[4+9,j]+d[9,j]*.0012 for j in range(cols)]+[g[4+9,0]+d[9,0]*.0012])
    p,f=grid(np.stack([a,b]));made.append(piece(p,facing(p,f,lambda q:q-c),'head',(.52,.55,.57),VISIBLE,band=1,n=unit(p-c)))
    chin=joints['head']+np.array([0,-.072,-.040])*k;line=[]
    for x in np.linspace(-1,1,41):
        at=np.array([.082*math.sin(x*1.45),-.030-.062*math.cos(x*1.45)**2,.030-.105*math.cos(x*1.5)])*k+joints['head'];line.append(at)
    p,f,st,hem=ribbon(line,.016*k,skull,.0025);made.append(piece(p,f,'head',(.014,.014,.015),WEAVE,st=st,hem=hem))
    return made
def uniform(shirt,vest,joints,k,waist):
    """What a police officer wears over the uniform: POLIS on the vest, a zip, the belt and a radio."""
    made=[];on=tree(*mesh_of(vest));own=dresser(vest);navy=(.010,.015,.032);black=(.011,.011,.012);chest=joints['upper_l'][2]
    p,f,n=lettering('POLIS',.066*k,(-1,0,0),(0,.35,waist+.275*k),(0,-1,0),on);made.append(piece(p,f,own,navy,SWIM,n=n))
    p,f,n=lettering('POLIS',.0225*k,(1,0,0),(.061*k,-.35,waist+.236*k),(0,1,0),on,weight=.018);made.append(piece(p,f,own,navy,SWIM,n=n))
    q=coords(vest);front=q[(abs(q[:,0])<.03*k)&(q[:,1]<joints['chest'][1])];zs=np.linspace(front[:,2].max()-.012*k,front[:,2].min()+.002,50)
    line=[h[0][:] for z in zs for h in [on.ray_cast(Vector((0,-.8,z)),Vector((0,1,0)),1.)] if h[0] is not None and h[0].y<joints['chest'][1]]
    p,f,st,hem=ribbon(line,.020*k,on,.0028);made.append(piece(p,f,own,navy,WEAVE,st=st,hem=hem))
    # The belt lies over the end of the shirt.
    q,f=mesh_of(shirt);g=grouped(shirt);body_=tree(q,f[(g[:,[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand')]].sum(1)<.3)[f].all(1)]);z=waist+.004*k;axis=joints['spine'][:2]+[0,-.01*k];under=dresser(shirt)
    strap,at,frame=belt(z,.048*k,.0045,body_,axis,under,black);made.append(strap)
    def hang(x,size,down=0.,bevel=.005,colour=black,pattern=LEATHER,out_=0.):
        F=frame(x);c=at(x,.0045+size[2]/2+out_)-np.array([0,0,down]);p,f,n=brick(size,bevel,2,F,c);made.append(piece(p,f,np.tile(under(at(x)[None]),(len(p),1)),colour,pattern,n=n));return F,c
    hang(0.,(.050*k,.040*k,.006),colour=(.10,.10,.105));hang(.0,(.034*k,.026*k,.009),colour=(.022,.022,.023))
    hang(.62,(.060,.085,.030),.010);hang(-.55,(.045,.075,.026),.006);hang(-.95,(.045,.075,.026),.006);hang(2.55,(.080,.090,.032),.008);hang(-2.35,(.036,.150,.036),.055)
    # The radio on his left hip, the pistol on the right.
    F,c=hang(1.12,(.058,.112,.036),.012);p,f,n=brick((.050,.050,.030),.005,2,F,c+[0,0,.066]);w_=np.tile(under(at(1.12)[None]),(len(p),1));made.append(piece(p,f,w_,(.020,.020,.022),LEATHER,n=n))
    p,f=turned([(.0001,0),(.0065,0),(.0060,.03),(.0045,.115),(.0001,.117)],9,F[:,[0,2,1]]*[1,-1,1],c+F[:,0]*.014+[0,0,.088]);made.append(piece(p,f,w_[:1].repeat(len(p),0),black,LEATHER))
    F,c=hang(-1.42,(.048,.165,.040),.075,.010);p,f,n=brick((.030,.085,.026),.007,2,F@np.array([[math.cos(.45),0,math.sin(.45)],[0,1,0],[-math.sin(.45),0,math.cos(.45)]]),c+[0,0,.108]);made.append(piece(p,f,np.tile(under(at(-1.42)[None]),(len(p),1)),(.016,.016,.018),LEATHER,n=n))
    # The hand microphone hangs on the vest, with its cable down to the radio.
    h=on.ray_cast(Vector((.126*k,-.8,chest-.085*k)),Vector((0,1,0)),1.);d=np.array(h[1]);side=unit(np.cross([0,0,1.],d));F=np.column_stack([side,np.cross(d,side),d]);c=np.array(h[0])+d*.013
    w_=own(np.array(h[0])[None]);p,f,n=brick((.040,.058,.024),.006,2,F,c);made.append(piece(p,f,w_.repeat(len(p),0),black,LEATHER,n=n))
    for j in range(4):p,f,n=brick((.026,.0018,.002),.0006,1,F,c+d*.012+F[:,1]*(.016-.007*j));made.append(piece(p,f,w_.repeat(len(p),0),(.05,.05,.052),LEATHER,n=n))
    path=[]
    for u in np.linspace(0,1,46):
        x=(.126+.030*u+.016*math.sin(u*math.pi))*k;z_=chest-.118*k-u*(chest-.118*k-waist-.02*k);h=on.ray_cast(Vector((x,-.8,z_)),Vector((0,1,0)),1.)
        if h[0] is not None:path.append(np.array(h[0])+np.array(h[1])*.0045+[0,0,0])
    p,f=cord(path,.0030,6);made.append(piece(p,f,own,black,LEATHER))
    return made
def hold(joints,s):
    """The axes of a hand at rest: along the fingers, out of the palm, towards the thumb, and its size
    beside Elin's. Where things lie in it is agreed with the acts, in Tools/Evening."""
    ahead,palm=joints['ahead_'+s],joints['palm_'+s];size=np.linalg.norm(joints['fingers_'+s]-joints['hand_'+s])/ELIN_HAND
    return joints['hand_'+s],ahead,palm,np.cross(ahead,palm)*(1 if s=='r' else -1),size
def notebook(joints):
    """A pad in the left palm and a pen between thumb and first finger of the right hand."""
    made=[];o,up,out_,_,m=hold(joints,'l');F=np.column_stack([np.cross(up,out_),up,out_]);c=o+(up*.095+out_*.030)*m
    for size,z,colour,pattern in (((.086,.138,.0035),-.0075,(.012,.012,.014),LEATHER),((.082,.134,.0080),-.002,(.74,.73,.69),WEAVE)):
        p,f,n=brick(size,.0018,1,F,c+out_*z);made.append(piece(p,f,'hand_l',colour,pattern,n=n))
    for j in range(9):
        # Two lines are written, the others only ruled.
        wide=.066 if j>2 else (.058,.046,.030)[j];p,f,n=brick((wide,.0014 if j<3 else .0007,.0004),.0001,1,F,c+out_*.0021+up*(.044-.0115*j)-F[:,0]*(.066-wide)/2);f=f[(n[f].mean(1)@out_)>.5];made.append(piece(p,f,'hand_l',(.055,.065,.115) if j<3 else (.50,.52,.56),WEAVE,n=n))
    ring=np.array([c+up*.067-out_*.003+F[:,0]*x+(up*math.sin(q)+out_*math.cos(q))*.0070 for x,q in zip(np.linspace(-.038,.038,150),np.linspace(0,2*np.pi*13,150))]);p,f=cord(ring,.0008,4,.004);made.append(piece(p,f,'hand_l',(.16,.16,.165),LEATHER))
    o,ahead,palm,thumb,m=hold(joints,'r');nib=o+(ahead*.118+palm*.088+joints['across_r']*.030)*m;end=o+(ahead*.052+palm*.030+thumb*.052)*m
    p,f=cord([nib,nib+unit(end-nib)*.010,nib+unit(end-nib)*.140],[.0007,.0042,.0044,.0044,.0044,.0044,.0040],8,.008);made.append(piece(p,f,'hand_r',(.012,.020,.070),LEATHER))
    return made
def pole(joints):
    """Light metal, 2.5 metres, through the right fist. The hook is at the end by the thumb."""
    # The grip is tilted to where a wrist can hold it.
    o,a,n,h,m=hold(joints,'r');c=o+(a*.078+n*.034)*m;h=math.cos(.7)*h+math.sin(.7)*a;a=np.cross(n,h);made=[]
    p,f=cord([c-h*1.10,c+h*1.40],.0145,9,.20);made.append(piece(p,f,'hand_r',(.44,.45,.46),LEATHER))
    for x in (-1.10,-.10,.36):p,f=cord([c+h*x,c+h*(x+(.06 if x<-.5 else .20))],.0160,9,.03);made.append(piece(p,f,'hand_r',(.014,.014,.015),LEATHER))
    tip=c+h*1.40;hook=np.array([tip+h*(-.03+.11*math.sin(x*2.6))+n*(.016+.055*(1-math.cos(x*2.6))) for x in np.linspace(0,1,14)]);p,f=cord(hook,[.010,.009,.006],7,.012);made.append(piece(p,f,'hand_r',(.50,.05,.02),LEATHER))
    p,f=turned([(.0001,-.06),(.021,-.055),(.021,.02),(.012,.045),(.0001,.05)],10,np.column_stack([a,n,h]),tip);made.append(piece(p,f,'hand_r',(.50,.05,.02),LEATHER));return made
def lamp(joints):
    """A search lamp that hangs from its handle. It shines out on the side of the thumb."""
    o,a,n,h,m=hold(joints,'r');c=o+(a*.078+n*.034)*m;h=math.cos(.5)*h+math.sin(.5)*a;u=np.cross(n,h);n=unit(u+n);F=np.column_stack([np.cross(n,h),n,h]);made=[];dark=(.018,.018,.019)
    # The fist closes round the handle, and the lamp is below it.
    line=[c+h*x+n*y for x,y in ((-.078,.075),(-.076,.030),(-.060,.006),(-.03,0),(.03,0),(.060,.006),(.076,.030),(.078,.075))];p,f=cord(line,.0125,8,.012);made.append(piece(p,f,'hand_r',dark,LEATHER))
    body_=c+n*.118;p,f=turned([(.0001,-.115),(.036,-.112),(.043,-.09),(.044,.02),(.050,.045),(.066,.075),(.070,.105),(.066,.112)],22,F,body_);made.append(piece(p,f,'hand_r',(.62,.44,.018),LEATHER))
    p,f=turned([(.066,.112),(.060,.104),(.030,.098),(.0001,.096)],22,F,body_);f=facing(p,f,lambda q:h+0*q);made.append(piece(p,f,'hand_r',(9.,8.6,7.4),WOOL,n=np.tile(h,(len(p),1))))
    p,f=turned([(.0672,.074),(.0725,.080),(.0725,.108),(.067,.1135)],22,F,body_);made.append(piece(p,f,'hand_r',dark,LEATHER));return made
def watch(p,w,t,joints,k,closed=True):
    """A plain steel watch with a leather strap, on the outside of the left wrist. The buckle is on the
    inside, where it is hanging open until somebody closes it."""
    a,b=joints['fore_l'],joints['hand_l'];d=unit(b-a);palm=joints['palm_l'];palm=unit(palm-palm@d*d);side=np.cross(d,palm);z=np.linalg.norm(b-a)-.026*k;own=(w[:,[B[x+'_l'] for x in ('fore','twist','hand')]].sum(1)>.5);solid=tree(p,t[own[t].all(1)]);made=[]
    turns=np.linspace(0,2*np.pi,48,endpoint=False);r=np.zeros((3,48))
    for i,dz in enumerate((-.008,0,.008)):
        for j,x in enumerate(turns):
            e=-math.cos(x)*palm+math.sin(x)*side;h=solid.ray_cast(Vector(a+d*(z+dz)+e*.09),Vector(-e),.09)[0];r[i,j]=np.linalg.norm(np.array(h)-a-d*(z+dz)) if h else .025
    r=r.max(0)
    for _ in range(3):r=np.maximum(r,(np.roll(r,1)+np.roll(r,-1))/2)
    follow=lambda q:np.tile(np.eye(27)[B['twist_l']]*.55+np.eye(27)[B['hand_l']]*.45,(len(q),1));brown=(.060,.028,.014);steel=(.40,.41,.42)
    at=lambda x,l,dz:a+d*(z+dz)+(np.interp(x%(2*np.pi),np.r_[turns,2*np.pi],np.r_[r,r[0]])+l)*(-math.cos(x)*palm+math.sin(x)*side)
    # Zero is the back of the wrist. Each half of the strap runs from the case to the buckle.
    for s,stop in ((1,math.pi+(.42 if closed else -.10)),(-1,math.pi-(.05 if closed else .42))):
        line=np.linspace(.42,stop,26);free=np.maximum(0,line-(math.pi-1.25))*(0 if closed else 1);lift=.0022+(.0022 if s>0 and closed else 0)*smooth(math.pi-.5,math.pi-.2,line)+.020*free**1.6
        half=np.interp(line,[.42,1.2,math.pi],[.0095,.0085,.0078]);g=np.array([[at(s*x,l+e,q*b_) for q,e in ((-1,-.0018),(-1,.0002),(0,.0006),(1,.0002),(1,-.0018),(0,-.0018),(-1,-.0018))] for x,l,b_ in zip(line,lift,half)])
        q,f=grid(g);mid=np.repeat(np.array([at(s*x,l-.0008,0) for x,l in zip(line,lift)]),7,0);f=facing(q,f,lambda c:c-mid[np.minimum(np.arange(len(c))//12*7,len(mid)-1)]);made.append(piece(q,f,follow,brown,LEATHER,hem=np.tile([.0,.001,.004,.001,.08,.08,.08],26)))
    n=-palm;top=at(0,0,0);F=np.column_stack([side,d,n]);c=top+n*.0012
    q,f=turned([(.0150,-.0012),(.0178,.0),(.0184,.0025),(.0182,.0062),(.0168,.0080),(.0160,.0078)],28,F,c);made.append(piece(q,f,follow,steel,LEATHER))
    q,f=turned([(.0161,.0076),(.0161,.0068),(.0001,.0068)],28,F,c);f=facing(q,f,lambda e:n+0*e);made.append(piece(q,f,follow,(.70,.69,.65),LEATHER,n=np.tile(n,(len(q),1))))
    def mark(x,y,wide,long,angle,colour=(.02,.02,.022),up=.0071):
        u=np.array([math.sin(angle),math.cos(angle)]);v=np.array([u[1],-u[0]]);q=np.array([c+F[:,:2]@(np.array([x,y])+v*i*wide/2+u*j*long/2)+n*up for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]);f=facing(q,np.array([[0,1,2],[0,2,3]]),lambda e:n+0*e);made.append(piece(q,f,follow,colour,WEAVE,n=np.tile(n,(4,1))))
    for i in range(12):mark(.0132*math.sin(i*math.pi/6),.0132*math.cos(i*math.pi/6),.0011 if i%3 else .0018,.0028,i*math.pi/6)
    # A quarter to eight.
    for angle,long,wide in ((math.radians(232),.0078,.0016),(math.radians(264),.0118,.0012)):mark(math.sin(angle)*long*.42,math.cos(angle)*long*.42,wide,long,angle,up=.0074)
    q,f,m=brick((.0050,.0040,.0040),.0012,1,F,c+side*.0198+n*.0036);made.append(piece(q,f,follow,steel,LEATHER,n=m))
    for y in (-1,1):q,f=cord([c+d*y*.0178-side*.0095+n*.002,c+d*y*.0178+side*.0095+n*.002],.0014,6,.006) if False else cord([c+side*y*.0178-d*.0095+n*.002,c+side*y*.0178+d*.0095+n*.002],.0016,6,.006);made.append(piece(q,f,follow,steel,LEATHER))
    # The buckle.
    x=-(math.pi-(.05 if closed else .42));l=.0040 if closed else .0022+.020*max(0,-x-(math.pi-1.25))**1.6;ring=[at(x+q*.0045/.028,l+.0012,z_) for q,z_ in ((-1,-.0105),(1,-.0105),(1,.0105),(-1,.0105),(-1,-.0105))];q,f=cord(ring,.0013,6,.003);made.append(piece(q,f,follow,steel,LEATHER))
    return made

def expression(name,index,kind='expression/units/caucasian'):
    """A MakeHuman expression on the body's vertices, in metres before scaling."""
    import gzip
    e=np.zeros((20000,3))
    with gzip.open(root/f'work/mpfb2-master/src/mpfb/data/targets/{kind}/{name}.target.gz','rt') as f:
        for l in f:
            if l.startswith('#') or not l.strip():continue
            i,x,y,z=map(float,l.split());e[int(i)]=(.1*x,-.1*z,.1*y)
    return e[index]
def numbered():
    """Which vertex of the MakeHuman base mesh each body vertex came from."""
    lines=open(root/'work/mpfb2-master/src/mpfb/data/3dobjs/base.obj').readlines()
    at=[tuple(map(float,l.split()[1:3])) for l in lines if l.startswith('vt ')]
    corner={tuple(round(p,5) for p in at[int(c.split('/')[1])-1]):int(c.split('/')[0])-1 for f in lines if f.startswith('f ') for c in f.split()[1:]}
    k=KDTree(len(corner))
    for uv,i in corner.items():k.insert((*uv,0),i)
    k.balance()
    return np.array([k.find((u,1-v,0))[1] for u,v in body.uv])
gape=expression('mouth-open',numbered())*[1,.52,1]
lids=body.keys['blink_left']+body.keys['blink_right']

def older(face,place,joints,k,scale):
    """The same body with the face of its years. The joints stay where they are, so nothing changes
    for those who move it."""
    index=numbered();change=sum(amount*expression(side+name,index,kind) for kind,names in face['years'].items() for name,amount in names.items() for side in (('l-','r-') if kind in ('eyes','cheek') else ('',)))*scale
    base=place(body);n=joints['neck'][2];change=change*smooth(n+.005*k,n+.045*k,base[:,2])[:,None];near=KDTree(len(base))
    for i,v in enumerate(base):near.insert(Vector(v),i)
    near.balance()
    def moved(asset,more=None):
        q=place(asset,more)
        if asset is body:return q+change
        if asset is human['Eyes'] or not (asset in human.values() or asset in styles.values()):return q
        return q+np.array([np.mean([change[i] for _,i,_ in near.find_n(Vector(v),4)],0) for v in q])
    return moved
# Lines in a face, in centimetres from the joint of the head: to the left or right of the middle, and up.
# The last two numbers are how deep a line is, in millimetres, and how wide.
CREASES=[
 ([(4.75,5.75),(5.35,6.25),(5.95,6.95)],.55,1.3),([(4.85,5.50),(5.50,5.70),(6.20,6.05)],.65,1.3),([(4.75,5.20),(5.35,5.00),(6.05,4.95)],.60,1.3),([(4.45,4.85),(5.00,4.35),(5.55,3.95)],.45,1.3),
 ([(1.55,4.75),(2.20,4.10),(3.10,3.78),(4.00,3.95),(4.60,4.45)],.60,1.9),([(2.30,3.70),(3.20,3.30),(4.30,3.45)],.30,1.7),
 ([(.62,6.30),(.78,6.90),(.70,7.60)],.65,1.5),
 ([(0,8.35),(1.30,8.48),(2.60,8.30),(4.00,8.05),(4.80,7.60)],.45,1.8),([(0,9.35),(1.40,9.50),(2.90,9.28),(4.30,8.85)],.42,1.9),([(0,10.3),(1.60,10.4),(3.20,10.1)],.32,1.9),
 ([(2.75,-1.35),(3.10,-2.05),(3.20,-2.90)],.80,2.2),
 ([(.45,.42),(.50,-.12)],.28,.9),([(1.00,.34),(1.12,-.20)],.32,.9),([(1.55,.18),(1.72,-.35)],.30,.9),([(.10,.36),(.08,-.10)],.24,.9)]
def finer(data,t,on):
    """Cut the chosen triangles into four. Their neighbours are cut to match, so that no gap opens."""
    cut={};extra=[];made=[]
    for tri in t[on].tolist():
        for a,b in zip(tri,tri[1:]+tri[:1]):
            i=(min(a,b),max(a,b))
            if i not in cut:cut[i]=len(data)+len(extra);extra.append((data[a]+data[b])/2)
    for a,b,c in t.tolist():
        x,y,z=(cut.get((min(i,j),max(i,j))) for i,j in ((a,b),(b,c),(c,a)))
        while (x is None)+(y is None)+(z is None)<3 and (x is None or (z is not None and y is None)):a,b,c,x,y,z=b,c,a,y,z,x
        if x is None:made.append((a,b,c))
        elif y is None:made+=[(a,x,c),(x,b,c)]
        elif z is None:made+=[(x,b,y),(a,x,y),(a,y,c)]
        else:made+=[(a,x,z),(x,b,y),(z,y,c),(x,y,z)]
    return np.concatenate([data,np.array(extra).reshape(-1,data.shape[1])]),np.array(made)
def creased(skin_,t,joints,k,amount):
    """Wrinkles pressed into the skin of the face, where it is first divided finely enough to hold them."""
    c=joints['head'];lines=[]
    front=tree(skin_[:,:3],t[(skin_[t,2].min(1)>c[2]-.06*k)&(skin_[t,1].mean(1)<c[1]+.01)])
    for number,(points,deep,wide) in enumerate(CREASES):
        for s in (1,-1):
            # The two halves of a face are never quite the same.
            points_=np.array(points,float);points_=points_+.09*np.sin(np.arange(points_.size).reshape(points_.shape)*2.1+number*1.7+s*2)*(points_[:,:1]>.2);path,_=even(np.column_stack([points_,0*points_[:,0]])*.01*k,.0012*k);x=np.linspace(0,1,len(path));at=[]
            for u,(a,b,_) in zip(x,path):
                a*=s;h=front.find_nearest(Vector((c[0]+a,c[1]-.12*k,c[2]+b))) if abs(a)>.050*k else front.ray_cast(Vector((c[0]+a,c[1]-.3,c[2]+b)),Vector((0,1,0)),.5)
                if abs(a)>.050*k:h=front.ray_cast(Vector((c[0]+a*1.0+.12*np.sign(a),c[1]-.25,c[2]+b)),Vector(unit(np.array([-.12*np.sign(a)-0*a,.25-.045*k,0]))),.6)
                if h[0] is not None:at.append([*h[0],deep*(math.sin(math.pi*min(1,.10+.90*u if points[0][0]>.05 else .5+.5*u))**.7)])
            lines.append((np.array(at),wide*.001*k))
    def field(q):
        """How deep the skin lies at each point, in metres, and the darkness of the line."""
        h=np.zeros(len(q))
        for at,wide in lines:
            d=((q[:,None]-at[None,:,:3])**2).sum(2);j=d.argmin(1);x=np.sqrt(d[np.arange(len(q)),j])/wide
            h+=at[j,3]*.001*k*amount*(np.exp(-x*x)-.42*np.exp(-((x-1.9)/.9)**2))
        return h
    for reach,longest in ((.0036,.0042),(.0021,.0026))[:2 if amount>.5 else 1]:
        near=np.full(len(skin_),9.);face_=np.flatnonzero((skin_[:,2]>c[2]-.05*k)&(skin_[:,1]<c[1]-.02*k))
        for at,wide in lines:near[face_]=np.minimum(near[face_],np.sqrt(((skin_[face_,None,:3]-at[None,:,:3])**2).sum(2)).min(1))
        long=np.linalg.norm(skin_[t][:,[0,1,2],:3]-skin_[t][:,[1,2,0],:3],axis=2).max(1)
        skin_,t=finer(skin_,t,(near[t].min(1)<reach*k)&(long>longest*k));skin_[:,3:6]=unit(skin_[:,3:6])
    on=np.flatnonzero((skin_[:,2]>c[2]-.05*k)&(skin_[:,1]<c[1]-.02*k));q=skin_[on,:3];n=skin_[on,3:6];h=field(q);e=.0007*k
    a=unit(np.cross(n,[.13,.21,1.]));b=np.cross(n,a);slope=(field(q+a*e)-field(q-a*e))[:,None]/(2*e)*a+(field(q+b*e)-field(q-b*e))[:,None]/(2*e)*b
    skin_[on,:3]=q-n*h[:,None];skin_[on,3:6]=unit(n+slope*1.15)
    skin_[on,38:41]*=1-np.clip(h/(.0006*k),0,1)[:,None]*np.array([.20,.30,.32])*amount**.5
    return skin_,t
def person(name,only=None):
    """All parts of one person, or only the extra ones in `only`."""
    joints,place=rigs[name];look=PEOPLE[name];face=LOOKS[name];k=look['height']/1.70
    if face.get('years'):place=older(face,place,joints,k,look['height']/np.ptp(body.shaped(look['shape'])[:,2]))
    male=look['shape'].get('gender_male',0)>.5
    p=place(body);w=condense(body,p,joints);t=body.tris
    scale=look['height']/np.ptp(body.shaped(look['shape'])[:,2])
    n=surface_normals(p,t)
    skin=sheet('Skin',p,t,w,body.uv)
    order=KDTree(len(p))
    for i,v in enumerate(p):order.insert(Vector(v),i)
    order.balance();order=np.array([order.find(Vector(v))[1] for v in coords(skin)])
    skin_welded=lambda q:q[order]
    under=[];bare=p
    group=welded(p);soft=np.zeros((group.max()+1,len(BONES)));soft[group]=w
    lines=group[np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])]
    # The painted weights are uneven over the collarbones, which shows as waves along a strap.
    even=relax(lines,soft,24)[group];soft=relax(lines,soft,7)[group]
    near=np.min([np.linalg.norm((p-joints['upper_'+s]*[.78,1,1])/[1.15,1,1],axis=1) for s in 'rl'],0)
    w=w+(even-w)*(1-smooth(.075*k,.135*k,near))[:,None]
    arms=w[:,[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand','fingers','tips')]].sum(1)
    limbs=t[arms[t].max(1)>.35];trunk=t[arms[t].min(1)<.65];sides=(limbs,tree(p,limbs)),(trunk,tree(p,trunk))
    def follow(q,sleeve):
        """The joints that the nearest skin follows, a little blurred. Sleeves follow the arms only."""
        g=np.zeros((len(q),len(BONES)))
        for i,(v,s) in enumerate(zip(q,sleeve)):
            f,skin_=sides[0 if s else 1]
            at,_,j,_=skin_.find_nearest(Vector(v))
            a,b,c=p0[f[j]];area=lambda u,v,x:np.linalg.norm(np.cross(v-u,x-u))
            at=np.array(at);u=np.array([area(at,b,c),area(a,at,c),area(a,b,at)])
            g[i]=u@soft[f[j]]/u.sum()
        return g
    p0,w0=p,w
    c,short=complexion(p,body.uv,face,k,male)
    clothes=[];loose=[]
    collar=lambda q:(1-arms)*(1-smooth(joints['neck'][2]-.17*k,joints['neck'][2]-.09*k,q[:,2]))
    for item,settings in WEAR[name]:
        if settings.get('ends'):
            # Shirt, vest and belt meet over the waistband.
            waist=coords(under[1][1]);waist=waist[np.unique(boundary(under[1][1]))];waist=waist[waist[:,2]>waist[:,2].max()-.12*k][:,2].min();settings={**settings,'ends':waist+settings['ends']*k}
            if settings.get('vest'):settings['over']=tree(*mesh_of(under[-1][1]))
        if item in ('apron','drysuit'):
            q=bridged(bare,t,14,collar(bare));q=bridged(padded(q,surface_normals(q,t),t,under),t,14,collar(bare));put(skin,skin_welded(q))
            v,f,o,more=apron(q,t,w0,arms,joints,k,settings,skin,under[-1][1]) if item=='apron' else drysuit(q,t,w0,joints,k,settings,skin,follow)
            loose+=more;hung=len(loose)
        elif item=='suit':
            q,g,f=swimsuit(p,w,joints,k)
            o=sheet('Suit',q,f,g,flatten(q,f,g,joints),quads=False)
            v,f=cloth(o,settings['pattern'],settings['colour'],rim=.0018)
        else:
            # Hollows first: padding would push the two sides of a groove through each other.
            top=item in ('tshirt','shirt','jacket')
            q=bridged(bare,t,50 if top else 14,(1-arms)*(1-smooth(joints['neck'][2]-.17*k,joints['neck'][2]-.09*k,bare[:,2])))
            q=bridged(padded(q,surface_normals(q,t),t,under),t,20,(1-arms)*(1-smooth(joints['neck'][2]-.17*k,joints['neck'][2]-.09*k,bare[:,2]))) if under else q
            put(skin,skin_welded(q))
            v,f,o=garment(item,settings,joints,place,k,(tree(q,t),skin,next((tree(bridged(c_[0][:,:3],c_[1],12),c_[1]) for c_ in clothes if c_[2]=='shoes' and item=='jeans'),None)),follow)
        if settings.get('vest'):item='vest'
        solid=(tree(v[:,:3],f),o)
        for i,(v0,f0,name0) in enumerate(clothes):
            if name0=='shoes':
                # Only a little of the ankle is kept inside the trouser legs, drawn in to clear them.
                rim=coords(o)[np.unique(boundary(o))];hem=rim[rim[:,2]<.3*k,2].max() if item=='jeans' else 1.
                q=v0[:,:3].copy();axis=np.array([joints['foot_l'][:2]*[s_,1] for s_ in np.sign(q[:,0])])+[0,.012*k]
                q[:,:2]=axis+(q[:,:2]-axis)*(1-.22*smooth(hem-.018*k,hem+.012*k,q[:,2]))[:,None]
                f0=f0[(q[f0,2]<hem+.035*k).any(1)];v0[:,:3]=q
            q,kept,_=conceal(v0[:,:3],v0[:,4:7],f0,solid,.12,*((.006*k,.007,.012) if name0=='shoes' else ((.045 if settings.get('vest') or item=='apron' else .10)*k,)))
            if item=='jacket' and name0=='tshirt':kept=kept[(q[kept][:,:,2].min(1)>joints['neck'][2]-.24*k)&(abs(q[kept][:,:,0]).max(1)<.15*k)]
            v0[:,:3]=q;v0[:,12:15]=q;clothes[i]=(v0,kept,name0)
        clothes.append((v,f,item));under.append(solid)
    def inside(left,far):
        """Leave out the skin that can only be reached by passing under a hem: the armpits."""
        out_=np.ones(group.max()+1,bool);out_[group[np.unique(left)]]=False
        clear_=np.ones_like(out_);np.minimum.at(clear_,group,far)
        while True:
            more=out_.copy();more[lines[:,0]]|=out_[lines[:,1]];more[lines[:,1]]|=out_[lines[:,0]];more=out_|more&clear_
            if (more==out_).all():return left[~out_[group[left]].all(1)]
            out_=more
    kept=t;snug=np.ones(len(p))
    for (solid,o),(_,_,item) in zip(under,clothes):
        if item in ('suit','apron','vest'):continue
        p2,left,far=conceal(p,n,t,(solid,o),.075,(.055 if item in ('shorts','jacket') else .030)*k,**(dict(back=.009,deeper=.38) if item=='shorts' else {}))
        if item in ('tshirt','shirt','jacket'):left=inside(left,(boundary_distance(p0,o)>.022*k)&(p0[:,2]<joints['neck'][2]-.07*k))
        kept=kept[np.isin(kept@KEY,left@KEY)];p=p2;snug=np.minimum(snug,far)
    label=islands(group.max()+1,group[kept]);whole=np.bincount(label[group[kept[:,0]]],minlength=label.max()+1)
    kept=kept[whole[label[group[kept[:,0]]]]>400]
    if any(i=='shoes' for *_,i in clothes):kept=kept[p0[kept][:,:,2].max(1)>.6*joints['calf_l'][2]]
    if name in ('johan','anders'):clothes+=[(a,f,'cord') for a,f in cords(under[0][1],joints,k,(.62,.60,.55))]
    if name=='medic':clothes+=[(a,f,'trim') for a,f in flap(under[-1][1],joints,k,WEAR[name][-1][1]['colour'])]
    if name=='tomas':
        o=next(o for (_,o),(_,_,i) in zip(under,clothes) if i=='shirt')
        clothes+=[(a,f,'trim') for a,f in buttons(o,joints,k,WEAR[name][-1][1]['colour'])]
    worn={i:o for (_,o),(_,_,i) in zip(under,clothes)}
    skull=tree(place(body),t[(body.weight('head')[t]>.5).all(1)])
    if name=='maj':
        colour=WEAR[name][2][1]['colour'];bib=coords(worn['apron']);bib=bib[bib[:,1]<0,2].max()-.010*k
        loose+=[(a_,f_[a_[f_,2].max(1)>bib]) for a_,f_ in buttons(worn['shirt'],joints,k,colour)[:-1] if a_[:,2].max()>bib]+rolls(worn['shirt'],joints,k,colour,STRIPES)
    if name=='police':loose+=uniform(worn['shirt'],worn['vest'],joints,k,waist)
    if name=='rescue':loose+=helmet(joints,k,skull,(.780,.560,.020))
    # Hair, brows and lashes. The scalp beneath is coloured, so nothing shines through.
    strands=[]
    for style in ('short04','bob02') if face.get('wet') else (face['hair'] or 'short02',):strands.append(groom(face,joints,place,k,skull,style))
    h=np.concatenate([v for v,_ in strands]);ht=np.concatenate([f+first for (_,f),first in zip(strands,(0,len(strands[0][0])))])
    canopy=tree(h[:,:3],ht);above=np.zeros(len(p))
    for i in np.flatnonzero((p[:,2]>joints['head'][2]-.05*k)&(body.uv[:,0]>.6)):
        for d in (n[i],unit(n[i]+[0,0,.6])):
            hit,_,face_,_=canopy.ray_cast(Vector(p[i]-d*.003),Vector(d),.05*k)
            if hit is None:continue
            a_,b_,c_=h[ht[face_],:3];area=lambda u,v,w_:np.linalg.norm(np.cross(v-u,w_-u))
            at=np.array(hit);u_=np.array([area(at,b_,c_),area(a_,at,c_),area(a_,b_,at)]);uv=(u_/max(u_.sum(),1e-12))@h[ht[face_],8:10]
            above[i]+=.5*cover[min(int(uv[1]*SHEET[1]),SHEET[1]-1),min(int(uv[0]*SHEET[0]),SHEET[0]-1)]
    group=welded(body.base);e=np.concatenate([t[:,[0,1]],t[:,[1,2]]])
    size=np.maximum(1,np.bincount(group));mean=lambda x:(np.bincount(group,x)/size)[group]
    above=mean(relax(e,above[:,None],3)[:,0])
    if not face['hair']:strands=[]
    root_=np.array(face['colour'])*(1-.5*face['grey'])+np.array([.36,.35,.335])*.5*face['grey']
    c=c*(1-above[:,None])+above[:,None]*np.clip(root_/np.array([.74,.55,.45]),0,1)*.9
    short=np.maximum(short,np.interp(root_.mean(),[.04,.20],[.40,.10])*above)
    for part,colour in (('Eyebrows',.6),('Eyelashes',.10)):
        asset=human[part];q=place(asset)
        a=vertices(q,surface_normals(q,asset.tris)*1.,np.tile(HEAD,(len(q),1)),HAIR)
        if a[:,5].mean()>0:a[:,4:7]*=-1
        a[:,:3]+=a[:,4:7]*.0006
        a[:,8:10]=tile('eyebrow' if part=='Eyebrows' else 'eyelash',asset.uv);a[:,16:19]=np.minimum(root_,.12)*colour;a[:,19]=.5
        if part=='Eyelashes':a[:,28:30]=((asset.keys['blink_left']+asset.keys['blink_right'])*scale)[:,1:]
        strands.append((a,asset.tris))
    brow=KDTree(len(human['Eyebrows'].base))
    for i,v in enumerate(place(human['Eyebrows'])):brow.insert(Vector(v),i)
    brow.balance()
    front=np.flatnonzero((p[:,1]<joints['head'][1]-.05*k)&(p[:,2]>joints['head'][2]+.03*k))
    short[front]=np.maximum(short[front],.45*(1-smooth(.003*k,.009*k,np.array([brow.find(Vector(p[i]))[2] for i in front]))))
    skin_=np.column_stack([p,n,w,body.uv,gape*scale,c,short,lids*scale,snug])
    if face.get('wrinkles'):skin_,kept=creased(skin_,kept,joints,k,face['wrinkles'])
    if any(i=='suit' for *_,i in clothes):
        # The skin is cut along the same lines as the swimsuit, a little way in under it.
        skin_=np.column_stack([skin_,p0]);kept=t
        for level in (-.014,-.002,.003,.009):skin_,kept,_=slice_at(skin_,kept,cutting(skin_[:,-3:],p0,joints)-level)
        f=cutting(skin_[:,-3:],p0,joints);skin_=skin_[:,:-3];skin_[:,-1]=np.where(f>-.004,0,1)
        skin_[:,:3]-=unit(skin_[:,3:6])*(.0055*smooth(-.0015,.0035,f))[:,None];kept=kept[f[kept].max(1)<.0095]
    p,n,w=skin_[:,:3],unit(skin_[:,3:6]),skin_[:,6:33];snug=skin_[:,-1]
    a=vertices(p,n,w,SKIN)
    a[:,8:10]=skin_[:,33:35];a[:,12:15]=skin_[:,35:38];a[:,16:19]=skin_[:,38:41];a[:,19]=skin_[:,41];a[:,28:30]=skin_[:,43:45]
    eyes=human['Eyes'];q=place(eyes);et=eyes.tris[eyes.material!=2]
    ball=vertices(q,surface_normals(q,et),np.tile(HEAD,(len(q),1)),EYE);ball[:,8:10]=eyes.uv;ball[:,16:19]=face['iris'];ball[:,19]=1
    # Skin under a tight edge must not darken the skin beside it.
    tight=compact(np.where(snug<.010,1.,0.)[:,None],kept)[0][:,0]
    parts={'body':[compact(a,kept)],'clothes':[compact(v,f) for v,f,_ in clothes+[(v,f,'trim') for v,f in loose]],'eyes':[compact(ball,et)],'hair':strands}
    if name in ('medic','rescue'):
        # Blue gloves, or black ones: the hands themselves, in rubber.
        v,f=parts['body'][0]
        palm=w[:,[B[b+'_'+s] for s in 'rl' for b in ('hand','fingers','tips')]].sum(1)
        used=np.unique(kept);on=(palm[used]>.35)[f].all(1)
        g,gf=compact(v,f[on]);g[:,3]=CLOTH;g[:,:3]+=g[:,4:7]*.0008;g[:,12:15]=g[:,:3];g[:,8:10]=np.column_stack([g[:,0]+g[:,1],-g[:,2]])
        g[:,10]=LEATHER;g[:,11]=0;g[:,16:20]=(.045,.135,.330,.08) if name=='medic' else (.014,.014,.015,.08);g[:,28:30]=0
        parts['body']=[compact(v,f[~on])];parts['clothes'].append((g,gf));tight=np.zeros(len(parts['body'][0][0]))
    # Shade everybody in one piece, skin against cloth.
    solid=parts['body']+[x for x,(_,_,i) in zip(parts['clothes'],clothes+[(0,0,'')]*99) if i!='cord']
    joined=np.concatenate([v for v,_ in solid]);faces=np.concatenate([f+first for (_,f),first in zip(solid,np.cumsum([0]+[len(v) for v,_ in solid]))])
    shade(joined,faces)
    first=0
    for v,_ in solid:v[:,7]=joined[first:first+len(v),7];first+=len(v)
    v=parts['body'][0][0];v[:,7]=np.maximum(v[:,7],.78*tight)
    if name=='maj':
        # The apron comes last, so that it can be told from what she wears beneath it.
        at=next(i for i,c_ in enumerate(clothes) if c_[2]=='apron');more=len(clothes)+hung
        pieces=parts['clothes'];parts['apron']=[pieces[at]]+pieces[len(clothes):more];parts['clothes']=pieces[:at]+pieces[at+1:len(clothes)]+pieces[more:]
    wanted=lambda part:only is None or part in only
    if name=='sara' and wanted('blanket'):parts['blanket']=[blanket(p0,w0,t,joints,k,(.215,.220,.232))]
    if name=='sara' and wanted('openblanket'):parts['openblanket']=openblanket(p0,w0,t,joints,k)
    if name in TEES and wanted('tee'):
        q=bridged(padded(bridged(bare,t,50,collar(bare)),surface_normals(bare,t),t,under),t,20,collar(bare));put(skin,skin_welded(q))
        v,f,o=garment('tshirt',TEES[name],joints,place,k,(tree(q,t),skin,None),follow);shade(v,f,[(joined[:,:3],faces)]);parts['tee']=[(v,f)]
    if name=='police':
        parts['notebook']=notebook(joints)
    if name=='sara' and wanted('watch'):parts['watch']=watch(p0,w0,t,joints,k)
    if name=='sara' and wanted('unfastened'):parts['unfastened']=watch(p0,w0,t,joints,k,False)
    if name=='rescue':parts['pole']=pole(joints);parts['lamp']=lamp(joints)
    for o in list(bpy.data.objects):bpy.data.objects.remove(o)
    order=('body','clothes','apron','notebook','blanket','openblanket','tee','watch','unfastened','pole','lamp','eyes','hair')
    return {part:parts[part] for part in order if part in parts and wanted(part)}
KEY=np.array([1,1<<20,1<<40])

# ---------------------------------------------------------------- what Elin puts on

SEAT_TOP=1.06  # The wall she sits on, in metres above the lake.
def posed(act,time,joints):
    """Somebody's joints at one moment of an act: turned to face -y, with the hips over the place
    where they are modelled. Also how far down the ground of the world lies from there."""
    index=json.loads((acts_from/'Acts.json').read_text());a=index['acts'][act]
    row=np.fromfile(acts_from/'Acts.bin',np.uint8,552,offset=552*(a['first']+round(time*index['rate'])))[:540].reshape(27,20)
    q=row[:,:8].copy().view('<i2')/32767.;at=row[:,8:].copy().view('<f4').astype(float);m=np.zeros((27,4,4));m[:,3,3]=1
    for i,(x,y,z,w) in enumerate(q):m[i,:3,:3]=np.array(Quaternion((w,x,y,z)).normalized().to_matrix())
    side=m[0,:3,:3]@[1,0,0];turn_=np.array(Matrix.Rotation(-math.atan2(side[1],side[0]),3,'Z'))
    for i,b in enumerate(BONES):
        m[i,:3,:3]=turn_@m[i,:3,:3];m[i,:3,3]=turn_@(at[i]-at[0])+joints['pelvis']-m[i,:3,:3]@joints[b]
    return m,joints['pelvis'][2]-at[0,2]
def unposed(part,m):
    """Points made on a pose go back to the rest pose through their own blend of joints."""
    blend=np.einsum('ij,ijkl->ikl',part[:,24:28],m[part[:,20:24].astype(int)]);back=np.linalg.inv(blend)
    part[:,:3]=np.einsum('ikl,il->ik',back,np.column_stack([part[:,:3],np.ones(len(part))]))[:,:3]
    part[:,4:7]=unit(np.einsum('ilk,il->ik',blend[:,:3,:3],part[:,4:7]));part[:,12:15]=part[:,:3]
    return part
def swimmer():
    """Elin's body as it stands in the lake, in her swimming clothes, without her hair and goggles."""
    info=json.loads((out/'Swimmer.json').read_text());n=info['vertices'];raw=np.fromfile(out/'Swimmer.bin','<u4');v=raw[:n*24].reshape(n,24);index=raw[n*24:]
    f=np.concatenate([index[p['first']:p['first']+p['count']].reshape(-1,3) for p in info['parts'] if p['name'] in ('skin','top','shorts','face')]);used,f=np.unique(f,return_inverse=True);v=v[used];f=f.reshape(-1,3)
    shift=np.array([0,8,16,24],'<u4');ids=v[:,20:21]>>shift&255;share=(v[:,21:22]>>shift&255)/255.;w=np.zeros((len(v),len(BONES)));np.add.at(w,(np.arange(len(v))[:,None],ids),share)
    return v[:,:3].copy().view('<f4').astype(float),f,w/w.sum(1,keepdims=True)
def nearest(p,t,w,q,blur=0):
    """The joints of the closest point on a surface, for each point of q."""
    solid=tree(p,t);g=np.zeros((len(q),len(BONES)))
    for i,v in enumerate(q):
        at,_,j,_=solid.find_nearest(Vector(v));a,b,c=p[t[j]];area=lambda u,v,x:np.linalg.norm(np.cross(v-u,x-u));at=np.array(at);u=np.array([area(at,b,c),area(a,at,c),area(a,b,at)]);g[i]=u@w[t[j]]/max(u.sum(),1e-12)
    return g
def sweatshirt(p,t,w,joints):
    """The pale grey hooded sweatshirt of the kitchen, one size too large, over her swimming clothes."""
    asset=load(root/'work/clothing_hoodie.glb')['Cloth_hoodie'];q=asset.shaped({**ELIN,'corr_gender_female__muscle_min':0});f=asset.tris;g=condense(asset,q,joints);arms=g[:,[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand','fingers','tips')]].sum(1);solid=tree(p,t)
    # Longer sleeves and a longer waist.
    for s in 'rl':
        a,b=joints['fore_'+s],joints['hand_'+s];d=unit(b-a);l=(q-a)@d;on=(q[:,0]*a[0]>0)*(abs(q[:,0])>.24);q+=d*(on*smooth(.02,.20,l)*.030)[:,None]
    trunk=(arms<.35);q[:,2]-=trunk*.045*smooth(1.12,.86,q[:,2]);q+=surface_normals(q,f)*.004
    st=flatten(q,f,g,joints);o=sheet('Sweatshirt',q,f,g,st);modify(o,'SUBSURF',levels=1,boundary_smooth='ALL')
    a=clear(coords(o),solid,.007);e=edges(o);rim=np.unique(boundary(o))
    # What the maker modelled under the bust is smoothed out: thick cotton spans it.
    front=smooth(.06,-.06,a[:,1])*smooth(.86,.92,a[:,2])*(1-smooth(1.27,1.31,a[:,2]))*(1-smooth(.13,.20,abs(a[:,0])))
    back_=smooth(-.02,.05,a[:,1])*smooth(.86,.90,a[:,2])*(1-smooth(1.02,1.10,a[:,2]))*(1-smooth(.14,.20,abs(a[:,0])))
    flat=relax(e,a,60,.5,fixed=rim);a=a+(flat-a)*np.maximum(front,back_)[:,None];a=clear(a,solid,.009);put(o,a)
    under=sheet('Swimmer',p,t,w,np.zeros((len(p),2)),quads=False)
    # Ribs hold it round the wrists and the hips. The hood keeps its shape.
    away=boundary_distance(a,o);pin=np.maximum((1-smooth(.02,.06,away))*(a[:,2]<1.25)*.9,smooth(1.285,1.32,a[:,2]));pin=np.maximum(pin,.10)
    put(o,drape(o,pin,30,.030,.10,[under],mass=.32));put(o,clear(pressed(o,1),solid,.007))
    a=coords(o);arm=relax(e,grouped(o),2)[:,[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand','fingers','tips')]].sum(1)>.5
    own=w[:,[B[b+'_'+s] for s in 'rl' for b in ('upper','fore','twist','hand','fingers','tips')]].sum(1);follow=np.zeros((len(a),27))
    limbs=t[own[t].max(1)>.35];trunk_=t[own[t].min(1)<.65];follow[arm]=nearest(p,limbs,w,a[arm]);follow[~arm]=nearest(p,trunk_,w,a[~arm])
    # Hood and collar lie on the shoulders and do not nod. The cuffs do not follow single fingers.
    for s in 'rl':
        for b in ('fingers','tips'):follow[:,B['hand_'+s]]+=follow[:,B[b+'_'+s]];follow[:,B[b+'_'+s]]=0
    follow[:,2]+=follow[:,4]+.45*follow[:,3];follow[:,3]*=.55;follow[:,4]=0
    follow=relax(e,follow,5)
    for j in range(len(BONES)):
        o.vertex_groups[j].remove(list(range(len(follow))))
        for i in np.flatnonzero(follow[:,j]>.004):o.vertex_groups[j].add([int(i)],float(follow[i,j]),'REPLACE')
    grey=(.355,.350,.340);low_=coords(o)[:,2].min();v,f=cloth(o,RIB,grey,rim=.0030);cuff=np.max([((v[:,:3]-joints['fore_'+s])@(joints['hand_'+s]-joints['fore_'+s]))/((joints['hand_'+s]-joints['fore_'+s])**2).sum()*(v[:,0]*joints['fore_'+s][0]>0)*(abs(v[:,0])>.28) for s in 'rl'],0);v[:,19]=np.where((v[:,2]>low_+.10)&(cuff<.62)&(v[:,19]<.079),.075,v[:,19]);made=[(v,f)]
    on=tree(*mesh_of(o));own=dresser(o);first=lambda x,z:np.array(on.ray_cast(Vector((x,-.8,z)),Vector((0,1,0)),1.)[0])
    # The front pocket, with its two slanting openings.
    low,high=coords(o)[:,2].min()+.070,coords(o)[:,2].min()+.225;zs=np.concatenate([[high+.0005],np.linspace(high,low,15),[low-.0005]]);u=np.concatenate([[-1.004],np.linspace(-1,1,25),[1.004]])
    half=np.interp(zs,[low,low+.045,high],[.150,.150,.088]);pocket=np.array([[first(x*h,z) for x in u] for z,h in zip(zs,half)]);lift=np.full(pocket.shape[:2],.0055);lift[[0,-1]]=-.001;lift[:,[0,-1]]=-.001;lift[1]=.0035;lift[-2]=.0035;pocket[...,1]-=lift
    q,f_=grid(pocket);f_=facing(q,f_,lambda c:np.array([0,-1.,0])+0*c);hem=np.minimum((1-abs(np.tile(u,len(zs))))*np.repeat(half,len(u)),np.minimum(np.repeat(abs(zs-high),len(u)),np.repeat(abs(zs-low),len(u))));a=piece(q,f_,own,np.array(grey)*1.02,WEAVE,hem=np.minimum(.08,hem.clip(0)));made.append(a)
    # Two drawstrings.
    for s,long in ((-1,.165),(1,.190)):
        z=1.268;line=[]
        for x in np.linspace(0,1,26):h=first(s*(.036+.010*math.sin(x*2.6)+.003*math.sin(x*9)),z-long*x);line.append(h+[0,-.0045-.004*math.sin(x*math.pi),0])
        q,f_=cord(line,.0027,7,.008);made.append(piece(q,f_,own,(.52,.51,.48),WEAVE));q,f_=cord([line[-2],line[-1]+[0,0,-.010]],.0034,7,.005);made.append(piece(q,f_,own,(.52,.51,.48),WEAVE))
    joined=np.concatenate([v for v,_ in made]);faces=np.concatenate([f+first_ for (_,f),first_ in zip(made,np.cumsum([0]+[len(v) for v,_ in made]))]);shade(joined,faces,[(p,t)]);n=0
    for v,_ in made:v[:,7]=joined[n:n+len(v),7];n+=len(v)
    return made,o
def phone(joints):
    """Her phone, lying on the fingers of the right hand with its glass up."""
    o,ahead,palm,thumb,_=hold(joints,'r');F=np.column_stack([np.cross(ahead,palm),ahead,palm]);c=o+ahead*.110+joints['across_r']*.010+palm*.0455;made=[]
    p,f,n=brick((.0715,.1470,.0080),.0034,3,F,c);made.append(piece(p,f,'hand_r',(.020,.024,.032),LEATHER,n=n))
    def plate(wide,tall,up,colour,pattern,at=(0,0)):
        # Rounded corners.
        a=np.linspace(0,2*np.pi,32,endpoint=False);e=lambda v,h:np.sign(v)*np.minimum(abs(v)**.30,1)*h;q=np.concatenate([[[0,0]],np.column_stack([e(np.cos(a),wide/2),e(np.sin(a),tall/2)])])+at;q=c+q@F[:,:2].T+palm*(.004+up);i=np.arange(32)
        f=np.stack([0*i,i+1,(i+1)%32+1],1);f=facing(q,f,lambda x:palm+0*x);made.append(piece(q,f,'hand_r',colour,pattern,n=np.tile(palm,(len(q),1))))
    # The lit page: a pale chat with a darker line on top and a row of keys below. Bright at dusk, but not a lamp.
    plate(.0690,.1445,.0002,(.008,.008,.009),LEATHER);plate(.0655,.1400,.0004,(.567,.609,.672),WOOL);plate(.0655,.0150,.0006,(.176,.210,.260),WOOL,(0,.0610));plate(.0655,.0400,.0006,(.302,.319,.353),WOOL,(0,-.0490))
    for y,x,wide,colour in ((.040,-.010,.036,(.260,.286,.328)),(.026,.012,.032,(.076,.218,.370)),(.012,-.014,.028,(.260,.286,.328))):plate(wide,.0085,.0008,colour,WOOL,(x,y))
    for r in range(4):
        for k in range(10 if r<2 else 8 if r==2 else 3):x=(k-(4.5 if r<2 else 3.5 if r==2 else 1))*(.0064 if r<3 else .018);plate(.0050 if r<3 else .015,.0068,.0008,(.630,.672,.735),WOOL,(x,-.0345-.0096*r))
    return made
def throw(p,t,w,joints):
    """The blanket from the ambulance round her shoulders as she sits on the wall. It is hung on the
    first pose of elin.sit and lies on the granite behind her and beside her."""
    m,down=posed('elin.sit',0,joints);q=skinned(m,w,p);stone=SEAT_TOP+down;place=lambda b:(m[B[b]]@np.append(joints[b],1))[:3];chest,neck=place('chest'),place('neck');own=lambda *names:w[:,[B[n] for n in names]].sum(1)
    solid=tree(q,t[(own('head')<.5)[t].all(1)]);nape=neck[2]+.022;elbow=min(place('fore_l')[2],place('fore_r')[2]);foot=stone+.016
    middle=lambda z:np.column_stack([0*z,np.interp(z,[stone,stone+.25,chest[2],neck[2]],[joints['pelvis'][1]+.03,joints['pelvis'][1]+.035,chest[1]+.005,neck[1]+.005])])
    # It hangs open in front, wider and wider, so that her hands are free.
    top=lambda x:nape-.012*smooth(.9,1.5,abs(x))-.034*smooth(1.6,2.4,abs(x));gaps=lambda z,u:np.interp(z,[stone,elbow-.03,elbow+.08,chest[2],neck[2]-.05,nape],[1.50,1.20,.94,.70,.56,.80])
    def shape(angle,low):
        warp=angle+.35*np.sin(angle*1.7+.8)+.12*np.sin(angle*4.1);fold=.55*np.maximum(np.sin(warp*6.1+1.1),-.35)+.33*np.sin(warp*10.3+.3+1.4*low)+.16*np.sin(warp*16.+2.)
        return smooth(.15,.85,low)*.021*fold+.022*low,0*low
    cols=112;g=hung(solid,middle,top,foot,gaps,52,cols,.014,lambda x:.35+.9*(x<2.2),shape)
    # The rest of it lies on the stone.
    angle=np.linspace(-1,1,cols)*(math.pi-1.50);warp=angle+.35*np.sin(angle*1.7+.8)+.12*np.sin(angle*4.1);lay=[];along=np.stack([np.sin(angle),np.cos(angle)],-1);long=.055+.075*smooth(1.0,1.6,abs(angle))+.018*np.sin(angle*3.1+1)
    for u in np.linspace(0,1,9)[1:]:
        ring=g[-1].copy();ring[:,:2]+=along*(long*u+.012*np.sin(u*3)*np.sin(warp*6.1+1.1))[:,None];ring[:,2]=stone+.0135+.012*np.maximum(0,np.sin(warp*6.1+1.1+u*1.5))*math.sin(u*math.pi*.9);lay.append(ring)
    g=np.concatenate([g,np.array(lay)]);rows=len(g);follow=w.copy()
    for s in 'rl':
        follow[:,B['upper_'+s]]+=own(*[b+'_'+s for b in ('fore','twist','hand','fingers','tips')])
        for b in ('fore','twist','hand','fingers','tips'):follow[:,B[b+'_'+s]]=0
        for b in ('thigh','calf','foot','toes'):follow[:,0]+=follow[:,B[b+'_'+s]];follow[:,B[b+'_'+s]]=0
    follow[:,2]+=follow[:,3]+follow[:,4];follow[:,3:5]=0;gw=hanging(g,q,follow,.034)
    # On the stone it stays where it is.
    flat_=g.reshape(-1,3);still=smooth(stone+.16,stone+.03,flat_[:,2])[:,None];hip=np.zeros(27);hip[0]=1;gw=gw*(1-still)+hip*still
    under=sheet('Under',q,t,w,np.zeros((len(q),2)),quads=False);s_=.55;box=np.array([[x,y,z_] for z_ in (stone-.2,stone) for y in (-.215,.305) for x in (-s_,s_)]);slab=sheet('Slab',box,np.array([[4,5,7],[4,7,6],[0,1,5],[0,5,4],[2,6,7],[2,7,3],[0,4,6],[0,6,2],[1,3,7],[1,7,5]]),np.tile(hip,(8,1)),np.zeros((8,2)),quads=False)
    free=np.repeat(smooth(.12,.50,np.linspace(0,1,rows)),cols);bed=lambda a:np.column_stack([a[:,:2],np.where(abs(a[:,1]-.045)<.26,np.maximum(a[:,2],stone+.008),a[:,2])])
    return wool(g,gw,p,t,w,m,through(('elin.sit','elin.up','elin.beside','elin.wait',('elin.pull',.7)),joints),[under,slab],1-.88*free,[(q,t),mesh_of(slab)],stone=bed,kept=np.flatnonzero(flat_[:,2]<stone+.035))
def pocket(p,t,w,joints,shirt):
    """The front pocket with both hands in it, for the way home. It lies over the empty one."""
    m,_=posed('elin.road',0,joints);q=skinned(m,w,p);a=coords(shirt);g=grouped(shirt);_,f=mesh_of(shirt);b=skinned(m,g,a)
    arm=lambda x:x[:,[B[c+'_'+s] for s in 'rl' for c in ('fore','twist','hand','fingers','tips')]].sum(1);hand=w[:,[B[c+'_'+s] for s in 'rl' for c in ('hand','fingers','tips')]].sum(1);trunk=f[(arm(g)<.2)[f].all(1)];hands=t[(hand>.4)[t].all(1)]
    # Where the shirt lies, and how far the hands push it out.
    shirt_=tree(b,trunk);full=tree(q+surface_normals(q,t)*.003,hands);low=a[:,2].min();down=skinned(m,np.tile(np.eye(27)[0],(1,1)),np.array([[0,-.12,low]]))[0,2]
    zs=np.linspace(down+.215,down+.052,20);half=np.interp(zs,[zs[-1],zs[-1]+.05,zs[0]],[.158,.158,.096]);u=np.linspace(-1,1,33);rest=np.zeros((20,33));out_=np.full((20,33),np.nan)
    for i in range(20):
        for j in range(33):
            at=Vector((u[j]*half[i],-.8,zs[i]));h=shirt_.ray_cast(at,Vector((0,1,0)),1.)[0];rest[i,j]=h.y if h else rest[i,j-1];h=full.ray_cast(at,Vector((0,1,0)),1.)[0];out_[i,j]=h.y if h else np.nan
    y=np.minimum(rest,np.where(np.isnan(out_),9,out_));base=rest-.006
    for _ in range(60):
        e=np.pad(y,1,'edge');even_=(e[:-2,1:-1]+e[2:,1:-1]+e[1:-1,:-2]+e[1:-1,2:])/4;y=np.minimum(even_,np.where(np.isnan(out_),rest,np.minimum(rest,out_)));edge=smooth(0,.045,zs-zs[-1])[:,None]*smooth(0,.030,zs[0]-zs+.004)[:,None];y=base+(y-base)*np.maximum(edge,0)
    y-=.005+.009*smooth(0,.04,zs-zs[-1])[:,None]*smooth(0,.05,zs[0]-zs)[:,None]*smooth(1.,.72,abs(u))+.002*np.sin(u*9+np.arange(20)[:,None]*.5);y[-1]=rest[-1]+.002;y[0]=rest[0]+.002
    v=np.stack([u[None]*half[:,None],y,np.repeat(zs[:,None],33,1)],-1);v,f_=grid(v);f_=facing(v,f_,lambda c:np.array([0,-1.,0])+0*c);near=KDTree(len(b))
    use=np.unique(trunk)
    for i in use:near.insert(Vector(b[i]),int(i))
    near.balance();g_=np.array([np.mean([g[i] for _,i,_ in near.find_n(Vector(x),6)],0) for x in v]);hem=np.minimum(np.tile(1-abs(u),20)*np.repeat(half,33),np.repeat(np.minimum(zs[0]-zs,zs-zs[-1]),33))
    part,f_=piece(v,f_,g_,np.array([.355,.350,.340])*1.02,WEAVE,hem=np.minimum(.08,hem.clip(0)));shade(part,f_,[(b,trunk)]);part[:,7]=np.maximum(part[:,7],.55);return [(unposed(part,m),f_)]
def cuffs(p,t,w,joints):
    """The ends of the sleeves drawn down over both fists, as she sits in elin.warm."""
    m,_=posed('elin.warm',0,joints);made=[];q=skinned(m,w,p)
    for s in 'rl':
        own=w[:,[B[b+'_'+s] for b in ('twist','hand','fingers','tips')]].sum(1)>.5;f=t[own[t].all(1)];fist=np.column_stack([q,np.ones(len(q))])@np.linalg.inv(m[B['hand_'+s]]).T;fist=fist[:,:3]
        o,ahead,palm,thumb,_=hold(joints,s);solid=tree(fist,f);turns=np.linspace(0,2*np.pi,44,endpoint=False);far=((fist[np.unique(f)]-o)@ahead).max();ls=np.linspace(-.050,far+.004,20);r=np.zeros((20,44));centre=[]
        for i,l in enumerate(ls):
            c=o+ahead*l+palm*(.022*smooth(-.01,.05,l));centre.append(c)
            for j,x in enumerate(turns):
                d=math.cos(x)*palm+math.sin(x)*thumb;h=solid.ray_cast(Vector(c+d*.14),Vector(-d),.14)[0];r[i,j]=np.linalg.norm(np.array(h)-c) if h else 0
        for step in (1,2,4,6):r=np.maximum(r,(np.roll(r,step,1)+np.roll(r,-step,1))/2)
        r=np.maximum(r,.030);r[-4:]=np.maximum(r[-4:],r[-5])
        for _ in range(5):e=np.pad(np.pad(r,((0,0),(1,1)),'wrap'),((1,1),(0,0)),'edge');r=np.maximum(r,(e[1:-1,1:-1]*2+e[:-2,1:-1]+e[2:,1:-1]+e[1:-1,:-2]+e[1:-1,2:])/6)
        r+=.008+.0030*np.sin(turns*3+ls[:,None]*60)*smooth(-.03,.03,ls)[:,None]+.0018*np.sin(turns*7+ls[:,None]*-90)
        rings=[c+(r[i]+(-.004 if i==0 else 0))[:,None]*(np.cos(turns)[:,None]*palm+np.sin(turns)[:,None]*thumb) for i,c in enumerate(centre)]
        # The opening is pulled together in front of the knuckles.
        for u in (.35,.7,1.):rings.append(centre[-1]+ahead*(.010*math.sin(u*2.2)-.006*(u>.9))+(r[-1]*(1-.62*u))[:,None]*(1+.10*u*np.sin(turns*8))[:,None]*(np.cos(turns)[:,None]*palm+np.sin(turns)[:,None]*thumb))
        v,f=grid(np.array(rings),True);c=o+ahead*.04+palm*.02;f=facing(v,f,lambda x:x-c-((x-c)@ahead)[:,None]*ahead*.6);a,f=piece(v,f,'hand_'+s,(.355,.350,.340),RIB,hem=np.repeat(np.r_[np.full(8,.075),np.linspace(.058,.010,12),[.004,.002,.0]],44),st=np.column_stack([np.tile(turns*.040,23),np.repeat(np.r_[ls,ls[-1]+.01,ls[-1]+.02,ls[-1]+.03],44)]));a[-88:,7]=.35;a[:,12:15]=a[:,:3];made.append((a,f))
    return made
def elin_wears(only=None):
    """Only what she puts on and takes in her hands. Her own body is in Swimmer.bin."""
    joints={k:np.array(v,float) for k,v in json.loads((root/'work/opening/Rig.json').read_text())['joints'].items()};p,t,w=swimmer();wanted=lambda part:only is None or part in only;parts={}
    if wanted('sweatshirt') or wanted('pocket'):
        parts['sweatshirt'],shirt=sweatshirt(p,t,w,joints)
        if wanted('pocket'):parts['pocket']=pocket(p,t,w,joints,shirt)
        if not wanted('sweatshirt'):del parts['sweatshirt']
    if wanted('cuffs'):parts['cuffs']=cuffs(p,t,w,joints)
    if wanted('throw'):parts['throw']=throw(p,t,w,joints)
    if wanted('phone'):parts['phone']=phone(joints)
    for o in list(bpy.data.objects):bpy.data.objects.remove(o)
    return parts


if __name__=='__main__':
    target=Path(args[args.index('--to')+1]) if '--to' in args else out
    target.mkdir(parents=True,exist_ok=True)
    everybody=list(PEOPLE)+['elin'];chosen={}
    for a in args:
        who,_,part=a.partition('.')
        if who in everybody:
            if part:assert part in EXTRA[who],part
            chosen.setdefault(who,set()).add(part)
    chosen=chosen or {who:{''} for who in everybody}
    cover=hair_sheet()
    # What the game already has. Whatever is not asked for goes back as it was.
    people={};saved={}
    if (target/'Cast.json').exists():
        info=json.loads((target/'Cast.json').read_text());raw=(target/'Cast.bin').read_bytes();m=info['vertices']
        points=np.frombuffer(raw,'<u4',m*24).reshape(m,24);lines=np.frombuffer(raw,'<u4',offset=m*96)
        for who,entry in info['people'].items():
            saved[who]=entry['rest'],{}
            for part in entry['parts']:
                used,f=np.unique(lines[part['first']:part['first']+part['count']],return_inverse=True)
                saved[who][1][part['name']]=[(points[used],f.reshape(-1,3))]
    # Elin has only extra parts. One that is no longer made does not stay behind.
    cast={who:{part:l for part,l in parts.items() if who!='elin' or part in EXTRA['elin']} for who,(_,parts) in saved.items()}
    for who,parts in chosen.items():
        made=(elin_wears if who=='elin' else lambda only:person(who,only))(None if '' in parts else parts)
        made={part:[(pack(v).view('<u4'),f) for v,f in pieces] for part,pieces in made.items()}
        cast[who]=made if '' in parts else {**cast.get(who,{}),**made}
        print('PERSON',who,sum(len(v) for l in made.values() for v,_ in l),'vertices',{k:sum(len(f) for _,f in l) for k,l in made.items()},'triangles')
    stream=[];index=[];count=total=0
    for who in sorted(cast,key=everybody.index):
        entry=[]
        for part,pieces in cast[who].items():
            first=total
            for v,f in pieces:
                assert np.isfinite(v.view('<f4')[:,:20]).all() and f.max()<len(v)
                index.append((f+count).ravel());stream.append(v);count+=len(v);total+=f.size
            entry.append(dict(name=part,first=first,count=total-first,**(dict(extra=True) if part in EXTRA.get(who,()) else {})))
        own=rigs[who][0] if who in rigs else json.loads((root/'work/opening/Rig.json').read_text())['joints']
        rest=saved[who][0] if who in saved and '' not in chosen.get(who,()) else [np.round(own[b],5).tolist() for b in BONES]
        people[who]=dict(rest=rest,parts=entry)
    data=np.concatenate(stream).astype('<u4');order=np.concatenate(index).astype('<u4')
    (target/'Cast.bin').write_bytes(data.tobytes()+order.tobytes())
    (target/'Cast.json').write_text(json.dumps(dict(vertices=len(data),indices=len(order),people=people)))
    print('CAST',data.shape,len(order),target)
