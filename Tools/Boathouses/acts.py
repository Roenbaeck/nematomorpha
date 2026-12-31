"""What Elin and Nils do at the boathouses: Stage/Boathouses/Acts.bin and .json, and Doors.json.

    python3 Tools/Boathouses/acts.py [name ...] [--dry]        # needs numpy, not Blender

Every movement is a recording, placed and settled with Tools/Cast/acting.py, whose guide is the one to
read. The places and lengths are those of README.md. A name, such as elin.heave or nils, makes that alone
and keeps the rest. ground.py knows how the ground lies and where the doors and the trailer are.

Two acts are carried by the trailer: nils.haul and nils.hold. They are made in its frame, where the
ground is 0 and he faces +y. nils.haul walks forward over a ground that slides back at PACE.
"""
import sys
sys.dont_write_bytecode = True
from fnmatch import fnmatch
from functools import cache
from pathlib import Path
import json, time, traceback
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent/'Cast')]
import acting
from acting import *
import ground
from ground import height as yard, even as rolling, on_leaf, swung, carried, FIRST, LAST

OUT = root/'Sources/Kitchen/Stage/Boathouses'
PACE = .62                              # how fast the trailer rolls


def nils_too():
    """Nils is not in the cast of the beach, so his proportions and his skin come from here."""
    acting.rigs()['nils'] = json.loads((here/'rig.json').read_text())
    theirs = acting.mesh

    def mesh(who):
        if who != 'nils':
            return theirs(who)
        before, acting.folder = acting.folder, OUT
        try:
            return theirs(who)
        finally:
            acting.folder = before
    acting.mesh = mesh


nils_too()

# ---------------------------------------------------------------- places

AT = dict(look=(-9.30, -13.70), leaf=(6.55, -8.05), aside=(7.20, -9.35), guide=(3.70, -10.40), phone=(4.45, -14.60), rope=(5.90, -2.90),
          push=(5.75, -7.00), out=(5.23, -8.12), wait=(7.88, -5.02), tell=(7.35, -14.35), hook=(7.60, -2.80))
AT = {k: np.array(v) for k, v in AT.items()}
YOU = 1.525


def eyes(xy, up=YOU):
    """The eyes of somebody who stands there."""
    return np.array([*xy[:2], float(yard(*xy[:2]))+up])


ELIN, NILS = 1.52, 1.62                 # how high their own eyes are
ARRIVE, DOORS, VERGE = eyes((-10.80, -15.20)), eyes((5.35, -9.35)), eyes((6.00, -15.70))


def deg(a):
    return np.radians(np.asarray(a, float))


# ---------------------------------------------------------------- small tools, most of them from the evening

def loop(seconds):
    """The instants of a loop, and the same with enough more to fold its end over its start."""
    n = round(seconds*RATE)
    return n, np.arange(n)/RATE


def restless(t, period, seed, rates=(2, 3, 5), even_=1.):
    """An uneven swinging between about -1 and 1 that repeats after `period`."""
    r = np.random.default_rng(seed)
    a = np.array([k**-even_ for k in rates])
    a /= a.sum()
    return sum(x*np.sin(2*pi*(k*t/period+p)) for k, x, p in zip(rates, a, r.uniform(0, 1, len(rates))))


def swinging(t, period, middle, size, seed):
    """Times in a recording for a loop: to and fro around a posture that is worth keeping."""
    return middle+size*restless(t, period, seed, (1, 2, 3), 1.6)


def gaze(t, eye, *keys, time=.5):
    """Eyes at `eye` rest on one thing after another: (time of arrival, place[, time of the turn])."""
    eye = np.asarray(eye, float)
    d = [np.asarray(k[1], float)-eye for k in keys]
    h = [float(heading(x)) for x in d]
    lift = [math.atan2(x[2], math.hypot(x[0], x[1])) for x in d]
    a, b = np.full(len(t), h[0]), np.full(len(t), lift[0])
    at, low = h[0], lift[0]
    for k, x, y in zip(keys[1:], h[1:], lift[1:]):
        w = ease(k[0]-(k[2] if len(k) > 2 else time), k[0], t)
        to = float(near(x, at))
        a, b, at, low = a+w*(to-at), b+w*(y-low), to, y
    return eye+3.*(way(a)*np.cos(b)[:, None]+Z*np.sin(b)[:, None])


def dup(a):
    """The same performance once more, to be laid over with something else."""
    out = a.cut(0, len(a))
    out.marks = {}
    return out


def feet_of(t, before=None, after=None):
    """The footprints of the act before this one and of the one that follows, so that no foot slides there."""
    out = {-1: [], 1: []}
    for a, i, f in ((before, 0, 0), (after, 0, len(t)-1)):
        if a is not None:
            for s, marks in a.pins(i, f).items():
                out[s] += marks
    return out


def turning_to(a, w, angle, hips=.10):
    """The body follows the eyes from the hips up, each part a little later than the head."""
    late = lambda k: soft(np.broadcast_to(np.asarray(w, float), (len(a),)), k)
    a.turn('pelvis', yaw(hips*angle*late(7)))
    a.turn('spine', yaw((.45-hips)*angle*late(5)))
    return a.turn('chest+', yaw((1-hips-.35)*angle*late(3)))


HIPS_AHEAD = .060


def standing(who, t, at, face, clip, times, start=3., wide=1., sway=.7, still=.45):
    """On the spot: the weight of a long wait, under the performance of a recording."""
    n = len(t)
    a = who.waiting(np.arange(n+45)/RATE, at, face, start, wide=wide).looped(n)
    a.over(who.clip(clip, times).stand(at, face, sway), 1-still, legs=.55, pelvis=.55)
    return over_feet(a, at, face)


def over_feet(a, at, face, ahead=HIPS_AHEAD):
    """The weight stays over the feet: hips a little before the ankles, whoever was recorded."""
    f = way(face)[:2]
    q = a.settle(flat, still=True)
    feet = .5*(q.at('foot_l')+q.at('foot_r'))[:, :2]
    a.root[:, :2] -= f*(np.mean((q.at('pelvis')[:, :2]-feet)@f)-ahead)
    return a


def turns(me, t, at, first, last, begin, speed=1., wide=1., before=None, after=None):
    """Real steps round on the spot. The waiting before and after it is marked for the feet."""
    k, e = round(begin*RATE), min(len(t)-1, round((begin+(1.8+abs(last-first)*.9)/speed)*RATE))
    a = before or me.waiting(t, at, first, 3.2, frame=max(0, k-8), wide=wide)
    b = after or me.waiting(t, at, last, 5., frame=e, wide=wide)
    if before is not None and not before.marks:
        before.marks = me.stances(at, first, max(0, k-8), wide)
    if after is not None and not after.marks:
        after.marks = me.stances(at, last, e, wide)
    return me.turning(t, at, first, last, begin, speed, before=a, after=b)


