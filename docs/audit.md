# Lumeo Sans quality report

## 1.018: full family

Version 1.018 adds 13 static styles and two variable fonts. A build from a folder holding only `sources` and `tools` reproduced all 40 font files and both stylesheets byte for byte on Windows. Regular, Italic, Medium, SemiBold and Bold differ from 1.017 only in their version records, checksums and the gap inside ы, Ы, ӹ and Ӹ.

| Check | Scope | Result |
| --- | --- | --- |
| Static against variable, DirectWrite | 128 characters × 18 styles × 24 integer sizes × three horizontal phases | 165,888 identical masks and origins |
| Static against variable, all glyphs | Every glyph in 18 styles at 9–32 px, phase 0 | 1,271,376 identical pairs |
| DirectWrite alignment | English, Russian and digits, 9–32 px, 18 styles | 165,888 samples passed |
| In-between weights | 22 weights per slope from 101 to 899, phase 0 | Letter heights and baselines aligned, no blank glyphs |
| HarfBuzz | 129,042 word and pair runs | Static and variable shaping match. The five earlier styles are unchanged |
| FreeType | 128 characters × 18 styles × 24 sizes | 55,296 nonblank samples, zero review flags |
| Base drawings | 739 accented letters and lookalikes per style | No differences from the base letter |
| OpenType Sanitizer | TTF and WOFF2 | All 40 files passed |
| Chrome and Firefox on Windows | Static and variable, TTF and WOFF2, two backgrounds | 12,960 matching canvas pairs in each browser |

The Thin and Thin Italic masters include horizontal adjustments of up to 12 font units to preserve both counters of В, в, B and 8. All 27 previously flagged samples passed at the original thresholds. The audit now fails if any of these characters loses a counter at 9–32 px in either style. Hairline strokes can still be lighter than a full pixel. Use Thin for large text.

The gap inside ы, Ы, ӹ and Ӹ was wider than the gap to the next letter in the heavier styles and most italics. The initial adjustment restored the 1.003 gap. In Bold Italic, ExtraBold Italic and Black Italic, the two parts of ы and ӹ then moved closer by another 52, 60 and 68 font units respectively. For upright weights 400 through 900, the two parts of ы and ӹ moved equally toward the center. The resulting gaps are 177, 160, 141, 121, 101 and 81 units on a 2,048-unit em. The audit checks that the gap inside ы is positive and smaller than the gap to х in all nine adjusted styles, compensating for the italic angle where needed. Letter widths are unchanged. At 9 and 10 px the bowl and stem of ы nearly touch at some horizontal positions. The in-between weight check predates this spacing change.

In Thin Italic and ExtraLight Italic, the left stem of ы and ӹ moved by −15 and +3 font units respectively. The right stem, interior gap between the two parts and advance width stayed fixed. FreeType preserved the counter in ы at every integer size from 9 to 32 px in the static files and their named variable instances. DirectWrite matched all 140,400 glyph pairs for these two styles at phase zero. The browser tests now include Выход, нын, ЫНЫ, ӹ and Ӹ.

The variable fonts store every point delta. With inferred deltas, DirectWrite placed straight stems slightly differently from the static fonts. The new weights use automatic hinting, with the reviewed programs for М, 1, 3, % and ‰. The per-size tuning of Regular, Medium, SemiBold, Bold and Italic has no counterpart in them.

FontBakery 1.1.0 Universal checks the static and variable families separately.

| Family | Passes | Warnings | Failures |
| --- | --- | --- | --- |
| 18 static fonts | 1,296 | 90 | 18 |
| Two variable fonts | 185 | 12 | 2 |

Every failure is the same check, once per font. The fonts have ƛ (U+019B) and ɤ (U+0264) without the capitals U+A7DC and U+A7CB that Unicode 16 added. Python 3.14 knows these pairs, while the workflow's Python 3.12 does not. Version 1.017 has the same gap. The static warnings fall into the five categories reviewed below. The variable fonts have four of them, plus the file size of 4.2 MB and the missing avar table. Without avar, the weight axis is linear.

The network-dependent checks were skipped. The local DirectWrite, audit and FontBakery runs used a Windows AppContainer without access to user files or the network. Native CoreText runs only in the macOS workflow and has not been run on 1.018.

## Source migration, 1.015 and 1.016

The migration baseline is the static package at tag `v1.015`. Commit `8a25410` introduces the sources. The subsequent 1.016 correction changes how combining marks attach to letters. A build into an empty output folder reproduced all five desktop fonts, five web fonts and the stylesheet byte for byte on Windows.

### Rendering and layout

| Check | Scope | Result |
| --- | --- | --- |
| DirectWrite before and after migration | 14,769 glyphs across five faces × 24 integer sizes × three horizontal phases | 1,063,368 identical masks and origins |
| DirectWrite after the mark changes | Same matrix against 1.015 | 1,063,368 identical masks and origins |
| DirectWrite alignment | English, Russian and digits, 9–32 px | 46,080 samples passed |
| FreeType | Normal grayscale rendering of the same 128 characters and 24 sizes | 15,360 nonblank samples, no review flags |
| HarfBuzz | 35,845 word and pair runs, including kerning, glyph selection and offsets | No differences in the regression corpus |
| Diffenator2 | 29 Russian and English words × six sizes × five styles | 870 matching renders |
| Mark attachment | 128 bases × three marks × five styles | All 1,920 combinations passed |
| OpenType Sanitizer | TTF and WOFF2 | All ten files passed |
| Chrome and Firefox on Windows | Local web and desktop faces at 9–32 px on two backgrounds | 720 matching canvas pairs in each browser |
| Upright structure | Contour endpoints, on-curve flags and component order across four weights | 2,961 compatible glyph records per master |

The raster comparison uses isolated glyphs. It cannot detect changes in how multiple glyphs are positioned together. The separate shaping test caught 30 previously unpositioned combinations in the initial probe with Ж and н. The correction sets zero advances and mark classes for U+0323, U+20DD and U+20DE, and adds attachment anchors. Existing enclosed Latin ligatures remain available. Check surrounding spacing before using combining enclosures in running text.

For the migration, outlines, hint programs and horizontal metrics matched the baseline byte for byte. The OpenType compiler repacked GPOS and GSUB, so the full TTF checksums differ from the earlier distribution.

### FontBakery Universal

FontBakery 1.1.0 ran 587 checks. The final report contained 380 passes, 16 informational results, 166 skips, 25 warnings and no failures or errors. The initial report contained 35 warnings. The two mark-related categories were resolved across all five faces.

Five categories still need design judgment. Each occurs in all five faces.

| Warning | Review |
| --- | --- |
| Alternate caron | The decomposed Lcaron outline prevents component-based identification. |
| Contour count | Several drawings use different contour constructions from the reference collection. |
| Math symbol widths | Membership and subset signs have wider advances than the common operator width. |
| Overlapping path segments | Some extended Latin shapes have coincident segments. Removing them can invalidate point-indexed instructions. |
| Unreachable glyphs | Unencoded component records remain in the original glyph order. Pruning would change glyph IDs. |

These items remain visible in the audit. No automatic outline simplification or glyph deletion was applied. The [test guide](../tests/README.md) describes coverage and limits. Native CoreText runs in the macOS workflow and was not verified on this Windows host.
