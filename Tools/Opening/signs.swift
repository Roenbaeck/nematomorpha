// Paints every sign, label and cloth on the beach into one sheet, Signs.jpg.
// swift Tools/Opening/signs.swift <output.jpg>
import AppKit

let side = 2048
// The third scene has the rows below 2048. sheet() in pier.py knows how tall the whole is.
let tall = 2560
let space = CGColorSpace(name: CGColorSpace.sRGB)!
let sheet = CGContext(
  data: nil, width: side, height: tall, bitsPerComponent: 8, bytesPerRow: 0, space: space,
  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
sheet.translateBy(x: 0, y: CGFloat(tall))
sheet.scaleBy(x: 1, y: -1)
NSGraphicsContext.current = NSGraphicsContext(cgContext: sheet, flipped: true)

struct Dice: RandomNumberGenerator {
  var state: UInt64
  mutating func next() -> UInt64 {
    state &+= 0x9E37_79B9_7F4A_7C15
    var z = state
    z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
    z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
    return z ^ (z >> 31)
  }
}
var dice = Dice(state: 1840)
func any(_ a: Double, _ b: Double) -> CGFloat { CGFloat(Double.random(in: a...b, using: &dice)) }
func ink(_ hex: Int, _ alpha: CGFloat = 1) -> NSColor {
  NSColor(
    srgbRed: CGFloat(hex >> 16 & 255) / 255, green: CGFloat(hex >> 8 & 255) / 255,
    blue: CGFloat(hex & 255) / 255, alpha: alpha)
}
func fill(_ r: CGRect, _ c: NSColor) {
  c.setFill()
  NSBezierPath(rect: r).fill()
}
func oval(_ x: CGFloat, _ y: CGFloat, _ r: CGFloat, _ c: NSColor) {
  c.setFill()
  NSBezierPath(ovalIn: CGRect(x: x - r, y: y - r, width: 2 * r, height: 2 * r)).fill()
}
func round(_ r: CGRect, _ q: CGFloat, _ c: NSColor) {
  c.setFill()
  NSBezierPath(roundedRect: r, xRadius: q, yRadius: q).fill()
}
func shape(_ pts: [(CGFloat, CGFloat)], _ c: NSColor) {
  let p = NSBezierPath()
  for (i, q) in pts.enumerated() {
    i == 0 ? p.move(to: CGPoint(x: q.0, y: q.1)) : p.line(to: CGPoint(x: q.0, y: q.1))
  }
  p.close()
  c.setFill()
  p.fill()
}
func stroke(_ pts: [(CGFloat, CGFloat)], _ w: CGFloat, _ c: NSColor) {
  let p = NSBezierPath()
  for (i, q) in pts.enumerated() {
    i == 0 ? p.move(to: CGPoint(x: q.0, y: q.1)) : p.line(to: CGPoint(x: q.0, y: q.1))
  }
  p.lineWidth = w
  p.lineCapStyle = .round
  p.lineJoinStyle = .round
  c.setStroke()
  p.stroke()
}
enum Align { case left, centre, right }
func text(
  _ s: String, _ x: CGFloat, _ y: CGFloat, _ size: CGFloat, _ c: NSColor,
  font: String = "Gill Sans", align: Align = .centre, spread: CGFloat = 0
) {
  let f = NSFont(name: font, size: size) ?? .boldSystemFont(ofSize: size)
  let t = NSAttributedString(string: s, attributes: [.font: f, .foregroundColor: c, .kern: spread])
  let w = t.size().width - spread
  let left = align == .left ? x : align == .centre ? x - w / 2 : x - w
  t.draw(at: CGPoint(x: left, y: y - f.ascender + f.capHeight / 2))
}
/// Draws in the tile's own coordinates, from its top left corner.
func tile(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ draw: (CGFloat, CGFloat) -> Void) {
  sheet.saveGState()
  sheet.clip(to: CGRect(x: x, y: y, width: w, height: h))
  sheet.translateBy(x: CGFloat(x), y: CGFloat(y))
  draw(CGFloat(w), CGFloat(h))
  sheet.restoreGState()
}
/// Brush marks, sun bleaching and dirt.
func age(_ w: CGFloat, _ h: CGFloat, upright: Bool, count: Int, strength: CGFloat) {
  for _ in 0..<count {
    let light = Bool.random(using: &dice)
    let c = (light ? NSColor.white : ink(0x3A2C1C)).withAlphaComponent(strength * any(0.2, 1))
    if upright {
      let x = any(0, Double(w)), y = any(-60, Double(h)), l = any(30, 260)
      stroke([(x, y), (x + any(-2, 2), y + l)], any(0.6, 3.2), c)
    } else {
      let x = any(-60, Double(w)), y = any(0, Double(h)), l = any(40, 300)
      stroke([(x, y), (x + l, y + any(-2, 2))], any(0.6, 3), c)
    }
  }
}
func chips(_ w: CGFloat, _ h: CGFloat, _ count: Int, _ c: NSColor, edge: CGFloat = 14) {
  for _ in 0..<count {
    let along = any(0, 1), deep = any(0, 1) * any(0, 1) * edge
    let p: (CGFloat, CGFloat)
    switch Int.random(in: 0..<4, using: &dice) {
    case 0: p = (along * w, deep)
    case 1: p = (along * w, h - deep)
    case 2: p = (deep, along * h)
    default: p = (w - deep, along * h)
    }
    let r = any(1, 4.5)
    shape((0..<6).map { k in
      let a = CGFloat(k) * .pi / 3, q = r * any(0.5, 1.3)
      return (p.0 + q * cos(a) * 1.4, p.1 + q * sin(a))
    }, c)
  }
}

fill(CGRect(x: 0, y: 0, width: side, height: tall), ink(0x8A8172))

// The name over the hatch, lettered by hand on two boards.
tile(0, 0, 1024, 160) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xEFE6CC))
  age(w, h, upright: false, count: 240, strength: 0.10)
  fill(CGRect(x: 0, y: 79, width: w, height: 2.4), ink(0x6E5F48, 0.7))
  let frame = NSBezierPath(rect: CGRect(x: 13, y: 13, width: w - 26, height: h - 26))
  frame.lineWidth = 5
  ink(0x1E4A3C).setStroke()
  frame.stroke()
  text("KIOSK", w / 2 + 4, h / 2 + 5, 118, ink(0x9A8F74, 0.55), font: "Rockwell-Bold", spread: 52)
  text("KIOSK", w / 2, h / 2 + 1, 118, ink(0x1A4437), font: "Rockwell-Bold", spread: 52)
  for x in [92.0, 932.0] {
    let c = CGFloat(x)
    shape((0..<10).map { k in
      let a = CGFloat(k) * .pi / 5 - .pi / 2, r: CGFloat = k % 2 == 0 ? 22 : 9
      return (c + r * cos(a), h / 2 + r * sin(a))
    }, ink(0xC8472F))
  }
  chips(w, h, 60, ink(0xA59A82), edge: 9)
}