def walks(me, t, route, start, stop, gait, first, last, before=None, after=None, keys=None, lead=.55, trail=.55, wide=1., **k):
    """Along a Route, setting off facing `first` and ending facing `last`. He turns into his way during the
    first `lead` metres and out of it during the last `trail`, so that a step carries every turn."""
    n = len(t)
    dist = travel(t, route.length, *(keys or ((start, 0), (start+.6, 1), (stop-.6, 1), (stop, 0))))
    h = route.at(dist)[1]
    h = h+(pi if gait in ('drag', 'pull') else 0.)
    a0, a1 = float(near(first, h[0])-h[0]), float(near(last, h[-1])-h[-1])
    turn = a0*(1-ease(-.10, lead, dist))+a1*ease(route.length-trail, route.length+.10, dist)
    i, j = max(0, round(start*RATE)-3), min(n-1, round(stop*RATE)+6)
    a = before or me.waiting(t, route.at(0.)[0], first, 3.2, wide=wide)
    b = after or me.waiting(t, route.at(route.length)[0], last, 3.6, wide=wide)
    if not a.marks or before is None:
        a.marks = me.stances(route.at(0.)[0], first, i, wide)
    if not b.marks or after is None:
        b.marks = me.stances(route.at(route.length)[0], last, j, wide)
    out = me.go(t, route, start, stop, gait, before=a, after=b, keys=keys or ((start, 0), (start+.6, 1), (stop-.6, 1), (stop, 0)), turn=turn, **k)
    for s in (-1, 1):
        out.hold[s][t < start] = True
        out.hold[s][t > stop+.2] = True
    return out


def upright(a, t, w, pelvis=.75, clip='18_08'):
    """Keep the steps of a performance and straighten the body above them, as much as `w` says."""
    b = a.actor.quiet(t, 3.2, clip).place(a.root[:, :2].copy(), a.face.copy())
    return a.over(b, w, legs=0, pelvis=pelvis*np.asarray(w, float))


def on_handle(t, s, degrees, w=1., curl=.86, along=ground.GRIP, up=0., **k):
    """A fist round the upright iron on the east leaf. The left hand is the upper one."""
    d, n = ground.leaf('east', degrees)
    d, n = np.broadcast_to(d, (len(t), 3)), np.broadcast_to(n, (len(t), 3))
    at = on_leaf('east', np.broadcast_to(np.asarray(degrees, float), (len(t),)), along, ground.BAR+(.043 if s > 0 else -.043)+up, .050)
    # Seen from her the leaf runs from left to right against `d`. Her knuckles point at it, a little inwards.
    right = -d
    finger = -n*.90+right*(.38*s)
    return dict(side=s, weight=w, at=at, finger=finger, palm=right*(.92*s)+n*.30, touch='grip', curl=curl, **k)


# ---------------------------------------------------------------- Elin

LOOKING = deg(100.)                     # how she stands before the doors
TO_YOU = deg(18.)                       # and when she has turned to the player


@cache
def elin_look():
    """Along the red doors, round to the player with a few steps, and back to the doors again."""
    her = Actor('elin')
    n, t = loop(16)
    at, up = AT['look'], eyes(AT['look'], ELIN)
    there = lambda face, seed, name, m, size: standing(her, t, at, face, name, swinging(t, 16, m, size, seed), 3.+seed % 3)
    doors, you = there(LOOKING, 4, '137_28', 27.6, 1.1), there(TO_YOU, 7, '79_70', 2.2, 1.0)
    a = turns(her, t, at, LOOKING, TO_YOU, 5.6, 1.05, before=dup(doors), after=you)
    b = turns(her, t, at, TO_YOU, LOOKING, 11.6, 1.05, before=dup(you), after=doors)
    a.over(b, ease(9.4, 9.8, t))
    a.breathe(t, .014, .25)
    turning_to(a, gate(6.0, 6.8, 11.3, 12.0, t), deg(-26))
    turning_to(a, gate(1.6, 2.4, 4.2, 5.2, t)+gate(13.6, 14.4, 15.0, 15.8, t), deg(20))
    one, two, three = np.array([-5.4, -8.2, 1.7]), np.array([.4, -8.0, 1.7]), np.array([6.2, -7.6, 1.9])
    see = gaze(t, up, (0, three), (2.2, one, .9), (4.2, two, 1.0), (6.5, ARRIVE, .6), (8.4, ARRIVE+[.6, .9, -.9], .5), (9.3, ARRIVE, .4), (12.3, two, .7), (14.0, one+[1, 0, 0], .7), (15.95, three, 1.1))
    return a.settle(yard, wrap=True, look=dict(at=see, weight=.88, tilt=.05*np.sin(2*pi*t/8)))


@cache
def elin_round():
    """Off along the doors, a look into the passage between the sheds, and up to the east leaf."""
    her = Actor('elin')
    t = clock(15)
    route = Route(AT['look'], (-7.9, -12.35), (-5.0, -10.4), (1.0, -10.2), (4.6, -10.30), (6.20, -9.55), AT['leaf'])
    a = walks(her, t, route, .35, 13.5, 'brisk', LOOKING, deg(205), before=her.waiting(t, AT['look'], LOOKING, 3.2), after=at_leaf(t))
    look = gaze_along(t, a, (0, (6.2, -7.6, 1.9)), (1.6, (-5.4, -8.2, 1.7)), (4.4, (-2.5, -4.0, .9)), (6.2, (.4, -8.0, 1.8)), (8.4, (6.2, -7.6, 1.9)), (11.6, (6.4, -7.65, 1.3)))
    w = ease(13.5, 14.35, t)
    hands = [on_handle(t, -1, 0., w, reach=None), on_handle(t, 1, 0., ease(13.95, 14.75, t), reach=None)]
    for g, late in zip(hands, (0, .45)):
        g['curl'] = .25+.61*ease(14.1+late, 14.4+late, t)
    return a.settle(yard, pins=feet_of(t, elin_look(), elin_try()), hands=hands, look=dict(at=look, weight=.72)).after(elin_look(), .5, 0).into(elin_try(), .9)


def gaze_along(t, a, *keys, time=.7):
    """Like gaze, for somebody who walks: her eyes move with the hips."""
    out = np.tile(np.asarray(keys[0][1], float), (len(t), 1))
    for k in keys[1:]:
        out = mix(out, np.asarray(k[1], float), ease(k[0]-time, k[0], t)[:, None])
    # Something near and beside her must not draw the eyes through her own head.
    d = out-np.c_[a.root[:, :2], np.full(len(t), 2.)]
    return np.c_[a.root[:, :2], np.full(len(t), 2.)]+d


LEAF_FACE = deg(205.)


def at_leaf(t, seed=5, period=None):
    """How she stands before the east leaf, one foot a little ahead."""
    her = Actor('elin')
    T_ = period or 9.
    a = standing(her, t, AT['leaf'], LEAF_FACE, '137_28', swinging(t, T_, 28.0, .8, seed), 3.4, 1.12, still=.75)
    return a


def leaning(her, t, at, face, w, clip='81_09', when=5.0, legs=.35):
    """The pose of somebody who hauls at something heavy, as much as `w` says."""
    pull = her.clip(clip, np.broadcast_to(np.asarray(when, float), (len(t),)))
    pull.place(np.tile(np.asarray(at, float)[:2], (len(t), 1)), face)
    return pull


