"""Fewer triangles over the same points, for a greater distance and for shadows. pack.py uses it.

A triangle of two pixels costs the phone as much to light as one of eight. Points are therefore drawn together, always one
into its neighbour, as long as neither the form nor what the points carry changes more than a given
length. An error in a direction or a shade counts as a length too: `values` come scaled to metres.
"""
import heapq
import numpy as np


def planes(p, t, area):
    """The quadric of every triangle: how far a place lies from its plane, squared, times its area."""
    n = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-14)
    d = -(n*p[t[:, 0]]).sum(1)
    x, y, z = n.T
    return np.column_stack([x*x, y*y, z*z, 2*x*y, 2*x*z, 2*y*z, 2*d*x, 2*d*y, 2*d*z, d*d])*area[:, None]


def slopes(p, t, s, area):
    """The quadric of what the points of every triangle carry, which runs evenly across it."""
    a, b, c = p[t[:, 0]], p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]]
    bb, bc, cc = (b*b).sum(1), (b*c).sum(1), (c*c).sum(1)
    full = np.maximum(bb*cc-bc*bc, 1e-22)
    r = ((cc[:, None]*b-bc[:, None]*c)/full[:, None], (bb[:, None]*c-bc[:, None]*b)/full[:, None])
    e, f = s[t[:, 1]]-s[t[:, 0]], s[t[:, 2]]-s[t[:, 0]]
    g = e[:, :, None]*r[0][:, None]+f[:, :, None]*r[1][:, None]          # triangle, value, xyz
    # A sliver has no slope to speak of.
    steep = np.linalg.norm(g, axis=2, keepdims=True)
    g *= np.minimum(1, 4/np.maximum(steep, 1e-9))
    d = s[t[:, 0]]-(g*a[:, None]).sum(2)
    x, y, z = np.moveaxis(g, 2, 0)
    whole = np.column_stack([(x*x).sum(1), (y*y).sum(1), (z*z).sum(1), 2*(x*y).sum(1), 2*(x*z).sum(1), 2*(y*z).sum(1),
                             2*(d*x).sum(1), 2*(d*y).sum(1), 2*(d*z).sum(1), (d*d).sum(1)])
    each = np.stack([x, y, z, d], 2).reshape(len(t), -1)
    return np.concatenate([whole, each], 1)*area[:, None]


