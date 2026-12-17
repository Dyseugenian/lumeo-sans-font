"""Render README specimens on Windows with the dependencies from tests/requirements.txt."""
import base64
import json
import re
from math import sin
from xml.sax.saxutils import escape
from functools import lru_cache
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from dev import browser

COPY = json.loads(Path(__file__).with_name("artwork.json").read_text(encoding="utf8"))
ROOT = Path(__file__).resolve().parents[1]

BLUE, INK, LIME = "#323ae1", "#141735", "#e3ff92"
REG = ROOT / "fonts/static/LumeoSans-Regular.ttf"
parts = []
outputs = {}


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


def label(x, y, text, size, style="Regular", color=INK, right=False, tabular=False, track=0, limit=None):
    face, glyphs = font(style)
    scale = size / face.face.upem
    run = list(shape(text, style, tabular))
    width = sum(p.x_advance * scale + track for _, p in run) - track
    if limit and width > limit:
        raise ValueError(f"{text!r} needs {width:.1f} px, limit is {limit}")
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
            f'viewBox="0 0 {w} {h}">\n<title>{escape(title)}</title>\n{body}\n</svg>\n')
    outputs[name + ".svg"] = data.encode("utf8")
    parts.clear()


def cover():
    text = COPY["cover"]
    rect(0, 0, 1100, 448, BLUE)
    parts.append(f'<g fill="none" stroke="{LIME}" stroke-width="2.3" transform="translate(720 0)">')
    for i in range(60):
        t = i / 59
        x = 355 - 130*sin(3.9*t - 0.121)
        parts.append(f'<ellipse rx="224" ry="96" transform="translate({x:.3f} '
                     f'{640*t-85:.3f}) rotate({151*t-50:.3f})"/>')
    parts.append('</g>')
    for angle in range(0, 360, 30):
        parts.append(f'<path fill="{LIME}" transform="translate(68 62) rotate({angle})" '
                     'd="M-1.9 -16H1.9L1 0H-1Z"/>')
    label(99, 69, text["eyebrow"], 20, "SemiBold", LIME, track=1.6, limit=610)
    label(44, 236, text["name"], 114, "SemiBold", "white", limit=685)
    label(52, 302, text["tagline"], 36, "Regular", "white", limit=670)
    label(52, 400, text["footer"], 19, "Medium", "white", limit=680)
    save("cover", 1100, 448, text["name"] + " — " + text["tagline"])


def usage():
    if len(COPY["schedule_and_prices"]) != 4 or len(COPY["display"]) != 2 or len(COPY["density"]) != 2:
        raise ValueError("Expected four schedule rows, two headings and two density strings")
    rect(0, 0, 1100, 948, "#f8f9ff")
    rect(0, 0, 1100, 308, "#e8eaff")
    label(52, 55, "01    DISPLAY   /   ЗАГОЛОВКИ", 16, "SemiBold", BLUE, track=1.1)
    label(48, 158, COPY["display"][0], 83, "SemiBold", limit=682)
    label(48, 247, COPY["display"][1], 77, "LightItalic", BLUE, limit=682)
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
    for i, (time, place, item, price) in enumerate(COPY["schedule_and_prices"]):
        y = 438 + 57*i
        label(52, y, time, 32, "Medium", BLUE, tabular=True, limit=150)
        label(221, y, place, 32, limit=300)
        label(599, y, item, 32, "SemiBold" if i == 3 else "Regular", limit=220)
        label(1048, y, price, 32, "SemiBold" if i == 3 else "Medium",
              BLUE if i == 2 else INK, right=True, tabular=True, limit=210)
        if i == 2:
            rect(599, y+16, 449, 1, "#cdd0e4")
    rect(0, 666, 1100, 282, INK)
    label(52, 728, "04    DATA   /   ДАННЫЕ", 16, "SemiBold", LIME, track=1)
    for x, (text, sub) in zip((52, 408, 757), COPY["statistics"], strict=True):
        label(x, 816, text, 60, "Medium", "white", limit=290)
        label(x, 858, sub, 21, "Regular", "#bdc2ee", limit=290)
    rect(52, 885, 996, 1, "#363955")
    label(52, 926, "0 1 2 3 4 5 6 7 8 9", 26, "Medium", LIME, tabular=True)
    label(1048, 926, COPY["symbols"], 25, "Medium", "white", True, limit=650)
    save("usage", 1100, 948, "Lumeo Sans — " + " / ".join(COPY["display"]))


