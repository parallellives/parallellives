// What makes the houses of Bengaluru look like it, on top of the plain blocks of town.js: concrete shades over the windows, balconies, a stair tower in a second colour, tanks and solar
// heaters on the roof, a low wall with a gate where there is room in front, roller shutters on closed shops. Big office houses get the walls of a technology park (offices.js).
// town.js calls it by look.build, look.front and look.trim (docs/places.md). Everything follows from the outline of the house, so that every player sees the same.
import { Face, Mesher, L } from '../../engine/mesher.js';
import { rng, hex as c, clamp } from '../../engine/util.js';
import { clockwise, sides } from '../offices.js';
import { walled } from '../campus.js';
import { before } from './street.js';
import { toUV } from '../core.js';
import { coreFor } from '../entrances.js';
import { details, poles } from './streets.js';
import { grounds, plants } from './lawns.js';
import { FIRMS } from '../../../content/places/bengaluru/firms.js';
import { insides } from '../../../content/places/bengaluru/towers.js';
import { WALLS } from '../../engine/walls.js';
const W = WALLS.map(c), SLAB = c(0xd9d5cb), DARK = c(0x55504a), GATES = [0x2f3a40, 0x3a4a3c, 0x5a2f28, 0x23262a, 0x6a6f72, 0x2d4c66].map(c), DOORS = [0x5b3a24, 0x6e4529, 0x4a2f20, 0x7a4d2c].map(c), SHUT = [0x8b979c, 0x6f8593, 0x4d6f86, 0x6c7d6a, 0x8a5a4a, 0xa5a7a3, 0x3f5d78].map(c), TANKS = [0x1c1e20, 0x1c1e20, 0x1c1e20, 0x1c1e20, 0xe8e8e4, 0xe8e8e4, 0x2f62a8, 0x2f62a8, 0xc9a640].map(c), COPING = c(0xcfcabd);
const area = p => { let s = 0; for (let i = 0, n = p.length; i < n; i += 2) { const j = (i + 2) % n; s += p[i] * p[j + 1] - p[j] * p[i + 1]; } return Math.abs(s / 2); };
const seedOf = b => Math.abs(Math.round(b.p[0] * 31.7 + b.p[1] * 57.3)) + 11;
// a big office house: glass, stone and a canopy. True if it was built here
// In the quarters of the software companies the map does not say what most of the big houses are (class 0): there they are offices as well. [x, z, radius]: Electronic City, Whitefield, Manyata, Bellandur
const PARKS = [[7500, 13600, 2400], [14900, -1700, 1100], [2800, -8350, 800], [9600, 4700, 1400]], among = p => PARKS.some(q => Math.hypot(p[0] - q[0], p[1] - q[1]) < q[2]);
export const campus = b => !!insides(b)?.parts || (b.k === 5 || b.k === 0 && among(b.p) && area(b.p) >= 900) && b.h >= 13 && b.y <= .5 && !b.holes.length && area(b.p) >= 650;
// en: its way in (entrances.js); that piece of the ground floor is left out here and drawn there
// The towers with floors of their own (en.own, content/places/bengaluru/towers.js) have a look, names on their walls and the head of their stairs on the roof
export function* build(T, b, M, G, o, en) {
  if (!campus(b)) return false; return yield* walled(T, b, M, G, o, en, Math.min(b.h, 90), seedOf(b));
}
// the ground floor of a house of commerce where no shop is open: shutters between pillars, with a step; an office keeps its glass
export function front(F, x0, x1, y, h, S, seed) {
  if (!S.work || S.glass || seed % 7 === 0) return false; const w = x1 - x0, n = Math.max(1, Math.round(w / 3.4)), u = w / n; for (let i = 0; i < n; i++) { const a = x0 + i * u + .3, b = x0 + (i + 1) * u - .3, k = (seed * 3 + i * 7) % 11, col = SHUT[(seed + i * 3) % SHUT.length]; if (k < 2) { F.q(a, y + .15, b, y + h - .9, .02, L.smooth, W[(16 + (seed + i) % 6)]); F.glass(a + .3, y + 1.1, b - .3, y + 2.3, .04, a, y, b - a, h - .2, seed + i, 0); continue; } /* no painted doors: the real one is drawn by entrances.js */
    F.q(a, y + .15, b, y + h - 1.15, .03, L.ribbed, col); F.bx(a - .04, y + h - 1.15, 0, b + .04, y + h - .85, .26, L.metal, col, 'lrbf'); F.bx(a, y, 0, b, y + .15, .3, L.concrete, SLAB, 'lrtf'); } return true; }
