"""Shared screen alignment and spacing rules for the Lumeo masters."""
from copy import deepcopy
from functools import lru_cache
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphs, buildValue

from small_sizes import aperture, append
from weight_hints import assemble, select

# Right-hand spacing added to the existing kern data, in design units.
# The original class pairs can subtract 162 units even when the top bars
# face each other. Preserve all other class members and tabular figures.
GAPS = {
    "Г7": (116, 202), "T7": (76, 174), "Т7": (76, 174),
    "A1": (52, 132), "А1": (52, 132), "ww": (0, 104),
    "\\j": (24, 122), "_y": (60, 108), "_у": (60, 108), "(j": (0, 96),
}


def fit_pairs(font, weight):
    cmap = font.getBestCmap()
    pairs = {}
    for (a, b), (light, black) in GAPS.items():
        amount = round(light + (black - light) * (weight - 200) / 700)
        names = cmap[ord(a)], cmap[ord(b)]
        pairs[names] = (buildValue({"XAdvance": amount}), None)
    table = font["GPOS"].table
    lookup = buildLookup(buildPairPosGlyphs(pairs, font.getReverseGlyphMap()))
    index = len(table.LookupList.Lookup)
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = index + 1
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == "kern":
            record.Feature.LookupListIndex.append(index)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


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
    fit_pairs(font, weight)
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


def design_fit(glyph, char):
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
        for suffix in ("", ".tf"):
            append(font, name + suffix, [34, 51], code)
    for ch in "₽¥":
        append(font, cmap[ord(ch)], [23, 27] if ch == "₽" else [22], currency(ch == "₽"))
    for name in ("equal", "notequal", "plus", "minus"):
        append(font, name, None, math_axis(name, len(glyf[name].coordinates)))
