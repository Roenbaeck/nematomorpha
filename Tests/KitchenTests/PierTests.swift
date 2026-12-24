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

/// Any instant of the splash can be drawn alone, so each one has to find all of its drops.
@Test func splashFindsItsDrops() throws {
  let device = try #require(MTLCreateSystemDefaultDevice())
  let splash = try PierSplash(
    device, Data(contentsOf: Resources.url("Pier/Splash.bin")),
    layout: Data(contentsOf: Resources.url("Pier/Splash.json")))
  let count = splash.drops.length / PierSplash.stride
  let lanes = splash.drops.contents().bindMemory(
    to: Float.self, capacity: splash.drops.length / 4)
  let flights = (0..<count).map { i in
    (born: lanes[i * 12 + 3], life: lanes[i * 12 + 8])
  }
  #expect(count > 5000)
  #expect(zip(flights, flights.dropFirst()).allSatisfy { $0.born <= $1.born })
  // Her soles meet the lake at 10.92 s. Nothing leaves it before that.
  #expect(flights[0].born > 10.86)
  #expect(splash.airborne(at: 10.8).isEmpty)
  for frame in 324..<420 {
    let time = Double(frame) / 30
    let found = splash.airborne(at: time)
    for (i, drop) in flights.enumerated()
    where drop.born < Float(time) && Float(time) < drop.born + drop.life {
      #expect(found.contains(i))
    }
  }
  #expect(splash.uniforms(at: 10.7).on == 0)
  #expect(splash.uniforms(at: -1).on == 0)
  #expect(splash.uniforms(at: 14).on == 1)
  #expect(splash.uniforms(at: 14).slice <= splash.uniforms(at: 14).count - 1)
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

/// Giving an order takes no time, whatever the player is busy with, and the latest one counts.
@Test func soundsNeverHoldUpThePicture() async throws {
  let sounds = try Sounds(["Take": Resources.url("Pier/Take.m4a")])
  sounds.volume(0)
  let before = CACurrentMediaTime()
  let outcome = await withCheckedContinuation { result in
    sounds.start("Take", from: 3, joining: true) { result.resume(returning: $0) }
    #expect(sounds.clock("Take").state == .starting)
    sounds.pause("Take")
    #expect(sounds.clock("Take").state == .idle)
    #expect(CACurrentMediaTime() - before < 0.02)
  }
  #expect(outcome == .cancelled)
  #expect(sounds.clock("Take").state == .idle)
}

/// The clock keeps time with the picture that set off when the order was given.
@Test(.timeLimit(.minutes(1))) func soundJoinsThePicture() async throws {
  let sounds = try Sounds(["Take": Resources.url("Pier/Take.m4a")])
  sounds.volume(0)
  let asked = CACurrentMediaTime()
  sounds.start("Take", from: 3, joining: true)
  try await Task.sleep(for: .milliseconds(500))
  _ = sounds.clock("Take")
  try await Task.sleep(for: .milliseconds(200))
  let now = CACurrentMediaTime()
  let clock = sounds.clock("Take", at: now)
  // A Mac with its lid closed has nothing to play through.
  guard clock.state == .playing, clock.time > 3.3 else { return }
  #expect(abs(clock.time - (3 + now - asked)) < 0.15)
  sounds.pause("Take")
  let held = sounds.clock("Take", at: now + 5)
  #expect(held.state == .idle && abs(held.time - clock.time) < 0.1)
}

#if os(iOS)
  /// The lake and her line are heard again once a declined call or an alarm lets go of the
  /// sound, without the player having to do anything.
  @Test(.timeLimit(.minutes(1))) @MainActor func lakeReturnsAfterInterruption() async throws {
    guard MTLCreateSystemDefaultDevice() != nil else { return }
    let player = PierPlayer()
    let sounds = try #require(player.sounds)
    sounds.volume(0)
    func settles(_ state: Sounds.State, _ name: String = "Ambience") async throws -> Bool {
      for _ in 0..<40 {
        // The first reading may be from before; it asks for a new one.
        _ = sounds.clock(name)
        try await Task.sleep(for: .milliseconds(50))
        if sounds.clock(name).state == state { return true }
      }
      return false
    }
    let session = AVAudioSession.sharedInstance()
    func tell(_ type: AVAudioSession.InterruptionType) {
      NotificationCenter.default.post(
        name: AVAudioSession.interruptionNotification, object: session,
        userInfo: [AVAudioSessionInterruptionTypeKey: type.rawValue])
    }
    player.perform(.lower)
    // A Mac with its lid closed has nothing to play through.
    guard try await settles(.playing) else { return }

    // Taking the session away stops the players, as a call does.
    try? session.setActive(false)
    tell(.began)
    #expect(try await settles(.idle))
    #expect(try await settles(.idle, "Goggles"))
    tell(.ended)
    #expect(try await settles(.playing))
    #expect(try await settles(.playing, "Goggles"))

    // It stays quiet while the player is in another app.
    player.activity(false)
    tell(.ended)
    try await Task.sleep(for: .milliseconds(300))
    #expect(try await settles(.idle))
  }
#endif
