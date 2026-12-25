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


def check_neighbors(dw, folder, failures):
    """Test both sides of each corrected span, including its return to zero."""
    profiles = json.loads((ROOT / "sources/hinting/letter-steps.json").read_text("utf8"))
    count = 0
    for slope in ("Regular", "Italic"):
        path = folder / f"LumeoSansVariable-{slope}.ttf"
        by_weight = defaultdict(set)
        for char, sizes in profiles[slope].items():
            for px, rows in sizes.items():
                if not rows or len(rows[-1]) != 1:
                    raise ValueError(f"Unterminated fit for {slope} {char} at {px} px")
                for (start, *moves), (end, *_) in zip(rows, rows[1:]):
                    if moves:
                        for weight in range(start-1, end+1):
                            by_weight[weight].add((char, int(px)))
        with TTFont(path) as font:
            cmap = font.getBestCmap()
            previous = {}
            for weight, cases in sorted(by_weight.items()):
                face = instance(dw, path, weight)
                try:
                    for char, px in sorted(cases):
                        gid = font.getGlyphID(cmap[ord(char)])
                        for mode in ("gray", "rgb"):
                            for phase in range(3):
                                key = char, px, mode, phase
                                ink = sum(mask(dw, face, gid, px, mode, phase)[3])
                                old_weight, old = previous.get(key, (None, None))
                                if old_weight == weight - 1:
                                    count += 1
                                    if not ink or 20 * abs(ink - old) > old:
                                        failures.append(f"{slope} {key} {weight-1} to {weight}: {old} to {ink}")
                                previous[key] = weight, ink
                finally:
                    release(face)
    print(f"{count} local grayscale and RGB step comparisons", flush=True)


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
    finally:
        release(dw)
    if failed:
        raise SystemExit("Weight regressions:\n" + "\n".join(failed))


if __name__ == "__main__":
    main()
