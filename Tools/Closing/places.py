"""Where things and people stand in the last scene in the kiosk, how the ground lies, and the two paths.

Everything is in metres in the world, unless it says yard: the axes of the kiosk, as in README.md. The
trailer and the freezer roll along paths that are worked out here, since hands and feet follow them.

    /usr/bin/python3 Tools/Closing/places.py          # how near the freezer comes to everything
"""
from functools import cache
from pathlib import Path
import json, math, sys
import numpy as np
sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
root = here.parents[1]
if str(here.parent/'Cast') not in sys.path:
    sys.path.insert(0, str(here.parent/'Cast'))
from acting import Bed, RATE, clock, curve, ease, gate, soft, unit, yaw, nod, tip, mul, back
OUT = root/'Sources/Kitchen/Stage/Closing'
pi = math.pi
O, AX, AY = np.array([-9.2, -4.5]), np.array([.20791, -.97815]), np.array([.97815, .20791])
ZERO, FLOOR = .62, .82                  # the yard and the floor of the kiosk


def W(x, y, z=None):
    """From the yard to the world. With a height above the yard as well, if there is one."""
    p = O+np.multiply.outer(np.asarray(x, float), AX)+np.multiply.outer(np.asarray(y, float), AY)
    return p if z is None else np.concatenate([p, np.broadcast_to(np.asarray(z, float)+ZERO, p.shape[:-1])[..., None]], -1)


def Y(p):
    """From the world to the yard."""
    d = np.asarray(p, float)[..., :2]-O
    return np.stack([d@AX, d@AY], -1)


def facing(x, y):
    """The heading of a direction in the yard: +x is south, +y out through the hatch."""
    d = x*AX+y*AY
    return math.atan2(d[0], -d[1])


def everybody():
    """The packaged cast is what the game draws, so its joints are the ones that count."""
    import acting
    for who, member in json.loads((acting.folder/'Cast.json').read_text())['people'].items():
        if who != 'elin':
            joints = dict(acting.rigs().get(who, acting.rigs()['elin'])['joints'])
            joints.update(zip(acting.BONES, member['rest']))
            acting.rigs()[who] = dict(joints=joints)
    acting.Actor.cache.clear()


# ---------------------------------------------------------------- the ground

SILL, FOOT, THICK = 2.25, 3.35, .032    # the boards of the ramp, yard x, and how thick they are
RAMP = (-2.30, -1.46)
STEP = (2.20, 2.82, -2.405, -1.355, .15)    # the slab before the door


@cache
def low_end():
    return float(Bed.height(*W(FOOT, -1.88)))+THICK


def boards(a):
    """How high the boards of the ramp are, by yard x."""
    return np.interp(a, [SILL, FOOT], [FLOOR+.004, low_end()])


