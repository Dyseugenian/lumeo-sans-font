# Lumeo Rise 1.006

This preview explores a raised center joint inspired by Golos Text. The new drawing uses the stems, slant, heights and advance widths of Lumeo Rhythm. It affects Cyrillic U+041C, U+043C and Latin U+004D. Latin lowercase m is unchanged.

Run `python lab/raised-m/build.py` from the repository root with fontTools installed. The script reads the five Rhythm fonts in lab/rhythm. No Golos outlines or files are required.

[Light comparison](Light.png) and [dark comparison](Dark.png) show DirectWrite samples with 50% RGB ClearType. All five files passed OpenType Sanitizer. Across 16 sizes from 9 to 42 px, two backgrounds and three horizontal placements, the three new glyphs received no persistent component or counter warnings in upright styles. Italic had one warning for each uppercase M at the three coverage thresholds. This check does not establish readability.
