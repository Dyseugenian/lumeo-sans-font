"""Reindex a historical comparison family after unused glyph removal."""
from argparse import ArgumentParser
from pathlib import Path

from fontTools.ttLib import TTFont

from grid import ROOT
from export_glyphs import prune


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not args.output.resolve().is_relative_to((ROOT / "build").resolve()):
        parser.error("Write reference copies under build/")
    for path in args.source.glob("*/*.ttf"):
        target = args.output / path.relative_to(args.source)
        if target.resolve() == path.resolve():
            parser.error("Use a separate output directory")
        target.parent.mkdir(parents=True, exist_ok=True)
        with TTFont(path, recalcTimestamp=False, lazy=False) as font:
            prune(font)
            font.save(target)


if __name__ == "__main__":
    main()
