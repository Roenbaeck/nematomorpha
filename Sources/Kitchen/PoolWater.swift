import Foundation
import MetalKit
import simd

/// The live water in the pool. Waves on lane one follow her body sixty times a second, the rest of
/// the pool keeps its own slow ripples, and the light they bend plays over the floor.
///
/// A jump in time, such as a cut to another view, starts the lane afresh and lets the last few
/// seconds of her swimming pass before the picture is drawn. The same instant looks the same again.
@MainActor final class PoolWater {
  /// The same layout as Limb in Water.metal: two ends with radii, and how fast they move.
  struct Limb { var a, b, u, v: SIMD4<Float> }
  struct Basin {
    var window: SIMD4<Int32>
    var step, eye: SIMD4<Float>
  }
  private struct Crest {
    var k: SIMD2<Float>
    var size, phase, rate: Float
    var spare = SIMD3<Float>.zero
  }
  static let columns = 512, rows = 128
  static let cell = 25.0 / 1280
  static let rate = 60.0
  /// How much of her swimming the water has seen when a view opens.
  static let memory = 3.4

  let tile, surface, froth, caustics: MTLTexture
  private(set) var basin = Basin(window: .zero, step: .zero, eye: .zero)
  private let disturb, along, across, settle, ripples, gather, spread, darken: MTLComputePipelineState
  private let crests, waves, photons: MTLBuffer
  private var water, air: [MTLBuffer]
  private let crestCount: Int
  private let stroke: Acts
  private let skeleton: Skeleton
  /// Where the lane stands on her own clock, and how many steps it took from the last fresh start.
  private var clock: Double?
  private var first: Int32 = 0
  private(set) var steps = 0

