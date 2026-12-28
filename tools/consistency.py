"""Shared screen alignment and spacing rules for the Lumeo masters."""
from copy import deepcopy
from functools import lru_cache
from unicodedata import category
from fontTools.otlLib.builder import buildValue

from compact import FIGURES, tracking
from kerning import append_pairs
from small_sizes import aperture, append
from weight_hints import WEIGHT, assemble, normalized, select

# Right-hand spacing added to the existing kern data, in design units.
# The original class pairs can subtract 162 units even when the top bars
# face each other. Preserve all other class members and tabular figures.
GAPS = {
    "Г7": (116, 202), "T7": (76, 174), "Т7": (76, 174),
    "A1": (52, 132), "А1": (52, 132), "ww": (0, 104),
    "\\j": (24, 122), "_y": (60, 108), "_у": (60, 108), "(j": (0, 96),
}


def fit_pairs(font, weight, italic):
    cmap = font.getBestCmap()
    pairs = {}
    for (a, b), (light, black) in GAPS.items():
        amount = round(light + (black - light) * (weight - 200) / 700)
        names = cmap[ord(a)], cmap[ord(b)]
        pairs[names] = (buildValue({"XAdvance": amount}), None)
    # At 9–10 px the foot of 1 crowds a decimal separator and facing
    # bowls can bridge, including the percent ring beside Latin/Cyrillic o.
    protected = ("06", "38", "58", "68", "88") if italic else ("34", "64", "84")
    for a, b in (".1", ",1", "%o", "%о", *protected):
        names = cmap[ord(a)], cmap[ord(b)]
        pairs[names] = (buildValue({"XAdvance": tracking(FIGURES[a], weight)}), None)
    append_pairs(font, pairs)


def align_italic_yeru(font, weight):
    # Ease the transition from Regular to Black. Forcing the narrower
    # upright gap closes tiny italic counters. Share the shift between
    # the bowl and stem without moving the accent or changing the advance.
    gap = {500: 4, 600: 16, 700: -18, 800: -9}.get(weight, 0)
    if not gap:
        return
    for name in ("uni044B", "uni04F9", "uni04F9.ss07"):
        g = font["glyf"][name]
        assert list(g.endPtsOfContours[:3]) == [12, 21, 25]
        for i in range(26):
            x, y = g.coordinates[i]
            g.coordinates[i] = x + round(gap / 2) - (gap if i >= 22 else 0), y
        g.recalcBounds(font["glyf"])
        font["hmtx"][name] = font["hmtx"][name][0], g.xMin


