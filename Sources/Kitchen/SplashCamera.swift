import simd

enum SplashPicture: Equatable {
  case wall(PierShot, Int?)
  case home(SplashFace)
  case handoff(Int)
  case phone(frame: Int, split: Bool, chat: Bool)
}

/// The kitchen actor has separate phonetic curves for jaw, tongue and lips. The
/// curve clock belongs to the line. Her breath and eyes have a continuous clock.
struct SplashFace: Equatable {
  let now, time: Double
  let line: String?
  let gaze, worry, lean, phone: Float

  func pose(_ performance: Performance, _ lips: [String: Performance.Line], aspect: Float) -> Uniforms {
    let quiet = Performance.Line(id: "", actor: "elin", text: "", start: 0, end: 0, lips: [])
    let spoken = line.flatMap { lips[$0] } ?? quiet
    var u = performance.uniforms(at: 11.9, aspect: aspect, waiting: time, speaking: spoken)
    let t = Float(now)
    let breath = sin(t * 1.52) * 0.75 + sin(t * 0.72) * 0.25
    let blink = Float((now + 0.43 * sin(now*0.68)).truncatingRemainder(dividingBy: 4.7))
    let nod = u.speech.w * 0.026 + 0.014*sin(t*2.35)
    u.pose = .init(0.047 + 0.206*gaze + nod, -0.02 - 0.154*gaze + 0.027*sin(t*0.94),
                   -0.019 + 0.032*sin(t*0.56), 0.014 + lean*0.026 + breath*0.002)
    u.face.y = max(0, 1-abs(blink-1.42)*9.1)
    u.face.w = 0.085 + 0.46*worry + 0.055*u.speech.w
    u.gesture = .init(0.032 + gaze*0.71, -0.036 - 0.28*gaze + 0.034*sin(t*1.6), 0, 0)
    u.frame = .init(t, aspect, 1.13 + 0.158*lean, breath)
    u.light = .init(0.09+0.75*phone, 0, 0, 0)
    u.muscle.z = 0.08+0.38*worry
    u.muscle.w = 0.06+0.08*gaze+0.054*u.speech.w
    u.saturday.x = 1
    return u
  }
}

extension SplashSequence {
  var shot: SplashPicture {
    if searching || clean || showingStill || beat == .shared || finished {
      return .phone(frame: frame, split: slow, chat: beat == .shared || finished)
    }
    if !progress.together {
      if beat == .hands, (0.18..<2.78).contains(elapsed) {
        return .handoff(Int((elapsed-0.18)*30))
      }
      return .home(face)
    }
    return .wall(wall, handheld)
  }

  private func ease(_ a: Double, _ b: Double) -> Float { PierCue.ease(a, b, elapsed) }

  var veil: Double {
    switch beat {
    case .end: return 1
    case .arrival: return Double(1-ease(0, 1.18))
    case .photo, .again, .standing: return Double(1-ease(0, 0.32))
    default: return 0
    }
  }

  private var face: SplashFace {
    var gaze: Float = 0, worry: Float = 0.6, lean: Float = 0.16, phone: Float = 0
    switch beat {
    case .arrival:
      gaze = 0.78*(1-ease(1.26, 2.12)) + 0.50*(ease(10, 11)-ease(13, 14))
      if track.heard("awake") && !track.heard("maybe") { gaze += 0.52 }
      if track.heard("camera") { phone = 0.42 }
    case .again:
      gaze = 1-ease(0.24, 1.06)
      phone = 0.55
      lean = 0.60
    case .standing:
      gaze = 1-ease(0.45, 1.37) + 0.96*(ease(3.55, 4.25)-ease(7.98, 8.67))
      lean = 0.62+0.37*ease(4.5, 6.1)
      worry = 0.52+0.42*ease(5.3, 6.1)
      phone = 0.69
    case .hands: gaze = ease(0, 0.48); lean = 1; phone = ease(0.41, 1.66)
    case .watches:
      gaze = 0.99-0.09*(ease(5.5, 6)-ease(6.48, 7.6))
      worry = 0.87
      lean = 1
      phone = 0.9 + 0.08*sin(Float(now)*2)
    case .question:
      gaze = 1-ease(0.31, 1.23)
      worry = 0.93
      lean = 1-0.18*ease(1.8, 3.3)
      phone = 0.84
    case .reply: gaze = 0.54*ease(3.56, 4.53); lean = 0.81-0.4*ease(0, 4)
    case .mum: gaze = 0.67*(1-ease(1.21, 2.1)); worry = 0.24; lean = 0.4
    default: break
    }
    let voice = track.line
    return .init(now: now, time: max(0, now - (voice?.voice.since ?? now)),
                 line: voice?.line.who == "elin" ? voice?.voice.name : nil,
                 gaze: gaze, worry: worry, lean: lean, phone: phone)
  }

