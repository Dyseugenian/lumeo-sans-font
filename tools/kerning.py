"""Add pair-specific adjustments on top of the existing GPOS classes."""
from copy import deepcopy
from itertools import product

from fontTools.misc.fixedTools import otRound
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphs, buildValue
from fontTools.varLib import builder

from compact import PROPORTIONAL


def append_pairs(font, pairs):
    if not pairs:
        return
    table = font["GPOS"].table
    lookup = buildLookup(buildPairPosGlyphs(pairs, font.getReverseGlyphMap()))
    index = len(table.LookupList.Lookup)
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = index + 1
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == "kern":
            record.Feature.LookupListIndex.append(index)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


def profiles(font, groups):
    cmap = font.getBestCmap()
    glyphs = font["hmtx"].metrics
    italic = bool(font["post"].italicAngle)
    seen = set()

    def forms(char, numeric, braces):
        name = cmap[ord(char)]
        if braces:
            # Numeric tnum braces use their own forms. The dash is shared.
            return [name + (".case.tf" if char in "{}" else ".case")]
        if numeric:
            return [name + suffix for suffix in PROPORTIONAL if name + suffix in glyphs]
        return [name]

    for group in groups:
        text = group.get("text", [0] * 8)
        display = group.get("display", text)
        if italic:
            display = group.get("italicDisplay", display)
        if len(text) != 8 or len(display) != 8:
            raise ValueError(f"Expected 200–900 kerning values for {group['pairs']}")
        braces = group.get("tabularBraces", False)
        for a, b in group["pairs"].split():
            numeric = a.isdigit() or b.isdigit()
            placement = (a == "}", b == "{") if braces else None
            for names in product(forms(a, numeric, braces), forms(b, numeric, braces)):
                if names in seen:
                    raise ValueError(f"Duplicate kerning correction for {a}{b}")
                seen.add(names)
                yield names, text, display, placement


def pair_values(placement, base, device=None):
    """Move brace ink inside the cells without changing the following origin."""
    def value(sign):
        fields = {"XPlacement" if placement else "XAdvance": sign * base}
        if device:
            fields["XPlaDevice" if placement else "XAdvDevice"] = device(sign)
        return buildValue(fields)

    if not placement:
        return value(1), None
    left, right = placement
    # Leave the dash's second record empty so the next pair can match –{.
    return value(-1) if left else None, value(1) if right else None


def static_pairs(font, groups, weight, scale=None):
    """Text is applied once after interpolation. Fixed exports add the difference."""
    index = (max(200, weight) - 200) // 100
    pairs = {}
    for names, text, display, placement in profiles(font, groups):
        value = text[index]
        if scale is not None:
            value = otRound(scale * (display[index] - value))
        if value:
            pairs[names] = pair_values(placement, value)
    append_pairs(font, pairs)


def variable_pairs(font, groups):
    """Use the same neighbouring weight supports for text and display."""
    store = font["GDEF"].table.VarStore
    regions = store.VarRegionList
    # The existing seven non-default weight peaks follow avar. Thin and
    # ExtraLight share -1. Regular is the base value at index 2.
    weights = sorted(range(regions.RegionCount),
                     key=lambda i: regions.Region[i].VarRegionAxis[0].PeakCoord)
    peaks = [regions.Region[i].VarRegionAxis[0].PeakCoord for i in weights]
    expected = [-1, -1/3, .2, .4, .6, .8, 1]
    if len(peaks) != 7 or any(abs(a - b) > 1/16384 for a, b in zip(peaks, expected)):
        raise ValueError("Review Lumeo weight regions before adding optical kerning")
    size = builder.buildVarRegionAxis((0, 1, 1))
    first = regions.RegionCount
    regions.Region.append(builder.buildVarRegion({"opsz": (0, 1, 1)}, ["wght", "opsz"]))
    for i in weights:
        region = deepcopy(regions.Region[i])
        region.VarRegionAxis[1] = size
        regions.Region.append(region)
    regions.RegionCount = len(regions.Region)

    def deltas(values):
        return [v - values[2] for i, v in enumerate(values) if i != 2]

    rows, pairs = {}, {}
    for names, text, display, placement in profiles(font, groups):
        # T(w) + opsz * (D(w) - T(w)), with opsz already mapped by avar.
        change = [b - a for a, b in zip(text, display, strict=True)]
        row = (*deltas(text), change[2], *deltas(change))

        def device(sign):
            signed = tuple(sign * v for v in row)
            index = (store.VarDataCount << 16) | rows.setdefault(signed, len(rows))
            return builder.buildVarDevTable(index)

        pairs[names] = pair_values(placement, text[2], device)
    indices = weights + list(range(first, regions.RegionCount))
    store.VarData.append(builder.buildVarData(indices, rows))
    store.VarDataCount = len(store.VarData)
    append_pairs(font, pairs)
