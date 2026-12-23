#!/usr/bin/env python
"""Snowboard v2 case: one lean open-bottom frame (PCB underside stays visible), battery lid, trackpad overlay. No rounding.
No screws, no tape: everything snaps together (see SNAPS).

    kpy cad/v2/board_geometry.py      # after any board change
    python cad/v2/case.py             # build, check against every component, export cad/v2/out/
    python cad/v2/case.py --check     # no export

One design; right half = mirror. Coordinates as in components.py. Exit 1 on any interference.
"""
import math
import sys
from pathlib import Path
from build123d import Axis, Color, Compound, Face, Plane, Pos, Rot, Wire, chamfer, export_step, export_stl, extrude, loft
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
import components as C
from components import B, HOLES, OUTLINE, PAD_C, PAD_H, PAD_W, SW, T
from geom import prism

# --- fit -------------------------------------------------------------------------------------------------------------
FIT = 0.4          # gap per side between the case and everything that goes into it; check() enforces it
WALL = 0.8         # 2 lines of a 0.4 nozzle
LEDGE = 1.0        # overlap under the PCB edge, 45 deg underside
NOTCH = 0.5        # around parts that reach into the ledge
# --- heights ---------------------------------------------------------------------------------------------------------
Z_BOT = -2.6       # clears ZIF 2.1, sockets 1.95, USB plug body 2.45
Z_RIM = T          # flush with the PCB top
Z_TRAY = -1.8      # battery floor 0.8
Z_LID = C.CELL_Z + C.CELL[2] + FIT   # lid underside, just above the battery clips; lid top stays below the 12.0 caps
LID_T = 0.8
Z_SEAT = 7.7       # trackpad ledge
SEAT_W = 1.2       # trackpad ledge width
OVERLAY = 0.6
GLUE = 0.13        # adhesive the module ships with
Z_COVER = Z_SEAT + C.PAD_T + GLUE   # underside of the cover slab, which runs over the walls to their outer faces
Z_LIP = Z_COVER - FIT
# --- bought tenting stand (ezonelb N95 "butterfly", 3 levels 5/25/35 mm), taped inside the trackpad bay ------------------
HINGE = (31.0, 43.0, 5.0)   # x, y, folded (listing: 43 x 31 x 4, lowest level lifts 5)
HINGE_IN = FIT              # folded stand sits this far inside the bottom plane
ROOF = 0.8                  # adhesive face, 4 windows to save plastic; print with support in the recess
RIM, RIB = 5.0, 4.0         # solid border and cross of the roof
GRIP = 14.0                 # finger notch in both end walls
# --- SNAPS -----------------------------------------------------------------------------------------------------------
PLAY = 0.15        # vertical play at every catch
HOOK = 0.8         # overlap over the PCB with the board centered; FIT less in the worst case
HOOK_H = 1.35      # catch top above the PCB; stays FIT under a bottomed-out cap skirt
# springs: a stretch of ring wall without ledge, clamped at both ends, bends outward. (edge start, edge end, center, length, catch)
SPRINGS = [((29.3, -24.2), (67.26, -24.2), 19.0, 24.0, 8.0), ((-10.1, -8.3), (29.3, -8.3), 27.1, 22.0, 8.0),
           ((67.26, -24.2), (83.23, -30.98), 8.6, 15.0, 6.0), ((89.7, 59.1), (24.9, 59.1), 29.7, 20.0, 8.0),
           ((89.7, 59.1), (24.9, 59.1), 53.7, 20.0, 8.0)]
