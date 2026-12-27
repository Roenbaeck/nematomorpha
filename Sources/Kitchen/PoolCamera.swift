import simd
import Foundation

struct PoolShot: Equatable {
  enum Plate: String, CaseIterable {
    case stop = "Stop", doors = "Doors", still = "Still", coffee = "Coffee", pocket = "Pocket"
    case radio = "Radio", east = "East", west = "West"
    case near = "Near", middle = "Middle", far = "Far", desk = "Desk", exit = "Exit"
  }

  /// The same Cycles cameras project the depth tiles, starting blocks and phone.
  struct Camera: Decodable {
    let eye, at: SIMD3<Float>
    let lens: Float
    let number: SIMD2<Float>
    let blocks: [SIMD2<Float>]
    let display: SIMD3<Float>?
    /// The picture is a panorama from the same eye. How far it reaches to the left, right, below and
    /// above the line of sight, in radians.
    let around: SIMD4<Float>?

    /// The line of sight, and what is to the right and up of it.
    var axes: (forward: SIMD3<Float>, right: SIMD3<Float>, up: SIMD3<Float>) { Self.axes(at-eye) }
    static func axes(_ ahead: SIMD3<Float>) -> (forward: SIMD3<Float>, right: SIMD3<Float>, up: SIMD3<Float>) {
      let forward = simd_normalize(ahead), right = simd_normalize(simd_cross(forward, SIMD3(0, 0, 1)))
      return (forward, right, simd_cross(right, forward))
    }

    static func load() throws -> [String: Self] {
      var views = try JSONDecoder().decode([String: Self].self,
        from: Data(contentsOf: Resources.url("Pool/Views.json")))
      views["Radio"] = try JSONDecoder().decode(Self.self,
        from: Data(contentsOf: Resources.url("Pool/Radio.json")))
      guard views["Radio"]?.display != nil, views["Far"]?.blocks.count == 5,
            Plate.allCases.allSatisfy({ views[$0.rawValue] != nil }) else {
        throw CocoaError(.fileReadCorruptFile)
      }
      return views
    }
  }

  var plate: Plate
  let time: Float
  var face: SplashFace?
  var offset: Float = 0
  var zoom: Float = 1.04
  var pan: Float = 0
  var bob: Float = 0
  var shade: Float = 0
  var condensation: Float = 0
  var wipe: Float = 0
  var swim: ActCue?
  var follow: Float = 1.52
  var tracking: Bool { plate == .still || plate == .east || plate == .west }
  /// How far she turns her head from where the story looks, to the right and up, in radians.
  var look: SIMD2<Float> = .zero
  var turn: Float = 0
  var sip: Float = 0
  /// At the desk: seconds since she finished her question, and since he began his answer.
  var asked = 0.0
  var answer: Double?

  /// xy is the centre of the frame on the negative, zw its size. Both axes start top left.
  func crop(_ aspect: Float) -> SIMD4<Float> {
    let w = min(1, aspect/2) / zoom, h = min(1, 2/aspect) / zoom
    let x = pan + 0.0031*sin(time*0.81)
    let y = bob + 0.0036*sin(time*1.65)
    return .init(0.5 + min((1-w)/2, max((w-1)/2, x)),
                 0.5 + min((1-h)/2, max((h-1)/2, y)), w, h)
  }

  func screen(_ point: SIMD2<Float>, aspect: Float) -> SIMD2<Float> {
    let c = crop(aspect)
    return .init(0.5+(point.x-c.x)/c.z, 0.5+(point.y-c.y)/c.w)
  }

  func lens(_ view: Camera) -> Float { tracking ? 44 : view.lens }

  /// The live camera at the eye of the picture. The horizon stays level, however she turns.
  func sight(_ view: Camera, aspect: Float) -> (forward: SIMD3<Float>, right: SIMD3<Float>, up: SIMD3<Float>) {
    aim(view, look == .zero ? look : room(look, in: view, aspect: aspect))
  }

  private func aim(_ view: Camera, _ turn: SIMD2<Float>)
    -> (forward: SIMD3<Float>, right: SIMD3<Float>, up: SIMD3<Float>) {
    let ahead = simd_normalize((tracking ? SIMD3(follow, 1.29, 0.18) : view.at)-view.eye)
    let across = atan2(ahead.x, ahead.y)+turn.x, height = asin(ahead.z)+turn.y
    return Camera.axes(SIMD3(sin(across)*cos(height), cos(across)*cos(height), sin(height)))
  }

