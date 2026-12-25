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
  func render(_ input: PierShot, everything: Bool = false) throws -> Data {
    renderer.skipsUnseen = !everything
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
  // The graphics driver may swap in a faster build of a shader after a few frames, or split a
  // heavy pass, which rounds some pixels differently. A blade of grass can then flip a pixel or
  // two. That is all a replay may change: the very next frame is far off.
  func same(_ a: Data, _ b: Data) -> Bool {
    var total = 0, far = 0
    for (x, y) in zip(a, b) {
      let gap = abs(Int(x) - Int(y))
      if gap > 24 { far += 1 }
      total += gap
    }
    return far <= a.count / 20_000 && Double(total) / Double(a.count) < 0.025
  }
  #expect(same(clue, try render(.init(take: 4.8))))
  #expect(!same(clue, try render(.init(take: 4.8 + 1.0 / 30))))
  // Leaving out what a pass cannot see must not show, wherever the player looks.
  let views =
    [PierShot(take: 4.8), .init(take: 11.22), .init(walk: 1, clock: 3)]
    + (0..<8).map { .init(walk: 0, look: .init(Float($0) * .pi / 4, 0), clock: 3) }
  for view in views {
    #expect(same(try render(view), try render(view, everything: true)), "\(view.walk) \(view.look)")
  }
  for name in ["Family", "Filmstrip"] {
    #expect(try Data(contentsOf: Resources.url("Pier/\(name).jpg")).count > 2048)
  }
}

/// The clue is the serving hatch, so every phone must show all of it, from a side where its change
/// of shape is plain. The kiosk stands with its front to the path and not square to the lens.
@Test func hatchIsInThePicture() throws {
  let layout = try JSONDecoder().decode(
    PierMesh.Layout.self, from: Data(contentsOf: Resources.url("Pier/Pier.json")))
  let h = try #require(layout.hinge)
  let turn = try #require(layout.facing)
  let across = SIMD3<Float>(cos(turn), sin(turn), 0)
  let front = SIMD3<Float>(-sin(turn), cos(turn), 0)
  let hinge = SIMD3<Float>(h[0], h[1], h[2])
  // 16:9 for the smallest phone and 19.5:9 for the others.
  for aspect: Float in [1334.0 / 750, 2622.0 / 1206] {
    for take in stride(from: 0.0, through: 9.6, by: 0.4) {
      let sight = PierShot(take: take).sight(aspect: aspect)
      for side: Float in [-1.27, 1.27] {
        // Its lower edge hangs down to the counter, or stands out over it.
        for corner in [.zero, SIMD3(0, 0, -1.33), front * 1.33] {
          let p = hinge + across * side + corner
          #expect(sight.sees(p, p), "\(aspect) \(take) \(corner)")
        }
      }
    }
  }
  let lens = normalize(SIMD3<Float>(5, 11.67, h[2]) - hinge)
  let angle = acos(dot(lens, front)) * 180 / .pi
  #expect((15...40).contains(angle), "\(angle)")
}

