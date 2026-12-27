"""Compare every static face with its variable instance in Windows DirectWrite."""
import argparse
import ctypes as C
import sys
import uuid
from ctypes import wintypes as W
from pathlib import Path

from fontTools.ttLib import TTFont

from grid import CHARS, PTR, ROOT, SIZES, STYLES, face_for, method, raster, release
from masters import slope


class AxisValue(C.Structure):
    _fields_ = [("tag", C.c_uint32), ("value", C.c_float)]


def factory():
    """IDWriteFactory6, the first version that creates variable instances directly."""
    iid, result = uuid.UUID("f3744d80-21f7-42eb-b35d-995bc72fc223").bytes_le, PTR()
    create = C.WinDLL("dwrite").DWriteCreateFactory
    create.restype, create.argtypes = C.HRESULT, [C.c_int, PTR, PTR]
    create(1, iid, C.byref(result))
    return result


def instance(dw, path, weight, opsz=None):
    file, reference, face = PTR(), PTR(), PTR()
    method(dw, 7, W.LPCWSTR, PTR, PTR)(dw, str(Path(path).resolve()), None, C.byref(file))
    values = [AxisValue(int.from_bytes(b"wght", "little"), weight)]
    if opsz is not None:
        values.append(AxisValue(int.from_bytes(b"opsz", "little"), opsz))
    axes = (AxisValue * len(values))(*values)
    method(dw, 48, PTR, C.c_uint32, C.c_int, PTR, C.c_uint32, PTR)(
        dw, file, 0, 0, axes, len(values), C.byref(reference))
    method(reference, 17, PTR)(reference, C.byref(face))
    release(reference)
    release(file)
    return face


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--styles", nargs="*", choices=STYLES, default=STYLES)
    parser.add_argument("--all-glyphs", action="store_true",
                        help="Compare every glyph at phase 0 instead of letters and digits at three phases")
    args = parser.parse_args()
    dw, failed, count = factory(), False, 0
    phases = (0,) if args.all_glyphs else range(3)
    for style in args.styles:
        path = args.fonts / f"static/LumeoSans-{style}.ttf"
        variable = args.fonts / f"variable/LumeoSansVariable-{slope(style)}.ttf"
        with TTFont(path) as font, TTFont(variable) as other:
            order, cmap = font.getGlyphOrder(), font.getBestCmap()
            if order != other.getGlyphOrder():
                raise SystemExit(f"{style}: glyph order differs from the variable font")
        names = order if args.all_glyphs else [cmap[ord(char)] for char in CHARS]
        a, b = face_for(dw, path), instance(dw, variable, STYLES[style])
        different = {}
        for name in names:
            glyph = order.index(name)
            for size in SIZES:
                for phase in phases:
                    count += 1
                    if raster(dw, a, glyph, size, phase) != raster(dw, b, glyph, size, phase):
                        different.setdefault(name, set()).add(size)
        for name, sizes in different.items():
            print(f"{style} {name}: differs at {', '.join(map(str, sorted(sizes)))} px")
        failed |= bool(different)
        print(f"{style}: {'DIFFERENT' if different else 'identical'}", flush=True)
        release(a)
        release(b)
    print(f"{count} pairs of rasters compared")
    sys.exit(failed)


if __name__ == "__main__":
    main()
