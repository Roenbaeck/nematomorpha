import MetalKit
import SwiftUI

typealias EveningPlayer = ScenePlayer<EveningSequence>

/// Everything on top of the picture in scene 3. It shows what the sequence says and passes on
/// what the player does, so the desktop tool can draw it too.
struct EveningOverlay: View {
  enum Exit { case again, opening, shallows, kitchen }
  let model: EveningSequence
  let captions: Bool
  let send: (EveningChoice) -> Void
  var toggleCaptions: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
  @State private var options = false
  @State private var since = 0.0
  /// The sleeve under the finger.
  @State private var held: EveningSequence.Side?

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
        if model.canTurn, model.veil < 0.5 { sleeves(size) }
        Color.black.opacity(model.veil).allowsHitTesting(model.stretch == .end)
        if model.stretch == .end {
          SceneCard(time: "FRIDAY    22:15", place: "The cottage kitchen") { leave(.kitchen) }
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
    .foregroundStyle(.white)
    .buttonStyle(.plain)
    .font(.system(size: 15, weight: .medium))
    .preferredColorScheme(.dark)
    .onChange(of: model.targets.map(\.mark)) { _, _ in since = model.now }
    .onChange(of: options) { _, open in hold(open) }
    // Whoever cannot see the picture is told when there is something to do.
    .onChange(of: model.hint, initial: true) { _, hint in tell(hint) }
    .onChange(of: model.talking ? [] : model.options.map(\.title)) { _, titles in
      if !titles.isEmpty { tell(titles.joined(separator: ", or ")) }
    }
  }
  private func tell(_ text: String?) {
    if let text { AccessibilityNotification.Announcement(text).post() }
  }

  private func turn(to target: EveningSequence.Target) -> Float {
    let view = model.view, d = target.place - view.eye
    return remainder(atan2(d.x, d.y) - view.yaw, 2 * .pi)
  }
  private func point(_ target: EveningSequence.Target, _ aspect: Float) -> SIMD2<Float>? {
    var shot = PierShot()
    shot.view = model.view
    return shot.sight(aspect: aspect).point(target.place)
  }
  /// What can be seen lies above the arrows.
  private func ordered(_ aspect: Float) -> [EveningSequence.Target] {
    let seen = model.targets.filter { MarkerView.sees(point($0, aspect)) }
    return model.targets.filter { !seen.contains($0) } + seen
  }
  /// Those who are out of view on a side where another one is nearer.
  private func second(_ aspect: Float) -> Set<EveningSequence.Mark> {
    let away = model.targets.filter { !MarkerView.sees(point($0, aspect)) }.map { ($0.mark, turn(to: $0)) }
    return Set(
      away.filter { one in away.contains { ($0.1 > 0) == (one.1 > 0) && abs($0.1) < abs(one.1) } }.map(\.0))
  }
  private func marker(
    _ target: EveningSequence.Target, _ size: CGSize, _ aspect: Float, _ second: Bool
  ) -> some View {
    MarkerView(
      title: target.title, point: point(target, aspect), turn: turn(to: target),
      strength: min(1, (model.now - since) / 0.6), size: size, second: second
    ) { send(.target(target.mark)) }
  }

  // MARK: The sleeves

  /// A finger that comes down on an armhole takes hold of the sleeve.
  private func grasp(_ start: CGPoint, _ moved: CGSize, _ over: Bool, _ size: CGSize) -> Bool {
    if over {
      if let held { send(.release(held)) }
      held = nil
      return true
    }
    if held == nil, model.canTurn {
      let point = SIMD2(Float(start.x / size.width), Float(start.y / size.height))
      held = model.sleeves?.side(at: point, aspect: Float(size.width / size.height))
        .flatMap(EveningSequence.Side.init(rawValue:))
    }
    guard let held else { return false }
    send(.draw(held, SIMD2(Float(moved.width), Float(moved.height)) / Float(size.height)))
    return true
  }
  /// Shows where the finger finds the sleeve: at its armhole, or where a pull left off. The surface
  /// below takes both the pull and the touch, so the finger can come down on the ring as well as beside it.
  private func grip(_ side: EveningSequence.Side, _ size: CGSize) -> CGPoint {
    let aspect = Float(size.width / size.height)
    guard let cloth = model.sleeves else { return .zero }
    let at =
      model.turned[side.rawValue] < 0.05
      ? cloth.armhole(side.rawValue, aspect: aspect) : cloth.fold(side.rawValue, aspect: aspect)
    return CGPoint(x: CGFloat(at.x) * size.width, y: CGFloat(at.y) * size.height)
  }
  private func sleeves(_ size: CGSize) -> some View {
    ForEach(EveningSequence.Side.allCases, id: \.self) { side in
      let turned = model.turned[side.rawValue]
      if turned < 0.05 || turned < Sleeves.gives && !model.draws(side) {
        Circle().stroke(.white.opacity(0.85), lineWidth: 2).frame(width: 46, height: 46)
          .overlay(Circle().fill(Palette.brass).frame(width: 8, height: 8))
          .frame(width: 64, height: 64)
          .shadow(color: .black.opacity(0.6), radius: 5)
          .accessibilityElement()
          .accessibilityLabel(side == .left ? "Left sleeve" : "Right sleeve")
          .accessibilityAddTraits(.isButton)
          .accessibilityAction { send(.turn(side)) }
          .allowsHitTesting(false)
          .position(grip(side, size))
      }
    }
  }

