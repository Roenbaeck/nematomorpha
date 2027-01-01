"""Somebody at the distance of a conversation, as the game reads them.

    /usr/bin/python3 Tools/Near/pack.py maj

Gathers what the other steps left in work/near/<name> and writes Maj.bin, Maj.json and Maj.jpg beside the
rest of the beach. Near.swift and Near.metal read them, and describe the same layout.
"""
from multiprocessing import Pool
from pathlib import Path
import json
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from coarse import coarser

root = Path(__file__).resolve().parents[2]
work = root/'work/near'
stage = root/'Sources/Kitchen/Stage/Pier'
MORPHS = ('jaw', 'purse', 'wide', 'press', 'lower', 'blink', 'slit', 'brow', 'knit', 'left', 'down')
KINDS = dict(head=0, arm=1, stripes=2, apron=3, trousers=4, leather=5, wool=6, button=7, tape=8, eye=9, tooth=10, tongue=11,
             swim=12, jersey=13, fleece=14, uniform=15, vest=16, reflective=17, rubber=18, metal=19, glass=20, print=21)
SEWN = {k for k, i in KINDS.items() if 2 <= i <= 8 or i >= 12}
EXTRAS = ('tee', 'openblanket')              # what else is worn shades the rest, and is off when they swim
REACH = .06       # metres in the largest number of a morph
SPAN = .35        # of a point of a hair, from the joint of the head
BOLT = 2.         # of a place on a piece of cloth
SHEET = np.array([.700, .285, 1.000, .755])  # the head on the body's texture sheet
LINED = .035      # metres from a hem to where nobody sees the inner side of a shirt
LEVELS = (.0003, .0006, .0012, .003)         # metres by which a thinner surface may be off. The last is for shadows.
APART = None      # with a number, such as 8, the last level has the inner side of cloth only at its very edge and where light comes in, and is so many times more exact there.
EDGE, DARK = .014, .30        # metres from the edge to where the last level then leaves the inner side out, and the shade it has to have
FACE, HANDS = 1200/768, 370/768              # height by width on Maj.jpg, one above the other, the relief to the right. `skin` in Near.metal has the same.
# Maj's own colours: her eyes at the pupil and at the rim, her darkest hair and a white one.
IRIS, TONES = ((.150, .135, .100), (.130, .178, .205)), ((.048, .042, .038), (.40, .395, .385))
POINT = np.dtype([('p', '<f4', 3), ('n', '<u4'), ('w', 'u1', 4), ('j', 'u1', 4), ('st', '<i2', 2), ('c', 'u1', 4),
                  ('e', 'u1', 4), ('m', '<u2'), ('o', '<u2')])
HAIR = np.dtype([('p', '<i2', 3), ('m', '<u2'), ('n', 'i1', 3), ('a', 'u1'), ('w', 'u1'), ('f', 'u1'), ('t', 'u1'), ('s', 'u1')])
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
byte = lambda x: np.round(np.clip(x, 0, 1)*255).astype('u1')


def normals(p, t):
    """The mean direction at each point, one for all points in the same place."""
    group = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel()
    n = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    out = np.zeros((group.max()+1, 3))
    for i in range(3):
        np.add.at(out, group[t[:, i]], n)
    return unit(out)[group]


def folded(n):
    """A direction as a place on a square, in 16 bits each way. `unfolded` in Near.metal reads it."""
    n = n/abs(n).sum(1, keepdims=True)
    q = np.where(n[:, 2:] < 0, (1-abs(n[:, 1::-1]))*np.where(n[:, :2] < 0, -1, 1), n[:, :2])
    return np.round((q*.5+.5)*65535).astype(int)


