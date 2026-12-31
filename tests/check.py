"""Check family metadata, coverage and desktop/web glyph parity."""
import json
from pathlib import Path
import re
import sys

from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPointPen
from fontTools.ufoLib import UFOReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build import STYLES, VARIABLE, VERSION, hint_m
from masters import SOURCES, WEIGHTS
from letter_widths import mono_fit, screen_fit
from mono_hints import alphabet, program
from consistency import height_program
from detail_fit import program as detail_program
from optical_steps import clearances, open_details
from tiny_hints import M_SMALL, M_VERTEX, detail

desktop = ROOT / "fonts/static"
web = ROOT / "web/static"
css = (web / "static.css").read_text()
expected = {f"LumeoSans-{s}" for s in STYLES}
assert {p.stem for p in desktop.glob("*.ttf")} == expected
assert {p.stem for p in web.glob("*.woff2")} == expected
assert set(re.findall(r"url\('./(.*?)\.woff2'\)", css)) == expected
required = set(range(32, 127)) | set(range(0x410, 0x450)) | set(map(ord, "Ёё₽№‰±≡∼≪≫∝⊕⊖⊗⊘"))
details = json.loads((ROOT / "sources/hinting/details.json").read_text("utf8"))


def check_tracking(font):
    """The final kern lookup adds ten units on either side of alternate letters."""
    table = font["GPOS"].table
    indices = {r.Feature.LookupListIndex[-1] for r in table.FeatureList.FeatureRecord
               if r.FeatureTag == "kern"}
    assert len(indices) == 1
    lookup = table.LookupList.Lookup[indices.pop()]
    sub, = lookup.SubTable
    if lookup.LookupType == 9:
        sub = sub.ExtSubTable
    assert sub.Format == 2 and lookup.LookupFlag == 8
    letters = set(sub.Coverage.glyphs)
    assert {"l.ss02", "I.1", "G.1", "u.1", "t.1", "f.1", "i.ss07",
            "uni021B.1.ss03"} <= letters
    if not font["post"].italicAngle:
        assert {"a.1", "aacute.1"} <= letters
    assert not letters.intersection({"space", "zero", "zero.tf", "A.squared", "a.sups", "four.tf"})
    assert letters == {n for n, c in sub.ClassDef2.classDefs.items() if c == 1}
    assert sub.Class1Record[0].Class2Record[1].Value1.XAdvance == 10


def check_letter_widths(font, style):
    """Compare text outlines and vertical stems with the editable master."""
    source = style.replace("Thin", "ExtraLight")
    shifts = {}
    with UFOReader(SOURCES / "masters" / (source + ".ufo")) as reader:
        glyphs = reader.getGlyphSet()
        cmap = font.getBestCmap()
        for char in "HnOoиilMМм":
            name = cmap[ord(char)]
            pen = TTGlyphPointPen(glyphs)
            glyphs.readGlyph(name, None, pen)
            original = pen.glyph()
            current = font["glyf"][name]
            assert original.endPtsOfContours == current.endPtsOfContours, (style, char)
            before, after = original.coordinates, current.coordinates
            assert [y for _, y in before] == [y for _, y in after], (style, char)
            shifts[char] = [b[0] - a[0] for a, b in zip(before, after, strict=True)]
            if char in "il":
                assert not any(shifts[char]), (style, char)
            else:
                xs = [x for x, _ in before]
                assert current.xMax - current.xMin < max(xs) - min(xs), (style, char)
            if char in "Hn":
                assert shifts[char][1] == shifts[char][2], (style, char, "stem")
    return shifts


