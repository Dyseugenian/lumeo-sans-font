# Lumeo Sans 1.009

[Light comparison](Light.png) · [Dark comparison](Dark.png)

The only revised outlines are Cyrillic U+044D and U+042D. Lowercase terminals now have horizontal cuts and a shorter crossbar. The capital has a wider aperture and a longer crossbar. Upright styles have revised shoulder curves. All advance widths and the 1.008 hint programs are preserved.

Run `python lab/1.009/build.py` with fontTools from the repository root. The script reads lab/1.008. Golos Text is a visual reference only.

DirectWrite, RGB ClearType 100%, gamma 1.8, enhanced contrast 0.5. Two letters, five styles, sixteen sizes from 9 to 42 px, two backgrounds and three horizontal offsets produced 960 samples per version. The expected structure was a single connected shape without closed counters. Warnings at all three thresholds (35%, 50%, 65%) decreased from three to two, both remaining cases in Italic. At the 50% threshold warnings decreased from 36 to 30, including five newly flagged cases at 9 px. This test does not measure reading comfort. All five fonts passed OpenType Sanitizer.
