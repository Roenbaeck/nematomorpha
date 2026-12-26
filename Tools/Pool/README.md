# Still Water · Two blue numbers

[Monday morning](../../PLOT.md#1--two-blue-numbers) starts at the bus stop. The opening menu, the Chapter One end card and the `--pool` argument all reach the hall. The new scene uses the same offline voices, local phone interface and Saturday photograph as Chapter One.

## What to check

- Give the red cap a few seconds. She waits for **Go closer**. Try the scene with the sound off. **Where are you?** can be repeated, and the reply points right. Tap Elin or use the button.
- Offer your coffee on one run. On another, open the pocket and tap the brass ten. Neither choice changes what Elin knows.
- Walk past the first number. Return after reading the second. Elin should wipe the missed one if you pause. A wipe leaves the reading up to the player. Tapping the figures again repeats the spoken measurement.
- Look for the ladder twice. **Read article** shows the original copy. You can match the photograph to the pool without learning where the woman was found. Ask at reception on only one run. Compare the two replies at the door.
- Leave the app between windows. The scene menu resumes the saved place. **Start again** resets only Monday. A completed playthrough retains the two readings, coffee choice, visit to the desk and final answer until a new playthrough begins. The next scene has an end card only.

## Camera and sound

`hall.py` builds one 25 m set, including the entrance, gallery, counter, machine and the contents of the pocket. The length runs along X. Water is at Z = 0. Cycles renders ten camera views at 2280 × 1140. The gallery walk cuts between camera positions. `Views.json` carries the cameras and projected tile and ladder positions. The same crop is used for picking and for the Metal pass.

`Hall.metal` adds water motion, the red cap swimmer, the condensation and hand, the counter performance and the paper cup. The swimmer uses an adult head from the pier cast and articulated volumes for the strokes. Reception uses the existing Anders rig and shirt with a new performance. Elin uses her kitchen mesh and facial curves. Her hand and the cup share the grip trajectory. If changing the rim or reach, check the sip in both Metal files. The same hall reflections are printed into each English line, with a stronger right channel and a longer reflection for the call across the gallery.

The runtime assets are in `Sources/Kitchen/Stage/Pool`. To regenerate them, use Blender with Cycles and the local [dialogue environment](../Morning/README.md) with PocketSphinx available in the environment or at `work/alignment`. The Blender script uses Arial and Arial Bold from the macOS supplemental fonts. Run from the repository root.

```sh
mkdir -p work/pool
SAMPLES=21 blender -b --factory-startup --python-exit-code 1 --python Tools/Pool/hall.py
python Tools/Pool/voices.py takes
python Tools/Pool/voices.py check
python Tools/Pool/pack.py
python Tools/Pool/sound.py
```

Set `WIDTH=840 SAMPLES=5 SHOTS="Near Far"` for draft renders under `work/pool`. Audition newly generated takes before changing the selections in `voices.py`. The checker can write the spoken depths and the length as digits.

## Walkthrough

The Mac preview sends actions to the live scene. The default route compares the doors, offers coffee, waits for the wipe, visits the desk and shares the thought. Add `--alternate` to **both** preview invocations to take the coin, read the far number first, skip reception and mention Tomas.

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
