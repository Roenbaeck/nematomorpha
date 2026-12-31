import Foundation
import Testing
import simd

@testable import Kitchen

private func script() throws -> [String: Line] { try Line.load("Boathouses/Lines.json") }

/// Plays on until something is true, with somebody who chooses.
@discardableResult private func play(
  _ scene: inout BoathouseSequence, within seconds: Double = 600,
  choosing: (BoathouseSequence) -> BoathouseChoice? = { $0.suggestion }, watch: (BoathouseSequence) -> Void = { _ in },
  until done: (BoathouseSequence) -> Bool
) -> Bool {
  let end = scene.now + seconds
  while scene.now < end {
    if done(scene) { return true }
    if let choice = choosing(scene) { scene.act(choice) }
    scene.advance(by: 1 / 30.0)
    watch(scene)
  }
  return done(scene)
}

@Test func boathouseDoorHasToBeLifted() {
  // Pulling alone does not open it, however far.
  var door = DoorPull()
  for k in 0...40 { door.draw(Float(k) * 0.02) }
  #expect(door.met && !door.open && !door.lifted)
  #expect(abs(door.turned - DoorPull.caught) < 1e-5)
  // Up a little, and down again.
  door.draw(0.80 - DoorPull.lift - 0.01)
  #expect(door.lifted)
  for k in 0...20 { door.draw(0.73 + Float(k) * 0.02) }
  #expect(door.open)
  // Three touches do as well.
  var tapped = DoorPull()
  for _ in 0..<3 {
    tapped.step()
    for _ in 0..<60 { tapped.advance(by: 1 / 30) }
  }
  #expect(tapped.open)
  // Nobody has to do it all in one go.
  var again = DoorPull()
  again.draw(0.2)
  again.release()
  #expect(!again.lifted && again.met)
  again.draw(0)
  again.draw(-0.07)
  again.draw(0.25)
  #expect(again.open)
}

