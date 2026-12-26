"""Fit crowded symbols to the 9 ppem grid after weight selection."""
import json
from functools import lru_cache

from consistency import AA
from masters import SOURCES
from mono_hints import program as monochrome
from small_sizes import append
from weight_hints import WEIGHT, assemble, normalized


@lru_cache(maxsize=1)
def profiles():
    return json.loads((SOURCES / "hinting/symbols-9.json").read_text("utf8"))


def positions(ends, start, end=None, weight=None, first=200):
    """Set contour coordinates only. Keep both phantom advance points intact."""
    if len(start) != ends[-1] + 1:
        raise ValueError("Review 9 ppem symbol point count")
    code = ["PUSH[] 1 SZPS[]"]
    if end is not None:
        # Use identical interpreter rounding on both exports. A single
        # fraction spans the light fit to Bold, then stays at the 9 ppem cap.
        low = normalized(first)
        span = normalized(700) - low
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
    if end is not None:
        code.append("POP[]")
    return " ".join(code)


def fit_symbols(font, italic, weight):
    cmap = font.getBestCmap()
    for section in ("Shared", "Italic" if italic else "Regular"):
        for char, record in profiles()[section].items():
            ends = record["ends"]
            code = b""
            if "light" in record:
                moves = positions(ends, record["light"], record["bold"], weight, record.get("start", 200))
                code += assemble(f"""
                    MPPEM[] PUSH[] 9 EQ[] PUSH[] {AA} GETINFO[] AND[]
                    IF[] {moves} EIF[]
                """)
            if "mono" in record:
                # The same 1-bit fit is used throughout the axis. The flag
                # disables the Regular-only restriction in mono_hints.
                code += monochrome({9: positions(ends, record["mono"])}, variable=False)
            append(font, cmap[ord(char)], ends, code)
