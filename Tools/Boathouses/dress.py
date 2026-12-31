"""What Nils wears, finely enough for two metres: near.py calls this.

The clothes are those of his plain version, out of wardrobe.py. Here they are divided once more and fall
once again as a finer cloth, which gives them the small folds. After that they are cut along their seams,
get an inside, pockets, buttons and a check, and are thinned as pack.py thins.
"""
import time
from common import *
from clothes import FIELDS, bar, button, even_normals, four, joined, kept, part, rimmed, same_place, tree, worn
from outfit import TOP, capped

SPARE = root/'work/tmp/boathouses/people/near/nils/cloth'
SPARE.mkdir(parents=True, exist_ok=True)
# How the finer cloth falls: divisions before it, frames, spare cloth, stiffness, weight, and divisions after it.
FALL = dict(jacket=(1, 26, .020, .055, .20, 0), shirt=(1, 26, .034, .012, .14, 0), jeans=(1, 26, .026, .040, .19, 0))


class Dressed(Exception):
    pass


def edges_of(t):
    return np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)


def over(q, form, margin, near=.014):
    """As clear() in cast.py, but only where the cloth really touches what is beneath it. Past the edge of a waistband
    the nearest place is its rim, and from there nothing may be drawn in."""
    move = np.zeros_like(q)
    for i, v in enumerate(q):
        at, n, _, d = form.find_nearest(Vector(v), near)
        if at is None:
            continue
        n, at = np.array(n), np.array(at)
        h = (v-at)@n
        if h < margin and (d < 1e-5 or abs(h) > .80*d):
            move[i] = n*(margin-h)
    return q+move


def falling(s, o, pinned, frames, loose, bend, mass, under):
    """As drape() in cast.py, in smaller steps for a finer net."""
    pin = o.vertex_groups.new(name='pin')
    for i in np.flatnonzero(pinned > .01):
        pin.add([int(i)], float(pinned[i]), 'REPLACE')
    m = o.modifiers.new('Drape', 'CLOTH')
    c = m.settings
    c.quality, c.mass, c.air_damping = 16, mass, 4
    c.tension_stiffness = c.compression_stiffness = 9
    c.shear_stiffness, c.bending_stiffness = 2.5, bend
    c.tension_damping = c.compression_damping = 12
    c.shear_damping, c.bending_damping = 8, .5
    c.shrink_min = c.shrink_max = -loose
    c.vertex_group_mass, c.pin_stiffness = 'pin', 1.2
    m.collision_settings.collision_quality = 4
    m.collision_settings.distance_min = .0012
    m.collision_settings.impulse_clamp = 8
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    if not any(q.type == 'COLLISION' for q in under.modifiers):
        under.modifiers.new('Contact', 'COLLISION')
    under.collision.thickness_outer, under.collision.cloth_friction = .0015, 9
    scene = bpy.context.scene
    for f in range(1, frames+1):
        scene.frame_set(f)
    a = np.empty(3*len(o.data.vertices), 'f')
    o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices.foreach_get('co', a)
    o.modifiers.remove(m)
    o.vertex_groups.remove(pin)
    scene.frame_set(0)
    under.collision.thickness_outer = .0025
    a = a.reshape(-1, 3).astype(float)
    assert np.isfinite(a).all()
    return a


