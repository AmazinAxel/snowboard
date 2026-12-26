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
from build123d import Axis, Color, Compound, Face, Plane, Pos, Rectangle, Rot, Wire, export_step, export_stl, extrude, loft
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
import components as C
from components import B, HOLES, OUTLINE, PAD_H, PAD_R, PAD_W, SW, T, on_pad
from geom import prism

# --- fit -------------------------------------------------------------------------------------------------------------
FIT = 0.4          # gap per side between the case and everything that goes into it; check() enforces it
LAYER = 0.2
STEP = 0.39        # smallest upright step in a wall
LINE = 0.4         # nozzle line; check_print() fails on anything narrower than 2 of them
WALL = 2 * LINE
LEDGE = 1.0        # overlap under the PCB edge, 45 deg underside
NOTCH = 0.5        # around parts that reach into the ledge
RUN = 3.0          # shortest piece of ledge
LEDGE_T = 0.4      # at its tip
# --- heights ---------------------------------------------------------------------------------------------------------
Z_BOT = -2.6       # clears ZIF 2.1, sockets 1.95, USB plug body 2.45
Z_RIM = T          # flush with the PCB top
Z_TRAY = -1.8      # battery floor 0.8
Z_LID = C.CELL_Z + C.CELL[2] + FIT   # lid underside, just above the cell; lid top stays below the 12.0 caps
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
ROOF = 0.8                  # adhesive face: two equal decks, straight wall-to-wall bridges, one gap in line with the FFC window
GRIP = 12.0                 # full-height slot in both end walls: finger notch below, cover tongue above
# --- SNAPS -----------------------------------------------------------------------------------------------------------
PLAY = 0.15        # vertical play at every catch
HOOK = 0.8         # overlap over the PCB with the board centered; FIT less in the worst case
HOOK_H = 1.35      # catch top above the PCB; stays FIT under a bottomed-out cap skirt
# springs: a stretch of ring wall without ledge, clamped at both ends, bends outward. (edge start, edge end, center, length, catch)
SPRINGS = [((29.3, -24.2), (67.26, -24.2), 19.0, 24.0, 8.0), ((-10.1, -8.3), (29.3, -8.3), 27.1, 22.0, 8.0),
           ((67.26, -24.2), (83.23, -30.98), 8.6, 15.0, 6.0), ((89.7, 59.1), (24.9, 59.1), 29.7, 20.0, 8.0),
           ((89.7, 59.1), (24.9, 59.1), 53.7, 20.0, 8.0)]
J4 = [q["at"] for q in B["parts"]["J4"]["pads"]]
WIRE_Y = sum(y for _, y in J4) / len(J4)
PITCH = 11.2       # everything on the shared wall sits on one grid: latch, wires, latch, latch; clear of the thermistor R13
FIXED = [((-10.1, 53.43), (-10.1, -8.3), 53.43 - WIRE_Y - k * PITCH, 0, 5.0) for k in (-1, 1, 2, 3)]   # board tilts in under these
CATCH = 0.6        # engagement of the lid and cover snaps
LIPS = [(WIRE_Y + k * PITCH - 2.5, WIRE_Y + k * PITCH + 2.5) for k in (-1, 1, 2)]     # y, hooks on the lid skirt; the skirt covers their windows
Z_LIPHOOK = (3.8, 5.1)       # low, so the skirt bends over a long lever

M = "mitre"
notch = box(C.USB_X - 4.62, 46.72, C.USB_X + 4.62, 53.43)
BOARD = unary_union([OUTLINE, notch.buffer(0.01, join_style=M)]).simplify(0.05)


def turn(p, v, q):
    a = math.atan2(q[1] - v[1], q[0] - v[0]) - math.atan2(v[1] - p[1], v[0] - p[0])
    return (a + math.pi) % (2 * math.pi) - math.pi


def reflex(poly, least):
    """Inside corners that turn by at least so many degrees."""
    c = list(poly.exterior.coords)[:-1]
    if not poly.exterior.is_ccw:
        c = c[::-1]
    for i, v in enumerate(c):
        p, q = c[i - 1], c[(i + 1) % len(c)]
        if turn(p, v, q) < -math.radians(least):
            yield v


