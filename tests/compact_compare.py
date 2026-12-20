"""Compare small DirectWrite rasters with an unmodified static family."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean

from fontTools.ttLib import TTFont

from grid import CHARS, ROOT, STYLES, face_for, release
from instances import factory
from monochrome import mask


def compare(dw, baseline, style, spacing_only=False, exact_masks=False):
    filename = f"LumeoSans-{style}.ttf"
    old, new = baseline / filename, ROOT / "fonts/static" / filename
    with TTFont(old) as a, TTFont(new) as b:
        assert a.getGlyphOrder() == b.getGlyphOrder()
        if spacing_only:
            for code in (32, 160):
                name = a.getBestCmap()[code]
                assert a["hmtx"][name] == b["hmtx"][name], (style, code, "word spacing")
        ids = {}
        for char in CHARS + "%-+±×÷=₽$€:":
            name = a.getBestCmap()[ord(char)]
            ids[char] = a.getGlyphID(name)
            before, after = ([y for _, y in f["glyf"][name].getCoordinates(f["glyf"])[0]]
                             for f in (a, b))
            assert before == after, (style, char, "vertical outline")
            if not char.isalpha() or char in "ilIj":
                assert a["hmtx"][name] == b["hmtx"][name], (style, char, "metrics")
    left, right = face_for(dw, old), face_for(dw, new)
    ratios = []
    exact = mono = 0
    try:
        for char, gid in ids.items():
            if style == "Regular" and char.isalpha():
                for px in range(9, 25):
                    assert mask(dw, left, gid, px, "mono") == mask(dw, right, gid, px, "mono"), (char, px)
                    mono += 1
            for px in range(9, 19):
                for mode in ("gray", "rgb"):
                    for phase in range(3):
                        key = gid, px, mode, phase
                        a, b = (mask(dw, face, *key) for face in (left, right))
                        if spacing_only or exact_masks:
                            assert a == b, (style, char, px, mode, phase, "raster changed")
                        if not char.isalpha():
                            assert a == b, (style, char, px, mode, phase)
                            exact += 1
                            continue
                        ratio = sum(b[3]) / sum(a[3])
                        assert abs(ratio - 1) <= .16, (style, char, px, mode, phase, ratio)
                        if any(0 < v < 255 for v in a[3]):
                            assert any(0 < v < 255 for v in b[3]), (style, char, px, mode, phase)
                        ratios.append(ratio)
    finally:
        release(left)
        release(right)
    return ratios, exact, mono


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="Pre-compact fonts/static directory")
    parser.add_argument("--spacing-only", action="store_true",
                        help="Require identical glyph masks and space advances")
    parser.add_argument("--exact-masks", action="store_true",
                        help="Require exact AA pixels when comparing different advance widths")
    args = parser.parse_args()
    ratios = []
    exact = mono = 0
    dw = factory()
    try:
        for style in STYLES:
            values, numeric, letters = compare(
                dw, args.baseline, style, args.spacing_only, args.exact_masks)
            ratios.extend(values)
            exact += numeric
            mono += letters
    finally:
        release(dw)
    print(f"{len(ratios)} letter masks, mean ink ratio {mean(ratios):.3%}, "
          f"range {min(ratios):.3%} to {max(ratios):.3%}")
    print(f"{exact} unchanged digit and symbol masks, {mono} unchanged monochrome letters")


if __name__ == "__main__":
    main()
