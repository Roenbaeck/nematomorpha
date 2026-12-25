import Foundation
import simd

/// Chapter One, scene 2: the man in the shirt. Tools/Shallows/README.md is the shooting script,
/// and the places, acts, lines and times here follow it.
enum Stretch: String, Codable, CaseIterable, Sendable {
  case wade, listen, under, wait, alarm, point, cross, search, found, sand, crews, end
}

/// How far the player has come. The call and the rescue never have to be gone through twice.
struct ShallowsProgress: Codable, Equatable {
  static let key = "talluddsbadet-shallows-1"
  var stretch: Stretch
  static func load(from store: UserDefaults) -> Self? {
    store.data(forKey: key).flatMap { try? JSONDecoder().decode(Self.self, from: $0) }
  }
  func save(to store: UserDefaults) {
    store.set(try? JSONEncoder().encode(self), forKey: Self.key)
  }
}

enum ShallowsChoice {
  case look(SIMD2<Float>)
  /// A touch on the picture: the middle is 0, the right and upper edges are 1.
  case touch(SIMD2<Float>, aspect: Float)
  case target(ShallowsSequence.Mark)
  case walk, photo, check, run, onward
}

struct ShallowsSequence: Drama {
  /// Where the player stands.
  enum Place: Sendable {
    case tip, near, edge, east, foot, side, sand, last
    var eye: SIMD3<Float> {
      switch self {
      case .tip: .init(5.00, 11.67, 1.966)
      case .near: .init(-0.45, 10.90, 1.966)
      case .edge: .init(0.42, 8.70, 1.966)
      case .east: .init(0.58, 6.62, 1.966)
      case .foot: .init(-0.30, 0.70, 1.966)
      case .side, .sand: .init(0.55, 2.40, 1.966)
      case .last: .init(-0.60, 2.20, 1.966)
      }
    }
    /// What they look at when they get there.
    var aim: SIMD3<Float> {
      switch self {
      case .tip: .init(-1.30, 6.40, 0.70)
      case .near: .init(-0.70, 6.00, 0.45)
      case .edge: .init(-0.45, 5.70, 0.80)
      case .east: .init(1.45, 4.95, 0.10)
      case .foot: .init(-1.00, -2.30, 1.75)
      case .side: .init(-2.70, 2.75, 0.35)
      case .sand: .init(-3.16, 0.92, 0.55)
      case .last: .init(-2.95, -1.04, 0.62)
      }
    }
    /// Pier corners are walked round, not across.
    func bend(to other: Place) -> SIMD3<Float> {
      self == .tip ? .init(0.05, 11.80, 1.966) : (eye + other.eye) / 2
    }
  }
  /// Something in the picture that can be touched.
  enum Mark: Sendable { case board, sign, cyclist, elin }
  struct Target: Equatable {
    let mark: Mark
    let place: SIMD3<Float>
    let title: String
  }
  private struct Walk: Equatable {
    let from: SIMD3<Float>, look: SIMD2<Float>
    let to: Place, bend: SIMD3<Float>
    let since, lasts: Double
    var hurried: Bool { simd_distance(from, to.eye) / Float(lasts) > 1.6 }
  }
  private struct Role: Equatable {
    var act: String
    var since: Double
    /// The pose it took over from.
    var before: ActCue?
  }
  private struct Cut: Equatable { let to: Stretch, since: Double }

