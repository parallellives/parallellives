// The gates of an office that open for an ID card: lanes between steel posts, with two leaves that slide away. What they do: content/activities/security.js
import { L } from '../src/engine/mesher.js';
import { hex as c } from '../src/engine/util.js';
const LANE = .96, POST = .16, STEEL = c(0xc4c8cc), DARK = c(0x23272b), BLUE = [70, 140, 235];
export const width = n => n * LANE + (n + 1) * POST;
// n lanes in a line. dir: 'u' the line runs from wall to wall, 'v' from front to back; at: where; mid: the middle of the lanes; inw: 1 or -1, which side of the line is the office
export function lanes(k, dir, at, mid, n, inw, who) {
  const a0 = mid - width(n) / 2, U = dir === 'u', q = d => at + inw * d, B = (p0, y0, d0, p1, y1, d1, la, col, sk = '') => { const e = Math.min(q(d0), q(d1)), f = Math.max(q(d0), q(d1)); U ? k.box(p0, y0, e, p1, y1, f, la, col, sk) : k.box(e, y0, p0, f, y1, p1, la, col, sk); }, S = (p0, d0, p1, d1, h) => { const e = Math.min(q(d0), q(d1)), f = Math.max(q(d0), q(d1)); return U ? k.solid(p0, e, p1, f, h) : k.solid(e, p0, f, p1, h); }, P = (p, d) => U ? k.P(p, q(d)) : k.P(q(d), p);
  const o = P(mid, 0), way = (p, d) => { const r = P(mid + p, d); return [r[0] - o[0], r[1] - o[1]]; }, along = way(1, 0), into = way(0, 1), a = Math.atan2(-along[1], along[0]), right = along[0] * -into[1] + along[1] * into[0] > 0 ? 1 : 0, L0 = (k.R.ids ??= []);
  for (let i = 0; i <= n; i++) { const x = a0 + i * (LANE + POST); B(x, 0, -.6, x + POST, .98, .6, L.steel, STEEL); B(x - .008, .98, -.61, x + POST + .008, 1.02, .61, L.smooth, DARK); for (const d of [-.6, .6]) B(x + .05, .12, d, x + POST - .05, .9, d + Math.sign(d) * .004, L.neon, BLUE); S(x, -.6, x + POST, .6, 1.4); }
  for (let i = 0; i < n; i++) {
    const x0 = a0 + i * (LANE + POST) + POST, x1 = x0 + LANE, rd = (right ? x1 : x0 - POST) + POST / 2, y = k.y; B(rd - .055, 1.02, -.52, rd + .055, 1.05, -.34, L.smooth, [16, 17, 19]);
    const leaf = () => ({ x: 0, y: y + .22, z: 0, a, w: LANE / 2 - .01, h: .8, t: .025, col: [.62, .77, .9] }), at0 = P(rd - .035, -.43), lamp = { x: at0[0], y: y + 1.041, z: at0[1], a, w: .07, h: .012, t: .11, col: [.8, .12, .1] };
    L0.push({ c: P((x0 + x1) / 2, 0), e: along, n: into, y, o: 0, who, ends: [P(x0, 0), P(x1, 0)], leaves: [leaf(), leaf()], lamp, read: P(rd, -.43), solid: S(x0, -.04, x1, .04, 1.4) });
  }
}
// a rail of glass at the height of the gates, from p to q along a wall-to-wall line
export function rail(k, v, p, q) { if (q - p < .1) return; const n = Math.max(1, Math.round((q - p) / 1.5)), w = (q - p) / n; for (let i = 0; i <= n; i++) k.box(p + i * w - .025, 0, v - .025, p + i * w + .025, 1.12, v + .025, L.steel, STEEL, ''); k.box(p, 1.08, v - .02, q, 1.115, v + .02, L.steel, STEEL, ''); k.box(p, .06, v - .015, q, .1, v + .015, L.steel, STEEL, ''); const G = (u, y) => { const [x, z] = k.P(u, v); return [x, k.y + y, z]; }; (k.R.glass ??= []).push([G(p, .1), G(q, .1), G(q, 1.08), G(p, 1.08)]); k.solid(p, v - .05, q, v + .05, 1.4); }
const SIGN = { sub: 'ID CARD · ಗುರುತಿನ ಚೀಟಿ', colours: ['#1d3f9a', '#ffffff', '#cfe0ff'], font: 'kannada', lit: .5, w: 1.7, h: .42 };
// hung over the gates: whose they are, to be read from both sides
const TWO = { seoul: { sub: 'ID CARD · 사원증을 대 주세요', font: 'plain' } }; // the second line in the language of the place
export function sign(k, dir, at, mid, y, text, place) { for (const s of [-1, 1]) { const p = dir === 'u' ? k.P(mid, at + s * .046) : k.P(at + s * .046, mid); (k.R.writing ??= []).push({ o: { text, ...SIGN, ...TWO[place] }, at: [p[0], k.y + y, p[1]], n: k.yaw(dir === 'u' ? (s > 0 ? 0 : Math.PI) : s * Math.PI / 2) }); } const w = .87, h = .23; dir === 'u' ? k.box(mid - w, y - h, at - .04, mid + w, y + h, at + .04, L.smooth, DARK, '') : k.box(at - .04, y - h, mid - w, at + .04, y + h, mid + w, L.smooth, DARK, ''); }
// for a floor of a tower whose tenant wants to see an ID: the lifts and stairs stand behind glass, and the way out of there goes through the gates. In towers.js as { after: landing(name) }; text: what is written over the gates, if not the name.
// With a reception on the floor (labs.js, it says where) the gates are in there; otherwise there is one to each side of the lifts
export const landing = (who, text = who) => (house, F, k) => {
  const C = house.core, v0 = C.v0 - k.dv, fr = v0 - 1.9, E = C.u1 + .05, A = C.u0 - .05, R = k.R, uv = p => house.uv(p[0], p[1])[0], glass = (dir, at, a, b, g = [b, b]) => { if (b - a > .1) house.glazed(F, k, dir, at, a, b, g); };
  // the part of the line in front of the lifts that no wall closes yet
  const open = (a, b) => { const out = []; let s = null; for (let u = a; u <= b + 1e-6; u += .05) { const [x, z] = k.P(u, fr), hit = F.solids.push(x, z, .03, k.y + 1.2, true)[2]; if (!hit && s === null) s = u; if (s !== null && (hit || u > b - .05)) { out.push([s, hit ? u : b]); s = null; } } return out.filter(([p, q]) => q - p > .12); };
  if (R.idAt) { const g = uv(R.idAt), end = uv(R.idEnd), w = width(2) / 2, left = -k.w / 2 + .1; for (const [p, q] of open(end, E)) glass('u', fr, p, q); for (const [p, q] of open(left, A)) p < g && q > g ? glass('u', fr, p, q, [g - w, g + w]) : glass('u', fr, p, q); glass('v', A, fr, v0); glass('v', E, fr, v0); lanes(k, 'u', fr, g, 2, 1, who); sign(k, 'u', fr, g, 2.02, text.toUpperCase(), house.place); return; }
  for (const [p, q] of open(A, E)) glass('u', fr, p, q); const m = (fr + v0) / 2, w = width(1) / 2; for (const [u, s] of [[A, -1], [E, 1]]) { glass('v', u, fr, v0, [m - w, m + w]); lanes(k, 'v', u, m, 1, s, who); sign(k, 'v', u, m, 2.02, text.toUpperCase(), house.place); }
};
