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

/// The whole picture: swiping looks around, and a touch reaches what is there.
struct LookSurface: View {
  let size: CGSize
  /// Takes over a swipe that begins on something the player can move. The place where it began, how
  /// far it has gone and whether it is over, in points. False lets the swipe look around.
  var grasp: (CGPoint, CGSize, Bool) -> Bool = { _, _, _ in false }
  let look: (SIMD2<Float>) -> Void
  let touch: (SIMD2<Float>) -> Void
  @State private var last = CGSize.zero
  /// Where the finger came down. A swipe that the system took away never says that it has ended.
  @State private var began: CGPoint?
  var body: some View {
    Color.clear.contentShape(Rectangle())
      .gesture(
        DragGesture(minimumDistance: 5).onChanged { v in
          if began != v.startLocation {
            if let began { _ = grasp(began, last, true) }
            began = v.startLocation
            last = .zero
          }
          let dx = v.translation.width - last.width
          let dy = v.translation.height - last.height
          last = v.translation
          if grasp(v.startLocation, v.translation, false) { return }
          look(SIMD2(Float(-dx / size.height), Float(dy / size.height)) * 1.17)
        }.onEnded { v in
          last = .zero
          began = nil
          _ = grasp(v.startLocation, v.translation, true)
        }
      )
      .onTapGesture { point in
        touch(SIMD2(Float(point.x / size.width) * 2 - 1, 1 - Float(point.y / size.height) * 2))
      }
      .accessibilityHidden(true)
  }
}

/// Day, time and place, in a corner of the picture.
struct SceneTitle: View {
  let time, place: String
  let height: CGFloat
  var body: some View {
    VStack(alignment: .leading, spacing: 4) {
      Text(time).tracking(2.6).font(.system(size: 11, weight: .bold)).foregroundStyle(Palette.cream)
      Text(place).font(.system(size: min(34, height * 0.067), design: .serif))
    }.shadow(color: .black, radius: 5)
  }
}

/// What the black picture between two scenes says.
struct SceneCard: View {
  let time, place: String
  let next: () -> Void
  var body: some View {
    VStack(spacing: 10) {
      Text(time).tracking(2.6).font(.system(size: 11, weight: .bold)).foregroundStyle(Palette.cream)
      Text(place).font(.system(size: 30, design: .serif))
      PillButton("Go on", "chevron.right", primary: true, action: next).padding(.top, 18)
    }
  }
}

/// The menu over a scene, with one button for each way out of it.
struct SceneMenu<Ways: View>: View {
  let close: () -> Void
  @ViewBuilder let ways: Ways
  var body: some View {
    ZStack {
      Color.black.opacity(0.72).onTapGesture(perform: close)
      // The chapter menu grows as more scenes become available.
      ViewThatFits(in: .vertical) {
        rows(12, 23)
        rows(6, 12)
        ScrollView { rows(6, 12) }.frame(maxWidth: 350)
      }
    }
    // VoiceOver stays in the menu. Hiding the scene behind it instead left a button there as large as the screen.
    .accessibilityElement(children: .contain).accessibilityAddTraits(.isModal)
  }
  private func rows(_ spacing: CGFloat, _ margin: CGFloat) -> some View {
    VStack(spacing: spacing) {
      Text("Nematomorpha").font(.system(size: 30, design: .serif)).padding(.bottom, spacing / 2 - 1)
      ways
      Button(action: close) {
        Text("Close").padding(.horizontal, 30).frame(minHeight: 44).contentShape(Rectangle())
      }
    }
    .padding(.horizontal, 23).padding(.vertical, margin)
    .background(Palette.coal, in: RoundedRectangle(cornerRadius: 23))
  }
}

struct PillButton: View {
  let title, symbol: String
  var primary = false
  var icon = false
  let action: () -> Void
  init(
    _ title: String, _ symbol: String, primary: Bool = false, icon: Bool = false,
    action: @escaping () -> Void
  ) {
    (self.title, self.symbol, self.primary, self.icon, self.action) = (title, symbol, primary, icon, action)
  }
  var body: some View {
    Button(action: action) {
      PillLabel(title: title, symbol: symbol, primary: primary, icon: icon)
    }.accessibilityLabel(title)
  }
}

/// The two buttons in the upper right corner of a scene.
struct SceneButtons: View {
  let captions: Bool
  let toggle: () -> Void
  let menu: () -> Void
  var body: some View {
    PillButton(
      captions ? "Turn off captions" : "Turn on captions",
      captions ? "captions.bubble.fill" : "captions.bubble", icon: true, action: toggle)
    Button(action: menu) {
      Image(systemName: "ellipsis").frame(width: 44, height: 44)
        .background(Palette.coal.opacity(0.72), in: Circle())
    }.accessibilityLabel("Scene options")
  }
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
  /// Something else out of view on the same side is nearer, and has the arrow. This one can only be heard.
  var second = false
  let touch: () -> Void
  static func sees(_ point: SIMD2<Float>?) -> Bool {
    point.map { abs($0.x) < 0.82 && abs($0.y) < 0.90 } ?? false
  }
  private var seen: Bool { Self.sees(point) }
  var body: some View {
    let x = seen ? CGFloat(point!.x) : (turn > 0 ? 0.80 : -0.80)
    let y = seen ? CGFloat(point!.y) : 0.05
    if second, !seen {
      Color.clear.frame(width: 64, height: 64)
        .accessibilityElement().accessibilityLabel(title).accessibilityAddTraits(.isButton)
        .accessibilityAction(.default, touch)
        .allowsHitTesting(false)
        .position(x: size.width * (0.5 + x / 2), y: size.height * (0.5 - y / 2))
    } else {
      button(x, y)
    }
  }
  private func button(_ x: CGFloat, _ y: CGFloat) -> some View {
    Button(action: touch) {
      ZStack {
        if seen {
          Circle().stroke(.white.opacity(0.85), lineWidth: 2).frame(width: 46, height: 46)
          Circle().fill(Palette.brass).frame(width: 8, height: 8)
        } else {
          Circle().fill(Palette.coal.opacity(0.72)).frame(width: 48, height: 48)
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
