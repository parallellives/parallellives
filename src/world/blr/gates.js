// The gates of the other technology parks, where the roads into them leave the main road on the map: lanes in and out with barriers, security, the way in for visitors on foot, a board with
// the companies, the compound wall on both sides, autos waiting outside. In the numbers here u runs across the road (plus is the left of somebody driving in, the lane in), v into the campus.
import { L } from '../../engine/mesher.js';
import { hex as c } from '../../engine/util.js';
import * as F from './things.js';
import { FIRMS } from '../../../content/places/bengaluru/firms.js';
const PI = Math.PI, SLAB = c(0xd2ccc0), DARK = c(0x3a4046), AUTO = [.12, .5, .22];
const GATES = [
  { id: 'manyata-gate', x: 2653, z: -7765, d: [-.015, -1], in: [10, 15.2], out: [-15, -9.8], isle: [-7.6, 7.6], name: 'MANYATA TECH PARK', kn: 'ಮಾನ್ಯತಾ ಟೆಕ್ ಪಾರ್ಕ್', wall: c(0xcdbfa6), roof: c(0xf0eee8), under: c(0xb98a5c), ink: ['#ece8df', '#1d4b6b'], first: 3 },
  { id: 'ecospace-gate', x: 9374, z: 4925, d: [.162, .987], in: [2.2, 8.7], out: [-8.7, -2.2], isle: [-1.75, 1.75], name: 'ECOSPACE', kn: 'ಇಕೋಸ್ಪೇಸ್', wall: c(0x8f6a50), roof: c(0xd9dcda), under: c(0xa9764a), ink: ['#d9dcda', '#2b6a3c'], first: 9 },
];
function* gate(S, G) {
  const yaw = Math.atan2(G.d[0], G.d[1]), o = F.loc(S, G.x, G.z, yaw), { B, at } = o, a = G.out[0] - .9, b = G.in[1] + .9, H = 5.8, list = [...S.streets(G.x, G.z, 90)], hs = S.houses(G.x, G.z, 120), foot = G.isle ? a - 5.6 : b + 6.2, lo = Math.min(a, foot) - .8, hi = Math.max(b, foot) + .8;
  // paving, posts, roof
  S.area([...at(lo - 1, -9), ...at(hi + 1, -9), ...at(hi + 1, 9), ...at(lo - 1, 9)], L.slabs, SLAB); const post = (u0, u1, v0, v1, h) => { B(u0, 0, v0, u1, h, v1, L.ashlar, G.wall); o.solid(u0, v0, u1, v1, h); };
  post(a - 1.1, a, -3, 3, H); post(b, b + 1.1, -3, 3, H); if (G.isle) for (const u of [G.isle[0] + .1, G.isle[1] - .7]) for (const v of [-3, 2.4]) post(u, u + .6, v, v + .6, H); B(a - 2.2, H, -4.2, b + 2.2, H + 1.7, 4.2, L.cladding, G.roof, 'b'); B(a - 2.2, H - .04, -4.2, b + 2.2, H, 4.2, L.planks, G.under, 't'); B(a - 2.5, H + 1.7, -4.5, b + 2.5, H + 1.86, 4.5, L.concrete, c(0xd8d5cc), '');
  for (let u = a + .6; u < b; u += 3.2) { B(u - .6, H - .08, -.1, u + .6, H - .04, .1, L.glow, c(0xfff2dc), 't'); } for (const u of [(G.in[0] + G.in[1]) / 2, (G.out[0] + G.out[1]) / 2]) { const p = at(u, 0); S.lamp(p[0], H - .5, p[1], [3, 2.8, 2.4], 16); } yield;
  const w = Math.min(b - a - .5, G.name.length * .86); for (const s of [-1, 1]) { o.board({ text: G.name, w, h: Math.min(.95, w / G.name.length * 1.5), colours: G.ink, font: 'round', lit: .5, max: 1024 }, (a + b) / 2, H + .62, s * 4.27, s < 0 ? PI : 0); if (s < 0) o.board({ text: G.kn, w: Math.min(w * .7, G.kn.length * .5), h: .46, colours: [G.ink[0], '#7a2c18'], font: 'kannada', lit: .5 }, (a + b) / 2, H + 1.38, -4.27, PI); }
  // barriers, kept up for whoever may pass (content/activities/around.js)
  const boom = (u, v, dir, len) => { const p = at(u, v), m = at(u + dir * len / 2, v); B(u - .18, 0, v - .18, u + .18, 1.05, v + .18, L.metal, c(0xd8a020)); o.solid(u - .18, v - .18, u + .18, v + .18, 1.05); S.add('booms', { x: p[0], z: p[1], y: .92, a: Math.atan2(-o.f[3] * dir, o.f[2] * dir), len, o: 0, c: m }); }; const lane = q => q[1] - q[0];
  if (G.isle) { boom(G.in[0] - .35, -2, 1, lane(G.in)); boom(G.out[1] + .35, 2, -1, lane(G.out)); } else { boom(G.in[1] + .35, -2, -1, lane(G.in)); boom(G.out[0] - .35, 2, 1, lane(G.out)); } yield;
  // the island between the lanes, with security; or its cabin beside the road
  if (G.isle) { const [i0, i1] = G.isle, wide = i1 - i0 > 6; B(i0, 0, -7, i1, .18, 7, L.concrete, c(0xb9b5ab)); for (let q = 0; q < 14; q++) for (const u of [i0 - .04, i1]) B(u, 0, -7 + q, u + .05, .19, -6 + q, L.paint, c(q % 2 ? 0x26262a : 0xe8b81a)); F.cabin(S, ...at(wide ? i1 - 2.4 : 0, -.2), yaw, 2.6, 2.2, 'SECURITY'); if (wide) { F.cabin(S, ...at(i0 + 2.4, -.2), yaw, 2.6, 2.2, 'EXIT'); for (const [s, v] of [[-1, -5.6], [1, 5.6]]) { F.planted(S, ...at(i0 + 1.2, v), ...at(i1 - 1.2, v), .8); void s; } } } else F.cabin(S, ...at(b + 2.7, -1), yaw, 2.6, 2.2, 'SECURITY'); yield;
  // on foot: turnstiles, the desk for visitors
  { const s = G.isle ? -1 : 1, u0 = G.isle ? a - 1.1 : b + 4.2; for (const k of [0, 1]) { const p = at(u0 + s * (.9 + k * 1.3), 1.6); F.turnstile(S, p[0], p[1], yaw); } if (G.isle) F.cabin(S, ...at(u0 - 4.6, -.6), yaw, 2.8, 2.2, 'VISITOR PASS'); for (const [u, v] of [[G.in[1] - .3, -8], [G.out[0] + .3, 8]]) S.put('cone', ...at(u, v)); for (const u of [a - 1.6, b + 1.6]) for (const v of [-6.5, 6.5]) if (S.gap(list, ...at(u, v)) > .4) S.put('areca', ...at(u, v), 0, 1.2); } yield;
  // who is here: a board with the companies, seen from the road
  { const n = 6, u = b + 4.4, v = -7.4, p = at(u, v); if (S.gap(list, ...p) > .8 && !S.inHouse(hs, ...p, 1)) { B(u - 1.5, 0, v - .12, u + 1.5, 4.5, v + .12, L.cladding, DARK); o.solid(u - 1.5, v - .12, u + 1.5, v + .12, 4.5); o.board({ text: 'COMPANIES', w: 2.7, h: .42, colours: ['#3a4046', '#f4efe2'], font: 'round', lit: .4 }, u, 4.1, v - .15, PI); for (let i = 0; i < n; i++) { const f = FIRMS[(G.first + i) % FIRMS.length]; o.board({ text: f.name, w: 2.7, h: .5, colours: f.colours, font: f.font, lit: .4 }, u, 3.52 - i * .56, v - .15, PI); } } } yield;
  // the wall around it, where neither a street nor a house is in its way
  for (const s of [-1, 1]) { const u0 = s < 0 ? lo - (G.isle ? 1.6 : 0) : hi + (G.isle ? 0 : 1); for (let i = 0; i < 16; i++) { const x0 = u0 + s * i * 3.5, x1 = x0 + s * 3.5, m = at((x0 + x1) / 2, 0); if (S.gap(list, ...m) < 2.4 || S.inHouse(hs, ...m, 2.2)) { if (i > 1) break; continue; } const l = Math.min(x0, x1), r = Math.max(x0, x1); B(l, 0, -.14, r, 2.1, .14, L.plaster, G.wall); B(l, 2.1, -.2, r, 2.2, .2, L.concrete, c(0xd8d5cc), ''); B(l - .2, 0, -.22, l + .2, 2.45, .22, L.ashlar, G.wall); o.solid(l, -.2, r, .2, 2.2); if (i % 2) { const q = at((x0 + x1) / 2, .9); if (S.free(q[0], q[1], .5)) S.put('hedge', q[0], q[1], yaw, .8); } } yield; }
  // autos waiting outside for whoever comes out
  let n = 0; for (let i = 0; i < 6 && n < 3; i++) { const p = at(G.out[0] - 2.2, -11 - i * 3.6); if (S.gap(list, ...p) < .9 || S.inHouse(hs, ...p, 1.6) || !S.free(p[0], p[1], 1.2)) continue; S.park('auto', p[0], p[1], yaw + PI, AUTO); n++; }
}
// no trees of the map in the lanes, under the roof or right in front of the name
export const CLEAR = GATES.flatMap(G => [-15, -5, 5, 15].flatMap(u => [-16, -6, 5].map(v => [G.x + G.d[1] * u + G.d[0] * v, G.z - G.d[0] * u + G.d[1] * v, 6])));
export const PARKS = GATES.map(G => ({ id: G.id, x: G.x, z: G.z, build: S => gate(S, G) }));
