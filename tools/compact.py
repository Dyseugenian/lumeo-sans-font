"""Optical width and spacing adjustments for Latin and Cyrillic text."""
from copy import deepcopy
import math
import unicodedata
from weight_hints import WEIGHT, assemble

LETTERS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
           "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
           "абвгдеёжзийклмнопрстуфхцчшщъыьэюя")
RELATED = dict(zip("ΜϺӍӎᴍҘҗΑΗ", "MMMммЗжAH"))


# Eighths of the normal adjustment for small upright strokes sensitive to
# the horizontal pixel phase. Reviewed at 9–18 ppem in gray and RGB modes.
STROKE_FIT = {
    200: ("ФЩJLTftГТЦЧШЪгжийнчь", "FHnruИЙНПдптцш", "NY", "hл",
          "UmЫ", "k", "BEPRbpБЕЁКЛРЬЯкръя", "м"),
    300: ("LfrГпт", "TТч", "dqн", "hkЧ", "t", "uЛ", "г", "MМдклъ"),
    400: ("r", "", "п", "", "г", "HНП", "ч", "ft"),
    500: ("", "", "", "", "п", "", "HНн", "ш"),
    600: ("", "", "", "", "", "L", "Г", "Ш"),
}


def rate(c):
    if c in "ilIj":
        return 0
    if c in "MWМЖШЩЮmwжшщю":
        return .036
    if c in "COGQСОЭaoecsаоесэ":
        return .028
    if c in "HNUИНПЦhnuнпц":
        return .022
    if c in "frtгт":
        return .018
    return .025


def tracking(c, weight):
    # Tighten the advance only, preserving outlines, marks and hinting.
    if c in "ilIjftkryTТгдктуыфwУ":
        return 0
    if c in "HMNUJadhmnquИЙЛМНПЧШЫЯаийлмнпчшя":
        units = 35
    elif c in "AKRVWXYvxАЖКХЦЩжхцщ":
        units = 8
    else:
        units = 25
    # Heavy stems already leave less white space between letters.
    return round(units * min(1, (950 - weight) / 500))


SHARED_FORMS = tuple(zip("ABCEHKMOPTXaceopxy", "АВСЕНКМОРТХасеорху"))


# Leftward movement in design units at fixed advances. Upright positions
# were sampled at three subpixel origins in grayscale and RGB at 9–18 px.
# Zero keeps the existing phase where centering made strokes less stable.
BALANCE = {
    400: {5: "hnm", 7: "ш", 8: "MМ", 10: "OО", 12: "oо",
          13: "н", 14: "Uи", 18: "мп"},
    500: {6: "hn", 7: "И", 10: "oо", 11: "OО", 13: "н",
          15: "MМ", 16: "Umпш"},
    600: {2: "ип", 4: "U", 8: "HНП", 9: "OОnн", 11: "м", 12: "Иhmш"},
    700: {4: "nm", 6: "OО", 9: "HНПMМUИШимн"},
    800: {2: "И", 3: "п", 4: "Шн", 5: "HНПMМUhnmиш"},
}


