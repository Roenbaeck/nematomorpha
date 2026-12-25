import Metal
import simd

/// Elin's sweatshirt, held up by its shoulders right in front of the eye. Both sleeves are drawn
/// into the body, and the player draws them out again through their armholes.
///
/// It hangs in the picture, not on the beach: it follows the lens. All of it can be seen, with the
/// hood just under the upper edge, so that nobody asks what holds it. Side 0 is the left one as the
/// player sees it.
struct Sleeves: Sendable, Equatable {
  /// 0 inside out, 1 turned, for the left and the right sleeve.
  var turned = SIMD2<Float>(0, 0)
  /// Seconds since each sleeve was let go, for its swing. Below 0 it hangs still or is in a hand.
  var swing = SIMD2<Float>(-1, -1)
  /// Any clock that runs on. Nobody holds a thing quite still.
  var time: Float = 0
  /// 0 below the picture, 1 held up.
  var rise: Float = 1

  /// From here on a sleeve needs no more help.
  static let gives: Float = 0.85
  /// How long one tap takes, and how long the last bit takes by itself.
  static let tap: Float = 0.9
  static let finish: Float = 0.34

  /// What the finger has drawn out. The drag is measured in heights of the picture, x to the right
  /// and y down. Cloth sticks at first and then gives way. Outwards and down both help.
  static func drawn(from start: Float, by drag: SIMD2<Float>, side: Int) -> Float {
    let way = SIMD2<Float>(side == 0 ? -0.70 : 0.70, 0.89)
    // y = 1.12x² / (x + 0.12), and x from y for a sleeve that has been drawn before.
    let y = min(1, max(0, start))
    let x = (y + (y * y + 4 * 1.12 * 0.12 * y).squareRoot()) / 2.24
    let far = min(1, max(0, x + dot(drag, way) / 0.66))
    return min(1, 1.12 * far * far / (far + 0.12))
  }
  /// The same for a sleeve under a finger that came down when it was at `start`. What has given way
  /// by itself in the meantime stays out.
  mutating func draw(_ side: Int, from start: Float, by drag: SIMD2<Float>) {
    turn(
      side,
      to: max(
        turned[side] >= Self.gives ? turned[side] : 0, Self.drawn(from: start, by: drag, side: side)))
  }
  /// The same for a sleeve that was tapped `seconds` ago, when it was at `start`.
  mutating func tap(_ side: Int, from start: Float, after seconds: Float) {
    turn(side, to: max(turned[side], Self.tapped(from: start, after: seconds)))
  }
  /// Whichever way it comes free, it swings from then on.
  private mutating func turn(_ side: Int, to amount: Float) {
    if amount >= 1, turned[side] < 1 { swing[side] = 0 }
    turned[side] = amount
  }
  /// The sleeve a while after a tap, for those who cannot drag.
  static func tapped(from start: Float, after seconds: Float) -> Float {
    let k = min(1, max(0, seconds / tap))
    return start + (1 - start) * k * k * (2.2 - 1.2 * k)
  }
  /// Moves time on. `held` is the sleeve under the finger. One that has been drawn far enough is
  /// turned by itself, in the hand or not, and then swings.
  mutating func advance(by seconds: Float, held: Int? = nil) {
    time += seconds
    for side in 0..<2 {
      if turned[side] >= Self.gives, turned[side] < 1 {
        turn(side, to: min(1, turned[side] + seconds * (1 - Self.gives) / Self.finish))
      } else if swing[side] >= 0, held != side {
        swing[side] = swing[side] > 6 ? -1 : swing[side] + seconds
      }
    }
  }
  var done: Bool { turned.min() >= 1 }

  /// How far a sleeve has swung outwards, in radians.
  func sway(_ side: Int) -> Float {
    let t = swing[side]
    let idle = 0.010 * sin(time * 1.31 + Float(side) * 1.7) * turned[side]
    guard t >= 0 else { return idle }
    return idle - 0.17 * exp(-t / 0.85) * sin(t * 5.1)
  }

  // Places in the picture, 0...1 from the left and from the top.

