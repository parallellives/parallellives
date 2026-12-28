// The grounds of a technology park: around every big office house that stands free a paved strip, lawn, a low hedge at its edge and trees. The map has the houses and the streets inside
// the parks (Manyata, Ecospace, Electronic City, Whitefield), but no gardens. Painted before the streets, so streets and pavements lie on top of it.
import { L } from '../../engine/mesher.js';
import { hex as c, rng } from '../../engine/util.js';
import { around, nearest, inside, box } from './streets.js';
const GRASS = c(0xd2dfc0), SLAB = c(0xd3cfc6), OUT = 11.5, CELL = 250;
const far = (a, b) => { let m = 1e9; for (const [p, q] of [[a, b], [b, a]]) { const r = [...q, q[0], q[1]]; for (let i = 0; i < p.length; i += 2) { if (Math.abs(p[i] - q[0]) > 260) continue; m = Math.min(m, nearest(r, p[i], p[i + 1])[0]); } } return m; };
// all houses around the middle of a block, once for each block; close: those of them whose box comes nearer than d to the box of another
function* houses(T, C, X, Z) { if (C.hs) return C.hs; const l = []; for (const cells of [...T.got.values()]) { for (const k of cells) for (const b of k.b) if (Math.abs(b.p[0] - X) < 420 && Math.abs(b.p[1] - Z) < 420) { b.B ??= box(b.p); l.push(b); } yield; } return C.hs = l; }
const close = (l, B, d) => l.filter(h => h.B[0] < B[2] + d && h.B[2] > B[0] - d && h.B[1] < B[3] + d && h.B[3] > B[1] - d);
// the houses of this block that get grounds: at most one neighbour closer than 14 m
export function* free(T, C, campus) { const own = C.b.filter(b => campus(b) && !T.hollow?.(b)); for (const b of own) { if (b.lawn !== undefined) continue; const near = close(yield* houses(T, C, own[0].p[0], own[0].p[1]), b.B ??= box(b.p), 14); let n = 0; for (const h of near) { if (h === b || h.y >= 2.4 || h.k === 16) continue; if (far(b.p, h.p) < 14 && ++n > 1) break; yield; } b.lawn = n < 2; } return own.filter(b => b.lawn); }
export function* grounds(T, C, K, campus) { for (const b of yield* free(T, C, campus)) { const p = [...b.p, b.p[0], b.p[1]]; T.band(K, p, OUT * 2, 0, L.grass, GRASS, 0, false); T.band(K, p, 7, 0, L.slabs, SLAB, 0, false); yield; } C.hs = null; /* the list is only needed while the block is built */ }
// hedge and trees; items: what live.js plants with the cell
export function* plants(T, o, C, campus) {
  const l = yield* free(T, C, campus); if (!l.length) return; const X = (o.ci + .5) * CELL, Z = (o.cj + .5) * CELL, all = around(T, X, Z, 260), items = o.items ??= [];
  for (const b of l) { const hs = close(yield* houses(T, C, l[0].p[0], l[0].p[1]), b.B, OUT + 4) /* roofs on posts and bridges between houses as well */, st = close(all, b.B, OUT + 8), r = rng(Math.abs(Math.round(b.p[0] * 7 + b.p[1] * 13)) + 3), p = b.p, n = p.length; let A = 0; for (let i = 0; i < n; i += 2) { const j = (i + 2) % n; A += p[i] * p[j + 1] - p[j] * p[i + 1]; } const s = A > 0 ? 1 : -1; let k = 0; // outwards: (uz, -ux) * s
    const ok = (x, z, d, own) => !st.some(q => nearest(q.p, x, z)[0] < q.w / 2 + (q.c <= 5 ? 3.4 : .5) + d) && !hs.some(h => inside(h.p, x, z) || nearest([...h.p, h.p[0], h.p[1]], x, z)[0] < (h === b ? own : 1.6 + d));
    for (let i = 0; i < n; i += 2) { const j = (i + 2) % n, dx = p[j] - p[i], dz = p[j + 1] - p[i + 1], w = Math.hypot(dx, dz); if (w < 6) continue; const ux = dx / w, uz = dz / w, a = Math.atan2(-uz, ux);
      for (let t = 1.4; t < w - 1; t += 2.7) { const x = p[i] + ux * t + uz * s * (OUT - .8), z = p[i + 1] + uz * t - ux * s * (OUT - .8); if (r() < .94 && ok(x, z, .5, OUT - 1.6)) items.push(['hedge', x, z, a, .8, r()]); if (++k % 3 === 0) yield; }
      for (let t = 5 + r() * 3; t < w - 3; t += 11 + r() * 5) { const v = 6.4 + r() * 1.6, x = p[i] + ux * t + uz * s * v, z = p[i + 1] + uz * t - ux * s * v; if (ok(x, z, 1.4, 5.8)) items.push([r() < .6 ? 'tree_big' : r() < .5 ? 'tree_blossom' : 'tree_plane_b', x, z, r() * 6.28, .7 + r() * .25, r()]); yield; } } }
}
