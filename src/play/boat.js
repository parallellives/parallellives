// How a boat moves: pushed and turned by its engine, sliding sideways in a bend, slow and nose up at first, then up on the water; waves, quays, beaches and other boats.
import { clamp, damp } from '../engine/util.js';
import { U } from '../engine/gfx.js';
import { Car } from './car.js';
import { ISLE, BEACH, PIER, AIR, WAY, WATER_Y, groundY } from '../world/plan.js';
import { shore, surface } from './water.js';
import { inside } from './frame.js';
const sm = (a, b, t) => { t = clamp((t - a) / (b - a)); return t * t * (3 - 2 * t); };
// pull: strongest push from standstill (m/s²); power: watts per kilo; top: m/s; hump: the speed at which it climbs onto the water; turn: how quickly it comes round (rad/s); jet: no push, no steering; draught: water it needs; lean: how far into the bend; hull: the points of the outline that can touch something
export const HULL = {
  motorboat: { pull: 4.4, power: 74, top: 17.5, hump: 5, turn: .82, draught: .5, lean: .5, heavy: 1.6, lift: .15, hull: [[0, 3.4], [.62, 2.4], [-.62, 2.4], [1.1, 1], [-1.1, 1], [1.2, -1], [-1.2, -1], [1.08, -3], [-1.08, -3], [0, -3.6]] },
  jetski: { pull: 7.4, power: 106, top: 22, hump: 3.6, turn: 1.5, jet: 1, draught: .34, lean: .9, heavy: .3, lift: .10, hull: [[0, 1.62], [.36, 1], [-.36, 1], [.56, 0], [-.56, 0], [.5, -1.45], [-.5, -1.45]] },
};
// how much water there is for a boat; less than nothing where it cannot go at all
export function water(x, z, dock) {
  const L = shore(); if (L) return L.open_(x, z, 0, true) ? WATER_Y - L.under(x, z) : -9; if (dock && !dock.open_(x, z, 0, true)) return -9;
  if (x > ISLE.x0 - .7 && x < ISLE.x1 + .7 && z > ISLE.z0 - .7 && (z < ISLE.z1 + .7 && (x < BEACH.x0 || x > BEACH.x1) || z < ISLE.z1)) return -9; if (x > PIER.x0 - .1 && x < PIER.x1 + .1 && z > PIER.z0 && z < PIER.z1 + .1) return -9; if (x < ISLE.x0 && (x > AIR.x0 - .7 && x < AIR.x1 + .7 && z > AIR.z0 - .7 && z < AIR.z1 + .7 || x > AIR.x1 && Math.abs(z - WAY.z) < WAY.half + .5)) return -9; return WATER_Y - (z > BEACH.z0 && x > BEACH.x0 && x < BEACH.x1 ? groundY(x, z) : -6); }
