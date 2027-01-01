"""Anders on Monday: Closing/Anders.bin, .json and .jpg for a conversation, Closing/Cast.bin and .json from afar.

He is the man of the beach, in a T-shirt and shorts of other colours, and he has shoes on: old grey trainers and
short socks, as the part `shoes`. His shirt hangs from the farthest point of his belly straight down to its hem, and
is long enough behind to stay outside the shorts when he bends. Nothing in Tools/Near, Tools/Cast or in Pier/ is changed:
the clothes made there are read, altered and packed again.

    b() { blender -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Closing/people.py -- "$@"; }
    b shoes                                           # the trainers of Tools/Cast/cast.py on his feet
    /usr/bin/python3 Tools/Closing/people.py dress    # shirt, colours, socks
    b shade                                           # how much of its surroundings each point sees in this scene
    /usr/bin/python3 Tools/Closing/people.py pack afar
    /usr/bin/python3 Tools/Closing/people.py maj      # Closing/Maj.*: Pier/Maj.* without the trousers behind her apron

Between the steps everything lies in work/tmp/kiosk/people/near/anders. work/near/anders has to be there.
"""
from pathlib import Path
import json, shutil, sys
import numpy as np

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
root = here.parents[1]
WHO, SCENE = 'anders', 'Closing'
FROM, work = root/'work/near'/WHO, root/'work/tmp/kiosk/people/near'
OWN = work/WHO
stage = root/'Sources/Kitchen/Stage'
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
K = 1.76/1.70
# Colours in linear light: a washed-out olive shirt, dark blue cotton shorts, grey shoes.
SHIRT, SHORTS, CORD = (.135, .152, .104), (.040, .050, .074), (.36, .35, .32)
UPPER, SOLE, SOCK, LACE = (.175, .178, .180), (.46, .45, .41), (.50, .50, .48), (.44, .44, .42)
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def shoes():
    """The shoes everybody wears, made for his feet and divided once more."""
    sys.path.insert(0, str(root/'Tools/Boathouses'))
    import wardrobe
    wardrobe.spare = work
    s = wardrobe.cast((WHO,))
    joints, place = s['rigs'][WHO]
    v, t, o = s['garment']('shoes', dict(colour=UPPER, sole=SOLE, sock=SOCK), joints, place, K, None, None)
    uv = s['wardrobe']['shoes'].uv
    np.savez(OWN/'shoes.npz', p=v[:, :3], n=v[:, 4:7], w=s['condense'](s['wardrobe']['shoes'], v[:, :3], joints), st=v[:, 8:10], t=t, uv=uv, raw=v)
    s['modify'](o, 'SUBSURF', levels=1, boundary_smooth='ALL')
    p, n, w, st, f = s['triangles'](o)
    np.savez(OWN/'shoes_fine.npz', p=p, n=n, w=w, st=st, t=f)
    print('SHOES', len(t), len(f), 'triangles', v[:, :3].min(0), v[:, :3].max(0))


# ---------------------------------------------------------------- what the steps share

def smooth(a, b, x):
    u = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1)
    return u*u*(3-2*u)


def mix(a, b, w):
    return a+(b-a)*w


def normals(p, t, group=None):
    """The mean direction at each point, one for all points in the same place, or in the same group."""
    if group is None:
        group = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel()
    n = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    out = np.zeros((group.max()+1, 3))
    for i in range(3):
        np.add.at(out, group[t[:, i]], n)
    return unit(out)[group]


def used(t, *fields):
    """Only the points that triangles use."""
    keep, f = np.unique(t, return_inverse=True)
    return f.reshape(-1, 3), [x[keep] for x in fields]


def even(t, group, x, rounds, share=.5):
    """Every point goes part of the way to the mean of those beside it."""
    e = group[np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])]
    e = np.unique(np.sort(e, 1), axis=0)
    e = e[e[:, 0] != e[:, 1]]
    m = group.max()+1
    many = np.maximum(np.bincount(e.ravel(), minlength=m), 1)[:, None]
    y = np.zeros((m, x.shape[1]))
    y[group] = x
    for _ in range(rounds):
        z = np.zeros_like(y)
        np.add.at(z, e[:, 0], y[e[:, 1]])
        np.add.at(z, e[:, 1], y[e[:, 0]])
        y = y+(z/many-y)*share
    return y[group]


# ---------------------------------------------------------------- the shirt

FRONT, BEHIND, HEM = 0., .807, .628     # middle of both halves of the pattern along st, and where it ends


