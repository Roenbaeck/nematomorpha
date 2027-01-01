"""What the four do in the last scene in the kiosk: Stage/Closing/Acts.bin and .json, Moves.json, Hands.json.

    /usr/bin/python3 Tools/Closing/acts.py [name ...] [--dry]        # needs numpy and scipy, not Blender

Every movement is a recording, placed and settled with Tools/Cast/acting.py, whose guide is the one to
read. The small tools come from Tools/Boathouses/acts.py, and steps.py beside this file walks people along
with something that rolls. The places and lengths are those of README.md, and places.py knows how the ground
lies and where the trailer and the freezer are. A name, such as maj.take or nils, makes that alone and keeps
the rest.
"""
import importlib.util, json, sys, time, traceback
sys.dont_write_bytecode = True
from fnmatch import fnmatch
from functools import cache
from pathlib import Path
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent/'Cast'), str(here.parent/'Boathouses')]
import acting, places
from acting import *


def neighbour(path, name):
    """Another scene's acts.py under a name of its own."""
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


forest = neighbour(here.parent/'Boathouses/acts.py', 'forest_acts')
from forest_acts import loop, restless, swinging, gaze, dup, feet_of, turning_to, standing, over_feet, turns, walks, upright, gaze_along, by_chest, old, puffing, phone, deg, STOOP
from places import OUT, W, Y, facing, ground, trailer, freezer, smoothly, write as write_moves, ZERO
from steps import follow, quietly

places.everybody()

# ---------------------------------------------------------------- places

ELIN, NILS, ANDERS, MAJ = 1.52, 1.62, 1.62, 1.48        # how high their own eyes are
YOU = 1.525
up = lambda xy, h: np.array([*np.asarray(xy, float)[:2], float(ground(*np.asarray(xy, float)[:2]))+h])
inside = lambda x, y, h=YOU: np.array([*W(x, y), .82+h])
yard = lambda x, y, z: W(x, y, z)                        # z above the yard, as in README.md

NOTICE, FLOWERS = np.array([-1.75, -2.36, 1.40]), np.array([-1.75, -2.40, 1.32])
AT_SIGN, AT_TALK, AT_IN, AT_NICHE, AT_GIVE, AT_KNEE, AT_LAST = up((-.95, -3.75), YOU), up((-7.62, -8.78), YOU), inside(-.75, -2.05), inside(1.66, -2.86), inside(.80, -1.55), inside(.75, -1.15, .95), up(W(1.0, 3.2), YOU)
AT_ROAD = up((-1.90, -8.60), YOU)
PIER = np.array([0., 6., .8])
SIGN, HER, RING = np.array([-2.75, -3.35]), np.array([-8.45, -8.20]), W(-.50, 2.60)
TELL = np.array([-9.28, -8.77])


def moved(thing, p, n=None):
    return thing.on(p)


def on(thing, side, p, finger, palm, w=1., **k):
    """A hand on something that rolls: the place and both directions in the frame of the thing."""
    n = len(thing)
    q = {**dict(touch='palm', curl=.18, reach=.97, face=0), **k}
    if q.get('elbow') is not None:
        q['elbow'] = np.asarray(q['elbow'], float)
    f, h = np.broadcast_to(np.asarray(finger, float), (n, 3)), np.broadcast_to(np.asarray(palm, float), (n, 3))
    return dict(side=side, weight=w, at=thing.on(np.broadcast_to(np.asarray(p, float), (n, 3))), finger=thing.along(f), palm=thing.along(h), **q)


def through(t, *keys, sigma=4.):
    """A place that goes from one to another without stopping: (time, (x, y[, z]))."""
    return np.stack([smoothly(t, *[(k[0], k[1][i]) for k in keys], sigma=sigma) for i in range(len(keys[0][1]))], -1)


def angles(t, *keys, sigma=4.):
    k = np.unwrap([float(x[1]) for x in keys])
    return smoothly(t, *[(a[0], b) for a, b in zip(keys, k)], sigma=sigma)


def regard(t, a, high, *keys, time=.6, far_=2.0):
    """Where somebody looks who moves about: (time of arrival, place[, time of the turn]). A place may move
    too, and a pair of degrees is a direction by the body: to the left, and up. The eyes go from one to the
    next along the way that the head turns, and never through the back of it."""
    n = len(t)
    f = np.unwrap(a.face)
    at = np.c_[a.root[:, :2], np.array(ground(a.root[:, 0], a.root[:, 1]))+high]
    side = up_ = None
    for k in keys:
        if np.ndim(k[1]) == 1 and len(k[1]) == 2:
            h, l = np.full(n, deg(k[1][0])), np.full(n, deg(k[1][1]))
        else:
            d = np.broadcast_to(np.asarray(k[1], float), (n, 3))-at
            h = (heading(d)-f+pi) % (2*pi)-pi
            h = np.clip(h, -far_, far_)
            l = np.arctan2(d[:, 2], np.maximum(np.hypot(d[:, 0], d[:, 1]), .15))
        if side is None:
            side, up_ = h, l
        else:
            w = ease(k[0]-(k[2] if len(k) > 2 else time), k[0], t)
            side, up_ = side+w*(h-side), up_+w*(l-up_)
    side = soft(side, 2.5)
    return at+3.*(way(f+side)*np.cos(up_)[:, None]+Z*np.sin(up_)[:, None])


def talks(a, who, at, face, *spans, clip='137_28', side='left'):
    """A hand speaks along, as it did in the recording: (from, to, second in the clip[, how much])."""
    n = len(a)
    t = np.arange(n)/RATE
    for x0, x1, src, *much in spans:
        w = (much[0] if much else .8)*gate(x0-.1, x0+.6, x1-.2, x1+.6, t)
        a.over(who.clip(clip, np.clip(src+t-x0, src, src+x1-x0+.4)).stand(at, face), 0, **{side: w})
    return a


def on_hip(side, w=1., out=.0):
    """The hand on the bone of the hip, with the fingers forward and the elbow out."""
    return dict(side=side, weight=w, frame='pelvis', at=[.170+out, -.012, .935], touch='palm', finger=[-.38, -.82, -.40], palm=[-.93, .30, -.12], curl=.34, elbow=[1, .40, .05], reach=None)


# ---------------------------------------------------------------- Elin

NEAR_SIGN = deg(121.)


@cache
def elin_sign():
    """Beside the sign. What it says, the pier behind its barrier, and the one she came with."""
    her = Actor('elin')
    n, t = loop(14)
    a = standing(her, t, SIGN, NEAR_SIGN, '137_28', swinging(t, 14, 27.8, 1.2, 4), 3.4, 1.02)
    a.breathe(t, .016, 4/14)
    turning_to(a, gate(4.4, 5.4, 7.6, 8.6, t), deg(20))
    turning_to(a, gate(8.6, 9.6, 12.0, 13.0, t), deg(-24))
    a.turn('chest+', yaw(.035*restless(t, 14, 5, (1, 2, 3))))
    see = gaze(t, up(SIGN, ELIN), (0, FLOWERS), (2.8, NOTICE-[0, 0, .10], .5), (5.3, PIER, .8), (7.2, (1.2, 9., .6), .6), (9.5, AT_SIGN, .8), (12.6, NOTICE, .7), (13.9, FLOWERS, .6))
    return a.settle(ground, still=True, wrap=True, look=dict(at=see, weight=.88, tilt=.05*np.sin(2*pi*t/14)))


@cache
def elin_ahead():
    """A step ahead, along the road and over to the sign."""
    her = Actor('elin')
    t = clock(9)
    route = Route((-1.35, -7.60), (-1.35, -6.2), (-1.70, -4.7), (-2.35, -3.75), SIGN)
    a = walks(her, t, route, .10, 4.55, 'steady', float(route.way[0]), NEAR_SIGN, after=her.waiting(t, SIGN, NEAR_SIGN, 3.4, wide=1.02), trail=.7)
    see = regard(t, a, ELIN, (0, (-1.6, -2.6, 1.5)), (1.5, (-.3, .5, 1.1)), (3.3, NOTICE), (5.0, FLOWERS), (6.6, FLOWERS-[0, 0, .15]), (8.4, FLOWERS), time=.7)
    return a.settle(ground, pins=feet_of(t, None, elin_sign()), look=dict(at=see, weight=.80)).into(elin_sign(), 1.0)


LISTENS = deg(-28.)     # him on her right hand and the player on her left, the trailer before her


@cache
def elin_over():
    """Up to the two men, on the lake side of the table and past the bin."""
    her = Actor('elin')
    t = clock(9)
    route = Route(SIGN, (-3.35, -3.72), (-4.9, -3.75), (-6.0, -5.2), (-7.32, -6.55), (-7.62, -7.42), HER)
    a = walks(her, t, route, .20, 7.75, 'steady', NEAR_SIGN, LISTENS, before=her.waiting(t, SIGN, NEAR_SIGN, 3.4, wide=1.02), after=her.waiting(t, HER, LISTENS, 3.6), lead=1.0, trail=.8)
    see = regard(t, a, ELIN, (0, FLOWERS), (1.0, (-5.2, -4.6, 1.6)), (3.6, (-9.6, -8.6, 2.2)), (6.6, up(TELL, ANDERS)), time=.8)
    return a.settle(ground, pins=feet_of(t, elin_sign(), elin_listen()), look=dict(at=see, weight=.78)).after(elin_sign(), .5, 0).into(elin_listen(), .8)


