import simd
import Foundation

struct PoolShot: Equatable {
  enum Plate: String, CaseIterable {
    case stop = "Stop", doors = "Doors", still = "Still", coffee = "Coffee", pocket = "Pocket"
    case near = "Near", middle = "Middle", far = "Far", desk = "Desk", exit = "Exit"
  }

  /// Exported with each Cycles camera, including both points the player can pick out.
  struct Camera: Decodable {
    let eye, at: SIMD3<Float>
    let lens: Float
    let number, ladder: SIMD2<Float>
    static func load() throws -> [String: Self] {
      let views = try JSONDecoder().decode([String: Self].self,
        from: Data(contentsOf: Resources.url("Pool/Views.json")))
      guard Plate.allCases.allSatisfy({ views[$0.rawValue] != nil }) else {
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
  var swim = SIMD4<Float>.zero   // head, direction, prone fraction, stroke clock
  var turn: Float = 0
  var sip: Float = 0
  var glance: Float = 0
  var mouth: Float = 0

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
      .init(now: now, time: clock, line: voice?.name, gaze: gaze, worry: worry, lean: lean, phone: 0)
    }
    switch step {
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
        s.swim = .init(0.56, 1, 0, 0)
        s.shade = 1-ease(0, 1.26)
        s.pan = -0.02
      } else {
        let t = max(0, Float(elapsed)-0.85)
        s.swim = .init(0.56+min(t*1.22, 23.9), 1, ease(0.76, 1.56), t)
        s.zoom = 1.04 + 0.28*ease(0, 1.86)
        s.pan = -0.078*(1-ease(1.37, 3.92)) + 0.10*ease(3, 5)
        s.bob = 0.04*ease(0, 1.61)
      }
    case .machine, .drink, .change, .question:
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
      } else {
        gaze = 0.21+0.73*(ease(1.77, 3.11)-ease(4.6, 6.2))
        lean = 0.32*ease(2, 8.3)
        worry = 0.57
      }
      s.face = portrait(gaze, worry, lean)
    case .pocket:
      s.plate = .pocket
      s.shade = 0.8*(1-ease(0, 0.62))
      s.zoom = 1.02+0.11*ease(0, 1.73)
    case .window, .photograph, .ladder, .matched:
      let t = inView
      var far = window == .far
      if walking {
        let along = t+3.92
        if along > 0.75 && along < 3.34 {
          s.plate = .middle
          s.zoom = 1.26
          s.pan = (fromFar ? -1 : 1) * (ease(0.75, 3.34, along)*0.204-0.102)
          s.swim = .init(16+Float(along)*1.12, 1, 1, Float(along)+7)
        } else if along <= 0.75 { far = fromFar }
        s.shade = max(1-ease(0, 0.48, abs(along-0.75)), 1-ease(0, 0.52, abs(along-3.34)))
        s.bob = sin(Float(along)*11)*0.012
      } else if walkedAt == nil && step == .window { s.shade = 0.84*(1-ease(0, 0.87)) }
      if s.plate != .middle {
        s.plate = far ? .far : .near
        let lookingForRail = step == .ladder || step == .matched
        let read = lastRead.map { ease(0, 1.34, now-$0) } ?? 0
        s.zoom = 1.06 + (lookingForRail ? 0.17 : 0.26*read)
        s.pan = !far && lookingForRail ? -0.09 : -0.04*read
        s.bob += far ? 0.043*read : 0
        s.condensation = lookingForRail ? 0.24 : 0.89
        let side: Window = far ? .far : .near
        if progress.wiped.contains(side) {
          s.wipe = wipedAt.map { ease(0.11, 1.48, now-$0) } ?? 1
        }
        // Catch the turn at the blocks even after taking a long time over the first sign.
        // On repeated lengths the swimmer returns without waiting for a tap.
        let phase = Float(((now - entered) + (far ? 42.6 : 32)).truncatingRemainder(dividingBy: 44))
        let sinceTurn = phase > 22 ? phase-44 : phase
        let x = (24.49 - abs(sinceTurn)*1.087)
        let distance = min(abs(sinceTurn), 22-abs(sinceTurn))
        s.turn = 1 - PierCue.ease(0, 0.87, Double(distance))
        s.swim = .init(x, sinceTurn > 0 ? -1 : 1, 1, phase)
      }
    case .desk:
      s.plate = .desk
      s.shade = 0.88*(1-ease(0, 0.99))
      s.mouth = track.mouth("attendant")
      let response = (track.script["ask"]?.seconds ?? 4.68) + 1.54
      s.glance = ease(response-0.29, response+0.46) - ease(response+1.23, response+1.86)
    case .outside, .reply, .end:
      s.plate = .exit
      s.offset = -0.117
      let reply = step == .reply
      let gaze = reply ? 0.09+0.6*ease(3.08, 4.14) : 0.85-0.71*ease(1.47, 3.81)+0.41*ease(6, 8)
      s.face = portrait(gaze, reply ? 0.58 : 0.84, 0.47)
      if step == .outside { s.shade = 0.92*(1-ease(0, 1.24)) }
      if reply { s.shade = ease(-0.74, 1.3, now-leaving) }
      if finished { s.shade = 1; s.face = nil }
    }
    return s
  }
}
