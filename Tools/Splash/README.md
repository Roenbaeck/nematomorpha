# Chapter One · Before the splash

The sequence follows [The painted sun](../Morning/README.md). It uses the original [fourteen-second recording](../Review/README.md) at 30 frames per second. The player can replay Maj’s words but never hears Tomas in the film. The siblings can only draw a conclusion about the order of events, conditional on what Maj remembers.

## Playing and saving

* Launch with `--splash` to go straight to the scene. The normal route comes from **Go on** in scene 5. The opening menu can resume an unfinished comparison.
* The morning choice determines where the conversation happens. With no previous save, a direct start uses the wall and frame 315. On the Mac or in the simulator, `--splash-home`, `--splash-known` and `--splash-frame=345` can set up the other route, the earlier discovery or an awkward still. **Start again** clears the scene 6 checkpoint.
* `SplashProgress` keeps the original film reference, the morning choices, the comparison frame, the player's reply and the outgoing still separately. The family message exists only in this save. Older morning saves that record the discovery without an exact frame can show the rise at frame 151.
* The answer is the rising or raised panel and Elin on the pier, in either order. The rise starts at frame 120. The last grounded frame is 303. Elin takes off 10.12 seconds into the animation. Frames 304–327 count as airborne for Mum.
* Taps use normalized coordinates in the archived image. The original skeleton and lens locate Elin, including both hands and feet. Both magnified views sample one decoded frame. Moving the filmstrip clears the marks. Replay starts at 3.40 seconds and ends just after the splash at 12.32 seconds.
* Checkpoints resume at the start of a conversation or replay. Maj’s optional explanation can be stopped at any time. Captions include the knocks, splash and laughter. The filmstrip supports frame stepping, and the picture has named actions for VoiceOver.

## Making the assets

The bundle contains everything needed at runtime. To regenerate it, use the existing Blender setup for [Elin](../../ART.md) and the [morning voices](../Morning/README.md). The handoff needs the original CC0 body at `work/base_body.glb`, the hand axes from `work/opening/Rig.json` and the archived movie. The articulation pass uses PocketSphinx from the voice environment or `work/alignment`. Run from the repository root.

```sh
SATURDAY=1 SAMPLES=40 blender -b --factory-startup --python-exit-code 1 --python Tools/Blender/kitchen.py
blender -b --factory-startup --python-exit-code 1 --python Tools/Splash/wall.py
METAL=1 SAMPLES=20 bash Tools/Splash/insert.sh
python Tools/Splash/voices.py takes
python Tools/Splash/voices.py check
python Tools/Splash/pack.py
```

* The daylight kitchen uses the existing actor with new lip curves and independent gaze, posture and lighting. The 78-frame handoff is a Blender insert. Both hands follow the phone only while they are touching it. Omit `METAL=1` for CPU rendering.
* On the wall, the existing cast, water, shadows and Elin's movements run in Metal. The handset uses her existing grip and a replacement glass surface. It samples the same movie that the player inspected. The evening phone retains its messages.
* Dialogue uses the same local English voices. The laugh comes from the same take as the line that follows. Half-speed playback preserves pitch and keeps the two metal knocks in time with the image.

## Capturing a walkthrough

```sh
swift build -c release
mkdir -p work/splash
.build/release/KitchenPreview --splash --still work/splash/wall%d.png 4,40,52,79,96
.build/release/KitchenPreview --splash --home --uncertain --score > work/splash/home
python Tools/Morning/mix.py work/splash/home
```

The mixer writes `work/splash/home.wav` and prints the length in seconds. Use that length with `--frames --length` and the same route flags. The output is raw BGRA at 30 fps. Set `WIDTH` and `HEIGHT` for the capture. Use `--known` for Maj’s shortcut, `--mum-frame N` to try a specific still, and `--bare` to hide the controls and subtitles.
