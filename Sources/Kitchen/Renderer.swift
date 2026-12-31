import Foundation
import MetalKit

@MainActor
public final class KitchenRenderer {
  public let device: MTLDevice
  public let performance: Performance
  private let queue: MTLCommandQueue
  private let room, person: MTLRenderPipelineState
  private let depthState: MTLDepthStencilState
  private let kitchen, pores, complexion, features, skinDetails: MTLTexture
  private let surfaces: [MTLTexture]
  private let asset: Asset
  private let mesh: MTLBuffer
  private let samples: Int
  var sampleCount: Int { samples }
  var traceFrame: (trace: FrameTrace, index: Int, paced: Bool)?
  private let cadence = Cadence()
  private var depth, color: MTLTexture?

  private struct Asset: Decodable {
    struct Part: Decodable {
      let first, count: Int
      let texture: String
    }
    let vertices, stride: Int
    let parts: [Part]
  }

  public init(morning: Bool = false) throws {
    guard let dev = MTLCreateSystemDefaultDevice(), let q = dev.makeCommandQueue()
    else { throw Failure("Metal device unavailable") }
    device = dev
    queue = q
    performance = try Performance.load()
    let count = dev.supportsTextureSampleCount(4) ? 4 : 1
    samples = count
    let shader = try String(contentsOf: Resources.url("Kitchen.metal"), encoding: .utf8)
    let library = try dev.makeLibrary(source: shader, options: nil)
    func pipeline(_ vertex: String, _ fragment: String) throws -> MTLRenderPipelineState {
      let state = MTLRenderPipelineDescriptor()
      state.vertexFunction = library.makeFunction(name: vertex)
      state.fragmentFunction = library.makeFunction(name: fragment)
      state.colorAttachments[0].pixelFormat = .bgra8Unorm
      state.rasterSampleCount = count
      // The strand edges and eyelashes are finer than one phone pixel.
      // Blend partial coverage instead of quantizing it to an MSAA mask.
      if fragment == "portrait", let color = state.colorAttachments[0] {
        color.isBlendingEnabled = true
        color.sourceRGBBlendFactor = .sourceAlpha
        color.destinationRGBBlendFactor = .oneMinusSourceAlpha
        color.sourceAlphaBlendFactor = .one
        color.destinationAlphaBlendFactor = .oneMinusSourceAlpha
      }
      state.depthAttachmentPixelFormat = .depth32Float
      return try dev.makeRenderPipelineState(descriptor: state)
    }
    room = try pipeline("backdrop", "cottage")
    person = try pipeline("poseVertex", "portrait")
    let desc = MTLDepthStencilDescriptor()
    desc.depthCompareFunction = .less
    desc.isDepthWriteEnabled = true
    guard let state = dev.makeDepthStencilState(descriptor: desc) else {
      throw Failure("Depth buffer unavailable")
    }
    depthState = state
    let loader = MTKTextureLoader(device: dev)
    func image(_ file: String) throws -> MTLTexture {
      try loader.newTexture(
        URL: Resources.url(file), options: [.SRGB: false, .generateMipmaps: true])
    }
    kitchen = try image(morning ? "Splash/kitchen.jpg" : "kitchen.jpg")
    pores = try image("skin_normal.jpg")
    complexion = try image("Complexion.png")
    features = try image("Features.png")
    skinDetails = try image("SkinDetails.png")
    let data = try Data(contentsOf: Resources.url("Elin.bin"))
    asset = try JSONDecoder().decode(Asset.self, from: Data(contentsOf: Resources.url("Elin.json")))
    guard asset.stride == 192,
      asset.vertices * 192 + asset.parts.reduce(0, { $0 + $1.count * 4 }) == data.count,
      let buffer = data.withUnsafeBytes({
        dev.makeBuffer(bytes: $0.baseAddress!, length: data.count, options: .storageModeShared)
      })
    else { throw Failure("The model does not match the shader") }
    mesh = buffer
    let textures = try Dictionary(uniqueKeysWithValues:
      Set(asset.parts.map(\.texture)).map { ($0, try image($0)) })
    surfaces = asset.parts.map { textures[$0.texture]! }
  }
  public struct Failure: LocalizedError {
    public let errorDescription: String?
    init(_ text: String) { errorDescription = text }
  }
  public func render(
    into target: MTLTexture, time: Double, focus: Float = 0, waiting: Double = 0,
    resuming: (wait: Double, progress: Float)? = nil, speaking: Performance.Line? = nil,
    drawable: CAMetalDrawable? = nil
  ) throws {
    var u = performance.uniforms(
      at: time, aspect: Float(target.width) / Float(target.height), focus: focus, waiting: waiting,
      speaking: speaking)
    if let resuming {
      let held = performance.uniforms(at: performance.choice, aspect: u.frame.y, waiting: resuming.wait)
      u.resume(from: held, progress: resuming.progress)
    }
    try render(into: target, score: u, drawable: drawable)
  }

