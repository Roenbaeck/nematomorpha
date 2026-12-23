"""Build the full-body Elin for the pier from the kitchen's head and groom.

The refined face, hair, eyes and teeth come straight out of Elin.bin. The limbs are
a smoothed CC0 body with relaxed hands. The swim top and shorts are separate cloth,
draped over the body by Blender's solver, so hems, folds and thickness are real.
motion.py animates the result with the joint positions written to Rig.json.
"""
from pathlib import Path
from hashlib import sha1
import bpy, bmesh, json, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import numpy as np
root=Path(__file__).resolve().parents[2]
stage=root/'Sources/Kitchen/Stage'
out=stage/'Pier'
(root/'work/opening').mkdir(parents=True,exist_ok=True)

SIDE=['clavicle','upper','fore','twist','hand','fingers','tips','thigh','calf','foot','toes']
BONES=['pelvis','spine','chest','neck','head']+[b+'_'+s for s in 'rl' for b in SIDE]
B={name:i for i,name in enumerate(BONES)}
# Material numbers shared with Lake.metal.
SKIN,FACE,EYE,TEETH,TONGUE,TOP,LASH,CARD,GROOM,SHORTS,CORD,FRAME,LENS,GASKET,CLIP=range(15)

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

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'work/base_body.glb'))
source=bpy.data.objects['Body']
keys=source.data.shape_keys.key_blocks
def array(key):
    a=np.empty(3*len(key.data),dtype='f')
    key.data.foreach_get('co',a)
    return a.reshape(-1,3).astype(float)
base=array(keys[0])
p=base.copy()
for name,w in {'gender_female':1.,'face_jaw_width_decr':.12,'face_chin_incr':.12,'face_nose_width_decr':.16,
       'face_eye_tilt_incr':.12,'face_lips_incr':.28,'face_cheekbones_incr':.32,'face_mouth_width_incr':.09}.items():
    p+=w*(array(keys[name])-base)
# A lighter frame than the kitchen's, hidden there under the hoodie. Never touch the face.
body=1-smooth(1.25,1.325,p[:,2])
for name,w in {'muscle_min':.34,'corr_gender_female__muscle_min':.34,'weight_min':.27,
               'corr_gender_female__weight_min':.27,'breast_cup_min':.75}.items():
    p+=(w*body)[:,None]*(array(keys[name])-base)
raw_weights=np.zeros((len(p),len(source.vertex_groups)))
for i,v in enumerate(source.data.vertices):
    for g in v.groups:raw_weights[i,g.group]=g.weight
group={g.name:g.index for g in source.vertex_groups}
def weight(name):return raw_weights[:,group[name]]
def between(a,b):
    w=weight(a)*weight(b)
    return (p*w[:,None]).sum(0)/w.sum()

joints={'pelvis':[0,0,.824],'spine':[0,.018,.93],'chest':[0,.008,1.052],'neck':[0,-.008,1.352],'head':[0,-.036,1.432]}
# Relax the hands. Each knuckle bends in a chain, and the fingers close up a little.
for s,sign in [('r',-1),('l',1)]:
    joints.update({
        'clavicle_'+s:[sign*.022,-.021,1.290],'upper_'+s:[sign*.160,-.018,1.271],
        'fore_'+s:[sign*.315,-.018,1.09],'twist_'+s:[sign*.315,-.018,1.09],'hand_'+s:[sign*.427,-.155,.963],
        'thigh_'+s:[sign*.094,-.005,.823],'calf_'+s:[sign*.135,-.037,.447],
        'foot_'+s:[sign*.171,-.022,.066],'toes_'+s:list(between('foot_'+s,'ball_'+s))})
    wrist=np.array(joints['hand_'+s])
    knuckles={f:[between('hand_'+s,f+'_01_'+s)]+[between(f'{f}_0{i}_{s}',f'{f}_0{i+1}_{s}') for i in (1,2)]
              for f in ('index','middle','ring','pinky')}
    ahead=unit(knuckles['middle'][1]-wrist)
    across=unit(knuckles['pinky'][0]-knuckles['index'][0])
    palm=unit(np.cross(ahead,across))
    thumb=(p*weight('thumb_03_'+s)[:,None]).sum(0)/weight('thumb_03_'+s).sum()
    if np.dot(palm,thumb-wrist)<0:palm=-palm
    across=unit(np.cross(palm,ahead))
    bend=np.sign(np.dot(turn(across,.1)@ahead,palm))
    q=p.copy()
    for f,close,amounts in [('index',.5,(.16,.30,.19)),('middle',0,(.24,.37,.23)),
                            ('ring',.5,(.31,.42,.27)),('pinky',.55,(.37,.45,.30))]:
        direction=knuckles[f][2]-knuckles[f][0]
        flat=direction-palm*np.dot(direction,palm)
        reference=knuckles['middle'][2]-knuckles['middle'][0]
        reference=reference-palm*np.dot(reference,palm)
        spread=math.atan2(np.dot(np.cross(flat,reference),palm),np.dot(flat,reference))*close
        m=np.eye(4)
        for i,(center,a) in enumerate(zip(knuckles[f],amounts)):
            r=turn(across,bend*a)
            if i==0:r=turn(palm,spread)@r
            step=np.eye(4);step[:3,:3]=r;step[:3,3]=center-r@center
            m=m@step
            w=weight(f'{f}_0{i+1}_{s}')[:,None]
            q+=w*((p@m[:3,:3].T+m[:3,3])-p)
    p=q
    joints['fingers_'+s]=np.mean([k[0] for k in knuckles.values()],axis=0).tolist()
    joints['tips_'+s]=np.mean([k[1] for k in knuckles.values()],axis=0).tolist()
    joints['ahead_'+s]=ahead.tolist();joints['palm_'+s]=palm.tolist();joints['across_'+s]=(across*bend).tolist()

