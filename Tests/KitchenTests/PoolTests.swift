import AVFoundation
import Foundation
import ImageIO
import Metal
import Testing
import simd
@testable import Kitchen

private func gallery(_ bookmark: PoolProgress = .init()) throws -> PoolSequence {
  try PoolSequence(script: Line.load("Pool/Lines.json"), from: bookmark)
}

private extension PoolSequence {
  mutating func settle() {
    for _ in 0..<500 where !ready { advance(by: 0.1) }
  }
  mutating func choose(_ action: PoolChoice) {
    act(action)
    settle()
  }
}

@Test func poolKeepsTheRedCapStillUntilThePlayerMoves() throws {
  var scene = try gallery()
  scene.act(.enter)
  #expect(scene.step == .stop)
  scene.act(.phone)
  scene.advance(by: 1.5)
  scene.act(.approach)
  scene.act(.compare)
  scene.act(.enter)
  #expect(scene.step == .doors && scene.comparing)
  scene.act(.lower)
  scene.act(.enter)
  let swimmer = try #require(scene.shot.swim)
  #expect(swimmer.act == "start" && swimmer.time == 0)
  scene.advance(by: 123)
  #expect(scene.step == .still && scene.shot.swim == swimmer)
  scene.act(.closer)
  scene.advance(by: 2)
  let moving = try #require(scene.shot.swim)
  #expect(moving.act == "lap" && moving.time > 0)
  scene.advance(by: 4)
  for _ in 0..<2 {
    scene.act(.call)
    scene.advance(by: 0.11)
    #expect(scene.track.line?.voice.name == "where")
    scene.advance(by: 1.91)
    #expect(scene.track.line?.voice.name == "here")
    scene.act(.turn)
    #expect(scene.step == .closer)
    scene.settle()
  }
  scene.act(.turn)
  #expect(scene.step == .machine && scene.shot.face != nil)
}

@Test func poolStrokeJoinsThePushAndBothTurns() throws {
  struct Layout: Decodable { let people: [String: Cast.Member] }
  let cast = try JSONDecoder().decode(Layout.self, from: Data(contentsOf: Resources.url("Pier/Cast.json")))
  let rig = try #require(cast.people["sara"]?.skeleton)
  let stroke = try Acts(Data(contentsOf: Resources.url("Pool/Acts.bin")),
                        index: Data(contentsOf: Resources.url("Pool/Acts.json")))
  let frames = try #require(stroke.act("lap")?.count)
  #expect(stroke.duration("lap") == 44 && stroke.act("lap")?.loop == true)
  let impacts = try JSONDecoder().decode([SIMD4<Float>].self,
    from: Data(contentsOf: Resources.url("Pool/Impacts.json")))
  #expect(!impacts.isEmpty)
  for entry in impacts {
    let pose = try #require(stroke.pose(.init(act: "lap", time: Double(entry.z)), on: rig))
    let error = [9, 20, 15, 26].map { j in
      simd_distance(pose[j] * SIMD4(rig.rest[j], 1), SIMD4(entry.x, entry.y, 0, 1))
    }
    #expect(error.min()! < 0.001)
  }
  var previous = try #require(stroke.pose(.init(act: "start", time: 0.8), on: rig))
  var largest: Float = 0
  var left: Float = -1, right: Float = -1
  for i in 0...frames {
    let pose = try #require(stroke.pose(.init(act: "lap", time: Double(i)/30), on: rig))
    for j in rig.rest.indices {
      // A shortest-path blend can jump to the opposite arc during a recovery.
      let cosine = abs(simd_dot(simd_quatf(previous[j]).vector, simd_quatf(pose[j]).vector))
      largest = max(largest, 2*acos(min(1, cosine)))
      if i == 0 {
        #expect(simd_distance(previous[j].columns.3, pose[j].columns.3) < 0.001)
      }
    }
    left = max(left, (pose[18] * SIMD4(rig.rest[18], 1)).z)
    right = max(right, (pose[7] * SIMD4(rig.rest[7], 1)).z)
    previous = pose
  }
  #expect(largest < 0.55 && left > 0.15 && right > 0.15)
}

