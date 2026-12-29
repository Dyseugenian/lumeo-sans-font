"""Add pair-specific adjustments on top of the existing GPOS classes."""
from copy import deepcopy
from itertools import product

from fontTools.misc.fixedTools import otRound
from fontTools.otlLib.builder import (buildCoverage, buildLookup, buildPairPosGlyphs,
                                     buildSinglePos, buildValue)
from fontTools.ttLib.tables import otTables as ot
from fontTools.varLib import builder
from fontTools.varLib.models import piecewiseLinearMap

from compact import PROPORTIONAL
from tabular import DASHES, clearance


def append_pairs(font, pairs):
    if pairs:
        append_kern(font, buildLookup(buildPairPosGlyphs(pairs, font.getReverseGlyphMap())))


def append_kern(font, lookup):
    table = font["GPOS"].table
    index = len(table.LookupList.Lookup)
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = index + 1
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == "kern":
            record.Feature.LookupListIndex.append(index)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


def brace_context(font, values):
    """Place each facing brace independently, only next to a safe digit."""
    data = clearance()
    cmap, gids = font.getBestCmap(), font.getReverseGlyphMap()
    left, right = "braceleft.case.tf", "braceright.case.tf"
    lookups = font["GPOS"].table.LookupList
    single = buildSinglePos({right: values[0], left: values[1]}, gids)
    index = len(lookups.Lookup)
    lookups.Lookup.append(buildLookup(single))
    lookups.LookupCount = index + 1

    def digits(key):
        names = [cmap[ord(c)] + ".tf" for c in data[key]]
        return [n + alt for n in names for alt in ("", ".slash", ".ss01") if n + alt in gids]

    def rule(before, name, after):
        sub = ot.ChainContextPos()
        sub.Format = 3
        sub.BacktrackCoverage = [buildCoverage(before, gids)]
        sub.InputCoverage = [buildCoverage([name], gids)]
        sub.LookAheadCoverage = [buildCoverage(after, gids)]
        sub.BacktrackGlyphCount = sub.InputGlyphCount = sub.LookAheadGlyphCount = 1
        rec = ot.PosLookupRecord()
        rec.SequenceIndex, rec.LookupListIndex = 0, index
        sub.PosLookupRecord, sub.PosCount = [rec], 1
        return sub

    append_kern(font, buildLookup([
        rule(digits("closingAfter"), right, [left, *DASHES]),
        rule([right, *DASHES], left, digits("openingBefore")),
    ]))


def profiles(font, groups):
    cmap = font.getBestCmap()
    glyphs = font["hmtx"].metrics
    italic = bool(font["post"].italicAngle)
    seen = set()

    def forms(char, numeric, braces):
        name = cmap[ord(char)]
        if braces:
            return [name + ".case.tf"]
        if numeric:
            return [name + suffix for suffix in PROPORTIONAL if name + suffix in glyphs]
        return [name]

    for group in groups:
        text = group.get("text", [0] * 8)
        display = group.get("display", text)
        if italic:
            text = group.get("italicText", text)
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
    """Adjust the first advance or move the two glyphs within their widths."""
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


def text_positions(font, rules, resolve):
    """Keep positional fits independent of the existing optical kerning."""
    italic = bool(font["post"].italicAngle)
    cmap = font.getBestCmap()
    pairs = {}
    for rule in rules:
        if rule.get("italicOnly") and not italic:
            continue
        base, device = resolve(rule["text"])
        if base or device:
            # Move к into its left bearing. Share the correction in @o.
            # Later glyphs keep their original fractional pixel positions.
            names = tuple(cmap[ord(c)] for c in rule["pair"])
            pairs[names] = pair_values((True, rule.get("both", False)), base, device)

    # Before lowercase text GSUB retains the ordinary dash. Give it
    # clearance on both sides without moving the six or numeric ranges.
    dash = clearance()["mixedSixEnDash"]
    leading = dash["italic" if italic else "upright"]
    offset, move = resolve(leading)
    advance, grow = resolve([a + b for a, b in zip(leading, dash["trailing"], strict=True)])
    if advance or grow:
        fields = {"XPlacement": offset, "XAdvance": advance}
        if grow:
            fields.update(XPlaDevice=move(1), XAdvDevice=grow(1))
        pairs["six.tf", "endash"] = None, buildValue(fields)
    append_pairs(font, pairs)


# The opsz map holds text through 18, then reaches .75 at 32. Resume the
# 16–32 clearance ramp at 19 so display tracking above 32 is unaffected.
SIZE_32 = .75
SIZE_19 = SIZE_32 / 14


