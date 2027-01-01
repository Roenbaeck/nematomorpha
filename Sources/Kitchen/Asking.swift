import Foundation
import simd

/// Chapter Two, scene 4: something to ask them. Tools/Asking/README.md is the shooting script, and the places,
/// acts, lines and times here follow it.
enum AskingStretch: String, Codable, CaseIterable, Sendable {
  case arrive, wall, message, counter, photos, tin, calls, end
}

/// How far the player has come, and what was left for whom.
struct AskingProgress: Codable, Equatable {
  static let key = "still-water-asking-1"
  var stretch: AskingStretch
  /// What the siblings have to go on.
  var lead: AskingSequence.Lead?
  /// Where the player looked while they pulled him out, if Elin has asked.
  var watched: AskingSequence.Sight?
  /// The sentences of Sara's message that Elin has heard again.
  var again: Set<Int> = []
  /// The rope by the lower landing has been pointed out from the wall.
  var landing = false
  /// Johan only asked, and Elin has changed her question.
  var softened = false
  var first: AskingSequence.Swimmer?
  var left: [String: AskingSequence.Words] = [:]
  static func load(from store: UserDefaults) -> Self? {
    store.data(forKey: key).flatMap { try? JSONDecoder().decode(Self.self, from: $0) }
  }
  func save(to store: UserDefaults) { store.set(try? JSONEncoder().encode(self), forKey: Self.key) }
}

enum AskingChoice {
  case look(SIMD2<Float>)
  /// A touch on the picture: the middle is 0, the right and upper edges are 1.
  case touch(SIMD2<Float>, aspect: Float)
  case target(AskingSequence.Mark)
  case answer(AskingSequence.Answer)
  /// A finger takes hold of something, draws it and lets it go. Both places are in the picture.
  case grab(SIMD2<Float>, aspect: Float)
  case pull(from: SIMD2<Float>, to: SIMD2<Float>, aspect: Float)
  case release
  /// Puts the phone away, or closes the transcript.
  case close
  /// A sentence of the message, from the transcript.
  case sentence(Int)
  /// On Maj's phone: another picture, closer to it, and when it was taken.
  case photo(Int)
  case enlarge(Bool)
  case date
}

struct AskingSequence: Drama {
  enum Lead: String, Codable, CaseIterable, Sendable { case message, rope, tin }
  enum Swimmer: String, Codable, CaseIterable, Sendable { case sara, johan }
  enum Words: String, Codable, Sendable { case question, plain }
  enum Sight: String, Codable, Sendable { case hand, tomas }
  /// Where the player stands or sits.
  enum Place: Sendable {
    case corner, wall, counter
    var eye: SIMD3<Float> {
      switch self {
      case .corner: Self.yard(-2.40, 1.60)
      case .wall: .init(-10.972, -1.36, 1.82)
      case .counter: Self.yard(0.10, 0.74)
      }
    }
    /// What they look at when they get there.
    var aim: SIMD3<Float> {
      switch self {
      case .corner: .init(-10.62, -0.10, 1.42)
      // Elin to the right, and the lake.
      case .wall: .init(-9.52, 0.02, 1.60)
      case .counter: AskingSequence.maj - .init(0, 0, 0.12)
      }
    }
    static func yard(_ x: Float, _ y: Float) -> SIMD3<Float> {
      let p = Kiosk.world(x, y)
      return .init(p.x, p.y, Land.beach(p.x, p.y) + Kiosk.tall)
    }
  }
  /// Something in the picture that can be touched.
  enum Mark: Hashable, Sendable { case wall, phone, screen, maj, palm, piece(Int), lid }
  enum Answer: Hashable, Sendable {
    case lead(Lead), look(Sight), rest, transcript, landing, ring, heOnlyAsked, back, first(Swimmer), leave(Words)
  }
  /// What a finger has hold of.
  enum Grip: Equatable, Sendable { case piece(Int), lid, palm }
  /// What fills the picture.
  enum Page: Equatable, Sendable { case thread, transcript, photos }
  struct Target: Equatable {
    let mark: Mark
    let place: SIMD3<Float>
    let title: String
  }
  private struct Glance: Equatable {
    let turn: SIMD2<Float>
    let since, lasts: Double
    func turned(_ now: Double) -> SIMD2<Float> { turn * PierCue.ease(0, 1, (now - since) / lasts) }
  }
  /// One of the two calls, from the moment she looks for the name.
  struct Call: Equatable {
    let who: Swimmer
    let since: Double
    /// When the greeting begins, and when the recording does.
    let greeting, tone: Double
    var words: Words?
    var said, hung: Double?
  }

  // MARK: Where the others are

  /// Elin's head on the wall and at the hatch, and Maj's behind the counter.
  static let elin = SIMD3<Float>(-10.378, -0.982, 1.638)
  static let beside = Place.yard(-0.72, 0.86) - .init(0, 0, 0.03), maj = Kiosk.world(0.10, -0.60, 1.66)
  /// Where the player shows their open hand, and where Elin holds out her phone.
  static let palm = SIMD3<Float>(-10.86, -0.98, 1.42), held = SIMD3<Float>(-10.72, -0.98, 1.50)
  /// The rope by the lower landing, as it can be seen from the wall.
  static let rope = SIMD3<Float>(-1.0, 5.83, 0.3)

  static let gone: Set<String> = ClosingSequence.gone.union([
    "trailer", "wheelleft", "wheelright", "freezer", "trolley", "strap", "greencar",
  ])
  static let loops: Set<String> = ["Shut"]
  static let sounds = [
    "Shut", "Away", "Sit", "Rise", "Lay", "Touch", "Flick", "Ringing", "Beep", "Over", "Pocket", "Rummage", "Slide1", "Slide2", "Slide3",
    "Tangle", "Lid",
  ]
  /// How long the ringing lasts before the machine answers, and how long Elin waits for the player.
  static let ringing = 8.2, patience = 9.0
  /// When she touches the name, when the phone leaves her hand, and when she hangs up.
  static let dialled = 1.7, laid = 1.6, hangs = 0.6

  private(set) var stretch: AskingStretch = .arrive
  private(set) var now = 0.0
  var mark: Double {
    Double((AskingStretch.allCases.firstIndex(of: stretch) ?? 0) * 100) + min(99, elapsed)
  }
  private var began = 0.0
  /// When the player last did something.
  private var active = 0.0
  /// When somebody last said something.
  private var spoken = 0.0
  private(set) var place: Place
  private var walk: Stroll?
  private var goal: AskingStretch?
  /// Yaw and pitch.
  private var angle: SIMD2<Float> { didSet { angle.y = min(0.60, max(-1.16, angle.y)) } }
  private var glance: Glance?
  private var nine = -1
  private var company = Company()
  private(set) var track: Soundtrack
  private var opened = false
  private var leaving: Double?

