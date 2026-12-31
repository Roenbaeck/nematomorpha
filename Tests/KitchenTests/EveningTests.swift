import Foundation
import Metal
import Testing
import simd

@testable import Kitchen

private func script() throws -> [String: Line] { try Line.load("Evening/Lines.json") }
private func recordings() throws -> Acts {
  try Acts(
    Data(contentsOf: Resources.url("Pier/Acts.bin")),
    index: Data(contentsOf: Resources.url("Pier/Acts.json")))
}
private struct Wardrobe: Decodable {
  struct Part: Decodable {
    let name: String
    let extra: Bool?
  }
  struct Member: Decodable {
    let rest: [SIMD3<Float>]
    let parts: [Part]
  }
  let people: [String: Member]
  static func load() throws -> [String: Member] {
    try JSONDecoder().decode(
      Self.self, from: Data(contentsOf: Resources.url("Pier/Cast.json"))
    ).people
  }
}

/// Somebody who plays the scene.
private enum Player: String, CaseIterable, Sendable {
  /// Does whatever there is to do, does nothing at all, or goes to Elin at once.
  case thorough, idle, straight
  func plays(_ story: inout EveningSequence) {
    switch self {
    case .thorough: if let choice = story.suggestion { story.act(choice) }
    case .straight:
      if story.stretch == .beach {
        story.act(.target(.elin))
      } else if let choice = story.suggestion {
        story.act(choice)
      }
    case .idle: break
    }
  }
}

/// Every line, sound, movement, garment and thing the scene asks for exists.
@Test(arguments: Player.allCases) private func eveningHasEverythingItAsksFor(player: Player) throws {
  let script = try script(), acts = try recordings(), wardrobe = try Wardrobe.load()
  for name in Array(script.keys) + EveningSequence.sounds {
    #expect(try Data(contentsOf: Resources.url("Evening/\(name).m4a")).count > 1000)
  }
  let layout = try JSONSerialization.jsonObject(
    with: Data(contentsOf: Resources.url("Pier/Pier.json"))) as? [String: Any]
  let blocks = (layout?["parts"] as? [[String: Any]] ?? []).flatMap {
    $0["blocks"] as? [[String: Any]] ?? []
  }
  func named(extra: Bool) -> Set<String> {
    Set(blocks.filter { ($0["extra"] as? Bool ?? false) == extra }.compactMap { $0["prop"] as? String })
  }
  var story = EveningSequence(script: script)
  var missing: Set<String> = []
  while story.stretch != .end, story.now < 500 {
    player.plays(&story)
    story.advance(by: 1 / 30.0)
    let shot = story.shot
    for person in shot.people {
      for cue in person.acts {
        let act = acts.act(cue.act)
        if act?.who != person.id { missing.insert("\(person.id): \(cue.act)") }
      }
      let extras = wardrobe[person.id]?.parts.filter { $0.extra == true }.map(\.name) ?? []
      missing.formUnion(person.wears.subtracting(extras).map { "\(person.id) wears \($0)" })
    }
    missing.formUnion(shot.props.subtracting(named(extra: true)))
    missing.formUnion(shot.gone.subtracting(named(extra: false)))
    for voice in story.heard where script[voice.name] == nil && !EveningSequence.sounds.contains(voice.name) {
      missing.insert(voice.name)
    }
  }
  #expect(story.stretch == .end)
  #expect(missing.isEmpty, "\(missing.sorted())")
}

