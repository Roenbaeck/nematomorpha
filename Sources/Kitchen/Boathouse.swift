import Foundation
import simd

/// The places and the moving things of Tools/Boathouses/README.md, in metres. Positive y points out into the
/// lake.
enum Boathouse {
  /// The hinges of Nils's two doors, and how far they open.
  static let west = SIMD3<Float>(4.80, -7.60, 0.52), east = SIMD3<Float>(7.60, -7.60, 0.52)
  static let wide: Float = 112 * .pi / 180
  /// The leaf from its hinge to its free edge, and the handle on it.
  static let leaf: Float = 1.39
  static let grip = SIMD3<Float>(1.22, 0, 1.02)

  /// A thing turned about the vertical, then tipped forwards and to the side in its own frame.
  static func place(_ at: SIMD3<Float>, turn: Float = 0, pitch: Float = 0, roll: Float = 0) -> simd_float4x4 {
    let q = simd_quatf(angle: turn, axis: .init(0, 0, 1)) * simd_quatf(angle: pitch, axis: .init(1, 0, 0))
      * simd_quatf(angle: roll, axis: .init(0, 1, 0))
    var m = simd_float4x4(q)
    m.columns.3 = .init(at, 1)
    return m
  }

  /// The wheels where the trailer is, turned as far as it has rolled.
  static func wheels(_ trailer: simd_float4x4, left: Float = 0, right: Float = 0) -> [String: simd_float4x4] {
    [
      "wheelleft": trailer * place(.init(-0.80, 0, 0.29), pitch: left),
      "wheelright": trailer * place(.init(0.80, 0, 0.29), pitch: right),
    ]
  }

  /// The oar in the corner by the east doorpost, blade down, leaning this far to the east.
  static func oar(leaning a: Float) -> simd_float4x4 {
    var m = simd_float4x4(simd_quatf(angle: a, axis: .init(0, 1, 0)) * simd_quatf(angle: .pi / 2, axis: .init(1, 0, 0)))
    m.columns.3 = .init(7.80, -7.38, 0.52, 1)
    return m
  }

  /// The rowing boat, with its side against the tyre on the stage.
  static let boat = SIMD3<Float>(6.34, -0.35, 0)

  /// Everything where the scene finds it. The doors are shut, and the drawbar points at them.
  static let still: [String: simd_float4x4] = {
    let trailer = place(.init(6.75, -4.35, 0.50), turn: .pi + 9 * .pi / 180)
    var all = [
      "doorwest": place(west), "dooreast": place(east), "trailer": trailer,
      "boat": place(boat, turn: .pi),
      "oar": oar(leaning: 5 * .pi / 180),
    ]
    all.merge(wheels(trailer)) { $1 }
    return all
  }()
}

extension Boathouse {
  /// How high the ground lies, or the floor of Nils's shed.
  static func ground(_ x: Float, _ y: Float) -> Float {
    if x > 4.0, x < 8.4, y > -7.6 {
      return x < 5.45 && y > -2.4 ? 0.42 : 0.50
    }
    let line: [(Float, Float)] = [(-30, 1.90), (-17, 0.95), (-13, 0.75), (-8, 0.55), (-1.6, 0.28), (-0.4, 0.08)]
    guard let k = line.indices.dropFirst().first(where: { y < line[$0].0 }) else { return 0.08 }
    let (a, b) = (line[k - 1], line[k])
    return a.1 + (b.1 - a.1) * min(1, max(0, (y - a.0) / (b.0 - a.0)))
  }
  /// The eye of somebody standing there.
  static func eye(_ x: Float, _ y: Float) -> SIMD3<Float> { .init(x, y, ground(x, y) + 1.525) }

  static func door(_ hinge: SIMD3<Float>, turned: Float, lifted: Float = 0) -> simd_float4x4 {
    place(hinge + .init(0, 0, lifted), turn: turned)
  }
}

/// One leaf of the big doors in the player's hand. It is stuck in the gravel until somebody lifts it a little.
struct DoorPull: Equatable {
  /// Where the gravel stops it, and where the other leaf comes loose as well, in radians.
  static let caught: Float = 2.5 * .pi / 180, free: Float = 11 * .pi / 180
  /// How far the finger has to go up for it to lift, in heights of the picture.
  static let lift: Float = 0.06
  private(set) var turned: Float = 0
  private(set) var lifted = false
  /// How far it has been raised so far, from 0 to 1.
  private(set) var raised: Float = 0
  /// It has met the gravel at least once.
  private(set) var met = false
  /// The finger: where the leaf was when it came down, and how far down it has been.
  private var from: Float?
  private var lowest: Float = 0
  private var began: Float = 0
  /// Taps do one step each, by themselves.
  private var goal: Float?

  var held: Bool { from != nil }
  var open: Bool { turned >= Self.free }

