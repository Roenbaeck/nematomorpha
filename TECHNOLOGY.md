# Nematomorpha · Graphics, dialogue and engine choice

**Recommendation for [The Drowning](PLOT.md)**

Build the first playable scene in Swift and Metal, with Blender for assets, animation and lighting. Start a small new project using selected parts of *Unmake My Day*. Keep the engine decision open until we have seen Elin speak at the kitchen table and watched the lake from the end of the pier on an iPhone.

The advantage here is the small number of locations. We can spend time on exactly what the player will see from the pier, the landing and the kitchen chair. The largest uncertainty is whether we can direct a convincing performance at arm's length. **Build the kitchen close-up first.**

## What should look different

**The kitchen.** Elin catches the light from the phone as she turns it to face you. For a moment she looks at her empty fingers instead of at you. Her thumb keeps rubbing the same spot after she stops talking. The refrigerator cuts out. The player should be able to tell what she is thinking before she says “It was moving.”

Give her a new face and hands, independent eyes and eyelids, a jaw, finger joints and facial blend shapes. Animate gaze, breath and fingers as deliberately as the mouth. Use timed mouth poses from the chosen recording as a starting point, then adjust the close-up by hand. Keep the performance editable in Blender. Test the same face in shade on the pier before making the rest of the cast.

**The lake.** Afternoon light catches worn edges of the boards. Dry timber is pale and fibrous. Wet footprints darken it and catch broken reflections. From standing height, reflected sky obscures the place Tomas went under. Step down to the landing the next morning and the glare gives way to brown water, pale sand and a frayed rope. The change in viewing angle is part of the investigation.

Use two baked lighting states for the beach and one for the kitchen. Light moving people with matching probes, local contact shadows and a controlled shadow-casting light. Add texture maps for fine surface detail, roughness and wetness. Spend the most detail on faces, hands, the edge of the pier and anything the player can examine. Keep the distant tree line simple. Save the cover's concentrated amber against deep green for the emergence.

## Reuse map

Paths are relative to each source repository. These references describe a review of the local checkouts. No game code or assets have been imported.

### Unmake My Day · Starting point for the playable scenes

| Source | What to keep | What needs work |
| --- | --- | --- |
| `Tools/Blender/build_scene.py`, `day_lighting.py`, `Sources/UnmakeRender/SceneAsset.swift`, `DayLighting.swift`, `ProbeGrid.swift` | Headless asset export, baked lightmaps, six-direction light probes and matching Blender reference renders. | Extend the export format and shaders for detailed materials. Exclude the moving kiosk hatch from static shadow bakes. |
| `Sources/UnmakeRender/Character.swift`, `Shaders/Unmake.metal`, `Tools/Blender/build_character.py` | GPU skinning, layered gestures, pose transitions and head turns. | The nine checked character manifests share a 21-joint rig. The talk action gestures with the hands and head. There are no independent finger, eye or jaw joints. Add facial animation and hand control for Elin. |
| `Sources/UnmakeRender/WalkMap.swift`, `Tests/UnmakeGameTests/CameraCoverageTests.swift` | Flat-floor navigation in the cottage and tests for sightlines and reachable interactions. | Use explicit walk points for the narrow pier, steps and changes of height. Replace the old fixed camera cuts with first-person looking and controlled transitions. |
| `Sources/UnmakeCore/Conversation.swift`, `Condition.swift`, `SaveGame.swift` | Dialogue unlocked by facts, stable identifiers and save migration tests. | Represent what we saw, what Maj remembers and what we infer separately. Leave out the time loop and its inventory rules. |

The old renderer deliberately targets **640 × 480** and applies a rotoscope finish. Turning off that finish would still leave the old materials, rig and resolution. Retain the useful rendering passes and the Mac snapshot workflow. Give this game a full-screen, variable-resolution 3D view with crisp text and evidence drawn separately.

### Eye the Isles · Looking into the water and hearing the shore

