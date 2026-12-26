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
    "AE1": (77.55, 53.65, 0),     # copper 0.3 mm from both board edges, as in TI SWRA117D (D2, D3)
    "C7": (76.6875, 49.95, 180),  # empty shunt pads for antenna tuning, pad 1 centered on the feed's corner, below the "snow" lettering
    # MCU at the top of the strip, left of its center: 12 tracks pass on its right
    "U1": (82.9, 43.0, 0),
    "Y1": (83.5, 49.4, 0),       # XI straight up into the center of pad 1, XO between the pads
    "C2": (80.6, 49.85, 90),   # VINTA: ground and vias between it and the feed
    "C6": (78.6, 46.35, 135),    # VDCIA, at pin 25: in the strip between KEY_PA4 and the feed
    "L1": (83.1, 35.5, 270),     # DC-DC loop straight below VSW/VDCID: C3 and L1 centered on the VSW pin
    "C1": (81.025, 35.7, 90),     # VDCI: beside L1's output, GND toward C3's GND
    "C3": (83.1, 38.2, 180),     # VDD33/BAT
    # x >= 80.3 for every body edge below y 39.6: the trackpad cover's skirt runs at x 79.1..79.9 (cad/v2/case.py checks)
    # Trackpad ZIF, opening toward the inner edge (+x)
    "J3": (84.6, 20.0, 90),
    "R4": (81.15, 16.75, 90),       # SCL pull-up beside, SDA pull-up below the ZIF, BAT pads facing
    "R5": (83.545, 15.8375, 0),
    "J2": (81.6, 31.4, 0),       # SWD holes, between L1 and the ZIF: reachable from below with the case on, both halves
    # USB-C: top outer corner, 75 mm from the antenna, edge flush with the ring column (y 53.43)
    "J1": (-1.5, 48.63, 180),
    "R2": (0.9, 43.6, 0),        # CC1  \ mirrored about J1's center line; VBUS passes between each one's pads
    "R3": (-3.9, 43.6, 180),     # CC2  /
    "U6": (5.4, 44.4, 0),       # ESD array beside J1, clear of SW3's and SW6's bodies: the pair enters left, leaves right
    # Cell wires: outer edge, between the two lower pinky switches, right beside the battery bay (+ toward the user)
    "J4": (-8.85, 8.9, 90),
    # Power, in the gap below the ring/middle columns (docs/pcb.md, power.md):
    #   plus:  cell -> F1 -> Q1 -> BAT node (C5, U2)       minus: cell -> Q2 -> GND, gates straight across from U3
    "F1": (16.5, -1.3, 0),
    "Q1": (28.2, -1.3, 180),
    # protection: supply R6/C8 left of U3, sense R7 above Q2
    "C8": (13.9, -5.0, 270),
    "R6": (15.4, -4.0, 270),
    "U3": (18.55, -5.0, 180),
    "Q2": (23.4, -5.0, 180),
    "R7": (21.9, -2.35, 180),
    # second stage + dead-cell lockout, in the free field between the inner columns and the thumbs: same order as stage 1
    "C9": (58.5, -2.9, 270),
    "R15": (60.1, -2.9, 270),
    "U4": (63.9, -3.75, 180),
    "Q4": (68.85, -3.75, 180),
    "U5": (73.6, -3.75, 0),
    "C10": (75.0, -6.5, 0),
    "R16": (76.3, -3.75, 270),
    "R17": (77.85, -3.75, 270),
    "R18": (24.2, -0.4, 0),      # at Q3's end: if the long DET_OUT track breaks, Q3 still sees the polarity
    # reversed-cell gate around Q1: Q3 below it, R10 across it, R9 up to VBUS
    "Q3": (27.75, -5.0, 0),
    "R9": (30.9, -2.4, 90),
    "R10": (28.2, 1.2, 0),
    # charger CN3058E: VIN + BAT on its left (input side), ISET + TEMP on its right
    "C5": (33.1, -1.2125, 270),  # BAT
    "C4": (34.5, 2.4, 270),      # VBUS, beside VIN
    "R14": (32.9, 2.4, 90),      # 1.5 ohm in series with C4: damps USB plug-in
    "U2": (38.0, -0.4, 180),
    "R1": (42.6, -0.9, 0),       # ISET, 5.1k
    "R8": (42.6, -2.5, 180),     # ISET, 5.1k in series with R1 (10.2k)
    # temperature window: divider at the charger, NTC at the outer edge facing the middle of the cell
    "R12": (28.4, 3.2, 0),
    "R11": (30.85, 2.94, 90),
    "R13": (-8.4, 16.8, 90),
    # test pads: free strip between the thumbs and the index column, right above the protection lanes, around the bare-metal blade; BAT at the charger, VBUS at J1
    "TP1": (50.15, -0.9, 0), "TP2": (49.75, -3.4, 0), "TP3": (56.5, -2.4, 0), "TP4": (54.0, -2.6, 0),   # GND, CELL_M, CELL_N, VCELL
    "TP5": (46.2, -0.9, 0), "TP6": (-7.0, 44.4, 0),                                                 # BAT, VBUS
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