  /// A finger draws: this far down since it touched the handle.
  mutating func draw(_ down: Float) {
    if from == nil { (from, lowest, began) = (turned, down, down) }
    goal = nil
    lowest = max(lowest, down)
    if !lifted {
      turned = max(turned, min(max(Self.caught, from!), from! + max(0, down) * 0.55))
      if turned >= Self.caught {
        met = true
        if lowest - down >= Self.lift { (lifted, began) = (true, down) }
      }
    } else {
      began = min(began, down)
      turned = max(turned, min(Self.free, max(from!, Self.caught) + max(0, down - began) * 0.75))
    }
  }
  /// The finger lets go, and the leaf comes down where it is.
  mutating func release() {
    from = nil
    lifted = false
  }
  /// The next step without drawing: pull, lift, pull.
  mutating func step() {
    guard goal == nil, from == nil else { return }
    if !met { goal = Self.caught } else if !lifted { lifted = true } else { goal = Self.free }
  }
  mutating func advance(by dt: Float) {
    raised += (lifted ? 1 : -1) * dt / 0.35
    raised = min(1, max(0, raised))
    guard let goal else { return }
    turned = min(goal, turned + dt * (goal > Self.caught ? 0.14 : 0.10))
    if turned >= goal {
      met = true
      self.goal = nil
    }
  }
}

/// The trailer on its way out, drawn by its handle. The axle follows the handle as that of any cart does.
struct Haul: Equatable {
  /// From the axle to the handle, and to the outer edge of a wheel.
  static let bar: Float = 2.55, side: Float = 0.88
  static let pace: Float = 0.62
  /// Where the axle stops at the edge of the road.
  static let goal: Float = -12.55
  private(set) var axle = SIMD2<Float>(6.75, -4.35)
  private(set) var handle: SIMD2<Float>
  /// Where the player wants the handle, from west to east.
  private(set) var wish: Float
  private(set) var speed: Float = 0
  /// Metres rolled, and how far each wheel has turned.
  private(set) var rolled: Float = 0
  private(set) var wheels = SIMD2<Float>.zero
  /// A wheel stands against the east doorpost. The trailer stands too far over for the west one to be in its way.
  private(set) var stuck = false
  /// Nils has set it straight, and nothing stops it any more.
  private(set) var eased = false

  init() {
    let a: Float = 9 * .pi / 180
    handle = axle + Self.bar * SIMD2(sin(a), -cos(a))
    wish = handle.x
  }
  /// At the edge of the road, where it is left.
  static let there: Haul = {
    var haul = Haul()
    haul.axle = .init(6.0, goal)
    haul.handle = .init(6.0, goal - bar)
    haul.wish = 6.0
    haul.eased = true
    return haul
  }()

  var done: Bool { axle.y <= Self.goal }
  /// Which way the drawbar points.
  var ahead: SIMD2<Float> { simd_normalize(handle - axle) }
  /// From the middle of the axle to the player's right-hand side of the picture, which is east.
  private var across: SIMD2<Float> { .init(-ahead.y, ahead.x) }
  /// The outer edges of the wheels.
  var edges: (west: Float, east: Float) { (axle.x - Self.side * across.x, axle.x + Self.side * across.x) }
  /// The east wheel would meet its post if everything went on like this.
  var threat: Bool {
    guard !eased, axle.y > -7.2 else { return false }
    // The axle comes over to where the handle is, a part of the way for every metre it rolls.
    let part = 1 - exp((-7.26 - axle.y) / Self.bar)
    return axle.x + (handle.x - axle.x) * part + Self.side > 7.56
  }

  mutating func steer(_ by: Float) {
    guard !stuck else { return }
    wish = min(7.15, max(5.35, wish + by))
  }
  /// The oar is out of the way. Nils moves the back of it over.
  mutating func ease() {
    stuck = false
    eased = true
    wish = 6.20
  }
  mutating func advance(by dt: Float) {
    guard !stuck, !done else {
      speed = 0
      return
    }
    if eased, axle.y > -8.0, edges.east > 7.54 {
      // By hand, a little at a time, until the wheel is clear of the post. Only then does it roll on.
      axle.x -= 0.22 * dt
      axle = handle - Self.bar * ahead
      speed = 0
      return
    }
    speed = min(Self.pace, speed + dt * 0.7)
    // It slows down before the road.
    let left = axle.y - Self.goal
    if left < 0.5 { speed = min(speed, max(0.12, Self.pace * left / 0.5)) }
    if handle.y < -11.2 { wish += (6.0 - wish) * min(1, dt * 0.9) }
    let step = speed * dt, before = (axle, across)
    handle.y -= step * abs(ahead.y)
    let over = 0.55 * speed / Self.pace * dt
    handle.x += min(over, max(-over, wish - handle.x))
    axle = handle - Self.bar * ahead
    rolled += step
    for (k, side) in [Float(-1), 1].enumerated() {
      let was = before.0 + before.1 * side * 0.80, now = axle + across * side * 0.80
      wheels[k] -= simd_distance(was, now) / 0.29
    }
    // The posts stand at y −7.6, and a tyre reaches 29 cm ahead of the axle.
    guard !eased, axle.y < -7.26, axle.y > -7.95 else { return }
    if edges.east > 7.60 { (stuck, speed) = (true, 0) }
  }
  /// The trailer as it stands on the ground.
  var place: simd_float4x4 {
    let (a, h) = (Boathouse.ground(axle.x, axle.y), Boathouse.ground(handle.x, handle.y))
    return Boathouse.place(.init(axle, a), turn: atan2(-ahead.x, ahead.y), pitch: atan2(h - a, Self.bar) * 0.6)
  }
  var moves: [String: simd_float4x4] {
    var all = Boathouse.wheels(place, left: wheels.y, right: wheels.x)
    all["trailer"] = place
    return all
  }
}
