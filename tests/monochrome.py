"""DirectWrite monochrome regressions and optional pixel comparison to a prior build."""
from argparse import ArgumentParser
import ctypes as C
from itertools import groupby
from pathlib import Path

from fontTools.ttLib import TTFont

from grid import CHARS, PTR, ROOT, Run, W, face_for, method, release
from instances import factory, instance

SYMBOLS = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~±−×÷≈≠≤≥∞√∑∏∫∆∂∇πμαβσρΔΩχΣ²³⁰¹⁻°‰‱½¼¾⅓⅔⅛⅜⅝⅞€£¥₽₹¢₴₸₿₩№©®™§¶†‡•·…–—‑«»“”‘’„‹›′″←↑→↓↔↕↗↘✓✔✕★☆♥◆●○■□▲▼▶◀≡∼≪≫∝∈∉∩∪∧∨⊕⊗℅℃℉µ"


def mask(dw, face, gid, size, mode, phase=0, *, allow_empty=False):
    run = Run(face, size, 1, C.pointer(C.c_uint16(gid)))
    return run_mask(dw, run, mode, phase, allow_empty=allow_empty)


def run_mask(dw, run, mode, phase=0, *, allow_empty=False):
    """Rasterize the complete run, retaining fractional advances and origin."""
    analysis, box = PTR(), W.RECT()
    # IDWriteFactory2::CreateGlyphRunAnalysis. Use natural symmetric for both AA paths.
    analyze = method(dw, 30, PTR, PTR, C.c_int, C.c_int, C.c_int, C.c_int,
                     C.c_float, C.c_float, PTR)
    analyze(dw, C.byref(run), None, 1 if mode == "mono" else 5, 0, 0,
            int(mode == "gray"), phase / 3, 0, C.byref(analysis))
    try:
        texture = int(mode == "rgb")
        method(analysis, 3, C.c_int, PTR)(analysis, texture, C.byref(box))
        width = box.right - box.left
        length = width * (box.bottom - box.top) * (3 if texture else 1)
        if not length:
            if allow_empty:
                return box.left, box.top, width, b""
            raise AssertionError((list(run.indices[:run.count]), run.size, mode, "blank"))
        data = C.create_string_buffer(length)
        method(analysis, 4, C.c_int, PTR, PTR, W.UINT)(
            analysis, texture, C.byref(box), data, length)
        return box.left, box.top, width, data.raw
    finally:
        release(analysis)


def components(points, diagonal):
    steps = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    if diagonal:
        steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    count = 0
    while points:
        count += 1
        queue = [points.pop()]
        for x, y in queue:
            for dx, dy in steps:
                point = x + dx, y + dy
                if point in points:
                    points.remove(point)
                    queue.append(point)
    return count


LETTERS = ''.join(c for c in CHARS if c.isalpha())
PAIRS = tuple(zip("ACEHMOPTXaceopxy", "АСЕНМОРТХасеорху"))
ONE_HOLE = "ADOPQRabdegopqАБДОРЪЫЬЮЯабдеёорыъьюя9"
TWO_HOLES = "BВФвф"
STEM_GROUPS = (
    # Sample an unobstructed horizontal row, away from bars and shoulders.
    ("HНШЩЫЦЧU", .60), ("шщч", .45), ("EЕFLГI", .23),
    ("mnilТTтhнпrП", None),
)


def check_alphabet(bitmaps):
    for size in range(9, 25):
        for latin, russian in PAIRS:
            assert bitmaps[latin, size] == bitmaps[russian, size], (latin, russian, size)
        for char in LETTERS:
            ink = bitmaps[char, size][3].count(255)
            if size > 9:
                previous = bitmaps[char, size - 1][3].count(255)
                assert ink * 5 > previous * 4, (char, size, "lost at least 20% ink", previous, ink)


