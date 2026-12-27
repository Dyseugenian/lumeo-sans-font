"""Check the optical-size curve and matching advances in HVAR and gvar."""
from pathlib import Path

import freetype as ft
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[1]
LINES = ("Daylight in the studio", "Свет в мастерской", "0123456789", "01:23:45", "+3.25%")


def run(font, text, tabular=False):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"tnum": tabular})
    return [(g.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)]


def check_optical(folder=ROOT / "fonts/variable"):
    for slope in ("Regular", "Italic"):
        path = folder / f"LumeoSansVariable-{slope}.ttf"
        face = ft.Face(str(path))
        font = hb.Font(hb.Face(path.read_bytes()))
        for weight in (*range(100, 901, 50), 437, 649, 701):
            font.set_variations({"wght": weight, "opsz": 16})
            original = [run(font, line) for line in LINES]
            cells = run(font, "08:45:01 1,234.56", True)
            previous = None
            for size in (9, 16, 17.5, 18, 20, 24, 28, 32, 40, 48, 96):
                key = slope, weight, size
                font.set_variations({"wght": weight, "opsz": size})
                current = [run(font, line) for line in LINES]
                widths = [sum(g[1] for g in line) for line in current]
                if size <= 18:
                    assert current == original, key
                elif size > 48:
                    assert widths == previous, key
                else:
                    assert all(a <= b for a, b in zip(widths, previous)), key
                    assert sum(widths) < sum(previous), key
                previous = widths
                assert run(font, "08:45:01 1,234.56", True) == cells, key
                if size in (16, 24, 32, 48):
                    face.set_var_design_coords([weight, size])
                    for c in "HaОи0:%+ ":
                        gid = font.get_nominal_glyph(ord(c))
                        face.load_glyph(gid, ft.FT_LOAD_NO_SCALE | ft.FT_LOAD_NO_HINTING)
                        assert abs(face.glyph.advance.x - font.get_glyph_h_advance(gid)) <= 1, (key, c)
        print(f"{slope} optical spacing, weight range and tabular alignment OK")


if __name__ == "__main__":
    check_optical()
