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
      let scale = CGFloat(height) / 485
      let hud = PierOverlay(model: model, captions: true) { _ in }
        .frame(width: CGFloat(width) / scale, height: CGFloat(height) / scale)
      let renderer = ImageRenderer(content: hud)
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
  }
#endif
