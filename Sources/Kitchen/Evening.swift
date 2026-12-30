import Foundation
import simd

/// Chapter One, scene 3: who else was in the water? Tools/Evening/README.md is the shooting script,
/// and the places, acts, lines and times here follow it.
enum EveningStretch: String, Codable, CaseIterable, Sendable {
  case music, camp, beach, sara, hatch, wall, told, numbers, leave, road, end
}

/// How far the player has come, and whom they have already talked to.
struct EveningProgress: Codable, Equatable {
  static let key = "talluddsbadet-evening-1"
  var stretch: EveningStretch
  /// The watch is fastened.
  var helped = false
  /// The officer has heard what the player saw.
  var accounted = false
  static func load(from store: UserDefaults) -> Self? {
    store.data(forKey: key).flatMap { try? JSONDecoder().decode(Self.self, from: $0) }
  }
  /// Whether the player has got as far as this scene.
  static func reached(in store: UserDefaults) -> Bool {
    load(from: store) != nil || ShallowsProgress.load(from: store)?.stretch == .end
  }
  func save(to store: UserDefaults) {
    store.set(try? JSONEncoder().encode(self), forKey: Self.key)
  }
}

enum EveningChoice {
  case look(SIMD2<Float>)
  /// A touch on the picture: the middle is 0, the right and upper edges are 1.
  case touch(SIMD2<Float>, aspect: Float)
  case target(EveningSequence.Mark)
  case answer(EveningSequence.Answer)
  /// A finger draws at a sleeve: this far since it came down, in heights of the picture, y down.
  case draw(EveningSequence.Side, SIMD2<Float>)
  /// The finger lets go of it.
  case release(EveningSequence.Side)
  /// Turns a sleeve without drawing.
  case turn(EveningSequence.Side)
}

struct EveningSequence: Drama {
  /// Where the player stands.
  enum Place: Sendable {
    case foot, camp, aside, sara, hatch, front, beside, yard, road
    var eye: SIMD3<Float> {
      switch self {
      case .foot: .init(-0.30, 0.70, 1.966)
      case .camp: .init(2.40, -1.70, 1.943)
      // From the blanket Sara hides Elin.
      case .aside: .init(1.60, -0.50, 1.87)
      case .sara: .init(-2.55, -0.95, 1.857)
      case .hatch: .init(-6.34, -4.00, 2.145)
      case .front: .init(-9.75, 0.35, 1.683)
      case .beside: .init(-10.97, -1.36, 1.82)
      case .yard: .init(-5.60, -3.60, 2.146)
      case .road: EveningSequence.way(0)
      }
    }
    /// What they look at when they get there.
    var aim: SIMD3<Float> {
      switch self {
      case .foot: .init(-7.20, -3.40, 1.50)
      case .camp: .init(3.35, -0.45, 0.35)
      case .aside: EveningSequence.elin
      case .sara: .init(-3.55, -1.45, 1.72)
      case .hatch: .init(-7.78, -4.20, 2.05)
      case .front: .init(-10.31, -1.15, 1.62)
      case .beside: .init(-9.10, 0.75, 1.42)
      case .yard: .init(-8.11, -3.35, 1.95)
      case .road: EveningSequence.way(6) - .init(0, 0, 0.25)
      }
    }
  }
  /// Something in the picture that can be touched.
  enum Mark: Sendable { case speaker, sweatshirt, sara, watch, hatch, elin, home }
  enum Answer: Sendable, CaseIterable { case saw, heard, second, unknown }
  /// As the player sees them.
  enum Side: Int, Sendable, CaseIterable { case left, right }
  struct Target: Equatable {
    let mark: Mark
    let place: SIMD3<Float>
    let title: String
  }
  private struct Cut: Equatable {
    let to: EveningStretch
    let since, lasts: Double
  }
  /// The gaze is drawn somewhere by itself.
  private struct Glance: Equatable {
    /// How far it has been turned at even steps on the way.
    let turns: [SIMD2<Float>]
    let since, lasts: Double
    func turned(_ now: Double) -> SIMD2<Float> {
      let x = PierCue.ease(0, 1, (now - since) / lasts) * Float(turns.count - 1)
      let i = min(turns.count - 2, Int(x))
      return simd_mix(turns[i], turns[i + 1], .init(repeating: x - Float(i)))
    }
  }
  /// Nine steps in a row, on what lies under the feet.
  private struct Tread: Equatable {
    let sound: String
    let nine: Int
  }

  static let speaker = SIMD3<Float>(3.10, -0.27, 0.24)
  private static let sweatshirt = SIMD3<Float>(3.97, -0.85, 0.40)
  private static let wrist = SIMD3<Float>(-3.17, -1.21, 1.47)
  fileprivate static let elin = SIMD3<Float>(-10.31, -1.15, 1.72)
  private static let waiting = SIMD3<Float>(-2.40, -6.20, 2.25)

