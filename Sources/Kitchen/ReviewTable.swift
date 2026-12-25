import ImageIO
import SwiftUI

/// Camera looking straight down at the phone. The wood, cups and handset are
/// a single Cycles insert. The 16:9 exposure on its glass is 134.4 mm wide.
struct ReviewTable: View {
  let scene: KitchenReview
  let image: CGImage?
  let caption: String?
  let send: (KitchenReview.Action) -> Void
  @State private var offset = CGSize.zero
  @GestureState private var drag = CGSize.zero
  private static let table = Album.load("Table", scene: "Review")
  private var inspecting: Bool { scene.beat == .inspect }
  private var stamp: String {
    // Keep the frame code from Mum's filmstrip. Measure the two stops in seconds.
    if scene.target != nil || scene.beat == .seconds {
      return String(format: "%.2f s", PierFilm.time(scene.frame))
    }
    return String(format: "00:%02d.%02d", scene.frame / 30, scene.frame % 30)
  }

  var body: some View {
    GeometryReader { geo in
      let w = geo.size.width, h = geo.size.height
      let screen = min(h * 1.12, w * 0.64)
      let inset = max(14, w * 0.072)
      ZStack {
        ZStack {
          Self.table.resizable()
            .frame(width: screen / 0.32, height: screen * 0.6 / 0.32)
            .saturation(0.69).brightness(-0.063)
          film(width: screen)
        }
        .rotationEffect(.degrees(-2.2))
        .position(x: w * 0.5, y: h * 0.438)
        RadialGradient(colors: [.clear, .black.opacity(0.6)],
                       center: .center, startRadius: h * 0.46, endRadius: w * 0.61)
          .allowsHitTesting(false)
        VStack(spacing: 0) {
          HStack(spacing: 8) {
            if inspecting {
              control(scene.enlarged ? "Full frame" : "Enlarge shore",
                      scene.enlarged ? "minus.magnifyingglass" : "plus.magnifyingglass", .enlarge)
              control("Put phone down", "chevron.down", .putDown)
              if w > 720 { Text(stamp).font(.system(size: 13).monospacedDigit()) }
            } else {
              Text(heading).font(.system(size: 12, weight: .semibold)).tracking(1.7)
                .foregroundStyle(Palette.cream)
              Text(stamp).font(.system(size: 13).monospacedDigit())
            }
            Spacer()
          }
          .shadow(color: .black, radius: 5)
          .frame(height: 44).padding(.top, max(5, h * 0.015))
          Spacer()
          if let caption {
            TextBar(text: caption)
              .padding(.bottom, 5)
          }
          if inspecting {
            strip
          } else {
            guided.frame(minHeight: 44)
          }
        }
        .padding(.horizontal, inset)
        .padding(.bottom, max(12, h * 0.045))
      }
      .frame(width: w, height: h)
      .background(.black)
      .clipped()
    }
    .buttonStyle(.plain)
    .foregroundStyle(.white)
    .font(.system(size: 15, weight: .medium))
    .onChange(of: scene.enlarged) { offset = .zero }
  }

  private var heading: String {
    switch scene.beat {
    case .kept: scene.kept == nil ? "ELIN’S JUMP" : "KEPT FOR MUM"
    case .descent: "WHEN SHE GOES UNDER"
    case .ascent: "WHEN SHE COMES UP"
    default: "ELIN’S JUMP"
    }
  }

  private func film(width: CGFloat) -> some View {
    let height = width * 9 / 16
    let x = min(width / 2, max(-width / 2, width * 0.32 + offset.width + drag.width))
    let y = min(height / 2, max(-height / 2, height * 0.30 + offset.height + drag.height))
    return ZStack {
      Color.black
      if let image {
        Image(decorative: image, scale: 1)
          .resizable().interpolation(.high)
          .scaleEffect(scene.enlarged ? 2 : 1)
          .offset(x: scene.enlarged ? x : 0, y: scene.enlarged ? y : 0)
      }
      LinearGradient(colors: [.white.opacity(0.068), .clear, .orange.opacity(0.024)],
                     startPoint: .topLeading, endPoint: .bottomTrailing)
    }
    .frame(width: width, height: height)
    .clipped()
    .contentShape(Rectangle())
    .gesture(
      DragGesture(minimumDistance: 4)
        .updating($drag) { value, state, _ in state = value.translation }
        .onEnded { value in
          offset.width = min(width * 0.18, max(-width * 0.82, offset.width + value.translation.width))
          offset.height = min(height * 0.20, max(-height * 0.80, offset.height + value.translation.height))
        }, including: scene.enlarged ? .all : .none
    )
    .onTapGesture {
      if scene.beat == .kept { send(.start) }
      else if scene.atMark { send(.mark) }
      else { send(.toggle) }
    }
    .accessibilityHidden(true)
  }

  private func control(_ title: String, _ symbol: String, _ action: KitchenReview.Action,
                       primary: Bool = false, icon: Bool = false) -> some View {
    Button { send(action) } label: {
      PillLabel(title: title, symbol: symbol, primary: primary, icon: icon)
    }.accessibilityLabel(title)
  }

  @ViewBuilder private var guided: some View {
    if scene.beat == .kept {
      control("Play from start", "play.fill", .start, primary: true)
    } else if scene.beat == .seconds {
      Text(String(format: "%.1f seconds", KitchenReview.interval))
        .font(.system(size: 20, design: .serif)).foregroundStyle(Palette.cream)
    } else if scene.atMark {
      control(scene.beat == .descent ? "She’s under" : "She’s up", "checkmark", .mark, primary: true)
    } else if scene.playing {
      control("Pause recording", "pause.fill", .toggle)
    } else {
      control("Continue recording", "play.fill", .toggle, primary: true)
    }
  }

  private var strip: some View {
    HStack(spacing: 5) {
      control(scene.playing ? "Pause recording" : "Play recording",
              scene.playing ? "pause.fill" : "play.fill", .toggle, icon: true)
      control("Previous frame", "chevron.left", .seek(scene.frame - 1), icon: true)
      JumpStrip(frame: scene.frame, stamp: stamp) { send(.seek($0)) }
      control("Next frame", "chevron.right", .seek(scene.frame + 1), icon: true)
      control("Listen again", "arrow.counterclockwise", .listen, primary: true)
    }
  }
}

/// Frame-accurate seeking at the kitchen table and in front of Maj.
struct JumpStrip: View {
  let frame: Int
  let stamp: String
  let seek: (Int) -> Void
  var body: some View {
    GeometryReader { box in
      let last = CGFloat(PierFilm.count - 1)
      let w = box.size.width
      Album.strip.resizable()
        .clipShape(RoundedRectangle(cornerRadius: 6))
        .overlay {
          RoundedRectangle(cornerRadius: 2)
            .fill(Palette.brass).frame(width: 4, height: 48)
            .shadow(color: .black, radius: 2)
            .position(x: w * CGFloat(frame) / last, y: 22)
        }
        .contentShape(Rectangle())
        .gesture(DragGesture(minimumDistance: 0).onChanged {
          seek(Int(($0.location.x / max(1, w) * last).rounded()))
        })
        .accessibilityElement()
        .accessibilityLabel("Filmstrip")
        .accessibilityValue(stamp)
        .accessibilityAdjustableAction {
          seek(frame + ($0 == .increment ? 1 : -1))
        }
    }.frame(height: 44)
  }
}
