import MetalKit
import SwiftUI

/// Colours, buttons and captions that every scene shares.
enum Palette {
  static let cream = Color(red: 0.984, green: 0.903, blue: 0.734)
  static let brass = Color(red: 0.96, green: 0.81, blue: 0.56)
  static let coal = Color(red: 0.047, green: 0.069, blue: 0.071)
}

struct PillLabel: View {
  let title, symbol: String
  var primary = false
  var icon = false
  var body: some View {
    HStack(spacing: 8) {
      Image(systemName: symbol).font(.system(size: 16, weight: .semibold))
      if !icon { Text(title).lineLimit(1).minimumScaleFactor(0.8) }
    }
    .foregroundStyle(primary ? Palette.coal : .white)
    .padding(.horizontal, icon ? 0 : 17)
    .frame(minWidth: 44, minHeight: 44)
    .background(primary ? Palette.brass : Palette.coal.opacity(0.73), in: Capsule())
  }
}

struct TextBar: View {
  var speaker = ""
  let text: String
  var body: some View {
    (Text(speaker.isEmpty ? "" : speaker + "  ").foregroundStyle(Palette.brass) + Text(text))
      .font(.system(size: 15, weight: .medium)).multilineTextAlignment(.center)
      .padding(.horizontal, 15).padding(.vertical, 9)
      .background(Color.black.opacity(0.7), in: RoundedRectangle(cornerRadius: 12))
  }
}

#if os(iOS)
  private typealias StagePlatform = UIViewRepresentable
#else
  private typealias StagePlatform = NSViewRepresentable
#endif
/// The picture behind the controls.
struct SceneStage: StagePlatform {
  let device: MTLDevice?
  let delegate: MTKViewDelegate
  private func makeView() -> MTKView {
    let v = MTKView(frame: .zero, device: device)
    v.colorPixelFormat = .bgra8Unorm
    v.preferredFramesPerSecond = 30
    v.delegate = delegate
    return v
  }
  #if os(iOS)
    func makeUIView(context: Context) -> MTKView { makeView() }
    func updateUIView(_ uiView: MTKView, context: Context) {}
  #else
    func makeNSView(context: Context) -> MTKView { makeView() }
    func updateNSView(_ nsView: MTKView, context: Context) {}
  #endif
}

/// Holds off the automatic lock while something plays that asks for no touch.
@MainActor func keepAwake(_ on: Bool) {
  #if os(iOS)
    if UIApplication.shared.isIdleTimerDisabled != on { UIApplication.shared.isIdleTimerDisabled = on }
  #endif
}

/// Marks something in the picture that can be touched. It keeps clear of the camera in the screen. When it is out of view, an arrow at the
/// edge shows which way to turn.
struct MarkerView: View {
  let title: String
  /// Its place in the picture, or nil behind the camera. The middle is 0, the edges are 1.
  let point: SIMD2<Float>?
  /// Which way to turn when it cannot be seen: right is positive.
  let turn: Float
  /// Grows more visible the longer the player looks for it.
  let strength: Double
  let size: CGSize
  let touch: () -> Void
  private var seen: Bool {
    point.map { abs($0.x) < 0.82 && abs($0.y) < 0.90 } ?? false
  }
  var body: some View {
    let x = seen ? CGFloat(point!.x) : (turn > 0 ? 0.80 : -0.80)
    let y = seen ? CGFloat(point!.y) : 0.05
    Button(action: touch) {
      ZStack {
        if seen {
          Circle().stroke(.white.opacity(0.85), lineWidth: 2).frame(width: 46, height: 46)
          Circle().fill(Palette.brass).frame(width: 8, height: 8)
        } else {
          Image(systemName: turn > 0 ? "chevron.right" : "chevron.left")
            .font(.system(size: 26, weight: .bold)).foregroundStyle(Palette.brass)
        }
      }
      .frame(width: 64, height: 64).contentShape(Circle())
      .shadow(color: .black.opacity(0.6), radius: 5)
      .opacity(strength)
    }
    .buttonStyle(.plain)
    .accessibilityLabel(title)
    .position(x: size.width * (0.5 + x / 2), y: size.height * (0.5 - y / 2))
  }
}
