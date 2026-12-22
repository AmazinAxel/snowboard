#!/usr/bin/env kpy
"""Place non-key parts: electronics strip right of the inner column + antenna corner (pcb/ergogen/config.yaml), battery JST in the lower fill.

    kpy pcb/scripts/place_parts.py

Moves parts only: rerun route_critical.py, route_nets.py, finish_board.py afterwards. All SMD on F.Cu (reversible rule). Limits enforced by check_layout.py.
"""
import sys
from pathlib import Path
import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
from place_keys import ORIGIN, BRD  # noqa: E402

# ref: (x, y, rotation deg) in ERGOGEN coords (origin = pinky bottom key, y up), KiCad rotation.
PLACE = {
    # RF: antenna in the top inner corner (nearest the other half, clear of hands, cell, USB shell + cable)
    "AE1": (76.9, 52.1, 0),
    "C7": (79.7, 46.9, 270),      # empty shunt pads for antenna tuning
    # MCU at the top of the strip under the trackpad edge
    "U1": (84.2, 43.0, 0),
    "Y1": (84.45, 49.0, 0),      # XI straight up into pad 1, XO between the lower pads to pad 3
    "C2": (81.45, 49.95, 90),      # VINTA
    "L1": (84.4, 35.5, 270),     # DC-DC loop straight below VSW/VDCID
    "C1": (81.75, 37.0, 270),     # VDCI
    "C3": (84.4, 38.2, 180),     # VDD33/BAT
    # Trackpad ZIF, opening toward the inner edge (+x)
    "J3": (85.3, 20.0, 90),
    "R4": (82.0, 24.8, 0),
    "R5": (82.0, 26.6, 0),
    # USB-C: top outer corner, 65 mm from the antenna, edge flush with the ring column (y 53.43)
    "J1": (-1.5, 48.63, 180),
    "R2": (4.0, 44.3, 0),       # CC1
    "R3": (-7.0, 44.3, 180),      # CC2
    # Power: cell -> protection -> Q1 -> charger in the gap below the ring/middle columns, next to the battery corner
    "J4": (14.0, -4.2, 0),       # wire pads (+ left, - right)
    # Cell protection: minus lead J4 -> Q2 -> GND, gates straight across to U3; plus lead J4 -> F1 -> Q1. Courtyards touch: no slack here
    "F1": (16.5, -1.5, 0),
    "Q2": (22.29, -4.88, 0),
    "U3": (27.18, -4.88, 0),
    "C6": (21.65, -2.25, 180),   # VDD to CELL_N
    "R6": (25.1, -2.25, 180),    # VDD
    "R7": (25.99, -7.5, 0),      # CS
    "Q1": (28.8, -1.3, 180),
    "U2": (35.8, 1.2, 180),
    "C5": (31.6, -2.4, 270),     # BAT
    "C4": (31.6, 4.2, 90),       # VBUS
    "R1": (40.6, 4.2, 270),      # ISET
    # M2 holes: heads clear every switch body
    "H1": (10.7, -5.6, 0), "H2": (53.5, 56.0, 0), "H3": (86.2, 3.0, 0), "H4": (48.6, -22.45, 0),
}

def main():
    board = pcbnew.LoadBoard(str(BRD))
    for ref, (x, y, r) in PLACE.items():
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            sys.exit(f"{ref} not on board; run build_board.py")
        if fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(ORIGIN[0] + x), pcbnew.FromMM(ORIGIN[1] - y)))
        fp.SetOrientationDegrees(r)
    pcbnew.SaveBoard(str(BRD), board)
    print(f"placed {len(PLACE)} parts")

if __name__ == "__main__":
    main()
