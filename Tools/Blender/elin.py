"""Cook an original clothed, seated performance model from CC0 human assets.
Run headlessly from the repository root. See ART.md for provenance.
"""
from pathlib import Path
import bpy, json, gzip, struct, random, math, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/Blender'))
from groom import hair
from complexion import bake
src=root/'work'
out=root/'Sources/Kitchen/Stage'
bake()
mp=src/'mpfb2-master/src/mpfb/data'
bpy.ops.wm.read_factory_settings(use_empty=True)
for glb in ['base_body','hair_ponytail01','clothing_hoodie']:
    path=src/(glb+'.glb')
    bpy.ops.import_scene.gltf(filepath=str(path))
    data=path.read_bytes()
    length=struct.unpack_from('<I',data,12)[0]
    spec=json.loads(data[20:20+length]); offset=28+length
    for image in spec['images']:
        if image['name'] in ['skin_albedo','eyelash','eye','hair_ponytail01','cloth_hoodie_albedo','teeth','tongue','skin_normal']:
            v=spec['bufferViews'][image['bufferView']]
            a=offset+v.get('byteOffset',0)
            ext='.jpg' if image['mimeType']=='image/jpeg' else '.png'
            (out/(image['name']+ext)).write_bytes(data[a:a+v['byteLength']])
# Map the split glTF UV seams to MakeHuman HM08 expression units.
obj=open(mp/'3dobjs/base.obj').readlines()
uv=[tuple(map(float,l.split()[1:])) for l in obj if l.startswith('vt ')]
uvmap={tuple(round(p,5) for p in uv[int(c.split('/')[1])-1]):int(c.split('/')[0])-1 for f in obj if f.startswith('f ') for c in f.split()[1:]}
lookup=KDTree(len(uvmap))
for coord,id in uvmap.items():lookup.insert((*coord,0),id)
lookup.balance()
def expression(name,index):
    e=np.zeros((20000,3))
    with gzip.open(mp/('targets/expression/units/caucasian/'+name+'.target.gz'),'rt') as f:
        for l in f:
            if l.startswith('#') or not l.strip():continue
            i,x,y,z=map(float,l.split())
            e[int(i)]=(.1*x,-.1*z,.1*y)
    return e[index]
def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-10)
def smooth(a,b,x):
    k=np.clip((x-a)/(b-a),0,1)
    return k*k*(3-2*k)
elins={'gender_female':1.,'face_jaw_width_decr':.12,'face_chin_incr':.12,'face_nose_width_decr':.16,
       'face_eye_tilt_incr':.12,'face_lips_incr':.28,'face_cheekbones_incr':.32,'face_mouth_width_incr':.09}
def array(xs):
    a=np.empty(3*len(xs),dtype='f')
    xs.foreach_get('co',a)
    return a.reshape(-1,3).astype(float)
def rot(a,b):
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())
def axes(a,b):
    c=unit(np.cross(a,b))
    return np.array([unit(np.array(a)),np.cross(c,unit(np.array(a))),c]).T
curves={
  'index': ([-.136,-.278,1.298],axes([.026,.011,.033],[.48,.54,-.7]),.044),
  'middle':([-.124,-.295,1.292],axes([.032,.001,.037],[.56,.54,-.7]),.031),
  'ring':([-.116,-.310,1.285],axes([.032,-.006,.031],[.56,.54,-.7]),.026),
  'pinky':([-.111,-.322,1.273],axes([.026,-.005,.019],[.56,.54,-.7]),.022)}
def lower_jaw(p, triangles):
    # Some vertices of the incisors overlap in height. Classify each
    # connected component as a unit so the lower teeth never stretch.
    neighbors=[set() for _ in p]
    for tri in triangles:
        for i in tri: neighbors[i].update(tri)
    lower=np.zeros(len(p))
    seen=set()
    for i in range(len(p)):
        if i in seen:continue
        group=[];stack=[i]
        while stack:
            j=stack.pop()
            if j in seen:continue
            seen.add(j);group.append(j);stack.extend(neighbors[j]-seen)
        if p[group,2].min()<1.426:lower[group]=1
    return lower