@Test(arguments: [PoolProgress.Coffee.cup, .ten])
func poolCoffeeAndBothOrders(_ drink: PoolProgress.Coffee) throws {
  var scene = try gallery(.init(step: .machine))
  scene.act(.offer)
  #expect(scene.progress.coffee == nil)
  scene.choose(.talk)
  if drink == .ten {
    scene.choose(.pocket)
    #expect(scene.shot.plate == .pocket)
    scene.choose(.coin)
    #expect(scene.track.heard("thanks") && !scene.track.heard("sugar"))
  } else {
    scene.act(.offer)
    scene.advance(by: 3.2)
    #expect(scene.shot.sip > 0.94)
    scene.settle()
    #expect(scene.track.heard("sugar") && !scene.track.heard("thanks"))
  }
  #expect(scene.progress.coffee == drink)
  scene.choose(.ask)
  #expect(scene.track.heard("site") && scene.track.heard("six"))
  #expect(scene.track.heard("cap") && scene.track.heard("waited") && scene.track.heard("feet"))
  #expect(scene.step == .interview && scene.shot.plate == .radio)
  #expect(scene.track.heard("listen") && !scene.canReplay)
  scene.act(.walk)
  #expect(scene.step == .interview && scene.playback == nil)
  scene.choose(.play)
  #expect(scene.step == .heard && scene.track.heard("which"))
  scene.choose(.walk)
  scene.advance(by: 1.1)
  scene.act(.read)
  scene.act(.blocks)
  #expect(scene.progress.seen.isEmpty && !scene.progress.foundBlocks)
  let before = try #require(scene.shot.swim)
  scene.act(.walk)
  scene.advance(by: 0.3)
  // She does not jump in the lane while the window is still in sight.
  #expect(scene.shot.plate == .near && abs((scene.shot.swim?.time ?? 0)-before.time-0.3) < 0.001)
  scene.advance(by: 1.7)
  #expect(scene.shot.plate == .middle)
  scene.act(.blocks)
  #expect(!scene.progress.foundBlocks)
  scene.settle()
  scene.advance(by: 1.1)
  let readFirst = drink == .ten
  if !readFirst {
    scene.advance(by: 10)
    #expect(scene.wiping && !scene.seen)
    scene.settle()
    #expect(scene.shot.wipe == 1)
  }
  scene.choose(readFirst ? .read : .blocks)
  scene.act(.follow)
  #expect(!scene.canFollow && scene.step == .window)
  scene.choose(readFirst ? .blocks : .read)
  #expect(scene.canFollow && scene.progress.seen == [.far])
  #expect(scene.track.heard("deep") && scene.track.heard("over") && scene.track.heard("across"))
  #expect(!scene.track.knows("shallow") && !scene.track.knows("stand"))
  scene.choose(.walk)
  scene.act(.follow)
  #expect(scene.step == .window && !scene.canFollow)
  scene.choose(.walk)
  scene.act(.read)
  scene.advance(by: 0.3)
  #expect(scene.track.line?.voice.name == "deep")
  scene.settle()
  scene.act(.follow)
  #expect(scene.step == .following && !scene.ready)
  scene.advance(by: 6)
  #expect(scene.shot.plate == .east && abs((scene.shot.swim?.time ?? 0)-25.2) < 0.001)
  scene.advance(by: 8)
  #expect(scene.shot.plate == .west && abs((scene.shot.swim?.time ?? 0)-33.2) < 0.001)
  #expect(scene.heard.contains { $0.name == "Return" })
  scene.act(.read)
  scene.advance(by: PoolSequence.crossing-14+0.01)
  #expect(scene.step == .destination && scene.window == .near && scene.shot.plate == .near)
  scene.act(.read)
  #expect(!scene.both)
  scene.settle()
  #expect(scene.track.heard("wall") && scene.shot.wipe == 1 && scene.numberAvailable)
  scene.choose(.read)
  #expect(scene.both && scene.step == .matched && scene.track.heard("shallow"))
  #expect(scene.track.heard("stand") && scene.track.heard("foundher") && scene.track.heard("know"))
  let answer: PoolProgress.Answer = readFirst ? .belt : .think
  if answer == .think {
    scene.act(.desk)
    #expect(scene.shot.answer == nil && scene.shot.asked < -5)
    for _ in 0..<190 where scene.step == .desk {
      scene.advance(by: 0.1)
      // He answers a second and a half after she has finished.
      if scene.shot.plate == .desk, let answer = scene.shot.answer {
        #expect(answer >= 0 && abs(scene.shot.asked - answer - 1.57) < 0.01)
      }
    }
    #expect(scene.progress.asked && scene.track.heard("sorry"))
  } else {
    scene.act(.leave)
    #expect(!scene.track.knows("desk"))
  }
  scene.settle()
  #expect(scene.step == .outside)
  scene.act(.answer(answer))
  #expect(scene.progress.answer == nil && !scene.track.knows("tomas"))
  scene.act(.tomas)
  #expect(scene.step == .memory && !scene.ready)
  scene.act(.answer(answer))
  #expect(scene.progress.answer == nil && scene.track.knows("tomas"))
  scene.settle()
  #expect(scene.track.heard("swimming") && scene.track.heard("standing"))
  scene.choose(.answer(answer))
  #expect(scene.track.heard(answer == .belt ? "ages" : "good"))
  scene.advance(by: 10)
  #expect(scene.finished && scene.heard.isEmpty && scene.both && scene.progress.answer == answer)
}

