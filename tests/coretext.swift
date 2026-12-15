// Run on macOS with "swift tests/coretext.swift" from the repository root.
import CoreText
import CoreGraphics
import Foundation

let characters = Array("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя0123456789".utf16)
var count = 0
for style in ["Regular", "Medium", "SemiBold", "Bold", "Italic"] {
    let url = URL(fileURLWithPath: "fonts/static/LumeoSans-\(style).ttf")
    guard let provider = CGDataProvider(url: url as CFURL),
          let source = CGFont(provider),
          let canvas = CGContext(data: nil, width: 80, height: 80, bitsPerComponent: 8,
                                 bytesPerRow: 80, space: CGColorSpaceCreateDeviceGray(),
                                 bitmapInfo: CGImageAlphaInfo.none.rawValue) else {
        fatalError("Cannot load \(style)")
    }
    for px in 9...32 {
        let font = CTFontCreateWithGraphicsFont(source, CGFloat(px), nil, nil)
        var glyphs = [CGGlyph](repeating: 0, count: characters.count)
        precondition(CTFontGetGlyphsForCharacters(font, characters, &glyphs, characters.count))
        for var glyph in glyphs {
            canvas.setFillColor(gray: 1, alpha: 1)
            canvas.fill(CGRect(x: 0, y: 0, width: 80, height: 80))
            canvas.setFillColor(gray: 0, alpha: 1)
            var origin = CGPoint(x: 16, y: 25)
            CTFontDrawGlyphs(font, &glyph, &origin, 1, canvas)
            canvas.flush()
            let pixels = UnsafeBufferPointer(start: canvas.data!.assumingMemoryBound(to: UInt8.self), count: 6400)
            precondition(pixels.contains { $0 < 240 }, "Blank glyph in \(style) at \(px)px")
            count += 1
        }
    }
}
print("CoreText rendered \(count) glyphs")
