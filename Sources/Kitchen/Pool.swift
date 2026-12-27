import Foundation
import simd

/// The witness places the discovery at a wall. Where the woman went under stays unknown.
struct PoolProgress: Codable, Equatable {
  enum Step: String, Codable, CaseIterable {
    case stop, texts, doors, still, closer, machine, pocket, drink, change, question
    case interview, heard, window, following, destination, matched, desk, outside, memory, reply, end
  }
  enum Window: String, Codable, CaseIterable {
    case near, far
    var opposite: Self { self == .near ? .far : .near }
    var reading: String { self == .near ? "1,10 m" : "2,10 m" }
    var line: String { self == .near ? "shallow" : "deep" }
  }
  enum Coffee: String, Codable { case ten, cup }
  enum Answer: String, Codable { case belt, think }

  static let key = "lovvik-gallery-2"
  var step = Step.stop
  var window = Window.near
  var seen: Set<Window> = []
  var wiped: Set<Window> = []
  var foundBlocks = false
  var compared = false
  var coffee: Coffee?
  var asked = false
  var answer: Answer?

  static func load(from store: UserDefaults) -> Self? {
    if let data = store.data(forKey: key) { return try? JSONDecoder().decode(Self.self, from: data) }
    // A save from the photograph puzzle has no account to follow. Pick up
    // over coffee so those players also hear it, keeping their earlier choices.
    guard let data = store.data(forKey: "lovvik-gallery-1"),
          var old = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
          let step = old["step"] as? String else { return nil }
    old["foundBlocks"] = false
    if ["window", "photograph", "ladder", "matched", "desk", "outside", "memory", "reply"].contains(step) {
      old["step"] = "question"
      old["window"] = "near"
      old["seen"] = []
      old["wiped"] = []
      old["asked"] = false
      old["answer"] = nil
    }
    return try? JSONDecoder().decode(Self.self, from: JSONSerialization.data(withJSONObject: old))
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
  case pocket, coin, offer, ask, play, walk, read, wipe, blocks, follow, desk, leave, tomas
  case answer(PoolProgress.Answer)
  /// Turns her head by so much to the right and up, in radians. `rest` lifts the finger.
  case look(SIMD2<Float>), rest
  /// A tap beside everything. It goes on with a story that has been interrupted.
  case touch
}

struct PoolSequence: Drama {
  typealias Step = PoolProgress.Step
  typealias Window = PoolProgress.Window
  // A single schedule drives the speaker, captions, transcript and playhead.
  static let interview: [(key: String, gap: Double)] = [
    ("report", 0.18), ("backstroke", 0.49), ("length", 0.21), ("shoulder", 0.23),
    ("apology", 1.16), ("twice", 0.72)
  ]
  static let crossing = 22.8
  static let pushOff = 1.12
  static let loops: Set<String> = ["Street", "Hall"]
  static let sounds = ["Street", "Hall", "Bus", "Walk", "Step", "Doors", "Turn", "Crawl", "Return", "Wipe",
                       "Zip", "Coin", "Sip", "Queue", "In", "Cloth"]
  static func file(_ key: String) -> String {
    switch key {
    case "In": return "Depth/In"
    case "Cloth": return "Evening/Cloth"
    default: return "Pool/" + key
    }
  }

  let recordingLength: Double
  let waveform: [Float]
  private(set) var progress: PoolProgress
  private(set) var track: Soundtrack
  private(set) var comparing = false
  private(set) var called = false
  private(set) var spokenAt: Double?
  var speakingToElin: Bool { spokenAt != nil }
  private(set) var began = 0.0
  private(set) var wipedAt: Double?
  private(set) var walkedAt: Double?
  private(set) var playback: Double?
  private(set) var entered = 0.0
  /// When the window being walked away from was reached.
  private(set) var enteredBefore = 0.0
  private(set) var lastRead: Double?
  private(set) var leaving = 0.0
  /// Where the player wants to look, counted from where the story looks: to the right and up, in radians.
  private(set) var aim = SIMD2<Float>.zero
  /// Where she looks. Her head follows a little later.
  private(set) var gaze = SIMD2<Float>.zero
  /// The view that `aim` and `gaze` belong to. A new place begins with a fresh look.
  private(set) var facing = PoolShot.Plate.stop
  private var turning = false
  private(set) var turnedAt: Double?

