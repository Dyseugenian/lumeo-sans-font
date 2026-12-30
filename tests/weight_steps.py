"""Measure the change in DirectWrite coverage between adjacent variable weights."""
import argparse
from collections import Counter, defaultdict
import csv
import ctypes as C
import json
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from contexts import shape
from instances import factory, instance
from monochrome import mask, run_mask
from grid import CHARS, PTR, ROOT, Run, SIZES, raster, release

# One unit across the old program switches, plus both sides of each master.
SWITCHES = range(150, 900, 100)
EDGES = [w for master in range(100, 901, 100) for w in (master, master + 1) if 100 < w <= 900]
PROBES = [("в", 13), ("в", 11), ("Г", 17), ("N", 10), ("Э", 13), ("э", 22),
          ("ы", 14), ("I", 10), ("8", 15), ("З", 12), ("М", 16), ("H", 13),
          ("ы", 9), ("ф", 9)]


def measure(dw, path, steps, pairs):
    with TTFont(path) as font:
        cmap = font.getBestCmap()
        ids = {c: font.getGlyphID(cmap[ord(c)]) for c, _ in pairs}

    def coverage(weight):
        face = instance(dw, path, weight)
        try:
            return [sum(raster(dw, face, ids[c], size, 0)[3]) for c, size in pairs]
        finally:
            release(face)

    previous, right = None, None
    for weight in steps:
        left = right if previous == weight - 1 else coverage(weight - 1)
        right = coverage(weight)
        previous = weight
        for (char, size), a, b in zip(pairs, left, right):
            if not a or not b:
                raise ValueError(f"Blank {char} at {size}px near weight {weight}")
            yield weight, char, size, 100 * (b - a) / a


def check_steps(dw, folder, slope, samples, step, failures, *, stems=False):
    """Check consecutive samples of each glyph, at all six rendering positions."""
    path = folder / f"LumeoSansVariable-{slope}.ttf"
    with TTFont(path) as font:
        cmap = font.getBestCmap()
        ids = {chr(cp): font.getGlyphID(name) for cp, name in cmap.items()}
        for digit in "0123456789":
            ids[digit + ".tf"] = font.getGlyphID(cmap[ord(digit)] + ".tf")
    previous = {}
    centers = {}
    count, peak = 0, 0
    for weight, cases in sorted(samples.items()):
        face = instance(dw, path, weight)
        try:
            for char, px in sorted(cases):
                for mode in ("gray", "rgb"):
                    for phase in range(3):
                        key = char, px, mode, phase
                        left, _, width, data = mask(dw, face, ids[char], px, mode, phase)
                        ink = sum(data)
                        if stems and char in "ilЦ" and ink:
                            # Equal coverage can still hide a sideways jump.
                            stride = width * (3 if mode == "rgb" else 1)
                            moment = sum(x * sum(data[x::stride]) for x in range(stride))
                            center = left + moment * width / (stride * ink)
                            w0, x0 = centers.get(key, (None, None))
                            if w0 == weight - step and abs(center - x0) > .15:
                                failures.append(f"{slope} {key} {w0} to {weight}: "
                                                f"horizontal shift {center - x0:+.3f}px")
                            centers[key] = weight, center
                        old_weight, old = previous.get(key, (None, None))
                        if old_weight == weight - step:
                            count += 1
                            delta = abs(ink - old)
                            peak = max(peak, delta / max(1, old))
                            # Compare integers so exactly 5% passes even at rounding ties.
                            if not old or not ink or 20 * delta > old:
                                failures.append(f"{slope} {key} {old_weight} to {weight}: {old} to {ink}")
                        previous[key] = weight, ink
        finally:
            release(face)
    return count, peak


def check_fitted_ranges(dw, folder, failures):
    """Sweep each reviewed letter or figure from the start of its fitting range."""
    for slope in ("Regular", "Italic"):
        samples = defaultdict(set)
        ranges = [
            (("4", "4.tf"), 350, 900, range(16, 33)), (("9", "9.tf"), 200, 900, range(24, 33)),
            (("₽",), 600, 900, range(18, 33)), (("g",), 449, 900, range(16, 33)),
            (("б",), 200, 900, range(14, 22)), (("б",), 399, 900, range(22, 33)),
            (("Ф",), 499, 900, range(16, 33)),
            (("Q",), 449, 900, (*range(16, 33), 40)), (("¥",), 499, 900, range(16, 25)),
            (("Ц",), 290, 501, (18,)), (("в",), 200, 900, range(16, 33)),
        ]
        if slope == "Regular":
            ranges.extend([(("Щ",), 390, 601, (16,)), (("Ч",), 399, 601, (18,))])
        for names, first, last, sizes in ranges:
            cases = {(name, px) for name in names for px in sizes}
            for weight in range(first, last + 1):
                samples[weight].update(cases)
        count, peak = check_steps(dw, folder, slope, samples, 1, failures)
        print(f"{slope}: {count:,} letter and figure comparisons, peak change {peak:.3%}", flush=True)