def dress(*names):
    """All that he wears falls into place, one over the other. Leaves <garment>.npz each."""
    person = tailor('nils')
    s, begun = person.space, time.time()
    plain, worn = s['garment'], []

    def finer(name, look, joints, place, k, under, follow):
        v, f, o = plain(name, look, joints, place, k, under, follow)
        q = o.copy()
        q.data = o.data.copy()
        bpy.context.scene.collection.objects.link(q)
        first, frames, loose, bend, mass, last = FALL[name]
        s['modify'](q, 'SUBSURF', levels=first, boundary_smooth='ALL')
        form, solid, shoes = under
        below = [form]+[tree for tree, _ in worn]
        a = s['coords'](q)
        for t in below:
            a = over(a, t, .0040)
        s['put'](q, a)
        if frames:
            pin = s['held'](name, a, q, joints, k)
            pin = np.maximum(np.clip(pin, 0, 1)*.96, .05)
            if name == 'jeans':
                # Down in the boots they stay where they are.
                pin = np.maximum(pin, 1-smooth(look['tucked']*k-.02, look['tucked']*k+.035, a[:, 2]))
            b = falling(s, q, pin, frames, loose, bend, mass, solid)
            # Where the cloth got caught between an arm and the trunk it keeps the place it had.
            far = np.linalg.norm(b-a, axis=1)
            lost = s['relax'](s['edges'](q), np.maximum(far > .030, 0.)[:, None], 10)[:, 0]
            print('  ', name, 'fell %.1f mm on average, %.1f at most, caught %.2f %%' % (far.mean()*1000, far.max()*1000, (far > .030).mean()*100))
            b = b+(a-b)*np.minimum(1, lost*4)[:, None]
            s['put'](q, b)
            for t in below:
                s['put'](q, over(s['coords'](q), t, .0036))
            s['put'](q, s['pressed'](q, 1))
            if last:
                s['modify'](q, 'SUBSURF', levels=last, boundary_smooth='ALL')
            a = s['coords'](q)
            for t in below:
                a = over(a, t, .0030)
            s['put'](q, a)
        p, n, w, st, t = s['triangles'](q)
        np.savez(SPARE/(name+'.npz'), p=p, n=n, w=w, st=st, t=t, rim=s['boundary_distance'](p, q))
        worn.append((s['tree'](p, t), name))
        print('CLOTH', name, len(t), 'triangles, %.0f s' % (time.time()-begun), flush=True)
        bpy.data.objects.remove(q)
        if name == 'jacket':
            raise Dressed
        return v, f, o
    s['garment'] = finer
    boots = s['booted']

    def shod(settings, joints, place, k):
        v, f, o = boots(settings, joints, place, k)
        fine = boots(settings, joints, place, k, 92, 72)
        g = np.zeros((len(fine[0]), 27))
        np.put_along_axis(g, fine[0][:, 20:24].astype(int), fine[0][:, 24:28], 1)
        np.savez(SPARE/'boots.npz', p=fine[0][:, :3], n=fine[0][:, 4:7], w=g, st=fine[0][:, 8:10], t=fine[1], tone=fine[0][:, 16:19], rim=fine[0][:, 19])
        bpy.data.objects.remove(fine[2])
        print('CLOTH boots', len(fine[1]), 'triangles', flush=True)
        return v, f, o
    s['booted'] = shod
    try:
        s['person']('nils')
    except Dressed:
        # The rest of the plain version is not needed here.
        pass


# ---------------------------------------------------------------- needle and thread

BLUE, BROWN, CAPPED = (.084, .127, .206), (.098, .070, .044), (.066, .076, .060)
RED, INK, CREAM = np.array((.262, .050, .038)), np.array((.026, .030, .042)), np.array((.470, .395, .280))
# The check of the shirt, in metres: how wide one repeat is, where the dark band and the pale thread lie in it, and
# how softly brushed cotton goes from one to the other.
REPEAT, DARK, PALE, SOFT = .052, (.0, .019), (.0345, .0370), .0006
MOMENTS = [('talk', .8), ('talk', 7.), ('tell', 1.), ('tell', 10.8), ('hold', 1.), ('out', 1.2), ('out', 3.4), ('wait', 2.), ('rest', 3.), ('leave', 2.), ('leave', 4.)]


def loaded(name, kind, tone):
    d = np.load(SPARE/(name+'.npz'))
    return part(name, kind, d['p'], d['n'], d['t'], d['st'], d['w'], hem=d['rim'], tone=tone)