  /// The call when they find him, in seconds.
  private static let minutes = 289.0
  static let spot = SIMD3<Float>(-1.62, 5.83, 0)
  static let board: Float = 5.83
  /// Elin's face, where she stands by herself at the end.
  private static let shore = SIMD3<Float>(-2.45, 1.72, 1.42)
  private static let standing = [
    "sara": "sara.stand", "johan": "johan.stand", "anders": "anders.sit", "nour": "nour.bikes",
    "vera": "vera.watch",
  ]
  /// Who does what from the start of each stretch. Those who are not named go on as before.
  private static let casting: [Stretch: [String: String]] = [
    .wade: standing.merging(["tomas": "tomas.wade", "elin": "elin.climb"]) { $1 },
    .listen: ["tomas": "tomas.listen", "elin": "elin.watch"],
    .under: ["tomas": "tomas.under", "elin": "elin.edge"],
    .wait: ["elin": "elin.peer", "sara": "sara.turn"],
    .alarm: ["sara": "sara.alarm", "anders": "anders.rise"],
    .point: ["sara": "sara.search", "anders": "anders.call"],
    .cross: ["sara": "sara.cross", "elin": "elin.enter", "johan": "johan.run"],
    .search: ["sara": "sara.reach", "elin": "elin.search", "johan": "johan.reach"],
    .found: [
      "tomas": "tomas.carried", "elin": "elin.fallback", "sara": "sara.bring",
      "johan": "johan.bring", "anders": "anders.stand", "vera": "vera.watch",
    ],
    .sand: [
      "tomas": "tomas.lying", "elin": "elin.hand", "sara": "sara.kneel", "johan": "johan.press",
      "anders": "anders.stand", "vera": "vera.watch",
    ],
    .crews: [
      "tomas": "tomas.lying", "medic": "medic.near", "medic2": "medic.far",
      "elin": "elin.shore", "sara": "sara.shiver", "johan": "johan.sit",
      "anders": "anders.stand", "vera": "vera.watch",
    ],
    .end: [:],
  ]
  /// Sounds that begin some seconds into a stretch.
  private static let effects: [Stretch: [(Double, String)]] = [
    .wade: [(0, "Wade"), (0, "Climb")], .under: [(0, "Under")], .wait: [(0, "Wait")],
    .alarm: [(0, "Alarm"), (4.5, "Dial")], .cross: [(0, "Cross")], .search: [(0, "Search")],
    .found: [(0, "Found")], .sand: [(0, "Press"), (7.5, "Siren")], .crews: [(0, "Crew"), (0, "Press")],
  ]
  static let loops: Set<String> = ["Ambience", "Search", "Press", "Crew"]
  static let sounds = [
    "Wade", "Climb", "Under", "Wait", "Alarm", "Dial", "Cross", "Search", "Run", "Found",
    "Press", "Siren", "Crew",
  ]
  private static let lines: [Stretch: [(Double, [String])]] = [
    .wade: [(4.6, ["lost"])], .listen: [(1.6, ["looking"])],
    .under: [(4.4, ["went"]), (8.0, ["okay"])], .wait: [(2.4, ["other"]), (5.2, ["check"])],
    .alarm: [(1.9, ["up"]), (3.2, ["help"])],
    .point: [(0.4, ["what", "gone", "where"])], .search: [(1.2, ["place"])],
    .found: [(0.9, ["got"])],
    .sand: [(1.4, ["keep"]), (6.4, ["count"]), (13.2, ["near"])],
    .crews: [(2.6, ["who", "me", "whereis"])],
  ]

  let script: [String: Line]
  private(set) var stretch: Stretch = .wade
  private(set) var now = 0.0
  /// The stretch in whole hundreds, and the time within it. Tools/Performance/analyze.py reads it.
  var mark: Double { Double((Stretch.allCases.firstIndex(of: stretch) ?? 0) * 100) + now - began }
  /// When this stretch began.
  private var began = 0.0
  private(set) var place: Place
  private var walk: Walk?
  /// Yaw and pitch.
  private var angle: SIMD2<Float>
  private var roles: [String: Role] = [:]
  private(set) var voices: [Voice] = []
  private var coming: [Voice] = []
  private var cut: Cut?
  /// The stretch opened out of black.
  private var opened = false
  /// When the call began, moved back in time when the story skips ahead.
  private var called: Double?
  private(set) var photo: Double?
  /// The emergency services know which way to come, and somebody waits at the gate.
  private(set) var addressed = false
  private(set) var pointed = false
  private var sent: Double?
  private var answered: Double?
  /// When Elin turns round, and where the player looked when they called her.
  private var turned: Double?
  private var glance = SIMD2<Float>.zero
  /// When he went under, and when the player came to the other side of the pier to look for him.
  private var gone: Double?
  private var crossed: Double?
  /// When Elin had asked how long he has been gone.
  private var asked: Double?
  /// How long the player has looked away from the man in the lake.
  private var away = 0.0
  private var said: Set<String> = []

  static func == (a: Self, b: Self) -> Bool {
    a.now == b.now && a.stretch == b.stretch && a.angle == b.angle && a.voices == b.voices
      && a.coming == b.coming && a.photo == b.photo && a.cut == b.cut && a.roles == b.roles
  }

