# People up close

Everybody at Talluddsbadet comes from [cast.py](../Cast/cast.py). It is enough on the other side of the beach, but not for somebody who stands an arm's length away and talks. Those the player meets face to face have a second, finer version. It has the same joints and proportions and plays the same acts. Only the place where somebody stands may have to move when the finer clothes touch something, as `counter` in [acting_day.py](../Morning/acting_day.py) did. So far these are Maj, Sara, the police officer, Johan and Anders. Elin has a body of her own, and the rest are only seen from afar.

The game picks the finer version when the head is taller than a ninetieth of the picture. `Near.swift` loads and draws it, `Near.metal` lights it.

## The parts

- `common.py` runs cast.py's own definitions for one person and gives their skeleton, body and acts to the other scripts. Everything is made in the rest pose: metres, soles at zero, facing −y.
- `face.py` makes head, eyes, mouth, arms and hands, eleven expressions, and the brows, lashes and down. `skin.py` paints the skin and its relief, one sheet for face and throat and one for the hands.
- `hair.py` grows Maj's hair, strand by strand, and `crop.py` that of the others: short hair, and Sara's wet hair.
- `clothes.py` lets Maj's clothes fall and adds seams, hems and buttons. `beach.py` does it for those who swim, and `uniform.py` for the officer.
- `shade.py` works out how much of its surroundings every point sees, as a mean over the acts.
- `lips.py` finds the sounds in the recorded lines and writes the shapes of the mouth to `Lips.json` beside the lines of each scene. Run it again after a new recording.
- `pack.py` writes `Maj.bin`, `Maj.json` and `Maj.jpg` in `Sources/Kitchen/Stage/Pier`, and so on for the others. `coarse.py` thins the surface for it.
- `look.py` renders the parts in a plain studio, to judge them without the light of a scene.

## Parts

What somebody can take off is a part of its own, named as in `Person.wears`: `tee`, `openblanket`, `watch`, `unfastened`. Skin that a shirt or a blanket hides belongs to a part that is drawn only without it. What the swimwear covers is not in the files at all, and `pack.py` stops when the swimwear is missing. If `Person.wears` names something that the finer version does not have, the game draws the plain one.

## Cost

A phone lights every triangle at least once for each block of four pixels it touches, so triangles of two pixels cost far more than they show. `coarse.py` therefore makes four surfaces over the same points, off by at most 0.3, 0.6, 1.2 and 3 mm in form, direction or colour. `Near.swift` takes the thinnest one whose error stays below a pixel, and the last one for shadows. Where cloth has two sides a millimetre apart, the inner one is left out farther than 35 mm from a hem. Nobody sees it there, and in a thinner surface it would come through the outer one. Which side is the inner one is decided for a whole side at once, never point by point: under an arm the nearest skin is that of the arm, and single points would tear holes. The step to a thinner surface must not come sooner than a quarter of a pixel either, or the inside of a collar and of a blanket shows through near their hems. The light on the hair is worked out once for each point of a hair, in the kernel `comb`, before it is drawn. On a Mac with an M1 Pro, Maj costs 0.7 ms more than her plain version at the hatch. Without the two steps it was 2.3 ms.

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

For the others, with `johan` as an example. The scalp takes its colour from the hair, so the skin is painted after the hair has grown.

```sh
near face figure johan
near crop johan groom && near crop johan mask
near beach johan shorts tee gather mask      # for the officer: near uniform sew mask
near face fine johan
/usr/bin/python3 Tools/Near/skin.py paint johan
near shade johan
/usr/bin/python3 Tools/Near/pack.py johan
```

When only `figure.npz` is new, `mask` is enough instead of `groom` and the clothes.
