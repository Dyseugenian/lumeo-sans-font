"""Check actual stroke placement, disconnected pixels and heavy UI text."""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from contexts import shape as layout
from grid import ROOT, release
from instances import factory, instance
from legibility import CORE, TARGETS, rgb_average, shape
from monochrome import SYMBOLS, components, mask

CHARS = "".join(dict.fromkeys(CORE + SYMBOLS))
NEIGHBORS = [(x, y) for x in (-1, 0, 1) for y in (-1, 0, 1) if x or y]
DETAILS = {
    ("Regular", 200): [(13, "gray", "Ы"), (14, "gray", "Ы"), (15, "gray", "б")],
    ("Regular", 350): [(13, "gray", "б")],
    ("Regular", 400): [(9, "gray", '"Ы”'), (12, "gray", "«»")],
    ("Regular", 500): [(11, "gray", "ы"), (9, "mono", "ы")],
    ("Regular", 700): [(12, "gray", "№"), (9, "mono", "Ы9g"), (12, "mono", "б№ы")],
    ("Regular", 800): [(13, "mono", "ЁЭ"), (14, "gray", "$"), (15, "gray", "$")],
    ("Regular", 900): [(14, "mono", "69б")],
    ("Italic", 200): [(13, "gray", "4МMИЙжй6"), (14, "gray", "4ИЙм"), (15, "gray", "йы")],
    ("Italic", 250): [(13, "gray", "МMы6"), (15, "gray", "ИЙ¶")],
    ("Italic", 350): [(13, "gray", "б¶"), (14, "gray", "¶"), (15, "gray", "б¶")],
    ("Italic", 400): [(11, "gray", "Ы"), (9, "mono", "9"), (14, "gray", "б"), (15, "gray", "б")],
    ("Italic", 650): [(13, "gray", "б"), (15, "gray", "б")],
    ("Italic", 900): [(9, "mono", "Ыы"), (12, "mono", "№ы"), (13, "gray", "$"),
                      (14, "mono", "69sS"), (15, "mono", "sS"), (15, "gray", "ИЙ")],
}

# These origins lost detail in averaged RGB without a new grayscale flag.
# Keep the weights above the cap to exercise the actual capped instances.
RGB_DETAILS = (
    ("Regular", 10, "‰", 1, (650, 700, 750, 800, 850, 900)),
    ("Regular", 11, "‰", 1, (700,)),
    ("Regular", 12, "®", 1, (900,)),
    ("Italic", 10, "‰", 1, (350, 400, 500, 750)),
    ("Italic", 10, "¢", 2, (250, 300)),
    ("Italic", 10, "%", 1, (400,)),
    ("Italic", 11, "®", 2, (300,)),
)


def check_crowding(dw, path, ids, slope):
    """Check RGB independently and test the new fits in shaped pairs."""
    font = hb.Font(hb.Face(path.read_bytes()))
    count = 0
    for weight in range(200, 901, 50):
        face = instance(dw, path, weight)
        try:
            for style, px, c, phase, weights in RGB_DETAILS:
                if slope == style and weight in weights:
                    b = mask(dw, face, ids[c], px, "rgb", phase)
                    assert shape(rgb_average(b), TARGETS[c]), (style, px, c, weight, phase)
                    count += 1
            for px in range(12, 16):
                if px > 12:
                    check_neighbors(dw, face, font, weight, slope, px)
                if px == 12 and slope == "Regular":
                    continue
                chars = "©«»№‰®@™" if px > 12 else "®"
                if px > 12:
                    if slope == "Regular" or px != 14:
                        chars += "¢"
                    mono = '«»©®@™*' + ('!?' if px >= 14 else '')
                    for c in mono:
                        b = mask(dw, face, ids[c], px, "mono")
                        assert shape(b, TARGETS[c], True), (slope, weight, px, c, "mono")
                        count += 1
                for c in chars:
                    for mode in ("gray", "rgb"):
                        for phase in range(3):
                            b = mask(dw, face, ids[c], px, mode, phase)
                            if mode == "rgb":
                                b = rgb_average(b)
                            tag = slope, weight, px, c, mode, phase
                            check_pixels(b, TARGETS[c][1], tag)
                            # The tiny italic R resolves at one RGB origin
                            # at 12 ppem. Keep that specific origin intact.
                            if px != 12 or mode == "gray" or phase == int(weight >= 500):
                                assert shape(b, TARGETS[c]), ("crowded symbol", tag)
                            count += 1
        finally:
            release(face)
    return count