  func render(into target: MTLTexture, score: Uniforms, drawable: CAMetalDrawable?) throws {
    try frame(into: target, drawable: drawable) { e in
      var u = score
      e.setFragmentBytes(&u, length: MemoryLayout<Uniforms>.stride, index: 1)
      e.setRenderPipelineState(room)
      e.setFragmentTexture(kitchen, index: 0)
      e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
      portrait(score, on: e)
    }
  }

  func portrait(_ score: Uniforms, on e: MTLRenderCommandEncoder) {
    var u = score
    let size = MemoryLayout<Uniforms>.stride
    e.setVertexBytes(&u, length: size, index: 1)
    e.setFragmentBytes(&u, length: size, index: 1)
    e.setDepthStencilState(depthState)
    e.setRenderPipelineState(person)
    e.setVertexBuffer(mesh, offset: 0, index: 0)
    e.setFragmentTexture(pores, index: 1)
    e.setFragmentTexture(complexion, index: 2)
    e.setFragmentTexture(features, index: 3)
    e.setFragmentTexture(skinDetails, index: 4)
    for (part, tex) in zip(asset.parts, surfaces) {
      e.setFragmentTexture(tex, index: 0)
      e.drawIndexedPrimitives(
        type: .triangle, indexCount: part.count, indexType: .uint32, indexBuffer: mesh,
        indexBufferOffset: asset.vertices * asset.stride + part.first * 4)
    }
  }

  /// Keep the portrait, its depth buffer and the display clock together in both locations.
  func frame(into target: MTLTexture, drawable: CAMetalDrawable?,
             before: ((MTLCommandBuffer) throws -> Void)? = nil,
             draw: (MTLRenderCommandEncoder) -> Void) throws {
    let began = CACurrentMediaTime()
    if depth?.width != target.width || depth?.height != target.height {
      let desc = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: .depth32Float, width: target.width, height: target.height, mipmapped: false)
      desc.usage = .renderTarget
      desc.storageMode = .private
      if samples > 1 {
        desc.textureType = .type2DMultisample
        desc.sampleCount = samples
        #if os(iOS) && !targetEnvironment(simulator)
          desc.storageMode = .memoryless
        #endif
        desc.pixelFormat = .bgra8Unorm
        guard let attachment = device.makeTexture(descriptor: desc) else {
          throw Failure("No color buffer")
        }
        color = attachment
        desc.pixelFormat = .depth32Float
      }
      depth = device.makeTexture(descriptor: desc)
    }
    let pass = MTLRenderPassDescriptor()
    pass.colorAttachments[0].texture = color ?? target
    pass.colorAttachments[0].loadAction = .dontCare
    pass.colorAttachments[0].storeAction = samples > 1 ? .multisampleResolve : .store
    if samples > 1 { pass.colorAttachments[0].resolveTexture = target }
    pass.depthAttachment.texture = depth
    pass.depthAttachment.loadAction = .clear
    pass.depthAttachment.clearDepth = 1
    pass.depthAttachment.storeAction = .dontCare
    guard depth != nil, let cb = queue.makeCommandBuffer() else { throw Failure("Cannot encode frame") }
    try before?(cb)
    guard let e = cb.makeRenderCommandEncoder(descriptor: pass) else { throw Failure("Cannot encode frame") }
    draw(e)
    e.endEncoding()
    if let drawable {
      if let row = traceFrame { row.trace.watch(row.index, drawable: drawable, buffer: cb) }
      #if targetEnvironment(simulator)
        cb.present(drawable)
      #else
        // Hold every frame for its full thirtieth of a second, as on the pier. Only the
        // benchmark runs that measure the renderer unpaced present as soon as they can.
        if traceFrame?.paced == false {
          cb.present(drawable)
        } else {
          cadence.present(drawable, on: cb, drawn: began)
        }
      #endif
    }
    cb.commit()
    if let row = traceFrame {
      row.trace.committed(row.index, at: CACurrentMediaTime())
      traceFrame = nil
    }
    if drawable == nil {
      cb.waitUntilCompleted()
      if let error = cb.error { throw error }
    }
  }
}
