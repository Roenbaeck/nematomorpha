// Draw a small footer for synchronized review exports. The two camera views
// have identical dimensions and no image-specific colour or scaling changes.
import CoreGraphics
import CoreText
import Foundation
import ImageIO

let width = 1920
let height = 114
let context = CGContext(
  data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4,
  space: CGColorSpace(name: CGColorSpace.sRGB)!,
  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
let gradient = CGGradient(
  colorsSpace: CGColorSpace(name: CGColorSpace.sRGB)!,
  colors: [CGColor(red: 0.024, green: 0.049, blue: 0.049, alpha: 0.92),
           CGColor(red: 0.024, green: 0.049, blue: 0.049, alpha: 0)] as CFArray,
  locations: [0,1])!
context.drawLinearGradient(gradient, start: .zero, end: CGPoint(x: 0, y: height), options: [])
let ivory = CGColor(red: 1.0, green: 0.91, blue: 0.75, alpha: 1)
let attributes = [
  NSAttributedString.Key(kCTFontAttributeName as String): CTFontCreateWithName("HelveticaNeue-Medium" as CFString, 24, nil),
  NSAttributedString.Key(kCTKernAttributeName as String): 4.2,
  NSAttributedString.Key(kCTForegroundColorAttributeName as String): ivory
] as [NSAttributedString.Key: Any]
let labels = CommandLine.arguments.dropFirst(2).prefix(2).map { $0.uppercased() }
for (index, label) in labels.enumerated() {
  let line = CTLineCreateWithAttributedString(NSAttributedString(string: label, attributes: attributes))
  let length = CTLineGetTypographicBounds(line, nil, nil, nil)
  context.textPosition = CGPoint(x: CGFloat(index * 960 + 480) - length / 2, y: 30)
  CTLineDraw(line,context)
}
let url = URL(fileURLWithPath: CommandLine.arguments[1])
let destination = CGImageDestinationCreateWithURL(url as CFURL,"public.png" as CFString,1,nil)!
CGImageDestinationAddImage(destination,context.makeImage()!,nil)
if !CGImageDestinationFinalize(destination) { exit(1) }
