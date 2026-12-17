# Changelog

## 1.018

- Centered the colon in times and uppercase text, including tabular and square-dot variants.

- Raised the Thin and Thin Italic weight floor for more even strokes at display sizes. Variable weights below 200 follow the new endpoints. Thin spacing and line breaks may change.
- Corrected uneven diagonals in Thin and Thin Italic, including N, A, K, Z, z, А, Ж, К, ж and к. The variable fonts interpolate these corrections through 96 px.
- Updated the offline specimen with equal Latin and Cyrillic panels, script swapping, a character map and a Thin preset.

- Rebalanced upright lowercase Cyrillic в in headings at 20–32 px for weights 400–900. The upper opening stays smaller than the lower one in DirectWrite.

- Added Thin, ExtraLight, Light, ExtraBold and Black, and italics for every weight. The family now has 18 static styles.
- Added two variable fonts, Variable Regular and Variable Italic, with weights from 100 to 900. At the nine named weights they render exactly like the static fonts in DirectWrite at 9–32 px.
- Smoothed variable weight transitions for English and Russian letters, digits, % and ‰ at 9–32 px. Named weights retain their original hints.
- Smoothed both increases and decreases in stroke weight for upright ы and ф at 9 px across weights 400–900 in DirectWrite.
- Carried the Cyrillic, М, 1, 3, % and ‰ drawings and the mark positioning of the current family into the new weights.
- Closed the wide gap inside ы, Ы, ӹ and Ӹ in all styles. Letter widths are unchanged.
- Adjusted the left stem of ы and ӹ in Thin Italic and ExtraLight Italic to keep the counter visible at small sizes.
- Tightened the gap in ы and ӹ in upright weights 400–900 and italics 700–900 so the stem stays closer to the bowl than to х in Выход.
- Refined the curves and stems of В, в, B and 8 in Thin and Thin Italic, including related accented forms and the tabular eight.
- Made no other changes to the drawings and spacing of Regular, Italic, Medium, SemiBold and Bold.
- Release packages now contain 20 desktop fonts, 20 web fonts or all 40. Packaging stops if a style, version or axis range is wrong.
- Extended the grid, shaping, browser and macOS checks to the whole family and added a comparison between static and variable fonts.

## 1.017

- Repaired the distorted bowl and right dot of italic ё and lowered its dots to the height used in the upright styles.
- Carried the current M, м, З, Э, э, Ы, ы and ж drawings into Ḿ, Ṁ, Ṃ, Ӎ, ӎ, Ӟ, Ҙ, Ӭ, ӭ, Ӹ, ӹ, ӂ, ӝ and җ, the lookalikes Μ, Ϻ and ᴍ, and their square punctuation alternates in all five styles.
- Added an audit that compares accented letters and lookalikes with their base drawing.

## 1.016

- Set zero advance for the combining dot below, enclosing circle and enclosing square. Added fallback positioning for combining marks and enabled mark attachment for Cyrillic and Greek.
- Added five editable quadratic UFO masters, a weight designspace and OpenType table sources. The desktop and web files now build independently of prior binaries.
- Added shaping, raster, browser and source checks.

## 1.015

- Aligned Cyrillic lowercase в in Bold with н at 10 ppem. The grid test checks their alignment across all five styles.

## 1.014

- Aligned Cyrillic м, М and Latin M with the shared baseline and letter heights.
- Incorporated the Cyrillic spacing, В, Э, э, З, digit 1 and 3, percent and per mille refinements from the development builds.
- Packaged Regular, Medium, SemiBold, Bold and Italic for desktop and web. The earlier full family is preserved at tag `v1.003`.
- Kept the family name Lumeo Sans across updates.

## 1.003

- Added 12 case counterparts from existing LUMEO shapes across all weights and both styles.
- Classified U+0488 and U+0489 as enclosing marks in GDEF, preserving zero advance.
- Extended Windows clipping bounds to 2306 above and 706 below the baseline while retaining the typographic and hhea line metrics.
- Enabled integer PPEM for internal TrueType scaler calculations. Fractional pixel sizes can render differently.
- Standardized underline thickness at 145 font units, the previous Regular value, across static and variable styles.

## 1.002

- Restored the names of all nine weights in both variable fonts, including italic style labels.
- Added weight and italic style records to the STAT table across the family.
- Updated project attribution, version strings and links while retaining Inter credits and the OFL notice.
- Corrected misplaced OVERLAP_SIMPLE flags in TrueType glyphs. Outlines, advance widths, kerning and hint programs are unchanged.
- Added validation results and known limitations.

## 1.001

- Updated the base to the official Inter v4.1 distribution.
- Added the som sign and two musical notes.
- Added the full glyph comparison.

## 1.000

- Initial LUMEO Sans package based on the Google Fonts distribution of Inter.
