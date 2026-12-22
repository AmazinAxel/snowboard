#!/usr/bin/env kpy
"""Freerouting round trip: board -> Specctra DSN -> freerouting (headless) -> SES -> board.

    kpy pcb/scripts/autoroute.py [--out pcb/snowboard.routed.kicad_pcb] [--passes N]

Writes a NEW board by default (never overwrites the source); review render + DRC, then move it over.
RF/USB/DC-DC/crystal come from route_critical.py as locked tracks: freerouting keeps existing copper.
GND is not routed here: finish_board.py pours it on both layers and stitches.
kicad-cli has no DSN export -> needs pcbnew (run with kpy).
"""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path
import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
from place_keys import mm  # noqa: E402

PCB = Path(__file__).resolve().parents[1]

EDGE = 0.32  # mm copper-free band inside Edge.Cuts (DRC rule 0.3; freerouting only knows net clearance)
# ergogen mm: x0, y0, x1, y1, layers. RF: nothing but the feed near the antenna, solid ground under the feed.
NO_ROUTE = [(72.6, 49.6, 89.7, 59.1, "FB"), (76.4, 45.95, 83.0, 49.6, "FB")]

def router_view(path):
    """Copy of the board for freerouting: GND pads netless (pours connect them), no-route bands and RF area."""
    b = pcbnew.LoadBoard(path)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == "GND":
                p.SetNetCode(0)
    def area(pts, layers):
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True)
        ls = pcbnew.LSET()
        for ch, lay in (("F", pcbnew.F_Cu), ("B", pcbnew.B_Cu)):
            if ch in layers:
                ls.addLayer(lay)
        z.SetLayerSet(ls)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
        z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowFootprints(False)
        o = z.Outline(); o.NewOutline()
        for q in pts:
            o.Append(q)
        b.Add(z)
    for x0, y0, x1, y1, layers in NO_ROUTE:
        area([mm(x0, y0), mm(x1, y0), mm(x1, y1), mm(x0, y1)], layers)
    w = pcbnew.FromMM(EDGE)
    for d in [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]:
        s, e = d.GetStart(), d.GetEnd()
        dx, dy = e.x - s.x, e.y - s.y
        n = (dx * dx + dy * dy) ** 0.5 or 1
        ox, oy = int(-dy / n * w), int(dx / n * w)
        area([pcbnew.VECTOR2I(int(x), int(y)) for x, y in ((s.x + ox, s.y + oy), (e.x + ox, e.y + oy), (e.x - ox, e.y - oy), (s.x - ox, s.y - oy))], "FB")
    return b

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--board", default=str(PCB / "snowboard.kicad_pcb"))
    ap.add_argument("--out", default=str(PCB / "snowboard.routed.kicad_pcb"))
    ap.add_argument("--passes", type=int, default=100)
    a = ap.parse_args()
    if not shutil.which("freerouting"):
        sys.exit("freerouting not on PATH (source dev shell)")
    board = pcbnew.LoadBoard(a.board)
    with tempfile.TemporaryDirectory() as t:
        dsn, ses = Path(t) / "b.dsn", Path(t) / "b.ses"
        tmp = router_view(a.board)
        if not pcbnew.ExportSpecctraDSN(tmp, str(dsn)):
            sys.exit("DSN export failed (closed Edge.Cuts outline? all footprints on board?)")
        cmd = ["freerouting", "-de", str(dsn), "-do", str(ses), "-mp", str(a.passes), "--gui.enabled=false"]
        print("+", " ".join(cmd))
        subprocess.run(cmd, check=True)
        if not ses.exists():
            sys.exit("freerouting produced no SES")
        if not pcbnew.ImportSpecctraSES(board, str(ses)):
            sys.exit("SES import failed")
    pcbnew.SaveBoard(a.out, board)
    print(f"routed -> {a.out}; next: kicad-cli pcb drc --exit-code-violations {a.out}")

if __name__ == "__main__":
    main()