def check_clearances(dw, path, ids, slope):
    for (style, weight), cases in DETAILS.items():
        if style != slope:
            continue
        face = instance(dw, path, weight)
        try:
            for px, mode, chars in cases:
                for c in chars:
                    for phase in range(1 if mode == "mono" else 3):
                        b = mask(dw, face, ids[c], px, mode, phase)
                        assert shape(b, TARGETS[c], mode == "mono"), (style, weight, px, mode, c, phase)
        finally:
            release(face)


def check_strokes(char, bitmap, px, weight, mode, phase):
    """Keep the spine of s/S and the middle bars in their intended rows."""
    _, _, width, data = bitmap
    rows = [sum(data[i:i+width]) for i in range(0, len(data), width)]
    tag = char, px, weight, mode, phase, rows
    if px != 9:
        # At six rows the crossbar of э sits above the midpoint. The
        # diagonal of s shares the two center rows at heavy weights.
        if char == "э" and px in (10, 11):
            assert rows[-4] > 1.5 * rows[-3], tag
        if char == "s" and px == 10 and weight >= 700:
            assert min(rows[-4:-2]) > .8 * max(rows[-4:-2]), tag
        return
    if char == "s":
        assert len(rows) == 5 and rows[2] > max(rows[1], rows[3]), tag
    elif char == "S":
        assert len(rows) == 6 and min(rows[2:4]) > .8 * max(rows[2:4]), tag
    elif char == "Э":
        assert len(rows) == 6 and .85 <= rows[0] / rows[-1] <= 1.15, tag
    elif char == "э":
        assert len(rows) == 5 and rows[2] > min(rows[1], rows[3]), tag
    elif char == "3":
        assert len(rows) == 6 and rows[2] > 1.25 * rows[3], tag
    elif char == "₸" and weight >= 700:
        assert rows[1] < .2 * min(rows[0], rows[2]), tag