def text_clearances(font, rules):
    cmap = font.getBestCmap()
    italic = bool(font["post"].italicAngle)
    for rule in rules:
        if rule.get("italicOnly") and not italic:
            continue
        a, b = rule["pair"]
        start = rule.get("italicStart", rule["start"]) if italic else rule["start"]
        yield (cmap[ord(a)], cmap[ord(b)]), start, rule["black"]


def clearance_at(weight, start, black):
    return round(black * max(0, weight - start) / (900 - start))


def static_pairs(font, recipe, weight, scale=None):
    """Text is applied once after interpolation. Fixed exports add the difference."""
    index = (max(200, weight) - 200) // 100
    pairs = {}
    for names, text, display, placement in profiles(font, recipe["kerning"]):
        value = text[index]
        if scale is not None:
            value = otRound(scale * (display[index] - value))
        if value:
            pairs[names] = pair_values(placement, value)
    append_pairs(font, pairs)
    # A fixed display export starts with text placement already applied.
    def resolve(steps):
        value = steps[index]
        return (value if scale is None else -otRound(value * scale)), None

    text_positions(font, recipe["textPositions"], resolve)
    shift = clearance()["textPlacement"][index]
    if scale is not None:
        shift = -otRound(scale * shift)
    if shift:
        brace_context(font, pair_values((True, True), shift))

    # Keep this lookup additive. In particular, ft already has a separate
    # display adjustment, with a different optical-size curve.
    pairs = {}
    for names, start, black in text_clearances(font, recipe["textClearance"]):
        amount = clearance_at(weight, start, black)
        if scale is not None:
            amount = piecewiseLinearMap(scale, {
                0: 0, SIZE_19: -round(3 * amount / 16), SIZE_32: -amount, 1: -amount,
            })
        if amount:
            pairs[names] = pair_values(None, otRound(amount))
    append_pairs(font, pairs)


def variable_clearances(font, rules):
    """Match the reviewed half-steps, including the delayed italic ft ramp."""
    store = font["GDEF"].table.VarStore
    regions = store.VarRegionList
    first = regions.RegionCount
    weights = range(550, 901, 50)
    # Interpolate between adjacent peaks on the linear 400–900 weight axis.
    # The last two optical supports sum to one from 32 through 48.
    for weight in weights:
        peak = (weight - 400) / 500
        support = {"wght": (peak - .1, peak, min(1, peak + .1))}
        regions.Region.append(builder.buildVarRegion(support, ["wght", "opsz"]))
        for span in ((0, SIZE_19, SIZE_32), (SIZE_19, SIZE_32, 1), (SIZE_32, 1, 1)):
            regions.Region.append(builder.buildVarRegion(dict(support, opsz=span), ["wght", "opsz"]))
    regions.RegionCount = len(regions.Region)
    rows, pairs = [], {}
    for names, start, black in text_clearances(font, rules):
        row = []
        for weight in weights:
            amount = clearance_at(weight, start, black)
            row.extend((amount, -round(3 * amount / 16), -amount, -amount))
        index = (store.VarDataCount << 16) | len(rows)
        pairs[names] = pair_values(None, 0, lambda sign: builder.buildVarDevTable(index))
        rows.append(row)
    indices = list(range(first, regions.RegionCount))
    store.VarData.append(builder.buildVarData(indices, rows))
    store.VarDataCount = len(store.VarData)
    append_pairs(font, pairs)


def variable_pairs(font, recipe):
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
    def resolve(text, display):
        # T(w) + opsz * (D(w) - T(w)), with opsz already mapped by avar.
        change = [b - a for a, b in zip(text, display, strict=True)]
        row = (*deltas(text), change[2], *deltas(change))

        def device(sign):
            signed = tuple(sign * v for v in row)
            index = (store.VarDataCount << 16) | rows.setdefault(signed, len(rows))
            return builder.buildVarDevTable(index)

        return text[2], device

    for names, text, display, placement in profiles(font, recipe["kerning"]):
        pairs[names] = pair_values(placement, *resolve(text, display))
    # The contextual text correction fades out as display placement fades in.
    brace_context(font, pair_values((True, True), *resolve(clearance()["textPlacement"], [0] * 8)))
    text_positions(font, recipe["textPositions"], lambda steps: resolve(steps, [0] * 8))
    indices = weights + list(range(first, regions.RegionCount))
    store.VarData.append(builder.buildVarData(indices, rows))
    store.VarDataCount = len(store.VarData)
    append_pairs(font, pairs)
    variable_clearances(font, recipe["textClearance"])
