import Foundation
import Testing
import simd

@testable import Kitchen

private func script() throws -> [String: Line] { try Line.load("Closing/Lines.json") }
private func start(_ stretch: ClosingStretch = .arrive, dog: Bool = false) throws -> ClosingSequence {
  ClosingSequence(
    script: try script(), from: .init(stretch: stretch, read: stretch != .arrive && stretch != .sign), knowsDog: dog)
}

/// Plays on until something is true, with somebody who chooses.
@discardableResult private func play(
  _ scene: inout ClosingSequence, within seconds: Double = 600,
  choosing: (ClosingSequence) -> ClosingChoice? = { $0.suggestion }, watch: (ClosingSequence) -> Void = { _ in },
  until done: (ClosingSequence) -> Bool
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
private let ways: [(String, @Sendable (ClosingSequence) -> ClosingChoice?)] = [
  ("curious", { $0.suggestion }), ("straight", { $0.shortcut }), ("patient", { _ in nil }),
]

@Test func closingFlowersSwingBack() {
  // Drawn a little way they fall back, swing and hang still.
  var bunch = Bunch()
  bunch.draw(0.1)
  #expect(bunch.aside < -0.1 && !bunch.open)
  bunch.release()
  var least = bunch.aside, most = bunch.aside
  for _ in 0..<300 {
    bunch.advance(by: 1 / 30)
    (least, most) = (min(least, bunch.aside), max(most, bunch.aside))
  }
  #expect(bunch.aside == 0 && most > 0.02 && least >= -0.25)
  // Drawn far enough they stay in the hand, on either side.
  for side: Float in [-1, 1] {
    bunch = Bunch()
    for k in 0...10 { bunch.draw(side * Float(k) * 0.03) }
    bunch.release()
    for _ in 0..<60 { bunch.advance(by: 1 / 30) }
    #expect(bunch.open && bunch.aside * side < 0)
    bunch.hold(false)
    for _ in 0..<400 { bunch.advance(by: 1 / 30) }
    #expect(bunch.aside == 0)
  }
}

@Test func closingDoorMeetsTheShelf() throws {
  var scene = try start(.inside)
  #expect(play(&scene, choosing: { _ in nil }, until: { $0.track.heard("mind") }))
  // However far the finger draws, the door stops at the shelf, and Maj says why.
  for k in 0...30 { scene.act(.pull(.init(Float(k) * 0.02, 0))) }
  #expect(abs(scene.door.turned - Kiosk.halfway) < 1e-4)
  #expect(play(&scene, choosing: { _ in nil }, until: { $0.track.knows("itstheshelf") }))
  scene.act(.release)
  #expect(play(&scene, choosing: { _ in nil }, until: { $0.track.heard("itstheshelf") && $0.door.turned == Kiosk.ajar }))
  #expect(scene.stretch == .inside)
  // Without the hook it goes round, but the baskets still lie in the way.
  #expect(play(&scene, within: 5, choosing: { _ in nil }, until: { $0.targets.contains { $0.mark == .hook } }))
  scene.act(.target(.hook))
  for _ in 0..<60 { scene.advance(by: 1 / 30.0) }
  scene.act(.pull(.init(0.8, 0)))
  #expect(scene.door.turned > Kiosk.wide - 0.01)
  for _ in 0..<60 { scene.advance(by: 1 / 30.0) }
  #expect(scene.stretch == .inside && scene.place == .room)
  scene.act(.release)
  for k in 0..<3 {
    #expect(play(&scene, within: 5, choosing: { _ in nil }, until: { $0.targets.contains { $0.mark == .basket(k) } }))
    scene.act(.target(.basket(k)))
  }
  #expect(play(&scene, within: 12, choosing: { _ in nil }, until: { $0.track.heard("thedoor") }))
  scene.act(.pull(.init(0.8, 0)))
  #expect(play(&scene, within: 8, choosing: { _ in nil }, until: { $0.stretch == .hold }))
}

/// A Mac does not tell a capital from a small letter in the name of a file, but a phone does.
@Test func closingSoundsAreAllThere() throws {
  let lines = try script(), names = ClosingSequence.sounds + lines.keys
  let folder = try Resources.url("Closing/Lines.json").deletingLastPathComponent()
  let files = Set(try FileManager.default.contentsOfDirectory(atPath: folder.path))
  #expect(Set((names + ClosingSequence.steps).map { $0.lowercased() }).count == Set(names + ClosingSequence.steps).count)
  for name in names { #expect(files.contains(name + ".m4a"), "\(name)") }
}

@Test func closingPlaysThrough() throws {
  let lines = try script()
  for (k, most) in [240.0, 180, 480].enumerated() {
    let (name, choose) = ways[k]
    var scene = try start()
    var said: [String] = [], quiet = 0.0, longest = 0.0, done = scene.progress, stretches: [ClosingStretch] = []
    let ended = play(&scene, choosing: choose, watch: { scene in
      for voice in scene.voices where lines[voice.name] != nil && !said.contains(voice.name) { said.append(voice.name) }
      if stretches.last != scene.stretch { stretches.append(scene.stretch) }
      if scene.talking || scene.walking || scene.reading || scene.progress != done || scene.held.map({ scene.now - $0.since < 1 }) == true {
        (quiet, done) = (scene.now, scene.progress)
      }
      longest = max(longest, scene.now - quiet)
      // Two never speak at once.
      #expect(scene.voices.filter { lines[$0.name] != nil }.count < 2)
    }, until: \.finished)
    #expect(ended, "\(name) ends in \(scene.stretch) at \(scene.now)")
    #expect(scene.now < most, "\(name) took \(scene.now)")
    #expect(longest < 45, "\(name) waited \(longest)")
    print(name, Int(scene.now), "s", stretches.map(\.rawValue), said)
    // What the scene cannot do without.
    let needed = ["photo", "inapool", "lastweek", "shifting", "thedoor", "years", "broken", "tomas", "hisdog", "howlong"]
    for line in needed { #expect(said.contains(line), "\(name) never hears \(line)") }
    let order = needed.compactMap { said.firstIndex(of: $0) }
    #expect(order == order.sorted())
    #expect(said.contains("whatfilm") == (name != "straight"))
    #expect(said.contains("thatsmine") == (name == "curious"))
    #expect(!said.contains("fussy"))
  }
}

/// Up to the kiosk first, back to the sign alone, and then the notice can be shown as well.
@Test func closingSignCanComeLater() throws {
  var scene = try start()
  #expect(play(&scene, choosing: { _ in nil }, until: { !$0.targets.isEmpty }))
  scene.act(.target(.kiosk))
  #expect(play(&scene, choosing: { _ in nil }, until: { !$0.options.isEmpty }))
  #expect(!scene.options.contains { $0.answer == .show(.notice) })
  #expect(scene.caption?.speaker ?? "Man" == "Man")
  scene.act(.target(.sign))
  #expect(play(&scene, choosing: { $0.stretch == .sign ? $0.suggestion : nil }, until: \.read))
  // Elin is with the others and says nothing here.
  for _ in 0..<150 { scene.advance(by: 1 / 30.0) }
  #expect(!scene.track.knows("fresh") && !scene.track.knows("whatfilm"))
  #expect(play(&scene, choosing: { $0.stretch == .sign ? .target(.kiosk) : nil }, until: { !$0.options.isEmpty }))
  scene.act(.answer(.show(.notice)))
  #expect(play(&scene, until: { $0.track.heard("doesntsay") }))
  #expect(play(&scene, until: \.finished))
}

/// Whoever has asked Maj about Tomas on Saturday can say what the cone was for, and then she smiles.
@Test func closingRemembersTheDog() throws {
  var scene = try start(.floor, dog: true)
  #expect(play(&scene, until: { $0.track.heard("fussy") }))
  #expect(!scene.track.knows("tomas") && !scene.track.knows("hisdog"))
  #expect(play(&scene, until: \.finished))
  scene = try start(.floor)
  var offered = false
  #expect(play(&scene, watch: { offered = offered || $0.options.contains { $0.answer == .forTheDog } }, until: \.finished))
  #expect(!offered)
}

@Test func closingBeginsWhereThePlayerLeft() throws {
  for stretch in ClosingStretch.allCases where stretch != .end {
    var scene = try start(stretch)
    #expect(scene.veil == 1)
    #expect(play(&scene, until: \.finished), "\(stretch) does not lead to the end")
  }
  // What has been done stays done.
  let lines = try script()
  var scene = ClosingSequence(script: lines, from: .init(stretch: .inside, baskets: [1], shelf: true))
  #expect(play(&scene, choosing: { _ in nil }, until: { $0.targets.count == 3 }))
  #expect(!scene.targets.contains { $0.mark == .basket(1) || $0.mark == .hook })
  scene = ClosingSequence(script: lines, from: .init(stretch: .floor, given: [.drawing, .cone]))
  #expect(play(&scene, choosing: { _ in nil }, until: { !$0.targets.isEmpty }))
  #expect(scene.targets.map(\.mark) == [.thing(.coins), .outside])
}

@Test func closingThingsCanBePutBack() throws {
  var scene = try start(.floor)
  #expect(play(&scene, choosing: { _ in nil }, until: { !$0.targets.isEmpty }))
  for one in ClosingSequence.Thing.allCases {
    #expect(play(&scene, within: 12, choosing: { _ in nil }, until: { $0.targets.contains { $0.mark == .thing(one) } }))
    let lay = scene.shot.moves[one.rawValue]!
    scene.act(.target(.thing(one)))
    #expect(play(&scene, within: 8, choosing: { _ in nil }, until: { !$0.options.isEmpty }))
    scene.act(.answer(.putBack))
    for _ in 0..<40 { scene.advance(by: 1 / 30.0) }
    let now = scene.shot.moves[one.rawValue]!
    #expect(simd_distance(now.columns.3, lay.columns.3) < 1e-4, "\(one)")
  }
  #expect(scene.given.isEmpty)
  // Nothing has to be given to anybody.
  scene.act(.target(.outside))
  #expect(play(&scene, within: 30, choosing: { _ in nil }, until: \.finished))
}

/// What the player has given to Maj, in any order, is where she put it.
@Test func closingMajTakesThemInAnyOrder() throws {
  for order in [[2, 0, 1], [0, 2, 1], [1, 2, 0], [2, 1, 0]] {
    var scene = try start(.floor)
    for one in order.map({ ClosingSequence.Thing.allCases[$0] }) {
      #expect(play(&scene, within: 40, choosing: { $0.options.contains { $0.answer == .tomas } ? .answer(.tomas) : nil },
                   until: { $0.targets.contains { $0.mark == .thing(one) } }), "\(order), \(one)")
      scene.act(.target(.thing(one)))
      #expect(play(&scene, within: 14, choosing: { $0.options.contains { $0.answer == .give } ? .answer(.give) : nil },
                   until: { $0.given.contains(one) }), "\(order), \(one)")
    }
    #expect(play(&scene, within: 60, until: \.finished))
    #expect(scene.given.count == 3)
  }
}

