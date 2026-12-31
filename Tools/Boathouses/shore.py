"""The far shore of Lomtjärn all the way round, and the white sky up to straight overhead.

Every tree is modelled, set out round the lake and drawn by Cycles with a camera that turns through the whole
circle, so there is no seam. The picture has the projection and the size of the beach's Panorama.png: columns
count from straight south by way of west, rows are even steps of height over the horizon. The colours are final.

QUICK=1 draws with few samples. The two renders are kept in work/tmp/boathouses/world, and `-- tone` only
puts them together again.
"""
from pathlib import Path
import math, os, random, sys, time
from math import sin, cos, pi
import bpy
import numpy as np
root=Path(__file__).resolve().parents[2];here=root/'work/tmp/boathouses/world'
ROUND,SCALE,UP,DOWN=4344,832.6,1308,60      # the numbers in panorama.py and in surroundings()
HIGH=470                                    # rows above the waterline that trees may reach
quick=bool(os.environ.get('QUICK'));start=time.time();rng=random.Random(4711);U=rng.uniform
def smooth(a,b,x):q=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return q*q*(3-2*q)
def noise(x,y,seed):
    """Gradient noise, about -0.7 to 0.7."""
    x,y=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float));i,j=np.floor(x).astype(np.int64),np.floor(y).astype(np.int64);u,v=x-i,y-j;total=0.;s,t=u*u*u*(u*(u*6-15)+10),v*v*v*(v*(v*6-15)+10)
    for a in (0,1):
        for b in (0,1):h=((i+a)*374761393+(j+b)*668265263+seed*974634777)&0xffffffff;h=((h^(h>>13))*1274126177)&0xffffffff;q=(h^(h>>16))/2**32*2*pi;total=total+(s if a else 1-s)*(t if b else 1-t)*(np.cos(q)*(u-a)+np.sin(q)*(v-b))
    return total
def turnwise(a,k,seed):
    """A smooth function of the direction that ends where it begins."""
    return noise(k*np.cos(a)+31.7,k*np.sin(a)+11.3,seed)
# How far away the lake ends, by direction from north, east being positive. Over the water the treetops come
# three to five degrees above it. Behind the player it is the wood on the other side of the road.
BANK=np.radians([-180,-140,-122,-108,-96,-84,-62,-40,-20,-6,8,24,40,60,82,96,108,122,140,180]);FAR=[50,48,50,82,150,205,222,236,250,256,262,292,268,232,210,148,80,50,49,50]
def bank(a):
    a=(np.asarray(a,float)+pi)%(2*pi)-pi;f=np.interp(a,BANK,FAR);return f+f*(.050*turnwise(a,7.,3)+.022*turnwise(a,21.,5))
ROCK=math.radians(-5.4),math.radians(2.1)   # the bare slab: direction and half its width
def land(a,r):
    """Height of the ground behind the edge of the lake."""
    d=r-bank(a);inland=np.maximum(0,d);h=.55*(1-np.exp(-inland/1.6))+inland*(.075+.10*turnwise(a,3.,11)+.07*turnwise(a,8.,12))*(1-.35*smooth(60,120,inland));h=h+.5*noise(r*np.cos(a)*.16,r*np.sin(a)*.16,17)*smooth(2,9,inland)
    # A bog between two low hills, where one sees further.
    h=h*(1-.62*np.exp(-((a-math.radians(27))/math.radians(9))**2));return np.where(d<0,d*.3,h)
# --- Things that grow, as plain triangles -------------------------------------------------------------------
class Heap:
    def __init__(self):self.v=[];self.f=[];self.m=[];self.c=[]
    def tri(self,p,m,c):n=len(self.v);self.v+=p;self.f.append((n,n+1,n+2));self.m.append(m);self.c+=[c]*3
    def tube(self,points,radii,m,c,steps=6):
        base=len(self.v)
        for p,r in zip(points,radii):
            for k in range(steps):q=2*pi*k/steps;self.v.append((p[0]+r*cos(q),p[1]+r*sin(q),p[2]));self.c.append(c)
        for i in range(len(points)-1):
            for k in range(steps):a,b=base+i*steps+k,base+i*steps+(k+1)%steps;self.f+=[(a,b,b+steps),(a,b+steps,a+steps)];self.m+=[m,m]
    def mesh(self,name):
        me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,p)) for p in self.v],[],self.f);me.polygons.foreach_set('material_index',self.m);col=me.color_attributes.new(name='tone',type='FLOAT_COLOR',domain='POINT');col.data.foreach_set('color',np.array([(c,c,c,1) for c in self.c],'f').ravel())
        for m in MATERIALS:me.materials.append(m)
        me.update();return me
