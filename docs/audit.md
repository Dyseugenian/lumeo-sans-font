# Lumeo Sans quality report

## 1.018: full family

Version 1.018 adds 13 static styles and two variable fonts. Before the intermediate weight adjustment, a build from a folder holding only `sources` and `tools` reproduced all 40 font files and both stylesheets byte for byte on Windows. Regular, Italic, Medium, SemiBold and Bold differ from 1.017 only in their version records, checksums, the gap inside ы, Ы, ӹ and Ӹ and upright lowercase в hinting.

| Check | Scope | Result |
| --- | --- | --- |
| Static against variable, DirectWrite | 128 characters × 18 styles × 24 integer sizes × three horizontal phases | 165,888 identical masks and origins |
| Static against variable, all glyphs before the stem and в revisions | Every glyph in 18 styles at 9–32 px, phase 0 | 1,271,376 identical pairs |
| Upright в counter proportions | All integer weights 400–900, 20–32 px, three phases | 19,539 comparisons passed |
| DirectWrite alignment | English, Russian and digits, 9–32 px, 18 styles | 165,888 samples passed |
| Intermediate weights before the Thin revision | 4,992,000 adjacent pairs, phase 0 | No blank glyphs. See coverage changes below |
| HarfBuzz | 129,042 word and pair runs | Static and variable shaping match. The five earlier styles are unchanged |
| FreeType | 128 characters × 18 styles × 24 sizes | 55,296 nonblank samples, zero review flags |
| Base drawings | 739 accented letters and lookalikes per style | No differences from the base letter |
| OpenType Sanitizer | TTF and WOFF2 | All 40 files passed |
| Chrome and Firefox on Windows | Static and variable, TTF and WOFF2, two backgrounds | 17,128 matching canvas pairs in each browser |

The 27 px Bold rendering of в in Свет в мастерской had a larger upper counter. DirectWrite masks at the three tested phases matched from 1.014 through c9e56f3e. The new hint moves the crossbar upward where needed. At phase zero the estimated upper and lower white areas changed from 19.75 and 16.64 to 15.69 and 20.05 square pixels. The weight sweep for в at 20–32 px from 399 through 900 stayed below 5% per step at phase zero.

The original Thin and Thin Italic masters include horizontal adjustments of up to 12 font units to preserve both counters of В, в, B and 8. All 27 previously flagged samples passed at the original thresholds. The audit now fails if any of these characters loses a counter at 9–32 px in either style. Hairline strokes can still be lighter than a full pixel. Use Thin for large text.

The gap inside ы, Ы, ӹ and Ӹ was wider than the gap to the next letter in the heavier styles and most italics. The initial adjustment restored the 1.003 gap. In Bold Italic, ExtraBold Italic and Black Italic, the two parts of ы and ӹ then moved closer by another 52, 60 and 68 font units respectively. For upright weights 400 through 900, the two parts of ы and ӹ moved equally toward the center. The resulting gaps are 177, 160, 141, 121, 101 and 81 units on a 2,048-unit em. The audit checks that the gap inside ы is positive and smaller than the gap to х in all nine adjusted styles, compensating for the italic angle where needed. Letter widths are unchanged. At 9 and 10 px the bowl and stem of ы nearly touch at some horizontal positions.

Before raising the Thin floor, in Thin Italic and ExtraLight Italic, the left stem of ы and ӹ moved by −15 and +3 font units respectively. The right stem, interior gap between the two parts and advance width stayed fixed. FreeType preserved the counter in ы at every integer size from 9 to 32 px in the static files and their named variable instances. DirectWrite matched all 140,400 glyph pairs for these two styles at phase zero. The browser tests now include Выход, нын, ЫНЫ, ӹ and Ӹ.

The variable fonts store every point delta. With inferred deltas, DirectWrite placed straight stems slightly differently from the static fonts. The new weights use automatic hinting, with the reviewed programs for М, 1, 3, % and ‰. At named weights the variable fonts retain the corresponding static hints.

### Intermediate weights in DirectWrite

Before the 9 px stem correction, the Windows sweep compared every adjacent integer weight from 100 to 900 in both slopes at 9–32 px. It covered English and Russian letters in both cases, digits, % and ‰ at horizontal phase zero. Each step measures the percentage change in the sum of DirectWrite subpixel coverage values relative to the lighter weight, before gamma correction. This measures ink coverage. Perceived contrast also depends on the display and renderer.

| Steps | Pairs | Changes over 5% before → after | Decreases over 5% before → after |
| --- | ---: | ---: | ---: |
| Across the whole axis | 4,992,000 | 21,980 → 20,016 | 517 → 242 |
| From 400 through 900 | 3,120,000 | 2,098 → 1,591 | 40 → 2 |
| At the eight previous hint switches, 149 → 150 through 849 → 850 | 49,920 | 1,329 → 354 | 264 → 27 |

