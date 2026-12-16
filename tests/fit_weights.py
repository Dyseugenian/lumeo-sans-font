"""Choose one Y hint strategy per glyph, ppem and master interval in DirectWrite.

Run on Windows with NumPy. The output is a candidate for manual review.
No font or reference file is modified.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import numpy as np

from instances import factory, instance
from grid import SIZES, ROOT, raster, release
from fontTools.ttLib import TTFont
from weight_hints import TEXT, WEIGHTS


def scan(path, start):
    with TTFont(path) as font:
        ids = [font.getGlyphID(font.getBestCmap()[ord(c)]) for c in TEXT]
    samples = np.empty((101, len(ids), len(SIZES)), dtype=np.int32)
    dw = factory()
    try:
        for step in range(101):
            face = instance(dw, path, start + step)
            try:
                for i, glyph in enumerate(ids):
                    for j, px in enumerate(SIZES):
                        samples[step, i, j] = sum(raster(dw, face, glyph, px, 0)[3])
            finally:
                release(face)
    finally:
        release(dw)
    if samples.min() <= 0:
        raise ValueError(f"Empty glyph in {path}, {start}..{start+100}")
    return samples


def stats(samples):
    steps = np.diff(samples, axis=0) * 100.0 / samples[:-1]
    return (steps, (abs(steps) > 5).sum(0), (steps < -5).sum(0),
            abs(steps).max(0), np.sum(steps ** 2, axis=0))


def choose(original, blended):
    if not np.array_equal(original[[0, -1]], blended[[0, -1]]):
        raise ValueError("Named weight coverage changed")
    x, nx, dx, peak_x, energy_x = stats(original)
    y, ny, dy, peak_y, energy_y = stats(blended)
    # Prefer the original in a tie. Require lower RMS variation across all
    # 100 steps, no extra jumps or drops, and no extra jumps next to a master.
    def edges(steps):
        return (abs(steps[[0, -1]]) > 5).sum(0)
    return ((ny <= nx) & (dy <= dx) & (energy_y < energy_x) &
            (peak_y <= peak_x + 0.5) & (edges(y) <= edges(x)))


def fit(job):
    old, new, slope, weight = job
    name = f"LumeoSansVariable-{slope}.ttf"
    use = choose(scan(old / name, weight), scan(new / name, weight))
    return slope, weight, {c: [px for px, ok in zip(SIZES, row) if ok] for c, row in zip(TEXT, use)}


def serialize(result):
    # Keep one line per character for review in Git.
    import re
    data = json.dumps(result, ensure_ascii=False, indent=2)
    return re.sub(r"\[[\d,\s]+\]", lambda m: json.dumps(json.loads(m[0])), data) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("blended", type=Path)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    jobs = [(args.original, args.blended, slope, w)
            for slope in ("Regular", "Italic") for w in WEIGHTS[:-1]]
    result = {"Regular": {}, "Italic": {}}
    with ProcessPoolExecutor(args.jobs) as pool:
        for slope, weight, choices in pool.map(fit, jobs):
            result[slope][weight] = choices
            print(slope, weight, flush=True)
    dest = ROOT / "build/weight-sizes.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(serialize(result), encoding="utf8")


if __name__ == "__main__":
    main()
