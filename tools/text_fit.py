"""Final small-text fitting common to desktop and web, after the weight cap."""
import json

from consistency import AA, shift_points, weight_ramp
from diacritics import fit_marks
from masters import SOURCES
from small_details import details
from small_sizes import CAPS, append
from symbol_fit import positions
from variable import bytecode, set_bytecode
from weight_hints import WEIGHT, WEIGHTS, assemble, normalized, select


def same_drawings(font, italic):
    # Use the same fit on exact copies. Never copy across a change in
    # point order or a distinct advance. Preserve the large-size programs.
    pairs = [
        ("Aring", "uni212B"), ("A", "Alpha"), ("H", "Eta"), ("M", "Mu"),
        ("M", "uni03FA"), ("T", "Tau"), ("Ibreve", "uni1FD8"),
        ("Abreve", "uni1FB8"), ("Amacron", "uni1FB9"), ("Imacron", "uni1FD9"),
        ("Idieresis", "Iotadieresis"), ("uni0401.ss07", "Edieresis.ss07"),
        ("upsilondieresistonos.ss07", "uni1FE3.ss07"),
        ("idieresis", "uni0457"), ("adieresis", "uni04D3"),
        ("abreve", "uni04D1"),
        ("odieresis", "uni04E7"), ("uni0458", "uni03F3"),
        ("udieresis.1", "upsilondieresis"), ("umacron.1", "uni1FE1"),
        ("utilde.1", "uni1FE6"), ("ubreve.1", "uni1FE0"),
        ("gamma", "uni04AF"), ("epsilon", "epsilon1"),
        ("semicolon", "uni037E"), ("uni043C", "m.sc"),
    ]
    if italic:
        pairs.extend([("l", "uni04CF"), ("Idieresis", "uni0407"),
                      ("A", "uni0410"), ("C", "uni0421"), ("O", "uni041E"),
                      ("T", "uni0422"), ("P", "uni0420"), ("X", "uni0425")])
    glyf = font['glyf']
    for src, dst in pairs:
        a, b = glyf[src], glyf[dst]
        if a.isComposite() or b.isComposite():
            continue
        if (a.getCoordinates(glyf)[:2] != b.getCoordinates(glyf)[:2] or
                [f & 1 for f in a.flags] != [f & 1 for f in b.flags] or
                font['hmtx'][src] != font['hmtx'][dst]):
            raise ValueError(f"Review matching outlines of {src} and {dst}")
        if bytecode(a) == bytecode(b):
            continue
        code = assemble("MPPEM[] PUSH[] 9 GTEQ[] MPPEM[] PUSH[] 18 LTEQ[] AND[] IF[]")
        code += bytecode(a) + b'\x1b' + bytecode(b) + b'\x59'
        set_bytecode(b, b'')
        append(font, dst, None, code)


def gate(first, last):
    return (f"MPPEM[] PUSH[] {first} GTEQ[] MPPEM[] PUSH[] {last} LTEQ[] AND[] "
            f"PUSH[] {AA} GETINFO[] AND[]")


def low_weight(weight, stop):
    if weight is None:
        return f"PUSH[] {WEIGHT} RS[] PUSH[] {normalized(stop-.5)} LT[]"
    return f"PUSH[] {int(weight < stop)}"


def colons(font, weight, italic):
    # At 9 ppem the dots in a timestamp land on row boundaries. Center
    # each one on a pixel and bound the diameter without touching spacing.
    for name in ("colon.case", "colon.case.tf", "colon.case.ss07", "colon.case.tf.ss07"):
        square = name.endswith(".ss07")
        half = 4 if square else 12
        ends = [half - 1, 2*half - 1]
        dot = [(-1, -1), (-1, 1), (1, 1), (1, -1)] if square else [
            (0, -1), (-.43, -1), (-1, -.43), (-1, 0), (-1, .43), (-.43, 1),
            (0, 1), (.43, 1), (1, .43), (1, 0), (1, -.43), (.43, -1)]
        def pair(x, y, r):
            if ".tf" in name:
                x = 78
            if italic:
                x -= 9
            return [(round(x + r*u + ((v*r + cy - y)/6 if italic else 0)), round(cy + r*v))
                    for cy in (y, 384 - y) for u, v in dot]
        light = pair(80, 96, 28 if square else 32)
        bold = pair(96, 88, 45 if square else 49)
        body = positions(ends, light, bold, weight)
        append(font, name, ends, assemble(f"{gate(9,9)} IF[] {body} EIF[]"))


# The 1/4 pixel horizontal grid produces much coarser stem steps than
# the RGB grid. Keep the RGB fits intact when balancing vertical edges.
GRAY = "PUSH[] 4096 GETINFO[]"


