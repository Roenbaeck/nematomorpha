import CoreGraphics
import CoreText
import Foundation
import Metal
import SwiftUI

/// What Elin's phone shows. The same page always looks the same, so it is only drawn once.
enum PhonePage: Hashable, Sendable {
  /// Whom she has called, and when.
  case recents
  /// Sara's message. `step` is how far it has played, in fortieths.
  case message(step: Int, playing: Bool)
  /// What Johan wrote on Friday.
  case thread
  /// The two she can ring.
  case names
  /// A call. Without seconds nobody has answered yet.
  case call(String, seconds: Int?)
  /// The call is over.
  case ended(String)
  /// Maj's pictures of the pier, small, while she hands her phone over.
  case album
  static let steps = 40

  /// The page that follows by itself, if nobody does anything.
  var next: PhonePage? {
    switch self {
    case .message(let step, true) where step < Self.steps: .message(step: step + 1, playing: true)
    case .call(let name, let seconds): .call(name, seconds: seconds.map { $0 + 1 } ?? 0)
    default: nil
    }
  }
}

/// The end of what the three of them have written, as it is on Monday morning.
struct GroupThread {
  let day: String?
  let time, from: String
  let rows: [String]
  /// How wide the bubble is on the page.
  var wide = 300
  var words: String { rows.joined(separator: " ") }
  static let last = [
    GroupThread(day: "Friday", time: "20:22", from: "Johan", rows: ["Did either of you see", "fishing line under there?"]),
    GroupThread(day: nil, time: "20:26", from: "Elin", rows: ["I didn’t. I’ll ask."], wide: 292),
    GroupThread(day: "Saturday", time: "17:03", from: "Elin", rows: ["How are you both today?"], wide: 388),
    GroupThread(day: "Sunday", time: "11:48", from: "Elin", rows: ["Did you get any sleep?"], wide: 366),
  ]
}

/// Draws the pages. They are kept on their side, as the film on the same phone is.
final class PhonePages {
  static let wide = 576, tall = 1024
  private let desk: Desk
  private let queue = DispatchQueue(label: "nematomorpha.pages", qos: .userInitiated)
  /// What the phone showed in the last picture.
  private var shown: MTLTexture?

  init(_ device: MTLDevice) throws { desk = try Desk(device) }

  /// Drawing a page takes a third of the time there is for a picture. While the scene plays, the picture
  /// therefore never waits for one: the page before it stays for another picture or two, and the next one is
  /// begun ahead of time. A picture that is saved waits, so that it always looks the same.
  func texture(_ page: PhonePage, waits: Bool) throws -> MTLTexture {
    let texture: MTLTexture
    if let found = desk.find(page) {
      texture = found
    } else if let shown, !waits {
      order(page)
      texture = shown
    } else {
      texture = try desk.draw(page)
    }
    if !waits, let next = page.next { order(next) }
    shown = texture
    return texture
  }

  private func order(_ page: PhonePage) {
    guard desk.takes(page) else { return }
    queue.async { [desk] in
      // A page that cannot be drawn now is asked for again with the next picture.
      _ = try? desk.draw(page)
    }
  }

  /// Where the pages are drawn and lie ready. Pictures and pages come from different threads.
  private final class Desk: @unchecked Sendable {
    private let device: MTLDevice
    private let queue: MTLCommandQueue
    private let lock = NSLock()
    private var ready: [(page: PhonePage, texture: MTLTexture)] = []
    private var begun: Set<PhonePage> = []

    init(_ device: MTLDevice) throws {
      guard let queue = device.makeCommandQueue() else { throw CocoaError(.fileReadUnknown) }
      self.device = device
      self.queue = queue
    }

    func find(_ page: PhonePage) -> MTLTexture? {
      lock.withLock { ready.first { $0.page == page }?.texture }
    }
    /// Whether the page has to be drawn, and nobody has begun it.
    func takes(_ page: PhonePage) -> Bool {
      lock.withLock { !ready.contains { $0.page == page } && begun.insert(page).inserted }
    }

