import Foundation
import simd

/// Chapter Two, scene 2: round the other side. Tools/Boathouses/README.md is the shooting script, and the
/// places, acts, lines and times here follow it.
enum BoathouseStretch: String, Codable, CaseIterable, Sendable {
  case arrive, shore, gap, doors, free, inside, haul, verge, paper, again, end
}

/// How far the player has come.
struct BoathouseProgress: Codable, Equatable {
  static let key = "still-water-boathouses-1"
  var stretch: BoathouseStretch
  /// Somebody has called over the water.
  var called = false
  static func load(from store: UserDefaults) -> Self? {
    store.data(forKey: key).flatMap { try? JSONDecoder().decode(Self.self, from: $0) }
  }
  func save(to store: UserDefaults) { store.set(try? JSONEncoder().encode(self), forKey: Self.key) }
}

enum BoathouseChoice {
  case look(SIMD2<Float>)
  /// A touch on the picture: the middle is 0, the right and upper edges are 1.
  case touch(SIMD2<Float>, aspect: Float)
  case target(BoathouseSequence.Mark)
  case answer(BoathouseSequence.Answer)
  /// A finger draws at the handle of the door: this far since it came down, in heights of the picture, y down.
  case pull(SIMD2<Float>)
  /// The finger lets go of it.
  case release
  /// The trailer's handle to one side, in heights of the picture. Right is positive.
  case steer(Float)
  /// Opens the item in the paper, or puts the phone away.
  case read, close
}

struct BoathouseSequence: Drama {
  /// Where the player stands.
  enum Place: Sendable {
    case arrive, shore, gap, doors, open, handle, oar, verge, roadside
    var eye: SIMD3<Float> {
      switch self {
      case .arrive: Boathouse.eye(-10.80, -15.20)
      case .shore: Boathouse.eye(-8.60, -1.30)
      case .gap: Boathouse.eye(2.15, -0.45)
      case .doors: Boathouse.eye(5.35, -9.35)
      case .open: Boathouse.eye(4.75, 2.75)
      case .handle: BoathouseSequence.behind(Haul())
      case .oar: Boathouse.eye(7.25, -8.95)
      case .verge: Boathouse.eye(6.00, -15.70)
      case .roadside: Boathouse.eye(-6.80, -17.20)
      }
    }
    /// What they look at when they get there.
    var aim: SIMD3<Float> {
      switch self {
      case .arrive: .init(-4.5, -6.5, 1.3)
      case .shore: .init(-2.0, 40, 1.2)
      case .gap: .init(3.15, -2.9, 0.6)
      case .doors: .init(6.15, -7.6, 1.6)
      case .open: .init(3.0, 20, 1.2)
      case .handle: .init(6.55, -3.2, 1.6)
      case .oar: .init(7.45, -7.40, 1.5)
      case .verge: .init(7.0, -14.3, 2.1)
      case .roadside: .init(1.0, -8.0, 1.9)
      }
    }
  }
  /// Something in the picture that can be touched.
  enum Mark: Sendable { case water, elin, gravel, round, handle, blue, lake, stood, trailer, oar, shed }
  enum Answer: Sendable, CaseIterable { case callBack, callElin, happened }
  struct Target: Equatable {
    let mark: Mark
    let place: SIMD3<Float>
    let title: String
  }
  private struct Cut: Equatable {
    let to: BoathouseStretch
    let since, lasts: Double
  }
  /// The gaze is drawn somewhere by itself.
  private struct Glance: Equatable {
    let turn: SIMD2<Float>
    let since, lasts: Double
    func turned(_ now: Double) -> SIMD2<Float> { turn * PierCue.ease(0, 1, (now - since) / lasts) }
  }
  /// Nine steps in a row, on what lies under the feet.
  private struct Tread: Equatable {
    let sound: String
    let nine: Int
  }

  /// The one who goes backwards with the trailer.
  private static func behind(_ haul: Haul) -> SIMD3<Float> {
    let at = haul.handle + haul.ahead * 0.45
    return Boathouse.eye(at.x, at.y)
  }
  /// Where Elin's head is while she walks along the doors, second by second in `elin.round`.
  private static let round: [SIMD3<Float>] = [
    .init(-9.17, -13.60, 2.16), .init(-8.91, -13.32, 2.16), .init(-7.85, -12.29, 2.14), .init(-6.71, -11.34, 2.09),
    .init(-5.45, -10.56, 2.01), .init(-4.03, -10.08, 2.00), .init(-2.54, -9.91, 2.03), .init(-1.09, -9.95, 2.04),
    .init(0.36, -10.10, 2.02), .init(1.81, -10.30, 2.02), .init(3.28, -10.40, 2.05), .init(4.75, -10.26, 2.06),
    .init(6.07, -9.66, 2.01), .init(6.50, -8.28, 1.90), .init(6.40, -7.97, 1.92), .init(6.48, -7.98, 1.94),
  ]
  private var walker: SIMD3<Float> {
    guard does("elin", "elin.round") else { return Self.round.last! }
    let t = min(14.99, max(0, since("elin"))), k = Int(t)
    return simd_mix(Self.round[k], Self.round[k + 1], .init(repeating: Float(t - Double(k)))) - .init(0, 0, 0.35)
  }