// is this point where the stairs come out on the roof, or in front of them?
const onHut = (b, x, z, r) => { const l = b.door?.lot; if (!l?.levels.at(-1).roof) return false; const C = b.door.core ??= coreFor(b.door), [u, v] = toUV(C.f, C.n, x, z); return u > C.u0 - r && u < C.u1 + r && v > C.v0 - 1.4 - r && v < C.v1 + r; };
// a tank on a stand and what else is on a roof
function* top(M, b, r, H, S) {
  const p = b.p, n = p.length / 2; let x = 0, z = 0; for (let i = 0; i < n; i++) { x += p[i * 2] / n; z += p[i * 2 + 1] / n; } const A = area(p); let l = 0, ux = 1, uz = 0; for (let i = 0; i < n; i++) { const j = (i + 1) % n, dx = p[j * 2] - p[i * 2], dz = p[j * 2 + 1] - p[i * 2 + 1], w = Math.hypot(dx, dz); if (w > l) { l = w; ux = dx / w; uz = dz / w; } } const f = [x, z, ux, uz, -uz, ux], at = (u, v) => [x + ux * u - uz * v, z + uz * u + ux * v], ok = (u, v) => { const [X, Z] = at(u, v); let c = false; for (let i = 0, j = n - 1; i < n; j = i++) { const xi = p[i * 2], zi = p[i * 2 + 1], xj = p[j * 2], zj = p[j * 2 + 1]; if ((zi > Z) !== (zj > Z) && X < (xj - xi) * (Z - zi) / (zj - zi) + xi) c = !c; } return c; };
  const big = A > 90 && H > 9, k = Math.sqrt(A), tanks = A > 260 ? 3 : A > 130 ? 2 : 1; if (!big && A > 55 && r() < .8 && !b.door) { /* the head of the stairs, unless it has real ones */ const [u, v] = [k * .16, -k * .14]; if (ok(u - 1.3, v - 1.2) && ok(u + 1.3, v + 1.2)) M.obox(f, u - 1.3, H, v - 1.2, u + 1.3, H + 2.4, v + 1.2, L.plaster, W[S.pick] || SLAB); }
  for (let i = 0; i < tanks; i++) { const u = big ? -2.9 - i * 1.7 : -k * .2 - i * 1.5, v = big ? .4 : k * .16; if (!ok(u - .8, v - .8) || !ok(u + .8, v + .8)) continue; const [X, Z] = at(u, v); if (onHut(b, X, Z, 1.1)) continue; const col = TANKS[r.i(0, TANKS.length - 1)], y = H + (r() < .5 ? .5 : 1.3), R = .56; M.obox(f, u - .7, y - .16, v - .7, u + .7, y, v + .7, L.concrete, SLAB, ''); for (const a of [-.5, .5]) M.obox(f, u + a - .1, H, v - .6, u + a + .1, y - .16, v + .6, L.concrete, SLAB, 'bt'); M.cyl(X, y, Z, R, y + 1.05, R, 9, L.smooth, col, false); M.cyl(X, y + 1.05, Z, R, y + 1.25, .2, 9, L.smooth, col); } yield;
  if (r() < .5) { const u = k * .05, v = big ? 2.9 : k * .24; if (ok(u - 1.2, v - .8) && ok(u + 1.2, v + .9) && !onHut(b, ...at(u, v), 1.5)) { const q = (a, d, y) => { const [X, Z] = at(u + a, v + d); return [X, H + y, Z]; }; M.quad(q(-1, .8, .25), q(1, .8, .25), q(1, -.6, 1.1), q(-1, -.6, 1.1), L.smooth, [24, 30, 52]); M.quad(q(-1, -.6, 1.1), q(1, -.6, 1.1), q(1, .8, .25), q(-1, .8, .25), L.metal, [150, 152, 156]); M.obox(f, u - 1.1, H + 1.05, v - .95, u + 1.1, H + 1.45, v - .55, L.metal, [214, 216, 216], ''); for (const a of [-.9, .86]) M.obox(f, u + a, H, v - .8, u + a + .04, H + 1.05, v - .76, L.metal, DARK, 'bt'); } } /* a solar water heater, on every second roof here */ }
