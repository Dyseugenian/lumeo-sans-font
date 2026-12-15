"""Build Lumeo Sans 1.010 from the repository root with fontTools."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path("lab/1.010")
STYLES = ["Regular", "Medium", "SemiBold", "Bold", "Italic"]


def one(f, lean):
    # Build one continuous outline using Lumeo's tabular foot and stem.
    p = f["glyf"]["one.tf"].coordinates
    height, foot = p[4][1], p[1][1]
    stem = p[5][0] - p[6][0]
    advance = f["hmtx"]["one"][0]
    left = 72 - 500 * lean
    right = advance - 62 - 500 * lean
    center = (right+left)/2 + 31
    a, b = center-stem/2, center+stem/2
    flag = 36 if lean else 0
    pen = TTGlyphPen(None)
    pen.moveTo((round(left),0))
    for x,y in [(left,foot),(a,foot),(a,p[7][1]),(left,p[9][1]-flag),
                (left-flag,p[10][1]),(a-16,height),(b,height),(b,foot),
                (right,foot),(right,0)]:
        pen.lineTo((round(x+lean*y),y))
    pen.closePath()
    g = pen.glyph()
    # Snap top and baseline, keep the foot at least one pixel high.
    g.program = Program()
    g.program.fromBytecode(bytes([0,24,176,0,47,176,6,47,177,6,0,17,18,
                                  64,9,1,2,3,4,5,7,8,9,10,176,9,23,57,
                                  75,176,13,80,88,176,0,16,176,1,204,
                                  176,1,16,179,2,8,9,3,23,60,89]))
    return g


def three(f, name, lean):
    # Match Lumeo's figure height, overshoot, stroke widths and italic angle.
    old = f["glyf"][name].coordinates
    top = f["glyf"]["eight"].yMax
    bottom = f["glyf"]["eight"].yMin
    left = old[4][0] - lean*(old[4][1]-500)
    right = old[31][0] - lean*(old[31][1]-500)
    center = (left+right)/2
    weight = (f["OS/2"].usWeightClass-400)/300
    side = f["glyf"]["one.tf"].coordinates[5][0]-f["glyf"]["one.tf"].coordinates[6][0]
    bar = old[9][1]-old[0][1]
    mid = 710
    half = bar * (.47-.025*weight)
    low, high = mid-half, mid+half
    spur = center - 156 - weight*10
    upper = right-28
    tip = left+24
    neck = right-263-37*weight
    pen = TTGlyphPen(None)

    def pt(x, y):
        return round(x+lean*(y-500)), round(y)

    line = lambda x,y: pen.lineTo(pt(x,y))
    def curve(*points):
        pen.qCurveTo(*(pt(x,y) for x,y in points))

    # Bottom terminal, lower counter, central stroke, upper counter.
    pen.moveTo(pt(center,bottom))
    curve((center-151,bottom),(left+141,67),(left+7,236),(left,365))
    line(left+side,365)
    cy = (bottom+bar+low)/2
    inner = right-side
    curve((left+side+10,295),(center-174,bottom+bar),(center,bottom+bar))
    curve((center+.54*(inner-center),bottom+bar),(inner,cy-(cy-bottom-bar)*.52),(inner,cy))
    curve((inner,cy+(low-cy)*.54),(center+.54*(inner-center),low),(center,low))
    line(spur,low)
    line(spur,high)
    line(center,high)
    cy = (high+top-bar)/2
    inner = upper-side
    curve((center+.54*(inner-center),high),(inner,cy-(cy-high)*.52),(inner,cy))
    curve((inner,cy+(top-bar-cy)*.54),(center+.54*(inner-center),top-bar),(center,top-bar))
    curve((center-160,top-bar),(tip+side+11,1100),(tip+side,1030))
    line(tip,1030)
    # Round upper shoulder, narrow join and fuller lower bowl.
    curve((tip+8,1140),(tip+148,1320),(center-144,top),(center,top))
    curve((center+153,top),(upper-135,1310),(upper,1130),(upper,1032))
    curve((upper,904),(upper-122,757),(neck,723))
    curve((right-141,693),(right,511),(right,375))
    curve((right,255),(right-143,77),(center+156,bottom),(center,bottom))
    pen.closePath()
    g = pen.glyph()
    # Snap the two extrema vertically, interpolate all other contour points.
    pts = g.coordinates
    peak = next(i for i,(x,y) in enumerate(pts) if y == top and g.flags[i]&1)
    ids = [i for i in range(len(pts)) if i not in (0,peak)]
    g.program = Program()
    g.program.fromBytecode(bytes([0,24,176,0,47,176,peak,47,177,peak,0,17,18,
                                  64,len(ids),*ids,176,len(ids),23,57]))
    return g


def build(st):
    f = TTFont(f"lab/1.009/LumeoSans-{st}.ttf", recalcTimestamp=False)
    lean = 247/1386 if st == "Italic" else 0
    for name in ("one","three","three.tf"):
        g = one(f,lean) if name == "one" else three(f,name,lean)
        g.recalcBounds(f["glyf"])
        f["glyf"][name] = g
        f["hmtx"][name] = f["hmtx"][name][0], g.xMin
        f["maxp"].maxSizeOfInstructions = max(f["maxp"].maxSizeOfInstructions,len(g.program.getBytecode()))
    for rec in f["name"].names:
        if rec.nameID in (1,3,4,5,6,16,25):
            text = rec.toUnicode().replace("1.009","1.010").replace("Sans1009","Sans1010")
            rec.string = text.encode(rec.getEncoding())
    f["head"].fontRevision = 1.010
    f.save(ROOT / f"LumeoSans-{st}.ttf")


if __name__ == "__main__":
    for style in STYLES:
        build(style)