FIXED = [((-10.1, 53.43), (-10.1, -8.3), 53.43 - y, 0, w) for y, w in ((-3.0, 6.0), (33.0, 8.0), (48.0, 5.0))]   # board tilts in under these
CATCH = 0.6        # engagement of the lid and cover snaps
LIPS = [(3.5, 7.0), (19.5, 24.5)]     # y, lid lips on the PCB side of the shared wall, clear of the metal clips, wires and J4
Z_LIPHOOK = (6.6, 7.9)
J4 = [q["at"] for q in B["parts"]["J4"]["pads"]]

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
# battery bay: only as long as the pocket, flush with the frame's front, sharing the PCB ring's outer wall.
# Clips sit loose in the pocket: end walls take the contact spring's push, the lid keeps them down.
BX0, BX1 = C.CELL_C[0] - C.CELL[0] / 2 - FIT, C.CELL_C[0] + C.CELL[0] / 2 + FIT
BY0, BY1 = C.CELL_C[1] - C.CELL[1] / 2 - FIT, C.CELL_C[1] + C.CELL[1] / 2 + FIT
END, END_R = 1.6, 1.2       # front, rear end wall
SIDE = [y for x, y in BOARD.exterior.coords if x < BOARD.bounds[0] + 0.05]      # the board's outer edge
TRAY = box(BX0 - WALL, min(SIDE) - FIT - WALL, BX1 + WALL, BY1 + END_R)
TRAY_IN = box(BX0, BY0, BX1, BY1)
assert abs(BX1 + WALL - CAVITY.bounds[0]) < 1e-6 and abs(BY0 - END - TRAY.bounds[1]) < 1e-6, "battery bay not flush with the ring"
LID = box(BX0 + FIT, TRAY.bounds[1], BX1 + WALL, TRAY.bounds[3])     # the outer wall runs up beside it and holds the tongues
TONGUES = [(5.0, 13.0), (21.0, 29.0)]          # y, into the outer wall between the clips
SLOT = (min(y for _, y in J4) - 1.15, max(y for _, y in J4) + 1.15)   # y, wires through the shared wall
TX, TY = (HX[0] + 4.3), (y0 + y1) / 2
# cover tongues hang in windows of the bay walls, flush with them: (point on the wall's inner face, outward normal, width)
COVER_TONGUES = [((TX, y0), (0, -1), 7.0), ((TX, y1), (0, 1), 7.0), ((x1, TY), (1, 0), 9.0)]
Z_TONGUE = 1.2


def ledge_keepout():
    """Everything that reaches the ledge on either face, both halves, so one frame fits both."""
    g = [C.at_key2(r, C.socket2(h)) for r in SW for h in "LR"]
    g += [C.part2(r) for r in B["parts"] if r not in SW and r not in HOLES and r not in ("J4", "AE1", "J1")]
    ant = C.part2("AE1")
    return unary_union([p.buffer(NOTCH, join_style=M) for p in g]
                       + [box(C.USB_X - 6.65, 44, C.USB_X + 6.65, 53.9), box(ant.bounds[0], ant.bounds[1] - 0.5, 90.2, 59.6)])


def rect(b, z):
    return Pos(0, 0, z) * Face(Wire.make_polygon([(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])], close=True))


def edge_box(at, n, w, u0, u1):
    """Plan rectangle on a wall: w wide, from u0 to u1 along the normal n."""
    t = (-n[1], n[0])
    return Polygon([(at[0] + n[0] * u + t[0] * k, at[1] + n[1] * u + t[1] * k)
                    for u, k in ((u0, -w / 2), (u1, -w / 2), (u1, w / 2), (u0, w / 2))])


def profile(at, n, w, pts):
    """Extrude (u, z) points, u along n, over w centered on at."""
    t = (-n[1], n[0])
    a = (at[0] - t[0] * w / 2, at[1] - t[1] * w / 2)
    face = Face(Wire.make_polygon([(a[0] + n[0] * u, a[1] + n[1] * u, z) for u, z in pts], close=True))
    return extrude(face, w, dir=(t[0], t[1], 0))


def on_wall(a, b, pos):
    """Point on the ring's inner face beside board edge a-b, and the inward normal (board on the left or right, tested)."""
    k = math.dist(a, b)
    t = ((b[0] - a[0]) / k, (b[1] - a[1]) / k)
    n = (-t[1], t[0])
    p = (a[0] + t[0] * pos, a[1] + t[1] * pos)
    if not BOARD.contains(Point(p[0] + n[0], p[1] + n[1])):
        n = (-n[0], -n[1])
    return (p[0] - n[0] * FIT, p[1] - n[1] * FIT), n


def catch(a, b, pos, _, w):
    """Hook over the PCB edge, 45 deg lead-in on top."""
    at, n = on_wall(a, b, pos)
    tip = FIT + HOOK
    return profile(at, n, w, [(-WALL, T - .2), (0, T - .2), (0, T + PLAY), (tip, T + PLAY), (tip, T + PLAY + .3), (tip - .9, T + HOOK_H), (-WALL, T + HOOK_H)])


def nubs():
    """Roof edge reaching through the holes of the cover tongues."""
    return [profile(at, n, w - 4.0, [(-FIT - .3, Z_ROOF), (CATCH, Z_ROOF), (CATCH, Z_ROOF + .2), (CATCH - .6, Z_ROOF + ROOF), (-FIT - .3, Z_ROOF + ROOF)])
            for at, n, w in COVER_TONGUES]


