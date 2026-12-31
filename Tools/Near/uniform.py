"""What the police officer wears, cut and sewn with the needles of clothes.py.

A shirt with long sleeves falls over the body in the pose he stands in, the mean of his acts, and the
high-visibility vest falls over the shirt. Trousers and boots are those of Tools/Cast/cast.py, made finer.
The bands are cut out of the vest itself, and it lies deeper beneath them. The letters are a film on top, with the
vest whole under it. So neither sinks in or breaks up when pack.py draws them with fewer triangles.

    blender -b --factory-startup -P Tools/Near/uniform.py -- trousers  trousers and boots
    blender -b --factory-startup -P Tools/Near/uniform.py -- shirt     the shirt falls (a minute)
    blender -b --factory-startup -P Tools/Near/uniform.py -- vest      the vest falls over it
    blender -b --factory-startup -P Tools/Near/uniform.py -- sew       bands, letters, collar, belt, radio, notebook: cloth.npz
    blender -b --factory-startup -P Tools/Near/uniform.py -- mask      the skin that is never seen. Again after a new figure.npz
    blender -b --factory-startup -P Tools/Near/uniform.py -- check     what comes through, in every act
    blender -b --factory-startup -P Tools/Near/uniform.py -- look [act seconds view ...]

Add `coarse` to try something quickly.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import clothes
from clothes import *

NAME = 'police'
NAVY, DARK, BLACK, YELLOW, SILVER = (.016, .023, .046), (.013, .018, .034), (.012, .012, .013), (.660, .760, .026), (.52, .53, .54)
BINDING = (.012, .017, .034)
# The measures of the pattern in metres. x runs to his left from the middle, v down from the top of the shoulder.
CUT = dict(
    shirt=dict(
        neck=.080, front=.092, nape=.022,
        tip=(.228, .050),
        chest=.290, hem=.262, under=.250,
        across=(.202, .216),
        length=(.600, .620, .585),
        yoke=.105, forward=.036, gather=.012,
        opening=.112, lap=.016, gape=.020,
        sleeve=.218, end=.130, long=.597, cuff=.062, spare=.036,
        fall=(.046, .068, 2., .012, 2.4e-4),
        mass=.150, bend=8e-6),
    vest=dict(
        neck=.100, front=.168, nape=.018,
        tip=(.212, .040),
        chest=.312, hem=.300, under=.275,
        across=(.187, .191),
        length=(.538, .538),                            # front and back, from the top of the shoulder to the hem
        mass=.24, bend=7e-5,
        band=.0265, low=.059, high=.188, brace=.148,    # half the width of a band, how far above the hem two run, and the ones over the shoulders
        flap=.0135, bind=.0085),
    ground=NAVY, apron=NAVY, trousers=DARK)
# collar() and the others in clothes.py read their measures there.
clothes.CUT = CUT
trials = root/'work/near'/NAME/'cloth'
trials.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- the body

def man(person):
    """The skin the clothes lie on, at rest, with its hollows filled as underwear and cloth fill them."""
    p = person.place(person.body)
    w = person.condense(person.body, p, person.joints)
    t = person.body.tris
    arm = w[:, limbs(person)].sum(1)
    k, neck = person.k, person.joints['neck'][2]
    trunk = (1-arm)*(1-smooth(neck-.10*k, neck-.03*k, p[:, 2]))
    under = person.bridged(p, t, 40, trunk)
    group = person.welded(p)
    first = np.zeros(group.max()+1, int)
    first[group] = np.arange(len(p))
    f = group[t]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    seen = (arm[first] > .5) | (p[first][:, 2] > neck-.09*k)
    return dict(p=under[first], bare=p[first], w=w[first], t=f, arm=arm[first], seen=f[seen[f].all(1)])


def trousers():
    """Trousers and boots as cast.py makes them, with one more division. The waist sets the height of belt and vest."""
    person = tailor(NAME)
    fig = man(person)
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
    a = person.coords(o)
    rim = a[np.unique(person.boundary(o))]
    waist = rim[rim[:, 2] > rim[:, 2].max()-.12*person.k][:, 2].min()
    print('trousers', len(f), 'shoes', len(out['shoes_t']), 'triangles, waist at %.3f' % waist)
    np.savez(trials/'trousers.npz', trousers_v=v, trousers_t=f, waist=waist, **out)


# ---------------------------------------------------------------- the shirt

def shirt_pattern(step):
    """As the shirt in clothes.py: two fronts, a back, a yoke and two sleeves, here long ones."""
    pieces, form = clothes.shirt_pattern(step)
    return pieces, form


def way(person, side):
    """The middle of an arm at rest, from above the shoulder to the hand, as a function of the length."""
    j = person.joints
    o, e, h = (j[b+'_'+side] for b in ('upper', 'fore', 'hand'))
    line = np.array([o-unit(e-o)*.12, o, e, h, h+unit(h-e)*.10])
    line = spaced(line, 200)
    line = smoothed(line, 60)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    along = unit(np.gradient(line, axis=0))
    far -= np.interp(np.argmin(np.linalg.norm(line-o, axis=1)), np.arange(len(far)), far)
    s = 1 if side == 'l' else -1
    ups = []
    up = np.array([s, 0, 0.])
    for d in along:
        up = unit(up-d*(up@d))
        ups.append(up)
    ups = np.array(ups)
    ahead = np.cross(along, ups)
    ahead *= np.sign((ahead@np.array([0, -1., 0])).sum())
    wrist = far[np.argmin(np.linalg.norm(line-h, axis=1))]
    at = lambda x, g: np.column_stack([np.interp(x, far, c) for c in g.T])
    return (lambda x: (at(x, line), at(x, along), unit(at(x, ups)), unit(at(x, ahead)))), wrist


def placed(person, solid, pattern):
    """Where each piece begins: round the trunk, over the shoulders and along the bent arms."""
    c = CUT['shirt']
    top = 1.570
    a, b, cy = .215, .165, -.020
    whole = 4*c['chest']

    def shell(q, name):
        angle = q[:, 0]/whole*2*np.pi
        s = 1 if name == 'back' else -1
        r = 1+.03*(name == 'front_r')*smooth(-.05, 0, q[:, 0])
        return np.column_stack([a*np.sin(angle), cy+s*b*r*np.cos(angle), top-q[:, 1]])

    def over(q):
        y = np.interp(q[:, 1], [-.03, 0, .10], [-.050, -.010, .070])
        z = np.array([solid.tree.ray_cast(Vector((x, v, 1.60 if abs(x) > .10 else 1.565)), Vector((0, 0, -1)), .3)[0] or Vector((0, 0, 1.52)) for x, v in zip(q[:, 0], y)])[:, 2]
        return np.column_stack([q[:, 0], y, np.minimum(z+.022, 1.60)])

    def tube(n):
        s = 1 if n == 'l' else -1
        f_, _ = way(person, n)

        def f(q):
            turn_ = -q[:, 0]*s/c['sleeve']*np.pi
            o, _, up, ahead = f_(q[:, 1]-.040)
            r = np.interp(q[:, 1], [0, .2, c['long']], [.066, .062, .048])[:, None]
            return o+r*(np.cos(turn_)[:, None]*up+np.sin(turn_)[:, None]*ahead)
        return f
    return [over if x.name == 'yoke' else tube(x.name[-1]) if x.name.startswith('sleeve') else (lambda q, name=x.name: shell(q, name)) for x in pattern]


def outward(sewn, person):
    """Turn every triangle so that it is seen from outside."""
    c = sewn.p[sewn.t].mean(1)
    n = np.cross(sewn.p[sewn.t[:, 1]]-sewn.p[sewn.t[:, 0]], sewn.p[sewn.t[:, 2]]-sewn.p[sewn.t[:, 0]])
    for i, x in enumerate(sewn.pieces):
        on = sewn.piece == i
        if x.name.startswith('sleeve'):
            line = way(person, x.name[-1])[0](np.linspace(-.05, .5, 60))[0]
            away = c[on]-line[np.argmin(np.linalg.norm(c[on][:, None]-line[None], axis=2), 1)]
        elif x.name == 'yoke':
            away = np.array([[0, 0, 1.]])
        else:
            away = (c[on]-[0, -.02, 0])*[1, 1, 0]
        if (n[on]*away).sum() < 0:
            sewn.t[on] = sewn.t[on][:, ::-1]
            sewn.corner[on] = sewn.corner[on][:, ::-1]


def neckline(person, solid, long):
    """Where the seam of the collar lies: round the root of the neck, higher behind, a little open in front."""
    c = np.array([0, -.028])
    turn_ = np.linspace(-np.pi, np.pi, 121)       # 0 is straight ahead
    height = np.interp(abs(turn_), [0, .5, 1.0, 1.5, 2.2, np.pi], [1.488, 1.503, 1.540, 1.566, 1.574, 1.577])
    line = []
    for x, z in zip(turn_, height):
        d = Vector((np.sin(x), -np.cos(x), 0))
        h = solid.tree.ray_cast(Vector((*c, z)), d, .25)[0]
        line.append(h[:] if h else line[-1])
    line = smoothed(line, 8)
    out = np.column_stack([np.sin(turn_), -np.cos(turn_), np.zeros(121)])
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
    total = length(q)
    return lambda s: np.column_stack([np.interp(np.where(s >= 0, total/2-s, -total/2-s), far, x) for x in q.T])


def creases(sewn):
    """Folds that the shirt has got used to, as heights over its flat pieces."""
    rng = np.random.default_rng(9)
    k = rng.normal(0, 1, (40, 2))
    k = k/np.linalg.norm(k, axis=1, keepdims=True)*(2*np.pi/rng.uniform(.045, .10, 40))[:, None]
    a = rng.uniform(0, 2*np.pi, 40)
    out = []
    for i, x in enumerate(sewn.pieces):
        h = .0015*np.sin((x.q+[i*.7, 0])@k.T+a).sum(1)/math.sqrt(20)
        if x.name.startswith('sleeve'):
            # Rays from the armpit, and rings where the elbow bends.
            u, v = x.q[:, 0]/CUT['shirt']['sleeve'], x.q[:, 1]
            s = 1 if x.name[-1] == 'l' else -1
            # Between the folds the cloth is wide and round, the folds themselves are narrow.
            fold = lambda x: (.5+.5*np.sin(x))**2.2*2-.7
            h += .0042*fold(v*2*np.pi/.066+2.4*u*s+.9*np.sin(u*5+s))*smooth(.07, .16, v)*(1-smooth(.30, .40, v))*(.30+.70*smooth(.05, .7, abs(u)))
            h += .0042*fold(v*2*np.pi/.040+1.8*np.sin(u*3.7+s)+s)*smooth(.30, .37, v)*(1-smooth(.46, .53, v))
            h += .0030*fold(v*2*np.pi/.034+1.6*np.sin(u*2.9-s)+2)*smooth(.47, .52, v)*(1-smooth(.555, .59, v))
            h *= 1-smooth(CUT['shirt']['long']-.02, CUT['shirt']['long'], v)
        elif x.name.startswith('front'):
            h *= smooth(.02, .06, abs(x.q[:, 0]))
        elif x.name == 'yoke':
            h *= .5
        out.append(h)
    h, n = np.zeros(sewn.n), np.zeros(sewn.n)
    np.add.at(h, sewn.index, np.concatenate(out))
    np.add.at(n, sewn.index, 1)
    return h/n


def eased(p, t, rounds, much):
    """Draws points towards the middle of their neighbours. calmed() follows the normals, and those say nothing where
    cloth is folded back: every round would make it worse."""
    e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
    e = np.concatenate([e, e[:, ::-1]])
    count = np.maximum(np.bincount(e[:, 0], minlength=len(p)), 1)[:, None]
    for _ in range(rounds):
        mean = np.column_stack([np.bincount(e[:, 0], p[e[:, 1], i], len(p)) for i in range(3)])/count
        p = p+(mean-p)*.5*much[:, None]
    return p


def spread(p, t, sleeves, turns=6):
    """Single triangles that still lie folded back are drawn out, with what is next to them."""
    mine = np.zeros(len(p), bool)
    mine[sleeves] = True
    for _ in range(turns):
        f = unit(np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]]))
        folded = (f[:, None]*surface_normals(p, t)[t]).sum(2).min(1) < .25
        much = np.zeros(len(p))
        much[t[folded & mine[t].all(1)]] = 1
        for _ in range(2):
            wide = np.zeros(len(p))
            for i in range(3):
                np.maximum.at(wide, t[:, i], much[t].max(1))
            much = np.maximum(much, wide*.6)
        p = eased(p, t, 3, much*mine)
    return p


def bent(p, v):
    """On which side of the arm a place on a sleeve lies: 1 in the crook, -1 on the elbow's point."""
    high, elbow, low = (p[abs(v-x) < .02].mean(0) for x in (.15, .325, .50))
    lines = np.linspace(v.min(), v.max(), 24)
    middle = np.array([p[abs(v-x) < .02].mean(0) for x in lines])
    out = p-np.column_stack([np.interp(v, lines, middle[:, i]) for i in range(3)])
    return unit(out)@unit(((high+low)/2-elbow)[None])[0]


