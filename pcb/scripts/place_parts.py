#!/usr/bin/env kpy
"""Place non-key parts: electronics strip right of the inner column + antenna corner (pcb/ergogen/config.yaml), battery wire pads on the outer edge.

    kpy pcb/scripts/place_parts.py

Moves parts only: rerun route_board.py, finish_board.py, import_silk.py afterwards. All SMD on F.Cu (reversible rule). Limits enforced by check_layout.py.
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
    "C7": (76.0375, 49.95, 180),  # empty shunt pads for antenna tuning, pad 1 centered on the feed, at the antenna's foot
    # MCU at the top of the strip, left of its center: 12 tracks pass on its right
    "U1": (82.9, 43.0, 0),
    "Y1": (82.8, 49.0, 0),       # XI and XO both straight up from their pins
    "C2": (79.9, 49.6, 90),      # VINTA
    "L1": (83.1, 35.5, 270),     # DC-DC loop straight below VSW/VDCID: C3 and L1 centered on the VSW pin
    "C1": (81.025, 35.7, 90),     # VDCI: beside L1's output, GND toward C3's GND
    "C3": (83.1, 38.2, 180),     # VDD33/BAT
    # x >= 80.3 for every body edge below y 39.6: the trackpad cover's skirt runs at x 79.1..79.9 (cad/v2/case.py checks)
    # Trackpad ZIF, opening toward the inner edge (+x)
    "J3": (84.6, 20.0, 90),
    "R4": (81.025, 16.75, 90),       # SCL pull-up beside, SDA pull-up below the ZIF, BAT pads facing
    "R5": (83.42, 15.8375, 0),
    # USB-C: top outer corner, 75 mm from the antenna, edge flush with the ring column (y 53.43)
    "J1": (-1.5, 48.63, 180),
    "R2": (0.9, 43.6, 0),        # CC1  \ mirrored about J1's center line; VBUS passes between each one's pads
    "R3": (-3.9, 43.6, 180),     # CC2  /
    # Cell wires: outer edge, between the two lower pinky switches, right beside the battery bay (+ toward the user)
    "J4": (-8.85, 8.9, 90),
    # Power, in current order on two straight rows below the ring/middle columns:
    #   cell -> F1 -> Q1 -> BAT node (C5, U2 pin 3)      VBUS -> C4 -> U2 pin 4      U2 pin 5 -> R1 -> R8 -> GND
    "F1": (16.5, -1.3, 0),
    "Q1": (28.2, -1.3, 180),
    "C5": (31.1, -1.2125, 270),  # BAT
    "U2": (34.4, 0.6, 0),        # ME4075 SOT-23-5
    "C4": (37.8, -1.2125, 270),  # VBUS
    "R1": (38.7125, 1.55, 0),       # PROG, 5.1k
    "R8": (42.0125, 1.55, 0),       # PROG, 5.1k in series with R1 (10.2k)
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
