"""Guard the Thin weight floor and its separation from ExtraLight."""
from itertools import groupby
from math import hypot
from statistics import mean

from fontTools.ttLib import TTFont

from grid import CHARS, ROOT, face_for, raster, release
from instances import factory, instance


def diagonal(stride, buf):
    """Fit the centre of the N diagonal, then project coverage onto its normal."""
    height = len(buf) // stride
    samples = []
    for y in range(height // 3, height - height // 3):
        row = buf[y * stride:(y + 1) * stride]
        runs = [list(run) for ink, run in groupby(enumerate(row), lambda p: bool(p[1])) if ink]
        if len(runs) != 3:
            raise ValueError(f"N at row {y}: expected two stems and one diagonal")
        ink = sum(v for _, v in runs[1])
        x = sum(i * v for i, v in runs[1]) / (3 * ink)
        samples.append((y, x, ink / 765))
    mid = mean(y for y, _, _ in samples)
    slope = sum((y - mid) * x for y, x, _ in samples) / sum((y - mid)**2 for y, _, _ in samples)
    return mean(width for _, _, width in samples) / hypot(1, slope)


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
        points = font["glyf"]["N"].coordinates
        # Perpendicular distance from the opposite edge to the long segment.
        x, y = points[2]
        u, v = points[3]
        m, n = points[17]
        width = abs((u-x)*(n-y) - (v-y)*(m-x)) / hypot(u-x, v-y)
        target = width / font["head"].unitsPerEm
    a = face_for(dw, thin)
    b = face_for(dw, extra)
    v = instance(dw, variable, 100)
    left = instance(dw, variable, 149)
    right = instance(dw, variable, 150)
    try:
        for px in range(16, 97):
            for phase in range(3):
                sample = raster(dw, a, ids["N"], px, phase)
                if sample != raster(dw, v, ids["N"], px, phase):
                    raise ValueError(f"{slope} N at {px}px differs from variable")
                ratio = diagonal(*sample[2:]) / (target * px)
                if not 0.9 <= ratio <= 1.1:
                    raise ValueError(f"{slope} N {px}px phase {phase}: {ratio:.2%} of design width")
                before, after = (diagonal(*raster(dw, face, ids["N"], px, phase)[2:])
                                 for face in (left, right))
                if abs(after / before - 1) > 0.05:
                    raise ValueError(f"{slope} N {px}px phase {phase}: diagonal jumps at 150")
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
        for face in (a, b, v, left, right):
            release(face)


if __name__ == "__main__":
    dw = factory()
    try:
        for italic in (False, True):
            check(dw, italic)
    finally:
        release(dw)
    print("DirectWrite: Thin display weights passed")
