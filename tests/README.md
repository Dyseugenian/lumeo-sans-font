# DirectWrite pixel grid

Run `python tests/check.py` on Windows. For the raster test alone use `python tests/grid.py`. It loads the local TTFs directly, so installed versions and monitor settings do not affect the comparison. The other package checks also run on Linux and macOS.

The test uses DirectWrite Natural Symmetric at one pixel per DIP. It measures raw RGB coverage before gamma correction. A row counts as visible when at least one subpixel reaches 32/255 coverage. All 128 English and Russian letters and ASCII digits are checked across 18 static faces, integer sizes from 9 through 32 px and horizontal origins at 0, 1/3 and 2/3 pixel.

Each entry in [grid.txt](grid.txt) records the height above the baseline and depth below it. The new Thin and Thin Italic endpoints have reviewed bounds for accents, dots, tails, Ф, f and t. The rest of the reference comes from 1.015, with italic ё updated in 1.017 after its outline was repaired. The 13 faces added in 1.018 were reviewed against the same rules before their entries were recorded. Descenders, accents and optical overshoot have individual bounds. A positive depth of 1 means ink extends one pixel below the baseline.

- Any departure from the expected edges, including the reviewed adjustments below, fails the check.
- The left and right halves of м М M Н н H П п И и must also line up.
- The three M forms must sit on the baseline and reach the height of н, Н or H. The top of 3 must align with 1.
- Lowercase Cyrillic в must align with н and sit on the baseline in all styles. In 1.014, Bold в at 10 px measured 5/0 instead of 6/0.
- At 16–18 px the round dot of i fits one visible row lower from Light through Black. Thin and ExtraLight retain their original bounds. The stability check requires at least one pixel of clearance above the stem and checks the dot against the top of l in Regular and Italic.

The test detects vertical alignment changes. It does not evaluate interior strokes, kerning, color contrast or other rasterizers. A different DirectWrite version can produce a different edge. Inspect failures before updating expectations.

## Small characters at 9–18 px

`python tests/small_consistency.py` checks nine accent pairs at 9 px and
the shared Å and Å forms at 9–18 px. It samples both slopes every 50
weight units in grayscale and RGB at three origins and in monochrome.
It also checks the structure of @, ©, ® and ™ at 16–18 px, the two
9 px timestamp dots, small raised and lowered eights, the one-bit fraction
⅛, the space between the bars in ₴, repeated stems
and selected adjacent weight steps. In FreeType it loads the case braces
and enclosed forms with strict instruction validation and compares the
origins of four Roman numerals in the static and variable fonts.

## Two-digit numbers at 9 px

`python tests/digit_pairs.py` shapes 00 through 99 with proportional and tabular figures in both slopes. The Windows suite runs it at 21 weights, three horizontal origins and two antialiasing modes. It measures the lightest pixel near the boundary between digits on each row, following the italic slant. RGB samples use the channel mean before display gamma. A minimum of 150/255 or darker across the gap flags a possible join. The baseline of 12 must stay below 128/255. A separate check measures the foot of proportional 1 at Regular.

At 9–18 px the same test checks both forms of 1 for a continuous silhouette with no enclosed counter. It compares the monochrome silhouette with capital I and lowercase l and checks grayscale and averaged RGB at three origins. The outline audit checks the direction of the angled tip and compares the two foot extensions at the same height, including in italic.

Review flagged runs at native size, including adjacent weights and positions. The thresholds screen for crowding and do not measure human readability. The 9 ppem adjustments in `sources/hinting/digits-9.json` specify contour ends, groups of horizontal point indices and shifts in 1/64 px for weights 300, 400, 500, 600 and 700. Heavier weights share the Bold correction.

## Static and variable fonts

Static comparisons use the text setting (`opsz=16`). The browser canvas pins that coordinate for parity, and the specimen tests automatic and manual sizing separately. [optical_spacing.py](optical_spacing.py) runs in the family checks. It checks the small-size plateau, progressive tightening of mixed-script and numeric strings, stable tabular columns, and agreement between HarfBuzz and FreeType advances in both slopes.

At each named weight it also checks the unhinted outlines of I, e, е, ё, в, з, g, 4, 6, 9, the tabular figures and ₽. Optical sizes 16 and 18 must match the static text outlines. At 32 the display adjustments must reach 75% strength, and at 48 they must match the fixed display export. Accents must stay fixed. The tests also check left bearings in Roman numerals that begin with I.

The same checks shape 15 accented pairs, 18 display pairs and 12 controls with HarfBuzz. They isolate kerning from letter advances, compare text and fixed display exports with both variable slopes, and check representative absolute values including Light italic ff.

The 39 numeric pairs are checked in proportional and tabular mode. The tests verify the total width of 1:1, the tabular dash substitutions and both facing braces with and without space beside their digits. All tabular advances must stay fixed. The seven text-only letter corrections must taper to zero at display size, with rn as a control. The DirectWrite symbol checks include the tabular brace and dash masks.