@cache
def elin_try():
    """Both hands on the handle. She throws her weight back twice, and looks at what holds the leaf."""
    her = Actor('elin')
    n, t = loop(9)
    a = at_leaf(t)
    tug = gate(.5, .85, 1.15, 1.75, t)+.9*gate(1.75, 2.05, 2.3, 3.0, t)+gate(6.0, 6.35, 6.75, 7.5, t)
    f = way(LEAF_FACE)[:2]
    haul = her.clip('81_09', curve(t, (0, 4.6), (.5, 4.7), (1.2, 5.6), (3.0, 4.9), (5.8, 4.7), (6.6, 5.7), (7.6, 4.9), (9, 4.6))).place(np.tile(AT['leaf'], (n, 1)), LEAF_FACE)
    a.over(haul, .15*tug, legs=0, pelvis=.1*tug, right=0, left=0, head=0)
    tug = soft(tug, 1.5, True)
    a.root[:, :2] -= f*(.01+.085*tug)[:, None]
    a.bow(-.17*tug-.02, hips=.8)
    down = gate(3.2, 3.9, 5.2, 5.9, t)
    a.bow(.16*down, hips=.4)
    a.breathe(t, .018, 1/3.)
    a.turn('chest+', yaw(.05*restless(t, 9, 3, (1, 2))))
    see = gaze(t, eyes(AT['leaf'], ELIN), (0, (6.38, -7.65, 1.52)), (3.8, (6.35, -7.75, .55), .6), (5.7, (6.38, -7.65, 1.50), .5), (7.9, (6.0, -7.7, 1.2), .5), (8.95, (6.38, -7.65, 1.52), .5))
    hands = [on_handle(t, s, 0., reach=None) for s in (-1, 1)]
    return a.settle(yard, still=True, wrap=True, drop=.055*tug+.005, hands=hands, look=dict(at=see, weight=.85, live=.5, smooth=3))


@cache
def elin_turn():
    """The same feet. The right hand stays where it is, and her face has come round to the player."""
    her = Actor('elin')
    n, t = loop(12)
    a = standing(her, t, AT['leaf'], LEAF_FACE, '79_70', swinging(t, 12, 2.0, 1.1, 8), 4.4, 1.12)
    a.breathe(t, .016, .25)
    back_ = gate(6.8, 7.6, 9.4, 10.3, t)
    a.turn('pelvis', yaw(.12+0*t))
    turning_to(a, 1-.75*back_, deg(50), .14)
    a.root[:, :2] += way(LEAF_FACE+pi/2)[:2]*(.03+.02*restless(t, 12, 4, (1, 2)))[:, None]
    up = eyes(AT['leaf'], ELIN)
    see = gaze(t, up, (0, DOORS), (3.2, (6.02, -7.65, 1.5), .5), (4.6, DOORS, .5), (7.4, (6.38, -7.72, .75), .6), (9.0, (6.38, -7.65, 1.5), .5), (10.6, DOORS, .6))
    hold = on_handle(t, -1, 0., reach=None)
    return a.settle(yard, still=True, wrap=True, hands=[hold], look=dict(at=see, weight=.90, smooth=3, tilt=.04*np.sin(2*pi*t/6)))


ASIDE = deg(228.)


@cache
def elin_heave():
    """Foot against the leaf, and all her weight. It gives, and she goes back with it and lets it swing by."""
    her = Actor('elin')
    t = clock(4)
    n = len(t)
    a0, a1 = AT['leaf'], AT['aside']
    lean = gate(.25, .8, 1.15, 1.55, t)
    f = way(LEAF_FACE)[:2]
    before = at_leaf(t)
    pull = her.clip('81_09', curve(t, (0, 4.7), (.5, 5.0), (1.2, 6.0), (4, 6.3))).place(np.tile(a0, (n, 1)), LEAF_FACE)
    before.over(pull, .45*lean, legs=0, pelvis=.35*lean, right=0, left=0, head=0)
    before.root[:, :2] -= f*(.10*lean)[:, None]
    before.bow(-.30*lean+.05, hips=.6)
    route = Route(a0, (6.56, -8.55), (6.66, -8.96), (6.90, -9.24), a1)
    face = lambda: her.waiting(t, a1, ASIDE, 3.6)
    a = walks(her, t, route, 1.05, 3.30, 'drag', LEAF_FACE, ASIDE, before=before, after=face(), keys=((1.05, 0), (1.70, 1.05), (2.35, 1.05), (3.30, 0)))
    upright(a, t, .85*gate(1.15, 1.6, 2.7, 3.2, t))
    a.bow(-.10*gate(1.1, 1.5, 1.9, 2.4, t), hips=.6)
    # Her hand goes along: first on the handle, then on the edge, until the leaf has passed her.
    w = swung(t)
    far = ground.GRIP+(ground.LONG-.03-ground.GRIP)*ease(1.95, 2.35, t)
    right = on_handle(t, -1, w, 1-ease(1.90, 2.12, t), reach=None)
    left = on_handle(t, 1, w, 1-ease(1.55, 2.05, t), reach=None)
    d, out = ground.leaf('east', w)
    edge = dict(side=-1, weight=gate(1.95, 2.25, 2.48, 2.85, t), at=on_leaf('east', w, far, .98, .012), finger=-out*.55+Z*.62+d*.3, palm=-out, touch='palm', curl=.25, reach=None)
    foot = dict(side=-1, weight=gate(.12, .52, 1.10, 1.42, t), at=np.array([6.62, -7.735, .575]), sole=np.broadcast_to(yaw(deg(188))@nod(np.array(-.45)), (3, 3)), part='ball')
    see = gaze(t, eyes((6.85, -8.8), ELIN), (0, (6.38, -7.65, 1.5)), (.6, (6.4, -7.7, .7), .4), (1.45, (6.3, -7.8, 1.5), .4), (2.4, (6.3, -7.3, 1.6), .6), (3.4, eyes(AT['out'], NILS), .5))
    return a.settle(yard, pins=feet_of(t, elin_try(), elin_aside()), hands=[right, left, edge], feet=[foot], drop=.05*lean, look=dict(at=see, weight=.85)).after(elin_try(), .5, 0).into(elin_aside(), .7)


@cache
def elin_aside():
    """She has let go and stands beside the open leaf. A man, his lake, and the one she came with."""
    her = Actor('elin')
    n, t = loop(14)
    at = AT['aside']
    a = standing(her, t, at, ASIDE, '137_28', swinging(t, 14, 27.9, 1.3, 12), 3.8, 1.05)
    a.breathe(t, .020, 4/14)
    up = eyes(at, ELIN)
    you, shed = gate(8.6, 9.6, 12.2, 13.2, t), gate(3.8, 4.8, 7.2, 8.2, t)
    turning_to(a, you, deg(30))
    turning_to(a, shed, deg(-22))
    a.turn('chest+', yaw(.04*restless(t, 14, 6, (1, 2, 3))))
    see = gaze(t, up, (0, eyes(AT['out'], NILS)), (4.6, (6.5, -1.5, .9), .8), (6.2, (6.6, 8., .6), .6), (8.0, eyes(AT['out'], NILS), .6), (9.6, DOORS, .55), (12.6, eyes(AT['out'], NILS), .6))
    return a.settle(yard, still=True, wrap=True, look=dict(at=see, weight=.88, tilt=.05*np.sin(2*pi*t/14)))