def ground(x, y, f=None):
    """What a sole meets: grass and gravel, the slab, the boards of the ramp, the floor of the kiosk."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    q = Y(np.stack(np.broadcast_arrays(x, y), -1))
    a, b = q[..., 0], q[..., 1]
    z = Bed.height(x, y)
    z = np.where((a > STEP[0]) & (a < STEP[1]) & (b > STEP[2]) & (b < STEP[3]), np.maximum(z, ZERO+STEP[4]), z)
    z = np.where((a >= SILL) & (a < FOOT+.03) & (b > RAMP[0]) & (b < RAMP[1]), np.maximum(z, boards(a)), z)
    return np.where((a < SILL) & (a > -2.2) & (b < .1) & (b > -3.42), FLOOR, z)


# ---------------------------------------------------------------- things that roll

def smoothly(t, *keys, sigma=5.):
    """Through some values at some times without stopping at them, and at rest before and after."""
    k, v = np.array([x[0] for x in keys], float), np.array([x[1] for x in keys], float)
    from scipy.interpolate import PchipInterpolator
    pad = np.arange(-30, 31)/RATE
    fine = np.r_[t[0]+pad[:30], t, t[-1]+pad[31:]]
    y = PchipInterpolator(k, v)(np.clip(fine, k[0], k[-1]))
    return soft(y, sigma)[30:-30]


class Thing:
    """A thing on its way: where its origin is in every picture, and how it is turned. `rows` are those of Moves.json."""
    def __init__(self, rows):
        self.rows = np.asarray(rows, float)
        self.at = self.rows[:, :3]
        self.r = yaw(self.rows[:, 3])@nod(self.rows[:, 4])@tip(self.rows[:, 5])

    def __len__(self):
        return len(self.rows)

    def on(self, p, f=None):
        """Places in its own frame, in the world: one for all pictures, or one for each."""
        r, at = (self.r, self.at) if f is None else (self.r[f], self.at[f])
        return at+mul(r, np.asarray(p, float))

    def along(self, v, f=None):
        return mul(self.r if f is None else self.r[f], np.asarray(v, float))

    def held(self, f, n):
        """As if it stood still where it is in picture f, for n pictures."""
        return Thing(np.tile(self.rows[f], (n, 1)))

    def cut(self, n):
        """The first n pictures, and it stays where it is if there are more."""
        return Thing(self.rows[np.minimum(np.arange(n), len(self)-1)])

    def heading(self):
        """The heading of somebody who faces its +y."""
        return np.unwrap(self.rows[:, 3])+pi


# Its axle at the end, and the way of the drawbar then, as in README.md.
END, LAST_TURN = W(5.00, -1.95), math.atan2(-.80, .60)
ROLLS, BENDS = 2.15, math.radians(24)   # how far the two roll it, and how far it turns on the way
STARTS, STANDS = 2.25, 7.40


@cache
def trailer():
    """Rolled in tail first by hand. The axle always moves along the bed, or a wheel would slide sideways."""
    n = 400
    u = np.linspace(0, 1, n)
    bend = np.sin(pi*u)**2
    turned = np.r_[0, np.cumsum(.5*(bend[1:]+bend[:-1]))]
    a = LAST_TURN+BENDS*(1-turned/turned[-1])
    d = np.stack([np.cos(a), np.sin(a)], 1)
    step = -.5*(d[1:]+d[:-1])*ROLLS/(n-1)
    p = np.r_[[[0, 0]], np.cumsum(step, 0)]
    p = p-p[-1]+END
    t = clock(10)
    # Off with a heave, on, slower as the ramp comes near, and the last bit by the hand.
    s = smoothly(t, (STARTS, 0), (STARTS+.7, .10), (4.0, .56), (5.3, .80), (6.4, .955), (STANDS, 1), sigma=4)
    xy = np.stack([np.interp(s, u, p[:, i]) for i in (0, 1)], 1)
    a = np.interp(s, u, a)
    way_, side = np.stack([np.cos(a), np.sin(a)], 1), np.stack([np.sin(a), -np.cos(a)], 1)
    G = lambda q: Bed.height(q[:, 0], q[:, 1])
    left, right = G(xy-.8*side), G(xy+.8*side)
    # Whoever holds the drawbar keeps the bed as the ground lies.
    pitch = np.arctan2(G(xy+1.2*way_)-G(xy-1.2*way_), 2.4)
    rows = np.c_[xy, .5*(left+right), a-pi/2, pitch, -np.arctan2(right-left, 1.6)]
    rows[:, 2:] = soft(rows[:, 2:], 3)
    return Thing(rows)


LONG, DEEP, TALL = 1.25, .62, 1.02      # the freezer on its trolley
CASTOR = (.24, .50)


@cache
def freezer():
    """Out from the wall, round, and through the door over the threshold and down the boards."""
    t = clock(26)
    x = smoothly(t, (4.0, 1.72), (5.6, 1.45), (7.4, 1.13), (9.0, 1.00), (10.8, .985), (12.6, 1.03), (14.2, 1.19), (16.0, 1.52), (17.2, 1.67), (18.4, 1.80), (20.2, 2.17), (21.6, 2.45), (23.2, 2.73), (25.0, 2.85))
    y = smoothly(t, (4.0, -.78), (5.6, -.90), (7.4, -1.15), (9.0, -1.40), (10.8, -1.66), (12.6, -1.82), (14.2, -1.88), (25.0, -1.885))
    a = smoothly(t, (4.0, 0), (5.6, 5), (7.4, 23), (9.0, 45), (10.8, 69), (12.6, 85.5), (14.0, 90), (25, 90), sigma=6)*pi/180
    xy = W(x, y)
    turn = a+math.atan2(AX[1], AX[0])
    r = yaw(turn)
    corner = lambda i, j: (lambda q: ground(q[:, 0], q[:, 1]))(np.c_[xy, 0*x]+mul(r, np.array([i*CASTOR[0], j*CASTOR[1], 0])))
    c = {(i, j): soft(corner(i, j), 1.2) for i in (-1, 1) for j in (-1, 1)}
    front, rear = .5*(c[-1, -1]+c[1, -1]), .5*(c[-1, 1]+c[1, 1])
    roll = -np.arctan2(.5*(c[1, 1]+c[1, -1]-c[-1, 1]-c[-1, -1]), 2*CASTOR[0])
    return Thing(np.c_[xy, .5*(front+rear), turn, np.arctan2(rear-front, 2*CASTOR[1]), roll])


# ---------------------------------------------------------------- what is in the way, yard: x0, x1, y0, y1, z0, z1 above the yard

ROOM = {
    'south wall, east': (2.08, 2.17, -1.44, -.06, .2, 2.6), 'south wall, west': (2.08, 2.17, -3.36, -2.32, .2, 2.6),
    'front wall': (-2.1, 2.1, -.06, .0, .2, 1.02), 'back wall': (-2.1, 2.1, -3.42, -3.30, .2, 2.6), 'lake wall': (-2.17, -2.08, -3.4, 0., .2, 2.6),
    'counter': (-2.03, -1.38, -2.70, -.50, .2, 1.18), 'inner counter': (-2.03, 1.27, -.22, -.06, 1.14, 1.20), 'fridge': (.61, 1.35, -3.26, -2.74, .2, 2.23),
    'open door': (2.0, 2.07, -3.20, -2.32, .2, 2.12), 'bin': (-1.15, -.85, -.57, -.27, .2, .65), 'stack': (-.01, .45, -3.08, -2.76, .2, .64),
    'shelf over the freezer': (1.80, 2.08, -1.36, -.20, 1.60, 1.63), 'back shelves': (-1.80, .50, -3.30, -3.02, 1.60, 1.63)}
PLAYER = (1.41, 1.91, -3.06, -2.62)     # whoever holds the door open


def nearest(rows, box, size=(DEEP, LONG)):
    """How near a box that moves, seen from above, comes to one that stands in the yard: metres and the picture."""
    edge = lambda a, b: a+(b-a)*np.linspace(0, 1, 40)[:, None]
    x0, x1, y0, y1 = box[:4]
    c = [np.array(p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    q = W(*np.concatenate([edge(c[i], c[(i+1) % 4]) for i in range(4)]).T)
    d = q[None]-rows[:, None, :2]
    a = rows[:, 3][:, None]
    u = np.stack([d[..., 0]*np.cos(a)+d[..., 1]*np.sin(a), -d[..., 0]*np.sin(a)+d[..., 1]*np.cos(a)], -1)
    e = np.abs(u)-np.array(size)/2
    g = np.where((e > 0).any(-1), np.linalg.norm(np.maximum(e, 0), axis=-1), e.max(-1)).min(1)
    return float(g.min()), int(g.argmin())


def write():
    OUT.mkdir(parents=True, exist_ok=True)
    data = {k: dict(rate=RATE, frames=[[round(float(v), 5) for v in row] for row in np.c_[a.rows[:, :3], np.unwrap(a.rows[:, 3]), a.rows[:, 4:]]]) for k, a in (('trailer', trailer()), ('freezer', freezer()))}
    (OUT/'Moves.json').write_text(json.dumps(data))


if __name__ == '__main__':
    f = freezer().rows
    for name, box in {**ROOM, 'player': PLAYER, 'Maj': (-.80, -.30, -.85, -.40)}.items():
        if box[4:] and box[4] > TALL:
            continue
        moving = f[4*RATE+20:]
        g, k = nearest(moving, box)
        print('%-20s nearest %.3f m at %.1f s' % (name, g, (k+4*RATE+20)/RATE))
    tr = trailer()
    for k in (0, 60, 120, 180, 240, 300):
        q = tr.on([0, 2.55, 0])[k]
        print('trailer %.1f s' % (k/RATE), tr.rows[k].round(3), 'drawbar %.0f' % np.degrees(tr.rows[k, 3]+pi/2), 'handle', q.round(2), 'tail, yard', Y(tr.on([0, -1.25, 0])[k]).round(2))
    corner = tr.on([-.675, -1.25, 0])[-1]
    q = freezer().rows[-1]
    print('freezer at the end to the corner of the trailer %.3f' % nearest(q[None], (*np.repeat(Y(corner), 2),))[0], 'pitch %.1f' % np.degrees(f[:, 4].max()), 'z', f[[0, -1], 2].round(3))
    v = np.linalg.norm(np.diff(f[:, :2], axis=0), axis=1)*RATE
    print('freezer m/s', v[::30].round(2), 'deg/s', (np.degrees(np.diff(np.unwrap(f[:, 3])))*RATE)[::30].round(0))
