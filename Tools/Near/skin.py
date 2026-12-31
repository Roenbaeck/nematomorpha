"""The skin of somebody seen from two metres: a sheet for the face, and a colour for every point elsewhere.

    /usr/bin/python3 Tools/Near/skin.py paint      skin.png, hands.png and the tints in figure.npz

face.py takes its tables of folds from here, so that a fold in the mesh and the line in its bottom are one.
"""
from pathlib import Path
import os
import sys
import numpy as np

root = Path(__file__).resolve().parents[2]
SHEET = np.array([.700, .285, 1.000, .755])
WIDE, TALL = 768, 1200
HANDS = np.array([.355, .795, .770, .995])   # her right hand and then her left, on hands.png
HAND_WIDE, HAND_TALL = 1536, 740
RELIEF = .00125                         # what the fourth channel is worth from black to white, in metres
BONES = ['pelvis', 'spine', 'chest', 'neck', 'head'] + [b+'_'+s for s in 'rl' for b in ('clavicle', 'upper', 'fore', 'twist', 'hand', 'fingers', 'tips', 'thigh', 'calf', 'foot', 'toes')]
MIDDLE = .5176                          # of the face, across the sheet


# Folds that are pressed into the mesh. A path lies on the texture sheet, where every body has its face in
# the same place: u down the face and v outwards from its middle, or 'front' for (outwards, up) in
# centimetres from the joint of the head. It runs down or outwards, and the skin swells on its outer or upper
# side. `deep`, `wide`, `swell`, `reach` (how far the swelling goes) and `over` (how far it leans over the
# fold) are in millimetres, `grow` how much more there is of it at the end than at the beginning, `opens` the share of
# it that goes when the eye closes.
FOLDS = {'maj': dict(
    nose=dict(at=[(.8694, .0119), (.8725, .0170), (.8809, .0206), (.8923, .0281), (.9060, .0332), (.9150, .0353)],
              deep=.80, wide=2.7, swell=1.3, reach=18, over=.5, grow=-.5),
    mouth=dict(at=[(.9120, .0210), (.9176, .0238), (.9245, .0280), (.9323, .0318)], deep=.7, wide=1.8, swell=.8, reach=11, over=.4),
    lid=dict(at=[(.8385, .0212), (.8348, .0244), (.8324, .0276), (.8300, .0325), (.8302, .0378), (.8328, .0406), (.8361, .0429), (.8390, .0470)],
             deep=.7, wide=.8, swell=1.1, reach=8, over=1.7, grow=.9, opens=.8),
    under=dict(at=[(.8429, .0238), (.8457, .0280), (.8465, .0331), (.8457, .0376), (.8437, .0407), (.8418, .0424)], deep=.32, wide=.8, swell=.25, reach=3),
    bag=dict(at=[(.8444, .0230), (.8528, .0230), (.8574, .0278), (.8575, .0348), (.8549, .0423), (.8487, .0480)], deep=.35, wide=1.8, swell=.6, reach=6),
    crow1=dict(at=[(.8346, .0490), (.8334, .0585), (.8310, .0690)], deep=.30, wide=.9, swell=.12, reach=3),
    crow2=dict(at=[(.8390, .0520), (.8394, .0620), (.8393, .0720)], deep=.35, wide=.9, swell=.15, reach=3),
    crow3=dict(at=[(.8430, .0490), (.8458, .0595), (.8493, .0675)], deep=.30, wide=.9, swell=.12, reach=3),
    brow1=dict(at=[(.8130, 0), (.8126, .0120), (.8118, .0280), (.8135, .0450)], deep=.22, wide=1.5, swell=.2, reach=7, middle=1),
    brow2=dict(at=[(.8056, 0), (.8052, .0130), (.8042, .0300), (.8062, .0470)], deep=.20, wide=1.5, swell=.2, reach=7, middle=1),
    brow3=dict(at=[(.7960, 0), (.7955, .0140), (.7955, .0280)], deep=.14, wide=1.5, swell=.12, reach=7, middle=1),
    frown=dict(at=[(.8140, .0066), (.8180, .0076), (.8235, .0070)], deep=.16, wide=1.3, swell=.10, reach=4),
    neck1=dict(front=[(0, -7.0), (2.0, -6.8), (4.0, -6.1), (5.4, -5.0)], deep=.55, wide=2.6, swell=1.2, reach=15, over=.3, middle=1),
    neck2=dict(front=[(0, -9.1), (2.0, -8.9), (4.0, -8.1)], deep=.45, wide=1.9, swell=.6, reach=12, over=.2, middle=1)),
    }


def like(name, wander, **much):
    """The folds of somebody else, each with so much of its depth, and not quite in the same places."""
    out = {}
    for number, (key, a) in enumerate(much.items()):
        f = dict(FOLDS[name][key])
        for part in ('deep', 'swell', 'over'):
            if part in f:
                f[part] = round(f[part]*a, 3)
        line = 'at' if 'at' in f else 'front'
        q = np.array(f[line], float)
        if key == 'mouth':
            # Maj's begins right at the corner of her mouth, which is drawn up less than theirs.
            q += [.0014, .0016]
        q[1:] += (.0007 if line == 'at' else .12)*np.sin(np.arange(q.size).reshape(q.shape)*1.7+number*2.9+wander)[1:]*(key not in ('lid', 'under'))
        f[line] = [tuple(x) for x in q]
        out[key] = f
    return out


FOLDS['sara'] = like('maj', 1, nose=.28, lid=.95, under=.62, crow2=.22, neck1=.45, neck2=.3)
FOLDS['police'] = like('maj', 2, nose=.80, mouth=.35, lid=1., under=.95, bag=.62, crow1=.7, crow2=.8, crow3=.7, brow1=.75, brow2=.7, brow3=.4, frown=.45, neck1=.7, neck2=.5)
FOLDS['johan'] = like('maj', 3, nose=.55, lid=.95, under=.75, bag=.35, crow1=.40, crow2=.5, crow3=.35, brow1=.50, brow2=.4, neck1=.7, neck2=.5)
FOLDS['anders'] = like('maj', 4, nose=1.1, mouth=.75, lid=1.15, under=1.2, bag=1.35, crow1=1.2, crow2=1.25, crow3=1.2, brow1=1.3, brow2=1.3, brow3=1.2, frown=.8, neck1=1.4, neck2=1.4)
# The edges of the lids and of the lips on the sheet, as (u, v) from the inner corner to the outer one, or from the middle.
LIDS = dict(upper=[(.8390, .0215), (.8368, .0250), (.8348, .0300), (.8342, .0340), (.8346, .0380), (.8362, .0410), (.8380, .0425)],
            lower=[(.8405, .0215), (.8425, .0250), (.8440, .0300), (.8445, .0340), (.8437, .0380), (.8410, .0410), (.8390, .0425)])
