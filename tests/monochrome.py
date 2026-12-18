"""DirectWrite monochrome regressions and optional pixel comparison to a prior build."""
from argparse import ArgumentParser
import ctypes as C
from itertools import groupby
from pathlib import Path

from fontTools.ttLib import TTFont

from grid import CHARS, PTR, ROOT, Run, W, face_for, method, release
from instances import factory, instance

SYMBOLS = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~±−×÷≈≠≤≥∞√∑∏∫∆∂∇πμαβσρΔΩχΣ²³⁰¹⁻°‰‱½¼¾⅓⅔⅛⅜⅝⅞€£¥₽₹¢₴₸₿₩№©®™§¶†‡•·…–—‑«»“”‘’„‹›′″←↑→↓↔↕↗↘✓✔✕★☆♥◆●○■□▲▼▶◀≡∼≪≫∝∈∉∩∪∧∨⊕⊗℅℃℉µ"
TARGETS = 'HНШЩЫmnilNИЙ59"«»'


def mask(dw, face, gid, size, mode, phase=0):
    run = Run(face, size, 1, C.pointer(C.c_uint16(gid)))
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
            raise AssertionError((gid, size, mode, "blank"))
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


def check_shape(char, size, bitmap):
    _, top, width, data = bitmap
    assert set(data) <= {0, 255}
    ink = {(i % width, i // width) for i, a in enumerate(data) if a}
    field = {(x, y) for x in range(-1, width + 1) for y in range(-1, len(data) // width + 1)}
    holes = components(field - ink, False) - 1
    parts = components(ink, True)
    assert holes == int(char in "Ы9"), (char, size, "holes", holes)
    assert parts == (2 if char in 'ЫЙi«»"' else 1), (char, size, "parts", parts)
    if char in "HНШЩЫmnil":
        row = (-2 if char in "mnil" else round(-size * .6)) - top
        stems = [len(list(group)) for value, group in groupby(data[row * width:(row + 1) * width]) if value]
        expected = 3 if char in "ШЩm" else 1 if char in "il" else 2
        assert stems == [1 if size < 15 else 2] * expected, (char, size, stems)


def open_face(dw, folder, weight):
    if weight is None:
        return face_for(dw, folder / "static/LumeoSans-Regular.ttf")
    return instance(dw, folder / "variable/LumeoSansVariable-Regular.ttf", weight)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, help="Prior fonts directory for AA and axis checks")
    args = parser.parse_args()
    root = ROOT / "fonts"
    with TTFont(root / "static/LumeoSans-Regular.ttf") as font:
        cmap = font.getBestCmap()
        ids = {c: font.getGlyphID(cmap[ord(c)]) for c in CHARS + SYMBOLS if ord(c) in cmap}
    dw = factory()
    regular = open_face(dw, root, None)
    count = 0
    try:
        for weight in [400, None] + ([350, 399, 401, 450, 550, 650, 750, 850, 150, 250] if args.reference else []):
            current = open_face(dw, root, weight)
            old = open_face(dw, args.reference, weight) if args.reference else None
            try:
                for char, gid in ids.items():
                    for size in range(9, 25):
                        actual = mask(dw, current, gid, size, "mono")
                        if weight in (400, None) and char in TARGETS:
                            check_shape(char, size, actual)
                            assert actual == mask(dw, regular, gid, size, "mono"), (char, size, weight)
                        if old:
                            if weight not in (400, None):
                                assert actual == mask(dw, old, gid, size, "mono"), (char, size, weight)
                            for mode in ("gray", "rgb"):
                                for phase in range(3):
                                    key = gid, size, mode, phase
                                    assert mask(dw, old, *key) == mask(dw, current, *key), (char, weight, key)
                                    count += 1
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
