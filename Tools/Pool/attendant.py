"""The attendant at the desk of Lövvik simhall: Patrik, 38, in the staff shirt.

He is built here from the same CC0 body as everybody else, with the tailoring of
Tools/Cast/cast.py, but at the distance of a conversation. README.md tells the order
of the steps. Everything is made in the pose he stands in, in the metres of hall.py.

    blender -b --factory-startup -P Tools/Pool/attendant.py -- figure
"""
from pathlib import Path
import heapq, json, math, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

root = Path(__file__).resolve().parents[2]
folder = root/'work/pool/attendant'
folder.mkdir(parents=True, exist_ok=True)
steps = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []

NAME = 'patrik'
# A man of 38 who swims himself: broad in the shoulders, a little heavier than he was.
FIGURE = dict(height=1.815, belly=.020, shape=dict(
    gender_male=1, age_old=.26, weight_max=.24, muscle_max=.40, proportions_ideal=.25,
    face_nose_length_incr=.10, face_cheekbones_incr=.18, face_jaw_width_incr=.10, face_eye_size_decr=.10))
FACE = {
    'head': {'head-oval': .30, 'head-age-incr': .22, 'head-rectangular': .22, 'head-scale-depth-incr': .20},
    'forehead': {'forehead-temple-decr': .20, 'forehead-scale-vert-incr': .15},
    'nose': {'nose-hump-incr': .38, 'nose-width3-decr': .22, 'nose-point-down': .14, 'nose-scale-depth-incr': .18},
    'chin': {'chin-width-incr': .20, 'chin-prominent-incr': .22, 'chin-bones-incr': .30},
    'mouth': {'mouth-laugh-lines-in': .42, 'mouth-upperlip-volume-decr': .30, 'mouth-scale-horiz-incr': .12,
              'mouth-angles-up': .10},
    'eyes': {'eye-bag-incr': .30, 'eye-bag-out': .20, 'eye-eyefold-down': .30, 'eye-height2-decr': .12,
             'eye-trans-in': .10},
    'cheek': {'cheek-bones-incr': .22, 'cheek-inner-decr': .22, 'cheek-volume-decr': .15},
    'ears': {'ear-wing-incr': .14, 'ear-lobe-incr': .10},
    'neck': {'neck-scale-horiz-incr': .18, 'neck-scale-depth-incr': .10}}
MORPHS = ('jaw', 'purse', 'wide', 'press', 'lower', 'blink', 'slit', 'brow', 'knit', 'left', 'down')
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
PAIRED = ('eyes', 'cheek', 'ears')


def tailor():
    """The definitions of cast.py, for this one person."""
    path = root/'Tools/Cast/cast.py'
    source = path.read_text().split("\nif __name__=='__main__':")[0]
    head, rest = source.split('\nrigs={name:rigged(')
    rest = rest[rest.index('\nSKIN,CLOTH,HAIR,EYE='):]
    head, people = head.split('\nPEOPLE={')
    people = people[people.index('\ndef unit(v):'):]
    code = head+'\nPEOPLE={NAME:FIGURE}\n'+people+'\nrigs={NAME:rigged(FIGURE["shape"],FIGURE["height"],FIGURE["belly"])}\n'+rest
    space = dict(__file__=str(path), __name__='cast', NAME=NAME, FIGURE=FIGURE)
    argv, sys.argv = sys.argv, sys.argv[:1]
    exec(compile(code, str(path), 'exec'), space)
    sys.argv = argv
    # What is defined here goes before what cast.py calls the same.
    globals().update({k: v for k, v in space.items() if k not in globals()})


def featured():
    """The body with his own face. The change is felt by everything that sits on the head."""
    joints, place = rigs[NAME]
    k = FIGURE['height']/1.70
    scale = FIGURE['height']/np.ptp(body.shaped(FIGURE['shape'])[:, 2])
    index = numbered()
    change = np.zeros_like(body.base)
    for kind, names in FACE.items():
        for name, amount in names.items():
            for side in ('l-', 'r-') if kind in PAIRED else ('',):
                change += amount*scale*expression(side+name, index, kind)
    base = place(body)
    neck = joints['neck'][2]
    change *= smooth(neck-.01*k, neck+.045*k, base[:, 2])[:, None]
    near = KDTree(len(base))
    for i, v in enumerate(base):
        near.insert(Vector(v), i)
    near.balance()

    def moved(asset, more=None):
        q = place(asset, more)
        if asset is body:
            return q+change
        if asset not in human.values():
            return q
        if asset is human['Eyes']:
            # An eye keeps its form and goes along whole.
            for s in (-1, 1):
                own = q[:, 0]*s > 0
                c = q[own].mean(0)
                q[own] += np.mean([change[i] for _, i, d in near.find_n(Vector(c+[0, -.012*k, 0]), 60)], 0)
            return q
        return q+np.array([np.mean([change[i] for _, i, _ in near.find_n(Vector(v), 4)], 0) for v in q])
    return joints, moved, k, scale, index


def levels(o, count):
    """Coordinates of a mesh after subdivision, for any shape that is put on it."""
    m = o.modifiers.new('Finer', 'SUBSURF')
    m.levels = m.render_levels = count
    m.boundary_smooth = 'ALL'

    def of(a):
        put(o, a)
        bpy.context.view_layer.update()
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        b = np.empty(3*len(e.data.vertices), 'f')
        e.data.vertices.foreach_get('co', b)
        return b.reshape(-1, 3).astype(float)
    return of


