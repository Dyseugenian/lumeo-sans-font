"""Interpolate fitted vertical coordinates at small sizes in variable fonts."""

from functools import lru_cache
import struct

import freetype
from fontTools.ttLib.tables.ttProgram import Program
from install_freetype import VERSION as FREETYPE_VERSION

if ".".join(map(str, freetype.version())) != FREETYPE_VERSION:
    raise RuntimeError("Run python tools/install_freetype.py in the project virtualenv")

# The shared fpgm defines functions 0..139. The prep program leaves the signed
# F2Dot14 weight in storage slot 147. Use fresh slots for the fraction and Y data.
FUNCTION = 140
WEIGHT = 147
FRACTION = 148
FIRST_Y = 149
SIZES = range(9, 33)
WEIGHTS = range(200, 901, 100)
TEXT = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
        "абвгдеёжзийклмнопрстуфхцчшщъыьэюя0123456789%‰")


def normalized(weight):
    """Return the signed F2Dot14 value reported by GETVARIATION."""
    return round((weight - 400) / (300 if weight < 400 else 500) * 16384)


@lru_cache(maxsize=128)
def assemble(source):
    program = Program()
    program.fromAssembly(source)
    return program.getBytecode()


def select(entries, *, size=False):
    """Emit a balanced decision tree indexed by ppem or normalized weight."""
    if len(entries) == 1:
        return entries[0][1]
    mid = len(entries) // 2
    boundary = entries[mid][0]
    if size:
        test = assemble(f"MPPEM[ ] PUSHB[ ] {boundary} LT[ ]")
    else:
        test = assemble(f"PUSHB[ ] {WEIGHT} RS[ ] PUSHW[ ] {normalized(boundary)} LT[ ]")
    return (test + b"\x58" + select(entries[:mid], size=size) +
            b"\x1b" + select(entries[mid:], size=size) + b"\x59")


def install(font):
    """Compute a 0..4096 fraction once per size and define a point interpolator."""
    limits = font["maxp"]
    if limits.maxStorage > FRACTION or limits.maxFunctionDefs > FUNCTION + 1:
        raise ValueError("Check interpolation slots against the shared hint programs")
    intervals = []
    for w in WEIGHTS[:-1]:
        start = normalized(w)
        span = normalized(w + 100) - start
        intervals.append((w, assemble(f"""
            PUSHB[ ] {FRACTION} {WEIGHT} RS[ ]
            PUSHW[ ] {start} SUB[ ]
            PUSHW[ ] 4096 MUL[ ] PUSHW[ ] {span} DIV[ ] WS[ ]
        """)))
    prep = font["prep"].program
    prep.fromBytecode(prep.getBytecode() + select(intervals))

    # Pop the pairs from the end, keeping the next storage index on top.
    # Double a packed word so FLOOR separates the start from its 5-bit
    # delta. Escaped pairs carry the original start as a separate word.
    # The two rounded MULs in the interpolation itself are unchanged.
    function = assemble(f"""
        PUSHB[ ] {FUNCTION} FDEF[ ]
          PUSH[] 1 SUB[] SWAP[]
          DUP[] PUSH[] -30720 LT[] IF[]
            PUSH[] 32000 ADD[] PUSH[] 3 MINDEX[] SWAP[]
          ELSE[]
            PUSH[] 128 MUL[] DUP[] FLOOR[] SWAP[] PUSH[] 2 CINDEX[] SUB[]
            PUSH[] 32 MUL[] PUSH[] 16 SUB[] SWAP[]
            PUSH[] 1 MUL[] PUSH[] 512 ADD[] SWAP[]
          EIF[]
          PUSHB[ ] {FRACTION} RS[ ] MUL[ ] PUSHB[ ] 1 MUL[ ] ADD[ ]
          PUSH[] 2 CINDEX[] SWAP[] WS[]
        ENDF[ ]
    """)
    fpgm = font["fpgm"].program
    fpgm.fromBytecode(fpgm.getBytecode() + function)
    limits.maxFunctionDefs = FUNCTION + 2
    limits.maxStorage = 256