NEEDLE,LEAF,BARK,PINEBARK,WHITE_,STONE,SOIL,REED,MOSSY=range(9)
def spruce(rng,h=1.,wide=.15,low=.03,ragged=.3):
    """18 m tall when h is 18. Branches in whorls, each with twigs hanging from it like a fringe."""
    U=rng.uniform;t=Heap();lean=(U(-.01,.01)*h,U(-.01,.01)*h);t.tube([(0,0,-.5),(0,0,.1*h),(lean[0]*.5,lean[1]*.5,.6*h),(*lean,h)],[.012*h,.0095*h,.005*h,.02],BARK,.8,7);z=low*h
    while z<h*.985:
        q=z/h;full=wide*h*(1-q)**.86*(1+.12*sin(q*23))+.10;n=max(4,int(5+5*(1-q)));turn=U(0,2*pi)
        for k in range(n):
            a=turn+2*pi*(k+U(-.3,.3))/n;l=full*U(1-ragged,1.08)
            if rng.random()<.07:l*=U(.3,.6)
            d=np.array([cos(a),sin(a)]);s=np.array([-d[1],d[0]]);sag=U(.22,.42)*(1-.55*q);m=max(3,int(l/.27));tone=U(.72,1.2)
            def at(f):return np.array([*(d*l*f),z-sag*l*f+.34*l*f*f*f])
            for i in range(m):
                f=(i+.6)/m;p=at(f);hang=(.26+.34*(1-f)*l*.42)*U(.75,1.25);w=(.12+.20*l*.30*(1-f*.6))*U(.8,1.2);lit=tone*(.62+.55*f)
                for e in (-1,1):o=np.array([*(s*e*w*1.75+d*.16),-hang*.62]);t.tri([p-[*(d*.11),0],p+[*(d*.13),-.02],p+o],NEEDLE,lit*U(.85,1.15))
                t.tri([p-[*(s*.09),0],p+[*(s*.09),0],p+[*(d*U(-.02,.10)),-hang]],NEEDLE,lit*U(.75,1.05))
            p=at(1.);t.tri([p-[*(s*.10),0],p+[*(s*.10),0],p+[*(d*.24),.03]],NEEDLE,tone*1.3)
        z+=U(.24,.40)*(.62+.022*h)
    for k in range(5):a=U(0,6.28);t.tri([(lean[0]-.03,lean[1],h*.975),(lean[0]+.03,lean[1],h*.975),(lean[0]+.10*cos(a),lean[1]+.10*sin(a),h+U(.0,.35))],NEEDLE,1.15)
    return t
