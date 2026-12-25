import CoreGraphics
import Foundation
import Testing
import simd

@testable import Kitchen

private let shapes: [Float] = [4.0 / 3, 1.5, 16.0 / 9, 2.05, 19.5 / 9, 21.0 / 9]
private let stages = (0...50).map { Float($0) / 50 }

@Test func theSweatshirtIsWholeAtEveryStage() throws {
  let cloth = try SleeveCloth()
  var mesh = [SleeveCloth.Vertex](
    repeating: .init(p: .zero, n: .zero, c: .zero), count: cloth.vertexCount)
  #expect(cloth.indices.allSatisfy { $0 < cloth.vertexCount })
  for k in stages {
    // One sleeve ahead of the other, and swinging.
    let sleeves = Sleeves(turned: [k, 1 - k], swing: [0.3 * k, 2], time: 7 * k)
    mesh.withUnsafeMutableBufferPointer { cloth.build(sleeves, into: $0) }
    #expect(
      mesh.allSatisfy { v in
        (0..<4).allSatisfy { v.p[$0].isFinite && v.n[$0].isFinite && v.c[$0].isFinite }
          && abs(v.p.x) < 0.8 && abs(v.p.z) < 0.8 && abs(length(SIMD3(v.n.x, v.n.y, v.n.z))) < 1.01
      })
  }
}