for style, weight in STYLES.items():
    name = "LumeoSans-" + style
    ttf = TTFont(desktop / (name + ".ttf"))
    woff = TTFont(web / (name + ".woff2"))
    check_tracking(ttf)
    for font in (ttf, woff):
        names = font["name"]
        assert names.getDebugName(16) == "Lumeo Sans", name
        assert names.getDebugName(5) == f"Version {VERSION}", name
        assert names.getDebugName(6) == name, name
        assert font["OS/2"].usWeightClass == weight, name
        stat = font["STAT"].table
        axes = stat.DesignAxisRecord.Axis
        values = stat.AxisValueArray.AxisValue
        for ident in [stat.ElidedFallbackNameID, *(axis.AxisNameID for axis in axes),
                      *(value.ValueNameID for value in values)]:
            assert names.getDebugName(ident), (name, "missing STAT name", ident)
        assert [v.Value for v in values if axes[v.AxisIndex].AxisTag == "wght"] == [weight], name
        # Style linking covers Regular, Italic, Bold and Bold Italic. Other
        # weights get their own legacy family name.
        italic, bold = style.endswith("Italic"), weight == 700
        selection, mac = font["OS/2"].fsSelection, font["head"].macStyle
        assert (bool(selection & 1), bool(selection & 32)) == (italic, bold), name
        assert (bool(mac & 2), bool(mac & 1)) == (italic, bold), name
        assert bool(selection & 64) == (not italic and not bold), name
        assert bool(font["post"].italicAngle) == italic, name
        linked = weight in (400, 700)
        label = style.removesuffix("Italic") or "Regular"
        assert names.getDebugName(1) == "Lumeo Sans" + ("" if linked else " " + label), name
        assert names.getDebugName(2) == " ".join(["Bold"] * bold + ["Italic"] * italic or ["Regular"]), name
        assert required <= font.getBestCmap().keys(), name
    assert ttf.getBestCmap() == woff.getBestCmap()
    assert ttf["hmtx"].metrics == woff["hmtx"].metrics
    for tag in ("prep", "fpgm", "cvt ", "GPOS", "GSUB"):
        assert ttf.getTableData(tag) == woff.getTableData(tag), (name, tag)
    for glyph in ttf.getGlyphOrder():
        a, b = (f["glyf"][glyph] for f in (ttf, woff))
        assert a.getCoordinates(ttf["glyf"]) == b.getCoordinates(woff["glyf"]), (name, glyph)
        assert getattr(a, "program", None) == getattr(b, "program", None), (name, glyph)
    if weight == 100:
        for thin, folder, ext in ((ttf, desktop, "ttf"), (woff, web, "woff2")):
            with TTFont(folder / (name.replace("Thin", "ExtraLight") + "." + ext)) as extra:
                for tag in ("glyf", "hmtx", "cvt ", "prep", "fpgm", "GPOS", "GSUB", "GDEF"):
                    assert thin.getTableData(tag) == extra.getTableData(tag), (name, ext, tag)
    shifts = check_letter_widths(ttf, style)
    hint_m(ttf)
    # Reconstruct the full hint sequence for the three M forms.
    profile = alphabet(ttf) if style == "Regular" else {}
    slope = "Italic" if italic else "Regular"
    for char in "MМм":
        glyph = ttf.getBestCmap()[ord(char)]
        expected_code = ttf["glyf"][glyph].program.getBytecode()
        if char in profile:
            expected_code += program(profile[char], variable=False)
        if char.isupper():
            expected_code += height_program(len(ttf["glyf"][glyph].coordinates))
            if italic:
                expected_code += detail(10, weight, 300, [M_VERTEX])
        elif italic:
            expected_code += detail(10, weight, 200, [M_SMALL])
        if char in details[slope]:
            expected_code += detail_program(details[slope][char], weight)
        # The clearance pass follows the cap, outside its uncapped branch.
        if weight > 700:
            expected_code = b"\x1b" + expected_code + b"\x59"
        if char in clearances()[slope]:
            ttf["glyf"][glyph].program.fromBytecode(expected_code)
            open_details(ttf, slope, {slope: {char: clearances()[slope][char]}}, weight)
            expected_code = ttf["glyf"][glyph].program.getBytecode()
        actual = woff["glyf"][glyph].program.getBytecode()
        prefix = screen_fit(shifts[char], 18)
        if style == "Regular":
            prefix = mono_fit(shifts[char], ttf["glyf"][glyph].coordinates, False, prefix)
        assert actual.startswith(prefix), (name, glyph)
        actual = actual[len(prefix):]
        if weight > 700:
            assert actual.endswith(expected_code), (name, glyph)
        else:
            assert expected_code == actual, (name, glyph)
    print(name, len(ttf.getGlyphOrder()), "glyphs OK")

assert len(expected) == 18
desktop, web = ROOT / "fonts/variable", ROOT / "web/variable"
expected = {f"LumeoSansVariable-{base}" for base in VARIABLE}
css = (web / "variable.css").read_text()
assert {p.stem for p in desktop.glob("*.ttf")} == {p.stem for p in web.glob("*.woff2")} == expected
assert set(re.findall(r"url\('./(.*?)\.woff2'\)", css)) == expected
assert css.count("font-weight: 100 900;") == 2
specimen = (ROOT / "examples/index.html").read_text(encoding="utf8")
ranges = json.loads(next(line.removeprefix("const ranges = ") for line in specimen.splitlines()
                         if line.startswith("const ranges = ")))