# router radius in the board's square inside corners: 45 deg cut, sized so the wall stays exactly WALL thick across the corner
CUT = WALL * (2 - math.sqrt(2)) + 1e-3
CAVITY = BOARD.buffer(FIT, join_style=M)
CAVITY = unary_union([CAVITY] + [Polygon([(x - 2 * FIT - CUT, y), (x, y - 2 * FIT - CUT), (x + 2 * FIT + CUT, y), (x, y + 2 * FIT + CUT)])
                                 for x, y in reflex(BOARD, 60)])
RING = BOARD.buffer(FIT + WALL, join_style=M)
EDGE_X = 89.7 + FIT     # nothing of the case above the PCB, so it drops straight in; the trackpad overhangs by 10 mm
# stand bay: square box beside the board, far back so the stand holds up the top inner keys. The turned trackpad bay hangs on its front.
y0, x1, y1 = -4.55, 122.7, 39.55       # inner faces
HX, HY = (EDGE_X + WALL, x1), (y0, y1)                   # stand recess
STAND_BOX = box(EDGE_X, y0 - WALL, x1 + WALL, y1 + WALL)
COVER_X = 79.1     # key side of the cover, 0.6 from the caps
FAR = 15.0         # the trackpad bay is open toward the keys: drawn this much too long there, then cut at COVER_X or EDGE_X
PU, PV = PAD_W / 2 + FIT, PAD_H / 2 + FIT                # trackpad bay, inner faces in the trackpad's frame
PAD_IN = on_pad(box(-PU - FAR, -PV, PU, PV))
PLAN = unary_union([on_pad(box(-PU - FAR, -PV - WALL, PU + WALL, PV + WALL)), box(70, y0 - WALL, x1 + WALL, y1 + WALL)])     # both bays, outside
BAY_IN = unary_union([PAD_IN, box(70, y0, x1, y1)])      # both bays, inside
OUT = box(EDGE_X, -80, 200, 100)                         # beside the board
BAY = PLAN.intersection(OUT)
COVER = PLAN.intersection(box(COVER_X, -80, 200, 100))
Z_ROOF = Z_BOT + HINGE[2] + HINGE_IN
# battery bay: only as long as the pocket, flush with the frame's front, sharing the PCB ring's outer wall.
# Tabbed cell sits loose in the pocket: end walls stop it sliding, the lid keeps it down (add a foam/tape shim if it rattles).
BX0, BX1 = C.CELL_C[0] - C.CELL[0] / 2 - FIT, C.CELL_C[0] + C.CELL[0] / 2 + FIT
BY0, BY1 = C.CELL_C[1] - C.CELL[1] / 2 - FIT, C.CELL_C[1] + C.CELL[1] / 2 + FIT
END, END_R = 1.2, 1.2       # front, rear end wall
OUT_W = 2.0                 # outer wall: 0.8 skin + 1.2 blind groove for the lid tongue
SIDE = [y for x, y in BOARD.exterior.coords if x < BOARD.bounds[0] + 0.05]      # the board's outer edge
TRAY = box(BX0 - OUT_W, min(SIDE) - FIT - WALL, BX1 + WALL, BY1 + END_R)
TRAY_IN = box(BX0, BY0, BX1, BY1)
assert abs(BX1 + WALL - CAVITY.bounds[0]) < 1e-6 and abs(BY0 - END - TRAY.bounds[1]) < 1e-6, "battery bay not flush with the ring"
SKIRT_X = BX1 + WALL + FIT      # lid skirt, PCB side of the shared wall
LID = box(TRAY.bounds[0], TRAY.bounds[1], SKIRT_X + WALL, TRAY.bounds[3])     # rests on all four walls, flush outside
TONGUE = ((BY0 + BY1) / 2 - 13.5, (BY0 + BY1) / 2 + 13.5)     # y, one tongue, centered on the pocket
Z_GROOVE = (Z_LID - 2.2, Z_LID - 0.8)
SLOTS = [(y - 1.15, y + 1.15) for _, y in J4]   # y, one notch per wire in the shared wall
# inline fuse F2 in heat-shrink: lies in the upper corner between cell and shared wall, in front of the lid's stop
_r = C.FUSE_D / 2
assert math.hypot(BX1 - _r - (BX0 + C.CELL_D / 2), Z_LID - _r - (C.CELL_Z + C.CELL_D / 2)) >= C.CELL_D / 2 + _r, "no room for the cell fuse"
assert TONGUE[0] - (BY0 + FIT + C.TAB_L) >= C.FUSE_L, "cell fuse reaches the lid's stop"
# J4's two joints are the only bare battery metal: a plate under them (the frame is open below), a rib between them on the lid
J4_X = max(x for x, _ in J4)
GUARD = box(BX1 + WALL - 0.1, SLOTS[0][0] - 0.35, J4_X + 1.45, SLOTS[1][1] + 0.35)
Z_GUARD = -C.JOINT - FIT
TX = (HX[0] + HX[1]) / 2
# cover tongues hang in wall slots, flush with the walls: (point on the wall's inner face, outward normal, width)
TU = 5.0           # front tongue, along the trackpad bay's front wall
PAD_N = (math.sin(math.radians(PAD_R)), -math.cos(math.radians(PAD_R)))      # that wall's outward normal
REAR = ((TX, y1), (0, 1), GRIP - 2 * FIT)              # over the edge of the stand roof
FRONT = (on_pad(Point(TU, -PV)).coords[0], PAD_N, GRIP - 2 * FIT)     # over a post on the floor
COVER_TONGUES = [REAR, FRONT]
POST = 1.6
FFC_Y, FFC_W = (y0 + y1) / 2, 4.7      # window in the key side wall, half width; centered on the stand bay, the FFC (J3) passes off center
Z_TONGUE = 1.2
Z_PRY = Z_TONGUE - 1.6                 # front slot starts here: room for a nail under the tongue


