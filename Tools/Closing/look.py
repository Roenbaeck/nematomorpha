"""Contact sheets of the people at the kiosk, with the room, the trailer and the freezer in plain shapes.

    blender -b --factory-startup -P Tools/Closing/look.py -- out.png nils.wheel anders.wheel --times 0,4,8

The names are acts, played on one clock. The trailer and the freezer are where Moves.json has them at the time.

    --times 0,1.5,3  or --count 8      --view front,side,back,left,top
    --from x,y,z --to x,y,z            a camera of your own, in the yard and above it. --player NICHE stands where the player does
    --zoom 1.5   --size 400x460   --columns 4   --follow nils.wheel
    --bare                             without the walls;  --hands with the cone or the drawing (--thing drawing)
"""
from pathlib import Path
import importlib.util, json, math, sys, tempfile
sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent/'Cast'), str(here.parent/'Boathouses')]
import bpy
import numpy as np
spec = importlib.util.spec_from_file_location('forest_look', here.parent/'Boathouses/look.py')
L = importlib.util.module_from_spec(spec)
sys.modules['acts_'] = None
# Its look.py asks for the acts of its own scene.
s2 = importlib.util.spec_from_file_location('acts', here.parent/'Boathouses/acts.py')
forest = importlib.util.module_from_spec(s2)
sys.modules['acts'] = forest
s2.loader.exec_module(forest)
spec.loader.exec_module(L)
del sys.modules['acts']
import acting, places
from acting import B, RATE, way
from places import OUT, W, FLOOR, ZERO, ground
from mathutils import Matrix, Quaternion

places.everybody()
STAGE = acting.root/'Sources/Kitchen/Stage'
PLAYER = dict(IN=((-.75, -2.05, .20), (1.9, -1.8, 1.0)), NICHE=((1.66, -2.86, .20), (.9, -1.2, .9)), GIVE=((.80, -1.55, .20), (-.20, -.95, 1.4)), LAST=((1.0, 3.2, None), (-.5, 2.6, 1.3)),
              TALK=(None, (5.0, -1.95, .8)), FLOOR=((.75, -1.15, -.375), (1.74, -.75, .2)))


class Body(L.Body):
    """The plain mesh of each, as the game has it. Colours for a Monday."""
    def __init__(self, who, wears):
        self.who = who
        if who in ('nils', 'elin'):
            super().__init__(who, wears)
            return
        OUT_ = L.OUT
        L.OUT = STAGE/'Pier'
        try:
            super().__init__(who, wears)
        finally:
            L.OUT = OUT_


def slab(name, x, y, z, c, alpha=1.):
    """A box by the yard and heights above it."""
    v = [W(a, b, h) for a in x for b in y for h in z]
    return L.solid(name, v, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], c, alpha)


def room(bare):
    wall, wood, white = (.55, .55, .47), (.42, .33, .24), (.80, .80, .78)
    slab('floor', (-2.1, 2.2), (-3.3, -.12), (.17, .2), (.30, .27, .24))
    v = [W(x, y, z) for x, z in ((2.25, FLOOR-ZERO+.004), (3.35, float(places.low_end())-ZERO)) for y in (-2.30, -1.46)]
    L.solid('ramp', v, [[0, 1, 3, 2]], wood)
    slab('counter', (-2.03, -1.38), (-2.70, -.50), (.2, .98), wood)
    slab('sill', (-2.10, -1.88), (-2.26, -1.38), (1.02, 1.05), white)
    slab('fridge', (.61, 1.35), (-3.26, -2.74), (.2, 2.03), white)
    slab('box', (-.75, -.35), (-.34, -.06), (1.02, 1.05), (.60, .45, .28))
    for a, b in (((-.75, -.735), (-.34, -.06)), ((-.365, -.35), (-.34, -.06)), ((-.75, -.35), (-.34, -.325)), ((-.75, -.35), (-.075, -.06))):
        slab('box', a, b, (1.02, 1.26), (.60, .45, .28))
    slab('hatch', (-1.27, 1.27), (-.22, -.06), (.98, 1.02), wood)
    bpy.ops.mesh.primitive_cylinder_add(radius=.15, depth=.45, location=(*W(-1.0, -.42), ZERO+.425), vertices=24)
    o = bpy.context.object
    o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.tile([.2, .22, .24, 1.], (len(o.data.vertices), 1)).astype('f4').ravel())
    if bare:
        return
    slab('front', (-2.1, 2.2), (-.12, 0), (.2, .98), wall)
    slab('south', (2.08, 2.2), (-1.44, -.12), (.2, 2.6), wall)
    slab('south', (2.08, 2.2), (-3.3, -2.32), (.2, 2.6), wall)
    slab('leaf', (2.03, 2.07), (-3.2, -2.32), (.2, 2.12), (.10, .25, .16))


