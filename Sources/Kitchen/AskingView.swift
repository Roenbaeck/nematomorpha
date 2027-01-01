import MetalKit
import SwiftUI

typealias AskingPlayer = ScenePlayer<AskingSequence>

/// Everything on top of the picture. It shows what the sequence says and passes on what the player does, so the
/// desktop tool can draw it too.
struct AskingOverlay: View {
  enum Exit { case again, opening, closing }
  let model: AskingSequence
  let captions: Bool
  /// Maj's three pictures.
  var pictures: [CGImage] = []
  let send: (AskingChoice) -> Void
  var toggleCaptions: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
  @State private var options = false
  @State private var since = 0.0
  /// Something is under the finger that drew there.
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
        ForEach(model.targets, id: \.mark) { marker($0, size, aspect) }
        if let page = model.page { reading(page.page, size).opacity(page.share).allowsHitTesting(model.reading != nil) }
        Color.black.opacity(model.veil).allowsHitTesting(model.veil == 1)
        if model.stretch == .end {
          ending
        } else if model.undecided {
          choice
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
    .onChange(of: model.options.map(\.title)) { _, titles in
      if !titles.isEmpty { tell(titles.joined(separator: ", or ")) }
    }
  }
  private func tell(_ text: String?) {
    if let text { AccessibilityNotification.Announcement(text).post() }
  }

  private func marker(_ target: AskingSequence.Target, _ size: CGSize, _ aspect: Float) -> some View {
    let view = model.view, d = target.place - view.eye
    var shot = PierShot()
    shot.view = view
    return MarkerView(
      title: target.title, point: shot.sight(aspect: aspect).point(target.place),
      turn: remainder(atan2(d.x, d.y) - view.yaw, 2 * .pi), strength: min(1, (model.now - since) / 0.6), size: size
    ) { send(.target(target.mark)) }
    // A finger has to be able to draw from the ring. The surface below takes its touch as well.
    .allowsHitTesting(!draws(target.mark))
  }
  private func draws(_ mark: AskingSequence.Mark) -> Bool {
    switch mark {
    case .palm, .piece, .lid: true
    default: false
    }
  }
  /// A finger that comes down on something that can be moved takes hold of it.
  private func grasp(_ start: CGPoint, _ moved: CGSize, _ over: Bool, _ size: CGSize) -> Bool {
    if over {
      if held { send(.release) }
      held = false
      return true
    }
    let aspect = Float(size.width / size.height)
    func point(_ x: CGFloat, _ y: CGFloat) -> SIMD2<Float> { .init(Float(x / size.width) * 2 - 1, 1 - Float(y / size.height) * 2) }
    let from = point(start.x, start.y)
    if !held {
      guard model.grasp(from, aspect: aspect) != nil else { return false }
      held = true
      send(.grab(from, aspect: aspect))
    }
    send(.pull(from: from, to: point(start.x + moved.width, start.y + moved.height), aspect: aspect))
    return true
  }

  // MARK: Buttons and text