// The serving hatch: ten boards, yellow paint and a sun.
tile(0, 160, 1024, 544) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xF2B01C))
  for k in 0..<10 {
    fill(CGRect(x: CGFloat(k) * w / 10, y: 0, width: w / 10, height: h),
      (k * 7 % 3 == 0 ? NSColor.white : ink(0xA85A00)).withAlphaComponent(any(0.02, 0.10)))
  }
  age(w, h, upright: true, count: 520, strength: 0.09)
  let x = w / 2, y = h / 2 + 4
  for k in 0..<16 {
    let a = CGFloat(k) * .pi / 8 + any(-0.02, 0.02)
    let long: CGFloat = k % 2 == 0 ? 246 : 214
    func at(_ r: CGFloat, _ q: CGFloat) -> (CGFloat, CGFloat) {
      (x + r * cos(a) - q * sin(a), y + r * sin(a) + q * cos(a))
    }
    shape([at(170, -17), at(171, 15), at(long, 5), at(long + 2, -4)], ink(0xFFF3C4))
    stroke([at(172, 15), at(long, 6)], 2.4, ink(0xD9701A, 0.8))
  }
  oval(x, y, 151, ink(0xD9701A))
  oval(x, y, 145, ink(0xFFF1BE))
  oval(x - 12, y - 14, 122, ink(0xFFF8DA, 0.8))
  for k in 1..<10 {
    let c = CGFloat(k) * w / 10
    fill(CGRect(x: c - 2.2, y: 0, width: 4.4, height: h), ink(0x6A3F06, 0.72))
    fill(CGRect(x: c + 2.2, y: 0, width: 1.6, height: h), ink(0xFFE39A, 0.6))
  }
  age(w, h, upright: true, count: 260, strength: 0.07)
  for _ in 0..<70 {
    let q = CGFloat(Int.random(in: 0...10, using: &dice)) * w / 10
    let b = h - any(0, 1) * any(0, 70)
    shape([(q - any(1, 6), b), (q + any(1, 7), b - any(2, 9)), (q + any(1, 5), b + any(6, 20))],
      ink(0x9C8A6B, 0.85))
  }
  chips(w, h, 150, ink(0x9A8868), edge: 20)
}

func cone(_ x: CGFloat, _ y: CGFloat, _ s: CGFloat, _ scoops: [Int]) {
  shape([(x - 17 * s, y), (x + 17 * s, y), (x, y + 58 * s)], ink(0xD9973F))
  for k in 0..<4 {
    let u = CGFloat(k) * 9 * s
    stroke([(x - 17 * s + u, y + 1), (x + u * 0.35, y + 46 * s - u)], 1.2 * s, ink(0xA9682A, 0.7))
    stroke([(x + 17 * s - u, y + 1), (x - u * 0.35, y + 46 * s - u)], 1.2 * s, ink(0xA9682A, 0.7))
  }
  for (k, c) in scoops.enumerated() {
    oval(x, y - 9 * s - CGFloat(k) * 20 * s, 18 * s, ink(c))
    oval(x - 6 * s, y - 15 * s - CGFloat(k) * 20 * s, 6 * s, ink(0xFFFFFF, 0.35))
  }
}
func lolly(_ x: CGFloat, _ y: CGFloat, _ s: CGFloat, _ a: Int, _ b: Int) {
  round(CGRect(x: x - 4 * s, y: y + 26 * s, width: 8 * s, height: 30 * s), 3 * s, ink(0xD8B27A))
  round(CGRect(x: x - 16 * s, y: y - 34 * s, width: 32 * s, height: 66 * s), 15 * s, ink(a))
  sheet.saveGState()
  NSBezierPath(rect: CGRect(x: x - 20 * s, y: y - 4 * s, width: 40 * s, height: 60 * s)).addClip()
  round(CGRect(x: x - 16 * s, y: y - 34 * s, width: 32 * s, height: 66 * s), 15 * s, ink(b))
  sheet.restoreGState()
  round(CGRect(x: x - 10 * s, y: y - 26 * s, width: 5 * s, height: 44 * s), 2.5 * s, ink(0xFFFFFF, 0.35))
}
func sandwich(_ x: CGFloat, _ y: CGFloat, _ s: CGFloat) {
  round(CGRect(x: x - 30 * s, y: y - 20 * s, width: 60 * s, height: 15 * s), 4 * s, ink(0x4A2B1A))
  fill(CGRect(x: x - 28 * s, y: y - 6 * s, width: 56 * s, height: 16 * s), ink(0xFFF4DC))
  round(CGRect(x: x - 30 * s, y: y + 9 * s, width: 60 * s, height: 15 * s), 4 * s, ink(0x4A2B1A))
}
func cup(_ x: CGFloat, _ y: CGFloat, _ s: CGFloat, _ c: Int, _ label: Int) {
  oval(x, y - 10 * s, 25 * s, ink(c))
  shape([(x - 28 * s, y - 6 * s), (x + 28 * s, y - 6 * s), (x + 20 * s, y + 34 * s), (x - 20 * s, y + 34 * s)], ink(label))
  fill(CGRect(x: x - 24 * s, y: y + 6 * s, width: 48 * s, height: 9 * s), ink(0xFFFFFF, 0.8))
}

