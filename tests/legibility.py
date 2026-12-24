"""Small-size DirectWrite checks for the shared 192-character core."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
from itertools import groupby
import json
from pathlib import Path

from fontTools.ttLib import TTFont

from audit import holes
from core_warnings import GROUPS
from grid import ROOT, STYLES, face_for, release
from instances import factory, instance
from monochrome import components, mask

CORE = "".join(GROUPS.values())
DIVISION = ("divide", "divide.tf", "divide.case", "divide.case.tf")
# Intentional cross-script lookalikes are outside this test.
PAIRS = ("ин", "йи", "ЕЁ", "её", "ьъ", "шщ", "З3", "В8", "б6", "Il", "1I",
         "1l", "0O", "68", "89", "()", "[]", "=≠", "±+", "÷−")
# Absolute thresholds for separation, relative levels for contour diagnostics.
LEVELS = (32, 48, 64, 80, 96, 112, 128)
SHAPES = {
    (1, 1): "abdegopqADOPQRАБДОРЪЬЮЯабдеоръьюя0469#@₽¢°§",
    (0, 2): 'ijЙй!":;=?±≈≤≥™«»“”',
    (2, 1): "BВФвф8$&", (0, 3): "Ё÷…", (1, 2): "Ыы©", (1, 3): "ё№",
    (2, 3): "%", (3, 4): "‰", (2, 2): "®",
}
TARGETS = dict.fromkeys(CORE, (0, 1))
for topology, characters in SHAPES.items():
    TARGETS.update(dict.fromkeys(characters, topology))


def silhouette(bitmap):
    """Drop empty margins and bearings but preserve the baseline."""
    _, top, width, data = bitmap
    start = data.index(255) // width
    end = (len(data) - 1 - data[::-1].index(255)) // width + 1
    columns = {i % width for i, value in enumerate(data) if value}
    left, right = min(columns), max(columns) + 1
    return top + start, tuple(data[y*width+left:y*width+right] for y in range(start, end))


def bands(bitmap, mode):
    """At least one coverage level must resolve both dots and the center bar."""
    _, _, width, data = bitmap
    stride = width * (3 if mode == "rgb" else 1)
    peaks = [max(data[i:i+stride]) for i in range(0, len(data), stride)]
    return any(sum(v for v, _ in groupby(p >= level for p in peaks)) == 3 for level in LEVELS)


def shape(bitmap, expected, mono=False):
    """Screen potential closures or breaks, without treating them as reader scores."""
    _, _, w, data = bitmap
    rows = [data[i:i+w] for i in range(0, len(data), w)]
    peak = max(data)
    for level in ((128,) if mono else (128, 96, 160, 64, 192)):
        cutoff = level * peak / 255
        if holes(rows, cutoff) != expected[0]:
            continue
        ink = {(i % w, i // w) for i, v in enumerate(data) if v >= cutoff}
        if components(ink, True) == expected[1]:
            return True
    return False


def scan(dw, face, font, label, full, report, failures, baseline):
    cmap = font.getBestCmap()
    ids = {ch: font.getGlyphID(cmap[ord(ch)]) for ch in CORE}
    assert len(ids) == 192 and all(ids.values())
    if ids.pop("÷") != font.getGlyphID("divide"):
        raise ValueError("Review the division sign mapping")
    ids.update({name: font.getGlyphID(name) for name in DIVISION})
    for px in range(9, 19):
        for mode in ("mono", "gray", "rgb"):
            for phase in range(3 if full and mode != "mono" else 1):
                images = {}
                for char, gid in ids.items():
                    bitmap = mask(dw, face, gid, px, mode, phase)
                    tag = label, px, mode, phase, char
                    report["samples"] += 1
                    if not any(bitmap[3]):
                        raise AssertionError(("blank", tag))
                    images[char] = bitmap
                    if baseline is not None:
                        before = mask(dw, baseline, gid, px, mode, phase)
                        if before != bitmap:
                            report["changed"][mode][char] += 1
                    if char in DIVISION and mode != "mono":
                        report["division"] += 1
                        if not bands(bitmap, mode):
                            failures.append(("merged division", tag))
                    key = "÷" if char == "divide" else char
                    if full and mode != "rgb" and key in TARGETS:
                        report["shape_samples"] += 1
                        if not shape(bitmap, TARGETS[key], mode == "mono"):
                            report["review"].append((label, px, mode, phase, key))
                if mode == "mono":
                    images["÷"] = images["divide"]
                    for a, b in PAIRS:
                        report["pairs"] += 1
                        if silhouette(images[a]) == silhouette(images[b]):
                            failures.append(("identical", label, px, a+b))
                    if label == "Regular":
                        for char in "369“”%‰÷≈≤≥":
                            target = TARGETS[char]
                            # The slash can touch the middle ring at 9 px.
                            if char == "‰" and px == 9 and shape(images[char], (3, 3), True):
                                continue
                            if not shape(images[char], target, True):
                                failures.append(("mono shape", label, px, char))


def measure_steps(dw, face, signs, slope, weight, previous, stats):
    """Advisory phase-zero numeric forms, distinct from the + and ≠ gate."""
    for name, gid in signs.items():
        row = stats.setdefault(name, dict(samples=0, over=0, peak=0))
        for mode in ("gray", "rgb"):
            for px in range(9, 19):
                key = name, mode, px
                ink = sum(mask(dw, face, gid, px, mode)[3])
                if not ink:
                    raise AssertionError(("empty operator", slope, weight, key))
                if key in previous:
                    old = previous[key]
                    delta = abs(ink - old)
                    row["samples"] += 1
                    row["over"] += int(20 * delta > old)
                    if delta / old > row["peak"]:
                        row.update(peak=delta / old, at=(slope, mode, px, weight))
                previous[key] = ink


def sweep(dw, folder, report, failures, full):
    for slope in ("Regular", "Italic"):
        path = folder / "variable" / f"LumeoSansVariable-{slope}.ttf"
        with TTFont(path) as font:
            cmap = font.getBestCmap()
            signs = {name: font.getGlyphID(name + ".case")
                     for name in ("divide", "approxequal", "lessequal", "greaterequal")}
            previous = {}
            for weight in range(200, 901):
                face = instance(dw, path, weight)
                try:
                    for pair, px in (("ин", 9), ("ин", 11), ("Il", 10), ("Il", 18), ("()", 9), ("[]", 9)):
                        a, b = [silhouette(mask(dw, face, font.getGlyphID(cmap[ord(c)]), px, "mono"))
                                for c in pair]
                        report["pairs"] += 1
                        if a == b:
                            failures.append(("identical", slope, weight, px, pair))
                    if full:
                        measure_steps(dw, face, signs, slope, weight, previous, report["steps"])
                    if weight >= 800:
                        for name in ("six", "nine", "six.tf", "nine.tf"):
                            b = mask(dw, face, font.getGlyphID(name), 9, "mono")
                            report["terminals"] += 1
                            if not shape(b, (1, 1), True):
                                failures.append(("heavy digit", slope, weight, name))
                finally:
                    release(face)


def samples(full):
    for style in STYLES:
        yield style, f"static/LumeoSans-{style}.ttf", None
    if full:
        for slope in ("Regular", "Italic"):
            for weight in range(250, 900, 100):
                yield f"{slope}{weight}", f"variable/LumeoSansVariable-{slope}.ttf", weight


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--baseline", type=Path, help="Compare masks and origins with a previous fonts directory")
    parser.add_argument("--full", action="store_true", help="Include phases, midweights and shape diagnostics")
    parser.add_argument("--report", type=Path, default=ROOT / "build/legibility.json")
    args = parser.parse_args()
    dw = factory()
    failures = []
    changed = {mode: Counter() for mode in ("gray", "rgb", "mono")}
    report = dict(samples=0, pairs=0, division=0, terminals=0, shape_samples=0,
                  review=[], failures=failures, changed=changed, steps={})
    try:
        for label, relative, weight in samples(args.full):
            with ExitStack() as stack:
                def open_face(root):
                    path = root / relative
                    font = stack.enter_context(TTFont(path))
                    face = face_for(dw, path) if weight is None else instance(dw, path, weight)
                    stack.callback(release, face)
                    return font, face

                font, face = open_face(args.fonts)
                baseline = None
                if args.baseline:
                    old, baseline = open_face(args.baseline)
                    if old.getGlyphOrder() != font.getGlyphOrder() or old.getBestCmap() != font.getBestCmap():
                        raise ValueError(f"Cannot compare different glyph orders or coverage for {label}")
                scan(dw, face, font, label, args.full, report, failures, baseline)
        sweep(dw, args.fonts, report, failures, args.full)
    finally:
        release(dw)
    args.report.parent.mkdir(exist_ok=True, parents=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False), encoding="utf8")
    print({key: len(value) if isinstance(value, list) else value
           for key, value in report.items() if key not in ("steps", "changed")})
    print("Details:", args.report)
    if failures:
        raise SystemExit(f"{Counter(e[0] for e in failures)} {failures[:5]}")


if __name__ == "__main__":
    main()
