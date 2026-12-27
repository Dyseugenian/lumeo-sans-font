"""Compact text using advances alone, preserving outlines and hinting."""
import unicodedata

from fontTools.ttLib.tables._g_l_y_f import USE_MY_METRICS

LETTERS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
           "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
           "абвгдеёжзийклмнопрстуфхцчшщъыьэюя")
RELATED = dict(zip("ΜϺӍӎᴍҘҗΑΗ", "MMMммЗжAH"))
SHARED_FORMS = tuple(zip("ABCEHKMOPTXaceopxy", "АВСЕНКМОРТХасеорху"))

# Full-size proportional forms share the alphabet's spacing classes.
# O and 0 start with the same round margins. Keep more room after the
# foot of 1, the bar of 7 and symbols with exposed terminals, as for A.
FIGURES = {
    **dict.fromkeys("02345689%‰№$£₴@©§°*+-−±×÷=<>≤≥≠≈~∼≡≪≫¬∝|", "O"),
    # Keep the full trademark advance to clear ™? in 14 px monochrome.
    **dict.fromkeys("17€₽₸®?!.,;", "A"),
    **dict.fromkeys(":·", "H"),
}
PROPORTIONAL = ("", ".case", ".slash", ".1", ".ss01", ".ss03", ".ss07", ".case.ss07")


# Design units at 2048 UPM. Protect narrow and overhanging terminals,
# then ease off as heavier strokes consume the space between letters.
def tracking(c, weight):
    if c in "ilIjftkrTТгдктуыфwУ":
        return 0
    if c in "HMNUJadhmnquИЙЛМНПЧШЫЯаийлмнпчшя":
        units = 51
    elif c in "AKRVWXYvxyАЖКХЦЩжхцщ":
        units = 15
    else:
        units = 42
    return round(units * min(1, (950 - weight) / 500))


def compact(font, weight):
    assert font["head"].unitsPerEm == 2048
    cmap, metrics = font.getBestCmap(), font["hmtx"].metrics
    reductions = {}
    numeric = {}
    for code, name in cmap.items():
        char = chr(code)
        if char in FIGURES:
            amount = tracking(FIGURES[char], weight)
            for suffix in PROPORTIONAL:
                if name + suffix in metrics:
                    numeric[name + suffix] = amount
            continue
        root = unicodedata.normalize("NFD", char)[0]
        base = RELATED.get(root, root)
        if base in LETTERS:
            for target in (name, name + ".ss07"):
                if target in metrics:
                    reductions[target] = tracking(base, weight)
    # A colon built from periods needs its own advance. Some variable
    # renderers otherwise inherit the period's width despite HVAR.
    for name, glyph in font["glyf"].glyphs.items():
        for part in getattr(glyph, "components", ()):
            if numeric.get(name, 0) != numeric.get(part.glyphName, 0):
                part.flags &= ~USE_MY_METRICS
    reductions.update(numeric)
    for name, amount in reductions.items():
        advance, left = metrics[name]
        metrics[name] = advance - amount, left

    for pair in SHARED_FORMS:
        names = [cmap[ord(c)] for c in pair]
        advance = max(metrics[name][0] for name in names)
        for name in names:
            metrics[name] = advance, metrics[name][1]

    for code in (32, 160):
        name = cmap[code]
        width, left = metrics[name]
        metrics[name] = round(width * 512 / 567), left
    font["OS/2"].recalcAvgCharWidth(font)
