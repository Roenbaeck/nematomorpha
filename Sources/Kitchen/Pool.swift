import Foundation

/// Monday has its own bookmark. In particular a measurement is a fact about
/// the building. Neither the photograph nor a visit to reception places a person.
struct PoolProgress: Codable, Equatable {
  enum Step: String, Codable, CaseIterable {
    case stop, texts, doors, still, closer, machine, pocket, drink, change, question
    case window, photograph, ladder, matched, desk, outside, reply, end
  }
  enum Window: String, Codable, CaseIterable {
    case near, far
    var opposite: Self { self == .near ? .far : .near }
    var reading: String { self == .near ? "1,10 m" : "2,10 m" }
    var line: String { self == .near ? "shallow" : "deep" }
  }
  enum Coffee: String, Codable { case ten, cup }
  enum Answer: String, Codable { case belt, think }

  static let key = "lovvik-gallery-1"
  var step = Step.stop
  var window = Window.near
  var seen: Set<Window> = []
  var wiped: Set<Window> = []
  var missed: Set<Window> = []
  var compared = false
  var coffee: Coffee?
  var asked = false
  var answer: Answer?

  static func load(from store: UserDefaults) -> Self? {
    guard let data = store.data(forKey: key) else { return nil }
    return try? JSONDecoder().decode(Self.self, from: data)
  }

  static func start(_ entry: SceneEntry, store: UserDefaults) -> Self {
    if entry == .resumed, let saved = load(from: store), saved.step != .end { return saved }
    return Self()
  }

  func save(to store: UserDefaults) {
    store.set(try? JSONEncoder().encode(self), forKey: Self.key)
  }
}

enum PoolChoice: Equatable {
  case phone, approach, compare, lower, enter, closer, call, turn, talk
  case pocket, coin, offer, ask, walk, read, wipe, photo, point, desk, leave
  case answer(PoolProgress.Answer)
}

struct PoolSequence: Drama {
  typealias Step = PoolProgress.Step
  typealias Window = PoolProgress.Window
  static let loops: Set<String> = ["Street", "Hall"]
  static let sounds = ["Street", "Hall", "Bus", "Walk", "Step", "Doors", "Turn", "Wipe",
                       "Zip", "Coin", "Sip", "Queue", "In", "Cloth"]
  static func file(_ key: String) -> String {
    switch key {
    case "In": return "Depth/In"
    case "Cloth": return "Evening/Cloth"
    default: return "Pool/" + key
    }
  }

  private(set) var progress: PoolProgress
  private(set) var track: Soundtrack
  private(set) var comparing = false
  private(set) var called = false
  private(set) var spokenAt: Double?
  var speakingToElin: Bool { spokenAt != nil }
  private(set) var began = 0.0
  private(set) var wipedAt: Double?
  private(set) var walkedAt: Double?
  private(set) var fromFar = false
  private(set) var entered = 0.0
  private(set) var lastRead: Double?
  private(set) var leaving = 0.0

  init(script: [String: Line], from bookmark: PoolProgress = .init()) {
    progress = bookmark
    track = Soundtrack(script: script, loops: Self.loops, longest: 9)
    if street { track.play("Street") }
    else if !finished { track.play("Hall") }
    arrive(step, resuming: true)
    track.advance(to: 0)
  }

  var step: Step { progress.step }
  var now: Double { track.now }
  var elapsed: Double { now - began }
  var mark: Double { Double(Step.allCases.firstIndex(of: step) ?? 0) }
  var finished: Bool { step == .end }
  var street: Bool { [.stop, .texts, .doors].contains(step) }
  var window: Window { progress.window }
  var seen: Bool { progress.seen.contains(window) }
  var both: Bool { progress.seen.count == 2 }
  var walking: Bool { walkedAt.map { now - $0 < 3.92 } ?? false }
  var wiping: Bool { wipedAt.map { now - $0 < 1.6 } ?? false }
  var ready: Bool { !track.talking && !walking && !wiping }
  var heard: [Voice] { track.voices }
  var canTurn: Bool { step == .closer && elapsed > 4.65 && ready }
  var numberAvailable: Bool { step == .window && ready && !seen && elapsed > 1 }
  var inView: Double { now - (walkedAt.map { $0 + 3.92 } ?? began) }

  func level(_ name: String) -> Float {
    switch name {
    case "Hall":
      switch step {
      case .still: return min(1, Float(elapsed * 1.2))
      case .window, .ladder, .closer: return 0.96
      case .outside, .reply: return 0.38
      default: return 0.58
      }
    case "Cloth", "In": return 0.52
    case "here": return 0.67
    default: return 1
    }
  }

