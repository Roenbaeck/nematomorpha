import MetalKit
import simd

/// Patrik at the desk: what he does, second by second. The same moment always looks the same.
struct AttendantAct {
  static let joints = 27, fps = 30.0, faceRate = 60.0
  /// Bytes of a point of his body and of a point of a hair, as in Desk.metal.
  static let point = 48, strand = 20

  struct Index: Decodable {
    let vertices, morphs, triangles, strands, turns, face, lips, light: [Int]
    let solid, lashes, frames: Int
    /// When the question ends, on the clock of the act.
    let asked: Double
    let head, gaze, up: SIMD3<Float>
    let eyes: [SIMD3<Float>]
    /// The first point of the badge and how many there are.
    let badge: [Int]
    let sheet: [Int]
  }

  /// As Moment in Desk.metal.
  struct Moment {
    var look, more, mouth, lids, lower, head, eyeRight, eyeLeft, across, ahead, up: SIMD4<Float>
  }

  let index: Index
  let data: Data
  private let turns, face, lips: [Float]

  init(_ data: Data, index: Data) throws {
    self.data = data
    let index = try JSONDecoder().decode(Index.self, from: index)
    self.index = index
    func floats(_ part: [Int]) throws -> [Float] {
      guard part.count == 2, part[0] >= 0, part[0] + part[1] <= data.count else {
        throw CocoaError(.fileReadCorruptFile)
      }
      return data.subdata(in: part[0]..<part[0] + part[1]).withUnsafeBytes { Array($0.bindMemory(to: Float.self)) }
    }
    turns = try floats(index.turns)
    face = try floats(index.face)
    lips = try floats(index.lips)
    guard turns.count == index.frames * Self.joints * 7, index.eyes.count == 2, index.sheet.count == 3,
          face.count >= 16, lips.count >= 16 else { throw CocoaError(.fileReadCorruptFile) }
  }

  static func load() throws -> Self {
    try .init(Data(contentsOf: Resources.url("Pool/Attendant.bin")),
              index: Data(contentsOf: Resources.url("Pool/Attendant.json")))
  }

  /// The recorded movement ends. Whoever stays longer sees him stand and breathe: time swings
  /// to and fro over its quiet last part, without a jolt.
  func clock(_ seconds: Double) -> Double {
    let half = 2.6, middle = Double(index.frames - 1) / Self.fps - half
    return seconds <= middle ? max(0, seconds) : middle + half * sin((seconds - middle) / half)
  }

  /// Each joint, counted from where it is in the first frame.
  func pose(_ seconds: Double) -> [simd_float4x4] {
    let at = clock(seconds) * Self.fps
    let here = min(index.frames - 2, Int(at))
    let part = Float(at - Double(here))
    func read(_ frame: Int, _ j: Int) -> (turn: simd_quatf, place: SIMD3<Float>) {
      let i = (frame * Self.joints + j) * 7
      return (simd_quatf(ix: turns[i], iy: turns[i + 1], iz: turns[i + 2], r: turns[i + 3]),
              SIMD3(turns[i + 4], turns[i + 5], turns[i + 6]))
    }
    return (0..<Self.joints).map { j in
      let a = read(here, j), b = read(here + 1, j)
      var m = simd_float4x4(simd_slerp(a.turn, b.turn, part))
      m.columns.3 = SIMD4(simd_mix(a.place, b.place, SIMD3(repeating: part)), 1)
      return m
    }
  }

  private func row(_ table: [Float], _ seconds: Double) -> [Float] {
    let count = table.count / 8
    let x = max(0, min(Double(count - 1), seconds * Self.faceRate))
    let i = min(count - 2, Int(x)), part = Float(x - Double(i))
    return (0..<8).map { table[i * 8 + $0] * (1 - part) + table[(i + 1) * 8 + $0] * part }
  }

  /// Eyes, lids and mouth. `line` is the clock of his answer, while he gives it.
  func moment(_ seconds: Double, line: Double?, width: Float) -> Moment {
    let f = row(face, clock(seconds))
    var l = [Float](repeating: 0, count: 8)
    if let line, line >= 0, line * Self.faceRate <= Double(lips.count / 8 - 1) { l = row(lips, line) }
    let jaw = 0.62 * l[0]
    // The lids follow the eye.
    return Moment(
      look: .init(f[0], f[1], f[7], min(1, jaw * 2.2)), more: .init(f[2], width, 0, 0),
      mouth: .init(jaw, 0.62 * l[1], 0.30 * l[2], max(f[5], 0.85 * l[3])),
      lids: .init(0.34 * l[5] + 0.16 * l[0] - 0.45 * l[4], f[2] - 0.12 * (1 - f[2]), 0.10 * f[3], 0.08 + f[4] + 0.20 * l[7]),
      lower: .init(0.28 * f[3], f[0] / 0.6, -f[1] / 0.5, 0),
      head: .init(index.head, 1), eyeRight: .init(index.eyes[0], 1), eyeLeft: .init(index.eyes[1], 1),
      across: .init(simd_cross(index.up, index.gaze), 0), ahead: .init(index.gaze, 0), up: .init(index.up, 0))
  }
}

/// Draws him into the plate of the desk, through the camera of Hall.metal.
@MainActor final class PoolAttendant {
  let act: AttendantAct
  private let points, morphs, triangles, strands, weave: MTLBuffer
  private let weaveCount: Int
  private let body, lash, hair, counter: MTLRenderPipelineState
  private let atlas, sheet, tone, card: MTLTexture

