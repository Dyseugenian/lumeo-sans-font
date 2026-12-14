# LUMEO Sans 1.003 validation

## Rendering compared with 1.002

| Check | Result |
| --- | --- |
| OpenType Sanitizer 9.2.0 | All 20 TTFs and 20 WOFF2s accepted |
| fontTools | Original glyph coordinates, advances and hint programs preserved |
| HarfBuzz | 380 existing shaping cases matched the previous release |
| DirectWrite at integer sizes | 1,168,200 shared cases, zero RGB differences |
| DirectWrite at fractional sizes | 419,254 of 424,800 shared cases changed |
| DirectWrite static versus variable | 1,599,480 cases including new glyphs, zero mismatches |
| Chrome | All 40 files loaded. Static and variable TTFs matched their WOFF2 equivalents in 238 canvas comparisons per device scale. |

[File checks](validation.csv) · [DirectWrite results](regression-1.003.csv) · [Chrome results](chrome-1.003.csv) · [Visual comparison](../docs/comparison-1.003.png)

DirectWrite tests covered each Unicode mapping and all remaining glyphs by index. Each case used one style, weight, size and background. The test used both styles, weights 100 to 900 in steps of 100, light and dark backgrounds, natural measuring, grid fitting, RGB ClearType at 50%, gamma 1.8 and enhanced contrast 1.0. Integer sizes were 10, 11, 12, 13, 14, 15, 16, 18, 20, 24 and 32 px. Fractional sizes were 12.5, 13.33, 14.5 and 15.75 px.

The head table now requests integer PPEM for scaler math. The amount of ink changed at fractional sizes. No previously visible glyph disappeared or lost all intermediate edge shading. These checks do not establish a subjective preference. The 12 new letters use interpolated outlines without dedicated glyph instructions. Their advance widths matched across static and variable styles. The two enclosing marks left the base letter advance unchanged in HarfBuzz.

Chrome tested 100%, 125%, 150% and 200% device scales. The canvas comparison included intermediate weights 325, 425, 475 and 550. Measured HTML line widths and heights were unchanged. A separate screenshot test compared Regular on light and dark backgrounds in the DOM. The CSV counts pixels with intermediate colors as shaded. At 125%, for example, 14 CSS px maps to 17.5 device pixels and can look different. Older software using Windows clipping bounds for line spacing can also show taller lines.

## FontBakery

[Universal profile results](fontbakery.csv) cover offline checks using FontBakery 1.1.0. The two font families were also checked separately for naming, directory and axis consistency. The five previously failing checks cover base widths, case counterparts, Windows bounds, integer PPEM and underline thickness. All five pass in both families. The combined run reported four failures because it treated two separately named families in different directories as one family with one axis configuration. The applicable checks passed when run per family. The report includes both runs and 142 warning occurrences from the combined run, including mark placement, contour checks and mathematical symbol widths.

## Previous reports

[1.002 regression](regression-1.002.csv) · [1.001 glyph comparison](glyphs.csv) · [1.001 sample lines](directwrite.csv)