  /// The middle of an armhole.
  func armhole(_ side: Int, aspect: Float) -> SIMD2<Float> {
    place(SleeveCloth.shared?.middle(side, self, row: 0) ?? Self.shoulder(side), aspect: aspect)
  }
  /// The fold that the finger draws along: at the armhole at first, at the end of the cuff at last.
  func fold(_ side: Int, aspect: Float) -> SIMD2<Float> {
    place(SleeveCloth.shared?.fold(side, self) ?? Self.shoulder(side), aspect: aspect)
  }
  /// The end of the cuff. It lies deep inside the body until half of the sleeve is out.
  func cuff(_ side: Int, aspect: Float) -> SIMD2<Float> {
    place(SleeveCloth.shared?.cuff(side, self) ?? Self.shoulder(side), aspect: aspect)
  }
  /// The sleeve that a touch means: anywhere on an armhole or along what hangs out of it.
  func side(at point: SIMD2<Float>, aspect: Float) -> Int? {
    let wide = SIMD2<Float>(aspect, 1)
    let near = (0..<2).map { side -> Float in
      let a = armhole(side, aspect: aspect) * wide
      let b = fold(side, aspect: aspect) * wide
      let along = b - a
      let k = min(1, max(0, dot(point * wide - a, along) / max(dot(along, along), 1e-6)))
      // An armhole is tall and narrow.
      return length((point * wide - a - along * k) * SIMD2(1, 0.72))
    }
    let side = near[0] < near[1] ? 0 : 1
    return near[side] < 0.17 ? side : nil
  }
  private static func shoulder(_ side: Int) -> SIMD3<Float> { .init(side == 0 ? -0.24 : 0.24, 0, -0.13) }

  /// Where the lens is in the metres of the cloth, and how far it looks down.
  static let eye = SIMD3<Float>(0, -0.86, 0.14)
  static let down: Float = 26 * .pi / 180
  /// Half the height of the picture at a distance of one metre, for which all this was measured.
  static let reach: Float = 0.332
  /// To the right, up, and away from the lens. The same as held() in Sleeves.metal.
  func seen(_ p: SIMD3<Float>) -> SIMD3<Float> {
    let q = p - Self.eye
    let (s, c) = (sin(Self.down), cos(Self.down))
    return SIMD3(q.x, q.y * s + q.z * c, q.y * c - q.z * s) + Self.moved(rise: rise, time: time)
  }
  static func moved(rise: Float, time: Float) -> SIMD3<Float> {
    let up = rise * rise * (3 - 2 * rise)
    return SIMD3(
      0.0016 * sin(time * 0.83), -0.70 * (1 - up) + 0.0014 * sin(time * 1.27 + 0.6), 0)
  }
  /// It hangs closer than it looks and is smaller in the same measure, so that the picture is the
  /// same but neither Elin's head nor her knees can come in front of it.
  static let close: Float = 0.42
  private func place(_ p: SIMD3<Float>, aspect: Float) -> SIMD2<Float> {
    let q = seen(p)
    let xy = SIMD2(q.x / aspect, -q.y) / (q.z * Self.reach)
    return xy * 0.5 + 0.5
  }
}

/// The hung cloth that Tools/Evening/sleeves.py has made, and any stage of turning between its steps.
struct SleeveCloth: Sendable {
  struct Layout: Decodable {
    struct Sheet: Decodable {
      let name: String
      let rows, columns, first, kind: Int
      let wrap: Bool
      let way: Float
    }
    let span, long, short: Float
    let vertices, around, along, cuff, step, frames: Int
    let sheets: [Sheet]
    let girth: [Float]
    /// Where the two cords lie on the front: across at even heights between the two in `hung`.
    let cords: [[Float]]
    let hung: [Float]
  }
  /// Position and kind, with the shade on the inside of the cloth in its fraction. Normal and the
  /// shade on the outside. Place on the flat cloth, distance to the ribbing and to the next seam.
  struct Vertex: Equatable {
    var p, n, c: SIMD4<Float>
  }
  static let shared = try? SleeveCloth()
  /// Rows of the mesh of a sleeve: those that are out, and those still inside.
  static let out = 72, inside = 52

  let layout: Layout
  /// The body with both sleeves inside, and with both sleeves out.
  private let before, after: [Vertex]
  /// Every sleeve as it lies in the body, then step by step on its way out.
  private let cloth: [SIMD4<Int16>]
  let indices: [UInt32]

  var columns: Int { layout.around + 1 }
  var rows: Int { Self.out + Self.inside + 1 }
  var vertexCount: Int { layout.vertices + 2 * rows * columns }

