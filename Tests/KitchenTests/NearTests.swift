import Foundation
import Metal
import Testing
import simd

@testable import Kitchen

private struct NearFiles {
  let index: NearIndex, data: Data
  init(_ name: String) throws {
    index = try JSONDecoder().decode(NearIndex.self, from: Data(contentsOf: Resources.url("Pier/\(name).json")))
    data = try Data(contentsOf: Resources.url("Pier/\(name).bin"))
  }
  func load<T>(_ part: [Int], _ offset: Int, as: T.Type) -> T {
    data.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: part[0] + offset, as: T.self) }
  }
}

/// A damaged or half-written file would read outside a buffer on the GPU, where nothing stops it.
@Test(arguments: Near.met) func nearFilesHoldTogether(who: String) throws {
  let files = try NearFiles(who.capitalized), index = files.index
  let points = index.points[1] / NearIndex.point, moved = index.morphs[1] / (11 * 6)
  #expect(points * NearIndex.point == index.points[1])
  #expect(moved * 66 == index.morphs[1])
  for i in 0..<index.triangles[1] / 4 {
    guard files.load(index.triangles, i * 4, as: UInt32.self) < points else {
      Issue.record("Corner \(i) has no point"); return
    }
  }
  var kinds = Set<UInt8>()
  for i in 0..<points {
    let at = i * NearIndex.point
    let weights = (0..<4).map { Int(files.load(index.points, at + 16 + $0, as: UInt8.self)) }
    let joints = (0..<4).map { Int(files.load(index.points, at + 20 + $0, as: UInt8.self)) }
    let morph = Int(files.load(index.points, at + 36, as: UInt16.self))
    guard weights.reduce(0, +) == 255, joints.allSatisfy({ $0 < Skeleton.joints }), morph == 65535 || morph < moved
    else { Issue.record("Point \(i) is wrong: \(weights) \(joints) \(morph)"); return }
    kinds.insert(files.load(index.points, at + 31, as: UInt8.self))
  }
  #expect(kinds.isSuperset(of: [0, 1, 9, 10, 11]), "skin, eyes and mouth")
  #expect(!kinds.isDisjoint(with: [2, 12, 15]), "something to wear")
  // Every part has less to draw the farther away it is, and lies inside the file.
  for part in index.parts {
    #expect(zip(part.levels, part.levels.dropFirst()).allSatisfy { $0.off < $1.off && $0.count >= $1.count })
    #expect(part.levels.allSatisfy { $0.count % 3 == 0 && $0.first >= 0 && ($0.first + $0.count) * 4 <= index.triangles[1] })
    #expect(part.levels[0].count > 0 && part.level(620).count >= part.level(60).count)
  }
  // Directions fill a square, 16 bits each way. Closed eyes only turn what lies on the lids.
  var turned = 0
  for i in 0..<points where files.load(index.points, i * NearIndex.point + 31, as: UInt8.self) == 0 {
    let at = i * NearIndex.point
    guard files.load(index.points, at + 36, as: UInt16.self) != 65535 else { continue }
    let n = files.load(index.points, at + 12, as: UInt32.self)
    let open = SIMD3<Float>(
      Float(Int32(bitPattern: n << 22) >> 22), Float(Int32(bitPattern: n << 12) >> 22), Float(Int32(bitPattern: n << 2) >> 22))
    let q = SIMD2<Float>(
      Float(files.load(index.points, at + 34, as: UInt16.self)), Float(files.load(index.points, at + 38, as: UInt16.self))
    ) / 65535 * 2 - 1
    var shut = SIMD3(q, 1 - abs(q.x) - abs(q.y))
    if shut.z < 0 {
      shut = SIMD3((1 - abs(q.y)) * (q.x < 0 ? -1 : 1), (1 - abs(q.x)) * (q.y < 0 ? -1 : 1), shut.z)
    }
    let same = simd_dot(simd_normalize(open), simd_normalize(shut))
    if same < 0.9 { turned += 1 }
    let p = files.load(index.points, at + 8, as: Float.self)
    guard same > 0.995 || abs(p - index.eyes[0].z) < 0.035 else { Issue.record("Point \(i) turns with the lids"); return }
  }
  #expect((50...4000).contains(turned), "\(turned) points on the lids")
  // Every hair begins and ends, and no hair reaches into the next.
  let hairs = index.strands[1] / NearIndex.strand
  var open = false
  for i in 0..<hairs {
    let flags = files.load(index.strands, i * NearIndex.strand + 13, as: UInt8.self)
    guard open == (flags & 4 == 0) else { Issue.record("Hair is broken at \(i)"); return }
    open = flags & 8 == 0
    let morph = Int(files.load(index.strands, i * NearIndex.strand + 6, as: UInt16.self))
    guard morph == 65535 || morph < moved else { Issue.record("Hair \(i) follows nothing"); return }
  }
  #expect(!open)
  #expect(index.share.first == index.fine && index.share.last == hairs)
  #expect(zip(index.share, index.share.dropFirst()).allSatisfy(<))
}

