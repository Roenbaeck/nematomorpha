"""Contact sheets of the people at the boathouses, with the doors, the trailer and the ground in plain shapes.

    blender -b --factory-startup -P Tools/Boathouses/look.py -- out.png elin.heave nils.out --times 0,1,2

The names are acts, played on one clock. nils.out begins 1.2 s into it, as in the scene.

    --times 0,1.5,3  or --count 8      --view front,side,back,left,top
    --from x,y,z[,x,y,z]               a camera of your own, and what it looks at
    --zoom 1.5   --size 400x460   --columns 4   --follow elin.heave
    --stand nils                       somebody in the pose of the rig, from all sides, without an act
    --walls                            the walls of the shed too; --bare without doors and trailer
    --at first|last                    where the trailer stands (last for nils.rest, elin.join and what follows)
"""
from pathlib import Path
import json, math, subprocess, sys, tempfile
sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent/'Cast')]
import bpy
import numpy as np
from mathutils import Vector
import acts, acting, ground
from acting import Actor, B, RATE, way, yaw, mul
from acts import OUT, placed

SHEDS = {'goggles', 'lens', 'top', 'shorts'}
PLAIN = {16: (.62, .36, .25), 17: (.4, .4, .42), 18: (.16, .11, .07), 19: (.6, .6, .58)}


def material(name, c, alpha=1., painted=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*c, alpha)
    m.roughness = .7
    return m


def solid(name, v, f, c, alpha=1.):
    m = bpy.data.meshes.new(name)
    m.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist())
    a = m.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.tile([*c, alpha], (len(v), 1)).astype('f4').ravel())
    m.materials.append(material(name, c, alpha))
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    return o


def box(name, a, b, c):
    a, b = np.array(a, float), np.array(b, float)
    v = [np.where([x, y, z], b, a) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    return solid(name, v, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], c)


def put(o, at, turn):
    o.location = at
    o.rotation_euler = (0, 0, turn)


def join(objects):
    with bpy.context.temp_override(active_object=objects[0], selected_editable_objects=objects):
        bpy.ops.object.join()
    return objects[0]


class Set:
    """The ground near the people, both leaves and the trailer."""
    def __init__(self, middle, reach, walls, where):
        x, y = np.arange(middle[0]-reach, middle[0]+reach, .07), np.arange(middle[1]-reach, middle[1]+reach, .07)
        X, Y = np.meshgrid(x, y)
        v = np.stack([X, Y, ground.height(X, Y)], -1).reshape(-1, 3)
        n, i = len(x), np.arange(len(v)).reshape(len(y), len(x))
        solid('ground', v, np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), (.30, .29, .22))
        red, blue, iron, wood = (.36, .06, .045), (.10, .22, .36), (.05, .05, .05), (.33, .24, .15)
        self.leaves = {}
        for side, s in (('west', 1), ('east', -1)):
            a = lambda x0, x1: sorted((s*x0, s*x1))
            (x0, x1), (h0, h1) = a(0, 1.39), a(1.21, 1.23)
            self.leaves[side] = join([box(side, (x0, 0, 0), (x1, .024, 2.32), red), box(side+'b', (x0, .026, 0), (x1, .05, 2.32), blue)] +
                                     [box(side+'h%d' % k, (h0, y0, .935), (h1, y1, 1.105), iron) for k, (y0, y1) in enumerate(((-.058, -.042), (.078, .094)))])
            put(self.leaves[side], ground.HINGE[side], 0)
        self.trailer = join([box('bed', (-.675, -1.25, .52), (.675, 1.15, .55), wood), box('w', (-.675, -1.25, .55), (-.65, 1.15, .70), wood), box('e', (.65, -1.25, .55), (.675, 1.15, .70), wood),
                             box('s', (-.675, -1.25, .55), (.675, -1.225, .70), wood), box('n', (-.675, 1.125, .55), (.675, 1.15, .70), wood), box('bar', (-.03, 1.15, .52), (.03, 2.55, .58), iron),
                             box('cross', (-.25, 2.53, .60), (.25, 2.57, .64), iron), box('wl', (-.88, -.29, 0), (-.72, .29, .58), iron), box('wr', (.72, -.29, 0), (.88, .29, .58), iron)])
        at, turn = where
        put(self.trailer, ground.carried(where, [0, 0, 0]), turn)
        if walls:
            for a, b in (((4.0, -7.6, .3), (4.06, 1.8, 2.9)), ((8.34, -7.6, .3), (8.4, 1.8, 2.9)), ((4., -7.63, .4), (4.8, -7.57, 2.9)), ((7.6, -7.63, .4), (8.4, -7.57, 2.9)), ((4., -7.63, 2.85), (8.4, -7.57, 3.4))):
                box('wall', a, b, red)
            box('oar', (7.78, -7.40, .52), (7.82, -7.36, 3.0), wood)

    def open(self, west, east):
        self.leaves['west'].rotation_euler[2] = -math.radians(west)
        self.leaves['east'].rotation_euler[2] = math.radians(east)


