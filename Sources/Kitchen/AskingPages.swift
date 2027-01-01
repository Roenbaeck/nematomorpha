import SwiftUI

/// What the player reads or looks at in this scene, large enough to read. The picture stays behind it.
private struct AskingPanel<Content: View>: View {
  let size: CGSize
  let title, detail: String
  let close: (title: String, action: () -> Void)?
  @ViewBuilder let content: Content
  var body: some View {
    ZStack {
      Color.black.opacity(0.55)
      VStack(alignment: .leading, spacing: 0) {
        HStack(alignment: .firstTextBaseline, spacing: 12) {
          Text(title).font(.system(size: 20, weight: .semibold)).accessibilityAddTraits(.isHeader)
          Text(detail).font(.system(size: 13, weight: .medium)).foregroundStyle(.white.opacity(0.7))
          Spacer()
          if let close { PillButton(close.title, "chevron.down", action: close.action) }
        }.padding(.bottom, 8)
        Rectangle().fill(.white.opacity(0.14)).frame(height: 0.7)
        content.padding(.top, 12)
      }
      .padding(.horizontal, 24).padding(.vertical, 16)
      .frame(width: min(size.width * 0.80, 640))
      .background(Color(red: 0.055, green: 0.078, blue: 0.086).opacity(0.97), in: RoundedRectangle(cornerRadius: 24))
    }
    .accessibilityElement(children: .contain).accessibilityAddTraits(.isModal)
  }
}

/// The end of what the three of them have written, on Elin's phone.
struct AskingThread: View {
  let size: CGSize
  let close: () -> Void
  var body: some View {
    AskingPanel(size: size, title: "Elin, Johan, Sara", detail: "", close: ("Give it back", close)) {
      ViewThatFits(in: .vertical) {
        rows(9)
        rows(5)
        ScrollView { rows(6) }
      }
    }
  }
  private func rows(_ gap: CGFloat) -> some View {
    VStack(spacing: gap) {
      ForEach(Array(GroupThread.last.enumerated()), id: \.offset) { _, one in
        let mine = one.from == "Elin"
        if let day = one.day {
          Text("\(day) \(one.time)").font(.system(size: 12, weight: .medium)).foregroundStyle(.white.opacity(0.66))
        }
        VStack(alignment: .leading, spacing: 2) {
          if !mine { Text(one.from).font(.system(size: 12, weight: .bold)).foregroundStyle(Palette.brass) }
          Text(one.words).font(.system(size: 17))
        }
        .padding(.horizontal, 15).padding(.vertical, 8)
        .background(
          mine ? Color(red: 0.105, green: 0.385, blue: 0.465) : Color(red: 0.166, green: 0.211, blue: 0.223),
          in: RoundedRectangle(cornerRadius: 18))
        .frame(maxWidth: .infinity, alignment: mine ? .trailing : .leading)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(one.from), \(one.day ?? "Friday") \(one.time). \(one.words)")
      }
    }
  }
}

/// Sara's message in writing. Each sentence can be heard again.
struct AskingTranscript: View {
  let size: CGSize
  let sentences: [String]
  let again: Set<Int>
  let play: (Int) -> Void
  let close: () -> Void
  var body: some View {
    AskingPanel(size: size, title: "Sara", detail: "Voice message · 22 August, 08:47", close: ("Close", close)) {
      VStack(alignment: .leading, spacing: 8) {
        ForEach(sentences.indices, id: \.self) { k in
          Button { play(k) } label: {
            HStack(spacing: 14) {
              Image(systemName: again.contains(k) ? "arrow.counterclockwise" : "play.fill")
                .font(.system(size: 15, weight: .semibold)).foregroundStyle(Palette.brass).frame(width: 22)
              Text(sentences[k]).font(.system(size: 18)).multilineTextAlignment(.leading)
              Spacer(minLength: 0)
            }
            .padding(.horizontal, 14).frame(minHeight: 48)
            .background(.white.opacity(0.07), in: RoundedRectangle(cornerRadius: 14)).contentShape(Rectangle())
          }.accessibilityHint("Plays this again")
        }
      }
    }
  }
}

/// Maj's pictures of the pier, on her phone.
struct AskingPhotos: View {
  static let descriptions = [
    "The bathing ladder of the pier. One side of it hangs loose from its bolt.",
    "A plank of the pier, split along its length. The tip of a shoe at the edge of the picture.",
    "Under the edge of the pier, from down on the landing. A rope is tied beside the white board. It is whole. Where it goes into the water there is only the sky.",
  ]
  let size: CGSize
  let pictures: [CGImage]
  let photo: Int
  let enlarged, dated: Bool
  /// She has said all she has to say about it.
  let ready: Bool
  let talking: Bool
  let send: (AskingChoice) -> Void
  /// How far the enlarged picture has been drawn from the knot, and by the finger that is on it now.
  @State private var moved = CGSize.zero
  @GestureState private var drag = CGSize.zero

