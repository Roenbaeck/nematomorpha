"""Nils's cap and his rubber boots, as grids of points round the head and the legs.

Both versions of him wear the same ones. `fine` only sets how many points there are.
`s` is what wardrobe.cast() returns.
"""
import math
import numpy as np
from mathutils import Vector


def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def smooth(a, b, x):
    k = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1)
    return k*k*(3-2*k)


# ---------------------------------------------------------------- the cap

def middle(joints, k):
    """The point the cap is drawn round."""
    return joints['head']+np.array([0, .012, .070])*k


def lower(a, k):
    """How high over that point the edge of the cap lies, all the way round. 0 is straight ahead."""
    a = np.abs(a)
    return np.interp(a, [0, .5, 1., 1.5, 2., 2.6, np.pi], [.0220, .0190, .0100, .0010, -.0080, -.0170, -.0190])*k


def beneath(p, joints, k, room=.004):
    """Which points of the hair would lie inside the cap."""
    d = p-middle(joints, k)
    return d[:, 2] > lower(np.arctan2(d[:, 0], -d[:, 1]), k)-room*k


def shell(s, joints, place, k, rows, cols):
    """The cloth of the cap over the head: points by row and column, and the turn of each column."""
    body = s['body']
    p, t = place(body), body.tris
    skull = s['tree'](p, t[(body.weight('head')[t] > .5).all(1)])
    c = middle(joints, k)
    turns = np.linspace(-np.pi, np.pi, cols, endpoint=False)
    r, tilt = np.zeros((rows, cols)), np.zeros((rows, cols))
    for j, a in enumerate(turns):
        low = math.asin(np.clip(lower(a, k)/(.098*k), -1, 1))
        for i, l in enumerate(np.linspace(low, math.pi/2, rows)):
            tilt[i, j] = l
            d = np.array([math.sin(a)*math.cos(l), -math.cos(a)*math.cos(l), math.sin(l)])
            h = skull.ray_cast(Vector(c+d*.3), Vector(-d), .3)[0]
            r[i, j] = np.linalg.norm(np.array(h)-c) if h else np.nan
    r = np.where(np.isnan(r), np.nanmedian(r), r)
    # It spans the hollows of the head.
    for _ in range(int(14*(cols/64)**2)):
        e = np.pad(np.pad(r, ((0, 0), (1, 1)), 'wrap'), ((1, 1), (0, 0)), 'edge')
        r = np.maximum(r*.35+.65*(e[1:-1, 1:-1]*2+e[:-2, 1:-1]+e[2:, 1:-1]+e[1:-1, :-2]+e[1:-1, 2:])/6, r-.004*k)
    u = np.linspace(0, 1, rows)[:, None]
    front = smooth(1.35, .35, np.abs(turns))[None]
    # Close round the head at the band and fuller above. The two front panels stand up a little.
    r = r+(.0065+.0105*smooth(.10, .55, u)+.0085*front*smooth(.05, .40, u)*smooth(1., .62, u))*k
    # Worn: it has sunk in between the seams, and unevenly.
    seams = np.cos(turns*6)[None]
    r = r-.0016*k*(1-seams)*.5*smooth(.12, .45, u)*smooth(1., .8, u)
    r = r+.0022*k*(np.sin(turns*3+.7)[None]*np.sin(u*7+1.)+.7*np.sin(turns*7+2.)[None]*np.sin(u*11))*smooth(.15, .4, u)*smooth(1., .85, u)
    r[-1] = r[-1].mean()
    d = np.stack([np.sin(turns)[None]*np.cos(tilt), -np.cos(turns)[None]*np.cos(tilt), np.sin(tilt)], -1)
    return c+d*r[..., None], turns, d


