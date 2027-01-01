import Foundation
import Metal
import Testing
import simd

@testable import Kitchen

private typealias Lead = AskingSequence.Lead

private func script() throws -> [String: Line] { try Line.load("Asking/Lines.json") }
private func start(_ lead: Lead, _ stretch: AskingStretch = .arrive, alone: Bool = false) throws -> AskingSequence {
  AskingSequence(script: try script(), from: .init(stretch: stretch, lead: lead), alone: alone)
}

/// Plays on until something is true, with somebody who chooses.
@discardableResult private func play(
  _ scene: inout AskingSequence, within seconds: Double = 600,
  choosing: (AskingSequence) -> AskingChoice? = { $0.suggestion }, watch: (AskingSequence) -> Void = { _ in },
  until done: (AskingSequence) -> Bool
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
private let ways: [(String, @Sendable (AskingSequence) -> AskingChoice?)] = [
  ("curious", { $0.suggestion }), ("straight", { $0.shortcut }), ("patient", { _ in nil }),
]
private let nobody: @Sendable (AskingSequence) -> AskingChoice? = { _ in nil }

// MARK: The things in the player's hands

@Test func askingThingsSlideOffTheLid() {
  var table = Tabletop()
  #expect(!table.clear)
  var pushes = 0
  while let k = table.over.first, pushes < 12 {
    table.push(k)
    pushes += 1
    for _ in 0..<90 { table.advance(by: 1 / 30) }
    #expect(!table.busy)
  }
  #expect(table.clear, "\(table.over.map { table.pieces[$0].name }) still on it")
  // Nothing lies in anything else, and nothing has been pushed off the counter.
  for (i, a) in table.pieces.enumerated() {
    for b in table.pieces[(i + 1)...] {
      #expect(simd_distance(a.at, b.at) > (a.radius + b.radius) * 0.7, "\(a.name) in \(b.name)")
    }
    #expect(a.at.y > -0.02 && a.at.y < 0.42 && abs(a.at.x - 0.1) < 0.45, "\(a.name) \(a.at)")
  }
  // A finger can take one by its middle and lay it down elsewhere, however fast it goes.
  table = Tabletop()
  let from = table.pieces[0].at, to = from + .init(-0.10, 0.03)
  #expect(table.piece(at: from) != nil)
  table.take(0, at: from)
  table.slide(to: to)
  table.letGo()
  #expect(simd_distance(table.pieces[0].at, to) < 0.02)
  table.slide(to: from)
  #expect(simd_distance(table.pieces[0].at, to) < 0.02)
}

@Test func askingLidCatchesTheLight() {
  var table = Tabletop()
  #expect(!table.glints)
  table.lift(to: (Tabletop.bright.lowerBound + Tabletop.bright.upperBound) / 2)
  for _ in 0..<120 { table.advance(by: 1 / 30) }
  #expect(table.glints && !table.busy)
  // A finger draws on from where the lid is, and not past where it would fall over.
  let before = table.tilt
  table.lift(0.02)
  #expect(table.tilt > before && table.tilt < before + 0.1)
  table.lift(3)
  #expect(table.tilt == Tabletop.most && !table.glints)
  table.letGo()
  table.lift(-3)
  #expect(table.tilt == 0)
  // It stands on its near edge, and rises on the other.
  let flat = table.lidPlace(counter: 1), y = Tabletop.half.y
  table.lift(1)
  let up = table.lidPlace(counter: 1)
  let sides = [y, -y].map { side in simd_distance(flat * SIMD4(0, side, 0, 1), up * SIMD4(0, side, 0, 1)) }
  #expect(sides.min()! < 1e-5 && sides.max()! > 0.05)
}

@Test func askingHandFlicksByItself() {
  var flick = Flicking()
  // Drawn a little way it goes back.
  flick.draw(0.05)
  #expect(flick.time > 0 && !flick.going)
  flick.release()
  for _ in 0..<60 { flick.advance(by: 1 / 30) }
  #expect(flick.time == 0 && !flick.going)
  // Drawn as far as it goes it cannot be held back.
  for k in 0...10 { flick.draw(Float(k) * 0.03) }
  #expect(flick.going)
  flick.draw(-1)
  for _ in 0..<60 { flick.advance(by: 1 / 30) }
  #expect(flick.done)
}

// MARK: What is said

/// A Mac does not tell a capital from a small letter in the name of a file, but a phone does.
@Test func askingSoundsAreAllThere() throws {
  let lines = try script(), names = AskingSequence.sounds + lines.keys
  let folder = try Resources.url("Asking/Lines.json").deletingLastPathComponent()
  let files = Set(try FileManager.default.contentsOfDirectory(atPath: folder.path))
  #expect(Set(names.map { $0.lowercased() }).count == Set(names).count)
  for name in names where name != "Shut" { #expect(files.contains(name + ".m4a"), "\(name)") }
  // The beach is that of the last scene, and the gravel that of Friday evening.
  for name in ["Closing/Shut", "Evening/Path"] { #expect(throws: Never.self) { try Resources.url(name + ".m4a") } }
  for (name, _) in AskingSequence.pictures {
    #expect(files.contains(name + ".jpg"), "\(name)")
    #expect(AskingFiles.picture(name) != nil)
  }
}

@Test func askingMessageHasFourSentences() throws {
  let scene = try start(.message), lines = try script()
  #expect(scene.sentences.count == 4 && scene.sentences.allSatisfy { !$0.isEmpty })
  #expect(scene.sentences.joined(separator: " ") == [lines["sara"]!.text, lines["blind"]!.text].joined(separator: " "))
  for name in ["sara", "blind"] {
    let line = lines[name]!
    #expect(line.sentences?.count == 2, "\(name)")
    #expect(line.sentences.map { $0[1] > 0.5 && $0[1] < line.seconds - 0.5 } == true, "\(name)")
  }
}

@Test(arguments: Lead.allCases, [0, 1, 2]) private func askingPlaysThrough(lead: Lead, way: Int) throws {
  let lines = try script(), (name, choose) = ways[way], who = "\(lead), \(name)"
  var scene = try start(lead)
  var said: [String] = [], quiet = 0.0, longest = 0.0, done = scene.progress, stretches: [AskingStretch] = []
  let ended = play(&scene, choosing: choose, watch: { scene in
    for voice in scene.voices where lines[voice.name] != nil && said.last != voice.name { said.append(voice.name) }
    if stretches.last != scene.stretch { stretches.append(scene.stretch) }
    if scene.talking || scene.walking || scene.call != nil || scene.progress != done || scene.table.busy || scene.reading != nil {
      (quiet, done) = (scene.now, scene.progress)
    }
    longest = max(longest, scene.now - quiet)
    // Two never speak at once.
    #expect(scene.voices.filter { lines[$0.name] != nil }.count < 2, "\(who): \(scene.voices.map(\.name))")
  }, until: \.finished)
  #expect(ended, "\(who) ends in \(scene.stretch) at \(scene.now)")
  #expect(scene.now < [260, 230, 460][way], "\(who) took \(scene.now)")
  #expect(longest < 34, "\(who) waited \(longest)")
  print(who, Int(scene.now), "s", stretches.map(\.rawValue), said)
  // What the scene cannot do without.
  var needed = ["tried", "both", "something"]
  switch lead {
  case .message: needed += ["kept", "sara", "wherelook", "showme", "likethat", "side"]
  case .rope: needed += ["thatrope", "majmight", "ropewhen", "havealook", "june", "comingapart", "cantsee", "neither2", "askjohan", "hello"]
  case .tin: needed += ["onfriday", "clearstuff", "lineask", "mindhooks", "there", "gone", "couldntsay", "wherexactly", "hello"]
  }
  needed += ["whofirst", "theyllring", "friday"]
  for line in needed { #expect(said.contains(line), "\(who) never hears \(line)") }
  let order = needed.compactMap { said.firstIndex(of: $0) }
  #expect(order == order.sorted(), "\(who): \(said)")
  // Both are rung, neither answers, and only the one she has something to ask can get a question.
  #expect(scene.left.count == 2 && said.contains("sarabox") && said.contains("johanbox"))
  let other: AskingSequence.Swimmer = scene.asked == .sara ? .johan : .sara
  #expect(scene.left[scene.asked] == (way == 0 ? .question : .plain) && scene.left[other] == .plain)
  let questions = said.filter { ["askside", "askrope", "askwhere", "askwhy"].contains($0) }
  #expect(questions.count == (way == 0 ? 1 : 0))
}

/// The rope by the lower landing only comes up if the player went there alone.
@Test func askingRemembersWhoSawTheRope() throws {
  for alone in [false, true] {
    var scene = try start(.message, alone: alone), said: Set<String> = []
    #expect(play(&scene, watch: { said.formUnion($0.voices.map(\.name)) }, until: \.finished))
    #expect(said.contains("landing") == alone && said.contains("norope") == alone && scene.landing == alone)
  }
}

@Test func askingJohanOnlyAsked() throws {
  for softly in [false, true] {
    var scene = try start(.tin, .tin), said: Set<String> = []
    #expect(play(&scene, choosing: { scene in
      let options = scene.options.map(\.answer)
      if options.contains(.heOnlyAsked) { return .answer(softly ? .heOnlyAsked : .back) }
      if options.contains(.back) { return .answer(.back) }
      return scene.suggestion
    }, watch: { said.formUnion($0.voices.map(\.name)) }, until: \.finished))
    #expect(said.contains("askwhy") == softly && said.contains("askwhere") == !softly)
    #expect(scene.progress.softened == softly)
  }
}

/// Whoever says nothing after the tone lets her say the plain words.
@Test func askingToneDoesNotWait() throws {
  var scene = try start(.rope, .calls)
  #expect(play(&scene, choosing: nobody, until: { !$0.options.isEmpty }))
  #expect(scene.options.map(\.answer) == [.first(.sara), .first(.johan)])
  scene.act(.answer(.first(.johan)))
  #expect(play(&scene, within: 30, choosing: nobody, until: { !$0.options.isEmpty }))
  #expect(scene.options.map(\.answer) == [.leave(.question), .leave(.plain)])
  let tone = scene.call!.tone
  #expect(play(&scene, within: 40, choosing: nobody, until: { $0.track.heard("plainjohan") }))
  #expect(scene.now > tone + AskingSequence.patience)
  // Sara has nothing to be asked this way.
  #expect(play(&scene, within: 12, choosing: nobody, until: { !$0.options.isEmpty }))
  scene.act(.answer(.first(.sara)))
  var offered = false
  #expect(play(&scene, within: 60, choosing: nobody, watch: { offered = offered || !$0.options.isEmpty }, until: { $0.left.count == 2 }))
  #expect(!offered)
  #expect(scene.left == [.johan: .plain, .sara: .plain])
}

// MARK: Beginning and coming back

@Test func askingAsksWhatHappenedOnSaturday() throws {
  var scene = AskingSequence(script: try script())
  #expect(scene.undecided && scene.options.count == 3 && scene.suggestion != nil)
  for _ in 0..<60 { scene.advance(by: 1 / 30.0) }
  #expect(scene.now == 0 && scene.veil == 1 && scene.shot.people.isEmpty && scene.targets.isEmpty)
  scene.act(.answer(.lead(.tin)))
  #expect(scene.lead == .tin && !scene.undecided)
  #expect(play(&scene, within: 20, until: \.walking))
}

@Test(arguments: Lead.allCases) private func askingBeginsWhereThePlayerLeft(lead: Lead) throws {
  let own: [Lead: [AskingStretch]] = [.message: [.message], .rope: [.counter, .photos], .tin: [.counter, .tin]]
  for stretch in [.arrive, .wall] + own[lead]! + [.calls] {
    var scene = try start(lead, stretch)
    #expect(scene.veil == 1)
    #expect(play(&scene, until: \.finished), "\(lead), \(stretch) does not lead to the end")
  }
  // One of them has already been rung.
  var scene = AskingSequence(
    script: try script(), from: .init(stretch: .calls, lead: lead, first: .sara, left: ["sara": .plain]))
  #expect(play(&scene, choosing: nobody, until: { !$0.options.isEmpty }))
  #expect(scene.options.map(\.answer) == [.first(.johan)])
  #expect(play(&scene, until: \.finished) && scene.left[.sara] == .plain)
  // The message stays where it was stopped.
  guard lead == .message else { return }
  scene = AskingSequence(script: try script(), from: .init(stretch: .message, lead: .message, watched: .tomas))
  #expect(play(&scene, choosing: nobody, until: { !$0.options.isEmpty }))
  #expect(!scene.options.contains { $0.answer == .look(.hand) })
  #expect(play(&scene, until: \.finished) && scene.watched == .tomas)
}

@Test func askingKeepsItsPlace() throws {
  let store = UserDefaults(suiteName: "AskingUnitTest")!
  defer { store.removePersistentDomain(forName: "AskingUnitTest") }
  var scene = try start(.tin)
  play(&scene, until: { $0.left.count == 1 })
  scene.progress.save(to: store)
  #expect(AskingProgress.load(from: store) == scene.progress && scene.progress.stretch == .calls)
}

/// Nobody hands the phone back before they have found what they came for.
@Test func askingPicturesNeedTheDate() throws {
  var scene = try start(.rope, .photos)
  #expect(play(&scene, within: 12, choosing: nobody, until: { $0.track.heard("ladderpic") }))
  scene.act(.close)
  #expect(scene.reading == .photos)
  scene.act(.enlarge(true))
  #expect(!scene.enlarged)
  scene.act(.photo(2))
  scene.act(.enlarge(true))
  #expect(scene.photo == 2 && scene.enlarged)
  scene.act(.photo(1))
  #expect(!scene.enlarged)
  scene.act(.photo(2))
  scene.act(.date)
  #expect(play(&scene, within: 40, choosing: nobody, until: { $0.track.heard("neither2") }))
  scene.act(.close)
  #expect(scene.reading == nil)
  #expect(play(&scene, until: \.finished))
}

// MARK: How it looks

/// A place in the axes of the kiosk.
private func yard(_ p: SIMD3<Float>) -> SIMD2<Float> { Tabletop.yard(p) }
private struct Rest: Decodable { let rest: [SIMD3<Float>] }
private struct Clothes: Decodable { let people: [String: Rest] }

/// Nobody and nothing jumps while the picture can be seen, and nobody freezes.
@Test(arguments: Lead.allCases, [0, 1, 2]) private func askingMovesWithoutBreaks(lead: Lead, way: Int) throws {
  func file(_ name: String) throws -> Data { try Data(contentsOf: Resources.url(name)) }
  let acts = try Acts(file("Asking/Acts.bin"), index: file("Asking/Acts.json"))
  var rests: [String: [SIMD3<Float>]] = [:]
  for cast in ["Asking", "Closing", "Boathouses", "Pier"] {
    guard let data = try? file("\(cast)/Cast.json") else { continue }
    rests.merge(try JSONDecoder().decode(Clothes.self, from: data).people.mapValues(\.rest)) { a, _ in a }
  }
  rests["elin"] = try JSONDecoder().decode(Rest.self, from: file("Pier/Motion.json")).rest
  var scene = try start(lead)
  var before: [String: [SIMD3<Float>]] = [:], speed: [String: [SIMD3<Float>]] = [:], stirred: [String: Double] = [:]
  var things: [String: SIMD3<Float>] = [:]
  var last = PierView(eye: .zero, yaw: 0, pitch: 0), dark = true
  var worst: [String: Float] = [:]
  func note(_ what: String, _ size: Float) { worst[what] = max(worst[what] ?? 0, size) }
  play(&scene, choosing: ways[way].1, watch: { scene in
    // Behind the pages nothing is seen but a dim shape.
    let shot = scene.shot, black = scene.veil > 0.97 || (scene.page?.share ?? 0) > 0.9, view = shot.view!
    let sight = shot.sight(aspect: 2.4)
    var here: [String: [SIMD3<Float>]] = [:]
    for person in shot.people {
      guard let rest = rests[person.id] else {
        note("\(person.id) has no body", 1)
        continue
      }
      let skeleton = Skeleton(rest: rest)
      guard let pose = acts.pose(person.acts, on: skeleton) else {
        note("\(person.acts.map(\.act)) is missing", 1)
        continue
      }
      let places = skeleton.places(pose), names = person.acts.map(\.act)
      here[person.id] = places
      // Elin gets up and sits down where nobody can see it.
      let seen = sight.sees(places.reduce(places[0], simd_min) - 0.2, places.reduce(places[0], simd_max) + 0.2)
      guard let old = before[person.id], !black, !dark, seen else {
        stirred[person.id] = scene.now
        speed[person.id] = nil
        continue
      }
      if zip(places, old).contains(where: { simd_distance($0, $1) > 0.00005 }) { stirred[person.id] = scene.now }
      if person.id != "you", scene.now - (stirred[person.id] ?? 0) > 0.5 { note("\(names.last!) freezes", Float(scene.now)) }
      for j in places.indices {
        let now = places[j] - old[j]
        if let fast = speed[person.id]?[j], simd_length(now - fast) > 0.16 {
          note("\(names) joint \(j) jerks", simd_length(now - fast))
        }
        speed[person.id, default: places.map { _ in .zero }][j] = now
      }
      let near = simd_distance(SIMD2(places[0].x, places[0].y), SIMD2(view.eye.x, view.eye.y))
      if person.id != "you", near < 0.50 { note("the player walks into \(person.id), \(names), \(scene.place), \(scene.stretch)", 1 / near) }
    }
    before = here
    for (name, move) in shot.moves {
      let p = SIMD3(move.columns.3.x, move.columns.3.y, move.columns.3.z)
      if let old = things[name], !black, !dark, simd_distance(p, old) > 0.10, sight.sees(p - 0.1, p + 0.1) || sight.sees(old - 0.1, old + 0.1) {
        note("\(name) jumps in \(scene.stretch) at \(Int(scene.now))", simd_distance(p, old))
      }
      things[name] = p
    }
    for name in things.keys where shot.moves[name] == nil { things[name] = nil }
    if !black, !dark {
      if simd_distance(view.eye, last.eye) > 0.10 { note("the player leaps in \(scene.stretch)", simd_distance(view.eye, last.eye)) }
      let turned = abs(remainder(view.yaw - last.yaw, 2 * .pi))
      if turned > 0.16 { note("the view swings round in \(scene.stretch)", turned) }
    }
    last = view
    dark = black
  }, until: \.finished)
  #expect(scene.finished)
  #expect(worst.isEmpty, "\(lead), \(ways[way].0): \(worst.sorted { $0.key < $1.key }.map { "\($0.key) \($0.value)" }.joined(separator: "\n"))")
}

/// The player goes round what stands there, and nowhere through it.
@Test(arguments: Lead.allCases) private func askingHasWalls(lead: Lead) throws {
  // In the axes of the kiosk: its walls with the counter below the hatch, the low wall, and the bin.
  let boxes: [(String, SIMD2<Float>, SIMD2<Float>)] = [
    ("the kiosk", .init(-2.2, -3.4), .init(2.2, 0.05)), ("the low wall", .init(-3.75, -3.2), .init(-3.25, 0.9)),
  ]
  var scene = try start(lead), worst: [String: String] = [:]
  play(&scene, watch: { scene in
    // On the wall they sit, and over the counter they lean.
    guard scene.walking else { return }
    let p = yard(scene.view.eye)
    for (name, low, high) in boxes where simd_distance(p, simd_clamp(p, low, high)) < (name == "the kiosk" ? 0.24 : 0.0) {
      worst[name] = "\(p) at \(scene.now), to \(scene.place)"
    }
  }, until: \.finished)
  #expect(worst.isEmpty, "\(lead): \(worst)")
}

/// What her phone shows is what is happening to it.
@Test func askingPhoneShowsTheCall() throws {
  var scene = try start(.message, .calls), pages: [String] = []
  play(&scene, watch: { scene in
    let page = switch scene.display {
    case .names: "names"
    case .call(let who, let seconds): seconds == nil ? "rings \(who)" : "talks \(who)"
    case .ended(let who): "ended \(who)"
    case .thread: "thread"
    default: "other"
    }
    if pages.last != page { pages.append(page) }
  }, until: \.finished)
  #expect(pages == [
    "names", "rings Sara", "talks Sara", "ended Sara", "names", "rings Johan", "talks Johan", "ended Johan", "names", "thread",
  ])
}