/// The waves are worked out as she swims. Look at the numbers themselves, since a single one that is
/// not a number spreads over the whole lane.
@MainActor @Test func poolWaterStaysCalmAroundTheSwimmer() throws {
  struct Layout: Decodable { let people: [String: Cast.Member] }
  let cast = try JSONDecoder().decode(Layout.self, from: Data(contentsOf: Resources.url("Pier/Cast.json")))
  let rig = try #require(cast.people["sara"]?.skeleton)
  let stroke = try Acts(Data(contentsOf: Resources.url("Pool/Acts.bin")),
                        index: Data(contentsOf: Resources.url("Pool/Acts.json")))
  let device = try #require(MTLCreateSystemDefaultDevice())
  let library = try device.makeLibrary(source: PoolRenderer.shaders(), options: nil)
  let queue = try #require(device.makeCommandQueue())
  let water = try PoolWater(device, library: library, stroke: stroke, skeleton: rig)
  let columns = PoolWater.columns, rows = PoolWater.rows
  let copy = try #require(device.makeBuffer(length: columns*rows*8, options: .storageModeShared))
  /// Highest wave and steepest slope anywhere in the lane.
  func waves(_ cue: ActCue) throws -> SIMD2<Float> {
    let buffer = try #require(queue.makeCommandBuffer())
    water.update(cue, time: Float(cue.time), eye: SIMD3(12, -2.7, 1.95), size: SIMD2(1600, 740), on: buffer)
    let blit = try #require(buffer.makeBlitCommandEncoder())
    blit.copy(from: water.surface, sourceSlice: 0, sourceLevel: 0, sourceOrigin: .init(),
              sourceSize: .init(width: columns, height: rows, depth: 1), to: copy, destinationOffset: 0,
              destinationBytesPerRow: columns*8, destinationBytesPerImage: columns*rows*8)
    blit.endEncoding()
    buffer.commit()
    buffer.waitUntilCompleted()
    let cells = UnsafeBufferPointer(start: copy.contents().assumingMemoryBound(to: SIMD4<Float16>.self),
                                    count: columns*rows)
    #expect(cells.allSatisfy { $0.x.isFinite && $0.y.isFinite && $0.z.isFinite })
    return cells.reduce(into: .zero) {
      $0 = SIMD2(max($0.x, abs(Float($1.x))), max($0.y, simd_length(SIMD2(Float($1.y), Float($1.z)))))
    }
  }
  // At the wall she stands still, so there is hardly a wave. From the first stroke on there are waves,
  // though never a storm: through the push, a length, both turns and the join of the loop.
  #expect(try waves(.init(act: "start", time: 0)).x < 0.02)
  for start in [0, 5, 21, 38, 43.2] {
    for frame in 0..<30 {
      let wave = try waves(.init(act: "lap", time: (start+Double(frame)/30).truncatingRemainder(dividingBy: 44)))
      #expect((0.01...0.13).contains(wave.x) && wave.y < 1.2)
    }
  }
}

@Test func poolRadioReplaysInPlace() throws {
  for step in [PoolProgress.Step.heard, .window, .destination, .matched] {
    var scene = try gallery(.init(step: step, window: step == .window ? .far : .near, seen: [.far],
                                  wiped: [.near], foundBlocks: true, coffee: .ten))
    scene.settle()
    let progress = scene.progress
    #expect(scene.waveform.max()! > 0.5 && scene.waveform.contains(0))
    #expect((19...21).contains(scene.recordingLength))
    for _ in 0..<2 {
      #expect(scene.canReplay)
      scene.act(.play)
      #expect(scene.showingPhone && !scene.ready && scene.shot.plate == .radio)
      #expect(scene.level("Hall") < 0.4)
      var cursor = 0.0
      for item in PoolSequence.interview {
        cursor += item.gap
        let line = try #require(scene.track.script[item.key])
        scene.advance(by: cursor + 0.1 - scene.playhead)
        #expect(scene.track.line?.voice.name == item.key)
        #expect(scene.heard.contains { $0.name == item.key })
        #expect(line.who == (item.key == "report" ? "reporter" : "witness"))
        scene.act(.play)
        scene.act(.walk)
        #expect(abs(scene.playhead - cursor - 0.1) < 0.001)
        cursor += line.seconds
      }
      scene.settle()
      #expect(!scene.showingPhone && scene.progress == progress)
    }
  }
}