  /// Whether the panorama covers the whole frame after a turn of the head.
  private func room(in view: Camera, aspect: Float) -> ((SIMD2<Float>) -> Bool)? {
    guard let around = view.around else { return nil }
    let baked = view.axes, scale = 36/lens(view)
    // The slow sway of the camera has to fit as well.
    let half = SIMD2(min(1, aspect/2), min(1, 2/aspect))/zoom*0.5
      + SIMD2(abs(pan)+0.006, max(abs(bob), 0.014)+0.006)
    let edge = half*SIMD2(1, 0.5)*scale
    return { turn in
      let live = aim(view, turn)
      // The edges of the frame are curved in the panorama.
      for x in stride(from: Float(-1), through: 1, by: 0.25) {
        for y: Float in [-1, 0, 1] where y != 0 || abs(x) == 1 {
          let ray = simd_normalize(live.forward + live.right*x*edge.x + live.up*y*edge.y)
          let across = atan2(simd_dot(ray, baked.right), simd_dot(ray, baked.forward))
          let height = asin(simd_dot(ray, baked.up))
          if across < around.x || across > around.y || height < around.z || height > around.w { return false }
        }
      }
      return true
    }
  }

  private static func share(_ rounds: Int, _ fits: (Float) -> Bool) -> Float {
    if fits(1) { return 1 }
    var inside: Float = 0, outside: Float = 1
    for _ in 0..<rounds {
      let middle = (inside+outside)/2
      if fits(middle) { inside = middle } else { outside = middle }
    }
    return inside
  }

  /// A turn of the head, drawn in as far as the panorama asks when the story's own camera has moved.
  func room(_ turn: SIMD2<Float>, in view: Camera, aspect: Float) -> SIMD2<Float> {
    guard let fits = room(in: view, aspect: aspect) else { return .zero }
    return turn*Self.share(13) { fits(turn*$0) }
  }

  /// Turns her head from where it is. At the edge of the panorama she slides along it, and never goes
  /// further than the drag.
  func turned(_ from: SIMD2<Float>, by drag: SIMD2<Float>, in view: Camera, aspect: Float) -> SIMD2<Float> {
    guard let fits = room(in: view, aspect: aspect) else { return .zero }
    var at = room(from, in: view, aspect: aspect)
    let steps = min(80, max(1, (simd_length(drag)/0.03).rounded(.up)))
    let step = drag/steps
    for _ in 0..<Int(steps) {
      var best = SIMD2<Float>.zero, gain: Float = 0
      for angle: Float in [0, 0.12, -0.12, 0.35, -0.35, 0.7, -0.7, 1.1, -1.1, 1.4, -1.4] {
        let c = cos(angle), s = sin(angle)
        let way = SIMD2(step.x*c-step.y*s, step.x*s+step.y*c)*c
        guard simd_dot(way, step) > gain else { continue }
        let part = Self.share(6) { fits(at+way*$0) }
        if part*simd_dot(way, step) > gain { best = way*part; gain = part*simd_dot(way, step) }
        if angle == 0, part == 1 { break }
      }
      if gain == 0 { break }
      at += best
    }
    return at
  }

  /// Where a point of the picture as the story frames it lies in the live frame, before the crop.
  func framed(_ point: SIMD2<Float>, in view: Camera, aspect: Float) -> SIMD2<Float>? {
    let baked = view.axes, live = sight(view, aspect: aspect)
    let p = (point-0.5)*SIMD2(1, -0.5)*36/view.lens
    let ray = baked.forward + baked.right*p.x + baked.up*p.y
    let depth = simd_dot(ray, live.forward)
    guard depth > 0.05 else { return nil }
    return 0.5 + SIMD2(simd_dot(ray, live.right), -2*simd_dot(ray, live.up))*lens(view)/36/depth
  }

  /// The same point on screen, from 0 to 1. Nil when she looks away from it.
  func screen(_ point: SIMD2<Float>, in view: Camera, aspect: Float) -> SIMD2<Float>? {
    guard let p = framed(point, in: view, aspect: aspect).map({ screen($0, aspect: aspect) }),
          (0...1).contains(p.x), (0...1).contains(p.y) else { return nil }
    return p
  }
}

