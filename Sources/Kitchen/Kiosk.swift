import Foundation
import ImageIO
import simd

/// The places and the moving things of Tools/Closing/README.md, in metres. Positive y points out into the lake.
/// The kiosk has axes of its own: x to the south, y out through its hatch, z up from its yard.
enum Kiosk {
  /// How far the kiosk's axes are turned.
  static let turn: Float = -atan2(0.97815, 0.20791)
  static func world(_ x: Float, _ y: Float, _ z: Float = 0) -> SIMD3<Float> {
    .init(-9.2 + 0.20791 * x + 0.97815 * y, -4.5 - 0.97815 * x + 0.20791 * y, 0.62 + z)
  }
  /// A thing by its place in the kiosk's axes, turned about the vertical, then tipped in its own frame.
  static func place(_ x: Float, _ y: Float, _ z: Float, turn: Float = 0, pitch: Float = 0, roll: Float = 0) -> simd_float4x4 {
    Boathouse.place(world(x, y, z), turn: Self.turn + turn, pitch: pitch, roll: roll)
  }
  /// The floor of the room, above the yard.
  static let floor: Float = 0.20
  static let tall: Float = 1.525

  // MARK: The door and the shelf behind it

  /// How far the door stands open at first, where the shelf stops it, and where it lies against the wall.
  static let ajar: Float = 85 * .pi / 180, halfway: Float = 111 * .pi / 180, wide: Float = 172 * .pi / 180
  static func door(_ turned: Float) -> simd_float4x4 { place(2.07, -2.32, floor, turn: turned) }
  static func shelf(down: Float) -> simd_float4x4 { place(2.07, -2.80, 0.98, roll: -down * 86.5 * .pi / 180) }

  // MARK: The baskets

  static let baskets: [(at: SIMD2<Float>, turn: Float)] = [
    (.init(0.92, -0.95), 20 * .pi / 180), (.init(0.45, -1.25), -35 * .pi / 180), (.init(1.02, -1.52), 8 * .pi / 180),
  ]
  static let stack = SIMD2<Float>(0.22, -2.92)
  static let nest: Float = 0.065
  static func basket(_ k: Int) -> simd_float4x4 { place(baskets[k].at.x, baskets[k].at.y, floor, turn: baskets[k].turn) }

  /// The flowers' knot on the notice board. They swing about it to the side.
  static let knot = SIMD3<Float>(-1.75, -2.36, 1.86)
  static func flowers(aside: Float) -> simd_float4x4 { Boathouse.place(knot, roll: aside) }

  /// Everything where the scene finds it.
  static let first: [String: simd_float4x4] = {
    var all = [
      "flowers": flowers(aside: 0), "door": door(ajar), "shelf": shelf(down: 0),
      "freezer": place(1.72, -0.78, floor), "trolley": place(1.72, -0.78, floor),
      "drawing": place(1.66, -1.02, floor + 0.004, turn: 0.4), "coins": place(1.69, -0.57, floor),
      "cone": place(1.86, -0.55, floor + 0.022, turn: 2.2), "table": table,
    ]
    for k in 0..<3 { all["basket\(k + 1)"] = basket(k) }
    let trailer = Boathouse.place(.init(-5.60, -8.60, 0.86), turn: -.pi / 2)
    all["trailer"] = trailer
    all.merge(Boathouse.wheels(trailer)) { $1 }
    return all
  }()
  /// The same half an hour later: the door shut, the shelf down and the baskets in one stack.
  static let later: [String: simd_float4x4] = {
    var all = first
    all["door"] = door(shut)
    all["shelf"] = shelf(down: 1)
    for k in 0..<3 { all["basket\(k + 1)"] = place(stack.x, stack.y, floor + nest * Float(k + 1), turn: 0.02 * Float((k + 1) % 2)) }
    return all
  }()
  static let shut: Float = 0
  /// The picnic table stands on the grass between the paths now, off the way of the trailer.
  static let table: simd_float4x4 = {
    let was = SIMD2<Float>(-8.0, -9.2), now = SIMD2<Float>(-3.3, -5.05)
    let rise = Land.beach(now.x, now.y) - Land.beach(was.x, was.y)
    return Boathouse.place(.init(now, rise), turn: -0.42) * Boathouse.place(.init(-was, 0))
  }()

  // MARK: What a hand reaches for

  static let notice = SIMD3<Float>(-1.75, -2.36, 1.58)
  static let hook = world(1.82, -2.80, 1.02)
  /// On the leaf of the door, in its own frame.
  static let handle = SIMD3<Float>(-0.05, 0.80, 0.92)