for base, coverage in zip(VARIABLE, ranges, strict=True):
    codes = set()
    for span in coverage.split():
        ends = span.split("-")
        codes.update(range(int(ends[0], 16), int(ends[-1], 16) + 1))
    name = "LumeoSansVariable-" + base
    italic = base == "Italic"
    ttf = TTFont(desktop / (name + ".ttf"))
    woff = TTFont(web / (name + ".woff2"))
    static = TTFont(ROOT / f"fonts/static/LumeoSans-{base}.ttf")
    assert ttf.reader.keys() == woff.reader.keys(), name
    check_tracking(ttf)
    for font in (ttf, woff):
        names = font["name"]
        assert names.getDebugName(16) == "Lumeo Sans Variable", name
        assert names.getDebugName(5) == f"Version {VERSION}", name
        assert names.getDebugName(6) == name, name
        axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes]
        assert axes == [("wght", 100, 400, 900), ("opsz", 16, 16, 48)], name
        assert all(i.coordinates["opsz"] == 16 for i in font["fvar"].instances), name
        stat = font["STAT"].table
        opsz = [a.AxisTag for a in stat.DesignAxisRecord.Axis].index("opsz")
        # Only the default text setting has named instances. A separate
        # display suffix would overflow the Windows family/style limit.
        assert [(v.Value, names.getDebugName(v.ValueNameID), v.Flags)
                for v in stat.AxisValueArray.AxisValue if v.AxisIndex == opsz] == [(16, "Text", 2)], name
        mapping = font["avar"].segments["wght"]
        assert mapping[-1] == mapping[-10922 / 16384] == -1, name
        assert mapping[-5461 / 16384] == -5461 / 16384, name
        instances = {i.coordinates["wght"]: names.getDebugName(i.subfamilyNameID) for i in font["fvar"].instances}
        assert instances == {w: " ".join([n] * (n != "Regular" or not italic) + ["Italic"] * italic)
                             for n, w in WEIGHTS.items()}, name
        assert bool(font["OS/2"].fsSelection & 1) == bool(font["post"].italicAngle) == italic, name
        assert font.getBestCmap() == static.getBestCmap(), name
        assert codes == set(font.getBestCmap()), f"Update the {base} specimen ranges"
        assert font.getGlyphOrder() == static.getGlyphOrder(), name
        assert font["hmtx"].metrics == static["hmtx"].metrics, name
    for tag in ("prep", "fpgm", "cvt ", "cvar", "avar", "GPOS", "GSUB", "HVAR", "MVAR", "STAT"):
        assert ttf.getTableData(tag) == woff.getTableData(tag), (name, tag)
    for glyph in ttf.getGlyphOrder():
        a, b = (f["glyf"][glyph] for f in (ttf, woff))
        assert a.getCoordinates(ttf["glyf"]) == b.getCoordinates(woff["glyf"]), (name, glyph)
        assert a.getCoordinates(ttf["glyf"]) == static["glyf"][glyph].getCoordinates(static["glyf"]), (name, glyph)
        assert getattr(a, "program", None) == getattr(b, "program", None), (name, glyph)
        assert ttf["gvar"].variations[glyph] == woff["gvar"].variations[glyph], (name, glyph)
    print(name, "wght 100-900, opsz 16-48 OK")

from optical_spacing import check_optical
check_optical()

if sys.platform == "win32":
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    from jobs import workers

    # Each suite owns its reports. Start the long sweep first and keep
    # the output from each process together even when failures overlap.
    suites = ("legibility.py", "grid.py", "instances.py", "weight_cap.py", "small_text.py",
              "stroke_transitions.py", "ve_counters.py", "thin.py", "colons.py", "operators.py",
              "monochrome.py", "test_shape_analysis.py", "scaling.py", "proportions.py",
              "stability.py", "capitals.py", "capital_details.py", "digit_pairs.py",
              "small_consistency.py", "mixed_text.py", "test_release_notes.py")

    def run_suite(test):
        flags = ["--full"] if test == "legibility.py" else []
        return subprocess.run([sys.executable, str(ROOT / "tests" / test), *flags],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    failed = []
    with ThreadPoolExecutor(max_workers=workers()) as pool:
        for test, result in zip(suites, pool.map(run_suite, suites), strict=True):
            sys.stdout.flush()
            sys.stdout.buffer.write(result.stdout)
            if result.returncode:
                failed.append(f"{test} (exit {result.returncode})")
    if failed:
        raise SystemExit("Failed raster suites: " + ", ".join(failed))
else:
    print("SKIP: DirectWrite grid tests require Windows")
