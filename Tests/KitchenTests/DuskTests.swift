import Foundation
import Metal
import Testing

@testable import Kitchen

/// The beach after the sun has gone.
@MainActor @Test func duskLight() async throws {
  guard MTLCreateSystemDefaultDevice() != nil else { return }
  let renderer = try PierRenderer()
  // Compiled away from the main thread, as the scene does while its first words are on screen.
  try await Task.detached { try renderer.prepare(.dusk) }.value
  let (width, height) = (480, 220)
  let d = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .bgra8Unorm, width: width, height: height, mipmapped: false)
  d.storageMode = .shared
  d.usage = .renderTarget
  let texture = try #require(renderer.device.makeTexture(descriptor: d))
  func shot(_ eye: SIMD3<Float>, _ aim: SIMD3<Float>, _ change: (inout PierShot) -> Void = { _ in }) -> PierShot {
    var shot = PierShot(clock: 3)
    let d = aim - eye
    shot.view = PierView(eye: eye, yaw: atan2(d.x, d.y), pitch: atan2(d.z, (d.x * d.x + d.y * d.y).squareRoot()))
    shot.people = [Person(id: "vera", acts: [ActCue(act: "vera.watch", time: 3)])]
    shot.hour = .dusk
    change(&shot)
    return shot
  }
  func render(_ shot: PierShot) throws -> [UInt8] {
    try renderer.render(into: texture, shot: shot)
    var bytes = [UInt8](repeating: 0, count: width * height * 4)
    texture.getBytes(
      &bytes, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
    return bytes
  }
  /// The mean of red, green and blue.
  func mean(_ picture: [UInt8]) -> SIMD3<Double> {
    var sum = SIMD3<Double>.zero
    for i in stride(from: 0, to: picture.count, by: 4) {
      sum += SIMD3(Double(picture[i + 2]), Double(picture[i + 1]), Double(picture[i]))
    }
    return sum / Double(picture.count / 4)
  }
  let foot = SIMD3<Float>(-0.3, 0.7, 2.15)
  let (kiosk, lake) = (SIMD3<Float>(-6, -4.2, 1.5), SIMD3<Float>(-1.5, 12, 1.2))
  let evening = mean(try render(shot(foot, lake) { $0.hour = .evening }))
  let dusk = mean(try render(shot(foot, lake)))
  #expect(dusk.sum() < evening.sum())
  #expect(dusk.z / dusk.x > evening.z / evening.x)
  // It keeps getting darker, a little at a time, and never quite black.
  let steps = try [Float(0), 0.1, 0.5, 1].map { gloom in mean(try render(shot(foot, lake) { $0.gloom = gloom })).sum() }
  #expect(steps == steps.sorted(by: >))
  #expect(steps[0] - steps[1] < 0.12 * steps[0])
  #expect(steps[3] > 45)
  // The lamp makes a pool of light in the lake and changes nothing in the evening.
  let torch = Torch(from: [0.05, 7, 1.35], to: [-1.9, 7.6, 0])
  #expect(mean(try render(shot(foot, lake) { $0.torch = torch })).sum() > dusk.sum())
  let dark = try render(shot(foot, lake) { $0.hour = .evening })
  let lit = try render(shot(foot, lake) { ($0.hour, $0.torch, $0.gloom) = (.evening, torch, 1) })
  #expect(zip(dark, lit).filter { abs(Int($0) - Int($1)) > 24 }.count < 60)
  // What lies outside the view, or outside the maps, may be left out without a trace.
  for aim in [kiosk, lake] {
    renderer.skipsUnseen = true
    let some = try render(shot(foot, aim))
    renderer.skipsUnseen = false
    let all = try render(shot(foot, aim))
    #expect(zip(some, all).filter { abs(Int($0) - Int($1)) > 24 }.count < 60)
  }
}