  init(script: [String: Line], from start: Stretch = .wade) {
    self.script = script
    let place: Place =
      switch start {
      case .wade: .tip
      case .listen, .under, .wait: .near
      case .alarm, .point, .cross, .search: .edge
      case .found: .side
      case .sand: .sand
      case .crews, .end: .last
      }
    self.place = place
    angle = Self.look(from: place.eye, at: place.aim)
    if start != .wade { settle(before: start) }
    enter(start, cut: true)
  }
  /// Brings everybody to where they would be if the scene had been played up to here.
  private mutating func settle(before start: Stretch) {
    for stretch in Stretch.allCases.prefix(while: { $0 != start }) {
      for (id, act) in Self.casting[stretch] ?? [:] {
        roles[id] = Role(act: act, since: -20, before: nil)
      }
    }
    switch start {
    case .wait: gone = -5.8
    case .alarm: gone = -32
    case .point: (gone, called) = (-39.5, -3)
    case .cross: (gone, called) = (-53, -17)
    case .search: (gone, called) = (-60, -24)
    default: break
    }
  }

  var elapsed: Double { now - began }
  var talking: Bool { !coming.isEmpty || voices.contains { script[$0.name] != nil } }
  /// How long the lines still last, those about to begin included.
  private var speaking: Double {
    (voices + coming).compactMap { voice in
      script[voice.name].map { voice.since + $0.seconds - now }
    }.max() ?? 0
  }
  /// Seconds on the call to 112.
  var call: Double? {
    guard stretch != .crews, stretch != .end, let called else { return nil }
    guard let cut, cut.to == .found else { return now - called }
    // The minutes race past while the picture is black.
    let k = Double(PierCue.ease(0.7, 2.0, now - cut.since))
    return (now - called) * (1 - k) + Self.minutes * k
  }
  var walking: Bool { walk != nil }
  var finished: Bool { stretch == .end }
  /// 1 is a black picture.
  var veil: Double {
    if stretch == .end { return 1 }
    let leaving = cut.map { Double(PierCue.ease(0, 0.9, now - $0.since)) } ?? 0
    return max(leaving, opened ? 1 - Double(PierCue.ease(0.15, 1.3, elapsed)) : 0)
  }

  // MARK: What the player sees

