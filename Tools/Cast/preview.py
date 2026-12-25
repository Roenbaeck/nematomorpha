"""Contact sheets of finished acts, on the real bodies, in a plain set.

    blender -b --factory-startup -P Tools/Cast/preview.py -- out.png tomas.wade --times 0,2,4 --view side

Several acts appear together at the same time of their stretch. Loops go round.

    --times 0,1.5,3    seconds; or --every .5, or --span 2,6 with --count 12 (the default is 12 evenly)
    --view side        front, side, back, left, top, player (from the end of the pier), or a list: side,top
    --from x,y,z       a camera of your own, looking at the actors
    --zoom 1.5         closer; --fixed keeps the camera still, --follow act keeps
                       to one of them, --size 300x340, --columns 6
    --acts folder      where Acts.bin and Acts.json are, otherwise the folder of the game
    --wears a,b        extra parts of Cast.json to draw, instead of those an act usually has (WORN)
    --bones            capsules along the joints instead of the bodies, --dry leaves out the lake
"""
from pathlib import Path
import json, math, subprocess, sys, tempfile
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Matrix, Vector
import acting
from acting import Actor, Bed, B, BONES, DECK, RATE, mul, way

COLOURS=dict(skin=(.80,.58,.47),face=(.80,.58,.47),features=(.9,.88,.85),top=(.62,.70,.74),goggles=(.1,.35,.5),groom=(.62,.48,.30),hair=(.35,.28,.22),
             eyes=(.85,.85,.85),shoes=(.28,.17,.10),boots=(.05,.05,.05),shirt=(.74,.78,.80),trousers=(.17,.17,.19),swimsuit=(.05,.08,.22),tshirt=(.80,.58,.12),
             jeans=(.16,.24,.40),jacket=(.80,.84,.10),
             sweatshirt=(.72,.71,.69),pocket=(.74,.73,.71),cuffs=(.70,.69,.67),throw=(.52,.53,.55),blanket=(.52,.53,.55),phone=(.10,.11,.14),
             apron=(.10,.30,.20),notebook=(.92,.91,.86),watch=(.30,.22,.16),unfastened=(.30,.22,.16),pole=(.85,.84,.80),lamp=(.85,.70,.10))
WEAR=dict(tomas=(.74,.78,.80),sara=(.05,.08,.22),johan=(.55,.14,.08),anders=(.36,.48,.62),nour=(.80,.58,.12),medic=(.80,.84,.10),vera=(.90,.90,.88),maj=(.70,.76,.84),police=(.62,.70,.12),rescue=(.80,.25,.12))
SHORTS=dict(elin=(.12,.16,.28),johan=(.55,.14,.08),anders=(.36,.48,.62),vera=(.72,.62,.44))
TEES=dict(johan=(.28,.33,.44),anders=(.80,.78,.72))
# The extra parts that belong to an act, or to all acts of somebody that begin like it.
WORN={'sara.shiver':['blanket'],'sara.answer':['blanket'],'sara.watch':['openblanket','unfastened'],'sara.hold':['openblanket','unfastened'],'sara.thank':['openblanket','watch'],'sara.numbers':['openblanket','watch'],'sara.names':['openblanket','watch'],'sara.leave':['openblanket','watch'],
      'johan.numbers':['tee'],'johan.bench':['tee'],'anders.bench':['tee'],'rescue.wade':['pole'],'rescue.pier':['lamp'],
      'elin.sit':['throw'],'elin.up':['throw'],'elin.beside':['throw'],'elin.wait':['throw'],'elin.pull':['throw'],'elin.warm':['sweatshirt','cuffs'],'elin.type':['sweatshirt','phone'],'elin.show':['sweatshirt','phone'],
      'elin.ready':['sweatshirt'],'elin.road':['sweatshirt','pocket']}
def extras(who,wears):
    """The names of somebody's extra parts, and those that are worn, as acting.mesh gives a body."""
    info=json.loads((acting.folder/'Cast.json').read_text());parts=[p for p in info['people'].get(who,{}).get('parts',()) if p.get('extra')];use=[p for p in parts if p['name'] in wears]
    if not use:return [p['name'] for p in parts],None
    n=info['vertices'];raw=np.memmap(acting.folder/'Cast.bin','<u4','r');index=raw[n*24:];tris=[(p['name'],np.array(index[p['first']:p['first']+p['count']])) for p in use]
    used,inverse=np.unique(np.concatenate([t for _,t in tris]),return_inverse=True);v=np.array(raw[:n*24].reshape(n,24)[used]);shift=np.array([0,8,16,24],'<u4');first=np.cumsum([0]+[t.size for _,t in tris])
    return [p['name'] for p in parts],dict(p=v[:,:3].copy().view('<f4').astype(float),joint=(v[:,20:21]>>shift&255).astype(int),weight=(v[:,21:22]>>shift&255)/255.,parts=[(name,inverse[a:b].reshape(-1,3)) for (name,_),a,b in zip(tris,first,first[1:])])
