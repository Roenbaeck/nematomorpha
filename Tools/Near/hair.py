"""Hair of the people of the lake, strand by strand, for the distance of a conversation.

Every hair grows from its root in small steps. The comb leads it near the skin and gravity farther
out, and it lies on the hairs that grow below it on the head. Then hairs gather into locks, locks
into strands, and what still touches skin in any pose of her acts is pushed out.

    blender -b --factory-startup -P Tools/Near/hair.py -- groom          # work/near/maj/hair.npz
    blender -b --factory-startup -P Tools/Near/hair.py -- check          # against the skin in all acts
    blender -b --factory-startup -P Tools/Near/hair.py -- look three side against pose=maj.turn@5 tag=name
"""
from pathlib import Path
import sys, time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
from look import VIEWS, hairs, made, mesh, show
import openvdb

NAME = 'maj'
# All lengths in metres from the joint of the head. Angles go round the head from the face, in radians.
STYLES = {'maj': dict(
    seed=66,
    # Where hair begins: the angle and the height.
    hairline=[(0, .1205), (.25, .1205), (.50, .1185), (.70, .1110), (.86, .0990), (1.00, .0850), (1.10, .0690), (1.18, .0520),
              (1.24, .0400), (1.34, .0410), (1.43, .0570), (1.52, .0670), (1.90, .0690), (2.02, .0450), (2.15, .0120), (2.45, -.0120), (3.15, -.0220)],
    # The parting: how far to her left it runs, and how far back it ends.
    parting=(.030, .040),
    # The front edge of the long hair on the side that hangs: height and angle. It leaves eye and brow free.
    edge=[(-.070, 1.02), (-.040, 1.08), (.000, 1.17), (.040, 1.20), (.065, 1.13), (.080, 1.02), (.092, .84), (.102, .60), (.112, .32), (.122, .0)],
    # Where the ends are, by the angle: at the cheek, behind the ear, at the neck.
    ends=[(0, -.044), (1.0, -.046), (1.6, -.043), (2.2, -.040), (3.15, -.040)],
    # How thick the hair lies: at once, and after a long way.
    thick=(.0012, .0135),
    crown=.0050,
    counts=dict(long=12000, short=1700, loose=480, seam=2200, fill=1500),
    # A strand that has come loose: where it grows (y, z), how many hairs, where it ends.
    wisp=(-.052, .096, 20, -.012),
    # Share of white hairs: at the front and the temples, on the rest of the outside, at the neck and beneath.
    white=(.66, .44, .22),
    # The brightness of a white hair and of a dark one, 0 to 1.
    tones=(.74, .21),
    # How quickly light is lost inside the hair.
    shade=.45)}
LOOK = STYLES[NAME]
rng = np.random.default_rng(LOOK['seed'])


class Field:
    """Distances to a skin on a grid, negative inside it."""
    def __init__(it, low, step, values):
        it.low, it.step, it.v = np.array(low), step, values

    def at(it, x, slope=False):
        u = np.clip((x-it.low)/it.step, 0, np.array(it.v.shape)-1.001)
        i = u.astype(int)
        f = u-i
        c = np.stack([it.v[i[..., 0]+a, i[..., 1]+b, i[..., 2]+d] for a in (0, 1) for b in (0, 1) for d in (0, 1)], -1)
        c = c.reshape(c.shape[:-1]+(2, 2, 2))
        fx, fy, fz = (f[..., j] for j in range(3))
        y = c[..., 0, :, :]*(1-fx)[..., None, None]+c[..., 1, :, :]*fx[..., None, None]
        z = y[..., 0, :]*(1-fy)[..., None]+y[..., 1, :]*fy[..., None]
        value = z[..., 0]*(1-fz)+z[..., 1]*fz
        if not slope:
            return value
        dx = c[..., 1, :, :]-c[..., 0, :, :]
        dx = dx[..., 0, :]*(1-fy)[..., None]+dx[..., 1, :]*fy[..., None]
        dy = y[..., 1, :]-y[..., 0, :]
        g = np.stack([dx[..., 0]*(1-fz)+dx[..., 1]*fz, dy[..., 0]*(1-fz)+dy[..., 1]*fz, z[..., 1]-z[..., 0]], -1)
        return value, unit(g)


def distances(p, t, low, high, step, out=.04, inside=.012):
    """The field of a closed mesh."""
    g = openvdb.FloatGrid.createLevelSetFromPolygons(p.astype('f'), triangles=t.astype('uint32'), transform=openvdb.createLinearTransform(step),
                                                     exBandWidth=out/step, inBandWidth=inside/step)
    first = np.floor(np.array(low)/step).astype(int)
    v = np.empty(np.ceil(np.array(high)/step).astype(int)-first+1, 'f')
    g.copyToArray(v, ijk=tuple(first.tolist()))
    return Field(first*step, step, v)


