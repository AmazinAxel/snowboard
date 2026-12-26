// art.orig.svg -> art.svg: exact-circle hole cutouts, smoke refit, hand edits from tools/edits/*.json, then mountains, trees, cabin and flakes (decor.ts), signature (signature.ts)
// bun tools/fix.ts art.orig.svg tools/keepout.json art.svg [edits dir]
// edit file: [{ "op": "white" | "dark", "pts": [[x, y], ...], "why": "..." }], mm in art.svg coordinates, applied in order
import { CL, D, EO, I, P, S, U, area, circle, close, off, open, poly, rect, shift, total } from "./clip";
import { decorate } from "./decor";
import { sign } from "./signature";
import { readdirSync } from "node:fs";
const [src, keepJson, dst, editDir = import.meta.dir + "/edits"] = Bun.argv.slice(2);
let svg = await Bun.file(src).text();
const layerBody = (id: string) => {
  const b0 = svg.indexOf(">", svg.indexOf(`id="${id}"`)) + 1;
  for (let depth = 1, i = b0; ;) {
    const o = svg.indexOf("<g", i), c = svg.indexOf("</g>", i);
    if (o !== -1 && o < c) { depth++; i = o + 2; } else { if (!--depth) return [b0, c]; i = c + 4; }
  }
};
// clearance map traced from the templates (px @40/mm, y-up): only used to keep new white off pads and labels
let K0: any[] = [];
for (const f of JSON.parse(await Bun.file(keepJson).text()).features)
  for (const rings of f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates)
    K0.push(...rings.map((r: number[][]) => r.slice(0, -1).map(([x, y]) => P(x / 40, (3608 - y) / 40))));
K0 = U(K0, [], EO);

// drills and round pads per side, outermost circle per centre
const CLR = 0.27, BAND = 0.03;
type Hole = { x: number, y: number, r: number };
const holesOf = (id: string, dx: number) => {
  const [b0, b1] = layerBody(id), m = new Map<string, Hole>();
  for (const q of svg.slice(b0, b1).matchAll(/<circle\s([^>]*)>/g)) {
    const g = (k: string) => +q[1].match(new RegExp(`(?:^|\\s)${k}="([-\\d.]+)"`))![1];
    const h = { x: g("cx") + dx, y: g("cy") + 0.05, r: g("r") }, key = `${h.x.toFixed(1)},${h.y.toFixed(1)}`;
    if (h.r >= 0.7 && h.r > (m.get(key)?.r ?? 0)) m.set(key, h);
  }
  return [...m.values()].filter(h => Math.hypot(h.x - 164, h.y - 58) > 1.5)   // thermal hole of the old charger: gone
    .filter(h => ![28.35, 181.6].some(x => Math.hypot(h.x - x, h.y - 63.35) < 0.5));      // old battery wire pad, front and back: gone
};
// replace the traced polygon ring: extend the art found just outside it inward, then cut a true circle
function roundHole(A: any[], h: Hole) {
  const rc = h.r + CLR, rs = rc + BAND, n = 720, MIN = 0.2;
  const near = I(A, [circle(h.x, h.y, rs + 0.3)]);
  const inside = (x: number, y: number) => near.reduce((k: number, r: any) => k + (CL.Clipper.PointInPolygon(P(x, y), r) ? 1 : 0), 0) % 2 === 1;
  const at = (i: number, r: number) => [h.x + r * Math.cos(2 * Math.PI * i / n), h.y + r * Math.sin(2 * Math.PI * i / n)];
  const w = Array.from({ length: n }, (_, i) => inside(...(at(i + 0.5, rs) as [number, number])));
  if (!w.includes(true)) return D(A, [circle(h.x, h.y, rs)]);
  const s0 = w.findIndex((v, i) => v !== w[(i + n - 1) % n]);
  if (s0 < 0) return D(U(A, [circle(h.x, h.y, rs + 0.005)]), [circle(h.x, h.y, rc)]);
  const runs: { v: boolean, a: number, b: number }[] = [];
  for (let k = 0; k < n; k++) { const v = w[(s0 + k) % n], l = runs.at(-1); if (l?.v === v) l.b = s0 + k + 1; else runs.push({ v, a: s0 + k, b: s0 + k + 1 }); }
  const sect = (a: number, b: number) => poly([...Array.from({ length: b - a + 1 }, (_, k) => at(a + k, rs + 0.005)), ...Array.from({ length: b - a + 1 }, (_, k) => at(b - k, rc - 0.1))]);
  const white = runs.filter(r => r.v && (r.b - r.a) / n * 2 * Math.PI * rs > MIN).map(r => sect(r.a, r.b));
  return D(U(D(A, [circle(h.x, h.y, rs)]), white), [circle(h.x, h.y, rc)]);
}