  /// Elin cues up the beginning and the screen stays on the last frame once it ends.
  private var handheld: Int? {
    switch beat {
    case .hands where elapsed >= 0.78: 0
    case .watches: frame
    case .question, .reply, .mum: PierFilm.count - 1
    default: nil
    }
  }

  private var wall: PierShot {
    var shot = PierShot(clock: now)
    shot.panel = 1.55
    // Her head and eyes lead one another. Give her time to turn towards the lake
    // as she remembers the jump, and back towards us before she speaks.
    let contact: Float = switch beat {
    case .arrival:
      1 - (ease(3.76, 4.31)-ease(5.74, 6.28)) - (ease(10.73, 11.39)-ease(17.37, 18.13))
    case .again: ease(0.08, 0.54)
    case .standing: ease(0, 0.44) - (ease(2.21, 2.61)-ease(5.84, 6.27)) - ease(8.67, 9.17)
    case .question: ease(0, 0.41)
    case .reply: 1 - ease(3.15, 3.78)
    case .mum: ease(0.76, 1.40)
    default: 0
    }
    shot.eyeContact = max(0, contact) * (0.96 + 0.027*sin(Float(now)*3.2))
    shot.gone = ["chairs", "towels", "camp", "sweatshirt", "bar"]
    shot.props = ["traces"]
    shot.stir.bare = true
    var acts = cast.acts("elin", at: now)
    // Keep her looking up while the player considers the question, even for a long pause.
    if [.question, .reply, .mum].contains(beat), !acts.isEmpty {
      let t = max(0, acts[0].time - 17.32)
      acts[0].time = 17.32 + min(1.5, t) + 1.05*sin(max(0, t-1.5)*0.72)
    }
    shot.people = [
      Person(id: "sara", acts: [ActCue(act: "far.one", time: now)], soaked: 2),
      Person(id: "johan", acts: [ActCue(act: "far.two", time: now)], soaked: 2),
      Person(id: "elin", acts: acts, mouth: track.mouth("elin")*0.44,
             wears: handheld != nil ? ["sweatshirt", "phone"] : ["sweatshirt"], sheds: ["top","goggles","lens"]),
    ]
    let sit: Float = beat == .arrival ? ease(1.2, 3.42) : 1
    let down: Float = beat == .hands ? ease(0.99, 1.86) :
      beat == .watches ? 1-ease(0.75, 4.94) : 0
    let lean: Float = switch beat {
    case .standing, .question: ease(0.32, 2.82)
    case .hands, .reply: 1 - ease(0, 1.15)
    default: 0
    }
    var eye = SIMD3<Float>(-10.972, -1.36, 1.82) + SIMD3<Float>(-0.25, 0.71, 0.24)*(1-sit)
    eye.z += 0.003*sin(Float(now)*1.23)
    let head = SIMD3<Float>(-10.378, -0.982, 1.638)
    let aim = head + SIMD3<Float>(-0.19, 0.073, -0.232)*down + SIMD3<Float>(0,0,0.041)*lean
    let angles = Gaze.from(eye, at: aim)
    shot.view = .init(eye: eye, yaw: angles.x, pitch: angles.y, reach: 0.411 + 0.102*down - 0.047*lean)
    return shot
  }
}
