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
}