  private static func look(from eye: SIMD3<Float>, at aim: SIMD3<Float>) -> SIMD2<Float> {
    let d = aim - eye
    return .init(atan2(d.x, d.y), atan2(d.z, simd_length(SIMD2(d.x, d.y))))
  }
  private static func turn(_ a: Float, towards b: Float) -> Float {
    a + remainder(b - a, 2 * .pi)
  }
  var view: PierView {
    guard let walk else {
      // Nobody stands quite still.
      let sway = SIMD3<Float>(Float(sin(now * 0.71)) * 0.006, 0, Float(sin(now * 1.13)) * 0.004)
      // They bring him in from one side of the picture to the other.
      return .init(eye: place.eye + sway, yaw: angle.x, pitch: angle.y, breadth: stretch == .found ? 0.72 : 0)
    }
    let k = PierCue.ease(0, 1, (now - walk.since) / walk.lasts)
    let a = simd_mix(walk.from, walk.bend, .init(repeating: k))
    let b = simd_mix(walk.bend, walk.to.eye, .init(repeating: k))
    var eye = simd_mix(a, b, .init(repeating: k))
    let pace = (now - walk.since) * (walk.hurried ? 2.9 : 1.9)
    let moving = 4 * k * (1 - k)
    eye.z += Float(sin(pace * 2 * .pi)) * (walk.hurried ? 0.036 : 0.022) * moving
    let side = Float(sin(pace * .pi)) * 0.022 * moving
    eye.x += cos(angle.x) * side
    eye.y -= sin(angle.x) * side
    return .init(eye: eye, yaw: angle.x, pitch: angle.y)
  }
  private func mouth(_ id: String) -> Float {
    voices.compactMap { voice in
      script[voice.name].flatMap { $0.who == id ? $0.mouth(at: now - voice.since) : nil }
    }.max() ?? 0
  }
  private var people: [Person] {
    roles.keys.sorted().compactMap { name in
      let role = roles[name]!
      // Out of sight up the road, or not yet brought up from under the pier.
      if role.act == "nour.run", now - role.since > 6 { return nil }
      if role.act == "tomas.under", now - role.since > 9 { return nil }
      let id = name == "medic2" ? "medic" : name
      let share = role.before == nil ? 1 : PierCue.ease(0, 0.5, now - role.since)
      var acts = [ActCue(act: role.act, time: now - role.since, share: share)]
      if let before = role.before, share < 1 { acts.insert(before, at: 0) }
      var person = Person(id: id, acts: acts, mouth: mouth(id) * 0.62)
      switch id {
      case "elin":
        person.soaked = 1
        // The goggles come off between the shore and the arrival of the ambulance.
        if stir.bare { person.sheds = ["goggles", "lens"] }
      case "sara": person.soaked = 2
      case "tomas" where !["tomas.wade", "tomas.listen", "tomas.under"].contains(role.act):
        person.soaked = 2
      case "johan" where !["johan.stand", "johan.run"].contains(role.act): person.soaked = 1.3
      default: break
      }
      if role.act == "sara.shiver" || role.act == "sara.answer" { person.wears = ["blanket"] }
      return person
    }
  }
  /// Seconds since he went under, for as long as they look for him there.
  private var under: Double? {
    guard [.under, .wait, .alarm, .point, .cross, .search].contains(stretch) else { return nil }
    return gone.map { now - $0 }
  }
  private var stir: Stir {
    var stir = Stir()
    if let under {
      func cloud(_ x: Float, _ y: Float, from: Double, reach: Float, density: Float) {
        let t = under - from
        guard t > 0 else { return }
        let grown = Float(1 - exp(-t / 4.2))
        stir.silt.append(.init(x, y, 0.35 + reach * grown, density * PierCue.ease(0, 1.6, t)))
      }
      cloud(-1.45, 5.83, from: -1.1, reach: 1.7, density: 0.97)
      // It comes out from under the boards on the other side as well.
      cloud(-0.30 + 0.5 * PierCue.ease(5, 18, under), 5.70, from: 0.2, reach: 1.9, density: 0.95)
      if stretch == .search || (stretch == .cross && elapsed > 4) {
        stir.silt.append(
          .init(1.5, 5.6, 1.5, 0.75 * PierCue.ease(0, 6, elapsed + (stretch == .search ? 3 : -4))))
      } else if ![.under, .wait].contains(stretch) {
        // The woman wades to the wrong place.
        let k = stretch == .alarm ? PierCue.ease(0.5, 8, elapsed) : 1
        stir.silt.append(.init(-3.3, 4.2, 1.1, 0.45 * k))
      }
      if under > 0, under < 9 {
        stir.ring = .init(-1.38, 5.83, Float(under), 0.34 * (1 - PierCue.ease(6, 9, under)))
      }
    } else if stretch == .found || stretch == .sand {
      // They have trodden up the bottom all the way in.
      stir.silt = [
        .init(-1.6, 5.4, 2.6, 0.9), .init(-2.4, 3.6, 1.7, 0.75), .init(-2.9, 2.0, 1.3, 0.6),
      ]
    } else if stretch == .crews || stretch == .end {
      stir.bare = true
      stir.silt = [.init(-1.6, 5.4, 2.4, 0.35)]
      let beat = max(0, cos(now * 2 * .pi * 1.1))
      stir.beacon = .init(-1.7, -10.4, 2.75, Float(0.12 + 1.7 * pow(beat, 7)))
    }
    return stir
  }
  var shot: PierShot {
    var shot = PierShot(clock: now)
    shot.view = view
    shot.people = people
    shot.stir = stir
    shot.later = stretch == .crews
    return shot
  }

  // MARK: What the player hears

  var heard: [Voice] {
    voices + (stretch == .end ? [] : [Voice(name: "Ambience", since: 0)])
  }
  /// Who speaks, for the caption. A name appears once the player has heard it.
  private static let speakers = [
    "elin": "Elin", "you": "You", "operator": "112", "anders": "Man on the towel",
    "sara": "Woman", "johan": "Man", "nour": "By the bicycles", "medic": "Paramedic",
  ]
  var caption: (speaker: String, text: String)? {
    if let voice = voices.last(where: { script[$0.name] != nil }), let line = script[voice.name] {
      return (Self.speakers[line.who] ?? "", line.text)
    }
    switch stretch {
    case .under where elapsed > 2.3 && elapsed < 3.9: return ("", "[Water closes over him]")
    case .sand where elapsed > 9 && elapsed < 12: return ("", "[A siren, far off]")
    default: return nil
    }
  }

