import Foundation
import simd

/// What a scene lets the player hear: lines one after another, and sounds of their own length.
struct Soundtrack: Equatable {
  let script: [String: Line]
  /// Sounds that go on until somebody stops them.
  let loops: Set<String>
  private(set) var now = 0.0
  /// What sounds now, and what is about to.
  private(set) var voices: [Voice] = []
  private(set) var coming: [Voice] = []
  /// The line that ended last, and when.
  private(set) var finished: Voice?
  private var said: Set<String> = []
  /// No sound but a loop lasts longer.
  private let longest: Double

  init(script: [String: Line], loops: Set<String>, longest: Double = 30) {
    self.script = script
    self.loops = loops
    self.longest = longest
  }
  static func == (a: Self, b: Self) -> Bool {
    a.now == b.now && a.voices == b.voices && a.coming == b.coming && a.said == b.said
      && a.finished == b.finished
  }

  var talking: Bool { (voices + coming).contains { script[$0.name] != nil } }
  /// How long the lines still last, those about to begin included.
  var speaking: Double {
    (voices + coming).compactMap { voice in
      script[voice.name].map { voice.since + $0.seconds - now }
    }.max() ?? 0
  }
  /// A line that somebody has said or is about to say.
  func knows(_ name: String) -> Bool { said.contains(name) }
  /// A line that has at least begun.
  func heard(_ name: String) -> Bool {
    said.contains(name) && !coming.contains { $0.name == name }
  }
  /// The line somebody is saying now.
  var line: (voice: Voice, line: Line)? {
    voices.last { script[$0.name] != nil }.map { ($0, script[$0.name]!) }
  }
  /// A sound that began less than `seconds` ago.
  func sounds(_ name: String, for seconds: Double) -> Bool {
    voices.contains { $0.name == name && now - $0.since < seconds }
  }
  func mouth(_ who: String) -> Float {
    voices.compactMap { voice in
      script[voice.name].flatMap { $0.who == who ? $0.mouth(at: now - voice.since) : nil }
    }.max() ?? 0
  }
  func lips(_ who: String) -> Lips? {
    voices.lazy.compactMap { voice in
      script[voice.name].flatMap { $0.who == who ? $0.lips(at: now - voice.since) : nil }
    }.first
  }

  /// Says something, once, when everybody has finished and `pause` has passed. Tells when it begins.
  @discardableResult mutating func say(_ name: String, after pause: Double = 0.28) -> Double {
    let at = now + max(0, speaking) + pause
    guard said.insert(name).inserted else { return at }
    coming.append(Voice(name: name, since: at))
    return at
  }
  /// Lines one after another, each of them once.
  mutating func say(_ names: [String], at start: Double) {
    var at = start
    for name in names where !said.contains(name) {
      said.insert(name)
      coming.append(Voice(name: name, since: at))
      at += (script[name]?.seconds ?? 1.5) + 0.28
    }
  }
  /// When a line that has not begun yet will begin.
  func due(_ name: String) -> Double? { coming.last { $0.name == name }?.since }
  /// When the next line begins.
  var next: Double? { coming.filter { script[$0.name] != nil }.map(\.since).min() }
  /// Something has taken the place of the last words.
  mutating func forget() { finished = nil }
  mutating func play(_ name: String, after delay: Double = 0) {
    coming.append(Voice(name: name, since: now + delay))
  }
  /// A recording once more, from somewhere inside it.
  mutating func replay(_ name: String, from offset: Double) {
    voices.removeAll { $0.name == name }
    voices.append(Voice(name: name, since: now - offset))
  }
  /// Ends a sound that has begun.
  mutating func end(_ name: String) { voices.removeAll { $0.name == name } }
  /// Ends a sound, or keeps it from beginning.
  mutating func stop(_ name: String) {
    voices.removeAll { $0.name == name }
    coming.removeAll { $0.name == name }
  }
  mutating func hush() {
    voices = []
    coming = []
  }
  /// Moves on, and tells what begins.
  @discardableResult mutating func advance(to time: Double) -> [Voice] {
    now = time
    // Those who have finished make room, and those whose moment has come begin.
    voices.removeAll { voice in
      guard let line = script[voice.name] else {
        return !loops.contains(voice.name) && now - voice.since > longest
      }
      guard now - voice.since > line.seconds + 0.15 else { return false }
      finished = Voice(name: voice.name, since: now)
      return true
    }
    let due = coming.filter { $0.since <= now }
    coming.removeAll { $0.since <= now }
    voices += due
    return due
  }
}

/// Who does what. Everybody goes over from one act to the next without a jump.
struct Company: Equatable {
  struct Role: Equatable {
    var act: String
    var since: Double
    /// The pose it took over from, and how long that takes.
    var before: ActCue?
    var blend = 0.5
  }
  private(set) var roles: [String: Role] = [:]