@cache
def elin_listen():
    """Mostly at him who talks, now and then at the one beside her, once at the trailer."""
    her = Actor('elin')
    n, t = loop(16)
    a = standing(her, t, HER, LISTENS, '79_70', swinging(t, 16, 2.1, 1.0, 7), 3.6, 1.0)
    a.breathe(t, .016, .25)
    him, you = up(TELL, ANDERS), AT_TALK
    turning_to(a, gate(-.8, .2, 3.8, 4.8, t)+gate(6.4, 7.4, 9.0, 10.0, t)+gate(14.6, 15.6, 17., 18., t), deg(-12))
    turning_to(a, gate(4.0, 5.0, 6.0, 7.0, t)+gate(12.0, 12.9, 14.2, 15.2, t), deg(32))
    a.turn('chest+', yaw(.035*restless(t, 16, 6, (1, 2, 3))))
    see = gaze(t, up(HER, ELIN), (0, him), (4.8, you, .5), (6.8, him, .5), (10.0, trailer().on([0, .3, .7])[-1], .7), (12.0, him, .6), (13.0, you, .5), (15.2, him, .6))
    return a.settle(ground, still=True, wrap=True, look=dict(at=see, weight=.90, tilt=.05*np.sin(2*pi*t/8)))


RINGS, ASKS = deg(168.), float(towards(AT_LAST, RING))
LOW = np.array([-5.95, .10, .45])       # the sand before her


@cache
def elin_ring():
    """Facing the lake with the phone flat against one ear and a finger in the other. It rings at the other end."""
    her = Actor('elin')
    n, t = loop(14)
    a = standing(her, t, RING, RINGS, '137_28', swinging(t, 14, 20.6, 1.1, 18), 4.4, 1.0)
    a.breathe(t, .018, 4/14)
    a.bow(.03+.04*gate(3.0, 4.2, 7.6, 8.8, t), hips=.3)
    a.turn('chest+', yaw(.03*restless(t, 14, 8, (1, 2, 3))))
    see = gaze(t, up(RING, ELIN), (0, LOW), (3.2, (-5.6, .0, .45), .9), (6.0, (-5.6, 2.2, .3), 1.0), (8.6, (-6.1, .3, .45), 1.0), (11.4, (-6.3, -.3, .45), .8), (13.8, LOW, .8))
    look = dict(at=see, weight=.85, smooth=4, tilt=.02*np.sin(2*pi*t/7))
    return ringing(a, t, 1., 1., still=True, wrap=True, look=look)


def ringing(a, t, w, v, hands=(), **k):
    """Settle her with the phone at her right ear as much as `w` says, and the fingertips in the left one as much
    as `v` does. Both wrists are low and in front of the jaw, so that the upper arms hang beside her. The glass is
    what lies against the ear, not the palm: the phone reaches from .036 to .184 along her fingers and .048 out
    of the palm, counted from the wrist."""
    p = 2*pi*np.asarray(t, float)/7
    ear = np.array([.083, -.028, 1.480])
    low = dict(frame='head', touch='wrist', elbow=[.12, .10, -1.2], steer=1., reach=None, flex=1.2)
    f, q = unit(np.array([-.04, .86, .50])), unit(np.array([-.985, -.01, -.10]))
    right = dict(side=-1, weight=w, at=ear-.172*f-.048*q, finger=f, palm=q, curl=.14, **low)
    f, q = unit(np.array([-.22, .84, .50])), unit(np.array([-.84, .06, -.54]))
    left = dict(side=1, weight=v, at=ear+[.004, .004, -.004]-.166*f-.026*q+np.stack([0*p, 0*p, .002*np.sin(p)], -1), finger=f, palm=q, curl=.16, **low)
    return a.settle(ground, hands=[*hands, right, left], **k)


def pocket(w, side=-1):
    """Her hand in the pouch of the sweatshirt, as when she put the phone away at the boathouses."""
    return dict(side=side, weight=w, frame='pelvis', at=[.055, -.128, .885], finger=[-.80, -.18, -.55], palm=[.12, .97, -.15], touch='palm', curl=.16, reach=None, elbow=[1, .35, -.3])


@cache
def elin_off():
    """The phone out of her pocket, a look at it, and away from the others to where it is quiet."""
    her = Actor('elin')
    t = clock(9)
    # He who goes to the kiosk passes behind her first. She reads who it is, and only then does she go.
    route = Route(HER, (-8.02, -8.02), (-7.55, -7.30), (-7.50, -6.0), (-7.15, -4.7), RING)
    a = walks(her, t, route, 2.70, 7.80, 'steady', LISTENS, RINGS, before=her.waiting(t, HER, LISTENS, 3.6), after=her.waiting(t, RING, RINGS, 3.6), lead=1.0, trail=.6)
    down = gate(.12, .62, .80, 1.35, t)
    see = regard(t, a, ELIN, (0, up(TELL, ANDERS)), (.8, (-30, -40)), (1.6, (0, -42)), (5.6, (-6.9, -2.2, 1.3)), (8.3, LOW), time=.6)
    right, left = phone(t, 5.)
    right['weight'], left['weight'] = .97*ease(.80, 1.45, t), .97*gate(1.1, 1.8, 4.6, 5.5, t)
    right.update(elbow=[.35, 0., -1.], steer=1.)
    q = ringing(a, t, ease(5.3, 6.7, t), ease(7.3, 8.4, t), [pocket(down), right, left], pins=feet_of(t, elin_listen(), elin_ring()), look=dict(at=see, weight=.82))
    return q.after(elin_listen(), .4, 0).into(elin_ring(), .8)


@cache
def elin_down():
    """Somebody has come up to her. She turns round, and the phone comes down."""
    her = Actor('elin')
    t = clock(3)
    before = her.waiting(t, RING, RINGS, 4.4)
    after = her.waiting(t, RING, ASKS, 3.6)
    a = turns(her, t, RING, RINGS, ASKS, .15, 1.15, before=before, after=after)
    see = regard(t, a, ELIN, (0, LOW), (1.7, AT_LAST, 1.1))
    hands = [{**g, 'weight': .97} for g in phone(t, 3.)]
    hands[0].update(elbow=[.35, 0., -1.], steer=1.)
    q = ringing(a, t, 1-ease(.38, 1.35, t), 1-ease(.05, .85, t), hands, pins=feet_of(t, elin_ring(), elin_ask()), look=dict(at=see, weight=.85))
    return q.after(elin_ring(), .4, 0).into(elin_ask(), .6)


@cache
def elin_ask():
    """She holds it before her in both hands. It has not said anything."""
    her = Actor('elin')
    n, t = loop(12)
    a = standing(her, t, RING, ASKS, '137_28', swinging(t, 12, 20.7, .8, 18), 3.6, 1.0)
    a.breathe(t, .020, .25)
    a.bow(.03+.05*gate(4.0, 5.0, 7.4, 8.4, t), hips=.3)
    eye = up(RING, ELIN)
    screen = eye+way(ASKS)*.36-Z*.38
    see = gaze(t, eye, (0, AT_LAST), (4.8, screen, .6), (7.8, AT_LAST+[.4, .5, -.7], .5), (8.9, AT_LAST, .5))
    return a.settle(ground, still=True, wrap=True, hands=phone(t, 12.), look=dict(at=see, weight=.90, live=.5, smooth=3, tilt=.05*np.sin(2*pi*t/12), down=-.10*gate(4.2, 4.9, 7.0, 7.7, t)))


# ---------------------------------------------------------------- the trailer

HANDLE, GRIPS, BAR = 2.55, .21, .62     # the cross handle of its drawbar: how far out, how far apart the fists are, how high
TAIL, BOARD = -1.252, .728+.055+.004     # its rear board, and the upper edge of that
STEERS, TAKES = (0., 2.90), (-.30, -1.69)
ASIDE = (.50, 1.90)                     # beside the drawbar


def bar(tr, side, w=1.):
    """A fist round the rubber on the cross handle, from behind it."""
    return on(tr, side, (side*GRIPS, HANDLE, BAR), (0, -.86, -.30), (0, -.30, -.95), w, touch='grip', curl=.80)


def tail(tr, side, w=1.):
    """A hand on the rear board. The heel of it on the edge, and the fingers over it into the bed."""
    return on(tr, side, (TAKES[0]-side*.24, TAIL+.02, BOARD), (-.05*side, .93, -.22), (0, -.20, -.97), w, curl=.42)


BREATHES = deg(176.)


@cache
def nils_breath():
    """Halfway. He leans on the winch of the drawbar and gets his breath."""
    n, t = loop(12)
    tr = trailer().held(0, n)
    at = tr.on([*ASIDE, 0])[0, :2]
    him, a = old(t, at, BREATHES, '137_28', swinging(t, 12, 20.6, 1.0, 61), 3.6, 1.12)
    puffing(a, t, 12, 1.)
    a.bow(.12+.02*restless(t, 12, 3, (1, 2)), hips=.4)
    mate, hut = gate(1.8, 2.8, 5.4, 6.4, t), gate(6.4, 7.4, 9.8, 10.8, t)
    turning_to(a, mate, deg(34))
    turning_to(a, hut, deg(22))
    see = gaze(t, up(at, NILS-.15), (0, (-7.6, -10.2, 1.4)), (2.8, anders_spot(0), .7), (7.4, (*W(2.2, -1.9), 2.0), .7), (11.0, (-7.6, -10.2, 1.4), .9))
    return a.settle(ground, still=True, wrap=True, hands=[on(tr, -1, (.075, 1.62, .762), (-.72, -.55, -.32), (0, 0, -1), curl=.62)], look=dict(at=see, weight=.85))


