"""Preserve distinguishing features after the existing master/variable fit.

Only change instructed positions, never the source outline or either advance
point. All distances in assembly are 26.6 pixels. Keep the same program in
both exports except for monochrome weight dispatch.
"""
from fontTools.ttLib.tables.ttProgram import Program

from mono_hints import edge, move, program
from weight_hints import WEIGHT, assemble, normalized

# First ppem of each step and the heaviest visible weight at that size.
CAPS = ((1, 700), (10, 750), (11, 800), (12, 850))


def append(font, name, ends, code):
    glyph = font["glyf"][name]
    if ends is not None and list(glyph.getCoordinates(font["glyf"])[1]) != ends:
        raise ValueError(f"Review small-size point indices for {name}")
    if not hasattr(glyph, "program"):
        glyph.program = Program()
        glyph.program.fromBytecode(b"")
    new = glyph.program.getBytecode() + code
    if len(new) > 65535:
        raise ValueError(f"Instruction limit exceeded for {name}")
    glyph.program.fromBytecode(new)
    limits = font["maxp"]
    limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, len(new))


def small(body, last=18):
    return assemble(f"""
        MPPEM[] PUSH[] 9 GTEQ[] MPPEM[] PUSH[] {last} LTEQ[] AND[] IF[]
        SVTCA[0] PUSH[] 1 SZPS[] {body}
        EIF[]
    """)


def division(half):
    # Points 0/1 are the top/bottom of the bar. Move the two complete
    # contours independently, keeping a light row either side of the bar.
    upper = 4 + half
    bottom = " ".join(map(str, range(4, upper)))
    top = " ".join(map(str, range(upper, upper + half)))
    return small(f"""
        PUSH[] {bottom}
        PUSH[] 1 GC[0] PUSH[] 84 SUB[]
        PUSH[] 10 GC[0] SUB[] PUSH[] 0 MIN[] PUSH[] {half} SLOOP[] SHPIX[]
        PUSH[] {top}
        PUSH[] 0 GC[0] PUSH[] 84 ADD[]
        PUSH[] {upper} GC[0] SUB[] PUSH[] 0 MAX[] PUSH[] {half} SLOOP[] SHPIX[]
    """, 24)


def aperture(six, *, clearance=54, last=18):
    # Open the terminal without moving the bowl, sidebearings or baseline.
    # Keep individual corrections within 36/64 px.
    high, low = (14, 27) if six else (17, 4)
    a, b = (14, 15) if six else (4, 5)
    sign = "" if six else "NEG[]"
    return small(f"""
        PUSH[] {clearance} {high} GC[0] PUSH[] {low} GC[0] SUB[] SUB[]
        PUSH[] 0 MAX[] PUSH[] 36 MIN[]
        {sign}
        PUSH[] {a} {b} PUSH[] 3 MINDEX[] PUSH[] 2 SLOOP[] SHPIX[]
    """, last)


def separate(upper, lower, low, high, minimum):
    # Opposite translations preserve the optical center of the whole sign.
    # Round the shift to a quarter pixel. Otherwise a thin horizontal bar
    # can lose a full coverage step merely because we moved it up or down.
    return small(f"""
        PUSH[] {minimum} {low} GC[0] PUSH[] {high} GC[0] SUB[] SUB[]
        PUSH[] 0 MAX[] PUSH[] 32 MUL[]
        PUSH[] 256 MUL[] PUSH[] 32 ADD[] FLOOR[] PUSH[] 16 MUL[]
        DUP[] PUSH[] {' '.join(map(str, upper))} PUSH[] {len(upper)+1} MINDEX[]
        PUSH[] {len(upper)} SLOOP[] SHPIX[]
        NEG[] PUSH[] {' '.join(map(str, lower))} PUSH[] {len(lower)+1} MINDEX[]
        PUSH[] {len(lower)} SLOOP[] SHPIX[]
    """, 24)


def distinguish(font, weight, italic):
    """Prevent identical one-bit silhouettes. Storage uses the remapped axis."""
    def rule(ch, ends, size, lo, hi, code, suffix=""):
        if weight is not None and not lo <= max(weight, 200) < hi:
            return
        if weight is None:
            code = f"""
                PUSH[] {WEIGHT} RS[] PUSH[] {normalized(lo)} GTEQ[]
                PUSH[] {WEIGHT} RS[] PUSH[] {normalized(hi)} LT[] AND[] IF[]
                {code} EIF[]
            """
        append(font, font.getBestCmap()[ord(ch)] + suffix, ends, program({size: code}, False))

    # A heavy 9 px terminal can meet the bowl even with the antialiased fit.
    for ch, first, shift in (("6", 13, .45), ("9", 3, -.45)):
        for suffix in ("", ".tf"):
            rule(ch, [34, 51], 9, 800, 901, "SVTCA[0] " + move(range(first, first + 4), shift), suffix)
    if italic:
        rule("6", [34, 51], 9, 800, 901, move(range(22, 25), -.25))
        rule("≤", [3, 13], 9, 800, 901, move((12, 13), .4))
        rule("I", [11], 10, 600, 901, edge((0, 1), -.75) + " " + edge((6, 7), 4))
        return
    rule("I", [11], 18, 590, 640, edge((0, 1, 4, 5), 0) + " " + edge((6, 7, 10, 11), 5))
    for ch, ends in (("и", [11]), ("й", [11, 27])):
        rule(ch, ends, 9, 190, 280, edge((5, 6), 0) + " " + edge((4, 7, 8, 9), 1))
        rule(ch, ends, 11, 860, 901, edge((1, 2, 3, 10), 5))
    rule("[", [7], 9, 190, 280, edge((2, 3, 6, 7), 3))
    rule("]", [7], 9, 190, 280, edge((0, 1, 4, 5), 0))
    rule("(", [16], 9, 190, 235, move((3, 4, 5, 6, 12, 13, 14, 15), .75))
    rule(")", [16], 9, 190, 235, move((0, 1, 7, 8, 9, 10, 15, 16), -.75))


