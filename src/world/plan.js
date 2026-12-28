// Turns content/map.js into roads, crossings, blocks and building lots. No rendering here, so people and traffic use it too.
import { rng, smooth as sm } from '../engine/util.js';
import { MAP, DISTRICTS, PLACES } from '../../content/map.js';
import { AIRPORTS } from '../../content/airports.js';
// somewhere else than in this city: the place that answers the questions about the ground instead (src/world/live.js)
let far = null; export const setPlace = p => { far = p; }, elsewhere = () => far;
export const VX = MAP.avenues.map(a => a.x), HZ = MAP.streets.map(s => s.z), VN = MAP.avenues.map(a => a.name), HN = MAP.streets.map(s => s.name);
export const NV = VX.length, NH = HZ.length, vHalf = i => MAP.avenues[i].half, hHalf = j => MAP.streets[j].half;
export const SW = 4.4, KERB = .14, WATER_Y = -2.1;                              // pavement width and height, sea level
export const NAMES_Y = 3.86; // how high the street names hang, on top of the traffic light posts
export const DIST = MAP.blocks.map(r => r.trim().split(/\s+/));
const gone = new Set(); DIST.forEach((r, j) => r.forEach((d, i) => { if (d === 'park' && r[i + 1] === 'park') gone.add((i + 1) + ',' + j); }));
export const hasV = (i, j) => j >= 0 && j < NH - 1 && !gone.has(i + ',' + j);    // is there road along avenue i between streets j and j+1
export const EDGE = { x0: VX[0] - vHalf(0), x1: VX[NV - 1] + vHalf(NV - 1), z0: HZ[0] - hHalf(0), z1: HZ[NH - 1] + hHalf(NH - 1) };
export const ISLE = { x0: EDGE.x0 - 25, x1: EDGE.x1 + 25, z0: EDGE.z0 - 36, z1: EDGE.z1 + 21 }, BEACH = { x0: ISLE.x0 + 19, x1: ISLE.x1 - 19, z0: ISLE.z1, z1: ISLE.z1 + MAP.beach };
export const PIER = { x0: MAP.pier.x - MAP.pier.half, x1: MAP.pier.x + MAP.pier.half, z0: ISLE.z1 - 8, z1: ISLE.z1 - 8 + MAP.pier.length };
export const AIR = AIRPORTS.miami.land, WAY = AIRPORTS.miami.road, overWay = (x, z) => x < ISLE.x0 && x > AIR.x1 - 1 && Math.abs(z - WAY.z) < WAY.half, atAir = (x, z) => x > AIR.x0 && x < AIR.x1 && z > AIR.z0 && z < AIR.z1; // the airport on its own island, and the road over the water that leads there
export const BLOCKS = [];
DIST.forEach((row, j) => { for (let i = 0; i < row.length; i++) {
  const d = row[i]; let i1 = i + 1; while (gone.has(i1 + ',' + j)) i1++;
  const k = { x0: VX[i] + vHalf(i), x1: VX[i1] - vHalf(i1), z0: HZ[j] + hHalf(j), z1: HZ[j + 1] - hHalf(j + 1) };   // kerb line
  BLOCKS.push({ i, i1, j, d, D: DISTRICTS[d], k, b: { x0: k.x0 + SW, x1: k.x1 - SW, z0: k.z0 + SW, z1: k.z1 - SW }, id: BLOCKS.length }); i = i1 - 1;
} });
export const blockAt = (x, z) => far ? far.blockAt(x, z) : BLOCKS.find(b => x > b.k.x0 && x < b.k.x1 && z > b.k.z0 && z < b.k.z1);
export const onPier = (x, z) => far ? far.onPier(x, z) : z > PIER.z0 && z < PIER.z1 && x > PIER.x0 && x < PIER.x1;
export function streetAt(x, z) { if (far) return far.streetAt(x, z); if (x < ISLE.x0 - 1) return atAir(x, z) ? 'Airport Road' : overWay(x, z) ? 'Airport Causeway' : ''; if ((z > BEACH.z1 + 12 || x > ISLE.x1 + 12 || z < ISLE.z0 - 12) && !onPier(x, z)) return ''; let best = 1e9, n = ''; VX.forEach((v, i) => { const d = Math.abs(x - v) - vHalf(i); if (d < best) { best = d; n = VN[i]; } }); HZ.forEach((v, i) => { const d = Math.abs(z - v) - hHalf(i); if (d < best) { best = d; n = HN[i]; } }); return n; }
export function place(x, z) {
  if (far) return far.place(x, z);
  if (x < ISLE.x0 - 1) return atAir(x, z) ? AIRPORTS.miami.name[0] : overWay(x, z) ? 'Airport Causeway' : 'Calder Bay'; if (z > ISLE.z1 + 2 && onPier(x, z)) return 'Calder Pier'; if (z > BEACH.z1 + 12 || z > BEACH.z0 && (x < BEACH.x0 - 6 || x > BEACH.x1 + 6)) return 'Calder Bay'; if (z > BEACH.z0) return 'Town Beach'; if (z > EDGE.z1) return 'Seafront Promenade'; if (x < EDGE.x0 || x > EDGE.x1 || z < EDGE.z0) return 'Shore Walk';
  const b = blockAt(x, z); return b ? b.D.name : streetAt(x, z);
}
// height of the ground under a point; steep places the player cannot stand on return -6
export function groundY(x, z, y) {
  if (far) return far.groundY(x, z, y);
  if (onPier(x, z)) return KERB; if (x < ISLE.x0) return atAir(x, z) ? 0 : overWay(x, z) ? KERB * sm(ISLE.x0 - 22, ISLE.x0 - 1, x) : -6;
  if (z > BEACH.z0) return x < BEACH.x0 || x > BEACH.x1 ? -6 : KERB - .55 * sm(BEACH.z0, BEACH.z0 + 3, z) - 3.4 * sm(BEACH.z0 + 4, BEACH.z1 + 10, z);
  if (x < ISLE.x0 || x > ISLE.x1 || z < ISLE.z0) return -6; if (x < EDGE.x0 || x > EDGE.x1 || z < EDGE.z0 || z > EDGE.z1) return KERB;
  let road = 0; for (let i = 0; i < NV; i++) { const d = Math.abs(x - VX[i]) - vHalf(i); if (d < 0) { const j = HZ.findIndex((h, q) => z >= h && z < (HZ[q + 1] ?? 1e9)); if (j < 0 || j === NH - 1 || hasV(i, j) || z - HZ[j] < hHalf(j) || HZ[j + 1] - z < hHalf(j + 1)) road = Math.max(road, sm(0, .35, -d)); } }
  for (let j = 0; j < NH; j++) { const d = Math.abs(z - HZ[j]) - hHalf(j); if (d < 0) road = Math.max(road, sm(0, .35, -d)); }
  return KERB * (1 - road);
}
export const NODES = []; // crossings
for (let j = 0; j < NH; j++) for (let i = 0; i < NV; i++) { const arms = { n: hasV(i, j - 1), s: hasV(i, j), w: i > 0, e: i < NV - 1 }; const n = Object.values(arms).filter(Boolean).length; NODES.push({ i, j, x: VX[i], z: HZ[j], hv: vHalf(i), hh: hHalf(j), arms, n, signal: n >= 3, off: ((i * 7 + j * 13) % 10) / 10 }); }
export const node = (i, j) => i < 0 || j < 0 || i >= NV || j >= NH ? null : NODES[j * NV + i];

