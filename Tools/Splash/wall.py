"""Saturday on the same stone wall. Use the existing phone and sweatshirt rig."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'Evening'))
from evening_family import *

out = root/'Sources/Kitchen/Stage/Splash'


def listen(kind):
    n, t, _ = loop(12)
    phase = 2*pi*t/12
    a, feet = seated(swinging(t, 12, 4.7, .64, 51), t, 12, .10, .48)
    facing = .88 + .04*np.sin(phase)
    lake = np.array([-.65, 8.13, .5])
    screen = np.array([-10.54, -.81, 1.535])
    if kind == 'doubt':
        away = gate(1.7, 3.2, 6.5, 7.8, t)
        facing -= .66*away
        eyes = gaze(t, EYE, (0, BESIDE), (2.7, lake, 1.1), (6.6, (-6, 9, 0), .46),
                    (7.85, BESIDE, .91), (9.54, screen), (11.4, BESIDE))
    elif kind == 'see':
        eyes = gaze(t, EYE, (0, screen), (1.7, screen+[.04,.02,0]), (3.4, BESIDE),
                    (5.6, screen), (9.1, screen+[-.05,0,.03]), (11, screen))
        a.bow(.055+.035*np.sin(phase), hips=.30)
    else:
        eyes = gaze(t, EYE, (0, BESIDE), (1.85, BESIDE+[.015,0,-.021]),
                    (4.8, screen), (6.4, BESIDE), (9.6, BESIDE+[.02,0,-.075]), (11, BESIDE))
    a.breathe(t, .018, .25)
    turning_to(a, facing, .55)
    return settled(a, feet, wrap=True, still=True, hands=folded(t, 12),
                   look=dict(at=eyes, weight=.96, live=.66, tilt=.05+.04*np.sin(phase), smooth=4))


def replay():
    # The sibling is sitting to her left. She reaches across, draws the phone
    # back and taps once. She watches until the splash and looks up at them.
    n, t, _ = loop(24)
    a, feet = seated(swinging(t, 24, 5.26, .63, 54), t, 24, .125, .42)
    a.breathe(t, .019, .25)
    reach = gate(.06, .94, 1.47, 2.67, t)
    look_up = gate(16.5, 17.5, 21.7, 22.9, t)
    turning_to(a, .34+.59*reach+.61*look_up, .55)
    a.bow(.127*reach-.048*look_up, hips=.25)
    right = phone(t, 24)
    right['at'] += aim(.018,.138,.012)
    there = spot(.32+0*t, .335+.012*np.sin(2*t), .367+.016*np.sin(2*t))
    right.update(at=mix(right['at'], there, reach[:,None]),
                 palm=mix(right['palm'], aim(-.36+0*t,-.13,.91), reach[:,None]),
                 finger=mix(right['finger'], aim(.30+0*t,.82,.22), reach[:,None]))
    left = tapping(t, right, [3.31])
    rest = 1-gate(2.35, 3.03, 3.53, 4.37, t)
    left.update(at=mix(left['at'], spot(.277+0*t, .11, .185), rest[:,None]),
                finger=mix(left['finger'], aim(.54+0*t,-.69,-.34), rest[:,None]),
                palm=mix(left['palm'], aim(.04+0*t,-.2,-.89), rest[:,None]))
    seen = spot(.34, .118, .325)
    eyes = gaze(t, EYE, (0, there[0]), (1.16, there[32]), (2.6, seen), (6.3, seen+[-.02,0,0]),
                (9, seen), (13.7, seen+[.01,0,-.02]), (16.15, seen),
                (17.55, BESIDE, 1.06), (21.5, BESIDE), (23.8, there[0]))
    return settled(a, feet, still=True, wrap=True, hands=[right,left],
                   look=dict(at=eyes, weight=.96, live=.54, down=-.10*(1-look_up),
                             tilt=.031*np.sin(2*pi*t/8), smooth=4))


def player():
    """Give the existing handset a clean display with landscape UVs.

    Keep the case, glass and existing hand weights from Tools/Cast/cast.py.
    Replace just its lit page and leave out the evening thread and keyboard.
    """
    import json
    base = out.parent/'Pier'/'Cast'
    meta = json.loads(base.with_suffix('.json').read_text())
    phone = next(p for p in meta['people']['elin']['parts'] if p['name']=='phone')
    with base.with_suffix('.bin').open('rb') as f:
        vertices = np.fromfile(f, '<f4', meta['vertices']*24).reshape(-1,24)
        f.seek(phone['first']*4, 1)
        faces = np.fromfile(f,'<u4',phone['count']).reshape(-1,3)
    v = vertices[np.unique(faces)].copy()
    i = faces - faces.min()
    page, = np.where(np.isclose(v[:,16], .567))
    assert len(page)==33 and page[-1]-page[0]==32
    v = v[:page[-1]+1]
    i = i[(i<len(v)).all(axis=1)]
    positions = v[page,:3] - v[page[0],:3]
    x = positions[1] / np.linalg.norm(positions[1])
    y = np.cross(v[page[0],4:7],x)
    v[page,3] = 20  # a playing screen, handled by resident() in Cast.metal
    v[page,8] = .5 - positions@y / (.0655*16/9)
    v[page,9] = .5 - positions@x / .0655
    with (out/'Handset.bin').open('wb') as f:
        v.tofile(f)
        i.tofile(f)
    (out/'Handset.json').write_text(json.dumps(dict(vertices=len(v),indices=i.size))+'\n')


if __name__ == '__main__':
    player()
    acts = {'wall.'+key:listen(key) for key in ('listen','doubt','see')}
    acts['wall.replay'] = replay()
    print('Sibling', BESIDE, 'seat', SEAT)
    for name, frames in acts.items():
        print(name, len(frames), frames.at('head').mean(0))
    save(acts, where=out, keep=False)
