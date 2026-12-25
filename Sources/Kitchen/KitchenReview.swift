import AVFoundation

/// The two marks are on the immutable family take, not on the variable-length
/// kitchen clock. Both the player and Elin can stop the film.
struct KitchenReview {
  enum Beat: String {
    case under, kept, descent, surface, ascent, seconds, kiosk, maj, hear, inspect
  }
  enum Action: Equatable {
    case start, toggle, mark, listen, enlarge, putDown
    case seek(Int)
  }

  static let submerged = 336
  static let surfaced = 393
  static let interval = PierFilm.time(surfaced - submerged)
  // The pause between "I was looking at you" and the first mention of hair.
  static let handoff = 11.9
  static let recording = "Recording"
  static let voices: Set<Beat> = [.under, .surface, .seconds, .maj, .hear]

  let kept: Int?
  private(set) var beat = Beat.under
  private(set) var frame: Int
  private(set) var time = 0.0
  private(set) var playing = false
  private(set) var enlarged = false

  init(film: PierFilm?) {
    kept = film?.selected.map { min(PierFilm.count - 1, max(0, $0)) }
    frame = kept ?? 315
  }

  static func lines() throws -> [String: Performance.Line] {
    let url = try Resources.url("Review/Cues.json")
    let lines = try JSONDecoder().decode([String: Performance.Line].self, from: Data(contentsOf: url))
    guard Set(lines.keys) == Set(voices.map(\.rawValue)) else {
      throw KitchenRenderer.Failure("Incomplete kitchen dialogue.")
    }
    return lines
  }

  var onTable: Bool {
    [.kept, .descent, .ascent, .seconds, .inspect].contains(beat)
  }
  var target: Int? {
    switch beat {
    case .descent: Self.submerged
    case .ascent: Self.surfaced
    default: nil
    }
  }
  var atMark: Bool { frame == target && !playing }
  var sound: String? {
    if beat == .kiosk { return "Kitchen" }
    if Self.voices.contains(beat) { return beat.rawValue }
    return playing ? Self.recording : nil
  }
  var position: Double { playing ? PierFilm.time(frame) : time }
  var poseTime: Double {
    switch beat {
    case .kiosk: time
    case .maj, .hear, .inspect: Self.handoff
    default: 0
    }
  }

  func caption(lines: [String: Performance.Line], score: Performance) -> String? {
    if beat == .kiosk { return score.line(at: time)?.text }
    if let line = lines[beat.rawValue] { return line.text }
    if playing { return PierFilm.caption(at: PierFilm.time(frame)) }
    return nil
  }

  private mutating func enter(_ next: Beat) {
    beat = next
    time = 0
    playing = false
  }

  /// Called with the sound player's position, also used to sample her facial curves.
  mutating func advance(to seconds: Double, lines: [String: Performance.Line]) {
    if playing {
      frame = PierFilm.frame(at: seconds)
      if let target, frame >= target {
        frame = target
        playing = false
      } else if seconds >= 14 {
        playing = false
      }
      return
    }
    time = seconds
    if beat == .kiosk {
      if time >= Self.handoff { enter(.maj) }
      return
    }
    guard let line = lines[beat.rawValue], time >= line.end else { return }
    switch beat {
    case .under: enter(.kept)
    case .surface: enter(.ascent)
    case .seconds: enter(.kiosk)
    case .maj: enter(.hear)
    case .hear: enter(.inspect)
    default: break
    }
  }

  mutating func act(_ action: Action) {
    switch action {
    case .start where beat == .kept:
      enter(.descent)
      frame = 0
      playing = true
    case .toggle where beat == .inspect || target != nil:
      if atMark { return }
      if playing, let target, target - frame <= 3 {
        // Allow a tap on the leading edge of the splash.
        frame = target
      } else if !playing && frame == PierFilm.count - 1 {
        frame = 0
      }
      playing.toggle()
    case .mark where atMark:
      enter(beat == .descent ? .surface : .seconds)
    case .listen where beat == .inspect:
      frame = 0
      playing = true
    case .seek(let value) where beat == .inspect:
      playing = false
      frame = max(0, min(value, PierFilm.count - 1))
    case .enlarge where beat == .inspect:
      enlarged.toggle()
      // The final frames point straight down. Return to the wide shot to look inland.
      if enlarged && frame > 315 {
        frame = 0
        playing = false
      }
    default: break
    }
  }
}

/// A short-GOP print of the same PierFilm. Decode only the current frame
/// so the whole outdoor Metal scene can stay unloaded during the conversation.
actor ReviewFilm {
  private let reader: AVAssetImageGenerator

  init() throws {
    let url = try Resources.url("Review/\(PierFilm.version).mp4")
    let reader = AVAssetImageGenerator(asset: AVURLAsset(url: url))
    reader.requestedTimeToleranceBefore = .zero
    reader.requestedTimeToleranceAfter = .zero
    self.reader = reader
  }

  func image(_ frame: Int) async throws -> CGImage {
    let time = CMTime(value: CMTimeValue(frame), timescale: 30)
    return try await withCheckedThrowingContinuation { result in
      reader.generateCGImageAsynchronously(for: time) { image, actual, error in
        if let image, CMTimeCompare(actual, time) == 0 {
          result.resume(returning: image)
        } else {
          result.resume(throwing: error ?? KitchenRenderer.Failure("Unable to read the saved take."))
        }
      }
    }
  }
}