def paired(p, st):
    """Points that move as one: both sides of the cloth, which have the same place in the pattern, and both halves
    along a seam. Then the points that are one and the same."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    same = [np.unique(np.round(x).astype(int), axis=0, return_inverse=True)[1].ravel() for x in (st*5e4, p*1e5)]
    m = max(x.max() for x in same)+1
    pair = connected_components(coo_matrix((np.ones(len(p)), (same[0], same[1]+m)), (2*m, 2*m)))[1]
    return np.unique(pair[same[0]], return_inverse=True)[1].ravel(), same[1]


def armpits(c):
    """In both armpits a piece of the T-shirt as large as a hand had turned inside out while it was hung: what one saw there
    was the back of the cloth. It is taken out and spanned anew between the cloth round it."""
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.linalg import splu
    p, n, w, st, t = (c[k+'6'].copy() for k in ('p', 'n', 'w', 'st', 't'))
    pair, own = paired(p, st)
    many = np.bincount(pair)
    mean = lambda x: np.stack([np.bincount(pair, y)/many for y in x.T], 1)
    turned_ = (np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])*n[t].mean(1)).sum(1) < 0
    at = p[t].mean(1)
    turned_ &= (at[:, 2] > 1.12) & (abs(at[:, 0]) > .12)
    e = pair[np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])]
    e = np.unique(np.sort(e[e[:, 0] != e[:, 1]], 1), axis=0)
    k = len(many)
    net = coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (k, k)).tocsr()
    free = np.zeros(k, bool)
    free[pair[t[turned_]]] = True
    core = free.copy()
    for _ in range(5):
        free |= net@free > 0
    # The smoothest skin through what is left: every point is what those beside it make of it.
    L = diags(np.asarray(net.sum(1)).ravel())-net
    B = (L.T@L).tocsc()
    x = np.concatenate([mean(p), mean(w)], 1)
    old = x.copy()
    x[free] = splu(B[free][:, free]).solve(-(B[free][:, ~free]@x[~free]))
    x[:, 3:] = np.maximum(x[:, 3:], 0)
    q, half = x[pair, :3], np.linalg.norm(p-mean(p)[pair], axis=1)
    m = normals(q, t, own)
    mine = free[pair]
    p = np.where(mine[:, None], q+m*np.maximum(half, .0009)[:, None], p)
    w = np.where(mine[:, None], x[pair, 3:]/np.maximum(x[pair, 3:].sum(1, keepdims=True), 1e-9), w)
    print('armpits', core.sum(), 'points turned,', free.sum(), 'laid anew, moved by', np.linalg.norm((x-old)[free, :3], axis=1).max().round(3))
    return p, w, normals(p, t, own)


AIR = .024                               # metres between his shorts and the shirt, at least
ROUND, BELLY, LIFT = 80, .5, 0.          # how evenly the hem goes round him, how far its front goes with his belly, and how much less with his thighs


def hung(c):
    """The lower half of the T-shirt, `6` in cloth.npz. It was pressed against the underside of his belly."""
    from scipy.spatial import cKDTree
    from scipy.ndimage import gaussian_filter1d, maximum_filter
    from scipy.interpolate import RegularGridInterpolator
    p, w, st, t = (c[k+'6'].copy() for k in ('p', 'w', 'st', 't'))
    u, v = st.T
    front, back = (abs(u-m) < .40 for m in (FRONT, BEHIND))
    # Both sides of the cloth have the same place in the pattern, and both halves meet along the seams. They move as one.
    pair, own_ = paired(p, st)
    many = np.bincount(pair)
    both = lambda x: np.stack([np.bincount(pair, y)/many for y in x.T], 1)[pair]
    m = both(p)
    # The front half as a net: columns from side to side, rows from the ribs to the hem.
    us, vs = np.arange(-.280, .2801, .008), np.linspace(.40, HEM, 39)
    tree = cKDTree(np.c_[u, v][front]*[1, 1.6])
    dist, j = tree.query(np.stack(np.meshgrid(us, vs, indexing='ij'), -1).reshape(-1, 2)*[1, 1.6], k=10)
    share = np.exp(-(dist/.006)**2)+1e-9
    net = (m[front][j]*share[..., None]).sum(1)/share.sum(1)[:, None]
    net = net.reshape(len(us), len(vs), 3)
    # One round belly. The old cloth had been pushed into two heaps with a crease between them.
    full = np.pad(net, ((12, 12), (0, 0), (0, 0)), mode='reflect', reflect_type='odd')
    net = gaussian_filter1d(gaussian_filter1d(full, 4.5, axis=0)[12:-12], 1.2, axis=1, mode='nearest')
    # From where each column reaches farthest the cloth falls, as long as it is there.
    way = np.concatenate([np.zeros((len(us), 1)), np.cumsum(np.linalg.norm(np.diff(net, axis=1), axis=2), 1)], 1)
    top = np.array([a[:, 1].argmin() for a in net])
    top = np.where(abs(us) > .21, np.interp(0, us, top), top).round().astype(int)
    rows = np.arange(len(us))
    down = way-way[rows, top][:, None]
    point = net[rows, top]
    falls = point[:, None]+unit(np.array([0, .085, -1.]))*(np.maximum(down, 0)*.86)[..., None]
    fold = .0040*np.sin(2*np.pi*us/.105+.8)+.0024*np.sin(2*np.pi*us/.061+2.1)
    falls[..., 1] += fold[:, None]*smooth(.02, .20, down)
    falls[..., 0] *= 1-.08*smooth(.02, .20, down)
    falls = np.where(down[..., None] > 0, falls, net)
    falls = gaussian_filter1d(gaussian_filter1d(falls, 1.6, axis=0, mode='nearest'), 1.2, axis=1, mode='nearest')
    sides = 1-smooth(.170, .272, abs(us))[:, None]
    share = smooth(-.170, -.050, down)*sides
    print('belly', point[len(us)//2].round(3), 'hem falls to', falls[len(us)//2, -1].round(3))
    of = lambda x: RegularGridInterpolator((us, vs), x, bounds_error=False, fill_value=None)(np.c_[np.clip(u, us[0], us[-1]), np.clip(v, vs[0], HEM)])
    hanging = np.where(front & (v > vs[0]), of(share), 0)
    # The small unevenness of the old cloth goes with what it was pressed against.
    move = np.where((front & (v > vs[0]))[:, None], (of(falls)-m)*hanging[:, None], 0)
    # A ridge ran down the middle of his back and stood out like a tail.
    flat = np.interp(m[:, 2], [.85, .92, 1.0, 1.1, 1.2, 1.3], [.156, .156, .150, .138, .132, .150])
    over = m[:, 1]-flat
    move[:, 1] -= np.where(back, .008*np.log1p(np.exp(np.clip(over/.008, -30, 30)))*smooth(1.34, 1.22, m[:, 2]), 0)
    q = p+even(t, pair, both(move), 8)
    # The folds that the belly had pressed into it come out. From there on every thread runs straight down, to a hem that is
    # level, a little higher behind, and low enough all the way round to stay outside when he bends.
    x = both(q)
    calm = smooth(.41, .53, v)*(front | back)
    q[:, :2] += ((even(t, pair, x, 50)-x)*calm[:, None])[:, :2]
    start = .43
    z = x[:, 2].copy()
    for half, middle, level in ((front, FRONT, lambda x: .778+.030*(x/.28)**2), (back, BEHIND, lambda x: .838-.030*(x/.28)**2)):
        x_ = u-middle
        line = np.flatnonzero(half & (abs(v-start) < .010))
        high = np.array([np.median(z[line][np.argsort(abs(x_[line]-a))[:16]]) for a in us])
        high = np.interp(x_, us, gaussian_filter1d(high, 3, mode='nearest'))
        k = (v-start)/(HEM-start)
        z = np.where(half, mix(z, high+(level(np.clip(x_, -.28, .28))-high)*k, smooth(start-.02, start+.05, v)), z)
    q[:, 2] += even(t, pair, both((z-x[:, 2])[:, None]), 4)[:, 0]
    a, ww = (np.concatenate([c[f'{x}{i}'] for i in (0, 1)]) for x in ('p', 'w'))
    middle = np.array([0, -.03])
    around = lambda x: (np.arctan2(x[:, 0], -(x[:, 1]-middle[1])), np.hypot(x[:, 0], x[:, 1]-middle[1]))
    # Seen from any side it falls from where it is widest above, a little inwards on its way down. Nothing is drawn in under the belly.
    x = both(q)
    th, r = around(x)
    A, Z = np.radians(np.arange(-130, 131, 4.)), np.arange(.76, 1.16, .012)
    body = np.flatnonzero((front | back) & (x[:, 2] < 1.18))
    dist, j = cKDTree(np.c_[th, x[:, 2]*3][body]).query(np.stack(np.meshgrid(A, Z*3, indexing='ij'), -1).reshape(-1, 2), k=8)
    wide = np.median(r[body][j], 1).reshape(len(A), len(Z))
    wide = gaussian_filter1d(gaussian_filter1d(wide, 1.5, axis=0, mode='nearest'), 1., axis=1, mode='nearest')
    fall = wide.copy()
    for k in range(len(Z)-2, -1, -1):
        fall[:, k] = np.maximum(wide[:, k], fall[:, k+1]-.012*.16)
    fall += .0030*np.sin(A*7.3+.6)[:, None]*smooth(1.00, .84, Z)
    fall = gaussian_filter1d(gaussian_filter1d(fall, 1.2, axis=0, mode='nearest'), 1.5, axis=1, mode='nearest')
    lack = RegularGridInterpolator((A, Z), fall, bounds_error=False, fill_value=None)(np.c_[np.clip(th, A[0], A[-1]), np.clip(x[:, 2], Z[0], Z[-1])])-r
    lack = np.where(front | back, np.maximum(lack, 0), 0)*smooth(np.radians(125), np.radians(85), abs(th))*smooth(1.14, 1.06, x[:, 2])
    q += both(even(t, pair, np.stack([np.sin(th), -np.cos(th), 0*th], 1)*lack[:, None], 6))
    # Outside the shorts and their waistband all the way round.
    th, r = around(a)
    A, Z = np.linspace(-np.pi, np.pi, 145), np.arange(.60, 1.05, .008)
    far = np.zeros((len(A), len(Z)))
    ia, iz = np.round((th+np.pi)/(2*np.pi)*144).astype(int), np.round((a[:, 2]-.60)/.008).astype(int)
    ok = (iz >= 0) & (iz < len(Z))
    np.maximum.at(far, (ia[ok], iz[ok]), r[ok])
    far[0] = far[-1] = np.maximum(far[0], far[-1])
    far = np.concatenate([maximum_filter(np.concatenate([far[:-1]]*3), (5, 5))[144:288], far[:1]])
    far[-1] = far[0]
    far = gaussian_filter1d(gaussian_filter1d(np.maximum(far, 1e-3), 1.0, axis=0, mode='nearest'), 1.0, axis=1, mode='nearest')
    x = both(q)
    th, r = around(x)
    room = RegularGridInterpolator((A, Z), far, bounds_error=False, fill_value=0.)(np.c_[th, x[:, 2]])
    lack = np.where((front | back) & (room > .05), np.maximum(room+AIR+.004*np.sin(th)**8-r, 0), 0)
    push = np.stack([np.sin(th), -np.cos(th), 0*th], 1)*lack[:, None]
    for _ in range(5):
        soft = even(t, pair, push, 1, 1.)
        push = np.where((np.linalg.norm(soft, axis=1) > np.linalg.norm(push, axis=1))[:, None], soft, push)
    q = q+both(even(t, pair, push, 2))
    tree, group = cKDTree(a), pair
    # From the side seam to the middle it takes its time, or the front ends in a step beside the shorts when he bends.
    share = of(smooth(-.030, .030, down)*(1-smooth(.060, .280, abs(us))[:, None]))*(front & (v > vs[0]))
    # Beside the shorts it moves as they do. In front it hangs from the belly, and a thigh lifts it only a little.
    x = both(q)
    _, j = tree.query(x, k=8)
    theirs = ww[j].mean(1)
    near = smooth(1.03, .96, x[:, 2])*(front | back)*(1-BELLY*share)
    w = mix(w, theirs, near[:, None])
    thigh = [12, 23]
    loose = (LIFT*share)[:, None]
    lent = (w[:, thigh]*loose).sum(1)
    w[:, thigh] *= 1-loose
    w[:, 0] += lent
    w = even(t, group, w, 12)
    # The hem goes round him in one long curve. What the belly and the thighs want of it is shared out over a hand's breadth.
    w = mix(w, even(t, group, w, ROUND), (smooth(1.08, .96, x[:, 2])*(front | back))[:, None])
    w = even(t, group, w, 4)
    # Both sides lay above each other under the belly. Where the cloth hangs they lie one behind the other.
    middle, own = both(q), own_
    # Farther apart than they were, since four bones a point do not carry both sides in quite the same way. More than three
    # millimetres in all would be two cloths to pack.py.
    half = np.linalg.norm(p-both(p), axis=1)
    half = np.maximum(half, .0013*smooth(.36, .44, v)*(front | back))
    for _ in range(2):
        n = normals(middle, t, own)
        soft = even(t, own, n, 2)
        n = unit(np.where((hanging > .02)[:, None], soft, n))
    moved = np.linalg.norm(q-p, axis=1) > 1e-4
    q = np.where(moved[:, None], middle+n*half[:, None], q)
    n = normals(q, t, own)
    return q, w/w.sum(1, keepdims=True), n


# ---------------------------------------------------------------- socks and shoes

def sleeves(c, d):
    """Five millimetres of air between his arms and the sleeves. On the inside of both arms the skin stood out through them."""
    from scipy.spatial import cKDTree
    p, t, st = c['p6'], c['t6'], c['st6']
    pair, own = paired(p, st)
    many = np.bincount(pair)
    m = np.stack([np.bincount(pair, y)/many for y in p.T], 1)[pair]
    skin_, out = d['arms_p'], unit(d['arms_n'])
    far, j = cKDTree(skin_).query(m, k=4)
    air = ((m[:, None]-skin_[j])*out[j]).sum(2).mean(1)
    lack = np.where((far[:, 0] < .035) & (c['hem6'] < .075) & (m[:, 2] > 1.15) & (abs(m[:, 0]) > .22), np.clip(.0063-air, 0, .04), 0)
    push = unit(out[j].mean(1))*lack[:, None]
    for _ in range(6):
        soft = even(t, pair, push, 1, 1.)
        push = np.where((np.linalg.norm(soft, axis=1) > np.linalg.norm(push, axis=1))[:, None], soft, push)
    push = even(t, pair, push, 2)
    print('  sleeves', (lack > 0).sum(), 'points moved out by', (np.linalg.norm(push, axis=1).max()*1e3).round(1), 'mm at most')
    return p+push, normals(p+push, t, own)


def worn(c, d):
    """Round the neck and in the sleeves the shirt moves as the skin does that it lies on. When he reached forward, his
    collarbone and the inside of his arm came through it."""
    from scipy.spatial import cKDTree
    skin_, ww = (np.concatenate([d[k+x] for k in ('head', 'torso', 'arms')]) for x in ('_p', '_w'))
    ring, names = cKDTree(c['p7']), bones()
    low = skin_[:, 2] < 1.60
    skin_, ww = skin_[low], ww[low]
    tree = cKDTree(skin_)
    for i in (6, 7):
        p, w, t = c[f'p{i}'], c[f'w{i}'], c[f't{i}']
        pair = paired(p, c[f'st{i}'])[0]
        far, j = tree.query(p, k=12)
        near = np.exp(-(far/.02)**2)+1e-9
        theirs = (ww[j]*near[..., None]).sum(1)/near.sum(1)[:, None]
        k = smooth(.13, .05, ring.query(p)[0])
        k = np.maximum(k, smooth(.24, .29, abs(p[:, 0]))*(p[:, 2] > 1.1))
        w = even(t, pair, mix(w, theirs, k[:, None]), 4)
        many = np.bincount(pair)
        w = np.stack([np.bincount(pair, x)/many for x in w.T], 1)[pair]
        c[f'w{i}'] = w/w.sum(1, keepdims=True)


def roomy(c, d):
    """The sleeves are wide enough for everything he does in this scene. With his hands on his hips the skin beside his elbows
    slid into them and out through the back. Every point goes out as far as it must in the worst picture of Acts.bin.
    So this step comes after acts.py."""
    from scipy.spatial import cKDTree
    sys.path.insert(0, str(root/'Tools/Cast'))
    import acting
    rest = acting.Actor(WHO).rest
    p, w, t = c['p6'].copy(), c['w6'], c['t6']
    pair, own = paired(p, c['st6'])
    many = np.bincount(pair)
    arm = np.flatnonzero((d['arms_p'][:, 2] > 1.10) & (d['arms_p'][:, 2] < 1.36))
    y, yn, yw = d['arms_p'][arm], unit(d['arms_n'][arm]), d['arms_w'][arm]
    pose = [(f.r[i], f.p[i]) for k, f in acting.load(stage/SCENE).items() if f.who == WHO for i in range(0, len(f), 10)]
    for _ in range(4):
        m = np.stack([np.bincount(pair, x)/many for x in p.T], 1)[pair]
        s = np.flatnonzero((c['hem6'] < .10) & (m[:, 2] > 1.15) & (abs(m[:, 0]) > .24))
        # Beside the seam under his arm there is too little cloth to give way. It would only crease.
        least = 1-smooth(.24, .27, abs(m[s, 0]))
        most, push = np.zeros(len(p)), np.zeros((len(p), 3))
        for q, at in pose:
            skinned = lambda x, k: np.einsum('nb,bij,nbj->ni', k, q, x[:, None]-rest[None])+k@at
            x, a, n = skinned(m[s], w[s]), skinned(y, yw), np.einsum('nb,bij,nj->ni', yw, q, yn)
            far, j = cKDTree(a).query(x, k=4)
            out = unit(n[j].mean(1))
            lack = np.where(far[:, 0] < .030, np.clip(.0045-((x[:, None]-a[j])*n[j]).sum(2).mean(1), 0, .020), 0)*(1-least)
            more = lack > most[s]
            back = np.einsum('nb,bij,ni->nj', w[s], q, out)
            most[s[more]], push[s[more]] = lack[more], (unit(back)*lack[:, None])[more]
        print('  room in the sleeves', (most > .001).sum(), 'points, at most', (most.max()*1e3).round(1), 'mm')
        for _ in range(6):
            soft = even(t, pair, push, 1, 1.)
            push = np.where((np.linalg.norm(soft, axis=1) > np.linalg.norm(push, axis=1))[:, None], soft, push)
        p = p+even(t, pair, push, 5)
    return p, normals(p, t, own)


def bones():
    return ['pelvis', 'spine', 'chest', 'neck', 'head']+[b+'_'+s for s in 'rl' for b in
            ('clavicle', 'upper', 'fore', 'twist', 'hand', 'fingers', 'tips', 'thigh', 'calf', 'foot', 'toes')]


TOP = .158                              # metres above the ground at which his socks end


def socks(d):
    """Cut from his own skin, so that they bend as it does: a finger's breadth of it stays bare of nothing."""
    p, w, t = d['legs_p'], d['legs_w'], d['legs_t']
    n = normals(p, t)
    group = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel()
    first = np.unique(group, return_index=True)[1]
    p, n, w, t = p[first], n[first], w[first], group[t]
    data = np.concatenate([p, n, w], 1)
    data, t = cut(data, t, lambda x: TOP-x[:, 2])
    data, t = cut(data, t, lambda x: x[:, 2]-.056)
    p, n, w = data[:, :3], unit(data[:, 3:6]), data[:, 6:]
    # Divided once, and a little loose above the ankle.
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    one, many = np.unique(e, axis=0, return_counts=True)
    rim = one[many == 1]
    rim = rim[p[rim, 2].min(1) > TOP-1e-4]
    cuff = smooth(TOP-.030, TOP-.026, p[:, 2])
    thick = (.0021+.0008*cuff+.0004*np.sin(p[:, 2]*420)*(1-cuff))*smooth(.056, .092, p[:, 2])+.0002
    outer = p+n*thick[:, None]
    k = len(p)
    inner = p+n*.0002
    line = np.unique(rim)
    where = np.full(k, -1)
    where[line] = np.arange(len(line))+k
    over = np.concatenate([np.c_[rim[:, 0], rim[:, 1], where[rim[:, 0]]], np.c_[rim[:, 1], where[rim[:, 1]], where[rim[:, 0]]]])
    q = np.concatenate([outer, inner[line]])
    # The lid of the cuff looks up.
    a = np.cross(q[over[:, 1]]-q[over[:, 0]], q[over[:, 2]]-q[over[:, 0]])
    over[a[:, 2] < 0] = over[a[:, 2] < 0][:, ::-1]
    f = np.concatenate([t, over])
    ww = np.concatenate([w, w[line]])
    side = np.sign(q[:, 0])
    ankle = np.array([[s*.186, .0] for s in side])
    ankle = np.stack([[np.median(q[side == s, 0]), np.median(q[side == s, 1])] for s in (-1, 1)])[(side > 0).astype(int)]
    angle = np.arctan2(q[:, 0]-ankle[:, 0], -(q[:, 1]-ankle[:, 1]))
    st = np.stack([angle*.042, q[:, 2]], 1)
    grey = np.array(SOCK)*(1-.35*smooth(.110, .060, q[:, 2]))[:, None]
    return piece('sock', 'wool', q, normals(q, f), ww, st, f, grey, hem=np.minimum(.08, abs(TOP-q[:, 2])))


