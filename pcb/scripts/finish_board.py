#!/usr/bin/env kpy
"""Routed board -> final board: GND pours on both layers, stitching vias, silkscreen for hand soldering.

    kpy pcb/scripts/finish_board.py [routed.kicad_pcb]   # default pcb/snowboard.routed.kicad_pcb -> pcb/snowboard.kicad_pcb

Rerunnable: drops its own zones, stitching vias (unlocked GND vias) and silk text first.
"""
import sys
from pathlib import Path
import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).parent))
from place_keys import BRD, ORIGIN, mm  # noqa: E402

GRID = 1.0          # mm, candidate raster for stitching vias
PITCH = 5.0         # mm, spacing of stitching vias on open ground
RF_PITCH = 1.6      # mm, along the antenna's ground edge
VIA, DRILL = 0.6, 0.3
RF_AREA = (72.6, 51.67, 89.7, 59.1)   # ergogen mm: no copper but AE1, up to the board edges
# text, x, y, layer, size, rotation. Battery polarity only: the rest of the silk is art (pcb/silk/art.svg).
SILK = [
    ("+", 14.0, -6.9, "F", 1.5, 0), ("-", 18.2, -6.9, "F", 1.5, 0),
    ("+", 14.0, -6.9, "B", 1.5, 0), ("-", 18.2, -6.9, "B", 1.5, 0),
]
# part refs in the packed cell-protection corner, moved off neighbouring pads (ergogen mm)
REFS = {"F1": (16.5, 0.2), "C6": (21.65, -0.3), "R6": (25.1, -0.3), "Q2": (22.3, -7.4), "R7": (28.6, -7.5), "U3": (31.0, -5.2)}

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
    src = sys.argv[1] if len(sys.argv) > 1 else str(BRD.with_name("snowboard.routed.kicad_pcb"))
    b = pcbnew.LoadBoard(src)
    gnd = b.FindNet("GND")
    for z in list(b.Zones()):
        b.Delete(z)
    for t in list(b.GetTracks()):
        if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND" and not t.IsLocked():
            b.Delete(t)
    for d in list(b.GetDrawings()):
        if d.GetClass() == "PCB_TEXT" and d.GetText() in {t[0] for t in SILK}:   # keep hand-drawn silk
            b.Delete(d)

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
    for ref in ("Y1", "J1", "J3", "C3"):   # too crowded for two thermal spokes
        for p in b.FindFootprintByReference(ref).Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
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
    vias = []
    def add(x, y):
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(mm(x, y)); v.SetWidth(pcbnew.FromMM(VIA)); v.SetDrill(pcbnew.FromMM(DRILL)); v.SetNet(gnd)
        b.Add(v); vias.append((x, y))
    def far(x, y, d):
        return all((x - a) ** 2 + (y - c) ** 2 >= d * d for a, c in vias)
    def usable(p):
        return not blocked.contains(p) and any(g.contains(p) for g in ok[F]) and any(g.contains(p) for g in ok[B])
    # 1) antenna ground edge
    x = x0
    while x <= x1:
        for dy in (0.6, 0.9, 1.3):
            p = Point(x, y0 - dy)
            if usable(p) and far(x, y0 - dy, 1.0):
                add(p.x, p.y); break
        x += RF_PITCH
    # 2) every F/B island pair overlap gets at least one via, then a PITCH raster
    for gf in ok[F]:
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
    bx0, by0, bx1, by1 = board.bounds
    y = by0
    while y < by1:
        x = bx0
        while x < bx1:
            if far(x, y, PITCH) and usable(Point(x, y)):
                add(x, y)
            x += GRID
        y += GRID
    for z in zones.values():
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)

    # silkscreen: part refs of the tiny SMD to Fab (they overlap), help for hand soldering
    for f in b.GetFootprints():
        if f.GetReference()[0] in "A":
            f.Reference().SetLayer(pcbnew.F_Fab)
    for r, at in REFS.items():
        b.FindFootprintByReference(r).Reference().SetPosition(mm(*at))
    for s, x, y, side, size, rot in SILK:
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s); t.SetLayer(pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS); t.SetMirrored(side == "B")
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size))); t.SetTextThickness(pcbnew.FromMM(size * 0.15))
        t.SetPosition(mm(x, y)); t.SetTextAngleDegrees(rot)
        b.Add(t)
    b.BuildConnectivity()
    filler.Fill(b.Zones())
    prune(b, zones, filler)
    pcbnew.SaveBoard(str(BRD), b)
    print(f"GND pours: {len(isl[F])}+{len(isl[B])} islands, {len(vias)} stitching vias -> {BRD.name}")

if __name__ == "__main__":
    main()