def peak(g, turns, k, rows, cols):
    """The peak, from the edge of the cap forwards: its upper side, and how far each point is along it."""
    x = np.linspace(-1, 1, cols)
    a = x*1.02
    edge = np.column_stack([np.interp(a, turns, g[0, :, i]) for i in range(3)])
    # A little inside the band, so that no gap opens.
    edge[:, 1] += .002*k
    long = .069*k*np.sqrt(np.maximum(0, 1-np.abs(x)**2.6))
    v = np.linspace(0, 1, rows)[:, None]
    p = edge[None].repeat(rows, 0)
    p[..., 1] -= long[None]*v
    # Bent down at the sides, and sloping forwards.
    p[..., 2] -= (.30*long[None]*v+.0135*k*np.abs(x)[None]**2*v*smooth(0, .034*k, long)[None]+.06*long[None]*v*v)
    p[..., 0] *= 1-.02*v
    return p, x, v[:, 0], long


def capped(s, joints, place, k, colour=None, rows=22, cols=64):
    from wardrobe import CAP
    colour = np.array(CAP if colour is None else colour)
    g, turns, d = shell(s, joints, place, k, rows, cols)
    piece, grid, facing, cord = s['piece'], s['grid'], s['facing'], s['cord']
    c = middle(joints, k)
    made = []
    # Cloth folded in at the edge.
    # It follows the cap upwards, which leans in over the forehead. Standing straight it would come out there.
    far = np.concatenate([np.zeros((1, cols)), np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2), 0)])
    along = lambda x, z: np.stack([[np.interp(z*k, far[:, j], x[:, j, i]) for i in range(3)] for j in range(cols)])
    inner = np.stack([along(g, z)-along(d, z)*x*k for x, z in ((.0042, .020), (.0034, .006), (.0022, .0004))])
    q = np.concatenate([inner, g])
    p, f = grid(q, True)
    f = facing(p, f, lambda x: x-c)
    st = np.stack([np.repeat(turns[None]*.09*k, len(q), 0), np.repeat(np.r_[-.02, -.006, -.001, np.linspace(0, .14*k, rows)][:, None], cols, 1)], -1).reshape(-1, 2)
    hem = np.minimum(.08, np.repeat(np.r_[0, 0, 0, np.linspace(0, .14*k, rows)], cols))
    v = piece(p, f, 'head', colour, s['WEAVE'], hem=hem, st=st)
    v[0][:3*cols, 7] = .5
    # Worn pale along the seams and at the top.
    pale = np.concatenate([np.zeros((3, cols)), .10*np.cos(turns*6)[None].repeat(rows, 0)+.14*np.linspace(0, 1, rows)[:, None]**2])
    v[0][:, 16:19] = colour*(1+pale.reshape(-1, 1))
    made.append(v)
    top, x, v_, long = peak(g, turns, k, 9, 33)
    under = top-np.array([0, 0, .0034])*k
    for side, way in ((top, 1), (under, -1)):
        p, f = grid(side)
        f = facing(p, f, lambda x: np.array([0, 0, way*1.])+0*x)
        hem = np.minimum(.08, (np.repeat((1-v_)[:, None], len(x), 1)*long[None]).ravel())
        a = piece(p, f, 'head', colour*(.96 if way > 0 else .55), s['WEAVE'], hem=hem, st=np.column_stack([p[:, 0], p[:, 1]]))
        made.append(a)
    rim = (top[-1]+under[-1])/2
    p, f = cord(rim, .0021*k, 6, .006)
    made.append(piece(p, f, 'head', colour*1.12, s['WEAVE']))
    p, f, n = s['brick']((.013*k, .013*k, .006*k), .0028*k, 2, np.eye(3), g[-1, 0]+[0, 0, .001])
    made.append(piece(p, f, 'head', colour*.9, s['WEAVE'], n=n))
    return made


# ---------------------------------------------------------------- the boots

TOP = .372  # Where the shaft ends, for somebody of 1.70.