  // MARK: What happens

  /// Lines one after another, the first after `delay`.
  private mutating func say(_ names: [String], after delay: Double = 0) {
    var at = now + delay
    for name in names where !said.contains(name) {
      said.insert(name)
      coming.append(Voice(name: name, since: at))
      at += (script[name]?.seconds ?? 1.5) + 0.28
    }
  }
  private mutating func assign(_ id: String, _ act: String, cut: Bool = false) {
    if let role = roles[id], role.act == act, !cut { return }
    let before = cut ? nil : roles[id].map { ActCue(act: $0.act, time: now - $0.since) }
    roles[id] = Role(act: act, since: now, before: before)
  }
  private mutating func enter(_ next: Stretch, cut: Bool = false) {
    stretch = next
    began = now
    opened = cut
    self.cut = nil
    photo = nil
    voices.removeAll { Self.loops.contains($0.name) }
    if cut {
      voices = []
      coming = []
    }
    if [.found, .sand, .crews].contains(next) { roles = [:] }
    for (id, act) in Self.casting[next] ?? [:] { assign(id, act, cut: cut) }
    for (at, name) in Self.effects[next] ?? [] { coming.append(Voice(name: name, since: now + at)) }
    for (at, names) in Self.lines[next] ?? [] { say(names, after: at) }
    switch next {
    case .under: gone = now + 3.2
    // Several minutes have gone by.
    case .found: called = now - Self.minutes
    case .sand where called == nil: called = now - Self.minutes - 15
    default: break
    }
    let stand: Place? =
      switch next {
      case .found: .side
      case .sand: .sand
      case .crews: .last
      default: nil
      }
    if let stand, place != stand || walk != nil {
      place = stand
      walk = nil
      angle = Self.look(from: stand.eye, at: stand.aim)
    }
  }
  /// Fades to black and goes on from there.
  private mutating func leave(for next: Stretch) {
    if cut == nil { cut = Cut(to: next, since: now) }
  }
  private mutating func go(to next: Place, in seconds: Double) {
    walk = Walk(
      from: view.eye, look: angle, to: next, bend: place.bend(to: next), since: now,
      lasts: seconds)
    place = next
    let steps = seconds < 5 && next != .edge && next != .east ? "Run" : "Walk"
    coming.append(Voice(name: steps, since: now))
    // The recording is shorter than the walks along the pier.
    if seconds > 3.5, steps == "Walk" { coming.append(Voice(name: steps, since: now + 3.5)) }
  }

