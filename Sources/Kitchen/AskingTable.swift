import Foundation
import ImageIO
import simd

/// The places and recorded ways of Tools/Asking/README.md. places.py and acts.py in the same folder write them.
struct AskingFiles: Sendable {
  static let shared = AskingFiles()
  struct Thing: Decodable, Sendable {
    let at: [Float]
    let turn, radius: Float
    /// Where a tap sends it.
    var free: [Float]?
  }
  private struct Places: Decodable {
    let counter: Float
    let between: [Float]
    let things: [String: Thing]
    var knot: [Float]?
  }
  /// The top of the counter, and the phone on the stone between the two of them.
  let counter: Float
  let between: simd_float4x4
  let things: [String: Thing]
  /// The middle of the knot in its picture, in parts of its width and height from the upper left corner, and
  /// how large it is.
  let knot: SIMD3<Float>
  /// By act and thing, thirty a second.
  private let hands: [String: [String: [simd_float4x4]]]
  /// The seconds between which the thing is in a hand.
  private let holds: [String: [String: [Double?]]]

  private init() {
    func read<T: Decodable>(_ name: String, _ type: T.Type) -> T? {
      (try? Data(contentsOf: Resources.url("Asking/\(name).json"))).flatMap { try? JSONDecoder().decode(type, from: $0) }
    }
    let places = read("Places", Places.self)
    counter = places?.counter ?? Kiosk.world(0, 0, 1.02).z
    let p = places?.between ?? [-10.631, -1.328, 1.065, 0.3]
    between = Boathouse.place(.init(p[0], p[1], p[2]), turn: p[3], pitch: p.count > 4 ? p[4] : 0, roll: p.count > 5 ? p[5] : 0)
    things = places?.things ?? [:]
    knot = places?.knot.map { .init($0[0], $0[1], $0[2]) } ?? .init(0.5, 0.5, 0.1)
    func pose(_ q: [Float]) -> simd_float4x4 {
      var m = simd_float4x4(simd_quatf(ix: q[3], iy: q[4], iz: q[5], r: q[6]))
      m.columns.3 = .init(q[0], q[1], q[2], 1)
      return m
    }
    hands = (read("Hands", [String: Track].self) ?? [:]).mapValues { $0.rows.mapValues { $0.map(pose) } }
    holds = read("Hands", Holds.self)?.holds ?? [:]
  }
  private struct Track: Decodable {
    let rows: [String: [[Float]]]
    init(from decoder: Decoder) throws { rows = (try? decoder.singleValueContainer().decode([String: [[Float]]].self)) ?? [:] }
  }
  private struct Holds: Decodable { let holds: [String: [String: [Double?]]] }

  /// Where something is, `time` into what somebody does with it. Afterwards it stays where it was put.
  func hand(_ thing: String, in act: String, at time: Double) -> simd_float4x4? {
    guard let rows = hands[act]?[thing], !rows.isEmpty, time >= 0 else { return nil }
    let x = Float(min(time * 30, Double(rows.count - 1))), i = Int(x)
    return Self.between(rows[i], rows[min(rows.count - 1, i + 1)], x - Float(i))
  }
  /// When a hand has got hold of it, and when it lets go.
  func grips(_ thing: String, in act: String) -> (from: Double, to: Double)? {
    guard let two = holds[act]?[thing], let first = two.first else { return nil }
    return (first ?? 0, (two.count > 1 ? two[1] : nil) ?? .infinity)
  }

  static func between(_ a: simd_float4x4, _ b: simd_float4x4, _ part: Float) -> simd_float4x4 {
    var m = simd_float4x4(simd_slerp(simd_quatf(a), simd_quatf(b), part))
    m.columns.3 = simd_mix(a.columns.3, b.columns.3, .init(repeating: part))
    return m
  }
  static func picture(_ name: String) -> CGImage? {
    guard let url = try? Resources.url("Asking/\(name).jpg"), let source = CGImageSourceCreateWithURL(url as CFURL, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(source, 0, nil)
  }
}

/// What Maj tips out of her tin: small things that can be pushed about on the counter, and the lid under them.
/// Places are in the kiosk's axes.
struct Tabletop: Equatable {
  struct Piece: Equatable {
    let name: String
    let radius: Float
    var at: SIMD2<Float>
    var turn: Float
    /// Where it slides by itself.
    var goal: SIMD2<Float>?
    let free: SIMD2<Float>
  }
  static let order = ["float1", "float3", "cord", "float2", "spoon", "swivels"]
  /// Half the length and half the breadth of the lid.
  static let half = SIMD2<Float>(0.060, 0.044)
  static let most: Float = 60 * .pi / 180
  /// Where the line in the lid catches the light.
  static let bright = (Float(24) * .pi / 180)...(Float(39) * .pi / 180)