def pose(o,p,release=False):
    posed=p.copy()
    pinch=np.zeros_like(p)
    hand=np.zeros(len(p))
    for side,sign in [('r',-1),('l',1)]:
        sh=np.array([.162*sign,-.018,1.269]);el=np.array([.315*sign,-.018,1.09]);wr=np.array([.427*sign,-.155,.963])
        e=np.array([sign*.223,-.13,1.074])
        w=np.array([-.151,-.302,1.217] if sign==-1 else [.135,-.355,1.084])
        a=rot(el-sh,e-sh)
        forearm=rot(wr-el,w-e)
        if sign==-1:
            h=axes([.43,.04,.90],[-.64,.77,.30])@axes([-.032,-.078,-.059],[.019,-.05,.031]).T
        else:h=rot([.032,-.078,-.059],[-.82,-.5,-.02])
        for i,v in enumerate(o.data.vertices):
            if p[i,0]*sign<.085:continue
            for g in v.groups:
                name=o.vertex_groups[g.group].name
                if not name.endswith('_'+side):continue
                if name.startswith('upperarm'): target=sh+a@(p[i]-sh)
                elif name.startswith('lowerarm'): target=e+forearm@(p[i]-el)
                elif name.split('_')[0] in ('hand','thumb','index','middle','pinky','ring'):
                    target=w+h@(p[i]-wr)
                    if sign<0:
                        # Bend the phalanges through an arc at constant length.
                        # Each knuckle has its own centreline and radius.
                        finger=name.split('_')[0]
                        if finger in curves:
                            ori,basis,rad=curves[finger]
                            if release:rad*=3.2
                            d,b,l=basis.T@(target-ori)
                            if d>0:
                                angle=d/rad
                                target=ori+basis@[(rad-b)*math.sin(angle),rad-(rad-b)*math.cos(angle),l]
                            if finger=='index':
                                pinch[i]+=g.weight*smooth(.018,.056,d)*np.array([.002,.003,-.002])
                        if finger=='thumb':
                            u=smooth(.03,.121,np.linalg.norm(p[i]-wr))
                            if not release:target+=np.array((.019,-.017,.010))*u
                            pinch[i]+=g.weight*u*np.array([.004,-.004,.003])
                        amount=(-.95 if release else -.59)*smooth(0,.068,np.linalg.norm(p[i]-wr))
                        x,y=(target-w)[:2]
                        target[:2]=w[:2]+[x*math.cos(amount)-y*math.sin(amount),y*math.cos(amount)+x*math.sin(amount)]
                else:continue
                posed[i]+=g.weight*(target-p[i])
                if sign<0:hand[i]+=g.weight*(1 if not name.startswith(('upperarm','lowerarm')) else
                    (.03 if name.startswith('upperarm') else .14+.86*smooth(.0,.214,np.linalg.norm(p[i]-el))))
    return posed,pinch,hand
def normals(x,t,group):
    face=unit(np.cross(x[t[:,1]]-x[t[:,0]],x[t[:,2]]-x[t[:,0]]))
    f=np.zeros_like(x)
    for i in range(3):np.add.at(f,group[t[:,i]],face)
    return unit(f[group])
