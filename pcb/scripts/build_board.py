#!/usr/bin/env kpy
"""Schematic -> pcb/snowboard.kicad_pcb without the GUI (kicad-cli has no "update PCB from schematic").

    kpy pcb/scripts/build_board.py           # create board if missing; else sync: add missing footprints, (re)assign nets
    kpy pcb/scripts/build_board.py --refresh # also reload all footprints from libraries (after editing a .kicad_mod)
    kpy pcb/scripts/build_board.py --prune   # also delete footprints whose symbol is gone from the schematic
    kpy pcb/scripts/build_board.py --force   # recreate from scratch (DESTROYS placement/routing)

Existing footprints are never moved (footprint swaps/refresh keep position, rotation, side); new ones land in a staging row below the board.
Fields LCSC/Populate copied onto footprints (KiKit JLC fab reads LCSC).
"""
import os, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew

PCB = Path(__file__).resolve().parents[1]
SCH, BRD = PCB / "snowboard.kicad_sch", PCB / "snowboard.kicad_pcb"
LIBS = {"snowboard": str(PCB / "lib" / "snowboard.pretty")}

def stock_fp_dir():
    d = os.environ.get("KICAD10_FOOTPRINT_DIR") or os.environ.get("KICAD_FOOTPRINT_DIR")
    if d and Path(d).exists():
        return Path(d)
    import glob
    hits = sorted(glob.glob("/nix/store/*-kicad-footprints-*/share/kicad/footprints"))
    if not hits:
        sys.exit("stock footprints not found; set KICAD_FOOTPRINT_DIR")
    return Path(hits[-1])

def lib_path(lib):
    return LIBS.get(lib) or str(stock_fp_dir() / f"{lib}.pretty")

def netlist():
    with tempfile.TemporaryDirectory() as t:
        out = Path(t) / "n.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, SCH],
                       check=True, capture_output=True)
        root = ET.parse(out).getroot()
    comps = {}
    for c in root.iter("comp"):
        fields = {f.get("name"): (f.text or "") for f in c.iter("field")}
        fields["_no_bom"] = any(p.get("name") == "exclude_from_bom" for p in c.iter("property"))
        fields["_tstamp"] = (c.findtext("tstamps") or "").split()[0] if c.findtext("tstamps") else ""
        comps[c.get("ref")] = (c.findtext("footprint") or "", c.findtext("value") or "", fields)
    pins = {}  # (ref, pad) -> net
    for n in root.iter("net"):
        for node in n.iter("node"):
            pins[(node.get("ref"), node.get("pin"))] = n.get("name")
    return comps, pins

def main():
    force = "--force" in sys.argv
    refresh = "--refresh" in sys.argv  # reload every footprint from its library (keeps position/rotation/side)
    comps, pins = netlist()
    if BRD.exists() and not force:
        board = pcbnew.LoadBoard(str(BRD))
    else:
        board = pcbnew.CreateEmptyBoard()
    nets = {}
    def net(name):
        if name not in nets:
            ni = board.FindNet(name)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(board, name)
                board.Add(ni)
            nets[name] = ni
        return nets[name]

    have = {fp.GetReference(): fp for fp in board.GetFootprints()}
    stage_x = 0
    for ref, (fpid, value, fields) in sorted(comps.items()):
        if not fpid:
            print(f"skip {ref}: no footprint (place by hand, e.g. antenna)")
            continue
        fp = have.get(ref)
        lib, name = fpid.split(":", 1)
        old = fp
        if old is not None and not refresh and f"{old.GetFPID().GetLibNickname()}:{old.GetFPID().GetLibItemName()}" == fpid:
            pass
        else:
            fp = pcbnew.FootprintLoad(lib_path(lib), name)
            if fp is None:
                sys.exit(f"{ref}: footprint {fpid} not found")
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
            fp.SetReference(ref)
            if old is None:
                fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(stage_x), pcbnew.FromMM(200)))
                stage_x += 10
                print(f"add {ref} {fpid}")
            else:  # library refresh / footprint swap: keep placement + side
                if old.IsFlipped():
                    fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
                fp.SetPosition(old.GetPosition())
                fp.SetOrientation(old.GetOrientation())
                fp.SetLocked(old.IsLocked())
                board.Remove(old)
                print(f"{'refresh' if refresh else 'swap'} {ref} {fpid}")
            board.Add(fp)
        fp.SetValue(value)
        if fields["_no_bom"]:
            fp.SetExcludedFromBOM(True)
        if fields.get("_tstamp"):  # symbol link (sheet path) for schematic parity / cross-probe
            fp.SetPath(pcbnew.KIID_PATH(f"/{fields['_tstamp']}"))
        for k in ("LCSC", "Populate"):
            if fields.get(k):
                fp.SetField(k, fields[k])
                fp.GetField(k).SetVisible(False)
        for pad in fp.Pads():
            n = pins.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(net(n))
    extra = set(have) - set(comps)
    if extra and "--prune" in sys.argv:
        for ref in sorted(extra):
            board.Remove(have[ref])
        print(f"pruned {sorted(extra)}")
    elif extra:
        print(f"WARN on board, not in schematic: {sorted(extra)}")
    board.BuildConnectivity()
    pcbnew.SaveBoard(str(BRD), board)
    # copy project design rules (kicad_pro is shared by name) -> nothing to do
    print(f"saved {BRD.relative_to(PCB.parent)}")

if __name__ == "__main__":
    main()
