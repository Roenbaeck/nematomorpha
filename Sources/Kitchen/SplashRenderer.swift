@preconcurrency import AVFoundation
import MetalKit

/// The two routes share a phone, but never keep both large 3D sets in memory.
@MainActor final class SplashRenderer: SceneDrawing {
  let device: MTLDevice
  let beach: PierRenderer?
  let kitchen: KitchenRenderer?
  private let film: SplashFilm
  private let lips: [String: Performance.Line]
  var traceFrame: (trace: FrameTrace, index: Int, paced: Bool)?
  var sampleCount: Int { beach?.sampleCount ?? kitchen?.sampleCount ?? 1 }

  init(together: Bool, reuse: PierRenderer? = nil) async throws {
    if together {
      let beach = try reuse ?? PierRenderer(morning: true)
      try beach.prepareWall()
      self.beach = beach
      kitchen = nil
      device = beach.device
      lips = [:]
    } else {
      let kitchen = try KitchenRenderer(morning: true)
      self.kitchen = kitchen
      beach = nil
      device = kitchen.device
      let data = try Data(contentsOf: Resources.url("Splash/Face.json"))
      lips = try JSONDecoder().decode([String: Performance.Line].self, from: data)
    }
    film = try await SplashFilm(device, atHome: !together)
  }

  func render(into texture: MTLTexture, shot: SplashPicture, drawable: CAMetalDrawable? = nil) throws {
    defer { traceFrame = nil }
    switch shot {
    case .wall(let shot, let frame):
      guard let beach else { throw CocoaError(.fileReadCorruptFile) }
      beach.traceFrame = traceFrame
      let display = try frame.map { try film.exposure(at: $0) }
      try beach.render(into: texture, shot: shot, drawable: drawable, display: display)
    case .home(let face):
      guard let kitchen else { throw CocoaError(.fileReadCorruptFile) }
      kitchen.traceFrame = traceFrame
      let u = face.pose(kitchen.performance, lips, aspect: Float(texture.width)/Float(texture.height))
      try kitchen.render(into: texture, score: u, drawable: drawable)
    case .handoff(let frame):
      try film.render(into: texture, frame: frame, split: false, chat: false, insert: true, drawable: drawable)
    case .phone(let frame, let split, let chat):
      try film.render(into: texture, frame: frame, split: split, chat: chat, drawable: drawable)
    }
  }
}

/// One short-GOP print, six surfaces at most in the cache. Both halves in slow motion
/// sample the same decoded frame. A drag can go anywhere without accumulating seek tasks.
@MainActor final class SplashFilm {
  private struct Print {
    let asset: AVURLAsset
    let track: AVAssetTrack
    let count: Int

    init(_ path: String, frames: Int) async throws {
      let asset = AVURLAsset(url: try Resources.url(path))
      guard let track = try await asset.loadTracks(withMediaType: .video).first else {
        throw KitchenRenderer.Failure("Unable to load \(path).")
      }
      self.asset = asset
      self.track = track
      count = frames
    }
  }
  private let original: Print
  private let handoff: Print?
  private var showingInsert = false
  private let queue: MTLCommandQueue
  private let screen: MTLRenderPipelineState
  private let cache: CVMetalTextureCache
  private var reader: AVAssetReader?
  private var output: AVAssetReaderTrackOutput?
  private var next = 0

  /// Retain the pixel buffer and its view until Metal finishes sampling it.
  final class Exposure: @unchecked Sendable {
    let source: CVMetalTexture
    let texture: MTLTexture
    let frame: Int
    init(_ source: CVMetalTexture, _ texture: MTLTexture, _ frame: Int) {
      self.source = source
      self.texture = texture
      self.frame = frame
    }
  }
  private var recent = [Exposure]()

  init(_ device: MTLDevice, atHome: Bool) async throws {
    original = try await Print("Review/\(PierFilm.version).mp4", frames: PierFilm.count)
    handoff = atHome ? try await Print("Splash/Handoff.mp4", frames: 78) : nil
    var cache: CVMetalTextureCache?
    guard let queue = device.makeCommandQueue(),
          CVMetalTextureCacheCreate(nil, nil, device, nil, &cache) == kCVReturnSuccess, let cache
    else { throw KitchenRenderer.Failure("Unable to load the jump recording.") }
    self.queue = queue
    self.cache = cache
    screen = try Self.pipeline(device)
  }

