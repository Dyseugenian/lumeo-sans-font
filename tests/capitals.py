"""Check that every encoded capital shares the height of H or O."""
from argparse import ArgumentParser
from collections import Counter
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys

import freetype as ft
from fontTools.ttLib import TTFont

from audit import ROOT, STYLES

sys.path.insert(0, str(ROOT / "tools"))
from consistency import other_capitals

LIMIT = 32  # Half a pixel in 26.6 units
# The separate hook can cross the cap height at one weight. Judge the bowl.
HOOKED = {"uni0187", "uni0193", "uni0193.1"}


def crests(ys, ends):
    """Points with no higher neighbour on their own contour."""
    result, start = set(), 0
    for end in ends:
        ring = range(start, end + 1)
        for i in ring:
            before = ring[-1] if i == start else i - 1
            after = start if i == end else i + 1
            if ys[i] >= ys[before] and ys[i] >= ys[after]:
                result.add(i)
        start = end + 1
    return result


def outline(face, gid):
    face.load_glyph(gid, ft.FT_LOAD_NO_AUTOHINT | ft.FT_LOAD_PEDANTIC)
    return [y for _, y in face.glyph.outline.points]


def scan(job):
    path, weights, label = job
    failures, counts = [], Counter()
    font = TTFont(path)
    cmap = font.getBestCmap()
    chars = {name: chr(code) for code, name in cmap.items()}
    names = list(other_capitals(font))
    face = ft.Face(str(path))
    for weight in weights:
        if weight:
            face.set_var_design_coords([weight])
        # Classify each top on the unhinted outline of this exact weight.
        def design(name):
            face.load_glyph(font.getGlyphID(name), ft.FT_LOAD_NO_SCALE)
            return [y for _, y in face.glyph.outline.points]
        tops = {}
        for kind, name in (("flat", cmap[ord("H")]), ("round", cmap[ord("O")])):
            ys = design(name)
            tops[kind] = name, max(ys), ys.index(max(ys))
        cases = []
        for name in names:
            ys = design(name)
            top = crests(ys, face.glyph.outline.contours)
            flat = [i for i, y in enumerate(ys) if i in top and abs(y - tops["flat"][1]) <= 1]
            curved = [i for i, y in enumerate(ys) if i in top and abs(y - tops["round"][1]) <= 2]
            if len(flat) >= 2:
                cases.append((name, "flat", flat))
            elif curved:
                cases.append((name, "round", curved))
            else:
                counts["no shared top"] += 1
        for px in range(9, 33):
            face.set_pixel_sizes(0, px)
            want = {kind: outline(face, font.getGlyphID(name))[i]
                    for kind, (name, _, i) in tops.items()}
            for name, kind, points in cases:
                ys = outline(face, font.getGlyphID(name))
                pick = min if name in HOOKED else max
                error = pick((ys[i] - want[kind] for i in points), key=abs)
                counts[kind] += 1
                if abs(error) > LIMIT:
                    failures.append([label + (str(weight) if weight else ""), px,
                                     chars.get(name, name), name, kind, error / 64])
    return failures, counts


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--report", type=Path, default=ROOT / "build/capitals.json")
    args = parser.parse_args()
    jobs = [(args.fonts / "static" / f"LumeoSans-{style}.ttf", [None], style) for style in STYLES]
    jobs += [(args.fonts / "variable" / f"LumeoSansVariable-{slope}.ttf", weights, slope)
             for slope in ("Regular", "Italic")
             for weights in (range(100, 400, 50), range(400, 700, 50), range(700, 901, 50))]
    counts, failures = Counter(), []
    with Pool(min(6, os.cpu_count() or 1)) as pool:
        for found, count in pool.map(scan, jobs, 1):
            failures += found
            counts += count
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(dict(counts=counts, failures=failures),
                                      indent=2, ensure_ascii=False), encoding="utf8")
    print(dict(counts), "failures", len(failures), "by size",
          dict(sorted(Counter(item[1] for item in failures).items())))
    if failures:
        raise SystemExit(str(failures[:5]))


if __name__ == "__main__":
    main()
