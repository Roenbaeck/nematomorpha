import MetalKit
import simd

/// Static indirect light is baked in Cycles. The water, people, breath on the glass
/// and foreground actions run on the same live clock as the rest of the game.
@MainActor final class PoolRenderer: SceneDrawing {
  private struct Hall {
    var eye, forward, right, up, crop, window, swimmer, cup, movement: SIMD4<Float>
    var leftHand, rightHand, bakedForward, bakedRight, bakedUp: SIMD4<Float>
  }
  let device: MTLDevice
  let views: [String: PoolShot.Camera]
  private let portrait: KitchenRenderer
  private let background, worker, hand, detail: MTLRenderPipelineState
  private let pool: PoolSurface
  private let depth: MTLDepthStencilState
  private let lips: [String: Performance.Line]
  private let plates: [PoolShot.Plate: MTLTexture]
  private let cast: Cast
  private let skin: MTLTexture
  var sampleCount: Int { portrait.sampleCount }
  var traceFrame: (trace: FrameTrace, index: Int, paced: Bool)? {
    get { portrait.traceFrame }
    set { portrait.traceFrame = newValue }
  }

  /// The hall and the water share a camera and helpers, and are compiled as one.
  static func shaders() throws -> String {
    try ["Hall", "Water"].map {
      try String(contentsOf: Resources.url("Pool/\($0).metal"), encoding: .utf8)
    }.joined(separator: "\n")
  }

  init() throws {
    let kitchen = try KitchenRenderer(morning: true)
    let dev = kitchen.device
    device = dev
    portrait = kitchen
    cast = try Cast(dev)
    views = try PoolShot.Camera.load()
    lips = try JSONDecoder().decode([String: Performance.Line].self,
                                    from: Data(contentsOf: Resources.url("Pool/Face.json")))
    let library = try dev.makeLibrary(source: Self.shaders(), options: nil)
    func pipeline(_ vertex: String, _ fragment: String, blend: Bool = false) throws -> MTLRenderPipelineState {
      let state = MTLRenderPipelineDescriptor()
      state.vertexFunction = library.makeFunction(name: vertex)
      state.fragmentFunction = library.makeFunction(name: fragment)
      state.colorAttachments[0].pixelFormat = .bgra8Unorm
      state.depthAttachmentPixelFormat = .depth32Float
      state.rasterSampleCount = kitchen.sampleCount
      if blend, let color = state.colorAttachments[0] {
        color.isBlendingEnabled = true
        color.sourceRGBBlendFactor = .sourceAlpha
        color.destinationRGBBlendFactor = .oneMinusSourceAlpha
        color.sourceAlphaBlendFactor = .one
        color.destinationAlphaBlendFactor = .oneMinusSourceAlpha
      }
      return try dev.makeRenderPipelineState(descriptor: state)
    }
    background = try pipeline("wall", "gallery")
    worker = try pipeline("reception", "clerk")
    hand = try pipeline("fingers", "detail")
    detail = try pipeline("gesture", "detail")
    let state = MTLDepthStencilDescriptor()
    state.depthCompareFunction = .less
    state.isDepthWriteEnabled = true
    guard let depth = dev.makeDepthStencilState(descriptor: state) else {
      throw KitchenRenderer.Failure("No gallery depth buffer")
    }
    self.depth = depth
    let loader = MTKTextureLoader(device: dev)
    func image(_ name: String) throws -> MTLTexture {
      try loader.newTexture(URL: Resources.url(name + ".jpg"), options: [.SRGB: false])
    }
    skin = try image("skin_albedo")
    pool = try PoolSurface(dev, library: library, cast: cast, samples: kitchen.sampleCount)
    plates = try Dictionary(uniqueKeysWithValues: PoolShot.Plate.allCases.map { plate in
      try autoreleasepool { (plate, try image("Pool/" + plate.rawValue)) }
    })
  }

