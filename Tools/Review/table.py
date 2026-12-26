"""The reverse of Elin's shot. An overhead insert with room to crop for both phones and Macs."""
from pathlib import Path
from math import cos, sin, pi
import random
import bpy
from mathutils import Vector

random.seed(89)

root = Path(__file__).resolve().parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def finish(name, rgb, roughness=.35, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = roughness
    p.inputs['Metallic'].default_value = metal
    return m


def slab(name, pos, size, material, corner, bevel):
    # The long fillets of a phone case have a different radius from the lip.
    x, y, z = (s / 2 for s in size)
    ring = []
    for j in range(4):
        for i in range(13):
            a = (j + i / 12) * pi / 2
            ring.append(((x - corner) * (1 if j in (0, 3) else -1) + corner*cos(a),
                         (y - corner) * (1 if j < 2 else -1) + corner*sin(a)))
    n = len(ring)
    mesh = bpy.data.meshes.new(name)
    faces = [list(reversed(range(n))), list(range(n, 2*n))]
    mesh.from_pydata([(u, v, h) for h in (-z, z) for u, v in ring], [],
                     faces + [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)])
    o = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(o)
    o.location = pos
    mesh.materials.append(material)
    edge = o.modifiers.new('Lip', 'BEVEL')
    edge.segments = 5
    edge.width = bevel
    o.modifiers.new('Normals', 'WEIGHTED_NORMAL')
    return o


def oak():
    m = finish('Oiled oak', (.36, .158, .062), .53)
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    uv = nodes.new('ShaderNodeTexCoord').outputs['Object']
    vector = nodes.new('ShaderNodeVectorMath')
    vector.operation = 'MULTIPLY'
    vector.inputs[1].default_value = (1, 21, 12)
    link(uv, vector.inputs[0])
    noise = nodes.new('ShaderNodeTexNoise')
    for key, value in [('Scale', 12), ('Detail', 7), ('Distortion', .66), ('Roughness', .61)]:
        noise.inputs[key].default_value = value
    link(vector.outputs[0], noise.inputs[0])
    ramp = nodes.new('ShaderNodeValToRGB')
    for stop, c in zip(ramp.color_ramp.elements, [(.038, .009, .004), (.41, .167, .053)]):
        stop.color = (*c, 1)
    ramp.color_ramp.elements[0].position = .26
    ramp.color_ramp.elements[1].position = .77
    link(noise.outputs['Fac'], ramp.inputs[0])
    p = nodes.get('Principled BSDF')
    link(ramp.outputs[0], p.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .00032
    bump.inputs['Strength'].default_value = .42
    link(noise.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs[0], p.inputs['Normal'])
    return m


def cup(x, y, color, sign):
    pottery = finish('Glaze', color, .21)
    # Revolve an actual hollow rim. The coffee sits a short way below it.
    profile = [(0, 0), (.033, 0), (.039, .003), (.042, .01), (.046, .105),
               (.0455, .107), (.044, .108), (.0426, .107), (.042, .105),
               (.039, .014), (.036, .01), (0, .01)]
    n = len(profile)
    mesh = bpy.data.meshes.new('Cup')
    verts = [(r*cos(a*pi/72), r*sin(a*pi/72), z) for a in range(144) for r, z in profile]
    mesh.from_pydata(verts, [], [(i, (i+n)%len(verts), (i+n+1)%len(verts), i+1)
                                 for i in range(len(verts)) if (i+1)%n])
    o = bpy.data.objects.new('Cup', mesh)
    o.location = (x, y, 0)
    sc.collection.objects.link(o)
    mesh.materials.append(pottery)
    for f in mesh.polygons:
        f.use_smooth = True
    bpy.ops.mesh.primitive_torus_add(major_radius=.03, minor_radius=.006,
        location=(x+.067*sign, y+.021*sign, .054), rotation=(pi/2, 0, .30))
    bpy.context.object.data.materials.append(pottery)
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=.042, depth=.005, location=(x,y,.086))
    bpy.context.object.data.materials.append(finish('Coffee', (.025, .008, .002), .095))


    # A wet edge where the coffee meets the glaze and the last few bubbles.
    bpy.ops.mesh.primitive_torus_add(major_radius=.041, minor_radius=.00125,
                                    major_segments=144, location=(x,y,.0882))
    bpy.context.object.data.materials.append(finish('Meniscus', (.059,.023,.011), .095))
    froth = finish('Foam', (.108,.049,.016), .12)
    for i in range(84):
        t = random.gauss(1.7*sign, .36)
        r = random.uniform(.0386,.0404)
        radius = random.uniform(.00012,.00068)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=radius,
            location=(x+r*cos(t), y+r*sin(t), .08848))
        bpy.context.object.data.materials.append(froth)


def lamp(name, pos, tint, watts, width, height):
    l = bpy.data.lights.new(name, 'AREA')
    l.energy, l.color, l.shape, l.size, l.size_y = watts, tint, 'RECTANGLE', width, height
    o = bpy.data.objects.new(name, l)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()


def table(extra=0):
    wood = oak()
    for j in range(-2, 3+extra):
        slab('Table', (j*.04, j*.085+.01, -.014), (.75,.085,.028), wood, .002, .00042)
    cup(.132+.014*extra, .047, (.35,.085,.035), 1)
    cup(-.136, -.06, (.72,.67,.5), -1)


def phone():
    steel = finish('Graphite', (.12,.13,.14), .29, .72)
    rim = finish('Polished edge', (.34,.32,.29), .19, .9)
    glass = finish('Glass', (.002,.003,.004), .12)
    slab('Case', (0,0,.005), (.161,.081,.0096), steel, .013, .0014)
    slab('Bevel', (0,0,.0093), (.160,.080,.0014), rim, .0126, .00055)
    slab('Glass',(0,0,.0101), (.158,.078,.0014), glass, .0116, .00052)
    for x in (-.039, -.023):
        slab('Volume', (x,-.0407,.005), (.013,.0015,.0031), rim, .00062, .00031)
    slab('Power', (-.025,.0407,.005), (.019,.0015,.0031), rim, .00062, .00031)
    slab('Speaker', (-.077,0,.01082), (.001,.012,.00016), steel, .00046, .00005)


if __name__ == '__main__':
    table()
    phone()
    lamp('Window', (-.62,.12,.48), (.29,.54,1), 5, .38, .62)
    lamp('Pendant', (.30,.19,.61), (1,.608,.31), 10, .23, .23)
    lamp('Reflection', (.05,-.38,.29), (1,.75,.49), 1.8, .26, .12)
    sc.world = bpy.data.worlds.new('After sunset')
    sc.world.color = (.01,.014,.026)
    bpy.ops.object.camera_add(location=(0,0,.55))
    cam = sc.camera = bpy.context.object
    cam.data.type, cam.data.ortho_scale = 'ORTHO', .42
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 20
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 2520, 1512
    sc.view_settings.exposure = -1.65
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 96
    sc.render.filepath = str(root / 'Sources/Kitchen/Stage/Review/Table.jpg')
    bpy.ops.render.render(write_still=True)
