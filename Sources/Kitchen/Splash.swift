import Foundation
import simd

/// Chapter One, scene 6. The original photograph, the comparison and the one still
/// posted in the fictional family thread are three independent references.
struct SplashProgress: Codable, Equatable {
  enum Stop: String, Codable { case arrival, search, proof, question, photo, shared, end }
  static let key = "talluddsbadet-splash-1"
  static var testing: Bool {
    let args = ProcessInfo.processInfo.arguments
    return args.contains("--splash-test") || args.contains("--morning-test")
      || args.contains("--depth-test") || args.contains("--pool-test") || PierFilm.testing
  }
  var film: PierFilm
  var morning: MorningProgress
  var stop = Stop.arrival
  var comparison: Int?
  var familyStill: Int?
  var attempts = 0
  var heardMaj = false
  var answer: String?
  var kept: Int { film.selected ?? JumpComparison.favourite }
  var together: Bool { morning.plan == .walk }

  static func load(from store: UserDefaults) -> Self? {
    guard let data = store.data(forKey: key),
          let saved = try? JSONDecoder().decode(Self.self, from: data),
          saved.film.asset == PierFilm.version,
          saved.comparison.map(JumpComparison.comparison.contains) ?? true,
          saved.familyStill.map(JumpComparison.airborne.contains) ?? true
    else { return nil }
    return saved
  }
  func save(to store: UserDefaults) {
    store.set(try? JSONEncoder().encode(self), forKey: Self.key)
  }
}

enum SplashChoice: Equatable {
  case open, play, seek(Int), touch(SIMD2<Float>, aspect: Float), undo, slow, normal
  case remember, listen, back, earlier, replay, give, unknown, only, photo, send, away
}

struct SplashSequence: Drama {
  enum Beat: String, CaseIterable {
    case arrival, search, memory, hold, hint, first, again, second, standing, hands, watches
    case question, reply, mum, photo, change, ready, shared, end
  }
  struct Pin: Equatable {
    let point: SIMD2<Float>
    let detail: JumpComparison.Detail
  }
  static let loops: Set<String> = ["Ambience", "Room"]
  static let sounds = [
    "Ambience": "Pier/Ambience", "Room": "Room", "Sit": "Evening/Sit", "Cloth": "Evening/Cloth",
    "Recording": "Review/Recording", "Slow": "Splash/Slow", "Laugh": "Splash/Laugh",
  ]
  static let recollection = ["palm", "asked", "look"]
  static func script() throws -> [String: Line] {
    guard JumpComparison.hasMotion else { throw CocoaError(.fileReadCorruptFile) }
    var lines = try Line.load("Splash/Lines.json")
    let maj = try Line.load("Morning/Lines.json")
    for key in recollection { lines[key] = maj[key] }
    return lines
  }
  static func file(_ key: String) -> String {
    sounds[key] ?? (recollection.contains(key) ? "Morning/" : "Splash/") + key
  }

  private(set) var progress: SplashProgress
  private(set) var beat = Beat.arrival
  private(set) var now = 0.0
  private(set) var track: Soundtrack
  private(set) var frame: Int
  private(set) var slow = false
  private(set) var pins: [Pin] = []
  private(set) var hint = JumpComparison.Result.both
  private(set) var cast = Company()
  private var since = 0.0
  private var start: Double?
  private var reading = false
  private var position = 0.0

  var elapsed: Double { now - since }
  var mark: Double { Double(Beat.allCases.firstIndex(of: beat)!) }
  var finished: Bool { beat == .end }
  var playing: Bool { start != nil }
  var clean: Bool { beat == .first || beat == .second }
  var searching: Bool { [.search, .hold, .hint, .memory].contains(beat) }
  var showingStill: Bool { [.photo, .change, .ready].contains(beat) }
  var hasHelp: Bool { progress.attempts >= 2 }
  var recalled: Bool { beat == .memory && reading }
  var awkward: Bool { !JumpComparison.airborne.contains(progress.kept) }
  var learnedAtKiosk: Bool { progress.morning.showedRise && progress.attempts == 0 }
  var family: Int { awkward ? JumpComparison.favourite : progress.kept }