class Head:
    """Her head and what surrounds it, from its joint."""
    def __init__(it, person):
        it.person, c = person, person.joints['head']
        f = person.folder/'figure.npz'
        if f.exists():
            d = np.load(f)
            it.p, it.n, it.t = d['head_p']-c, d['head_n'], d['head_t']
            it.body, it.body_w, it.body_t = d['body_p'], d['body_w'], d['body_t']
            balls = [(d['Eyes_p'], d['Eyes_t'])]
        else:
            it.body, it.body_t = person.place(person.body), person.body.tris
            it.body_w = person.condense(person.body, it.body, person.joints)
            q, f = person.compact(np.column_stack([it.body, person.surface_normals(it.body, it.body_t)]),
                                  it.body_t[(it.body_w[it.body_t][:, :, 3:5].sum(2) > .5).all(1)])
            it.p, it.n, it.t = q[:, :3]-c, q[:, 3:], f
            balls = [(person.place(person.human['Eyes']), person.human['Eyes'].tris)]
        # Without the eyes there would be holes, and inside would be outside.
        it.whole = np.concatenate([it.body]+[b for b, _ in balls])
        it.whole_w = np.concatenate([it.body_w]+[np.tile(np.eye(27)[4], (len(b), 1)) for b, _ in balls])
        first = np.cumsum([len(it.body)]+[len(b) for b, _ in balls])
        it.whole_t = np.concatenate([it.body_t]+[f+i for (_, f), i in zip(balls, first)])
        it.skin = distances(it.whole-c, it.whole_t, (-.16, -.17, -.17), (.16, .16, .22), .002)
        it.surface = person.tree(it.p, it.t)
        # The ears, from the targets that move them.
        q = it.body-c
        it.ears = {}
        for s, side in ((-1, 'r-'), (1, 'l-')):
            move = np.linalg.norm(person.expression(side+'ear-trans-up', person.index, 'ears'), axis=1)
            own = q[(move > .9*move.max()) & (abs(q[:, 0]) > .066)]
            own = own[own[:, 1] > np.median(own[:, 1])-.022]
            it.ears[s] = own
        # The ear beneath the hanging side makes a soft rise in the hair instead of a step.
        e = it.ears[-1]
        low, high = e.min(0), e.max(0)
        middle = np.array([low[0]+.0195, (low[1]+high[1])/2+.005, (low[2]+high[2])/2+.004])
        size = np.array([.0205, .032, .050])
        g = np.stack(np.meshgrid(*[it.skin.low[i]+it.skin.step*np.arange(n) for i, n in enumerate(it.skin.v.shape)], indexing='ij'), -1)
        u = (g-middle)/size
        r = np.linalg.norm(u, axis=-1)
        ball = r*(r-1)/np.maximum(np.linalg.norm(u/size, axis=-1), 1e-6)
        h = np.clip(.5+.5*(it.skin.v-ball)/.016, 0, 1)
        it.soft = Field(it.skin.low, it.skin.step, (it.skin.v*(1-h)+ball*h-.016*h*(1-h)).astype('f'))
        it.around()

    def around(it):
        """The neck and the shoulders come nearer when she bends and turns her head. Seen from the head, this is
        how near they come in any of her acts. The mean pull of gravity comes from the same moments."""
        person, c = it.person, it.person.joints['head']
        pull, least = [], None
        it.poses = [(where, act, s) for where, act in ACTS[person.name] for s in moments(person, where, act, 8)]
        for where, act, s in it.poses:
            m = person.moment(act, s, where)
            pull.append(-m[4, 2, :3])
            q = seen(person, m, it.whole, it.whole_w)
            f = distances(q, it.whole_t, (-.16, -.17, -.17), (.16, .16, .03), .005, .03)
            least = f if least is None else Field(f.low, f.step, np.minimum(least.v, f.v))
        it.near = least
        it.down = unit(np.median(pull, axis=0))
        print('gravity from the head', it.down.round(3))

    def ground(it, x):
        a, m, _, _ = it.surface.find_nearest(Vector(x))
        return np.array(a), np.array(m)


def moments(person, where, act, count):
    index = json.loads((stage/where/'Acts.json').read_text())
    return [round(i)/index['rate'] for i in np.linspace(0, index['acts'][act]['count']-1, count, endpoint=False)]


def seen(person, m, p, w):
    """Points of the body on a pose, as they lie from the head at rest."""
    q = person.skinned(m, w, p)
    return (q-m[4, :3, 3])@m[4, :3, :3]-person.joints['head']


def around(q):
    """The angle from the face, 0 to pi, and the height."""
    return np.arctan2(abs(q[..., 0]), -(q[..., 1]+.015)), q[..., 2]


def growth(q):
    """How far inside the hairline a point is, in metres."""
    a, z = around(q)
    line = np.array(LOOK['hairline'])
    turn = np.linspace(0, 3.15, 316)
    slope = np.gradient(np.interp(turn, *line.T), .01)/.08
    return (z-np.interp(a, *line.T))/np.sqrt(1+np.interp(a, turn, slope)**2)


def scatter(p, t, n, density, count):
    """Points spread evenly over triangles, thinned by a density at each."""
    e = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    area = np.linalg.norm(e, axis=1)*density[t].mean(1)
    pick = np.searchsorted(np.cumsum(area)/area.sum(), rng.random(count*2))
    u, v = rng.random((2, count*2))
    u, v = np.where(u+v > 1, 1-u, u), np.where(u+v > 1, 1-v, v)
    b = np.stack([1-u-v, u, v], 1)
    x = (p[t[pick]]*b[..., None]).sum(1)
    # Keep the ones that are farthest apart: a coarse form of blue noise.
    order = KDTree(len(x))
    for i, a in enumerate(x):
        order.insert(Vector(a), i)
    order.balance()
    near = np.array([order.find_n(Vector(a), 2)[1][2] for a in x])
    keep = np.argsort(-near*np.sqrt(density[t[pick]].mean(1)))[:count]
    keep = keep[rng.permutation(len(keep))]
    return x[keep], unit((n[t[pick]]*b[..., None]).sum(1))[keep]


def parted(head):
    """The parting: points on the scalp from the hairline to the crown. No comb draws it quite straight."""
    x, back = LOOK['parting']
    y = np.linspace(-.100, back, 60)
    wave = np.interp(y, np.linspace(-.1, back, 13), rng.normal(size=13)*.0008)
    side = x-.006*smooth(-.02, back, y)+wave
    out = []
    for a, b in zip(side, y):
        hit = head.surface.ray_cast(Vector((a, b, .3)), Vector((0, 0, -1)), .5)[0]
        out.append(np.array(hit) if hit else np.array([a, b, 0]))
    out = np.array(out)
    return out[growth(out) > -.001]


