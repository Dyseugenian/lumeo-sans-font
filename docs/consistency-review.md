# Consistency review

Baseline commit `e953ee42`. All comparisons use matching sizes, styles
and rendering modes. The counts below refer to tested samples, including
repeated characters in different settings.

## Results

| Regression group | Samples | Before failing | After failing |
| --- | ---: | ---: | ---: |
| Flat ends in letter–digit pairs and ww | 192 | 114 | 0 |
| Slanted or overhanging pairs | 128 | 46 | 0 |
| Italic ы gap transitions | 5 | 2 | 0 |
| Currency-bar clearance | 1,536 | 355 | 0 |
| Flat ascender alignment | 768 | 541 | 0 |
| Italic е and ё body alignment | 176 | 122 | 0 |
| Contextual math forms | 512 | 384 | 0 |
| Operator axis at 16–17 px | 64 | 15 | 0 |
| Open terminals in 6 and 9 | 128 | 30 | 0 |
| Cap and digit height progression | 96 | 96 | 0 |
| **Total** | **3,605** | **1,705** | **0** |

See [test instructions](../tests/README.md#consistency-across-sizes-and-contexts)
and [the build rules](../tools/consistency.py). The numeric alternate checks
test OpenType selection in context. The separate operator-axis checks
measure the fitted bars themselves.

## What changed

Pair adjustments target Г7, T7, Т7, A1, А1, ww, backslash followed by j,
underscore followed by Latin y or Cyrillic у, and opening parenthesis
followed by j. The Black w advance also increases by 8 units on the
2,048-unit em to clear the adjacent w without kerning. The italic ы
gap from 600 to 700 contracts by about 29 units, previously 63. The
change is shared by its two parts and the related accented forms.

The cap and digit grid moves one row at 10, 17 and 25 px. Accented and
other encoded capitals follow the same change. At 16, 17 and
18 px the fitted height of Regular О now progresses through 11, 12 and
13 rows. The old sequence was 11, 11 and 13. At 10 px a direct fit of
selected crossbars and curves to the design reduces weight instability.
In the RGB midpoint sample, capitals and digits at 10 px had seven
adjacent-weight coverage changes above 5% before and zero afterward.

The currency signs now reserve a gap between strokes. The tops of b, d,
h, k and l follow a single schedule. At 22–32 px italic е and ё share
the same fitted body. Text operators use a common center at 16–17 px.
The additional forms of ≡, ∼, ≪ and ≫ follow the case and numeric context
of the existing math signs without changing Unicode coverage.

## Smoothing and limitations

A focused DirectWrite check tested the ten pairs at 9–32 px, three
horizontal positions, 18 static styles and two antialiasing modes.
Shared pixels at half coverage or higher fell from 3,798 to zero across
25,920 placements. Some neighboring edges still abut at small sizes.
In the 22–23 px Black numeral check, a path through the narrowest opening
of 6 and 9 stayed below half coverage at every sampled horizontal position
in both slopes and both antialiasing modes.

Rendering changes are intentional. In a phase-zero comparison of 192 core
characters at 9–32 px, the only samples that went from partial coverage
to exclusively solid pixels were five grayscale lowercase l rectangles.
Both fractional positions still had partial edge coverage. This is a
pixel-aligned vertical stem. Raw masks exclude monitor gamma, and passing
these checks does not guarantee the same appearance in every application.

## Remaining risks

The full DirectWrite shape diagnostic produced 10,311 advisory flags
across 245,760 samples, compared with 10,301 in the baseline. Of the
changed samples, 22 stopped triggering the screen and 32 started triggering
it. Most new flags occurred at 10 px, especially in thin italic diagonals
and Ы. At 9–12 px some single-bit italic currency signs also have a stray
pixel between the newly separated bars. These are reasons to review the
result at its intended size, not counts of unique defective characters.

The number of numeric operator steps above 5% at phase zero fell from
1,522 to 1,503 of 112,000. The worst step remains grayscale ÷ at 10 px
between 649 and 650, increasing from 47.49% to 48.20%. The dedicated
+ and ≠ sweep remained within 5% throughout its tested range.

Local release checks covered Windows DirectWrite, pinned FreeType and
isolated Chrome and Firefox profiles. The universal FontBakery profiles
reported no failures and 72 static plus 8 variable warnings outside the
targeted core checks. Native Linux and macOS jobs require separate
verification on their platforms.