def boot(s, side, joints, place, k, rows=46, cols=40):
    """One boot: rings from the top of the shaft down round the heel and out to the toes. Returns the
    points, the weights and what each ring is: its height on the leg, or how far out on the foot."""
    body, shoes = s['body'], s['wardrobe']['shoes']
    sign = 1 if side == 'l' else -1
    p, w = place(body), s['condense'](body, place(body), joints)
    own = (p[:, 0]*sign > 0) & (p[:, 2] < .50*k)
    leg = s['tree'](p, body.tris[own[body.tris].all(1)])
    q = place(shoes)
    shoe = s['tree'](q, shoes.tris[(q[shoes.tris][:, :, 0]*sign > 0).all(1)])
    ankle, knee, toes = joints['foot_'+side], joints['calf_'+side], joints['toes_'+side]
    ahead = unit((toes-ankle)*[1, 1, 0])
    out = np.cross([0, 0, 1.], ahead)
    foot = q[q[:, 0]*sign > 0]
    along = (foot-ankle)@ahead
    heel, tip = along.min(), along.max()
    # The rings turn round a point before the ankle, from lying to standing. Beyond it they stand.
    pivot = ankle+ahead*.052*k+[0, 0, .062*k]
    centres, ups = [], []
    shaft = np.linspace(TOP*k, pivot[2]+.004*k, int(rows*.45))
    for z in shaft:
        u = (z-ankle[2])/(knee[2]-ankle[2])
        centres.append(np.array([*(ankle+(knee-ankle)*u)[:2], z])+ahead*(-.004*k))
        ups.append(ahead)
    for a in np.linspace(0, math.pi/2, int(rows*.25)+2)[1:-1]:
        d = -ahead*math.cos(a)-np.array([0, 0, 1.])*math.sin(a)
        centres.append(pivot+d*.056*k)
        ups.append(-d)
    ground = np.linspace((pivot-ankle)@ahead, tip-.004*k, rows-len(centres))
    for x in ground:
        centres.append(ankle*[1, 1, 0]+ahead*x+[0, 0, np.interp(x, [ground[0], tip-.06*k, tip], [.050, .034, .026])*k])
        ups.append(np.array([0, 0, 1.]))
    turns = np.linspace(-np.pi, np.pi, cols, endpoint=False)
    r = np.zeros((rows, cols))
    dirs = np.zeros((rows, cols, 3))
    for i, (c, up) in enumerate(zip(centres, ups)):
        dirs[i] = np.cos(turns)[:, None]*up+np.sin(turns)[:, None]*out
        for j, d in enumerate(dirs[i]):
            for form in (leg, shoe):
                h = form.ray_cast(Vector(c+d*.25), Vector(-d), .25)[0]
                if h:
                    r[i, j] = max(r[i, j], np.linalg.norm(np.array(h)-c))
    r = np.where(r < .012, np.nan, r)
    r = np.where(np.isnan(r), np.nanmedian(r, axis=1)[:, None], r)
    # A shaft is a wide tube. It does not follow the calf.
    n = len(shaft)
    u = np.linspace(0, 1, n)[:, None]
    tube = (.0645*(1-u)+.0560*u)*k+.0040*k*np.cos(turns*2)[None]*(1-u)
    r[:n] = np.maximum(r[:n]+.0100*k, tube)
    r[n:] += .0045*k
    for _ in range(5):
        e = np.pad(np.pad(r, ((0, 0), (1, 1)), 'wrap'), ((1, 1), (0, 0)), 'edge')
        r = np.maximum((e[1:-1, 1:-1]*2+e[:-2, 1:-1]+e[2:, 1:-1]+e[1:-1, :-2]+e[1:-1, 2:])/6, r-.0025*k)
    g = np.array(centres)[:, None]+dirs*r[..., None]
    # Folds over the instep, where it bends at every step.
    front = np.maximum(0, np.cos(turns))[None]**2
    z = np.array(centres)[:, 2][:, None]
    g += dirs*(.0024*k*np.sin(z/k*2*np.pi/.030)*np.exp(-((z/k-.155)/.040)**2)*front*(np.arange(rows) < n)[:, None])[..., None]
    g[..., 2] = np.maximum(g[..., 2], .0005)
    # The toe is closed by a last ring drawn together.
    end = g[-1].mean(0)+ahead*.010*k
    end[2] = max(.022*k, end[2])
    g = np.concatenate([g, (g[-1]*.55+end*.45+ahead*.006*k)[None], (g[-1]*.12+end*.88+ahead*.004*k)[None]])
    g[..., 2] = np.maximum(g[..., 2], .0005)
    weights = np.zeros((len(g), w.shape[1]))
    B = s['B']
    for i, c in enumerate(list(centres)+[end, end]):
        h = c[2]/k
        x = (c-ankle)@ahead
        calf = smooth(.070, .150, h)*(i < n)
        ball = smooth((toes-ankle)@ahead-.020*k, (toes-ankle)@ahead+.030*k, x)*(i >= n)
        weights[i, B['calf_'+side]] = calf
        weights[i, B['toes_'+side]] = ball*(1-calf)
        weights[i, B['foot_'+side]] = (1-calf)*(1-ball)
    return g, weights[:, None].repeat(cols, 1), turns, n, ahead


