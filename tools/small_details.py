"""Local contour clearances for Lumeo's small Cyrillic letters and figures."""
import json
from functools import lru_cache

from consistency import AA
from detail_fit import interpolate, move_groups, static_moves, validate_points
from diacritics import offsets
from masters import SOURCES
from small_sizes import append
from mono_hints import program
from weight_hints import WEIGHT, assemble, normalized


def moves(font, weight, name, ends, first, last, edits, start=200, stop=901, gray=False):
    """Apply optical corrections inside an already verified interval."""
    if weight is not None and not start <= max(200, weight) < stop:
        return
    info = 4096 if gray else AA
    gate = (f"MPPEM[] PUSH[] {first} GTEQ[] MPPEM[] PUSH[] {last} LTEQ[] AND[] "
            f"PUSH[] {info} GETINFO[] AND[]")
    groups = [[axis, *points] for axis, delta, points in edits]
    values = [delta for axis, delta, points in edits]
    touched = set()
    for axis, *points in groups:
        validate_points(axis, points, ends[-1] + 1, touched)
    if not 9 <= first <= last <= 18 or max(map(abs, values)) > 32:
        raise ValueError(f"Review optical correction for {name}")
    body = static_moves(groups, values)
    if weight is None and stop < 901:
        # Taper the correction over the last interval, including the
        # return to the original master at the upper end.
        gate += f" PUSH[] {WEIGHT} RS[] PUSH[] {normalized(stop)-1} LT[] AND[]"
        body = interpolate([(stop - 100, values), (stop, [0]*len(values))]) + move_groups(groups)
    append(font, name, ends, assemble(f"{gate} IF[] PUSH[] 1 SZPS[]") +
           body + assemble("EIF[]"))


def be(font, italic):
    # Retain the top tip. Where the two curves meet, share the missing
    # white space between the underside of the flag and the bowl.
    index = int(italic)
    crown = 29 if italic else 28
    code = f"""
        MPPEM[] PUSH[] 9 GTEQ[] MPPEM[] PUSH[] 12 LTEQ[] AND[]
        PUSH[] {AA} GETINFO[] AND[] IF[] PUSH[] 1 SZPS[] SVTCA[0]
        PUSH[] 55 PUSH[] 20 GC[0] PUSH[] {crown} GC[0] SUB[] SUB[]
        PUSH[] 0 MAX[] PUSH[] 48 MIN[] PUSH[] 32 MUL[]
    """
    for ids, scale in [([9, 10, 11, 12], 42), ([18, 19, 20, 21], 64), ([22], 42),
                       ([crown - 1, crown + 3], -32), ([crown, crown + 1, crown + 2], -64),
                       ([44 + index, 45 + index, 46 + index], -48)]:
        code += (f"DUP[] PUSH[] {scale} MUL[] PUSH[] {' '.join(map(str,ids))} "
                 f"PUSH[] {len(ids)+1} MINDEX[] PUSH[] {len(ids)} SLOOP[] SHPIX[] ")
    append(font, 'uni0431', [36 + index, 52 + index], assemble(code + "POP[] EIF[]"))


def small_eights(font, italic):
    # Five rows give a center bar and two eyes. Match the upper and
    # lower counter to the same row centers. Subscripts and fractions
    # inherit these fits through the actual components.
    for name in ("eight.sups", "eight.subs", "eight.dnom"):
        sloped = italic and name == "eight.dnom"
        outer = ([0, 0, 21, 54, 89, 121, 148, 159, 162, 173, 206, 237, 286, 320, 320,
                  320, 290, 246, 226, 201, 174, 162, 159, 147, 119, 89, 55, 19, 0] if sloped else
                 [0, 0, 20, 54, 88, 114, 143, 157, 159, 162, 167, 198, 231, 260, 299, 320,
                  320, 320, 299, 260, 231, 198, 167, 162, 159, 157, 143, 114, 88, 54, 20, 0])
        eyes = [48, 48, 70, 94, 120, 137, 137, 137, 120, 94, 70, 48,
                183, 183, 202, 226, 250, 272, 272, 272, 250, 226, 202, 183]
        n = len(outer)
        base = "PUSH[] 0 GC[0] PUSH[] 32 ADD[] FLOOR[]" if name != "eight.dnom" else "PUSH[] 0"
        code = f"""
            MPPEM[] PUSH[] 9 GTEQ[] MPPEM[] PUSH[] 11 LTEQ[] AND[] IF[]
              PUSH[] 1 SZPS[] SVTCA[0]
              {base} {offsets(0,outer+eyes)}
              SVTCA[1]
        """
        for k in [n, n + 12]:
            code += f"""
                PUSH[] {k+9} GC[0] PUSH[] {k+3} GC[0] ADD[] PUSH[] 32 MUL[]
                {offsets(k,[0,24,48,48,48,24,0,-24,-48,-48,-48,-24])}
            """
        append(font, name, [n - 1, n + 11, n + 23], assemble(code + 'EIF[]'))