def pressed(shirt, ps):
    """Folds that stand out on the sleeves, below the shoulder and round the elbow. The simulated cloth irons most of
    them out. They only go outwards, away from the arm, and leave the crook alone, where they would cut each other."""
    ps, up = ps.copy(), surface_normals(ps, shirt.t)
    ridge = lambda x: (.5+.5*np.sin(x))**2.6
    names = [x.name for x in shirt.pieces]
    for s, n in ((1, 'l'), (-1, 'r')):
        q, ids = shirt.pieces[names.index('sleeve_'+n)].q, shirt.of('sleeve_'+n)
        u, v = q[:, 0]/CUT['shirt']['sleeve']*s, q[:, 1]
        outer = 1-smooth(-.35, .35, bent(ps[ids], v))
        # Long ones slant down from the shoulder, short ones lie across the elbow. No two are of one length.
        a = ridge(v*2*np.pi/.074+4.2*u+.8*np.sin(6*u+s))*smooth(.085, .15, v)*(1-smooth(.23, .28, v))*(.45+.55*ridge(3.1*u+s))
        b = ridge(v*2*np.pi/.037+2.0*np.sin(4.1*u+s))*smooth(.255, .295, v)*(1-smooth(.375, .43, v))*(.40+.60*ridge(5.3*u+2*s))
        c = ridge(v*2*np.pi/.045+1.7*np.sin(3.3*u-s)+1)*smooth(.42, .46, v)*(1-smooth(.50, .54, v))
        ps[ids] = ps[ids]+up[ids]*((.0058*a*(.35+.65*outer)+.0060*b*outer+.0030*c*outer)[:, None])
    return ps


def shirt():
    """The shirt is put on with the arms as at rest. Then they come to where the notebook is held."""
    person = tailor(NAME)
    c = CUT['shirt']
    fig = man(person)
    world = standing(person)
    keys = dict(out=np.tile(np.eye(3), (27, 1, 1)), stand=world, ahead=person.moment('police.listen', 2., 'Pier')[:, :3, :3])
    trunk = fig['t'][fig['arm'][fig['t']].min(1) < .62]
    arms = fig['t'][fig['arm'][fig['t']].max(1) > .30]
    rest = Solid(fig['p'], fig['t'])
    state = None
    for step in ((.020,) if coarse else (.020, .0118)):
        clock = time.time()
        pattern, form = shirt_pattern(step)
        sewn = Sewn(pattern, placed(person, rest, pattern))
        outward(sewn, person)
        first = state is None
        if not first:
            sewn.p = finer(*state, sewn)
        piece = np.array([x.name for x in pattern])[sewn.piece]
        mid = sewn.flat[sewn.corner].mean(1)
        double = np.char.startswith(piece, 'front') & (abs(mid[:, 0]) < c['lap'])
        yoke = piece == 'yoke'
        cloth = Cloth(sewn.p, sewn.t, sewn.flat, sewn.corner, c['mass']*(1+double*1.5+yoke*1.), c['bend']*(1+double*6+yoke*2))
        sleeve = np.unique(sewn.t[np.char.startswith(piece, 'sleeve')])
        rest_ = np.setdiff1d(np.arange(sewn.n), sleeve)
        ring = [sewn.seams['neck_r'][0], sewn.seams['neck_y'][0], sewn.seams['neck_l'][0]]
        ring = np.concatenate([ring[0], ring[1][::-1][1:], ring[2][::-1][1:]])
        long_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring_flat(sewn), axis=0), axis=1))]
        line = neckline(person, rest, long_[-1])(long_-long_[-1]/2)
        hold = np.full(len(ring), .25)
        # The end of each sleeve is held by the cuff.
        for n in 'lr':
            ids = sewn.seams['cuff_'+n][0]
            x = sewn.pieces[[y.name for y in pattern].index('sleeve_'+n)]
            q = x.q[next(ids for side, ids in x.sides if side == 'cuff_'+n)]
            f_, wrist = way(person, n)
            s = 1 if n == 'l' else -1
            turn_ = -q[:, 0]*s/c['end']*np.pi
            o, _, up, ahead = f_(np.full(len(q), wrist-c['cuff']+.004))
            at = o+.0365*(np.cos(turn_)[:, None]*up+np.sin(turn_)[:, None]*ahead)
            ring, line, hold = np.r_[ring, ids[:-1]], np.r_[line, at[:-1]], np.r_[hold, np.full(len(ids)-1, .03 if first else .25)]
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
        # The vest comes between the arm and the trunk later on.
        side = Layer(sleeve, sewn.t[~np.char.startswith(piece, 'sleeve')], .009, skip=away < .045)
        side.masses = cloth.w
        folds = Apart(np.arange(sewn.n), rings(cloth.e, sewn.n, 2), step*.75)
        names = [x.name for x in pattern]
        flap = sewn.pieces[names.index('front_l')].q
        flap = np.setdiff1d(sewn.of('front_l')[(flap[:, 0] < .035) & (flap[:, 1] < c['opening']+.004)], sewn.of('front_r'))
        cover = Layer(flap, sewn.t[(piece == 'front_r') & (mid[:, 0] > -.05) & (mid[:, 1] < c['opening']+.03)], .0025, reach=.025, side=-1)
        cover.masses = cloth.w
        dt, every = (1/700, 12) if step > .013 else (1/1000, 16)
        phases = [(500, 'out', 'out', 1.5, 8), (1000, 'out', 'stand', 9.8, 3), (300, 'stand', 'stand', 9.8, 3)]
        phases = phases if first else [(500, 'stand', 'ahead', 9.8, 3), (700, 'ahead', 'stand', 9.8, 3), (400, 'stand', 'stand', 9.8, 12)]
        if coarse:
            phases += [(300, 'stand', 'stand', 9.8, 12)]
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
    np.savez(trials/('shirt-coarse.npz' if coarse else 'shirt.npz'), p=p, step=step, world=world)
    photo(person, fig, [('uniform', *corners(sewn, p))], ['bust', 'bustside', 'bustback', 'whole'], trials/'shirt', between(person, world, world, 1), size=(700, 850))


# ---------------------------------------------------------------- the vest

class Ruled(Piece):
    """A flat piece whose net has lines in it, so that it can be cut along them. `lines` are chains of points."""
    def __init__(it, name, sides, counts, step, lines=(), near=.45):
        it.name, it.st = name, lambda q: q
        rim, spans = [], []
        for side, line, back in sides:
            n = counts.setdefault(side, max(1, round(length(np.asarray(line))/step)))
            q = spaced(line, n)
            spans.append((side, len(rim), n, back))
            rim += list((q[::-1] if back else q)[:-1])
        rim = np.array(rim)
        m = len(rim)
        low, high = rim.min(0), rim.max(0)
        rows = np.arange(low[1], high[1]+step, step*.866)
        cols = np.arange(low[0]-step, high[0]+step, step)
        grid = np.concatenate([np.column_stack([cols+(i % 2)*step/2, np.full(len(cols), y)]) for i, y in enumerate(rows)])
        inside, far = within(grid, [np.concatenate([rim, rim[:1]])]), away_from(grid, [np.concatenate([rim, rim[:1]])])
        grid = grid[inside & (far > .62*step)]
        # A line that runs out over the rim ends in a point of the rim, which moves there. Pieces that are sewn together
        # have the same points along their seam, so they still fit.
        rim, chains = rim.copy(), []
        for line in lines:
            ok = within(line, [np.concatenate([rim, rim[:1]])])
            if ok.all():
                chains.append(line)
                continue
            i = 0
            while i < len(line):
                if not ok[i]:
                    i += 1
                    continue
                j = i
                while j+1 < len(line) and ok[j+1]:
                    j += 1
                run = line[i:j+1]
                for a, b in ((i, i-1), (j, j+1)):
                    if 0 <= b < len(line):
                        p, d = line[a], line[b]-line[a]
                        e = np.roll(rim, -1, 0)-rim
                        det = d[0]*e[:, 1]-d[1]*e[:, 0]
                        with np.errstate(divide='ignore', invalid='ignore'):
                            u = ((rim[:, 0]-p[0])*e[:, 1]-(rim[:, 1]-p[1])*e[:, 0])/det
                            v = ((rim[:, 0]-p[0])*d[1]-(rim[:, 1]-p[1])*d[0])/det
                        hit = np.flatnonzero((u > -1e-9) & (u < 1+1e-9) & (v >= 0) & (v < 1))
                        k = hit[np.argmin(u[hit])]
                        at = (k+int(v[k] > .5)) % m
                        rim[at] = p+d*u[k]
                        run = run[np.linalg.norm(run-rim[at], axis=1) > .45*step]
                        run = np.concatenate([rim[at:at+1], run] if b < a else [run, rim[at:at+1]])
                chains.append(run)
                i = j+1
        edges, extra = [(i, (i+1) % m) for i in range(m)], [rim]
        k = m
        lines = chains
        for line in lines:
            edges += [(k+i, k+i+1) for i in range(len(line)-1)]
            extra.append(line)
            k += len(line)
        if len(lines):
            grid = grid[(away_from(grid, lines) > near*step) & (away_from(grid, [np.concatenate([rim, rim[:1]])]) > .5*step)]
        q = np.concatenate(extra+[grid])
        from mathutils.geometry import delaunay_2d_cdt
        v, _, f, was, _, _ = delaunay_2d_cdt([Vector(x) for x in q], edges, [], 1, 1e-6)
        it.q = np.array([x[:] for x in v])
        it.t = np.array(f)
        mid = it.q[it.t].mean(1)
        it.t = it.t[within(mid, [np.concatenate([rim, rim[:1]])])]
        new = np.zeros(len(q), int)
        for i, old in enumerate(was):
            new[[o for o in old if o < len(q)]] = i
        e1, e2 = it.q[it.t[:, 1]]-it.q[it.t[:, 0]], it.q[it.t[:, 2]]-it.q[it.t[:, 0]]
        it.t = it.t[abs(e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]) > 1e-10]
        it.sides = []
        for side, first, n, back in spans:
            ids = new[(first+np.arange(n+1)) % m]
            it.sides.append((side, ids[::-1] if back else ids))


def within(q, loops):
    """Which places lie inside closed lines, counted so that a hole in a letter is outside again."""
    inside = np.zeros(len(q), bool)
    for line in loops:
        for a, b in zip(line, line[1:]):
            cross = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
            with np.errstate(divide='ignore', invalid='ignore'):
                inside ^= cross & (q[:, 0] < (b[0]-a[0])*(q[:, 1]-a[1])/(b[1]-a[1])+a[0])
    return inside