def check_shape(char, size, bitmap):
    _, top, width, data = bitmap
    assert set(data) <= {0, 255}
    ink = {(i % width, i // width) for i, a in enumerate(data) if a}
    field = {(x, y) for x in range(-1, width + 1) for y in range(-1, len(data) // width + 1)}
    holes = components(field - ink, False) - 1
    parts = components(ink.copy(), True)
    expected_holes = 2 if char in TWO_HOLES else int(char in ONE_HOLE)
    expected_parts = 3 if char in "Ёё" else 2 if char in 'ЫыЙйij«»"' else 1
    assert holes == expected_holes, (char, size, "holes", holes)
    assert parts == expected_parts, (char, size, "parts", parts)
    for chars, fraction in STEM_GROUPS:
        if char not in chars:
            continue
        row = (-2 if fraction is None else -round(size * fraction)) - top
        stems = [len(list(group)) for value, group in groupby(data[row * width:(row + 1) * width]) if value]
        expected = 3 if char in "ШЩшщm" else 1 if char in "ilEЕFLГIТTтr" else 2
        assert stems == [1 if size < 15 else 2] * expected, (char, size, stems)

    if char in "CcСс":
        right = max(x for x, y in ink)
        for x, y in ink:
            if x == right:
                assert {(x - 1, y), (x, y - 1), (x, y + 1)} & ink, (char, size, "loose tip")
    if char in "XxХхVvWwYМMмЖжФOoОоICcСс":
        xs, ys = zip(*ink)
        if char in "CcСс":
            reflected = {(x, min(ys) + max(ys) - y) for x, y in ink}
        else:
            reflected = {(min(xs) + max(xs) - x, y) for x, y in ink}
        limit = .13 if char == "ж" else .09
        assert len(ink - reflected) <= limit * len(ink), (char, size, "asymmetry")


def open_face(dw, folder, weight):
    if weight is None:
        return face_for(dw, folder / "static/LumeoSans-Regular.ttf")
    return instance(dw, folder / "variable/LumeoSansVariable-Regular.ttf", weight)


def compare_all_glyphs(dw, old, current, weight, glyphs):
    count = 0
    for gid, name in enumerate(glyphs):
        for size in range(9, 33):
            for mode in ("gray", "rgb"):
                for phase in range(3):
                    key = gid, size, mode, phase
                    before = mask(dw, old, *key, allow_empty=True)
                    after = mask(dw, current, *key, allow_empty=True)
                    assert before == after, (name, weight, key)
                    count += 1
    return count


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, help="Prior fonts directory for AA and axis checks")
    parser.add_argument("--all-aa", action="store_true", help="Compare all Regular glyphs at 9–32 px")
    args = parser.parse_args()
    if args.all_aa and not args.reference:
        parser.error("--all-aa requires --reference")
    root = ROOT / "fonts"
    with TTFont(root / "static/LumeoSans-Regular.ttf") as font:
        glyphs = font.getGlyphOrder()
        cmap = font.getBestCmap()
        if args.reference:
            for folder in (root, args.reference):
                for path in ("static/LumeoSans-Regular.ttf", "variable/LumeoSansVariable-Regular.ttf"):
                    with TTFont(folder / path) as other:
                        assert glyphs == other.getGlyphOrder(), (folder, path, "different glyph order")
        ids = {c: font.getGlyphID(cmap[ord(c)]) for c in CHARS + SYMBOLS if ord(c) in cmap}
    assert len(LETTERS) == 118 and set(LETTERS) <= ids.keys()
    dw = factory()
    regular = open_face(dw, root, None)
    count = 0
    try:
        for weight in [400, None] + ([350, 399, 401, 450, 550, 650, 750, 850, 150, 250] if args.reference else []):
            bitmaps = {}
            current = open_face(dw, root, weight)
            old = open_face(dw, args.reference, weight) if args.reference else None
            try:
                for char, gid in ids.items():
                    for size in range(9, 25):
                        actual = mask(dw, current, gid, size, "mono")
                        if weight in (400, None) and (char in LETTERS or char in '59"«»'):
                            bitmaps[char, size] = actual
                            check_shape(char, size, actual)
                            assert actual == mask(dw, regular, gid, size, "mono"), (char, size, weight)
                        if old and not (args.all_aa and weight in (400, None)):
                            if weight not in (400, None):
                                assert actual == mask(dw, old, gid, size, "mono"), (char, size, weight)
                            for mode in ("gray", "rgb"):
                                for phase in range(3):
                                    key = gid, size, mode, phase
                                    assert mask(dw, old, *key) == mask(dw, current, *key), (char, weight, key)
                                    count += 1
                if bitmaps:
                    check_alphabet(bitmaps)
                    if args.all_aa:
                        count += compare_all_glyphs(dw, old, current, weight, glyphs)
            finally:
                release(current)
                if old:
                    release(old)
    finally:
        release(regular)
        release(dw)
    print(f"Monochrome OK, {len(ids)} mapped characters, {count} AA comparisons")


if __name__ == "__main__":
    main()
