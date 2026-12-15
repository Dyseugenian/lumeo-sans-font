# Lumeo Sans 1.010

[Light comparison](Light.png) · [Dark comparison](Dark.png)

The proportional one has a horizontal foot derived from Lumeo's tabular numeral. Three has two rounded bowls and a short center stroke in both proportional and tabular settings. All advances are unchanged. Circled and boxed forms referencing these glyphs inherit the outlines. Explicit stylistic alternates and reduced figures keep the previous drawings.

Run `python lab/1.010/build.py` from the repository root with fontTools. The source is Lumeo Sans 1.009. Golos Text is used only as a visual reference.

All five TTFs passed OTS. DirectWrite tests of the two default digits used RGB ClearType 100%, gamma 1.8 and contrast 0.5. Five styles, sixteen sizes from 9 to 42 px, two backgrounds and three horizontal offsets yielded 960 samples per version. Warnings for disconnected parts or closed counters at all three thresholds (35%, 50%, 65%) went from two to zero. At 50% alone, counts went from 22 to 21 with 13 newly flagged samples. Fourteen of the 21 warnings were italic. These are image diagnostics, not a reading test.
