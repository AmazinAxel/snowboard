#!/usr/bin/env python
"""Snowboard v2 case: one lean open-bottom frame (PCB underside stays visible), battery lid, trackpad overlay. No rounding.

    kpy cad/v2/board_geometry.py      # after any board change
    python cad/v2/case.py             # build, check against every component, export cad/v2/out/
    python cad/v2/case.py --check     # no export

One design; right half = mirror. Coordinates as in components.py. Exit 1 on any interference.
"""
import sys
from pathlib import Path
from build123d import Axis, Color, Compound, Face, Plane, Pos, Wire, chamfer, export_step, export_stl, loft
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import components as C
from components import B, HOLES, OUTLINE, PAD_C, PAD_H, PAD_W, SW, T
from geom import cyl, hexagon, prism

# --- fit -------------------------------------------------------------------------------------------------------------
FIT = 0.4          # gap per side between the case and everything that goes into it; check() enforces it
WALL = 0.8         # 2 lines of a 0.4 nozzle
LEDGE = 1.0        # overlap under the PCB edge, 45 deg underside
NOTCH = 0.5        # around parts that reach into the ledge
# --- heights ---------------------------------------------------------------------------------------------------------
Z_BOT = -2.6       # clears ZIF 2.1, sockets 1.95, USB plug body 2.45, nuts 2.5
Z_RIM = T          # flush with the PCB top
Z_TRAY = -1.8      # battery floor 0.8
Z_LID = C.CELL_Z + C.CELL[2] + FIT   # lid underside, just above the battery clips; lid top stays below the 12.0 caps
LID_T = 1.0
Z_SEAT = 7.7       # trackpad ledge
TAPE = 0.15
OVERLAY = 0.8
GLUE = 0.13        # adhesive the module ships with
Z_COVER = Z_SEAT + TAPE + C.PAD_T + GLUE   # underside of the cover slab, which runs over the walls to their outer faces
Z_LIP = Z_COVER - FIT
# --- bought tenting stand (ezonelb N95 "butterfly", 3 levels 5/25/35 mm), taped inside the trackpad bay ------------------
HINGE = (31.0, 43.0, 5.0)   # x, y, folded (listing: 43 x 31 x 4, lowest level lifts 5)
HINGE_IN = FIT              # folded stand sits this far inside the bottom plane
ROOF = 0.8                  # adhesive face; 32 mm span, print with support in the recess
GRIP = 16.0                 # finger notch in both end walls
# --- hardware per half: M2x4 x3, M2x5 x1 (H1, through the lid foot), M2 nut 4.0 x 1.6 x4 --------------------------------
NUT_AF, HOLE_R, Z_NUT, TAB = 4.4, 1.15, -0.9, 3.1
FOOT_T = 1.0
J4X, J4Y = B["parts"]["J4"]["pads"][0]["at"]

M = "mitre"
notch = box(C.USB_X - 4.62, 46.72, C.USB_X + 4.62, 53.43)
BOARD = unary_union([OUTLINE, notch.buffer(0.01, join_style=M)]).simplify(0.05)


def reflex(poly):
    c = list(poly.exterior.coords)[:-1]
    if not poly.exterior.is_ccw:
        c = c[::-1]
    for i, v in enumerate(c):
        p, q = c[i - 1], c[(i + 1) % len(c)]
        if (v[0] - p[0]) * (q[1] - v[1]) - (v[1] - p[1]) * (q[0] - v[0]) < -1:
            yield v


