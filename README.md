![Lumeo Sans — open source typeface for Latin and Cyrillic](docs/cover.png)

# Lumeo Sans Font

**Lumeo Sans is a free, open-source UI font for Windows and the web.** Designed for smooth, readable small text, it brings Latin and Cyrillic together in one sans serif family. Its TrueType hinting is tuned for low-DPI monitors, where a single pixel can change the shape of a letter.

[**Download Lumeo Sans (ZIP)**](https://github.com/Dyseugenian/lumeo-sans-font/archive/refs/heads/main.zip)　·　[Desktop fonts](fonts/static/)　·　[Web fonts](web/static/)　·　[Try it locally](#try-it-locally)

## Designed for everyday interfaces

![Lumeo Sans in a light calendar and a dark storage dashboard with English and Russian labels](docs/usage.png)

**Small labels that hold their shape.** A timestamp, a menu item and a line of chat all need to stay legible in a tight space. Lumeo Sans uses a shared pixel grid to keep stems level and letter heights consistent across a line.

**Latin and Cyrillic that sit well together.** Lumeo Sans builds on [Inter](https://github.com/rsms/inter) with adjusted proportions, spacing and redrawn Cyrillic forms. Look at the open shapes in `Этаж` and the different silhouettes of the letter З and the digit 3 in `Зал 3`.

**Numbers that stay in place.** OpenType tabular figures give every digit the same width, so a timer can tick from 11:59 to 12:00 without shifting the text beside it. Proportional figures, a slashed zero and fractions are also available.

## Small text on low-DPI screens

At 100% Windows scaling, the lowercase н in a 12 px label is only seven pixels tall in our DirectWrite tests. TrueType hinting helps its neighbors line up at that size. Try Regular for running text or Medium for small controls on both standard and high-DPI displays.

[![Lumeo Sans Regular at 12, 13, 14 and 16 pixels on light and dark backgrounds](docs/actual.png)](docs/actual.png)

[View the original at 100%](docs/actual.png) to see the browser sample without resizing. Font smoothing depends on the app, display scaling and rendering settings.

We check letter and digit alignment in **Windows DirectWrite** at every whole-pixel size from **9 to 32 px**, across all five styles. [See how the grid test works](tests/README.md).

## Five styles for one interface

![Regular, Italic, Medium, SemiBold and Bold in English and Russian](docs/weights.png)

| Style | Where to start | Desktop | Web |
| --- | --- | --- | --- |
| Regular 400 | Messages and body text at 14–18 px | [TTF](fonts/static/LumeoSans-Regular.ttf) | [WOFF2](web/static/LumeoSans-Regular.woff2) |
| Italic 400 | Captions, quotations and emphasis | [TTF](fonts/static/LumeoSans-Italic.ttf) | [WOFF2](web/static/LumeoSans-Italic.woff2) |
| Medium 500 | Toolbars and navigation at 12–14 px | [TTF](fonts/static/LumeoSans-Medium.ttf) | [WOFF2](web/static/LumeoSans-Medium.woff2) |
| SemiBold 600 | Buttons, tabs and table headers | [TTF](fonts/static/LumeoSans-SemiBold.ttf) | [WOFF2](web/static/LumeoSans-SemiBold.woff2) |
| Bold 700 | Titles, totals and key figures | [TTF](fonts/static/LumeoSans-Bold.ttf) | [WOFF2](web/static/LumeoSans-Bold.woff2) |

## Try it locally

[Download the repository](https://github.com/Dyseugenian/lumeo-sans-font/archive/refs/heads/main.zip), extract it and open [examples/index.html](examples/index.html) in your browser. Type your own text, change the size and switch between light and dark mode. The specimen uses the bundled web fonts and works offline.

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

## License and credits

Lumeo Sans is an independent adaptation of [Inter v4.1](https://github.com/rsms/inter/releases/tag/v4.1). Lumeo Sans is distributed under the [SIL Open Font License 1.1](OFL.txt). Include the copyright notice and license when redistributing the fonts.

Copyright (c) 2016 The Inter Project Authors ([rsms/inter](https://github.com/rsms/inter)).

[Build guide](docs/build.md) · [Rendering tests](tests/README.md) · [Changelog](CHANGELOG.md)
