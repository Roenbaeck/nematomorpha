"""Fewer triangles for what dress.py has sewn, found as pack.py finds them. near.py calls this outside Blender.

It reads cloth/full.npz and writes cloth.npz, with every piece as pack.py wants it.
"""
from multiprocessing import get_context
import numpy as np
from coarse import coarser

FIELDS = ('p', 'n', 'st', 'w', 'hem', 'seam', 'tone', 'side')
# How far each piece may be off, in metres. In the shirt a colour counts for more, so that its check stays sharp.
COARSE = dict(jacket=.0016, shirt=.0010, trousers=.0024, boots=.0018, cap=.0008, peak=.0008, pockets=.0010, placket=.0008, buttons=.0004, bars=.0004)
CHECKED = ('shirt', 'placket')
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def thinned(job):
    name, x, t = job
    v = [unit(x['n'])*.004, np.sqrt(np.clip(x['tone'], 0, 1))*(.011 if name in CHECKED else .004), x['st']*.4, np.column_stack([x['hem'], x['seam']])*.4]
    t = coarser([x['p']], t, np.concatenate(v, 1), (COARSE[name],))[0]
    used, t = np.unique(t, return_inverse=True)
    return {k: a[used] for k, a in x.items()}, t.reshape(-1, 3)


def main(folder):
    d = np.load(folder/'cloth/full.npz')
    names = [str(n) for n in d['names']]
    jobs = [(n, {k: d[k+str(i)] for k in FIELDS}, d[f't{i}']) for i, n in enumerate(names)]
    with get_context('fork').Pool(6) as pool:
        made = pool.map(thinned, jobs, 1)
    out, total = {}, 0
    for i, ((name, _, full), (x, t)) in enumerate(zip(jobs, made)):
        w = np.maximum(x['w'], 0)
        np.put_along_axis(w, np.argsort(w, 1)[:, :-4], 0, 1)
        x['w'] = w/w.sum(1, keepdims=True)
        out.update({k+str(i): a.astype('f') for k, a in x.items()}, **{f't{i}': t, f'kind{i}': d[f'kind{i}'], f'part{i}': np.array('')})
        total += len(t)
        print('  %-9s %6d points %6d triangles of %d' % (name, len(x['p']), len(t), len(full)))
    print('  all', total, 'triangles')
    made = np.load(folder/'figure.npz')
    np.savez(folder/'cloth.npz', names=np.array(names), **{r+'_under': np.zeros(len(made[r+'_p']), bool) for r in ('arms', 'head')}, **out)