  /// The ways between two places, round the sheds and their corners.
  private static func way(from a: Place, to b: Place) -> [SIMD3<Float>] {
    func by(_ points: (Float, Float)...) -> [SIMD3<Float>] { points.map { Boathouse.eye($0.0, $0.1) } }
    return switch (a, b) {
    case (.arrive, .shore): by((-10.1, -12.0), (-9.8, -6.5))
    case (.arrive, .doors): by((-6.4, -11.9), (0.8, -11.5))
    case (.shore, .gap): by((-6.6, -0.75), (-4.4, -0.42), (-1.2, -0.70))
    case (.shore, .doors): by((-6.6, -0.75), (-4.4, -0.45), (-2.9, -0.95), (-2.5, -3.2), (-2.5, -9.0), (2.5, -10.0))
    case (.gap, .doors): by((-0.6, -0.80), (-2.3, -1.2), (-2.5, -3.6), (-2.5, -9.0), (2.5, -10.0))
    case (.doors, .open): by((5.15, -7.5), (4.90, -3.0), (4.85, 1.2))
    case (.open, .handle): by((4.85, 1.2), (4.90, -3.0), (5.30, -6.6), (6.3, -7.5))
    case (.doors, .handle): by((6.2, -8.3))
    case (.roadside, .doors): by((-1.5, -14.2), (3.2, -11.6))
    default: []
    }
  }

  static let loops: Set<String> = ["Tarn", "Boat", "Haul"]
  static let sounds = [
    "Tarn", "Boat", "Needles", "Shingle", "Planks", "Knock", "Catch", "Drag", "Free", "Haul", "Bump", "Stow", "Buzz",
  ]
  /// How far the two leaves are open, thirty times a second, from where Elin sets her foot against hers.
  private static let leaves: (east: [Float], west: [Float]) = {
    struct Doors: Decodable { let east, west: [Float] }
    guard let file = try? Data(contentsOf: Resources.url("Boathouses/Doors.json")),
      let doors = try? JSONDecoder().decode(Doors.self, from: file), !doors.east.isEmpty, !doors.west.isEmpty
    else { return ([], []) }
    return (doors.east, doors.west)
  }()
  private static func leaf(_ rows: [Float], at time: Double, from start: Float) -> Float {
    guard !rows.isEmpty else {
      return start + (Boathouse.wide - start) * PierCue.ease(1.2, 3.2, time)
    }
    let x = min(Double(rows.count - 1), max(0, time * 30)), i = min(rows.count - 1, Int(x))
    let next = rows[min(rows.count - 1, i + 1)]
    return max(start, (rows[i] + (next - rows[i]) * Float(x - Double(i))) * .pi / 180)
  }

  private(set) var stretch: BoathouseStretch = .arrive
  private(set) var now = 0.0
  var mark: Double {
    Double((BoathouseStretch.allCases.firstIndex(of: stretch) ?? 0) * 100) + min(99, elapsed)
  }
  private var began = 0.0
  /// When the player last did something.
  private var active = 0.0
  private(set) var place: Place
  private var walk: Stroll?
  /// What begins when the walk is over.
  private var goal: BoathouseStretch?
  /// Yaw and pitch.
  private var angle: SIMD2<Float> { didSet { angle.y = min(0.60, max(-0.95, angle.y)) } }
  private var glance: Glance?
  private var tread: Tread?
  private var company = Company()
  private(set) var track: Soundtrack
  private var cut: Cut?
  /// The stretch opened out of black.
  private var opened = false
  /// The voice has been heard.
  private(set) var called = false
  private(set) var door = DoorPull()
  /// When the door last met the gravel under the player's hand, and when both came free.
  private var strained: Double?
  private var freed: Double?
  private(set) var haul = Haul()
  /// Walking backwards with it, since when.
  private var hauling: Double?
  /// When a wheel met its post, and when the player had the oar out.
  private var knocked: Double?
  private var shifted: Double?
  /// Nils has said what he knows, or Elin has sent it.
  private(set) var told = false
  private(set) var reading = false
  private var opening: Double?

  static func == (a: Self, b: Self) -> Bool {
    a.now == b.now && a.stretch == b.stretch && a.angle == b.angle && a.track == b.track && a.cut == b.cut
      && a.company == b.company && a.place == b.place && a.door == b.door && a.haul == b.haul && a.reading == b.reading
  }

  init(script: [String: Line], from progress: BoathouseProgress = .init(stretch: .arrive)) {
    track = Soundtrack(script: script, loops: Self.loops)
    // Whoever left while the doors swung open, or halfway through them, begins that again.
    let start: BoathouseStretch = progress.stretch == .free ? .doors : progress.stretch == .paper ? .verge : progress.stretch
    let place: Place =
      switch start {
      case .arrive: .arrive
      case .shore: .shore
      case .gap: .gap
      case .doors, .free, .inside: .doors
      case .haul: .handle
      case .verge, .paper: .verge
      case .again, .end: .roadside
      }
    self.place = place
    // The doors are open by then, and there is more to see behind them.
    angle = Gaze.from(place.eye, at: start == .inside ? .init(6.3, -3.0, 1.55) : place.aim)
    called = progress.called
    let order = BoathouseStretch.allCases
    let passed = { (s: BoathouseStretch) in order.firstIndex(of: start)! > order.firstIndex(of: s)! }
    if passed(.doors) {
      freed = -60
      door = DoorPull()
    }
    if passed(.haul) { haul = .there }
    cast(start)
    enter(start, cut: true)
  }
  var progress: BoathouseProgress { .init(stretch: stretch, called: called) }