  private static func pipeline(_ device: MTLDevice) throws -> MTLRenderPipelineState {
    let source = try String(contentsOf: Resources.url("Splash/Screen.metal"), encoding: .utf8)
    let library = try device.makeLibrary(source: source, options: nil)
    let pipeline = MTLRenderPipelineDescriptor()
    pipeline.vertexFunction = library.makeFunction(name: "glass")
    pipeline.fragmentFunction = library.makeFunction(name: "film")
    pipeline.colorAttachments[0].pixelFormat = .bgra8Unorm
    return try device.makeRenderPipelineState(descriptor: pipeline)
  }

  func exposure(at index: Int, insert: Bool = false) throws -> Exposure {
    if showingInsert != insert {
      reader?.cancelReading()
      output = nil
      recent.removeAll()
      showingInsert = insert
    }
    guard let reel = insert ? handoff : original, (0..<reel.count).contains(index) else {
      throw CocoaError(.fileReadCorruptFile)
    }
    if let frame = recent.first(where: { $0.frame == index }) { return frame }
    if output == nil || index < next || index-next > 5 {
      reader?.cancelReading()
      let reader = try AVAssetReader(asset: reel.asset)
      let output = AVAssetReaderTrackOutput(track: reel.track, outputSettings: [
        kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
        kCVPixelBufferMetalCompatibilityKey as String: true,
        kCVPixelBufferIOSurfacePropertiesKey as String: [:],
      ])
      output.alwaysCopiesSampleData = false
      let start = CMTime(value: Int64(index), timescale: 30)
      reader.timeRange = CMTimeRange(start: start, end: CMTime(value: Int64(reel.count), timescale: 30))
      reader.add(output)
      guard reader.startReading() else { throw reader.error ?? CocoaError(.fileReadUnknown) }
      self.reader = reader
      self.output = output
    }
    while let sample = output?.copyNextSampleBuffer() {
      let pts = CMSampleBufferGetPresentationTimeStamp(sample)
      let frame = Int(CMTimeConvertScale(pts, timescale: 30, method: .default).value)
      next = frame+1
      if frame < index { continue }
      guard frame == index, let buffer = CMSampleBufferGetImageBuffer(sample) else { break }
      var view: CVMetalTexture?
      guard CVMetalTextureCacheCreateTextureFromImage(nil, cache, buffer, nil, .bgra8Unorm,
        CVPixelBufferGetWidth(buffer), CVPixelBufferGetHeight(buffer), 0, &view) == kCVReturnSuccess,
        let view, let texture = CVMetalTextureGetTexture(view)
      else { throw KitchenRenderer.Failure("Cannot display this recording on the phone.") }
      let picture = Exposure(view, texture, frame)
      if recent.count == 6 { recent.removeFirst() }
      recent.append(picture)
      return picture
    }
    throw reader?.error ?? KitchenRenderer.Failure("Unable to find frame \(index) of the recording.")
  }

  private struct Glass {
    var full, left, right, lens: SIMD4<Float>
  }
  func render(into target: MTLTexture, frame: Int, split: Bool, chat: Bool, insert: Bool = false,
              drawable: CAMetalDrawable?) throws {
    let picture = try exposure(at: frame, insert: insert)
    let aspect = Float(target.width)/Float(target.height)
    let layout = JumpComparison.Viewport(frame: frame, aspect: aspect, split: split)
    var glass = Glass(full: layout.full, left: layout.left, right: layout.right,
                      lens: .init(aspect, Float(target.height), split ? 1 : 0, chat ? 1 : 0))
    if insert {
      // The cutaway fills the lens. The evidence always fits inside it.
      let w = 1/layout.full.w, h = 1/layout.full.z
      glass.full = .init((1-w)/2, (1-h)/2, w, h)
    }
    let pass = MTLRenderPassDescriptor()
    pass.colorAttachments[0].texture = target
    pass.colorAttachments[0].loadAction = .dontCare
    pass.colorAttachments[0].storeAction = .store
    guard let command = queue.makeCommandBuffer(),
          let enc = command.makeRenderCommandEncoder(descriptor: pass)
    else { throw CocoaError(.fileReadUnknown) }
    enc.setRenderPipelineState(screen)
    enc.setFragmentBytes(&glass, length: MemoryLayout<Glass>.stride, index: 0)
    enc.setFragmentTexture(picture.texture, index: 0)
    enc.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
    enc.endEncoding()
    if let drawable { command.present(drawable) }
    command.addCompletedHandler { [picture] _ in withExtendedLifetime(picture) {} }
    command.commit()
    if drawable == nil {
      command.waitUntilCompleted()
      if let error = command.error { throw error }
    }
  }
}
