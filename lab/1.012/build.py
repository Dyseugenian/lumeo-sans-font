"""Align figures to the existing Lumeo figure zone. Run from repo root."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path("lab/1.012")
STYLES = ["Regular", "Medium", "SemiBold", "Bold", "Italic"]


def build(style):
    font = TTFont(f"lab/1.011/LumeoSans-{style}.ttf", recalcTimestamp=False)
    assert font["cvt "].values[86] == 1386
    for name in ("one", "three", "three.tf"):
        g = font["glyf"][name]
        old = g.program.getBytecode()
        peak = old[6]
        assert old[:8] == bytes([0,24,176,0,47,176,peak,47])
        assert g.coordinates[peak][1] == g.yMax
        # Below 33 ppem the font's prep program has already fitted CVT 86.
        # Use its height for IP, keeping the original baseline and foot logic.
        fit = bytes([75,176,33,80,88,177,peak,86,69,72,27,176,peak,47,89])
        code = old[:5] + fit + old[8:]
        g.program = Program()
        g.program.fromBytecode(code)
        font["maxp"].maxSizeOfInstructions = max(font["maxp"].maxSizeOfInstructions,len(code))
    for rec in font["name"].names:
        if rec.nameID in (1,3,4,5,6,16,25):
            text = rec.toUnicode().replace("1.011","1.012").replace("Sans1011","Sans1012")
            rec.string = text.encode(rec.getEncoding())
    font["head"].fontRevision = 1.012
    font.save(ROOT / f"LumeoSans-{style}.ttf")


if __name__ == "__main__":
    for style in STYLES:
        build(style)