def sliced(person, a, f):
    """Cut a part along the line where `f` is zero, so that points lie on it. Everything they carry goes along.
    Gives the part and `f` at its points."""
    keys = [k for k in FIELDS]
    wide = [a[k].reshape(len(a['p']), -1) for k in keys]
    data, t, f = person.space['slice_at'](np.concatenate(wide, 1), a['t'], f)
    out, at = dict(a, t=t), 0
    for k, x in zip(keys, wide):
        y = data[:, at:at+x.shape[1]]
        out[k] = y[:, 0] if a[k].ndim == 1 else y
        at += x.shape[1]
    out['n'] = unit(out['n'])
    return out, f


def seamed(person, a, field, where=None):
    """Sew a seam along the zero line of `field`, a function of the points, wherever `where` says so."""
    a, f = sliced(person, a, field(a['p'], a))
    f = field(a['p'], a)
    on = np.ones(len(f), bool) if where is None else where(a['p'], a)
    a['seam'] = np.where(on, np.minimum(a['seam'], abs(f)), a['seam'])
    return a


def raised(person, a, field, name, kind, lift, thick=.0016, tone=None):
    """A second layer of the same cloth where `field` is positive: a pocket, a placket or a belt. It lies `lift` over the first."""
    b, f = sliced(person, a, field(a['p'], a))
    f = np.where(abs(f) < 4e-4, 0, f)
    b = kept(dict(b, own=f), (f[b['t']].min(1) >= 0) & (f[b['t']].max(1) > 0))
    b = dict(b, name=name, kind=kind)
    f = field(b['p'], b)
    b['hem'], b['seam'] = np.clip(f, 0, .08), np.full(len(f), .08)
    b['p'] = b['p']+b['n']*lift
    if tone is not None:
        b['tone'] = np.broadcast_to(tone, b['tone'].shape).copy()
    return rimmed(b, max(thick, lift), round_=.2)


def undented(a, ironed=None):
    """Where the cloth got caught it has a dent as small as a coin. An iron takes that out."""
    g = same_place(a['p'])
    e = edges_of(g[a['t']])
    e = e[e[:, 0] != e[:, 1]]
    q, hem = np.zeros((g.max()+1, 3)), np.zeros(g.max()+1)
    q[g], hem[g] = a['p'], a['hem']

    def even(x, rounds):
        n = np.maximum(np.bincount(e.ravel(), minlength=len(x)), 1)[:, None]
        for _ in range(rounds):
            y = np.zeros_like(x)
            np.add.at(y, e[:, 0], x[e[:, 1]])
            np.add.at(y, e[:, 1], x[e[:, 0]])
            x = .5*x+.5*y/n
        return x
    for rounds, most in ((20, .0034), (8, .0020)):
        flat = even(q, rounds)
        deep = np.linalg.norm(q-flat, axis=1)
        on = even((smooth(most, most*1.8, deep)*smooth(.020, .040, hem))[:, None], 3)
        q = q+(flat-q)*np.minimum(1, on*2.2)
    if ironed is not None:
        on = np.zeros((len(q), 1))
        on[g, 0] = ironed(a)
        q = q+(even(q, 22)-q)*even(on, 5)
    a = dict(a, p=q[g])
    a['n'] = even_normals(a['p'], a['t'])
    return a