def check_neighbors(dw, folder, failures):
    """Test both sides of each corrected span, including its return to zero."""
    profiles = json.loads((ROOT / "sources/hinting/letter-steps.json").read_text("utf8"))
    count = 0
    for slope in ("Regular", "Italic"):
        by_weight = defaultdict(set)
        quarters = defaultdict(set)
        for char, sizes in profiles[slope].items():
            for px, rows in sizes.items():
                if not rows or len(rows[-1]) != 1:
                    raise ValueError(f"Unterminated fit for {slope} {char} at {px} px")
                fractional = any(row[0] % 1 for row in rows)
                for (start, *moves), (end, *_) in zip(rows, rows[1:]):
                    if not moves:
                        continue
                    if fractional:
                        for tick in range(int(4*start)-1, int(4*end)+1):
                            quarters[tick / 4].add((char, int(px)))
                            if char.isdigit():
                                quarters[tick / 4].add((char + ".tf", int(px)))
                    else:
                        for weight in range(start-1, end+1):
                            by_weight[weight].add((char, int(px)))
        count += check_steps(dw, folder, slope, by_weight, 1, failures)[0]
        count += check_steps(dw, folder, slope, quarters, .25, failures)[0]
    print(f"{count} local grayscale and RGB step comparisons", flush=True)


def check_fractional_text(dw, folder, failures):
    """Test between whole-weight keys, even after a profile is removed or shortened."""
    windows = json.loads((ROOT / "tests/fractional-weights.json").read_text("utf8"))
    hints = ROOT / "sources/hinting"
    relative = json.loads((hints / "text-steps.json").read_text("utf8"))
    fits = json.loads((hints / "fractional-steps.json").read_text("utf8"))
    for slope, ranges in windows.items():
        intervals = set()
        for char, sizes in ranges.items():
            for px, spans in sizes.items():
                for low, high in spans:
                    intervals.add((char, int(px), low, high))
        for char, sizes in relative[slope].items():
            for px, rows in sizes.items():
                for (start, *moves), (end, *_) in zip(rows, rows[1:]):
                    if moves:
                        intervals.add((char, int(px), start - 1, end))
        for char, profile in fits[slope].items():
            for px, modes in profile.get("ramps", {}).items():
                for rows in modes.values():
                    for start, _, _, values in rows:
                        intervals.add((char, int(px), start - 1, start + len(values)))
            for px, modes in profile.get("switches", {}).items():
                for rows in modes.values():
                    for weight, *_ in rows:
                        intervals.add((char, int(px), weight - 1, weight))

        for denominator in (1, 4, 16):
            samples = defaultdict(set)
            for char, px, low, high in intervals:
                for tick in range(low * denominator, high * denominator + 1):
                    cases = samples[tick / denominator]
                    cases.add((char, px))
                    if char.isdigit():
                        cases.add((char + ".tf", px))
            step = 1 / denominator
            count, peak = check_steps(dw, folder, slope, samples, step, failures, stems=True)
            print(f"{slope}: {count:,} text comparisons at step {step}, peak {peak:.3%}", flush=True)


def reading_run(face, font, text, px, tabular):
    """Preserve fractional placement so simultaneous changes in neighbors add up."""
    line = shape(font, text, {"tnum": tabular})
    if not all(g[0] for g in line):
        raise ValueError(f"Missing character in {text}")
    n = len(line)
    scale = px / font.face.upem
    ids = (C.c_uint16 * n)(*(g[0] for g in line))
    advances = (C.c_float * n)(*(g[2] * scale for g in line))
    offsets = (C.c_float * (2 * n))(*(v * scale for g in line for v in g[3:]))
    return Run(face, px, n, ids, C.cast(advances, PTR), C.cast(offsets, PTR))


