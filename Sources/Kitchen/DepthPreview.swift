#if os(macOS)
import SwiftUI

/// The same thread, newspaper, clock and taps as on the phone. The preview
/// reader takes a closer look at the photograph before returning to Elin.
@MainActor public struct DepthPreview {
  private var model = DepthSequence(.init(chapter: nil))
  private var taps: [(Double, DepthChoice)] = [
    (6.5, .open), (16, .enlarge), (22, .closePhoto), (31, .back), (41, .send), (60, .away)
  ]
  private var redraw = true
  public init() {}

  public mutating func advance(to time: Double) {
    while model.now < time-1e-6 {
      if model.moving { redraw = true }
      model.advance(by: min(1.0/30, time-model.now))
      if let (when, action) = taps.first, model.now >= when-1e-6 {
        model.act(action)
        taps.removeFirst()
        redraw = true
      }
    }
  }

  public var ended: Bool { model.ended }
  public var place: String {
    model.enlarged ? "photograph" : model.reading ? "article" : model.step.rawValue
  }
  public var soundtrack: [String] {
    var rows: [String] = []
    if model.step != .end {
      rows.append("\(model.now) Room 0 \(DepthSequence.level("Room")) 1")
    }
    if let cue = model.cue {
      // Keep the entire attack of a ping that falls between two frames.
      let at = model.now - cue.since < 1.0/30 ? cue.since : model.now
      rows.append("\(at) \(cue.name) \(cue.since) \(DepthSequence.level(cue.name)) 0")
    }
    return rows
  }

  public mutating func draw(_ bytes: inout Data, width: Int, height: Int) {
    guard redraw else { return }
    let overlay = DepthOverlay(model: model, send: { _ in }, options: .constant(false))
    lay(overlay, over: &bytes, width: width, height: height)
    redraw = false
  }
}
#endif