  /// The way home, for somebody walking at an even pace, 0.78 metres a second. Elin's own steps are in
  /// `elin.road`, 0.75 metres to the left of this and 0.35 ahead.
  static func way(_ seconds: Double) -> SIMD3<Float> { homeward.place(Float((seconds + 2) / 31)) }
  private static let homeward = Stroll(
    [
      .init(-2.27, -9.92, 2.59), .init(-2.17, -11.47, 2.70), .init(-0.70, -14.76, 2.97),
      .init(1.19, -17.72, 3.18), .init(2.66, -20.82, 3.38), .init(3.62, -24.14, 3.62),
      .init(4.22, -27.56, 3.86), .init(4.53, -31.02, 4.07), .init(4.68, -32.58, 4.16),
    ], since: 0, lasts: 31)
  /// Where the player is on that way: a little behind her, but level with her while they talk, so that
  /// they see each other's faces. `player_on_road` in evening_family.py says the same, for her eyes.
  private static func following(_ seconds: Double) -> SIMD3<Float> {
    let beside = PierCue.ease(5.2, 9.6, seconds) * (1 - 0.75 * PierCue.ease(20, 26.5, seconds))
    return way(seconds - 1.25 + 2.1 * Double(beside))
  }
  /// The road ahead with Elin at the edge of the picture, and her face while she asks.
  private static func roadside(_ seconds: Double) -> SIMD2<Float> {
    let eye = following(seconds)
    var ahead = Gaze.from(eye, at: way(min(29, seconds + 6)) - .init(0, 0, 0.18))
    ahead.x -= 0.24
    let along = simd_normalize(way(min(29, seconds + 0.5)) - way(seconds - 0.5))
    let her = way(seconds) + along * 0.40 + .init(along.y, -along.x, 0) * -0.75 + .init(0, 0, -0.20)
    let turned = PierCue.ease(6.6, 9.6, seconds) * (1 - PierCue.ease(21, 24, seconds))
    return ahead + Gaze.turn(ahead, to: Gaze.from(eye, at: her)) * turned * 0.86
  }

  /// The ways between two places, round the sign, the bench and the end of the wall.
  private static func way(from a: Place, to b: Place) -> [SIMD3<Float>] {
    switch (a, b) {
    case (.aside, .sara): [.init(0.30, -0.70, 1.84), .init(-0.90, -0.75, 1.82)]
    case (.aside, .hatch):
      [.init(0.60, -1.80, 2.00), .init(-0.60, -3.30, 2.14), .init(-3.00, -3.75, 2.16)]
    case (.aside, .front):
      [.init(0.20, -0.45, 1.80), .init(-1.50, -0.20, 1.72), .init(-4.60, 0.15, 1.71), .init(-7.60, 0.35, 1.67)]
    case (.sara, .hatch):
      [.init(-3.60, -0.25, 1.76), .init(-6.30, -1.00, 2.05), .init(-6.70, -2.60, 2.145)]
    case (.hatch, .sara):
      [.init(-6.70, -2.60, 2.145), .init(-6.30, -1.00, 2.05), .init(-3.60, -0.25, 1.76)]
    case (.sara, .front): [.init(-3.60, -0.25, 1.76), .init(-7.60, 0.35, 1.67)]
    case (.hatch, .front):
      [.init(-6.70, -2.60, 2.145), .init(-7.20, -0.35, 1.89), .init(-8.20, 0.30, 1.68)]
    // Round her knees.
    case (.front, .beside): [.init(-10.60, -0.05, 1.72), .init(-11.12, -0.75, 1.77)]
    default: []
    }
  }

  private static let everybody = [
    "elin": "elin.sit", "sara": "sara.watch", "johan": "johan.bench", "anders": "anders.bench",
    "maj": "maj.tell", "police": "police.listen", "rescue": "rescue.wade", "rescue2": "rescue.pier",
    "nour": "nour.stand", "vera": "vera.stand",
  ]
  /// Who does what from the start of each stretch. Those who are not named go on as before.
  private static let casting: [EveningStretch: [String: String]] = [
    .music: everybody,
    .wall: ["elin": "elin.up"],
    .told: ["elin": "elin.warm", "maj": "maj.wall", "police": "police.wall"],
    .numbers: [
      "elin": "elin.names", "sara": "sara.names", "johan": "johan.names", "maj": "maj.tell",
      "police": "police.listen",
    ],
    .leave: [
      "elin": "elin.ready", "sara": "sara.leave", "johan": "johan.leave", "maj": "maj.call",
      "police": "police.van",
    ],
    // Whoever looks back sees that nobody else has left.
    .road: [
      "elin": "elin.road", "sara": "sara.leave", "johan": "johan.leave", "maj": "maj.call",
      "police": "police.van",
    ],
  ]
  static let loops: Set<String> = ["Dusk", "Music", "Search"]
  static let sounds = [
    "Dusk", "Music", "Click", "Cloth", "Watch", "Sit", "Sleeve", "Pull", "Radio", "Search", "Sand",
    "Path", "Road",
  ]
  /// The bathers have moved, the vans have come and the bar is up.
  private static let props: Set<String> = [
    "police", "rescuevan", "up", "cups", "folded", "barup", "traces", "roadside",
  ]
  private static let removed: Set<String> = ["chairs", "towels", "bar"]

