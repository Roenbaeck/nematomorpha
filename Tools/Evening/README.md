# Who else was in the water?

Chapter One, scene 3 ([PLOT.md](../../PLOT.md#3--who-else-was-in-the-water)). Friday, 19:42, on the same beach as [the man in the shirt](../Shallows/README.md), 38 minutes after its last picture. This is the shooting script. Everything built for the scene agrees with the places, times, names and file formats below. Change them here first.

The sun has gone down behind the woods. Nothing on the beach has a hard shadow any more. The sky is still bright, the lake holds its light, and the hatch of the kiosk is the only warm lamp. The ambulance has left with the man. Its crew never stopped working on him, and nobody here knows more than that.

Nobody speaks about hair. Elin's hand is told by what she does with it, as in the scene before. There is no music but the player's own speaker, and that stops when the player turns it off.

## What has happened since 19:04

* 19:15. The ambulance drives off. A police officer has come, and two people from the rescue service, because Tomas asked the kiosk's owner about somebody under water. They search under and around the pier once more. They came in their own vans.
* The people who were bathing have carried their towels up from the sand to the grass. Anders and Johan have put on T-shirts. Nour is back from the gate and stands with Vera.
* Sara still has the blanket from the ambulance. Elin has one too.
* Johan has folded the siblings' chairs and stood them by the hatch. Nobody has touched their blanket. The speaker on it has been playing the whole time.
* Maj has left the hatch up. Abandoned cups stand all along the counter.

## Places

Metres, as in `Tools/Opening`. The yard of the kiosk has axes of its own (`place()` in `shore.py`): W(x, y) = (−9.2 + 0.2079x + 0.9781y, −4.5 − 0.9781x + 0.2079y). Its paving lies at z 0.62.

| Name | Where | What |
| --- | --- | --- |
| FOOT | (−0.30, 0.70) | Where the player stands at first, on the shore end of the pier |
| ASIDE | (1.60, −0.50) | Where the player stands when they have picked up the sweatshirt. From CAMP Sara hides Elin. |
| CAMP | (3.55, −0.55) | The siblings' blanket. The speaker lies at (3.10, −0.27), the sweatshirt at (3.97, −0.85). The player stands at (2.40, −1.70). |
| BENCH | (−3.70, −2.35) | Anders sits on it, facing the lake |
| SARA | (−3.55, −1.45) | She stands in front of the right end of the bench, facing the player at (−2.55, −0.95) |
| BIKES | (0.60, −7.90) | Nour and Vera stand here, a metre apart, turned to each other and to the pier |
| HATCH | yard (0, 1.0) | Maj stands at yard (0.55, 1.25) = (−7.86, −4.78), the officer at yard (−0.55, 1.65) = (−7.70, −3.62), turned to each other. The player stands at yard (0.10, 2.90) = (−6.34, −4.00). |
| SEAT | yard (−3.44, −0.40) = (−10.31, −1.22) | Elin sits here on the wall, facing the lake: heading π + 0.21. The top of the wall is at z 1.06. Her feet hang on the side of the beach. |
| BESIDE | yard (−3.44, −1.08) = (−10.97, −1.36) | The player sits here, 0.68 m to her left as she sees it. Eye at z 1.82. First the player stands before her at (−9.75, 0.35). |
| STAND A | (−9.55, 0.30) | On the sand in front of the wall, facing it: Maj, later Sara |
| STAND B | (−10.75, 0.70) | The same: the officer, later Johan, who is still there when the two walk home |
| SEARCH 1 | from (−1.75, 4.85) to (−1.75, 6.35) | One of the rescue service wades along the pier, 0.7 to 1.15 m deep, and feels under it with a pole. Farther out the lake would reach his chin |
| SEARCH 2 | (0.30, 5.0) to (0.30, 9.0) | The other walks slowly on the boards and shines a lamp into the lake |
| YARD | (−5.60, −3.60) | The player on the way home, with Maj at yard (−0.2, 1.35) = (−7.92, −4.02), the folded chairs on her right as the player sees it |
| WAITS | (−2.40, −6.20) | Where Elin waits on the road for the player |
| ROAD | from (−2.17, −11.47) to (4.53, −31.02), 0.78 m a second | The walk home along `ROAD` in `shore.py`, through the open gate at (2.55, −19.6). Elin walks on the player's left, 0.75 m to the side. The player starts 1.5 m behind her, catches up from 5 s on and is level with her from 9.6 to 20 s, so that they see each other's faces while they talk. Then the player falls back again. `following` in `Evening.swift` and `player_on_road` in `evening_family.py` hold this and must agree. |
| Police van | (6.40, −6.05), turned by −0.85 | On the grass east of the road, in front of the changing hut. Its nose points to the lake and the east, its left side to FOOT and HATCH. It is 4.9 m long and nowhere closer than 5.4 m to the middle of the road. During `leave` and `road` the officer stands at (5.62, −4.42), 0.8 m from its left side. |
| Rescue van | (3.75, −11.10), turned by −0.85 | Behind it and behind the bicycles, 5.5 m long. The left one of its back doors stands open and ends 1.6 m from the middle of the road, at (0.28, −12.42). |
| BEND | from (4.92, −34.0) to (−15.0, −44.5) | Here the road turns west into the wood and out of sight. Letterboxes and the sign Talluddsvägen stand on its right side at (3.0, −36.3). Nobody walks this far. |

## Light

`PierShot.hour = .dusk` is the light of this scene. `Lake.metal` and `Cast.metal` are compiled a second time for it, with `DUSK` defined, so the evening scenes keep their pictures. That takes a moment. Call `PierRenderer.prepare(.dusk)` away from the main thread before the first picture.

* The sky is the painting with new colours. Leaves hold almost no blue, which tells the trees from the sky. The west, where the sun went, is `WEST`, to the right of somebody who looks out over the lake.
* There is no sun map. A map looks down from the sky instead, 28 m across and always ahead of the player. It says what covers a place, so there is soft shade under people, benches and eaves. Four neighbouring pixels share what they find there (`even()`), so a few samples do without grain.
* Where things touch, `touch` works out the shade for every fourth pixel in a pass of its own, and `finishLens` takes the mean of the sixteen around each pixel that lie on the same surface. The two scenes before still do it pixel by pixel.
* Gravel has single stones as far as about five metres from the eye. Beyond that it is the old noise.
* The two lamps in the kiosk shine out through the hatch. `hatchlight()` works out what they reach past the edges of the opening and the counter, so walls stop them. A second map holds the shadows of whoever stands near the hatch. The lamps, the hatch and the yard are repeated there from `kiosk.py` and `shore.py`. Change them together.
* `PierShot.gloom` goes from 0 on the beach to 1 under the trees on the way home. It can change from picture to picture. It darkens what stands in the woods, from y −5 to −14 more and more (`wooded()`). The beach, the yard and the lake keep their light, and the open sky loses about a twentieth.
* `PierShot.torch` is the lamp on the pier: where it is held and the place it points at. It lights boards, people and the lake, and shows as a small bright lamp unless something hides it.

A staging sheet takes `"hour": "dusk"`, `"gloom": 0.5` and `"torch": [x, y, z, x, y, z]`.

## People

Those of the scene before look as they did, with these changes. `Tools/Cast/cast.py` builds everybody but Elin's own body.

| Id | Who | Looks |
| --- | --- | --- |
| `maj` | Runs the kiosk, about 66 | 1.62 m, round. Grey bob. Striped blue and white shirt with the sleeves rolled up, a long dark green apron, dark trousers, sensible shoes. |
| `police` | The officer, about 45, a man | 1.83 m. Short dark hair going grey. Dark navy uniform with a yellow high-visibility vest, POLIS on back and chest, dark boots. |
| `rescue` | Both from the rescue service | 1.80 m. Orange-red dry suit with black neck, cuffs and boots, yellow helmet. No face can be made out from land. |
| `elin` | Extra parts on her own body | `sweatshirt`: the pale grey hooded one from the kitchen. `throw`: the ambulance blanket round her shoulders, draped on `elin.sit`. `phone` in her right hand. |
| `johan` | Extra part `tee` | A washed-out dark blue T-shirt |
| `anders` | Extra part `tee` | A loose off-white T-shirt |

An extra part is drawn only while `Person.wears` names it. In `Cast.json` it says `"extra": true`. Sara's `openblanket` is one of them. Her `blanket` belongs to scene 2.

| Acts | `wears` |
| --- | --- |
| `elin.sit`, `elin.up`, `elin.beside`, `elin.wait` | `throw` |
| `elin.pull` | `throw` |
| `elin.warm`, `elin.names` | `sweatshirt`, `cuffs` (the ends of the sleeves over both fists) |
| `elin.type`, `elin.show` | `sweatshirt`, `phone` |
| `elin.ready` | `sweatshirt` |
| `elin.road` | `sweatshirt`, `pocket` (the front pocket with both hands in it) |
| `sara.watch`, `sara.hold` | `openblanket` (drawn back from her left arm), `unfastened` (the watch with its strap open) |
| `sara.thank`, `sara.names`, `sara.leave` | `openblanket`, `watch` |
| `johan.*`, `anders.*` | `tee` |
| `rescue.wade` | `pole` |
| `rescue.pier` | `lamp` |

Whenever Elin wears the sweatshirt, `Person.sheds` names `top`: what is left of her swimming clothes is covered, and an arm stretched forward would show it at the armpit. Maj's `apron` and the officer's `notebook` are parts of their own but not extra.

## The scene

Times count from the start of each stretch. A loop runs until the player acts or the stretch runs out.

| Stretch | Length | What happens |
| --- | --- | --- |
| `music` | loop, at most 40 s | Out of black, at FOOT, looking inland. A bright little tune from the blanket, behind the player to the left. The police van and the red van stand by the road. Behind the player somebody wades. Elin sits on the wall with a blanket round her, looking at her hand. The player follows the music to CAMP (5 s of walking). It grows louder on the way. |
| `camp` | loop | The player turns off the speaker. The beach is very quiet. The player takes the sweatshirt. Its sleeves are inside out. The picture goes dark for a moment while they bend down, and the heap is gone when it is back. |
| `beach` | loop, at most 40 s without a touch | A few steps to ASIDE, from where Elin can be seen past Sara. The player chooses the way: to Sara, to the hatch, or straight to Elin. From Sara and from the hatch the rest can still be reached. |
| at SARA | about 20 s | She cannot fasten her watch. The player taps it and it clicks shut. She asks whether the player is the sister's … and could sit with her. A player who goes straight to Elin is stopped by her on the way, and hears the same. |
| at HATCH | about 45 s | Maj is telling the officer what the man asked her. The officer turns to the player: the account. |
| `wall` | loop | In front of Elin, then beside her. She looks up. The player says what became of the man, sits down and holds up the sweatshirt. She says that the sleeves are inside out. The player turns them, one at a time, by drawing each cuff out of its armhole. Then she reaches out and takes it. Black. It goes on in the dark. |
| `told` | about 50 s | A little later. She wears it. If the player has not been at the hatch, Maj and the officer stand before the wall now. Maj repeats the question. Then the account. |
| `numbers` | about 35 s | Sara and Johan come to the wall. The three who went in tell each other their names. Elin makes a group for them and holds out her phone. Sara types her number. Black. |
| `leave` | about 15 s | At YARD, on the way to the road. Maj calls that she will keep the chairs. Elin waits on the road. |
| `road` | 27 s | The walk home, nearly dark under the trees. Elin asks how long she was under after the jump. The player answers. |
| `end` | | Black. Friday, 22:15. The cottage kitchen. |

### The account

If the player has been at the hatch, Elin has not heard what the man asked. Then the player tells her on the wall.

The officer asks what the player saw. The player can say what the player saw with their own eyes, or what Elin called out. After the first answer the officer asks about the other, so both are said, and it is clear which is which. Then the player offers the film. It ends before the man went into the lake. The officer wants the original, uncut. Nothing here is right or wrong and nothing is scored.

### Acts

One act is one person's movement, in world coordinates, 30 frames a second. Loops close on themselves. An act that follows another starts in its last pose, or close enough for a blend of 0.5 s. All start from motion capture, as before.

| Act | Length | Notes |
| --- | --- | --- |
| `elin.sit` | loop 12 s | At SEAT, the blanket round her, a little hunched. Her right hand lies open in her lap. The left thumb rubs across its palm, stops, and she looks. She never looks up. |
| `elin.up` | 12 s | From `elin.sit`: looks up at the player standing at (−9.75, 0.35), eyes at z 1.68. She asks at 2.2 s. The answer lasts from 4.2 to 7.7 s, and with its last words her eyes sink to the sand. `elin.beside` may follow at any time from 7 s on. |
| `elin.beside` | loop 10 s | As `elin.sit`, but she looks out over the lake, at the pier, and now and then at the player at BESIDE. |
| `elin.wait` | loop 8 s | Turned towards the player at BESIDE, hands in her lap, watching the player's hands at (−10.75, −0.95, 1.45). |
| `elin.pull` | 2 s | From `elin.wait`: reaches out with both hands and has hold of the sweatshirt at 0.85 s. The player holds it up by its shoulders at (−10.60, −0.70, 1.45). Her left hand takes the edge next to her, and the right one goes in behind it. Black comes at 1.45 s, and it goes on unseen. |
| `elin.warm` | loop 24 s | At SEAT in the sweatshirt, hands drawn up in its sleeves, listening to those who stand before her: Maj until 4.9 and from 6.8 s, the officer from 14.4 to 22.9 s. At 10.2 s, when Maj has told what the man asked, she looks down at the sand for two seconds. |
| `elin.names` | 16 s | As `elin.warm`, on the clock of the stretch `numbers`. She looks at whoever speaks: Johan at 1.9, Sara at 5.5, Johan at 8.7 s. At 6.8 she says her own name to both, and nods at 12.5. `elin.type` takes over at 13.4 s, and she is looking down by then. |
| `elin.type` | loop 8 s | The phone in her right hand, the left thumb and finger typing, looking down at it. |
| `elin.show` | 4 s | From `elin.type`: holds the phone out towards STAND A so that Sara can type, and takes it back. It begins at 18.5 s in `numbers`. `sara.names` reads the place of the phone from it, so make both again when it changes. |
| `elin.ready` | loop 8 s | Standing at WAITS, arms crossed, looking back at the player at YARD. |
| `elin.road` | 27 s | Walks home along ROAD, hands in the front pocket. From 9.5 s she looks at the ground, at 12 s at the player, once more at the ground at 17 s, and at 19 s ahead again. |
| `sara.watch` | loop 8 s | At SARA in her blanket, shivering. She tries to close the strap of a watch on her left wrist with her right hand. |
| `sara.hold` | loop 6 s | From `sara.watch`: she holds the left wrist out to the player, 1.05 m above the sand, and keeps it there as still as she can. |
| `sara.thank` | loop 8 s | The bare forearm held against her, the other hand round its wrist and the watch. She speaks to the player and looks once towards SEAT. |
| `sara.names` | 26 s | At STAND A, 5 cm nearer to the wall, her arms as in `sara.thank`, on the same clock as `elin.names`. She looks at Johan, at Elin, at Johan and then down at the phone. At 19.2 s she leans over to it and types with her left hand, at 18.5 + 1.55, 1.85, 2.05, 2.35 and 2.6 s. |
| `sara.leave` | loop 10 s | At STAND A when the siblings have gone. She looks at Johan until 3 s, at the lake, at the empty wall at 5.9, along the road at 7.2 and at Johan again at 9.9 s. |
| `johan.names` | 26 s | At STAND B, on the clock of `numbers`. He speaks to Elin at 1.9 and at 8.7 s, looks at Sara at 6 s, at Elin again at 7.3 s and at Sara at 12 s, on “Both of you”. In the pause, from 4.8 to 8.4 s, a hand goes to his neck. From 16.6 s he watches the phone, at 20 s in Elin’s outstretched hand. |
| `johan.leave` | loop 10 s | At STAND B, turned to Sara. He looks at her, at 4 s at the pier and at 6.5 s at the road, at WAITS. |
| `johan.bench` | loop 10 s | Sits on the bench at (−4.35, −2.30), elbows on his knees, looking at the sand. |
| `anders.bench` | loop 12 s | Sits on the bench at (−3.15, −2.30), leaning back, looking at the pier. |
| `maj.tell` | loop 10 s | At HATCH, talking to the officer. One hand explains, then holds the edge of her apron. |
| `maj.turn` | loop 8 s | From `maj.tell`: she has turned to the player at yard (0.10, 2.90). |
| `maj.wall` | loop 10 s | At STAND A, wringing a tea towel that is not there: hands together before her apron. |
| `maj.call` | loop 12 s | At yard (−0.2, 1.35), raises a hand (up from 1.2 to 2.5 s) and calls to the player at YARD. Then she looks down at the chairs (3.7 s), at the player (5 s), nods (7.2 s) and looks at Elin on the road (9 s). |
| `police.listen` | loop 10 s | At HATCH, a notebook in the left hand, writing now and then. |
| `police.turn` | loop 8 s | From `police.listen`: turned to the player, looking up from the notebook. |
| `police.wall` | loop 10 s | At STAND B, the notebook, looking from Elin to the player at BESIDE. |
| `police.van` | loop 10 s | Beside his van at (5.62, −4.42), his back to it. He writes and looks out over the lake from 4 to 6.3 s. |
| `rescue.wade` | loop 24 s | SEARCH 1, out and back, a long pole in both hands reaching in under the boards. |
| `rescue.pier` | loop 24 s | SEARCH 2, out and back, a lamp in the right hand pointing at the lake on the west side. |
| `nour.stand` | loop 10 s | At BIKES (0.95, −7.75), arms round themself. |
| `vera.stand` | loop 10 s | At BIKES (0.10, −7.95), a hand on Nour's shoulder for a while. |

### What the others hold, and when it meets something

`evening_others.py` makes the acts of Johan, Anders, Maj, the officer, the rescue service, Nour and Vera. All of them are loops but `johan.names`. `maj.tell` and `maj.turn` stand on the same footprints, and so do `police.listen` and `police.turn`, so that either may blend into the other at any time. `nour.stand` and `vera.stand` belong together and must run on the same clock, since Vera’s hand comes to rest on Nour’s shoulder from 3.7 to 7.6 s. `rescue.wade` and `rescue.pier` may run on any clock; with `Search` it is `rescue.wade` that counts.

The recordings behind them: 18_08 and 137_28 for everybody who stands, 80_44 for Maj’s right hand when she talks, 143_25 for her call, 40_10 for Johan’s hand to his neck, 22_03 and 143_18 on the bench, 79_68 for Nour’s arms, 91_14 for both walks of the search and 69_18 for every turn. `paced` takes a hand through a recording at an even pace, for people who are in less of a hurry than whoever was recorded.

What somebody holds follows one hand joint. With `ahead`, `palm` and `across` of the rig in rigs.json, `thumb` = `across_r` for the right hand, and `k` = `Actor.hand`:

| Thing | Joint | Place and direction in the pose of the rig |
| --- | --- | --- |
| Notebook | `hand_l` | Middle at `ahead`·0.095k + `palm`·0.030k. Up the page is `ahead`, out of the page `palm`. |
| Pen | `hand_r` | The point at (`ahead`·0.118 + `palm`·0.088 + `across`·0.030)·k, the other end over the knuckles. `writes` leads the hand until the point is where it should be on the page: 3.5 mm above the middle of the pad when he writes, 2 cm over its edge when he does not. |
| Pole | `hand_r` | Through the fist at `ahead`·0.078k + `palm`·0.034k. It points along cos 0.7·`thumb` + sin 0.7·`ahead`, 1.40 m ahead of the fist and 1.10 m behind it. |
| Lamp | `hand_r` | The handle through the same place. It shines along cos 0.5·`thumb` + sin 0.5·`ahead`. The lamp itself hangs under the handle along `hang()`, halfway between the palm and the fingers. |

[Lamp.json](../../Sources/Kitchen/Stage/Evening/Lamp.json) has the place and the direction of the lamp five times a second, and where the light meets the lake. In the game it is `hand_r`’s matrix times `lamp` and `beam` in that file. [feet_others.json](feet_others.json) has the time and place of every foot in both searches, and when the pole meets the piles and the beam. Both are written by `blender -b --factory-startup -P Tools/Evening/evening_others.py -- feet`.

## Lines

Recorded in English. A name appears in the captions once the player has heard it.

| Id | Who | Text |
| --- | --- | --- |
| `ours` | you | That’s our speaker. |
| `sorry` | sara | Sorry. Could you … I can’t get it to close. |
| `closed` | sara | Thank you. My hands won’t stop. |
| `sister` | sara | You’re with her, aren’t you? Could you go and sit with her? |
| `gotit` | sara | She keeps asking me if I’ve still got it. I don’t know what she means. |
| `words` | police | Take your time. What were his words? |
| `asked` | maj | He asked me, “How long has she been under?” |
| `whom` | you | Who? |
| `hoping` | maj | I was hoping one of you could tell me. |
| `lookout` | police | That’s why they’re searching the water again. Just to be sure. |
| `account` | police | You made the call. Tell me what you saw. |
| `saw` | you | He bent down and went in under the pier. He never came up. |
| `heard` | you | My sister called out. She asked him if he was okay. |
| `andown` | police | And what did you see? |
| `andheard` | police | Did anybody say anything? |
| `heardshort` | you | My sister called to him. He didn’t answer. |
| `film` | you | I was filming her jump, just before. It ends before he went in. |
| `original` | police | Keep the original. Don’t cut anything. We’ll want to see all of it. |
| `hey` | you | Hey. |
| `ishe` | elin | Is he alive? |
| `dontknow` | you | I don’t know. They were still working on him when they left. |
| `askedher` | you | He’d asked at the kiosk how long she’d been under. Nobody knows who he meant. |
| `jumper` | you | I’ve got your sweatshirt. |
| `sleeves` | elin | The sleeves are inside out. |
| `thanks` | elin | Thanks. |
| `comeover` | maj | You two were on the pier, weren’t you? |
| `yes` | you | Yes. That was us. |
| `johan` | johan | I’m Johan. I don’t think I said. |
| `sara` | sara | Sara. |
| `elinname` | elin | Elin. |
| `tomorrow` | johan | I’d like to know you’re all right. Tomorrow, I mean. Both of you. |
| `group` | elin | I’ll make a group. Put your numbers in. |
| `chairs` | maj | I’ll take your chairs in for the night! |
| `thankyou` | you | Thank you, Maj! We’ll come by in the morning! |
| `under` | elin | How long was I under? |
| `when` | you | When? |
| `jumped` | elin | When I jumped. Before I came up. |
| `second` | you | A second or two. Why? |
| `onfilm` | you | I don’t know. It’s on the film. |
| `homefirst` | elin | Can we look at the film at home? |

## Voices

All voices are synthetic and made offline, with the two speech models of [scene 2](../Shallows/README.md) and [ART.md](../../ART.md#english-recordings). `voices.py` holds what is new: two people, the mood forty minutes later, and the words. The rest it takes from `Tools/Shallows/voices.py`.

Nobody has listened to these recordings yet. They were chosen from transcripts and measurements alone, so an ear has to go through all of them before they are called finished.

* **New people.** Maj was picked from 38 tries and the officer from 26 (`audition` makes more). What counted was that no word is missing, that the voice is clearly somebody else than the people already cast, and that it is low, calm and a little rough. Maj was also placed between recordings of thirty-year-olds and seventy-year-olds. Her voice lies at 170 Hz and is rougher than Sara’s at 192 Hz. The officer’s lies at 113 Hz, between the player’s at 81 Hz and the ambulance man’s at 130 Hz.
* **Mood.** A cloned voice carries on in the mood of the sound before it. The design model first says something else in the mood of the line, such as an apology in a blanket or a thought on a dark road. The base model goes on from there with the speaker print of the real reference. These sounds are the `STYLES`. Some lines go on straight from the reference.
* **Takes.** Seven to 24 for every line. `check` writes down what a speech recogniser hears, how close the speaker is to the reference, pitch, pace, pauses, clicks, the noise between the words, and whether the voice has died away at the end. `CHOSEN` names the takes used. About every fifth take drifts towards the voice of its style, which the comparison with the reference shows.
* **Names.** `Yohan`, `Sahra` and `Eelin` are what the model reads, so that the names sound Swedish.
* **Finish.** The same open air as in scene 2, with the distances of the places above (`FAR`). Speech lies at −12.8 LUFS. What Elin says to herself and other small lines lie at −14.5, and the two calls across the yard at −11.6. They are raised voices, not shouts. `spread` turns the phases of the sound so that a low, creaky voice needs less limiting.

`Lines.json` has the format of `Stage/Shallows/Lines.json`.

```sh
PY=../GitHub/unmakemyday/.build/voice-audition/venv/bin/python
"$PY" -B Tools/Evening/voices.py takes
"$PY" -B Tools/Evening/voices.py check
"$PY" -B Tools/Evening/voices.py pack
```

## Sounds

`Stage/Evening/*.m4a`, Apple Lossless, 24 kHz like the sounds of the two scenes before. `sound.py` makes them all. The third column is the loudness in LUFS, with the highest peak in dBFS.

| Name | Contents | Level |
| --- | --- | --- |
| `Dusk` | Loop, stereo, 48 s. The lake lapping, hardly any wind, a few late birds, a cricket. Low voices far off without words. | −36, −15 |
| `Music` | Loop, mono, 33.104 s. A bright, light pop instrumental through a small speaker, written and synthesised for the scene. | −25, −17 |
| `Click` | Mono, 1.25 s. The button of the speaker and its two falling notes. The music stops on it, at 0.05 s. | −26, −20 |
| `Cloth` | 1.35 s. The sweatshirt is picked up. It leaves the blanket at 0.3 s. At 0.4 of its volume it is also the rustle when a hand takes hold of a sleeve. | −31, −13 |
| `Watch` | 0.62 s. The clasp of a watch. It closes at 0.215 s. | −33, −12 |
| `Sit` | 2.1 s. Two small steps in the sand, a hand on the granite (0.76 s), and the player sits down (1.08 s) | −31, −16 |
| `Sleeve` | 0.9 s. A sleeve is drawn out through itself. It slips free at 0.66 s, and the game starts it so that this meets the picture. | −28, −15 |
| `Pull` | 2.5 s. The sweatshirt goes on. Starts 0.8 s into `elin.pull`, when her hands have it. | −28, −12 |
| `Radio` | 2 s. A short burst from the officer's radio. No word can be made out. | −29, −17 |
| `Search` | Loop, mono, 24 s, in time with `rescue.wade` and `rescue.pier`: slow wading, a pole against wood, steps on the boards | −33, −13 |
| `Path` | 5 s. Steps on gravel for the player, 1.9 a second like the sway of the picture. The first lands at 0.3 s. Longer walks begin it again after nine steps, 4.74 s. | −31, −12 |
| `Sand` | 5 s. The same nine steps on sand. | −33, −12 |
| `Road` | 27 s. Two people walking on gravel in time with `elin.road`, the lake behind them, woods around them. It has a lake of its own, so `Dusk` fades out under it. | −31, −12 |

For comparison: the lake of the opening is at −33 LUFS, the player's steps on the pier at −33 and −27, the search in scene 2 at −26, and spoken lines at about −13.

The game sets how loud a sound is by its distance. `Music` is recorded as it sounds at CAMP, 2.4 m from the ear, and `Search` as it sounds at FOOT, 6 m away. With d in metres from the ear, a volume of min(1, (2.4 / d)^1.5) for the music and min(1, 6 / d) for the search suits them. Both are mono, so that they can be placed to the left or the right.

### The tune

116 beats a minute, sixteen bars in D, whistled over a ukulele, a bass and drums. The hook comes three times, the last time with a second whistle under it, and bells have the middle part. Every other sixteenth comes a little late. The notes stand in `sound.py` as `HOOK`, `UNDER` and `BELLS`, the chords as `CHORDS`. It ends on a stop and a fill, which lead back to the first bar. It is there because the siblings left it on. It should be cheerful, and nothing in it is meant to sound like a warning.

`cone` is the little speaker: next to nothing below 200 Hz, a boxy middle, a dull top. `outdoors` puts it on a blanket in the grass.

### The rest

* The lake is `near_shore_water.wav`, as in the opening, in long pieces that never meet in the same way twice. It has less on top and a slower swell. The small waves come from `lap` in scene 2.
* The birds are a robin in the wood and a blackbird that scolds as it goes to roost. They and the cricket are drawn as tones. The voices are the recording from scene 2, cut up and put out of order.
* A step on gravel is a recorded step on a dirt path with single stones that grate under heel and toe. Under the trees the stones grow fewer, the top is gone and the answer from the trunks is short and close. The player's steps fall between Elin's, never on them. At 22.7 s, after the talk, a small bird leaves a branch on the right.
* The officer’s radio is the voice of 112 and one of the ambulance crew, cut into pieces of less than a tenth of a second and put out of order.
* Cloth is noise that catches and lets go some ten times a second, brighter the quicker it moves.
* The steps of `Road` are read from `feet.json`, those of `Search` and the pole’s meetings with the wood from `feet_others.json`. The acts write both. Run `sound.py Road Search` again when those acts change.

`sound.py check` measures the finished files and looks for a click, a jump in level or in colour where a loop meets itself. `sound.py look` draws them. What a speech recogniser guesses at in `Radio` and `Dusk` changes with the language it is told to expect, and nothing it guessed in `Radio` had been said. It gets every word of a line from scene 2 over `Music`, even with the music 12 dB louder than it is. Nobody has listened to these sounds yet.

The scripts look for the recordings in `../GitHub`, or where `GAMES` says. They are those of scene 2, listed under [Sources](../Shallows/README.md#sources), and the author’s `wind_in_trees.wav`. No others are used.

## Things

Groups of triangles in `Pier.json` with a name in `prop`. Those marked extra are drawn only while `PierShot.props` names them. The others are drawn unless `PierShot.gone` names them.

| Name | Extra | What |
| --- | --- | --- |
| `sweatshirt` | | Elin's, dropped on the siblings' blanket. The hood lies away from the player at CAMP. One sleeve lies out with its cuff drawn inside, of the other only the armhole is left. `Tools/Opening/heap.py` lets it fall. |
| `camp` | | The siblings’ blanket, speaker, bag and sandals. They are gone when the two say good night. |
| `chairs` | | Their two chairs, unfolded |
| `towels` | | The towels, bag and sandals on the sand, with the forgotten cups |
| `bar` | | The closed bar across the road |
| `police` | yes | A white police van with blue and yellow squares and POLIS, on the grass by the road, lamps off |
| `rescuevan` | yes | A red van, RÄDDNINGSTJÄNST, behind it |
| `up` | yes | The towels, bag and sandals, moved up to the grass and the benches |
| `cups` | yes | Fourteen paper cups along the counter of the kiosk, some fallen over |
| `folded` | yes | The two chairs, folded, against the front of the kiosk |
| `barup` | yes | The bar across the road, raised |
| `traces` | yes | Trodden sand where he lay, knees and shoes, the wheels of the stretcher, an empty wrapper |
| `roadside` | yes | The road home beyond the gate: trees closer to it, grass along it, letterboxes and the bend |

`things.py` builds all that is extra, with `vans.py` for the two vans and `roadside.py` for the road home. `pier.py` in `Tools/Opening` calls it last, so nothing here changes the scenes before. The places of the vans are `POLICE` and `RESCUE` at the top of `things.py`, the road is `WAY` in `roadside.py`.

What stands on the ground brings a piece of the ground along, laid one or two centimetres above the one that is always there. It carries the shade, the tyre marks and the footprints. The marks of the tyres belong to the vans, and the smooth sand where the chairs stood belongs to `folded`. `traces` also covers the shade the towels leave on the sand, so name it wherever `towels` is gone. Name `roadside` in every picture of the scene that looks towards the road, or trees appear between two stretches. Without it the road runs straight on over the crest, as in the scenes before.

The knees, toes and the oblong where he lay follow `Acts.bin` of the scene before. They are written down in `prints()` and do not move with it.

The sweatshirt whose sleeves the player turns is not among them. The player holds it up by the shoulders, close to the eye. `Sleeves.swift` makes it anew for every picture from how far each sleeve has been drawn out. All of it is in the picture, with the hood just under the upper edge and only the hem behind the captions. It is the same garment as the heap and the one Elin wears, so all three should be equally light at dusk: about 100 to 120 of 255 on the chest or the back. Change one and look at the others.
