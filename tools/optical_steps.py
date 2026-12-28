"""Stable placement of small marks and variable midpoint transitions."""
import json
import struct
from functools import lru_cache

import freetype as ft

from consistency import AA
from detail_fit import interpolate, move_groups, static_moves, validate_points
from masters import SOURCES
from mono_hints import MONO
from small_marks import fit_small_marks
from small_sizes import append
from symbol_fit import fit_symbols
from text_fit import fit_text
from weight_hints import WEIGHT, assemble, normalized


# Blend jumps between two reviewed positions. Short windows end at the
# midpoint. Full windows keep both named weights and smooth the midpoint.
WINDOWS = {
    "Regular": {
        (300, 350): {14: "б"},
        (500, 550): {9: "§", 10: "~§", 11: "~§°", 12: "~", 13: "?~", 14: "s"},
        (600, 650): {9: "ij§", 10: "8g§вз", 11: "з", 12: "&?[]§°~", 13: "[]", 14: "?~→¾"},
        (700, 750): {10: "?®", 11: "?gДв", 13: "&", 14: "?"},
        (800, 850): {13: "¾", 14: "↕"},
        (500, 600): {15: "₹?"},
        # Blend the fitted bowl and lower bar of ₽ across the weights where
        # their row changes coincide. Retain the named styles at both ends.
        (600, 700): {15: "б←→?~¾", 22: "₽", 24: "₽", 26: "₽"},
        (700, 800): {15: "☆?∈в←", 20: "₽"},
        (800, 900): {15: "↕"},
    },
    "Italic": {
        (228, 245): {14: "Й"},
        (550, 600): {14: "4"},
        (300, 350): {13: "б", 15: "б"},
        (400, 450): {13: "б", 15: "б"},
        (600, 650): {9: "ij", 12: "~[]", 13: "[]"},
        (600, 700): {14: "¾"},
        (700, 750): {10: "®", 11: "®ж", 12: "9я", 13: "®"},
        (800, 850): {13: "¾", 14: "↕"},
        (500, 600): {15: "₹"},
        (700, 800): {15: "☆"},
        (800, 900): {15: "↕"},
    },
}

# Several edges can hit the same raster row in a single weight step.
# Stagger their rounding by less than half a 26.6 unit. The stride and
# starting phase are calibrated across the full 100-weight interval.
ROUNDING_15 = {"☆": (11, 0), "₹": (5, 0), "∈": (8, 45),
               "←": (41, 0), "→": (45, 0), "~": (5, 0)}


def gate(px):
    return f"MPPEM[] PUSH[] {px} EQ[] PUSH[] {AA} GETINFO[] AND[]"


def shifted_points(data, moves):
    points = list(struct.iter_unpack(">hh", data))
    for first, stop, dx, dy in moves:
        if not 0 <= first < stop <= len(points) or max(abs(dx), abs(dy)) > 40:
            raise ValueError("Review small-size cap correction")
        for i in range(first, stop):
            x, y = points[i]
            points[i] = x + dx, y + dy
    return points