def measured(a, rounds=1500, hangs=None):
    """Give the cloth its true measure. The sheet it was cut from has every piece at a scale of its own, and the threads
    would be as thick as cord on one lapel. Each piece keeps the way its threads run, one metre of them for each metre.
    Where `hangs` says so they run straight up and down."""
    p, t = a['p'], a['t']
    x, y = p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]]
    n = np.cross(x, y)
    area = np.linalg.norm(n, axis=1)
    good = area > 1e-10
    t, x, y, n, area = t[good], x[good], y[good], n[good], area[good]
    n = n/area[:, None]
    # How each corner pulls at the slope of a triangle.
    slope = np.stack([np.cross(n, y-x), np.cross(n, -y), np.cross(n, x)], 1)/area[:, None, None]
    old = np.einsum('tci,tcj->tij', a['st'][t], slope)
    hand = np.sign((np.cross(old[:, 0], old[:, 1])*n).sum(1))
    up = unit(old[:, 1])
    # Where the sheet is folded up to nothing the threads hang straight down.
    lost = (np.linalg.norm(old[:, 1], axis=1) < .05) | (hand == 0)
    down = np.array([0, 0, 1.])-n*n[:, 2:]
    up[lost], hand[lost] = unit(down[lost]+[1e-6, 0, 0]), 1
    if hangs is not None:
        on = hangs(a)[t].all(1) & ~lost & (abs(n[:, 2]) < .8)
        up[on] = unit(down[on])*np.where((up[on]*down[on]).sum(1) < 0, -1, 1)[:, None]
    want = np.stack([np.cross(up, n)*hand[:, None], up], 1)
    count = len(p)

    def gather(v):
        return np.stack([np.bincount(t.ravel(), v[..., i].ravel(), count) for i in range(2)], 1)
    pull = lambda q: gather(np.einsum('tci,tji->tcj', slope, np.einsum('tci,tcj->tij', q[t], slope))*area[:, None, None])
    b = gather(np.einsum('tci,tji->tcj', slope, want)*area[:, None, None])
    stiff = np.maximum(np.bincount(t.ravel(), ((slope**2).sum(2)*area[:, None]).ravel(), count), 1e-12)[:, None]
    # Conjugate gradients, from where it lay.
    q = a['st'].astype(float).copy()
    rest = b-pull(q)
    z = rest/stiff
    way, size = z, (rest*z).sum(0)
    for _ in range(rounds):
        w = pull(way)
        step = size/np.maximum((way*w).sum(0), 1e-30)
        q, rest = q+way*step, rest-w*step
        z = rest/stiff
        now = (rest*z).sum(0)
        way, size = z+way*(now/np.maximum(size, 1e-30)), now
    return dict(a, st=q)


def check_of(st):
    """The colours of the flannel. Where two threads cross one sees half of each."""
    def thread(x):
        x = np.mod(x, REPEAT)
        within = lambda a, b: np.minimum(smooth(a-SOFT, a+SOFT, x), 1-smooth(b-SOFT, b+SOFT, x))
        dark = np.maximum(within(*DARK), within(DARK[0]+REPEAT, DARK[1]+REPEAT))
        pale = within(*PALE)
        return RED*(1-dark-pale)[:, None]+INK*dark[:, None]+CREAM*pale[:, None]
    return .5*thread(st[:, 0])+.5*thread(st[:, 1])


def checked(person, a):
    """Cut the shirt along the edges of its check, so that the colours of its points can show it."""
    # The band lies across the end of the repeat, or its first edge would be lost there.
    st = a['st']+[.0067, .0131]
    a['st'] = st
    lines = [c+d for c in (*DARK, *PALE) for d in (-SOFT, SOFT)]
    for axis in (0, 1):
        low, high = a['st'][:, axis].min(), a['st'][:, axis].max()
        for n in range(math.floor(low/REPEAT), math.ceil(high/REPEAT)+1):
            for c in lines:
                if low < n*REPEAT+c < high:
                    a, _ = sliced(person, a, a['st'][:, axis]-n*REPEAT-c)
    a['tone'] = check_of(a['st'])
    return a