def anders_spot(k):
    """Where his eyes are at the tail in picture k."""
    return trailer().on([TAKES[0], TAKES[1]-.1, 0])[k]+[0, 0, ANDERS]


NILS_RESTS = None


def beside():
    """Where Nils rests, and which way he faces there: over the drawbar at the others."""
    return trailer().on([*ASIDE, 0])[-1, :2], deg(158.)


@cache
def nils_roll():
    """Round the handle, and in with it. He steers with his whole weight, a step at a time."""
    him = Actor('nils')
    t = clock(10)
    tr = trailer()
    xy = tr.on(np.c_[through(t, (.10, ASIDE), (1.05, (.54, 2.60)), (1.60, (.24, 2.90)), (2.05, STEERS), (7.50, STEERS), (8.15, (.48, 2.88)), (8.70, (.66, 2.30)), (9.45, ASIDE), sigma=3), 0*t])[:, :2]
    push = tr.heading()-pi
    last = float(near(beside()[1], push[-1]))
    # He has the bar before him all the way, so he turns the short way.
    face = push+(float(near(BREATHES, push[0]))-push[0])*(1-ease(.4, 1.9, t))+(last-push[-1])*ease(7.7, 9.3, t)
    a = follow(him, t, xy, face, 'heavy', step=.36, swing=.52, wide=1.12, first=-1, stay=.8, hips=.9, over=ground)
    a.bow(STOOP, hips=.15)
    work = gate(1.8, 2.5, 7.0, 7.9, t)
    haul = him.clip('81_09', 5.0+.25*restless(t, 10, 43)).place(a.root[:, :2].copy(), a.face.copy())
    a.over(haul, .15*work, legs=0, pelvis=.10*work, right=0, left=0, head=0)
    a.root[:, :2] += way(face)[:, :2]*(.05*work)[:, None]
    puffing(a, t, 10, .8)
    see = regard(t, a, NILS, (0, (-7.6, -10.2, 1.4)), (1.5, tr.on([-.2, -2.6, 1.3]), .8), (3.2, (*W(2.2, -1.9), 1.8)), (5.0, tr.on([-.2, -2.6, 1.3])), (8.5, up(TELL, ANDERS), .8))
    winch = on(tr, -1, (.075, 1.62, .762), (-.72, -.55, -.32), (0, 0, -1), 1-ease(.05, .45, t), curl=.62)
    hold = [bar(tr, -1, gate(1.55, 2.10, 7.40, 7.80, t)), bar(tr, 1, gate(1.70, 2.20, 7.35, 7.75, t))]
    lift = ease(9.25, 9.80, t)
    q = a.settle(ground, hands=[winch, *hold, *on_knee(lift, reach=None)], feet=[on_bar(tr, lift)], drop=.09*work, look=dict(at=see, weight=.80), pins=feet_of(t, nils_breath(), nils_rest()))
    return q.after(nils_breath(), .45, 0).into(nils_rest(), .75)


def on_bar(tr, w=np.ones(1)):
    """His right boot on the drawbar, across it."""
    return dict(side=-1, weight=w, at=tr.on([.015, ASIDE[1]-.02, .488])+Z*(.32*np.asarray(w)*(1-np.asarray(w)))[..., None], sole=yaw(beside()[1]-.10)@nod(np.full(len(tr), .02)), part='ball')


def on_knee(w, **k):
    """A forearm along the thigh that is up, and the hand hanging over the knee."""
    return [dict(side=-1, weight=w, frame='calf_r', at=[-.02, -.075, .075], touch='palm', finger=[.10, -.72, -.62], palm=[-.05, .30, -.92], curl=.42, **k)]


@cache
def nils_rest():
    """A foot on the drawbar and a hand on that knee. He listens to whoever has the word."""
    n, t = loop(14)
    tr = trailer().held(-1, n)
    at, face = beside()
    him, a = old(t, at, face, '137_28', swinging(t, 14, 27.7, 1.1, 31), 3.4, 1.12)
    puffing(a, t, 14, .6)
    a.bow(.16+.015*restless(t, 14, 4, (1, 2)), hips=.45)
    a.root[:, :2] += way(face+pi/2)[:2]*(.055+.012*restless(t, 14, 6, (1, 2)))[:, None]-way(face)[:2]*.02
    turning_to(a, gate(-1., 0., 4., 5., t)+gate(9.6, 10.4, 11.6, 12.4, t)+gate(13., 14., 18., 19., t), deg(14))
    see = gaze(t, up(at, NILS-.1), (0, up(TELL, ANDERS)), (4.8, AT_TALK, .6), (7.4, up(HER, ELIN), .6), (10.2, up(TELL, ANDERS), .6), (11.9, tr.on([0, .5, .5])[0], .6), (13.8, up(TELL, ANDERS), .7))
    return a.settle(ground, still=True, wrap=True, hands=on_knee(1., reach=None), feet=[on_bar(tr)], look=dict(at=see, weight=.88))


# ---------------------------------------------------------------- Anders outdoors

def anders_stands(t, at, face, clip, times, start=3., wide=1.08, **k):
    him = Actor('anders')
    return him, standing(him, t, at, face, clip, times, start, wide, **k)


@cache
def anders_breath():
    """At the tail with his hands on his hips. They are not as young as they were."""
    n, t = loop(12)
    tr = trailer().held(0, n)
    at, face = tr.on([*TAKES, 0])[0, :2], float(tr.heading()[0])+deg(10)
    him, a = anders_stands(t, at, face, '137_28', swinging(t, 12, 27.9, 1.1, 71), 4.0)
    puffing(a, t, 12, .9)
    a.bow(-.05, hips=.3)
    a.turn('chest+', yaw(.05*restless(t, 12, 5, (1, 2, 3))))
    you = gate(6.0, 7.0, 9.4, 10.4, t)
    turning_to(a, you, deg(22))
    man = up(tr.on([*ASIDE, 0])[0], NILS)
    see = gaze(t, up(at, ANDERS), (0, man), (3.6, tr.on([0, 0, .5])[0], .7), (5.4, man, .6), (7.2, AT_ROAD, .7), (10.4, man, .7))
    return a.settle(ground, still=True, wrap=True, hands=[on_hip(1), on_hip(-1)], look=dict(at=see, weight=.86))


LETS_GO = 7.30
TELLS = deg(103.)


@cache
def anders_roll():
    """Backwards in front of it with both hands on the board. Bit more. That'll do. Then out of its way."""
    him = Actor('anders')
    t = clock(10)
    tr = trailer()
    xy = tr.on([*TAKES, 0])[:, :2]
    face = tr.heading()+deg(10)*(1-ease(.6, 1.4, t))
    a = follow(him, t, xy, face, 'drag', step=.30, swing=.50, wide=1.08, over=ground)
    work = gate(.8, 1.5, 6.8, 7.4, t)
    a.bow(.05*work, hips=.95)
    round_ = Route(xy[-1], W(3.18, -1.95), W(3.22, -1.50), W(3.62, -1.14), TELL)
    h = float(face[-1])
    off = walks(him, t, round_, LETS_GO+.05, 9.55, 'steady', h, float(near(TELLS, h)), before=him.waiting(t, xy[-1], h, 3.2, wide=1.08), after=him.waiting(t, TELL, TELLS, 3.4, wide=1.08), lead=.5, trail=.6)
    a.over(off, ease(LETS_GO-.35, LETS_GO, t))
    puffing(a, t, 10, .6)
    back_ = gate(2.3, 3.0, 4.0, 4.6, t)+gate(5.0, 5.5, 6.4, 7.0, t)
    turning_to(a, back_, deg(20), .12)
    nose = tr.on([0, 2.9, 1.4])
    see = regard(t, a, ANDERS, (0, nose), (2.9, (96, -14)), (4.7, nose), (5.6, (100, -18)), (7.0, nose), (8.4, AT_TALK, .8))
    hold = [tail(tr, s, gate(.45+.12*s, 1.10+.12*s, LETS_GO-.25, LETS_GO+.15, t)) for s in (-1, 1)]
    hips = [on_hip(s, 1-ease(.0, .55, t)) for s in (-1, 1)]
    q = a.settle(ground, hands=hips+hold, look=dict(at=see, weight=.85), hips=.95, pins=feet_of(t, anders_breath(), anders_tell()))
    return q.after(anders_breath(), .45, 0).into(anders_tell(), .7)


@cache
def anders_tell():
    """He has heard something, and he passes it on. One hand helps."""
    n, t = loop(14)
    him, a = anders_stands(t, TELL, TELLS, '137_28', swinging(t, 14, 27.6, 1.2, 73), 3.4)
    a.breathe(t, .022, .25)
    a.turn('chest+', yaw(.05*restless(t, 14, 9, (1, 2, 3))))
    talks(a, him, TELL, TELLS, (.9, 4.3, 6.4, .9), (6.6, 9.4, 8.5, .75), (10.4, 12.8, 6.8, .85))
    turning_to(a, gate(4.4, 5.3, 6.6, 7.5, t), deg(18))
    see = gaze(t, up(TELL, ANDERS), (0, AT_TALK), (5.2, up(HER, ELIN), .5), (7.0, AT_TALK, .5), (9.6, AT_TALK+[-.2, .8, -.7], .5), (10.6, AT_TALK, .5))
    nods = .08*gate(2.2, 2.4, 2.45, 2.8, t)+.07*gate(11.4, 11.6, 11.65, 12.0, t)
    return a.settle(ground, still=True, wrap=True, look=dict(at=see, weight=.90, down=nods))


