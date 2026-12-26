import SwiftUI

struct DepthOverlay: View {
  enum Exit { case again, opening, splash, onward }
  let model: DepthSequence
  let send: (DepthChoice) -> Void
  @Binding var options: Bool
  var leave: (Exit) -> Void = { _ in }
  @GestureState private var drag = CGSize.zero
  @State private var carried = CGSize.zero
  @Environment(\.accessibilityReduceMotion) private var reduceMotion

  var body: some View {
    GeometryReader { geo in
      let size = geo.size
      let scale = min(size.width/730, size.height/420)
      ZStack {
        Color.black
        if model.step != .end || model.elapsed < 1.25 {
          phone(size, scale: scale)
            .contentShape(Rectangle()).simultaneousGesture(swipe(size))
            .accessibilityHidden(options)
        } else {
          ending.opacity(DepthSequence.ease((model.elapsed - 1.25)/0.65))
        }
        if options {
          SceneMenu(close: { options = false }) {
            PillButton("Start again", "arrow.counterclockwise") { leave(.again) }
            PillButton("Before the splash", "film.stack") { leave(.splash) }
            PillButton("Back to Mum’s photo", "photo") { leave(.opening) }
          }
        }
      }
      .frame(width: size.width, height: size.height).clipped()
    }
    .foregroundStyle(.white).buttonStyle(.plain)
    .font(.system(size: 15, weight: .medium)).preferredColorScheme(.dark)
  }

  private func phone(_ size: CGSize, scale: CGFloat) -> some View {
    let lower = model.step == .end ? DepthSequence.ease(model.elapsed/0.55) : 0
    let across = model.reading ? max(0, drag.width) : carried.width*model.page
    let down = model.canPutAway ? max(0, drag.height) : carried.height*(1-lower)
    let paper = max(0, model.page - across/size.width)
    return ZStack {
      DepthThread(model: model, size: size, scale: scale, send: { choice in
        carried = .zero
        send(choice)
      }, menu: { options = true })
        .offset(x: reduceMotion ? 0 : -0.15*size.width*paper)
        .overlay(Color.black.opacity(0.45*paper).allowsHitTesting(false))
        .allowsHitTesting(!model.reading).accessibilityHidden(model.reading)
      if model.page > 0 {
        DepthArticle(size: size, scale: scale, photo: model.photo, send: send)
          .opacity(reduceMotion ? paper : 1)
          .offset(x: reduceMotion ? 0 : size.width*(1-paper))
          .allowsHitTesting(model.reading).accessibilityHidden(!model.reading)
      }
    }
    .offset(y: reduceMotion ? 0 : lower*size.height + down)
    .opacity((1-lower) * (model.step == .link ? DepthSequence.ease(model.elapsed/0.43) : 1))
  }

  private func swipe(_ size: CGSize) -> some Gesture {
    DragGesture(minimumDistance: 12, coordinateSpace: .global)
      .updating($drag) { v, state, _ in
        if model.reading && !model.enlarged && v.translation.width > abs(v.translation.height) {
          state.width = v.translation.width
        } else if model.canPutAway && v.translation.height > abs(v.translation.width) {
          state.height = v.translation.height
        }
      }
      .onEnded { v in
        let d = v.translation
        if model.reading && d.width > max(abs(d.height), size.width*0.12) {
          if model.enlarged {
            send(.closePhoto)
          } else {
            carried = CGSize(width: d.width, height: 0)
            send(.back)
          }
        } else if model.canPutAway && d.height > max(abs(d.width), size.height*0.16) {
          carried = CGSize(width: 0, height: d.height)
          send(.away)
        }
      }
  }

  private var ending: some View {
    VStack(spacing: 13) {
      Text("END OF CHAPTER ONE").font(.caption.bold()).tracking(2.6).foregroundStyle(Palette.cream)
      Text("The Drowning").font(.system(size: 34, design: .serif))
      PillButton("Chapter Two · Still Water", "chevron.right", primary: true) { leave(.onward) }
      HStack(spacing: 10) {
        PillButton("Read again", "bubble.left.and.bubble.right") { leave(.again) }
        PillButton("Back to Mum’s photo", "photo") { leave(.opening) }
      }.padding(.top, 16)
    }
  }
}