/// The scene ends whatever the player does. Everybody hears what the man asked, the officer gets both
/// what the player saw and what Elin called out, and nobody talks over anybody.
@Test(arguments: Player.allCases) private func eveningAlwaysReachesItsEnd(player: Player) throws {
  let script = try script()
  var story = EveningSequence(script: script)
  var seen: [EveningStretch] = [story.stretch], lines: [Voice] = []
  while story.stretch != .end, story.now < 500 {
    player.plays(&story)
    let yaw = story.view.yaw
    story.advance(by: 1 / 30.0)
    // Whatever can be touched stays where it is in the picture. An arrow never changes its meaning
    // under the finger.
    #expect(
      story.targets.isEmpty || abs(remainder(story.view.yaw - yaw, 2 * .pi)) < 0.01, "\(story.now)")
    if story.stretch != seen.last { seen.append(story.stretch) }
    let spoken = story.voices.filter { script[$0.name] != nil }
    #expect(spoken.count <= 1, "\(spoken.map(\.name))")
    for voice in spoken where !lines.contains(voice) { lines.append(voice) }
    #expect((0...1).contains(story.veil))
  }
  let names = lines.map(\.name)
  #expect(Set(names).count == names.count)
  #expect(seen.contains(.hatch) == (player == .thorough))
  #expect(seen.contains(.told) == (player != .thorough))
  #expect(seen.contains(.sara) == (player == .thorough))
  #expect(seen.last(where: { $0 != .end }) == .road)
  #expect(story.now > 130 && story.now < 400, "\(story.now)")
  func before(_ a: String, _ b: String) -> Bool {
    guard let i = names.firstIndex(of: a), let j = names.firstIndex(of: b) else { return false }
    return i < j
  }
  #expect(before("asked", "whom") && before("whom", "hoping") && before("account", "film"))
  #expect(before("film", "original") && before("asked", "under"))
  #expect(before("saw", "heardshort") || before("heard", "saw"))
  #expect(before("johan", "group") && before("jumped", "homefirst"))
  // Whoever comes past Sara hears what Elin keeps asking, by the bench or on the way.
  #expect(before("gotit", "hey"))
  // Elin hears of the question too, from Maj or from the player.
  #expect(names.contains("askedher") == (player == .thorough))
  #expect(names.contains("comeover") == (player != .thorough))
  // Whoever is cut off by a black picture has finished speaking.
  for (one, next) in zip(lines, lines.dropFirst()) {
    #expect(next.since >= one.since + (script[one.name]?.seconds ?? 0), "\(one.name) \(next.name)")
  }
}

/// Neither this scene nor the one before tells what Elin had in her hand. She does that herself, in the
/// kitchen.
@Test func nobodySpeaksOfHairBeforeTheKitchen() throws {
  for file in ["Shallows/Lines.json", "Evening/Lines.json"] {
    for line in try Line.load(file).values {
      let words = line.text.lowercased().split { !$0.isLetter }
      #expect(!words.contains { $0.hasPrefix("hair") || $0 == "strand" || $0 == "strands" }, "\(line.text)")
    }
  }
}

/// The music goes on until the player turns it off, and grows louder on the way to it.
@Test func eveningMusicStops() throws {
  var story = EveningSequence(script: try script())
  func music() -> Bool { story.heard.contains { $0.name == "Music" } }
  while story.targets.isEmpty, story.now < 20 { story.advance(by: 1 / 30.0) }
  let far = story.level("Music")
  #expect(music())
  story.act(.target(.speaker))
  var louder = far
  while story.walking {
    story.advance(by: 1 / 30.0)
    #expect(story.level("Music") >= louder - 0.02)
    louder = story.level("Music")
  }
  #expect(louder > far + 0.2 && music())
  story.act(.target(.speaker))
  #expect(!music() && story.stretch == .camp)
}

/// The sleeves turn under the finger, stay where they are let go, and finish by themselves.
@Test func eveningTurnsTheSleeves() throws {
  var story = EveningSequence(script: try script(), from: .init(stretch: .wall))
  while !story.canTurn, story.now < 60 { story.advance(by: 1 / 30.0) }
  #expect(story.canTurn && story.sleeves != nil)
  story.act(.draw(.left, .init(-0.1, 0.2)))
  let some = story.turned.x
  #expect(some > 0.1 && some < 0.6 && story.turned.y == 0)
  story.act(.draw(.left, .init(-0.1, 0.3)))
  #expect(story.turned.x > some)
  story.act(.release(.left))
  let left = story.turned.x
  for _ in 0..<30 { story.advance(by: 1 / 30.0) }
  #expect(story.turned.x == left && story.turned.y == 0)
  // A new hold goes on from there, and the last bit comes by itself.
  story.act(.draw(.left, .zero))
  #expect(abs(story.turned.x - left) < 0.01)
  story.act(.draw(.left, .init(-0.25, 0.6)))
  for _ in 0..<30 { story.advance(by: 1 / 30.0) }
  #expect(story.turned.x == 1)
  story.act(.turn(.right))
  while story.stretch == .wall, story.now < 120 { story.advance(by: 1 / 30.0) }
  #expect(story.turned.min() == 1)
  #expect(story.stretch == .told && story.sleeves == nil)
}

