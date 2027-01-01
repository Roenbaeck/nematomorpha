import MetalKit
import os

// The display callback and the command-buffer callback can arrive in either
// order. Never block the draw thread waiting for the GPU or serialize per frame.
final class FrameTrace: Sendable {
  struct Sample: Codable, Sendable {
    let scene, draw, acquired: Double
    let focus: Float
    let choice: Bool
    let width, height, thermal: Int
    var commit, gpuStart, gpuEnd, presented: Double?
    var gpuFailed = false
  }

  private let storage = OSAllocatedUnfairLock(initialState: [Sample]())

  func begin(_ sample: Sample) -> Int {
    storage.withLock {
      let index = $0.count
      $0.append(sample)
      return index
    }
  }

  func watch(_ index: Int, drawable: CAMetalDrawable, buffer: MTLCommandBuffer) {
    #if !targetEnvironment(simulator)
      drawable.addPresentedHandler { [self] item in
        let time = item.presentedTime
        storage.withLock { $0[index].presented = time }
      }
    #endif
    buffer.addCompletedHandler { [self] command in
      let start = command.gpuStartTime
      let end = command.gpuEndTime
      let failed = command.status != .completed
      storage.withLock {
        $0[index].gpuStart = start
        $0[index].gpuEnd = end
        $0[index].gpuFailed = failed
      }
    }
  }

  func committed(_ index: Int, at time: Double) {
    storage.withLock { $0[index].commit = time }
  }

  var samples: [Sample] { storage.withLock { $0 } }
}

#if os(iOS)
import UIKit

@MainActor
final class SceneBenchmark {
  enum Scene: String { case kitchen, pier, shallows, evening, boathouses, closing, asking }
  struct Report: Encodable {
    let place, run, status, gpu, os, build: String
    let targetFPS, scalePercent, msaa, maxFPS: Int
    let lowPowerAtStart, lowPowerAtEnd: Bool
    let frames: [FrameTrace.Sample]
    let sounds: [Sounds.Start]
  }

  let trace = FrameTrace()
  private let scene: Scene
  private let run: String
  private let fps, scale: Int
  var paced: Bool { run == "paced" }
  private let initialPower = ProcessInfo.processInfo.isLowPowerModeEnabled
  private let initialIdle = UIApplication.shared.isIdleTimerDisabled
  private var maxFPS = 0

  init?(_ scene: Scene) {
    let options = ["native", "60", "150", "200", "warm", "paced"]
    guard let option = options.first(where: {
      ProcessInfo.processInfo.arguments.contains("--\(scene.rawValue)-benchmark-" + $0)
    }) else { return nil }
    self.scene = scene
    run = option
    fps = option == "60" ? 60 : 30
    scale = option == "150" ? 150 : (option == "200" ? 200 : 100)
  }

  func configure(_ view: MTKView) {
    UIApplication.shared.isIdleTimerDisabled = true
    maxFPS = view.window?.windowScene?.screen.maximumFramesPerSecond ?? 0
    view.preferredFramesPerSecond = fps
    if scale != 100 {
      let size = view.drawableSize
      view.autoResizeDrawable = false
      view.drawableSize = CGSize(
        width: (size.width * CGFloat(scale) / 100).rounded(),
        height: (size.height * CGFloat(scale) / 100).rounded())
    }
  }

  func save(_ status: String, gpu: String, samples: Int, sounds: [Sounds.Start]) throws {
    let report = Report(
      place: scene.rawValue, run: run, status: status, gpu: gpu,
      os: UIDevice.current.systemVersion,
      build: Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "",
      targetFPS: fps, scalePercent: scale, msaa: samples, maxFPS: maxFPS,
      lowPowerAtStart: initialPower, lowPowerAtEnd: ProcessInfo.processInfo.isLowPowerModeEnabled,
      frames: trace.samples, sounds: sounds)
    let url = URL.documentsDirectory.appending(
      path: "\(scene.rawValue.capitalized)-\(run).json")
    try JSONEncoder().encode(report).write(to: url, options: .atomic)
  }

  func restore(_ view: MTKView?) {
    view?.preferredFramesPerSecond = 30
    view?.autoResizeDrawable = true
    UIApplication.shared.isIdleTimerDisabled = initialIdle
  }
}
#endif