// Ice cream poster, faded by a summer in the sun.
tile(1024, 0, 512, 736) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xF7F3E6))
  fill(CGRect(x: 0, y: 0, width: w, height: 138), ink(0x2F86A8))
  text("GLASS", w / 2, 72, 104, ink(0xFFF6DA), font: "Futura-CondensedExtraBold", spread: 8)
  let price = ["15:-", "22:-", "28:-", "18:-", "25:-", "30:-", "20:-", "24:-", "32:-"]
  for r in 0..<3 {
    for c in 0..<3 {
      let x = 90 + CGFloat(c) * 166, y = 232 + CGFloat(r) * 190
      switch r * 3 + c {
      case 0: lolly(x, y, 1.12, 0xE8473A, 0xF6A733)
      case 1: cone(x, y - 2, 1.18, [0xF7ECD2, 0xE98AA0])
      case 2: sandwich(x, y, 1.25)
      case 3: lolly(x, y, 1.12, 0x5B3420, 0x5B3420)
      case 4: cup(x, y, 1.15, 0xF7ECD2, 0xD2503A)
      case 5: cone(x, y - 2, 1.18, [0x6B4228, 0xF7ECD2])
      case 6: lolly(x, y, 1.12, 0x7FC47A, 0xF4E04E)
      case 7: cup(x, y, 1.15, 0xE98AA0, 0x2F86A8)
      default: cone(x, y - 2, 1.18, [0x9FD8B4, 0xE98AA0])
      }
      round(CGRect(x: x - 37, y: y + 74, width: 74, height: 32), 9, ink(0xF4C63A))
      text(price[r * 3 + c], x, y + 91, 26, ink(0x3A2A1A), font: "Futura-Bold")
    }
  }
  fill(CGRect(x: 0, y: h - 14, width: w, height: 14), ink(0x2F86A8))
  age(w, h, upright: true, count: 150, strength: 0.06)
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xFFF2CF, 0.12))
}

// Chalk menu.
tile(1536, 0, 512, 736) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0x23282A))
  for _ in 0..<180 {
    let x = any(0, 512), y = any(0, 736)
    stroke([(x, y), (x + any(-90, 90), y + any(-25, 25))], any(4, 18), ink(0xDDE2DA, 0.022))
  }
  let chalk = ink(0xEFECDD, 0.93)
  text("I dag", w / 2, 74, 82, chalk, font: "Chalkduster")
  stroke([(86, 126), (250, 121), (430, 127)], 5, ink(0xF2C14A, 0.9))
  let rows = [("Kaffe", "20:-"), ("Bulle", "20:-"), ("Korv m. bröd", "25:-"), ("Toast", "35:-"), ("Våffla", "40:-"), ("Läsk", "20:-"), ("Strutar", "fr 25:-")]
  for (k, r) in rows.enumerated() {
    let y = 192 + CGFloat(k) * 66
    text(r.0, 36, y, 38, k == 4 ? ink(0xF2A3B0, 0.95) : chalk, font: "Chalkduster", align: .left)
    text(r.1, w - 34, y, 36, chalk, font: "Chalkduster", align: .right)
  }
  text("Öppet 10–18.30", w / 2, 682, 40, ink(0xF2C14A, 0.95), font: "Chalkduster")
}

// The municipal sign at the foot of the pier.
tile(0, 704, 768, 512) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xF4F4EE))
  fill(CGRect(x: 0, y: 0, width: w, height: 306), ink(0x1D5C8F))
  fill(CGRect(x: 32, y: 52, width: 190, height: 190), ink(0xF8F8F4))
  let blue = ink(0x1D5C8F)
  oval(166, 108, 19, blue)
  stroke([(66, 164), (112, 128), (148, 156), (190, 162)], 20, blue)
  for k in 0..<2 {
    stroke((0...24).map { i in
      let x = 46 + CGFloat(i) * 6.7
      return (x, 192 + CGFloat(k) * 24 + 6 * sin(CGFloat(i) * 0.78))
    }, 10, blue)
  }
  text("Talluddsbadet", 246, 118, 76, .white, font: "GillSans-SemiBold", align: .left)
  text("Kommunal badplats", 248, 202, 44, ink(0xDCE9F2), font: "GillSans", align: .left)
  round(CGRect(x: 32, y: 334, width: 132, height: 70), 8, ink(0xC22F2A))
  text("SOS 112", 98, 370, 30, .white, font: "GillSans-Bold")
  text("Adress: Talluddsvägen", 186, 370, 42, ink(0x24303A), font: "GillSans-SemiBold", align: .left)
  for (k, s) in ["Livboj och räddningsstege finns på bryggan.", "Bada aldrig ensam. Inga hundar 10–18."].enumerated() {
    text(s, 34, 438 + CGFloat(k) * 38, 27, ink(0x3D4A54), font: "GillSans", align: .left)
  }
  age(w, h, upright: true, count: 130, strength: 0.05)
}

// Notices under glass.
tile(768, 736, 512, 480) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xB48C5C))
  for _ in 0..<900 { oval(any(0, 512), any(0, 480), any(0.8, 2.2), ink(0x6E4F2C, 0.35)) }
  func paper(_ x: CGFloat, _ y: CGFloat, _ pw: CGFloat, _ ph: CGFloat, _ turn: CGFloat, _ c: Int, _ head: String, _ hc: Int) {
    sheet.saveGState()
    sheet.translateBy(x: x + pw / 2, y: y + ph / 2)
    sheet.rotate(by: turn)
    fill(CGRect(x: -pw / 2 + 4, y: -ph / 2 + 5, width: pw, height: ph), ink(0x2A1C0C, 0.4))
    fill(CGRect(x: -pw / 2, y: -ph / 2, width: pw, height: ph), ink(c))
    text(head, 0, -ph / 2 + 26, min(25, (pw - 14) / (0.76 * CGFloat(head.count))), ink(hc), font: "GillSans-Bold")
    var line = -ph / 2 + 56
    while line < ph / 2 - 14 {
      stroke([(-pw / 2 + 14, line), (pw / 2 - any(14, 60), line)], 3.4, ink(0x4A4A4A, 0.55))
      line += 13
    }
    oval(0, -ph / 2 + 7, 5, ink(0xC22F2A))
    sheet.restoreGState()
  }
  paper(22, 24, 190, 250, -0.02, 0xF6F3EA, "BADVATTEN", 0x1D5C8F)
  paper(236, 18, 118, 160, 0.03, 0xF9E27A, "SIMSKOLA", 0x7A2F1A)
  paper(372, 30, 122, 170, -0.03, 0xF6F3EA, "FISKEKORT", 0x2F5B34)
  paper(230, 204, 144, 240, 0.01, 0xCFE3EC, "LOPPIS", 0x1D3F5F)
  paper(388, 226, 108, 140, 0.05, 0xF6F3EA, "KATT", 0x4A2A1A)
  paper(34, 300, 172, 150, 0.02, 0xF3C9BE, "SOMMARFEST", 0x8A2A22)
}

// Water temperature, chalked up every morning.
tile(1280, 736, 256, 256) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0x23282A))
  text("Vatten", w / 2, 58, 47, ink(0xEFECDD), font: "Chalkduster")
  text("19°", w / 2 + 8, 158, 112, ink(0x9FD3EA), font: "Chalkduster")
}

