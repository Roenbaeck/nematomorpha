import Foundation
import simd

enum Resources {
  static func url(_ name: String) throws -> URL {
    guard
      let url = Bundle.module.url(forResource: name, withExtension: nil, subdirectory: "Stage")
    else { throw CocoaError(.fileNoSuchFile) }
    return url
  }
}
public struct Performance: Decodable, Sendable {
  public struct Line: Decodable, Sendable {
    public let id, actor, text: String
    public let start, end: Double
    let lips: [[Float]]
  }
  public let duration: Double
  public let lines: [Line]
  public static func load() throws -> Performance {
    try JSONDecoder().decode(Self.self, from: Data(contentsOf: Resources.url("Cues.json")))
  }
  public var choice: Double { lines.first { $0.id == "ask" }!.start - 0.84 }
  public var silentReply: Double { lines.first { $0.id == "opened" }!.end + 0.2 }
  public func line(at time: Double) -> Line? {
    lines.first { $0.start <= time && time < $0.end }
  }

  // One score for live playback, muted playback and frame exports. No animation
  // state accumulates across seeks. The score is in seconds of the audio master.
  func uniforms(at seconds: Double, aspect: Float, focus: Float = 0, waiting: Double = 0,
                speaking: Line? = nil)
    -> Uniforms
  {
    let t = Float(seconds)
    let clock = t + Float(waiting)
    func ease(_ a: Float, _ b: Float, _ at: Float = t) -> Float {
      let k = min(1, max(0, (at - a) / (b - a)))
      return k * k * (3 - 2 * k)
    }
    func beat(_ start: Float, _ end: Float, _ rise: Float = 0.6) -> Float {
      ease(start, start + rise) * (1 - ease(end, end + rise))
    }
    let gaze = beat(-1, 8.52) + beat(11.98, 16.0) + beat(18.9, 24.5) + beat(28.3, 39.7)
    let aside = beat(4.0, 6.6) + beat(24.6, 27.7)
    var blink: Float = 0
    for b: Float in [
      1.32, 4.0, 7.64, 8.75, 11.98, 12.35, 16.08, 19.1, 22.72, 24.55, 28.52, 31.43, 35.6, 37.78,
      39.9, 44.64,
    ] {
      blink = max(blink, ease(b, b + 0.078) * (1 - ease(b + 0.093, b + 0.224)))
    }
    // Sample the phonetic curves at playback time, including between frames.
    // The tongue keeps moving during a seal and the upper lip can lift
    // independently of the jaw. All values return to neutral between lines.
    var speech = SIMD8<Float>.zero
    if let line = speaking ?? line(at: seconds), line.lips.count > 1 {
      let sample = Float((speaking == nil ? seconds : waiting) - line.start) * 60
      let i = min(Int(sample), line.lips.count - 1)
      let j = min(i + 1, line.lips.count - 1)
      let start = SIMD8<Float>(line.lips[i]), end = SIMD8<Float>(line.lips[j])
      speech = start + (end - start) * (sample - Float(i))
    }
    let jaw = speech[0], round = speech[1], wide = speech[2], seal = speech[3]
    let effort = speech[7]
    if waiting > 0 {
      let b = Float(waiting.truncatingRemainder(dividingBy: 4.3))
      blink = max(0, 1 - abs(b - 2.2) * 9)
    }
    // Let her hold back an answer, drop her guard, then search the player's face.
    let hold = beat(8.15,10.27,0.27) + beat(12.18,13.89,0.51)
      + beat(17.16,19.65,0.24) + beat(28.04,29.03,0.37) + beat(34.15,37.66,0.51)
    let worry = 0.08 + 0.42*beat(4.3,7.88) + 0.31*beat(12.03,16.75)
      + 0.52*beat(20,25.09) + 0.44*beat(28.31,39.15) + 0.25*beat(42.55,45.2)
    let inner = 0.12 + 0.43*beat(5.07,6.59) + 0.51*beat(8.84,11.50)
      + 0.37*beat(14.03,16.6) + 0.51*beat(23.4,26.9) + 0.54*beat(31.48,34.8)
      + 0.66*beat(39.72,43.32)
    let squint = 0.09 + 0.20*hold + 0.26*beat(5.82,7.14) + 0.21*beat(22.32,25.08)
      + 0.28*beat(30.9,33.35) - 0.23*beat(40.65,43.2)
    let unequal = 0.17 * beat(8.68,11.96) - 0.15 * beat(18.9,24.12)
       + 0.23 * beat(25.2,28.6) - 0.12 * beat(38.1,43.27)
    let press = min(0.84, seal * 0.81 + hold * 0.46) * (1 - jaw)
    // Tiny changes of emphasis on "you", "hair", "sand" and "moving".
    // A nod lasts several sounds. Avoid pumping the head on every syllable.
    let stress = beat(11.16,11.44,0.24) + beat(15.38,15.77,0.21)
      + beat(30.41,30.82,0.24) + beat(41.98,42.33,0.22)
    let reaction = beat(42.49,44.27,0.45)
    let opening = jaw + 0.041*reaction*(1 - effort)
    let lift = inner + 0.16*stress - 0.14*reaction
    let breath = sin(clock * 1.52 - 0.7)
    let tension = ease(11, 14) * (1 - ease(44, 48))
    let hand = beat(12.4, 16.5, 1.05) * 0.63 + beat(20, 40, 1.2) * (0.985 + 0.026 * sin(clock * 1.8))
    let rub =
      pow(0.5 + 0.5 * sin(clock * 4.4 + sin(clock * 1.2)), 1.6) * hand * (1 - ease(37.8, 38.9))
    let pitch = 0.052 + gaze * 0.19 + 0.023 * breath + 0.016 * stress
      - 0.009 * reaction + 0.06 * beat(32.2, 33.8)
    let yaw = -0.024 - 0.169 * gaze - 0.217 * aside + 0.031 * sin(t * 0.81)
    let roll = 0.017 + 0.049 * sin(t * 0.54) - 0.065 * beat(9.3, 13.4)
    // Eyes lead the head. Brief fixations replace continuous oscillation.
    let low = beat(-1,8.52,0.14) + beat(11.94,15.98,0.15) + beat(18.92,24.51,0.14)
      + beat(28.29,39.91,0.13)
    let down = low * 0.64 + 0.09 * beat(7.5,8.51) + 0.12 * beat(21.3,23.12,0.11)
      + 0.055 * beat(42.59,43.04,0.1)
    let glance = beat(3.92,6.69,0.09) + beat(24.53,27.71,0.12)
    let direction = -0.038 - low * 0.28 - glance * 0.49
      + 0.14 * beat(7.53,8.4,0.09) + 0.064 * beat(9.7,11.09,0.1)
      - 0.11 * beat(13.45,14.71,0.08) + 0.10 * beat(26.9,27.25,0.09)
      - 0.086 * beat(32.16,33.7,0.08) + 0.082 * beat(40.67,41.72,0.08)
      - 0.11 * beat(42.56,43.03,0.085)
    let lean = 0.026 * tension + sin(t * 0.7) * 0.006
    let zoom = 1.02 + 0.115 * ease(3, 14) + 0.085 * ease(26, 42) + 0.40 * ease(39.7,44) + focus * 0.55
    var u = Uniforms(
      pose: .init(pitch, yaw, roll, lean),
      face: .init(opening, blink, round, lift),
      gesture: .init(down, direction, rub, hand),
      frame: .init(clock, aspect, zoom, breath),
      light: .init(1 - 0.9 * ease(11.9, 14), ease(45, 48.26), focus, beat(38.4,40.5,0.82)),
      muscle: .init(wide, press, worry, squint + 0.16*stress + 0.09*reaction),
      expression: .init(unequal + 0.14*stress, hold, stress, seal),
      speech: .init(speech[4], speech[5], speech[6], effort))
    if let speaking {
      // Check the player's face before looking back down at the phone.
      let w = Float(waiting)
      let lower: Float = speaking.id == "under" ? -ease(0, 0.41, w) * (1 - ease(1.37, 1.99, w))
        : speaking.id == "maj" ? ease(1.9, 2.64, w)
        : speaking.id == "hear" ? 1 : 0
      u.pose.x += lower * 0.165 + 0.011 * sin(clock * 2.2)
      u.pose.y -= lower * 0.15
      u.gesture.x += lower * 0.57
      u.gesture.y -= lower * 0.28
      let concern: Float = speaking.id == "hear" ? 1 : ease(0, 0.38, w)
      u.face.w += 0.19 * concern
      u.muscle.z += 0.12 * concern
    }
    return u
  }
}

struct Uniforms {
  var pose, face, gesture, frame, light, muscle, expression, speech: SIMD4<Float>
  var saturday = SIMD4<Float>.zero

  // Both replies leave a living pose at an arbitrary point in its breathing
  // cycle. Bring the hands and head back onto the dialogue track gradually.
  mutating func resume(from idle: Uniforms, progress: Float) {
    let weight = SIMD4<Float>(repeating: progress * progress * (3 - 2 * progress))
    pose = mix(idle.pose, pose, t: weight)
    face = mix(idle.face, face, t: weight)
    gesture = mix(idle.gesture, gesture, t: weight)
    light = mix(idle.light, light, t: weight)
    muscle = mix(idle.muscle, muscle, t: weight)
    expression = mix(idle.expression, expression, t: weight)
    speech = mix(idle.speech, speech, t: weight)
    frame.w = idle.frame.w + (frame.w - idle.frame.w) * weight.x
  }
}