def lining(p, n, t, hem, skin, out):
    """Which points lie on the inner side of cloth that has two, a millimetre or so apart. `out` is the way out of `skin`.
    The two sides only meet at the hems. Each is judged as a whole, for under an arm the nearest skin is that of the arm.
    Where that is not clear, nothing counts as inner."""
    d, near = cKDTree(p).query(p, k=24, distance_upper_bound=.003)
    there = np.isfinite(d)
    way = p[np.where(there, near, 0)]-p[:, None]
    there &= ((n[np.where(there, near, 0)]*n[:, None]).sum(2) < -.6) & ((way*n[:, None]).sum(2) < -.0001)
    first = there.argmax(1)
    way = way[np.arange(len(p)), first]
    up = out[cKDTree(skin).query(p+way/2)[1]]
    both, inner = there.any(1), (way*up).sum(1) > 0
    one = np.unique(np.round(p*2e5).astype(int), axis=0, return_inverse=True)[1].ravel()
    sides = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    # beach.py lays the inner side of a shirt behind the outer one, point for point. They meet at the neck, too.
    apart = np.where(both, near[np.arange(len(p)), first]-np.arange(len(p)), 0)
    step = np.bincount(apart[apart > 0], minlength=1)
    if both.any() and step.max() > .4*both.sum():
        side = np.where(apart == step.argmax(), 0, np.where(apart == -step.argmax(), 1, 2+(np.arange(len(p)) >= step.argmax())))
    else:
        sides = one[sides[(hem[sides] > .004).all(1)]]
        side = connected_components(coo_matrix((np.ones(len(sides)), sides.T), (one.max()+1,)*2))[1][one]
    share = np.bincount(side[both], inner[both], side.max()+1)/np.maximum(np.bincount(side[both], minlength=side.max()+1), 1)
    return both, both & (share[side] > .8)


class Pile:
    """Points, triangles and expressions, one piece on the other."""
    def __init__(self):
        self.points, self.triangles, self.morphs, self.report, self.part, self.hidden = [], [], [], [], [], []

    def add(self, kind, p, n, w, st, t, tone, extra, morph=None, seen=None, closed=None, part='', under=()):
        """Leave out what is always covered and what no triangle uses, and number the rest. `part` is what shows
        the piece, if it is not always on, and `under` the parts that hide some of its points."""
        if seen is not None:
            t = t[seen[t].any(1)]
        used, t = np.unique(t, return_inverse=True)
        t = t.reshape(-1, 3)
        w = np.broadcast_to(w, (len(p), 27))[used]
        order = np.argsort(-w, axis=1)[:, :4]
        four = np.take_along_axis(w, order, 1)
        four = np.round(four/four.sum(1)[:, None]*255).astype(int)
        four[:, 0] += 255-four.sum(1)
        v = np.zeros(len(used), POINT)
        v['p'] = p[used]
        q = np.round(np.clip(unit(n[used]), -1, 1)*511).astype(int) & 1023
        v['n'] = q[:, 0] | q[:, 1] << 10 | q[:, 2] << 20
        v['w'], v['j'] = four, order
        v['st'] = np.round(np.clip(st[used], -1, 1)*32767)
        # The square root keeps the steps between dark colours small.
        v['c'][:, :3] = byte(np.sqrt(np.clip(np.broadcast_to(tone, (len(p), 3))[used], 0, 1)))
        v['c'][:, 3] = KINDS[kind]
        for i, x in enumerate(extra):
            v['e'][:, i] = byte(np.broadcast_to(x, len(p))[used])
        if closed is not None:
            q = folded(unit(closed[used]))
            v['e'][:, 2], v['e'][:, 3], v['o'] = q[:, 0] & 255, q[:, 0] >> 8, q[:, 1]
        v['m'] = 65535
        if morph is not None:
            moved = np.abs(morph[used]).max((1, 2)) > 2e-5
            v['m'][moved] = np.arange(moved.sum())+sum(map(len, self.morphs))
            self.morphs.append(np.round(np.clip(morph[used][moved]/REACH, -1, 1)*32767).astype('<i2'))
        self.triangles.append(t+sum(map(len, self.points)))
        self.points.append(v)
        self.report.append((kind, len(v), len(t)))
        self.part.append(part)
        self.hidden.append({k: x[used] for k, x in dict(under).items()})
        back = np.full(len(p), 65535)
        back[used] = v['m']
        return back


