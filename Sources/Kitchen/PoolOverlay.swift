import SwiftUI

struct PoolOverlay: View {
  enum Exit { case onward, again, opening, depth }
  private static let elin = Album.load("Elin", scene: "Depth")
  let model: PoolSequence
  let views: [String: PoolShot.Camera]
  let captions: Bool
  /// A call has taken the sound. A tap anywhere goes on with the story.
  var waiting = false
  let send: (PoolChoice) -> Void
  var toggle: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
  @State private var options = false
  @State private var reading = false
  @State private var transcript = false
  @State private var paused = false
  /// How far the finger has moved the picture, and whether this touch has turned into a look around.
  @State private var dragged: CGSize?
  @State private var looked = false
  @GestureState private var touching = false
  private var step: PoolProgress.Step { model.step }
  private var t: Double { model.elapsed }
  private var shot: PoolShot { model.shot }

  var body: some View {
    GeometryReader { geo in
      let size = geo.size
      let side = max(geo.safeAreaInsets.leading, geo.safeAreaInsets.trailing, size.width * 0.066)
      ZStack {
        if transcript {
          interviewText
        } else if reading {
          DepthArticle(size: size, scale: min(size.width/730, size.height/420), photo: 0,
                       send: { _ in reading = false }, returnTo: "Photo")
        } else if model.finished {
          ending
        } else {
          Color.black.opacity(Double(shot.shade)).allowsHitTesting(false)
          if model.showingPhone {
            radio(size)
          } else if step == .texts || model.comparing {
            phone(size)
          } else {
            targets(size)
          }
          VStack(spacing: 0) {
            HStack(alignment: .top) {
              heading(size)
              Spacer()
              SceneButtons(captions: captions, toggle: { if !looked { toggle() } }) { if !looked { menu(true) } }
            }
            Spacer()
            controls(size)
          }
          .padding(.horizontal, side).padding(.top, 14)
          .padding(.bottom, max(18, geo.safeAreaInsets.bottom))
        }
        if options {
          SceneMenu(close: { menu(false) }) {
            PillButton("Start again", "arrow.counterclockwise") { leave(.again) }
            PillButton("The depth", "newspaper") { leave(.depth) }
            PillButton("Back to Mum’s photo", "photo") { leave(.opening) }
          }
        }
      }
      .frame(width: size.width, height: size.height).clipped()
      .contentShape(Rectangle())
      .simultaneousGesture(swipe)
      .simultaneousGesture(turning(size))
      .simultaneousGesture(TapGesture().onEnded {
        if waiting, !options, !transcript, !reading { send(.touch) }
      })
      .onChange(of: touching) { _, down in
        guard !down else { return }
        // Also comes when the system takes the touch away.
        dragged = nil
        send(.rest)
        Task { looked = false }
      }
    }
    .foregroundStyle(.white).buttonStyle(.plain)
    .font(.system(size: 15, weight: .medium)).preferredColorScheme(.dark)
  }

  private func menu(_ open: Bool) { options = open; hold(open || paused) }

  /// A drag may begin anywhere, also on something that can be pressed. Then it is not a press.
  private func press(_ action: PoolChoice) { if !looked { send(action) } }

  private var swipe: some Gesture {
    DragGesture(minimumDistance: 27).onEnded { v in
      guard !options, !transcript, !model.showingPhone else { return }
      let d = v.translation
      if reading {
        if d.width > max(54, abs(d.height)) { reading = false }
        return
      }
      if d.height > 54 && d.height > abs(d.width) {
        if model.comparing { send(.lower) }
        if step == .texts { send(.approach) }
      }
    }
  }

  /// The picture follows the finger. When it is lifted at speed, her head carries on for a moment.
  private func turning(_ size: CGSize) -> some Gesture {
    DragGesture(minimumDistance: 8).updating($touching) { _, down, _ in down = true }
      .onChanged { v in
        guard !options, !transcript, !reading, !waiting, model.canLook else {
          // While she wipes the glass the finger moves nothing. After that it counts from where it is.
          dragged = nil
          return
        }
        // Start from here. The first few points only told a drag from a tap.
        let last = dragged ?? v.translation
        dragged = v.translation
        looked = true
        turn(CGSize(width: v.translation.width-last.width, height: v.translation.height-last.height), size)
      }
      .onEnded { v in
        guard dragged != nil else { return }
        let rest = CGSize(width: v.predictedEndTranslation.width-v.translation.width,
                          height: v.predictedEndTranslation.height-v.translation.height)
        turn(CGSize(width: rest.width*0.4, height: rest.height*0.4), size)
        send(.rest)
      }
  }

