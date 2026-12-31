# Behind the kitchen scene

For the scenes on the beach, see [Both feet off the ground](Tools/Opening/README.md), [The man in the shirt](Tools/Shallows/README.md) and [Who else was in the water?](Tools/Evening/README.md). For the forest lake in Chapter Two, see [Round the other side](Tools/Boathouses/README.md).

## Staging

The player sits opposite Elin. A phone lights her chin as they watch her jump. An [overhead shot](Tools/Review/README.md) shows the phone between their two mugs. When the player puts it down, the glow fades and she checks her empty hand. The room goes quiet just after the final line. There is no music under the exchange.

The beach speaker plays Lars Rönnbäck’s original Amiga SoundTracker composition, updated with Suno. The [evening sound notes](Tools/Evening/README.md#the-tune) describe how the stereo recording becomes a sound on the blanket.

The camera uses a 37 mm lens. The kitchen, cups, plants, kettle, cabinetry and light sources are built in Blender. Cycles renders one background with depth of field. Metal draws Elin over this image and moves both through the same virtual framing. The background works for the seated viewpoint. Walking behind the table would need additional views or real-time environment geometry.

The character has a seated mesh with a fitted hoodie, drawstrings, a ponytail and individual wisps. The Blender export bakes local occlusion, expression targets, gaze, hand poses and selected normal deltas. Metal combines these with head, elbow and wrist rotations, material shading, multisampling and the light from the phone. The shader is bundled as source and compiled when the scene opens.

`Sources/Kitchen/Performance.swift` controls timing. It samples eight channels of facial movement at the playback position of the sound file. A dropped frame therefore leaves the next frame in sync. Blinks, finger motion, the release of her grip, gaze and camera moves are staged by hand. The choice holds a live pose with looping ambience. The quiet reply skips two spoken lines.

## Third pass on Elin

The kitchen, camera path, hand inspection, spoken takes and 48.4-second cut match pass two. The final line makes the changes easiest to see.

* **Hairline.** The groom and the skin material share a contour defined in millimetres. Blender traces from the front of the forehead to the seated mesh for each new root. Clusters of short strands turn out of the scalp and blend into the longer locks. The temple wisps and the front edges of the hair strips fade separately.
* **Skin.** Blender smooths normals along connected skin triangles. It stores the difference from the original normal in three bytes packed into the unused hand weight on head vertices. Metal uses that softer normal more heavily in the red channel. It keeps pore detail for the reflections from the window, phone and kitchen light. `SkinDetails.png` carries fine roots, hair density and the lip border. This approximates subsurface scattering at the seated camera distance.
* **Speech.** `Tools/Audio/articulation.py` records sound onsets in hundredths of a second relative to the start of each of Elin's eleven WAV files. An offline PocketSphinx alignment provided initial timings, which were adjusted against the takes. The mix script writes 60 samples per second of jaw opening, lip rounding, sideways pull, closure, lower lip tuck, upper lip lift, tongue position and effort to `Cues.json`. These drive the face, cheeks, teeth and tongue in Metal. Only the curves ship with the game. The aligner is optional for future re-recordings.

For “moving,” compare the lip seal at 42.20 s, the rounded vowel at 42.27 s, contact with the lower lip at 42.40 s and the release at 42.50 s. Elin checks the listener's face as the word ends.

## Second pass on Elin

The second performance uses the same camera, kitchen, music-free mix and choice timings as the first. The face is still animated in the Metal vertex shader. This pass changes the following parts of the scene.

* **Hair.** `Tools/Blender/groom.py` interpolates guide curves from the part to the nape. Wider overlapping strips carry directional highlights. Thin tapered strands break up the hairline, hang beside the ears and respond slightly to her movement.
* **Eyes.** The eyes rotate about separate centres. The iris, tear film, eyelid shadow and reflections from the window and kitchen light have separate shading. Short gaze changes precede her head movements.
* **Skin.** `Tools/Blender/complexion.py` generates pore slopes, pigment, freckles, vascularity, brows and fine creases in unposed face coordinates. `elin.py` bakes three soft visibility factors at the face vertices. Metal approximates skin scattering with different falloff across colour channels.
* **Expression.** The rig adds lip compression, spread, a lowered mouth corner, brow tension and eyelid tightening. The score controls these independently during speech and silence. The head and hand share vertex attribute storage because their movements affect different vertices.

## Compare the renders

Save a copy of the previous export before running `Tools/preview.sh`. With pass two in `work/pass2/Kitchen.mp4` and the new movie in `work/Kitchen.mp4`, run `bash Tools/compare.sh`. You can also specify both files and both labels.

```sh
bash Tools/compare.sh path/to/earlier.mp4 path/to/later.mp4 "Second pass" "Third pass"
```

Both inputs must match the 1,452-frame kitchen cut at 1920 × 1080 and 30 fps. The script writes the synchronized movie, a close-up at frame 1298 and four speech frames from each pass to `work/review/`. Set `REVIEW_DIR` to keep different comparisons separate. The movie places matching crops side by side and plays the later file's soundtrack once. The full standalone exports keep the original widescreen framing.

## Rebuilding the art

Runtime assets live in `Sources/Kitchen/Stage/`. Run the following from the repository root to regenerate them. The Blender scripts were authored with Blender 5.3. The first step downloads twenty-seven pinned data files and verifies their checksums. Existing verified files are reused.

```sh
python3 Tools/Blender/fetch.py
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b -t 6 --factory-startup --python-exit-code 1 -P Tools/Blender/kitchen.py
"$BLENDER" -b -t 6 --factory-startup --python-exit-code 1 -P Tools/Blender/elin.py
```

The first Blender script also saves the editable kitchen in `work/Kitchen.blend`. The second writes the character directly to `Elin.bin` and `Elin.json` with textures. The vertex layout is twelve groups of four 32-bit floats followed by a 32-bit triangle index stream. Read the matching `Mesh` structure in `Kitchen.metal` before changing the exporter. Rebuild the Swift package after changing any art.

The [CharacterCreator asset notes](https://github.com/kblood/CharacterCreator/blob/e41b9b4368fe923ea2d83e4e635b898ce233d815/LICENSE-NOTES.md#generated-files-owner-decision-2026-10-03) cover the CC0 character, ponytail and hoodie data, including textures. The face also uses the [MakeHuman](https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md) base topology and twelve CC0 expression targets from [MPFB](https://github.com/makehumancommunity/mpfb2/tree/30c159e4632ce72a6c0c6ec9650987cf432608cc/src/mpfb/data). The game contains derived data. No Blender add-on is required.

## English recordings

Elin and the older brother are original synthetic voices. The brother is a casting choice for this prototype. The spoken script is in `Tools/Audio/lines.json`. “Braid” replaced “plait” in the recording for clarity. Voice samples, directions, seeds, checksums and model revisions live in `Tools/Audio/voices/` for future sessions.

The production tools use the offline MLX environment from *Unmake My Day* at revision `3129bbf`. The models are Qwen3-TTS-12Hz-1.7B VoiceDesign and Base, both 8-bit MLX versions. VoiceDesign produced the reference takes. The Base model reads new dialogue in those voices. The MLX environment and model cache stay on the production Mac. FFmpeg, NumPy, SoundFile and SciPy are used to mix the lines.

```sh
export UNMAKE="../unmakemyday"
PYTHON="$UNMAKE/.build/voice-audition/venv/bin/python"
"$PYTHON" -B Tools/Audio/perform.py
"$PYTHON" -B Tools/Audio/mix.py
```

Set `UNMAKE` to the location of that checkout if it differs. The first command verifies the saved references and reuses matching performances. Pass a line ID to regenerate only that line after a script edit. The mix pass needs every raw take. It writes the stereo master, waiting loop and cue file. If you replace an Elin take, update its sound onsets in `articulation.py` before mixing. If the duration changes, also revisit the gestures in `Performance.swift` and the timestamps in the comparison tools.

The two room recordings come from the earlier game's CC0 Freesound collection. [SpliceSound](https://freesound.org/people/SpliceSound/sounds/338115/) supplied the refrigerator and [kyles](https://freesound.org/people/kyles/sounds/413852/) supplied the faint exterior sound behind the glass.

## Review on a phone

Check whether the fingertips read as empty, the eyes settle on the player before the last line, the consonants close cleanly, and the compressor stopping is audible on phone speakers. Hair, skin, finger articulation and speech remain approximations. The scene targets 30 frames per second. Measure sustained performance and temperature on hardware before expanding the cast or location.
