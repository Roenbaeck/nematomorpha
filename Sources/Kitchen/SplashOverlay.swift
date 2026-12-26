import SwiftUI

struct SplashOverlay: View {
  enum Exit { case again, opening, morning, onward }
  let model: SplashSequence
  let captions: Bool
  let send: (SplashChoice) -> Void
  var toggleCaptions: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
  @State private var options = false
  private var stamp: String { String(format: "00:%02d.%02d", model.frame / 30, model.frame % 30) }

  var body: some View {
    GeometryReader { geo in
      let size = geo.size
      #if os(iOS)
        let side = max(geo.safeAreaInsets.leading, geo.safeAreaInsets.trailing, size.width * 0.065)
      #else
        let side: CGFloat = 18
      #endif
      ZStack {
        if model.searching { picture(size) }
        if model.beat == .shared { family(size) }
        Color.black.opacity(model.veil).allowsHitTesting(false)
        if model.finished {
          VStack(spacing: 14) {
            Text("CHAPTER ONE    ·    7").font(.caption.bold()).tracking(2.6).foregroundStyle(Palette.cream)
            Text("The depth").font(.system(size: 34, design: .serif))
            Text("The following Saturday   ·   Eight days later").foregroundStyle(Palette.cream)
            HStack(spacing: 10) {
              PillButton("Go on", "chevron.right", primary: true) { leave(.onward) }
              PillButton("Scene options", "ellipsis", icon: true) { options = true }
            }.padding(.top, 14)
          }
        } else if model.beat == .memory {
          memory(size)
        } else {
          VStack(spacing: 7) {
            if !model.clean {
              HStack(spacing: 7) {
                heading(size)
                Spacer(minLength: 4)
                SceneButtons(captions: captions, toggle: toggleCaptions) { options = true }
              }
            }
            Spacer(minLength: 3)
            if captions { subtitle.frame(maxWidth: min(620, size.width * 0.79)).allowsHitTesting(false) }
            if model.searching {
              playback
            } else if !model.track.talking {
              actions
            }
          }
          .padding(.horizontal, side).padding(.vertical, max(12, geo.safeAreaInsets.bottom))
        }
        if options {
          SceneMenu(close: { options = false }) {
            PillButton("Start again", "arrow.counterclockwise") { leave(.again) }
            PillButton("The painted sun", "sun.max") { leave(.morning) }
            PillButton("Back to Mum’s photo", "photo") { leave(.opening) }
          }
        }
      }
      .frame(width: size.width, height: size.height).clipped()
    }
    .foregroundStyle(.white).buttonStyle(.plain)
    .font(.system(size: 15, weight: .medium)).preferredColorScheme(.dark)
    .onChange(of: options) { _, open in hold(open) }
  }

  /// All taps, including the accessible named actions, go through the same film coordinates.
  private func picture(_ size: CGSize) -> some View {
    let aspect = Float(size.width / max(size.height, 1))
    let view = JumpComparison.Viewport(frame: model.frame, aspect: aspect, split: model.slow)
    let body = JumpComparison.figure(model.frame)
    return ZStack {
      Color.clear.contentShape(Rectangle()).onTapGesture { p in
        send(.touch(.init(Float(p.x / size.width), Float(p.y / size.height)), aspect: aspect))
      }
      .accessibilityElement()
      .accessibilityLabel("Recording of Elin’s jump")
      .accessibilityValue(JumpComparison.description(model.frame))
      .accessibilityHint(model.pins.isEmpty ? "Pause and mark two details in the same frame." : "One mark. Choose the other detail.")
      .accessibilityActions {
        if model.playing {
          Button("Pause") { send(.play) }
        } else {
          Button("Mark the kiosk hatch") {
            send(.touch(view.screenPoint(JumpComparison.hatch, right: false), aspect: aspect))
          }
          Button("Mark Elin") {
            send(.touch(view.screenPoint(body, right: true), aspect: aspect))
          }
        }
      }
      ForEach(Array(model.pins.enumerated()), id: \.offset) { index, pin in
        Circle().strokeBorder(Palette.cream, lineWidth: 2)
          .frame(width: 38, height: 38)
          .overlay(alignment: .topTrailing) {
            Text("\(index+1)").font(.caption.bold()).foregroundStyle(Palette.coal)
              .frame(width: 18, height: 18).background(Palette.cream, in: Circle()).offset(x: 4, y: -3)
          }
          .shadow(color: .black, radius: 2)
          .position(x: size.width * CGFloat(pin.point.x), y: size.height * CGFloat(pin.point.y))
          .allowsHitTesting(false).accessibilityHidden(true)
      }
    }
  }