  init(_ device: MTLDevice, library: MTLLibrary, samples: Int) throws {
    let act = try AttendantAct.load()
    self.act = act
    let index = act.index, data = act.data
    func filled<T>(_ values: [T]) throws -> MTLBuffer {
      guard let made = device.makeBuffer(bytes: values, length: values.count * MemoryLayout<T>.stride,
                                         options: .storageModeShared) else {
        throw KitchenRenderer.Failure("No room for the attendant")
      }
      return made
    }
    func buffer(_ part: [Int]) throws -> MTLBuffer {
      try filled([UInt8](data[part[0]..<part[0] + part[1]]))
    }
    points = try buffer(index.vertices)
    morphs = try buffer(index.morphs)
    triangles = try buffer(index.triangles)
    strands = try buffer(index.strands)
    // Two edges of a ribbon for every point of a hair. After its last point there is no more.
    let count = index.strands[1] / AttendantAct.strand
    var corners: [UInt32] = []
    corners.reserveCapacity(count * 6)
    data.withUnsafeBytes { raw in
      for i in 0..<count where raw[index.strands[0] + i * AttendantAct.strand + 17] & 8 == 0 {
        let a = UInt32(i * 2)
        corners += [a, a + 1, a + 2, a + 1, a + 3, a + 2]
      }
    }
    weaveCount = corners.count
    weave = try filled(corners)

    func pipeline(_ vertex: String, _ fragment: String?, cover: Bool = false) throws -> MTLRenderPipelineState {
      let state = MTLRenderPipelineDescriptor()
      state.vertexFunction = library.makeFunction(name: vertex)
      state.fragmentFunction = fragment.flatMap { library.makeFunction(name: $0) }
      state.colorAttachments[0].pixelFormat = .bgra8Unorm
      state.colorAttachments[0].writeMask = fragment == nil ? [] : [.red, .green, .blue]
      state.depthAttachmentPixelFormat = .depth32Float
      state.rasterSampleCount = samples
      state.isAlphaToCoverageEnabled = cover
      return try device.makeRenderPipelineState(descriptor: state)
    }
    body = try pipeline("attendant", "attendantLight")
    lash = try pipeline("attendant", "attendantLash", cover: true)
    hair = try pipeline("attendantHair", "attendantStrand", cover: true)
    counter = try pipeline("attendantCounter", nil)
    let loader = MTKTextureLoader(device: device)
    func image(_ name: String, mipmaps: Bool) throws -> MTLTexture {
      try loader.newTexture(URL: Resources.url(name), options: [.SRGB: false, .generateMipmaps: mipmaps])
    }
    atlas = try image("Pool/Attendant.jpg", mipmaps: true)
    card = try image("eyelash.png", mipmaps: true)
    tone = try image("Pool/Tone.png", mipmaps: false)
    let width = index.sheet[0], height = index.sheet[1] * index.sheet[2]
    let form = MTLTextureDescriptor.texture2DDescriptor(
      pixelFormat: .rgb9e5Float, width: width, height: height, mipmapped: false)
    guard index.light[1] >= width * height * 4, let sheet = device.makeTexture(descriptor: form) else {
      throw KitchenRenderer.Failure("No light at the desk")
    }
    data.withUnsafeBytes {
      sheet.replace(region: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0,
                    withBytes: $0.baseAddress! + index.light[0], bytesPerRow: width * 4)
    }
    self.sheet = sheet
  }

  /// Expects the camera of the hall at buffer 1 of both stages, and a depth test.
  /// `asked` counts from the end of her question, and `answer` from the start of his line.
  func draw(_ e: MTLRenderCommandEncoder, asked: Double, answer: Double?, width: Int) {
    let seconds = act.index.asked + asked
    let joints = act.pose(seconds)
    var now = act.moment(seconds, line: answer, width: Float(width))
    e.setRenderPipelineState(counter)
    e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6 * 294, instanceCount: 4)
    e.setVertexBuffer(points, offset: 0, index: 0)
    e.setVertexBytes(joints, length: joints.count * MemoryLayout<simd_float4x4>.stride, index: 2)
    e.setFragmentBytes([joints[4]], length: MemoryLayout<simd_float4x4>.stride, index: 2)
    e.setVertexBytes(&now, length: MemoryLayout<AttendantAct.Moment>.stride, index: 3)
    e.setFragmentBytes(&now, length: MemoryLayout<AttendantAct.Moment>.stride, index: 3)
    e.setVertexBuffer(morphs, offset: 0, index: 4)
    e.setFragmentTexture(atlas, index: 0)
    e.setFragmentTexture(sheet, index: 1)
    e.setFragmentTexture(tone, index: 2)
    e.setRenderPipelineState(body)
    e.drawIndexedPrimitives(type: .triangle, indexCount: act.index.solid, indexType: .uint32,
                            indexBuffer: triangles, indexBufferOffset: 0)
    e.setRenderPipelineState(hair)
    e.setVertexBuffer(strands, offset: 0, index: 0)
    e.drawIndexedPrimitives(type: .triangle, indexCount: weaveCount, indexType: .uint32,
                            indexBuffer: weave, indexBufferOffset: 0)
    e.setRenderPipelineState(lash)
    e.setVertexBuffer(points, offset: 0, index: 0)
    e.setFragmentTexture(card, index: 0)
    e.drawIndexedPrimitives(type: .triangle, indexCount: act.index.lashes, indexType: .uint32,
                            indexBuffer: triangles, indexBufferOffset: act.index.solid * 4)
  }
}
