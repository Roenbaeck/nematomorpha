# The man in the shirt

Chapter One, scene 2 ([PLOT.md](../../PLOT.md#2--the-man-in-the-shirt)). Friday, 18:52, on the same beach as [the opening](../Opening/README.md), minutes after the film of Elin's jump. This is the shooting script. Everything built for the scene agrees with the places, times, names and file formats below. Change them here first.

The fate of the man is fixed. There is no score and no hint that a faster tap would have saved him. Nobody speaks about hair, and no strand is ever shown. That Elin feels something in her hand has to be told by what she does with it. Nothing graphic: his face is turned away or hidden by the people around him from the moment they bring him in. He is not in the film of the jump. The others are: Anders, Sara, Johan, Vera and Nour are on the beach from the first picture of the opening.

## Places

Metres, as in `Tools/Opening`. +y points out into the lake, −x is the side of the kiosk. The lake is at z 0 and the boards at z 0.441. The bed of the lake and the beach are `relief(x, y)` in `Tools/Opening/shore.py`. A heading of 0 faces −y and grows anticlockwise, so π/2 faces +x.

| Name | Where | What |
| --- | --- | --- |
| Pier | x −0.985 … 0.985, y −1 … 12.66 | The long arm. The short arm runs from there to x 5.9 along y 11.67. |
| TIP | (5.00, 11.67) | Where the player stood to film |
| ELIN | (0.35, 8.75) | Where she stands after climbing out. From TIP she leaves the view of SPOT free. |
| Ladder | x 1.215, y 6.85 … 7.45 | On the east side. It leads down into 1.4 m of water. |
| White board | y 5.83 | The repair across the pier. It moved here from y 2.47, where the lake was ankle-deep. |
| SPOT | (−1.62, 5.83) | Where he stands, 0.64 m from the edge, in 1.02 m of water |
| WRONG | (−3.40, 4.30) | Where Sara looks first |
| Sign | (−1.75, −2.30) | Faces the pier: Talluddsbadet, Talluddsvägen |
| Bicycles | (−0.35 … 2.30, −8.9) | The road passes behind them up to the gate at (2.55, −19.6) |
| SAND | (−3.30, −0.35) | Where he is laid, head towards the kiosk, feet towards the lake |
| SHORE | (−2.75, 1.75) | Where Elin stands by herself at the end, at the edge of the lake |
| Straw bag | (−4.80, −0.10) | On the striped towel, clear of the responders |
| Road barrier | by the gate | Closed until `crews`, then raised |

## People

`Tools/Cast/cast.py` builds everyone but Elin. All share her 27 joints, each on their own proportions.

| Id | Who | Looks |
| --- | --- | --- |
| `tomas` | The man in the shirt, about 57 | 1.79 m. Pale checked shirt with a collar, long sleeves, worn outside dark grey trousers. Brown shoes. Short greying hair. |
| `sara` | The woman from the shallows, about 35 | 1.68 m. Navy swimsuit, wet fair bob |
| `johan` | The man who wades out, about 40 | 1.84 m, broad. Rust-red swimming shorts, short dark-fair hair |
| `anders` | The man on the towel, about 62 | 1.76 m, heavy. Faded blue shorts, grey hair |
| `nour` | By the bicycles, about 19 | 1.72 m, slight. Mustard T-shirt, denim, trainers, short black hair |
| `medic` | Both of the ambulance crew | 1.78 m. Yellow high-visibility jacket with reflective bands, dark green trousers, black boots |
| `vera` | Looks on from the grass, about 45 | 1.66 m. White T-shirt, sand-coloured shorts, bare feet, brown bob |

## The scene

Times count from the start of each stretch. A loop runs until the player acts or the stretch runs out.

| Stretch | Length | What happens |
| --- | --- | --- |
| `wade` | 16 s | The player lowers the phone at TIP. Tomas crosses the sand from (−3.56, −1.04), walks into the lake without slowing for the cold, reaches SPOT at 12.5 s and has turned to face the pier at 14 s, his head tipped a little to one side. Elin swims from (2.20, 9.50) to the ladder (5 s), climbs it (9.5 s), and stands at ELIN from 13 s, looking his way. Anders calls from his towel at 4.6 s. Tomas does not hear him. |
| `listen` | loop, 26–36 s | He stands and listens. Elin watches him, sometimes glancing at the player. The player can walk up behind her and, once there, show her the picture. She says `standing` to a player who has looked elsewhere, otherwise `still`. |
| `under` | 9 s | He bends forward, reaches under the boards with both hands (2.2 s) and is gone (3.4 s), drawn in under the pier rather than falling. Rings spread and the water turns brown. Elin wonders where he went (4.4 s), sets off for the edge (4.5 s) and calls down to him from her knees (8.0 s). |
| `wait` | about 26 s | Nobody is frightened yet. A man who ducks under a pier comes out on the other side of it. Sara, in the shallows at (−4.90, 3.40), turns round at the call. Anders says from his towel what everybody thinks (2.4 s). Elin asks the player to look (5.2 s). The player crosses to the east edge, or does so unasked at 12 s, and finds still water with the brown coming through under the boards. Back beside Elin the lake is just as still. At 22 s she asks how long he has been under. |
| `alarm` | 7.5 s | About 33 s after he went under. Sara says at 1.9 s that he is not coming up, wades two steps, and shouts for help at 3.2 s. Anders gets up from his towel. The phone dials 112 at 4.5 s. |
| `point` | loop, at most 14 s | The operator answers. Sara searches at WRONG, Elin kneels at the edge above SPOT. The player taps the place on the pier. |
| `cross` | 7 s | Sara wades to SPOT. Elin slides into the lake on the other side, at (1.45, 5.70), and looks under the boards. Johan runs in from the sand at (−5.40, 0.20) and joins them at (−2.15, 5.10). |
| `search` | loop | All three reach down and find nothing. The player runs ashore, reads the sign to the operator, and sends Nour to the gate. |
| `found` | 14 s | Several minutes later. Johan and Sara walk backwards with him between them, from (−2.10, 4.90) to the edge of the sand at (−3.10, 0.90). Elin pushes at his feet, falls behind, and from 7.5 s stands still at (−2.00, 3.80), knee-deep. From 4.7 s her right hand is drawn after him, closed, until it comes free (5.3 s). It stays closed. She looks after him. Then she raises the hand (7.0 s), supports it with the other one, opens it as it turns over (8.1–9.5 s) and looks. She starts back (9.95 s), shakes it four times (10.4–11.65 s), looks at him on the sand, brushes the palm twice with her left hand (12.2–12.95 s), and then holds her own wrist and looks at the hand again. |
| `sand` | loop, 20 s | He lies at SAND. Johan kneels on his lake side and presses, 110 a minute. Sara kneels at his head, her back to the player. The player has turned towards them. Elin still stands in the water, outside the picture. |
| `crews` | loop | Later. Two responders kneel on either side of him, hiding most of him. One has taken over the presses. The ambulance stands on the road by the bicycles. Sara shivers under a blanket at (−6.00, 0.10), Johan sits on the sand at (−5.20, −1.30). Elin stands alone at SHORE with her right hand, the one she looks at in the kitchen. She rubs its palm with the other hand, wipes it on her leg and looks at it again. Her goggles are off. It is 19:04. |

### Acts

One act is one person's movement in one stretch, in world coordinates. Loops close on themselves. An act starts in the pose and place in which the one before it ends, or close enough for a blend of 0.5 s.

| Act | Length | Notes |
| --- | --- | --- |
| `tomas.wade` | 16 s | |
| `tomas.listen` | loop 12 s | Nearly still. Breath, a slow sway from the water, the head tipped about 15 degrees. |
| `tomas.under` | 9 s | At the end he lies out of sight under the pier, at z below −0.8. |
| `tomas.carried` | 14 s | On his back at the surface, head towards the shore, arms held. Limp. |
| `tomas.lying` | loop, as `johan.press` | On his back at SAND. The chest gives with each press. |
| `elin.climb` | 16 s | |
| `elin.watch` | loop 12 s | At ELIN, facing SPOT. Wet and a little cold. |
| `elin.edge` | 9 s | From ELIN to the west edge at (−0.72, 6.10) during `under`. Her weight shifts at 2.5 s, she sets off at 4.5 s and ends on her knees, as `elin.peer` begins. |
| `elin.peer` | loop 8 s | On her knees at the edge, looking down, pointing at intervals. Serves `wait`, `alarm` and `point`. |
| `elin.enter` | 7 s | Up from her knees, across the boards, down into the lake on the east side. Ends as `elin.search` begins. |
| `elin.search` | loop 8 s | At (1.45, 5.70), 1 m deep, bending to look under the boards. |
| `elin.fallback` | 14 s | `found` |
| `elin.hand` | loop 8 s | Goes on from the end of `elin.fallback`: she holds her own wrist and looks at the hand. |
| `elin.shore` | loop 10 s | At the edge of the lake in `crews`. Her hand again. Her left hand rubs the palm until 4 s. At 5.2 s she wipes it down her thigh, twice, and at 8 s she looks at it again. |
| `elin.lookup` | 3 s | From `elin.shore`, begun when the player has turned to her: she wipes the hand on her leg once more, hears her name, stops with it there and looks at the player at (−0.60, 2.20). |
| `sara.stand` | loop 10 s | In the shallows, looking out at the lake. Also in the opening. |
| `sara.turn` | 4 s | From `sara.stand`: she hears Elin call and turns to the pier in two steps, 1.1 … 1.85 s. |
| `sara.look` | loop 8 s | There, looking from the brown water to Elin and back. |
| `sara.alarm` | 7.5 s | From `sara.look` to WRONG. She understands, shouts at 3.2 s and ends bent over the water, as `sara.search` begins. |
| `sara.search` | loop 8 s | At WRONG. Bent over, both hands under water. |
| `sara.cross` | 7 s | From WRONG to SPOT, looking up first at the voice that calls her there |
| `sara.reach` | loop 8 s | At SPOT. |
| `sara.bring` | 14 s | |
| `sara.kneel` | loop 6 s | At his head. |
| `sara.shiver` | loop 8 s | |
| `sara.answer` | 3 s | From `sara.shiver`: lifts a hand and points at Johan. |
| `johan.beach` | loop 10 s | The opening. Further along the sand at (−7.00, 0.15), where he leaves the kiosk’s hatch free in the film. |
| `johan.stand` | loop 10 s | On the sand at (−5.40, 0.20). |
| `johan.run` | 7 s | From the sand into the lake. He runs until the water takes his legs, then wades. |
| `johan.reach` | loop 8 s | |
| `johan.bring` | 14 s | |
| `johan.press` | loop 4.364 s | Eight presses. Straight arms, from the hips. |
| `johan.sit` | loop 8 s | Spent, arms on his knees. |
| `anders.sit` | loop 12 s | On the towel at (−2.75, −0.55), propped on one hand, looking at Tomas. In the opening he looks at Elin from there. |
| `anders.rise` | 7.5 s | `alarm`. Gets up from the towel and walks to the edge of the lake at (−2.35, 0.45). Heavy and stiff. |
| `anders.call` | loop 10 s | There, looking at the pier. Serves `point`, `cross` and `search`. |
| `anders.stand` | loop 10 s | At (−4.60, −2.60), from `found` on. |
| `nour.bikes` | loop 10 s | At (1.15, −7.90), looking towards the pier. Also in the opening. |
| `nour.run` | 6 s | Nods, turns and runs up the road towards the gate. |
| `medic.near` | loop, as `johan.press` | Kneels on his lake side and has taken over the presses, in the same rhythm. |
| `medic.far` | loop 8 s | Kneels on the other side, turned to the bag. |
| `vera.beach` | loop 10 s | The opening. At ease by the edge of the grass at (−11.00, 0.10), looking out over the lake. |
| `vera.watch` | loop 10 s | At (−7.20, −1.60). |

## Lines

Recorded in English. Only the seven lines spoken by the 112 operator go through `telephone()` in `voices.py`. During `pack`, it levels the headset recording, simulates an 8 kHz call with μ-law quantization, then colours the voice for a small speaker. The result is centred and keeps the original sample count at 24 kHz. The player’s replies stay in the open air. To check the contrast, listen to `what`, `gone` and `where` with the lake ambience playing.

| Id | Who | Text |
| --- | --- | --- |
| `lost` | anders | Lost something? |
| `looking` | elin | What’s he looking at? |
| `standing` | elin | No, look at him. He’s just standing there. |
| `still` | elin | He’s just standing there. |
| `notnow` | elin | Not now. Look. |
| `went` | elin | Where did he go? |
| `okay` | elin | Hey! Are you okay? |
| `other` | anders | He’ll come up on the other side! |
| `check` | elin | Can you see him over there? |
| `empty` | you | No. There’s nobody here. |
| `long` | elin | How long has he been under? |
| `up` | sara | He’s not coming up! |
| `help` | sara | Help! Somebody help! |
| `what` | operator | One one two. What’s happened? |
| `gone` | you | A man’s gone under, by the pier. He hasn’t come up. |
| `where` | operator | Can you see where he went under? |
| `there` | you | There! By the white board! |
| `here` | elin | Here! He went down here, by the white board! |
| `coming` | operator | Help is on the way. Stay on the line with me. |
| `place` | operator | Where exactly are you? |
| `address` | you | Talluddsbadet, the beach. The access road is Talluddsvägen. |
| `local` | anders | Talluddsvägen! Tell them Talluddsvägen! |
| `gate` | operator | Good. Can somebody go up to the road and meet the ambulance? |
| `ask` | you | You, by the bikes! Can you meet the ambulance at the gate? |
| `going` | nour | Yes! I’m going! |
| `offer` | nour | I’ll go up to the gate and meet them! |
| `got` | johan | We’ve got him! |
| `keep` | operator | Keep going. Hard and fast, in the middle of his chest. |
| `count` | johan | Eleven. Twelve. Thirteen. Fourteen. |
| `near` | operator | They’re with you any moment now. You’re doing everything right. |
| `who` | medic | Who was in the water with him? |
| `me` | sara | I was. And him. And a girl. |
| `whereis` | johan | Where is she? The girl who was with us? |
| `elin` | you | Elin? |

## Files

| File | Contents |
| --- | --- |
| `Stage/Pier/Cast.bin` | One vertex buffer for everybody, 96 bytes a vertex as `PersonVertex` in `Lake.metal`, then 32-bit indices |
| `Stage/Pier/Cast.json` | `{"vertices": n, "indices": m, "people": {id: {"rest": [27 × [x, y, z]], "parts": [{"name", "first", "count"}]}}}` |
| `Stage/Pier/Hair.png` | The strands of the three hairstyles on one sheet, with alpha |
| `Stage/Pier/Acts.bin` | Frames at 30 a second, 552 bytes each: for every joint a rotation as four signed normalised 16-bit integers (x, y, z, w) and the joint’s place in the world as three 32-bit floats, then the swing of the hair as three floats |
| `Stage/Pier/Acts.json` | `{"rate": 30, "acts": {id: {"who", "first", "count", "loop"}}}`, counted in frames |
| `Stage/Shallows/*.m4a` | Lines and sounds, Apple Lossless |
| `Stage/Shallows/Lines.json` | `{id: {"who", "text", "seconds", "mouth": [30 values a second, 0 … 1]}}` |

## Making it again

The scripts need Blender 5.3 and the offline voice setup described in [ART.md](../../ART.md#english-recordings).

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
python3 Tools/Blender/fetch.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P Tools/Cast/cast.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P Tools/Shallows/acts.py
PY=../GitHub/unmakemyday/.build/voice-audition/venv/bin/python
"$PY" -B Tools/Shallows/voices.py takes
"$PY" -B Tools/Shallows/voices.py pack
"$PY" -B Tools/Shallows/sound.py
swift build -c release
```

`ambulance.py` builds the ambulance and the crew’s things. It runs as part of `Tools/Opening/pier.py`. Its body, wheels and panels are also the base of the two vans in `Tools/Evening/vans.py`. `form()` sets another shape for as long as they are being built.

`acts.py` takes the names of single acts, so one can be corrected in seconds. It prints how far a planted foot slides, how far a hand misses its place, and what sinks into the ground. Sara’s blanket is draped on her pose in `sara.shiver`, so run `cast.py` again if that act changes. `sound.py feet` lists when the feet lift and land. Compare it with the times in `sound.py` after changing an act with steps.

`voices.py` works in steps: `design` makes a new voice, `takes` records, `check` measures every take and writes down what a speech recogniser hears, and `pack` finishes the takes named in `CHOSEN`. It refuses to pack a line that differs from the table above.

## Sources

The bodies, clothes and hair are the CC0 files of CharacterCreator, as in the kitchen. `fetch.py` lists them with checksums.

The movement comes from the Carnegie Mellon motion capture library. The [opening’s notes](../Opening/README.md#motion-capture) give the terms and the acknowledgement that belongs in the credits. The clips are 07_04, 14_34, 18_08, 40_10, 49_04, 69_18, 77_08, 77_28, 79_68, 79_73, 80_45, 81_08, 81_18, 82_05, 91_14, 111_06, 126_04, 137_28, 140_01 and 143_25. Keep them in `work/mocap/cmu`.

All voices are synthetic. The water is cut from the author’s own recordings for Eye the Isles and from the opening’s splash. Two recordings come from Freesound, both CC0: [Better Boots Dirt Path](https://freesound.org/s/632363/) by goochiano for steps, and [People Chatting in the Square of Scorrano](https://freesound.org/s/861594/) by bassimat, taken apart until no word is left, for the people on the beach. The steps on the boards and the clunks of the crew’s case are cut from effects generated with OpenAI Sound for Eye the Isles (`steps_wood.wav`) and Unmake My Day (`case.wav`). Everything else is synthesised in `sound.py`. There is no music.