  private func turn(_ d: CGSize, _ size: CGSize) {
    guard let view = views[shot.plate.rawValue], size.width > 0 else { return }
    let aspect = Float(size.width/size.height)
    let angle = shot.crop(aspect).z*36/shot.lens(view)/Float(size.width)
    let drag = SIMD2(-Float(d.width), Float(d.height))*angle
    send(.look(shot.turned(model.aim, by: drag, in: view, aspect: aspect)-model.aim))
  }

  @ViewBuilder private func heading(_ size: CGSize) -> some View {
    if model.showingPhone {
      PillButton("Transcript", "text.alignleft") { transcript = true; hold(true) }
    } else if model.comparing {
      PillButton("Read article", "newspaper", icon: size.width < 904) { reading = true }
    } else if step == .stop {
      SceneTitle(time: "CHAPTER TWO   ·   STILL WATER", place: "Two blue numbers", height: size.height)
        .padding(12).background(Palette.coal.opacity(0.82), in: RoundedRectangle(cornerRadius: 13))
        .opacity(min(1, max(0, (t-0.8)/0.88)))
    } else if step == .doors && !model.comparing {
      TextBar(text: "Monday, 08:35   ·   Lövvik swimming hall")
    } else if [.window, .destination, .matched].contains(step), !model.walking {
      HStack(spacing: 12) {
        if model.canReplay {
          PillButton("Replay interview", "waveform", icon: size.width < 790) { press(.play) }
        }
        ForEach(PoolProgress.Window.allCases.reversed(), id: \.self) { end in
          if model.progress.seen.contains(end) {
            Text(end.reading).monospacedDigit().foregroundStyle(Palette.cream)
              .padding(.horizontal, 15).frame(height: 39).background(Palette.coal.opacity(0.79), in: Capsule())
          }
        }
      }
    }
  }

  /// Real hit areas remain available before the small brass ring appears.
  private func target(_ label: String, _ action: PoolChoice, at unit: SIMD2<Float>,
                      in size: CGSize, width: CGFloat, height: CGFloat, hint: Double) -> some View {
    Button { press(action) } label: {
      ZStack {
        Color.clear
        if hint > 0 {
          Circle().stroke(Palette.cream, lineWidth: 1.5).frame(width: 14, height: 14)
            .shadow(color: .black, radius: 2)
            .offset(y: -max(22, height * 0.38))
            .opacity(min(1, hint)*0.84)
        }
      }.frame(width: max(52, width), height: max(52, height)).contentShape(Rectangle())
    }
    .accessibilityLabel(label)
    .position(x: size.width*CGFloat(unit.x), y: size.height*CGFloat(unit.y))
  }

  @ViewBuilder private func targets(_ size: CGSize) -> some View {
    let aspect = Float(size.width/size.height)
    let w = size.width, h = size.height
    if model.ready, let camera = views[shot.plate.rawValue] {
      switch step {
      case .doors:
        target("Pull the doors open", .enter, at: .init(0.5, 0.69), in: size, width: w*0.32,
               height: h*0.39, hint: 0)
      case .machine where !model.speakingToElin:
        target("Speak to Elin", .talk, at: .init(0.68, 0.41), in: size,
               width: w*0.34, height: h*0.54, hint: 0)
      case .pocket:
        target("Ten-krona coin", .coin, at: shot.screen(.init(0.634, 0.502), aspect: aspect), in: size,
               width: h*0.29, height: h*0.29, hint: t-6)
      case .window, .destination:
        if model.numberAvailable || model.seen,
           let place = shot.screen(camera.number, in: camera, aspect: aspect) {
          target(model.seen ? "Hear this number again" : "Read the blue number", .read,
                 at: place, in: size, width: w*0.18,
                 height: h*0.2, hint: model.seen ? 0 : model.inView-6.5)
            .accessibilityHint(model.window == .near ? "By the return wall" : "By the starting blocks")
        }
        if model.window == .far && !model.progress.foundBlocks {
          ForEach(camera.blocks.indices, id: \.self) { i in
            if let place = shot.screen(camera.blocks[i], in: camera, aspect: aspect) {
              target("Point out the starting blocks", .blocks, at: place, in: size,
                     width: w*(i == 0 ? 0.15 : 0.11), height: h*(i == 0 ? 0.19 : 0.145),
                     hint: i == 1 ? model.inView-6 : 0)
                .accessibilityHint("Lane \(i+1)")
            }
          }
        }
      default: EmptyView()
      }
    }
  }

