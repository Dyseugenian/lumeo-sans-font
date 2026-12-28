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


def fit_tabular(font, weight):
    """Run after the small-size weight cap. Never move phantom points."""
    from consistency import AA

    if weight is not None and weight <= 600:
        return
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
