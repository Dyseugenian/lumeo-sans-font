"""Small-size detail fitting. All shifts are in 1/64 pixel after grid fitting."""
import json

from consistency import AA
from masters import SOURCES
from mono_hints import program
from nine_operators import operator_programs
from small_operators import fit_range
from small_sizes import append
from variable import set_bytecode
from weight_hints import WEIGHT, assemble, normalized, point_transitions


def detail(px, weight, full, changes, *, end=None):
    """Taper over at most one master interval to avoid a sudden variable-weight cutoff."""
    end = full + 100 if end is None else end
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


M_VERTEX = (1, (3, 9, 10), -12)


# The lowercase м has its own joint. The design of capital М is different.
M_SMALL = (1, (8,), 6)


def fit_thin_italic(font, weight):
    """Resolve gray pinholes and separate the stem of ы at 10 ppem."""
    cmap = font.getBestCmap()
    bowl = (*range(3, 8), *range(15, 21))
    # Fade out before the next rounding boundary for each contour.
    for char, ends, end, moves in (
        ("Ю", [31, 49], 250, [(0, (14, 15), -10)]),
        ("и", [11], 300, [(1, (8, 9), 8)]),
        ("м", [12], 300, [M_SMALL]),
        ("ф", [17, 35, 39], 250, [(1, (37, 38), 14)]),
        ("ы", [12, 21, 25], 280, [(1, (22, 23, 24, 25), 6), (1, bowl, -21)]),
    ):
        code = detail(10, weight, 200, moves, end=end)
        if code:
            append(font, cmap[ord(char)], ends, code)

    # On the binary grid a diagonal can split a counter in ф or fuse
    # the two strokes of ы. Move entire edges together, up to weight 250.
    if weight is None or weight <= 200:
        guard = ("PUSH[] 1" if weight is not None else
                 f"PUSH[] {WEIGHT} RS[] PUSH[] {normalized(250.5)} LT[]")
        for char, points, dx in (("ф", (36, 37, 38, 39), -8), ("ы", bowl, -24)):
            ids = " ".join(map(str, points))
            shift = f"PUSH[] {ids} {dx} PUSH[] {len(points)} SLOOP[] SHPIX[]"
            code = program({10: f"{guard} IF[] {shift} EIF[]"}, False)
            append(font, cmap[ord(char)], None, code)


def fit_transitions(font, italic, *, final=False):
    """Fit intermediate weights before detail hints or on the final text grid."""
    source = "text-steps.json" if final else "letter-steps.json"
    profiles = json.loads((SOURCES / "hinting" / source).read_text("utf8"))
    cmap = font.getBestCmap()
    guard = assemble(f"PUSH[] {AA} GETINFO[] IF[]")
    if final:
        # Restore access to X moves after the small-size cap and optical fits.
        guard += assemble("PUSH[] 4 3 INSTCTRL[] PUSH[] 1 SZPS[]")
    for char, profile in profiles["Italic" if italic else "Regular"].items():
        if not set(profile) <= set(map(str, range(9, 33))):
            raise ValueError(f"Invalid transition size for {char}")
        name = cmap[ord(char)]
        glyph = font["glyf"][name]
        code = point_transitions(len(glyph.coordinates), profile)
        guarded = guard + code + assemble("EIF[]")
        # Keep tabular digits and their proportional counterparts together.
        for suffix in ("", ".tf") if char.isdigit() else ("",):
            append(font, name + suffix, list(glyph.endPtsOfContours), guarded)


def fit_tiny(font, weight, italic):
    for glyph, code in operator_programs(font, weight, italic):
        replace_program(font, glyph, code)
    for glyph, code in fit_range(font, weight, italic):
        replace_program(font, glyph, code)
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

    fit_thin_italic(font, weight)

    # Monochrome edge rounding is independent of antialiased fitting.
    for char, ends, sizes, code in (
        ("¥", [22], (9, 10), square_end(20, 21) + square_end(3, 4)),
        ("₽", [23, 27], (9, 12), square_end(24, 25) + square_end(26, 27)),
        ("ы", [12, 21, 25], (13,), "PUSH[] 22 25 20 PUSH[] 2 SLOOP[] SHPIX[]"),
    ):
        append(font, cmap[ord(char)], ends, program(dict.fromkeys(sizes, code), False))
