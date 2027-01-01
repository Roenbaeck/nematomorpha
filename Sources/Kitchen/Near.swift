import CoreGraphics
import ImageIO
import Metal
import simd

/// Somebody at the distance of a conversation: finer skin, hair strand by strand, sewn clothes. They play
/// the same acts on the same joints as in Cast.json. Tools/Near/pack.py writes the files.
struct NearIndex: Decodable {
  /// Bytes of a point, of a point of a hair and of the same in the picture, as in Near.metal.
  static let point = 40, strand = 16, spun = 48
  let points, morphs, triangles, strands: [Int]
  let head: SIMD3<Float>
  /// Which way gravity pulls, seen from her head, in the pose the hair is combed for.
  let down: SIMD3<Float>
  let eyes: [SIMD3<Float>]
  /// The points of brows and lashes, which are always drawn.
  let fine: Int
  /// Where each twentieth part of the hair ends. The hairs lie in random order, so any part covers the head.
  let share: [Int]
  /// The colour of the eyes at the pupil and at the rim, and of the darkest and the lightest hair, on the head
  /// and on the face.
  let iris, tones, brows: [SIMD3<Float>]
  let parts: [Part]
  /// A part of the surface that is drawn while they wear `on`, or always, unless they wear `off`, which hides it.
  struct Part: Decodable {
    let on, off: String
    /// The same surface with ever fewer triangles.
    let levels: [Level]
    func shows(_ wears: Set<String>) -> Bool { (on.isEmpty || wears.contains(on)) && !wears.contains(off) }
    /// The thinnest surface whose errors stay below a pixel, for a head of `size` pixels.
    func level(_ size: Float) -> Level {
      // A head is a quarter of a metre tall.
      levels.last { $0.off * size < 0.22 } ?? levels[0]
    }
  }
  /// How many metres a surface is off at most, its first corner and how many there are.
  struct Level: Decodable {
    let off: Float, first, count: Int
    init(from decoder: Decoder) throws {
      var row = try decoder.unkeyedContainer()
      off = try row.decode(Float.self)
      first = try row.decode(Int.self)
      count = try row.decode(Int.self)
    }
  }
  /// Whether everything they wear exists here. If not, only the plain version of them is right.
  func has(_ wears: Set<String>) -> Bool { wears.isSubset(of: parts.map(\.on)) }
  /// Whether they wear nothing over what they swim in. Somebody without a shirt or a blanket never does.
  func bare(_ wears: Set<String>) -> Bool {
    let covers = Set(parts.map(\.off)).subtracting([""])
    return !covers.isEmpty && covers.isDisjoint(with: wears)
  }
}

/// The face of one moment. The same moment always gives the same face.
struct NearFace: Equatable {
  /// jaw, purse, wide, press, lower, blink, slit, brow, knit, left, down
  var weights = [Float](repeating: 0, count: 11)
  /// How far the right and the left eye are turned to her left, and both upwards.
  var turned = SIMD2<Float>.zero, raised: Float = 0
  /// How far up she can look, in radians.
  static let highest: Float = 0.12

  private static func ease(_ a: Double, _ b: Double, _ x: Double) -> Float { PierCue.ease(a, b, x) }
  /// Lids close quickly and open slowly, at times that do not repeat soon.
  static func blink(_ clock: Double, seed: Double) -> Float {
    var most: Float = 0
    let beat = 3.7
    let here = ((clock + seed) / beat).rounded(.down)
    for n in [here - 1, here] {
      let chance = abs(sin(n * 12.9898 + seed * 78.233) * 43758.5453).truncatingRemainder(dividingBy: 1)
      let x = clock + seed - (n + 0.1 + 0.75 * chance) * beat
      most = max(most, ease(0, 0.075, x) * (1 - ease(0.10, 0.30, x)))
      // Now and then two in a row.
      if chance > 0.78 { most = max(most, ease(0.42, 0.49, x) * (1 - ease(0.52, 0.70, x))) }
    }
    return most
  }

