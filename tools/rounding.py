"""Resolve subpixel rounding ties between static and variable native hints."""

import json
from functools import lru_cache

import freetype as ft
from fontTools.ttLib import TTFont

from masters import SOURCES, STYLES, slope
from small_sizes import append
from variable import bytecode, set_bytecode
from weight_hints import assemble


# Reviewed ppems where a negative coordinate falls on the half of a 26.6
# unit. The one-unit difference can flip the grid fit of an entire contour.
# These are probes, not stored bitmaps. Recompute positions from fresh masters.
PROBES = {
    200: {"б": (40,), "(": (10,), "@": (27, 31)},
    300: {"_": (8,), "б": (20,), "6": (48,), "§": (48,), "@": (48,)},
    500: {"§": (16,), "@": (40,), "©": (48,)},
    700: {"%": (42,), "‰": (42,)},
}


def coordinates(face, char, px, flags):
    face.set_pixel_sizes(0, px)
    face.load_char(char, flags | ft.FT_LOAD_PEDANTIC | ft.FT_LOAD_NO_AUTOHINT)
    return face.glyph.outline.points


def correction(static, variable, char, px):
    # Only reconcile the known tie. Refuse to transfer an unrelated outline
    # change or to update X, phantom points, or the glyph's advance.
    plain = [coordinates(f, char, px, ft.FT_LOAD_NO_HINTING) for f in (static, variable)]
    if any(x != u or (v != y and (y >= 0 or v != y + 1))
           for (x, y), (u, v) in zip(*plain, strict=True)):
        raise ValueError(f"Unexpected unhinted coordinate change for {char} at {px} ppem")
    ties = [(i, y) for i, ((x, y), (u, v)) in enumerate(zip(*plain, strict=True))
            if y != v]
    if not ties:
        return b""
    fitted = [coordinates(f, char, px, ft.FT_LOAD_DEFAULT) for f in (static, variable)]
    changes = [(i, y, v) for i, ((x, y), (u, v)) in enumerate(zip(*fitted, strict=True)) if y != v]
    if not changes:
        return b""
    anchor, source = ties[0]
    point, original, _ = max(changes, key=lambda row: abs(row[1] - row[2]))
    # Other interpreters can already agree. Require both the original tie
    # and its exact fitted result before correcting the affected points.
    moves = " ".join(f"PUSH[] {i} {v} SCFS[]" for i, _, v in changes)
    return assemble(f"""
        MPPEM[] PUSH[] {px} EQ[] IF[]
          SVTCA[0] PUSH[] 1 SZPS[]
          PUSH[] {anchor} GC[1] PUSH[] {source} EQ[]
          PUSH[] {point} GC[0] PUSH[] {original} EQ[] AND[] IF[]
            {moves}
          EIF[]
        EIF[]
    """)


@lru_cache(maxsize=1)
def extra_sizes():
    return json.loads((SOURCES / "hinting/rounding-sizes.json").read_text("utf8"))


def reconcile_marks(font, style, static, variable, variable_font):
    """Recompute the final position at reviewed negative half-unit ties.

    A composite can translate a negative coordinate above the baseline.
    Check both the original rounding and the resulting fitted position
    before moving anything. Never transfer X or phantom points.
    """
    for size, names in extra_sizes().get(style.replace("Thin", "ExtraLight"), {}).items():
        px = int(size)
        for face in (static, variable):
            face.set_pixel_sizes(0, px)
        for name in names.split():
            # The variable export has already been subset. The static
            # master still includes the build-only glyphs at this stage.
            gids = font.getGlyphID(name), variable_font.getGlyphID(name)

            def pair(flags):
                for face, gid in zip((static, variable), gids):
                    face.load_glyph(gid, flags | ft.FT_LOAD_PEDANTIC | ft.FT_LOAD_NO_AUTOHINT)
                return zip(static.glyph.outline.points, variable.glyph.outline.points, strict=True)

            ties = []
            for j, ((x, y), (u, v)) in enumerate(pair(ft.FT_LOAD_NO_HINTING)):
                if abs(x-u) > 1 or v-y not in (0, 1):
                    raise ValueError(f"Review mark coordinates for {style} {name} {px}")
                if y != v:
                    ties.append((j, y))
            if not ties:
                continue
            changes = [(j, y, v) for j, ((_, y), (_, v)) in enumerate(pair(0)) if y != v]
            if not changes:
                continue
            point, old, new = max(changes, key=lambda t: abs(t[1]-t[2]))
            if abs(old-new) < 2:
                continue
            anchor, source = ties[0]
            body = " ".join(f"PUSH[] {j} {v} SCFS[]" for j, y, v in changes)
            append(font, name, None, assemble(f"""
                MPPEM[] PUSH[] {px} EQ[] IF[]
                  SVTCA[0] PUSH[] 1 SZPS[]
                  PUSH[] {anchor} GC[1] PUSH[] {source} EQ[]
                  PUSH[] {point} GC[0] PUSH[] {old} EQ[] AND[] IF[]
                    {body}
                  EIF[]
                EIF[]
            """))


def match_static(font, style, static_dir, variable_dir):
    weight = max(200, STYLES[style])
    if weight not in PROBES and style.replace("Thin", "ExtraLight") not in extra_sizes():
        return
    static = ft.Face(str(static_dir / f"LumeoSans-{style}.ttf"))
    path = variable_dir / f"LumeoSansVariable-{slope(style)}.ttf"
    variable = ft.Face(str(path))
    variable.set_var_design_coords([weight])
    cmap = font.getBestCmap()
    with TTFont(path, lazy=True) as variable_font:
        reconcile_marks(font, style, static, variable, variable_font)
    for char, sizes in PROBES.get(weight, {}).items():
        code = b"".join(correction(static, variable, char, px) for px in sizes)
        if code:
            glyph = font["glyf"][cmap[ord(char)]]
            final = bytecode(glyph) + code
            if len(final) > 65535:
                raise ValueError(f"Hint program too long for {style} {char}")
            set_bytecode(glyph, final)
            limits = font["maxp"]
            limits.maxSizeOfInstructions = max(limits.maxSizeOfInstructions, len(final))