// ---- lots -------------------------------------------------------------------
export const LOTS = [], LANES = [];   // LANES: pedestrian lanes inside blocks
const split = (a, b, w, r) => { const n = Math.max(1, Math.round((b - a) / r.r(w[0], w[1]))), q = Array.from({ length: n }, () => 1 + r.r(-.18, .18)), s = q.reduce((p, c) => p + c, 0); let x = a; return q.map(k => { const o = [x, x + k / s * (b - a)]; x = o[1]; return o; }); };
const ends = (l, i) => (i === 0 ? 'w' : '') + (i === l.length - 1 ? 'e' : '');
// open: the sides that face open air, main side first
const add = (B, x0, z0, x1, z1, open, r, o = {}) => LOTS.push({ x0, z0, x1, z1, open, style: o.style || r.pick(B.D.styles), floors: o.floors || r.i(...B.D.floors), seed: r.i(1, 1e6), d: B.d, block: B.id, ...o });
export const LAYOUTS = {
  ring(B, R, r) { const { width: W, depth: D } = B.D, d = () => r.r(D[0], D[1]), nx = split(R.x0, R.x1, W, r), sx = split(R.x0, R.x1, W, r);
    const top = nx.map(([a, b], i) => { const e = d(); add(B, a, R.z0, b, R.z0 + e, 'n' + ends(nx, i) + 's', r); return e; }), bot = sx.map(([a, b], i) => { const e = d(); add(B, a, R.z1 - e, b, R.z1, 's' + ends(sx, i) + 'n', r); return e; });
    for (const [a, b] of split(R.z0 + top[0], R.z1 - bot[0], W, r)) add(B, R.x0, a, R.x0 + d(), b, 'we', r); for (const [a, b] of split(R.z0 + top.at(-1), R.z1 - bot.at(-1), W, r)) add(B, R.x1 - d(), a, R.x1, b, 'ew', r); },
  lanes(B, R, r) { const m = (R.z0 + R.z1) / 2, h = (B.D.lane || 7) / 2, W = B.D.width; LANES.push({ x0: B.k.x0, x1: B.k.x1, z0: m - h, z1: m + h, b: B.id, n: ['Cooper’s Lane', 'Lamplighter’s Lane', 'Sailmaker’s Lane', 'Candle Lane'][B.j % 4] });
    for (const [a, b] of [[R.z0, m - h], [m + h, R.z1]]) { const mid = (a + b) / 2, xs = split(R.x0, R.x1, W, r), ys = split(R.x0, R.x1, W, r); xs.forEach(([p, q], i) => add(B, p, a, q, mid, 'n' + ends(xs, i), r)); ys.forEach(([p, q], i) => add(B, p, mid, q, b, 's' + ends(ys, i), r)); } },
  towers(B, R, r) { const m = (R.x0 + R.x1) / 2, n = (R.z0 + R.z1) / 2, g = 4; add(B, R.x0, R.z0, m - g, n - g + 6, 'nsew', r, { podium: 2 }); add(B, m + g, R.z0, R.x1, n - g, 'nsew', r, { podium: 2 }); add(B, R.x0, n + g + 6, m - g - 6, R.z1, 'snew', r, { podium: 1 }); add(B, m + g - 6, n + g, R.x1, R.z1, 'snew', r, { podium: 3 }); },
  slabs(B, R, r) { const n = split(R.x0, R.x1, B.D.width, r), s = split(R.x0, R.x1, B.D.width, r), m = (R.z0 + R.z1) / 2; n.forEach(([a, b], i) => add(B, a, R.z0, b, m - 5, 'ns' + ends(n, i), r, { podium: 1 })); s.forEach(([a, b], i) => add(B, a, m + 5, b, R.z1, 'sn' + ends(s, i), r, { podium: 1 })); },
  plaza(B, R, r) { add(B, R.x0 + 40, R.z0, R.x1, R.z0 + 24, 'nsew', r, { floors: 13, style: 'stone', screen: 's' }); add(B, R.x1 - 24, R.z0 + 30, R.x1, R.z1, 'ewns', r, { floors: 24, style: 'glass', screen: 'w' }); add(B, R.x0, R.z0, R.x0 + 34, R.z0 + 20, 'nsew', r, { floors: 7, style: 'concrete', screen: 's' }); },
  park() { },
};
for (const B of BLOCKS) LAYOUTS[B.D.layout](B, B.b, rng(B.id * 97 + 11));
export const ROOMS = [];
for (const p of PLACES) { const c = LOTS.filter(l => l.d === p.district && l.open.includes(p.side) && !l.room && l.x1 - l.x0 > 7 && l.z1 - l.z0 > 7).sort((a, b) => Math.hypot((a.x0 + a.x1) / 2 - p.near[0], (a.z0 + a.z1) / 2 - p.near[1]) - Math.hypot((b.x0 + b.x1) / 2 - p.near[0], (b.z0 + b.z1) / 2 - p.near[1]))[0]; if (!c) { console.warn('no building for', p.name); continue; } c.room = { ...p }; if (p.style) c.style = p.style; if (p.floors) c.floors = p.floors; ROOMS.push(c); }
export const roomLot = kind => ROOMS.find(l => l.room.kind === kind);
