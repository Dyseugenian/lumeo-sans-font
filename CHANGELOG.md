# Changelog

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
- Added [validation results and known limitations](tests/validation.md).

## 1.001

- Updated the base to the official Inter v4.1 distribution.
- Added the som sign and two musical notes.
- Added the [full glyph comparison](tests/glyphs.csv).

## 1.000

- Initial LUMEO Sans package based on the Google Fonts distribution of Inter.
