import simd

/// The 27 joints that everybody shares, on one person's proportions.
struct Skeleton {
  /// A skinning matrix for each joint, and a last one that carries the swing of the hair.
  typealias Pose = [simd_float4x4]
  static let joints = 27
  private static let parents: [Int] = {
    let side = [2, 5, 6, 6, 7, 9, 10, 0, 12, 13, 14]
    return [-1, 0, 1, 2, 3] + side + side.map { $0 >= 5 ? $0 + 11 : $0 }
  }()
  /// Knees, ankles and toes. Their place on the ground matters more than their reach.
  private static let planted: Set<Int> = [13, 14, 15, 24, 25, 26]
  private static let legs = planted.union([12, 23])
  /// Where every joint sits before any pose is applied.
  let rest: [SIMD3<Float>]

  /// Turns every joint against its parent and rebuilds the body from the pelvis up, so limbs
  /// keep their length and arms take a path that shoulders allow. Legs answer to the ground.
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
        place[j] = simd_mix(point(a[j], rest[j]), point(b[j], rest[j]), SIMD3(repeating: share))
      } else {
        place[j] = place[parent] + turn[parent] * (rest[j] - rest[parent])
      }
      let r = turn[j]
      out[j] = simd_float4x4(
        SIMD4(r.columns.0, 0), SIMD4(r.columns.1, 0), SIMD4(r.columns.2, 0),
        SIMD4(place[j] - r * rest[j], 1))
    }
    let hair = Self.joints
    out[hair].columns.0 = simd_mix(a[hair].columns.0, b[hair].columns.0, SIMD4(repeating: share))
    return out
  }

  /// Where the joints are in the world.
  func places(_ pose: Pose) -> [SIMD3<Float>] {
    rest.indices.map { j in
      let q = pose[j] * SIMD4(rest[j], 1)
      return SIMD3(q.x, q.y, q.z)
    }
  }
}