`python tests/instances.py` renders all 128 characters in each static face and in the same weight of the variable font. The DirectWrite masks and origins must be identical at 9–32 px and all three horizontal phases. This covers alignment, stroke weight, counters and antialiasing at once. `tests/check.py` runs it automatically. Add `--all-glyphs` to compare the whole glyph set at phase 0.

On Windows, `tests/check.py` runs `tests/ve_counters.py` to compare the two openings of Cyrillic в in DirectWrite. It checks both slopes at every integer weight from 100 to 900, at 16–40 and 48 px, and at three horizontal positions. It rejects a closed counter or an upper counter as large as the lower one. This includes the 17 px inversion at weight 450. The same area comparison covers upright B, В and 8 at 14–19 px for each integer weight from 200 through 900. Browser tests include Свет в мастерской and At 06:45.

`tests/weight_steps.py` checks adjacent weights of в from 200 to 900 at 16–32 px in grayscale and RGB. `tests/optical_spacing.py` checks the display outline of в, the spacing of ят in заняться, and the neighboring ть and final я. The kerning check covers static styles, the text plateau and the transition to display spacing.

The Thin test compares the upright and italic static rasters with weight 100 at 32, 48, 56, 64, 72, 80 and 96 px. It checks the density gap to ExtraLight and compares straight stems in HЫШНПЦышнпц at 64 px. The 1.5 px minimum and 5% spread apply to these measured strokes at this size.

`python tests/thin.py` measures the N diagonal perpendicular to its fitted centre line at 16 through 96 px, in both slopes and all three horizontal phases. Its width must stay within 10% of the outline at weight 100 and change by at most 5% from 149 to 150.

Run `python tests/weight_steps.py` on Windows to measure summed DirectWrite coverage between adjacent weights. The report in `build/weight-steps.csv` covers eight midpoints and both sides of named weights for English, Russian, digits, % and ‰ at 9–32 px. A separate sample follows fourteen character and size combinations across the entire integer axis. These samples overlap. All 172,160 sampled comparisons reject blank glyphs and jumps above 5%. The test also reads the reviewed variable adjustments from [letter-steps.json](../sources/hinting/letter-steps.json) and checks every step into, through and out of each adjusted interval. Those local checks cover three horizontal origins in grayscale and RGB. The main midpoint and master samples use RGB at phase zero.

The same command checks the final text fits on whole, quarter and sixteenth
weight grids, even when the source only has integer keys. It combines
[fixed regression windows](fractional-weights.json) and the active intervals
in both text fitting files. Each interval includes its entry and exit.
Both slopes use grayscale and RGB at three horizontal origins. Both forms
of 4 are sampled. A blank glyph or an absolute coverage change over 5%
fails the check. For i, l and Ц the horizontal center of ink must also
move no more than 0.15 px per step. Inspect words such as *Illinois*,
*linux-like*, *ЦИФРА* and *БИЛЕТ* and the time *14:44* at native size.
A whole-weight comparison can miss a dip and recovery between its endpoints.

The [reading windows](reading-weights.json) cover the dollar sign, both forms of 1 and 4, upright
f, i and l, and the prose, numeric and tabular en and em dashes. The test follows
each [reading fit](../sources/hinting/reading-steps.json) from the preceding
weight through the first weight after it ends. At all three horizontal
origins in the specified rendering mode, compare whole, quarter and
sixteenth steps. Reject blank masks, coverage changes above 5% and movement
of the ink center above 0.15 px. Measure horizontal movement for i and l,
both axes for each form of 1 and the dollar sign, and vertical movement
elsewhere. Require a
clear row under the dot of i. For 1, check that ink runs continuously
through the stem and that the top and foot extend beyond the middle
stroke. Each interval for 1 also checks *11:11* and *1 111,11* with the
corresponding figure style.
Exclude two pixels at either end of an en dash and three for an em dash.
Limit the difference in ink between the thickest and thinnest interior
columns to 0.30 solid pixels. The same coverage and
position checks run on shaped strings, including *14:44*, *office*, *file*,
*Illinois*, *4–9*, *0—6* and *Да — нет*. Check dollar prices and numeric en dash
ranges with proportional and tabular figures. At 10 px in grayscale,
require a continuous dollar stem extending above and below the curves.
The 21 px checks include *11–14* and the neighboring transition in *44–49*.
Review the strings at native size as well.

The figure sweep checks proportional and tabular 4 at 16–32 px from weight
350, both forms of 9 at 24–32 px from weight 200, and ₽ at 18–32 px from
weight 600. Both slopes use three origins in grayscale and RGB. Each
interval in a fractional profile is also checked at quarter-weight steps.
The opening and stem measurements in `stability.py` guard against losing
the triangle of 4, the lower stem or bowl of ₽, or the inner turns of 6 and 9.
`digit_pairs.py` checks that the raised italic tabular 4 stays separate
from the preceding digit in 04, 44, 64, 84 and 94 at weights 800, 850 and 900.