GUIDE = deg(122.)
THROUGH = np.array([6.0, -8.6, .75])


@cache
def elin_clear():
    """Out of the way of the trailer, round to the other side of the doors."""
    her = Actor('elin')
    t = clock(5)
    route = Route(AT['aside'], (6.25, -10.55), (4.95, -11.15), (3.95, -11.00), AT['guide'])
    a = walks(her, t, route, .15, 4.0, 'brisk', ASIDE, GUIDE, before=her.waiting(t, AT['aside'], ASIDE, 3.8), after=her.waiting(t, AT['guide'], GUIDE, 3.8), lead=.8, trail=.9)
    look = gaze_along(t, a, (0, eyes(AT['out'], NILS)), (.9, (4.5, -11.2, 1.3)), (2.4, (6.4, -7.6, 1.2)), (4.4, THROUGH), time=.6)
    return a.settle(yard, pins=feet_of(t, elin_aside(), elin_guide()), look=dict(at=look, weight=.75)).after(elin_aside(), .5, 0).into(elin_guide(), .8)


@cache
def elin_guide():
    """She watches the wheels. Once a hand sweeps to the side: that way."""
    her = Actor('elin')
    n, t = loop(12)
    at = AT['guide']
    a = standing(her, t, at, GUIDE, '137_28', swinging(t, 12, 20.6, .9, 15), 4.6, 1.05)
    a.breathe(t, .018, .25)
    a.bow(.05+.04*gate(1.0, 2.0, 3.6, 4.4, t), hips=.3)
    up = gate(3.9, 5.1, 8.0, 9.3, t)
    wave = her.clip('143_25', curve(t, (3.6, .4), (5.2, 1.35), (7.6, 2.0), (9.4, .4))).stand(at, GUIDE)
    a.over(wave, .12*up, legs=0, pelvis=0, right=0, left=.35*up)
    # The arm waves lower and slower than it was recorded: she signals to somebody five metres off, not
    # across a lake. From the elbow, two times out and back.
    beat = -np.cos(2*pi*(t-4.9)/1.45)*gate(4.7, 5.5, 7.3, 8.1, t)
    low = by_chest(her, .33+.070*beat, -.34+0*t, .08+.012*(1-beat*beat))
    hand = dict(side=1, weight=.94*gate(3.9, 5.0, 8.0, 9.2, t), frame='chest', at=low, touch='wrist', finger=np.stack([.28+.30*beat, -.42+0*t, .84+0*t], -1), palm=np.stack([.86+0*t, -.20+0*t, -.35-.12*beat], -1), curl=.14, elbow=[1, .25, -.75], reach=None)
    turning_to(a, gate(4.6, 5.3, 7.6, 8.4, t), deg(-24))
    see = gaze(t, eyes(at, ELIN), (0, THROUGH), (2.0, (5.35, -8.2, .8), .5), (3.6, (6.5, -8.0, .8), .5), (5.1, eyes((6.4, -11.2)), .5), (7.9, THROUGH, .5), (10.0, (5.3, -8.6, .8), .5), (11.7, THROUGH, .5))
    return a.settle(yard, still=True, wrap=True, hands=[hand], look=dict(at=see, weight=.88))


def by_chest(A, x, y, z):
    """A place in metres from somebody's own chest joint, as settle wants it: x out to the hand's own side."""
    mine, hers, k = A.own['chest']
    p = [np.asarray(v, float) for v in (x, y, z)]
    n = max(q.size for q in p)
    return hers+np.stack([np.broadcast_to(q, (n,)) for q in p], -1)/k


PHONING = deg(62.)


@cache
def elin_join():
    """Past the trailer and over to the verge. On the way her hand goes down for the phone."""
    her = Actor('elin')
    t = clock(5)
    route = Route(AT['guide'], (4.02, -11.15), (3.95, -12.6), (4.10, -13.9), AT['phone'])
    a = walks(her, t, route, .15, 4.15, 'brisk', GUIDE, PHONING, before=her.waiting(t, AT['guide'], GUIDE, 3.8), after=her.waiting(t, AT['phone'], PHONING, 3.8), lead=.9, trail=.7)
    look = gaze_along(t, a, (0, THROUGH), (.9, (4.0, -13., 1.4)), (2.4, (6.0, -13.0, 1.2)), (3.5, VERGE), (4.7, (5.0, -14.9, 1.6)), time=.6)
    w = ease(3.55, 4.6, t)
    hands = [dict(g, weight=w if g['side'] < 0 else ease(4.0, 4.8, t)) for g in phone(t, 5.)]
    return a.settle(yard, pins=feet_of(t, elin_guide(), elin_phone()), hands=hands, look=dict(at=look, weight=.78)).after(elin_guide(), .5, 0).into(elin_phone(), .6)


def phone(t, period):
    """The phone lies on the flat fingers of her right hand, as in Tools/Evening. The left one steadies it
    and turns the page with its thumb."""
    p = 2*pi*np.asarray(t, float)/period
    up = 1.075+.004*np.sin(2*p)
    right = dict(side=-1, weight=1., frame='heading', at=np.stack([.030+0*p, -.330+.003*np.sin(p+1), up], -1), finger=np.stack([-.50+0*p, -.78+0*p, .36+.02*np.sin(p)], -1),
                 palm=np.stack([-.16+0*p, .52+0*p, .84+0*p], -1), touch='palm', curl=.03, reach=None, elbow=[.45, .25, -.9])
    left = dict(side=1, weight=1., frame='heading', at=np.stack([.045+0*p, -.335+.003*np.sin(p+1), up-.018], -1), finger=np.stack([-.62+0*p, -.62+0*p, .30+0*p], -1),
                palm=np.stack([-.35+0*p, .42+0*p, .84+0*p], -1), touch='palm', curl=.30, reach=None, elbow=[.55, .25, -.8])
    return [right, left]


@cache
def elin_phone():
    """She reads something on her phone that she has read before, and looks up to see if they have got it."""
    her = Actor('elin')
    n, t = loop(12)
    at = AT['phone']
    a = standing(her, t, at, PHONING, '137_28', swinging(t, 12, 20.7, .8, 18), 5.2, 1.0)
    a.breathe(t, .018, .25)
    a.bow(.05-.05*gate(6.0, 6.8, 9.4, 10.2, t), hips=.3)
    up = eyes(at, ELIN)
    screen = up+way(PHONING)*.36-Z*.36
    see = gaze(t, up, (0, screen), (3.0, screen-Z*.04, .3), (6.6, VERGE, .55), (8.2, eyes(AT['tell'], NILS), .5), (9.2, VERGE, .5), (10.4, screen, .6))
    return a.settle(yard, still=True, wrap=True, hands=phone(t, 12.), look=dict(at=see, weight=.90, live=.5, down=-.12*(1-gate(5.9, 6.6, 9.7, 10.4, t)), tilt=.04*np.sin(2*pi*t/6), smooth=3))