  @ViewBuilder private func reading(_ page: AskingSequence.Page, _ size: CGSize) -> some View {
    switch page {
    case .thread: AskingThread(size: size) { send(.close) }
    case .transcript:
      AskingTranscript(size: size, sentences: model.sentences, again: model.again, play: { send(.sentence($0)) }) { send(.close) }
    case .photos:
      AskingPhotos(
        size: size, pictures: pictures, photo: model.photo, enlarged: model.enlarged, dated: model.dated,
        ready: model.track.heard("neither2") && !model.talking, talking: model.talking, send: send)
    }
  }
  private func controls(_ size: CGSize) -> some View {
    VStack(spacing: 8) {
      HStack(alignment: .top) {
        if model.stretch == .arrive, model.elapsed < 8 {
          SceneTitle(time: "MONDAY    10:45", place: "The kiosk yard", height: size.height)
        }
        Spacer()
        if model.reading == nil || model.reading == .photos {
          SceneButtons(captions: captions, toggle: toggleCaptions) { options = true }
        }
      }
      Spacer()
      if model.veil < 0.5 {
        if captions, let line = model.caption { TextBar(speaker: line.speaker, text: line.text) }
        HStack(spacing: 12) {
          if let hint = model.hint { TextBar(text: hint) }
          ForEach(model.options, id: \.answer) { option in
            PillButton(option.title, symbol(option.answer), primary: primary(option.answer)) { send(.answer(option.answer)) }
          }
        }
      }
    }
  }
  private func primary(_ answer: AskingSequence.Answer) -> Bool {
    switch answer {
    case .transcript: model.again.isEmpty && !model.options.contains { $0.answer == .rest }
    case .landing, .back: false
    default: true
    }
  }
  private func symbol(_ answer: AskingSequence.Answer) -> String {
    switch answer {
    case .lead: "sunrise"
    case .look: "eye"
    case .rest: "play.fill"
    case .transcript: "text.alignleft"
    case .landing, .heOnlyAsked: "text.bubble"
    case .ring, .first: "phone"
    case .back: "arrow.uturn.left"
    case .leave(.question): "questionmark.bubble"
    case .leave(.plain): "phone.arrow.down.left"
    }
  }
  /// Whoever starts here has no Saturday behind them, and says what it was like.
  private var choice: some View {
    VStack(spacing: 10) {
      Text("SOMETHING TO ASK THEM").tracking(2.6).font(.system(size: 11, weight: .bold)).foregroundStyle(Palette.cream)
      Text("What did you do the morning after?").font(.system(size: 30, design: .serif)).minimumScaleFactor(0.7).lineLimit(1)
      ViewThatFits(in: .horizontal) {
        HStack(spacing: 12) { leads }
        VStack(spacing: 10) { leads }
      }.padding(.top, 18)
    }.padding(.horizontal, 40)
  }
  private var leads: some View {
    ForEach(model.options, id: \.answer) { option in
      PillButton(option.title, symbol(option.answer), primary: true) { send(.answer(option.answer)) }
    }
  }
  /// The next scene is not built yet.
  private var ending: some View {
    VStack(spacing: 10) {
      Text("STILL WATER  ·  NEXT").tracking(2.6).font(.system(size: 11, weight: .bold)).foregroundStyle(Palette.cream)
      Text("Anyone up?").font(.system(size: 30, design: .serif))
      Text("Monday, 11:10 · The low wall").foregroundStyle(Palette.cream.opacity(0.85))
      HStack(spacing: 12) {
        PillButton("Play again", "arrow.counterclockwise") { leave(.again) }
        PillButton("Back to Mum’s photo", "photo", primary: true) { leave(.opening) }
      }.padding(.top, 18)
    }
  }
  private var menu: some View {
    SceneMenu(close: { options = false }) {
      way("Start again", "arrow.counterclockwise", .again)
      way("The last thing in the kiosk", "refrigerator", .closing)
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
@MainActor private final class AskingLoader: ObservableObject {
  @Published private(set) var stage: (player: AskingPlayer, pictures: [CGImage])?
  @Published private(set) var error: String?
  init(entry: SceneEntry) {
    Task {
      do {
        let renderer = try PierRenderer(.asking)
        stage = (try Self.player(renderer, entry: entry), AskingSequence.pictures.compactMap { AskingFiles.picture($0.0) })
      } catch { self.error = error.localizedDescription }
    }
  }
  private static func player(_ renderer: PierRenderer, entry: SceneEntry) throws -> AskingPlayer {
    let arguments = ProcessInfo.processInfo.arguments
    // Tests and measurements make no sound and keep their own progress.
    let silent = arguments.contains { $0 == "--asking-test" || $0.hasPrefix("--asking-benchmark-") }
    let store = silent ? UserDefaults(suiteName: "AskingUITest")! : .standard
    let script = try Line.load("Asking/Lines.json")
    var files: [String: URL] = [:]
    for name in AskingSequence.sounds + script.keys where name != "Shut" { files[name] = try Resources.url("Asking/\(name).m4a") }
    // The beach is that of the last scene, and the gravel that of Friday evening.
    files["Shut"] = try Resources.url("Closing/Shut.m4a")
    files["Path"] = try Resources.url("Evening/Path.m4a")
    let sounds = try Sounds(files, looping: AskingSequence.loops, logging: silent)
    if silent { sounds.volume(0) }
    if entry == .again || silent && !arguments.contains("--keep") { store.removeObject(forKey: AskingProgress.key) }
    var start = entry == .fresh ? nil : AskingProgress.load(from: store)
    if start?.stretch == .end { start = nil }
    let saturday = silent ? nil : MorningProgress.load(from: store)
    func option(_ name: String) -> String? {
      arguments.first { $0.hasPrefix(name) }.map { String($0.dropFirst(name.count)) }
    }
    // --asking-from=tin begins later, and --asking-lead=tin says what Saturday was like. Playing again does not.
    if entry != .again, let from = option("--asking-from=").flatMap(AskingStretch.init(rawValue:)) {
      let usual: AskingSequence.Lead = from == .tin ? .tin : from == .photos || from == .counter ? .rope : .message
      start = AskingProgress(stretch: from, lead: option("--asking-lead=").flatMap(AskingSequence.Lead.init(rawValue:)) ?? usual)
    }
    var first = start ?? AskingProgress(stretch: .arrive)
    if first.lead == nil { first.lead = option("--asking-lead=").flatMap(AskingSequence.Lead.init(rawValue:)) ?? saturday?.asking }
    let player = AskingPlayer(
      AskingSequence(
        script: script, from: first, alone: saturday.map { $0.plan == .calls && $0.rope } ?? arguments.contains("--asking-alone"),
        given: silent ? [.cone] : ClosingProgress.load(from: store)?.given ?? []),
      renderer: renderer, sounds: sounds)
    var saved = player.scene.progress
    if AskingProgress.load(from: store) == nil { saved.save(to: store) }
    player.onChange = { scene in
      guard scene.progress != saved else { return }
      saved = scene.progress
      saved.save(to: store)
    }
    #if os(iOS)
      if let run = SceneBenchmark(.asking) {
        player.benchmark = run
        player.guide = { $0.suggestion }
      }
    #endif
    return player
  }
}

extension MorningProgress {
  /// What the siblings have to go on two days later. Nothing, if Saturday was left halfway.
  var asking: AskingSequence.Lead? {
    guard stop == .end else { return nil }
    return plan == .calls ? .message : rope ? .rope : .tin
  }
}

struct AskingView: View {
  @StateObject private var loader: AskingLoader
  private let leave: (AskingOverlay.Exit) -> Void
  init(entry: SceneEntry = .resumed, leave: @escaping (AskingOverlay.Exit) -> Void) {
    _loader = StateObject(wrappedValue: AskingLoader(entry: entry))
    self.leave = leave
  }
  var body: some View {
    if let stage = loader.stage {
      AskingStage(player: stage.player, pictures: stage.pictures, leave: leave)
    } else {
      ZStack {
        Color.black
        if let error = loader.error { Text(error).padding(28) } else { ProgressView().tint(Palette.cream) }
      }
      .foregroundStyle(.white).ignoresSafeArea()
    }
  }
}

private struct AskingStage: View {
  @ObservedObject var player: AskingPlayer
  let pictures: [CGImage]
  let leave: (AskingOverlay.Exit) -> Void
  var body: some View {
    SceneFrame(player: player) {
      AskingOverlay(
        model: player.scene, captions: player.captioned, pictures: pictures, send: { player.perform($0) },
        toggleCaptions: { player.captioned.toggle() }, hold: { player.held = $0 }, leave: leave)
    }
  }
}