  private(set) var lead: Lead?
  /// The player went down to the landing without her, and Elin has not heard of the rope.
  let alone: Bool
  /// What Maj was given half an hour ago.
  private let given: Set<ClosingSequence.Thing>
  private(set) var watched: Sight?
  private(set) var again: Set<Int> = []
  private(set) var landing = false
  private(set) var softened = false
  private(set) var first: Swimmer?
  private(set) var left: [Swimmer: Words] = [:]

  /// What the player reads, and since when it comes up or goes down.
  private(set) var reading: Page?
  private var closing: Page?
  private var turned = -9.0
  /// When she laid the phone on the wall, by which act.
  private var stone: (act: String, since: Double)?
  /// How far the message has played, from 0 to 1, and the sentence that is being played again.
  private(set) var played = 0.0
  private(set) var sentence: Int?
  private var sentenceEnds = 0.0
  /// She has asked to be shown, and the player's hand is up.
  private(set) var showing = false
  private(set) var flick = Flicking()
  private var shown: Double?
  private(set) var table = Tabletop()
  private(set) var grip: Grip?
  private(set) var photo = 0
  private(set) var enlarged = false
  private(set) var dated = false
  private var seen: Set<Int> = []
  /// Maj's phone is in the player's hand.
  private var lent: Double?
  private(set) var call: Call?
  /// Since when both of them have been tried.
  private var over: Double?
  /// How long the line has been in the light.
  private var lit = 0.0
  /// Since when the player leans in, or has straightened up again.
  private var leans: (down: Bool, since: Double)?

  static func == (a: Self, b: Self) -> Bool {
    a.now == b.now && a.stretch == b.stretch && a.angle == b.angle && a.track == b.track && a.company == b.company
      && a.place == b.place && a.reading == b.reading && a.table == b.table && a.flick == b.flick && a.call == b.call
      && a.photo == b.photo && a.enlarged == b.enlarged && a.dated == b.dated && a.progress == b.progress && a.grip == b.grip
  }

  init(
    script: [String: Line], from progress: AskingProgress = .init(stretch: .arrive), alone: Bool = false,
    given: Set<ClosingSequence.Thing> = []
  ) {
    track = Soundtrack(script: script, loops: Self.loops)
    self.alone = alone
    self.given = given
    var start = progress.stretch
    lead = progress.lead
    if lead == nil { start = .arrive }
    let place: Place =
      switch start {
      case .arrive: .corner
      case .wall, .message, .calls, .end: .wall
      case .counter, .photos, .tin: .counter
      }
    self.place = place
    angle = Gaze.from(place.eye, at: place.aim)
    watched = progress.watched
    again = progress.again
    landing = progress.landing
    softened = progress.softened
    first = progress.first
    for (name, words) in progress.left { if let who = Swimmer(rawValue: name) { left[who] = words } }
    let acts: (elin: String, maj: String) =
      switch start {
      case .arrive: ("elin.alone", "maj.pack")
      case .wall, .calls, .end: ("elin.beside", "maj.pack")
      case .message: ("elin.hears", "maj.pack")
      case .counter: ("elin.counter", "maj.leans")
      case .photos, .tin: ("elin.peer", "maj.watches")
      }
    company.assign("elin", acts.elin, at: 0, cut: true)
    company.assign("maj", acts.maj, at: 0, cut: true)
    if start == .message { stone = ("elin.lay", -60) }
    if start == .message, watched != nil { played = 1 }
    if start == .photos { lent = 0 }
    enter(start, cut: true)
  }
  var progress: AskingProgress {
    .init(
      stretch: stretch, lead: lead, watched: watched, again: again, landing: landing, softened: softened, first: first,
      left: Dictionary(uniqueKeysWithValues: left.map { ($0.key.rawValue, $0.value) }))
  }

  var elapsed: Double { now - began }
  var talking: Bool { track.talking }
  var walking: Bool { walk != nil }
  var finished: Bool { stretch == .end }
  var voices: [Voice] { track.voices }
  /// Nobody has said yet what the siblings did on Saturday. The picture stays black until then.
  var undecided: Bool { lead == nil }
  /// Whom she wants to ask something.
  var asked: Swimmer { lead == .message ? .sara : .johan }
  /// 1 is a black picture.
  var veil: Double {
    if stretch == .end || undecided { return 1 }
    let out = leaving.map { Double(PierCue.ease(0, 1.6, now - $0)) } ?? 0
    return max(out, opened ? 1 - Double(PierCue.ease(0.2, stretch == .arrive ? 2.4 : 1.6, elapsed)) : 0)
  }
  /// What fills the picture, and how far it has come up.
  var page: (page: Page, share: Double)? {
    let since = Double(PierCue.ease(0, 0.4, now - turned))
    if let reading { return (reading, since) }
    if let closing, since < 1 { return (closing, 1 - since) }
    return nil
  }

  // MARK: What the player sees

  var view: PierView {
    if let walk { return .init(eye: walk.eye(now, facing: angle.x), yaw: angle.x, pitch: angle.y) }
    // Nobody is quite still, on their feet less than on a wall.
    let much: Float = place == .wall ? 0.5 : 1 - 0.7 * bent
    let sway = SIMD3<Float>(Float(sin(now * 0.71)) * 0.006, 0, Float(sin(now * 1.13)) * 0.004) * much
    return .init(eye: place.eye + (Self.close - place.eye) * bent + sway, yaw: angle.x, pitch: angle.y)
  }
  /// Leaning over what lies on the counter.
  static let close: SIMD3<Float> = {
    let p = Tabletop().lid, at = Kiosk.world(p.x - 0.01, p.y + 0.24)
    return .init(at.x, at.y, AskingFiles.shared.counter + 0.33)
  }()
  private var bent: Float {
    guard let leans, place == .counter else { return 0 }
    return leans.down ? PierCue.ease(0, 1.5, now - leans.since) : 1 - PierCue.ease(0, 1.2, now - leans.since)
  }
  /// The phone lies on the stone, or is on its way there or back from one hand to the other. Until she has begun, and
  /// from the moment she has it in her lap again, it is a part of her.
  private var onStone: Bool { stone.map { now - $0.since >= Self.begun } ?? false }
  private static let begun = 0.5
  private func letsGo(_ act: String) -> Double { AskingFiles.shared.grips("phone", in: act)?.to ?? Self.laid }
  private static let afoot: Set<String> = ["elin.come", "elin.counter", "elin.peer", "elin.leave"]
  private var people: [Person] {
    guard stretch != .end, !undecided else { return [] }
    var all = company.roles.keys.sorted().map { id in
      var person = Person(id: id, acts: company.acts(id, at: now), mouth: track.mouth(id) * 0.62, lips: track.lips(id))
      if id == "elin" {
        person.wears = BoathouseSequence.clothes
        if !onStone, !Self.afoot.contains(company[id]?.act ?? "") { person.wears.insert("phone") }
        person.sheds = BoathouseSequence.hidden
      }
      return person
    }
    // The player sees their own knees on the wall, and their hand when they hold it out.
    if place == .wall, walk == nil {
      var acts = [ActCue(act: "you.rest", time: now)]
      if let up = raised { acts.append(ActCue(act: flick.time > 0 ? "you.flick" : "you.open", time: flick.time > 0 ? flick.time : now, share: up)) }
      all.append(Person(id: "you", acts: acts, wears: ["hand", "sleeve", "lap"]))
    }
    return all
  }
  /// How far the player's hand has been lifted from their knee.
  private var raised: Float? {
    if let shown { return now - shown < 0.9 ? 1 - PierCue.ease(0, 0.9, now - shown) : nil }
    return showing ? PierCue.ease(0.9, 1.9, now - asks) : nil
  }
  /// When Elin asked to be shown.
  private var asks = 0.0