def word(text, high, most, middle, weight=.022, step=.004, spaced_=1.05):
    """The outlines of a word on a flat piece, `high` metres tall but at most so wide, as closed lines."""
    c = bpy.data.curves.new('Word', 'FONT')
    c.body, c.align_x, c.align_y, c.dimensions, c.fill_mode, c.offset, c.space_character, c.resolution_u = text, 'CENTER', 'CENTER', '2D', 'NONE', weight, spaced_, 5
    o = bpy.data.objects.new('Word', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    q = np.array([v.co[:2] for v in m.vertices])
    after = {}
    for e in m.edges:
        a, b = e.vertices
        after.setdefault(a, []).append(b)
        after.setdefault(b, []).append(a)
    bpy.data.objects.remove(o)
    q = (q-(q.min(0)+q.max(0))/2)*min(high/np.ptp(q[:, 1]), most/np.ptp(q[:, 0]))*[1, -1]+middle
    loops, left = [], set(after)
    while left:
        i = left.pop()
        line = [i]
        while True:
            more = [j for j in after[line[-1]] if j in left]
            if not more:
                break
            left.discard(more[0])
            line.append(more[0])
        line = q[line+[line[0]]]
        # No side is longer than a thread of the net, and no two points lie on each other.
        out = []
        for a, b in zip(line, line[1:]):
            n = max(1, int(np.ceil(np.linalg.norm(b-a)/step)))
            out += [a+(b-a)*x/n for x in range(n)]
        keep = [out[0]]
        for x in out[1:]:
            if np.linalg.norm(x-keep[-1]) > .0006:
                keep.append(x)
        loops.append(np.array(keep+[keep[0]]))
    return loops


def hems():
    c = CUT['vest']
    return c['length'][0], c['length'][1]


def bands(name):
    """Where the silver bands run on a piece: (from, to) across and down. They end at the edges of the piece."""
    c = CUT['vest']
    F = hems()[name == 'back']
    half, low, high = c['band'], F-c['low'], F-c['high']
    out = [('low', (-1, 1), (low-half, low+half)), ('high', (-1, 1), (high-half, high+half))]
    for s in ((1,) if name == 'front_l' else (-1,) if name == 'front_r' else (1, -1)):
        x = np.sort(s*np.array([c['brace']-half, c['brace']+half]))
        out.append(('brace', tuple(x), (-1, high-half)))
    return out


def on_band(name, q):
    """How far places are inside a band. Outside them the number is negative."""
    out = np.full(len(q), -9.)
    for what, (x0, x1), (y0, y1) in bands(name):
        out = np.maximum(out, np.minimum(np.minimum(q[:, 0]-x0, x1-q[:, 0]), np.minimum(q[:, 1]-y0, y1-q[:, 1])))
    return out


def writing(name):
    c, k = CUT['vest'], 1.0765
    F, B_ = hems()
    if name == 'front_l':
        return word('POLIS', .0245*k, .092, (.0685, F-c['high']-c['band']-.0215), weight=.026, step=.004)
    if name == 'back':
        # One reads it from behind, where his left is on the left.
        return [x*[-1, 1] for x in word('POLIS', .066*k, .226, (0, B_-c['high']-c['band']-.050), weight=.036, step=.006, spaced_=1.0)]
    return []


def vest_pattern(step, ruled=False):
    """Two fronts that a zip holds together, and a back."""
    c = CUT['vest']
    neck, front, nape, tip = c['neck'], c['front'], c['nape'], np.array(c['tip'])
    F, K = hems()
    under = np.array([c['chest'], c['under']])
    # Both side seams are as long, whatever front and back are.
    side = lambda L: np.array([under, [c['hem'], L]])
    vee = bezier((0, front), (neck*.40, front*.70), (neck*.92, front*.34), (neck, 0))
    arm_f = bezier(tip, (c['across'][0]-.010, .13), (c['across'][0]+.004, c['under']+.002), under)
    arm_b = bezier(tip, (c['across'][1]-.004, .13), (c['across'][1]+.006, c['under']+.002), under)
    counts, pieces = {}, []
    flip = np.array([-1, 1])

    def made(name, sides):
        lines = []
        if ruled:
            for what, (x0, x1), (y0, y1) in bands(name):
                if what == 'brace':
                    lines += [spaced([[x, -.02], [x, y1]], round((y1+.02)/step)) for x in (x0, x1)]
                else:
                    lines += [spaced([[-.36, y], [.36, y]], round(.72/step)) for y in (y0, y1)]
            # Where a brace meets the upper band there is no edge: it is one with it.
            lines += writing(name)
        return Ruled(name, sides, counts, step, lines)
    for s, n in ((1, 'l'), (-1, 'r')):
        m = np.array([s, 1])
        pieces.append(made('front_'+n, [
            ('neck_'+n, vee*m, False), ('shoulder_'+n, np.array([[neck, 0], tip])*m, False), ('armf_'+n, arm_f*m, False),
            ('side_'+n, side(F)*m, False), ('hemf_'+n, np.array([[c['hem'], F], [0, F]])*m, False), ('middle', np.array([[0, front], [0, F]]), True)]))
    nape_ = bezier((neck, 0), (neck*.86, nape*.8), (neck*.5, nape), (0, nape))
    nape_ = np.concatenate([nape_, (nape_*flip)[::-1][1:]])
    edge = np.array([[neck, 0], tip])
    pieces.append(made('back', [
        ('nape', nape_, True), ('shoulder_l', edge, False), ('armb_l', arm_b, False), ('side_l', side(K), False),
        ('hemb', np.array([[c['hem'], K], [-c['hem'], K]]), False), ('side_r', side(K)*flip, True), ('armb_r', arm_b*flip, True), ('shoulder_r', edge*flip, True)]))
    return pieces


def onto_shirt(shirt, ps, ns, lift):
    """Where the vest begins: as the shirt beneath it, a little farther out."""
    c = CUT['shirt']
    laid = {x.name: Laid(shirt, ps, ns, np.zeros((len(ps), 27)), x.name) for x in shirt.pieces if not x.name.startswith('sleeve')}
    along = unit(np.array(c['tip'])-[c['neck'], 0])
    out = np.array([-along[1], along[0]])

    def f(name):
        def g(q):
            at = np.zeros((len(q), 3))
            # The vest is wider than the shirt. Its sides begin where those of the shirt are.
            q = q*np.column_stack([1-(1-c['chest']/CUT['vest']['chest'])*smooth(.05, .25, q[:, 1]), np.ones(len(q))])
            if name == 'back':
                on = q[:, 1] < c['yoke']
                at[on] = laid['yoke'](q[on], lift)[0]
                at[~on] = laid['back'](q[~on], lift)[0]
                return at
            s = 1 if name[-1] == 'l' else -1
            r = q*[s, 1]
            deep = (r-[c['neck'], 0])@out
            on = deep < c['forward']
            at[on] = laid['yoke']((r[on]-2*deep[on][:, None]*out)*[s, 1], lift)[0]
            at[~on] = laid[name](q[~on], lift)[0]
            return at
        return g
    return f


def waisted(person, m):
    """The dark trousers in the pose, and the belt round them: the place at an angle from the front (his left is positive),
    a height over its middle and a distance from it, and the axes there."""
    d = np.load(trials/'trousers.npz')
    v, t = d['trousers_v'].astype(float), d['trousers_t']
    w = np.zeros((len(v), 27))
    np.put_along_axis(w, v[:, 20:24].astype(int), v[:, 24:28], 1)
    w /= w.sum(1, keepdims=True)
    p = person.skinned(m, w, v[:, :3])
    k, waist = person.k, float(d['waist'])
    z, j = waist-.006*k, person.joints
    axis = j['spine'][:2]+[0, -.01*k]
    a, r = person.round_the(z, tree(p, t), axis, 96, .016)
    r = r+.0045
    a, r = np.r_[a, np.pi], np.r_[r, r[0]]

    def at(x, up=0., out=0.):
        x = np.broadcast_to(np.asarray(x, float), np.broadcast_shapes(np.shape(x), np.shape(up), np.shape(out)))
        R = np.interp((x+np.pi) % (2*np.pi)-np.pi, a, r)+out
        return np.stack([axis[0]+R*np.sin(x), axis[1]-R*np.cos(x), z+np.broadcast_to(up, x.shape)], -1)

    def axes(x):
        side = unit(at(x+.10)-at(x-.10))
        return np.column_stack([side, [0, 0, 1.], np.cross(side, [0, 0, 1.])])
    return dict(p=p, t=t, w=w, v=v, at=at, axes=axes, z=z, waist=waist, wide=.050*k)


def girdle(belt, thick=.0045, columns=76):
    """The belt as a closed band with rounded edges."""
    a = np.linspace(-np.pi, np.pi, columns, endpoint=False)
    h = belt['wide']/2
    form = [(-h, -.003), (-h, thick*.5), (-h*.90, thick), (h*.90, thick), (h, thick*.5), (h, -.003)]
    g = np.array([belt['at'](a, y, x) for y, x in form])
    towards = np.array([belt['at'](a, 0, 1.)-belt['at'](a, 0, 0)]*len(form))
    p, n, t = net(g, towards, True)
    return p, n, t, np.column_stack([np.tile(a*.16, len(form)), np.repeat([y for y, _ in form], columns)]), np.repeat([h-abs(y) for y, _ in form], columns)


def hung_up(person, ps, shirt, ws):
    """The joints of what hangs on the trunk: nothing of the arms, little of the shoulders."""
    names = np.array([x.name for x in shirt.pieces])
    trunk = Solid(ps, shirt.t[~np.char.startswith(names[shirt.piece], 'sleeve')])
    B = person.B

    def f(q):
        w = follows(trunk, ws, q)
        w[:, limbs(person)] = 0
        k = .20+.45*smooth(1.40, 1.52, q[:, 2])
        for s in 'lr':
            w[:, B['chest']] += w[:, B['clavicle_'+s]]*(1-k)
            w[:, B['clavicle_'+s]] *= k
        w[:, B['chest']] += np.maximum(1-w.sum(1), 0)*(w.sum(1) < .5)
        return w/w.sum(1, keepdims=True)
    return f


def fallen(person):
    """The shirt as it hangs, and what belongs to it."""
    d = np.load(trials/('shirt-coarse.npz' if coarse else 'shirt.npz'))
    fig = man(person)
    pattern, form = shirt_pattern(float(d['step']))
    s = Sewn(pattern, placed(person, Solid(fig['p'], fig['t']), pattern))
    outward(s, person)
    m = between(person, d['world'], d['world'], 1)
    return fig, s, form, tucked(person, d['p'], m), m


def tucked(person, p, m):
    """The end of the shirt goes down into the trousers."""
    belt = waisted(person, m)
    c = belt['at'](np.linspace(0, 2*np.pi, 64, endpoint=False)).mean(0)
    d = p-c
    r = np.linalg.norm(d[:, :2], axis=1)
    x = np.arctan2(d[:, 0], -d[:, 1])
    most = np.linalg.norm((belt['at'](x)-c)[:, :2], axis=1)-.0085
    k = (1-smooth(.030, .075, p[:, 2]-belt['z']))*np.maximum(r-most, 0)/np.maximum(r, 1e-6)
    p = p.copy()
    p[:, :2] -= d[:, :2]*k[:, None]
    return p


def vest():
    """The vest falls over the shirt and the belt. It is stiff, and most where the bands are sewn on."""
    clock = time.time()
    person = tailor(NAME)
    fig, shirt, form, ps, m = fallen(person)
    c = CUT['vest']
    ps = calmed(ps, shirt.t)
    ns = surface_normals(ps, shirt.t)
    names = np.array([x.name for x in shirt.pieces])
    sleeve = np.char.startswith(names[shirt.piece], 'sleeve')
    # Of the sleeves only the round of the shoulder carries it. The rest of the arm hangs beside it.
    holes = np.concatenate([shirt.seams[a+n][0] for a in ('armf_', 'army_', 'armb_') for n in 'lr'])
    mid = ps[shirt.t].mean(1)
    near = np.min([np.linalg.norm(mid[:, None]-ps[holes][None, i::16], axis=2).min(1) for i in range(16)], 0)
    use = ~sleeve | (near < .045) & (ns[shirt.t].mean(1)[:, 2] > .35) & (mid[:, 2] > 1.485)
    belt = waisted(person, m)
    b, _, bt, _, _ = girdle(belt)
    lies = Solid(np.concatenate([ps, b]), np.concatenate([shirt.t[use], bt+len(ps)]))
    pattern = vest_pattern(.022 if coarse else .0125)
    start = onto_shirt(shirt, ps, ns, .012)
    v = Sewn(pattern, [start(x.name) for x in pattern])
    turned_right(v, v.p, lies)
    mid = v.flat[v.corner].mean(1)
    silver = np.concatenate([on_band(x.name, mid[v.piece == i]) > 0 for i, x in enumerate(pattern)])
    zip_ = np.array([x.name[0] == 'f' for x in pattern])[v.piece] & (abs(mid[:, 0]) < c['flap'])
    cloth = Cloth(v.p, v.t, v.flat, v.corner, c['mass']*(1+silver*.8+zip_*1.5), c['bend']*(1+silver*2.5+zip_*5), seam=3.)
    # It has lain folded in a car, and hangs in shallow waves.
    rng = np.random.default_rng(4)
    k = rng.normal(0, 1, (24, 2))*[1.5, .7]
    k = k/np.linalg.norm(k, axis=1, keepdims=True)*(2*np.pi/rng.uniform(.09, .19, 24))[:, None]
    a = rng.uniform(0, 2*np.pi, 24)
    high = np.concatenate([.0042*np.sin((x.q+[i*.9, 0])@k.T+a).sum(1)/math.sqrt(12)*smooth(.02, .06, abs(x.q[:, 0]) if x.name[0] == 'f' else np.full(len(x.q), .1))
                           - .0028*np.exp(-((x.q[:, 1]-.335)/.010)**2)+.0022*np.exp(-((abs(x.q[:, 0])-.075)/.008)**2)*(x.name == 'back') for i, x in enumerate(pattern)])
    h, n = np.zeros(v.n), np.zeros(v.n)
    np.add.at(h, v.index, high)
    np.add.at(n, v.index, 1)
    cloth.remember(v.p+surface_normals(v.p, v.t)*(h/n)[:, None], np.full(v.n, .8))
    cloth.ready()
    print('vest', v.n, 'points', len(v.t), 'triangles', flush=True)
    on = Contact(lies, np.arange(v.n), .0055, rub=.45, reach=.10)
    folds = Apart(np.arange(v.n), rings(cloth.e, v.n, 2), .009)
    dt, every = 1/900, 14
    for count, gravity, drag in (((300, 1., 8), (700, 9.8, 3), (400, 9.8, 10)) if not coarse else ((300, 1., 8), (500, 9.8, 4), (300, 9.8, 12))):
        for i in range(count//every):
            on.look(cloth.p)
            folds.look(cloth.p)
            for _ in range(every):
                cloth.step(dt, gravity, drag, [folds, on])
        l = np.linalg.norm(cloth.p[cloth.e[:, 0]]-cloth.p[cloth.e[:, 1]], axis=1)/cloth.long
        print('  %5.1f s, moves %.3f m/s, threads %.3f..%.3f' % (time.time()-clock, np.linalg.norm(cloth.v, axis=1).mean(), *np.quantile(l, [.01, .99])), flush=True)
    p = cloth.p
    for n in ('hemf_l', 'hemf_r', 'hemb'):
        z = p[v.seams[n][0]][:, 2]
        print('  %s hangs at %.3f..%.3f, the belt from %.3f to %.3f' % (n, z.min(), z.max(), belt['z']-belt['wide']/2, belt['z']+belt['wide']/2))
    np.savez(trials/('vest-coarse.npz' if coarse else 'vest.npz'), p=p, step=.022 if coarse else .0125)
    q, t, st, n = corners(v, p)
    colour = np.tile(YELLOW, (len(q), 1))
    for i, x in enumerate(pattern):
        a = slice(v.first[i], v.first[i+1])
        colour[a] = np.where(on_band(x.name, x.q)[:, None] > 0, SILVER, YELLOW)
    photo(person, fig, [('uniform', *corners(shirt, ps)), ('vest', q, t, st, n, colour), ('leather', b, bt, 0*b[:, :2], surface_normals(b, bt), BLACK)],
          ['bust', 'bustside', 'bustback'], trials/'vest', m, size=(700, 850))


# ---------------------------------------------------------------- everything that a needle does

def solid_part(name, kind, a, w, tone):
    """What person.brick, turned or cord give, as a part."""
    p, t = a[0], np.asarray(a[1])
    n = a[2] if len(a) > 2 else even_normals(p, t)
    return part(name, kind, p, n, t, np.column_stack([p[:, 0]+.7*p[:, 1], -p[:, 2]]), w, tone=tone)


def tube(line, radius, sides=6, twist=None):
    """A round thread along a line, with an even frame. Points, triangles and normals."""
    line = np.asarray(line, float)
    d = unit(np.gradient(line, axis=0))
    a = unit(np.cross(d, [.21, .13, .97] if twist is None else twist))
    b = np.cross(d, a)
    x = np.linspace(0, 2*np.pi, sides, endpoint=False)
    out = a[:, None]*np.cos(x)[None, :, None]+b[:, None]*np.sin(x)[None, :, None]
    p, n, t = net(line[:, None]+out*np.broadcast_to(radius, len(line))[:, None, None], out, True)
    return p, t, out.reshape(-1, 3)


def loops_of(t, n):
    """The open edges of a net as closed lines of points, and the triangle beside each edge."""
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    key = np.sort(e, 1)
    key = key[:, 0]*n+key[:, 1]
    _, i, c = np.unique(key, return_inverse=True, return_counts=True)
    e = e[c[i.ravel()] == 1]
    after = dict(e.tolist())
    out = []
    while after:
        first = next(iter(after))
        line = [first]
        while True:
            j = after.pop(line[-1])
            if j == first:
                break
            line.append(j)
        out.append(np.array(line))
    return out


def binding(p, n, w, line, wide, tone):
    """A dark ribbon folded round an edge of the vest. `line` runs round it with the cloth on its left."""
    q, o, j = p[line], n[line], w[line]
    e = np.roll(q, -1, 0)-q
    side = unit(np.cross(o+np.roll(o, -1, 0), e))        # into the cloth from each edge
    d = unit(side+np.roll(side, 1, 0))
    # In a corner the ribbon is mitred.
    d = d/np.maximum((d*side).sum(1, keepdims=True), .55)
    form = [(1., .0002), (.98, .0015), (.5, .0021), (.06, .0016), (-.06, -.0002), (.12, -.0014), (1., -.0014)]
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.concatenate([q, q[:1]]), axis=0), axis=1))]
    q, o, d, j, far = (np.concatenate([x, x[:1]]) if len(x) == len(line) else x for x in (q, o, d, j, far))
    g = np.array([q+d*x*wide+o*h for x, h in form])
    towards = np.array([o*np.sign(h) for x, h in form])
    P, N, t = net(g, towards)
    x = np.array([f[0] for f in form])
    st = np.column_stack([np.repeat(x*wide, len(q)), np.tile(far, len(form))])
    away = np.repeat(np.minimum(1-x, 9)*wide, len(q))
    away[np.repeat(np.array([h for _, h in form]) < 0, len(q))] = .08
    return part('binding', 'tape', P, N, t, st, np.tile(j, (len(form), 1)), hem=away, tone=tone)