def exposed(person, p, n, w, covers, moments_, count=30, far=.6):
    """Which points somebody could see at one of the moments, from anywhere round him."""
    turn = math.pi*(3-math.sqrt(5))*np.arange(count)
    h = .06+.94*(np.arange(count)+.5)/count
    way = np.column_stack([np.sqrt(1-h*h)*np.cos(turn), np.sqrt(1-h*h)*np.sin(turn), h])
    cell = np.unique(np.round(p/.006).astype(int), axis=0, return_inverse=True)[1].ravel()
    one = np.unique(cell, return_index=True)[1]
    out = np.zeros(len(one), bool)
    for m in moments_:
        solid = [tree(person.skinned(m, x['w'], x['p']), x['t']) for x in covers]
        left = np.flatnonzero(~out)
        q = person.skinned(m, w[one[left]], p[one[left]])
        d = unit(np.einsum('ij,jkl,il->ik', w[one[left]], m[:, :3, :3], n[one[left]]))
        u = unit(np.cross(d, [.31, .52, .79]))
        v = np.cross(d, u)
        for i, (a, b, c, e) in enumerate(zip(q, d, u, v)):
            start = Vector(a+b*.0028)
            for x in way:
                y = Vector(c*x[0]+e*x[1]+b*x[2])
                if all(t.ray_cast(start, y, far)[0] is None for t in solid):
                    out[left[i]] = True
                    break
    return out[cell]


def beside(p, on, wide):
    """All points within `wide` of those in `on`."""
    if not on.any():
        return on
    near = KDTree(int(on.sum()))
    for i, v in enumerate(p[on]):
        near.insert(Vector(v), i)
    near.balance()
    return np.array([near.find(Vector(v))[2] < wide for v in p])


def legs(person):
    """The middle of the leg nearest to each point: (x, y)."""
    j = person.joints

    def middle(p):
        z = [j[b+'_l'][2] for b in ('foot', 'calf', 'thigh')]
        x, y = (np.interp(p[:, 2], z, [j[b+'_l'][i] for b in ('foot', 'calf', 'thigh')]) for i in (0, 1))
        return x*np.sign(p[:, 0]), y
    return middle


def trousers(person):
    a = undented(loaded('jeans', 'apron', BROWN))
    a['name'] = 'trousers'
    k, middle = person.k, legs(person)
    a = kept(a, a['p'][a['t']][:, :, 2].max(1) > (TOP-.022)*k)
    # A seam down both sides of each leg.
    a = seamed(person, a, lambda p, a: p[:, 1]-middle(p)[1]-.004, lambda p, a: abs(p[:, 0]-middle(p)[0]) > .030*k)
    knee = person.joints['calf_l'][2]
    p = a['p']
    front = smooth(.2, .8, -a['n'][:, 1])
    pale = .34*front*np.exp(-((p[:, 2]-knee-.01)/.085)**2)+.16*front*smooth(knee, knee+.30, p[:, 2])
    dirt = .30*smooth(knee-.02, .33*k, p[:, 2])
    a['tone'] = worn(BROWN, a['st'], np.minimum(a['hem'], a['seam']), 51, edge=.10, patch=.14)*(1+pale-dirt)[:, None]
    # A pocket for a folding rule on his right thigh, with a flap.
    hip = person.joints['thigh_r'][2]
    x, y = middle(np.array([[-.1, 0, hip-.26]]))

    def pocket(low, high, half, corner=.012):
        def field(p, a):
            u, v = p[:, 1]-y[0]-.012, p[:, 2]-hip
            d = np.minimum(half-abs(u), np.minimum(v-low, high-v))
            return np.where((p[:, 0] < x[0]-.02) & (a['n'][:, 0] < -.2), d, -.05)
        return field
    more = [raised(person, a, pocket(-.345, -.175, .068), 'pockets', 'apron', .0026), raised(person, a, pocket(-.222, -.168, .072), 'pockets', 'apron', .0050)]
    return [a]+more


