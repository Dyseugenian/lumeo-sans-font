# Building Lumeo Sans

Run these commands from the repository root. The five current TTFs are the editable masters. The build applies the M and Bold в hint programs in place and regenerates the web package. It works from a ZIP checkout using Python and the pinned dependencies. Earlier design changes are already present in the masters.

```sh
python -m pip install -r tools/requirements.txt
python tools/build.py
python tests/check.py
```

The checks compare desktop and web coverage, outlines, advances, hint programs and layout data. They also verify the five style records and the M instructions. Rendering varies with the application and display settings.

On Windows the suite runs [46,080 DirectWrite grid checks](../tests/README.md) against the recorded letter and digit bounds. The Windows workflow runs on pushes and pull requests.

## Previous versions

The [1.003 package](https://github.com/Dyseugenian/lumeo-sans-font/tree/64f7998d3600951ba671e2a617111300a4e0e993/fonts) includes the earlier variable family and all 18 static styles. For the historical experiments, see [the archived development tree](https://github.com/Dyseugenian/lumeo-sans-font/tree/492bc836b4e213b47e30b75db97d5cce71579bd3/lab). Use Git tags to retrieve individual snapshots without switching branches.

```sh
git archive --format=zip --output=../lumeo-1.003.zip v1.003 fonts web OFL.txt
git archive --format=zip --output=../lumeo-1.013.zip v1.013 lab/1.013
```

## Design source

Lumeo Sans is an independent modification of [Inter v4.1](https://github.com/rsms/inter/releases/tag/v4.1), based on InterVariable.ttf and InterVariable-Italic.ttf (internal version 4.001, git-9221beed3). Changes include letter proportions, spacing, alternate glyphs and TrueType hinting.
