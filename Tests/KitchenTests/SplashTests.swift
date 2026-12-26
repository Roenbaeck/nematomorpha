import AVFoundation
import Foundation
import Metal
import Testing
import simd

@testable import Kitchen

private func scene6(_ kept: Int = 315, morning: MorningProgress = .init(stop: .end),
                    stop: SplashProgress.Stop = .search) throws -> SplashSequence {
  let saved = SplashProgress(film: PierFilm(selected: kept), morning: morning, stop: stop)
  return SplashSequence(script: try SplashSequence.script(), from: saved)
}

private extension SplashSequence {
  mutating func mark(_ detail: JumpComparison.Detail, aspect: Float = 2.16) {
    let pose = JumpComparison.figure(frame)
    let p: SIMD2<Float> = switch detail {
    case .hatch: JumpComparison.hatch
    case .elin: pose
    case .elsewhere: .init(0.42, 0.81)
    }
    let viewport = JumpComparison.Viewport(frame: frame, aspect: aspect, split: slow)
    act(.touch(viewport.screenPoint(p, right: detail == .elin), aspect: aspect))
  }

  mutating func wait(until beat: Beat) throws {
    for _ in 0..<650 {
      if self.beat == beat && !track.talking { return }
      advance(by: 0.1)
    }
    try #require(self.beat == beat && !track.talking, "Stalled during \(self.beat), expected \(beat)")
  }
}

@Test func elinHitsTrackHerHandsAndFeet() {
  // At 4 s both hands have come out to either side. At 8 s she is well up the pier.
  #expect(JumpComparison.detail(.init(0.552, 0.304), at: 120) == .elin)
  #expect(JumpComparison.detail(.init(0.768, 0.38), at: 120) == .elin)
  #expect(JumpComparison.detail(.init(0.65, 0.76), at: 152) == .elin)
  #expect(JumpComparison.detail(.init(0.65, 0.76), at: 244) == .elsewhere)
  #expect(JumpComparison.detail(.init(0.539, 0.67), at: 244) == .elin)
}

@Test func bothDetailsMustAgreeInOneFrame() throws {
  let start = try scene6()
  for frame in 0..<PierFilm.count {
    for first in [JumpComparison.Detail.hatch, .elin] {
      var scene = start
      scene.act(.seek(frame))
      scene.mark(first)
      scene.mark(first == .elin ? .hatch : .elin)
      #expect(scene.beat == .hold && scene.pins.count == 2)
      let expected: JumpComparison.Result = frame < 120 ? .closing : frame < 304 ? .found : .noise
      #expect(scene.hint == expected)
      scene.advance(by: 0.83)
      #expect(scene.progress.comparison == (expected == .found ? frame : nil))
      #expect(scene.frame == (expected == .found ? 102 : frame))
    }
  }
}

@Test(arguments: [Float(4)/3, Float(16)/9, Float(2.16)])
func filmCoordinates(aspect: Float) throws {
  var scene = try scene6(145)
  scene.mark(.elin, aspect: aspect)
  scene.mark(.elin, aspect: aspect)
  #expect(scene.pins.isEmpty)
  scene.mark(.elin, aspect: aspect)
  scene.act(.undo)
  #expect(scene.pins.isEmpty)
  scene.mark(.elin, aspect: aspect)
  scene.act(.seek(146))
  scene.mark(.hatch, aspect: aspect)
  #expect(scene.beat == .search && scene.pins.count == 1)
  scene.act(.play)
  scene.advance(by: 0.6)
  #expect(scene.playing && scene.frame == 164 && scene.pins.isEmpty)
  scene.mark(.hatch, aspect: aspect)
  #expect(!scene.playing && scene.pins.isEmpty)
  scene.mark(.hatch, aspect: aspect)
  scene.act(.remember)
  scene.act(.listen)
  scene.advance(by: 0.3)
  #expect(scene.track.line?.line.who == "maj")
  scene.act(.back)
  #expect(!scene.track.talking && !scene.progress.heardMaj)
  #expect(scene.pins.count == 1 && scene.frame == 164)
  scene.act(.remember)
  scene.act(.listen)
  try scene.wait(until: .memory)
  #expect(scene.progress.heardMaj)
  scene.act(.back)
  scene.mark(.elin, aspect: aspect)
  try scene.wait(until: .first)
  #expect(scene.progress.comparison == 164 && scene.pins.isEmpty)
}

