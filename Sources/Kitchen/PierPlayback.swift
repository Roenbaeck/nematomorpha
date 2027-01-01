import MetalKit
import SwiftUI

enum PierPhase: Equatable {
  case message, arrive, walkOut, bend, walkAcross, tip, match, settle, ready
  case recording, review, chosen
}

enum PierAction {
  case lower, walk, photo, assist, record, pause, play, back, forward, keep, chooseAgain
  case archive, restart
  case seek(Int)
  case look(SIMD2<Float>)
  case zoom(SIMD2<Float>)
  case center, captions, kitchen, onward, rejoin, evening, morning, splash, depth, pool, boathouses, closing, asking
}

/// A saved film points into an immutable, versioned 30 Hz performance, independent
/// of frame drops during live play. Frame zero through 419 remain addressable.
struct PierFilm: Codable, Equatable {
  static let count = 420
  static let version = "talluddsbadet-1"
  static var testing: Bool {
    ProcessInfo.processInfo.arguments.contains {
      $0 == "--opening-test" || $0.hasPrefix("--pier-benchmark-")
    }
  }
  static var store: UserDefaults {
    testing ? UserDefaults(suiteName: "OpeningUITest")! : .standard
  }
  let asset: String
  let selected: Int?
  init(selected: Int? = nil) {
    self.asset = Self.version
    self.selected = selected.map { min(Self.count - 1, max(0, $0)) }
  }
  static func frame(at time: Double) -> Int {
    min(count - 1, max(0, Int((time * 30).rounded())))
  }
  static func time(_ frame: Int) -> Double { Double(min(count - 1, max(0, frame))) / 30 }
  static func caption(at position: Double) -> String? {
    switch position {
    case 1.87..<5.27: "Wait, wait. I need a proper run-up!"
    case 5.38..<6.51: "[A scrape, two knocks]"
    case 10.91..<12.47: "[Splash]"
    case 12.94...14: "[Elin laughs]"
    default: nil
    }
  }
  static func load(from store: UserDefaults) -> Self? {
    guard let data = store.data(forKey: version),
      let film = try? JSONDecoder().decode(Self.self, from: data),
      film.asset == version
    else { return nil }
    return film
  }
  func save(to store: UserDefaults) {
    store.set(try? JSONEncoder().encode(self), forKey: Self.version)
  }
}

struct PierSequence {
  static let walkDuration = 3.64
  static let offset = SIMD2<Float>(0.155, -0.063)
  var phase: PierPhase = .message
  var saved: PierFilm?
  var elapsed = 0.0
  var now = 0.0
  var angle = SIMD2<Float>.zero
  var playing = false
  var position = 0.0
  var enlarged = false
  /// Seconds since she began to speak, and since the last walk ended.
  private var spoken = -1.0
  private var waited = 0.0
  var frame: Int { PierFilm.frame(at: position) }
  var viewingFilm: Bool { phase == .review || phase == .recording || phase == .chosen }
  var canLook: Bool { [.arrive, .bend, .tip, .match].contains(phase) }
  /// Her performance flows from one phase into the next, whenever the player acts.
  private var cues: [PierCue] {
    // The first step of either turn comes at about 0.8 s.
    let blend = PierCue.ease(0, 0.7, elapsed)
    switch phase {
    case .message, .arrive: return PierCue.arrival(spoken: spoken, now: now)
    case .walkOut:
      return PierCue.arrival(spoken: spoken, now: now)
        + [PierCue(scene: .follow, time: elapsed, share: blend)]
    case .bend: return PierCue.waiting(after: .follow, for: waited, now: now)
    case .walkAcross:
      return PierCue.waiting(after: .follow, for: waited, now: now)
        + [PierCue(scene: .across, time: elapsed, share: blend)]
    case .tip, .match, .settle, .ready:
      return PierCue.waiting(after: .across, for: waited, now: now)
    case .recording where position < 0.5:
      return PierCue.waiting(after: .across, for: waited, now: now)
        + [PierCue(scene: .take, time: cursor, share: PierCue.ease(0, 0.5, position))]
    case .recording, .review, .chosen: return [PierCue(scene: .take, time: cursor)]
    }
  }
  /// Playback runs between the frames. A held picture is always one of the 420.
  private var cursor: Double {
    playing ? min(position, PierFilm.time(Self.last)) : PierFilm.time(frame)
  }
  private static let last = PierFilm.count - 1
  var shot: PierShot {
    if viewingFilm {
      var shot = PierShot(take: cursor, look: angle, zoom: enlarged ? 1.94 : 1)
      shot.cues = cues
      if phase == .recording, position < 0.5 {
        shot.people = PierShot.bathers([(now, 1), (cursor, PierCue.ease(0, 0.5, position))])
      }
      return shot
    }
    var walk = 0.0
    var aim = angle
    switch phase {
    case .walkOut: walk = min(1, elapsed / Self.walkDuration)
    case .bend: walk = 1
    case .walkAcross:
      walk = 1 + min(1, elapsed / Self.walkDuration)
      aim = Self.offset * Float(max(0, (walk - 1.6) / 0.4))
    case .tip, .match, .settle, .ready:
      walk = 2
      if phase == .settle {
        let k = Float(min(1, elapsed / 0.55))
        aim *= 1 - k * k * (3 - 2 * k)
      }
    default: break
    }
    var shot = PierShot(
      walk: walk, look: aim, clock: now, speaking: phase == .arrive ? elapsed : -1)
    shot.cues = cues
    return shot
  }

