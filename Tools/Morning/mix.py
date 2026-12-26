"""Lay the audible sources from KitchenPreview --morning, --splash or --depth --score under a 30 Hz capture."""
from pathlib import Path
import math
import subprocess
import sys
import numpy as np
import soundfile as sf

stage = Path(__file__).resolve().parents[2] / 'Sources/Kitchen/Stage'
score = Path(sys.argv[1])
hz = 24000
cues = {}
for row in score.read_text().splitlines():
    if row.startswith('end '):
        seconds = math.ceil(int(row.split()[1])/30)+3
        break
    now, key, since, level, loop = row.split()
    cues.setdefault((key, float(since), int(loop)), []).append((float(now), float(level)))
else:
    raise ValueError('Incomplete walkthrough')
mix = np.zeros((seconds * hz, 2), dtype=np.float32)
for (key, since, loop), points in cues.items():
    samples = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', stage/(key+'.m4a'), '-ac', '2',
        '-ar', str(hz), '-f', 'f32le', '-'])
    sound = np.frombuffer(samples, dtype='<f4').reshape(-1, 2)
    times, levels = np.array(points).T
    fade = .025 if key in ('Review/Recording', 'Splash/Slow') else .36
    start = round(times[0]*hz)
    stop = round((times[-1]+1/30+fade)*hz)
    if not loop:
        stop = min(stop, round(since*hz)+len(sound))
    i = np.arange(start, stop)
    gain = np.interp(i/hz, np.r_[times, times[-1]+1/30, stop/hz], np.r_[levels, levels[-1], 0])
    mix[start:stop] += sound[(i-round(since*hz)) % len(sound)]*gain[:, None]
mix *= .96 / max(1, abs(mix).max())
sf.write(score.with_suffix('.wav'), mix, hz, subtype='PCM_24')
print(seconds)
