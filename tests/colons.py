"""Check numeric colon alignment and static/variable parity in DirectWrite."""
from fontTools.ttLib import TTFont

from grid import ROOT, SIZES, STYLES, face_for, measure, raster, release
from instances import factory, instance
from masters import slope


def center(sample):
    _, top, stride, mask = sample
    rows = [sum(mask[i:i + stride]) for i in range(0, len(mask), stride)]
    # Give each dot equal weight even when subpixel rounding changes its ink.
    mid = len(rows) // 2
    dots = []
    for start, part in ((0, rows[:mid]), (mid, rows[mid:])):
        if not sum(part):
            raise ValueError("Missing colon dot")
        dots.append(start + sum((y + 0.5) * ink for y, ink in enumerate(part)) / sum(part))
    return -top - sum(dots) / 2


def check(dw, style):
    path = ROOT / f"fonts/static/LumeoSans-{style}.ttf"
    variable = ROOT / f"fonts/variable/LumeoSansVariable-{slope(style)}.ttf"
    a = face_for(dw, path)
    b = instance(dw, variable, STYLES[style])
    worst = (0, "")
    try:
        with TTFont(path) as font:
            for name in ("colon.case", "colon.case.tf", "colon.case.ss07", "colon.case.tf.ss07"):
                gid = font.getGlyphID(name)
                digit = font.getGlyphID("one.tf" if ".tf" in name else "one")
                for px in SIZES:
                    height, depth = measure(dw, a, digit, px, 0)
                    for phase in range(3):
                        sample = raster(dw, a, gid, px, phase)
                        label = f"{style} {name} {px}px phase {phase}"
                        if sample != raster(dw, b, gid, px, phase):
                            raise ValueError(f"Variable mismatch at {label}")
                        error = abs(center(sample) - (height - depth) / 2)
                        worst = max(worst, (error, label))
    finally:
        release(a)
        release(b)
    return worst


if __name__ == "__main__":
    dw = factory()
    try:
        error, label = max(check(dw, style) for style in STYLES)
        print(f"DirectWrite numeric colons: maximum offset {error:.3f}px at {label}")
        if error > 0.25:
            raise SystemExit("Numeric colon is off centre")
    finally:
        release(dw)
