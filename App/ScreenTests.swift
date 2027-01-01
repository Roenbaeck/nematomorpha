import XCTest

final class ScreenTests: XCTestCase {
    @MainActor
    func testPool() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--pool-test"]
        app.launch()
        func tap(_ title: String, _ timeout: Double = 25) {
            let item = app.buttons[title].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: timeout), title)
            item.tap()
        }
        func shot(_ name: String) {
            let image = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            image.name = name
            image.lifetime = .keepAlways
            add(image)
        }
        func drag(_ start: XCUICoordinate, _ dx: CGFloat, _ dy: CGFloat) {
            start.press(forDuration: 0.05, thenDragTo: start.withOffset(CGVector(dx: dx, dy: dy)))
        }
        let middle = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.45))
        tap("Check your phone", 45)
        tap("Go to the entrance")
        tap("Saturday’s article")
        shot("Then and now")
        tap("Read article")
        tap("Back to Photo")
        tap("Lower phone")
        tap("Go inside")
        let hint = app.staticTexts["Drag to look around."]
        XCTAssertTrue(hint.waitForExistence(timeout: 15))
        drag(middle, -230, 40)
        XCTAssertTrue(hint.waitForNonExistence(timeout: 5))
        shot("Looking along the hall")
        tap("Go closer")
        tap("Where are you?")
        tap("Turn towards Elin")
        tap("Speak to Elin")
        tap("Check the little pocket")
        tap("Ten-krona coin")
        tap("How deep was the water?")
        tap("Play interview", 54)
        XCTAssertTrue(app.buttons["Pause interview"].waitForExistence(timeout: 6))
        shot("Radio Lövvik")
        tap("Pause interview")
        tap("Transcript")
        XCTAssertTrue(app.staticTexts["I was doing backstroke."].waitForExistence(timeout: 6))
        shot("Interview transcript")
        tap("Close transcript")
        tap("Resume interview")
        tap("Go to the window", 47)
        tap("Walk to the far window")
        tap("Point out the starting blocks")
        let number = app.buttons["Read the blue number"]
        XCTAssertTrue(number.waitForExistence(timeout: 22))
        app.terminate()
        app.launchArguments = ["--pool-test", "--keep"]
        app.launch()
        // A drag that begins on the number turns the view. It does not read the number.
        XCTAssertTrue(number.waitForExistence(timeout: 36))
        let place = number.frame.midX
        drag(number.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)), 90, 0)
        XCTAssertGreaterThan(number.frame.midX, place + 40)
        XCTAssertFalse(app.buttons["Follow the red cap"].exists)
        shot("Looking away from the number")
        // Nor does a drag that begins and ends on a button press it.
        let back = app.buttons["Back to the first window"]
        XCTAssertTrue(back.waitForExistence(timeout: 5))
        let turned = number.frame.midX
        drag(back.coordinate(withNormalizedOffset: CGVector(dx: 0.7, dy: 0.5)), -60, 0)
        XCTAssertTrue(back.waitForExistence(timeout: 8))
        XCTAssertTrue(number.waitForExistence(timeout: 5))
        XCTAssertLessThan(number.frame.midX, turned - 20)
        tap("Read the blue number", 36)
        XCTAssertTrue(app.buttons["Follow the red cap"].waitForExistence(timeout: 18))
        shot("Deep end")
        tap("Follow the red cap")
        XCTAssertTrue(app.buttons["Read the blue number"].waitForExistence(timeout: 55))
        shot("Opposite wall")
        tap("Read the blue number")
        tap("Ask at the desk")
        tap("You’re thinking about Tomas, aren’t you?", 38)
        tap("I keep thinking about it too", 34)
        XCTAssertTrue(app.staticTexts["Round the other side"].waitForExistence(timeout: 24))
        XCTAssertTrue(app.buttons["Go on"].exists)
        tap("Play again")
        XCTAssertTrue(app.buttons["Check your phone"].waitForExistence(timeout: 28))
        app.terminate()
    }

    @MainActor
    func testPoolFromMenuAndChapterBreak() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--opening-test"]
        app.launch()
        func tap(_ title: String) {
            let item = app.buttons[title].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: 35), title)
            item.tap()
        }
        tap("Scene options")
        tap("Two blue numbers")
        tap("Check your phone")
        tap("Scene options")
        tap("The depth")
        tap("Open article")
        tap("Back to Elin")
        tap("Send What for?")
        tap("Put phone away")
        tap("Chapter Two · Still Water")
        XCTAssertTrue(app.buttons["Check your phone"].waitForExistence(timeout: 30))
        app.terminate()
    }

    @MainActor
    func testDepthFromMenu() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--opening-test"]
        app.launch()
        func tap(_ title: String) {
            let item = app.buttons[title].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: 20), title)
            item.tap()
        }
        tap("Scene options")
        tap("The depth")
        tap("Open article")
        tap("Back to Elin")
        let options = app.buttons["Scene options"].firstMatch
        let reply = app.buttons["Send What for?"].firstMatch
        for _ in 0..<2 {
            XCTAssertTrue(reply.waitForExistence(timeout: 8))
            tap("Scene options")
            XCTAssertTrue(app.buttons["Close"].firstMatch.waitForExistence(timeout: 8))
            XCTAssertFalse(reply.isHittable, "The thread can be reached behind the menu")
            tap("Close")
            XCTAssertTrue(app.buttons["Close"].firstMatch.waitForNonExistence(timeout: 8))
            // The whole screen used to become this button once the menu had been open.
            XCTAssertLessThan(options.frame.width, 60)
            XCTAssertLessThan(options.frame.height, 60)
        }
        tap("Reopen article")
        XCTAssertTrue(app.buttons["Back to Elin"].firstMatch.waitForExistence(timeout: 8))
        XCTAssertFalse(reply.isHittable, "The thread can be reached behind the article")
        tap("Back to Elin")
        tap("Scene options")
        tap("Start again")
        XCTAssertTrue(app.buttons["Open article"].waitForExistence(timeout: 6))
        app.terminate()
    }

    @MainActor
    func testDepth() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--depth-test"]
        app.launch()
        func tap(_ title: String, _ timeout: Double = 8) {
            let item = app.buttons[title].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: timeout), title)
            item.tap()
        }
        func shot(_ name: String) {
            let image = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            image.name = name
            image.lifetime = .keepAlways
            add(image)
        }
        func drag(_ start: CGVector, _ end: CGVector) {
            app.coordinate(withNormalizedOffset: start).press(forDuration: 0.1,
                thenDragTo: app.coordinate(withNormalizedOffset: end))
        }

        XCTAssertTrue(app.buttons["Open article"].waitForExistence(timeout: 12))
        shot("A link from Elin")
        tap("Open article")
        XCTAssertTrue(app.buttons["Enlarge photograph"].waitForExistence(timeout: 5))
        shot("Local news")
        tap("Enlarge photograph")
        tap("Close photograph")
        app.terminate()
        app.launchArguments.append("--keep")
        app.launch()
        XCTAssertTrue(app.buttons["Back to Elin"].waitForExistence(timeout: 8))
        drag(CGVector(dx: 0.28, dy: 0.5), CGVector(dx: 0.83, dy: 0.5))
        XCTAssertTrue(app.staticTexts["I looked up the pool."].waitForExistence(timeout: 8))
        tap("Send What for?")
        XCTAssertFalse(app.buttons["Put phone away"].exists)
        let last = app.staticTexts["I wanted to know if she could stand."]
        XCTAssertTrue(last.waitForExistence(timeout: 16))
        XCTAssertTrue(app.buttons["Put phone away"].waitForExistence(timeout: 6))
        shot("Elin’s last line")
        app.terminate()
        app.launch()
        XCTAssertTrue(last.waitForExistence(timeout: 8))
        shot("Returning to the thread")
        tap("Reopen article")
        tap("Back to Elin")
        XCTAssertTrue(last.waitForExistence(timeout: 4))
        XCTAssertFalse(app.buttons["Send What for?"].exists)
        drag(CGVector(dx: 0.65, dy: 0.28), CGVector(dx: 0.65, dy: 0.84))
        XCTAssertTrue(app.staticTexts["END OF CHAPTER ONE"].waitForExistence(timeout: 6))
        tap("Read again")
        XCTAssertTrue(app.buttons["Open article"].waitForExistence(timeout: 8))
        app.terminate()
    }

    @MainActor
    func testBeforeSplash() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--splash-test", "--splash-home", "--splash-search", "--splash-frame=345"]
        app.launch()
        func tap(_ title: String, _ timeout: Double = 25) {
            let item = app.buttons[title].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: timeout), title)
            item.tap()
        }
        func shot(_ name: String) {
            let image = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            image.name = name
            image.lifetime = .keepAlways
            add(image)
        }
        func mark(_ x: Double, _ y: Double) {
            app.coordinate(withNormalizedOffset: CGVector(dx: x, dy: y)).tap()
        }
        tap("Recall Maj", 45)
        tap("Replay Maj")
        shot("Maj at the kiosk")
        tap("Back to the film")
        let strip = app.descendants(matching: .any)["Filmstrip"].firstMatch
        XCTAssertTrue(strip.waitForExistence(timeout: 10))
        XCTAssertTrue(app.staticTexts["00:11.15"].exists)
        strip.coordinate(withNormalizedOffset: CGVector(dx: 0.36, dy: 0.5)).tap()
        mark(0.625, 0.53)
        tap("Next frame")
        XCTAssertFalse(app.buttons["Clear mark"].exists)
        mark(0.625, 0.53)
        XCTAssertTrue(app.buttons["Clear mark"].waitForExistence(timeout: 5))
        shot("One picture")
        mark(0.28, 0.29)
        tap("Play it again")
        tap("Hand Elin the phone", 42)
        tap("All I can see is you", 40)
        tap("Show Mum’s photo")
        shot("An awkward choice")
        tap("Send to Mum")
        XCTAssertTrue(app.buttons["Put phone away"].waitForExistence(timeout: 10))
        shot("The family thread")
        app.terminate()
        app.launchArguments = ["--splash-test", "--splash-home", "--splash-frame=345", "--keep"]
        app.launch()
        tap("Put phone away", 30)
        XCTAssertTrue(app.staticTexts["The depth"].waitForExistence(timeout: 8))
        tap("Go on")
        tap("Open article")
        tap("Back to Elin")
        XCTAssertTrue(app.staticTexts["I looked up the pool."].waitForExistence(timeout: 9))
        tap("Send What for?")
        tap("Put phone away")
        XCTAssertTrue(app.staticTexts["END OF CHAPTER ONE"].waitForExistence(timeout: 7))
        app.terminate()
    }

    @MainActor
    func testSplashSlow() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--splash-test", "--splash-search"]
        app.launch()
        let strip = app.descendants(matching: .any)["Filmstrip"].firstMatch
        XCTAssertTrue(strip.waitForExistence(timeout: 45))
        func mark(_ x: Double, _ y: Double) {
            app.coordinate(withNormalizedOffset: CGVector(dx: x, dy: y)).tap()
        }
        func seek(_ fraction: Double) {
            strip.coordinate(withNormalizedOffset: CGVector(dx: fraction, dy: 0.5)).tap()
        }
        for fraction in [0.14, 0.81] {
            XCTAssertFalse(app.buttons["Play slowly"].exists)
            seek(fraction)
            mark(0.28, 0.3)
            mark(0.62, 0.55)
            XCTAssertTrue(app.staticTexts["Tap two details in one frame"].waitForExistence(timeout: 15))
        }
        let slow = app.buttons["Play slowly"]
        XCTAssertTrue(slow.waitForExistence(timeout: 6))
        slow.tap()
        XCTAssertTrue(app.buttons["Pause recording"].waitForExistence(timeout: 6))
        seek(0.36)
        mark(0.25, 0.46)
        XCTAssertTrue(app.buttons["Clear mark"].waitForExistence(timeout: 5))
        let image = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        image.name = "Two views of one instant"
        image.lifetime = .keepAlways
        add(image)
        mark(0.75, 0.49)
        XCTAssertTrue(app.buttons["Play it again"].waitForExistence(timeout: 30))
        XCTAssertFalse(app.buttons["Full frame"].exists)
        app.terminate()
    }

    @MainActor
    func testMorning() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--morning-test", "--morning-walk"]
        app.launch()
        func button(_ title: String, _ timeout: Double = 25) -> XCUIElement {
            let item = app.buttons[title].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: timeout), title)
            return item
        }
        func lift(from: Double, to: Double) {
            app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: from))
                .press(forDuration: 0.08, thenDragTo: app.coordinate(
                    withNormalizedOffset: CGVector(dx: 0.5, dy: to)), withVelocity: .slow,
                    thenHoldForDuration: 0.1)
        }
        func capture(_ title: String) {
            let image = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            image.name = title
            image.lifetime = .keepAlways
            add(image)
        }
        button("Face the lake", 45).tap()
        button("Go to the kiosk").tap()
        _ = button("Lift the hatch")
        capture("The painted sun")
        lift(from: 0.69, to: 0.21)
        _ = button("Push again")
        capture("A second push")
        lift(from: 0.46, to: 0.15)
        button("The hatch").tap()
        button("Take out phone", 45).tap()
        let strip = app.descendants(matching: .any)["Filmstrip"].firstMatch
        XCTAssertTrue(strip.waitForExistence(timeout: 8))
        strip.coordinate(withNormalizedOffset: CGVector(dx: 0.36, dy: 0.5)).tap()
        capture("What Maj remembers")
        button("Show Maj").tap()
        let back = button("Back to Maj")
        let enabled = XCTNSPredicateExpectation(predicate: NSPredicate(format: "enabled == true"), object: back)
        XCTAssertEqual(XCTWaiter.wait(for: [enabled], timeout: 15), .completed)
        back.tap()
        button("The man").tap()
        button("Did you lift it again?", 35).tap()
        button("Take the chairs").tap()
        button("Sit on the wall").tap()
        button("Go on").tap()
        button("Show Elin", 48).tap()
        let earlier = button("Show Maj’s frame")
        capture("The same frame we showed Maj")
        earlier.tap()
        // The whole film plays first, and slower on a busy computer.
        button("Play it again", 60).tap()
        button("Hand Elin the phone", 42).tap()
        button("I don’t know", 44).tap()
        button("Show Mum’s photo").tap()
        button("Send to Mum").tap()
        button("Put phone away").tap()
        XCTAssertTrue(app.staticTexts["The depth"].waitForExistence(timeout: 10))
        button("Go on").tap()
        button("Open article").tap()
        button("Back to Elin").tap()
        button("Send What for?").tap()
        button("Put phone away").tap()
        XCTAssertTrue(app.staticTexts["END OF CHAPTER ONE"].waitForExistence(timeout: 7))
    }

    @MainActor
    func testMorningCallAndResume() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--morning-test"]
        app.launch()
        func tap(_ title: String, _ timeout: Double = 22) {
            let item = app.buttons[title].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: timeout), title)
            item.tap()
        }
        tap("Call the swimmers", 54)
        tap("Face the lake")
        tap("Walk out on the pier")
        tap("Look over the edge")
        tap("Step down to the landing")
        XCTAssertTrue(app.staticTexts["Tap the strands under the board."].waitForExistence(timeout: 20))
        let image = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        image.name = "The lower landing"
        image.lifetime = .keepAlways
        add(image)
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.55, dy: 0.61)).tap()
        tap("Answer Elin")
        tap("Play Sara’s message")
        XCTAssertTrue(app.buttons["Go to the kiosk"].waitForExistence(timeout: 20))
        app.terminate()
        app.launchArguments.append("--keep")
        app.launch()
        XCTAssertTrue(app.buttons["Go to the kiosk"].waitForExistence(timeout: 30))
        XCTAssertFalse(app.buttons["Walk out on the pier"].exists)
        app.terminate()
    }

    @MainActor
    func testKitchen() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--silent-test"]
        app.launch()

        func capture(_ name: String) {
            let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            frame.name = name
            frame.lifetime = .keepAlways
            add(frame)
        }
        func tap(_ title: String, timeout: Double = 10) {
            let button = app.buttons[title].firstMatch
            XCTAssertTrue(button.waitForExistence(timeout: timeout), title)
            button.tap()
        }

        XCTAssertTrue(app.buttons["Listen"].waitForExistence(timeout: 20))
        capture("Kitchen")
        tap("Listen")
        tap("Pause")
        capture("Pause")
        tap("Resume")
        tap("Play from start")
        tap("Pause recording")
        capture("At the table")
        tap("Continue recording")
        tap("She’s under", timeout: 18)
        tap("Continue recording")
        tap("She’s up")
        tap("Enlarge shore", timeout: 25)
        tap("Listen again")
        capture("Recording")
        tap("Pause recording")
        tap("Next frame")
        tap("Full frame")
        tap("Put phone down")
        tap("Her hand", timeout: 28)
        XCTAssertTrue(app.buttons["Look up"].waitForExistence(timeout: 3))
        capture("Fingers")
        tap("Look up")
        XCTAssertTrue(app.buttons["What did you do with it?"].waitForExistence(timeout: 23))
        capture("Choice")
        tap("Sit with her")
        XCTAssertTrue(app.staticTexts["It was moving."].waitForExistence(timeout: 7))
        capture("Moving")
        XCTAssertTrue(app.buttons["Before bed"].waitForExistence(timeout: 12))
        tap("Play again")
        XCTAssertTrue(app.buttons["Pause"].waitForExistence(timeout: 4))
        app.terminate()
    }

    @MainActor
    func testOpening() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--opening-test"]
        app.launch()
        func tap(_ name:String, timeout:Double = 12) {
            let item = app.buttons[name].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout:timeout),name)
            item.tap()
        }
        func shot(_ title:String) {
            let image = XCTAttachment(screenshot:XCUIScreen.main.screenshot())
            image.name = title
            image.lifetime = .keepAlways
            add(image)
        }
        XCTAssertTrue(app.buttons["Lower phone"].waitForExistence(timeout:30))
        shot("Mum")
        tap("Lower phone")
        XCTAssertTrue(app.staticTexts["They’re prescription now."].waitForExistence(timeout:5))
        shot("Elin")
        tap("Walk to the bend")
        tap("Walk to the end")
        tap("Show old photo")
        shot("Line up")
        tap("Line up")
        tap("Record jump")
        tap("Pause")
        tap("Resume")
        XCTAssertTrue(app.buttons["Keep for Mum"].waitForExistence(timeout:28))
        shot("Filmstrip")
        let current = app.coordinate(withNormalizedOffset:CGVector(dx:0.54,dy:0.90))
        let earlier = app.coordinate(withNormalizedOffset:CGVector(dx:0.39,dy:0.90))
        current.press(forDuration:0.09,thenDragTo:earlier)
        XCTAssertFalse(app.staticTexts["00:13.29"].exists)
        shot("Scrub")
        tap("Previous frame")
        tap("Zoom in")
        tap("Zoom out")
        let stamp = app.staticTexts.matching(NSPredicate(format:"label BEGINSWITH '00:'")).firstMatch.label
        tap("Keep for Mum")
        XCTAssertTrue(app.staticTexts["Kept for Mum"].waitForExistence(timeout:3))
        shot("Kept")
        app.terminate()
        app.launch()
        tap("Scene options")
        tap("Saved take")
        XCTAssertTrue(app.staticTexts[stamp].waitForExistence(timeout:5))
        tap("Keep for Mum")
        tap("Choose another")
        tap("Next frame")
        XCTAssertFalse(app.staticTexts[stamp].exists)
        tap("Play")
        tap("Pause")
        tap("Scene options")
        tap("Kitchen scene")
        XCTAssertTrue(app.buttons["Listen"].waitForExistence(timeout:12))
        tap("Listen")
        XCTAssertTrue(app.staticTexts[stamp].waitForExistence(timeout:10))
        shot("Mum’s frame on the table")
        tap("Play from start")
        tap("Back to the pier")
        tap("Scene options")
        tap("Saved take")
        XCTAssertTrue(app.staticTexts[stamp].waitForExistence(timeout:10))
        app.terminate()
    }

    /// The first half of scene 2, up to the ambulance being shown the way.
    @MainActor
    func testShallows() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--shallows-test"]
        app.launch()
        XCTAssertTrue(app.buttons["Scene options"].waitForExistence(timeout: 30))
        play(app, "Wading", nil)
        play(app, "Beside Elin", "Go over to Elin")
        play(app, "Picture", "Show her the picture")
        play(app, "Other side", "Look on the other side", timeout: 60)
        play(app, "Pointing", "The white board", timeout: 60)
        XCTAssertTrue(app.staticTexts["112"].exists)
        play(app, "Running", "Run ashore", timeout: 30)
        play(app, "Sign", "The sign")
        play(app, "Bicycles", "The person by the bicycles")
        // Stopping here and coming back must not start the call over again.
        app.terminate()
        app.launchArguments = ["--shallows-test", "--keep"]
        app.launch()
        XCTAssertTrue(app.staticTexts["112"].waitForExistence(timeout: 30))
        app.terminate()
    }

    /// The second half, from the moment they find him.
    @MainActor
    func testShallowsRescue() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--shallows-test", "--shallows-from=found"]
        app.launch()
        XCTAssertTrue(app.staticTexts["112"].waitForExistence(timeout: 30))
        play(app, "Found", nil)
        app.buttons["Scene options"].tap()
        XCTAssertTrue(app.buttons["Close"].waitForExistence(timeout: 5))
        app.buttons["Close"].tap()
        play(app, "Elin", "Elin", timeout: 75)
        // The scene leads on to the next one.
        play(app, "Dusk", "Go on", timeout: 20)
        XCTAssertTrue(app.buttons["Your blanket"].waitForExistence(timeout: 30))
        app.terminate()
    }

    /// Scene 3 up to the sleeves of the sweatshirt.
    @MainActor
    func testEvening() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--evening-test"]
        app.launch()
        play(app, "Speaker", "Your blanket", timeout: 40)
        play(app, "Quiet", "The speaker")
        play(app, "Sweatshirt", "Elin’s sweatshirt")
        play(app, "Hatch", "The kiosk’s owner and the officer")
        play(app, "Account", "What Elin called out", timeout: 60)
        play(app, "Woman", "The woman from the shallows", timeout: 60)
        play(app, "Watch", "Her watch", timeout: 30)
        // Stopping here and coming back must not start the conversations over again.
        XCTAssertTrue(app.buttons["Elin"].waitForExistence(timeout: 40))
        app.terminate()
        app.launchArguments = ["--evening-test", "--keep"]
        app.launch()
        XCTAssertTrue(app.buttons["Elin"].waitForExistence(timeout: 40))
        XCTAssertFalse(app.buttons["The woman from the shallows"].exists)
        XCTAssertFalse(app.buttons["The kiosk’s owner and the officer"].exists)
        play(app, "Wall", "Elin")
        // One sleeve is pulled out by its armhole, the other only touched.
        let left = app.buttons["Left sleeve"].firstMatch
        XCTAssertTrue(left.waitForExistence(timeout: 45))
        play(app, "Sleeves", nil)
        let ring = left.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5))
        ring.press(
            forDuration: 0.05, thenDragTo: ring.withOffset(CGVector(dx: -60, dy: 230)),
            withVelocity: 300, thenHoldForDuration: 0.1)
        XCTAssertTrue(left.waitForNonExistence(timeout: 6))
        play(app, "Left sleeve", nil)
        let right = app.buttons["Right sleeve"].firstMatch
        XCTAssertTrue(right.waitForExistence(timeout: 4))
        right.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(right.waitForNonExistence(timeout: 6))
        play(app, "Right sleeve", nil)
        app.terminate()
    }

    /// Scene 3 from the names to the kitchen.
    @MainActor
    func testEveningHome() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--evening-test", "--evening-from=numbers"]
        app.launch()
        XCTAssertTrue(app.buttons["Scene options"].waitForExistence(timeout: 40))
        play(app, "Names", nil)
        play(app, "Home", "Elin", timeout: 60)
        play(app, "Road", "A second or two", timeout: 40)
        play(app, "Kitchen", "Go on", timeout: 40)
        XCTAssertTrue(app.buttons["Listen"].waitForExistence(timeout: 20))
        app.terminate()
    }

    /// Chapter Two, scene 2, up to the open doors.
    @MainActor
    func testBoathouses() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--boathouses-test"]
        app.launch()
        play(app, "Water", "Down to the water", timeout: 50)
        play(app, "Voice", "Where are you?", timeout: 40)
        play(app, "Gravel", "Along the gravel", timeout: 30)
        play(app, "Gap", "Call Elin", timeout: 40)
        play(app, "Round", "Round the other side", timeout: 30)
        let handle = app.buttons["The door handle"].firstMatch
        XCTAssertTrue(handle.waitForExistence(timeout: 60))
        play(app, "Doors", nil)
        // Drawn by a finger it catches on the gravel. Two touches lift it and pull it open.
        let grip = handle.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5))
        grip.press(
            forDuration: 0.05, thenDragTo: grip.withOffset(CGVector(dx: 0, dy: 120)), withVelocity: 200,
            thenHoldForDuration: 0.1)
        XCTAssertTrue(handle.exists)
        play(app, "Caught", nil)
        for _ in 0..<2 {
            XCTAssertTrue(handle.waitForExistence(timeout: 12))
            handle.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        }
        XCTAssertTrue(app.buttons["The trailer"].waitForExistence(timeout: 40))
        // Stopping here and coming back finds the doors open.
        app.terminate()
        app.launchArguments = ["--boathouses-test", "--keep"]
        app.launch()
        play(app, "Blue", "The inside of the door", timeout: 40)
        play(app, "Open end", "The open end", timeout: 20)
        play(app, "Where they stood", "The end of the gravel", timeout: 20)
        XCTAssertTrue(app.buttons["The trailer"].waitForExistence(timeout: 20))
        app.terminate()
    }

    /// The same scene from the trailer to the card at its end.
    @MainActor
    func testBoathousesHome() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--boathouses-test", "--boathouses-from=haul"]
        app.launch()
        // Without a hand on the handle the wheel meets the post.
        play(app, "Oar", "The oar", timeout: 60)
        play(app, "Question", "What happened?", timeout: 75)
        play(app, "Paper", "Read it", timeout: 60)
        XCTAssertTrue(app.staticTexts["Man dies after being brought ashore"].waitForExistence(timeout: 5))
        play(app, "Road", "Put the phone away")
        play(app, "Doors", "The open doors", timeout: 40)
        XCTAssertTrue(app.staticTexts["The last thing in the kiosk"].waitForExistence(timeout: 30))
        play(app, "Again", "Play again")
        XCTAssertTrue(app.buttons["Down to the water"].waitForExistence(timeout: 50))
        app.terminate()
    }

    /// Chapter Two, scene 3, up to the door that somebody has to hold.
    @MainActor
    func testClosing() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--closing-test"]
        app.launch()
        play(app, "Sign", "The sign", timeout: 50)
        let flowers = app.buttons["The flowers"].firstMatch
        XCTAssertTrue(flowers.waitForExistence(timeout: 30))
        play(app, "Flowers", nil)
        // Drawn aside by a finger they stay there.
        let knot = flowers.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5))
        knot.press(
            forDuration: 0.05, thenDragTo: knot.withOffset(CGVector(dx: 150, dy: 0)), withVelocity: 260,
            thenHoldForDuration: 0.1)
        play(app, "Notice", "The notice", timeout: 6)
        XCTAssertTrue(app.staticTexts["Swimming suspended"].waitForExistence(timeout: 5))
        play(app, "Read", "Step back")
        play(app, "Kiosk", "The kiosk", timeout: 20)
        play(app, "Anders", "The notice", timeout: 60)
        play(app, "Pool", "The pool story", timeout: 30)
        play(app, "Back door", "The back door", timeout: 30)
        // Stopping here and coming back finds the player in the kiosk.
        XCTAssertTrue(app.buttons["The folding shelf"].waitForExistence(timeout: 50))
        app.terminate()
        app.launchArguments = ["--closing-test", "--keep"]
        app.launch()
        play(app, "Shelf", "The folding shelf", timeout: 50)
        for k in 1...3 { play(app, "Basket \(k)", "Wire basket", timeout: 20) }
        XCTAssertTrue(app.buttons["Hold the door"].waitForExistence(timeout: 30))
        play(app, "Freezer", "Hold the door")
        app.terminate()
    }

    /// The same scene from behind the freezer to the card at its end.
    @MainActor
    func testClosingHome() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--closing-test", "--closing-from=floor"]
        app.launch()
        play(app, "Coins", "Three coins", timeout: 50)
        play(app, "Tin", "Hand them over", timeout: 12)
        // The view comes down from the counter to the floor by itself.
        Thread.sleep(forTimeInterval: 5)
        play(app, "Drawing", "A drawing", timeout: 20)
        play(app, "Hers", "Give it to Maj", timeout: 20)
        play(app, "Down again", "An ice cream cone", timeout: 30)
        play(app, "His", "Give it to Maj", timeout: 20)
        play(app, "Tomas", "“Tomas?”", timeout: 40)
        play(app, "Outside", "Outside", timeout: 40)
        // The title card leads on. Without a Saturday the next scene asks what that was like.
        XCTAssertTrue(app.staticTexts["Something to ask them"].waitForExistence(timeout: 60))
        play(app, "Go on", "Go on")
        let next = app.buttons.matching(NSPredicate(format: "label IN %@", ["Elin rang them", "Sit with her"]))
        XCTAssertTrue(next.firstMatch.waitForExistence(timeout: 60))
        app.terminate()
    }

    /// Chapter Two, scene 4, for somebody who begins here: what Saturday was like, and Sara's message.
    @MainActor
    func testAsking() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--asking-test"]
        app.launch()
        XCTAssertTrue(app.buttons["We found the rope together"].waitForExistence(timeout: 50))
        play(app, "Saturday", "Elin rang them")
        play(app, "Wall", "Sit with her", timeout: 30)
        play(app, "Message", "Play Sara’s message", timeout: 60)
        play(app, "Hand", "Your hand", timeout: 30)
        play(app, "Rest", "Play the rest", timeout: 30)
        play(app, "Transcript", "Hear it again", timeout: 40)
        play(app, "Sentence", "Like she was trying to get something off it.")
        let hand = app.buttons["Show her"].firstMatch
        XCTAssertTrue(hand.waitForExistence(timeout: 30))
        play(app, "Open hand", nil)
        // Drawn outwards far enough it flicks by itself.
        let palm = hand.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5))
        palm.press(
            forDuration: 0.05, thenDragTo: palm.withOffset(CGVector(dx: 230, dy: 0)), withVelocity: 420,
            thenHoldForDuration: 0.1)
        play(app, "Flicked", nil)
        XCTAssertTrue(hand.waitForNonExistence(timeout: 2), "The swipe did not take hold of the hand")
        play(app, "Ring", "Ring them", timeout: 40)
        XCTAssertTrue(app.buttons["Johan"].waitForExistence(timeout: 40))
        // Stopping here and coming back finds them with the phone.
        app.terminate()
        app.launchArguments = ["--asking-test", "--keep"]
        app.launch()
        play(app, "Sara", "Sara", timeout: 50)
        play(app, "Question", "Leave the question", timeout: 40)
        play(app, "Johan", "Try Johan", timeout: 60)
        XCTAssertTrue(app.staticTexts["Anyone up?"].waitForExistence(timeout: 90))
        // Played again, it asks once more, so that another way can be tried.
        play(app, "Again", "Play again")
        XCTAssertTrue(app.buttons["We went straight to Maj"].waitForExistence(timeout: 50))
        app.terminate()
    }

    /// The same scene for those who found the rope: Maj's pictures.
    @MainActor
    func testAskingRope() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--asking-test", "--asking-lead=rope", "--asking-from=counter"]
        app.launch()
        XCTAssertTrue(app.buttons["Next picture"].waitForExistence(timeout: 70))
        play(app, "Ladder", nil)
        play(app, "Board", "Next picture")
        // A swipe turns the page as well.
        let middle = app.windows.firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.6, dy: 0.5))
        middle.press(
            forDuration: 0.05, thenDragTo: middle.withOffset(CGVector(dx: -220, dy: 0)), withVelocity: 700,
            thenHoldForDuration: 0)
        play(app, "Knot", "The knot")
        play(app, "Date", "Date")
        XCTAssertTrue(app.staticTexts["Sunday 14 June, 19:41"].waitForExistence(timeout: 5))
        play(app, "Whole picture", "Whole picture")
        play(app, "Back", "Give it back", timeout: 50)
        play(app, "Johan", "Johan", timeout: 60)
        play(app, "Plain", "Just ask them to ring", timeout: 40)
        XCTAssertTrue(app.buttons["Try Sara"].waitForExistence(timeout: 60))
        app.terminate()
    }

    /// And for those who went straight to Maj: her old tin.
    @MainActor
    func testAskingTin() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["--asking-test", "--asking-lead=tin", "--asking-from=wall"]
        app.launch()
        play(app, "Friday", "Read it", timeout: 70)
        play(app, "Read", "Give it back")
        play(app, "Maj", "Ask Maj", timeout: 30)
        let piece = app.buttons["Slide it off the lid"].firstMatch, lid = app.buttons["Tilt the lid"].firstMatch
        XCTAssertTrue(piece.waitForExistence(timeout: 70))
        // The view comes down over the counter by itself.
        Thread.sleep(forTimeInterval: 2)
        play(app, "Tin", nil)
        // One of them with a finger, the others by a touch.
        let float = piece.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5))
        float.press(
            forDuration: 0.05, thenDragTo: float.withOffset(CGVector(dx: -150, dy: 20)), withVelocity: 260,
            thenHoldForDuration: 0.1)
        play(app, "Drawn", nil)
        for _ in 0..<8 where !lid.exists {
            if piece.waitForExistence(timeout: 6) { piece.tap() }
        }
        play(app, "Light", "Tilt the lid", timeout: 10)
        play(app, "Further", "Tilt the lid", timeout: 20)
        play(app, "He only asked", "He only asked", timeout: 50)
        play(app, "Back", "Let’s go back", timeout: 20)
        XCTAssertTrue(app.buttons["Sara"].waitForExistence(timeout: 60))
        app.terminate()
    }

    @MainActor
    private func play(
        _ app: XCUIApplication, _ title: String, _ button: String?, timeout: Double = 20
    ) {
        if let button {
            let item = app.buttons[button].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: timeout), button)
            let image = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            image.name = "Before " + title
            image.lifetime = .keepAlways
            add(image)
            item.tap()
        }
        let image = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        image.name = title
        image.lifetime = .keepAlways
        add(image)
    }
}