  init() throws {
    let data = try Data(contentsOf: Resources.url("Pier/Sleeves.bin"))
    let layout = try JSONDecoder().decode(
      Layout.self, from: Data(contentsOf: Resources.url("Pier/Sleeves.json")))
    self.layout = layout
    let n = layout.vertices
    let grid = (layout.along + 1) * layout.around
    let moving = 2 * (layout.frames + 1) * grid
    guard data.count == n * 32 + moving * 8 else { throw CocoaError(.fileReadCorruptFile) }
    let (points, lanes, steps) = data.withUnsafeBytes { raw in
      (
        [SIMD4<Int16>](unsafeUninitializedCapacity: 2 * n) { out, count in
          out.withMemoryRebound(to: UInt8.self) { raw.copyBytes(to: $0, from: 0..<n * 16) }
          count = 2 * n
        },
        [SIMD4<Float>](unsafeUninitializedCapacity: n) { out, count in
          out.withMemoryRebound(to: UInt8.self) { raw.copyBytes(to: $0, from: n * 16..<n * 32) }
          count = n
        },
        [SIMD4<Int16>](unsafeUninitializedCapacity: moving) { out, count in
          out.withMemoryRebound(to: UInt8.self) {
            raw.copyBytes(to: $0, from: n * 32..<n * 32 + moving * 8)
          }
          count = moving
        }
      )
    }
    cloth = steps
    func hung(_ start: Int) -> [Vertex] {
      var out = (0..<n).map { k -> Vertex in
        let q = Self.open(points[start + k], layout.span)
        let shade = Self.shade(points[start + k].w)
        return Vertex(p: SIMD4(q, shade.y), n: SIMD4(0, 0, 0, shade.x), c: lanes[k])
      }
      for sheet in layout.sheets where sheet.name == "hood" {
        // Its two front edges lie one over the other, and where it goes over the neck it covers the
        // edge it is sewn to. They were hung so close that they came through each other.
        for k in sheet.columns..<sheet.rows * sheet.columns {
          let (j, i) = (Float(k / sheet.columns), k % sheet.columns)
          let edge = Float(min(i, sheet.columns - 1 - i))
          let sewn = min(1, j / 3)
          let lap = sewn * (1 - Self.ease((edge - 3) / 5)) * (1 - Self.ease((j - 18) / 8))
          out[sheet.first + k].p.y += (i < sheet.columns / 2 ? 0.006 : -0.004) * lap
          out[sheet.first + k].p.z += 0.008 * sewn * (1 - Self.ease((j - 8) / 10))
        }
      }
      for sheet in layout.sheets {
        let (h, w) = (sheet.rows, sheet.columns)
        func at(_ j: Int, _ i: Int) -> SIMD3<Float> {
          let i = sheet.wrap ? (i + w) % w : min(w - 1, max(0, i))
          return out[sheet.first + min(h - 1, max(0, j)) * w + i].p.xyz
        }
        for j in 0..<h {
          for i in 0..<w {
            let n = cross(at(j, i + 1) - at(j, i - 1), at(j + 1, i) - at(j - 1, i)) * sheet.way
            let k = sheet.first + j * w + i
            let shade = out[k].n.w
            out[k].n = SIMD4(n / max(length(n), 1e-12), shade)
          }
        }
        for k in sheet.first..<sheet.first + h * w {
          out[k].p.w = Float(sheet.kind) + 0.9 * out[k].p.w
        }
      }
      return out
    }
    before = hung(0)
    after = hung(n)
    var triangles: [UInt32] = []
    /// Seen from outside, every triangle runs clockwise.
    func weave(_ first: Int, _ h: Int, _ w: Int, _ wrap: Bool, _ way: Float) {
      for j in 0..<h - 1 {
        for i in 0..<(wrap ? w : w - 1) {
          let a = first + j * w + i
          let b = first + j * w + (i + 1) % w
          triangles += (way < 0 ? [a, b, a + w, b, b + w, a + w] : [a, a + w, b, b, a + w, b + w])
            .map(UInt32.init)
        }
      }
    }
    for side in 0..<2 {
      weave(n + side * (Self.out + Self.inside + 1) * (layout.around + 1),
        Self.out + Self.inside + 1, layout.around + 1, false, side == 0 ? -1 : 1)
    }
    for sheet in layout.sheets { weave(sheet.first, sheet.rows, sheet.columns, sheet.wrap, sheet.way) }
    indices = triangles
  }
  private static func open(_ q: SIMD4<Int16>, _ span: Float) -> SIMD3<Float> {
    let f = SIMD4<Float>(q) * (span / 32767)
    return SIMD3(f.x, f.y, f.z)
  }
  private static func shade(_ w: Int16) -> SIMD2<Float> {
    let bits = UInt16(bitPattern: w)
    return SIMD2(Float(bits & 255), Float(bits >> 8)) / 255
  }
  private static func ease(_ x: Float) -> Float {
    let k = min(1, max(0, x))
    return k * k * (3 - 2 * k)
  }

