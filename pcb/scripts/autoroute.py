#!/usr/bin/env kpy
"""Freerouting round trip: board -> Specctra DSN -> freerouting (headless) -> SES -> board.

    kpy pcb/scripts/autoroute.py [--out pcb/snowboard.routed.kicad_pcb] [--passes N] [--ignore GND,BAT]

Writes a NEW board by default (never overwrites the source); review render + DRC, then move it over.
Route RF/USB/DC-DC/crystal by hand first and lock those tracks: freerouting keeps existing copper.
kicad-cli has no DSN export -> needs pcbnew (run with kpy).
"""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path
import pcbnew

PCB = Path(__file__).resolve().parents[1]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--board", default=str(PCB / "snowboard.kicad_pcb"))
    ap.add_argument("--out", default=str(PCB / "snowboard.routed.kicad_pcb"))
    ap.add_argument("--passes", type=int, default=100)
    ap.add_argument("--ignore", default="GND", help="net classes/nets left for pours, comma list")
    a = ap.parse_args()
    if not shutil.which("freerouting"):
        sys.exit("freerouting not on PATH (source dev shell)")
    board = pcbnew.LoadBoard(a.board)
    with tempfile.TemporaryDirectory() as t:
        dsn, ses = Path(t) / "b.dsn", Path(t) / "b.ses"
        if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
            sys.exit("DSN export failed (closed Edge.Cuts outline? all footprints on board?)")
        cmd = ["freerouting", "-de", str(dsn), "-do", str(ses), "-mp", str(a.passes),
               "--gui.enabled=false"]
        if a.ignore:
            cmd.append(f"--router.autorouter.ignore_net_classes={a.ignore}")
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