    func draw(_ page: PhonePage) throws -> MTLTexture {
      defer { _ = lock.withLock { begun.remove(page) } }
      let w = PhonePages.tall, h = PhonePages.wide
      let about = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: true)
      guard let texture = device.makeTexture(descriptor: about), let command = queue.makeCommandBuffer(),
        let blit = command.makeBlitCommandEncoder()
      else { throw CocoaError(.fileReadUnknown) }
      let pixels = try PhonePages.pixels(page)
      pixels.withUnsafeBytes {
        texture.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: $0.baseAddress!, bytesPerRow: w * 4)
      }
      blit.generateMipmaps(for: texture)
      blit.endEncoding()
      command.commit()
      // The scene is drawn from another queue, which knows nothing of this one.
      command.waitUntilCompleted()
      lock.withLock {
        // A call changes its page every second. What was shown long ago is drawn again if need be.
        if ready.count >= 8 { ready.removeFirst() }
        ready.append((page, texture))
      }
      return texture
    }
  }

  /// The top of the page is at the left edge.
  static func pixels(_ page: PhonePage, upright: Bool = false) throws -> [UInt32] {
    let w = upright ? wide : tall, h = upright ? tall : wide
    var pixels = [UInt32](repeating: 0, count: w * h)
    try pixels.withUnsafeMutableBytes { raw in
      guard let space = CGColorSpace(name: CGColorSpace.sRGB), let g = CGContext(
        data: raw.baseAddress, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: space,
        bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)
      else { throw CocoaError(.fileReadUnknown) }
      if !upright {
        // Right on the page is up in the picture, and down on the page is right.
        g.concatenate(CGAffineTransform(a: 0, b: 1, c: -1, d: 0, tx: CGFloat(w), ty: 0))
      }
      PageArtist(g: g).draw(page)
    }
    return pixels
  }
}