- In `EyeTheIsles/Shaders/VoxelBasic.metal`, study `waterFragment` and `coastalLightPattern`. Adapt the angle-dependent reflections, fading of light with depth, shore refraction guard, small ripples and moving light on the bottom. Replace the ocean breakers with short wind ripples, water disturbed at the swimmers' positions and a local silt cloud.
- The existing water pass discards cameras at or below the surface. The later underwater view needs a separate treatment for visibility, suspended particles and the underside of the surface. Chapter 1 should keep the player above water.
- In `EyeTheIsles/App/SpatialAmbientAudioController.swift` and `Engine/Game/AmbientAudioScene.swift`, keep the separation between stereo background recordings and positioned mono sounds. A broad forest bed, the speaker on the blanket and the two metal catches should remain distinguishable as the player turns. Leave the streamed voxel world and its hardware ray-tracing requirement behind.

### Worldfarther · Reflections and the two visits to the beach

- `Sources/WorldRender/WaterPass.swift` and `Shaders/Water.metal` contain a reflected view of the shore, checks for when it is worth drawing, and wind-driven groups of waves. Its camera is orthographic. Rebuild the projection for a perspective camera in metres. Try a reduced-resolution mirror showing just the pier, people, trees and kiosk. Compare it with a cheaper sky and shoreline reflection on the same camera move.
- Use one reflection solution at a time. A screen-space reflection can lose the kiosk when it leaves the main view. A reflected camera costs an extra view but can retain it. Test that particular turn before choosing.
- `WorldLighting.swift` can set consistent solar directions for the two visits using fixed story dates and a chosen location. `RenderPacing.swift` provides a pattern for lowering work when the phone warms or the player spends time reading. No location services, live weather or map data are needed.

### Fluxel / Corridorium · Performance and image stability

- Adapt `Sources/SpectralCore/CorridorResolution.swift` for gradual resolution changes and thermal recovery. Retune the thresholds on this scene. Use `Sources/SpectralRenderer/GPUProfiler.swift` where counters are available, plus the displayed-frame measurements in `Tools/iOSCorridor/CorridorApp.swift`.
- Use `scripts/motion_quality.py` and `docs/STEADY_IMAGE.md` as references for comparing moving shots. Look for sparkling highlights on water, trails behind hands and strands that vanish as the camera moves. Test a clean image before adding any film grain.
- Keep the spectral light solver out of the initial phone build. The first images to compare against are Blender Cycles renders from matching cameras. Fluxel's light transport experiments are useful if a specific reflection or caustic still looks wrong.

Keep the game independent of sibling checkout paths. When code is adopted, record its source revision and retain the relevant notices. Review audio, textures and models separately from the code that consumes them.

## Spoken dialogue

Reuse *Unmake My Day*'s **offline production process**. Both pinned 8-bit MLX models are present in its local cache. Use Qwen3-TTS 1.7B VoiceDesign to audition a new cast, then Base to generate consistent performances from selected synthetic references. Keep the models on the Mac. Ship the chosen recordings, timing data and subtitles. This work carries over even if we change engines.

1. **Cast Elin across three moments.** Use “They're prescription now”, “I was still holding it” and “I'm still standing there.” Listen for the same person joking, struggling to describe something and feeling relief. Review full exchanges with the sibling's replies and the pauses left in. Try a recorded performance if the quiet lines feel read aloud.
2. **Change how takes are identified.** The current `Tools/Audio/production.py` compiles an inventory from the old Swift campaign and deduplicates by speaker and words. Replace that inventory with a scene and line catalogue. Give each performance a stable ID, language, direction and chosen take. A whispered “Elin?” and a shouted “Elin?” need separate performances. A replay of an actual recording must use the exact same take.
3. **Keep the checks.** Reuse `Tools/Audio/generate_audition.py`, pronunciation overrides, transcript checks, level matching, retakes and reviewed manifests. Keep lossless masters for editing. Compare the existing 24 kHz mono AAC delivery with a higher-quality export on the quiet kitchen scene before choosing a shipping format.
4. **Adapt playback.** `Sources/UnmakeGame/SpeechLibrary.swift` and `SpeechPlayback.swift` already handle current and next clips, interruption, skipping and fallback text. Replace campaign-specific caption handling. Start with this queue for dialogue. Keep spatial sounds and the phone recording on separate channels so pausing one does exactly what the player expects. Use authored cue times for the face, subtitles and story events, including when muted.

