# Kitchen frame measurements

The iOS build has an opt-in measurement path. A normal launch retains the interactive 30 FPS game. To repeat a run, install a Release build from this checkout on the test phone. Find its identifier with `xcrun devicectl list devices`, then run the following from the repository root with the phone unlocked.

```sh
bash Tools/Performance/capture.sh "$DEVICE" native
```

This relaunches Nematomorpha on the specified device. The test plays the normal audio track at zero app volume, inspects the hand from 22.7 to 27 s, waits about a second at the choice, then takes the spoken question. Keep the scene in the foreground. Timing starts with playback and excludes the initial menu and shader compilation. The app writes a JSON report after the last display callbacks arrive. The script copies that report to `work/perf/` and prints a summary. Verify that its run, resolution, status and build match the intended test. A background interruption invalidates the run.

| Argument | Target FPS | Linear scale | Purpose |
| --- | ---: | ---: | --- |
| native | 30 | 1 | Unchanged rendering and audio handoff |
| 60 | 60 | 1 | Check how much additional throughput the phone can deliver |
| 150 | 30 | 1.5 | Stress pixel shading with 2.25 times the pixels |
| 200 | 30 | 2 | Stress pixel shading with four times the pixels |
| warm | 30 | 1 | Repeat the baseline after other runs |
| paced | 30 | 1 | Request a minimum display duration of 1/30 s and prepare room audio early |

`FrameTrace.swift` records per-frame drawable size, scene position, hand focus, thermal state, draw entry, drawable acquisition, CPU submission, Metal GPU start and end, and presentation. The renderer never waits on these callbacks. Low Power Mode is sampled at the beginning and end. The tools use the Python standard library.

```sh
python3 Tools/Performance/analyze.py work/perf/native-*.json
python3 Tools/Performance/export.py work/perf/frames.csv work/perf/native-*.json
```

FPS is the reciprocal of the mean interval between valid presentation timestamps. A zero timestamp contributes no interval. Section summaries assign the interval to the later frame. The hand section includes transitions with more than 2% focus. The face close-up covers dialogue seconds 41.5 to 45. CPU timing runs from drawable acquisition through command submission, including the audio handoff. Draw-to-ready time includes scheduling and queueing. It can overlap the previous frame. Draw-to-display time excludes input handling before the draw callback.

## iPhone 16 Pro findings

Build 4 on the A18 Pro used 2622 × 1206 native drawables and 4× MSAA. Each of the four collected runs took about 49.5 s. The reported thermal state stayed fair, with Low Power Mode off.

| Run | Delivered FPS | GPU P95 | Close-up GPU P95 | Display interval P95 | Gaps ≥ 50 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 29.95 | 30.55 ms | 30.88 ms | 50.01 ms | 205 |
| 60 | 59.83 | 15.58 ms | 15.74 ms | 16.67 ms | 2 |
| 150 | 29.93 | 32.60 ms | 33.05 ms | 50.01 ms | 88 |
| Paced | 29.94 | 30.44 ms | 30.79 ms | 33.34 ms | 1 |

GPU times changed with the requested rate. At native 30 FPS the close-up left 2.45 ms of the 33.33 ms GPU budget at P95. Draw entry through GPU completion took 32.19 ms at P95. Start by measuring one extra face effect costing around 1 ms. The higher-throughput test suggests additional capacity under demand. Recheck thermal state and display pacing on a longer loop before spending that margin.

The pacing experiment increased P95 draw-to-display time from 34.21 to 50.87 ms. All four runs had their longest gap when the dialogue choice appeared at 34.87 s. The native run spent 85.58 ms between drawable acquisition and command submission on that frame. Preparing the loop early did not eliminate this delay. Timing each operation in the transition would help isolate its cause.
