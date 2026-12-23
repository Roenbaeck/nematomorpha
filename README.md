# nematomorpha
A horror game for iOS.

## The kitchen

Friday, 22:15. Elin has come home from the lake. Across the kitchen table, she tries to tell you what she was still holding when they got him onto the sand.

This playable excerpt covers the conversation in [Chapter One, scene 4](PLOT.md#4--what-stayed-in-her-hand). The path that asks the question runs for 48 seconds, plus however long you spend deciding. The earlier phone investigation and the morning plans lie outside this excerpt.

### Play

Open **App/Nematomorpha.xcodeproj** in Xcode and run the **Nematomorpha** scheme in an iPhone simulator with iOS 18 or later. For a physical iPhone, choose a development team under Signing & Capabilities. The game runs in landscape.

On a Mac with Metal and macOS 14 or later, run from the repo root with the Swift 6 toolchain.

```sh
swift run -c release KitchenPreview
```

* Tap **Listen**. Use the controls at the top right to pause or switch English captions on and off.
* When Elin raises her fingers, **Her hand** lets you lean in. **Look up** returns to her face.
* Ask **What did you do with it?** or **Sit with her**. Take your time. The refrigerator will keep running.
* At the title, choose **Play again** to try the other reply.

SwiftUI hosts a Metal view on both platforms. Elin moves in real time against a fixed kitchen rendered in Blender. Two synthetic English voices play from bundled lossless audio. No model downloads, sibling repositories or network access are needed to play.

### Check the scene

```sh
swift test -c release
swift build -c release
mkdir -p work
.build/release/KitchenPreview --still work/Elin.png 32.4
```

The package tests cover both replies, pause and replay, caption timing, the audio masters and offscreen Metal rendering where a GPU is present. In Xcode, **Product → Test** runs an additional muted iPhone UI test. The test attachments include the hand and choice screens.

**Tools/macos.sh** wraps the release build as a local Mac app in `work/`. **Tools/preview.sh** uses Python 3 and FFmpeg to export a 1080p movie of the asking path with optional English subtitles. The export moves in on her fingers automatically and omits the game controls.

Read [ART.md](ART.md) for asset credits, Blender and voice production, [PLOT.md](PLOT.md) for the chapter and [TECHNOLOGY.md](TECHNOLOGY.md) for the original design notes.

For frame timing on a physical iPhone, see the [kitchen measurement guide and results](Tools/Performance/README.md). Profiling is opt-in. A normal launch plays the interactive scene at a target of 30 FPS.
