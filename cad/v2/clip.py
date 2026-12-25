#!/usr/bin/env python
"""Travel clip: one printed part that holds both halves face to face, caps 0.4 mm off a thin spine.

    python cad/v2/clip.py             # build, check against the case, export cad/v2/out/clip.*
    python cad/v2/clip.py --check     # no export

Coordinates of the left half (components.py). The right half is its mirror, so face down it is the same shape reflected at ZM.
Profile lies in x-z and is extruded along y; printed standing on its front face, so layers run along the springy arms.
Trackpad end: rigid pocket (hooks + end lips). Battery end: one snap arm per half. Exit 1 on any interference.
"""
import sys
from pathlib import Path
from build123d import Axis, Compound, Plane, Pos, Rot, export_step, export_stl
from shapely.affinity import scale
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import case as K
import components as C
from geom import prism

GAP = 0.4            # cap tops to spine
SPINE = 1.6
PLAY = 0.15          # around each half
ZM = C.CAP_Z[1] + GAP + SPINE / 2                   # mirror plane
Z_IN = ZM - SPINE / 2                               # spine face
X0, X1 = K.LID.bounds[0], K.x1 + K.WALL             # outer faces: battery bay, trackpad bay
Y0, Y1 = K.y0 - K.WALL, K.y1 + K.WALL               # trackpad bay ends
LID_TOP, COVER_TOP = K.Z_LID + K.LID_T, K.Z_COVER + K.OVERLAY
Z_HOOK = K.Z_BOT - PLAY                             # hook faces, under the frame
Z_END = Z_HOOK - 1.6
# rigid end
ARM = 1.6
REACH = 2.0          # hooks and end lips over the bay
RELIEF = 0.25        # hook falls away toward its tip, so the half can tilt in
LIP = 1.2
# snap end
ROOT, TIP = 1.4, 0.9     # arm thickness at the spine, at the hook
CATCH = 0.7              # hook overlap
SIDE = 0.1               # arm to battery bay
TAB = 2.0                # finger tab
SNAP_W = 20.0            # width along y, also the spine's
YB = Y0 - PLAY - LIP     # print bed
YT = Y1 + PLAY + LIP
E_PETG = 2000.0          # MPa, typical printed value


def both(p):
    """Profile plus its reflection at ZM."""
    return unary_union([p, scale(p, 1, -1, origin=(0, ZM))]).buffer(0)


def extrude_y(p, a, b):
    """x-z profile -> solid from y = a to b."""
    return Pos(0, b, 0) * Rot(90, 0, 0) * prism(p, 0, b - a)


XA = X1 + PLAY           # inner face of the rigid arm
XS = X0 - SIDE           # inner face of the snap arm
claw = both(unary_union([
    box(XA, Z_END, XA + ARM, ZM),
    Polygon([(XA + 0.1, Z_HOOK), (X1 - 0.8, Z_HOOK), (X1 - REACH, Z_HOOK - RELIEF), (X1 - REACH, Z_END), (XA + 0.1, Z_END)]),
    box(X1 - REACH, COVER_TOP + PLAY, XA + 0.1, ZM)]))
lip = both(box(X1 - REACH, Z_END, XA + ARM, ZM))
spine = box(XS - 0.5, Z_IN, XA + 0.1, Z_IN + SPINE)
snap = both(unary_union([
    Polygon([(XS, ZM), (XS, Z_HOOK), (X0 + CATCH, Z_HOOK), (X0 + CATCH, Z_HOOK - 0.4), (X0 - 0.5, Z_END),
             (XS - TIP - TAB, Z_END), (XS - TIP - TAB, Z_END + 0.8), (XS - TIP, Z_END + 0.8 + TAB), (XS - ROOT, Z_IN), (XS - ROOT, ZM)]),
    Polygon([(XS - 0.1, Z_IN + 0.1), (XS - 0.1, Z_IN - 0.8), (XS, Z_IN - 0.8), (XS + 0.8, Z_IN), (XS + 0.8, Z_IN + 0.1)]),   # root gusset
    box(X0 + 1.7, LID_TOP + PLAY, X0 + 4.1, ZM)]))          # stop on the lid


def diamond(c, y, r):
    """45 deg window: prints without supports."""
    return Polygon([(c - r, y), (c, y - r), (c + r, y), (c, y + r)])