def fit_shafts(font):
    # Use the left side of each shaft as the reference. Quantize the
    # thickness once so the center stem keeps its own designed thickness.
    for ch, ends, stems in (
            ("шШ", [11], [(0, 11, 1, 2), (4, 3, 5, 6), (8, 7, 9, 10)]),
            ("щЩ", [15], [(0, 15, 1, 2), (4, 3, 5, 6), (8, 7, 9, 10)]),
            ("l|", [3], [(3, 2, 0, 1)]), ("i", [3, 15], [(0, 1, 3, 2)]),
            ("гГ", [5], [(4, 5, 3, 2)]), ("ТT", [7], [(6, 7, 5, 4)]),
            ("т", [7], [(0, 1, 7, 6)]), ("1", [10], [(2, 3, 8, 7)])):
        body = []
        for left, start, right, other in stems:
            if ch in ("1", "гГ", "ТT", "т"):
                # Keep these stems at least two grayscale samples wide.
                # Preserve wider fits, including the 17 ppem Г steps.
                body.append(f"""
                    PUSH[] {right} GC[0] PUSH[] {left} GC[0] SUB[] PUSH[] 32 LT[] IF[]
                      PUSH[] {left} GC[0] PUSH[] 32 ADD[]
                      DUP[] PUSH[] {right} SWAP[] SCFS[] PUSH[] {other} SWAP[] SCFS[]
                    EIF[]
                """)
                continue
            body.append(f"""
                PUSH[] {right} GC[0] PUSH[] {left} GC[0] SUB[]
                PUSH[] 256 MUL[] PUSH[] 32 ADD[] FLOOR[] PUSH[] 16 MUL[]
                PUSH[] 32 MAX[] PUSH[] {left} GC[0] PUSH[] 256 MUL[]
                PUSH[] 32 ADD[] FLOOR[] PUSH[] 16 MUL[]
                DUP[] PUSH[] {left} SWAP[] SCFS[] DUP[] PUSH[] {start} SWAP[] SCFS[] ADD[]
                DUP[] PUSH[] {right} SWAP[] SCFS[] PUSH[] {other} SWAP[] SCFS[]
            """)
        condition = f"{gate(9, 18)} {GRAY} AND[]"
        code = assemble(f"{condition} IF[] PUSH[] 1 SZPS[] SVTCA[1] "
                        + " ".join(body) + " EIF[]")
        for c in ch:
            append(font, font.getBestCmap()[ord(c)], ends, code)


def dot_height(px, values, weight):
    """Push the common bottom of the dot in 26.6 pixels above the baseline."""
    if len(values) != len(WEIGHTS):
        raise ValueError(f"Expected one dot height per master at {px} ppem")
    if weight is not None:
        return assemble(f"PUSH[] {values[WEIGHTS.index(max(200, weight))]}")

    # The final interval can end halfway between masters at the weight cap.
    # Above the cap the static rows repeat its height.
    cap = dict(CAPS).get(1 if px == 9 else px, 900)
    choices = []
    for start, y, z in zip(WEIGHTS, values, values[1:]):
        if y == z:
            code = assemble(f"PUSH[] {y}")
        else:
            if start >= cap:
                raise ValueError(f"Dot moves above the weight cap at {px} ppem")
            fraction = weight_ramp(None, start, min(start + 100, cap))
            code = assemble(f"PUSH[] {y} {z-y} {fraction} MUL[] ADD[]")
        if not choices or choices[-1][1] != code:
            choices.append((start, code))
    return select(choices)


def fit_dots(font, weight, italic):
    """Align each pair without changing the dot diameter or either stem."""
    heights = json.loads((SOURCES / "hinting/dot-heights.json").read_text("utf8"))
    if italic:
        heights["i"].update(heights["i.italic"])
    for pair in (("i", "j"), ("uni0456", "uni0458"), ("i.ss07", "j.ss07")):
        rows = heights[pair[0]]
        sizes = [(px, dot_height(px, rows[str(px)], weight)) for px in range(9, 33)]
        for name, first in zip(pair, (4, 13)):
            # Each second contour starts at its lower edge. At display sizes
            # use the shared design height before independent grid rounding.
            last = first + (3 if name.endswith(".ss07") else 11)
            display = assemble(f"PUSH[] {first} GC[1]")
            code = assemble(f"MPPEM[] PUSH[] 9 GTEQ[] PUSH[] {AA} GETINFO[] AND[] "
                            "IF[] PUSH[] 1 SZPS[] SVTCA[0]")
            code += select([*sizes, (33, display)], size=True)
            code += assemble(f"PUSH[] {first} GC[0] SUB[] "
                             f"{shift_points(*range(first, last + 1))} POP[] EIF[]")
            append(font, name, [first - 1, last], code)