  init(script: [String: Line], from resume: SplashProgress) {
    progress = resume
    track = Soundtrack(script: script, loops: Self.loops)
    frame = resume.kept
    position = PierFilm.time(frame)
    if resume.stop != .end { track.play(resume.together ? "Ambience" : "Room") }
    switch resume.stop {
    case .arrival: enter(.arrival)
    case .search: enter(.search)
    case .proof: enter(.first)
    case .question: enter(.question)
    case .photo: enter(.mum)
    case .shared: enter(.shared)
    case .end: enter(.end)
    }
  }

  var heard: [Voice] {
    guard let start else { return track.voices }
    return track.voices + [Voice(name: slow ? "Slow" : "Recording", since: start)]
  }

  func level(_ name: String) -> Float {
    switch name {
    case "Room": return 0.25
    case "Ambience": return playing ? 0.21 : 0.50
    case "Recording":
      if clean { return 1 - PierCue.ease(JumpComparison.replayEnd-0.31, JumpComparison.replayEnd, position) }
      return beat == .watches ? 0.73 : 1
    case "Cloth": return 0.53
    case "Sit": return 0.61
    default: return 1
    }
  }
  func fading(_ name: String) -> Double { ["Recording", "Slow"].contains(name) ? 0.018 : 0.35 }
  private var speed: Double { slow ? 0.5 : 1 }
  private mutating func play(from time: Double) {
    pins.removeAll()
    position = time
    frame = PierFilm.frame(at: time)
    start = now - time/speed
  }
  private mutating func seek(_ index: Int) {
    start = nil
    pins.removeAll()
    position = PierFilm.time(index)
    frame = PierFilm.frame(at: position)
  }

  private mutating func choose(_ point: SIMD2<Float>, aspect: Float) {
    guard !playing else { start = nil; return }
    let viewport = JumpComparison.Viewport(frame: frame, aspect: aspect, split: slow)
    guard let q = viewport.filmPoint(point) else { return }
    let detail = JumpComparison.detail(q, at: frame)
    if let first = pins.first {
      let distance = simd_length((first.point-point)*SIMD2(aspect,1))
      if (first.detail == detail && detail != .elsewhere) || distance < 0.057 {
        pins.removeAll()
        return
      }
      hint = JumpComparison.compare(first.detail, detail, at: frame)
    }
    pins.append(Pin(point: point, detail: detail))
    if pins.count == 2 { enter(.hold) }
  }

  mutating func act(_ choice: SplashChoice) {
    guard !track.talking || (beat == .memory && choice == .back) else { return }
    switch choice {
    case .open where beat == .arrival:
      enter(.search)
    case .play where beat == .search:
      if playing { start = nil }
      else { play(from: frame >= PierFilm.count - 1 ? 0 : PierFilm.time(frame)) }
    case .seek(let value) where beat == .search: seek(value)
    case .touch(let point, let aspect) where beat == .search:
      choose(point, aspect: aspect)
    case .undo where beat == .search: pins.removeAll()
    case .slow where beat == .search && hasHelp:
      slow = true
      play(from: 2.8)
    case .normal where beat == .search && slow:
      slow = false
      seek(frame)
    case .earlier where beat == .search && learnedAtKiosk:
      let remembered = progress.morning.riseFrame ?? 151
      guard JumpComparison.comparison.contains(remembered) else { return }
      seek(remembered)
      progress.comparison = frame
      enter(.first)
    case .remember where beat == .search:
      start = nil
      enter(.memory)
    case .listen where beat == .memory:
      reading = true
      var at = 0.16
      for name in Self.recollection {
        track.play(name, after: at)
        at += (track.script[name]?.seconds ?? 0) + 0.5
      }
    case .back where beat == .memory:
      for name in Self.recollection { track.stop(name) }
      reading = false
      enter(.search)
    case .replay where beat == .again: enter(.second)
    case .give where beat == .standing: enter(.hands)
    case .unknown, .only:
      guard beat == .question else { return }
      progress.answer = choice == .unknown ? "unknown" : "only"
      enter(.reply)
    case .photo where beat == .mum: enter(.photo)
    case .send where beat == .ready:
      progress.familyStill = family
      enter(.shared)
    case .away where beat == .shared: enter(.end)
    default: break
    }
  }

