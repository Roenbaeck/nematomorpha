"""A studio for whoever is being made: quick pictures in even light, before the game draws them.

    from look import show, mesh, hairs, made
    show(person, made(person), ['face', 'three', 'side', 'back', 'bust', 'whole'], folder/'first', pose=None)

`made` gathers what the steps have saved so far. `pose` is a matrix per joint from person.moment().
"""
from common import *

# Where the camera stands and what it looks at, from the joint of the head,
# and how tall a piece of the world the picture takes in, in metres.
VIEWS = dict(
    face=((0, -1.6, .06), (0, 0, .055), .30), three=((-1.05, -1.2, .10), (0, 0, .045), .32),
    side=((-1.6, -.02, .06), (0, 0, .045), .32), back=((.35, 1.55, .20), (0, 0, .03), .36),
    above=((-.5, -.9, 1.1), (0, 0, .08), .30), eyes=((0, -1.2, .05), (0, 0, .058), .11), mouth=((-.25, -1.2, .0), (0, 0, -.005), .11),
    bust=((-.25, -2.3, .05), (0, 0, -.22), .85), bustside=((-1.9, -1.2, .05), (0, 0, -.22), .85), bustback=((.5, 2.3, .10), (0, 0, -.25), .95),
    whole=((-.5, -3.4, -.25), (0, 0, -.62), 1.85), wholeback=((.9, 3.4, -.1), (0, 0, -.62), 1.85),
    hands=((-.1, -1.6, -.15), (0, -.2, -.47), .50))


def mesh(name, p, w, t, colour, rough=.6, n=None):
    """A piece to be shown. `colour` is linear, one for all or one per point."""
    return dict(name=name, p=p, w=w, t=t, colour=np.broadcast_to(colour, (len(p), 3)), rough=rough)


def hairs(points, start, width, colour):
    """Hair from the joint of the head at rest: all points in a row, and where each hair starts and the last ends."""
    return dict(points=points, start=start, width=width, colour=np.broadcast_to(colour, (len(points), 3)))


def made(person, skin=(.50, .33, .25)):
    """Everything that figure.npz, fine.npz, hair.npz and cloth.npz hold at this moment."""
    out, f = [], person.folder
    if (f/'figure.npz').exists():
        d = np.load(f/'figure.npz')
        for part in ('head', 'arms'):
            tint = d[part+'_tint'] if part+'_tint' in d else skin
            out.append(mesh(part, d[part+'_p'], d[part+'_w'], d[part+'_t'], tint, .5))
        head = np.zeros((1, 27))
        head[0, 4] = 1
        for part, colour in dict(Eyes=(.62, .60, .56), Teeth=(.6, .55, .46), Tongue=(.4, .16, .14)).items():
            if part+'_p' in d:
                p = d[part+'_p']
                out.append(mesh(part, p, np.repeat(head, len(p), 0), d[part+'_t'], d[part+'_tint'] if part+'_tint' in d else colour, .15))
    if (f/'cloth.npz').exists():
        d = np.load(f/'cloth.npz')
        for i, name in enumerate(d['names']):
            out.append(mesh(str(name), d[f'p{i}'], d[f'w{i}'], d[f't{i}'], d[f'tone{i}'], .8))
    for name in ('fine', 'hair'):
        if (f/(name+'.npz')).exists():
            d = np.load(f/(name+'.npz'))
            tone = d['tone'][:, None]
            out.append(hairs(d['points'], d['start'], d['width'], np.array([.035, .031, .028])*(1-tone)+np.array([.60, .585, .56])*tone))
    return out