def fit_operator_edges(edges, size, shifts):
    """Keep both sides of a bar together as they round to the pixel grid."""
    entries = [(0, b"")]
    for key, pair in shifts.items():
        weight = int(key)
        if not 300 < weight <= 400 or any(abs(v) > 8 for v in pair):
            raise ValueError("Operator shift outside the reviewed interval")
        # Reflect the lower bar correction about the centre of the slash.
        shifts_y = pair if len(edges) == 2 else pair + [-v for v in reversed(pair)]
        body = b""
        for edge, dy in zip(edges, shifts_y, strict=True):
            if dy:
                body += assemble(" ".join(
                    f"PUSH[] {i} {i} GC[0] PUSH[] {dy} ADD[] SCFS[]" for i in edge))
        entries.append((weight - .5, body))
    if entries[-1][1] or entries != sorted(entries):
        raise ValueError("Operator shifts must be ordered and return to zero")
    return (assemble(f"MPPEM[] PUSH[] {size} EQ[] IF[] SVTCA[0]")
            + select(entries) + assemble("EIF[]"))


def operator_steps(edges, steps):
    """Apply one small correction per transition, sharing one move program."""
    # Leaves push the two edge shifts (biased for PUSHB) and the axis.
    neutral = assemble("PUSH[] 8 8 0")
    sizes = []
    for px in SIZES:
        choices = [(0, neutral)]
        for w, axis, a, b in steps.get(str(px), ()):
            limit = 3 if axis else 6
            if (axis not in (0, 1) or max(abs(a), abs(b)) > limit or
                    not 200 < w <= 900 or w - .5 <= choices[-1][0]):
                raise ValueError(f"Invalid operator adjustment at {px}px, {w}")
            choices.append((w - .5, assemble(f"PUSH[] {a+8} {b+8} {axis}")))
        if choices[-1][1] != neutral:
            raise ValueError("Operator adjustment must return to zero")
        sizes.append((px, select(choices, size=False)))

    def move(points, horizontal=False):
        # The same correction applies to both junctions and outside corners.
        code = "PUSH[] 8 SUB[] "
        for i in points:
            if horizontal:
                code += f"DUP[] PUSH[] {i} SWAP[] SHPIX[] "
            else:
                code += f"DUP[] PUSH[] {i} DUP[] GC[0] ROLL[] ADD[] SCFS[] "
        return assemble(code + "POP[]")

    left, right = ((0, 1, 4, 5), (6, 7, 10, 11)) if len(edges) == 2 else (
        (0, 1, 4, 5, 8, 9), (10, 11, 14, 15, 18, 19))
    horizontal = assemble("SVTCA[1]") + move(right, True) + move(left, True)
    vertical = assemble("SVTCA[0]")
    if len(edges) == 4:
        # Mirror lower bar offsets across the centre of the diagonal.
        vertical += assemble("DUP[] PUSH[] 16 SWAP[] SUB[]") + move(edges[2])
        vertical += assemble("PUSH[] 2 CINDEX[] PUSH[] 16 SWAP[] SUB[]") + move(edges[3])
    vertical += move(edges[1]) + move(edges[0])
    return (assemble(f"MPPEM[] PUSH[] {SIZES.start} GTEQ[] MPPEM[] PUSH[] {SIZES.stop} LT[] AND[] IF[]")
            + select(sizes, size=True) + assemble("IF[]") + horizontal
            + assemble("ELSE[]") + vertical + assemble("EIF[] EIF[]"))


