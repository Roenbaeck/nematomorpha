import Foundation
import simd

/// Chapter Two, scene 3: the last thing in the kiosk. Tools/Closing/README.md is the shooting script, and the
/// places, acts, lines and times here follow it.
enum ClosingStretch: String, Codable, CaseIterable, Sendable {
  case arrive, sign, yard, inside, hold, floor, out, end
}

/// How far the player has come.
struct ClosingProgress: Codable, Equatable {
  static let key = "still-water-kiosk-1"
  var stretch: ClosingStretch
  /// The player has read the notice.
  var read = false
  /// What Anders has been told, the baskets out of the way, and whether the shelf hangs down.
  var told: Set<ClosingSequence.Topic> = []
  var baskets: Set<Int> = []
  var shelf = false
  /// What Maj has been given.
  var given: Set<ClosingSequence.Thing> = []
  static func load(from store: UserDefaults) -> Self? {
    store.data(forKey: key).flatMap { try? JSONDecoder().decode(Self.self, from: $0) }
  }
  func save(to store: UserDefaults) { store.set(try? JSONEncoder().encode(self), forKey: Self.key) }
}

enum ClosingChoice {
  case look(SIMD2<Float>)
  /// A touch on the picture: the middle is 0, the right and upper edges are 1.
  case touch(SIMD2<Float>, aspect: Float)
  case target(ClosingSequence.Mark)
  case answer(ClosingSequence.Answer)
  /// A finger draws at the flowers or the door: this far since it came down, in heights of the picture, y down.
  case pull(SIMD2<Float>)
  /// The finger lets go.
  case release
  /// Puts the notice away.
  case close
}

struct ClosingSequence: Drama {
  /// Where the player stands.
  enum Place: Sendable {
    case road, sign, talk, room, niche, floor, give, yard
    var eye: SIMD3<Float> {
      switch self {
      case .road: Self.outdoors(-1.90, -8.60)
      case .sign: Self.outdoors(-0.95, -3.75)
      case .talk: Self.outdoors(-7.62, -8.78)
      case .room: Self.indoors(-0.75, -2.05)
      case .niche: Self.indoors(1.66, -2.86)
      // Down on one knee.
      case .floor: Self.indoors(0.75, -1.15, tall: 0.95)
      case .give: Self.indoors(0.80, -1.55)
      case .yard: Self.outdoors(-5.86, -4.81)
      }
    }
    /// What they look at when they get there.
    var aim: SIMD3<Float> {
      switch self {
      case .road: .init(-1.0, 2.0, 0.9)
      case .sign: .init(-1.75, -2.30, 1.45)
      case .talk: ClosingSequence.anders
      case .room: ClosingSequence.packing
      case .niche: Kiosk.world(0.55, -1.05, 1.24)
      case .floor: Kiosk.world(1.74, -0.75, 0.2)
      case .give: ClosingSequence.maj
      case .yard: ClosingSequence.caller
      }
    }
    static func outdoors(_ x: Float, _ y: Float) -> SIMD3<Float> { .init(x, y, Land.beach(x, y) + Kiosk.tall) }
    static func indoors(_ x: Float, _ y: Float, tall: Float = Kiosk.tall) -> SIMD3<Float> {
      Kiosk.world(x, y, Kiosk.floor + tall)
    }
  }
  /// Something in the picture that can be touched.
  enum Mark: Hashable, Sendable { case sign, kiosk, flowers, notice, backdoor, basket(Int), hook, door, thing(Thing), outside }
  /// What Anders can be shown.
  enum Topic: String, Codable, CaseIterable, Sendable { case notice, pool, lomtjarn }
  /// What lay behind the freezer.
  enum Thing: String, Codable, CaseIterable, Sendable { case drawing, coins, cone }
  enum Answer: Hashable, Sendable { case show(Topic), give, putBack, tomas, forTheDog }
  struct Target: Equatable {
    let mark: Mark
    let place: SIMD3<Float>
    let title: String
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

  // MARK: Where the others are

  private static func head(_ x: Float, _ y: Float, _ tall: Float) -> SIMD3<Float> { .init(x, y, Land.beach(x, y) + tall) }
  static let anders = head(-9.28, -8.77, 1.62), nils = SIMD3<Float>(-9.33, -11.39, 2.76), elin = SIMD3<Float>(-8.55, -8.42, 2.27)
  /// Maj at her box below the hatch, where she waits for what the player finds, and at the window.
  static let packing = Kiosk.world(-0.55, -0.62, 1.66), maj = Kiosk.world(-0.20, -0.95, 1.66)
  static let window = Kiosk.world(-1.15, -1.75, 1.62), bin = Kiosk.world(-0.86, -0.62, 1.35)
  /// What there is to do in the kiosk: the baskets, the shelf and the door.
  static let work = Kiosk.world(1.35, -1.75, 0.55)
  /// Elin with her phone, out in the yard.
  static let caller = head(-6.76, -3.47, 1.50)

  /// What the other days have left on this beach, and the kiosk's old room and door.
  static let gone: Set<String> = [
    "chairs", "towels", "camp", "sweatshirt", "bar", "hutinside", "hutdoor", "hutpane",
  ]
  static let loops: Set<String> = ["Shut", "Hut", "Ratchet"]
  /// The steps on gravel are those of the evening.
  static let steps = ["Path", "Grass", "Boards"]
  static let sounds = [
    "Shut", "Hut", "Grass", "Boards", "Stems", "Rolling", "Basket", "Hook", "Halfway", "Wide", "Freezer", "Sheet", "Coins",
    "Tin", "Sleeve", "Sill", "Ratchet",
  ]

  private(set) var stretch: ClosingStretch = .arrive
  private(set) var now = 0.0
  var mark: Double {
    Double((ClosingStretch.allCases.firstIndex(of: stretch) ?? 0) * 100) + min(99, elapsed)
  }
  private var began = 0.0
  /// When the player last did something.
  private var active = 0.0
  private(set) var place: Place
  private var walk: Stroll?
  /// What begins when the walk is over.
  private var goal: ClosingStretch?
  /// Yaw and pitch.
  private var angle: SIMD2<Float> { didSet { angle.y = min(0.60, max(-1.05, angle.y)) } }
  private var glance: Glance?
  private var tread: Tread?
  private var company = Company()
  private(set) var track: Soundtrack
  /// The stretch opened out of black, or fades into it since then.
  private var opened = false
  private var leaving: Double?

