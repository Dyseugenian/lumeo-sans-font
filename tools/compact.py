"""Compact text using advances alone, preserving outlines and hinting."""
import unicodedata

LETTERS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
           "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
           "абвгдеёжзийклмнопрстуфхцчшщъыьэюя")
RELATED = dict(zip("ΜϺӍӎᴍҘҗΑΗ", "MMMммЗжAH"))
SHARED_FORMS = tuple(zip("ABCEHKMOPTXaceopxy", "АВСЕНКМОРТХасеорху"))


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
    for code, name in cmap.items():
        root = unicodedata.normalize("NFD", chr(code))[0]
        base = RELATED.get(root, root)
        if base in LETTERS:
            for target in (name, name + ".ss07"):
                if target in metrics:
                    reductions[target] = tracking(base, weight)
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
