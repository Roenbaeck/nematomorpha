import MetalKit
import simd

/// Where the player stands and looks. Yaw 0 looks out along the pier and grows to the right.
struct PierView: Sendable, Equatable {
  var eye: SIMD3<Float>
  var yaw, pitch: Float
  /// Half the height of the picture at a distance of one metre.
  var reach: Float = 0.332
  /// Half the width that must fit at that distance. A narrower screen sees more above and below.
  var breadth: Float = 0
}

/// The light: low sun on the beach, the dusk after it has gone down, or an even white morning, first at the
/// little lake in the forest and then on the beach.
enum Hour: String, Sendable {
  case evening, dusk, still, grey
  /// The whole sky is white.
  var white: Bool { self == .still || self == .grey }
}

/// What is loaded: the beach on Friday, the beach with what lies there on Saturday morning, the boathouses, or
/// the beach on Monday, when it is closed: while the freezer is moved, or half an hour later.
enum Setting: Sendable { case beach, morning, boathouses, closing, asking }

/// A lamp in somebody's hand, and the place it is pointed at.
struct Torch: Sendable, Equatable {
  var from, to: SIMD3<Float>
  var strength: Float = 7
}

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
  /// Overrules `walk` and `look` in the scenes that follow the jump.
  var view: PierView?
  /// Everybody else in the picture. After the jump Elin takes her pose from here too.
  var people: [Person] = []
  var stir = Stir()
  /// The ambulance and the equipment have come.
  var later = false
  var hour = Hour.evening
  /// Eye contact at arm’s length, eased out when Elin looks away.
  var eyeContact: Float = 0
  /// How far the dusk has come: 0 on the beach, 1 under the trees on the way home.
  var gloom: Float = 0
  /// The lamp with which the rescue service searches the lake. Only at dusk.
  var torch: Torch?
  /// Things that are only there at times, and things that somebody has taken away. The names are
  /// those in Pier.json.
  var props: Set<String> = []
  var gone: Set<String> = []
  /// Where the doors, the trailer and the boat are. Their parts of the mesh lie in frames of their own.
  var moves: [String: simd_float4x4] = [:]
  /// The sweatshirt that the player holds up, while the player does.
  var sleeves: Sleeves?
  /// What is on the phone in somebody's hand, or on the one that lies there.
  var page: PhonePage?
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
    if !childhood { people = Self.bathers([(take >= 0 ? take : clock, 1)]) }
  }

  /// The others at the lake that evening. They were there all along, before anything happened. Their
  /// movement follows the same clocks as Elin's, each laid over the one before it by its share.
  static func bathers(_ clocks: [(time: Double, share: Float)]) -> [Person] {
    [
      ("anders", "anders.sit", 0), ("johan", "johan.beach", 0), ("nour", "nour.bikes", 0),
      ("sara", "sara.stand", 2), ("vera", "vera.beach", 0),
    ].map { id, act, soaked in
      Person(
        id: id, acts: clocks.map { ActCue(act: act, time: $0.time, share: $0.share) },
        soaked: soaked)
    }
  }

  /// Real time stops here when the take is paused or the filmstrip is touched.
  var time: Float { Float(take >= 0 ? take : clock) }
  var panel: Float?
  var hatch: Float {
    if let panel { return panel }
    func ease(_ a: Float, _ b: Float) -> Float {
      let x = min(1, max(0, (Float(take) - a) / (b - a)))
      return x * x * (3 - 2 * x)
    }
    return childhood ? 0.06 : 1.55 - 1.19 * ease(0.35, 2.63) * (1 - ease(4, 5.72))
  }
}

private struct PierUniforms {
  var camera, lens, take, hinge, dimensions, performance, expression, focus: SIMD4<Float>
  /// Only read at dusk.
  var torch = SIMD4<Float>.zero
  var beam = SIMD4<Float>.zero
  var above = SIMD4<Float>.zero
  var hour = SIMD4<Float>.zero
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
    if let elin = people.first(where: { $0.id == "elin" }) {
      let phase = Float((clock + 0.4).truncatingRemainder(dividingBy: 3.7))
      return .init(0, ease(0, 0.07, phase) * (1 - ease(0.1, 0.23, phase)), 0, elin.soaked)
    }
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
    let camera = view.map { SIMD4($0.eye, $0.yaw) } ?? .init(x, y, z, yaw)
    let lens = SIMD2(view?.pitch ?? pitch, view.map { max($0.reach, $0.breadth / aspect) } ?? tangent)
    return PierUniforms(
      camera: camera, lens: .init(lens.x, lens.y, aspect, time),
      take: .init(Float(take), childhood ? 1 : 0, facing, 0),
      hinge: .init(pivot, hatch),
      dimensions: .init(0, 0, 0, 0),
      // A thing in the hand is in focus, and what lies behind it is not quite.
      performance: .init(mouth + grin, 0, 0, sleeves?.rise ?? 0),
      expression: expression, focus: .init(0.14, 9.65, 1.2, 1))
  }
}

