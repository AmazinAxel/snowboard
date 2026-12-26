#!/usr/bin/env kpy
"""Routed board -> final board: GND pours on both layers, stitching vias, silkscreen for hand soldering.

    kpy pcb/scripts/finish_board.py [board.kicad_pcb]   # default: pcb/snowboard.kicad_pcb in place, after route_board.py

Rerunnable: drops its own zones, stitching vias (unlocked GND vias) and silk text first.
"""
import math
import sys
from pathlib import Path
import pcbnew
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).parent))
from place_keys import BRD, ORIGIN, mm  # noqa: E402

N = 6
GRID = (17.5 / N, 17 / N)   # mm, stitching raster: 6 x 6 per key (2.9 mm = lambda / 20 at 2.45 GHz on FR4), centered on each key, following the column stagger
MIN_PITCH = 2.0     # mm, raster vias never closer than this to another ground via
REACH = 4.0         # mm, max distance from front pour to its nearest via
EDGE, EDGE_PITCH = 0.9, 2.9    # mm, fence along the board outline: inset, pitch
SCRAP = 2.0         # mm2, cut-off bits of pour smaller than this get no via: the fill then drops them
COLUMN_KEYS = ("SW1", "SW4", "SW7", "SW10", "SW13")   # one key per column, sets the raster's x and y phase
RF_PITCH = 1.5      # mm, along the antenna's ground edge
VIA, DRILL = 0.6, 0.3
RF_AREA = (72.6, 53.9, 89.7, 59.1)   # ergogen mm: no copper but AE1, up to the board edges; lower edge = top of the antenna pads (TI SWRA117D, D4)
# ground vias with a job of their own, before any raster
FEED_FENCE = [(76.35, 51.3), (77.2, 48.6), (77.17, 47.78),  # both sides of the antenna feed
              (78.8, 50.3), (78.8, 51.8)]
USB_FENCE = [(-1.5 + s * dx, y) for s in (-1, 1) for dx, y in ((3.25, 44.8), (4.45, 46.05), (4.45, 44.8), (4.45, 43.6), (4.45, 42.35))]   # mirrored about J1
# text, x, y, layer, size, rotation. Battery polarity, debug holes, boot key: the rest of the silk is art (pcb/silk/art.svg).
SILK = [
    ("+", -6.6, 8.9, "F", 1.5, 0), ("-", -6.6, 13.1, "F", 1.5, 0),
    ("LiFePO4 3.2V", -1.3, 11.0, "F", 0.8, 0), ("LiFePO4 3.2V", -1.3, 11.0, "B", 0.8, 0),   # between + and -
    ("+", -6.6, 8.9, "B", 1.5, 0), ("-", -6.6, 13.1, "B", 1.5, 0),
    ("BOOT", 57.5, -17.0, "F", 1.0, -10), ("BOOT", 57.5, -17.0, "B", 1.0, -10),
    # test pads. CM = CELL_M (between the stages), C- = CELL_N (cell minus, NOT ground), C+ = VCELL (cell plus behind F1)
    *[(s, x, y, "F", 0.8, 0) for s, x, y in
      (("GND", 50.15, 0.7), ("CM", 49.75, -4.9), ("C-", 56.5, -0.45), ("C+", 54.0, -4.15), ("BAT", 46.2, 0.7), ("VBUS", -7.9, 42.5))],
    *[(s, x + (0.4 if side == "B" and x < 82 else 0), y, side, 1.0, 0) for side in "FB" for s, x, y in   # back: clear of SW14's socket pad
      (("3V3", 81.2, 33.0), ("GND", 86.9, 31.4), ("CLK", 81.2, 27.2), ("DIO", 86.9, 28.86))],
]
# part refs moved off neighbouring pads (ergogen mm)
REFS = {"SW1": (0, 8.9), "J1": (6.3, 48.6), "R2": (0.9, 42.29), "R3": (-3.9, 42.29), "U6": (5.4, 42.02), "F1": (16.5, 0.4), "Q1": (25.6, -1.6), "Q2": (23.4, -7.5), "SW17": (59.24, -10.84), "SW18": (78.56, -16.13), "U3": (18.55, -7.5), "C8": (12.65, -5.0), "R6": (15.45, -6.75), "Q3": (27.75, -7.45), "R13": (-7.15, 16.8), "SW16": (39.46, -9.65), "SW3": (0, 36.95), "R5": (83.52, 14.29), "Y1": (87.2, 49.4),
        "C3": (85.9, 38.2), "C4": (34.57, 5.1), "C6": (78.6, 44.05), "C7": (74.1, 49.95), "C10": (75.0, -7.95), "J3": (80.9, 20.6), "Q4": (68.85, -6.3), "R7": (19.2, -2.55), "R8": (42.6, -3.93), "R9": (30.94, -5.0)}