STEP, STEPS = .005, 64


def grow(head, x, m, part, own):
    """All hairs at once, from their roots. `own` holds what differs from hair to hair. Gives the paths
    (hairs, STEPS+1, 3) and the number of points that each has."""
    count = len(x)
    p, s = x-m*.0008, np.zeros(count)
    left = own['left']
    path, last = [p.copy()], np.full(count, STEPS)
    going = np.ones(count, bool)
    ear = head.ears[1]
    top, rear = ear[:, 2].max(), ear[:, 1].max()
    passed = np.zeros(count, bool)
    d = None
    edge = np.array(LOOK['edge'])
    line_ = np.array([v for v in LOOK['hairline'] if .4 < v[0] < 1.25])
    thin, thick = LOOK['thick']
    for i in range(STEPS):
        sd, n = head.soft.at(p, True)
        # The comb goes away from the parting, round the crown, and along the sides downwards.
        r = p[:, None]-part[None]
        near = np.argmin((r*r).sum(2), 1)
        away = p-part[near]
        flat = lambda v: v-n*(v*n).sum(1, keepdims=True)
        away = unit(flat(away))
        first = np.where(left, 1, -1)[:, None]*np.array([1., 0, 0])
        away = np.where((s < .004)[:, None] & (np.linalg.norm(p-part[near], axis=1) < .006)[:, None] & (near < len(part)-2)[:, None], unit(flat(first)), away)
        fall = flat(np.tile(head.down, (count, 1)))
        steep = smooth(.45, .95, np.linalg.norm(fall, axis=1))[:, None]
        comb = away*(1-.72*steep)+unit(fall)*(.12+.88*steep)
        # The fringe leaves the parting forwards and dips over the forehead before it goes to the side.
        comb += (own['fringe']*smooth(-.045, -.005, p[:, 0]))[:, None]*np.array([-.35, -.62, 0])
        # What is tucked goes back over the ear, each hair through its own place, and down behind it.
        gate = np.column_stack([np.full(count, .075), rear-.013+own['gate']*.034, top+.0010+own['gate']*.015])
        to = gate-p
        far = np.linalg.norm(to[:, 1:], axis=1)
        passed |= (far < .010) | (p[:, 1] > gate[:, 1])
        on = own['tuck']*~passed*(.35+.65*smooth(.110, .055, far))
        comb = comb*(1-on)[:, None]+unit(flat(to))*on[:, None]*1.2
        comb = unit(flat(comb))
        # Each lock has its own direction and bends a little.
        a = own['swing']*smooth(-.01, .05, s)+own['bend']*np.sin(s*own['wave']+own['phase'])*smooth(.01, .07, s)
        a = a*(1-.7*own['tuck']*~passed)
        comb = comb*np.cos(a)[:, None]+np.cross(n, comb)*np.sin(a)[:, None]
        # It lies on what grows beneath it, so it rises with the length of its way.
        crowned = LOOK['crown']*own['crown']*(1-np.exp(-(s/.040)**1.5))*smooth(.075, .135, p[:, 2])
        high = (thin+thick*(1-np.exp(-s/.085)))*own['high']+crowned+own['lift']*smooth(0, .06, s)
        held = own['tuck']*smooth(.05, .01, abs(p[:, 1]-rear))*smooth(top-.05, top, p[:, 2])*smooth(top+.05, top+.02, p[:, 2])
        # Towards its front edge the hair thins out and comes to lie on the cheek.
        at = np.arctan2(-p[:, 0], -(p[:, 1]+.015))
        limit = np.interp(p[:, 2], *edge.T)+own['edge']
        high = high*(1-.45*held)*np.where(left, 1, .30+.70*smooth(0, .42, at-limit))
        off = high-sd
        free = smooth(.002, .012, -off)[:, None]
        want = comb*(1-free)+head.down*free
        # Gravity presses hair to the top of the head and lets it hang from the sides.
        want += n*np.where(off > 0, np.minimum(off/(1.6*STEP), .9), np.maximum(off/(3*STEP), -.5)*np.maximum(n[:, 2], 0))[:, None]
        # Its front edge falls against the cheek, so that nobody sees in behind it.
        want -= n*(np.clip(-off/.008, 0, 1)*~left*smooth(.34, .05, at-limit)*smooth(.080, .050, p[:, 2])*.42)[:, None]
        # The face stays free on the side that hangs, and on the other hair keeps to the hairline.
        push = np.clip((limit-at)/.13, 0, 1.6)*~left*(at > -.6)
        want += push[:, None]*np.column_stack([-np.cos(at), np.sin(at), 0*at])*1.1
        at = np.arctan2(p[:, 0], -(p[:, 1]+.015))
        limit = np.interp(p[:, 2], line_[::-1, 1], line_[::-1, 0])+.02+own['edge']*.6
        push = np.clip((limit-at)/.10, 0, 1.6)*own['tuck']*~passed*smooth(.004, .02, s)
        want += push[:, None]*np.column_stack([np.cos(at), np.sin(at), 0*at])*1.2
        # Behind the ear that shows, hair stays behind it.
        line = np.interp(p[:, 2], [top-.075, top-.055, top-.01, top+.006], [rear-.022, rear-.010, rear-.002, rear-.016])+own['edge']*.03
        want[:, 1] += np.clip((line-p[:, 1])/.010, 0, 1.4)*left*passed*(p[:, 2] < top+.004)
        # The ends turn in.
        rest = p[:, 2]-own['cut']
        inward = np.column_stack([-p[:, 0], .012-p[:, 1], 0*rest])
        want += unit(inward)*(own['turn']*smooth(.062, .004, rest)*np.where(own['turn'] > 0, smooth(.005, .022, sd), 1))[:, None]
        want = unit(want)
        if d is None:
            d = unit(comb*np.cos(own['rise'])[:, None]+m*np.sin(own['rise'])[:, None])
        stiff = .50
        d = unit(d*stiff+want*(1-stiff))
        q = p+d*STEP
        q = clear(head, q, .0006+.25*np.minimum(high, .006)*smooth(.0, .03, s))
        # At the back the hair ends where her neck comes when she lifts her head. Pushed out it would stand up.
        bent = (q[:, 1] > .025) & (q[:, 2] < own['cut']+.013) & (head.near.at(q) < .0040)
        going &= (q[:, 2] > own['cut']) & (s < own['most']) & ~bent
        last = np.where(going, last, np.minimum(last, i))
        p = np.where(going[:, None], q, p)
        s = s+STEP*going
        path.append(p.copy())
    return np.stack(path, 1), last+1


