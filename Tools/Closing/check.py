"""Who goes into what: the outermost points of everybody's body against the room, the freezer, the trailer, each
other and the player, in every picture of every act.

    /usr/bin/python3 Tools/Closing/check.py [name ...]        # after acts.py. Boxes as in README.md
"""
import json, sys
from fnmatch import fnmatch
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
here = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(here), str(here.parent/'Cast'), str(here.parent/'Boathouses')]
import acts
from acting import BONES, load
from places import OUT, W, Y, ZERO, ground, trailer, freezer

YARD = {'south wall': ((2.08, -1.44, .2), (2.2, -.0, 2.6)), 'south wall, west': ((2.08, -3.3, .2), (2.2, -2.32, 2.6)), 'front wall': ((-2.1, -.12, .2), (2.2, .0, .98)), 'hatch counter': ((-1.27, -.22, .98), (1.27, -.06, 1.02)),
        'counter': ((-2.03, -2.70, .2), (-1.38, -.50, .98)), 'fridge': ((.56, -3.26, .2), (1.30, -2.74, 2.03)), 'bin': ((-1.12, -.54, .2), (-.88, -.30, .65)), 'stack': ((-.01, -3.08, .2), (.45, -2.76, .75)),
        'player at NICHE': ((1.50, -3.02, .2), (1.82, -2.70, 1.9)), 'leaf': ((2.02, -3.2, .2), (2.07, -2.32, 2.12))}
WORLD = {'table': ((-4.25, -5.85, .5), (-2.35, -4.25, 1.40)), 'bin outside': ((-8.22, -7.22, .6), (-7.84, -6.84, 1.6)), 'notice board': ((-2.6, -2.40, .5), (-.9, -2.2, 2.2)), 'player at TALK': ((-7.78, -8.94, .9), (-7.46, -8.62, 2.6))}
TRAILER = {'bed': ((-.675, -1.25, .50), (.675, 1.15, .783)), 'left wheel': ((-.89, -.35, 0), (-.705, .35, .635)), 'right wheel': ((.705, -.35, 0), (.89, .35, .635)), 'drawbar': ((-.035, 1.15, .43), (.035, 2.28, .485)),
           'handle': ((-.275, 2.535, .605), (.275, 2.565, .635)), 'jockey wheel': ((.045, 1.59, .1), (.105, 1.65, .745))}
FREEZER = {'freezer': ((-.31, -.625, .06), (.31, .625, 1.02))}
LOADED = {'freezer on it': ((-.31, -.625, .55), (.31, .625, 1.41))}
TOUCHES = {'hand_l', 'hand_r', 'fingers_l', 'fingers_r', 'tips_l', 'tips_r'}
TOGETHER = [('nils.breath', 'anders.breath'), ('nils.roll', 'anders.roll'), ('nils.rest', 'anders.tell', 'elin.listen'), ('nils.ready', 'anders.ready'), ('nils.wheel', 'anders.wheel'), ('nils.outside', 'anders.outside'), ('nils.strap', 'anders.strap')]


def skin(a):
    """All outermost points in every picture, and which bone each belongs to."""
    A = a.actor
    p, b = [], []
    for i in range(27):
        q = A.skin[i]-A.rest[i]
        p.append(a.p[:, i][:, None]+np.einsum('fab,kb->fka', a.r[:, i], q))
        b += [i]*len(q)
    return np.concatenate(p, 1), np.array(b)


def into(p, low, high):
    """How deep each point is inside a box, or below zero how far outside of it at most."""
    return np.minimum(p-np.asarray(low), np.asarray(high)-p).min(-1)


def main(names):
    made = load(OUT)
    use = [k for k in made if not names or any(fnmatch(k, n) or k.split('.')[0] == n for n in names)]
    skins = {k: skin(made[k]) for k in use}
    bad = 0
    for k in use:
        p, b = skins[k]
        n = len(p)
        y = np.concatenate([Y(p), p[..., 2:]-ZERO], -1)
        rows = []
        when = 'roll' if '.roll' in k else 'first' if '.breath' in k else 'last'
        tr = trailer() if when == 'roll' else trailer().held(0 if when == 'first' else -1, n)
        fz = freezer() if '.wheel' in k else freezer().held(-1 if '.outside' in k else 0, n)
        for name, (l, h) in YARD.items():
            if name == 'leaf' and '.wheel' not in k or name == 'player at NICHE' and '.wheel' not in k:
                continue
            rows.append((name, into(y, l, h)))
        for name, (l, h) in WORLD.items():
            rows.append((name, into(p, l, h)))
        local = np.einsum('fba,fkb->fka', tr.r[:n], p-tr.at[:n, None])
        for name, (l, h) in {**TRAILER, **(LOADED if '.strap' in k else {})}.items():
            rows.append((name, into(local, l, h)))
        if k.split('.')[1] in ('wheel', 'outside', 'ready', 'pack', 'watch'):
            local = np.einsum('fba,fkb->fka', fz.r[:n], p-fz.at[:n, None])
            rows += [(name, into(local, l, h)) for name, (l, h) in FREEZER.items()]
        hand = np.isin([BONES[i] for i in b], list(TOUCHES))
        for name, d in rows:
            d = d-np.where(hand, .025, 0)
            f, i = np.unravel_index(d.argmax(), d.shape)
            if d[f, i] > .012:
                on = np.flatnonzero((d > .012).any(1))
                print('%-15s %-17s %3.0f mm  %s at %.2f  (%.2f to %.2f s)' % (k, name, d[f, i]*1000, BONES[b[i]], f/30, on[0]/30, on[-1]/30))
                bad += 1
    for group in TOGETHER:
        for i in range(len(group)):
            for j in range(i):
                if group[i] in use and group[j] in use:
                    (p, a), (q, b) = skins[group[i]], skins[group[j]]
                    near_ = []
                    for f in range(0, max(len(p), len(q)), 3):
                        u, v = p[f % len(p)], q[f % len(q)]
                        d, k_ = cKDTree(v).query(u)
                        m = d.argmin()
                        near_.append((d[m], BONES[a[m]], BONES[b[k_[m]]], f/30))
                    m = min(near_)
                    print('%s and %s come within %.0f mm: %s and %s at %.2f' % (group[i], group[j], m[0]*1000, *m[1:]))
    for k in use:
        if '.roll' in k or '.off' in k or '.over' in k:
            d = np.linalg.norm(made[k].p[:, 0, :2]-[-7.62, -8.78], axis=1)
            print('%s is %.2f m from TALK at %.2f' % (k, d.min(), d.argmin()/30))
    print('nothing goes into anything' if not bad else '%d to look at' % bad)


if __name__ == '__main__':
    main(sys.argv[1:])
