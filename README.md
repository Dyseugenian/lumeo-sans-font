![Lumeo Sans — open source typeface for Latin and Cyrillic](docs/cover.svg)

# Lumeo Sans Font

[![Latest release](https://img.shields.io/github/v/release/Dyseugenian/lumeo-sans-font?label=Release&color=323ae1)](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest)
[![Font checks](https://github.com/Dyseugenian/lumeo-sans-font/actions/workflows/fonts.yml/badge.svg?branch=main)](https://github.com/Dyseugenian/lumeo-sans-font/actions/workflows/fonts.yml)
[![License OFL 1.1](https://img.shields.io/badge/License-OFL%201.1-323ae1)](OFL.txt)

**Lumeo Sans is a free, open-source UI font for Windows and the web.** Smooth curves and balanced spacing bring Latin and Cyrillic together in one sans serif family, from compact menus to large headings. Its TrueType hinting is tuned for low-DPI monitors, where a single pixel can change the shape of a letter.

[**Download Lumeo Sans**](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Complete.zip) · [Desktop TTF](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Desktop.zip) · [Web WOFF2](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Web.zip) · [All releases](https://github.com/Dyseugenian/lumeo-sans-font/releases)

## Designed for everyday interfaces

![Lumeo Sans in a light calendar and a dark storage dashboard with English and Russian labels](docs/usage.png)

**Small labels that hold their shape.** A timestamp, a menu item and a line of chat all need to stay legible in a tight space. Lumeo Sans uses a shared pixel grid to keep stems level and letter heights consistent across a line.

**Latin and Cyrillic that sit well together.** Lumeo Sans builds on [Inter](https://github.com/rsms/inter) with adjusted proportions, spacing and redrawn Cyrillic forms. Look at the open shapes in `Этаж` and the different silhouettes of the letter З and the digit 3 in `Зал 3`.

**Numbers that stay in place.** OpenType tabular figures give every digit the same width, so a timer can tick from 11:59 to 12:00 without shifting the text beside it. Proportional figures, a slashed zero and fractions are also available.

## Small text on low-DPI screens

At 100% Windows scaling, the lowercase н in a 12 px label is only seven pixels tall in our DirectWrite tests. TrueType hinting helps its neighbors line up at that size. Try Regular for running text or Medium for small controls on both standard and high-DPI displays.

[![Lumeo Sans Regular at 12, 13, 14 and 16 pixels on light and dark backgrounds](docs/actual.png)](docs/actual.png)

[View the original at 100%](docs/actual.png) to see the browser sample without resizing. Font smoothing depends on the app, display scaling and rendering settings.

We check letter and digit alignment in **Windows DirectWrite** at every whole-pixel size from **9 to 32 px**, across all 18 static styles. Each variable font renders its nine named weights exactly like the static files. [See how the grid test works](tests/README.md).

## Nine weights, upright and italic

![All nine weights of Lumeo Sans in English and Russian, upright and italic](docs/weights.png)

| Weight | Where to start | Upright | Italic |
| --- | --- | --- | --- |
| Thin 100 | Large display text | [TTF](fonts/static/LumeoSans-Thin.ttf) · [WOFF2](web/static/LumeoSans-Thin.woff2) | [TTF](fonts/static/LumeoSans-ThinItalic.ttf) · [WOFF2](web/static/LumeoSans-ThinItalic.woff2) |
| ExtraLight 200 | Large headings | [TTF](fonts/static/LumeoSans-ExtraLight.ttf) · [WOFF2](web/static/LumeoSans-ExtraLight.woff2) | [TTF](fonts/static/LumeoSans-ExtraLightItalic.ttf) · [WOFF2](web/static/LumeoSans-ExtraLightItalic.woff2) |
| Light 300 | Headings and large figures | [TTF](fonts/static/LumeoSans-Light.ttf) · [WOFF2](web/static/LumeoSans-Light.woff2) | [TTF](fonts/static/LumeoSans-LightItalic.ttf) · [WOFF2](web/static/LumeoSans-LightItalic.woff2) |
| Regular 400 | Messages and body text at 14–18 px | [TTF](fonts/static/LumeoSans-Regular.ttf) · [WOFF2](web/static/LumeoSans-Regular.woff2) | [TTF](fonts/static/LumeoSans-Italic.ttf) · [WOFF2](web/static/LumeoSans-Italic.woff2) |
| Medium 500 | Toolbars and navigation at 12–14 px | [TTF](fonts/static/LumeoSans-Medium.ttf) · [WOFF2](web/static/LumeoSans-Medium.woff2) | [TTF](fonts/static/LumeoSans-MediumItalic.ttf) · [WOFF2](web/static/LumeoSans-MediumItalic.woff2) |
| SemiBold 600 | Buttons, tabs and table headers | [TTF](fonts/static/LumeoSans-SemiBold.ttf) · [WOFF2](web/static/LumeoSans-SemiBold.woff2) | [TTF](fonts/static/LumeoSans-SemiBoldItalic.ttf) · [WOFF2](web/static/LumeoSans-SemiBoldItalic.woff2) |
| Bold 700 | Titles, totals and key figures | [TTF](fonts/static/LumeoSans-Bold.ttf) · [WOFF2](web/static/LumeoSans-Bold.woff2) | [TTF](fonts/static/LumeoSans-BoldItalic.ttf) · [WOFF2](web/static/LumeoSans-BoldItalic.woff2) |
| ExtraBold 800 | Short headlines | [TTF](fonts/static/LumeoSans-ExtraBold.ttf) · [WOFF2](web/static/LumeoSans-ExtraBold.woff2) | [TTF](fonts/static/LumeoSans-ExtraBoldItalic.ttf) · [WOFF2](web/static/LumeoSans-ExtraBoldItalic.woff2) |
| Black 900 | Posters and single words | [TTF](fonts/static/LumeoSans-Black.ttf) · [WOFF2](web/static/LumeoSans-Black.woff2) | [TTF](fonts/static/LumeoSans-BlackItalic.ttf) · [WOFF2](web/static/LumeoSans-BlackItalic.woff2) |

Two variable fonts cover every weight from 100 to 900 in one file each. They install as **Lumeo Sans Variable**, next to the static family.

| Variable font | Axis | Desktop | Web |
| --- | --- | --- | --- |
| Variable Regular | `wght` 100–900 | [TTF](fonts/variable/LumeoSansVariable-Regular.ttf) | [WOFF2](web/variable/LumeoSansVariable-Regular.woff2) |
| Variable Italic | `wght` 100–900 | [TTF](fonts/variable/LumeoSansVariable-Italic.ttf) | [WOFF2](web/variable/LumeoSansVariable-Italic.woff2) |

## Try it locally

[Download the Complete package](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Complete.zip), extract it and open [examples/index.html](examples/index.html) in your browser. Type your own text, change the size and switch between light and dark mode. The specimen uses the bundled web fonts and works offline.

### Install on Windows

Open [fonts/static](fonts/static/), select the TTF files, right-click and choose **Install**. Reopen your app and select **Lumeo Sans** in its font picker.

### Self-host the web font

Copy [web/static](web/static/) into your project. Keep the WOFF2 files beside the stylesheet. The following example uses Regular for text, SemiBold for actions and tabular figures for times and prices.

```html
<link rel="stylesheet" href="./web/static/static.css">
<style>
  body { font: 400 16px/1.5 "Lumeo Sans", system-ui, sans-serif; }
  button { font: 600 14px/1.4 "Lumeo Sans", system-ui, sans-serif; }
  time, .price { font-variant-numeric: tabular-nums; }
</style>

<p><time>09:30</time> · Design review · <span lang="ru">Студия 3</span></p>
<button>Join meeting</button>
```

One static WOFF2 file is about 200 KB and one variable file about 900 KB. Use static files for up to four styles. For more styles or in-between weights, copy [web/variable](web/variable/) and link `variable.css`:

```html
<link rel="stylesheet" href="./web/variable/variable.css">
<style>
  body { font: 400 16px/1.5 "Lumeo Sans Variable", system-ui, sans-serif; }
  h1 { font-weight: 650; }
</style>
```

## License and credits

Lumeo Sans is an independent adaptation of [Inter v4.1](https://github.com/rsms/inter/releases/tag/v4.1). Lumeo Sans is distributed under the [SIL Open Font License 1.1](OFL.txt). Include the copyright notice and license when redistributing the fonts.

Copyright (c) 2016 The Inter Project Authors ([rsms/inter](https://github.com/rsms/inter)).

[Discussions](https://github.com/Dyseugenian/lumeo-sans-font/discussions) · [Report a problem](https://github.com/Dyseugenian/lumeo-sans-font/issues/new/choose) · [Build guide](docs/build.md) · [Rendering tests](tests/README.md) · [Changelog](CHANGELOG.md)
