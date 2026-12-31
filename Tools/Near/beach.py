"""What the bathers wear, close enough to see a stitch: swimwear, T-shirts, a woollen blanket and a watch.

    near() { blender -b --factory-startup --python-exit-code 1 --python Tools/Near/beach.py -- "$@"; }
    near sara suit blanket watch gather mask      cloth.npz
    near johan shorts tee gather mask
    near anders shorts tee gather mask
    near sara test                                what comes through what, in every act
    near sara view sara.hold 1.5 bust ...         pictures

Each step leaves its parts in work/near/<name>/beach, and `gather` puts them together. `mask` marks the skin that
is always covered. It needs nothing but the finished clothes and figure.npz, so run it again when the skin is new.
The cuts are those of Tools/Cast/cast.py. The way cloth falls comes from clothes.py.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from clothes import *

NAME = steps[0] if steps else 'sara'
OWN = root/'work/near'/NAME/'beach'
OWN.mkdir(parents=True, exist_ok=True)
FAST = 'fast' in steps
NAVY = (.0105, .0175, .048)
KIND = {'suit': .55, 'swim': .80, 'jersey': .9, 'fleece': .95, 'rubber': .45, 'metal': .22, 'glass': .05, 'print': .6, 'tape': .8, 'wool': .95}


# ---------------------------------------------------------------- what all steps share

class Bather:
    """The person with the skin as it lies at rest, one point for each place."""
    def __init__(it, name):
        it.person = person = tailor(name)
        it.name, it.k, it.B, it.joints = name, person.k, person.B, person.joints
        f = person.folder/'figure.npz'
        d = np.load(f) if f.exists() else None
        p = d['body_p'].astype(float) if d is not None else person.place(person.body)
        w = d['body_w'].astype(float) if d is not None else person.condense(person.body, p, person.joints)
        t = person.body.tris
        it.full = p, w, t
        group = person.welded(p)
        n = group.max()+1
        it.first = np.zeros(n, int)
        it.first[group] = np.arange(len(p))
        f = group[t]
        it.t = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
        it.p, it.w = p[it.first], w[it.first]
        it.e = np.unique(np.sort(np.concatenate([it.t[:, [0, 1]], it.t[:, [1, 2]], it.t[:, [2, 0]]]), 1), axis=0)
        it.arm = it.w[:, limbs(person)].sum(1)
        it.leg = it.w[:, limbs(person, 'thigh', 'calf', 'foot', 'toes')].sum(1)
        # The skin in the finish it is drawn with, or half as coarse as the body before that is there.
        it.skin = {}
        for r in ('head', 'arms', 'torso', 'legs'):
            if d is not None and r+'_p' in d:
                it.skin[r] = d[r+'_p'].astype(float), d[r+'_w'].astype(float), d[r+'_t']
        if 'torso' not in it.skin:
            it.skin['body'] = it.p, it.w, it.t

    def poses(it, count=5, acts=None):
        """Moments of every act: (what, pose)."""
        out = []
        for where, act in acts or ACTS[it.name]+BARE[it.name]:
            a = json.loads((stage/where/'Acts.json').read_text())
            long = (a['acts'][act]['count']-1)/a['rate']
            out += [(f'{act} {s:.1f}', it.person.moment(act, s, where)) for s in np.linspace(0, long, count, endpoint=False)]
        return out

    def inside(it, p, w):
        """What of the drawn skin should lie beneath swimwear: well within its edges."""
        if it.name == 'sara':
            return covered(it, p, w) & (suit_cut(it, p) > .0095)
        c = SHORTS[it.name]
        return (w[:, limbs(it.person)].sum(1) < .5) & (p[:, 2] > c['low']+.012) & (p[:, 2] < c['top'][0]+c['top'][1]*p[:, 1]-.006)

    def tree(it, on=None, p=None):
        return tree(it.p if p is None else p, it.t if on is None else it.t[on[it.t].all(1)])


def save(step_, parts):
    out = {'count': len(parts)}
    for i, x in enumerate(parts):
        out.update({f'{k}{i}': x[k] for k in ('p', 'n', 't', 'st', 'w', 'hem', 'seam', 'tone', 'side')})
        out[f'name{i}'], out[f'kind{i}'], out[f'part{i}'] = x['name'], x['kind'], x.get('part', '')
    np.savez(OWN/(step_+'.npz'), **out)
    print(step_, {x['name']+' '+x['kind']: len(x['t']) for x in parts}, 'triangles')


def stored(*which):
    out = []
    for f in which or ('suit', 'shorts', 'tee', 'blanket', 'watch'):
        if not (OWN/(f+'.npz')).exists():
            continue
        d = np.load(OWN/(f+'.npz'))
        for i in range(int(d['count'])):
            out.append({**{k: d[f'{k}{i}'] for k in ('p', 'n', 't', 'st', 'w', 'hem', 'seam', 'tone', 'side')},
                        'name': str(d[f'name{i}']), 'kind': str(d[f'kind{i}']), 'part': str(d[f'part{i}'])})
    return out


def away(p, lines, most=.08):
    """How far places are from the nearest of some lines in space."""
    k = [np.concatenate([a[:-1]*(1-s)+a[1:]*s for s in (0, .25, .5, .75)]+[a[-1:]]) for a in lines if len(a) > 1]
    if not k:
        return np.full(len(p), most)
    k = np.concatenate(k)
    near = KDTree(len(k))
    for i, v in enumerate(k):
        near.insert(v, i)
    near.balance()
    return np.minimum(most, np.array([near.find(v)[2] for v in p.tolist()]))


def loops(p, t):
    """The open edges as closed lines of point numbers."""
    e, g = open_edges(p, t)
    first = np.zeros(g.max()+1, int)
    first[g] = np.arange(len(p))
    after = {g[a]: g[b] for a, b in e}
    out = []
    while after:
        a = next(iter(after))
        line = [a]
        while a in after:
            a = after.pop(a)
            line.append(a)
        out.append(first[np.array(line)])
    return [x for x in out if len(x) > 8]


def round_line(line, step, rounds):
    """A closed line, evened out, with points at the same distance."""
    line = np.asarray(line, float)
    line = line[:-1] if np.linalg.norm(line[0]-line[-1]) < 1e-9 else line
    long = length(np.concatenate([line, line[:1]]))
    n = int(round(long/step))
    q = spaced(np.concatenate([line, line[:1]]), n*2)[:-1]
    q = smoothed(q, rounds*4, True)
    return spaced(np.concatenate([q, q[:1]]), n)[:-1]


def studio(it, parts, views, path, m, size=(900, 1100), samples=32, skin=True):
    """Pictures in the light of look.py. Parts are at rest and are posed here."""
    person = it.person
    under = np.load(person.folder/'cloth.npz') if (person.folder/'cloth.npz').exists() else {}
    worn_ = {x.get('part', '') for x in parts}
    body = []
    # Nobody is ever shown without swimwear: as long as it is not made or not put on, only head and arms are drawn.
    dressed_ = any(x['kind'] == 'swim' and not x.get('part') for x in parts) and (it.name == 'sara' or 'torso_under' in under)
    for r, (p, w, t) in it.skin.items():
        if r in ('head', 'arms') or dressed_:
            hide = covered(it, p, w) if it.name == 'sara' else under[r+'_under'] if r+'_under' in under and len(under[r+'_under']) == len(p) else np.zeros(len(p), bool)
            for x in worn_:
                if x and f'{r}_under_{x}' in under and len(under[f'{r}_under_{x}']) == len(p):
                    hide = hide | under[f'{r}_under_{x}']
        body.append(mesh('head', p, w, t[~hide[t].all(1)], (.50, .33, .25), .5))
    show(person, body if skin else [], [], path, pose=m, size=size, samples=samples)
    scene = bpy.context.scene
    made_ = {}
    for x in parts:
        blend = np.einsum('ij,jkl->ikl', x['w'], m)
        p = np.einsum('ikl,il->ik', blend, np.column_stack([x['p'], np.ones(len(x['p']))]))[:, :3]
        n = unit(np.einsum('ikl,il->ik', blend[:, :3, :3], x['n']))
        d = bpy.data.meshes.new(x['name'])
        d.from_pydata(p.tolist(), [], x['t'].tolist())
        d.polygons.foreach_set('use_smooth', np.ones(len(x['t']), bool))
        d.normals_split_custom_set_from_vertices(n.tolist())
        a = d.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT')
        tone = x['tone'].copy()
        # A dark line where the game draws a stitched seam.
        tone *= (1-.45*(x['seam'] < .0012)-.18*(abs(x['hem']-.008) < .0010)*(x['kind'] in ('jersey', 'swim')))[:, None]
        a.data.foreach_set('color', np.column_stack([tone, np.ones(len(p))]).astype('f').ravel())
        if x['kind'] not in made_:
            s = bpy.data.materials.new(x['kind'])
            s.use_nodes = True
            b, tint = s.node_tree.nodes['Principled BSDF'], s.node_tree.nodes.new('ShaderNodeAttribute')
            tint.attribute_name = 'tint'
            s.node_tree.links.new(tint.outputs['Color'], b.inputs['Base Color'])
            b.inputs['Roughness'].default_value = KIND.get(x['kind'], .7)
            if x['kind'] == 'metal':
                b.inputs['Metallic'].default_value = 1
            if x['kind'] == 'glass':
                b.inputs['Transmission Weight'].default_value = 1
                b.inputs['IOR'].default_value = 1.2
            made_[x['kind']] = s
        d.materials.append(made_[x['kind']])
        scene.collection.objects.link(bpy.data.objects.new(x['name'], d))
    at = person.joints['head']@m[4][:3, :3].T+m[4][:3, 3]
    cam = scene.camera
    for v in views:
        name, eye, aim, tall = (v,)+VIEWS[v] if isinstance(v, str) else v
        if isinstance(aim, str):
            aim = (m[it.B[aim]]@np.r_[it.joints[aim], 1])[:3]-at
            eye = np.array(eye)+aim
        eye, aim = np.array(eye, float), np.array(aim, float)
        cam.location = Vector(at+eye)
        cam.rotation_euler = Vector(aim-eye).to_track_quat('-Z', 'Y').to_euler()
        cam.data.angle = 2*math.atan(tall/2/np.linalg.norm(aim-eye))
        scene.render.filepath = f'{path}-{name}.png'
        bpy.ops.render.render(write_still=True)
        print('PICTURE', scene.render.filepath)


# ---------------------------------------------------------------- Sara's swimsuit

def plain_form(it, q, up, wide=.032):
    """The body without its details: every place takes the mean of what lies within a few centimetres and faces the
    same way. Taking the mean again of what was lost keeps the figure from shrinking."""
    p, t = it.p, it.t
    n = surface_normals(p, t)
    area = np.zeros(len(p))
    np.add.at(area, t.ravel(), np.repeat(np.linalg.norm(np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]]), axis=1)/6, 3))
    on = np.flatnonzero((p[:, 2] > q[:, 2].min()-.1) & (p[:, 2] < q[:, 2].max()+.1) & (it.arm < .9))
    p, n, area = p[on], n[on], area[on]

    def mean(at, facing, *what):
        out = [[] for _ in what]
        for i in range(0, len(at), 1500):
            d = ((at[i:i+1500, None]-p[None])**2).sum(2)
            w = np.exp(-d/(2*wide*wide))*np.maximum(facing[i:i+1500]@n.T, 0)*area
            w /= w.sum(1, keepdims=True)
            for o, x in zip(out, what):
                o.append(w@x)
        return [np.concatenate(o) for o in out]
    first = mean(p, n, p)[0]
    lost = p-first
    again = lost-mean(p, n, lost)[0]
    return sum(mean(q, up, p, lost, again))


def person_edges(t):
    e, n = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0, return_counts=True)
    return e, n


def boundary_of(t):
    e, n = person_edges(t)
    return e[n == 1]


def over_skin(it, q, t, w, hem, room=.0007, rounds=7, most=.0022):
    """Triangles of the skin reach in under the edge of the suit and are drawn. In every act the cloth is lifted, softly,
    wherever such skin would come closer to it than `room`."""
    a, b = [], []
    for p, v, f in it.skin.values():
        hide = covered(it, p, v)
        f = f[~hide[f].all(1) & hide[f].any(1)]
        for k in ((0,), (0, 1), (1, 2), (0, 2), (0, 1, 2), (0, 0, 1), (0, 1, 1), (1, 1, 2), (1, 2, 2), (0, 0, 2), (0, 2, 2)):
            a.append(p[f[:, k]].mean(1))
            b.append(v[f[:, k]].mean(1))
    a, b = np.concatenate(a), np.concatenate(b)
    on = np.flatnonzero(beside_lines(a, *it.edge) > .0062)
    a, b = a[on], b[on]
    e, _ = person_edges(t)
    poses = [np.tile(np.eye(4), (27, 1, 1))]+[m for _, m in it.poses(4)]
    free = smooth(.0045, .0085, hem)[:, None]
    given = np.zeros((len(q), 1))
    for i in range(rounds):
        need = np.zeros(len(q))
        for m in poses:
            s = Solid(it.person.skinned(m, w, q), t)
            high, tri, share, _ = beneath(it.person.skinned(m, b, a), s, .012)
            like = np.minimum((w[t[tri]]*share[..., None]).sum(1), b).sum(1) > .6
            # What stands out further is a limb that lies against the suit, or a deep fold.
            bad = np.flatnonzero((high < .0045) & (high > -room) & like)
            for k in range(3):
                np.maximum.at(need, t[tri[bad], k], high[bad]+room)
        print('  drawn skin comes through at %d points, most %.1f mm' % ((need > room).sum(), max(0, need.max()-room)*1000), flush=True)
        push = np.minimum(need, .003)[:, None]
        for _ in range(4):
            push = np.maximum(push, it.person.relax(e, push, 1)*.95)
        push = np.minimum(it.person.relax(e, push, 3)*free*.8, most-given)
        given += push
        q = q+surface_normals(q, t)*push
        if (need > room*.8).sum() == 0:
            break
    return q


def spread(q, n, what, wide):
    """The mean of something over a few centimetres of cloth that faces the same way."""
    out = []
    for i in range(0, len(q), 1500):
        d = ((q[i:i+1500, None]-q[None])**2).sum(2)
        w = np.exp(-d/(2*wide*wide))*np.maximum(n[i:i+1500]@n.T, 0)
        out.append((w/w.sum(1, keepdims=True))@what)
    return np.concatenate(out)


def drawn_tight(it, q, t, hem, radius=.075, wide=.018, rounds=160):
    """Tight, lined cloth takes no curve sharper than this between its edges: what stands out more is pressed flat."""
    on = np.flatnonzero((hem > .012) & (q[:, 2] > it.joints['spine'][2]-.06*it.k))
    n = surface_normals(q, t)[on]
    d = ((q[on][:, None]-q[on][None])**2).sum(2)
    face = np.maximum(n@n.T, 0)
    A, C = (np.exp(-d/(2*x*x))*face for x in (wide, .026))
    A, C = A/A.sum(1, keepdims=True), C/C.sum(1, keepdims=True)
    free = smooth(.022, .055, hem[on])[:, None]
    x = q[on].copy()
    for i in range(rounds):
        high = ((x-A@x)*n).sum(1, keepdims=True)
        x -= n*(C@np.maximum(high-wide*wide/radius, 0))*free*.9
        if i % 20 == 19:
            q[on] = x
            n = surface_normals(q, t)[on]
    q[on] = x
    return q


def kinks(q, t, hem, sharp=.86, near=.030):
    """Where neighbouring triangles meet at more than about 30 degrees, away from the edges."""
    n = unit(np.cross(q[t[:, 1]]-q[t[:, 0]], q[t[:, 2]]-q[t[:, 0]]))
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    f = np.tile(np.arange(len(t)), 3)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, f = e[order], f[order]
    two = np.flatnonzero((e[1:] == e[:-1]).all(1))
    bad = two[(n[f[two]]*n[f[two+1]]).sum(1) < sharp]
    ids = np.unique(np.concatenate([t[f[bad]].ravel(), t[f[bad+1]].ravel()]))
    # Close to an edge the cloth lies on the skin, and has to follow it.
    return ids[hem[ids] >= near].astype(int)


def ironed(it, q, t, hem, rounds=60, sharp=.86, near=.030):
    """A place where the net has folded over itself is drawn out, together with a little of what lies round it."""
    e, _ = person_edges(t)
    first = len(kinks(q, t, hem, sharp, near))
    for _ in range(rounds):
        ids = kinks(q, t, hem, sharp, near)
        if len(ids) == 0:
            break
        on = np.zeros((len(q), 1))
        on[ids] = 1
        for _ in range(3):
            on = np.maximum(on, it.person.relax(e, on, 1)*1.2)
        on = np.minimum(on, 1)*(smooth(near-.004, near+.006, hem)[:, None] if near else 1)
        q = q+(it.person.relax(e, q, 5, .5)-q)*on
    print('  folded over itself at %d points, now at %d' % (first, len(kinks(q, t, hem, sharp, near))), flush=True)
    return q


def with_lines(person, t, lines, group, **fields):
    """Cuts exact lines into the net where a distance has a given value, so that a groove or a fold along a seam is drawn
    as a line and not as teeth. Both sides of a seam get the same distances first, and with that the same points."""
    names = list(fields)
    many = np.bincount(group)
    for x in {x for x, _ in lines}:
        fields[x] = (np.bincount(group, fields[x])/many)[group]
    wide = [np.atleast_2d(fields[x].T).T.shape[1] for x in names]
    data = np.concatenate([np.atleast_2d(fields[x].T).T for x in names], 1)
    at = np.r_[0, np.cumsum(wide)]
    for x, value in lines:
        data, t, _ = person.slice_at(data, t, data[:, at[names.index(x)]]-value)
    return t, {x: data[:, a] if n == 1 else data[:, a:a+n] for x, a, n in zip(names, at, wide)}


def beneath_arms(it, p, t, w, skin):
    """Where a forearm rests on the shorts they are pressed down to the thigh, never into it."""
    B, need = it.B, np.zeros(len(p))
    own = it.w[:, [B[x+'_'+s] for x in ('fore', 'twist', 'hand') for s in 'lr']].sum(1)
    arm = it.t[(own[it.t] > .6).all(1)]
    for _, m in it.poses(8, ACTS[it.name][:1]):
        a, x = tree(it.person.skinned(m, it.w, it.p), arm), it.person.skinned(m, w, p)
        n = surface_normals(x, t)
        for i in range(len(p)):
            eye, far = Vector(x[i]+n[i]*.001), 0.
            for _ in range(4):
                h = a.ray_cast(eye, Vector(-n[i]), .05-far)
                if h[0] is None:
                    break
                far += h[3]+.0002
                eye = h[0]-Vector(n[i])*.0002
            need[i] = max(need[i], far)
    n = surface_normals(p, t)
    push = np.minimum(spread(p, n, need[:, None], .014)*1.3, np.maximum(skin.under(p, .05)[2]-.0030, 0)[:, None])
    print('  a forearm lies in the shorts at %d points; they give way by at most %.1f mm' % ((need > 0).sum(), push.max()*1000))
    return p-n*push


def roundest(it, q, t, w, hem, wide=.018):
    """The tightest outward curve of the suit's inner surface, in metres of radius, at rest and in every act. A plain sports
    suit has none tighter than about five centimetres between its edges."""
    at = np.flatnonzero((hem > .040) & (q[:, 2] > it.joints['spine'][2]+.04*it.k))
    worst = {}
    for name, m in [('rest', np.tile(np.eye(4), (27, 1, 1)))]+[x for x in it.poses(4)]:
        x = it.person.skinned(m, w, q)
        n = surface_normals(x, t)
        high = ((x-spread(x, n, x, wide))*n).sum(1)[at]
        r = wide*wide/max(high.max(), 1e-6)
        key = name if isinstance(name, str) else str(name)
        key = key.split(' ')[0]
        if r < worst.get(key, (9,))[0]:
            worst[key] = r, q[at[high.argmax()]].round(2).tolist()
    print('  tightest curve of the suit:', ', '.join('%s %.0f mm at %s' % (a, b[0]*1000, b[1]) for a, b in worst.items()), flush=True)
    return min(b[0] for b in worst.values())


def arm_depth(it, q, t, w, hem, count=16):
    """How deep a forearm or a hand lies in the suit at each place, at worst."""
    B = it.B
    need = np.zeros(len(q))
    for s in 'lr':
        own = it.w[:, [B[x+'_'+s] for x in ('fore', 'twist', 'hand', 'fingers', 'tips')]].sum(1)
        # The elbow belongs to it, the upper arm does not: that one lies along the whole side of the chest.
        a, b = it.joints['upper_'+s], it.joints['fore_'+s]
        own += it.w[:, B['upper_'+s]]*(((it.p-a)@(b-a))/((b-a)@(b-a)) > .82)
        arm = it.t[(own[it.t] > .70).all(1)]
        for _, m in it.poses(count, ACTS[it.name]):
            a = tree(it.person.skinned(m, it.w, it.p), arm)
            x = it.person.skinned(m, w, q)
            n = surface_normals(x, t)
            for i in np.flatnonzero(hem > .03):
                eye, d, far = Vector(x[i]+n[i]*.001), Vector(-n[i]), 0.
                for _ in range(4):
                    h = a.ray_cast(eye, d, .05-far)
                    if h[0] is None:
                        break
                    far += h[3]+.0002
                    eye = h[0]+d*.0002
                need[i] = max(need[i], far)
    return need


def arm_room(it, q, t, w, hem, most=.018):
    """Where a forearm or a hand is pressed against the suit in an act, the suit gives way, so that the whole arm is seen
    in front of it. Nothing shows from beneath, because the skin there is never drawn."""
    need = arm_depth(it, q, t, w, hem)
    e, _ = person_edges(t)
    print('  an arm lies in the suit at %d points, deepest %.1f mm' % ((need > 0).sum(), need.max()*1000))
    push = np.minimum(need+.0055*(need > 0), most)[:, None]
    for _ in range(5):
        push = np.maximum(push, it.person.relax(e, push, 1)*.96)
    # It gives way over a wide area. A narrow dent would leave what is beside it standing out.
    n = surface_normals(q, t)
    push = np.minimum(spread(q, n, push, .034)*1.35, most)*smooth(.034, .066, hem)[:, None]
    return q-n*push


def seen_skin(it):
    """The skin of all regions as one surface, as the game draws it, with its joints."""
    parts = list(it.skin.values())
    first = np.cumsum([0]+[len(x[0]) for x in parts])
    return Solid(np.concatenate([x[0] for x in parts]), np.concatenate([x[2]+a for x, a in zip(parts, first)])), np.concatenate([four(x[1]) for x in parts])


def rims(person, o, field):
    """The lines on a sheet where the cut runs, closed."""
    q, _, _, _, f = person.triangles(o)
    data, f, h = person.slice_at(q, f, field(q))
    data, f = person.compact(data, f[h[f].min(1) >= 0])
    return [data[np.r_[x, x[:1]]] for x in loops(data, f)]


def suit_cut(it, q):
    """How far each point is inside the edges of the suit: the cut of cast.py, but over the shoulder both straps keep
    one even width instead of running out in corners."""
    j, p = it.joints, it.full[0]
    f = it.person.cutting(q, p, j)
    hip, shoulder = j['thigh_l'][2], j['upper_l'][2]
    x, h = abs(q[:, 0])/j['upper_l'][0], (q[:, 2]-hip)/(shoulder-hip)
    strap = np.minimum(.615-x, x-.375)*j['upper_l'][0]
    top = smooth(.88, 1.01, h)
    return f*(1-top)+strap*top


def beside_lines(q, lines, ups, far=.05):
    """The distance of places from the edge of the suit, positive on the side of the cloth. Far away it is `far`."""
    out, best = np.full(len(q), far), np.full(len(q), far)
    for line, up in zip(lines, ups):
        inwards = unit(np.cross(up, unit(np.roll(line, -1, 0)-np.roll(line, 1, 0))))
        many = lambda x: np.concatenate([x*(1-s)+np.roll(x, -1, 0)*s for s in (0, .25, .5, .75)])
        a, d = many(line), unit(many(inwards))
        k = KDTree(len(a))
        for i, v in enumerate(a.tolist()):
            k.insert(v, i)
        k.balance()
        for i, v in enumerate(q.tolist()):
            _, j, l = k.find(v)
            if l < best[i]:
                best[i] = l
                out[i] = l*np.sign((q[i]-a[j])@d[j])
    return out


def suit(it):
    """A plain one-piece, cut from the body along the lines of cast.py, with an elastic band sewn round every opening."""
    person, k, joints = it.person, it.k, it.joints
    p, w, t = it.full
    hip, shoulder = joints['thigh_l'][2], joints['upper_l'][2]
    arm = w[:, limbs(person)].sum(1)
    inside = (p[:, 2] > hip-.16*k) & (p[:, 2] < shoulder+.12*k) & (arm < .75)
    data, f = person.compact(np.concatenate([p, w, person.body.uv], 1), t[inside[t].all(1)])
    o = person.sheet('Suit', data[:, :3], f, data[:, 3:30], data[:, 30:])
    person.modify(o, 'SUBSURF', levels=1, boundary_smooth='ALL')
    raw = person.coords(o)
    e, rim, out = person.edges(o), np.unique(person.boundary(o)), person.normals(o)
    # Swimwear for lengths is lined and tight as a drum: it follows a much smoother body than the skin and
    # spans every hollow. Only near its edges does it lie on the skin itself.
    field = lambda x: suit_cut(it, x)
    # The form is plain: the lining hides every detail of the body. It need not lie outside the skin, because the
    # skin beneath the suit is never drawn.
    lining = plain_form(it, raw, out, .048)+out*.0016
    # How far each place is from the edge, measured along the skin and not by the cut, which is stretched in places.
    near = np.sign(field(raw))*away(raw, rims(person, o, field), .2)
    a = raw+out*.0012
    a = a+(lining-a)*smooth(.014, .056, near)[:, None]
    a = a+(person.relax(e, a, 30, .5, fixed=rim)-a)*smooth(.010, .034, near)[:, None]
    # A little way in from its edges some skin is still drawn. There the cloth lies outside it.
    shown = tree(it.p, it.t[(field(it.p) < .0085)[it.t].any(1)])
    for _ in range(4):
        a = np.where((near < .038)[:, None], person.clear(a, shown, .0018), a)
        a = a+(person.relax(e, a, 4, .5, fixed=rim)-a)*smooth(.006, .016, near)[:, None]
    a = a+(person.relax(e, a, 6, .5, fixed=rim)-a)*smooth(.004, .010, near)[:, None]
    person.put(o, a)
    q, n, g, _, f = person.triangles(o)
    bpy.data.objects.remove(o)
    # Its rim, as an even line on the skin.
    data, f0, h = person.slice_at(np.concatenate([q, g], 1), f, field(q))
    edge_, f0 = person.compact(data, f0[h[f0].min(1) >= 0])
    skin = Solid(it.p, it.t)
    lines = [round_line(edge_[x, :3], .0045, 22) for x in loops(edge_[:, :3], f0)]
    # The cloth ends beneath the band, wherever evening out has put that.
    ups = [line_up(skin, x) for x in lines]
    edge_far = beside_lines(q, lines, ups)
    inside_ = np.where(edge_far < .04, edge_far, np.where(field(q) > 0, .05, -.05))
    data, f, h = person.slice_at(np.concatenate([q, g], 1), f, inside_-.0024)
    data, f = person.compact(data, f[h[f].min(1) >= 0])
    # The side seam runs from the armhole down to the leg. The net gets a line there, so that the thread is straight.
    axis = np.array([0, joints['spine'][1]-.012*k])
    beside = lambda q: (np.arctan2(abs(q[:, 0]), -(q[:, 1]-axis[1]))-1.62)*np.hypot(q[:, 0], q[:, 1]-axis[1])
    data, f, _ = person.slice_at(data, f, beside(data[:, :3]))
    data, f = person.compact(data, f)
    q, g = data[:, :3], data[:, 3:]
    g = g/g.sum(1, keepdims=True)
    # Cutting leaves thin slivers. The net is evened out, so that none of them catches the light.
    e, _ = person_edges(f)
    rim = np.unique(boundary_of(f))
    q = person.relax(e, q, 6, .5, fixed=rim)
    hem = away(q, [np.concatenate([x, x[:1]]) for x in lines])
    n = even_normals(q, f)
    st = person.flatten(q, f, g, joints)
    seam_ = np.where(q[:, 2] < shoulder-.05*k, abs(beside(q)), .08)
    q = q-n*(.0006*np.exp(-(seam_/.0016)**2)*smooth(.003, .012, hem))[:, None]
    # Cloth that is drawn round the waist lies in fine, shallow creases where she bends.
    waist = joints['spine'][2]+.02*k
    crease = np.exp(-((q[:, 2]-waist)/(.055*k))**2)*smooth(.035, .075, abs(q[:, 0]))
    wave = np.sin(q[:, 2]*2*np.pi/.017+2.2*np.sin(q[:, 0]*31)+1.3*np.sin(q[:, 1]*47))+.6*np.sin(q[:, 2]*2*np.pi/.0095+3*np.sin(q[:, 0]*23+1))
    q = q+n*(np.maximum(0, wave)*crease*.0007*smooth(.004, .02, hem))[:, None]
    n = even_normals(q, f)
    rng = np.random.default_rng(3)
    # Beneath the band it lies flat on the skin.
    near = np.flatnonzero(hem < .0125)
    tri, share, far_, at = skin.under(q[near], .05)
    up = unit((skin.n[skin.t[tri]]*share[..., None]).sum(1))
    q[near] += (at+up*.0013-q[near])*smooth(.0125, .0078, hem[near])[:, None]
    n = even_normals(q, f)
    # It moves exactly as the skin right beneath it, so that neither comes through the other near an edge.
    tri, share, _, _ = skin.under(q, .1)
    # The throat and the arms are finer nets with joints of their own, so these come from the skin that is drawn.
    drawn_, own = seen_skin(it)
    tri, share, _, _ = drawn_.under(q, .1)
    g = four((own[drawn_.t[tri]]*share[..., None]).sum(1))
    # Between its edges the cloth is drawn tight and moves as a whole, not with every joint beneath it.
    far = smooth(.030, .070, hem)[:, None]
    up = surface_normals(q, f)
    g = four(g+(spread(q, up, g, .045)-g)*far)
    q = arm_room(it, q, f, g, hem)
    up = surface_normals(q, f)
    before = q.copy()
    q = ironed(it, q, f, hem)
    q = drawn_tight(it, q.copy(), f, hem)
    q = ironed(it, q, f, hem)
    print('  the form is pressed flat by at most %.1f mm' % (np.linalg.norm(q-before, axis=1).max()*1000))
    it.edge = lines, ups
    q = over_skin(it, q, f, g, hem)
    left = arm_depth(it, q, f, g, hem, 9)
    print('  afterwards at %d points, at %d of them less than 8 mm deep' % ((left > 0).sum(), ((left > 0) & (left < .008)).sum()))
    roundest(it, q, f, g, hem)
    n = even_normals(q, f)
    parts = [part('suit', 'swim', q, n, f, st, g, hem=hem, seam=seam_, tone=NAVY)]
    band = banded(it, lines, skin, (drawn_, own), .0072, .00205, NAVY)
    # Under the arms the skin folds and presses against the binding, which is a little fuller there.
    tri, share, _, _ = skin.under(band['p'], .05)
    up = unit((skin.n[skin.t[tri]]*share[..., None]).sum(1))
    band['p'] = band['p']+up*(.0011*smooth(.050, .022, by_armpit(it, band['p'])))[:, None]
    parts.append(band)
    np.savez(OWN/'suit-edge.npz', **{f'line{i}': x for i, x in enumerate(lines)}, **{f'up{i}': x for i, x in enumerate(ups)})
    save('suit', parts)


def line_up(skin, line):
    """The direction out of the skin along a line."""
    tri, share, _, _ = skin.under(line, .05)
    return unit(smoothed(unit((skin.n[skin.t[tri]]*share[..., None]).sum(1)), 6, True))


def banded(it, lines, skin, joints_, wide, high, tone, name='binding'):
    """An elastic band round openings. It lies on the skin and covers the edge of the cloth."""
    out = []
    form = np.array([(-.0002, -.0002), (-.0006, .45*high), (-.0001, .86*high), (.0011, high), (.30*wide, 1.06*high), (.62*wide, 1.04*high),
                     (wide-.0012, .96*high), (wide-.0002, .74*high), (wide+.0002, .30*high)])
    for line in lines:
        tri, share, _, at = skin.under(line, .05)
        up = unit((skin.n[skin.t[tri]]*share[..., None]).sum(1))
        up = unit(smoothed(up, 6, True))
        along = unit(np.roll(line, -1, 0)-np.roll(line, 1, 0))
        inwards = unit(np.cross(up, along))
        # Inwards is where the cloth is: loops run with the cloth to their left.
        g = line[:, None]+inwards[:, None]*form[None, :, :1]
        flat = g.reshape(-1, 3)
        tri, share, _, at = skin.under(flat, .05)
        w = follows(joints_[0], joints_[1], flat)
        at = at.reshape(g.shape)
        for _ in range(3):
            at = (np.roll(at, 1, 0)+2*at+np.roll(at, -1, 0))/4
        g = at+up[:, None]*form[None, :, 1:]
        q, n, t = net(np.concatenate([g, g[:1]]).transpose(1, 0, 2), None)
        rows = len(form)
        q = q.reshape(rows, -1, 3)
        ups = np.concatenate([up, up[:1]])
        c = np.cross(q[4, 1]-q[4, 0], q[5, 0]-q[4, 0])@ups[0]
        n = n.reshape(rows, -1, 3)
        if (n[4]*ups).sum() < 0:
            n, t = -n, t[:, ::-1]
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.concatenate([line, line[:1]]), axis=0), axis=1))]
        # It is sewn on: it takes its joints from the same places as the cloth and the skin.
        w = w.reshape(len(line), rows, 27)
        w = np.concatenate([w, w[:1]]).transpose(1, 0, 2).reshape(-1, 27)
        st = np.stack(np.broadcast_arrays(form[:, :1], far[None]), -1).reshape(-1, 2)
        hem = np.repeat(np.maximum(0, form[:, 0]), len(far))
        x = part(name, 'swim', q.reshape(-1, 3), n.reshape(-1, 3), t, st, w, hem=hem, seam=np.repeat(abs(wide-form[:, 0]), len(far)), tone=np.array(tone)*.92)
        x['n'] = even_normals(x['p'], x['t'])
        out.append(x)
    return joined(out)


# ---------------------------------------------------------------- Sara's blanket

WOOL = dict(wide=1.34, high=1.02, step=.0160, mass=.46, bend=7e-4, thick=.0062, grey=(.205, .210, .222), stripe=(.070, .078, .096))


def hung_wool(it, m, rows, cols):
    """Where the blanket hangs before it falls: as `openblanket` in cast.py. From the nape its edge crosses the top
    of her left shoulder and goes down behind the arm, so that the wrist is free."""
    person, k, joints, B = it.person, it.k, it.joints, it.B
    q = person.skinned(m, it.w, it.p)
    place = lambda b: (m[B[b]]@np.append(joints[b], 1))[:3]
    own = lambda *names: it.w[:, [B[n] for n in names]].sum(1)
    left = own('fore_l', 'twist_l', 'hand_l', 'fingers_l', 'tips_l')
    solid = tree(q, it.t[(left < .35)[it.t].all(1) & (own('head') < .5)[it.t].all(1)])
    neck, chest, hips = place('neck'), place('chest'), place('pelvis')
    elbow, elbow_, shoulder = place('fore_l')[2], place('fore_r')[2], place('upper_l')[2]
    bottom, nape = joints['calf_l'][2]+.17*k, neck[2]+.019*k
    middle = lambda z: np.column_stack([np.interp(z, [hips[2], chest[2], neck[2]], [x[0] for x in (hips, chest, neck)]), np.interp(z, [hips[2], chest[2], neck[2]], [hips[1], chest[1]-.01*k, neck[1]])])
    top = lambda x: nape-.022*k*smooth(1.2, 2.4, abs(x))
    right = lambda z: np.interp(z, [bottom, elbow-.10*k, elbow+.10*k, shoulder-.06*k, shoulder+.03*k, nape], [.52, .47, .43, .37, .42, .74])
    left_ = lambda z: np.interp(z, [bottom, elbow-.02*k, shoulder-.12*k, shoulder-.03*k, shoulder+.03*k, nape], [1.36, 1.52, 1.46, 1.24, 1.08, .95])

    def shape(angle, low):
        warp = angle+.35*np.sin(angle*1.7+.8)+.12*np.sin(angle*4.1)+.10*low*np.sin(angle*3+2)
        fold = .55*np.maximum(np.sin(warp*6.3+1.1), -.35)+.33*np.sin(warp*10.7+.3+1.5*low)+.18*np.sin(warp*17.+2.)
        return smooth(.10, .70, low)*k*.042*fold*(1-.5*smooth(.9, 1.5, angle))+.030*k*low, 0*angle
    g = person.hung(solid, middle, top, bottom, lambda z, u: left_(z) if u > 0 else right(z), rows, cols, .012*k, lambda x: 0*x, shape)
    # What each place hangs from: on the shoulders it moves as they do, below it follows the trunk.
    follow = it.w.copy()
    for s in 'rl':
        follow[:, B['upper_'+s]] += .5*own(*[b+'_'+s for b in ('fore', 'twist', 'hand', 'fingers', 'tips')])
        follow[:, 0] += .75*own(*[b+'_'+s for b in ('thigh', 'calf', 'foot', 'toes')])
        follow[:, B['thigh_'+s]] *= .25
        for b in ('fore', 'twist', 'hand', 'fingers', 'tips', 'calf', 'foot', 'toes'):
            follow[:, B[b+'_'+s]] = 0
    follow[:, 2] += follow[:, 3]+follow[:, 4]
    follow[:, 3:5] = 0
    follow[(q[:, 2] < shoulder-.10*k) & (own('upper_l')+left > .3)] = 0
    return g, q, solid, follow, dict(shoulder=shoulder, elbow=elbow_, k=k)


def joints_of(it, g, q, follow, at):
    """The joints that each point of the grid moves with."""
    rows, cols = g.shape[:2]
    gw = it.person.hanging(g, q, follow, .045*at['k']).reshape(rows, cols, -1)
    for j, u in enumerate(np.linspace(-1, 1, cols)):
        low = g[:, j, 2] < at['shoulder']-.10*at['k']+(at['elbow']-at['shoulder']+.08*at['k'])*(1-smooth(-.42, -.12, u))
        first = np.argmax(low)
        x = smooth(0, 1, np.linspace(0, 1, rows-first))[:, None]
        gw[first:, j] = gw[first, j]*(1-x)+gw[-1, j]*x
    return gw.reshape(-1, 27)


def cubic(x, at):
    """The four neighbours of each place on an even line and their shares, for a curve through all of them."""
    n = len(x)
    u = np.clip((at-x[0])/(x[1]-x[0]), 0, n-1-1e-9)
    i = u.astype(int)
    f = u-i
    w = np.stack([-.5*f+f*f-.5*f**3, 1-2.5*f*f+1.5*f**3, .5*f+2*f*f-1.5*f**3, -.5*f*f+.5*f**3], 1)
    return np.clip(np.stack([i-1, i, i+1, i+2], 1), 0, n-1), w


def resampled(g, xs, ys, x, y):
    """A grid of anything at other places: x along its columns, y down its rows."""
    i, a = cubic(xs, x)
    j, b = cubic(ys, y)
    h = (g[:, i]*a[None, :, :, None]).sum(2)
    return (h[j]*b[:, :, None, None]).sum(1)


def blanket(it):
    """A grey woollen blanket, left to fall from her shoulders in sara.hold, then given room for all her acts."""
    c, person = WOOL, it.person
    m = person.moment('sara.hold', 0)
    step = .024 if FAST else c['step']
    rows, cols = int(round(c['high']/step))+1, int(round(c['wide']/step))+1
    g, q, solid, follow, at = hung_wool(it, m, rows, cols)
    xs, ys = np.linspace(-c['wide']/2, c['wide']/2, cols), np.linspace(0, c['high'], rows)
    flat = np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2)
    i = np.arange(rows*cols).reshape(rows, cols)
    # Diagonals run both ways by turns, so that the wool has no grain.
    odd = (np.add.outer(np.arange(rows-1), np.arange(cols-1)) % 2).astype(bool).ravel()
    a, b, d, e = (x.ravel() for x in (i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]))
    f = np.where(odd[:, None, None], np.stack([np.stack([a, b, d], 1), np.stack([b, e, d], 1)], 1), np.stack([np.stack([a, b, e], 1), np.stack([a, e, d], 1)], 1)).reshape(-1, 3)
    p = g.reshape(-1, 3)
    away_ = (p[f].mean(1)-p.mean(0))*[1, 1, 0]
    n = np.cross(p[f[:, 1]]-p[f[:, 0]], p[f[:, 2]]-p[f[:, 0]])
    if (n*away_).sum() < 0:
        f = f[:, ::-1]
    wide = np.linalg.norm(np.diff(g, axis=1), axis=2).sum(1)
    print('wool', rows, 'x', cols, 'rows are %.2f to %.2f m wide before it falls' % (wide.min(), wide.max()))
    # Wool that has been worn wet round the shoulders has given way there: it is drawn together at the neck.
    eased = flat*np.column_stack([.68+.32*smooth(-.05, .24, flat[:, 1]), np.ones(len(flat))])
    cloth = Cloth(p, f, eased, f, c['mass'], c['bend'], stretch=4e-6)
    cloth.ready()
    # The head and the arm that is free do not carry it.
    keep = person.B
    arm = it.w[:, [keep[x+'_l'] for x in ('fore', 'twist', 'hand', 'fingers', 'tips')]].sum(1)
    body = Solid(q, it.t[(arm < .35)[it.t].all(1) & (it.w[:, 4] < .5)[it.t].all(1)])
    touch = Contact(body, np.arange(len(p)), .0065, rub=.9)
    folds = Apart(np.arange(len(p)), rings(cloth.e, len(p), 2), step*.95)
    high = np.repeat(ys, cols)
    # Rough wool clings to wet shoulders. It is held there, and at the edge that she has drawn back.
    hold = np.maximum(.10*(1-smooth(.03, .16, high)), .03*(1-smooth(.10, .40, high)))[:, None]
    start = p.copy()

    def held(x, was, dt):
        x += (start-x)*hold*.3
    dt, every = 1/700, 14
    begun = time.time()
    for count, gravity, drag in ((250, 0, 25), (900, 9.8, 4), (900, 9.8, 5), (500, 9.8, 14)):
        for _ in range((count if not FAST else count//2)//every):
            touch.look(cloth.p)
            folds.look(cloth.p)
            for _ in range(every):
                cloth.step(dt, gravity, drag, [held, folds, touch])
        l = np.linalg.norm(cloth.p[cloth.e[:, 0]]-cloth.p[cloth.e[:, 1]], axis=1)/cloth.long
        print('  %5.1f s, moves %.3f m/s, threads %.3f..%.3f' % (time.time()-begun, np.linalg.norm(cloth.v, axis=1).mean(), *np.quantile(l, [.01, .99])), flush=True)
    p = calmed(cloth.p.copy(), f, 3)
    np.savez(OWN/'wool-hung.npz', p=p, f=f, xs=xs, ys=ys, m=m)
    wool_finish(it)


def wool_finish(it):
    """From the fallen cloth to a blanket with two sides, an edge and joints."""
    c, person = WOOL, it.person
    d = np.load(OWN/'wool-hung.npz')
    p, f, xs, ys, m = (d[x] for x in ('p', 'f', 'xs', 'ys', 'm'))
    rows, cols = len(ys), len(xs)
    _, q, _, follow, at = hung_wool(it, m, 6, 7)
    gw = joints_of(it, p.reshape(rows, cols, 3), q, follow, at)
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    gw = four(person.relax(e, gw, 60))
    # Where the edge is drawn over her left shoulder the wool is thick enough not to crumple.
    X, Y = np.meshgrid(xs, ys)
    corner = np.maximum(smooth(.22, .10, np.hypot(xs[-1]-X, (Y-.05)*.8)), smooth(.16, .06, np.hypot(X-xs[0], Y))).ravel()[:, None]
    p = p+(person.relax(e, p, 14)-p)*corner
    rest = person.back(p, gw, m)
    rim = np.r_[np.arange(cols), np.arange(1, rows)*cols+cols-1, (rows-1)*cols+np.arange(cols-2, -1, -1), np.arange(rows-2, 0, -1)*cols]
    ring = np.column_stack([rim, np.roll(rim, -1)])
    poses = person.through([a for _, a in ACTS[it.name]], it.joints)
    # Her right hand lies on the chest within the wool, the left one is outside: both may go where they like.
    hand = it.w[:, limbs(person, 'hand', 'fingers', 'tips')].sum(1)+it.w[:, [it.B[x+'_l'] for x in ('fore', 'twist')]].sum(1)
    skin = it.t[(hand[it.t] < .5).all(1) & (it.w[it.t][:, :, 4] < .5).all(1)]
    rest = person.roomy(rest, gw, f, it.p, skin, it.w, [m]+poses, np.full(len(p), .0075), ring, rounds=8)
    # What had to give way is evened out, and the edge drawn into one curve again.
    inner = np.setdiff1d(np.arange(len(p)), rim)
    rest = person.relax(ring, rest, 45, .5, fixed=inner)
    rest = calmed(person.relax(e, rest, 2, .5, fixed=rim), f, 4)
    rest = rest+(person.relax(e, rest, 5)-rest)*corner
    # A finer net, with lines where the edge is bound and where the stripes are.
    W, H = c['wide'], c['high']
    edge = [0, .0022, .0085, .0120, .0132, .0144]
    line = [.070, .0712, .108, .1092]
    x = np.r_[edge, np.arange(.027, .07-.004, .0125), line[:2], .083, .0955, line[2:]]
    x = np.r_[x, np.linspace(.1092, W/2, int(round((W/2-.1092)/.0128))+1)[1:]]
    x = np.r_[-W/2+x, (W/2-x)[::-1][1:]]
    y = np.r_[edge, np.linspace(.0144, H-.0144, int(round((H-.0288)/.0130))+1)[1:-1], H-np.array(edge)[::-1]]
    fine_ = resampled(np.concatenate([rest, gw], 1).reshape(rows, cols, -1), xs, ys, x, y)
    r, k = len(y), len(x)
    P, w = fine_[..., :3].reshape(-1, 3), np.maximum(0, fine_[..., 3:].reshape(-1, 27))
    i = np.arange(r*k).reshape(r, k)
    odd = (np.add.outer(np.arange(r-1), np.arange(k-1)) % 2).astype(bool).ravel()
    a, b, u, v = (z.ravel() for z in (i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]))
    t = np.where(odd[:, None, None], np.stack([np.stack([a, b, u], 1), np.stack([b, v, u], 1)], 1), np.stack([np.stack([a, b, v], 1), np.stack([a, v, u], 1)], 1)).reshape(-1, 3)
    X, Y = np.meshgrid(x, y)
    X, Y = X.ravel(), Y.ravel()
    # The outside is where the fallen cloth had it.
    turn_ = lambda q, x: np.linalg.det(np.array([q[x[1]]-q[x[0]], q[x[2]]-q[x[0]]]))
    if turn_(np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2), f[0])*turn_(np.column_stack([X, Y]), t[0]) < 0:
        t = t[:, ::-1]
    hem = np.minimum(np.minimum(X+W/2, W/2-X), np.minimum(Y, H-Y))
    n = even_normals(P, t)
    # The bound edge is a little thicker, with a dent where the thread draws it in.
    P = P+n*(.0009*smooth(.0132, .0110, hem)-.0007*np.exp(-((hem-.0137)/.0012)**2))[:, None]
    n = even_normals(P, t)
    side = W/2-abs(X)
    dark = smooth(.070, .0712, side)*smooth(.1092, .108, side)
    tone = np.array(c['grey'])*(1-dark)[:, None]+np.array(c['stripe'])*dark[:, None]
    tone = np.where((hem < .0126)[:, None], np.array(c['grey'])*.42, tone)
    tone = worn(tone, np.column_stack([X, Y]), np.full(len(P), .08), 5, edge=0, patch=.05)
    whole = part('blanket', 'fleece', P, n, t, np.column_stack([X, Y]), w/w.sum(1, keepdims=True), hem=hem, seam=abs(hem-.0132), tone=tone)
    # In a tight fold the inner side has less room than the wool is thick. There it comes closer.
    e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
    short = person.relax(e, n, 5)
    short = short*np.minimum(1, np.maximum(.35, 1-1.6*(1-np.linalg.norm(short, axis=1))))[:, None]
    whole = rimmed(dict(whole, n=short), c['thick'], back='all', round_=.45)
    whole['n'] = unit(whole['n'])
    whole['n'][:len(n)] = n
    whole['part'] = 'openblanket'
    save('blanket', [whole])


# ---------------------------------------------------------------- the watch

BLACK, STEEL = (.0135, .0140, .0150), (.46, .47, .48)


def lathe(name, kind, profile, sides, F, at, tone, w, wave=None):
    """A turned piece: pairs of radius and height along the third axis of F. `wave` changes the radius round it."""
    a = np.linspace(0, 2*np.pi, sides, endpoint=False)
    prof = np.asarray(profile, float)
    r = prof[:, :1]*(1+(wave(a)[None]*(prof[:, 2:3] if prof.shape[1] > 2 else 1) if wave else 0))
    g = np.stack([r*np.sin(a), r*np.cos(a), np.repeat(prof[:, 1:2], sides, 1)], -1)@F.T+at
    p, n, t = net(g, None, True)
    mid = at+np.outer(prof[:, 1], F[:, 2])
    out = (g-mid[:, None])+F[:, 2]*np.where(np.gradient(prof[:, 0]) < 0, .02, 0)[:, None, None]
    if (n.reshape(g.shape)*out).sum() < 0:
        n, t = -n, t[:, ::-1]
    return part(name, kind, p, n, t, np.column_stack([np.tile(a, len(prof))*.02, np.repeat(prof[:, 1], sides)]), w, tone=tone)


def sharp(x, angle=.6):
    """A hard piece: its faces meet in edges where they turn by more than an angle."""
    p, t = x['p'], x['t']
    face = unit(np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]]))
    g = same_place(p)
    around = [[] for _ in range(g.max()+1)]
    for i, row in enumerate(g[t].tolist()):
        for v in row:
            around[v].append(i)
    area = np.linalg.norm(np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]]), axis=1)
    n = np.zeros((len(t), 3, 3))
    for i, row in enumerate(g[t].tolist()):
        for k, v in enumerate(row):
            own = [j for j in around[v] if face[j]@face[i] > math.cos(angle)]
            n[i, k] = (face[own]*area[own, None]).sum(0)
    ids = t.ravel()
    q = np.column_stack([np.round(p[ids]*1e6), np.round(unit(n.reshape(-1, 3))*200)])
    _, first, back = np.unique(q, axis=0, return_index=True, return_inverse=True)
    return dict(x, **{k: x[k][ids[first]] for k in FIELDS if k != 'n'}, n=unit(n.reshape(-1, 3))[first], t=back.reshape(-1, 3))


def slab(name, kind, outline, low, high, F, at, tone, w, bevel=.0002):
    """A flat piece with an outline, from low to high along the third axis of F."""
    o = np.asarray(outline, float)
    c = o.mean(0)
    rows = [(1, low), (1, high-bevel), (1-bevel/np.linalg.norm(o-c, axis=1).mean(), high)]
    g = np.array([np.column_stack([c+(o-c)*s, np.full(len(o), z)]) for s, z in rows])@F.T+at
    p, n, t = net(g, None, True)
    if (n.reshape(g.shape)[0]*(g[0]-g[0].mean(0))).sum() < 0:
        t, n = t[:, ::-1], -n
    k, m = len(p), len(o)
    p = np.concatenate([p, (g[-1].mean(0))[None]])
    lid = np.array([[k-m+i, k-m+(i+1) % m, k] for i in range(m)])
    if np.cross(p[lid[0, 1]]-p[lid[0, 0]], p[lid[0, 2]]-p[lid[0, 0]])@F[:, 2] < 0:
        lid = lid[:, ::-1]
    t = np.concatenate([t, lid])
    return sharp(part(name, kind, p, even_normals(p, t), t, p[:, :2]*0, w, tone=tone))


def watch(it):
    """A plain sports watch on the outside of the left wrist: steel, black rubber, a pale dial. It is made twice, with the
    strap closed, and with it hanging open until somebody closes it. Everything stands where cast.py had it."""
    person, joints, B, k = it.person, it.joints, it.B, it.k
    a, b = joints['fore_l'], joints['hand_l']
    d = unit(b-a)
    palm = joints['palm_l']
    palm = unit(palm-palm@d*d)
    side = np.cross(d, palm)
    z = np.linalg.norm(b-a)-.026*k
    own = it.w[:, [B[x+'_l'] for x in ('fore', 'twist', 'hand')]].sum(1) > .5
    solid = it.tree(own)
    turns = np.linspace(0, 2*np.pi, 96, endpoint=False)
    r = np.zeros((5, 96))
    for i, dz in enumerate((-.010, -.005, 0, .005, .010)):
        for j, x in enumerate(turns):
            e = -math.cos(x)*palm+math.sin(x)*side
            h = solid.ray_cast(Vector(a+d*(z+dz)+e*.09), Vector(-e), .09)[0]
            r[i, j] = np.linalg.norm(np.array(h)-a-d*(z+dz)) if h else .025
    r = r.max(0)
    for _ in range(6):
        r = np.maximum(r, (np.roll(r, 1)+np.roll(r, -1))/2)
    for _ in range(12):
        r = np.maximum(r, (np.roll(r, 1)+2*r+np.roll(r, -1))/4)
    w = np.zeros(27)
    # It goes with the forearm, as the skin does there, and only a little with the hand.
    w[B['twist_l']], w[B['hand_l']] = .90, .10
    reach = lambda x: np.interp(np.asarray(x) % (2*np.pi), np.r_[turns, 2*np.pi], np.r_[r, r[0]])

    def at(x, lift, dz):
        """A place round the wrist. Zero is its back, where the case sits, half a turn is its inside."""
        x = np.asarray(x, float)
        out = -np.cos(x)[..., None]*palm+np.sin(x)[..., None]*side
        return a+d*(z+np.asarray(dz))[..., None]+(reach(x)+lift)[..., None]*out
    n = -palm
    F = np.column_stack([side, d, n])
    c = at(np.zeros(()), np.zeros(()), np.zeros(()))+n*.0009

    def body(x):
        x['part'] = where
        return x
    out = []
    for where in ('watch', 'unfastened'):
        closed = where == 'watch'
        # The case: a rounded steel body, a black ring with notches, a crown and two buttons.
        steel = [lathe(where, 'metal', [(.0120, -.0012), (.0168, -.0010), (.0186, .0002), (.0194, .0018), (.0195, .0044), (.0190, .0060), (.0182, .0066)], 56, F, c, STEEL, w)]
        rubber = [lathe(where, 'rubber', [(.0184, .0064, 0), (.0189, .0068, 1), (.0189, .0086, 1), (.0183, .0092, .4), (.0166, .0094, 0), (.0160, .0090, 0), (.0159, .0079, 0)], 120, F, c, BLACK, w,
                        wave=lambda x: .016*np.sign(np.sin(x*30))*.5)]
        rubber[0] = sharp(rubber[0], .5)
        steel.append(lathe(where, 'metal', [(.0001, .0), (.0020, .0), (.0026, .0005), (.0026, .0026), (.0021, .0031), (.0001, .0032)], 20, np.column_stack([d, n, side]), c+side*.0192+n*.0032, STEEL, w,
                           wave=lambda x: .10*np.sin(x*10)))
        for y in (-1, 1):
            angle = y*.62
            o = side*math.cos(angle)+d*math.sin(angle)
            steel.append(lathe(where, 'metal', [(.0001, .0), (.0013, .0), (.0013, .0012), (.0018, .0013), (.0018, .0024), (.0014, .0028), (.0001, .0028)], 14, np.column_stack([unit(np.cross(n, o)), n, o]), c+o*.0190+n*.0034, STEEL, w))
        # Four horns hold the strap, with a bar between each pair.
        for s in (-1, 1):
            for y in (-1, 1):
                q = np.array([[s*.0125, y*.0112], [s*.0235, y*.0112], [s*.0240, y*.0118], [s*.0240, y*.0136], [s*.0225, y*.0146], [s*.0125, y*.0146]])
                horn = slab(where, 'metal', q[::1 if s*y > 0 else -1], .0002, .0046, F, c, STEEL, w, .0006)
                # They bend down towards the wrist.
                far = np.maximum(0, abs((horn['p']-c)@side)-.0165)
                horn['p'] = horn['p']-n*(far**1.35*2.0)[:, None]
                steel.append(sharp(horn, .7))
        # The dial with its hours and hands: a quarter to eight.
        print_ = [part(where, 'print', *disc(c+n*.0076, n, side, .0161, 48), (0, 0), w, tone=(.62, .615, .585))]

        def mark(x, y, wide, long, turn_, tone=(.018, .019, .021), up=.0078):
            u = np.array([math.sin(turn_), math.cos(turn_)])
            v = np.array([u[1], -u[0]])
            q = np.array([[x, y]+v*i*wide/2+u*j*long/2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])@F[:, :2].T+c+n*up
            t = np.array([[0, 1, 2], [0, 2, 3]])
            if np.cross(q[1]-q[0], q[2]-q[0])@n < 0:
                t = t[:, ::-1]
            print_.append(part(where, 'print', q, np.tile(n, (4, 1)), t, (0, 0), w, tone=tone))
        for i in range(60):
            big = i % 5 == 0
            long = .0030 if i % 15 == 0 else .0022 if big else .0010
            rad = .0148-long/2
            mark(rad*math.sin(i*math.pi/30), rad*math.cos(i*math.pi/30), (.0013 if i % 15 == 0 else .0009) if big else .00028, long, i*math.pi/30)
        for turn_, long, wide, up in ((math.radians(232.5), .0078, .0016, .0080), (math.radians(270), .0120, .0012, .0082), (math.radians(96), .0125, .00035, .0084)):
            mark(math.sin(turn_)*long*.40, math.cos(turn_)*long*.40, wide, long*1.2, turn_, up=up, tone=(.30, .035, .02) if wide < .0005 else (.018, .019, .021))
        print_.append(part(where, 'print', *disc(c+n*.0086, n, side, .0011, 12), (0, 0), w, tone=(.02, .02, .022)))
        # Marks on the black ring.
        for i in range(12):
            x = i*math.pi/6
            mark(.01745*math.sin(x), .01745*math.cos(x), .0010 if i else .0020, .0014 if i % 3 else .0019, x, tone=(.55, .55, .53), up=.00955)
        glass = [lathe(where, 'glass', [(.0160, .0089), (.0156, .0094), (.0120, .0098), (.0060, .0100), (.0002, .01005)], 40, F, c, (.03, .03, .03), w)]
        # The strap: rubber, thicker at the case, with holes in one half and a buckle on the other.
        for s, stop in ((1, math.pi+(.62 if closed else -.10)), (-1, math.pi-(.05 if closed else .42))):
            first = .60
            line = np.linspace(first, stop, 58)
            free = np.maximum(0, line-(math.pi-1.25))*(0 if closed else 1)
            over = (.0030 if s > 0 and closed else 0)*smooth(math.pi-.62, math.pi-.22, line)
            lift = .0008+over+.020*free**1.6+.0022*smooth(first+.35, first, line)
            half = np.interp(line, [first, 1.2, math.pi], [.0108, .0098, .0089])
            if s > 0:
                # The loose end is round.
                left = (stop-line)*.027
                half = half*np.sqrt(np.clip(1-np.clip(1-left/.0085, 0, 1)**2, .02, 1))
            thick = np.interp(line, [first, 1.0, math.pi], [.0036, .0026, .0022])
            form = [(-1, .22), (-.97, .80), (-.88, 1.), (-.62, .92), (0, .90), (.62, .92), (.88, 1.), (.97, .80), (1, .22), (.94, 0), (0, 0), (-.94, 0)]
            g = np.array([[at(s*x, l+e*th, q*h) for q, e in form] for x, l, h, th in zip(line, lift, half, thick)])
            p, nn, t = net(g, None, True)
            mid = np.repeat(at(s*line, lift+thick*.5, 0*line), len(form), 0)
            if (nn*(p-mid)).sum() < 0:
                nn, t = -nn, t[:, ::-1]
            far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g[:, 4], axis=0), axis=1))]
            x_ = part(where, 'rubber', p, nn, t, np.column_stack([np.tile([f_[0] for f_ in form], len(line))*np.repeat(half, len(form)), np.repeat(far, len(form))]), w, tone=BLACK)
            ends = []
            for i, sign in ((0, -1), (len(line)-1, 1)):
                q = g[i]
                o = (g[1, 4]-g[0, 4]) if i == 0 else (g[-1, 4]-g[-2, 4])
                tt = np.array([[0, j, j+1] for j in range(1, len(form)-1)])
                if np.cross(q[2]-q[0], q[5]-q[0])@(o*sign) < 0:
                    tt = tt[:, ::-1]
                ends.append(part(where, 'rubber', q, np.tile(unit(o*sign), (len(q), 1)), tt, (0, 0), w, tone=BLACK))
            rubber.append(joined([x_]+ends))
            if s > 0:
                # Holes, 6 mm apart.
                for i in range(9):
                    x = stop-.42-i*.215
                    if x < 1.35:
                        break
                    l, th = np.interp(x, line, lift), np.interp(x, line, thick)
                    e = unit(-math.cos(s*x)*palm+math.sin(s*x)*side)
                    around = unit(np.cross(d, e))
                    rubber.append(part(where, 'rubber', *disc(at(np.array(s*x), np.array(l+th*.90+.00012), np.array(0.)), e, around, .0011, 10, 1.35), (0, 0), w, tone=(.0015, .0015, .0016)))
        # The buckle: a steel frame and its pin, and a loop that holds the end of the strap.
        x = -(math.pi-(.05 if closed else .42))
        free = max(0, -x-(math.pi-1.25))*(0 if closed else 1)
        l = .0008+.020*free**1.6
        q = [(-1, -1), (-.2, -1.08), (.7, -1.05), (1.15, -.8), (1.2, 0), (1.15, .8), (.7, 1.05), (-.2, 1.08), (-1, 1), (-1.05, 0)]
        ring = np.array([at(np.array(x-u*.0072/.027), np.array(l+.0014+.0022*(u > 0)*closed), np.array(v*.0116)) for u, v in q])
        ring = spaced(smoothed(spaced(np.concatenate([ring, ring[:1]]), 40)[:-1], 2, True), 39)
        steel.append(tube(where, 'metal', np.concatenate([ring, ring[:1]]), .00115, 8, STEEL, w))
        pin = np.array([at(np.array(x-u*.0072/.027), np.array(l+h), np.array(0.)) for u, h in ((-1.05, .0014), (-.3, .0030 if closed else .0024), (.5, .0050 if closed else .0026), (1.15, .0052 if closed else .0028))])
        steel.append(tube(where, 'metal', spaced(smoothed(spaced(pin, 12), 2), 8), .0008, 7, STEEL, w))
        x = -(math.pi-(.05 if closed else .42)-.42)
        free = max(0, -x-(math.pi-1.25))*(0 if closed else 1)
        l = .0008+.020*free**1.6
        h = .0062 if closed else .0036
        q = [(-1.02, -.0006), (-1.06, h*.5), (-.98, h), (0, h+.0002), (.98, h), (1.06, h*.5), (1.02, -.0006), (0, -.0010)]
        ring = np.array([at(np.array(x), np.array(l+e), np.array(v*.0098)) for v, e in q])
        along = unit(at(np.array(x+.01), np.array(l), np.array(0.))-at(np.array(x-.01), np.array(l), np.array(0.)))
        ring = spaced(smoothed(spaced(np.concatenate([ring, ring[:1]]), 32)[:-1], 1, True), 31)
        g = np.array([ring+along*u for u in (-.0024, -.0022, .0022, .0024)])
        up = unit(ring-ring.mean(0)-((ring-ring.mean(0))@along)[:, None]*along)
        g[1:3] += up*.0007
        p, nn, t = net(g, up[None]*np.array([0, 1, 1, 0])[:, None, None], True)
        rubber.append(part(where, 'rubber', p, nn, t, (0, 0), w, tone=BLACK))
        out += [body(joined(steel, where, 'metal')), body(joined(rubber, where, 'rubber')), body(joined(print_, where, 'print')), body(joined(glass, where, 'glass'))]
    save('watch', out)


def disc(at, out, side, radius, sides, high=1.):
    a = np.linspace(0, 2*np.pi, sides, endpoint=False)
    up = np.cross(out, side)
    p = np.concatenate([[at], at+radius*(np.cos(a)[:, None]*side+np.sin(a)[:, None]*up*high)])
    return p, np.tile(out, (len(p), 1)), np.array([[0, 1+i, 1+(i+1) % sides] for i in range(sides)])


def tube(name, kind, line, radius, sides, tone, w, hem=.08):
    """A round cord or wire along a line. `w` is one row of joints or one for each place on the line."""
    along = unit(np.gradient(line, axis=0))
    if np.linalg.norm(line[0]-line[-1]) < 1e-9:
        along[0] = along[-1] = unit(line[1]-line[-2])
    side = np.zeros_like(line)
    side[0] = unit(np.cross(along[0], [.21, .13, .97]))
    for i in range(1, len(line)):
        side[i] = unit(side[i-1]-along[i]*(side[i-1]@along[i]))
    up = np.cross(along, side)
    a = np.linspace(0, 2*np.pi, sides, endpoint=False)
    off = np.cos(a)[None, :, None]*side[:, None]+np.sin(a)[None, :, None]*up[:, None]
    r = np.broadcast_to(radius, len(line))[:, None, None]
    p, n, t = net(line[:, None]+off*r, off, True)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    st = np.column_stack([np.tile(a*np.mean(radius), len(line)), np.repeat(far, sides)])
    return part(name, kind, p, off.reshape(-1, 3), t, st, np.repeat(w, sides, 0) if np.ndim(w) == 2 else w, hem=hem, tone=tone)


# ---------------------------------------------------------------- the men's swimming shorts

# top is the height of the waistband's upper edge at y = 0 and how much it rises towards the back, low is where the legs
# end. front and back are the widths of a half piece, inner how far the crotch reaches in from the middle in front and behind.
SHORTS = dict(
    johan=dict(top=(1.046, .10), low=.655, front=.268, back=.288, inner=(.050, .088), wide=.006, colour=(.330, .062, .026), sit=('johan.bench', 1.), share=.10, axis=(-.034, .180, .128)),
    anders=dict(top=(.992, .10), low=.622, front=.300, back=.305, inner=(.052, .088), wide=.004, colour=(.170, .255, .370), sit=('anders.bench', 1.), share=.10, axis=(-.052, .210, .172)))
BAND = .034


def waistline(it, solid, high, n=240):
    """A line round the waist on the skin, a height below the upper edge of the band. It begins in the middle in front."""
    c = SHORTS[it.name]
    a = np.linspace(0, 2*np.pi, n, endpoint=False)
    cy = c['axis'][0]
    out = []
    for x in a:
        d = np.array([math.sin(x), -math.cos(x), 0])
        z = c['top'][0]-high
        for _ in range(3):
            h = solid.tree.ray_cast(Vector(np.array([0, cy, z])+d*.5), Vector(-d), .6)[0]
            z = c['top'][0]-high+c['top'][1]*h[1]
        out.append(h[:])
    line = np.array(out)
    # Elastic spans hollows and is even.
    for _ in range(10):
        r = np.linalg.norm(line[:, :2]-[0, cy], axis=1)
        r2 = np.maximum(r, (np.roll(r, 5)+np.roll(r, -5))/2)
        line[:, :2] = [0, cy]+(line[:, :2]-[0, cy])*(r2/r)[:, None]
    return smoothed(line, 14, True)


def shorts_pattern(it, step):
    """Two fronts and two backs. x runs to his left and v down from the waist."""
    c = SHORTS[it.name]
    crotch = it.p[(abs(it.p[:, 0]) < .006) & (it.p[:, 2] < it.joints['thigh_l'][2]+.02), 2].min()
    high = c['top'][0]-BAND+.012
    C, L = high-crotch+.022, high-c['low']
    counts, pieces = {}, []
    for s, n in ((1, 'l'), (-1, 'r')):
        m = np.array([s, 1])
        for what, W, inner, up in (('front', c['front'], c['inner'][0], .012), ('back', c['back'], c['inner'][1], -.014)):
            side = np.array([[W, 0], [W+.002, C], [W+c['wide'], L]])
            curve = np.concatenate([[[0, up]], bezier((0, C*.50), (0, C*.86), (-inner*.35, C), (-inner, C))])
            leg = np.array([[-inner, C], [-inner*.86, L]])
            top = bezier((0, up), (W*.4, up), (W*.7, 0), (W, 0), 20)
            pieces.append(Piece(what+'_'+n, [('waist_'+what+'_'+n, top*m, False), ('side_'+n, side*m, False), ('hem_'+what+'_'+n, np.array([side[-1], leg[-1]])*m, False),
                                             ('in_'+n, leg*m, True), ('middle_'+what, curve*m, True)], counts, step))
    return pieces, dict(C=C, L=L, high=high)


def shorts_placed(it, pattern, form):
    c, joints = SHORTS[it.name], it.joints
    cy, A, B = c['axis']

    def at(q, name):
        front, s = name.startswith('front'), 1 if name.endswith('l') else -1
        W, inner = (c['front'], c['inner'][0]) if front else (c['back'], c['inner'][1])
        x, z = q[:, 0]*s, form['high']-q[:, 1]+(0 if front else .01)
        a = x/W*np.pi/2
        way = -1 if front else 1
        round_ = np.column_stack([A*np.sin(a), cy+way*B*np.cos(a), z])
        down = np.clip((joints['thigh_l'][2]-z)/(joints['thigh_l'][2]-joints['calf_l'][2]), 0, 1)
        hx, hy = np.interp(down, [0, .35, 1], [.108, .121, .150])*it.k/1.05, -.033
        R = (c['front']+c['back']+sum(c['inner']))/(2*np.pi)
        t = np.clip((x+inner)/(W+inner), 0, 1)*np.pi
        leg = np.column_stack([np.maximum(hx-R*np.cos(t), .004), hy+way*R*np.sin(t), z])
        b = smooth(form['C']*.45, form['C']*1.02, q[:, 1])[:, None]
        p = round_*(1-b)+leg*b
        return p*[s, 1, 1]
    return [lambda q, name=x.name: at(q, name) for x in pattern]


def shorts_out(it, sewn):
    """Turn every triangle so that it is seen from outside."""
    c = sewn.p[sewn.t].mean(1)
    n = np.cross(sewn.p[sewn.t[:, 1]]-sewn.p[sewn.t[:, 0]], sewn.p[sewn.t[:, 2]]-sewn.p[sewn.t[:, 0]])
    for i, x in enumerate(sewn.pieces):
        on = sewn.piece == i
        if (n[on][:, 1]*(-1 if x.name.startswith('front') else 1)).sum() < 0:
            sewn.t[on] = sewn.t[on][:, ::-1]
            sewn.corner[on] = sewn.corner[on][:, ::-1]


def waist_ring(sewn):
    """The points of the upper edge from the middle in front over his left side and round, and how far along each is."""
    ring, far = [], [0.]
    for name, back in (('waist_front_l', 0), ('waist_back_l', 1), ('waist_back_r', 0), ('waist_front_r', 1)):
        ids = sewn.seams[name][0]
        x = sewn.pieces[[y.name for y in sewn.pieces].index(name[6:])]
        q = x.q[next(i for side, i in x.sides if side == name)]
        d = np.linalg.norm(np.diff(q, axis=0), axis=1)
        if back:
            ids, d = ids[::-1], d[::-1]
        ring += ids[:-1].tolist()
        far += (far[-1]+np.cumsum(d)).tolist()
    far = np.array(far)
    return np.array(ring), far[:-1]/far[-1]


def on_ring(line, share):
    """Places along a closed line."""
    c = np.concatenate([line, line[:1]])
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    return np.column_stack([np.interp(np.asarray(share) % 1*far[-1], far, x) for x in c.T])


def shorts(it):
    """The shorts are sewn from four pieces, gathered at the waist, sat in, and left to hang while he stands with his
    hips a little bent. Then follow band, cord, hems and pockets."""
    person, c = it.person, SHORTS[it.name]
    eye = np.tile(np.eye(3), (27, 1, 1))
    sit = person.moment(*c['sit'])[:, :3, :3]
    pose = lambda s: between(person, eye, sit, s)
    lower = it.t[(it.arm[it.t] < .5).all(1)]
    rest = Solid(it.p, it.t[(it.arm[it.t] < .5).all(1) & (it.p[it.t][:, :, 2] > .4).any(1)])
    line = waistline(it, rest, BAND-.012)
    near = rest.under(line, .2)
    line_w = (it.w[rest.t[near[0]]]*near[1][..., None]).sum(1)
    state, clock = None, time.time()
    for step in ((.018,) if FAST else (.018, .0095)):
        pattern, form = shorts_pattern(it, step)
        sewn = Sewn(pattern, shorts_placed(it, pattern, form))
        shorts_out(it, sewn)
        first = state is None
        if not first:
            sewn.p = finer(*state, sewn)
        ring, share = waist_ring(sewn)
        cloth = Cloth(sewn.p, sewn.t, sewn.flat, sewn.corner, .135, 2.6e-5)
        # The hem is doubled.
        cloth.ready()
        print('shorts', sewn.n, 'points', len(sewn.t), 'triangles, crotch %.3f long %.3f' % (form['C'], form['L']), flush=True)
        body = Contact(None, np.arange(sewn.n), .0040, rub=.6)
        folds = Apart(np.arange(sewn.n), rings(cloth.e, sewn.n, 2), step*.75)
        target = [None]

        def held(x, was, dt):
            x[ring] += (target[0]-x[ring])*.3
        dt, every = (1/700, 12) if step > .012 else (1/1100, 16)
        u = c['share']
        phases = [(500, 0, 0, 0, 9), (800, 0, 1, 9.8, 3), (400, 1, 1, 9.8, 4), (700, 1, u, 9.8, 3), (400, u, u, 9.8, 8)] if first else [(900, u, u, 9.8, 3), (500, u, u, 9.8, 12)]
        for count, a, b, gravity, drag in phases:
            looks = count//every
            for i in range(looks):
                if a != b or i == 0:
                    m0, m1 = (pose(a+(b-a)*smooth(0, 1, (i+d)/looks)) for d in (0, 1))
                    p0, p1 = (person.skinned(m, it.w, it.p) for m in (m0, m1))
                    body.solid = Solid(p0, rest.t)
                    target[0] = on_ring(person.skinned(m0, line_w, line), share)
                body.look(cloth.p, p1 if a != b else None, every)
                contacts = [held, body]
                if count != 500 or not first:
                    folds.look(cloth.p)
                    contacts = [held, folds, body]
                for _ in range(every):
                    cloth.step(dt, gravity, drag, contacts)
            l = np.linalg.norm(cloth.p[cloth.e[:, 0]]-cloth.p[cloth.e[:, 1]], axis=1)/cloth.long
            print('  %5.1f s, moves %.3f m/s, threads %.3f..%.3f' % (time.time()-clock, np.linalg.norm(cloth.v, axis=1).mean(), *np.quantile(l, [.01, .99])), flush=True)
        assert np.isfinite(cloth.p).all()
        state = sewn, cloth.p.copy()
    np.savez(OWN/'shorts-hung.npz', p=state[1], step=step)
    shorts_finish(it)


def shorts_finish(it):
    person, c, B = it.person, SHORTS[it.name], it.B
    d = np.load(OWN/'shorts-hung.npz')
    pattern, form = shorts_pattern(it, float(d['step']))
    sewn = Sewn(pattern, shorts_placed(it, pattern, form))
    shorts_out(it, sewn)
    p = calmed(d['p'].copy(), sewn.t, 3)
    eye = np.tile(np.eye(3), (27, 1, 1))
    m = between(person, eye, person.moment(*c['sit'])[:, :3, :3], c['share'])
    low = it.t[(it.arm[it.t] < .5).all(1)]
    skin = Solid(person.skinned(m, it.w, it.p), low)
    e, _ = person_edges(sewn.t)
    # Each leg of the shorts goes with its own leg.
    w = np.zeros((sewn.n, 27))
    size = np.zeros((sewn.n, 1))
    for n, s in (('l', 1), ('r', -1)):
        ids = np.unique(np.concatenate([sewn.of('front_'+n), sewn.of('back_'+n)]))
        own = low[(it.p[low][:, :, 0]*s > -.004).all(1)]
        w[ids] += follows(Solid(skin.p, own), it.w, p[ids])
        size[ids] += 1
    w = four(person.relax(e, w/size, 14))
    poses = [x for _, x in it.poses(4)]
    p = roomy(person, p, sewn.t, w, m, [(it.p, it.w, low)], poses, .0025, rounds=4, most=.006, reach=.010)
    p = person.back(p, w, m)
    p = calmed(p, sewn.t, 2)
    # The upper edge is sewn into the band all the way round, and the cloth just beneath it starts there.
    ring, share = waist_ring(sewn)
    # Each place goes to the nearest place on the band, so that pockets and side seams stay straight.
    edge_ = waistline(it, Solid(it.p, low), BAND-.012)
    fine_ = on_ring(edge_, np.arange(1680)/1680)
    share = np.array([((fine_-v)**2).sum(1).argmin() for v in p[ring]])/1680
    line = on_ring(edge_, share)
    up = unit(np.column_stack([line[:, 0], line[:, 1]-c['axis'][0], 0*line[:, 0]]))
    move = line+up*.0020-p[ring]
    order = KDTree(len(ring))
    for i, v in enumerate(p[ring].tolist()):
        order.insert(v, i)
    order.balance()
    # Band and cloth are sewn together, so near the band the cloth has the joints of the band. The band is one ring of
    # elastic: its joints change slowly round the waist.
    cols = 420
    round_ = follows(Solid(it.p, low), it.w, on_ring(waistline(it, Solid(it.p, low), BAND*.5), np.arange(cols)/cols))
    for _ in range(30):
        round_ = (np.roll(round_, 1, 0)+2*round_+np.roll(round_, -1, 0))/4
    from_band = np.zeros(sewn.n)
    for i, v in enumerate(p.tolist()):
        _, j, far = order.find(v)
        from_band[i] = far
        if far < .045:
            p[i] += move[j]*(1-smooth(.0, .045, far))
        if far < .130:
            w[i] += (round_[int(share[j]*cols) % cols]-w[i])*(1-smooth(.014, .130, far))
    w = w+(person.relax(e, w, 12)-w)*smooth(.014, .040, from_band)[:, None]
    w = four(w)
    round_ = four(round_)
    # Beneath the band it lies flat, and comes out below it.
    for _ in range(2):
        s_ = Solid(it.p, low)
        tri, by, _, at = s_.under(p, .06)
        up = unit((s_.n[low[tri]]*by[..., None]).sum(1))
        p += (at+up*.0021-p)*(1-smooth(.013, .030, from_band))[:, None]
    p = beneath_arms(it, p, sewn.t, w, Solid(it.p, low))
    np.savez(OWN/'shorts-rest.npz', p=p, w=w, t=sewn.t)
    # Where the cloth is sewn it is drawn in, and beside the seam it stands up a little.
    q = np.concatenate([x.q for x in pattern])
    ids = sewn.index
    n = surface_normals(p, sewn.t)
    seam, hem = [], []
    for x in pattern:
        seam.append(away_from(x.q, sides_of(x, 'side_l', 'side_r', 'in_l', 'in_r', 'middle_front', 'middle_back')))
        hem.append(form['L']-x.q[:, 1])
    seam, hem = np.concatenate(seam), np.concatenate(hem)
    P, N, w1 = p[ids], n[ids], w[ids]
    fold = .022
    # Gathers run down from the elastic, creases fan out from the crotch, and washing leaves cloth uneven.
    rng = np.random.default_rng(31)
    k_, a_ = rng.normal(0, 1, (30, 2)), rng.uniform(0, 2*np.pi, 30)
    k_ = k_/np.linalg.norm(k_, axis=1, keepdims=True)*(2*np.pi/rng.uniform(.035, .10, 30))[:, None]
    lift = []
    for i, x in enumerate(pattern):
        u, v = x.q[:, 0], x.q[:, 1]
        wave = np.sin(u*2*np.pi/.0165+1.6*np.sin(u*61+i)+.5*np.sin(v*40))+.6*np.sin(u*2*np.pi/.027+2*np.sin(u*37+2*i))
        h_ = .0021*wave*np.exp(-np.maximum(v, 0)/(.030+.022*np.sin(u*83+i)**2))*smooth(.006, .026, v)
        d = np.column_stack([abs(u)+.02, v-form['C']+.01])
        r, turn_ = np.linalg.norm(d, axis=1), np.arctan2(d[:, 1], d[:, 0])
        h_ += .0022*smooth(.02, .06, r)*(1-smooth(.10, .21, r))*np.sin(turn_*8.5+1.2*np.sin(r*26)+i*1.3)
        h_ += .0009*np.sin((x.q+[i*.7, 0])@k_.T+a_).sum(1)/math.sqrt(15)*smooth(0, .05, form['L']-v)
        lift.append(h_)
    P = P+N*(np.concatenate(lift)*smooth(.001, .014, seam)*smooth(.013, .026, from_band[ids]))[:, None]
    st = np.concatenate([x.q+[i*.8, 0] for i, x in enumerate(pattern)])
    corner, d = with_lines(person, sewn.corner, [('seam', .0024), ('seam', .0062), ('hem', fold-.002), ('hem', fold+.0024)], same_place(p[ids]), P=P, N=N, w=w1, st=st, q=q, seam=seam, hem=hem)
    P, N, w1, st, q, seam, hem = (d[x] for x in ('P', 'N', 'w', 'st', 'q', 'seam', 'hem'))
    group = same_place(P)
    P = P+N*(.0009*smooth(fold+.001, fold-.003, hem)-.0011*np.exp(-(seam/.0022)**2)+.0007*np.exp(-((seam-.006)/.003)**2)-.0007*np.exp(-((hem-fold-.001)/.002)**2))[:, None]
    # The two sides of a seam lie in one place.
    P = np.column_stack([np.bincount(group, P[:, i])/np.bincount(group) for i in range(3)])[group]
    N = even_normals(P, corner)
    tone = worn(c['colour'], q, np.minimum(hem, seam+.002), 21, edge=.10, patch=.06)
    main = part('shorts', 'swim', P, N, corner, st, w1, hem=np.clip(hem, 0, .08), seam=seam, tone=tone)
    main = rimmed(main, .0013, back='all', where=hem < .105)
    pieces = [main]
    # The waistband with its elastic: three rows of stitches gather it.
    rest = Solid(it.p, low)
    form_ = np.array([(.0000, -.0004), (-.0004, .0030), (.0008, .0050), (.0040, .0050), (.0075, .0041), (.0110, .0050), (.0140, .0050), (.0170, .0041), (.0200, .0050), (.0230, .0050), (.0265, .0041),
                      (.0300, .0050), (.0328, .0046), (.0342, .0028), (.0338, .0010), (.0310, .0000), (.0240, -.0004)])
    share = np.arange(cols)/cols
    rows = []
    for v, o in form_:
        line = on_ring(waistline(it, rest, BAND-v), share)
        out = unit((np.roll(line, -1, 0)-np.roll(line, 1, 0))@np.array([[0, -1, 0], [1, 0, 0], [0, 0, 0]]))
        out *= np.sign((out*(line-[0, c['axis'][0], 0])).sum(1))[:, None]
        a = share*2*np.pi
        # Gathers: between the rows of stitches the band swells, unevenly.
        fine = np.sin(a*74+1.3*np.sin(a*9)+.8*np.sin(a*23+1))*.0009+np.sin(a*117+2*np.sin(a*13))*.0004
        flat = 1-.75*smooth(.055, .035, np.minimum(share, 1-share)*3.)
        rows.append(line+out*(o+.0010+(fine*flat if o > .002 else 0))[:, None] if o > .002 else line+out*(o+.0010))
    g = np.array(rows)
    # The skin moves a little beneath the elastic. The upper part of the band gets the room which that takes in any act;
    # where a belly folds over the band it is left to cover it.
    top_ = [i for i, (v, o) in enumerate(form_) if v > .0225]
    room = np.zeros((len(form_), cols))
    for m_ in poses:
        s_ = Solid(person.skinned(m_, it.w, it.p), low)
        for i in top_:
            x = person.skinned(m_, round_, g[i])
            tri, by, _, at = s_.under(x, .03)
            up = unit((s_.n[low[tri]]*by[..., None]).sum(1))
            h = ((x-at)*up).sum(1)
            need = np.where(h > -.012, np.maximum((.0032 if form_[i][1] > .002 else .0008)-h, 0), 0)
            room[i] = np.maximum(room[i], need)
    room = np.minimum(room[top_].max(0), .0065)
    for _ in range(6):
        room = np.maximum(room, (np.roll(room, 1)+np.roll(room, -1))/2*.98)
    for _ in range(12):
        room = (np.roll(room, 1)+2*room+np.roll(room, -1))/4
    print('  the upper edge of the band gets up to %.1f mm more room, %.1f in the mean' % (room.max()*1000, room.mean()*1000))
    out = np.gradient(np.concatenate([g[8, -2:], g[8], g[8, :2]]), axis=0)[2:-2]@np.array([[0, -1, 0], [1, 0, 0], [0, 0, 0]])
    out = unit(out*[1, 1, 0])
    out *= np.sign((out*(g[8]-[0, c['axis'][0], 0])).sum(1))[:, None]
    g = g+out[None]*(room[None]*smooth(.004, .024, form_[:, 0])[:, None])[..., None]
    front_, low_ = np.r_[room[-12:], room[:12]].mean(), g[8, 0, 2]-form_[8, 0]
    pb, nb, tb = net(np.concatenate([g, g[:, :1]], 1))
    mid = np.concatenate([g, g[:, :1]], 1)[3:12].mean((0, 1))
    outside = nb.reshape(len(form_), cols+1, 3)[8]
    if (outside*(np.concatenate([g, g[:, :1]], 1)[8]-[0, c['axis'][0], 0])*[1, 1, 0]).sum() < 0:
        nb, tb = -nb, tb[:, ::-1]
    wb = np.tile(np.concatenate([round_, round_[:1]])[None], (len(form_), 1, 1)).reshape(-1, 27)
    long_ = length(np.concatenate([g[8], g[8][:1]]))
    v = np.repeat(form_[:, 0], cols+1)
    stb = np.column_stack([np.tile(np.r_[share, 1.]*long_*1.18, len(form_)), v])
    rowsof = np.min([abs(v-x) for x in (.0075, .0170, .0265)], 0)
    band = part('waistband', 'swim', pb, nb, tb, stb, wb, hem=np.clip(np.minimum(v, .0342-v), 0, .08), seam=rowsof, tone=np.array(c['colour'])*.94)
    band['n'] = even_normals(pb, tb)
    pieces.append(band)
    # Pockets open along a slanted line in front of the side seam, with a narrow welt.
    for s in 'lr':
        lay = Laid(sewn, p, n, w, 'front_'+s)
        sign, W = (1 if s == 'l' else -1), c['front']
        path = spaced([[W-.052, .020], [W-.030, .085], [W-.0065, .158]], 40)
        ahead = unit(np.gradient(path, axis=0))
        across = np.column_stack([ahead[:, 1], -ahead[:, 0]])
        shape = np.array([(-.0052, -.0002), (-.0050, .0012), (-.0042, .0019), (0, .0020), (.0040, .0019), (.0050, .0012), (.0054, -.0006)])
        g = []
        for off, up in shape:
            at, nn, ww = lay((path+across*off)*[sign, 1], up)
            g.append((at, ww))
        pp, nn, tt = net(np.array([x[0] for x in g]))
        _, face, _ = lay(path*[sign, 1])
        if (nn.reshape(len(shape), -1, 3)[3]*face).sum() < 0:
            nn, tt = -nn, tt[:, ::-1]
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        o = np.repeat(shape[:, 0], len(path))
        pieces.append(part('pocket', 'swim', pp, nn, tt, np.column_stack([o, np.tile(far, len(shape))]), np.concatenate([x[1] for x in g]), hem=np.minimum(abs(o+.0052), .08), seam=abs(o-.0036),
                           tone=np.array(c['colour'])*.86))
        # A bar of thread at both ends takes the strain.
        for i in (1, -2):
            a, _, wa = lay(np.array([path[i]-across[i]*.0065, path[i]+across[i]*.0065])*[sign, 1], .0022)
            pieces.append(dict(tube('pocket', 'tape', spaced(a, 8), .0009, 6, np.array(c['colour'])*.55, wa.mean(0))))
    cord = cord_of(it, rest, Solid(P, corner), w1, corner)
    # The cord lies on the band where that now is.
    for x in cord:
        x['p'] = x['p']-[0, 1, 0]*(front_*smooth(.004, .024, x['p'][:, 2]-low_))[:, None]
    pieces += cord
    save('shorts', [joined([x for x in pieces if x['name'] == name and x['kind'] == kind], name, kind) for name, kind in dict.fromkeys((x['name'], x['kind']) for x in pieces)])


def cord_of(it, rest, over, w, t):
    """The drawcord: it comes out of two eyelets in the band, is knotted once, and its ends hang down in front."""
    c, out = SHORTS[it.name], []
    white = np.array([.50, .485, .44])
    line = waistline(it, rest, BAND-.017)
    ww = follows(rest, it.w, line)
    mid = line[0]
    y0 = mid[1]-.0062
    wm = ww[:8].mean(0)*.5+ww[-8:].mean(0)*.5
    ahead = np.array([0, -1., 0])
    for s in (1, -1):
        eye = np.array([s*.0165, np.interp(.0165, line[:20, 0], line[:20, 1])-.0062, mid[2]])
        q, n, f = disc(eye+ahead*.0002, ahead, np.array([1., 0, 0]), .0032, 16)
        out.append(part('cord', 'swim', q, n, f, (0, 0), wm, tone=(.012, .012, .012)))
        a = np.linspace(0, 2*np.pi, 25)
        out.append(tube('cord', 'tape', eye+np.column_stack([np.cos(a), 0*a, np.sin(a)])*.0036, .0009, 6, np.array(c['colour'])*.6, wm))
        # From the eyelet to the knot and down over the front of the shorts.
        long_ = .088 if s > 0 else .074
        fall = np.linspace(0, 1, 26)
        x = s*(.004+.013*fall+.004*np.sin(fall*5+s))
        z = mid[2]-.016-long_*fall
        lie = []
        for xi, zi in zip(x, z):
            h = over.tree.ray_cast(Vector((xi, mid[1]-.25, zi)), Vector((0, 1, 0)), .5)[0]
            lie.append(h[1]-.0026 if h else y0)
        lie = np.minimum(np.array(lie), y0+.10*np.maximum(0, fall-.0)**.8+.0)
        # A cord does not follow every hollow.
        lie = smoothed(np.column_stack([lie, lie]), 6)[:, 0]
        lie[:4] = np.minimum(lie[:4], np.linspace(y0-.0045, lie[4], 5)[:4])
        path = np.concatenate([[eye+[0, .001, 0], eye+[-s*.001, -.0022, -.001], [s*.009, y0-.0028, mid[2]-.006], [-s*.001, y0-.0050, mid[2]-.0115]], np.column_stack([x, lie, z])[1:]])
        path = smoothed(spaced(path, 60), 3)
        tri, share, _, _ = over.under(path, .2)
        wl = (w[t[tri]]*share[..., None]).sum(1)
        b = smooth(mid[2]-.012, mid[2]-.045, path[:, 2])[:, None]
        wl = wm*(1-b)+wl*b
        for _ in range(12):
            wl[1:-1] = (wl[:-2]+2*wl[1:-1]+wl[2:])/4
        out.append(tube('cord', 'tape', path, .0021, 9, white, wl))
        # The end is knotted, and frays a little beneath the knot.
        end, d = path[-3], unit(path[-1]-path[-4])
        out.append(knot(end, d, .0040, white, wl[-1]))
    out.append(knot(np.array([0, y0-.0042, mid[2]-.0115]), np.array([1., 0, 0]), .0052, white, wm))
    return out


def knot(at, along, size, tone, w):
    """A simple tight knot: a cord that runs one and a half times round itself."""
    along = unit(np.asarray(along, float))
    side = unit(np.cross(along, [.1, .9, .3]))
    up = np.cross(along, side)
    a = np.linspace(0, 3.2*np.pi, 44)
    r = size*(.62+.10*np.sin(a*.7))
    line = at+np.outer(np.cos(a)*r, side)+np.outer(np.sin(a)*r, up)+np.outer(np.linspace(-.55, .55, 44)*size+.25*size*np.sin(a*1.5), along)
    return tube('cord', 'tape', line, size*.42, 9, np.asarray(tone)*.97, w)


# ---------------------------------------------------------------- the T-shirts

# All in metres on the flat pieces. top is the height of the neck point at rest, tip the end of the shoulder seam, chest and
# hem a quarter of the girth, under the depth of the armhole, long the lengths in front and behind.
TEE = dict(
    johan=dict(top=1.578, neck=.088, front=.088, nape=.020, tip=(.228, .050), chest=.312, hem=.306, under=.250, across=(.198, .220), long=(.612, .628), sleeve=.214, end=.202, reach=.236,
               a=.222, b=.168, cy=-.028, colour=(.062, .086, .150), mass=.165, bend=1.3e-5, poses=(('johan.bench', 1.5), ('johan.names', 1.)), share=.80, patch=.16),
    anders=dict(top=1.512, neck=.086, front=.094, nape=.020, tip=(.220, .054), chest=.340, hem=.348, under=.256, across=(.194, .216), long=(.628, .628), sleeve=.218, end=.206, reach=.240,
                a=.236, b=.196, cy=-.046, colour=(.600, .575, .505), mass=.160, bend=1.1e-5, poses=(('anders.bench', 1.5), ('anders.bench', 1.5)), share=0., patch=.07))
RIB = .019


def tee_pattern(it, step):
    """Front, back and two sleeves. x runs to his left and v down from the neck point of the shoulder."""
    c = TEE[it.name]
    tip, under = np.array(c['tip']), np.array([c['chest'], c['under']])
    counts, pieces, flip = {}, [], np.array([-1, 1])
    shoulder = np.array([[c['neck'], 0], tip])
    arm = [bezier(tip, (x-.010, .135), (x+.006, c['under']+.002), under) for x in c['across']]
    for name, low, hole, L in (('front', c['front'], arm[0], c['long'][0]), ('back', c['nape'], arm[1], c['long'][1])):
        half = bezier((0, low), (c['neck']*.62, low), (c['neck'], low*.62), (c['neck'], 0))
        neck = np.concatenate([(half*flip)[::-1], half[1:]])
        side = np.array([under, [c['hem'], L-.006]])
        hem = np.array([[c['hem'], L-.006], [c['hem']*.6, L], [-c['hem']*.6, L], [-c['hem'], L-.006]])
        pieces.append(Piece(name, [('neck_'+name, neck, False), ('shoulder_l', shoulder, False), ('arm'+name+'_l', hole, False), ('side_l', side, False), ('hem_'+name, hem, False),
                                   ('side_r', side*flip, True), ('arm'+name+'_r', hole*flip, True), ('shoulder_r', shoulder*flip, True)], counts, step))
    hole = [length(x) for x in arm]
    low, high, B = .02, .25, c['sleeve']
    for _ in range(40):
        cap = (low+high)/2
        front = bezier((-B, cap), (-B*.56, cap), (-B*.50, 0), (0, 0))
        back = bezier((B, cap), (B*.60, cap), (B*.52, 0), (0, 0))
        if length(front)+length(back) < sum(hole)*1.006:
            low = cap
        else:
            high = cap
    whole = np.concatenate([front, back[::-1][1:]])
    f, b = split(whole, hole[0]/sum(hole))
    long_ = cap+max(.075, c['reach']-cap)
    for s, n in ((1, 'l'), (-1, 'r')):
        m = np.array([s, 1])
        pieces.append(Piece('sleeve_'+n, [('armfront_'+n, f[::-1]*m, True), ('armback_'+n, b*m, False), ('under_'+n, np.array([[B, cap], [c['end'], long_]])*m, False),
                                          ('cuff_'+n, np.array([[c['end'], long_], [-c['end'], long_]])*m, False), ('under_'+n, np.array([[-B, cap], [-c['end'], long_]])*m, True)], counts, step))
    return pieces, dict(cap=cap, long=long_)


def tee_placed(it, pattern, form):
    """Where each piece begins: round the trunk with room to spare, and round each arm."""
    c, j = TEE[it.name], it.joints
    whole = 4*c['chest']

    def shell(q, name):
        angle = q[:, 0]/whole*2*np.pi
        s = 1 if name == 'back' else -1
        thin = .22+.78*smooth(-.01, .11, q[:, 1])
        return np.column_stack([c['a']*np.sin(angle)*(1+.06*smooth(.1, 0, q[:, 1])), c['cy']+s*c['b']*np.cos(angle)*thin, c['top']+.014-q[:, 1]*.97])

    def tube_(n):
        s = 1 if n == 'l' else -1
        o, e = j['upper_'+n], j['fore_'+n]
        d = unit(e-o)
        up = unit(np.array([s, 0, 0])-d*(d[0]*s))
        ahead = np.array([0, -1., 0])
        ahead = unit(ahead-d*(ahead@d)-up*(ahead@up))
        r = c['sleeve']/np.pi*1.05

        def f(q):
            turn_ = -q[:, 0]*s/c['sleeve']*np.pi
            return o+d*(q[:, 1]-.034)[:, None]+r*(np.cos(turn_)[:, None]*up+np.sin(turn_)[:, None]*ahead)
        return f
    return [tube_(x.name[-1]) if x.name.startswith('sleeve') else (lambda q, name=x.name: shell(q, name)) for x in pattern]


def tee_out(it, sewn):
    c = sewn.p[sewn.t].mean(1)
    n = np.cross(sewn.p[sewn.t[:, 1]]-sewn.p[sewn.t[:, 0]], sewn.p[sewn.t[:, 2]]-sewn.p[sewn.t[:, 0]])
    for i, x in enumerate(sewn.pieces):
        on = sewn.piece == i
        if x.name.startswith('sleeve'):
            a, b = it.joints['upper_'+x.name[-1]], it.joints['fore_'+x.name[-1]]
            d = unit(b-a)
            out = c[on]-a-((c[on]-a)@d)[:, None]*d
        else:
            out = (c[on]-[0, TEE[it.name]['cy'], 0])*[0, 1, 0]
        if (n[on]*out).sum() < 0:
            sewn.t[on] = sewn.t[on][:, ::-1]
            sewn.corner[on] = sewn.corner[on][:, ::-1]


def tee_under(it):
    """What the shirt lies on: the skin and the shorts, as one surface each for trunk and arms."""
    over = [x for x in stored('shorts') if x['name'] in ('shorts', 'waistband')]
    ps, ws, ts = [it.p], [it.w], []
    first = len(it.p)
    # A hollow is bridged by cloth. The skin itself stays as it is where it shows.
    for x in over:
        ps.append(x['p'])
        ws.append(four(x['w']))
        t = x['t'][(x['side'][x['t']] == 1).all(1)]
        ts.append(t+first)
        first += len(x['p'])
    c = SHORTS[it.name]
    trunk = it.t[(it.arm[it.t].min(1) < .62)]
    # Skin beneath the shorts would only confuse the search for what is nearest.
    trunk = trunk[~covered(it, it.p, it.w)[trunk].all(1)]
    arms = it.t[it.arm[it.t].max(1) > .30]
    return np.concatenate(ps), np.concatenate(ws), np.concatenate([trunk]+ts), arms


def tee_creases(it, sewn):
    """Folds a T-shirt has got used to: rays from the armpits, soft waves across the belly, unevenness from washing."""
    c, rng = TEE[it.name], np.random.default_rng(9)
    k = rng.normal(0, 1, (40, 2))
    k = k/np.linalg.norm(k, axis=1, keepdims=True)*(2*np.pi/rng.uniform(.050, .13, 40))[:, None]
    a = rng.uniform(0, 2*np.pi, 40)
    out = []
    for i, x in enumerate(sewn.pieces):
        q = x.q+[i*.7, 0]
        h = .0013*np.sin(q@k.T+a).sum(1)/math.sqrt(20)
        if not x.name.startswith('sleeve'):
            d = np.column_stack([abs(x.q[:, 0]), x.q[:, 1]])-[c['chest']+.004, c['under']+.012]
            r, turn_ = np.linalg.norm(d, axis=1), np.arctan2(d[:, 1], -d[:, 0])
            s = np.sign(x.q[:, 0])
            h += .0032*smooth(.015, .06, r)*(1-smooth(.12, .26, r))*np.sin(turn_*12+s*.7+1.1*np.sin(r*22+s)+i)*(1-smooth(1.0, 1.7, abs(turn_-.2)))
        h *= smooth(0, .03, form_edge(x))
        out.append(h)
    h, n = np.zeros(sewn.n), np.zeros(sewn.n)
    np.add.at(h, sewn.index, np.concatenate(out))
    np.add.at(n, sewn.index, 1)
    return h/n


def form_edge(x):
    """How far places on a piece are from its open edges."""
    return away_from(x.q, [x.q[ids] for side, ids in x.sides if side.startswith(('neck', 'hem', 'cuff'))])


def tee(it):
    """The shirt is sewn round him while his arms are out. Then he sits as in his act, holds his
    arms out once more, which pulls the sleeves smooth, and takes the pose in which the shirt hangs until it is still."""
    person, c = it.person, TEE[it.name]
    eye = np.tile(np.eye(3), (27, 1, 1))
    a, b = (person.moment(*x)[:, :3, :3] for x in c['poses'])
    last = np.array([np.array(Matrix(x.tolist()).to_quaternion().slerp(Matrix(y.tolist()).to_quaternion(), c['share']).to_matrix()) for x, y in zip(a, b)])
    keys = dict(out=eye, sit=a, stand=b, last=last)
    P0, W0, T0, A0 = tee_under(it)
    state, clock = None, time.time()
    for step in ((.019,) if FAST else (.019, .0112)):
        pattern, form = tee_pattern(it, step)
        sewn = Sewn(pattern, tee_placed(it, pattern, form))
        tee_out(it, sewn)
        first = state is None
        if not first:
            sewn.p = finer(*state, sewn)
        piece = np.array([x.name for x in pattern])[sewn.piece]
        mid = sewn.flat[sewn.corner].mean(1)
        away_ = np.concatenate([form_edge(x) for x in pattern])
        double = away_[sewn.corner].mean(1) < .020
        cloth = Cloth(sewn.p, sewn.t, sewn.flat, sewn.corner, c['mass']*(1+double*1.), c['bend']*(1+double*4+np.char.startswith(piece, 'sleeve')*3.))
        sleeve = np.unique(sewn.t[np.char.startswith(piece, 'sleeve')])
        body_ = np.setdiff1d(np.arange(sewn.n), sleeve)
        # The rib of the collar is knitted tight and draws the neck in.
        ring = np.concatenate([sewn.seams['neck_front'][0], sewn.seams['neck_back'][0][::-1][1:]])
        pairs = np.sort(np.column_stack([ring[:-1], ring[1:]]), 1)
        key = set(map(tuple, pairs.tolist()))
        on = np.array([tuple(x) in key for x in cloth.e.tolist()])
        cloth.long[on] *= .93
        if not first or FAST:
            cloth.remember(sewn.p+surface_normals(sewn.p, sewn.t)*tee_creases(it, sewn)[:, None], np.full(sewn.n, .7))
        cloth.ready()
        print('tee', sewn.n, 'points', len(sewn.t), 'triangles, sleeve cap %.3f long %.3f' % (form['cap'], form['long']), flush=True)
        holes = np.concatenate([sewn.seams['arm'+x+'_'+n][0] for x in ('front', 'back') for n in 'lr'])
        off = np.min([np.linalg.norm(sewn.p[sleeve][:, None]-sewn.p[holes][None, i::12], axis=2).min(1) for i in range(12)], 0)
        body, arm = Contact(None, body_, .0035), Contact(None, sleeve, .0035)
        side = Layer(sleeve, sewn.t[~np.char.startswith(piece, 'sleeve')], .003, skip=off < .035)
        side.masses = cloth.w
        folds = Apart(np.arange(sewn.n), rings(cloth.e, sewn.n, 2), step*.75)
        dt, every = (1/700, 12) if step > .012 else (1/1000, 16)
        phases = [(500, 'out', 'out', 0., 8), (900, 'out', 'sit', 9.8, 3), (200, 'sit', 'sit', 9.8, 4), (600, 'sit', 'out', 4., 4), (900, 'out', 'last', 9.8, 3), (300, 'last', 'last', 9.8, 6)]
        if not first:
            phases = [(1000, 'last', 'last', 9.8, 2.5), (600, 'last', 'last', 9.8, 12)]
        for count, from_, to, gravity, drag in phases:
            looks = count//every
            for i in range(looks):
                if from_ != to or i == 0:
                    m = [between(person, keys[from_], keys[to], smooth(0, 1, (i+d)/looks)) for d in (0, 1)]
                    x0, x1 = (person.skinned(x, W0, P0) for x in m)
                    body.solid, arm.solid = Solid(x0, T0), Solid(x0, A0)
                moved = x1 if from_ != to else None
                body.look(cloth.p, moved, every)
                arm.look(cloth.p, moved, every)
                contacts = []
                if not (first and count == 500):
                    side.look(cloth.p, cloth.w)
                    folds.look(cloth.p)
                    contacts = [side, folds]
                for _ in range(every):
                    cloth.step(dt, gravity, drag, contacts+[body, arm])
            l = np.linalg.norm(cloth.p[cloth.e[:, 0]]-cloth.p[cloth.e[:, 1]], axis=1)/cloth.long
            print('  %5.1f s, %s, moves %.3f m/s, threads %.3f..%.3f' % (time.time()-clock, to, np.linalg.norm(cloth.v, axis=1).mean(), *np.quantile(l, [.01, .99])), flush=True)
        assert np.isfinite(cloth.p).all()
        state = sewn, cloth.p.copy()
    np.savez(OWN/'tee-hung.npz', p=state[1], step=step, world=last)
    tee_finish(it)


def tee_finish(it):
    person, c = it.person, TEE[it.name]
    d = np.load(OWN/'tee-hung.npz')
    pattern, form = tee_pattern(it, float(d['step']))
    sewn = Sewn(pattern, tee_placed(it, pattern, form))
    tee_out(it, sewn)
    p = calmed(d['p'].copy(), sewn.t, 3)
    e, _ = person_edges(sewn.t)
    # What has bunched up beneath the arms is drawn smooth, or it would fold through itself when an arm moves.
    flat = np.concatenate([np.column_stack([abs(x.q[:, 0])-(c['sleeve'] if x.name.startswith('sleeve') else c['chest']), x.q[:, 1]-(form['cap'] if x.name.startswith('sleeve') else c['under'])]) for x in pattern])
    far = np.full(sewn.n, 9.)
    np.minimum.at(far, sewn.index, np.linalg.norm(flat, axis=1))
    p = p+(person.relax(e, p, 26)-p)*smooth(.115, .045, far)[:, None]
    m = between(person, d['world'], d['world'], 1)
    P0, W0, T0, A0 = tee_under(it)
    x0 = person.skinned(m, W0, P0)
    names = np.array([x.name for x in pattern])
    sleeve = np.unique(sewn.t[np.char.startswith(names[sewn.piece], 'sleeve')])
    w = follows(Solid(x0, T0), W0, p)
    w[sleeve] = follows(Solid(x0, A0), W0, p[sleeve])
    # The hem hangs from the belly and is carried only in part by the thighs.
    B = it.B
    low = smooth(.40, .56, np.bincount(sewn.index, sewn.flat[:, 1], sewn.n)/np.bincount(sewn.index, minlength=sewn.n))
    low[sleeve] = 0
    for s in 'lr':
        give = w[:, B['thigh_'+s]]*.35*low
        w[:, B['thigh_'+s]] -= give
        w[:, 0] += give
    w = person.relax(e, w, 16)
    # Between belly and lap the cloth hangs free, and there its joints change slowly.
    soft = low[:, None]
    for _ in range(5):
        w = w+(person.relax(e, w, 12)-w)*soft
    w = four(w)
    w = four(person.relax(e, w, 4))
    poses = [x for _, x in it.poses(5, ACTS[it.name])]
    inner = [(P0, W0, T0), (P0, W0, A0)]
    p = roomy(person, p, sewn.t, w, m, inner[:1], poses, .0025, rounds=3, most=.007, reach=.009, only=np.setdiff1d(np.flatnonzero(low < .2), sleeve))
    p = roomy(person, p, sewn.t, w, m, inner[1:], poses, .0025, rounds=3, most=.007, reach=.009, only=sleeve)
    # It is smoothed in the pose in which it is seen. At rest the cloth between belly and lap is drawn out of shape.
    # The folds over the lap stay as they fell: any smoothing would draw their layers through each other.
    calm = ironed(it, calmed(p.copy(), sewn.t, 2), sewn.t, 1-low, sharp=.80, near=.5)
    p = p+(calm-p)*(1-smooth(.0, .4, low))[:, None]
    n = surface_normals(p, sewn.t)
    ids = sewn.index
    q = np.concatenate([x.q for x in pattern])
    seam = np.concatenate([away_from(x.q, [x.q[i] for side, i in x.sides if side.startswith(('shoulder', 'arm', 'side', 'under'))]) for x in pattern])
    hem = np.concatenate([away_from(x.q, [x.q[i] for side, i in x.sides if side.startswith(('hem', 'cuff'))]) for x in pattern])
    neck = np.concatenate([away_from(x.q, [x.q[i] for side, i in x.sides if side.startswith('neck')]) for x in pattern])
    fold = .019
    st = np.concatenate([x.q+[i*.8, 0] for i, x in enumerate(pattern)])
    corner, d = with_lines(person, sewn.corner, [('seam', .0022), ('seam', .0058), ('hem', fold-.002), ('hem', fold+.0024)], same_place(p[ids]), P=p[ids], N=n[ids], w=w[ids], st=st, seam=seam, hem=hem, neck=neck)
    P, N, w1, st, seam, hem, neck = (d[x] for x in ('P', 'N', 'w', 'st', 'seam', 'hem', 'neck'))
    group = same_place(P)
    P = P+N*(.0010*smooth(fold+.001, fold-.003, hem)-.0011*np.exp(-(seam/.0020)**2)+.0008*np.exp(-((seam-.0055)/.0028)**2)-.0007*np.exp(-((hem-fold-.001)/.002)**2)-.0012*smooth(RIB, RIB-.004, neck))[:, None]
    P = np.column_stack([np.bincount(group, P[:, i])/np.bincount(group) for i in range(3)])[group]
    N = even_normals(P, corner)
    tone = worn(c['colour'], st, np.minimum(hem, np.minimum(seam+.003, neck+.004)), 27, edge=.10, patch=c['patch']*.5)
    main = part('tee', 'jersey', P, N, corner, st, w1, hem=np.minimum(hem, .08), seam=np.minimum(seam, abs(hem-.0165)), tone=tone)
    main = rimmed(main, .0013, back='all', where=np.minimum(hem, neck) < .150)
    pieces = [main]
    # The collar: a doubled rib along the neck, seen from its edge down to the seam where it is sewn to the shirt.
    shape = np.array([(.0015, -.0016), (-.0002, -.0012), (-.0009, .0002), (-.0004, .0014), (.0012, .0021), (.0050, .0023), (.0100, .0023), (.0150, .0022), (RIB-.0022, .0019), (RIB-.0004, .0010), (RIB+.0006, -.0008)])
    out = []
    for name in ('front', 'back'):
        lay = Laid(sewn, p, n, w, name)
        x = next(y for y in pattern if y.name == name)
        line = spaced(x.q[next(i for side, i in x.sides if side == 'neck_'+name)], 110)
        along = unit(np.gradient(line, axis=0))
        into = np.column_stack([-along[:, 1], along[:, 0]])
        if (into*np.array([0, 1])).sum() < 0:
            into = -into
        rows = [lay(line+into*o, h) for o, h in shape]
        out.append((np.array([r[0] for r in rows]), np.array([r[2] for r in rows]), length(line), np.array([r[1] for r in rows])))
    # Both halves meet at the shoulder seams.
    g = np.concatenate([out[0][0], out[1][0][:, ::-1][:, 1:-1]], 1)
    gw = np.concatenate([out[0][1], out[1][1][:, ::-1][:, 1:-1]], 1)
    gn = np.concatenate([out[0][3], out[1][3][:, ::-1][:, 1:-1]], 1)
    for _ in range(4):
        g = (np.roll(g, 1, 1)+2*g+np.roll(g, -1, 1))/4
        gw = (np.roll(gw, 1, 1)+2*gw+np.roll(gw, -1, 1))/4
    pp, nn, tt = net(np.concatenate([g, g[:, :1]], 1))
    if (nn.reshape(len(shape), -1, 3)[6, :-1]*gn[6]).sum() < 0:
        nn, tt = -nn, tt[:, ::-1]
    line = np.concatenate([g[6], g[6][:1]])
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    o = np.repeat(shape[:, 0], len(far))
    pieces.append(part('rib', 'jersey', pp, nn, tt, np.column_stack([np.tile(far, len(shape)), o]), np.concatenate([gw, gw[:, :1]], 1).reshape(-1, 27), hem=np.clip(o, 0, .08), seam=abs(RIB-o), tone=np.array(c['colour'])*.93))
    pieces[-1]['n'] = even_normals(pp, tt)
    # All of this is made in the pose. Only now is it taken back to rest, each normal with the joints of its own place.
    for x in pieces:
        x['part'] = 'tee'
        rest = person.back(x['p'], x['w'], m)
        x['n'] = unit(person.back(x['p']+x['n']*.001, x['w'], m)-rest)
        x['p'] = rest
    save('tee', pieces)


# ---------------------------------------------------------------- together

def by_armpit(it, p):
    """How far places are from the lowest part of the armholes."""
    j, k = it.joints, it.k
    pit = np.concatenate([x[x[:, 2] < x[:, 2].min()+.022] for x in it.edge[0] if abs(x[:, 0]).min() > .05*k and x[:, 2].min() > j['spine'][2]+.03*k])
    return np.concatenate([np.sqrt(((p[i:i+4000, None]-pit[None])**2).sum(2).min(1)) for i in range(0, len(p), 4000)]) if len(p) else np.zeros(0)


def covered(it, p, w):
    """The skin beneath the swimwear, a little way in from its edges."""
    j, k = it.joints, it.k
    if it.name in SHORTS:
        c = SHORTS[it.name]
        arm = w[:, limbs(it.person)].sum(1)
        return (arm < .5) & (p[:, 2] < c['top'][0]+c['top'][1]*p[:, 1]-.012) & (p[:, 2] > c['low']+.062)
    trunk = (w[:, limbs(it.person)].sum(1) < .97) & (p[:, 2] > j['thigh_l'][2]-.16*k) & (p[:, 2] < j['upper_l'][2]+.12*k)
    out = trunk & (suit_cut(it, p) > .0)
    # At least 4 mm within the edge as it was really sewn, or a hole would show beside the band.
    on = np.flatnonzero(trunk)
    if not hasattr(it, 'edge'):
        d = np.load(OWN/'suit-edge.npz')
        it.edge = [d[f'line{i}'] for i in range(len(d.files)//2)], [d[f'up{i}'] for i in range(len(d.files)//2)]
    # Over the collarbones the skin moves most, and is hidden almost to the edge of the strap.
    high = smooth(j['upper_l'][2]-.10*k, j['upper_l'][2]-.07*k, p[on][:, 2])
    # In the armpit skin is folded out over the binding when the arm hangs, so there too it ends close to the edge.
    near = by_armpit(it, p[on])
    inside = beside_lines(p[on], *it.edge)
    out[on] &= inside > np.minimum(.0042-.0017*high, .0042-.0038*smooth(.040, .026, near))
    # One corner of skin in the crook goes with the arm and would be drawn out over the binding.
    out[on] |= (inside > -.0042) & (near < .020) & (w[on][:, limbs(it.person)].sum(1) > .70)
    # Skin that goes mostly with the arm is hidden only there.
    out[on] &= (w[on][:, limbs(it.person)].sum(1) < .75) | (near < .045)
    return out



def never_seen(it, name):
    """Places on the body that a garment hides from every side, in every act it is worn in."""
    cloth = [x for x in stored() if x['part'] == name]
    q, w = np.concatenate([x['p'] for x in cloth]), four(np.concatenate([x['w'] for x in cloth]))
    t = np.concatenate([x['t']+n for x, n in zip(cloth, np.cumsum([0]+[len(x['p']) for x in cloth[:-1]]))])
    rng = np.random.default_rng(5)
    ways = unit(rng.normal(size=(14, 3)))
    hidden = np.ones(len(it.p), bool)
    for _, m in it.poses(4, ACTS[it.name]):
        body, over = person_at(it, m, it.w, it.p), person_at(it, m, w, q)
        n = surface_normals(body, it.t)
        a, b = tree(over, t), tree(body, it.t)
        for i in np.flatnonzero(hidden):
            by = 0
            for d in np.concatenate([n[i][None], unit(ways+n[i]*1.05)]):
                eye = Vector(body[i]+n[i]*.0015)
                if a.ray_cast(eye, Vector(d), .6)[0] is not None:
                    by += 1
                elif b.ray_cast(eye, Vector(d), .6)[0] is None:
                    by = -1
                    break
            hidden[i] = by > 8
    # One place further in, so that no edge of the hidden skin ever shows.
    for _ in range(2):
        open_ = ~hidden
        hidden[it.e[open_[it.e].any(1)].ravel()] = False
    return hidden


def well_inside(it, p, w, deep=.062):
    """Skin beneath the T-shirt so far from the collar, the hem and the ends of the sleeves that nobody can look in at it."""
    x = next(y for y in stored('tee') if y['name'] == 'tee')
    front = x['t'][(x['side'][x['t']] == 1).all(1)]
    open_, _ = open_edges(x['p'], front)
    ends = np.concatenate([x['p'][open_[:, 0]], x['p'][open_].mean(1)])
    k = KDTree(len(ends))
    for i, v in enumerate(ends.tolist()):
        k.insert(v, i)
    k.balance()
    s = Solid(x['p'], front)
    tri, share, far, at = s.under(p, .09)
    gone = np.array([k.find(v)[2] for v in at.tolist()])
    n = unit((s.n[front[tri]]*share[..., None]).sum(1))
    return (far < .09) & (((p-at)*n).sum(1) < .004) & (gone > deep)


def person_at(it, m, w, p):
    return it.person.skinned(m, w, p)


def mask(it):
    """Marks the skin that clothes always hide. What lies beneath swimwear is hidden for good and gets into no file."""
    f = it.person.folder/'cloth.npz'
    out = dict(np.load(f))
    parts = stored()
    near = lambda p: nearest(it.p, p)
    extra = {x: never_seen(it, x) for x in ('tee', 'openblanket') if any(y['part'] == x for y in parts)}
    for r, (p, w, t) in it.skin.items():
        out[r+'_under'] = covered(it, p, w)
        i = near(p)
        for x, hidden in extra.items():
            if x == 'tee':
                out[f'{r}_under_{x}'] = (hidden[i] | well_inside(it, p, w)) & ~out[r+'_under']
                continue
            out[f'{r}_under_{x}'] = hidden[i] & ~out[r+'_under']
        print(r, 'beneath swimwear %.3f' % out[r+'_under'].mean(), *['beneath %s %.3f' % (x, out[f'{r}_under_{x}'].mean()) for x in extra])
    np.savez(f, **out)


def nearest(of, p):
    from mathutils.kdtree import KDTree
    k = KDTree(len(of))
    for i, x in enumerate(of):
        k.insert(x, i)
    k.balance()
    return np.array([k.find(x)[1] for x in p])


def test(it):
    """Counts in every act what comes through what: points of an outer layer that lie behind what it lies on, and skin
    that is drawn. What the masks take away cannot come through anything."""
    d = np.load(it.person.folder/'cloth.npz')
    parts = stored()
    seen = {}
    for name, (p, w, t) in it.skin.items():
        f = t[~d[name+'_under'][t].all(1)]
        i, f = np.unique(f, return_inverse=True)
        seen[name] = p[i], w[i], f.reshape(-1, 3)
    at = np.cumsum([0]+[len(x[0]) for x in seen.values()])
    skin = np.concatenate([x[0] for x in seen.values()]), np.concatenate([x[1] for x in seen.values()]), np.concatenate([x[2]+n for x, n in zip(seen.values(), at)])
    wear = {}
    for x in parts:
        wear.setdefault(x['name'], (x['p'], four(x['w']), x['t'], x['part'], x['kind']))
    names = list(wear)
    worn_skin = skin
    if any(x['part'] == 'tee' for x in parts):
        gone = np.concatenate([d[name+'_under_tee'][np.unique(it.skin[name][2][~d[name+'_under'][it.skin[name][2]].all(1)])] for name in seen])
        worn_skin = skin[0], skin[1], skin[2][~gone[skin[2]].all(1)]
    inner = {'skin': skin, **{n: wear[n][:3] for n in names if wear[n][4] in ('swim', 'jersey')}}
    order = [n for n in names if wear[n][4] in ('swim', 'jersey', 'fleece', 'tape')]
    pairs = [(a, 'skin') for a in names if wear[a][4] not in ('print', 'glass')]
    pairs += [(a, b) for i, a in enumerate(order) for b in order[:i] if b in inner and not (a in LOOSE and b in LOOSE) and wear[b][3] in ('', wear[a][3]) and (wear[a][3] or b not in LOOSE)]
    pairs = [p for p in pairs if p not in SEWN]
    # Skin that is drawn although it lies beneath swimwear, because its triangle reaches out past the edge.
    mids = np.concatenate([skin[2], skin[2][:, [0, 0, 1]], skin[2][:, [1, 1, 2]], skin[2][:, [2, 2, 0]]])
    under_p, under_w = skin[0][mids].mean(1), skin[1][mids].mean(1)
    swim = [x for x in parts if x['name'] in ('suit', 'shorts')]
    cover = np.concatenate([x['p'] for x in swim]), four(np.concatenate([x['w'] for x in swim])), np.concatenate([x['t'][(x['side'][x['t']] == 1).all(1)]+n for x, n in zip(swim, np.cumsum([0]+[len(x['p']) for x in swim]))])
    in_ = np.flatnonzero(it.inside(under_p, under_w))
    through = {}
    table, worst, sunk = {}, {}, {}
    for acts, extra in ((ACTS[it.name], True), (BARE[it.name], False)):
        for what, m in it.poses(5, acts):
            act = what.rsplit(' ', 1)[0].split('.')[-1]
            row = table.setdefault(act, np.zeros(len(pairs), int))
            solid = {}
            high, tri, share, _ = beneath(it.person.skinned(m, under_w[in_], under_p[in_]), Solid(it.person.skinned(m, cover[1], cover[0]), cover[2]), .012)
            out = (high > .0002) & (high < 1) & (np.minimum((cover[1][cover[2][tri]]*share[..., None]).sum(1), under_w[in_]).sum(1) > .6)
            through.setdefault(act, []).append(out.sum())
            if out.any() and out.sum() >= max(map(max, through.values())):
                most = what, high[out].max()*1000, under_p[in_][out].mean(0).round(2).tolist()
            for i, (a, b) in enumerate(pairs):
                p, w, t, part_, _ = wear[a]
                if part_ in ('watch', 'unfastened'):
                    if (part_ == 'unfastened') != act_is_open(what.rsplit(' ', 1)[0]):
                        continue
                elif part_ and not extra:
                    continue
                if b not in solid:
                    q, v, f = inner[b] if b != 'skin' or not extra else worn_skin
                    solid[b] = Solid(it.person.skinned(m, v, q), f), v, f
                s, v, f = solid[b]
                q = it.person.skinned(m, w, p)
                near = np.flatnonzero((q > s.p.min(0)-.01).all(1) & (q < s.p.max(0)+.01).all(1))
                high, tri, share, _ = beneath(q[near], s, .015)
                bad = high < -.0003
                # Band and strap are made to press into the skin a little: their underside is not counted.
                if a in ('binding', 'watch', 'unfastened', 'waistband'):
                    if (a, b) not in sunk:
                        q0, v0, f0 = inner[b]
                        h0 = beneath(p, Solid(q0, f0), .015)[0]
                        sunk[a, b] = h0 < (.0030 if a == 'waistband' else .0008)
                    bad &= ~sunk[a, b][near]
                # A hand that lies against cloth touches it. Only what goes with the cloth is what it lies on.
                bad &= np.minimum((v[f[tri]]*share[..., None]).sum(1), w[near]).sum(1) > .35
                row[i] += bad.sum()
                if bad.sum() > worst.get((a, b), (0,))[0]:
                    k = np.flatnonzero(bad)[np.argmin(high[bad])]
                    worst[a, b] = bad.sum(), what, high[bad].min()*1000, p[near[k]].round(2).tolist()
    print('points of an outer layer behind what it lies on, 5 moments of each act')
    print(' '*28+''.join('%8s' % x for x in table))
    print('  %-26s' % 'skin out of swimwear'+''.join('%8d' % sum(x) for x in through.values()), '  of %d' % len(in_), most if any(map(sum, through.values())) else '')
    for i, (a, b) in enumerate(pairs):
        print('  %-26s' % (a+' / '+b)+''.join('%8d' % x[i] for x in table.values())+('   worst %d at %s, %.1f mm, at rest near %s' % worst[a, b] if (a, b) in worst else ''))


# What hangs beside something else and is not a layer on it, and what is sewn into something and may cross it.
LOOSE, SEWN = {'cord'}, {('binding', 'suit'), ('waistband', 'shorts'), ('hems', 'shorts'), ('pocket', 'shorts'), ('rib', 'tee'), ('tee hems', 'tee')}


def gather(it):
    """cloth.npz: everything that is made, as pack.py and shade.py read it."""
    parts = stored()
    out = dict(names=np.array([x['name'] for x in parts]))
    old = it.person.folder/'cloth.npz'
    if old.exists():
        d = np.load(old)
        out.update({k: d[k] for k in d.files if '_under' in k})
    for i, x in enumerate(parts):
        out.update({f'p{i}': x['p'].astype('f'), f'n{i}': x['n'].astype('f'), f'w{i}': four(x['w']).astype('f'), f't{i}': x['t'].astype(int), f'st{i}': x['st'].astype('f'),
                    f'hem{i}': x['hem'].astype('f'), f'seam{i}': x['seam'].astype('f'), f'tone{i}': x['tone'].astype('f'), f'kind{i}': x['kind'], f'part{i}': x['part']})
    np.savez(old, **out)
    print('cloth.npz', [(x['name'], x['part'], len(x['t'])) for x in parts], sum(len(x['t']) for x in parts), 'triangles')


NEAR = dict(armpit=('armpit', (.12, -.62, .12), (.13, -.06, -.17), .15), ribarm=('ribarm', (.05, -.70, .18), (.10, -.08, -.25), .20), collarbones=('collarbones', (.0, -.9, .25), (.0, -.03, -.16), .30), ribside=('ribside', (.55, -.9, .1), (.13, -.08, -.36), .26), armback=('armback', (.9, 1.3, .15), (.20, .05, -.26), .46), armback_r=('armback_r', (-.9, 1.3, .15), (-.20, .05, -.26), .46), front=('front', (-.4, -2.2, .1), 'pelvis', .78), lap=('lap', (.55, -1.2, .75), 'pelvis', .62), band=('band', (.12, -.9, .25), 'pelvis', .30), hem=('hem', (1.2, -1.1, .1), 'thigh_l', .50), edge=('edge', (-.55, -.9, .1), (-.10, -.12, -.36), .24), edgeleft=('edgeleft', (.2, -1.2, .0), (.20, .0, -.62), .30), strap=('strap', (.12, -.8, .5), (.06, -.02, -.17), .16), shoulder=('shoulder', (.25, -.45, .75), (.07, .03, -.15), .22), ribs=('ribs', (.15, -1.0, .15), (.10, -.1, -.42), .34), neckline=('neckline', (0, -1., .2), (0, -.1, -.27), .20), collar=('collar', (.10, -.9, .30), (.10, -.02, -.12), .26), neckside=('neckside', (-.5, -.9, .25), (-.08, -.02, -.14), .26), chest=('chest', (-.15, -1.3, .10), (0, -.05, -.24), .46), breast=('breast', (-.55, -1.1, .12), (.02, -.08, -.22), .22),
            left=('left', (1.5, -.9, .1), (.05, 0, -.30), .70), right=('right', (-1.5, -.9, .1), (-.05, 0, -.30), .70), rear=('rear', (.3, 1.7, .25), (0, .05, -.35), .95),
            hips=('hips', (-.5, -1.7, -.4), 'pelvis', .60), hipside=('hipside', (-1.6, -.5, .1), 'pelvis', .60), hipback=('hipback', (.4, 1.6, .1), 'pelvis', .60),
            wrist=('wrist', (-.05, -.55, .25), 'hand_l', .16), wristtop=('wristtop', (.25, -.30, .45), 'hand_l', .14), player=('player', (0, -.76, .10), (0, 0, -.13), .62),
            all=('all', (-.8, -3.2, .1), (0, 0, -.55), 1.75), allback=('allback', (1.0, 3.2, .2), (0, 0, -.55), 1.75))


def act_is_open(act):
    """Whether her watch hangs open in an act."""
    return act in ('sara.watch', 'sara.hold')


def view(it):
    """view <act> <seconds> [without=name,...] view ... : pictures of what is made so far."""
    rest = steps[steps.index('view')+1:]
    leave = next((x[8:].split(',') for x in rest if x.startswith('without=')), [])+(['watch' if act_is_open(rest[0]) else 'unfastened'])
    rest = [x for x in rest if not x.startswith('without=') and x != 'fast']
    act, s, views = rest[0], float(rest[1]), rest[2:]
    m = np.tile(np.eye(4), (27, 1, 1)) if act == 'rest' else it.person.moment(act, s)
    parts = [x for x in stored() if x['name'] not in leave and x['part'] not in leave]
    size = (700, 860) if FAST else (900, 1100)
    studio(it, parts, [NEAR.get(v, v) for v in views], OWN/f'{act}{s:g}', m, size=size, samples=16 if FAST else 40)


if __name__ == '__main__':
    it = Bather(NAME)
    for step_ in steps[1:]:
        if step_ in globals() and callable(globals()[step_]) and step_ in ('suit', 'blanket', 'wool_finish', 'watch', 'shorts', 'shorts_finish', 'tee', 'tee_finish', 'gather', 'mask', 'test', 'view'):
            begun = time.time()
            globals()[step_](it)
            print(step_, 'took %.0f s' % (time.time()-begun), flush=True)
            if step_ == 'view':
                break
