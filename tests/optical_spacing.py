"""Check optical outlines, GPOS kerning and matching HVAR and gvar advances."""
from io import BytesIO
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

LINES = ("Daylight in the studio", "Свет в мастерской", "заняться", "0123456789", "01:23:45", "+3.25%")
FIGURES = ("four", "six", "nine", "four.tf", "six.tf", "nine.tf", "uni20BD")
ACCENTS = "ЇЇ Wï Yï Ýï Уї Tî fî ît îl lî îb îh îk dî Fî".split()
EXTENDED = {
    "Nî": "Nîmes", "Mî": "Mîrza", "Îi": "Îi place", "дј": "одједном",
    "РҒ": "БАРҒАН", "ОҒ": "ҚОҒАМ", "ЫҒ": "СЫҒЫМ", "ЮҒ": "ҚОЮҒА",
    "ИҒ": "ЖИҒАН", "ЙҒ": "АЙҒА",
}
DISPLAY_PAIRS = "kw yw wy кл кт кя Кл Уё ff tf Гл Гд Тл Ул Уд LY LW".split()
CONTROLS = "AV VA To Та Тё Уе нн ии nn oo її ет rn rt ЩЕ ЩИ".split()
FACING = "tt ft ЩА ЩД".split()
TEXT_PAIRS = "қд қл дл Дл тт II ят".split()
NUMERIC = ("0– 9– 5– 6– –0 –6 –9 0— 9— 5— 6— —0 —6 —9 0‑ 9‑ .1 ,1 £1 $1 ₽1 №1 "
           "1: :1 41 71 61 14 47 74 1% 1‰ 1° 4% 4‰ 4° 7/ 1₽ 7₽").split()


def kerning(font):
    values = {}
    for pair in ACCENTS + list(EXTENDED) + DISPLAY_PAIRS + TEXT_PAIRS + CONTROLS + NUMERIC + FACING:
        first, second = run(font, pair)
        assert second[2:] == (0, 0) and first[3] == 0, pair
        if pair not in ("кт", "кл"):
            assert first[2] == 0, pair
        assert second[1] == font.get_glyph_h_advance(second[0]), pair
        # Compare the original pair adjustments independently of the
        # family-wide 0.005 em tracking between letters (10 at 2048 UPM).
        tracking = 10 if pair.isalpha() else 0
        values[pair] = first[1] - font.get_glyph_h_advance(first[0]) - tracking
    return values


def check_numeric(font, text_shift, display_shift):
    # Proportional adjustments must not leak into fixed columns.
    for pair in NUMERIC:
        for gid, advance, x, y in run(font, pair, True):
            assert (advance, x, y) == (font.get_glyph_h_advance(gid), 0, 0), pair
    for text in ("{0}{9}", "{7}–{2}", "{4}—{6}", "{1}{2}", "{3}–{2}", "{8}—{4}"):
        for tabular in (False, True):
            line = run(font, text, tabular)
            assert len(line) == len(text)
            for i, (gid, advance, x, y) in enumerate(line):
                expected = 0
                if tabular and i in (2, len(text) - 3):
                    if i == 2:
                        expected = -display_shift - (text_shift if text[1] in "035689" else 0)
                    else:
                        expected = display_shift + (text_shift if text[-2] != "2" else 0)
                if text[i] in "–—":
                    name = "endash" if text[i] == "–" else "emdash"
                    assert font.get_glyph_name(gid) == name + (".case.tf" if tabular else ".case")
                assert (advance, y) == (font.get_glyph_h_advance(gid), 0), (text, i)
                # The contextual and display lookups round independently.
                tolerance = 1 if text_shift and display_shift else 0
                assert abs(x - expected) <= tolerance, (text, i, x, expected)
    # At 75% strength, -49.5 and +49.5 round independently to -49 and
    # +50 at the default HarfBuzz scale. Check cancellation at half units.
    scale = font.scale
    try:
        font.scale = tuple(2 * v for v in scale)
        line = run(font, "1:1")
        assert sum(r[1] for r in line) == sum(font.get_glyph_h_advance(r[0]) for r in line)
    finally:
        font.scale = scale


