"""Join nine static faces of one slope into a variable font."""
import json
from unittest.mock import patch

import freetype
from fontTools import varLib
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib.models import VariationModel

from weight_hints import (NUMERIC_SYMBOLS, DIAGONALS, STEM_WINDOWS, TEXT, WEIGHT, align_stem,
                          balance_ve, fit_diagonals, install, normalized, program_for, thin_n)
from masters import SLOPES, SOURCES, STYLES, add_tables

# IF, ELSE and EIF
IF, ELSE, EIF = b"\x58", b"\x1b", b"\x59"


class NeighbourModel(VariationModel):
    """Limit each master to the span between its two neighbours.

    Only one master then applies at each named weight, so the variable font
    reproduces the static drawings without accumulated rounding.
    """

    def _computeMasterSupports(self):
        (axis,) = {name for location in self.locations for name in location}
        stops = sorted({location.get(axis, 0) for location in self.locations})
        self.supports = []
        for location in self.locations:
            peak = location.get(axis, 0)
            i = stops.index(peak)
            edges = stops[max(i - 1, 0)], peak, stops[min(i + 1, len(stops) - 1)]
            self.supports.append({axis: edges} if peak else {})
        self._computeDeltaWeights()


def merge(doc):
    # Store every point delta. DirectWrite rounds inferred deltas differently,
    # which moves straight stems away from their position in the static font.
    def add_gvar(font, model, masters, optimize):
        original(font, model, masters, optimize=False)

    original = varLib._add_gvar
    with (patch.object(varLib.models, "VariationModel", NeighbourModel),
          patch.object(varLib, "_add_gvar", add_gvar)):
        return varLib.build(doc)[0]


def bytecode(glyph):
    program = getattr(glyph, "program", None)
    return program.getBytecode() if program else b""


def set_bytecode(glyph, code):
    if code or glyph.numberOfContours > 0:
        glyph.program = Program()
        glyph.program.fromBytecode(code)
    elif hasattr(glyph, "program"):
        del glyph.program


def between(low, high):
    program = Program()
    program.fromAssembly(f"""
        PUSHB[ ] {WEIGHT}
        RS[ ]
        PUSHW[ ] {normalized(high)}
        LT[ ]
        PUSHB[ ] {WEIGHT}
        RS[ ]
        PUSHW[ ] {normalized(low)}
        GTEQ[ ]
        AND[ ]
    """)
    return program.getBytecode()


def dispatch(branches, fallback):
    """Run a static face's reviewed program near its weight and the fallback elsewhere."""
    joined = []
    for weight, code in sorted(branches):
        if joined and joined[-1][1] == weight - 50 and joined[-1][2] == code:
            joined[-1][1] = weight + 50
        else:
            joined.append([weight - 50, weight + 50, code])
    result = fallback
    for low, high, code in reversed(joined):
        result = between(low, high) + IF + code + ELSE + result + EIF
    return result