// smoke bolt: original outline with the hole-cut stretch restored
const BOLT = [[125.75,51.1],[126.5,52.8],[125.75,53.4],[126.8,55.2],[126.05,55.55],[127.3,56.75],[127.2,55.5],[127.75,54.8],[126.75,53.8],[127.55,52.5],
  [126.95,51.8],[128.1,50.4],[127.5,49.6],[128.8,48.7],[127.75,47.7],[128.056,45.864],[127.988,45.843],[126.95,48.1],[127.65,48.8],[126.4,49.6],[126.7,50.4]];
function fitBolt() {
  const [bx, by] = [127.3, 56.75];
  for (let s = 1; s > 0.4; s -= 0.02) for (const dx of [0, -0.1, 0.1, -0.2, 0.2, -0.3, 0.3]) {
    const p = poly(BOLT.map(([x, y]) => [bx + dx + (x - bx) * s, by + (y - by) * s]));
    if (!I([p], K0).some((r: any) => area(r) > 1e-4)) return p;
  }
  throw new Error("smoke does not fit between the holes");
}
const edits: { op: "white" | "dark", pts: number[][], why?: string }[] = [];
for (const f of readdirSync(editDir).filter(f => f.endsWith(".json")).sort()) edits.push(...await Bun.file(`${editDir}/${f}`).json());

for (const [layer, tmpl, dx] of [["layer4", "layer2", 0.05], ["layer5", "layer3", 110.1034]] as const) {
  const holes = holesOf(tmpl, dx), [b0, b1] = layerBody(layer), parts: any[] = [];
  for (const m of svg.slice(b0, b1).matchAll(/ d="([^"]*)"/g)) {
    const rings = m[1].split("Z").map(s => [...s.matchAll(/(-?[\d.]+),(-?[\d.]+)/g)].map(q => P(+q[1], +q[2]))).filter(r => r.length > 2);
    parts.push(...U(rings, [], EO));
  }
  let A = U(parts);
  if (layer === "layer5") {
    A = U(D(A, [rect(125.3, 45.5, 129.3, 57)]), [fitBolt()]);
    A = D(A, [rect(110, 40, 110.42, 75.2)]);            // step at board-edge corner
    A = D(A, [rect(118.0, 66.75, 118.33, 69.38)]);       // house left wall: clean gap past the clipped tree tips
    A = U(A, [rect(118.33, 69.38, 119.7, 70.8)]);       // stray spike under the sill
  } else A = D(A, [rect(98.75, 58.8, 99.9, 66.2), rect(98.2, 60.6, 99, 66.2), rect(97.1, 63, 98.3, 65.85)]);  // slivers chopped by right edge
  A = open(close(A, 0.05), 0.05);                       // parallel hairlines only
  if (layer === "layer4") A = U(D(A, [rect(84.9, 22.8, 91.5, 29.6)]), D([circle(86.69, 23.59, 3.34)], [circle(88.12, 22.85, 2.73)]));   // moon: was a 12-gon; moved up and left, clear of the SWD holes
  // lettering: clear of Y1 and of the board edge
  const [word, dy] = layer === "layer4" ? [rect(73, 1.5, 99.8, 8.4), -0.5] as const : [rect(110, 0, 138, 8.4), 0.6] as const;
  A = U(D(A, [word]), shift(I(A, [word]), 0, dy));
  for (const h of holes) A = roundHole(A, h);
  const cut = holes.map(h => circle(h.x, h.y, h.r + CLR));
  const x0 = layer === "layer4" ? 0 : 105;
  for (const e of edits.filter(e => (e.pts[0][0] >= 105) === (x0 > 0))) A = e.op === "white" ? U(A, [poly(e.pts)]) : D(A, [poly(e.pts)]);
  const { art, metal } = decorate(A, layer === "layer5", cut);
  A = layer === "layer5" ? sign(art, cut) : art;
  A = D(A, cut);
  for (const r of I(off(metal, 0.2), A)) if (area(r) > 0.001) console.error(`WARN white too close to metal near ${(r[0].X / S).toFixed(2)},${(r[0].Y / S).toFixed(2)}`);
  A = U(A.filter((r: any) => area(r) > 0.02));          // dust islands and pinholes
  CL.JS.Clean(A, 2);
  console.error(layer, "holes", holes.length, "rings", A.length, "white mm2", total(A).toFixed(1));
  const face = layer === "layer4" ? "front" : "back";
  const path = (id: string, fill: string, A: any[]) => `<path id="${face}-${id}" style="fill:${fill};fill-opacity:1;fill-rule:nonzero;stroke:none" d="${A.map((r: any) => "M " + r.map((q: any) => `${(q.X / S).toFixed(3)},${(q.Y / S).toFixed(3)}`).join(" L ") + " Z").join(" ")}" />`;
  svg = svg.slice(0, b0) + path("silk", "#eceff4", A) + path("metal", "#c3c7cc", metal) + svg.slice(b1);
}
await Bun.write(dst, svg);
