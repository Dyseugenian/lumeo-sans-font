"""Final grid fit for small marks, after the visible weight ceiling."""

import json

from detail_fit import program, shift
from masters import SOURCES
from mono_hints import MONO
from small_sizes import append
from weight_hints import WEIGHT, assemble, normalized


def place(axis, start, coords):
    return assemble(f"SVTCA[{axis}] " + " ".join(
        f"PUSH[] {i} {round(value * 64)} SCFS[]"
        for i, value in enumerate(coords, start)))


def dot(start, center, scale=1):
    # X profile of Lumeo's twelve-point dots. Keep their fitted Y positions.
    profile = (0, -.24, -.56, -.56, -.56, -.24, 0, .24, .56, .56, .56, .24)
    return place(1, start, [center + x * scale for x in profile])


def mark(char, px, italic, bowl_dx=None):
    # A fourth field on a monochrome ы row moves both edges of the bowl
    # in 1/64 px. Preserve the earlier stem-only fits at the other sizes.
    if bowl_dx is not None:
        if char != "ы" or not -64 < bowl_dx < 0:
            raise ValueError(f"Invalid bowl movement for {char} at {px} px")
        return [12, 21, 25], shift(1, (*range(1, 9), *range(14, 21)), bowl_dx)
    if char == "!":
        stem = assemble("SVTCA[0] PUSH[] 0 208 SCFS[] PUSH[] 3 208 SCFS[]")
        return [3, 15], stem + place(0, 4, (0, 0, .38, 1, 1.5, 1.85, 1.85, 1.85, 1.5, 1, .38, 0))
    if char == "?":
        stem = place(0, 0, (2, 2)) + place(0, 32, (2, 2))
        return [33, 45], stem + place(0, 34, (0, 0, .2, .5, .8, 1, 1, 1, .8, .5, .2, 0))
    if char == "…":
        return [11, 23, 35], dot(0, 1.5) + dot(12, 3.5) + dot(24, 5.5)
    if char == "Ё":
        x = 2.5 if italic or px >= 12 else 1.5
        scale = 2 if px == 16 else 1
        return [11, 23, 35], dot(12, x + 2 * scale, scale) + dot(24, x, scale)
    if char == "ё":
        return [27, 40, 52, 64], dot(41, 4.5, 1.35) + dot(53, 1.5, 1.35)
    if char == "й":
        end = 28 if italic else 27
        return [11, end], shift(0, range(12, end + 1), 64)
    if char in "ыЫ":
        ends = [12, 21, 25] if char == "ы" else [12, 22, 26]
        return ends, shift(1, range(ends[1] + 1, ends[2] + 1), 56)
    if char in "“”":
        # Trim the facing corners, retaining the slope of the outer edges.
        if char == "“":
            return [3, 7], shift(1, (3,), -32) + shift(1, (4,), 40)
        return [3, 7], shift(1, (2, 6), -30) + shift(1, (1, 5), 24)
    raise ValueError(f"Unknown small mark {char}")


def within(weight, lo, hi):
    if weight is not None:
        return f"PUSH[] {int(lo <= max(200, weight) <= hi)}"
    # At 9–11 ppem the plateau starts immediately after 700, 750 and 800.
    # Keep the fit for the exact boundary out of the capped program.
    stop = normalized(hi) + 2 if hi in (700, 750, 800) else normalized(hi + .5)
    return (f"PUSH[] {WEIGHT} RS[] PUSH[] {normalized(lo - .5)} GTEQ[] "
            f"PUSH[] {WEIGHT} RS[] PUSH[] {stop} LT[] AND[]")


def fit_equals(font, weight, italic):
    # The numeric variants sit higher in a line. Fit both bars together
    # at the two sizes where the original fit rounds them into one block.
    for name in ("equal", "equal.case", "equal.tf", "equal.case.tf"):
        code = b""
        if ".case" in name:
            code += assemble("MPPEM[] PUSH[] 9 EQ[] IF[]")
            code += place(0, 0, (4, 5, 5, 4, 1, 2, 2, 1))
            if italic and name == "equal.case":
                code += (assemble(f"{within(weight, 200, 250)} IF[]")
                         + place(1, 0, (1, 1, 4, 4) * 2) + assemble("ELSE[]")
                         + place(1, 0, (1, 1, 5, 5) * 2) + assemble("EIF[]"))
            else:
                code += place(1, 0, (1, 1, 5, 5) * 2)
            code += assemble(f"EIF[] MPPEM[] PUSH[] 11 EQ[] {within(weight, 200, 541)} AND[] IF[]")
            code += place(0, 0, (4, 5, 5, 4, 2, 3, 3, 2))
            code += place(1, 0, (1, 1, 6, 6) * 2) + assemble("EIF[]")
        # The base form already separates above 800. Its composites
        # receive their own explicit fit after component positioning.
        hi = 800 if name == "equal" else 900
        code += assemble(f"MPPEM[] PUSH[] 11 EQ[] {within(weight, 762, hi)} AND[] IF[]")
        left = 2 if name == "equal" else 1
        code += place(1, 0, (left, left, 6, 6) * 2)
        code += place(0, 0, (4, 6, 6, 4, 1, 3, 3, 1)) + assemble("EIF[]")
        append(font, name, [3, 7], assemble(f"{MONO} IF[] PUSH[] 1 SZPS[]") + code + assemble("EIF[]"))

    # Miniature and enclosed variants retain their own vertical centers.
    # Open a subpixel gap by moving a complete bar toward the available space.
    for name in ("equal.sups", "equal.subs", "equal.dnom", "equal.numr",
                 "equal.circled", "equal.squared"):
        ends = {"equal.circled": [23, 47, 51, 55],
                "equal.squared": [15, 31, 35, 39] if italic else [14, 30, 34, 38]}.get(name, [3, 7])
        first = ends[-1] - 7
        code = assemble(f"""
            {MONO} MPPEM[] PUSH[] 9 GTEQ[] AND[] MPPEM[] PUSH[] 25 LTEQ[] AND[] IF[]
            PUSH[] 1 SZPS[] SVTCA[0]
            PUSH[] {first} GC[0] PUSH[] {first+5} GC[0] SUB[] PUSH[] 64 LT[]
            PUSH[] {first} GC[0] PUSH[] 31 ADD[] FLOOR[]
            PUSH[] {first+5} GC[0] PUSH[] 32 ADD[] FLOOR[] LTEQ[] OR[] IF[]
        """)
        down = name in ("equal.sups", "equal.numr")
        start = first + (4 if down else 0)
        code += shift(0, range(start, start + 4), -64 if down else 64)
        code += assemble("EIF[]")
        if italic and name in ("equal.sups", "equal.subs"):
            code += assemble(f"MPPEM[] PUSH[] 11 EQ[] {within(weight, 641, 749)} AND[] IF[]")
            y = 9 if name == "equal.sups" else 3
            x = 1 if name == "equal.sups" else 0
            code += place(1, 0, (x, x, x+4, x+4) * 2)
            code += place(0, 0, (y-1, y, y, y-1, y-3, y-2, y-2, y-3)) + assemble("EIF[]")
        if italic and name in ("equal.sups", "equal.subs", "equal.dnom", "equal.numr"):
            # At a sloping left end, the monochrome dropout pixel can
            # bridge the gap even when the Y coordinates are separated.
            if name in ("equal.sups", "equal.subs"):
                px = 25
                active = within(weight, 764, 792)
                if weight is None:
                    active += f" {within(weight, 329, 330)} OR[]"
            else:
                px = 24
                active = within(weight, 381, 388)
            code += assemble(f"MPPEM[] PUSH[] {px} EQ[] {active} AND[] IF[]")
            code += shift(1, (0, 1), 12) + assemble("EIF[]")
        append(font, name, ends, code + assemble("EIF[]"))


