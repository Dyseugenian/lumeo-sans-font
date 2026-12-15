"""Build Lumeo Arc from Rise. Run from the root of the repository."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.ttProgram import Program

ROOT = Path("lab/arc")
STYLES = ["Regular", "Medium", "SemiBold", "Bold", "Italic"]


def rounded_quarter(a, b, horizontal_first, steps):
    # Quadratic control polygons with tangent endpoints, reversible per quadrant.
    if not horizontal_first:
        return rounded_quarter(b, a, True, steps)[::-1]
    x, y = a
    w, h = b[0] - x, b[1] - y
    controls = [(0.56, 0), (1, .41)] if steps == 2 else [(.36, 0), (.85, .25), (1, .68)]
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
    side = stem * (.975 + .045 * max(0, (500-font["OS/2"].usWeightClass)/100))
    bar = (p[20][1] + height - p[39][1]) / 2
    mid = height * .514
    bridge = bar * .96
    low, high = mid - bridge/2, mid + bridge/2
    u, l = x(6), x(15)
    top_y, bottom_y = (height - bar + high)/2, (low + bar)/2
    top_x, bottom_x = x(2)-8, x(19)
    waist = x(10) + 43
    inner = x(20)
    q = list(p)
    def arc(i, a, b, horizontal, steps):
        pts = rounded_quarter(a,b,horizontal,steps)
        q[i:i+len(pts)] = pts
    arc(2,(top_x,height),(u,top_y),True,3)
    arc(15,(l,bottom_y),(bottom_x,0),False,3)
    q[7:15] = [(u,top_y-89),(u-66,mid+100),(waist+58,mid+40),
               (waist,mid+6),(waist,mid-6),(waist+72,mid-40),
               (l-65,mid-104),(l,bottom_y+103)]
    q[20],q[29],q[30],q[39] = (inner,bar),(inner,low),(inner,high),(inner,height-bar)
    for i, cx, cy, right, y1, y2 in [
        (21,bottom_x,bottom_y,l-side,bar,low),
        (31,top_x,top_y,u-side,high,height-bar)]:
        arc(i,(cx,y1),(right,cy),True,2)
        arc(i+3,(right,cy),(cx,y2),False,3)
    # Round the inside of the junction to avoid a thin spot on either arc.
    for i, dx, dy in [(28,-24,0),(27,-30,0),(26,-19,-17),(25,0,-14),
                      (31,-10,0),(32,-18,0),(33,0,10)]:
        x0,y0 = q[i]
        q[i] = x0+dx,y0+dy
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
            text = rec.toUnicode().replace("Rise","Arc").replace("1.006","1.007")
            rec.string = text.encode(rec.getEncoding())
    f["head"].fontRevision = 1.007
    path = ROOT / f"LumeoArc-{st}.ttf"
    f.save(path)
    return path


if __name__ == "__main__":
    for style in STYLES:
        build(style)
