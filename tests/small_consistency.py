"""Check small-text details that can change meaning without moving the baseline."""
from itertools import groupby

import freetype as ft
from fontTools.ttLib import TTFont

from grid import ROOT, STYLES, face_for, release
from instances import factory, instance
from legibility import rgb_average, shape, TARGETS
from monochrome import mask


PHASES = [(mode, k) for mode in ("gray", "rgb") for k in range(3)] + [("mono", 0)]
ACCENTS = ("ÊĚ", "ÂǍ", "ÎǏ", "ÔǑ", "ÛǓ", "ĤȞ", "ŜŠ", "ŽẐ", "ŨŪ")
COLONS = ("colon.case", "colon.case.tf", "colon.case.ss07", "colon.case.tf.ss07")


def rows(bitmap, mode):
    _, _, width, raw = rgb_average(bitmap) if mode == "rgb" else bitmap
    return [raw[k:k + width] for k in range(0, len(raw), width)]


def dot_center(bitmap, mode, label):
    """Measure vertical ink center relative to the baseline, above the gap."""
    ink = rows(bitmap, mode)
    peaks = list(map(max, ink))
    first = next((i for i, v in enumerate(peaks) if v >= 32), None)
    assert first is not None, (label, peaks)
    gap = next((i for i in range(first + 1, len(peaks)) if peaks[i] < 32), None)
    assert gap is not None and any(v >= 32 for v in peaks[gap+1:]), (label, peaks)
    mass = list(map(sum, ink[:gap]))
    return bitmap[1] + sum(i * v for i, v in enumerate(mass)) / sum(mass)


def check_dots(dw, face, gid, label):
    for pair in (("i", "j"), ("і", "ј"), ("i.ss07", "j.ss07")):
        ids = [gid(ch) for ch in pair]
        for px in (*range(9, 34), 17.5, 21.25, 25.5, 40):
            for mode, phase in PHASES:
                if mode == "mono":
                    continue
                tag = label, pair, px, mode, phase
                a, b = [dot_center(mask(dw, face, g, px, mode, phase), mode, tag) for g in ids]
                # The same fitted Y can distribute ink slightly differently
                # across RGB samples when the horizontal positions differ.
                assert abs(a - b) <= .2, (tag, a, b)


def check_details(dw, path, gid):
    for weight in (*range(100, 901, 50), 214.5, 320.25, 320.5, 399.5, 400.5, 699.5, 750.25, 849.5, 899.5):
        face = instance(dw, path, weight)
        try:
            check_dots(dw, face, gid, (path.stem, weight))
            if weight % 1:
                continue
            for mode, phase in PHASES:
                label = path.stem, weight, mode, phase

                def draw(char, px):
                    return mask(dw, face, gid(char), px, mode, phase)

                for a, b in ACCENTS:
                    assert draw(a, 9) != draw(b, 9), (label, a, b)
                # The two scripts have independently interpolated interior
                # edges. Their exact reference matches are at named weights.
                shared = ("ÅÅ", "HН", "MМ") if weight % 100 == 0 else ("ÅÅ",)
                for px in range(9, 19):
                    for a, b in shared:
                        assert draw(a, px) == draw(b, px), (label, px, a, b)
                for px in range(16, 19):
                    for ch in "@©®™":
                        bm = draw(ch, px)
                        if mode == "rgb":
                            bm = rgb_average(bm)
                        assert shape(bm, TARGETS[ch], mode == "mono"), (label, px, ch)
                for px in (9, 10, 11):
                    if mode == "mono":
                        assert shape(draw("⅛", px), (2, 3), True), (label, px, "⅛")
                    if px > 9 or mode == "mono":
                        for ch in "⁸₈":
                            bm = draw(ch, px)
                            if mode == "rgb":
                                bm = rgb_average(bm)
                            assert shape(bm, (2, 1), mode == "mono"), (label, px, ch)
                if mode == "mono":
                    continue
                for name in COLONS:
                    peaks = list(map(max, rows(draw(name, 9), mode)))
                    dots = sum(ink for ink, _ in groupby(peaks, lambda v: v >= 96))
                    assert dots == 2, (label, name, peaks)
                for px in (10, 11):
                    ink = list(map(sum, rows(draw("₴", px), mode)))
                    assert len(ink) == 8 and ink[3] <= .72 * min(ink[2], ink[4]), (label, px, ink)
        finally:
            release(face)