# Condense the source skeleton, then hand the lower half of each forearm to a twist
# joint. It takes up part of the wrist's roll so the cuffs do not wring.
rig=np.zeros((len(p),len(BONES)))
for name,i in group.items():
    w=raw_weights[:,i]
    s=name[-1]
    stem=name[:-2]
    if name in ('Root','pelvis'):rig[:,0]+=w
    elif name in ('spine_01','spine_02'):rig[:,1]+=w
    elif name=='spine_03':rig[:,2]+=w
    elif name=='neck_01':rig[:,3]+=w
    elif name=='head':rig[:,4]+=w
    elif stem=='lowerarm':
        a,b=np.array(joints['fore_'+s]),np.array(joints['hand_'+s])
        t=smooth(.12,.94,((p-a)@(b-a))/np.dot(b-a,b-a))
        rig[:,B['fore_'+s]]+=w*(1-t);rig[:,B['twist_'+s]]+=w*t
    else:
        target={'clavicle':'clavicle','upperarm':'upper','hand':'hand','thigh':'thigh','calf':'calf','foot':'foot','ball':'toes'}.get(stem)
        if target is None:target='hand' if stem.startswith('thumb') else ('fingers' if stem.endswith('01') else 'tips')
        rig[:,B[target+'_'+s]]+=w
rig/=np.maximum(1e-8,rig.sum(1,keepdims=True))

# One welded quad mesh for the skin and for cutting the clothes.
mesh=source.data
tris=np.array([t.vertices[:] for t in mesh.loop_triangles],dtype=int)
uv=np.zeros((len(p),2))
for l,t in zip(mesh.loops,mesh.uv_layers.active.data):uv[l.vertex_index]=(t.uv.x,1-t.uv.y)
scene=bpy.context.scene
def activate(o):
    for x in bpy.context.selected_objects:x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active=o
def make(name,coords,faces,weights):
    m=bpy.data.meshes.new(name)
    m.from_pydata(coords.tolist(),[],faces.tolist())
    o=bpy.data.objects.new(name,m)
    scene.collection.objects.link(o)
    for b in BONES:o.vertex_groups.new(name=b)
    for j in range(len(BONES)):
        for i in np.flatnonzero(weights[:,j]>.002):o.vertex_groups[j].add([int(i)],float(weights[i,j]),'REPLACE')
    return o
skin=make('Skin',p,tris,rig)
layer=skin.data.uv_layers.new(name='UV')
loops=np.empty(len(skin.data.loops),dtype=int)
skin.data.loops.foreach_get('vertex_index',loops)
layer.data.foreach_set('uv',uv[loops].ravel())
activate(skin)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=1e-5)
bpy.ops.mesh.tris_convert_to_quads(face_threshold=.8,shape_threshold=.8,uvs=True)
bpy.ops.object.mode_set(mode='OBJECT')
for face in skin.data.polygons:face.use_smooth=True

