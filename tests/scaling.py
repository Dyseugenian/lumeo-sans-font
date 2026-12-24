"""Cross-platform FreeType scale checks for the 192 core characters."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

import freetype as ft

from core_warnings import GROUPS
from audit import holes

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from install_freetype import VERSION
from masters import STYLES, slope

CORE = "".join(GROUPS.values())
PERCENT = (100, 110, 125, 150, 175, 200, 250, 300)
# Request 26.6 sizes. A native hinter can snap several requests to one ppem.
SIZES = sorted({px * 64 for px in range(8, 49)} |
               {round(css * percent * 64 / 100) for css in range(9, 17) for percent in PERCENT})
COUNTERS = "0OoОоВвB8Ыы"
SMOKE = {px * 64 for px in (*range(9, 19), 24, 32)}
MODES = {"native": ft.FT_LOAD_NO_AUTOHINT, "unhinted": ft.FT_LOAD_NO_HINTING,
         "light": ft.FT_LOAD_FORCE_AUTOHINT | ft.FT_LOAD_TARGET_LIGHT}


def render(face, char, mode):
    face.load_char(char, MODES[mode] | ft.FT_LOAD_RENDER | ft.FT_LOAD_PEDANTIC)
    glyph = face.glyph
    bitmap = glyph.bitmap
    data = bytes(bitmap.buffer)
    if not any(data) or bitmap.pitch != bitmap.width or bitmap.pixel_mode != ft.FT_PIXEL_MODE_GRAY:
        raise ValueError(f"Blank or invalid bitmap for {char} in {mode} at {face.size.y_ppem} ppem")
    return glyph.bitmap_left, glyph.bitmap_top, bitmap.width, data


def coverage_delta(a, b):
    """Absolute per-pixel change in baseline coordinates, relative to static ink."""
    def field(image):
        x, y, width, data = image
        return {(x + i % width, y - i // width): v for i, v in enumerate(data) if v}

    left, right = field(a), field(b)
    return sum(abs(left.get(p, 0) - right.get(p, 0)) for p in left.keys() | right.keys()) / sum(a[3])


def check_counters(bitmap, char, style, size, mode, report):
    # Require a recoverable opening, even when a thin stroke never becomes opaque.
    _, _, width, data = bitmap
    rows = [data[i:i+width] for i in range(0, len(data), width)]
    peak = max(data)
    expected = 2 if char in "ВвB8" else 1
    report["counters"] += 1
    if not any(holes(rows, peak * level / 255) == expected for level in (128, 96, 160, 64, 192)):
        raise ValueError(f"Counter structure changed for {style} {char} at {size / 64}px in {mode}")


def check(folder, style, report):
    static = ft.Face(str(folder / "static" / f"LumeoSans-{style}.ttf"))
    variable = ft.Face(str(folder / "variable" / f"LumeoSansVariable-{slope(style)}.ttf"))
    variable.set_var_design_coords([STYLES[style]])
    for face in (static, variable):
        for char in CORE:
            if not face.get_char_index(ord(char)):
                raise ValueError(f"Missing {char} in {style}")
    for size in SIZES:
        for face in (static, variable):
            face.set_char_size(0, size)
        for char in CORE:
            a = render(static, char, "native")
            b = render(variable, char, "native")
            report["pairs"] += 1
            if a != b:
                delta = coverage_delta(a, b)
                report["different"] += 1
                record = (delta, style, size / 64, char)
                report["worst"] = max(report["worst"], record)
                if delta > .05:
                    report["failures"].append(record)
            # Smoke-test alternate rasterizers independently. They need not
            # produce the same coverage as native TrueType instructions.
            if size in SMOKE:
                if char in COUNTERS:
                    for image in (a, b):
                        check_counters(image, char, style, size, "native", report)
                for mode in ("light", "unhinted"):
                    for face in (static, variable):
                        image = render(face, char, mode)
                        if char in COUNTERS:
                            check_counters(image, char, style, size, mode, report)
                        report[mode] += 1


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--report", type=Path, default=ROOT / "build/scaling.json")
    args = parser.parse_args()
    if ".".join(map(str, ft.version())) != VERSION:
        raise RuntimeError("Run python tools/install_freetype.py first")
    report = dict(pairs=0, different=0, light=0, unhinted=0, counters=0, worst=(0,), failures=[])
    for style in STYLES:
        check(args.fonts, style, report)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False), encoding="utf8")
    failures = report.pop("failures")
    print(len(SIZES), "size requests", report, flush=True)
    if failures:
        raise SystemExit(f"{len(failures)} mask deltas over 5%: {Counter(r[-1] for r in failures)}")


if __name__ == "__main__":
    main()