def cut(data, t, field):
    """What lies where the field is above zero, cut exactly along it."""
    f = field(data)
    out, new, count = [], {}, len(data)
    extra = []

    def between(a, b):
        nonlocal count
        key = (min(a, b), max(a, b))
        if key not in new:
            s = f[key[0]]/(f[key[0]]-f[key[1]])
            extra.append(data[key[0]]*(1-s)+data[key[1]]*s)
            new[key] = count
            count += 1
        return new[key]
    for tri in t:
        inn = [i for i in range(3) if f[tri[i]] >= 0]
        if len(inn) == 3:
            out.append(tuple(tri))
        elif len(inn) == 1:
            a, b, c = np.roll(tri, -inn[0])
            out.append((a, between(a, b), between(a, c)))
        elif len(inn) == 2:
            o = ({0, 1, 2}-set(inn)).pop()
            a, b, c = np.roll(tri, -o)
            x, y = between(a, b), between(a, c)
            out += [(x, b, c), (x, c, y)]
    data = np.concatenate([data, np.array(extra).reshape(-1, data.shape[1])])
    f, (data,) = used(np.array(out), data)
    return data, f


def piece(name, kind, p, n, w, st, t, tone, hem=.08, seam=.08):
    k = len(p)
    return dict(name=name, kind=kind, part='shoes', p=p, n=n, w=w/w.sum(1, keepdims=True), st=st, t=t, tone=np.array(np.broadcast_to(tone, (k, 3))),
                hem=np.array(np.broadcast_to(hem, k), float), seam=np.array(np.broadcast_to(seam, k), float))


