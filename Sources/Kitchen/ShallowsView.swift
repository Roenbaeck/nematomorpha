import MetalKit
import SwiftUI

typealias ShallowsPlayer = ScenePlayer<ShallowsSequence>

/// Everything on top of the picture in scene 2. It shows what the sequence says and passes on
/// what the player does, so the desktop tool can draw it too.
struct ShallowsOverlay: View {
  enum Exit { case again, opening, kitchen }
  /// Goes on where the player left off, or begins from the start. Only somebody who asks to start
  /// again gives up the saved place at once.
  enum Entry { case resumed, fresh, again }
  let model: ShallowsSequence
  let captions: Bool
  let photo: CGImage?
  let send: (ShallowsChoice) -> Void
  var toggleCaptions: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
  @State private var lastDrag = CGSize.zero
  @State private var options = false
  @State private var since = 0.0

  var body: some View {
    GeometryReader { geo in
      let size = geo.size
      let aspect = Float(size.width / max(1, size.height))
      #if os(iOS)
        let side = max(geo.safeAreaInsets.leading, geo.safeAreaInsets.trailing, size.width * 0.065)
      #else
        let side: CGFloat = 18
      #endif
      ZStack {
        surface(size, aspect)
        if let target = model.target { marker(target, size, aspect) }
        if let photo, model.photo != nil { phone(photo, size) }
        Color.black.opacity(model.veil).allowsHitTesting(model.stretch == .end)
        if model.stretch == .end {
          ending
        } else {
          controls(size)
            .padding(.horizontal, side)
            .padding(.vertical, max(12, geo.safeAreaInsets.bottom))
        }
        if options { menu }
      }
      .frame(width: size.width, height: size.height)
      .clipped()
    }
    .animation(.easeOut(duration: 0.3), value: model.photo == nil)
    .foregroundStyle(.white)
    .buttonStyle(.plain)
    .font(.system(size: 15, weight: .medium))
    .preferredColorScheme(.dark)
    .onChange(of: model.target?.mark) { _, _ in since = model.now }
    .onChange(of: options) { _, open in hold(open) }
  }

  private func surface(_ size: CGSize, _ aspect: Float) -> some View {
    Color.clear.contentShape(Rectangle())
      .gesture(
        DragGesture(minimumDistance: 5).onChanged { v in
          let dx = v.translation.width - lastDrag.width
          let dy = v.translation.height - lastDrag.height
          lastDrag = v.translation
          send(.look(SIMD2(Float(-dx / size.height), Float(dy / size.height)) * 1.17))
        }.onEnded { _ in lastDrag = .zero }
      )
      .onTapGesture { point in
        send(
          .touch(
            SIMD2(Float(point.x / size.width) * 2 - 1, 1 - Float(point.y / size.height) * 2),
            aspect: aspect))
      }
      .accessibilityHidden(true)
  }

  private func marker(_ target: ShallowsSequence.Target, _ size: CGSize, _ aspect: Float)
    -> some View
  {
    let view = model.view
    var shot = PierShot()
    shot.view = view
    let d = target.place - view.eye
    // The board has to be found first. Its ring comes when the player has looked for a while.
    let waited = model.now - since
    let strength =
      target.mark == .board ? min(1, max(0.02, (waited - 4) / 1.2)) : min(1, waited / 0.6)
    return MarkerView(
      title: target.title, point: shot.sight(aspect: aspect).point(target.place),
      turn: remainder(atan2(d.x, d.y) - view.yaw, 2 * .pi), strength: strength, size: size
    ) { send(.target(target.mark)) }
  }

  /// The still for Mum, held up for Elin.
  private func phone(_ image: CGImage, _ size: CGSize) -> some View {
    let h = size.height * 0.50
    return Image(decorative: image, scale: 1).resizable()
      .aspectRatio(contentMode: .fit).frame(height: h)
      .clipShape(RoundedRectangle(cornerRadius: h * 0.06))
      .padding(h * 0.035)
      .background(Color(white: 0.035), in: RoundedRectangle(cornerRadius: h * 0.095))
      .overlay(
        RoundedRectangle(cornerRadius: h * 0.095).stroke(.white.opacity(0.17), lineWidth: 1))
      .shadow(color: .black.opacity(0.55), radius: 22, y: 10)
      .rotationEffect(.degrees(-4))
      .offset(x: size.width * 0.15, y: size.height * 0.17)
      .transition(.move(edge: .bottom))
      .onTapGesture { send(.photo) }
      .accessibilityElement().accessibilityLabel("Elin’s jump, held up for her to see")
      .accessibilityAddTraits(.isButton)
  }

