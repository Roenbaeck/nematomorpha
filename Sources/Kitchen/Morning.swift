import Foundation
import simd

/// Chapter One, scene 5. Only settled places are saved. A half-finished conversation can be
/// heard again without having to repeat a discovery on the other side of the beach.
struct MorningProgress: Codable, Equatable {
  enum Plan: String, Codable { case walk, calls }
  enum Lead: String, Codable { case place, witness }
  enum Stop: String, Codable { case bed, sign, shore, board, landing, pier, kiosk, ask, chairs, end }
  static let key = "talluddsbadet-morning-1"
  var stop = Stop.bed
  var plan = Plan.walk
  var lead: Lead?
  var rope = false
  var man = false
  var story = false
  var cups = false
  var chairs = false
  var showedRise = false
  var riseFrame: Int?
  var showedDescent = false

  static func load(from store: UserDefaults) -> Self? {
    store.data(forKey: key).flatMap { try? JSONDecoder().decode(Self.self, from: $0) }
  }
  func save(to store: UserDefaults) {
    store.set(try? JSONEncoder().encode(self), forKey: Self.key)
  }
}

enum MorningChoice: Equatable {
  case walk, calls, lake, pier, inspect, landing, trace, stand, answer, pickUp, message
  case kiosk, push, man, question, hatch, again, phone, back, play, show, chairs, leave
  case lift(Float, released: Bool)
  case look(SIMD2<Float>)
  case seek(Int)
}

struct MorningSequence: Drama {
  enum Beat: String, CaseIterable {
    case bed, night, sign, shore, pier, board, inspect, landing, rope, point, stand, answer, found
    case ringing, call, note, kiosk, lift, ask, man, story, again, film, chairs, departing, end
  }
  static let loops: Set<String> = ["Room", "Ambience"]
  static let sounds = [
    "Room": "Room", "Ambience": "Pier/Ambience", "Recording": "Review/Recording",
    "Walk": "Pier/Walk", "Sand": "Evening/Sand", "Scrape": "Morning/Scrape",
    "Catches": "Morning/Catches", "Vibrate": "Morning/Vibrate",
  ]
  private(set) var progress: MorningProgress
  private(set) var beat = Beat.bed
  private(set) var track: Soundtrack
  private(set) var now = 0.0
  private var since = 0.0
  private var assist: Double?
  private var jam: Double?
  private var lifted: Double?
  private var drag: Float = 0
  private var started: Double?
  private(set) var frame = 0
  private(set) var look = SIMD2<Float>.zero
  private(set) var company = Company()
  var elapsedSinceHatch: Double { now - (lifted ?? now) }
  var elapsed: Double { now - since }
  var mark: Double { Double(Beat.allCases.firstIndex(of: beat)!) }
  var finished: Bool { beat == .end }
  var together: Bool { progress.plan == .walk }
  var playing: Bool { started != nil }
  var stuck: Bool { jam != nil && lifted == nil }
  var atKiosk: Bool { [.kiosk, .lift, .ask, .man, .story, .again, .chairs].contains(beat) }
  var onPhone: Bool { [.ringing, .call, .note].contains(beat) }
  var atLanding: Bool { beat == .landing || beat == .rope || (onPhone && progress.rope) || (beat == .found && !together) }
  var canLook: Bool {
    ![.bed, .night, .film, .lift, .end, .departing].contains(beat) && elapsed > 0.8
  }
  var heard: [Voice] {
    guard let started else { return track.voices }
    return track.voices + [Voice(name: "Recording", since: started)]
  }
  func level(_ name: String) -> Float {
    switch name {
    case "Room": 0.34
    case "Ambience": beat == .film ? 0.23 : atKiosk ? 0.44 : 0.83
    case "Walk", "Sand": 0.67
    default: 1
    }
  }
  func fading(_ name: String) -> Double { name == "Recording" ? 0.025 : 0.36 }

  init(script: [String: Line], from resume: MorningProgress = .init()) {
    progress = resume
    track = Soundtrack(script: script, loops: Self.loops)
    if ![.bed, .sign, .end].contains(resume.stop) { track.play("Ambience") }
    switch resume.stop {
    case .bed: enter(.bed)
    case .sign: enter(.sign)
    case .shore: enter(.shore)
    case .board: enter(.board)
    case .landing: enter(.landing)
    case .pier: enter(.found)
    case .kiosk: enter(.kiosk)
    case .ask: enter(.ask)
    case .chairs: enter(.chairs)
    case .end: enter(.end)
    }
  }

