"""Throwaway board copy for `kicad-cli pcb render`: kpy pcb/scripts/render_copy.py out.kicad_pcb [board]
KiCad drills tented vias through the art, shows every track gap through the mask and renders exposed copper gold. The copy
has no tracks or vias, one solid copper sheet per side and a HASL stackup with the mockup's mask colour.
Render with --use-board-stackup-colors -D KIPRJMOD=<pcb dir>. Never fab from this file.
"""
import sys
from pathlib import Path
import pcbnew

STACKUP = """(setup
		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Mask" (type "Top Solder Mask") (color "#1F3027FF") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "#1F3027FF") (thickness 0.01))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "HAL SnPb")
			(dielectric_constraints no)
		)"""
out = Path(sys.argv[1])
src = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "snowboard.kicad_pcb").resolve()
assert out.resolve() != src, "refusing to overwrite the board"
b = pcbnew.LoadBoard(str(src))
sheet = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(sheet, True)
sheet.Deflate(pcbnew.FromMM(0.3), pcbnew.CORNER_STRATEGY_ALLOW_ACUTE_CORNERS, pcbnew.FromMM(0.005))
gone = list(b.GetTracks()) + list(b.Zones())   # stay referenced: GC of removed items corrupts SWIG
for i in gone:
    b.Remove(i)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_POLY)
    s.SetPolyShape(sheet); s.SetLayer(layer); s.SetFilled(True); s.SetWidth(0)
    b.Add(s); gone.append(s)
b.Save(str(out))
text = out.read_text()
assert "(stackup" not in text and text.count("\t(setup\n") == 1, "board has its own stackup now: drop STACKUP here"
out.write_text(text.replace("(setup", STACKUP, 1))
