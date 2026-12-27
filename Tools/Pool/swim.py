"""Monday in lane one. Retarget CMU 125_06, with an open turn at each wall."""
from pathlib import Path
from math import pi
import json
import sys
import numpy as np
from scipy.interpolate import PchipInterpolator

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/Cast'))
from acting import (Actor, Frames, Take, T, RATE, about, clock, dot, ease, flat, limb, mul, nod, partway,
                    quat, save, swing, tip, yaw)

lane = 1.29
actor = Actor('sara')
forward = yaw(pi/2)


def pose(pitch, look, arms, legs, turn=0):
    """Key poses at the wall. Tilt measured forward from upright.
    Aim limbs in lane coordinates, retaining the proportions of the actual rig."""
    r = np.tile(forward@nod(pitch), (27, 1, 1))
    r[3] = forward@nod(.5*(pitch+look))
    r[4] = forward@nod(look)
    for side, offset in [(-1, 0), (1, 11)]:
        def point(i, j, goal, base):
            x, y, z = goal
            d = actor.rest[j+offset]-actor.rest[i+offset]
            return swing(base@d, [x, side*y, z])@base
        upper, lower = arms
        hip, knee = legs
        r[6+offset] = point(6, 7, upper, forward)
        r[7+offset] = point(7, 9, lower, r[6+offset])
        r[8+offset] = partway(r[6+offset], r[7+offset], .5)
        r[9+offset:12+offset] = point(9, 10, lower, r[7+offset])
        r[12+offset] = point(12, 13, hip, forward)
        r[13+offset] = point(13, 14, knee, forward)
        r[14+offset:16+offset] = forward@nod(2.48 if pitch > 1.25 else 1.17)
    return yaw(turn)@r


def interpolate(t, *keys):
    rotations = np.tile(keys[0][1], (len(t), 1, 1, 1))
    for (a, start), (b, end) in zip(keys, keys[1:]):
        section = t >= a
        u = ease(a, b, t[section])
        shape = rotations[section].shape
        rotations[section] = partway(np.broadcast_to(start, shape), np.broadcast_to(end, shape), u[:, None])
    return rotations


def path(t, *keys):
    points = np.array(keys)
    return PchipInterpolator(points[:, 0], points[:, 1:], axis=0)(t)