def optical_fit(c, weight, italic, shifts):
    if weight < 400 or c not in "HMNUOМНОПИШhnmuoимнопш":
        return 0
    # Widen the middle upright of ш equally on each side. Limit the change
    # on Black to protect both counters. Preserve upright Bold at 14 px.
    if c == "ш" and (italic or weight != 700):
        assert len(shifts) == 12
        correction = min(5, (weight - 200) // 100)
        for index in (3, 4):
            shifts[index] += correction
        for index in (5, 6):
            shifts[index] -= correction
    if italic:
        # Preserve clearance in Tu at Black Italic, 32 ppem.
        if c == "u" and weight == 900:
            return 0
        return round(tracking(c, weight) / 2)
    return next((dx for dx, chars in BALANCE.get(weight, {}).items() if c in chars), 0)


def align_advances(cmap, metrics):
    # Keep script changes invisible in the text rhythm. Prefer the larger
    # advance for differing designs such as light K/К to protect clearance.
    for latin, cyrillic in SHARED_FORMS:
        names = [cmap[ord(c)] for c in (latin, cyrillic)]
        advance = max(metrics[name][0] for name in names)
        for name in names:
            metrics[name] = advance, metrics[name][1]


def compact(font, weight):
    cmap, glyf, metrics = font.getBestCmap(), font["glyf"], font["hmtx"]
    slant = math.tan(math.radians(-font["post"].italicAngle))
    originals = {}
    plans = {}
    # Use the same horizontal displacements on base letters and accents.
    for c in LETTERS:
        name = cmap[ord(c)]
        g = glyf[name]
        xs = [x - slant*y for x, y in g.coordinates]
        lo, hi = min(xs), max(xs)
        width = hi - lo
        shrink = round(width * rate(c))
        inset = 6 if shrink else 0
        # Keep the outer vertical strokes intact and move their inside edges
        # with them. Leave enough room for the inner strokes on heavy faces.
        margin = min(width * .24, 95 + .28 * weight)
        center = (lo + hi) / 2
        middle = min(margin / 2, width * .105) if c in "mЖжШшЩщФф" else 0
        span = width / 2 - margin - middle

        def offset(x):
            distance = max(0, abs(x - center) - middle)
            ratio = .5 + math.copysign(.5 * min(1, distance / span), x - center)
            return inset + round(shrink * ratio)

        shifts = [offset(x) for x in xs]
        reduction = shrink + 2 * inset
        # At 10 ppem the light italic bowls need the original pixel phase.
        if (weight == 200 and (c == "щ" or (slant and c == "в"))) or (not slant and c in "ыф"):
            # Preserve the thin descender and 9 ppem variable stem ramps.
            shifts = [0] * len(xs)
            reduction = 0
        elif weight == 200 and slant and c == "ы":
            shifts = [round(dx / 4) for dx in shifts]
            reduction = round(reduction / 4)
        elif not slant:
            for step, letters in enumerate(STROKE_FIT.get(weight, ())):
                if c in letters:
                    shifts = [round(dx * step / 8) for dx in shifts]
                    # Keep a modest spacing reduction even on protected shapes.
                    reduction = round(shrink * step / 8) + 8 + round(4 * step / 8)
                    break
        # Avoid weight steps at the plateau exit and preserve the clearance
        # around overhanging f/t terminals (ff, tf, ft and Tt).
        if not slant and weight <= 300 and c in "HНПJNв":
            shifts, reduction = [0] * len(xs), 8
        if c in "ft" or (weight == 700 and c in "TТ"):
            shifts, reduction = [0] * len(xs), 0
        if weight == 900 and c in "wУ":
            reduction -= 8
        dx = optical_fit(c, weight, slant, shifts)
        plans[c] = shifts, reduction, dx
    changed = {}
    for code, name in cmap.items():
        char = chr(code)
        root = unicodedata.normalize("NFD", char)[0]
        base = RELATED.get(root, root)
        if base not in plans or name in changed:
            continue
        shifts, reduction, movement = plans[base]
        if not reduction:
            continue
        for target in (name, name + ".ss07"):
            if target not in glyf or target in changed:
                continue
            g = glyf[target]
            if g.numberOfContours <= 0 or len(g.coordinates) < len(shifts):
                continue
            # The diaeresis of uppercase Ё already has independent X hints.
            if char in LETTERS and target == name:
                originals[char] = [x for x, y in g.coordinates[:len(shifts) if char == "Ё" else None]]
            for i, (x, y) in enumerate(g.coordinates):
                dx = shifts[i] if i < len(shifts) else (0 if char == "Ё" else reduction // 2)
                g.coordinates[i] = x-dx-movement, y
            g.recalcBounds(glyf)
            advance = metrics[target][0] - reduction - tracking(base, weight)
            metrics[target] = advance, g.xMin
            changed[target] = reduction // 2 + movement
    # Recenter combining marks, leaving pair positioning (kerning) intact.
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for subtable in lookup.SubTable:
            sub = getattr(subtable, "ExtSubTable", subtable)
            if not hasattr(sub, "BaseArray"):
                continue
            records = sub.BaseArray.BaseRecord
            for index, name in enumerate(sub.BaseCoverage.glyphs):
                if name in changed:
                    records[index] = deepcopy(records[index])
                    for anchor in records[index].BaseAnchor:
                        if anchor:
                            anchor.XCoordinate -= changed[name]
    for code in (32, 160):
        if code in cmap:
            name = cmap[code]
            metrics[name] = round(metrics[name][0] * 512 / 567), metrics[name][1]
    align_advances(cmap, metrics)
    font["OS/2"].recalcAvgCharWidth(font)
    return originals


def restore(font, originals, variable):
    # Preserve the reviewed monochrome grid before applying size-specific
    # corrections. Scale design coordinates to 26.6 at 2048 units per em.
    assert font["head"].unitsPerEm == 2048
    guard = ("PUSH[] 1 GETINFO[] PUSH[] 40 GTEQ[] PUSH[] 7398 GETINFO[] NOT[] AND[] "
             "MPPEM[] PUSH[] 9 GTEQ[] AND[] MPPEM[] PUSH[] 24 LTEQ[] AND[]")
    if variable:
        guard += f" PUSH[] {WEIGHT} RS[] PUSH[] 0 EQ[] AND[]"
    for char, xs in originals.items():
        g = font["glyf"][font.getBestCmap()[ord(char)]]
        body = " ".join(f"PUSH[] {i} {2*x} MPPEM[] MUL[] SCFS[]" for i, x in enumerate(xs))
        code = g.program.getBytecode() + assemble(f"{guard} IF[] SVTCA[1] {body} EIF[]")
        g.program.fromBytecode(code)
        limits = font["maxp"]
        limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, len(code))
