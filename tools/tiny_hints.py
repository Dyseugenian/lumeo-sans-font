"""Small-size detail fitting. All shifts are in 1/64 pixel after grid fitting."""
from consistency import AA
from mono_hints import program
from small_sizes import append, division, separate
from variable import bytecode, set_bytecode
from weight_hints import WEIGHT, assemble, fit_bars, normalized


def detail(px, weight, full, changes):
    """Taper over one master interval to avoid a sudden variable-weight cutoff."""
    end = full + 100
    if weight is not None and weight >= end:
        return b""
    # Named instances use the same endpoints. The variable prep restores
    # the weight coordinate before the 100–200 floor mapping.
    if weight is None:
        high = normalized(end)
        span = high - normalized(full)
        factor = f"""
            PUSH[] {high} {WEIGHT} RS[] SUB[] PUSH[] 0 MAX[]
            PUSH[] {span} MIN[] PUSH[] {span} DIV[]
        """
    else:
        factor = "PUSH[] 64"
    steps = []
    # SVTCA selects y for axis 0 and x for axis 1. Preserve the gain on
    # the stack throughout the contour, and leave phantom points alone.
    for axis, points, offset in changes:
        steps.append(f"SVTCA[{axis}]")
        for i in points:
            steps.append(f"""
                PUSH[] {i} {i} GC[0] PUSH[] 3 CINDEX[]
                PUSH[] {offset} MUL[] ADD[] SCFS[]
            """)
    return assemble(f"""
        MPPEM[] PUSH[] {px} EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
        PUSH[] 1 SZPS[] {factor} DUP[] IF[] {' '.join(steps)} EIF[] POP[] EIF[]
    """)


def square_end(a, b):
    # Align the two corners of a slanted end to a single pixel boundary.
    return f"""
        SVTCA[1] PUSH[] {a} {b} {a} GC[0] PUSH[] {b} GC[0] ADD[]
        PUSH[] 32 MUL[] PUSH[] 32 ADD[] FLOOR[]
        DUP[] PUSH[] 3 MINDEX[] SWAP[] SCFS[] SCFS[]
    """


def replace_program(font, glyph, code):
    if len(code) > 65535:
        raise ValueError("Instruction limit exceeded for small-size operator")
    set_bytecode(glyph, code)
    limits = font["maxp"]
    limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, len(code))


def fit_operators(font, italic):
    # The legacy programs switch fitted masters abruptly. At the two revised
    # digit heights, start from the interpolated outline, keep a visible bar
    # and reserve clearance around the dots or waves. The existing .case
    # composites then center the result on the numeric axis.
    for name in ("divide", "approxequal"):
        g = font["glyf"][name]
        if name == "divide":
            # Match the half-pixel minus in thin text. Apply the stronger
            # minimum only inside the two numeric composites, where the
            # bar can otherwise flip between three and four coverage steps.
            ys = [y for _, y in g.coordinates]
            formula = (assemble("MPPEM[] PUSH[] 10 EQ[] IF[]")
                       + fit_bars(name, ys, minimum=32) + assemble("EIF[]"))
            numeric = (assemble(f"""
                MPPEM[] PUSH[] 10 EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
                SVTCA[0] PUSH[] 1 SZPS[]
            """) + fit_bars(name, ys, minimum=58) + assemble("EIF[]"))
            for suffix in (".case", ".case.tf"):
                glyph = font["glyf"][name + suffix]
                replace_program(font, glyph, numeric + bytecode(glyph))
            indices = " ".join(map(str, range(len(g.coordinates))))
            formula += assemble(f"""
                PUSH[] {indices}
                MPPEM[] PUSH[] 10 EQ[] IF[] PUSH[] 224 ELSE[] PUSH[] 288 EIF[]
                PUSH[] 0 GC[0] PUSH[] 1 GC[0] ADD[] PUSH[] 32 MUL[]
                SUB[] PUSH[] {len(g.coordinates)} SLOOP[] SHPIX[]
            """) + division(13 if italic else 12)
        else:
            formula = separate(range(28), range(28, 56), 18, 32, 86)
        gate = assemble(f"""
            MPPEM[] PUSH[] 10 EQ[] MPPEM[] PUSH[] 17 EQ[] OR[]
            PUSH[] {AA} GETINFO[] AND[] IF[] SVTCA[0] PUSH[] 1 SZPS[]
        """)
        code = gate + formula + assemble("ELSE[]") + bytecode(g) + assemble("EIF[]")
        replace_program(font, g, code)


M_VERTEX = (1, (3, 9, 10), -12)


def fit_tiny(font, weight, italic):
    fit_operators(font, italic)
    cmap = font.getBestCmap()

    def fit(chars, ends, full, *changes, px=10):
        code = detail(px, weight, full, changes)
        if not code:
            return
        for char in chars:
            name = cmap[ord(char)]
            append(font, name, ends, code)
            if char.isdigit():
                append(font, name + ".tf", ends, code)

    # Move both sides of the curve together, leaving the stem weight intact.
    first = 24 if italic else 23
    fit("Ы", [12, first-1, first+3], 600 if italic else 300,
        (1, range(first, first+4), 19 if italic else 16),
        (1, (*range(3, 8), *range(15, 21)), -18 if italic else -24),
        (0, (0, 1, 2, 3, first-3, first-2, first-1), -10 if italic else -12))

    if not italic:
        fit("G", [39], 300, (0, (13, 14), 8))
        return

    # Keep diagonals connected and avoid false pinholes where they meet.
    fit("K", [18], 200, (1, (17,), 12))
    fit("k", [12], 200, (1, (3, 4), 4), px=14)
    fit("MМ", [12], 300, M_VERTEX)
    fit("Ж", [21], 300, (0, (1, 4, 5, 8, 9, 12, 15, 16, 19, 20), 12))
    fit("Ю", [31, 49], 300, (0, (14, 15), 4))
    fit("4", [9, 15], 200, (1, range(10, 16), 8))
    fit("6", [34, 51], 300, (0, (26, 27, 28, 42, 43, 44), -4))
    fit("Й", [27, 44], 200, (0, range(28, 45), 12))
    fit("Ё", [11, 23, 35], 300, (1, range(12, 24), 4), (1, range(24, 36), -4))
    fit("ы", [12, 21, 25], 500, (1, range(22, 26), 8), px=12)
    fit("¥", [22], 200, (1, (10, 11), 4))

    # Monochrome edge rounding is independent of antialiased fitting.
    for char, ends, sizes, code in (
        ("¥", [22], (9, 10), square_end(20, 21) + square_end(3, 4)),
        ("₽", [23, 27], (9, 12), square_end(24, 25) + square_end(26, 27)),
        ("ы", [12, 21, 25], (13,), "PUSH[] 22 25 20 PUSH[] 2 SLOOP[] SHPIX[]"),
    ):
        append(font, cmap[ord(char)], ends, program(dict.fromkeys(sizes, code), False))
