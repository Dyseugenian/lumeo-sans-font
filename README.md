![Lumeo Sans — Smooth curves. Clear text. Latin and Cyrillic, 100–900.](docs/cover.svg)

# Lumeo Sans

A free, open-source sans serif font for Latin and Cyrillic interfaces. Lumeo Sans pairs open letterforms with TrueType hinting for small text on low-DPI screens. Choose from nine weights with matching italics, or set any weight from 100 to 900 in the two variable fonts.

[**Download the complete family**](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Complete.zip) · [Desktop TTF](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Desktop.zip) · [Web WOFF2](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Web.zip) · [Release notes](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest)

## Type in use

![Northern lights and Северное сияние in upright and italic, followed by a bilingual timetable, prices, temperatures, percentages, currencies and mathematical signs.](docs/usage.svg)

Use proportional digits in running text and **tabular figures** for clocks, prices and tables. Each tabular digit occupies the same width, so the columns stay aligned as values change.

## Small text on screen

[![Lumeo Sans Regular at 100, 75 and 50 DPI. Gate 3 and Выход 3 appear at 20, 15 and 10 pixels, alongside enlarged Latin, Cyrillic and numeric samples.](docs/density.svg)](docs/density.svg)

[Open at native size](docs/density.svg) to inspect the pixels. Each row simulates the same 14.4 pt text at a different density. The samples use Windows DirectWrite coverage averaged to grayscale. The right column enlarges each pixel three times. Display scaling and smoothing can change the result on your screen.

## Get started

**Try it offline.** Extract the Complete download and open `examples/index.html`. Type your own text, adjust the weight and size, and switch between light and dark backgrounds.

**Desktop.** Install the styles you need from [fonts/static](fonts/static), or install both [variable fonts](fonts/variable) and select **Lumeo Sans Variable** in your app.

**Web.** Copy [web/variable](web/variable) into your project and keep the WOFF2 files beside the stylesheet.

```html
<link rel="stylesheet" href="./web/variable/variable.css">
<style>
  body { font: 400 1rem/1.5 "Lumeo Sans Variable", sans-serif; }
  time, .price { font-variant-numeric: tabular-nums; }
</style>
```

## License

Lumeo Sans is an independent adaptation of [Inter 4.1](https://github.com/rsms/inter/releases/tag/v4.1), distributed under the [SIL Open Font License 1.1](OFL.txt). Keep the copyright notice and license with redistributed fonts.

Copyright (c) 2016 The Inter Project Authors ([rsms/inter](https://github.com/rsms/inter)).

[Build guide](docs/build.md) · [Rendering tests](tests/README.md) · [Changelog](CHANGELOG.md) · [Report an issue](https://github.com/Dyseugenian/lumeo-sans-font/issues/new/choose)