@Test func aSleeveKeepsItsLength() throws {
  let cloth = try SleeveCloth()
  let layout = cloth.layout
  let long = (layout.long + layout.short) / 2 / Float(layout.along)
  for side in 0..<2 {
    for k in stages {
      let sleeves = Sleeves(turned: [k, k])
      // The part that can be seen hanging is within a twentieth. What is crushed together inside
      // the body, out of sight, may be up to a sixth short.
      let hanging = min(Float(layout.along), k * Float((layout.frames - 1) * layout.step))
      var last = cloth.ring(side, sleeves, row: 0)
      var out: Float = 0
      var sum: Float = 0
      for step in 1...layout.along * 2 {
        let row = Float(step) / 2
        let next = cloth.ring(side, sleeves, row: row)
        for i in next.indices { sum += distance(last[i], next[i]) }
        if row <= hanging { out = sum / row }
        last = next
      }
      let each = Float(layout.around) * long
      if hanging > 20 { #expect(abs(out / each - 1) < 0.05, "\(side) \(k) \(out / each)") }
      #expect(abs(sum / Float(layout.along) / each - 1) < 0.16, "\(side) \(k) \(sum / Float(layout.along) / each)")
    }
  }
}

@Test func theCuffRunsSteadilyOutwards() throws {
  let cloth = try SleeveCloth()
  for side in 0..<2 {
    var before: Float = -1
    var low: Float = -1
    for k in stages {
      let sleeves = Sleeves(turned: [k, k])
      let far = distance(cloth.cuff(side, sleeves), cloth.middle(side, sleeves, row: 0))
      let y = sleeves.cuff(side, aspect: 2).y
      // It lets go of the finger at the end and falls straight down.
      if k > 0.06, k < 0.84 { #expect(far > before, "side \(side), \(k): \(before) \(far)") }
      if k > 0.06 { #expect(y > low - (k < 0.84 ? 0.001 : 0.03), "side \(side), \(k): \(low) \(y)") }
      (before, low) = (far, max(low, y))
    }
    // Turned, it hangs inside the picture, above the lower edge.
    #expect(low > 0.85 && low < 0.99, "\(low)")
  }
}

@Test func aTouchFindsItsArmholeInEveryPicture() {
  for aspect in shapes {
    for side in 0..<2 {
      for k in stages {
        var sleeves = Sleeves(turned: side == 0 ? [k, 0] : [0, k])
        sleeves.time = 40 * k
        let hole = sleeves.armhole(side, aspect: aspect)
        let fold = sleeves.fold(side, aspect: aspect)
        #expect(hole.min() > 0 && hole.max() < 1)
        #expect(fold.min() > 0 && fold.max() < 1, "\(aspect) \(side) \(k) \(fold)")
        #expect(side == 0 ? hole.x < 0.5 : hole.x > 0.5)
        #expect(sleeves.side(at: hole, aspect: aspect) == side)
        #expect(sleeves.side(at: fold, aspect: aspect) == side)
        #expect(sleeves.side(at: hole + [0.04 / aspect, 0.05], aspect: aspect) == side)
      }
      #expect(Sleeves().side(at: [0.5, 0.5], aspect: aspect) == nil)
      #expect(Sleeves().side(at: [0.5, 0.95], aspect: aspect) == nil)
    }
  }
}

@Test func aDragOnlyEverDrawsTheSleeveOut() {
  for side in 0..<2 {
    let out: Float = side == 0 ? -1 : 1
    var last: Float = 0
    for step in 0...100 {
      let far = Float(step) / 100
      let now = Sleeves.drawn(from: 0, by: [out * 0.35 * far, 0.75 * far], side: side)
      #expect(now >= last && now <= 1)
      last = now
    }
    #expect(last == 1)
    // It sticks at first: a tenth of the way does much less than a tenth.
    #expect(Sleeves.drawn(from: 0, by: [0, 0.074], side: side) < 0.06)
    // A second drag goes on from the first one, and nobody can push a sleeve back in for good.
    for start in stages { #expect(abs(Sleeves.drawn(from: start, by: .zero, side: side) - start) < 1e-3) }
    #expect(Sleeves.drawn(from: 0.4, by: [0, 0.2], side: side) > 0.5)
    #expect(Sleeves.drawn(from: 0, by: [-out * 0.3, -0.3], side: side) == 0)
  }
}

@Test func aSleeveFinishesByItself() {
  #expect(Sleeves.tapped(from: 0, after: 0) == 0)
  #expect(Sleeves.tapped(from: 0.3, after: Sleeves.tap) == 1)
  var last: Float = 0
  for k in stages {
    let now = Sleeves.tapped(from: 0, after: k * Sleeves.tap)
    #expect(now >= last && now <= 1)
    last = now
  }
  var sleeves = Sleeves(turned: [0.86, 0.5])
  var widest: Float = 0
  for _ in 0..<30 * 8 {
    sleeves.advance(by: 1 / 30, held: sleeves.time < 0.5 ? 0 : nil)
    if sleeves.time < 0.5 { #expect(abs(sleeves.sway(0)) < 0.011) }
    widest = max(widest, abs(sleeves.sway(0)))
  }
  #expect(sleeves.turned.x == 1 && sleeves.turned.y == 0.5 && !sleeves.done)
  // It hangs almost still again, and hung still while it was in the hand.
  #expect(abs(sleeves.sway(0)) < 0.02)
  #expect(widest > 0.08 && widest < 0.2)
  // A finger that is still down cannot stop a sleeve that has given way.
  sleeves.turned = [0.9, 0]
  sleeves.draw(0, from: 0, by: [0, 0.5])
  #expect(sleeves.turned.x == 0.9)
  // Drawn out in one go or tapped, it swings as well, but only once it is let go.
  sleeves = Sleeves()
  sleeves.draw(0, from: 0, by: [-0.4, 0.8])
  sleeves.advance(by: 0.3, held: 0)
  #expect(sleeves.turned.x == 1 && abs(sleeves.sway(0)) < 0.011)
  sleeves.advance(by: 0.3)
  #expect(abs(sleeves.sway(0)) > 0.08)
  for step in 1...40 {
    sleeves.tap(1, from: 0, after: Float(step) / 30)
    sleeves.advance(by: 1 / 30)
  }
  #expect(sleeves.done && sleeves.swing.y > 0.3)
}

@MainActor @Test func theSweatshirtIsOnlyDrawnWhileItIsHeld() throws {
  let renderer = try PierRenderer()
  func picture(_ sleeves: Sleeves?) throws -> Data {
    var shot = PierShot(clock: 3)
    shot.view = PierView(eye: [-10.97, -1.36, 1.82], yaw: 0.51, pitch: -0.45)
    shot.people = []
    shot.sleeves = sleeves
    let image = try renderer.still(shot, width: 260, height: 120)
    return try #require(image.dataProvider?.data) as Data
  }
  let nobody = try picture(nil)
  #expect(try picture(Sleeves(rise: 0)) == nobody)
  let held = try picture(Sleeves())
  #expect(zip(held, nobody).filter { abs(Int($0) - Int($1)) > 12 }.count > held.count / 10)
}