def shod():
    """Upper, sole and laces of both shoes."""
    from scipy.spatial import cKDTree
    from scipy.ndimage import gaussian_filter1d
    coarse, d = np.load(OWN/'shoes.npz'), np.load(OWN/'shoes_fine.npz')
    sock = (coarse['uv'][:, 0] > .82) & (coarse['uv'][:, 1] < .28)
    under = coarse['uv'][:, 1] < .30
    # Every triangle of the finer mesh belongs to what the nearest coarse one does.
    tc, tf = coarse['t'], d['t']
    kind = np.where(sock[tc].all(1), 1, np.where((under & ~sock)[tc].all(1), 2, 0))
    _, j = cKDTree(coarse['p'][tc].mean(1)).query(d['p'][tf].mean(1))
    # Shoe and sock lie a millimetre apart, but they are two pieces.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    whole = np.unique(np.round(d['p'], 5), axis=0, return_inverse=True)[1].ravel()
    e = whole[np.concatenate([tf[:, [0, 1]], tf[:, [1, 2]]])]
    label = connected_components(coo_matrix((np.ones(len(e)), e.T), (whole.max()+1,)*2))[1][whole]
    tall = np.zeros(label.max()+1)
    np.maximum.at(tall, label, d['p'][:, 2])
    f = tf[(tall[label[tf[:, 0]]] < .15) & (kind[j] != 2)]
    # What looks at the leg is the lining, which nobody sees.
    q = d['p'][f]
    way, at = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]), q.mean(1)
    if (way*(at-[0, 0, .03])*[0, 0, 1.])[at[:, 1] < -.10].sum() < 0:
        way = -way
    leg = np.stack([np.sign(at[:, 0])*np.median(abs(coarse['p'][sock][:, 0])), np.full(len(at), np.median(coarse['p'][sock][:, 1]))], 1)
    inner = (unit(way)[:, :2]*unit(at[:, :2]-leg)).sum(1) < -.15
    f = f[~(inner & (at[:, 2] > .032) & (at[:, 1] > -.075))]
    f, (p, n, w, st) = used(f, d['p'], d['n'], d['w'], d['st'])
    out = []
    # The sock has room inside the collar.
    legs = np.load(FROM/'figure.npz')
    skin, up = legs['legs_p'], normals(legs['legs_p'], legs['legs_t'])
    low = (skin[:, 2] < .16) & (skin[:, 2] > .02)
    tree = cKDTree(skin[low])
    whole = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel()
    for _ in range(8):
        dist, j = tree.query(p, k=4)
        a, b = skin[low][j], up[low][j]
        d = ((p[:, None]-a)*b).sum(2).min(1)
        push = unit(b.mean(1)*[1, 1, .2])*(np.clip(.0050-d, 0, .01)*smooth(.045, .055, p[:, 2])*smooth(-.085, -.065, p[:, 1])*(dist[:, 0] < .02))[:, None]
        p = p+even(f, whole, push, 2)*1.1
    # Its own rim was a ragged step. It goes inside a sole of its own.
    e = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel()
    b = np.sort(np.concatenate([e[f][:, [0, 1]], e[f][:, [1, 2]], e[f][:, [2, 0]]]), 1)
    one, many = np.unique(b, axis=0, return_counts=True)
    open_ = np.zeros(e.max()+1, bool)
    open_[one[many == 1]] = True
    collar = p[open_[e] & (p[:, 2] > .045)]
    hem = np.minimum(.08, cKDTree(collar).query(p)[0])
    upper = np.array(UPPER)*(1+.10*np.sin(p[:, 0]*160+np.sin(p[:, 1]*70)*2)*np.sin(p[:, 1]*120))[:, None]
    toe = smooth(-.120, -.175, p[:, 1])
    upper = upper*(1-.16*toe-.22*smooth(.050, .030, p[:, 2]))[:, None]
    for s in (-1, 1):
        mine = p[:, 0]*s > 0
        q = p[mine]
        low = q[q[:, 2] < .040]
        mid = np.array([np.mean([low[:, 0].min(), low[:, 0].max()]), np.mean([low[:, 1].min(), low[:, 1].max()])])
        flat = (low[:, :2]-mid)*[1/.42, 1]
        angle, r = np.arctan2(flat[:, 0], -flat[:, 1]), np.hypot(*flat.T)
        M = 96
        th = np.arange(M)*2*np.pi/M-np.pi
        far = np.array([r[abs((angle-a+np.pi) % (2*np.pi)-np.pi) < .075].max() for a in th])
        far = gaussian_filter1d(far, 2.6, mode='wrap')+.0008
        # Close round the toes.
        far *= 1-.028*np.exp(-(th/.42)**2)
        ring = np.stack([np.sin(th)*far*.42, -np.cos(th)*far], 1)
        way = np.roll(ring, -1, 0)-np.roll(ring, 1, 0)
        way = unit(np.stack([way[:, 1], -way[:, 0]], 1))
        way *= np.sign((way*ring).sum(1).mean())
        ring += mid
        y = (ring[:, 1]-ring[:, 1].min())/np.ptp(ring[:, 1])
        high = mix(.0225, .0300, smooth(.45, .95, y))+.002*smooth(.10, .0, y)
        rise = .0045*smooth(.13, .0, y)
        rows = [(-.030, 0, .0010), (-.006, 0, .0010), (-.0006, 0, .0022), (.0016, 0, .0060), (.0020, .5, .0010), (.0016, 1, -.0035), (.0002, 1, -.0008), (-.0022, 1, 0.), (-.0120, 1, -.0010)]
        g = np.array([np.c_[ring+way*a, rise*(1 if b_ else .8)+b_*high+c_] for a, b_, c_ in rows])
        R = len(rows)
        i, k = np.meshgrid(np.arange(R-1), np.arange(M), indexing='ij')
        a, b_, c_, d_ = i*M+k, i*M+(k+1) % M, (i+1)*M+(k+1) % M, (i+1)*M+k
        t = np.concatenate([np.stack([a, b_, c_], -1).reshape(-1, 3), np.stack([a, c_, d_], -1).reshape(-1, 3)])
        x = np.concatenate([g.reshape(-1, 3), [[*mid, .0010]]])
        t = np.concatenate([t, np.stack([np.arange(M), np.full(M, len(x)-1), (np.arange(M)+1) % M], 1)])
        m = normals(x, t)
        if (m[4*M:5*M, :2]*way).sum(1).mean() < 0:
            t = t[:, ::-1]
            m = -m
        ws = w[mine][cKDTree(q).query(x, k=10)[1]].mean(1)
        long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]
        ss = np.concatenate([np.stack([np.tile(long, R), x[:-1, 2]], 1), [[0, 0]]])
        worn = np.array(SOLE)*(1-.30*smooth(.014, .003, x[:, 2]))[:, None]
        out.append(piece('sole', 'rubber', x, m, ws, ss, t, worn))
        # What stands outside the sole near its top goes in under it.
        near = cKDTree(ring).query(q[:, :2])[1]
        off = ((q[:, :2]-ring[near])*way[near]).sum(1)
        low = 1-smooth(.024, .036, q[:, 2]-high[near]*.25)
        q[:, :2] -= way[near]*(np.maximum(off+.0022, 0)*low)[:, None]
        p[mine] = q
        g, (q, v) = used(f[mine[f].all(1)], p, w)
        out += laces(q, v, g)
    n = normals(p, f)
    if (n[p[:, 2] > .07][:, 2]).mean() < 0:
        n = -n
    return [piece('upper', 'uniform', p, n, w, st, f, upper, hem=hem)]+out