  // MARK: Buttons and text

  private func controls(_ size: CGSize) -> some View {
    VStack(spacing: 8) {
      HStack(alignment: .top) {
        if let time {
          SceneTitle(
            time: time, place: model.stretch == .road ? "The walk home" : "Talluddsbadet",
            height: size.height)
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
        }
      }
    }
  }
  private var time: String? {
    switch model.stretch {
    case .music where model.elapsed < 7: "FRIDAY    19:42"
    case .road where model.elapsed < 6: "FRIDAY    20:10"
    default: nil
    }
  }
  private var menu: some View {
    SceneMenu(close: { options = false }) {
      way("Start again", "arrow.counterclockwise", .again)
      way("The man in the shirt", "water.waves", .shallows)
      way("Back to Mum’s photo", "photo", .opening)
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
@MainActor private final class EveningLoader: ObservableObject {
  @Published private(set) var player: EveningPlayer?
  @Published private(set) var error: String?
  init(_ beach: PierRenderer?, entry: SceneEntry) {
    // Whoever comes here from a menu waits for the pictures of the dusk, but not with a frozen screen.
    Task {
      do {
        let renderer = try beach ?? PierRenderer()
        try await Task.detached(priority: .userInitiated) { try renderer.prepare(.dusk) }.value
        player = try Self.player(renderer, entry: entry)
      } catch { self.error = error.localizedDescription }
    }
  }
  private static func player(_ renderer: PierRenderer, entry: SceneEntry) throws -> EveningPlayer {
    let arguments = ProcessInfo.processInfo.arguments
    // Tests and measurements make no sound and keep their own progress.
    let silent = arguments.contains { $0 == "--evening-test" || $0.hasPrefix("--evening-benchmark-") }
    let store = silent ? UserDefaults(suiteName: "EveningUITest")! : .standard
    let script = try Line.load("Evening/Lines.json")
    var files: [String: URL] = [:]
    for name in EveningSequence.sounds + script.keys {
      files[name] = try Resources.url("Evening/\(name).m4a")
    }
    let sounds = try Sounds(files, looping: EveningSequence.loops, logging: silent)
    if silent { sounds.volume(0) }
    if entry == .again || silent && !arguments.contains("--keep") {
      store.removeObject(forKey: EveningProgress.key)
    }
    var start = entry == .fresh ? nil : EveningProgress.load(from: store)
    if start?.stretch == .end { start = nil }
    // --evening-from=told begins later, for a test or a look at one stretch.
    if let from = arguments.first(where: { $0.hasPrefix("--evening-from=") })
      .flatMap({ EveningStretch(rawValue: String($0.dropFirst(15))) })
    {
      start = EveningProgress(stretch: from)
    }
    let player = EveningPlayer(
      EveningSequence(script: script, from: start ?? .init(stretch: .music)), renderer: renderer,
      sounds: sounds)
    // Whoever leaves before the music is off finds the way back too.
    var saved = player.scene.progress
    if EveningProgress.load(from: store) == nil { saved.save(to: store) }
    player.onChange = { scene in
      guard scene.progress != saved else { return }
      saved = scene.progress
      saved.save(to: store)
    }
    #if os(iOS)
      if let run = SceneBenchmark(.evening) {
        player.benchmark = run
        player.guide = { $0.suggestion }
      }
    #endif
    return player
  }
}

struct EveningView: View {
  @StateObject private var loader: EveningLoader
  private let leave: (EveningOverlay.Exit) -> Void
  init(
    beach: PierRenderer?, entry: SceneEntry = .resumed,
    leave: @escaping (EveningOverlay.Exit) -> Void
  ) {
    _loader = StateObject(wrappedValue: EveningLoader(beach, entry: entry))
    self.leave = leave
  }
  var body: some View {
    if let player = loader.player {
      EveningStage(player: player, leave: leave)
    } else {
      ZStack {
        Color.black
        if let error = loader.error { Text(error).padding(28) } else { ProgressView().tint(Palette.cream) }
      }
      .foregroundStyle(.white).ignoresSafeArea()
    }
  }
}

private struct EveningStage: View {
  @ObservedObject var player: EveningPlayer
  let leave: (EveningOverlay.Exit) -> Void
  var body: some View {
    SceneFrame(player: player) {
      EveningOverlay(
        model: player.scene, captions: player.captioned, send: { player.perform($0) },
        toggleCaptions: { player.captioned.toggle() }, hold: { player.held = $0 }, leave: leave)
    }
  }
}
