import SwiftUI

/// A short local report. This is typeset in-game, so even the smallest phone
/// gets the whole story at once and VoiceOver can read it in order.
struct DepthArticle: View {
  static let name = "Lövviksposten"
  static let linkTitle = "Lövvik pool closed for the afternoon"
  static let headline = "Woman dies after being pulled from pool"
  static let entrance = Album.load("Entrance", scene: "Depth")
  static let description = "Through the left door, a ladder with yellow grips at the corner of the pool. A handwritten sign on the door says “Closed for the rest of the day” in Swedish."
  private let ink = Color(red: 0.085, green: 0.116, blue: 0.124)
  private let red = Color(red: 0.71, green: 0.167, blue: 0.113)
  let size: CGSize
  let scale: CGFloat
  let photo: Double
  let send: (DepthChoice) -> Void
  var returnTo = "Elin"

  var body: some View {
    let width = min(size.width * 0.855, 875*scale)
    ZStack {
      Color(red: 0.978, green: 0.97, blue: 0.94)
      VStack(spacing: 0) {
        masthead.frame(height: max(52, 74*scale))
        Rectangle().fill(ink).frame(height: 1.5)
        HStack(alignment: .center, spacing: width*0.042) {
          photograph(width*0.46)
          copy.frame(width: width*0.498, alignment: .leading)
        }.frame(maxHeight: .infinity)
        Rectangle().fill(ink.opacity(0.25)).frame(height: 0.7)
        HStack {
          Label("Swipe right to return to \(returnTo)", systemImage: "arrow.right")
          Spacer()
          Text("Local news").bold()
        }.font(.system(size: 13*scale)).foregroundStyle(ink.opacity(0.72))
          .frame(height: 45*scale).padding(.bottom, 7*scale)
          .accessibilityHidden(true)
      }
      .foregroundStyle(ink).frame(width: width).accessibilityHidden(photo > 0)
      if photo > 0 {
        ZStack(alignment: .topTrailing) {
          Color.black
          Self.entrance.resizable().scaledToFit().frame(width: size.width, height: size.height)
            .scaleEffect(0.85 + 0.15*photo)
            .accessibilityLabel(Self.description)
            .onTapGesture { send(.closePhoto) }
          Button { send(.closePhoto) } label: {
            Image(systemName: "xmark").font(.system(size: 17, weight: .medium))
              .frame(width: 44, height: 44).background(.black.opacity(0.67), in: Circle())
          }.accessibilityLabel("Close photograph")
            .padding(.top, 12).padding(.trailing, size.width * 0.075)
        }.opacity(photo)
      }
    }
    .frame(width: size.width, height: size.height)
    .accessibilityAction(.escape) { send(photo > 0 ? .closePhoto : .back) }
  }

  private var masthead: some View {
    ZStack {
      Text(Self.name)
        .font(.system(size: 35*scale, weight: .black, design: .serif)).tracking(-1.6*scale)
      HStack {
        Button { send(.back) } label: {
          Label(returnTo, systemImage: "chevron.left")
            .font(.system(size: 16*scale, weight: .semibold))
            .frame(minWidth: 60, minHeight: 44, alignment: .leading).contentShape(Rectangle())
        }.accessibilityLabel("Back to \(returnTo)")
        Spacer()
        Text("Saturday").font(.system(size: 14*scale, weight: .medium))
      }
    }
  }

  private func photograph(_ width: CGFloat) -> some View {
    Button { send(.enlarge) } label: {
      Self.entrance.resizable().aspectRatio(1.5, contentMode: .fit)
        .frame(width: width)
        .overlay(alignment: .bottomTrailing) {
          Image(systemName: "arrow.up.left.and.arrow.down.right")
            .font(.system(size: 14*scale, weight: .medium)).foregroundStyle(.white)
            .frame(width: 34*scale, height: 34*scale)
            .background(.black.opacity(0.62), in: Circle()).padding(10*scale)
        }
    }.accessibilityLabel("Enlarge photograph").accessibilityHint(Self.description)
  }

  private var copy: some View {
    VStack(alignment: .leading, spacing: 10*scale) {
      HStack(spacing: 10*scale) {
        Text("LÖVVIK").tracking(1.5).fontWeight(.bold).foregroundStyle(red)
        Rectangle().fill(ink.opacity(0.36)).frame(width: 1, height: 12*scale)
        Text("Updated 13:52").foregroundStyle(ink.opacity(0.72))
      }.font(.system(size: 13*scale))
      Text(Self.headline)
        .font(.system(size: 27*scale, weight: .bold, design: .serif))
        .tracking(-0.5*scale).accessibilityAddTraits(.isHeader)
      Text("A woman has died in hospital after being pulled from the water at Lövvik’s indoor swimming pool on Saturday morning.")
      Text("The council has closed the pool for the afternoon and cancelled the rest of today’s bookings.")
    }
    .font(.system(size: 16.8*scale)).lineSpacing(1.6*scale)
    .fixedSize(horizontal: false, vertical: true)
  }
}