SHOWN = np.array([-8.10, -8.76, 2.25])


@cache
def anders_look():
    """He leans in to read something small without his glasses, and looks up."""
    n, t = loop(10)
    him, a = anders_stands(t, TELL, TELLS, '137_28', swinging(t, 10, 27.6, .9, 79), 3.4)
    a.breathe(t, .020, .3)
    lean = gate(.5, 1.7, 5.5, 6.8, t)+.35*gate(5.5, 6.8, 8.4, 9.7, t)
    a.bow(.30*lean, hips=.9)
    a.root[:, :2] += way(TELLS)[:2]*(.075*lean)[:, None]
    a.turn('chest+', yaw(deg(-5)*lean+.02*restless(t, 10, 5, (1, 2))))
    see = gaze(t, up(TELL, ANDERS), (0, AT_TALK), (1.3, SHOWN, .5), (6.1, AT_TALK, .5))
    read = .035*np.sin(2*pi*(t-1.5)/1.1)*gate(1.5, 2.0, 5.0, 5.4, t)
    thigh = dict(side=1, weight=gate(.7, 1.6, 5.6, 6.9, t), frame='thigh_l', at=[.128, -.050, -.105], touch='palm', finger=[-.10, -.42, -.90], palm=[-.86, .42, -.10], curl=.25, elbow=[1, .7, 0], reach=None)
    return a.settle(ground, still=True, wrap=True, hands=[thigh], look=dict(at=see, weight=.92, aside=read, down=-.05*lean))


# ---------------------------------------------------------------- the freezer

LID, SIDE_ = .985, .31
FIRST_N, FIRST_A = np.array([3.13, -2.16]), np.array([3.50, -1.30])
LOOKS_N, LOOKS_A = facing(-1., .20), facing(-1., -.22)


@cache
def nils_ready():
    """Outside the door, ready when they are."""
    n, t = loop(12)
    at = W(*FIRST_N)
    him, a = old(t, at, LOOKS_N, '137_28', swinging(t, 12, 20.7, 1.0, 83), 4.2, 1.10)
    puffing(a, t, 12, .5)
    turning_to(a, gate(6.8, 7.7, 9.2, 10.1, t), deg(-34))
    see = gaze(t, up(at, NILS), (0, yard(1.6, -1.3, 1.0)), (3.4, AT_IN, .6), (6.0, yard(1.7, -.9, .9), .6), (7.8, up(W(*FIRST_A), ANDERS), .6), (10.2, yard(1.6, -1.3, 1.0), .7))
    return a.settle(ground, still=True, wrap=True, hands=[on_hip(-1, .97)], look=dict(at=see, weight=.88))


@cache
def anders_ready():
    """Behind him, a hand on his hip for a while."""
    n, t = loop(12)
    at = W(*FIRST_A)
    him, a = anders_stands(t, at, LOOKS_A, '137_28', swinging(t, 12, 28.0, 1.1, 89), 3.0)
    puffing(a, t, 12, .5)
    turning_to(a, gate(4.4, 5.3, 6.8, 7.7, t), deg(30))
    hands = [on_hip(-1, gate(7.2, 8.2, 10.4, 11.4, t))]
    see = gaze(t, up(at, ANDERS), (0, yard(1.7, -1.0, .9)), (3.0, AT_IN, .6), (5.4, up(W(*FIRST_N), NILS), .6), (7.4, yard(1.7, -1.0, .9), .7))
    return a.settle(ground, still=True, wrap=True, hands=hands, look=dict(at=see, weight=.86))


def corner(fz, side, w=1., up_=.92, along=None, near_=0.):
    """One of Nils's hands on the end of the freezer that goes first: flat on its long side, close to the corner."""
    # Seen from the end he faces +y, so his right hand is on its +x side.
    s = -side
    return on(fz, side, (s*(SIDE_+.004), -.625+.075, up_), (-.10*s, .90, .32), (-s, -.02, -.05), w, curl=.10, reach=.985, elbow=[.55, .55, -.8])


@cache
def nils_wheel():
    """To me. Backwards with it, over the threshold and down the boards."""
    him = Actor('nils')
    t = clock(26)
    fz = freezer()
    start = 3.45
    local = through(t, (4.0, (-.16, -1.05)), (6.0, (-.12, -1.05)), (9.0, (-.04, -1.05)), (12.0, (0., -1.05)), (19.4, (0., -1.05)), (20.9, (-.30, -1.02)), (22.2, (-.62, -.84)), (23.6, (-.74, -.62)), (24.8, ENDS_N), sigma=6)
    xy = fz.on(np.c_[local, 0*t])[:, :2]
    k = round(3.9*RATE)
    xy[:k] = xy[k]
    push = fz.heading()
    face = push+smoothly(t, (19.8, 0.), (21.2, -.50), (22.6, -1.25), (24.4, -1.70), (25.4, float(near(NILS_ENDS, push[-1]-1.5))-float(push[-1])), sigma=6)
    a = follow(him, t, xy, face, 'drag', step=.21, swing=.50, wide=1.10, lift=.75, over=ground)
    a.bow(STOOP, hips=.15)
    way_in = Route(W(*FIRST_N), W(2.75, -2.00), W(2.10, -1.91), xy[0])
    come = walks(him, t, way_in, .75, start, 'slow', LOOKS_N, float(near(face[0], LOOKS_N)), before=him.waiting(t, W(*FIRST_N), LOOKS_N, 4.2, wide=1.10).bow(STOOP, hips=.15), after=him.waiting(t, xy[0], float(face[0]), 3.6, wide=1.10).bow(STOOP, hips=.15), lead=.5, trail=.7)
    come.over(a, ease(3.5, 3.9, t))
    a = come
    pull = gate(3.9, 4.6, 5.6, 6.8, t)+.5*gate(6.8, 8., 12., 13., t)+gate(13.4, 14.4, 16.6, 17.4, t)
    haul = him.clip('81_09', 5.2+.3*restless(t, 26, 43, (3, 5, 7))).place(a.root[:, :2].copy(), a.face.copy())
    a.over(haul, .35*pull, legs=0, pelvis=.2*pull, right=0, left=0, head=0)
    f = way(a.face)[:, :2]
    a.root[:, :2] -= f*(.045*pull)[:, None]
    a.bow(-.10*pull+.10*gate(17.4, 18.4, 21., 22., t), hips=.5)
    puffing(a, t, 26, .8)
    behind = gate(12.6, 13.4, 14.6, 15.4, t)+gate(18.8, 19.4, 20.6, 21.2, t)
    turning_to(a, behind, deg(-18), .1)
    see = regard(t, a, NILS, (0, yard(1.6, -1.2, 1.1)), (3.6, fz.on([0, 0, .9]), .9), (10.2, fz.on([0, .9, 1.45])), (12.4, fz.on([0, 0, .9])), (13.4, (-85, -25)), (15.2, fz.on([0, 0, .9])),
                 (16.8, (-28, -52)), (18.8, fz.on([0, .9, 1.45])), (19.8, (-85, -22)), (21.2, fz.on([0, 0, .9])), (24.6, trailer().on([0, 0, .8])[-1], .9))
    hold = [corner(fz, 1, gate(3.35, 3.95, 21.2, 21.8, t)), corner(fz, -1, gate(5.6, 6.4, 19.9, 20.5, t)), stays(fz, 1, ease(21.4, 22.1, t)), stays(fz, -1, gate(22.0, 22.7, 23.9, 24.5, t))]
    # There is no room for a hand between the freezer and the wall at first, so the right one begins on the lid.
    lid = on(fz, -1, (.20, -.55, TOP), (-.05, .97, .05), (0, 0, -1), gate(3.45, 4.0, 5.5, 6.2, t), curl=.12)
    return a.settle(ground, hands=[lid, *hold], look=dict(at=see, weight=.82), pins=feet_of(t, nils_ready(), nils_outside())).after(nils_ready(), .5, 0).into(nils_outside(), .8)


TOP = 1.024


def stays(fz, side, w=1.):
    """His hands on the lid from beside it, once it is out."""
    return on(fz, side, (-.215, -.52+.16*(1+side), TOP), (.96, .10*side, -.04), (0, 0, -1), w, curl=.12, face=0)


NILS_ENDS, ANDERS_ENDS = facing(.45, .85), facing(1., -.10)
ENDS_N = (-.76, -.56)                    # where he stands then, in the frame of the freezer: beside it, clear of the trailer