@Test func poolBookmarksLeaveSaturdayAlone() throws {
  let name = "PoolTesting-" + UUID().uuidString
  let store = try #require(UserDefaults(suiteName: name))
  defer { store.removePersistentDomain(forName: name) }
  let saturday = DepthProgress(chapter: nil, step: .end)
  saturday.save(to: store)
  let legacy = Data(#"{"step":"ladder","window":"far","seen":["far","near"],"wiped":["near"],"compared":true,"asked":false,"coffee":"ten"}"#.utf8)
  store.set(legacy, forKey: "lovvik-gallery-1")
  let migrated = try #require(PoolProgress.load(from: store))
  #expect(migrated == PoolProgress(step: .question, compared: true, coffee: .ten))
  var saved = migrated
  for step in PoolProgress.Step.allCases where step != .end {
    saved.step = step
    if step == .window { saved.window = .far; saved.foundBlocks = true; saved.seen = [.far] }
    if step == .destination { saved.window = .near }
    if step == .matched { saved.wiped = [.near]; saved.seen = [.near, .far] }
    if step == .reply { saved.answer = .belt }
    saved.save(to: store)
    let scene = try gallery(.start(.resumed, store: store))
    #expect(scene.progress == saved)
    #expect(PoolProgress.start(.again, store: store) == PoolProgress())
  }
  saved.step = .end
  saved.save(to: store)
  #expect(PoolProgress.load(from: store)?.answer == .belt)
  #expect(PoolProgress.start(.resumed, store: store).step == .stop)
  #expect(DepthProgress.load(from: store) == saturday)
}

@Test func galleryCamerasKeepTargetsOnScreen() throws {
  let views = try PoolShot.Camera.load()
  func size(_ file: String) throws -> SIMD2<Double> {
    let source = try #require(CGImageSourceCreateWithURL(try Resources.url("Pool/" + file) as CFURL, nil))
    let image = try #require(CGImageSourceCreateImageAtIndex(source, 0, nil))
    return SIMD2(Double(image.width), Double(image.height))
  }
  for plate in PoolShot.Plate.allCases {
    let picture = try size(plate.rawValue + ".jpg"), view = try #require(views[plate.rawValue])
    // The player can turn her head in exactly those views that have the pool in them.
    #expect((view.around != nil) == PoolSurface.plates.contains(plate))
    guard let around = view.around else {
      #expect(picture.x == picture.y*2 && picture.x >= 1920)
      continue
    }
    #expect(abs(picture.x/picture.y-Double((around.y-around.x)/(around.w-around.z))) < 0.003)
    #expect(picture.x/Double(around.y-around.x)*Double.pi/180 > 31)
    // Wherever she swims, the water needs to know what stands in front of it and what it mirrors.
    #expect(try size(plate.rawValue + "Water.png") == picture)
    let mirror = try size(plate.rawValue + "Mirror.jpg")
    #expect(abs(mirror.x/mirror.y-2.56) < 0.01)
  }
  for aspect: Float in [1.5, 1.778, 2.17, 2.35] {
    for side in PoolProgress.Window.allCases {
      let scene = try gallery(.init(step: .window, window: side))
      let shot = scene.shot
      let view = try #require(views[shot.plate.rawValue])
      let p = try #require(shot.screen(view.number, in: view, aspect: aspect))
      #expect((0.2...0.8).contains(p.x) && (0.25...0.78).contains(p.y))
      if side == .far {
        #expect(view.blocks.count == 5)
        for block in view.blocks {
          let point = try #require(shot.screen(block, in: view, aspect: aspect))
          #expect((0.03...0.8).contains(point.x) && (0.15...0.55).contains(point.y))
          #expect(simd_distance(point, p) > 0.18)
        }
      }
    }
    let display = try #require(views["Radio"]?.display)
    let crop = try gallery(.init(step: .interview)).shot.crop(aspect)
    #expect(display.x < crop.z && display.y*2 < crop.w)
  }
  let saturday = try #require(views["Entrance"])
  let monday = try #require(views["Doors"])
  #expect(saturday.eye == monday.eye && saturday.at == monday.at && saturday.lens == monday.lens)
}

/// However far she turns her head, on whatever screen, the edge of the picture never comes into view.
@Test func poolViewsHoldWhateverThePlayerLooksAt() throws {
  let views = try PoolShot.Camera.load()
  func check(_ scene: PoolSequence, _ least: Float) throws {
    let shot = scene.shot
    guard PoolSurface.plates.contains(shot.plate) else { return }
    let view = try #require(views[shot.plate.rawValue]), around = try #require(view.around)
    let baked = view.axes
    for aspect: Float in [1.333, 1.5, 1.778, 2.17, 2.35] {
      #expect(shot.room(.zero, in: view, aspect: aspect) == .zero)
      for turn in [SIMD2<Float>(3, 0), SIMD2(-3, 0), SIMD2(0, 2), SIMD2(0, -2), SIMD2(3, 2), SIMD2(-3, 2),
                   SIMD2(3, -2), SIMD2(-3, -2), SIMD2(0.3, 0.1)] {
        var turned = shot
        turned.look = turn
        let live = turned.sight(view, aspect: aspect), crop = turned.crop(aspect)
        #expect(abs(live.right.z) < 1e-5 && live.up.z > 0.5)
        for corner in (0...8).flatMap({ i in [0, 1].flatMap { [SIMD2(Float(i)/8, $0), SIMD2($0, Float(i)/8)] } }) {
          let p = SIMD2(crop.x, crop.y) + (corner-0.5)*SIMD2(crop.z, crop.w) - 0.5
          let ray = simd_normalize(live.forward + (live.right*p.x - live.up*p.y*0.5)*36/turned.lens(view))
          let across = atan2(simd_dot(ray, baked.right), simd_dot(ray, baked.forward))
          let height = asin(simd_dot(ray, baked.up))
          #expect(across >= around.x-1e-4 && across <= around.y+1e-4, "\(shot.plate) \(aspect) \(turn)")
          #expect(height >= around.z-1e-4 && height <= around.w+1e-4, "\(shot.plate) \(aspect) \(turn)")
        }
      }
      // And there is enough of it to be worth the swipe.
      let left = shot.room(SIMD2(-3, 0), in: view, aspect: aspect).x
      let right = shot.room(SIMD2(3, 0), in: view, aspect: aspect).x
      #expect(right-left > least, "\(shot.plate) \(aspect) \(left) \(right)")
    }
  }
  try check(try gallery(.init(step: .still)), 1.4)
  for side in PoolProgress.Window.allCases {
    var scene = try gallery(.init(step: .window, window: side))
    try check(scene, 0.75)
    scene.act(.walk)
    for _ in 0..<40 { scene.advance(by: 0.1); try check(scene, 0.4) }
  }
  for step in [PoolProgress.Step.closer, .following] {
    var scene = try gallery(.init(step: step))
    for _ in 0..<220 where scene.step == step { scene.advance(by: 0.1); try check(scene, 0.75) }
  }
}

@Test func poolViewFollowsTheFingerAlongTheEdge() throws {
  let views = try PoolShot.Camera.load(), degree = Float.pi/180
  func check(_ shot: PoolShot) throws {
    let view = try #require(views[shot.plate.rawValue])
    for aspect: Float in [1.333, 1.778, 2.17] {
      // One degree at a time to a corner, and from there along both sides.
      for path in [[SIMD2<Float>(1, 0), SIMD2(0, 1), SIMD2(-1, 0), SIMD2(0, -1), SIMD2(1, 0)],
                   [SIMD2(-1, 0), SIMD2(0, -1), SIMD2(1, 0), SIMD2(0, 1), SIMD2(-1, 0)],
                   [SIMD2(0.8, -0.6), SIMD2(-1, 0), SIMD2(0.6, 0.8), SIMD2(-1, 0)]] {
        var at = SIMD2<Float>.zero
        for way in path {
          for _ in 0..<130 {
            let next = shot.turned(at, by: way*degree, in: view, aspect: aspect), moved = next-at
            #expect(simd_length(moved) <= degree*1.001, "\(shot.plate) \(aspect) \(at/degree) \(moved/degree)")
            #expect(simd_dot(moved, way) >= -1e-5)
            #expect(simd_distance(shot.room(next, in: view, aspect: aspect), next) < 1e-4)
            at = next
          }
        }
      }
      // A quick flick ends inside as well.
      let far = shot.turned(.zero, by: SIMD2(2, -1), in: view, aspect: aspect)
      #expect(simd_distance(shot.room(far, in: view, aspect: aspect), far) < 1e-4)
    }
  }
  try check(gallery(.init(step: .still)).shot)
  for (side, sign) in [(PoolProgress.Window.near, Float(1)), (.far, -1)] {
    let shot = try gallery(.init(step: .window, window: side)).shot
    try check(shot)
    // Looking down beside the pool does not swing the view back to the middle.
    let view = try #require(views[shot.plate.rawValue])
    var at = SIMD2<Float>.zero
    for _ in 0..<35 { at = shot.turned(at, by: SIMD2(sign*degree, 0), in: view, aspect: 2.17) }
    let aside = at.x
    for _ in 0..<30 { at = shot.turned(at, by: SIMD2(0, -degree), in: view, aspect: 2.17) }
    #expect(abs(aside) > 30*degree && abs(at.x-aside) < 5*degree && at.y < -12*degree, "\(at/degree)")
    // And at the lowest view she can still turn.
    for _ in 0..<35 { at = shot.turned(at, by: SIMD2(-sign*degree, 0), in: view, aspect: 2.17) }
    #expect(abs(at.x) < 8*degree)
  }
  var scene = try gallery(.init(step: .following))
  for _ in 0..<19 { scene.advance(by: 1); if scene.shot.tracking { try check(scene.shot) } }
}

@Test func poolCameraLeansInOnceForEachReading() throws {
  var scene = try gallery(.init(step: .window, window: .far, foundBlocks: true))
  var before = scene.shot, leaned = 0
  // From the far figures to the near ones, without a jump in the size of the picture.
  for _ in 0..<3000 where scene.step != .desk {
    if scene.numberAvailable { scene.act(.read) } else if scene.canFollow { scene.act(.follow) }
    scene.advance(by: 1.0/30)
    let shot = scene.shot
    if shot.plate == before.plate, shot.shade < 0.9, scene.step != .following {
      #expect(abs(shot.zoom-before.zoom) < 0.02, "\(scene.step) \(scene.elapsed)")
      if shot.zoom > 1.2, before.zoom <= 1.2 { leaned += 1 }
    }
    before = shot
    if scene.step == .matched, scene.elapsed > 3 { break }
  }
  #expect(scene.step == .matched && leaned == 2)
}

@Test func poolLooksAboutAndReturnsToTheStory() throws {
  // At a window the view stays where it was left, and nothing is read or wiped behind the player's back.
  var scene = try gallery(.init(step: .window, window: .far))
  scene.advance(by: 1)
  #expect(scene.canLook && scene.shot.look == .zero)
  for _ in 0..<40 {
    scene.act(.look(SIMD2(-0.01, 0.003)))
    scene.advance(by: 0.25)
  }
  #expect(!scene.wiping && simd_distance(scene.shot.look, SIMD2(-0.4, 0.12)) < 0.02)
  scene.act(.rest)
  scene.advance(by: 2)
  #expect(!scene.wiping && simd_distance(scene.shot.look, SIMD2(-0.4, 0.12)) < 0.002)
  // Then she wipes the glass, looking at what she does.
  scene.advance(by: 1.1)
  #expect(scene.wiping && !scene.canLook)
  scene.act(.look(SIMD2(1, 0)))
  for _ in 0..<14 { scene.advance(by: 0.1) }
  #expect(simd_length(scene.shot.look) < 0.01)
  scene.settle()
  scene.act(.look(SIMD2(0.2, 0)))
  scene.act(.rest)
  scene.advance(by: 2)
  scene.choose(.read)
  #expect(simd_length(scene.shot.look) < 0.01 && scene.seen)
  // Another window begins with its own view.
  scene.act(.look(SIMD2(-0.3, 0)))
  scene.advance(by: 0.5)
  scene.act(.walk)
  scene.advance(by: 0.5)
  #expect(scene.shot.look.x < -0.25 && scene.shot.plate == .far)
  scene.advance(by: 1)
  #expect(scene.shot.look == .zero && scene.shot.plate == .middle)
  // On the way with the red cap the view goes back to her, though not under the finger.
  scene = try gallery(.init(step: .following))
  scene.advance(by: 6)
  scene.act(.look(SIMD2(0.4, 0)))
  scene.advance(by: 3)
  #expect(scene.shot.look.x > 0.39)
  scene.act(.rest)
  for _ in 0..<30 { scene.advance(by: 0.1) }
  #expect(scene.shot.plate == .east && abs(scene.shot.look.x) < 0.09)
  #expect(!scene.ready)
  // Nowhere else.
  scene = try gallery(.init(step: .machine))
  scene.act(.look(SIMD2(0.4, 0)))
  scene.advance(by: 1)
  #expect(!scene.canLook && scene.aim == .zero && scene.shot.look == .zero)
  // The story goes on even if the finger never leaves the screen.
  scene = try gallery(.init(step: .destination, window: .near, seen: [.far], foundBlocks: true))
  scene.advance(by: 0.5)
  scene.act(.look(SIMD2(0.2, 0)))
  scene.settle()
  for _ in 0..<80 where !scene.numberAvailable { scene.advance(by: 0.1) }
  #expect(scene.numberAvailable)
  // Or never stops looking.
  scene = try gallery(.init(step: .destination, window: .near, seen: [.far], foundBlocks: true))
  scene.act(.look(SIMD2(0.5, 0)))
  for i in 0..<1600 where !scene.numberAvailable {
    let before = scene.shot.look
    scene.act(.look(SIMD2(i/60 % 2 == 0 ? 0.002 : -0.002, 0)))
    scene.advance(by: 1.0/60)
    // The finger is still there when she turns back to the glass. The view must not be snatched away.
    #expect(i < 20 || simd_distance(scene.shot.look, before) < 0.045, "\(scene.elapsed)")
  }
  #expect(scene.numberAvailable && simd_length(scene.shot.look) < 0.01)
  // A finger that is lifted does not take the story on while the phone rings.
  #expect(!scene.resumes(.rest) && !scene.resumes(.look(.zero)) && scene.resumes(.read) && scene.resumes(.touch))
}

@Test func poolDialogueAndFoley() throws {
  let script = try Line.load("Pool/Lines.json")
  let lips = try JSONDecoder().decode([String: Performance.Line].self,
    from: Data(contentsOf: Resources.url("Pool/Face.json")))
  #expect(script.count == 47)
  let files = (Array(script.keys) + PoolSequence.sounds).map { PoolSequence.file($0).lowercased() }
  #expect(Set(files).count == files.count)
  #expect(Set(lips.keys) == Set(script.filter { $0.value.who == "elin" }.keys))
  #expect(script["desk"]?.who == "attendant")
  for key in Array(script.keys) + PoolSequence.sounds {
    let clip = try AVAudioPlayer(contentsOf: Resources.url(PoolSequence.file(key) + ".m4a"))
    #expect(clip.duration > 0.15)
    if let line = script[key] {
      #expect(abs(clip.duration-line.seconds) < 0.05)
      #expect(!line.text.isEmpty && !line.mouth.isEmpty)
      if let face = lips[key] { #expect(!face.lips.isEmpty && face.text == line.text) }
    }
  }
}

/// A point of the attendant as the shader reads it.
private struct AttendantPoint {
  let at: SIMD3<Float>
  let weights, joints: SIMD4<UInt8>
  let kind: UInt8
  func placed(_ pose: [simd_float4x4]) -> SIMD3<Float> {
    (0..<4).reduce(into: SIMD3<Float>()) { sum, i in
      let p = pose[Int(joints[i])] * SIMD4(at, 1)
      sum += Float(weights[i]) / 255 * SIMD3(p.x, p.y, p.z)
    }
  }
}

private func attendantPoints(_ act: AttendantAct) -> [AttendantPoint] {
  act.data.withUnsafeBytes { raw in
    (0..<act.index.vertices[1] / AttendantAct.point).map { i in
      let start = act.index.vertices[0] + i * AttendantAct.point
      func value<T>(_ offset: Int, _: T.Type) -> T { raw.loadUnaligned(fromByteOffset: start + offset, as: T.self) }
      return .init(at: .init(value(0, Float.self), value(4, Float.self), value(8, Float.self)),
                   weights: value(16, SIMD4<UInt8>.self), joints: value(20, SIMD4<UInt8>.self),
                   kind: value(31, UInt8.self))
    }
  }
}

@Test func theAttendantsBadgeStaysOnHisShirtAndHisHandsOnTheCounter() throws {
  let act = try AttendantAct.load()
  let points = attendantPoints(act)
  #expect(points.allSatisfy { p in
    (0..<4).reduce(0) { $0 + Int(p.weights[$1]) } == 255 && (0..<4).allSatisfy { p.joints[$0] < 27 }
  })
  let indices = act.data.subdata(in: act.index.triangles[0]..<act.index.triangles[0] + act.index.triangles[1])
    .withUnsafeBytes { Array($0.bindMemory(to: UInt32.self)) }
  #expect(indices.count == act.index.solid + act.index.lashes && indices.allSatisfy { $0 < points.count })

  // The back of the plate, and the cloth under each point of it.
  let cloth = points.filter { $0.kind == 3 }
  let badge = points[act.index.badge[0]..<act.index.badge[0] + act.index.badge[1]]
  let pairs = badge.map { p in (p, cloth.min { simd_distance($0.at, p.at) < simd_distance($1.at, p.at) }!) }
  #expect(pairs.allSatisfy { simd_distance($0.0.at, $0.1.at) < 0.009 })
  // Fingertips and palms that touch the counter.
  let top: Float = 1.3975
  let resting = points.filter { $0.kind == 1 && $0.at.z < top + 0.004 && $0.at.y > -4.62 }
  #expect(resting.count > 100)
  let still = act.pose(0)
  for time in stride(from: 0, through: 24, by: 0.25) {
    let pose = act.pose(time)
    let strayed = pairs.map { abs(simd_distance($0.0.placed(pose), $0.1.placed(pose)) - simd_distance($0.0.at, $0.1.at)) }
    #expect(strayed.max()! < 0.002, "The badge leaves the shirt at \(time)")
    let slid = resting.map { simd_distance($0.placed(pose), $0.placed(still)) }
    #expect(slid.max()! < 0.006, "A hand slides at \(time)")
  }
}

