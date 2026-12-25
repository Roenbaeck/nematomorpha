"""Saturday at the kiosk, using the retained English actors and scene 3's recording tools."""
from pathlib import Path
import importlib.util
import json
import subprocess
import sys
import numpy as np
import soundfile as sf

root = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('dusk', root / 'Tools/Evening/voices.py')
dusk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dusk)
studio = dusk.old
stage = root / 'Sources/Kitchen/Stage/Morning'
work = root / 'work/morning/voice'
studio.work = work

# One continuous exchange at home, a walk, the phone call, and three ways
# into the conversation at the kiosk. Only Elin on the call and Sara's voice
# note pass through the phone speaker.
script = {
    'sent': ('elin', 'I’ve asked Maj if we can talk when we pick up the chairs.'),
    'collar': ('elin', 'I need to tell them about his collar, too.'),
    'afraid': ('elin', 'I kept thinking how it would sound if I said it out loud.'),
    'write': ('you', 'Write it down now. Just the way you told me.'),
    'offer': ('elin', 'I could come with you in the morning. Or stay here and ring the other two.'),
    'walk': ('you', 'Come with me. We can go out on the pier together.'),
    'ring': ('you', 'Would you ring them? I can get the chairs.'),
    'okay': ('elin', 'All right. I’ll do that.'),
    'short': ('you', 'It’s about twenty steps from the kiosk to the water.'),
    'flowers': ('elin', 'Someone’s been here already.'),
    'swimming': ('you', 'They’re out past the buoys.'),
    'board': ('you', 'That’s the board. The white one.'),
    'shadow': ('you', 'There’s something caught underneath.'),
    'below': ('elin', 'Can you see where it ends?'),
    'rope': ('you', 'It’s coming off the rope. Look at the end of it.'),
    'alone': ('you', 'It’s a piece of rope.'),
    'place': ('elin', 'You’re a little too far out. Come back this way.'),
    'reach': ('elin', 'There. That’s where I was when I felt it.'),
    'close': ('you', 'You could have reached it from here.'),
    'answer': ('you', 'Does that feel like an answer?'),
    'wish': ('elin', 'I’d like it to be.'),
    'called': ('elin', 'I got hold of them both. Johan said we can call him any time.'),
    'note': ('elin', 'Sara sent a voice message. Listen to this.'),
    'sara': ('sara', 'I remember her shaking her hand. Like she was trying to get something off it.'),
    'blind': ('sara', 'I couldn’t see what it was. I was looking at her face.'),
    'thanks': ('you', 'Thanks. Keep that, will you?'),
    'closed': ('maj', 'I’m not opening today. I’ve got all this bread to send back.'),
    'chairs': ('maj', 'Your chairs are back here. Could you catch the hatch for me?'),
    'sticks': ('maj', 'It sticks just there. Give it another push.'),
    'caught': ('maj', 'There. It needs both catches or it comes down again.'),
    'man': ('you', 'Did you know the man who came to the counter?'),
    'question': ('you', 'What was it he asked you, exactly?'),
    'hatch': ('you', 'Where was the hatch when he came up to you?'),
    'name': ('maj', 'Tomas. He’d come by most mornings with his dog.'),
    'dog': ('maj', 'She used to sit outside, just there. He’d buy her a cone. No ice cream.'),
    'trailer': ('maj', 'He was coming back this morning to help get the freezer onto a trailer.'),
    'somebody': ('maj', 'I’ll have to find somebody else to do it.'),
    'before': ('you', 'Can you take me through last night? Right from the beginning.'),
    'palm': ('maj', 'I was pulling this down. A hand comes under it, just here.'),
    'scoop': ('maj', 'I was cross, actually. I’d already washed the scoop.'),
    'asked': ('maj', 'Then he asked me how long she’d been under.'),
    'who': ('you', 'Could you see who he meant?'),
    'look': ('maj', 'I had to shove it all the way back up to look. By then he’d gone down the beach.'),
    'again': ('you', 'Did you put it back up again later that evening?'),
    'cups': ('maj', 'No. I left it up until the crews had gone.'),
    'counter': ('maj', 'When I came back, the counter was covered in cups. Nobody had finished a thing.'),
    'show': ('you', 'Is that you, there?'),
    'down': ('maj', 'That’s me pulling it down. I thought I was going home.'),
    'up': ('maj', 'Yes. That’s me pushing it back up to look for her.'),
    'unclear': ('maj', 'I can’t tell from that bit. Can you see the front of the kiosk?'),
    'bye': ('maj', 'Mind your fingers. Those chairs fold up on you.'),
}
phone = {'called', 'note', 'sara', 'blind'}
quiet = {'sent', 'afraid', 'write', 'offer', 'okay', 'wish', 'somebody', 'bye'}
reads = {'sent': script['sent'][1].replace('Maj', 'Mai'),
         'called': script['called'][1].replace('Johan', 'Yohan'),
         'name': script['name'][1].replace('Tomas', 'Thomas')}
chosen = {}
studio.LINES = {key: (who, text, reads.get(key), {'': chosen.get(key, 1)})
                for key, (who, text) in script.items()}
studio.CHOSEN = {key: f'{key}-{who}-{chosen.get(key, 1)}' for key, (who, _) in script.items()}


def pack():
    cues = {}
    stage.mkdir(exist_ok=True)
    for i, (key, (who, text)) in enumerate(script.items()):
        x = sf.read(work / 'takes' / (studio.CHOSEN[key] + '.wav'))[0]
        x = dusk.enter(studio.trim(dusk.spread(x)))
        if key in phone:
            x = studio.telephone(x, 500 + i)
        y = studio.outdoors(x, 0 if who == 'you' else 1.4)
        y[-1680:] *= np.linspace(1, 0, 1680)[:, None]
        level = -16 if key in quiet or key in phone else -14
        for _ in range(4):
            y = studio.limit(y * 10**((level - studio.loudness(y.mean(1))) / 20))
        wav = work / (key + '.wav')
        sf.write(wav, y, studio.hz)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(wav), '-c:a', 'alac',
                        str(stage / (key + '.m4a'))], check=True)
        cues[key] = dict(who=who, text=text, seconds=round(len(y) / studio.hz, 4),
                         mouth=studio.lips(y.mean(1)))
    (stage / 'Lines.json').write_text(json.dumps(cues, ensure_ascii=False, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    command, *args = sys.argv[1:]
    if command == 'takes':
        studio.takes(set(args))
    elif command == 'check':
        studio.check(set(args))
    elif command == 'pack':
        pack()