def figure():
    """Body, face and expressions at rest, divided finely enough to be seen from two metres."""
    joints, place, k, scale, index = featured()
    p = place(body)
    w = condense(body, p, joints)
    shape = lambda name: expression(name, index)*scale
    slit = shape('eye-left-slit')+shape('eye-right-slit')
    lower = shape('mouth-depression')
    lower[:, 2] *= smooth(.002, .021, abs(p[:, 0]))
    press = shape('mouth-compression')
    press[:, 2] *= 1-smooth(.012, .020, abs(p[:, 0]))
    morphs = dict(
        jaw=gape*scale, purse=shape('mouth-pursing'), wide=shape('mouth-elevation')*.67+shape('mouth-retraction')*.73,
        press=press, lower=lower, blink=lids*scale, slit=slit,
        brow=shape('eyebrows-left-up')+shape('eyebrows-right-up'),
        knit=shape('eyebrows-left-down')+shape('eyebrows-right-down'),
        left=body.keys['look_left']*scale, down=body.keys['look_down']*scale)
    t = body.tris
    c = joints['head']
    # The head, and the arms from the middle of the upper arm outwards.
    arm = w[:, [B[b+'_'+s] for s in 'rl' for b in ('upper', 'fore', 'twist', 'hand', 'fingers', 'tips')]].sum(1)
    regions = dict(head=(p[:, 2] > joints['neck'][2]-.115*k) & (abs(p[:, 0]) < .15*k) & (arm < .3),
                   arms=arm > .55)
    out = dict(joints=np.array([joints[b] for b in BONES]), k=k, scale=scale)
    digits = np.stack([body.weight(f'{d}_0{i}_r')+body.weight(f'{d}_0{i}_l') for d in FINGERS for i in (1, 2, 3)], 1)
    for s in 'rl':
        def between(a, b):
            both = body.weight(a)*body.weight(b)
            return (p*both[:, None]).sum(0)/both.sum()
        out['knuckles_'+s] = np.array([[between('hand_'+s, f'{d}_01_{s}'), between(f'{d}_01_{s}', f'{d}_02_{s}'),
                                        between(f'{d}_02_{s}', f'{d}_03_{s}')] for d in FINGERS])
        out['hand_'+s] = np.array([joints[a+'_'+s] for a in ('ahead', 'palm', 'across')])
    for region, keep in regions.items():
        q = np.column_stack([p, w, body.uv]+[morphs[m] for m in morphs]+[digits])
        q, f = compact(q, t[keep[t].all(1)])
        o = sheet(region, q[:, :3], f, q[:, 3:30], q[:, 30:32])
        near = KDTree(len(q))
        for i, v in enumerate(q):
            near.insert(Vector(v[:3]), i)
        near.balance()
        order = np.array([near.find(Vector(v))[1] for v in coords(o)])
        base = coords(o)
        of = levels(o, 1)
        fine = of(base)
        deltas = {m: of(base+q[order, 32+3*i:35+3*i])-fine for i, m in enumerate(morphs)} if region == 'head' else {}
        if region == 'arms':
            # Which bone of which finger, for hands that are laid on the counter one finger at a time.
            own = q[order, 32+3*len(morphs):]
            deltas['fingers'] = np.concatenate([of(base+own[:, 3*i:3*i+3])-fine for i in range(5)], 1)
        put(o, base)
        activate(o)
        bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
        v, n, g, uv, f = triangles(o)
        near = KDTree(len(fine))
        for i, x in enumerate(fine):
            near.insert(Vector(x), i)
        near.balance()
        at = np.array([near.find(Vector(x))[1] for x in v])
        out.update({region+'_p': v, region+'_n': n, region+'_w': g, region+'_uv': uv, region+'_t': f})
        out.update({region+'_'+m: d[at] for m, d in deltas.items()})
        print(region, len(v), 'vertices', len(f), 'triangles')
    for name in ('Eyes', 'Teeth', 'Tongue', 'Eyelashes', 'Eyebrows'):
        a = human[name]
        q = place(a)
        out.update({name+'_p': q, name+'_n': surface_normals(q, a.tris), name+'_uv': a.uv, name+'_t': a.tris,
                    name+'_m': a.material})
        if name == 'Eyelashes':
            for m, keys in dict(blink=('blink_left', 'blink_right'), left=('look_left',), down=('look_down',)).items():
                out[name+'_'+m] = sum(a.keys[x] for x in keys)*scale
    # The whole body too, for the shirt to lie on.
    out.update(body_p=p, body_w=w, body_t=t, body_uv=body.uv)
    np.savez(folder/'figure.npz', **out)
    (folder/'rig.json').write_text(json.dumps({NAME: dict(bones=BONES, height=FIGURE['height'],
        joints={a: np.round(b, 5).tolist() for a, b in joints.items()})}, indent=1))


# ---------------------------------------------------------------- his place at the counter

COUNTER = 1.3975


def stood(p, w, r, at, rest):
    """A mesh carried by its joints, for one frame of rotations and places."""
    out = np.zeros_like(p)
    for j in range(len(BONES)):
        on = np.flatnonzero(w[:, j] > 0)
        out[on] += w[on, j:j+1]*((p[on]-rest[j])@r[j].T+at[j])
    return out


def laid(p, digits, knuckles, axes_, r, at, wrist, spread):
    """Lower each finger of a hand until its pad lies on the counter. At rest, in metres."""
    ahead, palm, across = axes_
    down = r.T@np.array([0, 0, -1.])
    lift = lambda q: (q-wrist)@-down+at[2]-COUNTER
    p = p.copy()
    for d, finger in enumerate(FINGERS):
        w = digits[:, 3*d:3*d+3]
        tip = w[:, 2] > .6

        def bent_(a):
            m = np.eye(4)
            moved = np.zeros_like(p)
            total = np.zeros(len(p))
            if finger == 'thumb':
                turns = [(turn(ahead, a*np.sign(np.cross(ahead, knuckles[0, 2]-knuckles[0, 0])@palm))), turn(across, .10), turn(across, .16)]
            else:
                turns = [turn(palm, spread[d])@turn(across, a), turn(across, -.20+.03*d), turn(across, -.16)]
            for i, (c, x) in enumerate(zip(knuckles[d], turns)):
                step = np.eye(4)
                step[:3, :3], step[:3, 3] = x, c-x@c
                m = m@step
                moved += w[:, i:i+1]*(p@m[:3, :3].T+m[:3, 3])
                total += w[:, i]
            return p*(1-total)[:, None]+moved
        low, high = -.75, 1.0
        for _ in range(26):
            a = (low+high)/2
            if np.quantile(lift(bent_(a)[tip]), .015) > .0002:
                low = a
            else:
                high = a
        p = bent_(a)
        print('   %-7s bends %.2f' % (finger, a), end='')
    print()
    return p


def bind():
    """Skin and face in the first frame of the act. The game moves them from there, so what is
    seen most is exactly what was modelled."""
    made = np.load(folder/'figure.npz')
    act = np.load(folder/'act.npz')
    r, at, rest = act['r'][0], act['p'][0], act['rest']
    out = {}
    w = made['head_w']
    out['head_p'], out['head_w'] = stood(made['head_p'], w, r, at, rest), w
    head = r[B['head']]
    for m in MORPHS:
        out['head_'+m] = made['head_'+m]@head.T
    for name in ('Eyes', 'Teeth', 'Tongue', 'Eyelashes'):
        out[name+'_p'] = (made[name+'_p']-rest[4])@head.T+at[4]
    for m in ('blink', 'left', 'down'):
        out['Eyelashes_'+m] = made['Eyelashes_'+m]@head.T

    p, w, digits = made['arms_p'].copy(), made['arms_w'].copy(), made['arms_fingers']
    for s, sign in (('r', -1), ('l', 1)):
        on = p[:, 0]*sign > 0
        j = [B[b+'_'+s] for b in ('hand', 'fingers', 'tips')]
        p[on] = laid(p[on], digits[on], made['knuckles_'+s], made['hand_'+s], r[j[0]], at[j[0]], rest[j[0]],
                     [0, -.05, -.01, .04, .10] if s == 'r' else [0, .02, 0, -.03, -.08])
        w[on, j[0]] += w[on][:, j[1:]].sum(1)
        w[np.ix_(on, j[1:])] = 0
        # An elbow that bends this far shows its point. The skin changes from one bone to the other sooner.
        u, f, t_ = (B[b+'_'+s] for b in ('upper', 'fore', 'twist'))
        both = w[on][:, [u, f]].sum(1)
        share = w[on, f]/np.maximum(both, 1e-6)
        share = share+(smooth(.24, .76, share)-share)*.85
        w[on, u], w[on, f] = both*(1-share), both*share
    q = stood(p, w, r, at, rest)
    f = made['arms_t']
    group = welded(q)
    lines = group[np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])]
    flat_ = np.zeros((group.max()+1, 3))
    flat_[group] = q
    near = np.min([np.linalg.norm(q-at[B['fore_'+s]], axis=1) for s in 'rl'], 0)
    q = q+(relax(lines, flat_, 5)[group]-q)*(1-smooth(.05, .09, near))[:, None]
    hands = w[:, [B['hand_r'], B['hand_l']]].sum(1) > .9
    print('the lowest skin over the counter', np.round((q[(q[:, 1] > -4.65)][:, 2].min()-COUNTER)*1000, 1), 'mm')
    out['arms_p'], out['arms_w'] = q, w
    out['body_p'] = stood(made['body_p'], made['body_w'], r, at, rest)
    np.savez(folder/'bound.npz', **out)