// A window with a gathered curtain, seen from outside.
tile(1536, 736, 512, 480) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0x3A3128))
  fill(CGRect(x: 0, y: h * 0.62, width: w, height: h * 0.38), ink(0x2A231D))
  oval(w * 0.62, h * 0.28, 60, ink(0xF2C98A, 0.25))
  oval(w * 0.62, h * 0.28, 26, ink(0xFFE2B0, 0.6))
  for s in 0..<2 {
    for k in 0..<13 {
      let u = CGFloat(k) / 13
      let x0 = s == 0 ? u * 150 : w - u * 150, x1 = s == 0 ? u * 88 : w - u * 88
      let c = ink(k % 2 == 0 ? 0xE9DFC6 : 0xC9BDA0)
      stroke([(x0, 0), ((x0 + x1) / 2 - 3, 190), (x1, 330), (x1 * 0.98 + w * 0.01, h)], 14, c)
    }
  }
  fill(CGRect(x: 0, y: 0, width: w, height: 58), ink(0xD9CDB2))
  for k in 0..<26 { fill(CGRect(x: CGFloat(k) * 20, y: 0, width: 7, height: 58), ink(0xB9A988, 0.6)) }
}

// The cut-out cone. The outline in kiosk.py follows the same circles and triangle.
tile(0, 1216, 320, 576) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: 250), ink(0xF3E2C4))
  fill(CGRect(x: 0, y: 250, width: w, height: h - 250), ink(0xD9973F))
  shape([(56, 246), (264, 246), (160, 562)], ink(0xDD9C45))
  sheet.saveGState()
  let p = NSBezierPath()
  p.move(to: CGPoint(x: 46, y: 246))
  p.line(to: CGPoint(x: 274, y: 246))
  p.line(to: CGPoint(x: 160, y: 575))
  p.close()
  p.addClip()
  for k in -8..<16 {
    let u = CGFloat(k) * 30
    stroke([(u, 240), (u + 170, 580)], 5, ink(0xA8662B, 0.75))
    stroke([(320 - u, 240), (150 - u, 580)], 5, ink(0xA8662B, 0.75))
  }
  shape([(190, 246), (290, 246), (160, 575)], ink(0x7A4418, 0.28))
  sheet.restoreGState()
  func scoop(_ x: CGFloat, _ y: CGFloat, _ r: CGFloat, _ c: Int, _ dark: Int) {
    oval(x, y, r + 10, ink(dark))
    oval(x, y, r, ink(c))
    sheet.saveGState()
    NSBezierPath(ovalIn: CGRect(x: x - r, y: y - r, width: 2 * r, height: 2 * r)).addClip()
    for k in 0..<5 { oval(x + r * 0.55, y + r * 0.55, r * (1 - CGFloat(k) * 0.12), ink(dark, 0.07)) }
    oval(x - r * 0.38, y - r * 0.40, r * 0.24, ink(0xFFFFFF, 0.55))
    sheet.restoreGState()
  }
  scoop(160, 100, 82, 0xBFE3C4, 0x6FA383)
  scoop(98, 196, 84, 0xF08A97, 0xB4525F)
  scoop(222, 196, 84, 0xFBF0D8, 0xC9B187)
  stroke([(60, 256), (92, 276), (118, 258), (150, 284), (182, 258), (214, 274), (262, 254)], 13, ink(0xF6D9C0))
  age(w, h, upright: true, count: 60, strength: 0.07)
}

// Cold drinks behind glass.
tile(320, 1216, 320, 576) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xDCE8EA))
  let drink = [0xD9452E, 0xF0962A, 0x3F8F4C, 0x7A3B1E, 0xE9D24A, 0x3C7FB0, 0xC7D9DD]
  for r in 0..<5 {
    let y = 20 + CGFloat(r) * 110
    fill(CGRect(x: 0, y: y, width: w, height: 98), ink(0x9FB4B8, 0.5))
    for k in 0..<9 {
      let c = drink[(r * 3 + k / 2) % drink.count], x = 20 + CGFloat(k) * 34.6
      round(CGRect(x: x - 13, y: y + 32, width: 26, height: 66), 6, ink(c))
      round(CGRect(x: x - 5, y: y + 10, width: 10, height: 28), 3, ink(c))
      fill(CGRect(x: x - 13, y: y + 56, width: 26, height: 20), ink(0xF8F4EA, 0.85))
      fill(CGRect(x: x - 9, y: y + 34, width: 4, height: 60), ink(0xFFFFFF, 0.4))
    }
    fill(CGRect(x: 0, y: y + 98, width: w, height: 8), ink(0x6E7F84))
  }
}

// Labels for 28 things on the shelves.
let goods: [(String, Int, Int)] = [
  ("DILL", 0x3F8F4C, 0xF6F0D8), ("SALT", 0x2F6FA8, 0xF6F0D8), ("GRILL", 0xC23B2C, 0xF9D774), ("OST", 0xF0B62A, 0x7A2F1A),
  ("KOLA", 0x7A3B1E, 0xF3D9A4), ("LAKRITS", 0x23232A, 0xF4C63A), ("POLKA", 0xF6F0EA, 0xD23A3A), ("PÄRON", 0x9CC24A, 0x24522E),
  ("KAFFE", 0xB4352A, 0xF6F0D8), ("TE", 0xE9E2C8, 0x2F6B48), ("KEX", 0xE8A53A, 0x6A2A1A), ("SAFT", 0xC23A5A, 0xF9E6D0),
  ("BULLAR", 0xF3E2C4, 0x8A4A1E), ("SENAP", 0xF0C42A, 0x3A2A12), ("KETCHUP", 0xC22A22, 0xFFF3DC), ("CHOKLAD", 0x4A2A6A, 0xF3D9A4),
  ("NÖT", 0xD88A2A, 0x3A1E0E), ("MINT", 0x8FD0C0, 0x1E5A50), ("BÄR", 0x8A2A5A, 0xF6DDE8), ("RUSSIN", 0xD23A2A, 0xF9E27A),
  ("SOCKER", 0x3C7FB0, 0xFFFFFF), ("MJÖLK", 0xF4F6F4, 0x2F6FA8), ("KAKAO", 0x6A3A1E, 0xF6E2B8), ("TUGG", 0xE86A8A, 0xFFFFFF),
  ("PLÅSTER", 0xF6F0EA, 0xC22F2A), ("SOLKRÄM", 0xF39A2A, 0xFFFFFF), ("VYKORT", 0x7FB4D0, 0x1D3F5F), ("SERVETT", 0xF2EAD8, 0xC8472F),
]
for (k, g) in goods.enumerated() {
  tile(640 + k % 7 * 128, 1216 + k / 7 * 144, 128, 144) { w, h in
    fill(CGRect(x: 0, y: 0, width: w, height: h), ink(g.1))
    if k % 3 == 0 {
      oval(64, 92, 36, ink(g.2, 0.9))
      oval(64, 92, 25, ink(g.1))
    } else if k % 3 == 1 {
      for j in 0..<5 { fill(CGRect(x: CGFloat(j) * 28, y: 66, width: 13, height: 78), ink(g.2, 0.75)) }
    } else {
      shape([(0, 144), (0, 98), (128, 62), (128, 144)], ink(g.2, 0.85))
    }
    fill(CGRect(x: 0, y: 22, width: w, height: 36), ink(g.2))
    text(g.0, 64, 41, g.0.count > 5 ? 23 : 31, ink(g.1), font: "Futura-CondensedExtraBold")
    fill(CGRect(x: 6, y: 0, width: 7, height: h), ink(0xFFFFFF, 0.18))
  }
}