  @ViewBuilder private func heading(_ size: CGSize) -> some View {
    if model.beat == .arrival {
      SceneTitle(time: model.progress.together ? "SATURDAY    ·    ON THE WALL" : "SATURDAY    ·    THE KITCHEN",
                 place: "Before the splash", height: size.height)
    } else if model.searching {
      Group {
        PillButton("Recall Maj", "quote.bubble") { send(.remember) }
        if model.learnedAtKiosk {
          PillButton("Show Maj’s frame", "play.rectangle", primary: true) { send(.earlier) }
        } else if model.hasHelp {
          if model.slow {
            PillButton("Full frame", "rectangle") { send(.normal) }
          } else {
            PillButton("Play slowly", "tortoise", primary: true) { send(.slow) }
          }
        }
        if model.beat == .search && !model.playing {
          if !model.pins.isEmpty {
            PillButton("Clear mark", "arrow.uturn.backward", icon: true) { send(.undo) }
          }
          Text(model.pins.isEmpty ? "Tap two details in one frame" : "Tap the other detail")
            .font(.subheadline.weight(.medium)).minimumScaleFactor(0.8).lineLimit(2)
            .padding(.horizontal, 12).frame(height: 44)
            .background(Palette.coal.opacity(0.72), in: Capsule())
            .allowsHitTesting(false)
        }
      }.disabled(model.beat != .search)
    } else if model.showingStill {
      Label(model.beat == .change ? "Elin’s pick" : "For Mum", systemImage: "photo")
        .padding(.horizontal, 16).frame(height: 44).background(Palette.coal.opacity(0.76), in: Capsule())
    } else if model.beat == .shared {
      Label("Family", systemImage: "person.2.fill").font(.headline).padding(.leading, 14)
    }
  }

  @ViewBuilder private var subtitle: some View {
    if let line = model.track.line?.line {
      TextBar(speaker: line.who.capitalized, text: line.text)
    } else if model.playing, let text = PierFilm.caption(at: PierFilm.time(model.frame)) {
      TextBar(text: model.clean && model.frame < 159 ? "I need a proper run-up!" : text)
    } else if model.track.sounds("Laugh", for: 0.91) {
      TextBar(text: "[Elin laughs]")
    }
  }

  private var playback: some View {
    HStack(spacing: 5) {
      PillButton(model.playing ? "Pause recording" : "Play recording",
                 model.playing ? "pause.fill" : "play.fill", icon: true) { send(.play) }
      PillButton("Go to start", "backward.end.fill", icon: true) { send(.seek(0)) }
      PillButton("Previous frame", "chevron.left", icon: true) { send(.seek(model.frame - 1)) }
      JumpStrip(frame: model.frame, stamp: stamp) { send(.seek($0)) }
      PillButton("Next frame", "chevron.right", icon: true) { send(.seek(model.frame + 1)) }
      Text(stamp).font(.footnote.monospacedDigit()).padding(.horizontal, 6)
    }
    .disabled(model.beat != .search).opacity(model.beat == .search ? 1 : 0.60)
    .padding(.horizontal, 10).padding(.vertical, 7)
    .background(Palette.coal.opacity(0.79), in: RoundedRectangle(cornerRadius: 22))
  }