# ---------------------------------------------------------------- hair, brows, beard and lashes

# The hairline seen from above the head: the angle from the face towards the neck, and the height over
# the joint of the head where hair begins. It draws back a little at the temples and passes over the ears.
HAIRLINE = np.array([(0, .1275), (.22, .1285), (.42, .1345), (.58, .1330), (.72, .1190), (.88, .1000), (1.02, .0850),
                     (1.12, .0640), (1.17, .0400), (1.36, .0400), (1.44, .0900), (1.90, .0960), (2.02, .0560),
                     (2.14, .0180), (2.45, -.0060), (3.15, -.0140)])
rng = np.random.default_rng(41)


def around(q):
    """The angle from the face, 0 to pi, and the height of points given from the joint of the head."""
    return np.arctan2(abs(q[:, 0]), -(q[:, 1]+.015)), q[:, 2]


def growth(q):
    """How far inside the hairline a point is, in metres."""
    a, z = around(q)
    line = np.interp(a, *HAIRLINE.T)
    # The slope of the line turns heights into distances.
    slope = np.gradient(np.interp(np.linspace(0, 3.15, 316), *HAIRLINE.T), .01)/.08
    return (z-line)/np.sqrt(1+np.interp(a, np.linspace(0, 3.15, 316), slope)**2)


def scatter(p, t, n, density, count):
    """Points spread evenly over triangles, thinned by a density at each."""
    e = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    area = np.linalg.norm(e, axis=1)*density[t].mean(1)
    pick = np.searchsorted(np.cumsum(area)/area.sum(), rng.random(count*3))
    u, v = rng.random((2, count*3))
    u, v = np.where(u+v > 1, 1-u, u), np.where(u+v > 1, 1-v, v)
    b = np.stack([1-u-v, u, v], 1)
    x = (p[t[pick]]*b[..., None]).sum(1)
    # Keep the ones that are farthest apart: a coarse form of blue noise.
    order = KDTree(len(x))
    for i, a in enumerate(x):
        order.insert(Vector(a), i)
    order.balance()
    near = np.array([order.find_n(Vector(a), 2)[1][2] for a in x])
    keep = np.argsort(-near)[:count]
    keep = keep[rng.permutation(len(keep))]
    return x[keep], unit((n[t[pick]]*b[..., None]).sum(1))[keep], t[pick][keep, b[keep].argmax(1)]