def regular_details(font, variable):
    # Keep the top and bottom eyes the same size on a 9 px monochrome grid.
    top = move(range(32), -.5)
    for name, ends, bottom in (
        ("percent", [17, 31, 49, 63, 67], move(range(32, 64), .625)),
        ("perthousand", [17, 31, 49, 63, 81, 95, 99],
         move(range(32, 64), -.35) + " " + move(range(64, 96), .25)),
    ):
        append(font, name, ends, program({9: top + " " + bottom}, variable))
    for name, xs in (("quotedblleft", (0, 1, 2, 2)), ("quotedblright", (0, 0, 2, 1))):
        pair = " ".join(edge([i], xs[i % 4] + 3 * (i // 4)) for i in range(8))
        rules = dict.fromkeys(range(9, 14), pair)
        if name == "quotedblleft":
            rules[18] = move(range(4, 8), 1)
        append(font, name, [3, 7], program(rules, variable))


# On short bowls, rounding both the waist and the cap to whole pixels can
# move a junction by an entire row. Keep the fitted outer height and fit the
# internal curves proportionally. GC[1] reads the actual interpolated design.
PROPORTIONAL = "5689БЗRЯяBВ"


def proportional_fit(glyph, char, italic):
    if glyph.isComposite():
        raise ValueError(f"Review composite outline for {char}")
    ys = [y for _, y in glyph.coordinates]
    low, high = ys.index(min(ys)), ys.index(max(ys))
    # Map each original Y to the fitted range. Leave both anchors untouched
    # so every point uses the same origin and span. No X or advance changes.
    moves = " ".join(f"""
        PUSH[] {i} {i} GC[1] PUSH[] {low} GC[1] SUB[]
        PUSH[] {high} GC[0] PUSH[] {low} GC[0] SUB[] MUL[]
        PUSH[] {high} GC[1] PUSH[] {low} GC[1] SUB[] DIV[]
        PUSH[] {low} GC[0] ADD[] SCFS[]
    """ for i in range(len(ys)) if i not in (low, high))
    # GETINFO selectors for grayscale and ClearType. Monochrome has its own
    # fitting rules. Limit this to the size band below the 20 px reference.
    antialias = 0x1860
    code = assemble(f"""
        MPPEM[] PUSH[] 14 GTEQ[] MPPEM[] PUSH[] 19 LTEQ[] AND[]
        PUSH[] {antialias} GETINFO[] PUSH[] 0 NEQ[] AND[] IF[]
        SVTCA[0] PUSH[] 1 SZPS[] {moves}
    """)
    if char in "69":
        # Sloping terminals need more room at the diagonal junction.
        code += aperture(char == "6", clearance=72 if italic else 54, last=19)
    return code + assemble("EIF[]")


def fit_proportions(font, italic):
    cmap = font.getBestCmap()
    for char in PROPORTIONAL:
        for suffix in ("", ".tf") if char.isdigit() else ("",):
            name = cmap[ord(char)] + suffix
            glyph = font["glyf"][name]
            code = proportional_fit(glyph, char, italic)
            append(font, name, None, code)


def fit_small_sizes(font, weight, italic):
    half = 13 if italic else 12
    for name in ("divide", "divide.case", "divide.case.tf"):
        append(font, name, [3, 3 + half, 3 + 2 * half], division(half))
    for digit in ("six", "nine"):
        for suffix in ("", ".tf"):
            append(font, digit + suffix, [34, 51], aperture(digit == "six"))
    for name, low, high in (("lessequal", 13, 2), ("greaterequal", 5, 1)):
        append(font, name, [3, 13], separate(range(4, 14), range(4), low, high, 86))
    # Keep a wave in both strokes at 9 px. Fractional translations on a
    # binary grid can turn both waves into straight horizontal lines.
    waves = program({9: "SVTCA[0] " + move(range(28), 1) + " " + move(range(28, 56), -1)}, False)
    waves += separate(range(28), range(28, 56), 18, 32, 86)
    append(font, "approxequal", [27, 55], waves)
    fit_proportions(font, italic)
    distinguish(font, weight, italic)
    if not italic and weight in (400, None):
        regular_details(font, weight is None)
        for suffix in ("", ".tf"):
            append(font, "three" + suffix, [44], program({9: move((15, 16), 1)}, weight is None))
            append(font, "six" + suffix, [34, 51], program(dict.fromkeys(
                (14,) if suffix else (15, 16), move(range(22, 25), .65)), weight is None))
