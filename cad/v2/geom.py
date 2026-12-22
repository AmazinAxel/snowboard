"""2D helpers: shapely polygon -> build123d solid with true-arc corners."""
import math
from build123d import Align, Cylinder, Edge, Face, Pos, Solid, Vector, Wire, extrude
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient


def _corners(pts, r_out, r_in):
    """CCW points -> edges; convex corners rounded r_out, concave r_in (shrunk where the edge is too short)."""
    n, segs = len(pts), []
    for i in range(n):
        p, v, q = pts[i - 1], pts[i], pts[(i + 1) % n]
        a = (v[0] - p[0], v[1] - p[1]); b = (q[0] - v[0], q[1] - v[1])
        la, lb = math.hypot(*a), math.hypot(*b)
        a = (a[0] / la, a[1] / la); b = (b[0] / lb, b[1] / lb)
        turn = math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])
        r = r_out if turn > 0 else r_in
        t = min(r * math.tan(abs(turn) / 2), 0.49 * la, 0.49 * lb)
        if t < 1e-3:
            segs.append((v, None, v)); continue
        r = t / math.tan(abs(turn) / 2)
        s, e = (v[0] - a[0] * t, v[1] - a[1] * t), (v[0] + b[0] * t, v[1] + b[1] * t)
        d = (b[0] - a[0], b[1] - a[1]); ld = math.hypot(*d)
        k = r / math.cos(turn / 2) - r
        segs.append((s, (v[0] + d[0] / ld * k, v[1] + d[1] / ld * k), e))
    edges = []
    for i, (s, m, e) in enumerate(segs):
        if m:
            edges.append(Edge.make_three_point_arc(Vector(*s), Vector(*m), Vector(*e)))
        nxt = segs[(i + 1) % n][0]
        if math.dist(e, nxt) > 1e-6:
            edges.append(Edge.make_line(Vector(*e), Vector(*nxt)))
    return edges


def prism(poly, z0, z1, r_out=0.0, r_in=0.0):
    """Extrude a shapely (multi)polygon from z0 to z1."""
    out = None
    for g in getattr(poly, "geoms", [poly]):
        g = orient(g.simplify(0.02))
        rings = [Wire(_corners(list(g.exterior.coords)[:-1], r_out, r_in))]
        rings += [Wire(_corners(list(h.coords)[:-1][::-1], r_in, r_out)) for h in g.interiors]
        s = extrude(Pos(0, 0, z0) * Face(rings[0], rings[1:]), z1 - z0, dir=(0, 0, 1))
        out = s if out is None else out + s
    return out


def cyl(x, y, r, z0, z1):
    return Pos(x, y, z0) * Cylinder(r, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def hexagon(x, y, af, z0, z1):
    c = af / math.sqrt(3)
    return prism(Polygon([(x + c * math.cos(math.radians(60 * i)), y + c * math.sin(math.radians(60 * i))) for i in range(6)]), z0, z1)


def disc(x, y, r):
    from shapely.geometry import Point
    return Point(x, y).buffer(r, quad_segs=24)


def slot(x, y, w, h):
    """Stadium, w along x, h along y."""
    from shapely.geometry import LineString
    r = min(w, h) / 2
    return LineString([(x - w / 2 + r, y - h / 2 + r), (x + w / 2 - r, y + h / 2 - r)]).buffer(r, quad_segs=16)