def blend_steps(font, face, slope, targets):
    """Sample the completed uncapped fit in the current build, by final glyph ID."""
    cmap = font.getBestCmap()
    if slope == "Italic":
        # The two top strokes of M and the top of T in the trademark
        # cross a sample boundary together. Stagger them by 1/64 pixel.
        moves = []
        for high, points in [(554, [4, 5]), (557, [7, 8])]:
            moves.append(assemble(f"""
                PUSH[] {WEIGHT} RS[] PUSH[] {normalized(high - .5)} LT[] IF[]
                PUSH[] {points[0]} {points[1]} -1 PUSH[] 2 SLOOP[] SHPIX[] EIF[]
            """))
        append(font, cmap[ord("™")], [12, 20], assemble(f"""
            {gate(10)} PUSH[] {WEIGHT} RS[] PUSH[] {normalized(549.5)} GTEQ[] AND[]
            IF[] PUSH[] 1 SZPS[] SVTCA[0]
        """) + b"".join(moves) + assemble("EIF[]"))
    # Sample just above each midpoint to avoid rounding to the lower
    # master. At 750 and 10 ppem the final cap fit is the upper endpoint.
    for (start, weight), sizes in WINDOWS[slope].items():
        # Italic threequarters at 14 ppem flickers on both sides of
        # 650. Interpolate the whole interval between the named styles.
        endpoint = weight + .125 if weight % 100 else weight
        low, high = normalized(start), normalized(weight)
        for px, chars in sizes.items():
            rows = []
            for w in (start, endpoint):
                face.set_var_design_coords([w])
                face.set_pixel_sizes(0, px)
                row = {}
                for c in chars:
                    gid = font.getGlyphID(cmap[ord(c)])
                    if px == 10 and weight == 750 and w > weight:
                        data = targets[px][gid]
                        data, edits = data if isinstance(data, tuple) else (data, {})
                        points = shifted_points(data, edits.get("gray", []))
                    else:
                        face.load_glyph(gid, ft.FT_LOAD_NO_AUTOHINT)
                        points = face.glyph.outline.points
                    row[c] = points
                rows.append(row)
            for c in chars:
                code = [f"""
                    {gate(px)}
                    PUSH[] {WEIGHT} RS[] PUSH[] {low+1} GT[] AND[]
                    PUSH[] {WEIGHT} RS[] PUSH[] {high} LT[] AND[] IF[]
                    PUSH[] 1 SZPS[] SVTCA[0]
                    PUSH[] {WEIGHT} RS[] PUSH[] {low} SUB[]
                    PUSH[] 4096 MUL[] PUSH[] {high-low} DIV[]
                """]
                # At 15 ppem smooth both axes, including the approach
                # to the light italic б midpoints. The membership sign
                # already has a continuous horizontal fit.
                both = (c == "®" and px == 10) or (px == 15 and c != "∈")
                for axis in ((1, 0) if both else (1,)):
                    code.append(f"SVTCA[{1-axis}]")
                    for i, (u, v) in enumerate(zip(rows[0][c], rows[1][c], strict=True)):
                        a, b = u[axis], v[axis]
                        if c == "Й":
                            # Only the breve jumps. Support the middle of its
                            # arc while it crosses the row between 236 and 237.
                            if i < 28:
                                continue
                            lift = -8 if i in (28, 29, 44) else 8 if i in (35, 36, 37) else 0
                            a, b = a + lift, b + lift
                        code.append(f"PUSH[] {i} {a} {b-a} PUSH[] 4 CINDEX[] MUL[]")
                        if px == 15 and c in ROUNDING_15:
                            stride, phase = ROUNDING_15[c]
                            bias = (stride * i + phase) % 63 - 31
                            code.append(f"PUSH[] {bias} ADD[]")
                        code.append("PUSH[] 1 MUL[] ADD[] SCFS[]")
                code.append("POP[] EIF[]")
                name = cmap[ord(c)]
                program = assemble(" ".join(code))
                ends = {"Й": [27, 44], "4": [9, 15]}.get(c)
                append(font, name, ends, program)
                if c == "4":
                    # The tabular form shares the same vertical coordinates.
                    append(font, name + ".tf", ends, program)


def membership_shift(i):
    """Center ∈ at 4.5 px and bring its outer bars onto full rows."""
    # Taper the adjustment around each arc, leaving the middle stroke
    # level. A slight asymmetry keeps both edges from snapping at once.
    if i <= 42:
        t = max(0, min(1, (41 - i) / 34))
    elif i <= 85:
        t = -max(0, min(1, (i - 44) / 34))
    else:
        t = max(-1, min(1, (i - 107) / 17))
    return 7 + round(t * (27 if t > 0 else 24))