def thinner(job):
    """One piece at every level. The face has to hold with closed eyes and an open mouth as well."""
    kind, v, t, m, joined, close, inside, edge = job
    if not len(t):
        return [np.zeros((0, 3), int) for _ in LEVELS]
    used, f = np.unique(t, return_inverse=True)
    x = v[used]
    p, n = x['p'].astype(float), np.stack([(x['n'] >> i & 1023).astype(int) for i in (0, 10, 20)], 1)
    shapes = [p]
    if kind == 'head':
        moved = np.zeros((len(p), len(MORPHS), 3))
        on = x['m'] != 65535
        moved[on] = m[x['m'][on]]/32767*REACH
        shapes += [p+moved[:, MORPHS.index('blink')], p+.6*moved[:, MORPHS.index('jaw')]+.5*moved[:, MORPHS.index('purse')]]
    values = [np.where(n > 511, n-1024, n)/511*.004, x['c'][:, :3]/255*.004, x['e'][:, :1]/255*.004]
    if kind in SEWN:
        # Stripes and stitches hang on the place along the cloth.
        values += [x['st']/32767*BOLT*.4, x['e'][:, 1:3]/255*.08*.4]
    # Where the head goes over into the chest both sides must keep the same points, or gaps show between them.
    # Two sides of the same cloth must not come through each other.
    dear = np.where(joined[used], 1e4, np.where(close[used], 2.5, 1))
    values, f = np.concatenate(values, 1), f.reshape(-1, 3)
    found = coarser(shapes, f, values, LEVELS, dear)
    if APART and inside[used].any():
        # Three millimetres are more than there are between the two sides. From afar the inner one came through in black specks.
        out = inside[used][f].all(1) & (edge[used][f].mean(1) > EDGE) & (x['e'][:, 0][f].mean(1) < DARK*255)
        exact = edge[used] < 2*EDGE
        exact[f[inside[used][f].all(1) & ~out]] = True
        found[-1] = coarser(shapes, f[~out], values, LEVELS[-1:], np.where(exact, np.maximum(dear, APART), dear))[0]
    return [used[a] for a in found]


