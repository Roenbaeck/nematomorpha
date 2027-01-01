"""What Elin, Maj and the player's own hand do in "Something to ask them": Stage/Asking/Acts.bin and .json, Hands.json.

    /usr/bin/python3 Tools/Asking/acts.py [name ...] [--dry]        # needs numpy and scipy, not Blender

Every movement is a recording, placed and settled with Tools/Cast/acting.py, whose guide is the one to
read. How Elin sits on the wall is Tools/Evening/evening_family.py, how people stand and walk about at the
kiosk is Tools/Closing/acts.py. The places and lengths are those of README.md. A name, such as elin.lay or
maj, makes that alone and keeps the rest.
"""
import importlib.util, json, sys, time, traceback
sys.dont_write_bytecode = True
from fnmatch import fnmatch
from functools import cache
from pathlib import Path
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent/'Closing'), str(here.parent/'Evening'), str(here.parent/'Cast')]


def neighbour(path, name):
    """Another scene's acts.py under a name of its own."""
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


closing = neighbour(here.parent/'Closing/acts.py', 'closing_acts')
import acting
from acting import *
from evening_family import SEAT, FACE, TOP, HIP, F, L, spot, aim, granite, seated, open_hand, TIP
from closing_acts import W, Y, facing, ground, restless, swinging, standing, walks, feet_of, regard, through, angles, maj_stands, shuffles, maj_pack, rigid, jerk, deg, PACKS, AT_BOX, yard
from closing_acts import MAJ as MAJ_EYE, turning_to as turned_to
OUT = root/'Sources/Kitchen/Stage/Asking'


def loop(seconds):
    n = round(seconds*RATE)
    return n, np.arange(n)/RATE


def own_rig():
    """The player's joints: halfway between Sara's and Johan's, an ordinary adult."""
    a, b = (acting.rigs()[k]['joints'] for k in ('sara', 'johan'))
    acting.rigs()['you'] = dict(joints={k: (.5*(np.asarray(a[k], float)+np.asarray(b[k], float))).tolist() for k in a if k in b})
    Actor.cache.clear()


own_rig()

# ---------------------------------------------------------------- where somebody looks

class Glance:
    """Eyes that rest on one thing after another: (time of arrival, place[, time of the turn]). The nearest of
    them is an arm's length away, so it matters where her own eyes are in every picture: see `settles`."""
    def __init__(self, t, keys, time):
        self.t, self.keys, self.time = t, keys, time

    def from_(self, eye, chest):
        """The heading and the way down from there, with the chest turned to `chest`. The head goes round in
        front of the chest and never behind it. What lies right below has the heading of the chest."""
        h = b = None
        for k in self.keys:
            d = unit(np.asarray(k[1], float)-eye)
            side = heading(d+way(chest)*(.6*ease(.55, 1., np.abs(d[:, 2])))[:, None])-chest
            side, low = (side+pi) % (2*pi)-pi, -np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1]))
            w = 1. if h is None else ease(k[0]-(k[2] if len(k) > 2 else self.time), k[0], self.t)
            h, b = (side, low) if h is None else (h+w*(side-h), b+w*(low-b))
        # The last part of the way down is done with the eyes alone, or nobody would see her face.
        return h, np.where(b > .38, .38+.48*(b-.38), b)


def glance(t, *keys, time=.55):
    return Glance(t, keys, time)


def settles(a, ground_, look, **k):
    """Settle somebody until the face is turned to what they look at. Their eyes sit still in their heads, so
    what the neck does not give has to be asked of it again. It never gives more than it can."""
    g = look['at']
    if not isinstance(g, Glance):
        return a.settle(ground_, look=look, **k)
    look = {x: y for x, y in look.items() if x not in ('at', 'smooth')}
    wrap, sigma = bool(k.get('wrap')), 3.
    eye, chest, more = np.tile(np.mean(a.root, 0)+[0, 0, .68], (len(a), 1)), np.array(a.face, float), np.zeros(len(a))
    for _ in range(4):
        side, low = g.from_(eye, chest)
        side, low = soft(side, sigma, wrap), soft(low, sigma, wrap)
        f = a.settle(ground_, look=dict(look, yaw=chest+side+more, pitch=low), **k)
        eye = soft(f.at('head')+mul(f.turn('head'), np.array([0, -.06, .07])), 2., wrap)
        r = f.turn('chest')
        chest = np.unwrap(np.arctan2(r[:, 1, 0], r[:, 0, 0]))
        off = (chest+side-heading(mul(f.turn('head'), np.array([0, -1., 0])))+pi) % (2*pi)-pi
        more = np.clip(more+soft(off*(1-ease(.8, 1.1, low)), 5., wrap), -.6, .6)
    return f


def settled(a, feet, **k):
    return settles(a, granite, feet=feet, height=(TOP+HIP, 1.), **k)


# ---------------------------------------------------------------- places

BESIDE = spot(.0, .68, .76)             # the player's eyes on the wall
AT_COUNTER = np.array([*W(.10, .74), 0.])
AT_COUNTER[2] = float(ground(*AT_COUNTER[:2]))+1.525
THERE = json.loads((OUT/'Places.json').read_text())     # places.py knows where things lie
STONE = np.array(THERE['between'][:3])  # the middle of the back of the phone, its top at the lake and a little to the right
PALM = np.array([-10.86, -.98, 1.42])   # the player's open hand
LAKE, FAR, PIER = np.array([-.65, 8.13, .5]), np.array([-6., 9., 0.]), np.array([-1.2, 6.6, .3])
SHORE = np.array([-10.2, 1.6, .1])
LYING = STONE+[0, 0, .008]

# ---------------------------------------------------------------- the phone

BACK, ALONG, ASIDE = .038, .110, .010   # where the phone is in her right hand, counted from the wrist, as Cast has it


def full(v, n):
    return np.array(np.broadcast_to(np.asarray(v, float), (n, 3)))


def phone_goal(t, at, finger, palm, **k):
    """Goals for the right hand with the phone on its fingers. `at` is the middle of the palm under it."""
    n = len(t)
    return {**dict(side=-1, weight=1., at=full(at, n), finger=unit(full(finger, n)), palm=unit(full(palm, n)), touch='palm', curl=.03, reach=None, elbow=[.45, .25, -.9]), **k}


LAP = spot(.300, -.020, .262)
LAP_F, LAP_P = aim(.80, .42, .30), aim(-.44, .14, .88)


def lap(t, period=12.):
    """The phone in her lap, to be looked at."""
    p = 2*pi*np.asarray(t, float)/period
    return phone_goal(t, LAP+np.outer(.003*np.sin(p+1), F)+np.outer(.003*np.sin(2*p), Z), LAP_F+np.outer(.02*np.sin(p), Z), LAP_P)


def sides(right):
    """Along the hand that holds it, towards its little finger, and out of the palm."""
    ahead = unit(right['finger'])
    up = unit(right['palm']-dot(right['palm'], ahead)[:, None]*ahead)
    return ahead, np.cross(up, ahead), up


def cradle(t, right, w=1., period=12.):
    """The left hand under the right one and the edge of the phone."""
    ahead, side, up = sides(right)
    p = 2*pi*np.asarray(t, float)/period
    return dict(side=1, weight=w, at=right['at']+ahead*(.020+.003*np.sin(p))[:, None]+side*.022-up*.036, finger=unit(-side*.80+ahead*.62+up*.05), palm=unit(up*.93-side*.30), touch='palm', curl=.34+.03*np.sin(2*p), reach=None, elbow=[.75, .35, -.6])


def in_lap(t, w=1., period=12., shut=.30):
    """Both hands in her lap, the left one laid in the open right one. The same as in the evening."""
    n = len(t)
    right = open_hand(t, period, shut-.10)
    right['at'] = right['at']+aim(-.045, .045, -.004)
    right['finger'], right['palm'] = full(right['finger'], n), full(right['palm'], n)
    up, ahead = unit(right['palm']), unit(right['finger'])
    p = 2*pi*np.asarray(t, float)/period
    left = dict(side=1, at=right['at']+up*.012+ahead*(.012+.006*np.sin(2*p))[:, None], finger=aim(.55+0*p, -.80, -.12+.03*np.sin(p)), palm=-up+aim(.0, -.25, 0), touch='palm', curl=.34+.05*np.sin(p+1), reach=None, elbow=[.75, .35, -.6])
    return [dict(right, weight=w), dict(left, weight=w)]


def lying(t):
    """The attitude of the phone on the stone: its x, y and z as columns."""
    a, b, c = THERE['between'][3:]
    return np.array(np.broadcast_to(yaw(a)@nod(b)@tip(c), (len(t), 3, 3)))


def held(right):
    """Where the phone is and how it is turned for such goals: with the hand on `at` it lies .038 out from the wrist."""
    ahead, side, up = sides(right)
    return right['at']+ahead*(ALONG-.078)-side*ASIDE+up*.012, np.stack([-side, ahead, up], -1)


