import Testing

@testable import Kitchen

struct CadenceTests {
  /// A screen that keeps to the delay it began with, and tells about a picture once it is shown.
  private func play(_ delay: Double, pictures: Int = 300, slips: Set<Int> = []) -> (holds: [Double], delay: Double) {
    var beat = Cadence.Beat()
    var delay = delay
    var waiting: [(picture: Int, at: Double, delay: Double)] = []
    var holds: [Double] = []
    for i in 0..<pictures {
      let now = Double(i) * Cadence.Beat.interval
      while let first = waiting.first, first.at <= now {
        beat.shown(first.picture, after: first.delay)
        waiting.removeFirst()
      }
      let (picture, hold) = beat.next()
      holds.append(hold)
      delay += hold - Cadence.Beat.interval
      let this = delay + (slips.contains(i) ? 1.0 / 240 : 0)
      waiting.append((picture, now + this, this))
    }
    return (holds, delay)
  }

  @Test("A hurried start is moved back once, by one longer picture")
  func hurried() {
    let run = play(0.0334)
    #expect(run.holds.filter { $0 > Cadence.Beat.interval }.count == 1)
    #expect(run.holds.prefix(5).contains { $0 > Cadence.Beat.interval })
    #expect(abs(run.delay - 0.0501) < 0.0001)
  }

  @Test("A start with time to spare is left alone", arguments: [0.0418, 0.0501, 0.0667])
  func unhurried(delay: Double) {
    #expect(play(delay).holds.allSatisfy { $0 == Cadence.Beat.interval })
  }

  @Test("Pictures that slip a little do not hide a hurried start")
  func slipping() {
    let run = play(0.0334, slips: [0, 1, 2, 5, 8])
    #expect(run.holds.filter { $0 > Cadence.Beat.interval }.count == 1)
    #expect(run.delay > 0.050)
  }
}
