"""Check optical outlines and the matching advances in HVAR and gvar."""
from pathlib import Path
import sys
import unicodedata

import freetype as ft
import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from masters import STYLES, slope as style_slope
from optical_size import static_size

LINES = ("Daylight in the studio", "Свет в мастерской", "0123456789", "01:23:45", "+3.25%")
FIGURES = ("four", "six", "nine", "four.tf", "six.tf", "nine.tf", "uni20BD")


def outline(face, gid):
    face.load_glyph(gid, ft.FT_LOAD_NO_SCALE | ft.FT_LOAD_NO_HINTING)
    return face.glyph.outline.points


def check_letters(face, static, style, weight, italic):
    """Guard the approved terminals and leave dots and accents in place."""
    cmap = static.getBestCmap()
    heavy = max(0, (weight - 400) / 500)
    exit_point = 27 if italic else 23
    # Landmarks at full display size, independently of the compiler's recipe.
    expected = {
        "I": ((0, 0, -20 * heavy), (2, 0, 6 * heavy), (6, 0, 20 * heavy)),
        "e": ((exit_point, 1, -16 - 32 * heavy),),
        "g": ((5, 1, -16 - 31 * heavy),),
        "з": ((5, 1, -42 * heavy), (26 + italic, 1, 28 * heavy)),
    }
    expected["е"] = expected["e"]
    for cp, name in cmap.items():
        char = chr(cp)
        base = unicodedata.normalize("NFD", char)[0]
        if base not in expected or (base == "I" and char != base):
            continue
        gid = static.getGlyphID(name)
        body = len(static["glyf"][cmap[ord(base)]].coordinates)
        display = list(static["glyf"][name].coordinates)
        face.set_var_design_coords([weight, 16])
        text = outline(face, gid)
        assert display[body:] == text[body:], (style, char, "moved accent")
        for size, scale in ((18, 0), (32, .75), (48, 1)):
            face.set_var_design_coords([weight, size])
            points = outline(face, gid)
            key = style, char, size
            if size == 18 or (weight <= 400 and base in "Iз"):
                assert points == text, key
            if size == 48:
                assert points == display, key
            for i, axis, delta in expected[base]:
                assert abs(points[i][axis] - text[i][axis] - scale * delta) <= 1, (key, i)
    for name in ("romanone", "romantwo", "romanthree", "romanfour", "romannine"):
        assert static["hmtx"][name][1] == static["glyf"][name].xMin, (style, name)


def check_outlines(face, slope, folder):
    """Compare the fixed export with actual variable outlines at named weights."""
    for style, weight in STYLES.items():
        if style_slope(style) != slope:
            continue
        with TTFont(folder / f"LumeoSans-{style}.ttf") as static:
            original = {n: list(static["glyf"][n].coordinates) for n in FIGURES}
            static_size(static, weight, 48)
            check_letters(face, static, style, weight, slope == "Italic")
            heavy = max(0, (weight - 400) / 500)
            for size, scale in ((16, 0), (18, 0), (32, .75), (48, 1)):
                face.set_var_design_coords([weight, size])
                for name, before in original.items():
                    points = outline(face, static.getGlyphID(name))
                    key = style, name, size
                    if size <= 18:
                        assert points == before, key
                    if size == 48:
                        assert points == list(static["glyf"][name].coordinates), key
                    if name.startswith("four"):
                        # Only widen the lower part of the triangle above Regular.
                        expected = {6: (-30 * heavy, 0), 7: (-30 * heavy, 0)}
                    elif name == "uni20BD":
                        expected = {i: (0, -66 + 44 * heavy) for i in range(24, 28)}
                    else:
                        sign, start = (1, 13) if name.startswith("six") else (-1, 3)
                        distances = (19, 20 + 14 * heavy, 62 + 18 * heavy, 23 + 12 * heavy)
                        expected = {start + i: (-sign * x, sign * y)
                                    for i, (x, y) in enumerate(zip((8, 12, 26, 19), distances))}
                    for i, (a, b) in enumerate(zip(before, points, strict=True)):
                        if i not in expected:
                            assert a == b, (key, i)
                            continue
                        dx, dy = expected[i]
                        if slope == "Italic":
                            dx += .178 * dy
                        assert abs(b[0] - a[0] - scale * dx) <= 1, (key, i)
                        assert abs(b[1] - a[1] - scale * dy) <= 1, (key, i)


def run(font, text, tabular=False):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"tnum": tabular})
    return [(g.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)]


def check_optical(folder=ROOT / "fonts/variable"):
    for slope in ("Regular", "Italic"):
        path = folder / f"LumeoSansVariable-{slope}.ttf"
        face = ft.Face(str(path))
        font = hb.Font(hb.Face(path.read_bytes()))
        check_outlines(face, slope, folder.parent / "static")
        for weight in (*range(100, 901, 50), 437, 649, 701):
            font.set_variations({"wght": weight, "opsz": 16})
            original = [run(font, line) for line in LINES]
            cells = run(font, "08:45:01 1,234.56", True)
            previous = None
            for size in (9, 16, 17.5, 18, 20, 24, 28, 32, 40, 48, 96):
                key = slope, weight, size
                font.set_variations({"wght": weight, "opsz": size})
                current = [run(font, line) for line in LINES]
                widths = [sum(g[1] for g in line) for line in current]
                if size <= 18:
                    assert current == original, key
                elif size > 48:
                    assert widths == previous, key
                else:
                    assert all(a <= b for a, b in zip(widths, previous)), key
                    assert sum(widths) < sum(previous), key
                previous = widths
                assert run(font, "08:45:01 1,234.56", True) == cells, key
                if size in (16, 24, 32, 48):
                    face.set_var_design_coords([weight, size])
                    for c in "HaОи0:%+ ":
                        gid = font.get_nominal_glyph(ord(c))
                        face.load_glyph(gid, ft.FT_LOAD_NO_SCALE | ft.FT_LOAD_NO_HINTING)
                        assert abs(face.glyph.advance.x - font.get_glyph_h_advance(gid)) <= 1, (key, c)
        print(f"{slope} optical spacing, weight range and tabular alignment OK")


if __name__ == "__main__":
    check_optical()