@Test func boathouseTrailerFollowsItsHandle() {
  func roll(_ haul: inout Haul, steer: Float = 0) {
    for _ in 0..<1200 where !haul.done && !haul.stuck {
      if haul.wish > 6.3 { haul.steer(-steer) }
      haul.advance(by: 1 / 30)
      #expect(abs(simd_distance(haul.axle, haul.handle) - Haul.bar) < 1e-3)
      // Rolling through between the posts it touches neither.
      if haul.speed > 0, abs(haul.axle.y + 7.6) < 0.29 {
        #expect(haul.edges.west >= 4.80 && haul.edges.east <= 7.601)
      }
    }
  }
  // It stands askew. Left alone it meets the east post.
  var alone = Haul()
  roll(&alone)
  #expect(alone.stuck && !alone.done)
  alone.ease()
  roll(&alone)
  #expect(alone.done)
  // Steered it goes straight through.
  var steered = Haul()
  roll(&steered, steer: 0.02)
  #expect(steered.done && !steered.eased)
  for haul in [alone, steered] {
    #expect(abs(haul.axle.x - Haul.there.axle.x) < 0.25)
    #expect(simd_distance(haul.handle, Haul.there.handle) < 0.25)
  }
  // Nor does it meet the other post when it is pulled as far over as it goes.
  var over = Haul()
  for _ in 0..<1200 where !over.stuck && !over.done {
    over.steer(-0.1)
    over.advance(by: 1 / 30)
    if abs(over.axle.y + 7.6) < 0.29 { #expect(over.edges.west > 4.80) }
  }
  #expect(over.done)
}

/// A Mac does not tell a capital from a small letter in the name of a file, but a phone does.
@Test func boathouseSoundsAreAllThere() throws {
  let lines = try script(), names = BoathouseSequence.sounds + lines.keys
  let folder = try Resources.url("Boathouses/Lines.json").deletingLastPathComponent()
  let files = Set(try FileManager.default.contentsOfDirectory(atPath: folder.path))
  #expect(Set(names.map { $0.lowercased() }).count == names.count)
  for name in names { #expect(files.contains(name + ".m4a"), "\(name)") }
}

@Test func boathousesPlayThrough() throws {
  let lines = try script()
  for (name, choose, most) in [
    ("curious", { $0.suggestion }, 360.0),
    ("straight", { $0.shortcut ?? $0.suggestion }, 330.0),
    ("patient", { $0.reading ? .close : nil }, 480.0),
  ] as [(String, (BoathouseSequence) -> BoathouseChoice?, Double)] {
    var scene = BoathouseSequence(script: lines)
    var said: [String] = [], quiet = 0.0, longest = 0.0, stretches: [BoathouseStretch] = []
    let ended = play(&scene, choosing: choose, watch: { scene in
      for voice in scene.voices where lines[voice.name] != nil && !said.contains(voice.name) { said.append(voice.name) }
      if stretches.last != scene.stretch { stretches.append(scene.stretch) }
      if scene.talking || scene.walking || scene.reading { quiet = scene.now }
      longest = max(longest, scene.now - quiet)
      // Two never speak at once.
      #expect(scene.voices.filter { lines[$0.name] != nil }.count < 2)
    }, until: \.finished)
    #expect(ended, "\(name) ends in \(scene.stretch) at \(scene.now)")
    #expect(scene.now < most, "\(name) took \(scene.now)")
    #expect(longest < 45, "\(name) waited \(longest)")
    print(name, Int(scene.now), "s", stretches.map(\.rawValue), said)
    // What the scene cannot do without.
    for line in ["bluedoors", "allred", "hand", "perfectly", "lake", "thatend", "clear", "sent", "coming"] {
      #expect(said.contains(line), "\(name) never hears \(line)")
    }
    let order = ["hand", "perfectly", "thatend", "clear", "sent", "coming"].compactMap { said.firstIndex(of: $0) }
    #expect(order == order.sorted())
    #expect(said.contains("oar") == (name != "straight"))
  }
}

@Test func boathousesKeepHisNameUntilHeIsSeen() throws {
  let lines = try script()
  var scene = BoathouseSequence(script: lines)
  var names: Set<String> = []
  play(&scene, watch: { scene in
    guard let line = scene.track.line, line.line.who == "nils" else { return }
    names.insert(scene.caption!.speaker)
    #expect((scene.caption!.speaker == "Nils") == (BoathouseStretch.allCases.firstIndex(of: scene.stretch)! > 3))
  }, until: \.finished)
  #expect(names == ["Man’s voice", "Nils"])
}

@Test func boathousesBeginWhereThePlayerLeft() throws {
  let lines = try script()
  for stretch in BoathouseStretch.allCases where stretch != .end {
    var scene = BoathouseSequence(script: lines, from: .init(stretch: stretch, called: true))
    #expect(scene.veil == 1)
    #expect(play(&scene, until: \.finished), "\(stretch) does not lead to the end")
  }
}

@Test func boathousesCanBeWalkedInAnyOrder() throws {
  let lines = try script()
  // Straight to Elin, before anybody has called. Then it is heard at the doors.
  var scene = BoathouseSequence(script: lines)
  #expect(play(&scene, until: { !$0.targets.isEmpty }))
  scene.act(.target(.elin))
  #expect(play(&scene, choosing: { _ in nil }, until: { $0.track.heard("hand") }))
  #expect(scene.stretch == .doors)
  // From the shore round to her without going to the gap.
  scene = BoathouseSequence(script: lines, from: .init(stretch: .shore))
  #expect(play(&scene, choosing: { _ in nil }, until: { $0.targets.contains { $0.mark == .round } }))
  scene.act(.target(.round))
  #expect(play(&scene, choosing: { _ in nil }, until: { $0.stretch == .doors }))
  #expect(play(&scene, choosing: { _ in nil }, until: \.canPull))
  // The finger draws, lifts and draws.
  for y: Float in [0.1, 0.2, 0.3, 0.22, 0.3, 0.4, 0.5] { scene.act(.pull(.init(0, y))) }
  #expect(scene.stretch == .free)
}

private struct Rest: Decodable { let rest: [SIMD3<Float>] }
private struct Clothes: Decodable { let people: [String: Rest] }
private let ways: [(String, @Sendable (BoathouseSequence) -> BoathouseChoice?)] = [
  ("curious", { $0.suggestion }), ("straight", { $0.shortcut ?? $0.suggestion }), ("patient", { $0.reading ? .close : nil }),
]

/// Nobody and nothing jumps while the picture can be seen, and nobody freezes. Doors, trailer, boat and oar
/// move like things with weight, and the player never leaps.
@Test(arguments: [0, 1, 2]) func boathousesMoveWithoutBreaks(way: Int) throws {
  let lines = try script()
  let acts = try Acts(
    Data(contentsOf: Resources.url("Boathouses/Acts.bin")), index: Data(contentsOf: Resources.url("Boathouses/Acts.json")))
  var rests = try JSONDecoder().decode(Clothes.self, from: Data(contentsOf: Resources.url("Boathouses/Cast.json")))
    .people.mapValues(\.rest)
  rests["elin"] = try JSONDecoder().decode(Rest.self, from: Data(contentsOf: Resources.url("Pier/Motion.json"))).rest
  var scene = BoathouseSequence(script: lines)
  var before: [String: [SIMD3<Float>]] = [:], speed: [String: [SIMD3<Float>]] = [:], stirred: [String: Double] = [:]
  var things: [String: SIMD3<Float>] = [:]
  var last = PierView(eye: .zero, yaw: 0, pitch: 0), dark = true
  var worst: [String: Float] = [:]
  func note(_ what: String, _ size: Float) { worst[what] = max(worst[what] ?? 0, size) }
  play(&scene, choosing: ways[way].1, watch: { scene in
    let shot = scene.shot, black = scene.veil > 0.97 || scene.page > 0.97
    var here: [String: [SIMD3<Float>]] = [:]
    for person in shot.people {
      let skeleton = Skeleton(rest: rests[person.id]!)
      guard let pose = acts.pose(person.acts, on: skeleton) else {
        Issue.record("\(person.acts.map(\.act)) is missing")
        continue
      }
      let places = skeleton.places(pose), names = person.acts.map(\.act)
      here[person.id] = places
      guard let old = before[person.id], !black, !dark else {
        stirred[person.id] = scene.now
        speed[person.id] = nil
        continue
      }
      if zip(places, old).contains(where: { simd_distance($0, $1) > 0.00005 }) { stirred[person.id] = scene.now }
      if scene.now - (stirred[person.id] ?? 0) > 0.5 { note("\(names.last!) freezes", Float(scene.now)) }
      for j in places.indices {
        let now = places[j] - old[j]
        if let fast = speed[person.id]?[j], simd_length(now - fast) > 0.16 {
          note("\(names) joint \(j) jerks", simd_length(now - fast))
        }
        speed[person.id, default: places.map { _ in .zero }][j] = now
      }
      // The player keeps clear of the others.
      let near = simd_distance(SIMD2(places[0].x, places[0].y), SIMD2(shot.view!.eye.x, shot.view!.eye.y))
      if near < 0.55 { note("the player walks into \(person.id), \(names), \(scene.place), \(scene.stretch)", 1 / near) }
    }
    before = here
    for (name, move) in shot.moves {
      let at = move * SIMD4<Float>(1, 0, 1, 1), p = SIMD3(at.x, at.y, at.z)
      if let old = things[name], !black, !dark, simd_distance(p, old) > (name == "oar" ? 0.20 : 0.14), !name.hasPrefix("wheel") {
        note("\(name) jumps in \(scene.stretch)", simd_distance(p, old))
      }
      things[name] = p
    }
    let view = shot.view!
    if !black, !dark {
      if simd_distance(view.eye, last.eye) > 0.10 { note("the player leaps in \(scene.stretch)", simd_distance(view.eye, last.eye)) }
      let turned = abs(remainder(view.yaw - last.yaw, 2 * .pi))
      if turned > 0.16 { note("the view swings round in \(scene.stretch)", turned) }
    }
    last = view
    dark = black
  }, until: \.finished)
  #expect(scene.finished)
  #expect(worst.isEmpty, "\(ways[way].0): \(worst.sorted { $0.key < $1.key }.map { "\($0.key) \($0.value)" }.joined(separator: "\n"))")
}

/// The ring lies on Elin while she walks, and on the handle while the door moves.
@Test func boathouseRingsFollow() throws {
  let acts = try Acts(
    Data(contentsOf: Resources.url("Boathouses/Acts.bin")), index: Data(contentsOf: Resources.url("Boathouses/Acts.json")))
  let skeleton = Skeleton(
    rest: try JSONDecoder().decode(Rest.self, from: Data(contentsOf: Resources.url("Pier/Motion.json"))).rest)
  var scene = BoathouseSequence(script: try script())
  play(&scene, choosing: { _ in nil }, until: { !$0.targets.isEmpty })
  for _ in 0..<360 where !scene.walking {
    scene.advance(by: 1 / 30.0)
    guard let ring = scene.targets.first(where: { $0.mark == .elin }) else { continue }
    let her = try #require(scene.shot.people.first { $0.id == "elin" })
    let places = skeleton.places(try #require(acts.pose(her.acts, on: skeleton)))
    #expect(simd_distance(SIMD2(ring.place.x, ring.place.y), SIMD2(places[3].x, places[3].y)) < 0.35, "\(scene.now)")
  }
  scene = BoathouseSequence(script: try script(), from: .init(stretch: .doors, called: true))
  play(&scene, choosing: { _ in nil }, until: { $0.canPull && !$0.targets.isEmpty })
  let shut = try #require(scene.targets.first).place
  scene.act(.pull(.init(0, 0.3)))
  let caught = try #require(scene.targets.first).place
  #expect(caught.y < shut.y - 0.03 && simd_distance(caught, shut) < 0.12)
}

/// The player goes round what stands there, and nowhere through it.
@Test(arguments: [0, 1, 2]) func boathousesHaveWalls(way: Int) throws {
  // The sheds, the walls of the third one, its water, and the gap.
  let solid: [(SIMD2<Float>, SIMD2<Float>)] = [
    (.init(-7.4, -8.2), .init(-3.4, -1.7)), (.init(-1.6, -8.0), .init(2.4, -1.5)),
    (.init(4.0, -7.6), .init(4.2, 1.8)), (.init(8.25, -7.6), .init(8.4, 1.8)),
    (.init(4.0, -7.7), .init(4.8, -7.5)), (.init(7.6, -7.7), .init(8.4, -7.5)),
  ]
  let water: [(SIMD2<Float>, SIMD2<Float>)] = [
    (.init(5.45, -2.4), .init(9, 6)), (.init(2.75, -3.4), .init(4.0, 6)), (.init(-14, 0.0), .init(2.7, 6)),
  ]
  var scene = BoathouseSequence(script: try script())
  var worst: [String: String] = [:]
  play(&scene, choosing: ways[way].1, watch: { scene in
    let eye = scene.view.eye, p = SIMD2(eye.x, eye.y)
    func gap(_ box: (SIMD2<Float>, SIMD2<Float>)) -> Float { simd_distance(p, simd_clamp(p, box.0, box.1)) }
    for (k, box) in solid.enumerated() where gap(box) < 0.24 { worst["wall \(k)"] = "\(p) in \(scene.stretch), to \(scene.place)" }
    for (k, box) in water.enumerated() where gap(box) < 0.10 { worst["water \(k)"] = "\(p) in \(scene.stretch), to \(scene.place)" }
    // The leaves of the doors, and the trailer.
    for (name, reach) in [("doorwest", Float(1.39)), ("dooreast", -1.39)] {
      let m = scene.shot.moves[name]!
      let a = SIMD2(m.columns.3.x, m.columns.3.y), b = a + SIMD2(m.columns.0.x, m.columns.0.y) * reach
      let t = min(1, max(0, simd_dot(p - a, b - a) / simd_length_squared(b - a)))
      if simd_distance(p, a + (b - a) * t) < 0.20 { worst[name] = "\(p) in \(scene.stretch), to \(scene.place) \(scene.now)" }
    }
    let to = p - scene.haul.axle, along = simd_dot(to, scene.haul.ahead)
    let aside = abs(to.x * scene.haul.ahead.y - to.y * scene.haul.ahead.x)
    if along > -1.5, along < 1.35, aside < 0.92 { worst["trailer"] = "\(p) in \(scene.stretch), to \(scene.place)" }
  }, until: \.finished)
  #expect(worst.isEmpty, "\(ways[way].0): \(worst)")
}