def colour(who,name):
    if name=='tee':return TEES[who]
    if name=='body':return COLOURS['skin']
    if name=='clothes':return WEAR.get(who,(.5,.5,.52))
    if 'shorts' in name:return SHORTS.get(who,(.3,.3,.35))
    if 'shirt' in name and who=='vera':return (.9,.9,.9)
    if 'shirt' in name and who=='nour':return COLOURS['tshirt']
    if 'trousers' in name and who=='medic':return (.05,.14,.10)
    for k,c in COLOURS.items():
        if k in name:return c
    return (.5,.5,.52)
def material(name,c,alpha=1.):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.diffuse_color=(*c,alpha);m.roughness=.6;return m
def solid(name,v,f,c,alpha=1.,smooth=False):
    m=bpy.data.meshes.new(name);m.from_pydata(np.asarray(v).tolist(),[],np.asarray(f).tolist());m.materials.append(material(name,c,alpha))
    if smooth:m.shade_smooth()
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);return o
def box(name,p,d,c,alpha=1.):
    p,d=np.array(p,float),np.array(d,float)/2
    v=[p+d*[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)]
    return solid(name,v,[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]],c,alpha)
def pipe(name,points,r,c,sides=10):
    pts=np.array(points,float);d=np.gradient(pts,axis=0);d/=np.linalg.norm(d,axis=1)[:,None];v=[];f=[]
    side=np.cross(d,[0,1.,0]);side/=np.maximum(1e-6,np.linalg.norm(side,axis=1))[:,None];up=np.cross(d,side)
    for i,p in enumerate(pts):
        for k in range(sides):
            a=2*math.pi*k/sides;v.append(p+r*(math.cos(a)*side[i]+math.sin(a)*up[i]))
            if i:q=(k+1)%sides;f.append([(i-1)*sides+k,(i-1)*sides+q,i*sides+q,i*sides+k])
    return solid(name,v,f,c,smooth=True)
def pier():
    """The boards, beams, piles and ladder of pier.py, without its details."""
    wood=(.78,.64,.48);tar=(.20,.15,.12)
    for j in range(-5,64):box('board',(0,(j+.5)*.198,.395),(1.97,.186,.09),(.88,.88,.86) if j==29 else np.array(wood)*(1+.10*((j*7)%5-2)/2))
    for j in range(25):box('board',(.985+(j+.5)*.198,11.67,.395),(.186,1.97,.09),np.array(wood)*(1+.10*((j*7)%5-2)/2))
    for x in(-.824,.824):
        box('beam',(x,5.83,.24),(.161,13.6,.23),tar)
        for j in range(1,64,10):pipe('pile',[(x,j*.198,-1.7),(x,j*.198,-.3),(x,j*.198,.34)],.097,tar)
    steel=(.62,.66,.68)
    for j in range(2):
        y=6.85+j*.602;q=np.linspace(0,math.pi,24)
        pipe('rail',[(.494,y,.445),(.505,y,.807)]+[(.851-.346*math.cos(a),y-.045*math.sin(a),.807+(.43-.047*j)*math.sin(a)) for a in q]+[(1.22,y+.07,-.82)],.025,steel)
    for i in range(5):box('rung',(1.215,7.151,.378-.238*i),(.163,.645,.056),wood)
def beach(at,reach):
    x=np.arange(max(-14,at[0]-reach),min(10,at[0]+reach),.08);y=np.arange(max(-24,at[1]-reach),min(14,at[1]+reach),.08)
    X,Y=np.meshgrid(x,y);v=np.stack([X,Y,Bed.height(X,Y)],-1).reshape(-1,3);n=len(x);i=np.arange(n*len(y)).reshape(len(y),n)
    f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4);solid('sand',v,f,(.86,.78,.62),smooth=True)

