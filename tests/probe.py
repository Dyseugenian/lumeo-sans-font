"""Inspect shaped glyphs in the current variable font, optionally against a Git revision."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import uharfbuzz as hb

from grid import ROOT, raster, release
from instances import factory, instance


def inspect(dw, path, args):
    font = hb.Font(hb.Face(path.read_bytes()))
    font.set_variations({"wght": args.weight})
    buf = hb.Buffer()
    buf.add_str(args.text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {feature: True for feature in args.feature})
    face = instance(dw, path, args.weight)
    try:
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            gid = info.codepoint
            if not gid:
                raise ValueError(f"Missing glyph at cluster {info.cluster}")
            x, y, stride, mask = raster(dw, face, gid, args.px, args.phase)
            height = len(mask) // stride if stride else 0
            yield (font.get_glyph_name(gid), pos.x_advance, x, -y, stride // 3, height,
                   -y - height / 2, sum(mask) / 765)
    finally:
        release(face)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text")
    parser.add_argument("--weight", type=int, default=400)
    parser.add_argument("--px", type=int, default=22)
    parser.add_argument("--italic", action="store_true")
    parser.add_argument("--phase", type=int, choices=range(3), default=0)
    parser.add_argument("--feature", action="append", default=[], help="enable an OpenType tag, e.g. tnum")
    parser.add_argument("--base", help="compare against a local commit, e.g. HEAD or HEAD~1")
    args = parser.parse_args(argv)
    if not 100 <= args.weight <= 900 or not 1 <= args.px <= 512 or not args.text:
        parser.error("Use nonempty text, weight 100-900 and size 1-512")
    slope = "Italic" if args.italic else "Regular"
    rel = Path(f"fonts/variable/LumeoSansVariable-{slope}.ttf")
    dw = factory()
    try:
        current = list(inspect(dw, ROOT / rel, args))
        print(f"{slope} {args.weight} {args.px}px phase {args.phase}/3 | glyph advance(units) left top width height center ink(px)")
        if args.base:
            rev = subprocess.check_output(
                ["git", "rev-parse", "--verify", "--end-of-options", args.base + "^{commit}"],
                cwd=ROOT, text=True).strip()
            (ROOT / "build").mkdir(exist_ok=True)
            with TemporaryDirectory(dir=ROOT / "build") as folder:
                old = Path(folder) / rel.name
                old.write_bytes(subprocess.check_output(["git", "show", f"{rev}:{rel.as_posix()}"], cwd=ROOT))
                prior = list(inspect(dw, old, args))
            if len(prior) != len(current):
                raise SystemExit(f"Shaping changed from {len(prior)} to {len(current)} glyphs")
        else:
            prior = [None] * len(current)
        for before, after in dict.fromkeys(zip(prior, current)):
            if before == after:
                continue
            for label, row in (("old", before), ("now", after)):
                if row:
                    print(label, *row[:-1], f"{row[-1]:.2f}")
        if current == prior:
            print("No changes in the measured values")
    finally:
        release(dw)


if __name__ == "__main__":
    main()