def pieces(who, wears):
    """Points, joints, weights, colours and triangles of all that somebody wears here."""
    shift = np.array([0, 8, 16, 24], '<u4')
    out = dict(p=[], joint=[], weight=[], colour=[], faces=[])
    count = 0
    files = [(OUT/'Cast', who)] if who != 'elin' else [(acting.root/'Sources/Kitchen/Stage/Pier/Swimmer', None), (OUT/'Cast', who), (acting.root/'Sources/Kitchen/Stage/Pier/Cast', who)]
    for path, member in files:
        info = json.loads(path.with_suffix('.json').read_text())
        raw = np.memmap(path.with_suffix('.bin'), '<u4', 'r')
        n = info['vertices']
        index = raw[n*24:]
        for part in (info['parts'] if member is None else info['people'][member]['parts']):
            if part['name'] in SHEDS or part.get('extra') and part['name'] not in wears:
                continue
            tri = np.array(index[part['first']:part['first']+part['count']])
            used, inverse = np.unique(tri, return_inverse=True)
            v = np.array(raw[:n*24].reshape(n, 24)[used])
            f = v.view('<f4')
            kind = np.round(f[:, 3]).astype(int)
            c = f[:, 16:19].astype(float).copy()
            blank = (kind == 16) | (kind == 18) | (kind == 19) | (member is None)
            if member is None:
                kind[:] = 19 if 'eye' in part['name'] else 18 if part['name'] in ('hair', 'groom') else 16
            for k, plain in PLAIN.items():
                c[blank & (kind == k)] = plain
            out['p'].append(f[:, :3].astype(float))
            out['joint'].append((v[:, 20:21] >> shift & 255).astype(int))
            out['weight'].append((v[:, 21:22] >> shift & 255)/255.)
            out['colour'].append(np.clip(c, 0, 1)*np.clip(f[:, 7:8], .35, 1))
            out['faces'].append(inverse.reshape(-1, 3)+count)
            count += len(used)
    return {k: np.concatenate(v) for k, v in out.items()}


class Body:
    def __init__(self, who, wears):
        m = pieces(who, wears)
        self.p, self.joint, self.weight = m['p'], m['joint'], m['weight']
        f = m['faces'].astype('i4')
        me = self.mesh = bpy.data.meshes.new(who)
        me.vertices.add(len(self.p))
        me.loops.add(f.size)
        me.polygons.add(len(f))
        me.vertices.foreach_set('co', self.p.astype('f4').ravel())
        me.loops.foreach_set('vertex_index', f.ravel())
        me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype='i4'))
        me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[m['colour'], np.ones(len(self.p))].astype('f4').ravel())
        me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
        me.update()
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(who, me))

    def pose(self, m):
        h = np.c_[self.p, np.ones(len(self.p))]
        out = np.zeros((len(h), 3))
        for k in range(4):
            w = self.weight[:, k]
            on = np.flatnonzero(w > 0)
            out[on] += w[on, None]*np.einsum('vab,vb->va', m[self.joint[on, k], :3], h[on])
        self.mesh.vertices.foreach_set('co', out.astype('f4').ravel())
        self.mesh.update()


def studio(size):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    s = scene.display.shading
    s.light, s.color_type, s.show_shadows, s.show_cavity, s.cavity_type = 'STUDIO', 'VERTEX', False, True, 'WORLD'
    scene.display.light_direction = (-.30, -.45, .84)
    scene.display.render_aa = '8'
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.image_settings.file_format = 'PNG'
    world = scene.world = bpy.data.worlds.new('sky')
    world.color = (.55, .60, .64)
    scene.view_settings.view_transform = 'Standard'
    cam = bpy.data.cameras.new('camera')
    camera = bpy.data.objects.new('camera', cam)
    scene.collection.objects.link(camera)
    scene.camera = camera
    text = bpy.data.curves.new('label', 'FONT')
    text.size = .05
    label = bpy.data.objects.new('label', text)
    label.parent = camera
    scene.collection.objects.link(label)
    text.materials.append(material('ink', (.02, .02, .02)))
    return scene, camera, label


