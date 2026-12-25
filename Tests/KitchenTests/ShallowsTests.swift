import Foundation
import Metal
import Testing
import simd

@testable import Kitchen

private func script() throws -> [String: Line] { try Line.load("Shallows/Lines.json") }
private func recordings() throws -> Acts {
  try Acts(
    Data(contentsOf: Resources.url("Pier/Acts.bin")),
    index: Data(contentsOf: Resources.url("Pier/Acts.json")))
}

/// Every line, sound and movement the scene asks for exists.
@Test func shallowsHasEverythingItAsksFor() throws {
  let script = try script(), acts = try recordings()
  for name in script.keys {
    #expect(try Data(contentsOf: Resources.url("Shallows/\(name).m4a")).count > 1000)
  }
  for name in ShallowsSequence.sounds {
    #expect(try Data(contentsOf: Resources.url("Shallows/\(name).m4a")).count > 1000)
  }
  var story = ShallowsSequence(script: script)
  while story.stretch != .end, story.now < 400 {
    if let choice = story.suggestion { story.act(choice) }
    story.advance(by: 1 / 30.0)
    for person in story.shot.people {
      for cue in person.acts { #expect(acts.act(cue.act) != nil, "\(cue.act)") }
    }
    for voice in story.heard {
      #expect(
        script[voice.name] != nil || ShallowsSequence.sounds.contains(voice.name)
          || ["Ambience", "Walk"].contains(voice.name), "\(voice.name)")
    }
  }
  #expect(story.stretch == .end)
}

/// The scene ends the same way whether the player does everything or nothing at all.
@Test(arguments: [true, false]) func shallowsAlwaysReachesItsEnd(helps: Bool) throws {
  let script = try script()
  var story = ShallowsSequence(script: script)
  var seen: [Stretch] = [story.stretch]
  var lines: [String] = []
  var talk = 0
  while story.stretch != .end, story.now < 400 {
    if helps, let choice = story.suggestion { story.act(choice) }
    story.advance(by: 1 / 30.0)
    if story.stretch != seen.last { seen.append(story.stretch) }
    let spoken = story.voices.filter { script[$0.name] != nil }
    for voice in spoken where !lines.contains(voice.name) { lines.append(voice.name) }
    talk = max(talk, spoken.count)
    let speakers = spoken.compactMap { script[$0.name]?.who }
    #expect(Set(speakers).count == speakers.count, "\(spoken.map(\.name))")
    #expect((0...1).contains(story.veil))
  }
  #expect(seen == Stretch.allCases)
  #expect(story.now > 120 && story.now < 250, "\(story.now)")
  let elin = try #require(story.shot.people.first { $0.id == "elin" })
  #expect(elin.sheds == ["goggles", "lens"])
  // Nobody talks over anybody.
  #expect(talk <= 1)
  #expect(lines.contains(helps ? "there" : "here"))
  #expect(lines.contains(helps ? "address" : "local"))
  #expect(lines.contains(helps ? "ask" : "offer"))
  #expect(lines.contains("coming") && lines.contains("got") && lines.contains("elin"))
}

/// A man who ducks under a pier comes up on the other side of it. Nobody calls it an accident before
/// they have looked there and he has been gone far longer than that takes.
@Test(arguments: [true, false]) func shallowsWaitsBeforeTheAlarm(helps: Bool) throws {
  let script = try script()
  var story = ShallowsSequence(script: script, from: .under)
  // Where he is drawn under, in tomas.under.
  let gone = 3.4
  var begun: [String: Double] = [:], places: [ShallowsSequence.Place] = []
  while story.stretch != .point, story.now < 90 {
    if helps, let choice = story.suggestion { story.act(choice) }
    story.advance(by: 1 / 30.0)
    if story.place != places.last { places.append(story.place) }
    for voice in story.voices where begun[voice.name] == nil { begun[voice.name] = voice.since }
  }
  let looked = try #require(begun["empty"]), asked = try #require(begun["long"])
  let up = try #require(begun["up"]), help = try #require(begun["help"])
  #expect(begun["other"]! < begun["check"]! && begun["check"]! < looked && looked < asked)
  #expect(asked < up && up < help && help < begun["Dial"]!)
  #expect(up - gone > 30 && up - gone < 45, "\(up - gone)")
  #expect(places.suffix(2) == [.east, .edge])
  #expect(story.call.map { $0 < 3 } == true)
}