/// Whoever goes by the captions can read the question for as long as it waits, and a sound is only
/// named while it can be heard.
@Test func eveningCaptionsFitWhatIsHeard() throws {
  let script = try script()
  var story = EveningSequence(script: script), named: [String: Double] = [:]
  while story.stretch != .end, story.now < 500 {
    story.advance(by: 1 / 30.0)
    guard let caption = story.caption else {
      #expect(story.options.isEmpty)
      continue
    }
    if !story.options.isEmpty {
      #expect(caption.text == script[story.stretch == .road ? "jumped" : "account"]?.text)
    }
    if caption.speaker.isEmpty { named[caption.text, default: 0] += 1 / 30.0 }
  }
  #expect(named.count == 3 && named.values.allSatisfy { $0 > 1.5 && $0 < 2.6 }, "\(named)")
}

/// A touch on the ring at an armhole turns the sleeve, and whoever still looks around is not hurried.
@Test func eveningWaitsForThePlayer() throws {
  var story = EveningSequence(script: try script(), from: .init(stretch: .wall, helped: true, accounted: true))
  while !story.canTurn || story.talking, story.now < 60 { story.advance(by: 1 / 30.0) }
  let ring = try #require(story.sleeves?.armhole(1, aspect: 2.17))
  story.act(.touch(.init(ring.x * 2 - 1, 1 - ring.y * 2), aspect: 2.17))
  for _ in 0..<60 { story.advance(by: 1 / 30.0) }
  #expect(story.turned == .init(0, 1))

  story = EveningSequence(script: try script(), from: .init(stretch: .beach))
  while story.now < 90 {
    story.advance(by: 1 / 30.0)
    if Int(story.now * 30) % 60 == 0 { story.act(.look(.init(0.01, 0))) }
  }
  #expect(story.stretch == .beach && !story.walking && story.targets.count == 3)
  // From there nobody stands in front of anybody else.
  let marks = story.targets.map { Gaze.from(story.view.eye, at: $0.place).x }.sorted()
  for (a, b) in zip(marks, marks.dropFirst()) { #expect(b - a > 0.10) }
}

/// Leaving in the middle brings the player back to the same stretch. A conversation is taken up again
/// from the beach, and one that is over does not come back.
@Test(arguments: EveningStretch.allCases.dropLast()) func eveningGoesOnFrom(stretch: EveningStretch) throws {
  let suite = "EveningTests-\(stretch)"
  let store = try #require(UserDefaults(suiteName: suite))
  defer { store.removePersistentDomain(forName: suite) }
  EveningProgress(stretch: stretch, helped: true, accounted: false).save(to: store)
  let progress = try #require(EveningProgress.load(from: store))
  var story = EveningSequence(script: try script(), from: progress)
  #expect(story.stretch == ([.sara, .hatch].contains(stretch) ? .beach : stretch))
  #expect(!story.targets.contains { $0.mark == .sara })
  #expect(story.shot.people.contains { $0.id == "elin" })
  while story.stretch != .end, story.now < 400 { story.advance(by: 1 / 30.0) }
  #expect(story.stretch == .end)
}

/// Nobody jumps from one pose to another while the picture can be seen, and nobody freezes in one.
@Test(arguments: Player.allCases) private func eveningMovesWithoutBreaks(player: Player) throws {
  let script = try script(), acts = try recordings(), wardrobe = try Wardrobe.load()
  struct Rest: Decodable { let rest: [SIMD3<Float>] }
  let elin = try JSONDecoder().decode(
    Rest.self, from: Data(contentsOf: Resources.url("Pier/Motion.json"))).rest
  var story = EveningSequence(script: script)
  var before: [String: [SIMD3<Float>]] = [:], speed: [String: [SIMD3<Float>]] = [:]
  var stirred: [String: Double] = [:]
  var last = SIMD3<Float>.zero, dark = true
  while story.stretch != .end, story.now < 500 {
    player.plays(&story)
    story.advance(by: 1 / 30.0)
    let shot = story.shot, black = story.veil > 0.97
    var here: [String: [SIMD3<Float>]] = [:]
    for person in shot.people {
      let skeleton = Skeleton(rest: person.id == "elin" ? elin : wardrobe[person.id]!.rest)
      let places = skeleton.places(try #require(acts.pose(person.acts, on: skeleton)))
      let key = person.id + (person.acts.last!.act == "rescue.pier" ? "2" : "")
      here[key] = places
      #expect(places.allSatisfy { $0.x.isFinite && $0.y.isFinite && $0.z.isFinite })
      guard let old = before[key], !black, !dark else {
        stirred[key] = story.now
        continue
      }
      if zip(places, old).contains(where: { simd_distance($0, $1) > 0.00005 }) { stirred[key] = story.now }
      #expect(
        story.now - (stirred[key] ?? 0) < 0.5, "\(key) freezes in \(person.acts.last!.act) at \(story.now)")
      for j in places.indices {
        let now = places[j] - old[j]
        if let fast = speed[key]?[j] {
          #expect(
            simd_length(now - fast) < 0.16,
            "\(key) joint \(j) in \(person.acts.map(\.act)) at \(story.now)")
        }
        speed[key, default: places.map { _ in .zero }][j] = now
      }
    }
    if black { speed = [:] }
    before = here
    // The player walks, too, and never leaps.
    let eye = shot.view!.eye
    if !black, !dark { #expect(simd_distance(eye, last) < 0.12, "\(story.stretch) \(story.now)") }
    last = eye
    dark = black
  }
}

/// Any moment of the scene can be drawn, and its people really show.
@MainActor @Test func eveningDrawsItsPeople() throws {
  guard MTLCreateSystemDefaultDevice() != nil else { return }
  let renderer = try PierRenderer()
  let d = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .bgra8Unorm, width: 480, height: 222, mipmapped: false)
  d.storageMode = .shared
  d.usage = .renderTarget
  let texture = try #require(renderer.device.makeTexture(descriptor: d))
  func render(_ shot: PierShot) throws -> [UInt8] {
    try renderer.render(into: texture, shot: shot)
    var bytes = [UInt8](repeating: 0, count: 480 * 222 * 4)
    texture.getBytes(
      &bytes, bytesPerRow: 480 * 4, from: MTLRegionMake2D(0, 0, 480, 222), mipmapLevel: 0)
    return bytes
  }
  for stretch in [EveningStretch.music, .wall, .told, .numbers, .leave, .road] {
    var story = EveningSequence(script: try script(), from: .init(stretch: stretch))
    for _ in 0..<90 { story.advance(by: 1 / 30.0) }
    var alone = story.shot
    // Without Elin the renderer would put her on the pier, so she goes where nobody sees her.
    alone.people = story.shot.people.filter { $0.id == "elin" }.map {
      var far = $0
      far.acts = [ActCue(act: "elin.climb", time: 0)]
      return far
    }
    let a = try render(story.shot), b = try render(alone)
    let changed = zip(a, b).filter { abs(Int($0) - Int($1)) > 6 }.count
    #expect(changed > 900, "\(stretch) \(changed)")
  }
}

