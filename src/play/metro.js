// Riding the underground: down the stairs in the street, through the gates, onto a platform, into the next train, out somewhere else.
// Works for every place whose map comes with assets/places/<id>/metro.json; words and colours come from the place's own data (metro: () => import(...)).
//
// There are two spaces. The street has its stairs and, below, the first passage behind them. A station is built once, square to the axes, around the point where it is
// in the city; its passages look exactly like the ones below the stairs. In the middle of a passage you change from one space to the other (turn(): you, the camera and
// everything around it at once), so the stairs in the street can be where they really are and point any way they like.
// In a train you stand still and the station goes past; in the dark between two stations the next one takes its place.
// Trains are a function of the clock (src/metro/lines.js): everybody who plays together sees the same ones.
import { U } from '../engine/gfx.js';
import { Solids } from '../world/solids.js';
import { clamp, damp } from '../engine/util.js';
import { Lines, T, STOP, HALF, OUT } from '../metro/lines.js';
import * as B from '../metro/build.js';
import { Scene } from '../metro/scene.js';
import { Crowd } from '../metro/crowd.js';
import { Panel } from '../metro/panel.js';
import { Together } from '../metro/together.js';
const LOW = (B.Y1 + B.Y2) / 2 + .1, PI = Math.PI, near = (a, b) => Math.abs(a - b) < 1e-3;
// several sets of obstacles, each in a space of its own: [solids, x, z, 1 or -1 (turned round)]
class Parts {
  constructor() { this.l = []; }
  push(x, z, r, y, skip) { let hit = null; for (let k = 0; k < 2; k++) { let any = false; for (const [S, ox, oz, s] of this.l) { const q = S.push(s * (x - ox), s * (z - oz), r, y, skip); if (q[2]) { any = true; hit = q[2]; x = ox + s * q[0]; z = oz + s * q[1]; } } if (!any) break; } return [x, z, hit]; }
  ray(x, z, dx, dz, max, y, pad, skip) { for (const [S, ox, oz, s] of this.l) max = Math.min(max, S.ray(s * (x - ox), s * (z - oz), s * dx, s * dz, max, y, pad, skip)); return max; }
  ray3(x, y, z, dx, dy, dz, max) { let w = null; for (const [S, ox, oz, s] of this.l) { const q = S.ray3(s * (x - ox), y, s * (z - oz), s * dx, dy, s * dz, max); if (q[1]) [max, w] = q; } return [max, w]; }
  near(x, z, r, f) { for (const [S, ox, oz, s] of this.l) S.near(s * (x - ox), s * (z - oz), r, f); }
  get movers() { return null; }
}
export class Metro {
  constructor(game) {
    const G = this.game = game; this.on = false; this.sp = null; this.ride = null; this.dx = 0; this.now = 0; this.parts = new Parts(); this.passS = new Map(); this.free = new Set(); this.crowd = new Crowd(this); this.panel = new Panel(this); this.others = new Together(this);
    const me = this; this.R = { own: 1, metro: 1, kind: 'metro', open: false, y: 0, h: B.PASS, seats: [], solidsAt: () => me.parts, floorY: (x, z, y) => me.floor(x, z, y), lids: (x, z, P) => me.lids(x, z, P), stepped: (x, z) => me.stepped(x, z), tread: (x, z, y) => me.tread(x, z, y), get name() { return me.name; } };
    G.on('place', () => this.arrive()); G.actions.offer((P, add) => this.on && this.offer(P, add)); G.on('stood', () => { this.R.t = 0; });
  }
  async arrive() { this.close(); this.others.hook(); const G = this.game, L = G.travel.live, d = L?.metro; if (!d || !L.data.metro) return; const S = (await L.data.metro()).default; if (G.travel.live !== L) return; this.live = L; this.S = S; this.N = new Lines(d); this.view = new Scene(G.gfx, this.N, S, L.id); this.rate = S.rate; U.uDeep.value.x = 1; U.uDeepC.value.set(...S.light); this.on = true; this.t = 0; G.emit('metro', this); }
  close() { if (!this.on) return; this.on = false; this.reset(); this.crowd.clear(); this.view.leave(); this.view = null; U.uDeep.value.x = 0; U.uHoleN.value = 0; if (this.live) this.live.focus = null; this.live = null; this.plan = null; this.skipTo = null; }
  reset() { const P = this.game.player; if (P.room === this.R) P.room = null; this.sp = null; this.ex = null; this.ride = null; this.dx = 0; if (this.live) { this.live.focus = null; this.live.hide(false); } this.game.envHold = false; this.R.seats = []; this.crowd.clear(); this.panel.hud(null); }
  // ---- where things are ----------------------------------------------------------------------------------------------------------------------------------
  get st() { return this.sp === 'in' ? this.N.st[this.at.i] : this.sp === 'up' ? this.ex.st : null; }
  get name() { const s = this.st; if (!s) return ''; if (this.ride && this.moving) return this.ride.L.n[1]; const n = this.S.full(s); return `${n[1]}${/station$/i.test(n[1]) ? '' : ' Station'} · ${n[0]}`; }
  get low() { return this.sp === 'in' && this.game.player.y < LOW; }
  // the frame of the passage under an exit, in the street
  frame(q) { return q.F ??= (() => { const k = q.k % 2, a = q.a + PI, u = k ? B.UX : -B.UX; return { x: q.x - (u * Math.cos(a) + B.VT * Math.sin(a)), z: q.z - (-u * Math.sin(a) + B.VT * Math.cos(a)), a }; })(); }
  exit(st, k) { const e = st.ex[k]; return this.view.here(e[1], e[2], 1).find(q => q.st === st && q.k === k); }
  // the middle of a train that goes in direction d along platform j of a station; x: metres from where it stops
  pose(st, j, d, x = 0) { const o = d ? -1 : 1; return { x: st.x + o * x, z: st.z + j * B.BAY + o * B.TRACK, a: d ? PI : 0, o }; }
  // the bay (line) next to z
  bay(z) { const s = this.N.st[this.at.i]; return clamp(Math.round((z - s.z) / B.BAY), 0, Math.max(0, s.lines.length - 1)); }
  // you, the camera and all that depends on it from one frame { x, z, a } to another
  turn(F, H) { const G = this.game, P = G.player, C = G.cam, da = H.a - F.a, f = (x, z) => B.at(H, ...B.into(F, x, z)); [P.x, P.z] = f(P.x, P.z); P.yaw += da; P.mv += da; if (P.face != null) P.face += da; C.yaw += da; [C.t.x, C.t.z] = f(C.t.x, C.t.z); if (C.pu) C.pu = null; const c = C.cam.position; [c.x, c.z] = f(c.x, c.z); P.sync(); }
  // ---- ground and ceiling --------------------------------------------------------------------------------------------------------------------------------
  // where in the station: [x, z from the platform's middle, is it over the stairs to the platform]
  spot(x, z) { const s = this.N.st[this.at.i], X = x - s.x - this.dx, j = this.bay(z), Z = z - s.z - j * B.BAY, A = Math.abs(X); return [X, Z, Math.abs(Z) < B.WW + .05 && A > B.BOT && A < B.TOP]; }
  floor(x, z, y) {
    if (this.sp === 'up') { const [u, v] = B.into(this.ex.F, x, z), s = B.VT - v; return s > B.DOWN ? B.Y1 : s < 0 ? 0 : B.stairY(s); } if (this.moving) return B.Y2; const [X, , w] = this.spot(x, z); return w && (y < B.Y1 - .02 || Math.abs(X) > B.BOT + .7) ? B.wellY(X) : y < LOW ? B.Y2 : B.Y1;
  }
  lids(x, z, P) {
    if (this.sp === 'up') { const [, v] = B.into(this.ex.F, x, z), s = B.VT - v; if (s < 0) return [0, 1e9]; const f = s > B.DOWN ? B.Y1 : B.stairY(s); return [f, s < B.HOLE ? 1e9 : f + B.PASS, s < B.DOWN ? 1 : 0]; }
    const T = this.inside(x, z); if (T) return [B.Y2, B.Y2 + (Math.abs(z - T.z) > B.inCar.BW - .62 ? 1.72 : B.inCar.CEIL)]; /* under the rack over the seats */ const [X, , w] = this.spot(x, z), A = Math.abs(X), low = P.y < LOW; if (w && (!low || A > B.BOT + .7)) return [B.wellY(X), B.Y1 + B.HALL, 1]; if (low) return [B.Y2, B.Y2 + B.PLAT]; const s = this.N.st[this.at.i], [z0, z1] = B.span(Math.max(1, s.lines.length)), Z = z - s.z; return [B.Y1, B.Y1 + (A > B.EX || Z < z0 || Z > z1 ? B.PASS : B.HALL)];
  }
  stepped(x, z) { if (this.sp === 'up') { const s = B.VT - B.into(this.ex.F, x, z)[1]; return s > 0 && s < B.DOWN; } if (this.moving) return false; const [, Z, w] = this.spot(x, z); return w && Z < .6; }
  tread(x, z, y) { if (this.sp === 'up') { const s = B.VT - B.into(this.ex.F, x, z)[1]; return s <= 0 ? 0 : s >= B.DOWN ? B.Y1 : -(Math.floor(s / B.RUN) + 1) * B.RISE; } const [X, , w] = this.spot(x, z); if (!w) return this.floor(x, z, y); const n = 37, dx = (B.TOP - B.BOT) / n; return B.Y2 + Math.min(n, Math.floor((Math.abs(X) - B.BOT) / dx) + 1) * (B.Y1 - B.Y2) / n; }
  // is this point in one of the trains that stand here (or in yours)?
  inside(x, z) { for (const t of this.trains || []) { if (Math.abs(x - t.x) < 35.2 && Math.abs(z - t.z) < B.TW + .12) return t; } return null; }
  // ---- before you move ---------------------------------------------------------------------------------------------------------------------------------
  early(dt) {
    if (!this.on) return; const G = this.game, P = G.player; this.now = G.time; if (this.sp && P.room !== this.R) this.reset(); if (G.net && this.others.on !== G.net) this.others.hook();
    if (!this.sp) { if (P.room || P.riding) return; for (const q of this.view.near) { if (Math.abs(q.x - P.x) > 8 || Math.abs(q.z - P.z) > 8) continue; const F = this.frame(q), [u, v] = B.into(F, P.x, P.z), s = B.VT - v; if (s > -.02 && s < 2 && Math.abs(u - (q.k % 2 ? B.UX : -B.UX)) < B.HW && P.y < .6) { this.enter(q); break; } } return; }
    if (this.sp === 'in') { this.ways(); const s = this.st; if (!this.moving && !P.mode && !P.air) { const [X, Z, w] = this.spot(P.x, P.z); if (w && Z > .66 && Z < 1.74) P.x += dt * .5; void s; } } // the escalators run along x
  }
  // you are on the first step
  enter(q) { const P = this.game.player; this.sp = 'up'; this.ex = q; this.frame(q); this.view.kit(q.st); P.room = this.R; this.dx = 0; this.moving = false; let S = this.passS.get(q); if (!S) { const arms = this.arms(q); B.passageSolids(S = new Solids(), q.F, arms, q.k % 2); this.passS.set(q, S); } this.parts.l = [[S, 0, 0, 1]]; this.R.seats = []; this.paid = false; this.game.emit('metro down', q); }
  arms(q) { const n = q.st.ex.length, k = q.k - q.k % 2; return [1, k + 1 < n ? 1 : 0]; }
  // trains at this station now, and what is in your way
  ways() {
    const N = this.N, P = this.game.player, L = this.parts.l = [], S1 = this.view.S1 || (this.view.plat(this.st, 0), this.view.S1); let r = this.ride;
    if (r) { let q = N.find(r.id, this.now); const w = N.ride(q.t); this.q = q; const stop = w.on ? q.stop.next : q.stop; if (stop !== r.stop) { const e = this.skipTo; this.skipTo = null; if (e && e !== stop && this.jump(e)) q = this.q; else this.pull(stop); this.panel.replan(); } this.moving = q.t >= STOP; this.v = w.v; this.dx = (r.stop.d ? 1 : -1) * w.x; } else { this.moving = false; this.dx = 0; this.v = 0; } r = this.ride;
    const st = this.st, j = r ? N.platform(st.i, r.L.id).j : this.bay(P.z), me = st.lines[j]; this.at.j = j; this.trains = []; this.doors = [0, 0]; if (me) for (const d of [0, 1]) { const s = N.stop(me.L, me.i, d); if (!s) continue; for (const t of N.seen(s, this.now)) { if (r && r.id === t.id) continue; const p = this.pose(st, j, d, t.x); p.x += this.dx; this.trains.push({ ...p, d, id: t.id, t: t.t, off: t.x, v: t.v, stop: s, open: t.x ? 0 : N.doors(t.t) }); if (!t.x) this.doors[d] = N.doors(t.t); } }
    if (r) { const t = this.q.t, open = this.moving ? 0 : N.doors(t); this.trains.push({ ...this.pose(st, j, r.stop.d), d: r.stop.d, id: r.id, t: this.moving && this.q.stop !== r.stop ? t - T : t, off: 0, v: this.v, stop: r.stop, open, mine: true }); if (!this.moving) this.doors[r.stop.d] = open; }
    const x = st.x + this.dx, z = st.z + j * B.BAY, car = t => { L.push([S1.car, t.x, t.z, t.o]); if (t.open < .6) L.push([S1.shut, t.x, t.z, t.o]); };
    if (this.moving) { car(this.trains.at(-1)); return; } if (P.y < LOW) { L.push([S1.plat, x, z, 1]); for (const d of [0, 1]) { const t = this.trains.find(t => t.d === d && !t.off); if (t) car(t); if (!t || t.open < .6) L.push([S1.screen[d], x, z, 1]); } } else { const K = this.view.kit(st, true); L.push([K.H.S, x, st.z, 1], [K.PS, x, st.z, 1]); if (!this.paid && !this.can) L.push([this.shutGates(st), x, st.z, 1]); }
  }
  shutGates(st) { const n = Math.max(1, st.lines.length); return (this.gateS ??= {})[n] ??= (() => { const S = new Solids(); for (let j = 0; j < n; j++) for (const s of [-1, 1]) S.add([s * B.GATE - .1, j * B.BAY - 2.3, s * B.GATE + .1, j * B.BAY + 2.3, 999]); return S; })(); }
  // the train you are in has come to the next station (or another train takes its place in the dark, when you skip ahead)
  pull(stop) { const r = this.ride, was = r.stop, F = this.pose(was.s, this.N.platform(was.s.i, r.L.id).j, was.d), H = this.pose(stop.s, this.N.platform(stop.s.i, r.L.id).j, stop.d); r.stop = stop; this.at = { i: stop.s.i, j: 0 }; this.turn(F, H); this.R.t = 0; this.seats(H); this.crowd.turn(F, H); if (this.live && !this.plan) void 0; }
  // the places to sit: on the platform and in the trains that stand here
  seats(H) { const r = this.ride; if (r?.seats) this.sit(r.seats, H || this.pose(r.stop.s, this.at.j, r.stop.d)); }
  sit(l, F) { const t = this.view.P.train.seats; l.forEach((s, i) => { const [x, z] = B.at(F, t[i].x, t[i].z); s.x = x; s.z = z; s.y = B.Y2; s.a = t[i].a + F.a; }); return l; }
  chairs() { const st = this.st, z = st.z + this.at.j * B.BAY, k = `${st.i}.${this.at.j}`; if (this.benchK !== k) { this.benchK = k; this.bench = this.view.P.seats.map(s => ({ ...s, x: st.x + s.x, z: z + s.z })); } const l = [...this.bench]; for (const t of this.trains) if (!t.off && t.open > .3 || t.mine) l.push(...this.carSeats(t)); return l; }
  carSeats(t) { const m = this.sat ??= {}, r = this.ride; if (r && t.id === r.id) return r.seats ??= this.sit(this.fresh(), t); const q = m[t.d]; if (q && q.id === t.id && q.x === t.x && q.st === this.at.i) return q.l; const l = this.sit(this.fresh(), t); m[t.d] = { id: t.id, x: t.x, st: this.at.i, l }; return l; }
  fresh() { return this.view.P.train.seats.map(s => ({ h: s.h, kind: s.kind, first: s.first })); }
  // ---- after you have moved ----------------------------------------------------------------------------------------------------------------------------
  update(dt) {
    if (!this.on) return; const G = this.game, P = G.player, V = this.view; if ((this.t -= dt) < 0) { this.t = .3; const x = P.car?.x ?? P.x, z = P.car?.z ?? P.z; if (this.sp !== 'in') { V.streets(x, z); const q = V.near[0]; if (q && q.d < 48) V.kit(q.st); } }
    const K = V.kits.find(k => !k.done); if (K) { const t = performance.now(); do if (K.g.next().done) break; while (performance.now() - t < 1.6); }
    if (this.sp === 'up') this.above(); if (this.sp === 'in') this.below(dt); if (this.sp) this.stream(); else this.guard(); this.crowd.update(dt); this.panel.update(dt); if (this.want && this.ride) this.want = this.want; }
  // on the stairs and in the first half of the passage
  above() {
    const G = this.game, P = G.player, q = this.ex, [, v] = B.into(q.F, P.x, P.z), s = B.VT - v; if (s < -.04) { this.sp = null; this.ex = null; P.room = null; this.live.focus = null; G.emit('metro up', q); return; }
    const c = G.cam.cam.position, [cu, cv] = B.into(q.F, c.x, c.z); if (cv < B.AW + .02 && Math.abs(cu) < B.MID - .04 && c.y < -2.2) { const K = this.view.kit(q.st, true), u = K.units[(q.k - q.k % 2) / 2], F = { x: q.st.x + u.x, z: q.st.z + u.z, a: u.a }; this.sp = 'in'; this.at = { i: q.st.i, j: 0 }; this.turn(q.F, F); this.live.hide(true); G.envHold = true; this.unitF = null; this.ways(); }
  }
  below(dt) {
    const G = this.game, P = G.player, st = this.st, c = G.cam.cam.position; if (!this.ride && P.y > LOW) { // up in the hall: through a passage to the street?
      const K = this.view.kit(st, true); K.units.forEach((u, i) => { if (this.sp !== 'in') return; const F = { x: st.x + u.x, z: st.z + u.z, a: u.a }, [cu, cv] = B.into(F, c.x, c.z); if (cv < 0 || cv > B.AW || Math.abs(cu) < B.MID + .04 || Math.abs(cu) > B.UX + 2) return; const k = i * 2 + (cu > 0 ? 1 : 0), q = this.exit(st, k); if (!q) return; this.frame(q); this.turn(F, q.F); this.live.hide(false); G.envHold = false; const paid = this.paid; this.enter(q); this.paid = paid; }); if (this.sp !== 'in') return;
      const X = P.x - st.x, was = this.gx; this.gx = X; if (was !== undefined && Math.abs(X - was) < 2) for (const s of [-1, 1]) if ((was * s > B.GATE) !== (X * s > B.GATE)) this.gate(X * s < B.GATE); } else this.gx = undefined;
    // in or out of a train that stands here
    const t = this.trains && P.y < LOW ? this.trains.find(t => !t.off && Math.abs(P.x - t.x) < 35 && (P.z - t.z) * t.o > -1.62) : null; if (!this.moving) { if (t && !this.ride) this.board(t); else if (!t && this.ride) this.off(); } if ((this.R.t = (this.R.t || 0) - dt) < 0) { this.R.t = .3; this.R.seats = P.y < LOW && this.view.P ? this.chairs() : []; }
    if (this.ride && this.q.t > STOP - 2) { const n = this.q.t < STOP + HALF ? this.q.stop.next : null; if (n) this.view.plat(n.s, this.N.platform(n.s.i, this.ride.L.id).j); } if (!this.ride && !this.view.kits.some(k => k.st === st)) this.view.kit(st);
  }
  board(t) { const G = this.game, N = this.N; this.ride = { id: t.id, L: t.stop.c.L, stop: t.stop, from: this.origin ?? this.at.i, seats: this.carSeats(t) }; this.q = N.find(t.id, this.now); G.emit('metro ride', t.id); this.panel.replan(); }
  off() { const G = this.game, i = this.at.i; this.ride = null; this.skipTo = null; this.q = null; G.emit('metro off', i); this.panel.replan(); }
  // ---- fares: the card is held to the gate by itself -----------------------------------------------------------------------------------------------------
  get key() { return 'metro.' + this.live.id; } get card() { return this.game.save.get(this.key, null); } set card(v) { this.game.save.set(this.key, v); } get can() { const c = this.card; return c != null && c >= this.S.fare.base; } won(n) { return this.S.sign + n.toLocaleString('en-US'); }
  gate(into) {
    const G = this.game, F = this.S.fare, i = this.at.i; G.emit('sfx', 'ui'); if (into) { if (this.paid) return; this.paid = true; this.origin = i; this.fee = F.base; this.card = Math.max(0, (this.card || 0) - F.base); G.toast(`${this.S.card.name[1]}: ${this.won(F.base)} · ${this.won(this.card)} left`, 'coin'); return; }
    if (!this.paid) return; this.paid = false; const a = this.N.st[this.origin ?? i], b = this.N.st[i], km = Math.hypot(a.x - b.x, a.z - b.z) / 1000 * 1.25, more = Math.min((F.most ?? 1e9) - F.base, Math.max(0, Math.ceil((km - F.near) / F.step)) * F.more); this.origin = undefined; if (more > 0) this.card = Math.max(0, this.card - more); G.toast(more > 0 ? `${this.S.card.name[1]}: ${this.won(more)} more for ${Math.round(km)} km · ${this.won(this.card)} left` : `${this.S.card.name[1]}: ${this.won(this.card)} left`, 'coin'); if (this.plan?.to === i) this.panel.done();
  }
  // ---- what you can do -------------------------------------------------------------------------------------------------------------------------------------
  offer(P, add) {
    if (this.sp !== 'in' || P.room !== this.R) return; const st = this.st, p = this.panel; if (P.y > LOW) { const K = this.view.kit(st, true), H = K.H; for (const [x, z] of H.machines) add({ label: this.card == null ? `Buy a card (${this.S.card.name[1]})` : 'Top up your card', at: [st.x + x, st.z + z], r: 1.5, prio: .4, run: () => p.machine() }); for (const [x, z] of H.maps) add({ label: 'Choose where to go', at: [st.x + x, st.z + z], r: 1.7, prio: .3, run: () => p.map() }); for (const [x, z, , i] of H.shops) add({ label: 'See what they sell', at: [st.x + x, st.z + z], r: 4, prio: -.5, run: () => p.shop(this.S.shops[i]) }); if (!this.paid && !this.can && Math.abs(Math.abs(P.x - st.x) - B.GATE) < 1.6) add({ label: 'The gate stays shut: ' + (this.card == null ? 'you need a card' : 'too little on the card'), d: .4, prio: 0, run: () => p.machine() }); }
    else if (!this.ride) { const X = P.x - st.x, Z = P.z - st.z - this.at.j * B.BAY; for (const s of [-1, 1]) { for (const q of [-1, 1]) add({ label: q < 0 ? 'Buy a cold drink' : 'Buy a warm drink', at: [st.x + s * 17.9, st.z + this.at.j * B.BAY + q * .44], r: 1.1, prio: .5, run: () => p.drink(q < 0 ? 0 : 1) }); for (const x of [19.5, 26.5, 33.5]) if (Math.abs(X - s * x) < 2) add({ label: 'Look at the line map', at: [st.x + s * x, st.z + this.at.j * B.BAY + Math.sign(Z || 1) * .5], r: 1.4, prio: -.1, run: () => p.map() }); } }
    if (P.y < LOW) add({ label: 'Line map', d: 1.9, key: 'X', prio: -1, run: () => p.map() }); if (this.ride && p.canSkip()) add({ label: 'Skip ahead to ' + p.canSkip().s.n[1] + (this.others.offer ? ' with ' + this.others.offer.name : ''), d: 0, key: 'F', run: () => p.skip() });
  }
  // another train of the same line, which will be at stop 'end' (or the one before it) next, takes the place of yours
  jump(end) { const r = this.ride, c = end.c; for (const want of [end, end.prev]) for (let k = 0; k < c.k; k++) { const q = this.N.train(c, k, this.now); if ((q.t >= STOP + HALF ? q.stop.next : q.stop) !== want) continue; r.id = q.id; this.pull(want); this.q = q; r.skipped = this.now; return true; } return false; }
  // ---- the city above: it is made ready where you will come up ------------------------------------------------------------------------------------------
  stream() { const L = this.live, P = this.game.player; if (this.sp === 'up') { L.focus = this.ex; return; } const to = this.plan ? this.N.st[this.plan.to] : null; if (this.ride && this.moving) { if (to) L.focus = to; return; } const s = this.st; if (!this.ride || !L.focus) { const K = this.view.kits.find(k => k.st === s); let b = null, bd = 9; if (K && P.y > LOW) K.units.forEach((u, i) => { const d = Math.hypot(P.x - s.x - u.x, P.z - s.z - u.z); if (d < bd) { bd = d; const F = { x: s.x + u.x, z: s.z + u.z, a: u.a }, [x] = B.into(F, P.x, P.z), e = s.ex[i * 2 + (x > 0 && u.arms[1] ? 1 : 0)]; b = e && { x: e[1], z: e[2] }; } }); L.focus = b || s; } }
  // nobody walks into the stairs without meaning to
  guard() { const G = this.game; for (const q of this.view.near) { if (q.d > 60) break; const F = this.frame(q), u0 = q.k % 2 ? B.UX : -B.UX; for (const p of G.people.list) { if (p.room || p.y < -.5 || Math.abs(p.x - q.x) > 7 || Math.abs(p.z - q.z) > 7) continue; const [u, v] = B.into(F, p.x, p.z), s = B.VT - v; if (p.player || Math.abs(u - u0) > 1.3 || s < -.3 || s > 5.2) continue; const side = u - u0 < 0 ? -1 : 1, [x, z] = s < 1.2 ? B.at(F, u, B.VT + .32) : B.at(F, u0 + side * 1.75, v); p.x = x; p.z = z; if (p.off !== undefined) p.barT = 0; } } }
  // ---- before the picture -----------------------------------------------------------------------------------------------------------------------------
  late(dt) {
    if (!this.on) return; const G = this.game, c = G.cam.cam.position, V = this.view, o = { cam: c, street: this.sp !== 'in', time: this.now, trains: [] }; if (this.sp !== 'in') { let q = this.ex; if (!q) { const n = V.near[0]; if (n && n.d < 45) q = n; } const K = q && V.kits.find(k => k.st === q.st); if (K?.done) o.up = { K, k: (q.k - q.k % 2) / 2, F: this.frame(q) }; }
    else {
      const st = this.st, j = this.at.j, p = V.plat(st, j), x = st.x + this.dx, z = st.z + j * B.BAY, K = V.kits.find(k => k.st === st && k.done), low = c.y < B.Y1 - .6; o.plat = { p, x, z, open: this.doors }; if (K && (!this.ride || !this.moving)) o.hall = { K, x, z: st.z, low }; else o.cap = { n: Math.max(1, st.lines.length), x, z: st.z }; for (const t of this.trains || []) o.trains.push({ d: t.d, x: t.x, z: t.z, a: t.a, open: t.open });
      this.boards(st, j); const dim = this.ride?.skipped ? clamp(Math.abs(this.now - this.ride.skipped) / .5 - .15) : 1; U.uDeep.value.y = 1 * (.12 + .88 * Math.min(dim, this.dark ?? 1));
      U.uSunCol.value.multiplyScalar(0); U.uNight.value = .25; U.uWet.value = 0; U.uLamp.value = 1; if (U.uRain) U.uRain.value = 0; U.uFog?.value && this.clear(U.uFog.value);
    }
    if (this.sp !== 'in') U.uDeep.value.y = 1; if (this.sp) G.gfx.exposure = 1 + .8 * clamp((-1 - c.y) / 3); /* bright halls: white lamps on white tiles */ V.show(o);
  }
  clear(f) { if (f.isVector4 || f.isVector3 || f.isVector2) { f.x = 0; if (f.isVector4) f.w *= 1; } }
  // the boards on the platform and the screens in the train
  boards(st, j) {
    const k = Math.floor(this.now * 2); if (this.bk === k + st.i * 1e6) return; this.bk = k + st.i * 1e6; const N = this.N, S = this.S, V = this.view, me = st.lines[j]; if (!me) return; for (const d of [0, 1]) { const s = N.stop(me.L, me.i, d), to = s && !s.last ? N.towards(s)[0] : null, ko = Math.floor(k / 8) % 2; if (!s || s.last && !this.trains.some(t => t.d === d)) { V.led(d, [[[' ', '#fff']]]); continue; } const w = N.wait(s, this.now, 2), n = to ? to.n[ko] : S.w.last?.[ko] ?? 'Last stop'; V.led(d, [S.say.led(w[0], w[1], n, S.w, !ko), w[1] !== undefined ? S.say.led(Math.max(13, w[1]), 0, n, S.w, !ko) : [[' ', '#fff']]]); if (to) V.front(d, me.L, `${to.n[0]}  ${to.n[1]}`); }
    if (this.ride) { const q = this.q, r = N.ride(q.t), here = q.t < STOP - 1, s = here ? q.stop : q.stop.next, e = Math.floor(k / 6) % 2, L = this.ride.L, to = N.towards(here ? q.stop : s)[0], ch = this.change(s, L); void r; V.screen({ L, to: to ? to.n[e] : '', head: (here ? S.say.here : S.say.soon)[e], name: s.s.n[e], change: ch.slice(0, 4), swap: e ? 'Change here' : S.say.swap, side: !here }, `${s.s.i}${here}${e}${L.id}`); }
  }
  change(s, L) { const o = []; for (const q of s.s.lines) if (q.L.s !== L.s && q.L !== L && !o.some(w => w.s === q.L.s)) o.push(q.L); return o; }
}
void OUT; void near; void damp;