def check_text_positions(font, weight, italic, scale):
    # The two letter pairs keep their existing advances, including any
    # display kerning. The extra space is taken from the left bearing of к.
    strength = (1 - scale) * max(0, (weight - 800) / 100)
    for pair, distance in (("кт", 36), ("кл", 32 if italic else 0)):
        first, second = run(font, pair)
        assert first[2:] == (-round(distance * strength), 0), (weight, italic, scale, pair)
        assert second[2:] == (0, 0)
    amount = {450: 18, 500: 36, 550: 30, 600: 24}.get(weight, 0) if italic else 0
    shift = round(amount * (1 - scale))
    for glyph, offset in zip(run(font, "@o"), (-shift, shift), strict=True):
        gid, advance, x, y = glyph
        assert (advance, x, y) == (font.get_glyph_h_advance(gid), offset, 0), (weight, italic, scale)


def check_pairs(variable, path, display, weight, italic):
    text_font = hb.Font(hb.Face(path.read_bytes()))
    text = kerning(text_font)
    data = BytesIO()
    display.save(data)
    fixed = hb.Font(hb.Face(data.getvalue()))
    full = kerning(fixed)
    shift = {600: 8, 700: 24, 800: 44, 900: 68}.get(weight, 0)
    small = {600: 12, 700: 30, 800: 52, 900: 76}.get(weight, 0)
    check_numeric(text_font, small, 0)
    check_numeric(fixed, 0, shift)
    # Check the accent, descender and crossbar fits inside words. Each
    # adjustment belongs to the first letter and leaves its neighbors alone.
    for font in (text_font, fixed):
        for pair, word in EXTENDED.items():
            line = run(font, word)
            i = word.index(pair)
            assert line[i] == run(font, pair)[0], (path, word)
            assert line[i + 1:] == run(font, word[i + 1:]), (path, word)
    if weight <= 200:
        assert all(text[p] == full[p] == 0 for p in EXTENDED), path
    if weight == 900:
        black = ([144, 150, 162, 88, 96, 80, 56, 80, 74, 74] if italic else
                 [126, 140, 150, 88, 108, 80, 78, 80, 56, 56])
        large = ([130, 136, 138, 64, 82, 68, 46, 68, 64, 64] if italic else
                 [112, 126, 126, 64, 94, 68, 68, 68, 48, 48])
        assert [text[p] for p in EXTENDED] == black, path
        assert [full[p] for p in EXTENDED] == large, path
        for size, end in ((16, text), (48, full)):
            variable.set_variations({"wght": 800, "opsz": size})
            start = kerning(variable)
            variable.set_variations({"wght": 850, "opsz": size})
            middle = kerning(variable)
            for p in EXTENDED:
                assert abs(2 * middle[p] - start[p] - end[p]) <= 2, (path, p, size)
    if weight in (200, 400, 900):
        expected = {200: [174, 132, 72, 60, 66, 32, 24],
                    400: [124, 124, 72, 60, 64, 42, 48],
                    900: [124, 116, 72, 60, 64, 84, 48]}
        assert [text[p] - full[p] for p in TEXT_PAIRS] == expected[weight], path
    # Test the two facing top corners in context. The second я must keep
    # its own advance, and the separate ть fit must still apply.
    assert text["ят"] == (24 if weight <= 200 else 38 if weight == 300 else 48), path
    assert full["ят"] == 0, path
    for font in (text_font, fixed):
        word = run(font, "заняться")
        assert len(word) == 8 and word[3] == run(font, "ят")[0], path
        assert word[4] == run(font, "ть")[0] and word[7] == run(font, "я")[0], path
    for pair in CONTROLS:
        assert text[pair] == full[pair], (path, pair)
    # Absolute shaped results include the underlying class kerning.
    if weight == 400:
        assert (text["0–"], full["0–"], text["–9"], full["–9"]) == (64, 102, 22, 6)
        assert (text[".1"], full[".1"], text["№1"], full["№1"]) == (-121, -87, 24, 62)
        assert (text["1:"], full["1:"], text["1%"], full["1%"]) == (0, -66, 0, -92)
        assert (text["ЇЇ"], full["ЇЇ"], text["Уї"], full["Уї"]) == (280, 216, 237, 173)
        assert (text["Гл"], full["Гл"], text["LY"], full["LY"]) == (0, -151, -80, -198)
        assert (text["ff"], full["ff"], text["fî"], full["fî"]) == (-81, -25, 14, 14)
    if weight == 300:
        assert (text["ff"], full["ff"]) == ((-63, -19) if italic else (-31, -17))
    if weight == 900:
        assert (text["41"], full["41"], text["7/"], full["7/"]) == (-110, -44, 0, -70)
        assert (text["kw"], full["kw"], text["кл"], full["кл"]) == (0, 62, 0 if italic else 56, 64)
        assert (text["Уё"], full["Уё"], text["ît"], full["ît"]) == (-250, -178, 88, 88)
        assert [text[p] for p in FACING] == [36, 50, 66, 84 if italic else 30], path
    # These four text adjustments finish at 32. The existing display fit
    # of ft continues through 48, independently of the extra text space.
    added = dict(zip(FACING, {
        600: [19, 0 if italic else 13, 16, 14 if italic else 0],
        700: [38, 10 if italic else 26, 33, 27 if italic else 0],
        800: [57, 31 if italic else 39, 50, 40 if italic else 0],
        900: [76, 52, 66, 54 if italic else 0],
    }.get(weight, [0] * 4)))
    for pair in ("tt", "ЩА", "ЩД"):
        assert text[pair] - full[pair] == added[pair], (path, pair)
    if weight == 600:
        variable.set_variations({"wght": 650, "opsz": 16})
        assert kerning(variable)["ft"] == (-20 if italic else 0), path
    if weight == 900:
        variable.set_variations({"wght": weight, "opsz": 24})
        middle = kerning(variable)
        for pair in FACING:
            assert abs(middle[pair] - full[pair] - added[pair] / 2) <= 1, (path, pair)
    for size, scale in ((16, 0), (18, 0), (32, .75), (48, 1)):
        variable.set_variations({"wght": weight, "opsz": size})
        check_numeric(variable, small * (1 - scale), shift * scale)
        actual = kerning(variable)
        # A mixed text dash after tabular 6 owns the extra leading space.
        # Neither digit nor the following letter may move inside its cell.
        sources = [variable]
        if size in (16, 48):
            sources.append(text_font if size == 16 else fixed)
        for source in sources:
            check_text_positions(source, weight, italic, scale)
            leading = {800: 24, 900: 64 if italic else 52}.get(weight, 0)
            trailing = 32 if weight >= 800 else 0
            mixed = run(source, "66–б", True)
            assert source.get_glyph_name(mixed[2][0]) == "endash"
            for i, (gid, advance, x, y) in enumerate(mixed):
                dx = round(leading * (1 - scale)) if i == 2 else 0
                delta = round((leading + trailing) * (1 - scale)) if i == 2 else 0
                assert (advance, x, y) == (source.get_glyph_h_advance(gid) + delta, dx, 0), path
            assert run(source, "6–б", False)[1][2:] == (0, 0)
            for gid, advance, x, y in run(source, "66–9", True):
                assert (advance, x, y) == (source.get_glyph_h_advance(gid), 0, 0), path
        for pair, start in text.items():
            if size >= 32:
                start -= added.get(pair, 0)
            expected = start + scale * (full[pair] - start)
            assert abs(actual[pair] - expected) <= (1 if size == 32 else 0), (path, pair, size)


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
        "в": ((8, 0, 31 if italic else 32), (8, 1, -5),
              (25, 1, -5 + heavy), (26, 1, 11 - 3 * heavy)),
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


def check_outlines(face, variable, slope, folder):
    """Compare the fixed export with actual variable outlines at named weights."""
    for style, weight in STYLES.items():
        if style_slope(style) != slope:
            continue
        path = folder / f"LumeoSans-{style}.ttf"
        with TTFont(path) as static:
            original = {n: list(static["glyf"][n].coordinates) for n in FIGURES}
            static_size(static, weight, 48)
            check_pairs(variable, path, static, weight, slope == "Italic")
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
        check_outlines(face, font, slope, folder.parent / "static")
        for weight in (*range(100, 901, 50), 437, 649, 701):
            font.set_variations({"wght": weight, "opsz": 16})
            if weight in (450, 550, 850):
                check_text_positions(font, weight, slope == "Italic", 0)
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