  mutating func advance(by dt: Double) {
    now += dt
    // Those who have finished make room, and those whose moment has come begin.
    voices.removeAll { voice in
      if let line = script[voice.name] { return now - voice.since > line.seconds + 0.15 }
      return !Self.loops.contains(voice.name) && now - voice.since > 17
    }
    let due = coming.filter { $0.since <= now }
    coming.removeAll { $0.since <= now }
    voices += due
    if due.contains(where: { $0.name == "Dial" }) { called = now + 1.9 }
    if let current = walk {
      let k = PierCue.ease(0, 0.8, (now - current.since) / current.lasts)
      let last = PierCue.ease(0, 0.8, (now - dt - current.since) / current.lasts)
      // Turns towards the goal and leaves room for the player to look elsewhere on the way.
      let goal = Self.look(from: current.to.eye, at: current.to.aim)
      let turn = SIMD2(Self.turn(current.look.x, towards: goal.x), goal.y) - current.look
      angle += turn * (k - last)
      if now - current.since >= current.lasts {
        walk = nil
        voices.removeAll { $0.name == "Walk" || $0.name == "Run" }
      }
    }
    if let cut {
      if now - cut.since >= (cut.to == .found ? 2.1 : 1.1) { enter(cut.to, cut: true) }
      return
    }
    switch stretch {
    case .wade where elapsed >= 16: enter(.listen)
    case .listen: watch(dt)
    case .under:
      if place == .tip, elapsed > 4.3 { go(to: .edge, in: 4.4) }
      if elapsed >= 9 { enter(.wait) }
    case .wait: wonder()
    case .alarm where elapsed >= 7.5: enter(.point)
    case .point:
      // Elin helps if the player lost sight of the place.
      if !pointed, !talking, elapsed > 14 {
        pointed = true
        say(["here"])
        assignCall(after: "here")
      }
      if let answered, now >= answered { enter(.cross) }
    case .cross:
      if elapsed > 2.4 { say(["coming"]) }
      if elapsed >= 7 { enter(.search) }
    case .search: guide()
    case .found where elapsed >= 14: leave(for: .sand)
    case .sand where elapsed >= 20: leave(for: .crews)
    case .crews: gather(dt)
    default: break
    }
    if let photo, now - photo > 4.5, !talking { self.photo = nil }
  }
  /// She draws the player back to the man in the lake.
  private mutating func watch(_ dt: Double) {
    let gaze = Self.look(from: view.eye, at: Self.spot + .init(0, 0, 0.6))
    let off = abs(remainder(gaze.x - angle.x, 2 * .pi))
    away = off > 0.55 ? away + dt : 0
    if !talking, elapsed > 4, !said.contains("standing"), !said.contains("still") {
      // Somebody who watches him has not said anything that calls for a "no".
      if away > 3.2 || elapsed > 13 && said.contains("notnow") {
        say(["standing"])
      } else if elapsed > 13 {
        say(["still"])
      }
    }
    guard elapsed >= 26, !talking, photo == nil, walk == nil else { return }
    if (off < 0.5 && place != .tip) || elapsed >= 36 { enter(.under) }
  }
  /// Whoever ducks under a pier comes up on the other side of it. Nobody is frightened before they
  /// have looked there and time has passed.
  private mutating func wonder() {
    if roles["sara"]?.act == "sara.turn", now - roles["sara"]!.since > 4 {
      assign("sara", "sara.look")
    }
    if crossed == nil, walk == nil, elapsed > 12 { look() }
    guard let crossed, walk == nil else { return }
    if place == .east {
      if now > crossed + 1.3 { say(["empty"]) }
      if said.contains("empty"), !talking, now > crossed + 6 { go(to: .edge, in: 2.8) }
    } else {
      if elapsed > 22 { say(["long"], after: 0.6) }
      if said.contains("long"), !talking {
        let since = asked ?? now
        asked = since
        if now > since + 1.4 { enter(.alarm) }
      }
    }
  }
  private mutating func look() {
    let seconds = place == .near ? 3.9 : 2.8
    go(to: .east, in: seconds)
    crossed = now + seconds
  }
  private mutating func assignCall(after line: String) {
    let start = coming.last { $0.name == line }?.since ?? now
    answered = start + 0.9
  }
  /// The way in for the ambulance. If the player hesitates, somebody on the beach steps in.
  private mutating func guide() {
    if !addressed, !talking, elapsed > (place == .foot ? 24 : 15) { tell(["local", "gate"]) }
    if addressed, sent == nil, !talking, let told, now - told > 9 { send(["offer"]) }
    if let sent {
      if now >= sent { assign("nour", "nour.run") }
      if now > sent + 4.5, !talking { leave(for: .found) }
    }
  }
  private var told: Double?
  private mutating func tell(_ names: [String]) {
    guard !addressed else { return }
    addressed = true
    say(names)
    told = coming.last.map { $0.since + (script[$0.name]?.seconds ?? 2) } ?? now
  }
  private mutating func send(_ names: [String]) {
    guard sent == nil else { return }
    say(names)
    sent = (coming.last?.since ?? now) + 0.4
  }
  private mutating func gather(_ dt: Double) {
    if let me = voices.first(where: { $0.name == "me" }), now - me.since < 0.2 {
      assign("sara", "sara.answer")
    }
    if roles["sara"]?.act == "sara.answer", now - roles["sara"]!.since > 3 {
      assign("sara", "sara.shiver")
    }
    if turned == nil, said.contains("whereis"), !talking, elapsed > 34 { find() }
    if let turned {
      // The player turns to her as well.
      let goal = Self.look(from: place.eye, at: Self.shore)
      let turn = SIMD2(Self.turn(glance.x, towards: goal.x), goal.y) - glance
      let start = turned - 0.75
      angle += turn * (PierCue.ease(0, 1.4, now - start) - PierCue.ease(0, 1.4, now - dt - start))
      if now >= turned { assign("elin", "elin.lookup") }
      if now > turned + 6.2 { leave(for: .end) }
    }
  }
  private mutating func find() {
    guard turned == nil else { return }
    say(["elin"])
    glance = angle
    turned = now + 0.75
  }