/// The people on the beach are there from the first picture to the last, so nobody turns up from
/// nowhere in the next scene. They never stand in front of the hatch, and the man in the shirt is not
/// among them.
@Test func bathersWereThereAllAlong() throws {
  let layout = try JSONDecoder().decode(
    PierMesh.Layout.self, from: Data(contentsOf: Resources.url("Pier/Pier.json")))
  let h = try #require(layout.hinge), turn = try #require(layout.facing)
  let hinge = SIMD3<Float>(h[0], h[1], h[2]), across = SIMD3<Float>(cos(turn), sin(turn), 0)
  let front = SIMD3<Float>(-sin(turn), cos(turn), 0)
  let acts = try Acts(
    Data(contentsOf: Resources.url("Pier/Acts.bin")),
    index: Data(contentsOf: Resources.url("Pier/Acts.json")))
  let cast = try JSONDecoder().decode(
    Company.self, from: Data(contentsOf: Resources.url("Pier/Cast.json"))).people
  let next = ShallowsSequence(script: try Line.load("Shallows/Lines.json")).shot.people.map(\.id)
  let expected = Set(next).subtracting(["elin", "tomas"])
  for aspect: Float in [1334.0 / 750, 2622.0 / 1206] {
    for take in stride(from: 0.0, through: 9.6, by: 0.4) {
      let shot = PierShot(take: take), sight = shot.sight(aspect: aspect)
      #expect(Set(shot.people.map(\.id)) == expected)
      let hatch = [Float(-1.27), 1.27].flatMap { side in
        [SIMD3<Float>.zero, .init(0, 0, -1.33), front * 1.33].compactMap {
          sight.point(hinge + across * side + $0)
        }
      }
      let low = hatch.reduce(hatch[0], simd_min), high = hatch.reduce(hatch[0], simd_max)
      for person in shot.people {
        let skeleton = Skeleton(rest: cast[person.id]!.rest)
        let body = skeleton.places(try #require(acts.pose(person.acts, on: skeleton)))
        for joint in body {
          // The width of an arm beside the bones.
          guard let p = sight.point(joint) else { continue }
          let clear = p.x < low.x - 0.02 || p.x > high.x + 0.02 || p.y < low.y - 0.03
          #expect(clear, "\(person.id) at \(take)")
        }
      }
    }
  }
  #expect(PierShot(take: 10.5, childhood: true).people.isEmpty)
  // Live, they go on from where they were when she starts to film.
  var play = PierSequence()
  for action: PierAction in [.lower, .walk, .walk, .photo, .assist] {
    play.act(action)
    for _ in 0..<130 { play.advance(by: 1 / 30.0) }
  }
  func places() throws -> [SIMD3<Float>] {
    try play.shot.people.flatMap { person in
      let skeleton = Skeleton(rest: cast[person.id]!.rest)
      return skeleton.places(try #require(acts.pose(person.acts, on: skeleton)))
    }
  }
  #expect(play.phase == .ready)
  var before = try places()
  play.act(.record)
  for _ in 0..<30 {
    play.advance(by: 1 / 30.0)
    let now = try places()
    #expect(zip(now, before).allSatisfy { simd_distance($0, $1) < 0.04 })
    before = now
  }
}
private struct Company: Decodable {
  struct One: Decodable { let rest: [SIMD3<Float>] }
  let people: [String: One]
}

/// Every triangle belongs to exactly one block, and stands inside the box that stands for it.
@Test func blocksHoldTheirTriangles() throws {
  let layout = try JSONDecoder().decode(
    PierMesh.Layout.self, from: Data(contentsOf: Resources.url("Pier/Pier.json")))
  let data = try Data(contentsOf: Resources.url("Pier/Pier.bin"))
  #expect(data.count == layout.vertices * 48 + layout.indices * 4)
  let hinge = try #require(layout.hinge), turn = try #require(layout.facing)
  let pivot = SIMD3(hinge[0], hinge[1], hinge[2])
  let axis = SIMD3(cos(turn), sin(turn), 0)
  var next = 0, crooked = 0
  data.withUnsafeBytes { raw in
    let vertices = raw.bindMemory(to: Float.self)
    let indices = UnsafeRawBufferPointer(rebasing: raw[(layout.vertices * 48)...])
      .bindMemory(to: UInt32.self)
    for part in layout.parts ?? [] {
      #expect(part.first == next)
      for block in part.blocks ?? [] {
        #expect(block.first == next && block.count % 3 == 0)
        next += block.count
        var outside = 0
        for i in block.first..<next {
          let v = Int(indices[i]) * 12
          let p = SIMD3(vertices[v], vertices[v + 1], vertices[v + 2])
          let n = SIMD3(vertices[v + 4], vertices[v + 5], vertices[v + 6])
          if abs(length(n) - 1) > 0.01 { crooked += 1 }
          // The hatch and its stays must fit however far it is open.
          for angle: Float in vertices[v + 11] > 0.5 ? [0, 0.06, 0.36, 1, 1.55] : [0] {
            let q = pivot + simd_quatf(angle: angle, axis: axis).act(p - pivot)
            if any(q .< block.low) || any(q .> block.high) { outside += 1 }
          }
        }
        #expect(outside == 0, "\(part.name) \(block.first)")
      }
      #expect(part.first + part.count == next)
    }
  }
  #expect(crooked == 0)
  #expect(next == layout.indices)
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