  /// One stage of one sleeve: the two steps around it, and the row at which the cloth folds back.
  /// What lies beyond that row is still inside out, inside the part that already hangs. At `back` it
  /// turns once more and comes out again, so that the cuff always waits just inside the fold.
  private struct Stage {
    let near, far, tunnel: Int
    let share, turn, fold, back, soft, sway: Float
    let ring: SIMD3<Float>
    let sign: Float
  }
  private func stage(_ side: Int, _ sleeves: Sleeves) -> Stage {
    let turned = min(1, max(0, sleeves.turned[side]))
    let grid = (layout.along + 1) * layout.around
    let steps = layout.frames - 1
    let x = min(turned * Float(steps), Float(steps) - 1e-4)
    let step = Int(x)
    let tunnel = side * (layout.frames + 1) * grid
    // The very end of the cuff is folded in, as ribbing is.
    let end = Float(layout.along) - 0.9
    let fold = min(end, x * Float(layout.step))
    let cuff = fold - 3.4 * (1 - fold / end)
    let back = fold + (Float(layout.along) - cuff) / 2
    var stage = Stage(
      near: tunnel + (step + 1) * grid, far: tunnel + (step + 2) * grid, tunnel: tunnel,
      share: x - Float(step), turn: Self.ease(turned), fold: fold, back: back,
      soft: 1.3 * min(1, fold / 4), sway: 0, ring: .zero, sign: side == 0 ? -1 : 1)
    let ring = middle(stage)
    stage = Stage(
      near: stage.near, far: stage.far, tunnel: tunnel, share: stage.share, turn: stage.turn,
      fold: fold, back: back, soft: stage.soft, sway: sleeves.sway(side), ring: ring, sign: stage.sign)
    return stage
  }
  private func middle(_ stage: Stage) -> SIMD3<Float> {
    var sum = SIMD3<Float>.zero
    for i in 0..<layout.around { sum += edge(stage, i) }
    return sum / Float(layout.around)
  }
  /// A point of the armhole. The body moves with the same share.
  private func edge(_ stage: Stage, _ i: Int) -> SIMD3<Float> {
    let grid = (layout.along + 1) * layout.around
    let last = (stage.tunnel / grid / (layout.frames + 1) + 1) * (layout.frames + 1) * grid - grid
    let a = Self.open(cloth[stage.tunnel + i], layout.span)
    return a + (Self.open(cloth[last + i], layout.span) - a) * stage.turn
  }
  /// One ring of cloth, `row` rows from the seam of the armhole along the material.
  private func ring(
    _ stage: Stage, row: Float, into out: inout [SIMD4<Float>]
  ) -> (at: Float, folded: Float) {
    let around = layout.around
    let beyond = row - stage.fold
    let bend = (beyond * beyond + stage.soft * stage.soft).squareRoot()
    let folded = bend > 1e-5 ? 0.5 + 0.5 * beyond / bend : 0
    // The innermost cloth, with the cuff at its end.
    let inner = row > stage.back
    let at = max(
      -Float(layout.along), inner ? 2 * stage.fold - 2 * stage.back + row : stage.fold - bend)
    let far = abs(at)
    let a = min(layout.along - 1, Int(far))
    let k = far - Float(a)
    let fade = exp(-far / 9)
    var mean = SIMD4<Float>.zero
    func open(_ q: SIMD4<Int16>) -> SIMD4<Float> { SIMD4<Float>(q) }
    let scale = layout.span / 32767
    for i in 0..<around {
      let seam = edge(stage, i)
      var q: SIMD4<Float>
      if at >= 0 {
        let (m, n) = (a * around + i, (a + 1) * around + i)
        let first = mix(open(cloth[stage.near + m]), open(cloth[stage.near + n]), t: k)
        let next = mix(open(cloth[stage.far + m]), open(cloth[stage.far + n]), t: k)
        q = mix(first, next, t: stage.share) * scale
        let start = mix(open(cloth[stage.near + i]), open(cloth[stage.far + i]), t: stage.share)
        q += (SIMD4(seam, 0) - start * scale) * fade
      } else {
        let m = stage.tunnel + a * around + i
        q = mix(open(cloth[m]), open(cloth[m + around]), t: k) * scale
        q += (SIMD4(seam, 0) - open(cloth[stage.tunnel + i]) * scale) * fade
      }
      let shade: SIMD2<Float>
      if at >= 0 {
        shade = mix(
          Self.shade(cloth[stage.near + a * around + i].w), Self.shade(cloth[stage.far + a * around + i].w),
          t: stage.share)
      } else {
        shade = Self.shade(cloth[stage.tunnel + a * around + i].w)
      }
      q.w = shade.x
      // Inside a sleeve it grows dark a hand's breadth from the fold.
      if folded > 0.02, stage.fold > 0 {
        let deep = max(0, stage.fold - at) * layout.long / Float(layout.along)
        let hole = 0.05 + 0.95 * exp(-deep / 0.040)
        let hidden = min(1, stage.fold / 5)
        q.w += (min(q.w, 1) * (1 - hidden) + hole * hidden - q.w) * folded
      }
      out[i] = q
      mean += q
    }
    mean /= Float(around)
    // The sleeve grows narrower, so what is inside fits into what is around it.
    if beyond > 0 {
      let own = girth(row)
      let other = girth(far)
      let room = own / other * (1 - 0.22 * min(1, beyond / 5) * min(1, stage.fold / 6))
      // Deep in the body it is all crushed together, clear of the front.
      let crushed = 1 - 0.5 * Self.ease((-at - 8) / 10)
      let k = (1 + (room - 1) * folded * min(1, beyond / 4)) * crushed
      if inner {
        // A cuff is springy and stands open.
        let top = out[0] - mean
        let front = out[around / 4] - mean
        let e = normalize(top.xyz)
        let f = normalize(front.xyz - e * dot(front.xyz, e))
        let last = (row - Float(layout.along)) / 9
        let open = 0.72 * min(1, (row - stage.back) / 9) * Self.ease(1.6 + last)
        for i in 0..<around {
          let shade = out[i].w
          let a = Float(i) / Float(around) * 2 * .pi
          let round = (e * cos(a) * 1.18 + f * sin(a) * 0.80) * own / (2 * .pi)
          let flat = (out[i].xyz - mean.xyz) * k
          out[i] = SIMD4(mean.xyz + flat + (round - flat) * open, shade)
        }
      } else {
        // Folds that run inwards from the edge and change as the cloth slides past.
        let deep = 0.13 * min(1, beyond / 7) * min(1, max(0, stage.back - row) / 6)
        for i in 0..<around {
          let shade = out[i].w
          let a = Float(i) / Float(around) * 2 * .pi
          let wave = sin(a * 5 + row * 0.05) * 0.6 + sin(a * 8 - row * 0.09 + 1.3) * 0.4
          out[i] = mean + (out[i] - mean) * k * (1 - deep + deep * wave)
          out[i].w = shade * (1 + 0.45 * deep / 0.13 * (wave - 0.35))
        }
      }
    }
    // While it is drawn, folds run from the shoulder towards the finger, and the edge puckers over
    // the narrower cloth inside. They wander as the sleeve comes out, and most of them hang out.
    let pulled = 0.050 * min(1, stage.fold / 9) * (1 - 0.65 * Self.ease(stage.turn * 6 - 5))
    let strain = pulled * min(1, row / 9) * max(0, 1 - max(0, beyond) / 4)
    if strain > 0 {
      let edge = 0.7 * exp(min(0, beyond) / 5) * (1 - stage.turn)
      for i in 0..<around {
        let a = Float(i) / Float(around) * 2 * .pi * stage.sign
        let wave =
          0.62 * sin(a * 3 + row * 0.10 - stage.fold * 0.045)
          + 0.38 * sin(a * 7 - row * 0.065 + stage.fold * 0.03 + 1.1) + edge * sin(a * 12 + 0.5)
        let shade = out[i].w
        out[i] = mean + (out[i] - mean) * (1 + strain * wave)
        out[i].w = min(1, shade * (1 + 3.2 * strain * (wave - 0.4)))
      }
    }
    if at > 0, stage.sway != 0 {
      let angle = stage.sway * stage.sign * pow(at / Float(layout.along), 0.7)
      let (s, c) = (sin(angle), cos(angle))
      for i in 0..<around {
        let d = SIMD2(out[i].x - stage.ring.x, out[i].z - stage.ring.z)
        out[i].x = stage.ring.x + d.x * c - d.y * s
        out[i].z = stage.ring.z + d.x * s + d.y * c
      }
    }
    return (at, folded)
  }
  private func girth(_ row: Float) -> Float {
    let a = min(layout.girth.count - 2, max(0, Int(row)))
    return layout.girth[a] + (layout.girth[a + 1] - layout.girth[a]) * min(1, row - Float(a))
  }
  /// The middle of the ring of cloth at a row of the material: 0 is the seam of the armhole.
  func middle(_ side: Int, _ sleeves: Sleeves, row: Float) -> SIMD3<Float> {
    let points = ring(side, sleeves, row: row)
    return points.reduce(.zero, +) / Float(points.count)
  }
  func ring(_ side: Int, _ sleeves: Sleeves, row: Float) -> [SIMD3<Float>] {
    var points = [SIMD4<Float>](repeating: .zero, count: layout.around)
    _ = ring(stage(side, sleeves), row: row, into: &points)
    return points.map(\.xyz)
  }
  func fold(_ side: Int, _ sleeves: Sleeves) -> SIMD3<Float> {
    middle(side, sleeves, row: stage(side, sleeves).fold)
  }
  func cuff(_ side: Int, _ sleeves: Sleeves) -> SIMD3<Float> {
    middle(side, sleeves, row: Float(layout.along))
  }