def stable_marks(font):
    """Fit each horizontal bar to its own row while retaining stroke contrast."""
    cmap = font.getBestCmap()
    for c, sizes, ends in [
        ("₹", (9, 10, 11, 14), [3, 28, 32]),
        ("₸", (12, 13), [3, 7, 11]),
        ("*", (9, 10, 11), [17]),
        ("℉", (11, 14), [15, 31, 41]),
        ("∈", (13,), [128]),
    ]:
        for px in sizes:
            top = {9: 384, 10: 448, 11: 512, 12: 512, 13: 576, 14: 640}[px]
            # Distances in 26.6 pixels. The designed rupee top is 1386
            # units at 2048 UPM. Keep its bowl aligned with the fitted bars.
            lift = {"*": 31, "₹": top - round(1386 * px / 32)}.get(c, 0)
            code = [f"{gate(px)} IF[] PUSH[] 1 SZPS[] SVTCA[0]"]
            for i in range(ends[-1]+1):
                dy = membership_shift(i) if c == "∈" else lift
                expr = f"PUSH[] {i} GC[1] PUSH[] {dy} ADD[]"
                if c == "₹":
                    # The top and middle bars share the same right edge.
                    gap = 128 if px < 14 else 192
                    if i in (0, 3):
                        expr = f"PUSH[] {top-gap}"
                    elif i in (1, 2):
                        expr = f"PUSH[] {top-gap} PUSH[] 0 GC[1] PUSH[] 1 GC[1] SUB[] SUB[]"
                    elif i in (4, 27, 28):
                        expr = "PUSH[] 0"
                    elif i in (16, 17, 18, 29, 32):
                        expr = f"PUSH[] {top}"
                elif c == "₸":
                    # Keep enough clearance for the heavy styles.
                    y = top if i >= 8 else top - 128
                    expr = f"PUSH[] {0 if i in (1, 2) else y}"
                    if i in (5, 6, 9, 10):
                        expr += " PUSH[] 8 GC[1] PUSH[] 9 GC[1] SUB[] PUSH[] 79 MIN[] SUB[]"
                code.append(f"PUSH[] {i} {expr} SCFS[]")
            code.append("EIF[]")
            append(font, cmap[ord(c)], ends, assemble(" ".join(code)))


