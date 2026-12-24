import MetalKit
import simd

/// Locations and times use metres and seconds. Positive Y points out into the lake.
public struct PierShot: Sendable, Equatable {
  public var take: Double
  public var walk: Double
  public var look: SIMD2<Float>
  public var clock: Double
  public var childhood: Bool
  public var zoom: Float
  public var speaking: Double
  /// What she is doing, from the bottom layer up.
  var cues: [PierCue]
  public init(
    take: Double = -1, walk: Double = 2, look: SIMD2<Float> = .zero,
    clock: Double = 0, childhood: Bool = false, zoom: Float = 1, speaking: Double = -1
  ) {
    self.take = take
    self.walk = walk
    self.look = look
    self.clock = clock
    self.childhood = childhood
    self.zoom = zoom
    self.speaking = speaking
    cues = PierCue.still(take: take, walk: walk, clock: clock, speaking: speaking)
  }

  /// Real time stops here when the take is paused or the filmstrip is touched.
  var time: Float { Float(take >= 0 ? take : clock) }
  var hatch: Float {
    func ease(_ a: Float, _ b: Float) -> Float {
      let x = min(1, max(0, (Float(take) - a) / (b - a)))
      return x * x * (3 - 2 * x)
    }
    return childhood ? 0.06 : 1.55 - 1.19 * ease(0.35, 2.63) * (1 - ease(4, 5.72))
  }
}

private struct PierUniforms {
  var camera, lens, take, hinge, dimensions, performance, expression, focus: SIMD4<Float>
}

private struct Speech: Decodable {
  var intro, take: [Float]
  func mouth(_ input: PierShot) -> Float {
    let line = input.take >= 0 ? take : intro
    let index = Int((input.take >= 0 ? input.take : input.speaking) * 30)
    guard line.indices.contains(index) else { return 0 }
    let average = line[max(index - 1, 0)] + line[index] * 2 + line[min(index + 1, line.count - 1)]
    if input.take >= 0 && !(1.8...5.48).contains(input.take) && input.take < 12.9 { return 0 }
    return min(0.6, average * 0.062)
  }
}

extension PierShot {
  /// Smile, eyelids, gaze and wetness. The same instant always gives the same face,
  /// so a saved frame shows the expression the player chose.
  fileprivate var expression: SIMD4<Float> {
    func ease(_ a: Float, _ b: Float, _ x: Float) -> Float {
      let k = min(1, max(0, (x - a) / (b - a)))
      return k * k * (3 - 2 * k)
    }
    let t = Float(take)
    guard take >= 0 else {
      let phase = Float((clock + 1.1).truncatingRemainder(dividingBy: 4.3))
      let blink = ease(0, 0.07, phase) * (1 - ease(0.1, 0.23, phase))
      let line = speaking >= 0 ? Float(speaking) : 9
      return .init(0.62 + 0.24 * ease(1.2, 2.1, line) * (1 - ease(4.5, 7, line)), blink, 0, 0)
    }
    var blink: Float = 0
    for at: Float in [0.82, 3.42, 6.61, 8.55] {
      blink = max(blink, ease(at, at + 0.07, t) * (1 - ease(at + 0.1, at + 0.24, t)))
    }
    let under = ease(10.75, 10.95, t) * (1 - ease(12.98, 13.18, t))
    let laughing = ease(12.8, 13.2, t)
    let smile = 0.34 + 0.24 * ease(1.7, 2.3, t) + 0.38 * ease(9.6, 10.35, t)
    return .init(
      smile, max(blink, under, 0.34 * laughing, 0.16 * ease(9.9, 10.3, t)),
      0.10 * sin(t * 0.9), ease(10.95, 11.1, t))
  }

