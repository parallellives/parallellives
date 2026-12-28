// Driving physics: weight, grip, slides, leaning, kerbs and bumps. Everything is per kilogram, so forces are accelerations.
import { clamp, damp } from '../engine/util.js';
import { KINDS } from '../life/traffic.js';
import { AIR, WAY, ISLE, BEACH, WATER_Y, onPier, elsewhere } from '../world/plan.js';
import { bed } from './water.js';
const G = 9.81;
// pull: strongest push from standstill (m/s²); power: watts per kilo; top: m/s; grip: how hard the tyres hold (1 = one g); brake (m/s²); lock: largest steering angle; soft: how much the body leans; heavy: against other cars
const STOP = 1.8; // how much harder S brakes than a real vehicle (brake below): the way to a stop is a little more than half as long
const SPEC = {
  sedan: { pull: 6.4, power: 118, top: 50, grip: 1.08, brake: 10.5, lock: .62, soft: 1, heavy: 1 }, hatch: { pull: 6.2, power: 104, top: 45, grip: 1.10, brake: 10.8, lock: .66, soft: .9, heavy: .9 }, suv: { pull: 6, power: 112, top: 46, grip: 1, brake: 10, lock: .60, soft: 1.35, heavy: 1.25 }, taxi: { pull: 6.4, power: 112, top: 48, grip: 1.05, brake: 10.4, lock: .66, soft: 1.1, heavy: 1.05 },
  van: { pull: 4.6, power: 70, top: 38, grip: .92, brake: 9, lock: .64, soft: 1.5, heavy: 1.5 }, bus: { pull: 2.7, power: 34, top: 25, grip: .8, brake: 7, lock: .78, soft: 1.4, heavy: 7 }, scooter: { pull: 3.4, power: 14, top: 8.3, grip: .8, brake: 6, lock: .62, soft: 0, heavy: .06 },
  motorbike: { pull: 8.6, power: 250, top: 62, grip: 1.12, brake: 9.6, lean: .76, soft: 0, heavy: .16 }, cruiser: { pull: 7, power: 135, top: 47, grip: 1, brake: 8.8, lean: .66, soft: 0, heavy: .22 },
  auto: { pull: 3.4, power: 24, top: 16.5, grip: .84, brake: 7, lock: .78, soft: 1.5, heavy: .5 }, gearless: { pull: 5, power: 58, top: 23, grip: .98, brake: 8, lean: .62, soft: 0, heavy: .15 },
};
// the ground under a wheel at x, z of the car's own space: next to the pier it is the sand, not the deck, and past the edge of the island it is what the middle of the car stands on
const under = (game, c, yaw, x, z) => { const s = Math.sin(yaw), k = Math.cos(yaw), X = c.x + x * k + z * s, Z = c.z - x * s + z * k, g = onPier(X, Z) && !onPier(c.x, c.z) ? bed(X, Z) : game.groundAt(X, Z, 1); if (g > -5) return g; const m = game.groundAt(c.x, c.z, 1); return m > -5 ? m : c.y || 0; };
const feet = K => [K.W * .84, K.L * .30], four = (game, c, yaw, K) => { const [W, L] = feet(K); return [[W, L], [-W, L], [W, -L], [-W, -L]].map(q => under(game, c, yaw, ...q)); }, tilt = (Y, K) => { const [W, L] = feet(K); return [Math.atan2((Y[2] + Y[3] - Y[0] - Y[1]) / 2, 2 * L), Math.atan2((Y[0] + Y[2] - Y[1] - Y[3]) / 2, 2 * W)]; };
// a vehicle somebody left, or one seen from outside, stands on its wheels wherever it is; only: just the wheels, the rest is known already
export function rest(game, c, only) {
  const K = KINDS[c.kind], yaw = c.yaw ?? c.a; if (K.boat) { if (!only) { c.y = WATER_Y; c.pitch = c.roll = 0; } return c; } if (K.bike || c.kind === 'scooter') { if (only) return c; const L = feet(K)[1], f = under(game, c, yaw, 0, L), r = under(game, c, yaw, 0, -L); c.y = (f + r) / 2; if (K.bike && Math.abs(c.roll || 0) < .9) c.pitch = Math.atan2(r - f, 2 * L); return c; }
  const Y = c.wy = four(game, c, yaw, K); if (!only) { c.y = (Y[0] + Y[1] + Y[2] + Y[3]) / 4; [c.pitch, c.roll] = tilt(Y, K); } return c;
}
export class Car {
  constructor(game, o) { this.game = game; Object.assign(this, { kind: 'sedan', x: 0, y: 0, z: 0, yaw: 0, v: 0, l: 0, w: 0, steer: 0, spin: 0, brake: 0, c: [1, 1, 1], hp: 1, slip: 0, engine: 1, roll: 0, pitch: 0, vr: 0, vp: 0, slide: 0, ax: 0, ay: 0 }, o); this.K = KINDS[this.kind]; this.S = SPEC[o.spec || this.kind] || SPEC.sedan; this.M = game.traffic.models[this.kind]; this.wb = this.K.L * .58; this.bike = !!this.K.bike; this.two = this.bike || this.kind === 'scooter'; this.I = (this.K.L ** 2 + (this.K.W * 2) ** 2) / 12 * 1.05; this.wy = [this.y, this.y, this.y, this.y]; }
  get speed() { return Math.hypot(this.v, this.l); }
  // gas -1..1, steer -1 (left)..1 (right), hand: handbrake, o.wheelie: weight on the back wheel
  update(dt, gas, steer, hand, o = {}) {
    if (this.kx || this.kz) { const s = Math.sin(this.yaw), c = Math.cos(this.yaw); this.v += this.kx * s + this.kz * c; this.l += this.kx * c - this.kz * s; this.kx = this.kz = 0; }
    const C = this.game.clock, wet = C.s.rain > .1 || C.wet > .4 ? .80 : 1, g = this.game.groundAt(this.x, this.z, 1); this.rough = this.sand || g > .1 && !this.two && this.game.where?.d === 'park'; const mu = this.S.grip * wet * (this.sand ? .62 : this.rough ? .8 : 1), v0 = this.v;
    const n = Math.max(1, Math.ceil(dt / .005)), h = dt / n; this.slide = 0; for (let i = 0; i < n; i++) this.bike || this.kind === 'scooter' ? this.ride(h, gas, steer, hand, mu) : this.roll4(h, gas, steer, hand, mu);
    this.brake = damp(this.brake, gas < 0 && this.v > .3 || hand && this.speed > .3 ? 1 : 0, 12, dt); this.slip = Math.abs(this.v) > 2 ? Math.atan2(this.l, Math.abs(this.v)) : 0; this.ax = dt ? damp(this.ax, clamp((this.v - v0) / dt, -14, 12), 10, dt) : 0; this.spin = (this.spin + (hand && Math.abs(this.v) > 1 ? this.v * .15 : this.v) * dt / .32) % 6.2832; this.hits(dt); this.stand(dt, o.wheelie, gas);
  }
  // what the engine and the brakes do along the road
  drive_(gas, hand, mu) { const S = this.S, v = this.v, sp = Math.abs(v); let a = -Math.sign(v) * (.12 + S.power / S.top ** 3 * v * v); if (gas > 0) a += v < -.3 ? S.brake * STOP * gas : Math.min(S.pull, S.power / Math.max(sp, 1), mu * G * .92) * gas; else if (gas < 0) a += v > .3 ? S.brake * STOP * Math.min(1, mu + .12) * gas : v > -9 ? S.pull * .62 * gas : 0; else if (sp > .05) a -= Math.sign(v) * Math.min(sp * 4, .55 + sp * .035); if (hand && sp > .02) a -= Math.sign(v) * Math.min(sp * 20, mu * G * (this.bike ? .5 : .46)); if (this.hill && (sp > .4 || gas)) a += G * .8 * Math.sin(this.hill); return a; }
  // four wheels: the front and the back axle each hold on until they slide
  roll4(h, gas, steer, hand, mu) {
    let { v, l, w } = this; const S = this.S, sp = Math.abs(v), wb = this.wb, a = wb * .48, b = wb * .52, dir = v < -.4 ? -1 : 1; // l and w: to the left
    // steering: quick at first, less lock the faster you go, and into the slide by itself
    const lim = Math.min(S.lock, Math.atan(wb * mu * G * 1.18 / Math.max(v * v, 4)) + .055), slip = sp > 3 ? Math.atan2(l, sp) : 0, help = v > 6 ? clamp(-slip * .55, -.34, .34) : 0, want = clamp(steer * lim + help, -S.lock, S.lock), rate = steer ? (Math.sign(steer) !== Math.sign(this.steer) ? 9 : 5.2 + 5 / (1 + sp * .15)) : 8.5; this.steer += (want - this.steer) * (1 - Math.exp(-rate * h)); const d = -this.steer;
    let ax = this.drive_(gas, hand, mu); const push = gas > 0 && v > -.3 ? clamp(ax / (mu * G)) : 0;
    if (sp < 3.2) { const k = 1 - Math.exp(-14 * h), wr = v * Math.tan(d) / wb; w += (wr - w) * k; l += (0 - l) * (1 - Math.exp(-(hand ? 4 : 11) * h)); v += ax * h; } // walking pace: the wheels simply roll
    else {
      const load = clamp(ax / G * .16, -.13, .13), Nf = (b / wb - load) * mu * G, Nr = (a / wb + load) * mu * G, af = Math.atan2(l + a * w, sp) - d * dir, ar = Math.atan2(l - b * w, sp), tyre = (al, N, st) => -N * Math.sin(1.45 * Math.atan(st * al)), room = Math.sqrt(1 - Math.min(.92, push * push * .8 + (gas < 0 ? .30 : 0)));
      const Ff = tyre(af, Nf, 9.5), Fr = tyre(ar, Nr * (hand ? .33 : room), hand ? 7 : 12.5); if (hand || Math.abs(ar) > .16 || Math.abs(af) > .24) this.slide = Math.max(this.slide, clamp((Math.abs(ar) - .10) * 3.2 + (hand ? .25 : 0))); const ay = Ff * Math.cos(d) + Fr; this.ay = ay;
      w += (a * Ff * Math.cos(d) - b * Fr) / this.I * h * 1.05; w *= Math.exp(-(steer || hand ? .55 : 2.6) * h); w = clamp(w, -2.9, 2.9); const v2 = v + (ax - Ff * Math.sin(d) * .55 + w * l) * h; l += (ay - w * v) * h; v = v2; l *= Math.exp(-.35 * h); }
    if (Math.abs(v) < .06 && !gas && Math.abs(ax * h) >= Math.abs(v) * .5) { v = 0; if (Math.abs(l) < .1) l = 0; } if (sp < 3.2) this.ay = -w * v * -1; this.v = v; this.l = l; this.w = w; this.move(h);
  }
  // two wheels: you turn by leaning
  ride(h, gas, steer, hand, mu) {
    let { v, l } = this; const S = this.S, sp = Math.abs(v), sc = !this.bike, max = sc ? .35 : Math.min(S.lean * mu, 1); const ax = this.drive_(gas, hand, mu); v += ax * h; if (Math.abs(v) < .06 && !gas) v = 0;
    const slow = clamp(1 - (sp - 2) / 6), lat = Math.tan(max * steer) * G, w1 = -clamp(lat / Math.max(sp, 3.4), -2.3, 2.3) * Math.sign(v || 1), w0 = -v * Math.tan(steer * .60) / this.wb, want = (w0 * slow + w1 * (1 - slow)) * (hand && sp > 5 ? 1.5 : 1); this.w += (want - this.w) * (1 - Math.exp(-(sc ? 9 : 3.4 + 5 * slow) * h)); if (sp < .2) this.w *= .8;
    this.steer += ((sp < 6 ? steer * .60 * slow : 0) + clamp(-this.w * .06, -.08, .08) * (1 - slow) - this.steer) * (1 - Math.exp(-9 * h)); const out = hand && sp > 5 ? this.w * sp * .5 : 0; l += (-this.w * v * (hand && sp > 5 ? .55 : .06) - out * .1) * h; l *= Math.exp(-(hand ? 1.7 : 7) * h); if (hand && sp > 5) this.slide = Math.max(this.slide, .35 + Math.min(.5, Math.abs(l) * .15)); this.v = v; this.l = l; this.ay = this.w * v; this.move(h);
  }
  move(h) { const dy = this.w * h; this.yaw += dy; const fx = Math.sin(this.yaw), fz = Math.cos(this.yaw); this.x += (fx * this.v + fz * this.l) * h; this.z += (fz * this.v - fx * this.l) * h; }
  // the body on its springs, every wheel on its own piece of ground
  stand(dt, wheelie, gas) {
    const T = this.game, [W, L] = feet(this.K), at = (x, z) => under(T, this, this.yaw, x, z); if (!dt) return; const hilly = elsewhere()?.hilly; if (hilly || this.hill) this.hill = hilly ? Math.atan2(at(0, -L) - at(0, L), 2 * L) : 0;
    if (this.two) { const f = at(0, L), r = at(0, -L); this.y = damp(this.y, (f + r) / 2, 16, dt); if (!this.bike) { this.pitch = damp(this.pitch, Math.atan2(r - f, 2 * L), 14, dt); return; }
      const sp = Math.abs(this.v), lean = sp > 1.5 ? Math.atan(this.w * this.v / G) : 0; this.roll = damp(this.roll, -lean + (sp < 1 ? -.05 * (1 - sp) : 0), 9, dt); const up = wheelie && gas > .5 && sp > 3 && sp < 34 && Math.abs(this.roll) < .35 ? -.46 : 0; this.lift = damp(this.lift || 0, up, up ? 2.6 : 3.4, dt); this.pitch = damp(this.pitch, Math.atan2(r - f, 2 * L) + clamp(-this.ax * .0045, -.05, .06), 10, dt) ; this.wh = this.lift; return; }
    const y = four(T, this, this.yaw, this.K); for (let i = 0; i < 4; i++) this.wy[i] = damp(this.wy[i], y[i], 26, dt); const Y = this.wy, [gp, gr] = tilt(Y, this.K); this.y = (Y[0] + Y[1] + Y[2] + Y[3]) / 4;
    const S = this.S, tr = gr + clamp(this.ay * .0062 * S.soft, -.085, .085), tp = gp + clamp(-this.ax * .0048 * S.soft, -.05, .062), h = Math.min(dt, .05) / 3; for (let i = 0; i < 3; i++) { this.vr += ((tr - this.roll) * 115 - this.vr * 10.5) * h; this.roll += this.vr * h; this.vp += ((tp - this.pitch) * 130 - this.vp * 11.5) * h; this.pitch += this.vp * h; }
  }
  hits(dt) { // circles along the body against walls, posts and other vehicles
    const S = this.game.world.solids, K = this.K, r = this.two ? .32 : K.W * .98, end = K.L / 2 - r, h = this.kind === 'scooter' ? [0] : this.bike ? [end, -end] : K.L > 8 ? [end, end * .5, 0, -end * .5, -end] : [end, 0, -end]; for (const o of h) { let fx = Math.sin(this.yaw), fz = Math.cos(this.yaw), x = this.x + fx * o, z = this.z + fz * o; const [a, b, hit] = S.push(x, z, r, .3, true), dx = a - x, dz = b - z;
      if (hit?.row && this.speed > 1.5 && this.game.world.fling(hit, this.x, this.z, fx * this.v + fz * this.l, fz * this.v - fx * this.l)) { this.v *= .96; this.game.emit('sfx', 'thud', x, 1, z); } else if (hit) this.bump(dx, dz, o, hit, null);
      const T = this.game.traffic; for (const q of [...T.list, ...T.trams, ...(this.game.car ? [this.game.car] : [])]) { if (q === this) continue; const qx = Math.sin(q.yaw), qz = Math.cos(q.yaw), ex = this.x + fx * o - q.x, ez = this.z + fz * o - q.z; if (Math.abs(ex) > 16 || Math.abs(ez) > 16) continue; const f = clamp(ex * qx + ez * qz, -(q.K.L / 2 - q.K.W), q.K.L / 2 - q.K.W), cx = ex - qx * f, cz = ez - qz * f, d = Math.hypot(cx, cz), m = r + q.K.W; if (d < m && d > .01) this.bump(cx / d * (m - d), cz / d * (m - d), o, q, q); } }
    { const E = elsewhere(), A = E?.land || E?.rivers; if (A?.under) { /* wet wheels, but no swimming, and not over the edge of a quay */ const fx = Math.sin(this.yaw), fz = Math.cos(this.yaw), o = this.ok ??= {}; let wet = false; for (const q of [K.L * .42, 0, -K.L * .42]) if (A.groundY(this.x + fx * q, this.z + fz * q, this.y + .5) < WATER_Y - .22) wet = true; if (!wet) { o.x = this.x; o.z = this.z; o.yaw = this.yaw; } else if (o.x !== undefined && Math.hypot(o.x - this.x, o.z - this.z) < 8) { if (this.speed > 3) this.game.emit('sfx', 'splash', this.x, WATER_Y, this.z); this.x = o.x; this.z = o.z; this.yaw = o.yaw; this.v *= -.15; this.l = 0; this.w = 0; } } }
    const B = this.game, sea = !elsewhere() && this.z > BEACH.z0, out = Math.abs(Math.sin(this.yaw)) * K.L / 2 + Math.abs(Math.cos(this.yaw)) * K.W, x0 = sea ? BEACH.x0 + out : B.edge.x0 + 1, x1 = sea ? BEACH.x1 - out : B.edge.x1 - 1; if (!elsewhere() && this.x < ISLE.x0 + 2) { /* on the way to the airport, or there */ const oz = Math.abs(Math.cos(this.yaw)) * K.L / 2 + Math.abs(Math.sin(this.yaw)) * K.W, on = this.x < AIR.x1 - out, a = on ? AIR.z0 + oz : WAY.z - WAY.half + oz, b = on ? AIR.z1 - oz : WAY.z + WAY.half - oz; if (this.x < AIR.x0 + out) { this.x = AIR.x0 + out; this.v *= .5; } if (Math.abs(this.z - WAY.z) < WAY.half + 5 || on) { if (this.z < a || this.z > b) { this.z = clamp(this.z, Math.min(a, b), Math.max(a, b)); this.v *= .8; } return; } }
    if (this.x < x0 || this.x > x1) { this.x = clamp(this.x, x0, x1); this.v *= .5; } if (this.z < B.edge.z0 + 1 || this.z > B.edge.z1) { this.z = clamp(this.z, B.edge.z0 + 1, B.edge.z1); this.v *= .5; } }
  // a push out of something, with the turn it gives the car; other: the vehicle that was hit, which takes its share
  bump(dx, dz, arm, what, other) {
    const m = Math.hypot(dx, dz); if (m < 1e-4) return; const nx = dx / m, nz = dz / m, fx = Math.sin(this.yaw), fz = Math.cos(this.yaw); const ease = Math.min(1, (.05 + (this.speed + Math.abs(other?.v || 0)) * .03) / m); this.x += dx * ease; this.z += dz * ease; const lx = fx * arm, lz = fz * arm, ov = other ? [Math.sin(other.yaw) * (other.v || 0), Math.cos(other.yaw) * (other.v || 0)] : [0, 0]; // w turns left: the end at arm moves by w * arm along the left side
    const vx = fx * this.v + fz * this.l + fz * arm * this.w - ov[0], vz = fz * this.v - fx * this.l - fx * arm * this.w - ov[1], vn = vx * nx + vz * nz; if (vn >= 0) return; const tq = lz * nx - lx * nz, mine = this.S.heavy, theirs = other ? (other.kind === 'tram' ? 40 : SPEC[other.kind]?.heavy || 1) : 1e6, inv = 1 + tq * tq / this.I + mine / theirs, j = -vn * (other ? 1.18 : 1.12) / inv, tx = vx - nx * vn, tz = vz - nz * vn, tl = Math.hypot(tx, tz), fr = tl > .1 ? Math.min(j * .16, tl * .3) / tl : 0, jx = nx * j - tx * fr, jz = nz * j - tz * fr;
    this.v += jx * fx + jz * fz; this.l = clamp(this.l + jx * fz - jz * fx, -9, 9); this.w = clamp(this.w + (lz * jx - lx * jz) / this.I, -3, 3);
    if (other && other.kind !== 'tram') { const k = mine / theirs * j * 1.5; other.kx = clamp((other.kx || 0) - nx * k, -9, 9); other.kz = clamp((other.kz || 0) - nz * k, -9, 9); if (-vn > .8) other.hitT = 2.5; }
    if (-vn > 1.4) { this.hp = Math.min(this.hp, Math.max(.15, this.hp - (-vn) * .005)); this.game.bus.emit('crash', this, -vn, what); }
  }
}