  /// Who does what when the scene begins at a stretch.
  private mutating func cast(_ start: BoathouseStretch) {
    let acts: (elin: String, nils: String) =
      switch start {
      case .arrive: ("elin.look", "nils.push")
      case .shore, .gap, .doors, .free: ("elin.try", "nils.push")
      case .inside: ("elin.aside", "nils.wait")
      case .haul: ("elin.guide", "nils.hold")
      case .verge, .paper: ("elin.phone", "nils.tell")
      case .again, .end: ("elin.far", "nils.far")
      }
    company.assign("elin", acts.elin, at: 0, cut: true)
    company.assign("nils", acts.nils, at: 0, cut: true)
  }

  var elapsed: Double { now - began }
  var talking: Bool { track.talking }
  var walking: Bool { walk != nil }
  var finished: Bool { stretch == .end }
  var voices: [Voice] { track.voices }
  /// 1 is a black picture.
  var veil: Double {
    if stretch == .end { return 1 }
    // On the way back to the others the picture stays until the last steps.
    let leaving = cut.map { cut in
      let from = cut.to == .end ? cut.lasts - 1.5 : 0
      return Double(PierCue.ease(from, from + (cut.to == .end ? 1.3 : 0.9), now - cut.since))
    } ?? 0
    return max(leaving, opened ? 1 - Double(PierCue.ease(0.15, stretch == .arrive ? 2.2 : 1.6, elapsed)) : 0)
  }
  /// How far the phone has been raised.
  var page: Double {
    guard let opening else { return 0 }
    let raised = Double(PierCue.ease(0, 0.45, now - opening))
    return reading ? raised : 0
  }

  // MARK: What the player sees

  var view: PierView {
    if place == .handle, walk == nil {
      var eye = Self.behind(haul)
      eye = Stroll.steps(eye, Double(haul.rolled / Haul.pace) * 0.62, haul.speed / Haul.pace, facing: angle.x)
      return .init(eye: eye, yaw: angle.x, pitch: angle.y)
    }
    if let walk { return .init(eye: walk.eye(now, facing: angle.x), yaw: angle.x, pitch: angle.y) }
    // Nobody stands quite still.
    let sway = SIMD3<Float>(Float(sin(now * 0.71)) * 0.006, 0, Float(sin(now * 1.13)) * 0.004)
    return .init(eye: place.eye + sway, yaw: angle.x, pitch: angle.y)
  }
  static let clothes: Set<String> = ["mondayhood", "jeans", "trainers"]
  static let hidden: Set<String> = ["goggles", "lens", "top", "shorts"]
  private var people: [Person] {
    guard stretch != .end else { return [] }
    return company.roles.keys.sorted().compactMap { id in
      // Nobody can see him through a shut door.
      if id == "nils", freed == nil, door.turned < 0.01 { return nil }
      var acts = company.acts(id, at: now)
      for i in acts.indices where ["nils.haul", "nils.hold"].contains(acts[i].act) {
        acts[i].frame = haul.place
        if acts[i].act == "nils.haul" { acts[i].time = Double(haul.rolled / Haul.pace) }
      }
      var person = Person(id: id, acts: acts, mouth: track.mouth(id) * 0.62, lips: track.lips(id))
      if id == "elin" {
        person.wears = Self.clothes
        // It comes out of her pocket when she has reached the two of them.
        // Then it goes back there.
        if does(id, "elin.phone") || does(id, "elin.join") && since(id) > 4.4 || does(id, "elin.leave") && since(id) < 1 {
          person.wears.insert("phone")
        }
        person.sheds = Self.hidden
      }
      return person
    }
  }
  /// How the leaves stand, the west one and the east one.
  private var leaves: (west: Float, east: Float) {
    guard let freed else { return (door.turned, 0) }
    let time = now - freed
    if time > 4 { return (Boathouse.wide, Boathouse.wide) }
    return (max(door.turned, Self.leaf(Self.leaves.west, at: time, from: door.turned)), Self.leaf(Self.leaves.east, at: time, from: 0))
  }
  /// The boat rocks once when the doors go, and lies still again.
  private var rocking: Float {
    guard let freed, now > freed + 1.5 else { return 0 }
    let t = Float(now - freed - 1.5)
    return exp(-t * 0.42) * sin(t * 2.6) * min(1, t * 2)
  }
  /// The oar stands in its corner, is knocked against the trailer, and goes along on it.
  private var oar: simd_float4x4 {
    let stands: Float = 5 * .pi / 180
    guard let knocked else { return Boathouse.oar(leaning: stands) }
    // It falls until the trailer's side stops it.
    let t = Float(max(0, now - knocked - 0.12))
    let falls = min(1, t * t / 0.36), leaning = stands - (stands + 31 * .pi / 180) * falls
    let wedged = Boathouse.oar(leaning: leaning)
    guard let shifted else { return wedged }
    // Lifted out over the side and laid down on the bed.
    let on = haul.place * Boathouse.place(.init(-0.36, -1.22, 0.63), pitch: 0.03)
    let k = PierCue.ease(0, 1.5, now - shifted)
    let q = simd_slerp(simd_quatf(wedged), simd_quatf(on), k)
    var at = simd_mix(wedged.columns.3, on.columns.3, .init(repeating: k))
    at.z += 0.45 * sin(k * .pi)
    var m = simd_float4x4(q)
    m.columns.3 = at
    return m
  }
  private var moves: [String: simd_float4x4] {
    var all = haul.moves
    let (west, east) = leaves
    all["doorwest"] = Boathouse.door(Boathouse.west, turned: -west, lifted: 0.02 * door.raised)
    all["dooreast"] = Boathouse.door(Boathouse.east, turned: east)
    all["boat"] = Boathouse.place(Boathouse.boat + .init(0, 0, 0.012 * rocking), turn: .pi, roll: 0.035 * rocking)
    all["oar"] = oar
    return all
  }
  var shot: PierShot {
    var shot = PierShot(clock: now)
    shot.view = view
    shot.people = people
    shot.hour = .still
    shot.stir.bare = true
    shot.moves = moves
    if let freed, now > freed + 1.6, now < freed + 14 {
      shot.stir.ring = .init(Boathouse.boat.x, Boathouse.boat.y, Float(now - freed - 1.6), 0.05)
    }
    return shot
  }
  /// The picture in the paper: the same three sheds from the road, on the evening before.
  static var photograph: PierShot {
    var shot = PierShot(clock: 3)
    let eye = Place.roadside.eye, gaze = Gaze.from(eye, at: Place.roadside.aim)
    shot.view = PierView(eye: eye, yaw: gaze.x, pitch: gaze.y, reach: 0.30)
    shot.hour = .still
    shot.moves = Boathouse.still
    return shot
  }