def point_transitions(count, profile):
    """Adjust individual corners at the remaining pixel rounding boundaries."""
    sizes = []
    for px in SIZES:
        choices = [(0, b"")]
        rows = profile.get(str(px), [])
        # A row starts at the first affected sample. Put switches halfway
        # between samples, including the quarter-weight fits on the 4.
        step = .25 if any(row[0] % 1 for row in rows) else 1
        for weight, *moves in rows:
            boundary = weight - step / 2
            if not 200 < weight <= 900 or weight % step or boundary <= choices[-1][0]:
                raise ValueError(f"Invalid transition weight at {px}px")
            code = b""
            touched = set()
            for axis, delta, *points in moves:
                if axis not in (0, 1) or not 0 < abs(delta) <= 8 or not points:
                    raise ValueError(f"Invalid edge correction at {px}px, {weight}")
                code += assemble(f"SVTCA[{axis}]")
                for i in points:
                    if not 0 <= i < count or i in touched:
                        raise ValueError(f"Invalid transition point {i}")
                    touched.add(i)
                    if axis:
                        code += assemble(f"PUSH[] {i} {delta} SHPIX[]")
                    else:
                        code += assemble(f"PUSH[] {i} {i} GC[0] PUSH[] {delta} ADD[] SCFS[]")
            choices.append((boundary, code))
        for w in WEIGHTS:
            if next(code for boundary, code in reversed(choices) if boundary <= w):
                raise ValueError(f"Point adjustment affects named weight {w}")
        sizes.append((px, select(choices)))
    return (assemble(f"MPPEM[] PUSH[] {SIZES.start} GTEQ[] MPPEM[] PUSH[] {SIZES.stop} LT[] AND[] IF[]")
            + select(sizes, size=True) + assemble("EIF[]"))


def interpolation_words(start, delta):
    """Encode a start and delta losslessly, reserving -32768..-30721 for escapes."""
    if -448 <= start <= 1535 and -16 <= delta <= 15:
        return ((start - 512) * 32 + delta + 16,)
    if not -768 <= delta <= 1279:
        raise ValueError(f"Interpolation delta out of range: {delta}")
    return start, delta - 32000


