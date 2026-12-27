"""Lövvik simhall, Saturday and Monday. Cycles backgrounds and matching camera calibration for Metal.
Metres, Z up. Pool surface at zero, shallow end at X=0, deep end at X=25.
"""
import bpy as b
from mathutils import Vector
from math import sin, cos, pi, atan2
from pathlib import Path
import os, random, json
from bpy_extras.object_utils import world_to_camera_view

root = Path(__file__).resolve().parents[2]
stage = root/'Sources/Kitchen/Stage'
draft = int(os.environ.get('WIDTH', 0))
out = root/'work/pool' if draft else stage/'Pool'
out.mkdir(parents=True, exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
sc = b.context.scene
random.seed(317)
R = random.uniform

def mesh(name, v, f, mat, wear=0, smooth=False):
    data = b.data.meshes.new(name)
    data.from_pydata(v, [], f)
    data.materials.append(mat)
    if smooth:
        for p in data.polygons:
            p.use_smooth = True
    o = b.data.objects.new(name, data)
    sc.collection.objects.link(o)
    if wear:
        bevel = o.modifiers.new('Edge', 'BEVEL')
        bevel.width = wear
        bevel.segments = 3
        o.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return o

def box(p, d, mat, k=0, name='Slab'):
    v = [((i%2-.5)*d[0], (i//2%2-.5)*d[1], (i//4-.5)*d[2]) for i in range(8)]
    f = [(0,2,3,1), (0,1,5,4), (1,3,7,5), (3,2,6,7), (2,0,4,6), (4,5,7,6)]
    o = mesh(name, v, f, mat, k)
    o.location = p
    return o

def lathe(p, profile, mat, n=48):
    v = [(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for r,z in profile for i in range(n)]
    f = [(i, j, j+n, i+n) for i in range(len(v)-n) for j in [i-i%n+(i+1)%n]]
    o = mesh('Turned',v,f,mat,smooth=True)
    o.location = p
    return o

def cyl(p, r, h, mat, axis='z', n=32):
    a=h/2
    k=min(r*.055, h*.1)
    o=lathe(p,[(0,-a),(r-k,-a),(r,k-a),(r,a-k),(r-k,a),(0,a)],mat,n)
    if axis=='y':o.rotation_euler.x=pi/2
    if axis=='x':o.rotation_euler.y=pi/2
    return o

def pipe(pts,r,m,curve=False):
    cu=b.data.curves.new('Tube','CURVE')
    cu.dimensions='3D'
    cu.bevel_depth=r
    cu.bevel_resolution=3
    cu.resolution_u=10
    s=cu.splines.new('BEZIER' if curve else 'POLY')
    nodes=s.bezier_points if curve else s.points
    nodes.add(len(pts)-1)
    for p,v in zip(nodes,pts):
        p.co=v if curve else (*v,1)
        if curve:p.handle_left_type=p.handle_right_type='AUTO'
    cu.materials.append(m)
    o=b.data.objects.new('Tube',cu)
    sc.collection.objects.link(o)
    return o

fonts = {}
def word(text, p, size, m, side=0, font='Arial Bold', flat=False):
    if font not in fonts:
        fonts[font]=b.data.fonts.load('/System/Library/Fonts/Supplemental/'+font+'.ttf')
    t=b.data.curves.new(text, 'FONT')
    t.body=text
    t.font=fonts[font]
    t.size=size
    t.align_x=t.align_y='CENTER'
    t.materials.append(m)
    o=b.data.objects.new(text,t)
    sc.collection.objects.link(o)
    o.location=p
    o.rotation_euler=(0 if flat else pi/2,0,side)
    return o

def lamp(p, target, color, power, size, depth):
    a=b.data.lights.new('Softbox','AREA')
    a.energy=power
    a.color=color
    a.shape='RECTANGLE'
    a.size=size
    a.size_y=depth
    o=b.data.objects.new('Light',a)
    sc.collection.objects.link(o)
    o.location=p
    o.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return o

def mat(name,c,r=.48,m=0,glow=0,grain=0,tile=None,amount=.18):
    a=b.data.materials.new(name)
    a.use_nodes=True
    n=a.node_tree.nodes
    link=a.node_tree.links.new
    p=n.get("Principled BSDF")
    p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=r
    p.inputs['Metallic'].default_value=m
    if glow:
        p.inputs['Emission Color'].default_value=(*c,1)
        p.inputs['Emission Strength'].default_value=glow
    pos=n.new('ShaderNodeNewGeometry').outputs['Position']
    def colour(x):return (*[v*x for v in c],1)
    if tile:
        scale,axis=tile
        vec=n.new('ShaderNodeSeparateXYZ')
        link(pos,vec.inputs[0])
        coords=n.new('ShaderNodeCombineXYZ')
        for i,k in enumerate(axis):link(vec.outputs[k],coords.inputs[i])
        tex=n.new("ShaderNodeTexBrick")
        tex.offset=0
        for key,value in [('Scale',1/scale),('Brick Width',1.),('Row Height',1.),('Mortar Size',.008),
                          ('Mortar Smooth',.92),('Color1',colour(1+amount)),('Color2',colour(1-amount)),
                          ('Mortar',colour(.18))]:
            tex.inputs[key].default_value=value
        link(coords.outputs[0],tex.inputs[0])
        link(tex.outputs[0],p.inputs['Base Color'])
        bump=n.new("ShaderNodeBump")
        bump.invert=True
        bump.inputs['Strength'].default_value=.55
        bump.inputs['Distance'].default_value=.002
        link(tex.outputs[1],bump.inputs['Height'])
        link(bump.outputs[0],p.inputs['Normal'])
    if grain:
        tex=n.new("ShaderNodeTexNoise")
        tex.inputs['Scale'].default_value=grain
        tex.inputs['Detail'].default_value=5
        link(pos,tex.inputs[0])
        ramp=n.new("ShaderNodeValToRGB")
        for el,v in zip(ramp.color_ramp.elements,[1-amount*2,1+amount*2]):el.color=colour(v)
        link(tex.outputs[0],ramp.inputs[0])
        link(ramp.outputs[0],p.inputs['Base Color'])
        bump=n.new("ShaderNodeBump")
        bump.inputs['Strength'].default_value=amount
        bump.inputs['Distance'].default_value=min(.018, .12/grain)
        link(tex.outputs[0],bump.inputs['Height'])
        link(bump.outputs[0],p.inputs['Normal'])
    return a

teal=mat('Enamel',(.026,.139,.149),.33,.24,grain=260)
brass=mat('Brass',(.55,.35,.103),.27,.83,grain=150)
metal=mat('Chrome',(.63,.67,.68),.2,.92,grain=285,amount=.06)
dull=mat('Brushed',(.44,.45,.43),.34,.82,grain=260)
cream=mat('Cream',(.77,.74,.64),.33,grain=82,amount=.075)
iron=mat('Frames',(.084,.106,.106),.31,.53)
black=mat('Rubber',(.016,.017,.018),.48,grain=72)
blue=mat('Cobalt',(.012,.065,.37),.29)
red=mat('Red',(.63,.035,.01),.31)
white=mat('White',(.89,.88,.84),.31)
wood=mat('Varnish',(.44,.212,.077),.39,grain=14)
concrete=mat('Concrete',(.38,.343,.285),.65,grain=30,amount=.36)
deck=mat('Wet deck',(.51,.443,.36),.207,tile=(.153,'XY'))
lobby=mat('Quarry tile',(.32,.273,.228),.335,tile=(.18,'XY'))
wall=mat('Ivory',(.67,.618,.51),.31,tile=(.153,'XZ'),amount=.08)
end=mat('Ceramic',(.79,.77,.71),.28,tile=(.153,'YZ'),amount=.07)
strip=mat('Stripe',(.015,.157,.186),.28,tile=(.153,'XZ'))
beams=mat('Glulam',(.49,.26,.115),.48,grain=6,amount=.26)
light=mat('Lamps',(.99,.88,.66),glow=6)
cold=mat('Bright',(.78,.89,.98),glow=4)
glass=mat('Old glass',(.15,.193,.21),.08,.64)
n=glass.node_tree.nodes
l=glass.node_tree.links.new
t=n.new("ShaderNodeBsdfTransparent")
t.inputs[0].default_value=(.895,.949,.943,1)
mix=n.new('ShaderNodeMixShader')
mix.inputs[0].default_value=.063
l(t.outputs[0],mix.inputs[1])
l(n.get("Principled BSDF").outputs[0],mix.inputs[2])
l(mix.outputs[0],n.get("Material Output").inputs[0])
sc.world=b.data.worlds.new('September')
sc.world.use_nodes=True
sky=sc.world.node_tree
env=sky.nodes.new('ShaderNodeTexEnvironment')
env.image=b.data.images.load(str(stage/'Pier/Panorama.png'))
hue=sky.nodes.new('ShaderNodeHueSaturation')
hue.inputs['Saturation'].default_value=.56
sky.links.new(env.outputs[0],hue.inputs['Color'])
sky.links.new(hue.outputs[0],sky.nodes['Background'].inputs['Color'])
sky.nodes['Background'].inputs['Strength'].default_value=.69

# Basin and reflections. A fraction of the diffuse sea-green colour stays in
# the steepest reflections. Metal moves the specular highlights over this.
aqua=mat('Porcelain',(.028,.41,.534),.4,glow=.28,tile=(.124,'XY'))
navy=mat('Lane bottom',(.012,.078,.147),.55,glow=.19)
water=mat('Chlorine',(.12,.77,.81),.046)
n=water.node_tree.nodes
l=water.node_tree.links.new
p=n['Principled BSDF']
p.inputs['Transmission Weight'].default_value=.91
p.inputs['IOR'].default_value=1.333
p.inputs['Emission Color'].default_value=(.004,.208,.236,1)
p.inputs['Emission Strength'].default_value=.43
tex=n.new('ShaderNodeTexNoise')
tex.inputs['Scale'].default_value=3.1
tex.inputs['Detail'].default_value=3
tex.inputs['Roughness'].default_value=.51
l(n.new('ShaderNodeNewGeometry').outputs['Position'],tex.inputs[0])
bump=n.new('ShaderNodeBump')
bump.inputs['Strength'].default_value=.52
bump.inputs['Distance'].default_value=.037
l(tex.outputs[0],bump.inputs['Height'])
l(bump.outputs[0],p.inputs['Normal'])
mesh('Still',[(0,0,0),(25,0,0),(25,10,0),(0,10,0)],[(0,1,2,3)],water)
box((12.5,5,-1.66),(25.1,10,.12),aqua).rotation_euler.y=.04
for x in [-1,26]:
    box((x,5,-1.06),(2,10,2.8),end)
    box((x,5,.336),(2,10,.018),deck)
for y in [-1,11]:
    box((12.5,y,-1.06),(29,2,2.8),wall)
    box((12.5,y,.337),(29,2,.016),deck)
    box((12.5,y+(1 if y<0 else -1)*.98,.342),(25,.1,.036),cream,.012)
    box((12.5,y*.871+.61,.342),(25,.18,.01),iron)
    for i in range(520):
        box((i*.048,y*.871+.61,.35),(.034,.18,.014),cream)
for x,side,mark in [(.003,1,'1,10 m'),(24.997,-1,'2,10 m')]:
    box((x,1.58,.175),(.008,1.052,.286),white)
    word(mark,(x+side*.005,1.58,.18),.34,blue,side*pi/2)
    for y in [1.035,2.13]:box((x,y,.175),(.008,.04,.282),blue)
    box((x,5,.345),(.092,10,.024),cream,.006)
for i in range(5):
    y=1+i*2
    box((12.5,y,-1.59),(25,.22,.02),navy).rotation_euler.y=.04
    for x in [1.8,23.2]:box((x,y,-1.08-.04*x),(.22,.96,.02),navy)
    x=25.33
    box((x,y,.592),(.275,.35,.5),cream,.021)
    box((x-.032,y,.853),(.64,.62,.086),white,.017)
    box((x-.032,y,.898),(.61,.59,.018),blue,.01)
    word(str(i+1),(x,y-.176,.606),.24,blue)
    for offs in [-.185,.185]:
        pipe([(25.21,y+offs,.8),(24.944,y+offs,.7),(24.933,y+offs,.487)],.019,metal,True)
    cyl((24.933,y,.496),.019,.41,metal,'y')
for y in [2,4,6,8]:
    cyl((12.5,y,.018),.01,25,cream,'x')
    for i in range(174):
        x=.044+i*.1436
        m=red if x<4.96 or x>20 else (blue if i//4%2 else white)
        lathe((x,y,.016),[(.023,-.067),(.054,-.057),(.055,-.035),(.035,-.028),(.054,-.01),
                           (.054,.009),(.036,.024),(.055,.032),(.054,.054),(.023,.067)],m,12).rotation_euler.y=pi/2
# Same pair of ladders in the newspaper and on Monday. Non-slip yellow
# sleeves distinguish the shallow rails even when the depth tile is hidden.
shallow, deep = .52, 24.49
rubber=mat('Yellow rail cover',(.987,.52,.008),.41,glow=.085,grain=483,amount=.091)
for x in [shallow,deep]:
    for j in [-.265,.265]:
        rail=[(x+j,-.68,.342),(x+j,-.678,.736),(x+j,-.67,.88),(x+j,-.55,1.02),
              (x+j,-.25,1.101),(x+j,.11,1.112),(x+j,.233,1.01),
              (x+j,.239,.79),(x+j,.239,.36),(x+j,.239,-.86)]
        pipe(rail,.024,metal,True)
        if x == shallow:
            pipe(rail[1:-2],.038,rubber,True)
            for p in (rail[1],rail[-3]):cyl(p,.039,.025,iron)
        cyl((x+j,-.68,.358),.057,.029,metal)
    for j in range(4):box((x,.235,.17-.25*j),(.54,.107,.041),dull,.006)
for x in [5,20]:
    for y in [-.74,10.76]:cyl((x,y,1.46),.023,2.23,metal)
    pipe([(x,y,2.21+.007*(y-5)**2) for y in [-.74,3,7,10.76]],.006,black,True)
    for i in range(29):
        y=i*.397-.65
        z=2.21+.007*(y-5)**2
        mesh('Flags',[(x,y,z),(x,y+.32,z),(x+R(-.03,.03),y+.16,z-.354)],[(0,1,2)],blue if i%2 else cream)


# The public gallery runs outside a sealed inner pane.
for x in [-2.08,27.08]:
    box((x,4.6,3),(.16,15,6),end)
    box((x+(.09 if x<0 else -.09),5,1.77),(.035,14,.153),teal)
    for y in [2,6,9.3]:
        box((x+(.1 if x<0 else -.1),y,3.8),(.09,1.32,2.4),wood)
        for i in range(13):box((x+(.16 if x<0 else -.16),y-.61+i*.1,3.8),(.047,.031,2.4),beams)
    d=1 if x<0 else -1
    cyl((x+d*.16,3.2,2.5),.373,.098,iron,'x')
    cyl((x+d*.221,3.2,2.5),.34,.04,white,'x')
    for i in range(12):
        t=i*pi/6
        box((x+d*.247,3.2+.302*sin(t),2.5+.302*cos(t)),(.008,.015,.05),black).rotation_euler.x=-t
    # Two minutes after they have met at the doors. Both dials are read from the pool.
    for t,reach,thick in [((8+37/60)*pi/6,.185,.014),(37*pi/30,.285,.009)]:
        pipe([(x+d*.26,3.2-d*.05*sin(t),2.5-.05*cos(t)),(x+d*.26,3.2+d*reach*sin(t),2.5+reach*cos(t))],thick,iron)
for x in range(-2,28):
    box((x,12,2.89),(.07,.103,5.81),iron,.005)
    if x%4==0:
        box((x,11.8,2.96),(.22,.31,5.94),beams,.009)
        # A little narrower than the post it enters. Faces that coincide shade each other black.
        box((x,5,5.36),(.216,14,.744),beams,.009)
for z in [.48,1.21,3.78,4.01,5.31]:box((12.5,12,z),(29,.108,.073),iron)
box((12.5,12,.375),(29,.1,.75),concrete)
box((12.5,12,3),(29,.015,5.85),glass)
box((12.5,4.9,5.86),(30,14.4,.28),cream)
for x in range(-1,28,3):
    for y in [1.3,5.2,9.1]:
        box((x,y,4.91),(1.963,.26,.115),iron,.012)
        for k in [-.071,.071]:box((x,y+k,4.85),(1.862,.064,.03),light)
        for k in [-.75,.75]:cyl((x+k,y,5.34),.006,.9,iron)
for x in [2,9,16,23]:
    lamp((x,11.7,3.5),(x,0,.2),(.76,.88,1),610,6.65,4.35)
    lamp((x,4.5,4.75),(x,3,0),(1,.909,.79),210,6,3)
    # Stack of benches under the windows
    for y in [10.95,11.09,11.23]:
        box((x,y,.77),(4.2,.131,.044),beams,.004)
    for k in [-1.6,0,1.6]:
        box((x+k,11.1,.548),(.048,.36,.42),iron)
    for k in range(2):
        c=[red,teal,cream,blue][(x+k)%4]
        box((x+k*.47,11.04,.835),(.385,.41,.095),c,.041)
        box((x+k*.47,10.86,.703),(.38,.064,.331),c,.026)
for x in [-1,3,7,11,15,19,23,26]:
    box((x,-2,3.15),(.094,.14,5.68),iron,.009)
    box((x,-2.05,1.85),(.115,.115,3.06),teal,.004)
for z in [.611,3.085]:
    box((12.5,-2,z),(29,.182,.087),teal,.008)
box((12.5,-2,.39),(29,.14,.394),wall)
box((12.5,-2,4.35),(29,.16,2.46),wall)
box((12.5,-2.004,1.8),(29,.018,2.522),glass)
box((12.5,-2.17,.617),(29,.421,.047),wood,.008)
box((12.5,-3.93,.274),(29,3.92,.14),lobby)
box((12.5,-3.93,3.18),(29,3.92,.174),cream)
gallery=[]
for x in range(-1,28,3):
    gallery+=[box((x,-4,3.08),(1.59,.396,.083),white,.006),box((x,-4,3.03),(1.51,.324,.031),light),
              lamp((x,-4,2.98),(x,-3.8,.4),(1,.862,.694),37,1.5,.4)]
for x,w in [(-.135,3.73),(15.52,23.32)]:
    box((x,-5.75,1.85),(w,.18,3.18),wall)
    box((x,-5.647,2.066),(w,.033,.153),strip)
    box((x,-5.642,.46),(w,.044,.21),iron)
for x in range(5,27,3):
    for z in [.635,.736,.837,.938]:
        box((x,-5.352,z),(2.65,.43,.075),wood,.018)
    for k in [-.92,.92]:box((x+k,-5.352,.477),(.064,.35,.29),iron)
# Entry vestibule. Left-hand side opens onto the gallery window.
for x in [2,3.86]:
    box((x,-6.482,1.81),(.1 if x>3 else .01,1.4,2.96),end if x>3 else glass)
    if x>3:box((x-.055,-6.48,2.065),(.027,1.36,.153),teal)
box((2.93,-6.45,.267),(2,1.48,.155),lobby)
box((2.93,-6.45,3.119),(2,1.48,.15),cream)
for x in [2,2.857,3,3.86]:
    box((x,-7.18,1.748),(.133,.101,2.814),teal,.009)
    for sign in [-1,1]:box((x+sign*.067,-7.18,1.748),(.022,.072,2.78),black,.003)
for z in [.441,2.839,3.103]:box((2.93,-7.18,z),(1.965,.11,.162),teal,.008)
box((2.93,-7.19,1.7),(1.86,.006,2.54),glass)
for x,d in [(2.853,-1),(3.007,1)]:
    for side in [-1,1]:
        y=-7.186+side*.05
        pipe([(x,y,1.307),(x+d*.073,y+.101*side,1.307),(x+d*.1,y+.1*side,1.362),
              (x+d*.1,y+.1*side,1.774),(x+d*.073,y+.1*side,1.81),(x,y,1.81)],.019,metal,True)
        for z in [1.307,1.81]:cyl((x,y,z),.029,.025,dull,'y')
cyl((2.931,-7.229,1.48),.043,.038,metal,'y')
box((2.931,-7.251,1.48),(.008,.01,.036),black,.002)
for x,angle in [(3.227,.12),(3.503,-.21)]:
    box((x,-7.196,2.179),(.047,.001,.083),cream).rotation_euler.y=angle
    for j in range(74):
        box((x+R(-.017,.017),-7.198,2.18+R(-.037,.037)),(R(.001,.006),.0004,R(.001,.003)),cream)
box((2.94,-6.98,.353),(1.81,.448,.016),black)
for i in range(96):box((2.059+i*.018,-6.98,.363),(.008,.45,.008),iron)
gallery.append(lamp((2.91,-6.39,3),(2.94,-6.4,.4),(1,.85,.66),26,.45,.45))
# Exterior. Yellow brick, cream pointing, sheltered bus stop.
brick=mat('Brick',(.483,.238,.098),.66,grain=41,amount=.305)
for x,w in [(-2,8),(10.91,14)]:
    box((x,-6.674,2.37),(w,1,4.14),concrete)
    for j in range(26):
        box((x,-7.181,.5+j*.12),(w,.027,.111),brick)
        for i in range(int(w/.375)):
            box((x-w/2+.088+.164*(j%2)+i*.375,-7.196,.5+.12*j),(.012,.012,.117),concrete)
    box((x,-7.2,.47),(w,.1,.245),concrete)
box((2.92,-7.05,3.81),(2,.24,1.37),concrete)
box((2.92,-7.94,3.24),(6.33,1.98,.232),teal,.025)
box((2.92,-7.396,3.976),(9.5,.317,1.3),wall)
word('LÖVVIK   SIMHALL',(2.92,-7.597,3.977),.803,teal)
for x in [.1,5.76]:cyl((x,-8.56,1.73),.072,2.802,teal)
box((3,-14,.16),(28,14,.364),concrete)
for i in range(51):box((-9+.5*i,-13,.342),(.006,12,.003),iron)
for j in range(17):box((3,-7.25-.5*j,.342),(24,.005,.003),iron)
for i in range(8):
    x=6.4+.42*i
    pipe([(x,-8,.34),(x,-8,.825),(x,-8.38,.882),(x,-8.623,.765),(x,-8.625,.35)],.017,dull,True)
for x in [-1.66,7.44]:
    box((x,-7.333,1.924),(1.393,.145,1.761),dull,.022)
    box((x,-7.424,1.923),(1.316,.064,1.691),teal,.012)
    word('MORGONSIM',(x,-7.471,2.459),.181,cream)
    word('06.30 – 09.00',(x,-7.471,1.34),.162,cream)
    for z in [1.71,1.82,1.93]:
        pipe([(x-.488+j*.02,-7.47,z+.025*sin(j*.416)) for j in range(50)],.013,white)
cyl((.169,-12.05,1.7),.04,2.8,dull)
box((.169,-12.059,2.52),(.75,.11,.67),teal,.041)
word('Lövvik',(.169,-12.12,2.655),.173,white)
word('Simhallen',(.169,-12.12,2.506),.138,white)
word('Buss  408',(.169,-12.12,2.329),.092,light)
for x in [-2,-1.5,-1,-.5]:
    box((x,-11.37,.794),(.483,.411,.059),beams,.006)
    box((x,-11.37,.54),(.031,.28,.491),iron)
for i in range(132):
    x=R(-2.976,7.845)
    y=R(-14.86,-7.24)
    box((x,y,.346),(.022,.054,.001),random.choice([beams,brick,wood])).rotation_euler.z=R(-pi,pi)
lamp((1,-12,6),(3,-7,1.82),(.816,.9,1),282,4,4)

# Tree line from the game's September lake, distant across the playing field.
back=mat("Field",(.13,.25,.23))
nodes=back.node_tree.nodes
link=back.node_tree.links.new
photo=nodes.new("ShaderNodeTexImage")
photo.image=env.image
link(photo.outputs['Color'],nodes['Principled BSDF'].inputs['Base Color'])
link(photo.outputs['Color'],nodes['Principled BSDF'].inputs['Emission Color'])
nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.12
field=mesh("Trees",[(-56,43,-5),(83,43,-5),(83,43,43),(-56,43,43)],[(0,1,2,3)],back)
uv=field.data.uv_layers.new()
for i,q in enumerate([(0,.026),(1,.026),(1,1),(0,1)]):uv.data[i].uv=q

cyl((3.784,-6.432,2.371),.087,.044,dull,'x')
cyl((3.752,-6.432,2.371),.079,.054,cream,'x')


# Coin-operated coffee, ochre 1970s laminate and steel.
x=4.863
box((x,-5.284,1.263),(.814,.674,1.84),iron,.029)
box((x,-4.951,1.281),(.787,.034,1.762),black,.015)
box((x,-4.916,1.44),(.731,.023,1.376),dull,.009)
amber=mat('Coffee',(.449,.137,.03),.36,.32,grain=80)
box((x-.118,-4.888,1.917),(.484,.048,.368),amber,.009)
box((x-.118,-4.857,1.914),(.438,.014,.304),black,.009)
word('K A F F E',(x-.125,-4.847,1.927),.092,light,pi)
word('LÖVVIK',(x-.125,-4.847,1.828),.026,cream,pi)
for j,label in enumerate(['Kaffe','Kaffe med mjölk','Choklad','Varmt vatten']):
    z=1.669-j*.072
    box((x-.126,-4.896,z),(.415,.036,.058),cream,.003)
    word(label,(x-.118,-4.876,z),.039,black,pi)
    cyl((x+.073,-4.865,z),.025,.027,black,'y')
    cyl((x+.073,-4.849,z),.02,.022,teal,'y')
    cyl((x-.319,-4.878,z),.005,.014,light,'y')
box((x+.242,-4.884,1.86),(.176,.042,.38),iron,.007)
box((x+.242,-4.853,1.966),(.143,.027,.077),black,.006)
word('10 kr',(x+.242,-4.837,1.965),.052,light,pi)
cyl((x+.242,-4.844,1.764),.046,.058,dull,'y')
box((x+.242,-4.811,1.764),(.006,.026,.046),black,.003)
box((x-.066,-4.883,1.144),(.567,.05,.51),black,.025)
box((x-.066,-4.815,.963),(.475,.23,.036),dull,.005)
cyl((x-.106,-4.846,1.344),.046,.098,dull)
for i in range(18):
    box((x+.252,-4.893,.511+i*.019),(.174,.012,.008),iron)
for i in range(25):
    box((x-.27+i*.017,-4.784,.983),(.006,.154,.006),iron)
# Counter and swimming timetable.
x=8.45
box((x,-4.353,.823),(3.981,.507,.942),teal,.021)
box((x,-4.353,1.344),(4.113,.62,.107),wood,.017)
for i in range(60):
    box((x-1.947+i*.066,-4.095,.843),(.039,.017,.902),beams,.003)
box((x-.514,-4.35,1.569),(.114,.23,.36),iron,.014)
box((x-.514,-4.35,1.727),(.592,.08,.374),black,.014).rotation_euler.x=-.174
box((x+.442,-4.214,1.421),(.14,.201,.068),iron,.014)
box((x+.442,-4.212,1.449),(.115,.101,.017),teal,.006)
for i in range(8):
    cyl((x+.79,-4.36,1.407+i*.023),.068,.022,blue if i%2 else red)
for i in range(11):
    for j in range(3):
        k=x-1.468+i*.126
        z=1.367+j*.19
        box((k,-5.599,z),(.014,.139,.174),iron)
        box((k+.057,-5.599,z-.087),(.124,.139,.019),wood)
        cyl((k+.089,-5.556,z-.061),.031,.057,random.choice([blue,red,teal,cream]),'y')
word('R E C E P T I O N',(x,-5.594,2.447),.193,teal,pi)
box((x+.951,-5.566,1.898),(.81,.057,.917),teal,.006)
for i,line in enumerate(['ENTRÉ','Vuxen        60 kr','Barn           25 kr','Familj       145 kr','Årskort    950 kr']):
    word(line,(x+.951,-5.531,2.21-.147*i),.093,cream,pi)
# Looking down into the small front compartment. Offset from other cameras.
canvas=mat('Canvas',(.027,.047,.061),.68,grain=780,amount=.46)
linen=mat('Cotton',(.175,.109,.047),.76,grain=780,amount=.49)
flax=mat('Thread',(.37,.253,.144),.73,grain=680)
gold=mat('Nordic gold',(.678,.466,.145),.31,.81,grain=908,amount=.175)
x,y,z=-.15,-3.4,1.108
box((x,y,z-.042),(.412,.259,.062),canvas,.024)
box((x,y+.032,z-.013),(.353,.123,.021),linen,.009)
for k in [-1,1]:
    def edge(a):
        return (x+a,y+k*(.058+sin(a*35)*.005+cos(a*13)*.018)+.022,z+.027+.006*cos(37*a))
    pts=[edge(i*.003) for i in range(-65,66)]
    pipe([(a,b+k*.043,c-.043) for a,b,c in pts],.059,canvas)
    pipe(pts,.004,black)
    for i,(a,b1,c) in enumerate(pts):
        box((a,b1-k*.002,c+.002),(.00196,.0044,.00257),dull,.00049)
        box((a,b1+k*.018,c+.012),(.0023,.00044,.00041),flax)
box((x-.096,y+.061,z+.001),(.087,.054,.002),cream,.001).rotation_euler.z=.12
word('LÖVVIK',(x-.091,y+.052,z+.0022),.009,teal,flat=True)
for j in range(25):box((x-.12+j*.0017,y+.04,z+.0022),(R(.0003,.0012),.008,.00023),black)
for dx,dy in [(-.041,-.002),(-.019,-.009)]:
    lathe((x+dx,y+dy,z+.0032),[(.012+.001*cos(i*pi/6),.001*sin(i*pi/6)) for i in range(13)],dull)
box((x-.057,y-.004,z+.004),(.033,.006,.003),brass,.0006)
cyl((x-.076,y-.004,z+.004),.008,.003,brass)
for j in range(6):box((x-.046-.003*j,y-.007,z+.004),(.002,R(.002,.006),.002),brass)
x+=.029
y+=.001
cyl((x,y,z-.0005),.011,.0034,gold,'z',112)
for r in [.00961,.0106]:
    lathe((x,y,z+.00132),[(r+.000247*cos(i*pi/6),.00029*sin(i*pi/6)) for i in range(13)],gold,96)
for j in range(70):
    cyl((x+.0101*cos(j*pi/35),y+.0101*sin(j*pi/35),z+.00136),.000102,.00013,gold,'z',8)
for label,dy,h in [('10',.002,.0123),('KRONOR',-.0039,.0038)]:
    o=word(label,(x,y+dy,z+.00146),h,brass,flat=True)
    o.data.extrude=.000144
    o.data.bevel_depth=.000068
    o.data.bevel_resolution=3
lamp((x+.15,y+.146,1.254),(x,y,z),(1,.844,.648),.566,.113,.044)
lamp((x-.09,y-.1,1.332),(x,y,z),(.731,.862,1),.501,.072,.062)


cam=sc.camera=b.data.objects.new('POV',b.data.cameras.new('POV'))
sc.collection.objects.link(cam)
cam.data.sensor_width=36
cam.data.sensor_fit='HORIZONTAL'
cam.data.clip_start=.017
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=9
sc.render.engine="CYCLES"
try:
    gpu=b.context.preferences.addons['cycles'].preferences
    gpu.compute_device_type='METAL'
    gpu.get_devices()
    for dev in gpu.devices:dev.use=(dev.type=='METAL')
    if any(d.use for d in gpu.devices):sc.cycles.device='GPU'
except TypeError:pass
sc.cycles.samples=int(os.getenv("SAMPLES",18))
sc.cycles.use_denoising=True
sc.cycles.max_bounces=5
sc.cycles.transparent_max_bounces=10
sc.render.resolution_x=draft or 2280
sc.render.resolution_y=sc.render.resolution_x//2
sc.render.resolution_percentage=100
sc.view_settings.view_transform="AgX"
sc.view_settings.look="AgX - High Contrast"
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=96
sc.render.use_persistent_data=True
views={}
selected=os.environ.get('SHOTS','').split()
def shot(name,eye,at,lens,fstop=5.6,focus=None,ev=0,around=None):
    """`lens` frames the live view. With `around`, the picture itself is a panorama from the same eye:
    degrees to the left, right, below and above the line of sight, so that the player can look about."""
    cam.location=eye
    cam.rotation_euler=(Vector(at)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    cam.data.dof.aperture_fstop=fstop
    cam.data.dof.focus_distance=focus or (Vector(at)-cam.location).length
    sc.view_settings.exposure=ev-.67
    b.context.view_layer.update()
    def point(p):
        u,v,w=world_to_camera_view(sc,cam,Vector(p))
        return [round(u,5),round(1-v,5)]
    views[name]=dict(eye=eye,at=at,lens=lens,
        number=point((.009 if eye[0]<14 else 24.991,1.58,.18)),
        blocks=[point((25.30,1+i*2,.81)) for i in range(5)] if name=='Far' else [])
    if not selected or name in selected:
        if around:
            left,right,low,high=(a*pi/180 for a in around)
            cam.data.type='PANO'
            pano=cam.data if hasattr(cam.data,'panorama_type') else cam.data.cycles
            pano.panorama_type='EQUIRECTANGULAR'
            pano.longitude_min,pano.longitude_max=left,right
            pano.latitude_min,pano.latitude_max=low,high
            size=sc.render.resolution_x,sc.render.resolution_y
            # As sharp at the eye as the flat pictures were.
            sc.render.resolution_x=draft or round((32 if lens<20 else 35)*(around[1]-around[0])/16)*16
            sc.render.resolution_y=round(sc.render.resolution_x*(high-low)/(right-left)/2)*2
        # Overhead, the lamps behind her, also the one in the vestibule, would lie in the old pane as grey smears on the ceiling and walls.
        for o in gallery:o.visible_glossy=not around
        folder=stage/'Depth' if name=='Entrance' and not draft else out
        sc.render.filepath=str(folder/(name+'.jpg'))
        b.ops.render.render(write_still=True)
        if around:
            cam.data.type='PERSP'
            sc.render.resolution_x,sc.render.resolution_y=size
    if around:views[name]['around']=[round(a*pi/180,5) for a in around]

shot('Stop',(.41,-14.7,1.95),(2.238,-7.2,2.36),28)
door=((2.87,-8.342,2.067),(2.934,-7.182,1.915),28,12,1.76)
shot('Doors',*door)
# In the views of the pool the player can turn her head as far as the panorama goes, and no further:
# the ends of the gallery, where Elin would be standing, stay out of it. So does the far number,
# which is to be read from the other window.
shot('Still',(1.62,-2.62,1.98),(3.23,1.29,.08),16.6,6,around=(-82,55.5,-34,50))
# Two views centred between the uprights. The live camera pans from
# right to left as the red cap passes each length of glass.
for name,x in [('East',17),('West',9)]:
    shot(name,(x,-2.76,1.96),(x,1.29,.06),10,7,around=(-74,74,-34,50))
shot('Near',(5.09,-2.62,1.926),(1.244,1.3,.519),31,around=(-44,68,-32,42))
shot('Middle',(12.82,-2.617,1.92),(18.98,2.5,.967),26,around=(-56,40,-32,42))
shot('Far',(21.58,-2.712,1.945),(24.561,1,.758),32,around=(-68,48,-32,42))
shot('Coffee',(4.44,-3.041,1.962),(4.611,-5.628,1.731),41,1.88,1.447)
shot('Desk',(8.47,-2.611,1.922),(8.44,-5.56,1.687),35,2.8,2.136)
shot('Exit',(3.29,-4.03,1.963),(2.18,-6.745,1.911),46,2.42,1.49)
shot('Pocket',(-.15,-3.526,1.46),(-.15,-3.4,1.11),61,7)
# The press photo is shot through these exact doors, before the notice comes down.
# Keep the horizontal angle. A 3:2 still shows more above and below than the game.
sc.render.resolution_y=sc.render.resolution_x*2//3
paper=mat('Paper',(.915,.93,.924),.86,grain=306,amount=.081)
ink=mat('Marker',(.024,.024,.037),.81)
cx,cz=3.365,1.906
sheet=box((cx,-7.201,cz),(.376,.001,.505),paper)
sheet.rotation_euler.y=-.027
for title,z,h,slant in [('STÄNGT',.145,.101,-.04),('resten av',.007,.093,-.012),('dagen',-.122,.102,-.052)]:
    o=word(title,(cx+.025*z,-7.202,cz+z),h,ink,font='Bradley Hand Bold')
    o.rotation_euler.y=slant
for x,angle in [(3.227,.12),(3.503,-.21)]:
    box((x,-7.204,2.173),(.043,.001,.083),glass).rotation_euler.y=angle
    for _ in range(57):
        box((x+R(-.017,.017),-7.205,2.173+R(-.037,.037)),(R(.001,.005),.0004,R(.001,.004)),cream)
shot('Entrance',*door,ev=-.21)
(out/'Views.json').write_text(json.dumps(views,indent=2)+'\n')