  // MARK: What the player hears

  var heard: [Voice] {
    guard stretch != .end else { return track.voices }
    var all = track.voices + [Voice(name: "Tarn", since: 0)]
    if level("Boat") > 0.03 { all.append(Voice(name: "Boat", since: 0)) }
    if let hauling, haul.speed > 0.02, stretch == .haul { all.append(Voice(name: "Haul", since: hauling)) }
    return all
  }
  /// How loud a sound is where the player stands.
  func level(_ name: String) -> Float {
    let eye = view.eye
    switch name {
    case "Boat":
      let d = simd_distance(SIMD2(eye.x, eye.y), .init(6.2, -0.4))
      // Walls stand between, unless the doors are open and the player is before them.
      let free = eye.x > 4 && eye.x < 8.4 && (eye.y > -7.6 || freed != nil)
      return min(1, pow(3 / max(3, d), 1.4)) * (free ? 1 : 0.30)
    case "Haul": return 0.25 + 0.75 * haul.speed / Haul.pace
    case "Knock": return stretch == .doors ? 1 : 0.45
    default: return 1
    }
  }
  func fading(_ name: String) -> Double { name == "Haul" ? 0.12 : name == "Boat" ? 0.8 : 0.45 }
  /// Who speaks, for the caption. Nobody has seen him before the doors are open.
  private func speaker(_ who: String) -> String {
    switch who {
    case "elin": "Elin"
    case "you": "You"
    case "nils": freed == nil ? "Man’s voice" : "Nils"
    default: ""
    }
  }
  var caption: (speaker: String, text: String)? {
    if let line = track.line { return (speaker(line.line.who), line.line.text) }
    if track.sounds("Knock", for: 1.6) { return ("", "[A knock from inside]") }
    if track.sounds("Buzz", for: 1.8) { return ("", "[Your phone buzzes]") }
    // The last words stay a moment longer when nothing else wants their place.
    if hint == nil, let last = track.finished, let line = track.script[last.name],
      now - last.since < 0.5 || (track.next ?? .infinity) - last.since < 0.8
    {
      return (speaker(line.who), line.text)
    }
    return nil
  }

  // MARK: What happens

  private mutating func assign(_ id: String, _ act: String, over blend: Double = 0.5) {
    company.assign(id, act, at: now, over: blend)
  }
  private func since(_ id: String) -> Double { now - (company[id]?.since ?? now) }
  private func does(_ id: String, _ act: String) -> Bool { company[id]?.act == act }

