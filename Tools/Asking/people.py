"""What the player sees of themselves on the wall: both hands, a jumper from cuff to cuff and down to its hem, and jeans.

    /usr/bin/python3 Tools/Asking/people.py body      # a body halfway between Sara and Johan, and how it sits
    /usr/bin/python3 Tools/Asking/people.py hand      # the hand and its sheet
    b() { blender -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Asking/people.py -- "$@"; }
    b dress                                           # the jeans and then the jumper fall as they sit, five minutes
    /usr/bin/python3 Tools/Asking/people.py sew       # back to the pose of the joints, with cuffs, stitches and seams
    b shade
    /usr/bin/python3 Tools/Asking/people.py pack      # Asking/You.bin, .json, .jpg and Asking/Cast.bin, .json

Nobody else is made here: Elin wears what she has in Boathouses/Cast, Maj what she has in Closing. The body is only
what the clothes fall on. No picture and no file has more of it than a hand and the wrist inside its cuff.
Everything in between lies in work/tmp/asking/people/you. The joints are those of `own_rig` in acts.py.
"""
from pathlib import Path
import json, sys, time

sys.dont_write_bytecode = True
import numpy as np

root = Path(__file__).resolve().parents[2]
stage = root/'Sources/Kitchen/Stage'
near = root/'work/near'
OWN = root/'work/tmp/asking/people/you'
OUT = stage/'Asking'
sys.path[:0] = [str(root/'Tools/Near'), str(root/'Tools/Asking')]
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]

BONES = ['pelvis', 'spine', 'chest', 'neck', 'head']+[b+'_'+s for s in 'rl' for b in
         ('clavicle', 'upper', 'fore', 'twist', 'hand', 'fingers', 'tips', 'thigh', 'calf', 'foot', 'toes')]
B = {b: i for i, b in enumerate(BONES)}
UP = {'spine': 'pelvis', 'chest': 'spine', 'neck': 'chest', 'head': 'neck',
      **{a+'_'+s: (b if b in ('chest', 'pelvis') else b+'_'+s) for s in 'rl' for a, b in
         (('clavicle', 'chest'), ('upper', 'clavicle'), ('fore', 'upper'), ('twist', 'fore'), ('hand', 'twist'), ('fingers', 'hand'), ('tips', 'fingers'),
          ('thigh', 'pelvis'), ('calf', 'thigh'), ('foot', 'calf'), ('toes', 'foot'))}}
KNIT, DENIM = (.052, .066, .086), (.0175, .0205, .0290)       # dark grey-blue wool, and jeans that have hardly been washed
WHERE = ('you.open', 0.), ('you.flick', .70), ('you.rest', 0.)
WRIST = -.075                           # as far up the arm there is skin, in metres from the wrist
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smooth(a, b, x):
    k = np.clip((x-a)/(b-a), 0, 1)
    return k*k*(3-2*k)


def normals(p, t):
    group = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel()
    n = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    out = np.zeros((group.max()+1, 3))
    for i in range(3):
        np.add.at(out, group[t[:, i]], n)
    return unit(out)[group]


def lent(p, source, values, k=6):
    """What the nearest of some points carry, more of it the nearer they are."""
    from scipy.spatial import cKDTree
    d, i = cKDTree(source).query(p, k=k)
    w = 1/np.maximum(d, 1e-5)**2
    w /= w.sum(1, keepdims=True)
    return (w[..., None]*values[i]).sum(1)


# ---------------------------------------------------------------- the body

def body():
    import acts
    from acting import Actor, load
    a, b = (np.load(near/w/'figure.npz') for w in ('sara', 'johan'))
    assert (a['body_t'] == b['body_t']).all()
    J = Actor('you').J
    rest = np.array([J[k] for k in BONES])
    assert abs(rest-.5*(a['rest']+b['rest'])).max() < 2e-3, 'the rig is not the one in acts.py'
    made, poses = load(acts.OUT), []
    for act, s in WHERE:
        f = made[act]
        i = min(len(f)-1, round(s*30))
        poses.append(np.concatenate([f.r[i], f.p[i][:, :, None]], 2))
    f = made['you.flick']
    wrists = [np.concatenate([f.r[i], f.p[i][:, :, None]], 2) for i in range(0, len(f), 2)]
    OWN.mkdir(parents=True, exist_ok=True)
    np.savez(OWN/'body.npz', p=.5*(a['body_p']+b['body_p']), w=.5*(a['body_w']+b['body_w']), t=a['body_t'], rest=rest, poses=np.array(poses), wrists=np.array(wrists+poses),
             half=.5*(b['body_p']-a['body_p']), hers=a['body_p'])
    print('body', len(a['body_p']), 'points, height', round(float(np.ptp(.5*(a['body_p']+b['body_p'])[:, 2])), 3))


# ---------------------------------------------------------------- the hand

# Between the two of them. Somebody of thirty who works indoors: no spots of age, veins one hardly sees.
SKIN = dict(skin=(.612, .424, .335), ruddy=.6, seed=31, tan=.5)
SPOTS = .45                             # how much of the freckles there is


