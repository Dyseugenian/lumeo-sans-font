"""Adjust optical letter widths without scaling vertical stems or accents."""
import ctypes as C
from collections import defaultdict
import json
import math
import unicodedata
from functools import lru_cache

import freetype as ft
from fontTools.misc.fixedTools import otRound
from fontTools.otlLib.builder import buildLookup, buildPairPosClassesSubtable, buildValue
from fontTools.ttLib import TTFont

from compact import LETTERS, RELATED
from kerning import append_kern
from masters import SOURCES
from mono_hints import MONO
from weight_hints import WEIGHT, assemble


@lru_cache(None)
def settings():
    return json.loads((SOURCES / "letter-proportions.json").read_text("utf8"))


def narrow(g, count, stem, shear, amount):
    """Fit the base in unslanted coordinates, then restore lost stem weight."""
    ends = g.endPtsOfContours[:count]
    size = ends[-1] + 1
    xy = [(round((x - shear * y) * 64), y * 64) for x, y in g.coordinates[:size]]
    l, r = min(x for x, y in xy), max(x for x, y in xy)
    if r - l < 1.65 * stem or not amount:
        return ()
    # Dilation restores the lost width of a vertical stem. Solve for the
    # slightly larger contraction needed to reach the requested final width.
    fraction = amount * (r - l) / (r - l - stem)
    points = (ft.FT_Vector * size)(*(ft.FT_Vector(round(x * (1 - fraction)), y) for x, y in xy))
    tags = (C.c_ubyte * size)(*(flag & 1 for flag in g.flags[:size]))
    contours = (C.c_short * count)(*ends)
    outline = ft.FT_Outline(count, size, points, tags, contours, 0)
    if ft.FT_Outline_EmboldenXY(C.byref(outline), round(stem * fraction), 0):
        raise ValueError("Could not compensate letter strokes")
    center = (l + r - min(p.x for p in points) - max(p.x for p in points)) / 2
    return tuple(otRound((p.x + center - x) / 64) for p, (x, _) in zip(points, xy))


def letter_moves(reference):
    """Use one displacement per point throughout the weight axis."""
    config = settings()
    cmap = reference.getBestCmap()
    glyf = reference["glyf"]
    shear = math.tan(math.radians(-reference["post"].italicAngle))
    profile = config["Italic" if shear else "Regular"]
    stems = {}
    for c, i, j in (("H", 1, 2), ("n", 1, 2)):
        p = glyf[c].coordinates
        stems[c.isupper()] = 64 * abs(p[i][0] - p[j][0])

    moves, protected = {}, set()
    for code, name in cmap.items():
        root = unicodedata.normalize("NFD", chr(code))[0]
        root = RELATED.get(root, root)
        if root not in LETTERS:
            continue
        source = glyf[cmap[ord(root)]]
        amount = config["uppercase" if root.isupper() else "lowercase"]
        for chars, scale in config["exceptions"]:
            if root in chars:
                amount = scale
        for key in (name, name + ".ss07"):
            if key not in glyf:
                continue
            g = glyf[key]
            if g.isComposite():
                continue
            count = source.numberOfContours
            if g.endPtsOfContours[:count] != source.endPtsOfContours:
                continue
            dx = narrow(g, count, stems[root.isupper()], shear, amount)
            # One 32-unit translation scales to an integral number of
            # 1/64 px steps at every integer ppem. Use it for sensitive
            # edges where two independent roundings cause stem flicker.
            if root in profile["gridLeft"]:
                dx = tuple(32 if x > 0 else 0 for x in dx)
            elif root in profile["gridRight"]:
                dx = tuple(-32 if x < 0 else 0 for x in dx)
            else:
                for chars, scale, bias in profile["adjustments"]:
                    if root in chars:
                        dx = tuple(round(x * scale) + bias for x in dx)
            if any(dx):
                moves[key] = dx
                if root in profile["smallFit"]:
                    protected.add(key)
    if "uni043C" in moves:
        moves["m.sc"] = moves["uni043C"]
        if "uni043C" in protected:
            protected.add("m.sc")
    return moves, protected