final class PierMesh {
  struct Layout: Decodable {
    struct Part: Decodable {
      let name: String
      let first, count: Int
      /// Leading indices that form the broad locks of hair.
      var broad: Int?
      /// Only worn when `Person.wears` names it.
      var extra: Bool?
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
      /// Brought here by the ambulance, and what it has changed on its way.
      let later, earlier: Bool?
      /// A thing with a name, which can be taken away. An extra one is only there when it is asked for.
      let prop: String?
      let extra: Bool?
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
  /// The blocks of the first part that have a name.
  private(set) lazy var named = Dictionary(grouping: (layout.parts?.first?.blocks ?? []).filter { $0.prop != nil }) { $0.prop! }
  init(_ device: MTLDevice, name: String, stride: Int, directory: String = "Pier") throws {
    let data = try Data(contentsOf: Resources.url("\(directory)/\(name).bin"))
    layout = try JSONDecoder().decode(
      Layout.self, from: Data(contentsOf: Resources.url("\(directory)/\(name).json")))
    offset = stride * layout.vertices
    guard data.count == offset + layout.indices * 4,
      let resource = data.withUnsafeBytes({
        device.makeBuffer(bytes: $0.baseAddress!, length: data.count)
      })
    else { throw CocoaError(.fileReadCorruptFile) }
    buffer = resource
  }
  /// The same beach, cut into other blocks: the points of one mesh with the triangles of a second one.
  init(_ device: MTLDevice, points: String, triangles: String, stride: Int) throws {
    func read(_ name: String) throws -> (Data, Layout) {
      try (
        Data(contentsOf: Resources.url(name + ".bin"), options: .alwaysMapped),
        JSONDecoder().decode(Layout.self, from: Data(contentsOf: Resources.url(name + ".json"))))
    }
    let (base, first) = try read(points), (cut, second) = try read(triangles)
    let offset = stride * first.vertices
    guard base.count >= offset, second.vertices == first.vertices, cut.count == second.indices * 4,
      let resource = device.makeBuffer(length: offset + cut.count, options: .storageModeShared)
    else { throw CocoaError(.fileReadCorruptFile) }
    base.withUnsafeBytes { resource.contents().copyMemory(from: $0.baseAddress!, byteCount: offset) }
    cut.withUnsafeBytes { (resource.contents() + offset).copyMemory(from: $0.baseAddress!, byteCount: cut.count) }
    var layout = second
    layout.hinge = first.hinge
    layout.facing = first.facing
    (self.layout, self.offset, buffer) = (layout, offset, resource)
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
  fileprivate let eye: SIMD3<Float>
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
  /// The map of what covers the ground from the sky at dusk. It lies ahead of the player and moves
  /// in whole texels, so that nothing in it creeps. The same numbers as lightClip() for that hour.
  fileprivate static func sky(ahead camera: SIMD4<Float>) -> PierSight {
    let light = SIMD3<Float>(0.3714, 0.2971, 0.8797)
    let right = normalize(cross(SIMD3<Float>(0, 0, 1), light))
    let axes = simd_float3x3(right, cross(light, right), light)
    let texel: Float = 28 / 640
    let aim = SIMD3(camera.x + 9 * sin(camera.w), camera.y + 9 * cos(camera.w), 0.6) * axes
    let eye = axes * SIMD3((aim.x / texel).rounded() * texel, (aim.y / texel).rounded() * texel, aim.z)
    return PierSight(eye: eye, axes: axes, reach: .init(14, 14))
  }
  private init(eye: SIMD3<Float>, axes: simd_float3x3, reach: SIMD2<Float>) {
    (self.eye, self.axes, self.reach) = (eye, axes, reach)
    parallel = true
  }
  /// Whether the view reaches a box that has been moved.
  func sees(_ low: SIMD3<Float>, _ high: SIMD3<Float>, moved: simd_float4x4, mirrored: Bool = false) -> Bool {
    let corners = (0..<8).map { k -> SIMD3<Float> in
      let p = moved * SIMD4(k & 1 == 0 ? low.x : high.x, k & 2 == 0 ? low.y : high.y, k & 4 == 0 ? low.z : high.z, 1)
      return SIMD3(p.x, p.y, p.z)
    }
    return sees(corners.reduce(corners[0], simd_min), corners.reduce(corners[0], simd_max), mirrored: mirrored)
  }
  /// Whether a box can throw a shadow in the light from the kiosk's hatch, or somebody can see one.
  fileprivate static func byHatch(_ low: SIMD3<Float>, _ high: SIMD3<Float>) -> Bool {
    let middle = SIMD3<Float>(-7.0, -4.0, 1.4)
    return distance(simd_clamp(middle, low, high), middle) < 3.6
  }
  /// Where a point lands in the picture: 0 is the middle, 1 the right or upper edge.
  func point(_ p: SIMD3<Float>) -> SIMD2<Float>? {
    let q = (p - eye) * axes
    return q.z > 0.05 ? SIMD2(q.x, q.y) / (reach * q.z) : nil
  }
  /// What the lens sees at a point of the picture, on the level plane at this height.
  func ground(at xy: SIMD2<Float>, height: Float) -> SIMD3<Float>? {
    let ray = axes * SIMD3(xy * reach, 1)
    let far = (height - eye.z) / ray.z
    return far > 0 && far < 200 ? eye + ray * far : nil
  }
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
  /// Everybody else, and what everybody does after the jump. Who is not in the first of these is in the next.
  private let casts: [Cast]
  let acts: Acts
  private let morningActs: Acts?
  private var wallActs: Acts?
  private var handset: PierMesh?

  func prepareWall() throws {
    guard wallActs == nil else { return }
    handset = try PierMesh(device, name: "Handset", stride: 96, directory: "Splash")
    wallActs = try Acts(
      Data(contentsOf: Resources.url("Splash/Acts.bin")),
      index: Data(contentsOf: Resources.url("Splash/Acts.json")))
  }

  private func movement(_ person: Person, in acts: Acts) -> Acts {
    if let wallActs, person.acts.last?.act.hasPrefix("wall.") == true { return wallActs }
    return acts
  }
  private let morningObjects: PierMesh?
  /// Everything on the beach, and in the kiosk, that is there on Monday and was not before.
  private let things: [PierMesh]
  /// The pages of the phone, once somebody has looked at them.
  private let pages: PhonePages?
  /// Those the player meets face to face, by their name in Cast.json.
  private let near: [String: Near]
  private let speech: Speech
  /// Pipelines for the half-size reflection and for the multisampled view.
  private struct Look {
    let pier, foliage, actor, strands, glass, submerged: MTLRenderPipelineState
    let resident, wader, crown: MTLRenderPipelineState
    let near: Near.Look
  }
  /// Everything that is compiled for one hour. All hours share the same source.
  private struct Lighting {
    let mirrored, viewed: Look
    let water, fleece, lens, pierShadow, leafShadow, actorShadow, castShadow: MTLRenderPipelineState
    let nearShadow: MTLRenderPipelineState
    let comb: MTLComputePipelineState
    /// She only jumps in the evening.
    var swell, bead, drench: MTLRenderPipelineState?
    /// Contact shading, which only dusk does by itself.
    var touch: MTLRenderPipelineState?
  }
  /// Compiles an hour when it is first needed. Safe to ask from any thread. Whoever asks for an hour
  /// that is ready never waits for one that is being compiled.
  private final class Lamplighter: @unchecked Sendable {
    private let make: @Sendable (Hour) throws -> Lighting
    private let shelf = NSLock(), workshop = NSLock()
    private var ready: [Hour: Lighting] = [:]
    init(_ make: @escaping @Sendable (Hour) throws -> Lighting) { self.make = make }
    func light(_ hour: Hour) throws -> Lighting {
      if let light = shelf.withLock({ ready[hour] }) { return light }
      return try workshop.withLock {
        if let light = shelf.withLock({ ready[hour] }) { return light }
        let light = try make(hour)
        shelf.withLock { ready[hour] = light }
        return light
      }
    }
  }
  private let lamplighter: Lamplighter
  private let splash: PierSplash
  private let sweatshirt: SleeveDrawing
  private let depth, readOnly: MTLDepthStencilState
  private let images: [MTLTexture]
  private let sunMap, portraitMap: MTLTexture
  private let samples: Int
  var sampleCount: Int { samples }
  /// Off only in the test that compares the two pictures.
  var skipsUnseen = true
  /// Set for one frame by the opt-in benchmark.
  var traceFrame: (trace: FrameTrace, index: Int, paced: Bool)?
  /// How long the graphics chip worked on the last saved picture, in seconds.
  public private(set) var cost = 0.0
  private let cadence = Cadence()
  private let hinge: SIMD3<Float>
  private let facing: Float
  private var sensor, multisample, mirror, mirrorDepth, sceneDepth, resolvedDepth: MTLTexture?
  /// Water in the air is gathered in one buffer and laid over the picture in the other.
  private var film, drenched: MTLTexture?
  /// Where things touch one another at dusk, at half the size of the picture.
  private var touches: MTLTexture?
  /// Contact shading reads the resolved depth, which some simulators cannot provide.
  private let resolvesDepth: Bool

  public convenience init(morning: Bool = false) throws { try self.init(morning ? .morning : .beach) }

  /// The boathouses, for the preview.
  public static func forest() throws -> PierRenderer { try PierRenderer(.boathouses) }

  /// The closed beach, for the preview.
  public static func closed() throws -> PierRenderer { try PierRenderer(.closing) }

  /// The same beach half an hour later, for the preview.
  public static func later() throws -> PierRenderer { try PierRenderer(.asking) }

  init(_ setting: Setting) throws {
    let morning = setting == .morning, forest = setting == .boathouses, later = setting == .asking, closed = later || setting == .closing
    typealias Failure = KitchenRenderer.Failure
    guard let dev = MTLCreateSystemDefaultDevice(), let q = dev.makeCommandQueue() else {
      throw Failure("Metal is unavailable on this device.")
    }
    device = dev
    queue = q
    pier = try forest
      ? PierMesh(dev, name: "World", stride: 48, directory: "Boathouses")
      : closed
      ? PierMesh(dev, points: "Pier/Pier", triangles: "Closing/Beach", stride: 48) : PierMesh(dev, name: "Pier", stride: 48)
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
    // On Monday Elin and Nils come from the boathouses, and Anders has other clothes on.
    casts = try (later ? ["Asking", "Closing", "Boathouses", "Pier"] : closed ? ["Closing", "Boathouses", "Pier"] : [forest ? "Boathouses" : "Pier"])
      .map { try Cast(dev, directory: $0) }
    // Those the player meets face to face. On Saturday morning that is only Maj.
    let met = later ? Near.onTheWall : closed ? Near.atTheKiosk
      : forest ? Near.inTheForest.map { ($0, "Boathouses") } : (morning ? ["maj"] : Near.met).map { ($0, "Pier") }
    near = try Dictionary(uniqueKeysWithValues: met.map { name, directory in
      (name, try Near(dev, name: name.capitalized, directory: directory, sheet: closed ? "Closing" : nil))
    })
    let played = later ? "Asking" : closed ? "Closing" : forest ? "Boathouses" : "Pier"
    acts = try Acts(
      Data(contentsOf: Resources.url("\(played)/Acts.bin")),
      index: Data(contentsOf: Resources.url("\(played)/Acts.json")))
    things = try (later ? ["Closing", "Asking"] : closed ? ["Closing"] : []).map { try PierMesh(dev, name: "Objects", stride: 48, directory: $0) }
    pages = later ? try PhonePages(dev) : nil
    if later { handset = try PierMesh(dev, name: "Handset", stride: 96, directory: "Splash") }
    if morning {
      morningActs = try Acts(
        Data(contentsOf: Resources.url("Morning/Acts.bin")),
        index: Data(contentsOf: Resources.url("Morning/Acts.json")))
      let objects = try PierMesh(dev, name: "Objects", stride: 48, directory: "Morning")
      guard objects.layout.parts?.count == 2 else { throw CocoaError(.fileReadCorruptFile) }
      morningObjects = objects
    } else {
      morningActs = nil
      morningObjects = nil
    }
    sweatshirt = try SleeveDrawing(dev)
    speech = try JSONDecoder().decode(
      Speech.self, from: Data(contentsOf: Resources.url("Pier/Speech.json")))
    let source = try ["Lake", "Cast", "Sleeves", "Near"].map {
      try String(contentsOf: Resources.url("Pier/\($0).metal"), encoding: .utf8)
    }.joined()
    let count = dev.supportsTextureSampleCount(4) ? 4 : 1
    samples = count
    #if targetEnvironment(simulator)
      resolvesDepth = false
    #else
      resolvesDepth = dev.supportsFamily(.apple3) || dev.supportsFamily(.mac2)
    #endif
    lamplighter = Lamplighter { try Self.lighting($0, on: dev, source: source, samples: count) }
    _ = try lamplighter.light(forest ? .still : closed ? .grey : .evening)
    let dd = MTLDepthStencilDescriptor()
    dd.depthCompareFunction = .lessEqual
    dd.isDepthWriteEnabled = true
    depth = dev.makeDepthStencilState(descriptor: dd)!
    dd.isDepthWriteEnabled = false
    readOnly = dev.makeDepthStencilState(descriptor: dd)!
    let loader = MTKTextureLoader(device: dev)
    images = try [
      forest ? "Boathouses/Shore.png" : closed ? "Closing/Shore.png" : "Pier/Panorama.png", "skin_albedo.jpg", "hair_ponytail01.png", "Complexion.png",
      "Pier/Surfaces.png", "Features.png", "SkinDetails.png", "eye.jpg", "eyelash.png",
      "Pier/Leaves.png", closed ? "Closing/Signs.jpg" : "Pier/Signs.jpg", "Pier/Hair.png",
    ].map {
      try loader.newTexture(
        URL: Resources.url($0), options: [.SRGB: false, .generateMipmaps: true])
    }
    sunMap = try Self.target(dev, 2048, 2048, format: .depth32Float)
    portraitMap = try Self.target(dev, 1024, 1024, format: .depth32Float)
  }

  /// Compiles the pictures of an hour ahead, so that the first of them does not come late. It takes a
  /// moment, so call it away from the main thread.
  nonisolated func prepare(_ hour: Hour) throws { _ = try lamplighter.light(hour) }

  private nonisolated static func lighting(
    _ hour: Hour, on dev: MTLDevice, source: String, samples count: Int
  ) throws -> Lighting {
    var options: MTLCompileOptions?
    if hour != .evening {
      options = MTLCompileOptions()
      options?.preprocessorMacros = ["DUSK": 1 as NSNumber]
      // A white morning is lit from the sky as well, only from another one. The ground differs.
      if hour.white {
        options?.preprocessorMacros?["WHITE"] = 1 as NSNumber
        options?.preprocessorMacros?[hour == .still ? "TARN" : "HUT"] = 1 as NSNumber
      }
      // The sums over four neighbours need an A14 or later.
      if dev.supportsFamily(.apple7) { options?.preprocessorMacros?["QUADS"] = 1 as NSNumber }
    }
    let library = try dev.makeLibrary(source: source, options: options)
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
        submerged: try pipeline("perform", "waterline", format: format, samples: samples),
        resident: try pipeline("enact", "resident", format: format, samples: samples),
        wader: try pipeline("enact", "wader", format: format, samples: samples),
        crown: try pipeline("enact", "crown", format: format, samples: samples),
        near: .init(
          solid: try pipeline("nearing", "nearby", format: format, samples: samples),
          hair: try pipeline("combed", "tress", format: format, samples: samples)))
    }
    var light = Lighting(
      mirrored: try look(.bgra8Unorm, 1), viewed: try look(.rgba16Float, count),
      water: try pipeline("sky", "lake", samples: count),
      fleece: try pipeline("held", "fleece", samples: count),
      lens: try pipeline("sky", "finishLens", format: .bgra8Unorm, depth: false),
      pierShadow: try pipeline("beach"),
      leafShadow: try pipeline("beach", "dapple", format: .invalid),
      actorShadow: try pipeline("perform"), castShadow: try pipeline("enact"),
      nearShadow: try pipeline("nearing"),
      comb: try dev.makeComputePipelineState(function: library.makeFunction(name: "comb")!))
    if hour == .evening {
      light.swell = try pipeline("heave", "heaving", samples: count)
      light.bead = try pipeline("spatter", "bead", blend: .sum, depth: false)
      light.drench = try pipeline("sky", "drench", depth: false)
    } else {
      light.touch = try pipeline("sky", "touch", depth: false)
    }
    return light
  }

