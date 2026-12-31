import MetalKit
import SwiftUI

typealias BoathousePlayer = ScenePlayer<BoathouseSequence>

/// Everything on top of the picture at the boathouses. It shows what the sequence says and passes on what the
/// player does, so the desktop tool can draw it too.
struct BoathouseOverlay: View {
  enum Exit { case again, opening, pool }
  let model: BoathouseSequence
  let captions: Bool
  /// The picture in the paper.
  var photo: CGImage?
  let send: (BoathouseChoice) -> Void
  var toggleCaptions: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
  @State private var options = false
  @State private var since = 0.0
  /// The door is under the finger.
  @State private var held = false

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
          size: size, grasp: { grasp($0, $1, $2, size) }, look: { send(.look($0)) },
          touch: { send(.touch($0, aspect: aspect)) })
        let hidden = second(aspect)
        ForEach(ordered(aspect), id: \.mark) { marker($0, size, aspect, hidden.contains($0.mark)) }
        if model.page > 0 {
          BoathouseArticle(size: size, photo: photo) { send(.close) }
            .offset(y: size.height * (1 - model.page))
        }
        Color.black.opacity(model.veil).allowsHitTesting(model.stretch == .end)
        if model.stretch == .end {
          ending
        } else if !model.reading {
          controls(size)
            .padding(.horizontal, side)
            .padding(.vertical, max(12, geo.safeAreaInsets.bottom))
        }
        if options { menu }
      }
      .frame(width: size.width, height: size.height)
      .clipped()
    }
    .foregroundStyle(.white)
    .buttonStyle(.plain)
    .font(.system(size: 15, weight: .medium))
    .preferredColorScheme(.dark)
    .onChange(of: model.targets.map(\.mark)) { _, _ in since = model.now }
    .onChange(of: options) { _, open in hold(open) }
    // Whoever cannot see the picture is told when there is something to do.
    .onChange(of: model.hint, initial: true) { _, hint in tell(hint) }
    .onChange(of: model.options.map(\.title)) { _, titles in
      if !titles.isEmpty { tell(titles.joined(separator: ", or ")) }
    }
  }
  private func tell(_ text: String?) {
    if let text { AccessibilityNotification.Announcement(text).post() }
  }

  private func turn(to target: BoathouseSequence.Target) -> Float {
    let view = model.view, d = target.place - view.eye
    return remainder(atan2(d.x, d.y) - view.yaw, 2 * .pi)
  }
  private func point(_ target: BoathouseSequence.Target, _ aspect: Float) -> SIMD2<Float>? {
    var shot = PierShot()
    shot.view = model.view
    return shot.sight(aspect: aspect).point(target.place)
  }
  /// What can be seen lies above the arrows.
  private func ordered(_ aspect: Float) -> [BoathouseSequence.Target] {
    let seen = model.targets.filter { MarkerView.sees(point($0, aspect)) }
    return model.targets.filter { !seen.contains($0) } + seen
  }
  /// Those who are out of view on a side where another one is nearer.
  private func second(_ aspect: Float) -> Set<BoathouseSequence.Mark> {
    let away = model.targets.filter { !MarkerView.sees(point($0, aspect)) }.map { ($0.mark, turn(to: $0)) }
    return Set(
      away.filter { one in away.contains { ($0.1 > 0) == (one.1 > 0) && abs($0.1) < abs(one.1) } }.map(\.0))
  }
  private func marker(
    _ target: BoathouseSequence.Target, _ size: CGSize, _ aspect: Float, _ second: Bool
  ) -> some View {
    MarkerView(
      title: target.title, point: point(target, aspect), turn: turn(to: target),
      strength: min(1, (model.now - since) / 0.6), size: size, second: second
    ) { send(.target(target.mark)) }
    // A finger has to be able to draw from the ring on the handle. The surface below takes its touch as well.
    .allowsHitTesting(target.mark != .handle)
  }

  /// A finger that comes down near the handle of the door takes hold of it.
  private func grasp(_ start: CGPoint, _ moved: CGSize, _ over: Bool, _ size: CGSize) -> Bool {
    if over {
      if held { send(.release) }
      held = false
      return true
    }
    if !held, model.canPull, let handle = model.targets.first(where: { $0.mark == .handle }) {
      let aspect = Float(size.width / size.height)
      if let at = point(handle, aspect) {
        let x = Float(start.x / size.width) * 2 - 1 - at.x, y = 1 - Float(start.y / size.height) * 2 - at.y
        held = simd_length(SIMD2(x * aspect, y)) < 0.42
      }
    }
    // Once the door is open the finger has nothing more to hold, but it must not swing the view about.
    guard held else { return false }
    send(.pull(SIMD2(Float(moved.width), Float(moved.height)) / Float(size.height)))
    return true
  }

  // MARK: Buttons and text

  private func controls(_ size: CGSize) -> some View {
    VStack(spacing: 8) {
      HStack(alignment: .top) {
        if model.stretch == .arrive, model.elapsed < 8 {
          SceneTitle(time: "MONDAY    09:20", place: "The boathouses at Lomtjärn", height: size.height)
        }
        Spacer()
        SceneButtons(captions: captions, toggle: toggleCaptions) { options = true }
      }
      Spacer()
      if model.veil < 0.5 {
        if captions, let line = model.caption { TextBar(speaker: line.speaker, text: line.text) }
        HStack(spacing: 12) {
          if let hint = model.hint { TextBar(text: hint) }
          ForEach(model.options, id: \.answer) { option in
            PillButton(option.title, "text.bubble", primary: true) { send(.answer(option.answer)) }
          }
          if model.canRead { PillButton("Read it", "newspaper", primary: true) { send(.read) } }
        }
      }
    }
  }
  /// The next scene is not built yet.
  private var ending: some View {
    VStack(spacing: 10) {
      Text("STILL WATER  ·  NEXT").tracking(2.6).font(.system(size: 11, weight: .bold)).foregroundStyle(Palette.cream)
      Text("The last thing in the kiosk").font(.system(size: 30, design: .serif))
      Text("Monday, 10:15 · Talluddsbadet").foregroundStyle(Palette.cream.opacity(0.85))
      HStack(spacing: 12) {
        PillButton("Play again", "arrow.counterclockwise") { leave(.again) }
        PillButton("Back to Mum’s photo", "photo", primary: true) { leave(.opening) }
      }.padding(.top, 18)
    }
  }
  private var menu: some View {
    SceneMenu(close: { options = false }) {
      way("Start again", "arrow.counterclockwise", .again)
      way("Two blue numbers", "water.waves", .pool)
      way("Back to Mum’s photo", "photo", .opening)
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
@MainActor private final class BoathouseLoader: ObservableObject {
  @Published private(set) var stage: (player: BoathousePlayer, photo: CGImage?)?
  @Published private(set) var error: String?
  init(entry: SceneEntry) {
    Task {
      do {
        let renderer = try PierRenderer(.boathouses)
        let photo = try? renderer.still(BoathouseSequence.photograph, width: 900, height: 600)
        stage = (try Self.player(renderer, entry: entry), photo)
      } catch { self.error = error.localizedDescription }
    }
  }
  private static func player(_ renderer: PierRenderer, entry: SceneEntry) throws -> BoathousePlayer {
    let arguments = ProcessInfo.processInfo.arguments
    // Tests and measurements make no sound and keep their own progress.
    let silent = arguments.contains { $0 == "--boathouses-test" || $0.hasPrefix("--boathouses-benchmark-") }
    let store = silent ? UserDefaults(suiteName: "BoathouseUITest")! : .standard
    let script = try Line.load("Boathouses/Lines.json")
    var files: [String: URL] = [:]
    for name in BoathouseSequence.sounds + script.keys { files[name] = try Resources.url("Boathouses/\(name).m4a") }
    let sounds = try Sounds(files, looping: BoathouseSequence.loops, logging: silent)
    if silent { sounds.volume(0) }
    if entry == .again || silent && !arguments.contains("--keep") { store.removeObject(forKey: BoathouseProgress.key) }
    var start = entry == .fresh ? nil : BoathouseProgress.load(from: store)
    if start?.stretch == .end { start = nil }
    // --boathouses-from=haul begins later, for a test or a look at one stretch. Playing again does not.
    if entry != .again, let from = arguments.first(where: { $0.hasPrefix("--boathouses-from=") })
      .flatMap({ BoathouseStretch(rawValue: String($0.dropFirst(18))) })
    {
      start = BoathouseProgress(stretch: from, called: true)
    }
    let player = BoathousePlayer(
      BoathouseSequence(script: script, from: start ?? .init(stretch: .arrive)), renderer: renderer, sounds: sounds)
    var saved = player.scene.progress
    if BoathouseProgress.load(from: store) == nil { saved.save(to: store) }
    player.onChange = { scene in
      guard scene.progress != saved else { return }
      saved = scene.progress
      saved.save(to: store)
    }
    #if os(iOS)
      if let run = SceneBenchmark(.boathouses) {
        player.benchmark = run
        player.guide = { $0.suggestion }
      }
    #endif
    return player
  }
}

struct BoathouseView: View {
  @StateObject private var loader: BoathouseLoader
  private let leave: (BoathouseOverlay.Exit) -> Void
  init(entry: SceneEntry = .resumed, leave: @escaping (BoathouseOverlay.Exit) -> Void) {
    _loader = StateObject(wrappedValue: BoathouseLoader(entry: entry))
    self.leave = leave
  }
  var body: some View {
    if let stage = loader.stage {
      BoathouseStage(player: stage.player, photo: stage.photo, leave: leave)
    } else {
      ZStack {
        Color.black
        if let error = loader.error { Text(error).padding(28) } else { ProgressView().tint(Palette.cream) }
      }
      .foregroundStyle(.white).ignoresSafeArea()
    }
  }
}

private struct BoathouseStage: View {
  @ObservedObject var player: BoathousePlayer
  let photo: CGImage?
  let leave: (BoathouseOverlay.Exit) -> Void
  var body: some View {
    SceneFrame(player: player) {
      BoathouseOverlay(
        model: player.scene, captions: player.captioned, photo: photo, send: { player.perform($0) },
        toggleCaptions: { player.captioned.toggle() }, hold: { player.held = $0 }, leave: leave)
    }
  }
}