def blend_stroke(keys, stroke, weight):
    # A rotating upper arm can cross 180 degrees relative to the glide in
    # the middle of a dissolve. Keep one arc throughout each transition.
    r = np.where((weight == 1)[:, None, None, None], stroke, keys)
    moving = np.flatnonzero((weight > 0) & (weight < 1))
    for segment in np.split(moving, np.where(np.diff(moving) > 1)[0]+1):
        q = quat(T(keys[segment])@stroke[segment])
        flips = np.where(dot(q[1:], q[:-1]) < 0, -1, 1)
        q[1:] *= np.cumprod(flips, axis=0)[:, :, None]
        q *= np.where(q[len(q)//2, :, 3:] < 0, -1, 1)
        v = q[:, :, :3]
        angle = 2*np.arctan2(np.linalg.norm(v, axis=-1), q[:, :, 3])
        r[segment] = keys[segment]@about(v, angle*weight[segment, None])
    return r


def crawl(t):
    # Keep the roll, reaches, kicks and their changing cadence. The recording is in
    # place. Its leading 14 s include getting into position on the support.
    seconds = 15.33+(t-1.65)*1.018
    take = Take(actor, '125_06', np.clip(seconds, 14.55, 35.25))
    take.place([0., 0.], take.face+pi/2)
    take.free[:] = 1
    take.marks = {}
    frames = take.settle(flat, height=(-.11, 1))
    r = frames.r
    # On right recoveries turn the head after the shoulder and settle before entry.
    breath = sum(np.exp(-((seconds-s)/.296)**2) for s in [15.76, 19.10, 22.60, 26.11, 29.63, 32.98])
    r[:, 3] = nod(-.48*breath)@r[:, 3]
    r[:, 4] = nod(-1.16*breath)@r[:, 4]
    # The support holds the hips steady. In water the hips ride higher with
    # the kick, and the arms clear the surface on the way forward.
    for i in [6, 17]:
        high = ease(-.18, .16, frames.p[:, i+1, 2])
        r[:, i] = tip(-.17*high)@r[:, i]
        r[:, i+1] = tip(-.19*high)@r[:, i+1]
    # The support tips her chest up out of the water. A swimmer lies flatter, looks at the
    # floor between breaths, and has the surface at the top of her forehead.
    flatter = tip(.048)
    frames.r = flatter@r
    root = frames.p[:, :1]
    frames.p = root+(frames.p-root)@flatter.T
    frames.r[:, 4] = tip(.07*(1-.7*np.minimum(breath, 1)))@frames.r[:, 4]
    return frames, breath


def entries(lap):
    """Where each wrist and foot strikes the surface, and how hard."""
    contacts = []
    for j in (9, 20, 15, 26):
        z = lap.p[:, j, 2]
        for i in np.flatnonzero((z[:-1] > 0) & (z[1:] <= 0)):
            fall = z[i]-z[i+1]
            u = z[i]/fall
            point = (1-u)*lap.p[i, j]+u*lap.p[i+1, j]
            speed = min(1., fall*RATE*.68)
            if j in (15, 26):
                speed *= .63
            contacts.append([point[0], point[1], (i+u)/RATE, speed])
    return np.round(sorted(contacts, key=lambda a: a[2]), 5).tolist()


def build():
    bent = ((.32, .19, -.94), (-1, -.06, -.22))
    kick = ((-1, .04, -.11), (-1, 0, -.04))
    wait = ((-.04, .25, -1), (.48, .1, -.84))
    sweep = ((.38, .56, -.79), (.96, -.31, .06))
    reach = ((.97, -.18, .08), (1, -.24, 0))
    rest = pose(.04, .21, wait, bent, -.07)
    tuck = pose(.77, .39, sweep, bent)
    glide = pose(1.53, 1.44, reach, kick)
    push = pose(1.34, 1.29, reach, ((-.8, .14, -.53), (-.97, 0, .23)))

    # At the opening hold the first frame until the player steps forward.
    s = clock(.8)
    start = interpolate(s, (0, rest), (.29, pose(.17, .3, sweep, bent)), (.8, tuck))
    start_root = path(s, (0, .763, lane, -.426), (.23, .707, lane, -.395), (.8, .415, lane, -.454))

    t = clock(22)
    stroke, breath = crawl(t)
    keys = interpolate(t, (0, tuck), (.32, push), (.56, glide), (20.88, glide),
        (21.16, pose(1.19, .62, ((1, .15, .12), (.94, -.18, -.22)), kick, .12)),
        (21.5, pose(.38, .1, sweep, ((.7, .07, -.7), (-.54, 0, -.76)), 1.1)),
        (21.78, pose(.32, .13, sweep, bent, 2.49)), (22, yaw(pi)@tuck))
    # Enter the capture on the left reach and come out of it on a right reach.
    weight = ease(.85, 1.72, t)*(1-ease(20.47, 21.08, t))
    r = blend_stroke(keys, stroke.r, weight)
    hips = path(t, (0, .415, lane, -.454), (.32, .796, lane, -.284),
        (.57, 1.248, lane, -.241), (1.66, 2.78, lane, -.120),
        (6, 7.59, lane, -.118), (16, 18.59, lane, -.119),
        (20.9, 23.807, lane, -.128), (21.22, 23.963, 1.25, -.206),
        (21.5, 24.36, 1.199, -.406), (21.78, 24.59, 1.257, -.386),
        (22, 24.585, lane, -.454))
    hips[:, 2] += weight*(.014*np.cos(t*7.26)+.019*breath)
    # The soles stay on the end wall until the legs extend. Release the
    # ankles last, pointing the toes only once they clear the tiles.
    root_pose = stroke.chain(r, hips)
    plant = ease(.015, .18, t)*(1-ease(.3, .46, t))
    for side, j in [(-1, 12), (1, 23)]:
        ankle = np.array([.066, lane+side*.15, -.626])
        leg, shin, _, _ = limb(*actor.rest[j:j+3], root_pose[:, j], ankle,
                               np.array([1., .07*side, -1.]), .82, forward)
        r[:, j] = partway(r[:, j], leg, plant)
        r[:, j+1] = partway(r[:, j+1], shin, plant)
        r[t < .53, j+2:j+4] = forward@nod(1.17+1.31*ease(.315, .53, t[t < .53]))[:, None]
    p = stroke.chain(r, hips)
    # Preserve the solved shoulder translations of the capture. They provide
    # the alternating reach from the shoulder blade, independent of the elbow.
    p += (stroke.p-stroke.chain(stroke.r, stroke.p[:, 0]))*weight[:, None, None]

    # Turn the whole performance around the middle of the pool. No negative
    # scale or reversed playback. Each boundary shares exactly one pose.
    half = yaw(pi)
    other = mul(half, p)+[25, 2*lane, 0]
    assert np.allclose(p[-1], other[0]) and np.allclose(r[-1], half@r[0])
    assert np.allclose(stroke.chain(start, start_root)[-1], p[0])
    assert p[:, :, 0].min() >= 0 and p[:, :, 0].max() <= 25, p[:, :, 0].max()
    first = Frames('sara', start, stroke.chain(start, start_root))
    lap = Frames('sara', np.concatenate([r[:-1], half@r[:-1]]),
                 np.concatenate([p[:-1], other[:-1]]), loop=True)
    folder = root/'Sources/Kitchen/Stage/Pool'
    save({'start': first, 'lap': lap}, where=folder, keep=False)
    (folder/'Impacts.json').write_text(json.dumps(entries(lap))+'\n')


if __name__ == '__main__':
    build()