def clear(head, q, gap, rounds=2):
    """Out of the skin at rest and out of the neck and shoulders in her acts."""
    shape, q = q.shape, q.reshape(-1, 3).copy()
    gap = np.broadcast_to(gap, shape[:-1]).ravel()
    for _ in range(rounds):
        sd, n = head.skin.at(q, True)
        q += n*np.maximum(gap-sd, 0)[:, None]
        low = q[:, 2] < .02
        if low.any():
            sd, n = head.near.at(q[low], True)
            q[low] += n*np.maximum(gap[low]+.0015-sd, 0)[:, None]
    return q.reshape(shape)


def clusters(feature, count, uneven):
    """Hairs whose ways lie side by side. Returns the leading hair of each group and the group of each hair."""
    lead = rng.choice(len(feature), count, replace=False)
    size = np.exp(rng.normal(0, uneven, count))
    best, group = np.full(len(feature), 1e9), np.zeros(len(feature), int)
    for i in range(0, count, 50):
        d = np.linalg.norm(feature[:, None]-feature[lead[i:i+50]][None], axis=2)/size[i:i+50]
        k = d.argmin(1)
        v = d[np.arange(len(d)), k]
        better = v < best
        best[better], group[better] = v[better], k[better]+i
    group[lead] = np.arange(count)
    return lead, group


def gather(path, lead, group, amount):
    """Draws hairs sideways towards the leading hair of their group. `amount` is per hair and point."""
    out = path.copy()
    for i in range(0, len(path), 800):
        a, g = path[i:i+800].astype('f'), path[lead[group[i:i+800]]].astype('f')
        d = ((a[:, :, None, ::1]-g[:, None])**2).sum(3)
        k = d.argmin(2)
        row = np.arange(len(a))[:, None]
        q = g[row, k]
        along = unit(g[row, np.minimum(k+1, STEPS)]-g[row, np.maximum(k-1, 0)])
        o = a-q
        o -= along*(o*along).sum(2, keepdims=True)
        far = np.linalg.norm(o, axis=2, keepdims=True)
        out[i:i+800] = a-o*amount[i:i+800, :, None]*np.minimum(1, .016/np.maximum(far, 1e-6))
    return out


def resampled(path, count, points):
    """A hair with fewer points, closer together where it bends."""
    q = path[:count]
    e = np.diff(q, axis=0)
    l = np.linalg.norm(e, axis=1)
    keep = np.r_[True, l > 1e-5]
    q, e, l = q[keep], e[keep[1:]], l[keep[1:]]
    if len(l) < 2:
        return None
    t = e/l[:, None]
    turn = np.r_[0, np.linalg.norm(np.diff(t, axis=0), axis=1), 0]
    load = np.r_[0, np.cumsum(l/l.sum()+.9*(turn[1:]+turn[:-1])/2/max(turn.sum(), .4))]
    u = np.interp(np.linspace(0, load[-1], points), load, np.arange(len(q)))
    return np.column_stack([np.interp(u, np.arange(len(q)), a) for a in q.T])


def noise(x, size):
    """Smooth values between about -1 and 1 over space."""
    v = np.zeros(len(x))
    for i in range(6):
        k = unit(rng.normal(size=3))*2*math.pi/size*rng.uniform(.6, 1.5)
        v += np.sin(x@k+rng.uniform(0, 6.3))
    return v/2.2