# square relief where the router leaves a radius in the board's inside corners
CAVITY = unary_union([BOARD.buffer(FIT, join_style=M)] + [box(x - .8, y - .8, x + .8, y + .8) for x, y in reflex(BOARD)])
RING = BOARD.buffer(FIT + WALL, join_style=M)
EDGE_X = 89.7 + FIT     # nothing of the case above the PCB, so it drops straight in; the trackpad overhangs by 10 mm
x0, y0 = PAD_C[0] - PAD_W / 2 - FIT, PAD_C[1] - PAD_H / 2 - FIT
x1, y1 = PAD_C[0] + PAD_W / 2 + FIT, PAD_C[1] + PAD_H / 2 + FIT
BAY = box(EDGE_X, y0 - WALL, x1 + WALL, y1 + WALL)
COVER_X = 79.1     # key side of the cover, 0.6 from the caps
HX, HY = (EDGE_X + WALL, x1), (y0, y1)                   # stand recess = whole bay
Z_ROOF = Z_BOT + HINGE[2] + HINGE_IN
# battery pocket: clips sit loose in it, so the 1.6 end walls take the contact spring's push
BX0, BX1 = C.CELL_C[0] - C.CELL[0] / 2 - FIT, C.CELL_C[0] + C.CELL[0] / 2 + FIT
BY0, BY1 = C.CELL_C[1] - C.CELL[1] / 2 - FIT, C.CELL_C[1] + C.CELL[1] / 2 + FIT
END = 1.6
TRAY = box(BX0 - END, BY0 - WALL, BX1 + END, BY1 + WALL)
TRAY_IN = box(BX0, BY0, BX1, BY1)
LID = box(BX0 - END, BY0 + FIT, BX1 + END, BY1 + 0.5)
TONGUES = [(-9.0, -1.0), (4.0, 12.0)]          # between the clips


def ledge_keepout():
    """Everything that reaches the ledge on either face, both halves, so one frame fits both."""
    g = [C.at_key2(r, C.socket2(h)) for r in SW for h in "LR"]
    g += [C.part2(r) for r in B["parts"] if r not in SW and r not in HOLES and r not in ("J4", "AE1", "J1")]
    ant = C.part2("AE1")
    return unary_union([p.buffer(NOTCH, join_style=M) for p in g]
                       + [box(C.USB_X - 6.65, 44, C.USB_X + 6.65, 53.9), box(ant.bounds[0], ant.bounds[1] - 0.5, 90.2, 59.6)])


def rect(b, z):
    return Pos(0, 0, z) * Face(Wire.make_polygon([(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])], close=True))