def laces(q, w, f):
    """Five rows across the instep, and a bow whose ends hang to the sides."""
    from scipy.spatial import cKDTree
    tree = cKDTree(q)
    a, b, c = q[f[:, 0]], q[f[:, 1]], q[f[:, 2]]
    area = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0])
    out = []

    def on(x, y):
        """The top of the shoe there."""
        g = np.where(abs(area) < 1e-12, 1e-12, area)
        u = ((x-a[:, 0])*(c[:, 1]-a[:, 1])-(y-a[:, 1])*(c[:, 0]-a[:, 0]))/g
        v = ((b[:, 0]-a[:, 0])*(y-a[:, 1])-(b[:, 1]-a[:, 1])*(x-a[:, 0]))/g
        hit = (u > -1e-4) & (v > -1e-4) & (u+v < 1.0001)
        z = (a[:, 2]+u*(b[:, 2]-a[:, 2])+v*(c[:, 2]-a[:, 2]))[hit]
        return [x, y, z.max() if len(z) else np.nan]
    # The tongue begins where the shoe is highest before the ankle.
    centre = np.median(q[(q[:, 1] < -.05) & (q[:, 1] > -.10), 0])
    row = np.arange(-.020, -.110, -.002)
    z = np.array([on(centre, y)[2] for y in row])
    start = row[np.nanargmax(np.where(np.isfinite(z), z, -1))]-.007
    ys = np.linspace(start, start-.054, 5)
    across = np.linspace(q[:, 0].min(), q[:, 0].max(), 60)
    middle = []
    for y in ys:
        z = np.array([on(x, y)[2] for x in across])
        middle.append(across[z > np.nanmax(z)-.006].mean())
    middle = np.polyval(np.polyfit(ys, middle, 1), ys)
    for i, (y, x0) in enumerate(zip(ys, middle)):
        wide = mix(.0135, .0175, i/4)
        xs = np.linspace(-1, 1, 11)
        line = np.array([on(x0+wide*x, y+.0030*x*(-1)**i) for x in xs])
        line[:, 2] += .0014-.0020*abs(xs)**6
        out.append(line)
    for side in (-1, 1):
        # A loop, and an end that lies beside it.
        for reach, back in ((.017, .007), (.021, -.009)):
            u = np.linspace(0, 1, 10)
            line = np.array([on(middle[0]+side*reach*x, ys[0]+.005+back*np.sin(x*2.2)) for x in u])
            line[:, 2] += .0016+.0030*np.sin(u*np.pi)
            out.append(line)
    out = [x[np.isfinite(x[:, 2])] for x in out]
    return [tube(x, .0020, .0012, tree, w) for x in out if len(x) > 4]


