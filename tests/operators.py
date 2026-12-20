"""Check the hinted operator bars in DirectWrite across the variable weight axis."""
from fontTools.ttLib import TTFont

from grid import ROOT, release
from instances import factory, instance
from monochrome import mask


def transitions(dw, path, ids, slope):
    """Track single-weight jumps across the full changing part of the axis."""
    # Bound the peak and frequency separately so a jump cannot simply move
    # to the next weight. Leave a little room for Windows rasterizer rounding.
    for mode, limit, peak in (("rgb", 210, .18), ("gray", 440, .32)):
        previous = None
        changes = []
        for weight in range(200, 901):
            face = instance(dw, path, weight)
            try:
                coverage = {(ch, px): sum(mask(dw, face, gid, px, mode)[3])
                            for ch, gid in ids.items() for px in range(9, 33)}
            finally:
                release(face)
            if previous:
                for key, ink in coverage.items():
                    change = abs(ink / previous[key] - 1)
                    if change > .05:
                        changes.append((change, weight, key))
            previous = coverage
        worst = max(changes, default=(0, None, None))
        print(f"{slope} {mode}: {len(changes)} jumps over 5%, peak {worst[0]:.2%}")
        yield mode, len(changes), worst, limit, peak


def main():
    totals = {}
    dw = factory()
    try:
        for slope in ("Regular", "Italic"):
            path = ROOT / "fonts/variable" / f"LumeoSansVariable-{slope}.ttf"
            with TTFont(path) as font:
                ids = {ch: font.getGlyphID(font.getBestCmap()[ord(ch)]) for ch in "+≠"}
            face = instance(dw, path, 350)
            try:
                for mode in ("gray", "rgb"):
                    for phase in range(3):
                        for ch, px, expected in (("+", 12, {-4}), ("+", 13, {-5}),
                                                 ("≠", 20, {-8, -4})):
                            _, top, width, data = mask(dw, face, ids[ch], px, mode, phase)
                            stride = width * (3 if mode == "rgb" else 1)
                            ink = [sum(data[i:i+stride]) for i in range(0, len(data), stride)]
                            # Only the bars should exceed half the peak coverage.
                            rows = {top+i for i, v in enumerate(ink) if v * 2 > max(ink)}
                            tag = slope, mode, phase, ch, px
                            assert rows == expected, (tag, rows)
                            if ch == "≠":
                                a, b = (ink[y-top] for y in sorted(rows))
                                assert abs(a-b) < .05*max(a, b), (tag, a, b)
                                assert max(v for i, v in enumerate(ink)
                                           if top+i not in rows) < .30*max(ink), tag
            finally:
                release(face)
            for mode, count, worst, limit, peak in transitions(dw, path, ids, slope):
                totals[mode] = totals.get(mode, 0) + count
                assert worst[0] <= peak, (slope, mode, worst)
                assert totals[mode] <= limit, (mode, totals[mode], limit)
    finally:
        release(dw)
    print("DirectWrite: 36 variable operator bar comparisons passed")


if __name__ == "__main__":
    main()
