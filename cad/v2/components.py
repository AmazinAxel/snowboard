"""Conservative solids of everything that sits in the case, from board.json + datasheets.

Frame of reference: LEFT half from above, z = 0 at the PCB's lower face. The right half is the same PCB flipped; mirrored
back into this frame its parts face hangs DOWN, so half="R" only moves parts/sockets to the other face.
Sources: Kailh CPG135001D01 / CPG135001S30, HCTL MM2.4 USB-C, XUNPU FPC-05FB, Azoteq TPS43 v1.06, tabbed 10440 LiFePO4, docs/power.md.
"""
import json
from pathlib import Path
from build123d import Axis, Compound, Pos, Rot
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from geom import cyl, hexagon, prism

B = json.loads((Path(__file__).parent / "board.json").read_text())
T = B["thickness"]
OUTLINE = Polygon(B["outline"]).simplify(0.05)
SW = {r: p for r, p in B["parts"].items() if r.startswith("SW")}
HOLES = {r: tuple(p["at"]) for r, p in B["parts"].items() if r[0] == "H"}

SOCKET_H = 1.95                 # 1.85 +- 0.1 contacts
# max height above the parts face (package max + solder)
HEIGHT = {"U1": 0.95, "U2": 1.8, "U3": 1.45, "U4": 1.45, "U5": 1.25, "U6": 1.45, "Q1": 1.25, "Q2": 1.45, "Q3": 1.25, "Q4": 1.45, "R13": 0.95, "F1": 1.4, "Y1": 0.9, "L1": 1.4, "J3": 2.1, "C": 1.0, "R": 0.65}
USB_X, USB_FRONT = B["parts"]["J1"]["at"][0], 53.31    # shell mouth, 2.10 in front of the front tabs
# LiFePO4 10440 with factory-welded solder tabs (10.5 x 44.5 max body), no clips: wires solder to the tabs, never to the can.
# Tabs fold flat over the end caps (~0.3) + solder joint and wire exit (~0.7) per end -> 46.5 overall; width keeps 11.8 for the
# wire running beside the cell + tape; height 11.1 kept (lid/snap stack unchanged). Measure real cells before printing.
# The bay runs along the outer edge (pinky side), so the cell lies front to back: CELL = x, y, z. Front end fixed at y -7.9.
CELL = (11.8, 46.5, 11.1)
CELL_D, TAB_L = 10.5, 1.0
FUSE_D, FUSE_L = 3.2, 7.6      # F2, Littelfuse 251 (2.8 x 7.1 max) in the + wire, with heat-shrink
CELL_C, CELL_Z = (-17.6, -7.9 + 46.5 / 2), -1.8
JOINT = 1.5                     # solder + wire above/below the board at J4; trim to this, the pinky caps come down to 1.9
PAD_W, PAD_H, PAD_T = 40.3, 43.3, 1.0   # TPS43 turned 90 deg, +-0.2
PAD_C, PAD_R = (107.0, 3.0), -23.0      # center, rotation: square to the inner thumb key SW18, in line with the hand (docs/ideas.md)
CAP = (17.0, 16.5)              # ergogen capx, capy
CAP_Z = (3.5, 12.0)             # full sweep: skirt at bottom-out .. top at rest


def at_key(ref, shape):
    p = SW[ref]
    return Pos(*p["at"], 0) * Rot(0, 0, p["rot"]) * shape


def at_key2(ref, poly):
    p = SW[ref]
    return translate(rotate(poly, p["rot"], origin=(0, 0)), *p["at"])


def on_pad(poly):
    """Plan polygon from the trackpad's own frame (u along PAD_W, v along PAD_H) to the board's."""
    return translate(rotate(poly, PAD_R, origin=(0, 0)), *PAD_C)


def socket2(half):
    """Socket + solder footprint. F pads (right half): holes (0, 5.9) and (-5, 3.8); B pads mirrored."""
    s = 1 if half == "R" else -1
    body = unary_union([box(-7.4, 1.45, -2.6, 6.1), box(-2.9, 3.6, 2.3, 8.3)])
    arms = unary_union([box(-9.575, 2.45, -6.9, 5.05), box(1.9, 4.65, 4.575, 7.25)])
    g = unary_union([body, arms])
    return g if s == 1 else Polygon([(-x, y) for x, y in g.exterior.coords])


def part2(ref):
    p = B["parts"][ref]
    return unary_union([Polygon(q["poly"]) for q in p["pads"]] + [Polygon(c) for c in p["courtyard"]]).envelope