  private func control(
    _ title: String, _ symbol: String, primary: Bool = false, icon: Bool = false,
    _ action: @escaping () -> Void
  ) -> some View {
    Button {
      options = false
      action()
    } label: {
      PillLabel(title: title, symbol: symbol, primary: primary, icon: icon)
    }.accessibilityLabel(title)
  }

  private func controls(_ size: CGSize) -> some View {
    VStack(spacing: 8) {
      HStack(alignment: .top) {
        if let call = model.call {
          HStack(spacing: 9) {
            Image(systemName: "phone.fill").foregroundStyle(Color(red: 0.45, green: 0.86, blue: 0.5))
            Text("112").fontWeight(.bold)
            Text(call < 0 ? "Calling" : clock(call)).monospacedDigit()
              .foregroundStyle(.white.opacity(0.85))
          }
          .padding(.horizontal, 16).frame(height: 40)
          .background(Color.black.opacity(0.66), in: Capsule())
          .accessibilityElement(children: .combine)
        } else if let title = title {
          VStack(alignment: .leading, spacing: 4) {
            Text(title.0).tracking(2.6).font(.system(size: 11, weight: .bold))
              .foregroundStyle(Palette.cream)
            Text(title.1).font(.system(size: min(34, size.height * 0.067), design: .serif))
          }.shadow(color: .black, radius: 5)
        }
        Spacer()
        control(
          captions ? "Turn off captions" : "Turn on captions",
          captions ? "captions.bubble.fill" : "captions.bubble", icon: true, toggleCaptions)
        Button {
          options = true
        } label: {
          Image(systemName: "ellipsis").frame(width: 44, height: 44)
            .background(Palette.coal.opacity(0.72), in: Circle())
        }.accessibilityLabel("Scene options")
      }
      Spacer()
      if model.veil < 0.5 {
        if captions, let line = model.caption { TextBar(speaker: line.speaker, text: line.text) }
        HStack(spacing: 12) {
          if let hint = model.hint { TextBar(text: hint) }
          if model.canShow {
            control("Show her the picture", "photo", primary: false) { send(.photo) }
          }
          if model.canWalk {
            control("Go over to Elin", "figure.walk", primary: true) { send(.walk) }
          }
          if model.canCheck {
            control("Look on the other side", "arrow.uturn.right", primary: true) { send(.check) }
          }
          if model.canRun {
            control("Run ashore", "figure.run", primary: true) { send(.run) }
          }
        }
      }
    }
  }
  private var title: (String, String)? {
    switch model.stretch {
    case .wade where model.elapsed < 7: ("FRIDAY    18:52", "Talluddsbadet")
    case .crews where model.elapsed < 7: ("FRIDAY    19:04", "Talluddsbadet")
    default: nil
    }
  }
  private func clock(_ seconds: Double) -> String {
    String(format: "%02d:%02d", Int(seconds) / 60, Int(seconds) % 60)
  }

  private var menu: some View {
    ZStack {
      Color.black.opacity(0.72).onTapGesture { options = false }
      VStack(spacing: 12) {
        Text("Nematomorpha").font(.system(size: 30, design: .serif)).padding(.bottom, 5)
        control("Start again", "arrow.counterclockwise") { leave(.again) }
        control("Back to Mum’s photo", "photo") { leave(.opening) }
        control("Kitchen scene", "cup.and.saucer") { leave(.kitchen) }
        Button("Close") { options = false }.padding(12)
      }
      .padding(23).background(Palette.coal, in: RoundedRectangle(cornerRadius: 23))
    }
  }
  private var ending: some View {
    VStack(spacing: 10) {
      Text("FRIDAY    22:15").tracking(2.6).font(.system(size: 11, weight: .bold))
        .foregroundStyle(Palette.cream)
      Text("The cottage kitchen").font(.system(size: 30, design: .serif))
      control("Go on", "chevron.right", primary: true) { leave(.kitchen) }.padding(.top, 18)
    }
  }
}

