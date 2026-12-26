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


# Check both sides of the local fits, including the original sub-integer
# crossings. A scan of total ink alone misses a moving bar or accent.
LOCAL_SWEEPS = {
    "Regular": [
        (13, "Ы", 200, 212), (13, "Ы", 252, 264), (13, "Ы", 286, 298),
        (13, "Ы", 343, 353), (14, "Ы", 200, 216), (14, "$", 225, 236),
        (13, "ы", 200, 306), (14, "ы", 200, 275),
    ],
    "Italic": [
        (14, "Й", 225, 250), (14, "4", 548, 602), (14, "4.tf", 548, 602),
        (14, "§", 200, 216), (14, "¢", 234, 286), (15, "g", 737, 801),
        (13, "$", 249, 351), (14, "$", 249, 351),
    ],
}


def check_local(dw, path, slope, ids):
    count = 0
    for px, char, lo, hi in LOCAL_SWEEPS[slope]:
        left = instance(dw, path, lo)
        try:
            for tick in range(lo * 4 + 1, hi * 4 + 1):
                right = instance(dw, path, tick / 4)
                try:
                    compare(dw, (left, right), ids[char], px, 10,
                            (slope, char, px, tick / 4), check_ink=slope == "Italic")
                    count += 6
                finally:
                    release(left)
                    left = right
        finally:
            release(left)
    return count


def check(folder):
    count = 0
    with ExitStack() as stack:
        dw = factory()
        stack.callback(release, dw)
        for slope in ("Regular", "Italic"):
            path = folder / f"LumeoSansVariable-{slope}.ttf"
            with TTFont(path) as font:
                ids = {c: font.getGlyphID(font.getBestCmap()[ord(c)]) for c in CHARS}
                ids["4.tf"] = font.getGlyphID(font.getBestCmap()[ord("4")] + ".tf")
            count += check_local(dw, path, slope, ids)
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
