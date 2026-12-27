"""What the live water needs from the set in hall.py, for every camera that sees the pool.
Render the views in hall.py first: a mask is as large as the panorama it belongs to.

<View>Water.png   red: how much of the pixel is open water. green: how much is something that stands
                  between the camera and lane one, such as a ladder, the edge of the pool or a frame.
<View>Mirror.jpg  the hall as the water sees it: rendered from the camera's mirror image below the
                  surface, with everything under water cut away. Longitude -90 to 90 degrees about +Y,
                  latitude 0 to 70. Scene light, log2 from -10 to +6.
Tone.png          the film response of the backgrounds as a cube of 32, in the same log2 range.
                  Red runs along each tile, green down, blue from tile to tile.

    blender -b --factory-startup --python-exit-code 1 --python Tools/Pool/water.py [-- Near Far ...]
"""
import bpy as b
import numpy as np
import os, runpy, sys, tempfile
from math import pi
from pathlib import Path
from mathutils import Vector

args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
only = [a for a in args if a[0].isupper()]
os.environ['SHOTS'] = '-'  # Build the set and its cameras. Render nothing.
hall = runpy.run_path(str(Path(__file__).with_name('hall.py')))
sc, cam, views = hall['sc'], hall['cam'], hall['views']
stage = hall['stage']/'Pool'
POOL = [v for v in ('Still', 'East', 'West', 'Near', 'Middle', 'Far') if not only or v in only]
WIDE = {'Still', 'East', 'West'}
LOW, HIGH = -10., 6.
SKY = 5.5  # How many times brighter the sky is than its photograph.
sc.render.image_settings.media_type = 'IMAGE'


