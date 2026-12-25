import AVFoundation
import QuartzCore
import os

/// Plays a scene's sounds on a queue of their own. Starting one can take more than a tenth
/// of a second, and the main thread has a picture to draw thirty times in that second.
///
/// The players belong to the queue. The scene gives orders and reads `clock`, and neither
/// ever waits for a player.
final class Sounds: @unchecked Sendable {
  enum State { case idle, starting, playing }
  enum Outcome { case started, cancelled, failed }

  /// Where a sound was at `read`, in the time of `CACurrentMediaTime`.
  struct Clock {
    fileprivate(set) var state = State.idle
    fileprivate(set) var time = 0.0
    fileprivate var read = 0.0
    /// Counts the orders given, so that one overtaken by a later order has no effect.
    fileprivate var order = 0
    fileprivate var looking = false

    fileprivate func at(_ now: Double) -> Clock {
      var clock = self
      if state == .playing { clock.time += max(0, now - read) }
      return clock
    }
  }

  /// How a sound got going, for the frame measurements.
  struct Start: Codable, Sendable {
    let sound: String
    /// Seconds from the order until the player was running, and how far the sound then
    /// followed behind the picture.
    let seconds, behind: Double
    /// When its first instant was heard, or would have been, on the clock of the frames.
    let origin: Double
  }

  private let queue = DispatchQueue(label: "nematomorpha.sounds", qos: .userInteractive)
  private let players: [String: AVAudioPlayer]
  private let durations: [String: Double]
  private let looping: Set<String>
  /// Belongs to the queue.
  private var level: Float = 1
  /// How loud each sound is on its own, for one that lies near or far. Belongs to the queue.
  private var gains: [String: Float] = [:]
  private let clocks: OSAllocatedUnfairLock<[String: Clock]>
  private let log = OSAllocatedUnfairLock(initialState: [Start]())
  private let logging: Bool
  /// Called when a phone call, an alarm or Siri lets go of the sound. The players stay silent
  /// until then, and iOS does not start them again by itself.
  @MainActor var onReturn: (() -> Void)?
  /// Called when one of them takes it.
  @MainActor var onLoss: (() -> Void)?
  private var observer: (any NSObjectProtocol)?

  init(_ files: [String: URL], looping: Set<String> = [], logging: Bool = false) throws {
    self.logging = logging
    self.looping = looping
    players = try files.mapValues { try AVAudioPlayer(contentsOf: $0) }
    for name in looping { players[name]?.numberOfLoops = -1 }
    durations = players.mapValues { $0.duration }
    clocks = OSAllocatedUnfairLock(initialState: files.mapValues { _ in Clock() })
    #if os(iOS)
      observer = NotificationCenter.default.addObserver(
        forName: AVAudioSession.interruptionNotification, object: nil, queue: .main
      ) { [weak self] note in
        let type = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt
        let over = type == AVAudioSession.InterruptionType.ended.rawValue
        MainActor.assumeIsolated { over ? self?.onReturn?() : self?.onLoss?() }
      }
    #endif
  }

  deinit {
    if let observer { NotificationCenter.default.removeObserver(observer) }
  }

  var starts: [Start] { log.withLock { $0 } }
  func duration(_ name: String) -> Double { durations[name] ?? 0 }
  func loops(_ name: String) -> Bool { looping.contains(name) }

  /// The sound's clock, running on from the last look at the player. Asks for a new look.
  func clock(_ name: String, at now: Double = CACurrentMediaTime()) -> Clock {
    let (clock, look) = clocks.withLock { all -> (Clock, Bool) in
      guard var clock = all[name] else { return (Clock(), false) }
      let look = clock.state == .playing && !clock.looking
      if look {
        clock.looking = true
        all[name] = clock
      }
      return (clock.at(now), look)
    }
    if look {
      queue.async { [self] in
        self.look(at: name, order: clock.order)
        clocks.withLock { $0[name]?.looking = false }
      }
    }
    return clock
  }

  func volume(_ level: Float) {
    queue.async { [self] in
      self.level = level
      for (name, player) in players { player.volume = full(name) }
    }
  }
  private func full(_ name: String) -> Float { level * (gains[name] ?? 1) }

  /// Moves a sound nearer or further away. One that is dying away goes on doing so.
  func gain(_ name: String, _ gain: Float) {
    queue.async { [self] in
      gains[name] = gain
      let state = clocks.withLock { $0[name]?.state }
      if state != .idle { players[name]?.setVolume(full(name), fadeDuration: 0.12) }
    }
  }

  /// Loads the first buffers of every sound ahead of time.
  func prepare() {
    queue.async { [self] in
      claimSession(activate: false)
      for player in players.values { player.prepareToPlay() }
    }
  }

