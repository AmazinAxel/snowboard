"""pcb/silk/art.svg (front/back-silk, front/back-metal paths) -> white silk + bare metal on the board.
Usage: kpy pcb/scripts/import_silk.py [board]   (rerunnable: drops previously imported art first)
Rerun after any placement or routing change: everything below follows the parts, nothing is tied to a layout.

Refs: a part ref that lands on a pad, part or other text moves to the nearest free side of its part.
Silk: art minus a dark plate under every small part and label and an even ring around pads and holes; plates that nearly
touch merge, scraps and islands they cut off are dropped, nothing is thinner than the fab can print.
Metal: mask openings over the GND pour. A blade is opened whole or left dark: never clipped
around a part, track or via, and never closer than KEYLINE to white.
"""
import os, re, sys
from pathlib import Path
import pcbnew

PCB = Path(__file__).resolve().parent.parent
BOARD = Path(sys.argv[1]) if len(sys.argv) > 1 else PCB / "snowboard.kicad_pcb"
STAMP = BOARD.stat().st_mtime_ns
CLEAR = 0.27      # dark ring around pads and holes, same as the rings drawn in the art
PLATE = 0.4       # dark plate around the pads of a small part
LABEL = 0.3       # the same around refs and labels; fits SW16-18 between their holes with a white line on both sides
MERGE = 1.4       # plates closer than 2x this become one
SCRAP = 3.0       # mm2, smaller white leftovers at a plate go
ISLAND = 15.0     # mm2, smaller white islands go too when plates make up HEMMED of their outline
HEMMED = 0.35
PARTS = "CDFLQRUY"   # refs of the small parts that get a plate
MIN_SILK = 0.15   # thinnest white line / dark gap kept
KEYLINE = 0.2     # least dark between metal and white; the art draws 0.25
FILLET = 0.35     # radius that fills the notch between neighbouring rings
RIM = 0.5         # silk to board edge

Set, mm, ERR, CS = pcbnew.SHAPE_POLY_SET, pcbnew.FromMM, pcbnew.FromMM(0.005), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS
MITER, OUT = pcbnew.CORNER_STRATEGY_ALLOW_ACUTE_CORNERS, pcbnew.ERROR_OUTSIDE
b = pcbnew.LoadBoard(str(BOARD))
bb = b.GetBoardEdgesBoundingBox()
OX, OY, W = bb.GetX() / 1e6, bb.GetY() / 1e6, bb.GetWidth() / 1e6
FRONT = lambda x, y: (OX + x, OY + y)
ART_BACK = lambda x, y: (OX + 0.05 + 99.7966 - (x - 110.1034), OY + y)   # back half of the art doc is a mirrored template


def ring(pts, xf):
    s = Set(); s.NewOutline()
    for p in pts:
        s.Append(*map(mm, xf(*p)))
    return s


def cut(a, c):
    r = Set(a); r.BooleanSubtract(c); return r


def both(a, c):
    r = Set(a); r.BooleanIntersection(c); return r


def grow(a, d, corners=CS):
    r = Set(a); r.Inflate(mm(d), corners, ERR); return r


def pieces(s, amin=0.0):
    for k in range(s.OutlineCount()):
        p = Set(); p.AddPolygon(s.Polygon(k))
        if p.Area() >= amin * 1e12:
            yield p


def leftover(p, plates):
    """white cut off by plates: a scrap, or an island mostly walled in by them"""
    halo = cut(grow(p, 0.05), p)
    wall = both(halo, plates).Area() / halo.Area()
    return p.Area() < SCRAP * 1e12 and wall > 0 or p.Area() < ISLAND * 1e12 and wall > HEMMED


def add_shape(into, f, *args):
    s = Set(); f(s, *args); into.BooleanAdd(s)


def art(pid, xf):
    d = re.search(rf'id="{pid}"[^>]*?\sd="([^"]+)"', svg).group(1)
    s = Set()
    for sub in re.findall(r"M([^MZ]+)Z", d):   # clipper output, rings never cross: xor puts holes where they belong
        v = list(map(float, re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", sub)))
        s.BooleanXor(ring(zip(v[::2], v[1::2]), xf))
    return s


# boxes: (x0, y0, x1, y1) in sheet mm
def box(q): return tuple(v / 1e6 for v in (q.GetX(), q.GetY(), q.GetRight(), q.GetBottom()))
def grown(q, d): return (q[0] - d, q[1] - d, q[2] + d, q[3] + d)
def hit(p, q): return p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]
def rect(q): return ring([(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])], lambda x, y: (x, y))


