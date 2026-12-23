import ImageIO
import Kitchen
import MetalKit
import SwiftUI

@MainActor func capture(_ args: [String]) throws {
  let r = try KitchenRenderer()
  let movie = args.contains("--frames")
  let width = Int(ProcessInfo.processInfo.environment["WIDTH"] ?? "1440")!
  let height = Int(ProcessInfo.processInfo.environment["HEIGHT"] ?? "810")!
  let d = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .bgra8Unorm, width: width, height: height, mipmapped: false)
  d.storageMode = .shared
  d.usage = .renderTarget
  let texture = r.device.makeTexture(descriptor: d)!
  let fps = 30.0
  var buffer = Data(count: width * height * 4)
  for i in 0..<(movie ? Int(ceil(r.performance.duration * fps)) : 1) {
    try autoreleasepool {
      let t = movie ? Double(i) / fps : Double(args.last!) ?? 11
      // The movie follows the ask branch and demonstrates the optional hand view.
      func ease(_ offset: Double) -> Float {
        let k = Float(min(1, max(0, (t - offset) / 1.15)))
        return k * k * (3 - 2 * k)
      }
      let focus = args.contains("--hand") ? ease(22.7) * (1 - ease(26.9)) : 0
      try r.render(into: texture, time: t, focus: focus)
      buffer.withUnsafeMutableBytes {
        texture.getBytes(
          $0.baseAddress!, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height),
          mipmapLevel: 0)
      }
      if movie {
        FileHandle.standardOutput.write(buffer)
      } else {
        let image = CGImage(
          width: width, height: height, bitsPerComponent: 8, bitsPerPixel: 32,
          bytesPerRow: width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
          bitmapInfo: [
            .byteOrder32Little, CGBitmapInfo(rawValue: CGImageAlphaInfo.noneSkipFirst.rawValue),
          ], provider: CGDataProvider(data: buffer as CFData)!, decode: nil,
          shouldInterpolate: true, intent: .defaultIntent)!
        let output = URL(fileURLWithPath: args[args.firstIndex(of: "--still")! + 1])
        let dst = CGImageDestinationCreateWithURL(
          output as CFURL, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(dst, image, nil)
        guard CGImageDestinationFinalize(dst) else { throw CocoaError(.fileWriteUnknown) }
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
      KitchenView()
        .frame(minWidth: 720, minHeight: 405)
        .onAppear { NSApp.activate(ignoringOtherApps: true) }
    }
    .defaultSize(width: 1152, height: 648)
  }
}
