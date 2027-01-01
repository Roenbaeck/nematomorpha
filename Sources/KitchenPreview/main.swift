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
@MainActor func capture(_ args: [String]) async throws {
  // The pages of Elin's phone: --pages a%@.png
  if let at = args.firstIndex(of: "--pages") {
    for (name, image) in try PhoneSheet.images() {
      let to = URL(fileURLWithPath: args[at + 1].replacingOccurrences(of: "%@", with: name)) as CFURL
      let file = CGImageDestinationCreateWithURL(to, "public.png" as CFString, 1, nil)!
      CGImageDestinationAddImage(file, image, nil)
      guard CGImageDestinationFinalize(file) else { throw CocoaError(.fileWriteUnknown) }
    }
    return
  }
  let tour = args.contains("--tour")
  let shallows = args.contains("--shallows")
  let evening = args.contains("--evening")
  let morning = args.contains("--morning")
  let boathouses = args.contains("--boathouses")
  let closing = args.contains("--closing")
  let asking = args.contains("--asking")
  let opening = asking || closing || boathouses || morning || args.contains("--pier") || tour || shallows || evening || args.contains("--stage")
  let stage = try option("--stage").map { try StagePreview($0) }
  let pier = !opening ? nil : try boathouses || stage?.inTheForest == true ? PierRenderer.forest()
    : asking || stage?.later == true ? PierRenderer.later() : closing || stage?.closed == true ? PierRenderer.closed() : PierRenderer(morning: morning)
  let width = Int(ProcessInfo.processInfo.environment["WIDTH"] ?? "1440")!
  let height = Int(ProcessInfo.processInfo.environment["HEIGHT"] ?? "810")!
  let comparison = args.contains("--splash")
  let splash = comparison ? try await SplashPreview(
    home: args.contains("--home"), uncertain: args.contains("--uncertain"),
    known: args.contains("--known"), kept: option("--mum-frame").flatMap(Int.init),
    aspect: Float(width)/Float(height)) : nil
  var depth = args.contains("--depth") ? DepthPreview() : nil
  let turn = option("--look")?.split(separator: ",").compactMap { Float($0) } ?? []
  let pool = args.contains("--pool")
    ? try PoolPreview(alternate: args.contains("--alternate"), look: turn.count == 2 ? SIMD2(turn[0], turn[1]) : nil)
    : nil
  let r = pool != nil || opening || comparison || depth != nil ? nil : try KitchenRenderer()
  let device = pool?.device ?? splash?.device ?? pier?.device ?? r?.device
  let movie = args.contains("--frames")
  let d = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .bgra8Unorm, width: width, height: height, mipmapped: false)
  d.storageMode = .shared
  d.usage = .renderTarget
  let texture = device?.makeTexture(descriptor: d)
  let fps = 30.0
  func option(_ name: String) -> String? {
    args.firstIndex(of: name).map { args[$0 + 1] }
  }
  func triple(_ name: String) -> SIMD3<Float>? {
    let v = (option(name) ?? "").split(separator: ",").compactMap { Float($0) }
    return v.count == 3 ? SIMD3(v[0], v[1], v[2]) : nil
  }
  // Scenes 2 and 3: --shallows or --evening [--from stretch] [--patient] [--eye x,y,z] [--aim x,y,z --reach r]
  // Scene 3 also: [--straight], for the player who talks to nobody on the way to Elin.
  // --still a.png seconds
  // Any place, with a sheet that says who is there: --stage sheet.json --still a.png seconds
  // Several stills at once: --still a%d.png 1,2.5,7. What each costs to draw: --cost. A film: --frames [--start s] [--length s].
  // Scene 5: --morning [--calls] [--kiosk-first] [--skip-pier] [--score]
  // Scene 6: --splash [--home] [--known] [--uncertain] [--mum-frame N] [--score]
  // Scene 7: --depth [--score]
  // Chapter 2, scene 2: --boathouses [--from stretch] [--patient] [--straight] [--score]
  // Chapter 2, scene 3: --closing [--from stretch] [--patient] [--straight] [--dog] [--score]
  // Chapter 2, scene 4: --asking [--lead message|rope|tin|none] [--from stretch] [--patient] [--straight] [--alone] [--score]
  // Chapter 2: --pool [--alternate] [--score] [--look right,up], in radians
  if pool != nil || depth != nil || comparison || morning || shallows || evening || boathouses || closing || asking || option("--stage") != nil {
    let patient = args.contains("--patient")
    var scene: (any ScenePreview)? =
      asking
      ? try AskingPreview(
        from: option("--from"), lead: option("--lead"), patient: patient, straight: args.contains("--straight"), alone: args.contains("--alone"))
      : closing
      ? try ClosingPreview(
        from: option("--from"), patient: patient, straight: args.contains("--straight"), dog: args.contains("--dog"))
      : boathouses
      ? try BoathousePreview(pier!, from: option("--from"), patient: patient, straight: args.contains("--straight"))
      : morning
      ? try MorningPreview(calls: args.contains("--calls"), kioskFirst: args.contains("--kiosk-first"),
                           skipPier: args.contains("--skip-pier"))
      : shallows ? try ShallowsPreview(pier!, from: option("--from"), patient: patient)
      : evening ? try EveningPreview(
          pier!, from: option("--from"), patient: patient, straight: args.contains("--straight")) : nil
    let start = Double(option("--start") ?? "0")!
    if args.contains("--score"), let pool {
      for frame in 0..<18000 {
        pool.advance(to: Double(frame) / fps)
        for sound in pool.soundtrack { print(sound) }
        if pool.place == "end" { print("end", frame); return }
      }
      throw CocoaError(.fileReadUnknown)
    }
    if args.contains("--score"), var visit = depth {
      for frame in 0..<18000 {
        visit.advance(to: Double(frame) / fps)
        for sound in visit.soundtrack { print(sound) }
        if visit.ended { print("end", frame); return }
      }
      throw CocoaError(.fileReadCorruptFile)
    }
    if args.contains("--score"), let splash {
      for frame in 0..<18000 {
        splash.advance(to: Double(frame) / fps)
        for sound in splash.soundtrack { print(sound) }
        if splash.place.0 == "end" { print("end", frame); return }
      }
      throw CocoaError(.fileReadCorruptFile)
    }
    if args.contains("--score"), var visit = scene as? AskingPreview {
      for frame in 0..<18000 {
        visit.advance(to: Double(frame) / fps)
        for sound in visit.soundtrack { print(sound) }
        if visit.place.0 == "end" { print("end", frame); return }
      }
      throw CocoaError(.fileReadCorruptFile)
    }
    if args.contains("--score"), var visit = scene as? ClosingPreview {
      for frame in 0..<18000 {
        visit.advance(to: Double(frame) / fps)
        for sound in visit.soundtrack { print(sound) }
        if visit.place.0 == "end" { print("end", frame); return }
      }
      throw CocoaError(.fileReadCorruptFile)
    }
    if args.contains("--score"), var visit = scene as? BoathousePreview {
      for frame in 0..<18000 {
        visit.advance(to: Double(frame) / fps)
        for sound in visit.soundtrack { print(sound) }
        if visit.place.0 == "end" { print("end", frame); return }
      }
      throw CocoaError(.fileReadCorruptFile)
    }
    if args.contains("--score"), var visit = scene as? MorningPreview {
      for frame in 0..<18000 {
        visit.advance(to: Double(frame) / fps)
        for sound in visit.soundtrack { print(sound) }
        if visit.place.0 == "end" { print("end", frame); return }
      }
      throw CocoaError(.fileReadCorruptFile)
    }
    let times =
      movie
      ? (0..<Int(Double(option("--length") ?? "150")! * fps)).map { start + Double($0) / fps }
      : args.last!.split(separator: ",").map { Double($0)! }
    var picture = Data(count: width * height * 4)
    for (i, time) in times.enumerated() {
      try autoreleasepool {
        if depth != nil {
          depth?.advance(to: time)
          depth?.draw(&picture, width: width, height: height)
        } else {
          guard let texture else { throw CocoaError(.fileReadUnknown) }
          if let pool {
            pool.advance(to: time)
            try pool.render(into: texture)
          } else if let splash {
            splash.advance(to: time)
            try splash.render(into: texture)
          } else if let pier {
            scene?.advance(to: time)
            var shot = stage?.shot(at: time) ?? scene!.shot
            if let aim = triple("--aim"), let scene {
              shot = scene.shot(
                at: aim, reach: Float(option("--reach") ?? "0.33")!, from: triple("--eye"))
            }
            try pier.render(into: texture, shot: shot)
            if args.contains("--cost") {
              // The chip wakes up slowly. The quickest of many is what the picture costs.
              var costs: [Double] = []
              for _ in 0..<24 { try pier.render(into: texture, shot: shot); costs.append(pier.cost * 1000) }
              print(String(format: "%.2f ms", costs.min()!), terminator: " ")
            }
          }
          picture.withUnsafeMutableBytes {
            texture.getBytes(
              $0.baseAddress!, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height),
              mipmapLevel: 0)
          }
        }
        if !args.contains("--bare") {
          scene?.overlay(&picture, width: width, height: height)
          pool?.overlay(&picture, width: width, height: height)
          splash?.overlay(&picture, width: width, height: height)
        }
        if movie {
          FileHandle.standardOutput.write(picture)
        } else {
          let name = option("--still")!.replacingOccurrences(of: "%d", with: String(i))
          try save(picture, width: width, height: height, to: name)
          if let pool { print(name, time, pool.place) }
          if let depth { print(name, time, depth.place) }
          if let splash { print(name, time, splash.place.0, splash.place.1) }
          if let scene {
            print(name, time, scene.place.0, String(format: "%.1f", scene.place.1))
          }
        }
      }
    }
    return
  }
  guard let texture else { throw CocoaError(.fileReadUnknown) }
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
if arguments.contains("--still") || arguments.contains("--frames") || arguments.contains("--score") || arguments.contains("--pages") {
  do { try await capture(arguments) } catch {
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