// the sea a boat feels: long low waves outside, hardly any behind the moles
export function swell(x, z, t, k) { const y = surface(x, z, t); x += U.uSeaO.value.x; z += U.uSeaO.value.y; return y + k * (.12 * Math.sin(.115 * (x * .8 + z * .6) - t * .95) + .08 * Math.sin(.24 * (z * .86 - x * .5) - t * 1.5 + 1) + .035 * Math.sin(.6 * (x * .3 + z * .95) + t * 2.1)); }
export const calm = (x, z, d) => { const q = shore()?.calm, s = q && x > q[0] && x < q[2] && z > q[1] && z < q[3] ? .16 : 1; return s * sm(.4, 4.5, d); };
export class Boat extends Car {
  constructor(game, o) { super(game, o); this.S = HULL[this.kind] || HULL.motorboat; this.two = this.kind === 'jetski'; this.bike = false; this.boat = true; this.I = (this.K.L ** 2 + (this.K.W * 2) ** 2) / 12; this.vy = 0; this.thr = 0; this.slap = 0; this.aground = 0; this.deep = 5; this.wy = undefined; }
  get t() { return this.game.water?.t || 0; }
  // gas -1..1, steer -1 (left)..1 (right), hand: take the way off her
  update(dt, gas, steer, hand) {
    const S = this.S, v0 = this.v; if (this.kx || this.kz) { const s = Math.sin(this.yaw), c = Math.cos(this.yaw); this.v += this.kx * s + this.kz * c; this.l += this.kx * c - this.kz * s; this.kx = this.kz = 0; } this.slide = 0; this.sand = false;
    const n = Math.max(1, Math.ceil(dt / .01)), h = dt / n; for (let i = 0; i < n; i++) this.sail(h, gas, steer, hand); if (dt) this.hits(dt); this.float(dt, gas); this.brake = 0; this.ax = dt ? damp(this.ax, clamp((this.v - v0) / dt, -9, 9), 8, dt) : 0; this.slip = Math.abs(this.v) > 2 ? Math.atan2(this.l, Math.abs(this.v)) : 0; }
  // how far she is up on the water: 0 ploughing along, 1 gliding
  get plane() { return sm(this.S.hump * .8, this.S.hump * 1.75, this.v); }
  sail(h, gas, steer, hand) {
    let { v, l, w } = this; const S = this.S, sp = Math.abs(v), p = sm(S.hump * .8, S.hump * 1.75, v); this.steer += (steer * .62 - this.steer) * (1 - Math.exp(-(steer ? 6 : 8) * h)); const want = hand ? -Math.sign(v) * Math.min(1, sp * .5) * .55 : gas; this.thr += (want - this.thr) * (1 - Math.exp(-(Math.abs(want) > Math.abs(this.thr) ? 3.2 : 5) * h)); const g = this.thr;
    const push = g > 0 ? Math.min(S.pull, S.power / Math.max(sp, 1)) * g : S.pull * .42 * g * (v > 0 ? 1.5 : 1), top = Math.min(S.pull, S.power / S.top), c0 = top * .3, k1 = S.pull * .66 / S.hump ** 2, drag = v > 0 ? (1 - p) * Math.min(k1 * v * v, S.pull * .7) + p * (c0 + (top - c0) * (v / S.top) ** 2) : .55 * v * v; const ax = push - Math.sign(v) * (drag + Math.min(.12, sp));
    // the engine pushes the stern round: hard with a lot of gas, a little from the water running past, not at all when she drifts
    const flow = Math.max(0, S.jet ? .10 : .34) * clamp(sp / 5), auth = clamp(Math.abs(g) * (.62 + .5 * clamp(sp / 4)) + flow, 0, 1.05), slow = 1 / (1 + (sp / (S.top * .92)) ** 2), dir = v < -.3 || g < -.05 && v < 1 ? -.55 : 1, turn = -this.steer / .62 * S.turn * auth * slow * dir * (1 - this.aground * .7);
    w += (turn - w) * (1 - Math.exp(-(1.9 + sp * .09) * h)); const side = -l * (.8 + (S.jet ? .30 : .24) * sp); v += (ax + w * l) * h; l += (side - this.w * v) * h; if (this.aground) { const off = v * (this.bow || 1) < 0 ? .12 : 1, k = Math.exp(-this.aground * 9 * off * h); v = Math.sign(v) * Math.max(0, Math.abs(v) - this.aground * .9 * off * h) * k; l *= k; } /* hard to go further up, easy to get off again */ if (sp < .05 && !want) v *= .9; this.v = v; this.l = l; this.w = w; this.ay = side; this.move(h);
  }
  // up and down, nose and lean: a weight on a spring over the waves
  float(dt, gas) {
    const S = this.S, t = this.t, K = this.K, s = Math.sin(this.yaw), c = Math.cos(this.yaw), L = K.L * .36, W = K.W * .8, k = calm(this.x, this.z, this.deep), at = (x, z) => swell(this.x + x * c + z * s, this.z - x * s + z * c, t, k), f = at(0, L), r = at(0, -L), a = at(W, 0), b = at(-W, 0), sp = Math.abs(this.v), p = this.plane, hump = Math.exp(-(((sp - S.hump * .85) / (S.hump * .5)) ** 2)) * clamp(this.thr); let y = (f + r + a + b) / 4 + p * S.lift - hump * .05; if (this.aground) y = Math.max(y, WATER_Y + (S.draught - this.deep) * .8);
    const n = Math.max(1, Math.ceil(dt / .017)), h = dt / n, chop = k * p * .05 * clamp(sp / S.top); for (let i = 0; i < n; i++) { this.ct = (this.ct || 0) + h * sp; const Y = y + chop * (Math.sin(this.ct * .9) + Math.sin(this.ct * .53 + 2)), was = this.vy; this.vy += ((Y - this.y) * 46 - this.vy * 7.5) * h; this.y += this.vy * h; if (was < -.12 && this.vy > was + .02 && p > .5 && this.y < Y) this.slap = Math.max(this.slap, clamp(-was * 2.2)); }
    if (Math.abs(this.y - y) > 1) { this.y = y; this.vy = 0; } this.slap = Math.max(0, this.slap - dt * 2.5); const tp = Math.atan2(r - f, 2 * L) - hump * (S.jet ? .15 : .115) - p * .028 - clamp(this.vy * .06, -.05, .05) + clamp(-this.ax * .006, -.05, .05) - this.aground * .03, tr = Math.atan2(a - b, 2 * W) - clamp(this.w * this.v / 9.81 * S.lean, -.62, .62);
    this.pitch = damp(this.pitch, clamp(tp, -.3, .2), 5, dt); this.roll = damp(this.roll, tr, S.jet ? 6 : 4.5, dt); }
  // against walls and the bottom, posts, moored boats and those under way
  hits(dt) {
    const G = this.game, B = G.boats, S = this.S, dock = B?.dock; let ground = 0, end = 0; const yaw0 = this.yaw, s = Math.sin(yaw0), c = Math.cos(yaw0); this.deep = water(this.x, this.z, dock);
    for (const [u, z] of S.hull) { const x = this.x + u * c + z * s, q = this.z - u * s + z * c, d = water(x, q, dock); if (d >= S.draught) continue; if (d > -5) { const g = clamp((S.draught - d) / .5); if (g > ground) { ground = g; end = z; } if (d > -.1) continue; } const e = this.escape(x, q, d > -5 ? 0 : .05, dock); if (e) this.touch(e[0], e[1], u, z, d <= -5); }
    if (ground) this.bow = Math.sign(end) || 1; this.aground = damp(this.aground, ground, 12, dt); if (this.aground < .02) this.aground = 0; if (ground > .3) { const e = this.escape(this.x + s * S.hull[0][1] * .5, this.z + c * S.hull[0][1] * .5, S.draught, dock); if (e) { const l = Math.hypot(e[0], e[1]) || 1; this.x += e[0] / l * .35 * dt; this.z += e[1] / l * .35 * dt; } }
    const W = G.world.solids; for (const z of [S.hull[0][1] - this.K.W, 0, -this.K.L / 2 + this.K.W]) { const x = this.x + s * z, q = this.z + c * z, [a, b, hit] = W.push(x, q, this.K.W * .94, WATER_Y + .25, true); if (hit) this.touch(a - x, b - q, 0, z, true, hit); }
    for (const q of B ? B.moving(this) : []) for (const z of [S.hull[0][1] - this.K.W, 0, -this.K.L / 2 + this.K.W]) { const x = this.x + s * z, y = this.z + c * z, [ex, ez] = inside(q, x, y), m = this.K.W + q.K.W, f = clamp(ez, -(q.K.L / 2 - q.K.W), q.K.L / 2 - q.K.W), dz = ez - f, d = Math.hypot(ex, dz); if (d >= m || d < .01) continue; const Y = q.yaw ?? q.a, qs = Math.sin(Y), qc = Math.cos(Y), nx = ex / d, nz = dz / d; this.touch((nx * qc + nz * qs) * (m - d), (nz * qc - nx * qs) * (m - d), 0, z, true, q, q); }
    const X = B?.limit; if (X) { this.x = clamp(this.x, X.x0, X.x1); this.z = clamp(this.z, X.z0, X.z1); } }
  // the shortest way from a point back to where there is d metres of water
  escape(x, z, d, dock) { for (const r of [.12, .3, .6, 1, 1.6, 2.4, 3.4]) { let ex = 0, ez = 0, n = 0; for (let i = 0; i < 20; i++) { const a = i * .31416, sx = Math.sin(a), sz = Math.cos(a); if (water(x + sx * r, z + sz * r, dock) > d) { ex += sx; ez += sz; n++; } } const l = Math.hypot(ex, ez); if (!n || l < .05) continue; ex /= l; ez /= l; let a = 0, b = r * 1.05; if (water(x + ex * b, z + ez * b, dock) <= d) b = r * 1.7; for (let i = 0; i < 7; i++) { const m = (a + b) / 2; if (water(x + ex * m, z + ez * m, dock) > d) b = m; else a = m; } return [ex * b, ez * b]; } return null; }
  // a push at the point u, z of the hull, with the turn and the loss of speed that come with it
  touch(dx, dz, u, z, hard, what, other) {
    const m = Math.hypot(dx, dz); if (m < 1e-4) return; const nx = dx / m, nz = dz / m, s = Math.sin(this.yaw), c = Math.cos(this.yaw); this.x += dx; this.z += dz; const lx = u * c + z * s, lz = z * c - u * s, ov = other ? [Math.sin(other.yaw ?? other.a) * (other.v || 0), Math.cos(other.yaw ?? other.a) * (other.v || 0)] : [0, 0], vx = s * this.v + c * this.l + this.w * lz - ov[0], vz = c * this.v - s * this.l - this.w * lx - ov[1], vn = vx * nx + vz * nz; if (vn >= 0) return; // the point moves with w × r
    const tq = lz * nx - lx * nz, mine = this.S.heavy, k = other ? mine / (HULL[other.kind]?.heavy || 60) : 0, inv = 1 + tq * tq / this.I + k, j = -vn * (hard ? 1.22 : 1.02) / inv, tx = vx - nx * vn, tz = vz - nz * vn, tl = Math.hypot(tx, tz), fr = tl > .1 ? Math.min(j * .12, tl * .3) / tl : 0, jx = nx * j - tx * fr, jz = nz * j - tz * fr;
    this.v += jx * s + jz * c; this.l += jx * c - jz * s; this.w = clamp(this.w + (lz * jx - lx * jz) / this.I, -2.4, 2.4); if (other && other.kind !== 'ferry') { other.kx = clamp((other.kx || 0) - nx * j * k, -6, 6); other.kz = clamp((other.kz || 0) - nz * j * k, -6, 6); } if (hard && -vn > .7) this.game.bus.emit('crash', this, -vn * .8, what || null); }
}