  /// The freezer on the bed of the trailer, in the trailer's frame, and the trolley against the wall.
  static let onTrailer = Boathouse.place(.init(0, -0.10, 0.39))
  static let leaning = place(2.311, -0.80, 0.368, turn: -.pi / 2, pitch: -72 * .pi / 180)
}

/// The flowers on the sign. They hang from their knot and swing back when nobody holds them.
struct Bunch: Equatable {
  static let most: Float = 62 * .pi / 180, clear: Float = 35 * .pi / 180
  /// The turn about the knot. To the right of the picture it is negative.
  private(set) var aside: Float = 0
  private var speed: Float = 0
  /// The player's hand keeps them there.
  private(set) var held = false
  private var from: Float?
  var drawn: Bool { from != nil }
  var open: Bool { abs(aside) > Self.clear }

  /// A finger draws: this far to the right since it came down, in heights of the picture.
  mutating func draw(_ right: Float) {
    let start = from ?? aside
    (from, held, speed) = (start, false, 0)
    aside = min(Self.most, max(-Self.most, start - right * 2.4))
  }
  /// The finger lets go. What has been drawn far enough stays in the hand.
  mutating func release() {
    if from != nil, open { held = true }
    from = nil
  }
  mutating func hold(_ on: Bool) { (held, from) = (on, nil) }
  mutating func advance(by dt: Float) {
    guard from == nil else { return }
    if held {
      let wish = aside > 0.02 ? Self.most * 0.86 : -Self.most * 0.86
      aside += (wish - aside) * min(1, dt * 5)
      speed = 0
    } else {
      // Paper and stems are soft. They swing a few times and hang still.
      speed += (-30 * sin(aside) - 3.4 * speed) * dt
      aside += speed * dt
      if abs(aside) < 0.0004, abs(speed) < 0.001 { (aside, speed) = (0, 0) }
    }
  }
}

/// The back door. It hangs a little out of true, so it falls back to where it was when nobody holds it.
struct Leaf: Equatable {
  private(set) var turned = Kiosk.ajar
  /// How far it can go now, and how often it has met that.
  var stop = Kiosk.halfway
  private(set) var knocks = 0
  /// Somebody stands against it.
  var kept = false
  private var from: Float?
  /// A push without a finger on it: it goes as far as it can and waits there for a moment.
  private var pushed: Float?
  private var touching = false

  private mutating func set(_ x: Float) {
    turned = min(stop, max(Kiosk.ajar, x))
    if turned >= stop - 0.002 {
      if !touching { knocks += 1 }
      touching = true
    } else if turned < stop - 0.08 {
      touching = false
    }
  }
  mutating func draw(_ right: Float) {
    let start = from ?? turned
    (from, pushed) = (start, nil)
    set(start + right * 2.2)
  }
  mutating func release() { from = nil }
  mutating func push() { (from, pushed) = (nil, 0) }
  mutating func advance(by dt: Float) {
    if kept {
      (from, pushed) = (nil, nil)
      turned += (Kiosk.wide - turned) * min(1, dt * 6)
    } else if let wait = pushed {
      if turned < stop - 0.002 { set(turned + dt * 1.5) } else { pushed = wait > 0.6 ? nil : wait + dt }
    } else if from == nil, turned > Kiosk.ajar {
      set(turned - dt * 0.55)
    }
  }
}

