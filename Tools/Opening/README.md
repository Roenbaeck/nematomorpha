# Both feet off the ground

The opening covers Chapter One, scene 1 at Talluddsbadet. The scene ends with the request to see the chosen picture. The filmstrip is available again from the scene menu. The later drowning and the Saturday investigation remain in PLOT.md.

## Play and capture

Build from the repository root on a Mac with Metal and the Swift 6 toolchain. The game includes the runtime assets. It does not need the voice models, Blender, an internet connection or access to the Photos library.

```sh
swift test -c release
swift build -c release
.build/release/KitchenPreview
.build/release/KitchenPreview --kitchen
```

Open `App/Nematomorpha.xcodeproj` and run the Nematomorpha scheme for the landscape iPhone app. The simulator tests cover the opening and the kitchen. Use a physical phone for performance measurements. The target is 30 fps.

Use FFmpeg for the two 1920 × 1080 captures. The 40-second walkthrough follows scripted taps on the same timeline as the interactive build. The 14-second recording has a separate English caption track.

```sh
bash Tools/Opening/preview.sh
# work/opening/Chapter-One.mp4, Jump.mp4 and Jump.png

.build/release/KitchenPreview --pier --still work/opening/Clue.png 4.9
.build/release/KitchenPreview --pier --family --still work/opening/Childhood.png 10.5
.build/release/KitchenPreview --tour --still work/opening/Phone.png 1.0
```

## Recording and continuity

`PierPlayback.swift` controls the two walks, alignment, recording and review. Elin’s joke and the approval request play outside the family film. Once recorded, the take uses the audio clock while playing and exact frame numbers while scrubbing. The player can keep any of its 420 frames. A local save contains the selected frame and a reference to the complete bundled performance, `talluddsbadet-1`. Replaying it reconstructs the original 3D view, sound and action without encoding video on the device. It is an in-game recording. No message is sent. A new complete take replaces the previous selection.

| Time | Picture and sound |
| --- | --- |
| 0–3 s | Elin reaches for the strap. The painted hatch swings partly down. |
| 4–6 s | The hatch rises. The two catches knock at 5.59 and 5.795 s. Both feet are on the pier. |
| 7–9 s | Elin backs up and takes her run-up. |
| 10–12 s | The camera follows her jump down to the lake. She disappears beneath the splash. |
| 13–14 s | Elin comes up laughing. |

Keep those times and sightlines stable when adding the Saturday review. The family print and thumbnails use the same camera as the take. The zoom gesture changes review magnification only.

## Art and sound

Blender exports a metre-scale pier, a crooked ladder, kiosk, movable serving hatch, beach, vegetation, and a full-body performance. The trees and shrubs are sprays of leaves cut from `Leaves.png`, which `pier.py` draws itself.

Elin uses the same base mesh, face, jaw shape and hair as the kitchen. `swimmer.py` relaxes her fingers, cuts the shirt and shorts from her body on exact planes, and drapes them with Blender’s cloth solver. The drape is cached in `work/opening/`. It then models the goggles, bakes ambient occlusion and binds everything to 27 joints. Childhood proportions, the foreground sibling and the colour of the old print are rendered by the game. The childhood pose is an adaptation of the jump. It could use a separate childhood performance in a later pass.

`motion.py` animates her by hand on the 14-second clock with two-bone inverse kinematics. Feet are planted in world space and roll from heel to toe. Hands take a wrist position, a finger direction and a palm direction. The script reports fast joints and the twist between neighbouring joints. Keep that twist below about 100 degrees, or the sleeves collapse. Her jaw follows the speech envelope, and her smile, blinks and gaze are functions of time in `PierRenderer.swift`.

The Metal renderer draws a sun shadow map, a sharper shadow map that follows Elin, a reflected scene, the world and lake at 4× MSAA, then the lens pass with contact shading and depth of field. The lens pass skips contact shading in the simulator. Skin, eyes and hair share their textures with the kitchen. The splash is a crown of stretched water, fine drops and surface foam. It starts at 10.92 s, when her feet reach the surface, and matches the loudest part of the recorded splash. Below the surface she fades into the colour of the lake.

At 1920 × 1080 on an M1 Pro the pier takes about 4.9 ms of GPU time a frame, against 2.1 ms for the kitchen. It has not been measured on a phone. If it needs to be cheaper, start with the contact shading and the leaves.

To inspect the model, add `--zoom` and `--look` to a still:

```sh
.build/release/KitchenPreview --pier --walk 0 --zoom 3.4 --look 0,0.06 --still work/opening/Face.png 1.0
```

