#if os(macOS)
import MetalKit
import SwiftUI

/// The preview uses the same taps, filmstrip and audio clock as the game.
@MainActor public final class SplashPreview {
  private let renderer: SplashRenderer
  private var model: SplashSequence
  private let uncertain: Bool
  private var wait: Double?
  private let aspect: Float
  private var rewinding = false
  private var revised = false
  private var listened = false
  public var device: MTLDevice { renderer.device }
  public var place: (String, Int) { (model.beat.rawValue, model.frame) }

  public init(home: Bool, uncertain: Bool, known: Bool, kept: Int?, aspect: Float) async throws {
    self.aspect = aspect
    self.uncertain = uncertain
    let morning = MorningProgress(stop: .end, plan: home ? .calls : .walk,
                                   showedRise: known, riseFrame: known ? 151 : nil)
    let film = PierFilm(selected: kept ?? (home ? 345 : 313))
    model = SplashSequence(script: try SplashSequence.script(), from: .init(film: film, morning: morning))
    renderer = try await SplashRenderer(together: !home)
  }

  private func next() -> SplashChoice? {
    guard !model.track.talking else { wait = nil; return nil }
    if wait == nil { wait = model.now }
    let t = model.now - (wait ?? model.now)
    guard t >= 1.45 else { return nil }
    switch model.beat {
    case .arrival: return .open
    case .search:
      if model.learnedAtKiosk { return .earlier }
      if uncertain && !listened { return .remember }
      let tries = model.progress.attempts
      let missed = uncertain && tries < 2
      if missed {
        let target = tries == 0 ? 57 : 337
        if model.frame != target { return .seek(target) }
      } else {
        if uncertain && !model.slow { return .slow }
        if model.playing {
          if model.frame < 197 { return nil }
          rewinding = true
          return .play
        }
        if rewinding {
          let k = PierCue.ease(1.48, 2.6, t)
          if k >= 1 { revised = true; rewinding = false }
          return .seek(197 - Int(k*45))
        }
        if !model.slow && !revised { return model.frame == 0 ? .play : .seek(0) }
      }
      let view = JumpComparison.Viewport(frame: model.frame, aspect: aspect, split: model.slow)
      let second = !model.pins.isEmpty
      let point: SIMD2<Float>
      if model.frame == 337 {
        point = second ? .init(0.52, 0.53) : .init(0.35, 0.21)
      } else {
        point = second ? .init(0.65, 0.48) : .init(0.22, tries == 0 && missed ? 0.32 : 0.255)
      }
      return .touch(view.screenPoint(point, right: second), aspect: aspect)
    case .memory:
      if listened { return .back }
      listened = true
      return .listen
    case .again: return .replay
    case .standing: return .give
    case .question: return model.progress.together ? .unknown : .only
    case .mum: return .photo
    case .ready: return .send
    case .shared: return t > 3.65 ? .away : nil
    default: return nil
    }
  }

  public func advance(to time: Double) {
    while model.now < time-1e-6 {
      if let action = next() {
        model.act(action)
        if !rewinding || action == .play { wait = nil }
      }
      model.advance(by: min(1.0/30, time-model.now))
    }
  }
  public var soundtrack: [String] {
    model.heard.map { voice in
      let loop = SplashSequence.loops.contains(voice.name) ? 1 : 0
      return "\(model.now) \(SplashSequence.file(voice.name)) \(voice.since) \(model.level(voice.name)) \(loop)"
    }
  }
  public func render(into texture: MTLTexture) throws { try renderer.render(into: texture, shot: model.shot) }
  public func overlay(_ bytes: inout Data, width: Int, height: Int) {
    let hud = SplashOverlay(model: model, captions: true, send: { _ in })
    lay(hud, over: &bytes, width: width, height: height)
  }
}
#endif
