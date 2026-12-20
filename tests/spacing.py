"""Verify original outlines and consistent spacing classes across the family."""
from argparse import ArgumentParser
from pathlib import Path

from fontTools.ttLib import TTFont
import uharfbuzz as hb

from grid import CHARS, ROOT, STYLES


def check(original, previous, current):
    with TTFont(original) as a, TTFont(previous) as b, TTFont(current) as c:
        for table in ("cmap", "glyf", "fpgm", "prep", "cvt ", "GPOS", "GSUB"):
            assert a.reader[table] == c.reader[table], (current, table)
        cmap = a.getBestCmap()

        def delta(glyph):
            return a["hmtx"][glyph][0] - c["hmtx"][glyph][0]

        for code, name in cmap.items():
            if name.endswith(".ss07") and name[:-5] in a["hmtx"].metrics:
                assert delta(name) == delta(name[:-5]), (current, name)
                continue
            if chr(code).isalpha():
                continue
            expected = b if code in (32, 160) else a
            assert expected["hmtx"][name] == c["hmtx"][name], (current, code)
        for name in a.getGlyphOrder():
            assert a["hmtx"][name][1] == c["hmtx"][name][1], (current, name)
        # Audit the effective reductions independently of the build function.
        original_width = {chr(cp): a["hmtx"][name][0] for cp, name in cmap.items()}
        for pair in "AА BВ CС EЕ HН KК MМ OО PР TТ XХ aа cс eе oо pр xх yу".split():
            for letter in pair:
                original_width[letter] = max(original_width[ch] for ch in pair)
        groups = ("HMNUJadhmnquИЙЛМНПЧШЫЯаийлмнпчшя", "AKRVWXYvxАЖКХЦЩжхцщ",
                  "BCDEFGLOPQSZbcegopszБВГДЕЁЗОРСФЪЬЭЮбвеёзорсъьэю",
                  "ilIjftkrTТгдктуыфwУy")
        assert sorted("".join(groups)) == sorted(CHARS[:-10])
        for letters in groups:
            amounts = []
            for letter in letters:
                name = cmap[ord(letter)]
                amounts.append(original_width[letter] - c["hmtx"][name][0])
            assert len(set(amounts)) == 1, (current, letters, amounts)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("previous", type=Path)
    args = parser.parse_args()
    for style in STYLES:
        path = Path("static") / f"LumeoSans-{style}.ttf"
        check(args.original / path, args.previous / path, ROOT / "fonts" / path)
    for slope in ("Regular", "Italic"):
        path = Path("variable") / f"LumeoSansVariable-{slope}.ttf"
        fonts = [hb.Font(hb.Face((root / path).read_bytes()))
                 for root in (args.previous, ROOT / "fonts")]
        for weight in range(100, 901):
            for f in fonts:
                f.set_variations({"wght": weight})
            for code in (32, 160):
                assert len({f.get_glyph_h_advance(f.get_nominal_glyph(code))
                            for f in fonts}) == 1, (slope, weight, code)
    print("Original glyphs, hinting, layout, nonletters and spacing classes verified")
    print("Previous space and NBSP advances verified at all integer weights")


if __name__ == "__main__":
    main()