  fileprivate func parameters(
    aspect: Float, pivot: SIMD3<Float>, facing: Float, mouth: Float
  ) -> PierUniforms {
    let a = Float(walk)
    func ease(_ x: Float, _ y: Float) -> Float {
      let t = min(1, max(0, (a - x) / (y - x)))
      return t * t * (3 - 2 * t)
    }
    let first = ease(0, 1)
    let turn = ease(0.52, 1)
    let second = ease(1, 2)
    let uphill = ease(1.34, 2)
    let step = sin(a * .pi * 14)
    let moving = abs(sin(a * .pi))
    let x = -0.22 - 0.30 * first + 5.52 * second - 0.022 * step * moving
    let y = 6.78 + 4.89 * first
    let z = 1.966 + (0.031 * step + 0.01) * moving
    let k = min(1, max(0, (Float(take) - 10.53) / 0.82))
    let follow = k * k * (3 - 2 * k)
    let yaw = 0.13 - 0.18 * ease(0, 0.52) + 1.62 * turn + 2.585 * uphill + look.x - follow * 0.127
    let pitch = -0.092 - 0.21 * ease(0.08, 0.43) + 0.18 * uphill + look.y - follow * 0.392
    let tangent = (0.266 + 0.136 * ease(0, 0.34) - 0.070 * uphill + 0.01 * follow) / zoom
    // She lands with her mouth open and comes up laughing.
    func during(_ x: Float, _ y: Float) -> Float {
      let q = min(1, max(0, (Float(take) - x) / (y - x)))
      return q * q * (3 - 2 * q)
    }
    let grin =
      0.13 * during(10.1, 10.4) * (1 - during(10.75, 10.95)) + during(12.85, 13.1)
      * (0.15 + 0.05 * sin(time * 21))
    return PierUniforms(
      camera: .init(x, y, z, yaw), lens: .init(pitch, tangent, aspect, time),
      take: .init(Float(take), childhood ? 1 : 0, facing, 0),
      hinge: .init(pivot, hatch),
      dimensions: .init(0, 0, 0, 0),
      performance: .init(mouth + grin, 0, 0, 0),
      expression: expression, focus: .init(0.14, 9.65, 1.2, 1))
  }
}

struct PierMesh {
  struct Layout: Decodable {
    struct Part: Decodable {
      let name: String
      let first, count: Int
      /// Leading indices that form the broad locks of hair.
      var broad: Int?
      var blocks: [Block]?
    }
    /// A stretch of triangles that stand together, and the box around them.
    struct Block: Decodable {
      let first, count: Int
      let low, high: SIMD3<Float>
      /// 0 casts shadows and is reflected, 1 is only reflected, 2 is too small for either.
      let role: Int
      /// Brought here today, so missing from the childhood picture.
      let today: Bool?
    }
    let vertices, indices: Int
    var hinge: [Float]?
    /// How far the kiosk is turned. Its hatch swings about that axis.
    var facing: Float?
    var joints: Int?
    var parts: [Part]?
  }
  let layout: Layout
  let buffer: MTLBuffer
  let offset: Int
  init(_ device: MTLDevice, name: String, stride: Int) throws {
    let data = try Data(contentsOf: Resources.url("Pier/\(name).bin"))
    layout = try JSONDecoder().decode(
      Layout.self, from: Data(contentsOf: Resources.url("Pier/\(name).json")))
    offset = stride * layout.vertices
    guard data.count == offset + layout.indices * 4,
      let resource = data.withUnsafeBytes({
        device.makeBuffer(bytes: $0.baseAddress!, length: data.count)
      })
    else { throw CocoaError(.fileReadCorruptFile) }
    buffer = resource
  }
  func draw(_ command: MTLRenderCommandEncoder, first: Int = 0, count: Int? = nil) {
    command.setVertexBuffer(buffer, offset: 0, index: 0)
    command.drawIndexedPrimitives(
      type: .triangle, indexCount: count ?? layout.indices,
      indexType: .uint32, indexBuffer: buffer, indexBufferOffset: offset + first * 4)
  }
  func draw(_ command: MTLRenderCommandEncoder, part: Layout.Part, broad: Bool = false) {
    draw(command, first: part.first, count: broad ? part.broad ?? part.count : part.count)
  }
  /// Draws the blocks that pass the test, neighbours in one go.
  func draw(
    _ command: MTLRenderCommandEncoder, part: Layout.Part, where seen: (Layout.Block) -> Bool
  ) {
    var run = 0..<0
    for block in part.blocks ?? [] where seen(block) {
      if block.first != run.upperBound {
        if !run.isEmpty { draw(command, first: run.lowerBound, count: run.count) }
        run = block.first..<block.first
      }
      run = run.lowerBound..<block.first + block.count
    }
    if !run.isEmpty { draw(command, first: run.lowerBound, count: run.count) }
  }
}

