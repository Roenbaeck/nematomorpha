import AVFoundation
import Foundation
import Testing
import simd

@testable import Kitchen

private func morning(_ from: MorningProgress = .init()) throws -> MorningSequence {
  MorningSequence(script: try Line.load("Morning/Lines.json"), from: from)
}

private extension MorningSequence {
  mutating func waitForChoices() {
    for _ in 0..<650 {
      if !options.isEmpty || finished { return }
      advance(by: 0.1)
    }
    Issue.record("No next action at \(beat)")
  }
  mutating func choose(_ action: MorningChoice) throws {
    waitForChoices()
    try #require(options.contains(action), "\(beat) did not offer \(action)")
    act(action)
  }
}

private enum Visit: CaseIterable { case pierFirst, kioskFirst, skip }
private enum Topic: CaseIterable { case man, question, hatch }

@Test(arguments: [false, true], Visit.allCases)
private func morningRoutes(calls: Bool, route: Visit) throws {
  for topic in Topic.allCases {
    var day = try morning()
    day.act(.calls)
    #expect(day.beat == .bed)
    try day.choose(calls ? .calls : .walk)
    try day.choose(.lake)
    #expect(day.shot.people.contains { $0.id == "elin" } == !calls)
    #expect(!day.options.contains(.leave))

    func pier() throws {
      try day.choose(.pier)
      try day.choose(.inspect)
      try day.choose(.landing)
      day.act(.trace)
      #expect(day.beat == .landing)
      day.waitForChoices()
      #expect(!day.progress.rope)
      let aspect: Float = 2.16
      #expect(!day.strand(at: .init(0.9, 0.9), aspect: aspect))
      for _ in 0...1 {
        let q = try #require(day.shot.sight(aspect: aspect).point(.init(-1.16, 5.83, -0.01)))
        #expect(day.strand(at: q, aspect: aspect))
        day.act(.look(.init(-0.08, 0.1)))
      }
      try day.choose(.trace)
      if calls {
        try day.choose(.pickUp)
        try day.choose(.message)
      } else {
        try day.choose(.stand)
        try day.choose(.answer)
      }
      day.waitForChoices()
      #expect(day.progress.rope)
      #expect(day.progress.lead == (calls ? .witness : .place))
      #expect(day.track.heard("wish") == !calls)
      #expect(day.track.heard("blind") == calls)
    }

    if route == .pierFirst { try pier() }
    try day.choose(.kiosk)
    try day.choose(.push)
    try day.choose(.push)
    day.waitForChoices()
    #expect(day.options == [.man, .question, .hatch])
    switch topic {
    case .man:
      try day.choose(.man)
      try day.choose(.question)
    case .question: try day.choose(.question)
    case .hatch: try day.choose(.hatch)
    }
    day.waitForChoices()
    #expect(day.options.contains(.phone))
    #expect(day.shot.take == -1)
    #expect(!day.options.contains(.chairs))
    #expect(day.track.heard("asked") && day.track.heard("look"))
    if !day.progress.man { try day.choose(.man) }
    try day.choose(.again)
    try day.choose(.chairs)
    #expect(day.track.heard("somebody") && day.track.heard("counter"))
    if route == .kioskFirst { try pier() }
    try day.choose(.leave)
    if calls && route == .skip {
      try day.choose(.pickUp)
      try day.choose(.message)
    }
    day.waitForChoices()
    #expect(day.finished && day.progress.chairs)
    #expect(day.heard.isEmpty)
    #expect(day.progress.rope == (route != .skip))
    #expect(day.progress.lead == (calls ? .witness : route == .skip ? nil : .place))
    #expect(day.track.heard("called") == calls)
    #expect(!day.progress.showedRise && !day.progress.showedDescent)
    let copy = try JSONDecoder().decode(MorningProgress.self, from: JSONEncoder().encode(day.progress))
    #expect(copy == day.progress)
  }
}

@Test func paintedHatchNeedsTwoPushes() throws {
  var day = try morning(.init(stop: .kiosk))
  day.waitForChoices()
  day.act(.lift(0.01, released: false))
  day.act(.lift(0.08, released: false))
  day.advance(by: 0.06)
  #expect(day.heard.contains { $0.name == "Scrape" })
  day.act(.lift(0.5, released: true))
  #expect(!day.stuck)
  day.act(.lift(8, released: false))
  let jam = day.shot.hatch
  #expect(jam > 1 && jam < 1.55)
  day.act(.lift(8, released: true))
  #expect(day.stuck)
  day.act(.push)
  #expect(day.shot.hatch == jam)
  day.waitForChoices()
  day.act(.lift(0.32, released: true))
  #expect(day.shot.hatch == jam)
  day.act(.lift(1, released: true))
  day.advance(by: 0.05)
  #expect(day.shot.hatch == 1.55)
  #expect(day.heard.filter { $0.name == "Catches" }.count == 1)
  day.waitForChoices()
  #expect(day.beat == .ask)
}

@Test func majOnlyConfirmsTheFrameSheSees() throws {
  var day = try morning(.init(stop: .ask, story: true))
  try day.choose(.phone)
  #expect(day.shot == PierShot(take: 0))
  day.act(.play)
  day.advance(by: 0.9)
  let voice = try #require(day.heard.first { $0.name == "Recording" })
  day.advance(by: 0.1)
  #expect(day.heard.contains(voice))
  for (frame, answer) in [(31, "down"), (115, "unclear"), (150, "up"), (138, "up"), (340, "unclear")] {
    day.act(.seek(frame))
    #expect(day.shot == PierShot(take: PierFilm.time(frame)))
    #expect(!day.playing)
    try day.choose(.show)
    day.act(.seek(10))
    #expect(day.frame == frame)
    #expect(day.track.coming.map(\.name) == ["show", answer])
    day.waitForChoices()
    #expect(day.track.finished?.name == answer)
  }
  day.act(.seek(Int.max))
  #expect(day.frame == 419)
  day.act(.play)
  day.advance(by: 14.1)
  #expect(!day.playing && day.frame == 419)
  try day.choose(.back)
  let restored = try morning(day.progress)
  #expect(restored.progress.showedDescent && restored.progress.showedRise)
  #expect(restored.progress.riseFrame == 138)
  #expect(restored.options == [.man, .again, .phone])
}

@Test func morningAssetsAndCheckpoints() throws {
  let script = try Line.load("Morning/Lines.json")
  for (key, line) in script {
    let source = try AVAudioPlayer(contentsOf: Resources.url("Morning/\(key).m4a"))
    #expect(abs(source.duration - line.seconds) < 0.01)
    #expect(!line.mouth.isEmpty)
  }
  for path in MorningSequence.sounds.values {
    let sound = try AVAudioPlayer(contentsOf: Resources.url(path + ".m4a"))
    #expect(sound.duration > 0.1)
  }
  for stop: MorningProgress.Stop in [.bed, .sign, .shore, .board, .landing, .pier, .kiosk, .ask, .chairs, .end] {
    var state = MorningProgress(stop: stop, plan: .calls)
    if stop == .pier {
      state.lead = .witness
      state.rope = true
    }
    var day = try morning(state)
    day.waitForChoices()
    #expect(day.finished || !day.options.isEmpty)
    #expect(day.shot.take < 0)
    if stop == .pier { #expect(day.options == [.kiosk]) }
  }
}
