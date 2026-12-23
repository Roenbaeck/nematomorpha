// Stack two strips at native resolution. The headings refer to exact frames
// in the 30 fps movie. Their times include the lead-in to the kitchen scene.
import CoreGraphics
import CoreText
import Foundation
import ImageIO

let args = CommandLine.arguments
let folder = URL(fileURLWithPath: args[1])
let gutter = 6, cell = 378, inset = 36
let width = 4 * cell + 3 * gutter + 2 * inset
let height = 1084
let paper = CGContext(
  data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4,
  space: CGColorSpace(name: CGColorSpace.sRGB)!,
  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
let ink = CGColor(red: 0.045, green: 0.070, blue: 0.067, alpha: 1)
let gold = CGColor(red: 0.93, green: 0.72, blue: 0.46, alpha: 1)
let chalk = CGColor(red: 0.95, green: 0.93, blue: 0.88, alpha: 1)
paper.setFillColor(ink)
paper.fill(CGRect(x: 0, y: 0, width: width, height: height))

func label(_ text: String, _ x: Int, _ y: Int, _ size: CGFloat, _ color: CGColor,
           _ font: String = "HelveticaNeue-Medium", tracking: CGFloat = 0) {
  let style: [NSAttributedString.Key: Any] = [
    .init(kCTFontAttributeName as String): CTFontCreateWithName(font as CFString, size, nil),
    .init(kCTKernAttributeName as String): tracking,
    .init(kCTForegroundColorAttributeName as String): color
  ]
  let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: style))
  paper.textPosition = CGPoint(x: x, y: y)
  CTLineDraw(line, paper)
}
for (index, pass) in args.dropFirst(2).prefix(2).enumerated() {
  let file = folder.appendingPathComponent("speech-\(index).png")
  let image = CGImageSourceCreateImageAtIndex(CGImageSourceCreateWithURL(file as CFURL, nil)!, 0, nil)!
  precondition(image.width == width - 2*inset && image.height == 406)
  let y = index == 0 ? 506 : 36
  label(pass.uppercased(), inset, y + 423, 18, gold, tracking: 3)
  paper.draw(image, in: CGRect(x: inset, y: y, width: image.width, height: image.height))
}
label("“It was moving.”", inset, 1012, 48, chalk, "Georgia")
label("ELIN     /     THE KITCHEN", width - 364, 1022, 18, gold, tracking: 3)
for (i, sound) in ["M", "OO", "V", "ING"].enumerated() {
  let x = inset + i * (cell + gutter)
  label(sound, x + 109, 968, 23, chalk, tracking: 1.8)
  label(["42.20 s","42.27 s","42.40 s","42.50 s"][i], x + 174, 968, 20, chalk, "Menlo")
}
let file = folder.appendingPathComponent("Elin-Speech.png")
let dest = CGImageDestinationCreateWithURL(file as CFURL, "public.png" as CFString, 1, nil)!
CGImageDestinationAddImage(dest, paper.makeImage()!, nil)
if !CGImageDestinationFinalize(dest) { exit(1) }