def shirt(person, shown):
    k = person.k
    arm = lambda a: a['w'][:, [person.B[b+'_'+s] for s in 'rl' for b in ('upper', 'fore', 'twist', 'hand')]].sum(1)
    a = undented(measured(loaded('shirt', 'uniform', RED), hangs=lambda a: (arm(a) < .3) & (a['p'][:, 2] < person.joints['neck'][2]-.05*k)))
    # Only what the jacket leaves in sight is made, with a hand's breadth beneath its edges.
    sleeve = arm(a)
    # Under the arms the two lie close together, and nobody can look in.
    open_ = np.where(sleeve > .30, a['hem'] < .045, (a['p'][:, 1] < person.joints['chest'][1]) & (abs(a['p'][:, 0]) < .155*k) | (a['p'][:, 2] > person.joints['neck'][2]-.07*k))
    on = shown(a) & open_
    a = kept(a, on[a['t']].any(1))
    a = checked(person, a)
    q = a['p']
    front = (abs(q[:, 0]) < .012*k) & (q[:, 1] < 0) & (a['n'][:, 1] < -.3)
    top = q[front, 2].max()

    def strip(p, a):
        return np.where((p[:, 1] < 0) & (a['n'][:, 1] < -.2) & (p[:, 2] < top+.004), np.minimum(.0165-abs(p[:, 0]), top+.002-p[:, 2]), -.05)
    band = raised(person, a, strip, 'placket', 'uniform', .0018)
    out = [band]
    own = tree(band['p'], band['t'])
    low = band['p'][:, 2].min()
    for i, z in enumerate(np.arange(top-.020, low, -.088)):
        hit = own.ray_cast(Vector((0, -.7, z)), Vector((0, 1, 0)), 1.)
        if hit[0] is None:
            continue
        w = band['w'][band['t'][hit[2]]].mean(0)
        at, o = np.array(hit[0]), np.array(hit[1])
        o = o if o[1] < 0 else -o
        out.append(button(at+o*.0004, o, np.array([0, 0, 1.]), .0054, (.42, .37, .29), w, thread=(.20, .06, .05)))
    neck = person.joints['neck'][2]
    high = smooth(neck-.10*k, neck-.05*k, a['p'][:, 2]) > 0
    a = rimmed(a, .0015, back='all', where=beside(a['p'], (a['hem'] < .003), .062) if high.any() else None)
    # The cloth is cut off under the jacket. That is no hem.
    return [a]+out