def in_hand(f):
    """Where the phone is in the finished frames, as the part `phone` is drawn: middle of its back, and its axes."""
    A = f.actor
    r = f.turn('hand_r')
    a, p, c = (mul(r, unit(A.J[k+'_r'])) for k in ('ahead', 'palm', 'across'))
    p = unit(p-dot(p, a)[:, None]*a)
    return f.at('hand_r')+a*ALONG+c*ASIDE+p*BACK, np.stack([np.cross(a, p), a, p], -1)


def over_it(at, r, w=1., turn=deg(14.), high=.022, curl=.52, **k):
    """The left hand over the phone from above, its thumb on one long edge and the fingers on the other."""
    x, y, z = r[..., 0], r[..., 1], r[..., 2]
    ahead = unit((y*np.cos(turn)-x*np.sin(turn))*.93-z*.36)
    return {**dict(side=1, weight=w, at=at+z*high, finger=ahead, palm=unit(-z*.92-x*.10-y*.30), touch='grip', curl=curl, reach=None, elbow=[.7, .1, -.6]), **k}


# ---------------------------------------------------------------- Elin on the wall

YOURS = .74                             # how far her chest turns to whoever sits beside her


def turning_to(a, w, angle):
    """The body follows the eyes from the hips up, each part a little later than the head. The player sits right
    beside her, nearly behind her shoulder, so her hips turn on the stone as well."""
    for part, share, late in (('pelvis', .24, 8), ('spine', .60, 6), ('chest+', 1., 4)):
        a.turn(part, yaw(share*angle*soft(np.asarray(w, float), late)))
    return a


def sits(t, period, middle, size, seed, upright=.24, swing=.5, breath=.020):
    a, feet = seated(swinging(t, period, middle, size, seed), t, period, upright, swing)
    a.breathe(t, breath, round(.27*period)/period)
    return a, feet


def fidgets(a, t, period, seed, size=1.):
    """Her weight goes from one side to the other, a little."""
    a.turn('pelvis', about(F, .020*size*restless(t, period, seed, (1, 2))))
    a.turn('chest+', about(F, -.018*size*restless(t-.15, period, seed, (1, 2))))
    return a


@cache
def alone():
    """The phone in both hands in her lap. She looks at it, and at the lake, and at it again."""
    n, t = loop(14)
    a, feet = sits(t, 14, 3.6, .8, 201, .36)
    out = gate(4.4, 5.5, 9.6, 10.8, t)
    a.bow(.05-.11*out, hips=.25)
    fidgets(a, t, 14, 202)
    right = lap(t, 14)
    see = right['at'][0]+Z*.03
    eyes = glance(t, (0, see), (5.2, LAKE, .8), (7.6, FAR, .7), (10.6, see, .8), (13.9, see))
    return settled(a, feet, wrap=True, still=True, hands=[right, cradle(t, right, 1., 14)], look=dict(at=eyes, weight=.98, live=.6, tilt=.04*np.sin(2*pi*t/14+1), smooth=4))


@cache
def beside():
    """The same with somebody beside her."""
    n, t = loop(14)
    a, feet = sits(t, 14, 4.6, .7, 203, .27)
    you = gate(-1.4, -.4, 2.3, 3.2, t)+gate(7.4, 8.3, 10.6, 11.6, t)+gate(12.6, 13.6, 16., 17., t)
    turning_to(a, .30+.55*you, YOURS)
    down = gate(3.2, 4.2, 5.4, 6.4, t)+.8*gate(10.8, 11.6, 12.2, 13.0, t)
    a.bow(.05*down-.02*you, hips=.25)
    fidgets(a, t, 14, 204)
    right = lap(t, 14)
    see = right['at'][0]+Z*.03
    eyes = glance(t, (0, BESIDE), (3.4, see), (6.1, LAKE, .8), (8.0, BESIDE, .7), (11.2, see), (13.2, BESIDE), time=.6)
    return settled(a, feet, wrap=True, still=True, hands=[right, cradle(t, right, 1., 14)], look=dict(at=eyes, weight=.98, live=.6, tilt=.05*np.sin(2*pi*t/14+1), smooth=4))


def laying(t, first, takes, lands, pace, look_up, seed):
    """The phone goes from her right hand to the stone in her left one. `takes` is when the left one has it and
    `lands` when it lies there."""
    n = len(t)
    a, feet = sits(t, 14, 4.8, .3, seed, .25)
    carry = ease(takes, lands, t)
    reach = gate(takes-.1, lands-.1, lands+.15, lands+pace, t)
    turned_ = ease(takes-.35, lands, t)
    turning_to(a, .30+.62*turned_, YOURS)
    a.bow(.16*reach, hips=.4, to=.8)
    a.turn('chest+', about(F, -.13*reach))
    right = offering(t, lap(t, 14), ease(0, takes, t))
    p, r = held(right)
    at, r = across(t, p, r, carry)
    leaves = ease(lands+.02, lands+.42, t)
    left = over_it(at+Z*(.05*leaves)[:, None], r, gate(takes-.75, takes-.05, lands+.10, lands+pace, t))
    left['curl'] = .22+.32*ease(takes-.20, takes+.02, t)-.26*ease(lands-.04, lands+.18, t)
    right['weight'] = 1-ease(takes+.08, takes+.9, t)
    rest = [dict(g, weight=ease(takes+.15, takes+1.1, t) if g['side'] < 0 else ease(lands+.25, lands+pace+.2, t)) for g in in_lap(t)]
    eyes = glance(t, (0, right['at'][0]), (takes+.25, at[round((takes+.3)*RATE)], .4), (lands-.15, LYING, .5), (look_up, BESIDE, .75))
    f = settled(a, feet, hands=[*rest, right, left], look=dict(at=eyes, weight=.98, live=.5, tilt=.05*turned_, smooth=3))
    return f.after(first, .35, 0), (at, r)


def offering(t, right, w):
    """The right hand holds it up to the left one and a little to that side."""
    k = w[:, None]
    return dict(right, at=right['at']+np.outer(w, aim(.0, .055, .022)), finger=unit(mix(right['finger'], full(aim(.95, .16, .16), len(t)), k)), palm=unit(mix(right['palm'], full(aim(-.12, .06, .98), len(t)), k)))


def across(t, p, r, w):
    """From the right hand to the stone and the way there: 0 is in the hand, 1 lies."""
    k = w[:, None]
    return mix(p, full(STONE, len(t)), k)+Z*(4*k*(1-k)*.055)+L*(4*k*(1-k)*.065)+F*(4*k*(1-k)*.055), partway(r, lying(t), w)


@cache
def lay_():
    return laying(clock(4), beside(), .72, 1.52, .75, 2.55, 211)


def lay():
    return lay_()[0]


CLOSES = .80


@cache
def takes_():
    """She takes it back. The left hand lies beside it already, and the right one turns up in her lap for it."""
    t = clock(2.5)
    a, feet = sits(t, 14, 4.8, .3, 213, .25)
    back_ = ease(CLOSES+.05, 1.62, t)
    reach = gate(.0, .70, .90, 1.6, t)
    turning_to(a, 1.05-.20*ease(.8, 1.8, t), YOURS)
    a.bow(.105*(1-ease(.3, 1.5, t))+.13*reach, hips=.4, to=.8)
    props_herself(a, 1-ease(.9, 1.7, t))
    ready = lap(t, 14)
    right = offering(t, ready, 1-ease(1.65, 2.3, t))
    p, r = held(right)
    at, r = across(t, p, r, 1-back_)
    right['weight'] = ease(.35, 1.30, t)
    knee = on_knee(t, 1-ease(.25, .95, t))
    left = over_it(at+Z*(.045*(1-ease(.30, .74, t))+.045*ease(1.70, 2.0, t))[:, None], r, gate(.12, .72, 1.66, 2.15, t))
    left['curl'] = .24+.30*ease(CLOSES-.18, CLOSES+.02, t)-.26*ease(1.60, 1.80, t)
    eyes = glance(t, (0, KNEE+aim(.03, .06, .02)), (.55, LYING, .45), (1.55, LAP+Z*.05, .7), (2.45, BESIDE, .6))
    f = settled(a, feet, hands=[on_stone(t, 1-ease(.05, .5, t), 14), cradle(t, right, ease(1.80, 2.4, t), 14), knee, right, left], look=dict(at=eyes, weight=.98, live=.5, tilt=.05+0*t, smooth=3))
    return f.after(open_(), .3, 0).into(beside(), .45), (at, r)


def takes_it():
    return takes_()[0]