@Test func theAttendantLooksAtTheQueueBeforeHeAnswers() throws {
  let act = try AttendantAct.load()
  let asked = act.index.asked
  func face(_ time: Double, line: Double? = nil) -> AttendantAct.Moment { act.moment(asked + time, line: line, width: 1600) }
  // The eyes go first. The head comes after them, and both are back when he speaks.
  #expect(face(-1).look.z == 0 && abs(face(-1).look.x) < 0.1)
  #expect(face(0).look.x > 0.3 && face(0).look.z < 0.1)
  #expect(face(0.8).look.z > 0.98 && face(0.8).look.x < face(0).look.x)
  #expect(face(1.9).look.z < 0.05 && abs(face(1.9).look.x) < 0.2)
  let front = act.pose(asked - 1)[4], aside = act.pose(asked + 0.8)[4]
  let turned = acos(min(1, simd_dot(front.columns.0, aside.columns.0)))
  #expect(turned > 0.15 && turned < 0.7)
  // Blinks close the lids.
  let lids = stride(from: -8.0, to: 10, by: 1.0/60).map { face($0).more.x }
  #expect(lids.max()! > 0.98 && lids.filter { $0 > 0.5 }.count < 100)
  // The mouth belongs to the line.
  let line = try #require(Line.load("Pool/Lines.json")["desk"])
  let words = stride(from: 0, to: line.seconds, by: 1.0/60).map { face(1.6, line: $0).mouth.x }
  #expect(words.max()! > 0.15 && face(1.6).mouth.x == 0 && face(4, line: line.seconds + 1).mouth.x == 0)
  // Nothing jumps, not even long after the recorded movement has ended.
  for time in stride(from: 0, through: 60, by: 1.0/30) {
    let a = act.pose(time)[4], b = act.pose(time + 1.0/30)[4]
    #expect(simd_distance(a * SIMD4(act.index.head, 1), b * SIMD4(act.index.head, 1)) < 0.008)
  }
  #expect(act.pose(9.37) == act.pose(9.37))
}

