# The last thing in the kiosk

Chapter Two, scene 3 ([PLOT.md](../../PLOT.md#3--the-last-thing-in-the-kiosk)). Monday, 10:15, an hour after [the boathouses](../Boathouses/README.md), on the beach of Chapter One. This is the shooting script. Everything built for the scene agrees with the places, times, names and file formats below. Change them here first.

The same white sky as at the forest lake, with a little wind on the water. The bathing place is closed and nearly empty. Four people move a chest freezer, which Tomas had promised to do. Nobody makes a speech about him. What is left of him here is a paper cone behind the freezer.

Nobody in this scene knows anything about what is in the water, and nobody finds out. Anders has a theory and one good question. There is no music.

## Places

Metres, as in `Tools/Opening`: +x east, +y north and out into the lake, z up, the lake at 0. The kiosk has axes of its own (`place()` in `shore.py`): W(x, y) = (−9.2 + 0.2079x + 0.9781y, −4.5 − 0.9781x + 0.2079y), its zero at z 0.62. Below, *yard (x, y)* means these. Yard +x is south, yard +y is out through the hatch. The player's eye is 1.525 above whatever they stand on.

| Name | Where | What |
| --- | --- | --- |
| ROADEND | (−1.90, −8.60) | Where the player stands at first, on the gravel road, facing the lake |
| SIGN | (−0.95, −3.75) | Before the bathing place sign at (−1.75, −2.30) |
| PIER FOOT | (0, 0.35) | The barrier across it |
| VAN | (6.40, −6.05), turned by −0.85 | The council's white van, on the grass where the police van stood. Nobody in it |
| CARS | on the road, at (−0.75, −13.6) and (1.45, −18.0), noses to the lake | The siblings' silver estate car and Nils's green one. Behind the player |
| TABLE | from (−8.0, −9.2) to (−3.3, −5.05) | The picnic table that stands between the road and the back of the kiosk has been carried to the grass between the paths, clear of the trailer |
| TALK | (−7.62, −8.78) | Where the player speaks with Anders. The door is at 32° to the right of west, Anders straight ahead, Nils to the left |
| DOOR | yard x 2.08 to 2.17, y −2.32 to −1.44, z 0.20 to 2.12 | In the south wall. Hinged at y −2.32, opens inwards |
| RAMP | yard x 2.25 to 3.35, y −2.30 to −1.46 | Two boards from the threshold down to the grass |

### Inside the kiosk

All in yard coordinates. The floor is at z 0.20, which is 0.82 above the lake. The ceiling is at 2.60. The room is x −2.08 to 2.08 and y −3.30 to −0.12. It has been a shop for thirty years and is half packed up: cardboard boxes, bare hooks, a calendar, a till roll, tape round a cable. Light comes in through the open hatch, the door and the small window. No lamp is on and the fridge is unplugged.

| Name | Where | What |
| --- | --- | --- |
| HATCH | x −1.27 to 1.27, z 1.02 to 2.36 in the front wall | Up. Its inner counter is at y −0.06 to −0.22 |
| WINDOW | in the lake wall x −2.10, y −2.26 to −1.38, z 1.06 to 1.92 | Glass with a short curtain drawn aside. The windowsill inside is at z 1.05, 0.22 deep |
| COUNTER | x −2.03 to −1.38, y −2.70 to −0.50, top at z 0.98 | Along the lake wall, below the window. The coffee machine stands at its north-east end, y −0.80 |
| FREEZER | centre (1.72, −0.78), 1.25 along y, 0.62 along x | A white chest freezer against the south wall. It stands on the trolley already. Top at 1.02 above the floor |
| SHELF | on the south wall at y −3.15 to −2.45, 0.30 deep, z 0.98 | A folding shelf. A small hook holds it up. It hangs down flat when the hook is off |
| GOODS | shelves on the back wall, x −1.80 to 0.50, and above the freezer, y −1.36 to −0.20, from z 1.40 | Half empty |
| FRIDGE | (0.93, −3.00), 0.74 by 0.52, to z 2.03 | Tall, with a glass door that stands ajar, hinged on the side of the back door. Empty. The back door just clears it |
| BIN | (−1.00, −0.42) | A round pedal bin, open, 0.45 high, with a bag in it |
| TIN | (0.20, −0.17) on the inner counter of the hatch | For small change |
| STACK | (0.22, −2.92) | One wire basket. The other three go on top of it |
| BASKETS | (0.92, −0.95) turned 20°, (0.45, −1.25) turned −35°, (1.02, −1.52) turned 8° | Three wire baskets on the floor, in the way of the freezer |
| BEHIND | a rectangle of dust and fluff where the freezer stood | The drawing at (1.66, −1.02), three coins at (1.55, −0.50), (1.62, −0.42), (1.90, −0.80), the cone in its paper sleeve at (1.86, −0.55) |

### Where the player stands inside

| Name | Eye above, yard | Looks at | When |
| --- | --- | --- | --- |
| IN | (−0.75, −2.05) | Maj, then (1.35, −1.75, 0.55) | Baskets, shelf, door |
| NICHE | (1.66, −2.86) | (0.55, −1.05, 1.24) | Between the fridge and the south wall, holding the door against it |
| FLOOR | (0.75, −1.15), eye 0.95 above the floor | (1.74, −0.75, 0.2) | Down on one knee |
| GIVE | (0.80, −1.55) | (−0.20, −0.95, 1.4) | Standing, facing Maj |
| LAST | yard (1.0, 3.2) = (−5.86, −4.81) | Elin | Out in the yard |

Ways: ROADEND to SIGN straight. SIGN to TALK by (−3.3, −3.35), (−5.3, −4.2), (−6.6, −6.0), (−7.5, −7.5). ROADEND to TALK by (−4.5, −6.9), (−6.9, −7.5). TALK to IN by yard (3.70, 0.75), (3.05, 0.10), (3.20, −1.00), (2.95, −1.72), (2.45, −1.88), (1.5, −1.95). IN to NICHE by (1.12, −2.22), (1.52, −2.44). NICHE to FLOOR by (1.42, −2.28), (1.08, −1.85). GIVE to LAST by yard (1.6, −1.9), (3.1, −1.8), (3.3, −0.5), (3.3, 1.1), (2.2, 2.8).

## Things that move

As at the boathouses, each block with a `prop` is built in a frame of its own and placed by the game (`PierShot.moves`). Those marked *extra* are only drawn while the game asks for them. z is up in all of them.

| Prop | Frame | At first |
| --- | --- | --- |
| `flowers` | Origin at the knot with which the bunch is tied to a nail in the beam of the sign, world (−1.75, −2.36, 1.86), −z down along the stems. A fresh bunch, wrapped in paper. It hangs before the notice and hides most of it | At the notice board. World axes |
| `door` | Origin on the hinge line at the foot of the leaf. +y along the leaf to the latch, +x outwards. 0.88 long, 1.92 high, 0.035 thick. Green outside, cream inside, handles on both | Hinge at yard (2.07, −2.32), z 0.20, opened 85°. 0° is shut. 111° is against the shelf. 172° is flat along the wall |
| `shelf` | Origin in the middle of the hinge at the wall. −x out into the room, y along the wall | Yard (2.07, −2.80), z 0.98, level. It turns down about y by 86.5° |
| `freezer` | Origin on the floor below its middle, y along its length. Without the trolley, its underside is at z 0.16 | See FREEZER |
| `trolley` | The same frame. A low flat trolley on four castors, 0.16 high | Under the freezer. Later against the wall at yard (2.311, −0.80, 0.368), turned −90° and tipped −72° |
| `basket1`, `basket2`, `basket3` | Origin in the middle of the bottom. 0.46 by 0.32 by 0.24 high | See BASKETS. They nest 0.065 apart |
| `drawing` | Origin in the middle, the picture towards +z. An A4 sheet, a little curled | On the floor |
| `coins` | Origin on the floor at yard (1.69, −0.57), yard axes. All three | On the floor |
| `cone` | Origin in the middle of its length, +y to its open end. 0.14 long, in a paper sleeve | On the floor, lying |
| `trailer`, `wheelleft`, `wheelright` | As at the boathouses | Halfway to the kiosk, see below |
| `table` | World axes | Moved aside |
| `strap` *extra* | In the frame of the freezer: a ratchet strap over it, down to the sides of the trailer | |

### The trailer

Nils and Anders roll it in by hand, tail first. They have come most of the way when the player sees them. Its axle goes the last 2.15 m from (−8.47, −11.19) in a bend of 24° to yard (5.00, −1.95) = (−10.07, −9.80), drawbar towards (0.60, −0.80). It rolls from 2.25 to 7.4 s of the 10 s. The path is a curve that a trailer can take, with the wheels rolling and not sliding. The tail then stands at yard (3.87, −2.48), just past the end of the ramp. The ground rises and falls there (`ground()` in `shore.py`), so the table holds height and pitch as well.

### The freezer

It has to come out from the wall, turn a quarter and go through a door 0.88 wide with 13 cm to spare on each side. Its middle goes from (1.72, −0.78) out into the room to about (1.10, −1.45) while it turns so that the end at the door comes to point out of it, then to (1.05, −1.88), then straight out along y −1.88, down the ramp, and stops with its middle at yard (2.85, −1.885), its front castors at the foot of the ramp. It touches nothing on the way: not the walls, the fridge, the counter or the player at NICHE.

Both paths are written by `acts.py` into `Moves.json`: `{"trailer": {"rate": 30, "frames": [[x, y, z, turn, pitch, roll], …]}, "freezer": {…}}`, world metres and radians. Turn is about z, counter-clockwise from above, and 0 has the +y of the thing's frame along world +y.

When the player leaves the kiosk, the freezer is on the trailer with the strap over it, 0.55 above the ground at the axle, along the bed. The trolley leans against the wall beside the door. This happens while the player is busy inside and cannot see it.

## People

| Who | Wears | Seen from |
| --- | --- | --- |
| Elin | As at the boathouses: `mondayhood`, `jeans`, `trainers`, dry hair, `phone` when she has it | 1.3 m |
| Nils | As at the boathouses | 0.7 m |
| Anders, about 60 | The man who called out from his towel. A washed-out olive T-shirt, dark blue shorts, short socks and old grey trainers | 0.7 m |
| Maj | As on that Friday. The same shirt and apron are her working clothes | 1.0 m |

All but Elin have fine versions: `Closing/Maj`, `Closing/Anders`, `Boathouses/Nils`. The plain ones are in `Pier/Cast`, `Closing/Cast` and `Boathouses/Cast`. The game loads both.

## Stretches

| Stretch | Length | What happens |
| --- | --- | --- |
| `arrive` | waits | Out of black at ROADEND. The lake, the sign with flowers on it, the barrier, the van. To the left two men beside a trailer on the grass. Elin goes ahead to the sign. The player goes to **the sign** or **the kiosk** |
| `sign` | waits | Flowers hang over a new notice. The player draws them aside, reads, lets go. Then the kiosk |
| `yard` | waits | The two roll the trailer in while the player comes over (10 s). Anders tells what people are saying. The player can show or tell him three things, in any order. Nils ends it: they have a freezer to move |
| `inside` | waits | At IN. **Baskets** (three times), **the shelf**, **the door**. The baskets and the shelf in either order. The door first: it goes round to 111° and knocks against the shelf |
| `hold` | 26 s | At NICHE with the door. Nils and Anders take the freezer out |
| `floor` | waits | What was behind it. The player picks up any of the three and gives it to Maj, or puts it back. Once one of them has been looked at the player may leave |
| `out` | waits, then 6 s | Elin in the yard with the phone against her ear. The player goes up to her. She takes it away and asks |
| `end` card | | Next: Something to ask them. *Monday, 10:45 · The kiosk yard* |

Whoever does nothing is helped after 25 to 40 seconds. Elin goes on ahead, Nils says that they should start, the baskets, the shelf and the door are done one after another, and in the end the player picks up the cone.

### The flowers

A finger on the bunch draws it to either side. It hangs from its knot and swings back when it is let go. When it is more than 35° aside the notice can be tapped, and then it fills the screen to be read. A tap on the bunch holds it aside for as long as the player stands there.

### The notice

A laminated A3 sheet screwed over the middle of the notice board under the sign, straight and new, with the coat of arms from `Signs.jpg` at the top. What stands in the world is in Swedish, as on every sign here. What fills the screen when the player reads it is the same sheet in English, set by the game.

| On the board | On the screen |
| --- | --- |
| **BADFÖRBUD** | **Swimming suspended** |
| Badplatsen är tills vidare stängd för bad. | Swimming at Talluddsbadet is suspended until further notice. |
| Kommunen undersöker uppgifter om en hinna på vattnet. Prover har tagits. | The council is investigating reports of a film on the water. Samples have been taken. |
| Bryggan är avstängd. Stranden är öppen. | The pier is closed. The beach is open. |
| Måndag 31 augusti · Miljökontoret 0980-319 212 | Monday 31 August · Environment Office 0980-319 212 |

It says when it was put up, and not when anybody will know. The number is one of those set aside for films and books.

### What to show Anders

| Answer | Then |
| --- | --- |
| **The notice** | `samples`, Anders `results`, `doesntsay` |
| **The pool story** | The item on the player's phone, small. Anders leans in to look: `knowher`, Elin `no` |
| **Lomtjärn** | The item on the phone. `nilsshed`, Nils `itis` |

None of them answers what he asked.

### The cone

If the player asked Maj about Tomas on Saturday (`MorningProgress.man`), they know about the dog. She takes the cone and turns to the bin. Her hand stops over it. `broken`. Then the player can say **Tomas?** (`tomas`, `hisdog`) or, if they know, **For the dog.** (`forthedog`, she smiles, `fussy`). She goes over to the window and stands the cone on the sill, open end up, leaning against the frame. It stays there.

## Acts

World coordinates, 30 a second, as in [Tools/Cast/acting.py](../Cast/acting.py). A loop ends where it begins. Those that follow one another blend over 0.5 s.

| Act | Length | What |
| --- | --- | --- |
| `elin.ahead` | 9 s, then holds | From (−1.35, −7.6), a step ahead of the player, to (−2.75, −3.35) beside the sign. Looks at the flowers |
| `elin.sign` | loop, 14 s | There. At the notice, over at the pier, at the player at SIGN |
| `elin.over` | 9 s, then holds | From there by (−4.9, −3.75), (−6.0, −5.2), (−7.4, −6.6), (−7.65, −7.5) to (−8.45, −8.20), up on the grass, facing Anders |
| `elin.listen` | loop, 16 s | There. Mostly at Anders, now and then at the player at TALK, once at the trailer |
| `elin.off` | 9 s, then holds | Takes her phone out and looks at it for 2.6 s, while the player passes behind her. Then to yard (−0.50, 2.60) = (−6.76, −3.47) by (−7.55, −7.3), (−7.5, −6.0) |
| `elin.ring` | loop, 14 s | There, facing the lake. The phone flat against her right ear, a finger of the left hand in the other. Shifts her weight, looks at the ground |
| `elin.down` | 3 s | Turns to the player at LAST and takes the phone away |
| `elin.ask` | loop, 12 s | There. The phone in both hands before her. At the player, at the phone |
| `nils.breath` | loop, 12 s | Beside the drawbar of the trailer at its first place, a hand on it. Gets his breath, looks at Anders, at the kiosk |
| `anders.breath` | loop, 12 s | At its tail. Hands on his hips |
| `nils.roll` | 10 s | Pushes and steers at the drawbar along the path in `Moves.json` |
| `anders.roll` | 10 s | At the tail, walking backwards with both hands on the board, looking over his shoulder. Lets go at the end and steps to (−9.28, −8.77) |
| `nils.rest` | loop, 14 s | On the far side of the drawbar, his head at (−9.33, −11.39, 2.76). A foot on it. Looks at whoever speaks in turn: Anders, the player, Elin |
| `anders.tell` | loop, 14 s | At (−9.28, −8.77), facing the player at TALK. Speaks with one hand, looks at Elin once |
| `anders.look` | loop, 10 s | There. Leans in to look at a phone the player holds at (−8.10, −8.76, 2.25). Looks up at the player at 6 s |
| `nils.ready`, `anders.ready` | loops, 12 s | Outside the door at yard (3.30, −2.25) and (3.05, −1.15), looking in. Seen from IN through the opening |
| `nils.wheel`, `anders.wheel` | 26 s | From there. 0 to 4 s: they come in past each other and take hold, Nils at the end by the door, Anders at the free long side. 4 to 14 s: out from the wall and round. Anders ends up behind it. 14 to 23 s: Nils backwards out through the door and down the ramp, Anders pushing. 23 to 26 s: they turn towards the trailer |
| `nils.outside`, `anders.outside` | loops, 12 s | Where that ends, beside the freezer on the grass, getting their breath |
| `nils.strap`, `anders.strap` | loops, 14 s | At the trailer with the freezer on it, one on each side. Nils works the ratchet, Anders holds the strap |
| `maj.pack` | loop, 16 s | At yard (−0.55, −0.62), at the counter below the hatch, putting things into a cardboard box. Looks round at the player twice |
| `maj.watch` | loop, 14 s | There, turned to the room. Watches the freezer go and holds her hands together |
| `maj.come` | 3 s | From there to yard (−0.20, −0.95), facing the player at GIVE |
| `maj.wait` | loop, 12 s | There. Looks at the floor where the freezer was, at the player's hands, at the player |
| `maj.take` | 3 s, then holds | Reaches out and takes what the player holds at yard (0.42, −1.30), z 1.32, with her right hand. Has it at 1.1 s |
| `maj.picture` | loop, 12 s | Holds the drawing in both hands before her and looks at it, then at the player |
| `maj.keep` | 4 s | From there: puts the drawing into the cardboard box on the counter and turns round again, as `maj.wait` begins |
| `maj.bin` | 3 s, then holds | From the last picture of `maj.take`: turns to the bin and holds the cone over it |
| `maj.stopped` | loop, 14 s | There. The cone in her right hand over the bin. She looks at it. Breathes |
| `maj.smile` | 3 s | From there: looks up at the player. For the player who knows |
| `maj.sill` | 7 s, then holds | To yard (−1.15, −1.75), leans over the counter and stands the cone on the windowsill at (−1.93, −1.60). Lets go at 5.2 s. Stands back |
| `maj.window` | loop, 16 s | There. Looks out of the window, at the cone, at the player |
| `maj.back` | 4 s | From there back to `maj.wait` |

What is in somebody's hand is a prop placed by the game. `acts.py` writes `Hands.json` for it: for `maj.take`, `maj.picture`, `maj.bin`, `maj.stopped`, `maj.smile` and `maj.sill` the place and turn of the cone or the drawing in every picture, as rows of `[x, y, z, qx, qy, qz, qw]` in world space.

## Lines

Names are keys in `Lines.json`.

| Line | Who | Words | Sounds |
| --- | --- | --- | --- |
| `fresh` | elin | Those are from this morning. | About the flowers |
| `whatfilm` | elin | What sort of film? | When the player has read it |
| `notsaid` | you | It doesn’t say. | |
| `bitmore` | anders | Bit more. Bit more. That’ll do. | Over his shoulder, a little out of breath |
| `photo` | anders | Have you seen that picture that’s going round? Something yellow, off the pier. My neighbour reckons that’s what’s killing people. | Chatty |
| `rightplace` | anders | They’ve shut the right place, anyway. | |
| `inapool` | elin | One of them was in a swimming pool. | |
| `lastweek` | anders | Where’d she swim last week? | He means it. Not clever |
| `samples` | you | They’ve only taken samples. It’s on the sign. | |
| `results` | anders | When do they hear? | |
| `doesntsay` | you | It doesn’t say that either. | |
| `thispool` | you | That’s all there is about the pool. | Holding out the phone |
| `knowher` | anders | Do you know her? | |
| `no` | elin | No. | |
| `lomtjarn` | you | There was a man as well. At Lomtjärn. | |
| `nilsshed` | anders | That’s Nils’s shed. | |
| `itis` | nils | It is. | Dry, from two metres off |
| `shifting` | nils | Are we shifting this freezer, then? | |
| `mind` | maj | Mind the baskets. That’s as far as we got, me and Anders. | |
| `stackthem` | maj | They go in the corner, by the fridge. | |
| `itstheshelf` | maj | It’s the shelf. There’s a little hook. | When the door has knocked against it |
| `thedoor` | nils | Can somebody hang on to that door? | From outside |
| `tome` | nils | Right. To me. | Taking the weight |
| `clearside` | anders | You’re clear this side. | |
| `gently` | nils | Gently. There’s the step. | |
| `years` | maj | Nineteen years, that’s stood there. | Quiet |
| `whatsthat` | maj | What’s all that? | |
| `thatsmine` | maj | Oh, that’s where it went. Can I have that? | The drawing |
| `thetin` | maj | Put them in the tin. | The coins |
| `broken` | maj | I used to save him the broken ones. | |
| `tomas` | you | Tomas? | |
| `hisdog` | maj | For his dog. She wasn’t fussy. | |
| `forthedog` | you | For the dog. | |
| `fussy` | maj | She wasn’t fussy. | A little smile in it |
| `howlong` | elin | How long do you leave it before you try someone again? | |

## Sounds

| Name | Length | What |
| --- | --- | --- |
| `Shut` | loop | An empty beach under a white sky. Small waves on sand, a little wind in pines, a tarpaulin or rope that ticks now and then. No voices, no children |
| `Hut` | loop | The same from inside the kiosk: dull, close, a wooden floor that gives now and then |
| `Grass` | 9 steps | On the grass. Same step times as `Path` in the evening |
| `Boards` | 9 steps | On the floor of the kiosk |
| `Stems` | short | Flowers in paper, drawn aside |
| `Rolling` | 10 s | Two small wheels and two men on grass, following `Moves.json` |
| `Basket` | short | A wire basket put into another |
| `Hook` | short | A hook out of its eye and a shelf that drops against a wall |
| `Halfway` | short | A door that meets the edge of a shelf |
| `Wide` | 1.5 s | A door that goes round until it lies against the wall |
| `Freezer` | 26 s | Castors on a wooden floor, a quarter turn, the threshold, the ramp, grass. Follows `Moves.json` |
| `Sheet` | short | Paper picked up off a floor |
| `Coins` | short | Three coins picked up off a floor |
| `Tin` | short | Three coins into a tin |
| `Sleeve` | short | A paper cone sleeve in a hand |
| `Sill` | short | It is stood on a windowsill |
| `Ratchet` | loop | A strap being tightened, out in the yard |

## Files

| File | Made by |
| --- | --- |
| `Closing/Beach.bin`, `.json` | `beach.py`. The ground part of `Pier.bin` again, as indices only, with the old inside, door and window pane of the kiosk and the picnic table in blocks of their own. The vertices stay in `Pier.bin`, which nobody changes |
| `Closing/Objects.bin`, `.json` | `world.py`. Everything new, in the format of `Morning/Objects.bin` with one part `ground` |
| `Closing/Signs.jpg` | `signs.py`. `Pier/Signs.jpg` with the notice, the drawing and what is written on the van in places that were free. No free place of 160 by 220 is left on it |
| `Closing/Land.json` | `land.py`. How high the ground is, for the places in the game |
| `Closing/Shore.png` | `sky.py` |
| `Closing/Paper.jpg` | `paper.py`. The picture of the pool in the paper, for the phone Anders is shown |
| `Closing/Acts.bin`, `.json`, `Moves.json`, `Hands.json` | `acts.py` |
| `Closing/Anders.bin`, `.json`, `.jpg`, `Cast.bin`, `.json` | `people.py`. Anders in his clothes for Monday, for a conversation and from afar. His shirt is fitted to his acts: after a change to them, `dress`, `shade`, `pack` and `afar` have to run again |
| `Closing/Maj.bin`, `.json`, `.jpg` | `people.py maj`. `Pier/Maj` without the front of her trousers under the apron, which came through it when she walked |
| `Closing/Lines.json`, `Lips.json`, `<line>.m4a` | `voices.py` |
| `Closing/<Sound>.m4a` | `sound.py`. `Rolling`, `Freezer` and `Ratchet` follow the acts and have to be made again after a change to them |
