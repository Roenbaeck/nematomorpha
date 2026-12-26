import Foundation

/// Chapter One, scene 7. Keep a snapshot of the completed comparison. Revisiting
/// an earlier scene mustn't change the history that goes with this conversation.
struct DepthProgress: Codable, Equatable {
  enum Step: String, Codable { case link, typing, reply, sent, last, end }
  enum CheckIn { case text, calls }
  static let key = "talluddsbadet-depth-1"
  let chapter: SplashProgress?
  var step = Step.link
  var reading = false

  /// By the following Saturday, Elin has contacted both swimmers. No names
  /// from the earlier week appear beside the anonymous news report.
  var checkIn: CheckIn? {
    chapter.map { $0.together ? .text : .calls }
  }

  static func load(from store: UserDefaults) -> Self? {
    guard let data = store.data(forKey: key),
          let saved = try? JSONDecoder().decode(Self.self, from: data),
          saved.chapter.map({ $0.stop == .end && $0.film.asset == PierFilm.version }) ?? true,
          saved.step != .end || !saved.reading else { return nil }
    return saved
  }
  func save(to store: UserDefaults) {
    store.set(try? JSONEncoder().encode(self), forKey: Self.key)
  }

  /// A direct visit from the menu works even if the player has never been to the kiosk.
  static func start(_ entry: SceneEntry, store: UserDefaults, prior: SplashProgress?) -> Self {
    if entry != .fresh, let saved = load(from: store) {
      return entry == .again ? Self(chapter: saved.chapter) : saved
    }
    return Self(chapter: prior?.stop == .end ? prior : nil)
  }
}

enum DepthChoice { case open, enlarge, closePhoto, back, send, away }

/// A message exchange on the game's phone. Story time only runs in the thread.
/// A second look at the paper never counts as a second reading of the link.
struct DepthSequence {
  static let first = "I looked up the pool."
  static let question = "What for?"
  static let last = "I wanted to know if she could stand."

  private(set) var progress: DepthProgress
  private(set) var enlarged = false
  private(set) var elapsed = 0.0
  private(set) var now = 0.0
  private var motion: DepthChoice?
  private var motionStart = 0.0
  private var settled = false
  private var since = 0.0

  init(_ progress: DepthProgress, resumed: Bool = false) {
    self.progress = progress
    settled = resumed
    if resumed {
      switch step {
      case .link, .reply, .last, .end: elapsed = 10
      case .typing, .sent: break
      }
    }
  }

  var step: DepthProgress.Step { progress.step }
  var reading: Bool { progress.reading }
  var typing: Bool {
    step == .typing || step == .sent && ((1.8..<4.4).contains(elapsed) || elapsed >= 6.5)
  }
  var canSend: Bool { step == .reply && elapsed >= 1.65 && !reading }
  var canPutAway: Bool { step == .last && elapsed >= 1.2 && !reading }
  var ended: Bool { step == .end && elapsed >= 1.9 }
  var moving: Bool {
    if motion != nil { return true }
    if reading { return false }
    switch step {
    case .link: return elapsed < 1.4
    case .typing, .sent: return true
    case .reply: return elapsed < 2.2
    case .last: return elapsed < 3.2
    case .end: return !ended
    }
  }

  /// Page turns and the photograph use the same timing on screen and in the preview.
  static func ease(_ t: Double) -> Double {
    let x = min(1, max(0, t))
    return x*x*(3 - 2*x)
  }
  private var turn: Double { Self.ease((now - motionStart) / 0.32) }
  var page: Double {
    if motion == .open { return turn }
    if motion == .back { return 1 - turn }
    return reading ? 1 : 0
  }
  var photo: Double {
    if motion == .enlarge { return turn }
    if motion == .closePhoto { return 1 - turn }
    return enlarged ? 1 : 0
  }

  /// The same short, local sounds drive live play and the offline walkthrough.
  var cue: Voice? {
    guard !settled, elapsed < 1.4 else { return nil }
    switch step {
    case .link where elapsed >= 0.54: return Voice(name: "Depth/In", since: since + 0.54)
    case .reply, .last: return Voice(name: "Depth/In", since: since)
    case .sent: return Voice(name: "Depth/Out", since: since)
    case .end: return Voice(name: "Evening/Cloth", since: since)
    default: return nil
    }
  }
  static func level(_ name: String) -> Float {
    switch name {
    case "Room": return 0.21
    case "Evening/Cloth": return 0.13
    default: return 0.72
    }
  }

  mutating func advance(by seconds: Double) {
    guard seconds > 0 else { return }
    now += seconds
    if turn >= 1 { motion = nil }
    guard !reading else { return }
    elapsed += seconds
    if step == .typing && elapsed >= 3.85 { enter(.reply) }
    if step == .sent && elapsed >= 10.1 { enter(.last) }
  }

  private mutating func enter(_ next: DepthProgress.Step) {
    progress.step = next
    elapsed = 0
    since = now
    settled = false
  }

  mutating func act(_ choice: DepthChoice) {
    guard motion == nil else { return }
    switch choice {
    case .open where !reading && step != .end && (step != .link || elapsed >= 0.8):
      progress.reading = true
    case .enlarge where reading && !enlarged:
      enlarged = true
    case .closePhoto where enlarged:
      enlarged = false
    case .back where reading && !enlarged:
      progress.reading = false
      if step == .link { enter(.typing) }
    case .send where canSend:
      enter(.sent)
      return
    case .away where canPutAway:
      enter(.end)
      return
    default: return
    }
    motion = choice
    motionStart = now
  }
}
