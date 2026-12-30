"""Audit real text, spacing, stroke density, counters and smoothing."""
import argparse
from collections import Counter
import json
import hashlib
import math
import ots
from pathlib import Path
import sys
import unicodedata

import freetype
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import USE_MY_METRICS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from masters import SLOPES, STYLES, slope
from install_freetype import VERSION as FREETYPE_VERSION

if '.'.join(map(str, freetype.version())) != FREETYPE_VERSION:
    raise RuntimeError('Run python tools/install_freetype.py in the project virtualenv')

LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
CYR = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя"
DIGITS = "0123456789"
CORE = LATIN + CYR + DIGITS
WORDS = ["Применим масштаб 100%", "В четверг мы выезжаем в восемь утра.",
         "Зал 3 · Заказ 313", "AVA To Wa office", "Ёжик и Йошкар-Ола",
         "Время вылета 10:45", "№ 12 · 15 000 ₽", "A\u20dd A\u20de", "1/2 3/4"]
PAIRS = [a + b for chars in (LATIN, CYR, DIGITS) for a in chars for b in chars]

# Letters that repeat a base drawing without a Unicode decomposition.
SHARED = {"M": "МΜϺӍ", "м": "ӎᴍ", "З": "Ҙ", "ж": "җ"}
TOLERANCE = 4  # font units


def contours(font, name):
    points, ends, _ = font["glyf"][name].getCoordinates(font["glyf"])
    starts = [0] + [end + 1 for end in ends]
    return [list(points[a:b]) for a, b in zip(starts, starts[1:])]


