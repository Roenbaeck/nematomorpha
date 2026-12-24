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
  typealias Pose = Skeleton.Pose
  private struct Index: Decodable {
    let rate: Double
    let sections: [String: [Int]]
    let rest: [SIMD3<Float>]
  }
  static let joints = Skeleton.joints
  private static let home = SIMD3<Float>(0.14, 9.65, 0)
  private let index: Index
  private let poses: Pose
  private let skeleton: Skeleton
  /// Where every joint sits before any pose is applied.
  var rest: [SIMD3<Float>] { index.rest }

  init(_ data: Data, index: Data) throws {
    self.index = try JSONDecoder().decode(Index.self, from: index)
    let stride = (Self.joints + 1) * MemoryLayout<simd_float4x4>.stride
    let count = self.index.sections.values.map { $0[1] }.reduce(0, +)
    guard self.index.rest.count == Self.joints, data.count == count * stride,
      self.index.sections["take"]?[1] == PierFilm.count + 1
    else { throw CocoaError(.fileReadCorruptFile) }
    skeleton = Skeleton(rest: self.index.rest)
    poses = data.withUnsafeBytes { Array($0.bindMemory(to: simd_float4x4.self)) }
  }

  private func frame(_ i: Int) -> ArraySlice<simd_float4x4> {
    poses[(i * (Self.joints + 1))..<((i + 1) * (Self.joints + 1))]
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
    var pose = part < 0.001 ? here : skeleton.blend(here, Array(frame(section[0] + next)), part)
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
      result = skeleton.blend(result, pose(cue), cue.share)
    }
    return result
  }
}