def fuse(s, more):
    for m in more:
        s += m
    return s


def frame(springs=True):
    """springs=False: without the moving catches, for the assembly path checks."""
    # ring: wall + 45 deg ledge, notched
    f = prism(RING, Z_BOT, Z_RIM) - prism(CAVITY, 0, Z_RIM + 1)
    f -= prism(BOARD.buffer(-LEDGE, join_style=M), Z_BOT - 1, 1)
    f = chamfer(f.faces().sort_by(Axis.Z)[0].inner_wires()[0].edges(), LEDGE + FIT - 0.05)
    f -= prism(ledge_keepout().intersection(CAVITY), Z_BOT - 1, 0.01)
    for a, b, pos, k, w in SPRINGS:
        at, n = on_wall(a, b, pos)
        f -= prism(edge_box(at, n, k, 0, 3), Z_BOT - 1, 0.01)
    for p in J4:
        f -= prism(box(p[0] - 1.45, p[1] - 1.45, p[0] + 3, p[1] + 1.45), Z_BOT - 1, 0.01)     # long: the board slides in sideways
    # USB-C: plug body passes the wall; a strap under the shell closes the ring
    f -= prism(box(C.USB_X - 6.65, 53.72, C.USB_X + 6.65, 60), Z_BOT - 1, Z_RIM + 1)
    f += prism(box(-10.5, 50.4, 8.0, 53.35), Z_BOT, -1.3) + prism(box(-10.5, 53.3, C.USB_X - 6.65, 54), Z_BOT, -1.3)
    f += prism(box(C.USB_X + 6.65, 53.3, 8.0, 54), Z_BOT, -1.3)
    # battery bay
    f += prism(TRAY, Z_BOT, Z_LID) - prism(CAVITY, Z_BOT - 1, 20)
    f += prism(box(BX0 - WALL, TRAY.bounds[1], BX0, TRAY.bounds[3]), Z_LID, Z_LID + LID_T)
    f -= prism(TRAY_IN, Z_TRAY, 20)
    f -= prism(box(BX1 - 0.1, SLOT[0], BX1 + WALL + 0.1, SLOT[1]), T + 0.05 - FIT, 20)     # wires to J4
    cx = C.CELL_C[0]                                                   # polarity marks in the pocket floor: + front (user), - rear
    for y in (BY0 + 13.5, BY1 - 13.5):
        f -= prism(box(cx - 2.5, y - 0.5, cx + 2.5, y + 0.5), Z_TRAY - 0.3, Z_TRAY + 1)
    f -= prism(box(cx - 0.5, BY0 + 11, cx + 0.5, BY0 + 16), Z_TRAY - 0.3, Z_TRAY + 1)
    for a, b in TONGUES:
        f -= prism(box(BX0 - WALL - 1, a - FIT, BX0 + 0.1, b + FIT), Z_LID - 1.1, Z_LID + 0.4)
    for a, b in LIPS:                                                  # windows the lid lips hook into
        f -= prism(box(BX1 - 0.1, a - FIT, BX1 + WALL + 0.1, b + FIT), Z_LIPHOOK[0] - FIT, Z_LIPHOOK[1] + PLAY)
    # trackpad bay: walls + 45 deg ledge; roof halfway up, tenting stand under it
    top = Z_ROOF + ROOF
    inner = (80, y0 + SEAT_W, x1 - SEAT_W, y1 - SEAT_W)
    bay = prism(BAY, Z_BOT, Z_LIP)
    bay -= prism(box(80, y0, x1, y1), Z_SEAT, 20)
    bay -= prism(box(*inner), top, 20)
    bay -= prism(box(80, y0, x1, y1), top, Z_SEAT - 0.4 - SEAT_W)
    bay -= loft([rect((80, y0, x1, y1), Z_SEAT - 0.4 - SEAT_W), rect(inner, Z_SEAT - 0.4)])
    bay -= prism(box(HX[0], HY[0], HX[1], HY[1]), Z_BOT - 1, Z_ROOF)
    xc = (HX[0] + HX[1]) / 2
    bay -= prism(box(xc - GRIP / 2, y0 - 5, xc + GRIP / 2, y1 + 5), Z_BOT - 1, Z_ROOF - 1.5)
    ww, hh = ((HX[1] - HX[0]) - 2 * RIM - RIB) / 2, ((HY[1] - HY[0]) - 2 * RIM - RIB) / 2
    for x in (HX[0] + RIM, HX[1] - RIM - ww):
        for y in (HY[0] + RIM, HY[1] - RIM - hh):
            bay -= prism(box(x, y, x + ww, y + hh), Z_ROOF - 1, top + 0.01)
    for at, n, w in COVER_TONGUES:
        bay -= prism(edge_box(at, n, w + 2 * FIT, -FIT, WALL + 1), Z_TONGUE - FIT, 20)
    f += bay
    # FFC: right half comes from under the PCB, left half over it
    y = B["parts"]["J3"]["at"][1]
    f -= prism(box(88, y - 4.7, 91.3, y + 4.7), Z_BOT + 0.8, Z_SEAT - 3)
    f = fuse(f, [catch(*c) for c in FIXED])
    if springs:
        f = fuse(f, [catch(*c) for c in SPRINGS] + nubs())
    return f