  private mutating func enter(_ next: Beat) {
    beat = next
    since = now
    switch next {
    case .arrival:
      if progress.together {
        track.play("Sit", after: 1.76)
        track.say("wall", after: 0.68)
      } else {
        track.say(["door", "told", "said"], at: now+1.32)
      }
      track.say("later", after: progress.together ? 2.16 : 0.72)
      track.say("open", after: 0.45)
      track.say("awake", after: 1.37)
      track.say("maybe", after: 0.72)
      track.say("camera", after: 1.07)
      track.say("when", after: 0.63)
      if progress.morning.showedRise { track.say("found", after: 0.76) }
    case .search: progress.stop = .search
    case .hold: break
    case .memory: break
    case .hint:
      progress.attempts = min(2, progress.attempts+1)
      pins.removeAll()
      // A repeated attempt may call for the same line twice.
      track.play(hint.rawValue, after: 0.22)
    case .first, .second:
      progress.stop = .proof
      slow = false
      play(from: JumpComparison.replayStart)
    case .again:
      track.say("again", after: 0.58)
    case .standing:
      track.say("rising", after: 0.56)
      track.say("bythen", after: 0.65)
      track.say("standing", after: 1.25)
      track.say("take", after: 1.64)
    case .hands:
      track.play("Cloth", after: 0.92)
    case .watches:
      play(from: 0)
    case .question:
      progress.stop = .question
      track.say("who", after: 1.3)
    case .reply:
      track.say(progress.answer ?? "unknown", after: 0.41)
      track.say("certain", after: 1.26)
    case .mum:
      progress.stop = .photo
      track.say("mum", after: 1.83)
    case .photo:
      seek(progress.kept)
      if awkward {
        track.play("Laugh", after: 0.94)
        track.say("chance", after: 2.03)
      } else {
        track.say("feet", after: 1.32)
      }
    case .change: break
    case .ready:
      seek(family)
      if awkward { track.say("instead", after: 0.37) }
    case .shared:
      progress.stop = .shared
      seek(progress.familyStill ?? family)
    case .end:
      progress.stop = .end
      track.hush()
    }
    direct()
  }

  private mutating func direct() {
    guard progress.together else { return }
    let name: String
    switch beat {
    case .arrival: name = track.heard("awake") && !track.heard("when") ? "doubt" : "listen"
    case .again, .standing:
      name = track.heard("bythen") && !track.heard("take") ? "see" : "listen"
    case .hands, .watches, .question, .reply, .mum:
      name = "replay"
    default: name = "see"
    }
    if cast["elin"]?.act != "wall."+name {
      cast.assign("elin", "wall."+name, at: now, over: 0.78)
    }
  }

  mutating func advance(by seconds: Double) {
    now += seconds
    track.advance(to: now)
    direct()
    if let start {
      position = min(14, (now-start)*speed)
      frame = PierFilm.frame(at: position)
      if clean && position >= JumpComparison.replayEnd {
        self.start = nil
        enter(beat == .first ? .again : .standing)
      } else if position >= 14 {
        self.start = nil
        if beat == .watches { enter(.question) }
      }
    }
    guard !track.talking else { return }
    switch beat {
    case .memory where reading:
      reading = false
      progress.heardMaj = true
    case .hold where elapsed >= 0.82:
      if hint == .found {
        progress.comparison = frame
        enter(.first)
      } else { enter(.hint) }
    case .hint: enter(.search)
    case .hands where elapsed >= 3.32: enter(.watches)
    case .reply: enter(.mum)
    case .photo: enter(awkward ? .change : .ready)
    case .change:
      let k = PierCue.ease(0, 1.9, elapsed)
      seek(Int((Float(progress.kept) + Float(family-progress.kept)*k).rounded()))
      if elapsed >= 2.12 { enter(.ready) }
    default: break
    }
  }
}