parts=[];draws=[];index=[];points=[]
for name,material,tex in [('Body',0,'skin_albedo'),('Cloth_hoodie',1,'cloth_hoodie_albedo'),
 ('Eyes',2,'eye'),('Teeth',3,'teeth'),('Tongue',4,'tongue'),
 ('Eyelashes',6,'eyelash'),('Hair_ponytail01',7,'hair_ponytail01')]:
    o=bpy.data.objects[name];m=o.data;keys=m.shape_keys.key_blocks
    for key in keys:key.value=elins.get(key.name,0)
    base=array(keys[0].data)
    def delta(k):return array(keys[k].data)-base
    p=base+sum(w*delta(k) for k,w in elins.items())
    T=np.array([t.vertices[:] for t in m.loop_triangles],dtype=int)
    uvs=np.zeros((len(p),2))
    for l,t in zip(m.loops,m.uv_layers.active.data):uvs[l.vertex_index]=t.uv
    if material==2:T=T[np.array([t.material_index!=2 for t in m.loop_triangles])]
    orig=p.copy()
    zeros=np.zeros_like(p)
    jaw=zeros.copy();purse=zeros.copy();brow=zeros.copy()
    blink=delta('blink_left')+delta('blink_right')
    glance=delta('look_down');side=delta('look_left')
    if material==0:
        bodyid=np.array([lookup.find((*u,0))[1] for u in uvs])
        jaw=expression('mouth-open',bodyid)
        jaw[:,1]*=.52
        purse=expression('mouth-pursing',bodyid)
        brow=expression('eyebrows-left-inner-up',bodyid)+expression('eyebrows-right-inner-up',bodyid)
        print('expression ranges',jaw.min(0),jaw.max(0),blink.min(0),blink.max(0),sum(bodyid<0))
        keep=(p[:,2]>1.30)&(abs(p[:,0])<.12)|(abs(p[:,0])>.36)
        T=T[keep[T].all(1)]
    if material in (3,4):
        weight=lower_jaw(p,T) if material==3 else .85
        jaw[:,2]=-.028*weight
        jaw[:,1]=.004*weight
        p[:,2]-=.0014
    opened=zeros.copy()
    if material in (0,1):
        p,pinch,hand=pose(o,p)
        if material==0:opened=pose(o,orig,release=True)[0]-p
    else:pinch=zeros.copy();hand=np.zeros(len(p))
    head=(smooth(1.3,1.39,orig[:,2]) if material==0 else np.full(len(p),1. if material!=1 else 0.))
    p[:,2]+=.060
    # Merge UV seam normals, leaving separate hair cards independent.
    group=np.unique(np.round(p,5),axis=0,return_inverse=True)[1].flatten()
    n=normals(p,T,group)
    dn=normals(p+jaw,T,group)-n
    bn=normals(p+blink,T,group)-n
    opened_n=normals(p+opened,T,group)-n
    cols=np.column_stack([p,head,n,hand,uvs[:,0],1-uvs[:,1],np.ones(len(p))*material,np.ones(len(p)),
             jaw,opened[:,0],blink,opened[:,1],purse,opened[:,2],brow,opened_n[:,0],glance,opened_n[:,1],side,opened_n[:,2],pinch,zeros[:,0],dn,zeros[:,0],bn,zeros[:,0]])
    if material==0:
        # Facial vertices never use the hand or eyeball shape channels.
        # Reuse those lanes for five additional actions and three light masks.
        def shape(name):
            return expression(name,bodyid)
        wide=shape('mouth-elevation')*.67+shape('mouth-retraction')*.73
        lower=shape('mouth-depression')
        lower[:,2]*=smooth(.002,.021,abs(p[:,0]))
        press=shape('mouth-compression')
        press[:,2]*=1-smooth(.012,.020,abs(p[:,0]))
        slit=shape('eye-left-slit')+shape('eye-right-slit')
        knit=shape('eyebrows-left-down')+shape('eyebrows-right-down')
        head_ids=head>.99
        cols[head_ids,28:31]=wide[head_ids]
        cols[head_ids,32:35]=press[head_ids]
        cols[head_ids,36:39]=lower[head_ids]
        cols[:,[15,19,23]]+=slit
        cols[:,[27,31,35]]+=knit
    used,loc=np.unique(T.ravel(),return_inverse=True)
    draws.append(dict(first=len(index),count=T.size,texture=next(out.glob(tex+'.*')).name))
    index.extend((loc.flatten()+len(points)).tolist());points.extend(p[used]);parts.append(cols[used])
