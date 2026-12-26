import AVFoundation
import simd
import Metal
import Testing

@testable import Kitchen

@Test func audioMatchesPerformance() throws {
  let score = try Performance.load()
  let audio = try AVAudioPlayer(contentsOf: Resources.url("Kitchen.m4a"))
  let room = try AVAudioPlayer(contentsOf: Resources.url("Room.m4a"))
  #expect(abs(score.duration - audio.duration) < 0.001)
  #expect(room.duration > 5)
  #expect(score.lines.count == 14)
  #expect(score.lines.last?.text == "It was moving.")
  #expect(score.line(at: score.choice) == nil)
  #expect(score.line(at: score.silentReply) == nil)
  var end = 0.0
  for line in score.lines {
    #expect(line.start > end && line.start < line.end && line.end <= score.duration)
    #expect(score.line(at: line.start)?.id == line.id)
    #expect(score.line(at: line.end) == nil)
    if line.actor == "elin" {
      #expect(abs(Double(line.lips.count) / 60 - (line.end - line.start)) < 0.02)
      #expect(line.lips.allSatisfy { $0.count == 8 && $0.allSatisfy { $0.isFinite } })
    } else {
      #expect(line.lips.isEmpty)
      #expect(score.uniforms(at: (line.start + line.end) / 2, aspect: 1.8).face.x == 0)
    }
    end = line.end
  }
}

@Test(arguments: [true, false]) func conversation(ask: Bool) throws {
  let score = try Performance.load()
  var scene = Timeline()
  scene.play()
  scene.tick(21.3, score: score)
  scene.pause()
  scene.tick(33, score: score)
  #expect(scene.time == 21.3)
  scene.play()
  scene.tick(score.choice + 0.03, score: score)
  #expect(scene.phase == .choice)
  #expect(scene.time == score.choice)
  scene.tick(47, score: score)
  #expect(scene.time == score.choice)
  scene.answer(ask: ask, score: score)
  #expect(scene.phase == .playing)
  let remaining = score.lines.filter { $0.start > scene.time }.map(\.id)
  #expect(remaining == (ask ? ["ask", "opened", "moving"] : ["moving"]))
  scene.tick(42, score: score)
  #expect(score.line(at: scene.time)?.id == "moving")
  scene.tick(score.duration, score: score)
  #expect(scene.phase == .ended)
  scene.play()
  #expect(scene.time == 0 && !scene.answered)
}

@Test @MainActor func renderPhone() throws {
  guard MTLCreateSystemDefaultDevice() != nil else { return }
  let stage = try KitchenRenderer()
  let desc = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .bgra8Unorm, width: 852, height: 393, mipmapped: false)
  desc.usage = .renderTarget
  desc.storageMode = .shared
  let texture = try #require(stage.device.makeTexture(descriptor: desc))
  for (time, focus, waiting) in [
    (0.0, 0.0, 0.0), (1.41, 0, 0), (10.96, 0, 0), (24, 1, 0),
    (stage.performance.choice, 0, 3), (42.26, 0, 0), (43, 0, 0),
  ] {
    try stage.render(into: texture, time: time, focus: Float(focus), waiting: waiting)
    var sample: UInt32 = 0
    texture.getBytes(&sample, bytesPerRow: 4, from: MTLRegionMake2D(426, 170, 1, 1), mipmapLevel: 0)
    #expect(sample & 0x00ff_ffff != 0)
  }
}

@Test func facialPerformance() throws {
  let score = try Performance.load()
  func at(_ seconds: Double) -> Uniforms {
    score.uniforms(at: seconds, aspect: 16.0 / 9.0)
  }
  // "was moving" on the recorded take. S, M, OO, V, then IH.
  #expect(at(42.08).face.x > 0.05)
  #expect(at(42.18).face.x < 0.01)
  #expect(at(42.18).muscle.y > 0.7)
  #expect(at(42.29).face.z > 0.6)
  #expect(at(42.39).speech.x > 0.95)
  #expect(at(42.48).muscle.x > at(42.29).muscle.x)
  #expect(at(42.48).speech.x < 0.03)
  // Tongue contacts differ for the TH in "thought" and L in "looking".
  #expect(at(14.48).speech.z < -0.5)
  #expect(at(10.89).speech.z > 0.5)
  #expect(at(20.35).speech.x > 0.9)  // "face"
  #expect(at(24.02).muscle.y > 0.6)  // "back"
  #expect(at(32.4).gesture.x > at(43.26).gesture.x)
  #expect(at(1.41).face.y > 0.95)
  #expect(at(1.57).face.y == 0)
  #expect(at(34.87).muscle.y > at(43.26).muscle.y)
  let held = score.uniforms(at: score.choice, aspect: 1.8, waiting: 2.2)
  var resumed = at(score.silentReply)
  let target = resumed.muscle
  resumed.resume(from: held, progress: 0)
  #expect(resumed.muscle == held.muscle)
  #expect(resumed.face.y == held.face.y)
  resumed = at(score.silentReply)
  resumed.resume(from: held, progress: 1)
  // SIMD interpolation can round by a few ULPs at the end of the fade.
  #expect(simd_length(resumed.muscle - target) < 0.000001)
  #expect(at(0).saturday == .zero)
  #expect(MemoryLayout<Uniforms>.stride == 9 * MemoryLayout<SIMD4<Float>>.stride)
}
