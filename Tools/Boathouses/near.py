"""Nils at the distance of a conversation: Boathouses/Nils.bin, Nils.json and Nils.jpg.

He is made with the scripts in Tools/Near, just as Anders and the police officer are. Nothing of them is
changed: their text is read, given one more person and another folder, and run. What is his alone stands
in the tables here, and dress.py makes his clothes.

    b() { blender -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Boathouses/near.py -- "$@"; }
    b figure                                      # skin, eyes, teeth and expressions
    b groom                                       # hair below the cap. `mask` when only the figure is new
    b fine                                        # brows and lashes
    /usr/bin/python3 Tools/Boathouses/near.py paint
    b dress                                       # the clothes fall
    b sew                                         # seams, pockets, buttons and the check of the shirt
    /usr/bin/python3 Tools/Boathouses/near.py thin
    b hide                                        # the skin that is never seen
    b shade
    /usr/bin/python3 Tools/Boathouses/near.py pack
    b look face three side ... [pose=nils.talk@3] [tag=name]

Between the steps everything lies in work/tmp/boathouses/people/near/nils.
"""
from pathlib import Path
import sys, types

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(here))
NEAR, SCENE, WHO = root/'Tools/Near', 'Boathouses', 'nils'
work = root/'work/tmp/boathouses/people/near'
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]

# ---------------------------------------------------------------- what is his

# What he is seen in, close up.
ACTS = [(SCENE, 'nils.'+a) for a in ('talk', 'tell', 'hold', 'out', 'wait')]
# Maj's nose and her light eyes, in a broader face that has been out of doors.
FACE = {
    'shape': {'face_eye_size_incr': .92, 'face_lips_incr': .24, 'face_jaw_width_incr': -.20},
    'head': {'head-age-incr': .62, 'head-fat-incr': .28, 'head-square': .30, 'head-scale-horiz-decr': .12},
    'forehead': {'forehead-scale-vert-decr': .15, 'forehead-temple-decr': .10},
    'eyebrows': {'eyebrows-trans-up': 1.12, 'eyebrows-angle-down': .72, 'eyebrows-trans-backward': 1.00},
    'neck': {'neck-double-incr': .45},
    'nose': {'nose-volume-incr': .16, 'nose-width3-incr': .20, 'nose-point-width-incr': .14, 'nose-point-down': .12, 'nose-hump-incr': .12},
    'cheek': {'cheek-bones-incr': .35, 'cheek-volume-incr': .22, 'cheek-trans-down': .42, 'cheek-inner-decr': .12},
    'eyes': {'eye-bag-incr': .40, 'eye-bag-out': .35, 'eye-eyefold-down': .30, 'eye-height2-incr': .26, 'eye-corner2-down': .34},
    'mouth': {'mouth-angles-up': .56, 'mouth-laugh-lines-in': .50, 'mouth-upperlip-height-decr': .12, 'mouth-cupidsbow-incr': .10},
    'chin': {'chin-jaw-drop-incr': .40, 'chin-width-incr': .22, 'chin-prominent-incr': .08},
    'ears': {'ear-lobe-incr': .35},
    'expression/units/caucasian': {'eyebrows-left-inner-up': .26, 'eyebrows-right-inner-up': .26}}
ASIDE = {'eyes': {'l-eye-eyefold-down': .12, 'l-eye-height2-decr': .10, 'r-eye-bag-incr': .10}, 'nose': {'nose-trans-out': .10}, 'mouth': {'mouth-trans-in': .07},
         'cheek': {'r-cheek-trans-down': .12, 'r-cheek-volume-incr': .08}, 'head': {'head-angle-out': .12}, 'expression/units/caucasian': {'eyebrows-right-up': .10}}
SWELLS = [((.8640, .0480), 13, .9), ((.9270, .0500), 12, 1.9), ((.9000, .0480), 14, .5), ((.9560, .0060), 13, 1.3)]
HEAVY = -.04
FINE = dict(brow=[(.8224, .0104), (.8214, .0190), (.8208, .0300), (.8218, .0410), (.8264, .0520)], brows=430, white=.58, brow_width=.00020, brow_wide=1.38, brow_long=1.45,
            lashes=(90, 18), lash_width=.00012, lash_long=.72, down=0, seed=64, colours=[(.150, .130, .108), (.440, .418, .385)])
# Trunk and legs are always covered.
BODY = dict(worn=1.25, red=.55, white=(.565, .525, .470), tooth=(.53, .445, .330), triangles=64000, trunk=.0, without=('torso', 'legs'), neck=-.075,
            iris=[(.150, .135, .100), (.135, .168, .186)])
