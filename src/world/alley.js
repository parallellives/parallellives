// The small streets of a Korean city: concrete poles with a transformer here and there, the power lines above and the thick black bundles of telephone cables below them, wires across to the houses,
// bags of rubbish at the foot of a pole and a green bin for old clothes. A place asks for it with look.wires = { off: [[x, z, r], ...] }: off are the quarters where the cables are under the ground; look.out = ['kconv']: shops with a table outside; look.banners: what hangs in the frames at the kerb of main streets.
// Everything follows from the streets of the map, so all players see the same. src/world/live.js calls it for every cell, after the lamps and the parked cars.
import { mats } from '../engine/mats.js';
import { Mesher, L } from '../engine/mesher.js';
import { rng, hex as c } from '../engine/util.js';
import { SiteKit } from './site.js';
import { Atlas, text } from '../metro/art.js';
import { Signs } from '../metro/build.js';
import { signMat } from '../metro/mats.js';
const POLE = c(0xa9a69e), WRAP = c(0x5f6a60), IRON = c(0x84898c), DARK = c(0x1b1c1f), CAN = c(0x9aa0a2), CLAY = c(0x7a4a34), BIN = c(0x3f7d4e), PLATE = c(0xe8e6de), YEL = c(0xe0b020), H = 9.6, STEP = 31;
const on = (p, d, q) => { let i = 1; while (i < d.length - 1 && d[i] < q) i++; const a = p[i - 1], b = p[i], w = d[i] - d[i - 1] || 1, t = (q - d[i - 1]) / w; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[0] - a[0]) / w, (b[1] - a[1]) / w]; };
// a cable that hangs a little between two points
const hang = (W, a, b, sag, r, n = 4) => { let p = a; for (let i = 1; i <= n; i++) { const t = i / n, q = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t), a[2] + (b[2] - a[2]) * t]; W.bar(p, q, r, L.smooth, DARK, 3); p = q; } };
export function* alleys(live, cell, { wires: look = {}, out, banners } = {}) {
  look = { ...look, out };
  const S = new SiteKit(live, cell, cell.ci * 31 + cell.cj * 17), W = new Mesher(), off = look.off || [], fine = !(live.gfx.tier < 2); let si = 0; const free = (x, z, d, s) => !(live.exits.size && live.onStairs(x, z, d)) && S.free(x, z, d) && !road(cell.C.near || cell.C.r, s, x, z);
  for (const s of cell.C.r) {
    si++; if (s.f & 3 || s.c < 6 || s.c > 8 || s.w > 9.5) continue; const p = [], d = [0]; for (let i = 0; i < s.p.length; i += 2) p.push([s.p[i], s.p[i + 1]]); for (let i = 1; i < p.length; i++) d.push(d[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
    const len = d.at(-1); if (len < 24) continue; const m = p[p.length >> 1]; if (off.some(([x, z, r]) => Math.hypot(m[0] - x, m[1] - z) < r) || live.airports?.some(A => A.on(...m))) continue;
    const r = rng(cell.ci * 7919 + cell.cj * 104729 + si * 977 + 5), side = r() < .5 ? 1 : -1, n = Math.max(1, Math.round((len - 14) / STEP)), gap = (len - 14) / n; let was = null;
    for (let i = 0; i <= n; i++) {
      const q = 7 + i * gap + r.r(-2, 2); let at = null; for (const [k, o] of [[side, .32], [side, .05], [-side, .32]]) { const [x, z, ux, uz] = on(p, d, q), X = x - uz * k * (s.w / 2 + o), Z = z + ux * k * (s.w / 2 + o); if (free(X, Z, .2, s)) { at = { x: X, z: Z, ux, uz, k, q }; break; } } if (!at) { was = null; continue; }
      pole(S, W, at, r, fine); if (was && at.q - was.q < 46) lines(W, was, at, r); was = at; yield;
      const side2 = [at.uz * at.k, -at.ux * at.k]; /* across the street to a house, and to the one behind the pole */ for (const [nx, nz, far] of [[side2[0], side2[1], s.w + 7], [-side2[0], -side2[1], 5]]) { const t = r.r(-.35, .35), e = Math.hypot(nx + at.ux * t, nz + at.uz * t), dx = (nx + at.ux * t) / e, dz = (nz + at.uz * t) / e, l = S.live.solids.ray(at.x + dx * .3, at.z + dz * .3, dx, dz, far, 4.6, 0, true); if (l < far - .1 && l > .8) for (let j = r.i(1, 3); j--;) hang(W, [at.x + dx * .1, 6.0 + j * .12, at.z + dz * .1], [at.x + dx * (l + .28) + at.ux * j * .3, 4.5 + r.r(0, .8), at.z + dz * (l + .28) + at.uz * j * .3], .12 + l * .02, .011, 3); }
    }
  }
  // a table with stools and a sunshade in front of a convenience store, where people eat what they have bought
  for (const D of look.out ? cell.doors || [] : []) {
    if (!look.out.includes(D.shop?.[1])) continue; const [nx, nz] = D.n, r = rng(Math.floor(Math.abs(D.p[0] * 7 + D.p[2] * 13))); if (r() < .35) continue; for (const [u, v] of [[2.3, 1.15], [-2.3, 1.15], [2.9, 1.25], [-2.9, 1.25]]) { const x = D.p[0] + nz * u + nx * v, z = D.p[2] - nx * u + nz * v; if (![[0, 0], [.75, 0], [-.75, 0], [0, .6], [0, -.6]].every(([a, b]) => free(x + nz * a + nx * b, z - nx * a + nz * b, .32))) continue;
      S.put('cafe_table', x, z, r.r(0, 6)); if (r() < .7) S.put('parasol', x, z); for (const e of [1, -1]) { const X = x + nz * .72 * e, Z = z - nx * .72 * e, a = Math.atan2(x - X, z - Z); S.put('cafe_chair', X, Z, a); S.seat(X, live.groundY?.(X, Z) || 0, Z, a, .46, 'table', { cafe: 1 }); } break; } yield;
  }
  const F = banners && frame(S, cell, banners, free); if (F) { S.mesh(F, sheet.m, { env: 1, near: 250 }); sheet.A.send(); }
  yield; if (S.M.v) { const n = cell.o.m.length; yield* S.finish(); for (const m of cell.o.m.slice(n)) m.userData.near = 330; S.mesh(W, mats.wall, { env: 1, near: 210 }); } /* only drawn close by, see Live.update */
}
// a steel frame at the kerb of a main street with cloth banners one above the other: what is on in the quarter. banners: [[text, second line, ground, letters], ...]
let sheet = null;
function frame(S, cell, list, free) {
  const r = rng(cell.ci * 9176 + cell.cj * 5323 + 3), l = cell.C.r.filter(s => !(s.f & 3) && s.c >= 3 && s.c <= 5 && s.p.length > 3); if (!l.length || r() < .45) return null; const w = 5.2, gfx = S.gfx; if (sheet?.gfx !== gfx) { const A = new Atlas(gfx, 1024, 512); sheet = { gfx, A, m: signMat(A.tex) }; }
  for (let n = 0; n < 12; n++) {
    const s = r.pick(l), i = r.i(0, s.p.length / 2 - 2) * 2, dx = s.p[i + 2] - s.p[i], dz = s.p[i + 3] - s.p[i + 1], d = Math.hypot(dx, dz); if (d < 20) continue; const q = r.r(8, d - 8), k = r() < .5 ? 1 : -1, o = s.w / 2 + .75, ux = dx / d, uz = dz / d, x = s.p[i] + ux * q - uz * k * o, z = s.p[i + 1] + uz * q + ux * k * o; if (![-w / 2 - .1, -1.3, 0, 1.3, w / 2 + .1].every(u => free(x + ux * u, z + uz * u, .3, s))) continue;
    const F = new Signs(), y0 = 2.25, m = r.i(3, 4), H = .74, first = r.i(0, list.length - 1); for (const u of [-w / 2 - .1, w / 2 + .1]) { const X = x + ux * u, Z = z + uz * u; S.M.cyl(X, 0, Z, .05, y0 + m * H + .1, .05, 8, L.metal, IRON); S.solid({ cx: X, cz: Z, w: .06, d: .06, a: 0, h: 5 }); } for (const y of [y0 - .03, y0 + m * H + .03]) S.M.bar([x - ux * (w / 2 + .1), y, z - uz * (w / 2 + .1)], [x + ux * (w / 2 + .1), y, z + uz * (w / 2 + .1)], .03, L.metal, IRON, 6);
    for (let j = 0; j < m; j++) { const [t, sub, bg, ink] = list[(first + j) % list.length], uv = sheet.A.put(t, w, H - .06, (c, W, h) => { c.fillStyle = bg; c.fillRect(0, 0, W, h); text(c, t, W / 2, h * .4, h * .56, W * .93, ink, .5, 400, '"Do Hyeon", "Nanum Gothic Sign", sans-serif'); text(c, sub, W / 2, h * .82, h * .2, W * .9, ink, .5, 700); }, 96), y = y0 + (j + .5) * H; for (const e of [1, -1]) F.put([x - uz * e * .012, y, z + ux * e * .012], [ux * e, uz * e], w, H - .06, uv, .03); } return F;
  } return null;
}
// does this point lie on another street?
function road(list, own, x, z) { for (const s of list) { if (s === own || s.c > 9 || s.f & 3) continue; const p = s.p, h = s.w / 2 + .1; for (let i = 0; i + 3 < p.length; i += 2) { const dx = p[i + 2] - p[i], dz = p[i + 3] - p[i + 1], t = Math.max(0, Math.min(1, ((x - p[i]) * dx + (z - p[i + 1]) * dz) / (dx * dx + dz * dz || 1))); if (Math.hypot(p[i] + dx * t - x, p[i + 1] + dz * t - z) < h) return true; } } return false; }
// one pole: grey concrete, a rough wrap against bills, a number, crossarms with insulators, sometimes one or two transformers
function pole(S, W, a, r, fine) {
  const { M } = S, { x, z, ux, uz, k } = a, F = [x, z, -ux * k, -uz * k, uz * k, -ux * k] /* along the street, up, towards the street */; M.cyl(x, 0, z, .17, H, .105, 9, L.concrete, POLE); M.cyl(x, .35, z, .181, 1.95, .176, 9, L.smooth, WRAP, false); M.obox(F, -.07, 2.05, .13, .07, 2.42, .175, L.smooth, PLATE, 'b'); S.solid({ cx: x, cz: z, w: .15, d: .15, a: 0, h: H });
  if (fine) for (let j = 0; j < 7; j++) { const e = j % 2 ? 1 : -1, y = 2.7 + j * .5; M.bar([x + ux * e * .1, y, z + uz * e * .1], [x + ux * e * .3, y, z + uz * e * .3], .012, L.metal, IRON, 3); }
  for (const y of [9.25, 8.5]) { M.obox(F, -.04, y, -.75, .04, y + .08, .75, L.metal, IRON, 'b'); if (fine) for (const v of [-.66, 0, .66]) { const X = x + F[4] * v, Z = z + F[5] * v; M.cyl(X, y + .08, Z, .035, y + .24, .045, 4, L.clay, CLAY, false); } }
  a.lift = r() < .3; if (a.lift) for (const v of r() < .5 ? [-.42, .42] : [.4]) { const X = x + F[4] * v, Z = z + F[5] * v; M.cyl(X, 7.15, Z, .25, 8.0, .25, 10, L.metal, CAN); M.cyl(X, 8.0, Z, .07, 8.22, .05, 6, L.clay, CLAY); W.bar([X, 8.2, Z], [X * .7 + x * .3, 8.58, Z * .7 + z * .3], .012, L.smooth, DARK, 3); }
  // the cable boxes and the loops that are left over, about six metres up
  for (let j = r.i(1, 3); j--;) { const y = 5.55 + j * .42, w = r.r(.13, .22), e = r() < .5 ? .14 : -.34; M.obox(F, -w, y, e, w, y + .3, e + .2, L.smooth, r() < .6 ? DARK : CAN, 'b'); } if (r() < .4 && fine) { const R = r.r(.22, .34), y = 5.35; let q = null; for (let j = 0; j <= 7; j++) { const t = j / 7 * 6.283, g = [x + ux * Math.cos(t) * R + F[4] * .2, y + Math.sin(t) * R, z + uz * Math.cos(t) * R + F[5] * .2]; if (q) W.bar(q, g, .022, L.smooth, DARK, 3); q = g; } }
  if (r() < .3) { const X = x + ux * .62, Z = z + uz * .62; if (S.free(X, Z, .3)) S.put('trash_bags', X, Z, Math.atan2(F[4], F[5]) + r.r(-.4, .4), r.r(.7, .9)); }
  else if (r() < .14) { const X = x - ux * .85, Z = z - uz * .85; if (S.free(X, Z, .42)) { const f = [X, Z, F[2], F[3], F[4], F[5]]; M.obox(f, -.36, .06, -.3, .36, 1.42, .3, L.smooth, BIN, 'b'); M.obox(f, -.39, 1.42, -.33, .39, 1.5, .33, L.smooth, c(0x336842), 'b'); M.obox(f, -.24, 1.08, .3, .24, 1.26, .315, L.smooth, DARK, 'b'); M.obox(f, -.27, .62, .3, .27, .9, .31, L.smooth, PLATE, 'b'); S.solid({ cx: X, cz: Z, w: .36, d: .3, a: Math.atan2(-uz, ux), h: 1.5 }); } }
}
function lines(W, a, b, r) {
  const at = (q, v, y) => [q.x + q.uz * a.k * v, y, q.z - q.ux * a.k * v]; const l = Math.hypot(a.x - b.x, a.z - b.z), g = l * .012;
  for (const v of [-.66, 0, .66]) hang(W, at(a, v, 9.5), at(b, v, 9.5), g * .7, .011); for (const v of [-.66, .66]) hang(W, at(a, v, 8.74), at(b, v, 8.74), g * .8, .013);
  for (const [v, y, th] of [[.12, 6.35, .034], [.05, 6.12, .045], [-.12, 5.92, .03]]) hang(W, at(a, v, y), at(b, v, y + r.r(-.1, .1)), g * r.r(.9, 1.9), th);
}
