"""Build the seven people around Elin in scene 2 from CC0 bodies, garments and hair.

Everyone is the same smooth body with other proportions, on Elin's 27 joints. Each
person gets a body, clothes, eyes and hair, and the joints their movements are fitted
to. Tools/Shallows/README.md says who they are and how the files are laid out.

    blender -b --factory-startup -P Tools/Cast/cast.py [-- --rigs | tomas sara ... --to folder]
"""
from pathlib import Path
import bpy, json, math, sys
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import numpy as np
root=Path(__file__).resolve().parents[2]
work=root/'work/cast'
out=root/'Sources/Kitchen/Stage/Pier'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []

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
WEAVE,CHECK,DENIM,VISIBLE,LEATHER,SWIM,WOOL=range(7)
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
}
def boundary_distance(p,o):
    """Distance from each point to the nearest hem."""
    b=boundary(o);q=coords(o)
    line=np.concatenate([q[b[:,0]]*(1-t)+q[b[:,1]]*t for t in np.linspace(0,1,5)])
    k=KDTree(len(line))
    for i,v in enumerate(line):k.insert(Vector(v),i)
    k.balance()
    return np.array([k.find(Vector(v))[2] for v in p])
def cloth(o,pattern,colour,rim=.0022,bands=()):
    """Turn a finished garment into vertices, with its hems folded over."""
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
    a=vertices(p,n,w,CLOTH)
    a[:,8:10]=st;a[:,10]=np.where(band>0,VISIBLE,pattern);a[:,11]=band;a[:,12:15]=p
    a[:,16:19]=colour(p) if callable(colour) else colour
    a[:,19]=np.minimum(.08,boundary_distance(p,line))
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
        side=smooth(.07,.17,abs(q[:,0]))
        q[:,2]-=look['longer']*low*(1-.45*side)*(1+.5*(q[:,1]<0)*(1-side)*(name=='shirt'))
    if name in ('jacket','shirt'):q=buttoned(asset,q,1.36 if name=='shirt' else 1.315);n=surface_normals(q,t)
    if look.get('wider'):q=q+n*look['wider']
    st=flatten(q,t,w,joints)
    if look.get('waist'):
        data=np.concatenate([q,w,st],1)
        top=q[:,2].max()-look['waist']
        data,t,f=slice_at(data,t,top+.10*data[:,1]-data[:,2])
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
    if name=='shirt':a=cuffed(a,form,joints)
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
        put(o,drape(o,pin,frames,loose,bend,[solid]))
        # Gathers run out softly where the cloth is sewn on.
        near=relax(edges(o),np.minimum(1,pin*(1-pin)*8)[:,None],4)
        a=coords(o);put(o,a+(relax(edges(o),a,16)-a)*np.minimum(1,near*1.9))
        put(o,clear(pressed(o,look.get('press',1)),form,.004))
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
    v,f=cloth(o,look['pattern'],look['colour'],bands=tapes(name,joints,k,tree(*mesh_of(o))) if look.get('tapes') else ())
    return v,f,o
def tapes(name,joints,k,surface):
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
    trunk=lambda p,w:w[:,arms].sum(1)<.5
    level=lambda z:lambda p,w:np.where(trunk(p,w),half-abs(p[:,2]-z),-1.)
    low,high=top-.40*k,top-.23*k
    def brace(p,w):
        f=np.where(trunk(p,w),np.minimum(half-abs(abs(p[:,0])-.115*k),p[:,2]-high-half),-1.)
        # Not on the collar, which has another layer beneath it.
        for i in np.flatnonzero((p[:,2]>top-.06*k)&(abs(p[:,0])<.18*k)):
            d=surface.find_nearest(Vector(p[i]))[1]
            if surface.ray_cast(Vector(p[i])-d*.002,-d,.035)[0]:f[i]=-1
        return f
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

def expression(name,index):
    """A MakeHuman expression on the body's vertices, in metres before scaling."""
    import gzip
    e=np.zeros((20000,3))
    with gzip.open(root/f'work/mpfb2-master/src/mpfb/data/targets/expression/units/caucasian/{name}.target.gz','rt') as f:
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