def program_for(gid, count, faces, fallback, *, start=200, sizes_by_weight=None, bars=None):
    """Keep original programs at named weights and outside the tested sizes."""
    weights = range(start, 901, 100)
    if sizes_by_weight is not None and not any(sizes_by_weight[w] for w in weights[:-1]):
        return fallback
    ppems = SIZES
    if sizes_by_weight:
        largest = max((px for w in weights[:-1] for px in sizes_by_weight[w]), default=0)
        ppems = range(SIZES.start, max(SIZES.stop, largest + 1))
    rows = {}
    for weight in weights:
        face = faces[weight]
        for px in ppems:
            face.set_pixel_sizes(0, px)
            face.load_glyph(gid, freetype.FT_LOAD_DEFAULT)
            ys = [y for _, y in face.glyph.outline.points]
            if len(ys) != count:
                raise ValueError(f"Glyph {gid} changed topology at {weight}")
            rows[weight, px] = ys

    # Each horizontal edge has two outside corners and two junctions.
    # Never shift the ends of the stem or the diagonal slash.
    corrections = {}
    if bars:
        edges = {12: ((1, 2, 9, 10), (3, 4, 7, 8)),
                 20: ((1, 2, 17, 18), (3, 4, 15, 16),
                      (5, 6, 13, 14), (7, 8, 11, 12))}[count]
        for key, targets in bars["anchors"].items():
            w = int(key) - 50
            for size, target in targets.items():
                px = int(size)
                radius, *levels = target
                if radius not in (25, 50) or sorted(set(levels)) != levels:
                    raise ValueError(f"Invalid operator bars at {key}, {px} ppem")
                delta = [0] * count
                for edge, y in zip(edges, levels, strict=True):
                    for i in edge:
                        delta[i] = 2*y - rows[w, px][i] - rows[w+100, px][i]
                corrections[w, px] = radius, delta

    # Points that stay level at every size and weight share one fitted value.
    tracks = list(zip(*rows.values(), *(delta for _, delta in corrections.values())))
    unique = list(dict.fromkeys(tracks))
    indices = [tracks.index(track) for track in unique]
    if FIRST_Y + len(indices) > 256 or count > 256:
        raise ValueError(f"Too many points for interpolation in glyph {gid}")
    intervals = []
    skip = assemble("PUSHB[ ] 0")
    step = 25 if corrections else 100
    for weight in range(start, 900, step):
        sizes = []
        for px in ppems:
            if sizes_by_weight is not None and px not in sizes_by_weight[weight]:
                # Consecutive excluded sizes can share the same false branch.
                if not sizes or sizes[-1][1] != skip:
                    sizes.append((px, skip))
                continue
            w = weight - weight % 100
            a, b = rows[w, px], rows[w+100, px]
            if (w, px) in corrections:
                # Fraction runs from 0 to 1 over the full 100-weight interval.
                # Add a triangular displacement peaking at the midpoint. Its
                # two sides are extended to the same endpoints as the base.
                radius, delta = corrections[w, px]
                if abs(weight + step/2 - w - 50) < radius:
                    low = [round((1-50/radius)*d/2) for d in delta]
                    high = [d-x for d, x in zip(delta, low)]
                    if weight >= w+50:
                        low, high = high, low
                    a = [x+y for x, y in zip(a, low)]
                    b = [x+y for x, y in zip(b, high)]
            values = [v for i in indices for v in interpolation_words(a[i], b[i] - a[i])]
            # NPUSHW, word count and big-endian pairs for LOOPCALL.
            pairs = bytes([0x41, len(values)]) + struct.pack(f">{len(values)}h", *values)
            sizes.append((px, pairs + assemble("PUSHB[ ] 1")))
        intervals.append((weight, select(sizes, size=True)))

    # Allow two units of rounding error when a rasterizer normalizes a master.
    minimum = f"PUSHB[ ] {WEIGHT} RS[ ] PUSHW[ ] {normalized(start)} GTEQ[ ] AND[ ]" if start > 100 else ""
    # Rebuilt outlines have no compatible legacy program. Interpolate
    # throughout the interval including its endpoints for these glyphs.
    at_masters = fallback is None
    gate = assemble(f"""
        MPPEM[ ] PUSHB[ ] {SIZES.start} GTEQ[ ]
        MPPEM[ ] PUSHB[ ] {ppems.stop - 1} LTEQ[ ] AND[ ]
        PUSHB[ ] {FRACTION} RS[ ] PUSHB[ ] 2 GT[ ] AND[ ]
        PUSHB[ ] {FRACTION} RS[ ] PUSHW[ ] 4094 LT[ ] AND[ ]
        {minimum}
        IF[ ]
    """)
    if at_masters:
        gate = assemble(f"""
            MPPEM[] PUSH[] {SIZES.start} GTEQ[]
            MPPEM[] PUSH[] {ppems.stop} LT[] AND[] IF[]
        """)
        fallback = b""
    # PUSHB point, slot, RS, SCFS. Leave horizontal positioning to the rasterizer.
    apply = b"".join(bytes((0xB1, i, FIRST_Y + unique.index(track), 0x43, 0x48))
                     for i, track in enumerate(tracks))
    # Leave one flag above the optional pairs, then share the original
    # program between excluded sizes, named instances and out-of-range ppem.
    code = (gate + select(intervals) + assemble("ELSE[ ] PUSHB[ ] 0 EIF[ ] IF[ ] SVTCA[0]")
            + assemble(f"PUSH[] {FIRST_Y + len(indices)} PUSHB[] {len(indices)} {FUNCTION} LOOPCALL[] POP[]")
            + apply + b"\x1b" + fallback + b"\x59")
    if bars:
        code += fit_operator_edges(edges, bars["size"], bars["shifts"])
        code += operator_steps(edges, bars["steps"])
        code += point_transitions(count, bars["transitions"])
    if len(code) > 65535:
        raise ValueError(f"Interpolation exceeds the TrueType program limit for glyph {gid}")
    return code


# The right edge rounds up before the left at 9 ppem in DirectWrite.
# Bounds are half-open F2Dot14 intervals from GETVARIATION. The final
# contour in each upright glyph is its rectangular vertical stem.
STEM_WINDOWS = {"ы": (22, 501, 615), "ф": (36, 3704, 4320)}


# The right edge can also gain a full subpixel across the whole stem at
# once. Stagger the two endpoints over the preceding one or two weights.
# Each entry gives the F2Dot14 crossing and (top, bottom) X shifts in
# 1/64 px, oldest first. Above weight 400 one weight unit spans ~33 ticks.
EDGE_RAMPS = {
    "ы": ((3618, ((2, 0),)), (6029, ((1, 0), (2, 0)))),
    "ф": ((592, ((1, -1), (1, 0))), (6260, ((1, 0), (2, 0)))),
}