def frame():
    # ring: wall + 45 deg ledge, notched
    f = prism(RING, Z_BOT, Z_RIM) - prism(CAVITY, 0, Z_RIM + 1)
    f -= prism(BOARD.buffer(-LEDGE, join_style=M), Z_BOT - 1, 1)
    f = chamfer(f.faces().sort_by(Axis.Z)[0].inner_wires()[0].edges(), LEDGE + FIT - 0.05)
    f -= prism(ledge_keepout().intersection(CAVITY), Z_BOT - 1, 0.01)
    tabs = unary_union([box(x - TAB, y - TAB, x + TAB, y + TAB) for x, y in HOLES.values()]).intersection(RING)
    f += prism(tabs, Z_BOT, 0)
    f -= cyl(J4X, J4Y, 1.05 + 0.4, Z_BOT - 1, 0.01)
    # USB-C: plug body passes the wall; a strap under the shell closes the ring
    f -= prism(box(C.USB_X - 6.65, 53.72, C.USB_X + 6.65, 60), Z_BOT - 1, Z_RIM + 1)
    f += prism(box(-10.5, 50.4, 8.0, 53.35), Z_BOT, -1.3) + prism(box(-10.5, 53.3, C.USB_X - 6.65, 54), Z_BOT, -1.3)
    f += prism(box(C.USB_X + 6.65, 53.3, 8.0, 54), Z_BOT, -1.3)
    # battery tray
    f += prism(TRAY, Z_BOT, Z_LID + LID_T) - prism(CAVITY, Z_BOT - 1, 20)
    f -= prism(TRAY_IN, Z_TRAY, 20)
    f -= prism(box(BX0 - END - 1, BY0, 30, -5), Z_LID, 20)
    f -= prism(box(12.7, -9.8, 16.9, -8.5), 2.25, 20)                 # wires to J4
    for cx in (-9.0, 13.0):                                            # polarity marks in the pocket floor: + left, - right
        f -= prism(box(cx - 2.5, BY0 + 5.8, cx + 2.5, BY0 + 6.8), Z_TRAY - 0.3, Z_TRAY + 1)
    f -= prism(box(-9.5, BY0 + 3.8, -8.5, BY0 + 8.8), Z_TRAY - 0.3, Z_TRAY + 1)
    f -= prism(box(8.5, -9.8, 13.0, -8.5), 1.2, 20)                    # lid foot
    for a, b in TONGUES:
        f -= prism(box(a - FIT, BY0 - WALL - 1, b + FIT, BY0 + 0.1), Z_LID - 1.1, Z_LID + 0.4)
    # trackpad bay: walls + 45 deg ledge; roof halfway up, tenting stand under it
    top = Z_ROOF + ROOF
    inner = (80, y0 + 2, x1 - 2, y1 - 2)
    bay = prism(BAY, Z_BOT, Z_LIP)
    bay -= prism(box(80, y0, x1, y1), Z_SEAT, 20)
    bay -= prism(box(*inner), top, 20)
    bay -= prism(box(80, y0, x1, y1), top, Z_SEAT - 2.4)
    bay -= loft([rect((80, y0, x1, y1), Z_SEAT - 2.4), rect(inner, Z_SEAT - 0.4)])
    bay -= prism(box(HX[0], HY[0], HX[1], HY[1]), Z_BOT - 1, Z_ROOF)
    xc = (HX[0] + HX[1]) / 2
    bay -= prism(box(xc - GRIP / 2, y0 - 5, xc + GRIP / 2, y1 + 5), Z_BOT - 1, Z_ROOF - 1.5)
    f += bay
    # FFC: right half comes from under the PCB, left half over it
    y = B["parts"]["J3"]["at"][1]
    f -= prism(box(88, y - 4.7, 91.3, y + 4.7), Z_BOT + 0.8, Z_SEAT - 3)
    for n, p in HOLES.items():
        f -= nut_hole(*p, 22.4 if n == "H1" else 0)
    return f


def nut_hole(x, y, turn):
    """Nut trap from below (flat towards J4 on H1); two bridging steps so the hole prints without support."""
    h = NUT_AF / 2
    s = Pos(x, y, 0) * hexagon(0, 0, NUT_AF, Z_BOT - 1, Z_NUT).rotate(Axis.Z, 30 + turn) + cyl(x, y, HOLE_R, Z_BOT, 1)
    s += prism(box(x - HOLE_R, y - h + .3, x + HOLE_R, y + h - .3), Z_NUT, Z_NUT + 0.2)
    return s + prism(box(x - HOLE_R, y - HOLE_R, x + HOLE_R, y + HOLE_R), Z_NUT, Z_NUT + 0.4)


def lid():
    l = prism(LID, Z_LID, Z_LID + LID_T)
    for a, b in TONGUES:
        l += prism(box(a, BY0 - 0.7, b, BY0 + 0.9), Z_LID - 0.7, Z_LID)
    # foot under the H1 screw: that screw holds PCB and lid
    x, y = HOLES["H1"]
    l += prism(box(9.0, -9.2, 12.5, -8.0), Z_LID, Z_LID + LID_T) + prism(box(9.0, -9.0, 12.5, -8.0), T, Z_LID)
    l += prism(box(9.0, -8.2, 12.5, -3.5), T, T + FOOT_T)
    return l - cyl(x, y, HOLE_R, 0, 4)


def overlay():
    """Square cover: slab flush with the outer walls, plus skirts that close the bay above the PCB (key side + both ends)."""
    a, b, c, d = COVER_X, y0 - WALL, x1 + WALL, y1 + WALL
    e = EDGE_X - FIT
    o = prism(box(a, b, c, d), Z_COVER, Z_COVER + OVERLAY)
    o += prism(unary_union([box(a, b, a + WALL, y1), box(a, b, e, y0)]), T + FIT, Z_COVER)
    return o + prism(box(a, y1, e, d), T + C.HEIGHT["U1"] + FIT + 0.05, Z_COVER)      # over the MCU's upper edge


