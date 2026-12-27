"""Fit the detached accent, leaving the hinted letter underneath intact."""
from unicodedata import normalize

from consistency import AA
from small_sizes import append
from weight_hints import assemble


def offsets(first, values):
    """Consume one 26.6 anchor after setting points relative to it."""
    return " ".join(f"PUSH[] {first + j} PUSH[] 2 CINDEX[] PUSH[] {d} ADD[] SCFS[]"
                    for j, d in enumerate(values)) + " POP[]"


def angles(first, caron, top):
    # The caron is drawn clockwise starting on its upper left inside edge.
    # Both marks need two rows to encode the direction of their apex.
    low, high = (6, 0) if caron else (0, 3)
    ys = ([110, 49, 110, 110, 105, 0, 0, 105, 110] if caron else
          [0, 0, 5, 110, 110, 5, 0, 0, 61])
    apex = first + (1 if caron else 8)
    xs = ([-48, 0, 48, 99, 99, 24, -24, -99, -99] if caron else
          [-48, -99, -99, -24, 24, 99, 99, 48, 0])
    return f"""
        SVTCA[0]
        PUSH[] {first+high} GC[0] PUSH[] {first+low} GC[0] SUB[] PUSH[] 108 LT[]
        PUSH[] {AA} GETINFO[] NOT[] OR[] IF[]
          PUSH[] {top} GC[0] PUSH[] 32 ADD[] FLOOR[] PUSH[] 64 ADD[]
          {offsets(first, ys)}
          PUSH[] {AA} GETINFO[] NOT[] IF[]
            SVTCA[1] PUSH[] {apex} GC[0] FLOOR[] PUSH[] 32 ADD[]
            {offsets(first, xs)}
          EIF[]
        EIF[]
    """


def wave(first, top):
    # Preserve the rising ends and the two bends when the original fit
    # flattens them onto the same row. Do not lift a standalone combining
    # mark relative to an unknown base letter.
    base = f"PUSH[] {first} GC[0]"
    if top is not None:
        base += f" PUSH[] {top} GC[0] PUSH[] 42 ADD[] MAX[]"
    return f"""
        SVTCA[0] PUSH[] {first+12} GC[0] PUSH[] {first} GC[0] SUB[]
        PUSH[] 108 LT[] PUSH[] {AA} GETINFO[] NOT[] OR[] IF[]
        PUSH[] {AA} GETINFO[] IF[]
          {base} {offsets(first, [0, 0, 14, 37, 52, 52, 52, 20, 2, 2, 56, 108,
                                 108, 108, 92, 73, 56, 56, 56, 86, 106, 106, 52, 0])}
        ELSE[]
          {base} PUSH[] 32 ADD[] FLOOR[]
          {offsets(first, [0, 0, 8, 52, 64, 64, 64, 46, 20, 20, 82, 128,
                           128, 128, 120, 76, 64, 64, 64, 82, 108, 108, 46, 0])}
        EIF[]
        EIF[]
    """


def breathing(first, rough, top):
    # Smooth and rough breathings are opposing curves. The rightmost
    # edge of a rough breathing is open. Keep a real counter in each arc.
    if rough:
        ys = [0, 0, 42, 80, 119, 160, 160, 160, 109, 109, 109, 96, 80, 64, 51, 51, 51, 0]
        xs = [33, -12, -64, -64, -64, -12, 33, 56, 56, 30, 12, -9, -9, -9, 12, 30, 52, 52]
        center = (3, 7)
    else:
        ys = [0, 0, 51, 51, 51, 64, 80, 96, 109, 109, 109, 160, 160, 160, 119, 80, 42, 0]
        xs = [-33, -52, -52, -30, -12, 9, 9, 9, -12, -30, -56, -56, -33, 12, 64, 64, 64, 12]
        center = (10, 15)
    anchor = f"PUSH[] {first} GC[0] PUSH[] {top} GC[0] PUSH[] 40 ADD[] MAX[]"
    # Keep the two ends lighter than the one-bit version, where the
    # opening requires three complete rows.
    inset = {51: 38, 64: 53, 96: 107, 109: 122}
    return f"""
        SVTCA[0] {anchor} PUSH[] 32 ADD[] FLOOR[]
        PUSH[] {AA} GETINFO[] IF[]
          {offsets(first, [round(inset.get(v, v)*1.2) for v in ys])}
        ELSE[]
          {offsets(first, [round(v*1.2) for v in ys])}
        EIF[]
        SVTCA[1] PUSH[] {first+center[0]} GC[0] PUSH[] {first+center[1]} GC[0]
        ADD[] PUSH[] 32 MUL[] PUSH[] 32 ADD[] FLOOR[]
        PUSH[] {AA} GETINFO[] IF[]
          {offsets(first, [round(v*.95) for v in xs])}
        ELSE[]
          {offsets(first, [round(v*1.18) for v in xs])}
        EIF[]
    """


def fit_marks(font):
    glyf = font["glyf"]
    for cp, name in font.getBestCmap().items():
        seq = normalize("NFD", chr(cp))
        if len(seq) != 2 or seq[1] not in "\u0302\u030c\u0303\u0342\u0313\u0314":
            continue
        g = glyf[name]
        if g.numberOfContours < 2:
            continue
        first = g.endPtsOfContours[-2] + 1
        size = len(g.coordinates) - first
        top = max(range(first), key=lambda i: g.coordinates[i][1])
        if seq[1] in "\u0302\u030c" and size == 9:
            body, last = angles(first, seq[1] == "\u030c", top), 13
        elif seq[1] in "\u0303\u0342" and size == 24 and seq[0].isalpha():
            body, last = wave(first, top), 14
        elif seq[1] in "\u0313\u0314" and size == 18 and seq[0].islower():
            body, last = breathing(first, seq[1] == "\u0314", top), 14
        else:
            continue
        append(font, name, None, assemble(f"""
            MPPEM[] PUSH[] 9 GTEQ[] MPPEM[] PUSH[] {last} LTEQ[] AND[]
            IF[] PUSH[] 1 SZPS[] {body} EIF[]
        """))
    append(font, 'tildecomb', [23], assemble(f"""
        MPPEM[] PUSH[] 9 GTEQ[] MPPEM[] PUSH[] 14 LTEQ[] AND[]
        IF[] PUSH[] 1 SZPS[] {wave(0,None)} EIF[]
    """))