@Test func slowMotionWaitsForTwoMisses() throws {
  var scene = try scene6()
  for (n, frame) in [54, 337].enumerated() {
    scene.act(.slow)
    #expect(!scene.slow)
    scene.act(.seek(frame))
    scene.mark(.hatch)
    scene.mark(.elin)
    scene.act(.seek(150))
    #expect(scene.frame == frame)
    scene.advance(by: 1.12)
    scene.advance(by: 0.28)
    #expect(scene.track.line?.voice.name == (n == 0 ? "closing" : "noise"))
    try scene.wait(until: .search)
    #expect(scene.progress.comparison == nil && scene.progress.attempts == n+1)
  }
  scene.act(.slow)
  scene.advance(by: 4.4)
  #expect(scene.playing && scene.frame == 150)
  let voice = try #require(scene.heard.first { $0.name == "Slow" })
  #expect(abs(scene.now-voice.since-10) < 0.001)
  scene.act(.normal)
  #expect(!scene.slow && !scene.playing && scene.frame == 150)
  scene.act(.slow)
  scene.act(.seek(175))
  scene.mark(.elin)
  scene.mark(.hatch)
  try scene.wait(until: .first)
  #expect(!scene.slow && scene.clean && scene.playing && scene.pins.isEmpty)
  #expect(scene.progress.comparison == 175 && scene.frame == 102)
  #expect(scene.heard.contains { $0.name == "Recording" })
  #expect(!scene.heard.contains { $0.name == "Slow" })
}

@Test func showingMajDoesNotOverwriteTheFamilyPhoto() throws {
  var scene = try scene6(327, morning: .init(stop: .end, showedRise: true, riseFrame: 135))
  #expect(scene.learnedAtKiosk && scene.frame == 327)
  scene.act(.earlier)
  #expect(scene.beat == .first && scene.progress.comparison == 135)
  #expect(scene.progress.film.selected == 327 && scene.progress.familyStill == nil)
  var legacy = try scene6(0, morning: .init(stop: .end, showedRise: true))
  legacy.act(.earlier)
  #expect(legacy.beat == .first && legacy.progress.comparison == 151)
  var closed = try scene6(18, morning: .init(stop: .end, showedDescent: true))
  closed.act(.earlier)
  #expect(closed.beat == .search && closed.progress.comparison == nil)
  closed.act(.seek(160))
  closed.mark(.hatch)
  closed.mark(.elsewhere)
  #expect(closed.hint == .both)
}

