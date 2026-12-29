"""Lumeo display spacing and outline adjustments above the text plateau."""
import json
import unicodedata
from functools import lru_cache

from fontTools.misc.fixedTools import otRound
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables._g_l_y_f import USE_MY_METRICS
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib import builder
from fontTools.varLib.models import piecewiseLinearMap

from compact import PROPORTIONAL, RELATED
from kerning import static_pairs, variable_pairs
from masters import SOURCES

TEXT, DISPLAY = 16, 48
# Normalized opsz. Keep the 16–18 text plateau, reach 75% at 32.
CURVE = {-1: -1, 0: 0, 1/16: 0, 1/2: 3/4, 1: 1}
SIZE = (0, 1, 1)
SUPPORTS = ({"opsz": SIZE}, {"wght": SIZE, "opsz": SIZE})


@lru_cache(maxsize=1)
def recipe():
    return json.loads((SOURCES / "optical-size.json").read_text("utf8"))


def outline_moves(font):
    """Full display offsets at Regular and Black, in the glyph's own slope."""
    italic = bool(font["post"].italicAngle)
    shear = recipe()["outlineShear"] if italic else 0
    # In these masters accented forms start with the base contours.
    # Only move points in that prefix, never the following mark contours.
    families = {}
    for code, name in font.getBestCmap().items():
        root = unicodedata.normalize("NFD", chr(code))[0]
        families.setdefault(root, set()).add(name)

    def offset(x, y):
        return otRound(x + shear * y), y

    for base, profile in recipe()["outlines"].items():
        layout = profile.get("italic", profile) if italic else profile
        ends = layout["ends"]
        start, shift = layout.get("shift", (0, 0))
        names = {base}
        if profile.get("tabular"):
            names.add(base + ".tf")
        for root in profile.get("bases", ""):
            names.update(families[root])
        moves = {}
        for indices, regular, black in profile["moves"]:
            for point in indices:
                i = point + shift if point >= start else point
                if not 0 <= i <= ends[-1] or i in moves:
                    raise ValueError(f"Invalid optical point {i} in {base}")
                moves[i] = offset(*regular), offset(*black)
        for name in sorted(names):
            glyph = font["glyf"][name]
            if glyph.isComposite() or list(glyph.endPtsOfContours[:len(ends)]) != ends:
                raise ValueError(f"Review optical point order for {name}")
            if name in (base, base + ".tf") and len(glyph.endPtsOfContours) != len(ends):
                raise ValueError(f"Review optical contour count for {name}")
            yield name, moves


def reductions(font):
    """Return the full display reduction at Regular and Black in design units."""
    classes = recipe()["classes"]
    groups = {}
    for regular, black, chars in classes:
        for c in chars:
            if c in groups or not 0 <= black <= regular:
                raise ValueError(f"Invalid optical spacing class for {c!r}")
            groups[c] = regular, black
    result = {}
    for code, name in font.getBestCmap().items():
        char = chr(code)
        if char == "ё":  # The dots already meet the overhang of Y in heavy italics.
            continue
        base = unicodedata.normalize("NFD", char)[0]
        base = RELATED.get(base, base)
        if base in groups:
            for suffix in PROPORTIONAL:
                if name + suffix in font["hmtx"].metrics:
                    result[name + suffix] = groups[base]
    # Honor the metrics source of composite accents and alternate forms.
    # A renderer can obtain a composite's advance directly from its base.
    glyf = font["glyf"]
    for name in font.getGlyphOrder():
        source = name
        while True:
            parts = getattr(glyf[source], "components", ())
            parent = next((p.glyphName for p in parts if p.flags & USE_MY_METRICS), None)
            if parent is None:
                break
            source = parent
        if source != name:
            if source in result:
                result[name] = result[source]
            else:
                result.pop(name, None)
    return result


def static_size(font, weight, size):
    t = piecewiseLinearMap((size - TEXT) / (DISPLAY - TEXT), CURVE)
    static_pairs(font, recipe(), weight, t)
    heavy = max(0, (weight - 400) / 500)
    for name, (regular, black) in reductions(font).items():
        advance, left = font["hmtx"][name]
        delta = t * (regular + heavy * (black - regular))
        font["hmtx"][name] = otRound(advance - delta), left
    glyf = font["glyf"]
    outlines = dict(outline_moves(font))
    for name, moves in outlines.items():
        glyph = glyf[name]
        for i, (regular, black) in moves.items():
            glyph.coordinates[i] = tuple(
                otRound(p + t * (a + heavy * (b - a)))
                for p, a, b in zip(glyph.coordinates[i], regular, black, strict=True))
    # Preserve the horizontal origin of the base and of composites that
    # inherit its left edge, such as the Roman numerals starting with I.
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if name not in outlines and not any(
                part.glyphName in outlines for part in getattr(glyph, "components", ())):
            continue
        old_min = glyph.xMin
        glyph.recalcBounds(glyf)
        advance, left = font["hmtx"][name]
        font["hmtx"][name] = advance, left + glyph.xMin - old_min
    font["OS/2"].recalcAvgCharWidth(font)


