"""Resolve master overlaps with matching quadratic topology across weights.

Each point carries x, y and the source's fitted y at each supported ppem.
Trimmed arcs use the same parameter in every column, so new points follow
the same grid as their neighbours. Never reuse bytecode with stale indices.
"""
from io import BytesIO
import unicodedata

import freetype
import struct
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from weight_hints import assemble, select, SIZES

class Point(list):
    """Affine operations on design coordinates and their fitted heights."""

    def __add__(self, other):
        return Point(x+y for x, y in zip(self, other, strict=True))

    def __sub__(self, other):
        return Point(x-y for x, y in zip(self, other, strict=True))

    def __mul__(self, scale):
        return Point(x*scale for x in self)

    __rmul__ = __mul__

    def __truediv__(self, scale):
        return self * (1/scale)


CORE = "KQefktЖЦЧЩЫЬЭЮенцчщыьэю#$+^{}€£¥±×≠™"


def drawings(font):
    cmap = font.getBestCmap()
    result = {}
    for cp, name in cmap.items():
        base = chr(cp) if chr(cp) in CORE else unicodedata.normalize("NFD", chr(cp))[0]
        if base in CORE:
            for key in (name, name + ".ss07"):
                if key in font["glyf"].glyphs:
                    result[key] = base
    return result


