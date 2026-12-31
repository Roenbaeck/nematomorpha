"""Short hair, and hair that is wet and combed back, strand by strand, for the distance of a conversation.

hair.py grows Maj's bob. The people here have hair that keeps to the skull, so it needs no parting and no fall, but
a direction at every place: it turns round the crown, goes down the sides and lies as it was last brushed on top.
What the two have in common, the skull with its distances, locks and light, comes from hair.py.

    blender -b --factory-startup -P Tools/Near/crop.py -- johan groom      # work/near/johan/hair.npz
    blender -b --factory-startup -P Tools/Near/crop.py -- johan mask       # only what depends on figure.npz, when that is new
    blender -b --factory-startup -P Tools/Near/crop.py -- johan check      # against the skin in all acts
    blender -b --factory-startup -P Tools/Near/crop.py -- johan look three side pose=johan.names@5 tag=name
"""
from pathlib import Path
import sys, time
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hair
from hair import *

NAME = steps[0]
# All lengths in metres from the joint of the head. Angles go round the head from the face, in radians.
STYLES = {
    'police': dict(
        seed=45,
        # Where hair begins: the angle and the height. It has drawn back a little at the temples.
        hairline=[(0, .1300), (.20, .1305), (.36, .1370), (.50, .1400), (.62, .1330), (.76, .1160), (.90, .1010), (1.00, .0860), (1.05, .0660), (1.09, .0400), (1.38, .0380),
                  (1.47, .0690), (1.86, .0700), (1.98, .0560), (2.10, .0160), (2.45, -.0080), (3.15, -.0160)],
        ragged=.0026, ramp=.0110, burn=(.062, .034), crown=(-.012, .048, .172),
        # It is brushed forwards and over to his right. High on his left it turns without a parting.
        part=.046, soft=.034, over=(-.62, -.62, .02), under=(.12, -.80, -.10), front=(-.45, .30, .30),
        # How long it is: by the height on the sides, on top, and how much more at the front.
        sides=[(-.02, .0035), (.03, .0055), (.07, .0085), (.10, .0130), (.125, .0220), (.145, .0295)], fringe=.20,
        lying=[(.03, .0024), (.09, .0048), (.13, .0100), (.165, .0135)],
        counts=dict(top=4600, side=5400, edge=1100, loose=160), widths=(.00034, .00028),
        locks=((70, .16, .10), (330, .34, .16), (1500, .42, .12)), untidy=.075, bend=.10,
        # Share of light hairs on top, at the temples and at the neck. What tone 0 and tone 1 stand for.
        # `full` is how much hair lies over every place at least, in layers.
        white=(.06, .42, .20), tones=(.09, .76), colours=((.020, .015, .012), (.22, .21, .20)), shade=.60, full=1.75),
    'johan': dict(
        seed=40,
        hairline=[(0, .1310), (.22, .1310), (.40, .1345), (.54, .1325), (.68, .1190), (.84, .1030), (.96, .0880), (1.02, .0640), (1.05, .0240), (1.38, .0200),
                  (1.47, .0690), (1.86, .0700), (1.98, .0540), (2.10, .0110), (2.45, -.0140), (3.15, -.0230)],
        ragged=.0034, ramp=.0105, burn=(.060, .016), crown=(.012, .050, .172),
        part=.075, soft=.020, over=(-.42, -.80, .02), under=(.40, -.70, 0), front=(-.62, .62, .50),
        sides=[(-.02, .0060), (.03, .0100), (.07, .0150), (.10, .0210), (.125, .0320), (.145, .0410)], fringe=.10,
        lying=[(.03, .0030), (.09, .0060), (.13, .0110), (.165, .0150)],
        counts=dict(top=4600, side=5000, edge=1100, loose=260), widths=(.00035, .00029),
        locks=((60, .34, .22), (260, .62, .34), (1100, .60, .20)), untidy=.20, bend=.22,
        white=(.05, .10, .05), tones=(.34, .80), colours=((.070, .048, .029), (.310, .218, .125)), shade=.60, full=2.00),
    'anders': dict(
        seed=62,
        hairline=[(0, .1350), (.18, .1360), (.32, .1440), (.46, .1500), (.60, .1450), (.74, .1260), (.88, .1050), (1.00, .0850), (1.05, .0640), (1.09, .0360), (1.38, .0340),
                  (1.47, .0700), (1.86, .0710), (1.98, .0560), (2.10, .0150), (2.45, -.0090), (3.15, -.0190)],
        ragged=.0050, ramp=.0200, burn=(.062, .030), crown=(-.010, .046, .168),
        part=.040, soft=.016, over=(-.80, .30, .05), under=(.55, .40, -.05), front=(-.10, .45, .25),
        sides=[(-.02, .0050), (.03, .0090), (.07, .0140), (.10, .0190), (.125, .0260), (.145, .0320)], fringe=.15,
        lying=[(.03, .0030), (.09, .0060), (.13, .0085), (.165, .0090)],
        # Thinner on top: where, how wide and how much is left in the middle of it.
        bare=[((-.004, .040, .170), .046, .10), ((0, -.066, .158), .036, .45)],
        counts=dict(top=4400, side=5600, edge=1200, loose=240), widths=(.00029, .00028),
        locks=((60, .18, .16), (280, .36, .24), (1200, .44, .16)), untidy=.16, bend=.20,
        white=(.70, .64, .46), tones=(.26, .82), colours=((.075, .067, .059), (.42, .41, .39)), shade=.50, full=2.10),
    'sara': dict(
        seed=35,
        hairline=[(0, .1215), (.15, .1212), (.32, .1240), (.50, .1235), (.66, .1150), (.80, .1020), (.92, .0900), (1.00, .0780), (1.08, .0600), (1.16, .0420), (1.32, .0410),
                  (1.42, .0520), (1.52, .0530), (1.88, .0530), (2.00, .0420), (2.15, .0120), (2.45, -.0140), (3.15, -.0240)],
        ragged=.0046, ramp=.0120, crown=(0, .050, .160),
        ends=[(0, -.040), (1.6, -.042), (2.2, -.046), (3.15, -.052)],
        # How thick wet hair lies: at once, and after a long way.
        thick=(.0006, .0052),
        counts=dict(long=6900, edge=1500, loose=320), widths=(.00034, .00012),
        # Locks before the ears: the side, where they grow (y, z), how many hairs, how long, which way they lean, and one wave.
        strands=[(1, -.066, .094, 26, .118, .30, .075), (1, -.060, .100, 9, .080, .75, .055), (-1, -.058, .088, 17, .086, .15, .060), (-1, -.070, .098, 7, .055, -.35, .045)],
        locks=((60, .12, .10), (210, .50, .16), (640, .90, .05)),
        white=(.0, .0, .0), tones=(.36, .56), colours=((.035, .022, .012), (.160, .110, .060)), shade=.80, full=1.70),
}
LOOK = STYLES[NAME]
rng = np.random.default_rng(LOOK['seed'])
hair.NAME, hair.LOOK, hair.rng = NAME, LOOK, rng
WET = NAME == 'sara'
STEPS = hair.STEPS = 72 if WET else 12
STEP = .0048


