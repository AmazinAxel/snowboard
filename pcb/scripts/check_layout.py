#!/usr/bin/env kpy
"""Machine-checked layout rules from docs/pcb.md (v2's equivalent of v1 static_asserts). DRC can't express these.

    kpy pcb/scripts/check_layout.py [board]      # exit 1 on any FAIL

Change a limit only together with docs/pcb.md.
"""
import sys
from pathlib import Path
import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
from place_keys import mm as sheet  # noqa: E402  ergogen (x, y) -> sheet position

PCB = Path(__file__).resolve().parents[1]
MAX_XTAL_MM = 6.5      # crystal next to X32MI/O
MAX_DCDC_MM = 7.6      # L1 + VDCI cap tight to VSW/VDCID
MIN_BATT_MM = 15.0     # battery wire pads away from antenna; the pouch itself is placed by the case pocket
CELL = (-23.5, -7.9, -11.7, 38.6)  # tabbed battery cell x0, y0, x1, y1 in ergogen coords (docs/pcb.md): no board, no parts
MAX_NTC_MM = 4.0       # charge thermistor beside the cell
SAFETY = [("J4", "1", "CELL_P"), ("J4", "2", "CELL_N"), ("F1", "1", "CELL_P"), ("F1", "2", "VCELL"),
          ("U3", "5", "PROT_VDD"), ("U3", "6", "CELL_N"), ("U3", "1", "FET_OD"), ("U3", "3", "FET_OC"), ("U3", "2", "PROT_CS"),
          ("Q2", "1", "CELL_N"), ("Q2", "3", "CELL_M"), ("Q2", "6", "FET_OD"), ("Q2", "4", "FET_OC"),
          ("U4", "5", "PROT2_VDD"), ("U4", "6", "CELL_N"), ("U4", "1", "FET2_OD"), ("U4", "3", "FET2_OC"), ("U4", "2", "PROT2_CS"),
          ("Q4", "1", "CELL_M"), ("Q4", "3", "GND"), ("Q4", "6", "FET2_OD"), ("Q4", "4", "FET2_OC"),
          ("U5", "1", "DET_OUT"), ("U5", "2", "GND"), ("U5", "3", "DET_VIN"), ("R18", "1", "VCELL"), ("R18", "2", "DET_OUT"),
          ("R7", "1", "GND"), ("R16", "1", "GND"),
          ("Q1", "1", "Q1_GATE"), ("Q1", "2", "BAT"), ("Q1", "3", "VCELL"), ("Q3", "1", "DET_OUT"), ("Q3", "2", "GND"), ("Q3", "3", "Q1_GATE"),
          ("U6", "1", "USB_DN"), ("U6", "6", "USB_DN"), ("U6", "3", "USB_DP"), ("U6", "4", "USB_DP"), ("U6", "2", "GND"), ("U6", "5", "VBUS"),
          ("TP1", "1", "GND"), ("TP2", "1", "CELL_M"), ("TP3", "1", "CELL_N"), ("TP4", "1", "VCELL"), ("TP5", "1", "BAT"), ("TP6", "1", "VBUS"),
          ("U2", "1", "TEMP"), ("R13", "1", "TEMP"), ("R13", "2", "GND")]
EDGE_MM = 1.5          # USB-C mid-mount at board edge