  /// Where the tin, its lid and what was in it are while she gets it out, and afterwards.
  private var spread: [String: simd_float4x4] {
    let files = AskingFiles.shared
    guard lead == .tin, place == .counter else { return [:] }
    var all: [String: simd_float4x4] = [:]
    let time = does("maj", "maj.tin") ? since("maj") : tipped ? 60 : -1
    guard time >= 0 else { return [:] }
    // Until she has them they stand under the counter, where nobody sees them.
    all["tin"] = time < 1.2 ? nil : files.hand("tin", in: "maj.tin", at: time)
    all["lid"] = time < 1.2 ? nil : time > 8.4 ? table.lidPlace(counter: files.counter) : files.hand("lid", in: "maj.tin", at: time)
    for (k, piece) in table.pieces.enumerated() {
      let lie = table.place(k, counter: files.counter), t = time - Self.falls - 0.11 * Double(k)
      guard t > 0 else { continue }
      // Out of the tin, and once more up from the tinplate.
      guard t < 0.7, let tin = files.hand("tin", in: "maj.tin", at: time - t) else {
        all[piece.name] = lie
        continue
      }
      let drop = Float(min(1, t / 0.17)), from = tin.columns.3
      let across = drop, down = drop * drop
      let hop = t > 0.17 ? 0.010 * abs(sin(Float(t - 0.17) * 15)) * exp(-Float(t - 0.17) * 9) : 0
      var place = simd_float4x4(simd_slerp(simd_quatf(tin), simd_quatf(lie), min(1, Float(t / 0.24))))
      place.columns.3 = .init(
        from.x + (lie.columns.3.x - from.x) * across, from.y + (lie.columns.3.y - from.y) * across,
        from.z + (lie.columns.3.z - from.z) * down + hop, 1)
      all[piece.name] = place
    }
    return all
  }
  /// When the first of them falls out of the tin.
  private static let falls = 5.9
  /// It all lies on the counter.
  private var tipped: Bool { stretch == .tin || track.knows("mindhooks") }

  private var moves: [String: simd_float4x4] {
    let files = AskingFiles.shared
    var all = Kiosk.later
    for one in [ClosingSequence.Thing.drawing, .cone] {
      all[one.rawValue] = given.contains(one) ? ClosingFiles.shared.hand(one, nil, stays: true) : nil
    }
    all["coins"] = nil
    if let stone, onStone {
      let time = does("elin", "elin.takes") ? since("elin") : -1
      all["phone"] = files.hand("phone", in: "elin.takes", at: time) ?? files.hand("phone", in: stone.act, at: now - stone.since) ?? files.between
    } else if lent == nil, let act = company["maj"]?.act, let own = files.grips("phone", in: act), own.from...own.to ~= since("maj") {
      all["phone"] = files.hand("phone", in: act, at: since("maj"))
    }
    all.merge(spread) { $1 }
    return all
  }
  /// The things that somebody has to ask for before they are drawn.
  private static let extras: Set<String> = ["phone", "tin", "lid", "float1", "float2", "float3", "cord", "spoon", "swivels"]
  var shot: PierShot {
    var shot = PierShot(clock: now)
    shot.view = view
    shot.people = people
    shot.hour = .grey
    shot.stir.bare = true
    shot.gone = Self.gone
    shot.moves = moves
    shot.props = Self.extras.filter { shot.moves[$0] != nil }.union(["barup", "tracks"])
    for one in ClosingSequence.Thing.allCases where shot.moves[one.rawValue] == nil { shot.gone.insert(one.rawValue) }
    shot.page = display
    return shot
  }
  /// What her phone shows, or Maj's while it goes from hand to hand.
  var display: PhonePage {
    if let call {
      let name = call.who == .sara ? "Sara" : "Johan"
      if let hung = call.hung, now - hung >= Self.hangs { return now - hung < 2.0 ? .ended(name) : .names }
      if now - call.since < Self.dialled { return .names }
      return .call(name, seconds: now < call.greeting ? nil : Int(now - call.greeting))
    }
    switch stretch {
    case .arrive: return .recents
    case .wall: return does("elin", "elin.shows") ? .thread : lead == .message && track.heard("kept") ? .message(step: 0, playing: false) : .recents
    case .message: return .message(step: Int(played * Double(PhonePage.steps)), playing: playsMessage)
    case .counter, .photos, .tin: return .album
    case .calls, .end: return over != nil && track.heard("theyllring") ? .thread : .names
    }
  }
  private var playsMessage: Bool { track.voices.contains { $0.name == "sara" || $0.name == "blind" } }

  // MARK: What the player hears

  var heard: [Voice] {
    guard stretch != .end, !undecided else { return track.voices }
    return track.voices + [Voice(name: "Shut", since: 0)]
  }
  func level(_ name: String) -> Float { 1 }
  func fading(_ name: String) -> Double { ["sara", "blind", "sarabox", "johanbox"].contains(name) ? 0.06 : name == "Path" ? 0.25 : 0.45 }
  /// The sentences of the message, as the transcript has them.
  var sentences: [String] {
    ["sara", "blind"].flatMap { name -> [String] in
      let words = track.script[name]?.text ?? "", cut = words.range(of: ". ")
      return cut.map { [String(words[..<$0.lowerBound]) + ".", String(words[$0.upperBound...])] } ?? [words]
    }
  }
  var caption: (speaker: String, text: String)? {
    func speaker(_ who: String) -> String { who == "you" ? "You" : who.capitalized }
    if let sentence, playsMessage { return ("Sara", sentences[sentence]) }
    if let line = track.line { return (speaker(line.line.who), line.line.text) }
    if let call, now >= call.since + Self.dialled + 0.5, now < call.greeting { return ("", "[It rings]") }
    if let last = track.finished, let line = track.script[last.name], hint == nil,
      now - last.since < 0.5 || (track.next ?? .infinity) - last.since < 0.8
    {
      return (speaker(line.who), line.text)
    }
    return nil
  }

  // MARK: What happens

  private mutating func assign(_ id: String, _ act: String, over blend: Double = 0.6) {
    company.assign(id, act, at: now, over: blend)
  }
  private func since(_ id: String) -> Double { now - (company[id]?.since ?? now) }
  private func does(_ id: String, _ act: String) -> Bool { company[id]?.act == act }

