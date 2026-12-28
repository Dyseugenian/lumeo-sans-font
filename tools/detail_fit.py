"""Fit small openings, strokes and gaps after the shared grid fit."""

from collections import defaultdict
import json

from consistency import AA
from masters import SOURCES
from small_sizes import append
from weight_hints import WEIGHT, assemble, normalized, select


def shift(axis, points, delta):
    indices = " ".join(map(str, points))
    return assemble(f"SVTCA[{axis}] PUSH[] {indices} {delta} PUSH[] {len(points)} SLOOP[] SHPIX[]")


def static_moves(groups, values):
    batches = defaultdict(list)
    for (axis, *points), delta in zip(groups, values, strict=True):
        if delta:
            batches[axis, delta].extend(points)
    return b"".join(shift(axis, points, delta) for (axis, delta), points in batches.items())


def interpolate(rows, weight=None):
    """Leave start/delta pairs below a common 26.6 fraction on the stack."""
    axis = f"PUSH[] {WEIGHT} RS[]" if weight is None else f"PUSH[] {normalized(weight)}"
    choices = []
    for (lo, start), (hi, end) in zip(rows, rows[1:]):
        if weight is not None and not lo <= weight < hi:
            continue
        span = normalized(hi) - normalized(lo)
        values = []
        # The last pair pushed belongs to the first point group. Bias signed
        # values by 128 so the entire row fits in one compact byte push.
        for a, b in zip(reversed(start), reversed(end), strict=True):
            values.extend((128 + a, 128 + b - a))
        if not all(0 <= x <= 255 for x in values):
            raise ValueError("Detail fit exceeds the signed byte range")
        choices.append((lo - .5, assemble(f"""
            PUSH[] {" ".join(map(str, values))}
            {axis} PUSH[] {normalized(lo)} SUB[]
            PUSH[] 0 MAX[] PUSH[] {span} MIN[] PUSH[] {span} DIV[]
        """)))
    return select(choices) + assemble("PUSH[] 1")


def move_groups(groups):
    # Compute start + fraction * delta once per group. Keep the fraction
    # on top after each SHPIX. Shift existing fitted points, never advances.
    code = b""
    for axis, *points in groups:
        code += assemble(f"""
            SVTCA[{axis}]
            PUSH[] 2 MINDEX[] PUSH[] 128 SUB[] PUSH[] 2 CINDEX[] MUL[]
            PUSH[] 3 MINDEX[] PUSH[] 128 SUB[] ADD[]
            PUSH[] {" ".join(map(str, points))} PUSH[] {len(points)+1} MINDEX[]
            PUSH[] {len(points)} SLOOP[] SHPIX[]
        """)
    return assemble("IF[]") + code + assemble("POP[] EIF[]")


def transitions(steps, count, stride=1):
    """Apply small residual corrections between samples, preserving every anchor."""
    choices = [(0, b"")]
    for w, *moves in steps:
        boundary = w - stride / 2
        if not 200 < w <= 900 or w % stride or boundary <= choices[-1][0]:
            raise ValueError(f"Invalid detail transition at {w}")
        code = b""
        touched = set()
        for axis, delta, *points in moves:
            if not 0 < abs(delta) <= 12:
                raise ValueError(f"Invalid detail correction at {w}")
            validate_points(axis, points, count, touched)
            code += shift(axis, points, delta)
        choices.append((boundary, code))
    for w in range(200, 901, 50):
        if next(code for start, code in reversed(choices) if start <= w):
            raise ValueError(f"Detail correction changes anchor {w}")
    return select(choices)


def validate_points(axis, points, count, touched):
    if axis not in (0, 1) or not points:
        raise ValueError("Invalid detail point group")
    for i in points:
        if not 0 <= i < count or (axis, i) in touched:
            raise ValueError(f"Invalid or duplicate detail point {i}")
        touched.add((axis, i))


def program(record, weight, *, interpolate_static=False):
    groups = record["groups"]
    count = record["ends"][-1] + 1
    touched = set()
    for axis, *points in groups:
        validate_points(axis, points, count, touched)
    sizes = {int(px): knots for px, knots in record["sizes"].items()}
    steps = {int(px): rows for px, rows in record.get("steps", {}).items()}
    quarters = {int(px): rows for px, rows in record.get("quarters", {}).items()}
    if not (9 <= min(sizes) <= max(sizes) <= 18 and
            (steps.keys() | quarters.keys()) <= sizes.keys()):
        raise ValueError("Detail fit outside reviewed sizes")
    main, extra, fine = [], [], []
    for px in range(min(sizes), max(sizes) + 1):
        body = b""
        if px in sizes:
            rows = sorted((int(w), v) for w, v in sizes[px].items())
            if (rows[0][0] != 200 or rows[-1][0] != 900 or
                    any(len(v) != len(groups) for _, v in rows)):
                raise ValueError(f"Incomplete detail profile at {px}px")
            if weight is None:
                body = interpolate(rows)
            else:
                anchor = max(200, weight)
                values = dict(rows).get(anchor)
                if values is not None:
                    body = static_moves(groups, values)
                elif interpolate_static:
                    # Keep interpreter rounding between sparse anchors without
                    # adding breakpoints to the variable curve.
                    body = interpolate(rows, anchor) + move_groups(groups)
        elif weight is None:
            body = assemble("PUSH[] 0")
        main.append((px, body))
        if weight is None and steps:
            extra.append((px, transitions(steps.get(px, ()), count)))
        if weight is None and quarters:
            # Each recorded start is the first affected quarter weight.
            # Place the switch halfway between adjacent samples.
            fine.append((px, transitions(quarters.get(px, ()), count, .25)))
    if not any(code for _, code in main):
        return b""
    gate = assemble(f"""
        MPPEM[] PUSH[] {min(sizes)} GTEQ[] MPPEM[] PUSH[] {max(sizes)} LTEQ[] AND[]
        PUSH[] {AA} GETINFO[] AND[] IF[] PUSH[] 1 SZPS[]
    """)
    code = gate + select(main, size=True)
    if weight is None:
        code += move_groups(groups)
        if extra:
            code += select(extra, size=True)
        if fine:
            code += select(fine, size=True)
    return code + assemble("EIF[]")


def fit_details(font, weight, italic):
    profiles = json.loads((SOURCES / "hinting/details.json").read_text("utf8"))
    cmap = font.getBestCmap()
    for char, record in profiles["Italic" if italic else "Regular"].items():
        code = program(record, weight)
        if code:
            append(font, cmap[ord(char)], record["ends"], code)