def tube(line, wide, high, tree, w, sides=6):
    way = unit(np.gradient(line, axis=0))
    up = unit(np.array([0, -.35, 1.])-way*(way@np.array([0, -.35, 1.]))[:, None])
    aside = np.cross(way, up)
    a = np.arange(sides)*2*np.pi/sides
    p = (line[:, None]+aside[:, None]*(np.cos(a)*wide)[None, :, None]+up[:, None]*(np.sin(a)*high)[None, :, None]).reshape(-1, 3)
    n = unit(aside[:, None]*np.cos(a)[None, :, None]/wide+up[:, None]*np.sin(a)[None, :, None]/high).reshape(-1, 3)
    i, k = np.meshgrid(np.arange(len(line)-1), np.arange(sides), indexing='ij')
    x, y, z, v = i*sides+k, i*sides+(k+1) % sides, (i+1)*sides+(k+1) % sides, (i+1)*sides+k
    t = np.concatenate([np.stack([x, y, z], -1).reshape(-1, 3), np.stack([x, z, v], -1).reshape(-1, 3)])
    g = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    t = np.where(((g*n[t[:, 0]]).sum(1) < 0)[:, None], t[:, ::-1], t)
    long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    st = np.stack([np.tile(a*wide, len(line)), np.repeat(long, sides)], 1)
    j = tree.query(np.repeat(line, sides, 0), k=6)[1]
    return piece('lace', 'wool', p, n, w[j].mean(1), st, t, LACE)


# ---------------------------------------------------------------- all of it together

def tucked(sock, upper):
    """A sock ends a finger's breadth inside the shoe. Farther down it could only come through the side of it."""
    from scipy.spatial import cKDTree
    p, f = sock['p'], sock['t']
    rim = upper['p'][(upper['hem'] < .0006) & (upper['p'][:, 2] > .045)]
    deep = np.zeros(len(p))
    for s in (-1, 1):
        mine, r = p[:, 0]*s > 0, rim[rim[:, 0]*s > 0]
        mid = np.median(p[mine], 0)
        a, b = np.arctan2(*(p[mine]-mid)[:, :2].T), np.arctan2(*(r-mid)[:, :2].T)
        gap = abs((a[:, None]-b+np.pi) % (2*np.pi)-np.pi)
        near = np.argsort(gap, 1)[:, :6]
        deep[mine] = np.median(r[near, 2], 1)-p[mine, 2]
    q = p-sock['n']*[1, 1, 0]*(.0030*smooth(.000, .012, deep))[:, None]
    keep = f[deep[f].min(1) < .014]
    t, rest = used(keep, *[x if a != 'p' else q for a, x in ((a, sock[a]) for a in ('p', 'n', 'w', 'st', 'hem', 'seam', 'tone'))])
    return dict(sock, t=t, **dict(zip(('p', 'n', 'w', 'st', 'hem', 'seam', 'tone'), rest)))