def cuffs(person, own, m, poses):
    """The cuffs: even bands round the wrists that hang a little, with a button. Also a ring for the end of each sleeve."""
    c = CUT['shirt']
    parts, ends = [], {}
    x = np.linspace(-np.pi, np.pi, 57)
    for s in 'lr':
        f, wrist = way(person, s)
        stations = np.linspace(-c['cuff']-.114, .004, 21)
        o, along, up, ahead = f(wrist+stations)
        out = np.cos(x)[None, :, None]*up[:, None]+np.sin(x)[None, :, None]*ahead[:, None]
        # A cuff is stiff and has the same joints all the way round. A wrist that turns inside it needs room, so the arm
        # is measured in every pose, as the cuff sees it.
        near = np.linalg.norm(own[0]-f(np.full(1, wrist-c['cuff']*.5))[0], axis=1) < .05
        w = own[1][near & (own[1][:, limbs(person)].sum(1) > .5)].mean(0)
        w = four(w[None])[0]
        close = np.linalg.norm(own[0]-f(np.full(1, wrist-.09))[0], axis=1) < .20
        faces = own[2][close[own[2]].all(1)]
        r = np.zeros(out.shape[:2])
        for pose in [m]+poses[::2]:
            M = np.einsum('j,jkl->kl', w, pose)
            skin = tree((person.skinned(pose, own[1], own[0])-M[:3, 3])@np.linalg.inv(M[:3, :3]).T, faces)
            for i in range(len(o)):
                for k in range(len(x)-1):
                    h = skin.ray_cast(Vector(o[i]+out[i, k]*.07), Vector(-out[i, k]), .07)[0]
                    r[i, k] = max(r[i, k], np.linalg.norm(np.array(h)-o[i]) if h else .024)
        r[:, -1] = r[:, 0]
        for _ in range(6):
            r[:, :-1] = np.maximum(r[:, :-1], (np.roll(r[:, :-1], 1, 1)+np.roll(r[:, :-1], -1, 1))/2)
            r[:, -1] = r[:, 0]
        bare_ = r.copy()
        r = np.maximum.accumulate(r[::-1])[::-1]
        r = np.maximum(r, r[:, :-1].mean(1, keepdims=True)*.90)
        M = np.einsum('j,jkl->kl', w, m)[:3, :3]
        low = M.T@np.array([0, 0, -1.])
        hang = (1+unit(out)@unit(low))/2
        r = r+.0040+.0060*hang**1.5+.0008*np.sin(3*x+1)
        r[:, -1] = r[:, 0]
        # The end of the sleeve is gathered inside.
        ends[s] = r, bare_, stations, x, w
        # One edge of the opening lies over the other, on the side of the little finger.
        lap = -np.pi*.52 if s == 'l' else -np.pi*.48
        y = np.r_[lap, lap+np.linspace(0, 2*np.pi, 64)[1:-1], lap+2*np.pi]
        over = .0024*np.exp(-(y-lap)/.55)
        radius = lambda a, z: np.array([np.interp((a+np.pi) % (2*np.pi)-np.pi, x, np.array([np.interp(z, stations, r[:, k]) for k in range(len(x))]))])[0]
        cu = c['cuff']
        rows = [(-cu-.004, -.0010), (-cu-.004, .0006), (-cu-.0032, .0013), (-cu+.002, .0017), (-cu*.7, .0015), (-cu*.4, .0014), (-.004, .0016), (.0022, .0014), (.0040, .0005), (.0040, -.0006), (.0028, -.0014), (-.012, -.0016)]
        g, towards = [], []
        for z, h in rows:
            o_, _, up_, ahead_ = f(np.full(len(y), wrist+z))
            q = np.cos(y)[:, None]*up_+np.sin(y)[:, None]*ahead_
            g.append(o_+q*(radius(y, z)+h+over)[:, None])
            towards.append(q*np.sign(h))
        g = np.array(g)
        p, n, t = net(g, np.array(towards))
        z, h = np.array(rows).T
        hem = np.minimum(np.minimum(z+cu+.004, .004-z)[:, None], (y-lap)[None]*.034)
        hem = np.where(h[:, None] > .001, np.maximum(hem, 0), .08)
        a = part('cuffs', 'uniform', p, n, t, np.column_stack([np.tile(y*.034, len(rows)), np.repeat(z, len(y))]), w, hem=hem.ravel(), tone=np.array(NAVY)*1.03)
        a['side'] = np.repeat(np.where(h > .0011, 1., 0.), len(y))
        # The edge that lies on top has a thickness.
        i = np.arange(3, 8)*len(y)
        q = np.concatenate([p[i], p[i]-np.repeat((n[i[2]]*.0032)[None], len(i), 0)])
        e = np.arange(len(i)-1)
        f_ = np.concatenate([np.column_stack([e, e+1, e+len(i)]), np.column_stack([e+1, e+1+len(i), e+len(i)])])
        away = unit(p[i[2]]-p[i[2]+3])
        nn = np.cross(q[f_[0][1]]-q[f_[0][0]], q[f_[0][2]]-q[f_[0][0]])
        b = part('cuffs', 'uniform', q, np.tile(away, (len(q), 1)), f_ if nn@away > 0 else f_[:, ::-1], (0, 0), w, tone=np.array(NAVY)*.9)
        b['side'][:] = 0
        a = joined([a, b])
        o_, al, up_, ahead_ = f(np.full(1, wrist-cu*.5))
        at = lap+.30
        q = (np.cos(at)*up_+np.sin(at)*ahead_)[0]
        F = np.column_stack([al[0], np.cross(q, al[0]), q])
        d = solid_part('buttons', 'button', person.turned([(.0050, .0004), (.0056, .0012), (.0050, .0022), (.0036, .0017), (.0001, .0016)], 12, F, o_[0]+q*(radius(np.array([at]), -cu*.5)[0]+.0014+.0024*np.exp(-.30/.55))), w, (.050, .055, .070))
        for v in (a, d):
            parts.append(posed(person, v, m))
    return parts, ends


def posed(person, a, m):
    """A part made at rest, brought into the pose in which the rest is sewn."""
    w = four(a['w'])
    blend = np.einsum('ij,jkl->ikl', w, m)[:, :3, :3]
    return dict(a, p=person.skinned(m, w, a['p']), n=unit(np.einsum('ikl,il->ik', blend, a['n'])), w=w)


def notebook(person):
    """The pad in the left palm and the pen in the right hand, where cast.py has them: the acts reach for these places."""
    parts = []
    hand = lambda s: np.eye(27)[person.B['hand_'+s]]
    o, up, out, _, m = person.hold(person.joints, 'l')
    F = np.column_stack([np.cross(up, out), up, out])
    c = o+(up*.095+out*.030)*m
    left = hand('l')

    def card(name, kind, size, z, colour, corner, bevel, top=True):
        """A flat block with round corners."""
        a, b = size[0]/2, size[1]/2
        x = np.linspace(0, np.pi/2, 5)
        rim = np.concatenate([np.column_stack([sx*(a-corner)+corner*np.cos(x+q), sy*(b-corner)+corner*np.sin(x+q)]) for sx, sy, q in ((1, 1, 0), (-1, 1, np.pi/2), (-1, -1, np.pi), (1, -1, 1.5*np.pi))])
        inner = rim*(1-bevel/np.linalg.norm(rim, axis=1, keepdims=True))
        h = size[2]/2
        rows = [(inner, -h), (rim, -h+bevel), (rim, h-bevel), (inner, h)]
        n = unit(rim)
        k = len(rim)
        q = np.concatenate([np.column_stack([r, np.full(k, y)]) for r, y in rows]+[[[0, 0, -h]], [[0, 0, h]]])
        nn = np.concatenate([np.column_stack([n*.5, np.full(k, -.8)]), np.column_stack([n, np.full(k, -.2)]), np.column_stack([n, np.full(k, .2)]), np.column_stack([n*(.5 if top else .01), np.full(k, .8)]), [[0, 0, -1]], [[0, 0, 1]]])
        i, j = np.arange(k), (np.arange(k)+1) % k
        f = np.concatenate([np.concatenate([np.column_stack([i+r*k, j+r*k, j+(r+1)*k]), np.column_stack([i+r*k, j+(r+1)*k, i+(r+1)*k])]) for r in range(3)]
                           + [np.column_stack([j, i, np.full(k, 4*k)])]+([np.column_stack([i+3*k, j+3*k, np.full(k, 4*k+1)])] if top else []))
        q = c+out*z+q@F.T
        return part(name, kind, q, unit(nn@F.T), f, (0, 0), left, tone=colour)
    parts.append(card('pad', 'leather', (.086, .138, .0022), -.0082, (.012, .012, .014), .005, .0006))
    paper = card('paper', 'print', (.082, .134, .0082), -.0021, (.70, .69, .65), .004, .0005, top=False)
    # Many sheets, seen from the edge.
    parts.append(paper)
    # The uppermost sheet. The lines are cut into it, so that they stay clean from afar.
    z = .0020
    ys = [.0665]
    lines = [.0540-.0082*i for i in range(14)]
    tones = []
    for y in lines:
        tones += [(.72, .71, .67), (.33, .42, .56)]
        ys += [y+.00022, y-.00022]
    ys.append(-.0665)
    tones.append((.72, .71, .67))
    xs = np.array([-.0405, -.0302, -.0298, .0405])
    q, t, tone, k = [], [], [], 0
    for y0, y1, colour in zip(ys, ys[1:], tones):
        for i, (x0, x1) in enumerate(zip(xs, xs[1:])):
            q += [[x0, y0, z], [x0, y1, z], [x1, y1, z], [x1, y0, z]]
            t += [[k, k+1, k+2], [k, k+2, k+3]]
            tone += [(.55, .20, .20) if i == 1 else colour]*4
            k += 4
    parts.append(part('paper', 'print', c+np.array(q)@F.T, np.tile(out, (k, 1)), t, (0, 0), left, tone=np.array(tone)))
    # A few lines written by hand. Nobody can read them.
    rng = np.random.default_rng(5)
    for y, words in ((lines[1], (.012, .020, .009)), (lines[2], (.016, .010, .021)), (lines[3], (.013, .018))):
        x = -.0275
        for long in words:
            u = np.arange(0, long, .00065)
            high = .0011*np.sin(u*2*np.pi/.0026+rng.uniform(0, 6))+.0006*np.sin(u*2*np.pi/.0061+rng.uniform(0, 6))
            tall = np.convolve(rng.uniform(0, 1, len(u)) > .86, [.5, 1, .5], 'same')*.0016
            g = np.column_stack([x+u, y+.0016+high+tall, np.full(len(u), z+.00016)])
            d = unit(np.gradient(g, axis=0))
            s = np.cross([0, 0, 1.], d)*.00026
            r = np.stack([g-s, g+s], 1)
            p, n, t = net(c+r.reshape(-1, 3).reshape(len(u), 2, 3)@F.T, out)
            parts.append(part('paper', 'print', p, np.tile(out, (len(p), 1)), t, (0, 0), left, tone=(.030, .040, .105)))
            x += long+.0042
    # The spiral at the top: doubled wire through holes.
    for x in np.linspace(-.0355, .0355, 13):
        a = np.linspace(-.35, 2*np.pi-1.0, 9)
        q = np.column_stack([x+.0008*np.sin(a*.5), .0672+.0066*np.sin(a), -.0030+.0066*np.cos(a)])
        parts.append(solid_part('wire', 'metal', tube(c+q@F.T, .00080, 3, F[:, 0]), left, (.42, .42, .43)))
        s = np.linspace(0, 2*np.pi, 7)[:-1]
        q = np.concatenate([[[x, .0622, z+.0001]], np.column_stack([x+.0015*np.cos(s), .0622+.0015*np.sin(s), np.full(6, z+.0001)])])
        parts.append(part('paper', 'print', c+q@F.T, np.tile(out, (7, 1)), [[0, 1+i, 1+(i+1) % 6] for i in range(6)], (0, 0), left, tone=(.05, .05, .055)))
    # The pen.
    o, ahead, palm, thumb, m = person.hold(person.joints, 'r')
    nib = o+(ahead*.118+palm*.088+person.joints['across_r']*.030)*m
    d = unit(o+(ahead*.052+palm*.030+thumb*.052)*m-nib)
    a = unit(np.cross(d, palm))
    F = np.column_stack([a, np.cross(d, a), d])
    right = hand('r')
    blue = (.012, .020, .070)
    body = [(.0003, 0), (.0005, .0008), (.0008, .0030), (.0011, .0032), (.0024, .0100), (.0030, .0125)]
    barrel = [(.0030, .0125), (.0041, .0160), (.0043, .020), (.0044, .035), (.0044, .070), (.0044, .092), (.0044, .0925)]
    cap = [(.0047, .0925), (.0049, .0935), (.0049, .120), (.0048, .1375), (.0044, .1392), (.0030, .1400), (.0001, .1402)]
    for profile, kind, tone in ((body, 'metal', (.45, .45, .46)), (barrel, 'rubber', blue), (cap, 'rubber', blue)):
        parts.append(solid_part('pen' if kind == 'rubber' else 'wire', kind, person.turned(profile, 14, F, nib), right, tone))
    for at, wide in ((.0925, .0051), (.0165, .0044)):
        parts.append(solid_part('wire', 'metal', person.turned([(wide-.0006, at-.0010), (wide, at-.0006), (wide, at+.0006), (wide-.0006, at+.0010)], 14, F, nib), right, (.45, .45, .46)))
    clip = [(.0048, .134), (.0062, .1345), (.0068, .131), (.0066, .110), (.0056, .099), (.0062, .096)]
    q = np.array([nib+F[:, 1]*-r+d*h for r, h in clip])
    q = np.array([[v+a*x for x in (-.0011, .0011)] for v in q])
    p, n, t = net(q, -F[:, 1])
    parts.append(rimmed(part('wire', 'metal', p, n, t, (0, 0), right, tone=(.45, .45, .46)), .0007, 'all'))
    return parts


