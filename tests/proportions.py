"""Track internal vertical proportions across sizes against the same face at 20 px."""
import argparse
import json
from math import sqrt
from pathlib import Path

import freetype as ft
from fontTools.ttLib import TTFont

from scaling import CORE, ROOT, VERSION, render
from masters import STYLES

CHECKED = "5689БЗRЯяBВ"
REFERENCE = 20
SIZES = range(9, 33)


def normalized(values):
    low, high = min(values), max(values)
    if high == low:
        raise ValueError("Collapsed outline")
    return [(value - low) / (high - low) for value in values]


def distance(a, b):
    return sqrt(sum((x - y) ** 2 for x, y in zip(a, b, strict=True)) / len(a))


def fitted(face, gid, px):
    face.set_pixel_sizes(0, px)
    face.load_glyph(gid, ft.FT_LOAD_NO_AUTOHINT | ft.FT_LOAD_PEDANTIC)
    return normalized([y for _, y in face.glyph.outline.points])


def audit(path, weight, label, report, reference):
    face = ft.Face(str(path))
    if weight:
        face.set_var_design_coords([weight])
    if reference:
        previous = ft.Face(str(reference / path.parent.name / path.name))
        if weight:
            previous.set_var_design_coords([weight])
        for f in (previous, face):
            f.set_pixel_sizes(0, REFERENCE)
        for char in CORE:
            if render(previous, char, "native") != render(face, char, "native"):
                report["errors"].append((label, char, "20 px reference changed"))
            report["matched"] += 1

    with TTFont(path) as font:
        cmap = font.getBestCmap()
        ids = {c: font.getGlyphID(cmap[ord(c)]) for c in CORE}
        for char in "5689":
            ids[char + ".tf"] = font.getGlyphID(cmap[ord(char)] + ".tf")

    for char, gid in ids.items():
        ref = fitted(face, gid, REFERENCE)
        face.load_glyph(gid, ft.FT_LOAD_NO_SCALE | ft.FT_LOAD_NO_HINTING)
        design = normalized([y for _, y in face.glyph.outline.points])
        base = distance(ref, design)
        for px in SIZES:
            if px == REFERENCE:
                continue
            positions = fitted(face, gid, px)
            deviation = distance(positions, ref)
            error = distance(positions, design)
            key = label, char, px
            report["samples"] += 1
            if char[0] in CHECKED and 14 <= px <= 19:
                report["protected"] += 1
                report["peak"] = max(report["peak"], (deviation, *key))
                report["design_peak"] = max(report["design_peak"], (error, *key))
                if deviation > .035:
                    report["errors"].append((*key, "20 px drift", deviation))
            # Strong hinting can make this intentional, e.g. to keep two dots
            # separate. Report the instance for optical review, never rewrite it.
            if deviation > .05 and error > base + .02:
                report["review"].append((*key, round(deviation, 5), round(error, 5)))
            if char in "56" and 14 <= px <= 19:
                # Top of lower bowl, excluding terminal, cap and upper stem.
                index = 27 if char == "6" else (28 if "Italic" in label else 30)
                delta = abs(positions[index] - ref[index])
                report["bowl_peak"] = max(report["bowl_peak"], (delta, *key))
                if delta > .03:
                    report["errors"].append((*key, "bowl height", delta))
                if label == "Regular" and px == 16:
                    report["regular"][char] = positions[index], ref[index]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--baseline", type=Path, help="Require matching 20 px masks in this prior fonts directory")
    parser.add_argument("--report", type=Path, default=ROOT / "build/proportions.json")
    args = parser.parse_args()
    if ".".join(map(str, ft.version())) != VERSION:
        raise RuntimeError("Run python tools/install_freetype.py first")
    report = dict(samples=0, protected=0, matched=0, peak=(0,), design_peak=(0,),
                  bowl_peak=(0,), regular={}, review=[], errors=[])
    for style in STYLES:
        audit(args.fonts / "static" / f"LumeoSans-{style}.ttf", 0, style, report, args.baseline)
    for slope in ("Regular", "Italic"):
        for weight in range(250, 900, 100):
            audit(args.fonts / "variable" / f"LumeoSansVariable-{slope}.ttf",
                  weight, slope + str(weight), report, args.baseline)
    args.report.parent.mkdir(exist_ok=True, parents=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False), encoding="utf8")
    print({k: len(v) if isinstance(v, list) else v for k, v in report.items()})
    if report["errors"]:
        raise SystemExit(str(report["errors"][:5]))


if __name__ == "__main__":
    main()