def ledge_keepout():
    """Everything that reaches the ledge on either face, both halves, so one frame fits both."""
    g = [C.at_key2(r, C.socket2(h)) for r in SW for h in "LR"]
    g += [C.part2(r) for r in B["parts"] if r not in SW and r not in HOLES and r not in ("J4", "AE1", "J1") and not r.startswith("TP")]
    ant = C.part2("AE1")
    return unary_union([p.buffer(NOTCH, join_style=M) for p in g]
                       + [box(C.USB_X - 6.65, 44, C.USB_X + 6.65, 53.9), box(ant.bounds[0], ant.bounds[1] - 0.5, 90.2, 59.6)])


def ledge():
    """Runs of ledge per board edge, (a, b, start, end, joins the next edge's run around an inside corner).
    Full width or nothing, at least RUN long, ending square on a wall or in the open: no steps, no crumbs."""
    c = list(BOARD.exterior.coords)[:-1]
    c = c if BOARD.exterior.is_ccw else c[::-1]
    cut = [ledge_keepout()] + [box(x - 1.45, y - 1.45, x + 3, y + 1.45) for x, y in J4]       # J4 long: the board slides in sideways
    cut = unary_union(cut + [edge_box(*on_wall(a, b, pos), k, 0, 3) for a, b, pos, k, _ in SPRINGS])
    n = len(c)
    bend = [math.tan(turn(c[i - 1], c[i], c[(i + 1) % n]) / 2) for i in range(n)]
    edges = []
    for i, a in enumerate(c):
        b, k = c[(i + 1) % n], math.dist(a, c[(i + 1) % n])
        t = ((b[0] - a[0]) / k, (b[1] - a[1]) / k)
        lo, hi = -FIT * bend[i], k + FIT * bend[(i + 1) % n]           # wall to wall
        strip = Polygon([(a[0] + t[0] * p + t[1] * q, a[1] + t[1] * p - t[0] * q) for p, q in ((lo, FIT), (hi, FIT), (hi, -LEDGE), (lo, -LEDGE))])
        hit = strip.intersection(cut)
        spans = [[(x - a[0]) * t[0] + (y - a[1]) * t[1] for x, y in g.exterior.coords] for g in getattr(hit, "geoms", [hit]) if g.area > 1e-3]
        at, kept = lo, []
        for u, v in sorted((min(w), max(w)) for w in spans) + [(hi, hi)]:
            if u - at >= RUN:
                kept.append((at, u))
            at = max(at, v)
        edges.append((a, b, lo, hi, kept))
    out = []
    for i, (a, b, lo, hi, kept) in enumerate(edges):
        nxt = edges[(i + 1) % n]
        for u, v in kept:
            out.append((a, b, u, v, nxt[:2] if v > hi - 1e-6 and bend[(i + 1) % n] < 0 and nxt[4] and nxt[4][0][0] == nxt[2] else None))
    return out


