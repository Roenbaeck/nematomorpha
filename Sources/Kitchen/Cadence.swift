import MetalKit
import os

/// Holds every picture for its thirtieth of a second, with time to spare.
///
/// The phone keeps to the delay a scene happens to start with. It shows a picture 34, 51 or 67 ms
/// after it was drawn. At 34 ms nothing is left over, because the GPU slows down until a picture
/// takes nearly the whole interval. About one in ten then came 4 to 12 ms early or late on
/// iPhone 16 Pro. One picture held a little longer moves all that follow to 51 ms.
final class Cadence: Sendable {
  struct Beat {
    static let interval = 1.0 / 30
    /// Two refreshes at 120 Hz and one at 60 Hz.
    static let pause = 1.0 / 60
    static let least = 0.040
    private var count = 0
    private var moved = 0
    private var hurried = false

    /// How long the picture before this one has to stay.
    mutating func next() -> (picture: Int, hold: Double) {
      count += 1
      guard hurried else { return (count, Self.interval) }
      hurried = false
      moved = count
      return (count, Self.interval + Self.pause)
    }

    /// Pictures already on their way when the beat moved say nothing about the new delay.
    mutating func shown(_ picture: Int, after delay: Double) {
      if picture >= moved { hurried = delay < Self.least }
    }
  }

  private let beat = OSAllocatedUnfairLock(initialState: Beat())

  #if !targetEnvironment(simulator)
    /// `drawn` is when the picture was begun, on the clock of `CACurrentMediaTime`.
    func present(_ drawable: CAMetalDrawable, on command: MTLCommandBuffer, drawn: Double) {
      let (picture, hold) = beat.withLock { $0.next() }
      drawable.addPresentedHandler { [beat] item in
        let time = item.presentedTime
        // A picture that never reached the screen has no time.
        if time > 0 { beat.withLock { $0.shown(picture, after: time - drawn) } }
      }
      command.present(drawable, afterMinimumDuration: hold)
    }
  #endif
}
