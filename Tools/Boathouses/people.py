"""Write the people of "Round the other side": Boathouses/Cast.bin and Cast.json.

`nils` is Maj's brother as he is seen from a distance. Close up the game draws Nils.bin instead, which
near.py makes. `elin` has only what she puts on here, as extra parts like those in Pier/Cast:

    mondayhood  the hooded sweatshirt of the evening, in the teal it has in the kitchen
    jeans       dark ones
    trainers    white, and a little worn
    phone       the one of the evening, in her right hand

    blender -b -t 4 --factory-startup --python-exit-code 1 -P Tools/Boathouses/people.py [-- nils elin.jeans ... --to folder]

A name builds that person anew, a name with a part only that part. The rest stays as it is in the file.
All the shapes and the cloth come from Tools/Cast/cast.py, by way of wardrobe.py.
"""
from pathlib import Path
import json, sys
import bpy
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wardrobe import cast, root, spare
from outfit import Barrel, folds, smooth
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
target = Path(args[args.index('--to')+1]) if '--to' in args else root/'Sources/Kitchen/Stage/Boathouses'
ELIN = ('mondayhood', 'jeans', 'trainers', 'phone')
DENIM, SHOE, RUBBER, SOCK = (.030, .042, .070), (.62, .615, .59), (.52, .51, .47), (.42, .42, .42)


def elin(s, only):
    """What she wears, on her own body as it stands in Pier/Swimmer. The trousers come first, so that the
    sweatshirt can hang over them."""
    Vector, tree = s['Vector'], s['tree']
    joints = {k: np.array(v, float) for k, v in json.loads((root/'work/opening/Rig.json').read_text())['joints'].items()}
    p, t, w = s['swimmer']()
    shape = {**s['ELIN'], 'corr_gender_female__muscle_min': 0}
    place = lambda asset: asset.shaped(shape)
    parts = {}
    shoes, shoef, o = s['garment']('shoes', dict(colour=SHOE, sole=RUBBER, sock=SOCK), joints, place, .97, None, None)
    # Worn: the toes and the edges have taken colour from the road.
    q = shoes[:, :3]
    toe = smooth(-.10, -.17, q[:, 1])*smooth(.060, .020, q[:, 2])
    grain = .5+.5*np.sin(q[:, 0]*170+np.sin(q[:, 1]*90)*2)*np.sin(q[:, 1]*140+q[:, 2]*110)
    shoes[:, 16:19] *= 1-(.20*toe*(.6+.4*grain)+.10*smooth(.035, .012, q[:, 2])*grain)[:, None]*[.8, 1., 1.25]
    # The body under the trousers: her own skin with the shorts she no longer wears, or the bare form where
    # Swimmer.bin has none.
    bare = place(s['body'])
    form = tree(bare, s['body'].tris)
    skin = s['sheet']('Skin', bare, s['body'].tris, s['condense'](s['body'], bare, joints), s['body'].uv)
    own = s['condense'](s['body'], bare, joints)
    follow = lambda q, sleeve: s['nearest'](bare, s['body'].tris, own, q)
    look = dict(pattern=s['DENIM'], colour=DENIM, drape=(26, .036, .12), press=2)
    under = (form, skin, tree(s['bridged'](shoes[:, :3], shoef, 12), shoef))
    v, f, cloth = s['garment']('jeans', look, joints, place, .97, under, follow)
    legs = tree(v[:, :3], f)
    parts['jeans'] = [(v, f)]
    # What the trouser legs hide of the shoes goes, and the rest is drawn in under them.
    rim = s['coords'](cloth)[np.unique(s['boundary'](cloth))]
    hem = rim[rim[:, 2] < .3, 2].max()
    axis = np.array([joints['foot_l'][:2]*[a, 1] for a in np.sign(q[:, 0])])+[0, .012]
    q[:, :2] = axis+(q[:, :2]-axis)*(1-.22*smooth(hem-.018, hem+.012, q[:, 2]))[:, None]
    parts['trainers'] = [(shoes, shoef[(q[shoef, 2] < hem+.030).any(1)])]
    if 'mondayhood' in only:
        # It is draped over a form that hangs straight from her shoulder blades, over the trousers.
        limbs = [s['B'][b+'_'+a] for a in 'rl' for b in ('upper', 'fore', 'twist', 'hand', 'fingers', 'tips')]
        arms = w[:, limbs].sum(1)
        waist = v[v[:, 2] > .70, :3]
        form_ = Barrel(np.concatenate([p, waist]), np.concatenate([arms, np.zeros(len(waist))]))
        fp, ft = form_.surface(s)
        fw = s['nearest'](p, t[arms[t].max(1) < .10], w, fp)
        fw = s['relax'](np.concatenate([ft[:, :2], ft[:, 1:]]), fw, 14)
        s['HANG_'][:] = [form_.hang, lambda q, g: q+folds(q, g[:, limbs].sum(1), q[:, 2].min(), .22)]
        made, _ = s['sweatshirt'](np.concatenate([p, fp]), np.concatenate([t, ft+len(p)]), np.concatenate([w, fw]), joints)
        parts['mondayhood'] = made
    if 'phone' in only:
        parts['phone'] = s['phone'](joints)
    solid = [(v[:, :3], f), (shoes[:, :3], shoef), (bare, s['body'].tris)]
    for name in ('jeans', 'trainers'):
        for a, b in parts[name]:
            s['shade'](a, b, solid)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    return {name: parts[name] for name in ELIN if name in only}, joints


