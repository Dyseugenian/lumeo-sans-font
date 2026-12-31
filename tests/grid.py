"""DirectWrite regression test for the vertical pixel grid of Lumeo Sans."""
import argparse
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import sys
from collections import defaultdict
import uuid

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from masters import STYLES
CHARS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
         "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
         "абвгдеёжзийклмнопрстуфхцчшщъыьэюя0123456789")
SIZES = range(9, 33)
PTR = C.c_void_p


class Run(C.Structure):
    _fields_ = [("face", PTR), ("size", C.c_float), ("count", C.c_uint32),
                ("indices", C.POINTER(C.c_uint16)), ("advances", PTR),
                ("offsets", PTR), ("sideways", W.BOOL), ("bidi", C.c_uint32)]


def method(obj, slot, *args, result=C.HRESULT):
    # COM methods use the interface vtable, including three IUnknown entries.
    table = C.cast(obj, C.POINTER(C.POINTER(PTR))).contents
    return C.WINFUNCTYPE(result, PTR, *args)(table[slot])


def release(obj):
    method(obj, 2, result=W.ULONG)(obj)


def factory():
    iid = uuid.UUID("b859ee5a-d838-4b5b-a2e8-1adc7d93db48").bytes_le
    obj = PTR()
    create = C.WinDLL("dwrite").DWriteCreateFactory
    create.restype = C.HRESULT
    create.argtypes = [C.c_int, PTR, PTR]
    create(1, iid, C.byref(obj))
    return obj


def face_for(dw, path):
    file, face = PTR(), PTR()
    method(dw, 7, W.LPCWSTR, PTR, PTR)(dw, str(path.resolve()), None, C.byref(file))
    try:
        # IDWriteFactory::CreateFontFace, DWRITE_FONT_FACE_TYPE_TRUETYPE
        method(dw, 9, C.c_int, W.UINT, PTR, W.UINT, C.c_int, PTR)(
            dw, 1, 1, C.byref(file), 0, 0, C.byref(face))
    finally:
        release(file)
    return face


def raster(dw, face, glyph, px, phase):
    run = Run(face, px, 1, C.pointer(C.c_uint16(glyph)))
    analysis, rect = PTR(), W.RECT()
    # NATURAL_SYMMETRIC, NATURAL measuring, RGB coverage before monitor gamma.
    analyze = method(dw, 23, PTR, C.c_float, PTR, C.c_int, C.c_int,
                     C.c_float, C.c_float, PTR)
    analyze(dw, C.byref(run), 1, None, 5, 0, phase / 3, 0, C.byref(analysis))
    try:
        method(analysis, 3, C.c_int, PTR)(analysis, 1, C.byref(rect))
        stride = 3 * (rect.right - rect.left)
        if not stride or rect.bottom == rect.top:
            return 0, 0, 0, b''
        data = C.create_string_buffer(stride * (rect.bottom - rect.top))
        method(analysis, 4, C.c_int, PTR, PTR, W.UINT)(
            analysis, 1, C.byref(rect), data, len(data))
    finally:
        release(analysis)
    return rect.left, rect.top, stride, data.raw