  private mutating func enter(_ next: AskingStretch, cut: Bool = false) {
    stretch = next
    began = now
    active = now
    opened = cut
    let first = cut ? 1.8 : 0.9
    switch next {
    case .arrive: if !undecided { track.play("Away", after: 0.3) }
    case .wall:
      assign("elin", "elin.beside", over: 1.0)
      track.say("tried", after: first)
      track.say("both", after: 0.5)
      track.say("atwork", after: 0.6)
      track.say("whatthey", after: 0.8)
      track.say("something", after: 1.5)
    case .counter:
      if lead == .rope { track.say("ropewhen", after: first) } else { track.say("lineask", after: first) }
      if lead == .rope { track.say("spring", after: 0.5) } else { track.say("allsummer", after: 0.5) }
      if lead == .rope { track.say("pictures", after: 0.8) }
    case .photos: open(.photos)
    case .tin: bend(true)
    case .calls: if left.isEmpty { track.say("whofirst", after: cut ? 1.8 : 1.4) }
    default: break
    }
  }
  /// The way between the wall and the hatch, round the corner of the kiosk.
  private static func way(from a: Place, to b: Place) -> [SIMD3<Float>] {
    let round = [(-2.86, -0.90), (-2.60, 0.90), (-1.60, 1.60)].map { Place.yard(Float($0.0), Float($0.1)) }
    return switch (a, b) {
    case (.corner, .wall): [Place.yard(-2.80, 0.40), Place.yard(-2.86, -1.00)]
    case (.wall, .counter): round
    case (.counter, .wall): round.reversed()
    default: []
    }
  }
  private mutating func go(to next: Place, then goal: AskingStretch, pace: Double = 1.2) {
    let points = [view.eye] + Self.way(from: place, to: next) + [next.eye]
    let whole = Stroll(points, since: now, lasts: 1).length
    walk = Stroll(points, since: now, lasts: max(1, Double(whole) / pace))
    self.goal = goal
    glance = nil
    if place == .wall { track.play("Rise") }
    place = next
  }
  /// While they walk, the player looks where the way leads, and at the end at what they came for. They can
  /// still look elsewhere, and the picture comes back slowly.
  private mutating func lead(_ stroll: Stroll, _ dt: Double) {
    let part = stroll.progress(now), eye = stroll.place(part)
    let rest = Double(1 - part) * Double(stroll.length)
    var ahead = stroll.place(min(1, part + 1.7 / max(1.7, stroll.length)))
    ahead.z = max(ahead.z - 0.24, eye.z - 0.5)
    let there = place.aim
    var wish = Gaze.from(eye, at: simd_distance(eye, ahead) > 0.3 ? ahead : there)
    // Whoever sits down turns towards the lake with the last step.
    let arrives = place == .wall ? PierCue.ease(1.5, 0.35, rest) : PierCue.ease(2.4, 0.7, rest)
    wish += Gaze.turn(wish, to: Gaze.from(eye, at: there)) * arrives
    let grip = Float(min(1, dt * (now - active < 1.2 ? 0.4 : 2.8)))
    let step = Gaze.turn(angle, to: wish) * grip * PierCue.ease(0, 0.8, now - stroll.since)
    angle += step * min(1, Float(3.0 * dt) / max(1e-6, simd_length(step)))
  }
  private mutating func bend(_ down: Bool) {
    guard leans?.down ?? false != down else { return }
    leans = (down, now)
    // The head comes down, and keeps its eyes on the middle of it.
    let far = Gaze.turn(angle, to: Gaze.from(down ? Self.close : place.eye, at: down ? lay : Self.maj))
    glance = Glance(turn: far, since: now, lasts: 1.5)
  }
  private mutating func tread(_ stroll: Stroll) {
    let time = now - stroll.since, lasts = 9 / 1.9
    guard stroll.length > 0.8, Int(time / lasts) != nine else { return }
    nine = Int(time / lasts)
    track.play("Path", after: Double(nine) * lasts - time)
  }
  private mutating func turn(to aim: SIMD3<Float>, in seconds: Double = 1.0) {
    let far = Gaze.turn(angle, to: Gaze.from(view.eye, at: aim))
    glance = Glance(turn: far, since: now, lasts: max(seconds, Double(simd_length(far)) / 2.0))
  }
  /// Whether somebody who stands or sits there could be seen, on any screen.
  private func sees(_ at: SIMD3<Float>) -> Bool {
    var shot = PierShot()
    shot.view = view
    return shot.sight(aspect: 2.4).sees(.init(at.x - 0.6, at.y - 0.6, 0.5), .init(at.x + 0.6, at.y + 0.6, 2.3))
  }

  mutating func advance(by dt: Double) {
    guard !undecided else { return }
    now += dt
    track.advance(to: now)
    if track.talking { spoken = now }
    if let glance {
      angle += glance.turned(now) - glance.turned(now - dt)
      if now - glance.since >= glance.lasts { self.glance = nil }
    }
    if let current = walk {
      tread(current)
      lead(current, dt)
      let rest = current.lasts - (now - current.since)
      if place == .wall, rest < 0.75, rest + dt >= 0.75 { track.play("Sit") }
      if place == .counter, rest < 2.0, does("maj", "maj.pack") { assign("maj", "maj.greets", over: 0.8) }
      if current.over(now) {
        walk = nil
        nine = -1
        active = now
        track.stop("Path")
        if let goal {
          self.goal = nil
          enter(goal)
        }
      }
    }
    flick.advance(by: dt)
    table.advance(by: Float(dt))
    listen()
    play()
    if let leaving, now - leaving > 1.9 {
      self.leaving = nil
      track.hush()
      return enter(.end)
    }
    guard walk == nil, leaving == nil else { return }
    switch stretch {
    case .arrive where idle > 26: act(.target(.wall))
    case .wall: sit()
    case .message: message()
    case .counter: counter()
    case .photos: photos()
    case .tin: tin(dt)
    case .calls: calls()
    default: break
    }
    if stretch == .photos || stretch == .tin || stretch == .counter { homeward() }
  }
  /// How long the scene has waited for the player. Whoever still looks around or listens is not hurried.
  private var idle: Double { now - max(began, active, spoken) }