extension PoolSequence {
  var shot: PoolShot {
    var s = PoolShot(plate: .stop, time: Float(now))
    func ease(_ a: Double, _ b: Double, _ t: Double? = nil) -> Float {
      PierCue.ease(a, b, t ?? elapsed)
    }
    let voice = track.line?.voice
    let clock = now - (voice?.since ?? now)
    func portrait(_ gaze: Float, _ worry: Float, _ lean: Float) -> SplashFace {
      .init(now: now, time: clock, line: voice?.name, gaze: gaze, worry: worry, lean: lean,
            phone: step == .heard ? 0.6 : step == .question ? ease(25, 30) : 0)
    }
    if showingPhone {
      s.plate = .radio
      s.zoom = 1.012
      s.shade = 0.65*(1-ease(0, 0.44, playhead + (step == .interview ? elapsed : 0)))
      return s
    }
    switch step {
    case .interview: break
    case .stop, .texts:
      s.shade = 1-ease(0, 1.3, now)
      s.zoom = 1.012+0.036*ease(0, 8, now)
    case .doors:
      s.plate = .doors
      s.zoom = 1.01+0.057*ease(0, 2.4)
      s.bob = sin(Float(elapsed)*11)*0.007*(1-ease(0.74, 1.82))
      s.pan = comparing ? 0.06 : 0
      s.shade = 0.62*(1-ease(0, 0.52))
    case .still, .closer:
      s.plate = .still
      if step == .still {
        s.swim = ActCue(act: "start", time: 0)
        s.shade = 1-ease(0, 1.26)
        s.zoom = 1.015
      } else {
        let lap = elapsed - Self.pushOff
        s.swim = lap < 0 ? ActCue(act: "start", time: max(0, 0.8+lap)) : ActCue(act: "lap", time: lap)
        s.turn = ease(0.6, 1.1) - ease(1.13, 1.9)
        // Follow at swimming speed, easing into the pan and letting her
        // swim out of frame as the player turns towards the machine.
        let u = min(6.3, Float(elapsed))
        let travel = u < 2 ? u*u*0.25 : u < 4.3 ? u-1 : 4.3-pow(6.3-u, 2)*0.25
        s.follow += travel*1.12
        s.zoom = 1.015 + 0.41*ease(0, 5.2)
      }
    case .machine, .drink, .change, .question, .heard:
      s.plate = .coffee
      s.offset = 0.253
      var gaze: Float = 0.24
      var worry: Float = 0.18
      var lean: Float = 0.06
      if step == .machine {
        s.shade = 0.78*(1-ease(0, 0.51))
        gaze = 1.03 - 0.85*ease(0, 0.58, now - (spokenAt ?? now))
      } else if step == .drink {
        s.sip = ease(1.45, 2.95) - ease(3.64, 4.65)
        gaze = 0.92*(ease(0.6, 1.62)-ease(4.09, 5.41))
        worry = 0.26+0.565*(ease(3.54, 4.52)-ease(5.34, 6.32))
        lean = 0.38*s.sip
      } else if step == .change {
        gaze = 0.99-0.8*ease(0.91, 2.41)
      } else if step == .heard {
        gaze = 0.92-0.8*ease(0.57, 1.9)
        worry = 0.75
        lean = 0.37
        s.shade = 0.78*(1-ease(0, 0.55))
      } else {
        gaze = 0.21 + 0.73*(ease(2, 4)-ease(7.8, 9.2))
        gaze += 0.68*(ease(14, 15.6)-ease(18.6, 20.2)) + 0.69*ease(26, 30)
        lean = 0.32*ease(2, 8.3)
        worry = 0.43 + 0.25*ease(12, 14)
      }
      s.face = portrait(gaze, worry, lean)
    case .pocket:
      s.plate = .pocket
      s.shade = 0.8*(1-ease(0, 0.62))
      s.zoom = 1.02+0.11*ease(0, 1.73)
    case .window:
      var far = window == .far
      if walking {
        let along = inView+3.92
        if along > 0.75 && along < 3.34 {
          s.plate = .middle
          s.zoom = 1.26
          s.pan = (far ? 1 : -1) * (ease(0.75, 3.34, along)*0.204-0.102)
          s.swim = ActCue(act: "lap", time: (far ? 10 : 24)+along)
        } else if along <= 0.75 { far.toggle() }
        s.shade = max(1-ease(0, 0.48, abs(along-0.75)), 1-ease(0, 0.52, abs(along-3.34)))
        s.bob = sin(Float(along)*11)*0.012
      } else if walkedAt == nil { s.shade = 0.84*(1-ease(0, 0.87)) }
      if s.plate != .middle {
        s.plate = far ? .far : .near
        // Pull back to include every block if the number was read first.
        let read = lastRead.map { ease(0, 1.34, now-$0) * (1-ease(2.42, 3.81, now-$0)) } ?? 0
        s.zoom = 1.04 + 0.19*read
        s.pan = far ? -0.02 : 0
        s.bob += far ? 0.043*read : 0
        s.condensation = 0.83
        if progress.wiped.contains(far ? .far : .near) {
          s.wipe = wipedAt.map { ease(0.11, 1.48, now-$0) } ?? 1
        }
        // She swims on in the window being left until the picture has gone dark.
        let since = walking && inView+3.92 <= 0.75 ? enteredBefore : entered
        let phase = (now - since) + (far ? 5 : 39.5)
        s.swim = ActCue(act: "lap", time: phase)
      }
    case .following:
      // One uninterrupted length. Cross the uprights on footsteps. Each
      // new eye looks at the same swimmer at the same instant in the lane.
      let phase = elapsed+19.2
      let x = Float(18.9 - (phase-26)*1.107)
      s.swim = ActCue(act: "lap", time: phase)
      s.shade = 1-ease(0, 0.74)
      for cut in [5.4, 12.2, 19.45] {
        s.shade = max(s.shade, 1-ease(0, 0.34, abs(elapsed-cut)))
      }
      s.bob = sin(Float(elapsed)*11)*0.007
      if elapsed < 5.4 {
        s.plate = .far
        s.condensation = 0.71
        s.wipe = progress.wiped.contains(.far) ? 1 : 0
      } else if elapsed < 19.45 {
        let east = elapsed < 12.2
        let center: Float = east ? 17 : 9
        s.plate = east ? .east : .west
        s.follow = center + max(-3.3, min(3.3, x-center-0.21))
        s.zoom = 1.085
      } else {
        s.plate = .near
        s.condensation = 0.91
      }
    case .destination, .matched:
      s.plate = .near
      let read = lastRead.map { ease(0, 1.34, now-$0) } ?? (step == .matched ? 1 : 0)
      s.zoom = 1.04+0.21*read
      s.pan = -0.03*read
      s.condensation = 0.91
      if progress.wiped.contains(.near) {
        s.wipe = wipedAt.map { ease(0.11, 1.48, now-$0) } ?? 1
      }
      s.swim = ActCue(act: "lap", time: 19.2+Self.crossing+(now-entered))
    case .desk:
      s.plate = .desk
      s.shade = 0.88*(1-ease(0, 0.99))
      s.asked = elapsed - 1.54 - (track.script["ask"]?.seconds ?? 4.68)
      s.answer = track.voices.last { $0.name == "desk" }.map { now - $0.since }
    case .outside, .memory, .reply, .end:
      s.plate = .exit
      s.offset = -0.117
      let reply = step == .reply
      let gaze: Float
      if step == .memory {
        gaze = 0.76 - 0.67*ease(1.3, 3.9) + 0.51*(ease(5.7, 7.3)-ease(8.7, 10.1))
      } else {
        gaze = reply ? 0.09+0.6*ease(3.08, 4.14) : 0.32+0.44*ease(0.43, 2.12)
      }
      s.face = portrait(gaze, reply ? 0.58 : 0.84, 0.47)
      if step == .outside { s.shade = 0.92*(1-ease(0, 1.24)) }
      if reply { s.shade = ease(-0.74, 1.3, now-leaving) }
      if finished { s.shade = 1; s.face = nil }
    }
    if let swim = s.swim, swim.act == "lap", step != .closer {
      s.turn = 1 - ease(0, 0.87, abs(swim.time.remainder(dividingBy: 22)))
    }
    if s.plate == facing { s.look = gaze }
    return s
  }
}
