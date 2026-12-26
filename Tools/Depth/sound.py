"""Two small speaker sounds for the fictional phone, mono at centre."""
from pathlib import Path
import subprocess
import numpy as np
import soundfile as sf

root = Path(__file__).resolve().parents[2]
work = root/'work/depth'
work.mkdir(parents=True, exist_ok=True)
hz = 48000


def sound(name, duration, notes):
    t = np.arange(round(hz*duration))/hz
    x = np.zeros_like(t)
    for start, freq, bend, decay, volume in notes:
        u = np.maximum(0, t-start)
        # A soft attack, a brief shift of pitch, then the resonance of a tiny speaker.
        phase = 2*np.pi*(freq*u+bend*.028*(1-np.exp(-u/.028)))
        signal = np.sin(phase)+.12*np.sin(phase*2.013)*np.exp(-u/.044)
        x += volume*signal*(1-np.exp(-u/.006))*np.exp(-u/decay)
    x *= np.clip((duration-t)/.03, 0, 1)
    source = work/f'{name}.wav'
    sf.write(source, x, hz, subtype='PCM_24')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', source, '-c:a', 'alac',
                    root/f'Sources/Kitchen/Stage/Depth/{name}.m4a'], check=True)


sound('In', .84, [(.018, 659, 64, .072, .14), (.092, 880, -39, .142, .115),
                  (.092, 1318, 14, .086, .022)])
sound('Out', .42, [(.009, 532, -286, .048, .16), (.042, 794, -311, .054, .069)])