def fit_yo(font, weight, italic):
    # Spread the dots progressively, keeping the eye and terminals intact.
    start = 45 if italic else 41
    ends = [30, 44, 56, 68] if italic else [27, 40, 52, 64]
    groups = [[1, *range(start, start+12)], [1, *range(start+12, start+24)]]
    if italic:
        groups.append([0, *range(start, start+24)])
        knots = {200: [16, -16, 4], 300: [16, -16, 4], 350: [0, 0, 0], 900: [0, 0, 0]}
    else:
        knots = {200: [0, 0], 450: [0, 0], 500: [16, -16], 550: [16, -16],
                 600: [16, -16], 650: [0, 0], 900: [0, 0]}
    code = program({"groups": groups, "ends": ends, "sizes": {9: knots}}, weight)
    if code:
        append(font, font.getBestCmap()[ord("ё")], ends, code)


def fit_section(font, weight, italic):
    # Recenter the inner loop in antialiased text. Its lower and upper
    # turns need different lifts in the lightest weights. Leave the outer
    # diagonals, terminals and advance points untouched.
    start = 65 if italic else 63
    ends = [start - 1, start + 17]
    groups = [[0, *(start + i for i in indices)] for indices in (
        (0, 1, 16, 17), (7, 8, 9, 10, 11), (2, 3, 4, 5, 6, 12, 13, 14, 15)
    )]
    # Each pair gives the vertical lift and inward adjustment at the turns
    # in 1/64 px. Taper to zero where the existing loop is already clear.
    if italic:
        sizes = {
            10: {200: (44, 12), 300: (44, 12), 350: (44, 0), 450: (44, 0),
                 550: (36, 0), 900: (36, 0)},
            11: {200: (36, 4), 350: (36, 0), 550: (32, 0), 620: (0, 0), 900: (0, 0)},
        }
    else:
        sizes = {
            10: {200: (52, 12), 300: (48, 8), 400: (48, 0), 500: (44, 0),
                 550: (0, 0), 600: (0, 0), 650: (48, 0), 900: (48, 0)},
            11: {200: (36, 12), 300: (36, 6), 400: (36, 0), 500: (36, 0),
                 550: (0, 0), 900: (0, 0)},
        }
    knots = {px: {w: [dy + inset, dy - inset, dy] for w, (dy, inset) in rows.items()}
             for px, rows in sizes.items()}
    code = program({"groups": groups, "ends": ends, "sizes": knots}, weight, interpolate_static=True)
    if code:
        append(font, font.getBestCmap()[ord("§")], ends, code)


def fit_small_marks(font, weight, italic):
    fit_equals(font, weight, italic)
    fit_yo(font, weight, italic)
    fit_section(font, weight, italic)
    cmap = font.getBestCmap()
    data = json.loads((SOURCES / "hinting/small-marks.json").read_text("utf8"))
    for char, ranges in data["Italic" if italic else "Regular"].items():
        code = b""
        for px, lo, hi, *options in ranges:
            if not (9 <= px <= 18 and 200 <= lo <= hi <= 900):
                raise ValueError(f"Invalid small mark range {char} {px} {lo} {hi}")
            if weight is not None and not lo <= max(weight, 200) <= hi:
                continue
            guard = f"MPPEM[] PUSH[] {px} EQ[] {within(weight, lo, hi)} AND[]"
            ends, body = mark(char, px, italic, *options)
            code += assemble(guard + " IF[]") + body + assemble("EIF[]")
        if code:
            append(font, cmap[ord(char)], ends,
                   assemble(f"{MONO} IF[] PUSH[] 1 SZPS[]") + code + assemble("EIF[]"))
