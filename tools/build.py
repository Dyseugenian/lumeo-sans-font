"""Build the current desktop and web package from the editable sources."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from masters import load_master
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path(__file__).resolve().parents[1]
STYLES = {"Regular": 400, "Italic": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}
VERSION = "1.016"


def hint_bold_ve(font):
    """Fill the empty 10 ppem branch without changing the other size programs."""
    glyph = font["glyf"]["uni0432"]
    assert glyph.endPtsOfContours == [16, 25, 34]
    assert glyph.coordinates[0][1] == 0
    assert glyph.coordinates[1][1] == font["cvt "].values[89]
    program = Program()
    # Anchor the stem to the baseline and prepared x-height. Interpolate
    # both counters along with the outer bowl to keep them open.
    # Bias the central stroke toward a single pixel row by 28/64 px.
    # Move the adjoining control points half as far to smooth the joins.
    program.fromAssembly("""
        SVTCA[0]
        RTG[ ]
        PUSHB[ ] 0
        MDAP[1]
        PUSHB[ ] 1 89
        MIAP[0]
        PUSHB[ ] 1 0
        SRP1[ ]
        SRP2[ ]
        NPUSHB[ ] 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34
        PUSHB[ ] 33
        SLOOP[ ]
        IP[ ]
        PUSHB[ ] 11
        SLOOP[ ]
        NPUSHB[ ] 6 7 8 9 10 23 24 25 26 27 28 28
        SHPIX[ ]
        PUSHB[ ] 6
        SLOOP[ ]
        PUSHB[ ] 5 11 21 22 29 30 14
        SHPIX[ ]
    """)
    # ELSE, MPPEM, PUSHB 10, EQ, IF
    branch = bytes([27, 75, 176, 10, 84, 88])
    code = glyph.program.getBytecode()
    assert branch in code
    before, after = code.split(branch, 1)
    if after.startswith(bytes([27])):  # empty branch followed by ELSE
        glyph.program.fromBytecode(before + branch + program.getBytecode() + after)
    elif not after.startswith(program.getBytecode() + bytes([27])):
        raise ValueError("Unexpected Bold U+0432 program at 10 ppem")
    limits = font["maxp"]
    limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, len(glyph.program.getBytecode()))


def set_version(font):
    previous = font["name"].getDebugName(5).split()[1]
    for rec in font["name"].names:
        if rec.nameID in (3, 5):
            rec.string = rec.toUnicode().replace(previous, VERSION).encode(rec.getEncoding())
    font["head"].fontRevision = float(VERSION)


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


def build(output=ROOT):
    desktop = output / "fonts/static"
    web = output / "web/static"
    desktop.mkdir(parents=True, exist_ok=True)
    web.mkdir(parents=True, exist_ok=True)
    rules = []
    with TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)
        for style, weight in STYLES.items():
            name = f"LumeoSans-{style}"
            source = desktop / f"{name}.ttf"
            font = load_master(style)
            set_version(font)
            hint_m(font)
            if style == "Bold":
                hint_bold_ve(font)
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
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT)
    build(parser.parse_args().output)