@cache
def hears():
    """Her hands in her lap. The phone on the stone, the water, and what comes out of it."""
    n, t = loop(12)
    a, feet = sits(t, 12, 4.8, .6, 221, .24)
    away = gate(5.0, 6.2, 8.6, 9.8, t)
    turning_to(a, .92-.55*away, YOURS)
    a.bow(.045*(1-away), hips=.3, to=.7)
    fidgets(a, t, 12, 222)
    eyes = glance(t, (0, BESIDE), (1.4, LYING, .7), (3.8, LYING+[.02, -.02, 0], .3), (6.0, SHORE, .9), (7.6, FAR, .8), (9.7, LYING, .8), (11.8, BESIDE, .7))
    return settled(a, feet, wrap=True, still=True, hands=in_lap(t), look=dict(at=eyes, weight=.98, live=.55, tilt=.05+.03*np.sin(2*pi*t/12), smooth=4))


BY_IT = spot(.120, .285, .027)          # her left palm on the stone, between the phone and the edge


def on_stone(t, w=1., period=12.):
    """The left hand flat on the granite beside the phone. It carries a little of her."""
    p = 2*pi*np.asarray(t, float)/period
    return dict(side=1, weight=w, at=full(BY_IT, len(p)), finger=aim(.90, .30, .10)+np.outer(.01*np.sin(p), Z), palm=full(-Z, len(p)), touch='palm', curl=-.42+.02*np.sin(p), reach=None, elbow=[.55, -.35, -.3])


def props_herself(a, w):
    """Her weight comes over to the left hand on the stone."""
    a.turn('spine', about(F, -.07*soft(w, 4)))
    a.turn('chest+', about(F, -.13*soft(w, 5)))
    return a


def pointing(at, finger, palm, side=1):
    """A wrist for a fingertip that is to be at a place."""
    J = Actor('elin').J
    s = '_l' if side > 0 else '_r'
    h = axes(unit(full(finger, len(at))), unit(full(palm, len(at))))@axes(J['ahead'+s], J['palm'+s]).T
    return at-mul(h, J['ahead'+s]*TIP[0]+J['palm'+s]*TIP[1]+unit(J['across'+s])*TIP[2])


TOUCHES = .70


@cache
def stops():
    """She reaches over and stops it. Her hand stays there, and she looks up."""
    t = clock(2.5)
    n = len(t)
    a, feet = sits(t, 12, 4.8, .3, 223, .24)
    reach = gate(.02, .68, .95, 1.7, t)
    turning_to(a, .92+.06*reach, YOURS)
    a.bow(.045+.12*reach-.03*ease(1.2, 2.2, t), hips=.4, to=.8)
    props_herself(a, .2*reach+ease(.3, 1.3, t))
    finger, palm_ = aim(-.30, .62, -.60), aim(-.50, -.25, -.80)
    glass = LYING-lying(t)[:, :, 1]*.032
    press = gate(TOUCHES-.09, TOUCHES-.005, TOUCHES+.05, TOUCHES+.16, t)
    tip = glass+Z*(.030*(1-press)+.001)[:, None]
    tap = dict(side=1, weight=gate(.0, .58, .84, 1.30, t), at=pointing(tip, finger, palm_), finger=full(finger, n), palm=full(palm_, n), touch='wrist', curl=.42+.05*press, reach=None, elbow=[.8, .1, -.5])
    rest = in_lap(t)
    rest[1]['weight'] = 1-ease(0, .45, t)
    stay = on_stone(t, ease(.86, 1.42, t))
    eyes = glance(t, (0, BESIDE), (.42, LYING, .38), (1.75, BESIDE, .65))
    return settled(a, feet, hands=[*rest, stay, tap], look=dict(at=eyes, weight=.98, live=.5, tilt=.05+0*t, smooth=3)).after(hears(), .3, 0).into(wonders(), .5)


@cache
def wonders():
    """Where were you looking? She waits for the answer."""
    n, t = loop(12)
    a, feet = sits(t, 12, 4.9, .5, 225, .24)
    away = gate(6.4, 7.2, 8.4, 9.4, t)
    turning_to(a, 1.0-.22*away, YOURS)
    a.bow(.03+.03*away, hips=.35, to=.8)
    fidgets(props_herself(a, 1+0*t), t, 12, 226, .7)
    one, two = BESIDE+aim(.030, .0, -.008), BESIDE+aim(-.032, .0, -.005)
    eyes = glance(t, (0, one), (2.2, two, .2), (4.3, one, .2), (7.1, LYING, .6), (9.2, one, .65), (11.6, one+[0, 0, .004], .2))
    return settled(a, feet, wrap=True, still=True, hands=[in_lap(t)[0], on_stone(t)], look=dict(at=eyes, weight=.98, live=.5, tilt=.06+.03*np.sin(2*pi*t/12+2), smooth=4))


KNEE = spot(.318, .128, .250)           # her right hand, open on her left thigh, on the side of the player


def on_knee(t, w=1., period=14., shut=0.):
    p = 2*pi*np.asarray(t, float)/period
    return dict(side=-1, weight=w, at=KNEE+np.outer(.003*np.sin(p), F)+np.outer(.002*np.sin(2*p+1), Z), finger=unit(aim(.42, .90, .10)+np.outer(.03*np.sin(p+.5), F)), palm=unit(aim(-.10, .10, 1.)+np.outer(.03*np.sin(p+2), L)), touch='palm', curl=.13+.04*np.sin(p-.6)+shut, reach=None, elbow=[.45, .45, -.7])


@cache
def palm():
    """She turns to them, and her right hand turns up on her knee, where they both can see it."""
    t = clock(3.5)
    a, feet = sits(t, 14, 4.9, .3, 227, .24)
    w = ease(.2, 1.5, t)
    turning_to(a, 1.0+.10*w, YOURS)
    a.bow(.03+.075*ease(.5, 1.8, t), hips=.35, to=.7)
    props_herself(a, 1+0*t)
    right = in_lap(t)[0]
    right['weight'] = 1-ease(.25, .95, t)
    goal = on_knee(t, ease(.30, 1.45, t), shut=.28*(1-ease(1.1, 2.1, t)))
    goal['at'] = goal['at']+Z*(.045*gate(.3, .9, .95, 1.5, t))[:, None]
    seen = KNEE+aim(.03, .06, .02)
    eyes = glance(t, (0, BESIDE), (1.25, seen, .7), (3.4, seen+[.005, .0, 0], .3))
    return settled(a, feet, hands=[right, on_stone(t), goal], look=dict(at=eyes, weight=.98, live=.5, tilt=.06+0*t, smooth=3)).after(wonders(), .35, 0).into(open_(), .6)


@cache
def open_():
    """At her palm, at the player, at the phone. What was it doing?"""
    n, t = loop(14)
    a, feet = sits(t, 14, 4.8, .5, 229, .24)
    you = gate(4.2, 5.0, 7.0, 8.0, t)
    turning_to(a, 1.06+.05*you, YOURS)
    a.bow(.105-.06*you, hips=.35, to=.7)
    fidgets(props_herself(a, 1+0*t), t, 14, 230, .7)
    seen = KNEE+aim(.03, .06, .02)
    eyes = glance(t, (0, seen), (2.4, seen+[.02, .01, 0], .25), (4.9, BESIDE, .65), (7.7, LYING, .7), (9.8, seen, .6), (13.8, seen))
    return settled(a, feet, wrap=True, still=True, hands=[on_knee(t), on_stone(t, 1., 14)], look=dict(at=eyes, weight=.98, live=.55, tilt=.06+.04*np.sin(2*pi*t/14), smooth=4))


@cache
def watch():
    """At their hand, which does what hers did."""
    n, t = loop(10)
    a, feet = sits(t, 10, 4.9, .4, 231, .24)
    you = gate(5.6, 6.3, 7.3, 8.1, t)
    turning_to(a, 1.10+.05*you, YOURS)
    a.bow(.075-.03*you, hips=.35, to=.7)
    fidgets(props_herself(a, 1+0*t), t, 10, 232, .6)
    eyes = glance(t, (0, PALM), (2.6, PALM+[.02, .02, .01], .3), (6.2, BESIDE, .55), (8.0, PALM, .55))
    return settled(a, feet, wrap=True, still=True, hands=[on_knee(t, 1., 10), on_stone(t, 1., 10)], look=dict(at=eyes, weight=.98, live=.5, tilt=.07+.03*np.sin(2*pi*t/10), smooth=4))


def shifted(finger, palm, finger_, palm_, w):
    """From one attitude of a hand to another, round and not through."""
    def frame(f, p):
        f = unit(f)
        p = unit(p-dot(p, f)[:, None]*f)
        return np.stack([f, p, np.cross(f, p)], -1)
    r = partway(frame(finger, palm), frame(finger_, palm_), w)
    return r[..., 0], r[..., 1]


def posed(t, *keys, side=-1, touch='palm', **k):
    """A hand through several attitudes: (when, place, fingers, palm, curl). It passes through them without stopping."""
    T = [q[0] for q in keys]
    run = lambda i: np.stack([curve(t, *[(a, float(q[i][j])) for a, q in zip(T, keys)]) for j in range(3)], -1)
    return {**dict(side=side, weight=1., at=run(1), finger=unit(run(2)), palm=unit(run(3)), touch=touch, curl=np.clip(curve(t, *[(q[0], q[4]) for q in keys]), 0, 1), reach=None, elbow=[.45, .45, -.7]), **k}


