import Foundation
import simd

/// One stretch of Elin's performance at one instant. Waiting and greeting are recorded
/// facing straight ahead and can be turned towards the player. The rest happens on the pier.
struct PierCue: Sendable, Equatable {
  enum Scene: String, Sendable { case take, idle, greet, follow, across }
  var scene: Scene
  var time: Double
  var heading: Float = 0
  /// How much of this covers what came before it.
  var share: Float = 1

  static let greeting = 3.25
  /// Her heading when the player arrives, has passed her, and stands ready to film.
  static let out: Float = -0.125
  static let past: Float = -2.826
  static let ready: Float = 1.96

  static func ease(_ a: Double, _ b: Double, _ x: Double) -> Float {
    let k = Float(min(1, max(0, (x - a) / (b - a))))
    return k * k * (3 - 2 * k)
  }
  func shared(_ share: Float) -> PierCue {
    var cue = self
    cue.share = share
    return cue
  }

  /// "They’re prescription now", and then she waits.
  static func arrival(spoken: Double, now: Double) -> [PierCue] {
    let wait = PierCue(scene: .idle, time: now, heading: out)
    guard (0..<greeting).contains(spoken) else { return [wait] }
    return [
      wait,
      PierCue(
        scene: .greet, time: spoken, heading: out,
        share: ease(0, 0.35, spoken) * (1 - ease(2.55, greeting, spoken))),
    ]
  }
  /// She has turned to the player and settles back into waiting.
  static func waiting(after turn: Scene, for waited: Double, now: Double) -> [PierCue] {
    [
      PierCue(scene: turn, time: PierSequence.walkDuration),
      PierCue(
        scene: .idle, time: now, heading: turn == .follow ? past : ready,
        share: ease(0, 0.7, waited)),
    ]
  }
  /// A single shot without a history, as the capture tool and the tests ask for it.
  static func still(take: Double, walk: Double, clock: Double, speaking: Double) -> [PierCue] {
    if take >= 0 { return [PierCue(scene: .take, time: take)] }
    switch walk {
    case ...0: return arrival(spoken: speaking, now: clock)
    case ..<1: return [PierCue(scene: .follow, time: walk * PierSequence.walkDuration)]
    case 1: return [PierCue(scene: .idle, time: clock, heading: past)]
    case ..<2: return [PierCue(scene: .across, time: (walk - 1) * PierSequence.walkDuration)]
    default: return [PierCue(scene: .idle, time: clock, heading: ready)]
    }
  }
}

/// The recorded poses, and everything between them. Each pose is 27 skinning matrices and
/// a last one that carries the swing of her hair.
struct PierPerformance {
  typealias Pose = [simd_float4x4]
  private struct Index: Decodable {
    let rate: Double
    let sections: [String: [Int]]
    let rest: [SIMD3<Float>]
  }
  static let joints = 27
  private static let parents: [Int] = {
    let side = [2, 5, 6, 6, 7, 9, 10, 0, 12, 13, 14]
    return [-1, 0, 1, 2, 3] + side + side.map { $0 >= 5 ? $0 + 11 : $0 }
  }()
  /// Knees, ankles and toes. Their place on the boards matters more than their reach.
  private static let planted: Set<Int> = [13, 14, 15, 24, 25, 26]
  private static let legs = planted.union([12, 23])
  private static let home = SIMD3<Float>(0.14, 9.65, 0)
  private let index: Index
  private let poses: Pose
  /// Where every joint sits before any pose is applied.
  var rest: [SIMD3<Float>] { index.rest }

  init(_ data: Data, index: Data) throws {
    self.index = try JSONDecoder().decode(Index.self, from: index)
    let stride = (Self.joints + 1) * MemoryLayout<simd_float4x4>.stride
    let count = self.index.sections.values.map { $0[1] }.reduce(0, +)
    guard self.index.rest.count == Self.joints, data.count == count * stride,
      self.index.sections["take"]?[1] == PierFilm.count + 1
    else { throw CocoaError(.fileReadCorruptFile) }
    poses = data.withUnsafeBytes { Array($0.bindMemory(to: simd_float4x4.self)) }
  }

