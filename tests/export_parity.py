"""Verify a glyph cleanup against the original files using names, not glyph IDs."""
from argparse import ArgumentParser
from pathlib import Path
from fontTools.ttLib import TTFont
from grid import ROOT


def compare(old, new):
    with TTFont(old) as a, TTFont(new) as b:
        assert a.getBestCmap() == b.getBestCmap(), old
        for table in ("cvt ", "prep", "fpgm", "gasp", "avar", "cvar"):
            if table in a:
                assert a.reader[table] == b.reader[table], (old, table)
        for name in b.getGlyphOrder():
            key = old, name
            assert a["hmtx"][name] == b["hmtx"][name], key
            left, right = a["glyf"][name], b["glyf"][name]
            assert left.getCoordinates(a["glyf"]) == right.getCoordinates(b["glyf"]), key
            assert left.getComponentNames(a["glyf"]) == right.getComponentNames(b["glyf"]), key
            assert getattr(left, "program", None) == getattr(right, "program", None), key
            if "gvar" in a:
                assert a["gvar"].variations[name] == b["gvar"].variations[name], key
        from export_glyphs import prune
        prune(a)
        assert a.getGlyphOrder() == b.getGlyphOrder(), (old, "unexpected glyph removal")
        return len(b.getGlyphOrder())


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--current", type=Path, default=ROOT / "fonts")
    args = parser.parse_args()
    paths = sorted(args.current.glob("*/*.ttf"))
    assert len(paths) == 20
    count = sum(compare(args.baseline / p.relative_to(args.current), p) for p in paths)
    print(f"{count} matching glyphs, instructions, metrics and variation deltas")


if __name__ == "__main__":
    main()