  /// The player has already heard about Tomas's dog.
  let knowsDog: Bool
  private(set) var flowers = Bunch()
  private(set) var read = false
  private(set) var reading = false
  private var unfolded: Double?
  /// When they began to roll the trailer in.
  private var rolling: Double?
  private(set) var told: Set<Topic> = []
  /// What is on the player's phone while Anders looks at it, and since when.
  private(set) var showing: (topic: Topic, since: Double)?
  private(set) var door = Leaf()
  private var knocks = 0
  /// When each basket was picked up, in the order they lie on the stack.
  private(set) var stacked: [(basket: Int, since: Double)] = []
  /// When the hook came off.
  private var unhooked: Double?
  /// When the freezer began to move. It stands on the trailer once nobody sees them lift it.
  private var wheeling: Double?
  private(set) var loaded = false
  /// What the player holds, what is on its way to Maj, and what she has.
  private(set) var held: (thing: Thing, since: Double)?
  private var back: (thing: Thing, since: Double)?
  private(set) var given: Set<Thing> = []
  private var handing: (thing: Thing, since: Double)?
  private(set) var looked: Set<Thing> = []
  /// The sill has the cone, and the box the drawing.
  private var onSill = false, inBox = false
  /// When the coins fell into the tin, and when Maj asked for the drawing.
  private var coined: Double?, asked: Double?

  static func == (a: Self, b: Self) -> Bool {
    a.now == b.now && a.stretch == b.stretch && a.angle == b.angle && a.track == b.track && a.company == b.company
      && a.place == b.place && a.door == b.door && a.flowers == b.flowers && a.reading == b.reading
      && a.stacked.count == b.stacked.count && a.given == b.given && a.held?.thing == b.held?.thing
  }

  init(script: [String: Line], from progress: ClosingProgress = .init(stretch: .arrive), knowsDog: Bool = false) {
    track = Soundtrack(script: script, loops: Self.loops)
    self.knowsDog = knowsDog
    // Whoever left while the freezer was on its way holds the door again.
    let start: ClosingStretch = progress.stretch == .hold ? .inside : progress.stretch
    let place: Place =
      switch start {
      case .arrive: .road
      case .sign: .sign
      case .yard: .talk
      case .inside, .hold: .room
      case .floor: .floor
      case .out, .end: .yard
      }
    self.place = place
    angle = Gaze.from(place.eye, at: place.aim)
    read = progress.read
    told = progress.told
    given = progress.given
    let order = ClosingStretch.allCases
    let from = order.firstIndex(of: start)!
    let passed = { (s: ClosingStretch) in from > order.firstIndex(of: s)! }
    if passed(.sign) { rolling = -60 }
    if passed(.inside) || start == .inside {
      stacked = (passed(.inside) ? [0, 1, 2] : progress.baskets.sorted()).map { ($0, -60) }
      if passed(.inside) || progress.shelf { unhooked = -60 }
    }
    if passed(.hold) { (wheeling, loaded) = (-60, true) }
    looked = given
    (onSill, inBox) = (given.contains(.cone), given.contains(.drawing))
    let acts: (elin: String, nils: String, anders: String, maj: String) =
      switch start {
      case .arrive, .sign: (start == .arrive ? "elin.ahead" : "elin.sign", "nils.breath", "anders.breath", "maj.pack")
      case .yard: ("elin.listen", "nils.rest", "anders.tell", "maj.pack")
      case .inside, .hold: ("elin.ring", "nils.ready", "anders.ready", "maj.pack")
      case .floor: ("elin.ring", "nils.strap", "anders.strap", "maj.wait")
      case .out, .end: ("elin.ring", "nils.strap", "anders.strap", "maj.wait")
      }
    for (id, act) in [("elin", acts.elin), ("nils", acts.nils), ("anders", acts.anders), ("maj", acts.maj)] {
      company.assign(id, act, at: 0, cut: true)
    }
    enter(start, cut: true)
  }
  var progress: ClosingProgress {
    .init(stretch: stretch, read: read, told: told, baskets: Set(stacked.map(\.basket)), shelf: unhooked != nil, given: given)
  }

  var elapsed: Double { now - began }
  var talking: Bool { track.talking }
  var walking: Bool { walk != nil }
  var finished: Bool { stretch == .end }
  var voices: [Voice] { track.voices }
  /// 1 is a black picture.
  var veil: Double {
    if stretch == .end { return 1 }
    let out = leaving.map { Double(PierCue.ease(0, 1.4, now - $0)) } ?? 0
    return max(out, opened ? 1 - Double(PierCue.ease(0.15, stretch == .arrive ? 2.2 : 1.6, elapsed)) : 0)
  }
  /// How far the notice has come up to be read.
  var page: Double {
    guard let unfolded else { return 0 }
    let raised = Double(PierCue.ease(0, 0.4, now - unfolded))
    return reading ? raised : 1 - raised
  }
  /// How far the phone has been raised for Anders.
  var phone: Double {
    guard let showing else { return 0 }
    let since = now - showing.since
    return Double(PierCue.ease(0, 0.5, since) * (1 - PierCue.ease(shown, shown + 0.4, since)))
  }
  /// How long he looks at it.
  private var shown: Double { showing?.topic == .pool ? 5.6 : 6.6 }

  // MARK: What the player sees

