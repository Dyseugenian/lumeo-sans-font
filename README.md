# LUMEO Sans Font

**Clarity at every pixel.**

Lumeo Sans is a free, open-source **variable and static UI font** based on [Inter](https://github.com/rsms/inter). It supports Latin and Cyrillic, with TrueType hinting for small text on Windows. Both families include upright and italic styles in TTF and WOFF2.

![LUMEO Sans Font — Latin and Cyrillic type specimen in regular, bold and italic](docs/specimen.png)

[Static TTF](fonts/static/) · [Variable TTF](fonts/variable/) · [Web fonts](web/) · [Try it locally](#try-it-without-installing) · [DirectWrite tests](#static-and-variable-rendering) · [OFL 1.1](OFL.txt)

**Version 1.003** adds 12 case counterparts and updates Windows metrics and hinting settings. See the [changelog](CHANGELOG.md) and [validation results](tests/validation.md).

## Choose a family

| Family | Desktop | Web | Weights |
| --- | --- | --- | --- |
| **Lumeo Sans** | [18 TTF files](fonts/static/) | [Static CSS](web/static/static.css) | 100–900 in steps of 100 |
| **Lumeo Sans Variable** | [2 TTF files](fonts/variable/) | [Variable CSS](web/variable/variable.css) | Continuous `wght` axis from 100 to 900 |

Both families include upright and italic styles with TrueType hinting. Start with **Regular 400** for body text or **Medium 500** for small controls. Choose the variable family to try a weight between those two, such as **450**.

### Try it without installing

Download the repository using **Code → Download ZIP**, extract it, then open [`examples/index.html`](examples/index.html) in a browser. Keep the `web` folder alongside `examples`. The specimen loads the fonts locally.

Edit the sample text, switch backgrounds and try these details at 12–16 px.

| Sample | What to look for |
| --- | --- |
| `Illinois · ID 1Il` | Short bars on the capital I help distinguish it from lowercase l and the digit 1. |
| `Зал № 303` | The digit 3 has a different upper stroke from the Cyrillic capital З. |
| `Ёлка · Йошкар-Ола · ij` | Extra clearance separates dots and accents from the letters below. |
| `Белые облака плывут` | Lumeo Sans opens up the spaces inside ы and в while preserving their advance widths. |

## Install on Windows

1. Open [`fonts/static`](fonts/static/) or [`fonts/variable`](fonts/variable/).
2. Select the TTF files, right-click and choose **Install**.
3. Reopen your app and select the family by its full name.

Look for **Lumeo Sans** or **Lumeo Sans Variable** in your font picker. The two families have distinct names and can coexist with Inter. Installing the fonts leaves Windows interface settings unchanged.

## Use on the web

Copy the [`web`](web/) directory next to your HTML file. The CSS files use relative paths, so keep each stylesheet together with its WOFF2 files.

### Variable text and italic captions

```html
<link rel="stylesheet" href="./web/variable/variable.css">
<style>
  body {
    font-family: "Lumeo Sans Variable", system-ui, sans-serif;
    font-size: 16px;
    font-weight: 450;
    line-height: 1.5;
  }
  .caption {
    font-size: 14px;
    font-weight: 525;
    font-style: italic;
  }
</style>

<p>Daylight · <span lang="ru">Дневной свет</span></p>
<p class="caption">Soft light on the page</p>
```

### Static interface labels

```html
<link rel="stylesheet" href="./web/static/static.css">
<style>
  .page-number {
    font: 500 14px/1.4 "Lumeo Sans", system-ui, sans-serif;
    font-variant-numeric: tabular-nums;
  }
</style>

<span class="page-number" lang="ru">Страница 12 из 48</span>
```

## Rendering in 1.003

The upright fonts cover 2,876 Unicode mappings and italics cover 2,840. New letters include **Ǆ ⱥ ⱦ Ɥ Ɦ Ɪ Ɬ Ʝ ͷ ϻ Ԯ ⅎ**. The new release preserves existing letter outlines and TrueType instruction programs.

At the eleven integer pixel sizes tested in DirectWrite, all 1,168,200 shared cases matched 1.002 exactly. Fractional sizes can look slightly heavier or lighter because the TrueType scaler now uses integer PPEM for hinting. See the [comparison](docs/comparison-1.003.png) and [test conditions](tests/validation.md).

## Static and variable rendering

![DirectWrite comparison of static and variable Lumeo Sans at 14 px in Regular, Medium, Bold and Italic](docs/directwrite.png)

In the 1.001 Windows DirectWrite test, all **288 pairs** of static and variable samples produced identical RGB pixels. Each sample included 262 distinct test characters and two lines of text. The comparison used glyph runs with natural measuring and grid fitting enabled.

| Test parameter | Values |
| --- | --- |
| Font size | 11, 12, 13, 14, 15, 16, 18 and 24 px |
| Weight | 100 through 900 in steps of 100 |
| Style and background | Upright and italic, each on light and dark backgrounds |
| Rendering | RGB ClearType at 50%, gamma 1.8, enhanced contrast 1.0 |

The [results file](tests/directwrite.csv) records each comparison. A value of 1 in `dark` or `italic` enables that setting. The `different_pixels` column counts pixels that differed between the two images.

These results apply to the tested settings and nine shared weights. Intermediate weights have no static counterpart. Browsers and other applications may render the same files differently.

### Full glyph comparison

Lumeo Sans 1.001 includes 2,864 Unicode mappings in upright styles and 2,828 in italics. We rendered each mapping separately, then checked the remaining glyphs by index, including alternates and components. The test used the settings above plus 10, 20 and 32 px. All **1,168,200 static and variable pairs** matched pixel for pixel in DirectWrite.

The [glyph report](tests/glyphs.csv) also compares the previous Google Fonts build (1.000) with 1.001. Of 1,166,616 shared cases, 3,410 changed. Among the English and Russian alphabets and ASCII digits, only lowercase Cyrillic **э** changed. No previously visible glyph disappeared or lost all its intermediate edge colors. These checks cover isolated glyphs at integer origins. They do not evaluate kerning, shaping, or every possible display configuration.

Each row groups one weight, style, size and background. `total` includes unencoded glyphs. `variable_diff` and `old_variable_diff` count static versus variable mismatches within each version. `changed`, `lost` and `lost_edges` count differences, disappearances and complete loss of edge shading across versions. `diff_pixels` counts changed RGB pixels and `old_ink` counts non-background pixels in the previous version. The `core` columns cover the two alphabets and digits, with maximum channel differences on a 0–255 scale.

## Credits and license

Lumeo Sans is an independent modification of [Inter v4.1](https://github.com/rsms/inter/releases/tag/v4.1) using the official InterVariable.ttf and InterVariable-Italic.ttf files (internal version 4.001, git-9221beed3). The changes include adjusted letter proportions, alternate glyphs, spacing corrections and TrueType hinting. This repository contains the built fonts, web stylesheets, examples and test results.

Copyright (c) 2016 The Inter Project Authors ([rsms/inter](https://github.com/rsms/inter)).

The fonts are distributed under the [SIL Open Font License 1.1](OFL.txt). Keep the copyright notice and license with redistributed copies.