  init(_ device: MTLDevice, library: MTLLibrary, stroke: Acts, skeleton: Skeleton) throws {
    self.stroke = stroke
    self.skeleton = skeleton
    func kernel(_ name: String) throws -> MTLComputePipelineState {
      guard let f = library.makeFunction(name: name) else { throw CocoaError(.fileReadCorruptFile) }
      return try device.makeComputePipelineState(function: f)
    }
    disturb = try kernel("disturb")
    along = try kernel("along")
    across = try kernel("across")
    settle = try kernel("settle")
    ripples = try kernel("ripples")
    gather = try kernel("gather")
    spread = try kernel("spread")
    darken = try kernel("darken")
    func texture(_ format: MTLPixelFormat, _ w: Int, _ h: Int, mips: Bool) throws -> MTLTexture {
      let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: w, height: h, mipmapped: mips)
      d.usage = [.shaderRead, .shaderWrite]
      d.storageMode = .private
      guard let t = device.makeTexture(descriptor: d) else { throw CocoaError(.fileReadUnknown) }
      return t
    }
    tile = try texture(.rgba16Float, 256, 256, mips: true)
    caustics = try texture(.r16Float, 256, 256, mips: true)
    surface = try texture(.rgba16Float, Self.columns, Self.rows, mips: false)
    froth = try texture(.rgba16Float, Self.columns, Self.rows, mips: true)
    func buffer(_ bytes: Int) throws -> MTLBuffer {
      guard let b = device.makeBuffer(length: bytes, options: .storageModePrivate) else {
        throw CocoaError(.fileReadUnknown)
      }
      return b
    }
    let cells = Self.columns * Self.rows * 16
    water = [try buffer(cells), try buffer(cells)]
    air = [try buffer(cells), try buffer(cells)]
    waves = try buffer(cells)
    photons = try buffer(256 * 256 * 4)
    let list = Self.swell()
    crestCount = list.count
    guard let b = device.makeBuffer(bytes: list, length: list.count * MemoryLayout<Crest>.stride) else {
      throw CocoaError(.fileReadUnknown)
    }
    crests = b
  }

  /// Long-crested ripples from every direction, each a whole number of times across the tile.
  private static func swell() -> [Crest] {
    var seed: UInt64 = 20_250_915
    func random() -> Double {
      seed = seed &* 6_364_136_223_846_793_005 &+ 1_442_695_040_888_963_407
      return Double(seed >> 33) / Double(1 << 31)
    }
    var list: [Crest] = []
    var used: Set<SIMD2<Int>> = []
    while list.count < 48 {
      let turns = 1.8 * pow(9.0, random()), way = random() * 2 * .pi
      let n = SIMD2(Int((turns * cos(way)).rounded()), Int((turns * sin(way)).rounded()))
      guard n != .zero, used.insert(n).inserted else { continue }
      let k = SIMD2(Double(n.x), Double(n.y)) * (2 * .pi / 3.2)
      let size = simd_length(k)
      let slope = 0.0098 * pow(size / 8, -0.45) * (0.6 + 0.8 * random())
      list.append(Crest(k: SIMD2<Float>(k), size: Float(slope / size), phase: Float(random() * 2 * .pi),
                        rate: Float((9.81 * size * tanh(1.5 * size)).squareRoot())))
    }
    return list
  }

  /// Her own clock. The push-off from the wall comes right before the first length.
  static func clock(_ cue: ActCue) -> Double { cue.act == "start" ? min(cue.time, 0.8) - 0.8 : cue.time }

  func limbs(at time: Double) -> [Limb] {
    func places(_ t: Double) -> [SIMD3<Float>] {
      let cue = t < 0 ? ActCue(act: "start", time: max(0, 0.8 + t)) : ActCue(act: "lap", time: t)
      return stroke.pose(cue, on: skeleton).map { skeleton.places($0) } ?? skeleton.rest
    }
    let now = places(time), before = places(time - 1 / 30.0)
    // The crown of the head lies as far beyond its joint as the neck lies below it.
    func crown(_ p: [SIMD3<Float>]) -> SIMD3<Float> { p[4] + (p[4] - p[3]) * 1.15 }
    var list: [Limb] = []
    func add(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ a0: SIMD3<Float>, _ b0: SIMD3<Float>, _ ra: Float, _ rb: Float,
             froth: Float) {
      list.append(.init(a: .init(a, ra), b: .init(b, rb), u: .init((a - a0) * 30, froth), v: .init((b - b0) * 30, 0)))
    }
    func bone(_ i: Int, _ j: Int, _ ra: Float, _ rb: Float, froth: Float = 1) {
      add(now[i], now[j], before[i], before[j], ra, rb, froth: froth)
    }
    bone(0, 1, 0.125, 0.115, froth: 0.25)
    bone(1, 2, 0.115, 0.125, froth: 0.25)
    bone(2, 3, 0.120, 0.070, froth: 0.35)
    add(now[4], crown(now), before[4], crown(before), 0.080, 0.085, froth: 0.35)
    for side in [0, 11] {
      bone(6 + side, 12 + side, 0.075, 0.095, froth: 0.2)
      bone(6 + side, 7 + side, 0.050, 0.042, froth: 0.8)
      bone(7 + side, 9 + side, 0.040, 0.030)
      bone(9 + side, 11 + side, 0.036, 0.022, froth: 1.25)
      bone(12 + side, 13 + side, 0.080, 0.058, froth: 0.5)
      bone(13 + side, 14 + side, 0.055, 0.038, froth: 1.3)
      bone(14 + side, 15 + side, 0.040, 0.030, froth: 2.4)
    }
    return list
  }

  private func dispatch(_ e: MTLComputeCommandEncoder, _ state: MTLComputePipelineState, _ w: Int, _ h: Int) {
    e.setComputePipelineState(state)
    let across = state.threadExecutionWidth
    e.dispatchThreadgroups(MTLSize(width: (w + across - 1) / across, height: (h + 7) / 8, depth: 1),
                           threadsPerThreadgroup: MTLSize(width: across, height: 8, depth: 1))
  }

  private func step(_ e: MTLComputeCommandEncoder, to time: Double, by dt: Double, fresh: Bool) {
    var bones = limbs(at: time)
    let hips = (bones[0].a.x + bones[0].b.x) / 2
    let window = Int32((Double(hips) / Self.cell).rounded(.down)) - Int32(Self.columns / 2)
    basin.window = .init(window, first, Int32(bones.count), fresh ? 1 : 0)
    basin.step.x = Float(dt)
    first = window
    e.setBytes(&basin, length: MemoryLayout<Basin>.stride, index: 0)
    e.setBytes(&bones, length: bones.count * MemoryLayout<Limb>.stride, index: 1)
    for (i, b) in [water[0], air[0], water[1], air[1], waves].enumerated() { e.setBuffer(b, offset: 0, index: i + 2) }
    dispatch(e, disturb, Self.columns, Self.rows)
    let lanes = min(128, along.maxTotalThreadsPerThreadgroup, across.maxTotalThreadsPerThreadgroup)
    let team = MTLSize(width: lanes, height: 1, depth: 1)
    var sign: Float = -1
    e.setThreadgroupMemoryLength(Self.columns * 16, index: 0)
    e.setThreadgroupMemoryLength(Self.columns * 16, index: 1)
    e.setComputePipelineState(along)
    e.setBytes(&sign, length: 4, index: 7)
    e.dispatchThreadgroups(MTLSize(width: Self.rows, height: 1, depth: 1), threadsPerThreadgroup: team)
    e.setComputePipelineState(across)
    e.dispatchThreadgroups(MTLSize(width: Self.columns, height: 1, depth: 1), threadsPerThreadgroup: team)
    sign = 1
    e.setComputePipelineState(along)
    e.setBytes(&sign, length: 4, index: 7)
    e.dispatchThreadgroups(MTLSize(width: Self.rows, height: 1, depth: 1), threadsPerThreadgroup: team)
    e.setTexture(surface, index: 0)
    e.setTexture(froth, index: 1)
    dispatch(e, settle, Self.columns, Self.rows)
    water.swapAt(0, 1)
    air.swapAt(0, 1)
    steps += 1
  }

  /// Bring the pool to this instant.
  func update(_ cue: ActCue, time: Float, eye: SIMD3<Float>, size: SIMD2<Float>, on buffer: MTLCommandBuffer) {
    basin.eye = .init(eye, 0)
    basin.step = .init(0, time, size.x, size.y)
    guard let e = buffer.makeComputeCommandEncoder() else { return }
    let target = Self.clock(cue)
    let dt = 1 / Self.rate
    if let clock, target >= clock - 1e-6, target - clock < 0.5 {
      var t = clock
      while t + dt <= target + 1e-6 {
        t += dt
        step(e, to: t, by: dt, fresh: false)
      }
      self.clock = t
    } else {
      steps = 0
      // Long steps are exact for waves that already run. What is left of old strokes needs no more,
      // and only the last strokes take the same steps as live play.
      var t = target - Self.memory
      step(e, to: t, by: dt, fresh: true)
      for (stretch, until) in [(3.0, 1.2), (2.0, 0.4)] {
        while t < target - until {
          t += stretch * dt
          step(e, to: t, by: stretch * dt, fresh: false)
        }
      }
      while t + dt <= target + 1e-6 {
        t += dt
        step(e, to: t, by: dt, fresh: false)
      }
      clock = t
    }
    var now = SIMD2(time, Float(crestCount))
    e.setBuffer(crests, offset: 0, index: 0)
    e.setBytes(&now, length: 8, index: 1)
    e.setTexture(tile, index: 0)
    dispatch(e, ripples, 256, 256)
    e.setBuffer(photons, offset: 0, index: 0)
    e.setBuffer(photons, offset: 0, index: 1)
    e.setComputePipelineState(darken)
    e.dispatchThreadgroups(MTLSize(width: 1024, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: 64, height: 1, depth: 1))
    dispatch(e, gather, 512, 512)
    e.setTexture(caustics, index: 1)
    dispatch(e, spread, 256, 256)
    e.endEncoding()
    guard let blit = buffer.makeBlitCommandEncoder() else { return }
    for t in [tile, froth, caustics] { blit.generateMipmaps(for: t) }
    blit.endEncoding()
  }
}
