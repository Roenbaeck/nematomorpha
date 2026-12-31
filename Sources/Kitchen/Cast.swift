import Foundation
import Metal
import simd

/// One stretch of somebody's movement at one instant.
struct ActCue: Sendable, Equatable {
  var act: String
  var time: Double
  /// How much of this covers what came before it.
  var share: Float = 1
  /// Where the thing is that carries them, for an act recorded in its frame.
  var frame: simd_float4x4?
}

/// Somebody in the picture. The same instant always gives the same person, so a scene can be
/// paused, tested and drawn from any moment.
struct Person: Sendable, Equatable {
  /// `elin`, or a name in Cast.json.
  var id: String
  /// What they are doing, from the bottom layer up.
  var acts: [ActCue]
  /// How far the mouth is open.
  var mouth: Float = 0
  /// The shape of the lips, where the sounds of a line are known.
  var lips: Lips?
  /// How high up the body the clothes are soaked, in metres above the soles.
  var soaked: Float = 0
  /// Parts of the wardrobe that are only worn at times.
  var wears: Set<String> = []
  /// Parts that have been taken off.
  var sheds: Set<String> = []
}

/// What the people in the lake do to it, and the light from the road.
struct Stir: Sendable, Equatable {
  /// A place in the lake that somebody disturbs: x, y, how much, and how wide.
  var waders: [SIMD4<Float>] = []
  /// Clouds of silt: x, y, radius and density.
  var silt: [SIMD4<Float>] = []
  /// Rings from one heavy movement: x, y, seconds since, and strength.
  var ring = SIMD4<Float>.zero
  /// The blue lamp on the ambulance: its place and its brightness at this moment.
  var beacon = SIMD4<Float>.zero
  /// Elin has taken her goggles off, and the marks they left are fading.
  var bare = false

  /// The same layout as Stir in Lake.metal.
  struct Uniforms {
    var waders = (
      SIMD4<Float>.zero, SIMD4<Float>.zero, SIMD4<Float>.zero, SIMD4<Float>.zero,
      SIMD4<Float>.zero, SIMD4<Float>.zero, SIMD4<Float>.zero, SIMD4<Float>.zero
    )
    var silt = (SIMD4<Float>.zero, SIMD4<Float>.zero, SIMD4<Float>.zero)
    var ring = SIMD4<Float>.zero
    var beacon = SIMD4<Float>.zero
    var state = SIMD4<Float>.zero
  }
  func uniforms(on: Bool) -> Uniforms {
    var u = Uniforms()
    withUnsafeMutableBytes(of: &u.waders) { bytes in
      let slots = bytes.bindMemory(to: SIMD4<Float>.self)
      for (slot, wader) in zip(slots.indices, waders) { slots[slot] = wader }
    }
    withUnsafeMutableBytes(of: &u.silt) { bytes in
      let slots = bytes.bindMemory(to: SIMD4<Float>.self)
      for (slot, cloud) in zip(slots.indices, silt) { slots[slot] = cloud }
    }
    u.ring = ring
    u.beacon = beacon
    u.state = .init(on ? 1 : 0, Float(min(8, waders.count)), Float(min(3, silt.count)), 0)
    return u
  }
}

/// Everybody's recorded movement, in world coordinates. Tools/Cast/acting.py writes it.
struct Acts {
  struct Act: Decodable {
    let who: String
    let first, count: Int
    let loop: Bool
  }
  private struct Index: Decodable {
    let rate: Double
    let acts: [String: Act]
  }
  /// Four 16-bit numbers for the turn of each joint and three floats for its place, then
  /// three floats for the swing of the hair.
  static let stride = Skeleton.joints * 20 + 12
  private let index: Index
  private let data: Data
  var names: [String] { index.acts.keys.sorted() }

  init(_ data: Data, index: Data) throws {
    self.index = try JSONDecoder().decode(Index.self, from: index)
    self.data = data
    let end = self.index.acts.values.map { $0.first + $0.count }.max() ?? 0
    guard data.count == end * Self.stride, self.index.acts.values.allSatisfy({ $0.count > 0 })
    else { throw CocoaError(.fileReadCorruptFile) }
  }

  func act(_ name: String) -> Act? { index.acts[name] }
  func duration(_ name: String) -> Double {
    Double(index.acts[name]?.count ?? 0) / index.rate
  }

  private struct Joint {
    var turn: simd_quatf
    var place: SIMD3<Float>
  }
  private func joint(_ frame: Int, _ j: Int) -> Joint {
    data.withUnsafeBytes { bytes in
      let start = frame * Self.stride + j * 20
      func turn(_ i: Int) -> Float {
        Float(bytes.loadUnaligned(fromByteOffset: start + i * 2, as: Int16.self)) / 32767
      }
      func place(_ i: Int) -> Float {
        bytes.loadUnaligned(fromByteOffset: start + 8 + i * 4, as: Float.self)
      }
      return Joint(
        turn: simd_quatf(ix: turn(0), iy: turn(1), iz: turn(2), r: turn(3)).normalized,
        place: SIMD3(place(0), place(1), place(2)))
    }
  }
  private func swing(_ frame: Int) -> SIMD3<Float> {
    data.withUnsafeBytes { bytes in
      let start = frame * Self.stride + Skeleton.joints * 20
      func value(_ i: Int) -> Float {
        bytes.loadUnaligned(fromByteOffset: start + i * 4, as: Float.self)
      }
      return SIMD3(value(0), value(1), value(2))
    }
  }

