"""Render README specimens on Windows with the dependencies from tests/requirements.txt."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import sys

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from grid import face_for, raster, release
from instances import factory

BLUE, INK, LIME = "#323ae1", "#141735", "#e3ff92"
REG = ROOT / "fonts/static/LumeoSans-Regular.ttf"
parts = []


@lru_cache(None)
def font(style):
    path = REG.with_name(f"LumeoSans-{style}.ttf")
    return hb.Font(hb.Face(path.read_bytes())), TTFont(path).getGlyphSet()


def shape(text, style="Regular", tabular=False):
    face, _ = font(style)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face, buf, {"tnum": tabular})
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if not info.codepoint:
            raise ValueError(text)
        yield info.codepoint, pos


def label(x, y, text, size, style="Regular", color=INK, right=False, tabular=False, track=0):
    face, glyphs = font(style)
    scale = size / face.face.upem
    run = list(shape(text, style, tabular))
    width = sum(p.x_advance * scale + track for _, p in run) - track
    x -= width if right else 0
    pen = SVGPathPen(glyphs, ntos=lambda n: str(round(n, 2)))
    for gid, p in run:
        transform = (scale, 0, 0, -scale, x + scale*p.x_offset, y - scale*p.y_offset)
        glyphs[face.get_glyph_name(gid)].draw(TransformPen(pen, transform))
        x += scale*p.x_advance + track
    parts.append(f'<path fill="{color}" d="{pen.getCommands()}"/>')


def rect(x, y, w, h, fill):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>')


def save(name, w, h, title):
    body = "\n".join(parts)
    data = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">\n<title>{title}</title>\n{body}\n</svg>\n')
    (ROOT / f"docs/{name}.svg").write_text(data, encoding="utf8", newline="\n")
    parts.clear()


def usage():
    rect(0, 0, 1100, 948, "#f8f9ff")
    rect(0, 0, 1100, 308, "#e8eaff")
    label(52, 55, "01    DISPLAY   /   ЗАГОЛОВКИ", 16, "SemiBold", BLUE, track=1.1)
    label(48, 158, "Northern lights", 83, "SemiBold")
    label(48, 247, "Северное сияние", 77, "LightItalic", BLUE)
    parts.append('<g fill="none" stroke="#323ae1" stroke-width="2">')
    for i in range(44):
        a = i / 43
        parts.append(f'<ellipse rx="168" ry="63" transform="translate({854+245*a:.2f} '
                     f'{342-409*a:.2f}) rotate({-58+134*a:.2f})"/>')
    parts.append('</g>')
    rect(0, 308, 1100, 358, "#f8f9ff")
    rect(550, 352, 1, 268, "#cdd0e4")
    label(52, 371, "02    SCHEDULE   /   РАСПИСАНИЕ", 16, "SemiBold", BLUE, track=1)
    label(599, 371, "03    PRICES   /   ЦЕНЫ", 16, "SemiBold", BLUE, track=1)
    for i, (time, place, item, price) in enumerate([
        ("08:05", "Helsinki", "Ticket", "€24.50"),
        ("12:40", "Таллин", "Багаж", "€12.00"),
        ("17:15", "Riga", "Discount", "−€3.65"),
        ("21:30", "Вильнюс", "Итого", "€32.85"),
    ]):
        y = 438 + 57*i
        label(52, y, time, 32, "Medium", BLUE, tabular=True)
        label(221, y, place, 32)
        label(599, y, item, 32, "SemiBold" if i == 3 else "Regular")
        label(1048, y, price, 32, "SemiBold" if i == 3 else "Medium",
              BLUE if i == 2 else INK, right=True, tabular=True)
        if i == 2:
            rect(599, y+16, 449, 1, "#cdd0e4")
    rect(0, 666, 1100, 282, INK)
    label(52, 728, "04    DATA   /   ДАННЫЕ", 16, "SemiBold", LIME, track=1)
    for x, text, sub in [(52, "+12.8%", "Growth   /   Рост"), (408, "−4.5 °C", "Air   /   Воздух"),
                         (757, "±0.03", "Error   /   Погрешность")]:
        label(x, 816, text, 60, "Medium", "white")
        label(x, 858, sub, 21, "Regular", "#bdc2ee")
    rect(52, 885, 996, 1, "#363955")
    label(52, 926, "0 1 2 3 4 5 6 7 8 9", 26, "Medium", LIME, tabular=True)
    label(1048, 926, "№   #   @   &   ₽   $   £   ‰   ×   ÷   ≈   ≤   ≥   ∑   √   ∞", 25, "Medium", "white", True)
    save("usage", 1100, 948, "Lumeo Sans — Northern lights / Северное сияние")


def pixels(dw, face, text, px, x, y, zoom):
    # Keep each coverage sample on its original grid. Collapse RGB to grey.
    masks = defaultdict(int)
    offset = 0
    for gid, p in shape(text):
        origin, phase = divmod(round((offset + p.x_offset)*px*3/font("Regular")[0].face.upem), 3)
        left, top, stride, data = raster(dw, face, gid, px, phase)
        for i in range(0, len(data), 3):
            key = (origin + left + i % stride // 3, top + i // stride)
            masks[key] = max(masks[key], round(sum(data[i:i+3])/3))
        offset += p.x_advance
    groups = defaultdict(list)
    for (u, v), alpha in masks.items():
        if alpha:
            groups[alpha].append(f"M{u} {v}h1v1h-1Z")
    parts.append(f'<g transform="translate({x} {y}) scale({zoom})" fill="{INK}" shape-rendering="crispEdges">')
    for alpha, path in sorted(groups.items()):
        parts.append(f'<path opacity="{alpha/255:.4f}" d="{"".join(path)}"/>')
    parts.append("</g>")


def density():
    rect(0, 0, 900, 391, "#f8f9ff")
    for x, name in [(31, "14.4 PT"), (196, "1×   ORIGINAL"), (554, "3×   DETAIL")]:
        label(x, 41, name, 14, "SemiBold", BLUE, track=1.1)
    dw = factory()
    face = face_for(dw, REG)
    try:
        for i, dpi in enumerate((100, 75, 50)):
            px = round(14.4*dpi/72)
            y = 121 + 108*i
            rect(30, y-58, 840, 1, "#cdd0e4")
            label(30, y-4, f"{dpi} DPI", 23, "SemiBold")
            label(31, y+20, f"{px} px", 16, "Medium", BLUE)
            pixels(dw, face, "Gate 3   /   Выход 3   ·   08:45", px, 196, y, 1)
            pixels(dw, face, "Aa Яя 3:8", px, 554, y+round(px*.65), 3)
    finally:
        release(face)
        release(dw)
    save("density", 900, 391, "Lumeo Sans Regular — 100, 75 and 50 DPI at 14.4 pt")


if __name__ == "__main__":
    usage()
    density()