  /// The others go on with what they do, wherever the player is.
  private mutating func play() {
    for (act, next, lasts) in [
      ("elin.lay", "elin.hears", 4.0), ("elin.stops", "elin.wonders", 2.5), ("elin.palm", "elin.open", 3.5), ("elin.try", "elin.hears", 4.5),
      ("elin.takes", "elin.beside", 2.5), ("elin.come", "elin.counter", 5.0), ("elin.dial", "elin.waits", 3.5), ("elin.hangsup", "elin.beside", 2.5),
      ("elin.over", "elin.asks", 4.0), ("maj.greets", "maj.leans", 3.0), ("maj.recalls", "maj.leans", 5.0), ("maj.phone", "maj.watches", 5.0),
      ("maj.tin", "maj.watches", 9.0), ("maj.takes", "maj.leans", 3.0), ("maj.bye", "maj.pack", 6.0),
    ] {
      let id = String(act.prefix { $0 != "." })
      if does(id, act), since(id) > lasts { assign(id, next) }
    }
    if does("elin", "elin.beside"), stone != nil { stone = nil }
    let afoot = Self.afoot.contains(company["elin"]?.act ?? "")
    // She gets up behind the player's back and comes after them, and sits down again before they are back.
    if place == .counter, !afoot, let walk {
      let start = Place.yard(-2.70, 1.10), done = Double(walk.progress(now))
      if done > 0.55, !sees(Self.elin), !sees(start) || done > 0.97 {
        company.assign("elin", "elin.come", at: now, cut: true)
        stone = nil
      }
    }
    if does("elin", "elin.leave"), since("elin") > 5, !sees(Self.elin) || since("elin") > 7 {
      company.assign("elin", "elin.beside", at: now, cut: true)
    }
  }

  // MARK: On the wall

  private mutating func sit() {
    guard track.heard("something"), !talking else { return }
    switch lead {
    case .message:
      track.say("kept", after: 0.9)
      if track.heard("kept"), !talking {
        lay("elin.lay")
        enter(.message)
      }
    case .rope:
      track.say("thatrope", after: 1.2)
      track.say("majmight", after: 0.7)
      if track.heard("majmight"), idle > 26 { act(.target(.maj)) }
    case .tin:
      track.say("onfriday", after: 1.0)
      guard track.heard("onfriday"), !talking else { return }
      if !track.knows("clearstuff") {
        if !does("elin", "elin.shows") {
          assign("elin", "elin.shows", over: 1.0)
          turn(to: Self.held, in: 1.2)
          active = now
        }
        if reading == nil, idle > 20 { act(.target(.screen)) }
        if reading != nil, now - turned > 14 { act(.close) }
      } else if track.heard("clearstuff"), idle > 26 { act(.target(.maj)) }
    default: break
    }
  }
  private mutating func lay(_ act: String) {
    assign("elin", act, over: 0.8)
    stone = (act, now)
    // It touches the stone when it no longer moves.
    track.play("Lay", after: letsGo(act) - 0.05)
    if place == .wall { turn(to: Self.phone, in: 1.6) }
  }
  static let phone: SIMD3<Float> = {
    let p = AskingFiles.shared.between.columns.3
    return .init(p.x, p.y, p.z)
  }()

  // MARK: Sara's message

  /// Follows the recording, and stops it where it should.
  private mutating func listen() {
    guard stretch == .message, let one = track.script["sara"]?.seconds, let two = track.script["blind"]?.seconds else { return }
    let whole = one + two
    if let voice = track.voices.last(where: { $0.name == "sara" }) { played = min(1, (now - voice.since) / whole) }
    if let voice = track.voices.last(where: { $0.name == "blind" }) { played = min(1, (one + now - voice.since) / whole) }
    if let sentence, now >= sentenceEnds {
      track.end("sara")
      track.end("blind")
      self.sentence = nil
      hears(sentence)
    }
  }
  /// The first time the message was heard to its end, or some of it once more.
  private var knowsRest: Bool { track.heard("blind") || !again.isEmpty || watched != nil && played == 1 }
  private mutating func message() {
    guard since("elin") > 0, !walking else { return }
    if !track.knows("sara"), watched == nil {
      if elapsed > 3, idle > 24 { act(.target(.phone)) }
      return
    }
    // Her finger is on the glass just as the first two sentences are over.
    if let voice = track.voices.last(where: { $0.name == "sara" }), sentence == nil, !track.knows("wherelook"),
      let line = track.script["sara"], now - voice.since > line.seconds - 0.55
    {
      assign("elin", "elin.stops", over: 0.5)
      track.play("Touch", after: 0.7)
      track.say("wherelook", after: 1.6)
      turn(to: Self.elin, in: 1.2)
    }
    if watched == nil {
      if track.heard("wherelook"), !talking, idle > 24 { act(.answer(.look(.hand))) }
      return
    }
    if does("elin", "elin.wonders") || does("elin", "elin.hears"), track.heard("soami") || track.heard("shouldhave"), !talking, again.isEmpty,
      !track.knows("showme")
    {
      assign("elin", "elin.palm", over: 0.7)
      active = now
    }
    if showing { return show() }
    if let shown {
      // She does it after them.
      if now - shown > 0.5, !track.knows("likethat") {
        assign("elin", "elin.try", over: 0.6)
        turn(to: Self.elin - .init(0, 0, 0.22), in: 1.1)
        track.say("likethat", after: 2.2)
        track.say("yeah", after: 0.4)
        active = now
      }
    }
    if track.sounds("landing", for: 0.05) { turn(to: Self.rope, in: 1.4) }
    if track.sounds("norope", for: 0.05) { turn(to: Self.elin, in: 1.2) }
    guard !talking, sentence == nil, reading == nil, glance == nil else {
      if reading == .transcript, now - turned > 40 { act(.close) }
      return
    }
    if track.heard("side") {
      if !does("elin", "elin.takes"), !does("elin", "elin.beside") {
        assign("elin", "elin.takes", over: 0.7)
        active = now
      }
      if does("elin", "elin.beside") { enter(.calls) }
      return
    }
    guard idle > 26 else { return }
    // Somebody has to begin.
    if !knowsRest { act(.answer(.rest)) } else if again.isEmpty { play(sentence: 1) } else { act(.answer(.ring)) }
  }
  private mutating func play(sentence k: Int) {
    let name = k < 2 ? "sara" : "blind"
    guard let line = track.script[name] else { return }
    let middle = line.sentences?.last ?? line.seconds / 2
    track.play("Touch")
    track.replay(name, from: k % 2 == 0 ? 0 : max(0, middle - 0.12))
    sentence = k
    sentenceEnds = now + (k % 2 == 0 ? middle - 0.06 : line.seconds - middle + 0.12)
    turn(to: Self.phone + .init(0.10, 0.10, 0.25), in: 1.0)
    active = now
  }
  /// What Elin makes of a sentence, the first time she hears it again.
  private mutating func hears(_ k: Int) {
    active = now
    let fresh = !again.contains(k)
    again.insert(k)
    turn(to: Self.elin, in: 1.0)
    guard fresh else { return }
    switch k {
    case 0, 1:
      guard !track.knows("showme") else { return }
      track.say("showme", after: 0.7)
      assign("elin", "elin.watch", over: 0.8)
      showing = true
      asks = now + 1.2
    case 2: track.say("neither1", after: 0.9)
    default: track.say("atme", after: 1.1)
    }
  }
  /// The player's hand is up. Elin watches it.
  private mutating func show() {
    if let last = track.finished, last.name == "showme", now - last.since < 0.05 { turn(to: Self.palm, in: 1.0) }
    if flick.going, !track.knows("likethat"), shown == nil, flick.done {
      showing = false
      shown = now
    }
    if !flick.going, track.heard("showme"), !talking, idle > 18 { act(.target(.palm)) }
  }