/// Measures are those of a phone 576 wide and 1024 high, from its upper left corner.
private struct PageArtist {
  let g: CGContext
  private static let width = CGFloat(PhonePages.wide), height = CGFloat(PhonePages.tall)
  private var width: CGFloat { Self.width }
  private let white = CGColor(srgbRed: 0.95, green: 0.96, blue: 0.95, alpha: 1)
  private let dim = CGColor(srgbRed: 0.62, green: 0.67, blue: 0.68, alpha: 1)
  private let line = CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 0.13)
  private let field = CGColor(srgbRed: 0.145, green: 0.185, blue: 0.197, alpha: 1)
  private let green = CGColor(srgbRed: 0.29, green: 0.66, blue: 0.42, alpha: 1)
  private let red = CGColor(srgbRed: 0.80, green: 0.25, blue: 0.22, alpha: 1)
  private let sand = CGColor(srgbRed: 0.96, green: 0.81, blue: 0.56, alpha: 1)

  private enum Side { case left, middle, right }
  private func rect(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) -> CGRect {
    CGRect(x: x, y: Self.height - y - h, width: w, height: h)
  }
  private func box(_ r: CGRect, round: CGFloat, _ colour: CGColor) {
    g.setFillColor(colour)
    g.addPath(CGPath(roundedRect: r, cornerWidth: min(round, r.width / 2), cornerHeight: min(round, r.height / 2), transform: nil))
    g.fillPath()
  }
  /// `y` is where the letters stand.
  private func text(_ words: String, _ x: CGFloat, _ y: CGFloat, size: CGFloat, bold: Bool = false, _ colour: CGColor, _ side: Side = .left) {
    let font = CTFontCreateUIFontForLanguage(bold ? .emphasizedSystem : .system, size, nil) ?? CTFontCreateWithName("Helvetica" as CFString, size, nil)
    let made = NSAttributedString(string: words, attributes: [
      .init(kCTFontAttributeName as String): font, .init(kCTForegroundColorAttributeName as String): colour,
    ])
    let row = CTLineCreateWithAttributedString(made)
    let long = CGFloat(CTLineGetTypographicBounds(row, nil, nil, nil))
    g.textPosition = CGPoint(x: x - (side == .left ? 0 : side == .middle ? long / 2 : long), y: Self.height - y)
    CTLineDraw(row, g)
  }
  private func portrait(_ name: String, _ x: CGFloat, _ y: CGFloat, _ size: CGFloat) {
    let colour = name == "Sara"
      ? CGColor(srgbRed: 0.42, green: 0.36, blue: 0.52, alpha: 1) : CGColor(srgbRed: 0.25, green: 0.43, blue: 0.47, alpha: 1)
    box(rect(x - size / 2, y - size / 2, size, size), round: size, colour)
    text(String(name.prefix(1)), x, y + size * 0.17, size: size * 0.48, white, .middle)
  }
  /// A receiver, lying down or lifted.
  private func receiver(_ x: CGFloat, _ y: CGFloat, _ size: CGFloat, turned: CGFloat, _ colour: CGColor) {
    g.saveGState()
    g.translateBy(x: x, y: Self.height - y)
    g.rotate(by: turned)
    g.setStrokeColor(colour)
    g.setLineCap(.round)
    g.setLineWidth(size * 0.17)
    g.addArc(center: CGPoint(x: 0, y: -size * 0.42), radius: size * 0.52, startAngle: .pi * 0.80, endAngle: .pi * 0.20, clockwise: true)
    g.strokePath()
    g.setLineWidth(size * 0.27)
    for side in [-1.0, 1.0] {
      g.move(to: CGPoint(x: side * size * 0.40, y: -size * 0.09))
      g.addLine(to: CGPoint(x: side * size * 0.45, y: -size * 0.17))
    }
    g.strokePath()
    g.restoreGState()
  }
  private func status(_ time: String) {
    text(time, 42, 52, size: 25, bold: true, white)
    for i in 0..<4 { box(rect(438 + CGFloat(i) * 9, 47 - CGFloat(i) * 5, 6, 6 + CGFloat(i) * 5), round: 2, i < 3 ? white : dim) }
    g.setStrokeColor(dim)
    g.setLineWidth(2)
    g.addPath(CGPath(roundedRect: rect(486, 32, 42, 21), cornerWidth: 6, cornerHeight: 6, transform: nil))
    g.strokePath()
    box(rect(490, 36, 21, 13), round: 3, white)
  }

  func draw(_ page: PhonePage) {
    g.setFillColor(CGColor(srgbRed: 0.055, green: 0.078, blue: 0.086, alpha: 1))
    g.fill(CGRect(x: 0, y: 0, width: Self.width, height: Self.height))
    switch page {
    case .recents: recents()
    case .message(let step, let playing): message(step, playing)
    case .thread: thread()
    case .names: names()
    case .call(let name, let seconds): call(name, seconds)
    case .ended(let name): ended(name)
    case .album: album()
    }
  }

  private func recents() {
    status("10:46")
    text("Recent", 42, 132, size: 48, bold: true, white)
    let calls = [
      ("Johan", "Today, 10:21"), ("Johan", "Today, 08:52"), ("Sara", "Yesterday, 18:40"), ("Sara", "Yesterday, 12:05"),
    ]
    for (i, call) in calls.enumerated() {
      let y = 226 + CGFloat(i) * 136
      portrait(call.0, 88, y, 82)
      text(call.0, 154, y - 3, size: 34, bold: true, white)
      text("No answer · " + call.1, 154, y + 34, size: 24, dim)
      box(rect(154, y + 66, 380, 1.5), round: 0, line)
    }
  }

  private func message(_ step: Int, _ playing: Bool) {
    status("10:48")
    text("‹", 40, 128, size: 58, dim)
    text("Voice message", width / 2, 124, size: 30, bold: true, white, .middle)
    portrait("Sara", width / 2, 296, 176)
    text("Sara", width / 2, 448, size: 46, bold: true, white, .middle)
    text("22 August, 08:47", width / 2, 492, size: 27, dim, .middle)
    // How loud it is from one moment to the next, which is all one sees of a voice.
    let bars = PhonePage.steps, gap = (width - 108) / CGFloat(bars)
    for i in 0..<bars {
      let t = Double(i)
      let high = 14 + 92 * abs(sin(t * 0.93) * sin(t * 0.37 + 1.1) * cos(t * 0.121)) * (i == 21 || i == 22 ? 0.2 : 1)
      box(rect(54 + CGFloat(i) * gap, 610 - high / 2, gap * 0.52, high), round: 4, i < step ? sand : dim.copy(alpha: 0.6)!)
    }
    box(rect(width / 2 - 68, 730, 136, 136), round: 68, sand)
    let ink = CGColor(srgbRed: 0.05, green: 0.07, blue: 0.075, alpha: 1)
    if playing {
      box(rect(width / 2 - 29, 767, 19, 62), round: 5, ink)
      box(rect(width / 2 + 10, 767, 19, 62), round: 5, ink)
    } else {
      g.setFillColor(ink)
      g.move(to: CGPoint(x: width / 2 - 21, y: Self.height - 764))
      g.addLine(to: CGPoint(x: width / 2 - 21, y: Self.height - 832))
      g.addLine(to: CGPoint(x: width / 2 + 36, y: Self.height - 798))
      g.closePath()
      g.fillPath()
    }
  }

  /// The group has no title, only their first names. Nobody has answered her since Friday.
  private func thread() {
    status("10:47")
    for (i, name) in ["Sara", "Johan"].enumerated() { portrait(name, 66 + CGFloat(i) * 38, 112, 60) }
    text("Elin, Johan, Sara", 152, 123, size: 31, bold: true, white)
    box(rect(0, 162, width, 1.5), round: 0, line)
    var y: CGFloat = 206
    for one in GroupThread.last {
      if let day = one.day {
        text(day + " " + one.time, width / 2, y + 8, size: 21, dim, .middle)
        y += 32
      }
      let mine = one.from == "Elin", rows = one.rows, high = CGFloat(rows.count) * 40 + 36 + (mine ? 0 : 30)
      let wide = mine ? CGFloat(one.wide) : 412
      box(rect(mine ? width - 36 - wide : 36, y, wide, high), round: 32, mine ? CGColor(srgbRed: 0.105, green: 0.385, blue: 0.465, alpha: 1) : field)
      if !mine { text(one.from, 62, y + 34, size: 20, bold: true, sand) }
      for (k, row) in rows.enumerated() {
        text(row, mine ? width - 10 - wide : 62, y + (mine ? 47 : 76) + CGFloat(k) * 40, size: 30, white)
      }
      y += high + 34
    }
    box(rect(36, 930, 504, 62), round: 31, field)
    text("Message", 68, 970, size: 26, dim)
  }

  private func names() {
    status("10:58")
    text("Contacts", 42, 132, size: 48, bold: true, white)
    for (i, name) in ["Johan", "Sara"].enumerated() {
      let y = 262 + CGFloat(i) * 178
      box(rect(30, y - 74, width - 60, 148), round: 34, field)
      portrait(name, 108, y, 96)
      text(name, 186, y + 13, size: 40, bold: true, white)
      box(rect(438, y - 40, 80, 80), round: 40, green)
      receiver(478, y + 4, 40, turned: .pi * 0.72, white)
    }
  }

  private func call(_ name: String, _ seconds: Int?) {
    status(name == "Sara" ? "11:01" : "11:03")
    portrait(name, width / 2, 268, 196)
    text(name, width / 2, 440, size: 54, bold: true, white, .middle)
    text(seconds.map { String(format: "%02d:%02d", $0 / 60, $0 % 60) } ?? "Calling…", width / 2, 492, size: 30, dim, .middle)
    // The sound comes from the loudspeaker.
    box(rect(width / 2 - 58, 592, 116, 116), round: 58, white)
    let ink = CGColor(srgbRed: 0.05, green: 0.07, blue: 0.075, alpha: 1), x = width / 2 - 14, y = Self.height - 650
    g.setFillColor(ink)
    g.addLines(between: [
      CGPoint(x: x - 20, y: y - 9), CGPoint(x: x - 20, y: y + 9), CGPoint(x: x - 7, y: y + 9), CGPoint(x: x + 9, y: y + 23),
      CGPoint(x: x + 9, y: y - 23), CGPoint(x: x - 7, y: y - 9),
    ])
    g.fillPath()
    g.setStrokeColor(ink)
    g.setLineWidth(5)
    g.setLineCap(.round)
    for r in [15.0, 27.0] {
      g.addArc(center: CGPoint(x: x + 11, y: y), radius: r, startAngle: -0.8, endAngle: 0.8, clockwise: false)
      g.strokePath()
    }
    text("Speaker", width / 2, 744, size: 23, dim, .middle)
    box(rect(width / 2 - 62, 812, 124, 124), round: 62, red)
    receiver(width / 2, 868, 62, turned: 0, white)
  }

  private func album() {
    status("10:52")
    text("Pier", 42, 132, size: 48, bold: true, white)
    for (i, name) in ["Ladder", "Board", "Knot"].enumerated() {
      let at = rect(30, 176 + CGFloat(i) * 262, width - 60, 246)
      g.saveGState()
      g.addPath(CGPath(roundedRect: at, cornerWidth: 18, cornerHeight: 18, transform: nil))
      g.clip()
      if let picture = AskingFiles.picture(name) {
        let high = at.width * CGFloat(picture.height) / CGFloat(picture.width)
        g.draw(picture, in: CGRect(x: at.minX, y: at.midY - high / 2, width: at.width, height: high))
      } else {
        g.setFillColor(field)
        g.fill(at)
      }
      g.restoreGState()
    }
  }

  private func ended(_ name: String) {
    status(name == "Sara" ? "11:02" : "11:04")
    portrait(name, width / 2, 268, 196)
    text(name, width / 2, 440, size: 54, bold: true, white, .middle)
    text("Call ended", width / 2, 492, size: 30, dim, .middle)
  }
}

/// The same pages for a test or a sheet of pictures.
enum PhonePicture {
  static func image(_ page: PhonePage) throws -> CGImage {
    let w = PhonePages.wide, h = PhonePages.tall
    let bytes = try PhonePages.pixels(page, upright: true).withUnsafeBytes { Data($0) }
    guard let provider = CGDataProvider(data: bytes as CFData), let space = CGColorSpace(name: CGColorSpace.sRGB),
      let image = CGImage(
        width: w, height: h, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: w * 4, space: space,
        bitmapInfo: [.byteOrder32Little, .init(rawValue: CGImageAlphaInfo.noneSkipFirst.rawValue)], provider: provider,
        decode: nil, shouldInterpolate: true, intent: .defaultIntent)
    else { throw CocoaError(.fileReadCorruptFile) }
    return image
  }
}