def outline(c, glyph, p, italic):
    ends = glyph.endPtsOfContours
    flags = glyph.flags
    points, tags, contours = [], [], []

    def on(v):
        points.append(v)
        tags.append(1)

    def off(v):
        points.append(v)
        tags.append(0)

    def add(*indices):
        for i in indices:
            (on if flags[i] & 1 else off)(p[i])

    def run(a, b):
        add(*range(a, b + 1))

    def drop_endpoint():
        points.pop()
        tags.pop()

    def close():
        contours.append(len(points) - 1)

    def cross(i, j, a, b):
        # Preserve the fitted height of the horizontal arm at a junction.
        u, v = p[j] - p[i], p[b] - p[a]
        dx, dy = (p[a] - p[i])[:2]
        det = u[0]*v[1] - u[1]*v[0]
        t = (dx*v[1] - dy*v[0])/det
        s = (dx*u[1] - dy*u[0])/det
        on(p[a] + s * v if v[1] == 0 else p[i] + t * u)

    def arc(ids, start=None, end=None, count=3):
        # Expand implied points. Fit each trimmed interval at its endpoints
        # and midpoint. A fixed segment count keeps masters interpolatable
        # when a cut crosses an implied point between weights.
        segments = []
        a = p[ids[0]]
        for k, i in enumerate(ids[1:], 1):
            if flags[i] & 1:
                if flags[ids[k-1]] & 1:
                    segments.append((a, (a+p[i])/2, p[i]))
                a = p[i]
            else:
                j = ids[k+1]
                b = p[j] if flags[j] & 1 else (p[i]+p[j])/2
                segments.append((a, p[i], b))
                a = b

        def at(t):
            i = min(int(t), len(segments)-1)
            a, q, b = segments[i]
            t -= i
            return (1-t)**2*a + 2*t*(1-t)*q + t*t*b

        def cut(line):
            i, j = line
            dx, dy = (p[j] - p[i])[:2]

            def side(t):
                x, y = (at(t)-p[i])[:2]
                return dx*y - dy*x

            lo, hi = 0, len(segments)
            sign = side(lo)
            if sign * side(hi) > 0:
                raise ValueError((c, ids, line, sign, side(hi)))
            for _ in range(28):
                mid = (lo+hi)/2
                if sign * side(mid) > 0:
                    lo = mid
                else:
                    hi = mid
            v = at(hi)
            if dy == 0:
                v[1:] = p[i][1:]
            return hi, v

        t0, a = cut(start) if start else (0, at(0))
        t1, b = cut(end) if end else (len(segments), at(len(segments)))
        assert t1 > t0
        on(a)
        for k in range(count):
            step = (t1-t0)/count
            v = b if k == count-1 else at(t0+step*(k+1))
            off(2*at(t0+step*(k+.5)) - (a+v)/2)
            on(v)
            a = v

    if c in "ЫЬыь":
        last = ends[0]
        cross(12, 13, 0, 1)
        run(1, 12)
        close()
        run(13, last-1)
        cross(12, 13, last-1, last)
    elif c in "eе":
        if italic:
            run(0, 13)
            # The lower crossbar curves into the inner stem.
            run(14, 16)
            off(p[17] + .3*(p[16]-p[17]))
            arc(range(27, 33), start=(17, 18), count=1)
            run(33, 42)
            close()
            arc(range(27, 33), end=(19, 20), count=3)
            # In heavier weights the old control lies behind the new join.
            off(p[20] if p[20][0] > points[-1][0] else
                points[-1] + .25*(p[21]-points[-1]))
            run(21, 26)
        else:
            run(0, 14)
            cross(26, 27, 14, 15)
            run(28, 39)
            close()
            arc(range(18, 23), start=(16, 17))
            drop_endpoint()
            arc(range(22, 27), end=(16, 17))
    elif c in "ЦцЩщ":
        if c == "Ц":
            add(9)
            run(1, 7)
            cross(7, 0, 11, 12)
            add(12, 13, 8)
        elif c == "ц":
            run(0, 6)
            cross(6, 7, 11, 12)
            add(12, 13, 8, 9)
        else:
            run(0, 9)
            cross(9, 10, 15, 16)
            add(16, 17, 12, 13, 11)
    elif c == "н":
        add(4)
        cross(4, 5, 3, 0)
        cross(10, 11, 3, 0)
        add(11, 8, 9, 10)
        cross(10, 11, 1, 2)
        cross(4, 5, 1, 2)
        add(5, 6, 7)
    elif c == "Ж":
        run(4, 8)
        cross(2, 3, 8, 9)
        add(3, 0)
        cross(0, 1, 8, 9)
        run(9, 15)
        cross(0, 1, 15, 16)
        add(1, 2)
        cross(2, 3, 15, 16)
        add(16, 17)
    elif c in "Чч":
        s = ends[0]+1
        top = s-7 if c == "Ч" else 9
        run(0, top-1)
        arc(range(top, top+4), end=(s, s+1), count=2)
        add(s+1, s+2, s+3, s)
        arc([*range(top+4, s), 0], start=(s, s+1))
        drop_endpoint()
    elif c in "Ээ":
        left = 38 if c == "Э" else 39
        run(0, 10)
        arc(range(11, 16), end=(left, 41 if left == 38 else 38))
        add(left, left+1)
        arc(range(15, 20), start=(left+1, left+2))
        run(20, 37)
    elif c in "Юю":
        a, b, d, e = (4, 5, 6, 7) if c == "Ю" else (2, 3, 0, 1)
        top, bottom = ((3, 0), (1, 2)) if c == "Ю" else ((5, 6), (7, 4))
        ring = ends[2]+1
        mid = 17 if italic else 16
        arc(range(8, mid+1), end=bottom, count=4)
        cross(a, b, *bottom)
        add(b, d, e, a)
        cross(a, b, *top)
        arc(range(8, mid+1), start=top, count=4)
        run(mid+1, ring-1)
        close()
        run(ring, ends[3])
    elif c in "ft":
        l, r = ((15, 30) if italic else (4, 19)) if c == "f" else (19, 5)
        hi = l+1 if c == "f" else 4
        if c == "f":
            run(4, l)
        cross(l, hi, 1, 2)
        add(2, 3)
        cross(l, hi, 3, 0)
        run(hi, r)
        cross(r, r+1, 3, 0)
        add(0, 1)
        cross(r, r+1, 1, 2)
        run(r+1, ends[1])
    elif c == "K":
        run(10, 13)
        arc(range(1, 6), start=(13, 14))
        add(6, 7)
        cross(7, 8, 19, 20)
        add(20, 17)
        cross(17, 18, 9, 0)
        # The two diagonals can snap in opposite directions. Share the
        # displacement at the crotch rather than following just the leg.
        junction = points[-1]
        arm = p[0] + (p[9]-p[0])*((junction[0]-p[0][0])/(p[9][0]-p[0][0]))
        points[-1] = (junction+arm)/2
        cross(9, 0, 15, 16)
        add(16)
    elif c == "k":
        add(7, 8, 9)
        cross(9, 10, 1, 2)
        add(2, 3, 4)
        cross(4, 5, 13, 14)
        add(14, 11)
        cross(11, 12, 6, 0)
        cross(6, 0, 9, 10)
        add(10)
    elif c == "Q":
        a, b, d = (21, 26, 31) if italic else (20, 24, 28)
        run(8, a-1)
        arc([*range(a, b), 8], end=(3, 4))
        add(4, 5)
        arc([*range(a, b), 8], start=(5, 6), count=2)
        drop_endpoint()
        close()
        arc(range(b, d+1), end=(7, 0), count=2)
        add(0, 1)
        arc(range(b, d+1), start=(1, 2))
        run(d+1, ends[2])
    elif c in "+±×":
        if c == "±":
            run(0, 3)
            close()
            a, b = 8, 4
        else:
            a, b = 0, 4
        add(a)
        cross(a, a+1, b, b+3)
        add(b, b+1)
        cross(a, a+1, b+1, b+2)
        add(a+1, a+2)
        cross(a+2, a+3, b+1, b+2)
        add(b+2, b+3)
        cross(a+2, a+3, b+3, b)
        add(a+3)
    elif c == "^":
        run(4, 8)
        cross(8, 9, 2, 3)
        cross(10, 11, 2, 3)
        add(11)
    elif c in "#≠":
        if c == "≠" and italic:
            # Italic sources start the slash at the upper left.
            p[:4] = [p[3], *p[:3]]
        a, b = (8, 12) if c == "#" else (0, 4)
        d = 4 if c == "#" else 8
        add(a)
        for i in (d, b):
            cross(a, a+1, i, i+3)
            add(i, i+1)
            cross(a, a+1, i+1, i+2)
        add(a+1, a+2)
        if c == "#":
            cross(10, 11, 13, 14)
            cross(0, 1, 13, 14)
            add(1, 2)
        for i in (b, d):
            cross(2, 3, i+1, i+2)
            add(i+2, i+3)
            cross(2, 3, i+3, i)
        add(3)
        if c == "#":
            add(0)
            cross(0, 1, 4, 7)
            cross(10, 11, 4, 7)
            add(11)
            close()
            cross(10, 11, 5, 6)
            cross(0, 1, 5, 6)
            cross(0, 1, 12, 15)
            cross(10, 11, 12, 15)
    elif c == "™":
        add(0)
        cross(0, 1, 9, 10)
        add(10, 7, 8, 2, 3, 4, 13, 14, 11)
        cross(11, 12, 5, 6)
        add(6)
        close()
        add(15)
        cross(15, 16, 19, 22)
        run(19, 22)
        cross(17, 18, 19, 22)
        add(18)
    elif c == "¥":
        add(9, 10)
        cross(10, 11, 17, 18)
        add(18, 19)
        cross(10, 11, 16, 19)
        cross(10, 11, 13, 14)
        add(14, 15)
        cross(2, 3, 12, 15)
        add(3, 0)
        cross(0, 1, 4, 5)
        add(5, 6)
        cross(6, 7, 12, 15)
        add(12, 13)
        cross(8, 9, 13, 14)
        cross(8, 9, 16, 19)
        add(16, 17)
        cross(8, 9, 17, 18)
    elif c == "€":
        add(8, 9)
        run(10, 12)
        arc(range(13, 18), end=(3, 0))
        add(0, 1)
        arc(range(13, 22), start=(1, 2), end=(7, 4), count=2)
        add(4, 5)
        arc(range(17, 22), start=(5, 6))
        run(22, 28)
        arc(range(29, 34), end=(5, 6))
        add(6, 7)
        arc(range(29, 38), start=(7, 4), end=(1, 2), count=2)
        add(2, 3)
        arc(range(33, 38), start=(3, 0))
        add(38, 39)
    elif c == "£":
        add(28)
        run(1, 4)
        cross(4, 5, 40, 43)
        add(40, 41)
        cross(4, 5, 41, 42)
        run(5, 21)
        cross(21, 22, 41, 42)
        add(42, 43)
        cross(21, 22, 40, 43)
        arc([*range(22, 28), 0], end=(29, 30))
        run(30, 39)
    elif c == "$":
        left, right = (0, 1), (2, 3)
        add(0)
        arc(range(4, 9), start=left)
        arc(range(9, 14), end=left)
        arc(range(17, 26), start=left, count=4)
        drop_endpoint()
        arc(range(25, 30), end=left)
        add(1, 2)
        arc(range(29, 34), start=right)
        arc(range(34, 38), end=right)
        arc(range(41, 52), start=right, count=5)
        drop_endpoint()
        arc([51, 52, 53, 54, 4], end=right)
        add(3)
        close()
        arc(range(37, 42), start=left)
        drop_endpoint()
        arc(range(41, 52), end=left, count=2)
        close()
        arc(range(13, 18), start=right)
        drop_endpoint()
        arc(range(17, 26), end=right, count=2)
    elif c == "{":
        add(29)
        run(1, 14)
        arc([15, 16, 17, 18, 19, 0], end=(42, 43))
        arc(range(30, 36), start=(42, 43))
        run(36, 39)
        run(20, 28)
    elif c == "}":
        add(31)
        run(32, 39)
        run(20, 24)
        arc(range(25, 31), end=(41, 42))
        arc(range(0, 6), start=(41, 42))
        run(6, 19)
    else:
        raise ValueError(c)
    close()
    base = ends[{"Ы": 1, "ы": 1}.get(c, 0)]
    if c in "Ыы":
        run(ends[0]+1, base)
        close()
    groups = {"K": 3, "k": 3, "f": 2, "t": 2, "Э": 2, "э": 2, "Ж": 2, "Ч": 2, "ч": 2}
    if c in groups or c in "eеЫы":
        for j in range(groups.get(c, 2 if c in "Ыы" else 1), len(ends)):
            run(ends[j-1]+1, ends[j])
            close()
    return [list(map(round, v)) for v in points], tags, contours


