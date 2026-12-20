"""Compare advance widths and size-normalized ink variation after optical adjustments."""
from argparse import ArgumentParser
from math import sqrt
from pathlib import Path
from statistics import mean

from fontTools.ttLib import TTFont

from grid import CHARS, ROOT, STYLES, face_for, release
from instances import factory
from monochrome import mask


def variation(dw, face, gid, mode):
    # Normalize by pixel area to compare the same outline at different sizes.
    ink = [sum(mask(dw, face, gid, px, mode, phase)[3]) / px**2
           for px in range(9, 19) for phase in range(3)]
    average = mean(ink)
    return mean((value / average - 1) ** 2 for value in ink)


def compare(dw, baseline, style, samples):
    path = Path("static") / f"LumeoSans-{style}.ttf"
    old, new = baseline / path, ROOT / "fonts" / path
    with TTFont(old) as a, TTFont(new) as b:
        assert a.getGlyphOrder() == b.getGlyphOrder()
        for name in a.getGlyphOrder():
            assert a["hmtx"][name][0] == b["hmtx"][name][0], (style, name, "advance")
        changed = []
        for char in CHARS:
            name = a.getBestCmap()[ord(char)]
            if a["glyf"][name].coordinates != b["glyf"][name].coordinates:
                changed.append(a.getGlyphID(name))
    left, right = face_for(dw, old), face_for(dw, new)
    try:
        for gid in changed:
            for mode in samples:
                samples[mode].append(tuple(variation(dw, face, gid, mode)
                                           for face in (left, right)))
    finally:
        release(left)
        release(right)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="Previous fonts directory")
    args = parser.parse_args()
    samples = {"gray": [], "rgb": []}
    dw = factory()
    try:
        for style in STYLES:
            compare(dw, args.baseline, style, samples)
    finally:
        release(dw)
    for mode, pairs in samples.items():
        if pairs:
            before, after = (sqrt(mean(column)) for column in zip(*pairs))
            print(f"{mode}: {len(pairs)} changed glyphs, "
                  f"RMS ink variation {before:.4%} -> {after:.4%}")
            assert after <= before, (mode, "increased overall size sensitivity")
    print("All static advances unchanged")


if __name__ == "__main__":
    main()