def hardware():
    out = {}
    for n, p in HOLES.items():
        lift = FOOT_T if n == "H1" else 0
        nut = Pos(*p, 0) * hexagon(0, 0, 4.0, Z_NUT - 1.6, Z_NUT).rotate(Axis.Z, 30 + (22.4 if n == "H1" else 0))
        out["screw_" + n] = C.screw(*p, T + lift, 4 + lift) + nut
    x, y = (HX[0] + HX[1]) / 2, (HY[0] + HY[1]) / 2
    out["hinge"] = prism(box(x - HINGE[0] / 2, y - HINGE[1] / 2, x + HINGE[0] / 2, y + HINGE[1] / 2), Z_ROOF - HINGE[2], Z_ROOF)
    return out


# --- checks ------------------------------------------------------------------------------------------------------------
TOUCH = {("frame", "pcb"), ("frame", "lid"), ("frame", "cell"), ("frame", "hinge"), ("lid", "pcb"),
         ("frame", "trackpad"), ("overlay", "trackpad")}        # resting or bonded faces; checked sideways below


def bbox_gap(a, b):
    p, q = a.bounding_box(), b.bounding_box()
    return max(max(getattr(p.min, k) - getattr(q.max, k), getattr(q.min, k) - getattr(p.max, k)) for k in "XYZ")


def volume(a, b):
    r = a & b
    if r is None:
        return 0.0
    return sum(s.volume for s in r.solids()) if hasattr(r, "solids") else sum(s.volume for x in r for s in x.solids())


def check(case):
    bad = 0
    for half in "LR":
        comp = C.parts(half) | hardware()
        comp["trackpad"], comp["ffc"] = C.trackpad(Z_SEAT + TAPE), C.ffc(half)
        near = []
        names = list(case)
        pairs = [(a, case[a], b, comp[b]) for a in names for b in comp]
        pairs += [(a, case[a], b, case[b]) for i, a in enumerate(names) for b in names[i + 1:]]
        extra = [k for k in comp if k.startswith("screw") or k in ("hinge", "trackpad", "cell", "usb_plug", "ffc") or k.endswith("_cap")]
        pairs += [(a, comp[a], b, comp[b]) for a in extra for b in comp if a != b
                  and not (a.startswith("screw") and b == "pcb") and not (a.endswith("_cap") and b == a[:-4])
                  and not (b.endswith("_cap") and a == b[:-4]) and not (b in extra and b < a)]
        for an, a, bn, b in pairs:
            g = bbox_gap(a, b)
            if g > 1.0:
                continue
            v = volume(a, b)
            if v > 1e-4:
                bad += 1
                print(f"FAIL {half} {an} x {bn}: {v:.3f} mm3 overlap")
            elif an in names and (an, bn) not in TOUCH and not bn.startswith("screw"):
                d = a.distance_to(b)
                near.append((round(d, 2), an, bn))
                if d < FIT - 1e-3:
                    bad += 1
                    print(f"FAIL {half} {an} - {bn}: gap {d:.2f} < {FIT}")
        # parts that rest on the case: must still slide FIT in every direction
        for n in ("pcb", "trackpad", "cell", "hinge", "lid"):
            m = Pos(0, 0, -0.01 if n == "hinge" else 0.01) * (comp | case)[n]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k = FIT - 0.01
                if volume(case["frame"], Pos(dx * k, dy * k, 0) * m) > 1e-4:
                    bad += 1
                    print(f"FAIL {half} {n}: less than {FIT} beside it ({dx}, {dy})")
        # assembly path: loaded PCB lowered straight into the frame
        loaded = [k for k in comp if not k.startswith(("screw", "wire", "cell", "usb_plug", "trackpad", "ffc", "hinge"))]
        for dz in (0.5, 1, 2, 3, 4, 6, 8):
            for k in loaded:
                m = Pos(0, 0, dz) * comp[k]
                if bbox_gap(case["frame"], m) < 0 and volume(case["frame"], m) > 1e-4:
                    bad += 1
                    print(f"FAIL {half} insertion +{dz} mm: {k} hits frame")
        print(f"{half}: {len(pairs)} pairs; tightest gaps:", *(f"\n   {d:.2f} {a} - {b}" for d, a, b in sorted(near)[:14]))
    for n, s in case.items():
        k = len(s.solids())
        ok = s.is_valid and (k == 1)
        bad += not ok
        bb = s.bounding_box().size
        print(f"{'ok  ' if ok else 'FAIL'} {n}: {k} solid(s), {bb.X:.1f} x {bb.Y:.1f} x {bb.Z:.1f} mm, {s.volume / 1000:.2f} cm3")
    low = min(s.bounding_box().min.Z for h in "LR" for s in (C.parts(h) | hardware()).values())
    if low < Z_BOT - 1e-6:
        bad += 1
        print(f"FAIL something hangs below the frame: {low:.2f}")
    keep = ledge_keepout()
    land = CAVITY.exterior.buffer(0.01).difference(keep.buffer(0.02)).area / CAVITY.exterior.buffer(0.01).area
    shade = frame_shadow(case["frame"])
    print(f"PCB edge on ledge: {100 * land:.0f}%, underside visible: {100 * (1 - shade / OUTLINE.area):.0f}%")
    print(f"plastic per half: {sum(s.volume for s in case.values()) / 1000:.1f} cm3")
    print(f"\n{bad} FAIL")
    return bad


