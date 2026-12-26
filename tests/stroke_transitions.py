"""Check DirectWrite stroke movement at variable weight switches."""
from contextlib import ExitStack
from pathlib import Path
import sys

from fontTools.ttLib import TTFont

from grid import ROOT, release
from instances import factory, instance
from legibility import rgb_average
from monochrome import mask
from small_text import CHARS, coverage

# Sweep between named weights too. A shifted jump can pass a midpoint test.
SWEEPS = {
    550: {9: "₹", 10: "₹*™", 11: "₹*", 14: "₹"},
    650: {9: "′″", 10: "8", 12: "~", 13: "∈", 14: "℉¾"},
    750: {10: "?®вД"},
    850: {12: "¾↕"},
}
# A full straight grayscale edge changes by a single sampling step along
# the entire stem. Keep this allowance local to those four cases.
EDGES = {("T", 9, 650): 11, ("Т", 9, 650): 11, ("i", 11, 750): 12, ("l", 11, 750): 15}
SWEEPS_15 = {
    "Regular": {550: "₹?", 650: "б←→?~¾", 750: "☆?∈в←", 850: "↕"},
    "Italic": {550: "₹", 750: "☆", 850: "↕"},
}
# The light б fit changes height before the heavier midpoint sweeps.
LIGHT_BE = {
    "Regular": {350: {14: "б"}},
    "Italic": {350: {13: "б", 15: "б"}, 450: {13: "б", 15: "б"}},
}


def compare(dw, faces, gid, px, limit, tag, check_ink=False):
    for mode in ("gray", "rgb"):
        for phase in range(3):
            masks = [mask(dw, face, gid, px, mode, phase) for face in faces]
            if limit == 0:
                assert masks[0] == masks[1], ("cap flicker", *tag, mode, phase)
                continue
            if check_ink:
                old, new = (sum(b[3]) for b in masks)
                assert 20 * abs(new - old) <= old, ("ink step", *tag, mode, phase)
            if mode == "rgb":
                masks = [rgb_average(b) for b in masks]
            a, b = (coverage(m, 1) for m in masks)
            delta = sum(abs(a.get(k, 0) - b.get(k, 0)) for k in a.keys() | b.keys())
            bound = limit if mode == "gray" else 10
            assert 100 * delta <= bound * sum(a.values()), (
                *tag, mode, phase, delta / sum(a.values()))


def check(folder):
    count = 0
    with ExitStack() as stack:
        dw = factory()
        stack.callback(release, dw)
        for slope in ("Regular", "Italic"):
            path = folder / f"LumeoSansVariable-{slope}.ttf"
            with TTFont(path) as font:
                ids = {c: font.getGlyphID(font.getBestCmap()[ord(c)]) for c in CHARS}
            for mid, sweep in (LIGHT_BE[slope] | SWEEPS).items():
                left = instance(dw, path, mid - 50)
                try:
                    for weight in range(mid - 49, mid + 51):
                        right = instance(dw, path, weight)
                        try:
                            if mid in LIGHT_BE[slope]:
                                sizes = sweep
                            elif weight == mid:
                                sizes = dict.fromkeys(range(9, 16), CHARS)
                            else:
                                sizes = sweep.copy()
                                sizes[15] = SWEEPS_15[slope].get(mid, "")
                                if slope == "Italic" and mid == 650:
                                    sizes[12] += "[]"
                                    sizes[13] += "[]"
                            for px, chars in sizes.items():
                                for c in chars:
                                    limit = EDGES.get((c, px, weight), 10) if slope == "Regular" else 10
                                    if (weight == 751 and px == 10 and c in "?®вД" or
                                            weight == 851 and px == 12 and c in "¾↕"):
                                        limit = 0
                                    check_ink = (mid in LIGHT_BE[slope] or
                                                 px == 15 and c in SWEEPS_15[slope].get(mid, ""))
                                    compare(dw, (left, right), ids[c], px, limit, (slope, c, px, weight), check_ink)
                                    count += 6
                        finally:
                            release(left)
                            left = right
                finally:
                    release(left)
    print(f"DirectWrite variable transitions: {count:,} mask pairs")


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "fonts/variable")
