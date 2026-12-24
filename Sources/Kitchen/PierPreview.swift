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

  /// Scene 2 as somebody plays it who knows the way. Moves on in the same steps as the phone.
  @MainActor public struct ShallowsPreview {
    private var model: ShallowsSequence
    private let photo: CGImage?
    private let explores: Bool
    public var shot: PierShot { model.shot }
    /// The stretch the scene is in, and the seconds since it began.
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
    /// Looks at one place, to inspect it from where the player stands.
    public func shot(at aim: SIMD3<Float>, reach: Float) -> PierShot {
      var shot = model.shot
      if var view = shot.view {
        let d = aim - view.eye
        view.yaw = atan2(d.x, d.y)
        view.pitch = atan2(d.z, (d.x * d.x + d.y * d.y).squareRoot())
        view.reach = reach
        view.breadth = 0
        shot.view = view
      }
      return shot
    }
    public func overlay(_ bytes: inout Data, width: Int, height: Int) {
      let hud = ShallowsOverlay(model: model, captions: true, photo: photo, send: { _ in })
      lay(hud, over: &bytes, width: width, height: height)
    }
  }

  @MainActor private func lay(_ hud: some View, over bytes: inout Data, width: Int, height: Int) {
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