def groom():
    begun = time.time()
    person = tailor(NAME)
    head = Head(person)
    p, t, n = head.p, head.t, head.n
    part = parted(head)
    print('ready', round(time.time()-begun, 1))
    # No hairline is a clean curve.
    inner = growth(p)+.0016*noise(p, .016)
    scalp = smooth(-.0005, .006, inner)*(p[:, 2] > -.035)
    fringe = smooth(-.0030, .0005, inner)*smooth(.013, .004, inner)*(p[:, 2] > -.035)
    # The walls of the mouth and the throat are skin too, but not outside.
    outer = head.skin.at(p+n*.012) > .005
    scalp, fringe = scalp*outer, fringe*outer
    for s, e in head.ears.items():
        tree = KDTree(len(e))
        for i, v in enumerate(e):
            tree.insert(Vector(v), i)
        tree.balance()
        own = p[:, 0]*s > .05
        off = np.array([tree.find(Vector(v))[2] > .0045 for v in p[own]])
        scalp[own] *= off
        fringe[own] *= off
    # Many hairs where they form the outside, most at the parting, where nothing lies beneath them.
    # Low on the head fewer and wider ones do.
    gap = np.linalg.norm(p[:, None]-part[None], axis=2).min(1)
    dense = scalp*(.60+.55*smooth(.085, .125, p[:, 2])+1.2*np.exp(-(gap/.017)**2))
    e = head.ears[1]
    dense += scalp*2.6*(p[:, 0] > .03)*(p[:, 1] < np.median(e[:, 1])+.004)*smooth(e[:, 2].max()+.014, e[:, 2].max()+.004, p[:, 2])
    # The middle of the neck, where the hair from the crown goes to either side.
    dense += scalp*.55*(p[:, 1] > .02)*np.exp(-(p[:, 0]/.028)**2)*smooth(.11, .07, p[:, 2])
    x, m, kind = [], [], []
    for i, (name, d) in enumerate(dict(long=dense, short=fringe*(1+1.2*smooth(-.03, -.07, p[:, 1])), loose=scalp*smooth(.03, .09, p[:, 2])).items()):
        a, b = scatter(p, t, n, d, LOOK['counts'][name])
        x.append(a)
        m.append(b)
        kind.append(np.full(len(a), i))
    # The scalp at the parting is a fine line: shorter hairs stand close along both sides of it.
    k = LOOK['counts']['seam']
    u = rng.uniform(0, len(part)-1.001, k)
    q = part[u.astype(int)]*(1-u % 1)[:, None]+part[u.astype(int)+1]*(u % 1)[:, None]
    q[:, 0] += rng.choice([-1, 1], k)*(.0006+rng.exponential(.0050, k))
    q[:, 1] += abs(rng.normal(0, .010, k))*(u > len(part)-9)
    q = [head.ground(v) for v in q]
    x.append(np.array([v[0] for v in q]))
    m.append(np.array([v[1] for v in q]))
    kind.append(np.full(k, 3))
    # And low, wider ones cover it where only a few hairs from the parting have come together yet.
    a, b = scatter(p, t, n, scalp*smooth(.075, .125, p[:, 2])*(.25+np.exp(-(gap/.034)**2)+.5*np.exp(-(gap/.05)**2)*smooth(.02, .05, p[:, 1])), LOOK['counts']['fill'])
    x.append(a)
    m.append(b)
    kind.append(np.full(len(a), 4))
    x, m, kind = (np.concatenate(v) for v in (x, m, kind))
    gap = np.linalg.norm(x[:, None]-part[None], axis=2).min(1)
    ok = (gap > .0005) | (x[:, 1] > part[-1, 1])
    x, m, kind, gap = x[ok], m[ok], kind[ok], gap[ok]
    long, short, loose, seam, fill = (kind == i for i in range(5))
    count = len(x)
    a, z = around(x)
    r = part[np.linalg.norm(x[:, None]-part[None], axis=2).argmin(1)]
    behind = part[-1, 1]+.004
    left = np.where(x[:, 1] < behind, x[:, 0] > r[:, 0], x[:, 0] > part[-1, 0])
    ear = head.ears[1]
    rear, top = ear[:, 1].max(), ear[:, 2].max()
    own = dict(
        left=left,
        fringe=~left*smooth(-.050, -.082, x[:, 1])*smooth(.095, .118, z),
        tuck=left*smooth(rear+.012, rear-.004, x[:, 1]),
        gate=np.clip(smooth(top, .155, z)*.75+rng.normal(size=count)*.12+.10, 0, 1),
        crown=np.exp(-((x-[.005, .035, .155])**2).sum(1)/.055**2)+.55*~left*smooth(.02, -.06, x[:, 1]),
        edge=np.zeros(count), high=np.ones(count), lift=np.zeros(count), swing=np.zeros(count), bend=np.zeros(count),
        wave=np.full(count, 40.), phase=np.zeros(count), turn=np.full(count, .55), rise=np.full(count, .35), most=np.full(count, .33))
    ends = np.array(LOOK['ends'])
    own['cut'] = np.interp(a, *ends.T)
    # Once without differences, to learn which hairs lie side by side.
    path, last = grow(head, x, m, part, own)
    row = np.arange(count)
    at = lambda f: path[row, ((last-1)*f).astype(int)]
    # In front of the ear that shows, hair is short and hangs.
    burn = left & (x[:, 1] < np.median(ear[:, 1])) & (z < top+.002) & (kind != 1)
    feature = np.concatenate([.35*x, .8*at(.45), at(.75), .7*at(.98), .06*left[:, None]], 1)
    levels = [clusters(feature, k, u) for k, u in ((90, .35), (430, .35), (2100, .25))]
    print('ways', round(time.time()-begun, 1))

    def mixed(first, second, third, single):
        """A normal distribution, shared within a lock, its parts and its strands."""
        return sum(amount*rng.normal(size=len(lead))[group] for amount, (lead, group) in zip((first, second, third), levels))+single*rng.normal(size=count)

    a = around(at(1.))[0]
    own['swing'] = mixed(.10, .12, .05, .035)
    # Some parts of locks lie across the others, as when a hand has been through them.
    lead, group = levels[1]
    stray = (rng.random(len(lead)) < .14)*rng.choice([-1, 1], len(lead))*rng.uniform(.16, .34, len(lead))
    own['swing'] += stray[group]
    own['bend'] = np.abs(mixed(.09, .06, .02, .03))+.03
    own['wave'] = 2*math.pi/np.clip(.150+mixed(.022, .012, .004, .004), .08, .25)
    own['phase'] = mixed(1.2, .7, .2, .2)
    own['high'] = np.clip(1+mixed(.14, .20, .07, .10)+.25*(stray[group] != 0), .35, 1.7)
    own['turn'] = np.clip(.62+mixed(.16, .20, .10, .10), -.25, 1.3)
    own['edge'] = np.maximum(mixed(.05, .07, .03, .035), -.10)
    own['rise'] = rng.uniform(.10, .55, count)+.25*own['crown']
    uneven = (rng.random(count) < .16)*rng.uniform(0, 1, count)**1.5*.045
    own['cut'] = np.interp(a, *ends.T)+mixed(.0035, .0055, .003, .0015)+abs(rng.normal(size=count))*.003+uneven
    # What grows low is cut a little shorter, so that the outside covers it.
    own['cut'] += .015*smooth(.09, .01, z)
    # New growth at the hairline: short, fine, and not quite under control.
    k = short.sum()
    own['most'][short] = np.clip(rng.gamma(2.2, .0085, k), .006, .055)
    own['swing'][short] = rng.normal(0, .28, k)
    own['bend'][short] = rng.uniform(.1, .4, k)
    own['wave'][short] = 2*math.pi/rng.uniform(.03, .08, k)
    own['high'][short] = rng.uniform(.4, 1.5, k)
    own['lift'][short] = rng.uniform(-.001, .004, k)
    own['rise'][short] = rng.uniform(.05, .7, k)
    # In front of the ear it hangs instead of going back.
    own['tuck'][short] *= z[short] > top+.010
    own['most'][burn] = rng.uniform(.012, .034, burn.sum())
    own['tuck'][burn] = 0
    own['swing'][burn] = rng.normal(-.25, .15, burn.sum())
    own['most'][seam] = rng.uniform(.030, .085, seam.sum())
    own['high'][seam] *= rng.uniform(.5, 1, seam.sum())
    own['most'][fill] = rng.uniform(.045, .095, fill.sum())
    own['high'][fill] = rng.uniform(.15, .55, fill.sum())
    own['crown'][fill] *= .3
    own['rise'][fill] *= .5
    # One thin strand has come out from behind the ear and hangs in front of it.
    wisp = np.flatnonzero(long & left)
    wisp = wisp[np.argsort(np.linalg.norm(x[wisp][:, 1:]-LOOK['wisp'][:2], axis=1))[:LOOK['wisp'][2]]]
    own['tuck'][wisp] = 0
    own['swing'][wisp] = rng.normal(-.10, .05)+rng.normal(0, .03, len(wisp))
    own['high'][wisp] = 1.1
    own['turn'][wisp] = .9
    own['cut'][wisp] = LOOK['wisp'][3]+rng.normal(0, .008, len(wisp))
    # Loose ones stand off from the rest.
    k = loose.sum()
    own['high'][loose] = rng.uniform(1.0, 1.5, k)
    own['crown'][loose] *= .5
    own['edge'][loose] = abs(own['edge'][loose])
    own['lift'][loose] = rng.gamma(1.6, .0030, k)
    own['swing'][loose] += rng.normal(0, .16, k)
    own['bend'][loose] = rng.uniform(.04, .22, k)
    own['wave'][loose] = 2*math.pi/rng.uniform(.08, .20, k)
    own['turn'][loose] += rng.normal(0, .4, k)
    own['cut'][loose] += rng.normal(.004, .012, k)
    own['most'][loose] = np.where((rng.random(k) < .35) | (own['tuck'][loose] > .3), rng.uniform(.05, .14, k), .33)
    path, last = grow(head, x, m, part, own)
    # Locks, their parts and their strands. Near the roots hairs stand by themselves.
    u = np.minimum(np.arange(STEPS+1)[None]/np.maximum(last-1, 1)[:, None], 1)
    still = np.isin(row, wisp)
    alone = np.where(still, 0, 1)[:, None]*np.where(long & ~burn, 1-.8*(rng.random(count) < .06), np.where(short | burn, .3, np.where(seam, .5, np.where(fill, 0, .05))))[:, None]
    for (lead, group), (low, high), begin in zip(levels, ((.12, .46), (.35, .80), (.50, .90)), (.30, .20, .08)):
        k = rng.uniform(low, high, len(lead))[group][:, None]*smooth(begin*.4, begin+.45, u)
        # Some strands part again at the very end.
        k *= 1-rng.uniform(0, .6, len(lead))[group][:, None]*smooth(.80, 1.0, u)
        path = gather(path, lead, group, k*alone)
    middle = path[wisp].mean(0, keepdims=True)
    path[wisp] += (middle-path[wisp])*(.72*smooth(.05, .6, u[wisp])*(1-.35*smooth(.8, 1, u[wisp])))[..., None]
    # Nothing long lies on the ear that shows.
    e = head.ears[1]
    cell = lambda q: tuple(np.clip(((q[..., 1:]-e.min(0)[1:]+.012)/.004).astype(int), 0, 39).T)
    outside = np.full((40, 40), 1.)
    for v in e:
        a, b = cell(v)
        for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            outside[a+i, b+j] = max(v[0], outside[a+i, b+j] % 1)
    over = path[..., 0] > outside[cell(path)].T-.0008
    last = np.where(over.any(1) & ~short & ~burn, 0, last)
    print('off the ear', (last == 0).sum())
    print('locks', round(time.time()-begun, 1))
    path = clear(head, path, np.minimum(.0008+.03*u, .0022))
    for _ in range(2):
        path[:, 1:-1] = np.where((np.arange(1, STEPS)[None] < last[:, None]-1)[..., None], path[:, 1:-1]*.5+(path[:, :-2]+path[:, 2:])*.25, path[:, 1:-1])

    # White hairs among dark ones, more of them at the front, and streaks of either.
    front = np.maximum(smooth(1.30, .75, around(x)[0])*smooth(.060, .085, z), smooth(-.062, -.086, x[:, 1]))
    under = np.maximum(smooth(.095, .035, z), .8*smooth(1.9, 2.8, around(x)[0])*smooth(.13, .06, z))
    w0, w1, w2 = LOOK['white']
    share = (w1+(w0-w1)*front)*(1-under)+w2*under
    streak = mixed(.05, .19, .20, 0)+.13*noise(x, .05)
    white = rng.random(count) < np.clip(share+streak, .04, .97)
    bright, dark = LOOK['tones']
    tone = np.where(white, rng.normal(bright, .08, count), rng.normal(dark, .09, count))+.30*streak
    outside = smooth(.075, .115, z)
    width = (.00040*(1-outside)+.00026*outside)*(1-.15*np.exp(-(gap/.02)**2))*rng.uniform(.75, 1.25, count)
    width = np.where(short, rng.uniform(.00009, .00017, count), np.where(loose, rng.uniform(.00010, .00016, count), width))
    width = np.where(burn, rng.uniform(.00014, .00023, count), np.where(seam, rng.uniform(.00013, .00021, count), np.where(fill, rng.uniform(.00032, .00045, count), width)))
    tone[fill] = tone[fill]*.6+.05
    tone[burn] = tone[burn]*.75
    points = np.clip(np.round(5.5+last*STEP*30), 6, 13).astype(int)
    few = short | burn | seam | fill
    points[few] = np.clip(last[few]+1, 4, 7)
    points[loose] = np.clip(last[loose]*.42, 6, 19).astype(int)
    out = dict(points=[], start=[0], width=[], seed=[], tone=[], sway=[], lock=[])
    for i in rng.permutation(count):
        q = resampled(path[i], last[i], points[i]) if last[i] > 1 else None
        if q is None:
            continue
        s = np.linspace(0, 1, len(q))
        way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        out['points'].append(q)
        out['width'].append(width[i]*(1-.62*s**3))
        out['seed'].append(np.full(len(q), rng.random()))
        out['tone'].append(np.clip(tone[i]+.05*(1-s)**4-.05*s**2, .02, 1))
        out['sway'].append(smooth(.03, .24, way))
        out['lock'].append(np.full(len(q), levels[1][1][i] if long[i] else -1))
        out['start'].append(out['start'][-1]+len(q))
    out = {k: np.concatenate(v) if k != 'start' else np.array(v) for k, v in out.items()}
    q, start = out['points'], out['start']
    q = settled(head, q, start)
    out['points'] = q
    print('hairs', len(start)-1, 'points', len(q), round(time.time()-begun, 1))
    # Hair that lies on the head hardly swings. What hangs free does.
    sd, away = head.soft.at(q, True)
    out['sway'] *= .15+.85*smooth(.006, .024, sd)*smooth(.10, .02, q[:, 2])
    tree = KDTree(len(p))
    for i, v in enumerate(p):
        tree.insert(Vector(v), i)
    tree.balance()
    roots = np.array([tree.find(Vector(v))[1] for v in q[start[:-1]]])
    out['root'] = np.repeat(roots, np.diff(start))
    out['kind'] = np.zeros(len(q), int)
    # Which way gravity pulls, seen from the head, in the pose the hair is combed for.
    out['down'] = head.down
    # How much of the scalp hair covers, per point of the head, for whoever paints the skin.
    out['scalp'] = scalp
    out['out'], out['open'] = surrounded(head, q, start, out['width'], away)
    np.savez(person.folder/'hair.npz', **out)
    print('open', np.percentile(out['open'], [1, 10, 25, 50, 75, 90, 99]).round(2), 'done', round(time.time()-begun, 1))


