# Building Lumeo Sans

Run these commands from the repository root. Use Python 3.12. The build reads only the [source files](../sources/) and generates the desktop and web packages. To stage them in an empty directory use `python tools/build.py --output build/clean`.

```sh
python -m pip install -r tests/requirements.txt
python tools/build.py
python tests/check.py
python tests/audit.py
```

The build writes 18 static faces and two variable fonts, each as TTF and WOFF2, with one version number. The checks compare desktop and web coverage, outlines, advances, hint programs and layout data. They also verify style names, style linking, the variable axis range and the M instructions. Rendering varies with the application and display settings.

On Windows the suite runs [165,888 DirectWrite grid checks](../tests/README.md) against the recorded letter and digit bounds. It then compares each static face with the same weight of the variable font. The Windows workflow runs on pushes and pull requests.

## Editing a master

- Open [LumeoSans.designspace](../sources/LumeoSans.designspace) for the nine upright masters, weights 100 to 900, and [LumeoSans-Italic.designspace](../sources/LumeoSans-Italic.designspace) for the nine italic ones. Every static face has its own master. The variable fonts interpolate between neighbouring masters.
- Make the same topology change in all nine masters of a slope. The variable build needs matching contours, point order and components.
- Edit quadratic contours, component transforms and advance widths in the UFOs. Keep point order, start points and explicit on-curve points intact. The compiler derives left bearings from the outline except for explicit overrides.
- [Hint records](../sources/hinting/) store per-glyph instruction bytes in hexadecimal, contour endpoints, point flags and component flags. Review them when changing topology. The shared prep and function programs are in global.ttx, and the variable versions in variable.ttx. VariableRegular.json and VariableItalic.json hold the glyph programs of the variable fonts. Their `tuned` lists name the glyphs that use the static program of the nearest weight instead. Add a glyph there when you change its static instructions. The build reapplies the Bold в program and the programs of every glyph that uses the M drawing.
- Edit substitutions, kerning classes and mark classes in the [layout TTX files](../sources/layout/). Regular.ttx serves all upright faces and Italic.ttx all italic faces. They also hold the kerning values and anchors of those two styles. The other styles keep theirs in JSON files with the same lookup numbers. Zero class kerning is omitted. These files are authoritative for GPOS, GSUB and GDEF. Generic UFO editor previews may omit that layout and the final hinting.
- [Table sources](../sources/tables/) provide names, global metrics, CVT and other metadata. Regular.ttx and Italic.ttx also provide the glyph order and cmap for their slope. VariableRegular.ttx and VariableItalic.ttx hold the axis and named instances. Keep Unicode assignments synchronized with the UFOs. Set the output version in tools/build.py.

See the [audit guide](../tests/README.md) for the visual comparison and shaping checks.

## Release packages

Update the version in tools/build.py, rebuild the family and add a matching heading to CHANGELOG.md. Run the full checks. Preview the release assets with `python tools/package.py v1.018`, using the intended tag. The script stops unless the family is complete: 20 fonts in Desktop, 20 in Web and 40 in Complete, all with the tagged version. Inspect the three ZIP files, SHA256SUMS.txt and notes.md in build/release.

Pushing a new version tag triggers publication after all three jobs pass. Use a new tag for each release. The stable download links in the README depend on the three archive names. The Complete archive includes the local specimen and both formats.

## Previous versions

The [1.003 package](https://github.com/Dyseugenian/lumeo-sans-font/tree/64f7998d3600951ba671e2a617111300a4e0e993/fonts) includes the earlier drawings of the variable family and all 18 static styles. For the historical experiments, see [the archived development tree](https://github.com/Dyseugenian/lumeo-sans-font/tree/492bc836b4e213b47e30b75db97d5cce71579bd3/lab). Use Git tags to retrieve individual snapshots without switching branches.

```sh
git archive --format=zip --output=../lumeo-1.003.zip v1.003 fonts web OFL.txt
git archive --format=zip --output=../lumeo-1.013.zip v1.013 lab/1.013
```

## Design source

Lumeo Sans is an independent modification of [Inter v4.1](https://github.com/rsms/inter/releases/tag/v4.1), based on InterVariable.ttf and InterVariable-Italic.ttf (internal version 4.001, git-9221beed3). Changes include letter proportions, spacing, alternate glyphs and TrueType hinting.
