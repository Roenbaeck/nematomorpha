"""Everything Tools/Cast/cast.py knows, with Nils added to its tables.

cast.py keeps its people in tables and writes to its own folders. Nothing of it is changed: its text is
read, given one more person, and run with its results turned to work/tmp/boathouses/people. The people
of the lake stay byte for byte what they are.

    from wardrobe import cast, NILS
    c = cast()              # its functions and tables as a dictionary
"""
from pathlib import Path
import math, sys
import numpy as np

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[2]
spare = root/'work/tmp/boathouses/people'
spare.mkdir(parents=True, exist_ok=True)

# Maj's younger brother, 64. Her nose and her light eyes, on a broad man who has carried things all his life.
NILS = dict(height=1.75, belly=.044, shape=dict(gender_male=1, age_old=.74, weight_max=.72, muscle_max=.22,
    face_nose_width_incr=.40, face_nose_length_incr=.30, face_jaw_width_incr=.42, face_cheekbones_incr=.25,
    face_lips_decr=.40, face_ear_size_incr=.40, face_chin_incr=.10, face_eye_size_decr=.12))
# Colours in linear light.
BLUE, FLANNEL, BROWN = (.096, .140, .218), (.330, .092, .062), (.108, .076, .046)
GREEN, SOLE, CAP = (.036, .072, .034), (.052, .043, .030), (.078, .088, .070)
WEARS = dict(
    boots=dict(colour=GREEN, sole=SOLE),
    jeans=dict(colour=BROWN, drape=(26, .042, .12), press=2, wider=.006, ends=.262, tucked=.345),
    shirt=dict(colour=FLANNEL, drape=(44, .060, .030), longer=.030, wider=.007),
    jacket=dict(colour=BLUE, drape=(30, .030, .14), wider=.004, open=1))
LOOK = dict(skin=(.95, .755, .655), ruddy=1.15, rough=.40, hair='short04', close=.70, colour=(.300, .292, .280), grey=.75,
            iris=(.8, 1., 1.25),
            years={'head': {'head-age-incr': .75, 'head-fat-incr': .10}, 'neck': {'neck-double-incr': .30}, 'chin': {'chin-jaw-drop-incr': .45},
                   'mouth': {'mouth-angles-down': .12, 'mouth-laugh-lines-in': .8, 'mouth-upperlip-volume-decr': .5},
                   'eyes': {'eye-bag-out': .5, 'eye-bag-incr': .35, 'eye-eyefold-down': .5}, 'cheek': {'cheek-inner-decr': .2, 'cheek-trans-down': .4}},
            wrinkles=.85)
TEAL, STRING = (.041, .083, .089), (.078, .112, .118)


def changed(text, *pairs):
    """Replace pieces of a script. Each has to be there exactly once, or the script is no longer the one meant."""
    for a, b in pairs:
        assert text.count(a) == 1, (text.count(a), a[:100])
        text = text.replace(a, b)
    return text


def cast(only=('nils',), extra=()):
    """Run the definitions of cast.py for the people in `only`."""
    path = root/'Tools/Cast/cast.py'
    text = path.read_text().split("\nif __name__=='__main__':")[0]
    text = changed(text,
        ('\nrigs={name:rigged(', '\nPEOPLE["nils"]=NILS_\nPEOPLE={n:p for n,p in PEOPLE.items() if n in ONLY_}\nrigs={name:rigged('),
        ("(work/'rigs.json').write_text", "(spare_/'rigs.json').write_text"),
        ("saved=work/f'drape-{key}.npy'", "saved=work/f'drape-{key}.npy'\n    if not saved.exists():saved=spare_/f'drape-{key}.npy'"),
        # The hooded sweatshirt in the colour it has in the kitchen.
        ('grey=(.355,.350,.340);low_', 'grey=HOOD_[0];low_'),
        # It hangs from her shoulder blades, and is gathered into the hem.
        ("q+=surface_normals(q,f)*.004\n    st=flatten(q,f,g,joints);o=sheet('Sweatshirt'", "q+=surface_normals(q,f)*.004;q=HANG_[0](q,arms)\n    st=flatten(q,f,g,joints);o=sheet('Sweatshirt'"),
        ("mass=.32));put(o,clear(pressed(o,1),solid,.007))", "mass=.32));put(o,clear(pressed(o,1),solid,.007));put(o,HANG_[1](coords(o),grouped(o)))"),
        ("made.append(piece(q,f_,own,(.52,.51,.48),WEAVE));q,f_", "made.append(piece(q,f_,own,HOOD_[1],WEAVE));q,f_"),
        ("7,.005);made.append(piece(q,f_,own,(.52,.51,.48),WEAVE))", "7,.005);made.append(piece(q,f_,own,HOOD_[1],WEAVE))"),
        # An open jacket, and trousers that end inside a pair of boots.
        ("if name in ('jacket','shirt'):q=buttoned(", "if name in ('jacket','shirt') and not look.get('open'):q=buttoned("),
        ("    put(o,a)\n    if look.get('drape'):", "    if look.get('tucked'):a=tucked(a,tree(place(body),body.tris),look['tucked']*k,joints,k)\n    put(o,a)\n    if look.get('drape'):"),
        ("    # All layers bend with the body beneath them,", "    if look.get('tucked'):put(o,tucked(coords(o),tree(place(body),body.tris),look['tucked']*k,joints,k))\n    # All layers bend with the body beneath them,"),
        ("        if settings.get('ends'):\n", "        if item=='jeans' and settings.get('ends'):settings={**settings,'ends':settings['ends']*k}\n        elif settings.get('ends'):\n"),
        ("        elif item=='suit':\n            q,g,f=", "        elif item=='boots':v,f,o=booted(settings,joints,place,k)\n        elif item=='suit':\n            q,g,f="),
        ("    if any(i=='shoes' for *_,i in clothes):kept=", "    if any(i in ('shoes','boots') for *_,i in clothes):kept="),
        ("    if name=='rescue':loose+=helmet(", "    if name=='nils':loose+=capped(joints,place,k)\n    if name=='rescue':loose+=helmet("),
        ("    h=np.concatenate([v for v,_ in strands]);", "    if name=='nils':strands=[(v,f[~beneath(v[:,:3],joints,k)[f].any(1)]) for v,f in strands]\n    h=np.concatenate([v for v,_ in strands]);"),
        ("    if name=='tomas':\n", "    if name=='nils':\n        o=next(o for (_,o),(_,_,i) in zip(under,clothes) if i=='shirt')\n        clothes+=[(a,f,'trim') for a,f in buttons(o,joints,k,WEAR[name][2][1]['colour'])]\n    if name=='tomas':\n"),
        *extra)
    space = dict(__file__=str(path), __name__='cast', NILS_=NILS, ONLY_=only, spare_=spare, HOOD_=(TEAL, STRING), HANG_=[lambda q, arms: q, lambda q, weights: q])
    argv, sys.argv = sys.argv, sys.argv[:1]
    exec(compile(text, str(path), 'exec'), space)
    sys.argv = argv
    s = space
    s['LOOKS']['nils'] = LOOK
    s['WEAR']['nils'] = [('boots', WEARS['boots']), ('jeans', dict(pattern=s['WEAVE'], **WEARS['jeans'])),
                         ('shirt', dict(pattern=s['CHECK'], **WEARS['shirt'])), ('jacket', dict(pattern=s['DENIM'], **WEARS['jacket']))]
    from outfit import capped, beneath, booted, tucked
    from functools import partial
    s['capped'], s['booted'], s['tucked'] = partial(capped, s), partial(booted, s), partial(tucked, s)
    s['beneath'] = beneath
    return s
