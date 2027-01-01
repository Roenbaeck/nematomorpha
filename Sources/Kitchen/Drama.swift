import MetalKit
import SwiftUI

/// A recorded line: who says it, what the caption shows, and how far the mouth opens,
/// thirty times a second.
struct Line: Decodable, Sendable {
  let who, text: String
  let seconds: Double
  let mouth: [Float]
  /// Where each sentence begins, in a recording that is played again in parts.
  var sentences: [Double]?
  /// The shape of the lips, for those we see up close. They have a file of their own beside the lines.
  var lips: [Lips]?
  static func load(_ file: String) throws -> [String: Line] {
    var lines = try JSONDecoder().decode([String: Line].self, from: Data(contentsOf: Resources.url(file)))
    if let beside = try? Resources.url(file.replacingOccurrences(of: "Lines", with: "Lips")) {
      let shapes = try JSONDecoder().decode([String: [Lips]].self, from: Data(contentsOf: beside))
      for (name, lips) in shapes { lines[name]?.lips = lips }
    }
    return lines
  }
  func lips(at time: Double) -> Lips? {
    guard let lips, time >= 0, Int(time * 30) < lips.count else { return nil }
    let i = Int(time * 30)
    var now = lips[i].toward(lips[min(i + 1, lips.count - 1)], Float(time * 30 - Double(i)))
    let end = Double(lips.count) / 30
    now.speaks = PierCue.ease(0, 0.3, time) * (1 - PierCue.ease(end - 0.3, end, time))
    return now
  }
  func mouth(at time: Double) -> Float {
    let i = Int(time * 30)
    guard mouth.indices.contains(i) else { return 0 }
    return (mouth[max(0, i - 1)] + 2 * mouth[i] + mouth[min(i + 1, mouth.count - 1)]) / 4
  }
}

/// The shape of a mouth while it speaks, from Tools/Near/lips.py.
struct Lips: Decodable, Sendable, Equatable {
  /// jaw, purse, wide, press, tuck, lift, weight, and how far into speaking the face is
  private var shape: SIMD8<Float>
  var jaw: Float { shape[0] }
  var purse: Float { shape[1] }
  var wide: Float { shape[2] }
  var press: Float { shape[3] }
  var tuck: Float { shape[4] }
  var lift: Float { shape[5] }
  var weight: Float { shape[6] }
  var speaks: Float {
    get { shape[7] }
    set { shape[7] = newValue }
  }
  init(_ shape: SIMD8<Float>) { self.shape = shape }
  init(from decoder: Decoder) throws {
    var row = try decoder.unkeyedContainer()
    var shape = SIMD8<Float>.zero
    for i in 0..<7 { shape[i] = try row.decode(Float.self) / 100 }
    self.shape = shape
  }
  func toward(_ next: Lips, _ part: Float) -> Lips { Lips(shape + (next.shape - shape) * part) }
}

/// How a scene begins: where the player left off, or from the start. Only somebody who asks to start
/// again gives up the saved place at once.
enum SceneEntry { case resumed, fresh, again }

/// Something that can be heard, and the moment on the scene's clock when it began.
struct Voice: Sendable, Equatable {
  let name: String
  let since: Double
}

/// A scene as a function of time and the player's choices. It knows nothing of the screen or
/// the loudspeaker, so a test can play it through in a moment.
protocol Drama: Equatable {
  associatedtype Choice
  associatedtype Picture: Equatable
  /// Seconds since the scene began.
  var now: Double { get }
  /// Names the moment in a timing report.
  var mark: Double { get }
  /// Nothing more happens by itself.
  var finished: Bool { get }
  var shot: Picture { get }
  /// All that sounds at this moment. The player starts and stops the recordings to match.
  var heard: [Voice] { get }
  /// How loud one of them is where the player stands, from 0 to 1.
  func level(_ name: String) -> Float
  /// How long a sound that ends before its time takes to die away.
  func fading(_ name: String) -> Double
  mutating func advance(by seconds: Double)
  mutating func act(_ choice: Choice)
  /// Whether a choice shows that the player wants to go on after a call has taken the sound.
  func resumes(_ choice: Choice) -> Bool
}

extension Drama {
  func level(_ name: String) -> Float { 1 }
  func fading(_ name: String) -> Double { 0.45 }
  func resumes(_ choice: Choice) -> Bool { true }
}

/// A scene may move between the beach, the kitchen and the recorded image.
@MainActor protocol SceneDrawing<Picture>: AnyObject {
  associatedtype Picture
  var device: MTLDevice { get }
  var sampleCount: Int { get }
  var traceFrame: (trace: FrameTrace, index: Int, paced: Bool)? { get set }
  func render(into texture: MTLTexture, shot: Picture, drawable: CAMetalDrawable?) throws
}

extension PierRenderer: SceneDrawing {}

