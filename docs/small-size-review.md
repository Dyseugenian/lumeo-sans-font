# Small-size review of Lumeo Sans

This review compares the local build with commit `57fa7511`. It covers
English, Russian, digits, ASCII punctuation and 32 frequently used symbols.
The [procedure and research references](../tests/README.md#small-size-legibility-review)
describe how to repeat the checks. Results below are for Windows DirectWrite
on the review workstation.

## Reading guidance

For continuous reading, start with Regular at 14–16 px and compare 400 and
500 on the actual screen. For compact labels, try 12–13 px first. At
9–10 px, examine ы, Ы, Ё and dense symbols in context. At 9 px the right
stem of ы can merge visually with its bowl. At 11–18 px the grayscale
screen raised no letter or digit flags for upright Regular at any of the
three tested horizontal origins. This does not establish a minimum size
for human readers. Viewing distance, scaling and contrast matter.

At an actual pixel density of 108.8 ppi, a 14 px em and a nominal x-height
of 1084/2048 em give roughly 1.73 mm of x-height before grid fitting. At
60 cm this subtends about 0.165 degrees. A 17 px em reaches about 0.20
degrees. For longer reading at that distance it is worth comparing 16–18 px
in the [bilingual specimen](../examples/index.html#reading).

## Changes and controls

The final pass in [small_sizes.py](../tools/small_sizes.py) runs after the
variable hint programs are assembled. It applies the same rules to static
and variable exports. It opens the terminals of 6 and 9 at 9–18 px and
separates the strokes of ÷, ≈, ≤ and ≥ at 9–24 px. The monochrome branch
addresses ambiguous I/l, и/н, й, parentheses, brackets, 3, heavy digits,
curly double quotes and the rings in % and ‰. At 9 px the per-mille slash
can still touch the middle ring.

The 20 TTFs retained all 58,380 glyph coordinate records, advances, layout
tables and variable deltas. Across 226,560 matched grayscale and RGB letter
samples at 9–18 px, all masks and origins were identical. Pixel changes
in these modes were confined to 6, 9, ÷, ≈, ≤ and ≥ in the core sample.
Monochrome changes were intentional.

## Results

The full run covers 18 static faces and 14 intermediate variable instances.
The pair sweep also checks every integer weight from 200 through 900.
Counts are samples, so a single issue can appear in several rows, styles
or phases.

| Test | Samples | Before | After |
| --- | ---: | ---: | ---: |
| Identical monochrome silhouettes in selected pairs | 14,812 | 476 | 0 |
| Heavy 6 or 9 with incorrect monochrome structure at 9 px, including tabular | 808 | 765 | 0 |
| Unresolved dot and bar separation in four ÷ forms, grayscale and RGB | 7,680 | 2,425 | 0 |
| Selected Regular monochrome shapes | 110 | 24 | 0 |
| Grayscale shape review flags | 184,320 | 6,009 | 5,399 |
| Monochrome shape review flags | 61,440 | 5,589 | 4,919 |

The last two rows are diagnostic. All 1,280 removed flags were improvements
under the stated shape criterion and no previously unflagged sample was
newly flagged. Grayscale flags for ÷, ≈, ≤ and ≥ fell from 470 to zero.
For 6 and 9 they fell from 180 to 40. The most frequent remaining grayscale
flags are ®, ©, «, », № and @. Among letters, review ы, Ы and б first.
The test can count a diagonal touch as a join or a single white pixel as
a second opening. Inspect the masks before changing the design.

The 165,888 grid checks, 1,261,008 static-to-variable glyph comparisons,
55,296 FreeType samples, 3,883,650 shaped pair placements, and 22,712
canvas comparisons per browser passed. The four targeted FontBakery checks
reported zero affected core characters. These results cover the specified
test conditions only.

## Variable weight tradeoff

A separate diagnostic measured the absolute change in total mask coverage
relative to the preceding integer weight. It used the four numeric forms
below, weights 200–900, both slopes, 9–18 px, phase zero, grayscale and RGB.
Each row has 28,000 transitions. The 5% threshold is for review.

| Numeric sign | Steps above 5% before | After | Largest before | After |
| --- | ---: | ---: | ---: | ---: |
| ÷ | 516 | 733 | 49.06% | 47.49% |
| ≈ | 255 | 278 | 28.58% | 27.80% |
| ≤ | 243 | 260 | 21.77% | 21.75% |
| ≥ | 238 | 251 | 19.59% | 19.57% |

The new fit prioritizes separated strokes at fixed sizes. The incidence
of steps above 5% increased from 1,252 to 1,522 out of 112,000, despite
slightly smaller peak changes. The largest residual step is upright ÷ at
10 px in grayscale from 649 to 650. Avoid animating these operators through
small weight increments without inspecting them. A trial interpolating
all four fitted outlines increased the number of steps on the 9, 10, 12
and 14 px subset and was discarded. The separate + and ≠ regression sweep
remained within its 5% limit.

## Follow-up on renderer stability

This follow-up uses commit `968688e9` as its baseline. The comparison is
between a static face and the corresponding variable instance within each
build. It is separate from the adjacent-weight test above.

A half-unit rounding difference at a negative Y coordinate changed the grid
fit in a few native FreeType sizes. For example, at 10 px the opening
parenthesis in ExtraLight started one row lower than the closing one. The
corrected pair shares a top row. The other issue was a stale SemiBold left
bearing on the ellipsis, colon and middle dot. Letting those components
inherit the period's actual bounds preserves the advance width.

| Native FreeType metric | Before | After |
| --- | ---: | ---: |
| Static / variable comparisons across 65 requested sizes | 224,640 | 224,640 |
| Nonidentical pixel masks or origins | 7,809 | 7,707 |
| Normalized differences above 5% | 98 | 0 |
| Largest normalized difference | 91.53% | 4.61% |

The old peak was an ExtraLight Italic @ shifted vertically by one pixel at
31 px, also inherited by Thin Italic. The residual peak is Black Italic ÷
at a 26.25 px request. These percentages measure differences in ink
position and intensity. They are not estimates of reading accuracy.

On the Windows workstation, all 14,256 counter checks and 33,080 canvas
comparisons per browser passed. A separate DirectWrite review covered
37,884 mask comparisons over the changed static faces, including gray, RGB
and monochrome. Only the SemiBold ellipsis changed from the previous build.
All matched their corresponding variable instances.

The [scale matrix](../tests/README.md#scale-and-renderer-coverage) also runs
in the Linux workflow. Native macOS coverage uses CoreText. Those hosted
checks need their own results before a release. A successful matrix cannot
guarantee readability on every display, text stack or rendering setting.

## Thin Italic and small operators

This follow-up compares the same DirectWrite settings against `3b9fe266`.
The [detail hints](../tools/tiny_hints.py) adjust the raster fit after the
main height correction. They leave outlines, advances, kerning and variable
deltas intact. For variable letters, each correction tapers to zero over
one weight interval. Monochrome terminal corrections run separately.

| Comparison | Before | After |
| --- | ---: | ---: |
| Failed samples among 307 reviewed contour checks | 68 | 0 |
| Thin Italic grayscale review flags at 10 px | 41 | 32 |
| Shape flags across 245,760 diagnostic samples | 10,311 | 10,242 |
| Numeric ÷ ink change from 649 to 650, upright grayscale at 10 px | 48.20% | 0.00% |
| Numeric ÷ steps over 5% at 10 and 17 px | 147 | 53 |
| Numeric ≈ steps over 5% at 10 and 17 px | 54 | 0 |

The broad scan removed 69 flags and added none. This includes all 32
flags introduced between `e953ee42` and `3b9fe266`. Each flag refers to a
particular face, size, rendering mode, horizontal position and character.
The 10 px Thin Italic screen still flags Ю, и, м, ф and ы at some positions.
At this size, a single threshold can merge a pair of diagonals or split
a thin line. Inspect those samples in text before changing outlines.

Each operator row for 10 and 17 px covers 5,600 adjacent-weight comparisons
at phase zero across both slopes and both antialiasing modes. Text ÷ keeps
a lighter bar than the numeric alternate in thin styles at 10 px. The
largest remaining step in the wider 9–18 px scan is 40.4% for upright
numeric ÷ in RGB from weight 590 to 591 at 9 px.

## Follow-up on 10 px Thin Italic and 9 px operators

The baseline for this comparison is `58fa6eff`. In Thin Italic at 10 px,
the left connection in Ю, diagonal joins in и and м, center stem of ф
and gap in ы depend on the horizontal origin. The fitted point shifts
taper off between weights 200 and 300. A separate monochrome correction
keeps the stem in ф continuous and the two parts of ы apart.

The [9 px fit](../tools/nine_operators.py) positions the division dots,
waves and comparison signs independently of the nearest master. It
staggers the upper and lower bar edges to avoid a whole row of pixels
changing coverage together. Extra clearance in the lighter weights keeps
the waves of ≈ visible. In thin text the bars of ≤ and ≥ gain coverage,
bringing them closer to the numeric forms. The numeric composites retain their own
horizontal offsets. Other sizes use the existing operator programs.

| DirectWrite check | Before | After |
| --- | ---: | ---: |
| Shape flags for Ю и м ф ы in Thin Italic at 10 px | 9 | 0 |
| 9 px ÷ steps above 5% | 528 | 0 |
| 9 px ≈ steps above 5% | 93 | 0 |
| 9 px ≤ steps above 5% | 297 | 0 |
| 9 px ≥ steps above 5% | 300 | 0 |
| Largest 9 px step across these forms | 40.40% | 4.95% |

The 134,400 operator comparisons include four forms per sign, both
slopes, three horizontal positions, grayscale and RGB. Each comparison
uses the previous integer weight as its denominator. A change in total
coverage does not measure how ink moves within a glyph. Inspect paired
rasters as well. Other sizes and other symbols may still have large steps.

## Combined consistency pass

The comparison below uses the committed `230b7596` files as the baseline.
The earlier 9 px operator test covered a single size. Tests at other sizes
checked fewer forms and reported large changes without failing the build.
The [expanded checks](../tests/README.md#small-size-legibility-review)
now run in the standard Windows workflow.

| DirectWrite measurement | Comparisons | Before | After |
| --- | ---: | ---: | ---: |
| Operator steps over 5% at 9–18 px | 1,344,000 | 13,286 | 0 |
| Largest operator step at 9–18 px | 1,344,000 | 58.27% | 4.95% |
| Letter, digit, percent and per mille steps over 5% | 172,160 | 129 | 0 |
| Steps over 5% around corrected letter and digit weights | 1,920 | 471 | 0 |
| Individual samples flagged for shape review | 245,760 | 10,220 | 10,219 |

The letter samples overlap. The local check covers entry into a corrected
range, the interval itself and the return to the original fit. The broader
letter run samples transitions and selected whole-axis probes at 9–32 px.
Only the four operators ÷, ≈, ≤ and ≥ get the exhaustive 9–18 px sweep
across all four forms and three horizontal positions in both smoothing modes.

The new fit keeps the 9 px result and uses interpolated contours at
10–18 px. The largest old step was italic text ÷ at 14 px, from weight
232 to 233 in grayscale. The increase fell from 58.27% to 3.01%.
In an independent comparison, 69,120 operator masks outside the revised
sizes or in monochrome were identical. All changed antialiased samples
retained partial coverage. The 20 desktop files retained all 58,460
glyph coordinate records and all advance widths.

No new shape flags appeared. One earlier flag cleared for upright ы at
weight 250 and 12 px. The remaining review samples include 5,322 grayscale
and 4,897 monochrome cases. They measure whether a threshold recovers a
specific set of openings and connected regions. They need visual review
before any further contour work. This run measures Windows rendering on
the review workstation. It cannot establish universal readability.