  /// The two frames around this instant, and how far it is from the first to the second.
  private func frames(_ act: Act, at time: Double) -> (Int, Int, Float) {
    let count = Double(act.count)
    var at = time * index.rate
    if act.loop {
      at = at.truncatingRemainder(dividingBy: count)
      if at < 0 { at += count }
    } else {
      at = min(count - 1, max(0, at))
    }
    let i = min(act.count - 1, Int(at))
    let next = act.loop ? (i + 1) % act.count : min(i + 1, act.count - 1)
    return (act.first + i, act.first + next, Float(at - Double(i)))
  }

  /// Whoever moves in the lake disturbs it: place, strength and width for each body, and for
  /// each hand that reaches down into it.
  func waders(_ cue: ActCue) -> [SIMD4<Float>] {
    guard let act = index.acts[cue.act] else { return [] }
    func place(_ joint: Int, _ time: Double) -> SIMD3<Float> {
      let (a, b, part) = frames(act, at: time)
      return simd_mix(self.joint(a, joint).place, self.joint(b, joint).place, .init(repeating: part))
    }
    func speed(_ joint: Int) -> Float {
      simd_distance(place(joint, cue.time), place(joint, cue.time - 0.13)) / 0.13
    }
    /// From 0 to 1 between two heights or speeds. A hard limit would show as rings that come
    /// and go from one picture to the next.
    func ease(_ a: Float, _ b: Float, _ x: Float) -> Float { PierCue.ease(Double(a), Double(b), Double(x)) }
    let pelvis = place(Self.pelvis, cue.time)
    let sole = min(place(Self.toes.0, cue.time).z, place(Self.toes.1, cue.time).z)
    let wet = (1 - ease(-0.20, -0.05, min(sole, pelvis.z))) * ease(-0.85, -0.55, pelvis.z)
    guard wet > 0 else { return [] }
    var found = [
      SIMD4(
        pelvis.x, pelvis.y, wet * (0.020 + 0.15 * min(1.2, speed(Self.pelvis))),
        0.20 - 0.08 * ease(0.10, 0.40, pelvis.z))
    ]
    for hand in [Self.hands.0, Self.hands.1] {
      let p = place(hand, cue.time)
      let pace = speed(hand)
      let dips = wet * (1 - ease(0.02, 0.14, p.z)) * ease(-0.50, -0.36, p.z) * ease(0.08, 0.26, pace)
      if dips > 0 { found.append(.init(p.x, p.y, dips * 0.10 * min(1.4, pace), 0.05)) }
    }
    return found
  }
  private static let pelvis = 0
  private static let hands = (9, 20)
  private static let toes = (15, 26)

  func pose(_ cue: ActCue, on skeleton: Skeleton) -> Skeleton.Pose? {
    guard let act = index.acts[cue.act] else { return nil }
    let (here, next, part) = frames(act, at: cue.time)
    var pose = Skeleton.Pose()
    pose.reserveCapacity(Skeleton.joints + 1)
    for j in 0..<Skeleton.joints {
      let a = joint(here, j)
      let b = joint(next, j)
      let r = simd_float3x3(simd_slerp(a.turn, b.turn, part))
      let place = simd_mix(a.place, b.place, SIMD3(repeating: part))
      let bone = simd_float4x4(
        SIMD4(r.columns.0, 0), SIMD4(r.columns.1, 0), SIMD4(r.columns.2, 0),
        SIMD4(place - r * skeleton.rest[j], 1))
      pose.append(cue.frame.map { $0 * bone } ?? bone)
    }
    let hair = simd_mix(swing(here), swing(next), SIMD3(repeating: part))
    pose.append(
      simd_float4x4(SIMD4(hair, 0), SIMD4(0, 1, 0, 0), SIMD4(0, 0, 1, 0), SIMD4(0, 0, 0, 1)))
    return pose
  }

  func pose(_ cues: [ActCue], on skeleton: Skeleton) -> Skeleton.Pose? {
    // Nothing underneath a complete cue can be seen.
    let first = cues.lastIndex { $0.share >= 1 } ?? cues.startIndex
    guard cues.indices.contains(first), var result = pose(cues[first], on: skeleton)
    else { return nil }
    for cue in cues[(first + 1)...] where cue.share > 0 {
      if let over = pose(cue, on: skeleton) {
        result = skeleton.blend(result, over, cue.share)
      }
    }
    return result
  }
}

/// The bodies and clothes of everybody but Elin. Tools/Cast/cast.py writes them.
struct Cast {
  struct Member: Decodable {
    let rest: [SIMD3<Float>]
    let parts: [PierMesh.Layout.Part]
    var skeleton: Skeleton { Skeleton(rest: rest) }
  }
  private struct Layout: Decodable { let people: [String: Member] }
  let members: [String: Member]
  let mesh: PierMesh

  init(_ device: MTLDevice, directory: String = "Pier") throws {
    mesh = try PierMesh(device, name: "Cast", stride: 96, directory: directory)
    members = try JSONDecoder().decode(
      Layout.self, from: Data(contentsOf: Resources.url("\(directory)/Cast.json"))
    ).people
    guard members.values.allSatisfy({ $0.rest.count == Skeleton.joints }) else {
      throw CocoaError(.fileReadCorruptFile)
    }
  }
}