def check_pixels(bitmap, expected, tag):
    """Allow separate dots/accents present at 64 ppem, flag extra ink islands."""
    _, _, width, data = bitmap
    assert any(data), ("empty", tag)
    pixels = {(i % width, i // width) for i, v in enumerate(data) if v}
    assert components(pixels, True) <= expected, ("disconnected ink", tag)
    # A dark orphan can be connected to another stroke by faint AA fringes.
    solid = {(i % width, i // width) for i, v in enumerate(data) if v >= 64}
    for i, v in enumerate(data):
        if v < 145:
            continue
        x, y = i % width, i // width
        if not any((x+dx, y+dy) in solid for dx, dy in NEIGHBORS):
            assert components(solid.copy(), True) <= expected, ("stray pixel", tag, x, y)


def coverage(bitmap, channels):
    """Retain the origin and individual RGB channels when comparing positions."""
    x, y, width, data = bitmap
    stride = width * channels
    return {(x * channels + i % stride, y + i // stride): v
            for i, v in enumerate(data) if v}


def check_neighbors(dw, face, font, weight, slope, px):
    """Do the two shaped glyphs put half-coverage ink in the same cell?"""
    font.set_variations({"wght": weight})
    pairs = ("“Э", "“T", "«э", "«S", "7%", "7‰", "т»", "%o", "%о", "»!", "”]", "®?", "y®", "№3")
    if 13 <= px <= 15:
        pairs += ("W™", "Y™", "o™", "™?", "a@", "@s", "@Я", "5¢", "*1", "1*")
    for pair in pairs:
        (a, _, advance, x, y), (b, _, _, x2, y2) = layout(font, pair)
        assert a and b and not (y or y2), pair
        distance = (advance + x2 - x) * px / font.face.upem
        for mode, channels in (("gray", 1), ("rgb", 3), ("mono", 1)):
            for phase in range(1 if mode == "mono" else 3):
                if mode == "mono":
                    shift, right_phase = round(distance), 0
                else:
                    shift, right_phase = divmod(round(distance * 3) + phase, 3)
                left = coverage(mask(dw, face, a, px, mode, phase), channels)
                right = coverage(mask(dw, face, b, px, mode, right_phase), channels)
                overlap = any(v >= 128 and left.get((i + shift * channels, j), 0) >= 128
                              for (i, j), v in right.items())
                assert not overlap, ("overlapping symbols", slope, weight, px, pair, mode, phase)


def check_symbols(dw, path, ids, slope, px, cap):
    """Check small symbol fits between masters and across each cap."""
    chars = "©«»№%‰"
    if px == 9:
        chars += "™¢§" + ("®" if slope == "Regular" else "")
    elif px in (10, 12) or (px, slope) == (11, "Italic"):
        chars += "®"
    previous = {}
    count = 0
    font = hb.Font(hb.Face(path.read_bytes()))
    for weight in range(200, cap + 2):
        face = instance(dw, path, weight)
        try:
            if weight % 50 == 0:
                check_neighbors(dw, face, font, weight, slope, px)
                mono = '«»№%“”"' if px == 9 else '«»№%‰©"'
                for c in mono:
                    b = mask(dw, face, ids[c], px, "mono")
                    assert shape(b, TARGETS[c], True), (slope, weight, px, c, "mono")
            for c in chars:
                for mode in ("gray", "rgb"):
                    for phase in range(3):
                        key = c, mode, phase
                        tag = slope, weight, px, *key
                        raw = mask(dw, face, ids[c], px, mode, phase)
                        ink = sum(raw[3])
                        b = rgb_average(raw) if mode == "rgb" else raw
                        check_pixels(b, TARGETS[c][1], tag)
                        if mode == "gray" and weight % 50 == 0:
                            details = "«»№%™¢" if px == 9 else "«»№©"
                            if px > 9 and weight >= 300:
                                details += "%‰"
                            if c in details:
                                assert shape(b, TARGETS[c]), ("crowded symbol", tag)
                        current = coverage(b, 1)
                        if key in previous:
                            old, old_ink = previous[key]
                            assert 20 * abs(ink - old_ink) <= old_ink, ("ink step", tag)
                            delta = sum(abs(old.get(k, 0) - current.get(k, 0))
                                        for k in old.keys() | current.keys())
                            assert 10 * delta <= sum(old.values()), ("shifted symbol", tag)
                            if weight == cap + 1:
                                assert current == old, ("cap flicker", tag)
                        previous[key] = current, ink
                        count += 1
        finally:
            release(face)
    return count


def check_switches(dw, path, ids):
    # Equal total ink can hide a stroke jumping a whole row. Measure the
    # absolute change at each pixel before summing across the glyph.
    for weight in (550, 650, 750, 850):
        with ExitStack() as stack:
            a = instance(dw, path, weight - 1)
            stack.callback(release, a)
            b = instance(dw, path, weight)
            stack.callback(release, b)
            for px, chars in ((9, "ЭэsS3З€₸₴₩$≠®"), (10, "эs"), (11, "э")):
                for c in chars:
                    for mode, channels in (("gray", 1), ("rgb", 3)):
                        for phase in range(3):
                            left, right = [coverage(mask(dw, face, ids[c], px, mode, phase),
                                                    channels) for face in (a, b)]
                            delta = sum(abs(left.get(k, 0) - right.get(k, 0))
                                        for k in left.keys() | right.keys())
                            assert 20 * delta <= sum(left.values()), (weight, c, px, mode, phase)


def check(folder, focused=False):
    dw = factory()
    count = 0
    try:
        for slope in ("Regular", "Italic"):
            path = folder / "variable" / f"LumeoSansVariable-{slope}.ttf"
            with TTFont(path) as font:
                ids = {c: font.getGlyphID(font.getBestCmap()[ord(c)]) for c in CHARS}
            count += check_crowding(dw, path, ids, slope)
            if focused:
                continue
            check_clearances(dw, path, ids, slope)
            for px, cap in ((9, 700), (10, 750), (11, 800), (12, 850)):
                count += check_symbols(dw, path, ids, slope, px, cap)
            if slope == "Regular":
                check_switches(dw, path, ids)
            for weight in (600, 649, 650, 700, 900):
                face = instance(dw, path, weight)
                try:
                    letters = CHARS if weight == 900 else "ЭэsS3₸"
                    for c in letters:
                        gid = ids[c]
                        _, _, k, ref = mask(dw, face, gid, 64, "gray")
                        expected = components({(i % k, i // k) for i, v in enumerate(ref) if v >= 96}, True)
                        for px in range(9, 15 if weight == 900 else 12):
                            for mode in ("gray", "rgb"):
                                for phase in range(3):
                                    b = mask(dw, face, gid, px, mode, phase)
                                    if mode == "rgb":
                                        b = rgb_average(b)
                                    check_pixels(b, expected, (slope, weight, c, px, mode, phase))
                                    if slope == "Regular" or c == "₸":
                                        check_strokes(c, b, px, weight, mode, phase)
                                    count += 1
                finally:
                    release(face)
    finally:
        release(dw)
    scope = "crowded symbols" if focused else f"{len(CHARS)} characters"
    print(f"DirectWrite small text: {count:,} mask checks across {scope}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=ROOT / "fonts")
    parser.add_argument("--focused", action="store_true", help="Quick RGB and symbol checks at 10–15 px")
    args = parser.parse_args()
    check(args.folder, args.focused)