def booted(s, look, joints, place, k, rows=46, cols=40):
    """Both boots as one garment, as cast.garment() returns one."""
    made, solid = [], []
    piece, grid = s['piece'], s['grid']
    for side in 'rl':
        g, w, turns, n, ahead = boot(s, side, joints, place, k, rows, cols)
        # The shaft has an inside, as far down as one can look.
        middle_ = g[:6].mean(1, keepdims=True)
        inner = middle_+(g[:6]-middle_)*(1-.0035*k/np.linalg.norm(g[:6]-middle_, axis=2, keepdims=True))
        bead = middle_[:1]+(g[:1]-middle_[:1])*1.025
        lip = np.concatenate([inner[::-1], bead+[0, 0, .0008], bead-[0, 0, .005], g[:]])
        lipw = np.concatenate([w[:6][::-1], w[:1], w[:1], w])
        p, f = grid(lip, True)
        centre = np.repeat(lip.mean(1, keepdims=True), cols, 1).reshape(-1, 3)
        c = centre[f].mean(1)
        out = np.cross(p[f[:, 1]]-p[f[:, 0]], p[f[:, 2]]-p[f[:, 0]])
        # All faces of the grid turn the same way. The shaft decides which.
        low = f[:, 0] >= 9*cols
        if (out*(p[f].mean(1)-c))[low].sum() < 0:
            f = f[:, ::-1]
        sole = smooth(.0165*k, .0145*k, p[:, 2])
        colour = np.array(look['colour'])*(1-sole[:, None])+np.array(look['sole'])*sole[:, None]
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lip.mean(1), axis=0), axis=1))]
        st = np.stack([np.repeat(turns[None]*.06, len(lip), 0), np.repeat(run[:, None], cols, 1)], -1).reshape(-1, 2)
        made.append(piece(p, f, lipw.reshape(-1, w.shape[2]), colour, s['LEATHER'], st=st))
        solid.append((p, f, lipw.reshape(-1, w.shape[2]), st))
        # The sole, a little wider than the boot.
        made.append(soled(s, g, w, side, look, k, n, ahead))
    count = np.cumsum([0]+[len(v) for v, _ in made])
    v = np.concatenate([a for a, _ in made])
    f = np.concatenate([b+i for (_, b), i in zip(made, count)])
    p = np.concatenate([a for a, *_ in solid])
    t = np.concatenate([solid[0][1], solid[1][1]+len(solid[0][0])])
    o = s['sheet']('Boots', p, t, np.concatenate([a[2] for a in solid]), np.concatenate([a[3] for a in solid]))
    return v, f, o


