"""Tabular-only numeric dashes and small-screen clearance inside fixed cells."""
from copy import deepcopy
from functools import lru_cache
import json

from masters import SOURCES
from small_sizes import append
from weight_hints import FRACTION, WEIGHT, assemble, normalized, select

DASHES = ("endash.case.tf", "emdash.case.tf")


@lru_cache(maxsize=1)
def clearance():
    return json.loads((SOURCES / "hinting/tabular-clearance.json").read_text("utf8"))


def add_dashes(font):
    """Clone the centered numeric composites before merging the masters."""
    order = list(font.getGlyphOrder())
    table = font["GSUB"].table
    indices = {i for rec in table.FeatureList.FeatureRecord if rec.FeatureTag == "tnum"
               for i in rec.Feature.LookupListIndex}
    lookup, = (table.LookupList.Lookup[i] for i in indices)
    sub, = lookup.SubTable
    mapping = getattr(sub, "ExtSubTable", sub).mapping
    for name in DASHES:
        base = name.removesuffix(".tf")
        if name in order or base in mapping:
            raise ValueError(f"Review tabular dash substitution for {base}")
        font["glyf"][name] = deepcopy(font["glyf"][base])
        font["hmtx"][name] = font["hmtx"][base]
        mapping[base] = name
    font.setGlyphOrder(order + list(DASHES))


def distance(values, weight):
    """Push the inset in 26.6 pixels using the existing prep weight fraction."""
    if weight is not None:
        return assemble(f"PUSH[] {values[(weight - 600) // 100]}")
    return select([(600 + 100 * i, assemble(
        f"PUSH[] {a} {b-a} {FRACTION} RS[] MUL[] PUSH[] 1 MUL[] ADD[]"))
        for i, (a, b) in enumerate(zip(values, values[1:]))])


def italic_four(weight):
    """Keep the raised corner clear of a preceding round digit in a fixed cell."""
    from consistency import AA

    # From Bold to Black, tuck the left end in by up to 148/4096 em
    # (one pixel at most). Keep the triangle open as its diagonal steepens.
    # Only the top of the inner diagonal needs a small optical correction.
    gate = f"MPPEM[] PUSH[] 16 GTEQ[] PUSH[] {AA} GETINFO[] AND[]"
    if weight is None:
        lo, hi = normalized(700), normalized(900)
        gate += f" PUSH[] {WEIGHT} RS[] PUSH[] {lo} GT[] AND[]"
        factor = f"PUSH[] {WEIGHT} RS[] PUSH[] {lo} SUB[] PUSH[] {hi-lo} DIV[] PUSH[] 64 MIN[]"
    else:
        factor = f"PUSH[] {round(64 * (weight-700) / 200)}"
    return assemble(f"""
        {gate} IF[]
        PUSH[] 4 3 INSTCTRL[] PUSH[] 1 SZPS[] SVTCA[1]
        MPPEM[] PUSH[] 148 MUL[] PUSH[] 64 MIN[] {factor} MUL[]
        PUSH[] 0 1 PUSH[] 3 CINDEX[] PUSH[] 2 SLOOP[] SHPIX[]
        MPPEM[] PUSH[] 24 GTEQ[] IF[] PUSH[] -20 ELSE[] PUSH[] 12 EIF[]
        MUL[] PUSH[] 5 SWAP[] SHPIX[]
        EIF[]
    """)


def heavy_clearance(font, weight, italic):
    """Inset facing edges of heavy tabular figures without moving their cells."""
    from consistency import AA, shift_points, weight_ramp

    # Shorten both ends of the crossbar equally. Limit the ramp at 11
    # and 12 ppem to 1/3 and 2/3 (the 800 and 850 weight ceilings).
    # Numeric dashes already have a separate fit through 18 ppem.
    # Fade the insets from 32 to 64 ppem as the natural gaps grow.
    # Split each inset between the dash ends. At an odd 1/64
    # step the leading edge takes the remainder. This prevents the two
    # edges crossing a grayscale threshold on the same weight step.
    dash = f"DUP[] PUSH[] 32 MUL[] {shift_points(2, 3)} SUB[] NEG[] {shift_points(0, 1)}"
    ramp = weight_ramp(weight, 750, 900)
    # The em dash is already tight at Bold. Extend its small-size
    # curve at 1.5 times the inset per end, up to 3/4 px at Black.
    em = distance([3 * v for v in clearance()["dash"]], weight)
    for name, ends, first, start, amount, move in (
        ("four.tf", [9, 15], 11, 750,
         assemble(f"{ramp} MPPEM[] PUSH[] 10 SUB[] PUSH[] 3 DIV[] MIN[] PUSH[] 24 MUL[]"),
         f"{shift_points(0, 1)} NEG[] {shift_points(8, 9)}"),
        ("endash.case.tf", [3], 19, 750, assemble(ramp), dash),
        ("emdash.case.tf", [3], 19, 600, em, dash),
    ):
        if weight is not None and weight <= start:
            continue
        if italic and name == "four.tf":
            continue  # The slanted 4 has its own corner fit.
        heavy = f"PUSH[] {WEIGHT} RS[] PUSH[] {normalized(start)} GT[] AND[]" if weight is None else ""
        append(font, name, ends, assemble(f"""
            MPPEM[] PUSH[] {first} GTEQ[] MPPEM[] PUSH[] 64 LT[] AND[]
            PUSH[] {AA} GETINFO[] AND[] {heavy} IF[]
                PUSH[] 4 3 INSTCTRL[] PUSH[] 1 SZPS[] SVTCA[1]
        """) + amount + assemble(f"""
                PUSH[] 64 MPPEM[] SUB[] PUSH[] 128 MUL[] PUSH[] 64 MIN[] MUL[]
                {move} POP[]
            EIF[]
        """))


def fit_tabular(font, weight):
    """Run after the small-size weight cap. Never move phantom points."""
    from consistency import AA

    if weight is not None and weight <= 600:
        return
    italic = bool(font["OS/2"].fsSelection & 1)
    if italic and (weight is None or weight > 700):
        append(font, "four.tf", [9, 15], italic_four(weight))
    heavy_clearance(font, weight, italic)
    data = clearance()
    lo, hi = data["ppem"]
    gate = f"MPPEM[] PUSH[] {lo} GTEQ[] MPPEM[] PUSH[] {hi} LTEQ[] AND[] PUSH[] {AA} GETINFO[] AND[]"
    if weight is None:
        gate += f" PUSH[] {WEIGHT} RS[] PUSH[] {normalized(600)} GT[] AND[]"
    start = assemble(gate + " IF[] PUSH[] 4 3 INSTCTRL[] PUSH[] 1 SZPS[] SVTCA[1]")

    def inset(points, key, direction):
        code = distance(data[key], weight)
        for i in points:
            code += assemble(f"PUSH[] {i} {i} GC[0] PUSH[] 3 CINDEX[] {direction}[] SCFS[]")
        return code + assemble("POP[]")

    for name, points in data["braces"].items():
        direction = "ADD" if name.startswith("braceleft") else "SUB"
        code = start + inset(points["tip"], "tip", direction)
        code += inset(points["control"], "control", direction)
        append(font, name, [19, 39, 43], code + assemble("EIF[]"))
    for name in DASHES:
        code = start + inset([0, 1], "dash", "SUB") + inset([2, 3], "dash", "ADD")
        append(font, name, [3], code + assemble("EIF[]"))
