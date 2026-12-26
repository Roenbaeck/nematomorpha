import SwiftUI

/// The phone fills the picture in this scene. Once a page or a message has
/// settled there is no need to run the Metal stage or even a display clock.
@MainActor private final class DepthPlayer: ObservableObject {
  @Published private(set) var scene: DepthSequence
  @Published var interrupted = false
  private let store: UserDefaults
  private let sounds: Sounds?
  private var played: Voice?
  private var room = false

  init(entry: SceneEntry) {
    let args = ProcessInfo.processInfo.arguments
    let testing = SplashProgress.testing
    let defaults = testing ? UserDefaults(suiteName: "SplashUITest")! : UserDefaults.standard
    store = defaults
    if testing && !args.contains("--keep") && entry == .resumed {
      defaults.removeObject(forKey: DepthProgress.key)
    }
    let previous = args.contains("--depth-test") ? nil : SplashProgress.load(from: defaults)
    let start = DepthProgress.start(entry, store: defaults, prior: previous)
    scene = DepthSequence(start, resumed: entry == .resumed && DepthProgress.load(from: defaults) != nil)
    start.save(to: defaults)

    let names = ["Room", "Depth/In", "Depth/Out", "Evening/Cloth"]
    sounds = try? Sounds(Dictionary(uniqueKeysWithValues: names.map {
      ($0, try Resources.url($0 + ".m4a"))
    }), looping: ["Room"])
    if testing { sounds?.volume(0) }
    for name in names { sounds?.gain(name, DepthSequence.level(name)) }
    sounds?.prepare()
    sounds?.onLoss = { [weak self] in self?.interrupted = true }
    sounds?.onReturn = { [weak self] in self?.interrupted = false }
  }

  func activity(_ active: Bool) {
    if active {
      listen()
    } else {
      room = false
      sounds?.pauseAll()
    }
  }

  private func listen() {
    if scene.step != .end && !room {
      sounds?.start("Room", from: scene.now)
      room = true
    } else if scene.step == .end && room {
      sounds?.fade("Room", over: 0.36)
      room = false
    }
    if let cue = scene.cue, cue != played {
      sounds?.start(cue.name)
      played = cue
    }
  }

  func perform(_ action: DepthChoice) {
    // An interruption doesn't always send a return notification.
    interrupted = false
    let previous = scene.progress
    scene.act(action)
    if scene.progress != previous { scene.progress.save(to: store) }
    listen()
  }

  func run() async {
    let clock = ContinuousClock()
    var last = clock.now
    while scene.moving {
      do { try await Task.sleep(for: .milliseconds(33)) } catch { return }
      let now = clock.now
      let previous = scene.progress
      scene.advance(by: min(0.12, Double((now - last) / .seconds(1))))
      last = now
      if scene.progress != previous { scene.progress.save(to: store) }
      listen()
    }
  }
}

struct DepthView: View {
  @StateObject private var player: DepthPlayer
  @Environment(\.scenePhase) private var phase
  @State private var options = false
  let leave: (DepthOverlay.Exit) -> Void

  init(entry: SceneEntry, leave: @escaping (DepthOverlay.Exit) -> Void) {
    _player = StateObject(wrappedValue: DepthPlayer(entry: entry))
    self.leave = leave
  }

  var body: some View {
    let active = phase == .active && !options && !player.interrupted
    let ticking = active && player.scene.moving
    DepthOverlay(model: player.scene, send: player.perform, options: $options, leave: leave)
      .ignoresSafeArea()
      .onChange(of: active, initial: true) { _, value in player.activity(value) }
      .onChange(of: phase) { _, value in if value == .active { player.interrupted = false } }
      .task(id: ticking) { if ticking { await player.run() } }
      .onDisappear { player.activity(false) }
      #if os(iOS)
        .statusBarHidden()
        .persistentSystemOverlays(.hidden)
      #endif
  }
}
