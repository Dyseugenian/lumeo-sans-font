# Changelog

## Unreleased

- Aligned the dots of Latin i and j, their square-dot alternates and
  Cyrillic і and ј in upright and italic text. Preserved the gap above
  each stem at small sizes.

- Smoothed changes in the dollar stem at 10 px and the numeric en dash
  at 21 px as font weight changes in DirectWrite. Added fractional-weight
  checks for prices and ranges in both figure styles.

- Smoothed changes in the stem and foot of proportional and tabular 1
  at intermediate weights in DirectWrite. Added fractional-weight checks
  for repeated digits in clocks and prices.

- Stabilized the stems of upright i and l and the thickness and position
  of en dashes in text and numeric ranges at intermediate weights in
  DirectWrite. Added fractional-weight checks for the dot gap, sideways
  movement and both proportional and tabular ranges.
- Smoothed the crossbar of 4, the stem of upright f and the thickness
  and position of em dashes as weight changes in small DirectWrite text.
  Added fractional-weight checks for prose, numeric and tabular dashes.
- Separated accents, crossbars and descenders in heavy text, including
  Nîmes, Îi place, БАРҒАН, ҚОҒАМ and одједном.
- Gave the tabular em dash more clearance between digits in heavy
  antialiased text while keeping columns aligned.
- Smoothed intermediate weights in i, l, Б, И, Й, Ц and both forms of 4
  at small sizes. Added fractional-weight checks for sudden changes in
  stroke darkness and horizontal position.
- Applied the same extra letter spacing to stylistic alternates and
  their accented forms.

- Narrowed Latin and Cyrillic letterforms while preserving their heights.
  With kerning enabled, consecutive letters gain 10 units of space
  (about 0.005 em). Word spaces and tabular digit widths stay fixed.
- Set the specimen's reading and sample line height to 1.45. The font's
  built-in line metrics stay unchanged.
- Kept the italic tabular en dash clear of 0 in heavy text at fractional
  pixel positions without changing the column widths.
- Improved separation in кт near Black and in italic кл and @o without
  changing word widths. Added room on both sides of the text dash after
  tabular 6 in strings such as №6–б. Numeric ranges keep their fixed columns.
- Separated adjacent tabular 4s and numeric en dashes in heavy upright
  text without changing digit widths. Added room in кл and before the
  ordinary dash in mixed strings like 66–б near Black.
- Lowered the round dot of i by up to one pixel in antialiased text at
  16–18 px so it sits closer to the top of l in words like linux-like.
  Thin and ExtraLight keep their original dot position.
- Strengthened the upper curve of б at 14–21 px where it looked lighter
  than the bowl. The tip and the opening below the curve stay in place.
- Gave ят more room in words such as заняться and занятия. The extra
  spacing tapers off as the variable fonts approach display size.
- Balanced the two openings of lowercase Cyrillic в in upright and italic
  screen text from 16 px. At larger optical sizes the middle stroke gains
  weight and the notch between the curves becomes shallower.

## 1.021

- Both variable fonts now support optical sizing from 16 to 48. Text
  stays open through optical size 18 and tightens at larger sizes.
  The specimen includes automatic sizing and a text-size comparison.
  Proportional text may reflow. Tabular figures retain their widths.

- Improved the inner tail of Q, the lower strokes of Ц and Щ, the curve
  of Ч and the balance of the bars in ¥ on screen. Added space in heavier
  text for tt, ft, ЩА and italic ЩД. This extra spacing fades to zero
  at optical size 32.

- Refined the lower loop of g, the flag of б and the joins of Ф.
  Improved the leg of 4, the openings of 6 and 9, and the stem of ₽.
  Smoothed the transitions between weights in both variable fonts.

- Improved small-size rendering of §, ы, й, quotation marks and the
  variants of the equals sign. Preserved the gap between paired bars
  and the separation of marks in crowded text.

- Added small-text spacing for қд, қл, дл, Дл, тт and repeated Latin I.
  The adjustment fades out by optical size 48. In heavier tabular text,
  facing braces shift only where neighboring digits leave room. At 12–18
  ppem, screen hints give the brace tips and range dashes extra clearance
  without changing column widths.

- Gave 22 proportional pairs more room around numeric ranges, decimal
  separators and currency or number prefixes. Above optical size 18,
  refined 17 more pairs in times, dates, rates and prices. In heavier
  display styles, adjacent tabular braces move within their cells to
  clear each other and dashes. Digit advances remain unchanged.

- Adjusted kerning for 15 accented pairs, including ЇЇ, Уї, dî and îl,
  in both slopes. Above optical size 18, 18 more pairs gain clearance
  or close excess gaps, including ff, kw, кл, Уё, Гл and LY. Individual
  letter widths and outlines stay unchanged.

- Extended the bars of capital I in heavier weights, opened Latin e and
  Cyrillic е, ё and з, and gave the tail of g more clearance. Both slopes
  retain the text drawings through optical size 18. The display changes
  preserve letter widths, kerning and accent positions.

- Opened the tips of 6 and 9, widened the triangle in heavier 4s and
  lowered the second bar of ₽ at display sizes in upright and italic.
  The changes apply to both proportional and tabular figures above
  optical size 18, with no change to advances or kerning.