  @ViewBuilder private func phone(_ size: CGSize) -> some View {
    let h = size.height
    if step == .texts {
      Color.black.opacity(0.51)
      VStack(alignment: .leading, spacing: 12) {
        HStack(spacing: 11) {
          Self.elin.resizable().scaledToFill().frame(width: 44, height: 44).clipShape(Circle())
          Text("Elin").font(.title3.bold())
          Spacer()
          Text("MONDAY    08:35").font(.caption.bold()).foregroundStyle(Palette.cream)
        }.padding(.bottom, 6)
        ForEach(["I’m inside.", "Bring a ten if you’ve got one."], id: \.self) { line in
          Text(line).font(.system(size: min(21, h*0.048))).padding(.horizontal, 17).padding(.vertical, 11)
            .background(Color(red: 0.166, green: 0.211, blue: 0.223), in: RoundedRectangle(cornerRadius: 19))
        }
      }.padding(22).frame(width: min(size.width*0.66, 466))
        .background(Palette.coal, in: RoundedRectangle(cornerRadius: 27))
        .offset(y: -13+max(0, 1-t*3)*h)
    } else if model.comparing {
      let w = min(h*0.79, size.width*0.34)
      DepthArticle.entrance.resizable().aspectRatio(1.5, contentMode: .fit).frame(width: w)
        .accessibilityLabel(DepthArticle.description)
        .padding(7).background(.black, in: RoundedRectangle(cornerRadius: 9))
        .shadow(color: .black.opacity(0.55), radius: 18)
        .rotationEffect(.degrees(-3)).position(x: size.width*0.465, y: h*0.47)
    }
  }

  /// Fit the controls to the glass of the handset in the Cycles shot.
  @ViewBuilder private func radio(_ size: CGSize) -> some View {
    if let display = views["Radio"]?.display {
      let aspect = Float(size.width/size.height)
      let unit = shot.screen(.init(0.5, 0.5), aspect: aspect)
      let imageWidth = size.width / CGFloat(shot.crop(aspect).z)
      let w = imageWidth * CGFloat(display.x), h = imageWidth * CGFloat(display.y)
      let playing = model.playback != nil && !paused
      let action = playing ? "Pause interview" : paused ? "Resume interview" : "Play interview"
      Button {
        if model.playback == nil { send(.play) }
        else { paused.toggle(); hold(paused) }
      } label: {
        VStack(alignment: .leading, spacing: w*0.021) {
          HStack(spacing: w*0.015) {
            Image(systemName: "dot.radiowaves.left.and.right")
            Text("RADIO LÖVVIK").tracking(w*0.002)
            Spacer()
            Text("Sunday").foregroundStyle(.white.opacity(0.73))
          }.font(.system(size: w*0.031, weight: .semibold)).foregroundStyle(Palette.brass)
          Text("Saturday at the pool").font(.system(size: w*0.055, weight: .semibold))
          HStack(spacing: w*0.034) {
            Image(systemName: playing ? "pause.fill" : "play.fill")
              .font(.system(size: w*0.049, weight: .bold)).foregroundStyle(Palette.coal)
              .frame(width: w*0.111, height: w*0.111).background(Palette.brass, in: Circle())
            VStack(spacing: w*0.011) {
              PoolWaveform(levels: model.waveform, progress: model.playhead/model.recordingLength)
                .frame(height: w*0.076)
              HStack {
                Text(model.playback == nil ? action : playing ? "Playing" : "Paused")
                Spacer()
                Text(String(format: "0:%02d  /  0:%02d", Int(model.playhead), Int(model.recordingLength)))
                  .monospacedDigit()
              }.font(.system(size: w*0.029, weight: .medium)).foregroundStyle(.white.opacity(0.87))
            }
          }.padding(.top, w*0.009)
        }
        .frame(width: w*0.786).offset(x: w*0.035)
        .frame(width: w, height: h).contentShape(Rectangle())
      }
      .accessibilityLabel(action)
      .rotationEffect(.radians(Double(display.z)))
      .position(x: size.width*CGFloat(unit.x), y: size.height*CGFloat(unit.y))
    }
  }

  private func speaker(_ name: String) -> String {
    switch name {
    case "reporter": "Reporter · Radio Lövvik"
    case "witness": "Swimmer · Radio Lövvik"
    default: name.capitalized
    }
  }

  private var interviewText: some View {
    VStack(spacing: 15) {
      HStack {
        Text("Saturday at the pool").font(.title3.bold())
        Spacer()
        PillButton("Close transcript", "xmark") { transcript = false; hold(paused) }
      }
      ScrollView {
        VStack(alignment: .leading, spacing: 9) {
          ForEach(PoolSequence.interview.indices, id: \.self) { i in
            if let line = model.track.script[PoolSequence.interview[i].key] {
              if i < 2 {
                Text(speaker(line.who)).font(.subheadline.bold()).foregroundStyle(Palette.brass)
                  .padding(.top, 6)
              }
              Text(line.text).font(.body).fixedSize(horizontal: false, vertical: true)
            }
          }
        }.frame(maxWidth: .infinity, alignment: .leading)
      }
    }
    .frame(maxWidth: 620).padding(.horizontal, 63).padding(.vertical, 19)
    .frame(maxWidth: .infinity, maxHeight: .infinity).background(Palette.coal)
  }