LIPS = dict(upper=[(.9000, 0), (.8988, .003), (.8984, .006), (.8995, .010), (.9022, .014), (.9062, .018), (.9095, .0205)],
            lower=[(.9210, 0), (.9207, .006), (.9185, .012), (.9150, .017), (.9110, .0205)])

# Albedo, linear. `ruddy` is how much blood shows where wind and sun have been, `veins` how many fine ones have
# broken on each cheek, `spots` how many the sun has left, `lines` how deep the finest lines are.
SKINS = {'maj': dict(skin=(.575, .375, .285), ruddy=1., veins=75, spots=130, lines=.8, lips=(.430, .205, .175), seed=66),
         # `size` is how much finer the sheet is than Maj's, `cold` how much an hour in a wet swimsuit shows, `hairy` how much hair darkens
         # limbs and chest, `stubble` how dense it is and its colour, `roots` what hair takes of the light from the scalp below it.
         'sara': dict(skin=(.610, .425, .335), ruddy=.62, veins=5, spots=60, lines=.26, lips=(.400, .205, .190), seed=35, size=2, cold=1., tan=.55, roots=(.50, .42, .36)),
         'police': dict(skin=(.560, .365, .275), ruddy=.72, veins=16, spots=70, lines=.55, lips=(.400, .215, .175), seed=45, size=1.5, tan=1.,
                        stubble=(.42, (.070, .055, .045)), roots=(.29, .31, .33)),
         'johan': dict(skin=(.625, .437, .345), ruddy=.80, nose=.75, veins=14, spots=60, lines=.45, lips=(.400, .205, .165), seed=40, size=1.5, tan=.6, cold=.25,
                       hairy=.6, stubble=(.72, (.200, .138, .086)), roots=(.27, .29, .24)),
         'anders': dict(skin=(.550, .335, .250), ruddy=1.32, veins=95, spots=170, nose=.62, lines=.88, lips=(.400, .200, .170), seed=62, size=1.5, tan=1.25,
                        hairy=.35, stubble=(.50, (.42, .39, .36)), roots=(.80, .77, .75))}


def ease(a, b, x):
    k = np.clip((x-a)/(b-a), 0, 1)
    return k*k*(3-2*k)


def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def stretched(p, uv, t):
    """A few triangles at the finger tips of the body reach from one part of its texture to another."""
    side = lambda x: np.max([np.linalg.norm(x[t[:, i]]-x[t[:, i-1]], axis=1) for i in range(3)], 0)
    return (side(uv) > 4*side(p)) & (side(uv) > .003)


def raster(uv, t, values, wide=WIDE, tall=TALL, sheet=SHEET, most=120):
    """Values at the corners of triangles, laid out on the sheet. Zero where nothing lies."""
    out = np.zeros((tall, wide, values.shape[1]))
    on = np.zeros((tall, wide), bool)
    q = (uv-sheet[:2])/(sheet[2:]-sheet[:2])*[wide, tall]-.5
    for a, b, c in t:
        x, y = q[[a, b, c]].T
        x0, x1 = max(0, int(np.floor(x.min()))), min(wide-1, int(np.ceil(x.max())))
        y0, y1 = max(0, int(np.floor(y.min()))), min(tall-1, int(np.ceil(y.max())))
        if x1 < x0 or y1 < y0:
            continue
        d = (x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
        if abs(d) < 1e-9 or x1-x0 > most or y1-y0 > most:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1))
        v = ((X-x[0])*(y[2]-y[0])-(x[2]-x[0])*(Y-y[0]))/d
        w = ((x[1]-x[0])*(Y-y[0])-(X-x[0])*(y[1]-y[0]))/d
        k = (v > -.02) & (w > -.02) & (v+w < 1.02)
        out[Y[k], X[k]] = (1-v[k]-w[k])[:, None]*values[a]+v[k][:, None]*values[b]+w[k][:, None]*values[c]
        on[Y[k], X[k]] = True
    return out, on


def fractal(shape, cell, seed, octaves=4):
    from scipy.ndimage import gaussian_filter
    g = np.random.default_rng(seed)
    x = sum(gaussian_filter(g.normal(size=shape), cell/2**i)*(cell/2**i)*.55**i for i in range(octaves))
    return x/x.std()


def place(u, v):
    """A place on the sheet, as a row and a column."""
    return np.stack([(np.asarray(v)-SHEET[1])/(SHEET[3]-SHEET[1])*TALL-.5, (np.asarray(u)-SHEET[0])/(SHEET[2]-SHEET[0])*WIDE-.5], -1)


def drawn(strokes, size=(TALL, WIDE)):
    """Lines on an empty sheet: a list of (points as rows and columns, how much at each, how wide in points)."""
    from scipy.ndimage import gaussian_filter
    out = np.zeros(size)
    for wide in sorted({s[2] for s in strokes}):
        layer = np.zeros(size)
        for q, much, w in strokes:
            if w != wide:
                continue
            far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
            n = max(2, int(far[-1]/.4))
            x = np.linspace(0, far[-1], n)
            r, c, a = np.interp(x, far, q[:, 0]), np.interp(x, far, q[:, 1]), np.interp(x, far, much)
            i, j = np.floor(r).astype(int), np.floor(c).astype(int)
            for di, wi in ((0, 1-r+i), (1, r-i)):
                for dj, wj in ((0, 1-c+j), (1, c-j)):
                    ok = (i+di >= 0) & (i+di < size[0]) & (j+dj >= 0) & (j+dj < size[1])
                    np.add.at(layer, (i[ok]+di, j[ok]+dj), (a*wi*wj)[ok]*far[-1]/(n-1))
        out += gaussian_filter(layer, wide, truncate=3.5)*np.sqrt(2*np.pi)*wide
    return out