FAR, HOOK = deg(176.), deg(84.)


@cache
def elin_far():
    """Inside the shed, seen from the road. She coils a rope and looks out at the water."""
    her = Actor('elin')
    n, t = loop(16)
    at, face = AT['rope'], FAR
    a = standing(her, t, at, face, '79_84', swinging(t, 16, 3.4, 1.6, 21), 4.0, 1.05, still=.6)
    a.breathe(t, .018, .25)
    k = 5
    p = 2*pi*t*k/16
    work = 1-gate(9.6, 10.4, 12.6, 13.4, t)
    r = .15+.05*np.sin(p)*work
    left = dict(side=1, weight=1., frame='chest', at=by_chest(her, .11+0*t, -.30+.012*np.sin(p+1), -.10+.012*np.sin(p)), finger=[-.42, -.86, .10], palm=[-.80, .35, .30], touch='grip', curl=.72, reach=None, elbow=[.8, .3, -.8])
    right = dict(side=-1, weight=1., frame='chest', at=by_chest(her, r-.02, -.27-.05*np.cos(p)*work, -.10+.13*np.sin(p-.5)*work-.03), finger=[-.55, -.80, -.05], palm=[-.70, .55, -.2], touch='grip', curl=.66, reach=None, elbow=[1, .3, -.7])
    see = gaze(t, eyes(at, ELIN), (0, (5.9, -2.2, 1.1)), (3.4, (6.4, 9., .8), .8), (6.0, (5.9, -2.2, 1.1), .7), (10.4, (4.6, 12., 1.6), .8), (13.6, (5.9, -2.2, 1.1), .7))
    return a.settle(yard, still=True, wrap=True, hands=[left, right], look=dict(at=see, weight=.85))


# ---------------------------------------------------------------- Nils

STOOP = .10


def on_arm(a, w=1.):
    """Some of his weight goes through the arm that he holds against the leaf."""
    w = np.broadcast_to(np.asarray(w, float), (len(a),))
    a.root[:, :2] += way(OUTSIDE-pi/2)[:2]*(.045*w)[:, None]
    return a.bow(.13*w, hips=.35, to=-pi/2)


def old(t, at, face, clip, times, start=3., wide=1.12, **k):
    """Broad, his weight on both feet, and a back that has carried things."""
    him = Actor('nils')
    return him, standing(him, t, at, face, clip, times, start, wide, **k).bow(STOOP, hips=.15)


def puffing(a, t, period, much=1.):
    """Out of breath. Whole breaths in a loop."""
    rate = round(.42*period)/period
    a.breathe(t, .040*much, rate)
    return a


PUSHING = deg(52.)


@cache
def nils_push():
    """Behind the west leaf with his right shoulder to it. Two shoves, and a pause to get his breath."""
    him = Actor('nils')
    n, t = loop(7)
    at = AT['push']
    shove = gate(.72, 1.0, 1.25, 1.95, t)+gate(3.92, 4.2, 4.5, 5.3, t)
    load = gate(.05, .5, .70, .95, t)+gate(3.2, 3.7, 3.9, 4.15, t)
    a = standing(him, t, at, PUSHING, '91_14', swinging(t, 7, 1.6, .9, 3), 3.2, 1.45, still=.35)
    drive = him.clip('81_09', curve(t, (0, 4.5), (.7, 4.7), (1.2, 5.8), (2.2, 4.8), (3.8, 4.7), (4.4, 5.9), (5.5, 4.7), (7, 4.5))).place(np.tile(at, (n, 1)), PUSHING)
    a.over(drive, .35+.2*shove, legs=0, pelvis=.3, right=0, left=0, head=0)
    side = way(0.)[:2]
    a.root[:, :2] += side*(.05+.075*soft(shove, 1.2, True)-.05*soft(load, 2, True))[:, None]
    a.bow(.20+.13*shove-.05*load, hips=.6, to=-PUSHING)
    puffing(a, t, 7, .8)
    leaf = lambda x, z: np.array([x, -7.552, z])
    right = dict(side=-1, weight=1., at=leaf(5.86, 1.42), finger=[.25, -.30, .92], palm=[.05, -1, 0], touch='palm', curl=.12, reach=None, elbow=[.8, .1, -.8])
    left = dict(side=1, weight=1., at=leaf(6.10, 1.62), finger=[-.1, -.25, .95], palm=[0, -1, 0], touch='palm', curl=.12, reach=None, elbow=[.8, .2, -.6])
    up = eyes(at, NILS)
    see = gaze(t, up, (0, (6.35, -7.6, 1.5)), (1.0, (6.3, -7.5, 1.0), .3), (2.4, (6.4, -7.9, 1.6), .5), (3.8, (6.1, -7.5, .8), .4), (5.6, (6.4, -8.2, 1.7), .6), (6.95, (6.35, -7.6, 1.5), .5))
    return a.settle(yard, still=True, wrap=True, drop=.03+.05*load, hands=[right, left], look=dict(at=see, weight=.8))


OUTSIDE = deg(-6.)
REST, HIGH = .52, 1.10                   # where his hand lies on the leaf: from the hinge, and up


def blue(t, degrees, along, up, w=1., **k):
    """The right hand flat on the blue side of the west leaf, which is the one he meets."""
    d, out = ground.leaf('west', degrees)
    n = len(t)
    d, out = np.broadcast_to(d, (n, 3)), np.broadcast_to(out, (n, 3))
    # He stands on its blue side: the palm looks out through the leaf to the red one.
    return dict(side=-1, weight=w, at=on_leaf('west', np.broadcast_to(np.asarray(degrees, float), (n,)), along, up, -.054), finger=Z*.62+d*.70, palm=out, touch='palm', curl=.10, **k)


@cache
def nils_out():
    """The leaf goes, and he with it: half a step more than he meant. Then he straightens up."""
    him = Actor('nils')
    t = clock(4)
    n = len(t)
    route = Route(AT['push'], (5.60, -7.55), AT['out'])
    first = nils_push_take(t)
    after = him.waiting(t, AT['out'], OUTSIDE, 3.6, wide=1.12).bow(STOOP, hips=.15)
    on_arm(after)
    a = walks(him, t, route, .12, 2.0, 'heavy', PUSHING, OUTSIDE, before=first, after=after, keys=((.12, 0), (.5, 1.2), (1.2, 1.), (2.0, 0)), lead=.45, trail=.3, wide=1.12)
    a.bow(.22*gate(.1, .5, .9, 2.4, t)-.06*gate(2.2, 2.9, 3.1, 3.8, t), hips=.45)
    puffing(a, t, 4, .9)
    west = swung(t+ground.GIVES, ground.AJAR)
    shoulder = blue(t, west, 1.05, .90, 1-ease(.15, .55, t), reach=None)
    rest = blue(t, west, REST, HIGH, ease(1.9, 2.8, t), reach=None)
    see = gaze(t, eyes((5.6, -7.8), NILS), (0, (6.3, -7.6, 1.5)), (.7, (5.7, -9.2, .8), .4), (2.2, DOORS, .6))
    return a.settle(yard, pins=feet_of(t, nils_push(), nils_talk()), hands=[shoulder, rest], look=dict(at=see, weight=.85)).after(nils_push(), .45, 0).into(nils_talk(), .8)