private struct DepthThread: View {
  private static let elin = Album.load("Elin", scene: "Depth")
  let model: DepthSequence
  let size: CGSize
  let scale: CGFloat
  let send: (DepthChoice) -> Void
  let menu: () -> Void
  private let incoming = Color(red: 0.166, green: 0.211, blue: 0.223)
  private let outgoing = Color(red: 0.105, green: 0.385, blue: 0.465)
  private let accent = Color(red: 0.606, green: 0.878, blue: 0.934)
  private var width: CGFloat { min(size.width*0.83, 670*scale) }
  private var t: Double { model.elapsed }
  private var link: Bool { model.step == .link }

  var body: some View {
    ZStack {
      Album.print.resizable().scaledToFill().frame(width: size.width, height: size.height)
        .blur(radius: 23*scale)
      LinearGradient(colors: [
        Color(red: 0.025, green: 0.074, blue: 0.084).opacity(0.77),
        Color(red: 0.023, green: 0.035, blue: 0.048).opacity(0.96)
      ], startPoint: .topLeading, endPoint: .bottomTrailing)
      VStack(spacing: 0) {
        header.frame(height: 76*scale)
        Rectangle().fill(.white.opacity(0.14)).frame(height: 0.7)
        if link {
          Spacer()
          linkPreview
          Spacer()
        } else {
          exchange.padding(.top, 15*scale)
          Spacer(minLength: 0)
          footer
        }
      }.frame(width: width).padding(.bottom, 15*scale)
    }
    .frame(width: size.width, height: size.height).clipped()
    .font(.system(size: 19*scale))
  }

  private var header: some View {
    HStack(spacing: 12*scale) {
      Self.elin.resizable().frame(width: 134*scale, height: 75.375*scale)
        .offset(x: -6.5*scale, y: 13*scale)
        .frame(width: 44*scale, height: 44*scale).clipShape(Circle())
        .overlay(Circle().strokeBorder(.white.opacity(0.25), lineWidth: 1))
        .accessibilityHidden(true)
      Text("Elin").font(.system(size: 21*scale, weight: .semibold))
      Spacer()
      Text("Saturday   14:36").font(.system(size: 14*scale, weight: .medium))
        .foregroundStyle(.white.opacity(0.72))
      Button(action: menu) {
        Image(systemName: "ellipsis").font(.system(size: 18*scale, weight: .semibold))
          .frame(width: 44, height: 44).contentShape(Rectangle())
      }.accessibilityLabel("Scene options")
    }
  }

  private var linkPreview: some View {
    let enter = DepthSequence.ease((t - 0.54)/0.38)
    return Button { send(.open) } label: {
      HStack(spacing: 0) {
        DepthArticle.entrance.resizable().scaledToFill()
          .frame(width: width*0.5, height: width/3).clipped()
        VStack(alignment: .leading, spacing: 12*scale) {
          Text(DepthArticle.name).font(.system(size: 17*scale, weight: .semibold, design: .serif))
            .foregroundStyle(.white.opacity(0.77))
          Text(DepthArticle.linkTitle).font(.system(size: 24*scale, weight: .semibold))
            .tracking(-0.45*scale).multilineTextAlignment(.leading)
          Label("Open article", systemImage: "arrow.up.right")
            .font(.system(size: 16*scale, weight: .medium))
            .foregroundStyle(accent).padding(.top, 7*scale)
        }.padding(.horizontal, 22*scale)
          .frame(width: width*0.5, alignment: .leading)
      }.background(incoming).clipShape(RoundedRectangle(cornerRadius: 22*scale))
        .overlay(RoundedRectangle(cornerRadius: 22*scale).strokeBorder(.white.opacity(0.13)))
    }
    .accessibilityLabel("Open article").accessibilityHint(DepthArticle.name + ". " + DepthArticle.linkTitle)
    .accessibilityHidden(t < 0.8)
    .opacity(enter).offset(y: 13*scale*(1-enter))
  }