def grille(F, at, wide, high, count, w):
    """Slots before a loudspeaker. They are dark stripes on a flat plate: nobody sees how deep they are."""
    q, t, tone, k = [], [], [], 0
    y = np.linspace(high/2, -high/2, 2*count)
    for i, (a, b) in enumerate(zip(y, y[1:])):
        q += [[-wide/2, a], [-wide/2, b], [wide/2, b], [wide/2, a]]
        t += [[k, k+1, k+2], [k, k+2, k+3]]
        tone += [[.003]*3 if i % 2 else [.034, .034, .036]]*4
        k += 4
    return part('radio', 'rubber', at+np.array(q)@F[:, :2].T, np.tile(F[:, 2], (k, 1)), t, np.array(q), w, tone=np.array(tone))


def gear(person, belt, wb, vest, wv):
    """The belt with its buckle and what hangs on it. Everything is plain: no badge and no number."""
    at, axes = belt['at'], belt['axes']
    parts = []
    p, n, t, st, hem = girdle(belt)
    under = Solid(belt['p'], belt['t'])
    joints = lambda q: four(follows(under, belt['w'], np.atleast_2d(q)))
    parts.append(part('belt', 'leather', p, n, t, st, joints(p), hem=hem, tone=BLACK))
    c = at(np.linspace(0, 2*np.pi, 64, endpoint=False)).mean(0)
    turn_ = np.arctan2(vest[:, 0]-c[0], -(vest[:, 1]-c[1]))
    far = np.linalg.norm((vest-c)[:, :2], axis=1)

    def beyond(x, half, top):
        """How far the end of the vest stands out from the belt there."""
        near = (abs((turn_-x+np.pi) % (2*np.pi)-np.pi) < half) & (vest[:, 2] < top)
        if not near.any():
            return 0.
        return max(0., (far[near]-np.linalg.norm((at(turn_[near])-c)[:, :2], axis=1)).max())

    def hung(name, kind, x, size, down=0., bevel=.004, tone=BLACK, out=0., steps=2):
        F = axes(x)
        q = at(x, 0, size[2]/2+.0050+out)-np.array([0, 0, down])
        a = solid_part(name, kind, person.brick(size, bevel, steps, F, q), joints(at(x))[0], tone)
        parts.append(a)
        return F, q, joints(at(x))[0]

    def loop(x, wide):
        """A keeper: the strap on the back of a pouch, over the belt."""
        F = axes(x)
        parts.append(solid_part('belt', 'leather', person.brick((wide, belt['wide']+.008, .0030), .0012, 2, F, at(x, 0, .0060)), joints(at(x))[0], (.013, .013, .014)))

    def pouch(x, size, down):
        """A pouch with a flap and a snap."""
        F, q, w = hung('pouches', 'leather', x, size, down, .0055, (.0125, .0125, .0135))
        a, b, d = size
        # The flap goes over the top and down over a third of the front.
        s = np.array([(-d/2+.002, b/2-.004), (-d/2+.001, b/2+.0015), (-d/2+.004, b/2+.0032), (0, b/2+.0036), (d/2-.004, b/2+.0032), (d/2+.0016, b/2-.001), (d/2+.0026, b/2-.006), (d/2+.0024, b/2-.022), (d/2+.0024, b/2-.034), (d/2+.0026, b/2-.040)])
        cols = np.array([-.5, -.46, 0, .46, .5])*(a+.0016)
        g = []
        for i, (z, y) in enumerate(s):
            # Its lower edge is rounded.
            lower = np.array([.010, .003, 0, .003, .010])*max(0, (i-7)/2)
            g.append([q+F[:, 0]*u+F[:, 1]*(y+l)+F[:, 2]*z for u, l in zip(cols, lower)])
        g = np.array(g)
        away = np.array([[F[:, 1]*.6+F[:, 2]*.6]*5]*len(s))
        p, n, t = net(g, away)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]
        hem = np.minimum(np.repeat((run[-1]-run)[:, None], 5, 1), (a/2-abs(cols))[None])
        parts.append(rimmed(part('pouches', 'leather', p, n, t, np.stack([np.repeat(cols[None], len(s), 0), np.repeat(run[:, None], 5, 1)], -1).reshape(-1, 2), w, hem=hem.ravel(), tone=(.0125, .0125, .0135)), .0018))
        o = q+F[:, 1]*(b/2-.029)+F[:, 2]*(d/2+.0024)
        G = np.column_stack([F[:, 0], F[:, 1], F[:, 2]])
        parts.append(solid_part('snaps', 'metal', person.turned([(.0056, 0), (.0054, .0011), (.0036, .0021), (.0001, .0018)], 10, G, o), w, (.060, .060, .063)))

    k = person.k
    # The buckle: two halves of black plastic that click together.
    F = axes(0.)
    w0 = joints(at(0.))[0]
    parts.append(solid_part('buckle', 'rubber', person.brick((.056*k, .047*k, .0095), .0030, 3, F, at(0., 0, .0088)), w0, (.020, .020, .021)))
    parts.append(solid_part('buckle', 'rubber', person.brick((.026*k, .030*k, .0030), .0012, 2, F, at(0., 0, .0140)), w0, (.030, .030, .032)))
    for s in (-1, 1):
        parts.append(solid_part('buckle', 'rubber', person.brick((.0050, .030*k, .0110), .0018, 2, F, at(0., 0, .0092)+F[:, 0]*s*.0275*k), w0, (.013, .013, .014)))
        parts.append(solid_part('belt', 'leather', person.brick((.010, belt['wide']+.005, .0032), .0012, 2, axes(s*.30), at(s*.30, 0, .0062)), joints(at(s*.30))[0], (.013, .013, .014)))
    for x, size, down in ((.62, (.060, .082, .030), .016), (-.55, (.045, .074, .026), .013), (-.95, (.045, .074, .026), .013), (2.55, (.080, .088, .032), .016)):
        pouch(x, size, down)
    # A torch in its ring, behind on the right.
    x = -2.35
    F, w = axes(x), joints(at(x))[0]
    o = at(x, 0, .0230)
    G = np.column_stack([F[:, 0], F[:, 2], -F[:, 1]])
    G[:, 1] = np.cross(G[:, 2], G[:, 0])
    parts.append(solid_part('gear', 'rubber', person.turned([(.0001, -.030), (.0165, -.029), (.0180, -.026), (.0180, -.004), (.0150, .004), (.0135, .010), (.0135, .098), (.0125, .101), (.0001, .102)], 14, G, o), w, (.014, .014, .015)))
    parts.append(solid_part('pouches', 'leather', person.turned([(.0140, -.012+.012), (.0172, .013), (.0176, .030), (.0172, .046), (.0140, .047)], 14, G, o), w, BLACK))
    # The radio on his left hip.
    x, size = 1.12, (.056, .108, .034)
    spare = beyond(x, .30, belt['z']+.075)+.001
    loop(x, .030)
    F, q, w = hung('radio', 'rubber', x, size, .018, .0045, (.013, .013, .014), spare)
    parts.append(solid_part('radio', 'rubber', person.brick((.046, .034, .0024), .0010, 2, F, q+F[:, 1]*-.022+F[:, 2]*(size[2]/2+.0006)), w, (.022, .022, .024)))
    parts.append(grille(F, q+F[:, 1]*.025+F[:, 2]*(size[2]/2+.0006), .036, .028, 7, w))
    top = q+F[:, 1]*size[1]/2
    G = np.column_stack([F[:, 0], F[:, 2], -F[:, 1]])
    G[:, 1] = np.cross(G[:, 2], G[:, 0])
    G[:, 2] *= -1
    G[:, 1] *= -1
    for u, r, h in ((-.010, .0070, .012), (.004, .0055, .010)):
        parts.append(solid_part('radio', 'rubber', person.turned([(r*.92, -.002), (r, .001), (r, h-.0015), (r*.85, h), (.0001, h+.0002)], 14, G, top+F[:, 0]*u), w, (.017, .017, .018)))
    parts.append(solid_part('radio', 'rubber', person.turned([(.0060, -.002), (.0062, .004), (.0058, .022), (.0046, .030), (.0042, .080), (.0038, .104), (.0026, .108), (.0001, .109)], 12, G, top+F[:, 0]*.019), w, (.012, .012, .013)))
    socket = top+F[:, 0]*-.022+F[:, 2]*.004
    # The holster on his right hip. Only the grip of what is in it can be seen.
    x = -1.42
    spare = beyond(x, .30, belt['z']+.075)+.001
    loop(x, .034)
    F, q, w = hung('pouches', 'leather', x, (.050, .150, .036), .072, .010, (.0125, .0125, .0135), .004+spare)
    parts.append(solid_part('pouches', 'leather', person.brick((.056, .050, .040), .008, 2, F, q+[0, 0, .056]), w, (.0135, .0135, .0145)))
    tilt = np.array([[math.cos(.42), math.sin(.42), 0], [-math.sin(.42), math.cos(.42), 0], [0, 0, 1]])
    parts.append(solid_part('gear', 'rubber', person.brick((.028, .070, .025), .008, 2, F@tilt, q+[0, 0, .102]-F[:, 0]*.004), w, (.016, .016, .018)))
    parts.append(solid_part('pouches', 'leather', person.brick((.018, .034, .0030), .0012, 2, F, q+[0, 0, .060]+F[:, 2]*.0215), w, BLACK))
    parts.append(solid_part('snaps', 'metal', person.turned([(.0056, 0), (.0054, .0011), (.0036, .0021), (.0001, .0018)], 10, F, q+[0, 0, .052]+F[:, 2]*.0230), w, (.060, .060, .063)))
    return parts, socket, w


