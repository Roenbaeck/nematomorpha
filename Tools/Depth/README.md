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

[Entrance.jpg](../../Sources/Kitchen/Stage/Depth/Entrance.jpg) is an original game asset generated with the built-in imagegen tool in text-to-image mode. The full frame was encoded for the game at JPEG quality 94 with 4:4:4 chroma sampling. The sign means “Closed for the rest of the day.” The article, masthead and all controls are typeset separately in SwiftUI.

### Final generation prompt

```text
Use case: photorealistic-natural
Asset type: A standalone landscape photo for a small Swedish local newspaper in an original game. Only the photograph, edge to edge, no interface or headline.
An understated, authentic color photograph made by a local news reporter at a closed municipal swimming hall in a small Swedish town on a gray early September afternoon. From just inside the quiet lobby, looking slightly obliquely through the closed, teal-painted, metal-framed glass entrance doors to the indoor pool. Empty glazed off-white ceramic tile walls with a dark teal stripe, small warm gray square floor tiles, stainless steel pull handles, rubber entrance mat, realistic wear, a few drying traces of moisture. Through the left pane we can see a portion of the turquoise swimming pool in diffuse daylight and a stainless pool ladder, both slightly out of focus. A single slightly crooked white A4 sheet of paper fastened to the right-hand door glass with two real pieces of clear tape at eye level. It is the focal point, near the middle right of the photograph, one-quarter the image width. The only visible text is handwritten unevenly in thick black felt tip on the paper. EXACT Swedish in three lines: “STÄNGT” then “resten av” then “dagen”. Spell STÄNGT with two dots over the A. The paper curls very slightly at one corner. Believable mild reflections, muted overcast light, soft grain, natural ungraded press photography, crisp close details, 35mm lens, landscape 3:2. An ordinary well-kept public building, completely empty. No people or human reflections, no police tape, no other writing, no titles, no watermark, no logos, no horror effects.
```
