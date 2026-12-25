import XCTest

final class ScreenTests: XCTestCase {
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
        tap("Her hand", timeout: 28)
        XCTAssertTrue(app.buttons["Look up"].waitForExistence(timeout: 3))
        capture("Fingers")
        tap("Look up")
        XCTAssertTrue(app.buttons["What did you do with it?"].waitForExistence(timeout: 23))
        capture("Choice")
        tap("Sit with her")
        XCTAssertTrue(app.staticTexts["It was moving."].waitForExistence(timeout: 7))
        capture("Moving")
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
        shallows(app, "Wading", nil)
        shallows(app, "Beside Elin", "Go over to Elin")
        shallows(app, "Picture", "Show her the picture")
        shallows(app, "Other side", "Look on the other side", timeout: 60)
        shallows(app, "Pointing", "The white board", timeout: 60)
        XCTAssertTrue(app.staticTexts["112"].exists)
        shallows(app, "Running", "Run ashore", timeout: 30)
        shallows(app, "Sign", "The sign")
        shallows(app, "Bicycles", "The person by the bicycles")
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
        shallows(app, "Found", nil)
        app.buttons["Scene options"].tap()
        XCTAssertTrue(app.buttons["Close"].waitForExistence(timeout: 5))
        app.buttons["Close"].tap()
        shallows(app, "Elin", "Elin", timeout: 75)
        shallows(app, "Kitchen", "Go on", timeout: 20)
        XCTAssertTrue(app.buttons["Listen"].waitForExistence(timeout: 20))
        app.terminate()
    }

    @MainActor
    private func shallows(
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
