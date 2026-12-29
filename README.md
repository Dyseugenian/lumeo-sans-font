![Lumeo Sans — Smooth curves. Clear text. Latin and Cyrillic, 100–900.](docs/cover.svg)

# Lumeo Sans

Lumeo Sans is a free, open-source **Latin and Cyrillic typeface** for apps and the web. Its compact proportions help long labels fit in narrow spaces, while open letterforms keep small text easy to read.

The family includes **18 static styles** and **two variable fonts**, with upright and italic designs from Thin to Black. The variable fonts adapt their spacing to the text size, from small interface labels to large headings.

[**Download the complete family**](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Complete.zip) · [Desktop TTF](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Desktop.zip) · [Web WOFF2](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Web.zip) · [Release notes](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest)

## Type in use

![Night train and Ночной поезд in upright and italic, with matching English and Russian passages, train times, fares, measurements and symbols.](docs/usage.svg)

Lumeo Sans includes proportional figures for running text and tabular figures that keep clocks, prices and tables aligned.

## Small text on screen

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
