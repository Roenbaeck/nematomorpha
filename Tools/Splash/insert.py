"""The reach across the same oak table, viewed from the player's chair.

Blender Cycles. Elin's hand comes from her CC0 body, with four little chains
of knuckles and a separate thumb grip. Both hands follow the case only while
they have hold of it. See README.md for rendering the insert.
"""
import json
import os
import sys
from math import cos, sin, pi
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix, Euler

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'Review'))
from table import sc, root, table, phone, lamp, finish

out = root/'work/splash/insert'
stage = root/'Sources/Kitchen/Stage'
out.mkdir(parents=True, exist_ok=True)
joints = json.loads((root/'work/opening/Rig.json').read_text())['joints']


def ease(a, b, t):
    k = np.clip((t-a)/(b-a),0,1)
    return k*k*(3-2*k)


def mesh(name, points, faces, material, uv=None, smooth=True):
    geo = bpy.data.meshes.new(name)
    geo.from_pydata(points.tolist(), [], faces)
    obj = bpy.data.objects.new(name, geo)
    sc.collection.objects.link(obj)
    geo.materials.append(material)
    if uv is not None:
        layer = geo.uv_layers.new(name='Surface')
        order = np.empty(len(geo.loops),dtype=int)
        geo.loops.foreach_get('vertex_index',order)
        layer.data.foreach_set('uv',np.asarray(uv[order],np.float32).ravel())
    if smooth:
        for f in geo.polygons:
            f.use_smooth = True
        sub = obj.modifiers.new('Smooth','SUBSURF')
        sub.render_levels = 2
    return obj


def empty(name):
    obj = bpy.data.objects.new(name,None)
    sc.collection.objects.link(obj)
    return obj


def pigment(mat, path, factor):
    tree = mat.node_tree
    body = tree.nodes.get('Principled BSDF')
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(path),check_existing=True)
    tint = tree.nodes.new('ShaderNodeVectorMath')
    tint.operation = 'MULTIPLY'
    tint.inputs[1].default_value = factor
    tree.links.new(tex.outputs['Color'],tint.inputs[0])
    tree.links.new(tint.outputs[0],body.inputs['Base Color'])
    return body, tint.outputs[0]


def grain(mat, frequency, depth):
    tree = mat.node_tree
    n = tree.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = frequency
    n.inputs['Detail'].default_value = 3.1
    tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['Object'],n.inputs[0])
    b = tree.nodes.new('ShaderNodeBump')
    b.inputs['Distance'].default_value = depth
    b.inputs['Strength'].default_value = .43
    tree.links.new(n.outputs['Fac'],b.inputs['Height'])
    tree.links.new(b.outputs[0],tree.nodes.get('Principled BSDF').inputs['Normal'])