  var view: PierView {
    if let walk { return .init(eye: walk.eye(now, facing: angle.x), yaw: angle.x, pitch: angle.y) }
    // Nobody stands quite still.
    let sway = SIMD3<Float>(Float(sin(now * 0.71)) * 0.006, 0, Float(sin(now * 1.13)) * 0.004)
    return .init(eye: place.eye + sway, yaw: angle.x, pitch: angle.y)
  }
  private var people: [Person] {
    guard stretch != .end else { return [] }
    return company.roles.keys.sorted().map { id in
      var person = Person(id: id, acts: company.acts(id, at: now), mouth: track.mouth(id) * 0.62, lips: track.lips(id))
      switch id {
      case "elin":
        person.wears = BoathouseSequence.clothes
        // It comes out of her pocket on her way to the yard.
        if ["elin.ring", "elin.down", "elin.ask"].contains(where: { does(id, $0) }) || does(id, "elin.off") && since(id) > 1.0 {
          person.wears.insert("phone")
        }
        person.sheds = BoathouseSequence.hidden
      case "anders": person.wears = ["tee", "shoes"]
      default: break
      }
      return person
    }
  }

  /// How far the shelf hangs down. It drops, and knocks against the wall once more.
  private var drop: Float {
    guard let unhooked else { return 0 }
    let t = Float(now - unhooked - 0.25)
    guard t > 0 else { return 0 }
    let fall = min(1, t * t / 0.12)
    return t < 0.346 ? fall : 1 - 0.10 * abs(sin((t - 0.346) * 9)) * exp(-(t - 0.346) * 6)
  }
  /// A basket on its way to the corner, or in it.
  private func basket(_ k: Int) -> simd_float4x4 {
    let start = Kiosk.basket(k)
    guard let level = stacked.firstIndex(where: { $0.basket == k }) else { return start }
    let there = Kiosk.place(Kiosk.stack.x, Kiosk.stack.y, Kiosk.floor + Kiosk.nest * Float(level + 1), turn: 0.02 * Float(level % 2))
    let t = now - stacked[level].since
    guard t < Self.lift else { return there }
    // Up to the player's hands, over, and down into the one below.
    let part = PierCue.ease(0, 1, t / Self.lift)
    let hands = SIMD4(Kiosk.world(0.10, -1.95, 0.95), 1)
    let a = start.columns.3, b = there.columns.3 + .init(0, 0, 0.32 * (1 - PierCue.ease(0.82, 1, t / Self.lift)), 0)
    let at = a * (1 - part) * (1 - part) + 2 * hands * part * (1 - part) + b * part * part
    var m = simd_float4x4(simd_slerp(simd_quatf(start), simd_quatf(there), PierCue.ease(0.15, 0.85, t / Self.lift)))
    m.columns.3 = .init(at.x, at.y, at.z, 1)
    return m
  }
  static let lift = 1.7

  /// Before the player's eyes, turned to them.
  private func before(_ thing: Thing) -> simd_float4x4 {
    let view = view, (a, p) = (view.yaw, view.pitch)
    let ahead = SIMD3<Float>(sin(a) * cos(p), cos(a) * cos(p), sin(p)), right = SIMD3<Float>(cos(a), -sin(a), 0)
    let up = cross(right, ahead)
    // The sheet shows its picture. The cone lies across, its open end a little towards the player.
    let (x, y, away, low): (SIMD3<Float>, SIMD3<Float>, Float, Float) =
      thing == .cone
      ? (up - 0.5 * ahead, normalize(right * 0.86 + up * 0.5), 0.40, -0.02)
      : (right, normalize(up + 0.25 * ahead), 0.52, -0.03)
    let side = normalize(x - y * dot(x, y))
    // When Maj asks for the drawing it comes down a little, so that she can be seen over it.
    let shown = thing == .drawing ? 0.155 * PierCue.ease(0, 0.8, asked.map { now - $0 } ?? 0) : 0
    let at = view.eye + ahead * away + up * (low - shown)
    return simd_float4x4(.init(side, 0), .init(y, 0), .init(cross(side, y), 0), .init(at, 1))
  }
  private static func between(_ a: simd_float4x4, _ b: simd_float4x4, _ part: Float) -> simd_float4x4 {
    var m = simd_float4x4(simd_slerp(simd_quatf(a), simd_quatf(b), part))
    m.columns.3 = simd_mix(a.columns.3, b.columns.3, .init(repeating: part))
    return m
  }
  /// Where something from behind the freezer is now.
  private func thing(_ one: Thing) -> simd_float4x4? {
    let floor = Kiosk.first[one.rawValue]!
    if given.contains(one) {
      if one == .coins { return nil }
      return ClosingFiles.shared.hand(one, company["maj"].map { ($0.act, now - $0.since) }, stays: one == .cone ? onSill : inBox)
    }
    if let handing, handing.thing == one {
      if one == .coins { return nil }
      let to = ClosingFiles.shared.hand(one, ("maj.take", now - handing.since), stays: false) ?? before(one)
      return Self.between(before(one), to, PierCue.ease(0.25, Self.taken, now - handing.since))
    }
    // They lie in the player's hand.
    if one == .coins { return held?.thing == .coins && now - (held?.since ?? now) > 0.5 ? nil : floor }
    if let held, held.thing == one { return Self.between(floor, before(one), PierCue.ease(0, 0.7, now - held.since)) }
    if let back, back.thing == one { return Self.between(before(one), floor, PierCue.ease(0, 0.7, now - back.since)) }
    return floor
  }
  /// When Maj has hold of what she is given, in `maj.take`.
  private static let taken = 1.1

  private var moves: [String: simd_float4x4] {
    let files = ClosingFiles.shared
    var all = Kiosk.first
    all["flowers"] = Kiosk.flowers(aside: flowers.aside)
    all["door"] = Kiosk.door(door.turned)
    all["shelf"] = Kiosk.shelf(down: drop)
    for k in 0..<3 { all["basket\(k + 1)"] = basket(k) }
    for one in Thing.allCases { all[one.rawValue] = thing(one) }
    let trailer = files.trailer(at: rolling.map { now - $0 } ?? 0)
    all["trailer"] = trailer.place
    all.merge(Boathouse.wheels(trailer.place, left: trailer.left, right: trailer.right)) { $1 }
    if loaded {
      let freezer = trailer.place * Kiosk.onTrailer
      all["freezer"] = freezer
      all["strap"] = freezer
      all["trolley"] = Kiosk.leaning
    } else {
      let freezer = files.freezer(at: wheeling.map { now - $0 } ?? 0)
      (all["freezer"], all["trolley"]) = (freezer, freezer)
    }
    return all
  }
  var shot: PierShot {
    var shot = PierShot(clock: now)
    shot.view = view
    shot.people = people
    shot.hour = .grey
    shot.stir.bare = true
    shot.gone = Self.gone
    shot.props = loaded ? ["barup", "strap"] : ["barup"]
    shot.moves = moves
    // What is missing from the list lies in Maj's tin.
    for one in Thing.allCases where shot.moves[one.rawValue] == nil { shot.gone.insert(one.rawValue) }
    return shot
  }