def pine(rng,h=1.,low=.5):
    """A bare trunk, orange higher up, and a crown of round tufts on crooked arms."""
    U=rng.uniform;t=Heap();lean=np.array([U(-.04,.04)*h,U(-.04,.04)*h]);at=lambda q:np.array([*(lean*q*q+.012*h*np.array([sin(q*5),cos(q*4)])*q),h*q]);t.tube([at(q)-[0,0,.5*(q==0)] for q in (0,.1,.25,.4)],[.0135*h,.0115*h,.0100*h,.0088*h],BARK,.85,8);t.tube([at(q) for q in (.4,.55,.7,.85,.97)],[.0088*h,.0074*h,.0056*h,.0034*h,.03],PINEBARK,1.,8)
    def tuft(p,r,tone):
        for k in range(26):
            z=U(-.55,1);a=U(0,6.28);d=np.array([cos(a)*math.sqrt(max(0,1-z*z)),sin(a)*math.sqrt(max(0,1-z*z)),z*.62]);s=np.cross(d,[U(-1,1),U(-1,1),U(-1,1)]);s=s/max(.01,np.linalg.norm(s))*r*.20;b=p+d*r*U(.0,.45);t.tri([b-s,b+s,p+d*r*U(.8,1.2)],NEEDLE,tone*(.66+.42*max(0,z))*U(.85,1.15))
    for k in range(int(20+h*.7)):
        q=low+(1-low)*((k+U(0,1))/(20+h*.7))**.9;a=k*2.4+U(-.5,.5);l=h*.175*(1.12-.80*((q-low)/(1-low))**1.5)*U(.55,1.15);p=at(q);d=np.array([cos(a),sin(a),U(.05,.45)]);tip=p+d*l;t.tube([p,p+d*l*.55-[0,0,.05*l],tip],[.0022*h,.0014*h,.015],PINEBARK,.7,4);tone=U(.75,1.2)
        for i in range(int(3+l*2.2)):f=U(.42,1.08);tuft(p+d*l*f+np.array([U(-.4,.4),U(-.4,.4),U(-.12,.34)])*(.35+l*.14),U(.34,.56)*(.72+.016*h),tone)
    for k in range(6):tuft(at(U(.93,1.0))+[U(-.35,.35),U(-.35,.35),U(-.1,.2)],U(.35,.5),1.05)
    for k in range(7):q=U(.18,low);a=U(0,6.28);p=at(q);t.tube([p,p+[.7*cos(a),.7*sin(a),U(-.15,.1)]],[.022,.008],BARK,.6,3)
    return t
def birch(rng,h=1.):
    """White stem and hanging twigs, light green with a first touch of yellow."""
    U=rng.uniform;t=Heap();lean=np.array([U(-.05,.05)*h,U(-.05,.05)*h]);at=lambda q:np.array([*(lean*q*q),h*q]);t.tube([at(q)-[0,0,.5*(q==0)] for q in (0,.06,.2,.45,.7,.95)],[.012*h,.0092*h,.0075*h,.0052*h,.0030*h,.015],WHITE_,1.,7)
    for k in range(int(20+h*1.3)):
        q=.20+.78*(k+U(0,1))/(20+h*1.3);a=k*2.4+U(-.5,.5);l=h*.20*(1.1-.85*q)*U(.7,1.2)+.3;p=at(q);d=np.array([cos(a),sin(a),.75]);tip=p+d*l;t.tube([p,tip],[.0018*h,.008],BARK,.45,3);tone=U(.75,1.2)
        for i in range(int(20+l*30)):
            f=rng.random()**.6*1.05;c=p+d*l*f+np.array([U(-.30,.30),U(-.30,.30),-rng.random()**1.5*(.4+.55*l)]);r=U(.045,.10);s=np.array([U(-1,1),U(-1,1),U(-.6,.6)]);s=s/np.linalg.norm(s)*r;w=np.cross(s,[U(-1,1),U(-1,1),U(-1,1)]);w=w/max(.01,np.linalg.norm(w))*r*.8;t.tri([c-s-w,c+s-w*.6,c+w*1.2],LEAF,tone*U(.75,1.25))
    return t
def bush(rng):
    U=rng.uniform;t=Heap()
    for k in range(420):a=U(0,6.28);z=rng.random();r=math.sqrt(rng.random())*(1.05-.6*z);c=np.array([r*cos(a),r*sin(a),z*1.1]);s=np.array([U(-1,1),U(-1,1),U(-.5,.5)])*.07;w=np.cross(s,[U(-1,1),U(-1,1),U(-1,1)]);t.tri([c-s-w,c+s-w,c+w*1.4],LEAF,(.5+.6*z)*U(.75,1.2))
    return t
def boulder(rng):
    U=rng.uniform;t=Heap();cuts=[(np.array([U(-1,1),U(-1,1),U(-.6,1)]),U(.68,.95)) for _ in range(9)];N,M=16,9;g=[]
    for j in range(M+1):
        for i in range(N):
            a,b=pi*(j/M-.5),2*pi*i/N;n=np.array([cos(a)*cos(b),cos(a)*sin(b),sin(a)]);r=1.
            for c,f in cuts:c=c/np.linalg.norm(c);r=min(r,f/max(.05,n@c))
            g.append(n*r)
    t.v=g;t.c=[1.]*len(g)
    for j in range(M):
        for i in range(N):a,b=j*N+i,j*N+(i+1)%N;t.f+=[(a,b,b+N),(a,b+N,a+N)];t.m+=[STONE,STONE]
    return t
