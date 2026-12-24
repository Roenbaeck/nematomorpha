// The preview is a Mac tool. The guard lets the package's tests build for iOS.
#if os(macOS)
import ImageIO
import Kitchen
import MetalKit
import SwiftUI

func save(_ pixels: Data, width: Int, height: Int, to path: String) throws {
  let image = CGImage(
    width: width, height: height, bitsPerComponent: 8, bitsPerPixel: 32,
    bytesPerRow: width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
    bitmapInfo: [
      .byteOrder32Little, CGBitmapInfo(rawValue: CGImageAlphaInfo.noneSkipFirst.rawValue),
    ], provider: CGDataProvider(data: pixels as CFData)!, decode: nil,
    shouldInterpolate: true, intent: .defaultIntent)!
  let dst = CGImageDestinationCreateWithURL(
    URL(fileURLWithPath: path) as CFURL, "public.png" as CFString, 1, nil)!
  CGImageDestinationAddImage(dst, image, nil)
  guard CGImageDestinationFinalize(dst) else { throw CocoaError(.fileWriteUnknown) }
}
@MainActor func capture(_ args: [String]) throws {
  let tour = args.contains("--tour")
  let shallows = args.contains("--shallows")
  let opening = args.contains("--pier") || tour || shallows
  let pier = opening ? try PierRenderer() : nil
  let r = opening ? nil : try KitchenRenderer()
  let device = pier?.device ?? r!.device
  let movie = args.contains("--frames")
  let width = Int(ProcessInfo.processInfo.environment["WIDTH"] ?? "1440")!
  let height = Int(ProcessInfo.processInfo.environment["HEIGHT"] ?? "810")!
  let d = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .bgra8Unorm, width: width, height: height, mipmapped: false)
  d.storageMode = .shared
  d.usage = .renderTarget
  let texture = device.makeTexture(descriptor: d)!
  let fps = 30.0
  func option(_ name: String) -> String? {
    args.firstIndex(of: name).map { args[$0 + 1] }
  }
  // Scene 2: --shallows [--from stretch] [--patient] [--aim x,y,z --reach r] --still a.png seconds
  // Several stills at once: --still a%d.png 1,2.5,7. A film: --frames [--start s] [--length s].
  if shallows, let pier {
    var scene = try ShallowsPreview(
      pier, from: option("--from"), patient: args.contains("--patient"))
    let start = Double(option("--start") ?? "0")!
    let times =
      movie
      ? (0..<Int(Double(option("--length") ?? "150")! * fps)).map { start + Double($0) / fps }
      : args.last!.split(separator: ",").map { Double($0)! }
    var picture = Data(count: width * height * 4)
    for (i, time) in times.enumerated() {
      try autoreleasepool {
        scene.advance(to: time)
        var shot = scene.shot
        if let aim = option("--aim")?.split(separator: ",").compactMap({ Float($0) }), aim.count == 3 {
          shot = scene.shot(at: SIMD3(aim[0], aim[1], aim[2]), reach: Float(option("--reach") ?? "0.33")!)
        }
        try pier.render(into: texture, shot: shot)
        picture.withUnsafeMutableBytes {
          texture.getBytes(
            $0.baseAddress!, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height),
            mipmapLevel: 0)
        }
        if !args.contains("--bare") { scene.overlay(&picture, width: width, height: height) }
        if movie {
          FileHandle.standardOutput.write(picture)
        } else {
          let name = option("--still")!.replacingOccurrences(of: "%d", with: String(i))
          try save(picture, width: width, height: height, to: name)
          print(name, time, scene.place.0, String(format: "%.1f", scene.place.1))
        }
      }
    }
    return
  }
  var buffer = Data(count: width * height * 4)
  for i in 0..<(movie ? Int(ceil((r?.performance.duration ?? (tour ? 40 : 14)) * fps)) : 1) {
    try autoreleasepool {
      let t = movie ? Double(i) / fps : Double(args.last!) ?? 11
      // The movie follows the ask branch and demonstrates the optional hand view.
      func ease(_ offset: Double) -> Float {
        let k = Float(min(1, max(0, (t - offset) / 1.15)))
        return k * k * (3 - 2 * k)
      }
      let focus = args.contains("--hand") ? ease(22.7) * (1 - ease(26.9)) : 0
      let demo = tour ? PierPreview(at: t) : nil
      if let pier {
        var shot = PierShot(take: t, childhood: args.contains("--family"))
        if let n = args.firstIndex(of: "--walk") {
          shot = PierShot(walk: Double(args[n + 1])!, clock: t, speaking: t)
        }
        // Inspect the model at any magnification: --zoom 4 --look 0.05,-0.02
        if let n = args.firstIndex(of: "--zoom") { shot.zoom = Float(args[n + 1])! }
        if let n = args.firstIndex(of: "--look") {
          let aim = args[n + 1].split(separator: ",").compactMap { Float($0) }
          if aim.count == 2 { shot.look = SIMD2(aim[0], aim[1]) }
        }
        try pier.render(into: texture, shot: demo?.shot ?? shot)
      } else {
        try r!.render(into: texture, time: t, focus: focus)
      }
      buffer.withUnsafeMutableBytes {
        texture.getBytes(
          $0.baseAddress!, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height),
          mipmapLevel: 0)
      }
      demo?.overlay(&buffer, width: width, height: height)
      if movie {
        FileHandle.standardOutput.write(buffer)
      } else {
        try save(buffer, width: width, height: height, to: option("--still")!)
      }
    }
  }
}
let arguments = CommandLine.arguments
if arguments.contains("--still") || arguments.contains("--frames") {
  do { try capture(arguments) } catch {
    FileHandle.standardError.write(Data(error.localizedDescription.utf8))
    exit(1)
  }
} else {
  NSApplication.shared.setActivationPolicy(.regular)
  KitchenHost.main()
}

struct KitchenHost: App {
  var body: some Scene {
    Window("Nematomorpha", id: "cottage") {
      ChapterOneView()
        .frame(minWidth: 720, minHeight: 405)
        .onAppear { NSApp.activate(ignoringOtherApps: true) }
    }
    .defaultSize(width: 1152, height: 648)
  }
}
#endif
