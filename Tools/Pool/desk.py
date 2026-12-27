"""Patrik at the desk: how he stands, looks round and answers.

    /usr/bin/python3 Tools/Pool/desk.py act      his body, from CMU 18_08, and his eyes
    /usr/bin/python3 Tools/Pool/desk.py lips     the line, sound by sound
    /usr/bin/python3 Tools/Pool/desk.py pack     Attendant.bin for the game

README.md tells the order among the steps of attendant.py.
"""
from math import pi
from pathlib import Path
import json
import sys
import numpy as np

root = Path(__file__).resolve().parents[2]
folder = root/'work/pool/attendant'
stage = root/'Sources/Kitchen/Stage/Pool'
sys.path.insert(0, str(root/'Tools/Cast'))
import acting
from acting import Actor, B, Frames, RATE, T, back, ease, flat, mul, quat, soft

FLOOR = .344
COUNTER = 1.3975                     # the varnished top, from hall.py
EDGE = -4.663                        # its far edge, on his side
PLACE = np.array([8.505, -4.945])    # where he stands
EYE = np.array([8.47, -2.611, 1.922])  # the player
QUEUE = np.array([6.75, -2.75, 1.66])  # those who wait behind, towards the doors

# The act has a clock of its own. The question ends at ASKED. PoolShot lays that
# moment on the end of the recorded question, whatever its length.
ASKED = 8.
LENGTH = 18.
FACE = 60


def looks(t):
    """Where his eyes want to be, as a share of the way from the player to the queue. They leave
    first and arrive first. The head follows, and the shoulders only a little."""
    def share(leave, home, slow, late):
        return ease(ASKED+leave+late, ASKED+leave+late+slow, t)-ease(ASKED+home+late, ASKED+home+late+slow*.92, t)
    eyes = share(-.16, 1.12, .11, 0)
    head = share(-.16, 1.12, .62, .10)
    trunk = share(-.16, 1.12, .95, .20)
    return eyes, head, trunk


def act():
    acting.RIGS.update(acting.rigs())
    acting.RIGS.update(json.loads((folder/'rig.json').read_text()))
    him = Actor('patrik')
    t = np.arange(round(LENGTH*RATE)+1)/RATE
    n = len(t)
    eyes, head, trunk = looks(t)
    take = him.waiting(t, PLACE, pi-.03, start=2.4, sway=.55, wide=1.12)
    take.steady(4.)
    take.breathe(t, .010, .25)
    # He leans on the counter with both forearms and turns a little towards those he looks at.
    take.turn('chest+', acting.yaw(.10*trunk))
    take.turn('spine', acting.yaw(.05*trunk))
    top = COUNTER-FLOOR
    small = np.sin(2*pi*t/5.3)[:, None]*[.0008, .0005, 0]
    hands = [
        dict(side=-1, weight=1, at=np.array([8.585, -4.505, top+.024])+small, touch='wrist', finger=[-.60, .79, .00],
             palm=[.08, .06, -1.], elbow=[.62, .30, -.55], curl=.34, reach=None, steer=1.),
        dict(side=1, weight=1, at=np.array([8.268, -4.560, top+.025])-small, touch='wrist', finger=[.70, .70, .00],
             palm=[-.10, .02, -1.], elbow=[.66, .30, -.55], curl=.40, reach=None, steer=1.)]
    aim = EYE*(1-head[:, None])+(EYE+.62*(QUEUE-EYE))*head[:, None]
    # Thinking about what was asked, he drops his chin a little while she speaks.
    aim = aim-np.outer(.05*ease(3.2, 4.6, t)*(1-ease(ASKED-.3, ASKED+.4, t)), [0, 0, 1])
    a = take.settle(flat, hands=hands, look=dict(at=aim-[0, 0, FLOOR], weight=.94, live=.55, down=.02, smooth=1.2),
                    still=True, curl=.36, hips=.45, tidy=1.1)
    # The hands carry some of his weight. They do not move at all.
    for s in 'rl':
        for b in ('hand', 'fingers', 'tips'):
            j = B[f'{b}_{s}']
            a.r[:, j], a.p[:, j] = a.r[0, j], a.p[0, j]
    acting.judge('desk', a)
    a.p = a.p+[0, 0, FLOOR]
    # The eyes: what is left to turn once the head has done its part. Sixty times a second.
    s = np.arange(round(LENGTH*FACE)+1)/FACE
    skull = np.stack([np.interp(s, t, a.r[:, B['head']].reshape(n, 9)[:, i]) for i in range(9)], 1).reshape(-1, 3, 3)
    middle = np.stack([np.interp(s, t, (a.p[:, B['head']]+mul(a.r[:, B['head']], [0, -.085, .075]))[:, i]) for i in range(3)], 1)
    e = looks(s)[0][:, None]
    goal = EYE*(1-e)+QUEUE*e
    # Nobody stares at one point. He looks from one eye to the other and to the mouth.
    rng = np.random.default_rng(38)
    at, seen = 0., np.zeros((len(s), 3))
    while at < LENGTH:
        stay = rng.uniform(.5, 1.7)
        seen[s >= at] = rng.normal(size=3)*[.020, 0, .016]
        at += stay
    seen = np.stack([soft(x, 1.) for x in seen.T], 1)
    d = back(skull, goal+seen-middle)
    d /= np.linalg.norm(d, axis=1)[:, None]
    yaw, pitch = np.arctan2(d[:, 0], -d[:, 1]), np.arcsin(d[:, 2])
    # Nobody turns the eyes to the very corner. The head has to come along.
    yaw = .58*np.tanh(yaw/.58)
    print('eyes turn', np.degrees([yaw.min(), yaw.max(), pitch.min(), pitch.max()]).round(1))
    # Blinks: one covers the quick look to the side, one follows the answer.
    blink = np.zeros(len(s))
    for at in (1.1, 4.35, ASKED-.20, ASKED+1.10, ASKED+4.2, ASKED+7.6):
        x = s-at
        blink = np.maximum(blink, ease(0, .085, x)*(1-ease(.115, .30, x)))
    knit = .30*ease(4.6, 6.2, s)*(1-ease(ASKED+2.2, ASKED+4., s))+.22*ease(ASKED+1., ASKED+1.5, s)*(1-ease(ASKED+3.6, ASKED+5., s))
    brow = .16*ease(2.8, 3.2, s)*(1-ease(3.9, 4.8, s))+.14*ease(ASKED+1.45, ASKED+1.75, s)*(1-ease(ASKED+2.2, ASKED+3., s))
    press = .25*ease(ASKED+.1, ASKED+.6, s)*(1-ease(ASKED+1.2, ASKED+1.5, s))+.18*ease(ASKED+3.9, ASKED+4.4, s)
    breath = .5+.5*np.sin(2*pi*.25*s)
    face = np.stack([yaw, pitch, blink, knit, brow, press, breath, looks(s)[1]], 1)
    # The way there from the pose he is modelled in, for the shirt to follow.
    u = np.linspace(0, 1, 49)
    start = np.tile(acting.yaw(pi)@np.eye(3), (27, 1, 1))
    turns = [acting.partway(np.broadcast_to(start[j], (49, 3, 3)), np.broadcast_to(a.r[0, j], (49, 3, 3)), ease(0, 1, u)) for j in range(27)]
    into = Frames('patrik', np.stack(turns, 1), np.zeros((49, 27, 3)), hair=np.zeros((49, 3)))
    into.p = into.chain(into.r, np.outer(1-ease(0, 1, u), [*PLACE, FLOOR+him.rest[0, 2]])+np.outer(ease(0, 1, u), a.p[0, 0]))
    np.savez(folder/'act.npz', into_r=into.r, into_p=into.p, r=a.r, p=a.p, rest=him.rest, face=face, asked=ASKED)
    for name in ('head', 'upper_r', 'fore_r', 'hand_r', 'fingers_r', 'tips_r', 'upper_l', 'fore_l', 'hand_l', 'fingers_l', 'pelvis', 'chest'):
        print(name.ljust(10), a.p[0, B[name]].round(3), a.p[round((ASKED+.8)*RATE), B[name]].round(3))