  private(set) var pieces: [Piece]
  let lid: SIMD2<Float>
  let lidTurn: Float
  private let low, high: SIMD2<Float>
  /// How far the lid is lifted at its far side.
  private(set) var tilt: Float = 0
  private var wish: Float?
  private var held: Int?
  private var offset = SIMD2<Float>.zero
  private var start: Float?

  static func yard(_ p: SIMD3<Float>) -> SIMD2<Float> {
    let d = SIMD2(p.x + 9.2, p.y + 4.5)
    return .init(0.20791 * d.x - 0.97815 * d.y, 0.97815 * d.x + 0.20791 * d.y)
  }

  init(_ files: AskingFiles = .shared) {
    let own = files.things.mapValues { (at: Self.yard(.init($0.at[0], $0.at[1], $0.at[2])), thing: $0) }
    lid = own["lid"]?.at ?? .init(0.12, 0.14)
    lidTurn = own["lid"]?.thing.turn ?? Kiosk.turn
    let middle = lid
    pieces = Self.order.enumerated().map { k, name in
      let one = own[name], angle = Float(k) * 1.05
      let at = one?.at ?? middle + 0.03 * SIMD2(cos(angle), sin(angle))
      let free = one?.thing.free.map { Self.yard(.init($0[0], $0[1], 0)) } ?? middle + 0.13 * SIMD2(cos(angle), sin(angle))
      return Piece(name: name, radius: one?.thing.radius ?? 0.02, at: at, turn: one?.thing.turn ?? 0, free: free)
    }
    let all = pieces.flatMap { [$0.at, $0.free] } + [lid - Self.half, lid + Self.half]
    low = all.reduce(all[0], simd_min) - 0.015
    high = all.reduce(all[0], simd_max) + 0.015
  }

  /// A place on the counter in the lid's own frame, its long side along x.
  private func onLid(_ p: SIMD2<Float>) -> SIMD2<Float> {
    let a = lidTurn - Kiosk.turn, d = p - lid
    return .init(cos(a) * d.x + sin(a) * d.y, -sin(a) * d.x + cos(a) * d.y)
  }
  /// How far something is from the lid. Over it the distance is less than nothing.
  private func clearance(_ p: SIMD2<Float>) -> Float {
    let q = abs(onLid(p)) - Self.half
    return simd_length(simd_max(q, .zero)) + min(0, max(q.x, q.y))
  }
  func covers(_ k: Int) -> Bool { clearance(pieces[k].at) < pieces[k].radius * 0.72 }
  /// Those that still lie on the lid, the topmost first.
  var over: [Int] { pieces.indices.filter(covers) }
  var clear: Bool { !pieces.indices.contains(where: covers) }
  var glints: Bool { Self.bright.contains(tilt) }
  /// Something moves by itself.
  var busy: Bool { wish != nil || pieces.contains { $0.goal != nil } }

  // MARK: The hand

  /// What lies under a finger at this place on the counter.
  func piece(at p: SIMD2<Float>) -> Int? {
    pieces.indices.map { ($0, simd_distance(pieces[$0].at, p) - pieces[$0].radius) }.filter { $0.1 < 0.026 }.min { $0.1 < $1.1 }?.0
  }
  func lid(at p: SIMD2<Float>) -> Bool { clear && clearance(p) < 0.03 }

  mutating func take(_ k: Int, at p: SIMD2<Float>) {
    (held, offset) = (k, pieces[k].at - p)
    pieces[k].goal = nil
  }
  mutating func slide(to p: SIMD2<Float>) {
    guard let held else { return }
    // A finger can jump. The thing goes there in steps, so that it pushes what is in its way.
    let from = pieces[held].at, to = simd_clamp(p + offset, low, high)
    let steps = max(1, Int((simd_distance(from, to) / 0.006).rounded(.up)))
    for i in 1...min(60, steps) { move(held, to: simd_mix(from, to, .init(repeating: Float(i) / Float(steps)))) }
  }
  mutating func letGo() {
    held = nil
    start = nil
  }
  /// A tap: it slides off the lid, or a little to the side.
  mutating func push(_ k: Int) { pieces[k].goal = pieces[k].free }

