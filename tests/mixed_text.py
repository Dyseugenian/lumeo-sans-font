"""Check adjacent ink in complete HarfBuzz runs with Windows DirectWrite."""
from argparse import ArgumentParser
from collections import Counter
import ctypes as C
from math import ceil, floor
from pathlib import Path

import uharfbuzz as hb

from contexts import shape
from grid import PTR, ROOT, Run, STYLES, face_for, release
from instances import factory, instance
from legibility import rgb_average
from monochrome import run_mask

# Preserve word positions. A bare pair beginning on the pixel grid can miss a
# collision that only occurs after the fractional advances of leading glyphs.
LI_TEXT = "linux-like v1.021"
LINES = (
    "hijk", "ij ji bij mij", "іј јі літо језик",
    LI_TEXT, "Inline list [1/4]", "Light • 14:41", "file://linux/01",
    "billing@li.io", "Limit $1.10 (+1%)", "Flight №148 → 06:45", "link?id=19&v=4",
    "Объём 9,6 ГБ", "Выбор №14", "Суббота, 06:45", "Войти в 11:11",
    "Скидка −14,9%", "Цена 1 234,56 ₽", "Билет 6б / 8в", "Чем заняться?",
    "обновить (4/6)", "клуб «Выбор»", "§4.1 • ₽100", "{0}–{9} : 16/9",
    "Build #1447", "объект 66–б", "July 4–9, 2026", "Вклад 5‰ в год",
)
SIZES = (9, 12, 14, 15, 16, 17, 18, 19, 21.25, 25.5, 40)
JOINS = {
    ("Build #1447", 14): "44",
    ("объект 66–б", 19): "6–",
    ("объект 66–б", 25.5): "6–",
    ("July 4–9, 2026", 25.5): "4–",
    ("Вклад 5‰ в год", 25.5): "кл",
}
COVERAGE = bytes(v >= 128 for v in range(256))