def nils_push_take(t):
    him = Actor('nils')
    a = him.waiting(t, AT['push'], PUSHING, 3.2, wide=1.45)
    a.bow(.22, hips=.6, to=-PUSHING)
    return a


@cache
def nils_talk():
    """Out of breath and in no hurry. One hand has stayed on the leaf."""
    n, t = loop(14)
    at = AT['out']
    him, a = old(t, at, OUTSIDE, '137_28', swinging(t, 14, 27.7, 1.2, 31), 3.4)
    puffing(a, t, 14, .75)
    on_arm(a)
    her = gate(4.6, 5.6, 8.2, 9.2, t)
    turning_to(a, her, deg(14))
    a.turn('chest+', yaw(.04*restless(t, 14, 9, (1, 2, 3))))
    for x0, x1, src in ((1.0, 3.6, 6.4), (9.6, 12.6, 8.4)):
        a.over(him.clip('137_28', np.clip(src+t-x0, src, src+x1-x0+.4)).stand(at, OUTSIDE), 0, left=.8*gate(x0-.1, x0+.6, x1-.2, x1+.6, t))
    hold = blue(t, ground.WIDE, REST, HIGH+.004*np.sin(2*pi*t/7), reach=None)
    nods = .09*gate(2.0, 2.2, 2.25, 2.6, t)+.08*gate(10.4, 10.6, 10.65, 11.0, t)
    see = gaze(t, eyes(at, NILS), (0, DOORS), (5.3, eyes(AT['aside'], ELIN), .6), (8.8, DOORS, .6), (12.3, (5.6, -9.6, .7), .5), (13.6, DOORS, .5))
    return a.settle(yard, still=True, wrap=True, hands=[hold], look=dict(at=see, weight=.88, down=nods))


WAITING = deg(268.)


def board(t, x, y, s, frame, w=1., **k):
    """A hand on the upper edge of the boards round the bed, at (x, y) in the frame of the trailer."""
    where, r = frame
    turn = yaw(r)
    p = carried(where, [x, y, ground.BOARD+.012]) if where is not None else np.array([x, y, ground.BOARD+.012])
    return dict(side=s, weight=w, at=p, **{**dict(touch='palm', curl=.50, reach=.97, face=0), **{q: (turn@np.asarray(v, float) if q in ('finger', 'palm') else v) for q, v in k.items()}})


def side_board(t, w=1., y=.62):
    # He stands at its left side, seen along the drawbar: his fingers go over the board and into the bed.
    return board(t, -ground.SIDE, y, -1, (FIRST, FIRST[1]), w, finger=[.90, -.30, -.12], palm=[-.10, 0, -1])


@cache
def nils_in():
    """Back in, in front of the drawbar and along its far side to the bed of the trailer."""
    him = Actor('nils')
    t = clock(5)
    route = Route(AT['out'], (6.35, -7.80), (7.12, -7.30), (7.72, -6.62), (7.90, -5.75), AT['wait'])
    before = him.waiting(t, AT['out'], OUTSIDE, 3.4, wide=1.12).bow(STOOP, hips=.15)
    on_arm(before, 1-ease(0, .5, t))
    after = him.waiting(t, AT['wait'], WAITING, 3.6, wide=1.05).bow(STOOP, hips=.15)
    a = walks(him, t, route, .15, 4.25, 'steady', OUTSIDE, WAITING, before=before, after=after, lead=.85, trail=.75)
    look = gaze_along(t, a, (0, DOORS), (.9, (7.0, -7.4, .9)), (2.4, (7.6, -5.2, 1.0)), (4.6, (6.4, -6.0, 1.4)), time=.6)
    hands = [blue(t, ground.WIDE, REST, HIGH, 1-ease(0, .45, t), reach=None), side_board(t, ease(3.9, 4.7, t))]
    return a.settle(yard, pins=feet_of(t, nils_talk(), nils_wait()), hands=hands, look=dict(at=look, weight=.75)).after(nils_talk(), .4, 0).into(nils_wait(), .7)


@cache
def nils_wait():
    """A hand on the trailer. He follows with his eyes whoever walks about in his shed."""
    n, t = loop(14)
    at = AT['wait']
    him, a = old(t, at, WAITING, '137_28', swinging(t, 14, 20.6, 1.0, 37), 4.2, 1.05)
    puffing(a, t, 14, .45)
    a.turn('chest+', yaw(.05*restless(t, 14, 13, (1, 2, 3))))
    turning_to(a, gate(-.8, .2, 3.8, 4.8, t)+gate(11.2, 12.2, 14.2, 15.2, t), deg(26))
    turning_to(a, gate(6.4, 7.4, 9.4, 10.4, t), deg(-24))
    see = gaze(t, eyes(at, NILS), (0, (5.4, -7.6, 1.9)), (4.8, (6.8, -4.9, 1.1), .7), (7.3, (5.2, -1.5, 1.7), .7), (10.4, (6.6, -5.4, 1.2), .7), (12.2, (5.4, -7.6, 1.9), .7))
    return a.settle(yard, still=True, wrap=True, hands=[side_board(t)], look=dict(at=see, weight=.85))


BEHIND = np.array([.25, -1.75])
HOLDING = carried(FIRST, [*BEHIND, 0])[:2]
SOUTH = float(FIRST[1])+pi-2*pi           # he faces along the trailer, towards its drawbar


def rear(t, s, frame=(None, 0.), w=1.):
    """One of his hands on the rear board, in the frame of the trailer or in the world."""
    return board(t, BEHIND[0]+.235*(-s), ground.REAR, s, frame, w, finger=[.10*s, .93, .22], palm=[0, .32, -.95], touch='palm')


@cache
def nils_round():
    """Between the wheel and the wall, and along the edge of the floor to the rear of the trailer."""
    him = Actor('nils')
    t = clock(4)
    route = Route(AT['wait'], (7.92, -4.2), (7.80, -3.30), (7.15, -2.78), HOLDING)
    before = him.waiting(t, AT['wait'], WAITING, 4.2, wide=1.05).bow(STOOP, hips=.15)
    after = him.waiting(t, HOLDING, SOUTH, 3.6, wide=1.1).bow(STOOP, hips=.15)
    a = walks(him, t, route, .10, 3.45, 'slow', WAITING, SOUTH, before=before, after=after, lead=.7, trail=1.0)
    look = gaze_along(t, a, (0, (6.6, -5.4, 1.2)), (.8, (7.6, -2.8, .7)), (2.2, (6.3, -2.9, .9)), (3.6, (6.6, -7.0, 1.6)), time=.5)
    hands = [side_board(t, 1-ease(0, .4, t))]+[rear(t, s, (FIRST, FIRST[1]), ease(2.9+.15*s, 3.7+.15*s, t)) for s in (-1, 1)]
    out = a.settle(yard, pins=feet_of(t, nils_wait(), placed(nils_hold(), FIRST)), hands=hands, look=dict(at=look, weight=.8)).after(nils_wait(), .4, 0)
    return out.into(placed(nils_hold(), FIRST), .8)


