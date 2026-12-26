import MetalKit
import SwiftUI

private typealias SplashPlayer = ScenePlayer<SplashSequence>

@MainActor private final class SplashLoader: ObservableObject {
  @Published private(set) var player: SplashPlayer?
  @Published private(set) var error: String?

  init(entry: SceneEntry, history: MorningProgress?, beach: PierRenderer?) {
    Task {
      do {
        let args = ProcessInfo.processInfo.arguments
        let silent = args.contains("--splash-test") || args.contains("--morning-test") || PierFilm.testing
        let store = silent ? UserDefaults(suiteName: "SplashUITest")! : .standard
        if entry == .again || silent && !args.contains("--keep") {
          store.removeObject(forKey: SplashProgress.key)
        }
        let pick = args.first { $0.hasPrefix("--splash-frame=") }.flatMap { Int($0.dropFirst(15)) }
        let original = PierFilm.load(from: PierFilm.store)
        let film = PierFilm(selected: pick ?? (silent && !PierFilm.testing ? nil : original?.selected)
                            ?? JumpComparison.favourite)
        var morning = history ?? MorningProgress.load(from: store) ?? MorningProgress(stop: .end)
        if args.contains("--splash-home") { morning.plan = .calls }
        if args.contains("--splash-known") {
          morning.showedRise = true
          morning.riseFrame = 151
        }
        let saved = SplashProgress.load(from: store)
        var start = SplashProgress(film: film, morning: morning)
        if entry == .resumed, let saved, saved.stop != .end, saved.film == film, saved.morning == morning {
          start = saved
        } else if args.contains("--splash-search") {
          start.stop = .search
        }

        let script = try SplashSequence.script()
        var files: [String: URL] = [:]
        for key in Array(script.keys) + SplashSequence.sounds.keys {
          files[key] = try Resources.url(SplashSequence.file(key) + ".m4a")
        }
        let sounds = try Sounds(files, looping: SplashSequence.loops)
        if silent { sounds.volume(0) }
        let model = SplashSequence(script: script, from: start)
        let renderer = try await SplashRenderer(together: start.together, reuse: beach)
        let loaded = SplashPlayer(model, renderer: renderer, sounds: sounds)
        var previous = start
        if saved == nil || entry == .fresh { start.save(to: store) }
        loaded.onChange = { scene in
          guard scene.progress != previous else { return }
          previous = scene.progress
          previous.save(to: store)
        }
        player = loaded
      } catch { self.error = error.localizedDescription }
    }
  }
}

struct SplashView: View {
  @StateObject private var loader: SplashLoader
  private let leave: (SplashOverlay.Exit) -> Void
  init(entry: SceneEntry, history: MorningProgress?, beach: PierRenderer?,
       leave: @escaping (SplashOverlay.Exit) -> Void) {
    _loader = StateObject(wrappedValue: SplashLoader(entry: entry, history: history, beach: beach))
    self.leave = leave
  }
  var body: some View {
    if let player = loader.player {
      SplashStage(player: player, leave: leave)
    } else {
      ZStack {
        Color.black
        if let error = loader.error { Text(error).padding(28) } else { ProgressView().tint(Palette.cream) }
      }.foregroundStyle(.white).ignoresSafeArea()
    }
  }
}

private struct SplashStage: View {
  @ObservedObject var player: SplashPlayer
  let leave: (SplashOverlay.Exit) -> Void
  var body: some View {
    SceneFrame(player: player) {
      SplashOverlay(model: player.scene, captions: player.captioned, send: { player.perform($0) },
                    toggleCaptions: { player.captioned.toggle() }, hold: { player.held = $0 }, leave: leave)
    }
  }
}