  private func button(_ label: String, _ icon: String, _ action: PoolChoice,
                      main: Bool = false) -> some View {
    PillButton(label, icon, primary: main) { press(action) }
  }

  @ViewBuilder private func controls(_ size: CGSize) -> some View {
    if let line = model.track.line, captions {
      let who = line.voice.name == "here" ? "Elin  →" : speaker(line.line.who)
      TextBar(speaker: who, text: line.line.text).frame(maxWidth: min(612, size.width*0.8))
    } else if model.ready && !(step == .window && model.window == .far && model.inView < 2.45) {
      HStack(spacing: 10) {
        switch step {
        case .stop:
          if t > 2.45 { button("Check your phone", "message.fill", .phone, main: true) }
        case .texts:
          if t > 0.92 { button("Go to the entrance", "figure.walk", .approach, main: true) }
        case .doors:
          if model.comparing {
            TextBar(text: "The notice is gone. The tape’s still there.")
            button("Lower phone", "chevron.down", .lower)
          } else {
            button("Saturday’s article", "newspaper", .compare)
            button("Go inside", "door.left.hand.open", .enter, main: true)
          }
        case .still:
          if t > 1.4 {
            if model.turnedAt == nil { TextBar(text: "Drag to look around.") }
            button("Go closer", "figure.walk", .closer, main: true)
          }
        case .closer:
          if model.canTurn {
            button("Where are you?", "waveform", .call)
            button(model.called ? "Turn towards Elin" : "Turn right", "arrow.right", .turn, main: model.called)
          }
        case .machine:
          if !model.speakingToElin {
            button("Elin", "bubble.left", .talk)
          } else {
            button("Check the little pocket", "bag", .pocket)
            button("Offer your coffee", "cup.and.saucer", .offer)
          }
        case .pocket: TextBar(text: "Find a ten for Elin.")
        case .drink, .change: button("How deep was the water?", "bubble.left", .ask, main: true)
        case .heard:
          button("Replay interview", "waveform", .play)
          button("Go to the window", "figure.walk", .walk, main: true)
        case .window:
          if model.canFollow {
            button("Follow the red cap", "figure.walk", .follow, main: true)
          } else if model.window == .near {
            TextBar(text: "Find the starting blocks.")
          } else if !model.progress.foundBlocks {
            TextBar(text: "Point out the starting blocks.")
          } else {
            TextBar(text: "Read the blue figures on the tiles.")
          }
          button(model.window == .near ? "Walk to the far window" : "Back to the first window",
                 model.window == .near ? "arrow.right" : "arrow.left", .walk)
        case .destination:
          if model.numberAvailable { TextBar(text: "Read the depth at this wall.") }
        case .matched:
          button("Ask at the desk", "person.fill.questionmark", .desk)
          button("Go to the door", "door.left.hand.open", .leave)
        case .outside:
          if t > 1.8 { button("You’re thinking about Tomas, aren’t you?", "bubble.left", .tomas, main: true) }
        case .memory:
          button("He was only in up to his belt", "bubble.left", .answer(.belt))
          button("I keep thinking about it too", "bubble.left", .answer(.think))
        default: EmptyView()
        }
      }
    }
  }

  private var ending: some View {
    ZStack {
      Color.black
      VStack(spacing: 14) {
        Text("STILL WATER   ·   NEXT").font(.caption.bold()).tracking(2.4).foregroundStyle(Palette.cream)
        Text("Round the other side").font(.system(size: 34, design: .serif))
        Text("Monday, 09:20   ·   The boathouses at Lomtjärn").foregroundStyle(Palette.cream)
        HStack {
          PillButton("Go on", "chevron.right", primary: true) { leave(.onward) }
          PillButton("Play again", "arrow.counterclockwise") { leave(.again) }
        }.padding(.top, 17)
      }
    }
  }
}

private struct PoolWaveform: View {
  let levels: [Float]
  let progress: Double

  var body: some View {
    GeometryReader { geo in
      let stride = geo.size.width / CGFloat(levels.count)
      let half = geo.size.height / 2
      let bars = Path { path in
        for (i, value) in levels.enumerated() {
          let x = stride * (CGFloat(i) + 0.5)
          let h = max(0.7, half * CGFloat(value))
          path.move(to: CGPoint(x: x, y: half-h))
          path.addLine(to: CGPoint(x: x, y: half+h))
        }
      }.stroke(style: StrokeStyle(lineWidth: stride * 0.56, lineCap: .round))
      bars.foregroundStyle(.white.opacity(0.52))
        .overlay {
          bars.foregroundStyle(Palette.brass)
            .mask(alignment: .leading) { Rectangle().frame(width: geo.size.width * progress) }
        }
    }
  }
}