def bracket(a, b, u, v):
    """Ledge from u to v along board edge a-b, 45 deg underside, rooted in the wall."""
    at, n = on_wall(a, b, (u + v) / 2)
    w = LEDGE + FIT
    return profile(at, n, v - u, [(-WALL / 2, -LEDGE_T - w - WALL / 2), (w, -LEDGE_T), (w, 0), (-WALL / 2, 0)])


def face(poly, z):
    return Pos(0, 0, z) * Face(Wire.make_polygon(list(poly.exterior.coords)[:-1], close=True))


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
    # ring: wall + ledge
    f = prism(RING, Z_BOT, Z_RIM) - prism(BOARD.buffer(FIT, join_style=M), Z_BOT - 1, 0.01) - prism(CAVITY, 0, Z_RIM + 1)
    for a, b, u, v, nxt in ledge():
        f += bracket(a, b, u, v)
        if nxt:
            f += bracket(a, b, v - 1, v + 3) & bracket(*nxt, -3, 3)
    # USB-C: plug body passes the wall; a strap under the shell closes the ring
    f -= prism(box(C.USB_X - 6.65, 53.72, C.USB_X + 6.65, 60), Z_BOT - 1, Z_RIM + 1)
    f += prism(box(-10.5, 50.4, 8.0, 53.35), Z_BOT, -1.3) + prism(box(-10.5, 53.3, C.USB_X - 6.65, 54), Z_BOT, -1.3)
    f += prism(box(C.USB_X + 6.65, 53.3, 8.0, 54), Z_BOT, -1.3)
    # battery bay
    f += prism(TRAY, Z_BOT, Z_LID) - prism(CAVITY, Z_BOT - 1, 20)
    f -= prism(TRAY_IN, Z_TRAY, 20)
    for a, b in SLOTS:
        f -= prism(box(BX1 - 0.1, a, BX1 + WALL + 0.1, b), T + 0.05 - FIT, 20)     # wires to J4
    f += prism(GUARD, Z_BOT, Z_GUARD)
    cx = C.CELL_C[0]                                                   # polarity marks in the pocket floor: + front (user), - rear
    for y in (BY0 + 13, BY1 - 13):
        f -= prism(box(cx - 2.5, y - 0.5, cx + 2.5, y + 0.5), Z_TRAY - 0.4, Z_TRAY + 1)
    f -= prism(box(cx - 0.5, BY0 + 10.5, cx + 0.5, BY0 + 15.5), Z_TRAY - 0.4, Z_TRAY + 1)
    f -= prism(box(BX0 - OUT_W + WALL, TONGUE[0] - FIT, BX0 + 0.1, TONGUE[1] + FIT), *Z_GROOVE)     # blind
    for a, b in LIPS:                                                  # windows the lid lips hook into
        f -= prism(box(BX1 - 0.1, a - FIT, BX1 + WALL + 0.1, b + FIT), Z_LIPHOOK[0] - FIT, Z_LIPHOOK[1] + PLAY)
    # stand bay: roof halfway up, tenting stand under it
    top = Z_ROOF + ROOF
    bay = prism(BAY, Z_BOT, Z_LIP) - prism(BAY_IN, top, 20)
    bay -= prism(BAY_IN.intersection(box(HX[0], -80, 200, 100)).difference(STAND_BOX), Z_TRAY, top + 0.01)       # trackpad bay: floor on the bed
    bay -= prism(box(HX[0], HY[0], HX[1], HY[1]), Z_BOT - 1, Z_ROOF)
    bay -= prism(box(HX[0], FFC_Y - FFC_W, HX[1], FFC_Y + FFC_W), Z_ROOF - 1, top + 0.01)
    # trackpad: 45 deg ledge on the bay's own walls, a rail on the stand roof under the edge that has no wall
    inner = on_pad(box(-PU - FAR, -PV + SEAT_W, PU - SEAT_W, PV - SEAT_W))
    seat = prism(PAD_IN, Z_SEAT - 0.4 - SEAT_W, Z_SEAT) - prism(inner, Z_SEAT - 0.4, Z_SEAT)
    seat -= loft([face(PAD_IN, Z_SEAT - 0.4 - SEAT_W), face(inner, Z_SEAT - 0.4)])
    bay += seat & prism(OUT.difference(box(70, y0, x1, y1)), 0, 20)
    bay += prism(on_pad(box(-PU - FAR, PV - SEAT_W, PU, PV + FIT)).intersection(box(HX[0], FFC_Y + FFC_W, x1, y1)), top, Z_SEAT)
    at, n, w = FRONT
    bay += prism(edge_box(at, n, w - 4.0, -FIT - POST, -FIT), Z_BOT, top)
    for (at, n, w), z in ((REAR, Z_BOT - 1), (FRONT, Z_PRY)):
        bay -= prism(edge_box(at, n, GRIP, 0, WALL + 1), z, 20)
        bay -= prism(edge_box(at, n, GRIP, -SEAT_W - 0.1, 0.1), top, 20)           # no trackpad ledge without a wall behind it
    bay -= prism(edge_box(REAR[0], REAR[1], GRIP, -FIT, 0.1), Z_ROOF - 1, top + 0.01)
    f += bay
    # FFC: right half comes from under the PCB, left half over it
    f -= prism(box(88, FFC_Y - FFC_W, 91.3, FFC_Y + FFC_W), Z_BOT + 0.8, Z_SEAT - 3)
    f = fuse(f, [catch(*c) for c in FIXED])
    if springs:
        f = fuse(f, [catch(*c) for c in SPRINGS] + nubs())
    return f


