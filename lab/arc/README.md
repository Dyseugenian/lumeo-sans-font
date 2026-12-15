# Lumeo Arc 1.007

This preview changes only Cyrillic capital Ve (U+0412) from Rise. The stem, width, Latin B and lowercase Cyrillic ve remain unchanged. Both bowls share a curve construction. The inner joins and bridge use optical corrections. The joint moves slightly at 10 ppem in Italic and 12–13 ppem in Bold.

Run `python lab/arc/build.py` with fontTools from the repository root to rebuild all five static fonts.

[Light](Light.png) · [Dark](Dark.png) · [Detail](Detail.png)

The detail view shows 42 px Regular at 6× and 13 px Bold at 14×. DirectWrite used RGB ClearType 50%, gamma 1.4 and enhanced contrast 0.5. At 50% coverage all 480 samples (16 sizes, 5 styles, 2 backgrounds, 3 placements) had two enclosed counters. Across the 12 sizes from 9 to 20 px the upper counter never exceeded the lower by more than 5% using summed background coverage inside each counter. These checks apply to this rendering profile. All five fonts passed OTS.
