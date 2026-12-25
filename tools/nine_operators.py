"""Nine-pixel operator fitting for antialiased TrueType rendering.

Use the interpolated design between masters. The two sides of each bar
cross the rasterizer's coverage boundaries gradually. Preserve the same
vertical fit for text, lining and tabular forms at this size.
"""
from consistency import AA
from variable import bytecode
from weight_hints import assemble, select


# (first weight, adjustment in 1/64 px). Measured on both DirectWrite
# smoothing paths, including all three horizontal phases and the .tf forms.
# Keep the 100–200 shared master and apply exactly the same fit in statics.
# Keep the thin waves off the row centers. Otherwise they can render as
# two straight one-pixel lines even when their summed coverage is stable.
WAVES = ((200, 17), (245, 15), (287, 12), (318, 10), (360, 7), (393, 5), (424, 2))
UPRIGHT = {
    "divide": ((200, -1), (239, -2), (459, 1), (523, 0)),
    "approxequal": WAVES,
    "lessequal": ((200, -1), (302, 2)),
    "greaterequal": ((200, 0), (317, -2), (397, -1)),
}
ITALIC = {
    "divide": ((200, 1), (391, 2), (409, 0), (459, 2), (523, 0)),
    "approxequal": WAVES,
    "lessequal": ((200, -2),),
    "greaterequal": ((200, -2),),
}


def center(points, low, high, target):
    """Translate a contour by the difference between two midpoints."""
    ids = " ".join(map(str, points))
    return f"""
        PUSH[] {ids} PUSH[] {target}
        PUSH[] {low} GC[0] PUSH[] {high} GC[0] ADD[] PUSH[] 32 MUL[]
        SUB[] PUSH[] {len(points)} SLOOP[] SHPIX[]
    """


def bar(order, target, minimum=32):
    # Keep the midpoint at the target row. Stagger the edge crossings by
    # at most 9/64 px so a whole horizontal stroke cannot switch at once.
    top, bottom, low, high = order
    code = f"""
        PUSH[] {top} GC[0] PUSH[] {bottom} GC[0] SUB[]
        PUSH[] {minimum} MAX[] PUSH[] 32 MUL[]
    """
    for point, side, tilt in ((top, "ADD", 5), (bottom, "SUB", 9),
                              (low, "SUB", -5), (high, "ADD", -9)):
        code += f"PUSH[] {point} {target+tilt} PUSH[] 3 CINDEX[] {side}[] SCFS[] "
    return code + "POP[] "


def programs(name, italic, shift):
    """Provide one fit for the base and one for its numeric composites."""
    if name == "divide":
        half = 13 if italic else 12
        base = (bar((0, 1, 2, 3), 192, 48)
                + center(range(4, 4+half), 4, 10, 32+shift)
                + center(range(4+half, 4+2*half), 4+half, 10+half, 352-shift))
        # The right end of the bar is 7/64 px above its optical midpoint.
        return base, center(range(4+2*half), 0, 1, 192+7)
    if name == "approxequal":
        base = (center(range(28), 4, 18, 288+shift)
                + center(range(28, 56), 32, 46, 96-shift))
        return base, center(range(56), 4, 18, 288+shift)

    less = name == "lessequal"
    low, high = (13, 6) if less else (5, 12)
    target = 256 + (shift if italic else 0)
    base = (bar((3, 0, 1, 2) if less else (2, 3, 0, 1), 32)
            + center(range(4, 14), low, high, target))
    if not italic:
        # Shift the complete chevron, leaving its shape and the bar intact.
        base += f" SVTCA[1] PUSH[] 4 5 6 7 8 9 10 11 12 13 {shift} PUSH[] 10 SLOOP[] SHPIX[]"
    return base, center(range(14), low, high, target)


def operator_programs(font, weight, italic):
    gate = assemble(f"""
        MPPEM[] PUSH[] 9 EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
        SVTCA[0] PUSH[] 1 SZPS[]
    """)
    for name, profile in (ITALIC if italic else UPRIGHT).items():
        for suffix in ("", ".case", ".case.tf"):
            g = font["glyf"][name + suffix]
            entries = [(w - .5, assemble(programs(name, italic, shift)[1 if suffix else 0]))
                       for w, shift in profile]
            if weight is not None:
                fit = next(body for w, body in reversed(entries) if w <= max(weight, 200))
            elif all(code == entries[0][1] for _, code in entries):
                fit = entries[0][1]
            else:
                fit = select(entries)
            yield g, gate + fit + assemble("ELSE[]") + bytecode(g) + assemble("EIF[]")