def placed(a, where):
    """A carried act in the world."""
    at, turn = where
    r = yaw(turn)
    p = carried(where, a.p.reshape(-1, 3)).reshape(a.p.shape)
    return Frames(a.who, r@a.r, p, a.loop, hair=a.hair@r.T, ground=yard)


@cache
def nils_hold():
    """Leaning on the rear board, both feet still. He looks past the load at whoever has the other end."""
    him = Actor('nils')
    n, t = loop(8)
    a = standing(him, t, BEHIND, pi, '91_14', swinging(t, 8, 1.7, .9, 41), 3.0, 1.2, still=.4)
    haul = him.clip('81_09', swinging(t, 8, 5.0, .30, 43)).place(np.tile(BEHIND, (n, 1)), pi)
    a.over(haul, .35, legs=0, pelvis=.3, right=0, left=0, head=0)
    a.root[:, 1] += .05+.012*restless(t, 8, 17, (1, 2))
    a.bow(.26+.02*restless(t, 8, 19, (1, 2, 3)), hips=.5)
    puffing(a, t, 8, .7)
    see = gaze(t, [*BEHIND, 1.5], (0, (0, 3.0, 1.525)), (3.4, (-.6, 1.6, .7), .6), (5.2, (0, 3.0, 1.525), .5), (7.95, (0, 3.0, 1.525)))
    return a.settle(rolling, still=True, wrap=True, drop=.04, hands=[rear(t, s) for s in (-1, 1)], look=dict(at=see, weight=.85))


HAULS = 'drag'


@cache
def nils_haul():
    """He walks and the trailer rolls. It is a man who drags something backwards, played in reverse: the
    steps, the bent back and the arms are then those of one who pushes."""
    him = Actor('nils')
    cycle = him.gait(HAULS)[4]*him.clip(acting.GAITS[HAULS][0], np.array([8.])).scale
    frames_ = round(2*cycle/PACE*RATE)          # two whole turns of the legs in a loop
    step = frames_*PACE/RATE/2
    n = 3*frames_+1
    t = np.arange(n)/RATE
    whole = 6*step
    start = BEHIND-[0, step*2]
    route = Route(start+[0, whole], start+[0, whole/2], start)
    dist = np.clip(whole-PACE*t, 0, whole)
    a = him.walk(t, route, dist, HAULS, wide=.9)
    a.bow(.06, hips=.4)
    off = np.c_[np.zeros(n), start[1]+PACE*t-BEHIND[1]]
    see = np.c_[off, np.zeros(n)]+[0, 3.0, 1.30]
    hands = []
    for s in (-1, 1):
        g = rear(t, s)
        g['at'] = g['at']+np.c_[off, np.zeros(n)]
        hands.append(g)
    q = a.settle(rolling, hands=hands, look=dict(at=see, weight=.7))
    judge('  haul, walking', q)
    k = np.arange(frames_, 2*frames_)
    p = q.p[k]-np.c_[off[k], np.zeros(len(k))][:, None]
    return Frames('nils', q.r[k], p, True, ground=None)


@cache
def nils_rest():
    """He lets go and walks round to where they can all see what he means."""
    him = Actor('nils')
    t = clock(6)
    route = Route(carried(LAST, [*BEHIND, 0])[:2], (6.45, -10.62), (7.15, -11.15), (7.50, -12.6), AT['tell'])
    before = him.waiting(t, route.at(0.)[0], deg(0), 3.4, wide=1.1).bow(STOOP, hips=.15)
    after = him.waiting(t, AT['tell'], TELLING, 3.6, wide=1.12).bow(STOOP, hips=.15)
    a = walks(him, t, route, .25, 5.2, 'slow', 0., TELLING, before=before, after=after, lead=.8, trail=.8)
    look = gaze_along(t, a, (0, (6.0, -13.0, 1.6)), (1.0, (7.3, -12.0, 1.1)), (3.2, (6.0, -13.4, 1.3)), (5.0, VERGE), time=.7)
    hands = [rear(t, s, (LAST, LAST[1]), 1-ease(.05, .55, t)) for s in (-1, 1)]
    return a.settle(yard, pins=feet_of(t, placed(nils_hold(), LAST), nils_tell()), hands=hands, look=dict(at=look, weight=.78)).after(placed(nils_hold(), LAST), .5, 0).into(nils_tell(), .8)


TELLING = deg(-58.)


@cache
def nils_tell():
    """What was driven to pieces here, and why. His chin points it out, since his hands are tired."""
    n, t = loop(18)
    at = AT['tell']
    him, a = old(t, at, TELLING, '137_28', swinging(t, 18, 27.8, 1.3, 47), 3.0)
    puffing(a, t, 18, .5)
    ruts = gate(2.4, 3.3, 5.6, 6.6, t)
    turning_to(a, ruts, deg(-26))
    turning_to(a, gate(12.6, 13.4, 15.4, 16.4, t), deg(-18))
    a.turn('chest+', yaw(.04*restless(t, 18, 11, (1, 2, 3))))
    for x0, x1, src in ((7.0, 9.4, 6.6), (3.0, 5.4, 8.5)):
        a.over(him.clip('137_28', np.clip(src+t-x0, src, src+x1-x0+.4)).stand(at, TELLING), 0, left=.7*gate(x0-.1, x0+.6, x1-.2, x1+.6, t))
    neck = him.clip('40_10', curve(t, (10.2, 18.8), (11.3, 19.85), (12.6, 19.95), (14.2, 21.75)))
    w = gate(10.4, 11.0, 13.0, 13.9, t)
    a.over(neck.stand(at, TELLING), .10*w, legs=0, pelvis=0, right=.85*w, left=0)
    chin = -.12*gate(3.6, 3.85, 3.95, 4.4, t)-.09*gate(4.5, 4.7, 4.8, 5.2, t)+.10*gate(8.0, 8.2, 8.25, 8.6, t)
    see = gaze(t, eyes(at, NILS), (0, VERGE), (3.2, (-9.8, -12.6, .7), .7), (6.4, VERGE, .6), (10.6, (6.6, -15.0, .8), .6), (13.2, eyes(AT['phone'], ELIN), .7), (16.2, VERGE, .6))
    return a.settle(yard, still=True, wrap=True, look=dict(at=see, weight=.88, down=chin))