def screen_fit(dx, last):
    """Restore the reviewed grid before applying the original small-size hints."""
    groups = defaultdict(list)
    for i, delta in enumerate(dx):
        if delta:
            groups[-delta].append(i)
    commands = [f"MPPEM[] PUSH[] {last} LTEQ[] IF[] PUSH[] 4 3 INSTCTRL[] PUSH[] 1 SZPS[] SVTCA[1]"]
    for amount, points in groups.items():
        # 64 / 2048 in F26.6. Translate equal offsets together, never
        # the advance points or the accents following the base contours.
        indices = " ".join(map(str, points))
        commands.append(f"PUSH[] {indices} MPPEM[] PUSH[] {amount*2} MUL[] "
                        f"PUSH[] {len(points)} SLOOP[] SHPIX[]")
    return assemble(" ".join(commands) + " EIF[]")


def mono_fit(dx, coordinates, variable, fallback):
    """Use the exact source positions for the one-bit Regular grid."""
    # The hand-fitted offsets in mono-regular.json assume the original
    # scaled X coordinates. Rounding a relative correction separately can
    # put a stem on the opposite side of a one-bit threshold.
    guard = MONO + " MPPEM[] PUSH[] 24 LTEQ[] AND[]"
    if variable:
        guard += f" PUSH[] {WEIGHT} RS[] PUSH[] 0 EQ[] AND[]"
    commands = [f"{guard} IF[] PUSH[] 1 SZPS[] SVTCA[1]"]
    for i, delta in enumerate(dx):
        if delta:
            original = coordinates[i][0] - delta
            commands.append(f"PUSH[] {i} MPPEM[] PUSH[] {2 * original} MUL[] SCFS[]")
    return assemble(" ".join(commands)) + (b"\x1b" + fallback if fallback else b"") + b"\x59"


def apply_widths(font, moves, protected):
    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    variable = "fvar" in font
    mono = set()
    if not font["post"].italicAngle and (variable or font["OS/2"].usWeightClass == 400):
        cmap = font.getBestCmap()
        mono = {cmap[ord(c)] for c in LETTERS}
    for name, dx in moves.items():
        if not dx:
            continue
        g = glyf[name]
        old = g.xMin
        for i, shift in enumerate(dx):
            x, y = g.coordinates[i]
            g.coordinates[i] = x + shift, y
        g.recalcBounds(glyf)
        width, left = metrics[name]
        metrics[name] = width, left + g.xMin - old
        prefix = screen_fit(dx, 18) if name in protected else b""
        if name in mono:
            prefix = mono_fit(dx, g.coordinates, variable, prefix)
        if prefix:
            code = prefix + g.program.getBytecode()
            if len(code) > 65535:
                raise ValueError(f"Instruction limit exceeded for {name}")
            g.program.fromBytecode(code)
            limits = font["maxp"]
            limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, len(code))
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if glyph.isComposite() and any(c.glyphName in moves for c in glyph.components):
            old = glyph.xMin
            glyph.recalcBounds(glyf)
            width, left = metrics[name]
            metrics[name] = width, left + glyph.xMin - old


def space_letters(font):
    """Add tracking only between letters. Keep digits and spaces unchanged."""
    names = set()
    gids = font.getReverseGlyphMap()
    for code, name in font.getBestCmap().items():
        char = chr(code)
        if char.isalpha() and unicodedata.name(char, "").startswith(("LATIN ", "CYRILLIC ")):
            # Include ordinary stylistic alternates, including accented
            # and combined forms. Enclosed and raised forms have their own fit.
            for form in ("", ".1", ".ss02"):
                for mark in ("", ".ss03", ".ss07"):
                    alternate = name + form + mark
                    if alternate in gids:
                        names.add(alternate)
    group = tuple(sorted(names))
    amount = otRound(settings()["trackingEm"] * font["head"].unitsPerEm)
    table = buildPairPosClassesSubtable({(group, group): (buildValue({"XAdvance": amount}), None)}, gids)
    append_kern(font, buildLookup([table], flags=8))  # Ignore intervening marks.


@lru_cache(maxsize=2)
def from_text_master(path):
    # This is the current build's intermediate variable master, before
    # optical sizing. Static and variable exports need identical deltas.
    with TTFont(path) as reference:
        return letter_moves(reference)
