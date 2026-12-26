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
  private let background, swim, equipment, spray, worker, hand, detail: MTLRenderPipelineState
  private let depth: MTLDepthStencilState
  private let lips: [String: Performance.Line]
  private let plates: [PoolShot.Plate: MTLTexture]
  private let impacts: [SIMD4<Float>]
  private let stroke: Acts
  private let cast: Cast
  private let skin: MTLTexture
  var sampleCount: Int { portrait.sampleCount }
  var traceFrame: (trace: FrameTrace, index: Int, paced: Bool)? {
    get { portrait.traceFrame }
    set { portrait.traceFrame = newValue }
  }

  init() throws {
    let kitchen = try KitchenRenderer(morning: true)
    let dev = kitchen.device
    device = dev
    portrait = kitchen
    cast = try Cast(dev)
    impacts = try JSONDecoder().decode([SIMD4<Float>].self,
                                       from: Data(contentsOf: Resources.url("Pool/Impacts.json")))
    stroke = try Acts(Data(contentsOf: Resources.url("Pool/Acts.bin")),
                      index: Data(contentsOf: Resources.url("Pool/Acts.json")))
    views = try PoolShot.Camera.load()
    lips = try JSONDecoder().decode([String: Performance.Line].self,
                                    from: Data(contentsOf: Resources.url("Pool/Face.json")))
    let source = try String(contentsOf: Resources.url("Pool/Hall.metal"), encoding: .utf8)
    let library = try dev.makeLibrary(source: source, options: nil)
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
    swim = try pipeline("swimmer", "lengthLight", blend: true)
    equipment = try pipeline("equipment", "lengthLight", blend: true)
    spray = try pipeline("droplets", "sprayLight", blend: true)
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
    var swimmerPose: Skeleton.Pose?
    if let cue = shot.swim, let member = cast.members["sara"],
       let pose = stroke.pose(cue, on: member.skeleton) {
      // The wake follows the same joints as the mesh, including during the turn.
      func joint(_ i: Int) -> SIMD4<Float> { pose[i] * SIMD4(member.rest[i], 1) }
      let head = joint(4), hips = joint(0)
      let direction: Float = head.x >= hips.x ? 1 : -1
      h.swimmer = .init(head.x, direction, min(1, abs(head.x-hips.x)*1.6), head.y)
      h.leftHand = joint(21)
      h.rightHand = joint(10)
      // Outside the camera we still want animated reflections on the empty water.
      let center = SIMD3(hips.x, hips.y, hips.z) - view.eye
      if abs(simd_dot(center, right)) < 1.7 + simd_dot(center, forward) * 18/lens {
        swimmerPose = pose
      }
    }
    try portrait.frame(into: texture, drawable: drawable) { e in
      func uniforms() {
        e.setVertexBytes(&h, length: MemoryLayout<Hall>.stride, index: 1)
        e.setFragmentBytes(&h, length: MemoryLayout<Hall>.stride, index: 1)
      }
      uniforms()
      e.setRenderPipelineState(background)
      e.setFragmentTexture(image, index: 0)
      e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
      e.setDepthStencilState(depth)
      if let pose = swimmerPose, let person = cast.members["sara"] {
        e.setFragmentTexture(skin, index: 1)
        pose.withUnsafeBytes { e.setVertexBytes($0.baseAddress!, length: $0.count, index: 2) }
        e.setRenderPipelineState(swim)
        for part in person.parts where part.name == "body" || part.name == "clothes" {
          cast.mesh.draw(e, part: part)
        }
        e.setRenderPipelineState(equipment)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 24*14*6, instanceCount: 5)
        if let cue = shot.swim, cue.act == "lap" {
          let t = Float(cue.time.truncatingRemainder(dividingBy: stroke.duration("lap")))
          for var entry in impacts where t >= entry.z && t < entry.z + 0.53 {
            entry.z = t-entry.z
            e.setRenderPipelineState(spray)
            e.setVertexBytes(&entry, length: MemoryLayout<SIMD4<Float>>.stride, index: 2)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6, instanceCount: 112)
          }
        }
      }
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
