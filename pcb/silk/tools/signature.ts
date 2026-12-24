// "Alec <3" on the back: strokes of ../signature.svg (redrawn from the sketch, cubic centerlines) as white polygons, mm in art.svg
import { CL, D, I, P, S, U, off } from "./clip";

const AT = { x: 171.7, y: 16.95, width: 18 };   // upper left corner and width of the drawing, between SW5 and SW6
const AIR = 0.5;                                // sky around it: stars and dots closer than this go

const svg = await Bun.file(import.meta.dir + "/../signature.svg").text();
const pen = +svg.match(/stroke-width="([\d.]+)"/)![1];
const lines = [...svg.matchAll(/ d="M ([^"]+)"/g)].map(m => {
  const v = m[1].match(/-?[\d.]+/g)!.map(Number), out = [[v[0], v[1]]];
  for (let i = 2; i < v.length; i += 6) {
    const [x, y] = out.at(-1)!, [a, b, c, d, e, f] = v.slice(i, i + 6);
    for (let k = 1; k <= 24; k++) { const t = k / 24, u = 1 - t; out.push([u ** 3 * x + 3 * u * u * t * a + 3 * u * t * t * c + t ** 3 * e, u ** 3 * y + 3 * u * u * t * b + 3 * u * t * t * d + t ** 3 * f]); }
  }
  return out;
});
const xs = lines.flat().map(p => p[0]), ys = lines.flat().map(p => p[1]), x0 = Math.min(...xs) - pen / 2, y0 = Math.min(...ys) - pen / 2;
const k = AT.width / (Math.max(...xs) + pen / 2 - x0);
const ink = (() => {
  const co = new CL.ClipperOffset(2, 2), o = new CL.Paths();   // 2 um arc tolerance
  for (const l of lines) co.AddPath(l.map(([x, y]) => P(AT.x + (x - x0) * k, AT.y + (y - y0) * k)), CL.JoinType.jtRound, CL.EndType.etOpenRound);
  co.Execute(o, pen / 2 * k * S);
  return U(o);
})();

export function sign(A: any[], holes: any[]) {
  if (I(off(ink, 0.2), holes).length) console.error("WARN signature touches a hole");
  const halo = off(ink, AIR), small = (q: any[]) => [q.map(p => p.X), q.map(p => p.Y)].every(v => Math.max(...v) - Math.min(...v) < 3 * S);
  A = A.filter((q: any) => !(small(q) && I([q], halo).length));
  return U(D(A, halo), ink);
}