def pairs(font, weight, italic):
    # Shorten only the exposed ends. Do not re-space whole lines to
    # solve a contact between two crossbars or adjacent descenders.
    def inset(char, ends, lo, hi, delta, ids):
        moves(font, weight, font.getBestCmap()[ord(char)], ends, lo, hi,
              [(1, delta, ids)], gray=True)

    inset("f", [38] if italic else [24], 9, 17, -12, [32, 33] if italic else [21, 22])
    inset("t", [23], 9, 17, -9, [7, 8])
    for c in "TТ":
        inset(c, [7], 9, 15, -9, [2, 3])
    inset("Ц", [11], 10, 16, -10, [9, 10, 11, 0])
    inset("ц", [11], 12, 14, -10, [8, 9, 10, 11])
    inset("д", [16, 23], 9, 14, 12, [0, 1, 15, 16])
    inset("д", [16, 23], 9, 9, -9, [11, 12, 13, 14])
    if not italic:
        inset("j", [12, 24], 13, 13, 10, [6, 7, 8, 9])


def small_joins(font, weight, italic):
    # Keep the che shoulder from jumping upward on the heavy 9 px cut.
    idx = [*range(4), *range(6, 14), *range(18, 24)]
    append(font, "uni0447", [23], assemble(f"""
        MPPEM[] PUSH[] 9 EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
          PUSH[] 1 SZPS[] SVTCA[0]
          PUSH[] {' '.join(map(str,idx))} PUSH[] 84 PUSH[] 18 GC[0] SUB[]
          PUSH[] 0 MIN[] PUSH[] {len(idx)} SLOOP[] SHPIX[]
        EIF[]
    """))
    # Use the design's proportional ring instead of switching the height
    # at the midpoint between Medium and SemiBold.
    ring = ' '.join(f'PUSH[] {j} {j} GC[1] SCFS[]' for j in range(32))
    append(font, "degree", [15, 31], assemble(f"""
        MPPEM[] PUSH[] 14 GTEQ[] MPPEM[] PUSH[] 15 LTEQ[] AND[]
        PUSH[] {AA} GETINFO[] AND[] IF[] PUSH[] 1 SZPS[] SVTCA[0] {ring} EIF[]
    """))
    for name, start, top in [("bracketleft", 1, 1), ("bracketright", 3, 5)]:
        append(font, name, [7], assemble(f"""
            MPPEM[] PUSH[] 9 EQ[] PUSH[] {AA} GETINFO[] AND[] IF[]
              PUSH[] 1 SZPS[] SVTCA[0]
              PUSH[] {start} {start+1} {start+2} {start+3}
              PUSH[] 504 PUSH[] {top} GC[0] SUB[] PUSH[] 0 MAX[]
              PUSH[] 4 SLOOP[] SHPIX[]
            EIF[]
        """))
    # A one-bit brace needs a waist beyond the vertical stroke.
    if not italic:
        append(font, "braceleft", [41], program({9:"PUSH[] 0 1 -36 PUSH[] 2 SLOOP[] SHPIX[]"}, False))
    elif weight is None or weight < 400:
        # Angle the lower ends left. Moving the tops right would make
        # the second stroke touch the following T in a one-bit run.
        light = f"PUSH[] {WEIGHT} RS[] PUSH[] {normalized(379.5)} LT[]" if weight is None else "PUSH[] 1"
        append(font, "quotedblleft", [3, 7], program({
            10:f"{light} IF[] PUSH[] 0 3 4 7 -44 PUSH[] 4 SLOOP[] SHPIX[] EIF[]"}, False))


@lru_cache(maxsize=1)
def gaps():
    return json.loads((SOURCES / "hinting/counter-gaps.json").read_text("utf8"))


def details(font, weight, italic):
    be(font, italic)
    pairs(font, weight, italic)
    small_joins(font, weight, italic)
    small_eights(font, italic)
    # At light weights the flat top can touch the bowl of a raised five.
    moves(font, weight, 'five.sups', [34 if italic else 33], 13, 15,
          [(0, 12, [19, 20, 21, 22]), (0, -10, [26, 27, 28])], 200, 500)
    cmap = font.getBestCmap()
    for char, record in gaps()["Italic" if italic else "Regular"].items():
        for px, edits in record["sizes"].items():
            size = int(px)
            stop = 400 if char in "469" else 600 if char == "3" else 901
            if char == "a" or (size == 10 and char in "¢$") or (size == 11 and char == "$"):
                stop = 700
            if char == "§" and size == 10:
                stop = 600
            names = [cmap[ord(char)]]
            if char in "3469":
                names.append(names[0] + ".tf")
            if char == "a":
                names.append(cmap[ord("а")])
            for name in names:
                gray = char == "ы" and size in (9, 10, 11) or char == "Ы" and size == 9 and italic
                moves(font, weight, name, record["ends"], size, size, edits, stop=stop, gray=gray)
