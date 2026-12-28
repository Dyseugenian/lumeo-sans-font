"""Check numeric symbol alignment and static/variable parity in DirectWrite."""
from statistics import median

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


def operator_center(sample):
    # A sloping terminal can have one fringe row just above 32/255 and
    # its counterpart just below. Use the median of three edge thresholds.
    _, top, stride, data = sample
    if max(data, default=0) < 32:
        raise ValueError("Missing operator")
    peaks = [max(data[i:i+stride]) for i in range(0, len(data), stride)]
    midpoints = []
    for threshold in (16, 32, 64):
        rows = [i for i, value in enumerate(peaks) if value >= threshold]
        if rows:
            midpoints.append(-top - (rows[0] + rows[-1] + 1) / 2)
    return median(midpoints)


def check_operators(dw, font, a, b, style):
    """Compare against the actual digits, independent of the build's fitting table."""
    digits = [font.getGlyphID(font.getBestCmap()[ord(c)]) for c in "0123456789"]
    for px in (9, 10, 11, 12, 14, 16, 18, 22, 24, 32, 38, 48, 51, 64):
        axis = median((h - d) / 2 for h, d in
                      (measure(dw, a, gid, px, 0) for gid in digits))
        for base in ("plus", "minus", "equal", "multiply", "divide", "approxequal",
                     "less", "greater", "lessequal", "greaterequal", "notequal",
                     "plusminus", "endash", "emdash", "colon"):
            for suffix in ("", ".tf"):
                name = base + ".case" + suffix
                gid = font.getGlyphID(name)
                label = f"{style} {name} {px}px"
                sample = raster(dw, a, gid, px, 0)
                if sample != raster(dw, b, gid, px, 0):
                    raise ValueError(f"Variable mismatch at {label}")
                if base in ("minus", "equal", "endash", "emdash") and max(sample[3], default=0) < 64:
                    raise ValueError(f"Faint horizontal stroke at {label}")
                if base == "colon":
                    midpoint = center(sample)
                else:
                    midpoint = operator_center(sample)
                if abs(midpoint - axis) > 0.75:
                    raise ValueError(f"{label} offset {midpoint - axis:.3f}px")


def check_symbols(dw, font, a, b, style):
    glyf = font["glyf"]
    names = [font.getBestCmap()[ord(c)] for c in "≡∼≪≫∝⊕⊖⊗⊘"]
    for name in names[-4:]:
        g = glyf[name]
        assert 0.95 <= (g.yMax - g.yMin) / glyf["one"].yMax <= 1.15, (style, name)
    for name in ("plusminus", "plusminus.tf", "plusminus.case", "plusminus.case.tf"):
        coords = glyf[name].getCoordinates(glyf)[0]
        assert coords[8][1] - coords[1][1] >= 190, (style, name)
        names.append(name)
    names.extend(("braceleft.case.tf", "braceright.case.tf", "endash.case.tf", "emdash.case.tf"))
    for name in names:
        gid = font.getGlyphID(name)
        for px in range(9, 33):
            for phase in range(3):
                label = style, name, px, phase
                sample = raster(dw, a, gid, px, phase)
                assert sample == raster(dw, b, gid, px, phase), label
                _, _, stride, data = sample
                assert max(data, default=0) >= 32, label
                if name.startswith("plusminus"):
                    # Require a clear row with visible ink on both sides.
                    rows = [max(data[i:i+stride]) for i in range(0, len(data), stride)]
                    ink = [i for i, value in enumerate(rows) if value >= 64]
                    assert ink and min(rows[ink[0]:ink[-1]+1]) < 40, (label, rows)


def check(dw, style):
    path = ROOT / f"fonts/static/LumeoSans-{style}.ttf"
    variable = ROOT / f"fonts/variable/LumeoSansVariable-{slope(style)}.ttf"
    a = face_for(dw, path)
    b = instance(dw, variable, STYLES[style])
    worst = (0, "")
    try:
        with TTFont(path) as font:
            check_operators(dw, font, a, b, style)
            check_symbols(dw, font, a, b, style)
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