def math_forms(font):
    # The derived operators have no contextual alternates in the source.
    # Retain the lining drawings for the existing uppercase/numeric GSUB
    # rules and give lowercase formulas the same design axis as '='.
    cmap, glyf = font.getBestCmap(), font["glyf"]
    axis = (glyf["equal"].yMin + glyf["equal"].yMax) / 2
    order = list(font.getGlyphOrder())
    names = {}
    for ch in "≡∼≪≫":
        name = cmap[ord(ch)]
        alt = name + ".case"
        names[name] = alt
        g = glyf[name]
        glyf[alt] = deepcopy(g)
        font["hmtx"][alt] = font["hmtx"][name]
        g.coordinates.translate((0, round(axis - (g.yMin + g.yMax) / 2)))
        g.recalcBounds(glyf)
    font.setGlyphOrder(order + list(names.values()))
    for lookup in font["GSUB"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if getattr(sub, "mapping", {}).get("equal") == "equal.case":
                sub.mapping.update(names)
            for group in ("InputCoverage", "BacktrackCoverage", "LookAheadCoverage"):
                for coverage in getattr(sub, group, ()):
                    if "equal" in coverage.glyphs and "less" in coverage.glyphs:
                        coverage.glyphs = sorted(set(coverage.glyphs).union(names), key=font.getGlyphID)


def prepare_spacing(font, weight, italic):
    fit_pairs(font, weight, italic)
    if weight == 900:
        # The two overhangs of w otherwise touch even with kerning disabled.
        advance, left = font["hmtx"]["w"]
        font["hmtx"]["w"] = advance + 8, left
    if italic:
        align_italic_yeru(font, weight)
    math_forms(font)


# Express the edits as a proportional adjustment to the fitted cap span.
# Keep descenders fixed and translate accents above the span as a unit.
CAPS = "ABCDEFGHIJKLMNOPQRSTUVWXYZАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ0123456789"
HEIGHT_EDITS = {10: (8, 7), 17: (11, 12), 25: (18, 17)}
AA = 0x1860


# The source program defines functions 0..139 and the variable fitter
# reserves 140. Share the point transform across letters and weights.
HEIGHT_FUNCTION = 141


def install_height_function(font):
    # LOOPCALL keeps (clamp, signed divisor, point) on the stack. The
    # clipped contribution is one pixel at cap height and zero at baseline.
    function = assemble(f"""
        PUSH[] {HEIGHT_FUNCTION} FDEF[]
          DUP[] DUP[] GC[0] DUP[] PUSH[] 0 MAX[]
          PUSH[] 6 CINDEX[] MIN[] PUSH[] 5 CINDEX[] DIV[] ADD[] SCFS[]
          PUSH[] 1 ADD[]
        ENDF[]
    """)
    limits = font["maxp"]
    if limits.maxFunctionDefs > HEIGHT_FUNCTION + 1:
        raise ValueError("Review the shared height function index")
    fpgm = font["fpgm"].program
    fpgm.fromBytecode(fpgm.getBytecode() + function)
    limits.maxFunctionDefs = HEIGHT_FUNCTION + 2


@lru_cache(maxsize=None)
def height_program(count):
    choices = []
    for px, (old, new) in HEIGHT_EDITS.items():
        choices.append((px, assemble(f"PUSH[] {old*64} {old*64*(new-old)}")))
    return (assemble(f"""
        MPPEM[] PUSH[] 10 EQ[] MPPEM[] PUSH[] 17 EQ[] OR[]
        MPPEM[] PUSH[] 25 EQ[] OR[] PUSH[] {AA} GETINFO[] AND[] IF[]
        SVTCA[0] PUSH[] 1 SZPS[]
    """) + select(choices, size=True) + assemble(f"""
        PUSH[] 0 {count} {HEIGHT_FUNCTION} LOOPCALL[] POP[] POP[] POP[] EIF[]
    """))


def ascender(points):
    levels = (7, 8, 8, 9, 9, 10, 11, 12, 12, 13, 14, 15,
              15, 16, 16, 17, 18, 19, 20, 20, 21, 21, 22, 23)
    target = select([(px, assemble(f"PUSH[] {v*64}")) for px, v in enumerate(levels, 9)], size=True)
    # All five flat tops share a 1445/2048 em design height. Use one
    # rounded level, with no separate rounding for the two stem corners.
    edges = " ".join(f"PUSH[] {i}" for i in points)
    return assemble(f"""
        MPPEM[] PUSH[] 9 GTEQ[] MPPEM[] PUSH[] 32 LTEQ[] AND[]
        PUSH[] {AA} GETINFO[] AND[] IF[] SVTCA[0] PUSH[] 1 SZPS[]
        {edges}
    """) + target + assemble("""
        DUP[] PUSH[] 3 MINDEX[] SWAP[] SCFS[] SCFS[] EIF[]
    """)


def yo_body():
    # Match the unaccented italic е while leaving its two dots in place.
    height = [12, 12, 13, 14, 14, 15, 15, 16, 16, 17, 17]
    fit = select([(px, assemble(f"PUSH[] {v*64}")) for px, v in enumerate(height, 22)], size=True)
    steps = " ".join(f"""
        PUSH[] {i} {i} GC[1] PUSH[] 0 GC[1] SUB[] PUSH[] 4 CINDEX[] MUL[] PUSH[] 3 CINDEX[] DIV[] SCFS[]
    """ for i in range(45))
    return (assemble(f"""
        MPPEM[] PUSH[] 22 GTEQ[] MPPEM[] PUSH[] 32 LTEQ[] AND[]
        PUSH[] {AA} GETINFO[] AND[] IF[] SVTCA[0] PUSH[] 1 SZPS[]
    """) + fit + assemble("PUSH[] 9 GC[1] PUSH[] 0 GC[1] SUB[] " + steps + " POP[] POP[] EIF[]"))


def currency(ruble):
    # Choose a common clear row between the two fitted bars. Leave a
    # minimum of 3/4 pixel of ink on the outside edge of each bar.
    lower = ((25, 26), (24, 27)) if ruble else ((2, 3, 21, 22), (4, 5, 19, 20))
    upper = ((0, 1, 23), (2, 3, 4)) if ruble else ((6, 7, 17, 18), (8, 9, 15, 16))
    def bound(indices, delta, op):
        return " ".join(f"""
            PUSH[] {i} {i} GC[0] PUSH[] 3 CINDEX[] PUSH[] {delta} ADD[] {op}[] SCFS[]
        """ for i in indices)
    return assemble(f"""
        MPPEM[] PUSH[] 9 GTEQ[] MPPEM[] PUSH[] 32 LTEQ[] AND[] IF[]
        SVTCA[0] PUSH[] 1 SZPS[]
        PUSH[] {lower[1][0]} GC[0] PUSH[] {upper[0][0]} GC[0] ADD[]
        PUSH[] 32 MUL[] PUSH[] 12 SUB[] FLOOR[]
        {bound(lower[1], 6, 'MIN')} {bound(lower[0], -42, 'MIN')}
        {bound(upper[0], 58, 'MAX')} {bound(upper[1], 106, 'MAX')}
        POP[] EIF[]
    """)


def math_axis(name, count):
    # Correct the one-row split on the text axis. Integer translations for
    # + and ≠ preserve the subpixel phases of the fitted operator profile.
    edges = {"plus": (2, 3), "notequal": (2, 7), "equal": (1, 4), "minus": (0, 1)}
    lo, hi = edges[name]
    snap = "PUSH[] 32 ADD[] FLOOR[]" if name in ("plus", "notequal") else ""
    points = " ".join(map(str, range(count)))
    return assemble(f"""
        MPPEM[] PUSH[] 16 EQ[] MPPEM[] PUSH[] 17 EQ[] OR[] IF[]
        SVTCA[0] PUSH[] 1 SZPS[] PUSH[] {points}
        PUSH[] 304 {lo} GC[0] PUSH[] {hi} GC[0] ADD[] PUSH[] 32 MUL[]
        SUB[] {snap} PUSH[] {count} SLOOP[] SHPIX[] EIF[]
    """)


# At 10 px, scaling the hinted middle bars of these forms amplifies
# 1/64-pixel rounding changes around weight midpoints. Map the design
# directly to the fitted seven rows. Accents keep their fitted separation.
DESIGN_FIT = "BEFGIJPRUZБВЕЁЛПРШЭЯ12"


def design_fit(glyph, char, end=None):
    if end is None:
        end = glyph.endPtsOfContours[0] + 1 if char == "Ё" else len(glyph.coordinates)
    ys = [y for x, y in glyph.coordinates[:end]]
    lo, hi = ys.index(min(ys)), ys.index(max(ys))
    commands = " ".join(f"""
        PUSH[] {i} {i} GC[1] PUSH[] {lo} GC[1] SUB[]
        PUSH[] 448 MUL[] PUSH[] {hi} GC[1] PUSH[] {lo} GC[1] SUB[] DIV[] SCFS[]
    """ for i in range(end))
    return assemble(f"""
        MPPEM[] PUSH[] 10 EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
        SVTCA[0] PUSH[] 1 SZPS[] {commands} EIF[]
    """)


def shared_body(font, name):
    """Find the longest reviewed capital that begins this glyph's outline."""
    cmap, glyf = font.getBestCmap(), font["glyf"]
    glyph = glyf[name]
    best = None, 0
    for ch in CAPS:
        body = glyf[cmap[ord(ch)]].coordinates
        count = len(body)
        if ch.isdigit() or count <= best[1] or count - 1 not in glyph.endPtsOfContours:
            continue
        # Horizontal placement can differ, by a rounded unit in light italics.
        pairs = list(zip(glyph.coordinates, body))
        shifts = [a[0] - b[0] for a, b in pairs]
        if all(a[1] == b[1] for a, b in pairs) and max(shifts) - min(shifts) <= 2:
            best = ch, count
    return best


def other_capitals(font):
    """Encoded capitals outside CAPS and their alternates."""
    cmap, glyf = font.getBestCmap(), font["glyf"]
    reviewed = {cmap[ord(ch)] for ch in CAPS}
    capitals = {name for code, name in cmap.items() if category(chr(code)) in ("Lu", "Lt")}
    for name in font.getGlyphOrder():
        base, _, suffix = name.partition(".")
        if name in reviewed or not (name in capitals or base in capitals and
                                    suffix in ("1", "ss03", "ss07", "1.ss03", "1.ss07")):
            continue
        # Composites inherit the adjustment from their component letters.
        if glyf[name].numberOfContours > 0:
            yield name


# These capitals have no source hints or have hints that miss the shared
# level at several sizes.
LEVEL_CAPITALS = """
    degreekelvin uni212B uni0222 uni01C4 uniA78D uniA7AA uniA7AE uniA7AD uniA7B2 uni052E Fturn
    uni0401.ss07 uni0226.ss07 uni022A.ss07 uni022E.ss07 uni03D4.ss07
    uni04DA.ss07 uni04DC.ss07 uni04DE.ss07 uni04E4.ss07 uni04EA.ss07
    uni04EC.ss07 uni04F0.ss07 uni04F4.ss07 uni04F8.ss07
""".split()
CAP_ROWS = (6, 7, 8, 9, 9, 10, 10, 11, 12, 13, 13, 14,
            14, 15, 15, 16, 17, 18, 19, 19, 20, 20, 21, 21)


def level_capital(glyph):
    """Scale the fitted body to the cap height and carry its accents along."""
    ys = [y for _, y in glyph.coordinates]
    # Flat tops reach 1386 units and round ones about 1404. Accents start higher.
    top = ys.index(max(y for y in ys if y <= 1410))
    target = select([(px, assemble(f"PUSH[] {rows*64}")) for px, rows in enumerate(CAP_ROWS, 9)], size=True)
    # Keep (difference, old height) below each point's clipped contribution.
    steps = " ".join(f"""
        PUSH[] {i} {i} GC[0] DUP[] PUSH[] 0 MAX[] PUSH[] 4 CINDEX[] MIN[]
        PUSH[] 5 CINDEX[] MUL[] PUSH[] 4 CINDEX[] DIV[] ADD[] SCFS[]
    """ for i in range(len(ys)))
    return (assemble(f"""
        MPPEM[] PUSH[] 9 GTEQ[] MPPEM[] PUSH[] 32 LTEQ[] AND[]
        PUSH[] {AA} GETINFO[] AND[] IF[] SVTCA[0] PUSH[] 1 SZPS[]
    """) + target + assemble(f"PUSH[] {top} GC[0] DUP[] ROLL[] SWAP[] SUB[] SWAP[] {steps} POP[] POP[] EIF[]"))


def hbar_crossbar(upper, lower, center):
    # Measure the original thickness, independent of the fitted stem height.
    # Keep the two centers two rows apart and leave the middle row clear.
    half = f"""
        PUSH[] {upper[0]} GC[1] PUSH[] {lower[0]} GC[1] SUB[]
        PUSH[] 32 MUL[] PUSH[] 16 MAX[] PUSH[] 39 MIN[]
    """
    return " ".join(f"PUSH[] {point} {center} {half} {op}[] SCFS[]"
                    for side, op in ((upper, "ADD"), (lower, "SUB")) for point in side)


def schwa_body(name, italic):
    # Ə has one extra point before the crossbar. Shift both edges together
    # and lift the open terminal without pulling its controls below the tip.
    first = 6 if name == "uni018F" else 5
    center, tip = (204, 320) if italic and name == "uni04DA" else (210, 336)
    bar = " ".join(map(str, range(first, first + 5)))
    code = f"""
        PUSH[] {center} PUSH[] {first} GC[0] PUSH[] {first+2} GC[0]
        ADD[] PUSH[] 32 MUL[] SUB[]
        PUSH[] {bar} PUSH[] 6 MINDEX[] PUSH[] 5 SLOOP[] SHPIX[]
        PUSH[] {first+21} {tip} SCFS[] PUSH[] {first+22} {tip} SCFS[]
    """
    for i in (first + 20, first + 23):
        code += f" PUSH[] {i} {i} GC[0] PUSH[] {tip} MAX[] SCFS[]"
    if italic and name == "uni018F":
        code += " SVTCA[1] PUSH[] 9 10 11 12 4 PUSH[] 4 SLOOP[] SHPIX[]"
    if name == "uni04DA":
        # Move both round dots of Ӛ as a unit if they encroach on the gap.
        dots = " ".join(map(str, range(41, 65)))
        code += f"""
            PUSH[] 512 PUSH[] 41 GC[0] SUB[] PUSH[] 0 MAX[]
            PUSH[] {dots} PUSH[] 25 MINDEX[] PUSH[] 24 SLOOP[] SHPIX[]
        """
    return code


# Outward displacement of each square dot, in 1/64 px (upright, italic).
# The two four-point contours follow the body in both slopes.
DOT_SPREAD = {
    "uni0401.ss07": (16, 16), "uni04DA.ss07": (12, 16),
    "uni04DC.ss07": (16, 28), "uni04DE.ss07": (24, 16),
    "uni04E4.ss07": (20, 24), "uni04EA.ss07": (20, 20),
    "uni04EC.ss07": (16, 12), "uni04F0.ss07": (10, 16),
    "uni04F4.ss07": (16, 24), "uni04F8.ss07": (12, 24),
}


def square_dots(name, first, italic):
    # Anchor the dots independently of the body fit. A seven-row capital
    # leaves row eight empty. Retain the slant and bound the dot height.
    spread = DOT_SPREAD[name][int(italic)]
    # Keep the italic dots clear of the diagonal strokes below. On Ӝ
    # let the ink grow from half a row to one row between the light
    # and regular cuts, keeping three-quarter-row dots unchanged.
    tall = italic and name == "uni04DC.ss07"
    scale = "PUSH[] 128 MUL[] PUSH[] 48 SUB[]" if tall else ""
    maximum = 64 if tall else 72
    left = 9 if italic and name == "uni04E4.ss07" else spread
    minimum = 32 if italic and name in ("uni04DC.ss07", "uni04E4.ss07") else 48
    code = []
    for i in (first, first + 4):
        for j in (i, i + 3):
            code.append(f"PUSH[] {j} 512 SCFS[]")
        for j in (i + 1, i + 2):
            code.append(f"""
                PUSH[] {j} {j} GC[1] PUSH[] {first} GC[1] SUB[]
                {scale} PUSH[] {minimum} MAX[] PUSH[] {maximum} MIN[] PUSH[] 512 ADD[] SCFS[]
            """)
    code.append("SVTCA[1]")
    for i, dx in ((first, -left), (first + 4, spread)):
        code.append(f"PUSH[] {i} {i+1} {i+2} {i+3} {dx} PUSH[] 4 SLOOP[] SHPIX[]")
    return " ".join(code)


def capital_details(font, italic):
    """Restore inner clearances after the shared seven-row fit at 10 ppem."""
    def add(name, ends, body):
        append(font, name, ends, assemble(f"""
            MPPEM[] PUSH[] 10 EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
            PUSH[] 1 SZPS[] SVTCA[0] {body} EIF[]
        """))

    add("Hbar", [3, 15], hbar_crossbar((0, 3), (1, 2), 352) + " " +
        hbar_crossbar((7, 8), (13, 14), 224))
    for name, ends in (("uni04D8", [40]), ("uni018F", [40]),
                       ("uni04DA", [40, 52, 64]), ("uni04DA.ss07", [40, 44, 48])):
        add(name, ends, schwa_body(name, italic))
    for name in DOT_SPREAD:
        glyph = font["glyf"][name]
        first = len(glyph.coordinates) - 8
        if list(glyph.endPtsOfContours[-3:]) != [first - 1, first + 3, first + 7]:
            raise ValueError(f"Review square dot contours of {name}")
        add(name, None, square_dots(name, first, italic))


def terminal_clearance(first, high, low):
    """Move the tip of 6 or 9 away from its bowl, preserving the inner turn."""
    turn_top, turn_bottom = (18, 15) if first == 14 else (5, 8)
    # Aim for 1/16 em, capped at two pixels. Limit travel to 36/64 px
    # and roughly a third of the inner turn's depth in heavier weights.
    # Both ends of the tip move together. The adjacent controls follow
    # halfway, leaving the crown, bowl and all X coordinates untouched.
    return assemble(f"""
        MPPEM[] PUSH[] 24 GTEQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
        PUSH[] 1 SZPS[] SVTCA[0]
        MPPEM[] PUSH[] 256 MUL[] PUSH[] 128 MIN[]
        PUSH[] {high} GC[0] PUSH[] {low} GC[0] SUB[] SUB[]
        PUSH[] 36 MIN[]
        PUSH[] {turn_top} GC[0] PUSH[] {turn_bottom} GC[0] SUB[] PUSH[] 21 MUL[] MIN[]
        PUSH[] 0 MAX[] {'NEG[]' if first == 4 else ''}
        DUP[] PUSH[] 32 MUL[]
        PUSH[] {first-1} {first-1} GC[0] PUSH[] 3 CINDEX[] ADD[] SCFS[]
        PUSH[] {first+2} {first+2} GC[0] PUSH[] 3 MINDEX[] ADD[] SCFS[]
        PUSH[] {first} {first} GC[0] PUSH[] 3 CINDEX[] ADD[] SCFS[]
        PUSH[] {first+1} {first+1} GC[0] PUSH[] 3 MINDEX[] ADD[] SCFS[]
        EIF[]
    """)


def weight_ramp(weight, start, full):
    """Push a 26.6 fraction. Each ramp stays on one side of Regular."""
    if weight is not None:
        return f"PUSH[] {round(64 * max(0, min(1, (weight-start)/(full-start))))}"
    lo, hi = normalized(start), normalized(full)
    return f"""
        PUSH[] {WEIGHT} RS[] PUSH[] {lo} SUB[] PUSH[] 0 MAX[]
        PUSH[] {hi-lo} DIV[] PUSH[] 64 MIN[]
    """


def shift_points(*points):
    """Translate along the active axis, leaving the displacement on the stack."""
    return " ".join(f"PUSH[] {i} {i} GC[0] PUSH[] 3 CINDEX[] ADD[] SCFS[]" for i in points)


def leg_lift(font, *, ruble):
    """Expose the stem below the bar without moving either end of the glyph."""
    # Target 1/4 of cap height on 4 and 3/16 on ₽. Limit the lift by the
    # remaining white space in the triangle or bowl, even at Black.
    # MPPEM is an integer, so the two travel limits are in 1/4096 em.
    if ruble:
        start, light = 18, 600
        cap, bar, fraction, limit = 15, 25, 12, 204
        top, bottom, share = 12, 3, 21
    else:
        start, light = 16, 350
        cap, bar, fraction, limit = 2, 0, 16, 220
        top, bottom, share = 5, 7, 14

    # Fade in with t²(3 - 2t). Each interval stays on one side of Regular,
    # so the normalized weight is linear within it.
    weight = None if "fvar" in font else font["OS/2"].usWeightClass
    if weight is not None and weight <= light:
        return b""

    def ramp(full):
        return weight_ramp(weight, light, full)

    # Bold ₽ has room for the full lift at 24 px. Below that, a slower
    # ramp keeps the slot clear and leaves more white inside the bowl.
    factor = (f"MPPEM[] PUSH[] 24 GTEQ[] IF[] {ramp(700)} ELSE[] {ramp(800)} EIF[]"
              if ruble else ramp(400))

    # Translate both sides of the slot together on ₽. Taper the movement
    # through the shoulder so the bowl keeps its width and an open counter.
    moves = (f"""
        {shift_points(24, 25, 26, 27, 0, 1, 23)}
        PUSH[] 39 MUL[] {shift_points(2, 3, 4, 5, 22)}
        PUSH[] 32 MUL[] {shift_points(6, 7, 20, 21)}
    """ if ruble else shift_points(0, 1, 6, 7, 8, 9, 11, 12))

    # Preserve an already clear leg (within 12/64 px). Settle corrections
    # near one pixel on a whole row to keep the fitted edge contrast.
    return assemble(f"""
        MPPEM[] PUSH[] {start} GTEQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
        PUSH[] 1 SZPS[] SVTCA[0]
        PUSH[] {cap} GC[0] PUSH[] {fraction} MUL[] PUSH[] {bar} GC[0] SUB[]
        MPPEM[] PUSH[] {limit} MUL[] MIN[]
        DUP[] PUSH[] 76 GT[] IF[]
            PUSH[] 76 SUB[] PUSH[] 80 MUL[] PUSH[] 64 ADD[]
        ELSE[]
            PUSH[] 12 SUB[] PUSH[] 0 MAX[] PUSH[] 108 MUL[] PUSH[] 64 MIN[]
        EIF[]
        PUSH[] {top} GC[0] PUSH[] {bottom} GC[0] SUB[] PUSH[] {share} MUL[] MIN[]
        PUSH[] 0 MAX[] {factor}
        DUP[] DUP[] MUL[] SWAP[] PUSH[] -128 MUL[] PUSH[] 192 ADD[] MUL[] MUL[]
        {moves} POP[] EIF[]
    """)


def fitted_span(top, bottom, original=False):
    mode = int(original)
    return f"PUSH[] {top} GC[{mode}] PUSH[] {bottom} GC[{mode}] SUB[]"


def q_diagonal(weight, italic):
    # Reach about 1/8 em into the bowl, extending by at most 42/64 px.
    # Follow the sloped stroke from its inner end. Keep the exit fixed.
    tip = 30 + italic
    move = shift_points(tip, tip + 1)
    return assemble(f"""
        MPPEM[] PUSH[] 16 GTEQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
        PUSH[] 4 3 INSTCTRL[] PUSH[] 1 SZPS[] SVTCA[0]
        MPPEM[] PUSH[] 510 MUL[] {fitted_span(tip, 25 + italic)} SUB[]
        PUSH[] 0 MAX[] PUSH[] 42 MIN[] {weight_ramp(weight, 450, 700)} MUL[]
        {move} PUSH[] {-40 if italic else -48} MUL[] SVTCA[1] {move} POP[] EIF[]
    """)


def lower_bar(weight, px, fade, points):
    # Recover only the thickness lost to rounding. The baseline and the
    # descender stay fixed. Fade out over the last 50 weight units.
    return assemble(f"""
        MPPEM[] PUSH[] {px} EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
        PUSH[] 1 SZPS[] SVTCA[0]
        PUSH[] {points[0]} GC[1] PUSH[] {points[0]} GC[0] SUB[]
        PUSH[] 0 MAX[] PUSH[] 31 MIN[]
        DUP[] {weight_ramp(weight, fade, fade + 50)} MUL[] SUB[]
        {shift_points(*points)} POP[] EIF[]
    """)


def che_bowl(weight):
    # Upright Ч dips at 18 px near Medium. Restore the underside of the
    # curve relative to its fitted upper edge and taper into the left stem.
    return assemble(f"""
        MPPEM[] PUSH[] 18 EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
        PUSH[] 1 SZPS[] SVTCA[0]
        {fitted_span(10, 0)} {fitted_span(10, 0, original=True)} SUB[]
        PUSH[] 0 MAX[] PUSH[] 23 MIN[] {weight_ramp(weight, 400, 500)} MUL[]
        DUP[] {weight_ramp(weight, 500, 600)} MUL[] SUB[]
        {shift_points(0, 1, 19, 20, 21, 22, 23, 24)}
        PUSH[] 32 MUL[] {shift_points(2)} POP[] EIF[]
    """)


def yen_bars(weight):
    # Measure after the currency fit. First return excess ink below the
    # lower bar to the leg. Then bring the thinner bar within 7/64 px of
    # its partner where possible. Never move either edge facing the slot.
    lower, upper = fitted_span(4, 2), fitted_span(8, 6)
    leg = shift_points(2, 3, 21, 22)
    ramp = weight_ramp(weight, 500, 600)
    return assemble(f"""
        MPPEM[] PUSH[] 16 GTEQ[] MPPEM[] PUSH[] 24 LTEQ[] AND[]
        PUSH[] {AA} GETINFO[] AND[] IF[] PUSH[] 1 SZPS[] SVTCA[0]
        {lower} {upper} SUB[] PUSH[] 0 MAX[]
        {lower} {fitted_span(4, 2, original=True)} SUB[] PUSH[] 0 MAX[] MIN[]
        PUSH[] 2 GC[1] PUSH[] 2 GC[0] SUB[] PUSH[] 0 MAX[] MIN[]
        PUSH[] 38 MIN[] {ramp} MUL[] {leg} POP[]

        {upper} {lower} SUB[] PUSH[] 7 SUB[] PUSH[] 0 MAX[]
        {fitted_span(2, 0)} PUSH[] 136 SUB[] PUSH[] 0 MAX[] MIN[]
        PUSH[] 53 MIN[] {ramp} MUL[] NEG[] {leg} POP[]

        {lower} {upper} SUB[] PUSH[] 7 SUB[] PUSH[] 0 MAX[]
        {fitted_span(12, 8)} PUSH[] 48 SUB[] PUSH[] 0 MAX[] MIN[]
        PUSH[] 39 MIN[] {ramp} MUL[] {shift_points(8, 9, 15, 16)} POP[] EIF[]
    """)


def fit_cap_details(font, italic):
    weight = None if "fvar" in font else font["OS/2"].usWeightClass
    cmap = font.getBestCmap()
    if weight is None or weight > 450:
        append(font, "Q", [24 + italic, 49 + 2*italic], q_diagonal(weight, italic))
    if weight is None or weight > 500:
        append(font, "yen", [22], yen_bars(weight))
    if weight is None or weight < 500:
        append(font, cmap[ord("Ц")], [11], lower_bar(weight, 18, 450, (4, 5, 8, 9)))
    if not italic and (weight is None or weight < 600):
        append(font, cmap[ord("Щ")], [15], lower_bar(weight, 16, 550, (2, 3, 6, 7, 10, 11)))
        if weight is None or weight > 400:
            append(font, cmap[ord("Ч")], [24], che_bowl(weight))


def fit_consistency(font, italic):
    install_height_function(font)
    cmap, glyf = font.getBestCmap(), font["glyf"]
    for ch in CAPS:
        name = cmap[ord(ch)]
        for suffix in ("", ".tf", ".ss01", ".tf.ss01", ".slash", ".tf.slash") if ch.isdigit() else ("",):
            n = name + suffix
            if n in glyf and not glyf[n].isComposite():
                append(font, n, None, height_program(len(glyf[n].coordinates)))
                if ch in DESIGN_FIT and suffix in ("", ".tf"):
                    append(font, n, None, design_fit(glyf[n], ch))
    for name in other_capitals(font):
        append(font, name, None, height_program(len(glyf[name].coordinates)))
        # Match the inside of accented letters to their base at 10 ppem too.
        ch, count = shared_body(font, name)
        if ch and ch in DESIGN_FIT:
            append(font, name, None, design_fit(glyf[name], ch, count))
    for name in LEVEL_CAPITALS:
        append(font, name, None, level_capital(glyf[name]))
    capital_details(font, italic)
    for ch in "bdhkl":
        name = cmap[ord(ch)]
        points = [i for i, (_, y) in enumerate(glyf[name].coordinates) if y == 1445]
        assert len(points) == 2
        append(font, name, None, ascender(points))
    if italic:
        for ch in "eеё":
            append(font, cmap[ord(ch)], [30, 44, 56, 68] if ch == "ё" else [30, 44], yo_body())
    # At 22 and 23 ppem the heavy terminals can close the outer opening.
    for name, first, sign in (("six", 14, 1), ("nine", 4, -1)):
        high, low = (14, 27) if sign == 1 else (17, 4)
        code = assemble(f"""
            MPPEM[] PUSH[] 22 EQ[] MPPEM[] PUSH[] 23 EQ[] OR[]
            PUSH[] {AA} GETINFO[] AND[] IF[] SVTCA[0] PUSH[] 1 SZPS[]
            PUSH[] {first} {first+1} 64 {high} GC[0] PUSH[] {low} GC[0] SUB[] SUB[]
            PUSH[] 0 MAX[] PUSH[] 36 MIN[] {'NEG[]' if sign < 0 else ''}
            PUSH[] 2 SLOOP[] SHPIX[] EIF[]
        """)
        # Maintain the opening after the 10 px height adjustment too.
        code += assemble(f"MPPEM[] PUSH[] 10 EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]")
        code += aperture(name == "six", clearance=64 if name == "six" else 76) + assemble("EIF[]")
        code += terminal_clearance(first, high, low)
        for suffix in ("", ".tf"):
            append(font, name + suffix, [34, 51], code)
    four = leg_lift(font, ruble=False)
    for name in ("four", "four.tf"):
        append(font, name, [9, 15], four)
    for ch in "₽¥":
        append(font, cmap[ord(ch)], [23, 27] if ch == "₽" else [22], currency(ch == "₽"))
    append(font, cmap[ord("₽")], [23, 27], leg_lift(font, ruble=True))
    fit_cap_details(font, italic)
    for name in ("equal", "notequal", "plus", "minus"):
        append(font, name, None, math_axis(name, len(glyf[name].coordinates)))
