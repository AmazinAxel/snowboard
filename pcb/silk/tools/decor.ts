// trees and snowflakes: erases the copy-pasted ones of the traced art, redraws every one from its own row below.
// All coordinates mm in art.svg. Fab limits: white lines and dark gaps >= 0.15 (import_silk.py drops thinner ones).
import { cabin } from "./cabin";
import { range } from "./mountains";
import { CL, D, I, U, area, circle, close, offFlat, offTip, open, poly, rect, total, type Pt } from "./clip";

const rng = (seed: number) => () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 2 ** 32; };
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

// ---------------------------------------------------------------- trees
// Dark silhouette with one snow cap per skirt, drawn from the ground up. Every skirt is its own row:
// [foot: 0 top .. 1 lowest, reach left, reach right (mm), snow left, snow right: 0 bare .. 1 deep]
type Skirt = [foot: number, left: number, right: number, snowL: number, snowR: number];
type Tree = {
  at: [x: number, top: number, base: number], seed: number, skirts: Skirt[],
  droop?: number,     // tips below the skirt's foot, mm
  flare?: number,     // 0.5 straight sides, more: hollow, branches sweep out
  lean?: number,      // sideways per mm of height
  trunk?: number, stem?: number,   // width, visible height
  drip?: number,      // snow edge: 0 smooth .. 1 long icicles
};

const RIM = 0.19;     // dark outline between the snow on a skirt and whatever is behind the tree
const THIN = 0.085;   // half of the thinnest line or gap drawn
const LINE = 0.2;     // white contour, shows where the tree stands in the dark