def groom():
    made = np.load(folder/'figure.npz')
    c = made['joints'][4]
    p, n, t = made['head_p']-c, made['head_n'], made['head_t']
    skull = tree(p, t)
    out = dict(points=[], root=[], kind=[], width=[], start=[0], seed=[])

    def keep(curve, root, kind, width, seed):
        out['points'].append(curve)
        out['root'].append(np.full(len(curve), root))
        out['kind'].append(np.full(len(curve), kind))
        out['width'].append(width)
        out['seed'].append(np.full(len(curve), seed))
        out['start'].append(out['start'][-1]+len(curve))

    def ground(x):
        at, m, _, _ = skull.find_nearest(Vector(x))
        return np.array(at), np.array(m)

    crown = np.array([-.012, .052, .176])

    def flow(x, m):
        """Which way hair lies: it turns round the crown, falls on the sides, and on top it is
        brushed over from his left and up from the forehead."""
        away = x-crown
        d = away-m*(away@m)
        d /= np.linalg.norm(d)+1e-9
        whorl = np.cross(m, d)
        d = d+.55*whorl*math.exp(-(np.linalg.norm(away)/.035)**2)
        top = float(smooth(.108, .150, x[2]))*float(smooth(.060, .010, x[1]))
        part = .034
        over = np.array([-.92 if x[0] < part else .55, .10, .05])
        front = float(smooth(-.050, -.098, x[1]))
        over = over+front*np.array([.10, .42, .55])
        d = d*(1-top)+over*top*1.15
        low = float(smooth(.125, .070, x[2]))
        d = d*(1-low)+low*np.array([0, .30 if x[1] < .03 else -.05, -1.])
        d = d-m*(d@m)
        return d/(np.linalg.norm(d)+1e-9)

    def length(x):
        """Short round the ears and at the neck, a hand's breadth on top."""
        a, z = around(x[None])
        side = np.interp(z[0], [-.02, .03, .07, .10, .125, .145], [.004, .007, .011, .018, .030, .040])
        front = float(smooth(-.040, -.095, x[1]))*float(smooth(.115, .130, x[2]))
        return side*(1+.18*front)

    def grow(x, m, long, lift, high, steps, bend):
        """One hair from its root. It leaves the skin at an angle and settles at its own height."""
        path = [x-m*.0012]
        d = flow(x, m)
        step = long/steps
        way_ = d*math.cos(lift)+m*math.sin(lift)
        at = x.copy()
        for i in range(steps):
            at = at+way_*step
            g, k = ground(at)
            f = flow(g, k)
            up = (at-g)@k
            s = (i+1)/steps
            want = high*(1-(1-min(1, s*1.6))**2)
            way_ = way_*.42+(f*(1-.25*s)+bend*(.3+s))*.58+k*np.clip((want-up)/(step+1e-6), -.8, .8)*.75
            way_ /= np.linalg.norm(way_)
            if up < .0006:
                at = g+k*.0008
            path.append(at.copy())
        return np.array(path)

    # Guides first. Every hair leans towards the nearest one, more and more towards its tip.
    inside = growth(p)
    dense = smooth(-.0005, .0065, inside)*(p[:, 2] > -.025)
    ears = (abs(p[:, 0]) > .0785) & (p[:, 1] > -.036) & (p[:, 1] < .024) & (p[:, 2] < .094)
    dense[ears] = 0
    gx, gm, _ = scatter(p, t, n, dense*(.35+smooth(.09, .14, p[:, 2])), 900)
    guides = []
    for x, m in zip(gx, gm):
        long = length(x)*rng.uniform(.85, 1.12)
        high = np.interp(x[2], [.03, .09, .13, .16], [.0025, .0050, .0125, .0165])*rng.uniform(.6, 1.15)
        guides.append(grow(x, m, long, rng.uniform(.5, .95), high, 7, rng.normal(size=3)*.10))
    near = KDTree(len(gx))
    for i, x in enumerate(gx):
        near.insert(Vector(x), i)
    near.balance()
    count = 0
    for zone, amount in (('long', 8600), ('short', 9000)):
        high_ = smooth(.096, .112, p[:, 2]) if zone == 'long' else 1-smooth(.100, .116, p[:, 2])
        for x, m, r in zip(*scatter(p, t, n, dense*high_, amount)):
            steps_ = 6 if zone == 'long' else 3
            edge = float(np.interp(growth(x[None])[0], [0, .010, .022], [.45, .8, 1]))
            long = length(x)*rng.uniform(.72, 1.10)*edge
            high = np.interp(x[2], [.03, .09, .13, .16], [.0020, .0045, .0110, .0150])*rng.uniform(.15, 1.1)*edge
            q = grow(x, m, long, rng.uniform(.35, 1.0) if zone == 'long' else rng.uniform(.18, .60), high*(1 if zone == 'long' else .6), steps_, rng.normal(size=3)*(.10 if zone == 'long' else .16))
            # Not towards a hair on the other side of the parting.
            side_ = lambda y: y[0] < .034
            i = next((j for _, j, _ in near.find_n(Vector(x), 12) if side_(gx[j]) == side_(x)), near.find(Vector(x))[1])
            s = np.linspace(0, 1, len(q))[:, None]
            if zone == 'long' and rng.random() > .06:
                g = guides[i]
                u = np.linspace(0, 1, len(g))
                g = np.stack([np.interp(s[:, 0]*min(1, long/np.linalg.norm(np.diff(g, axis=0), axis=1).sum()), u, a) for a in g.T], 1)
                q = q+(g+(x-g[0])*(1-.75*s)-q)*(.80*s**.8)
            w = .00030*(1-.80*s[:, 0]**2) if zone == 'long' else .00024*(1-.7*s[:, 0]**2)
            keep(q, r, 0, w*rng.uniform(.75, 1.25), rng.random())
            count += 1
    print('hair', count)

    # Brows: four hundred hairs a side, upright at the nose and lying outwards after the arch.
    brow = made['Eyebrows_p']-c
    for side in (-1, 1):
        own = brow[brow[:, 0]*side > 0]
        x0, x1 = .0125, abs(own[:, 0]).max()-.004
        for _ in range(430):
            u = rng.beta(1.15, 1.25)
            x = x0+(x1-x0)*u
            band = own[abs(abs(own[:, 0])-x) < .007]
            middle, half = (band[:, 2].max()+band[:, 2].min())/2, np.interp(u, [0, .15, .6, 1], [.0034, .0042, .0034, .0012])
            v = np.clip(rng.normal(0, .55), -1.1, 1.1)
            hit = skull.ray_cast(Vector((side*x, -.3, middle+.0006+v*half)), Vector((0, 1, 0)), .5)
            at, m = np.array(hit[0]), np.array(hit[1])
            turn_ = np.interp(u, [0, .12, .45, 1], [1.25, .80, .22, -.30])-.55*v*float(smooth(.15, .5, u))
            d = np.array([side*math.cos(turn_), 0, math.sin(turn_)])+rng.normal(size=3)*.12
            d = unit(d-m*(d@m))
            long = rng.uniform(.0055, .0095)*np.interp(u, [0, .1, .8, 1], [.75, 1, .9, .6])
            q = []
            for s in np.linspace(0, 1, 4):
                a = at+d*long*s
                g, k_ = ground(a)
                q.append(g+k_*(.0002+.0011*math.sin(min(1, s*1.3)*math.pi*.75)))
            keep(np.array(q), skull_vertex(p, at), 1, .00019*np.array([.9, 1, .8, .25])*rng.uniform(.8, 1.2), rng.random())
    # The beard is a few days older than a shadow: dense on the chin and the lip, thin on the cheek.
    uv = made['head_uv']
    beard = bearded(p, uv)*(1-smooth(-.040, -.032, p[:, 1])*smooth(-.012, -.004, p[:, 2]))
    for x, m, r in zip(*scatter(p, t, n, beard*(p[:, 1] < .0), 6800)):
        d = np.array([.18*np.sign(x[0]), .20+(.5 if x[2] < -.045 else 0), -1.])
        if x[2] > -.012 and abs(x[0]) < .030:
            d = np.array([.75*x[0]/.02, -.1, -1.])
        d = d+rng.normal(size=3)*.30
        d = unit(d-m*(d@m))
        long = rng.uniform(.0028, .0058)
        q = np.array([x+(d*math.cos(.55*(1-.5*s))+m*math.sin(.55*(1-.5*s)))*long*s for s in (0, .55, 1)])
        q[0] -= m*.0004
        keep(q, r, 2, .00015*np.array([1, .9, .35])*rng.uniform(.8, 1.2), rng.random())
    # Lashes, from the cards of the body he is made of.
    q, uv, f = made['Eyelashes_p']-c, made['Eyelashes_uv'], made['Eyelashes_t']
    np.savez(folder/'hair.npz', **{k: np.concatenate(v) if k != 'start' else np.array(v) for k, v in out.items()}, beard=beard, scalp=np.clip(dense, 0, 1)*smooth(-.02, .06, p[:, 2]+.05))
    print({k: sum(a[0] == i for a in out['kind']) for i, k in enumerate(('hair', 'brow', 'beard'))}, out['start'][-1], 'points')


def skull_vertex(p, at):
    return int(((p-at)**2).sum(1).argmin())


def bearded(p, uv):
    """Where his beard grows, 0 to 1, on the sheet where the face lies on its side."""
    face = np.column_stack([uv[:, 0], abs(uv[:, 1]-.5176)])
    on = (uv[:, 0] > .70) & (uv[:, 1] > .30) & (uv[:, 1] < .74)
    cheek = np.interp(face[:, 1], [0, .018, .040, .070, .105, .135, .150], [.886, .886, .904, .909, .894, .858, .846])
    lips = 1-smooth(.98, 1.22, np.hypot((face[:, 0]-.911)/.0155, face[:, 1]/.0225))
    b = on*smooth(cheek-.003, cheek+.012, face[:, 0])*(1-smooth(.948, .972, face[:, 0]))*(1-smooth(.140, .152, face[:, 1]))*(1-lips)
    # Thin under the lower lip on both sides of the middle, and where the cheek folds.
    b = b*(1-.55*np.exp(-((face-[.930, .020])**2/np.array([.006, .010])**2).sum(1)))*(1-.35*np.exp(-((face-[.890, .062])**2/np.array([.018, .022])**2).sum(1)))
    return b


# ---------------------------------------------------------------- the staff shirt

def cached(o, frames, name):
    """Positions for every frame, as a file that Blender plays before it lets the cloth fall."""
    import struct
    path = folder/(name+'.pc2')
    with open(path, 'wb') as f:
        f.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, len(o.data.vertices), 1., 1., len(frames)))
        for p in frames:
            f.write(p.astype('<f4').tobytes())
    m = o.modifiers.new('Moves', 'MESH_CACHE')
    m.cache_format, m.filepath, m.frame_start = 'PC2', str(path), 1
    return m


