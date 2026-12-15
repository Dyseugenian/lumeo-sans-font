"""Build Lumeo Sans 1.008 from Rise. Run from the root of the repository."""
from pathlib import Path
from fontTools.ttLib import TTFont


ROOT = Path("lab/1.008")
STYLES = ["Regular", "Medium", "SemiBold", "Bold", "Italic"]


def rounded_quarter(a, b, horizontal_first, steps):
    # Quadratic control polygons with tangent endpoints, reversible per quadrant.
    if not horizontal_first:
        return rounded_quarter(b, a, True, steps)[::-1]
    x, y = a
    w, h = b[0] - x, b[1] - y
    controls = [(0.55, 0), (1, .44)] if steps == 2 else [(.31, 0), (.78, .16), (1, .68)]
    return [a] + [(x+u*w, y+v*h) for u,v in controls] + [b]


def redraw(font):
    glyph = font["glyf"]["uni0412"]
    assert glyph.endPtsOfContours == [19,29,39]
    p = glyph.coordinates
    height = p[1][1]
    lean = (p[1][0] - p[0][0]) / height
    def x(i):
        return p[i][0] - lean * p[i][1]
    stem = x(20) - x(0)
    # Keep the sidebearings and the original optical contrast with horizontals.
    side = stem * (1.03 if lean else 1)
    bar = (p[20][1] + height - p[39][1]) / 2
    mid = height * .514
    bridge = bar * .95
    low, high = mid - bridge/2, mid + bridge/2
    u, l = x(6), x(15)
    top_y, bottom_y = (height - bar + high)/2, (low + bar)/2
    top_x, bottom_x = x(2)-4, x(19)+12
    waist = x(10) + 32
    inner = x(20)
    q = list(p)
    def arc(i, a, b, horizontal, steps):
        pts = rounded_quarter(a,b,horizontal,steps)
        q[i:i+len(pts)] = pts
    arc(2,(top_x,height),(u,top_y),True,3)
    arc(15,(l,bottom_y),(bottom_x,0),False,3)
    q[7:15] = [(u,top_y-110),(u-90,mid+84),(waist+53,mid+31),
               (waist,mid+10),(waist,mid+7),(waist+67,mid-9),
               (l-114,mid-74),(l,bottom_y+112)]
    q[20],q[29],q[30],q[39] = (inner,bar),(inner,low),(inner,high),(inner,height-bar)
    # The two contours have opposite control-point counts around the apex.
    # Respect the original on-curve flags and the indices used by hinting.
    assert [i for i in range(20,40) if glyph.flags[i]&1] == [20,21,24,28,29,30,31,35,38,39]
    bot = bottom_x - 15
    top = top_x - 10
    arc(21,(bot,bar),(l-side,bottom_y),True,2)
    arc(24,(l-side,bottom_y),(bot,low),False,3)
    arc(31,(top,high),(u-side,top_y),True,3)
    arc(35,(u-side,top_y),(top,height-bar),False,2)
    for i in (6,15,24,35):
        assert q[i-1][0] == q[i][0] == q[i+1][0]
    for i in range(2,40):
        a,b = q[i]
        p[i] = round(a+lean*b), round(b)
    glyph.recalcBounds(font["glyf"])
    # A subtle lift of the joint at the smallest sensitive sizes.
    shifts = {10: 6} if font["post"].italicAngle else (
        {12: 5, 13: 5} if font["OS/2"].usWeightClass == 700 else {})
    code = glyph.program.getBytecode()
    points = [8,9,10,11,12,13,26,27,28,29,30,31,32,33]
    for px, amount in shifts.items():
        code += bytes([75,176,px,84,88,0,176,len(points),23,64,
                       len(points)+1,*points,amount,56,89])
    glyph.program.fromBytecode(code)
    font["maxp"].maxSizeOfInstructions = max(font["maxp"].maxSizeOfInstructions,len(code))


def build(st):
    f = TTFont(f"lab/raised-m/LumeoRise-{st}.ttf", recalcTimestamp=False)
    redraw(f)
    for rec in f["name"].names:
        if rec.nameID in (1,3,4,5,6,16,25):
            text = rec.toUnicode().replace("Lumeo Rise","Lumeo Sans 1.008").replace("LumeoRise","LumeoSans1008").replace("1.006","1.008")
            rec.string = text.encode(rec.getEncoding())
    f["head"].fontRevision = 1.008
    path = ROOT / f"LumeoSans-{st}.ttf"
    f.save(path)
    return path


if __name__ == "__main__":
    for style in STYLES:
        build(style)
