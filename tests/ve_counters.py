"""Check the relative sizes of lowercase Cyrillic ve counters in DirectWrite."""
from fontTools.ttLib import TTFont

from grid import ROOT, raster, release
from instances import factory, instance


def counter_areas(stride, buf):
    """Measure enclosed white coverage between the stem and the right arc."""
    h = len(buf) // stride
    rows = []
    for y in range(h):
        row = buf[y*stride:(y+1)*stride]
        # Take the inner edges of the two darkest strokes in each row.
        center = stride // 2
        left = max(range(center - 1, -1, -1), key=row.__getitem__)
        right = max(range(center, stride), key=row.__getitem__)
        rows.append(sum(255 - v for v in row[left+1:right]))
    mid = min(range(h//2 - 2, h//2 + 2), key=lambda y: (rows[y], abs(2*y+1-h)))
    return sum(rows[:mid]) / 765, sum(rows[mid+1:]) / 765


def check_ve(path):
    with TTFont(path) as font:
        gid = font.getGlyphID(font.getBestCmap()[0x0432])
    dw = factory()
    errors = []
    count = 0
    try:
        for weight in range(400, 901, 1):
            face = instance(dw, path, weight)
            try:
                for px in range(20, 33):
                    for phase in range(3):
                        _, _, stride, buf = raster(dw, face, gid, px, phase)
                        top, bottom = counter_areas(stride, buf)
                        count += 1
                        if min(top, bottom) <= 0 or top >= bottom:
                            errors.append((weight, px, phase, round(top, 2), round(bottom, 2)))
            finally:
                release(face)
    finally:
        release(dw)
    if errors:
        raise SystemExit(f"U+0432 inverted or closed counters: {len(errors)} failures "
                         f"(weight, px, phase, upper, lower): {errors[:10]}")
    print(f"DirectWrite: {count} U+0432 counter comparisons passed")


if __name__ == "__main__":
    check_ve(ROOT / "fonts/variable/LumeoSansVariable-Regular.ttf")