def covered(c, d):
    """The skin that lies under the shirt, farther in than one sees at a sleeve, at the neck or under the hem. He keeps it on
    in this scene, so that skin is left out for good, and none of it can come through."""
    from scipy.spatial import cKDTree
    tree, names = cKDTree(c['p6']), bones()
    # The shirt has no edge of its own at the neck, the ribbing has it. What is outside of it there is on his shoulders.
    ring, axis = c['p7'], np.array([0, -.015])
    neck, about = cKDTree(ring), lambda x: np.arctan2(x[:, 0], -(x[:, 1]-axis[1]))
    turned = np.argsort(about(ring))
    wide = lambda x: np.interp(about(x), about(ring)[turned], np.hypot(*(ring[:, :2]-axis).T)[turned], period=2*np.pi)
    beside = lambda x: (np.hypot(*(x[:, :2]-axis).T) > wide(x)+.012) & (abs(x[:, 0]) > .05)
    for part, own in (('head', None), ('torso', None), ('legs', None), ('arms', ('clavicle', 'upper', 'chest', 'spine'))):
        p, w = d[part+'_p'], d[part+'_w']
        far, j = tree.query(p, k=6)
        under = (far[:, 0] < .060) & (c['hem6'][j].min(1) > .035) & ((neck.query(p)[0] > .055) | beside(p))
        if part == 'head':       # his jowls are near the shirt too, but above it
            under &= (c['p6'][j].mean(1)[:, 2] > p[:, 2]+.002) & (p[:, 2] < 1.52)
        if part == 'torso':      # the shirt hangs well away from his belly, and lower down his shorts are over it
            under |= p[:, 2] < 1.32
        if own:
            under &= w[:, [i for i, n in enumerate(names) if n.split('_')[0] in own]].sum(1) > .6
        print('  under the shirt', part, under.sum(), 'of', len(p), 'before', c[part+'_under'].sum(), c.get(part+'_under_tee', np.zeros(1)).sum())
        c[part+'_under'] = c[part+'_under'] | under


def dress():
    """cloth.npz as pack.py reads it, with the skin beneath his socks taken away for good."""
    for f in ('fine.npz', 'hair.npz', 'skin.png', 'hands.png'):
        shutil.copyfile(FROM/f, OWN/f)
    c, d = dict(np.load(FROM/'cloth.npz')), dict(np.load(FROM/'figure.npz'))
    c['p6'], c['w6'], c['n6'] = armpits(c)
    c['p6'], c['w6'], c['n6'] = hung(c)
    c['p6'], c['n6'] = sleeves(c, d)
    worn(c, d)
    c['p6'], c['n6'] = roomy(c, d)
    for i, name in enumerate(c['names']):
        colour = SHIRT if c[f'part{i}'] == 'tee' else CORD if name == 'cord' and c[f'kind{i}'] == 'tape' or c[f'kind{i}'] == 'tape' else SHORTS
        tone = c[f'tone{i}']
        c[f'tone{i}'] = np.array(colour)*(tone.mean(1)/tone.mean())[:, None]
    more = shod()
    more.append(tucked(socks(d), more[0]))
    k = len(c['names'])
    c['names'] = np.concatenate([c['names'], [x['name'] for x in more]])
    for i, x in enumerate(more, k):
        for a in ('p', 'n', 'w', 't', 'st', 'hem', 'seam', 'tone'):
            c[f'{a}{i}'] = x[a]
        c[f'kind{i}'], c[f'part{i}'] = x['kind'], x['part']
    c['legs_under'] = c['legs_under'] | (d['legs_p'][:, 2] < TOP-.010)
    covered(c, d)
    np.savez(OWN/'cloth.npz', **c)
    # Nor may his feet shade the shoes from within.
    d['legs_t'] = d['legs_t'][~c['legs_under'][d['legs_t']].all(1)]
    np.savez(OWN/'figure.npz', **d)
    print('DRESS', {str(n): len(c[f't{i}']) for i, n in enumerate(c['names']) if n != 'lace'}, 'triangles')


# ---------------------------------------------------------------- the scripts of Tools/Near, in this folder and this scene

# What he is seen in, close up.
ACTS = [(SCENE, 'anders.'+a) for a in ('tell', 'look', 'wheel', 'outside', 'strap', 'ready')]


def script(name, *pairs):
    """One of them as a module of its own name, with pieces of its text replaced. Each has to be there exactly
    once, or the script is no longer the one meant."""
    import types
    path = root/'Tools/Near'/(name+'.py')
    text = path.read_text()
    for a, b in pairs:
        assert text.count(a) == 1, (name, text.count(a), a[:90])
        text = text.replace(a, b)
    m = types.ModuleType(name)
    m.__file__, m.HIS = str(path), globals()
    sys.modules[name] = m
    exec(compile(text, str(path), 'exec'), m.__dict__)
    return m


FOLDER = ("root/'work/near'", "HIS['work']")


def shade():
    sys.argv[sys.argv.index('--')+1:] = [WHO]
    m = script('common', FOLDER)
    m.ACTS[WHO], m.steps[:] = ACTS, [WHO]
    # He never takes the shirt off here.
    m.BARE.pop(WHO, None)
    m.WEARS.update({a: ('tee', 'shoes') for _, a in ACTS})
    script('shade')


def pack():
    # The inside of the shirt is not black where it shows at a sleeve or under the hem.
    c, d = np.load(OWN/'cloth.npz'), dict(np.load(OWN/'shade.npz'))
    _, same = np.unique(np.round(c['st6']*5e4).astype(int), axis=0, return_inverse=True)
    most = np.zeros(same.max()+1)
    np.maximum.at(most, same.ravel(), d['cloth6'])
    d['cloth6'] = np.maximum(d['cloth6'], (.55*most[same.ravel()]).astype(d['cloth6'].dtype))
    np.savez(OWN/'shade.npz', **d)
    script('coarse')
    m = script('pack', FOLDER, ("stage = root/'Sources/Kitchen/Stage/Pier'", f"stage = root/'Sources/Kitchen/Stage/{SCENE}'"),
               ("(stage/'Cast.json')", "(root/'Sources/Kitchen/Stage/Pier/Cast.json')"),
               ('from multiprocessing import Pool', "from multiprocessing import get_context\nPool = get_context('fork').Pool"))
    # Seen from a few metres off, the inner side of his shirt is left out, or it comes through the outer one.
    m.APART, m.DARK = 8, 2.
    # When he bends, it came through three centimetres above the hem as well.
    m.LINED = .016
    m.main(WHO)