def main(name):
    from PIL import Image
    folder = work/name
    made, cloth, shade = (np.load(folder/(x+'.npz')) for x in ('figure', 'cloth', 'shade'))
    limbs = [r for r in ('arms', 'torso', 'legs') if r+'_p' in made]
    pieces = {'head': made['head_p'], **{r: made[r+'_p'] for r in limbs}, **{f'cloth{i}': cloth[f'p{i}'] for i in range(len(cloth['names']))}}
    if any(k not in shade or len(shade[k]) != len(p) for k, p in pieces.items()):
        sys.exit('The shade belongs to an earlier version of the pieces. Run shade.py again.')
    joint = np.array(json.loads((stage/'Cast.json').read_text())['people'][name]['rest'])[4]
    head = np.zeros((1, 27))
    head[0, 4] = 1
    pile = Pile()
    tell = np.stack([made['head_'+m] for m in MORPHS], 1)
    uv = (made['head_uv']-SHEET[:2])/(SHEET[2:]-SHEET[:2])
    # When the lids close, their surface turns and comes out of its fold.
    shut = made['head_p']+made['head_blink']
    turned = unit(made['head_n']+normals(shut, made['head_t'])-normals(made['head_p'], made['head_t']))
    # The sheet covers head and throat. Below it the skin has the colour of its points.
    # clothes.py knows which skin is always under cloth, whatever the joints do.
    # Nobody is ever without what they swim in: no file may hold the skin beneath it.
    if 'torso' in limbs and not (cloth['torso_under'].mean() > .15 and 'swim' in {str(cloth[f'kind{i}']) for i in range(len(cloth['names']))}):
        sys.exit('The swimwear is missing, or the mask of the skin beneath it. Run beach.py first.')
    off = lambda r: {k: cloth[f'{r}_under_{k}'] for k in EXTRAS if f'{r}_under_{k}' in cloth}
    bare = lambda k: shade[k+'_bare'] if k+'_bare' in shade else shade[k]
    morph_of = pile.add('head', made['head_p'], made['head_n'], made['head_w'], uv*.5, made['head_t'], made['head_tint'],
                        [shade['head'], shade['head_closed']], tell, shade['head_seen'] & ~cloth['head_under'], turned, under=off('head'))
    for r in limbs:
        pile.add('arm', made[r+'_p'], made[r+'_n'], made[r+'_w'], made[r+'_uv'], made[r+'_t'], made[r+'_tint'], [shade[r], bare(r)],
                 seen=shade[r+'_seen'] & ~cloth[r+'_under'], under=off(r))
    skin_, out = (np.concatenate([made[r+x] for r in ['head']+limbs]) for x in ('_p', '_n'))
    close, inside, edge, before = [], [], [], sum(map(len, pile.points))
    for i, piece in enumerate(cloth['names']):
        both, inner = lining(cloth[f'p{i}'], cloth[f'n{i}'], cloth[f't{i}'], cloth[f'hem{i}'], skin_, out)
        faces = cloth[f't{i}'][~(inner & (cloth[f'hem{i}'] > LINED))[cloth[f't{i}']].all(1)]
        pile.add(str(cloth[f'kind{i}']), cloth[f'p{i}'], cloth[f'n{i}'], cloth[f'w{i}'], cloth[f'st{i}']/BOLT, faces,
                 cloth[f'tone{i}'], [shade[f'cloth{i}'], cloth[f'hem{i}']/.08, cloth[f'seam{i}']/.08, bare(f'cloth{i}')], seen=shade[f'cloth{i}_seen'],
                 part=str(cloth[f'part{i}']) if f'part{i}' in cloth else '')
        shown = np.unique(faces[shade[f'cloth{i}_seen'][faces].any(1)])
        close.append((both & (cloth[f'hem{i}'] < LINED+.005))[shown])
        inside.append((cloth[f'side{i}'] < .5 if f'side{i}' in cloth else inner)[shown])
        edge.append(cloth[f'hem{i}'][shown])
    eyes, centres = made['Eyes_p'], made['eye_centres']
    side = (eyes[:, 0] > 0).astype(int)
    front = made['Eyes_t'][made['Eyes_m'] != 2]
    pile.add('eye', eyes, unit(eyes-centres[side]), head, np.zeros((len(eyes), 2)), front,
             made['Eyes_tint'], [shade['Eyes'], side])
    # The lower teeth and the tongue go down with the jaw, as the chin before them does.
    teeth = made['Teeth_p']
    low = teeth[made['lower_teeth'].astype(bool)]
    chin = low[low[:, 1].argmin()]+[0, -.010, -.040]
    follow = tell[np.argmin(((made['head_p']-chin)**2).sum(1))]*np.array([1, 0, 0, 0, .3]+[0]*6)[:, None]
    # The poses are made with the mouth shut, where nothing sees them. They grow darker inwards instead.
    for piece, kind, sinks in (('Teeth', 'tooth', made['lower_teeth']), ('Tongue', 'tongue', 1)):
        p = made[piece+'_p']
        pile.add(kind, p, made[piece+'_n'], head, np.zeros((len(p), 2)), made[piece+'_t'], made[piece+'_tint'], [np.interp(p[:, 1], [teeth[:, 1].min(), teeth[:, 1].max()], [.9, .15])],
                 follow[None]*np.broadcast_to(sinks, len(p))[:, None, None])
    v, t, m = np.concatenate(pile.points), np.concatenate(pile.triangles), np.concatenate(pile.morphs)
    skin = np.repeat([kind in ('head', 'arm') for kind, _, _ in pile.report], [n for _, n, _ in pile.report])
    owner = np.repeat(np.arange(len(pile.report)), [n for _, n, _ in pile.report])
    place = np.unique(np.round(v['p']*1e5).astype(int), axis=0, return_inverse=True)[1].ravel()
    low, high = np.full(len(v), len(v)), np.full(len(v), -1)
    np.minimum.at(low, place[skin], owner[skin])
    np.maximum.at(high, place[skin], owner[skin])
    joined = skin & (low[place] < high[place])
    close, inside, edge = (np.concatenate([np.zeros(before, x[0].dtype), *x, np.zeros(len(v)-before-sum(map(len, x)), x[0].dtype)]) for x in (close, inside, edge))
    with Pool() as pool:
        thin = pool.map(thinner, [(kind, v, x, m, joined, close, inside, edge) for (kind, _, _), x in zip(pile.report, pile.triangles)], 1)
    # Cut into parts only now, so that the skin at the edge of a shirt is the same with it and without it.
    lots, first = {}, 0
    for x, part, hidden, piece in zip(thin, pile.part, pile.hidden, pile.points):
        for i, f in enumerate(x):
            left = np.ones(len(f), bool)
            for other, on in hidden.items():
                away = on[f-first].all(1)
                lots.setdefault((part, other), [[] for _ in LEVELS])[i].append(f[left & away])
                left &= ~away
            lots.setdefault((part, ''), [[] for _ in LEVELS])[i].append(f[left])
        first += len(piece)
    lots = {k: [np.concatenate(x) if x else np.zeros((0, 3), int) for x in v] for k, v in sorted(lots.items())}
    levels = [x for v in lots.values() for x in v]
    places = np.concatenate([[0], np.cumsum([len(x) for x in levels])])
    parts = [dict(on=on, off=off_, levels=[[e, int(places[n*len(LEVELS)+i])*3, len(x)*3] for i, (e, x) in enumerate(zip(LEVELS, v))])
             for n, ((on, off_), v) in enumerate(lots.items())]

    strands, starts, tones = [], [], {}
    for source in ('fine', 'hair'):
        h = np.load(folder/(source+'.npz'))
        tones[source] = np.asarray(h['colours'] if 'colours' in h else TONES).tolist()
        start = h['start']
        # The down on the cheeks is a thirtieth of a pixel wide at the nearest place anybody stands. It stays out.
        seen = h['kind'][start[:-1]] < 3
        keep = np.repeat(seen, np.diff(start))
        start = np.r_[0, np.cumsum(np.diff(start)[seen])]
        h = {k: h[k][keep] for k in ('points', 'kind', 'width', 'seed', 'tone', 'out', 'open', 'sway')+(('root',) if source == 'fine' else ())}
        kind = h['kind']
        x = np.zeros(len(h['points']), HAIR)
        x['p'] = np.round(np.clip(h['points']/SPAN, -1, 1)*32767)
        x['m'] = 65535
        own = kind > 0
        # Only what grows on the face follows it.
        if own.any():
            x['m'][own] = morph_of[h['root'][own].astype(int)]
        x['n'] = np.round(np.clip(unit(h['out']), -1, 1)*127)
        x['a'], x['t'], x['s'] = byte(h['open']), byte(h['tone']), byte(h['seed'])
        x['w'] = byte(h['width']/.0005)
        begins, ends = np.zeros(len(x), bool), np.zeros(len(x), bool)
        begins[start[:-1]], ends[start[1:]-1] = True, True
        x['f'] = kind.astype(int)+4*begins+8*ends+16*np.round(np.clip(h['sway'], 0, 1)*15).astype(int)
        strands.append(x)
        starts.append(start)
        print(source, len(start)-1, 'hairs', len(x), 'points')
    # Lashes and brows come first and are always drawn whole. Of the rest any part will do.
    order = starts[1]
    share = [int(order[round((len(order)-1)*k/20)])+len(strands[0]) for k in range(21)]
    blocks = dict(points=v, morphs=m, triangles=np.concatenate(levels).astype('<u4'), strands=np.concatenate(strands))
    about, at, data = {}, 0, []
    for k, x in blocks.items():
        raw = x.tobytes()
        about[k] = [at, len(raw)]
        raw += bytes(-len(raw) % 16)
        data.append(raw)
        at += len(raw)
    about.update(head=joint.tolist(), down=np.load(folder/'hair.npz')['down'].tolist(), eyes=centres.tolist(), fine=len(strands[0]), share=share,
                 parts=parts, iris=np.asarray(made['iris'] if 'iris' in made else IRIS).tolist(), tones=tones['hair'], brows=tones['fine'])
    rows = []
    wide = Image.open(folder/'skin.png').width
    for sheet, tall in (('skin', FACE), ('hands', HANDS)):
        image, size = Image.open(folder/(sheet+'.png')), (wide, round(wide*tall))
        # Colour and relief are made smaller apart, or the relief would count as transparency.
        colour, relief = (np.array(x.resize(size, Image.LANCZOS)) for x in (Image.fromarray(np.array(image)[..., :3]), image.getchannel(3)))
        rows.append(np.concatenate([colour, np.repeat(relief[..., None], 3, 2)], 1))
    atlas = np.concatenate(rows)
    title = name.capitalize()
    Image.fromarray(atlas).save(stage/(title+'.jpg'), quality=93, subsampling=0)
    (stage/(title+'.bin')).write_bytes(b''.join(data))
    (stage/(title+'.json')).write_text(json.dumps(about)+'\n')
    for kind, a, b in pile.report:
        print(kind.ljust(9), a, 'points', b, 'triangles')
    print(len(t), 'triangles, thinner', {'+'.join(filter(None, (k[0], k[1] and 'not '+k[1]))) or 'always': [len(x) for x in v] for k, v in lots.items()}, {k: about[k][1]//1000 for k in blocks}, 'kB;', at//1000, 'kB and', (stage/(title+'.jpg')).stat().st_size//1000, 'kB of skin')


if __name__ == '__main__':
    main(sys.argv[1])
