"""The mouth of each recorded line, sound by sound.

    /usr/bin/python3 Tools/Near/lips.py maj

Finds the sounds of the text in the clips that the game plays, as Tools/Pool/desk.py does, and writes
Lips.json beside the lines of each scene: thirty times a second, in hundredths, how far the jaw is open, the
lips are pursed, drawn wide and pressed together, the lower lip is drawn in under the teeth, both are lifted
off them, and how much weight the word has. Lines of others that are already there stay.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import numpy as np

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/Audio'))
scenes = ('Evening', 'Morning')
# What the ear does not find in its dictionary, in words that it knows.
HEARD = {'tomas': 'thomas', 'johan': 'johann', 'elin': 'ellen', 'talluddsvägen': 'tall loose vague en'}
# PocketSphinx is built for one version of Python, which need not have NumPy.
PYTHON = shutil.which('python3.12') or sys.executable
EAR = """
import json, sys
sys.path.insert(0, sys.argv[1])
from pocketsphinx import Decoder
ear, low = Decoder(loglevel='ERROR'), sys.stdin.buffer.read()
unknown = [w for w in sys.argv[2].split() if ear.lookup_word(w) is None]
if unknown:
    sys.exit(f'not in the dictionary: {unknown}')
ear.set_align_text(sys.argv[2])
for again in (False, True):
    if again:
        ear.set_alignment()
    ear.start_utt()
    ear.process_raw(low, False, True)
    ear.end_utt()
print(json.dumps([(p.start, p.name) for word in ear.get_alignment() for p in word if p.duration]))
"""


def sound(clip, rate):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', clip, '-ac', '1', '-ar', str(rate), '-f', 'f32le', '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, '<f4').astype(float)


def shapes(job):
    scene, name, text, count = job
    from articulation import TAKES, curves
    clip = root/'Sources/Kitchen/Stage'/scene/(name+'.m4a')
    words = re.sub(r"[^a-zåäö' ]", ' ', text.lower().replace('’', "'").replace('-', ' ')).split()
    low = (np.clip(sound(clip, 16000), -1, 1)*24000).astype('<i2').tobytes()
    said = subprocess.run([PYTHON, '-c', EAR, str(root/'work/alignment'), ' '.join(HEARD.get(w, w) for w in words)],
                          input=low, check=True, capture_output=True).stdout
    marks = [(start/100, {'CH': 'JH', 'SH': 'JH', 'ZH': 'JH', 'OY': 'OW', 'SIL': '-'}.get(p, p)) for start, p in json.loads(said)]
    full = sound(clip, 24000)
    level = np.sqrt(np.convolve(full**2, np.ones(720)/720, 'same'))
    loud = np.flatnonzero(level > .07*level.max())/24000
    marks[0] = (max(marks[0][0], loud[0]) if marks[0][1] != '-' else marks[0][0], marks[0][1])
    # A last P, B or M is too quiet to count as loud, but the lips close on it.
    end, last = loud[-1], [m for m in marks if m[1] != '-'][-1]
    if last[1] in 'PBM' and end-.02 <= last[0] < end+.15:
        end = min(last[0]+.06, len(full)/24000-.05)
    marks = [m for m in marks if m[0] < end-.02]+[(end, '-')]
    # A sound the ear gave no time to would have no loudness either.
    marks = [m for m, n in zip(marks, marks[1:]+[(9e9, '')]) if int(n[0]*100) > int(m[0]*100)]
    TAKES[name] = ' '.join(f'{int(a*100)}{b}' for a, b in marks)
    if len(full)/24000-loud[-1] > .95:
        full = full[:int((loud[-1]+.9)*24000)]
    # The recordings differ in loudness, and the shapes were tuned on one that is quite loud.
    full = full*(.106/np.sqrt(np.mean(full[level > .2*level.max()]**2)))
    # Everything but the tongue, which nobody sees.
    rows = np.array(curves(name, full))[::2, [0, 1, 2, 3, 4, 5, 7]]
    rows = np.pad(rows, ((0, max(0, count-len(rows))), (0, 0)))[:count]
    return scene, name, np.round(np.clip(rows, 0, 1.2)*100).astype(int).tolist(), TAKES[name]


def main(who):
    jobs = []
    for scene in scenes:
        lines = json.loads((root/'Sources/Kitchen/Stage'/scene/'Lines.json').read_text())
        jobs += [(scene, k, v['text'], len(v['mouth'])) for k, v in lines.items() if v['who'] == who]
    found = {s: {} for s in scenes}
    with ProcessPoolExecutor(6) as pool:
        for scene, name, rows, sounds in pool.map(shapes, jobs):
            found[scene][name] = rows
            print(scene, name, len(rows), 'frames, most', np.max(rows, 0), sounds[:90])
    for scene, lines in found.items():
        path = root/'Sources/Kitchen/Stage'/scene/'Lips.json'
        old = json.loads(path.read_text()) if path.exists() else {}
        old.update(lines)
        path.write_text(json.dumps(old, sort_keys=True, separators=(',', ':'))+'\n')


if __name__ == '__main__':
    main(sys.argv[1])
