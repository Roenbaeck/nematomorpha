import SwiftUI

private typealias PoolPlayer = ScenePlayer<PoolSequence>

@MainActor private final class PoolLoader: ObservableObject {
  @Published private(set) var stage: (PoolPlayer, PoolRenderer)?
  @Published private(set) var error: String?

  init(entry: SceneEntry) {
    Task {
      do {
        let testing = SplashProgress.testing
        let store = testing ? UserDefaults(suiteName: "SplashUITest")! : UserDefaults.standard
        if testing && !ProcessInfo.processInfo.arguments.contains("--keep") {
          store.removeObject(forKey: PoolProgress.key)
        }
        let script = try Line.load("Pool/Lines.json")
        let files = try Dictionary(uniqueKeysWithValues: (Array(script.keys) + PoolSequence.sounds).map {
          ($0, try Resources.url(PoolSequence.file($0) + ".m4a"))
        })
        let audio = try Sounds(files, looping: PoolSequence.loops)
        if testing { audio.volume(0) }
        let renderer = try PoolRenderer()
        var saved = PoolProgress.start(entry, store: store)
        let player = PoolPlayer(.init(script: script, from: saved), renderer: renderer, sounds: audio)
        saved.save(to: store)
        player.onChange = { scene in
          guard scene.progress != saved else { return }
          saved = scene.progress
          saved.save(to: store)
        }
        stage = (player, renderer)
      } catch { self.error = error.localizedDescription }
    }
  }
}

struct PoolView: View {
  @StateObject private var loader: PoolLoader
  private let leave: (PoolOverlay.Exit) -> Void
  init(entry: SceneEntry, leave: @escaping (PoolOverlay.Exit) -> Void) {
    _loader = StateObject(wrappedValue: PoolLoader(entry: entry))
    self.leave = leave
  }

  var body: some View {
    if let (player, renderer) = loader.stage {
      PoolStage(player: player, views: renderer.views, leave: leave)
    } else {
      ZStack {
        Color.black
        if let error = loader.error { Text(error).padding(28) } else { ProgressView().tint(Palette.cream) }
      }.foregroundStyle(.white).ignoresSafeArea()
    }
  }
}

private struct PoolStage: View {
  @ObservedObject var player: PoolPlayer
  let views: [String: PoolShot.Camera]
  let leave: (PoolOverlay.Exit) -> Void
  var body: some View {
    SceneFrame(player: player) {
      PoolOverlay(model: player.scene, views: views, captions: player.captioned, waiting: player.lost, send: { player.perform($0) },
                  toggle: { player.captioned.toggle() }, hold: { player.held = $0 }, leave: leave)
    }
  }
}
