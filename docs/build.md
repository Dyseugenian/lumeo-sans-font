# Building Lumeo Sans

Run these commands from the repository root. Use Python 3.12. The build reads only the [source files](../sources/) and generates the desktop and web packages. To stage them in an empty directory use `python tools/build.py --output build/clean`.

```sh
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# On Linux instead run source .venv/bin/activate
python -I -m pip --isolated install --require-hashes --only-binary=:all: -r tests/fontbakery.txt
python -I tools/install_freetype.py
python -E -s tools/security.py
python tools/build.py
python tests/check.py
python tests/weight_steps.py  # Windows
python tests/audit.py
python tests/core_warnings.py  # Full FontBakery environment
```

The core check covers 192 English and Russian letters, digits, ASCII punctuation and common symbols. It fails if any are missing or named by the contour count, overlapping segments, alternate caron or math width checks. FontBakery evaluates contour counts only on static fonts. The universal checks still report findings for the entire family. See `build/core-characters.json` for affected characters and `build/core-warnings.json` for the full output of the four checks.

Use 64-bit CPython 3.12 on Windows or Linux x86-64 with a C compiler (Visual Studio C++ or GCC). The full lock includes FontBakery and NumPy for the optional weight fitter. For build and rendering tests alone use tests/requirements.txt. Both environments require the native setup step. FontBakery 1.1 needs the 2.3.0 Python binding. Its stock binary is vulnerable. The installer verifies the upstream tarball before compiling FreeType 2.14.3 inside the virtual environment. An offline source archive can be passed as its only argument. Repeat this step whenever reinstalling the binding.

Use the full environment for release preparation. The security check sends public package names and versions to OSV, verifies the exact installed set and checks the loaded FreeType version and workflow pins. Advisory lookup failure blocks packaging with dev.py. GitHub publication requires this check and the platform tests. The packaging job uses only the smaller tools/package.txt lock and the tested font files. Review hashes against upstream wheels before updating any pin. Update the native source digest and repeat the raster comparison on every FreeType upgrade.

The build writes 18 static faces and two variable fonts, each as TTF and WOFF2, with one version number. The checks compare desktop and web coverage, outlines, advances, hint programs and layout data. They also verify style names, style linking, the variable axis range and the M instructions. Rendering varies with the application and display settings.

On Windows the suite runs [165,888 DirectWrite grid checks](../tests/README.md) against the recorded letter and digit bounds. It then compares each static face with the same weight of the variable font. The Windows workflow runs on pushes and pull requests.

## Local Windows workflow

Use the same Python environment as the build above. On Windows, ./tools/dev.ps1 selects the local .venv automatically. Run from the repository root.

