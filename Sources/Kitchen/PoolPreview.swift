#if os(macOS)
import MetalKit
import SwiftUI

/// A patient player for the walkthrough. --alternate visits the far end first,
/// takes the coin and leaves without asking at the desk.
@MainActor public final class PoolPreview {
  private let renderer: PoolRenderer
  private let alternate: Bool
  private var model: PoolSequence
  private var quiet: Double?
  public var device: MTLDevice { renderer.device }
  public var place: String { model.step.rawValue }

  public init(alternate: Bool) throws {
    self.alternate = alternate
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
    case .question: return wait > 3.15 ? .walk : nil
    case .window:
      if model.both { return .photo }
      if model.seen || alternate && model.progress.seen.isEmpty && model.window == .near {
        return wait > 3 ? .walk : nil
      }
      if !alternate && model.window == .near && !model.progress.wiped.contains(.near) { return nil }
      return wait > 4 ? .read : nil
    case .photograph: return wait > 7.4 ? .point : nil
    case .ladder: return wait > 3.2 ? (model.window == .near ? .point : .walk) : nil
    case .matched: return wait > 3.55 ? (alternate ? .leave : .desk) : nil
    case .outside: return wait > 4.5 ? .answer(alternate ? .belt : .think) : nil
    default: return nil
    }
  }

  public func advance(to time: Double) {
    while !model.finished && model.now < time-1e-6 {
      if let action = next() {
        model.act(action)
        quiet = nil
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