  @ViewBuilder private var actions: some View {
    switch model.beat {
    case .arrival: PillButton("Show Elin", "film", primary: true) { send(.open) }
    case .again: PillButton("Play it again", "gobackward", primary: true) { send(.replay) }
    case .standing: PillButton("Hand Elin the phone", "iphone", primary: true) { send(.give) }
    case .question:
      HStack(spacing: 10) {
        PillButton("I don’t know", "bubble.left") { send(.unknown) }
        PillButton("All I can see is you", "bubble.left") { send(.only) }
      }
    case .mum: PillButton("Show Mum’s photo", "photo", primary: true) { send(.photo) }
    case .ready: PillButton("Send to Mum", "arrow.up", primary: true) { send(.send) }
    case .shared: PillButton("Put phone away", "chevron.down") { send(.away) }
    default: EmptyView()
    }
  }

  private func memory(_ size: CGSize) -> some View {
    ZStack {
      Color.black.opacity(0.84)
      VStack(alignment: .leading, spacing: size.height < 360 ? 8 : 13) {
        Text("ELIN").font(.caption.bold()).tracking(2.4).foregroundStyle(Palette.brass)
        Text("“When he asked her, where was I?”").font(.system(size: 24, design: .serif))
        Divider().overlay(.white.opacity(0.24))
        Text("MAJ    ·    AT THE KIOSK").font(.caption.bold()).tracking(2.4).foregroundStyle(Palette.brass)
        VStack(alignment: .leading, spacing: 5) {
          ForEach(SplashSequence.recollection, id: \.self) { name in
            Text(model.track.script[name]?.text ?? "")
              .foregroundStyle(model.track.line?.voice.name == name ? Palette.cream : .white)
              .opacity(model.recalled && model.track.line?.voice.name != name ? 0.58 : 1)
          }
        }
        HStack {
          PillButton("Replay Maj", "waveform") { send(.listen) }.disabled(model.recalled)
          Spacer()
          PillButton("Back to the film", "film", primary: true) { send(.back) }
        }.padding(.top, 4)
      }.frame(maxWidth: min(558, size.width * 0.8))
    }
  }

  /// The family thread echoes the request that opened the chapter. The new message is
  /// drawn directly from the film by the Metal pass. It never leaves this game.
  private func family(_ size: CGSize) -> some View {
    let w = min(size.width * 0.35, size.height * 0.84)
    return ZStack {
      Color.clear.contentShape(Rectangle())
        .gesture(DragGesture().onEnded { g in
          if g.translation.height > size.height * 0.16 { send(.away) }
        })
      VStack(alignment: .leading, spacing: 6) {
        Text("Mum    ·    Yesterday").font(.caption.weight(.medium)).foregroundStyle(.secondary)
        Album.print.resizable().aspectRatio(16/9, contentMode: .fit).frame(height: size.height * 0.27)
          .clipShape(RoundedRectangle(cornerRadius: 12))
          .accessibilityLabel("Mum’s old photograph of Elin jumping off the pier")
        Text("Same again this year please.\nAnd get her feet in.")
          .font(.system(size: min(17, max(13, size.height * 0.038)), weight: .regular))
          .padding(.horizontal, 14).padding(.vertical, 9)
          .background(.white.opacity(0.1), in: RoundedRectangle(cornerRadius: 15))
      }.frame(width: w, alignment: .leading)
        .position(x: size.width * 0.105 + w/2, y: size.height * 0.514)
      Text("Delivered").font(.caption.weight(.medium)).foregroundStyle(.secondary)
        .frame(width: size.width * 0.395, alignment: .trailing)
        .position(x: size.width * 0.704, y: size.height * 0.528 + size.width * 0.1142 + 14)
        .accessibilityLabel("Elin’s new jump photo. Delivered.")
    }
  }
}
