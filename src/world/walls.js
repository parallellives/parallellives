// Old walls that run through a city: the city wall over the mountains and along the streets, the walls around palaces. They come from the map (tools/map/walls.py, assets/places/<place>/walls.json:
// [[0 city wall or 1 palace wall, x, z, x, z, ...], ...]) and follow the ground. Where a street or a path goes through, the piece simply ends.
import { L } from '../engine/mesher.js';
import { hex as c } from '../engine/util.js';
import { longWall } from './hanok.js';
const STONE = c(0xb9ae99), TOP = c(0xcfc6b2), CAP = c(0x98928a), H = 3.3, P = 4.35, STEP = 4;
// a line in short pieces that can follow a slope: [{ x, z, nx, nz }], n: to its side, longer at a corner
function line(p, step) { const q = []; for (let i = 1; i + 3 < p.length; i += 2) { const dx = p[i + 2] - p[i], dz = p[i + 3] - p[i + 1], n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / step)); for (let k = 0; k < n; k++) q.push({ x: p[i] + dx * k / n, z: p[i + 1] + dz * k / n }); } q.push({ x: p.at(-2), z: p.at(-1) }); q.forEach((v, i) => { let ux = 0, uz = 0; for (const [a, b] of [[q[i - 1], v], [v, q[i + 1]]]) if (a && b) { const l = Math.hypot(b.x - a.x, b.z - a.z) || 1; ux += (b.x - a.x) / l; uz += (b.z - a.z) / l; } const l = Math.hypot(ux, uz) || 1, m = i && i < q.length - 1 ? Math.min(1.5, 2 / Math.max(l, 1)) : 1; v.nx = -uz / l * m; v.nz = ux / l * m; }); return q; }
// a length of masonry between two of those points, t to each side of the line, from y0 to y1 above the ground. ends: 1 the first, 2 the last
function bar(M, A, B, t, y0, y1, la, col, ends = 0) {
  const q = (v, s, y) => [v.x + v.nx * t * s, v.y + y, v.z + v.nz * t * s]; M.quad(q(A, 1, y0), q(B, 1, y0), q(B, 1, y1), q(A, 1, y1), la, col); M.quad(q(B, -1, y0), q(A, -1, y0), q(A, -1, y1), q(B, -1, y1), la, col); M.quad(q(A, 1, y1), q(B, 1, y1), q(B, -1, y1), q(A, -1, y1), la, col);
  if (ends & 1) M.quad(q(A, -1, y0), q(A, 1, y0), q(A, 1, y1), q(A, -1, y1), la, col); if (ends & 2) M.quad(q(B, 1, y0), q(B, -1, y0), q(B, -1, y1), q(B, 1, y1), la, col);
}
const between = (A, B, t) => { const o = {}; for (const k in A) o[k] = A[k] + (B[k] - A[k]) * t; return o; };
export async function oldWalls(live, url) {
  const all = await fetch(url).then(r => r.ok ? r.json() : []).catch(() => []), cells = new Map(), tiles = new Map(), at = (m, k) => m.get(k) || m.set(k, []).get(k), y = (x, z) => live.rivers?.hill?.h(x, z) || 0;
  for (const p of all) { const pal = p[0] === 1, q = line(p, pal ? 9 : STEP), f = line(p, pal ? 30 : 12); for (const l of [q, f]) for (const v of l) v.y = y(v.x, v.z); for (let i = 0; i + 1 < q.length; i++) at(cells, Math.floor((q[i].x + q[i + 1].x) / 500) + ',' + Math.floor((q[i].z + q[i + 1].z) / 500)).push([q[i], q[i + 1], pal, (i ? 0 : 1) | (i + 2 < q.length ? 0 : 2)]); for (let i = 0; i + 1 < f.length; i++) at(tiles, Math.floor((f[i].x + f[i + 1].x) / 2000) + ',' + Math.floor((f[i].z + f[i + 1].z) / 2000)).push([f[i], f[i + 1], pal]); }
  for (const [k, l] of cells) { const [ci, cj] = k.split(',').map(Number); live.sites.push({ id: 'walls ' + k, x: ci * 250 + 125, z: cj * 250 + 125, *build(S) {
    let n = 0; const M = S.M; for (const [A, B, pal, ends] of l) { if (pal) longWall(S, [A.x, A.z], [B.x, B.z], 3.6, 1); else {
      bar(M, A, B, .75, -.9, H, L.ashlar, STONE, ends); bar(M, A, B, .82, H, H + .14, L.granite, CAP, ends); const a = between(A, B, .05), b = between(A, B, .95); bar(M, a, b, .3, H + .14, P - .1, L.ashlar, TOP, 3); bar(M, a, b, .38, P - .1, P, L.granite, CAP, 3); S.wall(A.x, A.z, B.x, B.z, 1.6, Math.max(A.y, B.y) + P); } if (++n % 12 === 0) yield; } } }); }
  live.town.walls = { far(M, i, j) { for (const [A, B, pal] of tiles.get(i + ',' + j) || []) bar(M, A, B, pal ? .2 : .55, -1, pal ? 2.9 : P - .3, L.ashlar, pal ? c(0xa9a294) : STONE); } };
}