def cut(name,keep,planes):
    """Copy part of the skin, trimmed on exact planes so every hem is a clean loop."""
    o=skin.copy();o.data=skin.data.copy();o.name=name
    scene.collection.objects.link(o)
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if not keep(f.calc_center_median())],context='FACES')
    for point,normal,region in planes:
        faces=[f for f in bm.faces if region(f.calc_center_median())]
        geom=list({v for f in faces for v in f.verts}|{e for f in faces for e in f.edges})+faces
        bmesh.ops.bisect_plane(bm,geom=geom,plane_co=point,plane_no=normal,clear_outer=True,dist=1e-5)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    # Keep only the large connected sheet. Loose slivers would fall out of the drape.
    seen=set();islands=[]
    for v in bm.verts:
        if v in seen:continue
        stack=[v];island=[]
        while stack:
            u=stack.pop()
            if u in seen:continue
            seen.add(u);island.append(u)
            stack.extend(e.other_vert(u) for e in u.link_edges)
        islands.append(island)
    islands.sort(key=len)
    for island in islands[:-1]:bmesh.ops.delete(bm,geom=island,context='VERTS')
    # Even out the weave. Tight rings of vertices would print through as puckers.
    rim={v for e in bm.edges if len(e.link_faces)<2 for v in e.verts}
    bmesh.ops.remove_doubles(bm,verts=[v for v in bm.verts if v not in rim],dist=.0085)
    bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>.013],cuts=1,use_grid_fill=True)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
    bm.normal_update()
    bm.to_mesh(o.data);bm.free()
    return o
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
def relax(o,a,steps,amount=.5,fixed=None):
    e=edges(o)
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
SOLVER=1  # Raise this after changing the cloth settings to discard cached drapes.
def drape(o,pinned,frames,loose,bend,colliders):
    """Let the garment settle with a little spare cloth, then leave it in place."""
    state=[coords(o),pinned]+[coords(x) for x in colliders]
    key=sha1(b''.join(np.round(x,6).tobytes() for x in state)+repr((frames,loose,bend,SOLVER)).encode()).hexdigest()[:16]
    saved=root/f'work/opening/drape-{key}.npy'
    if saved.exists():return np.load(saved)
    pin=o.vertex_groups.new(name='pin')
    for i in np.flatnonzero(pinned>.01):pin.add([int(i)],float(pinned[i]),'REPLACE')
    m=o.modifiers.new('Drape','CLOTH')
    c=m.settings
    c.quality=7;c.mass=.13;c.air_damping=2.5
    c.tension_stiffness=c.compression_stiffness=11;c.shear_stiffness=4;c.bending_stiffness=bend
    c.tension_damping=c.compression_damping=9;c.shear_damping=6
    c.shrink_min=c.shrink_max=-loose
    c.vertex_group_mass='pin';c.pin_stiffness=1.4
    m.collision_settings.collision_quality=3
    m.collision_settings.distance_min=.0022
    m.point_cache.frame_start=1;m.point_cache.frame_end=frames
    for x in colliders:
        if not any(q.type=='COLLISION' for q in x.modifiers):
            x.modifiers.new('Contact','COLLISION')
            x.collision.thickness_outer=.0022;x.collision.cloth_friction=9
    for f in range(1,frames+1):scene.frame_set(f)
    result=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a=np.empty(3*len(result.data.vertices),dtype='f')
    result.data.vertices.foreach_get('co',a)
    a=a.reshape(-1,3).astype(float)
    o.modifiers.remove(m)
    scene.frame_set(0)
    assert np.isfinite(a).all()
    np.save(saved,a)
    return a

# Swim shorts: a drawstring waist and two loose legs ending above the knee.
hip=lambda c:abs(c.x)<.33 and .3<c.z<1.0
thigh_axis=lambda s:Vector((s*.041,-.032,-.376)).normalized()
planes=[(Vector((0,0,.935)),Vector((0,-.10,1)).normalized(),lambda c:True)]
planes+=[(Vector((s*.128,-.03,.545)),thigh_axis(s),(lambda s:lambda c:c.x*s>0 and c.z<.72)(s)) for s in (-1,1)]
shorts=cut('Shorts',hip,planes)
rest_shorts=coords(shorts)
n=normals(shorts)
a=relax(shorts,rest_shorts+n*.004,5,.5)
low=smooth(.845,.56,a[:,2])
for s in (-1,1):
    leg=a[:,0]*s>0
    t=np.clip((.823-a[:,2])/.376,0,1)[:,None]
    axis=np.array([s*.098,-.006,0])+t*np.array([s*.037,-.030,0])
    away=(a-axis)*[1,1,0]
    grow=(.0065+.0165*low)[:,None]*unit(away)
    inner=smooth(-.004,.028,a[:,0]*s)[:,None]
    a[leg]+=(grow*(.25+.75*inner))[leg]
put(shorts,a)
draped=drape(shorts,smooth(.905,.925,a[:,2]),26,.032,.11,[skin])
put(shorts,draped)

