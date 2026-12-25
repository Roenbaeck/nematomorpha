import AVFoundation
import Testing

@testable import Kitchen

@Test func kitchenReviewAudio() throws {
  let score = try Performance.load()
  let lines = try KitchenReview.lines()
  #expect(score.line(at: KitchenReview.handoff) == nil)
  #expect(score.lines.first { $0.id == "looking" }!.end < KitchenReview.handoff)
  #expect(score.lines.first { $0.id == "hair" }!.start > KitchenReview.handoff)
  for (key, line) in lines {
    let audio = try AVAudioPlayer(contentsOf: Resources.url("Review/\(key).m4a"))
    #expect(line.id == key && abs(audio.duration - line.end) < 0.001)
    if line.actor == "elin" {
      #expect(abs(Double(line.lips.count) / 60 - line.end) < 0.02)
      #expect(line.lips.allSatisfy { $0.count == 8 && $0.allSatisfy { $0.isFinite } })
      let poses = (0..<line.lips.count).map {
        score.uniforms(at: 0, aspect: 2, waiting: Double($0) / 60, speaking: line).face.x
      }
      #expect(poses.max()! > 0.15)
    }
  }
  let take = try AVAudioPlayer(contentsOf: Resources.url("Review/Recording.m4a"))
  #expect(take.duration == Double(PierFilm.count) / 30)
  let song = try AVAudioPlayer(contentsOf: Resources.url("Evening/Music.m4a"))
  #expect(abs(song.duration - 239.72) < 0.001)
  #expect(song.numberOfChannels == 1)
}

@Test func kitchenReviewFrames() async throws {
  let film = try ReviewFilm()
  // Include backwards seeks, the two edges and the yellow hatch in motion.
  for frame in [315, 0, 1, 79, 159, 336, 393, 419, 0] {
    let image = try await film.image(frame)
    #expect(image.width >= 1280 && image.width * 9 == image.height * 16)
  }
}

@Test(arguments: [nil, 0, 188, 315, 419] as [Int?])
func kitchenReviewRoute(selected: Int?) throws {
  let lines = try KitchenReview.lines()
  let score = try Performance.load()
  let film = selected.map { PierFilm(selected: $0) }
  var scene = KitchenReview(film: film)
  #expect(scene.kept == selected && scene.frame == (selected ?? 315))
  scene.act(.start)
  #expect(scene.beat == .under)
  scene.advance(to: lines["under"]!.end, lines: lines)
  #expect(scene.beat == .kept && scene.onTable && !scene.playing)
  scene.act(.start)
  #expect(scene.playing && scene.frame == 0)
  scene.advance(to: 2, lines: lines)
  #expect(scene.caption(lines: lines, score: score) == PierFilm.caption(at: 2))
  scene.act(.toggle)
  #expect(!scene.playing && scene.frame == 60)
  scene.act(.mark)
  #expect(scene.beat == .descent)
  scene.act(.toggle)
  #expect(scene.position == 2)
  scene.advance(to: PierFilm.time(KitchenReview.submerged - 2), lines: lines)
  scene.act(.toggle)
  #expect(scene.atMark && scene.frame == KitchenReview.submerged)
  scene.act(.mark)
  #expect(scene.beat == .surface && scene.sound == "surface")
  scene.advance(to: lines["surface"]!.end, lines: lines)
  #expect(!scene.playing && scene.beat == .ascent)
  scene.act(.toggle)
  #expect(scene.position == 11.2)
  scene.advance(to: 13.7, lines: lines)
  #expect(scene.atMark && scene.frame == KitchenReview.surfaced)
  #expect(KitchenReview.interval == 1.9)
  scene.act(.mark)
  scene.advance(to: lines["seconds"]!.end, lines: lines)
  #expect(scene.beat == .kiosk && scene.sound == "Kitchen")
  scene.advance(to: 10.74, lines: lines)
  #expect(scene.caption(lines: lines, score: score) == "I was looking at you.")
  scene.advance(to: 12, lines: lines)
  #expect(scene.beat == .maj && scene.poseTime == KitchenReview.handoff)
  scene.advance(to: lines["maj"]!.end, lines: lines)
  #expect(scene.beat == .hear)
  scene.advance(to: lines["hear"]!.end, lines: lines)
  #expect(scene.beat == .inspect && scene.sound == nil)
  scene.act(.enlarge)
  #expect(scene.enlarged && scene.frame == 0)
  scene.act(.listen)
  scene.advance(to: 14, lines: lines)
  #expect(scene.frame == 419 && !scene.playing)
  scene.act(.toggle)
  #expect(scene.playing && scene.frame == 0)
  scene.act(.seek(155))
  #expect(!scene.playing && scene.frame == 155)
  scene.act(.seek(-1))
  #expect(scene.frame == 0)
  scene.act(.seek(420))
  #expect(scene.frame == 419 && scene.kept == selected)
}