/// Shade is shared between neighbouring pixels. Along thin edges it used to pick up whatever was left in the
/// GPU, and the table behind the bench glinted while Sara spoke.
@MainActor @Test func eveningStaysStill() async throws {
  guard let device = MTLCreateSystemDefaultDevice(), device.supportsFamily(.apple7) else { return }
  let renderer = try PierRenderer()
  try await Task.detached { try renderer.prepare(.dusk) }.value
  var story = EveningSequence(script: try script())
  for _ in 0..<9000 where story.stretch != .sara || story.elapsed < 14 {
    Player.thorough.plays(&story)
    story.advance(by: 1 / 30.0)
  }
  #expect(story.stretch == .sara)
  let (width, height) = (1748, 804)
  let d = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .bgra8Unorm, width: width, height: height, mipmapped: false)
  d.storageMode = .shared
  d.usage = .renderTarget
  let texture = try #require(renderer.device.makeTexture(descriptor: d))
  func render() throws -> [UInt8] {
    try renderer.render(into: texture, shot: story.shot)
    var bytes = [UInt8](repeating: 0, count: width * height * 4)
    texture.getBytes(
      &bytes, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
    return bytes
  }
  let first = try render()
  for _ in 0..<4 {
    let apart = zip(first, try render()).lazy.map { abs(Int($0) - Int($1)) }.max()
    #expect(try #require(apart) < 12)
  }
}

