"""People of the lake at the distance of a conversation: what the steps in this folder share.

Somebody here is the same person as in Tools/Cast/cast.py: the same body, proportions and 27
joints, so every act fits. Only what covers them is made anew, finely enough for two metres.
README.md tells the order of the steps.

Import it inside Blender, after its folder has been put on sys.path:

    from common import *
    person = tailor('maj')
"""
from pathlib import Path
import json, math, sys
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[2]
stage = root/'Sources/Kitchen/Stage'
steps = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
PAIRED = ('eyes', 'cheek', 'ears')

# Every act somebody is seen in close up, with the folder it is kept in.
ACTS = {'maj': [('Pier', 'maj.tell'), ('Pier', 'maj.turn'), ('Pier', 'maj.wall'), ('Pier', 'maj.call'),
                ('Morning', 'maj.counter'), ('Morning', 'maj.tell')],
        'sara': [('Pier', 'sara.'+a) for a in ('watch', 'hold', 'thank', 'names', 'leave')],
        'johan': [('Pier', 'johan.'+a) for a in ('bench', 'names', 'leave')],
        'anders': [('Pier', 'anders.bench')],
        'police': [('Pier', 'police.'+a) for a in ('listen', 'turn', 'wall')]}
# And what the bathers do in the lake and on the sand, in no more than what they swim in.
BARE = {'sara': [('Pier', 'sara.'+a) for a in ('stand', 'alarm', 'reach', 'kneel', 'shiver')],
        'johan': [('Pier', 'johan.'+a) for a in ('stand', 'run', 'reach', 'press', 'sit')],
        'anders': [('Pier', 'anders.'+a) for a in ('sit', 'rise', 'call', 'stand')]}
# The parts of the wardrobe that are on in an act: what Person.wears says there.
WEARS = {'sara.watch': ('openblanket', 'unfastened'), 'sara.hold': ('openblanket', 'unfastened'), 'sara.thank': ('openblanket', 'watch'),
         'sara.names': ('openblanket', 'watch'), 'sara.leave': ('openblanket', 'watch'),
         **{f'johan.{a}': ('tee',) for a in ('bench', 'names', 'leave')}, 'anders.bench': ('tee',)}


class Person:
    """One person with the definitions of cast.py: `it.body`, `it.human`, `it.wardrobe`, `it.styles`, and
    its functions (`it.condense`, `it.garment`, `it.drape`, `it.cloth`, ...) are attributes."""
    def __init__(it, name, face=None):
        it.name = name
        it.face = face or {}
        path = root/'Tools/Cast/cast.py'
        source = path.read_text().split("\nif __name__=='__main__':")[0]
        # Only this person's rig is worked out. cast.py writes them all to a file, which is skipped too.
        head, rest = source.split('\nrigs={name:rigged(')
        rest = rest[rest.index('\nSKIN,CLOTH,HAIR,EYE='):]
        code = head+f'\nrigs={{n:rigged(p["shape"],p["height"],p.get("belly",0)) for n,p in PEOPLE.items() if n=={name!r}}}\n'+rest
        space = dict(__file__=str(path), __name__='cast')
        argv, sys.argv = sys.argv, sys.argv[:1]
        exec(compile(code, str(path), 'exec'), space)
        sys.argv = argv
        it.space = space
        it.__dict__.update({k: v for k, v in space.items() if not k.startswith('__')})
        it.name = name
        it.look = space['PEOPLE'][name]
        it.height = it.look['height']
        it.k = it.height/1.70
        it.scale = it.height/np.ptp(it.body.shaped(it.look['shape'])[:, 2])
        it.joints, it.plain = it.rigs[name]
        it.rest = np.array([it.joints[b] for b in it.BONES])
        # The acts are made for the joints in Cast.json. These have to be the same.
        kept = np.array(json.loads((stage/'Pier/Cast.json').read_text())['people'][name]['rest'])
        assert abs(kept-it.rest).max() < 2e-4, 'the joints are not those of Cast.json'
        it.folder = root/'work/near'/name
        it.folder.mkdir(parents=True, exist_ok=True)
        it.index = it.numbered()
        it.change = it.featured()
        it.near = KDTree(len(it.body.base))
        for i, v in enumerate(it.plain(it.body)):
            it.near.insert(Vector(v), i)
        it.near.balance()

    def featured(it):
        """How far each point of the body moves for the face in `face`: MakeHuman targets by kind."""
        change = np.zeros_like(it.body.base)
        for kind, names in it.face.items():
            for name, amount in names.items():
                for side in ('l-', 'r-') if kind in PAIRED else ('',):
                    change += amount*it.scale*it.expression(side+name, it.index, kind)
        z, neck = it.plain(it.body)[:, 2], it.joints['neck'][2]
        return change*it.smooth(neck-.01*it.k, neck+.045*it.k, z)[:, None]

    def place(it, asset):
        """A mesh of the body, or hair or a garment made for it, on this person, in the rest pose in metres."""
        q = it.plain(asset)
        if asset is it.body:
            return q+it.change
        if asset not in it.human.values() and asset not in it.styles.values():
            return q
        if asset is it.human['Eyes']:
            # An eye keeps its form and goes along whole.
            for s in (-1, 1):
                own = q[:, 0]*s > 0
                c = q[own].mean(0)
                q[own] += np.mean([it.change[i] for _, i, _ in it.near.find_n(Vector(c+[0, -.012*it.k, 0]), 60)], 0)
            return q
        return q+np.array([np.mean([it.change[i] for _, i, _ in it.near.find_n(Vector(v), 4)], 0) for v in q])

    def levels(it, o, count):
        """Coordinates of a mesh after subdivision, for any shape that is put on it."""
        m = o.modifiers.new('Finer', 'SUBSURF')
        m.levels = m.render_levels = count
        m.boundary_smooth = 'ALL'

        def of(a):
            it.put(o, a)
            bpy.context.view_layer.update()
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            b = np.empty(3*len(e.data.vertices), 'f')
            e.data.vertices.foreach_get('co', b)
            return b.reshape(-1, 3).astype(float)
        return of

    def moment(it, act, seconds, where='Pier'):
        """The 27 joint matrices (4x4) at one moment of an act. She is turned to face -y with her hips where
        they are at rest. `it.skinned(m, w, p)` carries points of the rest pose there, and `back` returns them."""
        it.space['acts_from'] = stage/where
        return it.space['posed'](act, seconds, it.joints)[0]

    def back(it, p, w, m):
        """Points made on a pose, returned to the rest pose through their own blend of joints."""
        blend = np.einsum('ij,jkl->ikl', w, m)
        return np.einsum('ikl,il->ik', np.linalg.inv(blend), np.column_stack([p, np.ones(len(p))]))[:, :3]


def tailor(name, face=None):
    return Person(name, face)


def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def smooth(a, b, x):
    k = np.clip((x-a)/(b-a), 0, 1)
    return k*k*(3-2*k)
