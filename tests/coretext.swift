// Run on macOS with "swift tests/coretext.swift" from the repository root.
import CoreText
import CoreGraphics
import Foundation

// The same 192 BMP characters as tests/core_warnings.py.
let characters = Array(##"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя0123456789!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~№₽€£¥¢±−×÷≈≠≤≥°‰©®™§¶•·…–—«»“”‘’"##.utf16)
precondition(Set(characters).count == 192 && characters.count == 192)
let sizes: [CGFloat] = (9...32).map { CGFloat($0) } + [9.9, 11.25, 12.5, 13.75, 16.25, 17.5, 21.25, 27.5, 36, 42, 48]
let weights = ["Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"]
// Each entry is a file and the weights to draw. Static files ignore the weight.
var faces: [(String, [Int])] = weights.map { ("static/LumeoSans-\($0)", [0]) }
faces += weights.map { ("static/LumeoSans-\($0 == "Regular" ? "" : $0)Italic", [0]) }
faces += ["Regular", "Italic"].map { ("variable/LumeoSansVariable-\($0)", Array(stride(from: 100, through: 900, by: 50))) }
var count = 0
for (style, instances) in faces {
    let url = URL(fileURLWithPath: "fonts/\(style).ttf")
    guard let provider = CGDataProvider(url: url as CFURL),
          let source = CGFont(provider),
          let canvas = CGContext(data: nil, width: 128, height: 96, bitsPerComponent: 8,
                                 bytesPerRow: 128, space: CGColorSpaceCreateDeviceGray(),
                                 bitmapInfo: CGImageAlphaInfo.none.rawValue) else {
        fatalError("Cannot load \(style)")
    }
    for weight in instances { for px in sizes {
        let base = CTFontCreateWithGraphicsFont(source, px, nil, nil)
        var font = base
        if weight > 0 {
            let tag = NSNumber(value: 0x77676874)  // wght
            let axes = CTFontCopyVariationAxes(base) as? [[String: Any]] ?? []
            precondition(axes.count == 2
                         && (axes[0][kCTFontVariationAxisMinimumValueKey as String] as? NSNumber)?.intValue == 100
                         && (axes[0][kCTFontVariationAxisMaximumValueKey as String] as? NSNumber)?.intValue == 900
                         && (axes[1][kCTFontVariationAxisIdentifierKey as String] as? NSNumber)?.intValue == 0x6f70737a
                         && (axes[1][kCTFontVariationAxisMinimumValueKey as String] as? NSNumber)?.intValue == 16
                         && (axes[1][kCTFontVariationAxisMaximumValueKey as String] as? NSNumber)?.intValue == 48,
                         "Unexpected axes in \(style)")
            let descriptor = CTFontDescriptorCreateWithAttributes(
                [kCTFontVariationAttribute: [tag: NSNumber(value: weight)]] as CFDictionary)
            font = CTFontCreateCopyWithAttributes(base, px, nil, descriptor)
        }
        var glyphs = [CGGlyph](repeating: 0, count: characters.count)
        precondition(CTFontGetGlyphsForCharacters(font, characters, &glyphs, characters.count))
        for (index, id) in glyphs.enumerated() {
            var glyph = id
            canvas.setFillColor(gray: 1, alpha: 1)
            canvas.fill(CGRect(x: 0, y: 0, width: 128, height: 96))
            canvas.setFillColor(gray: 0, alpha: 1)
            var origin = CGPoint(x: 20, y: 28)
            CTFontDrawGlyphs(font, &glyph, &origin, 1, canvas)
            canvas.flush()
            let pixels = UnsafeBufferPointer(start: canvas.data!.assumingMemoryBound(to: UInt8.self), count: 128 * 96)
            precondition(pixels.contains { $0 < 240 }, "Blank U+\(String(characters[index], radix: 16)) in \(style) at \(px)px")
            count += 1
        }
    } }
}
print("CoreText rendered \(count) glyphs")
