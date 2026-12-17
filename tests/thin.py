"""Guard the Thin weight floor and its separation from ExtraLight."""
from itertools import groupby

from fontTools.ttLib import TTFont

from grid import CHARS, ROOT, face_for, raster, release
from instances import factory, instance


def stems(stride, buf):
    # Sample above the bowl or crossbar. Each disconnected ink run is a
    # vertical stroke. Sum its RGB coverage in equivalent solid pixels.
    start = (len(buf) // stride // 5) * stride
    row = buf[start:start + stride]
    return [sum(run) / 765 for ink, run in groupby(row, key=bool) if ink]


def check(dw, italic):
    style = "Italic" if italic else ""
    slope = style or "Regular"
    thin = ROOT / f"fonts/static/LumeoSans-Thin{style}.ttf"
    extra = ROOT / f"fonts/static/LumeoSans-ExtraLight{style}.ttf"
    variable = ROOT / f"fonts/variable/LumeoSansVariable-{slope}.ttf"
    with TTFont(thin) as font:
        cmap = font.getBestCmap()
        ids = {c: font.getGlyphID(cmap[ord(c)]) for c in CHARS}
    a = face_for(dw, thin)
    b = face_for(dw, extra)
    v = instance(dw, variable, 100)
    try:
        for px in (32, 48, 56, 64, 72, 80, 96):
            for phase in range(3):
                ink = heavier = 0
                for ch, gid in ids.items():
                    sample = raster(dw, a, gid, px, phase)
                    if sample != raster(dw, v, gid, px, phase):
                        raise ValueError(f"{slope} {ch} at {px}px differs from variable")
                    _, _, stride, buf = sample
                    ink += sum(buf)
                    heavier += sum(raster(dw, b, gid, px, phase)[3])
                    if px == 64 and ch in "HЫШНПЦышнпц":
                        widths = stems(stride, buf)
                        expected = 3 if ch in "Шш" else 2
                        if (len(widths) != expected or min(widths) < 1.5
                                or max(widths) > min(widths) * 1.05):
                            raise ValueError(f"{slope} {ch} phase {phase}: {widths}")
                if not 0.55 < ink / heavier < 0.85:
                    raise ValueError(f"{slope} {px}px Thin/ExtraLight coverage {ink/heavier:.3f}")
    finally:
        for face in (a, b, v):
            release(face)


if __name__ == "__main__":
    dw = factory()
    try:
        for italic in (False, True):
            check(dw, italic)
    finally:
        release(dw)
    print("DirectWrite: Thin display weights passed")
