"""Build Lumeo Sans 1.011 from the repository root with fontTools."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path("lab/1.011")
STYLES = ["Regular", "Medium", "SemiBold", "Bold", "Italic"]


def fit_rings(count):
    # In the vertical direction, anchor the upper rim to the cap line
    # and the lower rims to the baseline. Round the SAME diameter everywhere.
    code = bytearray([0, 24])  # SVTCA[y], RTG
    for ring in range(count):
        start = ring * 32
        bottom, top = start, start + 9
        anchor, other = (top, bottom) if not ring else (bottom, top)
        code.extend([176, anchor, 47, 176, other, 196])  # MDAP[1], MDRP[00100]
        ids = [i for i in range(start, start + 32) if i not in (bottom, top)]
        code.extend([177, top, bottom, 17, 18, 64, len(ids), *ids, 176, len(ids), 23, 57])
    program = Program()
    program.fromBytecode(bytes(code))
    return program


def build(style):
    font = TTFont(f"lab/1.010/LumeoSans-{style}.ttf", recalcTimestamp=False)
    glyf = font["glyf"]
    ref = glyf["percent"]
    master = list(ref.coordinates[:32])
    assert master[0][1] == min(y for x,y in master)
    assert master[9][1] == max(y for x,y in master)
    for name, count in (("percent",2), ("perthousand",3)):
        glyph = glyf[name]
        assert glyph.endPtsOfContours == [32*i+k for i in range(count) for k in (17,31)] + [32*count+3]
        for ring in range(count):
            start = ring * 32
            dx,dy = glyph.coordinates[start]
            # Open the gap to the slash and between the two lower rings.
            dx += -64 if not ring else 64 + (ring-1)*36
            for k,(x,y) in enumerate(master):
                assert glyph.flags[start+k]&1 == ref.flags[k]&1
                glyph.coordinates[start+k] = (dx+x-master[0][0],dy+y-master[0][1])
        glyph.program = fit_rings(count)
        glyph.recalcBounds(glyf)
        font["hmtx"][name] = font["hmtx"][name][0], glyph.xMin
        font["maxp"].maxSizeOfInstructions = max(font["maxp"].maxSizeOfInstructions,len(glyph.program.getBytecode()))
    for rec in font["name"].names:
        if rec.nameID in (1,3,4,5,6,16,25):
            text = rec.toUnicode().replace("1.010","1.011").replace("Sans1010","Sans1011")
            rec.string = text.encode(rec.getEncoding())
    font["head"].fontRevision = 1.011
    font.save(ROOT / f"LumeoSans-{style}.ttf")


if __name__ == "__main__":
    for style in STYLES:
        build(style)