  private mutating func enter(_ next: BoathouseStretch, cut: Bool = false) {
    stretch = next
    began = now
    active = now
    opened = cut
    self.cut = nil
    if cut { track.hush() }
    switch next {
    case .arrive:
      track.say("bluedoors", after: 2.4)
      track.say("allred", after: 1.3)
      track.say("trailer", after: 0.9)
    case .shore: voice(after: 3.6)
    case .gap:
      track.play("Knock", after: 1.6)
      track.say("thisside2", after: 2.9)
      called = true
    case .doors:
      if !called { voice(after: 1.2) } else { track.play("Knock", after: 0.8) }
      track.say("stuck", after: called ? 1.7 : 1.4)
      track.say("other", after: 0.5)
    case .free:
      assign("elin", "elin.heave")
      track.play("Free", after: 0.95)
      track.say("perfectly", after: 4.4)
      track.say("lake", after: 0.45)
      track.say("carries", after: 0.6)
    case .haul where cut: track.say("thatend", after: 1.8)
    case .verge:
      if !cut {
        assign("nils", "nils.rest")
        assign("elin", "elin.join")
        track.say("clear", after: 3.2)
      } else {
        track.say("clear", after: 1.8)
      }
    case .again:
      place = .roadside
      walk = nil
      glance = nil
      angle = Gaze.from(place.eye, at: place.aim)
      company.assign("elin", "elin.far", at: now, cut: true)
      company.assign("nils", "nils.far", at: now, cut: true)
      haul = .there
      reading = false
      track.say("coming", after: 6.5)
    default: break
    }
  }
  /// Somebody calls. It sounds as if it came from the lake.
  private mutating func voice(after pause: Double) {
    track.say("hand", after: pause)
    called = true
  }
  /// Fades to black and goes on from there.
  private mutating func leave(for next: BoathouseStretch, in seconds: Double = 1.2) {
    if cut == nil { cut = Cut(to: next, since: now, lasts: seconds) }
  }
  private mutating func go(to next: Place, then goal: BoathouseStretch? = nil, pace: Double = 1.30) {
    let points = [view.eye] + Self.way(from: place, to: next) + [next == .handle ? Self.behind(haul) : next.eye]
    var stroll = Stroll(points, since: now, lasts: 1)
    let seconds = max(1.4, Double(stroll.length) / pace)
    stroll = Stroll(points, since: now, lasts: seconds)
    walk = stroll
    self.goal = goal
    glance = nil
    place = next
  }
  /// While they walk, the player looks where the way leads, and at the end at what they came for. They can
  /// still look elsewhere, and the picture comes back slowly.
  private mutating func lead(_ stroll: Stroll, _ dt: Double) {
    let part = stroll.progress(now), eye = stroll.place(part)
    let rest = Double(1 - part) * Double(stroll.length)
    var ahead = stroll.place(min(1, part + 1.8 / max(1.8, stroll.length)))
    ahead.z -= 0.22
    let there = place.aim
    let arrives = PierCue.ease(3.2, 0.9, rest)
    var wish = Gaze.from(eye, at: simd_distance(eye, ahead) > 0.3 ? ahead : there)
    wish += Gaze.turn(wish, to: Gaze.from(eye, at: there)) * arrives
    let grip = Float(min(1, dt * (now - active < 1.2 ? 0.4 : 2.6)))
    angle += Gaze.turn(angle, to: wish) * grip * PierCue.ease(0, 0.8, now - stroll.since)
  }
  /// What lies under the feet. The sounds hold nine steps each, all in the same time, so one can take over
  /// from the other in the middle.
  private mutating func tread(_ stroll: Stroll) {
    let time = now - stroll.since, nine = 9 / 1.9
    let feet = stroll.place(stroll.progress(now))
    let inside = feet.x > 4 && feet.x < 8.4 && feet.y > -7.7
    let next = Tread(sound: inside ? "Planks" : feet.y > -2.2 && feet.x < 4 ? "Shingle" : "Needles", nine: Int(time / nine))
    guard next != tread else { return }
    if let tread, tread.sound != next.sound { track.stop(tread.sound) }
    track.play(next.sound, after: Double(next.nine) * nine - time)
    tread = next
  }
  /// The player turns towards something, and can still look elsewhere on the way.
  private mutating func turn(to aim: SIMD3<Float>, in seconds: Double = 1.2) {
    glance = Glance(turn: Gaze.turn(angle, to: Gaze.from(view.eye, at: aim)), since: now, lasts: seconds)
  }
  private static let nils = SIMD3<Float>(5.55, -8.05, 2.16), elin = SIMD3<Float>(7.15, -9.35, 2.05)
  /// Elin with her phone, at the edge of the road.
  private static let phone = SIMD3<Float>(4.45, -14.60, 2.15)

  mutating func advance(by dt: Double) {
    now += dt
    track.advance(to: now)
    if let glance {
      angle += glance.turned(now) - glance.turned(now - dt)
      if now - glance.since >= glance.lasts { self.glance = nil }
    }
    if let current = walk {
      tread(current)
      lead(current, dt)
      if current.over(now) {
        walk = nil
        tread = nil
        active = now
        for steps in ["Needles", "Shingle", "Planks"] { track.stop(steps) }
        if let goal {
          self.goal = nil
          enter(goal)
        }
      }
    }
    play()
    if let cut {
      if now - cut.since >= cut.lasts { enter(cut.to, cut: true) }
      return
    }
    guard walk == nil else { return }
    switch stretch {
    case .shore where idle > 30 && !talking: act(.target(.gravel))
    case .gap where idle > 22 && !talking: act(track.knows("callelin") ? .target(.round) : .answer(.callElin))
    case .doors: pull(dt)
    case .free: released()
    case .inside where idle > 40 && !talking: act(.target(.trailer))
    case .haul: roll(dt)
    case .verge: talk()
    case .again: look()
    case .arrive where idle > 25 && track.heard("trailer") && !talking: act(.target(.water))
    default: break
    }
  }
  /// How long the scene has waited for the player. Whoever still looks around is not hurried.
  private var idle: Double { now - max(began, active) }

