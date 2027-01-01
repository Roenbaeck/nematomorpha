"""Small steps with a recorded gait for somebody who holds on to something that rolls.

Tools/Cast/acting.py walks along a way and faces along it. Whoever steers a trailer or a freezer goes
forwards, sideways and round in one, a step at a time, as the thing goes. Here the way and the heading are
given for every picture, the footprints are laid out along them, and each step is one of the recording:
its swing, its lift and its roll over the foot, and the sway of the hips above it.

    a = follow(him, t, xy, face, 'drag')            # a Take, to be laid over others and settled
"""
from acting import *
from acting import GAITS


def quietly(me, t, xy, face, start=3.2, clip='18_08', sway=.7):
    """Standing and listening, on a place that may move."""
    a = me.quiet(t, start, clip)
    n = len(t)
    xy = np.broadcast_to(np.asarray(xy, float), (n, 2))
    face = np.broadcast_to(np.asarray(face, float), (n,))
    middle = np.mean([a.foot[s][:, :2].mean(0) for s in (-1, 1)], 0)
    base = a.face.mean()
    off = np.c_[a.root[:, :2]-middle, np.zeros(n)]
    return a.place(xy+sway*mul(turned(face-base), off)[:, :2], a.face-base+face)


def cycle(me, gait):
    """What a recording does in each of its steps: the clip, where it begins, its length and one entry a step:
    (phase as the foot passes, side that swings, phase as it leaves, phase as it lands, its way in between)."""
    clip, a, P, go, L, events = me.gait(gait)
    u = np.linspace(-.6, 1.6, 661)
    c = Clip(clip)
    k = Take(me, clip, a+P*u)
    out = []
    for i, (e, side) in enumerate(events):
        s = -side
        air = ~k.hold[s]
        j = int(np.argmin(np.abs(u-e)))
        if not air[j]:
            near_ = np.flatnonzero(air)
            j = int(near_[np.argmin(np.abs(near_-j))])
        p = q = j
        while p > 0 and air[p-1]:
            p -= 1
        while q < len(u)-1 and air[q+1]:
            q += 1
        f = np.clip((a+P*u)*c.rate, 0, len(c.p)-1).astype(int)
        x = c.at('LeftFoot' if s > 0 else 'RightFoot')[f][:, :2]@go
        w = np.clip((x-x[p])/(x[q]-x[p]), 0, 1)
        w = np.where(np.arange(len(u)) <= p, 0, np.where(np.arange(len(u)) >= q, 1, np.maximum.accumulate(w)))
        out.append((e, s, u[p], u[q], (u, w)))
    return clip, a, P, go, L, out