def microphone(person, vest, wv, socket, w_socket, m):
    """The hand microphone of the radio, clipped to the vest, and its curled cable down to the hip."""
    k = person.k
    parts = []
    j = person.skinned(m, np.eye(27)[[person.B['upper_l']]], person.joints['upper_l'][None])[0]
    h = vest.tree.ray_cast(Vector((.128*k, -.8, j[2]-.085*k)), Vector((0, 1, 0)), 1.)
    o, d = np.array(h[0]), np.array(h[1])
    d = unit(vest.n[vest.t[h[2]]].mean(0)*.6+d*.4)
    side = unit(np.cross([0, 0, 1.], d))
    F = np.column_stack([side, np.cross(d, side), d])
    w = four(follows(vest, wv, o[None]))[0]
    c = o+d*.0155
    black = (.013, .013, .014)
    add = lambda a, tone=black, kind='rubber': parts.append(solid_part('radio' if kind == 'rubber' else 'snaps', kind, a, w, tone))
    add(person.brick((.043, .060, .0220), .0065, 3, F, c))
    add(person.brick((.036, .030, .0040), .0018, 1, F, c+d*.0105+F[:, 1]*.010), (.018, .018, .019))
    parts.append(grille(F, c+d*.0128+F[:, 1]*.0100, .029, .024, 7, w))
    # The button on the side, a small lamp, and the clip behind.
    add(person.brick((.0050, .026, .012), .0018, 2, F, c-F[:, 0]*.0215+F[:, 1]*.006), (.024, .024, .026))
    add(person.turned([(.0022, 0), (.0022, .0008), (.0014, .0014), (.0001, .0015)], 10, F, c+d*.0106+F[:, 1]*-.014+F[:, 0]*.012), (.10, .012, .010))
    add(person.brick((.016, .046, .0040), .0014, 2, F, c-d*.0130+F[:, 1]*.012), black)
    neck = c-F[:, 1]*.030
    add(person.turned([(.0046, -.002), (.0048, .003), (.0036, .014), (.0032, .018)], 12, np.column_stack([F[:, 0], -F[:, 2], -F[:, 1]]), neck))
    # The way of the cable over the vest, down to the radio.
    a = neck-F[:, 1]*.017
    line = [neck-F[:, 1]*.008, a]
    for u in np.linspace(.06, .93, 26):
        x = a[0]+(socket[0]-a[0])*u**1.5+.010*math.sin(u*math.pi)
        y = a[1]+(socket[1]-a[1])*u
        z = a[2]+(socket[2]+.016-a[2])*u
        q = np.array([x, y, z])
        # It lies on the vest where that is in the way.
        for _ in range(2):
            high, _, _, n = beneath(q[None], vest, .12)
            if high[0] < .0075:
                q = q+n[0]*(.0075-high[0])
        line.append(q)
    line += [socket+[0, 0, .012], socket+[0, 0, .001]]
    line = smoothed(np.array(line), 3)
    line = spaced(line, 900)
    for _ in range(4):
        high, _, _, n = beneath(line, vest, .03)
        line = smoothed(line+n*np.clip(.0068-high, 0, .02)[:, None], 12)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    long = far[-1]
    turns = int(long/.0066)
    s = np.linspace(0, long, turns*7)
    at = np.column_stack([np.interp(s, far, x) for x in line.T])
    d = unit(np.gradient(at, axis=0))
    u = unit(np.cross(d, [.3, -.9, .1]))
    v = np.cross(d, u)
    wide = .0042*smooth(.004, .022, s)*smooth(.004, .022, long-s)
    x = s/long*turns*2*np.pi
    coil = at+(u*np.cos(x)[:, None]+v*np.sin(x)[:, None])*wide[:, None]
    p, t, n = tube(coil, .0014, 3)
    # It goes with the vest above and with the belt at its end.
    own = smoothed(follows(vest, wv, at), 20)
    f = smooth(.55, 1., s/long)[:, None]
    own = own*(1-f)+w_socket*f
    parts.append(solid_part('cable', 'rubber', (p, t, n), np.repeat(own, 3, 0), (.012, .012, .013)))
    print('  cable %.2f m long, %d turns' % (long, turns))
    return parts


def zip_(laid_l, laid_r, top, low, w=None):
    """The front closure: two dark tapes, sewn on, with the teeth between them and a slider at the top."""
    def on(q, lift):
        q = np.asarray(q, float)
        a, b = laid_l(np.column_stack([np.abs(q[:, 0]), q[:, 1]]), lift), laid_r(np.column_stack([-np.abs(q[:, 0]), q[:, 1]]), lift)
        k = (q[:, 0] < 0)[:, None]
        mid = (abs(q[:, 0]) < 1e-9)[:, None]
        return [np.where(mid, (x+y)/2, np.where(k, y, x)) for x, y in zip(a, b)]
    parts = []
    c = CUT['vest']
    vs = np.linspace(top, low, 60)
    form = [(c['flap'], -.0006), (c['flap']-.0001, .0014), (c['flap']-.0012, .0022), (c['flap']*.62, .0023), (.0042, .0022), (.0034, .0018), (.0022, .0008)]
    for s in (1, -1):
        g = [on(np.column_stack([np.full(60, s*x), vs]), h) for x, h in form]
        p = np.array([a[0] for a in g])
        towards = np.array([a[1] for a in g])
        p, n, t = net(p, towards)
        x = np.array([f[0] for f in form])
        hem = np.minimum(c['flap']-x, np.maximum(x-.0034, 0))
        parts.append(part('zip', 'tape', p, n, t, np.column_stack([np.repeat(x*s, 60), np.tile(vs, len(form))]), np.concatenate([a[2] for a in g]), hem=np.repeat(hem, 60), tone=BINDING))
    # The teeth take turns.
    count = int((low-top-.006)/.0026)
    v = np.linspace(top+.003, low-.003, count)
    odd = np.arange(count) % 2
    cols = [(-.0033, .0013+0*odd), (-.0014, .0018+.0012*odd), (.0014, .0018+.0012*(1-odd)), (.0033, .0013+0*odd)]
    g = [on(np.column_stack([np.full(count, x), v]), h) for x, h in cols]
    p, n, t = net(np.array([a[0] for a in g]), np.array([a[1] for a in g]))
    parts.append(part('teeth', 'rubber', p, n, t, (0, 0), np.concatenate([a[2] for a in g]), tone=(.022, .028, .050)))
    (q, r), (o, _), (w, _) = on(np.array([[0, top+.012], [0, top+.020]]), 0.)
    down = unit(r-q)
    F = np.column_stack([np.cross(-down, o), -down, o])
    F[:, 0] = np.cross(F[:, 1], F[:, 2])
    add = lambda a: parts.append(solid_part('slider', 'metal', a, w, (.30, .30, .31)))
    from_ = tailor_brick
    add(from_((.0092, .0115, .0042), .0014, 2, F, q+o*.0030))
    add(from_((.0042, .0070, .0030), .0010, 2, F, q+o*.0062))
    tilt = unit(down+o*.05)
    G = np.column_stack([F[:, 0], -tilt, np.cross(F[:, 0], -tilt)])
    add(from_((.0052, .0085, .0012), .0004, 1, G, q+o*.0068+tilt*.0060))
    parts.append(solid_part('zip', 'tape', from_((.0072, .0260, .0026), .0011, 2, G, q+o*.0066+tilt*.0220), w, BINDING))
    return parts