function tree(A: any[], t: Tree, keep: any[]) {
  const [x, top, base] = t.at, r = rng(t.seed), { droop = 0.1, flare = 0.56, lean = 0, trunk = 0.4, stem = 0.75, drip = 0.6 } = t;
  const at = (dx: number, y: number): Pt => [x + dx + lean * (base - y), y], j = (a: number) => (r() - 0.5) * 2 * a;
  const low = base - stem, foot = (i: number) => i < 0 ? top : lerp(top, low, t.skirts[i][0]);
  const skirts = t.skirts.map((_, i) => {
    const [, l, rt, sl, sr] = t.skirts[i], yB = foot(i), prev = foot(i - 1), step = yB - prev;
    const yA = i ? prev - step * 0.45 : top, H = yB - yA, W = [l, rt], load = [sl, sr];
    const tip = [droop + j(0.1), droop + j(0.1)].map(d => yB + d);
    const edge = (k: number, f: number) => f < 0.5 ? lerp(yA, lerp(yA, tip[k], flare), f / 0.5) : lerp(lerp(yA, tip[k], flare), tip[k], (f - 0.5) / 0.5);
    const side = (k: number): Pt[] => {     // shoulder, blunt tip, needles back to the trunk
      const g = k ? 1 : -1, w = W[k], n = w > 1.1 ? 2 : 1, p: Pt[] = [at(g * w * 0.5, edge(k, 0.5)), at(g * w, tip[k])];
      for (let q = 0; q < n; q++) {
        const f = lerp(0.95, 0.12, (q + 0.45 + j(0.12)) / n), e = lerp(0.95, 0.12, (q + 1) / n), y = lerp(yB, tip[k], f);
        p.push(at(g * w * f, y - Math.min(0.32, H * 0.16) + j(0.05)), at(g * w * e, lerp(yB, tip[k], e) + 0.1 + j(0.08)));
      }
      return p;
    };
    const sil = [poly([at(0, yA), ...side(1), ...side(0).reverse()])];
    const sA = i ? prev + 0.12 : top + 0.15;    // snow starts clear of the skirt above
    const cap = (k: number): Pt[] => {         // from the peak out to the tip, back along the dripping edge
      const g = k ? 1 : -1, w = W[k], s = load[k];
      if (!s) return [at(g * 0.1, yB - 0.3)];
      const upper = (f: number) => Math.max(edge(k, f) + 0.06, lerp(sA, edge(k, 0.88) + 0.06, f / 0.88));
      const n = w > 1.1 && drip >= 0.4 ? 2 : 1, p: Pt[] = [at(g * w * 0.5, upper(0.5)), at(g * w * 0.9, tip[k] - 0.02)];
      for (let q = 0; q < n; q++) {
        const f = lerp(0.8, 0.12, (q + 0.25) / n) + j(0.03), e = lerp(0.8, 0.12, (q + 0.8) / n) + j(0.03), room = (v: number) => yB - 0.2 - upper(v);
        const deep = Math.max(0.3, room(f) * s * (1 + j(0.15))), thin = Math.max(0.2, deep * (1 - drip * 0.75) + j(0.05));
        p.push(at(g * w * f, upper(f) + deep), at(g * w * e, upper(e) + thin));
      }
      return p;
    };
    const snow = poly([at(0, sA), ...cap(1), at(0, lerp(sA, yB, (i ? 0.45 : 0.3) * Math.max(sl, sr) + 0.12)), ...cap(0).reverse()]);
    return { sil, snow };
  });
  const stump = [poly([at(-trunk / 2 - 0.2, low - 0.6), at(trunk / 2 + 0.2, low - 0.6), at(trunk / 2 + 0.25, base), at(-trunk / 2 - 0.25, base)])];
  const body = U([...stump, ...skirts.flatMap(q => q.sil)]);
  if (total(I(offFlat(body, LINE), keep)) > 0.01) console.error(`WARN tree ${x},${top} runs into a hole`);
  A = U(A, D([...offFlat(body, LINE), ...I(offTip(body, LINE), [rect(x - 1, top - 1.5, x + 1, top + 0.4)])], keep));
  // slivers of shadow left between contour and scenery
  A = U(A, D(I(close(A, 0.14), offFlat(body, 0.9)), keep));
  const light = offFlat(D(A, body), RIM);
  A = U(D(A, body), [poly([at(-trunk / 2, low - 0.02), at(trunk / 2, low - 0.02), at(trunk / 2 + 0.04, base - 0.2), at(-trunk / 2 - 0.04, base - 0.2)])]);
  for (const { sil, snow } of skirts.reverse()) A = U(D(A, sil), open(D(I([snow], sil), light), 0.13).filter((q: any) => area(q) > 0.07));
  // where the tree meets the scenery: no hairlines, no specks
  const reach = Math.max(...t.skirts.flatMap(q => [q[1], q[2]])) + 0.6, zone = [rect(x - reach, top - 0.4, x + reach, base + 0.4)];
  const speck = (q: any) => area(q) < (CL.Clipper.Area(q) > 0 ? 0.07 : 0.13) && I([CL.Clipper.Area(q) > 0 ? q : [...q].reverse()], zone).length > 0;
  const clean = open(close(A, THIN), THIN);
  return U(D(A, zone), I(clean, zone)).filter((q: any) => !speck(q));
}

// snow field behind the old small trees, then the tree goes on top
type Patch = { op: "white" | "dark", pts: number[][] };
const W = (...pts: Pt[]): Patch => ({ op: "white", pts });
const GROUND: { back: boolean, patch: Patch[] }[] = [
  { back: false, patch: [W([24.6, 64.2], [26, 64.2], [26, 65], [24.6, 65]), W([88.2, 68.8], [88.8, 67.6], [94.4, 70], [93, 72.4]), W([49.6, 76.7], [52.8, 76.4], [52.8, 82], [49.6, 82])] },
  { back: true, patch: [W([185.4, 64.2], [187.4, 64.2], [187.4, 65], [185.4, 65]), W([112.2, 70.2], [115.3, 70.2], [115.3, 75.6], [112.2, 75.6]), W([165.2, 76.25], [167.0, 75.6], [168.7, 75.0], [168.7, 81.2], [165.2, 81.2])] },
];