def text_bars(font, weight):
    # An independent upper- and lower-edge fit could shift both bars
    # a row at once. Anchor the text axis once per ppem, with a 1/16 px
    # bias to stagger the two edge crossings. Leave case forms alone.
    centers = (160, 224, 224, 256, 256, 272, 272, 304, 304, 336)
    distances = (64, 64, 64, 96, 96, 104, 104, 120, 120, 128)
    for name in ("equal", "minus", "hyphen", "endash", "emdash"):
        double = name == "equal"
        top, bottom = (1, 0) if double else (0, 1)
        guard = gate(9, 18)
        if name == "minus":
            guard += f" MPPEM[] PUSH[] 10 EQ[] {low_weight(weight, 301)} AND[] NOT[] AND[]"
        code = assemble(f"{guard} IF[] PUSH[] 1 SZPS[] SVTCA[0]")
        code += select([(px, assemble(f"PUSH[] {y+4+d} {y+4-d}" if double
                                     else f"PUSH[] {228 if px in (12,13) else y+4}"))
                        for px, (y, d) in enumerate(zip(centers, distances), 9)], size=True)
        code += assemble(f"""
            PUSH[] {top} GC[0] PUSH[] {bottom} GC[0] SUB[]
            PUSH[] 32 MUL[] PUSH[] 16 MAX[]
        """)
        for start in ([4, 0] if double else [0]):
            for pt in range(4):
                op = "ADD" if (pt in (1, 2)) == double else "SUB"
                code += assemble(f"PUSH[] {start+pt} PUSH[] 3 CINDEX[] PUSH[] 3 CINDEX[] {op}[] SCFS[]")
            code += assemble("SWAP[] POP[]")
        append(font, name, [3, 7] if double else [3], code + assemble("POP[] EIF[]"))


def hryvnia(font, weight, italic):
    first = 22 if italic else 24
    # Hold two slim crossbars either side of a visible channel, retaining
    # the sloped ends and a little overlap with both halves of the curl.
    code = assemble(f"{gate(9,11)} IF[] PUSH[] 1 SZPS[] SVTCA[0]")
    axis = f"PUSH[] {WEIGHT} RS[]" if weight is None else f"PUSH[] {normalized(max(200,weight))}"
    span = normalized(700) - normalized(200)
    code += assemble(f"""
        {axis} PUSH[] {normalized(200)} SUB[] PUSH[] 0 MAX[]
        PUSH[] {span} MIN[] PUSH[] {span} DIV[] PUSH[] 16 MUL[] PUSH[] 16 ADD[]
        MPPEM[] PUSH[] 9 EQ[] IF[] PUSH[] 210 ELSE[] PUSH[] 278 EIF[]
    """)
    for j, d in enumerate((1, 1, 1, 1, -1, -1, -1, -1)):
        code += assemble(f"""
            PUSH[] {first+j} PUSH[] 2 CINDEX[] PUSH[] {d*61} ADD[]
            PUSH[] 4 CINDEX[] {'ADD' if j%4>=2 else 'SUB'}[] SCFS[]
        """)
    append(font, "uni20B4", [21, 25, 29, 51] if italic else [23, 27, 31, 52],
           code + assemble("POP[] POP[] EIF[]"))