def reed(rng):
    U=rng.uniform;t=Heap()
    for k in range(130):x,y=U(-1.6,1.6),U(-.6,.6);h=U(.7,1.7);a=U(0,3.14);w=.016;l=np.array([U(-.15,.15),U(-.1,.1)])*h;t.tri([(x-w*cos(a),y-w*sin(a),-.1),(x+w*cos(a),y+w*sin(a),-.1),(x+l[0],y+l[1],h)],REED,U(.7,1.2))
    return t
# --- The scene -----------------------------------------------------------------------------------------------
def material(name,colour,through=0.,spread=.25):
    """Matte, each thing a little lighter or darker than the next, multiplied by the tone stored in its points."""
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();out=n.new('ShaderNodeOutputMaterial');at=n.new('ShaderNodeVertexColor');at.layer_name='tone';info=n.new('ShaderNodeObjectInfo');hue=n.new('ShaderNodeHueSaturation');hue.inputs['Color'].default_value=(*colour,1)
    a=n.new('ShaderNodeMapRange');a.inputs['To Min'].default_value=1-spread;a.inputs['To Max'].default_value=1+spread;l.new(info.outputs['Random'],a.inputs['Value']);b=n.new('ShaderNodeMath');b.operation='MULTIPLY';l.new(a.outputs['Result'],b.inputs[0]);l.new(at.outputs['Color'],b.inputs[1]);l.new(b.outputs['Value'],hue.inputs['Value'])
    c=n.new('ShaderNodeMath');c.operation='MULTIPLY_ADD';c.inputs[1].default_value=.035;c.inputs[2].default_value=.4825;l.new(info.outputs['Random'],c.inputs[0]);l.new(c.outputs['Value'],hue.inputs['Hue']);d=n.new('ShaderNodeBsdfDiffuse');l.new(hue.outputs['Color'],d.inputs['Color']);last=d
    if through:t=n.new('ShaderNodeBsdfTranslucent');l.new(hue.outputs['Color'],t.inputs['Color']);mix=n.new('ShaderNodeMixShader');mix.inputs['Fac'].default_value=through;l.new(d.outputs['BSDF'],mix.inputs[1]);l.new(t.outputs['BSDF'],mix.inputs[2]);last=mix
    l.new(last.outputs[0],out.inputs['Surface']);return m
