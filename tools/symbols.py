"""Build related mathematical signs from each quadratic master."""
import json
from math import cos, radians, sin, tan

from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

from masters import SOURCES
from weight_hints import assemble, fit_bars, separate_plusminus


def build_symbols(font):
    recipe = json.loads((SOURCES / "symbols.json").read_text())
    glyf = font["glyf"]
    metrics = font["hmtx"]
    slant = tan(radians(-font["post"].italicAngle))
    axis = round(glyf["one"].yMax / 2)
    cmap = font.getBestCmap()
    order = list(font.getGlyphOrder())

    def points(name, indices=None):
        g = glyf[name]
        return [(g.coordinates[i], g.flags[i] & 1) for i in
                (range(len(g.coordinates)) if indices is None else indices)]

    def install(char, width, contours, code=b""):
        cp = ord(char)
        name = cmap.get(cp)
        if name is None:
            name = f"uni{cp:04X}"
            order.append(name)
            for table in font["cmap"].tables:
                if table.isUnicode():
                    table.cmap[cp] = name
        g = Glyph()
        g.numberOfContours = len(contours)
        g.coordinates = GlyphCoordinates()
        g.flags = bytearray()
        g.endPtsOfContours = []
        for contour in contours:
            for (x, y), flag in contour:
                g.coordinates.append((round(x), round(y)))
                g.flags.append(flag)
            g.endPtsOfContours.append(len(g.flags) - 1)
        g.program = Program()
        g.program.fromBytecode(code)
        g.recalcBounds(glyf)
        glyf.glyphs[name] = g
        metrics[name] = (width, g.xMin)

    # Keep the plus symmetric. Move each part away from the old gap by
    # half the deficit. Both case and tabular variants reference this base.
    pm = glyf["plusminus"]
    assert pm.endPtsOfContours == [3, 7, 11]
    shift = round((recipe["gap"] - (pm.coordinates[8][1] - pm.coordinates[1][1])) / 2)
    for i, (x, y) in enumerate(pm.coordinates):
        dy = -shift if i < 4 else shift
        pm.coordinates[i] = x + round(slant * dy), y + dy
    pm.recalcBounds(glyf)
    metrics["plusminus"] = metrics["plusminus"][0], pm.xMin
    # Replace the old autohint, which could round both pieces onto one row.
    pm.program = Program()
    pm.program.fromBytecode(assemble("SVTCA[0]") + fit_bars("plusminus", [y for _, y in pm.coordinates])
                            + separate_plusminus())
    for name in ("plusminus.tf", "plusminus.case", "plusminus.case.tf"):
        glyf[name].recalcBounds(glyf)
        metrics[name] = metrics[name][0], glyf[name].xMin

    def centered(name, data, width, offset=0):
        g = glyf[name]
        dy = axis - (g.yMax + g.yMin) / 2
        dx = (width - metrics[name][0]) / 2 + offset
        return [((x + dx, y + dy), flag) for (x, y), flag in data]

    width = metrics["equal"][0]
    install("∼", width, [centered("asciitilde", points("asciitilde"), width)])
    # Cut the right loop of infinity at its two horizontal tangents.
    inf = glyf["infinity"]
    outer, inner, end = inf.endPtsOfContours
    assert (outer, inner, end) in ((42, 62, 82), (44, 64, 86))
    outline = [*range(14), *range(inner + 5, end - 2), *range((21 if outer == 42 else 22), outer + 1)]
    prop_width = round(metrics["infinity"][0] * 0.80)
    install("∝", prop_width, [
        centered("infinity", points("infinity", ids), metrics["infinity"][0])
        for ids in (outline, range(outer + 1, inner + 1))])

    def bar(length, thickness, angle=0, offset=0):
        c, s = cos(radians(angle)), sin(radians(angle))
        result = []
        for u, v in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
            x = (c * u * length - s * v * thickness) / 2
            y = (s * u * length + c * v * thickness) / 2 + offset
            result.append(((width / 2 + x + slant * y, axis + y), 1))
        return result

    eq = glyf["equal"]
    # Two open chevrons. Limit the stroke at Black so the pair never joins.
    step = recipe["chevron_step"]
    half = 390
    rise = (glyf["less"].yMax - glyf["less"].yMin) / 2
    stroke = eq.coordinates[1][1] - eq.coordinates[0][1]
    t = min(stroke, 260)
    advance = width + step - 120
    for char, direction in (("≪", 1), ("≫", -1)):
        contours = []
        for offset in (-step / 2, step / 2):
            nodes = [(-half, -0.46*t), (-half, 0.46*t), (half, rise),
                     (half, rise - 1.15*t), (-half + 1.28*t, 0), (half, -rise + 1.15*t),
                     (half, -rise)]
            contours.append([((advance/2 + offset + direction*x + slant*y, axis+y), 1)
                             for x, y in nodes[::direction]])
        install(char, advance, contours)

    thickness = round(stroke * 0.88)
    step = round(334 + thickness * 0.36)
    length = eq.coordinates[2][0] - eq.coordinates[1][0]
    bars = [bar(length, thickness, offset=i * step) for i in (-1, 0, 1)]
    ys = [y for contour in bars for (_, y), _ in contour]
    install("≡", width, bars, assemble("SVTCA[0]") + fit_bars("equivalent", ys))

    # Use the diameter of the text circle, with a lighter ring to leave
    # room for a distinct inner operator even at the Black endpoint.
    width = metrics["circlewhite"][0]
    circle = glyf["circlewhite"]
    assert circle.endPtsOfContours in ([19, 39], [19, 37])
    radius = (circle.yMax - circle.yMin) / 2
    inner_y = [y for _, y in circle.coordinates[20:]]
    inner = (max(inner_y) - min(inner_y)) / 2
    ring = [centered("circlewhite", points("circlewhite", range(20)), width)]
    scale = (radius - (radius - inner) * recipe["ring_weight"]) / inner
    cx = (circle.xMin + circle.xMax) / 2
    ring.append([((width / 2 + (x - cx) * scale, axis + (y - axis) * scale), flag)
                 for (x, y), flag in centered("circlewhite", points("circlewhite", range(20, len(circle.coordinates))), width)])
    ring[0] = [((x + width / 2 - cx, y), flag) for (x, y), flag in ring[0]]
    length = recipe["inner_length"] - thickness * 0.5
    for char, angles in (("⊕", (0, 90)), ("⊖", (0,)), ("⊗", (45, -45)), ("⊘", (45,))):
        install(char, width, ring + [bar(length, thickness, angle) for angle in angles])
    font.setGlyphOrder(order)
