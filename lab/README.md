# LUMEO Sans · Windows rendering lab

Local 1.1 experiments based on 1.003 at 64f7998. These are preview families with distinct names. The internal version retains the source build number. No system changes are required to view the PNGs. Open them at 100% on an RGB panel.

![Shortlist](shortlist.png)

## Start here

* **Fine** selects changes with a small benefit across sizes. Its visual difference is very subtle.
* **Screen** prioritizes sharpness at specific pixel sizes. Try 12–16 px. It also changes Cyrillic в and ы at selected sizes. The variation of the stroke proxy across sizes rises slightly.
* **Blend** mixes selected outline and hinting edits. It leaves ы unchanged in the main test.
* **Studio** is an independent variable prototype. Set wght 400, GRAD 0 and opsz 14 to reproduce the original. Try GRAD +15 with opsz 10 for small UI. The application may set optical size automatically.

Static prototypes cover Regular, Medium, SemiBold, Bold and Italic. Each family has its own name. Use one candidate at a time. All files are under the included SIL OFL. Keep the original package for production.

## Seven experiments

1. DirectWrite raster analysis of 188 characters including English, Russian with Ёё, digits and symbols. Per-sample data is in the CSV files. The test matrix uses five static styles, two backgrounds and 28 sizes from 9 to 28 px across two profiles. Each finalist has 52,640 samples.
2. Natural (Nat), Quantized (Quant), Strong and unhinted (Plain) controls. Adaptive switches ttfautohint CVT entry 3 per glyph at selected integer PPEMs, restoring Natural afterward. The choices file records the initial candidates before exclusions.
3. Optical adjusts selected diagonal joins and round overshoots.
4. Micro changes small lowercase heights, spacing within ы, counters in в and selected stem positions. Fusion combines unfiltered edits for diagnosis.
5. Studio adds GRAD from −30 to +45 using centered deltas from neighboring weights. Advances are preserved. Some incompatible contours are skipped.
6. Curve moves nearly tangent on-curve points towards the line between quadratic controls. Limited to 4–8 simple glyphs per style. This is a local smoothing trial, not a complete outline repair.
7. Studio adds opsz from 9 to 48 with a neutral value of 14. The new axes fade toward weight 100 and 900, where they have no effect. Studio uses the original variable hinting with adjusted axis handling. It does not incorporate adaptive static bytecode.

## Reading the measurements

The first profile uses RGB ClearType 50%, gamma 1.8, enhanced contrast 1, grid fitting and Natural Symmetric. The second uses ClearType 100%, contrast 0.5 and lower text contrast on a different size set. Both profiles informed final selection. The file named holdout represents a second tuning pass, not a blind validation.

In metrics.csv, ink is summed normalized pixel coverage. Blur is the sum of 4t(1−t) divided by ink for normalized coverage t. Lower values indicate fewer intermediate tones per unit of ink and can also indicate jagged edges. Fringe uses normalized channel spread. Holes counts enclosed background regions at a 50% threshold. Stem CV uses ink per horizontal run normalized by size. Peer CV compares normalized ink across selected similar characters. Mass step measures mean absolute log change in size-normalized ink. These proxies do not measure reading speed or guarantee smoother text in individual apps.

Screen reduced the average blur proxy by 1.52% and 0.67% across the two profiles. Fine reduced it by 0.20% and 0.11% with slightly lower stroke variability. Neither changed the thresholded hole count compared with the baseline. Strong changed that count in 570 primary samples. Studio default matched all 33,840 reference samples across Regular, Italic, Medium, Bold, Thin and Black. Non-default axis settings can affect counters.

All 62 TTFs passed OTS and retained mapped advances at default coordinates. New axis tuples have zero phantom deltas and no new HVAR contributions. PNGs use DirectWrite glyph runs without application shaping or kerning. Zoom crops use nearest-neighbor enlargement. Chrome and Telegram were not tested directly.

## Rebuild on Windows

Use a scratch parent directory containing the 1.003 checkout at work/labrepo. Copy src/*.py to work/lab, src/qa.cpp.in to work/v103/qa.cpp and src/buildqa.cmd to work/v103/buildqa.cmd. Adjust the Visual Studio vcvars64 path if necessary. Use Python with fonttools, ttfautohint-py, numpy and Pillow. Place ots-sanitize.exe in work/v102/tools/ots. Run from the scratch parent with UTF-8 enabled, in this order.

```powershell
foreach ($step in 'modes','renderer','tune','axes','guard','holdout','fine','metrics','show','verify') {
    python -X utf8 "work/lab/$step.py"
    if ($LASTEXITCODE) { throw $step }
}
```

The renderer is rebuilt for each profile. Run the steps in order. Font timestamps and local rasterization can vary.
