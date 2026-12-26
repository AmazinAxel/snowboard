// polygon helpers shared by fix.ts and decor.ts: mm in, clipper paths (1 unit = 1 um) out
import CL from "clipper-lib";
export { CL };
export const S = 1000;
export type Pt = [number, number];
export const P = (x: number, y: number) => ({ X: Math.round(x * S), Y: Math.round(y * S) });
export const NZ = CL.PolyFillType.pftNonZero, EO = CL.PolyFillType.pftEvenOdd;
const bool = (op: number, a: any[], b: any[], fa = NZ, fb = NZ) => { const c = new CL.Clipper(); c.AddPaths(a, CL.PolyType.ptSubject, true); c.AddPaths(b, CL.PolyType.ptClip, true); const o = new CL.Paths(); c.Execute(op, o, fa, fb); return o; };
export const U = (a: any[], b: any[] = [], f = NZ) => bool(CL.ClipType.ctUnion, a, b, f, f);
export const D = (a: any[], b: any[]) => bool(CL.ClipType.ctDifference, a, b);
export const I = (a: any[], b: any[]) => bool(CL.ClipType.ctIntersection, a, b);
const offset = (miter: number) => (a: any[], d: number) => { const co = new CL.ClipperOffset(miter, 0.25); co.AddPaths(a, CL.JoinType.jtMiter, CL.EndType.etClosedPolygon); const o = new CL.Paths(); co.Execute(o, d * S); return o; };
export const off = offset(50), offFlat = offset(2), offTip = offset(4);   // offFlat cuts sharp corners off instead of growing them into spikes, offTip keeps a tree top pointed
// clamped: long miters may restore a sharp tip but never overshoot the art
export const close = (a: any[], r: number) => U(a, off(off(a, r), -r));
export const open = (a: any[], r: number) => I(a, off(off(a, -r), r));
export const area = (r: any[]) => Math.abs(CL.Clipper.Area(r)) / S / S;
export const total = (a: any[]) => Math.abs(a.reduce((s, r) => s + CL.Clipper.Area(r), 0)) / S / S;
export const poly = (pts: number[][]) => { const p = pts.map(([x, y]) => P(x, y)); return CL.Clipper.Area(p) < 0 ? p.reverse() : p; };
export const rect = (x0: number, y0: number, x1: number, y1: number) => poly([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]);
export const circle = (cx: number, cy: number, r: number, n = 180) => poly(Array.from({ length: n }, (_, i) => [cx + r * Math.cos(2 * Math.PI * i / n), cy + r * Math.sin(2 * Math.PI * i / n)]));

// the two line weights of the art, mm: ground and ridge lines; outlines around holes, metal, mountains, house. (cabin.ts draws its joints at 0.2)
export const LINE = 0.45, FINE = 0.27;
export const stroke = (pts: Pt[], w: number) => { const co = new CL.ClipperOffset(8, 0.25), o = new CL.Paths(); co.AddPath(pts.map(([x, y]) => P(x, y)), CL.JoinType.jtMiter, CL.EndType.etOpenButt); co.Execute(o, w / 2 * S); return U(o); };
export const shift = (a: any[], dx: number, dy: number) => a.map((q: any) => q.map((p: any) => ({ X: p.X + Math.round(dx * S), Y: p.Y + Math.round(dy * S) })));