  /// The two others go on with what they do, wherever the player is.
  private mutating func play() {
    if stretch == .arrive, does("elin", "elin.look"), track.heard("trailer") { assign("elin", "elin.round", over: 0.8) }
    if does("elin", "elin.round"), since("elin") > 15 { assign("elin", "elin.try") }
    if does("elin", "elin.heave"), since("elin") > 4 { assign("elin", "elin.aside", over: 0.8) }
    if does("elin", "elin.clear"), since("elin") > 5 { assign("elin", "elin.guide", over: 0.8) }
    if does("elin", "elin.join"), since("elin") > 5 { assign("elin", "elin.phone", over: 0.8) }
    if let freed, now > freed + 1.2, does("nils", "nils.push") { assign("nils", "nils.out", over: 0.25) }
    if does("nils", "nils.out"), since("nils") > 4 { assign("nils", "nils.talk", over: 0.8) }
    if does("nils", "nils.in"), since("nils") > 5 { assign("nils", "nils.wait", over: 0.8) }
    if does("nils", "nils.round"), since("nils") > 4 { assign("nils", "nils.hold", over: 0.5) }
    if does("nils", "nils.rest"), since("nils") > 6 { assign("nils", "nils.tell", over: 0.8) }
    // They go to shut the shed when they have said so.
    if track.heard("giveahand"), does("nils", "nils.tell") { assign("nils", "nils.leave", over: 0.8) }
    if told, does("elin", "elin.phone") { assign("elin", "elin.leave", over: 0.8) }
    for id in ["nils", "elin"] where does(id, id + ".leave") && since(id) > 10.4 { assign(id, id + ".far", over: 0.8) }
  }

  private mutating func pull(_ dt: Double) {
    if does("elin", "elin.try"), track.heard("stuck") { assign("elin", "elin.turn", over: 0.8) }
    let met = door.met, lifted = door.lifted
    door.advance(by: Float(dt))
    strain(from: met, lifted)
    guard !door.open else { return free() }
    guard track.heard("other"), !talking else { return }
    // Elin says how, once it has caught for a while. Later the two of them do it without the player.
    if door.met, !door.lifted, let strained, now - strained > 4 { track.say("lift", after: 0.2) }
    if idle > (door.met ? 12 : 22) {
      door.step()
      active = now - (door.met ? 10 : 18)
    }
  }
  /// The sounds of the door, for whatever has moved it.
  private mutating func strain(from met: Bool, _ lifted: Bool) {
    if door.met, !met {
      strained = now
      track.play("Catch")
      if !talking { track.play("Knock", after: 0.7) }
    }
    if door.lifted, !lifted { track.play("Drag") }
  }
  private mutating func free() {
    guard freed == nil else { return }
    freed = now
    door.release()
    enter(.free)
    turn(to: .init(6.15, -7.9, 1.9), in: 1.0)
  }
  private mutating func released() {
    if elapsed > 3.4, does("nils", "nils.out"), glance == nil, elapsed < 3.6 { turn(to: Self.nils, in: 0.9) }
    if track.heard("lake"), track.sounds("lake", for: 0.1), glance == nil { turn(to: Self.elin, in: 0.8) }
    if track.heard("carries"), track.sounds("carries", for: 0.1), glance == nil { turn(to: Self.nils, in: 0.8) }
    guard track.heard("carries"), !talking else { return }
    assign("nils", "nils.in", over: 0.8)
    enter(.inside)
  }