FLICKS = 1.28


@cache
def try_():
    """Once, as they did it: up from her knee, and out of the wrist, as if something were on it. She looks at it."""
    t = clock(4.5)
    a, feet = sits(t, 14, 4.9, .3, 233, .24)
    up_ = gate(.15, .95, 1.6, 2.6, t)
    turning_to(a, 1.10-.30*ease(.3, 1.2, t)+.10*ease(3.2, 4.2, t), YOURS)
    a.bow(.075-.05*up_, hips=.35, to=.5)
    props_herself(a, 1-ease(2.6, 3.7, t))
    q = FLICKS
    lift = posed(t, (0, KNEE, aim(.42, .90, .0), Z, .13), (.55, spot(.36, .05, .30), aim(.50, .70, .35), aim(-.35, .35, .80), .34), (q-.28, spot(.36, .01, .39), aim(.30, .72, .55), aim(-.75, .50, .25), .52), (q-.10, spot(.385, -.03, .395), aim(.62, .58, .30), aim(-.60, .70, -.15), .46),
                 (q+.05, spot(.41, -.075, .375), aim(.90, .02, -.10), aim(-.25, .45, -.86), .10), (q+.16, spot(.415, -.09, .355), aim(.92, -.20, -.28), aim(-.35, .20, -.90), .02), (q+.45, spot(.40, -.07, .335), aim(.90, .0, -.06), aim(-.20, .60, -.70), .14),
                 (2.45, spot(.35, .0, .315), aim(.72, .60, .18), aim(-.50, .15, .84), .16), (3.2, spot(.345, .0, .310), aim(.72, .60, .16), aim(-.48, .12, .86), .14), (4.6, spot(.30, .0, .20), aim(.78, .55, .0), aim(-.30, .12, .94), .26))
    lift['weight'] = gate(-1, -.5, 3.45, 4.3, t)
    rest = in_lap(t)
    rest[0]['weight'], rest[1]['weight'] = ease(3.35, 4.25, t), ease(3.0, 4.1, t)
    eyes = glance(t, (0, PALM), (.75, spot(.36, .02, .36), .5), (2.3, spot(.36, .02, .33), .4), (4.1, BESIDE, .7))
    f = settled(a, feet, hands=[*rest, on_stone(t, 1-ease(2.8, 3.7, t), 14), lift], look=dict(at=eyes, weight=.98, live=.5, tilt=.05+0*t, smooth=3))
    return f.after(watch(), .3, 0).into(hears(), .4)


SHOWN = np.array([-10.72, -.98, 1.50])


@cache
def shows():
    """For them to read. She holds it out with the hand it is in."""
    n, t = loop(12)
    a, feet = sits(t, 12, 5.0, .5, 235, .24)
    turning_to(a, 1.02+0*t, YOURS)
    a.bow(.05, hips=.35, to=.8)
    fidgets(a, t, 12, 236, .6)
    p = 2*pi*t/12
    toward = unit(BESIDE-SHOWN)
    top = aim(.42, -.05, .90)
    top = unit(top-toward*(top@toward))
    right = phone_goal(t, SHOWN-toward*.012-top*.03+np.outer(.003*np.sin(p+1), F)+np.outer(.003*np.sin(2*p), Z), top, toward, steer=1., elbow=[-.5, .5, -.9])
    eyes = glance(t, (0, BESIDE), (3.2, SHOWN, .6), (5.4, BESIDE, .6), (9.0, SHOWN, .6), (11.6, BESIDE, .6))
    return settled(a, feet, wrap=True, still=True, hands=[right, helping(t)], look=dict(at=eyes, weight=.98, live=.5, tilt=.05+0*t, smooth=4))


OUT_AT = spot(.315, .165, .335)         # the phone between the two of them, flat
OUT_F, OUT_P = aim(.62, .74, .16), aim(-.12, .10, 1.)


def between(t, period=12.):
    p = 2*pi*np.asarray(t, float)/period
    return phone_goal(t, OUT_AT+np.outer(.003*np.sin(p+1), F)+np.outer(.004*np.sin(2*p), Z), OUT_F, OUT_P, elbow=[.2, .3, -.9])


def helping(t, w=1., period=12.):
    """The left hand on her thigh meanwhile."""
    p = 2*pi*np.asarray(t, float)/period
    n = len(p)
    return dict(side=1, weight=w, at=spot(.235, .115, .195)+np.outer(.002*np.sin(p), F), finger=full(aim(.78, -.60, -.10), n), palm=full(aim(.05, -.05, -1.), n), touch='palm', curl=.22+.03*np.sin(p), reach=None, elbow=[.75, .3, -.6])


def tapping(t, right, strokes):
    """The left forefinger over the screen: (when, across, along). It dips at each of them."""
    ahead, side, up = sides(right)
    keys = [*strokes, (strokes[-1][0]+4, *strokes[-1][1:])]
    x, y = (curve(t, *[(k[0]-.03, k[i]) for k in keys]) if len(keys) > 2 else np.full(len(t), keys[0][i]) for i in (1, 2))
    dip = np.zeros(len(t))
    for k in strokes:
        dip = np.maximum(dip, gate(k[0]-.10, k[0]-.005, k[0]+.04, k[0]+.15, t))
    pad = right['at']+ahead*(.018+y)[:, None]+side*x[:, None]+up*(.034+.018*(1-dip))[:, None]
    finger, palm_ = unit(side*-.76+ahead*.46-up*.20), -up*.95-side*.20
    return dict(side=1, weight=1., at=pointing(pad, finger, palm_), finger=finger, palm=palm_, touch='wrist', curl=.45+.05*dip, reach=None, elbow=[.8, .3, -.6])


@cache
def dial():
    """She finds the name, touches it, and holds it out between them."""
    t = clock(3.5)
    n = len(t)
    a, feet = sits(t, 14, 4.8, .4, 237, .26)
    out = ease(1.95, 2.95, t)
    turning_to(a, .30+.35*out, YOURS)
    a.bow(.05-.03*out, hips=.3)
    low, far = lap(t, 14), between(t)
    # A little higher while she reads the names.
    lift = gate(.1, .7, 1.8, 2.4, t)
    low['at'] = low['at']+np.outer(.022*lift, Z)+np.outer(.012*lift, F)
    k = out[:, None]
    right = phone_goal(t, mix(low['at'], far['at'], k)+Z*(.10*k*(1-k)), mix(low['finger'], far['finger'], k), mix(low['palm'], far['palm'], k), elbow=mix(np.tile([.45, .25, -.9], (n, 1)), np.tile([.2, .3, -.9], (n, 1)), k))
    tap = tapping(t, right, [(.80, .012, .034), (1.18, .010, .020), (1.70, -.004, .012)])
    tap['weight'] = gate(.05, .62, 1.80, 2.35, t)
    eyes = glance(t, (0, low['at'][20]+Z*.03), (2.75, OUT_AT+Z*.03, .7))
    return settled(a, feet, hands=[helping(t, ease(1.95, 2.8, t)), cradle(t, low, 1-ease(.0, .5, t), 14), right, tap], look=dict(at=eyes, weight=.98, live=.45, tilt=.03+0*t, smooth=3)).after(beside(), .3, 0).into(waits(), .5)


@cache
def waits():
    """It rings. At it, at the lake, at whoever sits there."""
    n, t = loop(12)
    a, feet = sits(t, 12, 5.0, .55, 239, .23)
    you = gate(7.0, 7.8, 9.6, 10.5, t)
    lake = gate(2.9, 3.9, 5.9, 6.9, t)
    turning_to(a, .65+.35*you-.30*lake, YOURS)
    a.bow(.025*(1-lake), hips=.3)
    fidgets(a, t, 12, 240, .8)
    glass = OUT_AT+Z*.03
    eyes = glance(t, (0, glass), (3.7, LAKE, .8), (6.6, glass, .7), (7.8, BESIDE, .6), (10.3, glass, .7), (11.9, glass))
    return settled(a, feet, wrap=True, still=True, hands=[between(t), helping(t)], look=dict(at=eyes, weight=.98, live=.6, tilt=.04*np.sin(2*pi*t/12+1), smooth=4))


MOUTH = spot(.330, .075, .415)
MOUTH_F, MOUTH_P = aim(.78, .52, .28), aim(-.34, -.02, .94)