/// What the evening lets them put on has to exist in the finer version too, or a shirt would be missing.
@Test func nearPeopleWearWhatTheStoryAsks() throws {
  struct People: Decodable { let people: [String: Cast.Member] }
  let people = try JSONDecoder().decode(People.self, from: Data(contentsOf: Resources.url("Pier/Cast.json"))).people
  let parts = try Dictionary(uniqueKeysWithValues: Near.met.map { ($0, try NearFiles($0.capitalized).index.parts) })
  for (who, parts) in parts {
    let extra = Set(try #require(people[who]).parts.filter { $0.extra == true }.map(\.name))
    #expect(Set(parts.flatMap { [$0.on, $0.off] }).subtracting([""]).isSubset(of: extra), "\(who)")
  }
  var story = EveningSequence(script: try Line.load("Evening/Lines.json")), met: Set<String> = []
  while story.stretch != .end, story.now < 500 {
    if let choice = story.suggestion { story.act(choice) }
    story.advance(by: 1 / 10.0)
    for person in story.shot.people {
      guard let own = parts[person.id] else { continue }
      met.insert(person.id)
      let known = Set(own.map(\.on))
      guard person.wears.isSubset(of: known) else { Issue.record("\(person.id) wears \(person.wears) at \(story.now)"); return }
    }
  }
  #expect(met == Set(Near.met))
}

/// Anders says nothing in the evening.
@Test(arguments: Near.met.filter { $0 != "anders" }) func everyLineHasLips(who: String) throws {
  for scene in who == "maj" ? ["Evening", "Morning"] : ["Evening"] {
    let lines = try Line.load("\(scene)/Lines.json").filter { $0.value.who == who }
    #expect(!lines.isEmpty)
    for (name, line) in lines {
      let lips = try #require(line.lips, "\(scene) \(name)")
      #expect(lips.count == line.mouth.count)
      #expect(lips.map(\.jaw).max()! > 0.15, "They speak in \(scene) \(name)")
      #expect(lips.first!.jaw < 0.1 && lips.last!.jaw < 0.05)
      #expect(line.lips(at: -0.1) == nil && line.lips(at: line.seconds + 1) == nil)
    }
  }
}

/// How well the jaw follows the sound of her lines when it is moved by some frames. Everything is taken from the
/// people a scene shows, as the renderer gets them.
private struct Speech {
  private var heard: [Float] = [], jaw: [Float] = []
  mutating func add(_ people: [Person], _ track: Soundtrack, _ script: [String: Line]) {
    guard let voice = track.voices.first(where: { script[$0.name]?.who == "maj" }), let line = script[voice.name],
      (0..<Double(line.mouth.count) / 30).contains(track.now - voice.since) else { return }
    guard let maj = people.first(where: { $0.id == "maj" }) else { return }
    guard let lips = maj.lips else { Issue.record("\(voice.name) has no lips at \(track.now)"); return }
    heard.append(line.mouth(at: track.now - voice.since))
    jaw.append(lips.jaw)
  }
  func check(_ scene: String) {
    #expect(heard.count > 150, "She speaks for \(heard.count) frames in \(scene)")
    guard heard.count > 150 else { return }
    func likeness(_ late: Int) -> Float {
      let pairs = heard.indices.compactMap { jaw.indices.contains($0 + late) ? SIMD2(heard[$0], jaw[$0 + late]) : nil }
      let mean = pairs.reduce(.zero, +) / Float(pairs.count)
      let (a, b, c) = pairs.reduce((Float(0), Float(0), Float(0))) {
        let d = $1 - mean
        return ($0.0 + d.x * d.x, $0.1 + d.y * d.y, $0.2 + d.x * d.y)
      }
      return c / (a * b).squareRoot()
    }
    let best = (-12...12).max { likeness($0) < likeness($1) }!
    #expect(abs(best) <= 2 && likeness(best) > 0.5, "\(scene): \(best) frames late, \(likeness(best))")
  }
}

/// Wherever the player hears Maj, her lips have the shape of what she says, when she says it. And from the counter
/// to the end of the road she is the finer one, so nobody sees her change.
@Test func majSpeaksWithHerLips() throws {
  let device = MTLCreateSystemDefaultDevice(), near = try device.map { try Near($0, name: "Maj") }
  struct People: Decodable { let people: [String: Cast.Member] }
  let people = try JSONDecoder().decode(People.self, from: Data(contentsOf: Resources.url("Pier/Cast.json"))).people
  let skeleton = try #require(people["maj"]).skeleton
  func acts(_ place: String) throws -> Acts {
    try Acts(Data(contentsOf: Resources.url("\(place)/Acts.bin")), index: Data(contentsOf: Resources.url("\(place)/Acts.json")))
  }
  func finer(_ shot: PierShot, _ acts: Acts) throws -> Bool? {
    guard let near, let view = shot.view, let maj = shot.people.first(where: { $0.id == "maj" }) else { return nil }
    let pose = try #require(maj.acts.last.flatMap { acts.pose($0, on: skeleton) })
    return Near.shows(near.size(pose, eye: view.eye, reach: view.reach, height: 1206), of: 1206)
  }

  var script = try Line.load("Evening/Lines.json"), speech = Speech()
  let friday = try acts("Pier")
  var story = EveningSequence(script: script), stretches: Set<EveningStretch> = []
  while story.stretch != .end, story.now < 500 {
    if let choice = story.suggestion { story.act(choice) }
    story.advance(by: 1 / 30.0)
    speech.add(story.shot.people, story.track, script)
    if story.stretch != .end, let finer = try finer(story.shot, friday) {
      stretches.insert(story.stretch)
      guard finer else { Issue.record("She is the plain one at \(story.now), \(story.stretch)"); break }
    }
  }
  if near != nil { #expect(stretches.isSuperset(of: [.hatch, .wall, .leave, .road]), "\(stretches)") }
  speech.check("the evening")

  script = try Line.load("Morning/Lines.json")
  speech = Speech()
  let saturday = try acts("Morning")
  var day = MorningSequence(script: script, from: .init(stop: .kiosk)), told = false
  for _ in 0..<9000 where !day.finished {
    for action in [MorningChoice.push, .man, .question, .again, .chairs] where day.options.contains(action) {
      day.act(action)
      break
    }
    if day.options == [.leave] { break }
    day.advance(by: 1 / 30.0)
    speech.add(day.shot.people, day.track, script)
    if day.track.voices.contains(where: { script[$0.name]?.who == "maj" }), let finer = try finer(day.shot, saturday) {
      told = true
      guard finer else { Issue.record("She is the plain one at \(day.beat)"); break }
    }
  }
  #expect(told || near == nil)
  speech.check("the morning")
}

/// Hair hangs down whichever way she bends her head, and not farther than it is long.
@Test func hairFallsDown() throws {
  guard let device = MTLCreateSystemDefaultDevice() else { return }
  let near = try Near(device, name: "Maj"), down = near.index.down
  let upright = simd_float4x4(simd_quatf(from: simd_normalize(down), to: SIMD3(0, 0, -1)))
  #expect(simd_length(near.fall(upright)) < 0.001, "It is combed for this")
  for axis in [SIMD3<Float>(1, 0, 0), SIMD3(0, 1, 0), simd_normalize(SIMD3<Float>(1, 1, 0))] {
    for angle in stride(from: Float(-1), through: 1, by: 0.25) where angle != 0 {
      let head = simd_float4x4(simd_quatf(angle: angle, axis: axis)) * upright
      let off = near.fall(head), world = head * SIMD4(off, 0)
      #expect(world.z < 0, "\(axis) \(angle): \(world)")
      #expect(simd_length(off) < 0.056)
      // It leaves the way it was combed, towards the ground.
      let combed = head * SIMD4(down, 0)
      #expect(simd_dot(SIMD2(world.x, world.y), SIMD2(combed.x, combed.y)) < 0)
    }
  }
}

/// The same moment gives the same face, whatever was drawn before it, and she looks at the player only when
/// the player stands before her.
@Test func nearFaceIsCalm() throws {
  let eyes = try NearFiles("Maj").index.eyes
  let middle = (eyes[0] + eyes[1]) / 2
  func face(_ clock: Double, _ eye: SIMD3<Float>, lips: Lips? = nil) -> NearFace {
    NearFace(clock: clock, seed: 7.4, mouth: 0, lips: lips, eyes: eyes, eye: eye)
  }
  let before = middle + SIMD3(0, -2, 0), aside = middle + SIMD3(2, -1, 0), behind = middle + SIMD3(0, 2, 0)
  #expect(face(12.3, before) == face(12.3, before))
  var blinks = 0, shut = false
  var last = face(0, before)
  for i in 1...1800 {
    let now = face(Double(i) / 30, before)
    #expect(now.weights.allSatisfy { $0.isFinite && $0 >= -0.6 && $0 <= 1.05 })
    #expect(abs(now.turned.x) < 0.1 && abs(now.raised) < 0.1)
    #expect(simd_length(now.turned - last.turned) < 0.09)
    if now.weights[5] > 0.8 { if !shut { blinks += 1 }; shut = true } else if now.weights[5] < 0.3 { shut = false }
    last = now
  }
  #expect((8...30).contains(blinks), "\(blinks) blinks in a minute")
  for i in 0..<60 {
    #expect(abs(face(Double(i), aside).turned.x) < 0.1)
    #expect(abs(face(Double(i), behind).turned.x) < 0.1)
  }
  // Both eyes meet at the player, so the one on her right turns more to her left.
  let near = face(1, middle + SIMD3(0, -0.5, 0)).turned
  #expect(near.x > near.y)
  let closed = face(1, before, lips: Lips([0, 0, 0, 1, 0, 0, 0, 0]))
  #expect(closed.weights[3] > 0.8 && closed.weights[0] == 0)
}

/// How much of a pupil the player sees past the lids. It counts lines from the player's eye to places on the pupil.
@Test(arguments: Near.met) func nearPeopleLookWithOpenEyes(who: String) throws {
  let files = try NearFiles(who.capitalized), index = files.index
  let count = index.points[1] / NearIndex.point
  func kind(_ i: Int) -> UInt8 { files.load(index.points, i * NearIndex.point + 31, as: UInt8.self) }
  func place(_ i: Int) -> SIMD3<Float> {
    SIMD3((0..<3).map { files.load(index.points, i * NearIndex.point + 4 * $0, as: Float.self) })
  }
  func moved(_ i: Int, _ face: NearFace) -> SIMD3<Float> {
    let morph = Int(files.load(index.points, i * NearIndex.point + 36, as: UInt16.self))
    guard morph != 65535 else { return place(i) }
    return face.weights.enumerated().reduce(place(i)) { p, w in
      p + w.element * 0.06 / 32767 * SIMD3((0..<3).map {
        Float(files.load(index.morphs, morph * 66 + w.offset * 6 + 2 * $0, as: Int16.self))
      })
    }
  }
  for (side, middle) in index.eyes.enumerated() {
    let ball = (0..<count).filter { kind($0) == 9 && simd_distance(place($0), middle) < 0.02 }
    let radius = ball.map { simd_distance(place($0), middle) }.sorted()[ball.count / 2]
    // Only what is drawn this close. The coarsest lids are for shadows, and hang where they like.
    let lids = index.parts.map { $0.levels[0] }.flatMap { l in stride(from: l.first, to: l.first + l.count, by: 3) }.map { t in
      (0..<3).map { Int(files.load(index.triangles, (t + $0) * 4, as: UInt32.self)) }
    }.filter { $0.allSatisfy { kind($0) == 0 } && simd_distance(place($0[0]), middle) < 0.04 }
    for up: Float in [-0.1, 0, 0.1, 0.2, 0.3] {
      let eye = middle + 2 * SIMD3<Float>(0, -cos(up), sin(up))
      // A moment between two blinks.
      let clock = try #require(stride(from: 0.0, to: 8, by: 0.05).first { t in
        [-0.1, 0, 0.1].allSatisfy { NearFace.blink(t + $0, seed: 3) == 0 }
      })
      let face = NearFace(clock: clock, seed: 3, mouth: 0, lips: nil, eyes: index.eyes, eye: eye)
      let corners = lids.map { $0.map { moved($0, face) } }
      let turn = face.turned[side], lift = face.raised
      let gaze = SIMD3<Float>(sin(turn) * cos(lift), -cos(turn) * cos(lift), sin(lift))
      let across = simd_normalize(simd_cross(SIMD3(0, 0, 1), -gaze)), above = simd_cross(-gaze, across)
      var free = 0, all = 0
      for x in -3...3 {
        for y in -3...3 where x * x + y * y <= 9 {
          // As wide as the pupil in `ball` in Near.metal.
          let off = (Float(x) * across + Float(y) * above) / 3 * 0.33 * 0.445
          let to = middle + radius * simd_normalize(gaze + off) - eye
          let far = simd_length(to), d = to / far
          all += 1
          let hidden = corners.contains { c in
            let a = c[1] - c[0], b = c[2] - c[0], h = simd_cross(d, b), det = simd_dot(a, h)
            guard abs(det) > 1e-14 else { return false }
            let s = eye - c[0], u = simd_dot(s, h) / det, q = simd_cross(s, a), v = simd_dot(d, q) / det
            return u >= 0 && v >= 0 && u + v <= 1 && simd_dot(b, q) / det < far - 0.0004
          }
          if !hidden { free += 1 }
        }
      }
      // Anders is past sixty, and his brow hangs over his eyes when one stands above him.
      #expect(free * 10 >= all * (who == "anders" ? 5 : 7), "Eye \(side), player \(up) above: \(free) of \(all) places on the pupil show")
    }
  }
}