  /// `mouth` is how far it is open, and `lips` its whole shape where that is known. `eye` is where the player's eye is, seen from her head.
  init(clock: Double, seed: Double, mouth: Float, lips: Lips?, eyes: [SIMD3<Float>], eye: SIMD3<Float>) {
    let speaks = lips?.speaks ?? min(1, mouth * 6)
    let slow = Float(sin(clock * 0.61 + seed) * 0.6 + sin(clock * 1.37 + seed * 2) * 0.4)
    let lid = Self.blink(clock, seed: seed)
    let middle = (eyes[0] + eyes[1]) / 2
    let to = simd_normalize(eye - middle)
    // She meets the player's eye when it is before her. Otherwise she looks where her head does.
    let aside = atan2(to.x, -to.y), up = asin(to.z)
    let meets = 1 - PierCue.ease(0.34, 0.66, Double(simd_length(SIMD2(aside, up * 1.2))))
    // Nobody stares at one point. She looks from one eye to the other and to the mouth.
    let step = (clock * 0.83 + seed).rounded(.down)
    let since = clock * 0.83 + seed - step
    func dart(_ n: Double) -> SIMD2<Float> {
      SIMD2(Float(sin(n * 91.7 + seed)), Float(sin(n * 57.3 + 1.3))) * SIMD2(0.022, 0.014)
    }
    let small = simd_mix(dart(step - 1), dart(step), SIMD2(repeating: Self.ease(0, 0.04, since)))
    let distance = max(0.4, simd_length(eye - middle))
    for i in 0..<2 {
      let own = simd_normalize(eye - eyes[i])
      let near = atan2(own.x, -own.y)
      turned[i] = max(-0.55, min(0.55, near * meets + small.x + (1 - meets) * (i == 0 ? 0.016 : -0.016) / distance))
    }
    // With a bowed head she looks a little below the player's eye, as people do, rather than out from under her brow.
    let wanted = up * meets - 0.03 * (1 - meets) + small.y
    raised = wanted > 0 ? Self.highest * tanh(wanted / Self.highest) : max(-0.35, wanted)
    if let lips {
      weights[0] = 0.62 * lips.jaw
      weights[1] = 0.62 * lips.purse
      weights[2] = 0.30 * lips.wide
      weights[3] = 0.85 * lips.press
      weights[4] = 0.34 * lips.lift + 0.16 * lips.jaw - 0.45 * lips.tuck
    } else {
      weights[0] = mouth
      weights[2] = 0.10 * speaks
      weights[4] = 0.35 * mouth
    }
    // The upper lid follows the eye. Upwards it has to follow all the way, or the pupil slides in under it.
    weights[5] = min(1, lid - raised * (raised > 0 ? 3 : 0.55) * (1 - lid))
    weights[6] = 0.06 + 0.10 * speaks
    weights[7] = 0.12 + 0.10 * slow + (lips.map { 0.20 * $0.weight } ?? 0.22 * speaks * max(0, slow))
    weights[8] = 0.10 + 0.08 * speaks
    weights[9] = (turned.x + turned.y) / 2 / 0.6
    weights[10] = -raised / 0.5
  }
}

/// As Moment in Near.metal.
private struct Moment {
  var face: (SIMD4<Float>, SIMD4<Float>, SIMD4<Float>)
  var eyes: (SIMD4<Float>, SIMD4<Float>)
  var head, fall, more, wet: SIMD4<Float>
  var iris, hair, brow: (SIMD4<Float>, SIMD4<Float>)
}

/// One person, ready to be drawn into the passes of PierRenderer.
final class Near {
  /// Everything that is compiled for one hour and one kind of target.
  struct Look { let solid, hair: MTLRenderPipelineState }
  /// Everybody who has a finer version.
  static let met = ["maj", "sara", "police", "johan", "anders"].filter { (try? Resources.url("Pier/\($0.capitalized).bin")) != nil }
  /// The same at the boathouses.
  static let inTheForest = ["nils"].filter { (try? Resources.url("Boathouses/\($0.capitalized).bin")) != nil }
  /// Those who are at the kiosk on Monday, and where they are from.
  static let atTheKiosk = [("maj", "Closing"), ("anders", "Closing"), ("nils", "Boathouses")]
  /// And half an hour later: Maj, and what the player sees of themselves.
  static let onTheWall = [("maj", "Closing"), ("you", "Asking")].filter { (try? Resources.url("\($1)/\($0.capitalized).bin")) != nil }
  let index: NearIndex
  private let points, morphs, triangles, strands, weave: MTLBuffer
  /// The hair in one picture, as `comb` in Near.metal leaves it.
  private let spun: MTLBuffer
  private let skin: MTLTexture
  /// How many corners of the weave belong to the fine hairs, and to each twentieth part of the rest.
  private let shares: [Int]