@cache
def speaks():
    """To a machine. It is nearer to her mouth now, and she looks at the lake to find the words."""
    n, t = loop(14)
    p = 2*pi*t/14
    a, feet = sits(t, 14, 5.1, .55, 241, .21, breath=.024)
    lake = gate(2.0, 2.9, 6.2, 7.2, t)+gate(9.2, 10.1, 12.2, 13.2, t)
    turning_to(a, .52-.42*lake, YOURS)
    a.bow(.045-.03*lake+.012*restless(t, 14, 243, (3, 5, 7)), hips=.3)
    fidgets(a, t, 14, 242, .8)
    right = phone_goal(t, MOUTH+np.outer(.004*np.sin(p+1), F)+np.outer(.006*np.sin(3*p), Z), MOUTH_F, MOUTH_P, elbow=[.35, .3, -.9])
    glass = MOUTH+Z*.03
    nods = .035*(gate(3.0, 3.15, 3.2, 3.5, t)+gate(5.0, 5.15, 5.2, 5.5, t)+gate(10.8, 10.95, 11.0, 11.3, t))
    eyes = glance(t, (0, glass), (2.8, (-3.5, 9., .4), .8), (5.2, LAKE, .5), (7.0, glass, .7), (9.9, (-3.5, 9., .4), .7), (13.0, glass, .7), (13.9, glass))
    return settled(a, feet, wrap=True, still=True, hands=[right, helping(t, 1., 14)], look=dict(at=eyes, weight=.98, live=.65, down=nods, tilt=.04*np.sin(p+1), smooth=4))


@cache
def hangsup():
    """A touch, and it goes down into her lap."""
    t = clock(2.5)
    a, feet = sits(t, 16, 4.9, .4, 245, .22)
    down = ease(.80, 1.75, t)
    turning_to(a, .5*(1-down)+.05, YOURS)
    a.bow(.045*(1-down)+.02, hips=.3)
    low = lap(t, 16)
    k = down[:, None]
    right = phone_goal(t, mix(full(MOUTH-Z*.03, len(t)), low['at'], k), mix(full(MOUTH_F, len(t)), low['finger'], k), mix(full(MOUTH_P, len(t)), low['palm'], k), elbow=[.42, .27, -.9])
    tap = tapping(t, right, [(.60, .0, .004)])
    tap['weight'] = gate(.0, .50, .72, 1.25, t)
    eyes = glance(t, (0, MOUTH+Z*.03), (1.0, LAP+Z*.05, .6), (2.4, FAR, .8))
    return settled(a, feet, hands=[helping(t, 1-ease(.0, .35, t)), cradle(t, low, ease(.95, 1.8, t), 16), right, tap], look=dict(at=eyes, weight=.98, live=.5, smooth=3)).after(speaks(), .3, 0).into(after(), .5)


@cache
def after():
    """A person looking at a lake."""
    n, t = loop(16)
    a, feet = sits(t, 16, 5.0, .7, 247, .20, breath=.024)
    down = gate(8.6, 9.6, 10.8, 12.0, t)
    turning_to(a, .05-.12*gate(3.0, 4.6, 6.4, 8.0, t), YOURS)
    a.bow(.02+.05*down, hips=.3)
    fidgets(a, t, 16, 248)
    right = lap(t, 16)
    eyes = glance(t, (0, FAR), (4.4, PIER+[0, 4, 0], 1.2), (7.4, (-9., 14., .2), 1.1), (9.6, right['at'][0]+Z*.03, .9), (11.9, FAR+[-1.5, 2, .3], 1.0), (15.4, FAR, .8))
    return settled(a, feet, wrap=True, still=True, hands=[right, cradle(t, right, 1., 16)], look=dict(at=eyes, weight=.98, live=.7, tilt=.035*np.sin(2*pi*t/16+1), smooth=5))


@cache
def over_():
    return laying(clock(4), after(), 1.15, 2.12, .85, 3.35, 249)


def over():
    return over_()[0]


@cache
def asks():
    """Would you read what he wrote?"""
    n, t = loop(12)
    a, feet = sits(t, 12, 4.9, .55, 251, .24)
    down = gate(5.2, 6.0, 7.4, 8.4, t)
    turning_to(a, 1.0-.12*down, YOURS)
    a.bow(.02+.04*down, hips=.35, to=.7)
    fidgets(a, t, 12, 252, .8)
    one, two = BESIDE+aim(.030, .0, -.008), BESIDE+aim(-.032, .0, -.005)
    eyes = glance(t, (0, one), (2.8, two, .2), (5.9, LYING, .65), (8.3, one, .7), (10.6, two, .2), (11.8, one, .2))
    return settled(a, feet, wrap=True, still=True, hands=in_lap(t), look=dict(at=eyes, weight=.98, live=.55, tilt=.05+.03*np.sin(2*pi*t/12), smooth=4))


# ---------------------------------------------------------------- Elin on foot

HER, COMES, ROUND_, GOES = W(-.72, .86), W(-2.70, 1.10), W(-1.70, 1.62), W(-2.88, -.10)
AT_HATCH = facing(.50, -1.)             # half to Maj, half to whoever stands beside her
ELIN_EYE = 1.52
MAJ_AT = yard(.10, -.50, .20+1.46)
up = lambda xy, h: np.array([*np.asarray(xy, float)[:2], float(ground(*np.asarray(xy, float)[:2]))+h])


@cache
def counter():
    """Beside them at the hatch. At Maj, at what lies there, at the one she came with."""
    her = Actor('elin')
    n, t = loop(14)
    a = standing(her, t, HER, AT_HATCH, '137_28', swinging(t, 14, 27.8, 1.1, 261), 3.6, 1.0)
    a.breathe(t, .018, 4/14)
    turned_to(a, gate(8.6, 9.4, 11.2, 12.2, t), deg(24))
    a.bow(.05*gate(4.2, 5.0, 6.4, 7.4, t), hips=.3)
    see = glance(t, (0, MAJ_AT), (4.9, yard(.05, .15, 1.03), .7), (7.2, MAJ_AT, .7), (9.3, AT_COUNTER, .7), (12.1, MAJ_AT, .7), (13.9, MAJ_AT))
    return settles(a, ground, still=True, wrap=True, look=dict(at=see, weight=.88, tilt=.05*np.sin(2*pi*t/14)))


@cache
def peer():
    """She leans in to see what is there."""
    her = Actor('elin')
    n, t = loop(12)
    a = standing(her, t, HER, AT_HATCH, '137_28', swinging(t, 12, 27.8, .8, 263), 3.6, 1.0)
    a.breathe(t, .018, .25)
    turned_to(a, 1+0*t, deg(14))
    a.bow(.30+.03*restless(t, 12, 264, (1, 2, 3)), hips=.5, to=.35)
    what = yard(.10, .25, 1.25)
    see = glance(t, (0, what), (3.0, what+[.03, .02, 0], .3), (6.4, AT_COUNTER, .6), (8.4, what, .6), (11.8, what))
    rest = dict(side=1, weight=1., at=full(yard(-.50, .40, 1.026), n), finger=full(way(facing(.15, -1.)), n), palm=full(-Z, n), touch='palm', curl=.10, reach=.96, elbow=[.6, .4, -.5])
    return settles(a, ground, still=True, wrap=True, hands=[rest], look=dict(at=see, weight=.90, tilt=.06+0*t))


@cache
def come():
    """Round by the bin to the hatch, a step behind them."""
    her = Actor('elin')
    t = clock(5)
    route = Route(COMES, ROUND_, HER)
    first = float(route.at(0.)[1])
    a = walks(her, t, route, .0, 3.9, 'steady', first, AT_HATCH, before=her.waiting(t, COMES, first, 3.4), after=her.waiting(t, HER, AT_HATCH, 3.6), lead=.3, trail=.8)
    see = regard(t, a, ELIN_EYE, (0, yard(-1.2, 1.4, 1.2)), (2.2, yard(.0, .0, 1.4), .7), (3.6, MAJ_AT, .7))
    return settles(a, ground, look=dict(at=see, weight=.84), pins=feet_of(t, None, counter())).into(counter(), .8)


@cache
def leave():
    """Back the way they came."""
    her = Actor('elin')
    t = clock(5)
    route = Route(HER, ROUND_, COMES, GOES)
    last = float(route.at(route.length)[1])
    a = walks(her, t, route, .35, 5.0, 'steady', AT_HATCH, last, before=her.waiting(t, HER, AT_HATCH, 3.6), after=her.waiting(t, GOES, last, 3.4), lead=.9, trail=.2)
    see = regard(t, a, ELIN_EYE, (0, MAJ_AT), (1.4, yard(-2.4, 1.6, 1.0), .9), (4.2, np.r_[SEAT, 1.2], .8))
    return settles(a, ground, look=dict(at=see, weight=.84), pins=feet_of(t, counter())).after(counter(), .5, 0)


# ---------------------------------------------------------------- Maj