def shoot(scene, camera, label, size, focus, eye, zoom, ortho, note, path):
    cam = camera.data
    d = Vector(np.asarray(focus)-eye)
    cam.type = 'ORTHO' if ortho else 'PERSP'
    wide = (2.3/zoom)*max(1, size[0]/size[1])
    if ortho:
        cam.ortho_scale = wide
    else:
        cam.sensor_width = 36
        cam.lens = 25*zoom
        wide = .6*36/cam.lens
    cam.clip_end, cam.clip_start = 90, .1
    camera.location = eye
    camera.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    label.data.body = note
    label.scale = [wide]*3
    h, w = size[1]/max(size)*wide, size[0]/max(size)*wide
    label.location = (-w/2+.02*wide, h/2-.06*wide, -.6)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def tile(folder, count, columns, out):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(folder/'%03d.png'), '-frames:v', '1', '-vf', 'tile=%dx%d:padding=3' % (columns, -(-count//columns)), '-update', '1', str(out)], check=True)
    for p in folder.iterdir():
        p.unlink()
    folder.rmdir()


def main(out, names, o):
    size = tuple(int(x) for x in o.get('size', '320x420').split('x'))
    zoom = float(o.get('zoom', 1))
    scene, camera, label = studio(size)
    folder = Path(tempfile.mkdtemp(dir=acting.root/'work/tmp/boathouses/people'))
    wears = o['wears'].split(',') if 'wears' in o else ['mondayhood', 'jeans', 'trainers', 'rope']
    count = 0
    if 'stand' in o:
        Body(o['stand'], wears)
        high = float(o.get('high', .95))
        for k, a in enumerate((0, 45, 90, 180, 270)):
            shoot(scene, camera, label, size, (0, 0, high), np.array([0, 0, high+.6])+way(math.radians(a))*9, zoom, True, str(a), folder/('%03d.png' % k))
        return tile(folder, 5, 5, out)
    made = acting.load(OUT)
    where = ground.LAST if o.get('at') == 'last' else ground.FIRST
    use = [placed(made[n], where) if n in ('nils.haul', 'nils.hold') else made[n] for n in names]
    late = [ground.GIVES if n == 'nils.out' and len(names) > 1 else 0 for n in names]
    longest = max(len(a)/RATE+b for a, b in zip(use, late))-1/RATE
    times = [float(x) for x in o['times'].split(',')] if 'times' in o else np.linspace(0, longest, int(o.get('count', 8)))
    index = lambda a, t: int(round(t*RATE)) % len(a) if a.loop else min(len(a)-1, max(0, int(round(t*RATE))))
    lead = names.index(o['follow']) if 'follow' in o else 0
    path = use[lead].p[:, 0]
    set_ = Set(path[:, :2].mean(0), 4.5+np.ptp(path[:, :2], axis=0).max()/2, 'walls' in o, where)
    if 'bare' in o:
        for x in (*set_.leaves.values(), set_.trailer):
            x.hide_render = True
    bodies = [Body(a.who, wears+(['phone'] if n == 'elin.phone' else [])) for n, a in zip(names, use)]
    skins = [a.matrices() for a in use]
    eye = [float(x) for x in o['from'].split(',')] if 'from' in o else None
    shut = {'elin.look', 'elin.round', 'elin.try', 'elin.turn', 'nils.push'}
    for view in (['own'] if eye else o.get('view', 'side').split(',')):
        for t in times:
            for b, a, m, l in zip(bodies, use, skins, late):
                b.pose(m[index(a, t-l)])
            if 'elin.heave' in names or 'nils.out' in names:
                q = t if 'elin.heave' in names else t+ground.GIVES
                set_.open(ground.swung(q, ground.AJAR), ground.swung(q))
            elif shut & set(names):
                set_.open(ground.AJAR if 'ajar' in o else 0, 0)
            else:
                set_.open(ground.WIDE, ground.WIDE)
            k = index(use[lead], t-late[lead])
            p = use[lead].p[k]
            focus = np.array([*p[0, :2], .5*(p[:, 2].min()+p[:, 2].max())+.05])
            face = use[lead].face(k) if 'turning' in o else use[lead].face(index(use[lead], times[len(times)//2]))
            if eye:
                shoot(scene, camera, label, size, eye[3:] or focus, np.array(eye[:3]), zoom, False, '%.2f' % t, folder/('%03d.png' % count))
            else:
                at = focus+([0, .01, 12.] if view == 'top' else way(face+dict(front=0, side=math.pi/2, back=math.pi, left=-math.pi/2)[view])*9+[0, 0, 1.3])
                shoot(scene, camera, label, size, focus, at, zoom, True, '%s %.2f' % (view, t), folder/('%03d.png' % count))
            count += 1
    tile(folder, count, int(o.get('columns', len(times) if len(times) <= 8 else 6)), out)


if __name__ == '__main__':
    args, names, o = sys.argv[sys.argv.index('--')+1:], [], {}
    while args:
        a = args.pop(0)
        if a in ('--walls', '--turning', '--ajar', '--bare'):
            o[a[2:]] = True
        elif a.startswith('--'):
            o[a[2:]] = args.pop(0)
        else:
            names.append(a)
    main(names[0], names[1:], o)