  // MARK: What the player hears

  /// How far the player is inside the kiosk, from 0 to 1.
  private var indoors: Float {
    let eye = view.eye, d = eye - Kiosk.world(0, 0)
    let x = 0.20791 * d.x - 0.97815 * d.y, y = 0.97815 * d.x + 0.20791 * d.y
    return PierCue.ease(2.9, 1.7, Double(x)) * PierCue.ease(0.3, -0.3, Double(y))
  }
  var heard: [Voice] {
    guard stretch != .end else { return track.voices }
    var all = track.voices
    for name in ["Shut", "Hut"] where level(name) > 0.02 { all.append(Voice(name: name, since: 0)) }
    if loaded, level("Ratchet") > 0.02 { all.append(Voice(name: "Ratchet", since: 0)) }
    return all
  }
  /// How loud a sound is where the player stands.
  func level(_ name: String) -> Float {
    let eye = view.eye
    func near(_ p: SIMD3<Float>, _ within: Float) -> Float { min(1, pow(within / max(within, simd_distance(eye, p)), 1.3)) }
    switch name {
    case "Shut": return 1 - 0.80 * indoors
    case "Hut": return indoors
    case "Ratchet": return near(.init(-10.07, -9.80, 1.6), 3) * (1 - 0.62 * indoors)
    case "Rolling": return near(Self.nils, 4)
    default: return 1
    }
  }
  func fading(_ name: String) -> Double { Self.steps.contains(name) ? 0.25 : name == "Ratchet" ? 1.2 : 0.45 }
  var caption: (speaker: String, text: String)? {
    // Nobody has introduced him before Maj speaks of him.
    func speaker(_ who: String) -> String {
      who == "you" ? "You" : who == "anders" && [.arrive, .sign, .yard].contains(stretch) ? "Man" : who.capitalized
    }
    if let line = track.line { return (speaker(line.line.who), line.line.text) }
    if track.sounds("Halfway", for: 1.6) { return ("", "[The door knocks against the shelf]") }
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

  private mutating func enter(_ next: ClosingStretch, cut: Bool = false) {
    stretch = next
    began = now
    active = now
    opened = cut
    switch next {
    case .sign: if together { track.say("fresh", after: cut ? 1.8 : 0.5) }
    case .yard: chat(after: cut ? 1.8 : 0.4)
    case .inside:
      if stacked.count < 3 {
        track.say("mind", after: cut ? 1.6 : 0.3)
        track.say("stackthem", after: 0.6)
      }
    case .hold:
      wheeling = now
      assign("nils", "nils.wheel", over: 0.8)
      assign("anders", "anders.wheel", over: 0.8)
      assign("maj", "maj.watch", over: 0.8)
      track.play("Freezer")
      track.say(["tome"], at: now + 3.5)
      track.say(["clearside"], at: now + 10.2)
      track.say(["gently"], at: now + 15.4)
      track.say(["years"], at: now + 21.6)
    case .floor:
      if given.isEmpty { track.say("whatsthat", after: cut ? 1.6 : 0.2) }
      if !cut { assign("maj", "maj.come", over: 0.8) }
    case .out:
      if does("elin", "elin.ring") || does("elin", "elin.off") { assign("elin", "elin.down", over: 0.6) }
      track.say("howlong", after: 1.5)
    default: break
    }
  }
  /// What Anders has to say, once they have put the trailer down.
  private mutating func chat(after pause: Double) {
    guard !track.knows("photo") else { return }
    for (k, line) in ["photo", "rightplace", "inapool", "lastweek"].enumerated() {
      track.say(line, after: k == 0 ? pause : k == 1 ? 0.7 : 0.45)
    }
  }
  /// The ways between two places, round the kiosk and what stands before it.
  private static func way(from a: Place, to b: Place) -> [SIMD3<Float>] {
    func by(_ points: (Float, Float)...) -> [SIMD3<Float>] { points.map { Place.outdoors($0.0, $0.1) } }
    func door(_ points: (Float, Float)...) -> [SIMD3<Float>] {
      points.map { x, y in
        let p = Kiosk.world(x, y)
        return x < 2.4 ? Place.indoors(x, y) : Place.outdoors(p.x, p.y)
      }
    }
    return switch (a, b) {
    case (.sign, .talk): by((-3.3, -3.35), (-5.3, -4.2), (-6.6, -6.0), (-7.5, -7.5))
    case (.talk, .sign): by((-7.5, -7.5), (-6.6, -6.0), (-5.3, -4.2), (-3.3, -3.35))
    case (.road, .talk): by((-4.5, -6.9), (-6.9, -7.5))
    // Behind Elin, between her and the wall, and up the ramp.
    case (.talk, .room): door((3.70, 0.75), (3.05, 0.10), (3.20, -1.00), (2.95, -1.72), (2.45, -1.88), (1.5, -1.95))
    case (.room, .niche): door((1.12, -2.22), (1.52, -2.44))
    case (.niche, .floor): door((1.42, -2.28), (1.08, -1.85))
    case (.floor, .yard), (.give, .yard): door((1.6, -1.9), (3.1, -1.8), (3.3, -0.5), (3.3, 1.1), (2.2, 2.8))
    default: []
    }
  }
  private mutating func go(to next: Place, then goal: ClosingStretch? = nil, pace: Double = 1.25, atLeast: Double = 1.0) {
    let points = [view.eye] + Self.way(from: place, to: next) + [next.eye]
    var stroll = Stroll(points, since: now, lasts: 1)
    stroll = Stroll(points, since: now, lasts: max(atLeast, Double(stroll.length) / pace))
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
    // In the kiosk everything is close, and nobody turns round before they are through the door.
    let arrives = place == .room ? PierCue.ease(2.0, 0.5, rest) : stroll.length < 2.5 ? 1 : PierCue.ease(3.2, 0.9, rest)
    var wish = Gaze.from(eye, at: simd_distance(eye, ahead) > 0.3 ? ahead : there)
    wish += Gaze.turn(wish, to: Gaze.from(eye, at: there)) * arrives
    // On the way out they first look for Elin through the hatch. The other way round is only the back of the door.
    if place == .yard, now - stroll.since < 1.3 { wish = Gaze.from(eye, at: Self.caller) }
    let grip = Float(min(1, dt * (now - active < 1.2 ? 0.4 : 2.6)))
    let step = Gaze.turn(angle, to: wish) * grip * PierCue.ease(0, 0.8, now - stroll.since)
    // A step to the side can mean half a turn. The head does not whip round for it.
    angle += step * min(1, Float(3.2 * dt) / max(1e-6, simd_length(step)))
  }
  /// What lies under the feet. The sounds hold nine steps each, all in the same time, so one can take over
  /// from the other in the middle.
  private mutating func tread(_ stroll: Stroll) {
    let time = now - stroll.since, nine = 9 / 1.9
    let feet = stroll.place(stroll.progress(now))
    guard stroll.length > 0.8 else { return }
    let sound = indoors > 0.5 ? "Boards" : feet.y < -7.3 && feet.x < -2.8 ? "Grass" : "Path"
    let next = Tread(sound: sound, nine: Int(time / nine))
    guard next != tread else { return }
    if let tread, tread.sound != next.sound { track.stop(tread.sound) }
    track.play(next.sound, after: Double(next.nine) * nine - time)
    tread = next
  }
  /// The player turns towards something, and can still look elsewhere on the way.
  private mutating func turn(to aim: SIMD3<Float>, in seconds: Double = 1.0) {
    let far = Gaze.turn(angle, to: Gaze.from(view.eye, at: aim))
    glance = Glance(turn: far, since: now, lasts: max(seconds, Double(simd_length(far)) / 2.2))
  }
  /// Whether the player could see somebody outside the back door, on any screen.
  private var seesDoorway: Bool {
    var shot = PierShot()
    shot.view = view
    let corners = [Kiosk.world(2.1, -2.35, 0.2), Kiosk.world(4.2, -2.6, 0), Kiosk.world(4.2, -0.8, 0), Kiosk.world(2.1, -1.4, 2.1)]
    return shot.sight(aspect: 2.4).sees(corners.reduce(corners[0], simd_min), corners.reduce(corners[0], simd_max))
  }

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
        for steps in Self.steps { track.stop(steps) }
        if let goal {
          self.goal = nil
          enter(goal)
        } else if place == .give {
          turn(to: place.aim, in: 0.5)
        }
      }
    }
    flowers.advance(by: Float(dt))
    swing(dt)
    play()
    if let leaving, now - leaving > 1.7 {
      self.leaving = nil
      return enter(.end)
    }
    guard walk == nil, leaving == nil else { return }
    switch stretch {
    case .arrive where idle > 28: act(.target(.sign))
    case .sign: notice()
    case .yard: talk()
    case .inside: clear()
    case .hold: hold()
    case .floor: search()
    case .out where track.heard("howlong") && !talking && elapsed > 7.5: leaving = now
    default: break
    }
  }
  /// How long the scene has waited for the player. Whoever still looks around is not hurried.
  private var idle: Double { now - max(began, active) }

  /// The others go on with what they do, wherever the player is.
  private mutating func play() {
    for (act, next, lasts) in [
      ("elin.ahead", "elin.sign", 9.0), ("elin.over", "elin.listen", 9.0), ("elin.off", "elin.ring", 9.0),
      ("elin.down", "elin.ask", 3.0), ("nils.roll", "nils.rest", 10.0), ("anders.roll", "anders.tell", 10.0),
      ("nils.wheel", "nils.outside", 26.0), ("anders.wheel", "anders.outside", 26.0), ("maj.come", "maj.wait", 3.0),
      ("maj.keep", "maj.wait", 4.0), ("maj.back", "maj.wait", 4.0), ("maj.sill", "maj.window", 7.0),
    ] {
      let id = String(act.prefix { $0 != "." })
      if does(id, act), since(id) > lasts { assign(id, next, over: 0.6) }
    }
    if does("maj", "maj.take"), since("maj") > 3 { assign("maj", given.contains(.cone) && !onSill ? "maj.bin" : "maj.picture", over: 0.3) }
    if does("maj", "maj.bin"), since("maj") > 3 {
      assign("maj", "maj.stopped", over: 0.3)
      track.say("broken", after: 1.1)
      active = now
      turn(to: Self.bin, in: 1.1)
    }
    if does("maj", "maj.sill"), since("maj") > 5.2, !onSill {
      onSill = true
      track.play("Sill")
    }
    if does("maj", "maj.keep"), since("maj") > 2, !inBox { inBox = true }
    // Nobody sees them change places: behind the player's back, or below the window of the picture.
    if place == .room, indoors > 0.8, !does("nils", "nils.ready"), wheeling == nil, !seesDoorway {
      company.assign("nils", "nils.ready", at: now, cut: true)
      company.assign("anders", "anders.ready", at: now, cut: true)
    }
    if stretch == .floor, !loaded, elapsed > 2.5, !seesDoorway || place == .yard && now - (walk?.since ?? now) > 1.1 { load() }
  }
  /// The freezer stands on the trailer with a strap over it.
  private mutating func load() {
    loaded = true
    company.assign("nils", "nils.strap", at: now, cut: true)
    company.assign("anders", "anders.strap", at: now, cut: true)
  }

  // MARK: The sign

  /// Elin stands there as well. Whoever went to the kiosk first finds the sign alone.
  private var together: Bool { does("elin", "elin.ahead") || does("elin", "elin.sign") }
  /// Whether the player has had a moment to take in what hangs there.
  private var arrived: Bool { track.heard("fresh") || !together && elapsed > 0.6 }
  private mutating func notice() {
    if reading {
      if now - (unfolded ?? now) > 30 { act(.close) }
      return
    }
    if read {
      if idle > 26, !talking { act(.target(.kiosk)) }
      return
    }
    guard arrived, !talking else { return }
    if idle > 22, !flowers.open { flowers.hold(true) }
    if flowers.open, idle > 27 { act(.target(.notice)) }
  }

  // MARK: The yard

  private mutating func roll() {
    guard rolling == nil else { return }
    rolling = now
    assign("nils", "nils.roll", over: 0.6)
    assign("anders", "anders.roll", over: 0.6)
    track.play("Rolling")
    track.say(["bitmore"], at: now + 4.6)
  }
  private mutating func talk() {
    // Everybody looks at whoever speaks, but only if they do not already look elsewhere.
    for (line, who) in [
      ("photo", Self.anders), ("inapool", Self.elin), ("lastweek", Self.anders), ("results", Self.anders),
      ("knowher", Self.anders), ("no", Self.elin), ("nilsshed", Self.anders), ("itis", Self.nils), ("shifting", Self.nils),
    ] where track.sounds(line, for: 0.05) && glance == nil && now - active > 1 { turn(to: who, in: 0.8) }
    if let showing, now - showing.since > shown + 0.4 {
      self.showing = nil
      if does("anders", "anders.look") { assign("anders", "anders.tell", over: 0.9) }
    }
    guard track.heard("lastweek"), !talking, showing == nil else { return }
    let left = Topic.allCases.filter { !told.contains($0) && ($0 != .notice || read) }
    if left.isEmpty || idle > 28 { track.say("shifting", after: 0.8) }
    if track.heard("shifting"), idle > 14 { act(.target(.backdoor)) }
  }
  private mutating func show(_ topic: Topic) {
    told.insert(topic)
    if topic != .notice {
      showing = (topic, now)
      assign("anders", "anders.look", over: 0.9)
    }
    let lines =
      switch topic {
      case .notice: ["samples", "results", "doesntsay"]
      case .pool: ["thispool", "knowher", "no"]
      case .lomtjarn: ["lomtjarn", "nilsshed", "itis"]
      }
    for (k, line) in lines.enumerated() { track.say(line, after: k == 0 ? 0.2 : k == 1 ? 0.8 : 0.45) }
  }

  // MARK: The room

  /// The baskets are out of the way and the shelf hangs down.
  private var ready: Bool { stacked.count == 3 && unhooked != nil }
  private mutating func clear() {
    if track.sounds("stackthem", for: 0.05), glance == nil { turn(to: Self.work, in: 1.2) }
    // The eyes follow the basket to the corner and come back for the next.
    if let last = stacked.last, now - last.since > Self.lift, now - last.since < Self.lift + 0.1, glance == nil,
      active <= last.since + 0.01
    {
      turn(to: Self.work, in: 1.1)
    }
    guard track.heard("mind") || stacked.count == 3, !talking else { return }
    if ready, let last = stacked.last, now - last.since > Self.lift, !track.knows("thedoor") {
      track.say("thedoor", after: 0.7)
      active = now
    }
    guard idle > (ready ? 14 : 26) else { return }
    // Somebody has to begin.
    if let k = (0..<3).first(where: { k in !stacked.contains { $0.basket == k } }) { act(.target(.basket(k))) }
    else if unhooked == nil { act(.target(.hook)) } else if track.heard("thedoor") { act(.target(.door)) }
    active = now - 16
  }
  private mutating func swing(_ dt: Double) {
    door.stop = unhooked == nil ? Kiosk.halfway : Kiosk.wide
    // The player stands against it.
    door.kept = place == .niche
    door.advance(by: Float(dt))
    guard stretch == .inside, walk == nil else { return }
    if door.knocks > knocks, unhooked == nil {
      track.play("Halfway")
      track.say("itstheshelf", after: 0.7)
    }
    knocks = door.knocks
    if ready, track.heard("thedoor"), door.turned > Kiosk.wide - 0.12 {
      door.release()
      track.play("Wide", after: 0)
      go(to: .niche, then: .hold, pace: 1.0)
    }
  }
  private mutating func hold() {
    guard elapsed > 25.8 else { return }
    go(to: .floor, then: .floor, pace: 0.9)
  }

  // MARK: Behind the freezer

  /// Maj has her hands free and stands by the player.
  private var waits: Bool { does("maj", "maj.wait") || does("maj", "maj.come") && since("maj") > 2.2 }
  private mutating func search() {
    if let back, now - back.since > 0.75 { self.back = nil }
    if track.sounds("whatsthat", for: 0.05), glance == nil { turn(to: Self.maj, in: 0.9) }
    if track.sounds("thatsmine", for: 0.05), asked == nil {
      asked = now
      if held?.thing == .drawing { turn(to: Self.maj, in: 1.0) }
    }
    // And down again to what she means.
    if let last = track.finished, last.name == "whatsthat", now - last.since < 0.05, held == nil, now - active > 1 {
      turn(to: Place.floor.aim, in: 1.1)
    }
    // She puts away what she has before she takes anything else.
    if does("maj", "maj.picture"), held != nil || since("maj") > 9 { assign("maj", "maj.keep", over: 0.8) }
    if does("maj", "maj.window"), held != nil { assign("maj", "maj.back", over: 0.8) }
    if let handing {
      let time = now - handing.since
      if handing.thing == .coins {
        if time > 1.1 {
          given.insert(.coins)
          self.handing = nil
          active = now
          track.play("Tin", after: 0.1)
          coined = now
        }
      } else if time > Self.taken {
        given.insert(handing.thing)
        self.handing = nil
        active = now
        track.play(handing.thing == .cone ? "Sleeve" : "Sheet")
      }
    }
    if let coined, now - coined > 1.3 {
      self.coined = nil
      if place == .floor, held == nil, now - active > 1, given.count < 3 { turn(to: place.aim, in: 1.1) }
    }
    if does("maj", "maj.stopped"), track.heard("broken"), !talking {
      if track.knows("hisdog") || track.knows("fussy") {
        assign("maj", "maj.sill", over: 0.8)
        turn(to: Self.window, in: 1.6)
      } else if track.heard("forthedog") {
        assign("maj", "maj.smile", over: 0.4)
      } else if idle > 16 {
        act(.answer(.tomas))
      }
    }
    if does("maj", "maj.smile"), since("maj") > 1.6 { track.say("fussy", after: 0.1) }
    if does("maj", "maj.smile"), since("maj") > 3, track.heard("fussy"), !talking {
      assign("maj", "maj.sill", over: 0.8)
      turn(to: Self.window, in: 1.6)
    }
    guard !talking, handing == nil, glance == nil else { return }
    if held != nil {
      if idle > 20 { act(.answer(.give)) }
    } else if idle > 30 {
      if !looked.contains(.cone) { act(.target(.thing(.cone))) } else { act(.target(.outside)) }
    }
  }

  // MARK: What the player can do

  /// What can be touched now.
  var targets: [Target] {
    guard walk == nil, leaving == nil, !talking, !reading, veil < 0.6 else { return [] }
    switch stretch {
    case .arrive where elapsed > 2.6:
      return [
        Target(mark: .sign, place: .init(-1.75, -2.40, 1.45), title: "The sign"),
        Target(mark: .kiosk, place: Self.anders, title: "The kiosk"),
      ]
    case .sign where arrived:
      var all = [Target(mark: .kiosk, place: Kiosk.world(0.6, 0.6, 1.2), title: "The kiosk")]
      if flowers.open { all.insert(Target(mark: .notice, place: Kiosk.notice, title: "The notice"), at: 0) }
      else { all.insert(Target(mark: .flowers, place: Kiosk.knot - .init(0, 0, 0.16), title: "The flowers"), at: 0) }
      return all
    case .yard where track.heard("lastweek") && showing == nil:
      var all = [Target(mark: .backdoor, place: Kiosk.world(2.2, -1.88, 1.2), title: "The back door")]
      if !read { all.append(Target(mark: .sign, place: .init(-1.75, -2.40, 1.45), title: "The sign")) }
      return all
    case .inside where glance == nil:
      var all = (0..<3).filter { k in !stacked.contains { $0.basket == k } }.map { k in
        Target(mark: .basket(k), place: Kiosk.world(Kiosk.baskets[k].at.x, Kiosk.baskets[k].at.y, 0.40), title: "Wire basket")
      }
      if unhooked == nil { all.append(Target(mark: .hook, place: Kiosk.hook, title: "The folding shelf")) }
      all.append(Target(mark: .door, place: grip, title: ready ? "Hold the door" : "The door"))
      return all
    case .floor where held == nil && handing == nil && back == nil && !silent:
      var all = Thing.allCases.filter { !given.contains($0) }.map { one in
        let at = Kiosk.first[one.rawValue]!.columns.3
        return Target(mark: .thing(one), place: .init(at.x, at.y, at.z + 0.03), title: one.title)
      }
      if !looked.isEmpty { all.append(Target(mark: .outside, place: Kiosk.world(2.1, -1.88, 1.2), title: "Outside")) }
      return all
    default: return []
    }
  }
  /// Maj is in the middle of something that nobody interrupts.
  private var silent: Bool {
    ["maj.take", "maj.bin", "maj.stopped", "maj.smile"].contains { does("maj", $0) } || does("maj", "maj.sill") && since("maj") < 5.6
  }
  /// The handle of the back door, where it is now.
  private var grip: SIMD3<Float> {
    let at = Kiosk.door(door.turned) * SIMD4(Kiosk.handle, 1)
    return SIMD3(at.x, at.y, at.z)
  }
  /// What the player can say.
  var options: [(answer: Answer, title: String)] {
    guard walk == nil, leaving == nil, !talking else { return [] }
    switch stretch {
    // He has to have straightened up again before he leans in to the next.
    case .yard where track.heard("lastweek") && !track.knows("shifting") && showing == nil && since("anders") > 1:
      return Topic.allCases.filter { !told.contains($0) && ($0 != .notice || read) }.map { (.show($0), $0.title) }
    case .floor where held != nil && handing == nil && now - (held?.since ?? now) > 0.7:
      return [(.give, held?.thing == .coins ? "Hand them over" : "Give it to Maj"), (.putBack, held?.thing == .coins ? "Leave them" : "Put it back")]
    case .floor where does("maj", "maj.stopped") && track.heard("broken") && !track.knows("tomas") && !track.knows("forthedog"):
      return knowsDog ? [(.forTheDog, "“For the dog.”"), (.tomas, "“Tomas?”")] : [(.tomas, "“Tomas?”")]
    default: return []
    }
  }
  /// The flowers or the door can be drawn with a finger, by whatever can be touched there.
  var drawn: Mark? {
    guard walk == nil, leaving == nil, !reading else { return nil }
    return switch stretch {
    case .sign where arrived: .flowers
    case .inside where track.heard("mind") || stacked.count == 3: .door
    default: nil
    }
  }
  /// Where that is in the picture.
  var grasp: SIMD3<Float>? {
    switch drawn {
    case .flowers:
      let at = Kiosk.flowers(aside: flowers.aside) * SIMD4(0, 0, -0.18, 1)
      return .init(at.x, at.y, at.z)
    case .door: return grip
    default: return nil
    }
  }
  /// What to do, in a few words.
  var hint: String? {
    guard walk == nil, leaving == nil, !talking, !reading else { return nil }
    switch stretch {
    case .arrive where elapsed > 2.6: return "Find out what’s closed, or go up to the kiosk."
    case .sign where arrived && !read: return flowers.open ? "Read the notice." : "Draw the flowers aside."
    case .inside where track.heard("stackthem") || stacked.count == 3:
      if ready { return track.heard("thedoor") ? "Draw the door right back and hold it." : nil }
      if stacked.count == 3 { return "Unhook the shelf." }
      return unhooked == nil ? "Clear a way out for the freezer." : "Stack the rest of the baskets."
    case .floor where looked.isEmpty && held == nil: return "Something was left behind the freezer."
    default: return nil
    }
  }

  func resumes(_ choice: ClosingChoice) -> Bool { true }
  mutating func act(_ choice: ClosingChoice) {
    guard leaving == nil, stretch != .end else { return }
    switch choice {
    case .look(let delta):
      active = now
      glance = nil
      angle += delta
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
    case .pull(let drag):
      active = now
      switch drawn {
      case .flowers:
        if !flowers.drawn, !flowers.held { track.play("Stems") }
        flowers.draw(drag.x)
      case .door: door.draw(drag.x)
      default: break
      }
    case .release:
      active = now
      flowers.release()
      door.release()
    case .close where reading:
      active = now
      reading = false
      unfolded = now
      flowers.hold(false)
      if !read {
        read = true
        if together {
          track.say("whatfilm", after: 0.9)
          track.say("notsaid", after: 0.5)
        }
      }
    default: break
    }
  }
  private mutating func touch(_ mark: Mark) {
    track.forget()
    switch mark {
    case .sign:
      go(to: .sign, then: .sign)
    case .kiosk:
      roll()
      // They come up behind the trailer while the two of them roll it, and nobody overtakes it.
      go(to: .talk, then: .yard, pace: 1.1, atLeast: max(2, 10.4 - (now - (rolling ?? now))))
      if does("elin", "elin.ahead") || does("elin", "elin.sign") { assign("elin", "elin.over", over: 1.0) }
    case .flowers:
      track.play("Stems")
      flowers.hold(true)
    case .notice:
      reading = true
      unfolded = now
      flowers.hold(true)
    case .backdoor:
      track.say("shifting", after: 0.1)
      assign("elin", "elin.off", over: 0.8)
      go(to: .room, then: .inside, pace: 1.15)
    case .basket(let k):
      stacked.append((k, now))
      track.play("Basket", after: Self.lift - 0.12)
      turn(to: Kiosk.world(Kiosk.stack.x, Kiosk.stack.y, 0.55), in: 1.2)
    case .hook:
      unhooked = now
      track.play("Hook")
    case .door: door.push()
    case .thing(let one):
      held = (one, now)
      looked.insert(one)
      let lay = Kiosk.first[one.rawValue]!.columns.3
      if place != .floor { go(to: .floor, pace: 0.7, atLeast: 0.9) } else { turn(to: .init(lay.x, lay.y, lay.z + 0.12), in: 0.7) }
      track.play(one == .drawing ? "Sheet" : one == .coins ? "Coins" : "Sleeve", after: 0.1)
      if one == .drawing { track.say("thatsmine", after: 1.4) }
    case .outside:
      go(to: .yard, then: .out, pace: 1.15)
    }
  }
  private mutating func say(_ answer: Answer) {
    track.forget()
    switch answer {
    case .show(let topic): show(topic)
    case .give:
      guard let one = held?.thing else { return }
      // Her hands have to be free.
      guard waits else {
        active = now - 19.6
        return
      }
      held = nil
      handing = (one, now)
      if one == .coins {
        track.say("thetin", after: 0.1)
        turn(to: Kiosk.world(0.20, -0.17, 1.10), in: 0.9)
      } else {
        assign("maj", "maj.take", over: 0.4)
        if place == .floor { go(to: .give, pace: 0.6, atLeast: 0.9) }
      }
    case .putBack:
      if let one = held?.thing, one != .coins {
        back = (one, now)
        track.play(one == .drawing ? "Sheet" : "Sleeve")
      }
      held = nil
    case .tomas:
      track.say("tomas", after: 0.1)
      track.say("hisdog", after: 0.7)
    case .forTheDog: track.say("forthedog", after: 0.1)
    }
  }
}

