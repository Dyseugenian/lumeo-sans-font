"""Check the hinted operator bars in DirectWrite at the Light/Regular midpoint."""
from fontTools.ttLib import TTFont

from grid import ROOT, release
from instances import factory, instance
from monochrome import mask


def main():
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
    finally:
        release(dw)
    print("DirectWrite: 36 variable operator bar comparisons passed")


if __name__ == "__main__":
    main()