# His face lies on its side in this part of the skin sheet of the body.
SHEET = np.array([.700, .285, 1.000, .755])
WIDE, TALL = 768, 1200
SKIN = np.array([.560, .352, .258])
HAIR = np.array([.088, .057, .034])
CREASES = [  # centimetres from the joint of the head, sideways and up; depth and width
    ([(4.75, 5.75), (5.35, 6.25), (5.95, 6.95)], .55, 1.2), ([(4.85, 5.50), (5.50, 5.70), (6.20, 6.05)], .65, 1.2),
    ([(4.75, 5.20), (5.35, 5.00), (6.05, 4.95)], .55, 1.2), ([(1.55, 4.75), (2.20, 4.10), (3.10, 3.78), (4.00, 3.95), (4.60, 4.45)], .50, 1.8),
    ([(.66, 6.35), (.82, 6.95), (.74, 7.60)], .50, 1.4), ([(0, 8.95), (1.30, 9.08), (2.60, 8.90), (4.00, 8.55)], .42, 1.7),
    ([(0, 9.95), (1.40, 10.1), (2.90, 9.88), (4.30, 9.40)], .38, 1.8), ([(0, 10.95), (1.60, 11.05), (3.10, 10.8)], .26, 1.8),
    ([(1.95, .95), (2.45, .10), (2.85, -.85), (3.10, -1.75)], .55, 2.2)]


