#if os(macOS)
  import SwiftUI

  /// A deterministic walkthrough for the desktop capture tool. Buttons, artwork,
  /// shot parameters and timeline transitions use the same components as iOS.
  @MainActor public struct PierPreview {
    private var model = PierSequence()
    public var shot: PierShot { model.shot }
    public init(at time: Double) {
      var previous = 0.0
      func step(_ at: Double, _ action: PierAction) {
        if at > time { return }
        model.advance(by: at - previous)
        previous = at
        model.act(action)
      }
      step(4, .lower)
      step(6.8, .walk)
      step(11, .walk)
      step(15.32, .photo)
      if time >= 15.32 {
        let u = min(1, Float((time - 15.81) / 1.44))
        let drag = PierSequence.offset * -max(0, u)
        step(min(17.25, time), .look(drag))
      }
      step(17.26, .assist)
      step(18, .record)
      if time >= 32 {
        let k = min(1, max(0, (time - 32.85) / 1.65))
        let n = 419.0 - 104.0 * k * k * (3 - 2 * k) - 14 * sin(k * .pi)
        step(min(35, time), .seek(Int(n.rounded())))
      }
      step(36, .keep)
      model.advance(by: max(0, time - previous))
    }

    public func overlay(_ bytes: inout Data, width: Int, height: Int) {
      let hud = PierOverlay(model: model, captions: true) { _ in }
      lay(hud, over: &bytes, width: width, height: height)
    }
  }

  /// Any place on the beach with anybody in it, described in a small file. The builders of a scene
  /// look at their own work with it before the scene itself can be played.
  @MainActor public struct StagePreview {
    private struct Sheet: Decodable {
      struct Actor: Decodable {
        let id, act: String
        var time: Double?
        var wears, sheds: [String]?
        var soaked, mouth: Float?
        /// The thing that carries them, by its name in `moves`.
        var on: String?
      }
      let eye, aim: [Float]
      var reach: Float?
      var hour: String?
      var later, bare: Bool?
      var props, gone: [String]?
      var gloom: Float?
      /// Where the lamp is held and where it points: x, y, z, x, y, z.
      var torch: [Float]?
      var people: [Actor]?
      /// The sweatshirt in the player's hands: left and right sleeve, how far it is held up, and the
      /// seconds since the sleeves were let go.
      var sleeves: [Float]?
      /// "closing" is the closed beach on Monday, and "asking" the same half an hour later. Without it the hour
      /// says which world is meant.
      var setting: String?
      /// What the phone shows: recents, message, thread, names, sara, johan or ended.
      var page: String?
      /// Where the doors, the trailer and the boat are: x, y, z, then turn, pitch and roll in degrees.
      var moves: [String: [Float]]?
    }
    private let sheet: Sheet
    /// Whether the sheet describes the boathouses, which are another world than the beach.
    public var inTheForest: Bool { sheet.hour == Hour.still.rawValue }
    public var closed: Bool { sheet.setting == "closing" || later }
    public var later: Bool { sheet.setting == "asking" }
    public init(_ file: String) throws {
      sheet = try JSONDecoder().decode(Sheet.self, from: Data(contentsOf: URL(fileURLWithPath: file)))
      guard sheet.eye.count == 3, sheet.aim.count == 3 else { throw CocoaError(.fileReadCorruptFile) }
    }
    public func shot(at time: Double) -> PierShot {
      var shot = PierShot(clock: time)
      let eye = SIMD3(sheet.eye[0], sheet.eye[1], sheet.eye[2])
      let d = SIMD3(sheet.aim[0], sheet.aim[1], sheet.aim[2]) - eye
      shot.view = PierView(
        eye: eye, yaw: atan2(d.x, d.y), pitch: atan2(d.z, (d.x * d.x + d.y * d.y).squareRoot()),
        reach: sheet.reach ?? 0.332)
      shot.hour = sheet.hour.flatMap(Hour.init(rawValue:)) ?? (closed ? .grey : .evening)
      shot.gloom = sheet.gloom ?? 0
      if let t = sheet.torch, t.count == 6 {
        shot.torch = Torch(from: .init(t[0], t[1], t[2]), to: .init(t[3], t[4], t[5]))
      }
      shot.later = sheet.later ?? false
      shot.props = Set(sheet.props ?? [])
      shot.gone = Set(sheet.gone ?? [])
      if shot.hour.white {
        shot.moves = later ? Kiosk.later : closed ? Kiosk.first : Boathouse.still
        if closed { shot.gone.formUnion(ClosingSequence.gone) }
        if later {
          shot.gone.formUnion(AskingSequence.gone)
          shot.props.insert("tracks")
          shot.page = sheet.page.flatMap { PhoneSheet.pages[$0] } ?? .recents
        }
        for (prop, at) in sheet.moves ?? [:] where at.count >= 3 {
          let q = at.dropFirst(3).map { $0 * .pi / 180 } + [0, 0, 0]
          shot.moves[prop] = Boathouse.place(.init(at[0], at[1], at[2]), turn: q[0], pitch: q[1], roll: q[2])
        }
        if sheet.moves?["trailer"] != nil, let at = shot.moves["trailer"] {
          for (wheel, place) in Boathouse.wheels(at) where sheet.moves?[wheel] == nil { shot.moves[wheel] = place }
        }
      }
      shot.stir.bare = sheet.bare ?? false
      if let q = sheet.sleeves, q.count >= 3 {
        let swing: Float = q.count > 3 ? q[3] + Float(time) : -1
        shot.sleeves = Sleeves(
          turned: SIMD2(q[0], q[1]), swing: SIMD2(swing, swing), time: Float(time), rise: q[2])
      }
      shot.people = (sheet.people ?? []).map {
        Person(
          id: $0.id, acts: [ActCue(act: $0.act, time: ($0.time ?? 0) + time, frame: $0.on.flatMap { shot.moves[$0] })], mouth: $0.mouth ?? 0,
          soaked: $0.soaked ?? 0, wears: Set($0.wears ?? []), sheds: Set($0.sheds ?? []))
      }
      return shot
    }
  }

  /// The pages of Elin's phone by themselves.
  public enum PhoneSheet {
    static let pages: [String: PhonePage] = [
      "recents": .recents, "message": .message(step: 17, playing: true), "thread": .thread, "names": .names,
      "sara": .call("Sara", seconds: nil), "johan": .call("Johan", seconds: 7), "ended": .ended("Sara"), "album": .album,
    ]
    public static func images() throws -> [(name: String, image: CGImage)] {
      try pages.sorted { $0.key < $1.key }.map { ($0.key, try PhonePicture.image($0.value)) }
    }
  }

  /// A scene as somebody plays it who knows the way. Moves on in the same steps as the phone.
  @MainActor public protocol ScenePreview {
    var shot: PierShot { get }
    /// The stretch the scene is in, and the seconds since it began.
    var place: (String, Double) { get }
    mutating func advance(to time: Double)
    func overlay(_ bytes: inout Data, width: Int, height: Int)
  }
  extension ScenePreview {
    /// Looks at one place, to inspect it from where the player stands or from anywhere else.
    public func shot(at aim: SIMD3<Float>, reach: Float, from eye: SIMD3<Float>? = nil) -> PierShot {
      var shot = shot
      if var view = shot.view {
        view.eye = eye ?? view.eye
        let d = aim - view.eye
        view.yaw = atan2(d.x, d.y)
        view.pitch = atan2(d.z, (d.x * d.x + d.y * d.y).squareRoot())
        view.reach = reach
        view.breadth = 0
        shot.view = view
      }
      return shot
    }
  }

  @MainActor public struct ShallowsPreview: ScenePreview {
    private var model: ShallowsSequence
    private let photo: CGImage?
    private let explores: Bool
    public var shot: PierShot { model.shot }
    public var place: (String, Double) { (model.stretch.rawValue, model.elapsed) }
    /// With `patient` the player does nothing, so the others have to help.
    public init(_ renderer: PierRenderer, from start: String?, patient: Bool = false) throws {
      model = ShallowsSequence(
        script: try Line.load("Shallows/Lines.json"),
        from: start.flatMap(Stretch.init(rawValue:)) ?? .wade)
      photo = try? renderer.still(PierShot(take: 10.5), width: 960, height: 442)
      explores = !patient
    }
    public mutating func advance(to time: Double) {
      while model.now < time - 1e-6 {
        if explores, let choice = model.suggestion { model.act(choice) }
        model.advance(by: min(1 / 30.0, time - model.now))
      }
    }
    public func overlay(_ bytes: inout Data, width: Int, height: Int) {
      let hud = ShallowsOverlay(model: model, captions: true, photo: photo, send: { _ in })
      lay(hud, over: &bytes, width: width, height: height)
    }
  }

  @MainActor public struct EveningPreview: ScenePreview {
    private var model: EveningSequence
    private let explores: Bool, straight: Bool
    public var shot: PierShot { model.shot }
    public var place: (String, Double) { (model.stretch.rawValue, model.elapsed) }
    /// With `patient` the player does nothing, and the scene has to find its own way. With `straight`
    /// they go to Elin without talking to anybody else.
    public init(
      _ renderer: PierRenderer, from start: String?, patient: Bool = false, straight: Bool = false
    ) throws {
      try renderer.prepare(.dusk)
      model = EveningSequence(
        script: try Line.load("Evening/Lines.json"),
        from: .init(stretch: start.flatMap(EveningStretch.init(rawValue:)) ?? .music))
      explores = !patient
      self.straight = straight
    }
    public mutating func advance(to time: Double) {
      while model.now < time - 1e-6 {
        if explores, let choice = model.suggestion {
          model.act(straight && model.stretch == .beach ? .target(.elin) : choice)
        }
        model.advance(by: min(1 / 30.0, time - model.now))
      }
    }
    public func overlay(_ bytes: inout Data, width: Int, height: Int) {
      let hud = EveningOverlay(model: model, captions: true, send: { _ in })
      lay(hud, over: &bytes, width: width, height: height)
    }
  }

  @MainActor public struct BoathousePreview: ScenePreview {
    private var model: BoathouseSequence
    private let explores: Bool, straight: Bool
    private let photo: CGImage?
    public var shot: PierShot { model.shot }
    public var place: (String, Double) { (model.stretch.rawValue, model.elapsed) }
    /// With `patient` the player does nothing. With `straight` they go with Elin, and steer the trailer well.
    public init(_ renderer: PierRenderer, from start: String?, patient: Bool = false, straight: Bool = false) throws {
      model = BoathouseSequence(
        script: try Line.load("Boathouses/Lines.json"),
        from: .init(stretch: start.flatMap(BoathouseStretch.init(rawValue:)) ?? .arrive, called: start != nil && start != "arrive"))
      explores = !patient
      self.straight = straight
      photo = try? renderer.still(BoathouseSequence.photograph, width: 900, height: 600)
    }
    public mutating func advance(to time: Double) {
      while model.now < time - 1e-6 {
        if explores, let choice = straight ? model.shortcut ?? model.suggestion : model.suggestion { model.act(choice) }
        model.advance(by: min(1 / 30.0, time - model.now))
      }
    }
    public func overlay(_ bytes: inout Data, width: Int, height: Int) {
      let hud = BoathouseOverlay(model: model, captions: true, photo: photo, send: { _ in })
      lay(hud, over: &bytes, width: width, height: height)
    }
    /// One row per audible source at the current exposure, for the offline mix.
    public var soundtrack: [String] {
      model.heard.map { voice in
        "\(model.now) Boathouses/\(voice.name) \(voice.since) \(model.level(voice.name)) \(BoathouseSequence.loops.contains(voice.name) ? 1 : 0)"
      }
    }
  }

  @MainActor public struct ClosingPreview: ScenePreview {
    private var model: ClosingSequence
    private let explores: Bool, straight: Bool
    public var shot: PierShot { model.shot }
    public var place: (String, Double) { (model.stretch.rawValue, model.elapsed) }
    /// With `patient` the player does nothing. With `straight` they go past the sign, show nobody anything and
    /// pick up the cone only.
    public init(from start: String?, patient: Bool = false, straight: Bool = false, dog: Bool = false) throws {
      let stretch = start.flatMap(ClosingStretch.init(rawValue:)) ?? .arrive
      model = ClosingSequence(
        script: try Line.load("Closing/Lines.json"),
        from: .init(stretch: stretch, read: stretch != .arrive && stretch != .sign), knowsDog: dog)
      explores = !patient
      self.straight = straight
    }
    public mutating func advance(to time: Double) {
      while model.now < time - 1e-6 {
        if explores, let choice = straight ? model.shortcut : model.suggestion { model.act(choice) }
        model.advance(by: min(1 / 30.0, time - model.now))
      }
    }
    public func overlay(_ bytes: inout Data, width: Int, height: Int) {
      let hud = ClosingOverlay(model: model, captions: true, photo: ClosingFiles.paper, send: { _ in })
      lay(hud, over: &bytes, width: width, height: height)
    }
    /// One row per audible source, for the offline mix.
    public var soundtrack: [String] {
      model.heard.map { voice in
        "\(model.now) \(voice.name == "Path" ? "Evening" : "Closing")/\(voice.name) \(voice.since) \(model.level(voice.name)) \(ClosingSequence.loops.contains(voice.name) ? 1 : 0)"
      }
    }
  }

  @MainActor public struct AskingPreview: ScenePreview {
    private var model: AskingSequence
    private let explores: Bool, straight: Bool
    private let pictures = AskingSequence.pictures.compactMap { AskingFiles.picture($0.0) }
    public var shot: PierShot { model.shot }
    public var place: (String, Double) { (model.stretch.rawValue, model.elapsed) }
    /// `lead` is what the siblings did on Saturday: message, rope or tin. With `patient` the player does nothing,
    /// and with `straight` they say and look at as little as they can.
    public init(from start: String?, lead: String?, patient: Bool = false, straight: Bool = false, alone: Bool = false) throws {
      let stretch = start.flatMap(AskingStretch.init(rawValue:)) ?? .arrive
      let known = lead.flatMap(AskingSequence.Lead.init(rawValue:)) ?? (stretch == .tin ? .tin : stretch == .photos || stretch == .counter ? .rope : .message)
      model = AskingSequence(
        script: try Line.load("Asking/Lines.json"), from: .init(stretch: stretch, lead: lead == "none" ? nil : known), alone: alone, given: [.cone, .drawing])
      explores = !patient
      self.straight = straight
    }
    public mutating func advance(to time: Double) {
      while model.now < time - 1e-6 {
        if explores, let choice = straight ? model.shortcut : model.suggestion { model.act(choice) }
        if model.undecided { return }
        model.advance(by: min(1 / 30.0, time - model.now))
      }
    }
    public func overlay(_ bytes: inout Data, width: Int, height: Int) {
      let hud = AskingOverlay(model: model, captions: true, pictures: pictures, send: { _ in })
      lay(hud, over: &bytes, width: width, height: height)
    }
    /// One row per audible source, for the offline mix.
    public var soundtrack: [String] {
      model.heard.map { voice in
        let folder = voice.name == "Path" ? "Evening" : voice.name == "Shut" ? "Closing" : "Asking"
        return "\(model.now) \(folder)/\(voice.name) \(voice.since) \(model.level(voice.name)) \(AskingSequence.loops.contains(voice.name) ? 1 : 0)"
      }
    }
  }

  @MainActor public struct MorningPreview: ScenePreview {
    private var model: MorningSequence
    private let calls, kioskFirst, skipPier: Bool
    private var waiting: Double?
    private var shown = false
    private var rewind: Double?
    public var shot: PierShot { model.shot }
    public var place: (String, Double) { (model.beat.rawValue, model.elapsed) }

    public init(calls: Bool, kioskFirst: Bool, skipPier: Bool) throws {
      model = MorningSequence(script: try Line.load("Morning/Lines.json"))
      self.calls = calls
      self.kioskFirst = kioskFirst
      self.skipPier = skipPier
    }
    public mutating func advance(to time: Double) {
      while model.now < time - 1e-6 {
        let options = model.options
        if let first = options.first {
          if waiting == nil { waiting = model.now }
          let wait = model.now - (waiting ?? model.now)
          if wait >= 1.25 {
            var choice: MorningChoice? = first
            switch model.beat {
            case .bed: choice = calls ? .calls : .walk
            case .shore: choice = kioskFirst || skipPier ? .kiosk : .pier
            case .landing:
              choice = wait > 3.05 && model.strand(at: .init(0.1, -0.22), aspect: 2.16) ? .trace :
                (wait > 6.7 ? .trace : nil)
            case .lift:
              let k = Float((wait - 1.25) / (model.stuck ? 0.53 : 1.35))
              choice = .lift(min(k, 1), released: k >= 1)
            case .ask:
              if options.contains(.hatch) { choice = .hatch }
              else if !shown && options.contains(.phone) { choice = .phone }
              else if options.contains(.chairs) { choice = .chairs }
            case .film:
              // Hear both catches first, then pull the strip back to the moving panel.
              if shown { choice = .back }
              else if let rewind {
                let t = model.now - rewind
                if t < 1.65 {
                  let drag = PierCue.ease(0.35, 1.55, t)
                  choice = .seek(203 - Int((drag * 52).rounded()))
                } else if t > 2.45 {
                  choice = .show
                  shown = true
                } else { choice = nil }
              } else if !model.playing { choice = .play }
              else if model.frame >= 203 {
                rewind = model.now
                choice = .seek(203)
              } else { choice = nil }
            case .chairs: choice = skipPier ? .leave : first
            default: break
            }
            if let choice {
              model.act(choice)
              switch choice {
              case .lift(_, false), .seek: break
              default: waiting = nil
              }
            }
          }
        } else { waiting = nil }
        model.advance(by: min(1 / 30.0, time - model.now))
      }
    }
    public func overlay(_ bytes: inout Data, width: Int, height: Int) {
      let hud = MorningOverlay(model: model, captions: true, send: { _ in })
      lay(hud, over: &bytes, width: width, height: height)
    }

    /// One row per audible source at the current exposure, for the offline mix.
    public var soundtrack: [String] {
      model.heard.compactMap { voice in
        let key = MorningSequence.sounds[voice.name] ?? "Morning/" + voice.name
        let loop = MorningSequence.loops.contains(voice.name) ? 1 : 0
        return "\(model.now) \(key) \(voice.since) \(model.level(voice.name)) \(loop)"
      }
    }
  }

  @MainActor func lay(_ hud: some View, over bytes: inout Data, width: Int, height: Int) {
    let scale = CGFloat(height) / 485
    let renderer = ImageRenderer(
      content: hud.frame(width: CGFloat(width) / scale, height: CGFloat(height) / scale))
    renderer.scale = scale
    bytes.withUnsafeMutableBytes { base in
      let info = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue
      guard
        let bitmap = CGContext(
          data: base.baseAddress, width: width, height: height,
          bitsPerComponent: 8, bytesPerRow: width * 4,
          space: CGColorSpace(name: CGColorSpace.sRGB)!,
          bitmapInfo: info)
      else { return }
      bitmap.scaleBy(x: scale, y: scale)
      renderer.render(rasterizationScale: scale) { _, draw in draw(bitmap) }
    }
  }
#endif