def moving():
    iron, bed, white = (.10, .10, .11), (.33, .24, .15), (.86, .87, .86)
    f = L.join([L.box('freezer', (-.31, -.625, .16), (.31, .625, .95), white), L.box('lid', (-.315, -.63, .95), (.315, .63, 1.02), (.92, .92, .90)), L.box('trolley', (-.29, -.55, .06), (.29, .55, .16), (.35, .25, .16))])
    t = L.join([L.box('bed', (-.675, -1.25, .50), (.675, 1.15, .55), bed), L.box('w', (-.675, -1.25, .55), (-.65, 1.15, .783), bed), L.box('e', (.65, -1.25, .55), (.675, 1.15, .783), bed),
                L.box('s', (-.675, -1.25, .55), (.675, -1.225, .783), bed), L.box('n', (-.675, 1.125, .55), (.675, 1.15, .783), bed), L.box('bar', (-.03, .4, .43), (.03, 2.55, .485), iron),
                L.box('jockey', (.05, 1.59, .20), (.10, 1.65, .745), iron), L.box('up', (-.02, 2.5, .48), (.02, 2.56, .62), iron),
                L.box('cross', (-.275, 2.535, .605), (.275, 2.565, .635), iron), L.box('wl', (-.89, -.33, 0), (-.72, .33, .60), iron), L.box('wr', (.72, -.33, 0), (.89, .33, .60), iron)])
    return dict(freezer=f, trailer=t)


def put(o, row):
    """The same order of turns as in the game: about z, then pitch, then roll."""
    x, y, z, a, b, c = row
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(b, 4, 'X') @ Matrix.Rotation(c, 4, 'Y')


