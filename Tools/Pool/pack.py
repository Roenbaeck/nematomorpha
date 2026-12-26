"""Print individual dialogue clips and the gallery performance."""
import json
import re
import subprocess
import sys
import numpy as np
from scipy.signal import resample_poly
import soundfile as sf
from voices import dusk, lines, quiet, root, stage, studio, work

sys.path[:0] = [str(root/'Tools/Audio'), str(root/'work/alignment')]
from articulation import TAKES, TARGET, curves
from pocketsphinx import Decoder

hz = studio.hz
ear = Decoder(loglevel='ERROR')


def articulate(key, words, dry):
    text = re.sub("[^a-z' ]", "", words.replace("’", "'").lower().replace('-', ' ').replace('metre', 'meter'))
    text = text.replace('colour', 'color').replace('tomas', 'thomas')
    for word in text.split():
        if not ear.lookup_word(word):
            raise ValueError(f'No pronunciation for {word}')
    audio = (resample_poly(dry, 2, 3)*24000).astype('<i2').tobytes()
    ear.set_align_text(text)
    for i in range(2):
        if i:
            ear.set_alignment()
        ear.start_utt()
        ear.process_raw(audio, False, True)
        ear.end_utt()
    marks = []
    for word in ear.get_alignment():
        for p in word:
            pose = {'CH':'JH', 'SH':'JH', 'ZH':'JH', 'OY':'OW', 'SIL':'-'}.get(p.name, p.name)
            if pose not in TARGET and pose != '-':
                raise ValueError(pose)
            if p.duration:
                marks.append(f'{p.start}{pose}')
    marks.append(f'{int((len(dry)-400)/240)}-')
    TAKES[key] = ' '.join(marks)
    return curves(key, dry)


def write(key, audio):
    wav = work/(key+'.wav')
    sf.write(wav, audio, hz)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'alac',
                    stage/(key+'.m4a')], check=True)


def speaker(x):
    """The broadcast mix played through one small driver. Preserve the intake
    of breath before the last answer and enough treble for the sibilants."""
    from scipy.signal import butter, sosfilt
    x = sosfilt(butter(2, 118, fs=hz, btype='highpass', output='sos'), x)
    envelope = sosfilt(butter(1, 8, fs=hz, output='sos'), x*x)
    x *= (np.maximum(envelope, .014**2)/.08**2)**-.25
    x = sosfilt(butter(4, [410, 4930], fs=hz, btype='bandpass', output='sos'), x)
    x = studio.bell(x, 790, 1.4, -3.4)
    x = studio.bell(x, 1640, 1.3, 4.7)
    x = studio.bell(x, 2680, 2.4, 4.1)
    x = np.tanh(.28*x/max(1e-8, np.sqrt(np.mean(x*x))))
    return sosfilt(butter(5, [438, 4510], fs=hz, btype='bandpass', output='sos'), x)


def gallery(x, key, actor):
    """Dry dialogue keeps its original clock. First reflections and a diffuse tile tail."""
    from scipy.signal import butter, sosfilt, fftconvolve
    call = key in ('where', 'here')
    radio = actor in ('reporter', 'witness')
    if radio:
        x = speaker(x)
    wet = .31 if call else .21 if radio else .08 if actor == 'you' else .155
    pan = .53 if key == 'here' else -.13 if actor == 'elin' else 0
    rng = np.random.default_rng(133)
    t = np.arange(round(.47*hz))/hz
    y = np.zeros((len(x)+len(t)-1, 2))
    for ch in range(2):
        ir = rng.normal(size=len(t))*np.where(t>.03, np.exp(-6.8*t), 0)
        ir = sosfilt(butter(2, [240, 5600], 'bandpass', fs=hz, output='sos'), ir)
        ir *= wet*.56/np.linalg.norm(ir)
        for k,r in enumerate([.69,-.46,.37,.31,-.23]):
            ir[int((.008+.0095*k+.0022*ch)*hz)] += r*wet
        if radio:
            # One close reflection off the varnished ledge under the phone.
            ir[round(.0011*hz)] += .22
        ir[0] = 1+(2*ch-1)*pan
        y[:,ch] = fftconvolve(x,ir)
    return y


def pack():
    cues, face = {}, {}
    stage.mkdir(exist_ok=True, parents=True)
    for key, (actor, text) in lines.items():
        raw, rate = sf.read(work/'takes'/(studio.CHOSEN[key]+'.wav'))
        assert rate == hz
        dry = dusk.enter(studio.trim(dusk.spread(raw)))
        y = gallery(dry, key, actor)
        target = -17.5 if actor in ('reporter','witness') else -16 if key in quiet else -14.7
        for _ in range(4):
            y = studio.limit(y * 10**((target - studio.loudness(y.mean(1))) / 20))
        y[-1680:] *= np.linspace(1, 0, 1680)[:,None]
        write(key, y)
        length = round(len(y)/hz, 4)
        if actor == 'elin':
            lips = articulate(key, text, dry)
            face[key] = dict(id=key, actor=actor, text=text, start=0, end=length, lips=lips)
        cues[key] = dict(who='attendant' if key == 'desk' else actor, text=text, seconds=length, mouth=studio.lips(y.mean(1)))
        print(key, length)
    (work/'Phones.json').write_text(json.dumps({key:TAKES[key] for key in face})+'\n')
    for name, data in [('Lines', cues), ('Face', face)]:
        (stage/(name+'.json')).write_text(json.dumps(data, ensure_ascii=False, separators=(',',':'))+'\n')


if __name__ == '__main__':
    pack()