  private(set) var stretch: EveningStretch = .music
  private(set) var now = 0.0
  /// The stretch in whole hundreds, and the time within it. Tools/Performance/analyze.py reads it.
  var mark: Double {
    Double((EveningStretch.allCases.firstIndex(of: stretch) ?? 0) * 100) + min(99, elapsed)
  }
  private var began = 0.0
  /// When the player last did something.
  private var active = 0.0
  private(set) var place: Place
  private var walk: Stroll?
  /// What begins when the walk is over.
  private var goal: EveningStretch?
  /// Yaw and pitch.
  private var angle: SIMD2<Float> { didSet { angle.y = min(0.52, max(-0.95, angle.y)) } }
  private var glance: Glance?
  private var tread: Tread?
  private var company = Company()
  private(set) var track: Soundtrack
  private var cut: Cut?
  /// The stretch opened out of black.
  private var opened = false
  /// The music has been turned off.
  private(set) var quiet = false
  /// The player carries Elin's sweatshirt.
  private(set) var carries = false
  /// When they picked it up. The picture goes dark for a moment while they bend down.
  private var taken: Double?
  private(set) var helped = false
  /// On the way to Elin, but the woman with the watch has something to say first.
  private var stopped = false
  private(set) var accounted = false
  /// The watch is on, since when.
  private var fastened: Double?
  private var answers: Set<Answer> = []
  /// When the officer had asked, or Elin.
  private var asked: Double?
  /// Elin's sweatshirt while the player holds it up, and how far its sleeves have been drawn out.
  private var garment = Sleeves(rise: 0)
  var turned: SIMD2<Float> { garment.turned }
  /// The sleeve under the finger, and how far out it was when the finger came down.
  private var held: (side: Side, from: Float)?
  /// Sleeves that turn after a tap: since when, and from where.
  private var taps: [Side: (since: Double, from: Float)] = [:]
  private var rustled: Set<Side> = []
  private var touched: Double?
  /// When the sweatshirt was held up, and when Elin took it.
  private var raised: Double?
  private var given: Double?
  /// When Elin holds out the phone.
  private var shown: Double?

  static func == (a: Self, b: Self) -> Bool {
    a.now == b.now && a.stretch == b.stretch && a.angle == b.angle && a.track == b.track
      && a.cut == b.cut && a.company == b.company && a.garment == b.garment && a.place == b.place
      && a.carries == b.carries && a.answers == b.answers
  }

  init(script: [String: Line], from progress: EveningProgress = .init(stretch: .music)) {
    track = Soundtrack(script: script, loops: Self.loops)
    // A conversation begins again from the beach.
    let start: EveningStretch =
      progress.stretch == .sara || progress.stretch == .hatch ? .beach : progress.stretch
    let place: Place =
      switch start {
      case .music: .foot
      case .camp: .camp
      case .beach, .sara, .hatch: .aside
      case .wall: .front
      case .told, .numbers: .beside
      case .leave: .yard
      case .road, .end: .road
      }
    self.place = place
    angle = Gaze.from(place.eye, at: place.aim)
    let order = EveningStretch.allCases
    let passed = { (s: EveningStretch) in order.firstIndex(of: start)! > order.firstIndex(of: s)! }
    helped = progress.helped
    accounted = progress.accounted || passed(.told)
    quiet = start != .music
    carries = passed(.camp) && !passed(.wall)
    // Those who search are heard as well, so they and the sound begin their round together.
    for (id, act) in Self.everybody { company.assign(id, act, at: -24, cut: true) }
    if helped { company.assign("sara", "sara.thank", at: -24, cut: true) }
    enter(start, cut: true)
  }
  var progress: EveningProgress { .init(stretch: stretch, helped: helped, accounted: accounted) }

  var elapsed: Double { now - began }
  var talking: Bool { track.talking }
  var walking: Bool { walk != nil }
  var finished: Bool { stretch == .end }
  var voices: [Voice] { track.voices }
  /// 1 is a black picture.
  var veil: Double {
    if stretch == .end { return 1 }
    let leaving = cut.map { Double(PierCue.ease(0, 0.9, now - $0.since)) } ?? 0
    let bending =
      taken.map { Double(PierCue.ease(0, 0.28, now - $0) * (1 - PierCue.ease(0.40, 0.85, now - $0))) } ?? 0
    return max(leaving, bending, opened ? 1 - Double(PierCue.ease(0.15, 1.6, elapsed)) : 0)
  }

  // MARK: What the player sees