const TREES: Tree[] = [
  // front, left to right
  { at: [13.3, 61.5, 66.5], seed: 2, stem: 0.6, drip: 0.6, flare: 0.5, skirts: [[0.36, 0.95, 0.9, 1, 1], [0.67, 1.35, 1.4, 1, 1], [1, 1.85, 1.7, 1, 1]] },
  { at: [19.4, 51.5, 62.1], seed: 3, stem: 1, flare: 0.6, droop: 0.05, skirts: [[0.18, 0.75, 0.75, 0.7, 0.7], [0.36, 1.15, 1.3, 0.8, 0.6], [0.55, 1.6, 1.7, 0.7, 0.6], [0.77, 1.85, 1.9, 0.7, 0.6], [1, 2.2, 1.95, 0.8, 0.6]] },
  { at: [22.6, 55.4, 62.2], seed: 4, stem: 0.95, droop: 0, flare: 0.5, skirts: [[0.25, 0.6, 0.55, 0.9, 0.9], [0.5, 0.85, 0.8, 0.9, 0.9], [0.75, 1.05, 1.05, 0.9, 0.9], [1, 1.3, 1.25, 0.9, 0.9]] },
  { at: [33.4, 54, 62.5], seed: 5, stem: 1, droop: 0.05, drip: 0.8, flare: 0.6, skirts: [[0.19, 0.65, 0.8, 0.8, 0.8], [0.4, 1.3, 1.05, 0.8, 0.8], [0.6, 1.4, 1.7, 0.8, 0.7], [0.8, 2, 1.7, 0.7, 0.8], [1, 2, 2.3, 0.8, 0.6]] },
  { at: [51, 77, 81.8], seed: 6, stem: 0.6, trunk: 0.35, lean: 0.07, flare: 0.5, skirts: [[0.38, 0.95, 0.9, 1, 1], [0.69, 1.25, 1.35, 1, 0.8], [1, 1.65, 1.85, 1, 0.8]] },
  { at: [74, 60.4, 65.7], seed: 7, stem: 0.5, trunk: 0.35, flare: 0.5, skirts: [[0.3, 0.6, 0.6, 0.9, 0.9], [0.62, 0.85, 0.85, 0.9, 0.9], [1, 1.1, 1.1, 0.9, 0.9]] },
  { at: [77.6, 57.1, 68.3], seed: 8, stem: 1.05, droop: 0.1, flare: 0.62, drip: 0.8, skirts: [[0.15, 0.7, 0.6, 0.8, 0.8], [0.31, 1.1, 1.3, 0.8, 0.7], [0.48, 1.75, 1.4, 0.8, 0.7], [0.65, 1.7, 2.1, 0.8, 0.7], [0.82, 2, 1.9, 0.8, 0.7], [1, 2.1, 2.4, 0.8, 0.7]] },
  { at: [82, 61.7, 69.6], seed: 9, stem: 0.95, drip: 0.25, flare: 0.48, droop: 0, skirts: [[0.25, 0.9, 0.9, 1, 1], [0.49, 1.4, 1.3, 1, 1], [0.74, 1.75, 1.8, 1, 1], [1, 2.1, 2, 1, 1]] },
  { at: [86.5, 59.2, 69.3], seed: 10, stem: 0.95, droop: 0, skirts: [[0.18, 0.75, 0.75, 0.9, 0], [0.37, 1.15, 1.25, 0.9, 0], [0.57, 1.7, 1.6, 0.9, 0], [0.78, 1.95, 2.1, 0.9, 0], [1, 2.35, 2.4, 0.9, 0]] },
  // back, left to right
  { at: [112.4, 58.4, 67.7], seed: 11, stem: 0.95, trunk: 0.45, flare: 0.56, droop: 0, skirts: [[0.19, 0.7, 0.75, 0.7, 0.7], [0.39, 1.1, 1.1, 0.8, 0.6], [0.59, 1.35, 1.45, 0.7, 0.6], [0.8, 1.55, 1.6, 0.7, 0.6], [1, 1.65, 1.6, 0.7, 0.6]] },
  { at: [115.25, 60.6, 69], seed: 12, stem: 0.95, drip: 0.3, flare: 0.5, droop: 0, skirts: [[0.21, 0.75, 0.75, 1, 1], [0.45, 1.1, 1.1, 1, 1], [0.71, 1.4, 1.35, 1, 1], [1, 1.6, 1.5, 1, 1]] },
  { at: [113.8, 70.6, 75.2], seed: 13, stem: 0.6, trunk: 0.35, lean: -0.05, drip: 0.9, flare: 0.5, skirts: [[0.4, 0.9, 1, 1, 1], [0.72, 1.4, 1.15, 0.8, 1], [1, 1.5, 1.35, 0.8, 1]] },
  { at: [135.45, 57.1, 67.3], seed: 14, stem: 0.95, droop: 0, flare: 0.58, skirts: [[0.17, 0.75, 0.75, 0.8, 0.8], [0.36, 1.25, 1.2, 0.8, 0.6], [0.56, 1.55, 1.65, 0.7, 0.6], [0.77, 1.95, 1.8, 0.7, 0.6], [1, 2.15, 1.9, 0.8, 0.6]] },
  { at: [156.65, 55, 65.3], seed: 16, stem: 1, trunk: 0.5, droop: 0.05, drip: 0.5, skirts: [[0.16, 0.7, 0.7, 0.8, 0.8], [0.33, 1.15, 1.25, 0.8, 0.7], [0.51, 1.65, 1.5, 0.7, 0.7], [0.7, 1.8, 2, 0.7, 0.7], [1, 2.3, 2.1, 0.7, 0.7]] },
  { at: [166.9, 75.7, 80.8], seed: 17, stem: 0.55, trunk: 0.35, flare: 0.5, skirts: [[0.42, 0.85, 0.85, 1, 1], [0.71, 1.05, 1.1, 1, 1], [1, 1.4, 1.35, 1, 1]] },
  { at: [203.05, 61.9, 66.3], seed: 18, stem: 0.55, trunk: 0.35, flare: 0.5, skirts: [[0.4, 0.8, 0.85, 1, 1], [0.7, 1.1, 1.05, 1, 1], [1, 1.4, 1.45, 1, 1]] },
  { at: [208.2, 51.8, 61.9], seed: 19, stem: 0.95, drip: 0.3, flare: 0.5, droop: 0, skirts: [[0.18, 0.55, 0.55, 1, 1], [0.35, 0.8, 0.8, 1, 1], [0.52, 0.95, 0.9, 1, 1], [0.69, 1, 0.95, 1, 1], [0.85, 1.05, 0.95, 1, 1], [1, 1.1, 0.95, 1, 1]] },
];

