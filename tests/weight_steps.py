"""Measure the change in DirectWrite coverage between adjacent variable weights."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

from fontTools.ttLib import TTFont

from instances import factory, instance
from monochrome import mask
from grid import CHARS, ROOT, SIZES, raster, release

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


def check_steps(dw, folder, slope, samples, step, failures):
    """Check consecutive samples of each glyph, at all six rendering positions."""
    path = folder / f"LumeoSansVariable-{slope}.ttf"
    with TTFont(path) as font:
        cmap = font.getBestCmap()
        ids = {chr(cp): font.getGlyphID(name) for cp, name in cmap.items()}
        for digit in "0123456789":
            ids[digit + ".tf"] = font.getGlyphID(cmap[ord(digit)] + ".tf")
    previous = {}
    count, peak = 0, 0
    for weight, cases in sorted(samples.items()):
        face = instance(dw, path, weight)
        try:
            for char, px in sorted(cases):
                for mode in ("gray", "rgb"):
                    for phase in range(3):
                        key = char, px, mode, phase
                        ink = sum(mask(dw, face, ids[char], px, mode, phase)[3])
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
        check_detail_steps(dw, args.fonts, failed)
    finally:
        release(dw)
    if failed:
        raise SystemExit("Weight regressions:\n" + "\n".join(failed))


if __name__ == "__main__":
    main()