  var view: PierView {
    if stretch == .road || stretch == .end {
      let time = min(27, elapsed)
      let eye = Stroll.steps(Self.following(time), time * 0.86, 0.7, facing: angle.x)
      return .init(eye: eye, yaw: angle.x, pitch: angle.y)
    }
    if let walk { return .init(eye: walk.eye(now, facing: angle.x), yaw: angle.x, pitch: angle.y) }
    // Nobody stands quite still.
    let sway = SIMD3<Float>(Float(sin(now * 0.71)) * 0.006, 0, Float(sin(now * 1.13)) * 0.004)
    return .init(eye: place.eye + sway * (place == .beside ? 0.4 : 1), yaw: angle.x, pitch: angle.y)
  }
  private var people: [Person] {
    guard stretch != .end else { return [] }
    return company.roles.keys.sorted().compactMap { name in
      let role = company[name]!
      let id = name == "rescue2" ? "rescue" : name
      var person = Person(id: id, acts: company.acts(name, at: now), mouth: track.mouth(id) * 0.62, lips: track.lips(id))
      switch id {
      case "elin":
        person.sheds = ["goggles", "lens"]
        person.soaked = 0.8
        person.wears = worn
        // What is under the sweatshirt is not seen.
        if worn.contains("sweatshirt") { person.sheds.insert("top") }
      case "sara":
        let open = !helped && ["sara.watch", "sara.hold", "sara.thank"].contains(role.act)
        person.wears = ["openblanket", open && now < (fastened ?? now) + 0.2 ? "unfastened" : "watch"]
        person.soaked = 2
      case "johan":
        person.wears = ["tee"]
        person.soaked = 1.0
      case "anders": person.wears = ["tee"]
      case "rescue": person.wears = [role.act == "rescue.wade" ? "pole" : "lamp"]
      default: break
      }
      return person
    }
  }
  /// What Elin has on over her swimsuit.
  private var worn: Set<String> {
    switch stretch {
    case .told, .numbers, .leave, .road, .end:
      switch company["elin"]?.act {
      case "elin.warm", "elin.names": return ["sweatshirt", "cuffs"]
      case "elin.type", "elin.show": return ["sweatshirt", "phone"]
      case "elin.road": return ["sweatshirt", "pocket"]
      default: return ["sweatshirt"]
      }
    default: return ["throw"]
    }
  }
  /// Elin's sweatshirt, held up between the two of them. She takes it, and it goes on in the dark.
  var sleeves: Sleeves? {
    guard stretch == .wall, let raised, now > raised else { return nil }
    return garment
  }
  /// The lamp of the one who searches from the boards.
  private var torch: Torch? {
    guard let role = company["rescue2"], !Self.lamp.isEmpty else { return nil }
    let time = max(0, now - role.since).truncatingRemainder(dividingBy: 24) / 0.2
    let i = Int(time), k = Float(time - Double(i))
    let a = Self.lamp[i % Self.lamp.count], b = Self.lamp[(i + 1) % Self.lamp.count]
    let row = zip(a, b).map { $0 + ($1 - $0) * k }
    let from = SIMD3(row[1], row[2], row[3])
    return Torch(from: from, to: from + 3 * SIMD3(row[4], row[5], row[6]), strength: 7)
  }
  /// Time, place and direction of the lamp in rescue.pier, five times a second.
  private static let lamp: [[Float]] = {
    struct Path: Decodable { let rows: [[Float]] }
    guard let file = try? Data(contentsOf: Resources.url("Evening/Lamp.json")) else { return [] }
    return (try? JSONDecoder().decode(Path.self, from: file).rows.filter { $0[0] < 23.95 }) ?? []
  }()
  /// How far under the trees they have come.
  private var gloom: Float { stretch == .road ? 0.45 + 0.55 * PierCue.ease(0, 24, elapsed) : 0 }
  var shot: PierShot {
    var shot = PierShot(clock: now)
    shot.view = view
    shot.people = people
    shot.hour = .dusk
    shot.stir.bare = true
    shot.gloom = gloom
    shot.sleeves = sleeves
    shot.torch = torch
    shot.props = Self.props
    shot.gone = Self.removed
    if carries && now > (taken ?? now - 1) + 0.32 || [.told, .numbers, .leave, .road].contains(stretch) {
      shot.gone.insert("sweatshirt")
    }
    // They have packed before they say good night.
    if [.leave, .road].contains(stretch) { shot.gone.insert("camp") }
    return shot
  }

  // MARK: What the player hears

