"""Context and internal geometry checks for reviewed pairs and UI sizes."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

import freetype as ft
from fontTools.ttLib import TTFont
import uharfbuzz as hb

from audit import ROOT, STYLES
from contexts import shape


def position(face, char, px):
    face.set_pixel_sizes(0, px)
    face.load_char(char, ft.FT_LOAD_NO_AUTOHINT | ft.FT_LOAD_PEDANTIC)
    return [y for _, y in face.glyph.outline.points]


def outline_edges(face, gid):
    # Sample each quadratic outline at eight design units per pixel. Use
    # row edges so legitimate overhangs across different rows are allowed.
    face.set_pixel_sizes(0, 256)
    face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER)
    glyph = face.glyph
    bitmap = glyph.bitmap
    data = bytes(bitmap.buffer)
    rows = {}
    for i in range(bitmap.rows):
        ink = data[i*bitmap.pitch:i*bitmap.pitch+bitmap.width]
        indices = [j for j, value in enumerate(ink) if value >= 128]
        if indices:
            rows[i-glyph.bitmap_top] = (glyph.bitmap_left+indices[0], glyph.bitmap_left+indices[-1]+1)
    return rows


def scan(path, weight, label, failures, counts):
    face = ft.Face(str(path))
    shaper = hb.Font(hb.Face(path.read_bytes()))
    if weight:
        face.set_var_design_coords([weight])
        shaper.set_variations({"wght": weight})
    font = TTFont(path)
    cmap = font.getBestCmap()

    def check(group, ok, *details):
        counts[group] += 1
        if not ok:
            failures.append([label, group, *details])

    def figure(name, px):
        face.set_pixel_sizes(0, px)
        face.load_glyph(font.getGlyphID(name), ft.FT_LOAD_NO_AUTOHINT | ft.FT_LOAD_PEDANTIC)
        return [y for _, y in face.glyph.outline.points]

    style_weight = weight or STYLES[label]
    italic = "Italic" in label
    if style_weight in (400, 500):
        crown = 30 if italic else 29
        for px in range(14, 22):
            ys = position(face, "б", px)
            flag = ys[11] - ys[20]
            bowl = ys[crown] - ys[crown + 16]
            check("б flag weight", flag >= bowl - 6, px, flag, bowl)

    # The bottom of each dot must match exactly before rasterization.
    for px in (*range(9, 34), 40):
        for pair in (("i", "j"), ("uni0456", "uni0458"), ("i.ss07", "j.ss07")):
            bottoms = []
            for name, first in zip(pair, (4, 13)):
                points = figure(name, px)
                bottom = min(points[first:])
                bottoms.append(bottom)
                gap = bottom - max(points[:first])
                # At 9 px the heavy round dot needs a fraction of the gap
                # to keep its top on the existing Bold grid.
                check("dot clearance", gap >= (59 if px == 9 else 64), name, px, gap)
            check("paired dots", bottoms[0] == bottoms[1], pair, px, bottoms)

    for px in (16, 17, 18):
        ys = position(face, "i", px)
        gap = min(ys[4:]) - max(ys[:4])
        if style_weight == 400:
            check("li alignment", gap == 64 and abs(max(ys) - max(position(face, "l", px))) <= 12,
                  px, gap, max(ys))

    # Compare ink at common scan lines, including sloped sides. The outline
    # endpoints suffice for flat cap bars. HarfBuzz applies the actual GPOS.
    for text in ("Г7", "T7", "Т7", "A1", "А1", "ww", "\\j", "_y", "_у", "(j"):
        first, second = shape(shaper, text)
        advance = first[2] + second[3] - first[3]
        if text.endswith(("7", "1", "w")):
            y = 1386 if text[-1] == "7" else 1084 if text == "ww" else 0
            edges = []
            for ch in text:
                face.load_char(ch, ft.FT_LOAD_NO_SCALE | ft.FT_LOAD_NO_HINTING)
                xs = [x for x, yy in face.glyph.outline.points if abs(yy-y) <= 2]
                edges.append(xs)
            gap = advance + min(edges[1]) - max(edges[0])
            check("flat clearance", gap >= 32, text, gap)
        else:
            left, right = (outline_edges(face, g[0]) for g in (first, second))
            common = left.keys() & right.keys()
            clearance = min(advance + (right[y][0] - left[y][1]) * face.units_per_EM / 256
                            for y in common)
            check("overhang", clearance >= 16, text, clearance)

    for op in "≡∼≪≫":
        for text in ("a"+op+"b", "A"+op+"B", "1"+op+"2", "1 "+op+" 2"):
            gid = shape(shaper, text)[len(text)//2][0]
            name = cmap[ord(op)] + ("" if text[0] == "a" else ".case")
            check("context", font.getGlyphName(gid) == name, text)

    for px in range(9, 33):
        for ch, lower, upper in (("₽", 24, 0), ("¥", 4, 6)):
            y = position(face, ch, px)
            gap = y[upper] - y[lower]
            check("currency", gap >= 48, ch, px, gap)
            if ch == "¥" and (px, style_weight) in ((18, 700), (21, 900)):
                lower, upper = y[4] - y[2], y[8] - y[6]
                check("yen bars", lower >= 96 and abs(upper - lower) <= 7, px, lower, upper)
                check("yen leg", y[2] - y[0] >= (144 if px == 18 else 136), px, y[2] - y[0])
            if ch == "₽" and px >= 18 and style_weight > 600:
                # Keep two pixels of stem and room inside the bowl as well.
                check("ruble leg", y[25] - y[13] >= 128, px, y[25] - y[13])
                check("ruble bowl", y[12] - y[3] >= 128, px, y[12] - y[3])
        if px == 17 and style_weight >= 700:
            y = position(face, "Q", px)
            check("Q inner tail", y[30+italic] - y[25+italic] >= 128, px)
            depth = {700: 63, 750: 47, 800: 31, 850: 31, 900: 31}
            check("Q outer tail", y[0] - y[19+italic] == depth[style_weight], px)
        if px == 18 and style_weight == 400:
            y = position(face, "Ц", px)
            check("Ц base", y[4] - y[1] == 92 and y[0] - y[10] == 159, px)
        if px == 16 and style_weight == 500 and not italic:
            y = position(face, "Щ", px)
            check("Щ base", y[2] - y[15] == 91 and y[14] - y[12] == 159, px)
        if px == 18 and style_weight == 500 and not italic:
            y = position(face, "Ч", px)
            check("Ч stem", y[0] - y[17] == 279, px)
        if px >= 16 and style_weight >= 400:
            for name in ("four", "four.tf"):
                y = figure(name, px)
                # Keep the triangle open and expose three rows in 19 px clocks.
                leg = min(y[0], y[9]) - y[10]
                check("four leg", leg >= (192 if px == 19 else 8 * px), name, px, leg)
                check("four triangle", y[5] - y[7] >= 160, name, px, y[5] - y[7])
        if px >= 16 and style_weight >= 700:
            # Measure the exposed details and the strokes that support them
            # in 1/64 px. A larger gap alone can hide a flattened hook.
            y = position(face, "g", px)
            check("g opening", y[18] - y[5] >= 60, px, y[18] - y[5])
            check("g curl", y[5] - y[9] >= 16, px, y[5] - y[9])
            check("g return", y[9] - y[0] >= 96, px, y[9] - y[0])
            if px >= 19:
                y = position(face, "б", px)
                crown = 30 if "Italic" in label else 29
                check("б opening", y[20] - y[crown] >= 56, px, y[20] - y[crown])
                check("б flag", y[11] - y[20] >= 128, px, y[11] - y[20])
            y = position(face, "Ф", px)
            top, bottom = y[37] - y[8], y[0] - y[36]
            check("Ф stem", min(top, bottom) >= 96, px, top, bottom)
            check("Ф joins", min(y[8] - y[27], y[18] - y[0]) >= 112, px)
        tops = [max(position(face, c, px)) for c in "bdhkl"]
        check("ascenders", max(tops) == min(tops), px, tops)
        if "Italic" in label and px >= 22:
            body = position(face, "е", px)
            accented = position(face, "ё", px)
            check("diaeresis", body == accented[:len(body)], px)
        if px in (22, 23):
            for ch, high, low in (("6", 14, 27), ("9", 17, 4)):
                y = position(face, ch, px)
                check("aperture", y[high]-y[low] >= 55, ch, px, y[high]-y[low])
        if px >= 24:
            # Keep the inner turn as well as the gap in both directions.
            for suffix in ("", ".tf"):
                name = "six" + suffix
                y = figure(name, px)
                gap = min(y[14], y[15]) - y[27]
                minimum = 4 * px if style_weight <= 400 else 48
                check("six clearance", gap >= minimum, name, px, gap)
                check("six inner turn", y[18] - y[15] >= 32, name, px, y[18] - y[15])
                name = "nine" + suffix
                y = figure(name, px)
                gap = y[17] - max(y[4], y[5])
                minimum = 4 * px if style_weight <= 600 else 64
                check("nine clearance", gap >= minimum, name, px, gap)
                check("nine inner turn", y[5] - y[8] >= 48, name, px, y[5] - y[8])
        if px in (16, 17):
            centers = []
            for ch, a, b in (("+", 2, 3), ("=", 1, 4), ("≠", 2, 7), ("−", 0, 1)):
                y = position(face, ch, px)
                centers.append((y[a]+y[b])/128)
            check("text axis", max(centers)-min(centers) <= .80, px, centers)

    for ch in "HО0":
        heights = [max(position(face, ch, px)) / 64 for px in range(9, 33)]
        changes = [b-a for a,b in zip(heights, heights[1:])]
        check("height steps", min(changes) >= -.15 and max(changes) <= 1.16, ch, heights)

    if "Italic" in label:
        face.load_char("ы", ft.FT_LOAD_NO_SCALE | ft.FT_LOAD_NO_HINTING)
        points = [x - y * 185 / 1084 for x, y in face.glyph.outline.points]
        return min(points[22:26]) - max(points[:13])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--report", type=Path, default=ROOT / "build/stability.json")
    args = parser.parse_args()
    counts, failures, gaps = Counter(), [], {}
    for style, weight in STYLES.items():
        gap = scan(args.fonts / "static" / f"LumeoSans-{style}.ttf", None, style, failures, counts)
        if gap is not None:
            gaps[weight] = round(gap, 2)
    for sl in ("Regular", "Italic"):
        for w in range(250, 900, 100):
            scan(args.fonts / "variable" / f"LumeoSansVariable-{sl}.ttf", w, sl+str(w), failures, counts)
    for weight in range(400, 900, 100):
        counts["italic spacing"] += 1
        if not 8 <= gaps[weight] - gaps[weight+100] <= 32:
            failures.append(["Italic", "italic spacing", weight, gaps])
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(dict(counts=counts, gaps=gaps, failures=failures),
                                      indent=2, ensure_ascii=False), encoding="utf8")
    print(counts, gaps, "failures", Counter(item[1] for item in failures))
    if failures:
        raise SystemExit(str(failures[:5]))


if __name__ == "__main__":
    main()