extension PierShot {
  /// What the lens can see at this moment.
  func sight(aspect: Float) -> PierSight {
    let u = parameters(aspect: aspect, pivot: .zero, facing: 0, mouth: 0)
    return PierSight(camera: u.camera, lens: u.lens)
  }
}

/// What a pass can see. A box is left out only if it lies wholly beyond one side of the view.
struct PierSight {
  private let eye: SIMD3<Float>
  private let axes: simd_float3x3
  private let reach: SIMD2<Float>
  private let parallel: Bool
  /// The camera, or its image below the lake. The same axes as basis() in Lake.metal.
  fileprivate init(camera: SIMD4<Float>, lens: SIMD4<Float>) {
    eye = .init(camera.x, camera.y, camera.z)
    let (a, p) = (camera.w, lens.x)
    let right = SIMD3<Float>(cos(a), -sin(a), 0)
    let ahead = SIMD3<Float>(sin(a) * cos(p), cos(a) * cos(p), sin(p))
    axes = .init(right, cross(right, ahead), ahead)
    reach = lens.y * SIMD2(lens.z, 1)
    parallel = false
  }
  private init() {
    let sun = normalize(SIMD3<Float>(0.81, -0.33, 0.60))
    let right = normalize(cross(SIMD3<Float>(0, 0, 1), sun))
    eye = .init(-3.7, 3, 1)
    axes = .init(right, cross(sun, right), sun)
    reach = .init(13.6, 9.2)
    parallel = true
  }
  /// The stretch covered by the sun map. The same numbers as lightClip() in Lake.metal.
  static let sun = PierSight()
  func sees(_ low: SIMD3<Float>, _ high: SIMD3<Float>, mirrored: Bool = false) -> Bool {
    var left = true, right = true, below = true, above = true, behind = !parallel
    for k in 0..<8 {
      var p = SIMD3(k & 1 == 0 ? low.x : high.x, k & 2 == 0 ? low.y : high.y, k & 4 == 0 ? low.z : high.z)
      if mirrored { p.z = -p.z }
      let q = (p - eye) * axes
      let edge = parallel ? reach : reach * q.z
      left = left && q.x < -edge.x
      right = right && q.x > edge.x
      below = below && q.y < -edge.y
      above = above && q.y > edge.y
      behind = behind && q.z < 0.04
    }
    return !(left || right || below || above || behind)
  }
}

@MainActor
public final class PierRenderer {
  public let device: MTLDevice
  private let queue: MTLCommandQueue
  private let pier, actor: PierMesh
  private let performance: PierPerformance
  private let speech: Speech
  /// Pipelines for the half-size reflection and for the multisampled view.
  private struct Look {
    let pier, foliage, actor, strands, glass, submerged: MTLRenderPipelineState
  }
  private let mirrored, viewed: Look
  private let waterState, swellState, beadState, drenchState: MTLRenderPipelineState
  private let splash: PierSplash
  private let pierShadow, leafShadow, actorShadow: MTLRenderPipelineState
  private let depth, readOnly: MTLDepthStencilState
  private let images: [MTLTexture]
  private let sunMap, portraitMap: MTLTexture
  private let lens: MTLRenderPipelineState
  private let samples: Int
  var sampleCount: Int { samples }
  /// Off only in the test that compares the two pictures.
  var skipsUnseen = true
  /// Set for one frame by the opt-in benchmark.
  var traceFrame: (trace: FrameTrace, index: Int, paced: Bool)?
  private let hinge: SIMD3<Float>
  private let facing: Float
  private var sensor, multisample, mirror, mirrorDepth, sceneDepth, resolvedDepth: MTLTexture?
  /// Water in the air is gathered in one buffer and laid over the picture in the other.
  private var film, drenched: MTLTexture?
  /// Contact shading reads the resolved depth, which some simulators cannot provide.
  private let resolvesDepth: Bool

