# Chapter One · The depth

[Scene 7](../../PLOT.md#7--the-depth) is a private message thread eight days after the drowning. The local paper and the town of Lövvik are fictional. There are no links to a browser, a messaging service, the photo library or a real person.

## Playing the scene

Continue through **Go on** in [Before the splash](../Splash/README.md). The opening menu and `--depth` can also resume it. A direct visit with no previous save needs no beach discoveries.

The link preview reports a closure. Only the article reports a death. The player can enlarge the photograph, swipe right to return to Elin or tap her name. Elin starts typing on the first return. The player sends the one prepared reply. The dots come and go once more before the last line. The player has to lower the phone to end the chapter.

* `DepthProgress` saves the last exchange, whether the paper is open and a copy of the completed `SplashProgress`. That copy distinguishes the original take, the frame shown to Elin and the still in the family chat. It retains the morning route, the rope and conversation flags. These determine whether Elin contacted the swimmers by text or by phone off screen. Neither swimmer is named in this scene.
* Looking at the paper during an exchange pauses the conversation. Reopening the game during a pending reply restarts its typing pause, with the sent text still in place. A delivered message stays delivered. **Read again** restarts just the coda.
* SwiftUI draws the whole phone. The scene clock sleeps when waiting for input. Only the quiet room loop continues. A break in audio, the scene menu and backgrounding suspend playback. The ending uses the rustle from scene 3.
* `testDepth` in [ScreenTests.swift](../../App/ScreenTests.swift) covers the phone gestures, the photo, rereading, two relaunches and the ending. The two longer routes run through `testMorning` and `testBeforeSplash`.

## Capture

Run from the root of the repository on a Mac with FFmpeg, NumPy and SoundFile. The preview uses the same scene logic and views with a reader who opens the article at 6.5 seconds, enlarges the photo, goes back at 31 seconds, replies at 41 and lowers the phone at 60. These timings apply only to the walkthrough.

```sh
mkdir -p work/depth
swift build -c release
.build/release/KitchenPreview --depth --still work/depth/frame%d.png 4,12,17,33,39,44,55,64
.build/release/KitchenPreview --depth --score > work/depth/thread
length=$(python3 Tools/Morning/mix.py work/depth/thread)
WIDTH=1344 HEIGHT=624 .build/release/KitchenPreview --depth --frames --length "$length" |
  ffmpeg -y -f rawvideo -pix_fmt bgra -s 1344x624 -r 30 -i pipe:0 -i work/depth/thread.wav \
    -c:v libx264 -crf 18 -vf scale=out_color_matrix=bt709 -pix_fmt yuv420p \
    -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k \
    -movflags +faststart work/depth/thread.mp4
```

## Artwork and sound

[Elin’s contact photo](../../Sources/Kitchen/Stage/Depth/Elin.jpg) comes from the existing kitchen performance, framed in a circle in the game. The background is Mum’s print from the opening. The two tones are original synthesized cues. To rebuild those assets with ImageMagick and FFmpeg, run the following and then rebuild the package.

```sh
WIDTH=1152 HEIGHT=648 .build/release/KitchenPreview --splash --home --bare --still work/depth/elin.png 9
magick work/depth/elin.png -resize 576x324 -quality 91 Sources/Kitchen/Stage/Depth/Elin.jpg
python3 Tools/Depth/sound.py
```

## Pool photograph

[Entrance.jpg](../../Sources/Kitchen/Stage/Depth/Entrance.jpg) is the Saturday view from [the same Blender set](../Pool/hall.py) as Monday's visit. The yellow grips on the shallow ladder are visible to the left of the door handles. The sign on the right means “Closed for the rest of the day.” The two strips of tape stay on the glass on Monday.

The [pool build](../Pool/README.md) renders this 3:2 photograph from the same camera as the Monday entrance. Only the swimmer on Sunday’s radio programme places the discovery. Keep the whole frame when displaying the article. Its copy, masthead and controls are typeset separately in SwiftUI.