  /// Where she is on this frame. The close shadow map follows her through the jump.
  private func body(_ pose: PierPerformance.Pose, _ shot: PierShot) -> SIMD4<Float> {
    let p = pose[0] * SIMD4<Float>(0, 0, 0.9, 1)
    return .init(p.x, p.y, p.z, shot.childhood ? 1.05 : 1.12)
  }

  /// Somebody in the picture, posed.
  private struct Company {
    let person: Person
    let mesh: PierMesh
    let parts: [PierMesh.Layout.Part]
    let pose: Skeleton.Pose
    var guise: SIMD4<Float>
    let low, high: SIMD3<Float>
    let dry: Bool
    /// The finer version of them, when they are close enough for it to show, and the height of their head
    /// in pixels.
    let near: Near?
    let size: Float
  }
  /// The part of a body to draw, by its height above the lake. The water can only hide what lies
  /// below 3 cm, ripples included. The two halves overlap by a millimetre.
  private enum Level {
    case whole, clear, wet, mirrored
    var plane: SIMD2<Float> {
      switch self {
      case .whole: .init(0, 1)
      case .clear: .init(1, -0.03)
      case .wet: .init(-1, 0.031)
      case .mirrored: .init(1, 0)
      }
    }
  }
  /// Whether no part of a body reaches the lake, judged by the lowest joint.
  private static func dry(_ places: [SIMD3<Float>]) -> Bool {
    places.allSatisfy { $0.z > 0.2 }
  }
  /// Off only for pictures that compare the two versions of somebody.
  var showsNear = true
  private func company(_ shot: PierShot, acts: Acts, eye: SIMD3<Float>, reach: Float, height: Int) -> [Company] {
    shot.people.compactMap { person in
      guard let cast = casts.first(where: { $0.members[person.id] != nil }), let member = cast.members[person.id]
      else { return nil }
      // Elin's own body is drawn by itself. Here she only gets what she has put on since.
      let elin = person.id == "elin"
      let skeleton = elin ? Skeleton(rest: performance.rest) : member.skeleton
      let parts = member.parts.filter {
        ($0.extra == true ? person.wears : elin ? [] : [$0.name]).contains($0.name)
          && !person.sheds.contains($0.name)
      }
      guard !parts.isEmpty, let pose = movement(person, in: acts).pose(person.acts, on: skeleton) else { return nil }
      let places = skeleton.places(pose)
      let low = places.reduce(places[0], simd_min) - 0.3
      let high = places.reduce(places[0], simd_max) + 0.3
      // Clothes are wet at least as far up as the lake reaches now.
      let depth = -(places.map(\.z).min() ?? 0)
      let phase = Float((shot.clock + Double(low.x)).truncatingRemainder(dividingBy: 4.1))
      let blink: Float = phase > 0 && phase < 0.16 ? 1 : 0
      // In the afternoon the bathers stay some metres away, partly in the lake, where the plain version does.
      let close = showsNear && (shot.hour != .evening || person.id == "maj")
      let fine = close ? near[person.id].flatMap { $0.index.has(person.wears) ? $0 : nil } : nil
      let size = fine?.size(pose, eye: eye, reach: reach, height: height) ?? 0
      return Company(
        person: person, mesh: cast.mesh, parts: parts, pose: pose,
        guise: .init(
          person.mouth, blink, max(person.soaked, depth + 0.05), person.soaked > 1.5 ? 1 : 0),
        low: low, high: high, dry: Self.dry(places), near: Near.shows(size, of: height) ? fine : nil, size: size)
    }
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

  /// One picture by itself, for a photograph inside a scene.
  func still(_ shot: PierShot, width: Int, height: Int) throws -> CGImage {
    let d = MTLTextureDescriptor.texture2DDescriptor(
      pixelFormat: .bgra8Unorm, width: width, height: height, mipmapped: false)
    d.usage = .renderTarget
    d.storageMode = .shared
    guard let texture = device.makeTexture(descriptor: d) else {
      throw CocoaError(.fileReadUnknown)
    }
    try render(into: texture, shot: shot)
    var bytes = Data(count: width * height * 4)
    bytes.withUnsafeMutableBytes {
      texture.getBytes(
        $0.baseAddress!, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height),
        mipmapLevel: 0)
    }
    let info: CGBitmapInfo = [
      .byteOrder32Little, .init(rawValue: CGImageAlphaInfo.noneSkipFirst.rawValue),
    ]
    guard let provider = CGDataProvider(data: bytes as CFData),
      let image = CGImage(
        width: width, height: height, bitsPerComponent: 8, bitsPerPixel: 32,
        bytesPerRow: width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: info,
        provider: provider, decode: nil, shouldInterpolate: true, intent: .defaultIntent)
    else { throw CocoaError(.fileReadUnknown) }
    return image
  }