def metadata(font):
    names = font["name"]
    axis = Axis()
    axis.axisTag = "opsz"
    axis.axisNameID = names.addName("Optical Size", platforms=((3, 1, 0x409),))
    axis.minValue = axis.defaultValue = TEXT
    axis.maxValue = DISPLAY
    font["fvar"].axes.append(axis)
    for instance in font["fvar"].instances:
        instance.coordinates["opsz"] = TEXT
    font["avar"].segments["opsz"] = CURVE.copy()
    stat = font["STAT"].table
    record = ot.AxisRecord()
    record.AxisTag, record.AxisNameID = "opsz", axis.axisNameID
    record.AxisOrdering = stat.DesignAxisCount
    stat.DesignAxisRecord.Axis.append(record)
    stat.DesignAxisCount += 1
    # Only Text has named instances. Keep the continuous display range
    # without adding a Display suffix to every weight in Windows menus.
    value = ot.AxisValue()
    value.Format, value.AxisIndex, value.Flags = 1, record.AxisOrdering, 2
    value.ValueNameID = names.addName("Text", platforms=((3, 1, 0x409),))
    value.Value = TEXT
    stat.AxisValueArray.AxisValue.append(value)
    stat.AxisValueCount += 1


def extend_store(store):
    regions = store.VarRegionList
    assert regions.RegionAxisCount == 1
    for region in regions.Region:
        region.VarRegionAxis.append(builder.buildVarRegionAxis((0, 0, 0)))
    regions.RegionAxisCount = 2


def add_axis(font):
    # Decompile all one-axis tuples before changing the number of axes.
    order = font.getGlyphOrder()
    variations = font["gvar"].variations
    assert font["cvar"].variations
    hvar = font["HVAR"].table
    assert not hvar.LsbMap and not hvar.RsbMap
    store = hvar.VarStore
    regions = store.VarRegionList
    count = regions.RegionCount
    changes = reductions(font)
    outlines = dict(outline_moves(font))
    rows, indices = {}, []
    for gid, name in enumerate(order):
        index = hvar.AdvWidthMap.mapping[name] if hvar.AdvWidthMap else gid
        data = store.VarData[index >> 16]
        row = [0] * count
        for i, d in zip(data.VarRegionIndex, data.Item[index & 65535], strict=True):
            row[i] = d
        regular, black = changes.get(name, (0, 0))
        # At and below 400 use the full reduction. Above 400 restore part
        # of the clearance linearly as the strokes get heavier.
        deltas = (-regular, regular - black)
        key = (*row, *deltas)
        indices.append(rows.setdefault(key, len(rows)))
        tuples = variations[name]
        glyph = font["glyf"][name]
        n = len(glyph.components) if glyph.isComposite() else len(getattr(glyph, "coordinates", ()))
        moves = outlines.get(name)
        for support_index, (support, delta) in enumerate(zip(SUPPORTS, deltas, strict=True)):
            if not delta and not moves:
                continue
            # Use the same two supports for the outline and the advance.
            # Explicit zeros keep unrelated points fixed during interpolation.
            points = [(0, 0)] * (n + 4)
            points[-3] = (delta, 0)
            if moves:
                for i, (regular, black) in moves.items():
                    dx, dy = regular
                    points[i] = regular if support_index == 0 else (black[0] - dx, black[1] - dy)
            if delta or any(point != (0, 0) for point in points):
                tuples.append(TupleVariation(support.copy(), points))
    for tag in ("GDEF", "MVAR", "HVAR"):
        extend_store(font[tag].table.VarStore)
    variable_pairs(font, recipe())
    for support in SUPPORTS:
        regions.Region.append(builder.buildVarRegion(support, ["wght", "opsz"]))
    regions.RegionCount = len(regions.Region)
    hvar.VarStore = builder.buildVarStore(regions, [builder.buildVarData(range(regions.RegionCount), rows)])
    hvar.AdvWidthMap = builder.buildVarIdxMap(indices, order)
    metadata(font)
    # GETVARIATION now pushes wght then opsz. The existing hint program
    # consumes just wght in storage slot 147, including the small-size cap.
    prep = font["prep"].program
    code = prep.getBytecode()
    read_weight = bytes.fromhex("b8 0093 91")
    assert code.count(read_weight) == 1
    prep.fromBytecode(code.replace(read_weight, read_weight + b"\x21"))  # POP
