# Elin’s jump at the kitchen table

[Chapter One, scene 4](../../PLOT.md#4--what-stayed-in-her-hand) opens with the news at 22:15. Elin asks to see the take. The saved frame for Mum is read once on entry. If the kitchen is opened directly without a selection, the phone shows frame 315, the airborne frame in the opening walkthrough. Neither path writes to the save.

The phone plays the same 420 frames and sound as the family film. The camera looks straight down between the two mugs and cuts back to Elin for her questions. She watches the screen, checks the player’s face and looks down again.

* At normal speed the film waits for confirmation at frame 336 (11.20 s) and again at 393 (13.10 s). A tap within three frames of a stop settles there. Earlier taps pause freely. There is no penalty for missing a stop.
* The player’s answer covers the held picture. The first 11.9 seconds of the original kitchen performance follow, ending just after “I was looking at you.”
* Elin asks about Maj. The full recording can now play through without the two stops. Switch between the shore and full frame, pan when enlarged, seek, step in either direction or replay from the beginning. No new speech or markers are added to the recording.
* Putting the phone down restores the kitchen master at the same pause. Its finger movement, reply branches and final silence are unchanged. The original uninterrupted performance remains available to the face benchmark and comparison export.

## Rebuilding the assets

Run from the root on the Mac that builds the [opening](../Opening/README.md) and [kitchen](../../ART.md). The game needs only the finished files in `Sources/Kitchen/Stage/Review`.

```sh
swift build -c release
bash Tools/Review/film.sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python Tools/Review/table.py
python Tools/Review/voices.py
python Tools/Review/pack.py
swift test -c release
```

* Rebuild the video after changes to the pier camera, performance, bathers or hatch. The Metal preview renderer prints the take to a 1600 × 900 H.264 movie at 30 Hz. Its filename follows `PierFilm.version`. The app requests exact frames with AVFoundation and keeps only one request outstanding. The outdoor scene can be unloaded. Recheck both stops against the film after a timing change.
* The overhead Blender shot is 420 mm across. The 134.4 mm picture is centred on the glass. SwiftUI rotates the still and the picture together.
* Use the kitchen’s local voice environment for both Python commands. The first uses the two approved synthetic English speakers. The second matches the kitchen reflections, packs the lines and gesture curves, and plays the original `Pier/Take.m4a` through a small phone speaker. Keep the 24 kHz samples aligned. Update the phonetic marks in `pack.py` when replacing a take.
* The iOS screen tests cover both the direct kitchen route and the saved still on a return trip to the pier. The controls work with captions on or off.
