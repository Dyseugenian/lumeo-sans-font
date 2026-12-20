"""Drop unused source components only after hinting and interpolation."""
from fontTools import subset


def prune(font):
    # Retain every encoded character and all OpenType substitutions. Work
    # after interpolation because the source hint programs use master IDs.
    options = subset.Options(layout_features=["*"], name_IDs=["*"], name_languages=["*"],
                             notdef_outline=True, glyph_names=True, hinting=True,
                             legacy_cmap=True, name_legacy=True, recalc_average_width=False)
    worker = subset.Subsetter(options=options)
    worker.populate(unicodes=font.getBestCmap())
    worker.subset(font)
