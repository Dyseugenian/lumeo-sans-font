"""Windows diagnostic for shaped text, touching pairs and numeric alignment."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from statistics import median
import string

import uharfbuzz as hb

from grid import CHARS, ROOT, STYLES, face_for, raster, release
from instances import factory, instance
from colons import center

OPS = ":+−=×÷≈<>–—±≤≥≠"
SIZES = (9, 10, 11, 12, 13, 14, 16, 18, 20, 22, 24, 28, 32, 48, 64)
WORDS = r"""
Г7 T7 Т7 A1 А1 ww \j _y _у (j 100₽ ¥20 x≡y A≪B 3≫4 bdhkl ееё 69
AVATAR Toffee office affine difficult flight waffle WWW Minimum rhythm
Typography Settings Wednesday Review Apply Exit Save changes Wave Ta Vo Yo
Время встречи Применим Выход выезжаем четверг восемь утра Свет мастерской
Этаж Заявка Москва Ёжик Объём Шрифт Съешь ещё этих мягких французских булок
Йошкар-Ола подъезд Эффект 3З З3 1Il| 0OО 8ВB rn mm ffi
00:00 01:23:45 23:59:59 12:34.567 16:9 2026-12-17 17.12.2026
+0.05% −12,75% 99.99% 12‰ 1 234,56₽ $1,999.00 €19.95 £20 ¥100 ₹500
№42 25°C 32°F 1/2 ½ ¾ 3² 10³ 1e−6 5×10⁻³
μ=0 σ=1 σ² Σx ∑x √2 ∞ ∆ Δ ±1.96 χ² ρ=0.95 α≤0.05 β≥0 p<0.01
r=−0.82 R²=0.99 n=1,024 95%CI [0.12,0.89] (−3.5) {42} 5±2 9÷3=3
A→B ↑12% ↓3% ←→ • … «Текст» “Text” @user #42 & * / +− ©®™
""".split()


def corpus():
    yield from WORDS
    for alphabet in (CHARS[:52], CHARS[52:-10], string.digits):
        for a, b in product(alphabet, repeat=2):
            yield a + b
    for a, b in product(string.digits, repeat=2):
        for sign in OPS + ".,/%":
            yield a + sign + b


def shape(font, text, features=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return [(i.codepoint, i.cluster, p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def scan(dw, face, font, label, report, counts, offsets, contacts):
    pairs = {}
    missing = set()
    for text in corpus():
        run = shape(font, text)
        counts["strings"] += 1
        for gid, i, *_ in run:
            if not gid:
                missing.add(text[i])
        for left, right in zip(run, run[1:]):
            a, i, advance, x, y = left
            b, j, _, x2, y2 = right
            if a and b and not (y or y2) and not text[i].isspace() and not text[j].isspace():
                pairs.setdefault((a, b, advance + x2 - x), text[i:j+1])
    if missing:
        report.append(f"{label} missing {''.join(sorted(missing))}")

    probes = []
    for mode, gap, features in (("plain", "", {}), ("spaces", " ", {}), ("tnum", "", {"tnum": True})):
        digits = tuple(item[0] for item in shape(font, string.digits, features))
        for sign in OPS:
            run = shape(font, f"1{gap}{sign}{gap}1", features)
            symbol = run[len(run)//2][0]
            if symbol:
                probes.append((mode, sign, digits, symbol))

    for px in range(9, 65):
        @lru_cache(None)
        def mask(gid, phase):
            return raster(dw, face, gid, px, phase)

        @lru_cache(None)
        def edges(gid, phase):
            x, y, stride, data = mask(gid, phase)
            rows = {}
            if not stride:
                report.append(f"blank {label} {px} {font.get_glyph_name(gid)}")
                return rows
            for i in range(0, len(data), stride):
                ink = [j for j, value in enumerate(data[i:i+stride]) if value >= 128]
                if ink:
                    rows[y+i//stride] = (3*x+ink[0], 3*x+ink[-1])
            return rows

        def pixels(gid, phase, shift):
            x, y, stride, data = mask(gid, phase)
            return {(y+i//stride, (x+shift)*3+i%stride)
                    for i, value in enumerate(data) if value >= 128}

        for (a, b, advance), text in (pairs.items() if px in SIZES else ()):
            shift, phase = divmod(round(advance * px * 3 / font.face.upem), 3)
            first, second = edges(a, 0), edges(b, phase)
            # Flag overlapping row envelopes for review, including possible overhangs.
            overlap = max((first[y][1] - second[y][0] + 1 - 3*shift
                           for y in first.keys() & second.keys()), default=-1)
            counts["pair samples"] += 1
            if overlap > 0:
                common = pixels(a, 0, 0) & pixels(b, phase, shift)
                if common:
                    contacts[text].append((len(common), label, px))

        def axis(gid, phase):
            _, y, stride, data = mask(gid, phase)
            if max(data, default=0) < 32:
                name = font.get_glyph_name(gid)
                raise ValueError(f"Faint or blank {label} {name} {px}px phase {phase}")
            rows = [i//stride for i in range(0, len(data), stride)
                    if max(data[i:i+stride]) >= 32]
            return -y - (rows[0]+rows[-1]+1)/2

        @lru_cache(None)
        def digit_axis(digits, phase):
            return median(axis(g, phase) for g in digits)

        for mode, sign, digits, sym in probes:
            for phase in range(3):
                mid = center(mask(sym, phase)) if sign == ":" else axis(sym, phase)
                delta = mid - digit_axis(digits, phase)
                offsets[mode, sign, px].append((delta, label, phase))
                counts["axis samples"] += 1
        digit_axis.cache_clear()
        edges.cache_clear()
        mask.cache_clear()


def main():
    counts, report = Counter(), []
    offsets, contacts = defaultdict(list), defaultdict(list)
    dw = factory()
    try:
        for style in STYLES:
            path = ROOT / f"fonts/static/LumeoSans-{style}.ttf"
            font = hb.Font(hb.Face(path.read_bytes()))
            face = face_for(dw, path)
            try:
                scan(dw, face, font, style, report, counts, offsets, contacts)
            finally:
                release(face)
        for slope in ("Regular", "Italic"):
            path = ROOT / f"fonts/variable/LumeoSansVariable-{slope}.ttf"
            font = hb.Font(hb.Face(path.read_bytes()))
            for weight in range(150, 900, 100):
                font.set_variations({"wght": weight})
                face = instance(dw, path, weight)
                try:
                    scan(dw, face, font, slope+str(weight), report, counts, offsets, contacts)
                finally:
                    release(face)
    finally:
        release(dw)
    report.append("mode sign px median_offset_px worst_signed_px face phase")
    for (mode, sign, px), samples in offsets.items():
        worst, label, phase = max(samples, key=lambda s: abs(s[0]))
        report.append(f"{mode} {sign} {px} {median(s[0] for s in samples):.3f} {worst:.3f} {label} {phase}")
    report.append("pair flags max_shared_subpixels face px")
    for text, samples in sorted(contacts.items(), key=lambda item: -len(item[1])):
        overlap, label, px = max(samples)
        report.append(f"{text} {len(samples)} {overlap} {label} {px}")
    out = ROOT / "build/contexts.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(report)+"\n", encoding="utf-8")
    print(dict(counts), len(contacts), "flagged pairs. Review", out)


if __name__ == "__main__":
    main()