@cache
def anders_wheel():
    """You're clear this side. Out from the wall with the long side, round behind it, and then he pushes."""
    him = Actor('anders')
    t = clock(26)
    fz = freezer()
    local = through(t, (4.0, (-.76, -.10)), (6.2, (-.77, .05)), (7.6, (-.80, .30)), (9.2, (-.74, .74)), (10.8, (-.42, 1.02)), (12.4, (0., 1.15)), (25., (0., 1.15)), sigma=6)
    xy = fz.on(np.c_[local, 0*t])[:, :2]
    k = round(3.9*RATE)
    xy[:k] = xy[k]
    turn = fz.heading()
    # He faces the long side first, and in the end the way the freezer goes.
    face = turn-pi/2-smoothly(t, (4., 0), (7.4, .10), (9.2, .62), (10.8, 1.22), (12.6, pi/2), sigma=6)
    a = follow(him, t, xy, face, 'drag', step=.23, swing=.50, wide=1.05, lift=.75, over=ground)
    way_in = Route(W(*FIRST_A), W(2.90, -1.60), W(2.12, -1.80), W(1.45, -1.70), W(1.08, -1.25), xy[0])
    come = walks(him, t, way_in, .05, 3.35, 'steady', LOOKS_A, float(near(face[0], LOOKS_A)), before=him.waiting(t, W(*FIRST_A), LOOKS_A, 3.0, wide=1.08), after=him.waiting(t, xy[0], float(face[0]), 3.6, wide=1.05), lead=.5, trail=.7)
    come.over(a, ease(3.5, 3.9, t))
    a = come
    push = gate(12.6, 13.8, 22.6, 24.4, t)
    f = way(a.face)[:, :2]
    a.root[:, :2] += f*(.05*push-.04*gate(3.9, 4.6, 6.0, 7.0, t))[:, None]
    a.bow(.10*push-.06*gate(3.9, 4.6, 6., 7., t), hips=.95)
    puffing(a, t, 26, .7)
    see = regard(t, a, ANDERS, (0, yard(2.1, -1.8, 1.0)), (2.6, fz.on([0, -.2, .95]), .9), (5.0, fz.on([.2, -1.0, 1.55])), (6.6, fz.on([-.1, .2, .9])), (8.2, fz.on([-.35, .6, .5])), (11.4, fz.on([0, 0, .9]), .8),
                 (13.4, fz.on([0, -1.05, 1.60])), (16.2, fz.on([.35, -.3, .5])), (20.4, fz.on([0, -1.05, 1.60])), (25.0, trailer().on([0, 0, .8])[-1], .9))
    # Hand over hand along the edge of the lid, and round the corner to the end.
    fore = way(face-(turn-pi))
    hop = (0, 0, .08)
    left = passing(t, (0, (-.285, .16, TOP)), (5.7, (-.285, .37, TOP)), (7.3, (-.265, .585, TOP)), (9.1, (-.03, .600, TOP)), (11.8, (.19, .600, TOP)), time=.7, arc=hop)
    right = passing(t, (0, (-.285, -.36, TOP)), (6.2, (-.285, -.12, TOP)), (7.0, (-.285, .11, TOP)), (8.1, (-.285, .32, TOP)), (9.9, (-.280, .50, TOP)), (12.5, (-.19, .600, TOP)), time=.6, arc=hop)
    hold = [on(fz, 1, left, fore*.97, (0, 0, -1), gate(3.40, 3.95, 23.8, 24.4, t), curl=.10), on(fz, -1, right, fore*.97, (0, 0, -1), gate(3.30, 3.85, 23.7, 24.3, t), curl=.10)]
    return a.settle(ground, hands=hold, look=dict(at=see, weight=.82), hips=.95, pins=feet_of(t, anders_ready(), anders_outside())).after(anders_ready(), .5, 0).into(anders_outside(), .8)


@cache
def nils_outside():
    """It is out. A hand stays on it, and he looks at how it is going to get up there."""
    n, t = loop(12)
    fz = freezer().held(-1, n)
    at = fz.on([*ENDS_N, 0])[0, :2]
    him, a = old(t, at, NILS_ENDS, '137_28', swinging(t, 12, 27.8, 1.1, 91), 3.6, 1.10)
    puffing(a, t, 12, 1.)
    turning_to(a, gate(5.6, 6.6, 8.8, 9.8, t), deg(30))
    see = gaze(t, up(at, NILS), (0, trailer().on([0, 0, .8])[-1]), (3.4, fz.on([0, -.4, 1.])[0], .6), (6.4, up(fz.on([0, 1.15, 0])[0], ANDERS), .6), (9.2, trailer().on([0, 0, .8])[-1], .8))
    return a.settle(ground, still=True, wrap=True, hands=[on_hip(-1), stays(fz, 1)], look=dict(at=see, weight=.86))


@cache
def anders_outside():
    """Behind it in the doorway, a little out of breath."""
    n, t = loop(12)
    fz = freezer().held(-1, n)
    at = fz.on([0, 1.15, 0])[0, :2]
    him, a = anders_stands(t, at, ANDERS_ENDS, '137_28', swinging(t, 12, 20.6, 1.0, 97), 4.2, 1.05)
    puffing(a, t, 12, 1.)
    see = gaze(t, up(at, ANDERS), (0, trailer().on([0, 0, .8])[-1]), (3.8, up(fz.on([*ENDS_N, 0])[0], NILS), .6), (7.0, fz.on([0, 0, 1.])[0], .6), (9.4, trailer().on([0, 0, .8])[-1], .7))
    hold = on(fz, -1, (-.17, .600, TOP), (-.06, -.97, .0), (0, 0, -1), curl=.10)
    return a.settle(ground, still=True, wrap=True, hands=[on_hip(1)], look=dict(at=see, weight=.86))


LOAD = .55                              # how high the freezer stands on the trailer, without the trolley
STRAPS = .31+.02


@cache
def nils_strap():
    """The ratchet, over and back. He tries the strap with a pull."""
    n, t = loop(14)
    tr = trailer().held(-1, n)
    at, face = tr.on([-1.16, .02, 0])[0, :2], float(tr.heading()[0])-pi/2
    him, a = old(t, at, face, '137_28', swinging(t, 14, 20.6, .9, 101), 3.8, 1.15)
    puffing(a, t, 14, .7)
    a.bow(.10, hips=.5)
    p = 2*pi*t/14
    on_ = 1-gate(8.6, 9.4, 11.4, 12.4, t)
    pump = (.5-.5*np.cos(p*14))*on_
    lever = np.stack([-.74-.05*np.sin(pi*pump), .03+0*t, .92+.20*pump], -1)
    right = on(tr, 1, lever, (.55, -.80, .15), (.75, .25, -.60), touch='grip', curl=.78)
    left = on(tr, -1, (-.72, -.13, .84), (.70, .62, .30), (.62, .0, -.78), touch='palm', curl=.45)
    a.turn('chest+', yaw(.05*np.sin(p*14+.6)*on_))
    see = gaze(t, up(at, NILS), (0, tr.on([-.72, 0, .95])[0]), (8.8, tr.on([-.2, 0, 1.45])[0], .6), (10.2, up(tr.on([1.2, 0, 0])[0], ANDERS), .5), (11.8, tr.on([-.72, 0, .95])[0], .6))
    return a.settle(ground, still=True, wrap=True, hands=[right, left], look=dict(at=see, weight=.85))


@cache
def anders_strap():
    """He holds the other end down, for as long as it takes."""
    n, t = loop(14)
    tr = trailer().held(-1, n)
    at, face = tr.on([1.18, .04, 0])[0, :2], float(tr.heading()[0])+pi/2
    him, a = anders_stands(t, at, face, '137_28', swinging(t, 14, 27.7, .9, 103), 3.2, 1.1)
    puffing(a, t, 14, .6)
    a.bow(.06, hips=.95)
    tug = .012*np.sin(2*pi*t)*gate(0, .8, 8.2, 9., t)
    hands = [on(tr, 1, np.stack([.50+0*t, .02+0*t, 1.06+tug], -1), (-.75, .05, .60), (-.62, 0, -.78), touch='grip', curl=.80),
             on(tr, -1, np.stack([.60+0*t, .02+0*t, .86+tug], -1), (-.80, -.05, .50), (-.52, 0, -.85), touch='grip', curl=.80)]
    see = gaze(t, up(at, ANDERS), (0, tr.on([.3, 0, 1.2])[0]), (3.6, up(tr.on([-1.16, 0, 0])[0], NILS-.2), .6), (7.0, tr.on([.4, 0, 1.0])[0], .6), (10.4, up(tr.on([-1.16, 0, 0])[0], NILS-.2), .5), (12.4, tr.on([.3, 0, 1.2])[0], .6))
    return a.settle(ground, still=True, wrap=True, hips=.95, hands=hands, look=dict(at=see, weight=.85))


# ---------------------------------------------------------------- Maj

PACKS, WAITS, SILLS = np.array([-.55, -.62]), np.array([-.20, -.95]), np.array([-1.08, -1.70])
STANDS_BACK = np.array([-.94, -1.62])   # a step from the counter, half turned to the room
BIN = np.array([-1.08, -.83])           # where she stands at the bin, so that one sees her face from GIVE
BOX = np.array([-.62, -.24, 1.0155])    # the middle of the cardboard box's bottom on the ledge below the hatch, .375 by .262 by .248
SLOT = .108                             # from there to the room for a sheet on its edge, on the side of the hatch. goods.py packs the box
AT_BOX, TO_ROOM, TO_YOU, AT_BIN, TO_WINDOW = facing(.62, .78), facing(1., -.22), facing(1.00, -.45), facing(.70, .71), facing(-1., .12)
HALF = facing(-.52, .85)               # at the window afterwards, half turned back to the room
FREE = np.array([1.70, -.80, .22])      # the floor where the freezer stood
WIDE_, TALL_ = .297, .210               # the drawing, as she holds it
REACH_AT, ON_SILL = yard(.42, -1.30, 1.32), yard(-1.91, -1.60, 1.05+.072)
OVER_BIN = yard(-.90, -.47, .20+.93)
eyes_at = lambda xy, h=MAJ: np.array([*W(*xy), .82+h])


def maj_stands(t, xy, face, clip, times, start=3.4, wide=1.0, **k):
    her = Actor('maj')
    return her, standing(her, t, W(*xy), face, clip, times, start, wide, **k)


def before_her(xy, face, aside, ahead, high):
    """A place in front of her: metres to her left, ahead, and above the floor."""
    return np.array([*W(*xy), .82+high])+way(face)*ahead+way(face+pi/2)*aside


