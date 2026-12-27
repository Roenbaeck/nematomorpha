# Still Water · Two blue numbers

[Monday morning](../../PLOT.md#1--two-blue-numbers) starts at the bus stop. The opening menu, the Chapter One end card and the `--pool` argument all reach the hall. The new scene uses the same offline voices, local phone interface and Saturday photograph as Chapter One.

## What to check

- Give the red cap a few seconds. She waits for **Go closer**. Try the scene with the sound off. **Where are you?** can be repeated, and the reply points right. Tap Elin or use the button.
- Offer your coffee on one run. On another, open the pocket and tap the brass ten. Neither choice changes what Elin knows.
- Tap the phone to play the interview. Check the sound against the two lines either side. The reporter and the swimmer should sound like they’re coming from the handset. Pause and read the transcript. Closing it should leave the interview paused. If opened during playback it should resume where it left off.
- At either window, replay the interview. You should come back to the same window and keep any depth you’ve read. At the far window, try pointing to a starting block first. Try the blue number first on the other run. The two actions together make **Follow the red cap** available.
- Drag to look around at the first sight of the pool, at both windows and on the way along the gallery. The picture should follow the finger and stop softly where it ends. At a window the view stays where you leave it. On the way with the red cap it returns to her. Start a drag on the blue number or on a button: it should turn the view without pressing anything.
- Follow the same woman from the deep end to the shallow end. Tap the **1,10 m** marking after Elin wipes the glass. The radio swimmer’s description places the first contact at this wall. Where the woman went under remains unknown.
- Try **Ask at the desk** on one run. At the door, both routes should wait for **You’re thinking about Tomas, aren’t you?** before the last exchange.
- Leave the app between windows. The scene menu resumes the saved place. **Start again** resets only Monday. A completed playthrough retains the two readings, coffee choice, visit to the desk and final answer until a new playthrough begins. The next scene has an end card only.

## Camera and sound

`hall.py` builds one 25 m set, including the entrance, gallery, counter, machine and the contents of the pocket. The length runs along X. Water is at Z = 0. The door camera renders both Saturday's 2280 × 1520 photograph and Monday's 2280 × 1140 view. Saturday has the paper notice. Monday has two pieces of tape. Both look through the left pane at the yellow grips. `Views.json` carries the cameras, the projected depth markings and the five starting blocks. The photograph is only used to compare the entrance.

The six views of the pool are panoramas, 32 to 35 pixels to the degree. `around` in `Views.json` says how far each one reaches to the left, right, below and above the line of sight. Metal projects them through a narrower camera at the same eye position, so the player can turn their head and the two tracking shots can follow the swimmer. They cannot step aside: the ladders and the window frames would slide wrongly against the pool. `PoolShot.room` stops the view at the edge of the panorama on every screen. The ends of the gallery stay outside it, since Elin would be standing there. So does the deep number at the first sight of the pool. The remaining views are 2280 × 1140 and fixed.

`Hall.metal` adds the condensation and hand and the paper cup. `Water.metal` replaces the rendered water in every view of the pool and draws the red cap swimmer. `Desk.metal` draws the attendant. Elin uses her kitchen mesh and facial curves. Her hand and the cup share the grip trajectory. If changing the rim or reach, check the sip in both Metal files. The same hall reflections are printed into each English line, with a stronger right channel and a longer reflection for the call across the gallery.

`radio.py` uses Elin’s hand and the phone from [Before the splash](../Splash/insert.py). `Radio.json` locates the screen. The waveform uses the 30 Hz audio levels in `Lines.json`. The timing, captions, transcript and replay all use the same six clips in `PoolSequence.interview`.

The two new voices are fictional. `pack.py` compresses the radio dialogue and sends it through a narrow speaker response with two midrange peaks and soft saturation. A 1.1 ms reflection from the wooden ledge and a diffuse stereo return put the phone in the hall. Elin’s live voice keeps its full range. The ambience drops during playback. Use the same mix on headphones and speakers.

## Water

The water in the backgrounds is only there for the light it throws on the hall. In the game it is calculated.

- `PoolWater.swift` runs the waves in lane one sixty times a second on a grid of 2 cm cells. The grid covers ten metres of the lane and follows the swimmer. Her head, trunk and limbs push the water aside, the pool walls send waves back and the lane rope damps them. Hands and feet that break the surface leave foam, bubbles and broken water. After a cut the last 3.4 seconds are calculated before the first frame, so that she already has a wake. Keep such cuts dark.
- `Water.metal` refracts the tiled floor, the walls, the lane marking and the swimmer through that surface, and reflects the hall and the parts of her above it. The other lanes only have the small ripples of a pool at rest.
- `water.py` makes what each camera needs from the set in `hall.py`: `<View>Water.png` with the open water and what stands in front of lane one, `<View>Mirror.jpg` with the hall as the water sees it, and `Tone.png` with the film response of the backgrounds. Run it after `hall.py` whenever a camera, the set or the light has changed. The masks take their size from the panoramas.

If changing the swimmer's height in the water, look at her cap from both windows. It should stay red and break the surface.

## Swimmer

`swim.py` retargets the [CMU 125_06 freestyle recording](https://motion-database.humanoids.kit.edu/details/motions/1145/?listpage=148) to the adult swimmer and suit from the pier cast. The opening pose, push, glide, breathing turns and open turns at the walls are authored here. The two 22-second lengths face opposite ways and meet at the same pose. The swimmer loops while the player looks around. Following the red cap begins at lap second 19.2 as she approaches the blocks. Carry her clock through the four gallery views and into the shot where Elin clears the glass. She keeps swimming in the window that Elin walks away from until the picture is dark.

The cap and goggles follow the head joint. `Impacts.json` contains the XY position, time and strength of each surface entry. The spray and the sounds of the opening crawl and the return length use those same events. Run `swim.py` before `sound.py` after changing the movement.

Use the [same BVH conversion and acknowledgement as the beach](../Opening/README.md#motion-capture).

> The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

## The attendant

Patrik, 38, is made for this one shot. He is seen from two metres, so he has his own mesh, hair and clothes. He is built from the same CC0 body as [the cast](../Cast/cast.py) and with its tailoring. He looks at the queue behind you, eyes first, then the head and a little of the shoulders. Then he answers.

- `attendant.py` runs in Blender. `figure` makes face, arms and expressions, `bind` lays each finger on the counter, `groom` grows hair, brows and beard, `dress` lets the shirt fall on him and `sew` adds the hems, the placket, the buttons and the badge. `probe` and `light` bake the light of the hall onto every point of him: as he looks at you, as he looks at the queue, and with his mouth open and his lids closed. `plate` renders `Desk.jpg` once more with his shadow and his reflection in the varnish, but without him. Run it after every new `Desk.jpg` from `hall.py`.
- `desk.py` needs no Blender. `act` settles the CMU recording 18_08 with both hands on the counter and sets eyes, lids and breathing. `lips` finds the sounds of his line in `desk.m4a`. `paint` makes his skin and `pack` writes `Attendant.bin`, `.json` and `.jpg`.
- `PoolAttendant.swift` plays the act. Its clock is tied to the end of Elin's question, and the mouth to the start of his line. A player who waits sees him stand and breathe.

The badge is a plate of its own. The cloth lies flat beneath it and turns with the same joints. Its shadow on the shirt is in the baked light, so run `light` again after moving it. If you change the counter, the screen or the card reader in `hall.py`, change the boxes at the end of `Desk.metal` too. They hide what is behind them. Give them the same rounding, or a strip of wall shows between him and the edge. His shirt continues well below the counter.

## Regenerating the scene

The runtime assets are in `Sources/Kitchen/Stage/Pool`. The paper's photograph goes in `Stage/Depth/Entrance.jpg`. To regenerate them, use Blender with Cycles and the local [dialogue environment](../Morning/README.md) with PocketSphinx available in the environment or at `work/alignment`. The Blender script uses Arial, Arial Bold and Bradley Hand Bold from the macOS supplemental fonts. The swimmer uses NumPy, SciPy and the local rig files from [the cast build](../Cast/cast.py). Run from the repository root.

```sh
mkdir -p work/pool work/mocap/cmu
curl -fsSL https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/125/125_06.bvh \
  -o work/mocap/cmu/125_06.bvh
python Tools/Pool/swim.py
SAMPLES=21 blender -b --factory-startup --python-exit-code 1 --python Tools/Pool/hall.py
blender -b --factory-startup --python-exit-code 1 --python Tools/Pool/water.py
SAMPLES=28 blender -b --factory-startup --python-exit-code 1 --python Tools/Pool/radio.py
python Tools/Pool/voices.py design
python Tools/Pool/voices.py takes
python Tools/Pool/voices.py check
python Tools/Pool/pack.py
python Tools/Pool/sound.py
attendant() { blender -b --factory-startup --python-exit-code 1 --python Tools/Pool/attendant.py -- "$@"; }
attendant figure
python Tools/Pool/desk.py act lips
attendant bind groom dress sew probe light plate
python Tools/Pool/desk.py paint pack
```

Set `WIDTH=840 SAMPLES=5 SHOTS="Near Far"` for draft renders under `work/pool`. Audition newly generated takes before changing the selections in `voices.py`. The checker can write the spoken depths and the length as digits.

## Walkthrough

The Mac preview sends actions to the live scene. The default route compares the doors, offers coffee, locates the blocks first, waits for the wipe, visits the desk and shares the thought. Add `--alternate` to **both** preview invocations to take the coin, read the deep number before pointing out the blocks, replay the interview, skip reception and mention the belt.

```sh
swift test -c release
swift build -c release
mkdir -p work/pool
export WIDTH=1344 HEIGHT=624
.build/release/KitchenPreview --pool --score >work/pool/visit
length=$(python Tools/Morning/mix.py work/pool/visit)
.build/release/KitchenPreview --pool --frames --length "$length" |
  ffmpeg -y -v error -f rawvideo -pix_fmt bgra -s 1344x624 -r 30 -i pipe:0 \
    -i work/pool/visit.wav -map 0:v -map 1:a -c:a aac -b:a 192k \
    -vf scale=out_color_matrix=bt709 -pix_fmt yuv420p -colorspace bt709 \
    -color_primaries bt709 -color_trc bt709 -c:v libx264 -preset fast -crf 18 \
    -movflags +faststart work/pool/visit.mp4
```

Use `ScreenTests/testPool` and `ScreenTests/testPoolFromMenuAndChapterBreak` in the iOS app scheme for a muted walkthrough, a relaunch and the two entry points.
