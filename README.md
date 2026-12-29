![Lumeo Sans — Smooth curves. Clear text. Latin and Cyrillic, 100–900.](docs/cover.svg)

# Lumeo Sans

Lumeo Sans is a free, open-source **Latin and Cyrillic UI font** for desktop apps and the web. Compact spacing helps longer labels fit in narrow columns. Open letterforms and TrueType hinting keep fine details visible in small text on low-DPI screens.

Choose from **18 static styles** or **two variable fonts** with upright and italic designs. Both variable fonts cover 100–900. Weights 100–200 share the ExtraLight drawing to keep thin strokes visible.

Both variable fonts support **optical sizing** from 16 to 48. In supporting apps, text retains its spacing through optical size 18. Headings and large numbers then fit more compactly as the type gets larger. The static fonts retain the text setting.

At larger optical sizes, Latin e and Cyrillic е and ё gain a wider opening, and the tail of g draws away from its bowl. In heavier weights, the bars of capital I become more distinct and the openings in з and 4 widen. The tips of 6 and 9 open up and the lower bar of ₽ moves down.

With kerning enabled, both static and variable fonts give accented pairs such as ЇЇ and dî extra room. At display sizes, the variable fonts also separate crowded strokes in words like *office* and *ключ* and close wide gaps in *ONLY* and *Глава*.

Small text also gains space between the descending strokes in *тақдир*, at the start of *для* and between the bars of *отток* and *III*. These corrections fade out as optical size increases.

Proportional figures gain clearance in ranges like 0–9 and prices like $1.10. At display sizes, kerning also balances the colon in 11:11 and brings signs closer in 1% and 4°. In heavier tabular text, braces and range dashes stay within their fixed columns. The spacing inside braces takes the adjacent digits into account.

[**Download the complete family**](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Complete.zip) · [Desktop TTF](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Desktop.zip) · [Web WOFF2](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest/download/LumeoSans-Web.zip) · [Release notes](https://github.com/Dyseugenian/lumeo-sans-font/releases/latest)

## Type in use

![Night train and Ночной поезд in upright and italic, with matching English and Russian passages, train times, fares, measurements and symbols.](docs/usage.svg)

Use proportional digits in running text and **tabular figures** for clocks, prices and tables. With tabular figures, `11:11` takes the same space as `08:45`, so a changing value stays aligned.

## Small text on screen

With native TrueType hinting, heavy text uses a lighter drawing at small
sizes to leave room between strokes. The maximum is 700 through 9 pixels
per em, 750 at 10, 800 at 11 and 850 at 12. From 13 onward the full weight
range is visible. Text advances stay unchanged. Renderers that ignore
TrueType instructions use the original outlines.

[![Lumeo Sans Regular at 100, 75 and 50 DPI. Gate and Выход appear at 20, 15 and 10 pixels alongside magnified views of 06:45.](docs/density.png)](docs/density.png)

[View the original PNG](docs/density.png) at 100% zoom. Chrome rendered the same 14.4 pt label at 20, 15 and 10 px to simulate three pixel densities. The right column magnifies the original pixels without smoothing them further.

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

To compare both settings, open the [local specimen](examples/index.html), set **Body size** to **Match slider**, then choose **Lumeo · Text spacing** under **Compare with**. Move the size slider from 16 to 48. To keep the text spacing at all sizes on the web, use `font-optical-sizing: none`. See [optical sizing](docs/build.md#optical-sizing) for manual settings and fixed-size exports.

## License

Lumeo Sans is an independent adaptation of [Inter 4.1](https://github.com/rsms/inter/releases/tag/v4.1), distributed under the [SIL Open Font License 1.1](OFL.txt). Keep the copyright notice and license with redistributed fonts.

Copyright (c) 2016 The Inter Project Authors ([rsms/inter](https://github.com/rsms/inter)).

[Build guide](docs/build.md) · [Rendering tests](tests/README.md) · [Changelog](CHANGELOG.md) · [Report an issue](https://github.com/Dyseugenian/lumeo-sans-font/issues/new/choose)