def shared_ink(a, b, channels):
    """Report shared half-coverage samples, aligned by baseline and origin."""
    ax, ay, aw, data_a = a
    bx, by, bw, data_b = b
    left, top = max(ax, bx), max(ay, by)
    right = min(ax + aw, bx + bw)
    bottom = min(ay + len(data_a) // (aw * channels), by + len(data_b) // (bw * channels))
    if left >= right or top >= bottom:
        return False

    def coverage(bitmap):
        x, y, width, data = bitmap
        rows = (((row - y) * width + left - x) * channels for row in range(top, bottom))
        count = (right - left) * channels
        # One low bit per pixel (or per color channel for ClearType).
        samples = b"".join(data[i:i + count] for i in rows)
        return int.from_bytes(samples.translate(COVERAGE), "little")

    return bool(coverage(a) & coverage(b))


def check_dot_rows(font, line, layers, scale, phase, channels, tag):
    """At 17 px Regular the dots should meet the adjacent ascenders."""
    def rows(j):
        left, top, width, data = layers[j % 2]
        gid, _, _, dx, _ = line[j]
        box = font.get_glyph_extents(gid)
        x = (sum(g[2] for g in line[:j]) + dx + box.x_bearing) * scale + phase / 3 - left
        start = max(0, floor(x)) * channels
        stop = min(width, ceil(x + box.width * scale)) * channels
        stride = width * channels
        return [top + i // stride for i in range(0, len(data), stride)
                if max(data[i + start:i + stop]) >= 32]

    pairs = ((0, 1), (6, 7)) if tag[1] == LI_TEXT else ((0, 1), (3, 2))
    for neighbor, index in pairs:
        ascender = rows(neighbor)[0]
        dotted = rows(index)
        # Two rows of dot, one clear row, then the original stem.
        assert dotted[:3] == [ascender, ascender + 1, ascender + 3], (tag, index, ascender, dotted)


def check_join(dw, run, line, pair, scale, tag):
    # Even with no shared subpixel, two abutting strokes can draw one
    # solid bar. Require a lighter sample across every row of the join.
    _, text, _, px, mode, phase = tag
    bitmap = run_mask(dw, run, mode, phase)
    left, _, width, data = rgb_average(bitmap) if mode == "rgb" else bitmap
    boundary = sum(g[2] for g in line if g[1] <= text.index(pair)) * scale + phase / 3 - left
    radius = max(1.5, .105 * px)
    lo, hi = round(boundary - radius), round(boundary + radius)
    assert 0 <= lo < hi <= width, tag
    peak = max(min(data[i + lo:i + hi]) for i in range(0, len(data), width))
    assert peak < 192, (tag, pair, peak)


def check_line(dw, face, font, text, tabular, label, counts, sizes=SIZES, target=None):
    line = shape(font, text, {"tnum": tabular})
    assert all(gid and advance > 0 for gid, _, advance, _, _ in line), (label, text)
    if tabular:
        widths = {g[2] for g in line if text[g[1]].isdecimal()}
        assert len(widths) == 1, (label, text, widths)
    counts["shaped lines"] += 1

    # Keep the original advances and GPOS offsets in both layers. Replacing
    # alternating glyphs with spaces lets us separate ink even in italic.
    n = len(line)
    space = font.get_nominal_glyph(ord(" "))
    layers = [(C.c_uint16 * n)(*(g[0] if i % 2 == side else space
                                for i, g in enumerate(line))) for side in (0, 1)]
    for px in sizes:
        scale = px / font.face.upem
        advances = (C.c_float * n)(*(g[2] * scale for g in line))
        offsets = (C.c_float * (2 * n))(*(v * scale for g in line for v in g[3:]))
        runs = [Run(face, px, n, ids, C.cast(advances, PTR), C.cast(offsets, PTR)) for ids in layers]
        pair = target or JOINS.get((text, px))
        joined = None
        if target or (pair and label[1] >= 899 and "Italic" not in label[0] and (tabular or pair == "кл")):
            ids = (C.c_uint16 * n)(*(g[0] for g in line))
            joined = Run(face, px, n, ids, C.cast(advances, PTR), C.cast(offsets, PTR))
        for mode, channels in (("gray", 1), ("rgb", 3)):
            for phase in range(3):
                a, b = (run_mask(dw, run, mode, phase) for run in runs)
                counts["placements"] += 1
                tag = label, text, tabular, px, mode, phase
                assert not shared_ink(a, b, channels), tag
                if joined is not None:
                    check_join(dw, joined, line, pair, scale, tag)
                    counts["join samples"] += 1
                    if pair == "6–":
                        check_join(dw, joined, line, "–б", scale, tag)
                        counts["join samples"] += 1
                if text in (LI_TEXT, "hijk") and label[1] == 400 and px == 17:
                    check_dot_rows(font, line, (a, b), scale, phase, channels, tag)
                    counts["ascender and dot pairs"] += 2


def check_fractional_joins(dw, face, font, label, counts):
    italic = "Italic" in label[0]
    weight = label[1]

    def check(text, target, *sizes):
        check_line(dw, face, font, text, target in ("6–", "0–"), label, counts, sizes, target)

    if weight >= 700:
        # Check both ends of the fixed-width em dash just beyond the
        # small-size fit and at the fractional Black collision.
        for pair in ("0—", "—6"):
            check_line(dw, face, font, "0—6", True, label, counts, (18.5, 19.5, 25.5), pair)

    if italic and weight in (450, 500, 550):
        check("staff@office.io", "@o", 17.5)
    if italic and weight == 900:
        check("range (0–9)", "0–", 25.5)
        check("Вклад №44 • 18,5% годовых", "кл", 18.5)
        check("выключить 01:45", "кл", 18.5)
        check("объект 66–б", "кт", 18.5)
    if not italic and weight == 900:
        check("Объект №6–б", "кт", 25.5, 26.5)
    if (italic and weight == 900) or (not italic and weight == 800):
        check("Объект №6–б", "6–", 18.5)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    folder = parser.parse_args().fonts
    counts = Counter()
    dw = factory()
    try:
        samples = [(folder / f"static/LumeoSans-{style}.ttf", weight, False)
                   for style, weight in STYLES.items()]
        samples.extend((folder / f"variable/LumeoSansVariable-{slope}.ttf", weight, True)
                       for slope in ("Regular", "Italic") for weight in (*range(150, 900, 100), 400))
        samples.extend((folder / "variable/LumeoSansVariable-Regular.ttf", w, True)
                       for w in (750.25, 800, 825, 875, 899, 900))
        samples.extend((folder / "variable/LumeoSansVariable-Italic.ttf", w, True)
                       for w in (500, 900))
        for path, weight, variable in samples:
            font = hb.Font(hb.Face(path.read_bytes()))
            if variable:
                font.set_variations({"wght": weight})
            face = instance(dw, path, weight) if variable else face_for(dw, path)
            try:
                check_fractional_joins(dw, face, font, (path.stem, weight), counts)
                for text in LINES:
                    for tabular in (False, True) if any(c.isdecimal() for c in text) else (False,):
                        check_line(dw, face, font, text, tabular, (path.stem, weight), counts)
            finally:
                release(face)
    finally:
        release(dw)
    print("Mixed text", dict(counts))


if __name__ == "__main__":
    main()