  // MARK: At the hatch

  private mutating func counter() {
    if lead == .rope {
      if track.sounds("spring", for: 0.05) { assign("maj", "maj.recalls", over: 0.7) }
      if track.sounds("pictures", for: 0.05), does("maj", "maj.recalls") { assign("maj", "maj.leans", over: 0.8) }
      if track.heard("pictures"), track.speaking < 1.6, !track.knows("havealook") {
        assign("maj", "maj.phone", over: 0.7)
        track.play("Pocket", after: 0.3)
        track.say(["havealook"], at: now + 3.4)
        assign("elin", does("elin", "elin.come") ? "elin.come" : "elin.peer", over: 1.0)
      }
      if track.knows("havealook"), does("maj", "maj.phone") && since("maj") > 4.6 || does("maj", "maj.watches") {
        lent = now
        enter(.photos)
      }
    } else {
      if track.heard("allsummer"), track.speaking < 2.4, !track.knows("mindhooks") {
        assign("maj", "maj.tin", over: 0.7)
        track.play("Rummage")
        turn(to: Self.maj - .init(0, 0, 0.35), in: 1.6)
        track.say(["mindhooks"], at: now + 8.3)
      }
      if does("maj", "maj.tin"), since("maj") > 4.6, since("maj") < 4.65 { turn(to: lay, in: 1.4) }
      if track.heard("mindhooks"), !talking { enter(.tin) }
      if does("elin", "elin.counter"), track.heard("mindhooks") { assign("elin", "elin.peer", over: 1.0) }
    }
  }
  /// The middle of what lies on the counter.
  private var lay: SIMD3<Float> {
    let p = Kiosk.world(table.lid.x, table.lid.y)
    return .init(p.x, p.y, AskingFiles.shared.counter)
  }

  // MARK: Maj's pictures

  static let pictures = [("Ladder", "Sunday 14 June, 19:38"), ("Board", "Sunday 14 June, 19:40"), ("Knot", "Sunday 14 June, 19:41")]
  private mutating func photos() {
    guard reading == .photos else { return }
    if elapsed > 1.2, photo < 2, seen.insert(photo).inserted { track.say(photo == 0 ? "ladderpic" : "boardpic", after: 0.3) }
    guard !talking else { return }
    if track.heard("neither2") {
      // A moment more to look at it.
      if now - (track.finished?.since ?? now) > 3.2, idle > 3.2 { act(.close) }
      return
    }
    guard idle > 20 else { return }
    if photo < 2 { act(.photo(photo + 1)) } else if !enlarged { act(.enlarge(true)) } else if !dated { act(.date) }
  }

  // MARK: What was in the tin

  private mutating func tin(_ dt: Double) {
    if table.glints { lit += dt } else { lit = 0 }
    if table.clear, lit > 0.45, !track.knows("there") {
      track.say("there", after: 0.05)
      active = now
    }
    if track.heard("there"), !table.glints, !track.knows("gone") {
      track.say("gone", after: 0.5)
      track.say("whencut", after: 1.2)
      track.say("couldntsay", after: 0.6)
      track.say("otherside", after: 1.0)
      track.say("wherexactly", after: 1.6)
      active = now
    }
    if track.sounds("whencut", for: 0.05) { bend(false) }
    if track.sounds("otherside", for: 0.05) {
      turn(to: Self.beside, in: 1.3)
      assign("elin", "elin.counter", over: 1.0)
      assign("maj", "maj.leans", over: 0.9)
      table.letGo()
      grip = nil
      if table.tilt > 0 {
        table.lift(to: 0)
        track.play("Lid", after: 0.3)
      }
    }
    guard !talking, !table.busy, grip == nil else { return }
    if track.heard("wherexactly") {
      if idle > 14 { act(.answer(.back)) }
      return
    }
    guard idle > (table.clear ? 16 : 24) else { return }
    if let k = table.over.first {
      act(.target(.piece(k)))
      active = now - 21
    } else if !track.knows("there") {
      raise(to: 0.5 * (Tabletop.bright.lowerBound + Tabletop.bright.upperBound))
    } else if track.heard("there"), !track.knows("gone") {
      raise(to: Tabletop.most)
    }
  }
  private mutating func raise(to angle: Float) {
    table.lift(to: angle)
    track.play("Lid")
    active = now
  }

  // MARK: Back again

  private mutating func homeward() {
    guard reading == nil else { return }
    if stretch == .photos, track.heard("neither2") {
      if lent != nil, since("maj") > 0 {
        lent = nil
        assign("maj", "maj.takes", over: 0.7)
        assign("elin", "elin.counter", over: 1.0)
        track.play("Pocket", after: 1.4)
        turn(to: Self.maj, in: 1.0)
        active = now
      }
      if !track.knows("askjohan"), now - active > 2.4 {
        track.say("askjohan", after: 0.1)
        turn(to: Self.beside, in: 1.3)
      }
      if track.heard("askjohan"), !talking, idle > 0.8, !track.knows("hello") { sayGoodbye() }
    }
    guard track.heard("hello"), !talking else { return }
    // They follow when she has had the time to sit down.
    if does("elin", "elin.beside"), since("elin") > 0.6 { go(to: .wall, then: .calls) }
  }

  /// Elin goes ahead, while Maj says a last thing to the player.
  private mutating func sayGoodbye() {
    track.say("hello", after: 0.9)
    assign("maj", "maj.bye", over: 0.8)
    assign("elin", "elin.leave", over: 0.8)
    turn(to: Self.maj, in: 1.0)
  }

  // MARK: The two calls

