#!/usr/bin/env kpy
"""Place non-key parts: electronics strip right of the inner column + antenna corner (pcb/ergogen/config.yaml), ZIF/battery JST in the lower fill.

    kpy pcb/scripts/place_parts.py

PROVISIONAL until the key layout is final: move REGION (ergogen coords of the region's top-left) together
with the config.yaml region/notch, rerun ergogen.sh + place_keys.py + this. Positions are region-local mm,
KiCad axes (x right, y down). All SMD on F.Cu (reversible rule). Limits enforced by check_layout.py.
"""
import sys
from pathlib import Path
import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
from place_keys import ORIGIN, BRD  # noqa: E402

# ref: (x, y, rotation deg) in ERGOGEN coords (origin = pinky bottom key, y up), KiCad rotation.
# Strip right of the inner column: x 80.1 (inner-column socket copper) .. 89.7 (edge), y -11 .. 59. USB-C: top-edge pocket above the index column.
PLACE = {
    "AE1": (70.0, 51.1, 0),     # IFA in the corner above the inner column; top ~1.3 mm from edge (y 59.1)
    "U1": (85.0, 40.0, 0),
    "Y1": (85.0, 35.2, 0),      # <= 5 mm from U1 (X32MI/O)
    "L1": (81.5, 40.0, 90),     # DC-DC loop tight to VSW/VDCID
    "C1": (88.7, 40.0, 90),
    "C2": (81.3, 44.0, 90),     # VINTA
    "C3": (88.7, 44.0, 90),     # VDD33/BAT
    "J1": (53.5, 54.3, 180),    # USB-C mid-mount, opening +y into the top-edge notch (edge y 59.1)
    "R2": (46.2, 52.7, 90),     # CC1, beside J1
    "R3": (60.8, 52.7, 90),     # CC2
    "U2": (85.2, 5.0, 0),       # charger
    "C4": (81.3, 0.0, 90),      # VBUS
    "R1": (81.3, -3.5, 90),     # ISET
    "J3": (17.5, -29.0, 0),     # TPS43 ZIF (right half populates); below SW20 body; trackpad overhangs the tp block there
    "R4": (24.0, -27.5, 0),
    "R5": (24.0, -30.5, 0),
    "J2": (24.5, -36.5, 0),     # battery JST at the left side of the battery notch, far from AE1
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
