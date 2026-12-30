"""Coordinate the small-text fits with DirectWrite's fractional weight rounding."""
import json

from consistency import AA
from masters import SOURCES
from small_sizes import append
from text_fit import GRAY
from weight_hints import SIZES, WEIGHTS, assemble, select


def edge_ramp(rows, count):
    """Set the reviewed edges on the final pixel grid at each weight."""
    choices = {0: b""}
    for start, xs, ys, samples in rows:
        if not samples or not xs + ys or start - .5 < max(choices):
            raise ValueError("Empty or overlapping edge ramp")
        if any(i < 0 or i >= count for i in xs + ys):
            raise ValueError("Check edge ramp topology")
        previous = None
        for weight, values in enumerate(samples, start):
            hold = None
            if isinstance(values, dict):
                hold = values["hold_at"]
                values = values["values"]
            if not 200 < weight < 900 or weight in WEIGHTS or len(values) != len(xs + ys):
                raise ValueError(f"Invalid edge ramp at weight {weight}")
            code = ""
            for axis, points, offsets in ((1, xs, values[:len(xs)]), (0, ys, values[len(xs):])):
                if points:
                    code += f"SVTCA[{axis}] "
                    for i, offset in zip(points, offsets, strict=True):
                        code += f"PUSH[] {i} {offset} SCFS[] "
            current = assemble(code)
            move = current
            if hold is not None:
                # Keep the previous fit until the native edge rounds. Read the
                # unmodified coordinate before either branch sets any points.
                axis, point, coordinate = hold
                if previous is None or axis not in (0, 1) or point not in (xs if axis else ys):
                    raise ValueError(f"Invalid edge hold at weight {weight}")
                test = assemble(f"SVTCA[{axis}] PUSH[] {point} GC[0] PUSH[] {coordinate} EQ[] IF[]")
                move = test + previous + assemble("ELSE[]") + move + assemble("EIF[]")
            choices[weight - .5] = move
            previous = current
        choices[start + len(samples) - .5] = b""
    return select(sorted(choices.items()))


def align_switches(rows, count):
    """Keep one-unit native rounding changes in phase with the subsequent point moves."""
    choices = {0: b""}
    for weight, *moves in rows:
        if not 200 < weight <= 900 or weight - 1 < max(choices) or not moves:
            raise ValueError(f"Invalid switch interval ending at {weight}")
        for half in (0, 1):
            code = ""
            for axis, low, high, *points in moves:
                if axis not in (0, 1) or abs(high - low) != 1 or not points:
                    raise ValueError("Expected a one-unit grid switch")
                # Only correct a point that rounded to the other endpoint.
                # Different coordinates at another optical size stay untouched.
                other, target = (low, high) if half else (high, low)
                code += f"SVTCA[{axis}] "
                for i in points:
                    if not 0 <= i < count:
                        raise ValueError(f"Invalid switch point {i}")
                    code += (f"PUSH[] {i} GC[0] PUSH[] {other} EQ[] IF[] "
                             f"PUSH[] {i} {target} SCFS[] EIF[] ")
            choices[weight - 1 + half / 2] = assemble(code)
        choices[weight] = b""
    return select(sorted(choices.items()))


def fit_fractional_steps(font, italic, *, reading=False):
    """Run grid switches before relative moves and reading fits afterward."""
    source = "reading-steps.json" if reading else "fractional-steps.json"
    profiles = json.loads((SOURCES / "hinting" / source).read_text("utf8"))
    cmap = font.getBestCmap()
    for key, profile in profiles["Italic" if italic else "Regular"].items():
        name = cmap[ord(key[0])] + key[1:]
        ends = profile["ends"]
        count = ends[-1] + 1
        kind, = profile.keys() - {"ends"}
        compile_rows = {"ramps": edge_ramp, "switches": align_switches}[kind]
        sizes = {0: b""}
        for size, modes in profile[kind].items():
            px = int(size)
            if px not in SIZES or not modes or modes.keys() - {"gray", "rgb"}:
                raise ValueError(f"Invalid fractional fit for {key} at {size} ppem")
            gray, rgb = (compile_rows(modes.get(mode, []), count) for mode in ("gray", "rgb"))
            sizes[px] = assemble(GRAY + " IF[]") + gray + b"\x1b" + rgb + b"\x59"
            sizes.setdefault(px + 1, b"")

        # The measured DirectWrite grid reports interpreter version 42.
        # FreeType's native interpreter (40) already renders these edges smoothly.
        gate = assemble(f"PUSH[] {AA} GETINFO[] PUSH[] 1 GETINFO[] PUSH[] 42 EQ[] AND[] "
                        "IF[] PUSH[] 4 3 INSTCTRL[] PUSH[] 1 SZPS[]")
        code = gate + select(sorted(sizes.items()), size=True) + assemble("EIF[]")
        append(font, name, ends, code)
        # Both centered forms inherit the prose dash. Give them one shared
        # vertical fit while preserving the tabular end insets on X.
        if key in ("–.case", "—.case"):
            if any(xs for modes in profile["ramps"].values() for rows in modes.values()
                   for _, xs, _, _ in rows):
                raise ValueError("The numeric dash fit must leave its endpoints unchanged")
            append(font, name + ".tf", ends, code)