# The drawing and the cone are carried by a hand, so their places come from the finished frames.

def sheet_goals(centre, face, tilt, w=(1., 1.), turn=0.):
    """Both hands at the short sides of a sheet that is turned to her face: fingers behind it, thumbs in front."""
    n = len(centre)
    out = -way(face)*np.cos(tilt)+Z*np.sin(tilt)
    side = way(face+pi/2)
    up_ = np.cross(side, out)*-1.
    up_ = up_*np.sign(up_[2])
    goals = []
    for s, w_ in ((-1, w[0]), (1, w[1])):
        inward = -side*s
        goals.append(dict(side=s, weight=w_, at=centre+side*s*(WIDE_/2-.022)-out*.006-up_*.02, finger=unit(inward*.88+up_*.42-out*.10), palm=out, touch='grip', curl=.34, reach=None, elbow=[.35, .10, -1.]))
    return goals


HELD = lambda xy, face: before_her(xy, face, -.10, .37, 1.13)
SHEET = lambda xy, face: before_her(xy, face, .02, .36, 1.14)


@cache
def maj_pack():
    """At the counter below the hatch. One thing after another into a cardboard box, with her back half to them."""
    n, t = loop(16)
    her, a = maj_stands(t, PACKS, AT_BOX, '137_28', swinging(t, 16, 20.6, 1.1, 111), 3.4)
    a.breathe(t, .018, .25)
    you = gate(4.6, 5.5, 7.2, 8.2, t)+gate(11.8, 12.7, 14.0, 15.0, t)
    turning_to(a, you, deg(-58), .12)
    a.bow(.07*(1-you), hips=.4)
    # From the counter beside the box into the box, twice, and what is in it moved about in between.
    top, deep = 1.02, 1.02+.17
    beside_ = lambda x, y=-.20, z=.05: yard(x, y, top+z)
    into = lambda x, z=0.: yard(BOX[0]+x, BOX[1]-.02, deep+z)
    arc = (0, 0, .13)
    right = passing(t, (0, into(.09)), (1.3, beside_(-.18)), (2.0, beside_(-.18)), (3.1, into(.06)), (3.9, into(.10, .01)), (4.9, into(.17, .09)), (8.0, into(.17, .09)), (9.0, beside_(-.14, -.21)), (9.7, beside_(-.14, -.21)), (10.8, into(.04)), (11.6, into(.08, .02)), (12.2, into(.17, .09)), (14.6, into(.17, .09)), (15.5, into(.09)), time=.8, arc=arc)
    left = passing(t, (0, into(-.10)), (2.2, into(-.12, .02)), (3.4, into(-.08, -.01)), (5.0, into(-.17, .10)), (8.2, into(-.17, .10)), (9.4, into(-.12)), (11.0, into(-.06)), (12.0, into(-.17, .10)), (14.8, into(-.17, .10)), (15.7, into(-.10)), time=.7, arc=(0, 0, .05))
    grab = .30+.35*(gate(1.5, 1.9, 2.8, 3.1, t)+gate(9.2, 9.6, 10.5, 10.8, t))+.12*you
    f, side = way(AT_BOX), way(AT_BOX+pi/2)
    hands = [dict(side=-1, weight=1., at=right, finger=unit(f*.72-Z*.62+side*.25), palm=unit(side*.62-Z*.62-f*.35), touch='palm', curl=grab, reach=.96, face=0, elbow=[.5, .6, -.8]),
             dict(side=1, weight=1., at=left, finger=unit(f*.70-Z*.62-side*.28), palm=unit(-side*.66-Z*.58-f*.35), touch='palm', curl=.34, reach=.96, face=0, elbow=[.5, .6, -.8])]
    see = regard(t, a, MAJ, (0, into(0)), (1.1, beside_(-.18), .5), (2.8, into(0), .5), (5.2, AT_IN, .7), (7.9, into(.05), .8), (8.8, beside_(-.14, -.21), .5), (10.4, into(0), .5), (12.5, AT_IN, .7), (15.0, into(0), .8))
    return a.settle(ground, still=True, wrap=True, hands=hands, look=dict(at=see, weight=.88))


def folded(t, w=1., period=14.):
    """One hand in the other, before the bib of her apron."""
    p = 2*pi*np.asarray(t, float)/period
    lift = .006*np.sin(3*p)
    a = dict(side=-1, weight=w, frame='pelvis', at=np.stack([-.005+0*p, -.292+0*p, 1.035+lift], -1), finger=[-.90, -.30, -.10], palm=[-.20, .90, .30], touch='palm', curl=.42, reach=None, elbow=[1., .35, -.7])
    b = dict(side=1, weight=w, frame='pelvis', at=np.stack([-.005+0*p, -.325+0*p, 1.030+lift], -1), finger=[-.88, -.08, .12], palm=[.05, .95, -.05], touch='palm', curl=.48, reach=None, elbow=[1., .35, -.7])
    return [a, b]


@cache
def maj_watch():
    """Turned to the room. It has stood there for thirty years, and now it goes."""
    n, t = loop(14)
    her, a = maj_stands(t, PACKS, TO_ROOM, '137_28', swinging(t, 14, 27.8, 1.1, 113), 3.4)
    a.breathe(t, .020, 4/14)
    turning_to(a, gate(6.2, 7.2, 9.6, 10.6, t), deg(-20))
    a.bow(.02*restless(t, 14, 3, (1, 2)), hips=.3)
    see = gaze(t, eyes_at(PACKS), (0, yard(1.3, -1.3, .9)), (3.2, yard(1.7, -.8, .4), .8), (6.8, yard(1.5, -2.1, 1.0), .8), (10.2, yard(1.9, -1.9, 1.1), .7), (13.4, yard(1.3, -1.3, .9), .8))
    return a.settle(ground, still=True, wrap=True, hands=folded(t), look=dict(at=see, weight=.86, tilt=.05*np.sin(2*pi*t/14)))


def shuffles(t, xy, face, gait='slow', base=None, **k):
    """A few steps with a turn in a small room, low ones: with her knees up she would come through the apron."""
    her = Actor('maj')
    return follow(her, t, xy, face, gait, base=base, **{**dict(step=.30, swing=.45, wide=1.0, stay=.7, hips=.6, lift=.3), **k})


@cache
def maj_come():
    """A step or two nearer, to see what they have found."""
    t = clock(3)
    xy = W(*np.moveaxis(through(t, (.25, PACKS), (1.75, WAITS), sigma=5), -1, 0))
    face = angles(t, (.25, TO_ROOM), (1.7, TO_YOU), sigma=5)
    a = shuffles(t, xy, face, first=-1)
    see = regard(t, a, MAJ, (0, yard(1.7, -.8, .4)), (1.4, AT_KNEE), time=.7)
    return a.settle(ground, hands=folded(t, 1-ease(1.3, 2.7, t)), look=dict(at=see, weight=.85), pins=feet_of(t, maj_watch(), maj_wait())).after(maj_watch(), .5, 0).into(maj_wait(), .8)


def resting(t, w, side=1):
    """A hand flat against the front of the apron."""
    return dict(side=side, weight=w, frame='pelvis', at=[.060, -.288, .985], finger=[-.86, -.36, .10], palm=[-.30, .90, .05], touch='palm', curl=.30, reach=None, elbow=[1., .45, -.6])


@cache
def maj_wait():
    """What has been lying behind it all the time?"""
    n, t = loop(12)
    her, a = maj_stands(t, WAITS, TO_YOU, '137_28', swinging(t, 12, 20.6, 1.0, 117), 3.4)
    a.breathe(t, .018, .25)
    floor_ = gate(.4, 1.4, 4.4, 5.4, t)
    a.bow(.05*floor_, hips=.3)
    turning_to(a, floor_, deg(20))
    hands_ = yard(1.15, -.95, .45)
    see = gaze(t, eyes_at(WAITS), (0, AT_KNEE), (1.6, yard(*FREE), .8), (3.6, yard(1.62, -.45, .22), .6), (5.4, hands_, .6), (7.6, AT_KNEE, .5), (9.6, hands_, .5), (11.2, AT_KNEE, .5))
    return a.settle(ground, still=True, wrap=True, hands=[resting(t, .97)], look=dict(at=see, weight=.88))


HAS = 1.10


@cache
def maj_take():
    """She reaches out and takes it, and looks at what it is."""
    t = clock(3)
    her, a = maj_stands(t, WAITS, TO_YOU, '137_28', 20.6+.25*t, 3.4)
    out_ = gate(.15, .95, 1.25, 2.3, t)
    a.root[:, :2] += way(TO_YOU)[:2]*(.05*out_)[:, None]
    a.breathe(t, .014, 1/3.)
    home = HELD(WAITS, TO_YOU)
    place = mix(np.broadcast_to(REACH_AT, (len(t), 3)), home, ease(HAS+.12, 2.35, t)[:, None])
    w = ease(.10, .92, t)
    reaching = over_bin(place, w, TO_YOU, reach=.97, face=.5, smooth=3)
    reaching['curl'] = .16+.46*ease(.90, HAS+.04, t)
    see = gaze(t, eyes_at(WAITS), (0, AT_KNEE), (.40, AT_GIVE, .4), (.95, REACH_AT, .45), (2.2, home, .8))
    return a.settle(ground, still=True, hands=[resting(t, .97), reaching], look=dict(at=see, weight=.90), pins=feet_of(t, maj_wait())).after(maj_wait(), .35, 0)


