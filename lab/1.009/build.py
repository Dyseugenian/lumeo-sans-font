"""Build Lumeo Sans 1.009 from 1.008. Run at the repository root."""
from pathlib import Path
from fontTools.ttLib import TTFont

STYLES = ["Regular", "Medium", "SemiBold", "Bold", "Italic"]
ROOT = Path("lab/1.009")


def revise(font, lower):
    glyph = font["glyf"]["uni044D" if lower else "uni042D"]
    assert glyph.endPtsOfContours == [37, 41]
    points = glyph.coordinates
    lean = .17 if font["post"].italicAngle else 0
    weight = (font["OS/2"].usWeightClass - 400) / 300

    def move(i, dx=0, dy=0):
        x, y = points[i]
        points[i] = round(x + dx + lean * dy), round(y + dy)

    if lower:
        # Replace diagonal cuts with a horizontal pair. Blend each end
        # into the next two off-curve controls and preserve the extrema.
        for i, j, shift in [(5, 6, 1), (25, 24, -1)]:
            off = (1 if i == 5 else -1)
            y = points[j][1] - shift * (16 + round(9 * weight))
            outer, inner = y - points[i][1], y - points[j][1]
            move(i, -lean * outer, outer)
            move(j, 7, inner)
            move(i - off, -6, outer * .65)
            move(i - 2 * off, -5, outer * .22)
            move(j + off, 9, inner * .71)
            move(j + 2 * off, 5, inner * .3)
        for i in (39, 40):
            move(i, 37 - 12 * weight)
    else:
        # Open the aperture and give the cap a longer, slightly lower bar.
        for i, j, direction in [(5, 6, -1), (25, 24, 1)]:
            step = -direction
            delta = direction * (24 + 4 * weight)
            move(i, -lean * delta, delta)
            move(j, 7, delta)
            move(i - step, 4, delta * .68)
            move(i - 2 * step, 6, delta * .25)
            move(j + step, 14, delta * .77)
            move(j + 2 * step, 14, delta * .36)
        for i in range(38, 42):
            move(i, -42 + 12 * weight if i < 40 else 0, -5)
    # Steepen the shoulders at the right extremum, retaining a vertical tangent.
    for i in (14, 16, 33, 35):
        move(i, 0, (1 if i in (16, 33) else -1) * (0 if lean else (20 if lower else 29)))
    for i in (13, 17, 32, 36):
        move(i, 0 if lean else (9 if lower else 15))
    glyph.recalcBounds(font["glyf"])


def build(style):
    font = TTFont(f"lab/1.008/LumeoSans-{style}.ttf", recalcTimestamp=False)
    for lower in (True, False):
        revise(font, lower)
    for rec in font["name"].names:
        if rec.nameID in (1, 3, 4, 5, 6, 16, 25):
            text = rec.toUnicode().replace("1.008", "1.009").replace("Sans1008", "Sans1009")
            rec.string = text.encode(rec.getEncoding())
    font["head"].fontRevision = 1.009
    font.save(ROOT / f"LumeoSans-{style}.ttf")


if __name__ == "__main__":
    for style in STYLES:
        build(style)
