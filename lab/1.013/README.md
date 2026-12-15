# Lumeo Sans 1.013

[Light comparison](Light.png) · [Dark comparison](Dark.png)

The Cyrillic capital Ze (U+0417) is wider and more open, with a shorter middle arm. Both the proportional and tabular three have a narrower rounded outline and a longer middle arm. The heavier weights have more clearance between the arm and the terminals. Advance widths and the original 1.012 hint programs are unchanged.

Run `python lab/1.013/build.py` with fontTools from the repository root. Inputs are the five static 1.012 fonts.

All five files passed OTS. DirectWrite at gamma 1.8, RGB ClearType 100% and enhanced contrast 0.5 showed no top-row mismatch between one and three in 700 comparisons of proportional and tabular figures at 35 sizes from 9 to 32 px, five styles and two backgrounds.

For Ze and three, 960 samples per version across 16 sizes, two backgrounds, five styles and three horizontal offsets produced no persistent connectivity warnings at all three coverage thresholds (35%, 50%, 65%). Warnings at the single 50% threshold fell from 19 to 16, including seven newly flagged cases. These checks do not establish recognition accuracy.