  init(script: [String: Line], from bookmark: PoolProgress = .init()) {
    // Bin the same 30 Hz audio envelopes used by the game for speech.
    let length = Self.interview.reduce(0.0) { $0 + $1.gap + (script[$1.key]?.seconds ?? 0) }
    var levels = [Float](repeating: 0, count: 88)
    var cursor = 0.0
    for item in Self.interview {
      guard let line = script[item.key] else { continue }
      cursor += item.gap
      for (i, sample) in line.mouth.enumerated() {
        let u = (cursor + Double(i)/30) / length
        let j = min(levels.count-1, Int(u * Double(levels.count)))
        levels[j] = max(levels[j], sample)
      }
      cursor += line.seconds
    }
    waveform = levels
    recordingLength = length
    progress = bookmark
    track = Soundtrack(script: script, loops: Self.loops, longest: 24)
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
  var ready: Bool { step != .following && playback == nil && !track.talking && !walking && !wiping }
  var heard: [Voice] { track.voices }
  var canTurn: Bool { step == .closer && elapsed > 4.65 && ready }
  var looking: Bool { step == .window || step == .destination }
  var canFollow: Bool { step == .window && progress.foundBlocks && seen && window == .far }
  var numberAvailable: Bool {
    ready && ((step == .window && window == .far && !seen && inView > 0.5)
      || (step == .destination && progress.wiped.contains(.near)))
  }
  var showingPhone: Bool { step == .interview || playback != nil }
  var playhead: Double { min(recordingLength, now - (playback ?? now)) }
  var canReplay: Bool { ready && (step == .heard || looking || step == .matched) }
  /// She can look about wherever the pool is in front of her, except while she wipes the glass.
  var canLook: Bool {
    switch step {
    case .still, .closer, .window, .following, .destination, .matched: return playback == nil && !wiping
    default: return false
    }
  }
  /// The camera moves along with the red cap, and returns to her when the finger is lifted.
  private var tied: Bool { step == .following || (step == .closer && elapsed < 6.3) }
  /// Seconds since the view was last turned.
  private var still: Double { turnedAt.map { now - $0 } ?? .infinity }
  /// Nothing happens by itself in front of someone who is just looking elsewhere. A finger that only
  /// rests on the screen holds up nothing.
  private var calm: Bool { still > 3 }
  var inView: Double { now - (walkedAt.map { $0 + 3.92 } ?? began) }

  func level(_ name: String) -> Float {
    switch name {
    case "Hall":
      if playback != nil { return 0.32 }
      switch step {
      case .still: return min(1, Float(elapsed * 1.2))
      case .window, .destination, .following, .closer: return track.talking ? 0.58 : 0.96
      case .outside, .memory, .reply: return 0.38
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
      track.play("Crawl", after: Self.pushOff)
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
      track.say("feet", after: 0.83)
      track.say("cap", after: 0.85)
      track.say("waited", after: 0.57)
      track.say("same", after: 0.56)
      track.say("broadcast", after: 1.28)
      track.say("saw", after: 0.41)
      track.say("listen", after: 0.51)
    case .interview:
      track.play("Cloth")
    case .heard:
      track.say("which", after: 0.85)
    case .window:
      entered = now
      if !resuming { track.play("Step") }
    case .following:
      // The far figures are behind her. The camera leans in again when the near ones are read.
      lastRead = nil
      track.say("follow", after: 0.36)
      track.play("Return")
      track.play("Turn", after: 2.71)
      for foot in [4.1, 11.6, 18.8] { track.play("Walk", after: foot) }
    case .destination:
      entered = now
      track.play("Turn", after: 1.94)
      track.say("wall", after: 1.41)
    case .matched:
      track.say("shallow", after: 0.37)
      track.say("stand", after: 0.84)
      track.say("yeah", after: 0.68)
      track.say("foundher", after: 1.18)
      track.say("know", after: 0.93)
    case .desk:
      track.play("Step")
      track.play("Queue", after: 0.6)
      track.say("ask", after: 1.54)
      track.say("desk", after: 1.57)
      track.say("sorry", after: 0.3)
    case .outside:
      track.play("Step")
    case .memory:
      track.say("tomas", after: 0.24)
      track.say("swimming", after: 1.17)
      track.say("standing", after: 1.59)
    case .reply:
      let belt = progress.answer == .belt
      track.say(belt ? "belt" : "think", after: 0.32)
      track.say(belt ? "ages" : "good", after: 1.25)
      leaving = now + track.speaking + 2.1
      track.play("Doors", after: track.speaking + 1.63)
    case .end: track.hush()
    }
  }

  private mutating func turnHead(_ seconds: Double) {
    let plate = shot.plate
    if plate != facing {
      facing = plate
      aim = .zero
      gaze = .zero
    }
    if !canLook { aim = .zero }
    else if tied, still > (turning ? 5 : 0.9) { aim *= Float(exp(-seconds/0.8)) }
    gaze += (aim-gaze)*Float(1-exp(-seconds/(turning && canLook ? 0.045 : 0.24)))
    if simd_length(aim-gaze) < 1e-5 { gaze = aim }
  }

  mutating func advance(by seconds: Double) {
    guard !finished else { return }
    // A very quick player may already be reading the messages as the bus leaves.
    track.advance(to: now + seconds)
    turnHead(seconds)
    if let playback {
      if now - playback < recordingLength + 0.62 { return }
      self.playback = nil
      if step == .interview { arrive(.heard) }
      return
    }
    switch step {
    case .question: if ready { arrive(.interview) }
    case .window:
      if numberAvailable, inView > 9, calm { act(.wipe) }
    case .following:
      if elapsed >= Self.crossing {
        progress.window = .near
        arrive(.destination)
      }
    case .destination:
      // Nothing can be read here before that, so it comes even if the player never stops looking.
      if ready && elapsed > 3.2 && (calm || elapsed > 12) { act(.wipe) }
    case .desk: if ready && elapsed > 2 { arrive(.outside) }
    case .reply: if now > leaving + 2.27 { arrive(.end) }
    default: break
    }
  }

  /// A finger that moves or is lifted is no answer to a call.
  func resumes(_ choice: PoolChoice) -> Bool {
    switch choice {
    case .look, .rest: return false
    default: return true
    }
  }

  mutating func act(_ choice: PoolChoice) {
    switch choice {
    case .look(let turn):
      guard canLook else { return }
      aim += turn
      turning = true
      turnedAt = now
      return
    case .rest:
      turning = false
      return
    case .touch: return
    default: break
    }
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
    case (_, .play) where step == .interview || canReplay:
      playback = now
      var cursor = 0.0
      for item in Self.interview {
        cursor += item.gap
        track.play(item.key, after: cursor)
        cursor += track.script[item.key]?.seconds ?? 0
      }
    case (.heard, .walk): arrive(.window)
    case (.window, .walk):
      progress.window = window.opposite
      walkedAt = now
      enteredBefore = entered
      entered = now + 3.92
      wipedAt = nil
      lastRead = nil
      track.play("Walk")
    case (.window, .blocks) where window == .far && !progress.foundBlocks:
      progress.foundBlocks = true
      track.say("blocks")
      if seen { track.say("across", after: 0.73) }
      else { track.say("tiles", after: 0.56) }
    case (.window, .wipe) where numberAvailable, (.destination, .wipe):
      guard progress.wiped.insert(window).inserted else { return }
      wipedAt = now
      track.play("Wipe")
      track.say("fog", after: 0.58)
    case (.window, .read) where seen:
      aim = .zero
      track.play(window.line, after: 0.18)
    case (.window, .read) where numberAvailable:
      progress.seen.insert(.far)
      lastRead = now
      aim = .zero
      track.say("deep", after: 0.31)
      track.say("over", after: 0.52)
      if progress.foundBlocks { track.say("across", after: 0.71) }
    case (.window, .follow) where canFollow:
      arrive(.following)
    case (.destination, .read) where numberAvailable:
      progress.seen.insert(.near)
      lastRead = now
      aim = .zero
      arrive(.matched)
    case (.matched, .desk):
      progress.asked = true
      arrive(.desk)
    case (.matched, .leave): arrive(.outside)
    case (.outside, .tomas): arrive(.memory)
    case (.memory, .answer(let reply)):
      progress.answer = reply
      arrive(.reply)
    default: break
    }
  }
}