def fit_bowl_details(font, weight, italic):
    """Increase clearance at the joins while preserving the fitted stroke weight."""
    cmap = font.getBestCmap()

    def fit(char, ends, first, body):
        append(font, cmap[ord(char)], ends, assemble(f"""
            MPPEM[] PUSH[] {first} GTEQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
            PUSH[] 1 SZPS[] SVTCA[0] {body} EIF[]
        """))

    def span(top, bottom):
        return f"PUSH[] {top} GC[0] PUSH[] {bottom} GC[0] SUB[]"

    def shortfall(top, bottom, units, limit):
        # Convert design units (2048/em) to 26.6 pixels, then cap the target.
        return (f"MPPEM[] PUSH[] {2*units} MUL[] PUSH[] {limit} MIN[] "
                f"{span(top, bottom)} SUB[]")

    shift = shift_points

    # Check в after interpolation and all master-specific fitting. Earlier
    # upright corrections can already have opened the lower bowl. Move the
    # bar only by half the remaining difference, keeping its thickness.
    # At 16–17 ppem thin strokes need more clearance at the rounding
    # boundary. Ease back to 8/64 px by Regular, then use 16/64 above 17.
    fit("в", [16, 25, 34], 16, f"""
        {span(34, 26)} {span(25, 17)} SUB[]
        MPPEM[] PUSH[] 17 LTEQ[] IF[]
            PUSH[] 44 36 {weight_ramp(weight, 250, 400)} MUL[] SUB[]
        ELSE[] PUSH[] 16 EIF[]
        ADD[] PUSH[] 0 MAX[] PUSH[] 128 DIV[] PUSH[] 48 MIN[]
        {shift(7, 8, 9, 23, 24, 25, 26, 27, 28)}
        PUSH[] 32 MUL[] {shift(6, 10, 22, 29)} POP[]
    """)

    # Ease g in from 450 to 650. Split the gap between the bowl and the
    # return so the tip still curls up. Leave the counter and descender fixed.
    if weight is None:
        lo, hi = normalized(450), normalized(650)
        factor = (f"PUSH[] {WEIGHT} RS[] PUSH[] {lo} SUB[] PUSH[] 0 MAX[] "
                  f"PUSH[] {hi-lo} DIV[] PUSH[] 64 MIN[]")
    else:
        factor = f"PUSH[] {round(64 * max(0, min(1, (weight - 450) / 200)))}"
    fit("g", [39, 55] if italic else [37, 53], 16, f"""
        {shortfall(18, 5, 128, 144)}
        {span(9, 0)} PUSH[] 16 MUL[] MIN[] PUSH[] 44 MIN[] PUSH[] 0 MAX[]
        {factor} MUL[]
        DUP[] PUSH[] 26 MUL[] {shift(17, 18, 19)} PUSH[] 32 MUL[] {shift(16, 20)} POP[]
        NEG[] DUP[] PUSH[] 38 MUL[] {shift(4, 5, 6)} PUSH[] 32 MUL[] {shift(3)} POP[]
        PUSH[] 27 MUL[] {shift(7, 8, 9, 10)} PUSH[] 32 MUL[] {shift(11)} POP[]
    """)

    # Trim the underside of б only where its flag is thicker than the
    # top of the bowl. Taper to zero before the left join and the tip.
    crown = 30 if italic else 29
    fit("б", [37, 53] if italic else [36, 52], 19, f"""
        {shortfall(20, crown, 156, 180)}
        {span(11, 20)} {span(crown, crown + 16)} SUB[] PUSH[] 48 MUL[] MIN[]
        {span(11, 20)} PUSH[] 13 MUL[] MIN[] PUSH[] 41 MIN[] PUSH[] 0 MAX[]
        {shift(18, 19)} PUSH[] 32 MUL[] {shift(17, 20)} POP[]
    """)

    # Where the fitted flag is lighter than the bowl, strengthen its outer
    # curve only. Preserve the gap below, the tip and at least 3/4 of its
    # rise. ExtraLight needs the original fit for a clean RGB opening.
    append(font, "uni0431", [37, 53] if italic else [36, 52], assemble(f"""
        {gate(14, 21)} IF[]
            PUSH[] 1 SZPS[] SVTCA[0]
            {span(crown, crown + 16)} {span(11, 20)} SUB[]
            {span(15, 11)} PUSH[] 16 MUL[] MIN[] PUSH[] 12 MIN[] PUSH[] 0 MAX[]
            {weight_ramp(weight, 200, 300)} MUL[]
            {shift(10, 11, 12)} PUSH[] 32 MUL[] {shift(9, 13)} POP[]
        EIF[]
    """))

    # Expose each end of Ф independently. Keep at least 228 design units
    # at a heavy join and leave lighter joins and both counters untouched.
    def join(gap, thickness, edge, shoulders, direction):
        return f"""
            {shortfall(*gap, 209, 310)}
            {span(*thickness)} MPPEM[] PUSH[] 456 MUL[] SUB[] MIN[]
            {span(*thickness)} PUSH[] 7 MUL[] MIN[] PUSH[] 46 MIN[] PUSH[] 0 MAX[]
            {direction} {shift(*edge)} PUSH[] 32 MUL[] {shift(*shoulders)} POP[]
        """

    top = join((37, 8), (8, 27), (7, 8, 9, 10), (6, 11), "NEG[]")
    bottom = join((0, 36), (18, 0), (0, 1, 16, 17), (2, 15), "")
    fit("Ф", [17, 35, 39], 16, top + bottom)


def fit_text(font, weight, italic):
    fit_marks(font)
    colons(font, weight, italic)
    if not italic:
        fit_shafts(font)
    text_bars(font, weight)
    hryvnia(font, weight, italic)
    details(font, weight, italic)
    fit_dots(font, weight, italic)
    same_drawings(font, italic)
    fit_bowl_details(font, weight, italic)