def jacket(person):
    j, k = person.joints, person.k
    # The pattern it comes from has pockets pressed into its fronts. They go, and real ones are sewn on.
    a = undented(measured(loaded('jacket', 'apron', BLUE)), lambda a: (a['p'][:, 1] < j['chest'][1]-.02) & (a['n'][:, 1] < -.25) & (a['hem'] > .035) & (a['p'][:, 2] < j['upper_l'][2]-.13*k) & (abs(a['p'][:, 0]) < .19*k))
    # The sleeves are set in.
    for s in 'rl':
        o, d = j['upper_'+s], unit(j['fore_'+s]-j['upper_'+s])
        side = np.sign(o[0])
        across = unit(d*[1, .4, .35]+[side*.55, 0, 0])
        a = seamed(person, a, lambda p, a: np.where(p[:, 0]*side > 0, (p-o-d*.004)@across, -.2), lambda p, a: (np.linalg.norm(p-o, axis=1) < .20*k) & (p[:, 0]*side > 0))
    trunk = lambda a: a['w'][:, [person.B[b+'_'+s] for s in 'rl' for b in ('upper', 'fore', 'twist', 'hand')]].sum(1) < .45
    # A yoke across the shoulders, and a seam down each side.
    z = j['upper_l'][2]-.115*k
    a = seamed(person, a, lambda p, a: np.where(p[:, 1] > j['chest'][1]-.01, p[:, 2]-z, .2), lambda p, a: trunk(a) & (a['n'][:, 1] > -.1))
    y = j['spine'][1]+.012
    a = seamed(person, a, lambda p, a: np.where(p[:, 2] < j['upper_l'][2]-.15*k, p[:, 1]-y, .2), lambda p, a: trunk(a) & (abs(a['n'][:, 0]) > .5))
    # Washed out where it rubs: elbows, shoulders, cuffs and pockets.
    p = a['p']
    elbow = np.max([np.exp(-(np.linalg.norm(p-j['fore_'+s]-[0, .03, -.01], axis=1)/.075)**2) for s in 'rl'], 0)
    top = np.exp(-((p[:, 2]-j['upper_l'][2]-.02)/.05)**2)*smooth(.3, .9, a['n'][:, 2])
    a['tone'] = worn(BLUE, a['st'], np.minimum(a['hem'], a['seam']), 11, edge=.12, patch=.16)*(1+.26*elbow+.16*top)[:, None]*[1.02, 1., .98]
    out = []
    # A breast pocket on his left, sewn on, with a pencil's worth of wear at its mouth.
    x, z = .098*k, j['upper_l'][2]-.135*k

    def breast(p, a):
        u, v = p[:, 0]-x-.10*(p[:, 2]-z), p[:, 2]-z
        d = np.minimum(.056*k-abs(u), np.minimum(v+.125*k-.10*abs(u), -v))
        return np.where((p[:, 1] < 0) & (a['n'][:, 1] < -.15), d, -.05)
    out.append(raised(person, a, breast, 'pockets', 'apron', .0024))
    low = j['pelvis'][2]+.075*k

    def patch(high, deep, half, slant):
        def field(p, a):
            u, v = abs(p[:, 0])-.119*k-slant*(p[:, 2]-low), p[:, 2]-low
            d = np.minimum(half*k-abs(u), np.minimum(v+deep*k-.05*abs(u), high-v))
            return np.where((p[:, 1] < .02) & (a['n'][:, 1] < -.10) & (a['hem'] > .012), d, -.05)
        return field
    out += [raised(person, a, patch(.0, .150, .062, -.03), 'pockets', 'apron', .0026), raised(person, a, patch(.010, .042, .065, -.03), 'pockets', 'apron', .0050)]
    solid = tree(a['p'], a['t'])
    # Buttons down his right edge, and their holes on the left.
    for side in (-1, 1):
        for z in np.linspace(j['chest'][2]-.05*k, j['pelvis'][2]+.10*k, 3):
            best = None
            for u in np.linspace(0, .20, 101):
                hit = solid.ray_cast(Vector((side*u, -.7, z)), Vector((0, 1, 0)), .75)
                if hit[0] is not None:
                    best = side*(u+.021)
                    break
            hit = solid.ray_cast(Vector((best, -.7, z)), Vector((0, 1, 0)), .75) if best is not None else (None,)
            if hit[0] is None:
                continue
            w = a['w'][a['t'][hit[2]]].mean(0)
            at, o = np.array(hit[0]), np.array(hit[1])
            if side < 0:
                out.append(button(at+o*.0004, o, np.array([0, 0, 1.]), .0088, (.060, .064, .072), w, thread=(.05, .07, .10)))
            else:
                out.append(bar(at, np.array([1., 0, 0]), o, .020, .0036, .0007, (.055, .085, .15), w, 'bars'))
    a = rimmed(a, .0020, back='all', where=a['hem'] < .060)
    return [a]+out


def capped_(person):
    """The cap, with six seams and rows of stitches."""
    s, k = person.space, person.k
    made = capped(s, person.joints, person.place, k, CAPPED, 46, 144)
    out = []
    for i, (v, t) in enumerate(made):
        w = np.zeros((len(v), 27))
        np.put_along_axis(w, v[:, 20:24].astype(int), v[:, 24:28], 1)
        name = 'cap' if i in (0, len(made)-1) else 'peak'
        a = part(name, 'uniform', v[:, :3], v[:, 4:7], t, v[:, 8:10], w, hem=v[:, 19], tone=v[:, 16:19])
        if i == 0:
            d = a['p']-np.array(person.joints['head'])-np.array([0, .012, .070])*k
            turn = np.arctan2(d[:, 0], -d[:, 1])
            off = abs(np.mod(turn+np.pi/6, np.pi/3)-np.pi/6)
            a['seam'] = np.minimum(np.where(a['hem'] > .012, off*np.hypot(d[:, 0], d[:, 1]), .08), .08)
            a['tone'] = worn(CAPPED, a['st']*1.5, np.minimum(a['hem'], a['seam']), 5, edge=.20, patch=.16)
        out.append(a)
    return out


