# Making the next scene

The beach, the people, their movement, the voices and the controls are kits now. This is the order that worked for [the man in the shirt](Shallows/README.md) and [who else was in the water?](Evening/README.md). Every step can be looked at before the next one starts.

1. **Shooting script.** Copy the layout of [Shallows/README.md](Shallows/README.md): places in metres, people, stretches with their lengths, acts, lines, files. Decide which stretches are loops that wait for the player. Read each line of sight from the player’s position, so that nobody stands in front of what matters.
2. **Game logic.** Write a `Drama` as in [Evening.swift](../Sources/Kitchen/Evening.swift): tables for who does what, which lines and sounds begin when, and what the player can touch. It is a function of time and choices. It plays with placeholders long before there is anything to see, and the tests play it through in a fraction of a second.
3. **People.** Add them to [Cast/cast.py](Cast/cast.py). Each is the same body with other proportions, clothes and hair.
4. **Movement.** Write the acts with [Cast/acting.py](Cast/acting.py) from recorded clips. Look at them with [Cast/preview.py](Cast/preview.py).
5. **Voices and sounds.** Follow [Evening/voices.py](Evening/voices.py) and [Evening/sound.py](Evening/sound.py). Both take what they can from the scene before.
6. **Look.** Draw any second of the scene as the phone draws it, controls included:

```sh
swift build -c release
.build/release/KitchenPreview --shallows --still work/scene-%d.png 8,24,47,66
.build/release/KitchenPreview --shallows --from found --aim -2,3.8,0.4 --reach 0.2 --still work/hand.png 11
```

To see a pose, a garment or a thing on the beach before the scene can be played, describe the picture in a small file:

```sh
cat > work/sheet.json <<'SHEET'
{"eye": [-6.34, -4.0, 2.15], "aim": [-7.8, -4.2, 2.0], "hour": "dusk", "props": ["cups"], "gone": ["bar"],
 "people": [{"id": "maj", "act": "maj.tell"}, {"id": "police", "act": "police.listen", "time": 3}]}
SHEET
.build/release/KitchenPreview --stage work/sheet.json --still work/hatch-%d.png 0,1,2
```

Steps 3, 4 and 5 do not depend on each other once the script is settled. They can be made at the same time.

## What to look for

Mistakes that the reviews of the last two scenes found more than once. Go through the list before calling a scene finished.

* **Lines of sight.** Stand where the player stands in every stretch. Two rings on top of each other mean that somebody hides somebody else.
* **Somebody goes where they say.** If a line announces that somebody leaves, they leave while the player can still see it.
* **Nobody freezes.** An act that does not loop stops on its last picture. It has to last longer than the stretch can.
* **Nothing changes in sight.** Somebody who leaves, a garment that is taken, a thing that is picked up: do it in the dark or out of the picture. Turn round in every stretch and see who is still there.
* **Hands.** Draw every act from the player's place and from the front. Forearms go through bodies, and what is held hangs beside the hand.
* **Looks.** Whoever speaks looks at the one they speak to, and the others look at whoever speaks. A loop cannot know when a line comes, so conversations need acts as long as the stretch.
* **Names.** A sound and a line must differ in more than a capital letter. On a Mac `Oar` and `oar` are one file, on a phone they are two.
* **Captions.** A question stays until it is answered. The name of a sound goes when the sound does.
* **Fingers.** Whatever invites a pull has to be pulled in a screen test, not only touched.
* **Both kinds of player.** Play it with one who knows the way and one who does nothing. Then with one who only looks around.

## What each kit gives

| Kit | Reuse |
| --- | --- |
| `ScenePlayer` in [Drama.swift](../Sources/Kitchen/Drama.swift) | Clock, picture, sound that follows the picture, pause, interruption by a phone call, measurement on the phone |
| `Soundtrack`, `Company`, `Stroll`, `Gaze` in [Staging.swift](../Sources/Kitchen/Staging.swift) | Lines one after another, people who go over from one act to the next, walks round what stands in the way, and where somebody looks |
| `Person`, `ActCue`, `Acts`, `Cast` in [Cast.swift](../Sources/Kitchen/Cast.swift) | Anybody doing anything, blended from one act to the next |
| `PierRenderer.init(_:)`, `Setting` | The same light, water, people and controls at another place. A place is a world, its people, their acts and a far shore in a folder of its own, as in [Boathouses](Boathouses/README.md). [Closing](Closing/README.md) is the old beach with other things on it: its file only lists which triangles of the beach are kept. [Asking](Asking/README.md) is that place half an hour later. |
| `PhonePage` in [PhonePages.swift](../Sources/Kitchen/PhonePages.swift) | What a phone in somebody’s hand shows: a call, a message that plays, a thread, names. `PierShot.page` puts it on the glass |
| `Tabletop` in [AskingTable.swift](../Sources/Kitchen/AskingTable.swift) | Small things on a table that a finger pushes about. They push each other |
| `PierShot.moves` | Doors, a trailer, a boat: anything the world names can be turned and moved each second, with its shadow and the grain of its wood. `ActCue.frame` lets somebody go along with it. |
| `PierView`, `PierShot`, `Stir`, `Hour` | A camera anywhere on the beach, in the low sun, at dusk or under a white sky. Things with a name can be added, taken away or moved. Wet clothes, ripples and silt follow from where people stand and how they move. |
| [Controls.swift](../Sources/Kitchen/Controls.swift) | Buttons, captions with names, menus, title cards, looking around, marks on things in the picture that also work with VoiceOver |
| [Lake.metal](../Sources/Kitchen/Stage/Pier/Lake.metal) and [Cast.metal](../Sources/Kitchen/Stage/Pier/Cast.metal) | Water, light and shadow, skin, hair and nine kinds of cloth |
