import AVFoundation
import Foundation
import ImageIO
import Testing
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
  let swimmer = scene.shot.swim
  scene.advance(by: 123)
  #expect(scene.step == .still && scene.shot.swim == swimmer)
  scene.act(.closer)
  scene.advance(by: 2)
  #expect(scene.shot.swim.x > swimmer.x && scene.shot.swim.z == 1)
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
  scene.choose(.walk)
  scene.advance(by: 1.1)
  let first: PoolProgress.Window = drink == .ten ? .far : .near
  if first == .far { scene.choose(.walk) }
  #expect(scene.window == first)
  scene.choose(.read)
  #expect(scene.progress.seen == [first] && scene.track.heard(first.line))
  scene.act(.read)
  scene.advance(by: 0.3)
  #expect(scene.track.line?.voice.name == first.line)
  scene.settle()
  scene.act(.photo)
  #expect(scene.step == .window)
  scene.act(.walk)
  scene.advance(by: 2)
  #expect(scene.shot.plate == .middle)
  scene.act(.read)
  #expect(scene.progress.seen.count == 1)
  scene.settle()
  scene.advance(by: 10)
  #expect(scene.wiping && !scene.seen)
  scene.settle()
  #expect(scene.shot.wipe == 1 && scene.progress.seen == [first])
  scene.choose(.read)
  #expect(scene.both && scene.track.heard(first.opposite.line))
  scene.act(.point)
  #expect(scene.step == .window)
  scene.act(.photo)
  #expect(scene.step == .photograph)
  scene.choose(.point)
  if scene.window == .far {
    scene.act(.point)
    #expect(scene.step == .ladder)
    scene.choose(.walk)
  }
  scene.choose(.point)
  #expect(scene.step == .matched && scene.track.heard("paper"))
  #expect(!scene.progress.asked)
  let answer: PoolProgress.Answer = first == .near ? .think : .belt
  if answer == .think {
    scene.act(.desk)
    for _ in 0..<190 where scene.step == .desk { scene.advance(by: 0.1) }
    #expect(scene.progress.asked && scene.track.heard("sorry"))
  } else {
    scene.act(.leave)
    #expect(!scene.track.knows("desk"))
  }
  scene.settle()
  #expect(scene.step == .outside && scene.track.heard("nobody"))
  scene.choose(.answer(answer))
  #expect(scene.track.heard(answer == .belt ? "ages" : "good"))
  scene.advance(by: 10)
  #expect(scene.finished && scene.heard.isEmpty && scene.both && scene.progress.answer == answer)
}

@Test func poolBookmarksLeaveSaturdayAlone() throws {
  let name = "PoolTesting-" + UUID().uuidString
  let store = try #require(UserDefaults(suiteName: name))
  defer { store.removePersistentDomain(forName: name) }
  let saturday = DepthProgress(chapter: nil, step: .end)
  saturday.save(to: store)
  var saved = PoolProgress(step: .window, window: .far, seen: [.near], wiped: [.near], coffee: .ten)
  for step in [PoolProgress.Step.window, .photograph, .ladder, .matched, .desk, .outside, .reply] {
    saved.step = step
    if step != .window { saved.seen = [.near, .far] }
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
  for plate in PoolShot.Plate.allCases {
    let source = try #require(CGImageSourceCreateWithURL(try Resources.url("Pool/" + plate.rawValue + ".jpg") as CFURL, nil))
    let image = try #require(CGImageSourceCreateImageAtIndex(source, 0, nil))
    #expect(image.width == image.height*2 && image.width >= 1920)
  }
  for aspect: Float in [1.5, 1.778, 2.17, 2.35] {
    for side in PoolProgress.Window.allCases {
      let scene = try gallery(.init(step: .window, window: side))
      let shot = scene.shot
      let view = try #require(views[shot.plate.rawValue])
      let p = shot.screen(view.number, aspect: aspect)
      #expect((0.2...0.8).contains(p.x) && (0.25...0.78).contains(p.y))
    }
    let near = try gallery(.init(step: .ladder)).shot
    let rail = try #require(views["Near"]?.ladder)
    #expect((0.12...0.46).contains(near.screen(rail, aspect: aspect).x))
  }
}

@Test func poolDialogueAndFoley() throws {
  let script = try Line.load("Pool/Lines.json")
  let lips = try JSONDecoder().decode([String: Performance.Line].self,
    from: Data(contentsOf: Resources.url("Pool/Face.json")))
  #expect(script.count == 31)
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