def sew(*names):
    """Everything that a needle does: cloth.npz."""
    clock = time.time()
    person = tailor('nils')
    moments_ = [person.moment('nils.'+a, x, 'Boathouses') for a, x in MOMENTS]
    coat = jacket(person)
    print('  jacket %.0f s' % (time.time()-clock), flush=True)
    boots = loaded('boots', 'rubber', np.load(SPARE/'boots.npz')['tone'])
    boots['hem'][:] = .08
    pants = trousers(person)
    print('  trousers %.0f s' % (time.time()-clock), flush=True)
    d = np.load(person.folder/'figure.npz')
    skin = [dict(p=d[r+'_p'], w=d[r+'_w'], t=d[r+'_t'], n=d[r+'_n']) for r in ('head', 'arms')]
    shell = [coat[0], boots]

    def shown(a, more=()):
        on = exposed(person, a['p'], a['n'], a['w'], shell+[a]+list(more), moments_)
        return beside(a['p'], on, .034)
    under = shirt(person, lambda a: shown(a, skin))
    print('  shirt %.0f s' % (time.time()-clock), flush=True)
    keep = shown(pants[0])
    pants[0] = kept(pants[0], keep[pants[0]['t']].any(1))
    print('  what shows %.0f s' % (time.time()-clock), flush=True)
    parts = coat+pants+under+capped_(person)+[boots]
    order = list(dict.fromkeys(x['name'] for x in parts))
    out = {}
    for i, name in enumerate(order):
        some = [y for y in parts if y['name'] == name]
        assert len({y['kind'] for y in some}) == 1, name
        x = joined(some)
        assert all(np.isfinite(x[k]).all() for k in FIELDS), name
        out.update({k+str(i): x[k] for k in (*FIELDS, 't')}, **{f'kind{i}': np.array(x['kind'])})
    np.savez(SPARE/'full.npz', names=np.array(order), **out)
    print('  sewn, %.0f s' % (time.time()-clock))


def hide():
    """Skin that no moment shows is never drawn. Then it cannot come through either."""
    person = tailor('nils')
    f = person.folder/'cloth.npz'
    c, d = dict(np.load(f)), np.load(person.folder/'figure.npz')
    moments_ = [person.moment('nils.'+a, x, 'Boathouses') for a, x in MOMENTS]
    wear = [dict(p=c[f'p{i}'].astype(float), w=c[f'w{i}'].astype(float), t=c[f't{i}']) for i in range(len(c['names']))]
    for r in ('arms', 'head'):
        p, n, w, t = (d[f'{r}_{x}'] for x in 'pnwt')
        # Of the head only the throat can be covered.
        on = np.ones(len(p), bool) if r == 'arms' else p[:, 2] < person.joints['neck'][2]+.03
        some = np.flatnonzero(on)
        seen = exposed(person, p[some], n[some], w[some], wear, moments_, count=40)
        near = beside(p[some], seen, .016)
        c[r+'_under'] = np.zeros(len(p), bool)
        c[r+'_under'][some] = ~near
        print('  %s: %d of %d points are never drawn' % (r, c[r+'_under'].sum(), len(p)))
    np.savez(f, **c)


def raw(*names):
    """The cloth as it fell, to look at."""
    from look import mesh
    out = []
    for n in names or ('boots', 'jeans', 'shirt', 'jacket'):
        d = np.load(SPARE/(n+'.npz'))
        out.append(mesh(n, d['p'], d['w'], d['t'], dict(boots=(.036, .072, .034), jeans=(.108, .076, .046), shirt=(.33, .092, .062), jacket=(.105, .16, .262))[n], .8))
    return out
