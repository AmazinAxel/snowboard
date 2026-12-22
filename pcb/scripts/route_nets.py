#!/usr/bin/env kpy
"""Route every net route_critical.py left open (all but GND) with maze.c, a small negotiated-congestion router.

    kpy pcb/scripts/route_nets.py          # pcb/snowboard.kicad_pcb -> pcb/snowboard.routed.kicad_pcb, ~1 min; needs gcc

Replaces Freerouting here: that stalls at 6-10 open nets on this board. Prefers F.Cu so B.Cu stays mostly ground.
Existing locked copper is kept and connected to. Exit 1 if a net has no legal path or conflicts remain.
"""
import struct, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
import pcbnew
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).parent))
from place_keys import BRD, ORIGIN, mm  # noqa: E402

G = 0.1                         # mm grid (ergogen origin on a grid point: U1/J pads line up)
HW = (0.1, 0.2)                 # half track width: signal, power
VIA_R, CLR, EDGE, HOLE = 0.3, 0.15, 0.3, 0.25
SPOKE = 0.55                     # room around socket GND pads: gap + a ring of pour for the thermal spokes
EPS = -0.008                    # extra margin: the grid rounds diagonal corners
WIDE = {"/BAT", "/VBUS", "/VCELL", "/CELL_P", "/CELL_N"}
B_COST, VIA_COST, ITERS = 1.5, 15.0, 300
# RF, ergogen mm: nothing but the feed near the antenna, solid ground under the feed
NO_ROUTE = [box(72.6, 49.6, 89.8, 59.2), box(76.4, 45.95, 82.2, 49.6)]
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)

def xy(p):
    return pcbnew.ToMM(p.x) - ORIGIN[0], ORIGIN[1] - pcbnew.ToMM(p.y)

def poly(sps):
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        holes = [[xy(sps.Hole(i, h).CPoint(k)) for k in range(sps.Hole(i, h).PointCount())] for h in range(sps.HoleCount(i))]
        out.append(Polygon([xy(o.CPoint(k)) for k in range(o.PointCount())], holes).buffer(0))
    return unary_union(out)