def lid():
    """Slab inside the outer wall, two tongues into the outer wall, two lips that snap into the shared wall, a flap that closes the wire slot."""
    l = prism(LID, Z_LID, Z_LID + LID_T)
    for a, b in TONGUES:
        l += prism(box(BX0 - 0.7, a, BX0 + 0.9, b), Z_LID - 0.7, Z_LID)
    l += prism(box(BX1, SLOT[0] + FIT, BX1 + WALL, SLOT[1] - FIT), T + 1.55 + FIT, Z_LID)
    for a, b in LIPS:
        at, (z0, z1) = (BX1 + WALL, (a + b) / 2), Z_LIPHOOK
        l += profile(at, (1, 0), b - a, [(-WALL, Z_LID), (FIT, Z_LID), (FIT, z1), (-CATCH, z1), (-CATCH, z1 - .3), (FIT, z0), (FIT + WALL, z0),
                                         (FIT + WALL, Z_LID + LID_T), (-WALL, Z_LID + LID_T)])
    return l


def overlay():
    """Square cover: slab flush with the outer walls, plus skirts that close the bay above the PCB (key side + both ends)."""
    a, b, c, d = COVER_X, y0 - WALL, x1 + WALL, y1 + WALL
    e = EDGE_X - FIT
    o = prism(box(a, b, c, d), Z_COVER, Z_COVER + OVERLAY)
    o += prism(unary_union([box(a, b, a + WALL, y1), box(a, b, e, y0)]), T + FIT, Z_COVER)
    o += prism(box(a, y1, e, d), T + C.HEIGHT["U1"] + FIT + 0.05, Z_COVER)      # over the MCU's upper edge
    for at, n, w in COVER_TONGUES:
        o += prism(edge_box(at, n, w, 0, WALL), Z_TONGUE, Z_COVER)
        o -= prism(edge_box(at, n, w - 4.0 + 2 * FIT, -.1, WALL + .1), Z_ROOF - PLAY, Z_ROOF + ROOF + FIT)
    return o


def hardware():
    out = {}
    x, y = (HX[0] + HX[1]) / 2, (HY[0] + HY[1]) / 2
    out["hinge"] = prism(box(x - HINGE[0] / 2, y - HINGE[1] / 2, x + HINGE[0] / 2, y + HINGE[1] / 2), Z_ROOF - HINGE[2], Z_ROOF)
    return out


# --- checks ------------------------------------------------------------------------------------------------------------
TOUCH = {("frame", "pcb"), ("frame", "lid"), ("frame", "cell"), ("frame", "hinge"), ("lid", "pcb"),
         ("frame", "trackpad"), ("overlay", "trackpad"), ("frame", "overlay")}        # resting, bonded or snapped faces; checked sideways below


def bbox_gap(a, b):
    p, q = a.bounding_box(), b.bounding_box()
    return max(max(getattr(p.min, k) - getattr(q.max, k), getattr(q.min, k) - getattr(p.max, k)) for k in "XYZ")


def volume(a, b):
    r = a & b
    if r is None:
        return 0.0
    return sum(s.volume for s in r.solids()) if hasattr(r, "solids") else sum(s.volume for x in r for s in x.solids())


# loaded PCB: outer edge under the fixed hooks at a tilt, slide outward, swing down onto the springs. (dx, degrees)
PCB_PATH = [(1.3, 5), (0.8, 5), (0.4, 5), (0, 5), (0, 4), (0, 3), (-0.1, 2), (-0.1, 1), (0, 0.5)]
LID_PATH = [(1.0, 8), (0.5, 8), (0, 8), (0, 6), (0, 4), (0, 2), (0, 1)]      # tongues into the outer wall, then down