@Test func theAttendantsShirtGoesOnBehindTheCounter() throws {
  let act = try AttendantAct.load()
  let eye = try #require(PoolShot.Camera.load()["Desk"]).eye
  // The far edge of the counter. Seen from here its rounding takes away 15 mm.
  let edge = SIMD2<Float>(-4.648, 1.3975)
  let shirt = attendantPoints(act).filter { $0.kind == 3 && $0.at.z < 1.45 }
  let middle = shirt.reduce(SIMD3<Float>()) { $0 + $1.at } / Float(shirt.count)
  // The lowest point in each of twelve directions around him.
  let hem = (0..<12).compactMap { part in
    shirt.filter {
      let turn = (atan2($0.at.x - middle.x, $0.at.y - middle.y) / (2 * .pi) + 1).truncatingRemainder(dividingBy: 1)
      return Int(turn * 12) == part
    }.min { $0.at.z < $1.at.z }
  }
  try #require(hem.count == 12)
  for time in stride(from: 0, through: 24, by: 0.1) {
    let pose = act.pose(time)
    let above = hem.map { point in
      let p = point.placed(pose)
      return p.z - (eye.z + (edge.y - eye.z) * (p.y - eye.y) / (edge.x - eye.y))
    }
    #expect(above.max()! < -0.02, "The hem shows above the counter at \(time)")
  }
}