  private func frame(_ i: Int) -> ArraySlice<simd_float4x4> {
    poses[(i * (Self.joints + 1))..<((i + 1) * (Self.joints + 1))]
  }

  /// Turns every joint against its parent and rebuilds the body from the pelvis up, so limbs
  /// keep their length and arms take a path that shoulders allow. Legs answer to the boards.
  func blend(_ a: Pose, _ b: Pose, _ share: Float) -> Pose {
    if share <= 0 { return a }
    if share >= 1 { return b }
    var out = a
    var place = [SIMD3<Float>](repeating: .zero, count: Self.joints)
    var turn = [simd_float3x3](repeating: matrix_identity_float3x3, count: Self.joints)
    func point(_ m: simd_float4x4, _ p: SIMD3<Float>) -> SIMD3<Float> {
      let q = m * SIMD4(p, 1)
      return SIMD3(q.x, q.y, q.z)
    }
    for j in 0..<Self.joints {
      let rest = index.rest[j]
      let parent = Self.parents[j]
      var from = simd_quatf(a[j])
      var to = simd_quatf(b[j])
      if parent >= 0 && !Self.legs.contains(j) {
        from = simd_quatf(a[parent]).inverse * from
        to = simd_quatf(b[parent]).inverse * to
        turn[j] = turn[parent] * simd_float3x3(simd_slerp(from, to, share))
      } else {
        turn[j] = simd_float3x3(simd_slerp(from, to, share))
      }
      if parent < 0 || Self.planted.contains(j) {
        place[j] = simd_mix(point(a[j], rest), point(b[j], rest), SIMD3(repeating: share))
      } else {
        place[j] = place[parent] + turn[parent] * (rest - index.rest[parent])
      }
      let r = turn[j]
      out[j] = simd_float4x4(
        SIMD4(r.columns.0, 0), SIMD4(r.columns.1, 0), SIMD4(r.columns.2, 0),
        SIMD4(place[j] - r * rest, 1))
    }
    let hair = Self.joints
    out[hair].columns.0 = simd_mix(a[hair].columns.0, b[hair].columns.0, SIMD4(repeating: share))
    return out
  }

  func pose(_ cue: PierCue) -> Pose {
    let section = index.sections[cue.scene.rawValue]!
    let loops = cue.scene == .idle
    var at = cue.time * index.rate
    let count = Double(section[1])
    if loops {
      at = at.truncatingRemainder(dividingBy: count)
      if at < 0 { at += count }
    } else {
      at = min(count - 1, max(0, at))
    }
    let i = Int(at)
    let next = loops ? (i + 1) % section[1] : min(i + 1, section[1] - 1)
    let here = Array(frame(section[0] + i))
    let part = Float(at - Double(i))
    var pose = part < 0.001 ? here : blend(here, Array(frame(section[0] + next)), part)
    if cue.scene == .idle || cue.scene == .greet {
      let c = cos(cue.heading)
      let s = sin(cue.heading)
      let stand = simd_float4x4(
        SIMD4(c, s, 0, 0), SIMD4(-s, c, 0, 0), SIMD4(0, 0, 1, 0), SIMD4(Self.home, 1))
      for j in pose.indices { pose[j] = stand * pose[j] }
    }
    return pose
  }

  func pose(_ cues: [PierCue]) -> Pose {
    // Nothing underneath a complete cue can be seen.
    let first = cues.lastIndex { $0.share >= 1 } ?? cues.startIndex
    var result = pose(cues[first])
    for cue in cues[(first + 1)...] where cue.share > 0 {
      result = blend(result, pose(cue), cue.share)
    }
    return result
  }
}