def sew():
    """Everything that a needle does, and the way back to the rest pose: cloth.npz."""
    global tailor_brick
    clock = time.time()
    c, cv = CUT['shirt'], CUT['vest']
    person = tailor(NAME)
    tailor_brick = person.brick
    fig, shirt, form, ps, m = fallen(person)
    B = person.B
    poses = [x for _, x in moments(person, 5)]
    names = np.array([x.name for x in shirt.pieces])
    edges = lambda t: np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    skin = person.skinned(m, fig['w'], fig['p'])
    trunk = Solid(skin, fig['t'][fig['arm'][fig['t']].min(1) < .62])
    bare = drawn(person, fig)
    ps = calmed(ps, shirt.t)
    # In the crook of the arm the cloth lies folded back on itself. There it is spread out again.
    crook = np.zeros(len(ps))
    for n in 'lr':
        q, ids = shirt.pieces[list(names).index('sleeve_'+n)].q, shirt.of('sleeve_'+n)
        crook[ids] = smooth(.24, .29, q[:, 1])*(1-smooth(.37, .42, q[:, 1]))*smooth(-.25, .30, bent(ps[ids], q[:, 1]))
    ps = eased(ps, shirt.t, 14, crook)
    ps = spread(pressed(shirt, ps), shirt.t, sleeves=np.unique(np.concatenate([shirt.of('sleeve_'+n) for n in 'lr'])))

    # The shirt goes with the skin beneath it, softly.
    on_sleeve = np.char.startswith(names[shirt.piece], 'sleeve')
    sleeves = np.unique(shirt.t[on_sleeve])
    ws = follows(trunk, fig['w'], ps)
    own = bare[0]
    ws[sleeves] = follows(Solid(person.skinned(m, own[1], own[0]), own[2]), own[1], ps[sleeves])
    q, on_arm = person.relax(edges(shirt.t), ws, 10), np.zeros((len(ps), 1))
    on_arm[sleeves] = 1
    on_arm = person.relax(edges(shirt.t), on_arm, 10)*(on_arm > 0)
    k = smooth(.45, .95, on_arm)
    ws = person.relax(edges(shirt.t), ws, 2)*k+q*(1-k)
    ws /= ws.sum(1, keepdims=True)
    # The sleeves end inside the cuffs. The last row goes there and draws the folds before it along. Nothing before the
    # cuff stands out farther than its edge lets it.
    bands_, ends = cuffs(person, own, m, poses)
    ring = np.zeros(len(ps))
    wide = lambda v: c['sleeve']+(c['end']-c['sleeve'])*(v-form['cap'])/(c['long']-form['cap'])
    for s in 'lr':
        r, bare_, stations, x, w = ends[s]
        piece = shirt.pieces[list(names).index('sleeve_'+s)]
        ids, v = shirt.of('sleeve_'+s), piece.q[:, 1]
        turn_ = -piece.q[:, 0]*(1 if s == 'l' else -1)/wide(v)*np.pi
        f, wrist = way(person, s)
        M = np.einsum('j,jkl->kl', w, m)

        def radius(a, z, r=r):
            i, j = np.clip((z-stations[0])/(stations[1]-stations[0]), 0, len(stations)-1.001), np.clip((a-x[0])/(x[1]-x[0]), 0, len(x)-1.001)
            b, d = i % 1, j % 1
            i, j = i.astype(int), j.astype(int)
            return (r[i, j]*(1-d)+r[i, j+1]*d)*(1-b)+(r[i+1, j]*(1-d)+r[i+1, j+1]*d)*b
        q = (ps[ids]-M[:3, 3])@np.linalg.inv(M[:3, :3]).T
        last = np.flatnonzero(v > c['long']-1e-6)
        last = last[np.argsort(turn_[last])]
        z = np.full(len(last), -c['cuff']+.012)
        o, _, up, ahead = f(wrist+z)
        out = np.cos(turn_[last])[:, None]*up+np.sin(turn_[last])[:, None]*ahead
        move = o+out*(radius(turn_[last], z)-.0026)[:, None]-q[last]
        k = smooth(c['long']-.055, c['long']-.002, v)[:, None]
        q = q+np.column_stack([np.interp(turn_, turn_[last], move[:, i]) for i in range(3)])*k
        near = np.flatnonzero(v > c['long']-.12)
        o, along, up, ahead = f(np.full(len(near), wrist-c['cuff']))
        z = ((q[near]-o)*along).sum(1)-c['cuff']
        for _ in range(2):
            o, along, up, ahead = f(wrist+z)
            z += ((q[near]-o)*along).sum(1)
        out = q[near]-o
        out -= along*(out*along).sum(1, keepdims=True)
        far = np.linalg.norm(out, axis=1)
        turned = np.arctan2((out*ahead).sum(1), (out*up).sum(1))
        edge = -c['cuff']-.004
        most = radius(turned, np.maximum(z, edge))-.0026+np.maximum(0, edge-.004-z)*1.2
        least = np.where(z > stations[0], radius(turned, z, bare_)+.0030, 0)
        q[near] += out*((np.clip(far, np.minimum(least, most), most)-far)/np.maximum(far, 1e-6))[:, None]
        ps[ids] += (q@M[:3, :3].T+M[:3, 3]-ps[ids])*(smooth(c['long']-.13, c['long']-.10, v))[:, None]
        k = smooth(c['long']-.075, c['long']-.020, v)
        ring[ids] = np.maximum(ring[ids], k)
        ws[ids] = ws[ids]*(1-k[:, None])+w*k[:, None]
    print('  weights %.0f s' % (time.time()-clock), flush=True)

    # Room for the skin in all that he does.
    # Most of that skin is never drawn, see mask(). More room would only spoil the folds.
    ps = roomy(person, ps, shirt.t, ws, m, bare, poses, .0030, only=np.flatnonzero(ring < .5), most=.0035, rounds=2)
    dark = waisted(person, m)
    ns = surface_normals(ps, shirt.t)

    # The vest, cut anew with the bands and the letters as lines in its net.
    d = np.load(trials/('vest-coarse.npz' if coarse else 'vest.npz'))
    plain = vest_pattern(float(d['step']))
    pv = calmed(d['p'], Sewn(plain, [lambda q: np.column_stack([q, 0*q[:, 0]])]*3).t, 2)
    v = Sewn(plain, [lambda q: np.column_stack([q, 0*q[:, 0]])]*3)
    v.p = pv
    lies = Solid(ps, shirt.t[~on_sleeve])
    turned_right(v, v.p, lies)
    nv = surface_normals(v.p, v.t)
    laid = {x.name: Laid(v, v.p, nv, np.zeros((v.n, 27)), x.name) for x in plain}
    fine = vest_pattern(.0125 if not coarse else .02, True)
    v = Sewn(fine, [lambda q, n=x.name: laid[n](q)[0] for x in fine])
    turned_right(v, v.p, lies)
    # The weave of the net would show at its edges. They are evened.
    pv = v.p
    wv = hung_up(person, ps, shirt, ws)(pv)
    wv = person.relax(edges(v.t), wv, 25)
    wv /= wv.sum(1, keepdims=True)
    inner = [(person.back(ps, four(ws), m), four(ws), shirt.t)]
    pv = roomy(person, pv, v.t, wv, m, inner, poses, .0036, alike=.35, most=.012, rounds=5)
    nv = surface_normals(pv, v.t)
    laid = {x.name: Laid(v, pv, nv, wv, x.name) for x in fine}
    print('  the vest has %d triangles, %.0f s' % (len(v.t), time.time()-clock), flush=True)

    parts = []
    st = np.concatenate([x.q for x in fine])
    rim = np.concatenate([away_from(x.q, sides_of(x, *[s for s, _ in x.sides if not s.startswith(('shoulder', 'side', 'middle'))])) for x in fine])
    sewn_ = np.concatenate([away_from(x.q, sides_of(x, *[s for s, _ in x.sides if s.startswith(('shoulder', 'side'))])) for x in fine])
    mid = st[v.corner].mean(1)
    kind = np.zeros(len(v.t), int)
    deep = np.zeros(len(st))
    for i, x in enumerate(fine):
        on = v.piece == i
        silver = on_band(x.name, mid[on]) > 0
        letter = within(mid[on], writing(x.name)) if len(writing(x.name)) else np.zeros(on.sum(), bool)
        kind[on] = np.where(silver, 1, np.where(letter, 2, 0))
        deep[v.first[i]:v.first[i+1]] = on_band(x.name, x.q)
    yellow = worn(YELLOW, st, rim, 7, edge=.10, patch=.16)
    cloth = part('vest', 'vest', pv[v.index], nv[v.index], v.corner, st, wv[v.index], rim, sewn_, yellow)
    # The vest goes on a little beneath the bands, deeper and deeper, so that it stays there when it is drawn coarsely.
    under_ = (kind == 1) & (deep[v.corner].min(1) < 1e-6)
    a = kept(cloth, (kind != 1) | under_)
    used = np.unique(v.corner[(kind != 1) | under_])
    a['p'] = a['p']-a['n']*(.0022*smooth(0, .009, deep[used]))[:, None]
    parts.append(a)
    # The letters are a film on top. As part of the vest they would melt away when it is drawn coarsely.
    l = dict(kept(cloth, kind == 2), name='letters', kind='print')
    l['tone'][:], l['hem'][:], l['seam'][:] = (.010, .015, .032), .08, .08
    l['p'] = l['p']+l['n']*.0011
    parts.append(l)
    b = dict(kept(cloth, kind == 1), name='bands', kind='reflective')
    used = np.unique(v.corner[kind == 1])
    b['hem'] = np.minimum(np.maximum(deep[used], 0), .08)
    b['seam'] = np.full(len(used), .08)
    b['tone'] = worn(SILVER, b['st'], b['hem'], 8, edge=.12, patch=.10)
    b['p'] = b['p']+b['n']*.0009
    parts.append(rimmed(b, .0017))
    for line in loops_of(v.t, v.n):
        parts.append(binding(pv, nv, wv, line, cv['bind'], BINDING))
    assert sum(x['name'] == 'binding' for x in parts) == 4, 'the vest has holes'
    print('  %d edges are bound' % sum(x['name'] == 'binding' for x in parts))
    top = cv['front']+.0040
    parts += zip_(laid['front_l'], laid['front_r'], top, hems()[0]-.0065)

    # ---- the shirt, as far as one sees it
    hem, seam = [], []
    good = dict(front=('armf_',), back=('side_', 'armb_'), yoke=('yoke', 'shoulder_', 'army_'), sleeve=())
    for x in shirt.pieces:
        what = x.name.split('_')[0]
        hem.append(away_from(x.q, sides_of(x, 'hemf_l', 'hemf_r', 'hemb')))
        seam.append(away_from(x.q, sides_of(x, *[s if s == 'yoke' else s+n for s in good[what] for n in 'lr'])))
    hem, seam = np.concatenate(hem), np.concatenate(seam)
    flat = np.concatenate([x.st(x.q) for x in shirt.pieces])
    body = part('shirt', 'uniform', ps[shirt.index], ns[shirt.index], shirt.corner, flat, ws[shirt.index], hem, seam, NAVY)
    body['tone'] = worn(NAVY, shirt.flat+shirt.first.searchsorted(np.arange(len(shirt.flat)), 'right')[:, None]*.7, np.minimum(hem, .08), 3, edge=.0, patch=.05)
    vest_tree, welded = tree(pv, v.t), np.full(v.n, 9.)
    np.minimum.at(welded, v.index, rim)

    def covered(p, n, margin):
        out = np.zeros(len(p), bool)
        for i, (a, b) in enumerate(zip(p.tolist(), n.tolist())):
            h, _, f, _ = vest_tree.ray_cast(Vector(a)-Vector(b)*.002, Vector(b), .10)
            out[i] = h is not None and welded[v.t[f]].min() > margin
        return out
    hide = covered(ps, ns, .028)
    hide[np.setdiff1d(sleeves, np.unique(shirt.t[~on_sleeve]))] = False
    hide |= ps[:, 2] < dark['z']-.030
    hide = hide[shirt.index]
    for s in 'lr':
        i = list(names).index('sleeve_'+s)
        hide[shirt.first[i]:shirt.first[i+1]] |= shirt.pieces[i].q[:, 1] > c['long']-.003
    parts.append(kept(body, ~hide[body['t']].all(1)))
    strip, dots = placket(Laid(shirt, ps, ns, ws, 'front_r'), c)
    strip['name'], strip['kind'] = 'placket', 'uniform'
    strip['tone'][:] = np.array(NAVY)*1.03
    seen = ~covered(strip['p'], strip['n'], .036)
    parts.append(kept(strip, seen[strip['t']].any(1)))
    seen = ~covered(dots['p'], dots['n'], .020)
    dots['tone'] *= .12
    parts.append(kept(dots, seen[dots['t']].any(1)))
    parts += bands_
    # The shoulder straps come out from under the vest and end at the sleeves.
    yoke = Laid(shirt, ps, ns, ws, 'yoke')
    x, y = np.linspace(.192, .2262, 7), np.linspace(-.023, .023, 7)
    for s in (1, -1):
        q = np.array([[s*a, .026+b+(a-.192)*.36] for a in x for b in y])
        p, n, w = yoke(q, .0021)
        p, n, t = net(p.reshape(7, 7, 3), n.reshape(7, 7, 3))
        a = part('straps', 'uniform', p, n, t, np.column_stack([np.tile(y, 7), np.repeat(x, 7)]), w, hem=np.tile(.023-abs(y), 7), tone=np.array(NAVY)*1.04)
        parts.append(rimmed(a, .0022))

    # A pocket for a pen on his left sleeve, the only one that the vest leaves in sight.
    sleeve = Laid(shirt, ps, ns, ws, 'sleeve_l')
    for top, low, half, lift, name in ((.158, .262, .034, .0020, 'pocket'), (.150, .186, .0365, .0046, 'pocket')):
        x, y = np.linspace(-half, half, 8), np.linspace(top, low, 9 if low > .2 else 4)
        q = np.array([[a+.012, b+(.006*(1-abs(a)/half) if low < .2 and b > top+.02 else 0)] for b in y for a in x])
        p, n, w = sleeve(q, lift)
        p, n, t = net(smoothed(p.reshape(len(y), 8, 3), 1), n.reshape(len(y), 8, 3))
        hem = np.minimum((half-abs(q[:, 0]-.012)), np.minimum(q[:, 1]-top+.002, abs(low-q[:, 1])))
        parts.append(rimmed(part(name, 'uniform', p, n, t, q, w, hem=np.maximum(hem, 0), tone=np.array(NAVY)*1.05), .0020 if low > .2 else .0030))

    # ---- the collar lies on all of this
    under = Solid(np.concatenate([ps, pv+nv*.0018]), np.concatenate([shirt.t[~on_sleeve], v.t+len(ps)]))
    under.w = np.concatenate([ws, wv])
    x, tips = collar(person, shirt, ps, ws, under, Solid(person.skinned(m, fig['w'], fig['bare']), fig['t']))
    x['kind'] = 'uniform'
    x['tone'][:] = np.array(NAVY)*1.03
    parts.append(x)
    at, o, up, w, _ = tips[1]
    parts.append(button(at+o*.0014, o, up, .0050, (.050, .055, .070), w, thread=(.03, .035, .05)))

    # ---- trousers, boots, and what he carries
    d = np.load(trials/'trousers.npz')
    for name, what in (('trousers', 'uniform'), ('boots', 'leather')):
        old = 'shoes' if name == 'boots' else name
        g, t = d[old+'_v'].astype(float), d[old+'_t']
        w = np.zeros((len(g), 27))
        np.put_along_axis(w, g[:, 20:24].astype(int), g[:, 24:28], 1)
        w /= w.sum(1, keepdims=True)
        p = person.skinned(m, w, g[:, :3])
        x = part(name, what, p, even_normals(p, t), t, g[:, 8:10], w, g[:, 19], tone=g[:, 16:19])
        if name == 'trousers':
            # Where the legs meet the cloth is drawn even.
            g_ = same_place(g[:, :3])
            first = np.unique(g_, return_index=True)[1]
            f_ = g_[t]
            q = g[first, :3]
            low = q[abs(q[:, 0]) < .012][:, 2].min()
            print('  the legs part at %.3f' % low)
            much = np.exp(-(q[:, 0]/.050)**2-((q[:, 2]-low-.022)/.040)**2)[:, None]
            p_ = p[first]
            for _ in range(60):
                p_ = p_+(person.relax(edges(f_), p_, 1)-p_)*much
            x['p'], x['n'] = p_[g_], even_normals(p_[g_], t)
            x['tone'] = worn(DARK, g[:, 8:10], x['hem'], 51, edge=.20, patch=.10)
            # Seams down both sides of each leg, and slanting pockets.
            rest, line = g[:, :3], np.full(len(g), .08)
            for s in 'lr':
                j = person.joints
                y = np.interp(rest[:, 2], [j[b+'_'+s][2] for b in ('foot', 'calf', 'thigh')], [j[b+'_'+s][1] for b in ('foot', 'calf', 'thigh')])
                across = np.interp(rest[:, 2], [j[b+'_'+s][2] for b in ('foot', 'calf', 'thigh')], [j[b+'_'+s][0] for b in ('foot', 'calf', 'thigh')])
                own_ = rest[:, 0]*across > 0
                line[own_] = np.minimum(line[own_], np.where(abs(rest[own_, 0]-across[own_]) > .035, abs(rest[own_, 1]-y[own_]), .08))
            turn_ = np.arctan2(abs(rest[:, 0]), -(rest[:, 1]-.01))*.155
            line = np.minimum(line, away_from(np.column_stack([turn_, rest[:, 2]]), [np.array([[.085, dark['z']-.02], [.215, dark['z']-.17]])]))
            x['seam'] = np.minimum(line, .08)
            x = kept(x, (p[:, 2] < dark['z']+.010)[t].any(1))
        parts.append(x)
    worn_, socket, w = gear(person, dark, None, pv, wv)
    parts += worn_
    outer = Solid(pv+nv*.0010, v.t)
    parts += microphone(person, outer, wv, socket, w, m)
    parts += [posed(person, x, m) for x in notebook(person)]

    # One part for each name, back in the rest pose.
    order = list(dict.fromkeys(x['name'] for x in parts))
    out, total = {}, 0
    for i, name in enumerate(order):
        some = [y for y in parts if y['name'] == name]
        assert len({y['kind'] for y in some}) == 1, name
        x = joined(some)
        if name in COARSE:
            x = thinned(x, COARSE[name])
        w = four(x['w'])
        blend = np.einsum('ij,jkl->ikl', w, m)[:, :3, :3]
        p, n = person.back(x['p'], w, m), unit(np.einsum('ikl,ik->il', blend, x['n']))
        assert np.isfinite(p).all() and np.isfinite(n).all(), name
        for k, a in dict(p=p, n=n, w=w, t=x['t'], st=x['st'], hem=x['hem'], seam=x['seam'], tone=x['tone'], side=x['side'], kind=x['kind'], part='').items():
            out[k+str(i)] = a.astype('f') if k not in ('t', 'kind', 'part') else np.array(a)
        total += len(x['t'])
        print('  %-9s %-10s %6d points %6d triangles' % (name, x['kind'], len(p), len(x['t'])))
    print('  all', total, 'triangles, %.0f s' % (time.time()-clock))
    nothing = {k: np.zeros(len(x[0]), bool) for k, x in zip(('arms_under', 'head_under'), bare)}
    np.savez(person.folder/'cloth.npz', names=np.array(order), **nothing, **out)


