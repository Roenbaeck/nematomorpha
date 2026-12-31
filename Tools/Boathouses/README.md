# Round the other side

Chapter Two, scene 2 ([PLOT.md](../../PLOT.md#2--round-the-other-side)). Monday, 09:20, at a little forest lake on the way to the cottage. This is the shooting script. Everything built for the scene agrees with the places, times, names and file formats below. Change them here first.

An even white sky and no wind. Nothing has a hard shadow. The lake is so still that the far shore stands on its own picture. It is quiet enough to hear somebody put down an oar on the other side of a wall, and that is the whole scene: a voice that seems to come from the water comes from behind a door.

Nobody is in danger here and nobody plays a trick. Nils has pushed at a door that sticks and asks for help. What happened at the lake the evening before is told in two sentences and a short item in the paper. There is no music.

## Places

Metres. +x is east, +y is north and out into the lake, z is up and the lake lies at 0. The player's eye is 1.525 above the ground.

The ground rises from the shore: z 0.08 at y −0.4, 0.28 at −1.6, 0.55 at −8, 0.75 at −13, 0.95 at −17 and 1.9 at −30.

| Name | Where | What |
| --- | --- | --- |
| ROAD | y −18.7 to −15.3, all along x | Gravel forest road. The siblings' estate car stands on its verge at (−14.6, −18.2), Nils's at (12.6, −18.2), both facing east |
| TRACK | (−10.2, −15.5) to (−9.6, −1.5), 3 m wide | From the road down to the landing. Yesterday's ambulance has left deep ruts and a broken young birch here |
| LANDING | x −14 to −7.6, y −2.4 to 0 | Gravel slope where boats are put in |
| GRAVEL | x −7.6 to 2.6, y −1.5 to 0 | A strip in front of the first two sheds. It ends at the gap |
| SHED 1 | x −7.4 to −3.4, y −8.2 to −1.7 | On land. Red, padlocked double doors to the south |
| PASSAGE | x −3.4 to −1.6 | The path between sheds 1 and 2 |
| SHED 2 | x −1.6 to 2.4, y −8.0 to −1.5 | On land. Red, padlocked double doors to the south |
| GAP | x 2.4 to 4.0, y −3.4 to 0 | A strip of black water between sheds 2 and 3. Stones and nettles behind it |
| SHED 3 | x 4.0 to 8.4, y −7.6 to 1.8 | Nils's. Stands in the lake with its north end. No window |
| STAGE | x 4.25 to 5.45, y −2.4 to 3.2, z 0.42 | Planked walkway along the west wall inside, and on beyond the open end |
| SLIP | x 5.45 to 8.1, y −2.4 to 1.8 | Water inside the shed. The rowing boat lies in it |
| FLOOR | x 4.1 to 8.3, y −7.6 to −2.4, z 0.50 | Plank floor of shed 3 |
| YARD | y −15.3 to −8.2, x −8 to 10 | Rough grass and gravel between the doors and the road |

Shed 3 has two large openings. To the south its double doors: x 4.80 to 7.60, up to z 2.85, outer face at y −7.60. To the north the lake end: x 4.35 to 7.95, up to z 2.75, with its one wide door hooked back against the outside of the east wall. The eaves of all three sheds are at z 2.9 and the ridges, which run north and south, at 4.3.

All doors are painted red on the outside. The insides of Nils's two are still blue. Once they stand open the blue shows all the way from the road.

### Where the player stands

| Name | Eye above | Looks at | When |
| --- | --- | --- | --- |
| ARRIVE | (−10.80, −15.20) | (−4.5, −6.5, 1.3) | The lake to the left, all three doors to the right |
| SHORE | (−8.60, −1.30) | (−2.0, 40, 1.2) | At the landing |
| END | (2.15, −0.45) | (3.15, −2.9, 0.6) | The end of the gravel, before the gap |
| DOORS | (5.35, −9.35) | (6.15, −7.6, 1.6) | Before Nils's doors, at the west handle |
| OPEN | (4.75, 2.75) | (3.0, −0.2, 0.3) | On the stage, outside the lake end |
| HANDLE | 0.45 behind the end of the drawbar | The trailer and Nils | Walks backwards with it |
| OAR | (7.25, −8.95) | (7.45, −7.40, 1.5) | Between the drawbar and the east leaf, to lift out the oar |
| VERGE | (6.00, −15.70) | (7.2, −14.3, 2.1) | Where the trailer stops |
| ROADSIDE | (−6.80, −17.20) | (1.0, −8.0, 1.9) | Where the photograph in the paper was taken. All three doors |

Ways: ARRIVE to SHORE down the track. SHORE to END along the gravel. END to DOORS back along the gravel, through the passage and along the doors, by way of (−2.5, −0.8), (−2.5, −9.2), (2.5, −9.9). SHORE to DOORS the same way. DOORS to OPEN along the west side: (5.0, −7.2), (4.85, −3), (4.85, 1.2). OPEN to HANDLE the same way back.

## Things that move

The mesh has blocks with a `prop`. The game gives each of these a transform. Each is built in a frame of its own, listed here, and placed by the game.

| Prop | Frame | At first |
| --- | --- | --- |
| `doorwest` | Origin on the hinge line at the foot of the leaf. +x along the leaf, −y outwards. 1.39 long, 2.32 high, 0.05 thick, its outer face at y 0. A handle on both sides at x 1.22, z 1.02 | Hinge at (4.80, −7.60, 0.52), turned 0 |
| `dooreast` | Origin on the hinge line. −x along the leaf, −y outwards | Hinge at (7.60, −7.60, 0.52), turned 0 |
| `trailer` | Origin on the ground midway between the wheels. +y towards the drawbar. The drawbar ends in a cross handle at y 2.55, z 0.62. A flat open bed 1.35 wide from y −1.25 to 1.15 at z 0.55 with low boards round it and two rollers for a boat | Axle at (6.75, −4.35, 0.50), drawbar to the south and turned 9° to the east |
| `wheelleft`, `wheelright` | Origin in the hub, which is 0.80 to either side of the axle's middle at z 0.29. Radius 0.29, width 0.16 | On the trailer |
| `boat` | Origin amidships in the waterline. +y towards the bow. 4.1 long, 1.42 wide, clinker-built, tarred outside, two thwarts, one oar in it | (6.34, −0.35, 0), bow to the south |
| `oar` | Origin at the blade end. +y along it to the grip. 2.6 long | Stands in the corner beside the doors, blade down at (7.80, −7.38, 0.52), leaning 5° to the east |

The tyre hangs still on the edge of the stage at (5.52, −0.35, 0.22). The boat touches it.

The outer edge of a wheel is 0.88 from the middle of the axle. The door is 2.80 wide, so the trailer goes through with half a metre to spare on each side if it is steered straight, and with nothing at all if it is left as it stands.

## People

| Who | Wears | Seen from |
| --- | --- | --- |
| Elin | Her teal hooded sweatshirt from the kitchen and the pool, dark jeans, white trainers. Dry hair | 1.1 m |
| Nils, 64, Maj's younger brother | A faded blue work jacket, open over a checked flannel shirt, brown work trousers, green rubber boots, a worn cap. Grey stubble, broad, a little stooped, reddish cheeks. Maj's nose and light eyes | 1.0 m |

Nils has a fine version like Maj, Sara and the others on the beach ([Tools/Near](../Near/README.md)). The files are `Boathouses/Cast`, `Boathouses/Nils` and `Boathouses/Acts`. Nothing in `Pier/Cast` or `Pier/Acts` changes.

## Stretches

| Stretch | Length | What happens |
| --- | --- | --- |
| `arrive` | about 14 s, then waits | Out of black. The player reads Maj's message, Elin looks at the doors. She goes off along them: `elin.round`. **Walk down to the water** or **Follow Elin** |
| `shore` | waits | Four seconds of nothing. Then the voice. **Call back**, **Along the gravel**, **Behind the sheds** |
| `gap` | waits | The voice again, nearer. A knock. **Call Elin**, **Go round** |
| `doors` | waits | Elin has hold of the east leaf. The player takes the west one, lifts and pulls |
| `free` | 12 s | The leaves come loose. Nils, and the lake behind him. Three lines |
| `inside` | waits | The player may look at the blue insides of the doors, and walk through to the open end and look at the gravel. **Give Nils a hand** when they want to |
| `haul` | about 20 s of walking | Backwards with the trailer. Left and right steer. If a wheel meets the doorpost: Nils takes the weight, the player moves the oar |
| `verge` | waits | “We'll leave that bit clear.” **What happened?** or a look at Elin |
| `paper` | waits | The item in Lövviksposten on the player's own phone |
| `again` | waits | Out of black, at ROADSIDE. The same picture as in the paper, only that the third door stands open and shows its blue. Elin calls. The player knows where the sound comes from |
| `end` card | | Next: The last thing in the kiosk |

Whoever does nothing is helped after 25 to 40 seconds. Elin calls, Elin takes both leaves with Nils pushing, Nils steers.

### The doors

A finger on the west handle. Pulling down draws the leaf 6 cm out, then it catches in the gravel: `Catch`. While it is lifted (the finger moves up at least 6 % of the height of the picture from where it is) the foot of the leaf is free, and pulling opens it. When its edge has come 27 cm out (11°), Elin's foot is up against the other leaf, and 1.2 s later both go by themselves. After 5 seconds of pulling without lifting Elin says how. A tap on the handle does the next step by itself, so that three taps are enough. VoiceOver does the same.

Both leaves open to 112°.

### The trailer

The player holds the handle and walks backwards at 0.62 m/s as long as the way is free. Dragging left or right moves the handle up to 0.55 m to either side. The axle follows as a trailer does. If a wheel would touch a doorpost it stops: `Bump`. The trailer stands askew, so without any steering it is the east post. The knock brings down the oar that stands in the corner there, and it wedges itself between the post and the trailer. The player goes over, lifts it out and lays it on the bed. Nils sets the trailer straight, and then it goes through whatever the finger does. Whoever steers well never sees the oar fall.

## Acts

World coordinates, 30 a second, as in [Tools/Cast/acting.py](../Cast/acting.py). Acts marked *carried* are in the frame of the trailer. A loop ends where it begins.

| Act | Length | What |
| --- | --- | --- |
| `elin.look` | loop, 16 s | At (−9.30, −13.70). Looks along the red doors, at the player, at the doors again |
| `elin.round` | 15 s, then holds | From there along the doors, by (−5, −10.4), (1, −10.2), to the east leaf at (6.75, −8.55). Takes hold of the handle at (6.38, −7.68, 1.54) |
| `elin.try` | loop, 9 s | There. Both hands on the handle. A tug, a look down at the gravel, another tug |
| `elin.turn` | loop, 12 s | There. One hand still on the handle, face to the player at DOORS |
| `elin.heave` | 4 s | Puts her right foot against the foot of the east leaf and pulls. At 1.2 s it gives. She walks back with it to (7.20, −9.35), beside where the leaf ends up |
| `elin.aside` | loop, 14 s | At (7.20, −9.35). Looks at Nils, into the shed, at the player |
| `elin.clear` | 5 s | From there round to (3.70, −10.40) |
| `elin.guide` | loop, 12 s | There. Watches the wheels, waves a hand to one side once |
| `elin.join` | 5 s | From there to (4.45, −14.60) |
| `elin.phone` | loop, 12 s | There. Phone in both hands, reads, looks up at the player |
| `elin.leave` | 10 s | Phone into her pocket in the first second, then back past the trailer's west side to where `elin.far` begins |
| `elin.far` | loop, 16 s | At (5.9, −2.9) in the shed, a rope in her hands, face to the lake. A silhouette from the road |
| `nils.push` | loop, 7 s | Behind the west leaf at (5.75, −7.05), shoulder to it. Shoves at 1.0 s and 4.2 s |
| `nils.out` | 4 s | The leaf goes, he comes half a step after it and straightens up at (5.55, −8.05), face to the player |
| `nils.talk` | loop, 14 s | There. Out of breath, a hand on the leaf, looks from the player to Elin |
| `nils.in` | 5 s | From there back in to the trailer at (7.55, −4.70) |
| `nils.wait` | loop, 14 s | There. A hand on the boards of the trailer. Looks where the player goes |
| `nils.round` | 4 s | From there round behind the trailer to the place where he pushes it |
| `nils.haul` | loop, *carried* | Behind the trailer at its (0.25, −1.75), both hands on the rear board, walks forward at 0.62 m/s, leaning. The feet stand still on a ground that slides by at that speed |
| `nils.hold` | loop, 8 s, *carried* | The same place, feet still, leaning on it with his weight, looks past it at the player |
| `nils.rest` | 6 s | From the back of the trailer, whose axle is now at (6.0, −12.55), round its east side to (7.35, −14.35) |
| `nils.tell` | loop, 18 s | There. Looks at the ruts, nods at them with his chin, at the player, down |
| `nils.leave` | 10 s | Back past the trailer's east side and through the doors to where `nils.far` begins |
| `nils.far` | loop, 16 s | At (7.6, −2.8) in the shed, unhooks something on the wall. A silhouette from the road |

## Lines

Names are keys in `Lines.json`. *Over water* means clear and close with a short, bright return from the far shore and nothing low. *Behind wood* means dull. *From the other side* means from behind the sheds.

| Line | Who | Words | Sounds |
| --- | --- | --- | --- |
| `bluedoors` | you | The one with the blue doors. You can see them from the road. | Reads aloud |
| `allred` | elin | They’re all red. | |
| `trailer` | elin | I’ll look for the trailer. You try down there. | |
| `hand` | nils | Can you give me a hand? | Over water, low, calm |
| `where` | you | Where are you? | Raised voice |
| `thisside` | nils | This side. | Over water |
| `thisside2` | nils | This side. | Over water, nearer, from the gap |
| `callelin` | you | Elin? Where are you? | Raised voice |
| `bythedoors` | elin | By the doors! Come round! | From the other side |
| `stuck` | elin | It’s catching on something. | |
| `other` | elin | Take the other one. | |
| `lift` | elin | Lift it a bit. Then pull. | |
| `perfectly` | nils | I could hear you two perfectly. | Dry, amused |
| `lake` | elin | We thought you were out in the lake. | |
| `carries` | nils | It carries, a day like this. | |
| `rightthere` | you | I was standing right there. | To herself or himself |
| `outsides` | nils | I only did the outsides. | About the paint |
| `thatend` | nils | You take that end. I’ll push. | |
| `left` | elin | Left a bit. | |
| `oar` | nils | Hang on, I’ve got the weight. Can you shift that oar? | Strained |
| `thatsit` | nils | That’s it. | |
| `clear` | nils | We’ll leave that bit clear. They had a hell of a job getting the ambulance down here yesterday. | |
| `what` | you | What happened? | |
| `wasnt` | nils | I wasn’t here for it. They rang and asked me to come and move my car. | |
| `sent` | elin | It’s in the paper. I’ve sent you it. | Quiet |
| `lakeend` | nils | I’ll shut the lake end, then we’ll be off. | |
| `giveahand` | elin | I’ll give you a hand. | |
| `coming` | elin | Are you coming? | From the other side, over water |
| `otherway` | elin | Other way! | The same |

Until he steps out of the door the caption calls Nils “Man’s voice”.

## Sounds

| Name | Length | What |
| --- | --- | --- |
| `Tarn` | loop | Nothing much. Air among pines far off, a drop now and then, one insect. No waves, no birds that call |
| `Boat` | loop | The boat against its tyre, a cluck of water under it. Heard in and near shed 3 |
| `Needles` | 9 steps | On the track. Same time as `Path` in the evening |
| `Shingle` | 9 steps | On the gravel by the water |
| `Planks` | 9 steps | In the shed |
| `Knock` | short | Something heavy against the inside of a door |
| `Catch` | short | The foot of the door in gravel |
| `Drag` | short | The door while it is lifted and moves |
| `Free` | 2.5 s | Both doors come loose |
| `Haul` | loop | Two small wheels on planks and gravel |
| `Bump` | short | A tyre against a post |
| `Stow` | 1.5 s | An oar lifted off a floor and put down on boards |
| `Buzz` | short | A phone in a pocket |

## Files

| File | Made by |
| --- | --- |
| `Boathouses/World.bin`, `.json` | `world.py`. The format of `Pier.bin`, with parts `ground`, `foliage` and `grass` |
| `Boathouses/Shore.png` | `shore.py`. The far shore and the sky all the way round, in the projection and size of `Panorama.png` |
| `Boathouses/Cast.bin`, `.json` | `people.py`. Nils, and what Elin wears |
| `Boathouses/Nils.bin`, `.json`, `.jpg` | `people.py` with the scripts in `Tools/Near` |
| `Boathouses/Acts.bin`, `.json` | `acts.py` |
| `Boathouses/Lines.json`, `Lips.json`, `<line>.m4a` | `voices.py` |
| `Boathouses/<Sound>.m4a` | `sound.py` |
