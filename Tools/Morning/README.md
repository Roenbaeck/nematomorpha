# The painted sun

[Chapter One, scene 5](../../PLOT.md#5--the-painted-sun) begins with a last conversation in the cottage. The player can take Elin to the beach or ask her to call the other swimmers. Maj is at the kiosk in both versions.

## Playing and resuming

`--morning` opens at the latest checkpoint or before bed. For a look from the bathing place sign, use `--morning-walk` or `--morning-calls`. The muted UI tests use `--morning-test` and an isolated defaults suite. Adding `--keep` preserves it when testing a relaunch.

[Morning.swift](../../Sources/Kitchen/Morning.swift) separates the player's actions and the spoken exchanges from the camera and interface. The landing waits for a tap on the frayed end or the loose fibres. The touch follows the projection after a swipe. A timed button offers the same action. Neither route settles what Elin felt on Friday.

`MorningProgress` stores the plan, whether the player traced the rope, which parts of Maj’s account they heard, the moving frames Maj could identify and whether they picked up the chairs. The Chapter Two lead can be a place, a witness, or neither when the player skips the pier with Elin. Opening the movie leaves the still chosen for Mum intact.

## Picture and sound

* [MorningCamera.swift](../../Sources/Kitchen/MorningCamera.swift) places the player above the white board and below its edge. Metal draws the rope after the surface of the lake, retaining the depth of the wooden beam. The loose fibres move more at their tips.
* [props.py](props.py) adds flowers, a lower landing, bread in a crate, the folded chairs inside the kiosk and the rope. [acting_day.py](acting_day.py) builds the two distant swimmers and the performances for Maj and Elin. Both use the existing beach and cast. Friday’s recording switches back to the original lighting, props and action at 30 frames per second.
* [voices.py](voices.py) uses the English voices from the earlier scenes. Only Elin on the call and Sara on her recording have telephone processing. Each bundled line has its own caption, duration and jaw curve.
* [foley.py](../Opening/foley.py) generates the footsteps, scrape and metal catches for both visits. The two catches fall 205 ms apart. [sound.py](sound.py) places them closer to the listener at the kiosk. The playback at the counter uses the kitchen phone mix.

## Rebuilding

The game uses the checked-in assets under `Sources/Kitchen/Stage/Morning`. For new assets, use the same Blender setup as [the cast](../Cast/) and the Python audio environment from [the evening scene](../Evening/README.md). Run from the repository root with FFmpeg on the path.

```sh
blender -b --factory-startup --python-exit-code 1 --python Tools/Morning/acting_day.py
blender -b --factory-startup --python-exit-code 1 --python Tools/Morning/props.py
python Tools/Morning/sound.py
python Tools/Morning/voices.py takes
python Tools/Morning/voices.py check
python Tools/Morning/voices.py pack
```

## Checking a performance

```sh
swift test -c release
mkdir -p work/morning
.build/release/KitchenPreview --morning --still work/morning/shot-%d.png 3,35,48,57,61,80,95,115,137
.build/release/KitchenPreview --morning --calls --kiosk-first --still work/morning/call-%d.png 29,44,154,168
```

The Mac walkthrough plays at a brisk pace. It waits for the knocks in the recording, scrubs back and shows Maj the panel. Add `--calls`, `--kiosk-first` or `--skip-pier` to both capture commands to change the route. The score is a list of active sounds and gains for every exposure. The mix command prints the required duration in seconds.

```sh
set -o pipefail
preview=.build/release/KitchenPreview
"$preview" --morning --score > work/morning/walk
length=$(python Tools/Morning/mix.py work/morning/walk)
WIDTH=1344 HEIGHT=624 "$preview" --morning --frames --length "$length" |
  ffmpeg -y -v error -f rawvideo -pix_fmt bgra -s 1344x624 -r 30 -i pipe:0 \
    -i work/morning/walk.wav -c:a aac -b:a 192k -pix_fmt yuv420p -c:v libx264 \
    -preset fast -crf 18 -movflags +faststart work/morning/walk.mp4
```