// how far the wall in front of a house may stand away from it: not in the way of the neighbours
function room(C, b, F, w, d) { for (const q of C.b) { if (q === b || q.y > 2.4) continue; const p = q.p; if (Math.abs(p[0] - F.ox) > 60 || Math.abs(p[1] - F.oz) > 60) continue; for (let i = 0; i < p.length; i += 2) { const j = (i + 2) % p.length; for (const t of [0, .5]) { const X = p[i] + (p[j] - p[i]) * t - F.ox, Z = p[i + 1] + (p[j + 1] - p[i + 1]) * t - F.oz, u = X * F.rx + Z * F.rz, v = X * F.nx + Z * F.nz; if (u > -.4 && u < w + .4 && v > .1 && v < d + .5) return false; } } } return true; }
// who has the house: an invented name under the roof, on the two or three longest sides (Bagmane puts up its own)
function named(T, o, b) {
  const s = seedOf(b), f = T.place?.firm?.(b) || FIRMS[s % FIRMS.length], H = Math.min(b.h, 90); for (const q of sides(clockwise(b.p)).filter(q => q.w > 13).sort((a, b) => b.w - a.w || a.i - b.i).slice(0, area(b.p) > 2600 ? 3 : 2)) {
    const w = Math.min(q.w * .4, 4 + f.name.length * .42, 11), h = Math.max(1.1, Math.min(1.9, w * .2)), x = q.w * (s % 3 ? .06 : .54), y = H - h - .25, F = new Face(null, null, q.x, q.z, [q.rx, q.rz, -q.rz, q.rx], q.w); (o.signs ??= []).push([{ text: f.name, colours: f.colours, font: f.font, lit: .5, w, h }, [F.at(x, y, .62), F.at(x + w, y, .62), F.at(x + w, y + h, .62), F.at(x, y + h, .62)], [-q.rz, q.rx], { d: .1 }]); }
}
export const ground = (T, o, C, K) => grounds(T, C, K, campus);
// the ground of a whole block: grass in the quarters of the software companies, unless it is full of small houses
export const yard = (C, x, z) => among([x, z]) && C.b.filter(b => area(b.p) < 300).length < 9 ? MEADOW : null;
const MEADOW = [L.grass, c(0xd6dcb4)];
export function* trim(T, o, C, sh, G) {
  for (const b of C.b) if (campus(b) && !T.hollow?.(b) && !b.door?.own) named(T, o, b); yield;
  let M = new Mesher(); o.trims = [M]; yield* details(T, o, C); yield* plants(T, o, C, campus); /* several small meshes: a big one takes too long to hand over at once */
  const by = new Map(); for (const f of sh.faces || []) { const l = by.get(f.b); l ? l.push(f) : by.set(f.b, [f]); } o.solids ??= []; let n = 0;
  for (const b of C.b) {
    if (M.v > 14000) o.trims.push(M = new Mesher()); if (!b.fit || b.y > .5) continue; const { S, y0, gh, H, pick } = b.fit, r = rng(seedOf(b)), A = area(b.p), wall = W[pick], l = by.get(b) || [], shops = sh.get(b); if (b.fit.done) continue; if (A > 28 && H < 60) yield* top(M, b, r, H, { pick });
    const two = W[r.pick([16, 17, 20, 22, 26, 31, 33, 35, 36, 30])], bright = r() < .3 ? two : SLAB, rail = r.i(0, 2), porch = r();
    for (const f of l) {
      const w = f.w, F = new Face(M, G, f.x0, f.z0, [f.rx, f.rz, f.nx, f.nz], w), up = y0 + gh, fl = Math.max(1, Math.round((H - up) / S.fh)), fh = (H - up) / fl, nb = Math.max(1, Math.round(w / S.bay)), bw = w / nb, open = shops?.walls[f.i], tall = H - up > 1.5;
      if (++n % 3 === 0) yield; if (tall && !S.work) {
        // balconies one above the other, the shades over the other windows
        const bal = w > 5.5 && r() < .72 ? r.i(0, nb - 1) : -1, bn = bal >= 0 ? Math.min(nb - bal, r.i(1, S.flat ? 2 : 3)) : 0, deep = Math.min(1.15, Math.max(.7, f.st.e - .4));
        for (let q = 0; q < fl; q++) { const y = up + q * fh; const sy = y + fh * .845, shade = (a, e) => F.bx(a, sy, 0, e, sy + .07, .42, L.plaster, bright, 'tbf'); /* one for each window in a small house, one along the whole floor in a long one */ if (nb > 3) { if (bal > 0 || !bn) shade(bw * .15, (bn ? bal : nb) * bw - bw * .15); if (bn && bal + bn < nb) shade((bal + bn) * bw + bw * .15, w - bw * .15); } else for (let i = 0; i < nb; i++) if (i < bal || i >= bal + bn || bal < 0) shade(i * bw + bw * .15, (i + 1) * bw - bw * .15);
          if (bn) { const a = bal * bw + .15, e = (bal + bn) * bw - .15; F.bx(a, y - .14, 0, e, y, deep, L.plaster, SLAB, 'lrtbf'); if (rail === 0) { F.bx(a, y, deep - .1, e, y + .92, deep, L.plaster, two, 'lrtf'); F.q(a, y, a + .01, y + .9, deep, L.plaster, two); for (const s of [a, e - .1]) F.bx(s, y, 0, s + .1, y + .92, deep - .1, L.plaster, two, 'lrt'); } else { F.q(a, y + .06, e, y + .95, deep - .04, L.bars, rail === 1 ? DARK : W[35]); F.bx(a, y + .95, deep - .07, e, y + 1, deep - .01, L.metal, rail === 1 ? DARK : W[35], 'lrtbf'); for (const s of [a, e]) { const p = [F.at(s, y + .06, 0), F.at(s, y + .06, deep - .04), F.at(s, y + .98, deep - .04), F.at(s, y + .98, 0)]; M.quad(...p, L.bars, rail === 1 ? DARK : W[35]); M.quad(p[1], p[0], p[3], p[2], L.bars, rail === 1 ? DARK : W[35]); } } F.glass(a + .25, y + .02, Math.min(e - .2, a + 1.75), y + 2.15, .03, a, y, 1.75, fh, i32(r), 0); } }
        if (bn) F.bx(bal * bw + .05, H - .02, 0, (bal + bn) * bw - .05, H + .12, deep + .1, L.plaster, bright, 'lrtbf');
        if (w > 7 && r() < .4) { const at = r() < .5 ? 0 : w - 1.1; F.bx(at, open ? up : y0, 0, at + 1.1, H + 1.3, .14, L.plaster, two, 'lrtf'); } } else if (tall) for (let q = 1; q <= fl; q++) if (seedOf(b) % 3) F.bx(0, up + q * fh - .1, 0, w, up + q * fh, .22 + (seedOf(b) % 2) * .22, L.plaster, bright, 'lrtbf');
      if (open || S.work) continue;
      // the door, with a step and a shade
      const en = b.door?.i === f.i ? b.door : null, m = en ? en.u : clamp(w * (.3 + porch * .4), 1, w - 1); if (w > 3.2 && !b.door) { F.bx(m - .56, y0, 0, m + .56, y0 + 2.2, .07, L.planks, r.pick(DOORS), 'lrtf'); F.bx(m - .85, y0, 0, m + .85, y0 + .16, .8, L.granite, SLAB, 'lrtf'); F.bx(m - 1, y0 + 2.35, 0, m + 1, y0 + 2.45, .8, L.plaster, bright, 'lrtbf'); }
      // the compound wall
      const e = f.st.e - .35; if (e < 1.5 || f.st.c < 6 || w < 5 || !room(C, b, F, w, Math.min(e, 3)) || before(f.x0, f.z0, f.rx, f.rz, f.nx, f.nz, w, Math.min(e, 3))) continue; const d = Math.min(e, 3), g0 = clamp(m - 1.5, .4, w - 3.4), g1 = Math.min(w - .4, g0 + 3), gate = r.pick(GATES), cw = r() < .5 ? two : wall; for (const [a, z] of [[0, g0], [g1, w]]) if (z - a > .3) { F.bx(a, 0, d - .15, z, 1.25, d, L.plaster, cw, 'lrf'); F.bx(z, 0, d, a, 1.25, d - .15, L.plaster, cw, 'f'); F.bx(a - .02, 1.25, d - .19, z + .02, 1.33, d + .04, L.plaster, COPING, 'lrtbf'); const p = F.at((a + z) / 2, 0, d - .07); o.solids.push({ cx: p[0], cz: p[2], w: (z - a) / 2, d: .1, a: Math.atan2(-f.rz, f.rx), h: 1.3 }); }
      for (const q of [g0, g1]) { F.bx(q - .2, 0, d - .3, q + .2, 1.75, d + .1, L.plaster, cw, 'lrtf'); F.bx(q - .25, 1.75, d - .35, q + .25, 1.84, d + .15, L.plaster, COPING, 'lrtbf'); } /* in front of the door the gate stands open, one wing turned inwards */ const way = en && clamp(m, g0 + .95, g1 - .95); for (const [a, z] of en ? [[g0 + .2, way - .7], [way + .7, g1 - .2]] : [[g0 + .2, g1 - .2]]) { if (z - a < .12) continue; F.q(a, .1, z, 1.5, d - .1, L.bars, gate); const A1 = F.at(a, .1, d - .1), B1 = F.at(z, .1, d - .1), C1 = F.at(z, 1.5, d - .1), D1 = F.at(a, 1.5, d - .1); M.quad(B1, A1, D1, C1, L.bars, gate); for (const y of [.1, .75, 1.48]) F.bx(a, y, d - .13, z, y + .06, d - .07, L.metal, gate, 'tbf'); const p = F.at((a + z) / 2, 0, d - .1); o.solids.push({ cx: p[0], cz: p[2], w: (z - a) / 2, d: .1, a: Math.atan2(-f.rz, f.rx), h: 1.5 }); }
      if (en && d > 1.6) { const a = way - .72, e = Math.max(.3, d - 1.3), A1 = F.at(a, .1, d - .15), B1 = F.at(a, .1, e), C1 = F.at(a, 1.5, e), D1 = F.at(a, 1.5, d - .15); M.quad(A1, B1, C1, D1, L.bars, gate); M.quad(B1, A1, D1, C1, L.bars, gate); for (const y of [.1, .75, 1.48]) F.bx(a - .03, y, e, a + .03, y + .06, d - .15, L.metal, gate, 'lrtf'); }
      for (const [s, t] of [[0, 1], [w, -1]]) { const a = Math.min(s, s + .15 * t), z = Math.max(s, s + .15 * t); F.bx(a, 0, 0, z, 1.25, d - .1, L.plaster, cw, 'lrt'); const q = F.at(s + .07 * t, 0, d / 2); o.solids.push({ cx: q[0], cz: q[2], w: .1, d: d / 2, a: Math.atan2(-f.rz, f.rx), h: 1.3 }); }
    } }
  yield* poles(T, o, C);
}
const i32 = r => r.i(1, 900);