The last two rows are subsets of the first. The baseline is the variable build at fab19cdb. The [calibration](build.md#intermediate-weight-hints) selects interpolated vertical hints by character, slope, size and weight interval. The final sweep matched the selected coverage throughout. The new instructions increase the combined WOFF2 size from 1.85 to 2.70 MB.

A follow-up sweep compared the upright 9 px stems against f8d74556 at every integer weight from 400 through 900 and three horizontal phases. Coverage changes at 418 → 419 for ы fell from −5.69% to +0.14%. At 531 → 532 for ф they went from −5.37% to −0.17%. The preceding increases at 415 → 416 and 513 → 514 also fell below 5%. Neither letter had a decrease exceeding 5% in this range. Four increases still exceeded 5% in that build.

The next adjustment spread the right edge transitions over two or three weights. Compared with 3ccaa59a, the increase at 510 → 511 for ы went from 5.63% to 2.58% and at 583 → 584 from 5.29% to 1.69%. For ф the increase at 418 → 419 went from 6.86% to 2.00% and at 591 → 592 from 5.24% to 1.47%. All 3,000 adjacent pairs for these two upright letters at 9 px across weights 400–900 and three horizontal phases stayed below 5% in absolute value. The largest change was 4.64%.

Thin strokes remain sensitive to rounding. Before the Thin revision, 284 of the 354 changes over 5% at the old switches occurred at 149 → 150. In particular, upright I at 10 px gained 32.52% coverage there. The regression test records the full switch counts and enforces the 5% limit on seven midpoint cases and every integer step at phase zero for upright ы and ф at 9 px from weight 400 to 900. Browser comparisons check format parity, not the smoothness of every step.

### Thin weight floor

Thin and Thin Italic now start 38% of the way from the original light sources to ExtraLight. Small outline adjustments keep counters open at 10 and 11 px. Weight 100 remains selectable. Glyph IDs stayed the same in the shaping corpus, but changes to advances and kerning may affect line breaks.

At 64 px, upright Thin gained 36% in total DirectWrite coverage across English and Russian letters and digits, reaching 72% of ExtraLight. For ЫШНПЦышнпц the mean spread between vertical stems fell from 9.58% to 0.10% upright and from 2.51% to 1.12% in italics. At horizontal phase zero we measured each glyph one fifth of the way down its raster and divided the difference between the widest and narrowest strokes by their mean. This measurement covers straight stems at display size. Curves and other rasterizers may behave differently.

Before the diagonal revision we compared 624,000 adjacent weight pairs against commit 48bd1c92 from weight 100 to 200 across both slopes, 130 characters and sizes 9–32 px at phase zero. Absolute coverage changes above 5% fell from 11,352 to 5,676. Decreases above 5% fell from 149 to 83. At 149 → 150, 243 changes above 5% remain. Across all eight midpoints there are 313, including 13 decreases. The seven targeted regression cases passed.

### Diagonal fitting in Thin and Thin Italic

We kept the fitted baseline and top, then interpolated interior point heights from the outline. N uses this rule from 16 px, K and Cyrillic Ж К ж к from 18 px, and A Z z and Cyrillic А from 33 px. Below those sizes the previous instructions preserve the small-size fit. The variable fonts blend these corrections toward ExtraLight through 96 px.

DirectWrite measurements use the middle third of N, projecting row coverage onto the normal to the fitted diagonal. At weight 100, upright N measured 1.422, 0.578 and 2.382 equivalent pixels at 25, 32 and 64 px in ac5173bc. The revised values were 0.785, 0.971 and 1.974. Across 16–96 px and three horizontal phases the largest deviation from the design width was under 3.4% upright and 5.4% italic.

For these ten characters across both slopes, 413 of 48,000 adjacent weight pairs from 100 to 200 changed total coverage by over 5% at 9–32 px, down from 416. Eight decreases remained. For the 149 to 150 transition at 33–96 px, changes over 5% fell from 50 to 14 out of 1,280 pairs. All 14 were increases. These coverage counts use horizontal phase zero.

### Earlier FontBakery results

The previous FontBakery 1.1.0 Universal run checked the static and variable families separately before the intermediate weight adjustment.

| Family | Passes | Warnings | Failures |
| --- | --- | --- | --- |
| 18 static fonts | 1,296 | 90 | 18 |
| Two variable fonts | 185 | 12 | 2 |

Every failure is the same check, once per font. The fonts have ƛ (U+019B) and ɤ (U+0264) without the capitals U+A7DC and U+A7CB that Unicode 16 added. Python 3.14 knows these pairs, while the workflow's Python 3.12 does not. Version 1.017 has the same gap. The static warnings fall into the five categories reviewed below. The variable fonts have four of them, plus the then-current file size of 4.2 MB and the missing avar table. Without avar, the weight axis is linear.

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
