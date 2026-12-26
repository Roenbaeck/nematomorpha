import SwiftUI

struct PoolOverlay: View {
  enum Exit { case again, opening, depth }
  private static let elin = Album.load("Elin", scene: "Depth")
  let model: PoolSequence
  let views: [String: PoolShot.Camera]
  let captions: Bool
  let send: (PoolChoice) -> Void
  var toggle: () -> Void = {}
  var hold: (Bool) -> Void = { _ in }
  var leave: (Exit) -> Void = { _ in }
  @State private var options = false
  @State private var reading = false
  private var step: PoolProgress.Step { model.step }
  private var t: Double { model.elapsed }
  private var shot: PoolShot { model.shot }

  var body: some View {
    GeometryReader { geo in
      let size = geo.size
      let side = max(geo.safeAreaInsets.leading, geo.safeAreaInsets.trailing, size.width * 0.066)
      ZStack {
        if reading {
          DepthArticle(size: size, scale: min(size.width/730, size.height/420), photo: 0,
                       send: { _ in reading = false }, returnTo: "Photo")
        } else if model.finished {
          ending
        } else {
          Color.black.opacity(Double(shot.shade)).allowsHitTesting(false)
          if step == .photograph || step == .texts || model.comparing {
            phone(size)
          } else {
            targets(size)
          }
          VStack(spacing: 0) {
            HStack(alignment: .top) {
              heading(size)
              Spacer()
              SceneButtons(captions: captions, toggle: toggle) { menu(true) }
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
      .simultaneousGesture(swipe)
    }
    .foregroundStyle(.white).buttonStyle(.plain)
    .font(.system(size: 15, weight: .medium)).preferredColorScheme(.dark)
  }

  private func menu(_ open: Bool) { options = open; hold(open) }

  private var swipe: some Gesture {
    DragGesture(minimumDistance: 27).onEnded { v in
      guard !options else { return }
      let d = v.translation
      if reading {
        if d.width > max(54, abs(d.height)) { reading = false }
        return
      }
      if d.height > 54 && d.height > abs(d.width) {
        if model.comparing { send(.lower) }
        if step == .texts { send(.approach) }
      } else if abs(d.width) > max(54, abs(d.height)) {
        if step == .closer, d.width < 0 { send(.turn) }
        if (step == .window || step == .ladder), (model.window == .near) == (d.width < 0) {
          send(.walk)
        }
      }
    }
  }

  @ViewBuilder private func heading(_ size: CGSize) -> some View {
    if model.comparing || step == .photograph {
      PillButton("Read article", "newspaper", icon: size.width < 904) { reading = true }
    } else if step == .stop {
      SceneTitle(time: "CHAPTER TWO   ·   STILL WATER", place: "Two blue numbers", height: size.height)
        .padding(12).background(Palette.coal.opacity(0.82), in: RoundedRectangle(cornerRadius: 13))
        .opacity(min(1, max(0, (t-0.8)/0.88)))
    } else if step == .doors && !model.comparing {
      TextBar(text: "Monday, 08:35   ·   Lövvik swimming hall")
    } else if [.window, .ladder, .matched].contains(step), !model.walking {
      HStack(spacing: 12) {
        ForEach(PoolProgress.Window.allCases, id: \.self) { end in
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
    Button { send(action) } label: {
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
      case .window where model.numberAvailable || model.seen:
        target(model.seen ? "Hear this number again" : "Read the blue number", .read, at: shot.screen(camera.number, aspect: aspect), in: size,
               width: w*0.19, height: h*0.24, hint: model.seen ? 0 : model.inView-6.5)
      case .ladder where model.window == .near:
        target("Point out the ladder", .point, at: shot.screen(camera.ladder, aspect: aspect), in: size,
               width: w*0.23, height: h*0.43, hint: model.inView-5)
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
      let w = min(h*0.847, size.width*0.41)
      DepthArticle.entrance.resizable().aspectRatio(1.5, contentMode: .fit).frame(width: w)
        .accessibilityLabel(DepthArticle.description)
        .padding(7).background(.black, in: RoundedRectangle(cornerRadius: 9))
        .shadow(color: .black.opacity(0.55), radius: 18)
        .rotationEffect(.degrees(-3)).position(x: size.width*0.257, y: h*0.48)
    } else {
      let photo = CGSize(width: min(h*1.04, size.width*0.73), height: min(h*1.04, size.width*0.73)/1.5)
      Color.black.opacity(0.78)
      VStack(spacing: 5) {
        Text(DepthArticle.name + "   ·   Saturday").font(.system(size: 15, weight: .bold, design: .serif))
        ZStack {
          DepthArticle.entrance.resizable().accessibilityLabel(DepthArticle.description)
          target("Ladder in the photograph", .point, at: .init(0.224, 0.501), in: photo,
                 width: photo.width*0.22, height: photo.height*0.29, hint: t-7)
        }.frame(width: photo.width, height: photo.height)
      }.padding(8).background(Palette.coal, in: RoundedRectangle(cornerRadius: 9)).offset(y: -15)
    }
  }

  private func button(_ label: String, _ icon: String, _ action: PoolChoice,
                      main: Bool = false) -> some View {
    PillButton(label, icon, primary: main) { send(action) }
  }

  @ViewBuilder private func controls(_ size: CGSize) -> some View {
    if let line = model.track.line, captions {
      let who = line.voice.name == "here" ? "Elin  →" : line.line.who.capitalized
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
          if t > 1.4 { button("Go closer", "figure.walk", .closer, main: true) }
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
        case .drink, .change: button("Did you find out?", "bubble.left", .ask, main: true)
        case .question: button("Go to the window", "figure.walk", .walk, main: true)
        case .window, .ladder:
          if step == .ladder && model.window == .near {
            TextBar(text: "Point out the ladder to Elin.")
            button("Look again", "photo", .photo)
          } else {
            if step == .ladder {
              TextBar(text: "Can you see the ladder from here?")
            } else if model.both {
              button("Saturday’s article", "newspaper", .photo, main: true)
            } else if !model.seen {
              TextBar(text: "Find the blue figures on the tiles.")
            }
            button(model.window == .near ? "Walk to the far window" : "Back to the first window",
                   model.window == .near ? "arrow.right" : "arrow.left", .walk)
          }
        case .photograph: TextBar(text: "Find the ladder in Saturday’s photograph.")
        case .matched:
          button("Ask at the desk", "person.fill.questionmark", .desk)
          button("Go to the door", "door.left.hand.open", .leave)
        case .outside:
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
          PillButton("Play again", "arrow.counterclockwise") { leave(.again) }
          PillButton("Back to Mum’s photo", "photo") { leave(.opening) }
        }.padding(.top, 17)
      }
    }
  }
}
