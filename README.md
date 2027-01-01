# nematomorpha
A horror game for iOS.

## Chapter One · Both feet off the ground

Friday, 18:40 at Talluddsbadet. A normal launch starts with [Mum’s photo](PLOT.md#1--both-feet-off-the-ground). Elin is about to take her first swim of the weekend.

* Tap the print or swipe down. Swipe across the lake to look around, then walk to the bend and out along the short arm.
* Tap the thumbnail. Drag the view until the ladder and kiosk roof line up. **Line up** also settles the camera.
* Tap the red button. The take lasts fourteen seconds. You can pause and resume.
* Drag the filmstrip, step a frame at a time or play it again. Tap the picture to look closer. Tap **Keep for Mum** on any frame. **Choose another** lets you change your mind. Nothing leaves the app.
* The **…** menu reopens the most recent **Saved take** at your chosen frame, including after relaunch. You can also jump to **Kitchen scene** or start over.

Elin asks to see the picture, and you lower the phone. See the [opening production notes](Tools/Opening/README.md) for assets, tests and capture commands.

## The man in the shirt

Friday, 18:52. A man in a shirt and trousers walks into the shallows and stands there, listening. This is [Chapter One, scene 2](PLOT.md#2--the-man-in-the-shirt). It lasts three to four and a half minutes and goes on from where the opening ends.

* Swipe to look around. Go over to Elin. Beside her you can show her the picture.
* When the operator asks, tap the place on the pier where he went under. Run ashore, tap the sign to read out the address, then tap the person by the bicycles.
* If you hesitate, somebody else on the beach steps in. The scene cannot be failed, and nothing you do changes what happens to him.
* Your place is saved as the scene moves on. After a break, open **…** and choose **The man in the shirt** to go on from there.

See the [shooting script and production notes](Tools/Shallows/README.md).

## After the ambulance

Friday, 19:42. The ambulance has driven off with the man, and music is still playing from the speaker on your blanket. This is [Chapter One, scene 3](PLOT.md#3--who-else-was-in-the-water).

* Follow the music, turn it off and take Elin’s sweatshirt. She is sitting on the wall by the kiosk.
* On the way you can stop by the woman from the shallows and by the kiosk, or go straight to Elin. Whatever you choose, you hear what the man asked, and the officer hears what you saw and what Elin called out.
* Pull each sleeve of the sweatshirt out through its armhole, or tap it.
* If you do nothing, the scene goes on by itself after a while. Your place is saved. Choose **After the ambulance** in the **…** menu to go on from there.

The scene ends with the walk home and leads to the kitchen. See the [shooting script and production notes](Tools/Evening/README.md), and [Making the next scene](Tools/README.md) for the order of work.

## The kitchen

Friday, 22:15. Elin has come home from the lake. Across the kitchen table, she tries to tell you what she was still holding when they got him onto the sand.

This part of [Chapter One, scene 4](PLOT.md#4--what-stayed-in-her-hand) opens with the news from the lake. You watch the jump with Elin, then talk about the rescue. After the title, Elin asks how to spend Saturday morning.

### Play

Open **App/Nematomorpha.xcodeproj** in Xcode and run the **Nematomorpha** scheme in an iPhone simulator with iOS 18 or later. For a physical iPhone, choose a development team under Signing & Capabilities. The game runs in landscape.

On a Mac with Metal and macOS 14 or later, run from the repo root with the Swift 6 toolchain.

```sh
swift run -c release KitchenPreview
```

* From the opening, select **…** and **Kitchen scene**, or launch with `--kitchen`. Tap **Listen**. Use the controls at the top right to pause or switch English captions on and off.
* The phone opens on the still you kept for Mum. **Play from start** runs the original fourteen seconds at normal speed. Help Elin find the two moments she asks for. Tap the picture or the control below it. The film waits at each stop if you miss it.
* After Elin asks about Maj, **Listen again** replays the whole recording. Drag the filmstrip or step a frame at a time. **Enlarge shore** lets you drag around the picture. **Put phone down** returns to the conversation. These controls leave your saved still untouched.
* When Elin raises her fingers, **Her hand** lets you lean in. **Look up** returns to her face.
* Ask **What did you do with it?** or **Sit with her**. Take your time. The refrigerator will keep running.
* At the title, choose **Before bed** to continue or **Play again** to try the other reply.

SwiftUI hosts a Metal view on both platforms. Elin moves in real time against a fixed kitchen rendered in Blender. Two synthetic English voices play from bundled lossless audio. No model downloads, sibling repositories or network access are needed to play.

## The painted sun

Saturday, 09:10 at Talluddsbadet. Choose **Before bed** at the kitchen title, pick **The painted sun** from the opening menu, or launch with `--morning`. The menu resumes the most recent checkpoint. **Start again** in the morning menu returns to the conversation at the cottage.

* Ask Elin to come with you or stay behind to call Sara and Johan.
* Swipe to look around. The kiosk and pier are open in either order. The walk onto the boards is optional.
* At the white board, look over the edge. Step down to the landing, then tap the moving strands. You can also wait for **Follow the strands**.
* Drag the yellow hatch up. When it sticks, let go and push again. The buttons work too.
* Ask Maj about the man, the question or the hatch. After she tells you what happened, you can get the phone out. Play or scrub the original recording and use **Show Maj** on any frame. Return to her with **Back to Maj**.
* Collect the chairs. If Elin stayed home, answer her call at the landing or as you leave. At the card for **Before the splash**, choose **Go on**.

The [production notes](Tools/Morning/README.md) cover the Saturday props, characters, sound, replay and capture commands.

## Before the splash

Saturday morning, immediately after the kiosk. Continue from **The painted sun**, select **Before the splash** in the opening **…** menu, or launch with `--splash`. Elin sits with you on the wall if she came along. If she stayed home, you join her in the kitchen.

* Choose **Show Elin**. The recording opens on the still you kept for Mum. **Recall Maj** lets you read or hear what she said at the kiosk. If you showed her the panel going up, you can show Elin that same frame.
* Drag the filmstrip, step a frame at a time or play the recording. Pause and tap two details in the **same** picture. Tap a mark again to clear it. A different frame starts a new pair.
* After two uncertain tries, **Play slowly** offers two enlarged views of the same instant. **Full frame** returns to the whole picture.
* Play it again when Elin asks, hand her the phone, then answer her in your own time. Let her see the still you chose. **Send to Mum** puts one approved photo into the fictional family thread. It never uses Messages, Photos or the network.
* Swipe down or choose **Put phone away**. At the title for **The depth**, choose **Go on**.

See [scene 6 production notes](Tools/Splash/README.md) for both walkthroughs and how to rebuild the performances.

## The depth

The following Saturday, eight days after the drowning. Continue from **Before the splash**, open **… → The depth** on the first screen, or launch with `--depth`.

* Tap Elin’s link to read the local paper. Tap the photograph to look closer, then tap it again or use the close button.
* Swipe right or tap **Elin** to return to the conversation. Tap **What for?** when you want to send it. Tap the small link to reread the article at any time.
* After the last message, swipe down or tap **Put phone away** to finish Chapter One. You can leave the phone up as long as you like. The opening menu can take you back to your saved page or message.

The paper and all messages are part of the game and work offline. See [scene 7 production notes](Tools/Depth/README.md) for the walkthrough, artwork and sound.

## Chapter Two · Still Water

### Two blue numbers

On Monday at 08:35, meet Elin at Lövvik swimming hall. Continue from the end of **The depth**, choose **… → Two blue numbers** on the opening screen or launch with `--pool`. Allow four to five minutes.

* Check the messages. At the doors, hold up Saturday’s photograph or go straight in. Get closer to the window and follow the swimmer as she pushes off. Drag to look around the hall. Call out as often as you like and tap the arrow to turn towards the answer.
* Tap Elin by the coffee machine. Look for a ten in the little pocket or give her your coffee. Ask how deep the water was on Saturday.
* Listen to the woman who found her. Tap Elin’s phone to play, pause or resume the local radio interview. **Transcript** holds your place. You can listen again at the windows.
* Look around from either window and walk to the far one. Tap a starting block and the blue figure on the tiles in either order. Choose **Follow the red cap**. At the other wall, tap the depth through the patch Elin clears on the glass.
* Decide whether to ask at reception. At the door, bring up Tomas and choose a reply.

The scene saves independently of Saturday’s conversation. **Go on** on the title card leads to the next scene. See the [walkthrough and production notes](Tools/Pool/README.md).

### Round the other side

The same morning at 09:20, Elin and you stop at a small forest lake to help Maj’s brother Nils get his trailer out. Choose **… → Round the other side** on the opening screen or launch with `--boathouses`. Allow four to five minutes.

* Go down to the water or follow Elin to the doors. When somebody calls, ask where he is, walk along the gravel, or go round behind the sheds.
* At the doors, put a finger on the handle and draw it down. It catches on the gravel. Without letting go, lift it a little and draw again. Three taps do the same.
* Look at the inside of the doors and walk through to the open end. Then take hold of the trailer. Drag left or right to steer while you walk backwards. If a wheel meets the post, lift out the oar.
* Ask what happened or let Elin tell you. Read the item in the paper and put the phone away. Find your way back to the others.

The scene keeps your place. **Go on** on the title card leads to the next scene. See the [shooting script and production notes](Tools/Boathouses/README.md).

### The last thing in the kiosk

At 10:15 you are back at Talluddsbadet, which is closed. Maj is emptying the kiosk, and her freezer has to go. Choose **… → The last thing in the kiosk** on the opening screen or launch with `--closing`. Allow three to four minutes.

* Go to the sign or straight up to the kiosk. At the sign, draw the flowers aside with a finger, or tap them, and read the notice under them.
* Anders wants to know what you have heard. Show him the notice, the story about the pool or the news from Lomtjärn, in any order. Then go in through the back door.
* Stack the three wire baskets and unhook the folding shelf, in either order. Draw the door right back and hold it. If you try the door first, it meets the shelf.
* Pick up what lay behind the freezer. Give it to Maj or put it back. If you asked her about Tomas on Saturday, you know what the cone was for.
* Go out to Elin.

The scene keeps your place, and its title card leads on to the next one. See the [shooting script and production notes](Tools/Closing/README.md).

### Something to ask them

At 10:45 Elin sits on the low wall by the kiosk. Neither Sara nor Johan answers. Choose **… → Something to ask them** on the opening screen or launch with `--asking`. Allow three to four minutes.

What Elin has to go on depends on your Saturday, so there are three ways through the middle. If you come here without a Saturday behind you, the scene asks what you did.

* **Elin rang them.** Play the message Sara left her. Answer Elin, open the transcript and hear a sentence again. When she asks what it looked like, put a finger on your own hand and swipe outwards, or tap it.
* **We found the rope together.** Ask Maj when the rope went on. She lends you her phone. Swipe to the third picture, tap the knot and ask for the date.
* **We went straight to Maj.** Read what Johan wrote on Friday and ask Maj about fishing line. Slide the things off the lid of her tin, one by one. Then draw the lid up until the line in it catches the light, and a little further.
* Back on the wall, choose whom to ring first. After the tone, let Elin leave her question or only ask them to ring. If you say nothing, she decides.

The scene keeps your place. The next one is not built yet. See the [shooting script and production notes](Tools/Asking/README.md).

### Check the scenes

```sh
swift test -c release
swift build -c release
mkdir -p work
.build/release/KitchenPreview --still work/Elin.png 32.4
```

The package tests play the beach through with and without the player’s help. They also cover both replies in the kitchen, pause and replay, caption timing, the audio masters and offscreen Metal rendering where a GPU is present. One more test needs iOS. It takes the sound away as a phone call does, and checks that the lake returns. Run them all in a simulator using the package scheme.

```sh
xcodebuild test -scheme Nematomorpha-Package -destination 'platform=iOS Simulator,name=iPhone 16 Pro'
```

In Xcode, **Product → Test** runs muted iPhone UI tests for the pier, the two scenes that follow on the beach, the kitchen, the return to the kiosk, the comparison with Elin and the final text exchange. The test attachments include the hand and choice screens. Keep the lid of a MacBook open while they run. With it closed the Mac starts no sound, and the scenes follow the sound.

**Tools/macos.sh** wraps the release build as a local Mac app in `work/`. **Tools/preview.sh** exports the original uninterrupted 48-second face performance for comparisons. It moves in on her fingers automatically. The interactive [kitchen review](Tools/Review/README.md) runs in the app.

Read [ART.md](ART.md) for asset credits, Blender and voice production, [PLOT.md](PLOT.md) for the chapter and [TECHNOLOGY.md](TECHNOLOGY.md) for the original design notes.

For frame timing on a physical iPhone, see the [kitchen measurement guide and results](Tools/Performance/README.md). Profiling is opt-in. A normal launch plays the interactive scene at a target of 30 FPS.