STANDS, OUTWARDS = np.array([.10, -.60]), facing(0., 1.)
NEARER = np.array([.10, -.52])          # where her feet are while she leans
BOARD = 1.026                           # the top of the counter above the yard, and a hand's skin over it
SHE = up(HER, ELIN_EYE)
out_, right_ = way(facing(0., 1.)), way(facing(1., 0.))       # out through the hatch, and to Maj's right
q = lambda d, l, z: out_*d-right_*l+Z*z                        # a direction: out, to her left, up


def edges(t, w=1., period=14.):
    """Both hands on the edge of the counter."""
    p = 2*pi*np.asarray(t, float)/period
    n = len(p)
    return [dict(side=s, weight=w, at=yard(.10-s*.245, -.165, BOARD)+np.outer(.002*np.sin(p+s), out_), finger=unit(full(q(.93, -.34*s, -.02), n)), palm=full(-Z, n), touch='palm', curl=.12+.02*np.sin(p), reach=.97, face=0, elbow=[.8, .5, -.4]) for s in (-1, 1)]


@cache
def leans():
    """There. Her hands on the edge of the counter."""
    n, t = loop(14)
    her, a = maj_stands(t, STANDS, OUTWARDS, '137_28', swinging(t, 14, 27.8, 1.0, 271), 3.4)
    a.breathe(t, .018, 4/14)
    turned_to(a, gate(5.4, 6.3, 9.0, 10.0, t), deg(22), .12)
    a.bow(.13, hips=.6)
    see = glance(t, (0, AT_COUNTER), (3.0, AT_COUNTER+[.03, 0, -.01], .2), (6.2, SHE, .6), (9.8, AT_COUNTER, .7), (13.9, AT_COUNTER))
    return settles(a, ground, still=True, wrap=True, hands=edges(t), counter=.10, look=dict(at=see, weight=.90, tilt=.05*np.sin(2*pi*t/14)))


@cache
def greets():
    """She leaves the box and comes to the counter."""
    t = clock(3)
    xy = W(*np.moveaxis(through(t, (.25, PACKS), (1.75, STANDS), sigma=5), -1, 0))
    face = angles(t, (.10, AT_BOX), (.7, AT_BOX+.3), (1.75, OUTWARDS), sigma=5)
    a = shuffles(t, xy, face, first=1)
    see = regard(t, a, MAJ_EYE, (0, yard(-.62, -.24, 1.1)), (.75, AT_COUNTER, .6))
    pack = maj_pack()
    return settles(a, ground, hands=[dict(g, weight=ease(1.35, 2.4, t)) for g in edges(t)], look=dict(at=see, weight=.88), pins=feet_of(t, pack, leans()), counter=.10).after(pack, .5, 0).into(leans(), .8)


@cache
def recalls():
    """The pier behind them. She counts something off on the counter with one finger."""
    t = clock(5)
    n = len(t)
    her, a = maj_stands(t, STANDS, OUTWARDS, '137_28', 27.8+.25*t, 3.4)
    a.breathe(t, .018, .2)
    away = gate(.25, 1.1, 3.4, 4.3, t)
    turned_to(a, away, deg(30), .12)
    a.bow(.13-.03*away, hips=.6)
    dip = np.zeros(n)
    for k in (1.55, 2.15, 2.75):
        dip = np.maximum(dip, gate(k-.14, k-.01, k+.05, k+.22, t))
    x = curve(t, (0, .0), (1.4, .0), (2.0, .045), (2.6, .09), (5, .09))
    hands_ = edges(t)
    count = dict(hands_[0], at=yard(.385-x, np.full(n, -.02), BOARD+.030)+Z*(.018*(1-dip))[:, None], finger=unit(full(q(.85, .15, -.42), n)), palm=unit(full(q(-.40, 0, -.86), n)), curl=.34, weight=gate(.7, 1.4, 3.1, 4.1, t))
    hands_[0] = dict(hands_[0], weight=1-gate(.6, 1.2, 3.2, 4.2, t))
    see = glance(t, (0, AT_COUNTER), (1.0, (0., 6., .8), .8), (2.3, yard(.34, .02, 1.02), .5), (3.1, (1.2, 9., .6), .6), (4.2, AT_COUNTER, .7))
    return settles(a, ground, still=True, hands=[*hands_, count], counter=.10, look=dict(at=see, weight=.90, tilt=.05*away), pins=feet_of(t, leans())).after(leans(), .4, 0).into(leans(), .5)


POUCH = [.095, -.292, .915]            # her hand in the pocket of the apron, on her body as it is modelled
GIVES = yard(.20, .04, 1.34)            # where the player takes the phone
GIVE_F, GIVE_P = q(-.20, .22, .95), q(.93, .10, .24)    # its top up and the glass to them
OUT_OF, GIVEN = 1.05, 4.60              # it is out of the pocket, and the player has it


def pouch(t, w):
    return dict(side=-1, weight=w, frame='pelvis', at=np.tile(POUCH, (len(t), 1)), finger=[-.30, .16, -.94], palm=[-.12, .97, .20], touch='palm', curl=.22, reach=None, elbow=[1.2, .5, -.2])


def in_fist(f):
    """The phone in Maj's right hand: its back on her fingers, the glass out of the palm."""
    A = f.actor
    r = f.turn('hand_r')
    a, p, c = (mul(r, unit(A.J[k+'_r'])) for k in ('ahead', 'palm', 'across'))
    p = unit(p-dot(p, a)[:, None]*a)
    return f.at('hand_r')+(a*.105+c*.010+p*.034)*A.hand, np.stack([np.cross(a, p), a, p], -1)


@cache
def phone_():
    """Out of her apron, at arm's length until she has found them, round, and across the counter."""
    t = clock(5)
    her, a = maj_stands(t, STANDS, OUTWARDS, '137_28', 27.8+.25*t, 3.4)
    a.breathe(t, .018, .2)
    give = ease(3.35, 4.40, t)
    look_ = gate(1.1, 1.8, 3.1, 3.7, t)
    a.bow(.03+.05*gate(.0, .5, .8, 1.3, t)-.05*look_+.08*give, hips=.5)
    read = yard(.15, -.22, 1.26)
    arm = posed(t, (OUT_OF-.35, yard(.21, -.37, .97), q(.12, .30, -.90), q(-.95, .10, .05), .28), (OUT_OF+.05, yard(.20, -.30, 1.06), q(.55, .60, .15), q(-.80, .30, .35), .22), (1.9, read, q(.45, .28, .85), q(-.86, .10, .48), .20), (3.2, read+Z*.005, q(.45, .28, .85), q(-.86, .10, .48), .20),
                (3.75, yard(.19, -.12, 1.30), q(.10, .10, .98), q(-.08, .97, .16), .18), (4.35, GIVES, GIVE_F, GIVE_P, .16), (4.62, GIVES, GIVE_F, GIVE_P, .14), (5.2, GIVES, GIVE_F, GIVE_P, .04), reach=.97, elbow=[.45, .4, -.9])
    arm['weight'] = ease(OUT_OF-.25, OUT_OF+.25, t)
    first, left = edges(t)
    # Over the edge of the counter, not through it.
    first['weight'], first['at'] = 1-ease(.75, .95, t), first['at']+Z*(.10*ease(.0, .40, t))[:, None]
    see = glance(t, (0, AT_COUNTER), (.55, yard(.22, -.36, 1.0), .5), (1.7, read+Z*.03, .6), (3.95, AT_COUNTER, .6))
    return settles(a, ground, still=True, hands=[left, first, pouch(t, gate(.1, .75, OUT_OF-.2, OUT_OF+.2, t)), arm], counter=.10, look=dict(at=see, weight=.90, down=-.05*look_), pins=feet_of(t, leans())).after(leans(), .35, 0)


@cache
def watches():
    """On both hands, far apart. At what is done there, and at the two of them."""
    n, t = loop(14)
    p = 2*pi*t/14
    her, a = maj_stands(t, NEARER, OUTWARDS, '137_28', swinging(t, 14, 27.8, .8, 273), 3.4)
    a.breathe(t, .018, 4/14)
    turned_to(a, gate(6.0, 6.8, 8.6, 9.6, t), deg(16), .10)
    a.bow(.30, hips=.70)
    # Wide apart on the edge, clear of everything that lies there and of whoever leans over it.
    hands_ = [dict(g, at=yard(.10-s*(.335 if s < 0 else .375), -.135, BOARD)+np.outer(.002*np.sin(p+s), out_), finger=unit(full(q(.80, .60*s, 0), n)), elbow=[1.2, .3, -.3]) for s, g in zip((-1, 1), edges(t))]
    what = yard(.10, .22, 1.05)
    see = glance(t, (0, what), (3.2, AT_COUNTER, .6), (5.0, what, .6), (6.8, SHE, .6), (9.4, what, .7), (13.9, what))
    return settles(a, ground, still=True, wrap=True, hands=hands_, counter=.08, look=dict(at=see, weight=.92, tilt=.05*np.sin(p)))