FOLDS = dict(nose=1.05, mouth=.70, lid=1.12, under=1.15, bag=1.15, crow1=1.35, crow2=1.4, crow3=1.3, brow1=1.25, brow2=1.25, brow3=1.0, frown=.85, neck1=.85, neck2=.9)
SKIN = dict(skin=(.548, .338, .254), ruddy=1.28, veins=120, spots=150, nose=.80, lines=.92, lips=(.400, .200, .168), seed=64, size=1.5, tan=1.35,
            hairy=.35, stubble=(.86, (.60, .58, .545)), roots=(.74, .70, .66))
HAIR = dict(
    seed=64,
    hairline=[(0, .1350), (.18, .1360), (.32, .1440), (.46, .1520), (.60, .1540), (.76, .1500), (.90, .1080), (1.00, .0850), (1.05, .0600), (1.09, .0300), (1.38, .0280),
              (1.47, .0690), (1.86, .0700), (1.98, .0550), (2.10, .0130), (2.45, -.0110), (3.15, -.0220)],
    ragged=.0042, ramp=.0150, burn=(.058, .020), crown=(-.010, .046, .168),
    part=.040, soft=.016, over=(-.80, .30, .05), under=(.55, .40, -.05), front=(-.10, .45, .25),
    sides=[(-.02, .0070), (.03, .0110), (.07, .0150), (.10, .0180), (.125, .0220), (.145, .0220)], fringe=.0,
    lying=[(.03, .0026), (.09, .0036), (.13, .0040), (.165, .0040)],
    counts=dict(top=1500, side=6800, edge=1300, loose=200), widths=(.00031, .00029),
    locks=((60, .18, .16), (280, .40, .26), (1200, .50, .18)), untidy=.20, bend=.24,
    white=(.68, .66, .52), tones=(.24, .82), colours=((.088, .068, .048), (.43, .412, .375)), shade=.50, full=2.00)


# ---------------------------------------------------------------- the scripts of Tools/Near, with him in them

def script(name, *pairs):
    """One of them as a module of its own name, with pieces of its text replaced. Each has to be there exactly
    once, or the script is no longer the one meant."""
    path = NEAR/(name+'.py')
    text = path.read_text()
    for a, b in pairs:
        assert text.count(a) == 1, (name, text.count(a), a[:90])
        text = text.replace(a, b)
    m = types.ModuleType(name)
    m.__file__ = str(path)
    m.HIS = globals()
    sys.modules[name] = m
    exec(compile(text, str(path), 'exec'), m.__dict__)
    return m


FOLDER = ("root/'work/near'", "HIS['work']")


def common():
    if 'common' not in sys.modules:
        text = (NEAR/'common.py').read_text()
        a, b = text.index("        path = root/'Tools/Cast/cast.py'"), text.index("        it.space = space\n")
        m = script('common', (text[a:b], "        from wardrobe import cast\n        space = cast((name,))\n"), ('Pier/Cast.json', SCENE+'/Cast.json'), FOLDER)
        m.ACTS[WHO] = ACTS
        m.steps[:] = [WHO]
    return sys.modules['common']


def skin():
    if 'skin' not in sys.modules:
        # His neck is short. The skin of the throat would begin in the middle of his chin.
        m = script('skin', FOLDER, ('ease(.034*k, .078*k, p[..., 2]-z)', 'ease(-.006*k, .024*k, p[..., 2]-z)'))
        m.FOLDS[WHO] = m.like('maj', 5, **FOLDS)
        m.SKINS[WHO] = SKIN
    return sys.modules['skin']


def face():
    common(), skin()
    m = script('face')
    m.NAME = WHO
    m.FACES[WHO], m.ASIDE[WHO], m.SWELLS[WHO], m.HEAVY[WHO], m.FINE[WHO], m.BODIES[WHO] = FACE, ASIDE, SWELLS, HEAVY, FINE, BODY
    return m


def crop():
    common()
    script('hair')
    # Nobody sees what grows under a cap, and what comes out below its edge was pressed flat there.
    return script('crop', ("LOOK = STYLES[NAME]", "STYLES['nils'] = HIS['HAIR']\nLOOK = STYLES[NAME]"), ("[('Pier', None)]", "[('"+SCENE+"', None)]"),
                  ("    # Single points left over beside an ear would be painted as spots.\n", "    bare_ = 1-HIS['capped_off'](head)\n    scalp, edge = scalp*bare_, edge*bare_\n    # Single points left over beside an ear would be painted as spots.\n"))


