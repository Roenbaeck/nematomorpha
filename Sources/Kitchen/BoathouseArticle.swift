import SwiftUI

/// The short item in the local paper. It gives the name of the lake and very little else. The picture was
/// taken from the road, where the player stands afterwards.
struct BoathouseArticle: View {
  static let headline = "Man dies after being brought ashore"
  static let words = [
    "A man died on Sunday evening after being brought ashore at Lomtjärn.",
    "Ambulance and rescue crews had been called to the lake earlier in the evening.",
  ]
  static let description = "Three red boathouses in a row, photographed from the road between the pines. All their doors are shut."
  private let ink = Color(red: 0.085, green: 0.116, blue: 0.124)
  private let red = Color(red: 0.71, green: 0.167, blue: 0.113)
  let size: CGSize
  let photo: CGImage?
  let close: () -> Void

  var body: some View {
    let scale = min(size.width / 730, size.height / 420), width = min(size.width * 0.855, 875 * scale)
    ZStack {
      Color(red: 0.978, green: 0.97, blue: 0.94)
      VStack(spacing: 0) {
        ZStack {
          Text(DepthArticle.name).font(.system(size: 35 * scale, weight: .black, design: .serif)).tracking(-1.6 * scale)
          HStack {
            Button(action: close) {
              Label("Put it away", systemImage: "chevron.left")
                .font(.system(size: 16 * scale, weight: .semibold))
                .frame(minWidth: 60, minHeight: 44, alignment: .leading).contentShape(Rectangle())
            }.accessibilityLabel("Put the phone away")
            Spacer()
            Text("Monday").font(.system(size: 14 * scale, weight: .medium))
          }
        }.frame(height: max(52, 74 * scale))
        Rectangle().fill(ink).frame(height: 1.5)
        HStack(alignment: .center, spacing: width * 0.042) {
          picture.frame(width: width * 0.52)
          copy(scale).frame(width: width * 0.438, alignment: .leading)
        }.frame(maxHeight: .infinity)
        Rectangle().fill(ink.opacity(0.25)).frame(height: 0.7)
        HStack {
          Text("Local news").bold()
          Spacer()
        }.font(.system(size: 13 * scale)).foregroundStyle(ink.opacity(0.72))
          .frame(height: 45 * scale).padding(.bottom, 7 * scale).accessibilityHidden(true)
      }
      .foregroundStyle(ink).frame(width: width)
    }
    .frame(width: size.width, height: size.height)
    .accessibilityElement(children: .contain)
    .accessibilityAction(.escape, close)
  }

  /// A telephone's picture in a newspaper: a little flat, and not quite straight in its colours.
  @ViewBuilder private var picture: some View {
    if let photo {
      Image(decorative: photo, scale: 1).resizable().aspectRatio(1.5, contentMode: .fit)
        .saturation(0.80).contrast(0.94)
        .accessibilityElement().accessibilityAddTraits(.isImage).accessibilityLabel(Self.description)
    } else {
      Color(red: 0.80, green: 0.80, blue: 0.77).aspectRatio(1.5, contentMode: .fit)
    }
  }

  private func copy(_ scale: CGFloat) -> some View {
    VStack(alignment: .leading, spacing: 10 * scale) {
      HStack(spacing: 10 * scale) {
        Text("LOMTJÄRN").tracking(1.5).fontWeight(.bold).foregroundStyle(red)
        Rectangle().fill(ink.opacity(0.36)).frame(width: 1, height: 12 * scale)
        Text("Updated 07:10").foregroundStyle(ink.opacity(0.72))
      }.font(.system(size: 13 * scale))
      Text(Self.headline)
        .font(.system(size: 27 * scale, weight: .bold, design: .serif))
        .tracking(-0.5 * scale).accessibilityAddTraits(.isHeader)
      ForEach(Self.words, id: \.self) { Text($0) }
    }
    .font(.system(size: 16.8 * scale)).lineSpacing(1.6 * scale)
    .fixedSize(horizontal: false, vertical: true)
  }
}