def distance(a, b):
    """Return the largest point difference after a horizontal shift."""
    if [len(c) for c in a] != [len(c) for c in b]:
        return float("inf")
    delta = [(p[0] - q[0], p[1] - q[1]) for c, d in zip(a, b) for p, q in zip(c, d)]
    shift = sorted(x for x, _ in delta)[len(delta) // 2]
    return max(max(abs(x - shift), abs(y)) for x, y in delta)


def base_checks(font, style, errors):
    """Keep accented letters and lookalikes in step with their base drawing."""
    cmap = font.getBestCmap()
    cases = [(base, ch, "") for base, chars in SHARED.items() for ch in chars]
    for code in cmap:
        base, *marks = unicodedata.normalize("NFD", chr(code))
        # I, i and j lose a dot or serif under an accent. A horn joins the outline.
        if (marks and ord(base) in cmap and base.isalpha() and base not in "Iijії"
                and "\u031b" not in marks):
            cases.append((base, chr(code), "".join(marks)))
    for base, ch, marks in cases:
        body = contours(font, cmap[ord(base)])
        for name in (cmap[ord(ch)], cmap[ord(ch)] + ".ss07"):
            if name not in font["glyf"].glyphs:
                continue
            drawn = contours(font, name)
            extra = drawn[len(body):]
            if distance(drawn[:len(body)], body) > TOLERANCE:
                errors.append(f"{style} {ch} {name} differs from {base}")
            if marks == "\u0308" and len(extra) == 2 and distance(extra[:1], extra[1:]) > TOLERANCE:
                errors.append(f"{style} {ch} {name} has uneven dots")
    return len(cases)


def script_checks(font, style, errors):
    """Shared forms must keep the same advance, baseline and height."""
    cmap = font.getBestCmap()
    for pair in "AА BВ CС EЕ HН KК MМ OО PР TТ XХ aа cс eе oо pр xх yу".split():
        metrics = []
        for ch in pair:
            name = cmap[ord(ch)]
            glyph = font["glyf"][name]
            metrics.append((font["hmtx"][name][0], glyph.yMin, glyph.yMax))
        if metrics[0] != metrics[1]:
            errors.append(f"{style} {pair} script metrics differ: {metrics}")


def yeru_checks(font, style, errors):
    """Keep the two parts of ы and Ы closer to each other than to the next letter."""
    cmap = font.getBestCmap()
    slant = math.tan(math.radians(-font["post"].italicAngle))
    for ch, neighbour in ("ын", "ЫН"):
        def extents(char):
            name = cmap[ord(char)]
            sides = [[x - y * slant for x, y in c] for c in contours(font, name)]
            return [(min(c), max(c)) for c in sides], font["hmtx"][name][0]
        (bowl, counter, stem), width = extents(ch)
        if not bowl[0] < counter[0] < counter[1] < bowl[1]:
            errors.append(f"{style} {ch} counter exceeds the bowl")
        other, other_width = extents(neighbour)
        inside = stem[0] - bowl[1]
        before = other_width - max(b for _, b in other) + bowl[0]
        after = width - stem[1] + min(a for a, _ in other)
        if inside <= 0:
            errors.append(f"{style} {ch} has no clear gap between its parts")
        if ch == "ы" and STYLES[style] >= (700 if style.endswith("Italic") else 400):
            # The diagonal of х comes closer than н in the word Выход.
            following, _ = extents("х")
            to_kha = width - stem[1] + min(a for a, _ in following)
            if inside >= to_kha:
                errors.append(f"{style} Выход: inner gap {inside:.0f}, gap to х {to_kha:.0f}")
        if inside >= min(before, after):
            errors.append(f"{style} {ch} gap inside {inside:.0f}, next to {neighbour} {before:.0f} and {after:.0f}")


def check_one(font, style, errors):
    # Compare both sides of the foot on the same scanline, also in italics.
    # The tabular stem overlaps a separate foot contour at the baseline.
    for name, ends, edge, tip in (
            ("one", [10], (1, 2, 8, 9), 4),
            ("one.tf", [3, 11], (0, 6, 5, 3), 9)):
        glyph = font["glyf"][name]
        if list(glyph.endPtsOfContours) != ends:
            errors.append(f"{style} {name} review point order")
            continue
        points = glyph.coordinates
        a, b, c, d = (points[i][0] for i in edge)
        if not (a < b < c < d and abs((b - a) - (d - c)) <= 1):
            errors.append(f"{style} {name} unbalanced foot")
        lower, upper = points[tip:tip+2]
        if lower[0] <= upper[0] or lower[1] >= upper[1]:
            errors.append(f"{style} {name} lost angled tip")


def shape(font, text, features=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return [(i.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def text_checks(path, baseline, variable, weight, errors):
    font = hb.Font(hb.Face(path.read_bytes()))
    instance = hb.Font(variable)
    instance.set_variations({"wght": weight})
    old = hb.Font(hb.Face(baseline.read_bytes())) if baseline else None
    digest = hashlib.sha256()
    for text in WORDS + PAIRS:
        run = shape(font, text)
        digest.update(repr(run).encode("ascii"))
        if any(not glyph[0] for glyph in run) or sum(p[1] for p in run) <= 0:
            errors.append(f"{path.stem} invalid shaping {text}")
        if run != shape(instance, text):
            errors.append(f"{path.stem} shapes differently from the variable font {text}")
        if old and run != shape(old, text):
            errors.append(f"{path.stem} changed shaping {text}")
    for face in (font, instance):
        cell = shape(face, "0", {"tnum": True})[0][1]
        for text in (DIGITS, "11:11", "08:45", "1,111.11", "6,584.06"):
            run = shape(face, text, {"tnum": True})
            if [p[1] for p in run] != [cell if c.isdigit() else 550 for c in text]:
                errors.append(f"{path.stem} tabular widths {text}")
        if len({shape(face, c)[0][1] for c in "+−×÷=≤≥±≠≈∼≡"}) != 1:
            errors.append(f"{path.stem} unequal operator widths")
    for base in CORE:
        for mark in "\u0323\u20dd\u20de":
            run = shape(font, base + mark)
            if (len(run) not in (1, 2) or any(p[0] == 0 for p in run)
                    or (len(run) == 2 and (run[1][1] or not run[1][3]))):
                errors.append(f"{path.stem} unpositioned {base} U+{ord(mark):04X}")
    for mark in "\u20dd\u20de":
        if len(shape(font, "A" + mark)) != 1:
            errors.append(f"{path.stem} missing enclosure ligature")

    return digest.hexdigest()


def holes(rows, cutoff):
    # Count enclosed white regions using four-connected neighbours.
    w, h = len(rows[0]), len(rows)
    white = {(x, y) for y, row in enumerate(rows) for x, v in enumerate(row) if v < cutoff}
    count = 0
    while white:
        stack = [white.pop()]
        enclosed = True
        while stack:
            x, y = stack.pop()
            if x == 0 or x == w-1 or y == 0 or y == h-1:
                enclosed = False
            for p in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                if p in white:
                    white.remove(p)
                    stack.append(p)
        count += enclosed
    return count


def audit(folder, baseline):
    errors, review = [], []
    totals = Counter()
    weights = {}
    signatures = {}
    outlines = {}
    variable = {}
    for base in SLOPES:
        path = folder.with_name("variable") / f"LumeoSansVariable-{base}.ttf"
        for file in (path, ROOT / "web/variable" / (path.stem + ".woff2")):
            ots.sanitize(str(file), check=True, capture_output=True)
        variable[base] = hb.Face(path.read_bytes())
        probe = hb.Font(variable[base])
        for w in (*range(100, 201), 199.99, 201):
            probe.set_variations({"wght": w})
            coordinate, optical = probe.get_var_coords_normalized()
            if optical != 0:
                errors.append(f"{base} weight {w} changed default optical size")
            if (coordinate == -1) != (w <= 200):
                errors.append(f"{base} weight {w} has unexpected floor coordinate {coordinate}")
    for style, weight in STYLES.items():
        path = folder / f"LumeoSans-{style}.ttf"
        for file in (path, ROOT / "web/static" / (path.stem + ".woff2")):
            ots.sanitize(str(file), check=True, capture_output=True)
        signatures[style] = text_checks(path, baseline / path.name if baseline and (baseline / path.name).exists() else None,
                                        variable[slope(style)], weight, errors)
        face = freetype.Face(str(path))
        with TTFont(path) as font:
            os2 = font["OS/2"]
            if slope(style) == "Regular":
                # The upright masters share their original round margins.
                # O is now 50 units narrower at its original advance. Zero
                # retains both margins, including in the heaviest weights.
                def margins(name):
                    advance, left = font["hmtx"][name]
                    return left, advance - font["glyf"][name].xMax

                if any(a - b != 25 for a, b in zip(margins("O"), margins("zero"))):
                    errors.append(f"{style} inconsistent O and zero spacing")
            totals["base_shapes"] += base_checks(font, style, errors)
            script_checks(font, style, errors)
            yeru_checks(font, style, errors)
            check_one(font, style, errors)
            for cp in (0x323, 0x20DD, 0x20DE):
                name = font.getBestCmap()[cp]
                if font["hmtx"][name][0] or font["GDEF"].table.GlyphClassDef.classDefs.get(name) != 3:
                    errors.append(f"{style} invalid combining mark {name}")
            for name in font.getGlyphOrder():
                g = font["glyf"][name]
                if name in ("colon", "colon.case", "periodcentered"):
                    for part in getattr(g, "components", ()):
                        if (part.flags & USE_MY_METRICS and
                                font["hmtx"][part.glyphName][0] != font["hmtx"][name][0]):
                            errors.append(f"{style} {name} inherits an incompatible advance")
                if getattr(g, "yMax", 0) > os2.usWinAscent or getattr(g, "yMin", 0) < -os2.usWinDescent:
                    errors.append(f"{style} {name} outside Windows bounds")
                topology = (g.numberOfContours, tuple(getattr(g, "endPtsOfContours", ())),
                            bytes(v & 1 for v in getattr(g, "flags", ())),
                            tuple(c.glyphName for c in getattr(g, "components", ())))
                if outlines.setdefault((slope(style), name), topology) != topology:
                    errors.append(f"{style} incompatible topology {name}")
                totals["glyphs"] += 1
        for size in range(9, 33):
            face.set_pixel_sizes(0, size)
            for c in CORE:
                face.load_char(c, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_NORMAL)
                bm = face.glyph.bitmap
                raw = bytes(bm.buffer)
                ink = sum(raw)
                totals["rasters"] += 1
                if not ink:
                    errors.append(f"{style} {c} {size}px empty")
                    continue
                if not any(0 < v < 255 for v in raw):
                    review.append(f"no gray edge {style} {c} {size}")
                key = slope(style), size, c
                if weights.get(key, 0) > ink * 1.05:
                    review.append(f"density decrease {style} {c} {size}")
                weights[key] = ink
                rows = [raw[i:i+bm.width] for i in range(0, len(raw), bm.pitch)]
                if c in "ВвB8ыОоO0":
                    target = 2 if c in "ВвB8" else 1
                    # Thin strokes never reach full black, so scale to the darkest pixel.
                    counts = [holes(rows, threshold * max(raw) / 255) for threshold in (90, 128, 166)]
                    if target not in counts:
                        required = (
                            (c == "ы" and style in ("ThinItalic", "ExtraLightItalic"))
                            or (c in "ВвB8" and style in ("Thin", "ThinItalic"))
                        )
                        issues = errors if required else review
                        issues.append(f"counter {style} {c} {size} {counts}")
                if c in "НHнПп" and slope(style) == "Regular":
                    # Compare opposite stems on a horizontal scanline away from the bar.
                    scan = max(rows[:max(1, len(rows)//3)], key=sum) if c in "НHн" else rows[-2]
                    mid = len(scan)//2
                    if abs(sum(scan[:mid])-sum(scan[-mid:])) > 255:
                        review.append(f"stem imbalance {style} {c} {size}")
                if c in "НHОO08" and slope(style) == "Regular":
                    cx = sum((x+.5)*v for row in rows for x, v in enumerate(row)) / ink
                    shift = cx + face.glyph.bitmap_left - face.glyph.advance.x / 128
                    if abs(shift) > 1:
                        review.append(f"horizontal center {style} {c} {size} {shift:.2f}")
    totals["shaped_runs"] = len(STYLES) * (len(PAIRS) + len(WORDS))
    reference = Path(__file__).with_name("shaping.json")
    if json.loads(reference.read_text()) != signatures:
        errors.append("Shaping changed. Compare the pair and word runs with --baseline.")
    report = {"shaping": signatures, "totals": totals, "errors": errors, "review": review}
    out = ROOT / "build/audit.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    print(totals, len(errors), "errors", len(review), "review items")
    if errors:
        raise SystemExit(f"See {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    audit(ROOT / "fonts/static", args.baseline)
