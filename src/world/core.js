// Where the stairs and lift go in a building. Used by the outside (for the hut on the roof) and the inside.
import { clamp } from '../engine/util.js';
export const T = .36, WALL = .12; // depth of the outer wall, thickness of inner walls
export const FLOOR = .018; // how far above its level a room is walked on: floors, tiles and mats are drawn between .012 and .02
// lot.f: a house of a real city, at any angle: { mid, W, D }, the middle of its front, how wide and how deep
// inset: how much further in the walls of a floor stand than those of the ground floor, at the front and the back; side: the same for the left and the right
export const frame = (lot, n, inset = 0, side = inset) => lot.f ? { mid: [lot.f.mid[0] - n[0] * inset, lot.f.mid[1] - n[1] * inset], W: lot.f.W - side * 2, D: lot.f.D - inset * 2 } : ({ mid: [n[0] ? (n[0] > 0 ? lot.x1 - inset : lot.x0 + inset) : (lot.x0 + lot.x1) / 2, n[1] ? (n[1] > 0 ? lot.z1 - inset : lot.z0 + inset) : (lot.z0 + lot.z1) / 2], W: (n[0] ? lot.z1 - lot.z0 : lot.x1 - lot.x0) - inset * 2, D: (n[0] ? lot.x1 - lot.x0 : lot.z1 - lot.z0) - inset * 2 });
export const toUV = (f, n, x, z) => { const a = f.mid[0] - x, b = f.mid[1] - z; return [a * n[1] - b * n[0], a * n[0] + b * n[1]]; };
export const toXZ = (f, n, u, v) => [f.mid[0] - n[1] * u - n[0] * v, f.mid[1] + n[0] * u - n[1] * v];
// lot, and the entrance door the core belongs to; all numbers are in the ground floor's (u, v)
export function coreOf(lot, door) {
  const q = lot.core || {}; if (q.none) { const f = frame(lot, door.n), z = 4000; return { type: q.type, n: door.n, f, du: toUV(f, door.n, door.p[0], door.p[2])[0], uc: z, u0: z, u1: z + 2, v0: z, v1: z + 4, run: 3, stair: [z, z + 2], lift: null, lift2: null, ld: 1.95, vs: z, roof: false }; } /* a single floor without stairs */
  const n = door.n, f = frame(lot, n), S = lot.S, type = q.type || (S.curtain || door.kind === 'office' ? 'office' : S.stoop ? 'house' : 'flats'), du = toUV(f, n, door.p[0], door.p[2])[0], run = q.run || (type === 'office' ? 3.6 : type === 'house' ? 2.7 : 2.95), cd = run + 1.15 + WALL, sw = q.sw || 2.5, lw = 1.95, big = type === 'office', lift = q.lift ?? (type === 'office' || type !== 'house' && lot.floors >= 4), W2 = f.W / 2 - T;
  const cw = WALL * 2 + sw + (lift ? lw + WALL : 0) + (big ? lw + WALL : 0); let uc = big ? 0 : clamp(du, -W2 + cw / 2, W2 - cw / 2), v0 = big ? (f.D - cd) / 2 + .4 : f.D - T - cd; if (!big) { if (uc - cw / 2 + W2 < 2.6) uc = -W2 + cw / 2; if (W2 - uc - cw / 2 < 2.6) uc = Math.max(uc, W2 - cw / 2); if (f.W < 12 && uc !== -W2 + cw / 2) uc = W2 - cw / 2; if (lot.room?.kind === 'club') uc = W2 - cw / 2; if (type === 'house') uc = du > 0 ? W2 - cw / 2 : -W2 + cw / 2; }
  const u0 = uc - cw / 2, u1 = uc + cw / 2, s0 = u0 + WALL, s1 = s0 + sw; return { type, n, f, du, uc, u0, u1, v0, v1: v0 + cd, run, stair: [s0, s1], lift: lift ? [s1 + WALL, s1 + WALL + lw] : null, lift2: big ? [s1 + 2 * WALL + lw, s1 + 2 * WALL + 2 * lw] : null, ld: 1.95, vs: v0 + .06, roof: S.curtain || S.roof === 'flat' };
}
// levels of a building: [{y, h, inset, name}], the last one may be the roof
export function levels(lot, core) {
  if (lot.levels) return lot.levels; const S = lot.S, K = .14, L = []; if (S.curtain) { const pf = lot.podium || 1, py = lot.py; for (let i = 0; i < pf; i++) L.push({ y: i ? K + S.gh + (i - 1) * 4.2 : K, h: i ? 4.2 : S.gh, inset: 0 }); const N = Math.round((S.top - py) / S.fh); for (let i = 0; i < N; i++) { const y = py + i * S.fh, t = lot.tiers.find(q => y >= q[1] - .1 && y < q[2] - .1) || lot.tiers.at(-1); L.push({ y: i ? y : y + .47, h: i ? S.fh : S.fh - .47, inset: t[0] }); } if (pf > 0) L[pf - 1].h += .47; } else for (let i = 0; i < lot.floors; i++) L.push({ y: i ? K + S.gh + (i - 1) * S.fh : S.stoop ? K + .62 : K, h: i ? S.fh : S.stoop ? S.gh - .62 : S.gh, inset: 0 });
  if (core.roof) L.push({ y: S.top + (S.curtain ? .02 : .05), h: 3, inset: S.curtain ? lot.inset : 0, roof: 1 }); if (core.roof) L[L.length - 2].h = L.at(-1).y - L[L.length - 2].y; return L;
}
