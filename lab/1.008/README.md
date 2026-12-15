# Lumeo Sans 1.008

Local preview of Cyrillic capital Ve (U+0412). Build from the repository root with `python lab/1.008/build.py` and fontTools. The source is the 1.006 baseline with the raised M. All glyphs except U+0412 and all advances match 1.007.

The 1.007 upper counter used a different point order from the original on-curve flags. This revision places both inner extrema on the intended points, with vertical tangents in the upright styles. The bowl sides use the stem width with a small italic correction. The horizontal bridge targets 95% of the outer horizontal stroke.

[Comparison](Comparison.png) includes equal-height outlines, enlarged DirectWrite samples and native-size text. [Difference](Difference-1004-1007.png) shows the previous change only. Green marks darker pixels, orange marks lighter ones. The differences are amplified.

All five TTFs passed OTS. At RGB ClearType 100%, gamma 1.8 and enhanced contrast 0.5, 480 placements per version covered five styles, sixteen sizes, two backgrounds and three horizontal offsets. Each version produced twelve topology warnings at 50% coverage and zero simultaneous warnings across 35%, 50% and 65%. This test does not establish readability.
