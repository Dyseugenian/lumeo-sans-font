"""Join eight distinct static faces of one slope into a variable font."""
import json
from unittest.mock import patch

import freetype
from fontTools import varLib
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib.models import VariationModel

from weight_hints import (NUMERIC_SYMBOLS, assemble, STEM_WINDOWS, TEXT, WEIGHT, align_stem,
                          balance_ve, install, normalized, program_for)
from core_outlines import drawings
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
    # GETVARIATION returns coordinates after avar. Restore the old 200–300
    # interval in storage for the existing hint dispatch and blend functions.
    prep = font["prep"].program
    prep.fromBytecode(prep.getBytecode() + assemble(f"""
        PUSH[] {WEIGHT} RS[] PUSH[] {normalized(300)} LT[] IF[]
          PUSH[] {WEIGHT} {WEIGHT} RS[] PUSH[] 16384 ADD[]
          PUSH[] 128 DIV[] PUSH[] {normalized(200)} ADD[] WS[]
        EIF[]
    """))
    install(font)
    faces = {STYLES[style]: freetype.Face(str(folder / f"LumeoSans-{style}.ttf"))
             for style in fonts}
    cmap = font.getBestCmap()
    interpolated = {cmap[ord(c)]: c for c in TEXT}
    profile = None
    if mode == "reviewed":
        profile = json.loads((SOURCES / "hinting/weight-sizes.json").read_text(encoding="utf8"))[base]
    joined = drawings(font)
    bars = json.loads((SOURCES / "hinting/operator-bars.json").read_text(encoding="utf8"))[base]
    longest = 0
    for name in font.getGlyphOrder():
        branches = [(STYLES[s], bytecode(fonts[s]["glyf"][name])) for s, names in tuned.items() if s in fonts and name in names]
        if name in joined and name != "plusminus":
            glyph = font["glyf"][name]
            code = program_for(font.getGlyphID(name), len(glyph.coordinates), faces, None,
                               bars=bars.get(name))
            if base == "Regular" and interpolated.get(name) in STEM_WINDOWS:
                code += align_stem(joined[name], glyph)
        elif name in NUMERIC_SYMBOLS or name in {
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
        if mode != "original" and name in interpolated and name not in joined:
            glyph = font["glyf"][name]
            # I already shares a program from ExtraLight to Light. Blending its
            # serifs there amplified the stem coverage step at 10 ppem.
            start = 300 if name == cmap[ord("I")] else 200
            sizes = None if profile is None else {int(w): v[interpolated[name]] for w, v in profile.items()}
            code = program_for(font.getGlyphID(name), len(glyph.coordinates), faces, code,
                               start=start, sizes_by_weight=sizes)
            char = interpolated[name]
            if base == "Regular" and char in STEM_WINDOWS:
                code += align_stem(char, glyph)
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
    # One endpoint for both weights avoids rounding two equal sets of deltas.
    # All variation stores (including metrics, layout and CVT) use this model.
    doc.sources = [src for src in doc.sources if STYLES[src.name] != 100]
    for src in doc.sources:
        if STYLES[src.name] == 200:
            src.location["Weight"] = 100
    fonts = {}
    for source in doc.sources:
        fonts[source.name] = TTFont(folder / f"LumeoSans-{source.name}.ttf", recalcTimestamp=False, lazy=False)
        source.font = TTFont(folder / f"LumeoSans-{source.name}.ttf", recalcTimestamp=False, lazy=False)
        # Glyph programs differ between weights, so they are added after merging.
        for name in source.font.getGlyphOrder():
            set_bytecode(source.font["glyf"][name], b"")
    font = merge(doc)
    # Keep the public 100–900 axis. Map [100, 200] to the first master
    # and leave normalized coordinates from Light (300) onward unchanged.
    font["avar"] = newTable("avar")
    # Round the plateau end toward zero in F2Dot14. Rounding -2/3 down
    # moves HarfBuzz one unit off the endpoint at exactly 200.
    end = -10922 / 16384
    font["avar"].segments = {"wght": {-1: -1, end: -1, -1/3: -1/3, 0: 0, 1: 1}}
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