  public init() throws {
    typealias Failure = KitchenRenderer.Failure
    guard let dev = MTLCreateSystemDefaultDevice(), let q = dev.makeCommandQueue() else {
      throw Failure("Metal is unavailable on this device.")
    }
    device = dev
    queue = q
    pier = try PierMesh(dev, name: "Pier", stride: 48)
    actor = try PierMesh(dev, name: "Swimmer", stride: 96)
    performance = try PierPerformance(
      Data(contentsOf: Resources.url("Pier/Motion.bin")),
      index: Data(contentsOf: Resources.url("Pier/Motion.json")))
    splash = try PierSplash(
      dev, Data(contentsOf: Resources.url("Pier/Splash.bin")),
      layout: Data(contentsOf: Resources.url("Pier/Splash.json")))
    guard let h = pier.layout.hinge, h.count == 3, let turn = pier.layout.facing,
      actor.layout.parts != nil, pier.layout.parts?.count == 3,
      actor.layout.joints == PierPerformance.joints
    else { throw CocoaError(.fileReadCorruptFile) }
    hinge = SIMD3(h[0], h[1], h[2])
    facing = turn
    speech = try JSONDecoder().decode(
      Speech.self, from: Data(contentsOf: Resources.url("Pier/Speech.json")))
    let source = try String(contentsOf: Resources.url("Pier/Lake.metal"), encoding: .utf8)
    let library = try dev.makeLibrary(source: source, options: nil)
    let count = dev.supportsTextureSampleCount(4) ? 4 : 1
    samples = count
    #if targetEnvironment(simulator)
      resolvesDepth = false
    #else
      resolvesDepth = dev.supportsFamily(.apple3) || dev.supportsFamily(.mac2)
    #endif
    enum Blend { case opaque, over, glass, sum }
    func pipeline(
      _ vertex: String, _ fragment: String? = nil, blend: Blend = .opaque,
      format: MTLPixelFormat = .rgba16Float, samples: Int = 1, depth: Bool = true
    ) throws -> MTLRenderPipelineState {
      let p = MTLRenderPipelineDescriptor()
      p.vertexFunction = library.makeFunction(name: vertex)
      p.depthAttachmentPixelFormat = depth ? .depth32Float : .invalid
      p.rasterSampleCount = samples
      if let fragment {
        p.fragmentFunction = library.makeFunction(name: fragment)
        let c = p.colorAttachments[0]!
        c.pixelFormat = format
        if blend != .opaque {
          c.isBlendingEnabled = true
          c.sourceRGBBlendFactor = blend == .glass ? .one : .sourceAlpha
          c.destinationRGBBlendFactor = .oneMinusSourceAlpha
          // Alpha carries the distance to the lens for focus and contact shading.
          c.sourceAlphaBlendFactor = .zero
          c.destinationAlphaBlendFactor = .one
          if blend == .sum {
            c.sourceRGBBlendFactor = .one
            c.destinationRGBBlendFactor = .one
            c.sourceAlphaBlendFactor = .one
          }
        }
      }
      return try dev.makeRenderPipelineState(descriptor: p)
    }
    func look(_ format: MTLPixelFormat, _ samples: Int) throws -> Look {
      Look(
        pier: try pipeline("beach", "timber", format: format, samples: samples),
        foliage: try pipeline("beach", "foliage", format: format, samples: samples),
        actor: try pipeline("perform", "swimmer", format: format, samples: samples),
        strands: try pipeline("perform", "strands", format: format, samples: samples),
        glass: try pipeline("perform", "goggles", blend: .glass, format: format, samples: samples),
        submerged: try pipeline("perform", "waterline", format: format, samples: samples))
    }
    mirrored = try look(.bgra8Unorm, 1)
    viewed = try look(.rgba16Float, count)
    waterState = try pipeline("sky", "lake", samples: count)
    swellState = try pipeline("heave", "heaving", samples: count)
    beadState = try pipeline("spatter", "bead", blend: .sum, depth: false)
    drenchState = try pipeline("sky", "drench", depth: false)
    lens = try pipeline("sky", "finishLens", format: .bgra8Unorm, depth: false)
    pierShadow = try pipeline("beach")
    leafShadow = try pipeline("beach", "dapple", format: .invalid)
    actorShadow = try pipeline("perform")
    let dd = MTLDepthStencilDescriptor()
    dd.depthCompareFunction = .lessEqual
    dd.isDepthWriteEnabled = true
    depth = dev.makeDepthStencilState(descriptor: dd)!
    dd.isDepthWriteEnabled = false
    readOnly = dev.makeDepthStencilState(descriptor: dd)!
    let loader = MTKTextureLoader(device: dev)
    images = try [
      "Pier/Panorama.png", "skin_albedo.jpg", "hair_ponytail01.png", "Complexion.png",
      "Pier/Surfaces.png", "Features.png", "SkinDetails.png", "eye.jpg", "eyelash.png",
      "Pier/Leaves.png", "Pier/Signs.jpg",
    ].map {
      try loader.newTexture(
        URL: Resources.url($0), options: [.SRGB: false, .generateMipmaps: true])
    }
    sunMap = try Self.target(dev, 2048, 2048, format: .depth32Float)
    portraitMap = try Self.target(dev, 1024, 1024, format: .depth32Float)
  }

