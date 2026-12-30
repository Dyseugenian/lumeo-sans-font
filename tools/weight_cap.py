"""Compile the small-size weight ceiling from the finished, uncapped masters."""
from io import BytesIO
import struct
import json

from consistency import AA
from hint_storage import coordinate_program, push_points, share_pushes, shared_coordinates
from masters import SOURCES
from small_sizes import CAPS
from small_strokes import fit_strokes
from tabular import fit_tabular
from optical_steps import blend_steps, finish_details, shifted_points

import freetype as ft
from fontTools.ttLib import TTFont

from variable import bytecode, set_bytecode
from weight_hints import WEIGHT, assemble, normalized, select

END = 13
POINT = 142  # follows the height function in consistency.py


def targets(path):
    """Read all coordinates before installing the ceiling on either output."""
    # Preserve the source programs' horizontal corrections when sampling.
    with TTFont(path, recalcTimestamp=False) as original:
        prep = original["prep"].program
        prep.fromBytecode(prep.getBytecode() + assemble("PUSH[] 4 3 INSTCTRL[]"))
        buffer = BytesIO()
        original.save(buffer)
    face = ft.Face.from_bytes(buffer.getvalue())
    result = {}
    for i, (start, weight) in enumerate(CAPS):
        stop = CAPS[i+1][0] if i+1 < len(CAPS) else END
        face.set_var_design_coords([weight])
        for px in range(start, stop):
            face.set_pixel_sizes(0, px)
            row = []
            for gid in range(face.num_glyphs):
                face.load_glyph(gid, ft.FT_LOAD_NO_AUTOHINT)
                points = face.glyph.outline.points
                row.append(b''.join(struct.pack('>hh', x, y) for x, y in points))
            result[px] = row
    slope = path.stem.split("-")[-1]
    edits = json.loads((SOURCES / "hinting/weight-cap.json").read_text("utf8"))[slope]
    with TTFont(path) as font:
        for px, changes in edits.items():
            for name, modes in changes.items():
                row = result[int(px)]
                gid = font.getGlyphID(name)
                row[gid] = (row[gid], modes)
    return result, face


def adjusted(data, moves):
    """Shift selected contour ranges in 26.6 pixels, leaving advances alone."""
    points = shifted_points(data, moves)
    return push_points(b"".join(struct.pack(">hh", *pt) for pt in points))


