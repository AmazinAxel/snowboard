#!/usr/bin/env python
"""Hand-solder (plain iron, no hot air, no PCBA) variants of the imported chip footprints -> *_HandSolder.kicad_mod.

QFN/SOP exposed pads get a plated hole: solder the ground pad from the bare face with the iron, through the hole.
QFN pins and crystal pads reach further out from under the body so the iron tip can touch them.
Rerun after changing the originals: python pcb/scripts/make_handsolder_fp.py
"""
import re
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "lib" / "snowboard.pretty"

def variant(name, edit, extra=()):
    src = (LIB / f"{name}.kicad_mod").read_text()
    new = f"{name}_HandSolder"
    out = [edit(l) if "(pad " in l else l for l in src.replace(name, new, 1).splitlines()]
    last = max(i for i, l in enumerate(out) if "(pad " in l)
    out[last + 1:last + 1] = extra
    (LIB / f"{new}.kicad_mod").write_text("\n".join(out) + "\n")
    print("wrote", new)

def hole(num, x, y, size, drill):
    return f"\t(pad {num} thru_hole circle (at {x} {y}) (size {size} {size}) (drill {drill}) (layers *.Cu *.Mask) (zone_connect 1) (thermal_bridge_width 0.6))"

def qfn(l):    # pins: 0.7 -> 1.1 long, all of it outward
    l = re.sub(r"\(at (-?)2\.05 ", r"(at \g<1>2.25 ", l)
    l = re.sub(r"\(at (-?\d\.\d+) (-?)2\.05 ", r"(at \1 \g<2>2.25 ", l)
    return l.replace("(size 0.700 0.200)", "(size 1.100 0.200)").replace("(size 0.200 0.700)", "(size 0.200 1.100)")

def crystal(l):  # pads: 0.3 further out sideways
    return re.sub(r"\(at (-?)1\.10 ", r"(at \g<1>1.25 ", l).replace("(size 1.400 1.200)", "(size 1.700 1.200)")

variant("QFN-32_L4.0-W4.0-P0.40-BL-EP2.8", qfn, [hole(33, 0, 0, 2.5, 1.5)])
variant("SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL-EP3.3", lambda l: l, [hole(9, 0, -0.05, 2.25, 1.5)])
variant("CRYSTAL-SMD_4P-L3.2-W2.5-BL", crystal)