  /// Where she is on this frame. The close shadow map follows her through the jump.
  private func body(_ pose: PierPerformance.Pose, _ shot: PierShot) -> SIMD4<Float> {
    let p = pose[0] * SIMD4<Float>(0, 0, 0.9, 1)
    return .init(p.x, p.y, p.z, shot.childhood ? 1.05 : 1.12)
  }

  private static func target(
    _ device: MTLDevice, _ w: Int, _ h: Int, format: MTLPixelFormat, samples: Int = 1
  ) throws -> MTLTexture {
    let d = MTLTextureDescriptor.texture2DDescriptor(
      pixelFormat: format, width: w, height: h, mipmapped: false)
    d.storageMode = .private
    d.usage = [.renderTarget, .shaderRead]
    if samples > 1 {
      // Resolved on the tile. These never need to reach memory on a phone.
      d.textureType = .type2DMultisample
      d.sampleCount = samples
      d.usage = .renderTarget
      #if os(iOS) && !targetEnvironment(simulator)
        d.storageMode = .memoryless
      #endif
    }
    guard let t = device.makeTexture(descriptor: d) else { throw CocoaError(.fileReadUnknown) }
    return t
  }

  public func render(into texture: MTLTexture, shot: PierShot, drawable: CAMetalDrawable? = nil)
    throws
  {
    let w = texture.width
    let h = texture.height
    if sensor?.width != w || sensor?.height != h {
      sensor = try Self.target(device, w, h, format: .rgba16Float)
      multisample =
        samples > 1 ? try Self.target(device, w, h, format: .rgba16Float, samples: samples) : nil
      sceneDepth = try Self.target(device, w, h, format: .depth32Float, samples: samples)
      resolvedDepth =
        samples > 1 && resolvesDepth
        ? try Self.target(device, w, h, format: .depth32Float) : nil
      film = try Self.target(device, w, h, format: .rgba16Float)
      drenched = try Self.target(device, w, h, format: .rgba16Float)
      mirror = try Self.target(device, max(1, w / 2), max(1, h / 2), format: .bgra8Unorm)
      mirrorDepth = try Self.target(device, max(1, w / 2), max(1, h / 2), format: .depth32Float)
    }
    guard let command = queue.makeCommandBuffer(), let parts = actor.layout.parts,
      let land = pier.layout.parts
    else {
      throw CocoaError(.fileReadUnknown)
    }
    var u = shot.parameters(aspect: Float(w) / Float(h), pivot: hinge, facing: facing, mouth: speech.mouth(shot))
    u.dimensions = .init(Float(w), Float(h), 1, 0)
    let pose = performance.pose(shot.cues)
    u.focus = body(pose, shot)
    var wave = splash.uniforms(at: shot.childhood ? -1 : shot.take)
    enum Pass: Int, CaseIterable { case sun, mirror, view, portrait }
    let sight = shot.sight(aspect: Float(w) / Float(h))
    for pass in [Pass.sun, .portrait, .mirror, .view] {
      let shadow = pass == .sun || pass == .portrait
      let world = pass == .view
      let desc = MTLRenderPassDescriptor()
      let target = desc.depthAttachment!
      switch pass {
      case .sun: target.texture = sunMap
      case .portrait: target.texture = portraitMap
      case .mirror: target.texture = mirrorDepth
      case .view: target.texture = sceneDepth
      }
      target.loadAction = .clear
      target.storeAction = shadow ? .store : .dontCare
      if world, samples == 1 { target.storeAction = .store }
      if world, let resolvedDepth {
        target.resolveTexture = resolvedDepth
        target.storeAction = .multisampleResolve
      }
      if !shadow {
        let c = desc.colorAttachments[0]!
        c.texture = world ? multisample ?? sensor : mirror
        c.loadAction = world ? .dontCare : .clear
        c.storeAction = .store
        if world, multisample != nil {
          c.resolveTexture = sensor
          c.storeAction = .multisampleResolve
        }
        c.clearColor = MTLClearColorMake(0, 0, 0, 0)
      }
      guard let enc = command.makeRenderCommandEncoder(descriptor: desc) else {
        throw CocoaError(.fileReadUnknown)
      }
      u.take.w = Float(pass.rawValue)
      u.dimensions.z = world ? Float(samples) : 1
      u.performance.z = 0
      enc.setVertexBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
      enc.setFragmentBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
      enc.setVertexBytes(
        pose, length: MemoryLayout<simd_float4x4>.stride * pose.count, index: 2)
      if !shadow {
        for (image, slot) in zip(images, [0, 1, 2, 3, 6, 7, 8, 9, 10, 12, 16]) {
          enc.setFragmentTexture(image, index: slot)
        }
        enc.setFragmentTexture(sunMap, index: 4)
        enc.setFragmentTexture(portraitMap, index: 11)
        enc.setFragmentTexture(splash.height, index: 13)
        enc.setFragmentTexture(splash.froth, index: 14)
        enc.setFragmentTexture(splash.rings, index: 15)
        enc.setFragmentBytes(&wave, length: MemoryLayout<PierSplash.Uniforms>.stride, index: 3)
      } else {
        enc.setFragmentTexture(images[9], index: 12)
      }
      enc.setDepthStencilState(depth)
      let look = world ? viewed : mirrored
      func seen(_ block: PierMesh.Layout.Block) -> Bool {
        if shot.childhood, block.today == true { return false }
        return switch pass {
        case .sun: block.role == 0 && (!skipsUnseen || PierSight.sun.sees(block.low, block.high))
        case .mirror:
          block.role < 2 && (!skipsUnseen || sight.sees(block.low, block.high, mirrored: true))
        case .view: !skipsUnseen || sight.sees(block.low, block.high)
        case .portrait: false
        }
      }
      if pass != .portrait {
        enc.setRenderPipelineState(shadow ? pierShadow : look.pier)
        pier.draw(enc, part: land[0], where: seen)
        // The lawn is too fine to matter in shadow or reflection. The reeds are in both.
        if world { pier.draw(enc, part: land[2], where: seen) }
      }
      // Leaves and water come after everything that can hide them. The water fills whatever
      // is still at the far plane, including the samples her submerged body leaves open.
      func backdrop() {
        if pass != .portrait {
          enc.setRenderPipelineState(shadow ? leafShadow : look.foliage)
          pier.draw(enc, part: land[1], where: seen)
        }
        guard world else { return }
        enc.setFragmentTexture(mirror, index: 5)
        if wave.on > 0 {
          // The lake she has set moving, in front of the flat one.
          enc.setRenderPipelineState(swellState)
          enc.setVertexBytes(&wave, length: MemoryLayout<PierSplash.Uniforms>.stride, index: 3)
          enc.setVertexTexture(splash.height, index: 13)
          enc.setVertexTexture(splash.rings, index: 15)
          enc.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 180 * 180 * 6)
        }
        enc.setDepthStencilState(readOnly)
        enc.setRenderPipelineState(waterState)
        enc.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        enc.setDepthStencilState(depth)
      }
      // Under the surface she has no reflection, only what shows through the water.
      if pass != .sun && (world || shadow || shot.take < 10.95) {
        func person(glazed: Bool) {
          for part in parts where glazed == (part.name == "lens") {
            let soft = part.name == "groom" || part.name == "features"
            if shadow {
              enc.setRenderPipelineState(actorShadow)
            } else {
              // Once she is in the lake, her body fades into the water below the surface.
              let solid = world && shot.take > 10.8 ? look.submerged : look.actor
              enc.setRenderPipelineState(glazed ? look.glass : soft ? look.strands : solid)
            }
            // Single hairs only matter in the direct view.
            actor.draw(enc, part: part, broad: !world)
          }
        }
        func sibling(_ present: Bool) {
          u.performance.z = present ? 1 : 0
          enc.setVertexBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
          enc.setFragmentBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
        }
        let family = world && shot.childhood
        person(glazed: false)
        if family {
          sibling(true)
          person(glazed: false)
          sibling(false)
        }
        backdrop()
        if !shadow { person(glazed: true) }
        if family {
          sibling(true)
          person(glazed: true)
          sibling(false)
        }
      } else {
        backdrop()
      }
      enc.endEncoding()
    }
    u.take.w = Float(Pass.view.rawValue)
    var picture = sensor
    let spray = wave.on > 0 ? splash.airborne(at: shot.take) : 0..<0
    if !spray.isEmpty {
      func layer(_ target: MTLTexture?, clear: Bool) throws -> MTLRenderCommandEncoder {
        let desc = MTLRenderPassDescriptor()
        desc.colorAttachments[0].texture = target
        desc.colorAttachments[0].loadAction = clear ? .clear : .dontCare
        desc.colorAttachments[0].clearColor = MTLClearColorMake(0, 0, 0, 0)
        desc.colorAttachments[0].storeAction = .store
        guard let enc = command.makeRenderCommandEncoder(descriptor: desc) else {
          throw CocoaError(.fileReadUnknown)
        }
        enc.setVertexBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
        enc.setFragmentBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
        enc.setFragmentTexture(sensor, index: 0)
        return enc
      }
      let gather = try layer(film, clear: true)
      gather.setRenderPipelineState(beadState)
      gather.setVertexBuffer(splash.drops, offset: 0, index: 4)
      gather.setVertexTexture(sunMap, index: 4)
      gather.drawPrimitives(
        type: .triangle, vertexStart: 0, vertexCount: 6, instanceCount: spray.count,
        baseInstance: spray.lowerBound)
      gather.endEncoding()
      let pour = try layer(drenched, clear: false)
      pour.setRenderPipelineState(drenchState)
      pour.setFragmentTexture(film, index: 1)
      pour.setFragmentTexture(images[0], index: 2)
      pour.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
      pour.endEncoding()
      picture = drenched
    }
    let output = MTLRenderPassDescriptor()
    output.colorAttachments[0].texture = texture
    output.colorAttachments[0].loadAction = .dontCare
    output.colorAttachments[0].storeAction = .store
    guard let finish = command.makeRenderCommandEncoder(descriptor: output) else {
      throw CocoaError(.fileReadUnknown)
    }
    let near = samples == 1 ? sceneDepth : resolvedDepth
    u.dimensions.w = near == nil ? 0 : 1
    finish.setRenderPipelineState(lens)
    finish.setFragmentBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
    finish.setFragmentTexture(picture, index: 0)
    // The slot must be filled even when the shader skips it.
    finish.setFragmentTexture(near ?? sunMap, index: 1)
    finish.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
    finish.endEncoding()
    if let drawable {
      if let row = traceFrame { row.trace.watch(row.index, drawable: drawable, buffer: command) }
      #if targetEnvironment(simulator)
        command.present(drawable)
      #else
        // Hold every frame for its full thirtieth of a second. Without this, about one frame
        // in five came late on iPhone 16 Pro while the player walked.
        if traceFrame?.paced == false {
          command.present(drawable)
        } else {
          command.present(drawable, afterMinimumDuration: 1.0 / 30)
        }
      #endif
    }
    command.commit()
    if let row = traceFrame {
      row.trace.committed(row.index, at: CACurrentMediaTime())
      traceFrame = nil
    }
    if drawable == nil {
      command.waitUntilCompleted()
      if let error = command.error { throw error }
    }
  }
}