def edge_ramp(char, first):
    branches = []
    for crossing, shifts in EDGE_RAMPS[char]:
        for i, pair in enumerate(shifts):
            high = crossing - 33 * (len(shifts) - i - 1)
            moves = " ".join(f"PUSHW[ ] {point} {dx} SHPIX[ ]"
                             for point, dx in enumerate(pair, first + 2) if dx)
            branches.append(assemble(f"""
                PUSHB[ ] {WEIGHT} RS[ ] PUSHW[ ] {high - 33} GTEQ[ ]
                PUSHB[ ] {WEIGHT} RS[ ] PUSHW[ ] {high} LT[ ] AND[ ]
                IF[ ] {moves} EIF[ ]
            """))
    return b"".join(branches)


def align_stem(char, glyph):
    first, low, high = STEM_WINDOWS[char]
    if (glyph.endPtsOfContours[-2:] != [first - 1, first + 3] or
            glyph.coordinates[first][0] != glyph.coordinates[first + 1][0] or
            glyph.coordinates[first + 2][0] != glyph.coordinates[first + 3][0] or
            glyph.coordinates[first + 2][1] <= glyph.coordinates[first + 3][1] or
            glyph.coordinates[first][0] >= glyph.coordinates[first + 2][0]):
        raise ValueError(f"Review the 9 ppem stem in {char}")
    # The left edge moves one 26.6 unit during the earlier overshoot.
    left = assemble(f"""
        PUSHB[ ] {WEIGHT} RS[ ] PUSHW[ ] {low} GTEQ[ ]
        PUSHB[ ] {WEIGHT} RS[ ] PUSHW[ ] {high} LT[ ] AND[ ]
        IF[ ]
          PUSHB[ ] {first} 1 SHPIX[ ]
          PUSHB[ ] {first + 1} 1 SHPIX[ ]
        EIF[ ]
    """)
    return (assemble("MPPEM[ ] PUSHB[ ] 9 EQ[ ] IF[ ] SVTCA[1]") +
            left + edge_ramp(char, first) + assemble("SVTCA[0] EIF[ ]"))


def balance_ve(glyph):
    """Keep the upper counter of upright Cyrillic ve slightly smaller."""
    if list(glyph.endPtsOfContours) != [16, 25, 34]:
        raise ValueError("Review U+0432 counter points")
    # Compare the fitted vertical spans (34-26) and (25-17) in 26.6 px.
    # Move the crossbar by half the excess plus 3/16 px and ease the two bends with it.
    return assemble("""
        MPPEM[ ] PUSHB[ ] 20 GTEQ[ ] MPPEM[ ] PUSHB[ ] 32 LTEQ[ ] AND[ ]
        IF[ ]
          SVTCA[0] PUSHB[ ] 1 SZPS[ ]
          PUSHB[ ] 34 GC[0] PUSHB[ ] 26 GC[0] SUB[ ]
          PUSHB[ ] 25 GC[0] PUSHB[ ] 17 GC[0] SUB[ ] SUB[ ]
          PUSHB[ ] 24 ADD[ ] DUP[ ] PUSHB[ ] 0 GT[ ]
          IF[ ]
            PUSHB[ ] 128 DIV[ ]
            PUSHB[ ] 9 SLOOP[ ]
            NPUSHB[ ] 7 8 9 23 24 25 26 27 28
            PUSHB[ ] 10 CINDEX[ ] SHPIX[ ]
            PUSHB[ ] 128 DIV[ ]
            PUSHB[ ] 4 SLOOP[ ]
            PUSHB[ ] 6 10 22 29
            PUSHB[ ] 5 MINDEX[ ] SHPIX[ ]
          ELSE[ ] POP[ ] EIF[ ]
        EIF[ ]
    """)