@cache
def maj_picture():
    """Somebody has drawn her kiosk with a freezer in it."""
    n, t = loop(12)
    her, a = maj_stands(t, WAITS, TO_YOU, '137_28', swinging(t, 12, 20.7, .8, 119), 3.4)
    a.breathe(t, .020, .25)
    a.bow(.04+.03*gate(1., 2., 5., 6., t), hips=.3)
    you = gate(6.2, 6.9, 9.2, 10.0, t)
    drift = .006*restless(t, 12, 9, (1, 2, 3))
    centre = SHEET(WAITS, TO_YOU)+Z*(drift-.035*you)[:, None]
    see = gaze(t, eyes_at(WAITS), (0, centre[0]), (6.7, AT_GIVE, .5), (9.8, centre[0], .6))
    return a.settle(ground, still=True, wrap=True, hands=sheet_goals(centre, TO_YOU, .62), look=dict(at=see, weight=.90, tilt=.05*np.sin(2*pi*t/12)))


LETS = 2.0


@cache
def maj_keep():
    """Into the box with it, on its edge at the side, where it will not be bent. And round again."""
    t = clock(4)
    turned_ = facing(.62, .78)
    near_box = WAITS+[-.17, .27]
    xy = W(*np.moveaxis(through(t, (.15, WAITS), (1.45, near_box), (2.25, near_box), (3.5, WAITS), sigma=4), -1, 0))
    face = angles(t, (.10, TO_YOU), (1.45, turned_), (2.2, turned_), (3.5, TO_YOU), sigma=4)
    a = shuffles(t, xy, face, first=1, step=.34)
    there = gate(.7, 1.6, 2.1, 2.9, t)
    turning_to(a, there, deg(34), .15)
    # It stands along the box, against the side that is nearest to the hatch.
    middle = yard(BOX[0]+.02, BOX[1]+SLOT, BOX[2]+TALL_/2+.02)
    centre = np.stack([before_her(Y(p), h, .02, .36, 1.14) for p, h in zip(xy, face)])
    over_ = middle+Z*.24
    path = mix(mix(centre, over_, ease(.35, 1.35, t)[:, None]), middle, ease(1.30, 1.85, t)[:, None])
    left = np.stack([sheet_goals(path[i:i+1], face[i], .62)[1]['at'][0] for i in range(len(t))])
    goals = [sheet_goals(path[i:i+1], face[i], .62) for i in range(len(t))]
    pick = lambda j, k: np.stack([np.broadcast_to(g[j][k], (1, 3))[0] for g in goals])
    along_, out_ = way(facing(1., 0.)), way(facing(0., -1.))
    w = ease(.35, 1.35, t)[:, None]
    # The left hand carries it by the upper corner and lets it down. The right one leaves it on the way.
    edge = path-along_*(WIDE_/2-.05)+Z*(TALL_/2-.03)
    at_ = mix(left, edge, w)+Z*(.16*ease(LETS+.05, LETS+.5, t))[:, None]
    hands = [dict(side=1, weight=1-ease(LETS+.25, 3.1, t), at=at_, finger=unit(mix(pick(1, 'finger'), np.broadcast_to(unit(along_*.45+way(facing(0, 1))*.55-Z*.70), at_.shape), w)), palm=unit(mix(pick(1, 'palm'), np.broadcast_to(unit(along_*.75-Z*.25+out_*.45), at_.shape), w)), touch='grip', curl=.40-.22*gate(LETS-.12, LETS+.1, 2.6, 3.0, t), reach=.96, face=.6),
             dict(side=-1, weight=1-ease(.20, .85, t), at=pick(0, 'at'), finger=pick(0, 'finger'), palm=pick(0, 'palm'), touch='grip', curl=.34, reach=None, elbow=[.35, .10, -1.]),
             resting(t, .97*ease(2.6, 3.7, t))]
    see = regard(t, a, MAJ, (0, SHEET(WAITS, TO_YOU)), (1.0, middle), (3.4, AT_KNEE, .9), time=.7)
    return a.settle(ground, hands=hands, look=dict(at=see, weight=.88), pins=feet_of(t, maj_picture(), maj_wait())).after(maj_picture(), .3, 0).into(maj_wait(), .6)


@cache
def maj_bin():
    """Round to the bin with it. Her hand stops."""
    t = clock(3)
    xy = W(*np.moveaxis(through(t, (.10, WAITS), (2.05, BIN), sigma=4), -1, 0))
    face = angles(t, (.05, TO_YOU), (1.0, facing(.05, 1.)), (1.5, facing(.10, 1.)), (2.3, AT_BIN), sigma=4)
    a = shuffles(t, xy, face, first=1, step=.38, swing=.5)
    carried = np.stack([HELD(Y(p), h) for p, h in zip(xy, face)])
    place = mix(carried, np.broadcast_to(OVER_BIN, carried.shape), ease(1.35, 2.45, t)[:, None])
    grip = over_bin(place, 1., face)
    see = regard(t, a, MAJ, (0, HELD(WAITS, TO_YOU)), (1.1, yard(-1., -.42, .6), .8), (2.6, OVER_BIN), time=.6)
    return a.settle(ground, hands=[grip, resting(t, .97)], look=dict(at=see, weight=.88), pins=feet_of(t, maj_wait(), maj_stopped())).after(maj_take(), .4).into(maj_stopped(), .7)


def over_bin(place, w, turned_, **k):
    """The same grip wherever she turns."""
    n = len(place)
    f = np.broadcast_to(np.asarray(turned_, float), (n,))
    return dict(side=-1, weight=w, at=place, finger=unit(way(f)*.80+way(f+pi/2)*.45+Z*.05), palm=unit(way(f+pi/2)*.85-way(f)*.42-Z*.05), touch='grip', curl=.62, **{**dict(reach=.97, face=.4, elbow=[.35, .4, -1.]), **k})


@cache
def maj_stopped():
    """It is his. She does not let go."""
    n, t = loop(14)
    her, a = maj_stands(t, BIN, AT_BIN, '137_28', swinging(t, 14, 20.6, .7, 121), 3.4)
    a.breathe(t, .026, 3/14)
    a.bow(.03, hips=.3)
    sink = -.008*(1-np.cos(2*pi*t/14*3))*.5
    place = OVER_BIN+Z*sink[:, None]
    see = gaze(t, eyes_at(BIN), (0, OVER_BIN), (7.0, OVER_BIN-[0, 0, .25], .8), (10.6, OVER_BIN, .9))
    return a.settle(ground, still=True, wrap=True, hands=[over_bin(place, 1., AT_BIN), resting(t, .97)], look=dict(at=see, weight=.92, live=.6, tilt=.05+.02*np.sin(2*pi*t/14)))


@cache
def maj_smile():
    """She looks up. They know."""
    t = clock(3)
    her, a = maj_stands(t, BIN, AT_BIN, '137_28', 20.6+.2*t, 3.4)
    a.breathe(t, .022, 1/3.)
    up_ = ease(.35, 1.5, t)
    a.bow(.06-.04*up_, hips=.3)
    turning_to(a, up_, deg(-26), .16)
    place = OVER_BIN+Z*(.03*up_)[:, None]-(way(AT_BIN)*.08)*up_[:, None]
    see = gaze(t, eyes_at(BIN), (0, OVER_BIN), (1.2, AT_GIVE, .7))
    return a.settle(ground, still=True, hands=[over_bin(place, 1., AT_BIN), resting(t, .97)], look=dict(at=see, weight=.92, tilt=.05+.05*up_), pins=feet_of(t, maj_stopped())).after(maj_stopped(), .4, 0)


PUTS = 5.20


@cache
def maj_sill():
    """Over to the window with it. It has stood there on other Mondays."""
    t = clock(7)
    xy = W(*np.moveaxis(through(t, (.25, BIN), (1.5, (-.92, -1.30)), (2.75, SILLS), (5.5, SILLS), (6.6, STANDS_BACK), sigma=5), -1, 0))
    face = angles(t, (.20, AT_BIN), (2.5, TO_WINDOW), (5.55, TO_WINDOW), (6.6, HALF), sigma=5)
    a = shuffles(t, xy, face, first=1, step=.32)
    carried = np.stack([HELD(Y(p), h) for p, h in zip(xy, face)])
    aside = np.stack([before_her(Y(p), h, -.12, .40, 1.20) for p, h in zip(xy, face)])
    carried = mix(np.broadcast_to(OVER_BIN, carried.shape), carried, ease(.2, 1.2, t)[:, None])
    lean = gate(3.0, 4.4, PUTS+.1, 6.4, t)
    a.turn('chest+', yaw(.30*lean))
    ready = ON_SILL+Z*.09
    place = mix(mix(mix(carried, aside, ease(2.4, 3.3, t)[:, None]), ready, ease(3.1, 4.3, t)[:, None]), ON_SILL, ease(4.3, 4.95, t)[:, None])
    away = ON_SILL+way(facing(1., -.10))*.10+Z*.03
    place = mix(place, away, ease(PUTS, PUTS+.40, t)[:, None])
    # Then the hand comes home with her, or she would go down on her knees to keep it there.
    place = mix(place, aside-Z*.12, ease(PUTS+.25, PUTS+.95, t)[:, None])
    grip = over_bin(place, 1-ease(PUTS+.25, 6.5, t), face, reach=.99)
    grip['curl'] = .62-.44*ease(PUTS-.10, PUTS+.16, t)
    # The other hand takes her weight on the counter.
    prop = dict(side=1, weight=gate(3.2, 4.3, PUTS+.2, 6.0, t), at=yard(-1.42, -1.96, .985), finger=unit(way(facing(-1., .15))+0*Z), palm=[0, 0, -1.], touch='palm', curl=.10, reach=None, face=0)
    see = regard(t, a, MAJ, (0, OVER_BIN), (1.3, yard(-1.93, -1.6, 1.2), .9), (4.4, ON_SILL), time=.7)
    q = a.settle(ground, hands=[grip, resting(t, .97*(1-ease(2.0, 3.0, t))), prop, *folded(t, ease(5.9, 6.9, t))], counter=.10, look=dict(at=see, weight=.86), pins=feet_of(t, maj_stopped(), maj_window()))
    return q.after(maj_stopped(), .4, 0).into(maj_window(), .6)