def dress():
    """A short-sleeved piqué shirt. It is put on where he stands with his arms out, follows him to the
    counter and hangs there until it is still, so every fold comes from the way he leans."""
    joints, _, k, scale, _ = featured()
    _, place = rigs[NAME]
    made = np.load(folder/'figure.npz')
    act = np.load(folder/'act.npz')
    rest = act['rest']
    p, w, t = made['body_p'], made['body_w'], made['body_t']
    still = 46
    r = np.concatenate([act['into_r'], np.repeat(act['r'][:1], still, 0)])
    at = np.concatenate([act['into_p'], np.repeat(act['p'][:1], still, 0)])

    asset = wardrobe['shirt']
    q = place(asset)
    f = asset.tris
    g = condense(asset, q, joints)
    q = buttoned(asset, q, 1.36)
    n = surface_normals(q, f)
    q = q+n*.004
    st = flatten(q, f, g, joints)
    data = np.concatenate([q, g, st], 1)
    for field in trimmed(dict(rolled=.60), joints, k):
        data, f, h = slice_at(data, f, field(data[:, :3], data[:, 3:30]))
        data, f = compact(data, f[h[f].min(1) >= 0])
    q, g, st = data[:, :3], data[:, 3:30], data[:, 30:]
    o = sheet('Shirt', q, f, g, st)
    modify(o, 'SUBSURF', levels=1, boundary_smooth='ALL')
    # The body under it, with the groove of the spine and the navel filled as cloth would.
    arms = w[:, [B[b+'_'+s] for s in 'rl' for b in ('upper', 'fore', 'twist', 'hand', 'fingers', 'tips')]].sum(1)
    under = bridged(p, t, 26, (1-arms)*(1-smooth(joints['neck'][2]-.17*k, joints['neck'][2]-.09*k, p[:, 2])))
    form = tree(under, t)
    a = coords(o)
    # A pull-over: below the short placket the front is one piece, without the edges of a shirt that opens.
    slit = joints['neck'][2]-.215*k
    whole = (1-smooth(.020*k, .055*k, abs(a[:, 0])))*(a[:, 1] < joints['chest'][1])*smooth(slit+.02*k, slit-.01*k, a[:, 2])
    lines = edges(o)
    a = a+(relax(lines, a, 160)-a)*relax(lines, whole[:, None], 4)
    a = clear(a, form, .005)
    # The joints of the skin beneath, blurred. The sleeves follow the arms alone.
    near = KDTree(len(p))
    for i, v in enumerate(p):
        near.insert(Vector(v), i)
    near.balance()
    follow = np.array([np.mean([w[i] for _, i, _ in near.find_n(Vector(v), 6)], 0) for v in a])
    follow = relax(edges(o), follow, 10)
    put(o, a)
    rim = np.unique(boundary(o))
    rim = rim[(a[rim, 2] > joints['neck'][2]-.085*k) & (abs(a[rim, 0]) < .13*k)]
    away = np.sqrt(np.array([((a[rim]-v)**2).sum(1).min() for v in a]))
    pin = 1-smooth(.026*k, .052*k, away)
    # The placket is two layers thick, and the cloth lies over the shoulders with its own weight.
    pin = np.maximum(pin, .30*(1-smooth(.014*k, .030*k, abs(a[:, 0])))*(a[:, 1] < 0)*smooth(joints['neck'][2]-.24*k, joints['neck'][2]-.20*k, a[:, 2]))
    solid = bpy.data.objects.new('Under', bpy.data.meshes.new('Under'))
    solid.data.from_pydata(under.tolist(), [], t.tolist())
    scene.collection.objects.link(solid)
    frames = len(r)
    cached(solid, [stood(under, w, r[i], at[i], rest) for i in range(frames)], 'under')
    solid.modifiers.new('Contact', 'COLLISION')
    solid.collision.thickness_outer = .003
    solid.collision.cloth_friction = 3
    pins = o.vertex_groups.new(name='pin')
    for i in np.flatnonzero(pin > .01):
        pins.add([int(i)], float(pin[i]), 'REPLACE')
    hem = o.vertex_groups.new(name='stiff')
    ends = np.unique(boundary(o))
    ends = ends[abs(a[ends, 0]) > .15*k]
    far = np.sqrt(np.array([((a[ends]-v)**2).sum(1).min() for v in a]))
    for i in np.flatnonzero(far < .024*k):
        hem.add([int(i)], 1., 'REPLACE')
    cached(o, [stood(a, follow, r[i], at[i], rest) for i in range(frames)], 'shirt')
    m = o.modifiers.new('Drape', 'CLOTH')
    c = m.settings
    c.quality, c.mass, c.air_damping = 9, .30, 2.
    c.tension_stiffness = c.compression_stiffness = 16
    c.shear_stiffness, c.bending_stiffness = 7, .55
    # Piqué is thick, and it is doubled at the hems of the sleeves.
    c.bending_model = 'ANGULAR'
    c.vertex_group_bending, c.bending_stiffness_max = 'stiff', 4
    c.tension_damping = c.compression_damping = 10
    c.shear_damping = 7
    c.shrink_min = c.shrink_max = 0
    c.vertex_group_mass, c.pin_stiffness = 'pin', 1.6
    m.collision_settings.collision_quality = 4
    m.collision_settings.distance_min = .0024
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    print('shirt', len(a), 'points')
    for i in range(1, frames+1):
        scene.frame_set(i)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    b = np.empty(3*len(e.data.vertices), 'f')
    e.data.vertices.foreach_get('co', b)
    b = b.reshape(-1, 3).astype(float)
    assert np.isfinite(b).all()
    np.savez(folder/'drape.npz', p=b, start=a, follow=follow, tris=mesh_of(o)[1], edges=edges(o), rim=np.unique(boundary(o)),
             boundary=boundary(o), under=stood(under, w, r[-1], at[-1], rest), under_t=t, pin=pin)
    for x in ('under', 'shirt'):
        (folder/(x+'.pc2')).unlink()


# ---------------------------------------------------------------- collar, placket, buttons and badge

NAVY, WHITE_, TEAL_ = (.030, .055, .128), (.62, .61, .58), (.020, .150, .165)
KINDS = dict(skin=0, arm=1, cloth=2, tipped=3, button=4, plate=5, steel=6, eye=7, tooth=8, tongue=9)


def outline(w, h, r, n=7):
    """A rectangle with round corners, anticlockwise."""
    out = []
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for a in np.linspace(0, math.pi/2, n)+i*math.pi/2:
            out.append((x*(w/2-r)+r*math.cos(a), y*(h/2-r)+r*math.sin(a)))
    return np.array(out)


def slab(w, h, thick, r, edge, frame, at):
    """A plate with round corners and a small bevel. The third column of the frame looks away from the
    cloth. Points, normals, places on the front from 0 to 1, triangles."""
    rings = [(0, 0, 0), (0, thick-edge, 0), (edge*.3, thick-edge*.3, .7), (edge, thick, 1)]
    p, n, uv, first = [], [], [], []
    base = outline(w, h, r)
    side = unit(base-np.clip(base, [-w/2+r, -h/2+r], [w/2-r, h/2-r]))
    for inset, z, up in rings:
        q = base-side*inset
        first.append(sum(map(len, p)))
        p.append(np.column_stack([q, np.full(len(q), z)]))
        n.append(unit(np.column_stack([side*(1-up), np.full(len(q), up)])))
        uv.append(q/[w, h]+.5)
    m = len(base)
    i = np.arange(m)
    j = (i+1) % m
    f = [np.concatenate([np.stack([a+i, a+j, b+i], 1), np.stack([a+j, b+j, b+i], 1)]) for a, b in zip(first, first[1:])]
    # The face is a grid, so that light can lie unevenly on it.
    first.append(sum(map(len, p)))
    p.append(np.array([[0, 0, thick]]))
    n.append(np.array([[0, 0, 1.]]))
    uv.append(np.array([[.5, .5]]))
    f.append(np.stack([first[-2]+i, first[-2]+j, np.full(m, first[-1])], 1))
    p, n = np.concatenate(p), np.concatenate(n)
    return p@frame.T+at, n@frame.T, np.concatenate(uv), np.concatenate(f)


