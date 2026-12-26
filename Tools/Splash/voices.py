"""Before the splash. The same fourteen-second film, and the same two siblings."""
import importlib.util
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('dusk', root / 'Tools/Evening/voices.py')
dusk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dusk)
studio = dusk.old
stage = root / 'Sources/Kitchen/Stage/Splash'
work = root / 'work/splash/voice'
studio.work = work

lines = {
    'wall': ('elin', 'Can we sit here a minute?'),
    'door': ('elin', 'Just leave them by the door. What did Maj say?'),
    'told': ('you', 'She was closing up. He put his hand under the hatch.'),
    'said': ('you', 'He asked how long she’d been under. She had to push it back up to see who he meant.'),
    'later': ('elin', 'She never put it down again?'),
    'open': ('you', 'She said she left it open till everyone had gone.'),
    'awake': ('elin', 'I lay awake last night, going over it.'),
    'maybe': ('elin', 'What if he saw me jump, and thought I hadn’t come back up?'),
    'camera': ('you', 'You can see the front of the kiosk in the film.'),
    'when': ('elin', 'When he asked her, where was I?'),
    'found': ('you', 'I think I can show you. Here.'),
    'closing': ('elin', 'He stopped her closing it. When did she open it again?'),
    'noise': ('elin', 'Go back to that noise. The two knocks.'),
    'both': ('elin', 'Can you show me both? In the same picture.'),
    'again': ('elin', 'Hang on. Play it again.'),
    'rising': ('elin', 'That’s her putting it back up?'),
    'bythen': ('you', 'She said he’d already asked her by then.'),
    'standing': ('elin', 'I’m still standing there.'),
    'take': ('elin', 'Let me see that a second.'),
    'who': ('elin', 'So who was he trying to get to?'),
    'unknown': ('you', 'I don’t know.'),
    'only': ('you', 'All I can see is you.'),
    'certain': ('you', 'If Maj’s right about when he asked, it couldn’t have been your jump.'),
    'mum': ('elin', 'Can I see the picture you picked for Mum?'),
    'feet': ('elin', 'You even got my feet in. Send her that one.'),
    'chance': ('elin', 'Absolutely no chance.'),
    'instead': ('elin', 'There. Send her that one.'),
}
quiet = {'wall', 'awake', 'maybe', 'when', 'standing', 'take', 'who', 'unknown', 'mum'}
chosen = {'maybe': 3, 'when': 3, 'who': 2, 'mum': 3, 'feet': 2, 'certain': 3}
variants = {'standing', 'again', 'who', 'maybe', 'feet', 'when', 'mum', 'rising', 'certain'}
studio.LINES = {
    key: (actor, words, words.replace('Maj', 'Mai'), {'': 3 if key in variants else 1})
    for key, (actor, words) in lines.items() if key != 'chance'
}
studio.CHOSEN = {key: f'{key}-{who}-{chosen.get(key, 1)}' for key, (who, _) in lines.items()}

# A small, involuntary laugh at the unflattering photograph.
studio.LINES['giggle'] = ('elin', lines['chance'][1], 'Hehehe... Absolutely no chance.', {'': 3})
studio.CHOSEN['chance'] = 'giggle-elin-3'

if __name__ == '__main__':
    command, *args = sys.argv[1:]
    if command == 'takes':
        studio.takes(set(args or studio.LINES))
    elif command == 'check':
        studio.check(set(args or studio.LINES))
    else:
        raise SystemExit('Use takes or check, then run pack.py')