REF_ANGLE = {"C6": 0, "J3": 0}   # level, although the part is not
U6_PIN1 = (5.05, 46.02)   # above the inner end of pad 1
REF_SIZE = {"R13": 0.8, "Q1": 0.8, "U6": 0.8}   # tight spots

def own_marks(b):
    """footprint silk that the pads or the board edge would cut into scraps: follow the cleaned library, move U6's pin 1 mark off J1's leg"""
    gone = []
    for f in b.GetFootprints():
        lines = [g for g in f.GraphicalItems() if g.GetClass() == "PCB_SHAPE" and g.IsOnLayer(pcbnew.F_SilkS)]
        for g in lines:
            if g.GetShape() == pcbnew.SHAPE_T_SEGMENT and (f.GetReference() == "J1" or
                    f.GetReference() == "Y1" and g.GetStart().x == g.GetEnd().x and abs(abs(g.GetStart().x - f.GetPosition().x) - pcbnew.FromMM(2.03)) < 1000):
                f.Remove(g); gone.append(g)
            elif f.GetReference() == "U6" and g.GetShape() == pcbnew.SHAPE_T_POLY:
                g.Move(mm(*U6_PIN1) - g.GetPolyShape().BBox().GetCenter())
            elif f.GetReference() == "U6" and xy(g.GetStart())[1] > xy(f.GetPosition())[1] and min(xy(g.GetStart())[0], xy(g.GetEnd())[0]) < U6_PIN1[0]:
                f.Remove(g); gone.append(g)   # left half of the top line, where the mark goes
    return gone   # keep referenced: GC of removed items corrupts SWIG

def labels(b):
    """part refs and SILK texts to the positions above; also callable on its own on a finished board"""
    for d in list(b.GetDrawings()):
        if d.GetClass() == "PCB_TEXT" and d.GetText() in {t[0] for t in SILK}:   # keep hand-drawn silk
            b.Delete(d)
    for r, at in REFS.items():
        b.FindFootprintByReference(r).Reference().SetPosition(mm(*at))
    for f in b.GetFootprints():
        if f.GetReference().startswith("TP") or f.GetReference() == "J4":   # named by net / polarity in SILK instead
            f.Reference().SetVisible(False)
    for r, a in REF_ANGLE.items():
        b.FindFootprintByReference(r).Reference().SetTextAngleDegrees(a)
    for r, size in REF_SIZE.items():
        t = b.FindFootprintByReference(r).Reference()
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size))); t.SetTextThickness(pcbnew.FromMM(size * 0.15))
    b._own_marks = own_marks(b)
    for s, x, y, side, size, rot in SILK:
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s); t.SetLayer(pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS); t.SetMirrored(side == "B")
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size))); t.SetTextThickness(pcbnew.FromMM(size * 0.15))
        t.SetPosition(mm(x, y)); t.SetTextAngleDegrees(rot)
        b.Add(t)

def xy(p):  # KiCad position -> ergogen mm
    return pcbnew.ToMM(p.x) - ORIGIN[0], ORIGIN[1] - pcbnew.ToMM(p.y)

def poly(sps):
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        ring = [xy(o.CPoint(k)) for k in range(o.PointCount())]
        holes = [[xy(sps.Hole(i, h).CPoint(k)) for k in range(sps.Hole(i, h).PointCount())] for h in range(sps.HoleCount(i))]
        if len(ring) > 2:
            out.append(Polygon(ring, holes).buffer(0))
    return out

