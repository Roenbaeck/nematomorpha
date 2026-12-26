"""Small lakeside kitchen. Render the locked-off reverse in Cycles.
All distances in metres. The live performance uses the same camera in Metal.
"""
import bpy as b, math, mathutils, random, os
from math import pi,cos,sin
from mathutils import Vector
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
root=Path(__file__).resolve().parents[2]
sc=b.context.scene
morning=os.getenv('SATURDAY')=='1'
out=root/'Sources/Kitchen/Stage'/('Splash' if morning else '')
work=root/'work'/('splash' if morning else '')
for folder in (out,work):folder.mkdir(parents=True,exist_ok=True)
random.seed(123)
def mat(name,c,r=.48,m=0,glow=0,grain=0):
    a=b.data.materials.new(name); a.use_nodes=True
    n=a.node_tree.nodes; l=a.node_tree.links; p=n.get("Principled BSDF")
    p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
    if glow:
        p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=glow
    if grain:
        tex=n.new("ShaderNodeTexNoise");tex.inputs['Scale'].default_value=7;tex.inputs['Detail'].default_value=4
        vec=n.new("ShaderNodeVectorMath");vec.operation='MULTIPLY';vec.inputs[1].default_value=(.85,17,14)
        l.new(n.new("ShaderNodeTexCoord").outputs['Object'],vec.inputs[0]);l.new(vec.outputs[0],tex.inputs[0])
        ramp=n.new("ShaderNodeValToRGB")
        for el,v in zip(ramp.color_ramp.elements,[.24,1.4]):el.color=(*[x*v for x in c],1)
        l.new(tex.outputs[0],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Base Color'])
        bump=n.new("ShaderNodeBump");bump.inputs['Strength'].default_value=.28;bump.inputs['Distance'].default_value=.002
        l.new(tex.outputs[0],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    return a
def obj(name,material,bevel=0):
    o=b.context.object;o.name=name;o.data.materials.append(material)
    if bevel:
        v=o.modifiers.new('Worn edges','BEVEL');v.width=bevel;v.segments=3
        o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o
def box(t,p,d,m,k=.003):
    b.ops.mesh.primitive_cube_add(size=1,location=p);o=b.context.object
    for v in o.data.vertices:
        for i in range(3):v.co[i]*=d[i]
    return obj(t,m,k)
def cylinder(t,p,r,h,m,k=.002):
    b.ops.mesh.primitive_cylinder_add(vertices=40,radius=r,depth=h,location=p)
    return obj(t,m,k)
def ell(t,p,size,m):
    b.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,location=p)
    o=obj(t,m);o.scale=size
    for f in o.data.polygons:f.use_smooth=True
    return o
def pipe(t,pts,r,m):
    cu=b.data.curves.new(t,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=4
    s=cu.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for p,v in zip(s.bezier_points,pts):p.co=v;p.handle_left_type=p.handle_right_type='AUTO'
    cu.materials.append(m);o=b.data.objects.new(t,cu);sc.collection.objects.link(o);return o
def lamp(name,p,target,color,power,size,depth=None):
    a=b.data.lights.new(name,'AREA');a.energy=power;a.color=color;a.shape='DISK';a.size=size
    if depth:a.shape='RECTANGLE';a.size_y=depth
    o=b.data.objects.new(name,a);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
wood=mat('Oiled oak',(.36,.158,.062),grain=1); pine=mat('Pine',(.52,.3,.11),grain=1)
clay=mat('Earthenware',(.35,.085,.035),.33); iron=mat('Black enamel',(.016,.022,.021),.24,.35)
sage=mat('Painted pine',(.083,.166,.134)); ivory=mat('Ivory enamel',(.72,.67,.5),.3)
wall=mat('Limewash',(.46,.45,.32));bronze=mat('Aged brass',(.45,.235,.079),.29,.83)
steel=mat('Steel',(.5,.53,.52),.175,.93); leaf=mat('Basil',(.026,.123,.036)); jar=mat('Brown glass',(.102,.039,.008),.12,.4)
tiles=[mat('Tile',(.37+j*.013,.405+j*.014,.345+j*.013),.18) for j in range(5)]
dark=mat('Joint',(.10,.105,.093));sky=mat('Daylight',(.53,.73,.83),glow=3.15) if morning else mat('Evening',(.055,.185,.32),glow=1.6)
glow=mat('Bulb', (1,.44,.12),glow=.03 if morning else 8)
box('Rear wall',(0,1.855,1.5),(5,.1,3),wall)
box('Dado',(0,1.784,1.5),(4,.035,.87),dark)
for j in range(6):
    for i in range(-10,12):
        box('Glazed tile',(i*.135,1.752,1.17+j*.135),(.132,.026,.132),random.choice(tiles),.004)
box('Counter',(0,1.49,1.112),(3.8,.65,.055),wood,.008)
for i in range(-4,5):
    x=i*.37+.04
    for z,h,y in [( .72,.712,1.174),(2.105,.77,1.446)]:
        box('Cupboard',(x,y+.18,z),(.369,.302,h),sage)
        box('Door',(x,y,z),(.364,.039,h-.006),sage,.005)
        box('Panel',(x,y-.025,z),(.294,.019,h-.084),sage,.006)
        ell('Latch',(x+(-1 if i%2 else 1)*.139,y-.045,z+(.254 if z<1 else -.29)),(.017,.02,.017),bronze)
box('Valance',(.13,1.42,1.698),(3,.054,.052),wood)
box('Warm strip',(.1,1.55,1.695),(2.2,.03,.01),glow)
if not morning:lamp('Counter light',(.18,1.54,1.678),(.18,1.56,1.1),(1,.49,.204),12.5,2,.07)
# The deep blue pane and sash cut through the left of the frame.
box('Pane',(-.919,1.23,1.71),(.88,.02,1.13),sky)
for x in [-1.34,-1.126,-.919,-.71,-.489]:
    box('Muntin',(x,1.202,1.694),(.04 if x>-.52 else .018,.052,1.09),sage)
for z in [1.18,1.52,1.96,2.2]:
    box('Rail',(-.923,1.199,z),(.865,.05,.024),sage)
box('Sill',(-.94,1.152,1.157),(.974,.21,.045),wood)
for i in range(16):
    x=random.uniform(-1.3,-.54)
    ell('Reflection',(x,1.213,random.uniform(1.3,1.46)),(.006,.007,.006),glow if i%4==0 else iron)
# A copper tap, dishes and a pot of herbs.
pipe('Neck',[(-.354,1.44,1.139),(-.354,1.44,1.41),(-.31,1.39,1.481),(-.225,1.343,1.453),(-.221,1.343,1.40)],.012,bronze)
cylinder('Base',(-.354,1.44,1.17),.025,.07,bronze)
pipe('Handle',[(-.354,1.44,1.183),(-.413,1.44,1.183),(-.431,1.44,1.239)],.009,bronze)
for i in range(6):
    cylinder('Plate',(-.135,1.51,1.144+i*.014),.125,.012,ivory,.005)
for i,x in enumerate([.294,.405,.498,.585]):
    h=[.22,.16,.185,.135][i]
    cylinder('Canister',(x,1.564,1.14+h/2),.052,h,jar if i%2 else ivory)
    cylinder('Label',(x,1.564,1.14+h*.46),.053,h*.32,pine)
    cylinder('Lid',(x,1.564,1.148+h),.054,.02,iron)
for i,x in enumerate([.683,.806]):
    box('Board',(x,1.596,1.335),(.17,.032,.37-i*.07),pine if i else wood,.015).rotation_euler=(.26,.2*(i-1),.18)
    box('Handle',(x,1.642,1.527-i*.04),(.044,.033,.1),wood,.015)
for x,y,z in [(-.68,1.112,1.18),(.855,1.28,1.14)]:
    cylinder('Pot',(x,y,z+.064),.075,.122,clay)
    cylinder('Rim',(x,y,z+.122),.084,.03,clay)
    for i in range(22):
        dx=random.uniform(-.135,.135);dy=random.uniform(-.123,.123);h=random.uniform(.19,.42)
        pipe('Stem',[(x,y,z+.116),(x+dx*.5,y+dy*.5,z+h*.8),(x+dx,y+dy,z+h)],.0016,leaf)
        ell('Leaf',(x+dx,y+dy,z+h),(.041,.023,.006),leaf).rotation_euler=(random.uniform(0,2),random.uniform(-1,1),random.uniform(0,6))
x=.55;y=1.282
ell('Kettle',(x,y,1.232),(.117,.116,.104),iron)
cylinder('Lid',(x,y,1.327),.062,.018,steel)
ell('Knob',(x,y,1.35),(.021,.021,.017),wood)
pipe('Bail',[(x-.095,y,1.27),(x-.09,y,1.388),(x,y,1.432),(x+.09,y,1.388),(x+.095,y,1.27)],.011,steel)
pipe('Spout',[(x-.069,y,1.213),(x-.13,y,1.239),(x-.148,y,1.29)],.024,iron)
# Foreground edges of the pine table and the chair back.
box('Table',(0,-.644,1.079),(2.3,.99,.046),wood,.009)
for i in range(7):
    cylinder("Spindle",((i-3)*.06,.175,1.089),.008,.55,wood)
box('Chair',(0,.175,1.332),(.443,.035,.061),wood,.011)
for x,y in [(-.341,-.334),(.32,-.392)]:
    cylinder('Mug',(x,y,1.156),.046,.108,ivory if x<0 else clay,.006)
    cylinder('Coffee',(x,y,1.2105),.041,.001,jar,0)
    pipe('Handle',[(x-.04,y,1.197),(x-.082,y,1.193),(x-.083,y,1.144),(x-.04,y,1.125)],.008,ivory if x<0 else clay)
if morning:
    # Saturday, light bouncing off the white pine table. No bulbs are on.
    lamp('Sky through the sash',(-.97,1.12,1.85),(.12,-.16,1.12),(.75,.89,1),68,1.12)
    lamp('Early sun',(-1.38,.65,1.89),(.53,1.65,1.34),(1,.80,.55),42,.43)
    lamp('Reflected garden',(-.75,-.53,1.82),(.2,1.42,1.45),(.8,.89,1),38,1.68)
    lamp('Pine bounce',(.39,-.52,1.48),(.18,1.48,1.25),(1,.81,.62),10,1.38)
    sc.world=b.data.worlds.new('September');sc.world.color=(.054,.078,.092)
else:
    lamp('Last light',(-1,.806,1.56),(.1,0,1.42),(.27,.56,1),27,1.14)
    lamp('Pendant',(.58,-.52,2.055),(.0,0,1.2),(1,.675,.393),19,.64)
    lamp('Window fill',(-.9,-.35,1.97),(0,1.33,1.41),(.42,.64,1),7,.84)
    sc.world=b.data.worlds.new('After sunset');sc.world.color=(.013,.018,.036)
b.ops.object.camera_add(location=(-.055,-1.20,1.521));cam=sc.camera=b.context.object
cam.rotation_euler=(Vector((-.055,-.13,1.411))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=37;cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL';cam.data.dof.use_dof=True
cam.data.dof.focus_distance=1.07;cam.data.dof.aperture_fstop=2.3;cam.data.dof.aperture_blades=8
sc.render.engine="CYCLES";sc.cycles.samples=int(os.getenv("SAMPLES",32));sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.render.resolution_x=2400;sc.render.resolution_y=1440;sc.render.resolution_percentage=int(os.getenv("SCALE",100))
sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
sc.render.filepath=str(out/'kitchen.jpg')
sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96
b.ops.wm.save_as_mainfile(filepath=str(work/'Kitchen.blend'))
b.ops.render.render(write_still=True)