/// A place in the axes of the kiosk.
private func yard(_ p: SIMD3<Float>) -> SIMD2<Float> {
  let d = p - Kiosk.world(0, 0)
  return .init(0.20791 * d.x - 0.97815 * d.y, 0.97815 * d.x + 0.20791 * d.y)
}
/// Whether the south wall stands between somebody in the kiosk and a thing outside it.
private func walled(_ eye: SIMD3<Float>, _ thing: SIMD3<Float>) -> Bool {
  let a = yard(eye), b = yard(thing)
  guard a.x < 2.07, a.y < 0, b.x > 2.19 else { return false }
  let y = a.y + (b.y - a.y) * (2.12 - a.x) / (b.x - a.x)
  return y < -2.6 || y > -1.16
}

private struct Rest: Decodable { let rest: [SIMD3<Float>] }
private struct Clothes: Decodable { let people: [String: Rest] }

/// Nobody and nothing jumps while the picture can be seen, and nobody freezes.
@Test(arguments: [0, 1, 2]) func closingMovesWithoutBreaks(way: Int) throws {
  func file(_ name: String) throws -> Data { try Data(contentsOf: Resources.url(name)) }
  let acts = try Acts(file("Closing/Acts.bin"), index: file("Closing/Acts.json"))
  var rests: [String: [SIMD3<Float>]] = [:]
  for cast in ["Closing", "Boathouses", "Pier"] {
    rests.merge(try JSONDecoder().decode(Clothes.self, from: file("\(cast)/Cast.json")).people.mapValues(\.rest)) { a, _ in a }
  }
  rests["elin"] = try JSONDecoder().decode(Rest.self, from: file("Pier/Motion.json")).rest
  var scene = try start()
  var before: [String: [SIMD3<Float>]] = [:], speed: [String: [SIMD3<Float>]] = [:], stirred: [String: Double] = [:]
  var things: [String: SIMD3<Float>] = [:]
  var last = PierView(eye: .zero, yaw: 0, pitch: 0), dark = true
  var worst: [String: Float] = [:]
  func note(_ what: String, _ size: Float) { worst[what] = max(worst[what] ?? 0, size) }
  play(&scene, choosing: ways[way].1, watch: { scene in
    let shot = scene.shot, black = scene.veil > 0.97, view = shot.view!
    let sight = shot.sight(aspect: 2.4)
    var here: [String: [SIMD3<Float>]] = [:]
    for person in shot.people {
      let skeleton = Skeleton(rest: rests[person.id]!)
      guard let pose = acts.pose(person.acts, on: skeleton) else {
        Issue.record("\(person.acts.map(\.act)) is missing")
        continue
      }
      let places = skeleton.places(pose), names = person.acts.map(\.act)
      here[person.id] = places
      // Nils and Anders change places where nobody can see it.
      let seen = sight.sees(places.reduce(places[0], simd_min) - 0.2, places.reduce(places[0], simd_max) + 0.2)
      guard let old = before[person.id], !black, !dark, seen else {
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
      let near = simd_distance(SIMD2(places[0].x, places[0].y), SIMD2(view.eye.x, view.eye.y))
      if near < 0.50 { note("the player walks into \(person.id), \(names), \(scene.place), \(scene.stretch)", 1 / near) }
    }
    before = here
    for (name, move) in shot.moves where !name.hasPrefix("wheel") {
      let p = SIMD3(move.columns.3.x, move.columns.3.y, move.columns.3.z)
      // Where it was and where it is now, each by itself: either can be hidden by the wall or lie beside the picture.
      func seen(_ q: SIMD3<Float>) -> Bool { sight.sees(q - 0.5, q + 0.5) && !walled(view.eye, q) }
      if let old = things[name], !black, !dark, simd_distance(p, old) > 0.14, seen(p) || seen(old) {
        note("\(name) jumps in \(scene.stretch)", simd_distance(p, old))
      }
      things[name] = p
    }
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

/// The player goes round what stands there, and nowhere through it.
@Test(arguments: [0, 1, 2]) func closingHasWalls(way: Int) throws {
  // In the axes of the kiosk: its south wall on both sides of the door, the other walls, the fridge, the
  // counters and the wire basket in the corner.
  let inside: [(SIMD2<Float>, SIMD2<Float>)] = [
    (.init(2.07, -3.4), .init(2.19, -2.32)), (.init(2.07, -1.44), .init(2.19, 0)), (.init(-2.2, -3.4), .init(2.2, -3.28)),
    (.init(-2.2, -0.10), .init(2.2, 0.05)), (.init(-2.2, -3.4), .init(-2.08, 0)), (.init(-2.03, -2.70), .init(-1.38, -0.50)),
    (.init(0.56, -3.26), .init(1.30, -2.74)),
  ]
  // The post of the sign, the bench, the picnic table and the bicycles.
  let outside: [(SIMD2<Float>, SIMD2<Float>)] = [
    (.init(-2.75, -2.45), .init(-0.8, -2.1)), (.init(-4.6, -2.5), .init(-2.7, -1.8)), (.init(-4.1, -5.6), .init(-2.5, -4.5)),
    (.init(0.5, -10.2), .init(3.0, -8.2)),
  ]
  var scene = try start()
  var worst: [String: String] = [:]
  play(&scene, choosing: ways[way].1, watch: { scene in
    let eye = scene.view.eye, p = SIMD2(eye.x, eye.y), q = yard(eye), at = "\(p) in \(scene.stretch), to \(scene.place) \(scene.now)"
    func gap(_ p: SIMD2<Float>, _ box: (SIMD2<Float>, SIMD2<Float>)) -> Float { simd_distance(p, simd_clamp(p, box.0, box.1)) }
    for (k, box) in inside.enumerated() where gap(q, box) < 0.18 { worst["wall \(k)"] = at }
    for (k, box) in outside.enumerated() where gap(p, box) < 0.24 { worst["thing \(k)"] = at }
    let moves = scene.shot.moves
    // The leaf of the door, the freezer and the trailer.
    let hinge = moves["door"]!, tip = hinge * SIMD4<Float>(0, 0.88, 0, 1), a = SIMD2(hinge.columns.3.x, hinge.columns.3.y), b = SIMD2(tip.x, tip.y)
    let t = min(1, max(0, simd_dot(p - a, b - a) / simd_length_squared(b - a)))
    if simd_distance(p, a + (b - a) * t) < 0.16 { worst["door"] = at }
    for (name, half) in [("freezer", SIMD2<Float>(0.31, 0.625)), ("trailer", .init(0.80, 1.30))] {
      let m = moves[name]!, to = p - SIMD2(m.columns.3.x, m.columns.3.y)
      let own = SIMD2(simd_dot(to, SIMD2(m.columns.0.x, m.columns.0.y)), simd_dot(to, SIMD2(m.columns.1.x, m.columns.1.y)))
      if simd_distance(own, simd_clamp(own, -half, half)) < 0.20 { worst[name] = at }
    }
  }, until: \.finished)
  #expect(worst.isEmpty, "\(ways[way].0): \(worst.map { "\($0.key): \($0.value)" }.joined(separator: "\n"))")
}