# These alternates serve times and uppercase text. Leave the text colon alone.
NUMERIC_SYMBOLS = ("colon.case", "colon.case.tf", "colon.case.ss07", "colon.case.tf.ss07")
# The math alternates are composites too. Keep lowercase operators unchanged.
NUMERIC_SYMBOLS += tuple(
    name + ".case" + suffix
    for name in ("plus", "minus", "equal", "multiply", "divide", "approxequal",
                 "less", "greater", "plusminus", "lessequal", "greaterequal", "notequal")
    for suffix in ("", ".tf")
) + ("endash.case", "emdash.case")
# Twice the lining figure midpoint in DirectWrite at 9–64 ppem.
# Average the alternating overshoot rows at 53–56 to keep the axis monotonic.
DIGIT_HEIGHTS = (6, 7, 8, 9, 9, 10, 10, 11, 12, 13, 13, 14,
                 14, 15, 15, 16, 17, 18, 19, 19, 20, 20, 21, 21,
                 23, 23, 24, 24, 25, 27, 27, 28, 28, 29, 29, 30,
                 30, 32, 32, 33, 33, 34, 34, 35, 36.5, 36.5, 37.5, 37.5,
                 39, 39, 40, 40, 42, 42, 43, 43)


def fit_division_dots(count):
    """Avoid splitting subpixel dots equally between rows at small sizes."""
    half = (count - 4) // 2
    lower = " ".join(map(str, range(4, 4 + half)))
    upper = " ".join(map(str, range(4 + half, count)))
    # Read the upper dot twice, moving it last. The opposite translations
    # keep the midpoint of the two dots fixed on the numeric axis.
    edges = f"PUSHB[ ] {4 + half + 6} GC[0] PUSHB[ ] {4 + half} GC[0]"
    shift = f"""{edges} ADD[ ] PUSHB[ ] 32 MUL[ ]
        DUP[ ] FLOOR[ ] PUSHB[ ] 32 ADD[ ] SWAP[ ] SUB[ ]
        MPPEM[ ] PUSHB[ ] 9 EQ[ ] IF[ ] PUSHB[ ] 64 ADD[ ] EIF[ ]"""
    return assemble(f"""
        NPUSHB[ ] 0 1 2 3
        PUSHB[ ] {4 + half + 6} GC[0] PUSHB[ ] 4 GC[0] ADD[ ]
        PUSHB[ ] 0 GC[0] SUB[ ] PUSHB[ ] 1 GC[0] SUB[ ]
        PUSHB[ ] 32 MUL[ ] PUSHB[ ] 4 SLOOP[ ] SHPIX[ ]
        {edges} SUB[ ] PUSHB[ ] 64 LT[ ]
        MPPEM[ ] PUSHB[ ] 16 LTEQ[ ] AND[ ] IF[ ]
        NPUSHB[ ] {lower} {shift} NEG[ ] PUSHB[ ] {half} SLOOP[ ] SHPIX[ ]
        NPUSHB[ ] {upper} {shift} PUSHB[ ] {half} SLOOP[ ] SHPIX[ ]
        EIF[ ]
    """)


def fit_bars(base, ys, *, minimum=48):
    """Keep a centered hairline visible even when split across two pixel rows."""
    bars = {"minus": (0,), "equal": (0, 4), "equivalent": (0, 4, 8), "endash": (0,), "emdash": (0,),
            "divide": (0,)}
    code = b""
    if base in ("plus", "plusminus"):
        offset = 4 if base == "plusminus" else 0
        if offset:
            code += fit_bars("minus", ys)
        # Four corners and four new junctions share two fitted levels.
        for lo, hi in ((1, 4), (2, 3), (9, 8), (10, 7)):
            a, b = offset+lo, offset+hi
            code += assemble(f"""
                PUSH[] {b} {a} 48 {b} GC[0] PUSH[] {a} GC[0] SUB[]
                SUB[] PUSH[] 0 MAX[] PUSH[] 32 MUL[]
                DUP[] PUSH[] 4 MINDEX[] SWAP[] SHPIX[]
                NEG[] SHPIX[]
            """)
        return code
    for start in bars.get(base, ()):
        bottom, low, high, top = sorted(range(start, start + 4), key=ys.__getitem__)
        assert ys[bottom] == ys[low] < ys[high] == ys[top]
        # Expand each edge by half the deficit (default 0.75 px), if any.
        code += assemble(f"""
            PUSHB[ ] {high} {top} {bottom} {low} {minimum}
            PUSHB[ ] {top} GC[0] PUSHB[ ] {bottom} GC[0] SUB[ ]
            SUB[ ] PUSHB[ ] 0 MAX[ ] PUSHB[ ] 32 MUL[ ]
            DUP[ ] PUSHB[ ] 4 MINDEX[ ] PUSHB[ ] 4 MINDEX[ ]
            PUSHB[ ] 3 MINDEX[ ] NEG[ ] PUSHB[ ] 2 SLOOP[ ] SHPIX[ ]
            PUSHB[ ] 2 SLOOP[ ] SHPIX[ ]
            """)
    return code


