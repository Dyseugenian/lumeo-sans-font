"""Build the current desktop and web package from the tracked TTF masters."""
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path(__file__).resolve().parents[1]
STYLES = {"Regular": 400, "Italic": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}


def hint_m(font):
    for name, cvt in (("uni043C", 89), ("uni041C", 86), ("M", 86)):
        glyph = font["glyf"][name]
        points = glyph.coordinates
        assert len(points) == 13
        assert all(points[i][1] == 0 for i in (0, 6, 7, 12))
        assert all(points[i][1] == font["cvt "].values[cvt] for i in (1, 2, 4, 5))
        # Use the prepared x-height or cap height. Interpolate every remaining
        # point explicitly so IUP cannot shift the unanchored right foot.
        glyph.program = Program()
        glyph.program.fromAssembly(f"""
            SVTCA[0]
            RTG[ ]
            PUSHB[ ] 0
            MDAP[1]
            PUSHB[ ] 1 {cvt}
            MIAP[0]
            PUSHB[ ] 1 0
            SRP1[ ]
            SRP2[ ]
            PUSHB[ ] 2 3 4 5 6 7 8 9
            PUSHB[ ] 8
            SLOOP[ ]
            IP[ ]
            PUSHB[ ] 10 11 12
            PUSHB[ ] 3
            SLOOP[ ]
            IP[ ]
        """)


def build():
    desktop = ROOT / "fonts/static"
    web = ROOT / "web/static"
    web.mkdir(parents=True, exist_ok=True)
    rules = []
    with TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)
        for style, weight in STYLES.items():
            name = f"LumeoSans-{style}"
            source = desktop / f"{name}.ttf"
            font = TTFont(source, recalcTimestamp=False)
            hint_m(font)
            font.save(stage / source.name)
            font.close()
            font = TTFont(stage / source.name, recalcTimestamp=False)
            font.flavor = "woff2"
            font.save(stage / f"{name}.woff2")
            font.close()
            rules.append(f"""@font-face {{
  font-family: 'Lumeo Sans';
  font-style: {'italic' if style == 'Italic' else 'normal'};
  font-weight: {weight};
  font-display: swap;
  src: url('./{name}.woff2') format('woff2');
}}
""")
        (stage / "static.css").write_text("\n".join(rules), encoding="utf-8")
        for file in stage.iterdir():
            dest = desktop if file.suffix == ".ttf" else web
            file.replace(dest / file.name)


if __name__ == "__main__":
    build()