/// The recorded ways of the trailer and the freezer, and of what Maj has in her hands. Tools/Closing/acts.py
/// writes them.
struct ClosingFiles: Sendable {
  static let shared = ClosingFiles()
  /// The picture in the paper. Tools/Closing/paper.py takes it at the boathouses.
  static var paper: CGImage? {
    guard let url = try? Resources.url("Closing/Paper.jpg"), let source = CGImageSourceCreateWithURL(url as CFURL, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(source, 0, nil)
  }
  private struct Path: Decodable, Sendable { let rate: Float; let frames: [[Float]] }
  private let trailers, freezers: [simd_float4x4]
  /// How far the trailer's two wheels have turned, picture by picture.
  private let left, right: [Float]
  /// By act, or by act and thing where she does the same with either.
  private let hands: [String: [simd_float4x4]]

  private init() {
    func read<T: Decodable>(_ name: String, _ type: T.Type) -> T? {
      (try? Data(contentsOf: Resources.url("Closing/\(name).json"))).flatMap { try? JSONDecoder().decode(type, from: $0) }
    }
    let paths = read("Moves", [String: Path].self) ?? [:]
    func frames(_ name: String) -> [simd_float4x4] {
      (paths[name]?.frames ?? []).map { Boathouse.place(.init($0[0], $0[1], $0[2]), turn: $0[3], pitch: $0[4], roll: $0[5]) }
    }
    let way = frames("trailer").isEmpty ? [Boathouse.place(.init(-5.60, -8.60, 0.86), turn: -.pi / 2)] : frames("trailer")
    freezers = frames("freezer").isEmpty ? [Kiosk.place(1.72, -0.78, Kiosk.floor)] : frames("freezer")
    func turned(_ side: Float) -> [Float] {
      var all: [Float] = [0]
      for (a, b) in zip(way, way.dropFirst()) {
        let hub = SIMD4<Float>(side * 0.80, 0, 0.29, 1), step = b * hub - a * hub, ahead = b.columns.1
        all.append(all.last! - dot(step, ahead) / 0.29)
      }
      return all
    }
    trailers = way
    left = turned(-1)
    right = turned(1)
    let rows = read("Hands", Hands.self)?.rows ?? [:]
    func pose(_ q: [Float]) -> simd_float4x4 {
      var m = simd_float4x4(simd_quatf(ix: q[3], iy: q[4], iz: q[5], r: q[6]))
      m.columns.3 = .init(q[0], q[1], q[2], 1)
      return m
    }
    hands = rows.mapValues { $0.map(pose) }
  }
  private struct Hands: Decodable {
    let rows: [String: [[Float]]]
    init(from decoder: Decoder) throws {
      let all = try decoder.singleValueContainer().decode([String: Rows].self)
      rows = all.compactMapValues(\.rows)
    }
    /// The file also says when she takes hold and lets go, which is for whoever writes the scene.
    private struct Rows: Decodable {
      let rows: [[Float]]?
      init(from decoder: Decoder) throws { rows = try? decoder.singleValueContainer().decode([[Float]].self) }
    }
  }

  private static func at(_ all: [simd_float4x4], _ time: Double) -> simd_float4x4 {
    let x = Float(min(Double(all.count - 1), max(0, time * 30))), i = min(all.count - 1, Int(x)), j = min(all.count - 1, i + 1)
    guard i != j, x > Float(i) else { return all[i] }
    var m = simd_float4x4(simd_slerp(simd_quatf(all[i]), simd_quatf(all[j]), x - Float(i)))
    m.columns.3 = simd_mix(all[i].columns.3, all[j].columns.3, .init(repeating: x - Float(i)))
    return m
  }
  func trailer(at time: Double) -> (place: simd_float4x4, left: Float, right: Float) {
    let i = min(left.count - 1, max(0, Int(time * 30)))
    return (Self.at(trailers, time), left[i], right[i])
  }
  func freezer(at time: Double) -> simd_float4x4 { Self.at(freezers, time) }
  /// Where something Maj has been given is, while she does this. Once she has put it down it `stays`.
  func hand(_ thing: ClosingSequence.Thing, _ act: (String, Double)?, stays: Bool) -> simd_float4x4? {
    let own = thing == .cone ? ["maj.take", "maj.bin", "maj.stopped", "maj.smile", "maj.sill"] : ["maj.take", "maj.picture", "maj.keep"]
    guard let act, !stays || act.0 == own.last, own.contains(act.0) else { return hands[own.last!]?.last }
    guard let rows = hands["\(act.0).\(thing.rawValue)"] ?? hands[act.0], !rows.isEmpty else { return nil }
    let loops = ["maj.picture", "maj.stopped"].contains(act.0)
    return Self.at(rows, loops ? act.1.truncatingRemainder(dividingBy: Double(rows.count) / 30) : act.1)
  }
}

/// How high the beach lies. Tools/Closing/land.py writes the table.
struct Land: Decodable, Sendable {
  let west, south, step: Float
  let across: Int
  let heights: [Float]
  func callAsFunction(_ x: Float, _ y: Float) -> Float {
    let up = heights.count / across
    let a = min(Float(across) - 1.001, max(0, (x - west) / step)), b = min(Float(up) - 1.001, max(0, (y - south) / step))
    let (i, j) = (Int(a), Int(b)), (u, v) = (a - Float(i), b - Float(j))
    func at(_ i: Int, _ j: Int) -> Float { heights[j * across + i] }
    return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v
  }
  static let beach: Land = {
    guard let data = try? Data(contentsOf: Resources.url("Closing/Land.json")),
      let land = try? JSONDecoder().decode(Land.self, from: data)
    else { return Land(west: 0, south: 0, step: 1, across: 2, heights: [0.6, 0.6, 0.6, 0.6]) }
    return land
  }()
}
