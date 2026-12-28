"""Small-size DirectWrite checks for the shared 192-character core."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
from itertools import groupby
import json
from pathlib import Path

from fontTools.ttLib import TTFont

import shape_analysis as analysis
from audit import holes
from core_warnings import GROUPS
from grid import ROOT, STYLES, face_for, release
from instances import factory, instance
from monochrome import components, mask

CORE = "".join(GROUPS.values())
DIVISION = ("divide", "divide.tf", "divide.case", "divide.case.tf")
EQUALS = ("equal", "equal.tf", "equal.case", "equal.case.tf", "equal.sups",
          "equal.subs", "equal.numr", "equal.dnom", "equal.circled", "equal.squared")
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


def diagnose(bitmap, target, mono=False):
    """Describe the half-coverage mask and test every distinct usable cutoff."""
    _, _, width, data = bitmap
    peak = max(data)
    rows = [data[i:i+width] for i in range(0, len(data), width)]

    def topology(cutoff):
        ink = {(i % width, i // width) for i, v in enumerate(data) if v >= cutoff}
        return holes(rows, cutoff), components(ink, True)

    holes_seen, pieces = topology(peak * 128 / 255)
    if (holes_seen, pieces) == target:
        return "threshold sensitive"
    if not mono:
        # A partition changes only when the cutoff passes an observed value.
        low, high = ((peak * level + 254) // 255 for level in (64, 192))
        cutoffs = {low} | {v + 1 for v in data if low <= v < high}
        if any(topology(cutoff) == target for cutoff in sorted(cutoffs)):
            return "threshold sensitive"
    if holes_seen != target[0]:
        return "missing opening" if holes_seen < target[0] else "extra opening"
    return "joined strokes" if pieces < target[1] else "split strokes"


def rgb_average(bitmap):
    """Collapse subpixel coverage for an independent diagnostic, before display gamma."""
    left, top, width, channels = bitmap
    gray = bytes((r+g+b+1)//3 for r, g, b in zip(channels[::3], channels[1::3], channels[2::3]))
    return left, top, width, gray


def scan(dw, face, font, label, full, report, failures, baseline, evidence=None):
    reference_ok = {}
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
                            # A gray success can hide a change at one RGB origin.
                            # Reuse the two masks, even when gray needs no review.
                            if full and mode == "rgb" and char in TARGETS:
                                target = TARGETS[char]
                                old = shape(rgb_average(before), target)
                                new = shape(rgb_average(bitmap), target)
                                if old != new:
                                    field = "resolved_rgb" if new else "new_rgb"
                                    report[field].append(tag)
                    if char in DIVISION and mode != "mono":
                        report["division"] += 1
                        if not bands(bitmap, mode):
                            failures.append(("merged division", tag))
                    key = "÷" if char == "divide" else char
                    if full and mode != "rgb" and key in TARGETS:
                        report["shape_samples"] += 1
                        if not shape(bitmap, TARGETS[key], mode == "mono"):
                            identity = (label, px, mode, phase, key)
                            report["review"].append(identity)
                            if evidence is not None:
                                if gid not in reference_ok:
                                    large = mask(dw, face, gid, 64, "gray", 0)
                                    reference_ok[gid] = shape(large, TARGETS[key])
                                reason = diagnose(bitmap, TARGETS[key], mode == "mono")
                                evidence[identity] = reason, reference_ok[gid], False
                    # Reuse the RGB mask already sampled after the gray pass.
                    if mode == "rgb" and evidence is not None:
                        identity = (label, px, "gray", phase, key)
                        if identity in evidence:
                            reason, ref_ok, _ = evidence[identity]
                            rgb_ok = diagnose(rgb_average(bitmap), TARGETS[key]) == "threshold sensitive"
                            evidence[identity] = reason, ref_ok, rgb_ok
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


def strongest_row(bitmap, mode):
    _, _, width, data = bitmap
    stride = width * (3 if mode == "rgb" else 1)
    return max(sum(data[i:i+stride]) for i in range(0, len(data), stride))


def check_equals(dw, face, font, label, failures):
    """Include contextual substitutions that the Unicode shape screen misses."""
    count = 0
    for name in EQUALS:
        gid = font.getGlyphID(name)
        for px in range(9, 26):
            bitmap = mask(dw, face, gid, px, "mono")
            if name in ("equal.circled", "equal.squared"):
                # The center column crosses the enclosure twice and both bars.
                _, _, width, data = bitmap
                ok = sum(ink for ink, _ in groupby(map(bool, data[width//2::width]))) == 4
            else:
                ok = shape(bitmap, (0, 2), True)
            if not ok:
                failures.append(("merged equals", label, px, name))
            count += 1
    return count


def check_details(dw, folder, failures):
    """Guard reviewed small contours, including fractional positions and midweights."""
    count = 0
    # A slanted end can close the gap for just one weight between samples.
    path = folder / "variable/LumeoSansVariable-Italic.ttf"
    with TTFont(path) as font:
        for weight in (329, 330, 331, 385, 641, 786):
            face = instance(dw, path, weight)
            try:
                count += check_equals(dw, face, font, f"Italic{weight}", failures)
            finally:
                release(face)
    for label, relative, axis in samples(True):
        weight = axis or STYLES[label]
        cases = [(9, "gray", "ё"), (9, "mono", "…"), (10, "mono", "Ё?"),
                 (11, "mono", "?"), (12, "mono", "Ё"), (16, "mono", "!Ё"),
                 (17, "mono", "!")]
        # Keep the section sign's central opening at all three origins.
        for mode in ("gray", "rgb"):
            cases.append((10, mode, "§"))
            if weight <= 600:
                cases.append((11, mode, "§"))
        if weight <= 350:
            cases.append((9, "mono", "й"))
        if "Italic" in label:
            if weight <= 200:
                cases.append((9, "mono", "ы"))
            if 300 <= weight <= 350:
                cases.append((10, "mono", "ы"))
            if weight <= 200 or weight >= 800:
                cases.append((11, "mono", "ы"))
            if weight in (100, 200, 400, 450, 500):
                cases.append((11, "mono", "“"))
            if weight == 900:
                cases.append((17, "mono", "”"))
            if weight <= 200:
                cases.extend(((10, "gray", "Юимфы"), (10, "mono", "Юимфы")))
            if weight <= 300:
                cases.append((10, "gray", "K4ЙЁ6MМЖ¥"))
            if weight <= 250:
                cases.extend(((14, "gray", "k"), (14, "mono", "g")))
            if weight >= 300:
                cases.append((10, "gray", "Ю"))
            if weight <= 650:
                cases.append((10, "gray", "Ы"))
            if 350 <= weight <= 550:
                cases.append((12, "gray", "ы"))
            cases.extend(((9, "mono", "¥₽"), (10, "mono", "¥"), (13, "mono", "ы")))
            if weight >= 500:
                cases.append((12, "mono", "₽"))
            if 400 <= weight <= 700:
                cases.append((14, "mono", "MМ"))
            if 250 <= weight <= 350:
                cases.append((15, "mono", "ИЙ1"))
            if weight >= 700:
                cases.append((13, "mono", "4"))
            if weight <= 200:
                cases.append((14, "gray", "§"))
            if weight == 250:
                cases.append((14, "gray", "¢"))
            if weight == 300:
                cases.extend(((13, "gray", "$"), (14, "gray", "$")))
            if weight == 750:
                cases.extend(((15, "gray", "g"), (15, "mono", "W")))
            if weight >= 850:
                cases.extend(((13, "mono", "&"), (15, "mono", "&")))
            if weight == 900:
                cases.extend(((13, "mono", "Qю"), (15, "mono", "Q")))
        else:
            if weight in (650, 700):
                cases.append((9, "mono", "ы"))
            if weight in (800, 850):
                cases.append((17, "mono", "ы"))
            if weight <= 250:
                cases.extend(((10, "mono", "ыЫ"), (13, "gray", "ы"), (14, "gray", "ы")))
            if weight <= 200:
                cases.extend(((11, "mono", "ы"), (16, "mono", "ы")))
            if weight >= 750:
                cases.append((10, "mono", "ё"))
            if 550 <= weight <= 700:
                cases.append((11, "mono", "”"))
            if weight <= 350:
                cases.append((10, "gray", "GЫ"))
            if 450 <= weight <= 550:
                cases.append((13, "mono", '"'))
            if weight in (450, 500):
                cases.append((14, "mono", "9"))
            if weight >= 750:
                cases.append((14, "mono", "aа"))
            if weight == 750:
                cases.append((15, "mono", "aа"))
            if weight >= 800:
                cases.append((15, "mono", "s"))
            if weight == 800:
                cases.append((15, "mono", "G"))
        if weight >= 750:
            cases.extend(((14, "mono", "€"), (15, "mono", "€")))
        path = folder / relative
        with TTFont(path) as font:
            face = instance(dw, path, axis) if axis else face_for(dw, path)
            try:
                cmap = font.getBestCmap()
                count += check_equals(dw, face, font, label, failures)
                # Text ÷ and − share a stroke. A minimum meant for the
                # numeric alternate must not double its weight in thin text.
                if weight <= 300:
                    for mode in ("gray", "rgb"):
                        for phase in range(3):
                            minus, bar = [
                                strongest_row(mask(dw, face, font.getGlyphID(name), 10, mode, phase), mode)
                                for name in ("minus", "divide")
                            ]
                            if 20 * abs(bar - minus) > minus:
                                failures.append(("text bar", label, mode, phase, minus, bar))
                for px, mode, chars in cases:
                    for char in chars:
                        gid = font.getGlyphID(cmap[ord(char)])
                        for phase in range(1 if mode == "mono" else 3):
                            bitmap = mask(dw, face, gid, px, mode, phase)
                            if mode == "rgb":
                                bitmap = rgb_average(bitmap)
                            count += 1
                            if char == "€" and mode == "mono":
                                # A tip attached only diagonally looks like a speck
                                # even when the main shape has no closed opening.
                                _, _, width, data = bitmap
                                ink = {(i % width, i // width) for i, v in enumerate(data) if v}
                                if any(not ink.intersection(((x-1, y), (x+1, y), (x, y-1), (x, y+1)))
                                       for x, y in ink):
                                    failures.append(("loose euro tip", label, px))
                            if not shape(bitmap, TARGETS[char], mode == "mono"):
                                failures.append(("detail", label, px, mode, phase, char))
            finally:
                release(face)
    return count


def check_operators(dw, face, ids, slope, weight, previous, report, failures, full):
    """Compare the same form, size, smoothing path and origin at adjacent weights."""
    for name, gid in ids.items():
        for mode in ("gray", "rgb"):
            for phase in range(3):
                for px in range(9, 19 if full else 10):
                    key = name, mode, phase, px
                    bitmap = mask(dw, face, gid, px, mode, phase)
                    ink = sum(bitmap[3])
                    if not ink or (name in DIVISION and not bands(bitmap, mode)):
                        failures.append(("operator shape", slope, weight, key))
                    # Nearly flat waves can have the correct total ink.
                    if (px == 9 and mode == "gray" and name.startswith("approxequal")
                            and weight in (200, 300)):
                        _, _, width, data = bitmap
                        rows = [max(data[i:i+width]) for i in range(0, len(data), width)]
                        if sum(v >= 32 for v in rows) < 4:
                            failures.append(("flat waves", slope, weight, key))
                    if key in previous:
                        old = previous[key]
                        delta = abs(ink - old)
                        stats = report["operators"]
                        stats["pairs"] += 1
                        if old and delta > stats["peak"] * old:
                            stats.update(peak=delta / old, at=(slope, weight, *key))
                        if px == 9:
                            nine = report["nine"]
                            nine["pairs"] += 1
                            if old and delta > nine["peak"] * old:
                                nine.update(peak=delta / old, at=(slope, weight, name, mode, phase))
                        # Keep the historical numeric diagnostic comparable.
                        if full and phase == 0 and name.endswith(".case") and old:
                            base = name.removesuffix(".case")
                            row = report["steps"].setdefault(base, dict(samples=0, over=0, peak=0))
                            row["samples"] += 1
                            row["over"] += int(20 * delta > old)
                            if delta > row["peak"] * old:
                                row.update(peak=delta / old, at=(slope, mode, px, weight))
                        if 20 * delta > old:
                            failures.append(("operator step", slope, weight, key, old, ink))
                    previous[key] = ink


def shape_changes(current, reference):
    """Compare identities so a newly closed counter cannot hide behind a fixed one."""
    known = set()
    modes = (("mono", 0), ("gray", 0), ("gray", 1), ("gray", 2))
    if set(reference) != {label for label, _, _ in samples(True)}:
        raise ValueError("Review the face list for the small-size reference")
    for label, sizes in reference.items():
        for px, groups in zip(range(9, 19), sizes, strict=True):
            for (mode, phase), chars in zip(modes, groups, strict=True):
                if set(chars) - set(CORE):
                    raise ValueError(f"Unknown reference characters at {label} {px}")
                known.update((label, px, mode, phase, char) for char in chars)
    found = set(map(tuple, current))
    return sorted(found - known), sorted(known - found)


def sweep(dw, folder, report, failures, full):
    report["nine"] = dict(pairs=0, peak=0)
    report["operators"] = dict(pairs=0, peak=0)
    for slope in ("Regular", "Italic"):
        path = folder / "variable" / f"LumeoSansVariable-{slope}.ttf"
        with TTFont(path) as font:
            cmap = font.getBestCmap()
            signs = {name: font.getGlyphID(name + ".case")
                     for name in ("divide", "approxequal", "lessequal", "greaterequal")}
            previous = {}
            division_before = {}
            operator_ids = {base + suffix: font.getGlyphID(base + suffix)
                        for base in signs for suffix in ("", ".tf", ".case", ".case.tf")}
            for weight in range(200, 901):
                face = instance(dw, path, weight)
                try:
                    for pair, px in (("ин", 9), ("ин", 11), ("Il", 10), ("Il", 18), ("()", 9), ("[]", 9)):
                        a, b = [silhouette(mask(dw, face, font.getGlyphID(cmap[ord(c)]), px, "mono"))
                                for c in pair]
                        report["pairs"] += 1
                        if a == b:
                            failures.append(("identical", slope, weight, px, pair))
                    check_operators(dw, face, operator_ids, slope, weight, previous, report, failures, full)
                    if weight in (649, 650):
                        # A master switch used to add 48% ink in a single step.
                        for mode in ("gray", "rgb"):
                            for phase in range(3):
                                ink = sum(mask(dw, face, signs["divide"], 10, mode, phase)[3])
                                key = mode, phase
                                if weight == 649:
                                    division_before[key] = ink
                                elif 20 * abs(ink - division_before[key]) > division_before[key]:
                                    failures.append(("division step", slope, mode, phase,
                                                     division_before[key], ink))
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
    parser.add_argument("--analyze", action="store_true", help="Quick local shape triage without weight sweeps")
    args = parser.parse_args()
    default = args.fonts.resolve() == ROOT / "fonts" and args.report.resolve() == ROOT / "build/legibility.json"
    if args.analyze:
        if not default or args.baseline or args.full:
            parser.error("--analyze uses the current fonts and its own report")
        args.full = True

    evidence = {} if args.full and default else None
    controls = {}
    if evidence is not None:
        sources = [args.fonts / path for _, path, _ in samples(True)]
        sources += [ROOT / "tests" / name for name in (
            "legibility.py", "shape_analysis.py", "shape-reference.json", "core_warnings.py",
            "recovered-details.json",
            "grid.py", "audit.py", "instances.py", "monochrome.py")]
        sources += [ROOT / "tools/masters.py"]
        key = analysis.fingerprint(sources)
        protected = analysis.protected()
        if args.analyze:
            cached = analysis.cached(key, protected)
            if cached:
                print("Cached.", analysis.summary(cached))
                return int(bool(cached["failures"]))
    dw = factory()
    failures = []
    changed = {mode: Counter() for mode in ("gray", "rgb", "mono")}
    report = dict(samples=0, pairs=0, division=0, terminals=0, shape_samples=0,
                  review=[], failures=failures, changed=changed, steps={})
    if args.full and args.baseline:
        report.update(new_rgb=[], resolved_rgb=[])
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
                scan(dw, face, font, label, args.full, report, failures, baseline, evidence)
                if evidence is not None:
                    # Only corroborated cases need the same-grid experiment.
                    for char, style, px, _ in analysis.complete_cases(evidence):
                        if style != label:
                            continue
                        gid = font.getGlyphID(font.getBestCmap()[ord(char)])
                        large = mask(dw, face, gid, px * 12, "gray")
                        for phase in range(3):
                            small = analysis.reduce_mask(large, phase)
                            controls[label, px, "gray", phase, char] = (
                                diagnose(small, TARGETS[char]) == "threshold sensitive")
        if not args.analyze:
            report["details"] = check_details(dw, args.fonts, failures)
            sweep(dw, args.fonts, report, failures, args.full)
        if args.full:
            reference = json.loads((ROOT / "tests/shape-reference.json").read_text("utf8"))
            added, resolved = shape_changes(report["review"], reference)
            report.update(new_shapes=added, resolved_shapes=resolved)
            failures.extend(("new shape", *tag) for tag in added)
            if evidence is not None:
                if len(evidence) != len(report["review"]) or analysis.fingerprint(sources) != key:
                    raise ValueError("Incomplete shape evidence or inputs changed during the scan")
                returned = sorted((set(evidence) & protected) - set(added))
                report["returned_shapes"] = returned
                failures.extend(("returned shape", *tag) for tag in returned)
                faces = {label: ("italic" if "Italic" in label else "upright",
                                 weight or max(STYLES[label], 200))
                         for label, _, weight in samples(True)}
                result = analysis.rank(evidence, faces, added, returned, controls)
                result.update(fingerprint=key, new=added, returned=returned,
                              resolved=resolved, failures=failures, protected=sorted(protected))
                analysis.publish(result)
                print(analysis.summary(result))
                if args.analyze:
                    return int(bool(failures))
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
    raise SystemExit(main())