  func render(into texture: MTLTexture, shot: PoolShot, drawable: CAMetalDrawable? = nil) throws {
    guard let image = plates[shot.plate], let view = views[shot.plate.rawValue] else {
      throw CocoaError(.fileReadCorruptFile)
    }
    let aspect = Float(texture.width)/Float(texture.height)
    // A turn of the head about the eye is a perspective transform of the
    // Cycles image. Reproject that image and the athlete through one camera.
    let axis = SIMD3<Float>(0,0,1)
    let baked = simd_normalize(view.at-view.eye)
    let across = simd_normalize(simd_cross(baked, axis))
    let follow = shot.tracking
    let at = follow ? SIMD3(shot.follow, 1.29, 0.18) : view.at
    let forward = simd_normalize(at-view.eye)
    let right = simd_normalize(simd_cross(forward, axis))
    let lens: Float = follow ? 44 : view.lens
    let face = shot.face?.pose(portrait.performance, lips, aspect: aspect)
    let zoom = face?.frame.z ?? 1
    let gate = min(2.03, max(1.667, aspect))
    let x = -0.107*(zoom-1) + 0.004*sin(shot.time*0.43) + shot.offset
    let y = -0.29*(zoom-1) + 0.0025*(face?.frame.w ?? 0) - 0.5*(gate-1.78) - 0.041
    var h = Hall(
      eye: .init(view.eye, lens/36), forward: .init(forward, shot.time), right: .init(right, aspect),
      up: .init(simd_cross(right,forward), shot.offset), crop: shot.crop(aspect),
      window: .init(view.number.x, view.number.y, shot.condensation, shot.wipe), swimmer: .zero,
      cup: .init(x, y, zoom, shot.turn), movement: .init(shot.sip, shot.glance, shot.mouth, follow ? 1 : 0),
      leftHand: .zero, rightHand: .zero, bakedForward: .init(baked, view.lens/36),
      bakedRight: .init(across, 0), bakedUp: .init(simd_cross(across, baked), 0))
    let live = shot.swim.flatMap { cue in pool.covers(shot.plate) ? cue : nil }
    let eye = view.eye
    try portrait.frame(into: texture, drawable: drawable, before: { buffer in
      guard let live else { return }
      try withUnsafeBytes(of: &h) {
        try self.pool.prepare(live, time: shot.time, eye: eye, plate: shot.plate, hall: $0, skin: self.skin,
                              size: SIMD2(texture.width, texture.height), on: buffer)
      }
    }) { e in
      func uniforms() {
        e.setVertexBytes(&h, length: MemoryLayout<Hall>.stride, index: 1)
        e.setFragmentBytes(&h, length: MemoryLayout<Hall>.stride, index: 1)
      }
      uniforms()
      if let live {
        pool.draw(live, plate: shot.plate, image: image, skin: skin, fogged: shot.condensation > 0, on: e)
      } else {
        e.setRenderPipelineState(background)
        e.setFragmentTexture(image, index: 0)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
      }
      e.setDepthStencilState(depth)
      if shot.plate == .desk, let attendant = cast.members["anders"] {
        e.setRenderPipelineState(worker)
        e.setFragmentTexture(skin, index: 1)
        for part in attendant.parts where part.extra != true || part.name == "tee" {
          cast.mesh.draw(e, part: part)
        }
      }
      if var score = face {
        score.saturday = .init(1, shot.offset, -0.041, 1 + shot.sip)
        score.pose.x -= 0.25*shot.sip
        score.pose.y += 0.15*shot.sip
        score.face.y = max(score.face.y, shot.sip*0.68)
        portrait.portrait(score, on: e)
      }
      if shot.sip > 0 || (0 < shot.wipe && shot.wipe < 1) {
        uniforms()
        e.setFragmentTexture(skin, index: 1)
        if shot.sip <= 0, let body = cast.members["sara"]?.parts.first(where: { $0.name == "body" }) {
          e.setRenderPipelineState(hand)
          cast.mesh.draw(e, part: body)
        }
        e.setRenderPipelineState(detail)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 24*14*6,
                         instanceCount: shot.sip > 0 ? 4 : 2)
      }
    }
  }
}
