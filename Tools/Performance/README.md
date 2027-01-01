# Frame measurements

The iOS build has an opt-in measurement path. A normal launch retains the interactive 30 FPS game. To repeat a run, install a Release build from this checkout on the test phone. Find its identifier with `xcrun devicectl list devices`, then run the following from the repository root with the phone unlocked.

```sh
bash Tools/Performance/capture.sh "$DEVICE" native
bash Tools/Performance/capture.sh "$DEVICE" paced pier
bash Tools/Performance/capture.sh "$DEVICE" paced shallows
bash Tools/Performance/capture.sh "$DEVICE" paced evening
bash Tools/Performance/capture.sh "$DEVICE" paced boathouses
bash Tools/Performance/capture.sh "$DEVICE" paced closing
bash Tools/Performance/capture.sh "$DEVICE" paced asking
```

The first line measures the kitchen, the second the pier, the third the man in the shirt, the fourth the evening after it, the fifth the boathouses, the sixth the last thing in the kiosk and the seventh the calls from the wall. Those five runs play their whole scene by themselves, in three to four minutes. The pier run needs no hands: it walks to the end, lines up the picture, films the 14 seconds and stops at the review. It makes no sound and leaves the saved film alone.

Each of them relaunches Nematomorpha on the specified device. The kitchen test plays the normal audio track at zero app volume, inspects the hand from 22.7 to 27 s, waits about a second at the choice, then takes the spoken question. Keep the scene in the foreground. Timing starts with playback and excludes the initial menu and shader compilation. The app writes a JSON report after the last display callbacks arrive. The script copies that report to `work/perf/` and prints a summary. Verify that its run, resolution, status and build match the intended test. A background interruption invalidates the run.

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

Measured on 24 and 25 December 2026 at 2622 × 1206 with 4× MSAA. The splash is 10.9–12 s of the take.

