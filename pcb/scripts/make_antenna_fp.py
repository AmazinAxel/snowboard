#!/usr/bin/env kpy
"""snowboard:ANT_IFA_TI_SWRA117D = stock RF_Antenna:Texas_SWRA117D_2.4GHz_Right, free end shortened by TRIM, + ANT_KEEPOUT rule area.

TI AN043/SWRA117D meandered IFA, 50 ohm at 2.45 GHz (CH592 ANT: "connect the antenna directly").
Our 1.6 mm FR4, the large ground and the case pull the resonance down; TRIM puts it back (simulation: docs/pcb.md). Final tuning on the bench (NanoVNA).
Keepout = antenna bbox + MARGIN on three sides; feed side: ends at the top of the pads, where the ground starts in the TI layout (D4), all copper layers: no vias/pours/footprints from other parts (tracks allowed: feed line; route nothing else through).
Rerun to regenerate: kpy pcb/scripts/make_antenna_fp.py
"""
import glob
from pathlib import Path
import pcbnew

MARGIN = 1.0  # mm
TRIM = 0.6    # mm off the free end (TI L1 = 3.94 -> 3.34), about +110 MHz per mm; long rather than short: it can be cut on the bench
LIB = str(Path(__file__).resolve().parents[1] / "lib" / "snowboard.pretty")
stock = sorted(glob.glob("/nix/store/*-kicad-footprints-*/share/kicad/footprints/RF_Antenna.pretty"))[-1]
fp = pcbnew.FootprintLoad(stock, "Texas_SWRA117D_2.4GHz_Right")
fp.SetFPID(pcbnew.LIB_ID("snowboard", "ANT_IFA_TI_SWRA117D"))
tips = 0
for g in fp.GraphicalItems():
    if g.GetLayer() == pcbnew.F_Cu and g.GetClass() == "PCB_SHAPE":
        ps = pcbnew.SHAPE_POLY_SET(g.GetPolyShape()); o = ps.Outline(0)
        for i in range(o.PointCount()):
            p = o.CPoint(i)
            if p.y == pcbnew.FromMM(-0.71):      # the two corners of the free end
                o.SetPoint(i, pcbnew.VECTOR2I(p.x, p.y - pcbnew.FromMM(TRIM))); tips += 1
        g.SetPolyShape(ps)
assert tips == 2, "free end of the antenna not found: stock footprint changed"
# bbox of the radiating copper only (exclude feed pad 1 / ground pad 2 region? keep all copper: whole antenna is keepout-for-others)
bb = fp.GetBoundingBox(False)
m = pcbnew.FromMM(MARGIN)
x0, y0, x1, y1 = bb.GetLeft() - m, bb.GetTop() - m, bb.GetRight() + m, pcbnew.FromMM(-0.25)
z = pcbnew.ZONE(fp)
z.SetIsRuleArea(True)
z.SetZoneName("ANT_KEEPOUT")
z.SetLayerSet(pcbnew.LSET.AllCuMask())
z.SetDoNotAllowTracks(False)  # feed track from U1 must reach pad 1
z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)  # own pads live inside; other parts blocked by footprints rule
z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowFootprints(True)
o = z.Outline(); o.NewOutline()
for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
    o.Append(x, y)
fp.Add(z)
fp.SetLibDescription("TI SWRA117D 2.4 GHz meandered IFA + ANT_KEEPOUT rule area (snowboard)")
pcbnew.FootprintSave(LIB, fp)
print(f"saved ANT_IFA_TI_SWRA117D, keepout {pcbnew.ToMM(x1-x0):.1f} x {pcbnew.ToMM(y1-y0):.1f} mm")
