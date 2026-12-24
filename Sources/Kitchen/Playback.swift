import MetalKit
import SwiftUI

enum Phase {
  case ready, playing, paused, choice, ended
}

struct Timeline {
  private(set) var phase: Phase = .ready
  private(set) var time: Double = 0
  private(set) var answered = false

  mutating func play() {
    if phase == .ended { self = Timeline() }
    if phase == .ready || phase == .paused { phase = .playing }
  }

  mutating func pause() {
    if phase == .playing { phase = .paused }
  }

  mutating func tick(_ seconds: Double, score: Performance) {
    guard phase == .playing else { return }
    if !answered && seconds >= score.choice {
      time = score.choice
      phase = .choice
    } else if seconds >= score.duration {
      time = score.duration
      phase = .ended
    } else {
      time = seconds
    }
  }

  mutating func answer(ask: Bool, score: Performance) {
    guard phase == .choice else { return }
    answered = true
    time = ask ? score.choice : score.silentReply
    phase = .playing
  }
}

@MainActor
final class Playback: NSObject, ObservableObject, MTKViewDelegate {
  private var sounds: Sounds?
  private(set) var renderer: KitchenRenderer?
  private var timeline = Timeline()
  private var focus: Float = 0
  private var lastFrame: CFTimeInterval = 0
  private var wait: Double = 0
  private var replyStart: Double?
  private var active = true
  private var redraw = true
  private var starting = false
  #if os(iOS)
    private var benchmark = SceneBenchmark(.kitchen)
    private var benchmarkScheduled = false
    private weak var benchmarkView: MTKView?
  #endif
  @Published private(set) var phase: Phase = .ready {
    didSet { keepAwake(phase == .playing) }
  }
  @Published private(set) var caption: String?
  @Published private(set) var canLook = false
  @Published var looking = false
  @Published var error: String? {
    didSet { if error != nil { keepAwake(false) } }
  }
  var score: Performance? { renderer?.performance }

  override init() {
    super.init()
    do {
      renderer = try KitchenRenderer()
      sounds = try Sounds(
        ["Kitchen": Resources.url("Kitchen.m4a"), "Room": Resources.url("Room.m4a")],
        looping: ["Room"],
        logging: ProcessInfo.processInfo.arguments.contains {
          $0.hasPrefix("--kitchen-benchmark-")
        })
      #if DEBUG
      if ProcessInfo.processInfo.arguments.contains("--silent-test") { sounds?.volume(0) }
      #endif
      sounds?.onReturn = { [weak self] in self?.roomTone() }
    } catch { self.error = error.localizedDescription }
  }

  func play() {
    if phase == .ended { replyStart = nil }
    timeline.play()
    startAudio()
  }

  /// The scene waits for the speech, so that her lips never run ahead of it.
  private func startAudio() {
    guard !starting, let sounds else { return }
    starting = true
    sounds.start("Kitchen", from: timeline.time) { [weak self] outcome in
      Task { @MainActor [weak self] in self?.started(outcome) }
    }
    sounds.pause("Room")
  }

  private func started(_ outcome: Sounds.Outcome) {
    starting = false
    if outcome == .started && active {
      redraw = true
    } else {
      sounds?.pauseAll()
      timeline.pause()
      if outcome == .failed && active {
        error = KitchenRenderer.Failure("Unable to start sound.").localizedDescription
      }
    }
    phase = timeline.phase
  }

  func pause() {
    guard phase == .playing else { return }
    sounds?.pause("Kitchen")
    timeline.pause()
    phase = timeline.phase
  }

  func answer(ask: Bool) {
    guard let score, phase == .choice else { return }
    timeline.answer(ask: ask, score: score)
    replyStart = timeline.time
    startAudio()
  }

  func changeActivity(_ on: Bool) {
    active = on
    if !on {
      pause()
      sounds?.pauseAll()
      keepAwake(false)
      #if os(iOS)
        if benchmarkScheduled { finishBenchmark("interrupted") }
      #endif
    }
    roomTone()
    redraw = true
  }

  /// The room is heard while she waits for an answer.
  private func roomTone() {
    if active && timeline.phase == .choice { sounds?.resume("Room") }
  }