def switch(half):
    s = 1 if half == "R" else -1
    b = prism(box(-6.9, -7.25, 6.9, 7.25), T, T + 2.2) + prism(box(-7.5, -7.5, 7.5, 7.5), T + 2.2, T + 3.0)
    b += prism(box(-6.9, -6.9, 6.9, 6.9), T + 3.0, T + 5.0) + prism(box(-5.2, -3.3, 5.2, 3.3), T + 5.0, T + 8.0)
    b += cyl(0, 0, 1.6, T - 2.65, T) + cyl(-5.5, 0, 0.9, T - 2.65, T) + cyl(5.5, 0, 0.9, T - 2.65, T)
    return b + cyl(0, 5.9, 0.6, T - 3.0, T) + cyl(-5 * s, 3.8, 0.6, T - 3.0, T)


def screw(x, y, seat, length):
    """M2 pan head + nut."""
    return cyl(x, y, 2.0, seat, seat + 1.6) + cyl(x, y, 1.0, seat - length, seat)


def parts(half):
    """name -> solid, for one half."""
    up = half == "L"
    face = (lambda h: (T, T + h)) if up else (lambda h: (-h, 0))
    out = {"pcb": prism(OUTLINE, 0, T)}
    holes = [(p["at"], p["drill"]) for f in B["parts"].values() for p in f["pads"] if p["drill"] > 1.5]
    out["pcb"] -= [cyl(*a, d / 2, -1, T + 1) for a, d in holes]
    for r in B["parts"]:
        if r in HOLES or r in ("AE1", "J1", "J2", "J4", "C7") or r in SW or r.startswith("TP"):
            continue
        out[r] = prism(part2(r), *face(HEIGHT.get(r, HEIGHT.get(r[0]))))
    sw, so = switch(half), socket2(half)
    for r in SW:
        out[r] = at_key(r, sw)
        out[r + "_socket"] = prism(at_key2(r, so), -SOCKET_H, 0) 
        out[r + "_cap"] = prism(at_key2(r, box(-CAP[0] / 2, -CAP[1] / 2, CAP[0] / 2, CAP[1] / 2)), *CAP_Z)
    # USB-C shell: sinks 2.40 below the parts face, 3.16 tall; tabs + solder through the board
    z0, z1 = (T - 2.4, T + 0.76) if up else (-0.76, 2.4)
    out["J1"] = prism(box(USB_X - 4.47, USB_FRONT - 6.5, USB_X + 4.47, USB_FRONT), z0, z1)
    tabs = unary_union([Polygon(q["poly"]) for q in B["parts"]["J1"]["pads"] if q["num"] == "0"])
    pins = unary_union([Polygon(q["poly"]) for q in B["parts"]["J1"]["pads"] if q["num"] != "0"]).envelope
    out["J1_tabs"] = prism(tabs, -0.9, 0) + prism(tabs, T, T + 0.9)
    out["J1_pins"] = prism(pins, *face(0.6))
    out["usb_plug"] = prism(box(USB_X - 6.175, USB_FRONT + 0.45, USB_X + 6.175, USB_FRONT + 25), T / 2 - 3.25, T / 2 + 3.25)
    # battery joints on both faces, wires flat on the PCB and straight out through the slot into the bay
    for i, q in enumerate(B["parts"]["J4"]["pads"]):
        x, y = q["at"]
        out[f"J4_{i}"] = cyl(x, y, 1.05, -JOINT, 0) + cyl(x, y, 1.05, T, T + JOINT)
        out[f"wire_{i}"] = prism(LineString([(x, y), (-11.6, y)]).buffer(0.75, cap_style="flat"), T + 0.05, T + 1.55)
    cx, cy = CELL_C
    y0, y1 = cy - CELL[1] / 2, cy + CELL[1] / 2
    # body on the pocket floor; tab + solder joint as a block at each end
    out["cell"] = Pos(cx, y0 + TAB_L, CELL_Z + CELL_D / 2) * Rot(-90, 0, 0) * cyl(0, 0, CELL_D / 2, 0, CELL[1] - 2 * TAB_L)
    for a in (y0, y1 - TAB_L):
        out["cell"] += prism(box(cx - 4.0, a, cx + 4.0, a + TAB_L), CELL_Z, CELL_Z + CELL_D)
    return out


def trackpad(seat):
    """Module on its 0.15 tape at z = seat; parts under it stay >= 5 mm off the edge, 0.9 tall. Overlay not included."""
    m = prism(on_pad(box(-PAD_W / 2, -PAD_H / 2, PAD_W / 2, PAD_H / 2)), seat, seat + PAD_T, r_out=3.5)
    return m + prism(on_pad(box(-14.9, -13.8, 14.9, 13.8)), seat - 0.9, seat)


def ffc(half):
    """3.5 mm FFC from the ZIF mouth into the bay and up through the deck window."""
    z = T + 1.0 if half == "L" else -1.0
    y = B["parts"]["J3"]["at"][1]
    return prism(box(88.9, y - 1.75, 90.55, y + 1.75), z - 0.15, z + 0.15) + prism(box(90.25, y - 1.75, 90.55, y + 1.75), z, 6.7)