fails = []
def check(ok, msg):
    print(("ok   " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)

def mm(v):
    return pcbnew.ToMM(v)

def dist(a, b):
    p, q = a.GetPosition(), b.GetPosition()
    return ((mm(p.x) - mm(q.x)) ** 2 + (mm(p.y) - mm(q.y)) ** 2) ** 0.5

def main():
    board = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else str(PCB / "snowboard.kicad_pcb"))
    fp = {f.GetReference(): f for f in board.GetFootprints()}
    edge = board.GetBoardEdgesBoundingBox()
    check(edge.GetWidth() > 0, "Edge.Cuts outline present")

    # all footprints on the board
    for r, f in sorted(fp.items()):
        check(edge.Contains(f.GetPosition()), f"{r} inside outline")

    # reversible: every non-switch part on ONE face (sockets on SW footprints cover both faces)
    smd = {r: f.GetLayer() for r, f in fp.items() if not r.startswith("SW")}
    check(len(set(smd.values())) <= 1, f"all SMD on one face ({sorted({board.GetLayerName(l) for l in smd.values()})})")

    if "U1" in fp:
        u1 = fp["U1"]
        if "Y1" in fp:
            check(dist(u1, fp["Y1"]) <= MAX_XTAL_MM, f"Y1 within {MAX_XTAL_MM} mm of U1 ({dist(u1, fp['Y1']):.1f})")
        for r in ("L1", "C1"):
            if r in fp:
                check(dist(u1, fp[r]) <= MAX_DCDC_MM, f"{r} within {MAX_DCDC_MM} mm of U1 ({dist(u1, fp[r]):.1f})")
    if "J4" in fp and "AE1" in fp:
        d = dist(fp["AE1"], fp["J4"])
        check(d >= MIN_BATT_MM, f"battery pads J4 >= {MIN_BATT_MM} mm from antenna AE1 ({d:.1f})")

    # battery safety wiring (docs/power.md section Protection): ref, pad, net. Changing any of these can remove a protection layer
    for r, pad, net in SAFETY:
        got = {p.GetNetname().lstrip("/") for p in fp[r].Pads() if p.GetNumber() == pad} if r in fp else set()
        check(got == {net}, f"battery safety: {r}.{pad} on {net} (is {', '.join(got) or 'missing'})")
    on_cell_n = {r for r, f in fp.items() for p in f.Pads() if p.GetNetname() == "/CELL_N"}
    check(on_cell_n == {"J4", "Q2", "U3", "C8", "U4", "C9", "TP3"}, f"battery safety: nothing else on CELL_N ({', '.join(sorted(on_cell_n))})")
    on_cell_m = {r for r, f in fp.items() for p in f.Pads() if p.GetNetname() == "/CELL_M"}
    check(on_cell_m == {"Q2", "Q4", "TP2"}, f"battery safety: nothing bypasses either stage at CELL_M ({', '.join(sorted(on_cell_m))})")
    bare = [mm((p.GetPosition() - fp["TP3"].GetPosition()).EuclideanNorm()) for f in fp.values() for p in f.Pads() if p.GetNetname() == "GND" and p.IsOnLayer(pcbnew.F_Mask)] if "TP3" in fp else [0]
    check(min(bare) >= 3.0, f"battery safety: test pad TP3 (CELL_N) >= 3 mm from bare ground pads ({min(bare):.1f})")
    on_cell_p = {r for r, f in fp.items() for p in f.Pads() if p.GetNetname() == "/CELL_P"}
    check(on_cell_p == {"J4", "F1"}, f"battery safety: nothing taps the cell before the fuse ({', '.join(sorted(on_cell_p))})")
    if "R13" in fp:
        d = mm(fp["R13"].GetPosition().x - sheet(CELL[2], 0).x)
        check(0 < d <= MAX_NTC_MM, f"battery safety: thermistor R13 within {MAX_NTC_MM} mm of the cell ({d:.1f})")

    # battery cell sits in the PCB plane: its rectangle must be free of board and parts
    a, b = sheet(CELL[0], CELL[3]), sheet(CELL[2], CELL[1])
    cell = pcbnew.SHAPE_POLY_SET()
    cell.NewOutline()
    for x, y in ((a.x, a.y), (b.x, a.y), (b.x, b.y), (a.x, b.y)):
        cell.Append(x, y)
    outline = pcbnew.SHAPE_POLY_SET()
    check(board.GetBoardPolygonOutlines(outline, False), "outline is closed")
    cell.BooleanIntersection(outline)
    check(cell.Area() == 0, "battery cell area free of board")
    box = pcbnew.BOX2I(a, pcbnew.VECTOR2I(b.x - a.x, b.y - a.y))
    hit = [r for r, f in fp.items() if box.Intersects(f.GetBoundingBox(False))]
    check(not hit, f"battery cell area free of parts {hit if hit else ''}")

    if "J1" in fp:
        # nearest Edge.Cuts item to the connector body (works for notches, not just the outer bbox)
        bb = fp["J1"].GetBoundingBox(False)
        corners = [pcbnew.VECTOR2I(x, y) for x in (bb.GetLeft(), bb.GetRight()) for y in (bb.GetTop(), bb.GetBottom())]
        edges = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
        def seg_d(p, a, b):
            ax, ay, bx, by, px, py = a.x, a.y, b.x, b.y, p.x, p.y
            l2 = (bx - ax) ** 2 + (by - ay) ** 2 or 1
            t = max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / l2))
            return ((px - ax - t * (bx - ax)) ** 2 + (py - ay - t * (by - ay)) ** 2) ** 0.5
        dmin = min(mm(seg_d(c, e.GetStart(), e.GetEnd())) for c in corners for e in edges)
        check(dmin <= EDGE_MM, f"USB-C J1 at board edge (<= {EDGE_MM} mm, {dmin:.2f})")

    # antenna keepout: rule area named ANT_KEEPOUT required once antenna is drawn
    zones = list(board.Zones()) + [z for f in fp.values() for z in f.Zones()]
    keep = [z for z in zones if z.GetIsRuleArea() and "ANT" in z.GetZoneName().upper()]
    check(bool(keep), "antenna keepout rule area (name contains ANT) present")
    for z in keep:
        owner = z.GetParentFootprint()
        hit = [r for r, f in fp.items() if r != (owner.GetReference() if owner else "AE1") and z.GetBoundingBox().Intersects(f.GetBoundingBox(False))]
        check(not hit, f"nothing inside {z.GetZoneName()} {hit if hit else ''}")

    print(f"\n{len(fails)} FAIL")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
