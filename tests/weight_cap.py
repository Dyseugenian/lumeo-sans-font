"""Exercise both sides of every small-size weight ceiling in DirectWrite."""
from contextlib import ExitStack

from fontTools.ttLib import TTFont

from grid import ROOT, face_for, release
from instances import factory, instance
from legibility import CORE
from monochrome import mask


def main():
    pairs = 0
    with ExitStack() as stack:
        dw = factory()
        stack.callback(release, dw)
        for slope in ("Regular", "Italic"):
            path = ROOT / "fonts/variable" / f"LumeoSansVariable-{slope}.ttf"
            with TTFont(path) as font:
                ids = {c: font.getGlyphID(font.getBestCmap()[ord(c)]) for c in CORE}
                ids["4.tf"] = font.getGlyphID("four.tf")
            faces = {}
            for weight in (650, 700, 700.25, 750, 750.25, 800, 800.25, 850, 850.25, 900):
                faces[weight] = instance(dw, path, weight)
                stack.callback(release, faces[weight])
            suffix = "Italic" if slope == "Italic" else ""
            for style in ("ExtraBold", "Black"):
                static = ROOT / "fonts/static" / f"LumeoSans-{style}{suffix}.ttf"
                faces[style] = face_for(dw, static)
                stack.callback(release, faces[style])
            def ink(weight, px):
                return sum(sum(mask(dw, faces[weight], ids[c], px, "gray")[3])
                           for c in "HnOВНве08")

            for px, cap in ((7, 700), (8, 700), (9, 700), (10, 750), (11, 800), (12, 850)):
                keys = [cap + .25, "Black"]
                if cap < 800:
                    keys.append("ExtraBold")
                for mode in ("gray", "rgb", "mono"):
                    for phase in range(1 if mode == "mono" else 3):
                        for c, gid in ids.items():
                            def render(key):
                                return mask(dw, faces[key], gid, px, mode, phase, allow_empty=True)
                            target = render(900)
                            for key in keys:
                                assert render(key) == target, (slope, px, mode, phase, c, key)
                                pairs += 1
                            if px >= 9 and mode != "mono":
                                old, new = sum(render(cap)[3]), sum(target[3])
                                assert old and abs(new-old)*20 <= old, (slope, px, mode, phase, c, old, new)
                # The plateau must begin at the intended weight, and end at 13.
                assert ink(cap - 50, px) < ink(900, px), (slope, px, cap)
                assert abs(ink(cap, px) / ink(900, px) - 1) < .025, (slope, px, cap)
            for px in (13, 16, 32):
                assert ink(850, px) < ink(900, px), (slope, px)
    print(f"{pairs:,} capped mask comparisons passed")


if __name__ == "__main__":
    main()
