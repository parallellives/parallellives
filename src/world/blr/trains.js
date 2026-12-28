// Trains on the elevated railway, to look at: silver cars with the colour of their line, on the left track, stopping at every station. You ride with src/play/metro.js, below ground.
// Where a train is follows from the time of day of the real world alone, so everybody sees the same one. Two shapes of cars for each line, the same few objects are used again and again.
import * as THREE from 'three';
import { Mesher, L } from '../../engine/mesher.js';
import { mats } from '../../engine/mats.js';
import { U } from '../../engine/gfx.js';
import { hex as c } from '../../engine/util.js';
const V = 19 /* metres a second */, ACC = .9, STOP = 26 /* seconds */, HEAD = 260 /* seconds from one train to the next */, CARS = 6, LEN = 22.2, SIDE = 2.15, NEAR = 650, MOST = 4;
const SILVER = c(0xd5d9db), GREY = c(0x8d9498), GLASS = c(0x15191d), BLACK = c(0x24272a), LAMP = c(0xfff4d8), RED = c(0xe0281c), WARM = [68, 62, 50];
// ---- the timetable of one line in one direction ----
// stops: how many metres along the track, the first and the last are the ends. -> { at(t): metres, total: seconds }
export function table(stops) {
  const legs = []; let t = 0; for (let i = 0; i + 1 < stops.length; i++) { const d = stops[i + 1] - stops[i], slow = d < V * V / ACC, up = slow ? Math.sqrt(d / ACC) : V / ACC, T = slow ? up * 2 : d / V + V / ACC; legs.push({ t, s: stops[i], d, up, T, top: ACC * up }); t += T + (i + 2 < stops.length ? STOP : 0); }
  return { total: t, at(x) { let q = legs[0]; for (const l of legs) { if (l.t > x) break; q = l; } const e = Math.min(x - q.t, q.T); return q.s + (e < q.up ? ACC * e * e / 2 : e > q.T - q.up ? q.d - ACC * (q.T - e) ** 2 / 2 : ACC * q.up * q.up / 2 + q.top * (e - q.up)); } };
}
// the track with its lengths, and the stations beside it
export function track(P, ups) {
  const n = P.length / 2, D = [0]; for (let i = 1; i < n; i++) D.push(D[i - 1] + Math.hypot(P[i * 2] - P[i * 2 - 2], P[i * 2 + 1] - P[i * 2 - 1])); const len = D[n - 1], on = s => { s = Math.max(0, Math.min(len, s)); let a = 0, b = n - 1; while (b - a > 1) { const m = a + b >> 1; if (D[m] <= s) a = m; else b = m; } const k = (s - D[a]) / (D[b] - D[a] || 1); return [P[a * 2] + (P[b * 2] - P[a * 2]) * k, P[a * 2 + 1] + (P[b * 2 + 1] - P[a * 2 + 1]) * k]; };
  const st = []; for (const u of ups) { let m = 1e9, s = 0; for (let i = 0; i < n; i++) { const d = Math.hypot(P[i * 2] - u[0], P[i * 2 + 1] - u[1]); if (d < m) { m = d; s = D[i]; } } if (m < 30) st.push(s); } st.sort((a, b) => a - b); const half = CARS * LEN / 2; const stops = [0, ...st.filter((s, i) => s > half + 40 && s < len - half - 40 && (!i || s - st[i - 1] > 250)), len]; return { len, on, there: table(stops), back: table(stops.map(s => len - s).reverse()) };
}
// kind: 0 a car in the middle, 1 the first, 2 the last (red lamps). lit: windows with light behind them, for the dark hours
function car(col, kind, lit) { // rails at 0, forwards is +z
  const head = kind > 0, PANE = lit ? L.glow : L.smooth, pane = lit ? WARM : GLASS, lamp = kind === 2 ? RED : LAMP;
  const M = new Mesher(), f = [0, 0, 1, 0, 0, 1], B = (x0, y0, z0, x1, y1, z1, la, cl, skip = '') => M.obox(f, x0, y0, z0, x1, y1, z1, la, cl, skip), W = 1.45, h = LEN / 2 - .25; B(-W, 1.05, -h, W, 3.55, head ? h - 1.1 : h, L.smooth, SILVER); B(-W + .25, 3.55, -h + .1, W - .25, 3.8, h - 1.2, L.smooth, GREY, 'b'); B(-W + .12, .55, -h + .6, W - .12, 1.05, h - .8, L.metal, BLACK); for (const z of [-7.6, 7.6]) { B(-1.1, .05, z - 1.3, 1.1, .6, z + 1.3, L.metal, BLACK, 'b'); }
  for (const s of [-1, 1]) { const x = s * (W + .012), a = Math.min(x, s * (W - .02)), b = Math.max(x, s * (W - .02)); B(a, 1.95, -h + .4, b, 2.95, head ? h - 1.7 : h - .4, PANE, pane, s > 0 ? 'l' : 'r'); B(a, 1.3, -h, b, 1.55, head ? h - 1.1 : h, L.smooth, col, s > 0 ? 'l' : 'r'); B(a, 3.2, -h, b, 3.34, head ? h - 1.1 : h, L.smooth, col, s > 0 ? 'l' : 'r'); for (const z of [-7.6, -2.55, 2.55, 7.6]) for (const q of [-.68, .02]) { const X = s * (W + .02), A = Math.min(X, s * W), E = Math.max(X, s * W); B(A, 1.1, z + q, E, 3.15, z + q + .66, L.smooth, SILVER, s > 0 ? 'l' : 'r'); const Y = s * (W + .028); B(Math.min(Y, s * W), 1.95, z + q + .12, Math.max(Y, s * W), 2.9, z + q + .54, PANE, pane, s > 0 ? 'l' : 'r'); } }
  if (head) { const v = (x, y, z) => [x, y, z], zb = h - 1.1, P = [[-W, 1.05, zb], [W, 1.05, zb], [W, 3.55, zb], [-W, 3.55, zb]], Q = [[-W + .16, 1.0, h], [W - .16, 1.0, h], [W - .3, 3.2, h - .55], [-W + .3, 3.2, h - .55]].map(q => v(...q)); M.quad(Q[0], Q[1], Q[2], Q[3], L.smooth, col); M.quad(P[1], Q[1], Q[0], P[0], L.smooth, BLACK); for (const [a, b] of [[1, 2], [2, 3], [3, 0]]) M.quad(Q[a], P[a], P[b], Q[b], L.smooth, SILVER); const at = (x, y) => { const k = (y - 1) / 2.2; return [x, y, h - .55 * k + .015]; }; M.quad(at(-1.05, 1.95), at(1.05, 1.95), at(.98, 3.05), at(-.98, 3.05), L.smooth, GLASS); for (const s of [-1, 1]) M.quad(at(s * .95 - .16, 1.35), at(s * .95 + .16, 1.35), at(s * .95 + .16, 1.55), at(s * .95 - .16, 1.55), L.glow, lamp); }
  return M.geo();
}
export class Trains {
  constructor(live, d, top, cols) { this.live = live; this.cols = cols; this.top = top; this.lines = d.lines.filter(l => l[1].length > 80).map(([id, P], i) => ({ id, i, ...track(P, d.ups) })); this.geo = {}; this.pool = []; this.m = new THREE.Matrix4(); }
  col(id) { return (this.cols[id] || this.cols.P)[0]; }
  shape(id, kind, lit, col) { return this.geo[id + kind + lit] ||= car(col, kind, lit); }
  // trains near a point at a time: [line, metres along it, direction]
  near(x, z, now, R = NEAR) { const l = []; for (const q of this.lines) for (const dir of [1, -1]) { const T = dir > 0 ? q.there : q.back, off = (now + q.i * 71 + (dir > 0 ? 0 : 130)) % HEAD; for (let t = off; t < T.total; t += HEAD) { const s = dir > 0 ? T.at(t) : q.len - T.at(t), [a, b] = q.on(s), d = Math.hypot(a - x, b - z); if (d < R) l.push([q, s, dir, d]); } } return l.sort((a, b) => a[3] - b[3]).slice(0, MOST); }
  update() {
    const L = this.live, c = L.gfx.cam?.position || L.game.cam.cam.position, l = L.hidden ? [] : this.near(c.x, c.z, this.now ?? Date.now() / 1000); const lit = U.uLamp.value > .35 ? 1 : 0; let n = 0; for (const [q, s, dir] of l) for (let i = 0; i < CARS; i++) {
      const m = s + ((CARS - 1) / 2 - i) * LEN * dir; if (m < 14 || m > q.len - 14) continue; /* the ends of the deck, where the track goes below ground */ const a = q.on(m + 7.6 * dir), b = q.on(m - 7.6 * dir), dx = a[0] - b[0], dz = a[1] - b[1], w = Math.hypot(dx, dz) || 1, ux = dx / w, uz = dz / w, x = (a[0] + b[0]) / 2 + uz * SIDE, z = (a[1] + b[1]) / 2 - ux * SIDE, kind = i === 0 ? 1 : i === CARS - 1 ? 2 : 0, turn = i === CARS - 1 ? -1 : 1;
      let o = this.pool[n]; if (!o) { o = this.pool[n] = new THREE.Mesh(this.shape(q.id, kind, lit, this.col(q.id)), mats.craft); o.matrixAutoUpdate = false; o.userData.env = 1; L.gfx.scene.add(o); } n++; o.visible = true; o.geometry = this.shape(q.id, kind, lit, this.col(q.id)); const X = ux * turn, Z = uz * turn; o.matrix.set(Z, 0, X, x, 0, 1, 0, this.top, -X, 0, Z, z, 0, 0, 0, 1); o.matrixWorldNeedsUpdate = true; }
    for (; n < this.pool.length; n++) this.pool[n].visible = false;
  }
  leave() { for (const o of this.pool) this.live.gfx.scene.remove(o); for (const k in this.geo) this.geo[k].dispose(); this.pool = []; this.geo = {}; }
}