The sweep also covers Q at 16–32 and 40 px from weight 449, ¥ at 16–24 px
from 499 and Ц at 18 px from 290 through 501. Upright Щ at 16 px and Ч
at 18 px run from 390 and 399 respectively through 601. `stability.py`
checks the inner and outer ends of Q, the two bars and lower stem of ¥,
the bases and tails of Ц and Щ, and the stem below the bowl of Ч.
`optical_spacing.py` checks tt, ft, ЩА and italic ЩД through the text
plateau and the return to the existing display spacing at optical size 32.

The same weight sweep covers g at 16–32 px from weight 449, б at 14–21 px
from weight 200 and 22–32 px from weight 399, and Ф at 16–32 px from weight 499. These ranges include
the step into each reviewed interval. `stability.py` measures the hook and
return of g, the clearance and thickness of the flag on б and both ends of
the stem on Ф. `small_consistency.py` also checks individual pixel positions
where the hook or flag was sensitive to rounding between named weights.

The same command sweeps every integer weight from 200 through 900 for
the 90 character, slope and size combinations in
[recovered-details.json](recovered-details.json). It compares grayscale
and RGB coverage at three horizontal origins. These 378,000 additional
comparisons reject blank masks and absolute coverage changes above 5%
relative to the preceding weight. The check includes both edges of each
adjustment and the intervening weights. A change of exactly 5% passes.

The 250 sensitive weights in [quarter-weights.json](quarter-weights.json)
also get a finer check from one unit below to one unit above each weight
in 0.25 steps. Deduplication leaves 10,392 comparisons. The test data stays
separate from the hint profiles so removing a correction cannot silently
remove its regression check.

## Consistency across sizes and contexts

Run `python tests/stability.py` to check both scripts, numeral pairs,
currency signs and math contexts on all static faces and at seven
intermediate weights per variable slope. The results go to
`build/stability.json`. Use `--fonts` and `--report` to measure a prior
font directory separately. These checks supplement the individual glyph
and shaped-word tests.

- HarfBuzz pair advances must leave room between the ends of cap bars,
  feet and adjacent letters in Г7, T7, Т7, A1, А1 and ww. For overhangs
  in `\j`, `_y`, `_у` and `(j`, compare ink edges on shared scan lines at
  256 px per em. The Windows context scan also checks the affected strings.
- The italic ы gap is measured after compensating for slant. Its progression
  from 400 through 900 must be gradual. The adjacent accent forms retain
  the same base drawing.
- Test that ≡, ∼, ≪ and ≫ take their text or lining forms from the surrounding
  characters. Check the heights of the bars of +, −, = and ≠ at 16–17 px.
- In the fitted outlines check the clearance between the bars of ₽ and ¥,
  the openings in 6 and 9 at 22–23 px, the shared flat tops of bdhkl and
  the identical italic е and ё body at 22–32 px.
- Require one-row or smaller steps for the tops of H, О and 0. The Windows
  grid test also checks all core capitals and figures at three positions.
  At 10 px the weight-step check rejects changes above 5% in the sampled
  adjacent midpoint weights for all core capitals and digits.

The stored grid remains the historical reference. The explicitly reviewed
height changes in `grid.py` move capitals and lining digits from 8 to 7
rows at 10 px, from 11 to 12 at 17 px and from 18 to 17 at 25 px.
The flat ascender schedule is specified independently in the test.
Baseline and descender expectations remain unchanged. The adjustments
to these grid heights are limited to antialiased rendering.

## Height of all capitals

Run `python tests/capitals.py` to compare every encoded capital outside
A–Z and А–Я, and its alternates, with H for flat tops or O for round tops.
It samples all static faces and both variable slopes at every 50 units of
weight, at integer sizes from 9 through 32 px, in FreeType. A top may miss
by at most half a pixel. Use `--fonts` to measure an earlier font directory.
The results go to `build/capitals.json`. Letters with no top near either
level, such as Φ, are counted as `no shared top` and are not compared.

Run `python tests/capital_details.py` on Windows to check the 10 px
DirectWrite masks in both slopes. It checks the bars of Ħ, the openings
of Ә and Ə, and the two dots of each Cyrillic square-dot alternate at
three grayscale and RGB origins. Above the cap, both square dots must
occupy one pixel each in monochrome. It also checks that Greek breathing
marks stay distinct in monochrome at and above the 750 weight cap,
including static ExtraBold and Black.

## Internal shape across sizes