  /// Each pull has a mechanical stop. Only letting go lets the next pull begin.
  var panel: Float {
    if beat == .lift {
      if lifted != nil { return 1.55 }
      let base: Float = stuck ? 1.14 : 0.085
      let amount = assist.map { PierCue.ease(0, stuck ? 0.46 : 1.32, now - $0) } ?? drag
      return base + amount * ((stuck ? 1.55 : 1.14) - base)
    }
    return progress.chairs || [.ask, .man, .story, .again, .chairs].contains(beat) ? 1.55 : 0.085
  }
  var options: [MorningChoice] {
    guard !track.talking else { return [] }
    switch beat {
    case .bed: return [.walk, .calls]
    case .sign: return [.lake]
    case .shore: return [.pier, .kiosk]
    case .board: return [.inspect]
    case .inspect: return [.landing]
    case .landing: return elapsed >= 3.45 ? [.trace] : []
    case .point: return [.stand]
    case .stand: return [.answer]
    case .found: return progress.chairs ? [.leave] : [.kiosk]
    case .ringing: return [.pickUp]
    case .call: return [.message]
    case .lift: return lifted == nil && assist == nil ? [.push] : []
    case .ask:
      var choices: [MorningChoice] = []
      if !progress.man { choices.append(.man) }
      if !progress.story {
        choices += progress.man ? [.question] : [.question, .hatch]
      } else {
        if !progress.cups { choices.append(.again) }
        choices.append(.phone)
        if progress.man && progress.cups { choices.append(.chairs) }
      }
      return choices
    case .film: return [.play, .show, .back]
    case .chairs: return progress.rope ? [.leave] : [.pier, .leave]
    default: return []
    }
  }

  mutating func act(_ choice: MorningChoice) {
    switch choice {
    case .look(let delta):
      if canLook {
        look = simd_clamp(look + delta, .init(-1.5, -0.94), .init(1.5, 0.96))
      }
      return
    case .seek(let value):
      guard beat == .film, !track.talking else { return }
      started = nil
      frame = min(PierFilm.count - 1, max(0, value))
      return
    case .lift(let amount, let released):
      guard options.contains(.push) else { return }
      pull(amount, released: released)
      return
    default: guard options.contains(choice) else { return }
    }
    switch choice {
    case .walk, .calls:
      progress.plan = choice == .walk ? .walk : .calls
      enter(.night)
    case .lake: enter(.shore)
    case .pier: enter(.pier)
    case .inspect: enter(.inspect)
    case .landing: enter(.landing)
    case .trace: enter(.rope)
    case .stand: enter(.stand)
    case .answer: enter(.answer)
    case .kiosk: enter(.kiosk)
    case .pickUp: enter(.call)
    case .message: enter(.note)
    case .push:
      assist = now
      if !stuck { scrape() }
    case .man: enter(.man)
    case .hatch, .question:
      track.say(progress.man ? "before" : choice == .hatch ? "hatch" : "question")
      enter(.story)
    case .again: enter(.again)
    case .phone: enter(.film)
    case .play:
      if playing {
        started = nil
      } else {
        if frame == PierFilm.count - 1 { frame = 0 }
        started = now - PierFilm.time(frame)
      }
    case .show:
      started = nil
      // Only a moving panel gives her a direction. The player chooses the frame.
      let reply: String
      switch PierFilm.time(frame) {
      case 0.35..<2.63: reply = "down"; progress.showedDescent = true
      case 4..<5.72:
        reply = "up"
        progress.showedRise = true
        progress.riseFrame = frame
      default: reply = "unclear"
      }
      track.play("show", after: 0.14)
      track.play(reply, after: (track.script["show"]?.seconds ?? 1) + 0.54)
    case .back: started = nil; enter(.ask)
    case .chairs: enter(.chairs)
    case .leave: enter(!together && progress.lead == nil ? .ringing : .departing)
    default: break
    }
  }

  private mutating func scrape() {
    track.stop("Scrape")
    track.play("Scrape")
  }

  private mutating func pull(_ amount: Float, released: Bool) {
    if jam == nil && drag <= 0.035 && amount > 0.035 && assist == nil { scrape() }
    drag = min(1, max(0, amount))
    guard released else { return }
    defer { drag = 0 }
    guard drag >= 0.92 else { return }
    if jam == nil {
      jam = now
      track.say("sticks", after: track.sounds("Scrape", for: 0.84) ? 0.72 : 0.34)
    } else {
      lifted = now
      track.play("Catches")
      track.say("caught", after: 0.86)
    }
  }