  var caption: String? {
    switch phase {
    case .arrive where elapsed < 2.12: return "They’re prescription now."
    case .recording, .review: return PierFilm.caption(at: position)
    case .chosen where elapsed < 3.36: return "Hey! Let me see it before you send it."
    default: return nil
    }
  }

  mutating func enter(_ next: PierPhase) {
    phase = next
    elapsed = 0
    if next == .arrive { spoken = 0 }
  }
  mutating func advance(by dt: Double, audio: Double? = nil) {
    elapsed += dt
    now += dt
    waited += dt
    if spoken >= 0 { spoken += dt }
    switch phase {
    case .walkOut where elapsed >= Self.walkDuration:
      waited = 0
      enter(.bend)
    case .walkAcross where elapsed >= Self.walkDuration:
      waited = 0
      angle = Self.offset
      enter(.tip)
    case .settle where elapsed >= 0.55:
      angle = .zero
      enter(.ready)
    case .recording, .review:
      guard playing else { return }
      position = audio ?? (position + dt)
      if position >= 14 {
        playing = false
        position = PierFilm.time(419)
        if phase == .recording {
          saved = PierFilm()
          enter(.review)
        }
      }
    default: break
    }
  }
  mutating func act(_ action: PierAction) {
    switch action {
    case .lower where phase == .message: enter(.arrive)
    case .walk where phase == .arrive || phase == .bend:
      angle = .zero
      enter(phase == .arrive ? .walkOut : .walkAcross)
    case .photo where phase == .tip: enter(.match)
    case .photo where phase == .match: enter(.tip)
    case .assist where phase == .match: enter(.settle)
    case .look(let delta) where canLook || enlarged:
      angle += delta
      angle.y = min(0.52, max(-0.88, angle.y))
      if enlarged {
        angle.x = min(0.43, max(-0.43, angle.x))
        angle.y = min(0.2, max(-0.2, angle.y))
      }
      if phase == .match && simd_length(angle) < 0.033 { enter(.settle) }
    case .center where canLook:
      angle = phase == .tip ? Self.offset : .zero
      if phase == .match { enter(.settle) }
    case .record where phase == .ready:
      enter(.recording)
      position = 0
      playing = true
    case .pause where phase == .recording || phase == .review:
      playing.toggle()
    case .play where phase == .review:
      if frame == 419 { position = 0 }
      playing = true
    case .seek(let i) where phase == .review:
      playing = false
      position = PierFilm.time(i)
    case .back: act(.seek(frame - 1))
    case .forward: act(.seek(frame + 1))
    case .zoom(let point) where phase == .review:
      enlarged.toggle()
      angle = enlarged ? point : .zero
    case .keep where phase == .review:
      saved = PierFilm(selected: frame)
      playing = false
      enlarged = false
      angle = .zero
      enter(.chosen)
    case .chooseAgain where phase == .chosen:
      enter(.review)
    case .archive where saved != nil:
      self = PierSequence(saved: saved)
      position = PierFilm.time(saved?.selected ?? 419)
      enter(.review)
    case .restart:
      self = PierSequence(saved: saved)
    default: break
    }
  }
}

@MainActor final class PierPlayer: NSObject, ObservableObject, MTKViewDelegate {
  @Published var sequence: PierSequence
  @Published var error: String?
  @Published var captioned = true
  private(set) var renderer: PierRenderer?
  private(set) var sounds: Sounds?
  private var active = true
  private var last = CACurrentMediaTime()
  private var lastShot: PierShot?
  private let store: UserDefaults
  private let silent: Bool
  /// A frame reaches the screen 34 to 68 ms after it was drawn. Her movement runs this far
  /// ahead of the sound, so that the two meet there.
  private static let lead = 0.05
  #if os(iOS)
    private var benchmark = SceneBenchmark(.pier)
    private var benchmarkStart: Double?
    /// The way through the scene for a measurement, as seconds and choices.
    private var route: [(Double, PierAction)] = [
      (1.5, .lower), (4.5, .walk), (9, .walk), (13.5, .photo), (15, .assist), (17, .record),
    ]
  #endif

  /// Takes over the beach from a scene that has already loaded it.
  init(_ beach: PierRenderer? = nil) {
    // Tests and measurements make no sound and keep their own saved film.
    silent = PierFilm.testing
    store = PierFilm.store
    sequence = PierSequence(saved: PierFilm.load(from: store))
    super.init()
    do {
      renderer = try beach ?? PierRenderer()
      let names = ["Goggles", "Walk", "Take", "Approval", "Ambience"]
      let sounds = try Sounds(
        Dictionary(
          uniqueKeysWithValues: names.map { ($0, try Resources.url("Pier/\($0).m4a")) }),
        looping: ["Ambience"], logging: silent)
      if silent { sounds.volume(0) }
      sounds.prepare()
      sounds.onReturn = { [weak self] in
        if let self, active { activity(true) }
      }
      self.sounds = sounds
    } catch { self.error = error.localizedDescription }
  }