def lid():
    """Slab on all four walls; tongue into the outer wall; skirt with hooks over the shared wall, covers windows and wire notches."""
    l = prism(LID, Z_LID, Z_LID + LID_T)
    a, b = TONGUE
    top = Z_GROOVE[1] - 0.2
    l += prism(box(BX0 + FIT, a, BX0 + FIT + WALL, b), top - 0.8, Z_LID) + prism(box(BX0 - OUT_W + WALL + FIT, a, BX0 + FIT + WALL, b), top - 0.8, top)
    l += prism(box(BX1 - FIT - WALL, a, BX1 - FIT, b), Z_LID - 0.8, Z_LID)       # stop: keeps the hooks in their windows
    l += prism(box(SKIRT_X, LID.bounds[1], SKIRT_X + WALL, LID.bounds[3]), T + 1.55 + FIT, Z_LID)
    for a, b in SLOTS:
        l += prism(box(BX1, a + FIT, SKIRT_X + 0.1, b - FIT), T + 1.55 + FIT, Z_LID)
    # rib between the two joints: 45 deg on top, clear of the bottomed-out pinky cap
    x0, z0 = SKIRT_X, T + FIT
    x1 = SKIRT_X + WALL
    zt = C.CAP_Z[0] - FIT * math.sqrt(2) + (SW["SW2"]["at"][0] - C.CAP[0] / 2 - x1)
    l += profile((x0, WIRE_Y), (1, 0), WALL, [(0, z0), (WALL + zt - z0, z0), (WALL, zt), (0, zt)])
    for a, b in LIPS:
        at, (z0, z1) = (BX1 + WALL, (a + b) / 2), Z_LIPHOOK
        l += profile(at, (1, 0), b - a, [(FIT + 0.1, z1), (-CATCH, z1), (-CATCH, z1 - .3), (FIT, z0), (FIT + 0.1, z0)])
    return l


