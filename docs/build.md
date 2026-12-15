# Building Lumeo Sans

Run these commands from the repository root. Use Python 3.12. The build reads only the [source files](../sources/) and generates the desktop and web packages. To stage them in an empty directory use `python tools/build.py --output build/clean`.

```sh
python -m pip install -r tests/requirements.txt
python tools/build.py
python tests/check.py
python tests/audit.py
```

The checks compare desktop and web coverage, outlines, advances, hint programs and layout data. They also verify the five style records and the M instructions. Rendering varies with the application and display settings.

On Windows the suite runs [46,080 DirectWrite grid checks](../tests/README.md) against the recorded letter and digit bounds. The Windows workflow runs on pushes and pull requests.

## Editing a master

- Open [LumeoSans.designspace](../sources/LumeoSans.designspace) for the four upright masters, weights 400 to 700. [Italic](../sources/masters/Italic.ufo) is a separate 400 master. The build emits static instances at the source weights.
- Edit quadratic contours, component transforms and advance widths in the UFOs. Keep point order, start points and explicit on-curve points intact. The compiler derives left bearings from the outline except for explicit overrides.
- [Hint records](../sources/hinting/) store per-glyph instruction bytes in hexadecimal, contour endpoints, point flags and component flags. Review them when changing topology. The shared prep and function programs are in global.ttx. The build reapplies the Bold в program and the programs of every glyph that uses the M drawing.
- Edit kerning, mark positioning and substitutions in the [layout TTX files](../sources/layout/). These files are authoritative for GPOS, GSUB and GDEF. Generic UFO editor previews may omit that layout and the final hinting.
- [Table sources](../sources/tables/) provide glyph order, cmap, names, global metrics, CVT and other metadata. Keep Unicode assignments synchronized with the UFOs. Set the output version in tools/build.py.

See the [audit guide](../tests/README.md) for the visual comparison and shaping checks.

## Release packages

Update the version in tools/build.py, rebuild the family and add a matching heading to CHANGELOG.md. Run the full checks. Preview the release assets with `python tools/package.py v1.016`, using the intended tag. Inspect the three ZIP files, SHA256SUMS.txt and notes.md in build/release.

Pushing a new version tag triggers publication after all three jobs pass. Use a new tag for each release. The stable download links in the README depend on the three archive names. The Complete archive includes the local specimen and both formats.

## Previous versions

The [1.003 package](https://github.com/Dyseugenian/lumeo-sans-font/tree/64f7998d3600951ba671e2a617111300a4e0e993/fonts) includes the earlier variable family and all 18 static styles. For the historical experiments, see [the archived development tree](https://github.com/Dyseugenian/lumeo-sans-font/tree/492bc836b4e213b47e30b75db97d5cce71579bd3/lab). Use Git tags to retrieve individual snapshots without switching branches.

```sh
git archive --format=zip --output=../lumeo-1.003.zip v1.003 fonts web OFL.txt
git archive --format=zip --output=../lumeo-1.013.zip v1.013 lab/1.013
```

## Design source

Lumeo Sans is an independent modification of [Inter v4.1](https://github.com/rsms/inter/releases/tag/v4.1), based on InterVariable.ttf and InterVariable-Italic.ttf (internal version 4.001, git-9221beed3). Changes include letter proportions, spacing, alternate glyphs and TrueType hinting.
