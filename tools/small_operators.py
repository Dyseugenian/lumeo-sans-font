"""Fit text, numeric and tabular math signs at 10–18 pixels.

Keep the interpolated design in both slopes. The main programs are shared
across sizes. Small corrections at coverage boundaries live with the other
reviewed hint sources. The separate 9 px fit handles its tighter spacing.
"""
from functools import lru_cache
import json
from pathlib import Path

from consistency import AA
from nine_operators import bar, center
from variable import bytecode
from weight_hints import DIGIT_HEIGHTS, assemble, select

PROFILE = Path(__file__).resolve().parents[1] / "sources/hinting/small-operators.json"
SIGNS = ("divide", "approxequal", "lessequal", "greaterequal")
SIZES = range(10, 19)
# Text minus centers in half pixels, then dot distances in 26.6 pixels.
DIVISION = ((7, 192), (7, 192), (7, 216), (7, 224), (9, 232),
            (9, 240), (9, 256), (9, 267), (11, 278))


@lru_cache(maxsize=1)
def calibration():
    data = json.loads(PROFILE.read_text(encoding="utf8"))
    if set(data) != {"Regular", "Italic"}:
        raise ValueError("Missing operator slope")
    for signs in data.values():
        if set(signs) != set(SIGNS):
            raise ValueError("Invalid sign set")
        for name, sizes in signs.items():
            for px, entries in sizes.items():
                if px not in map(str, SIZES) or not entries or entries[0][0] != 200:
                    raise ValueError(f"Invalid size or first weight for {name} at {px}")
                previous = 199
                for weight, spacing, offset, edge in entries:
                    if (not previous < weight <= 900 or
                            max(abs(spacing), abs(offset), abs(edge)) > 3):
                        raise ValueError(f"Invalid operator fit for {name} at {px}, {weight}")
                    previous = weight
    return data


def division(px, italic, axis, numeric, spacing, offset, edge):
    half = 13 if italic else 12
    distance = DIVISION[px - 10][1] - spacing
    # Let the thin bar share the minus weight at 10 px. Stagger the
    # upper and lower edge crossings by fractions of a pixel.
    minimum = 38 if px == 10 else 44
    tilts = (2, 6, -2, -6) if px == 10 else (5, 9, -5, -9)
    fit = f"""
        PUSH[] 0 GC[0] PUSH[] 1 GC[0] SUB[] PUSH[] {minimum} MAX[]
        PUSH[] 32 MUL[] PUSH[] {edge} ADD[]
    """
    for i, tilt in enumerate(tilts):
        op = "ADD" if i in (0, 3) else "SUB"
        fit += f"PUSH[] {i} {axis+offset+tilt} PUSH[] 3 CINDEX[] {op}[] SCFS[] "
    fit += "POP[] "
    fit += center(range(4, 4+half), 4, 10, axis-distance)
    fit += center(range(4+half, 4+2*half), 4+half, 10+half, axis+distance)
    right = (tilts[0] + tilts[1]) // 2
    return fit, center(range(4+2*half), 0, 1, numeric + right + offset)


def programs(name, px, italic, spacing, offset, edge):
    numeric = 32 * DIGIT_HEIGHTS[px - 9]
    if name == "divide":
        axis = 32 * DIVISION[px - 10][0]
        return division(px, italic, axis, numeric, spacing, offset, edge)

    axis = round(px * 18.4)
    if name == "approxequal":
        distance = round(px * 8.8 + 21) + spacing
        waves = (center(range(28), 4, 18, axis + distance)
                 + center(range(28, 56), 32, 46, axis - distance))
        return waves, center(range(56), 4, 18, numeric + distance)

    less = name == "lessequal"
    low, high = (13, 6) if less else (5, 12)
    lift = round(px * 6.5) + spacing
    fit = bar((3, 0, 1, 2) if less else (2, 3, 0, 1), axis - px*15 + offset)
    fit += center(range(4, 14), low, high, axis + lift)
    if edge:
        fit += f" SVTCA[1] PUSH[] 4 5 6 7 8 9 10 11 12 13 {edge} PUSH[] 10 SLOOP[] SHPIX[]"
    return fit, center(range(14), low, high, numeric + lift)


def fit_range(font, weight, italic):
    profile = calibration()["Italic" if italic else "Regular"]
    gate = assemble(f"""
        MPPEM[] PUSH[] 10 GTEQ[] MPPEM[] PUSH[] 18 LTEQ[] AND[]
        PUSH[] {AA} GETINFO[] AND[] IF[] SVTCA[0] PUSH[] 1 SZPS[]
    """)
    for name in SIGNS:
        # The plain tabular glyph already inherits the base fit.
        for suffix in ("", ".case", ".case.tf"):
            glyph = font["glyf"][name+suffix]
            sizes = []
            for px in SIZES:
                choices = []
                for start, *delta in profile[name].get(str(px), ((200, 0, 0, 0),)):
                    body = assemble(programs(name, px, italic, *delta)[1 if suffix else 0])
                    if not choices or choices[-1][1] != body:
                        choices.append((start - .5, body))
                if weight is None:
                    code = select(choices)
                else:
                    code = next(b for w, b in reversed(choices) if w <= max(weight, 200))
                sizes.append((px, code))
            fit = select(sizes, size=True)
            yield glyph, gate + fit + assemble("ELSE[]") + bytecode(glyph) + assemble("EIF[]")
