"""What somebody at the lake wears, cut from flat pieces and sewn as a tailor does.

Every garment starts as a pattern: flat pieces in metres. They are put round the body, sewn along their
seams and left to fall in the pose the person stands in, which is the mean of all acts, with the arms down.
The place on the flat piece is the texture place, so stripes follow each fold and nothing is stretched.

    blender -b --factory-startup -P Tools/Near/clothes.py -- dress    the shirt falls over the body
    blender -b --factory-startup -P Tools/Near/clothes.py -- trousers trousers and shoes
    blender -b --factory-startup -P Tools/Near/clothes.py -- apron    the apron falls over the shirt
    blender -b --factory-startup -P Tools/Near/clothes.py -- sew      hems, collar, buttons, pocket: cloth.npz
    blender -b --factory-startup -P Tools/Near/clothes.py -- check    what comes through, in every act
    blender -b --factory-startup -P Tools/Near/clothes.py -- look [act seconds view ...]

Add `coarse` to try something quickly.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from look import *
import json
import time

NAME = 'maj'
# The measures of the pattern in metres, as a tailor writes them down. All widths are of the finished garment.
CUT = {'maj': dict(
    shirt=dict(
        neck=.078, front=.088, nape=.020,           # half the width of the neck hole, its depth in front and behind
        tip=(.194, .054),                           # the end of the shoulder seam, out and down
        chest=.298, hem=.310, under=.222,           # a quarter of the girth at chest and hem, depth of the armhole
        across=(.166, .182),                        # half the width between the armholes, front and back
        length=(.640, .700, .610),                  # from the top of the shoulder to the hem: front, back, at the side
        yoke=.100, forward=.034, gather=.020,       # depth of the yoke, how far it comes forward, spare cloth under it
        opening=.182, lap=.016, gape=.070,          # where the first closed button sits, half the width of the placket, how far the neck stands open
        sleeve=.188, end=.166, long=.302, spare=.021,  # half the width of the sleeve at the top and where it is rolled, its length
        fall=(.047, .070, 2., .014, 2e-4),          # the collar: its width behind and at the points, how round it is cut, how far the points spread
        mass=.125, bend=.8e-5),
    apron_=dict(
        top=1.196, bib=.130, high=.180,             # height of the bib's edge over the floor, half its width, down to the ties
        waist=.465, hem=.580, long=.860,            # half the width at the ties and at the hem, from the bib to the hem
        pleats=(.115, .070, .66),                   # from here to the ties, one fold for so much cloth, drawn in to this part
        strap=.028, tie=.024,
        pocket=(0, .135, .245, .165, .028),         # its middle, half its width, its top below the bib, its depth, its round corners
        mass=.29, bend=5e-5),
    bust=(1.02, 1.30),                              # heights over the floor between which the bust is rounded
    ground=(.70, .715, .73), apron=(.014, .052, .030), trousers=(.026, .028, .036))}[NAME]
coarse = 'coarse' in steps
trials = root/'work/near'/NAME/'cloth'
trials.mkdir(parents=True, exist_ok=True)


def tree(p, t):
    return BVHTree.FromPolygons(p.tolist(), t.tolist(), all_triangles=True)


def surface_normals(p, t):
    face = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    return unit(np.column_stack([np.bincount(t.ravel(), np.repeat(face[:, i], 3), len(p)) for i in range(3)]))


# ---------------------------------------------------------------- pieces of a pattern

def bezier(a, b, c, d, n=60):
    s = np.linspace(0, 1, n)[:, None]
    a, b, c, d = (np.array(v, float) for v in (a, b, c, d))
    return a*(1-s)**3+3*b*s*(1-s)**2+3*c*s*s*(1-s)+d*s**3


def length(line):
    return np.linalg.norm(np.diff(line, axis=0), axis=1).sum()


def spaced(line, n):
    """n+1 points evenly along a line."""
    line = np.asarray(line, float)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    return np.column_stack([np.interp(np.linspace(0, far[-1], n+1), far, x) for x in line.T])


def split(line, *at):
    """Cut a line at parts of its length."""
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    marks = [0, *[far[-1]*a for a in at], far[-1]]
    point = lambda s: np.array([np.interp(s, far, x) for x in line.T])
    return [np.array([point(a), *line[(far > a+1e-9) & (far < b-1e-9)], point(b)]) for a, b in zip(marks, marks[1:])]


def crossing(line, value):
    """Where along a line, from 0 to 1, a value given at its points passes zero for the first time."""
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    i = np.flatnonzero(np.sign(value[:-1]) != np.sign(value[1:]))[0]
    return (far[i]+(far[i+1]-far[i])*value[i]/(value[i]-value[i+1]))/far[-1]


class Piece:
    """A flat piece. Its sides are (name, line, backwards) in order round it. Sides with one name are sewn
    together, both from the beginning of their lines. `st` turns places on the piece into texture places."""
    def __init__(it, name, sides, counts, step, st=lambda q: q, fixed=(), dense=None):
        it.name, it.st = name, st
        rim, spans = [], []
        for side, line, back in sides:
            n = counts.setdefault(side, max(1, round(length(np.asarray(line))/step)))
            q = spaced(line, n)
            spans.append((side, len(rim), n, back))
            rim += list((q[::-1] if back else q)[:-1])
        rim = np.array(rim)
        m = len(rim)
        low, high = rim.min(0), rim.max(0)
        # An even net of triangles inside, a little way from the rim.
        ys = np.arange(low[1], high[1]+step, step*.866)
        net = np.concatenate([np.column_stack([np.arange(low[0]-(i % 2)*step/2, high[0]+step, step), np.full(len(np.arange(low[0]-(i % 2)*step/2, high[0]+step, step)), y)])
                              for i, y in enumerate(ys)])
        a, b = rim, np.roll(rim, -1, 0)
        inside, far = np.zeros(len(net), bool), np.full(len(net), 9.)
        for p, q in zip(a, b):
            cross = (p[1] > net[:, 1]) != (q[1] > net[:, 1])
            with np.errstate(divide='ignore', invalid='ignore'):
                inside ^= cross & (net[:, 0] < (q[0]-p[0])*(net[:, 1]-p[1])/(q[1]-p[1])+p[0])
            d = q-p
            s = np.clip(((net-p)@d)/(d@d), 0, 1)
            far = np.minimum(far, np.linalg.norm(net-p-s[:, None]*d, axis=1))
        q = np.concatenate([rim, net[inside & (far > .62*step)]])
        from mathutils.geometry import delaunay_2d_cdt
        v, _, f, was, _, _ = delaunay_2d_cdt([Vector(x) for x in q], [(i, (i+1) % m) for i in range(m)], [], 1, 1e-7)
        it.q = np.array([x[:] for x in v])
        it.t = np.array(f)
        new = np.zeros(len(q), int)
        for i, old in enumerate(was):
            new[old] = i
        e1, e2 = it.q[it.t[:, 1]]-it.q[it.t[:, 0]], it.q[it.t[:, 2]]-it.q[it.t[:, 0]]
        area = e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]
        it.t = it.t[abs(area) > 1e-9]
        it.sides = []
        for side, first, n, back in spans:
            ids = new[(first+np.arange(n+1)) % m]
            it.sides.append((side, ids[::-1] if back else ids))


class Sewn:
    """Pieces joined along their seams. `p` has one point for all that are sewn together there."""
    def __init__(it, pieces, places):
        it.pieces = pieces
        first = np.cumsum([0]+[len(x.q) for x in pieces])
        it.first = first
        group = np.arange(first[-1])

        def top(i):
            while group[i] != i:
                group[i] = group[group[i]]
                i = group[i]
            return i
        seams = {}
        for x, o in zip(pieces, first):
            for side, ids in x.sides:
                seams.setdefault(side, []).append(ids+o)
        for ids in seams.values():
            for other in ids[1:]:
                for a, b in zip(ids[0], other):
                    group[top(b)] = top(a)
        whole = np.array([top(i) for i in range(len(group))])
        _, it.index = np.unique(whole, return_inverse=True)
        n = it.index.max()+1
        it.seams = {k: [it.index[i] for i in v] for k, v in seams.items()}
        it.flat = np.concatenate([x.q for x in pieces])
        it.corner = np.concatenate([x.t+o for x, o in zip(pieces, first)])
        it.piece = np.repeat(np.arange(len(pieces)), [len(x.t) for x in pieces])
        it.t = it.index[it.corner]
        it.p = np.zeros((n, 3))
        size = np.zeros(n)
        at = np.concatenate([f(x.q) for x, f in zip(pieces, places)])
        np.add.at(it.p, it.index, at)
        np.add.at(size, it.index, 1)
        it.p /= size[:, None]
        it.n = n

    def of(it, name):
        """The points of one piece."""
        i = [x.name for x in it.pieces].index(name)
        return it.index[it.first[i]:it.first[i+1]]


# ---------------------------------------------------------------- cloth that falls

def coloured(c, n):
    """Constraints in groups in which no point occurs twice, so that a whole group is solved at once."""
    used = [0]*n
    out = []
    for row in c.tolist():
        m = 0
        for i in row:
            m |= used[i]
        k = 0
        while m >> k & 1:
            k += 1
        for i in row:
            used[i] |= 1 << k
        out.append(k)
    out = np.array(out)
    return [np.flatnonzero(out == k) for k in range(out.max()+1)]


class Cloth:
    """Threads that hardly stretch and that resist bending, solved in many small steps (XPBD). Lengths come
    from the flat pieces. `flat` and `corner` give each triangle its form on the pattern."""
    def __init__(it, p, t, flat, corner, mass, bend, seam=4., stretch=2e-6):
        it.p, it.t = p.copy(), t
        it.v = np.zeros_like(p)
        n = len(p)
        q = flat[corner]
        a, b = q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]
        area = .5*abs(a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0])
        mass = np.broadcast_to(mass, len(t))
        bend = np.broadcast_to(bend, len(t))
        it.m = np.bincount(t.ravel(), np.repeat(area*mass/3, 3), n)
        it.w = 1/np.maximum(it.m, 1e-9)
        # Every edge with the triangles beside it.
        half = np.concatenate([np.column_stack([t[:, i], t[:, (i+1) % 3], np.arange(len(t)), np.full(len(t), i)]) for i in range(3)])
        key = np.sort(half[:, :2], 1)
        order = np.lexsort((key[:, 1], key[:, 0]))
        half, key = half[order], key[order]
        new = np.r_[True, (key[1:] != key[:-1]).any(1)]
        edge = np.cumsum(new)-1
        long = np.linalg.norm(q[half[:, 2], half[:, 3]]-q[half[:, 2], (half[:, 3]+1) % 3], axis=1)
        it.e = key[new]
        it.long = np.bincount(edge, long)/np.bincount(edge)
        it.count = np.bincount(edge)
        first = np.flatnonzero(new)
        two = first[it.count == 2]
        rows, parts, soft = [], [], []

        def cot(tri, at, i, j):
            u, v = q[tri, i]-q[tri, at], q[tri, j]-q[tri, at]
            return (u*v).sum(1)/np.maximum(abs(u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0]), 1e-9)
        A, C = half[two], half[two+1]
        ia, ja = A[:, 3], (A[:, 3]+1) % 3
        # The corners of the second triangle that lie on the same two points.
        x0, x1 = t[A[:, 2], ia], t[A[:, 2], ja]
        at = lambda tri, x: (t[tri] == x[:, None]).argmax(1)
        ic, jc = at(C[:, 2], x0), at(C[:, 2], x1)
        ka, kc = 3-ia-ja, 3-ic-jc
        c1, c3 = cot(A[:, 2], ia, ja, ka), cot(A[:, 2], ja, ia, ka)
        c2, c4 = cot(C[:, 2], ic, jc, kc), cot(C[:, 2], jc, ic, kc)
        it.b = np.column_stack([x0, x1, t[A[:, 2], ka], t[C[:, 2], kc]])
        it.k = np.column_stack([c3+c4, c1+c2, -c1-c3, -c2-c4])
        sewn = corner[A[:, 2], ia] != corner[C[:, 2], ic]
        stiff = .5*(bend[A[:, 2]]+bend[C[:, 2]])*np.where(sewn, seam, 1)
        it.soft = (area[A[:, 2]]+area[C[:, 2]])/(3*stiff)
        good = np.array([len(set(r)) == 4 for r in it.b.tolist()])
        it.b, it.k, it.soft = it.b[good], it.k[good], it.soft[good]
        it.kept = np.zeros((len(it.b), 3))
        it.give = np.bincount(edge, np.broadcast_to(stretch, len(t))[half[:, 2]])/it.count
        it.groups = None

    def add(it, e, long, give):
        """Threads between points that are no edges: a string, a stitch."""
        it.e = np.concatenate([it.e, e])
        it.long = np.concatenate([it.long, np.broadcast_to(long, len(e))])
        it.give = np.concatenate([it.give, np.broadcast_to(give, len(e))])
        it.groups = None

    def remember(it, q, share):
        """Folds that the cloth has got used to: it bends towards the form q, where `share` says so."""
        it.kept = (it.k[..., None]*q[it.b]).sum(1)*share[it.b].mean(1)[:, None]

    def ready(it):
        n = len(it.p)
        it.groups = []
        for g in coloured(it.e, n):
            i, j = it.e[g].T
            it.groups.append((i, j, it.long[g][:, None], it.give[g][:, None]))
        it.bends = []
        for g in coloured(it.b, n):
            it.bends.append((it.b[g], it.k[g][..., None], it.soft[g][:, None], it.kept[g]))

    def step(it, dt, gravity, drag, contacts):
        x, w = it.p, it.w
        was = x.copy()
        v = it.v*max(0., 1-drag*dt)
        v[:, 2] -= gravity*dt*(w > 0)
        x += v*dt
        h = dt*dt
        for ids, k, soft, kept in it.bends:
            y = x[ids]
            u = w[ids][..., None]
            l = ((k*y).sum(1)-kept)/((u*k*k).sum(1)+soft/h)
            x[ids] = y-u*k*l[:, None]
        for i, j, long, give in it.groups:
            a, b = x[i], x[j]
            d = a-b
            l = np.sqrt((d*d).sum(1, keepdims=True))+1e-12
            wa, wb = w[i][:, None], w[j][:, None]
            s = d*((long-l)/((wa+wb+give/h)*l))
            x[i] = a+s*wa
            x[j] = b-s*wb
        for c in contacts:
            c(x, was, dt)
        it.v = (x-was)/dt
        fast = np.linalg.norm(it.v, axis=1, keepdims=True)
        it.v *= np.minimum(1, 2.5/np.maximum(fast, 1e-9))


class Solid:
    """Something that cloth lies on: skin, or another garment that is already in place."""
    def __init__(it, p, t):
        it.p, it.t, it.tree = p, t, tree(p, t)
        it.n = surface_normals(p, t)

    def under(it, q, reach=.08):
        """The nearest place for each point: its triangle, its shares in the corners and its distance."""
        tri, far = np.zeros(len(q), int), np.full(len(q), 9.)
        at = np.zeros_like(q)
        find = it.tree.find_nearest
        for i, v in enumerate(q.tolist()):
            a, _, j, d = find(v, reach)
            if a is not None:
                tri[i], far[i], at[i] = j, d, a
        a, b, c = (it.p[it.t[tri, i]] for i in range(3))
        n = np.cross(b-a, c-a)
        full = np.maximum((n*n).sum(1), 1e-20)
        u = np.cross(b-at, c-at)
        v = np.cross(c-at, a-at)
        share = np.column_stack([(u*n).sum(1), (v*n).sum(1)])/full[:, None]
        share = np.clip(np.column_stack([share, 1-share.sum(1)]), 0, 1)
        return tri, share/share.sum(1, keepdims=True), far, at


class Contact:
    """Keeps points a margin above a surface. The surface may move from one look to the next."""
    def __init__(it, solid, who, margin, rub=.5, reach=.08, other=None):
        it.solid, it.who, it.margin, it.rub, it.reach, it.other = solid, who, np.broadcast_to(margin, len(who)).astype(float), rub, reach, other
        it.drift = None

    def look(it, x, moved=None, steps=1):
        """Find what is nearest. `moved` is where the surface will be after so many steps."""
        tri, share, far, at = it.solid.under(x[it.who], it.reach)
        n = unit((it.solid.n[it.solid.t[tri]]*share[..., None]).sum(1))
        d = x[it.who]-at
        # What lies beside the edge of an open surface is neither above nor beneath it.
        near = np.flatnonzero((far < it.reach) & (np.linalg.norm(d-n*(d*n).sum(1, keepdims=True), axis=1) < .45*far+.002))
        it.i, f, s = it.who[near], it.solid.t[tri[near]], share[near]
        it.at, it.n = at[near], n[near]
        it.h = it.margin[near]
        it.drift = 0 if moved is None else ((moved[f]*s[..., None]).sum(1)-it.at)/steps
        it.f, it.s = f, s

    def __call__(it, x, was, dt):
        it.at = it.at+it.drift
        y = x[it.i]
        deep = ((y-it.at)*it.n).sum(1)-it.h
        on = np.flatnonzero(deep < 0)
        if not len(on):
            return
        i, n, d = it.i[on], it.n[on], -deep[on]
        y = y[on]+n*d[:, None]
        slip = y-was[i]-(it.drift if np.ndim(it.drift) == 0 else it.drift[on])
        slip -= n*(slip*n).sum(1, keepdims=True)
        size = np.linalg.norm(slip, axis=1)
        y -= slip*np.minimum(1, it.rub*d/np.maximum(size, 1e-9))[:, None]
        x[i] = y


class Apart:
    """Keeps folds of one cloth from passing through each other: points that are far apart on the pattern
    stay a little apart in the air too."""
    def __init__(it, who, near, room):
        it.who, it.near, it.room = who, near, room

    def look(it, x):
        k = KDTree(len(it.who))
        y = x[it.who]
        for i, v in enumerate(y.tolist()):
            k.insert(v, i)
        k.balance()
        pairs = [(i, j) for i, v in enumerate(y.tolist()) for _, j, _ in k.find_range(v, it.room*1.5) if j > i]
        a = np.array(pairs).reshape(-1, 2).astype(int)
        a = it.who[a]
        a = a[~np.isin(a.min(1)*len(x)+a.max(1), it.near)]
        it.i, it.j = a.T
        it.count = np.maximum(np.bincount(a.ravel(), minlength=len(x)), 1)

    def __call__(it, x, was, dt):
        d = x[it.i]-x[it.j]
        l = np.linalg.norm(d, axis=1)
        on = np.flatnonzero(l < it.room)
        if not len(on):
            return
        i, j = it.i[on], it.j[on]
        push = d[on]*((it.room-l[on])/np.maximum(l[on], 1e-9)*.5)[:, None]
        for k in range(3):
            x[:, k] += (np.bincount(i, push[:, k], len(x))-np.bincount(j, push[:, k], len(x)))/np.sqrt(it.count)


def rings(e, n, steps):
    """All pairs of points within so many threads of each other, as single numbers."""
    near = [set() for _ in range(n)]
    for a, b in e.tolist():
        near[a].add(b)
        near[b].add(a)
    reach = [set(x) for x in near]
    for _ in range(steps-1):
        reach = [set().union(x, *(near[j] for j in x)) for x in reach]
    return np.array([i*n+j for i, x in enumerate(reach) for j in x if j > i])


class Layer:
    """Cloth that lies on cloth, both of them free to move. `a` are points above, `t` triangles beneath,
    or with side=-1 points beneath and triangles above."""
    def __init__(it, a, t, margin, reach=.03, rub=.4, skip=None, side=1):
        it.a, it.t, it.margin, it.reach, it.rub, it.skip, it.side = a, t, np.broadcast_to(margin, len(a)).astype(float), reach, rub, skip, side

    def look(it, x, w):
        used, f = np.unique(it.t, return_inverse=True)
        f = f.reshape(-1, 3)
        s = Solid(x[used], f)
        tri, share, far, at = s.under(x[it.a], it.reach)
        on = far < it.reach
        if it.skip is not None:
            on &= ~it.skip
        n = unit((s.n[f[tri]]*share[..., None]).sum(1))
        # What lies beside an edge is neither above nor beneath.
        d = x[it.a]-at
        on &= np.linalg.norm(d-n*(d*n).sum(1, keepdims=True), axis=1) < .35*far+.0015
        near = np.flatnonzero(on)
        it.i, it.f, it.s = it.a[near], it.t[tri[near]], share[near]
        it.n = n[near]*it.side
        it.h = it.margin[near]
        it.w = w[it.i]+(it.s**2*w[it.f]).sum(1)

    def __call__(it, x, was, dt, w=None):
        w = it.masses
        rel = x[it.i]-(x[it.f]*it.s[..., None]).sum(1)
        deep = (rel*it.n).sum(1)-it.h
        on = np.flatnonzero(deep < 0)
        if not len(on):
            return
        i, f, s, n, d = it.i[on], it.f[on], it.s[on], it.n[on], -deep[on]
        push = n*d[:, None]
        slip = (x[i]-was[i])-((x[f]-was[f])*s[..., None]).sum(1)
        slip -= n*(slip*n).sum(1, keepdims=True)
        size = np.linalg.norm(slip, axis=1)
        push -= slip*np.minimum(1, it.rub*d/np.maximum(size, 1e-9))[:, None]
        # A point may be pressed by several at once. Each gives way to the others, and what one side gets
        # the other side loses, or the cloth would lift itself.
        flat = f.ravel()
        size = np.bincount(flat, minlength=len(x))
        push = push/(it.w[on]*np.maximum(size[f].max(1), 1))[:, None]*1.3
        x[i] += push*w[i][:, None]
        part = (s*w[f]).ravel()
        for k in range(3):
            x[:, k] -= np.bincount(flat, part*np.repeat(push[:, k], 3), len(x))


# ---------------------------------------------------------------- the body in the pose the clothes are made in

def limbs(person, *names):
    return [person.B[b+'_'+s] for s in 'rl' for b in (names or ('upper', 'fore', 'twist', 'hand', 'fingers', 'tips'))]


def turned_mean(turns):
    """The mean of rotations."""
    u, _, v = np.linalg.svd(np.mean(turns, 0))
    return u@np.diag([1, 1, np.linalg.det(u@v)])@v


def standing(person):
    """How she stands on average in all acts, and the way there from the rest pose."""
    every = []
    for where, act in ACTS[person.name]:
        some = []
        for s in np.arange(0, 7.9, .5):
            some.append(person.moment(act, s, where)[:, :3, :3])
        every.append(turned_mean_all(some))
    world = turned_mean_all(every)
    return world


def turned_mean_all(some):
    some = np.array(some)
    return np.array([turned_mean(some[:, i]) for i in range(some.shape[1])])


def between(person, a, b, s):
    """The pose a part s of the way from one to another, each a turn in the world for every joint."""
    out = {}
    for i, name in enumerate(person.BONES):
        p, q = (Matrix(x[i].tolist()).to_quaternion() for x in (a, b))
        out[name] = np.array(p.slerp(q, s).to_matrix())
    return person.pose(person.joints, out)


def figure(person):
    """The skin the clothes lie on, at rest: hollows filled as underwear and cloth fill them."""
    p = person.place(person.body)
    w = person.condense(person.body, p, person.joints)
    t = person.body.tris
    arm = w[:, limbs(person)].sum(1)
    k, neck = person.k, person.joints['neck'][2]
    trunk = (1-arm)*(1-smooth(neck-.10*k, neck-.03*k, p[:, 2]))
    under = person.bridged(p, t, 40, trunk)
    # One point for each place, or a seam of the texture opens in the solid.
    group = person.welded(p)
    n = group.max()+1
    # A firm bra makes one broad, round front of the bust, without points and without a valley.
    lines = group[np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])]
    one = np.zeros((n, 3))
    one[group] = under
    low, high = CUT['bust']
    # Measured round an upright line in the middle of the trunk.
    cy = person.joints['chest'][1]-.075*k
    turn_, zs = np.linspace(-2.3, 2.3, 93), np.arange(low-.08, high+.08, .01)
    skin_ = tree(under, t[(arm[t] < .5).all(1)])
    far = np.zeros((len(zs), len(turn_)))
    for i, z in enumerate(zs):
        for j, x in enumerate(turn_):
            d = np.array([math.sin(x), -math.cos(x), 0])
            h = skin_.ray_cast(Vector((d[0]*.6, cy+d[1]*.6, z)), Vector(-d), .6)[0]
            far[i, j] = math.hypot(h.x, h.y-cy) if h else (far[i, j-1] if j else .15)
    for s in (2, 3, 5, 7):
        far[s:-s] = np.maximum(far[s:-s], (far[2*s:]+far[:-2*s])/2)
    for s in (3, 5, 7, 10, 13):
        # A valley is spanned in a straight line.
        span = np.cos(s*(turn_[1]-turn_[0]))
        far[:, s:-s] = np.maximum(far[:, s:-s], (far[:, 2*s:]+far[:, :-2*s])/2*span)
    for _ in range(16):
        e = np.pad(far, 1, 'edge')
        far = (e[1:-1, 1:-1]*4+2*(e[:-2, 1:-1]+e[2:, 1:-1]+e[1:-1, :-2]+e[1:-1, 2:])+e[:-2, :-2]+e[2:, 2:]+e[:-2, 2:]+e[2:, :-2])/16

    def reach(q):
        a = np.clip((np.arctan2(q[:, 0], cy-q[:, 1])-turn_[0])/(turn_[1]-turn_[0]), 0, len(turn_)-1.001)
        b = np.clip((q[:, 2]-zs[0])/.01, 0, len(zs)-1.001)
        i, j = b.astype(int), a.astype(int)
        a, b = a-j, b-i
        return (far[i, j]*(1-a)+far[i, j+1]*a)*(1-b)+(far[i+1, j]*(1-a)+far[i+1, j+1]*a)*b
    q = one[group]
    angle = abs(np.arctan2(q[:, 0], cy-q[:, 1]))
    front = smooth(low, low+.05*k, q[:, 2])*(1-smooth(high-.05*k, high, q[:, 2]))*(1-smooth(1.45, 2.0, angle))*(1-smooth(.15, .5, arm))
    part = np.zeros((n, 1))
    part[group, 0] = front
    part = person.relax(lines, part, 4)
    even = one+(person.relax(lines, one, 60)-one)*np.minimum(1, part*1.6)
    now = np.hypot(even[:, 0], even[:, 1]-cy)
    even[:, :2] = [0, cy]+(even[:, :2]-[0, cy])*(1+(reach(even)/np.maximum(now, 1e-6)-1)*part[:, 0])[:, None]
    under = even[group]
    first = np.zeros(n, int)
    first[group] = np.arange(len(p))
    f = group[t]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    seen = (arm[first] > .5) | (p[first][:, 2] > neck-.09*k)
    return dict(p=under[first], bare=p[first], w=w[first], t=f, arm=arm[first], seen=f[seen[f].all(1)])


# ---------------------------------------------------------------- the shirt

def shirt_pattern(step):
    """Two fronts, a back, a yoke and two sleeves. x runs to her left and v down from the top of the shoulder."""
    c = CUT['shirt']
    neck, front, nape, tip, W = c['neck'], c['front'], c['nape'], np.array(c['tip']), c['chest']
    under = np.array([W, c['under']])
    F, S, K = c['length'][0], c['length'][2], c['length'][1]
    lap, opening = c['lap'], c['opening']
    side = np.array([[W, c['under']], [W+.002, c['under']+.14], [c['hem'], S]])
    ahead = bezier((neck, 0), (neck, front*.62), (neck*.62, front), (0, front))
    arm_f = bezier(tip, (c['across'][0]-.012, .135), (c['across'][0]+.004, c['under']+.002), under)
    arm_b = bezier(tip, (c['across'][1]-.004, .135), (c['across'][1]+.006, c['under']+.002), under)
    # The front is cut off along the shoulder. That strip belongs to the yoke.
    along = unit(tip-[neck, 0])
    out = np.array([-along[1], along[0]])
    depth = lambda line: (line-[neck, 0])@out-c['forward']
    a = crossing(ahead, depth(ahead))
    b = crossing(arm_f, depth(arm_f))
    strip_neck, neck_f = split(ahead, a)
    strip_arm, arm_f = split(arm_f, b)
    folded = lambda line: line-2*((line-[neck, 0])@out)[:, None]*out
    yb = c['yoke']
    strip_b, arm_b = split(arm_b, crossing(arm_b, arm_b[:, 1]-yb))
    flip = np.array([-1, 1])
    counts, pieces = {}, []
    # Her right front carries the whole placket. It is sewn to the left one below the first button. Above
    # it both hang free, the right one over the left.
    for s, n in ((1, 'l'), (-1, 'r')):
        m = np.array([s, 1])
        hem = bezier(side[-1], (c['hem']*.72, S+.004), (c['hem']*.62, F), (lap*s, F))
        pieces.append(Piece('front_'+n, [
            ('neck_'+n, np.concatenate([[[-lap, front]], neck_f[::-1]])*m, False),
            ('shoulder_'+n, np.array([neck_f[0], arm_f[0]])*m, False),
            ('armf_'+n, arm_f*m, False), ('side_'+n, side*m, False), ('hemf_'+n, hem*m, False),
            ('middle', np.array([[lap, opening], [lap, F]]), True)]
            + ([('fly1_l', np.array([[lap, opening], [-lap, opening]]), False)] if s > 0 else [])
            + [('fly_'+n, np.array([[-lap, opening], [-lap, front]])*m, False)], counts, step))
    wide = arm_b[0, 0]+c['gather']
    top = np.array([[-wide, yb], [0, yb+.002], [wide, yb]])
    first = arm_b.copy()
    first[:, 0] += c['gather']*(1-smooth(yb, yb+.06, first[:, 1]))
    tail = bezier(side[-1], (c['hem']*.75, S+.006), (c['hem']*.66, K), (0, K))
    tail = np.concatenate([tail, (tail*flip)[::-1][1:]])
    pieces.append(Piece('back', [('yoke', top, False), ('armb_l', first, False), ('side_l', side, False), ('hemb', tail, False),
                                 ('side_r', side*flip, True), ('armb_r', first*flip, True)], counts, step))
    nape_ = bezier((neck, 0), (neck*.86, nape*.75), (neck*.55, nape), (0, nape))
    round_ = np.concatenate([folded(strip_neck)[::-1], nape_[1:]])
    round_ = np.concatenate([round_, (round_*flip)[::-1][1:]])
    army = np.concatenate([strip_b[::-1], folded(strip_arm)[1:]])
    edge = np.array([folded(strip_neck)[-1], folded(strip_arm)[-1]])
    pieces.append(Piece('yoke', [('yoke', np.array([[-arm_b[0, 0], yb], [arm_b[0, 0], yb]]), False), ('army_l', army, False),
                                 ('shoulder_l', edge, True), ('neck_y', round_, False), ('shoulder_r', edge*flip, False),
                                 ('army_r', army*flip, True)], counts, step, st=lambda q: q[:, ::-1]))
    # The top of the sleeve is as long as the hole it is sewn into, and a little more.
    hole = [length(arm_f), length(army), length(first)]
    low, high = .02, .25
    for _ in range(40):
        cap = (low+high)/2
        B = c['sleeve']
        half = bezier((-B, cap), (-B*.56, cap), (-B*.50, 0), (0, 0))
        half_ = bezier((B, cap), (B*.60, cap), (B*.52, 0), (0, 0))
        if length(half)+length(half_) < sum(hole)*1.012:
            low = cap
        else:
            high = cap
    whole = np.concatenate([half, half_[::-1][1:]])
    f, y, b = split(whole, hole[0]/sum(hole), (hole[0]+hole[1])/sum(hole))
    print('armhole %.3f, top of the sleeve %.3f high, seam under it %.3f' % (sum(hole), cap, c['long']-cap))
    for s, n in ((1, 'l'), (-1, 'r')):
        m = np.array([s, 1])
        pieces.append(Piece('sleeve_'+n, [
            ('armf_'+n, f[::-1]*m, True), ('army_'+n, y[::-1]*m, True), ('armb_'+n, b*m, False),
            ('under_'+n, np.array([[B, cap], [c['end'], c['long']]])*m, False),
            ('cuff_'+n, np.array([[c['end'], c['long']], [-c['end'], c['long']]])*m, False),
            ('under_'+n, np.array([[-B, cap], [-c['end'], c['long']]])*m, True)], counts, step))
    return pieces, dict(cap=cap)


def neckline(person, solid, long):
    """Where the seam of the collar lies: round the root of the neck, higher behind, open in front."""
    k, j = person.k, person.joints
    c = np.array([0, j['neck'][1]-.014, 0])
    turn_ = np.linspace(-np.pi, np.pi, 121)       # 0 is straight ahead
    a = abs(turn_)
    height = np.interp(a, [0, .5, 1.0, 1.5, 2.2, np.pi], [1.317, 1.330, 1.362, 1.388, 1.394, 1.397])
    line = []
    for x, z in zip(turn_, height):
        d = np.array([np.sin(x), -np.cos(x), 0])
        h = solid.tree.ray_cast(Vector((c[0], c[1], z)), Vector(d), .25)[0]
        line.append([c[0]+d[0]*(h-Vector((c[0], c[1], z))).length, c[1]+d[1]*(h-Vector((c[0], c[1], z))).length, z])
    line = np.array(line)
    for _ in range(6):
        line[1:-1] = (line[:-2]+2*line[1:-1]+line[2:])/4
    out = np.column_stack([np.sin(turn_), -np.cos(turn_), np.zeros(121)])
    # As far from the skin as leaves the front open, with its top button undone.
    low, high = 0, .05
    for _ in range(30):
        off = (low+high)/2
        if length(line+out*off) < long+CUT['shirt']['gape']:
            low = off
        else:
            high = off
    print('collar %.3f long, %.1f mm from the skin' % (long, off*1000))
    q = line+out*off
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    far -= np.interp(0, turn_, far)
    # Measured from the middle of the back: her left is positive.
    total = length(q)
    return lambda s: np.column_stack([np.interp(np.where(s >= 0, total/2-s, -total/2-s), far, x) for x in q.T])


def placed(person, solid, pattern, form):
    """Where each piece begins: round the trunk, over the shoulders and along the arms, with room to spare."""
    c = CUT['shirt']
    j, top = person.joints, 1.392
    a, b, cy = .222, .160, -.072
    whole = 4*c['chest']

    def shell(q, name):
        angle = q[:, 0]/whole*2*np.pi
        s = 1 if name == 'back' else -1
        # Her right front lies over the left one.
        r = 1+.03*(name == 'front_r')*smooth(-.05, 0, q[:, 0])
        return np.column_stack([a*np.sin(angle), cy+s*b*r*np.cos(angle), top-q[:, 1]])

    def over(q):
        z = np.array([solid.tree.ray_cast(Vector((x, y, 1.42 if abs(x) > .09 else 1.40)), Vector((0, 0, -1)), .3)[0] or Vector((0, 0, 1.36))
                      for x, y in zip(q[:, 0], np.interp(q[:, 1], [-.03, 0, .10], [-.10, -.05, .035]))])[:, 2]
        y = np.interp(q[:, 1], [-.03, 0, .10], [-.115, -.05, .050])
        return np.column_stack([q[:, 0], y, np.minimum(z+.022, 1.41)])

    def tube(n):
        s = 1 if n == 'l' else -1
        o, e = j['upper_'+n], j['fore_'+n]
        d = unit(e-o)
        up = unit(np.array([s, 0, 0])-d*(d[0]*s))
        ahead = np.array([0, -1., 0])
        ahead = unit(ahead-d*(ahead@d)-up*(ahead@up))
        r = c['sleeve']/np.pi*1.05

        def f(q):
            turn_ = -q[:, 0]*s/c['sleeve']*np.pi
            return o+d*(q[:, 1]-.030)[:, None]+r*(np.cos(turn_)[:, None]*up+np.sin(turn_)[:, None]*ahead)
        return f
    out = []
    for x in pattern:
        out.append(over if x.name == 'yoke' else tube(x.name[-1]) if x.name.startswith('sleeve') else
                   (lambda q, name=x.name: shell(q, name)))
    return out


def outward(sewn, person):
    """Turn every triangle so that it is seen from outside."""
    c = sewn.p[sewn.t].mean(1)
    n = np.cross(sewn.p[sewn.t[:, 1]]-sewn.p[sewn.t[:, 0]], sewn.p[sewn.t[:, 2]]-sewn.p[sewn.t[:, 0]])
    for i, x in enumerate(sewn.pieces):
        on = sewn.piece == i
        if x.name.startswith('sleeve'):
            a, b = person.joints['upper_'+x.name[-1]], person.joints['fore_'+x.name[-1]]
            d = unit(b-a)
            away = c[on]-a-((c[on]-a)@d)[:, None]*d
        elif x.name == 'yoke':
            away = np.array([[0, 0, 1.]])
        else:
            away = (c[on]-[0, -.07, 0])*[1, 1, 0]
        if (n[on]*away).sum() < 0:
            sewn.t[on] = sewn.t[on][:, ::-1]
            sewn.corner[on] = sewn.corner[on][:, ::-1]


def finer(old, p, new):
    """Places of a finer net of the same pattern, taken from the coarse one."""
    at = np.zeros((new.n, 3))
    size = np.zeros(new.n)
    for i, (a, b) in enumerate(zip(old.pieces, new.pieces)):
        s = Solid(np.column_stack([a.q, np.zeros(len(a.q))]), a.t)
        tri, share, _, _ = s.under(np.column_stack([b.q, np.zeros(len(b.q))]), 1.)
        q = (p[old.index[a.t[tri]+old.first[i]]]*share[..., None]).sum(1)
        ids = new.index[new.first[i]:new.first[i+1]]
        np.add.at(at, ids, q)
        np.add.at(size, ids, 1)
    return at/size[:, None]


def creases(sewn):
    """Folds that a shirt has got used to, as heights over its flat pieces: rays from the armpits, and the
    unevenness that washing leaves."""
    rng = np.random.default_rng(4)
    k = rng.normal(0, 1, (40, 2))
    k = k/np.linalg.norm(k, axis=1, keepdims=True)*(2*np.pi/rng.uniform(.045, .10, 40))[:, None]
    a = rng.uniform(0, 2*np.pi, 40)
    out = []
    for i, x in enumerate(sewn.pieces):
        q = x.q+[i*.7, 0]
        h = .0016*np.sin(q@k.T+a).sum(1)/math.sqrt(20)
        if x.name.startswith('front') or x.name == 'back':
            behind = x.name == 'back'
            d = np.column_stack([abs(x.q[:, 0]), x.q[:, 1]])-[CUT['shirt']['chest']+.004, CUT['shirt']['under']+.012]
            r, turn_ = np.linalg.norm(d, axis=1), np.arctan2(d[:, 1], -d[:, 0])
            side = np.sign(x.q[:, 0])
            reach = smooth(.015, .05, r)*(1-smooth(.10, .24-.04*behind, r))
            h += (.0026 if behind else .0040)*reach*np.sin(turn_*15+side*.7+1.1*np.sin(r*24+side)+behind)*(1-smooth(1.0, 1.7, abs(turn_-.2)))
            # The placket is doubled and stays even.
            h *= smooth(.02, .06, abs(x.q[:, 0])) if not behind else 1
        if x.name.startswith('sleeve'):
            h *= 1.3*(1-smooth(CUT['shirt']['long']-.09, CUT['shirt']['long']-.05, x.q[:, 1]))
        if x.name == 'yoke':
            h *= .5
        out.append(h)
    h, n = np.zeros(sewn.n), np.zeros(sewn.n)
    np.add.at(h, sewn.index, np.concatenate(out))
    np.add.at(n, sewn.index, 1)
    return h/n


def dress():
    person = tailor(NAME)
    c = CUT['shirt']
    fig = figure(person)
    world = standing(person)
    # She is dressed with her arms out. Then she moves as in her acts, so that the cloth is used to it.
    keys = dict(out=np.tile(np.eye(3), (27, 1, 1)), stand=world, high=person.moment('maj.call', 3., 'Pier')[:, :3, :3],
                fore=person.moment('maj.tell', 5., 'Pier')[:, :3, :3])
    trunk = fig['t'][fig['arm'][fig['t']].min(1) < .62]
    arms = fig['t'][fig['arm'][fig['t']].max(1) > .30]
    rest = Solid(fig['p'], fig['t'])
    state = None
    for step in ((.018,) if coarse else (.018, .0100)):
        clock = time.time()
        pattern, form = shirt_pattern(step)
        sewn = Sewn(pattern, placed(person, rest, pattern, form))
        outward(sewn, person)
        first = state is None
        if not first:
            sewn.p = finer(*state, sewn)
        piece = np.array([x.name for x in pattern])[sewn.piece]
        # Two layers at the buttons and at the rolled end of the sleeve.
        mid = sewn.flat[sewn.corner].mean(1)
        double = np.char.startswith(piece, 'front') & (abs(mid[:, 0]) < c['lap'])
        roll = np.char.startswith(piece, 'sleeve') & (mid[:, 1] > c['long']-.055)
        yoke = piece == 'yoke'
        cloth = Cloth(sewn.p, sewn.t, sewn.flat, sewn.corner, c['mass']*(1+double*1.5+roll*2.+yoke*1.), c['bend']*(1+double*6+roll*12+yoke*2))
        sleeve = np.unique(sewn.t[np.char.startswith(piece, 'sleeve')])
        rest_ = np.setdiff1d(np.arange(sewn.n), sleeve)
        # The neck of the shirt is held where the collar will hold it.
        ring = [sewn.seams['neck_r'][0], sewn.seams['neck_y'][0], sewn.seams['neck_l'][0]]
        ring = np.concatenate([ring[0], ring[1][::-1][1:], ring[2][::-1][1:]])
        long_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring_flat(sewn), axis=0), axis=1))]
        line = neckline(person, rest, long_[-1])(long_-long_[-1]/2)
        hold = np.full(len(ring), .25)
        # The rolled end of each sleeve sits on the arm, a little higher than the sleeve is long.
        for n in 'lr':
            cuff = sewn.seams['cuff_'+n][0]
            x = sewn.pieces[[y.name for y in pattern].index('sleeve_'+n)]
            q = x.q[next(ids for side, ids in x.sides if side == 'cuff_'+n)]
            q = np.column_stack([q[:, 0]*c['sleeve']/c['end'], q[:, 1]-c['spare']])
            at = placed(person, rest, [x], form)[0](q)
            ring, line = np.r_[ring, cuff[:-1]], np.r_[line, at[:-1]]
            hold = np.r_[hold, np.full(len(cuff)-1, .02)]
        hold = hold[:, None]
        near = rest.under(line, .2)
        hold_w = (fig['w'][fig['t'][near[0]]]*near[1][..., None]).sum(1)
        target = [line]

        def held(x, was, dt):
            x[ring] += (target[0]-x[ring])*hold
        if not first or coarse:
            cloth.remember(sewn.p+surface_normals(sewn.p, sewn.t)*creases(sewn)[:, None], np.full(sewn.n, .85))
        cloth.ready()
        print('shirt', sewn.n, 'points', len(sewn.t), 'triangles', len(cloth.groups), '+', len(cloth.bends), 'groups', '%.1f s' % (time.time()-clock), flush=True)
        away = np.min([np.linalg.norm(sewn.p[sleeve][:, None]-sewn.p[np.concatenate([sewn.seams[a+n][0] for a in ('armf_', 'army_', 'armb_') for n in 'lr'])][None, i::16], axis=2).min(1)
                       for i in range(16)], 0)
        body = Contact(None, rest_, .0035)
        arm = Contact(None, sleeve, .0035)
        side = Layer(sleeve, sewn.t[~np.char.startswith(piece, 'sleeve')], .003, skip=away < .035)
        side.masses = cloth.w
        folds = Apart(np.arange(sewn.n), rings(cloth.e, sewn.n, 2), step*.75)
        # Above the first button her right front lies over the left one.
        names = [x.name for x in pattern]
        flap = sewn.pieces[names.index('front_l')].q
        flap = np.setdiff1d(sewn.of('front_l')[(flap[:, 0] < .035) & (flap[:, 1] < c['opening']+.004)], sewn.of('front_r'))
        cover = Layer(flap, sewn.t[(piece == 'front_r') & (mid[:, 0] > -.05) & (mid[:, 1] < c['opening']+.03)], .0025, reach=.025, side=-1)
        cover.masses = cloth.w
        dt, every = (1/700, 12) if step > .012 else (1/1100, 16)
        # Sewing without weight, then the arms come down, then it hangs until it is still.
        phases = [(500, 'out', 'out', 1.5, 8), (700, 'out', 'high', 9.8, 3), (700, 'high', 'fore', 9.8, 3), (400, 'fore', 'fore', 9.8, 3)]
        phases = phases if first else [(1000, 'fore', 'stand', 9.8, 2.5), (1100, 'stand', 'stand', 9.8, 3), (500, 'stand', 'stand', 9.8, 12)]
        if coarse:
            phases += [(700, 'fore', 'stand', 9.8, 2.5), (700, 'stand', 'stand', 9.8, 3), (400, 'stand', 'stand', 9.8, 12)]
        for count, from_, to, gravity, drag in phases:
            looks = count//every
            for i in range(looks):
                if from_ != to or i == 0:
                    m = [between(person, keys[from_], keys[to], smooth(0, 1, (i+d)/looks)) for d in (0, 1)]
                    a, b = (person.skinned(x, fig['w'], fig['p']) for x in m)
                    body.solid, arm.solid = Solid(a, trunk), Solid(a, arms)
                    target[0] = person.skinned(m[0], hold_w, line)
                moved = b if from_ != to else None
                body.look(cloth.p, moved, every)
                arm.look(cloth.p, moved, every)
                cover.look(cloth.p, cloth.w)
                contacts = [held, cover]
                if not (first and count == 500):
                    side.look(cloth.p, cloth.w)
                    folds.look(cloth.p)
                    contacts += [side, folds]
                for _ in range(every):
                    cloth.step(dt, gravity, drag, contacts+[body, arm])
            l = np.linalg.norm(cloth.p[cloth.e[:, 0]]-cloth.p[cloth.e[:, 1]], axis=1)/cloth.long
            print('  %5.1f s, moves %.3f m/s, threads %.3f..%.3f' % (time.time()-clock, np.linalg.norm(cloth.v, axis=1).mean(), *np.quantile(l, [.01, .99])), flush=True)
        assert np.isfinite(cloth.p).all()
        state = (sewn, cloth.p.copy())
    sewn, p = state
    np.savez(trials/'shirt.npz', p=p, step=step, world=world)
    parts = [('stripes', *corners(sewn, p))]
    m = between(person, world, world, 1)
    photo(person, fig, parts, ['bust', 'bustside', 'bustback', 'whole'], trials/'dress', m)


def ring_flat(sewn):
    """The seam of the collar on the flat pieces, as one line."""
    out, at = [], np.zeros(2)
    for name, piece in (('neck_r', 'front_r'), ('neck_y', 'yoke'), ('neck_l', 'front_l')):
        i = [x.name for x in sewn.pieces].index(piece)
        q = sewn.pieces[i].q[next(ids for s, ids in sewn.pieces[i].sides if s == name)]
        if name != 'neck_r':
            q = q[::-1]
        q = q-q[0]+at
        out.append(q if name == 'neck_r' else q[1:])
        at = q[-1]
    return np.concatenate(out)


def corners(sewn, p):
    """Points, triangles and texture places, with seams open so that each piece has its own."""
    st = np.concatenate([x.st(x.q) for x in sewn.pieces])
    n = surface_normals(p, sewn.t)
    return p[sewn.index], sewn.corner, st, n[sewn.index]


# ---------------------------------------------------------------- the apron

def apron_pattern(step, strap, tie):
    """One piece from the bib to the hem, two straps that cross behind, and two ties. `strap` and `tie`
    are the lengths of her left and right ones."""
    c = CUT['apron_']
    b, w, h, L = c['bib'], c['waist'], c['high'], c['long']
    wide, thin = c['strap'], c['tie']
    counts, pieces = {}, []
    flip = np.array([-1, 1])
    hole = bezier((b, 0), (b+.004, h*.62), (b+.055, h), (w, h+.004))
    long_ = length(hole)
    hole, end = split(hole, 1-wide/long_)
    side = np.array([[w, h+.004], [c['hem'], L-.018]])
    tied, side = split(side, thin/length(side))
    round_ = bezier(side[-1], side[-1]+[.001, .013], (c['hem']-.006, L), (c['hem']-.022, L), 8)
    side = np.concatenate([side, round_[1:]])
    hem = np.array([[c['hem']-.022, L], [0, L+.004], [-c['hem']+.022, L]])
    pieces.append(Piece('apron', [
        ('bib', np.array([[-b+wide, 0], [b-wide, 0]]), False), ('sewn_l', np.array([[b-wide, 0], [b, 0]]), False),
        ('hole_l', hole, False), ('end_r', end, False), ('tied_l', tied, False), ('edge_l', side, False), ('hem', hem, False),
        ('edge_r', side*flip, True), ('tied_r', tied*flip, True), ('end_l', end*flip, True), ('hole_r', hole*flip, True),
        ('sewn_r', np.array([[b-wide, 0], [b, 0]])*flip, True)], counts, step))
    # A strap runs from the bib over one shoulder to the tie on the other side.
    for i, n in enumerate('lr'):
        s = 1 if n == 'l' else -1
        a, l = wide/2, strap[i]
        # Its inner edge at the bib becomes the inner edge at the waist after crossing.
        pieces.append(Piece('strap_'+n, [
            ('sewn_'+n, np.array([[-a, 0], [a, 0]]), False), ('out_'+n, np.array([[a, 0], [a, l]]), False),
            ('end_'+n, np.array([[-a, l], [a, l]]), True), ('in_'+n, np.array([[-a, 0], [-a, l]]), True)], counts, step*.95))
        a, l = thin/2, tie[i]
        pieces.append(Piece('tie_'+n, [
            ('tied_'+n, np.array([[0, -a], [0, a]]), True), ('low_'+n, np.array([[0, a], [l, a]]), True),
            ('knot', np.array([[l, -a], [l, a]]), False), ('up_'+n, np.array([[0, -a], [l, -a]]), False)][::-1], counts, step*.95))
    return pieces


def tight(path, solids, lift, rounds=400):
    """The shortest way along a surface between the ends of a path."""
    path = spaced(path, 60)
    for i in range(rounds):
        path[1:-1] = (path[:-2]+path[2:])/2
        if i % 4 == 3:
            for s in solids:
                tri, share, far, at = s.under(path, .2)
                n = unit((s.n[s.t[tri]]*share[..., None]).sum(1))
                d = ((path-at)*n).sum(1)-lift
                path[1:-1] -= (n*np.minimum(d, 0)[:, None])[1:-1]
    return path


def dressed_solid(person, fig, m):
    """Skin, trousers and shoes in a pose: what the apron hangs against."""
    d = np.load(trials/'trousers.npz')
    v, t = d['trousers_v'], d['trousers_t']
    w = np.zeros((len(v), 27))
    np.put_along_axis(w, v[:, 20:24].astype(int), v[:, 24:28], 1)
    q = v[:, :3]
    group = person.welded(q)
    first = np.zeros(group.max()+1, int)
    first[group] = np.arange(len(q))
    f = group[t]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    return person.skinned(m, w[first], q[first]), f


def apron():
    person = tailor(NAME)
    c = CUT['apron_']
    fig = figure(person)
    d = np.load(trials/'shirt.npz')
    world = d['world']
    m = between(person, world, world, 1)
    skin = person.skinned(m, fig['w'], fig['p'])
    trunk = fig['t'][fig['arm'][fig['t']].min(1) < .62]
    arms = fig['t'][fig['arm'][fig['t']].max(1) > .30]
    legs = Solid(*dressed_solid(person, fig, m))
    pattern, form = shirt_pattern(float(d['step']))
    shirt = Sewn(pattern, placed(person, Solid(fig['p'], fig['t']), pattern, form))
    outward(shirt, person)
    shirt.p = d['p'].copy()
    name = np.array([x.name for x in pattern])[shirt.piece]
    sleeves = np.char.startswith(name, 'sleeve')
    over = Solid(shirt.p, shirt.t[~sleeves])

    # Where straps and ties run: over the middle of each shoulder, crossing between the shoulder blades.
    here = lambda b, x, z: person.skinned(m, np.eye(27)[[person.B[b]]], np.array([[x, 0, z]]))[0]
    cy = person.joints['spine'][1]-.075

    def surface(p, d):
        hit = [s.tree.ray_cast(Vector(np.asarray(p)-np.asarray(d)*.5), Vector(d), .6) for s in (over, legs)]
        hit = [h[0] for h in hit if h[0] is not None]
        return np.array(min(hit, key=lambda h: (h-Vector(np.asarray(p)-np.asarray(d)*.5)).length))
    top, knot_z = c['top'], c['top']-c['high']*.90
    straps, ties, ring = [], [], []
    for s in (1, -1):
        front = surface((s*(c['bib']-c['strap']/2), -.1, top), (0, 1, 0))
        shoulder = surface((*here('chest', s*.112, 1.34)[:2], 1.30), (0, 0, -1))
        cross = surface((s*.006, 0, 1.235), (0, -1, 0))
        turn_ = np.radians(128)
        d_ = np.array([-s*np.sin(turn_), -np.cos(turn_), 0])
        waist = surface(np.array([0, cy, knot_z])+d_*.05, -d_)
        a = tight(np.array([front, front+[0, 0, .05], shoulder]), [over], .004)
        b = tight(np.array([shoulder, cross, waist]), [over], .004)
        straps.append(np.concatenate([a, b[1:]]))
        back = surface((0, 0, knot_z-.004), (0, -1, 0))
        ties.append((-s, tight(np.array([waist, (waist+back)/2+[0, .05, 0], back]), [over], .004)))
        ring.append(waist)
    ties = [t for s, t in sorted(ties, key=lambda x: -x[0])]
    print('straps', [round(length(x), 3) for x in straps], 'ties', [round(length(x), 3) for x in ties])
    # The front between the ties has the length of the pattern. The ties take what is left, a little tight.
    state = None
    for step in ((.018,) if coarse else (.018, .0105)):
        clock = time.time()
        pieces = apron_pattern(step, [length(x)*.99 for x in straps], [length(x)*.82 for x in ties])

        first_, wave, drawn = c['pleats']
        gather = lambda x: np.sign(x)*(np.minimum(abs(x), first_)+np.maximum(abs(x)-first_, 0)*drawn)

        def sheet_(q):
            # It begins with the folds that are drawn in at the ties, and in waves lower down.
            low, x = smooth(c['high'], c['long'], q[:, 1]), gather(q[:, 0])
            fold = smooth(first_-wave/2, first_+wave/2, abs(q[:, 0]))*smooth(.35, .0, abs(q[:, 1]-c['high']))
            r = 1+.05*fold*(1-np.cos((abs(q[:, 0])-first_)/wave*2*np.pi))+low*.25*np.sin(q[:, 0]*32+.9*np.sin(q[:, 0]*7)+.6)
            a, b = .235*r, .205*r
            angle = x/.2205
            return np.column_stack([a*np.sin(angle), cy-.01-b*np.cos(angle), top-q[:, 1]])

        def band(path, turned_, sign):
            tri, share, _, _ = over.under(spaced(path, 60), .3)
            n = unit((over.n[over.t[tri]]*share[..., None]).sum(1))
            far = np.linspace(0, 1, 61)
            side = unit(np.cross(n, np.gradient(spaced(path, 60), axis=0)))

            def f(q):
                u, x = (q[:, 1], q[:, 0]) if not turned_ else (q[:, 0], q[:, 1])
                u = u/u.max()
                at = lambda g: np.column_stack([np.interp(u, far, y) for y in g.T])
                return at(spaced(path, 60))+at(n)*.008+at(side)*x[:, None]*sign
            return f
        places = [sheet_]
        for i, n in enumerate('lr'):
            for path, turned_ in ((straps[i], False), (ties[i], True)):
                sign = -1. if n == 'l' else 1.
                places.append(band(path, turned_, sign))
        a = Sewn(pieces, places)
        first = state is None
        waves = a.p.copy()
        if not first:
            a.p = finer(*state, a)
        # Which way round a strap was put on is seen from its ends: turn it if it is twisted.
        kind = np.array([x.name for x in pieces])[a.piece]
        for i, x in enumerate(pieces):
            on = a.piece == i
            tri, share, _, _ = over.under(a.p[a.t[on]].mean(1), .4)
            n = np.cross(a.p[a.t[on][:, 1]]-a.p[a.t[on][:, 0]], a.p[a.t[on][:, 2]]-a.p[a.t[on][:, 0]])
            if (n*over.n[over.t[tri][:, 0]]).sum() < 0:
                a.t[on] = a.t[on][:, ::-1]
                a.corner[on] = a.corner[on][:, ::-1]
        flat = np.concatenate([a.flat, shirt.flat])
        mid = a.flat[a.corner].mean(1)
        main = kind == 'apron'
        edge = np.array([np.min(np.linalg.norm(rim_line(pieces[0])-v, axis=1)) for v in mid])*main+~main*9.
        # Folded hems and doubled bands are stiffer.
        k = 1+3.*(edge < .013)+3.*~main
        both = Cloth(np.concatenate([a.p, shirt.p]), np.concatenate([a.t, shirt.t+a.n]), flat, np.concatenate([a.corner, shirt.corner+len(a.flat)]),
                     np.concatenate([c['mass']*np.where(edge < .013, 2, np.where(main, 1, 1.6)), np.full(len(shirt.t), CUT['shirt']['mass'])]),
                     np.concatenate([c['bend']*k, np.full(len(shirt.t), CUT['shirt']['bend'])]),
                     # Bands give a little, or they would cut her in two.
                     stretch=np.concatenate([np.where(main, 2e-6, np.where(np.char.startswith(kind, 'tie'), 4e-4, 2e-4)), np.full(len(shirt.t), 2e-6)]))
        n = a.n
        # Heavy cloth that is worn and washed keeps the folds of its skirt.
        share = np.zeros(len(both.p))
        share[a.index[:len(pieces[0].q)]] = smooth(c['high']-.04, c['high']+.09, pieces[0].q[:, 1])
        share[n:] = .9
        both.remember(np.concatenate([waves, shirt.p]), share)
        # A tape on the inside draws the cloth in towards the ties. Between two stitches it stands out in a fold.
        for s in (1, -1):
            at = np.arange(first_, c['waist'], wave)
            at = np.column_stack([s*np.r_[at[at < c['waist']-wave*.6], c['waist']-.004], np.full((at < c['waist']-wave*.6).sum()+1, c['high']+.015)])
            q = pieces[0].q
            on = np.array([np.linalg.norm(q-v, axis=1).argmin() for v in at])
            both.add(a.index[np.column_stack([on[:-1], on[1:]])], np.linalg.norm(q[on[1:]]-q[on[:-1]], axis=1)*drawn, 1e-6)
        if first:
            # The shirt stands still at first.
            both.w[n:] = 0
            keep = both.b.min(1) < n
            both.b, both.k, both.soft, both.kept = both.b[keep], both.k[keep], both.soft[keep], both.kept[keep]
            keep = both.e.min(1) < n
            both.e, both.long, both.give = both.e[keep], both.long[keep], both.give[keep]
        # The sleeves are far from all this and stay as they are.
        far = np.min([np.linalg.norm(shirt.p-v, axis=1) for v in shirt.p[np.concatenate([shirt.seams[x+y][0] for x in ('armf_', 'army_', 'armb_') for y in 'lr'])]], 0)
        still = np.setdiff1d(np.unique(shirt.t[sleeves]), np.flatnonzero(far < .04))
        both.w[still+n] = 0
        both.ready()
        print('apron', n, 'points', len(a.t), 'triangles', '%.1f s' % (time.time()-clock), flush=True)
        whose = np.arange(n)
        band_ = np.unique(a.t[~main])
        lies = Contact(over, whose, .004, rub=.5, reach=.12)
        leg = Contact(legs, whose, .005, rub=.3, reach=.10)
        cross = Layer(np.setdiff1d(np.unique(a.t[kind == 'strap_r']), np.unique(a.t[main])), a.t[kind == 'strap_l'], .0035, reach=.02)
        press = Layer(whose, shirt.t[~sleeves]+n, .0042, rub=.6)
        keep_ = Layer(np.unique(shirt.t[~sleeves])+n, a.t, .0042, rub=.6, side=-1)
        flesh = Contact(Solid(skin, trunk), whose, .0085, rub=.2)
        trunk_ = np.setdiff1d(np.unique(shirt.t[~sleeves]), np.unique(shirt.t[sleeves]))+n
        arm_ = np.unique(shirt.t[sleeves])+n
        body, arm = Contact(Solid(skin, trunk), trunk_, .0035), Contact(Solid(skin, arms), arm_, .0035)
        leg_ = Contact(legs, trunk_, .004)
        cross.masses = press.masses = keep_.masses = both.w
        ends = np.concatenate([shirt.seams[x][0] for x in ('neck_r', 'neck_y', 'neck_l', 'cuff_l', 'cuff_r')])
        place = shirt.p[ends].copy()

        def held(x, was, dt):
            x[ends+n] += (place-x[ends+n])*.3
        dt, every = (1/700, 12) if first else (1/1100, 16)
        contacts = [lies, leg, cross] if first else [held, press, keep_, cross, body, arm, leg_, leg, flesh]
        phases = [(1900, 9.8, 2.5), (400, 9.8, 10)] if first else [(1300, 9.8, 2.5), (500, 9.8, 12)]
        for count, gravity, drag in phases:
            for i in range(count//every):
                for x in contacts:
                    if isinstance(x, Layer):
                        x.look(both.p, both.w)
                    elif isinstance(x, Contact) and (i % 3 == 0 or first or x in (lies, leg)):
                        x.look(both.p)
                for _ in range(every):
                    both.step(dt, gravity, drag, contacts)
            e = both.e[(both.e < n).all(1)]
            l = (np.linalg.norm(both.p[both.e[:, 0]]-both.p[both.e[:, 1]], axis=1)/both.long)[(both.e < n).all(1)]
            print('  %5.1f s, moves %.3f m/s, shirt %.3f, threads %.3f..%.3f' % (time.time()-clock, np.linalg.norm(both.v[:n], axis=1).mean(), np.linalg.norm(both.v[n:], axis=1).mean(), *np.quantile(l, [.01, .99])), flush=True)
        assert np.isfinite(both.p).all()
        state = (a, both.p[:n].copy())
    q = both.p[n:]
    np.savez(trials/'apron.npz', p=both.p[:n], shirt=q, step=step, straps=[length(x)*.99 for x in straps], ties=[length(x)*.82 for x in ties], world=world)
    parts = [('stripes', *corners(shirt, q)), ('apron', *corners(a, both.p[:n]))]
    v = np.load(trials/'trousers.npz')
    photo(person, fig, parts, ['bust', 'bustside', 'bustback', LOW, 'wholeback'], trials/'apron', m)


def rim_line(piece):
    """Points close together all the way round a piece."""
    out = [piece.q[ids] for _, ids in piece.sides]
    return np.concatenate([a[:-1]*(1-s)+a[1:]*s for a in out for s in (0, .25, .5, .75)])


# ---------------------------------------------------------------- sewing

class Laid:
    """A piece of a garment as it hangs: gives the place in space, the direction out of the cloth and the
    joints for any place on the flat piece."""
    def __init__(it, sewn, p, n, w, name):
        i = [x.name for x in sewn.pieces].index(name)
        it.piece = sewn.pieces[i]
        it.q, it.t = it.piece.q, sewn.corner[sewn.piece == i]-sewn.first[i]
        ids = sewn.index[sewn.first[i]:sewn.first[i+1]]
        it.p, it.n, it.w = p[ids], n[ids], w[ids]
        it.flat = Solid(np.column_stack([it.q, np.zeros(len(it.q))]), it.t)

    def __call__(it, q, lift=0.):
        q = np.asarray(q, float).reshape(-1, 2)
        tri, share, _, at = it.flat.under(np.column_stack([q, np.zeros(len(q))]), 1.)
        f, s = it.t[tri], share[..., None]
        p, n = (it.p[f]*s).sum(1), unit((it.n[f]*s).sum(1))
        # The triangles are flat, the cloth between their corners is not.
        for k in range(3):
            c, m = it.p[f[:, k]], it.n[f[:, k]]
            p = p-share[:, k:k+1]*((p-c)*m).sum(1, keepdims=True)*m*.6
        # Places beside the piece go on in its plane.
        d = q-at[:, :2]
        beside = np.linalg.norm(d, axis=1) > 1e-5
        if beside.any():
            a, b, c = (it.q[f[beside, k]] for k in range(3))
            A, B, C = (it.p[f[beside, k]] for k in range(3))
            u, v, d = b-a, c-a, d[beside]
            det = u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0]
            x, y = (d[:, 0]*v[:, 1]-d[:, 1]*v[:, 0])/det, (u[:, 0]*d[:, 1]-u[:, 1]*d[:, 0])/det
            p[beside] += x[:, None]*(B-A)+y[:, None]*(C-A)
        return p+n*np.reshape(lift, (-1, 1)), n, (it.w[f]*s).sum(1)


def away_from(q, lines):
    """How far places on a flat piece are from the nearest of some lines, at most 80 mm."""
    out = np.full(len(q), .08)
    for line in lines:
        for a, b in zip(line, line[1:]):
            d = b-a
            s = np.clip(((q-a)@d)/max(d@d, 1e-12), 0, 1)
            out = np.minimum(out, np.linalg.norm(q-a-s[:, None]*d, axis=1))
    return out


def sides_of(piece, *names):
    return [piece.q[ids] for side, ids in piece.sides if side in names]


def part(name, kind, p, n, t, st, w, hem=.08, seam=.08, tone=(.5, .5, .5)):
    N = len(p)
    limit = lambda x: np.broadcast_to(np.minimum(x, .08), N).copy()
    return dict(name=name, kind=kind, p=p, n=unit(n), t=np.asarray(t), st=np.broadcast_to(np.asarray(st, float), (N, 2)).copy(),
                w=np.broadcast_to(w, (N, 27)).copy(), hem=limit(hem), seam=limit(seam), tone=np.broadcast_to(tone, (N, 3)).astype(float).copy(), side=np.ones(N))


# `side` is 1 on the good side of a cloth, 0 on its edge and its back, 2 beneath the leaf of a collar, 3 on a stand.
FIELDS = 'p', 'n', 'st', 'w', 'hem', 'seam', 'tone', 'side'


def joined(parts, name=None, kind=None):
    """Several parts as one."""
    first = np.cumsum([0]+[len(x['p']) for x in parts])
    return dict({k: np.concatenate([x[k] for x in parts]) for k in FIELDS}, name=name or parts[0]['name'], kind=kind or parts[0]['kind'],
                t=np.concatenate([x['t']+a for x, a in zip(parts, first)]))


def kept(a, on):
    """A part with some of its triangles only."""
    used, t = np.unique(a['t'][on], return_inverse=True)
    return dict(a, t=t.reshape(-1, 3), **{k: a[k][used] for k in FIELDS})


def same_place(p):
    return np.unique(np.round(p*2e5).astype(int), axis=0, return_inverse=True)[1].ravel()


def even_normals(p, t):
    """Normals that go on across seams where points lie in one place."""
    g = same_place(p)
    face = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    n = np.column_stack([np.bincount(g[t].ravel(), np.repeat(face[:, i], 3), g.max()+1) for i in range(3)])
    return unit(n[g])


def open_edges(p, t):
    """The edges that belong to one triangle only, in the direction they have there."""
    g = same_place(p)
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    k = np.sort(g[e], 1)
    _, i, n = np.unique(k[:, 0]*(g.max()+1)+k[:, 1], return_inverse=True, return_counts=True)
    return e[(n[i.ravel()] == 1) & (k[:, 0] != k[:, 1])], g


def rimmed(a, thick, back=None, where=None, round_=.35, side=0):
    """Cloth has an edge. Along its open sides a part gets one, a little rounded. With back='rim' it also gets its other
    side as far as one sees in under the edge, with back='all' everywhere. Both sides have the same joints point by
    point and the same distance everywhere, so they never pass through each other."""
    e, g = open_edges(a['p'], a['t'])
    if where is not None:
        e = e[where[e].all(1)]
    if not len(e):
        return a
    out = np.zeros((g.max()+1, 3))
    d = unit(np.cross(a['p'][e[:, 1]]-a['p'][e[:, 0]], a['n'][e[:, 0]]+a['n'][e[:, 1]]))
    for k in (0, 1):
        np.add.at(out, g[e[:, k]], d)
    used, index = np.unique(e, return_inverse=True)
    index = index.reshape(-1, 2)
    o, n, p = unit(out[g[used]]), a['n'][used], a['p'][used]
    rows = [(p, unit(n+o*.5)), (p+o*thick*round_-n*thick*.5, o), (p-n*thick, unit(o*.5-n))]
    N, k = len(used), len(a['p'])
    f, ids, ps, ns = [a['t']], [np.arange(k)]+[used]*3, [a['p']]+[r[0] for r in rows], [a['n']]+[r[1] for r in rows]
    for r in range(2):
        i, j = index[:, 0]+r*N+k, index[:, 1]+r*N+k
        f += [np.column_stack([j, i, i+N]), np.column_stack([j, i+N, j+N])]
    if back:
        near = np.isin(g, g[used]) if back == 'rim' else np.ones(k, bool) if where is None else where
        t = a['t'][near[a['t']].any(1) if back == 'rim' else near[a['t']].all(1)]
        own, t = np.unique(t, return_inverse=True)
        f.append(t.reshape(-1, 3)[:, ::-1]+k+3*N)
        ids.append(own)
        ps.append(a['p'][own]-a['n'][own]*thick)
        ns.append(-a['n'][own])
    ids = np.concatenate(ids)
    more = {key: a[key][ids] for key in FIELDS[2:]}
    more['side'][k:] = 0
    more['side'][k+3*N:] = side
    return dict(a, **more, p=np.concatenate(ps), n=np.concatenate(ns), t=np.concatenate(f))


def net(g, towards=None, closed=False):
    """Points, normals and triangles of a grid. `towards` is a direction its first side must have somewhere, one per point."""
    r, c = g.shape[:2]
    i = np.arange(r*c).reshape(r, c)
    a, b = (i, np.roll(i, -1, 1)) if closed else (i[:, :-1], i[:, 1:])
    t = np.concatenate([np.stack([a[:-1], a[1:], b[:-1]], -1).reshape(-1, 3), np.stack([b[:-1], a[1:], b[1:]], -1).reshape(-1, 3)])
    p = g.reshape(-1, 3)
    n = even_normals(p, t)
    if towards is not None and (n*np.broadcast_to(towards, g.shape).reshape(-1, 3)).sum() < 0:
        t, n = t[:, ::-1], -n
    return p, n, t


def smoothed(line, rounds, closed=False):
    line = np.array(line, float)
    for _ in range(rounds):
        if closed:
            line = (np.roll(line, 1, 0)+2*line+np.roll(line, -1, 0))/4
        else:
            line[1:-1] = (line[:-2]+2*line[1:-1]+line[2:])/4
    return line


def button(at, out, up, radius, tone, w, thread=(.50, .51, .52)):
    """A shirt button with four holes and the two stitches that hold it."""
    side = unit(np.cross(up, out))
    up = np.cross(out, side)
    ring = np.linspace(0, 2*np.pi, 16, endpoint=False)
    profile = [(.86, .0002), (1., .0008), (1., .0014), (.92, .0021), (.80, .0022), (.68, .0016), (.36, .0014), (.002, .0014)]
    g = np.array([[at+out*h+(side*np.cos(x)+up*np.sin(x))*r*radius for x in ring] for r, h in profile])
    p, n, t = net(g, out, True)
    parts = [part('buttons', 'button', p, n, t, (0, 0), w, tone=tone)]
    hole = radius*.24
    six = np.linspace(0, 2*np.pi, 6, endpoint=False)
    for x in (-1, 1):
        for y in (-1, 1):
            o = at+out*.00150+side*x*hole+up*y*hole
            q = np.concatenate([[o], o+(side*np.cos(six)[:, None]+up*np.sin(six)[:, None])*radius*.13])
            parts.append(part('buttons', 'button', q, np.tile(out, (7, 1)), [[0, 1+i, 1+(i+1) % 6] for i in range(6)], (0, 0), w, tone=(.03, .03, .033)))
        g = np.array([[at+side*(x*hole+a*radius*.07)+up*y*hole+out*h for a in (-1, 0, 1)] for y, h in ((1.12, .0013), (.75, .0020), (-.75, .0020), (-1.12, .0013))])
        p, n, t = net(g, out)
        parts.append(part('buttons', 'button', p, n, t, (0, 0), w, tone=thread))
    return joined(parts)


def bar(at, along, out, long, wide, high, tone, w, name):
    """Stitches close together: a bar at the corner of a pocket, or round a buttonhole."""
    side = unit(np.cross(out, along))
    g = np.array([[at+along*long*(u-.5)+side*wide*.5*v+out*high*(.1+.9*(1-v*v)*min(1, 5*u, 5*(1-u))) for v in (-1, 0, 1)] for u in (0, .18, .5, .82, 1)])
    p, n, t = net(g, out)
    return part(name, 'button', p, n, t, (0, 0), w, tone=tone)


def ribbon(name, centre, out, wide, thick, w, tone, free=(False, False), side=None, start=0.):
    """A band sewn from doubled cloth, along a line in space, with a stitched edge on both sides."""
    along = unit(np.gradient(centre, axis=0))
    side = unit(np.cross(along, out)) if side is None else side
    out = unit(np.cross(side, along))
    a, h = wide/2, thick/2
    form = np.array([(-a, .2), (-a+.0008, .85), (-a*.45, 1.), (a*.45, 1.), (a-.0008, .85), (a, .2), (a-.0008, -.9), (-a+.0008, -.9)])
    g = centre[:, None]+side[:, None]*form[None, :, :1]+out[:, None]*form[None, :, 1:]*h
    far = start+np.r_[0, np.cumsum(np.linalg.norm(np.diff(centre, axis=0), axis=1))]
    p, n, t = net(g, out[:, None]*np.sign(form[None, :, 1:]), True)
    hem = np.repeat((a-abs(form[:, 0]))[None], len(centre), 0)
    for end, y in zip(free, (far-far[0], far[-1]-far)):
        if end:
            hem = np.minimum(hem, y[:, None])
    st = np.stack([np.repeat(form[None, :, 0], len(centre), 0), np.repeat(far[:, None], 8, 1)], -1)
    if np.ndim(w) == 2:
        w = np.repeat(w, 8, 0)
    x = part(name, 'tape', p, n, t, st.reshape(-1, 2), w, hem=hem.ravel(), tone=tone)
    caps, k = [], (len(centre)-1)*8
    for end, first, d in ((free[0], 0, -along[0]), (free[1], k, along[-1])):
        if end:
            ids = first+np.arange(8)
            q = part(name, 'tape', x['p'][ids], np.tile(d, (8, 1)), [[0, i, i+1] for i in range(1, 7)], x['st'][ids], x['w'][ids], tone=tone)
            f = np.cross(q['p'][3]-q['p'][0], q['p'][5]-q['p'][0])@d
            caps.append(dict(q, t=q['t'] if f > 0 else q['t'][:, ::-1]))
    return joined([x]+caps)


def worn(tone, q, hem, seed, edge=.3, patch=.12):
    """Wear: paler where an edge rubs, and patches that washing has left."""
    rng = np.random.default_rng(seed)
    k, a = rng.normal(0, 1, (14, 2))*18, rng.uniform(0, 2*np.pi, 14)
    cloud = np.sin(q@k.T+a).mean(1)*1.4
    return np.asarray(tone)*(1+edge*np.exp(-hem/.005)+patch*cloud)[:, None]


# ---------------------------------------------------------------- what is sewn on

def ring_of(shirt):
    """The seam of the collar from her right front over the back to her left front."""
    a, b, c = (shirt.seams['neck_'+x][0] for x in 'ryl')
    return np.concatenate([a, b[::-1][1:], c[::-1][1:]])


def collar(person, shirt, p, w, lies, skin):
    """A collar with a stand. The stand is formed round the neck, and the rest falls over it as cloth does."""
    c = CUT['shirt']
    ring = ring_of(shirt)
    line = smoothed(p[ring], 3)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    total, count = far[-1], 61
    at = lambda s, g: np.column_stack([np.interp(s, far, x) for x in np.asarray(g).T])
    s = np.linspace(0, total, count)
    base, joints = smoothed(at(s, line), 3), at(s, w[ring])
    up = np.array([0, 0, 1.])
    out = smoothed(unit(np.cross(up, np.gradient(base, axis=0))*[1, 1, 0]), 6)
    out = unit(out)
    half = abs(s/total*2-1)                       # 0 in the middle of the back, 1 at both ends in front
    lean = np.interp(half, [0, .35, .7, 1], [.42, .18, .02, -.10])
    rise = unit(up-out*lean[:, None])
    high = np.interp(half, [0, .8, .97, 1], [.031, .026, .022, .010])
    heights = np.linspace(0, 1, 5)
    stand = base+rise*(high*heights[:, None])[..., None]
    # It keeps off the neck.
    tri, share, d, near = skin.under(stand.reshape(-1, 3), .05)
    n = unit((skin.n[skin.t[tri]]*share[..., None]).sum(1))
    deep = np.minimum(((stand.reshape(-1, 3)-near)*n).sum(1)-.0035, 0)*(d < .05)
    stand = stand-(n*deep[:, None]).reshape(stand.shape)*heights[:, None, None]

    # The part that falls, cut flat as a ring so that its outer edge is longer than the fold.
    first, last = 2, count-3
    cols = np.arange(first, last+1)
    fold, u = stand[-1][cols], s[cols]-total/2
    near_end = abs(u)/(total/2)
    rows = 9
    drop = np.linspace(0, 1, rows)
    wide = c['fall'][0]+(c['fall'][1]-c['fall'][0])*smooth(.35, 1., near_end)**1.3
    curve = c['fall'][2]
    spread = np.sign(u)*smooth(.80, 1., near_end)*c['fall'][3]
    flat_u = u+drop[:, None]*spread
    flat_d = drop[:, None]*wide
    flat = np.stack([(1/curve+flat_d)*np.sin(flat_u*curve), (1/curve+flat_d)*np.cos(flat_u*curve)-1/curve], -1).reshape(-1, 2)
    side = unit(np.gradient(fold, axis=0))
    slope = .55
    q = fold+out[cols]*.0016+(out[cols]*math.cos(slope)-up*math.sin(slope))*flat_d[..., None]+side*(drop[:, None]*spread)[..., None]
    i = np.arange(rows*len(cols)).reshape(rows, -1)
    a, b, e, f = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()
    t = np.concatenate([np.column_stack([a, e, b]), np.column_stack([b, e, f])])
    q = q.reshape(-1, 3)
    if (surface_normals(q, t)*np.tile(up, (len(q), 1))).sum() < 0:
        t = t[:, ::-1]
    cloth = Cloth(q, t, flat, t, .30, c['fall'][4])
    cloth.w[i[0]] = 0
    cloth.ready()
    sheet = (stand+out*.0012).reshape(-1, 3)
    j = np.arange(5*count).reshape(5, count)
    st_ = np.concatenate([np.column_stack([j[:-1, :-1].ravel(), j[1:, :-1].ravel(), j[:-1, 1:].ravel()]), np.column_stack([j[:-1, 1:].ravel(), j[1:, :-1].ravel(), j[1:, 1:].ravel()])])
    if (surface_normals(sheet, st_)*(np.broadcast_to(out, stand.shape).reshape(-1, 3))).sum() < 0:
        st_ = st_[:, ::-1]
    free = i[1:].ravel()
    on = [Contact(lies, free, .0048, rub=.6, reach=.06), Contact(Solid(sheet, st_), free, .0022, rub=.3, reach=.03), Contact(skin, free, .004, reach=.03)]
    for gravity, drag, looks in ((9.8, 3, 70), (9.8, 14, 25)):
        for _ in range(looks):
            for x in on:
                x.look(cloth.p)
            for _ in range(12):
                cloth.step(1/800, gravity, drag, on)
    print('collar moves %.3f m/s' % np.linalg.norm(cloth.v, axis=1).mean())
    fall = cloth.p.reshape(rows, -1, 3)

    # One sheet: up the inside of the stand, over the fold and down on the outside.
    inner = stand[:, cols]-out[cols]*.0019
    roll = (inner[-1]+fall[0])/2+up*.0014
    sheet = np.concatenate([inner, roll[None], fall])
    p_, n_, t_ = net(sheet, np.concatenate([np.broadcast_to(-out[cols], inner.shape), 0*roll[None], np.broadcast_to(out[cols]*.6+up*.4, fall.shape)]))
    y = np.concatenate([np.repeat((heights*.03)[:, None], len(cols), 1)-.033, np.full((1, len(cols)), -.0015), flat_d])
    x = np.concatenate([np.repeat(u[None], 6, 0), flat_u])
    border = [np.column_stack([flat_u[:, k], flat_d[:, k]]) for k in (0, -1)]+[np.column_stack([flat_u[-1], flat_d[-1]])]
    hem = np.concatenate([np.full(6*len(cols), .08), away_from(np.column_stack([flat_u.ravel(), flat_d.ravel()]), border)])
    seam = np.concatenate([np.repeat(heights*.03, len(cols)), np.full((rows+1)*len(cols), .08)])
    # On the shoulders the collar goes with the cloth beneath it, at the neck with the seam.
    tri, share, d, _ = lies.under(fall.reshape(-1, 3), .3)
    below = (lies.w[lies.t[tri]]*share[..., None]).sum(1).reshape(rows, -1, 27)
    below = smoothed(smoothed(below, 2).swapaxes(0, 1), 3).swapaxes(0, 1)
    k = smooth(0, .40, drop)[:, None, None]
    wf = joints[cols]*(1-k)+below*k
    ww = np.concatenate([np.repeat(joints[cols][None], 6, 0), wf]).reshape(-1, 27)
    top = part('collar', 'stripes', p_, n_, t_, np.column_stack([x.ravel(), y.ravel()]), ww, hem, seam, CUT['ground'])
    outer = np.arange(len(p_)) >= 6*len(cols)
    top['side'][~outer] = 3
    parts = [rimmed(top, .0017, 'all', where=outer, side=2)]
    # The outside of the stand, with its two rounded ends.
    g = stand+out*.0009
    p_, n_, t_ = net(g, out)
    q = np.column_stack([np.tile(s-total/2, 5), np.repeat(heights*.03, count)])
    st = part('collar', 'stripes', p_, n_, t_, q, np.tile(joints, (5, 1)), hem=np.tile(np.minimum(s, total-s), 5), seam=np.repeat(heights*.03, count), tone=CUT['ground'])
    st['side'][:] = 3
    parts.append(rimmed(st, .0016, where=(np.tile(np.minimum(s, total-s), 5) < .02) & (np.repeat(heights, count) > .1) | (np.tile(np.minimum(s, total-s), 5) < .001)))
    ends = [(stand[2, 1], out[1], rise[1], joints[1], side[0]), (stand[2, -2], out[-2], rise[-2], joints[-2], side[-1])]
    return joined(parts), ends


def bent(person, m, skin, joints, middle, count=5):
    """The arm as a stiff ring with these joints sees it, in the moments when it lies most differently in the ring."""
    a, b, f = skin
    whole = lambda x: np.vstack([np.einsum('i,ijk->jk', joints, np.asarray(x)[:, :3, :4]), [0, 0, 0, 1]])
    here = person.skinned(m, b, a)
    near = ((here-middle)**2).sum(1) < .09**2
    found = []
    for _, x in moments(person):
        back = whole(m)@np.linalg.inv(whole(x))
        q = person.skinned(x, b, a)@back[:3, :3].T+back[:3, 3]
        found.append((np.linalg.norm(q[near]-here[near], axis=1).mean(), q))
    return [Solid(q, f) for _, q in sorted(found, key=lambda x: -x[0])[:count]]


def ringed(shirt, p, w, cap, skin, bends, most=.014):
    """The end of each sleeve, where it is rolled: an even ring with room for the arm. A roll is stiff, so the whole
    ring has the same joints all the way round, those of the arm just above the elbow. An elbow that bends needs more
    room in it, up to `most`. Also says which points it holds."""
    c = CUT['shirt']
    p, w, held = p.copy(), w.copy(), np.zeros(len(p))
    n = surface_normals(p, shirt.t)
    turn_ = np.linspace(-1, 1, 49)
    vs = np.linspace(c['long']-.135, c['long'], 19)
    wide = lambda v: c['sleeve']+(c['end']-c['sleeve'])*(v-cap)/(c['long']-cap)
    for side in 'lr':
        laid = Laid(shirt, p, n, w, 'sleeve_'+side)
        base = [laid(np.column_stack([turn_*wide(v), np.full(49, v)])) for v in vs]
        g = np.array([b[0] for b in base])[:, :-1]
        joints = laid(np.column_stack([turn_[:-1]*wide(c['long']-.032), np.full(48, c['long']-.032)]))[2].mean(0)

        def even(g):
            g = (np.roll(g, 1, 1)+2*g+np.roll(g, -1, 1))/4
            g[1:-1] = (g[:-2]+2*g[1:-1]+g[2:])/4
            return g

        def clear(g, solid, room):
            q = g.reshape(-1, 3)
            high, _, _, m = beneath(q, solid, .03)
            return (q+m*np.maximum(room-high, 0)[:, None]*(high < 1)[:, None]).reshape(g.shape)
        for i in range(10):
            g = clear(even(g), skin, .0062)
        calm = g.copy()
        out = unit(g-g.mean(1, keepdims=True))
        for i in range(8):
            more = np.zeros(g.shape[:2])
            for solid in bends(joints, g.mean((0, 1))):
                more = np.maximum(more, ((clear(g, solid, .0040)-g)*out).sum(2))
            wide_ = np.clip(((g-calm)*out).sum(2)+more, 0, most)[..., None]
            g = calm+out*np.maximum(even(even(wide_)), wide_*.85)
        print('  sleeve %s: room for the bent elbow, most %.1f mm' % (side, ((g-calm)*out).sum(2).max()*1000), flush=True)
        g = np.concatenate([g, g[:, :1]], 1)
        q, own = laid.q, shirt.of('sleeve_'+side)
        a = np.clip((q[:, 0]/wide(q[:, 1])+1)*24, 0, 47.999)
        b = np.clip((q[:, 1]-vs[0])/(vs[1]-vs[0]), 0, 17.999)
        i, j = b.astype(int), a.astype(int)
        a, b = (a-j)[:, None], (b-i)[:, None]
        form = (g[i, j]*(1-a)+g[i, j+1]*a)*(1-b)+(g[i+1, j]*(1-a)+g[i+1, j+1]*a)*b
        k = smooth(c['long']-.128, c['long']-.066, q[:, 1])
        p[own] += (form-p[own])*k[:, None]
        held[own] = k
        k = smooth(c['long']-.150, c['long']-.062, q[:, 1])[:, None]
        w[own] = w[own]*(1-k)+joints*k
    return p, w, held


def rolled(laid, cap, n, seed):
    """The turned-up end of a sleeve: two turns, one over the other, neither of them quite even."""
    c = CUT['shirt']
    rng = np.random.default_rng(seed)
    turn_ = np.linspace(-1, 1, 45)
    a = turn_*np.pi

    def wave(size, most=4):
        k = np.arange(1, most+1)
        s, d = rng.normal(0, 1, (2, most))/k**.7
        v = np.cos(np.outer(a, k))@s+np.sin(np.outer(a, k))@d
        return size*v/abs(v).max()
    vs = np.linspace(c['long']-.066, c['long']+.006, 15)
    wide = lambda v: c['sleeve']+(c['end']-c['sleeve'])*(v-cap)/(c['long']-cap)
    base = [laid(np.column_stack([turn_*wide(v), np.full(45, v)])) for v in vs]
    calm, joints = np.array([b[0] for b in base]), np.array([b[2] for b in base])
    calm[:, -1], joints[:, -1] = calm[:, 0], joints[:, 0]
    out = net(calm, np.array([b[1] for b in base]))[1].reshape(calm.shape)

    def on(v, lift):
        k = np.clip((v-vs[0])/(vs[1]-vs[0]), 0, 13.999)
        i, k = k.astype(int), (k % 1)[:, None]
        j = np.arange(45)
        g = lambda a: a[i, j]*(1-k)+a[i+1, j]*k
        return g(calm)+unit(g(out))*np.reshape(lift, (-1, 1)), g(joints), unit(g(out))
    parts = []
    k1, k2 = rng.uniform(0, 6, 2)
    uneven = wave(.0006)+.0006
    for i, (top, low, lift, thick) in enumerate(((.057, .0025, .0024, .0013), (.045, -.0045, .0053, .0018))):
        up, down = c['long']-top+wave(.0032), c['long']+low+wave(.0030, 3)
        rows = [(0., -.75), (0., 0.), (.05, .35), (.25, .5), (.50, .5), (.75, .45), (.93, .3), (1., -.35), (.985, -1.), (.90, -2), (.55, -2)]
        g, st, w, hem, away = [], [], [], [], []
        for f, h in rows:
            v = up+(down-up)*f
            # Small slanting folds where the roll is twisted a little: the same in both turns, so that they lie close,
            # and none at the upper edge, which lies against the sleeve.
            y = np.clip((v-c['long']+.060)/.062, 0, 1)
            fold = (.0008*np.sin(3*a+y*3.2+k1)+.0005*np.sin(7*a-y*2.6+k2)+.0013)*np.sin(y*np.pi)
            inside = h == -2
            p, ww, o = on(v, np.full(45, -.0012-.0004*i) if inside else lift+uneven*smooth(0, .3, f)+thick*h+fold)
            g.append(p)
            w.append(ww)
            away.append(-o if inside else o)
            st.append(np.column_stack([-turn_*wide(v)+.004*i, -v+.11*i]))
            hem.append(np.full(45, f*(down-up).mean()) if i and not inside else np.full(45, .08))
        g = np.array(g)
        g[:, -1] = g[:, 0]
        p, nn, t = net(g, np.array(away)*np.array([0, 0, 1, 1, 1, 1, 1, 0, 0, 1, 1.])[:, None, None])
        x = part('rolls', 'stripes', p, nn, t, np.concatenate(st), np.concatenate(w), hem=np.concatenate(hem), tone=np.array(CUT['ground'])*(.99 if i else .97))
        x['side'] = np.repeat([0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0], 45)*(1+3*i)
        parts.append(x)
    return joined(parts)


def placket(laid, c):
    """The strip with the buttonholes, on her right front from the neck down."""
    lap = c['lap']
    top = max(v for x, v in laid.q[np.abs(laid.q[:, 0]-lap) < 1e-6] if v < c['front']+.01)
    xs = np.array([-lap, -lap+.0052, 0, lap-.0052, lap])
    vs = np.arange(top+.0005, c['opening']+.30, .0085)
    q = np.array([[x, max(v, c['front']+.0005)] for v in vs for x in xs])
    p, n, w = laid(q, .0021)
    p, nn, t = net(smoothed(p.reshape(len(vs), 5, 3), 3), n.reshape(len(vs), 5, 3))
    a = part('placket', 'stripes', p, nn, t, np.column_stack([q[:, 0]+.00725, q[:, 1]]), w, hem=np.repeat((lap-abs(xs))[None], len(vs), 0).ravel(), tone=CUT['ground'])
    parts = [rimmed(a, .0013)]
    extra = []
    for v in np.arange(c['opening']+.004, vs[-1], .082):
        (at, low), (o, _), (j, _) = laid([[0, v], [0, v+.004]], .0025)
        extra.append(button(at, o, unit(at-low), .0056, (.60, .60, .585), j))
    return joined(parts), joined(extra)


def bow(knot, out, down, w, lies, tone, wide, joints):
    """The knot behind, two loops and two ends that hang down on what is beneath them."""
    side = unit(np.cross(down, out))
    parts = []

    def on(q, lift, rounds=3):
        q = np.array(q)
        for i, v in enumerate(q):
            h = lies.tree.ray_cast(Vector(v+out*.12), Vector(-out), .4)[0]
            deep = -(Vector(v)-h).dot(Vector(out)) if h is not None else -lift[i]
            q[i] = v+out*(deep+lift[i])
        return smoothed(q, rounds)
    # The ends first: they lie beneath the loops.
    for s, long, lean, k in ((-1, .125, .22, 1.3), (1, .150, .13, 4.1)):
        u = np.linspace(0, 1, 26)
        q = knot+side*(s*(lean*long*u**.8+.004*np.sin(u*6+k)))[:, None]+down*(long*u)[:, None]
        q = on(q, .0068+.004*np.sin(u*np.pi)+.002*np.sin(u*9+k))
        turn_ = s*(.30*np.sin(u*3.2+k)+.25*u)
        n = out*np.cos(turn_)[:, None]+side*np.sin(turn_)[:, None]
        k = smooth(.0, .25, u)[:, None]
        parts.append(ribbon('bow', q, n, wide, .0022, w*(1-k)+joints(q)*k, tone, free=(False, True)))
    for s, long, lean in ((1, .080, .50), (-1, .070, .66)):
        # A loop goes out, turns round at its end and comes back in front of itself.
        u = np.linspace(0, 1, 30)
        a = u*2*np.pi
        x, open_ = long*(1-np.cos(a))/2, .0190*np.sin(a)*np.sin(u*np.pi)**.4
        d = unit(side*s*math.cos(lean)+down*math.sin(lean))
        q = knot+d*x[:, None]+out*(.0115-open_+.008*x/long)[:, None]+down*(.018*(x/long)**2)[:, None]
        for i, v in enumerate(q):
            h = lies.tree.ray_cast(Vector(v+out*.12), Vector(-out), .4)[0]
            q[i] = v+out*max(0, .0100-(Vector(v)-h).dot(Vector(out)) if h is not None else 0)
        q = smoothed(q, 1)
        across = unit(np.cross(out, d))*s
        across = np.tile(across, (30, 1))+out*(.22*np.sin(u*np.pi))[:, None]
        n = np.cross(across, unit(np.gradient(q, axis=0)))
        # Drawn together at the knot.
        x = ribbon('bow', q, n, wide, .0022, w, tone, side=unit(across))
        pinch = np.repeat(np.interp(np.minimum(u, 1-u), [0, .14], [.45, 1]), 8)
        mid = np.repeat(q, 8, 0)
        x['p'] = mid+(x['p']-mid)*pinch[:, None]
        x['n'] = even_normals(x['p'], x['t'])
        parts.append(x)
    # The knot itself, a short wide band round the middle.
    a = np.linspace(-1.9, 1.9, 13)
    q = knot+out*(.0065+.0085*np.cos(a))[:, None]+down*(.0125*np.sin(a))[:, None]
    n = out*np.cos(a)[:, None]+down*np.sin(a)[:, None]
    x = ribbon('bow', q, n, .021, .003, w, tone)
    parts.append(x)
    return joined(parts)


def pocket(laid, c):
    """A wide pocket on the front, held by a bar at each corner, a little open, with a tea towel in it."""
    x0, half, top, deep, r = c['pocket']
    v = np.r_[np.linspace(0, 1, 9), .94, .975]
    v = np.sort(v)
    u = np.linspace(-1, 1, 23)
    drop = deep*v
    low = np.maximum(drop-(deep-r), 0)
    wide = half-r+np.sqrt(np.maximum(r*r-low*low, 0))
    sag = .006*(1-u**2)*(1-v[:, None])**2
    q = np.stack([x0+u*wide[:, None], top+drop[:, None]+sag], -1).reshape(-1, 2)
    gape = .0125*(1-abs(u)**3)*(1-.25*np.sin(u*2.2))*(1-v[:, None])**1.6
    lift = .0017+.0016*np.sin(np.arccos(np.clip(abs(u), 0, 1)))*np.sin(np.pi*np.minimum(1, v+.15))[:, None]+gape
    p, n, w = laid(q, lift.ravel())
    p, nn, t = net(p.reshape(len(v), len(u), 3), n.reshape(len(v), len(u), 3))
    g = q.reshape(len(v), len(u), 2)
    sewn_ = [np.concatenate([g[:, 0], g[-1, 1:-1], g[::-1, -1]])]
    hem, seam = away_from(q, [g[0]]), away_from(q, sewn_)
    tone = worn(CUT['apron'], q, np.minimum(hem, seam), 5)
    a = rimmed(part('pocket', 'apron', p, nn, t, q, w, hem, seam, tone), .0013)
    out = [a]
    for s in (-1, 1):
        at, o, j = laid([[x0+s*(half-.0035), top+.004]], .0034)
        low = laid([[x0+s*(half-.0035), top+.012]], .0034)[0]
        out.append(bar(at[0], unit(low[0]-at[0]), o[0], .012, .0030, .0010, np.array(CUT['apron'])*2.2+.012, j[0], 'pocket'))
    return out


def towel(laid, c):
    """A tea towel, folded and pushed into the pocket. Its folds stand out of the mouth, softly."""
    x0, half, top, _, _ = c['pocket']
    a, b = x0-half*.72, x0-half*.12
    u = np.array([0, .03, .10, .155, .165, .205, .215, .245, .255, .295, .305, .45, .62, .80, .94, 1])
    red = ((u > .16) & (u < .21)) | ((u > .25) & (u < .30))
    parts = []
    # Three layers, each a fold with a round back. Where a layer is inside the pocket it lies behind its cloth.
    for lift, high, lean, shift, th in ((.0034, .031, .011, .004, .0028), (.0062, .024, -.007, -.002, .0028), (.0084, .014, .009, .009, .0020)):
        rows = [(-.022, .0), (-.004, .0), (.40, -.05), (.80, .05), (.97, .30), (1., .55), (.90, .90), (.45, 1.05), (-.004, 1.)]
        g, st = [], []
        for f, k in rows:
            rise = (high+lean*(u-.5)+.0022*np.sin(u*8+lift*900)-.007*(abs(2*u-1)**6))*max(f, 0)
            v = top+.005-rise-min(f, 0)
            q = np.column_stack([a+shift+(b-a)*u+.004*max(f, 0)*(u-.5), v])
            away = lift+th*(1-k)*(1-.5*abs(2*u-1)**6)+.0022*np.sin(u*5+lift*700)*max(f, 0)
            p, _, w = laid(q, away)
            g.append(p)
            st.append(q)
        n = laid([[(a+b)/2, top]])[1][0]
        p, nn, t = net(np.array(g), n*np.array([1, 1, 1, 1, .5, 0, -.5, -1, -1])[:, None, None])
        tone = np.tile(np.where(red[:, None], (.33, .060, .055), (.56, .545, .50)), (9, 1))
        parts.append(rimmed(part('towel', 'tape', p, nn, t, np.concatenate(st), np.tile(w, (9, 1)), tone=tone), .0009))
    return joined(parts)


def four(w):
    """At most four joints for each point."""
    w = w.copy()
    np.put_along_axis(w, np.argsort(w, 1)[:, :-4], 0, 1)
    return w/w.sum(1, keepdims=True)


def follows(solid, w, q, reach=.3):
    """The joints of the nearest place on something."""
    tri, share, _, _ = solid.under(q, reach)
    return (w[solid.t[tri]]*share[..., None]).sum(1)


def turned_right(sewn, p, over):
    """Each piece shows its good side: away from what it lies on."""
    for i in range(len(sewn.pieces)):
        on = sewn.piece == i
        q = p[sewn.t[on]]
        tri, _, _, _ = over.under(q.mean(1), .6)
        n = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0])
        if (n*over.n[over.t[tri][:, 0]]).sum() < 0:
            sewn.t[on] = sewn.t[on][:, ::-1]
            sewn.corner[on] = sewn.corner[on][:, ::-1]


def calmed(p, t, rounds=3, much=1.):
    """Takes the unevenness of the net out of cloth without making it smaller. Inside the cloth points move only
    out and in, never along it, or the pattern would go askew. Edges are evened along themselves."""
    once = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    e, c = np.unique(once, axis=0, return_counts=True)
    b = e[c == 1]
    rim = np.bincount(b.ravel(), minlength=len(p)) == 2
    n, m = (np.maximum(np.bincount(x.ravel(), minlength=len(p)), 1)[:, None] for x in (e, b))

    def mean(q, e, n):
        total = np.zeros_like(q)
        for i, j in ((0, 1), (1, 0)):
            for x in range(3):
                total[:, x] += np.bincount(e[:, i], q[e[:, j], x], len(q))
        return total/n
    free = np.bincount(b.ravel(), minlength=len(p)) == 0
    for _ in range(rounds):
        for a in (.5, -.52):
            up = surface_normals(p, t)
            inside = ((mean(p, e, n)-p)*up).sum(1, keepdims=True)*up*free[:, None]
            p = p+(inside+(mean(p, b, m)-p)*rim[:, None])*a*much
    return p


def straightened(shirt, p):
    """A placket is stiffened: both its edges, and the open edges above the first button, are even curves."""
    lap, opening = CUT['shirt']['lap'], CUT['shirt']['opening']
    move = np.zeros_like(p)
    pieces = {x.name: x for x in shirt.pieces}
    down = lambda n: shirt.seams['fly_'+n][0][::-1]
    for ids, x, on in ((np.concatenate([down('r'), shirt.seams['middle'][0][1:]]), lap, 'rl'), (down('l'), -lap, 'l')):
        high = opening-(len(down('r'))-1)*(opening-CUT['shirt']['front'])/(len(down('r'))-1)
        v = np.r_[np.linspace(high, opening, len(down('r'))), np.linspace(opening, CUT['shirt']['length'][0], len(ids)-len(down('r'))+1)[1:]]
        line = p[ids]
        change = smoothed(line, 40)-line
        for n in on:
            q = pieces['front_'+n].q
            near = 1-smooth(.0, .034, abs(q[:, 0]-x))
            if n == 'l':
                near = near*(q[:, 1] > opening-1e-6 if x > 0 else q[:, 1] < opening+.03)
            d = np.column_stack([np.interp(q[:, 1], v, c) for c in change.T])*near[:, None]
            own = shirt.of('front_'+n)
            big = np.linalg.norm(d, axis=1) > np.linalg.norm(move[own], axis=1)
            move[own[big]] = d[big]
    return p+move


def pressed(p, line, out, half, room=.0032):
    """Cloth under a band gives way: it lies just beneath it and rises again beside it."""
    k = KDTree(len(line))
    for i, v in enumerate(line):
        k.insert(v, i)
    k.balance()
    along = unit(np.gradient(line, axis=0))
    side = unit(np.cross(along, out))
    p = p.copy()
    for i, v in enumerate(p.tolist()):
        _, j, far = k.find(v)
        if far > .06 or j in (0, len(line)-1):
            continue
        d = p[i]-line[j]
        d = d-along[j]*(d@along[j])
        x, h = abs(d@side[j]), d@out[j]
        limit = -room+max(0, x-half-.003)*1.1
        if -.03 < h > limit and h < .03:
            p[i] += out[j]*(limit-h)
    return p


def unstretched(st, shapes, t, most=1.18, around=8, rounds=40):
    """Places on the pattern, moved where the cloth is wider on the body than it was cut. At the armholes the shirt
    gives way to the shoulder, and its stripes would grow broad and jagged there. Seams are free to move along;
    everything `around` rings away stays. `shapes` are the points in several poses."""
    corners = np.array([[1, 2], [2, 0], [0, 1]])
    long = np.mean([np.linalg.norm(q[t[:, corners[:, 1]]]-q[t[:, corners[:, 0]]], axis=2) for q in shapes], 0)
    a, b, c = long.T
    x = (c*c+b*b-a*a)/(2*np.maximum(c, 1e-9))
    flat = np.stack([np.zeros((len(t), 2)), np.column_stack([c, 0*c]), np.column_stack([x, np.sqrt(np.maximum(b*b-x*x, 1e-12))])], 1)
    # How the corners of a triangle make up the slope of anything over it.
    d = np.stack([flat[:, 1]-flat[:, 0], flat[:, 2]-flat[:, 0]], 2)
    area = np.linalg.det(d)/2
    good = area > 1e-8
    inverse = np.linalg.inv(np.where(good[:, None, None], d, np.eye(2)))
    slope = np.concatenate([-inverse.sum(1, keepdims=True), inverse], 1)
    turn = np.einsum('tka,tkb->tab', st[t], slope)
    loose = good & (np.linalg.svd(turn, compute_uv=False)[:, 1] < 1/most)
    free = np.zeros(len(st), bool)
    free[t[loose]] = True
    for _ in range(around):
        free[t[free[t].any(1)]] = True
    mine = good & free[t].any(1)
    held = np.zeros(len(st), bool)
    held[t[mine]] = True
    held &= ~free
    # What has nothing to hold on to stays as it is.
    tied = held.copy()
    for _ in range(400):
        more = tied[t[mine]].any(1)
        before = tied.sum()
        tied[t[mine][more]] = True
        if tied.sum() == before:
            break
    free &= tied
    mine &= free[t].any(1)
    k, g, area = t[mine], slope[mine], area[mine]
    number = np.full(len(st), -1)
    number[free] = np.arange(free.sum())
    pull = np.einsum('tka,tla,t->tkl', g, g, area)
    big = np.zeros((free.sum(), free.sum()))
    i, j = np.broadcast_to(k[:, :, None], pull.shape), np.broadcast_to(k[:, None, :], pull.shape)
    both = free[i] & free[j]
    np.add.at(big, (number[i[both]], number[j[both]]), pull[both])
    big[np.diag_indices(len(big))] += 1e-12
    solver, out = np.linalg.inv(big), st.astype(float).copy()
    fixed = np.where(free[:, None], 0, out)
    side = np.zeros((len(st), 2))
    np.add.at(side, k, -np.einsum('tkl,tlb->tkb', pull, fixed[k]))
    for _ in range(rounds):
        u, _, v = np.linalg.svd(np.einsum('tka,tkb->tab', out[k], g))
        right = side.copy()
        np.add.at(right, k, np.einsum('tab,tkb,t->tka', u@v, g, area))
        out[free] = solver@right[free]
    print('  stripes: %d places moved, by %.1f mm at most' % (free.sum(), 1000*np.linalg.norm(out-st, axis=1).max()))
    return out


def moments(person, count=8):
    """Moments spread over each act, and the one where a hand is highest: (what, pose)."""
    out = []
    for where, act in ACTS[person.name]:
        a = json.loads((stage/where/'Acts.json').read_text())
        long = (a['acts'][act]['count']-1)/a['rate']
        some = [(f'{where} {act} {s:.1f}', person.moment(act, s, where)) for s in np.arange(0, long, .2)]
        hand = [max((m[person.B['hand_'+n]]@np.r_[person.joints['hand_'+n], 1])[2] for n in 'lr') for _, m in some]
        out += [some[round(i)] for i in np.linspace(0, len(some)-1, count)]+[some[int(np.argmax(hand))]]
    return out


def drawn(person, fig):
    """The skin that the game draws, at rest: head and throat, arms and hands."""
    f = person.folder/'figure.npz'
    if not f.exists():
        return [(fig['bare'], fig['w'], fig['seen'])]
    d = np.load(f)
    return [(d[x+'_p'].astype(float), d[x+'_w'].astype(float), d[x+'_t']) for x in ('arms', 'head')]


def beneath(q, solid, reach):
    """How far points stand out of a surface near them, and where on it. What lies beside its edge has no height."""
    tri, share, far, at = solid.under(q, reach)
    n = unit((solid.n[solid.t[tri]]*share[..., None]).sum(1))
    d = q-at
    high = (d*n).sum(1)
    ok = (far < reach) & (np.linalg.norm(d-n*high[:, None], axis=1) < .35*far+.0008)
    return np.where(ok, high, 9.), tri, share, n


def roomy(person, p, t, w, m, inner, poses, room, alike=.45, only=None, rounds=4, most=.007, reach=.025):
    """Lets a garment out where in some pose it would come closer than `room` to what is beneath it. `alike` is how much
    of their joints two places must share to be compared, so that a sleeve is not measured against the waist."""
    w = four(w)
    rest = person.back(p, w, m)
    given = np.zeros((len(p), 1))
    who = np.arange(len(p)) if only is None else only
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    for turn_ in range(rounds):
        push = np.zeros(len(p))
        for x in poses:
            q = person.skinned(x, w, rest)
            up = surface_normals(q, t)
            for a, b, f in inner:
                s = Solid(person.skinned(x, b, a), f)
                near = who[(q[who] > s.p.min(0)-.02).all(1) & (q[who] < s.p.max(0)+.02).all(1)]
                high, tri, share, n = beneath(q[near], s, reach)
                short = np.where(high < room, room-high, 0)
                if alike:
                    short *= np.minimum((b[f[tri]]*share[..., None]).sum(1), w[near]).sum(1) > alike
                np.maximum.at(push, near, np.minimum(short/np.maximum((n*up[near]).sum(1), .5), .02))
        print('  makes room at %d points, most %.1f mm' % ((push > .0003).sum(), push.max()*1000), flush=True)
        if push.max() < .0004:
            break
        # The places round about come along, so that no bump is left.
        wide = push[:, None]
        for _ in range(6):
            wide = np.maximum(wide, person.relax(e, wide, 1)*.97)
        wide = np.minimum(wide, most-given)
        given += wide
        rest = rest+surface_normals(rest, t)*wide
    return person.skinned(m, w, rest)


def dressing():
    """Everything that the steps before have made, in the pose it was made in."""
    person = tailor(NAME)
    fig = figure(person)
    d = np.load(trials/'apron.npz')
    m = between(person, d['world'], d['world'], 1)
    skin = person.skinned(m, fig['w'], fig['p'])
    pattern, form = shirt_pattern(float(np.load(trials/'shirt.npz')['step']))
    shirt = Sewn(pattern, placed(person, Solid(fig['p'], fig['t']), pattern, form))
    outward(shirt, person)
    pieces = apron_pattern(float(d['step']), d['straps'], d['ties'])
    a = Sewn(pieces, [lambda q: np.column_stack([q, 0*q[:, 0]])]*5)
    turned_right(a, d['p'], Solid(d['shirt'], shirt.t))
    return person, fig, m, skin, shirt, form, d['shirt'], a, d['p']


def sew():
    """Everything that a needle does, and the way back to the rest pose: cloth.npz."""
    clock = time.time()
    c, ca = CUT['shirt'], CUT['apron_']
    person, fig, m, skin, shirt, form, ps, ap, pa = dressing()
    ps, pa = calmed(ps, shirt.t), calmed(pa, ap.t, 4)
    even = np.zeros(len(ps))
    for x in ('front_l', 'front_r'):
        q = shirt.pieces[[y.name for y in shirt.pieces].index(x)].q
        even[shirt.of(x)] = 1-smooth(.022, .060, abs(q[:, 0]))
    ps = straightened(shirt, calmed(ps, shirt.t, 24, even[:, None]))
    B = person.B
    poses = [x for _, x in moments(person, 5)]
    names = np.array([x.name for x in shirt.pieces])
    edges = lambda t: np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    trunk = Solid(skin, fig['t'][fig['arm'][fig['t']].min(1) < .62])

    # The shirt goes with the skin beneath it, softly.
    sleeves = np.unique(shirt.t[np.char.startswith(names[shirt.piece], 'sleeve')])
    ws = follows(trunk, fig['w'], ps)
    own = drawn(person, fig)[0]
    ws[sleeves] = follows(Solid(person.skinned(m, own[1], own[0]), own[2]), own[1], ps[sleeves])
    # The apron goes with the trunk. Below the waist it follows the legs only in part, as something that hangs.
    wa = follows(trunk, fig['w'], pa)
    wa[:, limbs(person)] = 0
    for n in 'lr':
        wa[:, B['chest']] += wa[:, B['clavicle_'+n]]*.7
        wa[:, B['clavicle_'+n]] *= .3
    for s in 'lr':
        legs = [B[x+'_'+s] for x in ('thigh', 'calf', 'foot', 'toes') if x+'_'+s in B]
        low = wa[:, legs].sum(1)
        wa[:, legs] = 0
        wa[:, legs[0]] = low*.75
        wa[:, B['pelvis']] += low*.25
    wa /= np.maximum(wa.sum(1, keepdims=True), 1e-9)
    wa = person.relax(edges(ap.t), wa, 40)
    wa /= wa.sum(1, keepdims=True)
    # On the arm it bends exactly where the arm does, and the change to the trunk is soft.
    q, on_arm = person.relax(edges(shirt.t), ws, 10), np.zeros((len(ps), 1))
    near = smooth(1.16, 1.26, ps[:, 2:])
    q = q*(1-near)+person.relax(edges(shirt.t), ws, 3)*near
    on_arm[sleeves] = 1
    on_arm = person.relax(edges(shirt.t), on_arm, 10)*(on_arm > 0)
    k = smooth(.45, .95, on_arm)
    ws = person.relax(edges(shirt.t), ws, 2)*k+q*(1-k)
    ws /= ws.sum(1, keepdims=True)
    bare = drawn(person, fig)
    posed_skin = [Solid(person.skinned(m, b, a), f) for a, b, f in bare]
    ps, ws, ring = ringed(shirt, ps, ws, form['cap'], posed_skin[0], lambda joints, middle: bent(person, m, bare[0], joints, middle))
    # Straps and ties hang on spine and chest: nothing of the arms, little of the shoulders. The shirt that they press
    # down goes with them.
    main = [x.name for x in ap.pieces].index('apron')
    sheet = ap.pieces[main]
    strap, tie = ca['strap'], ca['tie']
    green = np.array(CUT['apron'])
    calm_a = surface_normals(pa, ap.t)
    trunk_shirt = Solid(ps, shirt.t[~np.char.startswith(names[shirt.piece], 'sleeve')])

    def hung(q, rounds=3):
        w = follows(trunk_shirt, ws, q)
        w[:, limbs(person)] = 0
        # Only on top of the shoulder does it rise with it.
        k = .25+.75*smooth(1.24, 1.33, q[:, 2])
        for s in 'lr':
            w[:, B['chest']] += w[:, B['clavicle_'+s]]*(1-k)
            w[:, B['clavicle_'+s]] *= k
        return smoothed(w/w.sum(1, keepdims=True), rounds)
    loose, under_ = [], [np.zeros(len(ps)), np.zeros((len(ps), 27))]
    for n in ('strap_l', 'strap_r', 'tie_l', 'tie_r'):
        laid = Laid(ap, pa, calm_a, wa, n)
        long_ = laid.q[:, 1 if n[0] == 's' else 0].max()
        x = np.linspace(.004, long_-.002, 74 if n[0] == 's' else 18)
        some = [laid(np.column_stack([np.full(len(x), y), x] if n[0] == 's' else [x, np.full(len(x), y)])) for y in (-.007, 0, .007)]
        q, o = np.mean([v[0] for v in some], 0), unit(np.mean([v[1] for v in some], 0))
        q = q-o*.0006
        w = hung(q)
        # Over the shoulder there is room for the shirt between the strap and the skin, whatever the arms do.
        lift, at_rest = np.zeros(len(q)), person.back(q, four(w), m)
        for x in [m]+poses:
            for a, b, f in bare:
                a = person.skinned(x, b, a)
                high = beneath(person.skinned(x, four(w), at_rest), Solid(a, f), .03)[0]
                lift = np.maximum(lift, np.where(high < 1, .0066-high, 0))
        lift = np.minimum(lift, .0065)
        lift = smoothed(np.maximum.reduce([np.roll(lift, i) for i in (-2, -1, 0, 1, 2)])[:, None], 5)[:, 0]
        q = q+o*lift[:, None]
        half = (strap if n[0] == 's' else tie)/2
        tree_ = KDTree(len(q))
        for i, v in enumerate(q):
            tree_.insert(v, i)
        tree_.balance()
        for i, v in enumerate(ps.tolist()):
            _, k, far = tree_.find(v)
            near = 1-smooth(half+.004, half+.018, far)
            if near > under_[0][i]:
                under_[0][i], under_[1][i] = near, w[k]
        loose.append((n, q, o))
    sleeve_part = np.zeros((len(ps), 1))
    sleeve_part[sleeves] = 1
    k = under_[0][:, None]*(1-smooth(.0, .6, person.relax(edges(shirt.t), sleeve_part, 6)))
    ws = ws*(1-k)+under_[1]*k
    # Without sudden changes, but for the rolls, which stay rings.
    ws = np.where(ring[:, None] > .5, ws, person.relax(edges(shirt.t), ws, 1))

    # Room for the skin in all that she does.
    ps = roomy(person, ps, shirt.t, ws, m, bare, poses, .0032, only=np.flatnonzero(ring < .01))
    # Between the free sleeve and the stiff ring the crook of a bent elbow swells most.
    ps = roomy(person, ps, shirt.t, ws, m, bare[:1], [x for _, x in moments(person)], .0034, alike=.2, only=np.flatnonzero((ring > .001) & (ring < .97)), rounds=6, most=.014, reach=.03)
    dark = np.load(trials/'trousers.npz')
    v = dark['trousers_v'].astype(float)
    wd = np.zeros((len(v), 27))
    np.put_along_axis(wd, v[:, 20:24].astype(int), v[:, 24:28], 1)
    body_ = [(person.back(ps, four(ws), m), four(ws), shirt.t[~np.char.startswith(names[shirt.piece], 'sleeve')])]
    legs_ = [(v[:, :3], wd/wd.sum(1, keepdims=True), dark['trousers_t'])]
    own = np.unique(ap.t[ap.piece == main])
    pa = roomy(person, pa, ap.t, wa, m, body_, poses, .0034, alike=.3, only=own)
    # A knee that comes forward carries the apron before it.
    pa = roomy(person, pa, ap.t, wa, m, legs_, [x for _, x in moments(person)], .0050, alike=0, only=own[pa[own, 2] < .92], rounds=6, most=.022, reach=.045)
    na = surface_normals(pa, ap.t)

    laid_a = Laid(ap, pa, na, wa, 'apron')

    def ended(n, q, o):
        # Sewn to the bib in front, to the corner at the waist behind.
        s = 1 if n[-1] == 'l' else -1
        side = sides_of(sheet, ('end_' if n[0] == 's' else 'tied_')+n[-1])[0]
        mid, d = side.mean(0), unit(side[-1]-side[0])
        inward = np.array([-d[1], d[0]])
        inward *= np.sign((np.array([0, .4])-mid)@inward)
        if n[0] == 't':
            a, b, _ = laid_a(mid+inward*np.linspace(.020, .002, 4)[:, None], .0022)
            return smoothed(np.concatenate([a, q]), 5), unit(smoothed(np.concatenate([b, o]), 6))
        a, b, _ = laid_a(np.column_stack([np.full(5, s*(ca['bib']-strap/2-.0015)), np.linspace(.026, .003, 5)]), .0022)
        c_, d_, _ = laid_a(mid+inward*np.linspace(.002, .022, 4)[:, None], .0022)
        return smoothed(np.concatenate([a, q, c_]), 6), unit(smoothed(np.concatenate([b, o, d_]), 10))
    # The ends of straps and ties lie on the apron, as it is now.
    bands = [(n, *ended(n, q, o)) for n, q, o in loose]
    for q, o, wide in [(q, o, strap) for n, q, o in bands if n[0] == 's']+[(q, o, tie) for n, q, o in bands if n[0] == 't']:
        ps = pressed(ps, q, o, wide/2)
    # Where the shirt swells over the edge of a strap in some pose, the strap lies a little higher.
    faces = shirt.t[~np.char.startswith(names[shirt.piece], 'sleeve')]
    shirt_rest, w4 = person.back(ps, four(ws), m), four(ws)
    higher = []
    for n, q, o in bands:
        if n[0] == 's':
            side, w = unit(np.cross(unit(np.gradient(q, axis=0)), o)), four(hung(q))
            some = [(q+side*x, person.back(q+side*x, w, m)) for x in (-strap*.48, 0, strap*.48)]
            lift = np.zeros(len(q))
            for x in poses:
                over = Solid(person.skinned(x, w4, shirt_rest), faces)
                for _, r in some:
                    high = beneath(person.skinned(x, w, r), over, .02)[0]
                    lift = np.maximum(lift, np.where(high < 1, .0019-high, 0))
            lift = np.minimum(lift, .0045)*smooth(0, .06, np.minimum(np.arange(len(q)), np.arange(len(q))[::-1])*.0095)
            lift = np.maximum(lift, smoothed(np.maximum.reduce([np.roll(lift, i) for i in (-1, 0, 1)])[:, None], 3)[:, 0])
            q = q+o*lift[:, None]
        higher.append((n, q, o))
    bands = higher
    ns = surface_normals(ps, shirt.t)

    parts = []
    # ---- the shirt
    hem, seam = [], []
    good = dict(front=('armf_',), back=('side_', 'armb_'), yoke=('yoke', 'shoulder_', 'army_'), sleeve=())
    for x in shirt.pieces:
        kind = x.name.split('_')[0]
        hem.append(away_from(x.q, sides_of(x, 'hemf_l', 'hemf_r', 'hemb')))
        seam.append(away_from(x.q, sides_of(x, *[s if s == 'yoke' else s+n for s in good[kind] for n in 'lr'])))
    hem, seam = np.concatenate(hem), np.concatenate(seam)
    st = np.concatenate([x.st(x.q) for x in shirt.pieces])
    body = part('shirt', 'stripes', ps[shirt.index], ns[shirt.index], shirt.corner, st, ws[shirt.index], hem, seam, CUT['ground'])
    body['tone'] = worn(CUT['ground'], shirt.flat+shirt.first.searchsorted(np.arange(len(shirt.flat)), 'right')[:, None]*.7, np.minimum(hem, .08), 3, edge=.0, patch=.018)
    top = np.maximum(ns[shirt.index][:, 2], 0)[:, None]
    body['tone'] *= 1-top*[.0, .012, .035]
    # What lies under the apron, well inside its edges, is never seen, nor the sleeve inside its own roll.
    rim = away_from(sheet.q, [sheet.q[ids] for _, ids in sheet.sides])
    apron_tree = tree(laid_a.p, laid_a.t)

    def covered(p, n, margin, reach=.25):
        out = np.zeros(len(p), bool)
        for i, (v, d) in enumerate(zip(p.tolist(), n.tolist())):
            h, _, f, _ = apron_tree.ray_cast(Vector(v)-Vector(d)*.004, Vector(d), reach)
            out[i] = h is not None and rim[laid_a.t[f]].min() > margin
        return out
    hide = covered(ps, ns, .034)
    hide[sleeves] = False
    hide = hide[shirt.index]
    for n in 'lr':
        i = list(names).index('sleeve_'+n)
        hide[shirt.first[i]:shirt.first[i+1]] |= shirt.pieces[i].q[:, 1] > c['long']-.026
    body = kept(body, ~hide[body['t']].all(1))
    parts.append(rimmed(body, .0012, 'rim', where=body['hem'] < 1e-6))
    right = Laid(shirt, ps, ns, ws, 'front_r')
    strip, dots = placket(right, c)
    seen = ~covered(strip['p'], strip['n'], .034)
    parts.append(kept(strip, seen[strip['t']].any(1)))
    shows = ~covered(dots['p'], dots['n'], .020)
    parts.append(kept(dots, shows[dots['t']].any(1)))
    for i, n in enumerate('lr'):
        parts.append(rolled(Laid(shirt, ps, ns, ws, 'sleeve_'+n), form['cap'], n, 11+i))

    # ---- straps
    for n, q, o in [x for x in bands if x[0][0] == 's']:
        w = hung(q)
        # At its ends a strap goes with the apron it is sewn to.
        near = follows(Solid(laid_a.p, laid_a.t), laid_a.w, q)
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        k = smooth(.10, .02, np.minimum(far, far[-1]-far))[:, None]
        w = w*(1-k)+near*k
        tone = green*(1+.10*np.sin(np.repeat(far, 8)*23+len(parts))[:, None]*.6)
        x = ribbon('straps', q, o, strap, .0024, w, green, free=(True, True))
        x['tone'] = worn(green, x['st'], np.minimum(x['hem'], .08), 21+len(parts), edge=.45)
        parts.append(x)
    # ---- the ties and their bow
    ends = []
    for n, q, o in [x for x in bands if x[0][0] == 't']:
        w = hung(q)
        near = follows(Solid(laid_a.p, laid_a.t), laid_a.w, q)
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        k = smooth(.08, .02, far)[:, None]
        t_ = ribbon('ties', q, o, tie, .0022, w*(1-k)+near*k, green, free=(True, False))
        t_['tone'] = worn(green, t_['st'], np.minimum(t_['hem'], .08), 31+len(parts), edge=.45)
        parts.append(t_)
        ends.append((q[-1], o[-1]))
    knot, out = (ends[0][0]+ends[1][0])/2, unit((ends[0][1]+ends[1][1])*[1, 1, .2])
    down = unit(np.array([0, 0, -1.])+out*out[2])
    dark = dressed_solid(person, fig, m)
    lies = Solid(np.concatenate([ps, dark[0]]), np.concatenate([shirt.t, dark[1]+len(ps)]))
    x = bow(knot+out*.0045, out, down, hung(np.tile(knot, (3, 1)))[0], lies, green, tie, lambda q: follows(lies, np.concatenate([ws, wd/wd.sum(1, keepdims=True)]), q))
    x['tone'] = worn(green, x['st']+.3, np.minimum(x['hem'], .08), 41, edge=.45)
    parts.append(x)

    # ---- the apron
    q = sheet.q
    ids = ap.index[ap.first[main]:ap.first[main+1]]
    tone = worn(green, q, rim, 7, edge=.55, patch=.16)
    # Flour that was wiped off beside the pocket.
    for at, size, colour, much in ((np.array([.17, .33]), (.040, .070), (.30, .29, .27), .05),):
        e = np.exp(-(((q-at)/size)**2).sum(1)*(1+.5*np.sin(q@[90., 60.])))
        tone = tone*(1-e*much)[:, None]+np.array(colour)*(e*much)[:, None]
    a = part('apron', 'apron', pa[ids], na[ids], ap.corner[ap.piece == main]-ap.first[main], q, wa[ids], rim, tone=tone)
    parts.append(rimmed(a, .0022, 'rim'))
    parts += pocket(laid_a, ca)
    parts.append(towel(laid_a, ca))

    # ---- the collar lies on all of this
    straps_ = np.concatenate([x['p'] for x in parts if x['name'] == 'straps']), np.concatenate([x['t']+i*len(x['p']) for i, x in enumerate(x for x in parts if x['name'] == 'straps')])
    under = Solid(np.concatenate([ps, straps_[0]]), np.concatenate([shirt.t, straps_[1]+len(ps)]))
    under.w = np.concatenate([ws]+[x['w'] for x in parts if x['name'] == 'straps'])
    bare = Solid(person.skinned(m, fig['w'], fig['bare']), fig['t'])
    x, ends = collar(person, shirt, ps, ws, under, bare)
    parts.append(x)
    (at, o, up, w, along), (at_, o_, up_, w_, along_) = ends
    parts.append(button(at_+o_*.0014, o_, up_, .0050, (.60, .60, .585), w_))

    # ---- trousers and shoes
    d = np.load(trials/'trousers.npz')
    for name, kind in (('trousers', 'trousers'), ('shoes', 'leather')):
        v, t = d[name+'_v'].astype(float), d[name+'_t']
        w = np.zeros((len(v), 27))
        np.put_along_axis(w, v[:, 20:24].astype(int), v[:, 24:28], 1)
        w /= w.sum(1, keepdims=True)
        p = person.skinned(m, w, v[:, :3])
        n = even_normals(p, t)
        x = part(name, kind, p, n, t, v[:, 8:10], w, v[:, 19], tone=v[:, 16:19])
        if name == 'trousers':
            x['tone'] = worn(CUT['trousers'], v[:, 8:10], x['hem'], 51, edge=.25, patch=.10)
            shirt_tree = tree(ps, shirt.t)
            low = {i: ps[shirt.of(i)][:, 2].min() for i in ('back',)}['back']
            hide = covered(p, n, .11) | (p[:, 2] > low+.16)
            for i in np.flatnonzero(~hide & (p[:, 2] > low+.05)):
                hide[i] = shirt_tree.ray_cast(Vector(p[i]), Vector(n[i]), .15)[0] is not None
            x = kept(x, ~hide[t].all(1))
        parts.append(x)

    # One part for each name, back in the rest pose.
    order = list(dict.fromkeys(x['name'] for x in parts))
    out, total = {}, 0
    for i, name in enumerate(order):
        x = joined([y for y in parts if y['name'] == name])
        w = four(x['w'])
        blend = np.einsum('ij,jkl->ikl', w, m)[:, :3, :3]
        p, n = person.back(x['p'], w, m), unit(np.einsum('ikl,ik->il', blend, x['n']))
        assert np.isfinite(p).all() and np.isfinite(n).all(), name
        if name == 'shirt':
            x['st'] = unstretched(x['st'], [person.skinned(k, w, p) for _, k in moments(person, 3)], x['t'])
        for k, v in dict(p=p, n=n, w=w, t=x['t'], st=x['st'], hem=x['hem'], seam=x['seam'], tone=x['tone'], side=x['side'], kind=x['kind']).items():
            out[k+str(i)] = v.astype('f') if k not in ('t', 'kind') else np.array(v)
        total += len(x['t'])
        print('  %-9s %-9s %6d points %6d triangles' % (name, x['kind'], len(p), len(x['t'])))
    print('  all', total, 'triangles, %.0f s' % (time.time()-clock))
    # Skin so far inside that nobody sees it when she stands needs never be drawn. Then it cannot come through either.
    # A few places by the elbow come through when it bends. They go too, unless one can see them down the sleeve.
    made_ = [dict(name=n, **{k: out[k+str(i)] if k == 't' else out[k+str(i)].astype(float) for k in ('p', 'w', 't', 'side')}) for i, n in enumerate(order)]
    p, w, t = all_of(made_)
    bare = drawn(person, fig)
    never = well_inside(person, tree(person.skinned(m, w, p), t), bare, m, .035)
    shown = bare_places(person, made_, bare, moments(person), m, never)
    for i, x in enumerate(never):
        x[np.setdiff1d(np.concatenate([a[i] for _, a, _ in shown]), np.concatenate([b[i] for _, _, b in shown])).astype(int)] = True
    under_skin = dict(zip(('arms_under', 'head_under'), never))
    print('  skin that is never drawn:', {k: int(v.sum()) for k, v in under_skin.items()})
    np.savez(root/'work/near'/NAME/'cloth.npz', names=np.array(order), **under_skin, **out)


def wardrobe():
    """The finished clothes, as the game gets them."""
    d = np.load(root/'work/near'/NAME/'cloth.npz')
    return [dict(name=str(name), kind=str(d[f'kind{i}']), **{k: d[k+str(i)].astype(float) for k in FIELDS}, t=d[f't{i}']) for i, name in enumerate(d['names'])]


# ---------------------------------------------------------------- trousers and shoes

def trousers():
    """Trousers and shoes as Tools/Cast/cast.py makes them. They are seen from farther off, below the apron."""
    person = tailor(NAME)
    fig = figure(person)
    wear = dict(person.WEAR[NAME])
    p = person.place(person.body)
    w = person.condense(person.body, p, person.joints)
    t = person.body.tris
    skin = person.sheet('Skin', p, t, w, person.body.uv)
    follow = lambda q, sleeve: person.nearest(fig['p'], fig['t'], fig['w'], q)
    v, f, o = person.garment('shoes', wear['shoes'], person.joints, person.place, person.k, None, None)
    out = dict(shoes_v=v, shoes_t=f)
    boots = tree(person.bridged(v[:, :3], f, 12), f)
    under = person.bridged(p, t, 14)
    v, f, o = person.garment('jeans', dict(wear['jeans'], press=3), person.joints, person.place, person.k, (tree(under, t), skin, boots), follow)
    print('trousers', len(f), 'shoes', len(out['shoes_t']), 'triangles')
    np.savez(trials/'trousers.npz', trousers_v=v, trousers_t=f, **out)


# ---------------------------------------------------------------- pictures

LOW = ('low', (-.7, -2.6, -.35), (0, 0, -.72), 1.15)


def photo(person, fig, parts, views, path, m, skin=None, size=(900, 1100), samples=24):
    """Pictures in the studio of look.py, with the stripes and stitches of the game. The parts are in the pose already."""
    show(person, [mesh('skin', fig['bare'], fig['w'], fig['seen'], (.50, .33, .25))] if skin is None else skin, [], path, pose=m, size=size, samples=samples)
    scene = bpy.context.scene
    for name, p, t, st, n, *tone in parts:
        d = bpy.data.meshes.new(name)
        d.from_pydata(p.tolist(), [], t.tolist())
        d.polygons.foreach_set('use_smooth', np.ones(len(t), bool))
        d.normals_split_custom_set_from_vertices(n.tolist())
        d.uv_layers.new(name='st').data.foreach_set('uv', st[t.ravel()].astype('f').ravel())
        colour = tone[0] if tone else dict(stripes=CUT['ground'], apron=CUT['apron'], trousers=CUT['trousers']).get(name, (.3, .3, .3))
        a = d.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', np.column_stack([np.broadcast_to(colour, (len(p), 3)), np.ones(len(p))]).astype('f').ravel())
        for key, v in zip(('hem', 'seam'), tone[1:]):
            d.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', v.astype('f'))
        d.materials.append(woven(name, len(tone) > 1))
        scene.collection.objects.link(bpy.data.objects.new(name, d))
    at = person.joints['head']@m[4][:3, :3].T+m[4][:3, 3]
    cam = scene.camera
    for v in views:
        eye, aim, tall = VIEWS[v] if isinstance(v, str) else v[1:]
        eye, aim = np.array(eye, float), np.array(aim, float)
        cam.location = Vector(at+eye)
        cam.rotation_euler = Vector(aim-eye).to_track_quat('-Z', 'Y').to_euler()
        cam.data.angle = 2*math.atan(tall/2/np.linalg.norm(aim-eye))
        scene.render.filepath = f'{path}-{v if isinstance(v, str) else v[0]}.png'
        bpy.ops.render.render(write_still=True)
        print('PICTURE', scene.render.filepath)


def woven(name, stitched=False):
    """Cloth for the pictures: the stripes as Cast.metal draws them, twill for the apron."""
    s = bpy.data.materials.new(name)
    s.use_nodes = True
    n, link = s.node_tree.nodes, s.node_tree.links.new
    b = n['Principled BSDF']
    b.inputs['Roughness'].default_value = .85
    b.inputs['Specular IOR Level'].default_value = .25
    tint = n.new('ShaderNodeAttribute')
    tint.attribute_name = 'tint'
    link(tint.outputs['Color'], b.inputs['Base Color'])

    def maths(kind, a, c=None):
        m = n.new('ShaderNodeMath')
        m.operation = kind
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                link(v, m.inputs[i])
        return m.outputs[0]
    if name == 'stripes':
        uv, split_ = n.new('ShaderNodeUVMap'), n.new('ShaderNodeSeparateXYZ')
        uv.uv_map = 'st'
        link(uv.outputs[0], split_.inputs[0])
        f = maths('ABSOLUTE', maths('SUBTRACT', maths('FRACT', maths('DIVIDE', split_.outputs[0], .0145)), .5))
        broad = maths('LESS_THAN', f, .0030/.0145)
        thin = maths('LESS_THAN', maths('ABSOLUTE', maths('SUBTRACT', f, .0058/.0145)), .0004/.0145)
        on = maths('MULTIPLY', maths('MAXIMUM', broad, maths('MULTIPLY', thin, .7)), .86)
        mix = n.new('ShaderNodeMix')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        link(on, mix.inputs['Factor'])
        link(tint.outputs['Color'], mix.inputs['A'])
        mix.inputs['B'].default_value = (.14, .27, .52, 1)
        link(mix.outputs['Result'], b.inputs['Base Color'])
    if name in ('button', 'leather'):
        b.inputs['Roughness'].default_value = .35
    if stitched and name in ('stripes', 'apron', 'tape'):
        # The rows of stitches where Near.metal draws them.
        rows = []
        for key, at in dict(stripes=(('hem', .0052), ('seam', .0022)), apron=(('hem', .0115), ('seam', .0020), ('seam', .0072)), tape=(('hem', .0022),))[name]:
            v = n.new('ShaderNodeAttribute')
            v.attribute_name = key
            rows.append(maths('LESS_THAN', maths('ABSOLUTE', maths('SUBTRACT', v.outputs['Fac'], at)), .0004))
        on = rows[0]
        for r in rows[1:]:
            on = maths('MAXIMUM', on, r)
        mix = n.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        link(maths('MULTIPLY', on, .5), mix.inputs['Factor'])
        link(b.inputs['Base Color'].links[0].from_socket, mix.inputs['A'])
        mix.inputs['B'].default_value = (.60, .61, .62, 1) if name == 'stripes' else (.05, .11, .075, 1)
        link(mix.outputs['Result'], b.inputs['Base Color'])
    return s


AROUND = unit(np.array([[math.sin(a), -math.cos(a), z] for z in (-.15, .30) for a in np.arange(0, 2*np.pi, np.pi/5)]+[[0, -.5, .85], [0, .5, .85]]))


def in_sight(cloth, q, n):
    """Which places of a skin can be seen past the clothes from anywhere round her."""
    out = np.zeros(len(q), bool)
    for d in AROUND:
        ask = np.flatnonzero(~out & (n@d > .15))
        way = Vector(d)
        for i in ask:
            out[i] = cloth.ray_cast(Vector(q[i])+way*.0003, way, 1.)[0] is None
    return out


def well_inside(person, cloth, skin, m, deep=.025):
    """The places of a skin that lie far inside the clothes when she stands: nobody sees them, nor what is near them."""
    out = []
    for a, b, f in skin:
        q = person.skinned(m, b, a)
        seen = in_sight(cloth, q, surface_normals(q, f))
        k = KDTree(int(seen.sum()))
        for i, v in enumerate(q[seen]):
            k.insert(v, i)
        k.balance()
        hand = b[:, limbs(person, 'hand', 'fingers', 'tips')].sum(1)
        out.append(~seen & (hand < .2) & np.array([k.find(v)[2] > deep for v in q.tolist()]))
    return out


def all_of(wear):
    first = np.cumsum([0]+[len(x['p']) for x in wear])
    return np.concatenate([x['p'] for x in wear]), np.concatenate([x['w'] for x in wear]), np.concatenate([x['t']+i for x, i in zip(wear, first)])


def bare_places(person, wear, skin, poses, stand, never):
    """Skin that shows although it is well inside the clothes when she stands: how much of it stands out through the
    cloth and how much one sees down a collar or into a sleeve, as numbers of points. What is `never` drawn is left out."""
    p, w, t = all_of(wear)
    inside = well_inside(person, tree(person.skinned(stand, w, p), t), skin, stand)
    print('  skin well inside the clothes when she stands: %d points,' % sum(x.sum() for x in inside), end=' ')
    inside = [x & ~n for x, n in zip(inside, never)]
    print('%d of them drawn' % sum(x.sum() for x in inside))
    faces = [(x['p'], x['w'], x['t'][np.isin(x['side'][x['t']], (1, 4)).all(1)]) for x in wear if x['name'] in ('shirt', 'rolls')]
    out = []
    for what, m in poses:
        cloth, through, past = tree(person.skinned(m, w, p), t), [], []
        good = [Solid(person.skinned(m, b, a), f) for a, b, f in faces]
        for (a, b, f), own in zip(skin, inside):
            q = person.skinned(m, b, a)
            n = surface_normals(q, f)
            own = np.flatnonzero(own)
            own = own[in_sight(cloth, q[own], n[own])]
            if len(own):
                high = np.array([beneath(q[own], g, .03)[0] for g in good])
                near = np.where(high < 1, high, -9).max(0)
                through.append(own[near > 0])
                past.append(own[near <= 0])
            else:
                through.append(own)
                past.append(own)
        out.append((what, through, past))
    return out


def out_of_sleeves(person, wear, skin, poses, hidden):
    """Triangles of the arm that can be seen with a sleeve close behind them: they have come out through it. This finds
    those next to a cuff too, which `bare_places` leaves alone."""
    p, w, t = all_of(wear)
    made_ = {x['name']: x for x in wear}
    shirt, rolls = made_['shirt'], made_['rolls']
    sleeve = shirt['w'][:, limbs(person)].sum(1) > .5
    own = [np.concatenate([shirt[k], rolls[k]]) for k in 'pw']
    faces = np.concatenate([shirt['t'][sleeve[shirt['t']].all(1)], rolls['t']+len(shirt['p'])])
    a, b, f = skin
    k = KDTree(len(own[0]))
    for i, v in enumerate(own[0]):
        k.insert(v, i)
    k.balance()
    f = f[~hidden[f].all(1) & (b[:, limbs(person, 'hand', 'fingers', 'tips')].sum(1)[f].max(1) < .2)]
    f = f[np.array([k.find(v)[2] < .06 for v in a[f].mean(1)])]
    out = []
    for what, m in poses:
        cloth, sleeves, q = tree(person.skinned(m, w, p), t), tree(person.skinned(m, own[1], own[0]), faces), person.skinned(m, b, a)
        n, mid = unit(np.cross(q[f[:, 1]]-q[f[:, 0]], q[f[:, 2]]-q[f[:, 0]])), q[f].mean(1)
        bad = [i for i in np.flatnonzero(in_sight(cloth, mid, n)) if sleeves.ray_cast(Vector(mid[i]-n[i]*.0002), Vector(-n[i]), .02)[0] is not None]
        out.append((what, len(bad), a[f[bad]].mean(1)))
    return out


def check():
    """Counts in every act what passes through what: points of an outer layer that lie behind the layer beneath it."""
    person = tailor(NAME)
    fig = figure(person)
    wear = {x['name']: x for x in wardrobe()}
    for x in wear.values():
        x['w'] = four(x['w'])
    skin = drawn(person, fig)

    def layer(name, side=1, turned_=False):
        x = wear[name]
        t = x['t'][np.isin(x['side'][x['t']], side).all(1)]
        used, f = np.unique(t, return_inverse=True)
        f = f.reshape(-1, 3)
        return x['p'][used], x['w'][used], f[:, ::-1] if turned_ else f
    faces = {n: layer(n) for n in ('shirt', 'placket', 'apron', 'pocket', 'towel', 'trousers', 'straps', 'ties', 'bow')}
    p, w, t = faces['shirt']
    sleeve = w[:, limbs(person)].sum(1) > .5
    faces['shirt body'] = p, w, t[~sleeve[t].any(1)]
    faces.update({'roll 1': layer('rolls', 1), 'roll 2': layer('rolls', 4), 'leaf': layer('collar', 1), 'under the leaf': layer('collar', 2), 'its back': layer('collar', 2, True), 'arms': skin[0], 'head': skin[-1]})
    pairs = [('shirt', 'arms'), ('shirt', 'head'), ('roll 1', 'arms'), ('roll 1', 'shirt'), ('roll 2', 'roll 1'), ('placket', 'shirt body'), ('leaf', 'its back'), ('under the leaf', 'shirt body'),
             ('under the leaf', 'straps'), ('straps', 'shirt body'), ('ties', 'shirt body'), ('bow', 'shirt body'), ('apron', 'shirt body'), ('apron', 'trousers'), ('pocket', 'apron'), ('pocket', 'towel'), ('towel', 'apron'), ('shirt body', 'trousers')]
    acts, worst, spots = {}, {}, {}
    for what, m in moments(person):
        act = what.rsplit(' ', 1)[0]
        row = acts.setdefault(act, np.zeros(len(pairs), int))
        at = {n: person.skinned(m, w, p) for n, (p, w, t) in faces.items()}
        solid = {n: Solid(at[n], faces[n][2]) for n in {b for _, b in pairs}}
        for i, (a, b) in enumerate(pairs):
            t = faces[a][2]
            q = np.concatenate([at[a], at[a][t].mean(1)])
            w = np.concatenate([faces[a][1], faces[a][1][t].mean(1)])
            s = solid[b]
            near = np.flatnonzero((q > s.p.min(0)-.01).all(1) & (q < s.p.max(0)+.01).all(1))
            high, tri, share, _ = beneath(q[near], s, .045 if (a, b) == ('apron', 'trousers') else .015)
            bad = high < -.0002
            # A sleeve against the waist is two things that touch, not a layer and what it lies on.
            if b in ('arms', 'head', 'shirt'):
                bad &= np.minimum((faces[b][1][s.t[tri]]*share[..., None]).sum(1), w[near]).sum(1) > .6
            if 'where' in steps and bad.any():
                rest = np.concatenate([faces[a][0], faces[a][0][t].mean(1)])[near[bad]]
                spots.setdefault((a, b), []).append(np.round(rest/.04).astype(int))
            row[i] += bad.sum()
            if bad.sum() > worst.get((a, b), (0,))[0]:
                k = np.flatnonzero(bad)[np.argmin(high[bad])]
                worst[a, b] = (bad.sum(), what, round(high[bad].min()*1000, 1), np.round(q[near[k]], 2).tolist())
    print('points of an outer layer behind the one beneath it, 9 moments in each act')
    print(' '*26+''.join('%15s' % (a.split()[0]+' '+a.split('.')[-1]) for a in acts))
    for i, (a, b) in enumerate(pairs):
        print('  %-24s' % (a+' / '+b)+''.join('%15d' % acts[x][i] for x in acts)+('   worst: %d at %s, %.1f mm, near %s' % worst[a, b] if (a, b) in worst else ''))
    d = np.load(person.folder/'cloth.npz')
    world = np.load(trials/'apron.npz')['world']
    shown = bare_places(person, list(wear.values()), skin, moments(person), between(person, world, world, 1), [d[k] for k in ('arms_under', 'head_under')])
    row = {}
    for what, *n in shown:
        row.setdefault(what.rsplit(' ', 1)[0], []).append([sum(map(len, x)) for x in n])
    print('  %-24s' % 'skin through cloth'+''.join('%15d' % sum(x for x, _ in v) for v in row.values()))
    arm = {}
    sleeves = out_of_sleeves(person, list(wear.values()), skin[0], moments(person), d['arms_under'])
    for what, n, _ in sleeves:
        arm.setdefault(what.rsplit(' ', 1)[0], []).append(n)
    print('  %-24s' % 'triangles out of sleeve'+''.join('%15d' % sum(v) for v in arm.values()))
    print('    most:', [(what, n) for what, n, _ in sorted(sleeves, key=lambda x: -x[1])[:4]])
    print('  %-24s' % 'seen past an edge'+''.join('%15d' % sum(x for _, x in v) for v in row.values()))
    for what, through, _ in sorted(shown, key=lambda x: -sum(map(len, x[1])))[:6]:
        n, q = sum(map(len, through)), np.concatenate([a[i] for (a, _, _), i in zip(skin, through)])
        if n:
            v, k = np.unique(np.round(q/.04).astype(int), axis=0, return_counts=True)
            print('    %d at %s, at rest near' % (n, what), *['%s x%d' % ((v[i]*.04).round(2).tolist(), k[i]) for i in np.argsort(-k)[:4]])
    for k, v in spots.items():
        v, n = np.unique(np.concatenate(v), axis=0, return_counts=True)
        print('  at rest', *k, *['%s x%d' % ((v[i]*.04).round(2).tolist(), n[i]) for i in np.argsort(-n)[:7]])
    everything = {n: np.concatenate([person.skinned(m, x['w'], x['p']) for x in wear.values() if x['name'] in ('apron', 'pocket', 'towel')]) for n, m in
                  [('rest', np.tile(np.eye(4), (27, 1, 1)))]+[x for x in moments(person) if 'counter' in x[0]]}
    for n, q in everything.items():
        print('  %-26s' % n+'  '.join('%.2f: %.3f' % (z, q[abs(q[:, 2]-z) < .015][:, 1].min()) for z in (.80, .85, .90, .95, 1.0, 1.05, 1.1)))


CLOSE = dict(neck=('neck', (-.35, -1.5, .10), (0, -.08, -.15), .34), side=('side', (-2.0, -.6, -.1), (0, -.1, -.45), .6), low=LOW,
             chest=('chest', (-.3, -1.6, -.05), (0, -.1, -.25), .50), waist=('waist', (-.5, -1.9, -.2), (0, -.1, -.55), .55),
             knot=('knot', (.5, 1.7, .0), (0, .05, -.42), .50), cuff=('cuff', (-1.2, -1.2, .0), (-.2, -.03, -.33), .30),
             right=('right', (-1.9, -1.0, .05), (0, 0, -.30), .60), left=('left', (1.7, -1.3, .05), (0, 0, -.25), .85), meet=('meet', (-.15, -2.0, .02), (0, -.05, -.36), 1.0))


def dressed(person, m, wear=None):
    """The finished clothes in any pose, ready for a picture."""
    out = []
    for x in wear or wardrobe():
        blend = np.einsum('ij,jkl->ikl', x['w'], m)
        p = np.einsum('ikl,il->ik', blend, np.column_stack([x['p'], np.ones(len(x['p']))]))[:, :3]
        out.append((x['kind'], p, x['t'], x['st'], unit(np.einsum('ikl,il->ik', blend[:, :3, :3], x['n'])), x['tone'], x['hem'], x['seam']))
    return out


def look():
    """look [act seconds [Pier or Morning] view ...] : pictures of what is finished. Without an act she stands as the clothes were made."""
    person = tailor(NAME)
    fig = figure(person)
    rest = steps[steps.index('look')+1:]
    skin = [x for x in made(person) if 'points' in x or x['name'] in ('head', 'arms', 'Eyes')] if (person.folder/'figure.npz').exists() else None
    under = np.load(person.folder/'cloth.npz')
    for x in skin or []:
        if x.get('name') in ('head', 'arms') and x['name']+'_under' in under:
            x['t'] = x['t'][~under[x['name']+'_under'][x['t']].all(1)]
    if rest and rest[0].startswith('maj.'):
        act, s, views = rest[0], float(rest[1]), rest[2:]
        where = next(w for w, a in ACTS[NAME] if a == act)
        if views and views[0] in ('Morning', 'Pier'):
            where, views = views[0], views[1:]
        m, name = person.moment(act, s, where), f'{where}-{act[4:]}{s:g}'
    else:
        world = np.load(trials/'apron.npz')['world']
        m, name, views = between(person, world, world, 1), 'made', rest
    photo(person, fig, dressed(person, m), [CLOSE.get(v, v) for v in views or ['bust', 'chest', 'knot', 'whole']], trials/('look-'+name), m, skin=skin, samples=40)


if __name__ == '__main__':
    for step_ in steps:
        if step_ in ('dress', 'trousers', 'apron', 'sew', 'check', 'look'):
            globals()[step_]()
            if step_ == 'look':
                break