# Long-sleeved swim top. The hem falls over the drawstring. It is a lined, supportive
# rash guard, so it drapes over a plain dress form instead of the anatomy underneath.
form=skin.copy();form.data=skin.data.copy();form.name='Form'
for m in list(form.modifiers):form.modifiers.remove(m)
scene.collection.objects.link(form)
q=coords(form)
facing=normals(form)[:,1]
chest=np.flatnonzero((facing<-.12)&(q[:,2]>.84)&(q[:,2]<1.33)&(abs(q[:,0])<.185)&(q[:,1]<.01))
original=q[chest].copy()
hold=smooth(-.12,-.40,facing[chest])*smooth(.86,.92,original[:,2])*(1-smooth(1.25,1.31,original[:,2]))*(1-smooth(.14,.18,abs(original[:,0])))
# Space the threads evenly, then lay them on the outer of two blurs of the front
# surface. Fabric spans the hollows and shows none of the shape beneath it.
outside=np.ones(len(q),bool);outside[chest]=False
even=relax(form,q,90,.5,fixed=np.flatnonzero(outside))[chest]
q[chest]+=(even-original)*hold[:,None]*[1,0,1]
gap2=((q[chest][:,None,[0,2]]-original[None][:,:,[0,2]])**2).sum(2)
def spread(r):
    k=np.exp(-gap2/(2*r*r))
    return k@original[:,1]/k.sum(1)
level=np.minimum(spread(.030),spread(.060)-.005)
q[chest,1]+=(level-q[chest,1])*hold
put(form,relax(form,q,3,.5))
def upper(c):
    return abs(c.x)<.30 and .84<c.z<1.40 or abs(c.x)>=.13 and c.z>.93 and c.z<1.40 and abs(c.x)<.45
planes=[(Vector((0,0,.868)),Vector((0,.06,-1)).normalized(),lambda c:abs(c.x)<.30 and c.z<1.0),
        (Vector((0,-.05,1.339)),Vector((0,-.36,1)).normalized(),lambda c:abs(c.x)<.12 and c.z>1.26)]
for s in (-1,1):
    e,w=[np.array(joints[k+('_l' if s>0 else '_r')]) for k in ('fore','hand')]
    planes.append((Vector(e+(w-e)*.945),Vector(unit(w-e)),(lambda s:lambda c:c.x*s>.29)(s)))
skin_mesh=skin
skin=form
top=cut('Top',upper,planes)
skin=skin_mesh
rest_top=coords(top)
n=normals(top)
hem=smooth(1.09,.90,rest_top[:,2])*(abs(rest_top[:,0])<.27)
# Bridge the small of the back and the chest like fabric instead of a second skin.
a=relax(top,rest_top+n*.0042,14,.5,fixed=np.unique(boundary(top)))
gap=np.maximum(0,.0042-((a-rest_top)*n).sum(1))
a+=n*(gap+.0105*hem+.0016)[:,None]
sleeve=smooth(.19,.26,abs(rest_top[:,0]))*(rest_top[:,2]>.93)
a+=n*(.0034*sleeve)[:,None]
put(top,a)
edge=np.unique(boundary(top))
near=KDTree(len(edge))
for i in edge:near.insert(Vector(rest_top[i]),int(i))
near.balance()
distance=np.array([near.find(Vector(q))[2] for q in rest_top])
stay=np.where(rest_top[:,2]>1.29,1-smooth(.004,.03,distance),0)
stay=np.maximum(stay,np.where(abs(rest_top[:,0])>.33,1-smooth(.004,.02,distance),0))
draped=drape(top,stay,30,.022,.09,[form,shorts])
# The lining evens out the front panel.
lined=relax(top,draped,40,.5,fixed=np.unique(boundary(top)))
panel=smooth(.0,-.05,draped[:,1])*smooth(1.02,1.08,draped[:,2])*(1-smooth(1.24,1.30,draped[:,2]))*(1-smooth(.12,.16,abs(draped[:,0])))
draped=draped+(lined-draped)*panel[:,None]+np.array([0,-.0035,0])*panel[:,None]
put(top,draped)

bvh={}
def tree(o):
    if o.name not in bvh:
        q=coords(o)
        bvh[o.name]=BVHTree.FromPolygons(q.tolist(),[f.vertices[:] for f in o.data.polygons])
    return bvh[o.name]

parts=[];faces=[];ranges={}
def append(data,index,label):
    data=np.asarray(data,float)
    first=sum(f.size for f in faces)
    index=np.asarray(index,int).ravel()+sum(len(v) for v in parts)
    faces.append(index);parts.append(data)
    ranges.setdefault(label,[]).append((first,index.size))
def vertices(count,kind):
    """p kind | normal ao | uv pigment lane | jaw | smile | four joints | four weights | blink y z"""
    a=np.zeros((count,30))
    a[:,3]=kind;a[:,7]=1
    return a
def bind(a,weights):
    ids=np.argsort(-weights,axis=1)[:,:4]
    w=np.take_along_axis(weights,ids,axis=1)
    a[:,20:24]=ids;a[:,24:28]=w/np.maximum(1e-8,w.sum(1,keepdims=True))
    return a