  private mutating func roll(_ dt: Double) {
    // He has gone round to the back while the player went to the front.
    if place == .oar {
      if shifted == nil, now > active + 0.25 {
        shifted = now
        track.play("Stow", after: 0.15)
      }
      if let shifted, now > shifted + 1.6 { go(to: .handle) }
      return
    }
    guard let since = hauling else {
      if does("nils", "nils.hold"), track.heard("thatend"), !talking { hauling = now }
      return
    }
    if shifted != nil, haul.stuck {
      haul.ease()
      track.say("thatsit", after: 1.0)
      hauling = now
      return
    }
    if haul.stuck {
      if track.heard("oar"), !talking, idle > 12 { act(.target(.oar)) }
      return
    }
    // A moment to take hold.
    guard now > since + 0.7 else { return }
    assign("nils", "nils.haul", over: 0.6)
    if does("elin", "elin.aside") { assign("elin", "elin.clear", over: 0.8) }
    // For the player, who goes backwards, the east post lies to the right.
    if haul.threat, haul.axle.y < -5.0, !talking { track.say("left", after: 0) }
    haul.advance(by: Float(dt))
    // The eyes stay on the trailer and on the man behind it.
    let wish = Gaze.from(view.eye, at: .init(haul.axle.x - haul.ahead.x * 1.2, haul.axle.y - haul.ahead.y * 1.2, Boathouse.ground(haul.axle.x, haul.axle.y) + 1.05))
    angle += Gaze.turn(angle, to: wish) * Float(min(1, dt * 2.2))
    if haul.stuck {
      knocked = now
      active = now
      track.play("Bump")
      assign("nils", "nils.hold", over: 0.4)
      track.say("oar", after: 1.5)
    }
    if haul.done {
      hauling = nil
      enter(.verge)
      go(to: .verge)
    }
  }
  private mutating func talk() {
    if track.heard("sent"), !talking {
      track.say("lakeend", after: 0.8)
      track.say("giveahand", after: 0.4)
      if track.heard("giveahand"), !talking, !told {
        told = true
        track.play("Buzz", after: 0.3)
        active = now
      }
    }
    if track.sounds("sent", for: 0.1), glance == nil { turn(to: Self.phone, in: 0.9) }
    if told, idle > 9 { act(.read) }
    if !told, !talking, track.heard("clear"), !track.knows("sent"), idle > 16 { act(.answer(.happened)) }
  }
  private mutating func look() {
    if track.heard("coming"), !talking, idle > 20 { act(.target(.shed)) }
  }

  // MARK: What the player can do

  /// What can be touched now.
  var targets: [Target] {
    guard walk == nil, cut == nil, !talking, veil < 0.6 else { return [] }
    switch stretch {
    case .arrive where track.heard("trailer"):
      return [
        Target(mark: .water, place: .init(-9.4, -0.6, 0.9), title: "Down to the water"),
        Target(mark: .elin, place: walker, title: "Elin"),
      ]
    case .shore where track.heard("hand"):
      return [
        Target(mark: .gravel, place: .init(2.2, -0.5, 0.9), title: "Along the gravel"),
        Target(mark: .round, place: .init(-2.5, -5.0, 1.4), title: "Behind the sheds"),
      ]
    case .gap where track.heard("thisside2"):
      return [Target(mark: .round, place: .init(-2.4, -2.4, 1.3), title: "Round the other side")]
    case .doors where track.heard("other") && !door.open:
      return [Target(mark: .handle, place: grip, title: "The door handle")]
    case .inside where glance == nil:
      var all = [Target(mark: .trailer, place: .init(6.80, -5.35, 1.15), title: "The trailer")]
      if place == .doors {
        all.append(Target(mark: .lake, place: .init(4.9, 1.6, 1.5), title: "The open end"))
        if !track.knows("outsides") { all.append(Target(mark: .blue, place: .init(4.46, -8.45, 1.75), title: "The inside of the door")) }
      } else if !track.knows("rightthere") {
        all.append(Target(mark: .stood, place: .init(2.5, -0.35, 0.5), title: "The end of the gravel"))
      }
      return all
    case .haul where haul.stuck && track.heard("oar") && shifted == nil:
      return [Target(mark: .oar, place: .init(7.45, -7.40, 1.45), title: "The oar")]
    case .verge where track.heard("clear") && !track.knows("sent"):
      return [Target(mark: .elin, place: .init(4.45, -14.60, 2.15), title: "Elin")]
    case .again where track.heard("coming"):
      return [
        Target(mark: .shed, place: .init(6.2, -7.8, 1.9), title: "The open doors"),
        Target(mark: .water, place: .init(-9.6, -1.5, 1.0), title: "Down to the water"),
      ]
    default: return []
    }
  }
  /// The handle of the west leaf, where it is now.
  private var grip: SIMD3<Float> {
    let at = Boathouse.door(Boathouse.west, turned: -leaves.west, lifted: 0.02 * door.raised) * SIMD4(Boathouse.grip, 1)
    return SIMD3(at.x, at.y, at.z)
  }
  /// What the player can say.
  var options: [(answer: Answer, title: String)] {
    guard cut == nil, walk == nil, !talking else { return [] }
    switch stretch {
    case .shore where track.heard("hand") && !track.knows("where"): return [(.callBack, "Where are you?")]
    case .gap where track.heard("thisside2") && !track.knows("callelin"): return [(.callElin, "Call Elin")]
    case .verge where track.heard("clear") && !track.knows("what") && !track.knows("sent"): return [(.happened, "What happened?")]
    default: return []
    }
  }
  /// The door is in the player's hand.
  var canPull: Bool { stretch == .doors && walk == nil && track.heard("other") && !door.open }
  /// The trailer's handle is.
  var canSteer: Bool { stretch == .haul && place == .handle && walk == nil && hauling != nil && !haul.stuck && !haul.eased }
  var canRead: Bool { stretch == .verge && told && !reading && cut == nil }
  /// What to do, in a few words.
  var hint: String? {
    guard cut == nil, walk == nil, !talking else { return nil }
    switch stretch {
    case .arrive where track.heard("trailer"): return "Look for the shed, or go with Elin."
    case .shore where track.heard("hand") && idle > 8: return "Somebody wants a hand. Find out where he is."
    case .gap where track.knows("callelin"): return "Go round to Elin."
    case .doors where canPull:
      return track.heard("lift") ? "Draw the handle down, lift it a little, then draw again." : "Draw the handle towards you."
    case .haul where haul.stuck && track.heard("oar") && shifted == nil: return "Move the oar."
    case .haul where canSteer && haul.axle.y > -6.6: return "Drag left or right to steer."
    case .again where track.heard("coming"): return nil
    default: return nil
    }
  }

