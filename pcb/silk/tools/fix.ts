// art.svg -> fixed art.svg: new trees, new chimney smoke, sliver/dust rings dropped
import { Clipper, FillRule } from "clipper2-js";
const [src, keepJson, dst] = Bun.argv.slice(2);
const S = 1000, NZ = FillRule.NonZero, EO = FillRule.EvenOdd;
const P = (x: number, y: number) => ({ x: Math.round(x * S), y: Math.round(y * S) });
// tipX, tipY, trunk-bottom Y, half width (mm)
const TREES: number[][] = [
  [7.35, 54.9, 62.75, 2.4], [18.5, 52.4, 61.9, 2.8], [21.6, 55.9, 62.9, 1.75], [15.9, 61.9, 66.25, 1.6],
  [35.0, 55.9, 64.75, 2.2], [73.0, 58.4, 63.5, 1.9], [77.0, 55.9, 66.75, 2.7], [82.0, 59.9, 68.25, 2.5],
  [86.5, 57.9, 67.75, 2.6], [51.0, 76.9, 81.75, 1.5],
  [111.9, 53.6, 68.0, 3.4], [116.1, 59.9, 69.25, 2.5], [135.0, 57.4, 68.0, 3.0], [139.0, 59.9, 67.0, 2.25],
  [157.5, 55.4, 65.9, 2.75], [113.6, 70.5, 76.0, 1.6], [167.0, 75.6, 81.1, 1.6],
  [203.1, 55.4, 62.5, 2.0], [207.6, 52.9, 62.0, 2.5],
];
function tree([cx, ty, by, hw]: number[]) {
  const h = by - ty, trunkH = Math.max(0.55, 0.11 * h), cb = by - trunkH;   // crown bottom
  const n = h > 8 ? 4 : 3, tw = Math.max(0.3, 0.13 * hw), g = 0.2;
  const sil: any[] = [], snow: any[] = [];
  let prevBottom = ty;
  for (let k = 0; k < n; k++) {
    const bi = ty + (cb - ty) * (k + 1) / n;
    const ti = k === 0 ? ty : prevBottom - (cb - ty) / n * 0.8;
    const w = hw * (0.5 + 0.5 * (k + 1) / n);
    sil.push([P(cx, ti), P(cx + w, bi), P(cx - w, bi)]);
    // snow cap: triangle inset by g, cut by a dripping zigzag; below previous tier's edge
    const sinA = w / Math.hypot(w, bi - ti), ap = ti + g / sinA, yb = bi - g;
    const wb = (yb - ap) * w / (bi - ti);
    if (wb > 0.3) {
      const top = k === 0 ? ap : prevBottom + 0.22, vis = yb - top;
      const yz = top + 0.42 * vis, amp = 0.32 * vis, m = 6;
      const zig = [P(cx - 9, top), P(cx + 9, top), P(cx + 9, yz)];
      for (let j = 0; j <= m; j++) zig.push(P(cx + wb - 2 * wb * j / m, yz + (j % 2 ? amp : 0)));
      zig.push(P(cx - 9, yz));
      snow.push(...Clipper.Intersect([[P(cx, ap), P(cx + wb, yb), P(cx - wb, yb)]], [zig], NZ));
    }
    prevBottom = bi;
  }
  sil.push([P(cx - tw * 1.7, cb - 0.1), P(cx + tw * 1.7, cb - 0.1), P(cx + tw * 1.7, by), P(cx - tw * 1.7, by)]);
  snow.push([P(cx - tw * 0.6, cb + 0.15), P(cx + tw * 0.6, cb + 0.15), P(cx + tw * 0.6, by - 0.17), P(cx - tw * 0.6, by - 0.17)]);
  return { sil: Clipper.Union(sil, undefined, NZ), snow };
}
// keepout (potrace geojson, px @40/mm, y-up)
const kj = JSON.parse(await Bun.file(keepJson).text());
let K: any[] = [];
for (const f of kj.features) {
  const polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
  for (const rings of polys) K.push(...rings.map((r: number[][]) => r.slice(0, -1).map(([x, y]) => P(x / 40, (3608 - y) / 40))));
}
K = Clipper.Union(K, undefined, EO);
const circle = (cx: number, cy: number, r: number, n = 32) => Array.from({ length: n }, (_, i) => P(cx + r * Math.cos(2 * Math.PI * i / n), cy + r * Math.sin(2 * Math.PI * i / n)));
const rect = (x0: number, y0: number, x1: number, y1: number) => [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)];
const EDITS: Record<string, { erase: any[], add: any[] }> = {
  layer5: { erase: [rect(125.3, 45.5, 129.5, 57.25), rect(99, 0, 110.4, 91)],
    add: [[127.55, 56.85, .30], [127.10, 55.85, .45], [126.80, 54.55, .55], [126.85, 53.10, .48], [127.15, 51.85, .34]].map(([x, y, r]) => circle(x, y, r)) },
  layer4: { erase: [rect(98.8, 61.5, 99.7, 66), rect(73.15, 51.85, 73.62, 52.45)], add: [] },
};
let svg = await Bun.file(src).text();
const stats = (r: any[]) => { let a = 0, p = 0; for (let i = 0; i < r.length; i++) { const q = r[i], w = r[(i + 1) % r.length]; a += q.x * w.y - w.x * q.y; p += Math.hypot(w.x - q.x, w.y - q.y); } return { a: Math.abs(a / 2) / S / S, w: Math.abs(a) / p / S }; };
for (const [layer, prefix] of [["layer4", "front-silk"], ["layer5", "back-silk"]]) {
  const a = svg.indexOf(`id="${layer}"`), b0 = svg.indexOf(">", a) + 1, b1 = svg.indexOf("</g>", b0);
  const parts: any[] = [];
  for (const m of svg.slice(b0, b1).matchAll(/ d="([^"]*)"/g)) {
    const rings = m[1].split("Z").map(s => [...s.matchAll(/(-?[\d.]+),(-?[\d.]+)/g)].map(q => P(+q[1], +q[2]))).filter(r => r.length > 2);
    parts.push(...Clipper.Union(rings, undefined, EO));
  }
  let A = Clipper.Union(parts, undefined, NZ);
  const e = EDITS[layer];
  if (e.erase.length) A = Clipper.Difference(A, e.erase, NZ);
  if (e.add.length) A = Clipper.Union(A, Clipper.Difference(e.add, K, NZ), NZ);
  { const mine = TREES.filter(t => (t[0] < 105) === (layer === "layer4"));
    const fills = mine.map(([cx, ty, by, hw]) => { const h = by - ty; return [P(cx - hw - 0.6, by - 0.4 * h), P(cx + hw + 0.6, by - 0.4 * h), P(cx + hw + 0.6, by + 1.9), P(cx - hw - 0.6, by + 1.9)]; });
    A = Clipper.Union(A, Clipper.Difference(fills, [...K, rect(99.3, 0, 110.55, 91)], NZ), NZ); }
  for (const t of [...TREES].sort((p, q) => p[2] - q[2])) {
    if ((t[0] < 105) !== (layer === "layer4")) continue;
    const { sil, snow } = tree(t);
    A = Clipper.Difference(A, sil, NZ);
    { const [cx, ty, by, hw] = t, x0 = (cx - hw - 0.9) * S, x1 = (cx + hw + 0.9) * S, y0 = (ty - 0.9) * S, y1 = (by + 2.2) * S;
      A = A.filter(r => { if (stats(r).a > 0.45) return true; return !r.every((q: any) => q.x > x0 && q.x < x1 && q.y > y0 && q.y < y1); }); A = Clipper.Union(A, undefined, NZ); }
    A = Clipper.Union(A, Clipper.Difference(snow, K, NZ), NZ);
  }
  { const sg = (r: any[]) => { let a = 0; for (let i = 0; i < r.length; i++) { const q = r[i], w = r[(i + 1) % r.length]; a += q.x * w.y - w.x * q.y; } return Math.sign(a); };
    const outer = sg(A.reduce((m: any, r: any) => stats(r).a > stats(m).a ? r : m));
    A = A.filter(r => { const s = stats(r); if (sg(r) !== outer && s.a < 0.15) return false; return s.a > 0.03 && s.w > 0.1; }); }
  A = Clipper.Union(A, undefined, NZ);
  const d = A.map(r => "M " + r.map((q: any) => `${(q.x / S).toFixed(3)},${(q.y / S).toFixed(3)}`).join(" L ") + " Z").join(" ");
  svg = svg.slice(0, b0) + `<path id="${prefix}" style="fill:#eceff4;fill-opacity:1;fill-rule:nonzero;stroke:none" d="${d}" />` + svg.slice(b1);
}
await Bun.write(dst, svg);
