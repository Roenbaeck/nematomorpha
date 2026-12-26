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

# Separate fictional voices. Neither person on the recording is the woman who died.
studio.NEW.update(
    reporter=dict(seed=87107,
        reference_text="You were one of the first people to get there that morning. What do you remember about it?",
        direction="A male local radio reporter of about forty, clear mid range, speaking natural contemporary British English with a very light Swedish inflection. He is quietly asking one person a sensitive question. Respectful, measured, conversational. Clean dry studio microphone, no background or music."),
    witness=dict(seed=88104,
        reference_text="It was the same as any other Saturday. I usually go in just after eight. I still can't quite believe it happened.",
        direction="A Swedish woman in her early fifties, a low, slightly grainy, clear female voice speaking natural contemporary British English with a light Scandinavian inflection. She is recalling yesterday's accident to a reporter. Slightly breathless and shaken, trying to keep her composure. Everyday talk with little hesitations. Restrained film acting. Dry close microphone, no background or music."))

lines = {
    'where': ('you', 'Where are you?'),
    'here': ('elin', 'Over here. By the coffee machine.'),
    'ten': ('elin', 'It only takes coins. Have you got a ten?'),
    'found': ('you', 'Hang on. There’s one in here somewhere.'),
    'thanks': ('elin', 'Oh, thanks.'),
    'offer': ('you', 'Here. Have mine.'),
    'sugar': ('elin', 'Oh, I forgot. How much sugar do you put in this?'),
    'find': ('you', 'The woman they pulled out on Saturday. Did you find out how deep the water was?'),
    'site': ('elin', 'The website says it’s twenty-five metres long.'),
    'six': ('elin', 'I knew that when I was six.'),
    'feet': ('you', 'You wanted to know if she could stand up.'),
    'cap': ('elin', 'Did you see the woman in the red cap when you came in?'),
    'waited': ('you', 'Yeah. I waited for her to move.'),
    'same': ('elin', 'So did I.'),
    'broadcast': ('elin', 'There was a woman on the radio yesterday. She was there when it happened.'),
    'saw': ('you', 'Did she see what happened?'),
    'listen': ('elin', 'She was the one who found her. Listen.'),
    'report': ('reporter', 'Can you tell us what happened?'),
    'backstroke': ('witness', 'I was doing backstroke.'),
    'length': ('witness', 'I’d pushed off from the starting blocks and swum a length.'),
    'shoulder': ('witness', 'When I reached back for the wall, I caught somebody’s shoulder.'),
    'apology': ('witness', 'I said sorry.'),
    'twice': ('witness', 'I remember saying sorry twice before I realised she wasn’t moving.'),
    'which': ('elin', 'Which end has the starting blocks?'),
    'tiles': ('elin', 'They used to paint the depth on the tiles. Just above the water.'),
    'fog': ('elin', 'Here. Can you see through that?'),
    'shallow': ('elin', 'One metre ten.'),
    'deep': ('elin', 'Two metres ten.'),
    'blocks': ('you', 'There. Those are the starting blocks.'),
    'over': ('you', 'That’s over my head.'),
    'across': ('elin', 'She swam a whole length. From here.'),
    'follow': ('you', 'Watch the woman in the red cap.'),
    'wall': ('elin', 'There. That’s the wall she reached for.'),
    'stand': ('you', 'She could have stood up.'),
    'yeah': ('elin', 'Yeah.'),
    'foundher': ('you', 'That’s where they found her, though. She could’ve gone under further out.'),
    'know': ('elin', 'I know.'),
    'ask': ('you', 'Excuse me. The woman on Saturday. Did anyone see her go under?'),
    'desk': ('medic', 'We aren’t talking about Saturday.'),
    'sorry': ('elin', 'I’m sorry. Come on.'),
    'tomas': ('you', 'You’re thinking about Tomas, aren’t you?'),
    'swimming': ('elin', 'He wasn’t even swimming.'),
    'standing': ('elin', 'He was just standing there.'),
    'belt': ('you', 'He was only in up to his belt.'),
    'ages': ('elin', 'He was standing there for ages.'),
    'think': ('you', 'I keep thinking about it too.'),
    'good': ('elin', 'Good. Well. You know what I mean.'),
}
quiet = {'yeah', 'know', 'foundher', 'tomas', 'swimming', 'standing', 'same', 'waited', 'sorry', 'belt', 'ages', 'think', 'good'}
variants = {'find', 'feet', 'cap', 'waited', 'same', 'blocks', 'shallow', 'deep', 'site', 'six', 'ten',
            'here', 'desk', 'sugar', 'good', 'ages', 'broadcast', 'listen', 'report', 'backstroke',
            'length', 'shoulder', 'apology', 'twice', 'which', 'across', 'stand', 'yeah', 'foundher',
            'know', 'tomas', 'swimming', 'standing'}
chosen = {'here': 3, 'six': 3, 'site': 2, 'deep': 3, 'desk': 2, 'sugar': 2, 'ages': 2, 'good': 3, 'standing': 2}
# Match Maj's pronunciation at the lake.
read = {'tomas': lines['tomas'][1].replace('Tomas', 'Thomas')}
studio.LINES = {
    key: (actor, words, read.get(key), {'': 3 if key in variants else 1})
    for key, (actor, words) in lines.items()
}
studio.CHOSEN = {key: f'{key}-{who}-{chosen.get(key, 1)}' for key, (who, _) in lines.items()}

if __name__ == '__main__':
    command, *args = sys.argv[1:]
    if command == 'design':
        studio.design()
    elif command == 'takes':
        studio.takes(set(args or studio.LINES))
    elif command == 'check':
        studio.check(set(args or studio.LINES))
    else:
        raise SystemExit('Use design, takes or check, then run pack.py')