  private mutating func enter(_ next: Beat) {
    beat = next
    since = now
    look = .zero
    switch next {
    case .bed:
      track.play("Room")
      track.say(["sent", "collar", "afraid", "write", "offer"], at: now + 0.86)
    case .night:
      track.say([together ? "walk" : "ring", "okay"], at: now + 0.21)
    case .sign:
      progress.stop = .sign
      track.stop("Room")
      track.play("Ambience")
      track.say("short", after: 1.4)
      if together { track.say("flowers", after: 0.74) }
    case .shore:
      progress.stop = .shore
      track.say("swimming", after: 1.3)
    case .pier:
      track.stop("Sand")
      track.play("Walk", after: 0.7)
      track.say("board", after: 3.64)
    case .board: progress.stop = .board
    case .inspect:
      track.say("shadow", after: 1.8)
      if together { track.say("below", after: 0.74) }
    case .landing:
      progress.stop = .landing
      track.stop("Walk")
      track.play("Walk")
    case .rope: track.say(together ? "rope" : "alone", after: 1.54)
    case .point: track.say("place", after: 1.12)
    case .stand: track.say(["reach", "close"], at: now + 1.95)
    case .answer: track.say(["answer", "wish"], at: now + 1.02)
    case .found: progress.stop = .pier
    case .ringing: track.play("Vibrate")
    case .call:
      track.stop("Vibrate")
      track.say(["called", "note"], at: now + 0.36)
    case .note: track.say(["sara", "blind", "thanks"], at: now + 0.54)
    case .kiosk:
      progress.stop = .kiosk
      track.stop("Walk")
      track.play("Sand")
      track.say(["closed", "chairs"], at: now + 4.25)
    case .lift: track.stop("Sand")
    case .ask: progress.stop = .ask
    case .man: track.say(["man", "name", "dog", "trailer", "somebody"], at: now + 0.22)
    case .story:
      for line in ["palm", "scoop", "asked", "who", "look"] {
        let start = track.say(line, after: line == "asked" ? 0.68 : 0.36)
        if line == "palm" { gesture = start }
      }
    case .again: track.say(["again", "cups", "counter"], at: now + 0.24)
    case .chairs:
      progress.stop = .chairs
      progress.chairs = true
      track.say("bye")
    case .departing: track.play("Sand")
    case .end:
      progress.stop = .end
      track.hush()
    case .film: break
    }
    direct()
  }

  private var gesture: Double?
  private mutating func direct() {
    let tell = gesture.map { (0...5.2).contains(now - $0) } ?? false
    company.assign("maj", tell ? "maj.tell" : "maj.counter", at: now)
    guard together else { return }
    let next: String =
      switch beat {
      case .point: "elin.point"
      case .stand: "elin.board"
      case .answer, .found: "elin.answer"
      case .pier, .board, .inspect, .landing, .rope: "elin.board"
      case .sign, .shore: "elin.sign"
      default: "elin.kiosk"
      }
    let here = company["elin"]?.act
    if here == next { return }
    let far = ["elin.sign", "elin.kiosk"]
    company.assign("elin", next, at: now, over: 0.75, cut: far.contains(next) || far.contains(here ?? ""))
  }

  mutating func advance(by seconds: Double) {
    now += seconds
    track.advance(to: now)
    if let started {
      frame = PierFilm.frame(at: now - started)
      if now - started >= 14 { self.started = nil }
    }
    direct()
    guard !track.talking else { return }
    switch beat {
    case .night:
      if now - (track.finished?.since ?? now) > 1 { enter(.sign) }
    case .pier: enter(.board)
    case .rope:
      progress.rope = true
      enter(together ? .point : .ringing)
    case .answer:
      progress.lead = .place
      enter(.found)
    case .note:
      progress.lead = .witness
      enter(progress.rope ? .found : .departing)
    case .kiosk: enter(.lift)
    case .lift:
      if let assist, now - assist >= (stuck ? 0.46 : 1.32) {
        pull(1, released: true)
        self.assist = nil
      }
      if lifted != nil && elapsedSinceHatch > 0.85 { enter(.ask) }
    case .man: progress.man = true; enter(.ask)
    case .story: progress.story = true; enter(.ask)
    case .again: progress.cups = true; enter(.ask)
    case .departing:
      if elapsed >= 2.4 { enter(.end) }
    default: break
    }
  }
}