/// Her phone may not hold up the picture. A page that ticks on is ready before it is wanted, a page that
/// comes as a surprise follows soon after, and until then the phone shows what it showed.
@Test func askingPagesComeWithoutWaiting() async throws {
  let pages = try PhonePages(try #require(MTLCreateSystemDefaultDevice()))
  let first = try pages.texture(.call("Sara", seconds: 4), waits: false)
  var shown = first
  // The next second comes a second later. Here it gets a tenth of that.
  try await Task.sleep(for: .milliseconds(100))
  for second in 5...7 {
    let next = try pages.texture(.call("Sara", seconds: second), waits: false)
    #expect(next !== shown, "second \(second)")
    shown = next
    try await Task.sleep(for: .milliseconds(100))
  }
  #expect(try pages.texture(.ended("Sara"), waits: false) === shown)
  try await Task.sleep(for: .milliseconds(100))
  #expect(try pages.texture(.ended("Sara"), waits: false) !== shown)
  // A saved picture always shows the right page.
  #expect(try pages.texture(.names, waits: true) !== shown)
  #expect(PhonePage.message(step: 3, playing: true).next == .message(step: 4, playing: true))
  #expect(PhonePage.message(step: 3, playing: false).next == nil)
  #expect(PhonePage.message(step: PhonePage.steps, playing: true).next == nil)
  #expect(PhonePage.call("Johan", seconds: nil).next == .call("Johan", seconds: 0))
}
