// Where shuttle buses pull in at the side of a street. data.bays = [[x, z, ux, uz], ...]: the middle of the bus on its lane and the way it looks; from there it goes 3.3 m to the right (src/life/shuttle.js).
// Nothing stands in a bay (live.js), whoever walks along the street goes round behind it (roads.js), and bay() paints the ground (a site calls it).
import { L } from '../engine/mesher.js';
import { hex as c, clamp } from '../engine/util.js';
export const PULL = 3.3; const LONG = 31, SOFT = 23, HALF = 1.28, soft = t => (t = clamp(t), t * t * (3 - 2 * t));
// how far to the right a bus is, so many metres before or after the stop
export const pull = gap => PULL * soft((LONG - Math.abs(gap)) / SOFT);
const place = (b, x, z) => { const dx = x - b[0], dz = z - b[1]; return [dx * b[2] + dz * b[3], -dx * b[3] + dz * b[2]]; }, deep = a => Math.max(0, pull(a), pull(a - 6), pull(a + 6)); // a bus is twelve metres long
export const inBay = (l, x, z, pad = .6) => { for (const b of l) { const [a, s] = place(b, x, z); if (Math.abs(a) < LONG + 6 && s > -1 && s < deep(a) + HALF + pad && deep(a) > .2) return true; } return false; };
// a way for people from p to q, bent round the bays: [[x, z], ...] with both ends
export function round(l, p, q) {
  const dx = q[0] - p[0], dz = q[1] - p[1], w = Math.hypot(dx, dz), at = [p, q]; if (w < .1) return at; let hit = false; for (const b of l) { const [a0, s0] = place(b, ...p), [a1, s1] = place(b, ...q); if (Math.max(a0, a1) > -LONG - 6 && Math.min(a0, a1) < LONG + 6 && Math.max(s0, s1) > .5 && Math.min(s0, s1) < 7 && Math.abs(dx * b[2] + dz * b[3]) > w * .9) hit = true; } if (!hit) return at;
  const n = Math.max(1, Math.ceil(w / 5)), out = []; for (let i = 0; i <= n; i++) { let x = p[0] + dx * i / n, z = p[1] + dz * i / n; for (const b of l) { const [a, s] = place(b, x, z), e = deep(a), t = e + HALF + 1.35; if (e > .2 && Math.abs(a) < LONG + 6 && s > .5 && s < t) { x += -b[3] * (t - s); z += b[2] * (t - s); } } out.push([x, z]); } return out;
}
// the ground: asphalt out to where the wheels go, a light kerb behind it, the word BUS
export function bay(S, b) {
  const at = (a, s) => [b[0] + b[2] * a - b[3] * s, b[1] + b[3] * a + b[2] * s], R = [], K = []; for (let a = -LONG; a <= LONG; a += 3.1) { const e = pull(a); R.push(at(a, e + HALF + .35)); K.push(at(a, e + HALF + .5)); } const p = []; for (const q of R) p.push(...q); for (const a of [LONG, -LONG]) p.push(...at(a, .6)); S.area(p, L.asphalt, c(0xffffff), true); S.band(K.flat(), .3, L.granite, c(0xd2cec4), { top: true });
  const F = [...at(0, PULL), b[2], b[3], -b[3], b[2]], q = (u0, v0, u1, v1) => S.area([[u0, v0], [u1, v0], [u1, v1], [u0, v1]].flatMap(([u, v]) => [F[0] + F[2] * u + F[4] * v, F[1] + F[3] * u + F[5] * v]), L.paint, c(0xe8b81a), true); for (const v of [-1.5, 1.42]) q(-8, v, 8, v + .1); for (const u of [-8, 7.9]) q(u, -1.5, u + .1, 1.52);
}