Run `python tests/proportions.py` to compare the 192 core characters and
the tabular forms of 5, 6, 8 and 9 with their own 20 px reference at the
same weight and slope. Use `--baseline PATH_TO_PREVIOUS_FONTS` to also
require pixel-identical 20 px FreeType masks and origins across the core.
The test samples all static faces and 14 intermediate variable instances
at integer sizes from 9 through 32 px. See `build/proportions.json`.

Grid alignment cannot detect a misplaced internal stroke. In the string
`At 06:45` the top of the lower bowl in a Regular 5 or 6 used to reach
73.3% of its height at 16 px, compared with 64.3% at 20 px. Both glyphs
passed the outer grid test. The cross-size test normalizes each hinted
control point to the vertical extent of its glyph. It measures root mean
square displacement against the 20 px shape and against the original
unhinted outline. Every sample uses the same glyph and variation instance.

At 14–19 px, 5, 6, 8, 9, Б, З, R, Я, я, B and В must stay within 3.5% RMS
of their 20 px shape. The 5 and 6 bowl tops must stay within three percentage
points of the reference. Other cases with more than 5% RMS displacement
and more than two percentage points of additional deviation from the
unhinted design go into the review list. At very small sizes deliberate
fitting can separate strokes at the cost of larger point movements.
These thresholds measure geometry and should be considered alongside
the raster, counter, weight and browser tests.

## Scale and renderer coverage

The same CSS size can map to different pixel grids depending on the device
scale and zoom. Test effective sizes and fractional transforms in addition
to the Windows pixel grid. The checks use the repository fonts directly,
independent of user-installed fonts or browser profiles.

| Check | Coverage | Failure condition |
| --- | --- | --- |
| `python tests/scaling.py` | 18 static faces and their matching variable weights, 192 core characters, 65 requested sizes | Native FreeType loading errors, blank masks or a normalized pixel difference over 5% |
| FreeType mode checks in the same command | Native, light autohinting and unhinted grayscale at 9–18, 24 and 32 px | Empty output or loss of the expected counters in 0, O, o, О, о, В, в, B, 8, Ы or ы |
| `python tests/browser.py PATH_TO_BROWSER` | Chrome and Firefox, both file formats, both slopes, dark and light backgrounds | Blank sample or mismatched canvas pixels for corresponding faces |
| `swift tests/coretext.swift` | Native macOS, 192 characters, 35 sizes, 18 static faces and 17 variable weights per slope | Missing or blank glyph, unreadable file or incorrect variable range |

The FreeType matrix combines 8–48 integer sizes with 9–16 px requests at
100%, 110%, 125%, 150%, 175%, 200%, 250% and 300%. Duplicate requests are
removed after rounding to 1/64 px. A native hinter may snap several sizes to
the same ppem. Browser tests separately apply all eight transforms to the
drawing context at 9, 10, 11, 12, 12.5 and 14 CSS px. They exercise mixed strings,
counters, arithmetic, punctuation and numeric contexts.
These are simulated backing-store scales. The tests do not change monitor
settings or measure hardware subpixel patterns.

The FreeType comparison aligns each mask to the pen origin and baseline,
sums absolute per-pixel differences over the union of the two ink boxes, and
divides by total static coverage. This detects shifted strokes even when
total ink is unchanged. The threshold is a project review criterion.
`build/scaling.json` records discrepancies, the worst case and sample counts.
Use `--fonts DIR` with a directory containing `static` and `variable` to
measure a saved build and `--report FILE` to keep the reports separate.

At specific negative half-unit ties, native static and variable TrueType
rounding can disagree by 1/64 px before hinting. This can change a rounding
decision by an entire row. [The build pass](../tools/rounding.py) measures
reviewed ties against the freshly built variable instance using the pinned
FreeType. It guards each adjustment by ppem, original coordinate and fitted
coordinate. Only the fitted vertical positions of the affected static glyph
are corrected. Keep the DirectWrite and browser checks in place when editing
this logic.

## Small-size legibility review

Run `python tests/small_text.py` on Windows to inspect 278 characters in
both variable fonts at weight 900 and 9–14 px, plus selected lower weights
around the 650 switch. The test checks for extra ink islands relative to a
64 px reference, including dark pixels connected only by faint fringes.
It also checks the distribution of ink across rows for selected strokes.
For the corrected upright forms it compares individual pixels across the
550, 650, 750 and 850 switches. The sum of absolute changes must stay
within 5% of the previous mask's ink at each origin and rendering mode.
These checks can catch a displaced spine in s or S even when the total ink
and the number of connected parts stay unchanged. They cannot judge every
attached spur or whether a word is easy to read. Inspect the Latin and
Cyrillic reading samples in the specimen at actual size as well.

At 9–12 ppem the same test covers each integer weight from 200 through
one step above each ceiling for selected symbols. It checks for isolated ink, limits
the change in total coverage to 5% and the sum of pixel changes to 10%,
and checks the exact step into the capped range. At 50-weight intervals it also tests gaps
in selected symbols in grayscale and monochrome. Thirteen pairs use
HarfBuzz advances to check for overlapping ink at half coverage in each
rendering mode, including Cyrillic text next to quotes and digits next
to percentage marks.

