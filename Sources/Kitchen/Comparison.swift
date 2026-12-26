import Foundation
import simd

/// All decisions refer to a frame of the original 1600 × 900 take. The filmstrip, the two
/// magnified views and the taps use the same coordinates, including on wider phones.
enum JumpComparison {
  enum Detail: String, Equatable { case hatch, elin, elsewhere }
  enum Result: String, Equatable { case found, closing, noise, both }

  static let lift = 120
  // Tools/Opening/motion.py plants her last step until GO = 10.12 s.
  static let airborne = 304...327
  static let comparison = lift..<airborne.lowerBound
  static let favourite = 315
  static let hatch = SIMD2<Float>(0.231, 0.284)
  static let replayStart = 3.40
  static let replayEnd = 12.32

  /// Project the original performance through the camera that made the recording. Keep
  /// only the screen positions, so moving arms and feet count without a large rectangle
  /// of empty boards following the runner. No beach models have to load in the kitchen.
  private static let joints: [[SIMD2<Float>]] = {
    guard let motion = try? PierPerformance(Data(contentsOf: Resources.url("Pier/Motion.bin")),
                                           index: Data(contentsOf: Resources.url("Pier/Motion.json")))
    else { return [] }
    let rig = Skeleton(rest: motion.rest)
    return (0..<PierFilm.count).map { frame in
      let shot = PierShot(take: PierFilm.time(frame))
      let camera = shot.sight(aspect: 16/9)
      return rig.places(motion.pose(shot.cues)).compactMap { joint in
        camera.point(joint).map { $0 * SIMD2(0.5,-0.5) + 0.5 }
      }
    }
  }()

  static var hasMotion: Bool { joints.count == PierFilm.count }

  static func figure(_ frame: Int) -> SIMD2<Float> {
    guard joints.indices.contains(frame), let centre = joints[frame].first else {
      return .init(0.65, 0.53)
    }
    return centre
  }

  /// In the enlarged view follow the run but absorb the vertical bob of her stride.
  static func follow(_ frame: Int) -> SIMD2<Float> {
    var x: Float = 0
    for i in -6...6 { x += figure(max(0, min(PierFilm.count-1, frame+i))).x }
    return .init(x/13, 0.58)
  }

  static func detail(_ p: SIMD2<Float>, at frame: Int) -> Detail {
    let hatchOffset = abs(p - hatch)
    if hatchOffset.x <= 0.092, hatchOffset.y <= 0.124 { return .hatch }
    if joints.indices.contains(frame) {
      for (joint, point) in joints[frame].enumerated() {
        let delta = p - point
        // Her head extends above its pivot, and the torso is wider than a forearm.
        let width: Float = joint <= 4 ? 0.061 : 0.039
        let radius = SIMD2<Float>(width, joint == 4 ? 0.096 : 0.074)
        if simd_length_squared(delta / radius) <= 1 { return .elin }
      }
    }
    return .elsewhere
  }

  static func compare(_ first: Detail, _ second: Detail, at frame: Int) -> Result {
    if frame >= airborne.lowerBound { return .noise }
    if frame < lift && (first == .hatch || second == .hatch) { return .closing }
    guard comparison.contains(frame),
          first == .hatch && second == .elin || first == .elin && second == .hatch
    else { return .both }
    return .found
  }

  /// Destination rectangle of the full image and the source crops for the slow view.
  /// Origin is top left. All coordinates are fractions of the respective picture.
  struct Viewport: Equatable {
    let full, left, right: SIMD4<Float>
    let split: Bool
    init(frame: Int, aspect: Float, split: Bool) {
      self.split = split
      let movie: Float = 16 / 9
      let w = min(1, movie / aspect), h = min(1, aspect / movie)
      full = .init((1-w)/2, (1-h)/2, w, h)
      func crop(at centre: SIMD2<Float>, height: Float) -> SIMD4<Float> {
        let w = min(1, height * 0.5 * aspect / movie)
        return .init(min(1-w, max(0, centre.x-w/2)), min(1-height, max(0, centre.y-height/2)), w, height)
      }
      left = crop(at: hatch, height: 0.50)
      right = crop(at: JumpComparison.follow(frame), height: 0.76)
    }

    func screenPoint(_ p: SIMD2<Float>, right isRight: Bool) -> SIMD2<Float> {
      if split {
        let rect = isRight ? right : left
        return .init((p.x-rect.x)/rect.z*0.5 + (isRight ? 0.5 : 0), (p.y-rect.y)/rect.w)
      }
      return .init(full.x + full.z*p.x, full.y + full.w*p.y)
    }

    /// The point in the original image, regardless of which half of the glass was tapped.
    func filmPoint(_ p: SIMD2<Float>) -> SIMD2<Float>? {
      if split {
        let rect = p.x < 0.5 ? left : right
        return .init(rect.x + rect.z * (p.x * 2 - (p.x < 0.5 ? 0 : 1)), rect.y + rect.w * p.y)
      }
      let q = SIMD2((p.x-full.x)/full.z, (p.y-full.y)/full.w)
      guard (0...1).contains(q.x), (0...1).contains(q.y) else { return nil }
      return q
    }
  }

  static func description(_ frame: Int) -> String {
    switch frame {
    case 0..<11: "Elin is adjusting her goggles."
    case 11..<79: "The painted sun swings down."
    case 79..<120: "The hatch has stopped partway."
    case 120..<172: "The yellow panel is rising."
    case 172..<205: "The hatch is open. Elin is still."
    case 205..<261: "Elin backs up along the boards."
    case 261..<304: "Elin is running along the pier."
    case airborne: "Both feet are in the air."
    case 328..<391: "Spray covers the water."
    default: "Elin is coming back up."
    }
  }
}