# The tin and its lid, where places.py says that they lie in the end.
TIN_DOWN, LID_AT = (np.array(THERE['things'][k]['at']) for k in ('tin', 'lid'))
ALONG_IT = math.atan2(right_[1], right_[0])                    # the turn of what stands square on the counter
TIN_TURN, LID_TURN = (THERE['things'][k]['turn'] for k in ('tin', 'lid'))


@cache
def tin_():
    """Under the counter, up with it, the lid off and on its back, everything out over it, a knock, and down."""
    t = clock(9)
    n = len(t)
    her, a = maj_stands(t, STANDS, OUTWARDS, '137_28', 27.8+.2*t, 3.4)
    a.breathe(t, .016, 2/9)
    # Down on her haunches, or her head would go through the counter. Nobody sees her legs.
    below = gate(.10, 1.20, 1.55, 2.75, t)
    a.over(her.clip('77_08', 2.6+.5*np.clip(t, 0, 3)/3).stand(W(.10, -.70), OUTWARDS), below, legs=below, pelvis=below)
    reaching = gate(4.0, 4.8, 8.2, 8.9, t)
    a.root[:, :2] += np.outer(.15*reaching, out_[:2])
    turned_to(a, gate(7.1, 7.9, 8.2, 8.8, t), deg(-20), .12)
    a.bow(.06*(1-below)+.10*reaching, hips=.7)
    k = lambda *x: ease(*x, t)[:, None]
    chest, deep, tray = yard(.12, -.20, 1.235), yard(.14, -.36, .66), LID_AT+Z*.135+right_*.045-out_*.01
    # The tin lies in the right hand from below. The left one is on the lid.
    at = mix(mix(full(deep, n), chest, k(1.70, 2.80)), tray, k(5.10, 5.80))
    at = mix(at, yard(.30, .10, 1.021+.105), k(6.80, 7.10))-Z*(.040*gate(7.06, 7.19, 7.21, 7.42, t))[:, None]
    at = mix(at, TIN_DOWN, k(7.50, 8.35))+Z*(.03*gate(7.45, 7.9, 7.95, 8.35, t))[:, None]
    tilt = 2.05*ease(5.70, 6.20, t)-.95*ease(6.72, 7.05, t)-1.10*ease(7.32, 7.95, t)+.22*np.sin(2*pi*3.2*(t-6.2))*gate(6.1, 6.3, 6.6, 6.8, t)
    level = about(right_, .10*gate(2.4, 2.9, 5.2, 5.7, t))
    r = about(out_, -tilt)@level@yaw(mix(np.full(n, ALONG_IT), TIN_TURN, ease(7.4, 8.2, t)))
    # When the tin stands, the hand slides off it and goes back to the edge of the counter. The body rises with it.
    edge = edges(t)
    home = ease(8.36, 8.98, t)
    # Before that it has come from below the tin to the side of it, or it would be under it on the counter.
    beside_ = ease(7.55, 8.25, t)
    fingers, inside = shifted(mul(r, unit(np.array([-.66, .72, -.05]))), mul(r, unit(np.array([-.30, 0, .95]))), full(q(.80, .32, -.42), n), full(q(-.10, .90, -.35), n), beside_)
    fingers, inside = shifted(fingers, inside, edge[0]['finger'], edge[0]['palm'], ease(8.40, 8.90, t))
    where = at+mul(r, np.array([.016, .0, -.017]))*(1-beside_)[:, None]+(right_*.044-out_*.012+Z*.034)*beside_[:, None]
    right = dict(side=-1, weight=ease(1.0, 1.7, t), at=mix(where, edge[0]['at'], home[:, None])+Z*(.035*gate(8.38, 8.60, 8.66, 8.95, t))[:, None], finger=fingers, palm=inside, touch='palm', curl=.24-.12*home, reach=.99, elbow=[.6, .4, -.8])
    shut = at+mul(r, np.array([0, 0, .031]))
    lid = mix(shut, chest+q(.04, .17, .05), k(3.72, 4.05))
    lid = mix(lid, LID_AT, k(4.10, 4.98))+Z*(.05*gate(4.1, 4.5, 4.55, 5.0, t))[:, None]
    # On the tin its hollow side is down. It is turned over on the way.
    turned_ = ease(3.95, 4.80, t)
    r_lid = about(out_, pi*(1-turned_))@level@yaw(mix(np.full(n, ALONG_IT), LID_TURN, turned_))
    over = posed(t, (2., Z*0, q(.60, -.70, -.10), q(.0, -.20, -.97), 0), (3.9, Z*0, q(.60, -.70, -.10), q(.0, -.20, -.97), 0), (4.4, Z*0, q(.85, -.25, -.40), q(-.05, -1., .0), 0), (4.9, Z*0, q(.80, -.45, -.30), q(-.10, -.75, .55), 0), (9., Z*0, q(.80, -.45, -.30), q(-.10, -.75, .55), 0))
    away = ease(5.02, 5.25, t)
    left = dict(side=1, weight=gate(2.5, 3.35, 5.05, 5.75, t), at=lid+q(.0, .055, .012)+Z*(.05*away)[:, None], finger=over['finger'], palm=over['palm'], touch='grip', curl=.50-.30*away, reach=.97, elbow=[.6, .4, -.8])
    see = glance(t, (0, AT_COUNTER), (.7, deep, .6), (2.6, chest, .5), (3.3, AT_COUNTER, .5), (3.9, chest, .4), (4.7, LID_AT, .5), (7.3, at[round(7.2*RATE)], .4), (8.8, AT_COUNTER, .6))
    hands_ = [dict(edge[0], weight=1-ease(.1, .8, t)), dict(edge[1], weight=np.maximum(1-ease(.2, .9, t), ease(5.6, 6.4, t))), right, left]
    f = settles(a, ground, still=True, hands=hands_, counter=.10, look=dict(at=see, weight=.90), pins=feet_of(t, leans())).after(leans(), .35, 0)
    return f, (at, r), (lid, r_lid)


def tin():
    return tin_()[0]


@cache
def takes():
    """Back into her apron with it."""
    t = clock(3)
    her, a = maj_stands(t, STANDS, OUTWARDS, '137_28', 27.8+.25*t, 3.4)
    a.breathe(t, .018, 1/3.)
    a.bow(.05+.06*gate(.0, .55, .80, 1.6, t), hips=.5)
    arm = posed(t, (0, yard(.24, -.04, 1.20), q(.30, .20, .85), q(.80, .35, -.20), .06), (.60, GIVES, GIVE_F, GIVE_P, .04), (.80, GIVES-out_*.01, GIVE_F, GIVE_P, .18), (1.40, yard(.21, -.24, 1.18), q(.45, .55, .55), q(-.35, .85, .25), .24), (2.05, yard(.21, -.37, .97), q(.12, .30, -.90), q(-.95, .10, .05), .28))
    arm['weight'] = gate(.0, .5, 1.75, 2.15, t)
    see = glance(t, (0, AT_COUNTER), (.55, GIVES, .4), (1.5, AT_COUNTER, .6))
    first, left = edges(t)
    first['weight'], first['at'] = ease(1.0, 1.5, t), first['at']+Z*(.10*(1-ease(2.5, 2.95, t)))[:, None]
    return settles(a, ground, still=True, hands=[first, left, pouch(t, gate(1.75, 2.1, 2.25, 2.75, t)), arm], counter=.10, look=dict(at=see, weight=.90), pins=feet_of(t, leans(), leans())).into(leans(), .4)


@cache
def bye():
    """Say hello from me. A nod at the pier, and back to the box."""
    t = clock(6)
    xy = W(*np.moveaxis(through(t, (2.6, STANDS), (4.4, PACKS), sigma=5), -1, 0))
    face = angles(t, (2.5, OUTWARDS), (4.4, near(AT_BOX, OUTWARDS)), sigma=5)
    a = shuffles(t, xy, face, first=-1)
    turned_to(a, gate(.6, 1.3, 2.2, 2.9, t), deg(20), .12)
    see = regard(t, a, MAJ_EYE, (0, AT_COUNTER), (1.2, (0., 6., .8), .7), (2.4, AT_COUNTER, .5), (3.9, yard(-.62, -.24, 1.1), .9))
    pack = maj_pack()
    return settles(a, ground, hands=[dict(g, weight=1-ease(2.0, 2.8, t)) for g in edges(t)], counter=.10, look=dict(at=see, weight=.88, down=.13*gate(1.45, 1.70, 1.75, 2.15, t)), pins=feet_of(t, leans(), pack)).after(leans(), .5, 0).into(pack, .9)


# ---------------------------------------------------------------- the player

ASIDE_ = .74                            # how far to Elin's left they sit. They lean over to her with the head
MINE = lambda ahead_, left, up_: spot(ahead_, ASIDE_+np.asarray(left, float), up_)      # from the player's own seat


RECLINE, LEANING, AWAY = -1.1, -.20, .0  # how far back, how far to the side, and where the knees go: nothing of them may hide the phone on the stone