def capped_off(head):
    """How far a point of the head lies inside the cap, from 0 at its edge to 1 a finger's breadth up."""
    from outfit import lower, middle, smooth
    import numpy as np
    k, joints = head.person.k, head.person.joints
    d = head.p+joints['head']-middle(joints, k)
    return smooth(.008*k, .013*k, d[:, 2]-lower(np.arctan2(d[:, 0], -d[:, 1]), k))


def held():
    """The game turns all hair with the head. When he bows, the skin at the back of his neck went with the neck and slid
    over the hair that grows on it. So it follows the head as far down as there is hair, and the neck from there on."""
    import numpy as np
    from outfit import smooth
    folder = work/WHO
    made, hair = dict(np.load(folder/'figure.npz', allow_pickle=True)), dict(np.load(folder/'hair.npz'))
    p, w, grown = made['head_p'], made['head_w'].copy(), hair['scalp'].ravel() > .5

    def near_to(q):
        out = np.full(len(q), 1.)
        for i in range(0, len(q), 2000):
            out[i:i+2000] = np.sqrt(((q[i:i+2000, None]-p[grown][None])**2).sum(2).min(1))
        return 1-smooth(.006, .038, out)
    much = near_to(p)
    for low in (2, 3):
        w[:, 4] += w[:, low]*much
        w[:, low] *= 1-much
    made['head_w'] = w.astype(made['head_w'].dtype)
    hair['neck'] = (hair['neck']*(1-near_to(hair['points']+made['rest'][4]))).astype(hair['neck'].dtype)
    np.savez(folder/'figure.npz', **made), np.savez(folder/'hair.npz', **hair)
    print('held', (much > .5).sum(), 'points of the head')


def needles():
    """What dress.py sews with."""
    common()
    script('look'), script('coarse')
    script('clothes', ("trials = root/'work/near'", "trials = HIS['work']"))


def pack():
    script('coarse')
    m = script('pack', FOLDER, ("'Sources/Kitchen/Stage/Pier'", f"'Sources/Kitchen/Stage/{SCENE}'"),
               ('from multiprocessing import Pool', "from multiprocessing import get_context\nPool = get_context('fork').Pool"))
    # The inner side of his jacket came through the outer one when he was some metres away.
    m.APART = 8
    m.main(WHO)


def thin():
    script('coarse')
    import thin
    thin.main(work/WHO)


def look():
    c, wanted = common(), args[1:]
    if 'look' not in sys.modules:
        script('look')
    from look import made, show
    said = dict(a.split('=') for a in wanted if '=' in a)
    person = c.tailor(WHO)
    folder = person.folder/'look'
    folder.mkdir(exist_ok=True)
    pose = None
    if 'pose' in said:
        act, s = said['pose'].split('@')
        pose = person.moment(act, float(s), SCENE)
    skip = said.get('without', '').split(',')
    pieces = [x for x in made(person) if x.get('name') not in skip]
    if 'raw' in said:
        needles()
        import dress
        pieces = [x for x in pieces if x.get('name') in (None, 'head', 'arms', 'Eyes', 'Teeth', 'Tongue')]+dress.raw(*said['raw'].split(','))
        x = next(x for x in pieces if x.get('name') == 'arms')
        x['t'] = x['t'][x['w'][:, [person.B[b+'_'+s] for s in 'rl' for b in ('hand', 'fingers', 'tips')]].sum(1)[x['t']].min(1) > .5]
    elif not (person.folder/'cloth.npz').exists():
        # Until he has clothes only head, hands and lower arms are shown.
        x = next(x for x in pieces if x.get('name') == 'arms')
        x['t'] = x['t'][x['w'][:, [person.B[b+'_'+s] for s in 'rl' for b in ('fore', 'twist', 'hand', 'fingers', 'tips')]].sum(1)[x['t']].min(1) > .6]
    views = [a for a in wanted if '=' not in a] or ['face', 'three', 'side']
    size = tuple(int(v) for v in said.get('size', '620x760').split('x'))
    show(person, pieces, views, folder/said.get('tag', 'try'), pose=pose, size=size, samples=int(said.get('samples', 32)))


def main():
    step = args[0]
    if step == 'figure':
        m = face()
        m.figure(m.faced(WHO))
    elif step == 'fine':
        m = face()
        m.fine(m.tailor(WHO))
    elif step == 'paint':
        skin().paint(WHO)
    elif step in ('groom', 'mask', 'check'):
        getattr(crop(), step)()
        if step != 'check':
            held()
    elif step == 'shade':
        common()
        script('shade')
    elif step in ('dress', 'sew', 'hide'):
        needles()
        import dress
        getattr(dress, step)(*args[1:])
    else:
        dict(thin=thin, pack=pack, look=look)[step]()


if __name__ == '__main__':
    main()
