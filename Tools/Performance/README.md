# Frame measurements

The iOS build has an opt-in measurement path. A normal launch retains the interactive 30 FPS game. To repeat a run, install a Release build from this checkout on the test phone. Find its identifier with `xcrun devicectl list devices`, then run the following from the repository root with the phone unlocked.

```sh
bash Tools/Performance/capture.sh "$DEVICE" native
bash Tools/Performance/capture.sh "$DEVICE" paced pier
```

The first line measures the kitchen, the second the pier. The pier run needs no hands: it walks to the end, lines up the picture, films the 14 seconds and stops at the review. It makes no sound and leaves the saved film alone.

Either one relaunches Nematomorpha on the specified device. The kitchen test plays the normal audio track at zero app volume, inspects the hand from 22.7 to 27 s, waits about a second at the choice, then takes the spoken question. Keep the scene in the foreground. Timing starts with playback and excludes the initial menu and shader compilation. The app writes a JSON report after the last display callbacks arrive. The script copies that report to `work/perf/` and prints a summary. Verify that its run, resolution, status and build match the intended test. A background interruption invalidates the run.

| Argument | Target FPS | Linear scale | Purpose |
| --- | ---: | ---: | --- |
| native | 30 | 1 | Present every frame as soon as it is ready |
| 60 | 60 | 1 | Check how much additional throughput the phone can deliver |
| 150 | 30 | 1.5 | Stress pixel shading with 2.25 times the pixels |
| 200 | 30 | 2 | Stress pixel shading with four times the pixels |
| warm | 30 | 1 | Repeat the baseline after other runs |
| paced | 30 | 1 | Hold every frame for at least 1/30 s, as a normal launch does |

`FrameTrace.swift` records per-frame drawable size, scene position, hand focus, thermal state, draw entry, drawable acquisition, CPU submission, Metal GPU start and end, and presentation. The renderer never waits on these callbacks. Low Power Mode is sampled at the beginning and end. The tools use the Python standard library.

```sh
python3 Tools/Performance/analyze.py work/perf/kitchen-native-*.json
python3 Tools/Performance/export.py work/perf/frames.csv work/perf/kitchen-native-*.json
```

FPS is the reciprocal of the mean interval between valid presentation timestamps. A zero timestamp contributes no interval. Section summaries assign the interval to the later frame. The hand section includes transitions with more than 2% focus. The face close-up covers dialogue seconds 41.5 to 45. CPU timing runs from drawable acquisition through command submission, including the audio handoff. Draw-to-ready time includes scheduling and queueing. It can overlap the previous frame. Draw-to-display time excludes input handling before the draw callback.

## The pier on iPhone 16 Pro

Measured on 24 December 2026 at 2622 × 1206 with 4× MSAA. The splash is 10.9–12 s of the take.

| Run | Build | GPU median | GPU P95 | Heaviest splash frame | Late frames (≥ 50 ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 7 | 12.4 ms | 17.3 ms | 17.7 ms | 119 of 929 |
| Paced | 9 | 12.4 ms | 17.5 ms | 18.4 ms | 3 of 929 |
| Paced, sounds on their own queue | 14 | 14.0 ms | 32 ms | 41.5 ms | 0 of 933 |
| Paced, rebuilt beach | 22 | 14.3 ms | 32.2 ms | 43.3 ms | 1 of 933 |
| Paced, all-round shore and sky | 24 | 14.2 ms | 32.2 ms | 41.3 ms | 1 of 933 |

Without pacing the picture alternated between 16.7 and 50 ms while the player walked. The pier therefore always holds a frame for at least 1/30 s, except in the native run.

The three late frames in build 9 came from the buttons that start a sound. Starting an `AVAudioPlayer` took 25 to 140 ms on the main thread, which also draws the picture. `Sounds.swift` now owns the players on a queue of its own, and the picture reads a copy of their clock. Five paced runs since then, builds 12 to 14, had no late frame.

The GPU times rose from build 12 on, but the drawing did not change. Now that no frame is late, the phone lowers its GPU speed about a second into the take until each frame just fits. At 60 frames a second the same pictures take 12.6 ms. Judge the cost of a new effect with the `60` run.

The rebuilt beach has more than four times as many triangles. In `60` runs made the same day, its median GPU time compares with the last build before it like this. Build 24 adds the all-round shore and sky and fuller treetops:

| Part of the take | Before (16) | Rebuilt beach (22) | All-round shore (24) |
| --- | ---: | ---: | ---: |
| Walking on the pier | 12.0 ms | 12.2 ms | 12.1 ms |
| Kiosk and hatch | 12.6 ms | 14.6 ms | 14.8 ms |
| Jump | 15.1 ms | 14.7 ms | 15.1 ms |
| Splash | 26.9 ms | 31.3 ms | 32.6 ms |
| Surfacing | 28.5 ms | 31.4 ms | 33.0 ms |

The one late frame in builds 22 and 24 was the third picture after the start. Builds 21 and 23, the same scenes a few corrections earlier, had none.

A sound joins the picture where the picture has got to. The report lists how long each one took to start. It also shows how long after its sound each moment of the take reached the screen: 1 ms at the median in both runs of build 14. That delay follows the phone's display queue, which held a frame for 34 to 68 ms in different runs, so expect up to about 20 ms either way.

## The kitchen on iPhone 16 Pro

Since build 11 the kitchen holds its frames the same way. The three runs were made on 24 December 2026 at 2622 × 1206 with 4× MSAA.

| Run | Build | GPU P95 | Close-up GPU P95 | Late frames (≥ 50 ms) | Draw to display, median | P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 8 | 30.5 ms | 30.8 ms | 205 of 1484 | 30.0 ms | 34.2 ms |
| Paced | 11 | 30.5 ms | 30.9 ms | 2 of 1483 | 34.2 ms | 34.2 ms |
| Paced, sounds on their own queue | 13 | 30.5 ms | 30.8 ms | 0 of 1484 | 34.2 ms | 34.2 ms |

Pacing costs about 4 ms of delay at the median and nothing at P95. The two late frames in build 11 came at the dialogue choice, where the room sound starts. They are gone now that it starts away from the main thread. The scene waits for the speech to be running, and its picture follows 34 ms after the sound.

### Earlier runs

Build 4 on the A18 Pro used 2622 × 1206 native drawables and 4× MSAA. Each of the four collected runs took about 49.5 s. The reported thermal state stayed fair, with Low Power Mode off.

| Run | Delivered FPS | GPU P95 | Close-up GPU P95 | Display interval P95 | Gaps ≥ 50 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 29.95 | 30.55 ms | 30.88 ms | 50.01 ms | 205 |
| 60 | 59.83 | 15.58 ms | 15.74 ms | 16.67 ms | 2 |
| 150 | 29.93 | 32.60 ms | 33.05 ms | 50.01 ms | 88 |
| Paced | 29.94 | 30.44 ms | 30.79 ms | 33.34 ms | 1 |

GPU times changed with the requested rate. At native 30 FPS the close-up left 2.45 ms of the 33.33 ms GPU budget at P95. Draw entry through GPU completion took 32.19 ms at P95. Start by measuring one extra face effect costing around 1 ms. The higher-throughput test suggests additional capacity under demand. Recheck thermal state and display pacing on a longer loop before spending that margin.

The pacing experiment in build 4 increased P95 draw-to-display time from 34.21 to 50.87 ms. Build 11 did not repeat that increase. All four runs had their longest gap when the dialogue choice appeared at 34.87 s. The native run spent 85.58 ms between drawable acquisition and command submission on that frame. Preparing the loop early did not eliminate this delay. Timing each operation in the transition would help isolate its cause.