/// Elin says "No, look at him" only to somebody who looked elsewhere, and never over herself.
@Test func shallowsAnswersWhatThePlayerDoes() throws {
  let script = try script()
  func lines(_ play: (inout ShallowsSequence) -> Void) -> [Voice] {
    var story = ShallowsSequence(script: script, from: .listen)
    var lines: [Voice] = []
    while story.stretch == .listen, story.now < 60 {
      play(&story)
      story.advance(by: 1 / 30.0)
      for voice in story.voices where script[voice.name] != nil && !lines.contains(voice) {
        lines.append(voice)
      }
    }
    return lines
  }
  let quiet = lines { _ in }.map(\.name)
  #expect(quiet.contains("still") && !quiet.contains("standing"))
  let restless = lines { if $0.now < 1 { $0.act(.look(.init(0.06, 0))) } }.map(\.name)
  #expect(restless.contains("standing") && !restless.contains("still"))
  let curious = lines { story in
    if story.canWalk { story.act(.walk) }
    if story.canShow { story.act(.photo) }
  }
  #expect(curious.contains { $0.name == "notnow" })
  for (one, next) in zip(curious, curious.dropFirst()) {
    #expect(next.since >= one.since + (script[one.name]?.seconds ?? 0), "\(one.name) \(next.name)")
  }
}

/// The way to the sign stays open until somebody has gone to meet the ambulance.
@Test func shallowsLetsThePlayerRunLate() throws {
  let script = try script()
  var story = ShallowsSequence(script: script, from: .search)
  while !story.addressed, story.now < 60 { story.advance(by: 1 / 30.0) }
  #expect(story.addressed && story.canRun)
  story.act(.run)
  while story.target == nil, story.stretch == .search, story.now < 90 {
    story.advance(by: 1 / 30.0)
  }
  #expect(story.target?.mark == .cyclist)
}

/// Pointing works on the picture itself, and a touch in the wrong place does no harm.
@Test func shallowsPointing() throws {
  var story = ShallowsSequence(script: try script(), from: .point)
  while story.target == nil, story.now < 20 { story.advance(by: 1 / 30.0) }
  #expect(story.target?.mark == .board)
  let aspect: Float = 2.17
  var shot = PierShot()
  shot.view = story.view
  let sight = shot.sight(aspect: aspect)
  let far = try #require(sight.point(.init(0.2, 8.0, 0.441)))
  story.act(.touch(far, aspect: aspect))
  #expect(!story.pointed)
  let board = try #require(sight.point(.init(-0.9, 5.9, 0.441)))
  let there = try #require(sight.ground(at: board, height: 0.441))
  #expect(simd_distance(there, .init(-0.9, 5.9, 0.441)) < 0.001)
  story.act(.touch(board, aspect: aspect))
  #expect(story.pointed)
  for _ in 0..<60 { story.advance(by: 1 / 30.0) }
  #expect(story.stretch == .cross)
}

/// Leaving in the middle brings the player back to the same stretch, never to an earlier one.
@Test(arguments: Stretch.allCases.dropLast()) func shallowsGoesOnFrom(stretch: Stretch) throws {
  var story = ShallowsSequence(script: try script(), from: stretch)
  #expect(story.stretch == stretch)
  #expect((story.call != nil) == [.point, .cross, .search, .found, .sand].contains(stretch))
  let people = Set(story.shot.people.map(\.id))
  #expect(people.contains("elin") && people.contains("sara"))
  #expect(people.contains("tomas") == ![.wait, .alarm, .point, .cross, .search].contains(stretch))
  let suite = "ShallowsTests-\(stretch)"
  let store = try #require(UserDefaults(suiteName: suite))
  defer { store.removePersistentDomain(forName: suite) }
  ShallowsProgress(stretch: story.stretch).save(to: store)
  #expect(ShallowsProgress.load(from: store)?.stretch == stretch)
  while story.stretch != .end, story.now < 300 { story.advance(by: 1 / 30.0) }
  #expect(story.stretch == .end)
}