| Run | Build | GPU median | GPU P95 | Heaviest splash frame | Late frames (≥ 50 ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 7 | 12.4 ms | 17.3 ms | 17.7 ms | 119 of 929 |
| Paced | 9 | 12.4 ms | 17.5 ms | 18.4 ms | 3 of 929 |
| Paced, sounds on their own queue | 14 | 14.0 ms | 32 ms | 41.5 ms | 0 of 933 |
| Paced, rebuilt beach | 22 | 14.3 ms | 32.2 ms | 43.3 ms | 1 of 933 |
| Paced, all-round shore and sky | 24 | 14.2 ms | 32.2 ms | 41.3 ms | 1 of 933 |
| Paced, with the people of the next scene loaded | 28 | 14.2 ms | 32.2 ms | 43.9 ms | 0 of 933 |
| Paced, with five of them on the beach | 29 | 15.9 ms | 32.2 ms | 36.8 ms | 0 of 933 |

Without pacing the picture alternated between 16.7 and 50 ms while the player walked. The pier therefore always holds a frame for at least 1/30 s, except in the native run. `Cadence.swift` also sees to it that there is time to spare, as described under the evening below.

The three late frames in build 9 came from the buttons that start a sound. Starting an `AVAudioPlayer` took 25 to 140 ms on the main thread, which also draws the picture. `Sounds.swift` now owns the players on a queue of its own, and the picture reads a copy of their clock. Five paced runs since then, builds 12 to 14, had no late frame.

The GPU times rose from build 12 on, but the drawing did not change. Now that no frame is late, the phone lowers its GPU speed about a second into the take until each frame just fits. At 60 frames a second the same pictures take 12.6 ms. Judge the cost of a new effect with the `60` run.

The rebuilt beach has more than four times as many triangles. In `60` runs made the same day, its median GPU time compares with the last build before it like this. Build 24 adds the all-round shore and sky and fuller treetops. Build 29, measured a day later, adds the people on the beach:

| Part of the take | Before (16) | Rebuilt beach (22) | All-round shore (24) | People (29) |
| --- | ---: | ---: | ---: | ---: |
| Walking on the pier | 12.0 ms | 12.2 ms | 12.1 ms | 12.0 ms |
| Kiosk and hatch | 12.6 ms | 14.6 ms | 14.8 ms | 16.9 ms |
| Jump | 15.1 ms | 14.7 ms | 15.1 ms | 17.8 ms |
| Splash | 26.9 ms | 31.3 ms | 32.6 ms | 35.3 ms |
| Surfacing | 28.5 ms | 31.4 ms | 33.0 ms | 35.4 ms |

The one late frame in builds 22 and 24 was the third picture after the start. Builds 21 and 23, the same scenes a few corrections earlier, had none.

A sound joins the picture where the picture has got to. The report lists how long each one took to start. It also shows how long after its sound each moment of the take reached the screen: 1 ms at the median in both runs of build 14. That delay follows the phone's display queue, which held a frame for 34 to 68 ms in different runs, so expect up to about 20 ms either way. Since build 41 the beach scenes settle at 51 ms or more.

## The man in the shirt on iPhone 16 Pro

Measured on 24 and 25 December 2026 at 2622 × 1206 with 4× MSAA. `Tools/Shallows/README.md` describes the stretches.

| Paced run | Build | Frames a second | GPU median | GPU P95 | Late frames (≥ 50 ms) | Hottest state |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| First version | 26 | 29.995 | 31.6 ms | 32.3 ms | 0 of 4705 | fair |
| Cheaper people | 28 | 29.995 | 31.6 ms | 32.4 ms | 1 of 4704 | nominal |
| With the longer wait | 29 | 29.99 | 31.6 ms | 32.4 ms | 0 of 5477 | fair |

As on the pier, the phone lowers its GPU speed until each frame just fits, so these times say little about the cost. The `60` runs made straight after them show it better:

| Stretch | Build 26, FPS | GPU median | Build 28, FPS | GPU median |
| --- | ---: | ---: | ---: | ---: |
| `wade` | 53.7 | 20.1 ms | 56.6 | 20.0 ms |
| `listen` | 33.3 | 57.4 ms | 42.0 | 37.5 ms |
| `under` | 30.6 | 61.5 ms | 37.1 | 48.5 ms |
| `alarm` | 31.7 | 58.6 ms | 37.7 | 47.3 ms |
| `point` | 31.0 | 59.6 ms | 36.9 | 48.7 ms |
| `cross` | 29.8 | 62.4 ms | 35.5 | 51.3 ms |
| `search` | 42.0 | 40.2 ms | 46.6 | 35.7 ms |
| `found` | 30.5 | 59.8 ms | 35.4 | 50.2 ms |
| `sand` | 36.5 | 49.7 ms | 40.7 | 42.9 ms |
| `crews` | 29.1 | 64.5 ms | 33.6 | 54.7 ms |

Two frames are in the works at once here, so a GPU time can be longer than the interval between pictures. Build 26 started its run a little warmer and turned serious during `listen`, build 28 only during `crews`. Part of the difference is therefore heat, which is itself a result of the cost.

In build 28 everybody clear of the water is drawn without leaving out any pixel, and whoever stands in the lake is cut in two at the surface. The GPU can then skip the layers nobody sees. On the Mac this saves between 11 and 21 percent of the GPU time from the end of `wade` on. Do not cull back faces to save more. The skin is open under the clothes and the mirror image is cut open at the surface, so the far side of a body does show in places.

In Low Power Mode the scene does not keep up. Build 27, whose people were drawn much as in build 28, delivered 23.6 frames a second there. The report states the mode as `lowPowerAtStart` and `lowPowerAtEnd`.

## The evening on iPhone 16 Pro

Measured on 31 December 2026 at 2622 × 1206 with 4× MSAA. An uneven frame stays more than 2 ms longer or shorter than 33.3 ms.

| Paced run | Build | Draw to display, median | Uneven frames | Late frames (≥ 50 ms) |
| --- | ---: | ---: | ---: | ---: |
| Held for 1/30 s | 31 | 51 ms | 0 of 5243 | 0 |
| The same | 32 | 38 ms | 490 of 5243 | 0 |
| The same | 32 | 67 ms | 0 of 5243 | 0 |
| With time to spare | 41 | 51 ms | 2 of 5244 | 1 |
| The same | 41 | 51 ms | 3 of 5245 | 1 |
| The same | 41 | 51 ms | 3 of 5245 | 1 |
| The same | 41 | 51 ms | 2 of 5244 | 1 |
| With finer people | 44 | 51 ms | 0 of 5243 | 0 |
| The same | 44 | 51 ms | 0 of 5243 | 0 |

The phone keeps to the delay that a scene happens to start with. Short hiccups do not change it. A start at 51 or 67 ms is even throughout. A start at 34 ms is not, because the GPU slows down until a frame takes nearly the whole interval, and any frame that takes a little longer misses its refresh.

`Cadence.swift` therefore looks at when each frame really reached the screen. If that was less than 40 ms after it was begun, the next frame waits 1/60 s longer, once, and all that follow come 51 ms after they were drawn. All four runs of build 41 started at 34 ms. The uneven frames in the table are that start and its correction, within the first tenth of a second. There were none after it. Both runs of build 44, with the finer versions of Sara, the officer, Johan and Anders, started at 51 ms.

When the phone cannot keep up, the delay is far longer than 40 ms and nothing is added. Two pier runs with four times the pixels, one with the correction and one without, never came below it.

Do not ask for a fixed time with `present(_:atTime:)` instead. The phone then seems to wait for its next refresh at the rate it has chosen: a frame wanted after 45 ms came after 67. The delay also jumped by 8 ms whenever something else on the screen moved.

## The boathouses on iPhone 16 Pro

Measured on 31 December 2026 with build 44 at 2622 × 1206 with 4× MSAA. `Tools/Boathouses/README.md` describes the stretches. The run looks at everything and takes 194 s.

| Run | Frames a second | GPU median | GPU P95 | Late frames (≥ 50 ms) | Draw to display, median | Hottest state |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Paced | 29.99 | 31.5 ms | 32.4 ms | 1 of 5807 | 51 ms | nominal |

The one late frame is the correction of the start, as described under the evening. Nothing else was uneven. The `60` run came after seven others and began at fair, so it shows what is left on a hot phone:

| Stretch | Frames a second | Thermal state |
| --- | ---: | --- |
| `arrive` | 47.3 | fair |
| `shore` | 59.9 | serious |
| `gap` | 45.4 | serious |
| `doors` | 40.5 | serious |
| `free` | 44.8 | serious |
| `inside` | 51.8 | serious |
| `haul` | 46.2 | serious |
| `verge` | 38.3 | serious |
| `paper` | 37.1 | serious |
| `again` | 40.2 | serious |

While the newspaper covered the picture in that run, frames queued up for more than 200 ms, and putting it away left a gap of 404 ms. That comes from asking for more than the phone can draw. The paced run has neither.

## The kiosk on Monday on iPhone 16 Pro

Measured on 1 January 2027 at 2622 × 1206 with 4× MSAA. `closing` is "The last thing in the kiosk" and `asking` is "Something to ask them", played the way that begins with Sara's message. Both look at everything. An uneven frame stays more than 2 ms longer or shorter than 33.3 ms.

| Paced run | Build | GPU median | GPU P95 | Uneven frames | Late frames (≥ 50 ms) | Draw to display, median | Hottest state |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `closing` | 46 | 31.6 ms | 32.7 ms | 0 of 5569 | 0 | 51 ms | nominal |
| `asking` | 46 | 31.6 ms | 36.3 ms | 25 of 5186 | 0 | 68 ms | nominal |
| `asking`, pages drawn ahead | 47 | 31.7 ms | 32.4 ms | 16 of 5188 | 0 | 51 ms | fair |

In build 46 the picture waited each time the screen of Elin's phone changed. Drawing its page took 10 to 14 ms on the main thread, once a second during a call and five or six times a second while Sara's message played. `PhonePages.swift` now draws them on a queue of its own, one step ahead. Preparing a frame took more than 5 ms 117 times before and once after.

The uneven frames that are left come 67.4 s into `calls`, in both runs. There the view turns from the open lake, which is cheap, down to the stone and the player's own sleeve, which cost three times as much. The GPU has slowed down for the lake and needs a second and a half to catch up. Until then a frame stays about 4 ms too long.

With build 46 the `60` run reached 60 frames a second on the way to the wall and 35 to 46 beside Elin, with the phone at serious for most of it. The ways that begin with Maj's pictures or her tin have not been measured on the phone. On the computer their heaviest pictures cost less than those on the wall:

```sh
WIDTH=2622 HEIGHT=1206 .build/release/KitchenPreview --asking --lead tin --bare --cost --still tin%d.png 50,60,75,90
```

## The kitchen on iPhone 16 Pro

Since build 11 the kitchen holds its frames for 1/30 s as well, and since build 44 `Cadence.swift` corrects its start like that of the beach scenes. The first three runs were made on 24 December 2026, those of build 44 on 31 December, all at 2622 × 1206 with 4× MSAA.

| Run | Build | GPU P95 | Close-up GPU P95 | Late frames (≥ 50 ms) | Draw to display, median | P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 8 | 30.5 ms | 30.8 ms | 205 of 1484 | 30.0 ms | 34.2 ms |
| Paced | 11 | 30.5 ms | 30.9 ms | 2 of 1483 | 34.2 ms | 34.2 ms |
| Paced, sounds on their own queue | 13 | 30.5 ms | 30.8 ms | 0 of 1484 | 34.2 ms | 34.2 ms |
| Start corrected | 44 | 30.7 ms | 31.1 ms | 2 of 1482 | 67.4 ms | 67.6 ms |
| The same | 44 | 30.8 ms | 31.1 ms | 1 of 1482 | 50.8 ms | 50.9 ms |
| The same | 44 | 30.7 ms | 31.1 ms | 1 of 1484 | 50.8 ms | 50.9 ms |
| The same | 44 | 30.8 ms | 31.1 ms | 1 of 1483 | 50.8 ms | 50.9 ms |

In build 11 pacing cost about 4 ms of delay at the median and nothing at P95. The two late frames in build 11 came at the dialogue choice, where the room sound starts. They are gone now that it starts away from the main thread. The scene waits for the speech to be running. Its picture followed 34 ms after the sound up to build 13 and follows 51 ms after it in build 44.

All four runs of build 44 started at 34 ms and were corrected with their second picture, which is their one late frame. In one of them a picture was drawn 17 ms late in the second ten seconds, and the delay stayed at 67 ms from then on. Nothing else was uneven.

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
