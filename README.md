# Lumeo Sans Font

Lumeo Sans is an open-source UI typeface based on [Inter](https://github.com/rsms/inter). It pairs Latin and Cyrillic with TrueType hinting tuned for small text on Windows.

![Lumeo Sans in Latin and Cyrillic with figures and symbols](docs/specimen.png)

**1.015** · [Desktop TTF](fonts/static/) · [Web WOFF2](web/static/) · [Interactive specimen](examples/index.html) · [Changelog](CHANGELOG.md) · [License](OFL.txt)

| Style | Weight | Desktop | Web |
| --- | ---: | --- | --- |
| Regular | 400 | [TTF](fonts/static/LumeoSans-Regular.ttf) | [WOFF2](web/static/LumeoSans-Regular.woff2) |
| Italic | 400 | [TTF](fonts/static/LumeoSans-Italic.ttf) | [WOFF2](web/static/LumeoSans-Italic.woff2) |
| Medium | 500 | [TTF](fonts/static/LumeoSans-Medium.ttf) | [WOFF2](web/static/LumeoSans-Medium.woff2) |
| SemiBold | 600 | [TTF](fonts/static/LumeoSans-SemiBold.ttf) | [WOFF2](web/static/LumeoSans-SemiBold.woff2) |
| Bold | 700 | [TTF](fonts/static/LumeoSans-Bold.ttf) | [WOFF2](web/static/LumeoSans-Bold.woff2) |

## Try it locally

Download and extract the repository, then open [examples/index.html](examples/index.html). Edit the text, choose a style and switch backgrounds. Try `Применим масштаб 100%` at 14 px or `Зал 3 · Заказ 313` at 16 px.

Version 1.015 aligns Bold в with н at 10 px. Version 1.014 aligns the stems of Cyrillic м and М and Latin M with adjacent letters. The DirectWrite samples below show the previous and current rendering at actual size and enlarged.

![DirectWrite comparison at 14 and 16 pixels](docs/hinting.png)

## Install on Windows

Select the TTF files in [fonts/static](fonts/static/), right-click and choose **Install**. Reopen your application and choose **Lumeo Sans**. Installing these files leaves the Windows interface settings unchanged.

## Use on the web

Keep [static.css](web/static/static.css) next to its five WOFF2 files.

```html
<link rel="stylesheet" href="./web/static/static.css">
<style>
  body { font: 400 16px/1.5 "Lumeo Sans", sans-serif; }
  button { font: 600 14px/1.4 "Lumeo Sans", sans-serif; }
</style>
<p>Daylight · <span lang="ru">Дневной свет</span></p>
```

## Build and check

The five current TTFs are the editable masters. The build applies the M and Bold в hint programs in place and regenerates the web package. It works from a ZIP checkout using Python and the pinned dependencies. Earlier design changes are already present in the masters.

```sh
python -m pip install -r tools/requirements.txt
python tools/build.py
python tests/check.py
```

The checks compare desktop and web coverage, outlines, advances, hint programs and layout data. They also verify the five style records and the M instructions. Rendering varies with the application and display settings.

On Windows the suite runs [46,080 DirectWrite grid checks](tests/README.md) against the recorded letter and digit bounds. The Windows workflow runs on pushes and pull requests.

## Previous versions

The [1.003 package](https://github.com/Dyseugenian/lumeo-sans-font/tree/64f7998d3600951ba671e2a617111300a4e0e993/fonts) includes the earlier variable family and all 18 static styles. For the historical experiments, see [the archived development tree](https://github.com/Dyseugenian/lumeo-sans-font/tree/492bc836b4e213b47e30b75db97d5cce71579bd3/lab). Use Git tags to retrieve individual snapshots without switching branches.

```sh
git archive --format=zip --output=../lumeo-1.003.zip v1.003 fonts web OFL.txt
git archive --format=zip --output=../lumeo-1.013.zip v1.013 lab/1.013
```

## Credits and license

Lumeo Sans is an independent modification of [Inter v4.1](https://github.com/rsms/inter/releases/tag/v4.1), based on InterVariable.ttf and InterVariable-Italic.ttf (internal version 4.001, git-9221beed3). Changes include letter proportions, spacing, alternate glyphs and TrueType hinting.

Copyright (c) 2016 The Inter Project Authors ([rsms/inter](https://github.com/rsms/inter)).

Distributed under the [SIL Open Font License 1.1](OFL.txt). Keep the copyright notice and license with redistributed copies.
