// The front doors of the city. Each one is drawn as a part of its house (front in buildings.js) until somebody needs it: then the leaf is
// taken out of the wall, swings away from whoever is coming, waits as long as anybody stands in the way, and falls shut behind them.
// For other code: game.doors.send(person, door, inwards, { cross, then }) lets somebody walk through a door of city.doors,
// await game.doors.you(door, inwards, cross) does the same with the player; cross is called on the doorstep.
// The doors between rooms are in interiors.js (leaf and hinge).
import * as THREE from 'three';
import { mats, propMat } from '../engine/mats.js';
import { Mesher, L } from '../engine/mesher.js';
import { groundY } from './plan.js';
import { FLOOR } from './core.js';
import { clamp, damp, angDiff } from '../engine/util.js';
const TURN = 1.5, OPEN = .5, SHUT = .75, NEAR = .68; // how far a leaf turns (radians), how long it takes (seconds), how far from it you stop to open it (metres)
const soft = t => t * t * (3 - 2 * t), lin = c => c.map(v => (v / 255) ** 2), STEEL = [.60, .62, .64];
// what a leaf is made of, by kind: boxes [x0, y0, z0, x1, y1, z1, tone] and panes [x0, y0, x1, y1]; x runs from the hinge, w and h are its size
const both = (x0, y0, x1, y1, z0, z1, t) => [[x0, y0, z0, x1, y1, z1, t], [x0, y0, -z1, x1, y1, -z0, t]];
const rim = (w, h, t, low, z = .025) => [[0, 0, -z, t, h, z, 0], [w - t, 0, -z, w, h, z, 0], [t, h - t, -z, w - t, h, z, 0], [t, 0, -z, w - t, low, z, 0]];
const LEAF = {
  shop: (w, h) => ({ box: [...rim(w, h, .09, .3), ...both(w - .175, .85, w - .145, 1.35, .05, .08, 2), ...both(w - .17, .87, w - .15, .9, .02, .05, 2), ...both(w - .17, 1.3, w - .15, 1.33, .02, .05, 2)], pane: [[.09, .3, w - .09, h - .09]] }),
  glass: (w, h) => ({ box: [...rim(w, h, .045, .14, .03), ...both(w - .1, .85, w - .07, 1.45, .05, .08, 2), ...both(w - .095, .87, w - .075, .9, .02, .05, 2), ...both(w - .095, 1.4, w - .075, 1.43, .02, .05, 2)], pane: [[.045, .14, w - .045, h - .045]] }),
  panel: (w, h) => ({ box: [[0, 0, -.022, w, h, .022, 0], ...[[.12, .15, .5, .85], [w - .5, .15, w - .12, .85], [.12, 1, .5, 1.85], [w - .5, 1, w - .12, 1.85]].flatMap(q => both(q[0], q[1], q[2], q[3], .02, .045, 1)), ...both(w - .16, .98, w - .1, 1.1, .02, .08, 2)], pane: [] }),
  lattice: (w, h) => ({ box: [[0, 0, -.02, .06, h, .02, 0], [w - .06, 0, -.02, w, h, .02, 0], [.06, h - .06, -.02, w - .06, h, .02, 0], [.06, 0, -.02, w - .06, .5, .02, 0], [.06, .5, -.006, w - .06, h - .06, .006, 1], ...[1, 2, 3, 4].map(i => .06 + (w - .12) * i / 5).map(x => [x - .009, .5, -.014, x + .009, h - .06, .014, 0]), ...[.68, .74, 1.16, 1.22, 1.68, 1.74].map(y => [.06, y - .009, -.014, w - .06, y + .009, .014, 0]), ...both(w - .085, .92, w - .055, 1.04, .02, .06, 2)], pane: [] }),
  half: (w, h) => ({ box: [[0, 0, -.022, .5, h, .022, 0], [w - .045, 0, -.022, w, h, .022, 0], [.5, h - .06, -.022, w - .045, h, .022, 0], [.5, 0, -.022, w - .045, .12, .022, 0], ...both(w - .04, .95, w - .01, 1.15, .02, .07, 2)], pane: [[.5, .12, w - .045, h - .06]] }),
  dark: (w, h) => ({ box: [[0, 0, -.025, w, h, .025, 0], ...both(w - .21, .8, w - .18, 1.4, .05, .08, 2), ...both(w - .205, .82, w - .185, .85, .02, .05, 2), ...both(w - .205, 1.35, w - .185, 1.38, .02, .05, 2)], pane: [] }),
};
const boxes = l => { const p = [], n = [], ix = []; for (const [x0, y0, z0, x1, y1, z1] of l) for (const [a, b, c, d, N] of [[[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1]], [[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [0, 0, -1]], [[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [1, 0, 0]], [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], [-1, 0, 0]], [[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], [0, 1, 0]], [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [0, -1, 0]]]) { const v = p.length / 3; p.push(...a, ...b, ...c, ...d); n.push(...N, ...N, ...N, ...N); ix.push(v, v + 1, v + 2, v, v + 2, v + 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(p.length / 3 * 2), 2)); g.setIndex(ix); return g; };
const M4 = new THREE.Matrix4();
export class Doors {
  constructor(game) { this.game = game; this.list = []; this.shapes = {}; this.paints = {}; this.spare = []; }
  of(d) { return this.list.find(s => s.d === d); }
  use(d) { let s = this.of(d); if (!s) { s = { d, o: 0, want: 0, dir: 1, who: null, due: 0, idle: 0, wait: 0, out: new Map(), parts: [], hall: null, pin: null, fresh: true }; this.list.push(s); this.hang(s); } s.due = this.game.time; return s; }
  // where the leaf hangs: seen from inside a house of several floors the front wall is a little further in than from the street
  front(s) { return s.pin ? s.pin.front : s.d.front; }
  at(f, along, out) { return [f.p[0] + f.r[0] * along + f.n[0] * out, f.p[2] + f.r[1] * along + f.n[1] * out]; }
  // the same the other way round: along the wall, and how far out into the street
  local(f, x, z) { const a = x - f.p[0], b = z - f.p[2]; return [a * f.r[0] + b * f.r[1], a * f.n[0] + b * f.n[1]]; }
  // how far in front of the leaf you stand in the street; there may be steps
  far(f) { return Math.max(NEAR, (f.step ? f.step.z + .55 : .36) - f.z); }
  // the shop behind the door, if its room is there at the moment
  store(d) { const B = this.game.interiors?.cache?.get(d); return B?.isStore && B.floors[0] ? B : null; }
  // how high the ground is on the way through: out in the street, on the steps, on the doorstep; real: the step itself, for the feet
  ground(s, x, z, real) { const f = s.d.front, out = this.local(f, x, z)[1], I = this.game.interiors, B = s.pin || [I?.b, I?.by].find(b => b?.door === s.d); if (out < -.05) return B && !B.isStore ? B.floorY(x, z, f.p[1]) : this.store(s.d) ? this.store(s.d).y + FLOOR : f.p[1]; const t = f.step; if (!t) return Math.max(f.p[1], groundY(...this.at(f, 0, Math.max(out, this.far(f))))); const w = (t.z - out - f.z) / t.run, k = real ? (w < 0 ? 0 : Math.min(t.n, Math.floor(w) + 1)) : clamp(w + .5, 0, t.n); return f.p[1] - (t.n - k) * t.rise; }

  // a few doors open right onto the wall of the next house: nobody can get to those
  blind(d) { return d.blind ??= !!d.front && (() => { const f = d.front, o = this.local(f, d.p[0], d.p[2])[1], [x, z] = this.at(f, 0, o), q = this.game.world.solids.push(x, z, .2, groundY(x, z) + .12, true); return Math.hypot(q[0] - x, q[1] - z) > .6; })(); }

  // ---- the leaf ------------------------------------------------------------------------------------
  paint(c, k) { const key = c.join() + k; return this.paints[key] ??= propMat({ color: c, rough: k === 2 ? .3 : .45, metal: k === 2 ? .8 : 0, fade: 1 }); }
  hang(s) {
    const f = s.d.front, w = f.two ? f.w / 2 : f.w, key = f.kind + w.toFixed(3) + ',' + f.h.toFixed(3), S = this.shapes[key] ??= (() => { const q = (f.leaf || LEAF[f.kind])(w, f.h); /* a house can bring a leaf of its own: kind is then its name */ return { tones: [0, 1, 2].map(t => q.box.filter(b => b[6] === t)).map(l => l.length ? boxes(l) : null), panes: q.pane }; })(), col = lin(f.col), gfx = this.game.gfx;
    for (const h of f.two ? [-1, 1] : [f.hinge]) {
      S.tones.forEach((g, t) => { if (!g) return; const m = new THREE.Mesh(g, this.paint(t === 0 ? col : t === 1 ? f.col2 ? lin(f.col2) : col.map(v => v * .72) : STEEL, t)); m.matrixAutoUpdate = false; m.frustumCulled = false; m.userData.env = 1; m.onBeforeRender = () => { const u = m.material.uniforms.uAl, a = 1 - (s.thin?.[h] || 0); if (u && u.value !== a) { u.value = a; m.material.uniformsNeedUpdate = true; } }; gfx.scene.add(m); gfx.cast(m, m.material.userData.depth, false); s.parts.push({ m, h }); });
      for (const p of S.panes) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(12), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(12), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const m = new THREE.Mesh(g, this.pm ??= mats.paneFactory()); m.matrixAutoUpdate = false; m.frustumCulled = false; m.renderOrder = 4; gfx.scene.add(m); s.parts.push({ m, h, pane: p }); }
    }
    s.was = null; this.takeOut(s); this.pose(s);
  }
  // the pictures of this door that are part of something bigger: in the wall of its house, and in the front of the shop behind it
  drawn(s) { const f = s.d.front, C = this.game.world.chunks?.find(c => c.id === s.d.lot.block), F = this.store(s.d)?.floors[0], l = []; if (C) l.push([C.w, f.wall], [C.g, f.glass]); else if (s.d.mesh) l.push([s.d.mesh.w, f.wall], [s.d.mesh.g, f.glass]); /* a house of a real city: src/world/fronts.js */ if (F?.leaf) l.push([F.mesh, F.leaf.wall], [F.glass, F.leaf.glass]); return l; }
  takeOut(s) { for (const [m, r] of this.drawn(s)) { const a = m?.geometry?.attributes.position; if (!a || !r || s.out.has(m) || r[1] <= r[0]) continue; const k = r[0] * 3, n = (r[1] - r[0]) * 3; s.out.set(m, [k, a.array.slice(k, k + n)]); for (let i = 0; i < n; i++) a.array[k + i] = a.array[k + i % 3]; a.addUpdateRange?.(k, n); a.needsUpdate = true; } }
  putBack(s) { for (const [m, [k, was]] of s.out) { const a = m.geometry.attributes.position; if (!a || a.array.length < k + was.length) continue; a.array.set(was, k); a.addUpdateRange?.(k, was.length); a.needsUpdate = true; } s.out.clear(); }
  close(s) { this.putBack(s); for (const { m, pane } of s.parts) { this.game.gfx.uncast(m); this.game.gfx.scene.remove(m); if (pane) m.geometry.dispose(); } this.hollow(s, false); this.list.splice(this.list.indexOf(s), 1); }
  // what you see through the open door of a house whose inside does not exist yet: the first metres of a hall
  hollow(s, on) {
    const gfx = this.game.gfx; if (!on) { if (s.hall) { gfx.scene.remove(s.hall); s.hall.geometry.dispose(); s.hall = null; } return; } if (s.hall) return;
    const f = s.d.front, M = new Mesher(), w = f.w / 2 + .35, h = f.h + .25, y = f.p[1], D = -1.7, P = (a, q, o) => { const [x, z] = this.at(f, a, o); return [x, y + q, z]; }, Q = (a, b, c, d, la, col) => M.quad(P(...a), P(...b), P(...c), P(...d), la, col), wl = f.kind === 'dark' ? [58, 52, 60] : f.kind === 'glass' ? [206, 204, 198] : [214, 200, 178], fl = f.kind === 'panel' ? [L.planks, [200, 160, 120]] : f.kind === 'shop' ? [L.planks, [216, 180, 140]] : [L.granite, [190, 188, 182]], o = -.03;
    Q([-w, 0, D], [w, 0, D], [w, h, D], [-w, h, D], L.plaster, wl); Q([-w, 0, o], [-w, 0, D], [-w, h, D], [-w, h, o], L.plaster, wl); Q([w, 0, D], [w, 0, o], [w, h, o], [w, h, D], L.plaster, wl); Q([-w, .004, o], [w, .004, o], [w, .004, D], [-w, .004, D], ...fl); Q([-w, h, D], [w, h, D], [w, h, o], [-w, h, o], L.plaster, [236, 232, 224]); Q([w, 0, o], [f.w / 2, 0, o], [f.w / 2, h, o], [w, h, o], L.plaster, wl); Q([-f.w / 2, 0, o], [-w, 0, o], [-w, h, o], [-f.w / 2, h, o], L.plaster, wl); Q([-.25, h - .01, D + .5], [.25, h - .01, D + .5], [.25, h - .01, D + 1], [-.25, h - .01, D + 1], L.neon, [150, 128, 98]);
    const m = s.hall = new THREE.Mesh(M.geo(), mats.wall); m.matrixAutoUpdate = false; m.frustumCulled = false; m.userData.env = 1; gfx.scene.add(m);
  }
  pose(s) {
    const f = this.front(s), key = s.o + (s.pin ? 'i' : 'o'); if (s.was === key) return; s.was = key; const t = TURN * soft(s.o), c = Math.cos(t), e = Math.sin(t) * -s.dir;
    for (const { m, h, pane } of s.parts) { // x runs along the leaf, y up, z is its thickness
      const [hx, hz] = this.at(f, h * f.w / 2, 0), ax = -h * f.r[0] * c + f.n[0] * e, az = -h * f.r[1] * c + f.n[1] * e, y = f.p[1] + .008;
      if (!pane) { m.matrix.set(ax, 0, -az, hx, 0, 1, 0, y, az, 0, ax, hz, 0, 0, 0, 1); m.matrixWorld.copy(m.matrix); continue; }
      const P = m.geometry.attributes.position, N = m.geometry.attributes.normal; [[pane[0], pane[1]], [pane[2], pane[1]], [pane[2], pane[3]], [pane[0], pane[3]]].forEach(([u, v], i) => { P.setXYZ(i, hx + ax * u, y + v, hz + az * u); N.setXYZ(i, -az, 0, ax); }); P.needsUpdate = N.needsUpdate = true;
    }
  }
  // is anybody standing where the leaf has to go?
  blocked(s) {
    const f = this.front(s), G = this.game, P = G.player, L_ = (f.two ? f.w / 2 : f.w) + .16, hit = (x, y, z) => { const [a, b] = this.local(f, x, z); return Math.abs(a) < f.w / 2 + .1 && Math.abs(y - f.p[1]) < 1.3 && (s.dir > 0 ? b > -L_ && b < .24 : b > -.24 && b < L_) && (f.two || Math.hypot(a - f.hinge * f.w / 2, b) < L_ - .02); };
    if (!s.want && G.cam.via?.s === s && !G.cam.via.over) return true; /* the camera still has to come through */ if (!P.riding && (s.who !== 'you' || !s.want) && hit(P.x, P.y, P.z)) return true; for (const p of G.people.list) if (!p.gone && p.fade > .3 && !(p === s.who && s.want) && p.far < 40 && hit(p.x, p.y, p.z)) return true; return false;
  }
  open(s, inwards) { const was = s.want; s.want = 1; if (s.o < .02) { s.dir = inwards ? 1 : -1; if (this.blocked(s)) { s.dir *= -1; if (this.blocked(s)) s.dir *= -1; } } if (!was) { const [x, y, z] = this.front(s).p, P = this.game.player; this.game.emit('sfx', 'door', x, y + 1, z); if (s.d.kind === 'shop' && (s.who === 'you' || P.room && P.room === this.store(s.d))) this.game.emit('sfx', 'bell_shop', x, y + 2, z, { vol: .6 }); } s.idle = s.wait = 0; }
  busy(s) { const w = s.who; return w === 'you' ? this.game.player.mode?.id === 'door' : !!w && !w.gone && w.state === 'pass' && w.pass?.s === s; }

  // ---- walking through ------------------------------------------------------------------------------
  send(p, d, inwards, o = {}) { const s = this.use(d); p.goto('pass', { until: 99 }); p.pass = { s, in: !!inwards, ph: 0, t: 0, ...o }; p.moving = undefined; p.hold = p.hold === 'basket' ? null : p.hold; }
  // gives it up again, and the door is free for the next one
  stop(p) { const q = p.pass; p.pass = null; if (q?.s.who === p) q.s.who = null; }
  walk(p, dt) {
    const q = p.pass, A = this.game.people; if (!q) return p.goto('walk', A.lane(p)); const s = q.s, f = this.front(s), sg = q.in ? 1 : -1; s.due = this.game.time; const face = Math.atan2(-f.n[0] * sg, -f.n[1] * sg), turn = k => { p.yaw += clamp(angDiff(p.yaw, face), -k * dt, k * dt); }; q.t += dt;
    if (q.ph === 0 && this.local(f, p.x, p.z)[1] * sg < -.2) { q.cross?.(); this.stop(p); p.moving = undefined; if (q.then) q.then(); else p.goto('walk', A.lane(p)); return; } // pushed through already
    if (q.ph === 0) { // up to the door; if somebody is using it, a step to the side of it
      const taken = s.who && s.who !== p && this.busy(s), [x, z] = this.at(f, taken ? .7 : 0, q.in ? this.far(f) + (taken ? .5 : 0) : -NEAR - (taken ? .3 : 0)), r = Math.hypot(x - p.x, z - p.z); A.toSpot(p, x, z, dt, face); if (q.t > 14 || q.t > 7 && r > .9 && !taken) { this.stop(p); return q.fail ? q.fail() : p.goto('walk', A.lane(p)); }
      if (taken || r > .24 && q.t < 5) return; s.who = p; q.ph = 1; q.t = 0; this.open(s, q.in); p.b.overlay('grab', 'arm'); return;
    }
    if (q.ph === 1) { p.v = damp(p.v, 0, 10, dt); turn(6); A.gait(p); if (s.o > .7 || q.t > 5) { q.ph = 2; p.b.overlay(null); } return; }
    const e = q.in ? -.68 : this.far(f), [x, z] = this.at(f, 0, e), dx = x - p.x, dz = z - p.z, r = Math.hypot(dx, dz), was = this.local(f, p.x, p.z)[1]; p.v = damp(p.v, 1.15, 7, dt); turn(6); const k = Math.min(1, p.v * dt / (r || 1)); p.x += dx * k; p.z += dz * k; p.y = damp(p.y, this.ground(s, p.x, p.z), 14, dt); A.gait(p);
    const now = this.local(f, p.x, p.z)[1]; if (!q.over && was * sg > 0 && now * sg <= 0) { q.over = 1; q.cross?.(); } if (q.fade && now < -.3) p.fade = Math.max(0, p.fade - dt * 2.4);
    if (r < .06 && !(q.fade && p.fade > 0)) { if (!q.over) q.cross?.(); this.stop(p); p.moving = undefined; if (q.then) q.then(); else p.goto('walk', A.lane(p)); }
  }
  // the player: up to the door, open it, and through it a few steps on, all in one go. cross is called on the doorstep; what is behind the door is there by then
  // (interiors.js, prepare), and the camera comes after you through the opening (camera.js, through)
  you(d, inwards, cross) {
    const G = this.game, P = G.player, s = this.use(d), f = d.front, sg = inwards ? 1 : -1, home = this.local(f, d.p[0], d.p[2])[1], end_ = inwards ? -1.3 : home + .8, free = inwards ? -.95 : home, face = Math.atan2(-f.n[0] * sg, -f.n[1] * sg), firm = inwards ? -.45 : (f.step ? f.step.z : 0) - f.z + .3; let ph = 0, t = 0, ok, over = false, held = 0, set = !inwards, v = Math.min(P.v, 1.8);
    const done = new Promise(r => ok = r), there = () => { set = true; }; if (inwards) Promise.resolve(G.interiors.prepare?.(d)).then(there, there); G.cam.through?.(s, sg, end_);
    const end = () => { if (s.who === 'you') s.who = null; P.steps_ = null; if (P.mode === m) P.mode = null; P.v = v; ok(); };
    const go = (a, o, dt, most, solid) => { const [x, z] = this.at(f, a, o), dx = x - P.x, dz = z - P.z, r = Math.hypot(dx, dz); v = damp(v, r > .05 ? Math.min(most, r * 5 + .3) : 0, 9, dt); if (r > .02) { const k = Math.min(1, v * dt / r); let nx = P.x + dx * k, nz = P.z + dz * k; if (solid) { [nx, nz] = P.solids().push(nx, nz, .27, P.y + .12); const ex = nx - P.x, ez = nz - P.z, e = Math.hypot(ex, ez), w = Math.min(1, 2.6 * dt / (e || 1)); nx = P.x + ex * w; nz = P.z + ez * w; } held = Math.hypot(nx - P.x, nz - P.z) < v * dt * .35 ? held + dt : 0; P.x = nx; P.z = nz; } if (r > .1) P.yaw += clamp(angDiff(P.yaw, Math.atan2(dx, dz)), -11 * dt, 11 * dt); return r; };
    const m = P.mode = { id: 'door', update: (dt, o) => {
      s.due = G.time; if (s.who !== 'you' && ph && !over) ph = 0; t += dt; const turn = () => { P.yaw += clamp(angDiff(P.yaw, face), -11 * dt, 11 * dt); };
      if (ph === 0) { const r = go(0, inwards ? this.far(f) : -NEAR, dt, 1.9, true); if (r < .12 || t > 1.5) { turn(); if ((set || t > 4) && (!s.who || !this.busy(s) || t > 4)) { s.who = 'you'; ph = 1; t = 0; this.open(s, inwards); P.body.overlay('grab', 'arm'); } } }
      else if (ph === 1) { v = damp(v, 0, 12, dt); turn(); if (s.o > .5 || t > 3) { ph = 2; t = 0; P.body.overlay(P.carry()); P.steps_ = f.step && inwards ? (x, z) => this.ground(s, x, z, true) : null; } }
      else {
        const q = this.local(f, P.x, P.z)[1], r = go(0, end_, dt, 1.7, over && (q - firm) * sg < 0), now = this.local(f, P.x, P.z)[1];
        if (!over && now * sg < 0) { over = true; cross(); P.mode = m; P.steps_ = f.step && !inwards ? (x, z) => this.ground(s, x, z, true) : null; }
        if (over && (r < .1 || t > 3.5 || held > .25 && (now - free) * sg < .1 || (now - free) * sg < 0 && o && (Math.abs(o.x) > .2 || Math.abs(o.y) > .2))) return end(); // whoever wants to go on walking can do so from here
      }
      P.v = v; P.y = damp(P.y, P.room?.isBuilding ? P.floor(P.x, P.z, P.y) : this.ground(s, P.x, P.z), 14, dt); P.gait(dt);
    } }; P.stopGesture?.(); return done;
  }

  // ---- every frame ------------------------------------------------------------------------------------
  // can the leaf be seen at the moment? If not, it can be hung a little further in or out without anybody noticing (front)
  seen(s) { const c = this.game.cam.cam, e = c.matrixWorldInverse?.elements, q = c.projectionMatrix?.elements, f = this.front(s), t = TURN * soft(s.o), w = f.two ? f.w / 2 : f.w; if (!e || !q) return false;
    for (const h of f.two ? [-1, 1] : [f.hinge]) for (const u of [0, w / 2, w]) for (const y of [.1, f.h]) { const [x, z] = this.at(f, h * (f.w / 2 - u * Math.cos(t)), -s.dir * u * Math.sin(t)), Y = f.p[1] + y, k = -(e[2] * x + e[6] * Y + e[10] * z + e[14]); if (k > .05 && Math.abs(e[0] * x + e[4] * Y + e[8] * z + e[12]) * q[0] < k * 1.08) return true; } return false; }
  // how far the camera is from the leaf: close by it is left out for a moment, or it would fill the picture
  brushes(s, h) { const f = this.front(s), c = this.game.cam.cam.position, t = TURN * soft(s.o), w = f.two ? f.w / 2 : f.w, [a, b] = this.local(f, c.x, c.z), x = -h * Math.cos(t), y = -s.dir * Math.sin(t), p = a - h * f.w / 2, k = clamp(p * x + b * y, 0, w); return c.y < f.p[1] + f.h + .15 ? Math.hypot(p - x * k, b - y * k) : 9; }
  // ... or it stands between the camera and you: then it fades away until it is out of the way
  covers(s, h) {
    const f = this.front(s), P = this.game.player, c = this.game.cam.cam.position, w = (f.two ? f.w / 2 : f.w) + .12, [a, b] = this.local(f, c.x, c.z), [u, v] = this.local(f, P.x, P.z), hx = h * f.w / 2, dx = u - a, dy = v - b; if (c.y > f.p[1] + f.h || Math.abs(P.y - f.p[1]) > 1.5 || Math.hypot(dx, dy) > 3.2) return false;
    for (const o of [s.o, Math.min(1, s.o + (s.want ? .3 : 0)), Math.max(0, s.o - (s.want ? 0 : .2))]) { const t = TURN * soft(o), ex = -h * Math.cos(t), ey = -s.dir * Math.sin(t), D = dx * ey - dy * ex; if (Math.abs(D) < 1e-4) continue; const k = ((hx - a) * ey + b * ex) / D, l = ((hx - a) * dy + b * dx) / D; if (k > 0 && k < 1 && l > -.02 && l < w) return true; } return false;
  }
  update(dt) {
    const G = this.game, I = G.interiors, B = I.b || I.by, c = G.cam.cam.position, inn = B && !B.isStore && B.front && (I.within ?? !!I.b) ? B : null; if (inn) this.use(B.door);
    for (const s of [...this.list]) {
      const own = B?.door === s.d, pin = inn?.door === s.d ? inn : null; if (s.pin !== pin && (s.fresh || !this.seen(s))) { s.pin = pin; s.was = null; } s.fresh = false; this.takeOut(s); if (s.who && !this.busy(s)) s.who = null; if (!s.who && s.want && (s.idle += dt) > .2) { s.want = 0; s.wait = 0; }
      if (s.o !== s.want) { if (this.blocked(s) && (s.wait += dt) < (s.want ? 2.5 : 1e9)) { /* somebody is in the way */ } else s.o = s.want ? Math.min(1, s.o + dt / OPEN) : Math.max(0, s.o - dt / SHUT); }
      this.hollow(s, s.o > 0 && !own && !s.pin && !this.store(s.d)); const f_ = s.d.front.two, [x, , z] = s.d.front.p, vis = Math.hypot(x - c.x, z - c.z) < 70 && (!s.pin || s.pin.f === 0); const T = s.thin ??= {}; for (const h of f_ ? [-1, 1] : [s.d.front.hinge]) { const near = vis && s.o > 0 && Math.hypot(x - c.x, z - c.z) < 4, q = near ? this.brushes(s, h) : 9, on = q < .5 || near && this.covers(s, h); T[h] = q < .16 ? 1 : clamp((T[h] || 0) + (on ? dt / .12 : -dt / .3)); } for (const { m, h, pane } of s.parts) { m.visible = vis && T[h] < (pane ? .5 : 1); m.userData.off = !vis; } this.pose(s); if (!s.o && !s.want && !s.who && !s.pin && G.time - s.due > .3) this.close(s);
    }
  }
}
