"""Build the current desktop and web package from the editable sources."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from fontTools.ttLib import TTFont
from jobs import workers
from masters import STYLES, load_master, slope
from letter_widths import apply_widths, from_text_master, space_letters
from symbols import build_symbols
from variable import build_variable
from weight_cap import finish as cap_weights
from small_strokes import fit_strokes
from optical_steps import finish_details, stable_marks
from mono_hints import apply_regular
from small_sizes import fit_small_sizes
from tiny_hints import fit_tiny, fit_transitions
from detail_fit import fit_details
from rounding import match_static
from compact import compact
from optical_size import TEXT, DISPLAY, recipe, static_size
from kerning import static_pairs
from tabular import add_dashes, fit_tabular
from consistency import prepare_spacing, fit_consistency
from core_outlines import resolve
from export_glyphs import prune
from weight_hints import balance_ve, center_numeric_symbols
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path(__file__).resolve().parents[1]
VARIABLE = ("Regular", "Italic")
VERSION = "1.022"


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


def save(font, stage, name, *, defer_web=False, widths=None):
    prune(font)
    if widths is not None:
        apply_widths(font, *widths)
        space_letters(font)
    font.save(stage / f"{name}.ttf")
    font.close()
    if defer_web:
        return  # The ceiling pass writes WOFF2 after compiling both slopes.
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


def compile_master(style, static):
    weight = STYLES[style]
    # Thin keeps its public name and weight but shares the entire
    # rendering pipeline with ExtraLight, including GPOS and hinting.
    font = load_master(style.replace("Thin", "ExtraLight"))
    if weight == 100:
        identity = load_master(style)
        # STAT references style-specific name IDs and the public weight.
        font["name"] = identity["name"]
        font["STAT"] = identity["STAT"]
        font["OS/2"].usWeightClass = weight
    set_version(font)
    build_symbols(font)
    resolve(font, style.endswith("Italic"))
    center_numeric_symbols(font)
    hint_m(font)
    if style == "Bold":
        hint_bold_ve(font)
    if weight >= 400 and not style.endswith("Italic"):
        glyph = font["glyf"]["uni0432"]
        code = glyph.program.getBytecode() + balance_ve(glyph)
        glyph.program.fromBytecode(code)
        font["maxp"].maxSizeOfInstructions = max(font["maxp"].maxSizeOfInstructions, len(code))
    compact(font, max(200, weight))
    prepare_spacing(font, max(200, weight), style.endswith('Italic'))
    add_dashes(font)
    font.save(static / f"LumeoSans-{style}.ttf")
    font.close()
    return face_rule("Lumeo Sans", style.endswith("Italic"), weight, f"LumeoSans-{style}")


def compile_variable(base, static, variable, weight_hints):
    name = f"LumeoSansVariable-{base}"
    font = build_variable(base, static, weight_hints)
    set_version(font)
    if base == "Regular":
        apply_regular(font, variable=True)
    fit_small_sizes(font, None, base == "Italic")
    fit_consistency(font, base == "Italic")
    fit_tiny(font, None, base == "Italic")
    fit_transitions(font, base == "Italic")
    fit_details(font, None, base == "Italic")
    stable_marks(font)
    save(font, variable, name, defer_web=True)
    return face_rule("Lumeo Sans Variable", base == "Italic", "100 900", name)


def finish_static(style, static, variable, weight_hints):
    name = f"LumeoSans-{style}"
    font = TTFont(static / f"{name}.ttf", recalcTimestamp=False, lazy=False)
    if style == "Regular":
        apply_regular(font, variable=False)
    fit_small_sizes(font, STYLES[style], style.endswith("Italic"))
    if weight_hints == "reviewed":
        match_static(font, style, static, variable)
    fit_consistency(font, style.endswith("Italic"))
    fit_tiny(font, STYLES[style], style.endswith("Italic"))
    fit_details(font, STYLES[style], style.endswith("Italic"))
    stable_marks(font)
    if STYLES[style] in (600, 700):
        fit_strokes(font, STYLES[style], style.endswith("Italic"))
    if STYLES[style] <= 700:
        finish_details(font, style.endswith("Italic"), STYLES[style])
        fit_tabular(font, STYLES[style])
    static_pairs(font, recipe(), STYLES[style])
    deferred = STYLES[style] > 700
    widths = None if deferred else from_text_master(variable / f"LumeoSansVariable-{slope(style)}.ttf")
    save(font, static, name, defer_web=deferred, widths=widths)


def export_fixed(style, static, static_opsz):
    weight = STYLES[style]
    name = f"LumeoSans-{style}"
    with TTFont(static / (name + ".ttf"), recalcTimestamp=False) as font:
        static_size(font, weight, static_opsz)
        font.save(static / (name + ".ttf"))
        font.flavor = "woff2"
        font.save(static / (name + ".woff2"))


def build(output=ROOT, weight_hints="reviewed", static_opsz=None):
    if static_opsz is not None and (not TEXT <= static_opsz <= DISPLAY or output.resolve() == ROOT):
        raise ValueError(f"Use a separate output folder and a static optical size of {TEXT}–{DISPLAY}")
    with TemporaryDirectory(dir=ROOT) as tmp:
        static, variable = Path(tmp) / "static", Path(tmp) / "variable"
        static.mkdir()
        variable.mkdir()
        # Workers write separate files. Finish reading every master before
        # replacing it, and every variable face before applying the ceiling.
        with ProcessPoolExecutor(max_workers=workers()) as pool:
            def stage(task, names, *args):
                start = monotonic()
                pending = [pool.submit(task, name, *args) for name in names]
                results = [future.result() for future in pending]
                print(f"{task.__name__}: {monotonic() - start:.1f}s", flush=True)
                return results

            rules = stage(compile_master, STYLES, static)
            (static / "static.css").write_text("\n".join(rules), encoding="utf-8", newline="\n")
            rules = stage(compile_variable, VARIABLE, static, variable, weight_hints)
            (variable / "variable.css").write_text("\n".join(rules), encoding="utf-8", newline="\n")
            stage(finish_static, STYLES, static, variable, weight_hints)
            stage(cap_weights, VARIABLE, static, variable)
            if static_opsz is not None:
                stage(export_fixed, STYLES, static, static_opsz)
        install(static, output, "static")
        if static_opsz is None:
            install(variable, output, "variable")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--static-opsz", type=float, help="Export only fixed-size static faces to --output")
    parser.add_argument("--weight-hints", choices=["reviewed", "original", "blended"], default="reviewed")
    args = parser.parse_args()
    if args.weight_hints != "reviewed" and args.output.resolve() == ROOT:
        parser.error("Use --output build/... for calibration builds")
    build(args.output, args.weight_hints, args.static_opsz)