def fitted(rows):
    # One signed value for each distinct y track, reused at every point
    # on the same horizontal. SCFS leaves subpixel x placement untouched.
    tracks = list(map(tuple, rows))
    unique = list(dict.fromkeys(tracks))
    cases = []
    for px, values in zip(SIZES, zip(*unique)):
        cases.append((px, bytes((0x41, len(values))) + struct.pack(f">{len(values)}h", *values)))
    body = select(cases, size=True)
    for i, track in enumerate(tracks):
        body += bytes((0xb1, i, len(unique)-unique.index(track)+1, 0x25, 0x48))
    return (assemble(f"MPPEM[] PUSH[] {SIZES.start} GTEQ[] MPPEM[] PUSH[] {SIZES.stop} LT[] AND[] IF[] SVTCA[0]")
            + body + assemble("CLEAR[] EIF[]"))


def resolve(font, italic):
    stream = BytesIO()
    font.save(stream)
    stream.seek(0)
    face = freetype.Face(stream)
    for name, c in drawings(font).items():
        g = font["glyf"][name]
        tracks = []
        for px in SIZES:
            face.set_pixel_sizes(0, px)
            face.load_glyph(font.getGlyphID(name), freetype.FT_LOAD_DEFAULT)
            tracks.append([y for _, y in face.glyph.outline.points])
        p = [Point([x, y, *ys]) for (x, y), ys in zip(g.coordinates, zip(*tracks), strict=True)]
        values, flags, ends = outline(c, g, p, italic)
        g.coordinates = GlyphCoordinates([v[:2] for v in values])
        g.flags = bytearray(flags)
        g.endPtsOfContours = ends
        g.numberOfContours = len(ends)
        # Two rounding ties differ between the Windows and FreeType interpreters.
        weight = font["OS/2"].usWeightClass
        if c == "Q" and weight == 500:
            for v in values:
                if v[1] == g.yMin:
                    v[2+24-SIZES.start] = -64
        if name == "uni0451" and weight == 800 and not italic:
            for v in values[ends[1]+1:]:
                v[2+12-SIZES.start] -= 60
        if c == "±":
            from weight_hints import fit_bars, separate_plusminus
            code = (assemble("SVTCA[0]") + fit_bars("plusminus", [v[1] for v in values])
                    + separate_plusminus())
        else:
            code = fitted([v[2:] for v in values])
        g.program.fromBytecode(code)
        m = font["maxp"]
        m.maxSizeOfInstructions = max(m.maxSizeOfInstructions, len(code))
