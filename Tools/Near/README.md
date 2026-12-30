# People up close

Everybody at Talluddsbadet comes from [cast.py](../Cast/cast.py). It is enough on the other side of the beach, but not for somebody who stands an arm's length away and talks. Those the player meets face to face have a second, finer version. It has the same joints and proportions and plays the same acts. Only the place where somebody stands may have to move when the finer clothes touch something, as `counter` in [acting_day.py](../Morning/acting_day.py) did. So far this is Maj.

The game picks the finer version when the head is taller than a ninetieth of the picture. `Near.swift` loads and draws it, `Near.metal` lights it.

## The parts

- `common.py` runs cast.py's own definitions for one person and gives their skeleton, body and acts to the other scripts. Everything is made in the rest pose: metres, soles at zero, facing −y.
- `face.py` makes head, eyes, mouth, arms and hands, eleven expressions, and the brows, lashes and down. `skin.py` paints the skin and its relief, one sheet for face and throat and one for the hands.
- `hair.py` grows the hair, strand by strand.
- `clothes.py` lets the clothes fall and adds seams, hems and buttons.
- `shade.py` works out how much of its surroundings every point sees, as a mean over the acts.
- `lips.py` finds the sounds in the recorded lines and writes the shapes of the mouth to `Evening/Lips.json` and `Morning/Lips.json`. Run it again after a new recording.
- `pack.py` writes `Maj.bin`, `Maj.json` and `Maj.jpg` in `Sources/Kitchen/Stage/Pier`.
- `look.py` renders the parts in a plain studio, to judge them without the light of a scene.

## Light

Nothing of the light is baked, because the same Maj stands under the lamps on Friday evening and in the shade behind the counter on Saturday morning. Sun, sky, lamps and shadows are those of `Lake.metal`. Inside the kiosk the open hatch is a real window: `window` in `Near.metal` works out how much of what a surface sees is the hatch, from its four corners. It uses the lamps of `Lake.metal`. The corners are those of the hatch in `Lake.metal` and [kiosk.py](../Opening/kiosk.py) to within a few centimetres. Change them together.

The hair is drawn as ribbons that are never thinner than a pixel. A thinner hair covers less of the pixel instead. The hairs lie in random order in the file, so farther away the game draws the first part of them, each a little wider.

## Rebuilding

Blender with Cycles, the files that cast.py needs in `work`, and PocketSphinx in `work/alignment` for the lips. Run from the repository root.

```sh
near() { blender -b --factory-startup --python-exit-code 1 --python "Tools/Near/$1.py" -- "${@:2}"; }
near face figure
/usr/bin/python3 Tools/Near/skin.py paint
near face fine
near hair groom
near clothes dress trousers apron sew
near shade maj
/usr/bin/python3 Tools/Near/pack.py maj
/usr/bin/python3 Tools/Near/lips.py maj
swift test -c release
swift build -c release
WIDTH=2622 HEIGHT=1206 .build/release/KitchenPreview --evening --bare --still work/near/evening%d.png 24,37,145
WIDTH=2622 HEIGHT=1206 .build/release/KitchenPreview --morning --bare --still work/near/morning%d.png 117,150
```
