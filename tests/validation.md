# LUMEO Sans 1.002 validation

## Compatibility with 1.001

| Test | Scope | Result |
| --- | --- | --- |
| OpenType Sanitizer 9.2.0 | 20 TTF and 20 WOFF2 files | All accepted |
| fontTools | All glyphs in all 40 files | Same coordinates, contour boundaries, components and hint programs |
| HarfBuzz | 380 shaping comparisons against 1.001 | Same glyph IDs, advances and offsets |
| Windows DirectWrite | 1,168,200 isolated glyph cases | Zero RGB mismatches |
| Chrome canvas | 238 TTF versus WOFF2 comparisons | Identical pixel data |

[File checks](validation.csv) · [DirectWrite results](regression-1.002.csv) · [FontBakery findings](fontbakery.csv)

The Windows test compared 1.001 static, 1.002 static, 1.002 variable and 1.001 variable at weights 100 to 900 in steps of 100. Each case covers a Unicode mapping or an otherwise unencoded glyph, one style, one size and one background. The test used 10, 11, 12, 13, 14, 15, 16, 18, 20, 24 and 32 px, natural measuring, grid fitting and RGB ClearType at 50% with gamma 1.8 and enhanced contrast 1.0. Final name and STAT cleanup preserved every rendering table from that test.

HarfBuzz samples cover Cyrillic, Latin, combining marks, fractions, tabular digits and currency. Chrome loaded all 40 fonts and rendered the same mixed-script line at 11, 12.5, 13.33, 14.5, 15.75, 18 and 24 CSS px, including variable weights 325, 425, 475 and 550. These results apply to the tested configurations.

## Known limitations

FontBakery 1.1.0 flagged several issues in the Universal profile. The report groups repeated findings across weights. A failure is a check result, not a count of broken font files.

- Some tall accents and enclosed symbols exceed the Windows ascent or descent. Check labels with tight clipping, especially Vietnamese accents. This patch preserves existing line spacing.
- U+0488 and U+0489 are zero-width enclosing marks classified as bases. Combining-mark positioning merits further testing.
- A few extended Latin letters lack corresponding case forms, including uppercase U+01C4.
- The head table leaves integer PPEM rounding disabled for hinted fonts. Changing it requires a separate fractional-size rendering comparison.
- Underline thickness follows weight in the static family. FontBakery expects a constant value.

The first offline Universal pass covered the candidate TTFs. The final pass repeated checks after name and STAT cleanup, excluding checks matching overlapping_path_segments, contour_count, outline or bezier. The CSV includes findings from the first pass for checks excluded on the final pass. The source drawings were unchanged between these passes.