- Redrew the proportional and tabular 1 with an angled tip and a shorter,
  centered foot in every weight and both slopes. Preserved figure widths
  and adjusted small italic joins for grayscale, ClearType and monochrome.

- Tightened proportional digits, common currency signs, operators and
  punctuation to match the spacing of Latin and Cyrillic text. Preserved
  tabular digits and separators for clocks and prices. Text may reflow.

- Distinguished small circumflexes, carons, tildes and Greek breathings.
  Matched the fits of Å and Å and strengthened the dots in 9 px timestamps.
  Balanced Cyrillic stems and joins, opened small figures and the two bars
  of ₴, and stabilized the vertical placement of text operators and dashes.
  Extended the optical fits of @, ©, ® and ™ through 18 px.

- Fixed invalid contour references in case braces and enclosed symbols.
  Corrected composite origins in Roman numerals and rounding differences
  in small marks between static and variable faces.

- Kept the bars of Ħ, the openings in Ә and Ə and square Cyrillic dots
  clear at 10 ppem while retaining the common cap height. Distinguished
  Greek breathing marks in monochrome above weight 750.

- Aligned accented and other capitals with A–Z and А–Я at 10, 17 and
  25 ppem in all styles, including É, Ü, Ł, Ї, Ґ, Greek and Vietnamese.
  Aligned 25 rare letters and dotted alternates at 9–32 ppem. Added a
  height check for all of these capitals.

- Separated the bowl and stem of light ы at 13 and 14 ppem. Opened the
  upper curve of heavy monochrome € and aligned its bar ends. Refined
  small italic symbols, counters and diagonal joins at 13–15 ppem.

- Smoothed light variable Ы, ы and $ at 13–14 ppem, the italic Й accent
  and both widths of italic 4 at 14 ppem. Repaired monochrome joins and
  openings in small letters, figures and punctuation at 13–15 ppem.

- Opened small Cyrillic joins and dollar-sign counters at 13–15 ppem.
  Smoothed light variable weights of б and improved the separation of
  dots, terminals and small rings in monochrome text.
- Improved the openings of @ and ¢ and separated the two letters of ™
  at small sizes. Refined monochrome asterisks, digits and Cyrillic joins
  at 13–15 ppem. Added checks for collisions in email and trademark text.
- Smoothed 15 ppem variable weight changes in the hollow star, rupee,
  arrows, question mark, tilde, membership sign, ¾ and Cyrillic б and в.
- Separated crowded quotation marks and the details of ©, ®, № and ‰
  at 13–15 ppem. Refined small monochrome letters, italic ® and RGB
  rendering of ‰, %, ¢ and ® at 10–12 ppem. Added an independent RGB
  comparison and a focused check for symbol spacing and openings.
- Improved the separation of quotation marks, the numero sign, percentages
  and circled symbols at 10–12 ppem. Refined selected monochrome Latin
  and Cyrillic letters and expanded browser and weight checks.
- Opened crowded 9 ppem symbols including « », №, %, ‰ and ©. Adjusted
  monochrome quotes and circled marks and checked adjacent weights.
- Stabilized small punctuation, currency signs and variable weight
  transitions. Separated crowded strokes in selected Cyrillic letters,
  quotes and symbols in grayscale, ClearType and monochrome rendering.
- Adjusted small upright s, S, Э, э and З and the bowls of 3. Refined
  selected currency and math symbols at 9 px and added checks for
  misplaced strokes and stray pixels.

- Added a size-dependent weight ceiling to the TrueType hints for static
  and variable fonts. Heavy styles retain their layout widths at 1–12 ppem.

## 1.020

- Tightened Latin and Cyrillic spacing while keeping word spaces unchanged. Existing layouts may wrap differently.
- Improved small-size rendering of digits, Cyrillic letters, quotation marks, currency signs and math operators. Refined monochrome rendering in Regular.
- Smoothed transitions between variable weights, including fractional weights. Both variable fonts retain the 100–900 range. Thin and ExtraLight now share the same drawing so fine strokes stay visible.
- Expanded the offline specimen with longer English and Russian passages, a character map and side-by-side comparisons using separately supplied reference fonts.
- Added automated checks for shape regressions and abrupt changes in stroke coverage in grayscale and ClearType.

## 1.019

- Added ≡, ∼, ≪, ≫ and ∝. Resized ⊕, ⊖, ⊗ and ⊘ for inline formulas.
- Opened the gap in ± and adjusted its hinting at small sizes.

## 1.018

- The family now includes nine weights from Thin to Black, each with an italic, plus two variable fonts covering weights 100–900.
- Time separators, math operators and dashes align more closely with digits. Thin horizontal bars and division dots stay visible at small sizes.
- Adjusted spacing for Latin and Cyrillic pairs such as ff, Ty, Гт and Ту. Text may wrap differently, especially in heavier weights.
- Refined Cyrillic в, ы and Ы, the counters in В, B and 8, and the diagonals of Thin and Thin Italic. Increased the minimum stroke weight in Thin.
- Smoothed weight changes in the variable fonts, including ы and ф at 9 px.
- The offline specimen lets you compare Latin and Cyrillic, explore the character map and try your own text in light and dark modes.
- Added checks for numeric alignment, overlapping pairs and static versus variable rendering across the family.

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
