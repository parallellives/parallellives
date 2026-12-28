// Blood: drops that fly and land, marks they leave on floors and walls, pools, drips, and stains on the clothes. The setting "Blood" turns all of it off.
import { Marks, SPLAT, SPRAY, POOL, DRIPS, WALL, SHOE } from './marks.js';
import { stainData, stainsChanged, STAINS } from '../engine/mats.js';
import { facing } from '../world/solids.js';
const R = Math.random, BONES = ['Head', 'Neck', 'Spine2', 'Spine1', 'Spine', 'L UpperArm', 'R UpperArm', 'L Thigh', 'R Thigh', 'L Calf', 'R Calf'], T = [0, 0, 0];
export class Blood {
  constructor(game, fx) { this.game = game; this.fx = fx; this.marks = fx.marks; this.soak = []; this.steps = 0; this.flying = 0; }
  get on() { return this.game.settings.blood !== false; }
  // how high the floor is, for somebody who stands at height y in this room (or outside)
  level(p) { const G = this.game, P = G.player, y = p.y, room = p.room || null; return room && room === P.room || !room && y > G.groundAt(p.x, p.z) + .25 ? (x, z) => { const h = P.room === room ? P.floor(x, z, y + .1) : y; return Math.abs(h - y) > .7 ? y : h; } : room ? () => y : (x, z) => G.groundAt(x, z); }
  // somebody was hit at a point, from a direction. k: how much, .2 a split lip, 1 a stab, 2 a shotgun
  hit(p, b, at, dir, k = 1, o = {}) {
    if (!this.on || k <= 0) return; const F = this.fx, G = this.game, [x, y, z] = at, far = Math.hypot(x - G.cam.cam.position.x, z - G.cam.cam.position.z), few = far > 45 ? .35 : 1; if (b) this.stain(b, at, (o.r ?? .055) + .055 * Math.min(k, 2));
    const d = dir, l = Math.hypot(d[0], d[2]) || 1, sx = d[2] / l, sz = -d[0] / l, level = this.level(p), y0 = level(p.x, p.z), S = p.room && p.room === G.player.room ? G.player.solids() : p.room ? null : G.world.solids;
    for (let i = 0, n = Math.ceil((1 + 2.4 * k) * few); i < n; i++) F.add({ x, y, z, vx: d[0] * (1 + R() * 2.2) * (.5 + k * .5) + (R() - .5) * .9, vy: .2 + R() * .7, vz: d[2] * (1 + R() * 2.2) * (.5 + k * .5) + (R() - .5) * .9, s: .02 + .02 * k, ds: .30 + .16 * k, a: Math.min(.62, .26 + .18 * k), c: [.26, .022, .018], life: .20 + R() * .22, drag: 5, in: .01 });
    const n = Math.round((o.small ? 2 : 3 + 9 * Math.min(k, 2)) * few); for (let i = 0; i < n; i++) { const e = R(), out = (.8 + e * 4.2) * (.45 + .45 * k) * (o.back && i % 3 === 0 ? -.6 : 1), side = (R() - .5) * (1.2 + 1.6 * k); this.drop(x, y, z, d[0] * out + sx * side, .4 + R() * 2.1 * (.6 + .4 * k) + d[1] * out * .5, d[2] * out + sz * side, (.0045 + .006 * R() * R()) * (.8 + .3 * k), level, S, y0, i < 5 && !o.small); }
    if (k >= .7 && S) { const q = S.ray3(x, y, z, d[0] / l, d[1] * .3 / l, d[2] / l, 1.9), n = q[1] && this.wall(q[1], x + d[0] / l * q[0], z + d[2] / l * q[0], y); if (n) this.marks.put(WALL, x + d[0] / l * q[0], y - .03 * q[0] + (R() - .5) * .1, z + d[2] / l * q[0], (.17 + .13 * k) * (1.15 - q[0] * .25), n); }
    if (k >= .55 && few === 1) { const t = .35 + R() * .5 + k * .25; this.marks.floor(SPRAY, x + d[0] / l * t, z + d[2] / l * t, .13 + .07 * k, level, { turn: Math.atan2(d[0], d[2]), long: 1.7 + R() * .8 }); }
  }
  // only big flat things take marks: a building, not a post, a tree or a car
  wall(s, x, z, y) { if (s.r || s.row || s.ob || s.v !== undefined || s.h !== undefined && s.h < y + .5) return null; const w = s.a !== undefined ? s.w * 2 : s.x1 - s.x0, d = s.a !== undefined ? s.d * 2 : s.z1 - s.z0; if (Math.max(w, d) < 1.4) return null; return facing(s, x, z); }
  drop(x, y, z, vx, vy, vz, s, level, S, y0, look) {
    let wall = null; if (look && S) { const h = Math.hypot(vx, vz); if (h > .6) { const q = S.ray3(x, y, z, vx / h, 0, vz / h, 2.6); if (q[1]) { const n = this.wall(q[1], x + vx / h * q[0], z + vz / h * q[0], y - .4); wall = { t: q[0] / h * 1.15, n, s: q[1] }; } } } this.flying++;
    this.fx.add({ x, y, z, vx, vy, vz, s, k: 3, c: [.21, .010, .009], a: .95, life: 2.4, g: 9.8, drag: .25, in: 0, d: [vx * .02, vy * .02, vz * .02], land: q => {
      if (wall && q.t >= wall.t) { wall.t = 1e9; if (wall.n) this.marks.put(R() < .3 ? WALL : SPLAT, q.x, q.y, q.z, .02 + s * 6 * (.7 + R()), wall.n); this.flying--; return true; } if (q.vy > 0 || q.y > y0 + .25) return false; const g = level(q.x, q.z); if (q.y > g + .01) return false; const v = Math.hypot(q.vx, q.vz); if (R() < .75) this.marks.floor(v > 2.2 ? SPRAY : SPLAT, q.x, q.z, .018 + s * 6.5 * (.6 + R() * .9), level, v > 2.2 ? { turn: Math.atan2(q.vx, q.vz), long: 1.6 } : {}); this.flying--; return true; } });
  }
  // a stain where the blow landed; it spreads for a few seconds
  stain(b, at, r) {
    if (!b || !this.on) return; const row = b.row * STAINS * 4; if (!b.wet) { b.wet = 1; b.sn = 0; stainData.fill(0, row, row + STAINS * 4); } let bn = 'Spine1', bd = 1e9; for (const n of BONES) { b.bone(n, T); const d = (T[0] - at[0]) ** 2 + (T[1] - at[1]) ** 2 + (T[2] - at[2]) ** 2; if (d < bd) { bd = d; bn = n; } } const p = b.unpose(bn, at); if (!p.every(Number.isFinite)) return;
    let i = -1; for (let k = 0; k < STAINS; k++) { const q = row + k * 4; if (stainData[q + 3] > 0 && Math.hypot(stainData[q] - p[0], stainData[q + 1] - p[1], stainData[q + 2] - p[2]) < .13) i = k; } if (i < 0) { i = b.sn++ % STAINS; stainData.set([...p, r * .55], row + i * 4); } const old = this.soak.find(q => q.b === b && q.i === i), to = Math.min(.30, (old?.to ?? stainData[row + i * 4 + 3]) + r); if (old) old.to = to; else this.soak.push({ b, i, to, row: b.row }); stainsChanged();
  }
  clean(b) { if (b) b.wet = 0; this.soak = this.soak.filter(q => q.b !== b); }
  // small drops under somebody who is bleeding, now and then
  drip(p, k = 1) { if (!this.on) return; const b = p.b || p.body, at = b ? b.bone('Spine') : [p.x, p.y + 1, p.z]; this.drop(at[0] + (R() - .5) * .16, at[1], at[2] + (R() - .5) * .16, (R() - .5) * .3, 0, (R() - .5) * .3, .006 + .003 * R() * k, this.level(p), null, p.y); if (R() < .3 * k) this.marks.floor(DRIPS, p.x + (R() - .5) * .3, p.z + (R() - .5) * .3, .07 + R() * .05, this.level(p)); }
  // spreads under somebody who lies there
  pool(p, size) { if (!this.on) return; const b = p.b || p.body, at = b.bone('Spine1'); this.wet = { x: at[0], z: at[2], r: size * .8, t: this.marks.now.value + 6 }; (this.wets ??= []).push(this.wet); if (this.wets.length > 12) this.wets.shift(); return this.marks.floor(POOL, at[0], at[2], size, this.level(p)); }
  // whoever walks through a pool leaves footprints
  step() { const G = this.game, P = G.player; if (!this.on || P.car || P.ride) return; const t = this.marks.now.value; for (const w of this.wets || []) if (t > w.t && t < w.t + 200 && Math.hypot(w.x - P.x, w.z - P.z) < w.r) this.steps = 9; if (this.steps > 0) { this.steps--; const s = this.steps % 2 ? 1 : -1, a = P.yaw; this.marks.floor(SHOE, P.x + Math.cos(a) * .10 * s, P.z - Math.sin(a) * .10 * s, .145, this.level(P), { turn: a, a: (this.steps + 1) / 9, long: 1.05, life: 70 }); } }
  update(dt) { if (this.was && !this.on) { this.marks.clear(); this.wets = []; for (const b of this.game.bodies.list) b.wet = 0; this.soak.length = 0; } this.was = this.on; if (this.soak.length) { this.soak = this.soak.filter(q => { const i = (q.row * STAINS + q.i) * 4 + 3; if (!q.b.wet || q.b.row !== q.row) return false; const v = stainData[i]; stainData[i] = Math.min(q.to, v + dt * Math.max(.012, (q.to - v) * 1.1)); return stainData[i] < q.to - .001; }); stainsChanged(); } }
}