/// Runs a scene: moves its clock, draws its picture and keeps its sounds in step.
@MainActor final class ScenePlayer<Scene: Drama>: NSObject, ObservableObject, MTKViewDelegate {
  @Published var scene: Scene
  @Published var error: String? {
    didSet { if error != nil { keepAwake(false) } }
  }
  @Published var captioned = true
  /// Time stands still while the menu is open.
  @Published var held = false {
    didSet {
      guard held != oldValue else { return }
      if !held { lost = false }
      hush()
    }
  }
  let renderer: any SceneDrawing<Scene.Picture>
  let sounds: Sounds
  private var active = true
  /// A phone call or an alarm has taken the sound. The story waits.
  @Published private(set) var lost = false
  private var last = CACurrentMediaTime()
  private var lastShot: Scene.Picture?
  /// The picture of the end has been drawn.
  private var ended = false
  private var playing: [Voice] = []
  private var levels: [String: Float] = [:]
  /// Called after every step, to save progress.
  var onChange: ((Scene) -> Void)?
  #if os(iOS)
    var benchmark: SceneBenchmark?
    /// Finds the way through the scene for a measurement.
    var guide: ((Scene) -> Scene.Choice?)?
    private var benchmarkStart: Double?
  #endif

  init(_ scene: Scene, renderer: any SceneDrawing<Scene.Picture>, sounds: Sounds) {
    self.scene = scene
    self.renderer = renderer
    self.sounds = sounds
    super.init()
    sounds.prepare()
    sounds.onReturn = { [weak self] in
      guard let self else { return }
      lost = false
      playing = []
      hush()
    }
    sounds.onLoss = { [weak self] in
      self?.lost = true
      self?.hush()
    }
  }

  func perform(_ choice: Scene.Choice) {
    // iOS does not promise to say when the sound is free again.
    if lost, scene.resumes(choice) {
      lost = false
      hush()
    }
    scene.act(choice)
    onChange?(scene)
  }

  private var running: Bool { active && !held && !lost }
  /// Starts what has begun and stops what is over. A sound joins the picture where it has got to.
  private func listen() {
    let heard = running ? scene.heard : []
    for voice in playing where !heard.contains(voice) {
      if scene.now - voice.since < sounds.duration(voice.name) || sounds.loops(voice.name) {
        sounds.fade(voice.name, over: scene.fading(voice.name))
      }
    }
    for name in Set(heard.map(\.name)) {
      let level = scene.level(name)
      guard abs(level - (levels[name] ?? 1)) > 0.015 else { continue }
      levels[name] = level
      sounds.gain(name, level)
    }
    for voice in heard where !playing.contains(voice) {
      sounds.start(voice.name, from: max(0, scene.now - voice.since), joining: true)
    }
    playing = heard
  }
  private func hush() {
    last = CACurrentMediaTime()
    if !running {
      sounds.pauseAll()
      playing = []
      keepAwake(false)
    }
  }
  func activity(_ enabled: Bool) {
    active = enabled
    lost = false
    hush()
  }

  func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) { lastShot = nil }
  func draw(in view: MTKView) {
    let now = CACurrentMediaTime()
    #if os(iOS)
      if active { followRoute(view, at: now) }
    #endif
    let dt = min(now - last, 0.12)
    last = now
    guard active, error == nil else { return }
    keepAwake(running && !scene.finished)
    if running {
      let before = scene
      scene.advance(by: dt)
      if scene != before { onChange?(scene) }
      listen()
    }
    // Behind the black picture at the end nothing has to be drawn again.
    if scene.finished, ended, lastShot != nil { return }
    let shot = scene.shot
    guard shot != lastShot, let drawable = view.currentDrawable else { return }
    #if os(iOS)
      if benchmarkStart != nil, let benchmark {
        let id = benchmark.trace.begin(
          .init(
            scene: scene.mark, draw: now, acquired: CACurrentMediaTime(),
            focus: 0, choice: false, width: drawable.texture.width,
            height: drawable.texture.height,
            thermal: ProcessInfo.processInfo.thermalState.rawValue))
        renderer.traceFrame = (benchmark.trace, id, benchmark.paced)
      }
    #endif
    do {
      try renderer.render(into: drawable.texture, shot: shot, drawable: drawable)
      lastShot = shot
      ended = scene.finished
    } catch { self.error = error.localizedDescription }
  }

  #if os(iOS)
    private func followRoute(_ view: MTKView, at now: Double) {
      guard let run = benchmark else { return }
      guard let start = benchmarkStart else {
        benchmarkStart = now
        run.configure(view)
        return
      }
      if let choice = guide?(scene) { perform(choice) }
      let done = scene.finished
      guard done || now - start > 300 else { return }
      benchmark = nil
      run.restore(view)
      Task {
        // Include frames that reach the screen after the last one was drawn.
        try? await Task.sleep(for: .milliseconds(700))
        do {
          try run.save(
            done ? "complete" : "stopped", gpu: renderer.device.name,
            samples: renderer.sampleCount, sounds: sounds.starts)
        } catch { self.error = error.localizedDescription }
      }
    }
  #endif
}

/// The picture of a scene with its controls on top. It rests while the app is in the background.
struct SceneFrame<Scene: Drama, Overlay: View>: View {
  @ObservedObject var player: ScenePlayer<Scene>
  @ViewBuilder let overlay: Overlay
  @Environment(\.scenePhase) private var phase
  var body: some View {
    ZStack {
      Color.black
      SceneStage(device: player.renderer.device, delegate: player).allowsHitTesting(false)
      if let error = player.error {
        Text(error).padding(28).foregroundStyle(.white)
      } else {
        overlay
      }
    }
    .ignoresSafeArea()
    .onChange(of: phase) { _, value in player.activity(value == .active) }
    .onDisappear { player.activity(false) }
    #if os(iOS)
      .statusBarHidden()
      .persistentSystemOverlays(.hidden)
    #endif
  }
}