def finished(o,kind,label,rest=None,rim=0,levels=1,drop=None):
    """Subdivide, fold the hem over and flatten into the vertex stream."""
    activate(o)
    s=o.modifiers.new('Round','SUBSURF');s.levels=s.render_levels=levels
    s.boundary_smooth='ALL'
    if rim:
        q=o.modifiers.new('Hem','SOLIDIFY');q.thickness=rim;q.offset=-1;q.use_rim_only=True;q.use_rim=True
    graph=bpy.context.evaluated_depsgraph_get()
    def evaluate():
        graph.update()
        e=o.evaluated_get(graph);m=e.to_mesh()
        m.calc_loop_triangles()
        c=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('co',c)
        return e,m,c.reshape(-1,3).astype(float)
    e,m,c=evaluate()
    nn=np.empty(3*len(m.vertices),dtype='f');m.vertices.foreach_get('normal',nn)
    t=np.empty(3*len(m.loop_triangles),dtype=int);m.loop_triangles.foreach_get('vertices',t)
    corner=np.empty(3*len(m.loop_triangles),dtype=int);m.loop_triangles.foreach_get('loops',corner)
    w=np.zeros((len(c),len(BONES)))
    for i,v in enumerate(m.vertices):
        for g in v.groups:
            if g.group<len(BONES):w[i,g.group]=g.weight
    st=np.empty(2*len(m.loops),dtype='f');m.uv_layers.active.data.foreach_get('uv',st)
    st=st.reshape(-1,2)
    e.to_mesh_clear()
    a=bind(vertices(len(c),kind),w)
    a[:,:3]=c;a[:,4:7]=unit(nn.reshape(-1,3).astype(float))
    if rest is not None:
        put(o,rest)
        e,m,c=evaluate()
        a[:,12:15]=c
        e.to_mesh_clear()
    # Split vertices only where the texture seam requires it.
    pairs=np.column_stack([t,np.round(st[corner]*8192).astype(int)])
    u,first,inverse=np.unique(pairs,axis=0,return_index=True,return_inverse=True)
    a=a[u[:,0]];a[:,8:10]=st[corner[first]]
    index=inverse.reshape(-1,3)
    if drop is not None:
        index=index[~drop(a[:,:3])[index].all(1)]
        used,index=np.unique(index,return_inverse=True)
        a=a[used];index=index.reshape(-1,3)
    append(a,index,label)
    return a

# Weights glide over a wider area on cloth than on skin.
for o,steps in ((shorts,6),(top,3)):
    w=np.zeros((len(o.data.vertices),len(BONES)))
    for i,v in enumerate(o.data.vertices):
        for g in v.groups:
            if g.group<len(BONES):w[i,g.group]=g.weight
    w=relax(o,w,steps,.5);w/=w.sum(1,keepdims=True)
    for j in range(len(BONES)):
        o.vertex_groups[j].remove(list(range(len(w))))
        for i in np.flatnonzero(w[:,j]>.004):o.vertex_groups[j].add([int(i)],float(w[i,j]),'REPLACE')

arm_axis={s:[np.array(joints[k+'_'+s]) for k in ('fore','hand')] for s in 'rl'}
def hidden(q):
    x,y,z=q.T
    ax=abs(x)
    covered=(z>.60)&(z<1.31)&(ax<.30)
    for e,w in arm_axis.values():
        t=(q-e)@(w-e)/np.dot(w-e,w-e)
        covered|=(ax>.15)&(np.sign(x)==np.sign(e[0]))&(z>.93)&(t<.84)
    return covered|(z>1.31)
limbs=finished(skin,SKIN,'skin',drop=hidden)
def lace(a,o_rest,cloth):
    """Distance to the nearest hem in metres, used to place the stitching."""
    k=KDTree(len(cloth))
    for i,q in enumerate(cloth):k.insert(Vector(q),i)
    k.balance()
    return np.array([k.find(Vector(q))[2] for q in o_rest])
def hemline(o,rest):
    b=boundary(o)
    return np.concatenate([rest[b[:,0]]*(1-t)+rest[b[:,1]]*t for t in np.linspace(0,1,7)])
for o,rest,kind,label in ((shorts,rest_shorts,SHORTS,'shorts'),(top,rest_top,TOP,'top')):
    line=hemline(o,rest)
    a=finished(o,kind,label,rest=rest,rim=.0022)
    a[:,16]=np.minimum(.08,lace(a,a[:,12:15],line))