Run `python tests/small_text.py --focused` for a quick check of built
fonts while adjusting crowded symbols. This subset also runs in the
standard check. It tests 16 specific RGB origins at 10–12 px independently
of grayscale, plus italic ® at 12 px and selected symbols and shaped
pairs at 13–15 px. It steps by 50 from 200 to 900. At 12 px, italic ®
must resolve at all three grayscale origins and at its clearest averaged
RGB origin (0 below 500 and 1/3 pixel from 500). At 13–15 px the test
requires all three origins in both modes for © ® « » № ‰ @ ™ and for
the fitted ¢ sizes (upright 13–15 px, italic 13 and 15 px). It checks
monochrome quotes, circled signs, @, ™, the asterisk and the separation
of dots in ! and ?. Ten additional pairs at 13–15 px cover surrounding
letters, digits and punctuation, including W™, ™?, a@ and @Я.
Check individual origins against a known build whenever changing these fits.

Run `python tests/stroke_transitions.py` to check all 278 characters in
both variable fonts at 9–15 px across 549→550, 649→650, 749→750 and
849→850. The test also steps through nearby integer weights for selected
glyphs. It compares grayscale and averaged RGB at three horizontal origins.
Absolute pixel differences may total at most 10% of the preceding mask's
ink. The corrected 15 px intervals also limit each step in total raw
coverage to 5% for every integer weight between the named endpoints.
Four upright grayscale cases have separate limits of 11–15% because
a straight stem edge changes coverage along its full height at once.
The light б checks cover 300–400 upright at 14 px and 300–500 italic
at 13 and 15 px. They check every weight step for both ink and movement
so a sudden shift cannot hide behind a similar amount of total coverage.
At 10 px for ? ® в Д and 12 px for ¾ ↕, the ceiling and the next integer
weight must give identical masks, including individual RGB channels.

Run `python tests/legibility.py` on Windows. The short check renders the same
192 characters as the core FontBakery audit, plus three division alternates,
in all 18 static faces at 9–18 px. It checks for blank glyphs in DirectWrite
Natural Symmetric RGB and grayscale and in aliased mode. It also checks
nineteen potentially ambiguous pairs in aliased mode after removing horizontal
bearings. A change in bearing alone cannot distinguish two letters.

The six size-specific checks for и/н, I/l, parentheses and square brackets
run at every integer weight from 200 to 900, upright and italic. At 9 px and
weights 800–900 the two proportional and tabular digits 6 and 9 must have
exactly one opening enclosed by one connected body. A separate Regular check
protects 3, 6, 9, both curly double quotes, %, ‰, ÷, ≈, ≤ and ≥. At 9 px the
per-mille slash can touch one ring, but all three counters must survive.

The short run also checks reviewed glyphs at fractional pixel positions
and intermediate weights. At 10 px it guards the counters of 4 and 6,
the joins of K, M, М, Ж and Ю, the accents of Й and Ё, and the gap in Ы.
It checks k at 14 px, ы at 12–13 px and monochrome ¥ and ₽ terminals.
The numeric ÷ at 10 px must stay within 5% in total coverage from weight
649 to 650 in both slopes, in RGB and grayscale at all three positions.
The strongest row of text ÷ must also match that of − within 5% at
10 px for weights 100, 200, 250 and 300.

Thin and ExtraLight Italic also check Ю, и, м, ф and ы in grayscale
at three horizontal positions and in monochrome at 10 px. At 9 px the
short and full runs test every integer weight from 200 through 900 for
÷, ≈, ≤ and ≥. Each of their text, tabular, numeric and numeric tabular
forms must stay within 5% of the previous weight's total coverage in
both slopes, at all three positions, in RGB and grayscale. The `nine`
entry in the JSON report gives the peak and its location. At weights
200 and 300, the grayscale ≈ also needs four rows with at least one
pixel at 32/255 coverage or higher. This catches waves that collapse
into a pair of flat one-row strokes.

For text, tabular, numeric and numeric tabular ÷, require three distinct
horizontal bands at one or more coverage levels from 32 to 128 in steps of
16. This is separate from checking the center against lining numerals.
A perfectly centered glyph can still have both dots fused to the bar.

For a detailed review use the following commands with an earlier matching
font set under `build/before`. Omit `--baseline` to test a clean checkout.

```sh
python tests/legibility.py --full --baseline build/before/fonts
python tests/contexts.py
python tests/core_warnings.py
```