  func perform(_ action: PierAction) {
    if case .captions = action {
      captioned.toggle()
      return
    }
    let previous = sequence
    sequence.act(action)
    if sequence.saved != previous.saved { sequence.saved?.save(to: store) }
    if sequence.phase != previous.phase {
      sounds?.pauseAll(except: "Ambience")
      if let cue { sounds?.start(cue, joining: true) }
    }
    if sequence.playing && !previous.playing {
      sounds?.start("Take", from: sequence.position, joining: true)
    }
    if previous.playing && !sequence.playing { sounds?.pause("Take") }
    if previous.playing != sequence.playing || previous.phase != sequence.phase { ambience() }
  }

  /// The sound that belongs to the start of this phase.
  private var cue: String? {
    switch sequence.phase {
    case .arrive: "Goggles"
    case .walkOut, .walkAcross: "Walk"
    case .chosen: "Approval"
    default: nil
    }
  }

  private func ambience() {
    if !active || sequence.phase == .message || sequence.playing {
      sounds?.pause("Ambience")
    } else {
      sounds?.resume("Ambience")
    }
  }

  func activity(_ enabled: Bool) {
    last = CACurrentMediaTime()
    active = enabled
    if !enabled {
      if sequence.playing { sequence.act(.pause) }
      sounds?.pauseAll()
    } else {
      if let cue, let sounds, sequence.elapsed < sounds.duration(cue) {
        sounds.start(cue, from: sequence.elapsed, joining: true)
      }
      ambience()
    }
  }
  func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) { lastShot = nil }
  #if os(iOS)
    private func finishBenchmark(_ status: String, view: MTKView?) {
      guard let run = benchmark, let renderer else { return }
      benchmark = nil
      run.restore(view)
      Task {
        // Include frames that reach the screen after the last one was drawn.
        try? await Task.sleep(for: .milliseconds(700))
        do {
          try run.save(
            status, gpu: renderer.device.name, samples: renderer.sampleCount,
            sounds: sounds?.starts ?? [])
        } catch { self.error = error.localizedDescription }
      }
    }

    private func followRoute(_ view: MTKView, at now: Double) {
      guard let benchmark else { return }
      guard let start = benchmarkStart else {
        benchmarkStart = now
        sequence = PierSequence()
        benchmark.configure(view)
        return
      }
      if let (time, action) = route.first, now - start >= time {
        route.removeFirst()
        perform(action)
      } else if route.isEmpty && sequence.phase == .review {
        finishBenchmark("complete", view: view)
      } else if now - start > 45 {
        finishBenchmark("stopped in \(sequence.phase)", view: view)
      }
    }
  #endif

  func draw(in view: MTKView) {
    let now = CACurrentMediaTime()
    #if os(iOS)
      if active { followRoute(view, at: now) }
    #endif
    let dt = min(now - last, 0.12)
    last = now
    guard active, error == nil, let renderer else { return }
    let wasPlaying = sequence.playing
    if wasPlaying || (!sequence.viewingFilm && sequence.phase != .message)
      || (sequence.phase == .chosen && sequence.elapsed <= 3.5)
    {
      var cursor: Double?
      if wasPlaying, let take = sounds?.clock("Take", at: now) {
        switch take.state {
        case .playing:
          // The audio clock advances in small jumps. Follow it without passing them on to her.
          let expected = sequence.position + dt
          let heard = take.time + Self.lead
          let drift = heard - expected
          cursor = abs(drift) < 0.1 ? expected + drift * 0.12 : heard
        case .starting: break  // She sets off at once, and the sound joins her.
        case .idle where sequence.position >= 13.45: cursor = 14
        case .idle: sequence.act(.pause)
        }
      }
      sequence.advance(by: dt, audio: cursor)
    }
    if wasPlaying && !sequence.playing {
      sequence.saved?.save(to: store)
      ambience()
    }
    let shot = sequence.shot
    #if os(iOS)
      if benchmarkStart != nil && benchmark != nil { lastShot = nil }
    #endif
    guard shot != lastShot, let drawable = view.currentDrawable else { return }
    #if os(iOS)
      if benchmarkStart != nil, let benchmark {
        let id = benchmark.trace.begin(
          .init(
            scene: sequence.playing ? shot.take : -1, draw: now, acquired: CACurrentMediaTime(),
            focus: 0, choice: false, width: drawable.texture.width,
            height: drawable.texture.height,
            thermal: ProcessInfo.processInfo.thermalState.rawValue))
        renderer.traceFrame = (benchmark.trace, id, benchmark.paced)
      }
    #endif
    do {
      try renderer.render(into: drawable.texture, shot: shot, drawable: drawable)
      lastShot = shot
    } catch { self.error = error.localizedDescription }
  }
}