Elin’s three new spoken lines use the existing synthetic English reference and the offline Qwen3-TTS pipeline from Unmake My Day. The water and wind beds are the project author’s recordings from Eye the Isles, `near_shore_water.wav` and `wind_in_trees.wav`. The built-in Sound tool supplied the splash and laugh in `Tools/Opening/Splash.wav`. The board impacts, scraping and catch sounds are synthesized in `sound.py`. There is no music.

## Regenerating the assets

The runtime files are in `Sources/Kitchen/Stage/Pier`. The kitchen character and source files described in ART.md must already be present to rebuild the swimmer. The Blender scripts use Blender’s bundled Python. The audio steps use the same local setup as the kitchen, including SciPy, NumPy, SoundFile, MLX and the retained voice reference. They assume the adjacent games are under `../GitHub/`.

```sh
mkdir -p work/opening
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b -t 6 --factory-startup --python-exit-code 1 -P Tools/Opening/pier.py
"$BLENDER" -b -t 6 --factory-startup --python-exit-code 1 -P Tools/Opening/swimmer.py
"$BLENDER" -b --factory-startup --python-exit-code 1 -P Tools/Opening/motion.py
PY=../GitHub/unmakemyday/.build/voice-audition/venv/bin/python
"$PY" Tools/Opening/voices.py prescription runup approval
"$PY" Tools/Opening/sound.py
swift build -c release
bash Tools/Opening/album.sh
swift build -c release
```

`motion.py` only needs the joint positions that `swimmer.py` leaves in `work/opening/Rig.json`, so timing and poses can change without rebuilding the model.

The Blender pier scene is written to `work/opening/Talluddsbadet.blend`. Add `-- --save` to `swimmer.py` to write her model to `work/opening/Elin.blend`. The model files package the vertices, normals, materials, skin weights and sampled joint matrices used for interactive rendering.

## Image assets

The built-in ImageGen tool generated two static material inputs. All positions are relative to the repository root. The following are the complete generation prompts.

### Sources/Kitchen/Stage/Pier/Lake.png

> Ultra-wide 3:1 photorealistic panoramic background plate for a Swedish lake game, handheld full-frame digital landscape photograph captured from a boat at eye level, exactly horizontal horizon. Look straight toward the far shore across a Swedish freshwater lake, late August at 6:40 pm. Absolutely nothing in the foreground. In the middle distance a beautiful continuous forest of richly textured individual irregular Scots pine crowns, spruce and silver birch catching low amber sunlight from the left in patches with broken cool shadows. Trees go right down to a very thin irregular granite shore with a few bright reeds and boulders. Forest on the left rises medium-high, recedes behind a very gentle rounded headland in the centre showing misty layers of forest in the distance and is taller again on the right, with unique spacing. A couple of tiny traditional falun red Swedish wooden summer cottages with white window frames peep through the trees far to the right. No people, boats, docks or signs. Subdued pale blue summer sky with high, warm ivory scattered cumulus, lovely painterly clouds in a very natural sky. Shoreline at about 65% down, the remaining lower 35% shows rippled blue-green lake with a dark pine reflection. No framing. Realistic documentary photography with exquisite image detail and a soft cinematic quality, nostalgic light but no grading effects, not a sunset, no sun disc. Wide panoramic format, straight verticals, no fisheye, no lettering or graphics.

### Sources/Kitchen/Stage/Pier/Surfaces.png

> A perfectly square seamless PBR albedo texture atlas for a Scandinavian summer game. Pure material scans, extremely realistic high frequency details. Exactly two horizontal areas. The top half of this square image is weathered pine outdoor decking boards, horizontal, greyed light warm honey brown, shot absolutely straight down no perspective. Exactly five full parallel long wooden boards, running precisely left-right across the full width in the top half, without any beveled edges, no screws, no nails, no paint. Organic knots, occasional fine splits near the ends, clearly visible long flowing silver woodgrain, some dark weathering, age and grain contrast across individual weathered plank surfaces. The bottom half is split vertically into two exactly equal squares. The lower left quadrant is a top down high resolution material scan of pale beige coarse beach sand with a few scattered small pebbles, dry pine needles, slight wind streaks, uneven disturbances, no footprints. Lower right quadrant a top down texture scan of forest floor with Scandinavian mossy grass, fallen yellow birch leaves, patchy green ferns, some pine needles and bits of dry brush. All three are orthographic, very sharp photoreal tileable textures with diffuse even overcast lighting, no objects, no cast shadows. No gaps between regions, no text, no lines, no borders. Wood 50%, sand 25%, grass 25%.