@cache
def maj_window():
    """There. She looks at it, and out at the water."""
    n, t = loop(16)
    her, a = maj_stands(t, STANDS_BACK, HALF, '137_28', swinging(t, 16, 27.8, 1.0, 127), 3.4)
    a.breathe(t, .020, .25)
    you = gate(9.0, 10.0, 12.2, 13.2, t)
    turning_to(a, 1-you, deg(26), .12)
    turning_to(a, you, deg(-60), .16)
    out_ = np.array([*W(-6., -1.4), 1.6])
    see = gaze(t, eyes_at(STANDS_BACK), (0, ON_SILL), (3.0, out_, .9), (7.4, ON_SILL, .8), (9.8, AT_GIVE, .6), (12.9, out_, .9), (15.4, ON_SILL, .8))
    return a.settle(ground, still=True, wrap=True, hands=folded(t, 1., 16.), look=dict(at=see, weight=.88, tilt=.05*np.sin(2*pi*t/16)))


@cache
def maj_back():
    """Back to the one who found it."""
    t = clock(4)
    xy = W(*np.moveaxis(through(t, (.35, STANDS_BACK), (3.0, WAITS), sigma=6), -1, 0))
    face = angles(t, (.10, HALF), (2.2, near(TO_YOU, HALF)), sigma=6)
    a = shuffles(t, xy, face, first=1, step=.36)
    see = regard(t, a, MAJ, (0, ON_SILL), (1.3, yard(.2, -1.8, 1.1), 1.0), (2.8, AT_KNEE), time=.7)
    q = a.settle(ground, hands=[*folded(t, 1-ease(.9, 2.0, t)), resting(t, .97*ease(1.9, 3.2, t))], look=dict(at=see, weight=.82), pins=feet_of(t, maj_window(), maj_wait()))
    return q.after(maj_window(), .45, 0).into(maj_wait(), .7)


# ---------------------------------------------------------------- what is in Maj's hand

def thumb_up(f, side):
    """The attitude of a hand, from its frames: the way of the fingers, out of the palm, and the thumb."""
    A = f.actor
    s = '_l' if side > 0 else '_r'
    r = f.turn('hand'+s)
    a, p = mul(r, unit(A.J['ahead'+s])), mul(r, unit(A.J['palm'+s]))
    p = unit(p-dot(p, a)[:, None]*a)
    return a, p, np.cross(a, p)*(-side)


def grip_of(f, side):
    A = f.actor
    s = '_l' if side > 0 else '_r'
    return f.at('hand'+s)+mul(f.turn('hand'+s), (A.J['ahead'+s]*.078+A.J['palm'+s]*.034)*A.hand)


def rigid(p, r):
    """Rows for Hands.json."""
    q = quat(r)
    q *= np.where(q[..., 3:] < 0, -1, 1)
    for i in range(1, len(q)):
        q[i] *= -1 if dot(q[i], q[i-1]) < 0 else 1
    return [[round(float(v), 4) for v in (*a, *b)] for a, b in zip(p, q)]


def cone_in(f, last=None):
    """Upright in her fist, with the open end at the thumb."""
    a, p, u = thumb_up(f, -1)
    r = axes_of(np.cross(u, p), u, p)
    at = grip_of(f, -1)
    if last is not None:
        # Let go: it stays as it stood, upright on the sill.
        i = round(last*RATE)
        stand_ = axes_of(np.cross(Z, unit(p[i]*[1, 1, 0])), Z, unit(p[i]*[1, 1, 0]))
        w = ease(4.3, 4.9, np.arange(len(at))/RATE)
        r = partway(r, np.broadcast_to(stand_, r.shape), w)
        at = mix(at, np.broadcast_to(ON_SILL, at.shape), w[:, None])
    return at, r


def drawing_in(f, side=-1):
    """Between thumb and fingers at one of its short sides. It hangs level from there, however the hand is turned."""
    a, p, u = thumb_up(f, side)
    flat_way = unit(a*[1, 1, 0])
    inward = unit(flat_way-dot(flat_way, p)[:, None]*p)
    # Her right hand has the picture to its left. Seen from her its rows run from her left to her right.
    x = -inward if side < 0 else inward
    y = np.cross(p, x)
    return grip_of(f, side)+inward*(WIDE_/2-.022)+p*.006+y*.02, axes_of(x, y, p)


def hands():
    """Hands.json: where the cone or the drawing is in every picture, and when she takes hold and lets go."""
    out, holds = {}, {}
    for name, last in (('maj.take', None), ('maj.bin', None), ('maj.stopped', None), ('maj.smile', None), ('maj.sill', PUTS)):
        out[name] = rigid(*cone_in(ACTS[name][1](), last))
        holds[name] = [HAS if name == 'maj.take' else 0., last]
    out['maj.take.drawing'] = rigid(*drawing_in(maj_take()))
    holds['maj.take.drawing'] = [HAS, None]
    out['maj.picture'] = rigid(*drawing_in(maj_picture()))
    holds['maj.picture'] = [0., None]
    f = maj_keep()
    t = np.arange(len(f))/RATE
    (p0, r0), (p1, r1) = drawing_in(f, -1), drawing_in(f, 1)
    w = ease(0., .35, t)
    p, r = mix(p0, p1, w[:, None]), partway(r0, r1, w)
    # In the box it stands along the side by the hatch, and it stays there.
    x = way(facing(1., 0.))
    n = unit(way(facing(0., -1.))*.995+Z*.09)
    set_ = axes_of(-x, np.cross(n, -x), n)
    w = ease(.45, 1.55, t)
    i = round(LETS*RATE)
    r = partway(r, np.broadcast_to(set_, r.shape), w)
    hold = p[i].copy()
    middle = yard(BOX[0]+.02, BOX[1]+SLOT, BOX[2]+TALL_/2+.008)
    p = mix(p, np.broadcast_to(middle, p.shape), ease(1.2, 1.85, t)[:, None])
    out['maj.keep'] = rigid(p, r)
    holds['maj.keep'] = [0., LETS]
    out['holds'] = holds
    (OUT/'Hands.json').write_text(json.dumps(out))


# ---------------------------------------------------------------- the files

ACTS = {'elin.ahead': (False, elin_ahead), 'elin.sign': (True, elin_sign), 'elin.over': (False, elin_over), 'elin.listen': (True, elin_listen),
        'elin.off': (False, elin_off), 'elin.ring': (True, elin_ring), 'elin.down': (False, elin_down), 'elin.ask': (True, elin_ask),
        'nils.breath': (True, nils_breath), 'anders.breath': (True, anders_breath), 'nils.roll': (False, nils_roll), 'anders.roll': (False, anders_roll),
        'nils.rest': (True, nils_rest), 'anders.tell': (True, anders_tell), 'anders.look': (True, anders_look), 'nils.ready': (True, nils_ready),
        'anders.ready': (True, anders_ready), 'nils.wheel': (False, nils_wheel), 'anders.wheel': (False, anders_wheel), 'nils.outside': (True, nils_outside),
        'anders.outside': (True, anders_outside), 'nils.strap': (True, nils_strap), 'anders.strap': (True, anders_strap),
        'maj.pack': (True, maj_pack), 'maj.watch': (True, maj_watch), 'maj.come': (False, maj_come), 'maj.wait': (True, maj_wait), 'maj.take': (False, maj_take),
        'maj.picture': (True, maj_picture), 'maj.keep': (False, maj_keep), 'maj.bin': (False, maj_bin), 'maj.stopped': (True, maj_stopped), 'maj.smile': (False, maj_smile),
        'maj.sill': (False, maj_sill), 'maj.window': (True, maj_window), 'maj.back': (False, maj_back)}


def jerk(a):
    """How much a joint changes its speed from one picture to the next, at most: metres, the joint and when.
    The test of the game allows .16."""
    p = np.concatenate([a.p, a.p[:2]]) if a.loop else a.p
    d = np.linalg.norm(np.diff(p, 2, axis=0), axis=2)
    i, j = np.unravel_index(d.argmax(), d.shape)
    return float(d[i, j]), BONES[j], i/RATE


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
        if jerk(a)[0] > .05:
            print('   ! %s jerks %.2f m, %s at %.2f' % (name, *jerk(a)))
    if made and not dry:
        save(made, OUT, keep=True if broken else set(ACTS))
        write_moves()
        if any(k.startswith('maj.') for k in made) and not any(k.startswith('maj.') for k in broken):
            hands()
    print('%d acts, %.0f s of performance in %.0f s' % (len(made), sum(map(len, made.values()))/RATE, time.time()-start))
    if poor:
        print('look at: '+', '.join(poor))
    if broken:
        raise SystemExit('failed: '+', '.join(broken))


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    main([a for a in args if a != '--dry'], '--dry' in args)