# The kitchen already has a carefully refined head. Use it unchanged, 60 mm lower.
meta=json.loads((stage/'Elin.json').read_text())
raw=np.fromfile(stage/'Elin.bin',dtype='<f4',count=meta['vertices']*48).reshape(-1,48).astype(float)
index=np.fromfile(stage/'Elin.bin',dtype='<u4',offset=meta['vertices']*192)
def section(i):
    part=meta['parts'][i]
    t=index[part['first']:part['first']+part['count']].reshape(-1,3)
    if i==0:
        q=raw[:,:3]
        t=t[((q[t,2]>1.362)&(abs(q[t,0])<.12)&(raw[t,3]>.0)).all(1)]
    used,f=np.unique(t,return_inverse=True)
    v=raw[used].copy();v[:,2]-=.06
    return v,f.reshape(-1,3)
near=KDTree(len(p))
for i,q in enumerate(p):near.insert(Vector(q),i)
near.balance()
head=np.eye(len(BONES))[B['head']]
for i,kind in ((0,FACE),(1+1,EYE),(3,TEETH),(4,TONGUE),(5,LASH),(6,CARD),(7,GROOM)):
    v,f=section(i)
    a=vertices(len(v),kind)
    a[:,:3]=v[:,:3];a[:,4:7]=unit(v[:,4:7]);a[:,8:10]=v[:,8:10]
    w=np.repeat(head[None],len(v),axis=0)
    if kind==FACE:
        w=np.array([rig[near.find(Vector(q))[1]] for q in v[:,:3]])
        lift=smooth(1.375,1.405,v[:,2])[:,None]
        w=w*(1-lift)+head*lift
        a[:,7]=v[:,11];a[:,11]=v[:,7]
        a[:,12:15]=v[:,12:15];a[:,16:19]=v[:,28:31];a[:,28:30]=v[:,17:19]
    elif kind==LASH:a[:,28:30]=v[:,17:19]
    elif kind in (TEETH,TONGUE):a[:,12:15]=v[:,12:15]
    elif kind==GROOM:
        a[:,10]=v[:,11];a[:,11]=v[:,20]
        a[:,12:15]=v[:,12:15];a[:,16:20]=v[:,16:20]
    append(bind(a,w),f,{FACE:'face',GROOM:'groom'}.get(kind,'features'))
    if kind==FACE:face_tree=BVHTree.FromPolygons(v[:,:3].tolist(),f.tolist())
    if kind==GROOM:
        cap=v[:,18]>.5
        hair_tree=BVHTree.FromPolygons(v[:,:3].tolist(),f[cap[f].all(1)].tolist())

def surface(points,kind,closed=False,label='goggles',weights=head,flip=False,toward=None):
    """Grid of points to a smooth sheet. The second axis can wrap around."""
    g=np.asarray(points,float)
    rows,cols,_=g.shape
    du=np.gradient(g,axis=0)
    dv=(np.roll(g,-1,1)-np.roll(g,1,1)) if closed else np.gradient(g,axis=1)
    normal=np.cross(du,dv)*(-1 if flip else 1)
    # A polar grid has no direction of its own at the pole. Borrow the next ring's.
    if closed and np.ptp(g[-1],axis=0).max()<1e-6:normal[-1]=normal[-2].mean(0)
    if toward is not None and (unit(normal)*toward(g)).sum()<0:normal=-normal
    normal=unit(normal)
    a=vertices(rows*cols,kind)
    a[:,:3]=g.reshape(-1,3);a[:,4:7]=normal.reshape(-1,3)
    r,c=np.meshgrid(np.linspace(0,1,rows),np.linspace(0,1,cols),indexing='ij')
    a[:,8]=c.ravel();a[:,9]=r.ravel()
    i=np.arange(rows*cols).reshape(rows,cols)
    k=i if closed else i[:,:-1]
    j=np.roll(i,-1,1) if closed else i[:,1:]
    quad=np.stack([k[:-1],j[:-1],k[1:],j[:-1],j[1:],k[1:]],axis=-1)
    append(bind(a,np.repeat(weights[None],len(a),axis=0)),quad,label)
def tube(points,radius,kind,n=9,label='goggles',weights=head):
    q=np.asarray(points,float)
    tangent=unit(np.gradient(q,axis=0))
    u=unit(np.cross(tangent,[.05,-1.,.03]));v=np.cross(tangent,u)
    ang=np.linspace(0,2*np.pi,n,endpoint=False)[None,:,None]
    r=np.broadcast_to(np.asarray(radius,float).reshape(-1,1,1),(len(q),1,1))
    surface(q[:,None]+r*(u[:,None]*np.cos(ang)+v[:,None]*np.sin(ang)),kind,True,label,weights,flip=True)

# Enormous orange goggles. The skirt follows the real cheek and brow, the lens sits
# proud of it, and one wide strap presses into the hair.
def cheek(x,z):
    hit=face_tree.ray_cast(Vector((x,-.25,z)),Vector((0,1,0)),.3)[0]
    return hit.y if hit else -.075
