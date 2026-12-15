"""Check family metadata, coverage and desktop/web glyph parity."""
from pathlib import Path
import re
import sys

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build import STYLES, VERSION, hint_m

desktop = ROOT / "fonts/static"
web = ROOT / "web/static"
css = (web / "static.css").read_text()
expected = {f"LumeoSans-{s}" for s in STYLES}
assert {p.stem for p in desktop.glob("*.ttf")} == expected
assert {p.stem for p in web.glob("*.woff2")} == expected
assert set(re.findall(r"url\('./(.*?)\.woff2'\)", css)) == expected
required = set(range(32, 127)) | set(range(0x410, 0x450)) | set(map(ord, "Ёё₽№‰"))
for style, weight in STYLES.items():
    name = "LumeoSans-" + style
    ttf = TTFont(desktop / (name + ".ttf"))
    woff = TTFont(web / (name + ".woff2"))
    for font in (ttf, woff):
        names = font["name"]
        assert names.getDebugName(16) == "Lumeo Sans", name
        assert names.getDebugName(5) == f"Version {VERSION}", name
        assert names.getDebugName(6) == name, name
        assert font["OS/2"].usWeightClass == weight, name
        assert bool(font["OS/2"].fsSelection & 1) == (style == "Italic"), name
        assert required <= font.getBestCmap().keys(), name
    assert ttf.getBestCmap() == woff.getBestCmap()
    assert ttf["hmtx"].metrics == woff["hmtx"].metrics
    for tag in ("prep", "fpgm", "cvt ", "GPOS", "GSUB"):
        assert ttf.getTableData(tag) == woff.getTableData(tag), (name, tag)
    for glyph in ttf.getGlyphOrder():
        a, b = (f["glyf"][glyph] for f in (ttf, woff))
        assert a.getCoordinates(ttf["glyf"]) == b.getCoordinates(woff["glyf"]), (name, glyph)
        assert getattr(a, "program", None) == getattr(b, "program", None), (name, glyph)
    hint_m(ttf)
    for glyph in ("M", "uni041C", "uni043C"):
        assert ttf["glyf"][glyph].program.getBytecode() == woff["glyf"][glyph].program.getBytecode()
    print(name, len(ttf.getGlyphOrder()), "glyphs OK")

if sys.platform == "win32":
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "tests/grid.py")], check=True)
else:
    print("SKIP: DirectWrite grid tests require Windows")
