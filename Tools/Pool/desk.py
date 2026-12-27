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
SKIN = np.array([.595, .405, .315])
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
    np.save(folder/'arms.npy', c)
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


if __name__ == '__main__':
    for step in sys.argv[1:]:
        globals()[step]()