def anchor_quotes(font, italic, weight):
    cmap = font.getBestCmap()
    # Match the top and baseline of paired quotes instead of switching
    # between a top anchor and a bottom anchor as the weight increases.
    for c in "\"'‘“”′″" + ("’„,;" if italic else ""):
        for px, bottom, top in [(9, 266, 448), (10, 320, 528), (11, 320, 528)]:
            if c in "′″":
                if px != 9:
                    continue
                bottom = 276
            if c in "„,;":
                offset = 384 if px < 11 else 448
                bottom, top = bottom - offset, top - offset
            ends = [3, 7] if c in "\"“”„″" else [3]
            coords = [bottom, top, top, bottom] * len(ends)
            body = " ".join(f"PUSH[] {i} {y} SCFS[]" for i, y in enumerate(coords))
            if not italic and c in "\"'‘“" and px < 11:
                # These shapes already have per-weight adjustments. Translate
                # by one grayscale sampling step, including a component only
                # when its single quote has not already been aligned.
                test = ("1 GC[0] PUSH[] 440 LT[]" if px == 9 else
                        "0 GC[0] PUSH[] 316 GTEQ[] PUSH[] 1 GC[0] PUSH[] 520 GT[] AND[]")
                ids = " ".join(map(str, range(len(coords))))
                shift = 16 if px == 9 else -16
                body = (f"PUSH[] {test} IF[] PUSH[] {ids} {shift} "
                        f"PUSH[] {len(coords)} SLOOP[] SHPIX[] EIF[]")
            # Semicolon shares the comma contour, followed by its dot.
            if c == ";":
                ends = [3, 15]
            append(font, cmap[ord(c)], ends, assemble(
                f"{gate(px)} IF[] PUSH[] 1 SZPS[] SVTCA[0] {body} EIF[]"))

    if not italic:
        # Separate the left quotes gradually above Medium. An abrupt
        # change here makes the heavy pair close at the middle RGB phase.
        groups = [[1, 0, 1, 2, 3], [1, 4, 5, 6, 7]]
        if weight is None:
            spread = interpolate([(550, [0, 0]), (700, [-12, 12])]) + move_groups(groups)
        else:
            dx = min(12, max(0, (weight - 550) * 12 // 150))
            spread = static_moves(groups, [-dx, dx])
        if spread:
            append(font, "quotedblleft", [3, 7],
                   assemble(f"{gate(9)} IF[] PUSH[] 1 SZPS[]") + spread + assemble("EIF[]"))


@lru_cache(maxsize=1)
def clearances():
    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"Duplicate clearance key {key!r}")
            result[key] = value
        return result

    source = SOURCES / "hinting/clearances.json"
    return json.loads(source.read_text("utf8"), object_pairs_hook=unique)


def clearance_moves(char, size, ends, moves):
    for axis, shift, *points in moves:
        if axis not in (0, 1) or abs(shift) > 64 or min(points) < 0 or max(points) > ends[-1]:
            raise ValueError(f"Review {char} clearance at {size}")
    return static_moves([[a, *ids] for a, v, *ids in moves], [v for a, v, *ids in moves])


def mono_joins(char, profile, weight):
    """Keep one-bit joins intact only where an edge crosses a pixel center.

    Rows contain the first weight, exclusive upper bound and point shifts
    in 1/64 px. Thin uses the same small drawing as ExtraLight.
    """
    body = []
    for size, rows in profile.get("mono_ranges", {}).items():
        if not 9 <= int(size) <= 18:
            raise ValueError(f"Review {char} monochrome size {size}")
        end = 200
        for lo, hi, *moves in rows:
            if not (end <= lo < hi <= 901 and moves):
                raise ValueError(f"Review {char} weight range at {size}")
            end = hi
            if weight is not None and not lo <= max(200, weight) < hi:
                continue
            guard = f"MPPEM[] PUSH[] {int(size)} EQ[]"
            if weight is None:
                guard += (f" PUSH[] {WEIGHT} RS[] PUSH[] {normalized(lo - .5)} GTEQ[] AND[]"
                          f" PUSH[] {WEIGHT} RS[] PUSH[] {normalized(hi - .5)} LT[] AND[]")
            body.append(assemble(f"{guard} IF[]"))
            body.append(clearance_moves(char, size, profile["ends"], moves))
            body.append(assemble("EIF[]"))
    if not body:
        return b""
    return assemble(f"{MONO} IF[] PUSH[] 1 SZPS[]") + b"".join(body) + assemble("EIF[]")


def open_details(font, slope, profiles, weight):
    """Apply the same small optical shifts after size and weight dispatch."""
    cmap = font.getBestCmap()
    for char, profile in profiles[slope].items():
        ends = profile["ends"]
        body = []
        for size, modes in profile.get("sizes", {}).items():
            body.append(assemble(f"MPPEM[] PUSH[] {int(size)} EQ[] IF[]"))
            for mode, moves in modes.items():
                if mode == "gray":
                    condition = f"PUSH[] {AA} GETINFO[]"
                elif mode == "mono":
                    # Match the monochrome-only guard in mono_hints.
                    condition = MONO
                else:
                    raise ValueError(mode)
                body.append(assemble(condition + " IF[] PUSH[] 1 SZPS[]"))
                body.append(clearance_moves(char, size, ends, moves))
                body.append(assemble("EIF[]"))
            body.append(assemble("EIF[]"))
        code = b"".join(body) + mono_joins(char, profile, weight)
        if code:
            append(font, cmap[ord(char)], ends, code)


@lru_cache(maxsize=1)
def digit_spacing():
    return json.loads((SOURCES / "hinting/digits-9.json").read_text("utf8"))


def fit_digits(font, italic, weight):
    """Keep adjacent figures separate at 9 ppem without changing advances."""
    if weight is not None and weight <= 300:
        return
    profiles = digit_spacing()
    slope = "Italic" if italic else "Regular"
    for name, (ends, points, shifts) in (profiles["Shared"] | profiles[slope]).items():
        # Signed horizontal shifts in 1/64 px, from Light through Bold.
        groups = [[1, *ids] for ids in points]
        seen = set()
        for ids in points:
            validate_points(1, ids, ends[-1] + 1, seen)
        rows = list(zip(range(300, 701, 100), shifts, strict=True))
        if any(len(row) != len(groups) for row in shifts) or any(shifts[0]):
            raise ValueError(f"Review 9 px spacing for {name}")
        guard = gate(9)
        if weight is None:
            guard += f" PUSH[] {WEIGHT} RS[] PUSH[] {normalized(300)+1} GT[] AND[]"
            moves = interpolate(rows) + move_groups(groups)
        else:
            moves = static_moves(groups, dict(rows)[min(weight, 700)])
        if name == "one":
            # Use the scaled master thickness instead of snapping the foot
            # to a full pixel at Regular. The Light fit ends at 31/64 px,
            # one unit below the scaled outline. Bold reaches one full row.
            moves += assemble("SVTCA[0] " + " ".join(
                f"PUSH[] {i} 1 GC[1] PUSH[] 1 SUB[] PUSH[] 64 MIN[] SCFS[]" for i in (1, 2, 8, 9)))
        if moves:
            append(font, name, ends,
                   assemble(f"{guard} IF[] PUSH[] 1 SZPS[]") + moves + assemble("EIF[]"))


def finish_details(font, italic, weight):
    anchor_quotes(font, italic, weight)
    open_details(font, "Italic" if italic else "Regular", clearances(), weight)
    fit_symbols(font, italic, weight)
    fit_digits(font, italic, weight)
    fit_text(font, weight, italic)
    fit_small_marks(font, weight, italic)
