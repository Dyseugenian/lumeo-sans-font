"""Build from the repository root with fontTools."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path("lab/1.014")
for style in ("Regular", "Medium", "SemiBold", "Bold", "Italic"):
    filename = f"LumeoSans-{style}.ttf"
    font = TTFont(Path("lab/1.013") / filename, recalcTimestamp=False)
    for name, cvt in (("uni043C", 89), ("uni041C", 86), ("M", 86)):
        glyph = font["glyf"][name]
        points = glyph.coordinates
        assert len(points) == 13
        assert all(points[i][1] == 0 for i in (0, 6, 7, 12))
        assert all(points[i][1] == font["cvt "].values[cvt] for i in (1, 2, 4, 5))
        # Use the prepared x-height or cap height. Interpolate every remaining
        # point explicitly so IUP cannot shift the unanchored right foot.
        glyph.program = Program()
        glyph.program.fromAssembly(f"""
            SVTCA[0]
            RTG[ ]
            PUSHB[ ] 0
            MDAP[1]
            PUSHB[ ] 1 {cvt}
            MIAP[0]
            PUSHB[ ] 1 0
            SRP1[ ]
            SRP2[ ]
            PUSHB[ ] 2 3 4 5 6 7 8 9
            PUSHB[ ] 8
            SLOOP[ ]
            IP[ ]
            PUSHB[ ] 10 11 12
            PUSHB[ ] 3
            SLOOP[ ]
            IP[ ]
        """)
    for rec in font["name"].names:
        if rec.nameID in (1, 3, 4, 5, 6, 16, 25):
            value = rec.toUnicode().replace("1.013", "1.014").replace("Sans1013", "Sans1014")
            rec.string = value.encode(rec.getEncoding())
    font["head"].fontRevision = 1.014
    font.save(ROOT / filename)
