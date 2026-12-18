"""Build the current desktop and web package from the editable sources."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from masters import STYLES, load_master, raise_thin_floor
from symbols import build_symbols
from variable import build_variable
from mono_hints import apply_regular
from weight_hints import DIAGONALS, balance_ve, center_numeric_symbols, fit_diagonals, thin_n
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path(__file__).resolve().parents[1]
VARIABLE = ("Regular", "Italic")
VERSION = "1.019"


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


# Glyphs drawn with the 13-point M, keyed by the CVT entry for their height.
M_SHAPES = {
    89: ("uni043C", "uni04CE", "m.sc"),
    86: ("uni041C", "M", "Mu", "uni03FA", "uni04CD", "uni1E3E", "uni1E40", "uni1E42",
         "uni1E40.ss07", "uni1E42.ss07"),
}


def hint_m(font):
    for cvt, names in M_SHAPES.items():
        for name in names:
            hint_m_shape(font, name, cvt)


def hint_m_shape(font, name, cvt):
    glyph = font["glyf"][name]
    points = glyph.coordinates
    height = font["cvt "].values[cvt]
    assert glyph.endPtsOfContours[0] == 12
    assert all(points[i][1] == 0 for i in (0, 6, 7, 12))
    assert all(points[i][1] == height for i in (1, 2, 4, 5))
    # Use the prepared x-height or cap height. Interpolate every remaining
    # point explicitly so IUP cannot shift the unanchored right foot.
    code = f"""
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
    """
    # Round an accent or descender from the edge of the letter it belongs to,
    # then across its own height. IUP places the rest of its contour.
    for start, end in zip(glyph.endPtsOfContours, glyph.endPtsOfContours[1:]):
        mark = range(start + 1, end + 1)
        low = min(mark, key=lambda i: points[i][1])
        high = max(mark, key=lambda i: points[i][1])
        if points[low][1] > height:
            anchor, first, second = 1, low, high
        else:
            anchor, first, second = 0, high, low
        code += f"""
            PUSHB[ ] {anchor}
            SRP0[ ]
            PUSHB[ ] {first}
            MDRP[11100]
            PUSHB[ ] {second}
            MDRP[01100]
        """
        # Level the other points that share an edge with the two above.
        for target in (first, second):
            level = [i for i in mark if i != target and points[i][1] == points[target][1]]
            if level:
                code += f"""
                    PUSHB[ ] {target}
                    SRP0[ ]
                    PUSHB[ ] {" ".join(map(str, level))}
                """ + "MDRP[00000]\n" * len(level)
    if len(glyph.endPtsOfContours) > 1:
        code += "IUP[0]"
    glyph.program = Program()
    glyph.program.fromAssembly(code)


def face_rule(family, italic, weight, name):
    return f"""@font-face {{
  font-family: '{family}';
  font-style: {'italic' if italic else 'normal'};
  font-weight: {weight};
  font-display: swap;
  src: url('./{name}.woff2') format('woff2');
}}
"""


def save(font, stage, name):
    font.save(stage / f"{name}.ttf")
    font.close()
    font = TTFont(stage / f"{name}.ttf", recalcTimestamp=False)
    font.flavor = "woff2"
    font.save(stage / f"{name}.woff2")
    font.close()


def install(stage, output, kind):
    for file in stage.iterdir():
        if file.is_file():
            folder = output / ("fonts" if file.suffix == ".ttf" else "web") / kind
            folder.mkdir(parents=True, exist_ok=True)
            file.replace(folder / file.name)


def build(output=ROOT, weight_hints="reviewed"):
    with TemporaryDirectory(dir=ROOT) as tmp:
        static, variable = Path(tmp) / "static", Path(tmp) / "variable"
        static.mkdir()
        variable.mkdir()
        rules = []
        # Reuse the same source instance when compiling ExtraLight below.
        loaded = {}
        for style, weight in STYLES.items():
            font = loaded.pop(style) if style in loaded else load_master(style)
            if weight == 100:
                neighbour = style.replace("Thin", "ExtraLight")
                loaded[neighbour] = load_master(neighbour)
                raise_thin_floor(font, loaded[neighbour], style)
            set_version(font)
            build_symbols(font)
            center_numeric_symbols(font)
            hint_m(font)
            if style == "Thin":
                glyph = font["glyf"]["N"]
                code = (glyph.program.getBytecode() + thin_n(glyph, diagonal=True)
                        + thin_n(glyph, diagonal=False))
                glyph.program.fromBytecode(code)
                font["maxp"].maxSizeOfInstructions = max(font["maxp"].maxSizeOfInstructions, len(code))
            if weight == 100:
                cmap = font.getBestCmap()
                for char, minimum in DIAGONALS.items():
                    glyph = font["glyf"][cmap[ord(char)]]
                    code = glyph.program.getBytecode() + fit_diagonals(glyph, minimum)
                    glyph.program.fromBytecode(code)
                    font["maxp"].maxSizeOfInstructions = max(font["maxp"].maxSizeOfInstructions, len(code))
            if style == "Bold":
                hint_bold_ve(font)
            if weight >= 400 and not style.endswith("Italic"):
                glyph = font["glyf"]["uni0432"]
                code = glyph.program.getBytecode() + balance_ve(glyph)
                glyph.program.fromBytecode(code)
                font["maxp"].maxSizeOfInstructions = max(font["maxp"].maxSizeOfInstructions, len(code))
            save(font, static, f"LumeoSans-{style}")
            rules.append(face_rule("Lumeo Sans", style.endswith("Italic"), weight, f"LumeoSans-{style}"))
        (static / "static.css").write_text("\n".join(rules), encoding="utf-8", newline="\n")
        rules = []
        for base in VARIABLE:
            name = f"LumeoSansVariable-{base}"
            font = build_variable(base, static, weight_hints)
            set_version(font)
            if base == "Regular":
                apply_regular(font, variable=True)
            save(font, variable, name)
            rules.append(face_rule("Lumeo Sans Variable", base == "Italic", "100 900", name))
        (variable / "variable.css").write_text("\n".join(rules), encoding="utf-8", newline="\n")
        # Keep the monochrome pass out of variable master interpolation.
        regular = TTFont(static / "LumeoSans-Regular.ttf", recalcTimestamp=False, lazy=False)
        apply_regular(regular, variable=False)
        save(regular, static, "LumeoSans-Regular")
        install(static, output, "static")
        install(variable, output, "variable")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--weight-hints", choices=["reviewed", "original", "blended"], default="reviewed")
    args = parser.parse_args()
    if args.weight_hints != "reviewed" and args.output.resolve() == ROOT:
        parser.error("Use --output build/... for calibration builds")
    build(args.output, args.weight_hints)