def prune(b, zones, filler):
    """Drop stitching vias that only join two scraps of pour (DRC reports pads that end up unconnected)."""
    parts = [(l, g) for l, z in zones.items() for g in poly(z.GetFilledPolysList(l))]
    par = list(range(len(parts)))
    def find(i):
        while par[i] != i:
            i = par[i]
        return i
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
    pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == "GND"]
    def touch(at, r, layers):
        return [i for i, (l, g) in enumerate(parts) if l in layers and g.distance(Point(at)) < r]
    links = [(v, touch(xy(v.GetPosition()), VIA / 2, zones)) for v in vias]
    links += [(p, touch(xy(p.GetPosition()), pcbnew.ToMM(max(p.GetSize().x, p.GetSize().y)) / 2 + 0.3, [l for l in zones if p.IsOnLayer(l)])) for p in pads]
    for t in b.GetTracks():
        if t.GetClass() != "PCB_VIA" and t.GetNetname() == "GND":
            line = LineString([xy(t.GetStart()), xy(t.GetEnd())])
            links.append((t, [i for i, (l, g) in enumerate(parts) if l == t.GetLayer() and g.intersects(line)]))
            ends = [k for k, (v, _) in enumerate(links[:-1]) if v.GetClass() == "PCB_VIA" and line.distance(Point(xy(v.GetPosition()))) < 0.05]
            links[-1][1].extend(i for k in ends for i in links[k][1])
    for _, t in links:
        for i in t[1:]:
            par[find(i)] = find(t[0])
    main_ = find(max(range(len(parts)), key=lambda i: parts[i][1].area))
    lost = 0
    for it, t in links:
        if t and find(t[0]) == main_:
            continue
        if it.GetClass() == "PCB_VIA":
            if not it.IsLocked():
                b.Delete(it); lost += 1
    if lost:
        b.BuildConnectivity(); filler.Fill(b.Zones())
        print(f"pruned {lost} vias on isolated scraps")

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else str(BRD)
    b = pcbnew.LoadBoard(src)
    gnd = b.FindNet("GND")
    for z in list(b.Zones()):
        b.Delete(z)
    for t in list(b.GetTracks()):
        if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND" and not t.IsLocked():
            b.Delete(t)

    outline = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(outline, False)
    board = unary_union(poly(outline))

    x0, y0, x1, y1 = RF_AREA
    k = pcbnew.ZONE(b)
    k.SetIsRuleArea(True); k.SetZoneName("ANT_EDGE_KEEPOUT"); k.SetLayerSet(pcbnew.LSET.AllCuMask())
    k.SetDoNotAllowTracks(False); k.SetDoNotAllowVias(False); k.SetDoNotAllowPads(False)
    k.SetDoNotAllowFootprints(False); k.SetDoNotAllowZoneFills(True)
    o = k.Outline(); o.NewOutline()
    for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(mm(*p))
    b.Add(k)

    zones = {}
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer); z.SetNet(gnd); z.SetZoneName(f"GND_{b.GetLayerName(layer)[0]}")
        z.SetLocalClearance(pcbnew.FromMM(0.2)); z.SetMinThickness(pcbnew.FromMM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)      # thermal spokes: GND pads stay iron-solderable
        z.SetThermalReliefGap(pcbnew.FromMM(0.25)); z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetIsFilled(False)
        o = z.Outline(); o.NewOutline()
        for x, y in board.exterior.coords[:-1]:
            o.Append(mm(x, y))
        b.Add(z); zones[layer] = z
    for ref in ("Y1", "J1", "J3", "C3", "AE1"):   # too crowded for two thermal spokes; AE1: the antenna's short to ground
        for p in b.FindFootprintByReference(ref).Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD or ref == "AE1":
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    for p in b.FindFootprintByReference("U1").Pads():   # exposed pad = the chip's only ground (RF return too): four wide spokes
        if p.GetNumber() == "33":
            p.SetLocalThermalSpokeWidthOverride(pcbnew.FromMM(1.0))
    for p in b.FindFootprintByReference("J4").Pads():      # hand-soldered cell wires: a bridge to ground here would bypass the protection
        p.SetLocalClearance(pcbnew.FromMM(0.5))
    filler = pcbnew.ZONE_FILLER(b)
    # islands must survive the first fill: they are what the vias rescue
    for z in zones.values():
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    filler.Fill(b.Zones())
    isl = {l: poly(z.GetFilledPolysList(l)) for l, z in zones.items()}

    # copper / drill obstacles for a stitching via
    r = VIA / 2
    block = [Point(xy(t.GetPosition())).buffer(pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2 + 0.25 + r) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    for f in b.GetFootprints():
        for p in f.Pads():
            q = pcbnew.SHAPE_POLY_SET()
            lay = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
            p.TransformShapeToPolygon(q, lay, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_OUTSIDE)
            g = unary_union(poly(q))
            block.append(g.buffer(0.3 + r))   # never in or beside a pad: no solder wicking
    blocked = unary_union(block)
    ok = {l: [g.buffer(-(r + 0.02)) for g in isl[l]] for l in isl}
    F, B = pcbnew.F_Cu, pcbnew.B_Cu
    vias = [xy(t.GetPosition()) for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]   # route_board.py's
    fixed = len(vias)
    def add(x, y):
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(mm(x, y)); v.SetWidth(pcbnew.FromMM(VIA)); v.SetDrill(pcbnew.FromMM(DRILL)); v.SetNet(gnd)
        b.Add(v); vias.append((x, y))
    def far(x, y, d):
        return all((x - a) ** 2 + (y - c) ** 2 >= d * d for a, c in vias)
    def usable(p):
        return not blocked.contains(p) and any(g.contains(p) for g in ok[F]) and any(g.contains(p) for g in ok[B])
    # 1) antenna: feed fence, then its ground edge outward from the feed
    ax, ay = xy(b.FindFootprintByReference("AE1").GetPosition())
    for x, y in FEED_FENCE + USB_FENCE:
        if usable(Point(x, y)):
            add(x, y)
        else:
            print(f"no room for the fence via at {x:.2f}, {y:.2f}")
    for s in (-1, 1):
        x = ax + s * 1.25
        while x0 + 0.2 <= x <= x1 - EDGE:
            for dy in (0.6, 0.9, 1.3):
                if usable(Point(x, y0 - dy)) and far(x, y0 - dy, 1.0):
                    add(x, y0 - dy); break
            x += s * RF_PITCH
    # 2) one at every ground pad of the small parts and at every layer change of USB and power (return path)
    def beside(shape, gap, reach):
        ring = shape.buffer(gap + r)
        if any(shape.distance(Point(v)) < reach for v in vias):
            return
        spots = [Point(q) for q in ring.exterior.segmentize(0.1).coords]
        spots = [q for q in spots if usable(q) and far(q.x, q.y, 0.9)]
        if spots:
            c = shape.centroid
            q = min(spots, key=lambda q: (round(q.distance(c), 1), abs((q.x - c.x) * (q.y - c.y))))   # nearest, on an axis of the pad
            add(q.x, q.y)
    for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        if f.GetReference()[0] in "CFLQRUY":
            for p in f.Pads():
                if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNumber() != "33":
                    q = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(q, F, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_OUTSIDE)
                    beside(unary_union(poly(q)), 0.32, 1.0)
    for t in list(b.GetTracks()):
        if t.GetClass() == "PCB_VIA" and t.GetNetname() in ("/USB_DP", "/USB_DN", "/VBUS", "/BAT", "/VDCI", "/CELL_P"):
            beside(Point(xy(t.GetPosition())).buffer(r), 0.45, 1.2)
    # 3) fence along the outline, even steps per edge
    inner = board.buffer(-EDGE, join_style=2).simplify(0.01).exterior.coords
    for a, c in zip(inner, inner[1:]):
        n = max(1, math.ceil(math.dist(a, c) / EDGE_PITCH))
        for i in range(n):
            x, y = a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n
            if usable(Point(x, y)) and far(x, y, 1.4):
                add(x, y)
    # 4) raster around every key, columns continued to the board edges
    keys = sorted({(round(x, 2), round(y, 2)) for x, y in (xy(f.GetPosition()) for f in b.GetFootprints() if f.GetReference() in COLUMN_KEYS)})
    bx0, by0, bx1, by1 = board.bounds
    first, last = keys[0], keys[-1]
    cols = [(first[0] - 17.5, first[1])] + keys + [(last[0] + 17.5, last[1])]
    for cx, cy in cols:
        for i in range(N):
            x = cx + (i - (N - 1) / 2) * GRID[0]
            y = cy + (math.ceil((by0 - cy) / GRID[1] - 0.5) + 0.5) * GRID[1]
            while y < by1:
                if far(x, y, MIN_PITCH) and usable(Point(x, y)):
                    add(x, y)
                y += GRID[1]
    # 5) every F/B island pair overlap that still has none gets one via
    for gf in (g for g, whole in zip(ok[F], isl[F]) if whole.area >= SCRAP):
        for gb in ok[B]:
            c = gf.intersection(gb).difference(blocked)
            if c.is_empty:
                continue
            parts = list(c.geoms) if hasattr(c, "geoms") else [c]
            big = max((q for q in parts if q.area > 0), key=lambda q: q.area, default=None)
            if big is None:
                continue
            p = big.representative_point()
            if not any(gf.buffer(0.1).contains(Point(v)) and gb.buffer(0.1).contains(Point(v)) for v in vias) and far(p.x, p.y, 0.9):
                add(p.x, p.y)
    # 6) no spot of front pour farther than REACH from a via of its own piece: long strips between tracks get one at each end
    for gf, whole in zip(ok[F], isl[F]):
        room = gf.difference(blocked).intersection(unary_union(ok[B]))
        if whole.area < SCRAP or room.is_empty:
            continue
        for _ in range(200):
            near = MultiPoint([v for v in vias if whole.contains(Point(v))] or [(1e3, 1e3)])
            cand = room.difference(near.buffer(MIN_PITCH))
            rim = [Point(q) for g in getattr(cand, "geoms", [cand]) if g.area > 0 for q in g.exterior.segmentize(0.5).coords]
            p = max(rim, key=near.distance, default=None)
            if p is None or near.distance(p) <= REACH:
                break
            add(p.x, p.y)
    for z in zones.values():
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)

    # silkscreen: part refs of the tiny SMD to Fab (they overlap), help for hand soldering
    for f in b.GetFootprints():
        if f.GetReference()[0] in "A":
            f.Reference().SetLayer(pcbnew.F_Fab)
    labels(b)
    b.BuildConnectivity()
    filler.Fill(b.Zones())
    prune(b, zones, filler)
    pcbnew.SaveBoard(str(BRD), b)
    print(f"GND pours: {len(isl[F])}+{len(isl[B])} islands, {len(vias) - fixed} stitching vias -> {BRD.name}")

if __name__ == "__main__":
    main()
