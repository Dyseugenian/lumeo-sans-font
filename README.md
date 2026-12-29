![Lumeo Sans — Smooth curves. Clear text. Latin and Cyrillic, 100–900.](docs/cover.svg)

# Lumeo Sans

Lumeo Sans is a free, open-source **Latin and Cyrillic typeface** for apps and the web. It’s designed for screens where space is tight and small details matter, from a phone’s navigation menu to a dashboard full of changing prices.

Compact proportions leave room for longer labels at the same text size. Open letterforms keep the spaces inside letters clear, and Latin and Cyrillic share a consistent rhythm and visual weight. That makes it easier to switch languages or set both scripts side by side in the same layout.

Choose from **18 static styles** or **two variable fonts**, one upright and one italic. Both variable fonts let you fine-tune the weight from Thin to Black. In supporting apps, **optical sizing** keeps small text open and brings letters closer together in large headings.

[**Download the complete family**](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Complete.zip) · [Desktop TTF](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Desktop.zip) · [Web WOFF2](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Web.zip) · [Release notes](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest)

## Type in use

The variable fonts can fit a heading into less space without shrinking the type. In Regular, for example, *Departures* and *Отправление* each take about 4% less width at the display setting than at the text setting.

![Night train and Ночной поезд in upright and italic, with matching English and Russian passages, train times, fares, measurements and symbols.](docs/usage.svg)

Use proportional figures in running text, where each digit takes the space its shape needs. Switch to **tabular figures** for clocks, price lists and tables. Every digit then has the same width, so `11:11` and `08:45` line up and the surrounding text stays in place as the time changes.

## Small text on screen

On low-resolution screens, a single pixel can close the gap between two strokes. In apps that support TrueType hinting, Lumeo adjusts how strokes sit on the pixel grid and eases the weight of bold text at very small sizes. This helps keep the gaps open without changing the width of the line.

[![Lumeo Sans Regular at 100, 75 and 50 DPI. Gate and Выход appear at 20, 15 and 10 pixels alongside magnified views of 06:45.](docs/density.png)](docs/density.png)

[View the small-text examples at full size](docs/density.png).

## Get started

**Try it offline.** Extract the Complete download and open `examples/index.html`. Explore the character map, try longer passages or type your own text. Adjust size, weight and theme. [Side-by-side comparisons](docs/build.md#offline-specimen-comparisons) use separate reference fonts.

**Desktop.** Install the styles you need from [fonts/static](fonts/static), or install both [variable fonts](fonts/variable) and select **Lumeo Sans Variable** in your app.

**Web.** Copy [web/variable](web/variable) into your project and keep the WOFF2 files beside the stylesheet.

```html
<link rel="stylesheet" href="./web/variable/variable.css">
<style>
  body {
    font: 400 1rem/1.5 "Lumeo Sans Variable", sans-serif;
    font-optical-sizing: auto;
  }
  time, .price { font-variant-numeric: tabular-nums; }
</style>
```

See the [optical sizing guide](docs/build.md#optical-sizing) for more options.

## License

Lumeo Sans is an independent adaptation of [Inter 4.1](https://github.com/rsms/inter/releases/tag/v4.1), distributed under the [SIL Open Font License 1.1](OFL.txt). Keep the copyright notice and license with redistributed fonts.

Copyright (c) 2016 The Inter Project Authors ([rsms/inter](https://github.com/rsms/inter)).

[Build guide](docs/build.md) · [Rendering tests](tests/README.md) · [Changelog](CHANGELOG.md) · [Report an issue](https://github.com/Dyseugenian/lumeo-sans-font/issues/new/choose)
