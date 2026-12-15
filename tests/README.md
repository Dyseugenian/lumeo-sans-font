# DirectWrite pixel grid

Run `python tests/check.py` on Windows. For the raster test alone use `python tests/grid.py`. It loads the local TTFs directly, so installed versions and monitor settings do not affect the comparison. The other package checks also run on Linux and macOS.

The test uses DirectWrite Natural Symmetric at one pixel per DIP. It measures raw RGB coverage before gamma correction. A row counts as visible when at least one subpixel reaches 32/255 coverage. All 128 English and Russian letters and ASCII digits are checked across five faces, integer sizes from 9 through 32 px and horizontal origins at 0, 1/3 and 2/3 pixel.

Each entry in [grid.txt](grid.txt) records the height above the baseline and depth below it. The reference comes from 1.014. Descenders, accents and optical overshoot have individual bounds. A positive depth of 1 means ink extends one pixel below the baseline.

- Any change in a recorded edge fails the check.
- The left and right halves of м М M Н н H П п И и must also line up.
- The three M forms must sit on the baseline and reach the height of н, Н or H. The top of 3 must align with 1.
- The report in `build/grid-report.txt` includes a known difference in 1.014. Bold в at 10 px reaches five pixels above the baseline while н reaches six. This is recorded as a note. A change in either direction requires review.

The test detects vertical alignment changes. It does not evaluate interior strokes, kerning, color contrast or other rasterizers. A different DirectWrite version can produce a different edge. Inspect failures before updating expectations.

## Review an intentional change

1. Run `python tests/grid.py --candidate`. It writes `build/grid-candidate.txt` and still checks the committed reference.
2. Inspect the affected glyphs in context. Compare the files with `git diff --no-index tests/grid.txt build/grid-candidate.txt`.
3. Accept only reviewed differences in `tests/grid.txt`, then run the full suite again. The font build never rewrites the reference.

To check another five-face package, use `python tests/grid.py --fonts PATH`. As a negative control, 1.013 Regular м at 14 px should return 7/1 instead of 8/0.
