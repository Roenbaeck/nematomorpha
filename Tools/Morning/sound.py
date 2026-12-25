"""Print the same catches, close and centred at the counter this time."""
from pathlib import Path
import subprocess
import sys
import numpy as np
import soundfile as sf

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/Opening'))
from foley import hz, layer, pier_sounds, silence, times

_, drag, first, second, _ = pier_sounds()
catches = silence(.58)
layer(catches, first, .012, .29, -.32)
layer(catches, second, .217, .29, .32)

# Two short vibrations as Elin calls.
buzz = silence(1.38)
t = times(.44)
pulse = np.sin(np.pi*t/.44)**.55 * (.09*np.sin(2*np.pi*151*t)+.052*np.sin(2*np.pi*302*t))
for at in [0, .66]:
    layer(buzz, np.stack((pulse, pulse), 1), at)

for name, samples in [('Scrape', drag*.52), ('Catches', catches), ('Vibrate', buzz)]:
    path = root/'work/morning'/f'{name}.wav'
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, samples, hz)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-c:a', 'alac',
                    root/'Sources/Kitchen/Stage/Morning'/f'{name}.m4a'], check=True)
