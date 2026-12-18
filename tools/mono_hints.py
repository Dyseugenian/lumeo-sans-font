"""Targeted 1-bit grid fitting for the upright Regular master."""
import json
from pathlib import Path

from fontTools.ttLib.tables.ttProgram import Program

from weight_hints import WEIGHT, assemble


def edge(points, x):
    return " ".join(f"PUSH[] {i} {round(x * 64)} SCFS[]" for i in points)


def move(points, dx):
    return " ".join(f"PUSH[] {i} {round(dx * 64)} SHPIX[]" for i in points)


def narrow_quotes(reverse):
    result = {}
    for size in range(9, 13):
        span = 1.25 if size == 9 else 2.25
        values = [span, 0, span, span + 1, 1, span + 1]
        if reverse:
            values = [0, span, 0, 1, span + 1, .75 if size in (10, 11) else 1]
        result[size] = " ".join(edge([i], values[i % 6] + 3 * (i // 6)) for i in range(12))
    return result


def corrections():
    # Only touch the inner or outer edge that crosses a pixel center.
    h = {13: edge((6, 7), 8), 14: edge((2, 3, 10, 11), 2),
         17: edge((6, 7), 12), 18: edge((0, 1), 1), 24: edge((6, 7), 15)}
    left = (0, 11)
    middle = (5, 6)
    right = (9, 10)
    sha = {12: edge(right, 10), 14: edge((1, 2), 2), 15: edge((7, 8), 11),
           16: edge(middle, 9), 18: edge(left, 1),
           22: edge(middle, 11), 24: edge(middle, 12)}
    shcha = {11: edge(right, 9), 13: edge(middle, 6), 16: edge(middle, 9),
             18: edge(middle, 10), 19: edge((7, 8), 14), 24: edge(right, 20)}
    yeru = {12: edge((23, 24), 9), 14: edge((12, 13), 2),
            15: edge((25, 26), 10), 18: edge((10, 11), 1) + " " + edge((23, 24), 15),
            19: edge((10, 11), 1), 22: edge((23, 24), 17)}
    # Maintain two-pixel lowercase stems after the 15 ppem transition.
    m = {14: edge((30, 31), 6), 15: edge((30, 31), 8) + " " + edge((22, 23), 10),
         17: edge((30, 31), 9), 18: edge((22, 23), 12),
         20: edge((0, 1), 1), 24: edge((30, 31), 11)}
    n = {16: edge((15, 16), 6), 18: edge((15, 16), 7), 20: edge((2, 3), 1)}
    # Close isolated white pixels where a diagonal or curve joins a stem.
    ii = {19: move(range(16, 21), .65), 20: move(range(2, 7), -.6)}
    quotes = edge((0, 1), 1) + " " + edge((2, 3), 2) + " " + edge((4, 5), 3) + " " + edge((6, 7), 4)
    return {
        "H": h, "Н": h, "Ш": sha, "Щ": shcha, "Ы": yeru,
        "m": m, "n": n, "i": {20: edge((0, 1), 1)}, "l": {20: edge((2, 3), 1)},
        "N": {20: move(range(8, 13), -.6)}, "И": ii, "Й": ii,
        "5": dict.fromkeys((14, 20), move(range(26, 29), .65)),
        "9": {9: "SVTCA[0] " + move(range(4, 6), -.65)} | dict.fromkeys((12, 14, 16), move(range(12, 15), -.65)),
        '"': dict.fromkeys((13, 14), quotes),
        "«": narrow_quotes(False) | dict.fromkeys((*range(13, 18), 19, 20, 21, 22), move(range(6, 12), 1)),
        "»": narrow_quotes(True) | dict.fromkeys((13, 14, 16, 17, 20, 21, 22), move(range(6, 12), 1)),
    }



def alphabet(font):
    """Fit upright outlines without moving either advance-width phantom point.

    The reviewed profile stores horizontal offsets in 1/64 px at 9..24 ppem.
    Offsets were selected within half a pixel using DirectWrite masks, matching
    strokes, reflected diagonals, connected regions and adjacent-size ink area.
    Zero retains the existing grid fit. Keep both scripts in the same profile.
    """
    path = Path(__file__).resolve().parents[1] / "sources/hinting/mono-regular.json"
    profile = json.loads(path.read_text(encoding="utf8"))
    rules = {}
    for char, offsets in profile.items():
        glyph = font["glyf"][font.getBestCmap()[ord(char)]]
        if len(offsets) != 16 or any(abs(k) > 32 for k in offsets) or glyph.isComposite():
            raise ValueError(f"Invalid monochrome profile for {char}")
        count = len(glyph.coordinates)
        points = " ".join(map(str, range(count)))
        rules[char] = {
            size: f"PUSH[] {count} SLOOP[] PUSH[] {points} {offset} SHPIX[]"
            for size, offset in enumerate(offsets, 9) if offset
        }

    # A translation cannot separate these terminals or fit all three stems.
    rules["s"].update(dict.fromkeys((10, 11), "SVTCA[0] " + move(range(4, 7), -.65)))
    rules["ш"].update({
        15: edge((3, 4), 5) + " " + edge((7, 8), 9),
        16: edge((5, 6), 8) + " " + edge((7, 8), 10),
    })
    rules["щ"].update({
        15: edge((1, 2), 3) + " " + edge((7, 8), 9),
        16: edge((3, 4), 5),
    })
    rules["р"][21] = edge((2, 3), 3.75) + " SVTCA[0] " + move((31, 32), -.15)
    rules["L"].update({18: edge((0, 1), 1), 24: edge((2, 3), 4)})
    # Keep the bars of I centered on a one- or two-pixel stem.
    small = " ".join((edge((0, 1, 4, 5), 0), edge((6, 7, 10, 11), 3),
                      edge((2, 3), 1), edge((8, 9), 2)))
    rules["I"] = dict.fromkeys(range(9, 15), small)
    rules["I"][18] = edge((0, 1, 4, 5), 0) + " " + edge((2, 3), 1)
    rules["I"].update(dict.fromkeys((23, 24), edge((6, 7, 10, 11), 5)))
    return rules


def program(sizes, variable):
    # Reject rotated, stretched, grayscale and subpixel rendering. Older
    # rasterizers may not report the extra GETINFO flags.
    flags = 0x1CE6  # rotation, stretch, gray and subpixel rendering flags
    guard = f"PUSH[] 1 GETINFO[] PUSH[] 40 GTEQ[] PUSH[] {flags} GETINFO[] NOT[] AND[]"
    if variable:
        guard += f" PUSH[] {WEIGHT} RS[] PUSH[] 0 EQ[] AND[]"
    body = " ".join(f"MPPEM[] PUSH[] {size} EQ[] IF[] {code} EIF[]"
                    for size, code in sizes.items())
    return assemble(f"{guard} IF[] SVTCA[1] {body} EIF[]")


def apply_regular(font, *, variable):
    cmap = font.getBestCmap()
    for char, sizes in (corrections() | alphabet(font)).items():
        glyph = font["glyf"][cmap[ord(char)]]
        if not hasattr(glyph, "program"):
            glyph.program = Program()
            glyph.program.fromBytecode(b"")
        code = glyph.program.getBytecode() + program(sizes, variable)
        glyph.program.fromBytecode(code)
        limits = font["maxp"]
        limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, len(code))