def smoothed(q, steps=40):
    """A curve through points."""
    q = np.array(q, float)
    l = np.linspace(0, len(q)-1, steps)
    i = np.clip(l.astype(int), 0, len(q)-2)
    a = np.vstack([2*q[0]-q[1], q, 2*q[-1]-q[-2]])
    u = (l-i)[:, None]
    a, b, c, d = (a[i+j] for j in range(4))
    return .5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(3*b-a-3*c+d)*u**3)


def fine_lines(rng, much, size=1):
    """The lines that are too fine for the mesh: a list of strokes, their depth in millimetres."""
    out = []

    def field(count, at, spread, way, long, deep, wander=.25, wide=.75, both=True):
        """Short lines about a place, each along the direction `way` has there."""
        for _ in range(count):
            u, v = at[0]+rng.normal()*spread[0], at[1]+rng.normal()*spread[1]
            side = rng.choice([-1, 1]) if both else 1
            step, l = .0011, rng.uniform(*long)
            n = max(4, int(l/step/2.6))
            a = np.array([u, v])
            turn, path = rng.normal()*wander, [a]
            for _ in range(n):
                d = np.array(way(*a), float)
                d /= np.linalg.norm(d)+1e-12
                turn += rng.normal()*wander*.35
                c, s = np.cos(turn), np.sin(turn)
                a = a+np.array([c*d[0]-s*d[1], s*d[0]+c*d[1]])*step*2.6
                path.append(a)
                turn *= .8
            path = np.array(path)
            e = np.sin(np.pi*np.linspace(.04, .96, len(path)))**.8*rng.uniform(*deep)*much
            out.append((place(path[:, 0], MIDDLE+side*path[:, 1]), e, wide))
    eye = np.array([.8392, .0325])
    round_ = lambda u, v: (-(v-eye[1]), (u-eye[0]))
    away = lambda u, v: (u-.8385, v-.036)
    field(46, (.8400, .0590), (.0075, .0070), away, (.008, .022), (.05, .20))
    field(46, (.8500, .0340), (.0032, .0090), round_, (.006, .016), (.04, .13))
    field(26, (.8490, .0340), (.0036, .0090), away, (.004, .008), (.03, .08))
    field(30, (.8312, .0330), (.0018, .0090), round_, (.006, .014), (.03, .09))
    field(60, (.8080, .0200), (.0090, .0220), lambda u, v: (.03*np.sin(v*90), 1), (.018, .050), (.03, .11), .10)
    field(14, (.8190, .0050), (.0040, .0040), lambda u, v: (1, .1), (.006, .012), (.04, .10))
    # Above the lip they stand upright and fan out a little.
    for v in np.linspace(-.0195, .0195, 25)+rng.normal(size=25)*.0006:
        top, low = .8985-rng.uniform(.004, .0100)*(1-.35*abs(v)/.02), np.interp(abs(v), *np.array(LIPS['upper'])[:, ::-1].T)+rng.uniform(.0, .0018)
        l = np.linspace(0, 1, 8)
        path = np.stack([top+(low-top)*l, v*(1.10-.10*l)+rng.normal()*.0004*np.sin(l*4)], 1)
        out.append((place(path[:, 0], MIDDLE+path[:, 1]), (.25+.75*l)*(1-.6*ease(.85, 1, l))*rng.uniform(.10, .30)*much, .85))
    for v in np.linspace(-.016, .016, 15)+rng.normal(size=15)*.0008:
        high = np.interp(abs(v), *np.array(LIPS['lower'])[:, ::-1].T)
        l = np.linspace(0, 1, 6)
        out.append((place(high-.001+l*rng.uniform(.003, .007), MIDDLE+v*(1+.12*l)), (1-l)**.7*rng.uniform(.06, .16)*much, .85))
    for v in np.linspace(-.0190, .0190, 62)+rng.normal(size=62)*.0003:
        l = np.linspace(0, 1, 6)
        high, low = (np.interp(abs(v), *np.array(LIPS[a])[:, ::-1].T) for a in ('upper', 'lower'))
        for a, b in ((high+.0004, .9075), (.9100, low-.0006)):
            out.append((place(a+(b-a)*l, MIDDLE+v*(1+.05*np.sin(l*3+v*900))), np.sin(np.pi*np.linspace(.1, .9, 6))*rng.uniform(.03, .13), .7))
    # Weathered cheeks: along the fold beside the nose, and more faintly across.
    along = lambda u, v: (1, .42)
    field(150, (.8860, .0520), (.0170, .0130), along, (.008, .024), (.02, .085), .22, .7)
    field(90, (.8900, .0560), (.0170, .0140), lambda u, v: (-.42, 1), (.006, .016), (.015, .055), .22, .7)
    field(50, (.9330, .0400), (.0080, .0140), lambda u, v: (.5, 1), (.008, .018), (.02, .08), .3)
    # The throat, across and along.
    field(170, (.9640, .0400), (.0090, .0350), lambda u, v: (.12, 1), (.012, .040), (.03, .12), .15)
    field(80, (.9660, .0400), (.0090, .0350), lambda u, v: (1, .15), (.006, .014), (.02, .07), .2)
    return out


def fold_lines(name, much=.22):
    """The bottoms of the folds in the mesh, a little darker and sharper than it can show them."""
    out = []
    for number, (key, f) in enumerate(FOLDS[name].items()):
        if 'at' not in f:
            continue
        for side in (1, -1):
            a = unevenly(f['at'], number, side, 'at')
            q = smoothed(a)
            l = np.linspace(.05, .95, len(q))
            deep = min(f['deep'], 1.)*much
            deep *= dict(lid=.6, under=.6, bag=.5, nose=.5).get(key, 1)
            out.append((place(q[:, 0], MIDDLE+side*q[:, 1]), np.sin(np.pi*(l if not f.get('middle') else .5+.45*l))**.7*deep, 1.0))
    return out


