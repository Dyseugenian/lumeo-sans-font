"""Lumeo display spacing. Keep all outline coordinates and the text fit."""
import json
import unicodedata

from fontTools.misc.fixedTools import otRound
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables._g_l_y_f import USE_MY_METRICS
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib import builder
from fontTools.varLib.models import piecewiseLinearMap

from compact import PROPORTIONAL, RELATED
from masters import SOURCES

TEXT, DISPLAY = 16, 48
# Normalized opsz. Keep the 16–18 text plateau, reach 75% at 32.
CURVE = {-1: -1, 0: 0, 1/16: 0, 1/2: 3/4, 1: 1}
SIZE = (0, 1, 1)
SUPPORTS = ({"opsz": SIZE}, {"wght": SIZE, "opsz": SIZE})


def reductions(font):
    """Return the full display reduction at Regular and Black in design units."""
    classes = json.loads((SOURCES / "optical-size.json").read_text("utf8"))["classes"]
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
    heavy = max(0, (weight - 400) / 500)
    for name, (regular, black) in reductions(font).items():
        advance, left = font["hmtx"][name]
        delta = t * (regular + heavy * (black - regular))
        font["hmtx"][name] = otRound(advance - delta), left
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
    for label, size, flags in (("Text", TEXT, 2), ("Display", DISPLAY, 0)):
        value = ot.AxisValue()
        value.Format, value.AxisIndex, value.Flags = 1, record.AxisOrdering, flags
        value.ValueNameID = names.addName(label, platforms=((3, 1, 0x409),))
        value.Value = size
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
        for support, delta in zip(SUPPORTS, deltas, strict=True):
            if delta:
                # The second phantom point controls the horizontal advance.
                points = [(0, 0)] * (n + 4)
                points[-3] = (delta, 0)
                tuples.append(TupleVariation(support.copy(), points))
    for tag in ("GDEF", "MVAR", "HVAR"):
        extend_store(font[tag].table.VarStore)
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
