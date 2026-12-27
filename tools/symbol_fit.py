"""Fit crowded symbols to the small pixel grid after weight selection."""
import json
from functools import lru_cache

from consistency import AA
from masters import SOURCES
from mono_hints import program as monochrome
from small_sizes import CAPS, append
from weight_hints import WEIGHT, assemble, normalized


@lru_cache(maxsize=1)
def profiles():
    data = SOURCES / "hinting"
    result = {9: json.loads((data / "symbols-9.json").read_text("utf8"))}
    for first in (10, 13, 16):
        rows = json.loads((data / f"symbols-{first}-{first+2}.json").read_text("utf8"))
        for px in range(first, first + 3):
            result[px] = rows[str(px)]
    return result


def spread_rings(ramp, count):
    """Stagger the 10 ppem per-mille rings using the same 0..64 fraction as the fit."""
    start, stop, moves = ramp
    if not 0 <= start < stop <= 64:
        raise ValueError("Invalid per-mille interpolation interval")
    code = [f"DUP[] PUSH[] {start} SUB[] PUSH[] 0 MAX[] PUSH[] {stop-start} MIN[] "
            f"PUSH[] {stop-start} DIV[]"]
    for axis, amount, first, last in moves:
        if axis not in (0, 1) or abs(amount) > 16 or not 0 <= first <= last < count:
            raise ValueError("Review per-mille point range")
        size = last - first + 1
        points = " ".join(map(str, range(first, last + 1)))
        code.append(f"SVTCA[{axis}] PUSH[] {points} PUSH[] {size+1} CINDEX[] "
                    f"PUSH[] {amount} MUL[] PUSH[] {size} SLOOP[] SHPIX[]")
    return " ".join(code + ["POP[]"])


def positions(ends, start, end=None, weight=None, first=200, cap=700, ramp=None):
    """Set contour coordinates only. Keep both phantom advance points intact."""
    if len(start) != ends[-1] + 1:
        raise ValueError("Review small symbol point count")
    code = ["PUSH[] 1 SZPS[]"]
    if end is not None:
        # Use identical interpreter rounding on both exports. A single
        # fraction spans the light fit to the visible ceiling for this size.
        low = normalized(first)
        span = normalized(cap) - low
        # Thin shares ExtraLight's complete glyph program, including constants.
        axis = (f"PUSH[] {WEIGHT} RS[]" if weight is None else
                f"PUSH[] {normalized(max(weight, 200))}")
        code.append(f"""
            {axis} PUSH[] {low} SUB[] PUSH[] 0 MAX[]
            PUSH[] {span} MIN[] PUSH[] {span} DIV[]
        """)
    for axis in (1, 0):
        code.append(f"SVTCA[{axis}]")
        for i, (a, b) in enumerate(zip(start, end if end is not None else start, strict=True)):
            x, y = a
            u, v = b
            value, delta = (x, u - x) if axis else (y, v - y)
            code.append(f"PUSH[] {i} {value}")
            if delta:
                code.append(f"PUSH[] {delta} PUSH[] 4 CINDEX[] MUL[] ADD[]")
            code.append("SCFS[]")
    if ramp:
        code.append(spread_rings(ramp, len(start)))
    if end is not None:
        code.append("POP[]")
    return " ".join(code)


def fit_symbols(font, italic, weight):
    cmap = font.getBestCmap()
    for px, rows in profiles().items():
        # The visible weight ceiling ends at 12 ppem. Above it the fit
        # follows the entire axis through Black.
        cap = max(limit for first, limit in CAPS if first <= px) if px <= 12 else 900
        slope = rows["Italic" if italic else "Regular"]
        for char, record in (*rows["Shared"].items(), *slope.items()):
            ends = record["ends"]
            code = b""
            if "light" in record:
                moves = positions(ends, record["light"], record["bold"], weight,
                                  record.get("start", 200), cap, record.get("ramp"))
                code += assemble(f"""
                    MPPEM[] PUSH[] {px} EQ[] PUSH[] {AA} GETINFO[] AND[]
                    IF[] {moves} EIF[]
                """)
            if "mono" in record:
                # The same 1-bit fit is used throughout the axis. The flag
                # disables the Regular-only restriction in mono_hints.
                code += monochrome({px: positions(ends, record["mono"])}, variable=False)
            append(font, cmap[ord(char)], ends, code)