def hand():
    import skin
    from PIL import Image
    from scipy.ndimage import map_coordinates
    d, h = np.load(OWN/'body.npz'), np.load(near/'sara/arms.npz')
    f = np.load(near/'sara/figure.npz')
    wrist, elbow = d['rest'][B['hand_r']], d['rest'][B['fore_r']]
    # Her hand with every fold and nail, moved halfway to the size and shape of his.
    side = h['p'][:, 0] < 0
    own = d['hers'][:, 0] < -.1
    p = np.where(side[:, None], h['p'], 0.)
    p[side] += lent(h['p'][side], d['hers'][own], d['half'][own])
    along = (p-wrist)@unit(wrist-elbow)
    t = h['t'][(side & (along > WRIST))[h['t']].all(1)]
    keep, t = np.unique(t, return_inverse=True)
    t = t.reshape(-1, 3)
    p, uv, marks = p[keep], h['uv'][keep], np.clip(h['marks'][keep], 0, 1)
    arm = f['arms_p'][:, 0] < 0
    w = lent(h['p'][keep], f['arms_p'][arm], f['arms_w'][arm], 4)
    n = normals(p, t)
    np.savez(OWN/'arms.npz', p=p, n=n, uv=uv, t=t, marks=marks)
    photo = np.array(Image.open(stage/'skin_albedo.jpg').convert('RGB'))/255.
    size = photo.shape[0]
    look = lambda x: np.stack([map_coordinates(photo[..., i], [x[..., 1]*size-.5, x[..., 0]*size-.5], order=1, mode='nearest') for i in range(3)], -1)**2.2
    cloud = skin.clouds(SKIN['seed'])
    spots = [(at, r, dark*SPOTS, a, b) for at, r, dark, a, b in skin.sunspots(p, n, marks, [wrist], SKIN) if r < .0016]
    tint = skin.limbs(p, n, marks, uv, [wrist], spots, SKIN, cloud, look)
    # The sheet has room for two hands. This one takes all of it.
    box = skin.HANDS.copy()
    box[2] = (skin.HANDS[0]+skin.HANDS[2])/2
    skin.HANDS, own_ = box, skin.fractal
    skin.fractal = lambda shape, cell, seed, octaves=4: own_(shape, cell*1.7, seed, octaves)
    skin.hand_sheet(OWN, [wrist], spots, SKIN, cloud, look)
    st = uv.copy()
    st[:, 0] = box[0]+(uv[:, 0]-box[0])*2
    np.savez(OWN/'hand.npz', p=p, n=n, w=w, t=t, st=st, tint=tint)
    print('hand', len(p), 'points', len(t), 'triangles, long', round(float(np.linalg.norm(p-wrist, axis=1).max()), 3))



# ---------------------------------------------------------------- the clothes

def skinned(m, rest, p, w):
    return np.einsum('pj,jab,pjb->pa', w, m[:, :, :3], p[:, None]-rest[None])+w@m[:, :, 3]


def unskinned(m, rest, p, w):
    """Where a point has to be in the pose of the rig to come to `p`."""
    r = np.einsum('pj,jab->pab', w, m[:, :, :3])
    c = w@m[:, :, 3]-np.einsum('pj,jab,jb->pa', w, m[:, :, :3], rest)
    return np.linalg.solve(r, (p-c)[..., None])[..., 0]