**Language matters.** The existing cast file and transcription checks use English. English is among the [Qwen model's listed languages](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base). Swedish is absent. If the intended performance is in Swedish, keep the production and playback tools, audition native speakers or a Swedish-capable model, and replace the English transcription check. Settle that before animating final mouth movements.

## The fourteen-second recording

The family movie is evidence. The best reuse here is the separation of playback from game state in `Sources/UnmakeGame/MemoryReplay.swift`. The current prototype is debug-only, samples actor poses at 12 Hz and keeps them in session memory. It cannot reproduce the hatch, water, sound and background as a saved movie.

Once the player lines up Mum's photograph, the framing settles. Use that constraint to play **one authored clip** inside the viewfinder, made from the same scene, camera and lighting. Show those same frames again in the kitchen. Keep an indexed strip of thumbnails for quick dragging, then resolve the exact frame when the player stops. Save the clip version and chosen frame numbers. Keep the tap regions in video coordinates so zooming or letterboxing cannot change the answer.

Check the handoff from the live view against the first and last frames. Scrub backwards after a reload. The hatch must rise at 4–6 seconds, both knocks must match it, and Elin's feet must still be on the boards. The solution must work without sound. Any later voice that continues after the movie stops belongs to a separate sound in the present scene.

## When to choose an existing engine

**Unity 6 with the Universal Render Pipeline (URP)** is the alternative I would test if directing faces, coordinating several actors or revising shots requires repeatedly changing the native renderer. [Timeline](https://docs.unity3d.com/6000.0/Documentation/Manual/com.unity.timeline.html) and [blend shape animation](https://docs.unity3d.com/6000.0/Documentation/Manual/BlendShapes.html) let us edit performances in the engine. We could retain the Blender source art, offline speech production and authored evidence movie. Expect to reimplement most Swift gameplay, playback integration and custom Metal passes.

Unity's [render pipeline comparison](https://docs.unity3d.com/6000.0/Documentation/Manual/render-pipelines-feature-comparison.html) lists iOS support for URP and excludes HDRP. URP still needs custom work for the lake's planar reflections. Unreal is an option if its production tools become decisive, but [Epic's mobile Lumen documentation](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-lumen-global-illumination-on-mobile-in-unreal-engine) excludes iOS. The lighting plan should work with baked light and probes in any of these engines.

## First decision on hardware

Build a short playable sequence before producing the whole chapter. Use an iPhone 16 Pro as the first quality target and an iPhone 12 Pro Max as a lower-end test if available. These are comparison devices from earlier projects. Minimum hardware is still open.

| Test | What would justify continuing |
| --- | --- |
| Elin at the table, one short exchange | The eyes and fingers tell the story with the sound off. With sound on, the pauses and mouth movements agree. We can replace a take or change a glance without editing renderer code. |
| Walk from pier to landing, then turn away from the kiosk | The player sees sky turn to lakebed naturally. No flashing along the posts, doubled swimmer or abrupt disappearance of the reflection. The frayed rope reads as hair at first glance. |
| Jump, pause, scrub and reload | The same frames solve the puzzle across devices, volume settings and render scales. The text and clip stay sharp when the scene resolution falls. |
| Repeat the sequence for 25–30 minutes | Target a steady 30 fps with a 33.3 ms frame interval. Record late presentations, 95th-percentile GPU time, peak memory and thermal state. Compare the opening and closing minutes. Reduce reflection cost and distant detail before compromising faces or evidence. |

If revising gestures, expressions and camera timing takes too long, try the same kitchen exchange in Unity before expanding the cast. If the face or voice is unconvincing in the offline reference too, fix the asset or performance first.

### What was verified

Reviewed local checkouts of `unmakemyday` (3129bbf), `eyetheisles` (fa9b367), `worldfarther` (b258e37) and `fluxel` (aff8057). Revisions identify the checked-out commits. The review also saw local working-tree files.

- Isolated Swift 6 type-checks for arm64 iOS 18 passed for the speech library, playback and audio session worker together, plus `WalkMap`, `WorldClock` and `CorridorResolution` separately. The speech check supplied a temporary stand-in for SwiftPM's generated bundle accessor.
- On the Mac, the library resolved all 1,146 cues. Apple's audio player opened all 1,155 clips. Both FFmpeg and Apple's `AVAudioFile` decoded the full set. The latter check ran outside the sandbox after a format error inside it. The current manifest lists about 81.4 minutes across twelve voices. The compressed audio files occupy 43.4 MB.
- No new voice was generated, no engine was installed and no Nematomorpha scene was benchmarked. The performance figures above are proposed targets.
