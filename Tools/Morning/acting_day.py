"""Morning performances on the same board and at the same hatch as on Friday."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Cast"))
from acting import *

out = root / 'Sources/Kitchen/Stage/Morning'
# The packaged cast is authoritative even when the work directory still has Friday's rigs.
for who, member in json.loads((folder/'Cast.json').read_text())['people'].items():
    if who != 'elin':
        # All cast members use the same local hand axes.
        joints = dict(rigs().get(who, rigs()['elin'])['joints'])
        joints.update(zip(BONES, member['rest']))
        rigs()[who] = dict(joints=joints)


def stand(who, xy, face, eyes, ground, gesture=None, behind=None):
    actor = Actor(who)
    n = 30 * 10
    t = np.arange(n) / RATE
    a = actor.waiting(clock(11), np.array(xy), face, sway=.68).steady(3).looped(n)
    a.breathe(t, .018, .3)
    a.turn('chest+', yaw(.041*np.sin(t*pi*.4)))
    hands = []
    if gesture:
        point, toward = gesture
        w = gate(.3, 1.35, 3.8, 5.2, t)
        if behind:
            # Up behind the counter first, and only then out over it. The same way back. Closer to her or
            # higher, the elbow would fold until the arm went through its own sleeve, the thumb through her apron.
            # Farther to her right stand the jars.
            point = passing(t, (0, behind), (1.6, point), (4.35, behind), time=.8, arc=(0, 0, .02))
            w = gate(.3, .95, 4.3, 5.3, t)
        hands.append(dict(side=-1, weight=w, frame='world', at=point, touch='palm',
                          finger=toward, palm=(0,0,-1), curl=.20, reach=.98))
    # Follow the player's look, then return to them.
    look = passing(t, (0, eyes[0]), (2, eyes[0]), (3, eyes[1]), (5, eyes[1]),
                   (6, eyes[0]), (10, eyes[0]))
    return a.settle(ground, still=True, wrap=True, hands=hands,
                    look=dict(at=look, weight=.91, live=.6, smooth=4))


def swimmer(who, center, offset):
    # A slow lap beyond the floats. Close both the stroke cycle and the turn.
    t = clock(34)
    angle = np.arange(97)*2*pi/96 + offset
    path = Route(*zip(center[0]+4.2*np.cos(angle), center[1]+1.6*np.sin(angle)))
    a = Actor(who).swim(t, path, path.length*t/34, cycle=1.7)
    return a.settle(flat, height=(-.163+.025*np.cos(2*pi*t/1.7), 1), wrap=True)


def build():
    yard = lambda x, y, f=None: flat(x,y,f)+.66
    pier = stage(True)
    beach = stage()
    # Just behind the inner edge of the counter, so that her apron hangs free of it.
    counter = (-9.772,-4.530)
    here = (-7.48,-4.14,2.24)
    dock = (-.27,6.53)
    down = (-1.12,5.83,.02)
    acts = {
        'maj.counter': stand('maj',counter,1.78,[here,(-8.98,-4.22,1.65)],yard),
        'maj.tell': stand('maj',counter,1.78,[here,(-8.85,-4.16,1.91)],yard,
                          ((-9.222,-4.560,1.88),(1,.22,-.04)), behind=(-9.445,-4.644,1.715)),
        'elin.sign': stand('elin',(-.41,-1.34),2.86,[(-1.3,-1.9,.86),(-.95,.09,2.)],beach),
        'elin.board': stand('elin',dock,-.72,[(-1.5,4.91,1.29),down],pier),
        'elin.point': stand('elin',dock,-.72,[down,(-1.5,4.92,1.3)],pier,
                            ((-.88,6.23,1.40),(-.51,-.28,-.77))),
        'elin.answer': stand('elin',dock,-.72,[(-.87,5.45,1.96),(-.9,5.47,1.91)],pier),
        'elin.kiosk': stand('elin',(-7.74,-5.61),-2.44,[(-9.57,-4.49,2.21),here],beach),
        'far.one': swimmer('sara',(-9.7,22),.15),
        'far.two': swimmer('johan',(.55,23),2.7),
    }
    for key, frames in acts.items():
        print(key, len(frames), frames.loop, frames.at('head').mean(0))
    save(acts, where=out, keep=False)


if __name__ == '__main__':
    build()