def evened(x, f, edge, rounds):
    """The smallest crumples ironed out. An edge is only drawn straight along itself."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]])
    e = np.unique(np.sort(e[e[:, 0] != e[:, 1]], 1), axis=0)
    e = e[edge[e[:, 0]] == edge[e[:, 1]]]
    many = np.maximum(np.bincount(e.ravel(), minlength=len(x)), 1)[:, None]
    for k in range(2*rounds):
        z = np.zeros_like(x)
        np.add.at(z, e[:, 0], x[e[:, 1]])
        np.add.at(z, e[:, 1], x[e[:, 0]])
        x = x+np.where((z != 0).any(1)[:, None], z/many-x, 0)*(.50, -.52)[k % 2]
    return x


def cut(p, n, w, t, on, ease, closed=None):
    """Cloth cut after a part of the body, `ease` off the skin and in small even pieces: points, weights and faces.
    An edge above `closed` is filled, as the end of a cushion is."""
    import bmesh, bpy
    f = t[on[t].all(1)]
    keep, f = np.unique(f, return_inverse=True)
    f = f.reshape(-1, 3)
    # Points that only lie on two sides of a seam of the skin are one here.
    _, first, one = np.unique(np.round(p[keep], 5), axis=0, return_index=True, return_inverse=True)
    f = one.ravel()[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    keep = keep[first]
    mesh = bpy.data.meshes.new('cut')
    mesh.from_pydata((p[keep]+n[keep]*ease[keep][:, None]).tolist(), [], f.tolist())
    b = bmesh.new()
    b.from_mesh(mesh)
    b.verts.ensure_lookup_table()
    layer = [b.verts.layers.float.new(x) for x in BONES]
    for v, x in zip(b.verts, w[keep]):
        for l, y in zip(layer, x):
            v[l] = y
    if closed is not None:
        top = [e for e in b.edges if e.is_boundary and min(v.co.z for v in e.verts) > closed]
        lid = bmesh.ops.holes_fill(b, edges=top, sides=0)['faces']
        lid = bmesh.ops.triangulate(b, faces=lid)['faces']
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        assert not [e for e in b.edges if e.is_boundary and min(v.co.z for v in e.verts) > closed], 'open above'
    bmesh.ops.join_triangles(b, faces=b.faces[:], angle_face_threshold=.9, angle_shape_threshold=.9)
    for _ in range(2):
        bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=1, use_grid_fill=True, smooth=1.)
        for _ in range(3):
            bmesh.ops.smooth_vert(b, verts=[v for v in b.verts if not v.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    b.verts.ensure_lookup_table()
    q = np.array([v.co for v in b.verts])
    s = np.maximum(np.array([[v[l] for l in layer] for v in b.verts]), 0)
    faces = np.array([([v.index for v in x.verts]+[x.verts[-1].index])[:4] for x in b.faces if len(x.verts) < 5])
    edge = np.array([v.is_boundary for v in b.verts])
    b.free()
    return q, s/s.sum(1, keepdims=True), faces, edge


ARMS = {s: [B[b+'_'+s] for b in ('upper', 'fore', 'twist', 'hand', 'fingers', 'tips')] for s in 'rl'}
HEM = .905                              # where the jumper ends, in metres above the soles of somebody who stands


def jumper(d):
    """The whole of it, from cuff to cuff and from the hem to the neck, where it is closed: there is no head in it. One
    mesh, so that its three pieces have the same points along the seams."""
    p, w, t, rest = d['p'], d['w'], d['t'], d['rest']
    n = normals(p, t)
    arm = w[:, ARMS['r']+ARMS['l']].sum(1)
    on, ease = (p[:, 2] > HEM) & (p[:, 2] < rest[B['neck']][2]+.03) & (w[:, B['head']] < .3), np.interp(p[:, 2], [HEM, HEM+.05, 1.05, 1.25], [.021, .027, .024, .016])
    for s in 'rl':
        b, c = rest[B['fore_'+s]], rest[B['hand_'+s]]
        own = w[:, ARMS[s]].sum(1) > .3
        fore, end = (p-b)@unit(c-b), np.linalg.norm(c-b)-.050
        on &= ~own | (fore < end)
        on |= own & (fore < end) & (fore > -.1)
        # Wide over the forearm, and gathered where the cuff begins.
        ease = np.where(own, ease+(np.where(fore > 0, np.interp(fore, [0, end-.045, end-.012, end], [.019, .021, .017, .006]), .018)-ease)*smooth(.3, .7, w[:, ARMS[s]].sum(1)), ease)
    q, s, f, edge = cut(p, n, w, t, on, ease, closed=rest[B['chest']][2]+.1)
    side = np.zeros(len(f), int)
    for k, a in ((1, 'r'), (2, 'l')):
        side[s[f].mean(1)[:, ARMS[a]].sum(1) > .5] = k
    return q, s, f, edge, side


def dress():
    """First the jeans fall on the legs of somebody who sits, then the jumper over them and its sleeves on the arms. Each
    piece has the size it is cut to, not that of the bent body: that is where the folds come from."""
    import bpy
    d = dict(np.load(OWN/'body.npz'))
    rest, pose, w = d['rest'], d['poses'][0], d['w']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    calm = 44
    scene.frame_start, scene.frame_end = 1, calm
    body_ = skinned(pose, rest, d['p'], w)

    def thing(name, p, f):
        m = bpy.data.meshes.new(name)
        m.from_pydata(np.asarray(p).tolist(), [], [list(dict.fromkeys(map(int, x))) for x in f])
        o = bpy.data.objects.new(name, m)
        scene.collection.objects.link(o)
        return o

    def solid(name, p, f, into, thick=.003):
        keep, g = np.unique(f, return_inverse=True)
        o = thing(name, p[keep], g.reshape(f.shape))
        o.modifiers.new('Collision', 'COLLISION')
        o.collision.thickness_outer, o.collision.cloth_friction = thick, 10
        for c in into:
            c.objects.link(o)
        return o

    def falls(name, q, s, f, edge, on, look):
        """The cloth of one piece, after a second and a half."""
        o = thing(name, skinned(pose, rest, q, s), f)
        o.shape_key_add(name='Basis')
        k = o.shape_key_add(name='cut')
        k.value = 0
        middle = q.mean(0)
        k.data.foreach_set('co', (middle+(q-middle)*look['longer']).astype('f').ravel())
        hold = o.vertex_groups.new(name='hold')
        hold.add([int(i) for i in np.flatnonzero(edge)], 1., 'REPLACE')
        m = o.modifiers.new('Cloth', 'CLOTH')
        c = m.settings
        c.quality, c.mass, c.air_damping = 8, look['mass'], 2.
        c.tension_stiffness = c.compression_stiffness = look['tension']
        c.shear_stiffness, c.bending_stiffness = look['shear'], look['bending']
        c.tension_damping = c.compression_damping = c.shear_damping = 8
        c.bending_damping = .8
        c.vertex_group_mass, c.pin_stiffness, c.rest_shape_key = 'hold', 1., k
        x = m.collision_settings
        x.collision_quality, x.distance_min, x.use_self_collision, x.self_distance_min, x.collection = 3, .003, True, .002, on
        m.point_cache.frame_start, m.point_cache.frame_end = 1, calm
        for frame in range(1, calm+1):
            scene.frame_set(frame)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        x = np.empty(len(e.vertices)*3, 'f')
        e.vertices.foreach_get('co', x)
        x = x.reshape(-1, 3).astype(float)
        far = np.linalg.norm(x-skinned(pose, rest, q, s), axis=1)
        print('dress', name, len(x), 'points', len(f), 'faces, moved', np.round(np.percentile(far, [50, 95, 100])*1000, 1), 'mm', time.strftime('%H:%M:%S'), flush=True)
        x = evened(x, f, edge, look['calm'])
        o.modifiers.remove(m)
        bpy.data.objects.remove(o)
        return x

    groups = {k: bpy.data.collections.new(k) for k in ('lap', 'trunk', 'r', 'l')}
    for c in groups.values():
        scene.collection.children.link(c)
    arms = {s: w[:, ARMS[s]].sum(1) for s in 'rl'}
    legs = (arms['r']+arms['l'] < .5) & (d['p'][:, 2] < 1.15)
    trunk = (arms['r']+arms['l'] < .6) & (w[:, B['head']] < .5) & (d['p'][:, 2] > .45)
    solid('Legs', body_, d['t'][legs[d['t']].all(1)], [groups['lap']])
    solid('Trunk', body_, d['t'][trunk[d['t']].all(1)], [groups['trunk']])
    for s in 'rl':
        solid('Arm'+s, body_, d['t'][(arms[s] > .12)[d['t']].all(1)], [groups[s]])
    seat = float(np.sort(body_[(w[:, [B['thigh_r'], B['thigh_l']]].sum(1) > .7) & (abs(d['p'][:, 2]-.80) < .1), 2])[20])
    c = pose[0, :, 3]
    solid('Stone', np.array([(c[0]+x, c[1]+y, seat-.004) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), np.array([(0, 1, 2, 3)]), [groups['lap'], groups['trunk']])
    out = {}
    p, n = d['p'], normals(d['p'], d['t'])
    on = (p[:, 2] > .27) & (p[:, 2] < 1.02) & (arms['r']+arms['l'] < .3)
    ease = np.interp(p[:, 2], [.27, .50, .60, .80, .92, 1.02], [.028, .021, .017, .012, .008, .005])
    q, s, f, edge = cut(p, n, w, d['t'], on, ease)
    x = falls('lap', q, s, f, edge, groups['lap'], dict(mass=.45, tension=30, shear=10, bending=1.2, longer=1.02, calm=4))
    out.update(lap_q=q, lap_w=s, lap_f=f, lap_x=x)
    solid('Jeans', x, f, [groups['trunk']], .002)
    q, s, f, edge, side = jumper(d)
    x = skinned(pose, rest, q, s)
    for k, name in enumerate(('trunk', 'r', 'l')):
        own, g = np.unique(f[side == k], return_inverse=True)
        others = np.zeros(len(q), bool)
        others[f[side != k]] = True
        held = edge[own] | others[own]
        if name == 'trunk':
            # The hem hangs free.
            held &= q[own][:, 2] > HEM+.06
        x[own] = np.where(others[own][:, None], x[own], falls(name, q[own], s[own], g.reshape(-1, 4), held, groups[name], dict(mass=.32, tension=12, shear=4, bending=.5, longer=1.03 if name == 'trunk' else 1.09, calm=8 if name == 'trunk' else 4)))
    out.update(jumper_q=q, jumper_w=s, jumper_f=f, jumper_x=x, jumper_side=side)
    np.savez(OWN/'fallen.npz', **out)


def three(quads):
    """Two triangles for each face of four, one for those that only have three."""
    a = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    return a[(a[:, 0] != a[:, 1]) & (a[:, 1] != a[:, 2]) & (a[:, 2] != a[:, 0])]


def parted(t, at, *fields):
    """The points along a cut stand on both sides of it. `at` is a number for each triangle: which side it is on."""
    key = np.stack([t.ravel(), np.repeat(at, 3)], 1)
    one, f = np.unique(key, axis=0, return_inverse=True)
    return f.reshape(-1, 3), one[:, 1], [x[one[:, 0]] for x in fields]


def jeans(d, c):
    """Twill, with a seam down the outside and one down the inside of each leg."""
    rest = d['rest']
    q, w, t = c['lap_q'], c['lap_w'], three(c['lap_f'])
    left = q[t].mean(1)[:, 0] > 0
    t, left, (q, w, x) = parted(t, left, q, w, c['lap_x'])
    st, seam = np.zeros((len(q), 2)), np.zeros(len(q))
    for side, on in ((1, left), (-1, ~left.astype(bool))):
        on = on.astype(bool)
        s = '_l' if side > 0 else '_r'
        hip, knee, foot = (rest[B[b+s]] for b in ('thigh', 'calf', 'foot'))
        z = q[on][:, 2]
        middle = np.stack([np.interp(z, [foot[2], knee[2], hip[2], 1.1], [foot[i], knee[i], hip[i], hip[i]]) for i in (0, 1)], 1)
        v = q[on][:, :2]-middle
        turn = np.arctan2(v[:, 0], -v[:, 1])
        wide = np.interp(z, [.3, .5, .9, 1.0], [.075, .072, .098, .105])
        st[on] = np.stack([turn*wide, z], 1)
        # Behind, where the turn begins again, nobody sees the leg.
        seam[on] = np.minimum(abs(turn-side*1.62), abs(turn+side*1.50))*wide
    return dict(name='lap', kind='apron', p=q, x=x, w=w, t=t, st=st, hem=np.full(len(q), .08), seam=seam, tone=np.tile(DENIM, (len(q), 1)))


def knitted(d, c):
    """The jumper in stocking stitch. Its rows run along each arm and up the trunk."""
    rest = d['rest']
    q, w, x, f, side = (c['jumper_'+k] for k in ('q', 'w', 'x', 'f', 'side'))
    t = three(f)
    side = side_of(f, side)
    out = []
    for k, name in enumerate(('trunk', 'r', 'l')):
        g = t[side == k]
        if name == 'trunk':
            turn, along, wide = np.arctan2(q[:, 0], -q[:, 1]), q[:, 2], np.full(len(q), .150)
        else:
            a, b, e = (rest[B[j+'_'+name]] for j in ('upper', 'fore', 'hand'))
            axis = unit(e-a)
            front_ = unit(np.array([0, -1., 0])+axis*axis[1])
            out_ = np.cross(axis, front_)
            along = (q-a)@axis
            corner = (b-a)@axis
            middle = np.where((along < corner)[:, None], a+(b-a)*(along/corner)[:, None], b+(e-b)*((along-corner)/((e-a)@axis-corner))[:, None])
            v = q-middle
            turn, wide = np.arctan2(v@out_, v@front_), np.interp(along, [0, corner, .5], [.070, .058, .045])
        over = (np.ptp(turn[g], axis=1) > 3).astype(int)
        g, over, (p, s, y, turn, along, wide) = parted(g, over, q, w, x, turn, along, wide)
        turn = np.where((over == 1) & (turn < 0), turn+2*np.pi, turn)
        out.append((g, p, s, y, np.stack([turn*wide, along], 1)))
    first = np.cumsum([0]+[len(o[1]) for o in out])
    t = np.concatenate([o[0]+a for o, a in zip(out, first)])
    p, w, x, st = (np.concatenate([o[k] for o in out]) for k in (1, 2, 3, 4))
    return dict(name='sleeve', kind='wool', p=p, x=x, w=w, t=t, st=st, hem=np.full(len(p), .08), seam=np.full(len(p), .08), tone=np.tile(KNIT, (len(p), 1)))


def side_of(f, side):
    """What each triangle of `three` belongs to."""
    a = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
    return np.concatenate([side, side])[(a[:, 0] != a[:, 1]) & (a[:, 1] != a[:, 2]) & (a[:, 2] != a[:, 0])]


RIBS, LONG = 44, .062                   # around the wrist, and how long the cuff is
EVEN = .15                              # how far it moves as a ring, and not with the skin under it


def mirrored(piece):
    """The same for the left arm."""
    swap = [B[b[:-1]+('l' if b[-1] == 'r' else 'r')] if b[-2:] in ('_r', '_l') else B[b] for b in BONES]
    return dict(piece, p=piece['p']*[-1, 1, 1], w=piece['w'][:, swap], t=piece['t'][:, ::-1], left=True)


def eased(p, w, f, h, d, away, outer):
    """Wool gives where the wrist grows thick: the outside of the cuff keeps a millimetre off the skin in every pose."""
    from scipy.ndimage import gaussian_filter, maximum_filter
    from scipy.spatial import cKDTree
    around = len(away)
    count = len(p)//around
    axis = unit(d['rest'][B['hand_r']]-d['rest'][B['fore_r']])
    along = (h['p']-d['rest'][B['hand_r']])@axis
    # Only the skin under it: what comes out in front of the edge may be as thick as it likes.
    skin = np.flatnonzero((along > WRIST+.004) & (along < .0055))
    before = p
    share = np.r_[np.ones(outer), np.cos(np.linspace(0, np.pi/2, 7))[1:], np.zeros(count-outer-6)]
    for turn in range(9):
        need = np.zeros(outer*around)
        for m in d['wrists']:
            s, c = skinned(m, d['rest'], h['p'][skin], h['w'][skin]), skinned(m, d['rest'], p, w)
            n = normals(c, three(f))
            n = n*np.sign(((c[:outer*around]-c[:outer*around].reshape(outer, around, 3).mean(1).repeat(around, 0))*n[:outer*around]).sum())
            far, i = cKDTree(c[:outer*around]).query(s)
            v = s-c[i]
            out = (v*n[i]).sum(1)
            near_ = np.sqrt(np.maximum(far**2-out**2, 0)) < .0025
            np.maximum.at(need, i[near_], out[near_]+.0010)
        need = np.clip(need, 0, .006).reshape(outer, around)
        print('cuff', turn, 'skin outside by at most', round(float(need.max()*1000-1), 1), 'mm')
        need = gaussian_filter(maximum_filter(need, (5, 13), mode=('nearest', 'wrap')), (2, 5), mode=('nearest', 'wrap'))
        need = np.concatenate([need, np.tile(need[-1], (count-outer, 1))])*share[:, None]
        p = p+(need[..., None]*away).reshape(-1, 3)
    print('cuff wider by at most', round(float(np.linalg.norm(p-before, axis=1).max()*1000), 1), 'mm')
    return p


def cuff(d, c):
    """Two stitches up and two down, right round, tight on the wrist and folded in at its edge."""
    from scipy.ndimage import gaussian_filter
    h = np.load(OWN/'hand.npz')
    rest = d['rest']
    b, e = rest[B['fore_r']], rest[B['hand_r']]
    axis = unit(e-b)
    front = unit(np.array([0, -1., 0])+axis*axis[1])
    out = np.cross(axis, front)
    s, v = (h['p']-e)@axis, h['p']-e
    v = v-np.outer(v@axis, axis)
    turn, far = np.arctan2(v@out, v@front), np.linalg.norm(v, axis=1)
    around = RIBS*8
    angle = np.linspace(0, 2*np.pi, around, endpoint=False)
    rows = np.linspace(-LONG, .006, 35)
    r = np.zeros((len(rows), around))
    thin = np.full((len(rows), 45), np.nan)
    for i, y in enumerate(rows):
        near_ = abs(s-max(y, WRIST+.004)) < .003
        k = ((turn[near_]/(2*np.pi)*45) % 45).astype(int)
        for j in range(45):
            if (k == j).any():
                thin[i, j] = far[near_][k == j].max()
    for i in range(len(rows)):
        gone = np.isnan(thin[i])
        if gone.any() and not gone.all():
            thin[i, gone] = np.interp(np.flatnonzero(gone), np.flatnonzero(~gone), thin[i][~gone], period=45)
    thin = gaussian_filter(thin, (4, 1.6), mode=('nearest', 'wrap'))
    r = np.stack([np.interp(angle, (np.arange(46)+.5)/45*2*np.pi, np.r_[x, x[0]], period=2*np.pi) for x in thin])
    # Nobody's cuff follows every hollow of the wrist.
    r = np.maximum(r, gaussian_filter(r, (0, 24), mode='wrap'))+.0022
    rib = np.tanh(2.2*np.sin(angle*RIBS+.9*np.sin(3*angle)*.2))/np.tanh(2.2)
    lines, places = [], []
    wave = lambda y: .0012*np.sin(angle*2+1)+.0006*np.sin(angle*5)
    for i, y in enumerate(rows):
        u = (y+LONG)/(LONG+.006)
        ribs = smooth(.03, .16, 1-u)
        swell = .0012*np.sin(np.pi*np.clip(u, 0, 1))+.0025*(1-smooth(0, .17, u))
        lines.append((y+wave(y)*u, r[i]+swell+.00085*rib*ribs+.0006+.0009*(1-ribs)))
    for k in range(1, 7):
        # Round the edge and in again.
        g = np.pi*k/6
        lines.append((rows[-1]+wave(0)+.0016*np.sin(g), r[-1]+.0015-.0016*(1-np.cos(g))))
    for y in np.linspace(.004, -.012, 6):
        # The inner side stays inside, however the wrist widens.
        low = np.min([np.stack([np.interp(y+k, rows, r[:, j]) for j in range(around)]) for k in (-.002, 0, .002)], 0)
        lines.append((y+wave(0), low-.0016))
    p = np.concatenate([e+np.outer(np.broadcast_to(y, around), axis)+(np.cos(angle)[:, None]*front+np.sin(angle)[:, None]*out)*q[:, None] for y, q in lines])
    down = np.concatenate([np.full(around, .0)]+[np.linalg.norm(p[(i+1)*around:(i+2)*around]-p[i*around:(i+1)*around], axis=1) for i in range(len(lines)-1)]).reshape(-1, around).cumsum(0).ravel()
    i, j = np.meshgrid(np.arange(len(lines)-1), np.arange(around), indexing='ij')
    f = np.stack([i*around+j, i*around+(j+1) % around, (i+1)*around+(j+1) % around, (i+1)*around+j], -1).reshape(-1, 4)
    t = three(f)
    n = normals(p, t)
    if ((p-e)-np.outer((p-e)@axis, axis))[:around*20].ravel()@n[:around*20].ravel() < 0:
        t = t[:, ::-1]
    # It turns with the arm inside it, all the way round alike.
    w = lent(p, h['p'], h['w'], 12)
    ring = np.repeat(np.arange(len(lines)), around)
    even = np.stack([np.bincount(ring, w[:, k])/around for k in range(27)], 1)[ring]
    w = EVEN*even+(1-EVEN)*w
    p = eased(p, w, f, h, d, np.cos(angle)[:, None]*front+np.sin(angle)[:, None]*out, len(rows))
    st = np.stack([np.tile(angle, len(lines))*.031, down], 1)
    at = np.repeat(np.arange(len(lines)-1), around)
    over = (t % around).max(1)-(t % around).min(1) > around/2
    t, over, (p, w, st) = parted(t, over.astype(int), p, w, st)
    st[:, 0] += np.where((over == 1) & (st[:, 0] < .09), 2*np.pi*.031, 0)
    return dict(name='sleeve', kind='wool', p=p, x=None, w=w, t=t, st=st, hem=np.full(len(p), .08), seam=np.full(len(p), .08), tone=np.tile(KNIT, (len(p), 1)))


def sew():
    """The cloth as it fell, brought back to the pose the game moves it from. With it go stitches and seams."""
    from scipy.spatial import cKDTree
    d, c = dict(np.load(OWN/'body.npz')), dict(np.load(OWN/'fallen.npz'))
    out, names = {}, []
    # Where the pieces of the jumper meet, the crumples of an armpit are tighter than wool can be.
    q, x, f = c['jumper_q'], c['jumper_x'], c['jumper_f']
    meet, edge = np.zeros(len(q), int), np.zeros(len(q), bool)
    for k in range(3):
        meet[np.unique(f[c['jumper_side'] == k])] += 1
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]]), 1)
    e, many = np.unique(e[e[:, 0] != e[:, 1]], axis=0, return_counts=True)
    edge[e[many == 1]] = True
    far = cKDTree(q[meet > 1]).query(q)[0]
    c['jumper_x'] = x+(1-smooth(.015, .06, far))[:, None]*(evened(x, f, edge, 40)-x)
    one = cuff(d, c)
    for i, piece in enumerate((jeans(d, c), knitted(d, c), one, mirrored(one))):
        names.append(piece['name'])
        p = piece['p']
        if piece['x'] is not None:
            four = np.argsort(-piece['w'], axis=1)[:, :4]
            # The game knows four joints for each point.
            w = np.zeros_like(piece['w'])
            np.put_along_axis(w, four, np.take_along_axis(piece['w'], four, 1), 1)
            piece['w'] = w/w.sum(1, keepdims=True)
            p = unskinned(d['poses'][0], d['rest'], piece['x'], piece['w'])
            far = np.linalg.norm(p-piece['p'], axis=1)
            print(piece['name'], 'is off where it was cut by', np.round(np.percentile(far, [50, 95, 100])*1000, 1), 'mm')
        out.update({f'p{i}': p, f'n{i}': normals(p, piece['t']), f'kind{i}': piece['kind'], f'part{i}': piece['name'],
                    **{k+str(i): piece[k] for k in ('w', 't', 'st', 'hem', 'seam', 'tone')}})
    np.savez(OWN/'cloth.npz', names=names, **out)
    print('sew', {f'{n}{i}': len(out[f't{i}']) for i, n in enumerate(names)}, 'triangles')



# ---------------------------------------------------------------- how much of its surroundings each point sees

def shade():
    import addon_utils, bpy
    d, h, c = (dict(np.load(OWN/k)) for k in ('body.npz', 'hand.npz', 'cloth.npz'))
    both = dict(p=h['p'], w=h['w'], t=h['t'])
    pieces = [tuple(x[k] for k in ('p', 'w', 't')) for x in (both, mirrored(both))]+[tuple(c[k+str(i)] for k in ('p', 'w', 't')) for i in range(len(c['names']))]
    first = np.cumsum([0]+[len(x[0]) for x in pieces])
    p, w = (np.concatenate([x[k] for x in pieces]) for k in (0, 1))
    t = np.concatenate([x[2]+a for x, a in zip(pieces, first)])
    owner = np.repeat(np.arange(len(pieces)), np.diff(first))
    _, one, group = np.unique(np.column_stack([np.round(p, 5), owner]), axis=0, return_index=True, return_inverse=True)
    f = group.ravel()[t]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    # The rest of them shades the lap as well, though it is never drawn.
    trunk = d['w'][:, [B[b] for b in ('pelvis', 'spine', 'chest', 'neck', 'head')]].sum(1) > .5
    trunk = d['t'][trunk[d['t']].all(1)]
    addon_utils.enable('cycles')
    gpu = bpy.context.preferences.addons['cycles'].preferences
    gpu.compute_device_type = 'METAL'
    gpu.get_devices()
    for x in gpu.devices:
        x.use = x.type == 'METAL'
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.device, scene.cycles.samples = 'CYCLES', 'GPU', 128
    scene.render.bake.target = 'VERTEX_COLORS'
    scene.world = bpy.data.worlds.new('World')
    scene.world.light_settings.distance = .45
    seen = []
    for m in d['poses']:
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        def thing(name, q, faces):
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(q.tolist(), [], faces.tolist())
            mesh.polygons.foreach_set('use_smooth', np.ones(len(mesh.polygons), bool))
            o = bpy.data.objects.new(name, mesh)
            scene.collection.objects.link(o)
            return o
        q = skinned(m, d['rest'], p[one], w[one])
        o = thing('Seen', q, f)
        thing('Rest', skinned(m, d['rest'], d['p'], d['w'])-[0, 0, .004], trunk)
        low = q[owner[one] == 2][:, 2]
        at = m[0, :, 3]
        z = float(np.percentile(low[low > at[2]-.16], 1))
        thing('Stone', np.array([(at[0]+x, at[1]+y, z) for x, y in ((-.5, -.05), (.5, -.25), (.5, .5), (-.5, .5))]), np.array([(0, 1, 2, 3)]))
        colour = o.data.color_attributes.new('shade', 'FLOAT_COLOR', 'POINT')
        o.data.color_attributes.active_color = colour
        o.data.materials.append(bpy.data.materials.new('White'))
        for x in bpy.context.selected_objects:
            x.select_set(False)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        a = np.empty(4*len(one), 'f')
        o.data.color_attributes['shade'].data.foreach_get('color', a)
        seen.append(a.reshape(-1, 4)[:, 0])
    seen = np.array(seen)
    # What the hand does to the lap goes when it is raised. The open hand matters most.
    much = np.where(owner[one] != 0, .5*(seen[0]+seen[2]), .5*seen[0]+.25*seen[1]+.25*seen[2])
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    many = np.maximum(np.bincount(e.ravel(), minlength=len(one)), 1)
    for _ in range(2):
        beside = (np.bincount(e[:, 0], much[e[:, 1]], len(one))+np.bincount(e[:, 1], much[e[:, 0]], len(one)))/many
        much = .5*much+.5*beside
    much = much[group.ravel()]
    np.savez(OWN/'shade.npz', **{str(i): much[a:b] for i, (a, b) in enumerate(zip(first, first[1:]))})
    print('shade', [round(float(much[a:b].mean()), 2) for a, b in zip(first, first[1:])])


# ---------------------------------------------------------------- the files

LEVELS = (.00012, .0004, .0012, .003)
FINEST = (.00012, .00025, .0005, .0012, .003)  # what is worked out. The right hand begins with the first of them


def pack():
    """As Tools/Near/pack.py does for a whole person. That one asks for a head and for what is worn on the trunk, and
    there is neither here: only what stands in `pieces` gets into the files."""
    from multiprocessing import get_context
    from PIL import Image
    import pack as near_
    near_.LEVELS = FINEST
    d, h, c, a = (dict(np.load(OWN/k)) for k in ('body.npz', 'hand.npz', 'cloth.npz', 'shade.npz'))
    pile = near_.Pile()
    for i, x in enumerate((h, mirrored(h))):
        pile.add('arm', x['p'], normals(x['p'], x['t']), x['w'], h['st'], x['t'], h['tint'], [a[str(i)], a[str(i)]], part='hand')
    for i in range(len(c['names'])):
        x = {k: c[k+str(i)] for k in ('p', 'n', 'w', 'st', 't', 'tone', 'hem', 'seam')}
        pile.add(str(c[f'kind{i}']), x['p'], x['n'], x['w'], x['st']/near_.BOLT, x['t'], x['tone'],
                 [a[str(i+2)], x['hem']/.08, x['seam']/.08, a[str(i+2)]], part=str(c[f'part{i}']))
    assert {k for k, _, _ in pile.report} <= {'arm', 'wool', 'apron'} and set(pile.part) == {'hand', 'sleeve', 'lap'}
    v, ends = np.concatenate(pile.points), np.cumsum([0]+[len(x) for x in pile.points])
    no = np.zeros(len(v), bool)
    with get_context('fork').Pool(4) as pool:
        thin = pool.map(near_.thinner, [(kind, v, t, np.zeros((0, 11, 3)), no, no, no, no*0.) for (kind, _, _), t in zip(pile.report, pile.triangles)], 1)
    parts, levels, at = [], [], 0
    for part in ('hand', 'sleeve', 'lap'):
        rows = []
        for k, e in enumerate(LEVELS):
            # Hand, left hand, jeans, jumper and its two cuffs. Nobody looks at the left hand from close by.
            f = np.concatenate([x[max(k+1, begin) if k else begin] for x, y, begin in zip(thin, pile.part, (0, 2, 2, 2, 1, 2)) if y == part])
            rows.append([e, at*3, len(f)*3])
            levels.append(f)
            at += len(f)
        parts.append(dict(on=part, off='', levels=rows))
    # Points that no surface uses any more stay out of the file.
    used, f = np.unique(np.concatenate(levels), return_inverse=True)
    v, levels = v[used], [f.reshape(-1, 3)]
    # Nothing here has a face or hair, but Near.swift expects a little of each. This is a hair without any width.
    hair = np.zeros(2, near_.HAIR)
    hair['p'][:, 2], hair['m'], hair['n'][:, 1], hair['f'] = (-9000, -9100), 65535, -127, (1+4, 1+8)
    blocks = dict(points=v, morphs=np.zeros((1, 11, 3), '<i2'), triangles=np.concatenate(levels).astype('<u4'), strands=hair)
    about, at, data = {}, 0, []
    for k, x in blocks.items():
        raw = x.tobytes()
        about[k] = [at, len(raw)]
        raw += bytes(-len(raw) % 16)
        data.append(raw)
        at += len(raw)
    head = d['rest'][B['head']]
    about.update(head=head.tolist(), down=[0, 0, -1], eyes=[(head+[x, -.09, .06]).tolist() for x in (-.031, .031)], fine=2, share=[2]*21, parts=parts,
                 iris=np.asarray(near_.IRIS).tolist(), tones=np.asarray(near_.TONES).tolist(), brows=np.asarray(near_.TONES).tolist())
    (OUT/'You.bin').write_bytes(b''.join(data))
    (OUT/'You.json').write_text(json.dumps(about)+'\n')
    # The sheet has the face above the hands. Here that part is one colour.
    wide = 1536
    tall = round(wide*near_.HANDS)
    image = Image.open(OWN/'hands.png')
    colour, relief = (np.array(x.resize((wide, tall), Image.LANCZOS)) for x in (Image.fromarray(np.array(image)[..., :3]), image.getchannel(3)))
    row = np.concatenate([colour, np.repeat(relief[..., None], 3, 2)], 1)
    top = np.zeros((round(wide*near_.FACE), wide*2, 3), 'u1')
    top[:, :wide], top[:, wide:] = np.median(colour.reshape(-1, 3), 0), 158
    Image.fromarray(np.concatenate([top, row])).save(OUT/'You.jpg', quality=93, subsampling=0)
    print('You', {p['on']: [x[2]//3 for x in p['levels']] for p in parts}, {k: about[k][1]//1000 for k in blocks}, 'kB,', (OUT/'You.jpg').stat().st_size//1000, 'kB sheet')
    afar(d, v, parts, np.concatenate(levels))


def afar(d, v, parts, lines):
    """Asking/Cast: the same three parts in fewer triangles, and the joints. It is only drawn if You is missing."""
    out, index, rows, count, total = [], [], [], 0, 0
    b = (stage/'Boathouses/Cast.bin').read_bytes()
    like = json.loads((stage/'Boathouses/Cast.json').read_text())
    theirs = np.frombuffer(b, '<f4', like['vertices']*24).reshape(-1, 24)
    order = np.frombuffer(b, '<u4', offset=like['vertices']*96)
    part = next(x for x in like['people']['elin']['parts'] if x['name'] == 'trainers')
    model = np.median(theirs[np.unique(order[part['first']:part['first']+part['count']])], 0)
    # Skin takes the numbers of somebody's body, whatever they mean to the shader.
    c = json.loads((stage/'Pier/Cast.json').read_text())
    e = (stage/'Pier/Cast.bin').read_bytes()
    points = np.frombuffer(e, '<f4', c['vertices']*24).reshape(-1, 24)
    own = np.frombuffer(e, '<u4', offset=c['vertices']*96)
    body_ = next(x for x in c['people']['sara']['parts'] if x['name'] == 'body')
    arm = points[np.unique(own[body_['first']:body_['first']+body_['count']])]
    arm = np.median(arm[arm[:, 0] < -.35], 0)
    shift = np.array([0, 8, 16, 24], '<u4')
    for p in parts:
        _, first, n = p['levels'][2]
        used, f = np.unique(lines[first//3:(first+n)//3], return_inverse=True)
        x = v[used]
        q = np.zeros((len(x), 24), '<f4')
        q[:] = arm if p['on'] == 'hand' else model
        n10 = np.stack([(x['n'] >> i & 1023).astype(int) for i in (0, 10, 20)], 1)
        q[:, :3] = q[:, 12:15] = x['p']
        q[:, 4:7], q[:, 7] = np.where(n10 > 511, n10-1024, n10)/511, x['e'][:, 0]/255
        q[:, 8:10] = x['st']/32767*(1 if p['on'] == 'hand' else 2)
        q[:, 16:19] = (x['c'][:, :3]/255)**2
        q[:, 20] = np.bitwise_or.reduce(x['j'].astype('<u4') << shift, axis=1).astype('<u4').view('<f4')
        q[:, 21] = np.bitwise_or.reduce(x['w'].astype('<u4') << shift, axis=1).astype('<u4').view('<f4')
        out.append(q)
        index.append(f.ravel().astype('<u4')+count)
        rows.append(dict(name=p['on'], first=total, count=f.size, extra=True))
        count, total = count+len(q), total+f.size
    (OUT/'Cast.bin').write_bytes(np.concatenate(out).tobytes()+np.concatenate(index).astype('<u4').tobytes())
    (OUT/'Cast.json').write_text(json.dumps(dict(vertices=count, indices=total, people=dict(you=dict(rest=d['rest'].tolist(), parts=rows)))))
    print('Cast', {r['name']: r['count']//3 for r in rows}, 'triangles')


if __name__ == '__main__':
    for step in args:
        globals()[step]()