  static func name(_ who: Swimmer) -> String { who == .sara ? "Sara" : "Johan" }
  private mutating func ring(_ who: Swimmer) {
    if first == nil { first = who }
    let box = who == .sara ? "sarabox" : "johanbox"
    let greeting = now + Self.dialled + 0.5 + Self.ringing
    let tone = greeting + (track.script[box]?.seconds ?? 5) + 0.35
    call = Call(who: who, since: now, greeting: greeting, tone: tone, words: who == asked ? nil : .plain)
    assign("elin", "elin.dial", over: 0.7)
    track.play("Touch", after: Self.dialled)
    track.play("Ringing", after: Self.dialled + 0.5)
    track.say([box], at: greeting)
    track.play("Beep", after: tone - now)
    turn(to: Self.elin - .init(0.10, 0.06, 0.30), in: 1.3)
    active = now
  }
  /// What she says when the tone has gone.
  private func words(_ call: Call) -> String {
    guard call.words == .question else { return call.who == .sara ? "plainsara" : "plainjohan" }
    return lead == .message ? "askside" : lead == .rope ? "askrope" : softened ? "askwhy" : "askwhere"
  }
  private mutating func calls() {
    if var one = call {
      if one.words == nil, now > one.tone + 0.6 + Self.patience { one.words = .plain }
      if one.said == nil, one.words != nil, now > one.tone + 0.75 {
        one.said = track.say(words(one), after: 0.1)
        assign("elin", "elin.speaks", over: 0.7)
        turn(to: Self.elin - .init(0.04, 0.02, 0.10), in: 1.5)
      }
      if let said = one.said, one.hung == nil, let line = track.script[words(one)], now > said + line.seconds + 0.6 {
        one.hung = now
        assign("elin", "elin.hangsup", over: 0.5)
        track.play("Over", after: Self.hangs)
        left[one.who] = one.words
      }
      call = one
      if let hung = one.hung, now - hung > 2.7 {
        call = nil
        active = now
      }
      return
    }
    if left.count == 2 {
      if over == nil {
        over = now
        assign("elin", "elin.after", over: 1.2)
        turn(to: .init(-9.6, 6, 1.0), in: 2.0)
      }
      guard let over else { return }
      if now - over > 3.6 { track.say("theyllring", after: 0) }
      if track.heard("theyllring"), !talking, stone == nil, now - (track.finished?.since ?? now) > 2.2 {
        lay("elin.over")
        track.say(["friday"], at: now + 3.6)
      }
      if does("elin", "elin.over"), since("elin") > 2.9, since("elin") < 2.95 { turn(to: Self.elin, in: 1.2) }
      if track.heard("friday"), !talking, idle > 1.6, now - (track.finished?.since ?? now) > 1.5 { leaving = now }
      return
    }
    guard !talking, track.heard("whofirst") || !left.isEmpty, idle > 24 else { return }
    act(.answer(.first(left.isEmpty ? asked : left[.sara] == nil ? .sara : .johan)))
  }

  // MARK: What the player can do

  /// What can be touched now.
  var targets: [Target] {
    guard walk == nil, leaving == nil, !talking, reading == nil, veil < 0.6 else { return [] }
    switch stretch {
    case .arrive where elapsed > 2.8: return [Target(mark: .wall, place: Kiosk.world(-3.36, -1.0, 0.62), title: "Sit with her")]
    case .wall:
      if does("elin", "elin.shows"), since("elin") > 1.0, !track.knows("clearstuff") {
        return [Target(mark: .screen, place: Self.held, title: "Read it")]
      }
      if track.heard("majmight") || track.heard("clearstuff") { return [Target(mark: .maj, place: Self.maj, title: "Ask Maj")] }
      return []
    case .message:
      if !track.knows("sara"), watched == nil, elapsed > 2.2 { return [Target(mark: .phone, place: Self.phone, title: "Play Sara’s message")] }
      if showing, track.heard("showme"), !flick.going, glance == nil, now - asks > 1.6 { return [Target(mark: .palm, place: Self.palm, title: "Show her")] }
      return []
    case .tin where !table.busy && !track.knows("gone"):
      if let k = table.over.first {
        let p = table.place(k, counter: AskingFiles.shared.counter).columns.3
        return [Target(mark: .piece(k), place: .init(p.x, p.y, p.z + 0.012), title: "Slide it off the lid")]
      }
      let p = table.lidPlace(counter: AskingFiles.shared.counter) * SIMD4(0, 0, 0.006, 1)
      return [Target(mark: .lid, place: .init(p.x, p.y, p.z), title: "Tilt the lid")]
    default: return []
    }
  }
  /// The player says it, or decides it.
  var options: [(answer: Answer, title: String)] {
    if undecided { return Lead.allCases.map { (.lead($0), $0.title) } }
    guard walk == nil, leaving == nil, reading == nil, veil < 0.6 else { return [] }
    if let call { return call.words == nil && now > call.greeting + 0.8 ? [(.leave(.question), "Leave the question"), (.leave(.plain), "Just ask them to ring")] : [] }
    guard !talking else { return [] }
    switch stretch {
    case .message:
      if watched == nil { return track.heard("wherelook") ? [(.look(.hand), "Your hand"), (.look(.tomas), "Tomas")] : [] }
      guard sentence == nil, !showing, shown == nil || track.heard("yeah"), !track.knows("side"), !does("elin", "elin.palm") && !does("elin", "elin.try"), !does("elin", "elin.wonders") else { return [] }
      var all: [(Answer, String)] = knowsRest ? [] : [(.rest, "Play the rest")]
      all.append((.transcript, knowsRest ? "Hear it again" : "Transcript"))
      if alone, !landing, knowsRest { all.append((.landing, "The rope by the landing")) }
      if !again.isEmpty { all.append((.ring, "Ring them")) }
      return all
    case .tin where track.heard("wherexactly") && !track.knows("hello"):
      return (softened || track.knows("onlyasked") ? [] : [(.heOnlyAsked, "He only asked")]) + [(.back, "Let’s go back")]
    case .calls where call == nil && over == nil && (track.heard("whofirst") || !left.isEmpty):
      return Swimmer.allCases.filter { left[$0] == nil }.map { (.first($0), left.isEmpty ? Self.name($0) : "Try \(Self.name($0))") }
    default: return []
    }
  }
  /// What to do, in a few words.
  var hint: String? {
    if undecided { return nil }
    guard walk == nil, leaving == nil, !talking, reading == nil, veil < 0.6 else { return nil }
    switch stretch {
    case .wall where !targets.isEmpty:
      return does("elin", "elin.shows") ? nil : lead == .rope ? "Ask Maj about the rope." : "Ask Maj about fishing line."
    case .message where showing && !targets.isEmpty: return "Swipe outwards across your hand."
    case .tin where !targets.isEmpty:
      if !table.clear { return "Slide the things off the lid." }
      return track.heard("there") ? "Tilt it a little further." : "Draw the lid up into the light."
    default: return nil
    }
  }

  /// Where a finger takes hold.
  func grasp(_ point: SIMD2<Float>, aspect: Float) -> Grip? {
    guard walk == nil, leaving == nil, reading == nil else { return nil }
    var shot = PierShot()
    shot.view = view
    let sight = shot.sight(aspect: aspect)
    if stretch == .message, showing, !flick.going, let at = sight.point(Self.palm) {
      return simd_length((point - at) * SIMD2(aspect, 1)) < 0.62 ? .palm : nil
    }
    guard stretch == .tin, !track.knows("gone"), let p = sight.ground(at: point, height: AskingFiles.shared.counter + 0.008) else { return nil }
    let at = Tabletop.yard(p)
    if let k = table.piece(at: at) { return .piece(k) }
    if table.lid(at: at) { return .lid }
    // Lifted, it is higher up in the picture than where it lay.
    let edge = table.lidPlace(counter: AskingFiles.shared.counter) * SIMD4(0, 0, 0.02, 1)
    if table.clear, let q = sight.point(.init(edge.x, edge.y, edge.z)), simd_length((point - q) * SIMD2(aspect, 1)) < 0.30 { return .lid }
    return nil
  }

