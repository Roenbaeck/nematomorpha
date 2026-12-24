import AVFoundation
import Metal
import Testing
import simd

@testable import Kitchen

@Test func fullOpening() throws {
  var story = PierSequence()
  #expect(story.phase == .message)
  story.act(.record)
  #expect(!story.viewingFilm)
  story.act(.lower)
  #expect(story.caption == "They’re prescription now.")
  story.act(.walk)
  story.advance(by: 3.64)
  #expect(story.phase == .bend)
  story.act(.walk)
  story.advance(by: 3.64)
  #expect(story.phase == .tip)
  story.act(.photo)
  story.act(.look(-PierSequence.offset + SIMD2(0.01, 0)))
  #expect(story.phase == .settle)
  story.advance(by: 0.65)
  #expect(story.phase == .ready)
  #expect(story.shot.look == .zero)
  story.act(.record)
  story.advance(by: 2, audio: 4.7)
  #expect(story.frame == 141)
  let original = story.shot
  story.act(.pause)
  story.advance(by: 4, audio: 9)
  #expect(original == story.shot)
  story.act(.pause)
  story.advance(by: 1, audio: 14)
  #expect(story.phase == .review)
  #expect(story.saved?.asset == PierFilm.version)
  story.act(.seek(141))
  #expect(story.shot == original)
  story.act(.seek(-34))
  #expect(story.frame == 0)
  story.act(.seek(518))
  #expect(story.frame == 419)
  for i in 0..<420 {
    story.act(.seek(i))
    #expect(story.frame == i)
    story.act(.keep)
    #expect(story.saved?.selected == i)
    story.act(.chooseAgain)
  }
  story.act(.seek(221))
  story.act(.zoom(.init(0.01, 0.07)))
  story.act(.keep)
  #expect(story.shot.zoom == 1)
  let data = try JSONEncoder().encode(story.saved)
  let saved = try JSONDecoder().decode(PierFilm.self, from: data)
  var reopened = PierSequence(saved: saved)
  reopened.act(.archive)
  #expect(reopened.shot == story.shot)
  reopened.act(.play)
  reopened.advance(by: 8)
  #expect(reopened.frame == 419)
  #expect(reopened.saved?.selected == 221)
}

@Test func openingTakeAndHatch() throws {
  for (name, seconds) in [
    ("Take", 14.0), ("Walk", 3.64), ("Goggles", 1.84), ("Approval", 3.04), ("Ambience", 24),
  ] {
    let a = try AVAudioPlayer(contentsOf: Resources.url("Pier/\(name).m4a"))
    #expect(abs(a.duration - seconds) < 0.002)
  }
  #expect(PierShot(take: 0).hatch > PierShot(take: 1).hatch)
  #expect(PierShot(take: 3).hatch == PierShot(take: 4).hatch)
  #expect(PierShot(take: 4).hatch < PierShot(take: 5).hatch)
  #expect(PierShot(take: 5).hatch < PierShot(take: 5.72).hatch)
  #expect(PierShot(take: 6).hatch == PierShot(take: 14).hatch)
  let poses = try Data(contentsOf: Resources.url("Pier/Motion.bin"))
  #expect(poses.count == 1172 * 28 * 64)
  poses.withUnsafeBytes { bytes in
    let values = bytes.bindMemory(to: Float.self)
    #expect(values.allSatisfy { $0.isFinite })
    func height(_ frame: Int, _ joint: Int) -> Float {
      (values[(frame * 28 + joint) * 16 + 14])
    }
    for i in 120...180 {
      for foot in [14, 25] {
        #expect(abs(height(i, foot) - 0.441) < 0.021)
      }
    }
    #expect(height(315, 0) > 0.74)
    #expect(height(360, 0) < -1.60)
    #expect(height(419, 0) > -1.30)
  }
}

/// However quickly the player acts, she never jumps from one pose to another, and her feet
/// stay on the boards until she backs off for the run-up.
@Test(arguments: [0.0, 0.2, 1.1, 2.9, 9.4]) func unbrokenMovement(patience: Double) throws {
  let performance = try PierPerformance(
    Data(contentsOf: Resources.url("Pier/Motion.bin")),
    index: Data(contentsOf: Resources.url("Pier/Motion.json")))
  let rest = performance.rest
  var story = PierSequence()
  var before: [SIMD3<Float>]?
  var speed = [SIMD3<Float>](repeating: .zero, count: rest.count)
  func step() {
    story.advance(by: 1 / 30.0)
    let pose = performance.pose(story.shot.cues)
    let joints = rest.indices.map { j -> SIMD3<Float> in
      let p = pose[j] * SIMD4(rest[j], 1)
      return SIMD3(p.x, p.y, p.z)
    }
    if let before {
      for j in rest.indices {
        let now = joints[j] - before[j]
        // 0.13 m within a thirtieth of a second is a sharper change than any gesture here.
        #expect(
          simd_length(now - speed[j]) < 0.13,
          "joint \(j) in \(story.phase) at \(story.elapsed)")
        speed[j] = now
      }
    }
    before = joints
    if story.phase != .recording || story.position < 6.5 {
      for foot in [14, 25] { #expect(joints[foot].z > 0.49 && joints[foot].z < 0.68) }
    }
  }
  func wait(_ seconds: Double) { for _ in 0..<Int(seconds * 30) { step() } }
  func walk() {
    story.act(.walk)
    while [.walkOut, .walkAcross].contains(story.phase) { step() }
    wait(patience)
  }
  wait(1)
  story.act(.lower)
  wait(patience)
  walk()
  walk()
  story.act(.photo)
  story.act(.assist)
  while story.phase != .ready { step() }
  wait(patience)
  story.act(.record)
  while story.phase == .recording && story.position < 13.9 { step() }
  #expect(story.position > 13.8)
}

@MainActor @Test func pierMetalReplay() throws {
  guard MTLCreateSystemDefaultDevice() != nil else { return }
  let renderer = try PierRenderer()
  let d = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .bgra8Unorm, width: 512, height: 240, mipmapped: false)
  d.storageMode = .shared
  d.usage = .renderTarget
  let t = try #require(renderer.device.makeTexture(descriptor: d))
  func render(_ input: PierShot) throws -> Data {
    try renderer.render(into: t, shot: input)
    var data = Data(count: t.width * t.height * 4)
    data.withUnsafeMutableBytes {
      t.getBytes(
        $0.baseAddress!, bytesPerRow: t.width * 4, from: MTLRegionMake2D(0, 0, t.width, t.height),
        mipmapLevel: 0)
    }
    return data
  }
  let clue = try render(.init(take: 4.8))
  let leap = try render(.init(take: 10.47))
  let splash = try render(.init(take: 11.22))
  #expect(clue != leap)
  #expect(leap != splash)
  let replay = try render(.init(take: 4.8))
  #expect(clue == replay)
  for name in ["Family", "Filmstrip"] {
    #expect(try Data(contentsOf: Resources.url("Pier/\(name).jpg")).count > 2048)
  }
}
