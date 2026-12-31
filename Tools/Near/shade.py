"""How much of its surroundings each point of somebody sees, as a mean over the acts they are seen in.

    blender -b --factory-startup -P Tools/Near/shade.py -- maj

Reads figure.npz, cloth.npz and hair.npz, and writes shade.npz with one number per point of every piece. What
moves apart in an act, a hand before the apron for one, leaves only a faint shade in the mean. The head has a
second number, `head_closed`, for closed eyes: the fold above a lid opens then, and its shade must go with it.
Those who swim have a second number everywhere else, `<piece>_bare`, for what they do without a shirt or a blanket.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *

# Two moments of each act are enough: they are quiet.
MOMENTS = (.8, 4.6)
REACH = .45


def pieces(folder):
    """Every solid piece by name: points, weights, triangles, and the part of the wardrobe it belongs to."""
    d = np.load(folder/'figure.npz')
    out = [(n, d[n+'_p'], d[n+'_w'], d[n+'_t'], '') for n in ('head', 'arms', 'torso', 'legs') if n+'_p' in d]
    head = np.zeros((1, 27))
    head[0, 4] = 1
    for n in ('Eyes', 'Teeth', 'Tongue'):
        t = d[n+'_t']
        if n == 'Eyes':
            t = t[d['Eyes_m'] != 2]
        out.append((n, d[n+'_p'], np.repeat(head, len(d[n+'_p']), 0), t, ''))
    c = np.load(folder/'cloth.npz')
    out += [(f'cloth{i}', c[f'p{i}'], c[f'w{i}'], c[f't{i}'], str(c[f'part{i}']) if f'part{i}' in c else '') for i in range(len(c['names']))]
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
    # Which part each triangle and each point belongs to.
    part = np.array([x[4] for x in parts])
    part_f = np.repeat(part, [len(x[3]) for x in parts])[whole]
    part_p = part[owner[one]]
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
    total, most, count = np.zeros((3, 2, len(one)))
    change = np.zeros(len(one))
    shut = np.zeros(p.shape)
    shut[:first[1]] = np.load(person.folder/'figure.npz')['head_blink']
    lids = np.linalg.norm(shut[one], axis=1) > 2e-5
    acts = [(*a, 0) for a in ACTS[name]]+[(*a, 1) for a in BARE.get(name, ())]
    for where, act, bare in acts:
        worn = {'', *WEARS.get(act, ())}
        on_f, on_p = (np.isin(x, list(worn)) for x in (part_f, part_p))
        for seconds, eyes in [(x, 0) for x in MOMENTS]+[(MOMENTS[-1], 1)]*(not bare):
            for o in list(bpy.data.objects):
                bpy.data.objects.remove(o)
            m = person.moment(act, seconds, where)
            q = person.skinned(m, w[one], (p+eyes*shut)[one])
            mesh = bpy.data.meshes.new('All')
            mesh.from_pydata(q.tolist(), [], f[on_f].tolist())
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
            total[bare] += last*on_p
            most[bare] = np.maximum(most[bare], last*on_p)
            count[bare] += on_p
    # What lies under another piece in every pose would draw a dark, jagged line along its edge, because the
    # shade is only known at the points. There it takes over the shade beside it.
    # An arm hangs against the body in most acts, but what one notices is when it is raised. Then the shade
    # of the body must not go with it.
    free = w[one][:, [*range(6, 12), *range(17, 23)]].sum(1)*.8
    sides = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    sides = np.concatenate([sides, sides[:, ::-1]])
    cloth = owner[one] > [x[0] for x in parts].index('Tongue')
    # Skin is only that dark beneath an edge of cloth. Drawn from point to point it would come out as a red patch.
    skin = np.isin(owner[one], [i for i, x in enumerate(parts) if x[0] in ('arms', 'torso', 'legs')])
    out = {}
    for bare in range(1+(name in BARE)):
        shade, known = evened(total[bare]/np.maximum(count[bare], 1)*(1-free)+most[bare]*free, most[bare] > np.where(skin, .25, .03), sides, cloth)
        # Only the version in clothes knows what is never seen, as nothing hides more than they do. But skin
        # beneath a shirt is seen without it.
        seen, end = shade[group], '_bare' if bare else ''
        for x, a, b in zip(parts, first, first[1:]):
            out[x[0]+end], out[x[0]+'_seen'] = seen[a:b], out.get(x[0]+'_seen', False) | known[group][a:b]
        if not bare:
            out['head_closed'] = np.clip(shade+change, 0, 1)[group][:first[1]]
    np.savez(person.folder/'shade.npz', **out)
    print('shade', {x[0]: round(float(out[x[0]].mean()), 2) for x in parts}, int(count.max()), 'poses')


def evened(shade, known, sides, cloth):
    # An arm can rest on a hand's breadth of a shirt in every pose here, and still lift between them.
    for row in range(40):
        near = sides[known[sides[:, 1]] & ~known[sides[:, 0]]]
        n = np.bincount(near[:, 0], minlength=len(shade))
        lent = np.bincount(near[:, 0], shade[near[:, 1]], len(shade))/np.maximum(n, 1)
        shade = np.where(n > 0, lent*(.94 if row < 12 else .985), shade)
        known |= n > 0
    # Along the edge of a pocket or a strap some points are covered and the next are not. Cloth evens that out.
    even = sides[known[sides[:, 0]] & known[sides[:, 1]] & cloth[sides[:, 0]]]
    n = np.maximum(np.bincount(even[:, 0], minlength=len(shade)), 1)
    for _ in range(3):
        beside = np.bincount(even[:, 0], shade[even[:, 1]], len(shade))/n
        shade = np.where(cloth & known & (beside > 0), .4*shade+.6*beside, shade)
    # And what is farther in than that is never seen at all.
    return shade, known


main(steps[0])