// ---------------------------------------------------------------- snowflakes
// x, y, radius, rotation in degrees. Six plain straight spokes, square ends. Dark on the snow, white in the sky, taken from what is there.
// x, y find the old flake; move shifts the new one, away from parts placed after the art was drawn.
const FLAKES: [x: number, y: number, r: number, rot: number, move?: Pt][] = [
  // front, sky
  [3.40, 32.08, 1.6, 11], [25.77, 30.34, 1.1, 40], [39.32, 14.50, 1.2, 22], [52.89, 17.95, 1.1, 47],
  [58.48, 19.20, 1.65, 8], [65.47, 22.42, 1.15, 3], [63.44, 38.42, 1.6, 26], [69.56, 35.72, 1.15, 17],
  [80.70, 39.77, 1.55, 34], [87.42, 43.86, 1.65, 52], [82.40, 56.72, 1.2, 1],
  // front, snow
  [8.97, 64.20, 1.2, 29], [48.03, 74.64, 0.87, 15], [62.56, 74.72, 1.1, 38], [77.40, 73.04, 1.15, 50],
  [43.78, 79.10, 1.6, 19], [63.07, 80.80, 1.6, 5], [73.58, 79.88, 1.15, 55], [83.31, 83.36, 1.5, 43], [97.66, 70.75, 1.49, 28],
  // back, sky
  [118.39, 17.85, 1.15, 33, [0.5, 1.1]], [124.65, 45.27, 1.15, 12], [125.99, 27.15, 1.6, 58], [134.59, 26.62, 1, 21],
  [145.37, 36.62, 1.56, 7], [161.85, 18.56, 1.2, 36], [162.37, 31.76, 1.55, 6], [167.62, 33.52, 1.1, 14],
  [187.61, 19.16, 1.34, 49, [4.2, -1.6]], [203.67, 45.23, 1.15, 40], [206.51, 32.22, 1.6, 25],
  // back, snow
  [122.82, 74.89, 0.86, 24], [131.58, 74.74, 1.6, 13], [149.83, 72.52, 1.1, 31], [143.68, 76.42, 1.31, 54, [14.8, 3.1]],
  [153.74, 79.51, 1.55, 18], [168.63, 69.00, 1.12, 45], [191.78, 65.56, 1.06, 9], [199.26, 64.28, 1.6, 6], [206.80, 65.79, 0.96, 37],
];
// x, y, radius: round flakes, colour also taken from what is there
const DOTS: [x: number, y: number, r: number][] = [
  // front, sky
  [53.7, 26.69, 0.5], [64.58, 29.87, 0.25], [7.36, 33.61, 0.32], [15.88, 29.04, 0.4], [71.35, 10.91, 0.32], [98.23, 24.87, 0.32], [61.99, 5.27, 0.5], [40.07, 18.21, 0.25],
  [76.55, 17.68, 0.32], [45.1, 32.31, 0.25], [83.51, 53, 0.5], [15.88, 11.32, 0.4], [77.08, 40.51, 0.32], [74.79, 26.16, 0.5], [21.52, 26.2, 0.25], [32.06, 37.95, 0.32],
  [51.51, 32.18, 0.32], [88.17, 32.42, 0.25], [36.81, 30.87, 0.25], [2.1, 24.69, 0.5], [2.77, 18.07, 0.32], [69.61, 21.15, 0.25], [10.49, 27.94, 0.4], [60.09, 36.26, 0.25],
  [42.13, 11.77, 0.25], [15.33, 32.25, 0.25], [39.08, 4.02, 0.4], [59.48, 8.85, 0.4], [62.27, 20.39, 0.4], [42.65, 38.37, 0.32], [24.47, 18.93, 0.5], [27.1, 47.27, 0.4],
  [83.33, 20.62, 0.25],
  // front, snow
  [57.68, 73.15, 0.25], [77.47, 81.9, 0.32], [65.41, 76.1, 0.25], [53.53, 79.63, 0.4], [97.34, 75.51, 0.32], [59.02, 78.68, 0.48], [86.86, 71, 0.32], [2.25, 63.31, 0.48],
  [65.47, 81.84, 0.25], [75.84, 78.32, 0.25], [5.1, 65.08, 0.32], [55.68, 81.79, 0.25], [48.16, 81.94, 0.25], [90.71, 77.39, 0.4], [31.78, 65.1, 0.25], [15.72, 64.36, 0.25],
  // back, sky
  [138.39, 8.3, 0.4], [143.83, 22.02, 0.25], [173.73, 25.99, 0.32], [164.04, 17.14, 0.5], [126.77, 18.66, 0.32], [138, 20.77, 0.32], [167.86, 35.97, 0.5], [174.3, 33.02, 0.25],
  [180.3, 19.59, 0.5], [191.55, 14.62, 0.25], [158.3, 19.73, 0.5], [163.73, 7.68, 0.25], [151.09, 35.7, 0.32], [146.59, 7.49, 0.25], [170.77, 12.71, 0.25], [166.02, 13.66, 0.25],
  [202.13, 30.72, 0.25], [188.81, 24.17, 0.25], [179.33, 23.16, 0.32], [194.26, 34.53, 0.4], [155.21, 15.9, 0.25], [201.66, 50.48, 0.32], [137.85, 32.96, 0.4], [171.24, 17.31, 0.4],
  [170.13, 29.64, 0.25], [123.73, 23.33, 0.32], [196.4, 25.29, 0.25], [141.07, 4.71, 0.5], [178.88, 38.67, 0.32], [147.5, 29.76, 0.25], [185.03, 24.55, 0.32], [208.3, 41.78, 0.25],
  [128.89, 32.89, 0.25], [125.95, 21.52, 0.32],
  // back, snow
  [127.12, 83.29, 0.25], [160.28, 74.91, 0.25], [161.53, 80.32, 0.32], [151.69, 71.4, 0.32], [163.66, 78.42, 0.32], [115.94, 73.19, 0.32], [128.83, 80.47, 0.25], [165.3, 74.07, 0.25],
  [145.49, 74.3, 0.48], [151.34, 78.21, 0.48], [169.04, 72.54, 0.32], [157.18, 72.88, 0.25], [158.08, 69.38, 0.25], [164.52, 81.09, 0.32], [205.62, 63.46, 0.48], [138.44, 71.29, 0.32],
];
const AIR = 0.3;   // from a flake to anything else

