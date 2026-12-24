# Making the next scene

The beach, the people, their movement, the voices and the controls are kits now. This is the order that worked for [the man in the shirt](Shallows/README.md). Every step can be looked at before the next one starts.

1. **Shooting script.** Copy the layout of [Shallows/README.md](Shallows/README.md): places in metres, people, stretches with their lengths, acts, lines, files. Decide which stretches are loops that wait for the player. Read each line of sight from the player’s position, so that nobody stands in front of what matters.
2. **Game logic.** Write a `Drama` as in [Shallows.swift](../Sources/Kitchen/Shallows.swift): tables for who does what, which lines and sounds begin when, and what the player can touch. It is a function of time and choices. It plays with placeholders long before there is anything to see, and the tests play it through in a fraction of a second.
3. **People.** Add them to [Cast/cast.py](Cast/cast.py). Each is the same body with other proportions, clothes and hair.
4. **Movement.** Write the acts with [Cast/acting.py](Cast/acting.py) from recorded clips. Look at them with [Cast/preview.py](Cast/preview.py).
5. **Voices and sounds.** Follow [Shallows/voices.py](Shallows/voices.py) and [Shallows/sound.py](Shallows/sound.py).
6. **Look.** Draw any second of the scene as the phone draws it, controls included:

```sh
swift build -c release
.build/release/KitchenPreview --shallows --still work/scene-%d.png 8,24,47,66
.build/release/KitchenPreview --shallows --from found --aim -2,3.8,0.4 --reach 0.2 --still work/hand.png 11
```

Steps 3, 4 and 5 do not depend on each other once the script is settled. They can be made at the same time.

## What each kit gives

| Kit | Reuse |
| --- | --- |
| `ScenePlayer` in [Drama.swift](../Sources/Kitchen/Drama.swift) | Clock, picture, sound that follows the picture, pause, interruption by a phone call, measurement on the phone |
| `Person`, `ActCue`, `Acts`, `Cast` in [Cast.swift](../Sources/Kitchen/Cast.swift) | Anybody doing anything, blended from one act to the next |
| `PierView`, `PierShot`, `Stir` | A camera anywhere on the beach. Wet clothes, ripples and silt follow from where people stand and how they move. |
| [Controls.swift](../Sources/Kitchen/Controls.swift) | Buttons, captions with names, marks on things in the picture that also work with VoiceOver |
| [Lake.metal](../Sources/Kitchen/Stage/Pier/Lake.metal) and [Cast.metal](../Sources/Kitchen/Stage/Pier/Cast.metal) | Water, light and shadow, skin, hair and seven kinds of cloth |