func weave(_ w: CGFloat, _ h: CGFloat, _ a: CGFloat) {
  var y: CGFloat = 0
  while y < h {
    fill(CGRect(x: 0, y: y, width: w, height: 1), ink(0x000000, a))
    y += 3
  }
}
// The siblings' blanket, two towels and a plastic crate.
tile(1536, 1216, 512, 512) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xB23A33))
  for pass in 0..<2 {
    for k in 0..<6 {
      let q = CGFloat(k) * 88 + 14
      for (o, d, c, a) in [(0.0, 40.0, 0x1F2F4A, 0.5), (50.0, 5.0, 0xF2E3BE, 0.75), (60.0, 5.0, 0xF2E3BE, 0.75), (17.0, 4.0, 0xE9B43A, 0.8)] {
        let r = CGRect(x: q + o, y: 0, width: d, height: h)
        fill(pass == 0 ? r : CGRect(x: 0, y: r.minX, width: w, height: r.width), ink(c, a))
      }
    }
  }
  weave(w, h, 0.09)
}
tile(0, 1792, 512, 256) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xF1EDE0))
  for k in 0..<11 { fill(CGRect(x: 26 + CGFloat(k) * 44, y: 0, width: 22, height: h), ink(k % 2 == 0 ? 0x2F6F94 : 0x7FB4C8)) }
  weave(w, h, 0.06)
}
tile(512, 1792, 512, 256) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xE39A3C))
  fill(CGRect(x: 36, y: 0, width: 16, height: h), ink(0xF7E9C8))
  fill(CGRect(x: 60, y: 0, width: 40, height: h), ink(0xC8542F))
  fill(CGRect(x: w - 52, y: 0, width: 16, height: h), ink(0xF7E9C8))
  fill(CGRect(x: w - 100, y: 0, width: 40, height: h), ink(0xC8542F))
  weave(w, h, 0.07)
}
tile(1024, 1792, 512, 256) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xDFE3DA))
  for k in 0..<8 { fill(CGRect(x: CGFloat(k) * 64, y: 0, width: 32, height: h), ink(0x3F7F5C)) }
  weave(w, h, 0.07)
}
tile(1536, 1728, 256, 160) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xD23A2A))
  for r in 0..<2 { for c in 0..<5 { round(CGRect(x: 14 + CGFloat(c) * 47, y: 62 + CGFloat(r) * 46, width: 38, height: 34), 5, ink(0x5E1510)) } }
  round(CGRect(x: 80, y: 14, width: 96, height: 32), 14, ink(0x5E1510))
}

// Plain canvas for bags and clothes. The mesh gives it colour.
tile(1792, 1792, 256, 256) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xD6D3CC))
  for k in 0..<64 {
    let p = CGFloat(k) * 4
    stroke([(p, 0), (p + any(-1, 1), h)], 1.5, ink(0x6E6A62, any(0.18, 0.5)))
    stroke([(0, p + 2), (w, p + 2 + any(-1, 1))], 1.5, ink(0xFFFFFF, any(0.2, 0.6)))
    stroke([(0, p), (w, p + any(-1, 1))], 1.2, ink(0x6E6A62, any(0.15, 0.45)))
  }
  for _ in 0..<26 { oval(any(0, 256), any(0, 256), any(10, 44), ink(0x5B564D, any(0.02, 0.07))) }
}