/// Her stomach used to stand inside the counter, and her hand came up through it.
@Test func majStandsClearOfTheCounter() throws {
  let files = try NearFiles("Maj"), index = files.index
  let acts = try Acts(
    Data(contentsOf: Resources.url("Morning/Acts.bin")), index: Data(contentsOf: Resources.url("Morning/Acts.json")))
  struct People: Decodable { let people: [String: Cast.Member] }
  let people = try JSONDecoder().decode(People.self, from: Data(contentsOf: Resources.url("Pier/Cast.json"))).people
  let skeleton = try #require(people["maj"]).skeleton
  // The inner edge of the counter, measured from the wall of the kiosk, and the height of its lower side.
  let edge: Float = -0.2225, low: Float = 1.595
  for act in ["maj.counter", "maj.tell"] {
    for time in stride(from: 0.0, to: 10, by: 1.0 / 30) {
      let pose = try #require(acts.pose(ActCue(act: act, time: time), on: skeleton))
      var most: Float = -9
      for i in stride(from: 0, to: index.points[1] / NearIndex.point, by: 23) {
        let at = i * NearIndex.point
        let p = SIMD4<Float>(
          files.load(index.points, at, as: Float.self), files.load(index.points, at + 4, as: Float.self),
          files.load(index.points, at + 8, as: Float.self), 1)
        var q = SIMD4<Float>.zero
        for k in 0..<4 {
          let w = Float(files.load(index.points, at + 16 + k, as: UInt8.self)) / 255
          q += w * (pose[Int(files.load(index.points, at + 20 + k, as: UInt8.self))] * p)
        }
        // What is as high as the board.
        if abs(q.z - low - 0.02) < 0.02 { most = max(most, (q.x + 9.2) * 0.97815 + (q.y + 4.5) * 0.20791) }
      }
      #expect(most < edge, "\(act) at \(time): \(most)")
    }
  }
}