/// Nobody jumps from one pose to another when the story moves on without a cut, and nobody who
/// stands on something solid sinks into it or floats above it.
@Test func shallowsMovesWithoutBreaks() throws {
  let script = try script(), acts = try recordings()
  let elin = try JSONDecoder().decode(
    Rest.self, from: Data(contentsOf: Resources.url("Pier/Motion.json"))).rest
  let cast = try JSONDecoder().decode(
    Company.self, from: Data(contentsOf: Resources.url("Pier/Cast.json"))).people
  var story = ShallowsSequence(script: script)
  var before: [String: [SIMD3<Float>]] = [:], speed: [String: [SIMD3<Float>]] = [:]
  var stretch = story.stretch
  while story.stretch != .end, story.now < 400 {
    if let choice = story.suggestion { story.act(choice) }
    story.advance(by: 1 / 30.0)
    let jump = story.stretch != stretch && [.found, .sand, .crews].contains(story.stretch)
    stretch = story.stretch
    if jump { before = [:]; speed = [:] }
    var here: [String: [SIMD3<Float>]] = [:]
    for person in story.shot.people {
      let skeleton = Skeleton(rest: person.id == "elin" ? elin : cast[person.id]!.rest)
      let pose = try #require(acts.pose(person.acts, on: skeleton))
      let places = skeleton.places(pose)
      let key = person.id + (person.acts.last!.act == "medic.far" ? "2" : "")
      here[key] = places
      #expect(places.allSatisfy { $0.x.isFinite && $0.y.isFinite && $0.z.isFinite })
      guard let last = before[key] else { continue }
      for j in places.indices {
        let now = places[j] - last[j]
        if let old = speed[key]?[j] {
          #expect(
            simd_length(now - old) < 0.16,
            "\(key) joint \(j) in \(person.acts.map(\.act)) at \(story.now)")
        }
        speed[key, default: places.map { _ in .zero }][j] = now
      }
    }
    before = here
  }
}
/// Something has stayed in Elin's hand. She lifts it closed, opens it, shakes it and brushes it off, and
/// on the shore she wipes it on her leg. The player never sees anything there, so her hands have to tell it.
@Test func elinShakesHerHand() throws {
  let acts = try recordings()
  let skeleton = Skeleton(
    rest: try JSONDecoder().decode(
      Rest.self, from: Data(contentsOf: Resources.url("Pier/Motion.json"))
    ).rest)
  func hand(_ act: String, _ time: Double) throws
    -> (wrist: SIMD3<Float>, left: SIMD3<Float>, bent: Float, tip: Float)
  {
    let p = skeleton.places(
      try #require(acts.pose([ActCue(act: act, time: time, share: 1)], on: skeleton)))
    let palm = simd_normalize(p[10] - p[9]), finger = simd_normalize(p[11] - p[10])
    return (p[9], p[20], acos(simd_dot(palm, finger)) * 180 / .pi, p[11].z - p[9].z)
  }
  // Closed from the moment he is drawn away from her until she has it in front of her eyes. Then open.
  for t in stride(from: 5.0, through: 8.0, by: 0.1) {
    #expect(try hand("elin.fallback", t).bent > 42, "\(t)")
  }
  let shut = try hand("elin.fallback", 8), open = try hand("elin.fallback", 9.7)
  #expect(open.bent < shut.bent - 25)
  #expect(shut.wrist.z > (try hand("elin.fallback", 6.6)).wrist.z + 0.25)
  // Thrown down at least three times, by a good part of its length.
  let tips = try stride(from: 10.3, through: 11.75, by: 1 / 30.0).map {
    try hand("elin.fallback", $0).tip
  }
  var throwing = false, throwsDown = 0
  for tip in tips {
    if !throwing, tip < -0.08 { throwing = true; throwsDown += 1 }
    if tip > -0.04 { throwing = false }
  }
  #expect(throwsDown >= 3, "\(tips)")
  // The other hand supports it, lets go of it in the fright, and comes back.
  func apart(_ time: Double) throws -> Float {
    let both = try hand("elin.fallback", time)
    return simd_distance(both.wrist, both.left)
  }
  for t in [8.2, 9.7, 13.9] {
    let distance = try apart(t)
    #expect(distance < 0.17, "\(t)")
  }
  #expect(try apart(10.6) > 0.4)
  // On the shore it goes down to her thigh and comes back up to her eyes. She wipes it there
  // once more when the player calls, who has only turned to her then.
  let eyes = try hand("elin.shore", 4.5).wrist.z
  #expect(try hand("elin.shore", 6.8).wrist.z < eyes - 0.2)
  #expect(abs(try hand("elin.shore", 8.6).wrist.z - eyes) < 0.05)
  #expect(try hand("elin.lookup", 1.3).wrist.z < eyes - 0.2)
}
private struct Rest: Decodable { let rest: [SIMD3<Float>] }
private struct Company: Decodable { let people: [String: Rest] }

/// Any moment of the scene can be drawn, and its people really show.
@MainActor @Test func shallowsDrawsItsPeople() throws {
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
  for stretch in [Stretch.listen, .search, .found, .sand, .crews] {
    var story = ShallowsSequence(script: try script(), from: stretch)
    for _ in 0..<60 { story.advance(by: 1 / 30.0) }
    var alone = story.shot
    alone.people = alone.people.filter { $0.id == "elin" }
    let a = try render(story.shot), b = try render(alone)
    let changed = zip(a, b).filter { abs(Int($0) - Int($1)) > 12 }.count
    #expect(changed > 1500, "\(stretch) \(changed)")
  }
}