def check_openings(dw, path, gid, italic):
    # The hook of g and the underside of б can close at a single origin
    # between named styles, even when the total coverage changes smoothly.
    probes = [("б", 620, 19, "gray", 1)]
    if italic:
        probes = [
            ("g", 432, 17, "gray", 0), ("g", 700, 17, "gray", 1),
            ("g", 765, 16, "gray", 2), ("б", 823, 19, "rgb", 2),
            ("б", 858, 19, "gray", 1), ("б", 862, 20, "gray", 1),
            ("б", 890, 19, "rgb", 0),
        ]
    if not italic:
        probes.append(("б", 200, 17, "rgb", 1))
    # Include the start of the one-pixel clearance limit and the
    # transition to the full drop. Check two separate pieces of ink.
    probes.extend(("i", weight, px, mode, phase)
                  for weight, px in ((279, 18), (399, 17), (400, 17), (600, 16), (900, 18))
                  for mode in ("gray", "rgb") for phase in range(3))
    for char, weight, px, mode, phase in probes:
        face = instance(dw, path, weight)
        try:
            bitmap = mask(dw, face, gid(char), px, mode, phase)
            if mode == "rgb":
                bitmap = rgb_average(bitmap)
            assert shape(bitmap, TARGETS[char]), (path.stem, char, weight, px, mode, phase)
        finally:
            release(face)


def check_steps(dw, path, gid, italic):
    steps = [("−", 12, 269)] if italic else [
        ("Г", 9, 205), ("l", 10, 214), ("1", 9, 225), ("=", 10, 364), ("—", 12, 677)]
    for char, px, weight in steps:
        pair = []
        for w in (weight, weight + 1):
            face = instance(dw, path, w)
            try:
                pair.append(mask(dw, face, gid(char), px, "gray", 0))
            finally:
                release(face)
        a, b = pair
        ink = sum(a[3])
        assert a[1] == b[1] and abs(sum(b[3]) - ink) * 20 <= ink, (char, px, weight, a, b)
    if not italic:
        for ch, px, w in (("ш", 12, 600), ("Ш", 16, 800)):
            face = instance(dw, path, w)
            try:
                row = rows(mask(dw, face, gid(ch), px, "gray", 0), "gray")[1]
                stems = [sum(group) for ink, group in groupby(row, bool) if ink]
                assert len(stems) == 3 and max(stems) - min(stems) <= 64, (ch, px, w, stems)
            finally:
                release(face)


def check_references(path, gid, italic):
    names = ["braceleft.case", "braceright.case", "multiply.squared"]
    if italic:
        names.extend(("Q.squared", "uni24C6", "plus.squared"))
    variable = ft.Face(str(path))
    for style, weight in STYLES.items():
        if style.endswith("Italic") != italic:
            continue
        static = ft.Face(str(ROOT / f"fonts/static/LumeoSans-{style}.ttf"))
        variable.set_var_design_coords([weight])
        for px in range(9, 19):
            for face in (static, variable):
                face.set_pixel_sizes(0, px)
                for name in names:
                    face.load_glyph(gid(name), ft.FT_LOAD_NO_AUTOHINT | ft.FT_LOAD_PEDANTIC)
                    assert face.glyph.outline.n_points, (style, name, px)
            for ch in "ⅡⅢⅣⅨ":
                origins = []
                for face in (static, variable):
                    face.load_glyph(gid(ch), ft.FT_LOAD_NO_HINTING)
                    origins.append(min(x for x, _ in face.glyph.outline.points))
                assert abs(origins[1] - origins[0]) <= 1, (style, ch, px, origins)


def main():
    dw = factory()
    try:
        for slope in ("Regular", "Italic"):
            path = ROOT / f"fonts/variable/LumeoSansVariable-{slope}.ttf"
            with TTFont(path) as font:
                cmap = font.getBestCmap()

                def gid(name):
                    return font.getGlyphID(cmap[ord(name)] if len(name) == 1 else name)

                for style in STYLES:
                    if style.endswith("Italic") != (slope == "Italic"):
                        continue
                    face = face_for(dw, ROOT / f"fonts/static/LumeoSans-{style}.ttf")
                    try:
                        check_dots(dw, face, gid, style)
                    finally:
                        release(face)
                check_details(dw, path, gid)
                check_openings(dw, path, gid, slope == "Italic")
                check_steps(dw, path, gid, slope == "Italic")
                check_references(path, gid, slope == "Italic")
    finally:
        release(dw)
    print("Paired dots, small accents, shared forms, stroke balance, separators and composite references OK")


if __name__ == "__main__":
    main()