def show(person, pieces, views, path, pose=None, size=(900, 1100), samples=48, sun=False):
    """Pictures of the pieces from each view, saved as path-view.png. Everything is posed first."""
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    import addon_utils
    addon_utils.enable('cycles')
    gpu = bpy.context.preferences.addons['cycles'].preferences
    gpu.compute_device_type = 'METAL'
    gpu.get_devices()
    for d in gpu.devices:
        d.use = d.type == 'METAL'
    scene.render.engine, scene.cycles.device = 'CYCLES', 'GPU'
    scene.cycles.samples, scene.cycles.use_denoising = samples, True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = 'AgX'
    m = pose if pose is not None else np.tile(np.eye(4), (27, 1, 1))
    c = person.joints['head']
    head = m[4]
    for x in pieces:
        if 'points' in x:
            q = (x['points']+c)@head[:3, :3].T+head[:3, 3]
            h = bpy.data.hair_curves.new('Hair')
            h.add_curves(np.diff(x['start']).tolist())
            h.points.foreach_set('position', q.astype('f').ravel())
            h.points.foreach_set('radius', (np.broadcast_to(x['width'], len(q))*.5).astype('f'))
            a = h.attributes.new('tint', 'FLOAT_COLOR', 'POINT')
            a.data.foreach_set('color', np.column_stack([x['colour'], np.ones(len(q))]).astype('f').ravel())
            s = bpy.data.materials.new('Hair')
            s.use_nodes = True
            nodes = s.node_tree.nodes
            nodes.clear()
            shader, end, tint = nodes.new('ShaderNodeBsdfHairPrincipled'), nodes.new('ShaderNodeOutputMaterial'), nodes.new('ShaderNodeAttribute')
            tint.attribute_name = 'tint'
            shader.inputs['Roughness'].default_value = .32
            s.node_tree.links.new(tint.outputs['Color'], shader.inputs['Color'])
            s.node_tree.links.new(shader.outputs[0], end.inputs['Surface'])
            h.materials.append(s)
            o = bpy.data.objects.new('Hair', h)
        else:
            q = person.skinned(m, x['w'], x['p'])
            g = np.unique(np.round(x['p'], 5), axis=0, return_index=True, return_inverse=True)
            first, f = g[1], g[2].ravel()[x['t']]
            f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
            d = bpy.data.meshes.new(x['name'])
            d.from_pydata(q[first].tolist(), [], f.tolist())
            d.polygons.foreach_set('use_smooth', np.ones(len(d.polygons), bool))
            a = d.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT')
            a.data.foreach_set('color', np.column_stack([x['colour'][first], np.ones(len(first))]).astype('f').ravel())
            s = bpy.data.materials.new(x['name'])
            s.use_nodes = True
            b, tint = s.node_tree.nodes['Principled BSDF'], s.node_tree.nodes.new('ShaderNodeAttribute')
            tint.attribute_name = 'tint'
            s.node_tree.links.new(tint.outputs['Color'], b.inputs['Base Color'])
            b.inputs['Roughness'].default_value = x['rough']
            if x['name'] in ('head', 'arms'):
                b.inputs['Subsurface Weight'].default_value = .35
                b.inputs['Subsurface Radius'].default_value = (.010, .004, .002)
                b.inputs['Subsurface Scale'].default_value = .4
            d.materials.append(s)
            o = bpy.data.objects.new(x['name'], d)
        scene.collection.objects.link(o)
    world = bpy.data.worlds.new('Studio')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.34, .38, .45, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = .8
    at = (person.joints['head']+0)@head[:3, :3].T+head[:3, 3]
    for where, power, wide, colour in (((-1.6, -2.0, 1.2), 75, 1.2, (1, .90, .78)), ((1.9, .9, 1.0), 45, .8, (.80, .88, 1))):
        l = bpy.data.lights.new('Key', 'AREA')
        l.energy, l.size, l.color = power, wide if not sun else .05, colour
        o = bpy.data.objects.new('Key', l)
        o.location = Vector(at+np.array(where))
        o.rotation_euler = (-Vector(where)).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(o)
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.sensor_fit = 'VERTICAL'
    for v in views:
        eye, aim, tall = VIEWS[v] if isinstance(v, str) else v[1:]
        eye, aim = np.array(eye, float), np.array(aim, float)
        cam.location = Vector(at+eye)
        cam.rotation_euler = Vector(aim-eye).to_track_quat('-Z', 'Y').to_euler()
        cam.data.angle = 2*math.atan(tall/2/np.linalg.norm(aim-eye))
        scene.render.filepath = f'{path}-{v if isinstance(v, str) else v[0]}.png'
        bpy.ops.render.render(write_still=True)
        print('PICTURE', scene.render.filepath)