/// She is there, she is the finer one, and the same moment gives the same picture. By day and at dusk.
@MainActor @Test(arguments: [true, false]) func majIsDrawnUpClose(morning: Bool) throws {
  guard MTLCreateSystemDefaultDevice() != nil else { return }
  let renderer = try PierRenderer(morning: morning)
  let d = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .bgra8Unorm, width: 480, height: 480, mipmapped: false)
  d.storageMode = .shared
  d.usage = .renderTarget
  let texture = try #require(renderer.device.makeTexture(descriptor: d))
  let eye = morning ? SIMD3<Float>(-7.49, -4.14, 2.22) : SIMD3<Float>(-6.34, -4.00, 2.145)
  let aim = morning ? SIMD3<Float>(-9.60, -4.40, 2.08) : SIMD3<Float>(-7.82, -4.65, 2.07)
  func render(near: Bool = true, empty: Bool = false) throws -> [UInt8] {
    var shot = PierShot(clock: 3)
    let d = aim - eye
    shot.view = PierView(
      eye: eye, yaw: atan2(d.x, d.y), pitch: atan2(d.z, (d.x * d.x + d.y * d.y).squareRoot()), reach: 0.15)
    if !empty { shot.people = [Person(id: "maj", acts: [ActCue(act: morning ? "maj.counter" : "maj.tell", time: 3)])] }
    if !morning { shot.hour = .dusk }
    shot.stir.bare = true
    renderer.showsNear = near
    try renderer.render(into: texture, shot: shot)
    var bytes = [UInt8](repeating: 0, count: 480 * 480 * 4)
    texture.getBytes(&bytes, bytesPerRow: 480 * 4, from: MTLRegionMake2D(0, 0, 480, 480), mipmapLevel: 0)
    return bytes
  }
  /// The share of the picture that is clearly different.
  func apart(_ a: [UInt8], _ b: [UInt8]) -> Double {
    Double(zip(a, b).reduce(0) { $0 + (abs(Int($1.0) - Int($1.1)) > 12 ? 1 : 0) }) / Double(a.count)
  }
  let fine = try render(), empty = try render(empty: true), old = try render(near: false)
  // Her hair is grey, her scalp would be red. The crown is right above the middle, a third of the way to the edge.
  var grey = 0, all = 0
  for y in 60..<240 {
    for x in 180..<300 {
      let i = (y * 480 + x) * 4
      guard (0..<3).contains(where: { abs(Int(fine[i + $0]) - Int(empty[i + $0])) > 12 }) else { continue }
      all += 1
      // Skin has clearly more red than green in any light here, and grey hair has not.
      if Double(fine[i + 2]) < 1.12 * Double(fine[i + 1]) { grey += 1 }
      if all == 3000 { break }
    }
    if all >= 3000 { break }
  }
  #expect(all >= 3000 && grey > all * 3 / 4, "\(grey) of \(all) places on the crown are hair")
  #expect(apart(fine, empty) > 0.15 && apart(old, empty) > 0.15, "She is in the picture")
  #expect(apart(fine, old) > 0.05, "It is the finer one")
  // The first picture of all may differ in the last digit, with or without her.
  #expect(try apart(render(), fine) == 0, "The same moment gives the same picture")
}