def growth(q):
    """How far inside the hairline a point is, in metres. The line is steep before the ears, so it is not enough to
    compare heights there."""
    a, z = around(q)
    line = np.array(LOOK['hairline'])
    at, ends = np.column_stack([a*.08, z]), line*[.08, 1]
    far = np.full(len(q), 9.)
    for b, c in zip(ends, ends[1:]):
        f = np.clip(((at-b)@(c-b))/((c-b)@(c-b)), 0, 1)
        far = np.minimum(far, np.linalg.norm(at-b-f[:, None]*(c-b), axis=1))
    return far*np.sign(z-np.interp(a, *line.T))


def levelled(v, n):
    return v-n*(v*n).sum(1, keepdims=True)


def scalped(head):
    """Where hair grows, 0 to 1 per point of the head, and the fine edge of it. Not on the ears, nor in the mouth."""
    p, n = head.p, head.n
    # No hairline is a clean curve.
    inner = growth(p)+LOOK['ragged']*(.6*noise(p, .016)+.5*noise(p, .006))
    scalp = smooth(-.0010, LOOK['ramp'], inner)*(p[:, 2] > -.036)
    edge = smooth(-.0042, .0005, inner)*smooth(.013, .003, inner)*(p[:, 2] > -.036)
    outer = head.skin.at(p+n*.012) > .005
    scalp, edge = scalp*outer, edge*outer
    for s, e in head.ears.items():
        tree = KDTree(len(e))
        for i, v in enumerate(e):
            tree.insert(Vector(v), i)
        tree.balance()
        own = p[:, 0]*s > .05
        off = smooth(.0045, .0105, np.array([tree.find(Vector(v))[2] for v in p[own]]))
        scalp[own] *= off
        edge[own] *= off
    # A sideburn has no lower edge. It runs out among the stubble.
    burn = LOOK.get('burn')
    if burn:
        e = np.abs(head.ears[1])
        scalp *= 1-smooth(burn[0], burn[1], p[:, 2])*(p[:, 1] < np.median(e[:, 1]))
        # The neck is cut shorter and shorter towards its edge.
        scalp *= 1-.65*smooth(.014, -.018, p[:, 2])*(p[:, 1] > 0)
        # At the temples it is thin, and its edge is no line at all.
        temple = np.exp(-(((around(p)[0]-.80)/.20)**2+((p[:, 2]-.100)/.032)**2))
        scalp *= 1-.60*temple*smooth(.020, .004, inner+.006*noise(p, .010))
        edge *= 1+1.5*temple
    if WET:
        # Before the ears only fine short hair grows, and it hangs.
        e = np.abs(head.ears[1])
        scalp *= 1-.62*smooth(np.median(e[:, 1])+.004, np.median(e[:, 1])-.006, p[:, 1])*smooth(e[:, 2].max()+.004, e[:, 2].max()-.012, p[:, 2])
    for at, wide, left in LOOK.get('bare', ()):
        r = np.linalg.norm((p-at)/[1., 1., 1.6], axis=1)
        scalp *= 1-(1-left)*np.exp(-(r/wide)**2)*(1+.35*noise(p, .018)).clip(0, 1.3)
    # Single points left over beside an ear would be painted as spots.
    group = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel()
    f = group[head.t]
    for _ in range(3):
        at = np.bincount(group, scalp)/np.bincount(group)
        beside = sum(np.bincount(f[:, i], at[f[:, (i+1) % 3]]+at[f[:, (i+2) % 3]], len(at)) for i in range(3))/np.maximum(2*np.bincount(f.ravel(), minlength=len(at)), 1)
        scalp = np.minimum(scalp, (.35*at+.65*beside)[group]*1.15)
    return scalp, edge


def bundles(feature, sizes, uneven, lead_from):
    """As `clusters`, but only some hairs may lead. One that stands off would lift a whole strand."""
    out, own = [], np.flatnonzero(lead_from)
    for k, u in zip(sizes, uneven):
        lead, group = clusters(feature[own], k, u)
        near = KDTree(k)
        for i, v in enumerate(lead):
            near.insert(Vector(feature[own[v], :3]), i)
        near.balance()
        every = np.zeros(len(feature), int)
        every[own] = group
        rest = np.flatnonzero(~lead_from)
        every[rest] = [near.find(Vector(feature[i, :3]))[1] for i in rest]
        out.append((own[lead], every))
    return out


def turned(v, n, a):
    """Turned round the way out of the skin."""
    return v*np.cos(a)[:, None]+np.cross(n, v)*np.sin(a)[:, None]


# ---------------------------------------------------------------- short hair

