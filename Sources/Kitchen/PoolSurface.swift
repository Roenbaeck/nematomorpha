import MetalKit
import simd

/// Draws lane one: the water in front of the baked hall, the swimmer above it, through it and
/// mirrored in it, and the drops she throws up.
@MainActor final class PoolSurface {
  private enum View: Int32 { case above, below, mirrored }
  private let device: MTLDevice
  private let water: PoolWater
  private let cast: Cast
  private let stroke: Acts
  private let impacts: [SIMD4<Float>]
  private let masks, mirrors: [PoolShot.Plate: MTLTexture]
  private let tone: MTLTexture
  private let surface, body, cap, sunkBody, sunkCap, twinBody, twinCap, beads, breath: MTLRenderPipelineState
  private let always, less: MTLDepthStencilState
  private let samples: Int
  private var below, sunk, doubled: MTLTexture?
  private var belowMany, sunkMany, doubledMany, depth: MTLTexture?
  private var pose: Skeleton.Pose?

  /// The views with water in them.
  nonisolated static let plates: [PoolShot.Plate] = [.still, .east, .west, .near, .middle, .far]
  func covers(_ plate: PoolShot.Plate) -> Bool { masks[plate] != nil }

  init(_ device: MTLDevice, library: MTLLibrary, cast: Cast, samples: Int) throws {
    self.device = device
    self.cast = cast
    self.samples = samples
    stroke = try Acts(Data(contentsOf: Resources.url("Pool/Acts.bin")),
                      index: Data(contentsOf: Resources.url("Pool/Acts.json")))
    impacts = try JSONDecoder().decode([SIMD4<Float>].self,
                                       from: Data(contentsOf: Resources.url("Pool/Impacts.json")))
    guard let swimmer = cast.members["sara"] else { throw CocoaError(.fileReadCorruptFile) }
    water = try PoolWater(device, library: library, stroke: stroke, skeleton: swimmer.skeleton)
    let loader = MTKTextureLoader(device: device)
    func image(_ name: String, mips: Bool = false) throws -> MTLTexture {
      try autoreleasepool {
        try loader.newTexture(URL: Resources.url("Pool/" + name), options: [.SRGB: false, .generateMipmaps: mips])
      }
    }
    // A mask has two channels, and the panoramas are large. Keep half of what the loader makes of them.
    guard let queue = device.makeCommandQueue(), let function = library.makeFunction(name: "halved") else {
      throw CocoaError(.fileReadUnknown)
    }
    let halved = try device.makeComputePipelineState(function: function)
    func mask(_ name: String) throws -> MTLTexture {
      try autoreleasepool {
        let whole = try image(name)
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rg8Unorm, width: whole.width,
                                                         height: whole.height, mipmapped: false)
        d.storageMode = .private
        d.usage = [.shaderRead, .shaderWrite]
        guard let half = device.makeTexture(descriptor: d), let buffer = queue.makeCommandBuffer(),
              let e = buffer.makeComputeCommandEncoder() else { throw CocoaError(.fileReadUnknown) }
        e.setComputePipelineState(halved)
        e.setTextures([whole, half], range: 0..<2)
        let w = halved.threadExecutionWidth, h = halved.maxTotalThreadsPerThreadgroup/w
        e.dispatchThreadgroups(MTLSize(width: (whole.width+w-1)/w, height: (whole.height+h-1)/h, depth: 1),
                               threadsPerThreadgroup: MTLSize(width: w, height: h, depth: 1))
        e.endEncoding()
        buffer.commit()
        buffer.waitUntilCompleted()
        // An app that has just been left gets no time on the graphics chip. The whole one works too.
        return buffer.status == .completed ? half : whole
      }
    }
    masks = try Dictionary(uniqueKeysWithValues: Self.plates.map { ($0, try mask($0.rawValue + "Water.png")) })
    mirrors = try Dictionary(uniqueKeysWithValues: Self.plates.map {
      ($0, try image($0.rawValue + "Mirror.jpg", mips: true))
    })
    tone = try image("Tone.png")
    func pipeline(_ vertex: String, _ fragment: String, blend: Bool = false, linear: Bool = false,
                  sunk: Bool = false) throws -> MTLRenderPipelineState {
      let d = MTLRenderPipelineDescriptor()
      d.vertexFunction = library.makeFunction(name: vertex)
      d.fragmentFunction = library.makeFunction(name: fragment)
      d.colorAttachments[0].pixelFormat = linear ? .rgba16Float : .bgra8Unorm
      if sunk { d.colorAttachments[1].pixelFormat = .r16Float }
      d.depthAttachmentPixelFormat = .depth32Float
      d.rasterSampleCount = samples
      if blend, let c = d.colorAttachments[0] {
        c.isBlendingEnabled = true
        c.sourceRGBBlendFactor = .sourceAlpha
        c.destinationRGBBlendFactor = .oneMinusSourceAlpha
        c.sourceAlphaBlendFactor = .one
        c.destinationAlphaBlendFactor = .oneMinusSourceAlpha
      }
      return try device.makeRenderPipelineState(descriptor: d)
    }
    surface = try pipeline("wall", "pool")
    body = try pipeline("bather", "surfaced", blend: true)
    cap = try pipeline("cap", "surfaced", blend: true)
    sunkBody = try pipeline("bather", "submerged", linear: true, sunk: true)
    sunkCap = try pipeline("cap", "submerged", linear: true, sunk: true)
    twinBody = try pipeline("bather", "reflected", linear: true)
    twinCap = try pipeline("cap", "reflected", linear: true)
    beads = try pipeline("beads", "beadLight", blend: true)
    breath = try pipeline("wall", "breath", blend: true)
    func state(_ compare: MTLCompareFunction, write: Bool = true) throws -> MTLDepthStencilState {
      let d = MTLDepthStencilDescriptor()
      d.depthCompareFunction = compare
      d.isDepthWriteEnabled = write
      guard let s = device.makeDepthStencilState(descriptor: d) else { throw CocoaError(.fileReadUnknown) }
      return s
    }
    always = try state(.always)
    less = try state(.less)
  }

  private func resize(_ size: SIMD2<Int>) throws {
    // What is bent by the surface needs fewer pixels than what stands above it.
    let w = max(1, size.x * 5 / 8), h = max(1, size.y * 5 / 8)
    guard below?.width != w || below?.height != h else { return }
    func texture(_ format: MTLPixelFormat, many: Bool) throws -> MTLTexture {
      let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: w, height: h, mipmapped: !many)
      if !many { d.mipmapLevelCount = min(d.mipmapLevelCount, 6) }
      d.storageMode = .private
      d.usage = many ? .renderTarget : [.renderTarget, .shaderRead]
      if many {
        if samples > 1 {
          d.textureType = .type2DMultisample
          d.sampleCount = samples
        }
        #if os(iOS) && !targetEnvironment(simulator)
          d.storageMode = .memoryless
        #endif
      }
      guard let t = device.makeTexture(descriptor: d) else { throw CocoaError(.fileReadUnknown) }
      return t
    }
    below = try texture(.rgba16Float, many: false)
    sunk = try texture(.r16Float, many: false)
    doubled = try texture(.rgba16Float, many: false)
    depth = try texture(.depth32Float, many: true)
    if samples > 1 {
      belowMany = try texture(.rgba16Float, many: true)
      sunkMany = try texture(.r16Float, many: true)
      doubledMany = try texture(.rgba16Float, many: true)
    }
  }

  private func bind(_ e: MTLRenderCommandEncoder, plate: PoolShot.Plate, skin: MTLTexture) {
    var basin = water.basin
    e.setFragmentBytes(&basin, length: MemoryLayout<PoolWater.Basin>.stride, index: 3)
    let shared: [MTLTexture?] = [skin, masks[plate], mirrors[plate], tone, water.tile, water.surface, water.froth,
                                 water.caustics]
    e.setFragmentTextures(shared, range: 0..<shared.count)
  }

  private func swimmer(_ view: View, _ body: MTLRenderPipelineState, _ cap: MTLRenderPipelineState,
                       on e: MTLRenderCommandEncoder) {
    guard let pose, let person = cast.members["sara"] else { return }
    var view = view.rawValue
    e.setVertexBytes(&view, length: 4, index: 4)
    pose.withUnsafeBytes { e.setVertexBytes($0.baseAddress!, length: $0.count, index: 2) }
    e.setRenderPipelineState(body)
    for part in person.parts where part.name == "body" || part.name == "clothes" { cast.mesh.draw(e, part: part) }
    e.setRenderPipelineState(cap)
    e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 24*14*6, instanceCount: 5)
  }

  func prepare(_ cue: ActCue, time: Float, eye: SIMD3<Float>, plate: PoolShot.Plate, hall: UnsafeRawBufferPointer,
               skin: MTLTexture, size: SIMD2<Int>, on buffer: MTLCommandBuffer) throws {
    try resize(size)
    water.update(cue, time: time, eye: eye, size: SIMD2(Float(size.x), Float(size.y)), on: buffer)
    pose = cast.members["sara"].flatMap { stroke.pose(cue, on: $0.skeleton) }
    func pass(_ targets: [(MTLTexture?, MTLTexture?)], _ draw: (MTLRenderCommandEncoder) -> Void) {
      let p = MTLRenderPassDescriptor()
      for (i, (one, many)) in targets.enumerated() {
        p.colorAttachments[i].texture = many ?? one
        p.colorAttachments[i].resolveTexture = many == nil ? nil : one
        p.colorAttachments[i].loadAction = .clear
        p.colorAttachments[i].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
        p.colorAttachments[i].storeAction = many == nil ? .store : .multisampleResolve
      }
      p.depthAttachment.texture = depth
      p.depthAttachment.loadAction = .clear
      p.depthAttachment.clearDepth = 1
      p.depthAttachment.storeAction = .dontCare
      guard let e = buffer.makeRenderCommandEncoder(descriptor: p) else { return }
      e.setDepthStencilState(less)
      e.setVertexBytes(hall.baseAddress!, length: hall.count, index: 1)
      e.setFragmentBytes(hall.baseAddress!, length: hall.count, index: 1)
      bind(e, plate: plate, skin: skin)
      draw(e)
      e.endEncoding()
    }
    pass([(below, belowMany), (sunk, sunkMany)]) { swimmer(.below, sunkBody, sunkCap, on: $0) }
    pass([(doubled, doubledMany)]) { swimmer(.mirrored, twinBody, twinCap, on: $0) }
    // Broken water shows her blurred, so the smaller sizes are needed too.
    if let e = buffer.makeBlitCommandEncoder() {
      for case let t? in [below, sunk, doubled] where t.mipmapLevelCount > 1 { e.generateMipmaps(for: t) }
      e.endEncoding()
    }
  }

  func draw(_ cue: ActCue, plate: PoolShot.Plate, image: MTLTexture, skin: MTLTexture, fogged: Bool,
            on e: MTLRenderCommandEncoder) {
    bind(e, plate: plate, skin: skin)
    e.setDepthStencilState(always)
    e.setRenderPipelineState(surface)
    e.setFragmentTexture(image, index: 0)
    e.setFragmentTextures([below, sunk, doubled], range: 8..<11)
    e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
    e.setDepthStencilState(less)
    e.setFragmentTexture(skin, index: 0)
    swimmer(.above, body, cap, on: e)
    if cue.act == "lap" {
      let length = stroke.duration("lap")
      let t = Float(cue.time.truncatingRemainder(dividingBy: length))
      let ahead: Float = t < Float(length / 2) ? 1 : -1
      e.setRenderPipelineState(beads)
      for entry in impacts where t >= entry.z && t < entry.z + 0.62 {
        var hit = [SIMD4(entry.x, entry.y, t - entry.z, entry.w), SIMD4(ahead, 0, 0, 0)]
        e.setVertexBytes(&hit, length: 32, index: 2)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6, instanceCount: 150)
      }
    }
    if fogged {
      e.setDepthStencilState(always)
      e.setRenderPipelineState(breath)
      e.setFragmentTexture(image, index: 0)
      e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
    }
  }
}
