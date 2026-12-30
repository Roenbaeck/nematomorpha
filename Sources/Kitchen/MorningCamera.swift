import simd

extension MorningSequence {
  var veil: Double {
    switch beat {
    case .end: return 1
    case .night where !track.talking:
      return Double(PierCue.ease(0, 0.94, now - (track.finished?.since ?? now)))
    case .sign, .shore, .pier, .kiosk: return 1 - Double(PierCue.ease(0, 0.67, elapsed))
    case .departing: return Double(PierCue.ease(0, 2.4, elapsed))
    default: return 0
    }
  }

  var shot: PierShot {
    if beat == .film { return PierShot(take: PierFilm.time(frame)) }
    let clock = [.bed, .night, .end].contains(beat) ? 0 : now
    var s = PierShot(clock: clock)
    s.panel = panel
    s.view = morningView
    s.gone = ["chairs", "towels", "camp", "sweatshirt", "bar"]
    s.props = ["traces"]
    if !progress.chairs { s.props.insert("stored") }
    s.stir.bare = true
    s.people = [
      Person(id: "sara", acts: [ActCue(act: "far.one", time: clock)], soaked: 2),
      Person(id: "johan", acts: [ActCue(act: "far.two", time: clock)], soaked: 2),
      Person(id: "maj", acts: company.acts("maj", at: clock), mouth: track.mouth("maj") * 0.58,
             lips: track.lips("maj")),
    ]
    if together && ![.bed, .night, .end].contains(beat) {
      s.people.append(Person(
        id: "elin", acts: company.acts("elin", at: now), mouth: track.mouth("elin") * 0.43,
        wears: ["sweatshirt"], sheds: ["top", "goggles", "lens"]))
    }
    return s
  }

  private static let steps = Stroll(
    [.init(-0.59, 5.50, 1.72), .init(-0.66, 4.93, 1.98), .init(-1.32, 4.71, 1.72),
     .init(-1.51, 4.99, 0.56)], since: 0, lasts: 3.28)

  /// The frayed end and the loose fibres are both fair targets. Project them after the
  /// player's last swipe so the touch always lands on what is under the fingertip.
  func strand(at xy: SIMD2<Float>, aspect: Float) -> Bool {
    guard options.contains(.trace) else { return false }
    let sight = shot.sight(aspect: aspect)
    for x: Float in stride(from: -1.65, through: -0.95, by: 0.04) {
      if let p = sight.point(.init(x, 5.83, -0.01)),
        simd_length((p - xy) * SIMD2(aspect, 1)) < 0.24 { return true }
    }
    return false
  }

  private var morningView: PierView {
    typealias Point = SIMD3<Float>
    let board = Point(-0.59, 5.50, 1.72), white = Point(-0.69, 5.83, 0.43)
    let strand = Point(-1.17, 5.82, 0.04), knot = Point(-1.07, 5.83, 0.102)
    let below = Point(-1.51, 4.99, 0.56), beside = Point(-0.87, 5.45, 1.96)
    let elin = Point(-0.31, 6.35, 1.82)
    let front = Point(-6.48, -3.95, 2.23), sun = Point(-9.02, -4.42, 2.29)
    let counter = Point(-7.49, -4.14, 2.22), maj = Point(-9.45, -4.38, 2.055)
    func ease(_ a: Double, _ b: Double) -> Float { PierCue.ease(a, b, elapsed) }
    func view(_ eye: Point, _ aim: Point, _ reach: Float, turn: Point? = nil, by k: Float = 0)
      -> PierView
    {
      var angle = Gaze.from(eye, at: aim)
      if let turn { angle += Gaze.turn(angle, to: Gaze.from(eye, at: turn)) * k }
      angle += look + SIMD2(sin(Float(now)*0.63), cos(Float(now)*1.21))*0.0024
      return PierView(eye: eye, yaw: angle.x, pitch: min(1.47, max(-1.47, angle.y)), reach: reach)
    }
    func between(_ a: Point, _ b: Point, _ k: Float) -> Point { a + (b-a)*k }
    if atLanding {
      if beat == .landing {
        let move = ease(0, 3.28)
        let eye = Self.steps.eye(elapsed, facing: -0.5)
        return view(eye, between(strand, knot, move), 0.373 - 0.012*move)
      }
      return view(below, knot, beat == .rope ? 0.361 - 0.082*ease(0, 1.23) : 0.279)
    }
    switch beat {
    case .sign:
      return view(Point(-0.82, 0.64, 2), Point(-1.24, -2.13, 1.25), 0.378)
    case .shore:
      return view(Point(-0.56, 0.66, 2.03), Point(-3.2, 20, 0.32), 0.207)
    case .pier:
      let k = ease(0.52, 4.45)
      let eye = Stroll.steps(between(Point(-0.46, 0.78, 2.04), board, k), elapsed, 4*k*(1-k), facing: 0)
      return view(eye, eye + Point(0.12, 4, -0.75), 0.38, turn: white, by: ease(2.75, 4.62))
    case .board:
      return view(board, white, 0.38)
    case .inspect:
      return view(board, white, 0.38 - 0.007*ease(0, 1.53), turn: strand, by: ease(0, 1.53))
    case .point:
      return view(below, knot, 0.279 + 0.091*ease(0, 1.4),
                  turn: Point(-0.45, 6.27, 1.47), by: ease(0, 1.4))
    case .stand:
      let k = ease(0, 2.2)
      let eye = between(below, beside, k)
      return view(eye, Point(-0.45, 6.27, 1.47), 0.37, turn: knot, by: ease(0, 2.18))
    case .answer, .found:
      return view(beside, knot, 0.37 - (beat == .found ? 0.074 : 0.074*ease(0, 1.25)),
                  turn: elin, by: beat == .found ? 1 : ease(0, 1.25))
    case .kiosk:
      let k = ease(0.38, 4.24)
      let eye = Stroll.steps(between(Point(-2.2, -2.87, 2.12), front, k), elapsed, 4*k*(1-k), facing: -1.68)
      return view(eye, sun, 0.414)
    case .lift:
      let k = PierCue.ease(0.47, 2.24, elapsedSinceHatch)
      return view(between(front, counter, k), between(sun, maj, k), 0.414 - 0.15*k)
    case .ask, .man, .story, .again:
      return view(counter, maj, 0.264)
    case .chairs:
      let k = ease(0, 2.32)
      return view(between(counter, front, k), maj, 0.264 + 0.111*k)
    default: return view(front, maj, 0.375)
    }
  }
}