def sew():
    """The drape as cloth with thickness, and what is sewn and pinned to it."""
    joints, _, k, _, _ = featured()
    d = np.load(folder/'drape.npz')
    body_, bare = np.load(folder/'bound.npz'), np.load(folder/'figure.npz')
    q, t, g = d['p'], d['tris'], d['follow']
    o = sheet('Shirt', np.column_stack([q]), t, g, np.zeros((len(q), 2)), quads=True)
    # What the cloth was before it fell tells collar, sleeve and front apart.
    near = KDTree(len(q))
    for i, v in enumerate(q):
        near.insert(Vector(v), i)
    near.balance()
    index = np.array([near.find(Vector(v))[1] for v in coords(o)])
    start = d['start'][index]
    a = coords(o)
    rim = np.unique(boundary(o))
    inner = np.setdiff1d(np.arange(len(a)), rim)
    a = relax(boundary(o), a, 6, .5, fixed=inner)
    sleeve = smooth(.13*k, .17*k, abs(start[:, 0]))
    a = a+(relax(edges(o), a, 5, .5, fixed=rim)-a)*sleeve[:, None]
    a = relax(edges(o), a, 2, .5, fixed=rim)
    # Smoothing took some of the folds with it. Give them back beside the sleeves and above the
    # waist, but not in the sleeves, at the shoulders, along the buttons or where the badge will sit.
    away_ = np.hypot(start[:, 0]-.089*k, start[:, 2]-(joints['neck'][2]-.18*k))
    folds = smooth(joints['neck'][2]-.07*k, joints['neck'][2]-.14*k, start[:, 2])*smooth(.025*k, .07*k, abs(start[:, 0]))
    folds = relax(edges(o), (folds*(1-sleeve)*smooth(.06*k, .10*k, away_))[:, None], 4)
    a = a+1.6*(a-relax(edges(o), a, 30, .5, fixed=rim))*folds
    of = levels(o, 1)
    fine = of(a)
    begun = of(start)
    put(o, a)
    activate(o)
    bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
    under = tree(body_['body_p'], bare['body_t'])
    arms_ = tree(body_['arms_p'], bare['arms_t'])
    fine = clear(fine, under, .0035)
    # The arms are a mesh of their own that ends inside the shirt. Only the sleeves listen to it.
    fine = fine+(clear(fine, arms_, .0035)-fine)*smooth(.21*k, .25*k, abs(begun[:, 0]))[:, None]
    put(o, fine)
    neck = joints['neck']
    edge = np.unique(boundary(o))
    collar_ = edge[(begun[edge, 2] > neck[2]-.095*k) & (abs(begun[edge, 0]) < .13*k)]
    tip = begun[collar_][:, 2].min()
    line = np.array([v for v in boundary(o)])
    keep = lambda i: (abs(begun[i, 0]) > .15*k) | ((begun[i, 2] > neck[2]-.095*k) & (np.hypot(begun[i, 0], begun[i, 1]-neck[1]) > .068*k))
    line = line[keep(line[:, 0]) & keep(line[:, 1])]
    path = np.concatenate([fine[line[:, 0]]*(1-s)+fine[line[:, 1]]*s for s in np.linspace(0, 1, 5)])
    print('tipped', len(line), 'edges')
    trim = KDTree(len(path))
    for i, v in enumerate(path):
        trim.insert(Vector(v), i)
    trim.balance()
    modify(o, 'SOLIDIFY', thickness=.0021, offset=-1, use_rim=True, use_rim_only=True)
    p, n, w, _, f = triangles(o)
    low = p[f][:, :, 2].max(1) > 1.20
    data, f = compact(np.column_stack([p, n, w]), f[low])
    # The shirt goes on behind the counter, further down than anyone can see when he leans.
    data[:, 2] -= .06*smooth(1.375, 1.31, data[:, 2])
    front = tree(data[:, :3], f)
    dress_ = dresser(o)
    parts = []

    def lay(x, z, lift, facing_=(0, -1., 0)):
        h = front.ray_cast(Vector((x, -4., z)), Vector(facing_), 1.5)
        return np.array(h[0])+unit(np.array(h[1])+[0, .4, 0])*lift

    # The badge: his left side, over the heart. The plate rests on the highest folds beneath it.
    chest = act_['p'][0, B['chest']]
    w_, h_, thick = .086, .037, .0024
    middle = np.array([chest[0]-.088, 0, chest[2]+.150])
    spots = np.array([lay(middle[0]+x*w_/2, middle[2]+y*h_/2, 0) for x in np.linspace(-1, 1, 15) for y in np.linspace(-1, 1, 7)])
    c = spots.mean(0)
    _, _, axes_ = np.linalg.svd(spots-c)
    away = axes_[2]*np.sign(axes_[2]@[0, 1, 0])
    across = unit(np.array([-1., 0, 0])-away*(-away[0]))
    upward = np.cross(away, across)
    across, upward = across*math.cos(.035)+upward*math.sin(.035), upward*math.cos(.035)-across*math.sin(.035)
    frame = np.column_stack([across, upward, away])
    c = c+away*(np.quantile((spots-c)@away, .80)+.0004)
    # The cloth is pinned to it: under the plate it lies flat, and around it the folds find their way back.
    x = (data[:, :3]-c)@frame
    gap = np.hypot(np.maximum(abs(x[:, 0])-w_/2+.012, 0), np.maximum(abs(x[:, 1])-h_/2+.012, 0))
    held_ = np.exp(-(np.maximum(gap-.010, 0)/.026)**2)*smooth(.085, .055, gap)*(abs(x[:, 2]) < .03)*(data[:, 3:6]@away > .2)
    data[:, :3] -= away*((x[:, 2]+.0007)*held_)[:, None]
    fresh = surface_normals(data[:, :3], f)
    data[:, 3:6] = np.where(held_[:, None] > 0, fresh, data[:, 3:6])
    front = tree(data[:, :3], f)
    p1, n1, uv1, f1 = slab(w_, h_, thick, .0045, .0006, frame, c)
    if np.cross(p1[f1[0, 1]]-p1[f1[0, 0]], p1[f1[0, 2]]-p1[f1[0, 0]])@n1[f1[0, 0]] < 0:
        f1 = f1[:, ::-1]
    # One attitude for the whole plate: the mean of the cloth it is pinned to.
    own = dress_(spots).mean(0)
    own[own < .02] = 0
    own /= own.sum()
    # The cloth under it moves as it does.
    data[:, 6:33] += (own-data[:, 6:33])*held_[:, None]
    parts.append(('plate', p1, n1, np.tile(own, (len(p1), 1)), uv1, f1))
    # A clip of spring steel holds it. Its lip comes up behind the plate.
    p2, n2, uv2, f2 = slab(.0150, .0090, .0014, .0022, .0004, frame, c+upward*(h_/2-.0014)-away*.0006)
    if np.cross(p2[f2[0, 1]]-p2[f2[0, 0]], p2[f2[0, 2]]-p2[f2[0, 0]])@n2[f2[0, 0]] < 0:
        f2 = f2[:, ::-1]
    parts.append(('steel', p2, n2, np.tile(own, (len(p2), 1)), uv2, f2))
    print('badge at', c.round(3), 'looks', away.round(2), 'on', {BONES[i]: round(float(v), 2) for i, v in enumerate(own) if v > 0})

    # The placket, two layers more, with its two buttons.
    x0 = np.median(fine[(abs(begun[:, 0]) < .006*k) & (begun[:, 1] < neck[1]-.05*k) & (begun[:, 2] > neck[2]-.24*k) & (begun[:, 2] < neck[2]-.12*k), 0])
    top_ = fine[(abs(begun[:, 0]) < .008*k) & (begun[:, 1] < neck[1]-.02*k) & (begun[:, 2] < neck[2]-.02*k), 2].max()
    xs = np.array([-.0165, -.0160, -.0130, -.0065, 0, .0065, .0130, .0160, .0165])
    lifts = np.array([-.0006, .0012, .0017, .0018, .0018, .0018, .0017, .0012, -.0006])
    zs = np.linspace(top_-.003, top_-.112, 40)
    grid_ = np.array([[lay(x0+x, z, l*(1 if 0 < i < 39 else -.3)) for x, l in zip(xs, lifts)] for i, z in enumerate(zs)])
    for _ in range(3):
        grid_[1:-1] = (grid_[:-2]+2*grid_[1:-1]+grid_[2:])/4
    p3, f3 = grid(grid_)
    f3 = facing(p3, f3, lambda c_: np.tile([0, 1., 0], (len(c_), 1)))
    hem_ = np.minimum(np.tile(.0165-abs(xs), 40), np.repeat(np.minimum(zs-zs[-1], .02), 9))
    parts.append(('cloth', p3, surface_normals(p3, f3), dress_(p3), np.column_stack([hem_, np.zeros(len(p3))]), f3))
    for z in (top_-.030, top_-.078):
        c_ = lay(x0, z, .0018)
        h = front.ray_cast(Vector((x0, -4., z)), Vector((0, -1, 0)), 1.5)[1]
        e = np.array(h)
        u = unit(np.cross(e, [0, 0, 1.]))
        fr = np.column_stack([u, np.cross(e, u), e])
        p4, f4 = turned([(0, .0002), (.0056, .0002), (.0060, .0012), (.0055, .0023), (.0042, .0021), (.0036, .0016), (0, .0016)], 18, fr, c_)
        n4 = surface_normals(p4, f4)
        if (n4@e).mean() < 0:
            f4, n4 = f4[:, ::-1], -n4
        parts.append(('button', p4, n4, dress_(p4), np.zeros((len(p4), 2)), f4))

    # Smaller triangles around what lies on the cloth, for its shadow to fall on.
    for reach, longest in ((.016, .0050), (.011, .0026), (.008, .0016)):
        x = (data[:, :3]-c)@frame
        gap = np.maximum(abs(x[:, 0])-w_/2, abs(x[:, 1])-h_/2)
        on = (abs(gap) < reach) & (abs(x[:, 2]) < .03)
        gap2 = np.where((data[:, 2] < top_+.01) & (data[:, 2] > zs[-1]-.02) & (data[:, 1] > c[1]-.05), abs(abs(data[:, 0]-x0)-.0165), 9)
        on |= gap2 < reach*.6
        long = np.linalg.norm(data[f][:, [0, 1, 2], :3]-data[f][:, [1, 2, 0], :3], axis=2).max(1)
        data, f = finer(data, f, on[f].any(1) & (long > longest))
    p, n, w = data[:, :3], unit(data[:, 3:6]), data[:, 6:33]
    hem = np.array([trim.find(Vector(v))[2] for v in p])
    # What lies under the collar is near its edge too, but not along the cloth.
    group = welded(p)
    links = [[] for _ in range(group.max()+1)]
    for a_, b_ in {tuple(sorted((int(group[i]), int(group[j])))) for x in f for i, j in ((x[0], x[1]), (x[1], x[2]), (x[2], x[0]))}:
        if a_ != b_:
            links[a_].append(b_)
            links[b_].append(a_)
    place = np.zeros((len(links), 3))
    place[group] = p
    along = np.full(len(links), 9.)
    start_ = np.full(len(links), 9.)
    np.minimum.at(start_, group, hem)
    # A hem is long. Where the collar only touches the shirt, a few points are as near to its edge.
    close = start_ < .0030
    mark = np.zeros(len(links), int)
    for i in np.flatnonzero(close):
        if mark[i] == 0:
            found, todo = [int(i)], [int(i)]
            mark[i] = 1
            while todo:
                for j in links[todo.pop()]:
                    if close[j] and mark[j] == 0:
                        mark[j] = 1
                        found.append(j)
                        todo.append(j)
            mark[found] = len(found)
    queue = [(float(v), i) for i, v in enumerate(start_) if v < .0012 and mark[i] > 150]
    heapq.heapify(queue)
    for v, i in queue:
        along[i] = v
    while queue:
        v, i = heapq.heappop(queue)
        if v > along[i] or v > .08:
            continue
        for j in links[i]:
            w_2 = v+float(np.linalg.norm(place[i]-place[j]))
            if w_2 < along[j]:
                along[j] = w_2
                heapq.heappush(queue, (w_2, j))
    hem = np.where(along[group] < hem*1.45+.002, hem, .05)
    # Behind the neck the collar hangs down onto the shoulders, or the wall shows under it when he turns.
    p[:, 2] -= .014*smooth(.030, 0, hem)*smooth(-4.848, -4.866, p[:, 1])*(p[:, 2] > 1.85)
    parts.insert(0, ('tipped', p, n, w, np.column_stack([np.minimum(hem, .05), np.zeros(len(p))]), f))
    out = dict(names=np.array([a[0] for a in parts]))
    for i, a in enumerate(parts):
        for key, x in zip(('p', 'n', 'w', 'uv', 't'), a[1:]):
            out[f'{key}{i}'] = x
        print(a[0], len(a[1]), 'points')
    out.update(badge=np.column_stack([frame, c]), badge_own=own)
    np.savez(folder/'cloth.npz', **out)