def separate_plusminus():
    """Leave one clear pixel row above the minus at small sizes."""
    return assemble("""
        MPPEM[ ] PUSHB[ ] 18 LTEQ[ ] IF[ ]
        PUSHB[ ] 0 1 2 3 1 GC[0] DUP[ ] PUSHB[ ] 24 ADD[ ] FLOOR[ ]
        SWAP[ ] SUB[ ] PUSHB[ ] 4 SLOOP[ ] SHPIX[ ]
        PUSHB[ ] 4 15 1 GC[0] PUSHB[ ] 64 ADD[ ] PUSHB[ ] 4 GC[0]
        SUB[ ] PUSHB[ ] 0 MAX[ ] PUSHB[ ] 2 SLOOP[ ] SHPIX[ ]
        EIF[ ]
    """)


def center_numeric_symbols(font):
    """Fit each composite as a unit, preserving its strokes and internal spacing."""
    glyf = font["glyf"]
    height = glyf["one"].yMax
    fitted = select([(px, assemble(f"PUSHW[ ] {round(h * 64)}"))
                     for px, h in enumerate(DIGIT_HEIGHTS, 9)], size=True)
    for name in NUMERIC_SYMBOLS:
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        shift = round((height - glyph.yMin - glyph.yMax) / 2)
        for part in glyph.components:
            part.y += shift
            part.flags &= ~4  # Do not round the two component offsets separately.
        glyph.recalcBounds(glyf)
        ys = [y for _, y in glyph.getCoordinates(glyf)[0]]
        ids = " ".join(map(str, range(len(ys))))
        # Some italic extrema change indices between masters. Read both
        # candidates so the variable program stays identical at every weight.
        base = name.split(".")[0]
        low = {"multiply": (0, 2), "approxequal": (45, 47)}.get(base, (ys.index(min(ys)),))
        high = {"multiply": (6, 8)}.get(base, (ys.index(max(ys)),))
        if base == "divide" and len(ys) == 30:
            high = (23, 24)

        def extreme(points, op):
            return (
                " ".join(f"PUSHB[ ] {i} GC[0]" for i in points)
                + (f" {op}[ ]" if len(points) == 2 else ""))

        # Translate all points together by (digit height - bottom - top) / 2.
        # GC reads the already fitted component points in 26.6 pixels.
        code = assemble(f"""
            MPPEM[ ] PUSHB[ ] 9 GTEQ[ ] MPPEM[ ] PUSHB[ ] 64 LTEQ[ ] AND[ ] IF[ ]
            SVTCA[0]
        """) + fit_bars(base, ys) + assemble(f"NPUSHB[ ] {ids}") + fitted + assemble(f"""
            {extreme(low, 'MIN')} SUB[ ]
            {extreme(high, 'MAX')} SUB[ ]
            PUSHB[ ] 32 MUL[ ] PUSHB[ ] {len(ys)} SLOOP[ ] SHPIX[ ]
        """)
        if base == "plusminus":
            code += separate_plusminus()
        if base == "divide":
            code += fit_division_dots(len(ys))
        code += assemble("EIF[ ]")
        glyph.program = Program()
        glyph.program.fromBytecode(code)
        limits = font["maxp"]
        limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, len(code))