def check_one(rows, label, failures):
    """The angled top and foot must both project beyond a continuous stem."""
    stem = max(rows[len(rows) // 2:2 * len(rows) // 3], default=0)
    if not stem or not all(rows):
        failures.append(f"{label} broken stem")
    elif max(rows[:max(2, len(rows) // 3)]) <= stem:
        failures.append(f"{label} lost the top of 1")
    elif max(rows[-2:]) <= stem:
        failures.append(f"{label} lost the foot of 1")


def check_reading_steps(dw, folder, failures):
    """Check coverage and position at all three resolutions in a single pass."""
    windows = json.loads((ROOT / "tests/reading-weights.json").read_text("utf8"))
    profiles = json.loads((ROOT / "sources/hinting/reading-steps.json").read_text("utf8"))
    for slope in ("Regular", "Italic"):
        intervals = list(windows["both"]) + windows[slope]
        # Keep the measured failure windows even if a fit is later removed.
        # Include any new rows and the return to the original grid as well.
        for char, profile in profiles[slope].items():
            for size, modes in profile["ramps"].items():
                for mode, rows in modes.items():
                    for first, _, _, values in rows:
                        intervals.append((char, int(size), mode, first - 1, first + len(values)))

        path = folder / f"LumeoSansVariable-{slope}.ttf"
        samples = defaultdict(set)
        with TTFont(path) as font:
            cmap = font.getBestCmap()
            for char, px, mode, low, high in intervals:
                variants = (char, char + ".tf") if char in ("–.case", "—.case") else (char,)
                for key in variants:
                    gid = font.getGlyphID(cmap[ord(key[0])] + key[1:])
                    for tick in range(16 * low, 16 * high + 1):
                        samples[tick].add((key, gid, px, mode, False))
                        if key in ("1", "1.tf"):
                            # Repeated stems can change in sync with the separators.
                            for text in ("11:11", "1 111,11"):
                                samples[tick].add((text, None, px, mode, key == "1.tf"))

        font = hb.Font(hb.Face(path.read_bytes()))
        for text, px, mode, low, high in windows["lines"][slope]:
            for tick in range(16 * low, 16 * high + 1):
                samples[tick].add((text, None, px, mode, False))
                if ("–" in text or "$" in text) and any(c.isdigit() for c in text):
                    samples[tick].add((text, None, px, mode, True))

        prev = {}
        count, peak, motion = 0, 0, 0
        for tick, cases in sorted(samples.items()):
            face = instance(dw, path, tick / 16)
            try:
                for char, gid, px, mode, tabular in sorted(cases):
                    if gid is None:
                        font.set_variations({"wght": tick / 16})
                        line = reading_run(face, font, char, px, tabular)
                    for phase in range(3):
                        if gid is None:
                            left, top, width, data = run_mask(dw, line, mode, phase)
                        else:
                            left, top, width, data = mask(dw, face, gid, px, mode, phase)
                        key = char + (" [tnum]" if tabular else ""), px, mode, phase
                        ink = sum(data)
                        if not width or not ink:
                            failures.append(f"{slope} {key} blank at {tick/16}")
                            continue
                        channels = 3 if mode == "rgb" else 1
                        stride = width * channels
                        one = char in ("1", "1.tf")
                        center = ()
                        if char in ("i", "l", "$") or one:
                            # A thin stem can shift sideways without changing total ink.
                            moment = sum(x * sum(data[x::stride]) for x in range(stride))
                            center = (left + moment / (channels * ink),)
                            if char == "i" and all(
                                any(data[i:i + stride]) for i in range(stride, len(data) // 2, stride)
                            ):
                                failures.append(f"{slope} {key} lost dot gap at {tick/16}")
                        if char not in ("i", "l"):
                            rows = [sum(data[i:i + stride]) for i in range(0, len(data), stride)]
                            vertical = top + sum(y * value for y, value in enumerate(rows)) / ink
                            center += (vertical,)
                            if one:
                                check_one(rows, f"{slope} {key} at {tick/16}", failures)
                            if char == "$" and px == 10 and mode == "gray":
                                # The dollar stem extends above and below the S.
                                # A smooth coverage trace alone can hide a broken stem.
                                stem = max(min(data[x::stride]) for x in range(stride))
                                if top != -9 or len(rows) != 10 or stem < 64:
                                    failures.append(f"{slope} {key} weak dollar stem at {tick/16}")
                        if char.startswith(("–", "—")):
                            # Measure the interior independently of the two fitted ends.
                            inset = (2 if char.startswith("–") else 3) * channels
                            columns = [sum(sum(data[j::stride]) for j in range(x, x + channels))
                                       for x in range(inset, stride - inset, channels)]
                            if not columns or max(columns) - min(columns) > .30 * 255 * channels:
                                failures.append(f"{slope} {key} uneven bar at {tick/16}")
                        for step in (1, 4, 16):
                            if tick % step:
                                continue
                            last, old, position = prev.get((key, step), (None, None, None))
                            if last == tick - step:
                                count += 1
                                delta = abs(ink - old)
                                shift = max(abs(x - y) for x, y in zip(center, position, strict=True))
                                peak = max(peak, delta / old)
                                motion = max(motion, shift)
                                if 20 * delta > old or shift > .15:
                                    failures.append(f"{slope} {key} {last/16} to {tick/16}: "
                                                    f"ink {old} to {ink}, center shift {shift:.3f}px")
                            prev[key, step] = tick, ink, center
            finally:
                release(face)
        print(f"{slope}: {count:,} reading comparisons, peak {peak:.3%}, "
              f"center shift {motion:.3f}px", flush=True)


def check_detail_steps(dw, folder, failures):
    """Keep the regression windows independent of the current hint profiles."""
    recovered = json.loads((ROOT / "tests/recovered-details.json").read_text("utf8"))
    windows = json.loads((ROOT / "tests/quarter-weights.json").read_text("utf8"))
    cases = defaultdict(set)
    for label, sizes in recovered.items():
        slope = "Italic" if "Italic" in label else "Regular"
        for px, chars in sizes.items():
            cases[slope].update((char, int(px)) for char in chars)
    for slope in ("Regular", "Italic"):
        cases[slope].update({("§", 10), ("§", 11)})

    for step in (1, .25):
        total, peak = 0, 0
        for slope in ("Regular", "Italic"):
            if step == 1:
                # 100 through 200 share the same drawing. Include the transition out of 200.
                samples = dict.fromkeys(range(200, 901), cases[slope])
            else:
                samples = defaultdict(set)
                for char, sizes in windows[slope].items():
                    for px, centers in sizes.items():
                        key = char, int(px)
                        if key not in cases[slope]:
                            raise ValueError(f"Unknown detail {slope} {key}")
                        for center in centers:
                            for offset in range(-4, 5):
                                samples[center + offset / 4].add(key)
            count, highest = check_steps(dw, folder, slope, samples, step, failures)
            total += count
            peak = max(peak, highest)
        print(f"{total:,} detail comparisons at step {step}, peak change {peak:.3%}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts/variable")
    parser.add_argument("--report", type=Path, default=ROOT / "build/weight-steps.csv")
    args = parser.parse_args()
    args.report.parent.mkdir(exist_ok=True, parents=True)
    full = [(c, size) for c in CHARS + "%‰" for size in SIZES]
    checks = [("midpoints", SWITCHES, full), ("masters", EDGES, full),
              ("sweep", range(101, 901), PROBES)]
    dw = factory()
    failed = []
    try:
        with args.report.open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(["sample", "slope", "from", "to", "character", "px", "coverage_change_pct"])
            for label, steps, pairs in checks:
                jumps, drops = Counter(), 0
                for slope in ("Regular", "Italic"):
                    path = args.fonts / f"LumeoSansVariable-{slope}.ttf"
                    for w, c, px, change in measure(dw, path, steps, pairs):
                        if abs(change) > 5:
                            jumps[w] += 1
                            drops += change < 0
                            failed.append(f"{slope} {c} {px}px {w-1} to {w}: {change:+.2f}%")
                        writer.writerow([label, slope, w-1, w, c, px, round(change, 5)])
                print(f"{label}: {len(steps)*len(pairs)*2} pairs, {sum(jumps.values())} changes over 5%, "
                      f"including {drops} decreases", flush=True)
                if label == "midpoints":
                    print(dict(sorted(jumps.items())), flush=True)
        check_neighbors(dw, args.fonts, failed)
        check_fitted_ranges(dw, args.fonts, failed)
        check_fractional_text(dw, args.fonts, failed)
        check_reading_steps(dw, args.fonts, failed)
        check_detail_steps(dw, args.fonts, failed)
    finally:
        release(dw)
    if failed:
        raise SystemExit("Weight regressions:\n" + "\n".join(failed))


if __name__ == "__main__":
    main()