def main(out, names, o):
    size = tuple(int(x) for x in o.get('size', '320x420').split('x'))
    zoom = float(o.get('zoom', 1))
    scene, camera, label = L.studio(size)
    base = acting.root/'work/tmp/kiosk/people/t'
    base.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=base))
    made = acting.load(OUT)
    use = [made[n] for n in names]
    longest = max(len(a)/RATE for a in use)-1/RATE
    times = [float(x) for x in o['times'].split(',')] if 'times' in o else np.linspace(0, longest, int(o.get('count', 8)))
    index = lambda a, t: int(round(t*RATE)) % len(a) if a.loop else min(len(a)-1, max(0, int(round(t*RATE))))
    lead = names.index(o['follow']) if 'follow' in o else 0
    path = np.concatenate([a.p[:, 0] for a in use])
    mid, reach = path[:, :2].mean(0), 3.0+np.ptp(path[:, :2], axis=0).max()/2
    x, y = np.arange(mid[0]-reach, mid[0]+reach, .06), np.arange(mid[1]-reach, mid[1]+reach, .06)
    X, Y = np.meshgrid(x, y)
    n, i = len(x), np.arange(len(x)*len(y)).reshape(len(y), len(x))
    room('bare' in o)
    y_ = places.Y(np.stack([X, Y], -1))
    low = acting.Bed.height(X, Y)-np.where((y_[..., 0] < 2.2) & (y_[..., 1] < 0), .4, 0)
    L.solid('ground', np.stack([X, Y, low], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), (.28, .31, .20))
    things = moving()
    moves = {k: v['frames'] for k, v in json.loads((OUT/'Moves.json').read_text()).items()}
    if not any(k in n for n in names for k in ('wheel', 'outside', 'ready', 'watch', 'pack')):
        things['freezer'].hide_render = not any('strap' in n for n in names)
    cone = None
    if 'hands' in o:
        rows = json.loads((OUT/'Hands.json').read_text())
        flat_ = o.get('thing') == 'drawing'
        cone = L.box('thing', (-.1485, -.105, -.002), (.1485, .105, .002), (.92, .90, .84)) if flat_ else L.box('thing', (-.022, -.07, -.022), (.022, .07, .022), (.85, .70, .45))
        if flat_:
            L.join([cone, L.box('ink', (-.10, -.06, .002), (.10, .07, .0035), (.30, .45, .80))])
    wears = o['wears'].split(',') if 'wears' in o else ['mondayhood', 'jeans', 'trainers', 'tee']
    bodies = [Body(a.who, wears+(['phone'] if n in ('elin.off', 'elin.ring', 'elin.down', 'elin.ask') else [])) for n, a in zip(names, use)]
    skins = [a.matrices() for a in use]
    eye = to = None
    if 'player' in o:
        a, b = PLAYER[o['player']]
        eye = np.array([-7.62, -8.78, float(ground(-7.62, -8.78))+1.525]) if a is None else W(*a[:2], (a[2] if a[2] is not None else float(ground(*W(*a[:2])))-ZERO)+1.525)
        to = W(*b)
    if 'from' in o:
        eye = W(*[float(x) for x in o['from'].split(',')])
    if 'to' in o:
        to = W(*[float(x) for x in o['to'].split(',')])
    count = 0
    for view in (['own'] if eye is not None else o.get('view', 'side').split(',')):
        for t in times:
            for b, a, m in zip(bodies, use, skins):
                b.pose(m[index(a, t)])
            roll, wheel = any('.roll' in n for n in names), any('.wheel' in n for n in names)
            k = 0 if any('.breath' in n for n in names) else round(t*RATE) if roll else -1
            put(things['trailer'], moves['trailer'][min(k, len(moves['trailer'])-1)])
            k = round(t*RATE) if wheel else -1 if any('.outside' in n for n in names) else 0
            put(things['freezer'], moves['freezer'][min(k, len(moves['freezer'])-1)])
            if any('.strap' in n for n in names):
                at = list(moves['trailer'][-1])
                at[2] += .55-.16
                put(things['freezer'], at)
            if cone is not None:
                key = names[lead]+('.drawing' if names[lead] == 'maj.take' and o.get('thing') == 'drawing' else '')
                r = rows[key][min(index(use[lead], t), len(rows[key])-1)]
                cone.matrix_world = Matrix.Translation(r[:3]) @ Quaternion((r[6], *r[3:6])).to_matrix().to_4x4()
            k = index(use[lead], t)
            p = use[lead].p[k]
            focus = np.array([*p[0, :2], .5*(p[:, 2].min()+p[:, 2].max())+.05])
            face = use[lead].face(k) if 'turning' in o else use[lead].face(index(use[lead], times[len(times)//2]))
            if eye is not None:
                L.shoot(scene, camera, label, size, to if to is not None else focus, np.array(eye), zoom, False, '%.2f' % t, folder/('%03d.png' % count))
            else:
                at = focus+([0, .01, 12.] if view == 'top' else way(face+dict(front=0, side=math.pi/2, back=math.pi, left=-math.pi/2)[view])*9+[0, 0, 1.3])
                L.shoot(scene, camera, label, size, focus, at, zoom, True, '%s %.2f' % (view, t), folder/('%03d.png' % count))
            count += 1
    L.tile(folder, count, int(o.get('columns', len(times) if len(times) <= 8 else 6)), out)


if __name__ == '__main__':
    args, names, o = sys.argv[sys.argv.index('--')+1:], [], {}
    while args:
        a = args.pop(0)
        if a in ('--turning', '--bare', '--hands'):
            o[a[2:]] = True
        elif a.startswith('--'):
            o[a[2:]] = args.pop(0)
        else:
            names.append(a)
    main(names[0], names[1:], o)