def lies(p, n):
    """Which way short hair lies at a place on the skull."""
    away = p-LOOK['crown']
    d = unit(levelled(away, n))
    far = np.linalg.norm(away, axis=1)
    d = d+(1.1*np.exp(-(far/.034)**2))[:, None]*np.cross(n, d)
    top = smooth(.112, .150, p[:, 2])*smooth(.064, .012, p[:, 1])
    side = smooth(LOOK['part']-LOOK['soft'], LOOK['part']+LOOK['soft'], p[:, 0])[:, None]
    over = np.array(LOOK['over'])*(1-side)+np.array(LOOK['under'])*side
    over = over+smooth(-.055, -.105, p[:, 1])[:, None]*np.array(LOOK['front'])
    d = d*(1-top)[:, None]+unit(over)*top[:, None]*1.15
    # On the sides it falls, forwards at the temples and to the middle at the neck.
    low = smooth(.132, .078, p[:, 2])
    fore = np.interp(p[:, 1], [-.09, -.05, .0, .04, .09], [-.25, -.10, .28, .20, 0])
    fall = np.column_stack([-.45*np.sign(p[:, 0])*smooth(.03, -.01, p[:, 2])*smooth(.03, .06, p[:, 1]), fore, np.full(len(p), -1.)])
    d = d*(1-low)[:, None]+fall*low[:, None]
    return unit(levelled(d, n))


def grow_short(head, x, m, own):
    step = (own['long']/STEPS)[:, None]
    p = x-m*.0008
    path, d = [p.copy()], None
    for i in range(STEPS):
        s = (i+1)/STEPS
        sd, n = head.skin.at(p, True)
        comb = turned(lies(p, n), n, own['swing']*(.35+.65*s)+own['bend']*(s-.35))
        if d is None:
            d = unit(comb*np.cos(own['rise'])[:, None]+m*np.sin(own['rise'])[:, None])
        high = own['high']*(1-(1-min(1, s*1.5))**2)
        want = unit(comb+n*np.clip((high-sd)/(1.3*step[:, 0]), -.75, .85)[:, None])
        # The tips of longer hair give in to gravity.
        want[:, 2] -= .22*s*s*smooth(.018, .040, own['long'])
        d = unit(d*.50+unit(want)*.50)
        p = clear(head, p+d*step, .0005+.0004*s)
        path.append(p.copy())
    return np.stack(path, 1)