// What came with the second scene, in the gaps between the older tiles. It has dice of its own, so
// that everything above stays exactly as it was.
dice = Dice(state: 112)
let lemon = 0xEDCC1A, livery = 0x12408A
func star(_ x: CGFloat, _ y: CGFloat, _ r: CGFloat) {
  for (grow, c) in [(CGFloat(1), 0xF6F6F2), (0.88, livery)] {
    for k in 0..<3 {
      sheet.saveGState()
      sheet.translateBy(x: x, y: y)
      sheet.rotate(by: CGFloat(k) * .pi / 3)
      let w = r * (0.42 - (1 - grow) * 0.9), h = r * (1 - (1 - grow) * 0.5)
      fill(CGRect(x: -w / 2, y: -h, width: w, height: 2 * h), ink(c))
      sheet.restoreGState()
    }
  }
  stroke([(x, y - r * 0.72), (x, y + r * 0.74)], r * 0.09, ink(0xF6F6F2))
  stroke((0...40).map { i in
    let t = CGFloat(i) / 40
    return (x + r * 0.19 * sin(t * 13) * (1 - 0.4 * t), y - r * 0.52 + t * r * 1.12)
  }, r * 0.07, ink(0xF6F6F2))
}
/// Dark glass: the woods and a strip of sky reflected over whatever is inside.
func glass(_ w: CGFloat, _ h: CGFloat, sky: CGFloat) {
  for k in 0..<Int(h) {
    let t = CGFloat(k) / h
    fill(CGRect(x: 0, y: CGFloat(k), width: w, height: 1), t < sky ? ink(0x7F97A3) : ink(0x1C2628))
  }
  for _ in 0..<Int(w / 3) {
    let x = any(-6, Double(w) + 6), r = any(4, 15), top = sky * h * any(0.1, 1.05)
    shape([(x - r, h), (x - r * 0.7, top + r), (x, top - r * 0.6), (x + r * 0.7, top + r), (x + r, h)],
      ink([0x26342B, 0x2E3D2E, 0x1E2A28][Int.random(in: 0..<3, using: &dice)], 0.92))
  }
  for k in 0..<Int(h) {
    let t = CGFloat(k) / h
    fill(CGRect(x: 0, y: CGFloat(k), width: w, height: 1), ink(0x0B1012, 0.10 + 0.62 * t))
  }
}
tile(1280, 994, 256, 44) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(lemon))
  text("AMBULANS", w / 2, h / 2, 39, ink(livery), font: "Arial-Black", spread: 0.8)
}
// The windscreen, with the driver's side to the right.
tile(1280, 1042, 256, 170) { w, h in
  glass(w, h, sky: 0.42)
  for (x, s) in [(CGFloat(66), CGFloat(1)), (190, 1)] {
    round(CGRect(x: x - 15 * s, y: 58, width: 30 * s, height: 26), 9, ink(0x0A0D0F, 0.75))
    round(CGRect(x: x - 32 * s, y: 80, width: 64 * s, height: 90), 18, ink(0x0A0D0F, 0.68))
  }
  shape([(0, h), (0, h - 26), (60, h - 35), (200, h - 35), (w, h - 26), (w, h)], ink(0x14181A))
  let wheel = NSBezierPath(ovalIn: CGRect(x: 160, y: h - 56, width: 62, height: 50))
  wheel.lineWidth = 5
  ink(0x07090A).setStroke()
  wheel.stroke()
  round(CGRect(x: w / 2 - 18, y: 8, width: 36, height: 13), 5, ink(0x0A0C0D))
  fill(CGRect(x: 0, y: 0, width: w, height: 5), ink(0x0A0C0D))
  fill(CGRect(x: 30, y: h - 41, width: 30, height: 8), ink(0xD7DAD4, 0.65))
  shape([(24, 0), (62, 0), (2, 120), (0, 60)], ink(0xC9DCE4, 0.13))
  shape([(78, 0), (92, 0), (18, 150), (8, 150)], ink(0xC9DCE4, 0.10))
}
tile(1536, 1888, 98, 98) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(lemon))
  star(w / 2, h / 2, 45)
}
tile(1634, 1888, 158, 98) { w, h in
  glass(w, h, sky: 0.46)
  round(CGRect(x: 58, y: 34, width: 24, height: 22), 7, ink(0x0A0D0F, 0.7))
  round(CGRect(x: 48, y: 52, width: 44, height: 60), 14, ink(0x0A0D0F, 0.62))
  shape([(100, 0), (124, 0), (70, h), (40, h)], ink(0xC9DCE4, 0.10))
}
tile(768, 704, 128, 32) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0x1A1C1E))
  round(CGRect(x: 1.5, y: 1.5, width: w - 3, height: h - 3), 3, ink(0xF2F3EF))
  fill(CGRect(x: 3, y: 3, width: 11, height: h - 6), ink(0x1F4FA0))
  text("TLB 41K", w / 2 + 6, h / 2, 25, ink(0x15181A), font: "DINAlternate-Bold", spread: 1.5)
}
tile(897, 704, 126, 32) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(lemon))
  text("41-7120", w / 2, h / 2, 27, ink(livery), font: "Arial-BoldMT", spread: 1)
}
// The treatment room has frosted panes with a clear strip along the top.
tile(1670, 1990, 62, 58) { w, h in
  glass(w, h, sky: 0.5)
  fill(CGRect(x: 0, y: 15, width: w, height: h - 15), ink(0xB9C6C8, 0.86))
  for k in 0..<3 { fill(CGRect(x: 0, y: 17 + CGFloat(k) * 5, width: w, height: 2), ink(livery, 0.55)) }
  shape([(38, 0), (50, 0), (30, h), (14, h)], ink(0xFFFFFF, 0.12))
}
// The face of the defibrillator, then the mark on the bag.
tile(1536, 1988, 132, 60) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0x2C3234))
  round(CGRect(x: 7, y: 7, width: 72, height: 48), 4, ink(0x06100E))
  stroke([(11, 24), (24, 24), (28, 20), (32, 27), (36, 24), (50, 24), (54, 21), (58, 26), (62, 24), (75, 24)], 1.6, ink(0x7CF09A))
  stroke((0...20).map { i in
    let t = CGFloat(i)
    return (11 + t * 3.2, 41 + 3 * sin(t * 0.9))
  }, 1.5, ink(0xF2D24A))
  oval(96, 20, 9, ink(0xE8792A))
  oval(96, 42, 7, ink(0x58B368))
  for k in 0..<3 { round(CGRect(x: 109, y: 12 + CGFloat(k) * 14, width: 10, height: 9), 2, ink(0x9AA3A4)) }
}
tile(1734, 1990, 58, 58) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xF4F4EE))
  fill(CGRect(x: 22, y: 7, width: 14, height: 44), ink(0x1E8A4C))
  fill(CGRect(x: 7, y: 22, width: 44, height: 14), ink(0x1E8A4C))
}
// The new board on the pier: planed spruce, almost white, with faint growth rings and two knots.
tile(1792, 1728, 256, 63) { w, h in
  func ripple(_ x: CGFloat, _ y: CGFloat) -> CGFloat {
    0.5 * sin(x * 0.041 + 1.3 * sin(y * 0.09)) + 0.3 * sin(x * 0.103 + y * 0.05 + 2)
  }
  let knots: [(CGFloat, CGFloat, CGFloat)] = [(61, 19, 3.4), (187, 44, 2.6)]
  for j in 0..<63 {
    for i in 0..<256 {
      let x = CGFloat(i), y = CGFloat(j)
      // Rings run along the board and open round the heart of the tree and round each knot.
      var across = hypot(y - 33 - 3 * ripple(x, 0), (x - 118) * 0.10) + 1.1 * ripple(x, y)
      var knot: CGFloat = 0
      for (a, b, r) in knots {
        let d = hypot((x - a) * 2.1, y - b)
        across += 5 * exp(-hypot((x - a) * 0.6, y - b) * hypot((x - a) * 0.6, y - b) / 60)
        knot = max(knot, min(1, max(0, r + 0.8 - d)))
      }
      let ring = pow(0.5 + 0.5 * cos(across * 1.42), 3)
      let tone = 1 - 0.15 * ring - 0.03 * (1 + ripple(x * 2.3, y * 3.1)) - 0.30 * knot
      let c = NSColor(
        srgbRed: 0.945 * tone, green: (0.918 - 0.03 * ring - 0.16 * knot) * tone,
        blue: (0.842 - 0.09 * ring - 0.34 * knot) * tone, alpha: 1)
      fill(CGRect(x: x, y: y, width: 1, height: 1), c)
    }
  }
}

