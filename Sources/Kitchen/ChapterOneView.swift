import ImageIO
import SwiftUI

@MainActor enum Album {
  static let print = load("Family")
  static let strip = load("Filmstrip")
  static func load(_ file: String, scene: String = "Pier") -> Image {
    guard let url = try? Resources.url("\(scene)/\(file).jpg"),
      let src = CGImageSourceCreateWithURL(url as CFURL, nil),
      let photo = CGImageSourceCreateImageAtIndex(src, 0, nil)
    else { return Image(systemName: "photo") }
    return Image(decorative: photo, scale: 1)
  }
}

struct PierOverlay: View {
  let model: PierSequence
  let captions: Bool
  let send: (PierAction) -> Void
  @State private var lastDrag = CGSize.zero
  @State private var options = false
  private let cream = Palette.cream, brass = Palette.brass, coal = Palette.coal
  private var phase: PierPhase { model.phase }
  var body: some View {
    GeometryReader { geo in
      let size = geo.size
      #if os(iOS)
        let side = max(geo.safeAreaInsets.leading, geo.safeAreaInsets.trailing, size.width * 0.065)
      #else
        let side: CGFloat = 18
      #endif
      ZStack {
        if phase == .message {
          message(size).transition(.move(edge: .bottom))
        } else {
          lookSurface(size)
          if phase == .match || phase == .settle {
            Album.print.resizable()
              .frame(width: size.height * 16 / 9, height: size.height)
              .opacity(phase == .match ? 0.39 : max(0, 0.42 - model.elapsed * 0.78))
              .allowsHitTesting(false)
          }
          controls(size)
            .padding(.horizontal, side)
            .padding(.vertical, max(12, geo.safeAreaInsets.bottom))
        }
        if options { menu }
      }
      .frame(width: size.width, height: size.height)
      .clipped()
    }
    .animation(.easeOut(duration: 0.31), value: phase == .message)
    .foregroundStyle(.white)
    .buttonStyle(.plain)
    .font(.system(size: 15, weight: .medium))
    .preferredColorScheme(.dark)
  }
  func control(
    _ title: String, _ symbol: String, _ action: PierAction, primary: Bool = false,
    icon: Bool = false
  ) -> some View {
    Button {
      options = false
      send(action)
    } label: {
      PillLabel(title: title, symbol: symbol, primary: primary, icon: icon)
    }.accessibilityLabel(title)
  }
  var optionsButton: some View {
    Button {
      options.toggle()
    } label: {
      Image(systemName: "ellipsis").frame(width: 44, height: 44)
        .background(coal.opacity(0.72), in: Circle())
    }.accessibilityLabel("Scene options")
  }
  var menu: some View {
    SceneMenu(close: { options = false }) {
      if model.saved != nil {
        control("Saved take", "film", .archive)
      }
      control("Start again", "arrow.counterclockwise", .restart)
      if ShallowsProgress.load(from: .standard) != nil || model.saved != nil {
        control("The man in the shirt", "water.waves", .rejoin)
      }
      if EveningProgress.reached(in: .standard) {
        control("After the ambulance", "moon.haze", .evening)
      }
      control("Kitchen scene", "cup.and.saucer", .kitchen)
      control("The painted sun", "sun.max", .morning)
      control("Before the splash", "film.stack", .splash)
      control("The depth", "newspaper", .depth)
      control("Two blue numbers", "water.waves", .pool)
      control("Round the other side", "sailboat", .boathouses)
      control("The last thing in the kiosk", "refrigerator", .closing)
      control("Something to ask them", "phone", .asking)
    }
    .onChange(of: phase) { _, _ in options = false }
  }
  private func message(_ size: CGSize) -> some View {
    let h = min(size.height, size.width * 0.527)
    let w = min(size.width * 0.525, h * 1.14)
    return ZStack {
      Album.print.resizable().scaledToFill().frame(width: size.width, height: size.height).blur(
        radius: 26)
      LinearGradient(
        colors: [coal.opacity(0.56), coal.opacity(0.97)], startPoint: .topLeading,
        endPoint: .bottomTrailing)
      HStack(spacing: h * 0.069) {
        Button {
          send(.lower)
        } label: {
          Album.print.resizable().aspectRatio(16 / 9, contentMode: .fit)
            .frame(width: w)
            .padding(h * 0.018).padding(.bottom, h * 0.051)
            .background(Color(red: 0.947, green: 0.923, blue: 0.857))
            .shadow(color: .black.opacity(0.36), radius: 21, y: 9)
            .rotationEffect(.degrees(-3.2))
        }.accessibilityLabel("Lower phone")
        VStack(alignment: .leading, spacing: h * 0.039) {
          HStack(spacing: 10) {
            Circle().fill(brass).frame(width: 8, height: 8)
            Text("MUM").tracking(2.6).font(.system(size: 13, weight: .bold)).foregroundStyle(cream)
            Text("18:40").font(.system(size: 13)).foregroundStyle(.white.opacity(0.65))
          }
          VStack(alignment: .leading, spacing: 9) {
            ForEach(["Same again this year please.", "And get her feet in."], id: \.self) { text in
              Text(text).font(.system(size: min(23, max(15, h * 0.041)), weight: .regular))
                .lineSpacing(3).fixedSize(horizontal: false, vertical: true)
                .padding(.horizontal, 15).padding(.vertical, 11)
                .background(.white.opacity(0.115), in: RoundedRectangle(cornerRadius: 18))
            }
          }
          control("Put phone away", "chevron.down", .lower, primary: true)
        }.frame(width: min(size.width * 0.307, h * 0.67), alignment: .leading)
      }
      VStack {
        HStack {
          Spacer()
          optionsButton
        }
        Spacer()
        Capsule().fill(.white.opacity(0.47)).frame(width: 77, height: 4)
      }.padding(.horizontal, 36).padding(.vertical, 15)
    }
    .frame(width: size.width, height: size.height).clipped()
    .contentShape(Rectangle())
    .simultaneousGesture(
      DragGesture(minimumDistance: 25).onEnded {
        if $0.translation.height > 40 { send(.lower) }
      })
  }
  private func lookSurface(_ size: CGSize) -> some View {
    Color.clear.contentShape(Rectangle())
      .gesture(
        DragGesture(minimumDistance: 5).onChanged { v in
          let dx = v.translation.width - lastDrag.width
          let dy = v.translation.height - lastDrag.height
          lastDrag = v.translation
          let k: Float = model.enlarged ? 0.37 : (phase == .match ? 0.69 : 1.17)
          send(.look(SIMD2(Float(-dx / size.height) * k, Float(dy / size.height) * k)))
        }.onEnded { _ in lastDrag = .zero }
      )
      .onTapGesture { point in
        if phase == .review {
          let u = (point.x - size.width / 2) / size.height
          let v = point.y / size.height - 0.5
          send(.zoom(.init(Float(u) * 0.43, Float(-v) * 0.4)))
        }
      }
  }
  func textBar(_ title: String) -> some View { TextBar(text: title) }
  @ViewBuilder func controls(_ size: CGSize) -> some View {
    VStack(spacing: 8) {
      HStack {
        if phase == .recording {
          HStack {
            Circle().fill(model.playing ? .red : .white).frame(width: 10, height: 10)
            Text(timecode).monospacedDigit()
          }.padding(.horizontal, 14).frame(height: 38).background(
            .black.opacity(0.62), in: Capsule())
        } else if phase == .review || phase == .chosen {
          if phase == .review {
            control(
              model.enlarged ? "Zoom out" : "Zoom in",
              model.enlarged ? "minus.magnifyingglass" : "plus.magnifyingglass", .zoom(.zero),
              icon: true)
          } else {
            textBar("Kept for Mum")
          }
        } else if phase == .arrive || phase == .walkOut {
          VStack(alignment: .leading, spacing: 4) {
            Text("FRIDAY    18:40").tracking(2.6).font(.system(size: 11, weight: .bold))
              .foregroundStyle(cream)
            Text("Talluddsbadet").font(.system(size: min(34, size.height * 0.067), design: .serif))
          }.shadow(color: .black, radius: 5)
        } else if model.canLook && phase != .match {
          control("Centre view", "scope", .center, icon: true)
        }
        Spacer()
        if phase == .recording {
          control(
            model.playing ? "Pause" : "Resume", model.playing ? "pause.fill" : "play.fill", .pause,
            icon: true)
        } else {
          control(
            captions ? "Turn off captions" : "Turn on captions",
            captions ? "captions.bubble.fill" : "captions.bubble", .captions, icon: true)
          if !model.playing { optionsButton }
        }
      }
      Spacer()
      if captions, let text = model.caption, phase != .review || model.playing {
        textBar(text)
      }
      switch phase {
      case .arrive where model.elapsed > 1.8:
        HStack {
          textBar("Swipe to look around")
          Spacer()
          control("Walk to the bend", "figure.walk", .walk, primary: true)
        }
      case .bend:
        control("Walk to the end", "figure.walk", .walk, primary: true)
      case .tip, .match:
        HStack(spacing: 12) {
          Button {
            send(.photo)
          } label: {
            Album.print.resizable().aspectRatio(16 / 9, contentMode: .fit)
              .frame(height: 52).padding(3).background(cream).rotationEffect(.degrees(-4))
          }.accessibilityLabel(phase == .match ? "Hide old photo" : "Show old photo")
          if phase == .tip {
            textBar("Tap Mum’s photo to line up the shot.")
          } else {
            textBar("Drag to match the ladder and the kiosk roof.")
            Spacer()
            control("Line up", "viewfinder", .assist)
          }
          if phase == .tip { Spacer() }
        }
      case .ready:
        Button {
          send(.record)
        } label: {
          Circle().fill(Color(red: 0.95, green: 0.19, blue: 0.16)).padding(5)
            .overlay(Circle().stroke(.white, lineWidth: 3)).frame(width: 62, height: 62)
            .shadow(radius: 5)
        }.accessibilityLabel("Record jump")
      case .review:
        if model.frame == 419 && !model.playing {
          textBar("Drag the filmstrip to choose a still. Tap the picture to look closer.")
        }
        reviewBar
      case .chosen:
        HStack {
          control("Choose another", "film", .chooseAgain)
          Spacer()
          if model.elapsed > 2.4 {
            control("Put phone away", "chevron.down", .onward, primary: true)
          }
        }
      default: EmptyView()
      }
    }
  }
  private var timecode: String {
    String(format: "00:%02d.%02d", model.frame / 30, model.frame % 30)
  }
  private var reviewBar: some View {
    HStack(spacing: 6) {
      control(
        model.playing ? "Pause" : "Play", model.playing ? "pause.fill" : "play.fill",
        model.playing ? .pause : .play, icon: true)
      control("Previous frame", "chevron.left", .back, icon: true)
      VStack(spacing: 4) {
        Text(timecode).font(.caption.monospacedDigit()).shadow(color: .black, radius: 4)
        GeometryReader { track in
          Album.strip.resizable()
            .frame(width: track.size.width, height: 44)
            .clipShape(RoundedRectangle(cornerRadius: 6))
            .overlay {
              RoundedRectangle(cornerRadius: 3)
                .fill(brass).frame(width: 4, height: 52)
                .shadow(color: .black, radius: 2)
                .position(x: track.size.width * CGFloat(model.frame) / 419, y: 22)
            }
            .contentShape(Rectangle())
            .gesture(
              DragGesture(minimumDistance: 0).onChanged { g in
                send(.seek(Int((g.location.x / max(1, track.size.width) * 419).rounded())))
              }
            )
            .accessibilityLabel("Filmstrip")
            .accessibilityValue(timecode)
            .accessibilityAdjustableAction { d in send(d == .increment ? .forward : .back) }
        }.frame(height: 44)
      }
      control("Next frame", "chevron.right", .forward, icon: true)
      control("Keep for Mum", "checkmark", .keep, primary: true)
    }
    .padding(.horizontal, 10).padding(.vertical, 8)
    .background(coal.opacity(0.71), in: RoundedRectangle(cornerRadius: 22))
  }
}