def measure(dw, face, glyph, px, phase, split=False):
    _, top, stride, mask = raster(dw, face, glyph, px, phase)
    if not stride:
        raise ValueError(f"Blank glyph {glyph} at {px}px")
    rows = [top + y // stride for y in range(0, len(mask), stride)
            if max(mask[y:y + stride]) >= 32]
    if not rows:
        raise ValueError(f"Empty mask for glyph {glyph} at {px}px")
    bounds = -rows[0], rows[-1] + 1
    if not split:
        return bounds
    # A single shorter stem can be hidden by the opposite stem in the full box.
    halves = []
    for start, stop in ((0, stride // 2), (stride // 2, stride)):
        side = [top + y // stride for y in range(0, len(mask), stride)
                if max(mask[y + start:y + stop]) >= 32]
        halves.append((-side[0], side[-1] + 1) if side else (0, 0))
    return bounds, halves


REFERENCE = Path(__file__).with_name("grid.txt")


def sample(dw, path, errors):
    with TTFont(path) as font:
        cmap = font.getBestCmap()
        ids = {ch: font.getGlyphID(cmap[ord(ch)]) for ch in CHARS}
    face = face_for(dw, path)
    try:
        letters = {}
        for ch, glyph in ids.items():
            values = []
            for px in SIZES:
                for phase in range(3):
                    if ch in "мМMНнHПпИи":
                        bounds, halves = measure(dw, face, glyph, px, phase, split=True)
                        if halves[0] != halves[1]:
                            errors.append(f"{path.stem} {ch} {px}px phase={phase}/3 "
                                          f"left/right mismatch {halves}")
                    else:
                        bounds = measure(dw, face, glyph, px, phase)
                    values.append(bounds)
            letters[ch] = values
        return letters
    finally:
        release(face)


def signature(values):
    # Each token covers one size. Collapse identical horizontal phases.
    tokens = []
    for i in range(0, len(values), 3):
        group = values[i:i + 3]
        if len(set(group)) == 1:
            group = group[:1]
        tokens.append(",".join(f"{top}/{bottom}" for top, bottom in group))
    return " ".join(tokens)


def snapshot(samples):
    groups = defaultdict(list)
    for style, letters in samples.items():
        for ch, values in letters.items():
            groups[signature(values)].append(style + "=" + ch)
    lines = ["# DirectWrite 9..32 px, top/depth in pixels from baseline.",
             "# Commas separate phases 0, 1/3, 2/3 when bounds differ."]
    for token, names in groups.items():
        members = defaultdict(str)
        for name in names:
            style, ch = name.split("=")
            members[style] += ch
        lines.append(" ".join(f"{s}={chars}" for s, chars in members.items()) + " | " + token)
    return "\n".join(lines) + "\n"


def reference():
    result = {}
    for line in REFERENCE.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        names, tokens = line.split(" | ")
        bounds = []
        for token in tokens.split():
            group = [tuple(map(int, item.split("/"))) for item in token.split(",")]
            if len(group) not in (1, 3):
                raise ValueError(token)
            bounds.extend(group * 3 if len(group) == 1 else group)
        if len(bounds) != 3 * len(SIZES):
            raise ValueError(line)
        for member in names.split():
            style, chars = member.split("=")
            for ch in chars:
                result[style, ch] = bounds
    return result


def verify(samples):
    expected = reference()
    # Thin now aliases ExtraLight. Keep the reviewed grid file unchanged.
    for style in ("Thin", "ThinItalic"):
        for ch in CHARS:
            expected[style, ch] = expected[style.replace("Thin", "ExtraLight"), ch]
    # Reviewed height changes relative to the original grid. Shift the
    # accent tops too, keeping the recorded baseline and depth untouched.
    caps = {10: -1, 17: 1, 25: -1}
    ascenders = (7, 8, 8, 9, 9, 10, 11, 12, 12, 13, 14, 15,
                 15, 16, 16, 17, 18, 19, 20, 20, 21, 21, 22, 23)
    for (style, ch), values in expected.items():
        if ch in "bdhkl":
            expected[style, ch] = [(ascenders[i // 3], depth) for i, (_, depth) in enumerate(values)]
        elif ch == "i" and STYLES[style] >= 300:
            # The round dot loses one visible row at the top, including
            # Light's fractional drop. Preserve the recorded baseline.
            expected[style, ch] = [(top - int(16 <= SIZES[i // 3] <= 18), depth)
                                   for i, (top, depth) in enumerate(values)]
        elif ch.isupper() or ch.isdigit():
            expected[style, ch] = [(top + caps.get(SIZES[i // 3], 0), depth)
                                   for i, (top, depth) in enumerate(values)]
    # Reviewed Black changes at the ceiling. The dots at 9 ppem follow
    # Bold. The bottom of Ф and the italic f ascender follow ExtraBold.
    for suffix in ("", "Italic"):
        for px, chars, master in ((9, "ij" + ("ё" if suffix else ""), "Bold"),
                                  (10, "Ф", "ExtraBold"), (11, "Ф", "ExtraBold"),
                                  (12, "f" if suffix else "", "ExtraBold")):
            start = SIZES.index(px) * 3
            for ch in chars:
                # Several glyphs share each decoded reference row.
                key = "Black" + suffix, ch
                bounds = expected[key].copy()
                bounds[start:start+3] = expected[master + suffix, ch][start:start+3]
                expected[key] = bounds
    # Both dots follow the reviewed i top. Retain the recorded j descender.
    for style in samples:
        expected[style, "j"] = [(top, depth) for (top, _), (_, depth) in
                                zip(expected[style, "i"], expected[style, "j"], strict=True)]
    errors = []
    for style, letters in samples.items():
        for ch, values in letters.items():
            for index, actual in enumerate(values):
                px, phase = SIZES[index // 3], index % 3
                target = expected[style, ch][index]
                # These invariants also apply if the reference is regenerated.
                if ch in "вмМM":
                    anchor = {"в": "н", "м": "н", "М": "Н", "M": "H"}[ch]
                    target = letters[anchor][index][0], 0
                elif ch == "3":
                    target = letters["1"][index][0], target[1]
                if actual != target or actual != expected[style, ch][index]:
                    if actual == target:
                        target = expected[style, ch][index]
                    errors.append(f"{style} U+{ord(ch):04X} {ch} {px}px phase={phase}/3 "
                                  f"top/depth expected {target}, got {actual}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts/static")
    parser.add_argument("--candidate", action="store_true",
                        help="Save candidate bounds in build/ for manual review")
    args = parser.parse_args()
    errors = []
    dw = factory()
    try:
        samples = {s: sample(dw, args.fonts / f"LumeoSans-{s}.ttf", errors) for s in STYLES}
    finally:
        release(dw)
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    if args.candidate:
        (out / "grid-candidate.txt").write_text(snapshot(samples), encoding="utf-8")
    errors.extend(verify(samples))
    report = out / "grid-report.txt"
    count = len(STYLES) * len(CHARS) * len(SIZES) * 3
    summary = f"DirectWrite: {len(errors)} grid errors across {count} samples"
    notes = []
    for ch in "вгжиклмнптхчшъыья":
        for style, letters in samples.items():
            for i, px in enumerate(SIZES):
                top = letters[ch][3*i][0]
                anchor = letters["н"][3*i][0]
                if top != anchor:
                    notes.append(f"Note: {style} {ch} {px}px top={top}, н={anchor}")
    report.write_text("\n".join([summary, *notes, *errors]) + "\n", encoding="utf-8")
    print(summary)
    if errors:
        print(*errors[:8], sep="\n")
        sys.exit(f"Review {report}")


if __name__ == "__main__":
    main()
