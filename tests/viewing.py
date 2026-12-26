"""Create offline DirectWrite reading samples at five apparent distances."""
import argparse
import base64
import ctypes as C
from math import ceil
from pathlib import Path
import struct
import zlib

import uharfbuzz as hb

from grid import PTR, ROOT, Run, W, method, release
from instances import factory, instance

WEIGHTS = (200, 300, 400, 500, 600, 649, 650, 700, 900)
DISTANCES = (25, 40, 60, 80, 120)
LINES = ("Sales 38%  © Lumeo™  ®  @site  $6", "№ 35  «Эти цены»  38%  9‰  50¢  § 3")


def render(dw, face, font, text, size):
    """Shape the line once, respecting kerning and fractional advances."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    if not all(g.codepoint for g in buf.glyph_infos):
        raise ValueError(f"Missing character in {text}")
    if any(p.x_offset or p.y_offset for p in buf.glyph_positions):
        raise ValueError("These samples require glyph offsets")
    n = len(buf.glyph_infos)
    glyphs = (C.c_uint16 * n)(*(g.codepoint for g in buf.glyph_infos))
    advances = (C.c_float * n)(*(p.x_advance * size / font.face.upem for p in buf.glyph_positions))
    run = Run(face, size, n, glyphs, C.cast(advances, PTR))
    analysis, box = PTR(), W.RECT()
    analyze = method(dw, 30, PTR, PTR, C.c_int, C.c_int, C.c_int, C.c_int,
                     C.c_float, C.c_float, PTR)
    analyze(dw, C.byref(run), None, 5, 0, 0, 1, 0, 0, C.byref(analysis))
    try:
        method(analysis, 3, C.c_int, PTR)(analysis, 0, C.byref(box))
        w, h = box.right - box.left, box.bottom - box.top
        data = C.create_string_buffer(w * h)
        method(analysis, 4, C.c_int, PTR, PTR, W.UINT)(analysis, 0, C.byref(box), data, w * h)
        if not any(data.raw):
            raise ValueError(f"Blank line at {size} px")
        return box.left, box.top, w, h, data.raw
    finally:
        release(analysis)


def png(width, height, data, dark):
    """Embed the native 8-bit coverage as a grayscale PNG without rehinting."""
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload +
                struct.pack(">I", zlib.crc32(tag + payload)))

    if not dark:
        data = data.translate(bytes(range(255, -1, -1)))
    rows = b"".join(b"\0" + data[i:i+width] for i in range(0, len(data), width))
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    image = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
             chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    return base64.b64encode(image).decode("ascii")


def sheet(dw, folders, slope, size, scale, dark):
    definitions, samples = [], []
    widest = 0
    for side, folder in enumerate(folders):
        path = folder / "variable" / f"LumeoSansVariable-{slope}.ttf"
        font = hb.Font(hb.Face(path.read_bytes()))
        for weight in WEIGHTS:
            face = instance(dw, path, weight)
            try:
                font.set_variations({"wght": weight})
                for line, text in enumerate(LINES):
                    x, y, w, h, data = render(dw, face, font, text, size * scale)
                    widest = max(widest, x + w)
                    key = f"sample-{side}-{weight}-{line}"
                    definitions.append(f'<image id="{key}" x="{x}" y="{y}" width="{w}" height="{h}" '
                                       f'href="data:image/png;base64,{png(w, h, data, dark)}"/>')
            finally:
                release(face)

    bg, fg = ("black", "white") if dark else ("white", "black")
    column = max(340, ceil(widest * 60 / min(DISTANCES)) + 28)
    width = 90 + column * len(folders)
    samples.append(f'<text x="16" y="24">{slope} · {size} px · {scale:.0%} · '
                   'Simulated distances relative to 60 cm at 100% zoom</text>')
    for side, title in enumerate(("Before", "After") if len(folders) == 2 else ("Current",)):
        samples.append(f'<text x="{90 + column * side}" y="52">{title}</text>')
    y = 60
    for cm in DISTANCES:
        factor = 60 / cm
        step = max(13, ceil(size * scale * factor * 1.45))
        y += 32
        samples.append(f'<text x="16" y="{y}">{cm} cm</text>')
        for weight in WEIGHTS:
            y += step
            samples.append(f'<text x="16" y="{y}">{weight}</text>')
            for line in range(len(LINES)):
                if line:
                    y += step
                for side in range(len(folders)):
                    x = 90 + column * side
                    samples.append(f'<use href="#sample-{side}-{weight}-{line}" '
                                   f'transform="translate({x} {y}) scale({factor})"/>')
            y += 6
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{y+24}" '
                      f'font-family="Segoe UI, sans-serif" font-size="13" fill="{fg}">',
                      f'<rect width="100%" height="100%" fill="{bg}"/>', '<defs>',
                      *definitions, '</defs>', *samples, '</svg>'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="Earlier fonts directory with variable TTFs")
    parser.add_argument("--size", type=int, default=9, choices=range(8, 19))
    parser.add_argument("--scale", type=int, default=100, choices=(100, 110, 125, 150, 175, 200))
    args = parser.parse_args()
    folders = ([args.baseline] if args.baseline else []) + [ROOT / "fonts"]
    out = ROOT / "build/viewing"
    out.mkdir(parents=True, exist_ok=True)
    dw = factory()
    try:
        for slope in ("Regular", "Italic"):
            for theme in ("light", "dark"):
                path = out / f"{slope}-{args.size}px-{args.scale}-{theme}.svg"
                path.write_text(sheet(dw, folders, slope, args.size, args.scale / 100, theme == "dark"),
                                encoding="utf8")
                print(path)
    finally:
        release(dw)


if __name__ == "__main__":
    main()