  /// `sheet` is a folder with other colours for what they wear, if there are any.
  init(_ device: MTLDevice, name: String, directory: String = "Pier", sheet: String? = nil) throws {
    let data = try Data(contentsOf: Resources.url("\(directory)/\(name).bin"))
    let index = try JSONDecoder().decode(
      NearIndex.self, from: Data(contentsOf: Resources.url("\(directory)/\(name).json")))
    self.index = index
    func buffer(_ part: [Int]) throws -> MTLBuffer {
      guard part.count == 2, part[0] >= 0, part[1] > 0, part[0] + part[1] <= data.count,
        let made = data.withUnsafeBytes({ device.makeBuffer(bytes: $0.baseAddress! + part[0], length: part[1]) })
      else { throw CocoaError(.fileReadCorruptFile) }
      return made
    }
    points = try buffer(index.points)
    morphs = try buffer(index.morphs)
    triangles = try buffer(index.triangles)
    strands = try buffer(index.strands)
    // Two edges of a ribbon for every point of a hair. After its last point the strip begins anew.
    let count = index.strands[1] / NearIndex.strand
    guard index.parts.allSatisfy({ part in
      part.levels.count > 1 && part.levels.allSatisfy { ($0.first + $0.count) * 4 <= index.triangles[1] }
    }), [index.eyes, index.iris, index.tones, index.brows].allSatisfy({ $0.count == 2 }), index.share.count == 21, index.share.last == count, index.fine <= count else {
      throw CocoaError(.fileReadCorruptFile)
    }
    var corners: [UInt32] = [], ends: [Int] = []
    corners.reserveCapacity(count * 2 + count / 4)
    data.withUnsafeBytes { raw in
      for i in 0..<count {
        while ends.count < index.share.count, i == index.share[ends.count] { ends.append(corners.count) }
        corners += [UInt32(i * 2), UInt32(i * 2 + 1)]
        if raw[index.strands[0] + i * NearIndex.strand + 13] & 8 != 0 { corners.append(.max) }
      }
    }
    while ends.count < index.share.count { ends.append(corners.count) }
    shares = ends
    guard let weave = device.makeBuffer(bytes: corners, length: corners.count * 4) else {
      throw CocoaError(.fileReadCorruptFile)
    }
    self.weave = weave
    guard let spun = device.makeBuffer(length: count * NearIndex.spun, options: .storageModePrivate) else {
      throw CocoaError(.fileReadCorruptFile)
    }
    self.spun = spun
    let changed = sheet.flatMap { try? Resources.url("\($0)/\(name).jpg") }
    skin = try Self.sheet(device, changed ?? Resources.url("\(directory)/\(name).jpg"))
  }