The standard Windows check runs the full scan. It adds seven intermediate
weights per slope and two more horizontal phases for each antialiasing mode.
The optional comparison counts exact mask or origin changes per glyph and
mode. It requires the same cmap and glyph order. With `--full --baseline`
the report also lists `new_rgb` and `resolved_rgb` for changed core
glyphs at each origin, including those that pass grayscale. These use
mean channel coverage before display blending. Review them independently
of the grayscale and monochrome flags. The report in
`build/legibility.json` includes `operators` for 1,344,000 adjacent-weight
comparisons from 9 to 18 px, covering all four forms, both slopes, three
positions and two smoothing paths. Every step must be within 5% in total
coverage. The `nine` and `steps` summaries retain the older 9 px and
phase-zero numeric measurements.

The [shape reference](shape-reference.json) records which individual
samples triggered the heuristic on the unmodified `230b7596` exports.
Each face has ten rows for 9 through 18 px. A row lists the characters
flagged in monochrome followed by grayscale at 0, 1/3 and 2/3 pixel.
The report separates `new_shapes` and `resolved_shapes`. A new flag fails
the check even if a different one disappears. Inspect the actual pixels
before revising any reference. The test never updates it.

The advisory screen tests topology across the whole alphabet, digits and
symbols. At each grayscale cutoff (64, 96, 128, 160 or 192 relative to a
peak of 255), count ink regions with eight-connected neighbors and enclosed
background regions with four-connected neighbors. Report a sample when no
cutoff recovers the expected pair of counts. Binary masks need one cutoff.
A diagonal contact, pale stroke or tiny enclosed space can trigger a review
even when the character is recognizable. Inspect the underlying masks and
shaped text before editing. Compare the sets of review records to find
individual regressions hidden by an improvement in the total.

### Offline shape review

Run `./tools/dev.ps1 analyze` on Windows after building the fonts. Python
and DirectWrite run locally with no model, API, network access or AI tokens.
Start with **Inspect first** in `build/shape-analysis.md`. The matching JSON
retains every face, size, mode, horizontal position and character so a tool
can retrieve one case without reading a long log into a chat.

The quick command reuses the last analysis when the 20 TTFs, analyzer,
reference, platform and relevant recovery history match. It reads the
current exports and does not build them. A cache miss runs the shape scan
without the full operator sweep. `check` and `verify` always take fresh
measurements and include the analysis in their normal Windows tests.

The original topology test still decides whether to flag a sample. The
following steps help decide which samples to inspect first.

1. Check the same glyph at 64 px. A mismatch here suggests inspecting the
   expected structure as well as the drawing.
2. Try every distinct grayscale partition between 64/255 and 192/255 of
   peak ink. Some openings survive only between the five standard levels.
3. Check the mean of the three RGB coverage channels at the same position.
   This is a comparison of coverage before display gamma. It cannot model
   the physical subpixels of a particular monitor.
4. Look for the same symptom at all three horizontal origins. Require
   agreement on the failure to recover the shape in averaged RGB. Give
   priority to repetition at an adjacent size or the next 50 weight units
   within the same slope. Thin and ExtraLight share a drawing. They cannot
   independently confirm a case.
5. Render the strongest candidates at 12 times their target size. Average
   each 12 by 12 block back onto the same baseline and horizontal offset.
   If the opening or stroke returns, a different fit may help. This diagnostic
   leaves system smoothing unchanged.

The ranking groups by character, slope and rendering mode. It keeps
monochrome samples separate. It never suppresses a test failure or edits
the fonts. New and returning cases take priority. Neither the ranking nor
the number of flags measures human reading accuracy.

After all local verification jobs pass, the development runner remembers
resolved sample identities in `build/shape-recoveries.json`. If one returns,
the normal Windows check fails, even when the overall count falls.
Running `analyze` alone never promotes a result. This history is local.
Deleting `build/` clears local history. The repository also protects
upright ы at 12 px, weight 250 and offset 2/3 px, plus 294 character,
face and size combinations in [recovered-details.json](recovered-details.json).
Each listed character must pass at all three grayscale origins. Even a
single returning origin fails the check, regardless of the total count
or the priority given to that group. The committed shape reference stays
unchanged.

### Interpretation and sources

