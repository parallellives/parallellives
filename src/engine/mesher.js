// Geometry builder: everything static is merged into a few big meshes that share one texture-array material.
import * as THREE from 'three';
export const LAYERS = ['asphalt', 'slabs', 'granite', 'setts', 'brick_red', 'brick_dark', 'brick_buff', 'brick_pale', 'ashlar', 'plaster', 'concrete', 'cladding', 'ribbed', 'planks', 'parquet', 'tiles', 'slate', 'clay', 'grass', 'sand', 'carpet', 'smooth'];
export const L = Object.fromEntries(LAYERS.map((n, i) => [n, i]));
Object.assign(L, { paint: 24, bars: 25, metal: 26, glow: 27, neon: 28, steel: 29, mesh: 30, awning: 31 });
export { rng, hex } from './util.js';
const WHITE = [255, 255, 255];
class Buf { constructor(T, n) { this.T = T; this.a = new T(n); this.n = 0; } need(k) { if (this.n + k > this.a.length) { const b = new this.T(Math.max(this.a.length * 2, this.n + k)); b.set(this.a); this.a = b; } } done() { return this.a.slice(0, this.n); } }
// In a city 40 km wide a texture on the ground is not counted from the middle of the map but from a round place nearby, or its numbers would be too big for the graphics card and it would tremble.
const from = [0, 0], round = v => Math.abs(v) < 4096 ? 0 : Math.round(v / 2048) * 2048; export const texturesFrom = (x, z) => { from[0] = round(x); from[1] = round(z); };
export class Mesher {
  // x, z: where it will stand, if that is not near the player
  constructor(x, z) { this.o0 = x === undefined ? from[0] : round(x); this.o1 = z === undefined ? from[1] : round(z); this.p = new Buf(Float32Array, 3000); this.nn = new Buf(Int8Array, 4000); this.t = new Buf(Float32Array, 2000); this.l = new Buf(Uint8Array, 4000); this.i = new Buf(Uint32Array, 3000); this.v = 0; }
  vert(x, y, z, nx, ny, nz, u, v, la, c) { if (u === x && (this.o0 || this.o1)) { if (v === -z) { u -= this.o0; v += this.o1; } else if (v === z) { u -= this.o0; v -= this.o1; } } const { p, nn, t, l } = this; p.need(3); nn.need(4); t.need(2); l.need(4); let k = p.n; p.a[k] = x; p.a[k + 1] = y; p.a[k + 2] = z; p.n += 3; k = nn.n; nn.a[k] = nx * 127; nn.a[k + 1] = ny * 127; nn.a[k + 2] = nz * 127; nn.n += 4; k = t.n; t.a[k] = u; t.a[k + 1] = v; t.n += 2; k = l.n; l.a[k] = la; l.a[k + 1] = c[0]; l.a[k + 2] = c[1]; l.a[k + 3] = c[2]; l.n += 4; return this.v++; }
  tri(a, b, c) { this.i.need(3); const i = this.i; i.a[i.n++] = a; i.a[i.n++] = b; i.a[i.n++] = c; }
  // four corners counter-clockwise seen from outside; uv in metres
  quad(a, b, c, d, la, col = WHITE, uv) {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2]; let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const m = Math.hypot(nx, ny, nz) || 1; nx /= m; ny /= m; nz /= m;
    let U; if (uv) U = uv; else if (Math.abs(ny) > .7) U = [a, b, c, d].map(q => [q[0], -q[2]]); else { const h = Math.hypot(nx, nz) || 1, rx = nz / h, rz = -nx / h, s = Math.round((this.o0 * rx + this.o1 * rz) / 64) * 64; U = [a, b, c, d].map(q => [q[0] * rx + q[2] * rz - s, q[1]]); }
    const k = [a, b, c, d].map((q, i) => this.vert(q[0], q[1], q[2], nx, ny, nz, U[i][0], U[i][1], la, col)); this.tri(k[0], k[1], k[2]); this.tri(k[0], k[2], k[3]);
  }
  flat(x0, z0, x1, z1, y, la, col = WHITE) { this.quad([x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0], la, col); }
  // axis-aligned box; skip: string of faces to leave out among n s e w t b
  box(x0, y0, z0, x1, y1, z1, la, col = WHITE, skip = 'b') {
    if (!skip.includes('s')) this.quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], la, col); if (!skip.includes('n')) this.quad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], la, col);
    if (!skip.includes('e')) this.quad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], la, col); if (!skip.includes('w')) this.quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], la, col);
    if (!skip.includes('t')) this.quad([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], la, col); if (!skip.includes('b')) this.quad([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], la, col);
  }
  // the same in a room that stands at any angle. f: [x, z, ux, uz, vx, vz], where the room begins and which way its two sides run; planks and tiles follow the room
  obox(f, x0, y0, z0, x1, y1, z1, la, col = WHITE, skip = 'b') {
    const p = (x, y, z) => [f[0] + f[2] * x + f[4] * z, y, f[1] + f[3] * x + f[5] * z], U = [[x0, -z1], [x1, -z1], [x1, -z0], [x0, -z0]]; this.quad(p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1), la, col); this.quad(p(x1, y0, z0), p(x0, y0, z0), p(x0, y1, z0), p(x1, y1, z0), la, col); this.quad(p(x1, y0, z1), p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1), la, col); this.quad(p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1), p(x0, y1, z0), la, col);
    if (!skip.includes('t')) this.quad(p(x0, y1, z1), p(x1, y1, z1), p(x1, y1, z0), p(x0, y1, z0), la, col, U); if (!skip.includes('b')) this.quad(p(x0, y0, z0), p(x1, y0, z0), p(x1, y0, z1), p(x0, y0, z1), la, col, [U[3], U[2], U[1], U[0]]);
  }
  // upright prism with n sides, r0 at the bottom and r1 at the top
  cyl(x, y0, z, r0, y1, r1, n, la, col = WHITE, cap = true) {
    const b = this.v; for (let i = 0; i <= n; i++) { const a = i / n * 6.283185, c = Math.cos(a), s = Math.sin(a), k = (r0 - r1) / Math.max(.01, y1 - y0), m = Math.hypot(1, k); this.vert(x + c * r0, y0, z + s * r0, c / m, k / m, s / m, i / n * 6.28 * r0, y0, la, col); this.vert(x + c * r1, y1, z + s * r1, c / m, k / m, s / m, i / n * 6.28 * r0, y1, la, col); }
    for (let i = 0; i < n; i++) { const k = b + i * 2; this.tri(k, k + 1, k + 3); this.tri(k, k + 3, k + 2); }
    if (cap) { const c0 = this.vert(x, y1, z, 0, 1, 0, x, z, la, col), s = this.v; for (let i = 0; i <= n; i++) { const a = i / n * 6.283185; this.vert(x + Math.cos(a) * r1, y1, z + Math.sin(a) * r1, 0, 1, 0, x + Math.cos(a) * r1, z + Math.sin(a) * r1, la, col); } for (let i = 0; i < n; i++) this.tri(c0, s + i + 1, s + i); }
  }
  bar(a, b, r, la, col = WHITE, n = 5) { // a rod between two points
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], m = Math.hypot(...d) || 1, w = d.map(q => q / m), h = Math.abs(w[1]) > .9 ? [1, 0, 0] : [0, 1, 0]; const cr = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]]; let u = cr(h, w); const um = Math.hypot(...u); u = u.map(q => q / um); const v = cr(w, u), s = this.v;
    for (let i = 0; i <= n; i++) { const t = i / n * 6.283185, c = Math.cos(t), e = Math.sin(t), N = [0, 1, 2].map(k => u[k] * c + v[k] * e); this.vert(a[0] + N[0] * r, a[1] + N[1] * r, a[2] + N[2] * r, ...N, i / n, 0, la, col); this.vert(b[0] + N[0] * r, b[1] + N[1] * r, b[2] + N[2] * r, ...N, i / n, m, la, col); }
    for (let i = 0; i < n; i++) { const k = s + i * 2; this.tri(k, k + 3, k + 1); this.tri(k, k + 2, k + 3); }
  }
  // tells how many corners there are up to here
  mark(f) { f(this.v); }
  geo() {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(this.p.done(), 3)); g.setAttribute('normal', new THREE.BufferAttribute(this.nn.done(), 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(this.t.done(), 2)); g.setAttribute('aL', new THREE.BufferAttribute(this.l.done(), 4, false)); g.setIndex(new THREE.BufferAttribute(this.v < 65536 ? new Uint16Array(this.i.done()) : this.i.done(), 1)); g.computeBoundingSphere(); g.computeBoundingBox(); return g;
  }
}
// the same, but it only notes down what to make until there is time for it: work(ms) goes on with it and says whether everything is made
export class Notes extends Mesher {
  constructor() { super(); this.ops = []; this.at = 0; this.now = false; }
  work(ms = 1e9) { const t = performance.now(); let n = 0; this.now = true; try { while (this.at < this.ops.length) { const o = this.ops[this.at++]; Mesher.prototype[o[0]].apply(this, o[1]); if ((++n & 31) === 0 && performance.now() - t > ms) return false; } } finally { this.now = false; } this.ops = []; this.at = 0; return true; }
}
for (const f of ['quad', 'flat', 'box', 'obox', 'cyl', 'bar', 'mark']) Notes.prototype[f] = function (...a) { if (this.now) Mesher.prototype[f].apply(this, a); else this.ops.push([f, a]); };
// window glass: uv is the position inside the room behind it, aG = room width, room height, seed, kind
export class Glazer {
  constructor() { this.p = new Buf(Float32Array, 3000); this.nn = new Buf(Int8Array, 4000); this.t = new Buf(Float32Array, 2000); this.g = new Buf(Float32Array, 4000); this.i = new Buf(Uint32Array, 3000); this.v = 0; }
  quad(P, n, uv, g) { for (let k = 0; k < 4; k++) { this.p.need(3); this.nn.need(4); this.t.need(2); this.g.need(4); this.p.a.set(P[k], this.p.n); this.p.n += 3; this.nn.a.set([n[0] * 127, n[1] * 127, n[2] * 127, 0], this.nn.n); this.nn.n += 4; this.t.a.set(uv[k], this.t.n); this.t.n += 2; this.g.a.set(g, this.g.n); this.g.n += 4; } this.i.need(6); const v = this.v; this.i.a.set([v, v + 1, v + 2, v, v + 2, v + 3], this.i.n); this.i.n += 6; this.v += 4; }
  geo() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(this.p.done(), 3)); g.setAttribute('normal', new THREE.BufferAttribute(this.nn.done(), 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(this.t.done(), 2)); g.setAttribute('aG', new THREE.BufferAttribute(this.g.done(), 4)); g.setIndex(new THREE.BufferAttribute(this.i.done(), 1)); g.computeBoundingSphere(); return g; }
}
// one side of a building: x runs right along the wall seen from the street, y up, z outwards
export class Face {
  constructor(m, glass, ox, oz, dir, w) { this.m = m; this.gl = glass; const D = Array.isArray(dir) ? dir : { s: [1, 0, 0, 1], n: [-1, 0, 0, -1], e: [0, -1, 1, 0], w: [0, 1, -1, 0] }[dir]; this.rx = D[0]; this.rz = D[1]; this.nx = D[2]; this.nz = D[3]; this.ox = ox; this.oz = oz; this.w = w; this.dir = dir; }
  at(x, y, z = 0) { return [this.ox + this.rx * x + this.nx * z, y, this.oz + this.rz * x + this.nz * z]; }
  q(x0, y0, x1, y1, z, la, c, uv) { if (x1 - x0 < .005 || y1 - y0 < .005) return; this.m.quad(this.at(x0, y0, z), this.at(x1, y0, z), this.at(x1, y1, z), this.at(x0, y1, z), la, c, uv); }
  // box standing out of the wall; o: which of l r t b f to draw
  bx(x0, y0, z0, x1, y1, z1, la, c, o = 'lrtbf') {
    const A = (x, y, z) => this.at(x, y, z), m = this.m; if (o.includes('f')) m.quad(A(x0, y0, z1), A(x1, y0, z1), A(x1, y1, z1), A(x0, y1, z1), la, c); if (o.includes('l')) m.quad(A(x0, y0, z0), A(x0, y0, z1), A(x0, y1, z1), A(x0, y1, z0), la, c); if (o.includes('r')) m.quad(A(x1, y0, z1), A(x1, y0, z0), A(x1, y1, z0), A(x1, y1, z1), la, c);
    if (o.includes('t')) m.quad(A(x0, y1, z1), A(x1, y1, z1), A(x1, y1, z0), A(x0, y1, z0), la, c); if (o.includes('b')) m.quad(A(x0, y0, z0), A(x1, y0, z0), A(x1, y0, z1), A(x0, y0, z1), la, c);
  }
  // inside faces of an opening
  reveal(x0, y0, x1, y1, d, la, c) { const A = (x, y, z) => this.at(x, y, z), m = this.m; m.quad(A(x0, y0, 0), A(x0, y0, -d), A(x0, y1, -d), A(x0, y1, 0), la, c); m.quad(A(x1, y0, -d), A(x1, y0, 0), A(x1, y1, 0), A(x1, y1, -d), la, c); m.quad(A(x0, y1, -d), A(x1, y1, -d), A(x1, y1, 0), A(x0, y1, 0), la, c); m.quad(A(x0, y0, 0), A(x1, y0, 0), A(x1, y0, -d), A(x0, y0, -d), la, c); }
  glass(x0, y0, x1, y1, z, rx, ry, rw, rh, seed, kind) { this.gl.quad([this.at(x0, y0, z), this.at(x1, y0, z), this.at(x1, y1, z), this.at(x0, y1, z)], [this.nx, 0, this.nz], [[x0 - rx, y0 - ry], [x1 - rx, y0 - ry], [x1 - rx, y1 - ry], [x0 - rx, y1 - ry]], [rw, rh, seed, kind]); }
}
