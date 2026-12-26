"""Lövvik on Monday. Use the same offline voices as the siblings at the cottage."""
import importlib.util
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('dusk', root / 'Tools/Evening/voices.py')
dusk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dusk)
studio = dusk.old
stage = root / 'Sources/Kitchen/Stage/Pool'
work = root / 'work/pool/voice'
studio.work = work

lines = {
    'where': ('you', 'Where are you?'),
    'here': ('elin', 'Over here. By the coffee machine.'),
    'ten': ('elin', 'It only takes coins. Have you got a ten?'),
    'found': ('you', 'Hang on. There’s one in here somewhere.'),
    'thanks': ('elin', 'Oh, thanks.'),
    'offer': ('you', 'Here. Have mine.'),
    'sugar': ('elin', 'Oh, I forgot. How much sugar do you put in this?'),
    'find': ('you', 'Did you find out?'),
    'site': ('elin', 'The website says it’s twenty-five metres long.'),
    'six': ('elin', 'I knew that when I was six.'),
    'tiles': ('elin', 'They used to paint it on the tiles. Just above the water.'),
    'fog': ('elin', 'Here. Can you see through that?'),
    'shallow': ('elin', 'One metre ten.'),
    'deep': ('elin', 'Two metres ten.'),
    'other': ('elin', 'What does it say at the other end?'),
    'photo': ('elin', 'Have you still got the picture from the paper?'),
    'rail': ('you', 'There’s a ladder in the photograph. Can you see it?'),
    'taken': ('you', 'That’s where they took the picture.'),
    'saturday': ('elin', 'Yes. I got that far on Saturday.'),
    'paper': ('you', 'It doesn’t say where they found her.'),
    'ask': ('you', 'Excuse me. The woman they pulled out. Which end was she at?'),
    'desk': ('medic', 'We aren’t talking about Saturday.'),
    'sorry': ('elin', 'I’m sorry. Come on.'),
    'tell': ('elin', 'I thought I’d be able to tell.'),
    'what': ('you', 'From what?'),
    'dunno': ('elin', 'I don’t know.'),
    'nobody': ('elin', 'I thought there’d be a bit nobody was swimming in.'),
    'belt': ('you', 'He was only in up to his belt.'),
    'ages': ('elin', 'He was standing there for ages.'),
    'think': ('you', 'I keep thinking about it too.'),
    'good': ('elin', 'Good. Well. You know what I mean.'),
}
quiet = {'sorry', 'tell', 'what', 'nobody', 'dunno', 'belt', 'ages', 'think', 'good'}
variants = {'ten', 'sugar', 'shallow', 'deep', 'site', 'six', 'nobody', 'ages', 'tell',
            'saturday', 'desk', 'good', 'what', 'dunno', 'here'}
chosen = {'here': 3, 'six': 3, 'site': 2, 'deep': 3, 'desk': 2, 'sugar': 2, 'ages': 2,
          'tell': 2, 'good': 3, 'dunno': 3, 'nobody': 2, 'what': 2, 'saturday': 3}
studio.LINES = {
    key: (actor, words, None, {'': 3 if key in variants else 1})
    for key, (actor, words) in lines.items()
}
studio.CHOSEN = {key: f'{key}-{who}-{chosen.get(key, 1)}' for key, (who, _) in lines.items()}

if __name__ == '__main__':
    command, *args = sys.argv[1:]
    if command == 'takes':
        studio.takes(set(args or studio.LINES))
    elif command == 'check':
        studio.check(set(args or studio.LINES))
    else:
        raise SystemExit('Use takes or check, then run pack.py')