def check(case):
    bad = 0
    rigid = frame(springs=False)
    for half in "LR":
        comp = C.parts(half) | hardware()
        comp["trackpad"], comp["ffc"] = C.trackpad(Z_SEAT), C.ffc(half)
        near = []
        names = list(case)
        pairs = [(a, case[a], b, comp[b]) for a in names for b in comp]
        pairs += [(a, case[a], b, case[b]) for i, a in enumerate(names) for b in names[i + 1:]]
        extra = [k for k in comp if k in ("hinge", "trackpad", "cell", "usb_plug", "ffc") or k.endswith("_cap")]
        pairs += [(a, comp[a], b, comp[b]) for a in extra for b in comp if a != b
                  and not (a.endswith("_cap") and b == a[:-4])
                  and not (b.endswith("_cap") and a == b[:-4]) and not (b in extra and b < a)]
        for an, a, bn, b in pairs:
            g = bbox_gap(a, b)
            if g > 1.0:
                continue
            v = volume(a, b)
            if v > 1e-4:
                bad += 1
                print(f"FAIL {half} {an} x {bn}: {v:.3f} mm3 overlap")
            elif an in names and (an, bn) not in TOUCH:
                d = a.distance_to(b)
                near.append((round(d, 2), an, bn))
                if d < FIT - 1e-3:
                    bad += 1
                    print(f"FAIL {half} {an} - {bn}: gap {d:.2f} < {FIT}")
        # parts that rest on the case: must still slide FIT in every direction
        for n in ("pcb", "trackpad", "cell", "hinge", "lid", "overlay"):
            m = Pos(0, 0, -0.01 if n == "hinge" else 0.01) * (comp | case)[n]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k = FIT - 0.01
                if volume(case["frame"], Pos(dx * k, dy * k, 0) * m) > 1e-4:
                    bad += 1
                    print(f"FAIL {half} {n}: less than {FIT} beside it ({dx}, {dy})")
        # assembly paths, against the frame with its springs bent out of the way
        loaded = [k for k in comp if not k.endswith("_cap") and not k.startswith(("wire", "cell", "usb_plug", "trackpad", "ffc", "hinge"))]
        for dx, tilt in PCB_PATH:
            for k in loaded:
                m = Pos(OUTLINE.bounds[0] + dx, 0, 0) * Rot(0, -tilt, 0) * Pos(-OUTLINE.bounds[0], 0, 0) * comp[k]
                if bbox_gap(rigid, m) < 0 and (v := volume(rigid, m)) > 1e-3:
                    bad += 1
                    print(f"FAIL {half} PCB path dx {dx} tilt {tilt}: {k} hits frame, {v:.3f} mm3")
        bent = fuse(case["lid"], [])
        for a, b in LIPS:       # lid without its two hooks: the wall gives way there
            bent -= prism(box(BX1 - 1, a - 1, BX1 + WALL + FIT - .01, b + 1), 0, Z_LIPHOOK[1] + .01)
        for dx, tilt in LID_PATH:
            m = Pos(BX0 + dx, 0, Z_LID) * Rot(0, -tilt, 0) * Pos(-BX0, 0, -Z_LID) * bent
            for k, s in (("frame", rigid), ("cell", comp["cell"]), ("wire_0", comp["wire_0"]), ("wire_1", comp["wire_1"])):
                if (v := volume(s, m)) > 1e-3:
                    bad += 1
                    print(f"FAIL {half} lid path dx {dx} tilt {tilt}: hits {k}, {v:.3f} mm3")
        for dz in (0.5, 1, 2, 3, 5, 8):
            for k, s in (("overlay", case["overlay"]), ("trackpad", comp["trackpad"])):
                if (v := volume(rigid, Pos(0, 0, dz) * s)) > 1e-3:
                    bad += 1
                    print(f"FAIL {half} cover path +{dz}: {k} hits frame, {v:.3f} mm3")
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
    if k.startswith("J"): return (.75, .75, .78)
    return (.35, .3, .25)


def assembly(case, half):
    """Everything placed, for viewing only. Caps drawn 4 mm tall at rest."""
    comp = C.parts(half) | hardware()
    comp["trackpad"], comp["ffc"] = C.trackpad(Z_SEAT), C.ffc(half)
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
