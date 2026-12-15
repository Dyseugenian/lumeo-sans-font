"""Build a raised middle joint from Rhythm's stem positions. Run from repo root."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path("lab/raised-m")
STYLES = ["Regular", "Medium", "SemiBold", "Bold", "Italic"]


def redraw(font, name, lift):
    old = font["glyf"][name]
    pts = old.coordinates
    left, right = pts[0][0], pts[17][0]
    height = pts[1][1]
    lean = (pts[1][0] - left) / height
    stem = (pts[-1][0] - left + right - pts[18][0]) / 2
    mid = (left + right) / 2
    bold = (font["OS/2"].usWeightClass - 400) / 300
    bottom = height * (lift - .022 * bold)
    bridge = stem * (.80 + .04 * bold)
    shoulder = stem * (.12 + .18 * bold)
    run = mid - left - stem - shoulder
    tip = bottom + stem * (1.09 - .15 * bold)
    join = bottom + (mid - left - stem - bridge / 2) * (height - tip) / run
    assert 0 < bottom < tip < join < height and run > 0
    points = [(left,0), (left,height), (left+stem+shoulder,height),
              (mid,tip), (right-stem-shoulder,height), (right,height),
              (right,0), (right-stem,0), (right-stem,join),
              (mid+bridge/2,bottom), (mid-bridge/2,bottom),
              (left+stem,join), (left+stem,0)]
    pen = TTGlyphPen(None)
    for i, (x,y) in enumerate(points):
        (pen.lineTo if i else pen.moveTo)((round(x + lean*y), round(y)))
    pen.closePath()
    glyph = pen.glyph()
    # Round the cap or x-height, then interpolate the other y positions.
    glyph.program = Program()
    glyph.program.fromBytecode(bytes([0, 24, 176, 0, 47, 176, 1, 47,
                                     177, 1, 0, 17, 18, 182, 2, 3, 4, 5, 8, 9, 10,
                                     176, 7, 23, 57, 176, 11, 57, 48]))
    glyph.recalcBounds(font["glyf"])
    assert glyph.xMin == old.xMin and glyph.yMax == old.yMax
    font["glyf"][name] = glyph


def build(style, label="Rise", lift=.21):
    font = TTFont(f"lab/rhythm/LumeoRhythm-{style}.ttf", recalcTimestamp=False)
    for name in ("M", "uni041C", "uni043C"):
        redraw(font, name, lift)
    for rec in font["name"].names:
        if rec.nameID in (1,3,4,5,6,16,25):
            text = rec.toUnicode().replace("Rhythm",label).replace("1.005","1.006")
            rec.string = text.encode(rec.getEncoding())
    font["head"].fontRevision = 1.006
    path = ROOT / f"Lumeo{label}-{style}.ttf"
    font.save(path)
    return path


if __name__ == "__main__":
    for style in STYLES:
        build(style)