- [Microsoft's TrueType and ClearType guidance](https://learn.microsoft.com/en-us/typography/cleartype/truetypecleartype)
  explains how grid fitting and point movement differ between rasterizers.
  Keep single-bit corrections behind rendering-mode guards and compare both
  antialiased paths independently.
- [FreeType's glyph metrics guide](https://freetype.org/freetype2/docs/glyphs/glyphs-3.html)
  explains the difference between advances and visible bounds. Test the
  isolated mask and its placement in a shaped string.
- [Mueller and Weidemann on letter identification](https://pmc.ncbi.nlm.nih.gov/articles/PMC3271710/)
  discuss similarity and perceptibility. Exact collisions are an actionable
  subset of possible confusions.
- [Legge and Bigelow on print size](https://pubmed.ncbi.nlm.nih.gov/21828237/)
  relate reading performance to angular x-height. Use the bilingual specimen
  at the intended scale, contrast and viewing distance for human review.
  The pixel sizes and cutoffs above are project regression criteria. They
  do not establish a universal minimum readable size.

## Viewing distance

Run `python tests/viewing.py --size 9 --scale 100` on Windows with the
test dependencies. Add `--baseline build/previous/fonts` to compare an
earlier build that contains both variable TTFs. The command writes four
standalone SVG sheets to `build/viewing/` with upright and italic text on
light and dark backgrounds. Review them at 100% zoom. Repeat with display
scales of 110, 125, 150, 175 and 200 and compare several sizes.

HarfBuzz shapes each line. DirectWrite renders it in grayscale at the
requested size and display scale. Each sheet reuses those pixels at
25, 40, 60, 80 and 120 cm of simulated viewing distance. The apparent
size is multiplied by 60 divided by the distance in cm. Only the 60 cm
row is at native resolution. The viewer resamples the other rows, so
actual eyesight, monitor density, color filtering and display gamma
can produce different results. Check physical viewing distances when
available. Watch for changes in darkness between adjacent weights,
crowded pairs such as 7% and «Текст», and symbols that become ambiguous
in context.

## Review an intentional change

1. Run `python tests/grid.py --candidate`. It writes `build/grid-candidate.txt` and still checks the committed reference.
2. Inspect the affected glyphs in context. Compare the files with `git diff --no-index tests/grid.txt build/grid-candidate.txt`.
3. Accept only reviewed differences in `tests/grid.txt`, then run the full suite again. The font build never rewrites the reference.

To check another set of static fonts, use `python tests/grid.py --fonts PATH`. As a negative control, 1.013 Regular м at 14 px should return 7/1 instead of 8/0.

## Quality checks

Follow the [isolated setup](../docs/build.md) including the native FreeType step. Run `python tests/audit.py` for all styles. The optional `--baseline DIRECTORY` compares HarfBuzz glyph IDs, advances and offsets with another set of TTFs. The committed shaping fingerprints cover all same-script English and Russian letter pairs, digit pairs and a small mixed-language corpus. Inspect differences before changing tests/shaping.json.

The audit runs OpenType Sanitizer on both formats, verifies mark attachment, tabular figures, matching point topology within each slope and Windows clipping bounds, and renders 55,296 FreeType samples. It also shapes every pair and word with the variable font at each named weight and expects the same glyphs, advances and offsets as the static face. Inspect build/audit.json for potential counter closure, missing intermediate shades, density reversals, uneven stems and horizontal ink offsets. These measurements flag shapes for inspection and cannot certify optical quality.

The audit also compares 739 accented letters and lookalikes per style with their base drawing. A letter body may differ by up to 4 font units after a horizontal shift, and the two dots of a diaeresis must match. Accented I, i and j and letters with a horn are skipped because their construction differs. When you redraw a base letter, update its accented forms in the same change. The two parts of ы and Ы must sit closer to each other than to a neighbouring н or Н.

- `python tests/pixel_diff.py PATH_TO_BASELINE_TTFS` compares every glyph ID, size and phase using raw DirectWrite masks, including the origin. Both folders must have the same glyph order. See build/pixel-diff.txt for any differences.
- `python tests/browser.py PATH_TO_BROWSER` uses a temporary Chrome or Firefox profile and a loopback server to compare 40,856 pairs of canvas samples across light and dark themes, including Выход, нын, ЫНЫ, ӹ, Ӹ and Вв B8 88 Восемь. Each static face has to match its WOFF2 file and the same weight of the variable font in both formats. Another 1,536 of the comparisons check variable TTF and WOFF2 just before and at each midpoint.
- `swift tests/coretext.swift` checks basic coverage and nonblank rendering on macOS.
- Run FontBakery Universal separately from the pinned build environment. The CI workflow lists the exact command.

See the [audit results](../docs/audit.md) for the source migration.

For an optional word-level comparison, install [Diffenator2](https://github.com/googlefonts/diffenator2) only in a separately audited environment with compatible, patched dependencies. Run `python tests/words.py PATH_TO_BASELINE_TTFS` from the repository root. It compares 29 words at six sizes in every static style.

The FreeType audit requires a closed counter in ы at 9–32 px for Thin Italic and ExtraLight Italic. Thin and Thin Italic also require two enclosed counters in В, в, B and 8 at each size. At least one of the three relative coverage thresholds must preserve the expected count.

## Numeric colon alignment

Run `python tests/colons.py` on Windows. It compares the midpoint between the two dot centers with the fitted height center of the digit one. The tolerance is 0.25 px at 9 through 32 px across 18 styles, four colon variants and three horizontal phases. Each static sample must match its variable instance.

The same test checks numeric operators and dashes at selected sizes from 9 through 64 px, including 11 px division dots. It compares each operator with the median center of all ten digits and checks static and variable parity. For sloped edges it uses the median midpoint at three coverage thresholds (16, 32 and 64 out of 255). This limits sensitivity to a single faint edge row. The allowed deviation is 0.75 px. Horizontal dashes, minus and equals must reach at least 64/255 coverage.


## Mixed text and numeric alignment

The Windows suite runs `tests/mixed_text.py` on 24 English and Russian lines with prices, times, punctuation and identifiers. It preserves shaped advances and offsets while rendering alternating glyphs into two layers. A shared sample with at least half coverage on both layers fails the check. The test covers proportional and tabular digits, both grayscale and RGB, three horizontal origins and 11 sizes including 21.25 and 25.5 px.

At upright weights 899 and 900, the same test also renders the complete lines
`Build #1447`, `объект 66–б`, `July 4–9, 2026` and `Вклад 5‰ в год`.
A row spanning the tested join must contain a sample below 192/255.
Additional fractional checks cover кт in `Объект`, italic кл in `Вклад`
and `выключить`, italic @o in `staff@office.io`, and both sides of the
dash in `Объект №6–б`. They use the reported 17.5, 18.5, 25.5 and 26.5 px
sizes. The optical spacing suite checks that letter placement preserves
advances and that extra space on both sides of the ordinary dash in
`66–б` belongs to the dash. The tabular digits and the centered numeric
dash in `66–9` keep their fixed advances.

Run `python tests/contexts.py` on Windows for a diagnostic report in `build/contexts.txt`. It uses HarfBuzz shaping and DirectWrite masks on the 18 static faces and both variable slopes at weights 150 through 850 in steps of 100. Variable labels such as Regular850 denote an intermediate instance.

The pair scan covers all within-script English and Russian letter pairs, digit pairs, numeric separators and a mixed corpus at 15 sizes from 9 to 64 px. It starts each pair at phase zero and rounds the second origin to the nearest third of a pixel. Flags count distinct tested pair placements with shared subpixels at 50% coverage or higher. Review joins such as ff in context. Missing characters and blank masks are listed first when found.

For each integer size from 9 to 64 px, compare operators in compact, spaced and tabular-digit expressions against the median visible midpoint of 0 through 9 at three horizontal phases. Positive offsets are above the digits. The colon uses the mean of its two ink centers. Other symbols use the midpoint of rows reaching 32/255 coverage. Optical asymmetry can be intentional. This report is advisory and does not update the pixel grid.

## Export comparisons

Use `python tests/export_parity.py OLD/fonts` to compare retained glyphs, instructions, metrics and variable deltas against an unpruned baseline. Run `python tests/pixel_diff.py OLD/fonts/static --by-name` to compare the original static files directly, including all horizontal phases. Both paths verify the retained glyph order against the export rule.

For the spacing and monochrome tools below, first create separate copies with the same glyph order as the export. Keep the original archives intact.

```sh
python tests/reindex.py build/precompact/fonts build/refs/original
python tests/reindex.py build/trial35/previous/fonts build/refs/previous
```

## Compact spacing comparison

On Windows run `python tests/compact_compare.py build/refs/original/static` with the original static TTFs from commit `7133251b` in that directory. This optional baseline check compares vertical coordinates, gray and RGB coverage at three phases from 9 to 18 px, and individual Regular monochrome letter masks at 9–24 px. It flags newly lost intermediate edge values, letter ink changes over 16% in either direction, and any change to the selected digits and symbols. The ink limit detects large changes. Review readability separately in text. Use `tests/contexts.py` to check pair contacts separately.

### Spacing changes

Run `python tests/compact_compare.py PATH --spacing-only` with the previous static TTF directory. This requires identical regular space and nonbreaking space metrics and exact grayscale and RGB masks at matched origins from 9 to 18 px. Word layout can shift glyphs to other pixel phases. The text audit also checks that 18 Latin and Cyrillic pairs share advances and vertical bounds across the family.

Run `python tests/optical.py PATH` with the previous `fonts` directory for fixed-width optical adjustments. It checks every static advance and measures how much the ink of changed core letters varies across sizes from 9 to 18 px and three horizontal positions, normalized by the square of the font size. The reported value is the root mean square of relative deviations from each glyph's mean. Lower values indicate more consistent apparent weight across sizes and subpixel positions. Use alongside `compact_compare.py` for individual ink bounds, digits, symbols and monochrome checks.

Run `python tests/spacing.py build/refs/original build/refs/previous` with original 7133251b and previous f6e8934f baselines. This optional comparison checks all 118 core letters by spacing group, the original static outlines and instructions, nonletter metrics, stylistic alternates, and the previous word spaces across the variable axis. Use `python tests/compact_compare.py build/refs/original/static --exact-masks` across static styles and `python tests/monochrome.py --reference build/refs/original --all-aa` for all Regular glyphs and sampled variable weights.
