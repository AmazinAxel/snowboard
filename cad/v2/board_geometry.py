#!/usr/bin/env kpy
"""Dump what the case needs from the real board -> cad/v2/board.json. Rerun after any layout change.

    kpy cad/v2/board_geometry.py

Coordinates: ergogen mm (origin = pinky bottom key, y up), left half seen from above.
"""
import json, sys
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pcb/scripts"))
from place_keys import ORIGIN, BRD  # noqa: E402

mm = pcbnew.ToMM
def xy(p):
    return [round(mm(p.x) - ORIGIN[0], 4), round(ORIGIN[1] - mm(p.y), 4)]

def polys(ps):
    return [[xy(ps.Outline(i).CPoint(k)) for k in range(ps.Outline(i).PointCount())] for i in range(ps.OutlineCount())]

board = pcbnew.LoadBoard(str(BRD))
outline = pcbnew.SHAPE_POLY_SET()
assert board.GetBoardPolygonOutlines(outline, False) and outline.OutlineCount() == 1, "outline not one closed loop"
out = {"thickness": mm(board.GetDesignSettings().GetBoardThickness()), "outline": polys(outline)[0], "parts": {}}
for f in board.GetFootprints():
    pads = []
    for p in f.Pads():
        ps = pcbnew.SHAPE_POLY_SET()
        p.TransformShapeToPolygon(ps, pcbnew.F_Cu, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_OUTSIDE)
        if not ps.OutlineCount():
            p.TransformShapeToPolygon(ps, pcbnew.B_Cu, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_OUTSIDE)
        pads.append({"num": p.GetNumber(), "at": xy(p.GetPosition()), "drill": mm(p.GetDrillSize().x),
                     "F": p.IsOnLayer(pcbnew.F_Cu), "B": p.IsOnLayer(pcbnew.B_Cu), "poly": polys(ps)[0] if ps.OutlineCount() else []})
    out["parts"][f.GetReference()] = {
        "at": xy(f.GetPosition()), "rot": f.GetOrientationDegrees(), "fp": str(f.GetFPID().GetLibItemName()),
        "side": "B" if f.IsFlipped() else "F", "courtyard": polys(f.GetCourtyard(pcbnew.F_CrtYd)), "pads": pads}
(Path(__file__).parent / "board.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
print(f"{len(out['parts'])} footprints, {len(out['outline'])} outline points")
