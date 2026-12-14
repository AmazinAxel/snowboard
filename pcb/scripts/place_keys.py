#!/usr/bin/env kpy
"""Place SW footprints at Ergogen points + draw Edge.Cuts from the Ergogen board outline.

    pcb/scripts/ergogen.sh && kpy pcb/scripts/place_keys.py

KEYMAP below = point name -> SW ref (physical key <-> GPIO choice, pinout.md "chosen at layout").
SW19-21 (TP nets) sit in the tp zone. Only moves switches + replaces Edge.Cuts; everything else untouched.
Ergogen y is up, KiCad y is down; ORIGIN offsets the layout on the sheet.
"""
import sys
from pathlib import Path
import yaml, pcbnew

PCB = Path(__file__).resolve().parents[1]
BRD = PCB / "snowboard.kicad_pcb"
OUT = PCB / "ergogen" / "out"
ORIGIN = (60.0, 120.0)  # mm, sheet position of ergogen (0,0)

KEYMAP = {  # SW<n> net = gen_schematic MCU_KEY_PINS order; SW17 = PB22 (boot) on the middle thumb, both halves
    "matrix_pinky_bottom": "SW1", "matrix_pinky_home": "SW2", "matrix_pinky_top": "SW3",
    "matrix_ring_bottom": "SW4", "matrix_ring_home": "SW5", "matrix_ring_top": "SW6",
    "matrix_middle_bottom": "SW7", "matrix_middle_home": "SW8", "matrix_middle_top": "SW9",
    "matrix_index_bottom": "SW10", "matrix_index_home": "SW11", "matrix_index_top": "SW12",
    "matrix_inner_bottom": "SW13", "matrix_inner_home": "SW14", "matrix_inner_top": "SW15",
    "thumb_near_cluster": "SW16", "thumb_home_cluster": "SW17", "thumb_far_cluster": "SW18",
    "tp_a_lower": "SW19", "tp_b_lower": "SW20", "tp_c_lower": "SW21",
}

def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(ORIGIN[0] + x), pcbnew.FromMM(ORIGIN[1] - y))

def outline_segments():
    """board.yaml from ergogen debug output: list of paths? Fall back to DXF LINE/ARC parse."""
    segs, pts, cur = [], [], None
    lines = (OUT / "outlines" / "board.dxf").read_text().splitlines()
    pairs = list(zip(lines[0::2], lines[1::2]))
    ent = None
    for code, val in pairs:
        code, val = code.strip(), val.strip()
        if code == "0":
            if ent:
                segs.append(ent)
            ent = {"type": val} if val in ("LINE", "ARC") else None
        elif ent is not None and code in ("10", "20", "11", "21", "40", "50", "51"):
            ent[code] = float(val)
    if ent:
        segs.append(ent)
    return segs

def main():
    pts = yaml.safe_load((OUT / "points" / "points.yaml").read_text())
    missing = set(KEYMAP) ^ set(pts)
    if missing:
        sys.exit(f"KEYMAP/points mismatch: {sorted(missing)}")
    board = pcbnew.LoadBoard(str(BRD))
    for name, ref in KEYMAP.items():
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            sys.exit(f"{ref} not on board; run build_board.py")
        p = pts[name]
        fp.SetPosition(mm(p["x"], p["y"]))
        fp.SetOrientationDegrees(p["r"])
    for d in [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]:
        board.Remove(d)
    import math
    for s in outline_segments():
        sh = pcbnew.PCB_SHAPE(board)
        sh.SetLayer(pcbnew.Edge_Cuts)
        sh.SetWidth(pcbnew.FromMM(0.1))
        if s["type"] == "LINE":
            sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
            sh.SetStart(mm(s["10"], s["20"]))
            sh.SetEnd(mm(s["11"], s["21"]))
        else:
            cx, cy, r, a0, a1 = s["10"], s["20"], s["40"], s["50"], s["51"]
            if a1 < a0:
                a1 += 360
            am = math.radians((a0 + a1) / 2)
            sh.SetShape(pcbnew.SHAPE_T_ARC)
            pt = lambda a: mm(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
            sh.SetArcGeometry(pt(a0), mm(cx + r * math.cos(am), cy + r * math.sin(am)), pt(a1))
        board.Add(sh)
    pcbnew.SaveBoard(str(BRD), board)
    print(f"placed {len(KEYMAP)} keys, outline {len(outline_segments())} segments")

if __name__ == "__main__":
    main()