def hull(p, count):
    """The convex outline of points in the plane, against the clock, as `count` evenly spaced points."""
    p = np.unique(np.round(p, 6), axis=0)
    order = p[np.lexsort((p[:, 1], p[:, 0]))]

    def half(points):
        h = []
        for q in points:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(q[1]-h[-1][1])-(h[-1][1]-h[-2][1])*(q[0]-h[-1][0]) <= 0:
                h.pop()
            h.append(q)
        return h[:-1]
    h = np.array(half(order)+half(order[::-1]))
    line = np.concatenate([h, h[:1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    u = np.linspace(0, d[-1], count, endpoint=False)
    return np.column_stack([np.interp(u, d, x) for x in line.T])


def soled(s, g, w, side, look, k, n, ahead, cols=56):
    """The rubber sole with its heel: the outline of the boot near the ground, drawn out and given a height."""
    p = g[n-2:].reshape(-1, 3)
    low = p[p[:, 2] < .034*k]
    c = (low.min(0)+low.max(0))/2*[1, 1, 0]
    out = np.cross([0, 0, 1.], ahead)
    ring = hull(np.column_stack([(low-c)@ahead, (low-c)@out]), cols)
    base = c+ring[:, :1]*ahead+ring[:, 1:]*out
    grow = unit(base-c)
    x = ring[:, 0]
    arch = .0055*k*smooth(-.075*k, -.050*k, x)*smooth(.020*k, -.015*k, x)
    rise = lambda z: np.column_stack([np.zeros((cols, 2)), np.full(cols, z)])
    rings = [base*[1, 1, 0]+grow*.001*k+rise(.019*k), base*[1, 1, 0]+grow*.0042*k+rise(.0175*k), base*[1, 1, 0]+grow*.0045*k+rise(.002)+np.outer(arch, [0, 0, 1.]),
             base*[1, 1, 0]+grow*.0030*k+rise(.0002)+np.outer(arch, [0, 0, 1.]), c+(base-c)*[.5, .5, 0]+rise(.0002)+np.outer(arch, [0, 0, 1.])]
    q = np.array(rings)
    p2, f = s['grid'](q, True)
    f = s['facing'](p2, f[:4*2*cols], lambda x: x-(c+[0, 0, .012*k]))
    B = s['B']
    ball = smooth(.020*k, .065*k, np.tile(x, 5))
    ww = np.zeros((len(p2), w.shape[2]))
    ww[:, B['toes_'+side]] = ball
    ww[:, B['foot_'+side]] = 1-ball
    return s['piece'](p2, f, ww, look['sole'], s['LEATHER'])


def tucked(s, a, form, top, joints, k):
    """Draw the ends of the trousers in to the leg, so that they go down into the boots. Above the boots
    they stay as wide as they are."""
    a = a.copy()
    for i in np.flatnonzero(a[:, 2] < top+.05*k):
        at = form.find_nearest(Vector(a[i]), .12)[0]
        if at is None:
            continue
        at = np.array(at)
        gap = np.linalg.norm(a[i]-at)
        close = 1-smooth(top-.004*k, top+.045*k, a[i, 2])
        a[i] = at+(a[i]-at)*(1-close*(1-min(gap, .0026)/max(gap, 1e-6)))
    return a


# ---------------------------------------------------------------- the sweatshirt

class Barrel:
    """Thick cotton does not follow a back. This is the form it hangs over: at every height the stretched
    outline of whoever is inside, from the shoulder blades straight to the widest place below them, and
    from there straight down. No hollow and no cleft is left for the cloth to sink into."""
    LOW, HIGH, COLS = .70, 1.285, 96

    def __init__(self, p, arms, room=.004):
        self.z = np.linspace(self.LOW, self.HIGH, 48)
        self.turns = np.linspace(-np.pi, np.pi, self.COLS, endpoint=False)
        self.centre = np.array([0, .015])
        r = np.zeros((len(self.z), self.COLS))
        for i, z in enumerate(self.z):
            q = p[(np.abs(p[:, 2]-z) < .016) & (arms < .15), :2]-self.centre
            ring = hull(q, 240)
            a = np.arctan2(ring[:, 0], -ring[:, 1])
            o = np.argsort(a)
            r[i] = np.interp(self.turns, a[o], np.linalg.norm(ring, axis=1)[o], period=2*np.pi)
        own = r.copy()
        for j in range(self.COLS):
            r[:, j] = self.straight(r[:, j])
        # The hood lies on her back down to 1.13 and must not be swallowed.
        r = own+(r-own)*(1-self.hood(self.turns[None], self.z[:, None]))
        for _ in range(6):
            e = np.pad(np.pad(r, ((0, 0), (1, 1)), 'wrap'), ((1, 1), (0, 0)), 'edge')
            r = np.maximum((e[1:-1, 1:-1]*2+e[:-2, 1:-1]+e[2:, 1:-1]+e[1:-1, :-2]+e[1:-1, 2:])/6, r-.002)
        self.r = r+room

    @staticmethod
    def hood(a, z):
        return smooth(1.2, 1.8, np.abs(a))*smooth(1.08, 1.16, z)

    def straight(self, r):
        """The tightest line outside a profile that never bends inwards, and hangs from its widest place."""
        top = int(np.argmax(r))
        r = r.copy()
        r[:top] = r[top]
        keep = []
        for i in range(top, len(r)):
            while len(keep) > 1 and (r[keep[-1]]-r[keep[-2]])*(i-keep[-1]) <= (r[i]-r[keep[-1]])*(keep[-1]-keep[-2]):
                keep.pop()
            keep.append(i)
        r[top:] = np.interp(np.arange(top, len(r)), keep, r[keep])
        return r

    def at(self, a, z):
        """How far out the form is at a turn and a height."""
        i = np.clip((z-self.LOW)/(self.HIGH-self.LOW)*(len(self.z)-1), 0, len(self.z)-1.001)
        j = ((a+np.pi)/(2*np.pi)*self.COLS) % self.COLS
        i0, j0 = i.astype(int), j.astype(int) % self.COLS
        u, v, j1 = i-i0, j-np.floor(j), (j0+1) % self.COLS
        return (self.r[i0, j0]*(1-v)+self.r[i0, j1]*v)*(1-u)+(self.r[i0+1, j0]*(1-v)+self.r[i0+1, j1]*v)*u

    def hang(self, q, arms, room=.007):
        """Bring the cloth of the trunk out to the form, before it is draped."""
        q = q.copy()
        d = q[:, :2]-self.centre
        a, r = np.arctan2(d[:, 0], -d[:, 1]), np.linalg.norm(d, axis=1)
        on = smooth(self.HIGH, self.HIGH-.07, q[:, 2])*smooth(.40, .20, arms)*(1-self.hood(a, q[:, 2]))
        out = np.maximum(r, self.at(a, q[:, 2])+room)
        q[:, :2] += d/np.maximum(r, 1e-6)[:, None]*((out-r)*on)[:, None]
        return q

    def surface(self, s):
        """The form as points and triangles, facing out."""
        d = np.stack([np.sin(self.turns), -np.cos(self.turns)], -1)
        g = np.concatenate([self.centre+d[None]*self.r[..., None], np.repeat(self.z[:, None, None], self.COLS, 1)], -1)
        p, f = s['grid'](g, True)
        return p, s['facing'](p, f, lambda x: (x-np.array([*self.centre, 0]))*[1, 1, 0])


def folds(a, arms, low, high):
    """A few soft folds where the cloth is gathered into the ribbed hem, as movement of its points."""
    t = np.arctan2(a[:, 0], -(a[:, 1]-.015))
    z = a[:, 2]-low
    up = smooth(.045, .075, z)*smooth(high, .10, z)*smooth(.30, .10, arms)
    wave = np.sin(7*t+1.1+4.*z)+.7*np.sin(11*t+.4-7.*z+.8*np.sin(2*t))+.5*np.sin(4*t+2.6+9.*z)
    swell = smooth(.030, .070, z)*smooth(.17, .07, z)*smooth(.30, .10, arms)
    d = np.column_stack([np.sin(t), -np.cos(t), 0*t])
    return d*(.0034*wave*up+.0030*swell)[:, None]