def hint(font, base, fonts, folder, mode):
    """Install the variable programs and reuse the tuned static ones."""
    data = json.loads((SOURCES / "hinting" / f"Variable{base}.json").read_text(encoding="utf8"))
    programs, tuned = data["programs"], {s: set(names) for s, names in data["tuned"].items()}
    font.importXML(str(SOURCES / "hinting/variable.ttx"))
    if mode != "original":
        install(font)
        faces = {STYLES[style]: freetype.Face(str(folder / f"LumeoSans-{style}.ttf"))
                 for style in fonts}
    cmap = font.getBestCmap()
    interpolated = {cmap[ord(c)]: c for c in TEXT}
    profile = None
    if mode == "reviewed":
        profile = json.loads((SOURCES / "hinting/weight-sizes.json").read_text(encoding="utf8"))[base]
    longest = 0
    for name in font.getGlyphOrder():
        branches = [(STYLES[s], bytecode(fonts[s]["glyf"][name])) for s, names in tuned.items() if name in names]
        if name in NUMERIC_SYMBOLS or name in {
                "plusminus", "circleplus", "circlemultiply", "uni2296", "uni2298"}:
            # Derived symbols share current programs. Old master instructions
            # can refer to points that no longer exist on the smaller rings.
            code, = {bytecode(f["glyf"][name]) for f in fonts.values()}
        elif name in programs:
            code = dispatch(branches, bytes.fromhex(programs[name]))
        else:
            # Without a variable program every weight has to share one.
            shared = {bytecode(f["glyf"][name]) for f in fonts.values()}
            if branches or len(shared) != 1:
                raise ValueError(f"{base} {name}: no variable hint program")
            code = shared.pop()
        if base == "Regular" and name == "N":
            # Interpolated rows already include the new Thin diagonal.
            code += between(100, 150) + IF + thin_n(font["glyf"][name], diagonal=True) + EIF
        minimum = DIAGONALS.get(interpolated.get(name))
        if minimum and not any(weight == 100 for weight, _ in branches):
            thin = fonts["ThinItalic" if base == "Italic" else "Thin"]
            code += between(100, 150) + IF + fit_diagonals(thin["glyf"][name], minimum) + EIF
        if mode != "original" and name in interpolated:
            glyph = font["glyf"][name]
            # I already shares a program from Thin to Light. Blending its
            # serifs there amplified the stem coverage step at 10 ppem.
            start = 300 if name == cmap[ord("I")] else 100
            sizes = None if profile is None else {int(w): v[interpolated[name]] for w, v in profile.items()}
            if minimum and sizes is not None:
                # Blend the corrected Thin coordinates into ExtraLight instead
                # of switching the diagonal abruptly at weight 150.
                sizes[100] = sorted(set(sizes[100]).union(range(minimum, 97)))
            code = program_for(font.getGlyphID(name), len(glyph.coordinates), faces, code,
                               start=start, sizes_by_weight=sizes)
            char = interpolated[name]
            if base == "Regular" and char in STEM_WINDOWS:
                code += align_stem(char, glyph)
        if base == "Regular" and name == "N":
            code += between(100, 200) + IF + thin_n(font["glyf"][name], diagonal=False) + EIF
        if base == "Regular" and name == "uni0432":
            # Also cover shared and interpolated hints. Already balanced
            # static branches have no excess left for this pass to move.
            code += between(400, 950) + IF + balance_ve(font["glyf"][name]) + EIF
        set_bytecode(font["glyf"][name], code)
        longest = max(longest, len(code))
    return longest


def build_variable(base, folder, mode="reviewed"):
    """Build one slope from the finished static TTFs in folder."""
    doc = DesignSpaceDocument.fromfile(SOURCES / SLOPES[base])
    fonts = {}
    for source in doc.sources:
        fonts[source.name] = TTFont(folder / f"LumeoSans-{source.name}.ttf", recalcTimestamp=False, lazy=False)
        source.font = TTFont(folder / f"LumeoSans-{source.name}.ttf", recalcTimestamp=False, lazy=False)
        # Glyph programs differ between weights, so they are added after merging.
        for name in source.font.getGlyphOrder():
            set_bytecode(source.font["glyf"][name], b"")
    font = merge(doc)
    limits = [f["maxp"] for f in fonts.values()]
    # The source metadata predates the derived symbols. Preserve the merged
    # counts before any lazy loading of horizontal metrics or variations.
    count = font["hhea"].numberOfHMetrics
    add_tables(font, "Variable" + base)
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    font["hhea"].numberOfHMetrics = count
    limits.append(font["maxp"])
    longest = hint(font, base, fonts, folder, mode)
    font["maxp"].maxSizeOfInstructions = longest
    font["maxp"].maxStackElements = max(m.maxStackElements for m in limits)
    font["OS/2"].recalcAvgCharWidth(font)
    for tag in ("cvar", "gvar", "fvar", "HVAR", "MVAR", "STAT"):
        if tag not in font:
            raise ValueError(f"{base}: the variable font has no {tag} table")
    font.recalcTimestamp = False
    return font