# ---------------------------------------------------------------- the light of the hall

GLANCE = 8.8                       # seconds into the act: he looks at the queue
SHADES = dict(skin=(.50, .33, .25), tipped=NAVY, cloth=NAVY, button=(.5, .5, .47), plate=(.75, .75, .73), steel=(.35, .35, .34))


def hall():
    """hall.py without its pictures. Kept in a file, as it takes a while to put up."""
    import os
    path = folder/'hall.blend'
    if not path.exists():
        os.environ.update(WIDTH='1600', SHOTS='none')
        source = root/'Tools/Pool/hall.py'
        exec(compile(source.read_text(), str(source), 'exec'), dict(__file__=str(source), __name__='hall'))
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    import addon_utils
    addon_utils.enable('cycles')
    gpu = bpy.context.preferences.addons['cycles'].preferences
    gpu.compute_device_type = 'METAL'
    gpu.get_devices()
    for d in gpu.devices:
        d.use = d.type == 'METAL'
    return bpy.context.scene


class Pose:
    """Everything of him at one moment of the act, counted from its first frame."""
    def __init__(self, seconds):
        i = round(seconds*30)
        r0, p0 = act_['r'][0], act_['p'][0]
        self.r = act_['r'][i]@np.swapaxes(r0, 1, 2)
        self.t = act_['p'][i]-np.einsum('jab,jb->ja', self.r, p0)

    def __call__(self, p, w):
        return sum(w[:, j:j+1]*(p@self.r[j].T+self.t[j]) for j in range(len(BONES)))

    def head(self, p):
        return p@self.r[B['head']].T+self.t[B['head']]