  func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) { redraw = true }

  #if os(iOS)
    private func scheduleBenchmark(_ view: MTKView) {
      benchmarkScheduled = true
      benchmarkView = view
      Task { [weak self, weak view] in
        // Let the SwiftUI layout, orientation and initial drawable settle.
        try? await Task.sleep(for: .seconds(1))
        guard let self, self.active, let view, let renderer = self.renderer,
              let benchmark = self.benchmark else { return }
        benchmark.configure(view)
        self.sounds?.volume(0)
        do {
          try benchmark.save(
            "running", gpu: renderer.device.name, samples: renderer.sampleCount, sounds: [])
          self.play()
        } catch {
          self.error = error.localizedDescription
          self.finishBenchmark("failed")
        }
      }
    }

    private func finishBenchmark(_ status: String) {
      guard let benchmark, let renderer else { return }
      self.benchmark = nil
      benchmark.restore(benchmarkView)
      sounds?.volume(1)
      Task {
        // Include presentations that trail the last audio tick.
        try? await Task.sleep(for: .milliseconds(700))
        do { try benchmark.save(
            status, gpu: renderer.device.name, samples: renderer.sampleCount,
            sounds: sounds?.starts ?? []) }
        catch { self.error = error.localizedDescription }
      }
    }
  #endif

  func draw(in view: MTKView) {
    let drawStart = CACurrentMediaTime()
    guard active, error == nil, let sounds, let renderer, let score,
      redraw || phase == .playing || phase == .choice,
      let drawable = view.currentDrawable
    else { return }
    let now = CACurrentMediaTime()
    #if os(iOS)
      if benchmark != nil && !benchmarkScheduled { scheduleBenchmark(view) }
      let tracing = benchmark != nil && (phase == .playing || phase == .choice)
    #endif
    let dt = min(0.1, now - lastFrame)
    lastFrame = now
    if phase == .playing {
      // The speech sets the time. It is idle after the last word, or when a call comes in.
      let speech = sounds.clock("Kitchen", at: now)
      let ended = speech.state == .idle && timeline.time > score.duration - 0.5
      timeline.tick(ended ? score.duration : speech.time, score: score)
      if timeline.phase == .choice {
        sounds.pause("Kitchen")
        sounds.start("Room")
        wait = 0
      } else if timeline.phase == .playing && speech.state == .idle {
        timeline.pause()
      }
      if phase != timeline.phase { phase = timeline.phase }
    }
    let t = timeline.time
    let text = score.line(at: t)?.text
    if caption != text { caption = text }
    let hand = t >= 21 && t < score.choice
    if canLook != hand {
      canLook = hand
      if !hand { looking = false }
    }
    if phase == .choice { wait += dt }
    #if os(iOS)
      if tracing {
        let inspect = t >= 22.7 && t < 27
        if looking != inspect { looking = inspect }
      }
    #endif
    focus += ((looking ? 1 : 0) - focus) * Float(1 - exp(-dt * 6))
    let progress = replyStart.map { Float(max(0, t - $0) / 0.64) } ?? 1
    #if os(iOS)
      if tracing, let benchmark {
        let id = benchmark.trace.begin(.init(
          scene: t, draw: drawStart, acquired: now, focus: focus, choice: phase == .choice,
          width: drawable.texture.width, height: drawable.texture.height,
          thermal: ProcessInfo.processInfo.thermalState.rawValue))
        renderer.traceFrame = (benchmark.trace, id, benchmark.paced)
      }
    #endif
    do {
      try renderer.render(
        into: drawable.texture, time: t, focus: focus,
        waiting: phase == .choice ? wait : 0,
        resuming: progress < 1 ? (wait, progress) : nil, drawable: drawable)
      redraw = false
      #if os(iOS)
        if tracing {
          if phase == .choice && wait >= 1 && !starting { answer(ask: true) }
          if phase == .ended { finishBenchmark("complete") }
          if phase == .paused { finishBenchmark("paused") }
        }
      #endif
    } catch {
      sounds.pauseAll()
      self.error = error.localizedDescription
      #if os(iOS)
        finishBenchmark("failed")
      #endif
    }
  }
}