def pieces_of(q, start):
    """The first point of every piece of hair, and which points are roots."""
    root = np.zeros(len(q), bool)
    root[start[:-1]] = True
    return np.setdiff1d(np.arange(len(q)-1), start[1:-1]-1), root


def settled(head, q, start):
    """Pieces between two points are straight. Where one cuts through skin, its ends are moved out."""
    a, root = pieces_of(q, start)
    q = q.copy()
    for _ in range(6):
        move, load = np.zeros_like(q), np.full(len(q), 1e-6)
        for f in (0, .2, .4, .6, .8, 1.):
            x = q[a]*(1-f)+q[a+1]*f
            for field, gap, on in ((head.skin, .0007, np.ones(len(x), bool)), (head.near, .0020, x[:, 2] < .02)):
                i = np.flatnonzero(on & ~(root[a] & (f < .5)))
                sd, n = field.at(x[i], True)
                i, n, lack = i[sd < gap], n[sd < gap], (gap-sd)[sd < gap]
                for end, k in ((a[i], 1-f), (a[i]+1, f)):
                    np.add.at(move, end, n*(lack*k)[:, None])
                    np.add.at(load, end, k*(lack > 0))
        move[root] = 0
        q += move/load[:, None]*1.15
    return q


def surrounded(head, q, start, width, away):
    """The way out of the mass of hair, and how much of the surroundings is seen from each point."""
    step = .004
    low = q.min(0)-.012
    size = np.ceil((q.max(0)+.012-low)/step).astype(int)+1
    # Area of hair in each cell, from points along every piece of hair.
    piece = np.setdiff1d(np.arange(len(q)-1), start[1:-1]-1)
    a, b = q[piece], q[piece+1]
    area = np.linalg.norm(b-a, axis=1)*(width[piece]+width[piece+1])/2
    grid = np.zeros(size)
    for f in (np.arange(6)+.5)/6:
        i = ((a+(b-a)*f-low)/step).astype(int)
        np.add.at(grid, tuple(i.T), area/6)
    grid /= step**3
    blur = grid.copy()
    for axis in range(3):
        blur = (np.roll(blur, 1, axis)+np.roll(blur, -1, axis)+2*blur)/4
    slope = np.stack(np.gradient(blur, step), -1)
    i = tuple(((q-low)/step).astype(int).T)
    local = -slope[i]/(np.linalg.norm(slope[i], axis=1, keepdims=True)+.15*np.percentile(np.linalg.norm(slope, axis=3), 95))
    # Below the ears the way out is level, away from the neck.
    level = unit((q-[0, .010, 0])*[1, 1, 0])
    k = smooth(.05, -.02, q[:, 2])[:, None]
    away = unit(unit(away*(1-k)+level*k)*.62+local*.60)
    turn = math.pi*(3-math.sqrt(5))*np.arange(56)
    h = 1-(np.arange(56)+.5)/28
    ways = np.column_stack([np.sqrt(1-h*h)*np.cos(turn), np.sqrt(1-h*h)*np.sin(turn), h])
    total, seen_ = np.zeros(len(q)), np.zeros(len(q))
    for w in ways:
        depth, wall, before = np.zeros(len(q)), np.ones(len(q)), .001
        for r in (.004, .008, .013, .019, .026, .035, .046, .060):
            v = q+w*r
            i = np.clip(((v-low)/step).astype(int), 0, size-1)
            depth += grid[tuple(i.T)]*(r-before)
            wall = np.minimum(wall, smooth(-.001, .002, head.skin.at(v)))
            before = r
        weight = np.maximum(.12+(away@w), 0)*(1+.35*w[2])
        total += weight
        seen_ += weight*np.exp(-LOOK['shade']*depth)*wall
    return away, np.clip(seen_/total*1.12, .04, 1)