@Test(arguments: [MorningProgress.Plan.walk, .calls], [0, 303, 304, 313, 327, 328, 419])
func beforeSplashRoutes(plan: MorningProgress.Plan, kept: Int) throws {
  let morning = MorningProgress(stop: .end, plan: plan, rope: true, man: true, story: true, cups: true,
                                chairs: true, showedDescent: true)
  var scene = try scene6(kept, morning: morning, stop: .arrival)
  scene.act(.open)
  #expect(scene.beat == .arrival)
  try scene.wait(until: .arrival)
  #expect(scene.track.heard("door") == (plan == .calls))
  #expect(scene.track.heard("wall") == (plan == .walk))
  scene.act(.open)
  #expect(scene.frame == kept)
  scene.act(.seek(245))
  scene.mark(.elin)
  scene.mark(.hatch)
  try scene.wait(until: .first)
  #expect(scene.progress.comparison == 245)
  let resume = SplashSequence(script: scene.track.script, from: scene.progress)
  #expect(resume.clean && resume.frame == 102 && resume.pins.isEmpty)
  for n in 1...2 {
    scene.act(.seek(0))
    scene.act(.give)
    #expect(scene.frame == 102 && scene.clean && scene.playing)
    scene.advance(by: 8.84)
    #expect(scene.clean && scene.frame == 367)
    if n == 1 {
      try scene.wait(until: .again)
      #expect(scene.track.heard("again"))
      scene.act(.replay)
    }
  }
  try scene.wait(until: .standing)
  #expect(scene.track.heard("rising") && scene.track.heard("bythen") && scene.track.heard("standing"))
  scene.act(.give)
  try scene.wait(until: .watches)
  #expect(scene.frame == 0 && scene.playing)
  scene.advance(by: 13.98)
  #expect(scene.beat == .watches && scene.frame == 419)
  try scene.wait(until: .question)
  #expect(scene.track.heard("who") && !scene.playing)
  scene.act(plan == .calls ? .only : .unknown)
  try scene.wait(until: .mum)
  #expect(scene.track.heard("certain") && scene.track.heard("mum"))
  scene.act(.photo)
  #expect(scene.frame == kept)
  scene.act(.send)
  #expect(scene.progress.familyStill == nil)
  let good = (304...327).contains(kept)
  try scene.wait(until: .ready)
  #expect(scene.track.heard("feet") == good)
  #expect(scene.track.heard("chance") == !good && scene.track.heard("instead") == !good)
  #expect(scene.frame == (good ? kept : 315))
  scene.act(.send)
  #expect(scene.beat == .shared && scene.progress.familyStill == scene.frame)
  #expect(scene.progress.comparison == 245 && scene.progress.film.selected == kept)
  #expect(scene.progress.morning == morning)
  let name = "SplashTests." + UUID().uuidString
  let store = try #require(UserDefaults(suiteName: name))
  defer { store.removePersistentDomain(forName: name) }
  scene.progress.save(to: store)
  let saved = try #require(SplashProgress.load(from: store))
  #expect(saved == scene.progress)
  var closed = SplashSequence(script: scene.track.script, from: saved)
  #expect(closed.beat == .shared && closed.frame == scene.frame)
  closed.act(.away)
  #expect(closed.finished && closed.heard.isEmpty)
}

@MainActor @Test func splashDecoderKeepsTheOriginalSeparate() async throws {
  guard let device = MTLCreateSystemDefaultDevice() else { return }
  let film = try await SplashFilm(device, atHome: true)
  let original = try film.exposure(at: 32)
  let hand = try film.exposure(at: 32, insert: true)
  #expect(original !== hand)
  _ = try film.exposure(at: 77, insert: true)
  for frame in [419, 0, 315, 304, 303, 151, 152, 153, 151, 154, 419] {
    let source = try film.exposure(at: frame)
    #expect(source.texture.width == 1600 && source.texture.height == 900)
    #expect(source.frame == frame)
  }
}

@Test func soundsAndArticulationOfBeforeSplash() throws {
  let script = try SplashSequence.script()
  let faces = try JSONDecoder().decode([String: Performance.Line].self,
    from: Data(contentsOf: Resources.url("Splash/Face.json")))
  for (key, line) in script {
    let source = try AVAudioPlayer(contentsOf: Resources.url(SplashSequence.file(key) + ".m4a"))
    #expect(abs(source.duration - line.seconds) < 0.01)
    if line.who == "elin" {
      let face = try #require(faces[key])
      #expect(face.text == line.text && !face.lips.isEmpty)
    }
  }
  for (name, path) in SplashSequence.sounds {
    let source = try AVAudioPlayer(contentsOf: Resources.url(path + ".m4a"))
    if name == "Recording" { #expect(abs(source.duration - 14) < 0.001) }
    if name == "Slow" { #expect(abs(source.duration - 28) < 0.001) }
    #expect(source.duration > 0)
  }
}
