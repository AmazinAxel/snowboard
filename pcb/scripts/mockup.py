"""board -> SVG mockup of the bare board as fabbed, front + back as seen: flat green mask, white silk, HASL
metal, bare FR4. kpy pcb/scripts/mockup.py [out.svg [board]] [--copper]   (default pcb/fab/mockup.svg)
--copper also shows tracks and pour gaps through the mask; off by default, they read as fringes around the art.

Geometry follows what the fab does, not what the editor draws: metal = mask opening AND copper, silk is clipped by mask
openings, tented vias stay covered, holes and everything off the board are punched out last.
"""
import sys
from pathlib import Path
import pcbnew

PCB = Path(__file__).resolve().parent.parent
ARGS = [a for a in sys.argv[1:] if a != "--copper"]
OUT = Path(ARGS[0]) if ARGS else PCB / "fab/mockup.svg"
BG, MASK_CU, MASK_BARE, FR4, METAL, SILK, INK = "#2e3440", "#1f3027", "#16221b" if "--copper" in sys.argv else "#1f3027", "#a89a6c", "#c3c7cc", "#f4f6f8", "#d8dee9"
MARGIN, HEAD, GAP = 4, 10, 12   # mm
TRAP = 0.15                     # mm, colour bleed under abutting edges, so no dark hairline shows between silk and metal
mm, ERR, INSIDE, CS = pcbnew.FromMM, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS
Set = pcbnew.SHAPE_POLY_SET

BOARD = Path(ARGS[1]) if len(ARGS) > 1 else PCB / "snowboard.kicad_pcb"
b = pcbnew.LoadBoard(str(BOARD))
bb = b.GetBoardEdgesBoundingBox()
X0, Y0, W, H = (pcbnew.ToMM(v) for v in (bb.GetX(), bb.GetY(), bb.GetWidth(), bb.GetHeight()))


def union(sets):
    """pairwise, never by appending: item polygons come in both windings and would cancel where they overlap"""
    sets = [Set(s) for s in sets] or [Set()]
    if len(sets) == 1:
        sets.append(Set())
    while len(sets) > 1:
        for a, c in zip(sets[::2], sets[1::2]):
            a.BooleanAdd(c)
        sets = sets[::2]
    return sets[0]


def cut(a, c):
    r = Set(a); r.BooleanSubtract(c); return r


def both(a, c):
    r = Set(a); r.BooleanIntersection(c); return r


def grow(a, d):
    r = Set(a); r.Inflate(mm(d), CS, ERR); return r


def shape(item, layer, clearance=0):
    s = Set()
    if isinstance(item, pcbnew.PCB_TEXT):   # incl. fields; TransformShapeToPolygon would give the text's bounding box
        item.TransformTextToPolySet(s, clearance, ERR, INSIDE)
    else:
        item.TransformShapeToPolygon(s, layer, clearance, ERR, INSIDE)
    return s


def hole(item):
    s = Set(); item.GetEffectiveHoleShape().TransformToPolygon(s, ERR, INSIDE); return s   # pads and vias


def graphics(layer):
    """board + footprint drawings, texts and visible fields on a layer"""
    items = list(b.GetDrawings())
    for f in b.GetFootprints():
        items += list(f.GraphicalItems()) + [t for t in f.GetFields() if t.IsVisible()]
    return [shape(i, layer) for i in items if i.IsOnLayer(layer)]


def path(ps, xf):
    """use with fill-rule evenodd: holes then work whatever their winding, also in the mirrored back view"""
    d = []
    for k in range(ps.OutlineCount()):
        for ring in [ps.Outline(k)] + [ps.Hole(k, h) for h in range(ps.HoleCount(k))]:
            pts = (xf(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)) for p in (ring.CPoint(i) for i in range(ring.PointCount())))
            d.append("M" + "L".join("%.3f,%.3f" % p for p in pts) + "Z")
    return "".join(d)


PADS = [p for f in b.GetFootprints() for p in f.Pads()]
VIAS = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
board = Set(); b.GetBoardPolygonOutlines(board, True)
npth = union(hole(p) for p in PADS if p.HasHole() and p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH)
plated = union([hole(p) for p in PADS if p.HasHole() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH] + [hole(v) for v in VIAS])


def side(cu, mask, silk, xf, frame):
    copper = union([shape(p, cu) for p in PADS if p.IsOnLayer(cu)] + [shape(t, cu) for t in b.GetTracks() if t.IsOnLayer(cu)]
                   + [Set(z.GetFilledPolysList(cu)) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(cu)] + graphics(cu))
    opening = union([shape(p, mask, p.GetSolderMaskExpansion(mask)) for p in PADS if p.IsOnLayer(mask)]
                    + [shape(v, cu, v.GetSolderMaskExpansion()) for v in VIAS if v.IsOnLayer(cu) and not v.IsTented(mask)] + graphics(mask))
    opening = cut(opening, npth)   # npth pads are hole-sized: would leave a silver fringe around the hole
    metal = both(opening, copper)
    white = cut(union(graphics(silk)), opening)
    trap = both(grow(opening, TRAP), union([grow(white, 0.002), opening]))
    solid = cut(board, union([npth, both(plated, opening)]))   # plated drills without an opening are tented
    x, y, w, h = frame
    layers = [(grow(board, 0.3), MASK_BARE), (copper, MASK_CU), (trap, METAL), (white, SILK), (cut(opening, copper), FR4), (metal, METAL)]
    out = [f'<path d="{path(s, xf)}" fill="{c}"/>' for s, c in layers if s.OutlineCount()]
    out.append(f'<path d="M{x},{y}h{w}v{h}h-{w}Z{path(solid, xf)}" fill="{BG}"/>')   # all but board material: one clean edge
    return '<g fill-rule="evenodd">' + "\n".join(out) + "</g>"


BX = MARGIN + W + GAP   # left edge of the back view
TW, TH = BX + W + MARGIN, HEAD + H + MARGIN
frame = lambda x: tuple(round(v, 3) for v in (x - 2, HEAD - 2, W + 4, H + 4))
front = side(pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_SilkS, lambda x, y: (x - X0 + MARGIN, y - Y0 + HEAD), frame(MARGIN))
back = side(pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_SilkS, lambda x, y: (BX + W - (x - X0), y - Y0 + HEAD), frame(BX))
label = lambda x, t: f'<text x="{x:.3f}" y="6" font-family="sans-serif" font-size="3.5" fill="{INK}">{t}</text>'
OUT.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{TW*8:.0f}" height="{TH*8:.0f}" viewBox="0 0 {TW:.3f} {TH:.3f}">
<rect width="100%" height="100%" fill="{BG}"/>
{front}
{back}
{label(MARGIN, "FRONT (top): mask / white silk / HASL metal")}
{label(BX, "BACK (as seen from below)")}
</svg>
''')
print(f"{OUT}: {OUT.stat().st_size // 1024} KB")