def unevenly(path, number, side, key):
    """The two halves of a face are never quite the same. Mesh and sheet agree on how."""
    a = np.array(path, float)
    a[1:] += (.0006 if key == 'at' else .08)*np.sin(np.arange(a.size).reshape(a.shape)*2.1+number*1.7+side*2)[1:]
    return a


def paint(name):
    global WIDE, TALL
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
    folder = root/'work/near'/name
    if 'trial' in sys.argv:
        folder = folder/'face/trial'
    own = SKINS[name]
    size_ = own.get('size', 1)
    WIDE, TALL = int(WIDE*size_), int(TALL*size_)
    skin_, seed = np.array(own['skin']), own['seed']
    rng = np.random.default_rng(seed)
    made = dict(np.load(folder/'figure.npz'))
    photo = np.array(Image.open(root/'Sources/Kitchen/Stage/skin_albedo.jpg').convert('RGB'))/255.
    size = photo.shape[0]
    look = lambda uv: np.stack([map_coordinates(photo[..., i], [uv[..., 1]*size-.5, uv[..., 0]*size-.5], order=1, mode='nearest') for i in range(3)], -1)**2.2
    lay, on = raster(made['head_uv'], made['head_t'], np.column_stack([made['head_p'], made['head_n']]), WIDE, TALL, most=120*size_)
    u = SHEET[0]+(np.arange(WIDE)+.5)/WIDE*(SHEET[2]-SHEET[0])
    v = SHEET[1]+(np.arange(TALL)+.5)/TALL*(SHEET[3]-SHEET[1])
    U, W = np.meshgrid(u, v-MIDDLE)
    V = abs(W)
    shape = (TALL, WIDE)
    spot = lambda a, b, c, d: np.exp(-((U-a)/c)**2-((V-b)/d)**2)
    noise = lambda cell, k, octaves=4: fractal(shape, cell*size_, seed*100+k, octaves)
    tone = look(np.stack([U, W+MIDDLE], -1))
    # Of the photograph only the grain is kept. Its lids are red with cold and its lips are painted.
    grey = tone.mean(2)
    grain = grey/np.maximum(gaussian_filter(grey, 9*size_), 1e-3)
    grain = np.clip(grain, .8, 1.2)**.7

    # Where things are.
    upper, lower = (np.interp(V, *np.array(LIPS[a])[:, ::-1].T, right=0) for a in ('upper', 'lower'))
    wobble = .00025*noise(3, 1, 2)
    lips = np.where(V < .0212, ease(-.0009, .0009, U-upper+wobble)*ease(-.0011, .0011, lower-U+wobble), 0)*(1-ease(.0195, .0212, V))
    top, low = (np.interp(V, *np.array(LIDS[a])[:, ::-1].T, left=0, right=0) for a in ('upper', 'lower'))
    band = (V > .0205) & (V < .0435)
    rims = np.where(band, ease(-.0004, .0006, U-top)*ease(-.0002, .0008, low-U), 0)
    rims = gaussian_filter(rims, .8*size_)
    nostrils = np.exp(-((U-.8772)/.0022)**2-((V-.0078)/.0030)**2)
    cheek, nose = .82*spot(.8680, .0520, .0240, .0260), spot(.8685, 0, .0110, .0120)+.8*spot(.8720, .0135, .0065, .0050)
    ear = spot(.846, .143, .022, .024)
    chin = spot(.936, 0, .010, .020)
    under = spot(.8478, .0330, .0042, .0110)+.5*spot(.8440, .0225, .0040, .0040)
    lids_ = spot(.8320, .0330, .0040, .0110)
    brow = ease(.832, .815, U)*(1-ease(.060, .085, V))

    # Pigment and blood, as what each takes away of the light.
    c = np.log(np.tile(skin_, (*shape, 1)))
    add = lambda much, colour: np.multiply.outer(much, np.log(np.array(colour, float)))
    blotch = np.clip(1+.17*noise(24, 2, 3)+.10*noise(6, 3, 3), .4, 1.6)
    blood = own['ruddy']*(1.05*cheek+own.get('nose', 1.)*nose+.75*ear+.28*chin+.12*brow+.34*spot(.905, 0, .022, .030))*blotch
    c += add(blood, (1.02, .765, .750))
    c += add(.75*under*(1+.25*noise(8, 4, 3)), (.905, .800, .885))
    c += add(.55*lids_, (.955, .840, .850))
    # The jaw is paler and cooler, the forehead a little yellower and browner from the sun.
    c += add(.5*spot(.925, .040, .020, .030), (1.01, 1.03, 1.05))
    c += add(.55*brow, (.985, .965, .900))
    # Throat: reddened by the sun in blotches, pale in the shade of the chin.
    c += add(ease(.955, .985, U)*np.clip(.55+.35*noise(9, 5, 3), 0, 1.4), (.985, .860, .860))
    c += np.multiply.outer(.035*noise(26, 6, 4)+.022*noise(5, 7, 3), [.55, 1., 1.15])
    c += np.log(grain)[..., None]*[.8, 1., 1.05]

    # Spots from thirty summers: a few broad pale brown ones and many small.
    marks = np.zeros(shape)
    where = [((.8060, .0350), (.010, .020), .36), ((.8300, .0720), (.010, .012), .26), ((.8560, .0620), (.008, .012), .28), ((.8850, .0600), (.015, .015), .10)]
    for i in range(own['spots']):
        (a, b), (da, db), _ = where[rng.choice(4, p=[w[2] for w in where])]
        a, b = a+rng.normal()*da, b+rng.normal()*db
        r, q = place(a, MIDDLE+rng.choice([-1, 1])*b)
        big = rng.random() < .16
        wide = (rng.uniform(3.2, 7.5) if big else rng.uniform(.8, 2.4))*size_
        half = int(24*size_)
        y0, x0 = int(r)-half, int(q)-half
        if y0 < 0 or x0 < 0 or y0+2*half > TALL or x0+2*half > WIDE:
            continue
        Y, X = np.mgrid[y0:y0+2*half, x0:x0+2*half]
        turn, thin = rng.uniform(0, 3.14), rng.uniform(.6, 1)
        X_, Y_ = (X-q)*np.cos(turn)+(Y-r)*np.sin(turn), (-(X-q)*np.sin(turn)+(Y-r)*np.cos(turn))/thin
        d = np.hypot(X_, Y_)/wide
        d = d*(1+.10*np.sin(np.arctan2(Y_, X_)*2+i)+.07*np.sin(np.arctan2(Y_, X_)*3+3*i)+.06*np.sin(np.arctan2(Y_, X_)*5+2*i))
        s = (1-ease(.35, 1.25, d))*(rng.uniform(.30, .62) if big else rng.uniform(.25, .70))
        marks[y0:y0+2*half, x0:x0+2*half] = np.maximum(marks[y0:y0+2*half, x0:x0+2*half], s)
    c += add(marks*(1+.15*noise(2, 8, 2))*(1-lips), (.800, .640, .500))

    # Fine veins that have broken: thin red threads that wander and branch.
    threads = []

    def thread(a, turn, long, much, depth=0):
        path = [a]
        for _ in range(int(long)):
            turn += rng.normal()*.45
            a = a+np.array([np.sin(turn), np.cos(turn)])*1.25*size_
            path.append(a)
            if depth < 2 and rng.random() < .055:
                thread(a, turn+rng.choice([-1, 1])*rng.uniform(.5, 1.1), long*.5, much*.8, depth+1)
        path = np.array(path)
        threads.append((path, much*np.sin(np.pi*np.linspace(.08, .95, len(path)))**.5, .62*size_**.6))
    for side in (1, -1):
        for _ in range(own['veins']):
            thread(place(.8680+rng.normal()*.0140, MIDDLE+side*(.0520+rng.normal()*.0150)), rng.uniform(0, 6.3), rng.uniform(5, 22), rng.uniform(.10, .42))
        for _ in range(own['veins']//5):
            thread(place(.8715+rng.normal()*.0030, MIDDLE+side*(.0125+rng.normal()*.0026)), rng.uniform(0, 6.3), rng.uniform(5, 14), rng.uniform(.15, .5))
    c += add(np.clip(drawn(threads, shape), 0, .8)*(1-lips), (.910, .640, .660))

    # Lips: pale, their colour fading at the edge.
    mouth = np.log(np.array(own['lips']))+np.multiply.outer(.10*noise(5, 9, 3), [.5, 1, 1])+np.log(grain)[..., None]*.6
    c += (mouth-c)*(.86*lips*(1-.22*np.clip(noise(7, 10, 2), 0, 1)))[..., None]
    c += add(gaussian_filter(lips, 5*size_)*(1-lips)*.30, (.98, .84, .83))
    inner = np.where(V < .0195, ease(.9035, .9060, U)*ease(.9135, .9112, U), 0)
    c += add(.8*inner, (.80, .60, .58))
    # The roots of the lashes darken the edge of the upper lid.
    root_ = np.where(band, np.exp(-((U-top+.0005)/.0006)**2), 0)*ease(.0215, .0270, V)
    c += add(.75*root_, (.55, .45, .42))
    # The edge of the lids is bare and moist, the inner corner red.
    c += (np.log(np.array([.52, .275, .235]))-c)*(.80*rims)[..., None]
    c += add(.9*spot(.8402, .0218, .0020, .0022), (.93, .62, .60))
    c += add(np.clip(nostrils*1.3, 0, 1), (.55, .33, .30))

    # Relief, in millimetres below the skin.
    deep = drawn([(a, b, c_*size_**.6) for a, b, c_ in fine_lines(rng, own['lines'])+fold_lines(name)], shape)
    deep = deep*(1-rims)
    pits = np.clip(noise(1.05/size_**.5, 11, 1)-.9, 0, 2)
    pore = .35+1.0*np.clip(nose, 0, 1)+.75*cheek+.35*chin+.25*brow
    orange = .5*chin+.25*cheek+.12
    away = (1-lips)*(1-rims)*(1-.7*under)*(1-.6*lids_)
    c += add(np.clip(deep, 0, 1.), (.62, .42, .38))
    c += add(pits*pore*away*.10, (.72, .60, .55))
    relief = -deep-(.085*pits*pore+.018*noise(1.3, 12, 2)+.020*orange*noise(3.0, 13, 2))*away+.020*marks
    if name != 'maj':
        c, relief = changed(own, made, lay, on, c, relief, U, V, W, lips, rims, noise, spot, look, seed, folder)
    relief = np.clip(.62+relief*.001/RELIEF, 0, 1)

    # Carry the colour past the seams.
    near = distance_transform_edt(~on, return_distances=False, return_indices=True)
    rgb = np.clip(np.exp(c), 0, 1)[tuple(near)]
    relief = relief[tuple(near)]
    code = lambda x: np.where(x < .0031308, 12.92*x, 1.055*np.clip(x, 0, 1)**(1/2.4)-.055)
    Image.fromarray((np.dstack([code(rgb), relief])*255+.5).astype('u1'), 'RGBA').save(folder/'skin.png', optimize=True)
    print('skin', (folder/'skin.png').stat().st_size, 'bytes, mean', rgb[on].mean(0).round(3), 'relief', relief[on].min().round(2), relief[on].max().round(2))

    # What the sheet does not reach is coloured point by point, from the sheet at its rim.
    uv = made['head_uv']
    p = made['head_p']
    q = place(uv[:, 0], uv[:, 1])
    from_sheet = np.stack([map_coordinates(rgb[..., i], q.T, order=1, mode='nearest') for i in range(3)], 1)
    inside = ((uv > SHEET[:2]+.004) & (uv < SHEET[2:]-.004)).all(1)
    g = np.random.default_rng(seed+1)
    waves = [(g.normal(size=3)*f, g.uniform(0, 6.3), a) for f, a in ((60, 1), (60, 1), (110, .8), (110, .8), (190, .6), (190, .6), (320, .4), (320, .4))]
    cloud = lambda x: sum(a*np.sin(x@w+o) for w, o, a in waves)/1.6
    sunned = np.exp(add(np.clip(.55+.45*cloud(p), 0, 1.3), (.985, .860, .860)))
    mouth_in = (uv[:, 0] > .745) & (uv[:, 1] > .855)
    tint = np.where(inside[:, None], from_sheet, skin_*sunned*(1+.05*cloud(p*2.3))[:, None])
    tint = np.where(mouth_in[:, None], [.300, .095, .080], tint)
    if name != 'maj':
        under_ = bare(made, 'head', own, cloud, look)
        covered = scalp_of(made, folder)
        if covered is not None:
            # The crown lies beyond the sheet.
            under_ = under_*np.array(own['roots'])**covered[:, None]
        tint = np.where((~inside & ~mouth_in)[:, None], under_, tint)
        for part in ('torso', 'legs'):
            if part+'_p' in made:
                made[part+'_tint'] = bare(made, part, own, cloud, look)
    made['head_tint'] = tint
    fine_ = np.load(folder/'arms.npz')
    spots = sunspots(fine_['p'], fine_['n'], np.clip(fine_['marks'], 0, 1), made['wrists'], own)
    made['arms_tint'] = limbs(*(made['arms_'+a] for a in ('p', 'n', 'marks', 'uv')), made['wrists'], spots, own, cloud, look, None if name == 'maj' else made)
    hand_sheet(folder, made['wrists'], spots, own, cloud, look, None if name == 'maj' else made)
    new = folder/'figure.new.npz'
    np.savez(new, **made)
    os.replace(new, folder/'figure.npz')


def clouds(seed):
    """Slow waves of colour through all of the skin."""
    g = np.random.default_rng(seed+1)
    waves = [(g.normal(size=3)*f, g.uniform(0, 6.3), a) for f, a in ((60, 1), (60, 1), (110, .8), (110, .8), (190, .6), (190, .6), (320, .4), (320, .4))]
    return lambda x: sum(a*np.sin(x@w+o) for w, o, a in waves)/1.6


def bare(made, part, own, cloud, look, at=None):
    """The colour of trunk, legs and neck at every point, or at places `at` with their normals. It is that of the arms where they meet."""
    p, n, uv = (made[part+a] for a in ('_p', '_n', '_uv')) if at is None else at
    c = np.log(np.tile(np.array(own['skin']), (len(p), 1)))
    on = np.multiply.outer(.045*cloud(p*.8)+.030*cloud(p*2.2+3), [.6, 1., 1.15])+touched(made, p, n, own, cloud)
    if uv is not None:
        on += grained(made, p, uv, look)[:, None]
    if part+'_plain' in made:
        # What swimwear covers is even: nobody ever sees it.
        on *= (1-made[part+'_plain'])[:, None]
    return np.clip(np.exp(c+on), 0, 1)


def grained(made, p, uv, look):
    """The grain of the photograph on trunk and limbs. It is gone where the neck begins, which has its own from the sheet."""
    grain = look(uv).mean(1)
    neck = made['rest'][3][2]
    return np.log(np.clip(grain/np.median(look(made['arms_uv']).mean(1)), .75, 1.25))*.35*(1-ease(neck-.16, neck-.09, p[:, 2]))


def touched(made, p, n, own, cloud):
    """What sun, blood, cold and hair have done to the skin, in the whole body's own measures. Head, trunk and limbs all add it, so
    that it runs on where they meet."""
    add = lambda much, colour: np.multiply.outer(much, np.log(np.array(colour, float)))
    joint = {b: made['rest'][i] for i, b in enumerate(BONES)}
    near = lambda b, r, off=(0, 0, 0): np.exp(-((p-joint[b]-np.array(off))**2).sum(1)/r**2)
    c = np.zeros((len(p), 3))
    tan = own.get('tan', 1)
    neck = joint['neck'][2]
    # Shoulders, the nape and a wedge below the throat have had most of the summer.
    high = ease(neck-.20, neck-.02, p[:, 2])*(1-ease(neck+.02, neck+.12, p[:, 2])*.6)
    c += add(tan*high*(.30+.55*np.clip(n[:, 2], 0, 1)+.35*np.exp(-(p[:, 0]/.075)**2)*np.clip(-n[:, 1], 0, 1))*(1+.25*cloud(p*1.3)), (.955, .885, .845))
    # Blood where bones lie under the skin, and in the feet.
    for s in 'rl':
        side = -1 if s == 'r' else 1
        c += add(.72*near('calf_'+s, .044, (-side*.011, -.070, .010))*(1+.3*cloud(p*3)), (.965, .760, .735))
        c += add(.90*near('fore_'+s, .036, (side*.010, .032, 0))*(1+.3*cloud(p*3+2)), (.985, .800, .775))
        c += add(.55*near('toes_'+s, .060), (1., .86, .83))
    c += add(.5*(1-ease(.0, .035, p[:, 2])), (1., .84, .80))
    cold = own.get('cold', 0)
    if cold:
        # Cold skin is mottled: pale islands in a net of blue and red.
        net = np.exp(-(cloud(p*1.15+7)/.42)**2)*(1-ease(neck-.10, neck+.02, p[:, 2]))
        c += add(cold*.60*net, (.945, .865, .895))
        c += add(np.full(len(p), cold*.18), (.955, .985, 1.03))
    hairy = own.get('hairy', 0)
    if hairy:
        shin = np.max([ease(joint['foot_'+s][2]+.03, joint['foot_'+s][2]+.10, p[:, 2])*(1-ease(joint['calf_'+s][2]+.10, joint['calf_'+s][2]+.22, p[:, 2])) for s in 'rl'], 0)
        chest = np.exp(-((p[:, 2]-joint['chest'][2]-.13)/.075)**2-(p[:, 0]/.095)**2)*np.clip(-n[:, 1]*1.4, 0, 1)
        line = np.exp(-(p[:, 0]/.022)**2)*ease(joint['pelvis'][2]+.08, joint['pelvis'][2]+.12, p[:, 2])*(1-ease(joint['chest'][2], joint['chest'][2]+.1, p[:, 2]))*np.clip(-n[:, 1], 0, 1)
        lower = np.max([np.exp(-((p-(.55*joint['fore_'+s]+.45*joint['hand_'+s]))**2).sum(1)/.085**2) for s in 'rl'], 0)
        c += add(hairy*np.clip(.55*shin+.60*chest+.5*line+.45*lower, 0, 1)*(1+.35*cloud(p*4)), (.80, .775, .755))
    return c


def bearded(U, V):
    """Where a beard grows: upper lip, chin, jaw and lower cheeks, down to the throat. From 0 to 1."""
    top = np.interp(V, [0, .012, .020, .030, .045, .060, .080, .100, .114, .122], [.8835, .8850, .8868, .8990, .9075, .9045, .8900, .8700, .8480, .8200])
    low = np.interp(V, [0, .040, .080, .110, .130], [.985, .982, .968, .945, .93])
    # On the lip it has an edge. Over the cheeks it thins out.
    wide = np.interp(V, [0, .018, .034, .100, .120], [1, 1, 3.4, 3.0, 2.])
    return ease(-.0022*wide, .0045*wide, U-top)*(1-ease(-.012, .008, U-low))*(1-ease(.112, .124, V))


def scalp_of(made, folder):
    """How much of the hair's own scalp each point of the head is, once crop.py has grown it on this head."""
    if not (folder/'hair.npz').exists():
        return None
    s = np.load(folder/'hair.npz')
    if 'scalp' not in s or len(s['scalp']) != len(made['head_p']):
        print('hair.npz belongs to another head: run crop.py mask, then paint again. The scalp stays bare')
        return None
    return s['scalp']


def changed(own, made, lay, on, c, relief, U, V, W, lips, rims, noise, spot, look, seed, folder):
    """What only some have: stubble, a scalp under short hair, and a face that has been in cold water. And the throat turns into
    the skin below it, so that the sheet has no edge."""
    from scipy.ndimage import gaussian_filter
    add = lambda much, colour: np.multiply.outer(much, np.log(np.array(colour, float)))
    size = own.get('size', 1)
    shape = U.shape
    rng = np.random.default_rng(seed+9)
    cold = own.get('cold', 0)
    if cold:
        # The nose, the rims of the eyes and the ears stay red. The rest has gone pale, the lips a little blue.
        c += add(cold*(1-lips)*np.clip(.30-.45*spot(.8690, 0, .0110, .0130)-.35*spot(.846, .143, .022, .024), 0, 1), (.965, 1.0, 1.045))
        c += add(cold*.55*spot(.8700, 0, .0085, .0110)*(1+.2*noise(8, 21, 3)), (1.0, .800, .800))
        c += add(cold*.60*np.where(V > .015, spot(.8405, .0325, .0085, .0165), 0)*(1+.2*noise(8, 22, 3)), (.985, .835, .865))
        c += add(cold*.45*lips, (.90, .93, 1.12))
        c += add(cold*.30*spot(.8470, .0310, .0045, .0120), (.86, .84, .93))
    if 'stubble' in own:
        dense, colour = own['stubble']
        area = bearded(U, V)*(1-lips)*np.clip(1-.9*np.exp(-((U-.9235)/.004)**2-((V-.011)/.004)**2), 0, 1)*np.clip(1+.22*noise(14, 31, 3)+.12*noise(4, 32, 2), .35, 1.4)
        area *= 1-.35*spot(.905, .050, .014, .016)
        # The part of each hair that is still in the skin gives a cool shade. What stands out of it is drawn hair by hair.
        c += add(.50*dense*gaussian_filter(area, 1.5*size), tuple(np.array([.760, .775, .800])*.55+np.array(colour)**.18*.45))
        r, q = np.nonzero(rng.random(shape) < np.clip(area, 0, 1)*.055*(1.5/size)**2)
        r, q = r+rng.random(len(r))-.5, q+rng.random(len(q))-.5
        side = np.sign(W[np.clip(r.astype(int), 0, shape[0]-1), np.clip(q.astype(int), 0, shape[1]-1)])
        long = rng.uniform(.9, 2.6, len(r))*size/1.5*(.6+.4*dense)
        lean = side*.45+rng.normal(0, .35, len(r))
        dots = np.zeros(shape)
        dark = rng.uniform(.45, 1., len(r))
        for s in np.linspace(0, 1, 5):
            y, x = r+s*long*np.cos(lean), q+s*long*np.sin(lean)
            i, j = np.floor(y).astype(int), np.floor(x).astype(int)
            for di, wi in ((0, 1-y+i), (1, y-i)):
                for dj, wj in ((0, 1-x+j), (1, x-j)):
                    ok = (i+di >= 0) & (i+di < shape[0]) & (j+dj >= 0) & (j+dj < shape[1])
                    np.add.at(dots, (i[ok]+di, j[ok]+dj), (dark*wi*wj*(1-.45*s))[ok]*.42)
        dots = np.clip(dots, 0, 1)*dense**.5
        c += (np.log(np.array(colour))-c)*(.80*dots)[..., None]
        relief = relief+.055*dots-.012*area*dense
    covered = scalp_of(made, folder)
    if covered is not None:
        scalp = np.clip(raster(made['head_uv'], made['head_t'], covered[:, None], shape[1], shape[0], most=120*size)[0][..., 0], 0, 1)
        c += add(scalp*np.clip(1+.11*noise(1.6, 41, 2), .7, 1.3), own['roots'])
        # Lower than the skin around it, which the shader takes for matt.
        relief = relief-.26*gaussian_filter(scalp, 6*size)
    # Down the throat the sheet takes on the colour that the skin has beyond it.
    p, n = lay[..., :3], lay[..., 3:]
    z = made['rest'][3][2]
    k = (made['rest'][4][2]-z)/.083
    fade = np.where(on, 1-ease(.034*k, .078*k, p[..., 2]-z), 0)
    use = fade > 0
    body = np.log(bare(made, 'head', own, clouds(seed), look, (p[use], unit(n[use]), None)))
    c[use] += (body-c[use])*fade[use][:, None]*.999
    relief = relief*(1-.6*fade)
    return c, relief


def sunspots(p, n, m, wrists, own):
    """Freckles and the spots of age: many small ones on the arm, a few broad ones on the back of the hand."""
    g = np.random.default_rng(own['seed']+2)
    far = np.min([np.linalg.norm(p-w, axis=1) for w in wrists], 0)
    sun = tanned(p, n, m, far)
    # The points lie closer in some places than in others. Every place gets its share.
    cell = np.unique(np.floor(p/.004).astype(int), axis=0, return_index=True)[1]
    arm = cell[(sun[cell] > .45) & (far[cell] > .06)]
    hand = cell[(sun[cell] > .40) & (far[cell] < .100) & (m[cell, 5] < .1) & (m[cell, 2] < .5)]
    out = []
    for pick, count, sizes, dark in ((arm, 520, (.0008, .0019), (.20, .50)), (hand, 80, (.0006, .0013), (.30, .60)), (hand, 26, (.0018, .0034), (.35, .70))):
        for i in g.choice(pick, count):
            out.append((p[i], g.uniform(*sizes), g.uniform(*dark), g.normal(size=3)*900, g.uniform(0, 6.3)))
    return out


def tanned(p, n, m, far):
    out = np.clip(.5+.5*(n@np.array([0, .35, .4])+np.sign(p[:, 0])*n[:, 0]*.55), 0, 1)
    return (1-m[:, 3])*(.35+.65*out)*(1-ease(.26, .36, far))


def limbs(p, n, m, uv, wrists, spots, own, cloud, look, made=None):
    """Arms and hands: the colour at every point of a mesh, from what face.py has marked on it."""
    vein, fold, bone, palm, dent, nail, edge, free = m.T
    grain = look(uv).mean(1)
    grain = np.clip(grain/np.median(grain), .75, 1.25)**.35 if made is None else np.exp(grained(made, p, uv, look))
    c = np.log(np.tile(np.array(own['skin']), (len(p), 1)))+np.log(grain)[:, None]
    add = lambda much, colour: np.multiply.outer(much, np.log(np.array(colour, float)))
    far = np.min([np.linalg.norm(p-w, axis=1) for w in wrists], 0)
    back = 1-palm
    # Forearms and the backs of the hands have had the sun, mostly on the outside.
    c += add(tanned(p, n, m, far), (.93, .85, .77))
    c += np.multiply.outer(.045*cloud(p*.8)+.030*cloud(p*2.2+3), [.6, 1., 1.15])
    if made is not None:
        c += touched(made, p, unit(n), own, cloud)
    near = np.zeros(len(p))
    for at, r, dark, wave, turn in spots:
        box = np.flatnonzero((abs(p-at) < 1.6*r).all(1))
        d = np.linalg.norm(p[box]-at, axis=1)*(1+.16*np.sin((p[box]-at)@wave+turn))
        near[box] = np.maximum(near[box], (1-ease(.45*r, 1.3*r, d))*dark)
    c += add(near*(1-nail), (.77, .60, .47))
    # Blood in the palms, the tips and the knuckles. Veins lie blue under thin skin.
    c += add(.75*palm, (1.03, .84, .82))
    c += add(np.clip(bone*back*.95, 0, 1), (.99, .78, .76))
    c += add(np.clip(vein*back*.85, 0, 1), (.80, .88, .955))
    # The lines of a palm are worn pale, those over the knuckles hold more blood.
    c += add(np.clip(fold, 0, 1)*(.7-.42*palm), (.80, .62, .58))
    # A nail is pale, pinker towards its root, with a white edge that has been worked with.
    plate = np.log(np.array([.610, .400, .335]))
    c += (plate-c)*(.92*nail)[:, None]
    c += add(nail*(1-free), (1.0, .93, .92))
    c += (np.log(np.array([.620, .530, .420]))-c)*(.80*free)[:, None]
    c += add(np.clip(edge*(1-nail), 0, 1), (.80, .55, .52))
    return np.clip(np.exp(c), 0, 1)


def hand_sheet(folder, wrists, spots, own, cloud, look, made=None):
    """Both hands on a sheet of their own, for the folds and spots that lie between the points of the mesh."""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    d = np.load(folder/'arms.npz')
    p, n, uv, t = d['p'], d['n'], d['uv'], d['t']
    m = np.clip(d['marks'], 0, 1)
    colour = limbs(p, n, m, uv, wrists, spots, own, cloud, look, made)
    # The grain of the hand dies away over the wrist, where the sheet ends and the arm goes on without it.
    grain = np.zeros(len(p))
    for wrist in wrists:
        side = p[:, 0]*wrist[0] > 0
        ahead = unit((p[side]*m[side, 5:6]).sum(0)/m[side, 5].sum()-wrist)
        grain[side] = ease(-.035, .035, (p[side]-wrist)@ahead)
    m = np.column_stack([m, grain])
    keep = ((uv > HANDS[:2]) & (uv < HANDS[2:])).all(1)
    lay, on = raster(uv, t[keep[t].all(1) & ~stretched(p, uv, t)], np.column_stack([colour, m]), HAND_WIDE, HAND_TALL, HANDS)
    near = distance_transform_edt(~on, return_distances=False, return_indices=True)
    lay = lay[tuple(near)]
    rgb, m = lay[..., :3], lay[..., 3:]
    nail, grain = m[..., 5], m[..., 8]
    cells = fractal(nail.shape, 1.5, own['seed']*7, 2)
    fine = fractal(nail.shape, 1.0, own['seed']*7+1, 1)
    relief = -.75*m[..., 4]-(.035*cells+.020*fine)*(1-nail)*grain
    # Fine ridges run along a nail of that age: only a breath of them, as noise.
    rgb = rgb*np.exp((.020*cells+.012*fine)*(1-nail)*grain)[..., None]
    relief = np.clip(.62+relief*.001/RELIEF, 0, 1)
    code = lambda x: np.where(x < .0031308, 12.92*x, 1.055*np.clip(x, 0, 1)**(1/2.4)-.055)
    Image.fromarray((np.dstack([code(rgb), relief])*255+.5).astype('u1'), 'RGBA').save(folder/'hands.png', optimize=True)
    print('hands', (folder/'hands.png').stat().st_size, 'bytes')


if __name__ == '__main__':
    if 'paint' in sys.argv:
        paint(next((a for a in sys.argv[1:] if a in SKINS), 'maj'))
