# Lumeo Sans 1.012

[Light comparison](Light.png) · [Dark comparison](Dark.png)

At 9–32 ppem the proportional one and both forms of three now use the same vertical reference as the tabular one and the other figures. The code reads the fitted CVT 86 before interpolating the interior points. It preserves the outlines, advance widths, baseline instructions and original behavior from 33 ppem upward.

Run `python lab/1.012/build.py` with fontTools from the repository root. Inputs are the five static 1.011 fonts.

DirectWrite checks covered all integer sizes from 9 through 32 px plus 11 fractional sizes, five styles, two backgrounds and both proportional and tabular pairs. At gamma 1.8 with RGB ClearType 100% (contrast 0.5) and 50% (contrast 1), top-row mismatches fell from 360 to zero across 1,400 pair comparisons. The first occupied row was measured on isolated digits using mean RGB threshold 135. The reference height was the median of the other eight digits.

All five files passed OTS. In the separate 960-sample connectivity check, no persistent warnings were found across all three coverage thresholds. Single-threshold warnings at 50% went from 21 to 24.