extension ClosingSequence.Topic {
  var title: String {
    switch self {
    case .notice: "The notice"
    case .pool: "The pool story"
    case .lomtjarn: "The news from Lomtjärn"
    }
  }
}
extension ClosingSequence.Thing {
  var title: String {
    switch self {
    case .drawing: "A drawing"
    case .coins: "Three coins"
    case .cone: "An ice cream cone"
    }
  }
}

extension ClosingSequence {
  /// What somebody who knows the scene would do now. The desktop tour, the measurement on the phone and the
  /// tests all find their way with it.
  var suggestion: ClosingChoice? {
    if reading { return now - (unfolded ?? now) > 5 ? .close : nil }
    guard !talking, glance == nil, walk == nil else { return nil }
    if let first = options.first { return idle > 1.4 ? .answer(first.answer) : nil }
    guard idle > 1.6 else { return nil }
    let marks = targets.map(\.mark)
    switch stretch {
    case .yard where told.count < (read ? 3 : 2): return nil
    case .sign: return marks.first { $0 == .notice && !read } .map { .target($0) } ?? .target(read ? .kiosk : .flowers)
    case .inside where !ready && unhooked == nil && stacked.count == 1 && !track.knows("itstheshelf"): return .target(.door)
    case .inside where track.knows("itstheshelf") && unhooked == nil: return .target(.hook)
    case .inside where ready: return track.heard("thedoor") && door.turned < Kiosk.ajar + 0.1 ? .target(.door) : nil
    case .floor: return marks.first.map { .target($0) }
    default: return marks.first.map { .target($0) }
    }
  }
  /// The other way through: straight to the kiosk, nothing shown to anybody, and only the cone.
  var shortcut: ClosingChoice? {
    guard !talking, glance == nil, walk == nil, idle > 1.6 else { return nil }
    switch stretch {
    case .arrive: return .target(.kiosk)
    case .yard: return track.heard("lastweek") ? .target(.backdoor) : nil
    case .floor:
      if let first = options.first { return .answer(first.answer) }
      return given.contains(.cone) ? .target(.outside) : .target(.thing(.cone))
    default: return suggestion
    }
  }
}
