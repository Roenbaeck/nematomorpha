import MetalKit
import SwiftUI

#if os(iOS)
  private typealias PlatformView = UIViewRepresentable
#else
  private typealias PlatformView = NSViewRepresentable
#endif

private struct Stage: PlatformView {
  let player: Playback

  private func makeView() -> MTKView {
    let view = MTKView(frame: .zero, device: player.renderer?.device)
    view.colorPixelFormat = .bgra8Unorm
    view.preferredFramesPerSecond = 30
    view.delegate = player
    return view
  }

  #if os(iOS)
    func makeUIView(context: Context) -> MTKView { makeView() }
    func updateUIView(_ uiView: MTKView, context: Context) {}
  #else
    func makeNSView(context: Context) -> MTKView { makeView() }
    func updateNSView(_ nsView: MTKView, context: Context) {}
  #endif
}

public struct KitchenView: View {
  @StateObject private var player = Playback()
  @Environment(\.scenePhase) private var activity
  @AppStorage("kitchen.captions") private var captions = true

  private let brass = Color(red: 0.96, green: 0.81, blue: 0.56)
  private let onward: (() -> Void)?
  public init(onward: (() -> Void)? = nil) { self.onward = onward }

  public var body: some View {
    GeometryReader { geo in
      ZStack {
        Color.black.ignoresSafeArea()
        Stage(player: player).ignoresSafeArea()
        if let error = player.error {
          Text(error).padding().background(.black.opacity(0.85))
        } else {
          switch player.phase {
          case .ready: introduction(size: geo.size)
          case .playing, .paused:
            if let review = player.review, review.onTable {
              ReviewTable(scene: review, image: player.picture,
                          caption: captions ? player.caption : nil, send: player.respond)
                .ignoresSafeArea()
                .allowsHitTesting(player.phase == .playing)
            }
            transport(height: geo.size.height)
          case .choice: choice
          case .ended: endTitle
          }
        }
      }
      .frame(width: geo.size.width, height: geo.size.height)
    }
    .buttonStyle(.plain)
    .foregroundStyle(.white)
    .preferredColorScheme(.dark)
    .onChange(of: activity) { _, value in player.changeActivity(value == .active) }
    .onDisappear { player.changeActivity(false) }
    #if os(iOS)
      .statusBarHidden()
      .persistentSystemOverlays(.hidden)
    #endif
  }

  private func introduction(size: CGSize) -> some View {
    let height = size.height
    return ZStack(alignment: .leading) {
      LinearGradient(
        colors: [.black.opacity(0.82), .clear, .clear],
        startPoint: .leading, endPoint: .trailing
      ).ignoresSafeArea()
      VStack(alignment: .leading, spacing: min(12, height * 0.024)) {
        Text("FRIDAY    22:15").font(.caption.weight(.medium)).tracking(3).foregroundStyle(brass)
        Text("The kitchen").font(.system(size: min(60, height * 0.105), design: .serif))
        VStack(alignment: .leading, spacing: 6) {
          Text("LOCAL NEWS").font(.caption2.weight(.bold)).tracking(1.7).foregroundStyle(brass)
          Text("The man pulled from the lake at Talluddsbadet has died. No one else has been reported missing. The cause remains unclear.")
            .font(.system(size: min(18, max(14, height * 0.037)))).lineSpacing(2)
            .fixedSize(horizontal: false, vertical: true)
        }
        .padding(.leading, 12)
        .overlay(alignment: .leading) { Rectangle().fill(brass.opacity(0.6)).frame(width: 1) }
        .frame(width: min(340, size.width * 0.35), alignment: .leading)
        Button(action: player.play) {
          Label("Listen", systemImage: "play.fill")
            .padding(.horizontal, 22).frame(minHeight: 46)
            .background(brass, in: Capsule())
            .foregroundStyle(.black)
        }
        .padding(.top, 6)
        .keyboardShortcut(.defaultAction)
      }
      .padding(.leading, max(56, height * 0.11))
    }
    .overlay(alignment: .topTrailing) { captionControl.padding(12) }
  }

  private var captionControl: some View {
    Button {
      captions.toggle()
    } label: {
      Image(systemName: captions ? "captions.bubble.fill" : "captions.bubble")
        .frame(width: 44, height: 44).background(.black.opacity(0.34), in: Circle())
    }
    .accessibilityLabel(captions ? "Turn off captions" : "Turn on captions")
  }

  private func transport(height: CGFloat) -> some View {
    VStack {
      HStack {
        if player.canLook && player.phase == .playing {
          Button {
            player.looking.toggle()
          } label: {
            Label(
              player.looking ? "Look up" : "Her hand",
              systemImage: player.looking ? "chevron.up" : "hand.point.up.left"
            )
            .font(.subheadline)
            .padding(.horizontal, 15).frame(minHeight: 44)
            .background(.black.opacity(0.50), in: Capsule())
          }
        }
        Spacer()
        captionControl
        Button {
          if player.phase == .playing { player.pause() } else { player.play() }
        } label: {
          Image(systemName: player.phase == .playing ? "pause.fill" : "play.fill")
            .frame(width: 44, height: 44).background(.black.opacity(0.34), in: Circle())
        }
        .accessibilityLabel(player.phase == .playing ? "Pause" : "Resume")
        .keyboardShortcut(.space, modifiers: [])
      }
      .padding(12)
      Spacer()
      if let line = player.caption, captions, player.review?.onTable != true {
        Text(line)
          .font(.system(size: min(26, max(17, height * 0.044)), weight: .medium))
          .multilineTextAlignment(.center)
          .padding(.horizontal, 16).padding(.vertical, 7)
          .background(.black.opacity(0.62), in: RoundedRectangle(cornerRadius: 8))
          .padding(.horizontal, 30)
          .padding(.bottom, max(height * 0.055, 12))
      }
    }
    .overlay {
      if player.phase == .paused {
        Button(action: player.play) {
          Label("Resume", systemImage: "play.fill").padding().background(
            .black.opacity(0.7), in: Capsule())
        }
      }
    }
  }

  private var choice: some View {
    VStack {
      Spacer()
      HStack(spacing: 18) {
        reply("What did you do with it?", ask: true)
        reply("Sit with her", ask: false)
      }
      .padding(20)
    }
  }

  private func reply(_ text: String, ask: Bool) -> some View {
    Button {
      player.answer(ask: ask)
    } label: {
      Text(text)
        .font(.system(.title3, design: .serif))
        .multilineTextAlignment(.center)
        .padding(.horizontal, 22).frame(minHeight: 54)
        .background(.black.opacity(0.73), in: Capsule())
        .overlay(Capsule().stroke(brass.opacity(0.6)))
    }
  }

  private var endTitle: some View {
    VStack(spacing: 34) {
      Text("NEMATOMORPHA")
        .font(.system(size: 38, design: .serif))
        .tracking(7).foregroundStyle(brass)
        .lineLimit(1).minimumScaleFactor(0.5)
      HStack(spacing: 20) {
        Button(action: player.play) {
          Label("Play again", systemImage: "arrow.counterclockwise").padding()
        }
        if let onward {
          PillButton("Before bed", "chevron.right", primary: true, action: onward)
            .buttonStyle(.plain).keyboardShortcut(.defaultAction)
        }
      }
    }
  }
}