def raster(uv, t, values, wide, tall):
    """Values at the corners of triangles, laid out on a sheet. Zero where nothing lies."""
    out = np.zeros((tall, wide, values.shape[1]))
    on = np.zeros((tall, wide), bool)
    q = (uv-SHEET[:2])/(SHEET[2:]-SHEET[:2])*[wide, tall]-.5
    for a, b, c in t:
        x, y = q[[a, b, c]].T
        x0, x1 = max(0, int(np.floor(x.min()))), min(wide-1, int(np.ceil(x.max())))
        y0, y1 = max(0, int(np.floor(y.min()))), min(tall-1, int(np.ceil(y.max())))
        if x1 < x0 or y1 < y0:
            continue
        d = (x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
        if abs(d) < 1e-9 or x1-x0 > 90 or y1-y0 > 90:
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


def paint():
    """The skin of his head, 0.4 mm to a point: complexion, stubble, the scalp under the hair, lines.
    The fourth channel is the relief."""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
    made, hair = np.load(folder/'figure.npz'), np.load(folder/'hair.npz')
    joint = made['joints'][4]
    p, n, uv, t = made['head_p']-joint, made['head_n'], made['head_uv'], made['head_t']
    lay, on = raster(uv, t, np.column_stack([p, n, hair['beard'], hair['scalp']]), WIDE, TALL)
    x, normal, beard, scalp = lay[..., :3], lay[..., 3:6], lay[..., 6], lay[..., 7]
    photo = np.array(Image.open(root/'Sources/Kitchen/Stage/skin_albedo.jpg').convert('RGB'))/255.
    size = photo.shape[0]
    u = SHEET[0]+(np.arange(WIDE)+.5)/WIDE*(SHEET[2]-SHEET[0])
    v = SHEET[1]+(np.arange(TALL)+.5)/TALL*(SHEET[3]-SHEET[1])
    at = np.meshgrid(v*size-.5, u*size-.5, indexing='ij')
    tone = np.stack([map_coordinates(photo[..., i], at, order=1) for i in range(3)], -1)**2.2
    U, V = np.meshgrid(u, abs(v-.5176))
    spot = lambda a, b, c, d: np.exp(-((U-a)/c)**2-((V-b)/d)**2)
    # The sheet is of somebody colder and with painted lips. Even that out before he gets his own.
    broad = np.stack([gaussian_filter(tone[..., i], 14) for i in range(3)], -1)
    grey = tone.mean(2, keepdims=True)/np.maximum(broad.mean(2, keepdims=True), 1e-3)
    lips = 1-ease(.86, 1.16, np.hypot((U-.911)/.0150, V/.0222))
    skin = SKIN*(tone*.45+.50)
    even = SKIN*.90*grey**.8
    lids = spot(.838, .0345, .015, .024)
    skin = skin+(even-skin)*np.clip(lips+.55*lids, 0, 1)[..., None]
    red = spot(.862, .052, .022, .030)*.8+spot(.868, 0, .015, .016)+.9*spot(.845, .146, .03, .03)+.35*spot(.838, .036, .012, .026)
    skin = skin*(1+(red*(.8+.12*fractal((TALL, WIDE), 14, 3)))[..., None]*[.03, -.165, -.17])
    skin = skin*(1+.030*fractal((TALL, WIDE), 22, 5)[..., None]*[.6, 1., 1.1])
    freckle = np.clip(fractal((TALL, WIDE), 2.6, 8, 2)-1.75, 0, 1.2)*(spot(.86, .04, .05, .07))
    skin = skin*(1-.16*freckle[..., None]*[.7, 1., 1.15])
    mouth = SKIN*[.72, .50, .53]*(grey**1.3)
    skin = skin+(mouth-skin)*(.80*lips)[..., None]
    # Each hair of the shadow of the beard is finer than a point here. Together they are a grain.
    grain = fractal((TALL, WIDE), 1.0, 11, 2)
    stubble = np.clip(beard*(.50+.17*grain), 0, .80)
    skin = skin+(HAIR*.75+SKIN*.10-skin)*(stubble*.72)[..., None]
    roots = np.clip(scalp*(.86+.10*grain), 0, .94)
    skin = skin+(HAIR*.62-skin)*roots[..., None]
    deep = np.zeros((TALL, WIDE))
    cm = x*100/1.0676
    for number, (points, depth, wide) in enumerate(CREASES):
        for s in (1, -1):
            q = np.array(points, float)
            q = q+.10*np.sin(np.arange(q.size).reshape(q.shape)*2.1+number*1.7+s*2)*(q[:, :1] > .2)
            l = np.linspace(0, len(q)-1, 40)
            line = np.stack([np.interp(l, range(len(q)), q[:, i]) for i in (0, 1)], 1)
            box = on & (x[..., 1] < -.03) & (x[..., 2] > -.03)
            d = np.full((TALL, WIDE), 9.)
            far = ((cm[box][:, None, [0, 2]]*[s, 1]-line[None])**2).sum(2)
            d[box] = np.sqrt(far.min(1))
            e = np.zeros((TALL, WIDE))
            e[box] = np.sin(np.pi*np.clip(.08+.84*far.argmin(1)/39 if points[0][0] > .05 else .5+.5*far.argmin(1)/39, 0, 1))**.6
            w = d/(wide*.1)
            deep += depth*e*(np.exp(-w*w)-.35*np.exp(-((w-1.9)/.9)**2))
    pores = fractal((TALL, WIDE), 1.4, 17, 2)*(1-scalp)
    relief = np.clip(.62-.42*deep-.030*pores*(1+.8*red)-.05*lips*np.maximum(0, fractal((TALL, WIDE), 2., 23, 2)), 0, 1)
    skin = skin*(1-np.clip(deep, 0, 1)[..., None]*[.16, .26, .28])
    # Carry the colour past the seams.
    near = distance_transform_edt(~on, return_distances=False, return_indices=True)
    rgb = skin[tuple(near)]
    relief = relief[tuple(near)]
    code = lambda c: np.where(c < .0031308, 12.92*c, 1.055*np.clip(c, 0, 1)**(1/2.4)-.055)
    Image.fromarray((np.dstack([code(rgb), relief])*255+.5).astype('u1'), 'RGBA').save(folder/'skin.png', optimize=True)
    # Arms and hands: a colour at every point of the mesh.
    uv, a = made['arms_uv'], made['arms_p']
    c = np.stack([map_coordinates(photo[..., i], [uv[:, 1]*size-.5, uv[:, 0]*size-.5], order=1) for i in range(3)], -1)**2.2
    c = SKIN*[.98, .96, .95]*(c*.8+.18)
    tips = made['arms_fingers'][:, [2, 5, 8, 11, 14]].sum(1)
    knuckles = np.zeros(len(a))
    for s in 'rl':
        for k in made['knuckles_'+s].reshape(-1, 3):
            knuckles = np.maximum(knuckles, np.exp(-(((a-k)**2).sum(1))/.011**2))
    c = c*(1+np.maximum(.55*tips, knuckles)[:, None]*[.02, -.17, -.16])
    # The sheet of the head ends at the neck. From there on it is coloured point by point as well.
    uv = made['head_uv']
    neck = np.stack([map_coordinates(photo[..., i], [uv[:, 1]*size-.5, uv[:, 0]*size-.5], order=1) for i in range(3)], -1)**2.2
    np.savez(folder/'tint.npz', arms=c, head=SKIN*(neck*.45+.50))
    print('skin', (folder/'skin.png').stat().st_size, 'bytes')


def lips():
    """The mouth of the recorded line. The dry take is gone, so the sounds are found in the clip that
    the game plays. Its room is short enough for that."""
    import subprocess
    sys.path[:0] = [str(root/'Tools/Audio'), str(root/'work/alignment')]
    from articulation import TAKES, curves
    from pocketsphinx import Decoder
    line = json.loads((stage/'Lines.json').read_text())['desk']

    def sound(rate):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', stage/'desk.m4a', '-ac', '1', '-ar', str(rate),
                              '-f', 'f32le', '-'], check=True, capture_output=True).stdout
        return np.frombuffer(raw, '<f4').astype(float)
    ear = Decoder(loglevel='ERROR')
    ear.set_align_text(line['text'].lower().replace('’', "'").strip('.'))
    low = (np.clip(sound(16000), -1, 1)*24000).astype('<i2').tobytes()
    for i in range(2):
        if i:
            ear.set_alignment()
        ear.start_utt()
        ear.process_raw(low, False, True)
        ear.end_utt()
    marks = []
    for word in ear.get_alignment():
        for p in word:
            name = {'CH': 'JH', 'SH': 'JH', 'ZH': 'JH', 'OY': 'OW', 'SIL': '-'}.get(p.name, p.name)
            if p.duration:
                marks.append(f'{p.start}{name}')
    full = sound(24000)
    # The last word ends where its sound does, not with the room.
    level = np.sqrt(np.convolve(full**2, np.ones(720)/720, 'same'))
    end = np.flatnonzero(level > .07*level.max())[-1]/24000
    begin = np.flatnonzero(level > .07*level.max())[0]/24000
    marks[0] = f'{int(begin*100)}'+marks[0].lstrip('0123456789')
    marks = [m for m in marks if int(m.rstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ-"))/100 < end-.02]+[f'{int(end*100)}-']
    TAKES['desk'] = ' '.join(marks)
    print(TAKES['desk'], 'of', line['seconds'])
    rows = np.array(curves('desk', full))
    np.save(folder/'lips.npy', rows)
    print(rows.shape, rows.max(0))


# ---------------------------------------------------------------- what the game reads

CAMERA = np.array([8.47, -2.611, 1.922])
TONES = np.array([[.080, .054, .034], [.068, .047, .031], [.115, .070, .041]])  # hair, brows, beard
KINDS = dict(skin=0, arm=1, cloth=2, tipped=3, button=4, plate=5, steel=6, eye=7, tooth=8, tongue=9, lash=10)
MORPHS = ('jaw', 'purse', 'wide', 'press', 'lower', 'blink', 'slit', 'brow', 'knit', 'left', 'down')
REACH = .06       # metres in the largest number of a morph
SPAN = .25        # and of a point of a hair, from the joint of the head
GLANCE = 8.8


def sphere(n):
    i = np.arange(n)+.5
    z = 1-2*i/n
    a = np.pi*(1+5**.5)*i
    r = np.sqrt(1-z*z)
    return np.stack([r*np.cos(a), r*np.sin(a), z], 1)


def heading(shape):
    """Directions of the points of the probe. Its middle looks along +y, its top up."""
    h, w = shape
    a = (np.arange(w)+.5)/w*2*np.pi-np.pi
    e = np.pi/2-(np.arange(h)+.5)/h*np.pi
    return np.stack(np.broadcast_arrays(np.sin(a)*np.cos(e)[:, None], np.cos(a)*np.cos(e)[:, None], np.sin(e)[:, None]), -1)


def surroundings(levels=(.07, .22, .38, .60)):
    """The hall as a mirror, a varnish, a skin and a cloth see it, and in the last row as chalk does."""
    seen = np.load(folder/'probe.npy').astype(float)
    # What lies between two points of a coarse sheet belongs to both.
    small = seen.reshape(128, 2, 256, 2, 3).mean((1, 3))
    d = heading(small.shape[:2]).reshape(-1, 3)
    solid = np.repeat(np.cos(np.pi/2-(np.arange(128)+.5)/128*np.pi), 256)
    light = small.reshape(-1, 3)*solid[:, None]
    to = heading((48, 96)).reshape(-1, 3)
    out = []
    for rough in levels:
        a2 = rough**4
        rows = []
        for q in np.array_split(to, 48):
            c = q@d.T
            half = (1+c)/2
            w = np.maximum(c, 0)*a2/(half*(a2-1)+1)**2*solid
            rows.append((w@small.reshape(-1, 3))/w.sum(1)[:, None])
        out.append(np.concatenate(rows).reshape(48, 96, 3))
    c = np.maximum(to@d.T, 0)
    out.append(((c@light)/(c@solid)[:, None]).reshape(48, 96, 3))
    return np.concatenate(out), seen


def shared(c):
    """Three colours in 32 bits with one exponent, as Metal's rgb9e5Float."""
    c = np.clip(c, 0, 65408)
    m = c.max(1)
    e = np.maximum(-16, np.floor(np.log2(np.maximum(m, 1e-9))))+16
    d = 2.**(e-24)
    e = np.where(np.floor(m/d+.5) == 512, e+1, e)
    d = 2.**(e-24)
    q = np.clip(np.floor(c/d[:, None]+.5), 0, 511).astype('u4')
    return q[:, 0] | q[:, 1] << 9 | q[:, 2] << 18 | e.astype('u4') << 27


def lines(t):
    e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
    return e[e[:, 0] != e[:, 1]]


def scattered(c, p, t, amount=(3.2, 1.2, .55), sharp=0):
    """Light spreads under skin before it leaves again, red the farthest. Millimetres. Where the points lie
    closer than `sharp` there is a shadow to keep."""
    group = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel()
    n = group.max()+1
    q = np.zeros((n, 3))
    q[group] = p
    x = np.zeros((n, 3))
    x[group] = c
    e = lines(group[t])
    d2 = ((q[e[:, 0]]-q[e[:, 1]])**2).sum(1)*1e6
    total = np.zeros(n)
    w = np.exp(-d2/18.)
    np.add.at(total, e.ravel(), np.repeat(w, 2))
    mean = np.zeros(n)
    np.add.at(mean, e.ravel(), np.repeat(w*d2, 2))
    step = mean/np.maximum(total, 1e-9)
    for i, mm in enumerate(amount):
        rounds = 12
        k = np.clip(mm*mm/rounds/np.maximum(step, .2), 0, .75)
        if sharp:
            k = k*np.clip((np.sqrt(step)*.001/sharp)**2, .06, 1)
        for _ in range(rounds):
            y = np.zeros(n)
            np.add.at(y, e[:, 0], w*x[e[:, 1], i])
            np.add.at(y, e[:, 1], w*x[e[:, 0], i])
            x[:, i] += k*(y/np.maximum(total, 1e-9)-x[:, i])
    return x[group]


class Turned:
    def __init__(self, act, seconds):
        i = round(seconds*30)
        r0, p0 = act['r'][0], act['p'][0]
        self.r = act['r'][i]@np.swapaxes(r0, 1, 2)
        self.t = act['p'][i]-np.einsum('jab,jb->ja', self.r, p0)

    def __call__(self, p, w):
        return sum(w[:, j:j+1]*(p@self.r[j].T+self.t[j]) for j in range(27))

    def head(self, p):
        return p@self.r[4].T+self.t[4]


def sight(p):
    """Where a point falls in a picture straight at the head, in millimetres there, and how far away."""
    y = np.array([8.505, -4.93, 1.98])-CAMERA
    far = np.linalg.norm(y)
    y /= far
    x = np.cross(y, [0, 0, 1])
    x /= np.linalg.norm(x)
    d = p-CAMERA
    w = d@y
    return np.stack([d@x, d@np.cross(x, y)], 1)/w[:, None]*far*1000, w


def cover(p, t, size=340):
    """How far away the head is, millimetre by millimetre."""
    q, w = sight(p)
    q = q+size/2
    out = np.full((size, size), 99.)
    for a, b, c in t:
        x, y = q[[a, b, c]].T
        x0, x1, y0, y1 = int(np.ceil(x.min())), int(x.max()), int(np.ceil(y.min())), int(y.max())
        if x1 < x0 or y1 < y0 or x0 < 0 or y0 < 0 or x1 >= size or y1 >= size:
            continue
        d = (x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
        if abs(d) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1))
        u = ((X-x[0])*(y[2]-y[0])-(x[2]-x[0])*(Y-y[0]))/d
        v = ((x[1]-x[0])*(Y-y[0])-(X-x[0])*(y[1]-y[0]))/d
        on = (u > -.01) & (v > -.01) & (u+v < 1.01)
        z = w[a]+u*(w[b]-w[a])+v*(w[c]-w[a])
        cell = out[y0:y1+1, x0:x1+1]
        cell[on] = np.minimum(cell[on], z[on])
    return out


def shine(points, tangent, tone, turn, thick, origin, cell, seen, count=192):
    """The light each point of a hair sends to the camera: reflected at its surface, through it, and once
    round inside it, after Marschner and Karis, from everything around and through the hair before it."""
    d = heading(seen.shape[:2]).reshape(-1, 3)
    solid = np.repeat(np.cos(np.pi/2-(np.arange(256)+.5)/256*np.pi), 512)*(2*np.pi/512)*(np.pi/256)
    to = sphere(count)
    from scipy.spatial import cKDTree
    own = cKDTree(to).query(d)[1]
    light = np.stack([np.bincount(own, seen.reshape(-1, 3)[:, i]*solid, count) for i in range(3)], 1)
    world = turn.head(points)
    v = CAMERA-world
    v /= np.linalg.norm(v, axis=1)[:, None]
    n = tangent@turn.r[4].T
    sv = np.clip((n*v).sum(1), -1, 1)
    vp = v-sv[:, None]*n
    lv = np.linalg.norm(vp, axis=1)+1e-4
    away = unit(vp)
    out = np.zeros((len(points), 3))
    gauss = lambda b, x: np.exp(-.5*(x/b)**2)/(2.5066*b)
    fresnel = lambda c: .0465+.9535*(1-np.clip(c, 0, 1))**5
    shift, rough = .035, .30
    from scipy.ndimage import map_coordinates
    for w, l in zip(to, light):
        local = turn.r[4].T@w
        depth = np.zeros(len(points))
        # Close by in small steps, farther away in long ones.
        at, last = .0030, .0015
        while at < .17:
            where = ((points+local*at-origin)/cell).T
            depth += map_coordinates(thick, where, order=0, mode='constant')*(at*1.22-last)
            last, at = at*1.22, at*1.35 if at > .02 else at+.003
        through = np.exp(-depth)
        soft_ = np.exp(-.38*depth)
        sl = np.clip(n@w, -1, 1)
        cl = np.sqrt(np.maximum(1-sl*sl, 1e-6))
        half = .5*abs(np.arcsin(sv)-np.arcsin(sl))
        cd = np.cos(half)
        lp = w-sl[:, None]*n
        cosphi = (lp*vp).sum(1)/(np.linalg.norm(lp, axis=1)*lv+1e-4)
        chalf = np.sqrt(np.clip(.5+.5*cosphi, 0, 1))
        vl = v@w
        bend = 1.19/cd+.36*cd
        m = gauss(rough**2*1.414*np.maximum(chalf, .2), sl+sv-2*np.sin(-2*shift)*(np.cos(-2*shift)*chalf*np.sqrt(1-sv*sv)+np.sin(-2*shift)*sv))
        s = (m*.25*chalf*fresnel(np.sqrt(np.clip(.5+.5*vl, 0, 1)))*2)[:, None]*through[:, None]
        a = 1/bend
        h = chalf*(1+a*(.6-.8*cosphi))
        f = fresnel(cd*np.sqrt(np.clip(1-h*h, 0, 1)))
        tint = tone**(.5*np.sqrt(np.clip(1-(h*a)**2, 0, 1))/cd)[:, None]
        s = s+(gauss(rough**2/2, sl+sv-shift)*(1-f)**2*np.exp(-3.65*cosphi-3.98)*.6)[:, None]*tint*soft_[:, None]
        f = fresnel(cd*.5)
        s = s+(gauss(rough**2*2, sl+sv-4*shift)*(1-f)**2*f*np.exp(17*cosphi-16.78))[:, None]*tone**(.8/cd)[:, None]*through[:, None]
        # Light that has met many hairs has their colour.
        wrap = np.clip(((away@w)+1)/4, 0, 1)
        s = s+(tone**.80*((wrap*.67+(1-abs(sl))*.33)/np.pi)[:, None])*tone**(np.minimum(depth, 6)*.10)[:, None]*soft_[:, None]
        out += s*l
    return out


def badge(wide, tall):
    """The plate as it was printed at the hall: a wave, the name, the place."""
    from PIL import Image, ImageDraw, ImageFont
    k = 3
    image = Image.new('RGB', (wide*k, tall*k), (240, 241, 238))
    draw = ImageDraw.Draw(image)
    navy, teal = (22, 38, 74), (16, 116, 132)
    band = round(tall*k*.20)
    draw.rectangle([0, tall*k-band, wide*k, tall*k], fill=teal)
    x = np.arange(0, wide*k+8, 4)
    for lift, colour in ((0, teal), (-.050, (120, 180, 190))):
        y = tall*k*(.80+lift)+np.sin(x/(wide*k)*2*np.pi*5+lift*40)*tall*k*.022
        points = [(float(a), float(b)) for a, b in zip(x, y)]
        draw.line(points, fill=colour, width=round(tall*k*.026))
    draw.rectangle([0, round(tall*k*.822), wide*k, tall*k], fill=teal)

    def word(text, face, high, middle, colour, room):
        size = 400
        font = ImageFont.truetype(face, size)
        box = font.getbbox('H')
        size = round(size*high*tall*k/(box[3]-box[1]))
        font = ImageFont.truetype(face, size)
        a = font.getbbox(text)
        while a[2]-a[0] > room*wide*k:
            size -= 1
            font = ImageFont.truetype(face, size)
            a = font.getbbox(text)
        cap = font.getbbox('H')
        draw.text((wide*k/2-(a[0]+a[2])/2, tall*k*middle-(cap[1]+cap[3])/2), text, font=font, fill=colour)
    bold = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    word('PATRIK', bold, .31, .255, navy, .84)
    word('Lövvik simhall', bold, .165, .585, (18, 92, 108), .90)
    return image.resize((wide, tall), Image.LANCZOS)


def pack():
    from PIL import Image
    made, b, c, act, light = (np.load(folder/(n+'.npz')) for n in ('figure', 'bound', 'cloth', 'act', 'light'))
    hair, tint = np.load(folder/'hair.npz'), np.load(folder/'tint.npz')
    moments = [Turned(act, x) for x in (0, GLANCE)]
    r0, p0 = act['r'][0, 4], act['p'][0, 4]
    colour = lambda c_: np.sqrt(np.clip(c_, 0, 1))
    sheet, seen = surroundings()

    def chalk(n):
        from scipy.ndimage import map_coordinates
        u = (np.arctan2(n[:, 0], n[:, 1])/(2*np.pi)+.5)*96-.5
        v = np.arccos(np.clip(n[:, 2], -1, 1))/np.pi*48-.5
        return np.stack([map_coordinates(sheet[-48:, :, i], [v, u], order=1, mode='grid-wrap') for i in range(3)], 1)
    parts, morphs, drawn = [], [], []
    head = np.zeros((1, 27))
    head[0, 4] = 1

    def smooth_normals(p, t):
        group = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel()
        f = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
        n = np.zeros((group.max()+1, 3))
        for i in range(3):
            np.add.at(n, group[t[:, i]], f)
        return unit(n[group])

    def add(kind, p, n, w, uv, t, tone, a, b_, c_=None, morph=None, extra=None, keep=None):
        w = np.broadcast_to(w, (len(p), 27))
        # What never turns towards the player is left at home.
        away = np.ones(len(t), bool)
        for m in moments:
            q = m(p, w)
            f = unit(np.cross(q[t[:, 1]]-q[t[:, 0]], q[t[:, 2]]-q[t[:, 0]]))
            away &= (f*unit(CAMERA-q[t].mean(1))).sum(1) < -.34
        t = t[~away | (keep[t].any(1) if keep is not None else False)]
        used, t = np.unique(t, return_inverse=True)
        t = t.reshape(-1, 3)
        order = np.argsort(-w[used], axis=1)[:, :4]
        four = np.take_along_axis(w[used], order, 1)
        four = np.round(four/four.sum(1)[:, None]*255).astype(int)
        four[:, 0] += 255-four.sum(1)
        v = np.zeros(len(used), VERTEX)
        v['p'] = p[used]
        q = np.round(np.clip(n[used], -1, 1)*511).astype(int) & 1023
        v['n'] = q[:, 0] | q[:, 1] << 10 | q[:, 2] << 20
        v['w'], v['j'] = four, order
        v['uv'] = np.round(np.clip(uv[used], 0, 1)*65535)
        v['c'][:, :3] = np.round(colour(np.broadcast_to(tone, (len(p), 3))[used])*255)
        v['c'][:, 3] = KINDS[kind]
        v['a'], v['b'] = shared(a[used]), shared(b_[used])
        v['l'] = shared((a if c_ is None else c_)[used])
        v['m'] = 65535
        if morph is not None:
            moved = np.abs(morph[used]).max((1, 2)) > 2e-5
            v['m'][moved] = np.arange(moved.sum())+sum(map(len, morphs))
            morphs.append(np.round(np.clip(morph[used][moved]/REACH, -1, 1)*32767).astype('<i2'))
        if extra is not None:
            v['x'] = np.round(np.clip(extra[used], 0, 1)*65535)
        start = sum(map(len, parts))
        parts.append(v)
        drawn.append((kind, t+start))
        print(kind.ljust(7), len(v), 'points', len(t), 'triangles')
        back = np.full(len(p), -1)
        back[used] = np.arange(len(used))
        return back

    # The head. Its texture is the part of the sheet that paint() made.
    p, t = b['head_p'], made['head_t']
    la, lb, lc = (scattered(light[k+'_head'], p, t) for k in 'abc')
    tell = np.stack([b['head_'+m] for m in MORPHS], 1)
    uv = (made['head_uv']-SHEET[:2])/(SHEET[2:]-SHEET[:2])*.5+.25
    # Which part of the face needs the third light: near the eyes for the lids, below for the mouth.
    z = (p-p0)@r0
    lid = (z[:, 2] > .022).astype(float)
    where = add('skin', p, smooth_normals(p, t), b['head_w'], uv, t, tint['head'], la, lb, lc, tell, lid)
    head_index = where
    p, t = b['arms_p'], made['arms_t']
    # The upper arms are inside the sleeves.
    hidden = np.min([np.linalg.norm(p-act['p'][0, j], axis=1) for j in (9, 20)], 0)
    add('arm', p, smooth_normals(p, t), b['arms_w'], made['arms_uv'], t, tint['arms'],
        scattered(light['a_arms'], p, t), scattered(light['b_arms'], p, t))
    for i, name in enumerate(c['names']):
        p, t = c[f'p{i}'], c[f't{i}']
        tone = dict(button=(.60, .59, .55), plate=(.8, .8, .8), steel=(.42, .42, .41)).get(str(name), (.030, .049, .104))
        la, lb = light[f'a_cloth{i}'], light[f'b_cloth{i}']
        if name in ('cloth', 'tipped'):
            # What the hall as a whole gives such a surface is known without noise. The rest is smoothed.
            whole = chalk(c[f'n{i}'])
            la, lb = (scattered(x/whole, p, t, (5, 5, 5), .003)*whole for x in (la, lb))
        hem = c[f'uv{i}'][:, 0] if name in ('cloth', 'tipped') else None
        add(str(name), p, c[f'n{i}'], c[f'w{i}'], c[f'uv{i}'] if hem is None else np.zeros((len(p), 2)), t, tone, la, lb,
            extra=None if hem is None else hem/.05, keep=None if hem is None else hem < .045)
    front = made['Eyes_m'] != 2
    centres = []
    for s in (-1, 1):
        q = made['Eyes_p'][np.unique(made['Eyes_t'][made['Eyes_m'] == 0])]-made['joints'][4]
        q = q[q[:, 0]*s > 0]
        centres.append((np.linalg.lstsq(np.column_stack([2*q, np.ones(len(q))]), (q*q).sum(1), rcond=None)[0][:3]))
    side = (((b['Eyes_p']-p0)@r0)[:, 0] > 0).astype(float)
    n = unit((b['Eyes_p']-p0)@r0-np.array(centres)[side.astype(int)])@r0.T
    add('eye', b['Eyes_p'], n, head, made['Eyes_uv'], made['Eyes_t'][front], (.6, .56, .52), *(light[k+'_Eyes'] for k in 'abc'), extra=side)
    t = made['Teeth_t']
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    g = np.unique(np.round(b['Teeth_p'], 5), axis=0, return_inverse=True)[1].ravel()
    e = lines(g[t])
    group = connected_components(coo_matrix((np.ones(len(e)), e.T), (g.max()+1,)*2), directed=False)[1][g]
    level = np.array([b['Teeth_p'][group == k][:, 2].mean() for k in range(group.max()+1)])
    lower = (level < (level.min()+level.max())/2)[group]
    follow = tell[np.argmin(((b['head_p']-b['Teeth_p'][b['Teeth_p'][:, 2].argmin()])**2).sum(1))]
    follow = follow*np.array([1, 0, 0, 0, .3]+[0]*6)[:, None]
    n = unit(b['Teeth_p']-(b['Teeth_p'].mean(0)+[0, -.02, 0]))
    for name, points, low in (('Teeth', b['Teeth_p'], lower), ('Tongue', b['Tongue_p'], np.ones(len(b['Tongue_p']), bool))):
        t = made[name+'_t']
        add('tooth' if name == 'Teeth' else 'tongue', points, smooth_normals(points, t), head, made[name+'_uv'], t,
            (.60, .55, .46) if name == 'Teeth' else (.38, .15, .13), *(light[k+'_'+name] for k in 'abc'), morph=follow[None]*low[:, None, None])
    near = lambda q: np.array([((b['head_p']-x)**2).sum(1).argmin() for x in q])
    of = near(b['Eyelashes_p'])
    lash = np.zeros((len(of), 11, 3))
    for m in ('blink', 'left', 'down'):
        lash[:, MORPHS.index(m)] = b['Eyelashes_'+m]
    add('lash', b['Eyelashes_p'], made['Eyelashes_n']@r0.T, head, made['Eyelashes_uv'], made['Eyelashes_t'], (.030, .020, .014),
        *(light[k+'_head'][of] for k in 'abc'), morph=lash,
        extra=(np.linalg.norm(b['Eyelashes_blink'], axis=1) > .001).astype(float), keep=np.ones(len(of), bool))

    # The hair that can be seen in either pose.
    points, start, kind = hair['points'], hair['start'], hair['kind']
    ends = np.zeros(len(points), bool)
    ends[start[1:]-1] = True
    begins = np.zeros(len(points), bool)
    begins[start[:-1]] = True
    frame0 = points@r0.T+p0
    seen_ = np.zeros(len(points), bool)
    for m in moments:
        q, far = sight(m.head(frame0))
        depth = cover(m(b['head_p'], b['head_w']), made['head_t'])
        i = np.clip((q+170).round().astype(int), 0, 339)
        seen_ |= far < depth[i[:, 1], i[:, 0]]+.012
    strand = np.cumsum(begins)-1
    keep = np.bincount(strand, seen_, len(start)-1) > 0
    use = keep[strand]
    print('hair   ', use.sum(), 'points of', len(use), 'in', keep.sum(), 'strands')
    points_, begins, ends = frame0, begins, ends
    after = np.where(ends, np.arange(len(points)), np.arange(len(points))+1)
    before = np.where(begins, np.arange(len(points)), np.arange(len(points))-1)
    tangent = unit(points_[after]-points_[before])
    # How much hair, and how much head, lies where.
    cell = .004
    origin = points_.min(0)-.02
    size = np.ceil((points_.max(0)+.02-origin)/cell).astype(int)+1
    thick = np.zeros(size)
    on = ~ends
    long = np.linalg.norm(points_[after]-points_, axis=1)
    for s in (.17, .5, .83):
        i = ((points_*(1-s)+points_[after]*s-origin)/cell).round().astype(int)[on]
        np.add.at(thick, tuple(i.T), (hair['width']*long/3)[on]*1.5/cell**3)
    f = b['head_p'][made['head_t']]
    n = unit(np.cross(f[:, 1]-f[:, 0], f[:, 2]-f[:, 0]))
    # Only the outside. The inside of the mouth would throw its shadow through the lips.
    outer = light['a_head'].mean(1)[made['head_t']].min(1) > .06
    f, n = f[outer], n[outer]
    for u, v in ((.33, .33), (.7, .15), (.15, .7), (.15, .15), (.5, .5), (0, .5), (.5, 0)):
        x = f[:, 0]*(1-u-v)+f[:, 1]*u+f[:, 2]*v
        for deep in (.006, .010):
            i = ((x-n*deep-origin)/cell).round().astype(int)
            i = i[((i >= 0) & (i < size)).all(1)]
            thick[tuple(i.T)] = 900
    rng = np.random.default_rng(12)
    each = rng.lognormal(0, .30, len(start)-1)[strand]
    warm = rng.normal(0, .06, len(start)-1)[strand]
    tone = np.clip(TONES[kind]*each[:, None]*np.stack([1+warm, np.ones(len(warm)), 1-warm], 1), .004, .6)
    glow = [shine(points_[use], tangent[use], tone[use], m, thick, origin, cell, seen) for m in moments]
    print('hair light', [g.mean(0).round(3).tolist() for g in glow])
    h = np.zeros(use.sum(), STRAND)
    h['p'] = np.round(np.clip((frame0-p0)[use]/SPAN, -1, 1)*32767)
    root_ = head_index[hair['root'][use]]
    missing = root_ < 0
    root_[missing] = 65535
    index = np.concatenate(parts)['m']
    own = np.full(len(root_), 65535)
    own[~missing] = index[root_[~missing]]
    own[kind[use] == 0] = 65535
    h['m'] = own
    h['a'], h['b'] = shared(glow[0]), shared(glow[1])
    h['w'] = np.round(np.clip(hair['width'][use]*np.array([2.3, 1.6, 1.35])[kind[use]]/.001, 0, 1)*255)
    h['f'] = kind[use]+4*begins[use]+8*ends[use]
    h['s'] = np.round(hair['seed'][use]*255)

    # The act: how each joint turns and moves from the first frame.
    r = act['r']@np.swapaxes(act['r'][:1], 2, 3)
    move = act['p']-np.einsum('tjab,jb->tja', r, act['p'][0])
    from scipy.spatial.transform import Rotation
    q = Rotation.from_matrix(r.reshape(-1, 3, 3)).as_quat().reshape(*r.shape[:2], 4)
    for i in range(1, len(q)):
        q[i] *= np.sign((q[i]*q[i-1]).sum(1))[:, None]
    v, m = np.concatenate(parts), np.concatenate(morphs)
    # The opaque ones first, lashes last.
    names = [k for k, _ in drawn]
    solid = np.concatenate([t for k, t in drawn if k != 'lash'])
    lashes = np.concatenate([t for k, t in drawn if k == 'lash'])
    blocks = dict(vertices=v, morphs=m, triangles=np.concatenate([solid, lashes]).astype('<u4'), strands=h,
                  turns=np.concatenate([q, move], 2).astype('<f4'), face=act['face'].astype('<f4'),
                  lips=np.load(folder/'lips.npy').astype('<f4'), light=shared(sheet.reshape(-1, 3)).astype('<u4'))
    about, at, data = {}, 0, []
    for k, x in blocks.items():
        raw = x.tobytes()
        about[k] = [at, len(raw)]
        raw += bytes(-len(raw) % 16)
        data.append(raw)
        at += len(raw)
    plate = [i for i, k in enumerate(names) if k == 'plate'][0]
    first = sum(map(len, parts[:plate]))
    about.update(solid=int(solid.size), lashes=int(lashes.size), frames=len(q), asked=float(act['asked']), glance=GLANCE,
                 head=p0.tolist(), eyes=[(x@r0.T+p0).tolist() for x in centres], gaze=(r0@[0, -1., 0]).tolist(),
                 up=(r0@[0, 0, 1.]).tolist(), badge=[first, len(parts[plate])], sheet=[96, 48, 5])
    # Skin on the left, its relief on the right, the badge below.
    skin = np.array(Image.open(folder/'skin.png'))
    atlas = np.zeros((1536, 1536, 3), 'u1')+128
    atlas[:TALL, :WIDE] = skin[..., :3]
    atlas[:TALL, WIDE:] = skin[..., 3:]
    atlas[TALL:, :WIDE] = np.array(badge(WIDE, 336))
    out = root/'Sources/Kitchen/Stage/Pool'
    Image.fromarray(atlas).save(out/'Attendant.jpg', quality=93, subsampling=0)
    (out/'Attendant.bin').write_bytes(b''.join(data))
    (out/'Attendant.json').write_text(json.dumps(about)+'\n')
    print({k: x[1]//1000 for k, x in about.items() if k in blocks}, 'kB;', at//1000, 'kB and', (out/'Attendant.jpg').stat().st_size//1000, 'kB of texture')


VERTEX = np.dtype([('p', '<f4', 3), ('n', '<u4'), ('w', 'u1', 4), ('j', 'u1', 4), ('uv', '<u2', 2), ('c', 'u1', 4),
                   ('a', '<u4'), ('b', '<u4'), ('l', '<u4'), ('m', '<u2'), ('x', '<u2')])
STRAND = np.dtype([('p', '<i2', 3), ('m', '<u2'), ('a', '<u4'), ('b', '<u4'), ('w', 'u1'), ('f', 'u1'), ('s', 'u1'), ('o', 'u1')])
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


if __name__ == '__main__':
    for step in sys.argv[1:]:
        globals()[step]()
