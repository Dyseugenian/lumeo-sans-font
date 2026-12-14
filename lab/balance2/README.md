# Lumeo Balance Two

Experimental static family based on Balance. Includes Regular, Medium, SemiBold, Bold and Italic. These previews have distinct family names. The version number retains the source build number.

Open Balance-Two.html locally for the original and updated DirectWrite samples. Select the revision in the first menu. The reference column always uses the original 96 px Balance raster. The main view uses 50% RGB ClearType.

The audit covers 118 Russian and English letters, 13 sizes from 9 to 18 px, two backgrounds and three horizontal placements. Each profile contains 46,020 samples. The main profile used 50% ClearType and enhanced contrast 1. The second used 100% ClearType, contrast 0.5 and shifted positions. Both informed tuning.

A warning means the pair of counts for connected strokes and enclosed spaces differed from the expected structure at all three coverage thresholds (35%, 50%, 65%). Expected counts use the median across the five original styles at 96 px. A warning indicates a possible issue. This test cannot guarantee shape fidelity, smoothness or reading comfort.

| Profile | Before | After | Newly flagged |
| --- | ---: | ---: | ---: |
| Main | 219 | 0 | 0 |
| Second | 225 | 44 | 0 |

Single-threshold differences remain. At 50% coverage the counts changed from 1383 to 965 and 2018 to 1650 respectively. Remaining second-profile warnings include Ё and б. The primary average normalized edge mixing score rose by 0.026% on white and 0.008% on dark. All five fonts passed OTS and kept the previous glyph advances. Lowercase ё and both cases of ы have wider separation at all sizes. Other edits are size-specific TrueType instructions. No system changes are required for viewing.
