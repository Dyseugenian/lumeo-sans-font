"""Check small digit spacing, the two widths of 1 and italic tabular 4."""
import ctypes as C
from math import ceil, floor

import uharfbuzz as hb

from contexts import shape
from grid import PTR, ROOT, Run, release
from instances import factory, instance
from legibility import rgb_average, shape as connected, silhouette
from monochrome import components, mask, run_mask


def check_one(dw, face, font, slope, weight):
    digits = [shape(font, "1", {"tnum": tab})[0][0] for tab in (False, True)]
    assert digits[0] != digits[1]
    for px in range(9, 19):
        letters = [silhouette(mask(dw, face, font.get_nominal_glyph(ord(c)), px, "mono"))
                   for c in "Il"]
        for gid in digits:
            for mode in ("mono", "gray", "rgb"):
                for phase in range(1 if mode == "mono" else 3):
                    bitmap = mask(dw, face, gid, px, mode, phase)
                    tag = slope, weight, px, font.get_glyph_name(gid), mode, phase
                    if mode == "mono":
                        assert silhouette(bitmap) not in letters, ("ambiguous 1", tag)
                    elif mode == "rgb":
                        bitmap = rgb_average(bitmap)
                    assert connected(bitmap, (0, 1), mode == "mono"), ("broken or closed 1", tag)


def check_pair(dw, face, font, text, tabular, italic, weight):
    pair = shape(font, text, {"tnum": tabular})
    assert len(pair) == 2 and all(gid and not (x or y) for gid, _, _, x, y in pair)
    ids = (C.c_uint16 * 2)(*(g[0] for g in pair))
    advances = (C.c_float * 2)(*(g[2] * 9 / font.face.upem for g in pair))
    run = Run(face, 9, 2, ids, C.cast(advances, PTR))
    for mode, channels in (("gray", 1), ("rgb", 3)):
        for phase in range(3):
            left, top, width, data = run_mask(dw, run, mode, phase)
            tag = text, tabular, italic, weight, mode, phase
            assert top == -6 and len(data) == 6 * width * channels, tag
            # Follow the boundary between the two advances, allowing for
            # italic slant. Test complete rows, including both feet and caps.
            for row in range(6):
                center = advances[0] + phase / 3 - left - .5
                if italic:
                    center += .18 * (2.5 - row)
                start, end = ceil(center - 1.25), floor(center + 1.25)
                assert 0 <= start <= end < width, tag
                offsets = ((row * width + x) * channels for x in range(start, end + 1))
                gap = min(sum(data[i:i+channels]) for i in offsets)
                # A dark bridge across the entire gap hides separation.
                # Keep a lighter gap for the reported pair at the baseline.
                limit = 128 if text == "12" and row == 5 else 150
                assert gap < channels * limit, (tag, row, gap / channels)
            if text == "12" and not tabular and weight == 400:
                _, _, w, ink = mask(dw, face, ids[0], 9, mode, phase)
                foot = sum(ink[-w * channels:]) / (255 * channels)
                assert 1.5 < foot < 2.8, (tag, foot)


def check_italic_four(dw, face, font, weight):
    # A raised left corner can bridge the previous digit even when each
    # glyph is clear on its own. Check both strokes at 160/255 coverage.
    for text in ("04", "44", "64", "84", "94"):
        pair = shape(font, text, {"tnum": True})
        assert len(pair) == 2 and pair[0][2] == pair[1][2], (weight, text)
        ids = (C.c_uint16 * 2)(*(g[0] for g in pair))
        for px in range(16, 33):
            advances = (C.c_float * 2)(*(g[2] * px / font.face.upem for g in pair))
            run = Run(face, px, 2, ids, C.cast(advances, PTR))
            for mode in ("gray", "rgb"):
                for phase in range(3):
                    image = run_mask(dw, run, mode, phase)
                    _, _, width, data = rgb_average(image) if mode == "rgb" else image
                    ink = {(i % width, i // width) for i, v in enumerate(data) if v >= 160}
                    assert components(ink, True) == 2, (weight, text, px, mode, phase)


def main():
    dw = factory()
    count = 0
    try:
        for slope in ("Regular", "Italic"):
            path = ROOT / "fonts/variable" / f"LumeoSansVariable-{slope}.ttf"
            font = hb.Font(hb.Face(path.read_bytes()))
            for weight in sorted(set(range(100, 901, 50)) | {649, 675, 699, 701}):
                font.set_variations({"wght": weight})
                face = instance(dw, path, weight)
                try:
                    check_one(dw, face, font, slope, weight)
                    if slope == "Italic" and weight >= 800:
                        check_italic_four(dw, face, font, weight)
                    for tabular in (False, True):
                        for n in range(100):
                            check_pair(dw, face, font, f"{n:02}", tabular, slope == "Italic", weight)
                            count += 6
                finally:
                    release(face)
    finally:
        release(dw)
    print(f"{count:,} DirectWrite digit pairs passed at 9 px")


if __name__ == "__main__":
    main()
