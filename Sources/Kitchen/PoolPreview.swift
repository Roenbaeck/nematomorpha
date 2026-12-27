#if os(macOS)
import MetalKit
import SwiftUI

/// A patient player for the walkthrough. --alternate reads the deep end first,
/// replays the eyewitness account, takes the coin and leaves without asking at the desk.
@MainActor public final class PoolPreview {
  private let renderer: PoolRenderer
  private let alternate: Bool
  private let look: SIMD2<Float>?
  private var model: PoolSequence
  private var replayed = false
  private var quiet: Double?
  public var device: MTLDevice { renderer.device }
  public var place: String { model.step.rawValue }

  /// `look` holds her head turned as far to the right and up, in radians, wherever she can look about.
  public init(alternate: Bool, look: SIMD2<Float>? = nil) throws {
    self.alternate = alternate
    self.look = look
    renderer = try PoolRenderer()
    model = try PoolSequence(script: Line.load("Pool/Lines.json"))
  }

  private func next() -> PoolChoice? {
    guard model.ready else { quiet = nil; return nil }
    if quiet == nil { quiet = model.now }
    let wait = model.now - (quiet ?? model.now)
    guard wait > 1.94 else { return nil }
    switch model.step {
    case .stop: return wait > 6.7 ? .phone : nil
    case .texts: return wait > 6.1 ? .approach : nil
    case .doors:
      if model.comparing { return wait > 5.2 ? .lower : nil }
      return wait > 3.8 ? (model.progress.compared ? .enter : .compare) : nil
    case .still: return wait > 5.4 ? .closer : nil
    case .closer: return !model.called ? (wait > 7 ? .call : nil) : .turn
    case .machine:
      if !model.speakingToElin { return wait > 3 ? .talk : nil }
      return wait > 3.4 ? (alternate ? .pocket : .offer) : nil
    case .pocket: return .coin
    case .drink, .change: return .ask
    case .interview: return wait > 3.2 ? .play : nil
    case .heard: return wait > 3.15 ? .walk : nil
    case .window:
      if model.window == .near { return wait > 3.2 ? .walk : nil }
      if model.canFollow {
        if alternate && !replayed { replayed = true; return .play }
        return wait > 3 ? .follow : nil
      }
      if alternate && model.numberAvailable { return wait > 3 ? .read : nil }
      if !model.progress.foundBlocks { return wait > 3.4 ? .blocks : nil }
      return model.numberAvailable && wait > 2.8 ? .read : nil
    case .destination: return model.numberAvailable && wait > 2.9 ? .read : nil
    case .matched: return wait > 3.55 ? (alternate ? .leave : .desk) : nil
    case .outside: return wait > 3 ? .tomas : nil
    case .memory: return wait > 3.5 ? .answer(alternate ? .belt : .think) : nil
    default: return nil
    }
  }

  public func advance(to time: Double) {
    while !model.finished && model.now < time-1e-6 {
      if let action = next() {
        model.act(action)
        quiet = nil
      }
      if let look, model.canLook, simd_distance(look, model.aim) > 0.001 {
        model.act(.look(look-model.aim))
        model.act(.rest)
      }
      model.advance(by: min(1.0/30, time-model.now))
    }
  }

  public var soundtrack: [String] {
    model.heard.map { voice in
      let loop = PoolSequence.loops.contains(voice.name) ? 1 : 0
      return "\(model.now) \(PoolSequence.file(voice.name)) \(voice.since) \(model.level(voice.name)) \(loop)"
    }
  }

  public func render(into texture: MTLTexture) throws { try renderer.render(into: texture, shot: model.shot) }

  public func overlay(_ bytes: inout Data, width: Int, height: Int) {
    let hud = PoolOverlay(model: model, views: renderer.views, captions: true, send: { _ in })
    lay(hud, over: &bytes, width: width, height: height)
  }
}
#endif