class Body:
    """One person's skin on a mesh whose points move from frame to frame."""
    def __init__(self,who,bones=False,wears=()):
        self.who=who;self.actor=Actor(who)
        try:
            if bones:raise OSError
            m=acting.mesh(who);faces=[];kinds=[];spare,more=extras(who,wears)
            for name,t in m['parts']:
                if name=='lens' or name in spare or name=='top' and 'sweatshirt' in wears:continue
                if name=='groom' and who=='elin':t=t[:131520//3]
                faces.append(t);kinds+=[name]*len(t)
            if more:
                n=len(m['p']);m={**m,**{k:np.concatenate([m[k],more[k]]) for k in('p','joint','weight')}}
                for name,t in more['parts']:faces.append(t+n);kinds+=[name]*len(t)
        except (OSError,KeyError):m=None
        if m is None:
            ball=Actor.sphere(24);v=[];w=[];faces=[];kinds=[];size=dict(pelvis=.12,spine=.115,chest=.13,neck=.06,head=.10,upper=.05,fore=.042,hand=.035,fingers=.022,thigh=.075,calf=.055,foot=.042,clavicle=.06)
            follow=dict(pelvis='spine',spine='chest',chest='neck',upper='fore',fore='hand',hand='fingers',fingers='tips',thigh='calf',calf='foot',foot='toes',clavicle='upper')
            import bmesh
            for i,b in enumerate(BONES):
                stem,tag=(b[:-2],b[-2:]) if b[-2:] in('_l','_r') else (b,'')
                if stem not in size:continue
                a=self.actor.rest[i]+([0,-.01,.09] if b=='head' else 0);nxt=follow.get(stem);e=self.actor.J[nxt+('' if nxt in self.actor.J else tag)] if nxt else a
                g=bmesh.new()
                for p in np.r_[a+ball*size[stem],e+ball*size.get(nxt,size[stem])*(.9 if nxt else 1)]:g.verts.new(p)
                bmesh.ops.convex_hull(g,input=g.verts);g.verts.ensure_lookup_table();bmesh.ops.triangulate(g,faces=g.faces);g.verts.index_update()
                n=len(v);v+=[tuple(q.co) for q in g.verts];w+=[i]*len(g.verts);t=np.array([[q.index+n for q in f.verts] for f in g.faces]);faces.append(t);kinds+=[('skin','top')[stem in('spine','chest','clavicle')]]*len(t);g.free()
            m=dict(p=np.array(v,float),joint=np.array(w)[:,None],weight=np.ones((len(v),1)))
        self.p,self.joint,self.weight=m['p'],m['joint'],m['weight'];f=np.concatenate(faces).astype('i4')
        me=self.mesh=bpy.data.meshes.new(who);me.vertices.add(len(self.p));me.loops.add(f.size);me.polygons.add(len(f))
        me.vertices.foreach_set('co',self.p.astype('f4').ravel());me.loops.foreach_set('vertex_index',f.ravel());me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i4'))
        names=list(dict.fromkeys(kinds));at={n:i for i,n in enumerate(names)}
        for n in names:me.materials.append(material(who+'.'+n,colour(who,n)))
        me.polygons.foreach_set('material_index',np.array([at[k] for k in kinds],'i4'));me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.update()
        self.object=bpy.data.objects.new(who,me);bpy.context.scene.collection.objects.link(self.object)
    def pose(self,m):
        """Bend the skin with one 4 by 4 matrix per joint."""
        h=np.c_[self.p,np.ones(len(self.p))];out=np.zeros((len(h),3))
        for k in range(self.joint.shape[1]):
            w=self.weight[:,k];on=np.flatnonzero(w>0);out[on]+=w[on,None]*np.einsum('vab,vb->va',m[self.joint[on,k],:3],h[on])
        self.mesh.vertices.foreach_set('co',out.astype('f4').ravel());self.mesh.update()

def sheet(out,acts,names,times,views=('side',),eye=None,zoom=1.,fixed=False,follow=None,size=(300,340),columns=None,bones=False,dry=False,wears=None):
    """Render frames of some of the acts side by side into one picture."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH';s=scene.display.shading
    s.light='STUDIO';s.color_type='MATERIAL';s.show_shadows=False;s.show_cavity=True;s.cavity_type='WORLD';scene.display.light_direction=(-.30,-.45,.84)
    scene.display.render_aa='5';scene.render.resolution_x,scene.render.resolution_y=size;scene.render.image_settings.file_format='PNG';scene.render.image_settings.compression=0
    world=scene.world=bpy.data.worlds.new('sky');world.color=(.72,.80,.86);scene.view_settings.view_transform='Standard'
    cam=bpy.data.cameras.new('camera');camera=bpy.data.objects.new('camera',cam);scene.collection.objects.link(camera);scene.camera=camera
    use=[acts[n] for n in names];index=lambda a,t:(int(round(t*RATE))%len(a) if a.loop else min(len(a)-1,int(round(t*RATE))))
    where=np.array([[a.p[index(a,t),0] for a in use] for t in times]);middle=where.mean((0,1))
    pier();beach(middle,5.5+np.ptp(where[...,:2],axis=(0,1)).max()/2)
    if not dry:solid('water',[(middle[0]+x,middle[1]+y,0) for x,y in((-9,-9),(9,-9),(9,9),(-9,9))],[[0,1,2,3]],(.35,.60,.66),.32)
    text=bpy.data.curves.new('label','FONT');text.size=.05;label=bpy.data.objects.new('label',text);label.parent=camera;scene.collection.objects.link(label);text.materials.append(material('ink',(.02,.02,.02)))
    bodies=[Body(a.who,bones,WORN.get(n,()) if wears is None else wears) for n,a in zip(names,use)];pictures=[];folder=Path(tempfile.mkdtemp());count=0;palettes={}
    spread=0 if follow else np.linalg.norm(where-where.mean(1,keepdims=True),axis=2).max()
    # One direction for the whole sheet, from where the first of them faces halfway through.
    lead=use[names.index(follow) if follow else 0];facing=lead.face(index(lead,times[len(times)//2]))
    for view in views:
        for j,t in enumerate(times):
            for b,a in zip(bodies,use):
                k=index(a,t)
                if id(a) not in palettes:palettes[id(a)]=a.matrices()
                b.pose(palettes[id(a)][k])
            seen=[i for i,name in enumerate(names) if follow in(None,name)];focus=(where[:,seen].mean(0) if fixed else where[j,seen]).mean(0)
            low=min(use[i].p[index(use[i],t),:,2].min() for i in seen);high=max(use[i].p[index(use[i],t),:,2].max() for i in seen)
            focus[2]=.5*(low+high)+.05;face=facing
            if view=='player' or eye is not None:
                p=np.array([*eye,1.6][:3] if eye is not None else(5.,11.67,1.97));cam.type='PERSP';far=np.linalg.norm(p-focus);cam.lens=36*far/(2.5+2*spread)*zoom;cam.sensor_width=36
            else:
                p=focus+(np.array([0,0,1.]) if view=='top' else way(face+dict(front=0,side=math.pi/2,back=math.pi,left=-math.pi/2)[view]) )*12+(0 if view=='top' else np.array([0,0,1.2]))
                cam.type='ORTHO';cam.ortho_scale=(2.35+2*spread)/zoom*max(1,size[0]/size[1])
            cam.clip_end=80;cam.clip_start=.1
            d=Vector(focus-p);turn=d.to_track_quat('-Z','Y')
            if view=='top' and eye is None:turn=Matrix.Rotation(0,3,'Z').to_quaternion()
            camera.location=p;camera.rotation_euler=turn.to_euler()
            wide=cam.ortho_scale if cam.type=='ORTHO' else .6*36/cam.lens
            text.body='%s %.2f'%(view if len(views)>1 else '',t);label.scale=[wide*1.0]*3
            h=size[1]/max(size)*wide;w=size[0]/max(size)*wide;label.location=(-w/2+.02*wide,h/2-.06*wide,-.6)
            scene.render.filepath=str(folder/('%03d.png'%count));bpy.ops.render.render(write_still=True);count+=1
    columns=columns or (len(times) if len(times)<=6 or len(views)>1 and len(times)<=8 else 6);rows=-(-count//columns)
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(folder/'%03d.png'),'-frames:v','1','-vf','tile=%dx%d:padding=3'%(columns,rows),'-update','1',str(out)],check=True)
    for p in folder.iterdir():p.unlink()
    folder.rmdir()

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];plain=[];opt={}
    while args:
        a=args.pop(0)
        if a in('--fixed','--bones','--dry'):opt[a[2:]]=True
        elif a.startswith('--'):opt[a[2:]]=args.pop(0)
        else:plain.append(a)
    acts=acting.load(opt.get('acts',acting.folder));out,names=plain[0],plain[1:];length=max(len(acts[n]) for n in names)/RATE-1/RATE
    a,b=[float(x) for x in opt['span'].split(',')] if 'span' in opt else (0,length)
    times=[float(x) for x in opt['times'].split(',')] if 'times' in opt else np.arange(a,b+1e-6,float(opt['every'])) if 'every' in opt else np.linspace(a,b,int(opt.get('count',12)))
    sheet(out,acts,names,list(times),opt.get('view','side').split(','),[float(x) for x in opt['from'].split(',')] if 'from' in opt else None,float(opt.get('zoom',1)),'fixed' in opt,opt.get('follow'),
          tuple(int(x) for x in opt.get('size','300x340').split('x')),int(opt['columns']) if 'columns' in opt else None,'bones' in opt,'dry' in opt,opt['wears'].split(',') if 'wears' in opt else None)