  /// The whole sweatshirt at this moment.
  func build(_ sleeves: Sleeves, into out: UnsafeMutableBufferPointer<Vertex>) {
    let left = Self.ease(sleeves.turned.x)
    let right = Self.ease(sleeves.turned.y)
    before.withUnsafeBufferPointer { a in
      after.withUnsafeBufferPointer { b in
        for k in 0..<a.count {
          let share = left + (right - left) * Self.ease((a[k].p.x + 0.10) * 5)
          out[k] = Vertex(
            p: a[k].p + (b[k].p - a[k].p) * share, n: a[k].n + (b[k].n - a[k].n) * share, c: a[k].c)
        }
      }
    }
    var points = [SIMD4<Float>](repeating: .zero, count: layout.around)
    let (w, h, around) = (columns, rows, layout.around)
    let all = Float(layout.along)
    let ribbing = Float(layout.along - layout.cuff)
    for side in 0..<2 {
      let first = layout.vertices + side * w * h
      let stage = stage(side, sleeves)
      for j in 0..<h {
        // The mesh lies closest where the cloth folds, and slides over it as the fold moves on.
        let row: Float
        if j <= Self.out {
          row = stage.fold * (1 - pow(1 - Float(j) / Float(Self.out), 1.35))
        } else {
          let half = Self.inside / 2
          let k = Float(j - Self.out)
          row =
            j - Self.out <= half
            ? stage.fold + (stage.back - stage.fold) * pow(k / Float(half), 1.7)
            : all - (all - stage.back) * pow(2 - k / Float(half), 1.2)
        }
        let (at, _) = ring(stage, row: row, into: &points)
        // The inside of the cuff, seen through its own end.
        let deep = max(0, stage.fold - at) * layout.long / all
        let hollow = row > stage.back ? 0.12 + 0.70 * exp(-deep / 0.05) : 0.5
        let wide = girth(row)
        for i in 0..<w {
          let q = points[i % around]
          let turn = Float(i) / Float(around)
          let down = 0.5 + 0.5 * cos(turn * 2 * .pi)
          let long = (layout.short + (layout.long - layout.short) * down) / all
          let seam = min(row * long, abs(turn - 0.5) * wide)
          out[first + j * w + i] = Vertex(
            p: SIMD4(q.x, q.y, q.z, 4 + 0.9 * hollow), n: SIMD4(0, 0, 0, q.w),
            c: SIMD4((turn - 0.5) * wide, -row * long, (ribbing - row) * long, seam))
        }
      }
      let way: Float = side == 0 ? -1 : 1
      for j in 0..<h {
        for i in 0..<w {
          let k = first + j * w + i
          let a = out[first + j * w + (i + 1) % around].p.xyz
          let b = out[first + j * w + (i + around - 1) % around].p.xyz
          let c = out[first + min(h - 1, j + 1) * w + i].p.xyz
          let d = out[first + max(0, j - 1) * w + i].p.xyz
          let n = cross(a - b, c - d) * way
          let size = length(n)
          let shade = out[k].n.w
          out[k].n = size > 1e-10 ? SIMD4(n / size, shade) : SIMD4(0, -1, 0, shade)
        }
      }
    }
  }
}