  subscript(_ id: String) -> Role? { roles[id] }
  mutating func clear() { roles = [:] }
  /// Two poses that lie far apart need more than half a second between them.
  mutating func assign(
    _ id: String, _ act: String, at now: Double, over blend: Double = 0.5, cut: Bool = false
  ) {
    if let role = roles[id], role.act == act, !cut { return }
    let before = cut ? nil : roles[id].map { ActCue(act: $0.act, time: now - $0.since) }
    roles[id] = Role(act: act, since: now, before: before, blend: blend)
  }
  func acts(_ id: String, at now: Double) -> [ActCue] {
    guard let role = roles[id] else { return [] }
    let share = role.before == nil ? 1 : PierCue.ease(0, role.blend, now - role.since)
    var acts = [ActCue(act: role.act, time: now - role.since, share: share)]
    if let before = role.before, share < 1 { acts.insert(before, at: 0) }
    return acts
  }
}

/// A walk from one place to another, round whatever stands between them.
struct Stroll: Equatable {
  /// Points at even distances along the way.
  private let trail: [SIMD3<Float>]
  let since, lasts: Double

  init(_ points: [SIMD3<Float>], since: Double, lasts: Double) {
    self.since = since
    self.lasts = lasts
    var fine: [SIMD3<Float>] = []
    for i in 0..<max(1, points.count - 1) where points.count > 1 {
      let a = points[max(0, i - 1)], b = points[i], c = points[i + 1]
      let d = points[min(points.count - 1, i + 2)]
      for k in 0..<24 {
        let t = Float(k) / 24
        let one = (c - a) * t
        let two = (2 * a - 5 * b + 4 * c - d) * t * t
        let three = (3 * b - a - 3 * c + d) * t * t * t
        fine.append(b + (one + two + three) * 0.5)
      }
    }
    fine.append(points.last ?? .zero)
    var lengths: [Float] = [0]
    for (a, b) in zip(fine, fine.dropFirst()) { lengths.append(lengths.last! + simd_distance(a, b)) }
    let whole = lengths.last!
    var even: [SIMD3<Float>] = [], i = 0
    for k in 0...96 {
      let goal = whole * Float(k) / 96
      while i < fine.count - 2, lengths[i + 1] < goal { i += 1 }
      guard fine.count > 1 else { even.append(fine[0]); continue }
      let step = max(1e-6, lengths[i + 1] - lengths[i])
      even.append(simd_mix(fine[i], fine[i + 1], .init(repeating: min(1, (goal - lengths[i]) / step))))
    }
    trail = even
  }
  var length: Float { zip(trail, trail.dropFirst()).reduce(0) { $0 + simd_distance($1.0, $1.1) } }
  /// From 0 to 1, with a soft start and a soft stop.
  func progress(_ now: Double) -> Float { PierCue.ease(0, 1, (now - since) / lasts) }
  func over(_ now: Double) -> Bool { now - since >= lasts }
  /// Where the feet have got to, with `part` of the way done.
  func place(_ part: Float) -> SIMD3<Float> {
    let x = max(0, min(1, part)) * Float(trail.count - 1)
    let i = min(trail.count - 2, Int(x))
    return simd_mix(trail[i], trail[i + 1], .init(repeating: x - Float(i)))
  }
  /// The eye of somebody walking there: it rises and falls with the steps.
  func eye(_ now: Double, facing yaw: Float) -> SIMD3<Float> {
    let k = progress(now)
    return Self.steps(place(k), now - since, 4 * k * (1 - k), facing: yaw)
  }
  static func steps(
    _ place: SIMD3<Float>, _ time: Double, _ moving: Float, facing yaw: Float, brisk: Bool = false
  ) -> SIMD3<Float> {
    var eye = place
    let pace = time * (brisk ? 2.9 : 1.9)
    eye.z += Float(sin(pace * 2 * .pi)) * (brisk ? 0.036 : 0.022) * moving
    let side = Float(sin(pace * .pi)) * 0.022 * moving
    eye.x += cos(yaw) * side
    eye.y -= sin(yaw) * side
    return eye
  }
}

/// Yaw and pitch.
enum Gaze {
  static func from(_ eye: SIMD3<Float>, at aim: SIMD3<Float>) -> SIMD2<Float> {
    let d = aim - eye
    return .init(atan2(d.x, d.y), atan2(d.z, simd_length(SIMD2(d.x, d.y))))
  }
  /// The way from one gaze to another, the short way round.
  static func turn(_ a: SIMD2<Float>, to b: SIMD2<Float>) -> SIMD2<Float> {
    .init(remainder(b.x - a.x, 2 * .pi), b.y - a.y)
  }
}