def ink(t):
    s = Set(); t.TransformTextToPolySet(s, 0, ERR, OUT); return box(s.BBox())


def pad_box(f):
    q = [box(p.GetBoundingBox()) for p in f.Pads()]
    return (min(v[0] for v in q), min(v[1] for v in q), max(v[2] for v in q), max(v[3] for v in q))


def texts(silk):
    return [t for t in [d for d in drawings if isinstance(d, pcbnew.PCB_TEXT)] + [t for f in feet for t in f.GetFields() if t.IsVisible()]
            if t.GetLayer() == silk]


def square(q):   # + and - get the same plate
    cx, cy, r = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2, max(q[2] - q[0], q[3] - q[1]) / 2
    return (cx - r, cy - r, cx + r, cy + r)


def label_plate(t):   # follows the tilt of the thumb key labels
    s, o, tilt = Set(), t.GetPosition(), t.GetTextAngle()
    t.TransformTextToPolySet(s, 0, ERR, OUT)
    s.Rotate(pcbnew.EDA_ANGLE(-tilt.AsDegrees(), pcbnew.DEGREES_T), o)
    q = box(s.BBox())
    r = rect(grown(square(q) if t.GetText() in ("+", "-") else q, LABEL))
    r.Rotate(tilt, o)
    return r


def place_refs():
    """move only refs that collide; a ref must clear all pads, holes, small parts, other texts and the board edge"""
    solid = [grown(box(p.GetBoundingBox()), 0.2) for p in pads if p.IsOnLayer(pcbnew.F_Mask) or p.HasHole()] + [grown(pad_box(f), 0.15) for f in small]
    inside = grow(edge, -0.6)
    def free(q, me):
        others = [grown(ink(t), 0.2) for t in texts(pcbnew.F_SilkS) if t.GetParentFootprint() is None or t.GetParentFootprint().GetReference() != me]
        return not any(hit(q, o) for o in solid + others) and cut(rect(q), inside).Area() == 0
    todo = [f for f in small if f.Reference().IsVisible() and f.Reference().GetLayer() == pcbnew.F_SilkS]
    todo = [f for f in todo if not free(ink(f.Reference()), f.GetReference())]
    for f in todo:
        t, me, q = f.Reference(), f.GetReference(), ink(f.Reference())
        w, h, (x0, y0, x1, y1) = q[2] - q[0], q[3] - q[1], pad_box(f)
        cx, cy, d = (x0 + x1) / 2, (y0 + y1) / 2, 0.45
        spots = [(x + sx, y + sy) for slide in (0, 0.5, -0.5, 1, -1, 1.5, -1.5, 2, -2) for x, y, sx, sy in
                 [(x0 - d - w / 2, cy, 0, slide), (x1 + d + w / 2, cy, 0, slide), (cx, y1 + d + h / 2, slide, 0), (cx, y0 - d - h / 2, slide, 0)]]
        spot = next((c for c in spots if free((c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2), me)), None)
        if spot:
            t.Move(pcbnew.VECTOR2I(mm(spot[0] - (q[0] + q[2]) / 2), mm(spot[1] - (q[1] + q[3]) / 2)))
        print(f"ref {me}: " + ("moved" if spot else "NO FREE SPOT, still overlaps"))


svg = (PCB / "silk/art.svg").read_text()
gone, drawings = [], []   # removed items stay referenced: their GC corrupts SWIG's type table
for d in list(b.GetDrawings()):
    if d.GetClass() == "PCB_SHAPE" and d.GetShape() == pcbnew.SHAPE_T_POLY and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS, pcbnew.F_Mask, pcbnew.B_Mask):
        b.Remove(d); gone.append(d)
    else:
        drawings.append(d)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
feet, tracks = list(b.GetFootprints()), list(b.GetTracks())
pads = [p for f in feet for p in f.Pads()]
gnd = b.FindNet("GND").GetNetCode()
stitch = [t for t in tracks if t.GetClass() == "PCB_VIA" and t.GetNetCode() == gnd and not t.IsLocked()]   # finish_board.py's
wires = [t for t in tracks if t.GetClass() == "PCB_VIA" or t.GetNetCode() != gnd]
wires = [t for t in wires if not any(t is s for s in stitch)]
small = [f for f in feet if re.fullmatch(f"[{PARTS}]\\d+", f.GetReference())]
edge = Set(); b.GetBoardPolygonOutlines(edge, True)
place_refs()
for f in feet:   # specks in library footprints: too small to print
    for g in list(f.GraphicalItems()):
        if g.GetClass() == "PCB_SHAPE" and g.IsOnLayer(pcbnew.F_SilkS) and max(g.GetBoundingBox().GetWidth(), g.GetBoundingBox().GetHeight()) < mm(MIN_SILK):
            f.Remove(g); gone.append(g)

