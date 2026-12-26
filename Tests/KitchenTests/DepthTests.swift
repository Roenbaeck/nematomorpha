import AVFoundation
import Foundation
import ImageIO
import Testing
@testable import Kitchen

@Test func depthDoesNotTurnPagesOrSendByItself() {
  var scene = DepthSequence(.init(chapter: nil))
  scene.advance(by: 120)
  scene.act(.send)
  scene.act(.away)
  #expect(scene.step == .link && !scene.moving)
  scene.act(.open)
  scene.advance(by: 1)
  scene.act(.enlarge)
  scene.advance(by: 120)
  #expect(scene.enlarged && scene.reading && !scene.moving)
  scene.act(.closePhoto)
  scene.advance(by: 1)
  scene.act(.send)
  #expect(scene.reading && scene.step == .link)
  scene.act(.back)
  scene.advance(by: 2)
  #expect(scene.typing && !scene.canSend)
  scene.act(.send)
  scene.advance(by: 2)
  #expect(scene.step == .reply && !scene.canSend)
  #expect(scene.cue?.name == "Depth/In")
  scene.advance(by: 120)
  #expect(scene.canSend && !scene.moving)
  scene.act(.away)
  #expect(scene.step == .reply)
  scene.act(.send)
  #expect(scene.step == .sent && scene.cue?.name == "Depth/Out")
  scene.advance(by: 2.5)
  #expect(scene.typing)
  scene.act(.send)
  scene.advance(by: 2.5)
  #expect(!scene.typing && !scene.canPutAway)
  scene.advance(by: 2.5)
  #expect(scene.typing)
  scene.advance(by: 3)
  #expect(scene.step == .last && scene.cue?.name == "Depth/In")
  scene.advance(by: 3600)
  #expect(scene.step == .last && scene.canPutAway && !scene.moving)
  scene.act(.away)
  #expect(scene.step == .end && !scene.ended)
  scene.advance(by: 3)
  #expect(scene.ended && !scene.moving)
}

@Test(arguments: [DepthProgress.Step.typing, .reply, .sent, .last])
func depthRereadingKeepsYourPlace(_ step: DepthProgress.Step) {
  var scene = DepthSequence(.init(chapter: nil, step: step), resumed: true)
  scene.advance(by: 0.8)
  let before = scene.elapsed
  scene.act(.open)
  scene.advance(by: 150)
  #expect(scene.reading && scene.elapsed == before)
  #expect(!scene.canSend && !scene.canPutAway)
  scene.act(.send)
  scene.act(.away)
  scene.act(.back)
  #expect(scene.step == step && !scene.reading)
  scene.advance(by: 0.6)
  #expect(scene.page == 0 && scene.step == step)
  #expect(scene.cue == nil)
}

@Test(arguments: [MorningProgress.Plan.walk, .calls])
func depthKeepsTheWholeChapter(_ plan: MorningProgress.Plan) throws {
  let name = "DepthTests-" + UUID().uuidString
  let store = try #require(UserDefaults(suiteName: name))
  defer { store.removePersistentDomain(forName: name) }
  let morning = MorningProgress(stop: .end, plan: plan, rope: plan == .walk, man: true,
                                story: true, cups: true, chairs: true, showedRise: true, riseFrame: 151)
  let previous = SplashProgress(film: .init(selected: 345), morning: morning, stop: .end,
                                comparison: 154, familyStill: JumpComparison.favourite,
                                attempts: 2, heardMaj: true, answer: "only")
  previous.save(to: store)
  let start = DepthProgress.start(.fresh, store: store, prior: previous)
  #expect(start.chapter == previous && start.step == .link)
  var page = start
  page.reading = true
  page.save(to: store)
  let reopened = DepthSequence(try #require(DepthProgress.load(from: store)), resumed: true)
  #expect(reopened.page == 1 && !reopened.moving && reopened.cue == nil)
  page.reading = false
  page.step = .last
  page.save(to: store)
  let restored = DepthProgress.start(.resumed, store: store, prior: nil)
  var thread = DepthSequence(restored, resumed: true)
  #expect(thread.canPutAway && thread.cue == nil && !thread.moving)
  #expect(thread.progress.chapter == previous)
  thread.act(.away)
  thread.progress.save(to: store)
  let finished = DepthProgress.start(.resumed, store: store, prior: nil)
  #expect(finished.step == .end && finished.chapter == previous)
  #expect(finished.checkIn == (plan == .walk ? .text : .calls))
  #expect(DepthProgress.start(.again, store: store, prior: nil) == start)
  #expect(SplashProgress.load(from: store) == previous)
  #expect(DepthProgress.start(.fresh, store: store, prior: nil).chapter == nil)
}

@Test func depthResourcesAreReadable() throws {
  for path in ["Depth/Elin.jpg", "Depth/Entrance.jpg"] {
    let source = try #require(CGImageSourceCreateWithURL(try Resources.url(path) as CFURL, nil))
    let image = try #require(CGImageSourceCreateImageAtIndex(source, 0, nil))
    #expect(image.width >= 500 && image.height >= 300)
  }
  for name in ["Depth/In", "Depth/Out", "Evening/Cloth", "Room"] {
    let audio = try AVAudioPlayer(contentsOf: Resources.url(name + ".m4a"))
    #expect(audio.duration > 0.25)
  }
}
