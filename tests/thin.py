"""Check the full weight plateau against the actual ExtraLight rasters."""
from fontTools.ttLib import TTFont

from grid import CHARS, ROOT, face_for, release
from instances import factory, instance
from monochrome import mask


def check(dw, italic):
    style = "Italic" if italic else ""
    slope = style or "Regular"
    static = ROOT / "fonts/static"
    variable = ROOT / f"fonts/variable/LumeoSansVariable-{slope}.ttf"
    extra = static / f"LumeoSans-ExtraLight{style}.ttf"
    with TTFont(extra) as font:
        cmap = font.getBestCmap()
        ids = {c: font.getGlyphID(cmap[ord(c)]) for c in CHARS + ":%±₽"}
    reference = face_for(dw, extra)
    try:
        probes = [(c, px, mode, 0) for c in "NЖыфвCXS9:%±₽"
                  for px in (10, 14, 24, 64) for mode in ("mono", "gray", "rgb")]
        display = [(c, px, "rgb", phase) for c in CHARS
                   for px in (32, 48, 56, 64, 72, 80, 96) for phase in range(3)]
        expected = {(c, px, mode, phase): mask(dw, reference, ids[c], px, mode, phase)
                    for c, px, mode, phase in probes + display}
        for w in [None, *range(100, 201)]:
            face = (face_for(dw, static / f"LumeoSans-Thin{style}.ttf") if w is None
                    else instance(dw, variable, w))
            try:
                cases = expected if w in (None, 100, 199, 200) else probes
                for key in cases:
                    c, px, mode, phase = key
                    if mask(dw, face, ids[c], px, mode, phase) != expected[key]:
                        raise ValueError(f"{slope} {w or 'Thin'} {key} differs from ExtraLight")
            finally:
                release(face)
    finally:
        release(reference)


if __name__ == "__main__":
    dw = factory()
    try:
        for italic in (False, True):
            check(dw, italic)
    finally:
        release(dw)
    print("DirectWrite: 100–200 matched ExtraLight in both slopes")