def aim(name):
    view = views[name]
    cam.location = view['eye']
    cam.rotation_euler = (Vector(view['at'])-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'PANO'
    lens = cam.data if hasattr(cam.data, 'panorama_type') else cam.data.cycles
    lens.panorama_type = 'EQUIRECTANGULAR'
    (lens.longitude_min, lens.longitude_max, lens.latitude_min, lens.latitude_max) = view['around']
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = {'Still': 6}.get(name, 7 if name in WIDE else 5.6)
    cam.data.dof.focus_distance = (Vector(view['at'])-cam.location).length
    w, h = b.data.images.load(str(stage/(name+'.jpg'))).size
    left, right, low, high = view['around']
    if abs(w/h-(right-left)/(high-low)) > .003:
        raise SystemExit(name+'.jpg does not reach as far as hall.py says. Render it again first.')
    sc.render.resolution_x, sc.render.resolution_y = w, h


def picture(folder, name):
    sc.render.filepath = str(Path(folder)/name)
    b.ops.render.render(write_still=True)
    image = b.data.images.load(sc.render.filepath+'.exr')
    w, h = image.size
    a = np.empty(w*h*4, np.float32)
    image.pixels.foreach_get(a)
    b.data.images.remove(image)
    return a.reshape(h, w, 4)[::-1, :, :3]


def write(pixels, path, kind, quality=93):
    h, w, _ = pixels.shape
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = np.clip(pixels, 0, 1)
    image = b.data.images.new(path.stem, w, h, alpha=False, float_buffer=False)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(a[::-1].ravel())
    image.filepath_raw = str(path)
    image.file_format = kind
    image.save(quality=quality)
    b.data.images.remove(image)
    print('wrote', path.name, path.stat().st_size//1024, 'KB', flush=True)


def exr():
    s = sc.render.image_settings
    s.file_format = 'OPEN_EXR'
    s.color_mode = 'RGB'
    s.color_depth = '16'


def far(o):
    """The far edge of an object, across the pool."""
    return max((o.matrix_world@Vector(c)).y for c in o.bound_box)


def mirrors(folder):
    """Every material turns transparent below the surface, so the mirrored camera looks straight up out of it.
    The deck is also clear from beneath, and the gallery side is gone: a wave that leans a reflection
    past the edge of the pool then finds the hall, not the underside of a slab."""
    for o in sc.objects:
        if o.type in ('MESH', 'CURVE', 'FONT') and far(o) < .05:
            o.hide_render = True
    for m in b.data.materials:
        nodes, link = m.node_tree.nodes, m.node_tree.links.new
        end = nodes.get('Material Output')
        shader = end.inputs[0].links[0].from_socket
        height = nodes.new('ShaderNodeSeparateXYZ')
        link(nodes.new('ShaderNodeNewGeometry').outputs['Position'], height.inputs[0])
        above = nodes.new('ShaderNodeMath')
        above.operation = 'GREATER_THAN'
        above.inputs[1].default_value = 0
        link(height.outputs[2], above.inputs[0])
        if m.name in ('Wet deck', 'Ivory', 'Ceramic'):
            face = nodes.new('ShaderNodeMath')
            face.operation = 'SUBTRACT'
            face.use_clamp = True
            link(above.outputs[0], face.inputs[0])
            link(nodes.new('ShaderNodeNewGeometry').outputs['Backfacing'], face.inputs[1])
            above = face
        mix = nodes.new('ShaderNodeMixShader')
        link(above.outputs[0], mix.inputs[0])
        link(nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
        link(shader, mix.inputs[2])
        link(mix.outputs[0], end.inputs[0])
    b.data.objects['Still'].visible_camera = False
    sc.cycles.transparent_max_bounces = 64
    sc.cycles.samples = 48
    sc.render.resolution_x, sc.render.resolution_y = 2560, 1000
    for name in POOL:
        x, y, z = views[name]['eye']
        cam.location = (x, y, -z)
        cam.rotation_euler = (pi/2, 0, 0)
        cam.data.type = 'PANO'
        lens = cam.data if hasattr(cam.data, 'panorama_type') else cam.data.cycles
        lens.panorama_type = 'EQUIRECTANGULAR'
        lens.longitude_min, lens.longitude_max = -pi/2, pi/2
        lens.latitude_min, lens.latitude_max = 0, 70*pi/180
        cam.data.dof.use_dof = False
        light = picture(folder, name+'Mirror')
        light = daylight(light[..., :3], (x, y, z))
        write((np.log2(np.maximum(light, 2.**LOW))-LOW)/(HIGH-LOW), stage/(name+'Mirror.jpg'), 'JPEG')


def daylight(light, eye):
    """The sky in the window panes, as bright as it is beside a lit room. The set shows its photograph
    of the lake as a camera exposed for the hall would, and hides the lamps that stand for the sky.
    Frames, pillars and forest keep their light and draw the pattern of the windows on the water."""
    h, w = light.shape[:2]
    across = ((np.arange(w)+.5)/w-.5)*np.pi
    up = (1-(np.arange(h)+.5)/h)*70*np.pi/180
    away = (12-eye[1])/np.cos(across)
    x = eye[0]+np.tan(across)*(12-eye[1])
    z = -eye[2]+np.tan(up)[:, None]*away
    pane = (x > -2)*(x < 27)*(z > .75)*(z < 5.8)
    r, g, blue = light[..., 0], light[..., 1], light[..., 2]
    sky = np.clip((blue/np.maximum(r, 1e-4)-.92)/.12, 0, 1)*np.clip((g-.16)/.14, 0, 1)
    for rope in (2, 4, 6, 8):
        # White floats look like cloud. Leave out the line they lie along.
        away = (rope-eye[1])/np.cos(across)
        sky[abs(np.tan(up)[:, None]*away-eye[2]) < .10] = 0
    return light*(1+(SKY-1)*(pane*sky)[..., None])*np.where((pane*sky)[..., None] > .5, (1.10, 1., .90), 1.)


def masks(folder):
    def flat(name, colour):
        m = b.data.materials.new(name)
        m.use_nodes = True
        n = m.node_tree.nodes
        n.clear()
        light = n.new('ShaderNodeEmission')
        light.inputs[0].default_value = (*colour, 1)
        m.node_tree.links.new(light.outputs[0], n.new('ShaderNodeOutputMaterial').inputs[0])
        return m
    water, front, rest = flat('water', (1, 0, 0)), flat('front', (0, 1, 0)), flat('rest', (0, 0, 0))
    glass = b.data.materials['Old glass']
    for o in list(sc.objects):
        if o.type == 'LIGHT':
            o.hide_render = True
        if o.type not in ('MESH', 'CURVE', 'FONT'):
            continue
        if glass in list(o.data.materials):
            o.hide_render = True
            continue
        o.hide_render = False
        o.visible_camera = True
        chosen = water if o.name == 'Still' else front if far(o) < .5 else rest
        o.data.materials.clear()
        o.data.materials.append(chosen)
        if o.type == 'MESH':
            o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), np.int32))
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
    sc.cycles.use_denoising = False
    sc.cycles.samples = 96
    sc.cycles.max_bounces = 0
    for name in POOL:
        aim(name)
        write(picture(folder, name+'Water'), stage/(name+'Water.png'), 'PNG')


def tone():
    n = 32
    ramp = 2.**(LOW+(HIGH-LOW)*np.arange(n)/(n-1))
    a = np.ones((n, n*n, 4), np.float32)
    a[..., 0], a[..., 1], a[..., 2] = np.tile(ramp, n)[None], ramp[:, None], np.repeat(ramp, n)[None]
    image = b.data.images.new('Tone', n*n, n, float_buffer=True)
    image.colorspace_settings.name = 'Linear Rec.709'
    image.pixels.foreach_set(a[::-1].ravel())
    s = sc.render.image_settings
    s.file_format, s.color_mode, s.color_depth = 'PNG', 'RGB', '8'
    exposure, sc.view_settings.exposure = sc.view_settings.exposure, 0
    image.save_render(str(stage/'Tone.png'), scene=sc)
    sc.view_settings.exposure = exposure


if not only:
    tone()
with tempfile.TemporaryDirectory(prefix='pool') as folder:
    exr()
    if 'masks' not in args:
        mirrors(folder)
    if 'mirrors' not in args:
        masks(folder)