/// The scenes of the chapter, one after another. They share the beach, which takes a moment to load.
public struct ChapterOneView: View {
  private enum Place { case opening, shallows, evening, kitchen, morning, splash, depth, pool, boathouses, closing, asking }
  @State private var place: Place
  @State private var beach: PierRenderer?
  @State private var history: MorningProgress?
  @State private var restarts = 0
  @State private var entry = SceneEntry.resumed
  private let direct: Bool
  public init() {
    let args = ProcessInfo.processInfo.arguments
    direct =
      args.contains("--silent-test") || args.contains("--kitchen")
      || args.contains { $0.hasPrefix("--kitchen-benchmark-") }
    let shallows = args.contains { $0.hasPrefix("--shallows") }
    let evening = args.contains { $0.hasPrefix("--evening") }
    let morning = args.contains { $0.hasPrefix("--morning") }
    let splash = args.contains { $0.hasPrefix("--splash") }
    let depth = args.contains { $0.hasPrefix("--depth") }
    let pool = args.contains { $0 == "--pool" || $0 == "--pool-test" }
    let boathouses = args.contains { $0.hasPrefix("--boathouses") }
    let closing = args.contains { $0.hasPrefix("--closing") }
    let asking = args.contains { $0.hasPrefix("--asking") }
    _place = State(initialValue: direct ? .kitchen : asking ? .asking : closing ? .closing : boathouses ? .boathouses : pool ? .pool : depth ? .depth : splash ? .splash : morning ? .morning
                    : evening ? .evening : shallows ? .shallows : .opening)
  }
  public var body: some View {
    switch place {
    case .asking:
      AskingView(entry: entry) { next in
        switch next {
        case .again:
          entry = .again
          restarts += 1
        case .opening: place = .opening
        case .closing:
          entry = .resumed
          place = .closing
        }
      }.id(restarts)
    case .closing:
      ClosingView(entry: entry) { next in
        switch next {
        case .onward:
          entry = .fresh
          place = .asking
        case .again:
          entry = .again
          restarts += 1
        case .opening: place = .opening
        case .boathouses:
          entry = .resumed
          place = .boathouses
        }
      }.id(restarts)
    case .boathouses:
      BoathouseView(entry: entry) { next in
        switch next {
        case .onward:
          entry = .fresh
          place = .closing
        case .again:
          entry = .again
          restarts += 1
        case .opening: place = .opening
        case .pool:
          entry = .resumed
          place = .pool
        }
      }.id(restarts)
    case .pool:
      PoolView(entry: entry) { next in
        switch next {
        case .onward:
          entry = .fresh
          place = .boathouses
        case .again:
          entry = .again
          restarts += 1
        case .opening: place = .opening
        case .depth:
          entry = .resumed
          place = .depth
        }
      }.id(restarts)
    case .depth:
      DepthView(entry: entry) { next in
        switch next {
        case .onward:
          entry = .resumed
          place = .pool
        case .again:
          entry = .again
          restarts += 1
        case .opening: place = .opening
        case .splash:
          entry = .resumed
          place = .splash
        }
      }.id(restarts)
    case .splash:
      SplashView(entry: entry, history: history, beach: beach) { next in
        switch next {
        case .onward:
          beach = nil
          entry = .fresh
          place = .depth
        case .again:
          entry = .again
          restarts += 1
        case .opening:
          beach = nil
          place = .opening
        case .morning:
          beach = nil
          entry = .resumed
          place = .morning
        }
      }.id(restarts)
    case .morning:
      MorningView(entry: entry) { next, progress, renderer in
        switch next {
        case .onward:
          history = progress
          beach = progress.plan == .walk ? renderer : nil
          entry = .fresh
          place = .splash
        case .again:
          entry = .again
          restarts += 1
        case .opening: place = .opening
        case .kitchen: cook()
        }
      }.id(restarts)
    case .kitchen:
      KitchenView {
        entry = .fresh
        place = .morning
      }
        .overlay(alignment: .leading) {
          if !direct {
            Button {
              place = .opening
            } label: {
              Image(systemName: "chevron.left").foregroundStyle(.white)
                .frame(width: 44, height: 44).background(.black.opacity(0.5), in: Circle())
            }.buttonStyle(.plain).padding(10).accessibilityLabel("Back to the pier")
          }
        }
    case .shallows:
      ShallowsView(beach: beach, entry: entry) { next in
        switch next {
        case .again:
          entry = .again
          restarts += 1
        case .opening: place = .opening
        case .onward, .evening:
          entry = next == .onward ? .fresh : .resumed
          place = .evening
        case .kitchen: cook()
        }
      }.id(restarts)
    case .evening:
      EveningView(beach: beach, entry: entry) { next in
        switch next {
        case .again:
          entry = .again
          restarts += 1
        case .opening: place = .opening
        case .shallows:
          entry = .resumed
          place = .shallows
        case .kitchen: cook()
        }
      }.id(restarts)
    case .opening:
      OpeningView(beach: beach) { action, renderer in
        if case .kitchen = action { return cook() }
        if case .asking = action {
          beach = nil
          history = nil
          entry = .resumed
          place = .asking
          return
        }
        if case .closing = action {
          beach = nil
          history = nil
          entry = .resumed
          place = .closing
          return
        }
        if case .boathouses = action {
          beach = nil
          history = nil
          entry = .resumed
          place = .boathouses
          return
        }
        if case .pool = action {
          beach = nil
          history = nil
          entry = .resumed
          place = .pool
          return
        }
        if case .depth = action {
          beach = nil
          history = nil
          entry = .resumed
          place = .depth
          return
        }
        if case .splash = action {
          history = nil
          beach = nil
          entry = .resumed
          place = .splash
          return
        }
        if case .morning = action {
          beach = nil
          entry = .resumed
          place = .morning
          return
        }
        beach = renderer
        if case .onward = action { entry = .fresh } else { entry = .resumed }
        if case .evening = action { place = .evening } else { place = .shallows }
      }
    }
  }
  /// Off to the kitchen. The beach is too large to keep while nobody is there.
  private func cook() {
    beach = nil
    place = .kitchen
  }
}

private struct OpeningView: View {
  @StateObject private var player: PierPlayer
  @Environment(\.scenePhase) private var phase
  private let leave: (PierAction, PierRenderer?) -> Void
  init(beach: PierRenderer?, leave: @escaping (PierAction, PierRenderer?) -> Void) {
    _player = StateObject(wrappedValue: PierPlayer(beach))
    self.leave = leave
  }
  var body: some View {
    ZStack {
      Color.black
      SceneStage(device: player.renderer?.device, delegate: player).allowsHitTesting(false)
      if let error = player.error {
        Text(error).padding(28).foregroundStyle(.white)
      } else {
        PierOverlay(model: player.sequence, captions: player.captioned) { action in
          switch action {
          case .kitchen, .onward, .rejoin, .evening, .morning, .splash, .depth, .pool, .boathouses, .closing, .asking: leave(action, player.renderer)
          default: player.perform(action)
          }
        }
      }
    }
    .ignoresSafeArea()
    .onChange(of: phase) { _, value in player.activity(value == .active) }
    .onDisappear { player.activity(false) }
    #if os(iOS)
      .statusBarHidden()
      .persistentSystemOverlays(.hidden)
    #endif
  }
}
