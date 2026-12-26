"""Final 9–11 ppem optical corrections for antialiased text."""
import json
from functools import lru_cache

from consistency import AA
from masters import SOURCES
from small_sizes import append
from weight_hints import WEIGHT, assemble, normalized


@lru_cache(maxsize=1)
def profiles():
    return json.loads((SOURCES / "hinting/small-strokes.json").read_text("utf8"))


def program(record, weight, px):
    # Interpolate fitted positions to Bold, then keep the same fit throughout
    # the cap. Do this after the cap so binary masks retain their own hints.
    start = record["start"]
    if start not in (500, 600, 650):
        raise ValueError("Expected a reviewed starting weight")
    if weight is not None and weight <= start:
        return b""
    lo, hi = normalized(start), normalized(700)
    code = [f"MPPEM[] PUSH[] {px} EQ[] PUSH[] {AA} GETINFO[] AND[]"]
    if weight is None:
        code.append(f"PUSH[] {WEIGHT} RS[] PUSH[] {lo+1} GT[] AND[]")
    code.append("IF[] PUSH[] 1 SZPS[]")
    if weight is None:
        code.append(f"""
            PUSH[] {WEIGHT} RS[] PUSH[] {lo} SUB[] PUSH[] {hi-lo} MIN[]
            PUSH[] 4096 MUL[] PUSH[] {hi-lo} DIV[]
        """)
        if start == 500:
            # A one-tick normalization difference must not flip a half tie.
            code.append(f"""
                PUSH[] {WEIGHT} RS[] PUSH[] {normalized(600)} SUB[] ABS[]
                PUSH[] 1 LTEQ[] IF[] POP[] PUSH[] 2048 EIF[]
            """)
    elif weight == 600:
        code.append("PUSH[] 2048")
    for axis, key in enumerate(("y", "x")):
        if key not in record:
            continue
        code.append(f"SVTCA[{axis}]")
        for first, before, after in record[key]:
            if first < 0 or first + len(after) > record["ends"][-1] + 1:
                raise ValueError("Review small-size contour indices")
            for i, (a, b) in enumerate(zip(before, after, strict=True), first):
                if weight is None or weight == 600:
                    code.append(f"""PUSH[] {i} {a} {b-a} PUSH[] 4 CINDEX[]
                                    MUL[] PUSH[] 1 MUL[] ADD[] SCFS[]""")
                else:
                    code.append(f"PUSH[] {i} {b} SCFS[]")
    if weight is None or weight == 600:
        code.append("POP[]")
    code.append("EIF[]")
    return assemble(" ".join(code))


def fit_strokes(font, weight, italic=False):
    for size, records in profiles().items():
        for name, record in records.items():
            if italic:
                if size != "9":
                    continue
                # Digit styles share vertical anchors. Preserve the italic
                # slant and the tabular sidebearings on the X axis.
                if name in ("three", "three.tf"):
                    record = {k: v for k, v in record.items() if k != "x"}
                elif name == "uni20B4":
                    # The italic hryvnia has two fewer points above its bars.
                    first, before, after = record["y"][0]
                    record = dict(record, ends=[21, 25, 29, 51], y=[[first - 2, before, after]])
                elif name != "uni20B8":
                    continue
            code = program(record, weight, int(size))
            if code:
                append(font, name, record["ends"], code)
