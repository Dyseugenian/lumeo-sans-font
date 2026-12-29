"""Lossless storage for the variable fonts' size-specific instructions."""
from collections import Counter
import struct

from weight_hints import assemble, select


STORE = 143
POINT_FROM_STORAGE = 144
STORE_BLOCK = 145
BLOCK = 16
TABLE_LIMIT = 120 * 1024


def push_points(data):
    # NPUSHW takes up to 255 words. End each chunk on a point boundary.
    chunks = (data[i:i+508] for i in range(0, len(data), 508))
    return b"".join(bytes((0x41, len(part)//2)) + part for part in chunks)


def columns(data):
    """One exact sequence of 26.6 coordinates across sizes for each x and y."""
    return list(zip(*(struct.unpack(f">{len(row)//2}h", row) for row in data), strict=True))


def store_columns(tracks, first, block=1):
    """Select the requested ppem and store values in reverse stack order."""
    result = []
    for offset in range(0, len(tracks), 240):
        chunk = tracks[offset:offset+240]
        function = STORE_BLOCK if block == BLOCK else STORE
        assert len(chunk) % block == 0
        result.append(select([
            (px, push_points(struct.pack(f">{len(values)}h", *values)))
            for px, values in enumerate(zip(*chunk, strict=True), 1)
        ], size=True))
        stop = first + offset + len(chunk)
        result.append(assemble(f"PUSH[] {stop} {len(chunk)//block} {function} LOOPCALL[] POP[]"))
    return b"".join(result)


def shared_coordinates(font, rows, slot):
    # Coordinates repeated across glyphs need one slot per sequence. Limit
    # the shared pool so prep stays within the OpenType Sanitizer budget.
    counts = Counter()
    for data in zip(*rows.values(), strict=True):
        if all(isinstance(row, bytes) for row in data):
            counts.update(columns(data))
    first = font["maxp"].maxStorage
    count = min(len(counts), 4800) // BLOCK * BLOCK
    shared = {track: first+i for i, (track, _) in enumerate(counts.most_common(count))}
    font["maxp"].maxStorage += count
    font["maxp"].maxStackElements = max(256, font["maxp"].maxStackElements)
    # Unroll the common loop to keep LOOPCALL below interpreter limits.
    store = "PUSH[] 1 SUB[] DUP[] PUSH[] 3 MINDEX[] WS[] "
    functions = assemble(f"""
        PUSH[] {STORE} FDEF[] {store} ENDF[]
        PUSH[] {STORE_BLOCK} FDEF[] {store * BLOCK} ENDF[]
        PUSH[] {POINT_FROM_STORAGE} FDEF[]
          DEPTH[] PUSH[] 128 DIV[] PUSH[] 1 SUB[]
          DUP[] PUSH[] 3 MINDEX[] RS[] SVTCA[0] SCFS[]
          SWAP[] RS[] SVTCA[1] SCFS[]
        ENDF[]
    """)
    program = font["fpgm"].program
    program.fromBytecode(program.getBytecode() + functions)
    font["maxp"].maxFunctionDefs = STORE_BLOCK + 2
    prep = font["prep"].program
    code = (assemble(f"PUSH[] {slot} RS[] IF[]") +
            store_columns(list(shared), first, BLOCK) + assemble("EIF[]"))
    prep.fromBytecode(prep.getBytecode() + code)
    if len(prep.getBytecode()) > TABLE_LIMIT:
        raise ValueError("Shared coordinate data exceeds the prep budget")
    return shared


def coordinate_program(font, shared, data):
    # Uncommon sequences use glyph-local slots. The final index list keeps
    # the original point order and can reuse either kind of slot.
    first = next(iter(shared.values())) + len(shared)
    local = {}
    indices = [shared[t] if t in shared else local.setdefault(t, first + len(local))
               for t in columns(data)]
    limits = font["maxp"]
    limits.maxStorage = max(limits.maxStorage, first + len(local))
    return (store_columns(list(local), first)
            + push_points(struct.pack(f">{len(indices)}h", *indices))
            + assemble(f"PUSH[] {len(indices)//2} {POINT_FROM_STORAGE} LOOPCALL[]"))


def instructions(code):
    """Walk instruction boundaries, including the payloads of all four pushes."""
    pos = 0
    while pos < len(code):
        start = pos
        op = code[pos]
        pos += 1
        if op in (0x40, 0x41):
            pos += 1 + code[pos] * (1 if op == 0x40 else 2)
        elif 0xB0 <= op <= 0xBF:
            pos += (1 + op % 8) * (1 if op < 0xB8 else 2)
        if pos > len(code):
            raise ValueError("Truncated push in glyph program")
        yield code[start:pos]


def share_pushes(font):
    """Move repeated NPUSHB constants into functions with identical stack effects."""
    programs = []
    counts = Counter()
    for name in font.getGlyphOrder():
        program = getattr(font["glyf"][name], "program", None)
        if not program:
            continue
        code = program.getBytecode()
        # Relative jumps depend on byte offsets and must stay unmodified.
        if any(op[0] in (0x1C, 0x78, 0x79) for op in instructions(code)):
            continue
        programs.append(program)
        counts.update(op for op in instructions(code) if op[0] == 0x40 and len(op) > 9)
    fpgm = font["fpgm"].program
    functions = bytearray(fpgm.getBytecode())
    calls = {}
    first = font["maxp"].maxFunctionDefs
    # Rank by bytes saved per byte of function space. Break ties by
    # insertion order, which follows the font's glyph order.
    def gain(op):
        return (len(op) - 4) * counts[op] / (len(op) + 5)

    for op in sorted(counts, key=gain, reverse=True):
        if gain(op) <= 1:
            break
        index = assemble(f"PUSH[] {first + len(calls)}")
        if len(functions) + len(index) + len(op) + 2 > TABLE_LIMIT:
            continue
        functions.extend(index + assemble("FDEF[]") + op + assemble("ENDF[]"))
        calls[op] = index + assemble("CALL[]")
    fpgm.fromBytecode(bytes(functions))
    font["maxp"].maxFunctionDefs = first + len(calls)
    for program in programs:
        program.fromBytecode(b"".join(calls.get(op, op) for op in instructions(program.getBytecode())))
