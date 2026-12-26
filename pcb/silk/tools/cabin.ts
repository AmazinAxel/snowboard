// Log cabin on the back face, drawn on one grid: log rows, windows and door share the same courses. mm, back view.
import { D, FINE, I, U, offFlat, poly, rect as box, type Pt } from "./clip";
import { BACK_X } from "./mountains";

const P = (...p: Pt[]) => poly(p.map(([x, y]) => [x + BACK_X, y]));
const R = (x0: number, y0: number, x1: number, y1: number) => box(x0 + BACK_X, y0, x1 + BACK_X, y1);
const LOG = 0.36, GAP = 0.2, STEP = LOG + GAP, FOOT = 68.14;   // white log, dark joint; the lowest log ends at FOOT, on the ground line
const row = (k: number) => FOOT - LOG - k * STEP;              // top of log k, counted from the ground
const MID = 11.6, HALF = 3.4;                                  // front wall
const WING: Pt = [MID + HALF + GAP, 21.2];                     // side wall
const APEX = 59.4, EAVE = 64.75, REACH = 4.3, SNOW = 1;        // front gable roof, thickness of the snow on it
const RIDGE = 59.95, RIDGE_X = 18.6, WING_X = 22, LIP = FOOT - 5 * STEP;    // side roof
const EVEN = FINE;                                             // dark outline around the house

export function cabin(A: any[]) {
  const slope = (EAVE - APEX) / REACH;
  // everything below or above a line parallel to the gable roof, d under its top edge
  const under = (d: number) => [P([MID, APEX + d], [MID + 9, APEX + d + 9 * slope], [MID + 9, 75], [MID - 9, 75], [MID - 9, APEX + d + 9 * slope])];
  const log = (k: number, x0: number, x1: number) => R(x0, row(k), x1, row(k) + LOG);
  const snow = [P([MID, APEX], [MID + REACH, EAVE], [MID + REACH - 0.35, EAVE + 0.5], [MID, APEX + SNOW], [MID - REACH + 0.35, EAVE + 0.5], [MID - REACH, EAVE])];
  const wingSnow = [P([MID, RIDGE], [RIDGE_X, RIDGE], [WING_X, LIP - 0.4], [WING_X - 0.35, LIP], [MID, LIP])];   // its lower edge = a joint of the logs

  // side wall and roof, then the front with its gable over them: every course runs the full width
  let house: any[] = [...wingSnow];
  for (let k = 0; k < 5; k++) house.push(log(k, WING[0], WING[1]));
  const wall = U([...snow, ...I([R(MID - HALF, APEX, MID + HALF, FOOT)], under(SNOW)), P([MID, APEX], [MID + HALF, APEX + HALF * slope], [MID - HALF, APEX + HALF * slope])]);
  house = D(U(house), offFlat(wall, GAP));                       // one joint wide all along the gable
  const front: any[] = [], tip = Math.floor((FOOT - APEX - SNOW - 0.82) / STEP);   // from here up one solid triangle
  for (let k = 0; k <= tip; k++) front.push(...I([k < tip ? log(k, MID - HALF, MID + HALF + (k === 5 ? 1 : 0)) : R(MID - HALF, APEX, MID + HALF, row(k) + LOG)], under(SNOW + 0.32)));
  // course 5 runs on to the roof on the right: no dark corner under the eave
  house = U(house, [...front, ...snow]);

  // white frame and bars around dark panes, k0..k1 = the courses it replaces
  const window = (cx: number, w: number, k0: number, k1: number) => {
    const x0 = cx - w / 2, x1 = cx + w / 2, y0 = row(k1), y1 = row(k0) + LOG, f = 0.2, cy = (y0 + y1) / 2;
    house = D(house, [R(x0 - GAP, y0 - GAP, x1 + GAP, y1 + GAP)]);
    house = U(house, D([R(x0, y0, x1, y1)], [R(x0 + f, y0 + f, x1 - f, y1 - f)]));
    house = U(house, [R(cx - 0.09, y0, cx + 0.09, y1), R(x0, cy - 0.09, x1, cy + 0.09)]);
  };
  const door = 0.9, top = row(4);                                // frame starts at the top of course 4
  house = D(house, [R(MID - door - GAP, top - GAP, MID + door + GAP, FOOT)]);
  house = D(U(house, [R(MID - door, top, MID + door, FOOT)]), [R(MID - door + 0.2, top + 0.2, MID + door - 0.2, FOOT)]);
  house = D(U(house, [R(MID - door + 0.4, top + 0.4, MID + door - 0.4, FOOT)]), [R(MID - 0.26, top + 0.62, MID + 0.26, top + 1.14), R(MID + 0.06, top + 1.56, MID + 0.3, top + 1.8)]);
  const side = (HALF + door + GAP) / 2;                          // centred between door and wall end
  window(MID - side, 1.3, 1, 3); window(MID + side, 1.3, 1, 3);
  const w = 1.5, free = (WING[1] - WING[0] - 2 * w) / 3;         // evenly spaced
  window(WING[0] + free + w / 2, w, 1, 3); window(WING[1] - free - w / 2, w, 1, 3);
  window(MID, 1.1, 7, 8);

  // chimney: snow cap, staggered brick courses, stands on the side roof
  const c0 = 16.4, c1 = 18.4, cTop = 57.9, n = 4, brick = 0.52, foot = cTop + n * brick + (n - 1) * GAP;
  house = D(house, [R(c0 - GAP, 57, c1 + GAP, foot + GAP)]);
  house.push(P([c0 - GAP, cTop - GAP], [c0 - GAP, cTop - 0.5], [c0 + 0.1, cTop - 0.77], [c1 - 0.1, cTop - 0.77], [c1 + GAP, cTop - 0.5], [c1 + GAP, cTop - GAP]));
  for (let k = 0; k < n; k++) {
    const y = cTop + k * (brick + GAP), e = [c0, ...(k % 2 ? [0.5] : [0.27, 0.73]).flatMap(f => [c0 + f * (c1 - c0) - GAP / 2, c0 + f * (c1 - c0) + GAP / 2]), c1];
    for (let i = 0; i < e.length; i += 2) house.push(R(e[i], y, e[i + 1], y + brick));
  }

  // one even dark outline, nothing behind the house touches it
  const body = U([...snow, ...wingSnow, R(MID - HALF, 64, WING[1], FOOT), P([MID, APEX], [MID + REACH, EAVE], [MID - REACH, EAVE]), R(c0 - GAP, cTop - 0.77, c1 + GAP, foot)]);
  return U(D(A, offFlat(body, EVEN)), house);
}