def apply_cap(font, weight, rows):
    limits = font['maxp']
    if limits.maxFunctionDefs > POINT + 1:
        raise ValueError('Review cap function index')
    # Pop (x,y) pairs backwards. With N pairs remaining, point index is N-1.
    function = assemble(f"""
        PUSH[] {POINT} FDEF[]
          DEPTH[] PUSH[] 128 DIV[] PUSH[] 1 SUB[]
          DUP[] PUSH[] 3 MINDEX[] SVTCA[0] SCFS[]
          SWAP[] SVTCA[1] SCFS[]
        ENDF[]
    """)
    fpgm = font['fpgm'].program
    fpgm.fromBytecode(fpgm.getBytecode() + function)
    limits.maxFunctionDefs = POINT + 2
    slot = limits.maxStorage
    limits.maxStorage += 1
    last = next((size - 1 for size, cap in CAPS if weight is not None and weight <= cap), END - 1)
    active = assemble(f'MPPEM[] PUSH[] {last} LTEQ[]')
    if weight is None:
        # DirectWrite can report 9831 for 700, one tick above nearest.
        active += assemble(f'PUSH[] {WEIGHT} RS[]') + select(
            [(s, assemble(f'PUSH[] {normalized(w) + (w == 700)}')) for s, w in CAPS], size=True)
        active += assemble('GT[] AND[]')
    prep = font['prep'].program
    # Enable horizontal moves on interpreters using ClearType compatibility.
    prep.fromBytecode(prep.getBytecode() + assemble(f'PUSH[] {slot}') + active +
                      assemble(f'WS[] PUSH[] {slot} RS[] IF[] PUSH[] 4 3 INSTCTRL[] EIF[]'))
    guard = assemble(f'PUSH[] {slot} RS[] IF[]')
    shared = shared_coordinates(font, rows, slot) if weight is None else None
    glyf = font['glyf']
    for gid, name in enumerate(font.getGlyphOrder()):
        g = glyf[name]
        n = len(g.getCoordinates(glyf)[0])
        if not n:
            continue
        sizes = []
        for px in range(1, last+1):
            data = rows[px][gid]
            data, modes = data if isinstance(data, tuple) else (data, {})
            if len(data) != n*4:
                raise ValueError(f'Point count changed for {name}')
            if modes:
                code = (assemble(f"PUSH[] {AA} GETINFO[] IF[]")
                        + adjusted(data, modes.get("gray", [])) + b"\x1b"
                        + adjusted(data, modes.get("mono", [])) + b"\x59")
            else:
                code = push_points(data)
            sizes.append((px, code))
        # At an exact half-weight DirectWrite can select a different
        # master for a single axis value. Reuse the plateau at that value.
        test = guard
        if weight is None and name in ("question", "registered", "uni0414", "uni0432",
                                       "threequarters", "arrowupdn"):
            px, cap = (12, 850) if name in ("threequarters", "arrowupdn") else (10, 750)
            test = assemble(f"""
                PUSH[] {slot} RS[] MPPEM[] PUSH[] {px} EQ[]
                PUSH[] {WEIGHT} RS[] PUSH[] {normalized(cap)-1} GTEQ[] AND[]
                PUSH[] {AA} GETINFO[] AND[] OR[] IF[]
            """)
        coords = select(sizes, size=True) + assemble(f'PUSH[] {n} {POINT} LOOPCALL[]')
        # Special half-weight overrides may run outside the prep gate.
        # Preserve their direct data and all mode-specific adjustments.
        if shared and test == guard:
            data = [rows[px][gid] for px in range(1, last + 1)]
            if all(isinstance(row, bytes) for row in data):
                packed = coordinate_program(font, shared, data)
                if len(packed) < len(coords):
                    coords = packed
        code = test + coords + b'\x1b' + bytecode(g) + b'\x59'
        if len(code) > 65535:
            raise ValueError(f'Weight cap exceeds instruction limit for {name}')
        set_bytecode(g, code)
        limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, len(code))
        limits.maxStackElements = max(limits.maxStackElements, n*2+4)


def finish(base, static, variable):
    from optical_size import add_axis
    from tiny_hints import fit_transitions
    from fractional_steps import fit_fractional_steps
    from letter_widths import apply_widths, from_text_master, space_letters

    source = variable / f'LumeoSansVariable-{base}.ttf'
    rows, face = targets(source)
    widths = from_text_master(source)
    suffix = 'Italic' if base == 'Italic' else ''
    for path, weight in ((source, None), (static / f'LumeoSans-ExtraBold{suffix}.ttf', 800),
                         (static / f'LumeoSans-Black{suffix}.ttf', 900)):
        font = TTFont(path, recalcTimestamp=False, lazy=False)
        apply_cap(font, weight, rows)
        fit_strokes(font, weight, base == "Italic")
        if weight is None:
            blend_steps(font, face, base, rows)
        finish_details(font, base == "Italic", weight)
        fit_tabular(font, weight)
        if weight is None:
            add_axis(font)
            share_pushes(font)
        apply_widths(font, *widths)
        if weight is None:
            fit_fractional_steps(font, base == "Italic")
            fit_transitions(font, base == "Italic", final=True)
            fit_fractional_steps(font, base == "Italic", reading=True)
        space_letters(font)
        font.save(path)
        font.flavor = 'woff2'
        font.save(path.with_suffix('.woff2'))
        font.close()