def check():
    """Hair against skin and clothes, at rest and in every act: how many places on the hairs are inside, and how far."""
    person = tailor(NAME)
    head = Head(person)
    d = np.load(person.folder/'hair.npz')
    q, start = d['points'], d['start']
    print(len(start)-1, 'hairs', len(q), 'points', np.isfinite(q).all() and 'all finite' or 'BROKEN')
    a, root = pieces_of(q, start)
    f = np.linspace(0, 1, 7)[1:]
    x = np.concatenate([(q[a]*(1-k)+q[a+1]*k)[~(root[a] & (k < .6))] for k in f])

    def inside(tree, x, field=None):
        """Depth in metres. A grid tells which places are worth asking the exact skin about."""
        depth = np.zeros(len(x))
        for i in np.flatnonzero(field.at(x) < .0012) if field else range(len(x)):
            v = Vector(x[i])
            at, m, _, far = tree.find_nearest(v, .02)
            if at is not None and (v-at)@m < 0:
                depth[i] = far
        return depth
    tell = lambda e: '%d places, %d deeper than .5 mm, deepest %.1f mm' % ((e > 0).sum(), (e > .0005).sum(), e.max()*1000)
    e = inside(person.tree(head.whole-person.joints['head'], head.whole_t), x, head.skin)
    print('at rest, of', len(x), 'places:', tell(e), x[e.argmax()].round(3))
    low = x[x[:, 2] < .01]
    cloth = person.folder/'cloth.npz'
    if cloth.exists():
        c = np.load(cloth)
        parts = [i for i in range(len(c['names'])) if c[f'p{i}'][:, 2].max() > person.joints['neck'][2]-.10]
        cp, cw = (np.concatenate([c[f'{k}{i}'] for i in parts]) for k in 'pw')
        ct = np.concatenate([c[f't{i}']+k for i, k in zip(parts, np.cumsum([0]+[len(c[f'p{i}']) for i in parts]))])
    for where, act in ACTS[NAME]:
        skin, dress = [], []
        for s in moments(person, where, act, 12):
            m = person.moment(act, s, where)
            body = seen(person, m, head.whole, head.whole_w)
            field = distances(body, head.whole_t, (-.16, -.17, -.12), (.16, .16, .03), .004, .02)
            skin.append(inside(person.tree(body, head.whole_t), low, field))
            if cloth.exists():
                y = low[(field.at(low) < .016)]
                dress.append(inside(person.tree(seen(person, m, cp, cw), ct), y))
        skin = np.concatenate(skin)
        print(where, act, tell(skin), '| in cloth: '+tell(np.concatenate(dress)) if dress else '')