# What is seen from farther off, or is finer than anybody notices: by how many metres it may be off.
COARSE = dict(trousers=.0026, boots=.0026, shirt=.0009, vest=.0008, bands=.0009, binding=.0009, collar=.0005, cuffs=.0005, belt=.0008,
              pouches=.0009, zip=.0004, teeth=.0005, cable=.0004, wire=.0003, radio=.0004, gear=.0006, buckle=.0004, buttons=.0003,
              snaps=.0004, slider=.0002, pocket=.0004, straps=.0004, placket=.0003, paper=.0003, pen=.0003, pad=.0003)


def thinned(x, error):
    """Fewer triangles, found as pack.py finds them."""
    from coarse import coarser
    v = [unit(x['n'])*.004, np.sqrt(np.clip(x['tone'], 0, 1))*.004, x['st']*.4, np.column_stack([x['hem'], x['seam']])*.4]
    t = coarser([x['p']], x['t'], np.concatenate(v, 1), (error,))[0]
    used, t = np.unique(t, return_inverse=True)
    return dict(x, t=t.reshape(-1, 3), **{k: x[k][used] for k in FIELDS})


def mask():
    """Skin so far inside that nobody sees it need never be drawn. Then it cannot come through either."""
    person = tailor(NAME)
    fig = man(person)
    f = person.folder/'cloth.npz'
    d = dict(np.load(f))
    m = stands(person)
    wear = as_hers(wardrobe())
    p, w, t = all_of(wear)
    bare = drawn(person, fig)
    never = well_inside(person, tree(person.skinned(m, w, p), t), bare, m, .030)
    shown = bare_places(person, wear, bare, moments(person), m, never)
    for i, x in enumerate(never):
        x[np.setdiff1d(np.concatenate([a[i] for _, a, _ in shown]), np.concatenate([b[i] for _, _, b in shown])).astype(int)] = True
    under = dict(zip(('arms_under', 'head_under'), never))
    print('  skin that is never drawn:', {k: '%d of %d' % (x.sum(), len(x)) for k, x in under.items()})
    np.savez(f, **{**d, **under})


def stands(person):
    world = np.load(trials/'shirt.npz')['world']
    return between(person, world, world, 1)


def as_hers(wear):
    """The names that the checks in clothes.py look for."""
    return [dict(x, name=dict(cuffs='rolls').get(x['name'], x['name'])) for x in wear]


def wardrobe():
    """The finished clothes, as the game gets them."""
    d = np.load(root/'work/near'/NAME/'cloth.npz')
    return [dict(name=str(name), kind=str(d[f'kind{i}']), **{k: d[k+str(i)].astype(float) for k in FIELDS}, t=d[f't{i}']) for i, name in enumerate(d['names'])]


clothes.wardrobe = wardrobe


def check():
    """Counts in every act what passes through what: points of an outer layer that lie behind the layer beneath it."""
    person = tailor(NAME)
    wear = {x['name']: x for x in wardrobe()}
    for x in wear.values():
        x['w'] = four(x['w'])
    skin = drawn(person, None)
    d = np.load(person.folder/'cloth.npz')

    def cut(p, w, t):
        used, f = np.unique(t, return_inverse=True)
        return p[used], w[used], f.reshape(-1, 3)

    def layer(*names, side=None, turned_=False):
        out = []
        for name in names:
            x = wear[name]
            t = x['t'] if side is None else x['t'][np.isin(x['side'][x['t']], side).all(1)]
            out.append(dict(p=x['p'], w=x['w'], t=t[:, ::-1] if turned_ else t))
        return cut(*all_of(out))
    faces = {n: layer(n) for n in ('shirt', 'vest', 'zip', 'binding', 'belt', 'radio', 'cable', 'pouches', 'gear', 'trousers', 'straps', 'boots')}
    p, w, t = faces['shirt']
    sleeve = w[:, limbs(person)].sum(1) > .5
    # The vest with its bands is one surface. Its bare stuff goes on a little beneath them.
    faces.update({'shirt body': cut(p, w, t[~sleeve[t].any(1)]), 'sleeves': cut(p, w, t[sleeve[t].all(1)]), 'bands': layer('bands', side=1), 'whole vest': layer('vest', 'bands', side=1),
                  'cuffs': layer('cuffs', side=1), 'leaf': layer('collar', side=1), 'under the leaf': layer('collar', side=2), 'its back': layer('collar', side=2, turned_=True)})
    for (a, b, f), k in zip(skin, ('arms', 'head')):
        faces['drawn '+k] = cut(a, four(b), f[~d[k+'_under'][f].all(1)])
        if k == 'arms':
            hand = b[:, limbs(person, 'hand', 'fingers', 'tips')].sum(1) > .5
            faces['hands'] = cut(a, four(b), f[hand[f].all(1)])
    pairs = [('shirt', 'drawn arms'), ('shirt', 'drawn head'), ('cuffs', 'drawn arms'), ('cuffs', 'sleeves'), ('straps', 'shirt'), ('whole vest', 'shirt body'), ('whole vest', 'sleeves'), ('binding', 'sleeves'), ('zip', 'whole vest'), ('leaf', 'its back'),
             ('under the leaf', 'whole vest'), ('under the leaf', 'shirt body'), ('cable', 'whole vest'), ('radio', 'whole vest'), ('pouches', 'whole vest'), ('gear', 'whole vest'), ('whole vest', 'belt'),
             ('belt', 'trousers'), ('sleeves', 'whole vest'), ('cuffs', 'whole vest'), ('hands', 'whole vest'), ('hands', 'pouches'), ('cuffs', 'pouches'), ('sleeves', 'radio'), ('trousers', 'boots')]
    acts, worst, spots = {}, {}, {}
    some = moments(person)
    for what, m in some:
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
            high, tri, share, _ = beneath(q[near], s, .015)
            bad = high < -.0002
            # A sleeve against the waist is two things that touch, not a layer and what it lies on.
            if b in ('drawn arms', 'drawn head') or (a, b) in (('whole vest', 'sleeves'), ('straps', 'shirt')):
                bad &= np.minimum((faces[b][1][s.t[tri]]*share[..., None]).sum(1), w[near]).sum(1) > (.6 if b[:5] == 'drawn' else .3)
            if bad.any():
                rest = np.concatenate([faces[a][0], faces[a][0][t].mean(1)])[near[bad]]
                spots.setdefault((a, b), []).append(np.round(rest/.04).astype(int))
            row[i] += bad.sum()
            if bad.sum() > worst.get((a, b), (0,))[0]:
                worst[a, b] = (bad.sum(), what, round(high[bad].min()*1000, 1))
    print('points of an outer layer behind the one beneath it, 9 moments in each act')
    print(' '*32+''.join('%15s' % (a.split()[0]+' '+a.split('.')[-1]) for a in acts))
    for i, (a, b) in enumerate(pairs):
        print('  %-30s' % (a+' / '+b)+''.join('%15d' % acts[x][i] for x in acts)+('   worst: %d at %s, %.1f mm' % worst[a, b] if (a, b) in worst else ''))
        if (a, b) in spots:
            v, n = np.unique(np.concatenate(spots[a, b]), axis=0, return_counts=True)
            print('      at rest near', *['%s x%d' % ((v[i]*.04).round(2).tolist(), n[i]) for i in np.argsort(-n)[:4]])
    # What a camera would see: skin that stands out through cloth, from anywhere round him.
    hers = as_hers(list(wear.values()))
    shown = bare_places(person, hers, skin, some, stands(person), [d[k] for k in ('arms_under', 'head_under')])
    sleeves = out_of_sleeves(person, hers, skin[0], some, d['arms_under'])
    where = np.concatenate([x for _, _, x in sleeves])
    if len(where):
        v, n = np.unique(np.round(where/.02).astype(int), axis=0, return_counts=True)
        print('  out of sleeve, at rest near', *['%s x%d' % ((v[i]*.02).round(2).tolist(), n[i]) for i in np.argsort(-n)[:6]])
    for title, rows in (('skin through cloth', [(x, sum(map(len, a))) for x, a, _ in shown]), ('skin seen past an edge', [(x, sum(map(len, b))) for x, _, b in shown]), ('triangles out of sleeve', [(x, n) for x, n, _ in sleeves])):
        total = {}
        for what, n in rows:
            total[what.rsplit(' ', 1)[0]] = total.get(what.rsplit(' ', 1)[0], 0)+n
        print('  %-30s' % title+''.join('%15d' % n for n in total.values())+'   most: %d at %s' % max((n, x) for x, n in rows))


CLOSE = dict(neck=('neck', (-.35, -1.5, .10), (0, -.08, -.15), .34), chest=('chest', (-.3, -1.6, -.05), (0, -.1, -.25), .50), waist=('waist', (-.4, -1.9, -.15), (0, -.1, -.58), .50),
             cuff=('cuff', (-1.2, -1.2, .0), (-.2, -.10, -.42), .30), right=('right', (-1.9, -.6, -.05), (0, 0, -.40), .75), left=('left', (1.7, -1.0, -.05), (0, 0, -.40), .75),
             meet=('meet', (-.15, -1.25, .03), (0, -.05, -.24), .92), word=('word', (.1, 1.6, .0), (0, .05, -.28), .50), shoulder=('shoulder', (-1.3, -.9, .45), (-.12, 0, -.16), .36),
             elbow=('elbow', (-1.3, -.8, .15), (-.27, 0, -.36), .20), wrist=('wrist', (.5, -1.3, .25), (.17, -.2, -.48), .24), over=('over', (.1, -.9, .55), (.19, -.2, -.45), .22), hands=('hands', (-.1, -1.5, .15), (0, -.2, -.50), .42), microphone=('microphone', (.35, -1.2, .0), (.13, -.12, -.26), .24), hip=('hip', (1.6, -.5, .0), (.1, 0, -.60), .40),
             behind=('behind', (-1.2, 1.7, .05), (0, 0, -.36), .85), low=('low', (-.7, -2.6, -.35), (0, 0, -.90), 1.5), throat=('throat', (-.10, -1.2, .06), (.005, -.09, -.125), .13), crotch=('crotch', (.1, -1.6, -.3), (0, 0, -.72), .40), sleeve=('sleeve', (-1.4, -.7, .1), (-.2, -.08, -.38), .32))


def look():
    """look [act seconds view ...] : pictures of what is finished. Without an act he stands as the clothes were made."""
    person = tailor(NAME)
    fig = man(person)
    rest = [x for x in steps[steps.index('look')+1:] if x != 'coarse']
    under = np.load(person.folder/'cloth.npz')
    skin = [x for x in made(person) if 'points' in x or x['name'] in ('head', 'arms', 'Eyes')]
    for x in skin:
        k = x.get('name', '')+'_under'
        if k in under and len(under[k]) == len(x['p']):
            x['t'] = x['t'][~under[k][x['t']].all(1)]
    if rest and rest[0].startswith('police.'):
        act, s, views = rest[0], float(rest[1]), rest[2:]
        where = next(w for w, a in ACTS[NAME] if a == act)
        m, name = person.moment(act, s, where), f'{act[7:]}{s:g}'
    else:
        m, name, views = stands(person), 'made', rest
    photo(person, fig, dressed(person, m), [CLOSE.get(x, x) for x in views or ['bust', 'bustside', 'bustback', 'whole']], trials/('look-'+name), m, skin=skin, samples=40, size=(900, 1000))


# ---------------------------------------------------------------- pictures

def woven(name, stitched=False):
    """Plain stuff for the pictures."""
    s = bpy.data.materials.new(name)
    s.use_nodes = True
    n, link = s.node_tree.nodes, s.node_tree.links.new
    b = n['Principled BSDF']
    tint = n.new('ShaderNodeAttribute')
    tint.attribute_name = 'tint'
    link(tint.outputs['Color'], b.inputs['Base Color'])
    rough, metal, sheen = dict(uniform=(.85, 0, .3), vest=(.75, 0, .2), reflective=(.35, .5, 0), rubber=(.45, 0, 0), metal=(.30, 1, 0), leather=(.45, 0, 0), print=(.7, 0, 0)).get(name, (.6, 0, 0))
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value, b.inputs['Sheen Weight'].default_value = rough, metal, sheen
    if name in ('uniform', 'vest'):
        uv, wave, bump = n.new('ShaderNodeUVMap'), n.new('ShaderNodeTexWave'), n.new('ShaderNodeBump')
        wave.inputs['Scale'].default_value = 160 if name == 'uniform' else 110
        wave.bands_direction = 'DIAGONAL' if name == 'uniform' else 'X'
        bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = .12, .0004
        link(uv.outputs[0], wave.inputs[0])
        link(wave.outputs['Fac'], bump.inputs['Height'])
        link(bump.outputs[0], b.inputs['Normal'])
    return s


clothes.woven = woven


if __name__ == '__main__':
    for step_ in steps:
        if step_ in ('trousers', 'shirt', 'vest', 'sew', 'mask', 'check', 'look'):
            globals()[step_]()
            if step_ == 'look':
                break