ang=np.linspace(0,2*np.pi,72,endpoint=False)
for s in (-1,1):
    def outline(r):
        c,d=np.cos(ang),np.sin(ang)
        nose=1-.10*np.exp(-((c*1.+.80)**2+(d+.62)**2)/.30)
        return s*(.0362+.0335*r*c*nose),1.4872+r*(.0282*d+.0012*c)
    def ring(r,y):
        x,z=outline(r)
        return np.column_stack([x,y,z])
    xs,zs=outline(1.05)
    touch=np.array([cheek(x,z) for x,z in zip(xs,zs)])
    fft=np.fft.rfft(np.maximum(touch,-.131));fft[7:]=0
    touch=np.fft.irfft(fft,len(touch))-.0012
    front=-.1405+.0125*(abs(xs)/.07)**2.4
    front=np.minimum(front,touch-.006)
    def between_y(t):return touch*(1-t)+front*t
    middle=np.array([s*.0362,-.118,1.4872])
    outward=lambda g:unit(g-middle)
    surface(np.array([ring(1.075,between_y(0)),ring(1.06,between_y(.3)),ring(1.045,between_y(.55))]),GASKET,True,toward=outward)
    profile=[(1.02,.42,0),(1.10,.46,0),(1.145,.6,0),(1.155,.78,0),(1.14,.94,-.0004),(1.10,1.,-.0016),(1.05,1.,-.0022),
             (1.0,1.,-.0018),(.965,1.,-.0004),(.95,1.,.0022)]
    surface(np.array([ring(r,between_y(t)+d) for r,t,d in profile]),FRAME,True,toward=outward)
    # A fine moulded lip catches the light around the glass.
    surface(np.array([ring(r,front+d) for r,d in [(.955,.0012),(.945,-.0005),(.925,-.0006),(.915,.0013)]]),CLIP,True,toward=outward)
    rows=[]
    for r in np.linspace(.94,.0,9):
        rows.append(ring(r,front*r**2+(front.mean()-.0052)*(1-r**2)+.0009))
    surface(np.array(rows),LENS,True,label='lens',toward=outward)
arch=np.linspace(-1,1,15)
tube(np.column_stack([arch*.0072,-.1408-.0026*(1-arch**2),1.4925+.0022*(1-arch**2)]),.0034-.0004*arch**2,FRAME)
# Sweep the strap around the hair and smooth out individual locks.
turns=np.linspace(-1,1,97)
path=[]
for t in turns:
    a=t*2.02
    d=np.array([math.sin(a),math.cos(a),0])
    z=1.4885+.032*smooth(0,1,1-abs(t))
    o=np.array([0,-.035,z])
    hits=[]
    for source_tree in (hair_tree,face_tree):
        h=source_tree.ray_cast(Vector(o+d*.25),Vector(-d),.25)[0]
        if h:hits.append(np.linalg.norm(np.array(h)-o))
    path.append([max(hits) if hits else .075,a,z])
path=np.array(path)
wide=np.pad(path[:,0],6,mode='edge')
path[:,0]=np.convolve(wide,np.ones(13)/13,'valid')*.45+np.array([wide[i:i+13].max() for i in range(len(path))])*.55+.0012
centre=np.column_stack([path[:,0]*np.sin(path[:,1]),-.035+path[:,0]*np.cos(path[:,1]),path[:,2]])
for s in (-1,1):
    # Blend the last few centimetres into the outside corner of the frame.
    i=np.arange(len(turns)) if s<0 else np.arange(len(turns))[::-1]
    anchor=np.array([s*.0737,-.1195,1.4885])
    k=1-smooth(0,1,np.arange(12)/11)
    centre[i[:12]]=centre[i[:12]]*(1-k[:,None])+anchor*k[:,None]
tangent=unit(np.gradient(centre,axis=0))
away=unit(np.cross(tangent,[0,0,1.]));away*=np.sign((away*(centre-[0,-.035,1.5])).sum(1))[:,None]
up=np.cross(away,tangent);up*=np.sign(up[:,2:3])
half=.0068+.0014*np.sin(np.pi*(turns+1)/2)
section_shape=[(-1,-.0008),(-1,.0012),(-.82,.0019),(-.25,.0021),(0,.0014),(.25,.0021),(.82,.0019),(1,.0012),(1,-.0008)]
surface(np.stack([centre+up*(half*u)[:,None]+away*w for u,w in section_shape],axis=1),FRAME,toward=lambda g:unit(g-[0,-.035,1.5]))
for s in (-1,1):
    k=8 if s<0 else len(turns)-9
    c,u,v,w=centre[k],up[k],tangent[k],away[k]
    box=[(-1,-1),(-1,1),(1,1),(1,-1),(-1,-1)]
    surface(np.array([[c+u*(a*.0092)+v*(b*.0043)+w*(.0034-.001*q)for a,b in box] for q in (0,1,3)]),GASKET,toward=lambda g:w)
    surface(np.array([[c+u*(a*.0092)+v*(b*.0043)+w*.0034 for b in (-1,1)] for a in (-1,1)]),GASKET,toward=lambda g:w)

