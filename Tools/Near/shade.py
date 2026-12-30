"""How much of its surroundings each point of somebody sees, as a mean over the acts they are seen in.

    blender -b --factory-startup -P Tools/Near/shade.py -- maj

Reads figure.npz, cloth.npz and hair.npz, and writes shade.npz with one number per point of every piece. What
moves apart in an act, a hand before the apron for one, leaves only a faint shade in the mean. The head has a
second number, `head_closed`, for closed eyes: the fold above a lid opens then, and its shade must go with it.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *

# Two moments of each act are enough: they are quiet.
MOMENTS = (.8, 4.6)
REACH = .45


def pieces(folder):
    """Every solid piece by name: points, weights, triangles."""
    d = np.load(folder/'figure.npz')
    out = [(n, d[n+'_p'], d[n+'_w'], d[n+'_t']) for n in ('head', 'arms')]
    head = np.zeros((1, 27))
    head[0, 4] = 1
    for n in ('Eyes', 'Teeth', 'Tongue'):
        t = d[n+'_t']
        if n == 'Eyes':
            t = t[d['Eyes_m'] != 2]
        out.append((n, d[n+'_p'], np.repeat(head, len(d[n+'_p']), 0), t))
    c = np.load(folder/'cloth.npz')
    out += [(f'cloth{i}', c[f'p{i}'], c[f'w{i}'], c[f't{i}']) for i in range(len(c['names']))]
    return out


def main(name):
    person = tailor(name)
    parts = pieces(person.folder)
    p = np.concatenate([x[1] for x in parts])
    w = np.concatenate([x[2] for x in parts])
    first = np.cumsum([0]+[len(x[1]) for x in parts])
    t = np.concatenate([x[3]+a for x, a in zip(parts, first)])
    # Points on both sides of a seam are one here, so that no line shows along it. The two faces of the
    # same cloth stay apart, and so do pieces.
    owner = np.repeat(np.arange(len(parts)), np.diff(first))
    g = np.unique(np.column_stack([np.round(p, 5), owner]), axis=0, return_index=True, return_inverse=True)
    one, group = g[1], g[2].ravel()
    f = group[t]
    whole = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    f = f[whole]
    hair = np.load(person.folder/'hair.npz') if (person.folder/'hair.npz').exists() else None
    import addon_utils
    addon_utils.enable('cycles')
    gpu = bpy.context.preferences.addons['cycles'].preferences
    gpu.compute_device_type = 'METAL'
    gpu.get_devices()
    for d in gpu.devices:
        d.use = d.type == 'METAL'
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.device = 'CYCLES', 'GPU'
    scene.cycles.samples = 96
    scene.render.bake.target = 'VERTEX_COLORS'
    scene.world = bpy.data.worlds.new('World')
    scene.world.light_settings.distance = REACH
    total, most, change = np.zeros((3, len(one)))
    count = 0
    shut = np.zeros(p.shape)
    shut[:first[1]] = np.load(person.folder/'figure.npz')['head_blink']
    lids = np.linalg.norm(shut[one], axis=1) > 2e-5
    for where, act in ACTS[name]:
        for seconds, eyes in [(x, 0) for x in MOMENTS]+[(MOMENTS[-1], 1)]:
            for o in list(bpy.data.objects):
                bpy.data.objects.remove(o)
            m = person.moment(act, seconds, where)
            q = person.skinned(m, w[one], (p+eyes*shut)[one])
            mesh = bpy.data.meshes.new('All')
            mesh.from_pydata(q.tolist(), [], f.tolist())
            mesh.polygons.foreach_set('use_smooth', np.ones(len(mesh.polygons), bool))
            mesh.materials.append(bpy.data.materials.new('White'))
            c = mesh.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT')
            mesh.color_attributes.active_color = c
            o = bpy.data.objects.new('All', mesh)
            scene.collection.objects.link(o)
            if hair is not None:
                h = bpy.data.hair_curves.new('Hair')
                h.add_curves(np.diff(hair['start']).tolist())
                x = (hair['points']+person.joints['head'])@m[4, :3, :3].T+m[4, :3, 3]
                h.points.foreach_set('position', x.astype('f').ravel())
                h.points.foreach_set('radius', (hair['width']*.5).astype('f'))
                scene.collection.objects.link(bpy.data.objects.new('Hair', h))
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
            c = np.empty(4*len(one), 'f')
            mesh.color_attributes['shade'].data.foreach_get('color', c)
            if eyes:
                change += np.where(lids, c.reshape(-1, 4)[:, 0]-last, 0)/len(ACTS[name])
                continue
            last = c.reshape(-1, 4)[:, 0]
            total += last
            most = np.maximum(most, c.reshape(-1, 4)[:, 0])
            count += 1
    # What lies under another piece in every pose would draw a dark, jagged line along its edge, because the
    # shade is only known at the points. There it takes over the shade beside it.
    # An arm hangs against the body in most acts, but what one notices is when it is raised. Then the shade
    # of the body must not go with it.
    free = w[one][:, [*range(6, 12), *range(17, 23)]].sum(1)*.8
    shade, known = total/count*(1-free)+most*free, most > .03
    sides = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    sides = np.concatenate([sides, sides[:, ::-1]])
    for _ in range(4):
        near = sides[known[sides[:, 1]] & ~known[sides[:, 0]]]
        n = np.bincount(near[:, 0], minlength=len(one))
        lent = np.bincount(near[:, 0], shade[near[:, 1]], len(one))/np.maximum(n, 1)
        shade = np.where(n > 0, lent*.9, shade)
        known |= n > 0
    # Along the edge of a pocket or a strap some points are covered and the next are not. Cloth evens that out.
    cloth = owner[one] > [x[0] for x in parts].index('Tongue')
    even = sides[known[sides[:, 0]] & known[sides[:, 1]] & cloth[sides[:, 0]]]
    n = np.maximum(np.bincount(even[:, 0], minlength=len(one)), 1)
    for _ in range(3):
        beside = np.bincount(even[:, 0], shade[even[:, 1]], len(one))/n
        shade = np.where(cloth & known & (beside > 0), .4*shade+.6*beside, shade)
    # And what is farther in than that is never seen at all.
    seen = shade[group]
    np.savez(person.folder/'shade.npz', head_closed=np.clip(shade+change, 0, 1)[group][:first[1]], **{x[0]: seen[a:b] for x, a, b in zip(parts, first, first[1:])},
             **{x[0]+'_seen': known[group][a:b] for x, a, b in zip(parts, first, first[1:])})
    print('shade', {x[0]: round(float(seen[a:b].mean()), 2) for x, a, b in zip(parts, first, first[1:])}, count, 'poses')


main(steps[0])
