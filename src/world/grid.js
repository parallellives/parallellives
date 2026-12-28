// Finding a way on foot through a furnished room: a fine grid over the floor, and the shortest free way across it.
import { toUV, toXZ } from './core.js';
const N8 = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
export class Grid {
  // S: what stands there (Solids), box: [x0, z0, x1, z1], from: a point inside that people come in by; r: how wide a person is
  // f: a room that stands at an angle: { f: { mid }, n } as in core.js, the box is then [u0, v0, u1, v1] in the room's own directions
  constructor(S, box, y, from, r = .25, f = null) { this.S = S; this.T = f; this.x = box[0]; this.z = box[1]; this.y = y; this.g = .2; this.r = r; this.w = Math.ceil((box[2] - box[0]) / this.g) + 1; this.h = Math.ceil((box[3] - box[1]) / this.g) + 1; this.c = new Int8Array(this.w * this.h).fill(-1); this.reach = null; const s = this.cell(from[0], from[1]); this.start = this.nearFree(s); if (this.start != null) this.flood(); }
  cell(x, z) { if (this.T) [x, z] = toUV(this.T.f, this.T.n, x, z); const i = Math.round((x - this.x) / this.g), j = Math.round((z - this.z) / this.g); return i < 0 || j < 0 || i >= this.w || j >= this.h ? -1 : j * this.w + i; }
  pos(n) { const x = this.x + n % this.w * this.g, z = this.z + Math.floor(n / this.w) * this.g; return this.T ? toXZ(this.T.f, this.T.n, x, z) : [x, z]; }
  clear(x, z) { const q = this.S.push(x, z, this.r, this.y + .12); return Math.hypot(q[0] - x, q[1] - z) < .012; }
  ok(n) { if (n < 0) return false; if (this.c[n] < 0) { const [x, z] = this.pos(n); this.c[n] = this.clear(x, z) ? 1 : 0; } return this.c[n] === 1; }
  near(n, f) { if (n >= 0 && this.ok(n)) return n; return null; }
  nearFree(n, set) { if (n < 0) return null; const a = n % this.w, b = Math.floor(n / this.w); let best = null, bd = 1e9; for (let d = 0; d < 6; d++) { for (let i = -d; i <= d; i++) for (let j = -d; j <= d; j++) { if (Math.max(Math.abs(i), Math.abs(j)) !== d) continue; const p = a + i, q = b + j; if (p < 0 || q < 0 || p >= this.w || q >= this.h) continue; const m = q * this.w + p; if (this.ok(m) && (!set || set[m])) { const e = Math.hypot(i, j); if (e < bd) { bd = e; best = m; } } } if (best != null) return best; } return null; }
  flood() { const R = this.reach = new Uint8Array(this.w * this.h), q = [this.start]; R[this.start] = 1; for (let i = 0; i < q.length; i++) for (const m of this.next(q[i])) if (!R[m]) { R[m] = 1; q.push(m); } this.size = q.length; }
  *next(n) { const a = n % this.w, b = Math.floor(n / this.w); for (const [i, j] of N8) { const p = a + i, q = b + j; if (p < 0 || q < 0 || p >= this.w || q >= this.h) continue; const m = q * this.w + p; if (!this.ok(m)) continue; if (i && j && !(this.ok(b * this.w + p) && this.ok(q * this.w + a))) continue; yield m; } }
  // the closest place to stand for a spot { x, z, ... }, or null when nobody can get there
  free(s, max = .7) { const n = this.reach && this.nearFree(this.cell(s.x, s.z), this.reach); if (n == null) return null; const [x, z] = this.pos(n); if (Math.hypot(x - s.x, z - s.z) > max) return null; return { ...s, gx: s.x, gz: s.z, x, z }; }
  // way from one point to another as a list of points, or null
  path(x0, z0, x1, z1) {
    const a = this.nearFree(this.cell(x0, z0), this.reach), b = this.nearFree(this.cell(x1, z1), this.reach); if (a == null || b == null) return null; const from = new Int32Array(this.w * this.h).fill(-2), q = [b]; from[b] = -1; for (let i = 0; i < q.length && from[a] === -2; i++) for (const m of this.next(q[i])) if (from[m] === -2) { from[m] = q[i]; q.push(m); } if (from[a] === -2) return null;
    const P = []; for (let n = a; n >= 0; n = from[n]) P.push(this.pos(n)); const out = []; let i = 0; while (i < P.length - 1) { let j = Math.min(P.length - 1, i + 14); while (j > i + 1 && !this.line(P[i], P[j])) j--; out.push(P[j]); i = j; } return out.length ? out : [P[0]];
  }
  line(a, b) { const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(l / .12); for (let i = 1; i < n; i++) if (!this.clear(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) return false; return true; }
}
