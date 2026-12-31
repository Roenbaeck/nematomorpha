"""Face, skin, brows, lashes, arms and hands of somebody who is seen from two metres.

    blender -b --factory-startup -P Tools/Near/face.py -- figure    the skin and its expressions: figure.npz
    blender -b --factory-startup -P Tools/Near/face.py -- fine      brows, lashes and down: fine.npz

A name after the step chooses who it is. Without one it is Maj. What is one person's alone stands in the tables at the top. README.md tells the order of the steps.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathutils.geometry import closest_point_on_tri
from common import *
from skin import FOLDS, LIDS, LIPS, MIDDLE, stretched, unevenly

# MakeHuman targets by kind, on top of the body that cast.py gives her.
FACES = {'maj': {
    'shape': {'face_jaw_width_decr': .55, 'face_eye_size_incr': .85, 'face_lips_incr': .45, 'face_nose_width_decr': .15},
    'head': {'head-age-incr': .55, 'head-fat-incr': .30, 'head-round': .50, 'head-scale-horiz-decr': .20},
    'forehead': {'forehead-temple-decr': .10, 'forehead-nubian-incr': .12},
    'eyebrows': {'eyebrows-trans-up': 1.05, 'eyebrows-angle-down': .75, 'eyebrows-trans-backward': 1.},
    # The inner ends of the brows lie a little raised at rest: tired and kind, not stern.
    'expression/units/caucasian': {'eyebrows-left-inner-up': .45, 'eyebrows-right-inner-up': .45},
    'neck': {'neck-double-incr': .60},
    'nose': {'nose-volume-incr': .15, 'nose-width3-incr': .12, 'nose-point-down': .05},
    'chin': {'chin-jaw-drop-incr': .55, 'chin-width-decr': .25},
    'mouth': {'mouth-angles-up': .38, 'mouth-laugh-lines-in': .50, 'mouth-cupidsbow-incr': .35},
    'eyes': {'eye-bag-out': .30, 'eye-bag-incr': .30, 'eye-eyefold-down': .25, 'eye-corner2-down': .25},
    'cheek': {'cheek-volume-incr': .32, 'cheek-bones-incr': .30, 'cheek-trans-down': .35}},
    'sara': {
    'shape': {'face_eye_size_incr': .70, 'face_mouth_width_decr': .20},
    'head': {'head-oval': .20, 'head-rectangular': .12, 'head-scale-horiz-decr': .22, 'head-age-incr': .08},
    'forehead': {'forehead-scale-vert-decr': .40, 'forehead-temple-decr': .10, 'forehead-nubian-decr': .10},
    'eyebrows': {'eyebrows-trans-up': .70, 'eyebrows-angle-down': .50, 'eyebrows-trans-backward': .60},
    'nose': {'nose-width2-decr': .45, 'nose-width3-decr': .35, 'nose-point-up': .10, 'nose-volume-decr': .20, 'nose-hump-incr': .10},
    'cheek': {'cheek-bones-incr': .22, 'cheek-inner-decr': .30, 'cheek-volume-decr': .10},
    'eyes': {'eye-height2-incr': .22, 'eye-corner2-up': .05, 'eye-bag-incr': .12},
    'mouth': {'mouth-angles-up': .28, 'mouth-upperlip-height-decr': .30, 'mouth-lowerlip-volume-decr': .25, 'mouth-cupidsbow-incr': .50, 'mouth-trans-up': .10, 'mouth-laugh-lines-in': .15},
    'chin': {'chin-width-decr': .30, 'chin-prominent-incr': .10, 'chin-jaw-drop-incr': .10},
    'expression/units/caucasian': {'eyebrows-left-inner-up': .42, 'eyebrows-right-inner-up': .42}},
    'police': {
    'shape': {'face_eye_size_incr': .95, 'face_lips_incr': .15},
    'head': {'head-age-incr': .45, 'head-rectangular': .35, 'head-scale-horiz-decr': .35},
    'forehead': {'forehead-scale-vert-decr': .20, 'forehead-temple-decr': .25},
    'eyebrows': {'eyebrows-trans-up': 1.05, 'eyebrows-angle-down': .60, 'eyebrows-trans-backward': 1.00},
    'nose': {'nose-hump-incr': .35, 'nose-width2-decr': .30, 'nose-point-down': .10, 'nose-volume-decr': .15},
    'cheek': {'cheek-bones-incr': .20, 'cheek-inner-decr': .45, 'cheek-trans-down': .20},
    'eyes': {'eye-bag-incr': .30, 'eye-bag-out': .20, 'eye-eyefold-down': .20, 'eye-height2-incr': .30, 'eye-corner2-down': .20},
    'mouth': {'mouth-angles-up': .42, 'mouth-laugh-lines-in': .45, 'mouth-cupidsbow-incr': .30, 'mouth-upperlip-height-decr': .20},
    'chin': {'chin-cleft-incr': .15, 'chin-prominent-incr': .15, 'chin-jaw-drop-incr': .15},
    'ears': {'ear-wing-incr': .15},
    'expression/units/caucasian': {'eyebrows-left-inner-up': .42, 'eyebrows-right-inner-up': .42}},
    'johan': {
    'shape': {'face_eye_size_incr': 1.00, 'face_lips_incr': .15},
    'head': {'head-age-incr': .20, 'head-square': .30, 'head-scale-horiz-decr': .15, 'head-fat-incr': .10},
    'forehead': {'forehead-scale-vert-decr': .35, 'forehead-temple-decr': .15, 'forehead-nubian-incr': .10},
    'eyebrows': {'eyebrows-trans-up': 1.10, 'eyebrows-angle-down': .60, 'eyebrows-trans-backward': 1.00},
    'nose': {'nose-width1-decr': .20, 'nose-volume-decr': .20, 'nose-point-up': .10, 'nose-greek-incr': .10},
    'cheek': {'cheek-bones-incr': .30, 'cheek-inner-decr': .15},
    'eyes': {'eye-height2-incr': .30, 'eye-bag-incr': .15, 'eye-eyefold-down': .10, 'eye-corner2-down': .12},
    'mouth': {'mouth-angles-up': .42, 'mouth-laugh-lines-in': .20, 'mouth-cupidsbow-incr': .30, 'mouth-upperlip-height-decr': .25},
    'chin': {'chin-width-incr': .15, 'chin-prominent-incr': .15, 'chin-cleft-incr': .20},
    'expression/units/caucasian': {'eyebrows-left-inner-up': .42, 'eyebrows-right-inner-up': .42}},
    'anders': {
    'shape': {'face_eye_size_incr': .95, 'face_lips_incr': .20},
    'head': {'head-age-incr': .60, 'head-fat-incr': .55, 'head-round': .25, 'head-scale-horiz-decr': .15},
    'forehead': {'forehead-scale-vert-decr': .20, 'forehead-temple-decr': .10},
    'eyebrows': {'eyebrows-trans-up': 1.20, 'eyebrows-angle-down': .80, 'eyebrows-trans-backward': 1.00},
    'neck': {'neck-double-incr': .70},
    'nose': {'nose-volume-incr': .35, 'nose-point-width-incr': .30, 'nose-point-down': .15},
    'cheek': {'cheek-bones-incr': .20, 'cheek-volume-incr': .35, 'cheek-trans-down': .50},
    'eyes': {'eye-bag-incr': .50, 'eye-bag-out': .40, 'eye-eyefold-down': .28, 'eye-height2-incr': .30, 'eye-corner2-down': .35},
    'mouth': {'mouth-angles-up': .45, 'mouth-laugh-lines-in': .55, 'mouth-upperlip-height-decr': .10},
    'chin': {'chin-jaw-drop-incr': .70, 'chin-width-incr': .10},
    'ears': {'ear-lobe-incr': .40},
    'expression/units/caucasian': {'eyebrows-left-inner-up': .45, 'eyebrows-right-inner-up': .45}}}
NAME = next((a for a in steps if a in FACES), 'maj')

# Soft fullness: a place on the sheet, how wide and how high in millimetres.
SWELLS = {'maj': [((.8640, .0480), 13, .8), ((.9270, .0500), 11, 2.3), ((.9000, .0480), 14, .6), ((.9560, .0060), 13, 1.6)],
          'sara': [((.8640, .0480), 12, .5)], 'police': [((.8640, .0480), 12, .35), ((.9270, .0500), 11, .5)],
          'johan': [((.8640, .0480), 13, .5), ((.9180, .0660), 13, .7)],
          'anders': [((.8640, .0480), 13, .9), ((.9270, .0500), 12, 2.4), ((.9000, .0480), 14, .5), ((.9560, .0060), 13, 1.8)]}

# How far the upper lids have sunk, as a share of a blink.
HEAVY = {'maj': .13, 'sara': .09, 'police': .05, 'johan': .03, 'anders': -.12}
# Brows, lashes and down. The line of the brow on the sheet, from the nose outwards, and how many hairs. `white` is
# the share of the brow that has lost its colour. Widths are of one hair, in metres.
FINE = {'maj': dict(brow=[(.8204, .0118), (.8194, .0200), (.8186, .0300), (.8196, .0400), (.8240, .0520)], brows=320, white=.22, brow_width=.00018,
                    lashes=(135, 55), lash_width=.00015, down=2300, seed=12),
        'sara': dict(brow=[(.8226, .0112), (.8213, .0200), (.8203, .0300), (.8207, .0400), (.8248, .0515)], brows=430, white=.03, brow_width=.00015, brow_wide=.92,
                     lashes=(190, 85), lash_width=.00014, lash_long=1.12, down=1500, downy=.6, seed=21, colours=[(.044, .029, .018), (.176, .121, .066)]),
        'police': dict(brow=[(.8232, .0098), (.8226, .0190), (.8220, .0300), (.8226, .0410), (.8262, .0520)], brows=560, white=.14, brow_width=.00018, brow_wide=1.28, brow_long=1.2,
                       lashes=(125, 55), lash_width=.00014, lash_long=.9, down=0, seed=22, colours=[(.024, .018, .013), (.242, .231, .220)]),
        'johan': dict(brow=[(.8234, .0100), (.8230, .0190), (.8227, .0300), (.8234, .0410), (.8268, .0515)], brows=540, white=.03, brow_width=.00017, brow_wide=1.30, brow_long=1.15,
                      lashes=(125, 55), lash_width=.00014, lash_long=.95, down=0, seed=23, colours=[(.090, .063, .038), (.275, .190, .105)]),
        'anders': dict(brow=[(.8224, .0104), (.8214, .0190), (.8208, .0300), (.8220, .0410), (.8268, .0520)], brows=470, white=.62, brow_width=.00020, brow_wide=1.45, brow_long=1.55,
                       lashes=(105, 45), lash_width=.00014, lash_long=.8, down=500, downy=.7, seed=24, colours=[(.095, .083, .070), (.462, .451, .429)])}
# What only one side of a face has: every face is a little uneven.
ASIDE = {'maj': {'eyes': {'l-eye-eyefold-down': .16, 'l-eye-height2-decr': .10, 'r-eye-corner2-down': .10},
                 'cheek': {'r-cheek-volume-incr': .10, 'l-cheek-trans-down': .12},
                 'nose': {'nose-trans-in': .05}, 'mouth': {'mouth-trans-out': .05}, 'head': {'head-angle-in': .12},
                 'expression/units/caucasian': {'eyebrows-left-up': .10, 'mouth-part-later': .0}},
         'sara': {'eyes': {'r-eye-eyefold-down': .08, 'r-eye-height2-decr': .08}, 'nose': {'nose-trans-out': .05}, 'mouth': {'mouth-trans-in': .04},
                  'cheek': {'l-cheek-volume-incr': .06}, 'head': {'head-angle-out': .08}, 'expression/units/caucasian': {'eyebrows-right-up': .08}},
         'police': {'eyes': {'l-eye-eyefold-down': .10, 'l-eye-height2-decr': .10}, 'nose': {'nose-trans-in': .09}, 'mouth': {'mouth-trans-out': .06},
                    'cheek': {'r-cheek-trans-down': .12}, 'head': {'head-angle-in': .10}, 'expression/units/caucasian': {'eyebrows-right-up': .10}},
         'johan': {'eyes': {'r-eye-height2-decr': .12, 'l-eye-corner2-down': .08}, 'nose': {'nose-trans-out': .10}, 'mouth': {'mouth-trans-in': .06},
                   'cheek': {'l-cheek-volume-incr': .10}, 'head': {'head-angle-out': .12}, 'expression/units/caucasian': {'eyebrows-left-up': .10}},
         'anders': {'eyes': {'r-eye-eyefold-down': .14, 'r-eye-height2-decr': .12, 'l-eye-bag-incr': .10}, 'nose': {'nose-trans-in': .08}, 'mouth': {'mouth-trans-out': .08},
                    'cheek': {'l-cheek-trans-down': .15, 'l-cheek-volume-incr': .10}, 'head': {'head-angle-in': .14}, 'expression/units/caucasian': {'eyebrows-left-up': .08}}}
BALL, DOME = .0156, .0005           # an eye and how far its cornea stands out, at 1.70 m

# Those whose skin shows below the collar: triangles for all of it, how much trunk and legs matter beside the face,
# what is covered in every scene, and the colour of the iris at the pupil and at its edge.
BODIES = {'sara': dict(worn=.45, knees=.55, slit=.13, red=.55, tooth=(.60, .545, .455), gum=(.42, .185, .165), triangles=92000, trunk=.05, iris=[(.155, .142, .098), (.122, .152, .150)]),
          'police': dict(worn=.8, red=.10, tooth=(.57, .505, .405), triangles=64000, trunk=.0, without=('torso', 'legs'), neck=-.06, iris=[(.135, .115, .075), (.105, .120, .105)]),
          'johan': dict(worn=.95, knees=.8, red=.22, tooth=(.58, .515, .415), triangles=82000, trunk=.05, iris=[(.145, .128, .090), (.110, .148, .180)]),
          'anders': dict(worn=1.15, knees=.48, red=.45, white=(.560, .520, .465), tooth=(.54, .450, .335), triangles=82000, trunk=.05, iris=[(.160, .145, .110), (.125, .165, .195)])}
SEAL = .0015                            # how far apart lips can be at rest, in metres
THIN = 12.                             # how much more readily the unseen parts are thinned out
HEAD, ARMS = 43000, 16000              # triangles
NAILS = (6.6, 5.4, 5.6, 5.2, 4.3)       # half the width of each nail, in millimetres

MORPHS = ('jaw', 'purse', 'wide', 'press', 'lower', 'blink', 'slit', 'brow', 'knit', 'left', 'down')
ARM = [b+'_'+s for s in 'rl' for b in ('upper', 'fore', 'twist', 'hand', 'fingers', 'tips')]


def faced(name, face=None):
    """Somebody with the face of FACES. 'shape' stands for the keys of the body itself."""
    face = dict(FACES[name] if face is None else face)
    more = face.pop('shape', {})
    it = tailor(name, face)
    z, neck = it.plain(it.body)[:, 2], it.joints['neck'][2]
    high = smooth(neck-.01*it.k, neck+.045*it.k, z)[:, None]
    for kind, names in ASIDE.get(name, {}).items():
        for target, a in names.items():
            it.change = it.change+high*a*it.scale*it.expression(target, it.index, kind)
    it.change = it.change+high*sum((a*it.scale*it.body.keys[key] for key, a in more.items()), np.zeros_like(it.change))
    return it


def expressions(it, p):
    """The eleven movements of the face on the points of the body, in metres."""
    shape = lambda name: it.expression(name, it.index)*it.scale
    lower = shape('mouth-depression')
    lower[:, 2] *= smooth(.002, .021, abs(p[:, 0]))
    press = shape('mouth-compression')
    press[:, 2] *= 1-smooth(.012, .020, abs(p[:, 0]))
    return dict(
        jaw=it.gape*it.scale, purse=shape('mouth-pursing'),
        wide=shape('mouth-elevation')*.67+shape('mouth-retraction')*.73, press=press, lower=lower,
        blink=it.lids*it.scale, slit=shape('eye-left-slit')+shape('eye-right-slit'),
        brow=shape('eyebrows-left-up')+shape('eyebrows-right-up'),
        knit=shape('eyebrows-left-down')+shape('eyebrows-right-down'),
        left=it.body.keys['look_left']*it.scale, down=it.body.keys['look_down']*it.scale)


def folder(it):
    """Trials go beside what the other steps are using."""
    f = it.folder/'face/trial' if 'trial' in steps else it.folder
    f.mkdir(parents=True, exist_ok=True)
    return f


def sealed(it, p):
    """Lips that meet all the way to their corners. The raised corners of the mouth leave a small hole there."""
    uv = it.body.uv
    sheet = Sheet(p, it.surface_normals(p, it.body.tris), uv, it.body.tris, it.joints['head'])
    across = np.linspace(-.0190, .0190, 39)
    gap = np.array([sheet.on(.9048, MIDDLE+v)[0][2]-sheet.on(.9122, MIDDLE+v)[0][2] for v in across])
    more = np.maximum(gap-np.median(gap[abs(across) < .007]), 0)
    v = uv[:, 1]-MIDDLE
    on = (uv[:, 0] > .86) & (uv[:, 0] < .96) & (abs(v) < .024)
    much = np.interp(v, across, more)*on*(1-smooth(.0190, .0240, abs(v)))
    if it.name in BODIES:
        # They have to touch, or the teeth shine through. Beyond the corner the two lines part because the cheek does.
        much = np.interp(v, across, np.clip(gap+.0005, 0, SEAL))*on*(1-smooth(.0172, .0212, abs(v)))
    # The upper lip comes down for most of it.
    above = np.where(uv[:, 0] < .9085, np.exp(-(np.minimum(uv[:, 0]-.9030, 0)/.0050)**2), 0)
    below = np.where(uv[:, 0] >= .9085, np.exp(-(np.maximum(uv[:, 0]-.9140, 0)/.0050)**2), 0)
    q = p.copy()
    q[:, 2] += much*(-.60*above+.42*below)
    print('lips closed by', (more.max()*1000).round(2), 'mm')
    return q


def joined(p, near=2e-6):
    """Which points are one point. Rounding alone would part two that lie on either side of a step."""
    a, b = (np.unique(np.floor(p/near/4+o).astype(np.int64), axis=0, return_inverse=True)[1].ravel() for o in (0, .5))
    label = np.arange(len(p))
    while True:
        new = label
        for g in (a, b):
            low = np.full(g.max()+1, len(p))
            np.minimum.at(low, g, new)
            new = low[g]
        if (new == label).all():
            return np.unique(label, return_inverse=True)[1].ravel()
        label = new


def nearest(p):
    k = KDTree(len(p))
    for i, v in enumerate(p):
        k.insert(Vector(v), i)
    k.balance()
    return k


def ball(q):
    """The middle and the radius of the sphere that lies closest to some points."""
    a = np.column_stack([2*q, np.ones(len(q))])
    x = np.linalg.lstsq(a, (q*q).sum(1), rcond=None)[0]
    return x[:3], np.sqrt(x[3]+x[:3]@x[:3])


class Sheet:
    """The mesh of the head, seen from its texture: places on the sheet, or before the face, and their points in space."""
    def __init__(it, p, n, uv, t, joint):
        it.p, it.n, it.uv, it.joint = p, n, uv, joint
        it.t = t[(uv[t].min(1) > [.70, .28]).all(1) & (uv[t].max(1) < [1., .76]).all(1)]
        it.front = BVHTree.FromPolygons(p.tolist(), t.tolist(), all_triangles=True)
        it.all = t

    def on(it, u, v):
        a, b, c = (it.uv[it.t[:, i]] for i in range(3))
        q = np.array([u, v])
        d = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(c[:, 0]-a[:, 0])*(b[:, 1]-a[:, 1])
        d = np.where(abs(d) < 1e-12, 1e-12, d)
        y = ((q[0]-a[:, 0])*(c[:, 1]-a[:, 1])-(c[:, 0]-a[:, 0])*(q[1]-a[:, 1]))/d
        z = ((b[:, 0]-a[:, 0])*(q[1]-a[:, 1])-(q[0]-a[:, 0])*(b[:, 1]-a[:, 1]))/d
        i = np.minimum(np.minimum(y, z), 1-y-z).argmax()
        k = np.clip([1-y[i]-z[i], y[i], z[i]], 0, 1)
        k /= k.sum()
        return k@it.p[it.t[i]], unit(k@it.n[it.t[i]])

    def before(it, x, z):
        # A slender neck ends before the line does.
        for much in (1, .94, .88, .82, .76, .7):
            h = it.front.ray_cast(Vector(it.joint+[much*x*.01, -.3, z*.01]), Vector((0, 1, 0)), .6)
            if h[0] is not None:
                break
        return np.array(h[0]), np.array(h[1])

    def path(it, fold, side, step=.0006):
        """Points along a fold, the direction out of the skin there and towards its swelling, and how far along they are."""
        at = np.array(fold.get('at', fold.get('front')), float)
        if fold.get('middle'):
            # One line from her left to her right.
            j = 1 if 'at' in fold else 0
            at = np.concatenate([(at*np.where(np.arange(2) == j, -1, 1))[:0:-1], at])
            at = at+(.0005 if 'at' in fold else .07)*np.sin(np.arange(at.size).reshape(at.shape)*2.3+at[0, 0]*40)
        l = np.linspace(0, len(at)-1, 14*(len(at)-1)+1)
        i = np.clip(l.astype(int), 0, len(at)-2)
        k = (l-i)[:, None]
        a = np.vstack([2*at[0]-at[1], at, 2*at[-1]-at[-2]])
        a, b, c, d = (a[i+j] for j in range(4))
        q = .5*(2*b+(c-a)*k+(2*a-5*b+4*c-d)*k**2+(3*b-a-3*c+d)*k**3)
        both = [it.on(u, MIDDLE+side*v) if 'at' in fold else it.before(-side*u, v) for u, v in q]
        p, n = (np.array(x) for x in zip(*both))
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        x = np.linspace(0, far[-1], max(8, int(far[-1]/step)))
        p, n = (np.stack([np.interp(x, far, y[:, j]) for j in range(3)], 1) for y in (p, n))
        for _ in range(6):
            n[1:-1] = (n[:-2]+2*n[1:-1]+n[2:])/4
        n = unit(n)
        along = unit(np.gradient(p, axis=0))
        return p, n, unit(np.cross(along, n))*side, x/x[-1]


def finer(it, data, t, want, rounds=3):
    """Cut the triangles whose sides are longer than `want` says for their corners. New points lie on the curve
    between their neighbours, as the normals tell it, and not on the straight line. Neighbours are cut to match,
    also across the seams of the texture."""
    for _ in range(rounds):
        p, n = data[:, :3], data[:, 3:6]
        long = np.linalg.norm(p[t]-p[t[:, [1, 2, 0]]], axis=2).max(1)
        on = long > want(p)[t].min(1)
        if not on.any():
            break
        group = joined(p)
        sides = np.stack([t, t[:, [1, 2, 0]]], 2)
        key = lambda e: e.min(-1).astype(np.int64)*(len(p)+1)+e.max(-1)
        same = key(group[sides])
        cut = np.isin(same, np.unique(same[on]))
        ends, first, new = np.unique(key(sides)[cut], return_index=True, return_inverse=True)
        a, b = sides[cut][first].T
        middle = (data[a]+data[b])/2
        # Both sides of a seam have to come to the same place, so the ends are taken in one order.
        swap = group[a] > group[b]
        x, y = np.where(swap, b, a), np.where(swap, a, b)
        m = unit(n[x]+n[y])
        lift = np.clip(((n[y]-n[x])*(p[y]-p[x])).sum(1)/8, -.0004, .0004)
        middle[:, :3] = (p[x]+p[y])/2+m*lift[:, None]
        middle[:, 3:6] = m
        at = np.full(cut.shape, -1)
        at[cut] = len(data)+new.ravel()
        out = [t[~cut.any(1)]]
        count = cut.sum(1)
        three = count == 3
        (A, B, C), (X, Y, Z) = t[three].T, at[three].T
        out += [np.stack(q, 1) for q in ((A, X, Z), (X, B, Y), (Z, Y, C), (X, Y, Z))]
        for r in range(3):
            # Turned so that the first side is cut, and with two of them the second as well.
            q, e = np.roll(t, -r, 1), np.roll(at, -r, 1)
            c = np.roll(cut, -r, 1)
            one = (count == 1) & c[:, 0]
            (A, B, C), X = q[one].T, e[one, 0]
            out += [np.stack([A, X, C], 1), np.stack([X, B, C], 1)]
            two = (count == 2) & c[:, 0] & c[:, 1]
            (A, B, C), X, Y = q[two].T, e[two, 0], e[two, 1]
            out += [np.stack([X, B, Y], 1), np.stack([A, X, Y], 1), np.stack([A, Y, C], 1)]
        data, t = np.concatenate([data, middle]), np.concatenate(out)
    return data, t


def sculpted(it, data, t):
    """Folds and fullness pressed into the skin, where it is first divided finely enough to hold them."""
    k = it.k
    sheet = Sheet(data[:, :3], data[:, 3:6], data[:, 33:35], t, it.joints['head'])
    # Swellings first: the folds lie on them.
    push = np.zeros((len(data), 3))
    for number, ((u, v), wide, high) in enumerate(SWELLS[it.name]):
        for side in (1, -1):
            at, n = sheet.on(u, MIDDLE+side*v)
            d2 = ((data[:, :3]-at)**2).sum(1)/(wide*.001*k)**2
            push += np.exp(-d2)[:, None]*smooth(-.1, .5, data[:, 3:6]@n)[:, None]*n*high*.001*k*(1+.12*side*(-1)**number)
    data[:, :3] += push
    data[:, 3:6] = it.surface_normals(data[:, :3], t, joined(data[:, :3]))
    sheet = Sheet(data[:, :3], data[:, 3:6], data[:, 33:35], t, it.joints['head'])
    lines = []
    for number, (name, f) in enumerate(FOLDS[it.name].items()):
        for side in (1,) if f.get('middle') else (1, -1):
            key = 'at' if 'at' in f else 'front'
            f = {**f, key: unevenly(f[key], number, side, key)}
            lines.append((f, *sheet.path(f, side), 1+.14*side*math.sin(number*2.3+1)))

    return pressed(it, data, t, lines)


def pressed(it, data, t, lines, finest=.0009):
    """Press lines into a skin, or raise them from it where `deep` is negative: a list of (what it is like, points,
    directions out of the skin, directions of the swelling, how far along, how much of it)."""
    k = it.k
    trees = [nearest(p) for _, p, *_ in lines]

    def want(q):
        out = np.full(len(q), .02)
        for (f, p, n, s, l, _), near in zip(lines, trees):
            box = (q > p.min(0)-.012).all(1) & (q < p.max(0)+.012).all(1)
            wide = f['wide']*.001*k
            for i in np.flatnonzero(box):
                d = near.find(Vector(q[i]))[2]
                out[i] = min(out[i], max(.9*wide, finest)*(1+max(0, d-1.6*wide)/(1.2*wide)))
        return out
    data, t = finer(it, data, t, want)
    q, own = data[:, :3], data[:, 3:6]
    push = np.zeros((len(data), 3))
    for (f, p, n, s, l, much), near in zip(lines, trees):
        mm = .001*k
        wide, reach = f['wide']*mm, f.get('reach', 6)*mm
        box = np.flatnonzero((q > p.min(0)-reach).all(1) & (q < p.max(0)+reach).all(1))
        if not len(box):
            continue
        j = np.array([near.find(Vector(x))[1] for x in q[box]])
        x = q[box]-p[j]
        d, e = np.linalg.norm(x, axis=1), (x*s[j]).sum(1)
        ends = np.sin(np.pi*np.clip(.03+.94*l, 0, 1))**.7
        ends = ends*(1+f.get('grow', 0)*(l-.5))*much
        # Beyond either end nothing is left of it.
        a = ends[j]*smooth(-.1, .5, (own[box]*n[j]).sum(1))
        up = np.where(e > 0, d, 0)
        full = (1-np.exp(-(up/(1.1*wide))**2))*(1-smooth(.25, 1, up/reach))
        groove = np.exp(-(d/wide)**2)
        own_ = (a*(f.get('swell', 0)*full-f['deep']*groove)*mm)[:, None]*n[j]
        own_ -= (a*f.get('over', 0)*mm*full*(1-smooth(.1, .8, up/reach)))[:, None]*s[j]
        push[box] += own_
        if 'opens' in f:
            # A fold of the upper lid is drawn smooth when the eye closes.
            i = 35+3*MORPHS.index('blink')
            data[box, i:i+3] -= f['opens']*own_
    data[:, :3] = q+push
    data[:, 3:6] = it.surface_normals(data[:, :3], t, joined(data[:, :3]))
    return data, t


# The back of a hand: tendons and veins on it, as (from the wrist to the knuckles, from the middle finger towards the
# thumb), in shares of the length of its middle bone. Heights and widths in millimetres.
VEINS = [([(.02, -.12), (.25, -.20), (.48, -.14), (.70, -.20), (.88, -.19)], .55, 1.5), ([(.48, -.14), (.62, .02), (.84, .12)], .50, 1.3),
         ([(-.25, .22), (.05, .26), (.30, .20), (.52, .24), (.80, .36)], .60, 1.6), ([(.30, .20), (.45, .06), (.62, .02)], .40, 1.2),
         ([(.05, -.36), (.30, -.40), (.55, -.42), (.80, -.50)], .50, 1.4), ([(-.9, .05), (-.5, .16), (-.25, .22)], .45, 1.8)]
PALM = [([(.88, .50), (.72, .22), (.52, .12), (.28, .10), (.06, .12)], .55, 1.3), ([(.80, .52), (.66, .10), (.50, -.30), (.42, -.52)], .45, 1.2),
        ([(.80, -.62), (.78, -.28), (.86, .04), (.98, .20)], .50, 1.2), ([(.00, -.36), (-.03, .0), (.00, .34)], .40, 1.1), ([(-.09, -.34), (-.11, .0), (-.09, .32)], .30, 1.1)]
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')


def fingers(it, p):
    """For each hand its wrist and directions, and for each finger its three joints, its tip and the way its nail looks."""
    body, out = it.body, {}
    for side in 'rl':
        def between(a, b):
            both = body.weight(a)*body.weight(b)
            return (p*both[:, None]).sum(0)/both.sum()
        wrist, ahead, palm = (it.joints[a+'_'+side] for a in ('hand', 'ahead', 'palm'))
        hand = dict(wrist=wrist, ahead=ahead, palm=palm, fingers=[])
        for f in FINGERS:
            joints = np.array([between('hand_'+side, f'{f}_01_{side}'), between(f'{f}_01_{side}', f'{f}_02_{side}'),
                               between(f'{f}_02_{side}', f'{f}_03_{side}')])
            own = p[body.weight(f'{f}_03_{side}') > .6]
            d = unit(own.mean(0)-joints[2])
            far = (own-joints[2])@d
            tip = own[far > far.max()-.002].mean(0)
            hand['fingers'].append([joints, tip])
        thumbwards = hand['fingers'][1][0][0]-hand['fingers'][4][0][0]
        hand['across'] = unit(thumbwards-ahead*(thumbwards@ahead)-palm*(thumbwards@palm))
        hand['long'] = (hand['fingers'][2][0][0]-wrist)@ahead
        for i, x in enumerate(hand['fingers']):
            d = unit(x[1]-x[0][2])
            up = -palm if i else -.55*palm+.80*hand['across']
            x.append(unit(up-d*(up@d)))
        out[side] = hand
    return out


def measured(it, p, hands):
    """Half the width of each nail, in millimetres, from the width of the finger it sits on."""
    out = []
    for f, (joints, tip, up) in zip(FINGERS, hands['r']['fingers']):
        own = p[it.body.weight(f+'_03_r') > .6]-joints[2]
        d = unit(tip-joints[2])
        a, b = own@d, own@np.cross(d, up)
        on = (a > .35*((tip-joints[2])@d)) & (a < .8*((tip-joints[2])@d))
        out.append(np.ptp(b[on])/2*1000*BODIES[it.name].get('nails', .70))
    return out


def hinged(it, data, hands):
    """All four fingers bend about one line, though their own joints lie up to a centimetre from it. A short bend
    would fold the skin into itself there, so it is spread over three centimetres of each finger."""
    q, w = data[:, :3], data[:, 6:33]
    for side, h in hands.items():
        near, tips = (it.BONES.index(b+'_'+side) for b in ('fingers', 'tips'))
        on = np.flatnonzero((q[:, 0]*h['wrist'][0] > 0) & (w[:, near]+w[:, tips] > .5))
        chains = [np.vstack([joints, tip]) for joints, tip, _ in h['fingers']]
        away = np.full((len(chains), len(on)), 9.)
        for i, c in enumerate(chains):
            for a, b in zip(c[:-1], c[1:]):
                u = np.clip((q[on]-a)@(b-a)/((b-a)@(b-a)), 0, 1)
                away[i] = np.minimum(away[i], np.linalg.norm(q[on]-a-u[:, None]*(b-a), axis=1))
        for i, c in enumerate(chains):
            if i:
                own = on[away.argmin(0) == i]
                d = unit(unit(c[1]-c[0])+unit(c[2]-c[1]))
                far = smooth(-.015*it.k, .015*it.k, (q[own]-c[1])@d-.25*((it.joints['tips_'+side]-c[1])@d))
                both = w[own, near]+w[own, tips]
                w[own, near], w[own, tips] = both*(1-far), both*far


def handed(it, data, t, p):
    """Arms and hands of somebody who has worked with them: tendons, veins, knuckles, folds and nails. The last
    columns of the answer tell where they are: vein, fold, knuckle, palm, depth of the
    finest folds, nail, edge of a nail, its free end."""
    k = it.k
    hands = fingers(it, p)
    lines, knuckles = [], []
    # How much work and years show in them.
    worn = BODIES.get(it.name, {}).get('worn', 1.)
    # The bones of the knuckles stand out before the folds are laid over them.
    for h in hands.values():
        for i, (joints, tip, up) in enumerate(h['fingers']):
            if i:
                knuckles.append((joints[0]-h['palm']*.011*k, 1.2))
            for j, x in enumerate(np.vstack([joints, tip])[1:3]):
                d = unit(tip-joints[1])
                knuckles.append((x+unit(up-d*(up@d))*(.0085 if i else .0100)*k*(1-.15*j)*(.86 if i == 4 else 1), .55 if j else 1.))
    for at, much in knuckles:
        d2 = ((data[:, :3]-at)**2).sum(1)
        data[:, :3] += data[:, 3:6]*(np.exp(-d2/(.0065*k)**2)*.55*much*.001*k)[:, None]
    skin = it.space['tree'](data[:, :3], t)

    def laid(points, direction):
        """A line drawn on the skin from outside, against `direction`."""
        at, n = [], []
        for x in points:
            h = skin.ray_cast(Vector(x+direction*.05), Vector(-direction), .09)
            if h[0] is not None:
                at.append(np.array(h[0]))
                n.append(np.array(h[1]))
        if len(at) < 4:
            return None
        at, n = np.array(at), np.array(n)
        for _ in range(4):
            at[1:-1] = (at[:-2]+2*at[1:-1]+at[2:])/4
            n[1:-1] = (n[:-2]+2*n[1:-1]+n[2:])/4
        n = unit(n)
        return at, n, np.cross(unit(np.gradient(at, axis=0)), n), np.linspace(0, 1, len(at))

    def curve(q, steps=60):
        q = np.array(q, float)
        l = np.linspace(0, len(q)-1, steps)
        i = np.clip(l.astype(int), 0, len(q)-2)
        a = np.vstack([2*q[0]-q[1], q, 2*q[-1]-q[-2]])
        u = (l-i)[:, None]
        a, b, c, d = (a[i+j] for j in range(4))
        return .5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(3*b-a-3*c+d)*u**3)

    def add(line, **f):
        if line is not None:
            lines.append((f, *line, worn))
    for side, h in hands.items():
        flat = lambda q: h['wrist']+q[:, :1]*h['long']*h['ahead']+q[:, 1:]*h['long']*h['across']
        for number, (path, high, wide) in enumerate(VEINS):
            q = np.array(path)+.03*np.sin(np.arange(2*len(path)).reshape(-1, 2)*1.9+number+(side == 'l')*2.2)
            add(laid(flat(curve(q)), -h['palm']), deep=-high, wide=wide, reach=5)
        for path, deep, wide in PALM:
            add(laid(flat(curve(path)), h['palm']), deep=deep, wide=wide, swell=.25, reach=5)
        for i, (joints, tip, up) in enumerate(h['fingers']):
            chain = np.vstack([joints, tip])
            if i:
                # The tendon to its knuckle.
                a = h['wrist']+.18*(joints[0]-h['wrist'])+h['across']*(.004*(2.5-i))
                add(laid(a+np.linspace(0, .97, 40)[:, None]*(joints[0]-a), -h['palm']), deep=-.65, wide=2.3, reach=7)
            for j in (1, 2):
                before, after = unit(chain[j]-chain[j-1]), unit(chain[j+1]-chain[j])
                d = unit(before+after)
                out = unit(up-d*(up@d))
                cross = np.cross(d, out)
                folds = [(-.0036, .35), (-.0013, .55), (.0011, .50), (.0034, .30)] if j == 1 else [(-.0014, .32), (.0008, .36), (.0028, .2)]
                for number, (along, deep) in enumerate(folds):
                    angle = np.linspace(-1.05, 1.05, 26)
                    around = np.cos(angle)[:, None]*out+np.sin(angle)[:, None]*cross
                    bow = (along*k*(1+.5*np.sin(angle)**2)+.0004*np.sin(angle*3+number*2+i))[:, None]*d
                    at, n = [], []
                    for x, v in zip(chain[j]+bow, around):
                        c = skin.ray_cast(Vector(x+v*.03), Vector(-v), .05)
                        if c[0] is not None:
                            at.append(np.array(c[0]))
                            n.append(np.array(c[1]))
                    if len(at) > 8:
                        at, n = np.array(at), np.array(n)
                        lines.append((dict(deep=deep*.4, dent=deep, wide=.75, swell=.12, reach=2.2), at, n, np.cross(unit(np.gradient(at, axis=0)), n), np.linspace(0, 1, len(at)), worn))
                # The folds inside, where it bends.
                angle = np.linspace(-1.0, 1.0, 22)
                for along in ((0,) if j == 2 else (-.0010, .0012)):
                    at, n = [], []
                    for v in np.cos(angle)[:, None]*-out+np.sin(angle)[:, None]*cross:
                        c = skin.ray_cast(Vector(chain[j]+d*along+v*.03), Vector(-v), .05)
                        if c[0] is not None:
                            at.append(np.array(c[0]))
                            n.append(np.array(c[1]))
                    if len(at) > 8:
                        at, n = np.array(at), np.array(n)
                        lines.append((dict(deep=.15, dent=.40, wide=.75, reach=2.5), at, n, np.cross(unit(np.gradient(at, axis=0)), n), np.linspace(0, 1, len(at)), worn))
    # Nails need points of their own.
    nails = [a*.001*k for a in NAILS] if it.name not in BODIES else [a*.001 for a in measured(it, p, hands)]
    plates = [(chain_, tip, up, i) for h in hands.values() for i, (chain_, tip, up) in enumerate(h['fingers'])]

    def nailwards(q):
        out = np.full(len(q), .02)
        for joints, tip, up, i in plates:
            long = np.linalg.norm(tip-joints[2])
            near = np.linalg.norm(q-(joints[2]+.8*(tip-joints[2])+up*.004), axis=1)
            out = np.minimum(out, .0011+.5*np.maximum(0, near-.6*long))
        return out
    data, t = finer(it, data, t, nailwards)
    data[:, 3:6] = it.surface_normals(data[:, :3], t, joined(data[:, :3]))
    data, t = pressed(it, data, t, lines, .0008)
    q, n = data[:, :3], data[:, 3:6].copy()
    nail, edge, tipped = np.zeros(len(q)), np.zeros(len(q)), np.zeros(len(q))
    for joints, tip, up, i in plates:
        d = unit(tip-joints[2])
        long = (tip-joints[2])@d
        cross = np.cross(d, up)
        x = q-joints[2]
        a, b, c = x@d, x@cross, x@up
        half = nails[i]
        # A plate with a round root. `far` is the distance inside its edge.
        root = long-nails[i]*2.15
        inside = np.minimum(half-abs(b), a-root-half*.45*(b/half)**2)
        own = (c > -.001) & (a > .2*long) & (a < long+.004) & (abs(b) < half*1.8) & (n@up > -.25)
        inside = np.where(own, inside, -.02)
        plate = smooth(-.0001, .0004, inside)
        fold = np.exp(-((inside+.0004)/.00055)**2)*(1-smooth(-.0025, .0, a-long))
        wall = np.exp(-((inside+.0017)/.0009)**2)*(1-smooth(-.004, -.001, a-long))
        data[:, :3] += n*(own*(-.00042*fold+.00022*wall+.00016*plate)*k)[:, None]
        # Beyond the finger the plate goes on a little, thin and pale.
        data[:, :3] += d*(own*plate*smooth(-.0022, .0003, a-long)*.0006*k)[:, None]
        nail = np.maximum(nail, plate*own)
        edge = np.maximum(edge, own*fold)
        tipped = np.maximum(tipped, own*plate*smooth(-.0020, -.0008, a-long))
    data[:, 3:6] = it.surface_normals(data[:, :3], t, joined(data[:, :3]))
    hinged(it, data, hands)
    return np.column_stack([data, marks(it, data[:, :3], data[:, 3:6], hands, lines, [x for x, _ in knuckles]), nail, edge, tipped]), t


def marks(it, q, n, hands, lines, knuckles):
    """Where skin.py finds the veins, the folds, the knuckles and the palms: from 0 to 1 for each point. And how
    deep the finest folds are, in millimetres."""
    k = it.k
    vein, fold, bone, dent = (np.zeros(len(q)) for _ in range(4))
    for f, p, *_ in lines:
        near = nearest(p)
        box = np.flatnonzero((q > p.min(0)-.006).all(1) & (q < p.max(0)+.006).all(1))
        d = np.array([near.find(Vector(x))[2] for x in q[box]])
        to = vein if f['deep'] < 0 and f['wide'] < 2 else fold if f['deep'] > 0 else None
        if to is not None and len(box):
            deep = f.get('dent', abs(f['deep']))
            to[box] = np.maximum(to[box], np.exp(-(d/(f['wide']*1.1*.001*k))**2)*min(1, deep/.45))
            if 'dent' in f:
                dent[box] = np.maximum(dent[box], np.exp(-(d/(f['wide']*.001*k))**2)*deep)
    for at in knuckles:
        bone = np.maximum(bone, np.exp(-((q-at)**2).sum(1)/(.0105*k)**2))
    palm = np.zeros(len(q))
    for h in hands.values():
        near = (np.linalg.norm(q-(h['wrist']+.09*k*h['ahead']), axis=1) < .115*k)
        palm = np.where(near, smooth(-.15, .55, n@h['palm'])*smooth(-.035*k, .0, (q-h['wrist'])@h['ahead']), palm)
    return np.column_stack([vein, fold, bone, palm, dent])


def seen(it, data):
    """How much each point of the head is looked at: the face, and hardly what hair and collar cover."""
    x, y, z = ((data[:, :3]-it.joints['head'])/it.k).T
    face = smooth(.02, -.035, y)*smooth(-.105, -.06, z)*(1-smooth(.090, .125, z))
    middle = np.min([np.linalg.norm((data[:, :3]-it.joints['head'])/it.k-c, axis=1) for c in ((-.030, -.09, .057), (.030, -.09, .057), (0, -.10, -.007))], 0)
    return np.clip(.12+.55*face+.33*smooth(.045, .018, middle), 0, 1)


def settled(it, p, t, rounds=40):
    """Points moved to the middle of their neighbours wherever a triangle lies upside down."""
    group = joined(p)
    q = np.zeros((group.max()+1, 3))
    q[group] = p
    f = group[t]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    degree = np.bincount(e.ravel(), minlength=len(q))[:, None]
    for i in range(rounds):
        n = np.cross(q[f[:, 1]]-q[f[:, 0]], q[f[:, 2]]-q[f[:, 0]])
        v = np.zeros_like(q)
        for j in range(3):
            np.add.at(v, f[:, j], unit(n))
        # The points of a triangle count its neighbours, not itself.
        around = sum(v[f[:, j]]-unit(n) for j in range(3))
        wrong = (n*around).sum(1) < 0
        if not wrong.any():
            break
        total = np.zeros_like(q)
        np.add.at(total, e[:, 0], q[e[:, 1]])
        np.add.at(total, e[:, 1], q[e[:, 0]])
        on = np.unique(f[wrong])
        q[on] += .6*(total[on]/np.maximum(degree[on], 1)-q[on])
    return q[group]


def replaced(it, out, t, data, full):
    """Texture places put right along the seams. Where points were drawn together over a seam, a triangle can
    otherwise reach from one part of the sheet to another. The middle of a triangle tells which part is its own."""
    p, uv = data[:, :3], data[:, 33:35]
    full = full[~stretched(p, uv, full)]
    whole = BVHTree.FromPolygons(p.tolist(), full.tolist(), all_triangles=True)
    flat = np.column_stack([uv[full].mean(1), np.zeros(len(full))])
    near = nearest(flat)
    scale = np.linalg.norm(uv[full[:, 1]]-uv[full[:, 0]], axis=1)/np.maximum(np.linalg.norm(p[full[:, 1]]-p[full[:, 0]], axis=1), 1e-9)
    corner = out[t][:, :, 33:35].copy()
    moved = 0
    for i, f in enumerate(out[t][:, :, :3]):
        middle = f.mean(0)
        k = whole.find_nearest(Vector(middle))[2]
        away = np.linalg.norm(f-middle, axis=1)
        reach = 2.2*away*max(scale[k], .3)+.0006
        wrong = np.linalg.norm(corner[i]-flat[k, :2], axis=1) > reach
        if not wrong.any():
            continue
        own = [j for _, j, _ in near.find_range(Vector(flat[k]), reach.max()*1.3)] or [k]
        for j in np.flatnonzero(wrong):
            x = Vector(f[j]+.06*(middle-f[j]))
            best = min(own, key=lambda q: (closest_point_on_tri(x, *(Vector(v) for v in p[full[q]]))-x).length_squared)
            a, b, c = p[full[best]]
            y, z, w = b-a, c-a, f[j]-a
            m = np.array([[y@y, y@z], [y@z, z@z]])
            s = np.linalg.solve(m+np.eye(2)*1e-9*np.trace(m), np.array([w@y, w@z]))
            s = np.clip(s, -1.5, 2.5)
            corner[i, j] = np.array([1-s.sum(), *s])@uv[full[best]]
            moved += 1
    print('along seams', moved, 'corners put right')
    points = joined(out[:, :3])[t].ravel()
    _, one, index = np.unique(np.column_stack([points, np.round(corner.reshape(-1, 2)*4096).astype(int)]), axis=0, return_index=True, return_inverse=True)
    new = out[t.ravel()[one]].copy()
    new[:, 33:35] = corner.reshape(-1, 2)[one]
    return new, index.reshape(-1, 3)


def thinned(it, data, t, count, dear):
    """Fewer triangles where the skin is smooth or seldom seen. `data` holds a point in its columns 0-2, its
    texture place in 33-34 and whatever else goes along. `dear` tells from 0 to 1 how much a point matters.
    The normals of the fine surface are kept, so the thinner one is lit the same."""
    group = joined(data[:, :3])
    first, f, full = np.unique(group, return_index=True)[1], group[t], t
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    t, f = t[ok], f[ok]
    m = bpy.data.meshes.new('Thin')
    m.from_pydata(data[first, :3].tolist(), [], f.tolist())
    m.uv_layers.new(name='UV').data.foreach_set('uv', data[t.ravel(), 33:35].astype('f').ravel())
    rest = np.delete(np.arange(3, data.shape[1]), [30, 31])
    for i in range(0, len(rest), 3):
        x = np.zeros((len(first), 3), 'f')
        x[:, :len(rest[i:i+3])] = data[first][:, rest[i:i+3]]
        m.attributes.new(f'c{i}', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', x.ravel())
    o = bpy.data.objects.new('Thin', m)
    it.scene.collection.objects.link(o)
    g = o.vertex_groups.new(name='dear')
    # A point that weighs nothing would never be taken away.
    for i, a in enumerate(1-.95*dear[first]):
        g.add([i], float(a), 'REPLACE')
    it.modify(o, 'DECIMATE', ratio=count/len(f), vertex_group='dear', vertex_group_factor=THIN, use_collapse_triangulate=True)
    m = o.data
    m.calc_loop_triangles()
    v, corner = (np.empty(3*len(m.loop_triangles), int) for _ in range(2))
    m.loop_triangles.foreach_get('vertices', v)
    m.loop_triangles.foreach_get('loops', corner)
    st = np.empty(2*len(m.loops), 'f')
    m.uv_layers.active.data.foreach_get('uv', st)
    st = st.reshape(-1, 2)[corner]
    u, one, index = np.unique(np.column_stack([v, np.round(st*8192).astype(int)]), axis=0, return_index=True, return_inverse=True)
    out = np.zeros((len(u), data.shape[1]))
    out[:, :3] = it.coords(o)[u[:, 0]]
    out[:, 33:35] = st[one]
    for i in range(0, len(rest), 3):
        x = np.empty(3*len(m.vertices), 'f')
        m.attributes[f'c{i}'].data.foreach_get('vector', x)
        out[:, rest[i:i+3]] = x.reshape(-1, 3)[u[:, 0]][:, :len(rest[i:i+3])]
    out[:, 3:6] = unit(out[:, 3:6])
    # Four joints to a point, no more.
    np.put_along_axis(out, 6+np.argsort(-out[:, 6:33], axis=1)[:, 4:], 0, 1)
    out[:, 6:33] = np.where(out[:, 6:33] < .002, 0, out[:, 6:33])
    out[:, 6:33] /= out[:, 6:33].sum(1, keepdims=True)
    bpy.data.objects.remove(o)
    t = index.reshape(-1, 3)
    out[:, :3] = settled(it, out[:, :3], t)
    out, t = replaced(it, out, t, data, full)
    if data.shape[1] > 60:
        i = 35+3*MORPHS.index('blink')
        out[:, i:i+3] = settled(it, out[:, :3]+out[:, i:i+3], t)-out[:, :3]
    return out, t


def gums(it):
    """Teeth of sixty-six years in pale gums. Which is which stands in the picture that came with them."""
    a = it.human['Teeth']
    image = next(i for i in bpy.data.images if i.name.split('.')[0] == 'teeth')
    wide, high = image.size
    c = np.empty(wide*high*4, 'f')
    image.pixels.foreach_get(c)
    c = c.reshape(high, wide, 4)[::-1, :, :3]
    c = c[np.clip((a.uv[:, 1]*high).astype(int), 0, high-1), np.clip((a.uv[:, 0]*wide).astype(int), 0, wide-1)]
    piece = it.space['islands'](len(a.base), a.tris)
    lit = c.sum(1) > .15
    red = np.array([(c[(piece == i) & lit, 0]/np.maximum(c[(piece == i) & lit, 1], .02)).mean() if ((piece == i) & lit).any() else 1 for i in range(piece.max()+1)])[piece]
    shade = np.random.default_rng(3).uniform(.86, 1.04, piece.max()+1)[piece][:, None]
    own = BODIES.get(it.name, {})
    return np.where((red > 1.5)[:, None], np.array(own.get('gum', (.400, .170, .145))), np.array(own.get('tooth', (.560, .480, .365)))*shade)


def eyes(it):
    """Two clean balls in the place of the body's own, whose iris lies in a hollow behind a lens.
    A ball has a dome over the iris, as the cornea has. Only the front half is needed."""
    a = it.human['Eyes']
    q = it.place(a)
    white = np.unique(a.tris[a.material == 0])
    out = dict(p=[], n=[], uv=[], t=[])
    centres = []
    rows, columns = 22, 40
    # From straight ahead to a little past the side, closer together at the edge of the dome.
    lean = np.concatenate([[0], np.linspace(.06, .60, 11), np.linspace(.68, 1.78, rows-11)])
    for s in (-1, 1):
        c, _ = ball(q[white][q[white][:, 0]*s > 0])
        centres.append(c)
        r = BALL*it.k
        turn = np.arange(columns)*2*np.pi/columns
        d = np.stack([np.outer(np.sin(lean), np.cos(turn)), -np.outer(np.cos(lean), np.ones(columns)), np.outer(np.sin(lean), np.sin(turn))], -1)
        rise = r+DOME*it.k*(1-smooth(.12, .50, lean))[:, None, None]
        p = (c+d*rise).reshape(-1, 3)
        i = np.arange((rows)*columns).reshape(rows, columns)
        j = np.roll(i, -1, 1)
        t = np.concatenate([np.stack([i[:-1], j[:-1], i[1:]], -1).reshape(-1, 3), np.stack([j[:-1], j[1:], i[1:]], -1).reshape(-1, 3)])
        out['t'].append(t+len(np.concatenate(out['p'])) if out['p'] else t)
        out['p'].append(p)
        out['uv'].append(.5+.5*(d/1.0)[..., [0, 2]].reshape(-1, 2))
    p, t = np.concatenate(out['p']), np.concatenate(out['t'])
    n = it.surface_normals(p, t)
    side = (p[:, 0] > 0).astype(int)
    if (n*(p-np.array(centres)[side])).sum(1).mean() < 0:
        t, n = t[:, ::-1], -n
    p, t = p, t[np.linalg.norm(np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]]), axis=1) > 1e-12]
    return dict(Eyes_p=p, Eyes_n=n, Eyes_uv=np.concatenate(out['uv']), Eyes_t=t, Eyes_m=np.zeros(len(t), int),
                eye_centres=np.array(centres), Eyes_tint=whites(p, np.array(centres)[side], BODIES.get(it.name)))


def whites(p, c, own=None):
    """The white of an eye that has seen much: a little yellow, and red towards its corners."""
    d = unit(p-c)
    side = np.clip(abs(d[:, 0])/.75, 0, 1)
    red = smooth(.45, 1.05, side)[:, None]
    if own:
        # Younger eyes are clearer. Water and tears redden them all over.
        red = np.clip(red*(.55+own.get('red', 0))+.30*own.get('red', 0), 0, 1)
        return np.array(own.get('white', (.590, .565, .525)))*(1-red)+np.array([.555, .385, .350])*red
    return np.array([.565, .530, .480])*(1-red)+np.array([.540, .400, .355])*red


def whole(it, save=True):
    """The skin of somebody in fewer clothes. It is made in one piece and only parted at the end, so that no
    seam shows where head, trunk and limbs meet."""
    body, k, joints, B = it.body, it.k, it.joints, it.B
    own = BODIES[it.name]
    p = plain(it, it.place(body))
    w = it.condense(body, p, joints)
    morphs = expressions(it, p)
    # Tired eyes are not wide open: the lower lid stands a little higher too.
    slit = own.get('slit', 0)
    p = sealed(it, p+HEAVY[it.name]*morphs['blink']+slit*morphs['slit'])
    morphs['blink'], morphs['slit'] = (1-HEAVY[it.name])*morphs['blink'], (1-slit)*morphs['slit']
    q, f = it.compact(np.column_stack([p, w, body.uv]+[morphs[m] for m in MORPHS]), body.tris)
    o = it.sheet('Skin', q[:, :3], f, q[:, 3:30], q[:, 30:32])
    base = it.coords(o)
    near = nearest(q[:, :3])
    order = np.array([near.find(Vector(v))[1] for v in base])
    of = it.levels(o, 1)
    fine = of(base)
    deltas = [of(base+q[order, 32+3*i:35+3*i])-fine for i in range(len(MORPHS))]
    it.put(o, base)
    it.activate(o)
    bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
    v, n, g, uv, f = it.triangles(o)
    near = nearest(fine)
    at = np.array([near.find(Vector(x))[1] for x in v])
    data, f = sculpted(it, np.column_stack([v, n, g, uv]+[d[at] for d in deltas]), f)
    data, f = handed(it, data, f, p)
    label = regions(it, data, f)
    arms, t = it.compact(data, f[label == 1])
    np.savez(folder(it)/'arms.npz', p=arms[:, :3], n=arms[:, 3:6], uv=arms[:, 33:35], marks=arms[:, 68:76], t=t)
    print('in full', len(f), 'triangles')
    # How much each part is looked at decides how many of the triangles it keeps.
    wrists = np.min([np.linalg.norm(data[:, :3]-joints[b], axis=1) for b in ('hand_r', 'hand_l', 'tips_r', 'tips_l')], 0)
    part = np.zeros(len(data), int)
    part[f] = label[:, None]
    dear = np.select([part == 0, part == 1], [.25+.75*seen(it, data), own.get('hand', .32)*np.clip(.62-.50*smooth(.06*k, .13*k, wrists)+.38*np.max(data[:, 73:75], 1), 0, 1)], own['trunk'])
    data, f = thinned(it, data, f, own['triangles'], dear)
    label = regions(it, data, f)
    out = {}
    for i, region in enumerate(('head', 'arms', 'torso', 'legs')):
        if region in own.get('without', ()):
            continue
        x, t = it.compact(data, f[label == i])
        if region == 'legs':
            x[:, 3:6] = kneed(it, x[:, :3], x[:, 3:6])
        out.update({region+'_p': x[:, :3], region+'_n': x[:, 3:6], region+'_w': x[:, 6:33], region+'_uv': x[:, 33:35], region+'_t': t,
                    region+'_tint': np.tile(own.get('first', [.50, .33, .25]), (len(x), 1))})
        if region == 'head':
            out.update({'head_'+m: x[:, 35+3*j:38+3*j] for j, m in enumerate(MORPHS)})
        if region == 'arms':
            out['arms_marks'] = np.clip(x[:, 68:76], 0, 1)
        if region in ('torso', 'legs'):
            # skin.py gives this one even colour.
            out[region+'_plain'] = covered(it, x[:, :3], it.place(body), 0)
        print(region, len(x), 'points', len(t), 'triangles', flush=True)
    out.update(rest(it), body_p=p, body_w=w, body_t=body.tris, body_uv=body.uv, iris=np.array(own['iris']),
               rest=np.array([joints[b] for b in sorted(B, key=B.get)]))
    if save:
        np.savez(folder(it)/'figure.npz', **out)
    return out


def kneed(it, p, n):
    """Knees of bone: a kneecap, the tendon below it and a hollow on either side. The body has them as one soft bend, and
    the light finds them by the normals alone, so no point has to move."""
    k, own = it.k, BODIES[it.name]

    def height(q):
        out = np.zeros(len(q))
        for s in 'rl':
            j = it.joints['calf_'+s]
            x, z = (q[:, 0]-j[0]+np.sign(j[0])*.011*k)/k, (q[:, 2]-j[2]-.012*k)/k
            bone = .0040*(1-smooth(.62, 1.30, np.hypot(x/.022, z/.027)))
            tendon = .0022*np.exp(-(x/.010)**2)*smooth(-.085, -.055, z)*(1-smooth(-.034, -.022, z))
            sides = .0026*np.exp(-((abs(x)-.029)/.011)**2-((z+.022)/.018)**2)
            above = .0014*np.exp(-(x/.030)**2-((z-.043)/.012)**2)
            out += bone+tendon-sides-above
        return out*k*own.get('knees', 1)*(abs(q[:, 2]-it.joints['calf_r'][2]) < .14*k)
    step = .002
    slope = np.column_stack([(height(p+e)-height(p-e))/(2*step) for e in np.eye(3)*step])
    # Only the front of the leg has any of this.
    slope *= smooth(.15, .65, -n[:, 1])[:, None]
    return unit(n-(slope-n*(slope*n).sum(1)[:, None]))


def covered(it, q, p, out=.012):
    """How far places `q` lie under what somebody with the body `p` swims in, from 0 outside to 1. It begins `out` before the edge."""
    hip, k = it.joints['thigh_l'][2], it.k
    if it.name == 'sara':
        return smooth(-out, .024-out, it.cutting(q, p, it.joints))
    return smooth(hip-.24*k, hip-.18*k, q[:, 2])*(1-smooth(hip+.07*k, hip+.13*k, q[:, 2]))*(1-smooth(.20*k, .22*k, abs(q[:, 0])))


def plain(it, p):
    """The body with nothing but a smooth surface where swimwear lies on it, which nobody ever takes off."""
    if 'without' in BODIES[it.name]:
        return p
    group = joined(p)
    t = group[it.body.tris]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    one = np.zeros((group.max()+1, 3))
    # Hollows are filled as cloth would span them.
    much = covered(it, p, p)
    one[group] = it.bridged(p, it.body.tris, 60, much)
    on = np.zeros((len(one), 1))
    np.maximum.at(on[:, 0], group, much)
    a = one
    # A step in and a step out, so that whatever is smaller than a hand goes and the size stays.
    for _ in range(160):
        a = one+(it.relax(e, a, 1, .5)-one)*on
        a = one+(it.relax(e, a, 1, -.513)-one)*on
    return a[group]


def joined_(p):
    """A number for each place, the same for points of two pieces that came from one."""
    return (np.round(p*1e6).astype(np.int64)*[1, 4_000_037, 16_000_057_000_003]).sum(1)


def regions(it, data, t):
    """0 head, 1 arms, 2 trunk and 3 legs, for each triangle."""
    w = data[:, 6:33]
    arm = w[:, [it.B[b] for b in ARM]].sum(1)[t].mean(1)
    leg = w[:, [it.B[b+'_'+s] for s in 'rl' for b in ('thigh', 'calf', 'foot', 'toes')]].sum(1)[t].mean(1)
    q = data[t][:, :, :3].mean(1)
    head = (q[:, 2]-it.joints['neck'][2] > BODIES[it.name].get('neck', -.012)*it.k) & (abs(q[:, 0]) < .15*it.k) & (arm < .3)
    return np.select([head, arm > .55, leg > .5], [0, 1, 3], 2)


def rest(it):
    """Teeth, tongue and eyes, and where the wrists are."""
    out = {}
    for name in ('Teeth', 'Tongue'):
        a = it.human[name]
        q = it.place(a)
        if it.name in BODIES:
            # A little farther in, so that lips that are hardly parted show the dark between them and no bright line.
            q = q+[0, .0014*it.k, .0004*it.k]
            if name == 'Teeth':
                # The lower ones stood against the rim of the lip and shone there.
                q = q+np.outer(q[:, 2] < q[:, 2].mean(), [0, .0010, -.0015])
        out.update({name+'_p': q, name+'_n': it.surface_normals(q, a.tris), name+'_uv': a.uv, name+'_t': a.tris,
                    name+'_m': a.material})
    out.update(eyes(it))
    out['wrists'] = np.array([it.joints['hand_r'], it.joints['hand_l']])
    out['Teeth_tint'], out['Tongue_tint'] = gums(it), np.tile([.36, .145, .125], (len(out['Tongue_p']), 1))
    teeth = out['Teeth_p']
    out['lower_teeth'] = teeth[:, 2] < teeth[:, 2].mean()
    return out


def figure(it, save=True):
    if it.name in BODIES:
        return whole(it, save)
    body, k, joints, B = it.body, it.k, it.joints, it.B
    p = it.place(body)
    w = it.condense(body, p, joints)
    morphs = expressions(it, p)
    # The lids hang a little at rest. What they have fallen already is less left for them to fall.
    p = sealed(it, p+HEAVY[it.name]*morphs['blink'])
    morphs['blink'] = (1-HEAVY[it.name])*morphs['blink']
    t = body.tris
    arm = w[:, [B[b] for b in ARM]].sum(1)
    regions = dict(head=(p[:, 2] > joints['neck'][2]-.115*k) & (abs(p[:, 0]) < .15*k) & (arm < .3), arms=arm > .55)
    out = {}
    for region, keep in regions.items():
        q = np.column_stack([p, w, body.uv]+[morphs[m] for m in MORPHS])
        q, f = it.compact(q, t[keep[t].all(1)])
        o = it.sheet(region, q[:, :3], f, q[:, 3:30], q[:, 30:32])
        base = it.coords(o)
        near = nearest(q[:, :3])
        order = np.array([near.find(Vector(v))[1] for v in base])
        of = it.levels(o, 1)
        fine = of(base)
        deltas = {m: of(base+q[order, 32+3*i:35+3*i])-fine for i, m in enumerate(MORPHS)} if region == 'head' else {}
        it.put(o, base)
        it.activate(o)
        bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
        v, n, g, uv, f = it.triangles(o)
        near = nearest(fine)
        at = np.array([near.find(Vector(x))[1] for x in v])
        if region == 'head':
            data, f = sculpted(it, np.column_stack([v, n, g, uv]+[deltas[m][at] for m in MORPHS]), f)
            data, f = thinned(it, data, f, HEAD, seen(it, data))
            v, n, g, uv = data[:, :3], data[:, 3:6], data[:, 6:33], data[:, 33:35]
            deltas = {m: data[:, 35+3*i:38+3*i] for i, m in enumerate(MORPHS)}
            tint = np.tile([.50, .33, .25], (len(v), 1))
            at = slice(None)
        else:
            data, f = handed(it, np.column_stack([v, n, g, uv]), f, p)
            print('arms in full', len(f), 'triangles')
            np.savez(folder(it)/'arms.npz', p=data[:, :3], n=data[:, 3:6], uv=data[:, 33:35], marks=data[:, 35:43], t=f)
            wrists = np.min([np.linalg.norm(data[:, :3]-joints[b], axis=1) for b in ('hand_r', 'hand_l', 'tips_r', 'tips_l')], 0)
            nails = np.max(data[:, 40:42], 1)
            data, f = thinned(it, data, f, ARMS, np.clip(.62-.45*smooth(.06*k, .13*k, wrists)+.38*nails, 0, 1))
            v, n, g, uv, out['arms_marks'] = data[:, :3], data[:, 3:6], data[:, 6:33], data[:, 33:35], np.clip(data[:, 35:43], 0, 1)
            tint = np.tile([.50, .33, .25], (len(v), 1))
        out.update({region+'_p': v, region+'_n': n, region+'_w': g, region+'_uv': uv, region+'_t': f})
        out.update({region+'_'+m: d[at] for m, d in deltas.items()})
        out[region+'_tint'] = tint
        print(region, len(v), 'points', len(f), 'triangles', flush=True)
    out.update(rest(it), body_p=p, body_w=w, body_t=t, body_uv=body.uv)
    if save:
        np.savez(folder(it)/'figure.npz', **out)
    return out


def fine(it):
    """Brows, lashes and down: single hairs, which follow the face through the point of the skin nearest to their root."""
    rng = np.random.default_rng(FINE[it.name]['seed'])
    own = FINE[it.name]
    d = np.load(folder(it)/'figure.npz')
    k, joint = it.k, it.joints['head']
    sheet = Sheet(d['head_p'], d['head_n'], d['head_uv'], d['head_t'], joint)
    skin = it.space['tree'](d['head_p'], d['head_t'])
    near = nearest(np.column_stack([d['head_uv'], np.zeros(len(d['head_uv']))]))
    out = []

    def keep(q, u, v, kind, width, tone, n):
        root = near.find(Vector((u, v, 0)))[1]
        out.append((q-joint, kind, np.asarray(width)*k, float(np.clip(tone, 0, 1)), root, n))

    def lie(at, n, way, long, lift, curl, steps):
        """A hair that leaves the skin along `way` and rises by `lift`, then bends by `curl` towards the skin."""
        q = [at-n*.0003]
        for s in range(steps-1):
            a = lift*(1-s/(steps-1)*curl)
            q.append(q[-1]+(way*math.cos(a)+n*math.sin(a))*long/(steps-1))
        q = np.array(q)
        for j in range(1, steps):
            h, m, _, _ = skin.find_nearest(Vector(q[j]))
            up = (q[j]-np.array(h))@np.array(m)
            if up < .00012:
                q[j] += np.array(m)*(.00012-up)
        return q

    def ways(u, v):
        """A point of the skin, its normal, and the directions outwards and down the face there."""
        side = 1 if v > MIDDLE else -1
        at, n = sheet.on(u, v)
        a, b = sheet.on(u, v+side*.002)[0]-sheet.on(u, v-side*.002)[0], sheet.on(u+.002, v)[0]-sheet.on(u-.002, v)[0]
        return at, n, unit(a-n*(a@n)), unit(b-n*(b@n))

    # Brows: thin at the nose, where the hairs stand up, and lying outwards from there. Some have turned white.
    line = np.array(own['brow'])
    for side in (-1, 1):
        for i in range(own['brows']):
            s = rng.beta(1.25, 1.45)
            u0, v0 = (np.interp(s*(len(line)-1), range(len(line)), line[:, j]) for j in range(2))
            half = np.interp(s, [0, .12, .45, .8, 1], [.0026, .0034, .0030, .0019, .0008])*own.get('brow_wide', 1)
            across = np.clip(rng.normal(0, .52), -1.15, 1.15)
            u, v = u0+across*half+(.0003 if side > 0 else -.0002), MIDDLE+side*(v0+rng.normal()*.0006)
            at, n, outwards, down = ways(u, v)
            # Those at the upper rim lean down, those at the lower rim up, so that they meet in the middle.
            angle = np.interp(s, [0, .10, .30, .60, 1], [1.30, .95, .42, .05, -.38])+.42*across*float(smooth(.08, .4, s))+rng.normal()*.16
            way = outwards*math.cos(angle)-down*math.sin(angle)
            long = rng.uniform(.0048, .0082)*np.interp(s, [0, .12, .7, 1], [.75, 1, .92, .62])*k*own.get('brow_long', 1)
            q = lie(at, n, unit(way), long, rng.uniform(.20, .50), 1.5, 4)
            # A hair hangs a little.
            q += down*np.linspace(0, 1, 4)[:, None]**2*long*rng.uniform(0, .12)
            white = rng.random() < own['white']
            keep(q, u, v, 1, own['brow_width']*np.array([.9, 1, .8, .3])*rng.uniform(.75, 1.2), rng.uniform(.62, .95) if white else rng.uniform(0, .26), n)

    # Lashes grow from the outer edge of each lid. The upper ones curve up, the lower ones are hardly there.
    for lid, count in (('upper', own['lashes'][0]), ('lower', own['lashes'][1])):
        edge = np.array(LIDS[lid])
        for side in (-1, 1):
            c = d['eye_centres'][0 if side > 0 else 1]
            for i in range(count):
                s = np.clip((i+rng.uniform(-.45, .45)+.5)/count, .02, .98)
                s = .10+.88*s
                u0, v0 = (np.interp(s*(len(edge)-1), range(len(edge)), edge[:, j]) for j in range(2))
                u, v = u0+(-.0004 if lid == 'upper' else .0002)+rng.normal()*.00012, MIDDLE+side*v0
                at, n = sheet.on(u, v)
                ray = unit((at-c)*[1, 1, .15])
                fan = np.array([-side*(s-.42)*.75, 0, 0])
                up = np.array([0, 0, 1.])
                if lid == 'upper':
                    long = rng.uniform(.0048, .0070)*np.interp(s, [0, .25, .75, 1], [.55, .9, 1.1, .8])*k*own.get('lash_long', 1)
                    a, b = unit(ray+fan-.22*up), unit(ray*.75+fan+.75*up)
                else:
                    long = rng.uniform(.0024, .0038)*k
                    a, b = unit(ray+fan+.05*up), unit(ray*.6+fan-.75*up)
                stray = rng.normal(size=3)*.10
                q = [at-ray*.0002]
                for x in np.linspace(.15, 1, 4):
                    q.append(q[-1]+unit(a*(1-x)+b*x+stray)*long/4)
                wide = (own['lash_width'] if lid == 'upper' else own['lash_width']*.62)*np.array([1.15, 1.05, .85, .6, .2])*rng.uniform(.8, 1.15)
                keep(np.array(q), u, v, 2, wide, rng.uniform(0, .08) if lid == 'upper' else rng.uniform(.10, .4), unit(ray))

    # Down that only shows against the light: along the cheeks and the jaw, and on the upper lip.
    places = [((.8850, .0800), (.0240, .0180), .46), ((.9200, .0600), (.0170, .0200), .28), ((.8925, .0110), (.0032, .0090), .17), ((.9380, .0100), (.0080, .0150), .09)]
    made_ = 0
    while made_ < own['down']:
        a, b, _ = places[rng.choice(len(places), p=[x[2] for x in places])]
        u, v = a[0]+rng.normal()*b[0]*.8, a[1]+rng.normal()*b[1]*.8
        if v < 0 or v > .125 or u < .845 or u > .965 or abs(v-.0325) < .014 and u < .862:
            continue
        if v < .0215 and np.interp(v, *np.array(LIPS['upper'])[:, ::-1].T)-.0006 < u < np.interp(v, *np.array(LIPS['lower'])[:, ::-1].T)+.0006:
            continue
        side = rng.choice([-1, 1])
        at, n, outwards, down = ways(u, MIDDLE+side*v)
        lip = u < .9 and v < .022
        way = down+(outwards*(.55*v/.012) if lip else outwards*.55)+rng.normal(size=3)*.22
        way = unit(way-n*(way@n))
        long = rng.uniform(.0014, .0024)*k if lip else rng.uniform(.0018, .0036)*k
        keep(lie(at, n, way, long, rng.uniform(.45, .85), .9, 3), u, MIDDLE+side*v, 3, np.array([.00004, .00004, .00002])*own.get('downy', 1)*rng.uniform(.8, 1.2), rng.uniform(.88, 1), n)
        made_ += 1
    order = rng.permutation(len(out))
    out = [out[i] for i in order]
    count = np.array([len(x[0]) for x in out])
    each = lambda values, kind=float: np.repeat(np.array(values, kind), count, axis=0)
    points = np.concatenate([x[0] for x in out])
    kinds = each([x[1] for x in out], int)
    np.savez(folder(it)/'fine.npz', points=points, start=np.concatenate([[0], np.cumsum(count)]), kind=kinds,
             width=np.concatenate([np.broadcast_to(x[2], len(x[0])) for x in out]), seed=each(rng.random(len(out))), tone=each([x[3] for x in out]),
             **({'colours': np.array(own['colours'])} if 'colours' in own else {}),
             root=each([x[4] for x in out], int), out=each([x[5] for x in out]), open=np.ones(len(points)), sway=np.zeros(len(points)))
    print('fine', {n: int((np.array([x[1] for x in out]) == i).sum()) for i, n in ((1, 'brow'), (2, 'lash'), (3, 'down'))}, 'hairs', len(points), 'points')


if __name__ == '__main__':
    if 'figure' in steps:
        figure(faced(NAME))
    if 'fine' in steps:
        fine(tailor(NAME))