  var heard: [Voice] {
    guard stretch != .end else { return track.voices }
    var all = track.voices
    if stretch != .road {
      all.append(Voice(name: "Dusk", since: 0))
      all.append(Voice(name: "Search", since: 0))
    }
    if !quiet { all.append(Voice(name: "Music", since: 0)) }
    return all
  }
  /// How loud a sound is where the player stands.
  func level(_ name: String) -> Float {
    func far(_ x: Float, _ y: Float) -> Float { simd_distance(SIMD2(view.eye.x, view.eye.y), .init(x, y)) }
    switch name {
    case "Music": return min(1, pow(2.4 / max(0.1, far(Self.speaker.x, Self.speaker.y)), 1.5))
    case "Search": return min(1, 6 / max(0.1, far(-1.75, 5.6)))
    case "Radio": return stretch == .told ? 1 : min(1, 2.4 / max(2, far(-7.70, -3.62)))
    // The sweatshirt rustles more softly when a hand takes hold of a sleeve.
    case "Cloth": return stretch == .wall ? 0.4 : 1
    default: return 1
    }
  }
  /// The music stops when its button clicks.
  func fading(_ name: String) -> Double { name == "Music" ? 0.06 : 0.45 }
  /// Who speaks, for the caption. A name appears once the player has heard it to the end.
  private func speaker(_ who: String) -> String {
    let named = track.heard(who) && (track.line?.voice ?? track.finished)?.name != who
    return switch who {
    case "elin": "Elin"
    case "you": "You"
    case "sara": named ? "Sara" : "Woman"
    case "johan": named ? "Johan" : "Man"
    case "maj": "Kiosk owner"
    case "police": "Police officer"
    default: ""
    }
  }
  var caption: (speaker: String, text: String)? {
    if let line = track.line { return (speaker(line.line.who), line.line.text) }
    if stretch == .music, elapsed > 0.8, elapsed < 2.9 { return ("", "[Music from a small speaker]") }
    if stretch == .camp, !opened, elapsed > 0.4, elapsed < 2.4 { return ("", "[The music stops]") }
    // What was asked stays until it is answered.
    if !options.isEmpty, let question = track.script[stretch == .road ? "jumped" : "account"] {
      return (speaker(question.who), question.text)
    }
    if track.sounds("Radio", for: 2.3) { return ("", "[A police radio]") }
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
  private mutating func enter(_ next: EveningStretch, cut: Bool = false) {
    stretch = next
    began = now
    opened = cut
    self.cut = nil
    asked = nil
    if cut { track.hush() }
    for (id, act) in Self.casting[next] ?? [:] { company.assign(id, act, at: now, cut: cut) }
    switch next {
    case .music: track.say("ours", after: 3.2)
    case .camp:
      if !quiet { track.play("Click") }
      quiet = true
    case .sara: track.say("sorry", after: 0.5)
    case .hatch:
      track.say("words", after: 0.5)
      question()
    case .wall:
      track.say("hey", after: 0.6)
      track.say("ishe", after: 1.0)
      track.say("dontknow", after: 0.7)
    case .told:
      track.say("comeover", after: 1.8)
      track.say("yes", after: 0.4)
      question(after: 0.9)
    case .numbers:
      track.say("johan", after: 1.9)
      track.say("sara", after: 0.7)
      track.say("elinname", after: 0.6)
      track.say("tomorrow", after: 1.1)
      track.say("group", after: 0.8)
    case .leave:
      track.say("chairs", after: 1.3)
      track.say("thankyou", after: 0.5)
    case .road:
      track.play("Road")
      track.say("under", after: 9.6)
      track.say("when", after: 0.7)
      track.say("jumped", after: 0.5)
    default: break
    }
    let stand: Place? =
      switch next {
      case .told, .numbers: .beside
      case .leave: .yard
      case .road: .road
      default: nil
      }
    if let stand, cut {
      place = stand
      walk = nil
      glance = nil
      angle =
        next == .road
        ? Self.roadside(0) : Gaze.from(stand.eye, at: stand == .beside ? Self.visitors : stand.aim)
    }
    if next == .told || next == .numbers { carries = false }
  }
  /// What the man asked Maj, and what the officer wants to know.
  private mutating func question(after pause: Double = 0.5) {
    track.say("asked", after: pause)
    track.say("whom", after: 0.6)
    track.say("hoping", after: 0.5)
    track.say("lookout", after: 0.7)
    track.play("Radio", after: track.speaking + 0.5)
    asked = track.say("account", after: 2.7)
  }
  /// Fades to black and goes on from there.
  private mutating func leave(for next: EveningStretch, in seconds: Double = 1.2) {
    if cut == nil { cut = Cut(to: next, since: now, lasts: seconds) }
  }
  private mutating func go(to next: Place, then goal: EveningStretch? = nil, pace: Double = 1.45) {
    let points = [view.eye] + Self.way(from: place, to: next) + [next.eye]
    var stroll = Stroll(points, since: now, lasts: 1)
    let seconds = max(1.6, Double(stroll.length) / pace)
    stroll = Stroll(points, since: now, lasts: seconds)
    walk = stroll
    self.goal = goal
    if next == .beside { track.play("Sit", after: seconds - 1.1) }
    // The way from the hatch bends back. There they walk with their eyes on whom they are going to,
    // instead of backwards.
    if place == .hatch { follow(next.aim, along: stroll) } else { turn(to: next.eye, next.aim, in: seconds * 0.85) }
    place = next
  }
  /// The player looks at something all the way there.
  private mutating func follow(_ aim: SIMD3<Float>, along stroll: Stroll) {
    var gaze = angle, turns = [SIMD2<Float>.zero]
    for k in 1...48 {
      let part = Double(k) / 48
      gaze += Gaze.turn(gaze, to: Gaze.from(stroll.place(Float(part)), at: aim))
      turns.append((gaze - angle) * PierCue.ease(0, 0.4, part))
    }
    glance = Glance(turns: turns, since: stroll.since, lasts: stroll.lasts)
  }
  /// Gravel before the kiosk, sand everywhere else. The sounds hold nine steps each, all in the same
  /// time, so one can take over from the other in the middle.
  private mutating func tread(_ stroll: Stroll) {
    let time = now - stroll.since, nine = 9 / 1.9
    let feet = stroll.place(stroll.progress(now))
    let next = Tread(sound: feet.y < (feet.x < -3 ? -1.5 : -2.6) ? "Path" : "Sand", nine: Int(time / nine))
    guard next != tread else { return }
    if let tread, tread.sound != next.sound { track.stop(tread.sound) }
    track.play(next.sound, after: Double(next.nine) * nine - time)
    tread = next
  }
  /// The player turns towards something, and can still look elsewhere on the way.
  private mutating func turn(to eye: SIMD3<Float>, _ aim: SIMD3<Float>, in seconds: Double) {
    glance = Glance(turns: [.zero, Gaze.turn(angle, to: Gaze.from(eye, at: aim))], since: now, lasts: seconds)
  }
  private mutating func turn(to aim: SIMD3<Float>, in seconds: Double = 1.2) {
    turn(to: place.eye, aim, in: seconds)
  }

  mutating func advance(by dt: Double) {
    now += dt
    track.advance(to: now)
    if let glance {
      angle += glance.turned(now) - glance.turned(now - dt)
      if now - glance.since >= glance.lasts { self.glance = nil }
    }
    // Sitting down has two small steps of its own.
    if track.sounds("Sit", for: 1) { track.stop("Sand") } else if let walk { tread(walk) }
    if let current = walk, current.over(now) {
      walk = nil
      tread = nil
      active = now
      for steps in ["Path", "Sand"] { track.stop(steps) }
      if let goal {
        self.goal = nil
        enter(goal)
      }
    }
    if let cut {
      if now - cut.since >= cut.lasts { enter(cut.to, cut: true) }
      return
    }
    guard walk == nil else { return }
    switch stretch {
    case .music where idle > (place == .foot ? 40 : 20): act(.target(.speaker))
    case .camp where idle > 25: act(.target(.sweatshirt))
    case .beach where stopped: if !talking { act(.target(.elin)) }
    case .beach where idle > 40 && !carriesOn: act(.target(.elin))
    case .sara: help()
    case .hatch: account(then: .beach)
    case .wall: sit(dt)
    case .told: account(then: .numbers)
    case .numbers: exchange()
    case .leave where elapsed > 16 && idle > 10 && !talking: act(.target(.home))
    case .road: homewards(dt)
    default: break
    }
  }
  /// A sleeve that is on its way out, by a finger or by itself.
  func draws(_ side: Side) -> Bool { held?.side == side || taps[side] != nil }
  /// How long the scene has waited for the player. Whoever still looks around is not hurried.
  private var idle: Double { now - max(began, active) }
  /// Somebody is in the middle of a sentence.
  private var carriesOn: Bool { talking || glance != nil }

  private mutating func help() {
    if fastened == nil, track.heard("sorry") {
      if !talking, company["sara"]?.act == "sara.watch" {
        assign("sara", "sara.hold", over: 1)
        // Her face and what she holds out, both in the picture.
        turn(to: Self.wrist + .init(0, 0, 0.15))
      }
      if elapsed > 18, idle > 12 { act(.target(.watch)) }
    }
    guard let fastened else { return }
    if now > fastened + 0.9, track.heard("closed") { assign("sara", "sara.thank", over: 1) }
    if track.heard("gotit"), !talking {
      helped = true
      enter(.beach)
    }
  }
  private mutating func account(then next: EveningStretch) {
    // They turn to the player when Maj does.
    if stretch == .hatch, track.heard("whom") {
      assign("maj", "maj.turn", over: 1)
      if track.heard("lookout") { assign("police", "police.turn", over: 1) }
    }
    if !answers.isEmpty {
      if track.heard("original"), !talking {
        accounted = true
        if next == .beach {
          assign("maj", "maj.tell", over: 1)
          assign("police", "police.listen", over: 1)
          turn(to: Self.elin, in: 2)
          enter(.beach)
        } else {
          leave(for: next)
        }
      }
      return
    }
    if let asked, now > max(asked, active) + 16, !talking { act(.answer(.saw)) }
  }
  private mutating func sit(_ dt: Double) {
    if place == .front {
      if track.heard("dontknow"), !talking {
        assign("elin", "elin.beside")
        go(to: .beside, pace: 0.8)
      }
      return
    }
    guard let raised else {
      // Elin has not heard it from Maj. The sweatshirt has to wait until she has.
      if accounted { track.say("askedher", after: 0.9) }
      track.say("jumper", after: accounted ? 1.6 : 0.9)
      track.say("sleeves", after: 0.9)
      raised = (track.due("jumper") ?? now) - 0.3
      return
    }
    guard now >= raised else { return }
    if given == nil, company["elin"]?.act != "elin.wait" {
      assign("elin", "elin.wait", over: 1)
      turn(to: Self.cloth, in: 1.4)
    }
    // Nobody has to turn them alone. After a while the cloth gives way by itself, and the second
    // sleeve soon follows the first.
    if canTurn, taps.isEmpty, now > (touched ?? raised) + 22,
      let side = Side.allCases.first(where: { turned[$0.rawValue] < 1 })
    {
      act(.turn(side))
      touched = now - 18
    }
    garment.rise = Float(min(1, max(0, (now - raised) / 0.75)))
    for (side, tap) in taps {
      garment.tap(side.rawValue, from: tap.from, after: Float(now - tap.since))
      if turned[side.rawValue] >= 1 { taps[side] = nil }
    }
    garment.advance(by: Float(dt), held: held?.side.rawValue)
    if given == nil, garment.done, track.heard("sleeves"), !talking {
      if !track.heard("thanks") {
        track.say("thanks", after: 0.5)
        given = now + 0.6
      }
    }
    if let given {
      if now >= given, company["elin"]?.act != "elin.pull" {
        assign("elin", "elin.pull")
        track.play("Pull", after: 0.8)
      }
      // Her hands have it when it is dark. Then only the cloth can be heard.
      if now >= given + 0.55 { leave(for: accounted ? .numbers : .told, in: 2.8) }
    }
  }
  private mutating func exchange() {
    guard track.heard("group") else { return }
    guard let shown else {
      assign("elin", "elin.type")
      if !talking { shown = now + 2.6 }
      return
    }
    if now >= shown { assign("elin", "elin.show") }
    // Sara puts hers in. The rest of it needs nobody to look on.
    if now >= shown + 2.6 { leave(for: .leave) }
  }
  private mutating func homewards(_ dt: Double) {
    // The road bends, and the player turns to Elin. They can still look elsewhere.
    angle += Gaze.turn(Self.roadside(max(0, elapsed - dt)), to: Self.roadside(elapsed))
    if track.heard("jumped"), !talking {
      if asked == nil { asked = now }
      if let asked, now > asked + 3.5, !options.isEmpty { act(.answer(.unknown)) }
    }
    if elapsed >= 26 { leave(for: .end) }
  }
  /// Between the two who have come up to the wall, with Elin at the edge of the picture.
  private static let visitors = SIMD3<Float>(-9.55, 0.74, 1.50)
  /// Where the sweatshirt is held up.
  private static let cloth = SIMD3<Float>(-10.60, -0.70, 1.45)

  // MARK: What the player can do

  /// What can be touched now.
  var targets: [Target] {
    guard walk == nil, cut == nil, !talking else { return [] }
    switch stretch {
    case .music where elapsed > 2 && place == .foot:
      return [Target(mark: .speaker, place: Self.speaker, title: "Your blanket")]
    case .music where place == .camp:
      return [Target(mark: .speaker, place: Self.speaker, title: "The speaker")]
    case .camp where elapsed > 1.8 && !carries:
      return [Target(mark: .sweatshirt, place: Self.sweatshirt, title: "Elin’s sweatshirt")]
    // Not while the view still turns by itself. An arrow would mean somebody else a moment later.
    case .beach where glance == nil:
      var all = [Target(mark: .elin, place: Self.elin, title: "Elin")]
      if !helped {
        all.append(Target(mark: .sara, place: .init(-3.55, -1.45, 1.95), title: "The woman from the shallows"))
      }
      if !accounted {
        all.append(Target(mark: .hatch, place: place == .sara ? .init(-7.63, -5.09, 2.15) : .init(-7.75, -4.2, 2.2), title: "The kiosk’s owner and the officer"))
      }
      return all
    case .sara where fastened == nil && track.heard("sorry"):
      return [Target(mark: .watch, place: Self.wrist, title: "Her watch")]
    case .leave where elapsed > 2 && track.heard("thankyou"):
      return [Target(mark: .home, place: Self.waiting, title: "Elin")]
    default: return []
    }
  }
  /// What the player can say, when somebody waits for an answer.
  var options: [(answer: Answer, title: String)] {
    guard cut == nil else { return [] }
    switch stretch {
    case .hatch, .told:
      guard !talking, answers.isEmpty, let asked, now > asked else { return [] }
      return [(.saw, "What you saw"), (.heard, "What Elin called out")]
    case .road:
      // The road does not wait, so the player can choose while Elin is still asking.
      guard track.heard("jumped"), answers.isDisjoint(with: [.second, .unknown]) else { return [] }
      return [(.second, "A second or two"), (.unknown, "I don’t know")]
    default: return []
    }
  }
  /// The sweatshirt is in front of the player, and its sleeves can be turned.
  var canTurn: Bool {
    stretch == .wall && raised != nil && given == nil && cut == nil && track.heard("sleeves")
      && turned.min() < 1
  }
  /// What to do, in a few words.
  var hint: String? {
    guard cut == nil, walk == nil else { return nil }
    if canTurn, !talking { return "Pull each sleeve down and out through its armhole." }
    if stretch == .beach, !stopped, elapsed < 9 || idle > 20 {
      if accounted, !helped { return "Elin is still on the wall. The woman by the bench needs a hand." }
      if helped, !accounted { return "Elin is still on the wall. The kiosk’s owner is talking to the police." }
      return helped ? "Elin is still on the wall." : "Elin is sitting on the wall by the kiosk."
    }
    switch targets.first?.mark {
    case .speaker: return place == .foot ? "Follow the music." : "Turn it off."
    case .sweatshirt: return "Take Elin’s sweatshirt."
    case .watch: return "Fasten it for her."
    case .home: return "Go home with Elin."
    default: return nil
    }
  }

  mutating func act(_ choice: EveningChoice) {
    guard cut == nil, stretch != .end else { return }
    switch choice {
    case .look(let delta):
      active = now
      angle += delta
    case .touch(let point, let aspect):
      active = now
      let finger = SIMD2((point.x + 1) / 2, (1 - point.y) / 2)
      if canTurn, let side = garment.side(at: finger, aspect: aspect).flatMap(Side.init(rawValue:)) {
        return act(.turn(side))
      }
      var shot = PierShot()
      shot.view = view
      let sight = shot.sight(aspect: aspect)
      let near = targets.compactMap { target in
        sight.point(target.place).map { (target.mark, simd_length(($0 - point) * SIMD2(aspect, 1))) }
      }.min { $0.1 < $1.1 }
      if let near, near.1 < 0.30 { act(.target(near.0)) }
    case .target(let mark) where targets.contains { $0.mark == mark }: touch(mark)
    case .target(let mark) where stretch == .music && mark == .speaker && walk == nil: touch(mark)
    case .answer(let answer) where options.contains { $0.answer == answer }: say(answer)
    case .draw(let side, let drag) where canTurn && taps[side] == nil:
      touched = now
      let from = held.flatMap { $0.side == side ? $0.from : nil } ?? turned[side.rawValue]
      if held?.side != side { track.play("Cloth") }
      held = (side, from)
      garment.draw(side.rawValue, from: from, by: drag)
      // The recording slips free with the sleeve.
      if turned[side.rawValue] > Sleeves.gives, rustled.insert(side).inserted {
        track.play("Sleeve", after: -0.32)
      }
    case .release:
      touched = now
      held = nil
    case .turn(let side) where canTurn && turned[side.rawValue] < 1 && taps[side] == nil:
      touched = now
      held = nil
      taps[side] = (now, turned[side.rawValue])
      if rustled.insert(side).inserted { track.play("Sleeve") }
    default: break
    }
  }
  private mutating func touch(_ mark: Mark) {
    track.forget()
    switch mark {
    case .speaker: place == .foot ? go(to: .camp) : enter(.camp)
    case .sweatshirt:
      carries = true
      taken = now
      track.play("Cloth")
      enter(.beach)
      // A few steps on the way, until Elin can be seen past Sara.
      go(to: .aside, pace: 0.7)
    case .sara: go(to: .sara, then: .sara)
    case .hatch: go(to: .hatch, then: .hatch)
    case .elin:
      // The way leads past the woman with the watch. She stops the player with what she would have told them.
      stopped = place == .aside && !helped
      guard stopped else { return go(to: .front, then: .wall) }
      go(to: .sara)
      assign("sara", "sara.thank", over: 1)
      track.say("sister", after: 1.7)
      track.say("gotit", after: 0.8)
    case .watch:
      fastened = now
      track.play("Watch")
      turn(to: Place.sara.aim, in: 1.4)
      track.say("closed", after: 0.9)
      track.say("sister", after: 0.9)
      track.say("gotit", after: 0.8)
    case .home: leave(for: .road)
    }
  }
  private mutating func say(_ answer: Answer) {
    answers.insert(answer)
    switch answer {
    case .saw:
      track.say("saw", after: 0.2)
      track.say("andheard", after: 0.6)
      track.say("heardshort", after: 0.5)
    case .heard:
      track.say("heard", after: 0.2)
      track.say("andown", after: 0.6)
      track.say("saw", after: 0.5)
    case .second:
      track.say("second", after: 0.2)
      track.say("homefirst", after: 0.9)
      return
    case .unknown:
      track.say("onfilm", after: 0.2)
      track.say("homefirst", after: 0.9)
      return
    }
    track.say("film", after: 0.8)
    track.say("original", after: 0.6)
  }
}

extension EveningSequence {
  /// What somebody who knows the scene would do now. The measurement on the phone, the desktop
  /// tour and the tests all find their way with it.
  var suggestion: EveningChoice? {
    if canTurn, !talking, taps.isEmpty {
      return Side.allCases.first { turned[$0.rawValue] < 1 }.map { .turn($0) }
    }
    if let first = options.first { return .answer(first.answer) }
    guard !talking, let target = targets.last else { return nil }
    if stretch == .beach, elapsed < 2.5 { return nil }
    return .target(target.mark)
  }
}