  private var thumbnail: some View {
    Button { send(.open) } label: {
      HStack(spacing: 12*scale) {
        DepthArticle.entrance.resizable().frame(width: 96*scale, height: 64*scale)
        VStack(alignment: .leading, spacing: 3*scale) {
          Text(DepthArticle.name).font(.system(size: 13*scale, weight: .medium))
            .foregroundStyle(.white.opacity(0.73))
          Text(DepthArticle.linkTitle).font(.system(size: 15*scale, weight: .semibold))
        }
        Image(systemName: "arrow.up.right").font(.system(size: 14*scale))
          .foregroundStyle(.white.opacity(0.65)).padding(.trailing, 16*scale)
      }
      .background(incoming.opacity(0.82), in: RoundedRectangle(cornerRadius: 16*scale))
      .clipShape(RoundedRectangle(cornerRadius: 16*scale))
    }.accessibilityLabel("Reopen article").accessibilityHint(DepthArticle.linkTitle)
  }

  private var exchange: some View {
    VStack(alignment: .leading, spacing: 9*scale) {
      thumbnail
      if model.step != .typing {
        bubble(DepthSequence.first, arrived: model.step != .reply)
      }
      if model.step == .sent || model.step == .last || model.step == .end {
        bubble(DepthSequence.question, mine: true, arrived: model.step != .sent)
          .frame(maxWidth: .infinity, alignment: .trailing)
      }
      if model.typing {
        dots
      } else if model.step == .last || model.step == .end {
        bubble(DepthSequence.last, arrived: model.step == .end)
      }
    }.frame(width: width, alignment: .leading)
  }

  private var dots: some View {
    HStack(spacing: 5*scale) {
      ForEach(0..<3) { i in
        let lift = max(0, sin(t*6.4 - Double(i)*0.92))
        Circle().fill(.white.opacity(0.48 + 0.48*lift)).frame(width: 8*scale, height: 8*scale)
          .offset(y: -2.5*scale*lift)
      }
    }
    .padding(.horizontal, 16*scale).frame(height: 40*scale)
    .background(incoming, in: Capsule())
    .accessibilityElement(children: .ignore).accessibilityLabel("Elin is typing")
  }

  private func bubble(_ words: String, mine: Bool = false, arrived: Bool) -> some View {
    let arrival = arrived ? 1 : DepthSequence.ease(t/0.26)
    return Text(words).padding(.horizontal, 16*scale).padding(.vertical, 10*scale)
      .background(mine ? outgoing : incoming, in: RoundedRectangle(cornerRadius: 20*scale))
      .opacity(arrival).offset(y: 9*scale*(1-arrival))
  }

  @ViewBuilder private var footer: some View {
    if model.canSend {
      Button { send(.send) } label: {
        HStack(spacing: 12*scale) {
          Text(DepthSequence.question)
          Spacer()
          Image(systemName: "arrow.up.circle.fill")
            .font(.system(size: 34*scale)).foregroundStyle(accent)
        }.padding(.trailing, 8*scale).padding(.leading, 17*scale)
          .frame(minHeight: 44, idealHeight: 50*scale)
          .background(.white.opacity(0.055), in: Capsule())
          .overlay(Capsule().strokeBorder(.white.opacity(0.27))).contentShape(Capsule())
      }
      .accessibilityLabel("Send What for?").opacity(0.15 + 0.85*DepthSequence.ease((t - 1.65)/0.3))
      .padding(.bottom, 10*scale)
    } else if model.canPutAway && t >= 2.45 {
      // The gesture can be used sooner. Don't publish an invisible button to VoiceOver.
      Button { send(.away) } label: {
        Label("Put phone away", systemImage: "chevron.down")
          .font(.system(size: 14*scale, weight: .medium)).foregroundStyle(.white.opacity(0.72))
          .padding(.horizontal, 18).frame(minHeight: 44).contentShape(Rectangle())
      }.opacity(0.15 + 0.85*DepthSequence.ease((t - 2.45)/0.65))
    }
  }
}