def setup():
    global MATERIALS
    bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;home=scene.collection
    MATERIALS=[material('needle',(.034,.052,.030),.12,.34),material('leaf',(.128,.158,.042),.38,.30),material('bark',(.085,.072,.060)),material('pine bark',(.200,.105,.060)),material('birch bark',(.56,.55,.51)),material('stone',(.235,.232,.222),0,.35),material('soil',(.040,.044,.022)),material('reed',(.185,.175,.085)),material('slab',(.36,.35,.33),0,.05)]
    kinds={'spruce':[spruce(rng,h,U(.115,.165),U(.02,.10),U(.25,.45)).mesh('spruce') for h in (19,17,15.5,14,12,9,5.5,18)],'pine':[pine(rng,h,U(.42,.62)).mesh('pine') for h in (18,17,16,14.5,13)],'birch':[birch(rng,h).mesh('birch') for h in (14,12.5,11,9)],'bush':[bush(rng).mesh('bush') for _ in range(4)],'stone':[boulder(rng).mesh('stone') for _ in range(7)],'reed':[reed(rng).mesh('reed') for _ in range(4)]}
    print('models',round(time.time()-start,1),{k:[len(m.polygons) for m in v] for k,v in kinds.items()},flush=True)
    def put(kind,a,r,size=1.,sink=.0,which=None,squash=1.):
        ob=bpy.data.objects.new(kind,rng.choice(kinds[kind]) if which is None else kinds[kind][which]);ob.location=(r*sin(a),r*cos(a),float(land(a,r))-sink);ob.rotation_euler=(0,0,U(0,2*pi));ob.scale=(size,size,size*squash);home.objects.link(ob);return ob
    # The ground.
    A=np.linspace(-pi,pi,1400);D=np.concatenate([[-3,-.6,0,.4,1,2,3.5],np.arange(6,150,4.)]);R_=bank(A)[None]+D[:,None];Z=land(A[None],R_);X,Y=R_*np.sin(A),R_*np.cos(A);w=len(A);v=np.stack([X,Y,Z],-1).reshape(-1,3);i,j=np.mgrid[0:len(D)-1,0:w-1];q=i*w+j;me=bpy.data.meshes.new('ground');me.from_pydata(v.tolist(),[],np.stack([q,q+1,q+1+w,q+w],-1).reshape(-1,4).tolist());me.color_attributes.new(name='tone',type='FLOAT_COLOR',domain='POINT').data.foreach_set('color',np.repeat((.75+.9*(noise(v[:,0]*.4,v[:,1]*.4,7)+.35))[:,None],4,1).astype('f').ravel());me.materials.append(MATERIALS[SOIL]);home.objects.link(bpy.data.objects.new('ground',me))
    # Trees. They stand closest at the water, where there is most light, and there spruce and birch hang out over it.
    taken={};count=0
    def free(x,y,gap):
        k=(int(x//4),int(y//4))
        if any((x-u)**2+(y-v)**2<gap*gap for i in (-1,0,1) for j in (-1,0,1) for u,v in taken.get((k[0]+i,k[1]+j),())):return False
        taken.setdefault(k,[]).append((x,y));return True
    for _ in range(60000):
        a=U(-pi,pi);d=.8+62*rng.random()**1.55;r=float(bank(a))+d;behind=abs(a)>math.radians(112)
        # Where the bare rock is, nothing. Just behind it the wood closes again.
        if abs(a-ROCK[0])<ROCK[1]*1.10 and d<8:continue
        bog=math.exp(-((a-math.radians(27))/math.radians(8))**2)
        if rng.random()<bog*(.80 if d<40 else .3):continue
        if not free(r*sin(a),r*cos(a),U(1.6,2.7) if d<12 else U(2.2,3.6)):continue
        # Tall old wood and younger stands follow each other along the shore, with single trees far above the rest.
        stand=float(turnwise(np.array(a),9.,29))+.8*float(turnwise(np.array(a),34.,31));q=rng.random();size=U(.62,1.06)*(1+.42*stand)*(1-.40*bog)*(1.22 if rng.random()<.05 else 1.)*(.92 if behind else 1.)
        kind='birch' if q<(.20 if d<8 else .05)+.16*max(0,-stand) else 'pine' if q<.24+.42*stand else 'spruce'
        if kind=='spruce' and d<6 and rng.random()<.45:put(kind,a,r,size*U(.7,1.),which=rng.choice((4,5,6)))
        else:put(kind,a,r,size)
        count+=1
    for _ in range(5200):
        a=U(-pi,pi);d=.3+7*rng.random()**2
        if abs(a-ROCK[0])>ROCK[1]*1.05 or d>6.5:put('bush',a,float(bank(a))+d,U(.35,1.25),.1,squash=U(.6,1.1))
    for _ in range(2600):a=U(-pi,pi);put('stone',a,float(bank(a))+U(-.7,.9),.10+.80*rng.random()**3,.02,squash=U(.45,.8))
    for a0,width,n in ((-52,7,170),(30,11,330),(66,5,130),(-84,6,130),(90,7,140),(12,2,40)):
        for _ in range(n):a=math.radians(a0+rng.gauss(0,width/2));put('reed',a,float(bank(a))-U(.1,3.2),U(.75,1.15),-.1)
    # The slab: pale granite that slopes into the lake, with a few cracks and nothing on it but lichen.
    N,M=90,30;a,s=np.meshgrid(np.linspace(-1,1,N),np.linspace(0,1,M));az=ROCK[0]+a*ROCK[1];b=bank(az);edge=np.maximum(0,1-np.abs(a)**2.4-.10*noise(a*4,a*0,3));deep=8.5*edge**.6;r=b-1.4*edge+deep*s;h=3.7*edge**.75*smooth(0,.85,s)**.8*(1+.45*noise(a*2.3+4,s*2.1,9))*(1-.42*a+.22*noise(a*5.+2,a*0,27))+.24*noise(a*9,s*6,13)*edge-.12*(1-edge)-.03
    v=np.stack([r*np.sin(az),r*np.cos(az),h],-1).reshape(-1,3);i,j=np.mgrid[0:M-1,0:N-1];q=i*N+j;me=bpy.data.meshes.new('slab');me.from_pydata(v.tolist(),[],np.stack([q,q+1,q+1+N,q+N],-1).reshape(-1,4).tolist());tone=np.clip(1+.55*noise(a*5,h*1.6,19)-.55*(np.abs(noise(a*3.1+h*.3,h*.6,23))<.035)-.62*smooth(.30,.04,h),.18,1.4);me.color_attributes.new(name='tone',type='FLOAT_COLOR',domain='POINT').data.foreach_set('color',np.repeat(tone.ravel()[:,None],4,1).astype('f').ravel());me.materials.append(MATERIALS[MOSSY]);home.objects.link(bpy.data.objects.new('slab',me))
    for x,y,k in ((-.86,.7,.9),(.90,.4,1.1),(.74,.1,.7),(-.98,.3,.7)):put('stone',ROCK[0]+ROCK[1]*x,float(bank(ROCK[0]+ROCK[1]*x))+y,k,.05)
    # The low ridge far behind, seen over the bog.
    for _ in range(4600):
        a=math.radians(U(-24,76));r=U(640,860);top=40*math.exp(-((math.degrees(a)-33)/24)**2)+9*float(turnwise(np.array(a),9.,41));z=top*float(smooth(640,810,r))-2;ob=bpy.data.objects.new('ridge',rng.choice(kinds['spruce'][:4]+kinds['pine'][:3]));ob.location=(r*sin(a),r*cos(a),z);ob.rotation_euler=(0,0,U(0,6.28));k=U(.7,1.15);ob.scale=(k*1.35,k*1.35,k);home.objects.link(ob)
    print('trees',count,round(time.time()-start,1),flush=True)
    cam=bpy.data.cameras.new('round');ob=bpy.data.objects.new('round',cam);home.objects.link(ob);scene.camera=ob;ob.location=(0,0,.04);ob.rotation_euler=(pi/2,0,0);cam.type='PANO';cam.clip_end=2000;cam.clip_start=.5;p=cam if hasattr(cam,'panorama_type') else cam.cycles
    p.panorama_type='EQUIRECTANGULAR';p.latitude_min=-DOWN/SCALE;p.latitude_max=HIGH/SCALE;p.longitude_min=-pi;p.longitude_max=pi
    world=bpy.data.worlds.new('white');scene.world=world;world.use_nodes=True;bg=world.node_tree.nodes['Background'] if 'Background' in world.node_tree.nodes else world.node_tree.nodes.new('ShaderNodeBackground');bg.inputs['Color'].default_value=(.93,.97,1.,1);bg.inputs['Strength'].default_value=1.
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.max_bounces=4;scene.cycles.diffuse_bounces=3;scene.cycles.transparent_max_bounces=4;scene.cycles.pixel_filter_type='BLACKMAN_HARRIS';scene.cycles.filter_width=1.2;scene.cycles.use_denoising=True;scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.03
    scene.render.resolution_x=ROUND;scene.render.resolution_y=HIGH+DOWN;scene.render.resolution_percentage=50 if quick else 100;scene.render.film_transparent=True;scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_depth='32';scene.render.image_settings.color_mode='RGBA';scene.view_settings.view_transform='Raw' if 'Raw' in [i.identifier for i in type(scene.view_settings).bl_rna.properties['view_transform'].enum_items] else 'Standard';return scene
def draw(scene):
    here.mkdir(parents=True,exist_ok=True)
    scene.cycles.samples=24 if quick else 160;scene.render.filepath=str(here/'shore-light.exr');bpy.ops.render.render(write_still=True);print('light',round(time.time()-start,1),flush=True)
    # Once more, with how far away and how high everything is in place of its colour.
    m=bpy.data.materials.new('where');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();geo=n.new('ShaderNodeNewGeometry');em=n.new('ShaderNodeEmission');out=n.new('ShaderNodeOutputMaterial');l.new(em.outputs['Emission'],out.inputs['Surface']);off=n.new('ShaderNodeVectorMath');off.operation='ADD';off.inputs[1].default_value=(1000,1000,1000);l.new(geo.outputs['Position'],off.inputs[0]);l.new(off.outputs['Vector'],em.inputs['Color'])
    scene.view_layers[0].material_override=m;scene.cycles.samples=4 if quick else 16;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=0;scene.render.filepath=str(here/'shore-where.exr');bpy.ops.render.render(write_still=True);print('where',round(time.time()-start,1),flush=True)
def load(p):
    im=bpy.data.images.load(str(p));im.colorspace_settings.name='Non-Color';w,h=im.size;a=np.empty(w*h*4,'f');im.pixels.foreach_get(a);a=a.reshape(h,w,4)[::-1]
    return a if w==ROUND else np.repeat(np.repeat(a,2,0),2,1)
def sky(rise,a):
    """Thin even cloud, white with the faintest folds, a little darker straight above."""
    k=np.minimum(5.,np.cos(rise)/np.maximum(.10,np.sin(rise)+.02));x,y=k*np.sin(a),k*np.cos(a);w=.35*noise(x*.7+9,y*.7,5);f=noise(x*.9+w+2.3,y*.55+w+.4,11)+.55*noise(x*2.1+w,y*1.3,13)+.28*noise(x*4.7,y*3.1+w,17);low=smooth(.0,.30,rise)
    v=.905-.050*smooth(.10,1.5,rise)+.024*f*(.25+.75*low)-.020*(1-low);return v[...,None]*np.array((.985,.998,1.006))
def tone():
    light,where=load(here/'shore-light.exr'),load(here/'shore-where.exr');H=UP+DOWN;rise=(UP-.5-np.arange(H))/SCALE;az=(np.arange(ROUND)+.5)/ROUND*2*pi-pi;R_,A=np.meshgrid(rise,az,indexing='ij');out=sky(np.clip(R_,0,pi/2),A)
    a=np.clip(light[...,3:],0,1);c=light[...,:3]/np.maximum(1e-3,a);q=where[...,:3]/np.maximum(1e-3,where[...,3:])-1000;far=np.hypot(q[...,0],q[...,1]);z=np.clip(q[...,2],0,60);far=np.where(where[...,3]>.02,far,260);A_=A[UP-HIGH:]
    # As a camera that is set for the white sky sees it.
    c=np.maximum(0,c*1.28);c=(c/(1+.18*c))**(1/2.2);c=c*.96+.012;g=c@np.array((.3,.55,.15));c=g[...,None]+(c-g[...,None])*.92
    # Damp air: a little of it everywhere, and a breath of mist that hangs low before and between the trees.
    haze=1-np.exp(-np.maximum(0,far-45)/1350.);drift=np.clip(.45+1.2*noise(A_*9.+z*.03,z*.08+3,51)+.5*noise(A_*31,z*.2,53),0,1);mist=.22*np.exp(-((z-4.0)/4.6)**2)*drift*smooth(130,215,far)+.15*np.exp(-((z-11)/5.)**2)*np.clip(noise(A_*6+7,z*.07,57)*2.2,0,1)*smooth(170,230,far)+.28*smooth(480,680,far)
    t=np.clip(haze+mist,0,.85)[...,None];c=c*(1-t)+np.array((.800,.825,.832))*t;k=UP-HIGH;out[k:]=c*a+out[k:]*(1-a)
    # Below the waterline the same trees upside down. Only the filter of the texture reads a few of these rows.
    out[UP:]=out[UP-1:UP-1-DOWN:-1]*np.array((.90,.92,.92))
    out+=(np.random.default_rng(4).random(out.shape)-.5)/255
    p=root/'Sources/Kitchen/Stage/Boathouses/Shore.png';p.parent.mkdir(parents=True,exist_ok=True);im=bpy.data.images.new('panorama',ROUND,H);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(np.concatenate([np.clip(out,0,1),np.ones((H,ROUND,1))],2)[::-1].astype('f').ravel());im.file_format='PNG';im.filepath_raw=str(p);im.save()
    # What the script asks for: how high the treetops come, by direction.
    top=np.where(a[...,0]>.5,(HIGH-np.arange(HIGH+DOWN))[:,None],0).max(0)/SCALE*180/pi;print('Shore.png',out.shape,'treetops',{d:round(float(np.median(top[int((d+180)/360*ROUND)-20:][:40])),1) for d in range(-170,180,20)},round(time.time()-start,1))
if __name__=='__main__':
    if 'tone' not in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []):draw(setup())
    tone()