function flake(x: number, y: number, R: number, rot: number, w: number) {
  return U(Array.from({ length: 6 }, (_, i) => {
    const a = (rot + i * 60) * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), h = w / 2;
    return poly([[0, -h], [R, -h], [R, h], [0, h]].map(([u, t]) => [x + u * c - t * s, y + u * s + t * c]));
  }));
}

function flakes(A: any[], keep: any[], mine: (x: number) => boolean) {
  const old = (q: any[], x: number, y: number) => {
    const xs = q.map(p => p.X / 1000), ys = q.map(p => p.Y / 1000), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    return x1 - x0 < 3 && y1 - y0 < 3 && Math.hypot((x0 + x1) / 2 - x, (y0 + y1) / 2 - y) < 0.3;
  };
  for (const [x0, y0, r, rot, [dx, dy] = [0, 0]] of FLAKES.filter(q => mine(q[0]))) {
    const x = x0 + dx, y = y0 + dy, ring = A.find((q: any) => old(q, x0, y0));
    if (!ring) { console.error(`WARN no flake to replace at ${x0},${y0}`); continue; }
    const white = CL.Clipper.Area(ring) > 0;
    A = A.filter((q: any) => q !== ring);
    let air = Infinity;
    for (const q of [...A, ...keep]) q.forEach((p: any, i: number) => {
      const o = q[(i + 1) % q.length], u = o.X - p.X, v = o.Y - p.Y, t = Math.max(0, Math.min(1, ((x * 1000 - p.X) * u + (y * 1000 - p.Y) * v) / (u * u + v * v || 1)));
      air = Math.min(air, Math.hypot(p.X + t * u - x * 1000, p.Y + t * v - y * 1000) / 1000);
    });
    const R = Math.min(r, air - AIR);
    if (R < r - 0.005) console.error(`flake ${x},${y}: radius ${r} -> ${R.toFixed(2)}`);
    const f = flake(x, y, R, rot, R > 1.3 ? 0.29 : 0.25);
    A = white ? U(A, f) : D(A, f);
  }
  return A;
}

// holes: no tree contour there. Returns the finished art and the metal blades
export function decorate(A: any[], back: boolean, holes: any[]) {
  const mine = (x: number) => (x >= 105) === back, { art, metal } = range(A, back);
  A = art;
  for (const g of GROUND) if (g.back === back) for (const p of g.patch) A = p.op === "white" ? U(A, [poly(p.pts)]) : D(A, [poly(p.pts)]);
  for (const t of TREES) if (mine(t.at[0])) A = tree(A, t, holes);
  if (back) A = cabin(A);
  A = flakes(A, holes, mine);
  for (const [x, y, r] of DOTS) if (mine(x)) {
    const dot = [circle(x, y, r, 48)], sky = total(I(dot, A)) < total(dot) / 2;
    A = sky ? U(A, dot) : D(A, dot);
  }
  return { art: A, metal };
}
