"""Where people put their feet at the boathouses, and where the things are that they take hold of.

The ground is that of land.py, which needs Blender. It is kept as a table, so that acts.py can also run
without. Everything is in metres in the world, as in README.md, unless it says "trailer".

    blender -b --factory-startup -P Tools/Boathouses/ground.py       # after land.py has changed
"""
from pathlib import Path
import math, sys
import numpy as np
sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
root = here.parents[1]
KEPT = root/'work/tmp/boathouses/people/ground.npz'
X, Y = np.arange(-15, 12.01, .05), np.arange(-19, .01, .05)
FLOOR, STAGE = .50, .42
_table = None


def table():
    """How high the ground lies every five centimetres."""
    global _table
    if _table is None:
        if not KEPT.exists() or KEPT.stat().st_mtime < (here/'land.py').stat().st_mtime:
            print('! land.py is newer than the table of the ground. Run ground.py in Blender.')
        _table = np.load(KEPT)['z'].astype(float)
    return _table


def measure():
    """Ask land.py. Its `shore` is the one of the first beach: the shore.py in this folder paints the far
    shore as soon as it is imported, so this folder must come last."""
    sys.path[:0] = [str(root/'Tools'/n) for n in ('Opening', 'Evening', 'Shallows')]
    sys.path[:] = [p for p in sys.path if Path(p or '.').resolve() != here]+[str(here)]
    import land
    assert Path(land.shore.__file__).resolve().parent == root/'Tools/Opening'
    KEPT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(KEPT, z=land.relief(*np.meshgrid(X, Y)).astype('f4'))


def height(x, y, f=None):
    """The ground, the floor of the third shed and the planks along its wall."""
    t = table()
    x, y = np.asarray(x, float), np.asarray(y, float)
    a = np.clip((x-X[0])/.05, 0, len(X)-1.001)
    b = np.clip((y-Y[0])/.05, 0, len(Y)-1.001)
    i, j = a.astype(int), b.astype(int)
    a, b = a-i, b-j
    z = (t[j, i]*(1-a)+t[j, i+1]*a)*(1-b)+(t[j+1, i]*(1-a)+t[j+1, i+1]*a)*b
    z = np.where((x > 4.06) & (x < 8.34) & (y > -7.62) & (y < -2.38), FLOOR, z)
    return np.where((x > 4.25) & (x < 5.46) & (y >= -2.38) & (y < 3.2), STAGE, z)


def even(x, y, f=None):
    """The ground under the trailer in its own frame."""
    return np.zeros(np.broadcast(x, y).shape)


# ---------------------------------------------------------------- the doors

HINGE = {'west': np.array([4.80, -7.60, .52]), 'east': np.array([7.60, -7.60, .52])}
GRIP, LONG, BAR = 1.22, 1.39, 1.02    # along the leaf, and how high up on it
AJAR, WIDE = 11., 112.
GIVES, STANDS = 1.2, 3.2              # when the leaves let go and when they stand, from the start of elin.heave


def swung(t, first=0.):
    """How far a leaf stands open, in degrees. It is heavy: it sets off slowly, and comes to rest softly."""
    u = np.clip((np.asarray(t, float)-GIVES)/(STANDS-GIVES), 0, 1)**1.28
    return first+(WIDE-first)*u*u*(3-2*u)


def leaf(side, degrees):
    """The way along a leaf from its hinge, and the way out of its outer, red side."""
    a = np.radians(np.asarray(degrees, float))
    s = 1 if side == 'west' else -1
    o = np.zeros_like(a)
    return np.stack([s*np.cos(a), -np.sin(a), o], -1), np.stack([-s*np.sin(a), -np.cos(a), o], -1)


def on_leaf(side, degrees, along, up, off=0.):
    """A place on a leaf. `off` is how far out of its red side; its blue side is at -.05."""
    d, n = leaf(side, degrees)
    return HINGE[side]+d*np.asarray(along, float)[..., None]+n*np.asarray(off, float)[..., None]+np.multiply.outer(np.asarray(up, float), [0, 0, 1.])


# ---------------------------------------------------------------- the trailer

BOARD = .70                            # the upper edge of the boards round its bed
REAR, SIDE = -1.25, .675
FIRST = (np.array([6.75, -4.35, FLOOR]), math.radians(189))
LAST = (np.array([6.0, -12.55, None], object), math.radians(180))


def carried(where, p):
    """From the frame of the trailer to the world. `where` is its axle and its turn."""
    at, a = where
    at = np.array([at[0], at[1], height(at[0], at[1]) if at[2] is None else at[2]], float)
    c, s = math.cos(a), math.sin(a)
    return np.asarray(p, float)@np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]).T+at


if __name__ == '__main__':
    if 'bpy' in sys.modules:
        measure()
    for y in (-.4, -1.6, -7.4, -8.2, -9.35, -10.4, -13, -14.5, -15.7):
        print(y, [round(float(height(x, y)), 3) for x in (3.7, 5.5, 6.75, 7.2)])