# Curved wisps break up the wet hairline and curl onto the neck. Each
# strand has its own taper, twist and shadow. The cords follow the torso.
random.seed(56)
def strand(ctrl,width,kind,amount):
    a,b,c,d=np.array(ctrl)
    segments=18
    j=len(points)
    guide=np.random.default_rng(j).uniform(.25,1.2)
    strip=[]
    for k in range(segments+1):
        t=k/segments
        p=(1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
        tangent=unit(3*(1-t)**2*(b-a)+6*t*(1-t)*(c-b)+3*t*t*(d-c))
        u=unit(np.cross(tangent,[0,-1.,0]));v=unit(np.cross(tangent,u))
        for r in range(3 if kind==8 else 7):
            sides=3 if kind==8 else 7
            ang=2*math.pi*r/sides
            n=math.cos(ang)*u+math.sin(ang)*v
            position=p+width*n*(1-.84*t if kind==8 else 1)
            strip.append([*position,amount,*n,0,guide,t,kind,1]+[0]*36)
            points.append(position)
            if k>0:
                l=j+(k-1)*sides;f=l+r;g=l+(r+1)%sides
                index.extend([f,g,f+sides,g,g+sides,f+sides])
    parts.append(np.array(strip))
scalp=BVHTree.FromPolygons(points,np.array(index[:draws[0]['count']]).reshape(-1,3).tolist(),
                           all_triangles=True)
def forehead(x,z):
    p,_,_,_=scalp.ray_cast(Vector((x*.001,-.20,z*.001)),Vector((0,1,0)),.15)
    return p.y*1000 if p is not None else None
locks,locks_index=hair(forehead)
draws.append(dict(first=len(index),count=len(locks_index),texture='hair_ponytail01.png'))
index.extend((locks_index+len(points)).tolist())
parts.append(locks)
points.extend(locks[:,:3])
start=len(index)
for sign in (-1,1):
    strand([(.049*sign,-.109,1.382),(.052*sign,-.157,1.343),(.044*sign,-.173,1.217),(.063*sign,-.18,1.184+.022*sign)],.0026,9,0)
draws.append(dict(first=start,count=len(index)-start,texture='eyelash.png'))
verts=np.concatenate(parts)
tri=np.asarray(index,dtype='<u4').reshape(-1,3)
# Soft ambient occlusion baked in the seated pose, excluding alpha cards.
solid=tri[verts[tri[:,0],10]<5]
# A separate visibility tree includes the opaque core of the groom.
visible=tri[(verts[tri[:,0],10]<5)|((verts[tri[:,0],10]==8)&(verts[tri[:,0],18]>.5))]
shadows=BVHTree.FromPolygons(points,visible.tolist(),all_triangles=True)
tree=BVHTree.FromPolygons(points,solid.tolist(),all_triangles=True)
random.seed(134)
for i,v in enumerate(verts):
    if v[10] not in (0,1,2):continue
    pt=Vector(v[:3]);nor=Vector(v[4:7]);hits=0
    count=56 if v[10]==0 else 36
    for j in range(count):
        z=1-(2*j+1)/count;az=j*2.39996323
        vec=Vector((math.cos(az)*math.sqrt(1-z*z),math.sin(az)*math.sqrt(1-z*z),z))
        r=vec+nor
        if r.length<.05:continue
        point,_,_,dist=tree.ray_cast(pt+nor*.00034,r.normalized(),.055)
        if dist is not None:hits+=1-.75*dist/.055
    v[11]=max(.48 if v[7]>.85 else .13,1-hits/count)
    if v[10]==0 and v[3]>.99:
        # Soft visibility towards pendant, window and phone. Avoid hard
        # baked edges as the head moves. v[11] holds diffuse occlusion.
        for channel,key in zip((39,43,47),((.78,-.52,.62),(-1,.18,.38),(-.32,-.64,-.91))):
            direction=Vector(key).normalized()
            right=direction.cross(Vector((0,0,1))).normalized()
            up=direction.cross(right)
            hits=0.
            for k in range(28):
                h=.53*math.sqrt((k+.5)/28)
                ray=direction+right*(h*math.sin(2.39996323*k))+up*(h*math.cos(2.39996323*k))
                if ray.dot(nor)<-.16:continue
                _,_,_,dist=shadows.ray_cast(pt+nor*.00058,ray.normalized(),.088)
                if dist is not None:hits+=1-.38*dist/.088
            v[channel]=max(.08,1.-hits/28)

# Curved midpoints smooth the face and the fingers. Keep the morph weights
# interpolated from the two parents on either side of every UV seam.
def refine(verts,tri,draws):
    body_count=draws[0]['count']//3
    source=tri[:body_count]
    edges=np.sort(source[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1)
    pairs,inverse=np.unique(edges,axis=0,return_inverse=True)
    mid=(inverse.flatten()+len(verts)).reshape(-1,3)
    a,b=verts[pairs[:,0]],verts[pairs[:,1]]
    v=(a+b)*.5
    e=(b[:,:3]-a[:,:3])*.5
    na,nb=a[:,4:7],b[:,4:7]
    delta=-na*(na*e).sum(1)[:,None]+nb*(nb*e).sum(1)[:,None]
    safe=smooth(.3,.85,(na*nb).sum(1))*(1-smooth(.021,.038,np.linalg.norm(e,axis=1)))
    v[:,:3]+=delta*safe[:,None]*.205
    v[:,4:7]=unit(v[:,4:7])
    i,j,k=source.T
    x,y,z=mid.T
    refined=np.column_stack([i,x,z,x,j,y,y,k,z,x,y,z]).reshape(-1,3)
    for draw in draws[1:]:draw['first']+=3*source.size
    draws[0]['count']=refined.size
    return np.vstack([verts,v]),np.vstack([refined,tri[body_count:]]).astype('<u4')
verts,tri=refine(verts,tri,draws)

def dermis(verts,body):
    # Diffusion over the surface, never across empty space between the lips
    # or through a nostril. Weld only coincident UV seams. A rolling average
    # of adjacent normals gives us a softer field for the red diffuse lobe.
    ids,inv=np.unique(body.flatten(),return_inverse=True)
    skin=verts[ids]
    unique,group=np.unique(np.round(skin[:,:3],6),axis=0,return_inverse=True)
    group=group.ravel()
    triangles=group[inv.ravel()].reshape(-1,3)
    edges=np.unique(np.sort(triangles[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0)
    a,b=np.vstack((edges,edges[:,::-1])).T
    dist=np.linalg.norm(unique[a]-unique[b],axis=1)
    normals=np.zeros_like(unique)
    np.add.at(normals,group,skin[:,4:7])
    normals=unit(normals)
    w=np.exp(-np.square(dist/.0055))*smooth(-.2,.56,(normals[a]*normals[b]).sum(1))
    total=np.bincount(a,w,minlength=len(unique))[:,None]
    for _ in range(6):
        mean=np.zeros_like(normals)
        np.add.at(mean,a,w[:,None]*normals[b])
        normals=unit((mean+normals*2)/(total+2))
    # Pack the difference in three bytes into the unused hand weight on
    # head vertices. All of these integer values are exact in float32.
    face=skin[:,3]>.99
    offset=np.clip(np.rint((normals[group]-skin[:,4:7])*160+128),0,255)
    verts[ids[face],7]=offset[face]@[1,256,65536]

dermis(verts,tri[:draws[0]['count']//3])
(out/'Elin.bin').write_bytes(verts.astype('<f4').tobytes()+tri.tobytes())
(out/'Elin.json').write_text(json.dumps(dict(vertices=len(verts),stride=verts.shape[1]*4,parts=draws),indent=2)+'\n')
print('EXPORT',verts.shape,tri.shape)