def people_(mouth=0, blink=0):
    """His parts in the first frame: name, points, weights (or none for what the head carries), triangles, colour."""
    made, b, c = (np.load(folder/(n+'.npz')) for n in ('figure', 'bound', 'cloth'))
    face = b['head_p']+mouth*(b['head_jaw']+.5*b['head_lower'])+blink*b['head_blink']
    out = [('head', face, b['head_w'], made['head_t'], SHADES['skin']),
           ('arms', b['arms_p'], b['arms_w'], made['arms_t'], SHADES['skin'])]
    for i, n in enumerate(c['names']):
        out.append((f'cloth{i}', c[f'p{i}'], c[f'w{i}'], c[f't{i}'], SHADES[str(n)]))
    drop = mouth*b['head_jaw'][np.argmin(((b['head_p']-b['Teeth_p'][b['Teeth_p'][:, 2].argmin()])**2).sum(1))]
    teeth = b['Teeth_p'].copy()
    group = islands(len(teeth), made['Teeth_t'])
    low = np.array([teeth[group == g][:, 2].mean() for g in range(group.max()+1)])
    teeth[(low < (low.min()+low.max())/2)[group]] += drop
    out.append(('Eyes', b['Eyes_p'], None, made['Eyes_t'][made['Eyes_m'] != 2], (.65, .62, .58)))
    out.append(('Teeth', teeth, None, made['Teeth_t'], (.6, .55, .48)))
    out.append(('Tongue', b['Tongue_p']+drop, None, made['Tongue_t'], (.4, .18, .15)))
    return out


def stand(scene, pose, mouth=0, blink=0, tag='', hair=True):
    """Put him in the hall. Points at a seam of the texture are one here, for smooth light."""
    out = {}
    for name, p, w, t, colour in people_(mouth, blink):
        q = pose.head(p) if w is None else pose(p, w)
        group = welded(p)
        first = np.unique(group, return_index=True)[1]
        g = group[t]
        g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 2] != g[:, 0])]
        m = bpy.data.meshes.new(tag+name)
        m.from_pydata(q[first].tolist(), [], g.tolist())
        m.polygons.foreach_set('use_smooth', np.ones(len(g), bool))
        s = bpy.data.materials.new(tag+name)
        s.use_nodes = True
        n = s.node_tree.nodes['Principled BSDF']
        n.inputs['Base Color'].default_value = (*colour, 1)
        n.inputs['Roughness'].default_value = .5
        n.inputs['Specular IOR Level'].default_value = .4
        m.materials.append(s)
        c = m.color_attributes.new('light', 'FLOAT_COLOR', 'POINT')
        m.color_attributes.active_color = c
        o = bpy.data.objects.new(tag+name, m)
        scene.collection.objects.link(o)
        out[name] = (o, group)
    if hair:
        h = np.load(folder/'hair.npz')
        p = pose.head(h['points']@act_['r'][0, B['head']].T+act_['p'][0, B['head']])
        c = bpy.data.hair_curves.new('Hair')
        c.add_curves(np.diff(h['start']).tolist())
        c.points.foreach_set('position', p.astype('f').ravel())
        c.points.foreach_set('radius', (h['width']*.5).astype('f'))
        s = bpy.data.materials.new('Hair')
        s.use_nodes = True
        s.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.09, .055, .032, 1)
        c.materials.append(s)
        o = bpy.data.objects.new('Hair', c)
        scene.collection.objects.link(o)
        out['Hair'] = (o, None)
    return out


def light():
    """The light on every point of him, from the lamps and the windows of the hall and from what they
    fall on: as he looks at the player, as he looks at the queue, and with mouth open and lids closed."""
    import time
    out = {}
    for key, seconds, mouth, blink in (('a', 0, 0, 0), ('b', GLANCE, 0, 0), ('c', 0, .65, 1)):
        begun = time.time()
        scene = hall()
        made = stand(scene, Pose(seconds), mouth, blink)
        scene.cycles.use_adaptive_sampling = False
        scene.cycles.max_bounces = 6
        scene.render.bake.target = 'VERTEX_COLORS'
        scene.render.bake.use_clear = True
        for name, (o, group) in made.items():
            if group is None or (key == 'c' and name not in ('head', 'Teeth', 'Tongue', 'Eyes')):
                continue
            activate(o)
            # Smooth cloth shows every grain of noise.
            scene.cycles.samples = 1024 if name == 'cloth0' else 288
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target='VERTEX_COLORS')
            c = np.empty(4*len(o.data.vertices), 'f')
            o.data.color_attributes['light'].data.foreach_get('color', c)
            out[f'{key}_{name}'] = c.reshape(-1, 4)[group, :3]
        print(key, 'mean light', {n: out[f'{key}_{n}'].mean(0).round(3).tolist() for n in ('head', 'arms', 'cloth0', 'Eyes') if f'{key}_{n}' in out},
              round(time.time()-begun), 's')
    np.savez(folder/'light.npz', **out)


def probe():
    """All that can be seen from where his face is, his own shirt and arms included."""
    scene = hall()
    made = stand(scene, Pose(0), hair=False)
    for n in ('head', 'Eyes', 'Teeth', 'Tongue'):
        made[n][0].hide_render = True
    cam = scene.camera
    cam.data.type, cam.data.panorama_type = 'PANO', 'EQUIRECTANGULAR'
    cam.data.dof.use_dof = False
    cam.data.clip_start = .01
    cam.location = Vector(act_['p'][0, B['head']]+[0, .10, .07])
    cam.rotation_euler = (math.pi/2, 0, 0)
    for o in scene.objects:
        if o.type == 'LIGHT':
            o.visible_camera = True
    scene.render.resolution_x, scene.render.resolution_y = 512, 256
    scene.cycles.samples = 256
    form = scene.render.image_settings
    form.file_format, form.color_depth = 'OPEN_EXR', '32'
    scene.render.filepath = str(folder/'probe.exr')
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(scene.render.filepath)
    a = np.empty(512*256*image.channels, 'f')
    image.pixels.foreach_get(a)
    np.save(folder/'probe.npy', a.reshape(256, 512, -1)[::-1, :, :3])


def plate():
    """Desk.jpg once more, with his shadow and his reflection in the varnish but without him."""
    import os
    scene = hall()
    made = stand(scene, Pose(0))
    for o, _ in made.values():
        o.visible_camera = False
    cam = scene.camera
    cam.location = (8.47, -2.611, 1.922)
    cam.rotation_euler = (Vector((8.44, -5.56, 1.687))-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens, cam.data.dof.use_dof = 35, True
    cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = 2.8, 2.136
    scene.view_settings.exposure = -.67
    scene.render.resolution_x, scene.render.resolution_y = 2280, 1140
    scene.cycles.samples = int(os.environ.get('SAMPLES', 64))
    scene.render.image_settings.file_format, scene.render.image_settings.quality = 'JPEG', 96
    scene.render.filepath = str(root/'Sources/Kitchen/Stage/Pool/Desk.jpg')
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    tailor()
    act_ = np.load(folder/'act.npz') if (folder/'act.npz').exists() else None
    for step in steps:
        globals()[step]()
