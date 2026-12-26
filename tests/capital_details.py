"""DirectWrite checks for the features a cap-height measurement cannot see."""
from contextlib import ExitStack
from itertools import groupby
from pathlib import Path
import sys

from fontTools.ttLib import TTFont

from grid import ROOT, STYLES, face_for, release
from instances import factory, instance
from legibility import rgb_average, shape
from monochrome import mask

# Keep these lists independent of the compiler's choice of glyphs.
DOTS = "ЁӚӜӞӤӪӬӰӴӸ"
GREEK_PAIRS = {
    "Regular": ("ἨἩ", "ἸἹ", "ΈἙ", "ΉἩ", "ΊἹ", "ΎὙ", "ἙΈ", "ἩΉ", "ἹΊ", "ὙΎ"),
    "Italic": ("ΈἙ", "ΌὉ", "ἙΈ", "ἩῊ", "ὉΌ", "ὊὋ", "ὌὍ"),
}


def check_features(bitmap, char, tag):
    _, top, width, data = bitmap

    def row(y):
        start = (y - top) * width
        return data[start:start + width] if start >= 0 else b""

    if char == "Ħ":
        # Both bars must cross the middle, with a lighter row between.
        x = width // 2
        upper, gap, lower = (row(y)[x] for y in (-6, -5, -4))
        assert min(upper, lower) > gap + 32, ("merged bars", tag, upper, gap, lower)
    elif char in "ӘƏ":
        # A closed upper terminal adds a second counter.
        assert shape(bitmap, (1, 1)), ("schwa opening", tag)
    else:
        # Allow a faint antialiasing fringe in the row above the cap.
        assert top <= -9 and max(row(-8)) <= 32, ("dot clearance", tag)
        profile = [max(row(y)[i] for y in range(top, -8)) for i in range(width)]
        assert any(sum(on for on, _ in groupby(v >= level for v in profile)) == 2
                   for level in range(16, max(profile) + 1, 8)), ("merged dots", tag)


def mark(bitmap):
    # Compare the breathing mark itself, so different letter bodies or
    # bearings alone cannot make a pair pass.
    _, _, width, data = bitmap
    return tuple(data[y*width:y*width+2] for y in (0, 1))


def check(folder):
    count = 0
    with ExitStack() as stack:
        dw = factory()
        stack.callback(release, dw)
        for slope, pairs in GREEK_PAIRS.items():
            path = folder / "variable" / f"LumeoSansVariable-{slope}.ttf"
            with TTFont(path) as font:
                cmap = font.getBestCmap()
                chars = "ĦӘƏ" + DOTS + "".join(pairs)
                ids = {c: font.getGlyphID(cmap[ord(c)] + (".ss07" if c in DOTS else ""))
                       for c in set(chars)}
            weights = [*range(100, 901, 50), 749, 750.25, 751]
            styles = [s for s in STYLES if s.endswith("Italic") == (slope == "Italic")]
            plateau = {}
            for label in weights + styles:
                static = isinstance(label, str)
                weight = STYLES[label] if static else label
                face = (face_for(dw, folder / "static" / f"LumeoSans-{label}.ttf")
                        if static else instance(dw, path, weight))
                try:
                    for char in "ĦӘƏ" + DOTS:
                        for mode in ("gray", "rgb"):
                            for phase in range(3):
                                sample = mask(dw, face, ids[char], 10, mode, phase)
                                if mode == "rgb":
                                    sample = rgb_average(sample)
                                check_features(sample, char, (slope, label, char, mode, phase))
                                count += 1
                    if weight >= 750:
                        marks = {c: mask(dw, face, ids[c], 10, "mono")
                                 for c in set("".join(pairs))}
                        for a, b in pairs:
                            assert marks[a] != marks[b], ("identical capitals", slope, label, a, b)
                            if weight > 750:
                                assert mark(marks[a]) != mark(marks[b]), (
                                    "lost capped breathing mark", slope, label, a, b)
                            count += 1
                        if weight > 750:
                            # Square alternates should have two equal one-bit
                            # dots and a clear row above the seven-row body.
                            for char in DOTS:
                                _, top, width, data = mask(dw, face, ids[char], 10, "mono")
                                dots = [i for i, v in enumerate(data[:width]) if v]
                                assert top == -9 and len(dots) == 2 and dots[1] - dots[0] >= 2, (
                                    "capped dots", slope, label, char, dots)
                                assert not any(data[width:2*width]), ("joined dots", slope, label, char)
                                count += 1
                            if plateau:
                                assert marks == plateau, ("unstable capped marks", slope, label)
                            plateau = marks
                finally:
                    release(face)
    print(f"DirectWrite capital details: {count:,} checks passed")


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "fonts")
