import MetalKit
import SwiftUI

typealias ClosingPlayer = ScenePlayer<ClosingSequence>

/// Everything on top of the picture at the closed beach. It shows what the sequence says and passes on what the
/// player does, so the desktop tool can draw it too.
struct ClosingOverlay: View {
  enum Exit { case onward, again, opening, boathouses }
  let model: ClosingSequence
  let captions: Bool
  /// The picture in the paper, for the phone.
  var photo: CGImage?
  let send: (ClosingChoice) -> Void
  var toggleCaptions: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
  @State private var options = false
  @State private var since = 0.0
  /// The flowers or the door are under the finger.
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
        if let topic = model.showing?.topic, model.phone > 0 {
          let height = min(210, size.height * 0.37)
          ShownPhone(topic: topic, photo: photo, height: height)
            .rotationEffect(.degrees(-4 + 9 * (1 - model.phone)))
            .position(x: size.width * 0.76, y: size.height * (1.28 - 0.53 * model.phone))
            .allowsHitTesting(false)
        }
        if model.page > 0 {
          ClosingNotice(size: size) { send(.close) }.scaleEffect(0.86 + 0.14 * model.page).opacity(model.page)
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

  private func turn(to target: ClosingSequence.Target) -> Float {
    let view = model.view, d = target.place - view.eye
    return remainder(atan2(d.x, d.y) - view.yaw, 2 * .pi)
  }
  private func point(_ target: ClosingSequence.Target, _ aspect: Float) -> SIMD2<Float>? {
    var shot = PierShot()
    shot.view = model.view
    return shot.sight(aspect: aspect).point(target.place)
  }
  /// What can be seen lies above the arrows.
  private func ordered(_ aspect: Float) -> [ClosingSequence.Target] {
    let seen = model.targets.filter { MarkerView.sees(point($0, aspect)) }
    return model.targets.filter { !seen.contains($0) } + seen
  }
  /// Those who are out of view on a side where another one is nearer.
  private func second(_ aspect: Float) -> Set<ClosingSequence.Mark> {
    let away = model.targets.filter { !MarkerView.sees(point($0, aspect)) }.map { ($0.mark, turn(to: $0)) }
    return Set(
      away.filter { one in away.contains { ($0.1 > 0) == (one.1 > 0) && abs($0.1) < abs(one.1) } }.map(\.0))
  }
  private func marker(
    _ target: ClosingSequence.Target, _ size: CGSize, _ aspect: Float, _ second: Bool
  ) -> some View {
    MarkerView(
      title: target.title, point: point(target, aspect), turn: turn(to: target),
      strength: min(1, (model.now - since) / 0.6), size: size, second: second
    ) { send(.target(target.mark)) }
    // A finger has to be able to draw from the ring. The surface below takes its touch as well.
    .allowsHitTesting(target.mark != .flowers && target.mark != .door)
  }

  /// A finger that comes down near the flowers or the handle of the door takes hold of them.
  private func grasp(_ start: CGPoint, _ moved: CGSize, _ over: Bool, _ size: CGSize) -> Bool {
    if over {
      if held { send(.release) }
      held = false
      return true
    }
    if !held, let grasp = model.grasp {
      let aspect = Float(size.width / size.height)
      var shot = PierShot()
      shot.view = model.view
      if let at = shot.sight(aspect: aspect).point(grasp) {
        let x = Float(start.x / size.width) * 2 - 1 - at.x, y = 1 - Float(start.y / size.height) * 2 - at.y
        held = simd_length(SIMD2(x * aspect, y)) < 0.42
      }
    }
    guard held else { return false }
    // What has gone as far as it can has nothing more to follow, but the finger must not swing the view about.
    if model.drawn != nil { send(.pull(SIMD2(Float(moved.width), Float(moved.height)) / Float(size.height))) }
    return true
  }

  // MARK: Buttons and text

  private func controls(_ size: CGSize) -> some View {
    VStack(spacing: 8) {
      HStack(alignment: .top) {
        if model.stretch == .arrive, model.elapsed < 8 {
          SceneTitle(time: "MONDAY    10:15", place: "Talluddsbadet", height: size.height)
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
            PillButton(option.title, symbol(option.answer), primary: option.answer != .putBack) { send(.answer(option.answer)) }
          }
        }
      }
    }
  }
  private func symbol(_ answer: ClosingSequence.Answer) -> String {
    switch answer {
    case .show(.notice): "text.bubble"
    case .show: "iphone"
    case .give: "hand.raised"
    case .putBack: "arrow.down"
    case .tomas, .forTheDog: "text.bubble"
    }
  }
  private var ending: some View {
    SceneCard(time: "MONDAY    10:45", place: "Something to ask them") { leave(.onward) }
  }
  private var menu: some View {
    SceneMenu(close: { options = false }) {
      way("Start again", "arrow.counterclockwise", .again)
      way("Round the other side", "sailboat", .boathouses)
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
@MainActor private final class ClosingLoader: ObservableObject {
  @Published private(set) var stage: (player: ClosingPlayer, photo: CGImage?)?
  @Published private(set) var error: String?
  init(entry: SceneEntry) {
    Task {
      do {
        let renderer = try PierRenderer(.closing)
        stage = (try Self.player(renderer, entry: entry), ClosingFiles.paper)
      } catch { self.error = error.localizedDescription }
    }
  }
  private static func player(_ renderer: PierRenderer, entry: SceneEntry) throws -> ClosingPlayer {
    let arguments = ProcessInfo.processInfo.arguments
    // Tests and measurements make no sound and keep their own progress.
    let silent = arguments.contains { $0 == "--closing-test" || $0.hasPrefix("--closing-benchmark-") }
    let store = silent ? UserDefaults(suiteName: "ClosingUITest")! : .standard
    let script = try Line.load("Closing/Lines.json")
    var files: [String: URL] = [:]
    for name in ClosingSequence.sounds + script.keys { files[name] = try Resources.url("Closing/\(name).m4a") }
    // The gravel is that of Friday evening.
    files["Path"] = try Resources.url("Evening/Path.m4a")
    let sounds = try Sounds(files, looping: ClosingSequence.loops, logging: silent)
    if silent { sounds.volume(0) }
    if entry == .again || silent && !arguments.contains("--keep") { store.removeObject(forKey: ClosingProgress.key) }
    var start = entry == .fresh ? nil : ClosingProgress.load(from: store)
    if start?.stretch == .end { start = nil }
    // --closing-from=inside begins later, for a test or a look at one stretch. Playing again does not.
    if entry != .again, let from = arguments.first(where: { $0.hasPrefix("--closing-from=") })
      .flatMap({ ClosingStretch(rawValue: String($0.dropFirst(15))) })
    {
      start = ClosingProgress(stretch: from, read: from != .arrive && from != .sign)
    }
    let player = ClosingPlayer(
      ClosingSequence(
        script: script, from: start ?? .init(stretch: .arrive),
        // Whoever asked Maj about Tomas on Saturday has heard about his dog.
        knowsDog: arguments.contains("--closing-dog") || !silent && MorningProgress.load(from: store)?.man == true), renderer: renderer, sounds: sounds)
    var saved = player.scene.progress
    if ClosingProgress.load(from: store) == nil { saved.save(to: store) }
    player.onChange = { scene in
      guard scene.progress != saved else { return }
      saved = scene.progress
      saved.save(to: store)
    }
    #if os(iOS)
      if let run = SceneBenchmark(.closing) {
        player.benchmark = run
        player.guide = { $0.suggestion }
      }
    #endif
    return player
  }
}

struct ClosingView: View {
  @StateObject private var loader: ClosingLoader
  private let leave: (ClosingOverlay.Exit) -> Void
  init(entry: SceneEntry = .resumed, leave: @escaping (ClosingOverlay.Exit) -> Void) {
    _loader = StateObject(wrappedValue: ClosingLoader(entry: entry))
    self.leave = leave
  }
  var body: some View {
    if let stage = loader.stage {
      ClosingStage(player: stage.player, photo: stage.photo, leave: leave)
    } else {
      ZStack {
        Color.black
        if let error = loader.error { Text(error).padding(28) } else { ProgressView().tint(Palette.cream) }
      }
      .foregroundStyle(.white).ignoresSafeArea()
    }
  }
}

private struct ClosingStage: View {
  @ObservedObject var player: ClosingPlayer
  let photo: CGImage?
  let leave: (ClosingOverlay.Exit) -> Void
  var body: some View {
    SceneFrame(player: player) {
      ClosingOverlay(
        model: player.scene, captions: player.captioned, photo: photo, send: { player.perform($0) },
        toggleCaptions: { player.captioned.toggle() }, hold: { player.held = $0 }, leave: leave)
    }
  }
}