  public func render(into texture: MTLTexture, shot: PierShot, drawable: CAMetalDrawable? = nil)
    throws
  {
    try render(into: texture, shot: shot, drawable: drawable, display: nil)
  }

  func render(into texture: MTLTexture, shot: PierShot, drawable: CAMetalDrawable?,
              display: SplashFilm.Exposure?) throws {
    let began = CACurrentMediaTime()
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
      touches = try Self.target(device, (w + 1) / 2, (h + 1) / 2, format: .rgba16Float)
      mirror = try Self.target(device, max(1, w / 2), max(1, h / 2), format: .bgra8Unorm)
      mirrorDepth = try Self.target(device, max(1, w / 2), max(1, h / 2), format: .depth32Float)
    }
    guard let command = queue.makeCommandBuffer(), let parts = actor.layout.parts,
      let land = pier.layout.parts
    else {
      throw CocoaError(.fileReadUnknown)
    }
    if let display { command.addCompletedHandler { [display] _ in withExtendedLifetime(display) {} } }
    let page = try shot.page.flatMap { try pages?.texture($0, waits: drawable == nil) }
    let light = try lamplighter.light(shot.hour)
    // Dusk and the forest lake have no sun, and share all that follows from it.
    let dusk = shot.hour != .evening
    var u = shot.parameters(aspect: Float(w) / Float(h), pivot: hinge, facing: facing, mouth: speech.mouth(shot))
    u.dimensions = .init(Float(w), Float(h), 1, 0)
    // The movie on the phone uses last night's beach and performances, even at the kiosk.
    let objects = shot.take < 0 ? morningObjects : nil
    let acts = objects == nil ? self.acts : morningActs ?? self.acts
    if objects != nil { u.hour.z = 1 }
    u.hour.w = shot.eyeContact
    let elin = shot.people.first { $0.id == "elin" }
    let pose =
      elin.flatMap { movement($0, in: acts).pose($0.acts, on: Skeleton(rest: performance.rest)) }
      ?? performance.pose(shot.cues)
    if let elin { u.performance.x = elin.mouth }
    u.performance.y = shot.stir.bare ? 1 : 0
    let present = elin != nil || shot.view == nil
    let joints = Skeleton(rest: performance.rest).places(pose)
    let dry = Self.dry(joints)
    u.focus = body(pose, shot)
    let others = company(
      shot, acts: acts, eye: .init(u.camera.x, u.camera.y, u.camera.z), reach: u.lens.y, height: h)
    var lake = shot.stir
    // Eight at most, those who stir it most.
    lake.waders += shot.people.compactMap(\.acts.last).flatMap(acts.waders)
    lake.waders = Array(lake.waders.sorted { $0.z > $1.z }.prefix(8))
    var stir = lake.uniforms(on: elin != nil)
    var wave = splash.uniforms(at: shot.childhood || dusk ? -1 : shot.take)
    enum Pass: Int, CaseIterable { case sun, mirror, view, portrait }
    let sight = shot.sight(aspect: Float(w) / Float(h))
    let above = dusk ? PierSight.sky(ahead: u.camera) : .sun
    // Somebody near the hatch, and the player near enough to see what shadow they throw.
    let (low, high) = (joints.reduce(joints[0], simd_min) - 0.3, joints.reduce(joints[0], simd_max) + 0.3)
    let hers = present && PierSight.byHatch(low, high)
    let hatch = shot.hour == .dusk && distance(SIMD2(u.camera.x, u.camera.y), SIMD2(-7, -4)) < 24
      && (hers || others.contains { PierSight.byHatch($0.low, $0.high) })
    if dusk {
      u.above = .init(above.eye, 0)
      u.hour = .init(min(1, max(0, shot.gloom)), hatch ? 1 : 0, 0, 0)
      if let torch = shot.torch {
        u.torch = .init(torch.from, torch.strength)
        u.beam = .init(torch.to, 0)
      }
    }
    for pass in [Pass.sun, .portrait, .mirror, .view] where pass != .portrait || !dusk || hatch {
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
      u.take.w = Float(pass.rawValue)
      u.dimensions.z = world ? Float(samples) : 1
      u.performance.z = 0
      /// Whether somebody has to be drawn in this pass.
      func shown(_ one: Company) -> Bool {
        guard skipsUnseen else { return true }
        return switch pass {
        case .sun: above.sees(one.low, one.high)
        case .portrait: PierSight.byHatch(one.low, one.high)
        // Only what stands near the lake is reflected in it.
        case .mirror: one.high.y > -1 && sight.sees(one.low, one.high, mirrored: true)
        default: sight.sees(one.low, one.high)
        }
      }
      let combed = shadow ? [] : others.filter { $0.near != nil && shown($0) }
      if !combed.isEmpty {
        guard let enc = command.makeComputeCommandEncoder() else { throw CocoaError(.fileReadUnknown) }
        enc.setBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
        enc.setBytes(&stir, length: MemoryLayout<Stir.Uniforms>.stride, index: 6)
        enc.setTexture(sunMap, index: 4)
        enc.setTexture(portraitMap, index: 11)
        for one in combed {
          one.near?.comb(
            enc, state: light.comb, pose: one.pose, person: one.person, clock: shot.clock,
            eye: .init(u.camera.x, u.camera.y, u.camera.z), size: one.size, wet: one.guise.z)
        }
        enc.endEncoding()
      }
      guard let enc = command.makeRenderCommandEncoder(descriptor: desc) else {
        throw CocoaError(.fileReadUnknown)
      }
      if dusk, pass == .sun {
        enc.setViewport(MTLViewport(originX: 0, originY: 0, width: 640, height: 640, znear: 0, zfar: 1))
      }
      enc.setVertexBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
      enc.setFragmentBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
      enc.setVertexBytes(
        pose, length: MemoryLayout<simd_float4x4>.stride * pose.count, index: 2)
      enc.setVertexBytes(&stir, length: MemoryLayout<Stir.Uniforms>.stride, index: 6)
      enc.setFragmentBytes(&stir, length: MemoryLayout<Stir.Uniforms>.stride, index: 6)
      func place(_ at: simd_float4x4) {
        var at = at
        enc.setVertexBytes(&at, length: MemoryLayout<simd_float4x4>.stride, index: 8)
      }
      if shot.hour.white { place(matrix_identity_float4x4) }
      if !shadow {
        for (image, slot) in zip(images, [0, 1, 2, 3, 6, 7, 8, 9, 10, 12, 16, 17]) {
          enc.setFragmentTexture(image, index: slot)
        }
        enc.setFragmentTexture(sunMap, index: 4)
        enc.setFragmentTexture(portraitMap, index: 11)
        enc.setFragmentTexture(splash.height, index: 13)
        enc.setFragmentTexture(splash.froth, index: 14)
        enc.setFragmentTexture(splash.rings, index: 15)
        enc.setFragmentTexture(display?.texture ?? page ?? images[0], index: 18)
        enc.setFragmentBytes(&wave, length: MemoryLayout<PierSplash.Uniforms>.stride, index: 3)
      } else {
        enc.setFragmentTexture(images[9], index: 12)
      }
      enc.setDepthStencilState(depth)
      let look = world ? light.viewed : light.mirrored
      func seen(_ block: PierMesh.Layout.Block) -> Bool {
        if shot.childhood, block.today == true { return false }
        if (shot.later ? block.earlier : block.later) == true { return false }
        if let prop = block.prop {
          if shot.moves[prop] != nil { return false }
          guard block.extra == true ? shot.props.contains(prop) : !shot.gone.contains(prop)
          else { return false }
        }
        return switch pass {
        case .sun: block.role == 0 && (!skipsUnseen || above.sees(block.low, block.high))
        case .mirror:
          block.role < 2 && (!skipsUnseen || sight.sees(block.low, block.high, mirrored: true))
        case .view: !skipsUnseen || sight.sees(block.low, block.high)
        case .portrait: block.prop != nil && PierSight.byHatch(block.low, block.high)
        }
      }
      // The nearest thing comes first, so that nothing behind it is shaded.
      if world, let sleeves = shot.sleeves {
        sweatshirt.draw(sleeves, reach: u.lens.y, state: light.fleece, with: enc)
      }
      if pass != .portrait || dusk {
        enc.setRenderPipelineState(shadow ? light.pierShadow : look.pier)
        pier.draw(enc, part: land[0], where: seen)
        if shot.hour.white, pass != .portrait {
          for mesh in [pier] + things {
            for (prop, at) in shot.moves {
              let blocks = (mesh.named[prop] ?? []).filter { block in
                guard block.extra == true ? shot.props.contains(prop) : !shot.gone.contains(prop) else { return false }
                return switch pass {
                case .sun: block.role == 0 && above.sees(block.low, block.high, moved: at)
                case .mirror: block.role < 2 && sight.sees(block.low, block.high, moved: at, mirrored: true)
                default: sight.sees(block.low, block.high, moved: at)
                }
              }
              guard !blocks.isEmpty else { continue }
              place(at)
              for block in blocks { mesh.draw(enc, first: block.first, count: block.count) }
            }
          }
          place(matrix_identity_float4x4)
        }
        for mesh in things { if let part = mesh.layout.parts?.first { mesh.draw(enc, part: part, where: seen) } }
        if let objects, let props = objects.layout.parts {
          objects.draw(enc, part: props[0], where: seen)
          if !world { objects.draw(enc, part: props[1], where: seen) }
        }
        // The lawn is too fine to matter in shadow or reflection. The reeds are in both.
        if world { pier.draw(enc, part: land[2], where: seen) }
      }
      // Nothing is culled. The skin is open under the clothes, and the mirror image is cut open at
      // the surface, so the far side of a body does show in places.
      func cut(_ level: Level) {
        var plane = level.plane
        enc.setVertexBytes(&plane, length: MemoryLayout<SIMD2<Float>>.stride, index: 7)
      }
      cut(.whole)
      func residents(hair wanted: Bool) {
        for one in others {
          guard shown(one) else { continue }
          if let near = one.near {
            if wanted {
              enc.setRenderPipelineState(look.near.hair)
              near.hair(enc, size: one.size)
            } else {
              near.dress(
                enc, pose: one.pose, person: one.person, clock: shot.clock,
                eye: .init(u.camera.x, u.camera.y, u.camera.z), size: one.size, wet: one.guise.z)
              enc.setRenderPipelineState(shadow ? light.nearShadow : look.near.solid)
              near.body(enc, wears: one.person.wears, size: one.size, shadow: shadow)
            }
            continue
          }
          var guise = one.guise
          enc.setVertexBytes(
            one.pose, length: MemoryLayout<simd_float4x4>.stride * one.pose.count, index: 2)
          enc.setVertexBytes(&guise, length: MemoryLayout<SIMD4<Float>>.stride, index: 5)
          enc.setFragmentBytes(&guise, length: MemoryLayout<SIMD4<Float>>.stride, index: 5)
          for part in one.parts {
            let hair = part.name == "hair"
            guard hair == wanted else { continue }
            enc.setRenderPipelineState(shadow ? light.castShadow : hair ? look.crown : look.resident)
            let solid = !shadow && !hair
            cut(!solid ? .whole : pass == .mirror ? .mirrored : one.dry ? .whole : .clear)
            if display != nil || page != nil, part.name == "phone", let handset {
              handset.draw(enc)
              continue
            }
            one.mesh.draw(enc, part: part)
            guard solid, world, !one.dry else { continue }
            enc.setRenderPipelineState(look.wader)
            cut(.wet)
            one.mesh.draw(enc, part: part)
          }
        }
        cut(.whole)
        if !others.isEmpty {
          enc.setVertexBytes(
            pose, length: MemoryLayout<simd_float4x4>.stride * pose.count, index: 2)
        }
      }
      if pass != .portrait || dusk { residents(hair: false) }
      // Strands are too fine for the wide shadow map. The head shades the ground.
      // Everything solid comes before them, so that nothing hidden is shaded.
      func tresses() { if !shadow { residents(hair: true) } }
      // Leaves and water come after everything that can hide them. The water fills whatever
      // is still at the far plane, including the samples her submerged body leaves open.
      func backdrop() {
        // At dusk the crowns are too high to shade anything in particular.
        if pass != .portrait, !shadow || !dusk {
          enc.setRenderPipelineState(shadow ? light.leafShadow : look.foliage)
          pier.draw(enc, part: land[1], where: seen)
        }
        guard world else { return }
        enc.setFragmentTexture(mirror, index: 5)
        if wave.on > 0, let swell = light.swell {
          // The lake she has set moving, in front of the flat one.
          enc.setRenderPipelineState(swell)
          enc.setVertexBytes(&wave, length: MemoryLayout<PierSplash.Uniforms>.stride, index: 3)
          enc.setVertexTexture(splash.height, index: 13)
          enc.setVertexTexture(splash.rings, index: 15)
          enc.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 180 * 180 * 6)
        }
        enc.setDepthStencilState(readOnly)
        enc.setRenderPipelineState(light.water)
        enc.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        enc.setDepthStencilState(depth)
        // The strands break the surface. Keep their colour through the thin layer of water,
        // with the board and its beam still occluding the knot from above.
        if let objects, let props = objects.layout.parts {
          enc.setRenderPipelineState(look.pier)
          objects.draw(enc, part: props[1], where: seen)
        }
      }
      // Under the surface she has no reflection, only what shows through the water.
      let mapped = !dusk ? pass != .sun : pass == .sun ? above.sees(low, high) : pass != .portrait || hers
      if present && mapped && (world || shadow || shot.take < 10.95) {
        enum Layer { case solid, soft, glass }
        func person(_ layer: Layer) {
          for part in parts where elin?.sheds.contains(part.name) != true {
            let soft = part.name == "groom" || part.name == "features"
            let glazed = part.name == "lens"
            guard layer == (glazed ? .glass : soft ? .soft : .solid) else { continue }
            // Once she is in the lake, her body fades into the water below the surface.
            // The splash throws that surface about, so then all of her is drawn that way.
            let swims = layer == .solid && world && !dry && (shot.take > 10.8 || elin != nil)
            if shadow {
              enc.setRenderPipelineState(light.actorShadow)
            } else {
              enc.setRenderPipelineState(
                glazed ? look.glass : soft ? look.strands
                  : swims && elin == nil ? look.submerged : look.actor)
            }
            cut(
              shadow || layer != .solid || dry || (swims && elin == nil) ? .whole
                : swims ? .clear : .mirrored)
            // Single hairs only matter in the direct view.
            actor.draw(enc, part: part, broad: !world)
            guard swims, elin != nil else { continue }
            enc.setRenderPipelineState(look.submerged)
            cut(.wet)
            actor.draw(enc, part: part)
          }
          cut(.whole)
        }
        func sibling(_ present: Bool) {
          u.performance.z = present ? 1 : 0
          enc.setVertexBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
          enc.setFragmentBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
        }
        let family = world && shot.childhood
        func everyone(_ layer: Layer) {
          person(layer)
          guard family else { return }
          sibling(true)
          person(layer)
          sibling(false)
        }
        everyone(.solid)
        tresses()
        everyone(.soft)
        backdrop()
        if !shadow { everyone(.glass) }
      } else {
        tresses()
        backdrop()
      }
      enc.endEncoding()
    }
    u.take.w = Float(Pass.view.rawValue)
    var picture = sensor
    let spray = wave.on > 0 ? splash.airborne(at: shot.take) : 0..<0
    if !spray.isEmpty, let bead = light.bead, let drench = light.drench {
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
      gather.setRenderPipelineState(bead)
      gather.setVertexBuffer(splash.drops, offset: 0, index: 4)
      gather.setVertexTexture(sunMap, index: 4)
      gather.drawPrimitives(
        type: .triangle, vertexStart: 0, vertexCount: 6, instanceCount: spray.count,
        baseInstance: spray.lowerBound)
      gather.endEncoding()
      let pour = try layer(drenched, clear: false)
      pour.setRenderPipelineState(drench)
      pour.setFragmentTexture(film, index: 1)
      pour.setFragmentTexture(images[0], index: 2)
      pour.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
      pour.endEncoding()
      picture = drenched
    }
    let near = samples == 1 ? sceneDepth : resolvedDepth
    u.dimensions.w = near == nil ? 0 : 1
    if let near, let touch = light.touch {
      let desc = MTLRenderPassDescriptor()
      desc.colorAttachments[0].texture = touches
      desc.colorAttachments[0].loadAction = .dontCare
      desc.colorAttachments[0].storeAction = .store
      guard let enc = command.makeRenderCommandEncoder(descriptor: desc) else {
        throw CocoaError(.fileReadUnknown)
      }
      enc.setRenderPipelineState(touch)
      enc.setFragmentBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
      enc.setFragmentTexture(near, index: 1)
      enc.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
      enc.endEncoding()
    }
    let output = MTLRenderPassDescriptor()
    output.colorAttachments[0].texture = texture
    output.colorAttachments[0].loadAction = .dontCare
    output.colorAttachments[0].storeAction = .store
    guard let finish = command.makeRenderCommandEncoder(descriptor: output) else {
      throw CocoaError(.fileReadUnknown)
    }
    finish.setRenderPipelineState(light.lens)
    finish.setFragmentBytes(&u, length: MemoryLayout<PierUniforms>.stride, index: 1)
    finish.setFragmentTexture(picture, index: 0)
    // The slot must be filled even when the shader skips it.
    finish.setFragmentTexture(near ?? sunMap, index: 1)
    finish.setFragmentTexture(touches, index: 2)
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
          cadence.present(drawable, on: command, drawn: began)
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
      cost = command.gpuEndTime - command.gpuStartTime
    }
  }
}
