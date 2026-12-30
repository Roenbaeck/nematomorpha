"""Somebody at the distance of a conversation, as the game reads them.

    /usr/bin/python3 Tools/Near/pack.py maj

Gathers what the other steps left in work/near/<name> and writes Maj.bin, Maj.json and Maj.jpg beside the
rest of the beach. Near.swift and Near.metal read them, and describe the same layout.
"""
from pathlib import Path
import json
import sys
import numpy as np

root = Path(__file__).resolve().parents[2]
work = root/'work/near'
stage = root/'Sources/Kitchen/Stage/Pier'
MORPHS = ('jaw', 'purse', 'wide', 'press', 'lower', 'blink', 'slit', 'brow', 'knit', 'left', 'down')
KINDS = dict(head=0, arm=1, stripes=2, apron=3, trousers=4, leather=5, wool=6, button=7, tape=8, eye=9, tooth=10, tongue=11)
REACH = .06       # metres in the largest number of a morph
SPAN = .35        # of a point of a hair, from the joint of the head
BOLT = 2.         # of a place on a piece of cloth
SHEET = np.array([.700, .285, 1.000, .755])  # the head on the body's texture sheet
FACE, HANDS = (768, 1200), (768, 370)        # on Maj.jpg, one above the other, the relief to the right. `skin` in Near.metal has the same.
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


class Pile:
    """Points, triangles and expressions, one piece on the other."""
    def __init__(self):
        self.points, self.triangles, self.morphs, self.report = [], [], [], []

    def add(self, kind, p, n, w, st, t, tone, extra, morph=None, seen=None, closed=None):
        """Leave out what is always covered and what no triangle uses, and number the rest."""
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
        back = np.full(len(p), 65535)
        back[used] = v['m']
        return back


def main(name):
    from PIL import Image
    folder = work/name
    made, cloth, shade = (np.load(folder/(x+'.npz')) for x in ('figure', 'cloth', 'shade'))
    pieces = {'head': made['head_p'], 'arms': made['arms_p'], **{f'cloth{i}': cloth[f'p{i}'] for i in range(len(cloth['names']))}}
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
    morph_of = pile.add('head', made['head_p'], made['head_n'], made['head_w'], uv*.5, made['head_t'], made['head_tint'],
                        [shade['head'], shade['head_closed']], tell, shade['head_seen'] & ~cloth['head_under'], turned)
    pile.add('arm', made['arms_p'], made['arms_n'], made['arms_w'], made['arms_uv'], made['arms_t'], made['arms_tint'], [shade['arms']],
             seen=shade['arms_seen'] & ~cloth['arms_under'])
    cut = [len(pile.points)]
    for i, piece in enumerate(cloth['names']):
        pile.add(str(cloth[f'kind{i}']), cloth[f'p{i}'], cloth[f'n{i}'], cloth[f'w{i}'], cloth[f'st{i}']/BOLT, cloth[f't{i}'],
                 cloth[f'tone{i}'], [shade[f'cloth{i}'], cloth[f'hem{i}']/.08, cloth[f'seam{i}']/.08], seen=shade[f'cloth{i}_seen'])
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

    strands, starts = [], []
    for source in ('fine', 'hair'):
        h = np.load(folder/(source+'.npz'))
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
    blocks = dict(points=v, morphs=m, triangles=t.astype('<u4'), strands=np.concatenate(strands))
    about, at, data = {}, 0, []
    for k, x in blocks.items():
        raw = x.tobytes()
        about[k] = [at, len(raw)]
        raw += bytes(-len(raw) % 16)
        data.append(raw)
        at += len(raw)
    about.update(head=joint.tolist(), down=np.load(folder/'hair.npz')['down'].tolist(), eyes=centres.tolist(), fine=len(strands[0]), share=share)
    rows = []
    for sheet, size in (('skin', FACE), ('hands', HANDS)):
        image = Image.open(folder/(sheet+'.png'))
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
    print(len(t), 'triangles', {k: about[k][1]//1000 for k in blocks}, 'kB;', at//1000, 'kB and', (stage/(title+'.jpg')).stat().st_size//1000, 'kB of skin')


if __name__ == '__main__':
    main(sys.argv[1])