new, all_metal = [], Set()
for side, pid, cu, mask, silk, xf_art in [("F", "front-silk", pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_SilkS, FRONT),
                                          ("B", "back-silk", pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_SilkS, ART_BACK)]:
    white = art(pid, xf_art)
    plates = Set()
    for r in [label_plate(t) for t in texts(silk)] + [rect(grown(pad_box(f), PLATE)) for f in small if side == "F"]:
        plates.BooleanAdd(r)
    plates = grow(grow(plates, MERGE, MITER), -MERGE, MITER)   # mitered: stays right-angled
    keep, rings = Set(plates), Set()
    for p in pads:
        if p.IsOnLayer(mask): add_shape(rings, p.TransformShapeToPolygon, mask, mm(CLEAR), ERR, OUT)
        if p.HasHole() and p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: add_shape(rings, p.TransformHoleToPolygon, mm(CLEAR), ERR, OUT)
    for p in pieces(cut(grow(grow(rings, FILLET), -FILLET), rings), 0.03): rings.BooleanAdd(p)   # no white splinters where two rings meet
    keep.BooleanAdd(rings)
    r = MIN_SILK / 2
    white = grow(grow(white, r, MITER), -r, MITER)                    # close dark hairlines; mitered: corners stay sharp
    white = both(cut(white, keep), grow(edge, -RIM))
    white = cut(grow(grow(white, -r, MITER), r, MITER), keep)          # drop white hairlines; no both() with the old white: it loses islands on shared edges
    white = grow(white, 0.003, MITER)                                  # corners that only touch would break Fracture()
    white = [p for p in pieces(white, 0.05) if not leftover(p, plates)]

    # where metal may be: on GND pour, clear of everything else
    solid = Set()
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetCode() == gnd and z.IsOnLayer(cu):
            solid.BooleanAdd(Set(z.GetFilledPolysList(cu)))
    solid = grow(solid, -0.15)
    block = Set()
    for p in pads:
        if p.IsOnLayer(cu): add_shape(block, p.TransformShapeToPolygon, cu, mm(0.5), ERR, OUT)
        if p.HasHole(): add_shape(block, p.TransformHoleToPolygon, mm(0.3), ERR, OUT)
    for t in wires:
        if t.IsOnLayer(cu): add_shape(block, t.TransformShapeToPolygon, cu, mm(0.25), ERR, OUT)
    allowed = cut(solid, block)
    for p in white: allowed.BooleanSubtract(grow(p, KEYLINE))
    metal = []
    for m in pieces(art(pid.replace("silk", "metal"), xf_art)):
        lost, q = cut(m, allowed).Area() / 1e12, box(m.BBox())
        x = (q[0] + q[2]) / 2 - OX
        print(f"{side} metal at {W - x if side == 'B' else x:.1f},{(q[1] + q[3]) / 2 - OY:.1f}: {m.Area() / 1e12:.1f} mm2" + (f", LEFT DARK, {lost:.2f} mm2 blocked" if lost > 1e-3 else ""))
        if lost <= 1e-3:
            metal.append(m); all_metal.BooleanAdd(m)
    new += [(p, silk) for p in white] + [(m, mask) for m in metal]

under = grow(all_metal, 0.5)   # via radius 0.3 + 0.2
drop = [v for v in stitch if under.Contains(v.GetPosition())]
for v in drop:
    b.Remove(v)
shapes = []
for p, layer in new:
    a = p.Area()
    p.Fracture()
    if abs(p.Area() - a) > 1e-3 * a: sys.exit(f"polygon at {box(p.BBox())} broke in Fracture(), nothing written")
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_POLY)
    s.SetPolyShape(p); s.SetLayer(layer); s.SetFilled(True); s.SetWidth(0)
    b.Add(s); shapes.append(s)
tmp = BOARD.with_name("." + BOARD.name + ".silk")
b.Save(str(tmp))
for side_file in (".kicad_pro", ".kicad_prl"):   # Save() writes a project next to it
    Path(str(tmp) + side_file).unlink(missing_ok=True); tmp.with_suffix(side_file).unlink(missing_ok=True)
if BOARD.stat().st_mtime_ns != STAMP:
    tmp.unlink(); sys.exit("board changed on disk meanwhile, nothing written: rerun")
os.replace(tmp, BOARD)
print(f"{len(new)} shapes, {len(drop)} stitching vias removed under metal")
