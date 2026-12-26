"""Elin offers her phone over the wooden ledge along the gallery glass."""
import json
from math import cos, sin, pi
import os
from pathlib import Path
import random
import sys
import bpy
from mathutils import Euler, Vector

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/Splash'))
from insert import cuff, grain, hand, source
from table import sc, finish, oak, phone, slab

width = int(os.getenv('WIDTH', 0))
out = root/('work/pool' if width else 'Sources/Kitchen/Stage/Pool')
out.mkdir(parents=True, exist_ok=True)
model = source()
body = set(sc.objects)
phone()
device = set(sc.objects)-body
palm, grip = hand('Elin', model, (.92, .48, .345))
grip.value = 1
cuff('Hoodie', (.037,.081,.070)).parent = palm
palm.location = (-.045,.100,-.030)
palm.rotation_euler = (.02,.07,pi+.078)

# Look straight at the display. Keep the receiver's fingers clear of the type.
angle = .054
tilt = .32
frame = .264
case = bpy.data.objects.new('In her hand', None)
sc.collection.objects.link(case)
case.location = (0,0,.097)
case.rotation_euler = Euler((tilt,0,angle))
for ob in [*device,palm]:
    ob.parent = case

slab('Ledge', (0,.021,-.014), (.95,.232,.028), oak(), .005,.002)
teal = finish('Gallery paint', (.018,.131,.148),.32,.37)
slab('Trim',(0,.126,.016),(.95,.024,.032),teal,.004,.001)
slab('Tiles',(0,-.17,-.37),(1.4,1.3,.014),finish('Quarry',(.154,.127,.084)),.001,.0003)

# The disposable cup by the machine. Shadows and reflected light stay on the glass.
paper = finish('Paper',(.76,.67,.5),.64)
grain(paper,1300,.00009)
cx,cy = .121,.044
bpy.ops.mesh.primitive_cone_add(vertices=128,radius1=.028,radius2=.039,depth=.104,
    end_fill_type='NOTHING',location=(cx,cy,.052))
cup=bpy.context.object
cup.data.materials.append(paper)
cup.modifiers.new('Rim','SOLIDIFY').thickness=.0006
for z,r,d,material in [(.104,.039,.0018,paper),(.087,.037,.0008,finish('Brew',(.06,.018,.004),.16))]:
    bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=d,major_segments=144,location=(cx,cy,z))
    bpy.context.object.data.materials.append(material)
bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=.037,depth=.004,location=(cx,cy,.085))
bpy.context.object.data.materials.append(finish('Coffee',(.023,.007,.002),.13))
rng=random.Random(841)
bubbles=finish('Bubbles',(.18,.075,.025),.24)
for i in range(90):
    a=rng.uniform(2.2,4.82)
    r=rng.uniform(.033,.036)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=rng.uniform(.00018,.00081),
        location=(cx+r*cos(a),cy+r*sin(a),.0869))
    bpy.context.object.data.materials.append(bubbles)

focus = case.location+Euler((tilt,0,0)).to_matrix()@Vector((0,0,.0108))
focus.z += .001
def light(pos,tint,power,w,h):
    data=bpy.data.lights.new('Softbox','AREA')
    data.energy=power
    data.color=tint
    data.shape='RECTANGLE'
    data.size=w
    data.size_y=h
    obj=bpy.data.objects.new('Softbox',data)
    sc.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(focus-obj.location).to_track_quat('-Z','Y').to_euler()

light((-.46,.14,.48),(.63,.91,1.),8,.44,.49)
light((.31,-.34,.4),(1,.854,.739),3.2,.27,.54)
light((.15,.42,.28),(.43,.88,.96),1.85,.26,.23)
light((.24,.22,.46),(.8,.96,1.),.26,.11,.08)
sc.world = bpy.data.worlds.new('Morning')
sc.world.color = (.09,.115,.134)
distance=.43
eye=focus+Vector((0,-sin(tilt),cos(tilt)))*distance
bpy.ops.object.camera_add(location=eye)
cam=sc.camera=bpy.context.object
cam.rotation_euler=(tilt,0,0)
cam.data.lens=36*distance/frame
cam.data.dof.use_dof=True
cam.data.dof.aperture_fstop=6
cam.data.dof.focus_distance=distance
cam.data.dof.aperture_blades=8
sc.render.engine='CYCLES'
sc.cycles.samples=int(os.getenv('SAMPLES',28))
sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.render.resolution_x=width or 2280
sc.render.resolution_y=sc.render.resolution_x//2
sc.render.resolution_percentage=100
sc.view_settings.exposure=-1.52
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - High Contrast'
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=96
sc.render.filepath=str(out/'Radio.jpg')
bpy.ops.render.render(write_still=True)
(out/'Radio.json').write_text(json.dumps(dict(eye=list(eye),at=list(focus),lens=cam.data.lens,
    number=[0,0],blocks=[],display=[.149/frame,.068/frame,-angle]))+'\n')