def afar():
    """Closing/Cast: the plain version of him, with the same colours and with the shoes as an extra part."""
    info = json.loads((stage/'Pier/Cast.json').read_text())
    raw, m = (stage/'Pier/Cast.bin').read_bytes(), info['vertices']
    points, lines = np.frombuffer(raw, '<f4', m*24).reshape(m, 24), np.frombuffer(raw, '<u4', offset=m*96)
    him, out, index, parts, count, total = info['people'][WHO], [], [], [], 0, 0
    d = np.load(OWN/'cloth.npz')
    for part in him['parts']:
        used_, f = np.unique(lines[part['first']:part['first']+part['count']], return_inverse=True)
        v, f = points[used_].copy(), f.reshape(-1, 3)
        if part['name'] == 'body':
            f = f[v[f][:, :, 2].max(1) > TOP-.012]
        if part['name'] in ('clothes', 'tee'):
            v[:, 16:19] *= np.array(SHORTS if part['name'] == 'clothes' else SHIRT)/np.maximum(np.median(v[:, 16:19], 0), 1e-4)
            v[:, 16:19] = np.clip(v[:, 16:19], 0, .6)
        out.append(v), index.append((f+count).ravel())
        parts.append(dict(part, first=total, count=f.size))
        count, total = count+len(v), total+f.size
    # The shoes as they are close up. There are no more triangles in them than in his shirt.
    first = total
    like = json.loads((stage/'Boathouses/Cast.json').read_text())
    b = (stage/'Boathouses/Cast.bin').read_bytes()
    theirs = np.frombuffer(b, '<f4', like['vertices']*24).reshape(-1, 24)
    order = np.frombuffer(b, '<u4', offset=like['vertices']*96)
    part = next(x for x in like['people']['elin']['parts'] if x['name'] == 'trainers')
    model = theirs[np.unique(order[part['first']:part['first']+part['count']])]
    for i, name in enumerate(d['names']):
        if d[f'part{i}'] != 'shoes':
            continue
        p, n, w, t = (d[k+str(i)] for k in ('p', 'n', 'w', 't'))
        v = np.zeros((len(p), 24), '<f4')
        # Everything that is the same on every shoe comes from the ones Elin wears.
        v[:] = np.median(model, 0)
        four = np.argsort(-w, axis=1)[:, :4]
        s = np.take_along_axis(w, four, 1)
        s = np.floor(s/s.sum(1, keepdims=True)*255+.5).astype(int)
        s[:, 0] += 255-s.sum(1)
        shift = np.array([0, 8, 16, 24], '<u4')
        v[:, :3], v[:, 4:7], v[:, 7], v[:, 8:10], v[:, 12:15], v[:, 16:19] = p, n, .55+.45*smooth(.0, .06, p[:, 2]), d[f'st{i}'], p, d[f'tone{i}']
        v[:, 20] = np.bitwise_or.reduce(four.astype('<u4') << shift, axis=1).astype('<u4').view('<f4')
        v[:, 21] = np.bitwise_or.reduce(s.astype('<u4') << shift, axis=1).astype('<u4').view('<f4')
        out.append(v), index.append((t+count).ravel())
        count, total = count+len(v), total+t.size
    parts.append(dict(name='shoes', first=first, count=total-first, extra=True))
    data, order = np.concatenate(out).astype('<f4'), np.concatenate(index).astype('<u4')
    assert np.isfinite(data[:, :20]).all() and order.max() < len(data)
    (stage/SCENE/'Cast.bin').write_bytes(data.tobytes()+order.tobytes())
    (stage/SCENE/'Cast.json').write_text(json.dumps(dict(vertices=len(data), indices=len(order), people={WHO: dict(rest=him['rest'], parts=parts)}))+'\n')
    print('CAST', len(data), len(order), {x['name']: x['count']//3 for x in parts})


# ---------------------------------------------------------------- Maj

def maj():
    """Maj as she is in Pier/, but without the front of her trousers where the apron hangs before it. Her apron follows the
    mean of both thighs. She stood still until now; when she takes a step, one of them came through it. Nobody sees what is
    missing: from behind and below the hem the trousers are whole. Every other point, her face and her hair stay as they are."""
    at, to = stage/'Pier', stage/SCENE
    j = json.loads((at/'Maj.json').read_text())
    b = (at/'Maj.bin').read_bytes()
    point = np.dtype([('p', '<f4', 3), ('n', '<u4'), ('w', 'u1', 4), ('j', 'u1', 4), ('st', '<i2', 2), ('c', 'u1', 4), ('e', 'u1', 4), ('m', '<u2'), ('o', '<u2')])
    v = np.frombuffer(b[j['points'][0]:sum(j['points'])], point).copy()
    # What is left beside the gap can still touch the apron in a long step. In its colour that is one more fold.
    legs, green = v['c'][:, 3] == 4, np.median(v['c'][v['c'][:, 3] == 3][:, :3], 0)
    share = (legs*smooth(.03, -.01, v['p'][:, 1])*smooth(.21, .27, v['p'][:, 2]))[:, None]
    v['c'][:, :3] = np.round(mix(v['c'][:, :3].astype(float), green, share))
    order = np.frombuffer(b[j['triangles'][0]:sum(j['triangles'])], '<u4')
    out, first = [], 0
    for part in j['parts']:
        for level in part['levels']:
            t = order[level[1]:level[1]+level[2]].reshape(-1, 3)
            middle = v['p'][t].mean(1)
            gone = (v['c'][t][:, :, 3] == 4).all(1) & (middle[:, 1] < -.05) & (middle[:, 2] > .25)
            out.append(t[~gone].ravel())
            print('MAJ', level[0], len(t), 'triangles,', gone.sum(), 'left out')
            level[1], level[2] = first, out[-1].size
            first += out[-1].size
    order = np.concatenate(out).astype('<u4').tobytes()
    strands = b[j['strands'][0]:sum(j['strands'])]
    head = b[:j['points'][0]]+v.tobytes()+b[sum(j['points']):j['triangles'][0]]
    pad = bytes(-(len(head)+len(order)) % 16)
    j['triangles'][1], j['strands'][0] = len(order), len(head)+len(order)+len(pad)
    (to/'Maj.bin').write_bytes(head+order+pad+strands)
    (to/'Maj.json').write_text(json.dumps(j)+'\n')
    shutil.copyfile(at/'Maj.jpg', to/'Maj.jpg')


if __name__ == '__main__':
    OWN.mkdir(parents=True, exist_ok=True)
    for step in args:
        dict(shoes=shoes, dress=dress, shade=shade, pack=pack, afar=afar, maj=maj)[step]()