def short(head, scalp, edge, more=None):
    """Everybody's paths but Sara's, and what goes with each hair. `more` are places where some are still missing."""
    p, t, n = head.p, head.t, head.n
    high = smooth(.098, .116, p[:, 2])
    # Where hair parts at the crown nothing lies over the roots, so more of it grows there.
    crown = np.exp(-(np.linalg.norm(p-LOOK['crown']-[0, .006, -.006], axis=1)/.026)**2)*(1-.8*('bare' in LOOK))
    zones = dict(top=scalp*(high+crown*(1-high))*(.55+.6*smooth(.12, .15, p[:, 2])+1.3*crown), side=scalp*(1-high)*(1+.8*smooth(.02, -.02, p[:, 2])), edge=edge, loose=scalp*smooth(.05, .12, p[:, 2]))
    x, m, kind = [], [], []
    for i, (name, d) in enumerate(zones.items()):
        a, b = scatter(p, t, n, d, LOOK['counts'][name])
        x.append(a)
        m.append(b)
        kind.append(np.full(len(a), i))
    x, m, kind = (np.concatenate(v) for v in (x, m, kind))
    if more:
        x, m = more
        kind = np.where(x[:, 2] > .107, 0, 1)
    top, side, rim, loose = (kind == i for i in range(4))
    count = len(x)
    a, z = around(x)
    inner = growth(x)
    long = np.interp(z, *np.array(LOOK['sides']).T)*(1+LOOK['fringe']*smooth(-.045, -.100, x[:, 1])*smooth(.112, .130, z))
    # The neck and the edge over the ear are cut closest.
    long *= np.interp(inner, [0, .010, .024], [.42, .80, 1])
    # Hairs that grow side by side and lie the same way belong together.
    feature = np.concatenate([x, .012*lies(x, m)], 1)
    levels = bundles(feature, [min(k, max(count//8, 1)) if more else k for k, _, _ in LOOK['locks']], (.35, .35, .25), top | side)

    def mixed(first, second, third, single):
        return sum(amount*rng.normal(size=len(lead))[group] for amount, (lead, group) in zip((first, second, third), levels))+single*rng.normal(size=count)
    u, b = LOOK['untidy'], LOOK['bend']
    over = smooth(.09, .13, z)
    own = dict(
        long=long*np.clip(1+mixed(.05, .09, .06, .09), .55, 1.5),
        high=np.interp(z, *np.array(LOOK['lying']).T)*np.clip(.72+mixed(.10, .20, .10, 0)+.62*(rng.random(count)-.5), .10, 1.6),
        swing=mixed(.8*u, 1.3*u, .6*u, .5*u)*(.45+.55*over)+noise(x, .05)*u*.8, bend=mixed(b, 1.6*b, b, b)*(.4+.6*over),
        rise=np.clip(rng.uniform(.35, .95, count)*(1-.45*(1-over)), .12, 1.2))
    k = rim.sum()
    own['long'][rim] = np.clip(long[rim]*rng.uniform(.5, 1.5, k), .003, .03)
    own['high'][rim] *= .55
    own['rise'][rim] = rng.uniform(.12, .55, k)
    own['swing'][rim] += rng.normal(0, .22, k)
    k = loose.sum()
    own['long'][loose] *= rng.uniform(.9, 1.35, k)
    own['high'][loose] *= rng.uniform(1.25, 1.9, k)
    own['swing'][loose] += rng.normal(0, .35, k)
    own['bend'][loose] += rng.normal(0, .5, k)
    path = grow_short(head, x, m, own)
    last = np.full(count, STEPS+1)
    f = np.arange(STEPS+1)[None]/STEPS
    alone = np.where(loose, .1, np.where(rim, .35, 1-.8*(rng.random(count) < .07)))[:, None]*(.6 if more else 1)
    for (lead, group), (_, most, spread) in zip(levels, LOOK['locks']):
        k = np.clip(most+spread*rng.normal(size=len(lead)), 0, .92)[group][:, None]*smooth(.10, .95, f)
        path = gather(path, lead, group, k*alone*(.35+.65*over)[:, None])
    path = clear(head, path, np.minimum(.0006+.004*f*own['long'][:, None]/.03, .0012))
    # Light and dark hairs stand among each other, light ones most at the temples.
    temple = smooth(1.45, 1.05, a)*smooth(.55, .80, a)*smooth(.150, .120, z)
    neck = smooth(.085, .03, z)*(1-temple)
    w0, w1, w2 = LOOK['white']
    share = w0*(1-np.maximum(temple, neck))+w1*temple+w2*neck
    streak = mixed(.04, .10, .10, 0)+.08*noise(x, .04)
    dark, bright = LOOK['tones']
    tone = np.where(rng.random(count) < np.clip(share+streak*(w0 > .1), .0, .97), rng.normal(bright, .09, count), rng.normal(dark, .09, count))+.35*streak
    wide, narrow = LOOK['widths']
    width = (narrow+(wide-narrow)*over)*rng.uniform(.75, 1.25, count)
    width[rim] = rng.uniform(.00010, .00018, rim.sum())
    width[loose] = rng.uniform(.00010, .00018, loose.sum())
    points = np.clip(np.round(2.1+own['long']*(76 if NAME == 'johan' else 85)), 3, 6).astype(int)
    points[loose] = np.clip(points[loose]+1, 4, 8)
    lock = levels[1][1]
    # What falls to a point: how much a hair thins out towards its end.
    return dict(path=path, last=last, width=width, tone=tone, points=points, sway=np.zeros(count), lock=lock, thin=np.full(count, .72), power=np.full(count, 2.), root=.45*smooth(.012, .002, inner))


# ---------------------------------------------------------------- wet hair, combed back

def grow_wet(head, x, m, own):
    """Back over the head and over the ears, then down behind them to the neck."""
    count = len(x)
    p, s = x-m*.0008, np.zeros(count)
    path, last = [p.copy()], np.full(count, STEPS)
    going, passed = np.ones(count, bool), np.zeros(count, bool)
    ear = np.abs(head.ears[1])
    top, rear, fore = ear[:, 2].max(), ear[:, 1].max(), ear[:, 1].min()
    thin, thick = LOOK['thick']
    d = None
    for i in range(STEPS):
        sd, n = head.skin.at(p, True)
        side = np.sign(p[:, 0]+1e-9)
        # The comb starts at the forehead, spreads a little and comes down at the back.
        behind = smooth(-.020, .070, p[:, 1])
        # At the corners of the forehead it goes up and back like the rest, not straight to the side.
        corner = smooth(-.030, -.062, p[:, 1])*smooth(.078, .100, p[:, 2])
        back = np.column_stack([p[:, 0]*3.2*(1-.6*corner), np.full(count, 1.), (-.10-.55*smooth(.135, .07, p[:, 2]))*(1-corner)+.40*corner])
        fall = np.tile(head.down, (count, 1))+np.column_stack([-side*.13*smooth(.06, .0, p[:, 2]), 0*s, 0*s])
        comb = unit(levelled(back, n))*(1-behind)[:, None]+unit(levelled(fall, n))*behind[:, None]
        # What starts in front of an ear passes over it, each hair through its own place.
        gate = np.column_stack([side*.075, rear-.010+own['gate']*.030, top+.0015+own['gate']*.014])
        to = gate-p
        far = np.linalg.norm(to[:, 1:], axis=1)
        passed |= (far < .010) | (p[:, 1] > gate[:, 1])
        on = own['tuck']*~passed*(.35+.65*smooth(.110, .050, far))
        comb = comb*(1-on)[:, None]+unit(levelled(to, n))*on[:, None]*1.2
        comb = unit(levelled(comb, n))
        a = own['swing']*smooth(-.01, .05, s)+own['bend']*np.sin(s*own['wave']+own['phase'])*smooth(.01, .07, s)
        comb = turned(comb, n, a*(1-.6*own['tuck']*~passed))
        high = (thin+thick*(1-np.exp(-s/.11)))*own['high']+own['lift']*smooth(0, .05, s)
        held = own['tuck']*smooth(.05, .01, abs(p[:, 1]-rear))*smooth(top-.05, top, p[:, 2])*smooth(top+.05, top+.02, p[:, 2])
        high = high*(1-.5*held)
        off = high-sd
        want = comb+n*np.where(off > 0, np.minimum(off/(1.6*STEP), .9), np.maximum(off/(2.*STEP), -.75))[:, None]
        # Behind the ear it stays behind it.
        line = np.interp(p[:, 2], [top-.075, top-.055, top-.01, top+.006], [rear-.014, rear-.002, rear+.004, rear-.012])+own['edge']*.02
        want[:, 1] += np.clip((line-p[:, 1])/.008, 0, 1.6)*passed*(p[:, 2] < top+.004)
        # A lock that has come loose at the temple hangs before the ear.
        free = own['free'][:, None]
        want = want*(1-free)+free*(head.down+np.column_stack([-side*.10, own['swing']*.6-.05+own['bend']*np.sin(s*own['wave']+own['phase']), 0*s])+n*np.clip((.0012-sd)/STEP, -.45, .8)[:, None])
        want = unit(want)
        if d is None:
            d = unit(comb*np.cos(own['rise'])[:, None]+m*np.sin(own['rise'])[:, None])
        d = unit(d*.45+want*.55)
        q = clear(head, p+d*STEP, .0006+.12*np.minimum(high, .004)*smooth(.0, .03, s))
        bent = (q[:, 1] > .025) & (q[:, 2] < own['cut']+.013) & (head.near.at(q) < .0035)
        going &= (q[:, 2] > own['cut']) & (s < own['most']) & ~bent
        last = np.where(going, last, np.minimum(last, i))
        p = np.where(going[:, None], q, p)
        s = s+STEP*going
        path.append(p.copy())
    return np.stack(path, 1), last+1


def wet(head, scalp, edge, more=None):
    p, t, n = head.p, head.t, head.n
    ear = np.abs(head.ears[1])
    top, rear = ear[:, 2].max(), ear[:, 1].max()
    zones = dict(long=scalp*(.55+.9*smooth(-.02, -.09, p[:, 1])+.3*smooth(.10, .14, p[:, 2])+.75*smooth(.125, .095, p[:, 2])*smooth(.030, .0, p[:, 1])*smooth(top-.010, top+.006, p[:, 2])), edge=edge*(1+smooth(-.02, -.06, p[:, 1])), loose=scalp*smooth(.03, .10, p[:, 2]))
    x, m, kind = [], [], []
    for i, (name, d) in enumerate(zones.items()):
        a, b = scatter(p, t, n, d, LOOK['counts'][name])
        x.append(a)
        m.append(b)
        kind.append(np.full(len(a), i))
    x, m, kind = (np.concatenate(v) for v in (x, m, kind))
    if more:
        x, m = more
        kind = np.zeros(len(x), int)
    long, rim, loose = (kind == i for i in range(3))
    count = len(x)
    a, z = around(x)
    own = dict(
        tuck=smooth(rear+.010, rear-.006, x[:, 1])*smooth(top+.040, top+.018, z),
        gate=np.clip(smooth(top-.02, top+.045, z)*.8+rng.normal(size=count)*.10+.08, 0, 1),
        edge=np.zeros(count), high=np.ones(count), lift=np.zeros(count), swing=np.zeros(count), bend=np.zeros(count), free=np.zeros(count),
        wave=np.full(count, 40.), phase=np.zeros(count), rise=np.full(count, .20), most=np.full(count, .40), cut=np.interp(a, *np.array(LOOK['ends']).T))
    path, last = grow_wet(head, x, m, own)
    row = np.arange(count)
    at = lambda f: path[row, ((last-1)*f).astype(int)]
    # A comb leaves parallel strands, so hairs belong together that lie beside each other all the way.
    feature = np.concatenate([.9*x, 1.*path[:, 8], .8*path[:, 18], .5*path[:, 32], .4*at(.95)], 1)
    burn = (x[:, 1] < np.median(ear[:, 1])) & (z < top-.012)
    if more and not (long & ~burn).any():
        burn[:] = False
    levels = bundles(feature, [min(k, max((~burn).sum()//5, 1)) if more else k for k, _, _ in LOOK['locks']], (.30, .40, .35), long & ~burn)

    def mixed(first, second, third, single):
        return sum(amount*rng.normal(size=len(lead))[group] for amount, (lead, group) in zip((first, second, third), levels))+single*rng.normal(size=count)
    own['swing'] = mixed(.035, .055, .025, .012)
    own['bend'] = abs(mixed(.03, .03, .012, .01))
    own['wave'] = 2*math.pi/np.clip(.13+mixed(.02, .02, .006, .004), .07, .22)
    own['phase'] = mixed(1.4, 1., .3, .2)
    own['high'] = np.clip(1+mixed(.14, .34, .26, .06), .20, 2.1)
    own['edge'] = mixed(.06, .10, .05, .03)
    own['rise'] = rng.uniform(.05, .32, count)
    own['cut'] = own['cut']+mixed(.004, .008, .005, .001)+abs(rng.normal(size=count))*.002+(rng.random(count) < .12)*rng.uniform(0, .04, count)
    own['cut'] += .010*smooth(.08, .0, z)
    own['most'] = np.clip(.335+mixed(.012, .022, .012, .010), .2, .40)
    hang = smooth(top-.002, top-.016, z)*(x[:, 1] < np.median(ear[:, 1]))
    own['free'] = .85*hang
    # New growth at the hairline: short and fine, plastered to the skin by the water.
    k = rim.sum()
    own['most'][rim] = np.clip(rng.gamma(2.4, .010, k), .006, .070)
    own['swing'][rim] += rng.normal(0, .26, k)
    own['bend'][rim] = rng.uniform(.05, .45, k)
    own['wave'][rim] = 2*math.pi/rng.uniform(.03, .08, k)
    own['high'][rim] = rng.uniform(.15, .6, k)
    own['rise'][rim] = rng.uniform(.02, .25, k)
    own['most'][burn] = rng.uniform(.007, .021, burn.sum())
    own['tuck'][burn] = 0
    own['swing'][burn] = rng.normal(.45, .30, burn.sum())
    own['bend'][burn] = rng.uniform(0, .3, burn.sum())
    # An hour in the wind has dried a few, and they stand off.
    k = loose.sum()
    own['high'][loose] = rng.uniform(1.0, 1.9, k)
    own['lift'][loose] = rng.gamma(1.3, .0010, k)
    own['swing'][loose] += rng.normal(0, .18, k)
    own['bend'][loose] = rng.uniform(.05, .28, k)
    own['wave'][loose] = 2*math.pi/rng.uniform(.06, .16, k)
    own['most'][loose] = rng.uniform(.03, .20, k)
    if more:
        # Single hairs that cross the gaps between the strands.
        own['swing'] += rng.normal(0, .075, count)
        own['most'] = np.where(burn, own['most'], rng.uniform(.05, .15, count))
    # A few thin locks at the temples were missed by the hand that stroked it back. They cling to the cheek.
    strand = np.zeros(count, int)
    for i, (sx, sy, sz, many, reach, lean, wave) in enumerate(() if more else LOOK['strands'], 1):
        near = np.flatnonzero(long & (x[:, 0]*sx > 0) & ~burn & (strand == 0))
        near = near[np.argsort(np.linalg.norm(x[near][:, 1:]-[sy, sz], axis=1))[:many]]
        strand[near] = i
        own['free'][near], own['tuck'][near] = .94, 0
        own['swing'][near] = lean+rng.normal(0, .03, many)
        own['most'][near] = reach*rng.uniform(.60, 1.02, many)
        own['cut'][near] = -.09
        own['bend'][near] = .42
        own['wave'][near] = 2*math.pi/wave
        own['phase'][near] = 1.7*i
    path, last = grow_wet(head, x, m, own)
    u = np.minimum(np.arange(STEPS+1)[None]/np.maximum(last-1, 1)[:, None], 1)
    s = np.arange(STEPS+1)[None]*STEP
    still = strand > 0
    alone = np.where(still, 0, np.where(long & ~burn, 1-.85*(rng.random(count) < .035), np.where(rim | burn, .55, .10)))[:, None]*(.3 if more else 1)
    for (lead, group), (_, most, spread) in zip(levels, LOOK['locks']):
        k = np.clip(most+spread*rng.normal(size=len(lead)), .05, .93)[group][:, None]*smooth(.000, .034, s)
        # They run into each other and part again.
        k *= 1-.45*smooth(.1, .9, np.sin(s*np.exp(rng.normal(3.5, .3, len(lead)))[group][:, None]+rng.uniform(0, 6.3, len(lead))[group][:, None]))
        path = gather(path, lead, group, k*alone)
    for i in range(1, strand.max()+1):
        own_ = np.flatnonzero(strand == i)
        middle = path[own_].mean(0, keepdims=True)
        path[own_] += (middle-path[own_])*(.86*smooth(.02, .35, u[own_]))[..., None]
    # Nothing lies across an ear.
    lost = np.zeros(count, bool)
    for sx, e in head.ears.items():
        cell = lambda q: tuple(np.clip(((q[..., 1:]-e.min(0)[1:]+.012)/.004).astype(int), 0, 39).T)
        outside = np.full((40, 40), 1.)
        for v in e:
            a_, b_ = cell(v)
            for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                outside[a_+i, b_+j] = max(abs(v[0]), outside[a_+i, b_+j] % 1)
        lost |= ((path[..., 0]*sx > 0) & (abs(path[..., 0]) > outside[cell(path)].T-.0008)).any(1) & ~rim & ~burn & ~still
    print('off the ears', lost.sum())
    last = np.where(lost, 0, last)
    path = clear(head, path, np.minimum(.0006+.02*u, .0014))
    for _ in range(2):
        path[:, 1:-1] = np.where((np.arange(1, STEPS)[None] < last[:, None]-1)[..., None], path[:, 1:-1]*.5+(path[:, :-2]+path[:, 2:])*.25, path[:, 1:-1])
    # Wet strands differ in how dark they are. What has dried is lighter.
    tone = LOOK['tones'][0]+mixed(.04, .12, .11, .04)+.05*noise(x, .05)
    tone[loose] = LOOK['tones'][1]+rng.uniform(0, .45, loose.sum())
    tone[rim] += rng.uniform(-.05, .22, rim.sum())
    wide, narrow = LOOK['widths']
    width = wide*rng.uniform(.72, 1.25, count)*(1-.25*smooth(.125, .15, z))
    width[rim | burn] = rng.uniform(.00012, .00022, (rim | burn).sum())
    width[loose] = narrow*rng.uniform(.75, 1.25, loose.sum())
    width[still] = .00024
    points = np.clip(np.round(5.+last*STEP*26), 6, 13).astype(int)
    points[rim | burn] = np.clip(last[rim | burn]*.7, 4, 7)
    points[loose] = np.clip(last[loose]*.36, 5, 16).astype(int)
    points[still] = 13
    sway = np.where(still, .55, np.where(loose, .3, .0))
    return dict(path=path, last=last, width=width, tone=tone, points=points, sway=sway, lock=np.where(long, levels[1][1], -1), thin=np.full(count, .55), power=np.full(count, 3.), root=.62*smooth(.012, .002, growth(x)))


# ---------------------------------------------------------------- everybody

def layers(made_, x, m, wide):
    """How much hair lies over places on the scalp, within `wide` of them: its area on the area of the skin."""
    step = .0006 if WET else .00125
    path, last, width = made_['path'], made_['last'], made_['width']
    low = x.min(0)-.03
    size = np.ceil((x.max(0)+.03-low)/step).astype(int)+1
    grid = np.zeros(size, 'f4')
    a, b = path[:, :-1], path[:, 1:]
    use = np.arange(a.shape[1])[None] < last[:, None]-1
    a, b, w = a[use], b[use], np.repeat(width, use.sum(1))
    area = np.linalg.norm(b-a, axis=1)*w
    parts = 10 if WET else 5
    for f in (np.arange(parts)+.5)/parts:
        i = ((a+(b-a)*f-low)/step).astype(int)
        ok = ((i >= 0) & (i < size)).all(1)
        np.add.at(grid, tuple(i[ok].T), (area/parts)[ok])
    grid /= step**3
    u = unit(np.cross(m, [.31, .52, .79]))
    v = np.cross(m, u)
    out = np.zeros(len(x))
    turn = math.pi*(3-math.sqrt(5))
    for k in range(21):
        r = wide*math.sqrt((k+.5)/21)
        at = x+u*(r*math.cos(k*turn))+v*(r*math.sin(k*turn))
        for h in np.arange(-.0005, .010 if WET else .016, step):
            i = ((at+m*h-low)/step).astype(int)
            out += grid[tuple(np.clip(i, 0, size-1).T)]*step/21
    return out


def filled(head, scalp, edge):
    """All paths. Where too little lies over the scalp, more is planted, until no place is bare that should not be."""
    grow = wet if WET else short
    made_ = grow(head, scalp, edge)
    # Not at the hairline, which thins out, nor where somebody has little hair left.
    due = smooth(.45, .85, scalp)
    x, m = scatter(head.p, head.t, head.n, due, 60000 if WET else 26000)
    near = KDTree(len(head.p))
    for i, v in enumerate(head.p):
        near.insert(Vector(v), i)
    near.balance()
    want = LOOK['full']*due[[near.find(Vector(v))[1] for v in x]]
    if not WET:
        # Where it is cut close the skin may show through.
        want *= .48+.52*smooth(.055, .120, x[:, 2])
    if 'bare' in LOOK:
        want *= scalp[[near.find(Vector(v))[1] for v in x]]
    piece = surface(head, due)/len(x)
    wide = .0012 if WET else .0028
    for turn in range(5):
        have = layers(made_, x, m, wide)
        lack = np.maximum(want-have, 0)
        print('layers', np.percentile((have/np.maximum(want, 1e-6))[want > .05], [0, 1, 5, 25, 50]).round(2), 'thin', round((lack > .5*want).sum()*piece*1e4, 1), 'cm2, hairs', len(made_['path']))
        if turn == 4 or lack.sum() < 1e-6:
            break
        long = np.linalg.norm(np.diff(made_['path'], axis=1), axis=2)
        long = (long*(np.arange(long.shape[1])[None] < made_['last'][:, None]-1)).sum(1)
        each = np.median((long*made_['width'])[made_['width'] > .00018])
        many = int(lack.sum()*piece/each*(1.2 if WET else .9))
        if many < 12:
            break
        chosen = rng.choice(len(x), min(many, len(x)//4), replace=False, p=lack/lack.sum()) if (lack > 0).sum() >= min(many, len(x)//4) else np.flatnonzero(lack > 0)
        extra = grow(head, scalp, edge, (x[chosen]+rng.normal(0, .0004, (len(chosen), 3)), m[chosen]))
        made_ = {k: np.concatenate([made_[k], extra[k]]) for k in made_}
    return made_


def surface(head, weight):
    """The area of the skin, where `weight` is 1."""
    a, b, c = (head.p[head.t[:, i]] for i in range(3))
    return (np.linalg.norm(np.cross(b-a, c-a), axis=1)/2*weight[head.t].mean(1)).sum()


def lit(head, q, start, width, away):
    """As `surrounded` in hair.py, but fine enough to tell a strand from the gap beside it."""
    step, reach = (.0020, (.002, .004, .007, .011, .016, .023, .033)) if WET else (.0025, (.0025, .005, .009, .014, .020, .028, .038))
    low = q.min(0)-.012
    size = np.ceil((q.max(0)+.012-low)/step).astype(int)+1
    a, _ = pieces_of(q, start)
    b = q[a+1]
    parts = 10
    area = np.linalg.norm(b-q[a], axis=1)*(width[a]+width[a+1])/2
    grid = np.zeros(size)
    for f in (np.arange(parts)+.5)/parts:
        i = ((q[a]+(b-q[a])*f-low)/step).astype(int)
        np.add.at(grid, tuple(i.T), area/parts)
    grid /= step**3
    for axis in range(3):
        grid = (np.roll(grid, 1, axis)+np.roll(grid, -1, axis)+3*grid)/5
    slope = np.stack(np.gradient(grid, step), -1)
    i = tuple(((q-low)/step).astype(int).T)
    local = -slope[i]/(np.linalg.norm(slope[i], axis=1, keepdims=True)+.15*np.percentile(np.linalg.norm(slope, axis=3), 97))
    away = unit(away*.60+local*.60)
    turn = math.pi*(3-math.sqrt(5))*np.arange(56)
    h = 1-(np.arange(56)+.5)/28
    ways = np.column_stack([np.sqrt(1-h*h)*np.cos(turn), np.sqrt(1-h*h)*np.sin(turn), h])
    total, seen_ = np.zeros(len(q)), np.zeros(len(q))
    for w in ways:
        depth, wall, before = np.zeros(len(q)), np.ones(len(q)), step*.4
        for r in reach:
            v = q+w*r
            i = np.clip(((v-low)/step).astype(int), 0, size-1)
            depth += grid[tuple(i.T)]*(r-before)
            wall = np.minimum(wall, smooth(-.001, .002, head.skin.at(v)))
            before = r
        weight = np.maximum(.12+(away@w), 0)*(1+.35*w[2])
        total += weight
        seen_ += weight*np.exp(-LOOK['shade']*depth)*wall
    return away, np.clip(seen_/total*1.15, .04, 1)


def founded():
    """The person and the head. Low hair bends with the neck, so nothing comes nearer to it than at rest."""
    person = tailor(NAME)
    head = Head(person)
    head.near = Field(head.near.low, head.near.step, np.full_like(head.near.v, .1))
    return person, head


def groom():
    begun = time.time()
    person, head = founded()
    print('ready', round(time.time()-begun, 1))
    scalp, edge = scalped(head)
    made_ = filled(head, scalp, edge)
    print('grown', round(time.time()-begun, 1))
    path, last, count = made_['path'], made_['last'], len(made_['path'])
    out = dict(points=[], start=[0], width=[], seed=[], tone=[], sway=[], lock=[])
    for i in rng.permutation(count):
        q = resampled(path[i], last[i], made_['points'][i]) if last[i] > 1 else None
        if q is None:
            continue
        s = np.linspace(0, 1, len(q))
        out['points'].append(q)
        out['width'].append(made_['width'][i]*(1-made_['thin'][i]*s**made_['power'][i])*(1-made_['root'][i]*(1-smooth(0, .3, s))))
        out['seed'].append(np.full(len(q), rng.random()))
        # Roots are darker, tips a little lighter.
        out['tone'].append(np.clip(made_['tone'][i]-.04*(1-s)**3+.03*s, .02, 1))
        out['sway'].append(made_['sway'][i]*smooth(.1, 1., s))
        out['lock'].append(np.full(len(q), made_['lock'][i]))
        out['start'].append(out['start'][-1]+len(q))
    out = {k: np.concatenate(v) if k != 'start' else np.array(v) for k, v in out.items()}
    q, start = out['points'], out['start']
    q = settled(head, q, start)
    out['points'] = q
    print('hairs', len(start)-1, 'points', len(q), round(time.time()-begun, 1))
    out['kind'] = np.zeros(len(q), int)
    rooted(person, head, out, scalp)
    out['down'] = head.down
    out['colours'] = np.array(LOOK['colours'])
    out['out'], out['open'] = lit(head, q, start, out['width'], head.skin.at(q, True)[1])
    np.savez(person.folder/'hair.npz', **out)
    print('open', np.percentile(out['open'], [1, 10, 25, 50, 75, 90, 99]).round(2), 'done', round(time.time()-begun, 1))


def rooted(person, head, out, scalp):
    """What depends on the points of the head: where each hair stands on it, what follows the neck, and the scalp."""
    q, start = out['points'], out['start']
    tree = KDTree(len(head.p))
    for i, v in enumerate(head.p):
        tree.insert(Vector(v), i)
    tree.balance()
    near = np.array([tree.find(Vector(v))[1] for v in q])
    out['root'] = np.repeat(near[start[:-1]], np.diff(start))
    # What lies on the neck follows it: the share of the neck's joint at each point, the rest is the head's.
    w = np.load(person.folder/'figure.npz')['head_w'][near]
    share = 1-w[:, 4]/np.maximum(w[:, 2:5].sum(1), 1e-6)
    out['neck'] = share*smooth(.022, .006, head.skin.at(q))
    # How much the hair hides of the scalp and darkens it, per point of the head, for whoever paints the skin.
    out['scalp'] = smooth(0, .75, scalp)


def mask():
    """The same hair on a figure that has been made again with other points."""
    person, head = founded()
    out = dict(np.load(person.folder/'hair.npz'))
    rooted(person, head, out, scalped(head)[0])
    np.savez(person.folder/'hair.npz', **out)
    print('mask', len(out['scalp']), 'points of the head')


def check():
    """Hair against skin in every act: how many places on the hairs are inside, and how far."""
    person, head = founded()
    d = np.load(person.folder/'hair.npz')
    q, start, c = d['points'], d['start'], person.joints['head']
    print(len(start)-1, 'hairs', len(q), 'points', np.isfinite(q).all() and 'all finite' or 'BROKEN')
    for where, act in [('Pier', None)]+ACTS[NAME]+BARE.get(NAME, []):
        worst, count, deep = 0, 0, 0
        for s in moments(person, where, act, 5) if act else (0,):
            m = person.moment(act, s, where) if act else np.tile(np.eye(4), (27, 1, 1))
            y = np.column_stack([q+c, np.ones(len(q))])
            k = d['neck'][:, None]
            x = (y@m[4].T*(1-k)+y@m[3].T*k)[:, :3]
            y = (x-m[4, :3, 3])@m[4, :3, :3]-c
            field = distances(seen(person, m, head.whole, head.whole_w), head.whole_t, (-.16, -.17, -.12), (.16, .16, .21), .003, .02)
            inner = np.ones(len(q), bool)
            inner[start[:-1]] = False
            sd = field.at(y[inner])
            worst, count, deep = min(worst, sd.min()), count+(sd < 0).sum(), deep+(sd < -.0012).sum()
        print(act or 'at rest', count, 'points inside,', deep, 'by more than 1.2 mm, deepest %.1f mm' % (-worst*1000))


def pictures():
    """Quick pictures in the studio, in the colours of this person."""
    person = tailor(NAME)
    folder = person.folder/'hair'
    folder.mkdir(exist_ok=True)
    asked = steps[steps.index('look')+1:]
    said = dict(v.split('=') for v in asked if '=' in v)
    d = np.load(person.folder/'hair.npz')
    # Head and neck are all that hair needs.
    pieces = [x for x in made(person) if x.get('name') in ('head', 'Eyes', None)]
    head = next(x for x in pieces if x.get('name') == 'head')
    x = head['p']-person.joints['head']
    head['t'] = head['t'][((x[:, 2] > -.078) & (np.linalg.norm(x[:, :2]-[0, .0], axis=1) < .15))[head['t']].all(1)]
    head['t'] = head['t'][~((x[:, 2] < -.045) & (np.linalg.norm(x[:, :2]-[0, .010], axis=1) > .092) & (x[:, 1] > -.03))[head['t']].any(1)]
    a, b = d['colours']
    tone = d['tone'][:, None]
    if 'points' in pieces[-1]:
        pieces[-1]['colour'] = a*(1-tone)+b*tone
    # skin.py paints the scalp under the hair. Until then this stands for it.
    if len(d['scalp']) == len(head['colour']) and 'painted' not in asked:
        k = (.78 if WET else .80)*d['scalp'][:, None]
        root = a+(b-a)*np.median(d['tone'])
        head['colour'] = head['colour']*(1-k)+root*k*1.1
    if 'red' in asked:
        head['colour'] = np.tile([.9, 0, 0], (len(head['p']), 1))
    pose = np.tile(np.eye(4), (27, 1, 1))
    if 'pose' in said:
        act, s = said['pose'].split('@')
        pose = person.moment(act, float(s))
    more = dict(MORE, crown=((0, .55, 1.5), (0, .03, .10), .26), line=((-.25, -1.3, .45), (0, -.06, .12), .15), temple=((-1.3, -.7, .20), (-.05, -.03, .08), .14),
                nape=((-.5, 1.4, .0), (0, .03, .0), .20), near=((-.35, -.70, .22), (0, 0, .055), .30), down=((0, -.55, .75), (0, 0, .10), .28))
    views = [(v, *(more[v] if v in more else VIEWS[v])) for v in asked if v in more or v in VIEWS]
    if 'against' in asked:
        pose = np.array(Matrix.Rotation(math.pi, 4, 'Z')) @ pose
        views = [(v, *(np.array(e)*[-1, -1, 1] for e in (eye, aim)), tall) for v, eye, aim, tall in views]
    size = (1000, 1200) if 'large' in asked else (560, 680)
    if 'pose' in said and 'points' in pieces[-1]:
        # The studio turns hair with the head. What follows the neck is moved beforehand.
        x, k, c = pieces[-1], d['neck'][:, None], person.joints['head']
        y = np.column_stack([x['points']+c, np.ones(len(k))])
        y = (y@pose[4].T*(1-k)+y@pose[3].T*k)[:, :3]
        x['points'] = (y-pose[4, :3, 3])@pose[4, :3, :3]-c
    show(person, pieces, views, folder/said.get('tag', 'try'), pose=pose, size=size, samples=int(said.get('samples', 28)))


for step in steps[1:]:
    if step in ('groom', 'mask', 'check', 'look'):
        dict(groom=groom, mask=mask, check=check, look=pictures)[step]()