def follow(me, t, xy, face, gait='drag', step=.30, swing=.55, first=None, wide=1., split=0., arm=.32, lift=.85, sway=.8, base=None, stay=.25, hips=.30, tall=.55, ahead=.060, calm=.35, still=.0, over=None):
    """Go where `xy` goes and face where `face` does. `step` is how far the body comes with each step and
    `swing` how long a foot is in the air at most. `split` puts the left foot ahead and the right one back,
    or the other way round. `base` is what the upper body does in between, quiet standing if left out, and
    `stay` and `hips` how much of the recorded back and pelvis stays: those who drag were bent double. `tall` straightens their legs.
    `over` is the ground: where it rises before the toes, the foot is lifted by as much on its way."""
    n = len(t)
    xy, face = np.array(np.broadcast_to(np.asarray(xy, float), (n, 2))), np.array(np.broadcast_to(np.asarray(face, float), (n,)))
    way_ = np.r_[0, np.cumsum(np.hypot(np.linalg.norm(np.diff(xy, axis=0), axis=1), arm*np.diff(face)))]
    whole = way_[-1]
    count = max(1, round(whole/step))
    clip, a, P, go, L, steps = cycle(me, gait)
    m = len(steps)
    up = way_+np.arange(n)*1e-7
    when = lambda d: float(np.interp(d, up, t))
    if first is None:
        d = np.interp([.5*whole/count], way_, np.arange(n)).astype(int)[0]
        side = float((xy[d]-xy[0])@way(face[0]+pi/2)[:2])+.3*float(face[d]-face[0])
        first = 1 if side > 0 else -1
    i0 = next(i for i in range(m) if steps[i][1] == first)
    mid = [when((k+.5)*whole/count) for k in range(count)]
    # A step has its time before the next one, and nobody runs.
    span = []
    for k in range(count):
        gap = min([mid[j+1]-mid[j] for j in (k-1, k) if 0 <= j < count-1] or [9.])
        span.append(min(swing, .84*gap))
    leaves = [x-.5*w for x, w in zip(mid, span)]
    lands = [x+.5*w for x, w in zip(mid, span)]
    at = lambda d: (np.array([np.interp(d, up, xy[:, 0]), np.interp(d, up, xy[:, 1])]), float(np.interp(d, up, face)))

    def stand(d, s):
        p, h = at(d)
        spot, turn = me.stance(p, h, s, wide)
        return spot+way(h)[:2]*(split*s), turn
    foot, head_, hold, w_ = {}, {}, {s: np.ones(n, bool) for s in (-1, 1)}, np.zeros(n)
    rise = {s: np.zeros(n) for s in (-1, 1)}
    for s in (-1, 1):
        mine = [k for k in range(count) if (first if k % 2 == 0 else -first) == s]
        here, turn = stand(0., s)
        foot[s], head_[s] = np.tile(here, (n, 1)), np.full(n, turn)
        for j, k in enumerate(mine):
            d0 = np.interp(lands[k], t, way_)
            d1 = whole if j == len(mine)-1 else np.interp(leaves[mine[j+1]], t, way_)
            there, turn_ = stand(whole if j == len(mine)-1 else .5*(d0+d1), s)
            _, _, p, q, (u, w) = steps[(i0+k) % m]
            x = np.interp(p+(q-p)*np.clip((t-leaves[k])/span[k], 0, 1), u, w)
            on = t > leaves[k]
            foot[s][on] = (here+(there-here)*x[:, None])[on]
            head_[s][on] = (turn+(float(near(turn_, turn))-turn)*x)[on]
            hold[s][(t > leaves[k]) & (t < lands[k])] = False
            if over is not None:
                i = np.flatnonzero((t > leaves[k]) & (t < lands[k]))
                at_ = [foot[s][i]+way(head_[s][i])[:, :2]*d for d in (0, .10, .20)]
                high = [over(*x.T) for x in at_]
                need = np.maximum(np.maximum(high[1], high[2])-high[0]-.015, 0)
                rise[s][i] = np.sin(pi*(t[i]-leaves[k])/span[k])**.7*min(.17, need.max(initial=0)*1.8)
            here, turn = there, turn+(float(near(turn_, turn))-turn)
    # The recording waits between two steps as long as we do, with both feet down.
    knots, phase = [], []
    for k in range(count):
        e, _, p, q, _ = steps[(i0+k) % m]
        r = (i0+k)//m
        knots += [leaves[k], lands[k]]
        phase += [p+r, q+r]
    phase = np.maximum.accumulate(phase)
    phi = np.interp(t, knots, phase)
    body = piece = None
    frac = phi-np.floor(phi)
    u = a+P*frac
    c = Clip(clip)
    hip = .5*(c.at('LeftUpLeg')+c.at('RightUpLeg'))[:, :2]
    i, j = round(a*c.rate), round((a+P)*c.rate)
    side = np.array([-go[1], go[0]])
    drift = (hip[j]-hip[i])@side
    middle = ((hip[i:j+1]-hip[i])@side-drift*np.linspace(0, 1, j+1-i)).mean()
    probe = Take(me, clip, np.linspace(a, a+P, 60))
    front = probe.face.mean()

    def part(u, frac):
        out = Take(me, clip, u)
        q = out.source[:, :2]-hip[i]
        along, off = q@go-L*frac, q@side-drift*frac-middle
        shift = go[None]*along[:, None]*.5+side[None]*off[:, None]
        off_ = mul(turned(face-front), np.c_[shift, np.zeros(n)])[:, :2]*out.scale*sway
        return out.place(xy+off_, out.face-front+face)
    W_ = min(.22, .3*P)
    body = part(u, frac)
    w = ease(a+P-W_, a+P, u)
    if w.max() > 0:
        body.over(part(u-P, frac-1), w)
    base = base or quietly(me, t, xy, face)
    for x in (base, body):
        f = way(face)[:, :2]
        ankles = .5*(foot[1]+foot[-1])
        # Hips a little before the ankles, whoever was recorded.
        gap = np.median(((x.root[:, :2]-xy)*f).sum(1))
        x.root[:, :2] -= f*(gap-ahead)
        for s in (-1, 1):
            e = -np.arcsin(np.clip(-x.sole[s][:, 2, 1], -1, 1))
            # On a slope the ground turns the toes up already. More than this no ankle gives.
            e = np.where(hold[s], .5*e, np.maximum(e, -.08)) if x is body else 0*e
            z = x.foot[s][:, 2]*lift
            old_ = x.foot[s][:, :2]-x.root[:, :2]
            x.foot[s] = np.c_[foot[s], np.where(hold[s], 0, np.maximum(z, .02)+rise[s]) if x is body else 0*z]
            x.sole[s] = yaw(head_[s])@nod(e)
            x.hold[s] = hold[s].copy()
        x.marks = {}
    # Between steps that are far apart he stands as people stand.
    go_ = np.zeros(n)
    for p, q in zip(leaves, lands):
        go_ = np.maximum(go_, gate(p-calm, p+.04, q-.04, q+calm, t))
    base.over(body, np.maximum(go_*stay, still), legs=go_, pelvis=hips*go_)
    for s in (-1, 1):
        base.reach[s] = base.reach[s]+tall*np.maximum(0, .95-base.reach[s])*hold[s]
        base.foot[s][:, :2] = foot[s]
        base.hold[s] = hold[s].copy()
    base.steps_at = list(zip(leaves, lands))
    return base