extension SIMD4<Float> {
  fileprivate var xyz: SIMD3<Float> { .init(x, y, z) }
}

/// Draws the sweatshirt. The mesh is made anew only when a sleeve has moved.
@MainActor final class SleeveDrawing {
  private struct Held {
    /// What moved() says and how close to the lens it hangs. The reach of the lens in the second.
    var moved, lens: SIMD4<Float>
    /// The upper and lower end of the cords on the flat cloth, and their places in between.
    var hung: SIMD3<Float>
    var left, right: (SIMD4<Float>, SIMD4<Float>)
  }
  private let cloth: SleeveCloth
  private let indices: MTLBuffer
  private var meshes: [MTLBuffer] = []
  private var turn = 0
  private var last: Sleeves?
  init(_ device: MTLDevice) throws {
    guard let cloth = SleeveCloth.shared,
      let indices = device.makeBuffer(
        bytes: cloth.indices, length: cloth.indices.count * 4, options: .storageModeShared)
    else { throw CocoaError(.fileReadCorruptFile) }
    self.cloth = cloth
    self.indices = indices
  }
  private static func eight(_ a: [Float]) -> (SIMD4<Float>, SIMD4<Float>) {
    (SIMD4(a[0], a[1], a[2], a[3]), SIMD4(a[4], a[5], a[6], a[7]))
  }
  func draw(
    _ sleeves: Sleeves, reach: Float, state: MTLRenderPipelineState,
    with command: MTLRenderCommandEncoder
  ) {
    guard sleeves.rise > 0 else { return }
    var shape = sleeves
    shape.rise = 1
    // With both sleeves inside and no swing left, nothing in the cloth moves.
    if shape.turned == .zero, shape.swing.max() < 0 { shape.time = 0 }
    if shape != last || meshes.isEmpty {
      // The GPU may still be reading the last two.
      let size = cloth.vertexCount * MemoryLayout<SleeveCloth.Vertex>.stride
      if meshes.count < 4, let mesh = command.device.makeBuffer(length: size, options: .storageModeShared) {
        meshes.append(mesh)
        turn = meshes.count - 1
      } else {
        turn = (turn + 1) % meshes.count
      }
      let base = meshes[turn].contents().bindMemory(
        to: SleeveCloth.Vertex.self, capacity: cloth.vertexCount)
      cloth.build(shape, into: UnsafeMutableBufferPointer(start: base, count: cloth.vertexCount))
      last = shape
    }
    var held = Held(
      moved: SIMD4(Sleeves.moved(rise: sleeves.rise, time: sleeves.time), Sleeves.close),
      lens: SIMD4(Sleeves.eye, reach / Sleeves.reach),
      hung: SIMD3(cloth.layout.hung[0], cloth.layout.hung[1], cloth.layout.hung[2]),
      left: Self.eight(cloth.layout.cords[0]), right: Self.eight(cloth.layout.cords[1]))
    command.setRenderPipelineState(state)
    command.setVertexBuffer(meshes[turn], offset: 0, index: 0)
    command.setVertexBytes(&held, length: MemoryLayout<Held>.stride, index: 8)
    command.setFragmentBytes(&held, length: MemoryLayout<Held>.stride, index: 8)
    command.drawIndexedPrimitives(
      type: .triangle, indexCount: cloth.indices.count, indexType: .uint32, indexBuffer: indices,
      indexBufferOffset: 0)
  }
}
