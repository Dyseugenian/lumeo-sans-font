"""Compile quadratic UFO outlines without renumbering TrueType points."""
import json
from pathlib import Path
from types import SimpleNamespace

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.pens.ttGlyphPen import TTGlyphPointPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ufoLib import UFOReader

SOURCES = Path(__file__).resolve().parents[1] / "sources"


def load_master(style):
    doc = DesignSpaceDocument.fromfile(SOURCES / "LumeoSans.designspace")
    paths = {s.name: Path(s.path) for s in doc.sources}
    paths["Italic"] = SOURCES / "masters/Italic.ufo"
    font = TTFont(recalcTimestamp=False)
    for part in ("tables/" + style, "layout/" + style, "hinting/global"):
        font.importXML(str(SOURCES / (part + ".ttx")))
    order = font.getGlyphOrder()
    metadata = json.loads((SOURCES / "hinting" / (style + ".json")).read_text(encoding="utf8"))
    glyf = font["glyf"] = newTable("glyf")
    glyf.glyphs = {}
    glyf.glyphOrder = list(order)
    font["loca"] = newTable("loca")
    metrics = font["hmtx"] = newTable("hmtx")
    metrics.metrics = {}
    mapping = {}
    with UFOReader(paths[style]) as reader:
        gs = reader.getGlyphSet()
        info = SimpleNamespace()
        reader.readInfo(info)
        if info.unitsPerEm != font["head"].unitsPerEm or info.styleName != style:
            raise ValueError(f"{style}: unexpected master metrics or name")
        if style != "Italic":
            loc = next(s.location["Weight"] for s in doc.sources if s.name == style)
            if loc != font["OS/2"].usWeightClass or loc != info.openTypeOS2WeightClass:
                raise ValueError(f"{style}: inconsistent weight coordinates")
        if set(gs.keys()) != set(order) or set(metadata) != set(order):
            raise ValueError(f"{style}: reconcile glyph order, UFO and hint records")
        for name in order:
            record = metadata[name]
            item = SimpleNamespace(width=0, unicodes=[])
            pen = TTGlyphPointPen(gs)
            gs.readGlyph(name, item, pen)
            glyph = pen.glyph()
            if not glyph.numberOfContours and ("ends" in record or "components" in record):
                raise ValueError(f"{style} {name}: unexpectedly empty outline")
            if glyph.isComposite():
                if [c.glyphName for c in glyph.components] != [c[0] for c in record["components"]]:
                    raise ValueError(f"{style} {name}: component order changed")
                for component, (_, flags) in zip(glyph.components, record["components"]):
                    component.flags = flags
            elif glyph.numberOfContours:
                flags = bytes.fromhex(record["flags"])
                if glyph.endPtsOfContours != record["ends"] or list(glyph.flags) != [v & 1 for v in flags]:
                    raise ValueError(f"{style} {name}: point topology changed, review instructions")
                glyph.flags = bytearray(flags)
            if "instructions" in record:
                glyph.program = Program()
                glyph.program.fromBytecode(bytes.fromhex(record["instructions"]))
            glyf.glyphs[name] = glyph
            metrics.metrics[name] = (int(item.width), 0)
            for code in item.unicodes:
                if code in mapping:
                    raise ValueError(f"{style}: duplicate U+{code:04X}")
                mapping[code] = name
    if mapping != font.getBestCmap():
        raise ValueError(f"{style}: UFO Unicode assignments differ from cmap")
    for name in order:
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        lsb = metadata[name].get("lsb", glyph.xMin)
        metrics.metrics[name] = (metrics.metrics[name][0], lsb)
    return font
