import MetalKit
import SwiftUI

typealias ShallowsPlayer = ScenePlayer<ShallowsSequence>

/// Everything on top of the picture in scene 2. It shows what the sequence says and passes on
/// what the player does, so the desktop tool can draw it too.
struct ShallowsOverlay: View {
  /// `onward` is the end of the scene, and `evening` goes back to where scene 3 was left.
  enum Exit { case again, opening, onward, evening, kitchen }
  let model: ShallowsSequence
  let captions: Bool
  let photo: CGImage?
  let send: (ShallowsChoice) -> Void
  var toggleCaptions: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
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
        LookSurface(
          size: size, look: { send(.look($0)) }, touch: { send(.touch($0, aspect: aspect)) })
        if let target = model.target { marker(target, size, aspect) }
        if let photo, model.photo != nil { phone(photo, size) }
        Color.black.opacity(model.veil).allowsHitTesting(model.stretch == .end)
        if model.stretch == .end {
          SceneCard(time: "FRIDAY    19:42", place: "After the ambulance") { leave(.onward) }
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
        } else if let time {
          SceneTitle(time: time, place: "Talluddsbadet", height: size.height)
        }
        Spacer()
        SceneButtons(captions: captions, toggle: toggleCaptions) { options = true }
      }
      Spacer()
      if model.veil < 0.5 {
        if captions, let line = model.caption { TextBar(speaker: line.speaker, text: line.text) }
        HStack(spacing: 12) {
          if let hint = model.hint { TextBar(text: hint) }
          if model.canShow {
            PillButton("Show her the picture", "photo") { send(.photo) }
          }
          if model.canWalk {
            PillButton("Go over to Elin", "figure.walk", primary: true) { send(.walk) }
          }
          if model.canCheck {
            PillButton("Look on the other side", "arrow.uturn.right", primary: true) { send(.check) }
          }
          if model.canRun {
            PillButton("Run ashore", "figure.run", primary: true) { send(.run) }
          }
        }
      }
    }
  }
  private var time: String? {
    switch model.stretch {
    case .wade where model.elapsed < 7: "FRIDAY    18:52"
    case .crews where model.elapsed < 7: "FRIDAY    19:04"
    default: nil
    }
  }
  private func clock(_ seconds: Double) -> String {
    String(format: "%02d:%02d", Int(seconds) / 60, Int(seconds) % 60)
  }

  private var menu: some View {
    SceneMenu(close: { options = false }) {
      way("Start again", "arrow.counterclockwise", .again)
      way("Back to Mum’s photo", "photo", .opening)
      if EveningProgress.reached(in: .standard) {
        way("After the ambulance", "moon.haze", .evening)
      }
      way("Kitchen scene", "cup.and.saucer", .kitchen)
    }
  }
  private func way(_ title: String, _ symbol: String, _ exit: Exit) -> some View {
    PillButton(title, symbol) {
      options = false
      leave(exit)
    }
  }
}

/// Loads what the scene needs, or says what is missing.
@MainActor private final class ShallowsLoader: ObservableObject {
  private(set) var player: ShallowsPlayer?
  private(set) var photo: CGImage?
  private(set) var error: String?
  init(_ beach: PierRenderer?, entry: SceneEntry) {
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
      // The next scene begins at dusk. By the end of this one its pictures have to be ready.
      func dusk() { Task.detached(priority: .utility) { try? renderer.prepare(.dusk) } }
      if start == .crews { dusk() }
      var saved = start
      player.onChange = { scene in
        guard scene.stretch != saved else { return }
        saved = scene.stretch
        ShallowsProgress(stretch: saved).save(to: store)
        if saved == .crews { dusk() }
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
    beach: PierRenderer?, entry: SceneEntry = .resumed,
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
  var body: some View {
    SceneFrame(player: player) {
      ShallowsOverlay(
        model: player.scene, captions: player.captioned, photo: photo,
        send: { player.perform($0) }, toggleCaptions: { player.captioned.toggle() },
        hold: { player.held = $0 }, leave: leave)
    }
  }
}