# Drawstring on the shorts, tied under the hem and swinging free below it.
waist=np.eye(len(BONES))[0]
shorts_tree=tree(shorts)
def front(x,z):
    h=shorts_tree.ray_cast(Vector((x,-.4,z)),Vector((0,1,0)),.5)[0]
    return (h.y if h else -.1)-.0022
for s,length in ((-1,.058),(1,.072)):
    t=np.linspace(0,1,14)
    x=s*(.004+.013*np.sin(t*2.)+.002*np.sin(t*7.))
    z=.900-length*t
    tube([[a,front(a,b)-.0012*math.sin(c*3.1),b] for a,b,c in zip(x,z,t)],.0017,CORD,7,'shorts',waist)

vert=np.concatenate(parts)
tri=np.concatenate(faces).reshape(-1,3)
# Soft contact shading, baked where cloth meets skin and under the chin.
opaque=~np.isin(vert[tri[:,0],3],(CARD,LENS,LASH,EYE))
strands=(vert[tri[:,0],3]==GROOM)&(vert[tri[:,0],18]<.5)
solid=BVHTree.FromPolygons(vert[:,:3].tolist(),tri[opaque&~strands].tolist(),all_triangles=True)
fan=[]
for j in range(26):
    z=1-(2*j+1)/26;a=j*2.39996323
    fan.append((math.cos(a)*math.sqrt(1-z*z),math.sin(a)*math.sqrt(1-z*z),z))
fan=[Vector(v) for v in fan]
for i in np.flatnonzero(np.isin(vert[:,3],(SKIN,FACE,TOP,SHORTS,GASKET,FRAME,CORD))):
    v=vert[i]
    if v[3]==FACE and v[2]>1.42:
        # The kitchen's fine occlusion stays, but goggles now shade the cheeks.
        pass
    normal=Vector(v[4:7]);start=Vector(v[:3])+normal*.0011
    hits=0.
    for ray in fan:
        r=ray+normal
        if r.length<.05:continue
        d=solid.ray_cast(start,r.normalized(),.075)[3]
        if d is not None:hits+=1-.7*d/.075
    visible=max(.2,1-hits/26)
    v[7]=min(v[7],visible) if v[3]==FACE and v[2]>1.42 else visible

def pack(a):
    """96 bytes a vertex. Joint numbers and weights share two integers."""
    n=len(a)
    data=np.zeros((n,24),dtype='<f4')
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
data=pack(vert)
assert np.isfinite(vert).all() and tri.max()<len(vert)
order=['skin','top','shorts','face','features','goggles','groom','lens']
assert set(order)==set(ranges)
stream=[];layout=[]
flat=tri.ravel()
# Broad locks lead the groom. Shadow and mirror passes stop before the fine strands.
for name in order:
    t=np.concatenate([flat[first:first+count] for first,count in ranges[name]]).reshape(-1,3)
    entry=dict(name=name,first=sum(len(s) for s in stream),count=int(t.size))
    if name=='groom':
        broad=vert[t[:,0],18]>.5
        entry['broad']=int(broad.sum()*3)
        t=np.concatenate([t[broad],t[~broad]])
    stream.append(t.ravel());layout.append(entry)
stream=np.concatenate(stream).astype('<u4')
(out/'Swimmer.bin').write_bytes(data.tobytes()+stream.tobytes())
(out/'Swimmer.json').write_text(json.dumps(dict(vertices=len(data),indices=len(stream),joints=len(BONES),parts=layout)))
(root/'work/opening/Rig.json').write_text(json.dumps(dict(bones=BONES,joints=joints),indent=1))
print('SWIMMER',data.shape,len(stream),layout)
if '--save' in sys.argv:
    preview=bpy.data.meshes.new('Export')
    preview.from_pydata(vert[:,:3].tolist(),[],tri.tolist())
    for f in preview.polygons:f.use_smooth=True
    kinds=preview.attributes.new('kind','INT','FACE')
    kinds.data.foreach_set('value',vert[tri[:,0],3].astype(int))
    scene.collection.objects.link(bpy.data.objects.new('Export',preview))
    for o in list(scene.collection.objects):
        if o.name!='Export':bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'work/opening/Elin.blend'))