def clip():
    s = extrude_y(claw, YB, YT) + extrude_y(lip, YB, YB + LIP) + extrude_y(lip, YT - LIP, YT)
    s += extrude_y(snap, YB, YB + SNAP_W)
    # spine: narrow strap, widening at 45 deg to the full pocket
    w = YT - YB - SNAP_W
    e = X1 - REACH + 0.1
    plan = Polygon([(XS - 0.5, YB), (XA + 0.1, YB), (XA + 0.1, YT), (e, YT), (e - w, YB + SNAP_W), (XS - 0.5, YB + SNAP_W)])
    r, step = SNAP_W / 2 - 2.6, SNAP_W - 2.6
    n = int((e - 4 - (X0 + 7)) // step)
    start = X0 + 7 + r
    plan = plan.difference(unary_union([diamond(start + i * step, YB + SNAP_W / 2, r) for i in range(n)]))
    plan = plan.difference(diamond(e - 12.5, YB + SNAP_W + 2.5, r))
    s += prism(plan, Z_IN, Z_IN + SPINE)
    # rigid arm: one pointed window per half
    a, b, z0, z1 = YB + 8, YT - 8, Z_HOOK + 1.6, COVER_TOP - 1.4
    m = (z0 + z1) / 2
    h = (z1 - z0) / 2
    win = Polygon([(a, z0), (a, z1), (b - h, z1), (b, m), (b - h, z0)])
    for q in (win, scale(win, 1, -1, origin=(0, ZM))):
        s -= Pos(XA - 0.05, 0, 0) * (Plane.YZ * prism(q, 0, ARM + 1))
    return s


def flip(s):
    return s.mirror(Plane.XY.offset(ZM))


def half():
    caps = [C.at_key2(r, box(-C.CAP[0] / 2, -C.CAP[1] / 2, C.CAP[0] / 2, C.CAP[1] / 2)) for r in C.SW]
    return {"frame": K.frame(), "lid": K.lid(), "cover": K.overlay(),
            "caps": Compound([prism(q, *C.CAP_Z) for q in caps]), "hinge": K.hardware()["hinge"]}


def tilted(s, deg, dx=0.0):
    """Turned about the trackpad bay's outer bottom edge, battery end away from the spine."""
    return Pos(X1 + dx, 0, K.Z_BOT) * Rot(0, -deg, 0) * Pos(-X1, 0, -K.Z_BOT) * s


def arm(load, moment, n=400):
    """Snap arm as a tapered cantilever, load (N) across and moment (Nmm) at the hook: deflection, peak strain."""
    top = Z_IN - 0.8
    length = top - Z_HOOK
    slope = move = peak = 0.0
    for i in range(n):
        x = (i + 0.5) / n * length
        t = ROOT + (TIP - ROOT) * x / length
        m = load * (length - x) + moment
        k = m / (E_PETG * SNAP_W * t ** 3 / 12)
        move += slope * length / n
        slope += k * length / n
        peak = max(peak, abs(k) * t / 2)
    return move, peak


def check(s):
    bad = 0

    def fail(msg):
        nonlocal bad
        bad += 1
        print("FAIL", msg)

    low = half()
    up = {k: flip(v) for k, v in low.items()}
    for side, parts in (("lower", low), ("upper", up)):
        for k, p in parts.items():
            v = K.volume(s, p)
            if v > 1e-3:
                fail(f"{side} {k} x clip: {v:.3f} mm3")
            print(f"  {side} {k}: gap {s.distance_to(p):.2f}")
    print(f"  caps to caps: {low['caps'].distance_to(up['caps']):.2f}")
    # held in every direction: moved by a little more than the play, the half must hit the clip
    whole = [low[k] for k in ("frame", "lid", "cover")]
    for name, d in {"out": (0, 0, -.35), "in": (0, 0, .35), "front": (0, -.35, 0), "rear": (0, .35, 0), "left": (-.35, 0, 0), "right": (.35, 0, 0)}.items():
        if sum(K.volume(s, Pos(*d) * p) for p in whole) < 1e-3:
            fail(f"half not held: {name}")
    # tilt in, other half already there, snap arm bent away
    rigid = s - Pos(X0 - 10, 0, 0) * prism(box(0, -50, 10 + CATCH + 0.05, 80), -20, Z_IN - 0.01)
    need = CATCH + SIDE
    for deg in (0.05, 0.25, 0.5, 1, 2, 3, 4, 5, 6, 8):
        for k, p in low.items():
            q = tilted(p, deg)
            for on, o in [("clip", rigid)] + ([("other caps", up["caps"])] if k == "caps" else []):
                if (v := K.volume(o, q)) > 0.02:
                    fail(f"path {deg} deg: {k} hits {on}, {v:.3f} mm3")
            if k in ("frame", "lid"):
                near = q & (Pos(X0, 0, Z_HOOK - 0.15) * prism(box(-20, -50, 20, 80), -0.15, 0.15))
                if near and near.solids():
                    need = max(need, X0 + CATCH - near.bounding_box().min.X)
    move, strain = arm(1, 0)
    force = need / move
    pull = (CATCH - SIDE - PLAY) / arm(0, (CATCH + TIP) / 2)[0]
    print(f"snap arm: bends {need:.2f} mm, {force:.0f} N at the hook, peak strain {100 * strain * force:.2f} %")
    print(f"straight pull that opens one snap (beam estimate): {pull:.0f} N")
    if strain * force > 0.012:
        fail("snap strain over 1.2 %")
    p = printable(s)
    bad += K.check_print("clip", p)
    ok = s.is_valid and len(s.solids()) == 1
    bad += not ok
    b = s.bounding_box().size
    print(f"{'ok  ' if ok else 'FAIL'} clip: {len(s.solids())} solid(s), {b.X:.1f} x {b.Y:.1f} x {b.Z:.1f} mm, {s.volume / 1000:.2f} cm3, {s.volume * 1.27e-3:.1f} g PETG")
    print(f"\n{bad} FAIL")
    return bad


def printable(s):
    """Front face on the bed."""
    p = Rot(90, 0, 0) * s
    b = p.bounding_box()
    return Pos(-b.center().X, -b.center().Y, -b.min.Z) * p


def main():
    s = clip()
    bad = check(s)
    if "--check" not in sys.argv:
        out = Path(__file__).parent / "out"
        p = printable(s)
        export_step(p, str(out / "clip.step"))
        export_stl(p, str(out / "clip.stl"), tolerance=0.02, angular_tolerance=0.2)
        low = half()
        kids = []
        for n, v in [("clip", s)] + [(f"left_{k}", v) for k, v in low.items()] + [(f"right_{k}", flip(v)) for k, v in low.items()]:
            v = Compound(v.solids())
            v.label = n
            kids.append(v)
        export_step(Compound(label="assembly_clip", children=kids), str(out / "assembly_clip.step"))
        print("exported to", out)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
