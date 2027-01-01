"""Summarize on-device SceneBenchmark reports using actual presentation times."""
import json
from pathlib import Path
import math
from collections import Counter


def pct(values, p):
    if not values:
        return None
    data = sorted(values)
    rank = (len(data)-1) * p / 100
    i = int(rank)
    return data[i] + (data[math.ceil(rank)]-data[i])*(rank-i)


def read(path):
    report = json.loads(Path(path).read_text())
    if report['status'] != 'complete':
        raise ValueError(f"{path}: {report['status']}")
    return report


EVENING = ('music', 'camp', 'beach', 'sara', 'hatch', 'wall', 'told', 'numbers', 'leave', 'road', 'end')
LATER = {
    'boathouses': ('arrive', 'shore', 'gap', 'doors', 'free', 'inside', 'haul', 'verge', 'paper', 'again', 'end'),
    'closing': ('arrive', 'sign', 'yard', 'inside', 'hold', 'floor', 'out', 'end'),
    'asking': ('arrive', 'wall', 'message', 'counter', 'photos', 'tin', 'calls', 'end'),
}
SHALLOWS = ('wade', 'listen', 'under', 'wait', 'alarm', 'point', 'cross', 'search', 'found', 'sand', 'crews', 'end')


def stretches(report):
    """Reports of the scene before it had `wait`, builds 26 to 28, end with a lower number."""
    if report.get('place') == 'evening':
        return EVENING
    if report.get('place') in LATER:
        return LATER[report['place']]
    last = max((int(f['scene']//100) for f in report['frames']), default=0)
    return SHALLOWS if last >= SHALLOWS.index('end') else tuple(s for s in SHALLOWS if s != 'wait')


def group(frame, place='kitchen', names=SHALLOWS):
    t = frame['scene']
    if place == 'pier':
        return ('pier' if t < 0 else 'hatch' if t < 6 else 'jump' if t < 10.9
                else 'splash' if t < 12 else 'surfacing')
    if place in ('shallows', 'evening') or place in LATER:
        # The benchmark writes the stretch's number in whole hundreds and the time within it after that.
        return names[min(int(t//100), len(names)-1)]
    if frame['choice']:
        return 'choice'
    if frame['focus'] > .02:
        return 'hand'
    if 41.5 <= t < 45:
        return 'close'
    if t >= 45:
        return 'fade'
    if t < 12:
        return 'phone'
    if t < 22.7:
        return 'conversation'
    if t < 35:
        return 'return'
    return 'reply'


def frames(report):
    previous = None
    place, names = report.get('place', 'kitchen'), stretches(report)
    for f in report['frames']:
        start, end = f.get('gpuStart', 0), f.get('gpuEnd', 0)
        valid = not f['gpuFailed'] and end > start > 0
        stamp = f.get('presented', 0)
        interval = (stamp-previous)*1000 if stamp > 0 and previous else None
        if stamp > 0:
            previous = stamp
        yield dict(scene=f['scene'], part=group(f, place, names), focus=f['focus'], thermal=f['thermal'],
                   interval=interval, gpu=(end-start)*1000 if valid else None,
                   wait=(f['acquired']-f['draw'])*1000,
                   cpu=(f['commit']-f['acquired'])*1000,
                   ready=(end-f['draw'])*1000 if valid else None,
                   latency=(stamp-f['draw'])*1000 if stamp > 0 else None)


def stats(rows, fps):
    budget = 1000/fps
    result = {'frames': len(rows)}
    for k in ('gpu','cpu','wait','ready','interval','latency'):
        vals = [r[k] for r in rows if r[k] is not None]
        if not vals:
            continue
        result[k] = [round(pct(vals,p),3) for p in (50,95,99,100)]
        if k == 'interval':
            result['fps'] = round(1000*len(vals)/sum(vals),3)
            result['long'] = sum(v >= 1.5*budget-.1 for v in vals)
            result['short'] = sum(v <= .75*budget+.1 for v in vals)
            result['uneven'] = sum(abs(v-budget) > 2 for v in vals)
        if k in ('gpu','ready'):
            result[k+'Over'] = sum(v > budget for v in vals)
    return result


def delays(report):
    """How long after its sound each moment of the performance reached the screen, in ms."""
    name = 'Take' if report.get('place') == 'pier' else 'Kitchen'
    origins = [s['origin'] for s in report.get('sounds',[]) if s['sound'] == name and 'origin' in s]
    result = []
    for f in report['frames']:
        if not origins or f['scene'] < 0 or f['choice'] or not f.get('presented'):
            continue
        heard = min((o+f['scene'] for o in origins), key=lambda t: abs(f['draw']-t))
        result.append((f['presented']-heard)*1000)
    return result


def describe(report):
    raw = report['frames']
    print({k:v for k,v in report.items() if k not in ('frames','sounds')})
    for s in report.get('sounds',[]):
        print(f"sound {s['sound']}: running after {s['seconds']*1000:.0f} ms, "
              f"{s['behind']*1000:.0f} ms behind the picture as drawn")
    late = delays(report)
    if late:
        print('picture after sound (ms), p5/p50/p95', [round(pct(late,p)) for p in (5,50,95)])
    print('dimensions',Counter((f['width'],f['height'])for f in raw),
          'thermal', Counter(f['thermal'] for f in raw),
          'failed',sum(f['gpuFailed'] for f in raw),
          'no presentation',sum(not f.get('presented') for f in raw),
          'no GPU',sum(not f.get('gpuEnd') for f in raw))
    rows = list(frames(report))
    print('p50/p95/p99/max',stats(rows,report['targetFPS']))
    for part in dict.fromkeys(r['part'] for r in rows):
        s = stats([r for r in rows if r['part']==part],report['targetFPS'])
        print(part,s['frames'],s.get('fps'),s.get('gpu'),s.get('ready'),s.get('long'),s.get('uneven'))
    print('display intervals (ms)',Counter(round(r['interval'],1) for r in rows if r['interval']).most_common(10))


if __name__ == '__main__':
    import sys
    for arg in sys.argv[1:]:
        describe(read(arg))