  mutating func act(_ choice: AskingChoice) {
    guard leaving == nil, stretch != .end else { return }
    switch choice {
    case .look(let delta):
      // A swipe that comes before the player's own hand is in view does not turn them away from it.
      guard !undecided, !(showing && glance != nil) else { return }
      active = now
      glance = nil
      angle += delta
    case .touch(let point, let aspect):
      active = now
      var shot = PierShot()
      shot.view = view
      let sight = shot.sight(aspect: aspect)
      if stretch == .tin, case .piece(let k) = grasp(point, aspect: aspect), !talking || table.clear { return touch(.piece(k)) }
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
    case .grab(let point, let aspect):
      active = now
      glance = nil
      grip = grasp(point, aspect: aspect)
      if case .piece(let k) = grip, let p = counterTop(point, aspect) {
        table.take(k, at: p)
        slides(k)
      }
      if grip == .lid { track.play("Lid") }
    case .pull(let from, let to, let aspect):
      active = now
      switch grip {
      case .piece: if let p = counterTop(to, aspect) { table.slide(to: p) }
      case .lid: table.lift((to.y - from.y) / 2)
      case .palm:
        let before = flick.going
        flick.draw((to.x - from.x) * aspect / 2)
        if flick.going, !before { track.play("Flick") }
      case nil: break
      }
    case .release:
      active = now
      let before = flick.going
      flick.release()
      if flick.going, !before { track.play("Flick") }
      table.letGo()
      grip = nil
    case .close where reading != nil:
      active = now
      close()
    case .sentence(let k) where reading == .transcript && (0..<4).contains(k):
      close()
      play(sentence: k)
    case .photo(let k) where reading == .photos && Self.pictures.indices.contains(k) && k != photo:
      active = now
      (photo, enlarged) = (k, false)
    case .enlarge(let on) where reading == .photos && photo == 2:
      active = now
      enlarged = on
    case .date where reading == .photos && photo == 2 && !dated:
      active = now
      dated = true
      track.say("june", after: 0.8)
      track.say("comingapart", after: 0.7)
      track.say("seeend", after: 1.0)
      track.say("cantsee", after: 1.6)
      track.say("neither2", after: 0.8)
    default: break
    }
  }
  private func counterTop(_ point: SIMD2<Float>, _ aspect: Float) -> SIMD2<Float>? {
    var shot = PierShot()
    shot.view = view
    return shot.sight(aspect: aspect).ground(at: point, height: AskingFiles.shared.counter + 0.008).map(Tabletop.yard)
  }
  private mutating func slides(_ k: Int) {
    let name = table.pieces[k].name
    track.play(name == "cord" || name == "swivels" ? "Tangle" : "Slide\(1 + k % 3)")
  }
  private mutating func open(_ page: Page) {
    (reading, closing, turned) = (page, nil, now)
    active = now
  }
  private mutating func close() {
    (closing, reading, turned) = (reading, nil, now)
    if closing == .thread {
      track.say("clearstuff", after: 0.8)
      assign("elin", "elin.beside", over: 1.0)
      turn(to: Self.elin, in: 1.0)
    }
    if closing == .photos, !track.heard("neither2") {
      // Nobody hands it back before they have found what they came for.
      open(.photos)
    }
  }
  private mutating func touch(_ mark: Mark) {
    track.forget()
    switch mark {
    case .wall: go(to: .wall, then: .wall, pace: 1.05)
    case .phone:
      track.play("Touch")
      track.say("sara", after: 0.45)
    case .screen: open(.thread)
    case .maj: go(to: .counter, then: .counter)
    case .palm:
      if !flick.going { track.play("Flick", after: 0.45) }
      flick.go()
    case .piece(let k):
      table.push(k)
      slides(k)
    case .lid: raise(to: track.heard("there") ? Tabletop.most : 0.5 * (Tabletop.bright.lowerBound + Tabletop.bright.upperBound))
    }
  }
  private mutating func say(_ answer: Answer) {
    track.forget()
    switch answer {
    case .lead(let one):
      lead = one
      enter(.arrive, cut: true)
    case .look(let at):
      watched = at
      if at == .hand {
        track.say("yourhand", after: 0.1)
        track.say("soami", after: 0.6)
      } else {
        track.say("attomas", after: 0.1)
        track.say("shouldhave", after: 0.9)
      }
    case .rest:
      track.play("Touch")
      track.say("blind", after: 0.45)
      turn(to: Self.phone + .init(0.10, 0.10, 0.25), in: 1.0)
    case .transcript: open(.transcript)
    case .landing:
      landing = true
      track.say("landing", after: 0.1)
      track.say("howfar", after: 0.8)
      track.say("rightby", after: 0.4)
      track.say("norope", after: 1.2)
    case .ring: track.say("side", after: 0.6)
    case .heOnlyAsked:
      softened = true
      track.say("onlyasked", after: 0.1)
      track.say("whyask", after: 0.9)
    case .back: sayGoodbye()
    case .first(let who): ring(who)
    case .leave(let words): call?.words = words
    }
  }
}

extension AskingSequence.Lead {
  var title: String {
    switch self {
    case .message: "Elin rang them"
    case .rope: "We found the rope together"
    case .tin: "We went straight to Maj"
    }
  }
}

extension AskingSequence {
  /// What somebody who knows the scene would do now. The desktop tour, the measurement on the phone and the
  /// tests all find their way with it.
  var suggestion: AskingChoice? {
    if undecided { return .answer(.lead(.message)) }
    switch reading {
    case .thread: return now - turned > 5 ? .close : nil
    case .transcript: return now - turned > 3.5 ? .sentence([1, 2, 3].first { !again.contains($0) } ?? 0) : nil
    case .photos:
      guard !talking, idle > 2.2, elapsed > 1.6 else { return nil }
      return photo < 2 ? .photo(photo + 1) : !enlarged ? .enlarge(true) : !dated ? .date : nil
    case nil: break
    }
    guard glance == nil, walk == nil else { return nil }
    if call != nil { return options.isEmpty ? nil : .answer(.leave(.question)) }
    guard !talking, idle > 1.6 else { return nil }
    if stretch == .message, watched != nil, !options.isEmpty {
      if !knowsRest { return .answer(.rest) }
      if options.contains(where: { $0.answer == .landing }), !again.isEmpty { return .answer(.landing) }
      return .answer(again.isSuperset(of: [1, 2, 3]) ? .ring : .transcript)
    }
    if let first = options.first { return .answer(first.answer) }
    return targets.first.map { .target($0.mark) }
  }
  /// The other way through: as little as possible, the plain words, and Johan first.
  var shortcut: AskingChoice? {
    guard !undecided, reading == nil, glance == nil, walk == nil else { return suggestion }
    if call != nil { return options.isEmpty ? nil : .answer(.leave(.plain)) }
    guard !talking, idle > 1.6 else { return nil }
    if stretch == .message, watched != nil, !options.isEmpty { return again.isEmpty ? .answer(.transcript) : .answer(.ring) }
    if stretch == .message, options.contains(where: { $0.answer == .look(.tomas) }) { return .answer(.look(.tomas)) }
    if let last = options.last, stretch == .tin || stretch == .calls { return .answer(last.answer) }
    return suggestion
  }
}