def density(browser):
    # Capture the text once. Copy those exact pixels to the right without
    # interpolation. One PNG keeps GitHub from snapping individual SVG pixels.
    for text in COPY["density"]:
        list(shape(text))
    html = """<!doctype html><meta charset="utf-8">
<style>
@font-face{font-family:Lumeo;src:url('REGULAR')}
@font-face{font-family:Lumeo;font-weight:600;src:url('SEMIBOLD')}
body{margin:0;overflow:hidden}
</style>
<canvas width="760" height="376"></canvas>
<script>
const ctx = document.querySelector('canvas').getContext('2d');
const ink = '#141735', blue = '#323ae1', paper = '#f8f9ff';
function text(c, s, x, y, px, weight=400, color=ink) {
    c.fillStyle = color;
    c.font = weight + ' ' + px + 'px Lumeo';
    c.fillText(s, x, y);
}
Promise.all([document.fonts.load('400 20px Lumeo'), document.fonts.load('600 20px Lumeo')])
.then(() => {
    const [sample, timestamp] = SAMPLE_DATA;
    ctx.fillStyle = paper;
    ctx.fillRect(0,0,760,376);
    ctx.imageSmoothingEnabled = false;
    text(ctx,'14.4 PT',26,35,13,600,blue);
    text(ctx,'ACTUAL SIZE',166,35,13,600,blue);
    text(ctx,'PIXEL DETAIL',438,35,13,600,blue);
    for (const [i, px] of [20,15,10].entries()) {
        const y = 105 + i*106;
        const scale = 60/px;
        ctx.fillStyle = '#cdd0e4';
        ctx.fillRect(26,y-49,708,1);
        text(ctx,(100-i*25)+' DPI',26,y,22,600);
        text(ctx,px+' px',27,y+23,15,400,blue);
        const strip = document.createElement('canvas');
        strip.width = 245;
        strip.height = 35;
        const c = strip.getContext('2d');
        c.fillStyle = paper;
        c.fillRect(0,0,245,35);
        text(c,sample,1,24,px);
        const clock = Math.round(8*px);
        if(c.measureText(sample).width >= clock-3) throw Error('Label overflow');
        text(c,timestamp,clock,24,px);
        if(c.measureText(timestamp).width > 3.1*px) throw Error('Timestamp overflow');
        ctx.drawImage(strip,165,y-18);
        ctx.drawImage(strip,clock-1,24-px,Math.ceil(px*3.2),px+2,
                      435,y-39,Math.ceil(px*3.2)*scale,(px+2)*scale);
        text(ctx,scale+'×',698,y+5,17,600,blue);
    }
    document.body.textContent = ctx.canvas.toDataURL();
});
</script>"""
    for placeholder, style in (("REGULAR", "Regular"), ("SEMIBOLD", "SemiBold")):
        html = html.replace(placeholder, REG.with_name(f"LumeoSans-{style}.ttf").as_uri())
    html = html.replace("SAMPLE_DATA", json.dumps(COPY["density"]).replace("<", "\\u003c"))
    with TemporaryDirectory() as tmp:
        page = Path(tmp) / "density.html"
        page.write_text(html, encoding="utf8")
        command = [browser, "--headless=new", "--disable-gpu", "--no-first-run",
                   f"--user-data-dir={tmp}/profile", "--allow-file-access-from-files",
                   "--virtual-time-budget=3000", "--force-device-scale-factor=1",
                   "--dump-dom", page.as_uri()]
        result = subprocess.run(command, check=True, capture_output=True, timeout=45)
        match = re.search(rb"<body>data:image/png;base64,([^<]+)</body>", result.stdout)
        if not match:
            raise ValueError("Density sample failed. Check the fonts and sample widths.")
        outputs["density.png"] = base64.b64decode(match[1], validate=True)


if __name__ == "__main__":
    cover()
    usage()
    density(browser("chrome"))
    for name, data in outputs.items():
        path = ROOT / "docs" / name
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data)
            print("Updated", name)
