import SwiftUI

/// The council's notice on the board. It says when it was put up, and not when anybody will know. The sheet in
/// the world is in Swedish, and this is what it says.
struct ClosingNotice: View {
  static let headline = "Swimming suspended"
  static let lead = "Swimming at Talluddsbadet is suspended until further notice."
  static let words = [
    "The council is investigating reports of a film on the water. Samples have been taken.",
    "The pier is closed. The beach is open.",
  ]
  static let day = "Monday 31 August"
  // One of the numbers that are set aside for films and books.
  static let office = "Environment Office  ·  0980-319 212"
  private static let ink = Color(red: 0.07, green: 0.09, blue: 0.11), blue = Color(red: 0.04, green: 0.24, blue: 0.46)
  let size: CGSize
  let close: () -> Void

  var body: some View {
    let scale = min(size.width / 730, size.height / 420), height = size.height * 0.90, width = min(height * 1.414, size.width * 0.80)
    ZStack {
      Color.black.opacity(0.52)
      sheet(scale).frame(width: width, height: height)
      VStack {
        HStack {
          PillButton("Step back", "chevron.left", action: close)
          Spacer()
        }
        Spacer()
      }.padding(.horizontal, max(14, size.width * 0.03)).padding(.vertical, 14)
    }
    .frame(width: size.width, height: size.height)
    .contentShape(Rectangle()).onTapGesture(perform: close)
    .accessibilityElement(children: .contain).accessibilityAddTraits(.isModal)
    .accessibilityAction(.escape, close)
  }

  private func sheet(_ scale: CGFloat) -> some View {
    ZStack {
      // The plastic round the paper.
      RoundedRectangle(cornerRadius: 7 * scale).fill(Color(red: 0.86, green: 0.89, blue: 0.90))
      VStack(alignment: .leading, spacing: 0) {
        Text(Self.headline).font(.system(size: 42 * scale, weight: .heavy)).tracking(-0.8 * scale)
          .foregroundStyle(Self.blue).accessibilityAddTraits(.isHeader)
        Rectangle().fill(Self.blue).frame(height: 4 * scale).padding(.top, 9 * scale).padding(.bottom, 16 * scale)
        Text(Self.lead).font(.system(size: 21 * scale, weight: .semibold)).padding(.bottom, 13 * scale)
        ForEach(Self.words, id: \.self) { Text($0).padding(.bottom, 9 * scale) }
        Spacer(minLength: 6 * scale)
        HStack(alignment: .firstTextBaseline) {
          Text(Self.day).fontWeight(.semibold)
          Spacer()
          Text(Self.office)
        }.font(.system(size: 14 * scale))
      }
      .font(.system(size: 18.5 * scale)).lineSpacing(2 * scale).foregroundStyle(Self.ink)
      .padding(.horizontal, 34 * scale).padding(.top, 26 * scale).padding(.bottom, 24 * scale)
      .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
      .background(Color(red: 0.985, green: 0.985, blue: 0.97))
      .padding(6 * scale)
      // Grey light on it.
      LinearGradient(
        colors: [.white.opacity(0.22), .clear, .clear, .black.opacity(0.05)], startPoint: .topLeading, endPoint: .bottomTrailing
      ).clipShape(RoundedRectangle(cornerRadius: 7 * scale)).allowsHitTesting(false)
      VStack {
        screws(scale)
        Spacer()
        screws(scale)
      }.padding(12 * scale)
    }
    .compositingGroup()
    .shadow(color: .black.opacity(0.5), radius: 14, y: 6)
  }
  private func screws(_ scale: CGFloat) -> some View {
    let screw = Circle().fill(Color(red: 0.60, green: 0.62, blue: 0.62)).frame(width: 7 * scale, height: 7 * scale)
      .overlay { Rectangle().fill(.black.opacity(0.5)).frame(width: 5 * scale, height: 1 * scale).rotationEffect(.degrees(28)) }
    return HStack {
      screw
      Spacer()
      screw
    }.accessibilityHidden(true)
  }
}

/// The player's phone, held out for somebody else to look at.
struct ShownPhone: View {
  let topic: ClosingSequence.Topic
  let photo: CGImage?
  let height: CGFloat
  private let ink = Color(red: 0.085, green: 0.116, blue: 0.124)

  var body: some View {
    let scale = height / 200
    HStack(spacing: 11 * scale) {
      picture.frame(width: 166 * scale, height: 111 * scale).clipped()
      VStack(alignment: .leading, spacing: 6 * scale) {
        Text(DepthArticle.name).font(.system(size: 14 * scale, weight: .black, design: .serif))
        Rectangle().fill(ink).frame(height: 1)
        Text(topic == .pool ? DepthArticle.headline : BoathouseArticle.headline)
          .font(.system(size: 19 * scale, weight: .bold, design: .serif)).minimumScaleFactor(0.7)
      }.frame(width: 172 * scale, alignment: .leading)
    }
    .foregroundStyle(ink)
    .frame(width: 390 * scale, height: 178 * scale)
    .background(Color(red: 0.978, green: 0.97, blue: 0.94))
    .clipShape(RoundedRectangle(cornerRadius: 17 * scale))
    .padding(8 * scale)
    .background(Color(white: 0.035), in: RoundedRectangle(cornerRadius: 24 * scale))
    .overlay { RoundedRectangle(cornerRadius: 24 * scale).stroke(Color(white: 0.33), lineWidth: 1.2 * scale) }
    .compositingGroup()
    .shadow(color: .black.opacity(0.55), radius: 12 * scale, y: 5 * scale)
    .accessibilityElement(children: .ignore)
    .accessibilityLabel("Your phone. \(topic == .pool ? DepthArticle.headline : BoathouseArticle.headline)")
  }
  @ViewBuilder private var picture: some View {
    if topic == .pool {
      DepthArticle.entrance.resizable().scaledToFill()
    } else if let photo {
      Image(decorative: photo, scale: 1).resizable().scaledToFill().saturation(0.80).contrast(0.94)
    } else {
      Color(red: 0.80, green: 0.80, blue: 0.77)
    }
  }
}