  // MARK: What the player can do

  var canWalk: Bool {
    place == .tip && walk == nil && cut == nil
      && (stretch == .listen || stretch == .wade && elapsed > 7)
  }
  var canShow: Bool {
    place == .near && walk == nil && photo == nil && stretch == .listen
      && !said.contains("notnow") && elapsed > 5
  }
  var canCheck: Bool {
    stretch == .wait && walk == nil && crossed == nil && said.contains("check")
      && !coming.contains { $0.name == "check" }
  }
  var canRun: Bool {
    stretch == .search && place == .edge && walk == nil && cut == nil && sent == nil
      && said.contains("place") && !coming.contains { $0.name == "place" }
  }
  /// What can be touched now.
  var target: Target? {
    guard walk == nil, cut == nil else { return nil }
    switch stretch {
    case .point where !pointed && said.contains("where") && !coming.contains { $0.name == "where" }:
      return Target(
        mark: .board, place: .init(-0.55, Self.board, 0.441), title: "The white board")
    case .search where place == .foot && !addressed:
      return Target(mark: .sign, place: .init(-1.75, -2.25, 2.02), title: "The sign")
    case .search where place == .foot && sent == nil && !talking:
      return Target(
        mark: .cyclist, place: .init(1.15, -7.90, 1.55), title: "The person by the bicycles")
    case .crews
    where turned == nil && said.contains("whereis") && !talking:
      return Target(mark: .elin, place: Self.shore, title: "Elin")
    default: return nil
    }
  }
  /// What to do, in a few words.
  var hint: String? {
    guard cut == nil else { return nil }
    switch target?.mark {
    case .board: return "Point to where he went under."
    case .sign: return "Read out the sign."
    case .cyclist: return "Ask somebody to meet the ambulance."
    case .elin: return "Find Elin."
    case nil: return stretch == .wade && elapsed > 2 && elapsed < 7 ? "Swipe to look around." : nil
    }
  }

  mutating func act(_ choice: ShallowsChoice) {
    guard cut == nil, stretch != .end else { return }
    switch choice {
    case .look(let delta):
      angle += delta
      angle.y = min(0.52, max(-0.95, angle.y))
    case .walk where canWalk: go(to: .near, in: 5.6)
    case .photo:
      if photo != nil {
        photo = nil
      } else if canShow {
        photo = now
        say(["notnow"], after: max(1.1, speaking + 0.3))
      }
    case .check where canCheck: look()
    case .run where canRun: go(to: .foot, in: 4.6)
    case .touch(let point, let aspect):
      if photo != nil {
        photo = nil
        return
      }
      guard let target else { return }
      var shot = PierShot()
      shot.view = view
      let sight = shot.sight(aspect: aspect)
      if target.mark == .board {
        guard let p = sight.ground(at: point, height: 0.441) else { return }
        // Pointing at the water beside the board is just as clear.
        if abs(p.y - Self.board) < 0.75, p.x > -3.4, p.x < 1.6 { act(.target(.board)) }
      } else if let at = sight.point(target.place),
        simd_length((at - point) * SIMD2(aspect, 1)) < 0.30
      {
        act(.target(target.mark))
      }
    case .target(let mark) where target?.mark == mark:
      switch mark {
      case .board:
        pointed = true
        say(["there"])
        assignCall(after: "there")
      case .sign: tell(["address", "gate"])
      case .cyclist: send(["ask", "going"])
      case .elin: find()
      }
    default: break
    }
  }
}

extension ShallowsSequence {
  /// What somebody who knows the scene would do now. The measurement on the phone, the desktop
  /// tour and the tests all find their way with it.
  var suggestion: ShallowsChoice? {
    if canWalk, stretch == .listen || elapsed > 9 { return .walk }
    if canShow, elapsed > 8, !talking { return .photo }
    if canCheck, !talking { return .check }
    if canRun, !talking { return .run }
    return talking ? nil : target.map { .target($0.mark) }
  }
}
