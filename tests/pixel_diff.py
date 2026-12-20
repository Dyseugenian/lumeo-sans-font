"""Compare all glyphs and their actual positions on a DirectWrite pixel grid."""
from argparse import ArgumentParser
from pathlib import Path

from fontTools.ttLib import TTFont
from grid import ROOT, SIZES, STYLES, factory, face_for, raster, release


def compare(dw, old, new, by_name=False):
    with TTFont(old) as a, TTFont(new) as b:
        names = a.getGlyphOrder()[:]
        current_names = b.getGlyphOrder()
        if by_name:
            from export_glyphs import prune
            prune(a)
            if a.getGlyphOrder() != b.getGlyphOrder():
                raise ValueError(f"{old.name}: unexpected glyph removal or reorder")
        elif names != b.getGlyphOrder():
            raise ValueError(f"{old.name}: different glyph order")
    old_ids = {name: i for i, name in enumerate(names)}
    left, right = face_for(dw, old), face_for(dw, new)
    changes = []
    count = 0
    try:
        for index, name in enumerate(current_names):
            for size in SIZES:
                for phase in range(3):
                    args = (index, size, phase)
                    before = raster(dw, left, old_ids[name], size, phase)
                    after = raster(dw, right, *args)
                    count += 1
                    if before != after:
                        changes.append(f"{old.stem} {name} {size}px phase {phase}/3")
    finally:
        release(left)
        release(right)
    return count, changes


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--current", type=Path, default=ROOT / "fonts/static")
    parser.add_argument("--by-name", action="store_true", help="Allow removal of unreachable glyphs")
    args = parser.parse_args()
    dw = factory()
    total, changes = 0, []
    try:
        for style in STYLES:
            name = f"LumeoSans-{style}.ttf"
            if not (args.baseline / name).exists():
                print(name, "SKIP: not in the baseline")
                continue
            count, diff = compare(dw, args.baseline / name, args.current / name, args.by_name)
            print(name, count, "samples,", len(diff), "changes", flush=True)
            total += count
            changes.extend(diff)
    finally:
        release(dw)
    if not total:
        raise SystemExit("The baseline has no matching fonts")
    summary = f"{len(changes)} differences in {total} DirectWrite masks"
    report = ROOT / "build/pixel-diff.txt"
    report.parent.mkdir(exist_ok=True)
    report.write_text("\n".join([summary, *changes]) + "\n", encoding="utf8")
    print(summary)
    if changes:
        raise SystemExit(f"Review {report}")


if __name__ == "__main__":
    main()