def frame_shadow(f):
    """Area of the PCB hidden from below, sampled just under its lower face."""
    s = f & prism(OUTLINE, -0.02, -0.01)
    return sum(x.volume for x in s.solids()) / 0.01


def colour(k):
    if k in ("frame", "lid"): return (.20, .24, .33)
    if k == "overlay": return (.06, .06, .07)
    if k == "hinge": return (.95, .45, .05)
    if k == "pcb": return (.1, .4, .2)
    if k.endswith("_cap"): return (.85, .85, .82)
    if k.endswith("_socket"): return (.15, .15, .15)
    if k.startswith("SW"): return (.7, .3, .3)
    if k == "cell": return (.75, .75, .3)
    if k.startswith(("screw", "J", "hinge")): return (.75, .75, .78)
    return (.35, .3, .25)


def assembly(case, half):
    """Everything placed, for viewing only. Caps drawn 4 mm tall at rest."""
    comp = C.parts(half) | hardware()
    comp["trackpad"], comp["ffc"] = C.trackpad(Z_SEAT + TAPE), C.ffc(half)
    kids = []
    for k, s in (case | comp).items():
        if k == "usb_plug":
            continue
        if k.endswith("_cap"):
            s = s & prism(box(-50, -80, 150, 100), 7.0, 11.0)
        s = Compound(s.solids())
        s.color, s.label = Color(*colour(k)), k
        kids.append(s)
    a = Compound(label=f"assembly_{half}", children=kids)
    return a if half == "L" else a.mirror(Plane.YZ)


def main():
    case = {"frame": frame(), "lid": lid(), "overlay": overlay()}
    bad = check(case)
    if "--check" not in sys.argv:
        out = Path(__file__).parent / "out"
        out.mkdir(exist_ok=True)
        for half in ("left", "right"):
            for n, s in case.items():
                p = s if half == "left" else s.mirror(Plane.YZ)
                name = f"{n}_{half}"
                export_step(p, str(out / f"{name}.step"))
                export_stl(p, str(out / f"{name}.stl"), tolerance=0.02, angular_tolerance=0.2)
            export_step(assembly(case, half[0].upper()), str(out / f"assembly_{half}.step"))
        print("exported to", out)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