  /// Starts a sound. With `joining` the picture has already set off from `time`, and the
  /// sound comes in where the picture has got to.
  func start(
    _ name: String, from time: Double = 0, joining: Bool = false,
    then done: @escaping @Sendable (Outcome) -> Void = { _ in }
  ) {
    let asked = CACurrentMediaTime()
    let order = change(name) {
      $0.state = .starting
      $0.time = time
    }
    queue.async { [self] in
      guard let player = players[name], isCurrent(name, order) else { return done(.cancelled) }
      claimSession(activate: true)
      @Sendable func picture() -> Double {
        time + (joining ? CACurrentMediaTime() - asked : 0)
      }
      // The picture can pass the end of a short sound before it starts.
      guard looping.contains(name) || picture() < player.duration else {
        settle(name, order)
        return done(.started)
      }
      // It may have been on its way out.
      player.setVolume(full(name), fadeDuration: 0)
      if looping.contains(name) {
        player.currentTime = picture().truncatingRemainder(dividingBy: player.duration)
      } else {
        player.currentTime = picture()
      }
      guard player.play() else {
        return done(settle(name, order) ? .failed : .cancelled)
      }
      // Waking the hardware takes far longer than starting another sound.
      if joining, !looping.contains(name), picture() - player.currentTime > 0.06,
        picture() < player.duration
      {
        player.currentTime = picture()
      }
      let seconds = CACurrentMediaTime() - asked
      done(look(at: name, order: order) ? .started : .cancelled)
      guard logging else { return }
      // The player's own clock needs a moment to settle.
      queue.asyncAfter(deadline: .now() + 0.2) { [self] in
        guard let player = players[name], isCurrent(name, order) else { return }
        let position = player.currentTime
        let start = Start(
          sound: name, seconds: seconds, behind: joining ? picture() - position : 0,
          origin: CACurrentMediaTime() - position)
        log.withLock { $0.append(start) }
      }
    }
  }

  /// Lets a sound go on from where it was paused. One that is running just runs on.
  func resume(_ name: String) {
    let order = change(name) { $0.state = .starting }
    queue.async { [self] in
      guard let player = players[name], isCurrent(name, order) else { return }
      if !player.isPlaying {
        claimSession(activate: true)
        player.setVolume(full(name), fadeDuration: 0)
        player.play()
      }
      look(at: name, order: order)
    }
  }

  func pause(_ name: String) {
    let now = CACurrentMediaTime()
    change(name) {
      $0 = $0.at(now)
      $0.state = .idle
    }
    queue.async { [self] in players[name]?.pause() }
  }

  /// Lets a sound die away instead of cutting it off.
  func fade(_ name: String, over seconds: Double) {
    let now = CACurrentMediaTime()
    let order = change(name) {
      $0 = $0.at(now)
      $0.state = .idle
    }
    queue.async { [self] in
      guard let player = players[name], isCurrent(name, order) else { return }
      player.setVolume(0, fadeDuration: seconds)
      queue.asyncAfter(deadline: .now() + seconds) { [self] in
        guard let player = players[name], isCurrent(name, order) else { return }
        player.pause()
        player.setVolume(full(name), fadeDuration: 0)
      }
    }
  }

  func pauseAll(except kept: String? = nil) {
    for name in players.keys where name != kept { pause(name) }
  }

  @discardableResult
  private func change(_ name: String, _ edit: @Sendable (inout Clock) -> Void) -> Int {
    clocks.withLock { all in
      guard var clock = all[name] else { return 0 }
      edit(&clock)
      clock.order += 1
      all[name] = clock
      return clock.order
    }
  }

  private func isCurrent(_ name: String, _ order: Int) -> Bool {
    clocks.withLock { $0[name]?.order == order }
  }

  @discardableResult
  private func settle(_ name: String, _ order: Int) -> Bool {
    clocks.withLock {
      guard $0[name]?.order == order else { return false }
      $0[name]?.state = .idle
      return true
    }
  }

  /// Reads the player into its clock, unless a later order has been given.
  @discardableResult
  private func look(at name: String, order: Int) -> Bool {
    guard let player = players[name] else { return false }
    let time = player.currentTime
    let read = CACurrentMediaTime()
    // Asked last: a player rewinds when it reaches the end.
    let playing = player.isPlaying
    return clocks.withLock { all in
      guard var clock = all[name], clock.order == order else { return false }
      if playing {
        clock.time = time
        clock.read = read
        clock.state = .playing
      } else {
        clock = clock.at(read)
        clock.state = .idle
      }
      all[name] = clock
      return true
    }
  }

  private func claimSession(activate: Bool) {
    #if os(iOS)
      let session = AVAudioSession.sharedInstance()
      if session.category != .playback || session.mode != .moviePlayback {
        try? session.setCategory(.playback, mode: .moviePlayback)
      }
      if activate { try? session.setActive(true) }
    #endif
  }
}
