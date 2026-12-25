import Foundation
import Metal
import simd

/// The simulated lake around her landing: how high it stands, where it foams, the rings
/// that travel on, and every drop in the air. Tools/Opening/ripples.py writes it.
/// Any instant can be drawn on its own, so the filmstrip can stop anywhere in the splash.
struct PierSplash {
  struct Uniforms {
    var patch, centre: SIMD4<Float>
    var slice, on, count, spare: Float
  }
  private struct Layout: Decodable {
    let grid, frames, radii, drops: Int
    let rate, start: Double
    let low, centre: [Float]
    let side: Float
  }
  static let stride = 48
  private let layout: Layout
  /// When each drop leaves the water, in order.
  private let born: [Float]
  private let longest: Float
  let height, froth, rings: MTLTexture
  let drops: MTLBuffer

  init(_ device: MTLDevice, _ data: Data, layout: Data) throws {
    let l = try JSONDecoder().decode(Layout.self, from: layout)
    self.layout = l
    let cells = l.grid * l.grid * l.frames
    let ring = l.radii * l.frames * 8
    guard data.count == cells * 6 + ring * 2 + l.drops * Self.stride, l.low.count == 2,
      l.centre.count == 2
    else { throw CocoaError(.fileReadCorruptFile) }
    func texture(
      _ type: MTLTextureType, _ format: MTLPixelFormat, _ w: Int, _ h: Int, depth: Int = 1,
      slices: Int = 1
    ) throws -> MTLTexture {
      let d = MTLTextureDescriptor()
      d.textureType = type
      d.pixelFormat = format
      d.width = w
      d.height = h
      d.depth = depth
      d.arrayLength = slices
      d.usage = .shaderRead
      d.storageMode = .shared
      guard let t = device.makeTexture(descriptor: d) else { throw CocoaError(.fileReadUnknown) }
      return t
    }
    height = try texture(.type3D, .r16Snorm, l.grid, l.grid, depth: l.frames)
    froth = try texture(.type3D, .rgba8Unorm, l.grid, l.grid, depth: l.frames)
    rings = try texture(.type2DArray, .rgba16Float, l.radii, l.frames, slices: 2)
    let block = MTLRegionMake3D(0, 0, 0, l.grid, l.grid, l.frames)
    let (h, f, r) = (height, froth, rings)
    let water: (MTLBuffer?, [Float], Float) = data.withUnsafeBytes { bytes in
      let base = bytes.baseAddress!
      h.replace(
        region: block, mipmapLevel: 0, slice: 0, withBytes: base, bytesPerRow: l.grid * 2,
        bytesPerImage: l.grid * l.grid * 2)
      f.replace(
        region: block, mipmapLevel: 0, slice: 0, withBytes: base + cells * 2,
        bytesPerRow: l.grid * 4, bytesPerImage: l.grid * l.grid * 4)
      for i in 0..<2 {
        r.replace(
          region: MTLRegionMake2D(0, 0, l.radii, l.frames), mipmapLevel: 0, slice: i,
          withBytes: base + cells * 6 + ring * i, bytesPerRow: l.radii * 8, bytesPerImage: ring)
      }
      let start = base + cells * 6 + ring * 2
      func value(_ drop: Int, _ lane: Int) -> Float {
        start.loadUnaligned(fromByteOffset: drop * Self.stride + lane * 4, as: Float.self)
      }
      return (
        device.makeBuffer(bytes: start, length: l.drops * Self.stride),
        (0..<l.drops).map { value($0, 3) }, (0..<l.drops).map { value($0, 8) }.max() ?? 0
      )
    }
    guard let buffer = water.0 else { throw CocoaError(.fileReadUnknown) }
    drops = buffer
    born = water.1
    longest = water.2
  }

  func uniforms(at take: Double) -> Uniforms {
    let slice = (take - layout.start) * layout.rate
    return Uniforms(
      patch: .init(layout.low[0], layout.low[1], layout.side, 0),
      centre: .init(layout.centre[0], layout.centre[1], 0, 0),
      slice: Float(min(Double(layout.frames - 1), max(0, slice))), on: slice >= 0 ? 1 : 0,
      count: Float(layout.frames), spare: 0)
  }

  /// The drops that can be in the air at this instant.
  func airborne(at take: Double) -> Range<Int> {
    func first(after time: Float) -> Int {
      var a = 0
      var b = born.count
      while a < b {
        let m = (a + b) / 2
        if born[m] < time { a = m + 1 } else { b = m }
      }
      return a
    }
    let now = Float(take)
    let end = first(after: now)
    return min(end, first(after: now - longest))..<end
  }
}