@cache
def nils_far():
    """Seen from the road: he reaches up, unhooks something and looks at it."""
    n, t = loop(16)
    at, face = AT['hook'], HOOK
    him, a = old(t, at, face, '137_28', swinging(t, 16, 20.5, .9, 53), 3.6)
    puffing(a, t, 16, .4)
    up = gate(1.0, 2.2, 5.4, 6.6, t)
    reach_ = him.clip('19_08', curve(t, (.8, 7.4), (2.4, 9.2), (5.2, 9.5), (6.8, 7.3))).stand(at, face)
    a.over(reach_, .35*up, legs=0, pelvis=0, right=0, left=0)
    a.bow(-.08*up, hips=.3)
    wall = np.array([8.18, -2.80, 2.10])
    pull = .012*np.sin(2*pi*t*1.3)*gate(2.4, 2.8, 4.4, 4.9, t)
    hands = [dict(side=s, weight=up if s < 0 else gate(1.5, 2.6, 5.2, 6.3, t), at=wall+np.c_[0*t, -.08*s+0*t, -.03*(s > 0)+pull], finger=[.55, .1*s, .83], palm=[.80, 0, -.55], touch='palm', curl=.45, reach=None) for s in (-1, 1)]
    show = gate(6.4, 7.4, 11.6, 12.8, t)
    hands += [dict(side=s, weight=show, frame='chest', at=by_chest(him, .07+0*t, -.36+0*t, -.16+.02*np.sin(2*pi*t*.5+s)), finger=[-.55, -.75, .1], palm=[-.45, .2, .85], touch='palm', curl=.42, elbow=[.8, .3, -.7], reach=None) for s in (-1, 1)]
    see = gaze(t, eyes(at, NILS), (0, (8.6, -2.5, 1.6)), (1.8, (8.6, -2.8, 2.6), .8), (7.1, (8.3, -2.74, 1.0), .8), (12.0, (6.4, -5.2, 1.7), 1.0), (14.8, (8.6, -2.5, 1.6), 1.1))
    return a.settle(yard, still=True, wrap=True, hands=hands, look=dict(at=see, weight=.85))


# ---------------------------------------------------------------- into the shed again

# Side by side through the open doors, she to the west and he to the east.
IN_SHE = Route(AT['phone'], (4.42, -13.2), (4.50, -11.6), (5.02, -9.7), (5.62, -7.9), (5.80, -5.6), AT['rope'])
IN_HE = Route(AT['tell'], (7.46, -13.2), (7.36, -11.4), (7.02, -9.4), (6.84, -7.7), (7.12, -5.3), (7.50, -3.6), AT['hook'])


@cache
def nils_leave():
    """That was all he had to say about it. He goes back along the trailer to shut the lake end."""
    him = Actor('nils')
    t = clock(10.5)
    before = him.waiting(t, AT['tell'], TELLING, 3.4, wide=1.12).bow(STOOP, hips=.15)
    after = him.waiting(t, AT['hook'], HOOK, 3.6, wide=1.12).bow(STOOP, hips=.15)
    a = walks(him, t, IN_HE, .25, 9.75, 'steady', TELLING, HOOK, before=before, after=after, lead=1.0, trail=.8)
    look = gaze_along(t, a, (0, VERGE), (.9, (6.8, -12.0, 1.8)), (2.4, (6.9, -7.6, 1.95)), (6.2, (6.6, 6., 1.5)), (8.6, (8.4, -2.6, 1.6)), time=.8)
    return a.settle(yard, pins=feet_of(t, nils_tell(), nils_far()), look=dict(at=look, weight=.75)).after(nils_tell(), .5, 0).into(nils_far(), .8)


@cache
def elin_leave():
    """The phone goes into the pocket of her sweatshirt, and she goes after him."""
    her = Actor('elin')
    t = clock(10.5)
    a = walks(her, t, IN_SHE, .75, 9.85, 'steady', PHONING, FAR, before=her.waiting(t, AT['phone'], PHONING, 3.8), after=her.waiting(t, AT['rope'], FAR, 3.6, wide=1.05), lead=1.0, trail=.7)
    look = gaze_along(t, a, (0, VERGE), (.95, (4.9, -14.2, 1.2)), (1.7, (5.6, -8.0, 1.8)), (5.4, (6.0, 5., 1.3)), (9.0, (5.9, -1.6, .8)), time=.6)
    # Down from the phone, in from the side of the pocket, and out again on her second step.
    right, left = phone(t, 12.)
    right['weight'], left['weight'] = 1-ease(.25, .80, t), 1-ease(.10, .65, t)
    away = dict(side=-1, weight=gate(.25, .88, 1.35, 2.0, t), frame='pelvis', at=[.055, -.128, .885], finger=[-.80, -.18, -.55], palm=[.12, .97, -.15], touch='palm', curl=.16, reach=None, elbow=[1, .35, -.3])
    down = gate(.25, .6, .8, 1.3, t)
    return a.settle(yard, pins=feet_of(t, elin_phone(), elin_far()), hands=[right, left, away], look=dict(at=look, weight=.80, down=.12*down)).after(elin_phone(), .3, 0).into(elin_far(), .8)


# ---------------------------------------------------------------- the files

ACTS = {'elin.look': (True, elin_look), 'elin.round': (False, elin_round), 'elin.try': (True, elin_try), 'elin.turn': (True, elin_turn),
        'elin.heave': (False, elin_heave), 'elin.aside': (True, elin_aside), 'elin.clear': (False, elin_clear), 'elin.guide': (True, elin_guide),
        'elin.join': (False, elin_join), 'elin.phone': (True, elin_phone), 'elin.far': (True, elin_far), 'elin.leave': (False, elin_leave),
        'nils.push': (True, nils_push), 'nils.out': (False, nils_out), 'nils.talk': (True, nils_talk), 'nils.in': (False, nils_in),
        'nils.wait': (True, nils_wait), 'nils.round': (False, nils_round), 'nils.haul': (True, nils_haul), 'nils.hold': (True, nils_hold),
        'nils.rest': (False, nils_rest), 'nils.tell': (True, nils_tell), 'nils.far': (True, nils_far), 'nils.leave': (False, nils_leave)}


def doors():
    """How far each leaf stands open, a value a frame. Time 0 is the start of elin.heave."""
    t = clock(4)
    data = dict(rate=RATE, east=[round(float(x), 2) for x in swung(t)], west=[round(float(x), 2) for x in swung(t, ground.AJAR)])
    (OUT/'Doors.json').write_text(json.dumps(data))


def main(names, dry):
    wanted = [k for k in ACTS if not names or any(k == n or k.split('.')[0] == n or fnmatch(k, n) for n in names)]
    if not wanted:
        raise SystemExit('no act is called '+' or '.join(names))
    made, poor, broken, start = {}, [], [], time.time()
    for name in wanted:
        round_, act = ACTS[name]
        try:
            a = act()
            if bool(a.loop) != round_:
                raise ValueError('it is listed as '+('a loop' if round_ else 'no loop'))
        except Exception:
            traceback.print_exc()
            broken.append(name)
            continue
        made[name] = a
        if judge(name, a)['notes']:
            poor.append(name)
    if made and not dry:
        save(made, OUT, keep=True if broken else set(ACTS))
        doors()
    print('%d acts, %.0f s of performance in %.0f s' % (len(made), sum(map(len, made.values()))/RATE, time.time()-start))
    if poor:
        print('look at: '+', '.join(poor))
    if broken:
        raise SystemExit('failed: '+', '.join(broken))


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    main([a for a in args if a != '--dry'], '--dry' in args)