def mine(t, period, seed, *goals):
    """The same wall, beside her. Only the thighs and the right arm are ever drawn."""
    me = Actor('you')
    n = len(t)
    p = 2*pi*t/period
    a = me.clip('22_03', swinging(t, period, 5.0, .3, seed))
    a.place(np.tile(SEAT+F[:2]*.045+L[:2]*ASIDE_, (n, 1)), FACE+.3*(a.face-a.face.mean()))
    a.bow(RECLINE+0*t, hips=.55)
    a.turn('spine+', about(F, LEANING+0*t))
    a.breathe(t, .014, .25)
    a.free[:] = 1
    feet = []
    for s in (-1, 1):
        a.hold[s][:] = False
        k = .05-.04*s+.02*np.sin(p+1.3*s)
        hip = np.r_[SEAT+F[:2]*.045+L[:2]*ASIDE_, TOP+HIP]+L*s*.094
        knee = hip+aim(.372, .055*s+AWAY+.006*np.sin(p+s), -.030)*(me.thigh/np.linalg.norm([.372, .055*s+AWAY, .030]))
        shin = unit(aim(-np.sin(k), .03*s, -np.cos(k)))
        toes = unit(aim(.80, .16*s, -.50+0*t))
        sole = axes(toes, -shin+aim(.3, 0, 0))@axes(np.array([0, -1., 0]), np.array([0, 0, 1.])).T
        feet.append(dict(side=s, at=knee+shin*me.shin*.998, sole=sole, part='ankle', knee=aim(.6, .08*s, .8)))
    left = dict(side=1, weight=1., at=full(MINE(.26, .12, LIES[1][0]), n), finger=full(aim(.9, -.35, LIES[1][1]), n), palm=full(aim(LIES[1][1], LIES[1][3], -1.), n), touch='palm', curl=LIES[1][2], reach=None, elbow=[.7, .3, -.6])
    return a, feet, [left, *goals]


HAND_F, HAND_P = aim(.80, -.28, .10), aim(-.24, .22, .92)      # the player's open hand: where its fingers and its palm point


OFFERS, RESTS = [.45, .35, -.8], [-.3, 1., -.3]     # the way of the elbow: from their own right when the hand is held out, back along the side at rest

# How each hand lies on its thigh: the height above the wall, how the fingers rise, how they bend, how the palm turns.
LIES = {-1: (.209, -.03, -.42, .1), 1: (.216, -.10, -.38, .02)}


def offered(t, period=8.):
    """It is not quite still."""
    p = 2*pi*np.asarray(t, float)/period
    r = restless(t, period, 281, (2, 3, 5))
    return dict(side=-1, weight=1., at=PALM+np.outer(.0025*np.sin(p+1)+.001*r, F)+np.outer(.0030*np.sin(2*p)+.0012*r, Z)+np.outer(.0015*np.sin(3*p+2), L), finger=unit(HAND_F+np.outer(.018*np.sin(p+.7), Z)), palm=unit(HAND_P+np.outer(.03*np.sin(p+2), L)), touch='palm', curl=.20+.025*np.sin(p-.6)+.012*r, reach=None, elbow=OFFERS)


@cache
def you_open():
    n, t = loop(8)
    a, feet, goals = mine(t, 8, 283, offered(t))
    return settled(a, feet, wrap=True, still=True, hands=goals, look=dict(at=PALM, weight=.6))


@cache
def you_flick():
    """Over and out, the fingers last. Forwards and backwards until .7 s, as the finger on the glass goes."""
    t = clock(1.6)
    at = lambda f, l, u: PALM+aim(f, l, u)
    g = posed(t, (0, PALM, HAND_F, HAND_P, .20), (.16, at(-.012, .012, .018), aim(.72, .02, .38), aim(-.52, .36, .74), .40), (.34, at(-.015, .010, .040), aim(.60, .20, .52), aim(-.72, .66, .10), .56), (.48, at(.006, -.028, .040), aim(.82, -.10, .24), aim(-.40, .80, -.36), .48),
              (.60, at(.030, -.075, .018), aim(.86, -.42, -.10), aim(-.22, .36, -.88), .22), (.70, at(.036, -.092, .002), aim(.80, -.54, -.30), aim(-.34, .08, -.92), .03), (.86, at(.030, -.080, .000), aim(.84, -.46, -.16), aim(-.24, .34, -.88), .10), (1.12, at(.008, -.024, .010), aim(.84, -.26, .08), aim(-.40, .74, .36), .26),
              (1.40, at(.0, -.002, .003), aim(.81, -.27, .10), aim(-.25, .26, .90), .23), (1.62, PALM, HAND_F, HAND_P, .20))
    a, feet, goals = mine(t, 8, 283, g)
    return settled(a, feet, hands=goals, look=dict(at=PALM, weight=.6)).after(you_open(), .10, 0).into(you_open(), .25)


@cache
def you_rest():
    n, t = loop(8)
    p = 2*pi*t/8
    g = dict(side=-1, weight=1., at=MINE(.285, -.100, LIES[-1][0])+np.outer(.0015*np.sin(p), F), finger=aim(.95, .22, LIES[-1][1])+np.outer(.004*np.sin(p+1), Z), palm=full(aim(LIES[-1][1], LIES[-1][3], -1.), n), touch='palm', curl=LIES[-1][2]+.015*np.sin(p), reach=None, elbow=RESTS)
    a, feet, goals = mine(t, 8, 285, g)
    return settled(a, feet, wrap=True, still=True, hands=goals, look=dict(at=PALM, weight=.6))


# ---------------------------------------------------------------- the files

ACTS = {'elin.alone': (True, alone), 'elin.beside': (True, beside), 'elin.lay': (False, lay), 'elin.takes': (False, takes_it), 'elin.hears': (True, hears), 'elin.stops': (False, stops), 'elin.wonders': (True, wonders),
        'elin.palm': (False, palm), 'elin.open': (True, open_), 'elin.watch': (True, watch), 'elin.try': (False, try_), 'elin.shows': (True, shows),
        'elin.come': (False, come), 'elin.counter': (True, counter), 'elin.peer': (True, peer), 'elin.leave': (False, leave),
        'elin.dial': (False, dial), 'elin.waits': (True, waits), 'elin.speaks': (True, speaks), 'elin.hangsup': (False, hangsup), 'elin.after': (True, after), 'elin.over': (False, over), 'elin.asks': (True, asks),
        'maj.greets': (False, greets), 'maj.leans': (True, leans), 'maj.recalls': (False, recalls), 'maj.phone': (False, phone_), 'maj.watches': (True, watches), 'maj.tin': (False, tin), 'maj.takes': (False, takes), 'maj.bye': (False, bye),
        'you.open': (True, you_open), 'you.flick': (False, you_flick), 'you.rest': (True, you_rest)}


def carried(f, path, begins, ends):
    """The phone as the part of her right hand has it, and between those seconds on the way of its own."""
    t = np.arange(len(f))/RATE
    p, r = in_hand(f)
    w = gate(begins-.10, begins+.06, ends-.06, ends+.10, t)
    return mix(p, path[0], w[:, None]), partway(r, path[1], w)


def hands():
    """Hands.json: where what is carried is in every picture. `holds` has the seconds between which it is in a hand."""
    out, holds = {}, {}
    for name, act, begins, ends, span in (('elin.lay', lay_, .72, 99., [0., 1.6]), ('elin.over', over_, 1.15, 99., [0., 2.2]), ('elin.takes', takes_, -9., 1.70, [CLOSES, None])):
        f, path = act()
        out[name] = {'phone': rigid(*carried(f, path, begins, ends))}
        holds[name] = {'phone': span}
    f, a, b = tin_()
    out['maj.tin'] = {'tin': rigid(*a), 'lid': rigid(*b)}
    holds['maj.tin'] = {'tin': [1.7, 8.4], 'lid': [1.7, 5.0]}
    for name, act, span in (('maj.phone', phone_, [OUT_OF-.10, GIVEN]), ('maj.takes', takes, [.75, 1.95])):
        out[name] = {'phone': rigid(*in_fist(act()))}
        holds[name] = {'phone': span}
    out['holds'] = holds
    (OUT/'Hands.json').write_text(json.dumps(out))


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
        # What Maj does whenever nobody talks to her is that of the last scene, picture for picture.
        made['maj.pack'] = load(closing.OUT)['maj.pack']
        save(made, OUT, keep=True if broken else set(ACTS) | {'maj.pack'})
        if not broken:
            hands()
    print('%d acts, %.0f s of performance in %.0f s' % (len(made), sum(map(len, made.values()))/RATE, time.time()-start))
    if poor:
        print('look at: '+', '.join(poor))
    if broken:
        raise SystemExit('failed: '+', '.join(broken))


if __name__ == '__main__':
    main([a for a in sys.argv[1:] if a != '--dry'], '--dry' in sys.argv)
