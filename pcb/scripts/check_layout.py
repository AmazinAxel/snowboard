#!/usr/bin/env kpy
"""Machine-checked layout rules from docs/pcb.md (v2's equivalent of v1 static_asserts). DRC can't express these.

    kpy pcb/scripts/check_layout.py [board]      # exit 1 on any FAIL

Change a limit only together with docs/pcb.md.
"""
import sys
from pathlib import Path
import pcbnew

PCB = Path(__file__).resolve().parents[1]
MAX_XTAL_MM = 5.0      # crystal next to X32MI/O
MAX_DCDC_MM = 6.0      # L1 + VDCI cap tight to VSW/VDCID
MIN_BATT_MM = 15.0     # battery JST (cell lead exit) away from antenna; the pouch itself is placed by the case pocket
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
    if "J2" in fp and "AE1" in fp:
        d = dist(fp["AE1"], fp["J2"])
        check(d >= MIN_BATT_MM, f"battery J2 >= {MIN_BATT_MM} mm from antenna AE1 ({d:.1f})")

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
        hit = [r for r, f in fp.items() if (owner is None or r != owner.GetReference()) and z.GetBoundingBox().Intersects(f.GetBoundingBox(False))]
        check(not hit, f"nothing inside {z.GetZoneName()} {hit if hit else ''}")

    print(f"\n{len(fails)} FAIL")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