def overlay():
    """Cover over both bays: slab flush with the outer walls, plus skirts that close them above the PCB (key side + both ends)."""
    o = prism(COVER, Z_COVER, Z_COVER + OVERLAY)
    edge = on_pad(box(-PAD_W / 2, -PAD_H / 2, PAD_W / 2, PAD_H / 2))         # one layer deep groove: the thumb feels where the trackpad ends
    o -= prism(edge.difference(edge.buffer(-WALL, join_style=M)), Z_COVER + OVERLAY - LAYER, 20)
    skirt = COVER.difference(COVER.buffer(-WALL, join_style=M)).intersection(box(COVER_X, -80, EDGE_X - FIT, 100))
    rear = box(COVER_X, y1, 200, 100)
    o += prism(skirt.difference(rear), T + FIT, Z_COVER)
    o += prism(skirt.intersection(rear), T + C.HEIGHT["U1"] + FIT + 0.05, Z_COVER)      # over the MCU's upper edge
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
LID_PATH = [(1.4, 4), (1.0, 4), (0.5, 4), (0, 4), (0, 3), (0, 2), (0, 1)]      # tongue into the outer wall, then down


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
            c, k = math.cos(math.radians(PAD_R)), math.sin(math.radians(PAD_R))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (c, k), (-c, -k), (-k, c), (k, -c)):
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
        for a, b in LIPS:       # lid without its hooks: the skirt gives way there
            bent -= prism(box(BX1 - 1, a - 1, BX1 + WALL + FIT - .01, b + 1), 0, Z_LIPHOOK[1] + .01)
        for dx, tilt in LID_PATH:
            m = Pos(LID.bounds[0] + dx, 0, Z_LID) * Rot(0, -tilt, 0) * Pos(-LID.bounds[0], 0, -Z_LID) * bent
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
        bad += check_print(n, s)
        k = len(s.solids())
        ok = s.is_valid and (k == 1)
        bad += not ok
        bb = s.bounding_box().size
        print(f"{'ok  ' if ok else 'FAIL'} {n}: {k} solid(s), {bb.X:.1f} x {bb.Y:.1f} x {bb.Z:.1f} mm, {s.volume / 1000:.2f} cm3")
    low = min(s.bounding_box().min.Z for h in "LR" for s in (C.parts(h) | hardware()).values())
    if low < Z_BOT - 1e-6:
        bad += 1
        print(f"FAIL something hangs below the frame: {low:.2f}")
    land = sum(v - u for _, _, u, v, _ in ledge()) / OUTLINE.length
    shade = frame_shadow(case["frame"])
    print(f"PCB edge on ledge: {100 * land:.0f}%, underside visible: {100 * (1 - shade / OUTLINE.area):.0f}%")
    print(f"plastic per half: {sum(s.volume for s in case.values()) / 1000:.1f} cm3")
    print(f"\n{bad} FAIL")
    return bad


def layers(s):
    """(z, plan polygon) through the middle of every printed layer."""
    ring = lambda w: max(polygonize([LineString([[round(v, 4) for v in tuple(p)[:2]] for p in (e.start_point(), e.end_point())])
                                     for e in w.edges()]), key=lambda g: g.area)
    b = s.bounding_box()
    for i in range(round((b.max.Z - b.min.Z) / LAYER)):
        z = b.min.Z + LAYER * (i + 0.5)
        r = s & (Pos(0, 0, z) * Rectangle(400, 400))
        yield z, unary_union([ring(f.outer_wire()).difference(unary_union([ring(w) for w in f.inner_wires()])) for f in (r.faces() if r else [])])


def check_print(name, s):
    """Every layer: nothing narrower than 2 lines, no upright step too small to print cleanly."""
    bad, steps = {}, {}
    for z, p in layers(s):
        thin = p.difference(p.buffer(0.01 - LINE, join_style=M).buffer(LINE - 0.008, join_style=M))
        for g in getattr(thin, "geoms", [thin]):
            if g.area > 0.02:
                bad.setdefault(("narrower than 2 lines", *(round(v, 1) for v in g.bounds)), z)
        for g in getattr(p, "geoms", [p]):
            for c in (list(h.simplify(0.005).coords)[:-1] for h in (g.exterior, *g.interiors)):
                for a, b in zip(c, c[1:] + c[:1]):
                    if math.dist(a, b) < STEP:
                        k = tuple(round(v, 1) for v in a + b)
                        steps[k] = steps.get(k, 0) + 1
                        if steps[k] == 3:         # sloped faces move on with every layer, upright ones stay
                            bad.setdefault((f"step of {math.dist(a, b):.2f}", *k), z)
    for (what, *at), z in bad.items():
        print(f"FAIL {name} layer z {z:.1f}: {what} at {at}")
    return len(bad)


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