// What came with the third scene: the vans of the police and the rescue service, and the road home.
dice = Dice(state: 1942)
// The last row of the older tiles goes on for a little, so that nothing new shows at their edge.
if let edge = sheet.makeImage()?.cropping(to: CGRect(x: 0, y: 2047, width: side, height: 1)) {
  sheet.draw(edge, in: CGRect(x: 0, y: 2048, width: side, height: 16))
}
let police = 0x0F2F78, signal = 0xF7CB12, engine = 0xB8191A
tile(0, 2064, 640, 160) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xF1F2F0))
  text("POLIS", w / 2, h / 2, 176, ink(police), font: "Arial-Black", spread: 6)
}
tile(640, 2064, 1024, 84) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(engine))
  text("RÄDDNINGSTJÄNST", w / 2, h / 2 + 5, 82, ink(0xF6F5EF), font: "Arial-Black", spread: 4)
}
tile(640, 2152, 256, 64) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0x101317))
  text("POLIS", w / 2, h / 2, 60, ink(0xE9EDF0), font: "Arial-Black", spread: 4)
}
for (k, t) in ["MWR 28D", "OFK 614"].enumerated() {
  tile(1664, 2064 + k * 34, 128, 32) { w, h in
    fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0x1A1C1E))
    round(CGRect(x: 1.5, y: 1.5, width: w - 3, height: h - 3), 3, ink(0xF2F3EF))
    fill(CGRect(x: 3, y: 3, width: 11, height: h - 6), ink(0x1F4FA0))
    text(t, w / 2 + 6, h / 2, 25, ink(0x15181A), font: "DINAlternate-Bold", spread: 1.5)
  }
}
tile(896, 2152, 160, 64) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xF1F2F0))
  text("58-3140", w / 2, h / 2, 40, ink(police), font: "Arial-BoldMT", spread: 1)
}
tile(1058, 2152, 160, 64) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(engine))
  text("266-1080", w / 2, h / 2, 36, ink(0xF6F5EF), font: "Arial-BoldMT", spread: 1)
}
tile(1220, 2152, 160, 64) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(engine))
  text("112", w / 2, h / 2, 70, ink(0xF6F5EF), font: "Arial-Black", spread: 2)
}
// Badges on the front doors: a plain shield, and a flame in a round field.
tile(1792, 2064, 128, 128) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xF1F2F0))
  for (grow, c) in [(CGFloat(1), signal), (0.86, police)] {
    let p = NSBezierPath()
    p.move(to: CGPoint(x: w / 2 - 48 * grow, y: h / 2 - 54 * grow))
    p.line(to: CGPoint(x: w / 2 + 48 * grow, y: h / 2 - 54 * grow))
    p.curve(
      to: CGPoint(x: w / 2, y: h / 2 + 58 * grow),
      controlPoint1: CGPoint(x: w / 2 + 50 * grow, y: h / 2 + 18 * grow),
      controlPoint2: CGPoint(x: w / 2 + 30 * grow, y: h / 2 + 42 * grow))
    p.curve(
      to: CGPoint(x: w / 2 - 48 * grow, y: h / 2 - 54 * grow),
      controlPoint1: CGPoint(x: w / 2 - 30 * grow, y: h / 2 + 42 * grow),
      controlPoint2: CGPoint(x: w / 2 - 50 * grow, y: h / 2 + 18 * grow))
    p.close()
    ink(c).setFill()
    p.fill()
  }
  for k in 0..<3 {
    stroke((0...16).map { i in
      let x = w / 2 - 34 + CGFloat(i) * 4.25
      return (x, h / 2 - 20 + CGFloat(k) * 20 + 5 * sin(CGFloat(i) * 0.8))
    }, 6, ink(signal))
  }
}
tile(1920, 2064, 128, 128) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(engine))
  oval(w / 2, h / 2, 56, ink(0xF6F5EF))
  oval(w / 2, h / 2, 49, ink(engine))
  func flame(_ s: CGFloat, _ c: Int) {
    let p = NSBezierPath(), y = h / 2 + 34
    p.move(to: CGPoint(x: w / 2, y: y))
    p.curve(
      to: CGPoint(x: w / 2 + 5 * s, y: y - 72 * s),
      controlPoint1: CGPoint(x: w / 2 + 46 * s, y: y - 8 * s),
      controlPoint2: CGPoint(x: w / 2 + 26 * s, y: y - 40 * s))
    p.curve(
      to: CGPoint(x: w / 2, y: y), controlPoint1: CGPoint(x: w / 2 - 2 * s, y: y - 44 * s),
      controlPoint2: CGPoint(x: w / 2 - 50 * s, y: y - 14 * s))
    p.close()
    ink(c).setFill()
    p.fill()
  }
  flame(1, 0xF6F5EF)
  flame(0.52, signal)
}
// Windscreens. The driver sits to the right in the picture.
for (k, x) in [0, 320].enumerated() {
  tile(x, 2224, 320, 176) { w, h in
    glass(w, h, sky: 0.40)
    for q in [CGFloat(84), 236] {
      round(CGRect(x: q - 17, y: 62, width: 34, height: 28), 9, ink(0x0A0D0F, 0.72))
      round(CGRect(x: q - 38, y: 86, width: 76, height: 90), 18, ink(0x0A0D0F, 0.66))
    }
    shape([(0, h), (0, h - 24), (76, h - 32), (250, h - 32), (w, h - 24), (w, h)], ink(0x14181A))
    let wheel = NSBezierPath(ovalIn: CGRect(x: 202, y: h - 56, width: 72, height: 50))
    wheel.lineWidth = 5
    ink(0x07090A).setStroke()
    wheel.stroke()
    round(CGRect(x: w / 2 - 22, y: 6, width: 44, height: 14), 5, ink(0x0A0C0D))
    if k == 0 {
      // A clipboard behind the glass.
      shape([(96, h - 38), (140, h - 40), (146, h - 28), (92, h - 27)], ink(0xD7DAD4, 0.7))
    } else {
      // Two helmets on the dashboard.
      for q in [CGFloat(52), 98] {
        oval(q, h - 36, 19, ink(0xC9A414, 0.85))
        fill(CGRect(x: q - 25, y: h - 32, width: 50, height: 6), ink(0x9C7F10, 0.9))
      }
    }
    shape([(34, 0), (84, 0), (4, 130), (0, 76)], ink(0xC9DCE4, 0.12))
    shape([(108, 0), (124, 0), (30, 160), (18, 160)], ink(0xC9DCE4, 0.09))
  }
}
// Side panes: the front door, two dark ones for those behind, and the crew's.
for k in 0..<4 {
  tile(640 + k * 256, 2224, 256, 144) { w, h in
    glass(w, h, sky: k == 0 || k == 3 ? 0.44 : 0.38)
    if k == 0 {
      round(CGRect(x: 88, y: 46, width: 34, height: 32), 9, ink(0x0A0D0F, 0.7))
      round(CGRect(x: 74, y: 74, width: 62, height: 90), 18, ink(0x0A0D0F, 0.62))
    } else if k == 3 {
      // Jackets on their hooks.
      for q in [CGFloat(62), 118, 190] {
        round(CGRect(x: q - 20, y: 40, width: 40, height: 110), 14, ink(0x3A1C12, 0.72))
        fill(CGRect(x: q - 20, y: 88, width: 40, height: 7), ink(0xC9B23A, 0.55))
      }
    } else {
      for q in [CGFloat(70), 180] { round(CGRect(x: q - 15, y: 56, width: 30, height: 60), 9, ink(0x0A0D0F, 0.6)) }
      fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0x06090B, 0.38))
    }
    shape([(150, 0), (188, 0), (104, h), (58, h)], ink(0xC9DCE4, 0.09))
    shape([(200, 0), (210, 0), (126, h), (116, h)], ink(0xC9DCE4, 0.07))
  }
}
tile(1664, 2224, 256, 128) { w, h in
  glass(w, h, sky: 0.36)
  for k in 0..<9 { fill(CGRect(x: 16, y: 18 + CGFloat(k) * 11, width: w - 32, height: 1), ink(0x5A3A20, 0.55)) }
  shape([(60, 0), (110, 0), (60, h), (4, h)], ink(0xC9DCE4, 0.08))
}
// Inside the back of the rescue van: shelves, and what is left on them.
tile(0, 2400, 256, 160) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0x15181A))
  for (y, n) in [(CGFloat(50), 0), (102, 1), (152, 2)] {
    fill(CGRect(x: 8, y: y, width: w - 16, height: 5), ink(0x767D80))
    if n == 0 {
      for k in 0..<3 {
        oval(38 + CGFloat(k) * 44, y - 13, 17, ink(0xB99412))
        fill(CGRect(x: 16 + CGFloat(k) * 44, y: y - 10, width: 44, height: 5), ink(0x8A6C0C))
      }
      round(CGRect(x: 156, y: y - 34, width: 78, height: 33), 4, ink(0x8E2B16))
      fill(CGRect(x: 160, y: y - 22, width: 70, height: 6), ink(0xB9B9AE))
    } else if n == 1 {
      for k in 0..<5 {
        let r = 25 - CGFloat(k) * 4
        oval(44, y - 24, r, ink(k % 2 == 0 ? 0xB9541A : 0x7C3410))
      }
      round(CGRect(x: 84, y: y - 30, width: 58, height: 29), 4, ink(0x2B4A38))
      for k in 0..<3 {
        round(CGRect(x: 156 + CGFloat(k) * 27, y: y - 42, width: 22, height: 41), 7, ink(0x8C8F25))
        fill(CGRect(x: 162 + CGFloat(k) * 27, y: y - 47, width: 10, height: 7), ink(0x4A4F52))
      }
    } else {
      round(CGRect(x: 16, y: y - 40, width: 104, height: 39), 5, ink(0x202A4A))
      fill(CGRect(x: 16, y: y - 24, width: 104, height: 5), ink(0xA9ABA2))
      round(CGRect(x: 132, y: y - 32, width: 104, height: 31), 5, ink(0x34383A))
    }
    fill(CGRect(x: 8, y: y + 5, width: w - 16, height: 12), ink(0x000000, 0.45))
  }
  for x in [CGFloat(0), w - 8] { fill(CGRect(x: x, y: 0, width: 8, height: h), ink(0x4C5254)) }
}
// A torn wrapper: sterile paper with a green edge.
tile(256, 2400, 96, 64) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xE9ECEA))
  fill(CGRect(x: 0, y: 0, width: w, height: 15), ink(0x2F8A66))
  text("STERIL", w / 2, 8, 12, ink(0xF4F6F2), font: "Arial-BoldMT", spread: 1)
  for k in 0..<4 { fill(CGRect(x: 9, y: 24 + CGFloat(k) * 8, width: any(44, 76), height: 2.6), ink(0x56636A, 0.7)) }
}
tile(352, 2400, 384, 96) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xF1F2EE))
  round(CGRect(x: 5, y: 5, width: w - 10, height: h - 10), 8, ink(0x174E93))
  text("Talluddsvägen", w / 2, h / 2 + 1, 58, ink(0xF4F6F4), font: "GillSans-SemiBold")
}
// The rear doors of the rescue van, seen from far off in the dark.
tile(736, 2400, 256, 128) { w, h in
  fill(CGRect(x: 0, y: 0, width: w, height: h), ink(engine))
  for k in 0..<7 {
    let x = CGFloat(k) * 64 - 128
    shape([(x, h), (x + 32, h), (x + 32 + h, 0), (x + h, 0)], ink(signal))
  }
}
// Roller shutter: slats with a rounded back, a little dirt in the grooves.
tile(992, 2400, 128, 128) { w, h in
  for k in 0..<Int(h) {
    let q = CGFloat(k % 16) / 16
    let t = 0.50 + 0.30 * sin(.pi * min(1, q * 1.25)) - (q > 0.86 ? 0.34 : 0)
    fill(CGRect(x: 0, y: CGFloat(k), width: w, height: 1),
      NSColor(srgbRed: t * 0.97, green: t, blue: t * 1.02, alpha: 1))
  }
  for _ in 0..<40 { stroke([(any(0, 128), any(0, 128)), (any(0, 128), any(0, 128))], 0.6, ink(0x20262A, 0.10)) }
}
for (k, t) in ["12", "14", "16 A", "18"].enumerated() {
  tile(1120 + k * 64, 2400, 64, 48) { w, h in
    fill(CGRect(x: 0, y: 0, width: w, height: h), ink(0xEDEBE2))
    text(t, w / 2, h / 2, 30, ink(0x20282C), font: "GillSans-SemiBold")
  }
}

let out = URL(fileURLWithPath: CommandLine.arguments[1])
let target = CGImageDestinationCreateWithURL(out as CFURL, "public.jpeg" as CFString, 1, nil)!
CGImageDestinationAddImage(
  target, sheet.makeImage()!, [kCGImageDestinationLossyCompressionQuality: 0.88] as CFDictionary)
guard CGImageDestinationFinalize(target) else { fatalError("Could not write \(out.path)") }
print("Signs", side, tall, out.path)
