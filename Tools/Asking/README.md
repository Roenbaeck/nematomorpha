# Something to ask them

Chapter Two, scene 4 ([PLOT.md](../../PLOT.md#4--something-to-ask-them)). Monday, 10:45, half an hour after [the last thing in the kiosk](../Closing/README.md), at the same kiosk. This is the shooting script. Everything built for the scene agrees with the places, times, names and file formats below. Change them here first.

Elin cannot get hold of either of the other two swimmers. She would like something ordinary to ring back about. What she finds depends on how the siblings spent the morning after Tomas died, so there are three ways through the middle. Each gives her one small, concrete question. Then she makes two calls, and both go to voicemail.

Nobody says that they are afraid. Nobody here knows who the people in the paper are, and nobody guesses. The scene may be funny about ladders and handrails. There is no music.

## The three ways

| `lead` | When | Where | What she wants to ask |
| --- | --- | --- | --- |
| `message` | Elin stayed home and made the calls (`MorningProgress.plan == .calls`) | On the wall | Sara: Which side of me were you on? |
| `rope` | They found the rope together (`plan == .walk`, `rope`) | At the hatch, with Maj's phone | Johan: Did you catch your hands on it too? |
| `tin` | They went together and never went out on the pier (`plan == .walk`, not `rope`) | At the hatch, with Maj's tobacco tin | Johan: Where exactly did you see it? Or: What made you ask about fishing line? |

Whoever starts here directly and has no Saturday behind them chooses: **Elin rang them**, **We found the rope together**, **We went straight to Maj**.

## Places

As in the last scene: world metres with +x east, +y out into the lake, z up, the lake at 0. *yard (x, y)* are the kiosk's own axes, W(x, y) = (−9.2 + 0.2079x + 0.9781y, −4.5 − 0.9781x + 0.2079y), their zero at z 0.62. Yard +x is south, yard +y is out through the hatch. The player's eye is 1.525 above whatever they stand on.

| Name | Where | What |
| --- | --- | --- |
| CORNER | yard (−2.40, 1.60) | Where the player stands at first, at the front corner of the kiosk. Elin sits on the wall ahead, her back half turned to them, the lake behind her |
| SEAT | yard (−3.44, −0.40), top of the wall at z 1.06 | Elin. She faces the lake, heading π + 0.21, her feet on the side of the beach. As on Friday and Saturday |
| BESIDE | yard (−3.44, −1.08), eye at world z 1.82 | The player, on the wall to her left. The pier is behind her, the window of the kiosk behind the player |
| BETWEEN | yard (−3.40, −0.70), z 1.058 | Where the phone lies on the stone, screen up, its top towards the lake, turned a little to the player. `places.py` has the exact height and the slope of the stone |
| PALM | world, about (−10.86, −0.98, 1.42) | Where the player holds out their own open hand, between the two of them |
| COUNTER | yard (0.10, 0.74) | The player outside the hatch, facing Maj |
| HER | yard (−0.72, 0.86) | Elin beside them, to the right |
| MAJ | yard (0.10, −0.60), the floor at yard z 0.20 | Maj inside, facing out |
| SPREAD | on the counter, yard x −0.14 to 0.38, y 0.06 to 0.32, the lid at (0.10, 0.205) | The bare part of it, where she tips out the tin. Inside y 0 the counter is 6 mm lower, so nothing lies across that edge |

Ways: CORNER to BESIDE by yard (−2.80, 0.40), (−2.86, −1.00), then up on the wall and round to the lake. BESIDE to COUNTER by (−2.86, −0.90), (−2.60, 0.90), (−1.60, 1.60). Back the same way.

### What has changed in half an hour

Nils and Anders have left with the freezer. The trailer, the freezer, the strap, the trolley and Nils's green car are gone. In the grass by the back door are two wheel tracks and flattened ground, and tracks up to the road. The siblings' silver car and the council's van stand where they stood. The back door is shut, the shelf hangs down, the four baskets are in one stack in the corner and the floor behind the freezer has been swept. What Maj was given is where she put it: the cone on the windowsill, if she got it, where it can be seen from the wall. Maj goes on packing at her box (`maj.pack` from the last scene) whenever nobody talks to her.

## Things that move

Blocks with a `prop`, each in a frame of its own, z up. Placed by the game in `PierShot.moves`. Those marked *extra* are only drawn while the game asks for them.

| Prop | Frame | Used |
| --- | --- | --- |
| `greencar` | World axes. Nils's car, taken out of the ground part of `Closing/Objects` and given a name, nothing else changed | Gone in this scene |
| `tracks` *extra* | World axes. Pressed grass and two wheel tracks, just above the ground | Always here |
| `phone` *extra* | Origin in the middle of its back, x across, y to its top, z out of the screen. Elin's phone as in her hand: 0.0715 by 0.147 by 0.008, dark case, glass in front. The screen is a quad of its own, 0.0655 by 0.1164, of kind SCREEN (18) with u from left to right and v from top to bottom | On the wall, at BETWEEN |
| `tin` *extra* | Origin in the middle of the bottom. A flat round-cornered tobacco tin of the old kind, 0.118 by 0.086 by 0.026, open, its enamel worn at the edges. An invented brand | |
| `lid` *extra* | Origin in the middle of its outside, the hollow side to +z, so that it lies on its back like a small tray, 0.120 by 0.088 by 0.009. Bright, scratched tinplate inside. A length of nylon line runs right across it the short way, in a slack bend with a small knot, and both ends hang over the edge: a tube 0.45 mm thick of kind LINE (19) | It is turned about its long side, up to 60° |
| `float1` *extra* | A float of red and white plastic, 45 mm, on its side. Origin where it touches the counter | On the lid at first |
| `float2` *extra* | A longer one of cork with a painted tip, 70 mm | |
| `float3` *extra* | A small orange ball with a stick through it, 28 mm | |
| `cord` *extra* | A tangle of green nylon cord, 0.11 across, 0.035 high | Over the floats and the lid |
| `spoon` *extra* | A small brass lure with a rusty treble hook, 50 mm | Beside |
| `swivels` *extra* | A pinch of swivels, sinkers and two hooks in a row on a bit of cork | Beside |

`places.py` in this folder writes `Asking/Places.json` with where each of them lies when it has been tipped out (`spread`), where the lid lies, how high the counter is, and the round outline of each thing (`radius`) by which the game keeps them apart.

### Maj's pictures

Three photographs she took with her phone one evening in June, 3:2, upright light from the north-west, slightly crooked, taken in a hurry by somebody who is documenting a job. No people. They are pictures of this very pier.

| File | What | On the phone |
| --- | --- | --- |
| `Ladder.jpg` | The bathing ladder. It leans: one side has come loose from its bolt | 14 June, 19:38 |
| `Board.jpg` | A board of the pier, split along the grain, a shoe tip at the lower edge | 14 June, 19:40 |
| `Knot.jpg` | From down on the lower landing, under the edge: the white board, the knot of the rope beside it, whole and pale, the rope going down into a surface that only shows the sky | 14 June, 19:41 |

`Knot.jpg` is 2400 wide, so that it can be enlarged. `Places.json` has the middle of the knot in it, in parts of its width and height, and how large it is (`knot: [x, y, r]`). Where the rope enters the water nothing below can be seen.

## People

| Who | Wears | Seen from |
| --- | --- | --- |
| Elin | As in the last scene: `mondayhood`, `jeans`, `trainers`, dry hair, `phone` when she has it | 0.7 m |
| Maj | `Closing/Maj` | 1.2 m |
| The player | Only what they see of themselves on the wall, but that from every side they can look: `you` in `Asking/Cast` and `Asking/You`, with `hand` (the skin of both hands, up to inside the cuffs), `sleeve` (a dark grey-blue knitted jumper with ribbed cuffs, whole from cuff to cuff and down to its hem, closed at the neck), `lap` (dark jeans, from inside the jumper to the shins). A hand of an ordinary adult of thirty, neither clearly a man's nor a woman's | 0.45 m |

## Stretches

| Stretch | Length | What happens |
| --- | --- | --- |
| `arrive` | waits | Out of black at CORNER. A car with a trailer drives off up the road behind the player. Elin on the wall. **Sit with her** |
| `wall` | 20 s | On the wall. Whom she has tried. What she would like. Then one of the three ways begins |
| `message` | waits | *message.* The phone between them. Sara's voice message, which Elin stops. The rest of it, and what the player would like her to hear again |
| `counter` | waits | *rope, tin.* **Ask Maj.** They go over to the hatch. The question, and what she gets out |
| `photos` | waits | *rope.* Maj's phone in the player's hand. Three pictures, the knot, the date |
| `tin` | waits | *tin.* What she has cut off the ladder. The floats and the cord apart, the lid into the light |
| `calls` | waits | On the wall. Whom she tries first, what she says, and then the other |
| `end` card | | Next: Anyone up? *Monday, 11:10 · The low wall* |

Whoever does nothing is helped after 20 to 30 seconds, counted from the last word anybody said. Whoever still looks around is not hurried. The scene saves at each stretch, and which words were left for whom. It lasts three to six minutes.

### `message`

1. Elin lays the phone on the stone between them. **Play Sara's message** (tap the phone). It is the recording from Saturday, the same take: `sara`.
2. After “off it” Elin reaches out and stops it. `wherelook`. The player answers **Your hand** or **Tomas**. She turns her palm up on the wall.
3. **Play the rest** or **Transcript**. After `blind` has been heard, the transcript has four sentences that can be tapped, each of which plays again.
   * The hand, or trying to get something off it: `showme`. The player's own hand comes up, open. Swipe outwards across it, or tap: the hand flicks something off itself, once. `likethat`, `yeah`. She does it after them, and looks at her palm.
   * What it was: `neither1`.
   * Her face: `atme`.
4. If the player found the rope alone on Saturday, the lower landing can be pointed out from here: `landing`, `howfar`, `rightby`, `norope`.
5. After at least one of the sentences: **Ring them**, or she says it herself. `side`.

### `rope`

`thatrope`, `majmight`. At the hatch: `ropewhen`, `spring`, `pictures`, `havealook`. The phone fills the picture. Swipe between three photographs. The first look at the ladder and at the board gives `ladderpic` and `boardpic`. A tap on the knot brings it closer. Then **Date** can be opened: *Sunday 14 June, 19:41*. `june`, `comingapart`, `seeend`, `cantsee`, `neither2`. The phone goes back. `askjohan`. Maj: `hello`.

### `tin`

`onfriday`. She holds out her phone and the player reads: *Did either of you see fishing line under there?* and under it her own answer, *I didn't. I'll ask.* `clearstuff`. At the hatch: `lineask`, `allsummer`. Maj bends down, comes up with the tin, takes off the lid, lays it on the counter and tips the tin out over it. `mindhooks`. The player slides the things off the lid, then draws the lid up on its long side until the line catches the light. `there`. A little further and it is gone: `gone`. `whencut`, `couldntsay`, `otherside`, `wherexactly`. The player may say **He only asked.**: `onlyasked`, `whyask`. Or **Let's go back.** Maj: `hello`.

### `calls`

1. `whofirst`. **Sara** or **Johan**.
2. She taps, turns the sound up and holds the phone out flat between them. Two rings of a Swedish ringing tone, with 5 s of nothing between them. The greeting. The tone.
3. If it is the one with the question: during the greeting the player chooses **Leave the question** or **Just ask them to ring**. She waits with her eyes on the player for up to 9 s and otherwise only asks them to ring. The recording has begun by then, and she knows it.
4. **Try Sara** or **Try Johan**. The same again. The other one only gets the plain words.
5. Three seconds of lake. `theyllring`. She does not answer. She lays the phone between them. `friday`.

## Acts

World coordinates, 30 a second, as in [Tools/Cast/acting.py](../Cast/acting.py). A loop ends where it begins. Those that follow one another blend over 0.5 s. Elin sits at SEAT in all of them until she is said to stand.

| Act | Length | What |
| --- | --- | --- |
| `elin.alone` | loop, 14 s | Alone. The phone in both hands in her lap. Looks at it, at the lake |
| `elin.beside` | loop, 14 s | The same with the player at BESIDE. Looks at them, at the lake, at the phone |
| `elin.lay` | 4 s, then holds | Lays the phone at BETWEEN with her left hand. It leaves her hand at 1.6 s. Turns to the player |
| `elin.hears` | loop, 12 s | Hands in her lap. Looks at the phone on the stone, at the water, listens |
| `elin.stops` | 2.5 s, then holds | Reaches over and touches the screen with a finger of her left hand at 0.7 s. The hand stays beside the phone. Looks up at the player |
| `elin.wonders` | loop, 12 s | There. At the player, waiting for an answer |
| `elin.palm` | 3.5 s | Turns towards the player and lays her right hand, palm up, on her left knee. The left one stays on the stone. Looks at it |
| `elin.open` | loop, 14 s | There. At her palm, at the player, at the phone |
| `elin.watch` | loop, 10 s | There. At the player's hand at PALM, once at their face |
| `elin.try` | 4.5 s | From there: lifts the right hand and flicks it outwards once, as they did, from the wrist, as if to get rid of something. Looks at it. Lays it in her lap |
| `elin.takes` | 2.5 s, then holds | Takes the phone from the stone back into her lap with her left hand, which has it from 0.8 s |
| `elin.shows` | loop, 12 s | Holds the phone out to the player with her right hand, where it is already, for them to read, at about (−10.72, −0.98, 1.50), its screen to them |
| `elin.come` | 5 s, then holds | On foot, from yard (−2.70, 1.10) round by (−1.70, 1.62) to HER. Comes to a stop facing the hatch |
| `elin.counter` | loop, 14 s | At HER. At Maj, at the counter, at the player at COUNTER |
| `elin.peer` | loop, 12 s | There. Leans in to see what the player has before them at yard (0.10, 0.25), z 1.25 |
| `elin.leave` | 5 s, then holds | From HER back round by the same way, to yard (−2.70, 1.10) and on out of sight |
| `elin.dial` | 3.5 s, then holds | On the wall. Finds the name on the phone in her right hand with her left thumb or finger, touches it at 1.7 s, and holds it out flat between the two of them |
| `elin.waits` | loop, 12 s | There. At the phone, at the lake, at the player |
| `elin.speaks` | loop, 14 s | There. The phone a little nearer to her mouth. Speaks to it. Her eyes at the lake and at it |
| `elin.hangsup` | 2.5 s | Touches it at 0.6 s and lets it down into her lap |
| `elin.after` | loop, 16 s | Looks out over the water. Once at the phone. Not at the player |
| `elin.over` | 4 s, then holds | As `elin.lay`, but from there, slower. Then she looks at the player: `friday` |
| `elin.asks` | loop, 12 s | There. At the player, at the phone on the stone |
| `maj.greets` | 3 s | From `maj.pack` (the last scene) to MAJ, facing the player |
| `maj.leans` | loop, 14 s | There. Her hands on the edge of the counter. At the player, at Elin |
| `maj.recalls` | 5 s | Looks out past them at the pier and thinks. Counts something off on the counter with one finger. Back to them |
| `maj.phone` | 5 s, then holds | Takes her phone out of the pocket of the apron, looks for the pictures at arm's length, turns it round and holds it out. The player has it at 4.6 s |
| `maj.watches` | loop, 14 s | Leans on the counter on both hands, far apart on its edge and clear of everything that lies there. At what the player does, at Elin |
| `maj.tin` | 9 s, then holds | Bends down behind the counter to 2.2 s, comes up with the tin in her right hand, takes off the lid with the left (4.0 s), lays it on its back on the counter (5.0 s), tips the tin out over it (5.8 to 6.8 s), knocks it once on the edge (7.2 s) and puts it down beside (8.4 s) |
| `maj.takes` | 3 s | Takes her phone back from the player and puts it away |
| `maj.bye` | 6 s | Says goodbye with a small nod at the pier, and turns to her box again, as `maj.pack` begins |
| `you.open` | loop, 8 s | The player's right hand, palm up, a little curled, at PALM. The lap below. It is not quite still |
| `you.flick` | 1.6 s | From there: the hand turns over outwards and flicks, fingers last, once, and comes back open. Driven by the player's finger to 0.7 s, and then by itself |
| `you.rest` | loop, 8 s | A hand on each thigh, the arms close to their sides. The phone on the stone is free |

`maj.pack` of the last scene is copied into `Asking/Acts.bin` as it is, since the game reads one file.

What somebody carries is a prop placed by the game. `acts.py` writes `Hands.json`: for `maj.tin` the place and turn of `tin` and `lid` in every picture, for `elin.lay`, `elin.over` that of `phone` from the moment it leaves her hand, rows of `[x, y, z, qx, qy, qz, qw]` in world space.

## Lines

Names are keys in `Lines.json`.

| Line | Who | Words | Sounds |
| --- | --- | --- | --- |
| `tried` | you | Who have you tried? | |
| `both` | elin | Sara, yesterday. And Johan as well, this morning. | |
| `atwork` | you | They could be at work. | |
| `whatthey` | elin | I don’t even know what they do. | It has just struck her |
| `something` | elin | I’d just like to have something to ask them. | |
| `kept` | elin | I’ve still got what Sara sent. You only heard it down the phone. | |
| `sara` | sara | I remember her shaking her hand. Like she was trying to get something off it. | From the phone on the stone. The take of `Morning/sara` |
| `blind` | sara | I couldn’t see what it was. I was looking at her face. | The same. `Morning/blind` |
| `wherelook` | elin | Where were you looking? | |
| `yourhand` | you | At your hand. | |
| `soami` | elin | Me too. | |
| `attomas` | you | At Tomas. | |
| `shouldhave` | elin | I should’ve been. | Low |
| `showme` | elin | How did I do it? Show me. | |
| `likethat` | elin | Like that? | |
| `yeah` | you | Yeah. Like that. | |
| `neither1` | elin | Neither could I. | |
| `atme` | elin | I didn’t even know she was looking at me. | |
| `landing` | you | There’s a rope down there. By the lower landing. It’s coming apart. | Pointing it out |
| `howfar` | elin | How far’s that from the white board? | |
| `rightby` | you | It’s right beside it. | |
| `norope` | elin | Sara never said anything about a rope. | |
| `side` | elin | I could ask her which side of me she was on. | She has found it |
| `thatrope` | elin | That rope. How long do you think it’s been there? | |
| `majmight` | you | Maj might know. | |
| `ropewhen` | you | Maj? The rope under the pier. When did that go on? | |
| `spring` | maj | Last spring. No, hang on. That was the handrail. | |
| `pictures` | maj | I take a picture of every job down there. Then I can chase them up when they don’t get done. | Dry |
| `havealook` | maj | Here. Have a look. | Handing over the phone |
| `ladderpic` | maj | That’s the ladder. They still haven’t been. | |
| `boardpic` | maj | That one they did. Took them till July. | |
| `june` | you | June. | |
| `comingapart` | elin | Was it coming apart like that then? | |
| `seeend` | maj | Can you see the end of it? | A real question |
| `cantsee` | elin | No. | |
| `neither2` | maj | Neither can I. | |
| `askjohan` | elin | I could ask Johan if he caught his hands on it. | |
| `onfriday` | elin | Johan asked us something on Friday. I said I’d find out. | |
| `clearstuff` | elin | I thought he meant that clear stuff. Nylon. | |
| `lineask` | you | Maj? Do you ever find fishing line down there? | |
| `allsummer` | maj | All summer. I keep what I cut off the ladder. Hang on. | The last words from below the counter |
| `mindhooks` | maj | There. Mind the hooks. | |
| `there` | elin | There. Stop. | |
| `gone` | elin | And now it’s gone. | |
| `whencut` | you | When did you cut that off? | |
| `couldntsay` | maj | I couldn’t tell you. It all comes off the ladder. | |
| `otherside` | elin | That’s the other side of the pier. | |
| `wherexactly` | elin | I’ll ask him exactly where he saw it. | |
| `onlyasked` | you | He only asked. He didn’t say he’d seen any. | |
| `whyask` | elin | Then I’ll ask what made him ask. | |
| `hello` | maj | Say hello from me, if you get hold of them. | She knows nothing |
| `whofirst` | elin | Who do I try first? | |
| `sarabox` | sara | Hi, you’ve reached Sara. I can’t get to the phone just now, so leave me a message. | Her own greeting, from last winter. Bright, a little hurried. From the phone |
| `johanbox` | johan | This is Johan. Or it isn’t. Leave a message and I’ll ring you back. | His. Pleased with himself. From the phone |
| `askside` | elin | Hi Sara, it’s Elin. From the beach. I wanted to ask you something. Which side of me were you on? When we had hold of him. Ring me when you can. | To a machine |
| `askrope` | elin | Hi Johan, it’s Elin. From the beach. There’s an old rope hanging down in the water by the pier. Did you catch your hands on it too? Ring me when you can. | |
| `askwhere` | elin | Hi Johan, it’s Elin. From the beach. You asked about fishing line. Where exactly did you see it? Ring me when you can. | |
| `askwhy` | elin | Hi Johan, it’s Elin. From the beach. What made you ask about fishing line? Ring me when you can. | |
| `plainsara` | elin | Hi Sara. It’s Elin from the beach. Give me a ring when you’ve got a minute. | |
| `plainjohan` | elin | Hi Johan. It’s Elin from the beach. Give me a ring when you’ve got a minute. | |
| `theyllring` | you | They’ll ring. | |
| `friday` | elin | Would you read what he wrote on Friday? I think I might’ve misunderstood him. | |

## Sounds

`Shut` is the bed, as in the last scene, and so are `Grass` and the evening's `Path` for steps.

| Name | Length | What |
| --- | --- | --- |
| `Away` | 16 s | Behind and to the left, 15 m off: an old car starts, a trailer with something heavy on it creaks after it over roots and up a gravel road, and is gone between the trees |
| `Sit` | 1.2 s | Somebody sits down on stone in jeans and swings their legs over |
| `Rise` | 1.2 s | And gets up again |
| `Lay` | short | A phone laid on granite |
| `Touch` | short | A finger on glass. Very small |
| `Flick` | short | A sleeve and a hand that shakes something off |
| `Ringing` | 8.2 s | The Swedish ringing tone, 425 Hz, 1 s and then 5 s of nothing, from a phone's loudspeaker outdoors. It rings at 0.6 and at 6.6 s. The greeting begins where the file ends |
| `Beep` | 0.6 s | The tone of a voicemail |
| `Over` | short | The line closes |
| `Pocket` | 1.5 s | A phone out of an apron |
| `Rummage` | 9 s | Follows `maj.tin`: under a counter, a tin on wood, the lid off, the lid down, small hard things and a cord tipped out over tin and wood, a knock, the tin down |
| `Slide1`, `Slide2`, `Slide3` | short | A small hard float over dry wood |
| `Tangle` | short | A tangle of cord with a few knots over dry wood |
| `Lid` | 1 s | A tin lid that is lifted on its edge and scrapes a little |

## Files

| File | Made by |
| --- | --- |
| `Asking/Objects.bin`, `.json` | `world.py`. Everything new, in the format of `Closing/Objects` with one part `ground` |
| `Asking/Places.json` | `places.py` |
| `Asking/Ladder.jpg`, `Board.jpg`, `Knot.jpg` | `photos.py` |
| `Asking/Cast.bin`, `.json`, and what `you` needs for a close view | `people.py` |
| `Asking/Acts.bin`, `.json`, `Hands.json` | `acts.py` |
| `Asking/Lines.json`, `Lips.json`, `<line>.m4a` | `voices.py` |
| `Asking/<Sound>.m4a` | `sound.py`. `Rummage` follows the acts |
