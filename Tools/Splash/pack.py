"""Print dialogue, phone slow motion, and Elin's two facial performances."""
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
    text = re.sub("[^a-z' ]", "", words.replace("’", "'").lower().replace('maj', 'my'))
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


def pack():
    cues, face = {}, {}
    stage.mkdir(exist_ok=True, parents=True)
    for key, (actor, text) in lines.items():
        raw, rate = sf.read(work/'takes'/(studio.CHOSEN[key]+'.wav'))
        assert rate == hz
        if key == 'chance':
            # Split her laugh and the sentence at the quiet breath. One continuous performance.
            laugh = raw[round(.36*hz):round(1.45*hz)].copy()
            laugh[-480:] *= np.linspace(1,0,480)
            write('Laugh', studio.outdoors(laugh, .78)*.42/np.max(abs(laugh)))
            raw = raw[round(1.45*hz):]
        dry = dusk.enter(studio.trim(dusk.spread(raw)))
        y = studio.outdoors(dry, 0 if actor == 'you' else .78)
        for _ in range(4):
            y = studio.limit(y * 10**(((-16 if key in quiet else -14.7) - studio.loudness(y.mean(1))) / 20))
        y[-1680:] *= np.linspace(1, 0, 1680)[:,None]
        write(key, y)
        length = round(len(y)/hz, 4)
        if actor == 'elin':
            lips = articulate(key, text, dry)
            face[key] = dict(id=key, actor=actor, text=text, start=0, end=length, lips=lips)
        cues[key] = dict(who=actor, text=text, seconds=length, mouth=studio.lips(y.mean(1)))
        print(key, length)
    (work/'Phones.json').write_text(json.dumps({key:TAKES[key] for key in face})+'\n')
    for name, data in [('Lines', cues), ('Face', face)]:
        (stage/(name+'.json')).write_text(json.dumps(data, ensure_ascii=False, separators=(',',':'))+'\n')

    # Keep the pitch of Elin's voice at half speed. The time stretch brings the
    # two knocks forward by 17 and 24 ms on this master. Re-centre them together.
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', stage.parent/'Review/Recording.m4a',
                                  '-af', 'atempo=0.5,adelay=20:all=1,apad', '-t', '28',
                                  '-ac', '2', '-ar', str(hz), '-f', 'f32le', '-'])
    sound = np.frombuffer(raw, '<f4').reshape(-1, 2)
    assert len(sound) == hz*28
    write('Slow', sound)


if __name__ == '__main__':
    pack()