def main():
    target.mkdir(parents=True, exist_ok=True)
    chosen = {}
    for a in args:
        who, _, part = a.partition('.')
        if who in ('nils', 'elin'):
            chosen.setdefault(who, set()).add(part)
    chosen = chosen or {'nils': {''}, 'elin': {''}}
    s = cast()
    s['cover'], s['target'] = None, spare
    s['cover'] = s['hair_sheet']()
    kept = {}
    if (target/'Cast.json').exists():
        info = json.loads((target/'Cast.json').read_text())
        raw, m = (target/'Cast.bin').read_bytes(), info['vertices']
        points, lines = np.frombuffer(raw, '<u4', m*24).reshape(m, 24), np.frombuffer(raw, '<u4', offset=m*96)
        for who, entry in info['people'].items():
            kept[who] = {}
            for part in entry['parts']:
                used, f = np.unique(lines[part['first']:part['first']+part['count']], return_inverse=True)
                kept[who][part['name']] = [(points[used], f.reshape(-1, 3))]
    rests = {}
    for who in ('nils', 'elin'):
        rests[who] = s['rigs']['nils'][0] if who == 'nils' else json.loads((root/'work/opening/Rig.json').read_text())['joints']
        if who not in chosen:
            continue
        if who == 'nils':
            made = s['person']('nils')
            # acts.py fits the recordings to these joints.
            (Path(__file__).with_name('rig.json')).write_text(json.dumps(json.loads((spare/'rigs.json').read_text())['nils']))
        else:
            made, _ = elin(s, ELIN if '' in chosen[who] else chosen[who])
        made = {part: [(s['pack'](v).view('<u4'), f) for v, f in pieces] for part, pieces in made.items()}
        kept[who] = made if '' in chosen[who] else {**kept.get(who, {}), **made}
        print('PERSON', who, {part: (sum(len(v) for v, _ in l), sum(len(f) for _, f in l)) for part, l in made.items()})
    stream, index, people, count, total = [], [], {}, 0, 0
    for who in ('nils', 'elin'):
        entry = []
        for part in [n for n in ELIN if n in kept[who]] if who == 'elin' else list(kept[who]):
            first = total
            for v, f in kept[who][part]:
                assert np.isfinite(v.view('<f4')[:, :20]).all() and f.max() < len(v)
                index.append((f+count).ravel())
                stream.append(v)
                count += len(v)
                total += f.size
            entry.append(dict(name=part, first=first, count=total-first, **(dict(extra=True) if who == 'elin' else {})))
        people[who] = dict(rest=[np.round(rests[who][b], 5).tolist() for b in s['BONES']], parts=entry)
    data, order = np.concatenate(stream).astype('<u4'), np.concatenate(index).astype('<u4')
    (target/'Cast.bin').write_bytes(data.tobytes()+order.tobytes())
    (target/'Cast.json').write_text(json.dumps(dict(vertices=len(data), indices=len(order), people=people)))
    print('CAST', data.shape, len(order), target)


if __name__ == '__main__':
    main()