  private var knot: SIMD3<Float> { AskingFiles.shared.knot }
  /// The picture stands on its side between the bars of the screen.
  private var frame: CGSize {
    let high = size.height * 0.94
    return CGSize(width: min(size.width * 0.84, high * 1.5), height: min(size.width * 0.84, high * 1.5) / 1.5)
  }
  private var near: CGFloat { enlarged ? min(4.2, max(2.2, 0.34 / CGFloat(max(0.03, knot.z)))) : 1 }
  /// Never past the edges of the picture.
  private var offset: CGSize {
    guard enlarged else { return .zero }
    let most = CGSize(width: frame.width * (near - 1) / 2, height: frame.height * (near - 1) / 2)
    let x = (0.5 - CGFloat(knot.x)) * frame.width * near + moved.width + drag.width
    let y = (0.5 - CGFloat(knot.y)) * frame.height * near + moved.height + drag.height
    return CGSize(width: min(most.width, max(-most.width, x)), height: min(most.height, max(-most.height, y)))
  }

  var body: some View {
    ZStack {
      Color.black.opacity(0.93)
      if pictures.indices.contains(photo) {
        Image(decorative: pictures[photo], scale: 1).resizable().interpolation(.high)
          .frame(width: frame.width, height: frame.height)
          .scaleEffect(near).offset(offset)
          .frame(width: frame.width, height: frame.height).clipped()
          .contentShape(Rectangle())
          .animation(.easeInOut(duration: 0.45), value: enlarged)
          .id(photo).transition(.opacity)
          .accessibilityElement().accessibilityAddTraits(.isImage).accessibilityLabel(Self.descriptions[photo])
      }
      if photo == 2, !enlarged {
        Button { send(.enlarge(true)) } label: {
          Circle().stroke(.white.opacity(talking ? 0.3 : 0.85), lineWidth: 2).frame(width: 46, height: 46)
            .shadow(color: .black.opacity(0.6), radius: 5).frame(width: 78, height: 78).contentShape(Circle())
        }
        .accessibilityLabel("The knot")
        .offset(x: (CGFloat(knot.x) - 0.5) * frame.width, y: (CGFloat(knot.y) - 0.5) * frame.height)
      }
      HStack {
        turn("Previous picture", "chevron.left", photo - 1)
        Spacer()
        turn("Next picture", "chevron.right", photo + 1)
      }.padding(.horizontal, size.width * 0.07)
    }
    .animation(.easeInOut(duration: 0.25), value: photo)
    .gesture(
      DragGesture(minimumDistance: 12)
        .updating($drag) { v, state, _ in if enlarged { state = v.translation } }
        .onEnded { v in
          if enlarged {
            let most = CGSize(width: frame.width * near / 2, height: frame.height * near / 2)
            moved = CGSize(
              width: min(most.width, max(-most.width, moved.width + v.translation.width)),
              height: min(most.height, max(-most.height, moved.height + v.translation.height)))
          } else if abs(v.translation.width) > max(40, abs(v.translation.height)) {
            send(.photo(photo + (v.translation.width < 0 ? 1 : -1)))
          }
        }
    )
    .onChange(of: enlarged) { _, _ in moved = .zero }
    .overlay(alignment: .bottomLeading) { corner.padding(.leading, size.width * 0.09).padding(.bottom, 22) }
    .overlay(alignment: .bottomTrailing) {
      if ready { PillButton("Give it back", "hand.raised", primary: true) { send(.close) }.padding(.trailing, size.width * 0.09).padding(.bottom, 22) }
    }
    .accessibilityElement(children: .contain).accessibilityAddTraits(.isModal)
  }
  /// When it was taken, once somebody asks.
  private var corner: some View {
    HStack(spacing: 10) {
      if dated {
        Text(AskingSequence.pictures[photo].1).font(.system(size: 17, weight: .semibold)).monospacedDigit()
          .padding(.horizontal, 15).frame(height: 40).background(Palette.coal.opacity(0.86), in: Capsule())
      } else if photo == 2, enlarged {
        PillButton("Date", "calendar", primary: true) { send(.date) }
      }
      if enlarged { PillButton("Whole picture", "arrow.down.right.and.arrow.up.left", icon: true) { send(.enlarge(false)) } }
    }
  }
  @ViewBuilder private func turn(_ title: String, _ symbol: String, _ to: Int) -> some View {
    if AskingSequence.pictures.indices.contains(to), !enlarged {
      Button { send(.photo(to)) } label: {
        Image(systemName: symbol).font(.system(size: 22, weight: .bold)).frame(width: 48, height: 64)
          .background(Palette.coal.opacity(0.62), in: Capsule()).contentShape(Rectangle())
      }.accessibilityLabel(title)
    }
  }
}