def source():
    bpy.ops.import_scene.gltf(filepath=str(root/'work/base_body.glb'))
    obj = bpy.data.objects['Body']
    keys = obj.data.shape_keys.key_blocks
    def coords(shape):
        arr = np.empty(3*len(shape.data),'f')
        shape.data.foreach_get('co',arr)
        return arr.reshape(-1,3).astype(float)
    base = coords(keys[0])
    p = base.copy()
    for name,w in {'gender_female':1.,'muscle_min':.34,'corr_gender_female__muscle_min':.34,
                   'weight_min':.27,'corr_gender_female__weight_min':.27}.items():
        p += w*(coords(keys[name])-base)
    o, d, n = [np.array(joints[s+'_r']) for s in ('hand','ahead','palm')]
    local = (p-o)@np.stack([np.cross(d,n),d,n],1)
    selected = (np.linalg.norm(local,axis=1)<.25)&(local[:,1]>-.18)
    ref = np.flatnonzero(selected)
    where = np.cumsum(selected)-1
    tri = np.array([t.vertices[:] for t in obj.data.loop_triangles],dtype=int)
    faces = where[tri[selected[tri].all(1)]]
    uv = np.zeros((len(p),2))
    for loop, pt in zip(obj.data.loops,obj.data.uv_layers.active.data):
        uv[loop.vertex_index] = pt.uv
    groups = [g.name for g in obj.vertex_groups]
    weights = np.zeros((len(ref),len(groups)))
    for i, orig in enumerate(ref):
        for g in obj.data.vertices[orig].groups:
            weights[i,g.group] = g.weight
    for ob in list(sc.objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    return local[ref], faces.tolist(), uv[ref], dict(zip(groups,weights.T))


def hand(name, model, tone):
    p, faces, uv, weights = model
    def between(a,b):
        w = weights[a]*weights[b]
        return w@p/w.sum()
    def pose(holding):
        q = p.copy()
        for f, angles in [('index',(.09,.23,.17)), ('middle',(.11,.28,.18)),
                          ('ring',(.14,.28,.21)), ('pinky',(.17,.33,.23))]:
            last = 'hand_r'
            rotation = np.eye(3)
            offset = np.zeros(3)
            for i,angle in enumerate(angles):
                current = f'{f}_0{i+1}_r'
                center = between(last,current)
                a = angle*(1 if holding else 1.15)
                move = np.asarray(Euler((a,0,0)).to_matrix())
                offset += rotation@(center-move@center)
                rotation = rotation@move
                w = weights[current]
                q += w[:,None]*(p@rotation.T+offset-p)
                last = current
        # The thumb swings out to clear the rim, then folds over the near corner.
        pivot = between('hand_r','thumb_01_r')
        angle = -.83 if holding else -.26
        turn = np.asarray(Euler((.12, angle, .055 if holding else -.06)).to_matrix())
        w = sum(weights[f'thumb_0{i}_r'] for i in [1,2,3])
        q += w[:,None]*((p-pivot)@(turn-np.eye(3)).T)
        return q

    mat = finish(name, (.48,.23,.12),.51)
    body, _ = pigment(mat,stage/'skin_albedo.jpg',tone)
    body.inputs['Subsurface Weight'].default_value = .22
    body.inputs['Subsurface Scale'].default_value = .0045
    grain(mat,1580,.00016)
    rest, held = pose(False),pose(True)
    # Centre the forearm inside the cuff as the wrist turns to support the case.
    for q in (rest, held):
        s = ease(-.005, -.062, q[:,1])
        q[:,0] -= s * (.006-.16*q[:,1])
        q[:,2] = q[:,2]*(1-.47*s)
    ob = mesh(name,rest,faces,mat,uv)
    ob.shape_key_add(name='Rest')
    grip = ob.shape_key_add(name='Grip')
    grip.data.foreach_set('co',np.asarray(held,'f').ravel())
    return ob,grip


def cuff(name, color):
    mat = finish(name,color,.76)
    mat.node_tree.nodes.get('Principled BSDF').inputs['Sheen Weight'].default_value = .18
    grain(mat,580,.001)
    ring = [(.012,.029),(.014,.033),(.013,.034),(.010,.035),(-.012,.037),
            (-.033,.036),(-.037,.037),(-.039,.044),(-.044,.049),(-.065,.044),
            (-.072,.048),(-.097,.052),(-.119,.047),(-.132,.055),(-.155,.054),(-.255,.056)]
    pts, faces, n = [], [], 152
    for row,(y,r) in enumerate(ring):
        for j in range(n):
            t = j*2*pi/n
            w = r + .0013*sin(t*4+10*y) + (.00072*sin(t*38) if row<7 else .002*sin(t*7+42*y))
            pts.append((.009-.085*y+w*cos(t), y+.003*sin(2*t+y*38), .002-.06*y+w*.79*sin(t)))
            if row:
                a=(row-1)*n+j
                b=(row-1)*n+(j+1)%n
                faces.append((a,a+n,b+n,b))
    return mesh(name,np.asarray(pts),faces,mat)


def mobile():
    group = empty('Recording')
    existing = set(sc.objects)
    phone()
    mat = finish('Display',(.7,.7,.7),.28)
    bsdf, pic = pigment(mat,out/'start.png',(.93,.95,.98))
    mat.node_tree.links.new(pic,bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.65
    tex = mat.node_tree.nodes.get('Principled BSDF')
    tex.inputs['Specular IOR Level'].default_value = .12
    w, h = .064, .036
    mesh('Elin’s jump',np.array([[-w,-h,.01096],[w,-h,.01096],[w,h,.01096],[-w,h,.01096]]),
         [[0,1,2,3]],mat,np.array([[1,1],[0,1],[0,0],[1,0]]),False)
    for obj in set(sc.objects)-existing:
        obj.parent = group
    return group


def prepare():
    model = source()
    table(extra=1)
    # The long side of the table is against the window. Her hoodie is out of focus beyond it.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,location=(.0,.419,.158))
    torso = bpy.context.object
    torso.scale = (.47,.153,.46)
    torso.data.materials.append(finish('Pine green',(.033,.073,.064),.75))
    ours, letGo = hand('You',model,(.68,.36,.25))
    hers, take = hand('Elin',model,(.81,.48,.37))
    cuff('Pullover',(.058,.048,.052)).parent = ours
    cuff('Hoodie',(.037,.081,.070)).parent = hers
    ours.scale = (1.085,)*3
    film = mobile()
    lamp('Window',(-.47,.10,.46),(.78,.89,1),10,.49,.42)
    lamp('Wall',(.25,-.45,.42),(1.,.79,.65),2.95,.67,.67)
    lamp('Reflection',(.22,.38,.55),(1.,.88,.75),2.6,.38,.4)
    sc.world = bpy.data.worlds.new('Saturday')
    sc.world.color = (.09,.1,.11)
    bpy.ops.object.camera_add(location=(0,-.34,.62))
    cam = sc.camera = bpy.context.object
    cam.data.lens = 53
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 5.2
    cam.data.dof.aperture_blades = 8

    def pose(t):
        offer = ease(-.23,.85,t)
        reach = 1-ease(.10,1.14,t)
        leave = ease(1.22,2.13,t)
        pull = ease(1.29,2.78,t)
        grab = ease(.91,1.25,t)
        loose = ease(1.09,1.42,t)
        film.location = (.027*(1-offer)-.023*pull,
                         -.082*(1-offer)+.167*pull-.008,
                         .113+.017*offer+.043*pull+.003*sin(5*t))
        film.rotation_euler = (.11*(1-offer)-.60*pull,-.13+.14*offer-.15*pull,
                               -.19+.064*sin(4*t)+.18*pull)
        m = Matrix.Translation(film.location)@film.rotation_euler.to_matrix().to_4x4()
        for obj, loc, turn in (
            (ours,(.047+.056*leave,-.104-.41*leave,-.033-.067*leave),(.012,.06,.12+.17*leave)),
            (hers,(-.045-.052*reach,.100+.267*reach,-.030-.046*reach),(.02,.07,pi+.078-.15*reach))):
            placed = m @ Matrix.Translation(loc) @ Euler(turn).to_matrix().to_4x4()
            obj.location = placed.to_translation()
            obj.rotation_euler = placed.to_euler()
        letGo.value = 1-loose
        take.value = grab
        focus = Vector((-.014*pull,-.066*(1-offer)+.090*pull,.126+.033*pull))
        cam.location = (.008+.008*cos(3*t), -.345+.078*offer+.068*pull,.62+.018*pull)
        cam.rotation_euler = (focus-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.dof.focus_distance = (cam.location-film.location).length-.008
    return pose


if __name__ == '__main__':
    pose = prepare()
    sc.render.engine = 'CYCLES'
    sc.render.use_persistent_data = True
    sc.cycles.samples = int(os.getenv('SAMPLES',12))
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.render.resolution_percentage = int(os.getenv('SCALE',100))
    sc.view_settings.exposure = -1.43
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.compression = 12
    if os.getenv('METAL'):
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL'
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == 'METAL'
        sc.cycles.device = 'GPU'

    frames = [int(i) for i in os.environ['FRAMES'].split(',')] if os.getenv('FRAMES') else list(range(78))
    for frame in frames:
        pose(frame/30)
        sc.render.filepath = str(out/f'take{frame:03}.png')
        bpy.ops.render.render(write_still=True)