  /// The skin from its picture, where the colour lies to the left and the relief to the right. Here the relief becomes
  /// the fourth channel, which takes half the room and is read at once with the colour.
  private static func sheet(_ device: MTLDevice, _ url: URL) throws -> MTLTexture {
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil), let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
      let space = image.colorSpace
    else { throw CocoaError(.fileReadCorruptFile) }
    let wide = image.width, w = wide / 2, h = image.height
    var pixels = [UInt32](repeating: 0, count: wide * h)
    let drawn = pixels.withUnsafeMutableBytes { raw -> Bool in
      // The colours stay as they are in the file. The shader knows what they mean.
      guard let page = CGContext(
        data: raw.baseAddress, width: wide, height: h, bitsPerComponent: 8, bytesPerRow: wide * 4, space: space,
        bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)
      else { return false }
      page.draw(image, in: CGRect(x: 0, y: 0, width: wide, height: h))
      let p = raw.bindMemory(to: UInt32.self)
      for y in 0..<h {
        for x in 0..<w { p[y * w + x] = p[y * wide + x] & 0xff_ffff | (p[y * wide + w + x] & 0xff00) << 16 }
      }
      return true
    }
    let about = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: w, height: h, mipmapped: true)
    guard drawn, let made = device.makeTexture(descriptor: about), let command = device.makeCommandQueue()?.makeCommandBuffer(),
      let blit = command.makeBlitCommandEncoder()
    else { throw CocoaError(.fileReadCorruptFile) }
    pixels.withUnsafeBytes {
      made.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: $0.baseAddress!, bytesPerRow: w * 4)
    }
    blit.generateMipmaps(for: made)
    blit.endEncoding()
    command.commit()
    return made
  }

  /// How many pixels tall her head is in the picture.
  func size(_ pose: Skeleton.Pose, eye: SIMD3<Float>, reach: Float, height: Int) -> Float {
    let at = pose[4] * SIMD4(index.head, 1)
    return 0.25 * Float(height) / (2 * reach * max(0.2, simd_distance(SIMD3(at.x, at.y, at.z), eye)))
  }

  /// Whether somebody whose head is `size` pixels tall is worth the finer version: from a ninetieth of the picture's
  /// height, whatever the screen. Maj is still larger than that where the walk home ends, so nobody sees her change.
  static func shows(_ size: Float, of height: Int) -> Bool { size * 90 > Float(height) }

  /// The face of the moment. `size` is that of the head in pixels, and `wet` how high up they are wet, in metres.
  private func moment(pose: Skeleton.Pose, person: Person, clock: Double, eye: SIMD3<Float>, size: Float, wet: Float) -> Moment {
    let back = simd_inverse(pose[4]) * SIMD4(eye, 1)
    let face = NearFace(clock: clock, seed: Double(person.id.utf8.reduce(0) { $0 + Int($1) } % 97) * 0.37,
                        mouth: person.mouth, lips: person.lips, eyes: index.eyes, eye: SIMD3(back.x, back.y, back.z))
    let w = face.weights, hairs = Self.hairs(size)
    return Moment(
      face: (.init(w[0], w[1], w[2], w[3]), .init(w[4], w[5], w[6], w[7]), .init(w[8], w[9], w[10], 0)),
      eyes: (.init(index.eyes[0], face.turned.x), .init(index.eyes[1], face.turned.y)),
      head: .init(index.head, face.raised), fall: .init(fall(pose[4]), 0), more: .init(1 / hairs.part, Float(index.share[hairs.groups - 1]), hairs.last, index.bare(person.wears) ? 1 : 0),
      wet: .init(wet, person.soaked > 1.5 ? 1 : 0, index.bare(person.wears) ? 1 : 0.5, 0),
      iris: (.init(index.iris[0], 0), .init(index.iris[1], 0)), hair: (.init(index.tones[0], 0), .init(index.tones[1], 0)),
      brow: (.init(index.brows[0], 0), .init(index.brows[1], 0)))
  }

  /// Sets the pose and the face for `body`.
  func dress(_ e: MTLRenderCommandEncoder, pose: Skeleton.Pose, person: Person, clock: Double, eye: SIMD3<Float>,
             size: Float, wet: Float) {
    var now = moment(pose: pose, person: person, clock: clock, eye: eye, size: size, wet: wet)
    e.setVertexBytes(pose, length: MemoryLayout<simd_float4x4>.stride * pose.count, index: 2)
    e.setFragmentBytes([pose[4]], length: MemoryLayout<simd_float4x4>.stride, index: 2)
    e.setVertexBuffer(morphs, offset: 0, index: 3)
    e.setVertexBytes(&now, length: MemoryLayout<Moment>.stride, index: 5)
    e.setFragmentBytes(&now, length: MemoryLayout<Moment>.stride, index: 5)
    e.setFragmentTexture(skin, index: 20)
  }

  /// Works out where every hair is in the picture that is drawn next, and its light.
  func comb(_ e: MTLComputeCommandEncoder, state: MTLComputePipelineState, pose: Skeleton.Pose, person: Person,
            clock: Double, eye: SIMD3<Float>, size: Float, wet: Float) {
    var now = moment(pose: pose, person: person, clock: clock, eye: eye, size: size, wet: wet)
    e.setComputePipelineState(state)
    e.setBuffer(strands, offset: 0, index: 0)
    e.setBytes(pose, length: MemoryLayout<simd_float4x4>.stride * pose.count, index: 2)
    e.setBuffer(morphs, offset: 0, index: 3)
    e.setBytes(&now, length: MemoryLayout<Moment>.stride, index: 5)
    e.setBuffer(spun, offset: 0, index: 7)
    e.dispatchThreads(
      MTLSize(width: index.share[Self.hairs(size).groups], height: 1, depth: 1),
      threadsPerThreadgroup: MTLSize(width: state.threadExecutionWidth, height: 1, depth: 1))
  }

  /// The hair is combed for one direction of gravity. When the head bends, the ends swing towards the new one.
  func fall(_ head: simd_float4x4) -> SIMD3<Float> {
    let now = SIMD3(head.columns.0.z, head.columns.1.z, head.columns.2.z) * -1
    let off = (now - index.down) * 0.10
    let most: Float = 0.055, size = simd_length(off)
    return size < 1e-5 ? .zero : off * (most * tanh(size / most) / size)
  }

  /// How many twentieths of the hairs are drawn, and how much of the last of them shows. Far away there are
  /// fewer, each of them wider, so that together they always cover as much.
  static func hairs(_ size: Float) -> (part: Float, groups: Int, last: Float) {
    let part = max(0.15, min(1, size / 800))
    let groups = max(1, min(20, Int((part * 20).rounded(.up))))
    return (part, groups, part * 20 - Float(groups - 1))
  }

  func body(_ e: MTLRenderCommandEncoder, wears: Set<String>, size: Float, shadow: Bool) {
    e.setVertexBuffer(points, offset: 0, index: 0)
    for part in index.parts where part.shows(wears) {
      let level = shadow ? part.levels.last! : part.level(size)
      guard level.count > 0 else { continue }
      e.drawIndexedPrimitives(type: .triangle, indexCount: level.count, indexType: .uint32,
                              indexBuffer: triangles, indexBufferOffset: level.first * 4)
    }
  }

  func hair(_ e: MTLRenderCommandEncoder, size: Float) {
    e.setVertexBuffer(spun, offset: 0, index: 0)
    let count = shares[Self.hairs(size).groups]
    e.drawIndexedPrimitives(type: .triangleStrip, indexCount: count, indexType: .uint32,
                            indexBuffer: weave, indexBufferOffset: 0)
  }
}