def main():
    b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else str(BRD))
    sps = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(sps, False)
    outline = poly(sps)
    x0, y0, x1, y1 = (round(v) + d for v, d in zip(outline.bounds, (-1, -1, 1, 1)))
    W, H = round((x1 - x0) / G) + 1, round((y1 - y0) / G) + 1
    N = W * H
    gx, gy = x0 + G * np.arange(W), y0 + G * np.arange(H)

    def cells(geom):
        """grid indices (y*W+x) inside geom"""
        a, c, d, e = geom.bounds
        i0, i1 = max(0, int((a - x0) / G)), min(W, int((d - x0) / G) + 2)
        j0, j1 = max(0, int((c - y0) / G)), min(H, int((e - y0) / G) + 2)
        X, Y = np.meshgrid(gx[i0:i1], gy[j0:j1])
        shapely.prepare(geom)
        jj, ii = np.nonzero(shapely.contains_xy(geom, X, Y))
        return (jj + j0) * W + ii + i0

    # copper by (net, layer): pads and locked tracks
    copper, islands, holes, anypad, sockets = [], {}, [], [], []
    for f in b.GetFootprints():
        for p in f.Pads():
            drill = p.GetDrillSize().x
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                holes.append(Point(xy(p.GetPosition())).buffer(pcbnew.ToMM(drill) / 2)); continue
            for li, l in enumerate(LAYERS):
                if p.IsOnLayer(l):
                    s = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, l, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
                    g = poly(s); copper.append((p.GetNetname(), li, g)); anypad.append(g)
                    if p.GetNetname() == "GND" and f.GetReference().startswith("SW"):
                        sockets.append((li, g))
        for d in f.GraphicalItems():     # antenna copper
            if d.GetLayer() in LAYERS:
                s = pcbnew.SHAPE_POLY_SET(); d.TransformShapeToPolygon(s, d.GetLayer(), 0, pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
                copper.append(("", LAYERS.index(d.GetLayer()), poly(s)))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            g = Point(xy(t.GetPosition())).buffer(pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2)
            copper += [(t.GetNetname(), 0, g), (t.GetNetname(), 1, g)]
        else:
            copper.append((t.GetNetname(), LAYERS.index(t.GetLayer()), LineString([xy(t.GetStart()), xy(t.GetEnd())]).buffer(pcbnew.ToMM(t.GetWidth()) / 2)))

    # islands = touching copper of one net (through-hole parts and vias join layers)
    for name in {c[0] for c in copper} - {"", "GND"}:
        if name.startswith("unconnected"):
            continue
        items = [(li, g) for n, li, g in copper if n == name]
        par = list(range(len(items)))
        def find(i):
            while par[i] != i:
                i = par[i]
            return i
        for i, (la, ga) in enumerate(items):
            for j in range(i):
                lb, gb = items[j]
                if (la == lb and ga.intersects(gb)) or (la != lb and ga.equals(gb)):
                    par[find(i)] = find(j)
        groups = {}
        for i, it in enumerate(items):
            groups.setdefault(find(i), []).append(it)
        if len(groups) > 1:
            islands[name] = list(groups.values())
    names = sorted(islands, key=lambda n: (n in WIDE, n))
    nid = {n: i + 1 for i, n in enumerate(names)}

    maps = np.zeros((3, 2, N), np.uint8)
    def block(m, li, idx, owner):
        cur = maps[m, li, idx]
        maps[m, li, idx] = np.where((cur == 0) | (cur == owner), owner, 255)
    inside = {}
    for m, r in enumerate((*HW, VIA_R)):
        shrunk = cells(outline.buffer(-(EDGE + r - EPS)))
        out = np.ones(N, bool); out[shrunk] = False
        for li in (0, 1):
            maps[m, li, out] = 255
            for h in holes:
                block(m, li, cells(h.buffer(HOLE + r - EPS)), 255)
            for z in NO_ROUTE:
                block(m, li, cells(z.buffer(r)), 255)
        for n, li, g in copper:
            block(m, li, cells(g.buffer(CLR + r - EPS)), nid.get(n, 255))
        for li, g in sockets:
            block(m, li, cells(g.buffer(SPOKE + r)), 255)
        if m == 2:                        # no via in or touching any pad: solder would wick
            for g in anypad:
                for li in (0, 1):
                    block(m, li, cells(g.buffer(VIA_R + 0.1)), 255)

    def rr(d):
        return round((d / G) ** 2 * 100) - 1
    blob = [struct.pack("<4i2f", W, H, len(names), ITERS, B_COST, VIA_COST)]
    blob.append(struct.pack("<6i", *(rr(a + c + CLR + 0.02) for a in HW for c in (*HW, VIA_R))))
    blob.append(struct.pack("<3i", *(rr(VIA_R + c + CLR + 0.02) for c in (*HW, VIA_R))))
    blob.append(maps.tobytes())
    for n in names:
        blob.append(struct.pack("<2i", int(n in WIDE), len(islands[n])))
        for grp in islands[n]:
            idx = np.unique(np.concatenate([cells(g.buffer(-0.08)) + li * N for li, g in grp])).astype("<i4")
            if not len(idx):
                sys.exit(f"{n}: island without grid cells")
            blob += [struct.pack("<i", len(idx)), idx.tobytes()]
    with tempfile.TemporaryDirectory() as t:
        exe = Path(t) / "maze"
        subprocess.run(["gcc", "-O3", "-w", "-o", exe, Path(__file__).with_name("maze.c"), "-lm"], check=True)
        r = subprocess.run([exe], input=b"".join(blob), stdout=subprocess.PIPE)
    print("nets:", ", ".join(f"#{i}={n}" for n, i in nid.items()))

    bad, total, vias = r.returncode, 0.0, 0
    for line in r.stdout.decode().splitlines():
        i, b_, *path = map(int, line.split())
        name = names[i - 1]; net = b.FindNet(name); bad |= b_
        hw = HW[name in WIDE]
        runs, cur = [], []
        for c in path + [-1]:
            if c < 0:
                if cur: runs.append(cur)
                cur = []
            else:
                cur.append(c)
        for run in runs:
            pts = [(c // N, round(x0 + G * (c % N % W), 3), round(y0 + G * (c % N // W), 3)) for c in run]
            k = 0
            while k + 1 < len(pts):
                (la, xa, ya), (lb, xb, yb) = pts[k], pts[k + 1]
                if la != lb:
                    v = pcbnew.PCB_VIA(b); v.SetPosition(mm(xa, ya)); v.SetWidth(pcbnew.FromMM(2 * VIA_R)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(net)
                    b.Add(v); vias += 1; k += 1; continue
                e = k + 1
                step = (round(xb - xa, 3), round(yb - ya, 3))
                while e + 1 < len(pts) and pts[e + 1][0] == la and (round(pts[e + 1][1] - pts[e][1], 3), round(pts[e + 1][2] - pts[e][2], 3)) == step:
                    e += 1
                tr = pcbnew.PCB_TRACK(b); tr.SetStart(mm(xa, ya)); tr.SetEnd(mm(*pts[e][1:])); tr.SetLayer(LAYERS[la])
                tr.SetWidth(pcbnew.FromMM(2 * hw)); tr.SetNet(net); b.Add(tr)
                total += pcbnew.ToMM(tr.GetLength()); k = e
    out = str(BRD.with_name("snowboard.routed.kicad_pcb"))
    pcbnew.SaveBoard(out, b)
    print(f"{len(names)} nets, {total:.0f} mm, {vias} vias -> {out}")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
