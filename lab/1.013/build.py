"""Build Lumeo Sans 1.013 from the repository root using fontTools."""
from pathlib import Path
from fontTools.ttLib import TTFont

ROOT = Path("lab/1.013")
STYLES = ["Regular", "Medium", "SemiBold", "Bold", "Italic"]


def reshape(font, name, spread, bar):
    letter = name == "uni0417"
    g = font["glyf"][name]
    assert g.endPtsOfContours == ([52] if letter else [44])
    pts = g.coordinates
    lean = 0.178 if font["post"].italicAngle else 0
    # Translate both sides of each stem together, retaining the original
    # horizontal advance, vertical extrema and point indices for hinting.
    if letter:
        move_left = {3, 4, 5, 6, 31, 32, 33, 34}
        move_right = {12, 13, 14, 23, 24, 25, 40, 41, 42, 48, 49, 50}
        transitions = {2:-.65,7:-.6,30:-.6,35:-.65,11:.6,15:.6,
                       22:.55,26:.55,39:.6,43:.7,44:.7,45:.7,46:.7,47:.85,51:.6}
        # Slightly angled terminals make the two openings more generous.
        tips = {4:-46,5:-11,3:-24,6:-8,32:11,33:46,31:8,34:24}
        ends = (18,19)
    else:
        move_left = {3,4,5,6,25,26,27,28}
        move_right = {10,11,12,19,20,21,34,35,36,40,41,42}
        transitions = {2:-.65,7:-.4,24:-.4,29:-.65,9:.55,13:.55,
                       18:.55,22:.55,33:.7,37:.7,38:.75,39:.7,43:.7}
        # Preserve the opening as stems grow heavier.
        gap = round(45 * (font["OS/2"].usWeightClass-400) / 300)
        tips = {4:-gap,5:-gap,6:-(gap//2),25:gap//2,26:gap,27:gap}
        ends = (15,16)
    for i,(x,y) in enumerate(pts):
        factor = -1 if i in move_left else 1 if i in move_right else transitions.get(i,0)
        dy = tips.get(i,0)
        dx = factor * spread + (bar if i in ends else 0)
        pts[i] = round(x + dx + lean*dy), y+dy
    g.recalcBounds(font["glyf"])
    font["hmtx"][name] = font["hmtx"][name][0], g.xMin


def build(style):
    font = TTFont(f"lab/1.012/LumeoSans-{style}.ttf", recalcTimestamp=False)
    weight = (font["OS/2"].usWeightClass-400)/300
    reshape(font,"uni0417",32-6*weight,88)
    for name in ("three","three.tf"):
        reshape(font,name,-24+6*weight,-104+20*weight)
    for rec in font["name"].names:
        if rec.nameID in (1,3,4,5,6,16,25):
            text = rec.toUnicode().replace("1.012","1.013").replace("Sans1012","Sans1013")
            rec.string = text.encode(rec.getEncoding())
    font["head"].fontRevision = 1.013
    font.save(ROOT / f"LumeoSans-{style}.ttf")


if __name__ == "__main__":
    for style in STYLES:
        build(style)