def person(name):
    joints,place=rigs[name];look=PEOPLE[name];face=LOOKS[name];k=look['height']/1.70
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
    clothes=[]
    for item,settings in WEAR[name]:
        if item=='suit':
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
        solid=(tree(v[:,:3],f),o)
        for i,(v0,f0,name0) in enumerate(clothes):
            if name0=='shoes':
                # Only a little of the ankle is kept inside the trouser legs, drawn in to clear them.
                rim=coords(o)[np.unique(boundary(o))];hem=rim[rim[:,2]<.3*k,2].max() if item=='jeans' else 1.
                q=v0[:,:3].copy();axis=np.array([joints['foot_l'][:2]*[s_,1] for s_ in np.sign(q[:,0])])+[0,.012*k]
                q[:,:2]=axis+(q[:,:2]-axis)*(1-.22*smooth(hem-.018*k,hem+.012*k,q[:,2]))[:,None]
                f0=f0[(q[f0,2]<hem+.035*k).any(1)];v0[:,:3]=q
            q,kept,_=conceal(v0[:,:3],v0[:,4:7],f0,solid,.12,*((.006*k,.007,.012) if name0=='shoes' else (.10*k,)))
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
        if item=='suit':continue
        loose=item in ('shorts','jacket')
        p2,left,far=conceal(p,n,t,(solid,o),.075,(.055 if loose else .030)*k,**(dict(back=.009,deeper=.38) if item=='shorts' else {}))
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
    # Hair, brows and lashes. The scalp beneath is coloured, so nothing shines through.
    skull=tree(place(body),t[(body.weight('head')[t]>.5).all(1)])
    strands=[]
    for style in ('short04','bob02') if face.get('wet') else (face['hair'],):strands.append(groom(face,joints,place,k,skull,style))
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
    parts={'body':[compact(a,kept)],'clothes':[compact(v,f) for v,f,_ in clothes],'eyes':[compact(ball,et)],'hair':strands}
    if name=='medic':
        # Blue gloves: the hands themselves, in rubber.
        v,f=parts['body'][0]
        palm=w[:,[B[b+'_'+s] for s in 'rl' for b in ('hand','fingers','tips')]].sum(1)
        used=np.unique(kept);on=(palm[used]>.35)[f].all(1)
        g,gf=compact(v,f[on]);g[:,3]=CLOTH;g[:,:3]+=g[:,4:7]*.0008;g[:,12:15]=g[:,:3];g[:,8:10]=np.column_stack([g[:,0]+g[:,1],-g[:,2]])
        g[:,10]=LEATHER;g[:,11]=0;g[:,16:20]=(.045,.135,.330,.08);g[:,28:30]=0
        parts['body']=[compact(v,f[~on])];parts['clothes'].append((g,gf));tight=np.zeros(len(parts['body'][0][0]))
    # Shade everybody in one piece, skin against cloth.
    solid=parts['body']+[x for x,(_,_,i) in zip(parts['clothes'],clothes+[(0,0,'gloves')]) if i!='cord']
    joined=np.concatenate([v for v,_ in solid]);faces=np.concatenate([f+first for (_,f),first in zip(solid,np.cumsum([0]+[len(v) for v,_ in solid]))])
    shade(joined,faces)
    first=0
    for v,_ in solid:v[:,7]=joined[first:first+len(v),7];first+=len(v)
    v=parts['body'][0][0];v[:,7]=np.maximum(v[:,7],.78*tight)
    if name=='sara':parts['blanket']=[blanket(p0,w0,t,joints,k,(.215,.220,.232))]
    for o in list(bpy.data.objects):bpy.data.objects.remove(o)
    return {part:parts[part] for part in ('body','clothes','blanket','eyes','hair') if part in parts}
KEY=np.array([1,1<<20,1<<40])

if __name__=='__main__':
    chosen=[a for a in args if a in PEOPLE] or list(PEOPLE)
    target=Path(args[args.index('--to')+1]) if '--to' in args else out
    target.mkdir(parents=True,exist_ok=True)
    cover=hair_sheet()
    cast={name:person(name) for name in chosen}
    stream=[];index=[];people={};count=0
    for name,parts in cast.items():
        entry=[]
        for part,pieces in parts.items():
            first=sum(map(len,index))
            for v,f in pieces:
                assert np.isfinite(v).all() and f.max()<len(v)
                index.append((f+count).ravel());stream.append(v);count+=len(v)
            entry.append(dict(name=part,first=first,count=sum(map(len,index))-first))
        people[name]=dict(rest=[np.round(rigs[name][0][b],5).tolist() for b in BONES],parts=entry)
        print('PERSON',name,sum(len(v) for l in parts.values() for v,_ in l),'vertices',sum(len(f) for l in parts.values() for _,f in l),'triangles',{k:sum(len(v) for v,_ in l) for k,l in parts.items()})
    data=pack(np.concatenate(stream));order=np.concatenate(index).astype('<u4')
    (target/'Cast.bin').write_bytes(data.tobytes()+order.tobytes())
    (target/'Cast.json').write_text(json.dumps(dict(vertices=len(data),indices=len(order),people=people)))
    print('CAST',data.shape,len(order),target)