| Command | Purpose |
| --- | --- |
| `python tools/dev.py probe "01:23:45" --px 22 --base HEAD` | Compare the working variable font with a local Git revision |
| `python tools/dev.py ui` | Exercise the existing specimen in a temporary Chrome profile |
| `python tools/dev.py verify` | Build once and run the local suites |
| `python tools/dev.py analyze` | [Rank shape flags offline](../tests/README.md#offline-shape-review) and reuse unchanged results |
| `python tools/dev.py check` | Run the same suites on existing files after a build or a test edit |

The probe shapes the string with HarfBuzz, then measures each distinct glyph at a fixed DirectWrite phase. It reports the advance in font units, raster bounds, vertical box center above baseline and summed coverage in equivalent solid pixels. Try `--italic`, `--feature tnum`, `--weight 437` or `--phase 2`. With `--base` only changed rows appear. Equal measurements can hide contour changes. Use the focused raster tests to check stroke details.

Builds and verification run in parallel by default. Each pool uses up to six workers, limited by the available CPU count. The compiler builds independent styles together and waits for each stage to finish before the next one reads its files. Upright and italic variable fonts build concurrently. CSS rules stay in family order.

After a successful build, independent jobs run together. These cover the audit, package and DirectWrite checks, weight steps, Chrome and Firefox canvas tests and Chrome specimen controls. The Windows checks also run independent rendering suites concurrently. Set `LUMEO_CHROME` or `LUMEO_FIREFOX` to override browser paths. Tests use temporary profiles. Each stage replaces its own log in `build/dev/`. A failed command or an audit item needing review stops packaging. Check the named log and the corresponding report before retrying. The workflow does not cache pass results.

Append `--package` to verify, check or ui to refresh local ZIP files using the version from the build script. The ui command assumes the existing fonts were already verified. GitHub Actions also checks all glyphs, CoreText and FontBakery. Local commands do not tag or publish releases.

## Editing a master

- Open [LumeoSans.designspace](../sources/LumeoSans.designspace) for the nine upright masters, weights 100 to 900, and [LumeoSans-Italic.designspace](../sources/LumeoSans-Italic.designspace) for the nine italic ones. The production fonts interpolate between eight distinct drawings per slope, from ExtraLight through Black.
- Make the same topology change in all nine masters of a slope. The variable build needs matching contours, point order and components.
- Edit quadratic contours, component transforms and advance widths in the UFOs. Keep point order, start points and explicit on-curve points intact. The compiler derives left bearings from the outline except for explicit overrides.
- [Hint records](../sources/hinting/) store per-glyph instruction bytes in hexadecimal, contour endpoints, point flags and component flags. Review them when changing topology. The shared prep and function programs are in global.ttx, and the variable versions in variable.ttx. VariableRegular.json and VariableItalic.json hold the glyph programs of the variable fonts. Their `tuned` lists name the glyphs that use the static program of the nearest weight instead. Add a glyph there when you change its static instructions. The build reapplies the Bold в program and the programs of every glyph that uses the M drawing.
- Edit substitutions, kerning classes and mark classes in the [layout TTX files](../sources/layout/). Regular.ttx serves all upright faces and Italic.ttx all italic faces. They also hold the kerning values and anchors of those two styles. The other styles keep theirs in JSON files with the same lookup numbers. Zero class kerning is omitted. These files are authoritative for GPOS, GSUB and GDEF. Generic UFO editor previews may omit that layout and the final hinting.
- [Table sources](../sources/tables/) provide names, global metrics, CVT and other metadata. Regular.ttx and Italic.ttx also provide the glyph order and cmap for their slope. VariableRegular.ttx and VariableItalic.ttx hold the axis and named instances. Keep Unicode assignments synchronized with the UFOs. Set the output version in tools/build.py.

See the [audit guide](../tests/README.md) for the visual comparison and shaping checks.

## Thin and Thin Italic

The public weight range remains 100–900. Thin retains its own style name and weight class for compatibility. Edit the ExtraLight masters to change the appearance of both Thin and ExtraLight. The two original Thin UFOs remain available as construction sources.

The variable build places ExtraLight at the light endpoint and uses the OpenType `avar` table to map every weight from 100 through 200 to that endpoint. Above 200, the design interpolates toward Light. The hint program converts the remapped coordinates back to the scale used by the existing hint rules. Run `tests/thin.py` on Windows to compare the entire interval against static ExtraLight.

## Small-size weight ceiling

The native TrueType instructions use the rasterizer's pixels per em (ppem).
They cap the visible weight at 700 through 9 ppem, 750 at 10, 800 at 11
and 850 at 12. At 13 ppem and above the ceiling is inactive. The cap
leaves the requested advances, kerning, outline data and weight metadata
intact. A capped Black label therefore has more room between letters than
the corresponding Bold label. Zoom and display scaling affect ppem.
Unhinted rendering and forced autohinting bypass this feature.

[weight_cap.py](../tools/weight_cap.py) samples the two uncapped variable
fonts in the temporary build directory after the normal fit and glyph
pruning. It compiles the fitted positions into ExtraBold, Black and both
variable fonts, including italics. A shared function reads the coordinates
in reverse point order. The native interpreter selects the size and weight
branch in the prep program. The extra coordinates increase file size.

The variable fonts store repeated coordinate sequences once in
[hint_storage.py](../tools/hint_storage.py). A sequence contains one exact
coordinate for each of the twelve capped sizes. The prep program loads
the shared entries only when the ceiling is active. Glyphs with separate
grayscale or monochrome adjustments and special half-weight overrides
keep their direct coordinates. Repeated byte pushes can share functions
as long as the glyph contains no relative jumps.

For vertical interpolation, a signed word stores the starting position
and a five-bit delta. Values outside the packed range use two words.
The decoder restores both integers before applying the original rounding.
For changes to these encodings, retain the previous TTF and WOFF2 files
in an ignored build folder and compare raster masks at matching origins,
weights and sizes, including the ceiling boundaries.

[weight-cap.json](../sources/hinting/weight-cap.json) contains optical
corrections for the capped branch. Each row gives the first point, exclusive
end, and signed X and Y shifts in 1/64 px. The gray entries also cover RGB.
Review these indices after any topology change. Run the Windows check suite
to compare static and variable rendering, including fractional weights at
the boundaries. The cap preserves only visible weight, so compare isolated
glyphs at the same origin when assessing the effect on stroke density.

## Small text stroke placement

[small_strokes.py](../tools/small_strokes.py) adjusts selected antialiased
strokes at 9–11 ppem. It runs after the weight ceiling on heavy faces so
the same correction reaches Bold, capped instances and the web exports.
This pass leaves monochrome rendering unchanged.

In [small-strokes.json](../sources/hinting/small-strokes.json) the outer key
is ppem. Each glyph records its contour ends and a starting weight. Each
axis row gives a first point, consecutive starting coordinates and the
corresponding Bold targets in 1/64 px. The variable program interpolates
between those two fits, then holds the target coordinates above Bold.
Only the listed points change. The italic uses the shared vertical fits
for 3, its tabular form, ₴ and ₸ at 9 ppem. The original advance and the
size-dependent weight ceiling still apply. Review the point ranges after
topology edits.

## Small marks and variable transitions

[optical_steps.py](../tools/optical_steps.py) aligns selected marks before
sampling the weight ceiling. This keeps the rupee and tenge bars distinct
on both sides of the ceiling. At the ceiling itself, a few variable glyphs
use the same fitted coordinates as the next weight to prevent a one-step
flicker.

The variable build samples the uncapped font made in the current build.
Each `WINDOWS` entry gives the weight interval and glyphs by ppem. Most
intervals run from a named style to the next midpoint. Italic ¾ at 14 ppem
uses the full 600–700 interval because its numerator jumps on both sides
of 650. The instructions interpolate vertical coordinates, and horizontal
coordinates for ® at 10 ppem. These adjustments affect antialiased text.

After weight selection, both static and variable builds align the quotes
and apply [clearances.json](../sources/hinting/clearances.json). Each
entry records contour ends for validation, then moves by ppem and render
mode. A move lists an axis (0 for Y, 1 for X), a signed shift in 1/64 px
and individual point indices. `gray` includes ClearType. Review the
monochrome and antialiased results separately after point changes.

### Small characters at 9–18 ppem

[text_fit.py](../tools/text_fit.py) applies the final corrections after
weight selection. It shares instructions only for reviewed copies whose
coordinates, contour ends, point types and horizontal metrics match.
[diacritics.py](../tools/diacritics.py) positions the last contour of
selected accented letters relative to the fitted base. Recheck its point
order when editing an accent.

[small_details.py](../tools/small_details.py) uses
[counter-gaps.json](../sources/hinting/counter-gaps.json) for local moves.
Each entry gives the axis, signed displacement in 1/64 px and point indices.
The grayscale-only corrections for vertical stems and crowded pairs leave
the finer RGB fit in place. Review both modes when adjusting these points.

[rounding-sizes.json](../sources/hinting/rounding-sizes.json) identifies
marks that need a FreeType rounding check at specific sizes. The build
compares unhinted and fitted positions against the variable instance and
conditions each correction on both positions. For joined or enclosed
outlines, check that every contour range passed to function 53 still fits
the compiled glyph.

### Crowded symbols at 9–18 ppem

[symbol_fit.py](../tools/symbol_fit.py) applies the reviewed point positions
in [symbols-9.json](../sources/hinting/symbols-9.json),
[symbols-10-12.json](../sources/hinting/symbols-10-12.json),
[symbols-13-15.json](../sources/hinting/symbols-13-15.json) and
[symbols-16-18.json](../sources/hinting/symbols-16-18.json) after selecting
the weight. Each pair is an absolute X and Y coordinate in 1/64 px, in the
original contour order. Check the contour ends and redraw the fits if that
order changes. No advance or kerning data is stored in these records.
The 9–11 ppem fit of ⅛ places all three components together. Check
the numerator and slash alongside the small 8 when changing any component.

The shared records apply to both slopes. For antialiased text the interpreter
interpolates between the light fit and the size-specific ceiling in
normalized weight coordinates. The `bold` coordinates are the endpoint
at 700, 750, 800 or 850 for 9, 10, 11 or 12 ppem respectively.
At 13–18 ppem the endpoint is Black (900), with no weight cap. The
symbol fit and the rest of the family share the limits in `small_sizes.CAPS`.
The starting weight defaults to 200. Upright ‰ holds its light fit through
250 at 9 ppem to keep all three openings. At heavier weights each fit
holds its endpoint.

At 10 ppem, ‰ also has a `ramp` with a start, a stop and a list of
point movements. Both limits use the same 0–64 interpolation fraction
as the fit. Each movement gives the TrueType axis (1 for X, 0 for Y),
the displacement in 1/64 px and the inclusive first and last point.
The displacement grows from zero to its full value between those limits.
This keeps the lower rings separate without moving the lightest weights.
Test the compiled instructions in DirectWrite. Rounding a design weight
in advance can select a different step from the interpreter.

The separate monochrome records keep narrow counters
and gaps on whole pixel rows. Run the [reading review](../tests/README.md#viewing-distance)
before accepting a change that improves only the shape counts.

### Smoothing variable weights at 15 ppem

For the corrected intervals in [optical_steps.py](../tools/optical_steps.py),
`blend_steps` samples the two named endpoints and interpolates between them.
The hollow star and several other glyphs move on both axes. Changing only Y
leaves the horizontal jump in place. For ∈ only Y needs correction.

When several points cross a sampling boundary together, `ROUNDING_15` spreads
their rounding thresholds. The signed offset before the last multiply is
at most 31/64 of one 26.6 unit. It can change the rounded result by one
unit (1/64 pixel). Recheck the point order, every integer step and both
endpoints before modifying these values. Testing only the midpoint can miss
a jump displaced to a nearby weight.

### Iterating on a small symbol

1. Save the current, verified `fonts/` tree under `build/` for comparisons.
   Check the affected sizes, both slopes and the first failing weight in
   `build/shape-analysis.md`. Reproduce the problem at the reported origin.
2. During experiments use `python tests/small_text.py --focused` with the
   directory containing the candidate's `variable/` folder. It checks
   compiled instructions, including the normalized weight and the position
   of the next glyph after shaping. A static coordinate calculation can miss
   [axis mapping](https://learn.microsoft.com/en-us/typography/opentype/spec/otvaroverview)
   or [interpreter rounding](https://learn.microsoft.com/en-us/typography/opentype/spec/tt_instructions).
3. Compare grayscale, aliased and RGB samples independently. In a full
   baseline comparison, inspect `new_rgb` even if `new_shapes` is empty.
   [DirectWrite](https://learn.microsoft.com/en-us/windows/win32/api/dwrite/ne-dwrite-dwrite_texture_type)
   provides three coverage values per ClearType pixel. Their mean helps
   locate merged shapes. It cannot reproduce the display's
   [blend parameters](https://learn.microsoft.com/en-us/windows/win32/api/dwrite/nf-dwrite-idwriteglyphrunanalysis-getalphablendparams).
   Use the original channels when checking contact between glyphs.
4. Compare Lumeo at 40 px Medium and at the intended weight in both slopes.
   Identify the features the small rendering must preserve, such as the
   opening at the end of @ or the two diagonals in ™. A scaled sample is
   a diagnostic control. It can lose strokes or merge marks on the small
   grid, even when the larger original is clear. For monochrome, check
   silhouettes separately. A shared one-bit fit can make the heaviest
   weights look lighter despite preserving identification.
5. Inspect the accepted candidate at reading size and across sizes, then
   run the complete family checks. Keep experiments outside the build
   inputs. Never use the successful test count alone to select a design.

## Export

Thin and Thin Italic use their own name and STAT tables. Their visible outlines and hinting still come from ExtraLight. The build retains the complete source glyph order through interpolation. At export, fontTools follows all encoded characters, OpenType layout features and component references, then removes unused glyphs. This changes glyph IDs. Compare the exports by name when checking an older baseline.

## Figure one

The full-size proportional and tabular forms live in `one.glif` and `one.tf.glif` in each UFO. Preserve the single contour of the proportional form and the two contours of the tabular form. Each foot is centered on its stem. The tabular form has a wider foot to suit its fixed cell. The slanted cut on the flag uses points 4–5 and 9–10 respectively.

In [clearances.json](../sources/hinting/clearances.json), `1` addresses the proportional drawing and U+E072 addresses the tabular drawing. Review the narrow italic notch, the bottom join, and the gap after 2 at 9 px. Test `18`, `11:18` and `1Il` with and without tabular figures. The reduced fraction, superscript and subscript designs and the explicit stylistic alternate have their own drawings.

## Compact spacing

[Letter proportions](../sources/letter-proportions.json) set the target
outline reductions at 2.25% for lowercase and 3.75% for capitals. The
[width pass](../tools/letter_widths.py) uses the Regular drawing of each
slope from the same build. It compensates horizontal contraction using
the vertical stem widths of n and H, preserves point order and vertical
positions, and leaves accent contours in place. Applying the same point
offsets at every weight keeps the variation deltas intact.

The two slope profiles adjust the scale and horizontal position of
individual drawings. The grid lists move a single edge in steps of 32
design units. For letters in the small-size fit, a TrueType prefix
restores the wider fit through 18 ppem before the original hints run.
Keep the existing fitted counters of в and the narrow stems of i and l.

A GPOS class pair under `kern` adds 10 units between Latin and Cyrillic
letters, the nearest integer to 0.005 em. Ordinary alternates with
`.1` and `.ss02` suffixes take the same spacing as the base letter,
including `.ss03` and `.ss07` mark variants. It ignores intervening marks
and leaves spaces, numbers and punctuation outside the class. The
specimen uses a 1.45 line height for paragraphs and samples. This is a
layout setting independent of the hhea and OS/2 metrics.

[compact.py](../tools/compact.py) adjusts horizontal advances before variable interpolation. Four spacing groups cover the English and Russian alphabets, with smaller reductions at heavier weights. Shared forms in both scripts take the wider of their two advances. Ordinary and nonbreaking spaces retain the previous weight-specific ratio of 512/567.

Full-size proportional digits and common signs use the same spacing groups. Round figures follow O, the footed 1 and the 7 follow A, and the colon and middle dot follow H. Apply the same reduction to the corresponding case and stylistic forms. Keep tabular figures and separators, fractions, superscripts, subscripts and enclosed forms at their original widths.

[Pair adjustments](../tools/consistency.py) preserve clearance between a decimal separator and a footed 1, between selected digits and after % before Latin or Cyrillic o. These pairs risk touching at 9–10 px. Outlines, left sidebearings and mark anchors stay in the original coordinate system. Matching isolated glyphs can still land on different subpixels in running text. Check both letter clearance and paragraphs after changing advances.

## Optical sizing

The upright and italic variables use the registered [OpenType optical size axis](https://learn.microsoft.com/en-us/typography/opentype/spec/dvaraxistag_opsz). Its values represent typographic points. Apps decide whether to follow the displayed size and how to map it to the axis. A fixed `font-variation-settings: "opsz" 32` overrides automatic sizing. For comparisons keep the same font size and weight on both sides.

| Optical size | Fraction of display adjustment |
| --- | ---: |
| 16 (default) through 18 | 0% |
| 24 | 32% |
| 32 | 75% |
| 48 and above | 100% |

The [spacing classes](../sources/optical-size.json) contain the full reductions in 2048-unit em coordinates at Regular and Black, followed by the affected characters. The first reduction applies through Regular. Above Regular the reduction tapers linearly to the second value. The [compiler](../tools/optical_size.py) applies the same relationship to related accents and proportional alternates, respecting inherited composite metrics. Tight pairs, overhangs and tabular digits and separators keep extra clearance.

The `kerning` groups in the same file list signed adjustments to existing pair values in 2048-unit em coordinates. Each array runs from ExtraLight to Black in steps of 100. Thin shares ExtraLight. Missing `text` values default to zero, `display` defaults to `text`, and `italicDisplay` overrides the upright display values for ff and ft. Text corrections cover 15 accent pairs and 22 numeric pairs. Six more pairs (қд, қл, дл, Дл, тт and II) retain full text clearance through optical size 18, then taper to zero at 48. A further 18 letter pairs and 17 numeric pairs gain adjustments above 18.

Pairs containing a digit use the full-size proportional forms, including the numeric colon and dash variants. Tabular digit advances remain fixed. The `tabularBraces` group uses X placement on the numeric `.case.tf` braces. A positive magnitude moves the closing brace left and the opening brace right. The dash has no placement record, so both pairs in `{4}–{6}` can apply.

The [tabular clearance data](../sources/hinting/tabular-clearance.json) lists the neighboring digits that allow each brace to move at text sizes. Two contextual GPOS rules position the braces independently. Their text placement fades out as display placement fades in. The `tnum` feature selects dedicated copies of the numeric en and em dashes. The [screen fitter](../tools/tabular.py) runs after weight capping, insetting brace tips and dash ends for antialiased rendering at 12–18 ppem. From 19 through 32 ppem the em dash continues the same weight ramp above 600. The en dash uses its own ramp above 750. Both fade out by 64 ppem without changing the advance. The tip, control and dash arrays are in 1/64 pixel steps for weights 600, 700, 800 and 900, with interpolation between them. The original dash glyphs remain available to proportional text.

The [kerning compiler](../tools/kerning.py) appends a GPOS pair lookup to the existing kern features after weight interpolation. Variable fonts reuse the GDEF weight regions for the text correction and combine those regions with optical size for the difference between display and text. Fixed display exports add only that difference to the static text setting. Keep the letter advances and class pairs independent of these adjustments.

The same file defines display outlines. Each move lists point indices, the Regular offset and the Black offset in design units. Vertical moves follow the italic slope. The adjustments follow the optical curve above 18 and leave advances, kerning, point order and the small-size weight cap intact.

For letters, `bases` groups encoded forms by their first Unicode NFD character. Latin e and Cyrillic е use the same terminal adjustment, including the base of ё. The additional mark contours stay fixed. Capital I uses a separate profile because accented capitals have a different stem construction. The bars of I and the openings in з change only above Regular. The tail of g moves down and inward. The `italic.shift` pair gives the first upright point to remap and the offset to add to that and subsequent indices in the italic drawing. Review the contour ends before editing a profile.

The `tabular` flag applies the same moves to both widths of a digit. The free ends of 6 and 9 pull back without disturbing the enclosed bowls. Above Regular, 4 gains room in the lower part of its triangle. The second bar of ₽ moves as a unit to preserve its thickness.

The compiler adds the axis after the weight-only fitting passes. It extends the weight variation stores with a neutral optical coordinate, adds matching advance deltas to HVAR and the second gvar phantom point, and removes the extra coordinate from the hint stack before the weight program runs. Outline deltas share the same gvar regions. Fixed-size exports apply these offsets directly to the quadratic points and update left bearings when the left edge moves.

The 18 standard static files use the text setting. For an application that requires a fixed display fit, export all 18 static styles in both formats to a separate folder. This local export uses the normal family and file names, so use it separately from the text files.

```sh
python tools/build.py --static-opsz 48 --output build/display
```

## Local preview

Open [examples/index.html](../examples/index.html) from a checkout or the extracted Complete archive. Both stylesheets load the current WOFF2 files directly. Refresh the page after a build. Use **Thin · 64 px** to inspect the light endpoint or **Swap scripts** to change the reading order. The controls are in English. If Unicode coverage changes, update the character map ranges in the same file.

## Intermediate weight hints

The static files built during the same run supply the fitted vertical coordinates. FreeType reads them at each integer size from 9 to 32 px. The Windows reference build uses freetype-py 2.3.0 with FreeType 2.14.3. A different FreeType library can affect the compiled instructions. The font itself needs no external library at runtime.

At intermediate weights, the variable program can interpolate between the fitted Y coordinates of adjacent masters. Horizontal positions follow the variation outlines except for upright N at 10 px and the stems of ы and ф at 9 px. SHPIX moves the left edge right by 1/64 px during a temporary overshoot. At four other crossings, it shifts the right edge endpoints by up to 2/64 px to spread a subpixel increase over two or three weight steps. Recheck the normalized bounds in tools/weight_hints.py after changing either stem. The original hint programs remain active at named weights and outside the size range. The Latin capital I keeps its original instructions below weight 300. The reviewed selection in [weight-sizes.json](../sources/hinting/weight-sizes.json) lists the enabled sizes for each character by slope and lower master weight.

For joined `+` and `≠` contours, [operator-bars.json](../sources/hinting/operator-bars.json) records intermediate bar positions separately for each slope. Each anchor is keyed by weight and ppem. The first number is the fade radius in weight units (25 or 50). The remaining numbers are bar edges from bottom to top in 1/64 px. The targets come from the earlier overlapping outlines and were screened against DirectWrite rendering at neighboring weights. At the listed `size`, each `shifts` pair adds a lower and upper edge adjustment in 1/64 px starting at the keyed weight. The upper bar of `≠` mirrors these changes. Keep shifts within ±8 units and return to zero before the next named weight.

The `steps` arrays cover the remaining transitions. Each entry stores the first integer weight, axis (0 for Y or 1 for X), and two edge offsets in 1/64 px. Vertical corrections move the bottom and top edges of each bar by up to 6 units. Horizontal corrections move the left and right sides of the stem or slash by up to 3 units. Zero offsets end the correction. The positions were selected using adjacent DirectWrite coverage changes in RGB and grayscale, with a penalty for larger and more frequent adjustments. Named weights stay fixed.

The `transitions` arrays fine-tune individual corners after the edge adjustments. Each row starts with the first integer weight followed by zero or more moves. A move contains the axis, a signed displacement in 1/64 px and the point indices. A weight alone resets the correction. The compiler checks point indices, bounds each move to 1/8 px and rejects corrections that affect named weights. The DirectWrite test allows at most 5% change in total coverage between adjacent integer weights from 200 through 900 at 9–32 px, in both slopes and both rendering modes at three horizontal phases.

After editing these values, run `python tests/operators.py` on Windows. Check the 12 and 13 px plus and the 20 px not-equal sign at weight 350 in both slopes. Also compare adjacent integer weights in grayscale and RGB when changing a transition.

After changing outlines or hint programs, compare both strategies in Windows DirectWrite. NumPy is needed only for calibration. These optional commands write to the ignored build folder.

```sh
python tools/build.py --weight-hints original --output build/original
python tools/build.py --weight-hints blended --output build/blended
python tests/fit_weights.py build/original/fonts/variable build/blended/fonts/variable
```

Review the candidate in `build/weight-sizes.json` against the source selection. The fitter compares every adjacent integer weight in each interval at phase zero. It chooses interpolation only if the sum of squared percentage changes falls, the largest absolute change increases by at most 0.5 percentage points, and three counts do not rise. These are all changes above 5% in magnitude, decreases exceeding 5%, and changes above 5% right next to a master. Inspect the affected text before adopting a new selection. Rebuild normally and repeat the tests.

## Release packages

Update the version in tools/build.py, rebuild the family and add a matching heading to CHANGELOG.md. Run the full checks. Preview the release assets with `python tools/package.py v1.018`, using the intended tag. The script stops unless the family is complete: 20 fonts in Desktop, 20 in Web and 40 in Complete, all with the tagged version. Inspect the three ZIP files, SHA256SUMS.txt and notes.md in build/release.

Pushing a new version tag triggers publication after every check passes. On Windows, the rebuild, family tests and all-glyph comparison run concurrently. The tests use the committed fonts and the rebuild must reproduce them byte for byte. CoreText runs on macOS. Linux runs separate FontBakery jobs for static and variable fonts, with the core warning and scaling tests in the variable job. Use a new tag for each release. The stable download links in the README depend on the three archive names. The Complete archive includes the local specimen and both formats.

## Previous versions

The [1.003 package](https://github.com/Dyseugenian/lumeo-sans-font/tree/64f7998d3600951ba671e2a617111300a4e0e993/fonts) includes the earlier drawings of the variable family and all 18 static styles. For the historical experiments, see [the archived development tree](https://github.com/Dyseugenian/lumeo-sans-font/tree/492bc836b4e213b47e30b75db97d5cce71579bd3/lab). Use Git tags to retrieve individual snapshots without switching branches.

```sh
git archive --format=zip --output=../lumeo-1.003.zip v1.003 fonts web OFL.txt
git archive --format=zip --output=../lumeo-1.013.zip v1.013 lab/1.013
```

## Design source

Lumeo Sans is an independent modification of [Inter v4.1](https://github.com/rsms/inter/releases/tag/v4.1), based on InterVariable.ttf and InterVariable-Italic.ttf (internal version 4.001, git-9221beed3). Changes include letter proportions, spacing, alternate glyphs and TrueType hinting.

## README artwork

Run `python tools/dev.py artwork` after building the fonts. The local `verify --package` and `check --package` commands also refresh the artwork after tests pass. They use the test dependencies and a temporary Chrome profile. Set `LUMEO_CHROME` to override the browser path.

- Edit [artwork.json](../tools/artwork.json) for the bilingual samples, values and cover copy. Keep the existing row counts and adjust the README alt text if the examples change.
- Edit [artwork.py](../tools/artwork.py) for layout, colors and typography. It shapes the current static TTFs with HarfBuzz and draws the outlines directly into the cover and usage SVGs.
- Keep the low-DPI panel as a PNG. Chrome renders Regular at 20, 15 and 10 pixels. Each timestamp crop is enlarged to the same scale without interpolation. Separate SVG pixel rectangles lose strokes when GitHub resizes the image.

Review the three README images at native size and README width. The same command also generates [social-preview.png](social-preview.png) at 1280 × 640 without the release number. GitHub stores the social preview separately in repository settings. Commit updated images with the font changes. The release workflow packages the committed fonts and leaves the README artwork outside the ZIPs.

## Offline specimen comparisons

Open `examples/index.html#comparison` to compare the current variable build with
the last revision before text compression (`7133251b`, parent of `6c031b10`).
Run `python tools/comparison.py` once with that commit available locally.
For additional references, pass paths to original variable TTFs in the same command.

```sh
python tools/comparison.py --inter InterVariable.ttf --inter-italic InterVariable-Italic.ttf --roboto Roboto.ttf --roboto-italic Roboto-Italic.ttf --golos GolosText.ttf
```

Inter and Roboto use 100–900 upright and italic. Golos Text uses 400–900
upright. Segoe UI uses the nearest installed Windows face from the standard
family. The preview labels weight and style substitutions. Reference files
stay in ignored `build/comparison/` and are excluded from releases.

## Reviewing small-size changes

Use `python tools/dev.py verify` for the whole family. On Windows it runs
the expanded [legibility checks](../tests/README.md#small-size-legibility-review)
through `tests/check.py`. Raster suites run to completion so a failure in
one suite does not hide independent findings from others. Inspect the
failed test names in `build/dev/check.log`, the individual samples in
`build/legibility.json` and the measured letter steps in `build/weight-steps.csv`.

The following hint profiles use distances in 1/64 pixel units.

- `sources/hinting/small-operators.json` groups changes by slope, glyph
  and pixel size. Each row starts at the specified integer weight. Its
  remaining values adjust the contour separation, bar position and edge.
  The last value controls bar thickness for division or horizontal position
  of the chevron for the comparison signs. The table is shared by the
  static and variable builds.
- `sources/hinting/letter-steps.json` lists intermediate variable weights
  by slope, character and pixel size. Each adjustment specifies the axis
  (0 for vertical, 1 for horizontal), distance, then point indices.
  A row containing only a weight ends the adjustment. Named instances
  are protected. Review point order after any change in topology.
- [Text steps](../sources/hinting/text-steps.json) apply the same relative
  moves after the weight cap and optical fits. Each move is bounded to
  8 units of 1/64 px.
- [Fractional steps](../sources/hinting/fractional-steps.json) run immediately
  before the text steps on the antialiased grid reporting interpreter version
  42. This is the DirectWrite configuration used for calibration. The patched
  FreeType interpreter reports 40 and keeps its native stem fit. Each glyph
  records contour ends and separate grayscale and RGB settings by ppem.
  A ramp lists the first affected weight, X point indices, Y point indices
  and one list of absolute positions per weight in 1/64 px, X first. The
  opposite side of each i or l stem remains fixed during an edge transition.
  A switch ending at weight W reconciles a native rounding change during
  W−1 to W. Each entry gives the axis, two adjacent grid coordinates and
  point indices. Move a point only if it rounded to the other endpoint.
  The proportional and tabular 4 have different grid coordinates.
  Review these fits after changes to the outlines, axis mapping or earlier
  hint programs. Keep the named weights and monochrome masks unchanged.
- [Reading steps](../sources/hinting/reading-steps.json) use the same ramp
  format and interpreter gate after the relative text moves. These absolute
  positions control the final grid for both forms of 1 and 4, upright f,
  i and l, and the en and em dashes. The proportional 1 has a single
  contour. Its tabular counterpart has a separate foot, so the two forms
  use independent point indices and transition weights. Review the stem
  and foot together where their grid changes coincide.
  Upright i and l share stem positions with
  different point orders. Keep the dot of i out of the stem adjustments.
  Both numeric forms of each dash inherit the prose outline. Where the
  prose fit would disturb a stable numeric bar, the numeric profile holds
  its previous height. The numeric and tabular forms share a vertical fit.
  Keep their X coordinates independent so the tabular end insets survive.
  The upright 10 ppem dollar fit adjusts the right edge of the stem in
  grayscale. The 21 ppem numeric en dash has separate grayscale and RGB
  ramps. A sample can specify `values` and `hold_at` instead of a bare
  coordinate list. The latter gives the axis (0 for Y, 1 for X), point
  index and fitted coordinate in 1/64 px. While the point still has that
  coordinate, reuse the preceding sample. This keeps the grayscale dash
  transition near weight 293 in step with native rounding in 11–14.

- [Dot heights](../sources/hinting/dot-heights.json) give the bottom of
  the dot above the baseline in 1/64 px for each size from 9 to 32 ppem.
  Columns follow weights 200 through 900 in steps of 100. Thin shares the
  ExtraLight fit. The heavy columns repeat the small-size cap where it
  applies. Each pair uses its own fitted i as a reference, with extra
  clearance where the dot approached the stem. The italic override keeps
  the 9 ppem Regular top on its existing grid. Above 32 ppem the original
  scaled bottom is shared within each pair. Move the whole dot vertically
  after the stem fit. Keep the square dots and Cyrillic forms independent
  of the round Latin pair. Check the exact fitted heights in FreeType and
  the visible gap and ink centers in DirectWrite, including fractional
  weights. At 17 px Regular also compare both dots with h and k in hijk.

- [details.json](../sources/hinting/details.json) separates small openings,
  paired strokes and quotation marks at selected sizes from 9 to 18 ppem.
  Each character records the expected contour endpoints and point groups.
  The first value of a group selects the axis (0 for y, 1 for x). The rest
  are point indices. Each weight row in `sizes` holds one signed displacement
  per group in that order. Include zero rows at the boundaries of a fit.
  Nonzero named weights need explicit rows. The variable program interpolates
  between adjacent rows and shares the 200 row with the Thin face.
  Optional `steps` use the same row format as `letter-steps.json`. They
  may move a point once per axis and must be inactive every 50 weight units.
  The optional `quarters` rows further adjust the fit on a quarter-weight
  grid. Each row starts at the first affected sample. For example, a row
  at 298 takes effect halfway between 297.75 and 298. A weight-only row
  ends the correction. These offsets are added to the interpolated fit and
  the integer `steps` pass. All three passes use the same weight coordinate.
  [detail_fit.py](../tools/detail_fit.py) applies these shifts after grid
  fitting in antialiased modes. It leaves the weight axis, default outlines
  and advance widths alone.

Inspect text and numeric contexts, including the tabular variants. A stable
ink sum alone can hide a flat approximation sign or a closed counter.