  /// The finger draws the lid up: this far since it came down, in heights of the picture.
  mutating func lift(_ up: Float) {
    let from = start ?? tilt
    (start, wish) = (from, nil)
    tilt = min(Self.most, max(0, from + up * 2.0))
  }
  /// The lid goes there by itself.
  mutating func lift(to angle: Float) { (wish, start) = (angle, nil) }

  private mutating func move(_ k: Int, to p: SIMD2<Float>) {
    let step = p - pieces[k].at
    pieces[k].at = p
    // It turns a little as it goes, since nobody pushes in the very middle.
    pieces[k].turn += (step.x * 7 - step.y * 4) * (k % 2 == 0 ? 1 : -1)
    // What lies on the counter in its way is pushed on. What lies on the lid already lies in a heap.
    for _ in 0..<3 {
      for i in pieces.indices where i != k {
        for j in pieces.indices where j != i && !(covers(i) && covers(j)) {
          let d = pieces[i].at - pieces[j].at, far = simd_length(d), room = (pieces[i].radius + pieces[j].radius) * 0.86
          guard far < room else { continue }
          let away = far > 1e-4 ? d / far : SIMD2(1, 0)
          pieces[i].at = simd_clamp(pieces[i].at + away * (room - far), low, high)
        }
      }
    }
  }

  mutating func advance(by dt: Float) {
    for k in pieces.indices {
      guard let goal = pieces[k].goal else { continue }
      let d = goal - pieces[k].at, far = simd_length(d)
      let step = min(far, dt * max(0.03, min(0.30, far * 5)))
      if far < 0.002 { pieces[k].goal = nil } else { move(k, to: pieces[k].at + d / far * step) }
    }
    if let wish {
      let d = wish - tilt, step = min(abs(d), dt * max(0.10, min(0.62, abs(d) * 2.4)))
      tilt += d < 0 ? -step : step
      if abs(wish - tilt) < 0.002 { self.wish = nil }
    }
  }

  // MARK: Where they are in the world

  private func height(_ k: Int, _ counter: Float) -> Float {
    let c = clearance(pieces[k].at)
    // On the bottom of the lid, over its edge, or on the wood.
    let edge = exp(-pow(c / 0.007, 2)) * 0.008
    return counter + (c < 0 ? 0.0012 : 0) + edge
  }
  func place(_ k: Int, counter: Float) -> simd_float4x4 {
    let p = Kiosk.world(pieces[k].at.x, pieces[k].at.y)
    return Boathouse.place(.init(p.x, p.y, height(k, counter)), turn: pieces[k].turn)
  }
  func lidPlace(counter: Float) -> simd_float4x4 {
    let p = Kiosk.world(lid.x, lid.y), rest = Boathouse.place(.init(p.x, p.y, counter), turn: lidTurn)
    // It stands on the long side that is nearest to the player.
    let near: Float = onLid(SIMD2(0.10, 0.74)).y > 0 ? Self.half.y : -Self.half.y
    let hinge = Boathouse.place(.init(0, near, 0)), back = Boathouse.place(.init(0, -near, 0))
    let turn = simd_float4x4(simd_quatf(angle: near > 0 ? -tilt : tilt, axis: .init(1, 0, 0)))
    return rest * hinge * turn * back
  }
}

/// The movement of the player's own hand, as they remember Elin's. The finger draws it to where it cannot be
/// held back any more, and it flicks by itself.
struct Flicking: Equatable {
  static let caught = 0.7, lasts = 1.6
  private(set) var time = 0.0
  private(set) var going = false
  private var from: Double?
  var done: Bool { going && time >= Self.lasts }
  mutating func draw(_ out: Float) {
    guard !going else { return }
    let start = from ?? time
    from = start
    time = min(Self.caught, max(0, start + Double(out) * 3.0))
    if time >= Self.caught - 0.01 { going = true }
  }
  mutating func release() {
    if !going, time > 0.34 { going = true }
    from = nil
  }
  mutating func go() { going = true }
  mutating func advance(by dt: Double) {
    if going { time = min(Self.lasts, time + dt) } else if from == nil { time = max(0, time - dt * 1.8) }
  }
}