/// Where a joint of somebody is in the picture that the player sees.
private func sight(_ joint: Int, of id: String, in story: EveningSequence, _ acts: Acts) throws -> SIMD2<Float> {
  let skeleton = Skeleton(rest: try #require(try Wardrobe.load()[id]).rest)
  let person = try #require(story.shot.people.first { $0.id == id })
  let pose = try #require(acts.pose(person.acts, on: skeleton))
  let place = pose[joint] * SIMD4(skeleton.rest[joint], 1)
  return try #require(story.shot.sight(aspect: 2.168).point(.init(place.x, place.y, place.z)))
}

/// The rings lie on what they are for: her watch, and the kiosk instead of the face that hides it.
@Test func ringsLieOnWhatTheyMean() throws {
  let acts = try recordings(), wide = SIMD2<Float>(2.168, 1)
  var story = EveningSequence(script: try script(), from: .init(stretch: .beach))
  func ring(_ mark: EveningSequence.Mark) -> SIMD2<Float>? {
    story.targets.first { $0.mark == mark }.flatMap { story.shot.sight(aspect: 2.168).point($0.place) }
  }
  while ring(.sara) == nil, story.now < 20 { story.advance(by: 1 / 30.0) }
  story.act(.target(.sara))
  while ring(.watch) == nil, story.now < 60 { story.advance(by: 1 / 30.0) }
  for _ in 0..<240 {
    story.advance(by: 1 / 30.0)
    let wrist = try sight(20, of: "sara", in: story, acts)
    #expect(simd_length((try #require(ring(.watch)) - wrist) * wide) < 0.15, "\(story.elapsed)")
    var other = story
    other.act(.touch(wrist, aspect: 2.168))
    #expect(other.targets.isEmpty)
  }
  story.act(.target(.watch))
  while ring(.hatch) == nil, story.now < 120 { story.advance(by: 1 / 30.0) }
  for _ in 0..<600 {
    story.advance(by: 1 / 30.0)
    guard let kiosk = ring(.hatch) else { continue }
    let head = try sight(4, of: "sara", in: story, acts)
    #expect(simd_length((kiosk - head) * wide) > 0.3, "\(story.elapsed)")
  }
}

/// A caption that has gone does not come back, and none blinks between two lines. That also holds for
/// somebody who touches things as soon as they can.
@Test(arguments: [0, 0.25, 0.45, 60]) func captionsDoNotFlicker(patience: Double) throws {
  var story = EveningSequence(script: try script())
  var ready: Double?, last: String?, gone = -10.0, seen: Set<String> = []
  while story.stretch != .end, story.now < 500 {
    if let choice = story.suggestion {
      ready = ready ?? story.now
      if story.now - ready! >= patience {
        story.act(choice)
        ready = nil
      }
    } else {
      ready = nil
    }
    story.advance(by: 1 / 30.0)
    let caption = story.caption?.text
    if caption != last {
      if last != nil { gone = story.now }
      if let caption, !caption.hasPrefix("[") {
        #expect(seen.insert(caption).inserted, "\(caption) again at \(story.now)")
      }
      if caption != nil, last == nil { #expect(story.now - gone > 0.16, "\(caption!) at \(story.now)") }
      last = caption
    }
  }
}

/// Whoever looks down while the view is led somewhere is not thrown back by the next touch.
@Test func gazeHasOneLimit() throws {
  var story = EveningSequence(script: try script())
  while story.targets.isEmpty { story.advance(by: 1 / 60.0) }
  story.act(.target(.speaker))
  for _ in 0..<40 { story.advance(by: 1 / 60.0) }
  for _ in 0..<12 {
    story.act(.look(.init(0, -0.04)))
    story.advance(by: 1 / 60.0)
  }
  while story.targets.isEmpty { story.advance(by: 1 / 60.0) }
  let before = story.view.pitch
  story.act(.look(.init(0.005, 0)))
  #expect(abs(story.view.pitch - before) < 0.01)
}