  mutating func act(_ choice: BoathouseChoice) {
    guard cut == nil, stretch != .end else { return }
    switch choice {
    case .look(let delta):
      active = now
      if canSteer { return haul.steer(-delta.x * 1.5) }
      guard hauling == nil || haul.stuck || place == .oar else { return }
      glance = nil
      angle += delta
    case .steer(let by) where canSteer:
      active = now
      haul.steer(by)
    case .touch(let point, let aspect):
      active = now
      var shot = PierShot()
      shot.view = view
      let sight = shot.sight(aspect: aspect)
      let near = targets.compactMap { target in
        sight.point(target.place).map { (target.mark, simd_length(($0 - point) * SIMD2(aspect, 1))) }
      }.min { $0.1 < $1.1 }
      if let near, near.1 < 0.30 { act(.target(near.0)) }
    case .target(let mark) where targets.contains { $0.mark == mark }:
      active = now
      touch(mark)
    case .answer(let answer) where options.contains { $0.answer == answer }:
      active = now
      say(answer)
    case .pull(let drag) where canPull:
      active = now
      let (met, lifted) = (door.met, door.lifted)
      door.draw(drag.y)
      strain(from: met, lifted)
      if door.open { free() }
    case .release:
      active = now
      door.release()
    case .read where canRead:
      reading = true
      opening = now
      stretch = .paper
      began = now
    case .close where reading:
      leave(for: .again, in: 1.8)
      track.play("Needles", after: 0.5)
    default: break
    }
  }
  private mutating func touch(_ mark: Mark) {
    track.forget()
    switch mark {
    case .water:
      if stretch == .again {
        turn(to: .init(-9.6, -1.5, 1.0), in: 0.9)
        track.say("otherway", after: 0.5)
      } else {
        go(to: .shore, then: .shore)
      }
    case .elin:
      if stretch == .verge {
        turn(to: Self.phone, in: 0.9)
        sent()
      } else {
        // Behind her, at her own pace.
        go(to: .doors, then: .doors, pace: 1.12)
      }
    case .gravel: go(to: .gap, then: .gap)
    case .round: go(to: .doors, then: .doors)
    case .handle: door.step()
    case .blue:
      turn(to: .init(4.46, -8.45, 1.85), in: 0.9)
      track.say("outsides", after: 0.7)
    case .lake: go(to: .open)
    case .stood:
      turn(to: .init(2.3, -0.4, 0.4), in: 1.0)
      track.say("rightthere", after: 1.0)
    case .trailer:
      track.say("thatend", after: 0.1)
      assign("nils", "nils.round", over: 0.8)
      go(to: .handle, then: .haul)
    case .oar: go(to: .oar, pace: 0.9)
    case .shed:
      go(to: .doors)
      leave(for: .end, in: 5.5)
    }
  }
  private mutating func say(_ answer: Answer) {
    track.forget()
    switch answer {
    case .callBack:
      track.say("where", after: 0.1)
      track.say("thisside", after: 0.9)
    case .callElin:
      track.say("callelin", after: 0.1)
      track.say("bythedoors", after: 0.7)
    case .happened:
      track.say("what", after: 0.1)
      track.say("wasnt", after: 0.6)
      sent(after: 0.9)
    }
  }
  private mutating func sent(after pause: Double = 1.2) { track.say("sent", after: pause) }
}

extension BoathouseSequence {
  /// What somebody who knows the scene would do now. The desktop tour, the measurement on the phone and the
  /// tests all find their way with it.
  var suggestion: BoathouseChoice? {
    if reading { return elapsed > 6 ? .close : nil }
    if canRead { return .read }
    guard !talking, glance == nil, walk == nil else { return nil }
    if let first = options.first { return idle > 1.4 ? .answer(first.answer) : nil }
    guard idle > 1.6 else { return nil }
    let marks = targets.map(\.mark)
    if stretch == .inside {
      for mark in [Mark.blue, .lake, .stood] where marks.contains(mark) { return .target(mark) }
    }
    return marks.first.map { .target($0) }
  }
  /// The other way through: with Elin at once, both hands on the trailer, and no questions.
  var shortcut: BoathouseChoice? {
    if canSteer, haul.wish > 6.3 { return .steer(-0.02) }
    guard !talking, glance == nil, walk == nil, idle > 1.6 else { return nil }
    switch stretch {
    case .arrive, .verge: return targets.contains { $0.mark == .elin } ? .target(.elin) : nil
    case .inside: return .target(.trailer)
    case .again: return track.knows("otherway") || !track.heard("coming") ? nil : .target(.water)
    default: return nil
    }
  }
}