/// Loads what the scene needs, or says what is missing.
@MainActor private final class ShallowsLoader: ObservableObject {
  private(set) var player: ShallowsPlayer?
  private(set) var photo: CGImage?
  private(set) var error: String?
  init(_ beach: PierRenderer?, entry: ShallowsOverlay.Entry) {
    let arguments = ProcessInfo.processInfo.arguments
    // Tests and measurements make no sound and keep their own progress.
    let silent = arguments.contains { $0 == "--shallows-test" || $0.hasPrefix("--shallows-benchmark-") }
    let store = silent ? UserDefaults(suiteName: "ShallowsUITest")! : .standard
    do {
      let renderer = try beach ?? PierRenderer()
      let script = try Line.load("Shallows/Lines.json")
      var files = ["Ambience": try Resources.url("Pier/Ambience.m4a")]
      files["Walk"] = try Resources.url("Pier/Walk.m4a")
      for name in ShallowsSequence.sounds + script.keys {
        files[name] = try Resources.url("Shallows/\(name).m4a")
      }
      let sounds = try Sounds(files, looping: ShallowsSequence.loops, logging: silent)
      if silent { sounds.volume(0) }
      if entry == .again || silent && !arguments.contains("--keep") {
        store.removeObject(forKey: ShallowsProgress.key)
      }
      var reached = entry == .fresh ? .wade : ShallowsProgress.load(from: store)?.stretch ?? .wade
      // --shallows-from=found begins later, for a test or a look at one stretch.
      if let from = arguments.compactMap({ $0.split(separator: "=").last.map(String.init) })
        .compactMap(Stretch.init(rawValue:)).first
      {
        reached = from
      }
      let start = reached == .end ? .wade : reached
      let player = ShallowsPlayer(
        ShallowsSequence(script: script, from: start), renderer: renderer, sounds: sounds)
      var saved = start
      player.onChange = { scene in
        guard scene.stretch != saved else { return }
        saved = scene.stretch
        ShallowsProgress(stretch: saved).save(to: store)
      }
      #if os(iOS)
        if let run = SceneBenchmark(.shallows) {
          player.benchmark = run
          player.guide = { $0.suggestion }
        }
      #endif
      self.player = player
      let film = PierFilm.load(from: .standard)
      let still = PierShot(take: PierFilm.time(film?.selected ?? 315))
      photo = try renderer.still(still, width: 960, height: 442)
    } catch { self.error = error.localizedDescription }
  }
}

struct ShallowsView: View {
  @StateObject private var loader: ShallowsLoader
  private let leave: (ShallowsOverlay.Exit) -> Void
  init(
    beach: PierRenderer?, entry: ShallowsOverlay.Entry = .resumed,
    leave: @escaping (ShallowsOverlay.Exit) -> Void
  ) {
    _loader = StateObject(wrappedValue: ShallowsLoader(beach, entry: entry))
    self.leave = leave
  }
  var body: some View {
    if let player = loader.player {
      ShallowsStage(player: player, photo: loader.photo, leave: leave)
    } else {
      Text(loader.error ?? "").padding(28).foregroundStyle(.white)
        .frame(maxWidth: .infinity, maxHeight: .infinity).background(.black)
    }
  }
}

private struct ShallowsStage: View {
  @ObservedObject var player: ShallowsPlayer
  let photo: CGImage?
  let leave: (ShallowsOverlay.Exit) -> Void
  @Environment(\.scenePhase) private var phase
  var body: some View {
    ZStack {
      Color.black
      SceneStage(device: player.renderer.device, delegate: player).allowsHitTesting(false)
      if let error = player.error {
        Text(error).padding(28).foregroundStyle(.white)
      } else {
        ShallowsOverlay(
          model: player.scene, captions: player.captioned, photo: photo,
          send: { player.perform($0) }, toggleCaptions: { player.captioned.toggle() },
          hold: { player.held = $0 }, leave: leave)
      }
    }
    .ignoresSafeArea()
    .onChange(of: phase) { _, value in player.activity(value == .active) }
    .onDisappear { player.activity(false) }
    #if os(iOS)
      .statusBarHidden()
      .persistentSystemOverlays(.hidden)
    #endif
  }
}