  private mutating func arrive(_ next: Step, resuming: Bool = false) {
    progress.step = next
    began = now
    walkedAt = nil
    wipedAt = nil
    switch next {
    case .stop: track.play("Bus"); track.play("In", after: 2.45)
    case .texts: track.play("Cloth")
    case .doors: if !resuming { track.play("Step") }
    case .still:
      if !resuming {
        track.stop("Street")
        track.stop("Bus")
        track.play("Doors")
        track.play("Hall")
      }
    case .closer:
      track.play("Step")
      track.play("Turn", after: 1.13)
    case .machine:
      track.play("Step")
    case .pocket: track.play("Zip"); track.say("found")
    case .drink:
      track.say("offer", after: 0.13)
      track.play("Cloth", after: 1.16)
      track.play("Sip", after: 2.35)
      track.say("sugar", after: 2.16)
    case .change: track.play("Coin"); track.say("thanks", after: 1.48)
    case .question:
      track.say("find")
      track.say("site", after: 0.64)
      track.say("six", after: 0.44)
      track.say("tiles", after: 1.22)
    case .window:
      entered = now
      if !resuming { track.play("Step") }
      if window == .far { track.play("Turn", after: 1.5) }
    case .photograph: track.play("Cloth")
    case .ladder:
      track.play("Cloth")
      track.say("rail")
    case .matched:
      track.say("taken", after: 0.57)
      track.say("saturday", after: 0.45)
      track.say("paper", after: 1.46)
    case .desk:
      track.play("Step")
      track.play("Queue", after: 0.6)
      track.say("ask", after: 1.54)
      track.say("desk", after: 1.57)
      track.say("sorry", after: 0.3)
    case .outside:
      track.play("Step")
      track.say("tell", after: 2.42)
      track.say("what", after: 0.77)
      track.say("dunno", after: 1.2)
      track.say("nobody", after: 0.7)
    case .reply:
      let belt = progress.answer == .belt
      track.say(belt ? "belt" : "think", after: 0.32)
      track.say(belt ? "ages" : "good", after: 1.25)
      leaving = now + track.speaking + 2.1
      track.play("Doors", after: track.speaking + 1.63)
    case .end: track.hush()
    }
  }

  mutating func advance(by seconds: Double) {
    guard !finished else { return }
    // A very quick player may already be reading the messages as the bus leaves.
    track.advance(to: now + seconds)
    switch step {
    case .window:
      if numberAvailable, !progress.wiped.contains(window),
         inView > (progress.missed.contains(window) ? 3.4 : 9) { act(.wipe) }
    case .desk: if ready && elapsed > 2 { arrive(.outside) }
    case .reply: if now > leaving + 2.27 { arrive(.end) }
    default: break
    }
  }

  mutating func act(_ choice: PoolChoice) {
    guard ready else { return }
    if comparing {
      if choice == .lower { comparing = false; track.play("Cloth") }
      return
    }
    switch (step, choice) {
    case (.stop, .phone):
      track.stop("In")
      arrive(.texts)
    case (.texts, .approach):
      if elapsed > 0.9 { arrive(.doors) }
    case (.doors, .compare):
      progress.compared = true
      comparing = true
      track.play("Cloth")
    case (.doors, .enter): arrive(.still)
    case (.still, .closer) where elapsed > 1.4: arrive(.closer)
    case (.closer, .call) where canTurn:
      called = true
      // Soundtrack.say intentionally only plays a given line once. Calls can recur.
      track.play("where")
      track.play("here", after: (track.script["where"]?.seconds ?? 1.5) + 0.32)
    case (.closer, .turn) where canTurn: arrive(.machine)
    case (.machine, .talk) where !speakingToElin:
      spokenAt = now
      track.say("ten", after: 0.47)
    case (.machine, .pocket) where speakingToElin: arrive(.pocket)
    case (.machine, .offer) where speakingToElin:
      progress.coffee = .cup
      arrive(.drink)
    case (.pocket, .coin):
      progress.coffee = .ten
      arrive(.change)
    case (.drink, .ask), (.change, .ask): arrive(.question)
    case (.question, .walk): arrive(.window)
    case (.window, .walk), (.ladder, .walk):
      if !seen { progress.missed.insert(window) }
      fromFar = window == .far
      progress.window = window.opposite
      walkedAt = now
      entered = now + 3.92
      wipedAt = nil
      lastRead = nil
      track.play("Walk")
      if window == .far { track.play("Turn", after: 5.26) }
    case (.window, .wipe) where numberAvailable:
      guard progress.wiped.insert(window).inserted else { return }
      wipedAt = now
      track.play("Wipe")
      track.say("fog", after: 0.58)
    case (.window, .read) where seen:
      track.play(window.line, after: 0.18)
    case (.window, .read) where numberAvailable:
      progress.missed.remove(window)
      progress.seen.insert(window)
      lastRead = now
      track.say(window.line, after: 0.31)
      track.say(both ? "photo" : "other", after: 1.06)
    case (.window, .photo) where both: arrive(.photograph)
    case (.photograph, .point): arrive(.ladder)
    case (.ladder, .photo): arrive(.photograph)
    case (.ladder, .point) where window == .near: arrive(.matched)
    case (.matched, .desk):
      progress.asked = true
      arrive(.desk)
    case (.matched, .leave): arrive(.outside)
    case (.outside, .answer(let reply)):
      progress.answer = reply
      arrive(.reply)
    default: break
    }
  }
}