def coarser(shapes, t, values, errors, dear=None):
    """`shapes` are the places of the points in one or more poses, `values` what they carry. One set of
    triangles comes back for each length in `errors`, which grow."""
    p, t = shapes[0], np.asarray(t, int)
    count, kinds = len(p), values.shape[1]
    one = np.unique(np.round(p*2e6).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    f = one[t]
    t = t[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    n = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    area = np.linalg.norm(n, axis=1)/2+1e-12
    classes = one.max()+1
    form = np.zeros((len(shapes), classes, 10))
    for k, q in enumerate(shapes):
        flat = planes(q, t, area)
        for i in range(3):
            np.add.at(form[k], one[t[:, i]], flat)
    # An open edge keeps its line.
    sides = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    owner = np.tile(np.arange(len(t)), 3)
    key = np.sort(one[sides], 1)
    _, first, many = np.unique(key[:, 0]*classes+key[:, 1], return_index=True, return_counts=True)
    lone = first[many == 1]
    rim = np.zeros(classes, bool)
    rim[one[sides[lone]].ravel()] = True
    for k, q in enumerate(shapes):
        a, b = q[sides[lone, 0]], q[sides[lone, 1]]
        c = q[t[owner[lone]]].sum(1)-a-b
        along = b-a
        length = np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-12)
        out = (c-a)-((c-a)*along).sum(1, keepdims=True)*along/length**2
        # The plane through the edge that stands on the triangle.
        far = a+np.cross(along, out)/np.maximum(np.linalg.norm(np.cross(along, out), axis=1, keepdims=True), 1e-12)*length
        three = np.stack([a, b, far], 1).reshape(-1, 3)
        wall = planes(three, np.arange(len(three)).reshape(-1, 3), length[:, 0]**2)
        for i in range(2):
            np.add.at(form[k], one[sides[lone, i]], wall)
    borne = np.zeros((count, 10+4*kinds))
    slope = slopes(p, t, values, area)
    weight = np.zeros(count)
    for i in range(3):
        np.add.at(borne, t[:, i], slope)
        np.add.at(weight, t[:, i], area)
    heavy = np.zeros(classes)
    np.add.at(heavy, one, weight)
    matter = np.ones(classes)
    if dear is not None:
        np.maximum.at(matter, one, dear)
    # From here on it goes point by point, where plain numbers are quicker.
    middle = np.zeros((len(shapes), classes, 3))
    for k, q in enumerate(shapes):
        middle[k][one] = q
    form = [[row.tolist() for row in x] for x in form]
    at = [[tuple(row) for row in x.tolist()] for x in middle]
    borne, weight, heavy, matter = borne.tolist(), weight.tolist(), heavy.tolist(), (matter**2).tolist()
    carried = values.tolist()
    one_ = one.tolist()
    faces = [list(x) for x in t.tolist()]
    alive = [True]*len(faces)
    around = [set() for _ in range(classes)]
    for i, x in enumerate(faces):
        for w in x:
            around[one_[w]].add(i)
    rim = rim.tolist()
    span = range(kinds)

    def price(u, v, goes):
        x, y, z = at[0][v]
        total = 0.
        for k in range(len(form)):
            a, (px, py, pz) = form[k][u], at[k][v]
            b = form[k][v]
            total += max(0., (a[0]+b[0])*px*px+(a[1]+b[1])*py*py+(a[2]+b[2])*pz*pz+(a[3]+b[3])*px*py+(a[4]+b[4])*px*pz+(a[5]+b[5])*py*pz
                         + (a[6]+b[6])*px+(a[7]+b[7])*py+(a[8]+b[8])*pz+a[9]+b[9])
        for i, j in goes.items():
            a, s = borne[i], carried[j]
            e = a[0]*x*x+a[1]*y*y+a[2]*z*z+a[3]*x*y+a[4]*x*z+a[5]*y*z+a[6]*x+a[7]*y+a[8]*z+a[9]
            g = weight[i]
            for q in span:
                o = 10+4*q
                e += s[q]*(s[q]*g-2*(a[o]*x+a[o+1]*y+a[o+2]*z+a[o+3]))
            total += max(0., e)
        return total/(heavy[u]+1e-14)*matter[u]

    def turns(u, v, shared):
        """Whether a triangle would turn over or shrink to a needle."""
        for k in range(len(at)):
            place = at[k]
            nx, ny, nz = place[v]
            for i in around[u]:
                if i in shared:
                    continue
                a, b, c = (one_[w] for w in faces[i])
                if b == u:
                    a, b, c = b, c, a
                elif c == u:
                    a, b, c = c, a, b
                bx, by, bz = place[b]
                cx, cy, cz = place[c]
                ax, ay, az = place[u]
                ex, ey, ez = cx-bx, cy-by, cz-bz
                ox, oy, oz = (ay-by)*ez-(az-bz)*ey, (az-bz)*ex-(ax-bx)*ez, (ax-bx)*ey-(ay-by)*ex
                qx, qy, qz = (ny-by)*ez-(nz-bz)*ey, (nz-bz)*ex-(nx-bx)*ez, (nx-bx)*ey-(ny-by)*ex
                o2, q2 = ox*ox+oy*oy+oz*oz, qx*qx+qy*qy+qz*qz
                dot = ox*qx+oy*qy+oz*qz
                if o2 > 1e-22 and (dot <= 0 or dot*dot < .10*o2*q2):
                    return True
                long = max(ex*ex+ey*ey+ez*ez, (nx-bx)**2+(ny-by)**2+(nz-bz)**2, (nx-cx)**2+(ny-cy)**2+(nz-cz)**2)
                if q2 < .0036*long*long and q2 < o2:
                    return True
        return False

    def best(u):
        """The cheapest neighbour `u` can be drawn into."""
        mine = around[u]
        if not mine:
            return None
        beside, wedges = {}, set()
        for i in mine:
            for w in faces[i]:
                c = one_[w]
                if c == u:
                    wedges.add(w)
                    own = w
            for w in faces[i]:
                c = one_[w]
                if c != u:
                    beside.setdefault(c, []).append((i, own, w))
        choice = []
        for v, met in beside.items():
            if len(met) > 2 or rim[u] and not (rim[v] and len(met) == 1):
                continue
            goes = {}
            for _, a, b in met:
                goes[a] = b
            # Every texture place of the point must have one to go to, or a seam would tear.
            if len(goes) < len(wedges):
                continue
            choice.append((price(u, v, goes), v, goes, {m[0] for m in met}))
        choice.sort(key=lambda c: c[0])
        for cost, v, goes, shared in choice[:3]:
            theirs = {one_[w] for i in around[v] for w in faces[i]}
            if len(theirs & beside.keys()) != len(shared)+(v in beside and v in theirs):
                continue
            if not turns(u, v, shared):
                return cost, v, goes, shared
        return None

    heap = []
    for u in range(classes):
        b = best(u)
        if b:
            heap.append((b[0], u))
    heapq.heapify(heap)
    found, limits = [], [e*e for e in errors]
    while heap and len(found) < len(limits):
        cost, u = heapq.heappop(heap)
        if not around[u]:
            continue
        while len(found) < len(limits) and cost > limits[len(found)]:
            found.append(np.array([x for x, a in zip(faces, alive) if a], int).reshape(-1, 3))
        if len(found) == len(limits):
            break
        b = best(u)
        if b is None:
            continue
        if b[0] > cost*1.001+1e-18:
            heapq.heappush(heap, (b[0], u))
            continue
        _, v, goes, shared = b
        for i in shared:
            alive[i] = False
            for w in faces[i]:
                around[one_[w]].discard(i)
        for i in around[u]:
            faces[i] = [goes.get(w, w) for w in faces[i]]
            around[v].add(i)
        around[u] = set()
        for k in range(len(form)):
            a, c = form[k][u], form[k][v]
            form[k][v] = [x+y for x, y in zip(a, c)]
        for i, j in goes.items():
            borne[j] = [x+y for x, y in zip(borne[i], borne[j])]
            weight[j] += weight[i]
        heavy[v] += heavy[u]
        for c in {one_[w] for i in around[v] for w in faces[i]}:
            again = best(c)
            if again:
                heapq.heappush(heap, (again[0], c))
    while len(found) < len(limits):
        found.append(np.array([x for x, a in zip(faces, alive) if a], int).reshape(-1, 3))
    return found