MORE = dict(left=((1.6, -.02, .06), (0, 0, .045), .32), left3=((1.05, -1.2, .10), (0, 0, .045), .32), top=((.05, -.35, 1.6), (0, 0, .08), .28),
            rear=((-1.0, 1.3, .15), (0, 0, .03), .34), low=((-.7, -1.4, -.35), (0, 0, .03), .32),
            ear=((1.4, -.75, .10), (.05, -.02, .05), .13), brow=((-.5, -1.4, .15), (-.02, -.06, .10), .13), cheek=((-1.4, -.6, .0), (-.05, -.02, .0), .13))


def look():
    """Quick pictures of all that is there: the views follow the step."""
    person = tailor(NAME)
    folder = person.folder/'hair'
    folder.mkdir(exist_ok=True)
    asked = steps[steps.index('look')+1:]
    said = dict(v.split('=') for v in asked if '=' in v)
    pieces = made(person)
    if 'red' in asked:
        # The scalp shows wherever hair does not cover it.
        for v in pieces:
            if v.get('name') == 'head':
                v['colour'] = np.tile([.9, .0, .0], (len(v['p']), 1))
    pose = np.tile(np.eye(4), (27, 1, 1))
    if 'pose' in said:
        act, s = said['pose'].split('@')
        pose = person.moment(act, float(s), next(where for where, a in ACTS[NAME] if a == act))
    views = [(v, *(MORE[v] if v in MORE else VIEWS[v])) for v in asked if v in MORE or v in VIEWS]
    if 'against' in asked:
        # She and the camera turn round, so that the lamps are behind her.
        pose = np.array(Matrix.Rotation(math.pi, 4, 'Z')) @ pose
        views = [(v, *(np.array(a)*[-1, -1, 1] for a in (eye, aim)), tall) for v, eye, aim, tall in views]
    size = (1100, 1344) if 'large' in asked else (600, 733)
    show(person, pieces, views, folder/said.get('tag', 'try'), pose=pose, size=size, samples=int(said.get('samples', 28)))


if __name__ == '__main__':
    for step in steps:
        if step in ('groom', 'check', 'look'):
            globals()[step]()
