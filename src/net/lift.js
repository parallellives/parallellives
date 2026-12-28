// A lift for the other players. Whoever drives offers it, says who sits where and lets one after the other through a door; whoever comes along runs to that
// door, gets in, and from then on sits in their copy of the car until they get out. Each side only ever moves its own player.
// Between the two: { t: 'e', e: 'lift', d: { k, ... } } to one player. From the driver: offer, off, seat, wait, full, left, out, thrown, cross, way, map, list, swift, there. From the others: yes, no, board, in, stop, gone.
import { clamp, damp, angDiff } from '../engine/util.js';
import { KINDS } from '../life/traffic.js';
import { local } from '../play/frame.js';
import { places, sitPlace, besides, free, soft, doorKey } from '../play/seats.js';
import { Board } from '../play/driving.js';
const OUT = new Set(['out', 'floored', 'down']), OFFER = 26, some = (l, last = 'and') => l.length < 2 ? l[0] || '' : l.length === 2 ? `${l[0]} ${last} ${l[1]}` : `${l[0]} ${last} ${l.length - 1} others`, whose = n => n + (/s$/i.test(n) ? '’' : '’s');
export class Lift {
  constructor(net) {
    const G = this.G = net.G; this.net = net; this.asked = new Map(); this.said = new Map(); this.got = null; this.me = null; this.door = null; // asked: who has an offer from you; got: the offer you have; me: the seat you are in
    G.actions.offer((P, add) => { if (P.car && !P.mode) this.driver(P.car, add); else if (this.me) this.rider(add); else if (this.got && !P.riding && !P.room && !P.mode) this.guest(P, add); });
    G.on('thrown', (c, v) => { if (!c.pass) return; for (const pid of c.pass.keys()) if (c.bike) this.tell(pid, { k: 'thrown', v: Math.round(v) }); }); G.on('undrive', c => this.over(c)); G.on('route', () => { for (const pid of this.crewed()) this.way(pid); if (!G.route.cur?.by) this.shown = null; }); }
  tell(pid, d) { this.net.link.send({ t: 'e', e: 'lift', to: pid, d }); }
  name(pid) { return this.net.players.get(pid)?.name || 'Somebody'; }
  list(c) { return places(this.G.traffic.models[c.kind], c.kind); }

  // ---- at the wheel ------------------------------------------------------------------------------------------
  // seats nobody has: an NPC who rides along has the one in front
  left(c) { const used = new Set([...(c.pass?.values() || [])].map(q => q.i)); if (c.guest && c.kind !== 'bus') used.add(0); const l = this.list(c).map((_, i) => i).filter(i => !used.has(i)); return c.many && c.kind !== 'bus' ? l.sort((a, b) => (a === 0 || a > 2 ? 0 : 1) - (b === 0 || b > 2 ? 0 : 1)) : l; } /* with many coming, the third row fills before the second is in the way */
  // who could come along: close by, on foot, on their feet and not asked yet
  around(c) { const r = c.kind === 'bus' ? 12 : 8, l = []; for (const e of this.net.ents.values()) { const p = e.k === 'u' && e.ob; if (!p || p.car || p.room || OUT.has(p.state) || this.asked.has(e.owner) || c.pass?.has(e.owner) || this.said.get(e.owner) > this.G.time) continue; const d = Math.hypot(p.x - c.x, p.z - c.z); if (d < r && Math.abs(p.y - (c.y || 0)) < 2) l.push([d, e.owner]); } return l.sort((a, b) => a[0] - b[0]).map(q => q[1]); }
  driver(c, add) {
    if (c.wreck || c.speed > 8) return; const on = [...(c.pass || [])], come = on.filter(q => q[1].st !== 'in').map(q => q[0]), wait = [...this.asked.keys(), ...come]; if (!wait.length && c.speed < 1.8 && !c.stay) { const room = this.left(c).length, l = room ? this.around(c).slice(0, room) : []; if (l.length) return add({ label: `Offer ${some(l.map(p => this.name(p)))} a ${c.bike ? 'ride' : 'lift'}`, d: .3, run: () => this.give(c, l) }); }
    if (wait.length) return add({ label: wait.length > 1 ? 'Take back the offer' : `Take back the offer to ${this.name(wait[0])}`, d: .45, run: () => this.back(c) }); const sit = on.filter(q => q[1].st === 'in').map(q => q[0]); if (sit.length && c.speed < 1.8 && !c.stay) add({ label: sit.length > 1 ? 'Let somebody out' : `Let ${this.name(sit[0])} out`, d: .7, run: () => this.drop(sit) }); }
  give(c, l) { c.many = l.length + (c.pass?.size || 0) > 3; for (const pid of l) { this.asked.set(pid, { t: 0, c }); this.tell(pid, { k: 'offer', n: c.nid }); } const G = this.G; G.call(c.bike ? 'Need a ride? There’s room on the back.' : c.kind === 'bus' ? 'All aboard! Plenty of seats.' : l.length > 1 ? 'Need a lift? Hop in, all of you.' : 'Need a lift? Hop in.'); }
  // you have changed your mind: whoever has not sat down yet stays here
  back(c) { for (const pid of this.asked.keys()) this.tell(pid, { k: 'off' }); this.asked.clear(); for (const [pid, q] of [...(c.pass || [])]) if (q.st !== 'in') { this.tell(pid, { k: 'off' }); if (q.st !== 'board') c.pass.delete(pid); } }
  async drop(l) { let pid = l[0]; if (l.length > 1) { pid = await this.G.choose([...l.map(p => ({ t: this.name(p), value: p })), { t: 'Everybody', value: -1 }, { t: 'Never mind', value: 0 }], { title: 'Who gets out here?' }); if (!pid) return; } for (const p of pid < 0 ? l : [pid]) this.tell(p, { k: 'out' }); }
  // one after the other through the same door
  pump(c) { const L = this.list(c), busy = new Set(); for (const q of c.pass.values()) if (q.st === 'go' || q.st === 'board' && !(c.kind === 'bus' && q.t > .8) || q.st === 'out') busy.add(L[q.i].k); for (const [pid, q] of c.kind === 'bus' ? c.pass : [...c.pass].sort((a, b) => b[1].i - a[1].i)) if (q.st === 'wait' && !busy.has(L[q.i].k)) { busy.add(L[q.i].k); q.st = 'go'; q.t = 0; this.tell(pid, { k: 'seat', n: c.nid, i: q.i }); } }
  // you are not driving that car any more
  over(c) { for (const pid of this.asked.keys()) this.tell(pid, { k: 'off' }); this.asked.clear(); for (const [pid, q] of c.pass || []) this.tell(pid, { k: q.st === 'in' || q.st === 'board' ? 'left' : 'off' }); c.pass?.clear(); c.stay = c.full = false; }
  wheel(c, dt) {
    for (const [pid, a] of this.asked) if (a.c !== c || (a.t += dt) > OFFER) this.asked.delete(pid); const S = c.pass; if (!S) return; let stay = false; for (const [pid, q] of S) { q.t += dt; if (q.st === 'board' || q.st === 'out') { stay = true; if (q.t > 9) q.st = 'in'; } else if (q.st === 'go' && q.t > 18 || q.st === 'wait' && q.t > 60) { S.delete(pid); this.tell(pid, { k: 'off' }); } } c.stay = stay; c.full = [...S.values()].some(q => q.i === 0) && c.kind !== 'bus'; if (S.size) this.pump(c); }

  // ---- one map for the whole car -------------------------------------------------------------------------------
  // who sits in your car
  crewed() { return [...(this.G.car?.pass || [])].filter(q => q[1].st === 'in').map(q => q[0]); }
  // where you are going, told to somebody in your car
  way(pid) { const c = this.G.route.cur; if (c?.by) return; const w = c?.who && [...this.net.players].find(q => q[1].pin === c.who); this.tell(pid, c ? w ? { k: 'way', u: w[0] } : { k: 'way', x: Math.round(c.x * 10) / 10, z: Math.round(c.z * 10) / 10, l: String(c.label || '').slice(0, 60) } : { k: 'way' }); }
  // where whoever drives is going: the same line on your maps, until you get out. What you had chosen yourself comes back then
  led(d, pid, n) {
    const G = this.G, R = G.route, was = R.cur, x = +d.x, z = +d.z, w = d.u === undefined ? null : this.net.players.get(d.u); if (was && !was.by) this.own = was; if (d.x === undefined && !w) { if (was?.by && !was.who && was.label && Math.hypot(G.player.x - was.x, G.player.z - was.z) < 40) G.toast('You’re here: ' + was.label, 'pin'); return this.alone(); } if (w) R.follow(w.pin, pid); else { if (!Number.isFinite(x + z) || Math.abs(x) > 1e5 || Math.abs(z) > 1e5) return; R.set(x, z, String(d.l || '').slice(0, 60), false, pid); } this.shown = pid; G.toast(`${n} is going to ${w ? w.name : R.cur.label || 'a marker on the map'}`, 'pin'); G.emit('sfx', 'ui'); }
  // you choose somewhere yourself, or want theirs away: theirs stays as long as you sit there, yours is kept for later
  later(own) { if (own) { this.own = own; this.G.toast(`${this.name(this.me.pid)} chooses the way while you ride along. Yours comes back when you get out`, 'pin'); } return true; }
  // no longer: your own way again
  alone() { const R = this.G.route, o = this.own; this.own = this.shown = null; if (R.cur?.by) R.clear(1); if (o && !R.cur) o.who ? R.follow(o.who) : R.set(o.x, o.z, o.label, o.keep); }
  // whoever drives goes somewhere in one go (swift() in src/play/hop.js), and you with them. For a moment their car is neither here nor there
  async swift(d, n) {
    const G = this.G, P = G.player, m = this.me, x = +d.x, z = +d.z; if (!m || m.hop || !Number.isFinite(x + z) || Math.abs(x) > 1e5 || Math.abs(z) > 1e5) return; const q = m.hop = { x, z }; if (G.modal === 'map') G.ui.closePanel(); await G.cut(async () => { if (this.me !== m) return; q.on = 1; if (G.route.cur?.by) this.alone(); P.x = x; P.z = z; await G.hop.build(x, z); for (let i = 0; i < 300 && this.me === m && !this.found(m, i); i++) await G.wait(.1); if (this.me !== m) return; if (q.car) { const c = q.car; if (c !== m.c) { c.two = m.c.two; c.open = m.c.open; m.c = c; P.ride.c = c; } m.hop = null; this.pose(0); G.cam.snap(c.yaw + Math.PI); } else { m.hop = null; this.clear(); const [a, b] = G.hop.foot(q); P.place(a, b, 0, undefined, null); P.body.play('idle1', { fade: .1 }); this.tell(m.pid, { k: 'gone', w: 'out' }); } G.travel.sweep(); await G.wait(.2); }, .45); G.toast(`${n} has taken you to ${String(d.l || 'a marker on the map').slice(0, 40)}`, 'pin'); }
  // their car, where it has turned up
  found(m, i) { const q = m.hop; if (!q.at) return false; q.since ??= i; for (const e of this.net.ents.values()) if (e.k === 'c' && e.owner === m.pid && e.ob?.player === m.pid && !e.ob.gone && e.buf.length > 1) { const r = Math.hypot(e.ob.x - q.at[0], e.ob.z - q.at[1]); if (r < 30 || i - q.since > 15 && r < 500) { q.car = e.ob; return true; } } return false; }

  // ---- coming along ------------------------------------------------------------------------------------------
  copy(n) { const e = this.net.ents.get(n); return e?.k === 'c' && e.ob && !e.ob.gone ? e.ob : null; }
  guest(P, add) { const o = this.got; if (o.yes || !this.copy(o.n)) return; const w = whose(this.name(o.pid)), k = o.kind; add({ label: k === 'bus' ? `Get on ${w} bus` : KINDS[k]?.bike ? `Get on behind ${this.name(o.pid)}` : KINDS[k]?.boat ? `Get in ${w} boat` : `Get in ${w} car`, d: .1, prio: 1, run: () => { o.yes = 1; o.t = 0; this.tell(o.pid, { k: 'yes' }); } }); add({ key: 'X', label: 'No, thanks', d: 0, run: () => { this.got = null; this.tell(o.pid, { k: 'no' }); } }); }
  go(d, pid) {
    const G = this.G, P = G.player, c = this.copy(d.n), q = c && this.list(c)[d.i], no = why => { this.got = null; this.tell(pid, { k: 'gone', w: why }); }; if (!q || c.player !== pid || P.riding || P.room || P.mode && P.mode !== G.combat.act || G.combat.dead || Math.hypot(c.x - P.x, c.z - P.z) > 45) return no('far'); if (P.mode) G.combat.fight.finish(P.mode); if (P.mode) return no('far'); if (G.modal === 'choose') G.leave?.(); this.got = { pid, n: d.n, kind: c.kind, yes: 1, t: 0 };
    G.driving.take(c, 'traffic', { ...q, ready: () => { this.touch(c, q.k); this.tell(pid, { k: 'board' }); if (this.got) this.got.in = 1; }, done: side => this.sat(c, q, d.i, side, pid), fail: () => { if (!this.me) no(this.got?.off ? '' : 'cant'); } }); if (!G.driving.taking) no('cant'); }
  sat(c, q, i, side, pid) {
    const G = this.G, P = G.player, D = G.driving, off = this.got?.off; this.got = null; this.me = { c, q, i, side, pid, key: doorKey(c.M ??= G.traffic.models[c.kind], side, q.s), t: 0, rank: 0, want: off || 0 }; c.two = !!c.bike; c.open = !!c.bike || !!KINDS[c.kind].boat; P.ride = { lift: 1, c, bus: c.kind === 'bus', out: () => this.off() }; P.moving = 'x'; P.v = 0; P.face = null; P.body.gun = null; P.body.overlay(null); G.cam.lookT = -1; if (c.doors && !c.bike) D.swing(c, this.me.key, 0, .1); this.tell(pid, { k: 'in' }); if (!off) G.ui.hint?.(c.bike ? 'F to get off' : 'F to get out', 5); this.pose(0); }
  // your body in the seat, and your eyes
  pose(dt) {
    const G = this.G, P = G.player, m = this.me, { c, q } = m, b = P.body, M = G.traffic.models[c.kind], a = c.doors?.[m.key] || 0, o = { stopped: c.stopped }; if (!c.bike && q.s.p === undefined && a > .015 && m.t < 1.7) Object.assign(o, { side: m.side, key: m.key, pull: a, k: soft(m.t * 7) }); if (c.lift) { const p = c.pitch; c.pitch += c.lift; sitPlace(b, c, M, q, o); c.pitch = p; } else sitPlace(b, c, M, q, o); P.x = b.x; P.z = b.z; P.y = c.y || 0; P.yaw = b.yaw; P.v = 0;
    const s = q.s.p || M.at[q.s], e = c.bike ? [P.x, (b.at?.[1] ?? 1) + .70, P.z] : local(c, s.x, q.s.p ? s.y + .70 : Math.min(s.y + .66, (b.at?.[1] ?? 9) - (c.y || 0) + .62), s.z + .12); P.eye[0] = e[0]; P.eye[1] = e[1]; P.eye[2] = e[2]; const was = P.body.cur?.name, clip = c.bike ? 'drive' : 'sit1'; if (was !== clip) b.play(clip, { fade: .2 }); }
  rider(add) { const m = this.me; if (this.G.player.mode) return; const v = Math.abs(m.c.v || 0); add({ key: 'F', label: m.want && v > 2 ? m.c.bike ? 'Jump off' : 'Jump out' : m.c.bike || m.c.kind === 'bus' ? 'Get off' : 'Get out', d: 0, quiet: !m.want && (v > 2 || m.t > 7), run: () => this.stop() }); }
  // F: out as soon as it stands still; F again: now
  stop() { const m = this.me, v = Math.abs(m.c.v || 0); if (v < .8 || m.gone) { m.want = 1; return; } if (m.want && v > 2) return this.jump(v); m.want = 1; this.tell(m.pid, { k: 'stop' }); this.G.toast(`You ask ${this.name(m.pid)} to stop. F again to jump ${m.c.bike ? 'off' : 'out'}.`, 'car'); }
  // out of the seat for good, without a word about how
  clear() { const G = this.G, P = G.player; this.me = null; P.ride = null; P.moving = ''; free(P.body); return P; }
  // in one go, wherever there is a place to stand
  off() { const m = this.me, G = this.G, c = m.c; if (KINDS[c.kind].boat) { const P = this.clear(); P.y = -3.2; G.water.swim(); this.tell(m.pid, { k: 'gone', w: 'out' }); return; } const at = G.driving.spot({ ...c, yaw: c.yaw ?? c.a, K: KINDS[c.kind] }), P = this.clear(); P.place(at[0], at[1], c.yaw ?? c.a); P.body.play('idle1', { fade: .2 }); this.tell(m.pid, { k: 'gone', w: 'out' }); }
  jump(v) { const G = this.G, m = this.me, c = m.c; if (KINDS[c.kind].boat) { const P = this.clear(); P.y = -3.2; G.water.splash(P.x, P.z, 1.2); G.water.swim(Math.sin(c.yaw) * v * .5, Math.cos(c.yaw) * v * .5); this.tell(m.pid, { k: 'gone', w: 'jump' }); return; } const dir = c.yaw + ((c.v || 0) < 0 ? Math.PI : 0) + m.side * .3, b = G.player.body, at = c.bike ? G.world.solids.push(b.x, b.z, .28, .3) : G.driving.spot({ ...c, K: KINDS[c.kind] }), P = this.clear(); if (c.doors && !c.bike) { this.touch(c, m.key); G.driving.swing(c, m.key, .9); G.wait(.5).then(() => G.driving.swing(c, m.key, 0)); } P.place(at[0], at[1], dir); P.body.play('idle1', { fade: .1 }); G.cam.soft = .5; this.tell(m.pid, { k: 'gone', w: 'jump' }); G.combat.hurtMe((v - 5) * (c.bike ? 2.6 : 2.2), { kind: 'car', floor: true, dx: Math.sin(dir), dz: Math.cos(dir), force: Math.min(v, 14) }); }
  // through the door, if there is room; o: the car, as it moves or as it was left standing
  exit(o) {
    const G = this.G, D = G.driving, P = G.player, m = this.me, M = G.traffic.models[o.kind], K = KINDS[o.kind], s = m.q.s, own = m.q.sd[0]; if (K.boat) { const pid = m.pid; this.me = null; P.ride = null; G.cam.soft = .7; this.tell(pid, { k: 'board' }); G.boats.leave(o, s, () => this.tell(pid, { k: 'gone', w: 'out' })); return; } let sd = 0, fit = 1; for (const k of o.kind === 'bus' ? [own] : [own, -own]) { const f = K.bike || o.kind === 'bus' ? 1 : D.room(o, M, k, doorKey(M, k, s)); if (f < .35 || k !== own && !K.bike && this.beside(o)) continue; const a = besides(o, M, K, k, s), w = local({ x: o.x, z: o.z, yaw: o.yaw ?? o.a }, a[0], 0, a[1]), [x, z] = G.world.solids.push(w[0], w[2], .26, .3, o); if (Math.hypot(x - w[0], z - w[2]) < .12) { sd = k; fit = f; break; } } m.c = o; if (!sd) return this.off();
    const key = doorKey(M, sd, s), pid = m.pid; this.me = null; P.ride = null; P.moving = 'car'; P.air = false; P.vy = 0; G.cam.soft = .7; this.touch(o, key); this.tell(pid, { k: 'board' }); const end = () => { this.tell(pid, { k: 'gone', w: 'out' }); }, st = { c: o, t: 0, ph: 1, q: { fail: end }, bd: new Board(D, P, P.body, o, sd, s, -1, { fit, wheel: false }) }; D.taking = st;
    st.mode = P.mode = { id: 'car', update: (dt, inp) => { st.t += dt; if (st.bd.update(dt, inp)) { D.taking = null; P.mode = null; P.moving = ''; free(P.body); P.body.play('idle1', { fade: .22 }); G.actions.t = .3; end(); } } }; }
  // is somebody in the seat next to yours?
  beside(o) { const m = this.me, L = this.list(m.c), a = m.i, mate = { 1: 2, 2: 1, 3: 4, 4: 3 }[a]; if (!mate) return !!o.net; /* the driver */ return !!L[mate] && this.crew(m).some(q => q === mate); }
  crew(m) { const l = []; for (const e of this.net.ents.values()) if (e.k === 'u' && e.ob?.car === m.c && e.ob.place) l.push(e.ob.place - 1); return l; }
  // where the car went when its driver left it: it stands there, as one of the parked ones
  parked(c) { let b = null, bd = 3; for (const p of this.G.traffic.parked) { if (p.gone || p.kind !== c.kind) continue; const d = Math.hypot(p.x - c.x, p.z - c.z); if (d < bd) { bd = d; b = p; } } return b; }
  ride(dt) {
    const m = this.me, G = this.G, c = m.c, P = G.player; m.t += dt; if (m.hop?.on) { P.x = m.hop.at?.[0] ?? m.hop.x; P.z = m.hop.at?.[1] ?? m.hop.z; P.v = 0; return; } if (G.combat.dead) return this.off(); if (m.cross && G.lane.alone(m, dt)) return this.pose(dt); if (m.c !== c) return this.pose(dt); if (c.gone) { m.gone = (m.gone || 0) + dt; m.want = 1; c.v = 0; const p = this.parked(c); if (p?.wreck) return this.off(); this.pose(dt); if (p && !m.wait) { m.wait = 1; m.at = m.t + m.rank * (c.kind === 'bus' ? .9 : 1.3); } if (p && m.t >= m.at) return this.exit(p); if (!p && m.gone > 1.5) return this.off(); return; }
    const same = this.crew(m), L = this.list(c); m.rank = same.filter(i => i < m.i && L[i]?.k === m.q.k).length; this.pose(dt); if (m.want && Math.abs(c.v || 0) < .6 && m.t > .4) { m.hold ??= m.all ? m.t + m.rank * (c.kind === 'bus' ? .9 : 1.3) : m.t; if (m.t >= m.hold) this.exit(c); } else m.hold = undefined; }

  // ---- doors -------------------------------------------------------------------------------------------------
  // a door you move belongs to a car somebody else runs: it goes with what is told about you, and what is told about the car leaves it alone for a moment
  touch(c, key) { if (key) this.door = { c, key, t: 0 }; }
  told() { const T = this.G.driving.taking, d = this.door ??= T?.bd && T.c && !this.G.car && (T.bd.hinged || T.bd.bus) ? { c: T.c, key: T.bd.bus ? 'F' : T.bd.dk, t: 0 } : null; if (!d) return; const c = d.c, a = d.key === 'F' ? c.openF || 0 : c.doors?.[d.key] || 0; if (c.nid && this.net.out.has(c.nid)) return; const id = c.pk ?? (c.net ? c.nid : 0); return id ? [c.pk !== undefined ? 1 : 0, id, d.key, Math.round(a * 100)] : undefined; }
  keep(dt) { const d = this.door; if (!d) return; const a = d.key === 'F' ? d.c.openF || 0 : d.c.doors?.[d.key] || 0, T = this.G.driving.taking; (d.c.held ??= {})[d.key] = this.G.time + .7; if (a < .01 && !(T?.bd && T.c === d.c)) { if ((d.t += dt) > .4) this.door = null; } else d.t = 0; }

  // ---- what the others say -----------------------------------------------------------------------------------
  event(pid, d) {
    const G = this.G, c = G.car, n = this.name(pid), q = c?.pass?.get(pid), m = this.me?.pid === pid ? this.me : null; switch (d.k) {
      case 'offer': { const o = this.copy(d.n); if (!o || o.player !== pid || G.player.riding || this.got?.yes) return; this.got = { pid, n: d.n, kind: o.kind, t: 0 }; G.toast(`${n} offers you a ${o.bike ? 'ride' : 'lift'}`, 'car'); G.emit('sfx', 'horn2', o.x, 1, o.z); break; }
      case 'off': if (this.got?.pid !== pid) return; if (this.got.in) { this.got.off = 1; return; } { const was = this.got; was.off = 1; if (G.driving.taking?.q && !G.driving.taking.bd) G.driving.cancel(); this.got = null; G.toast(`${n} can’t take you just now`, 'car'); } break;
      case 'full': if (this.got?.pid === pid) { this.got = null; G.toast('No seat left', 'car'); } break;
      case 'wait': if (this.got?.pid === pid) { this.got.t = 0; G.toast('One moment: somebody is getting in there'); } break;
      case 'seat': this.go(d, pid); break;
      case 'cross': if (m && KINDS[m.c.kind].boat && (d.to === 'island' || d.to === 'miami')) this.G.lane?.along(m, d.to); break; /* over the line at sea: src/play/lane.js */
      case 'way': if (m) this.led(d, pid, n); break;
      case 'map': if (m || !d.on) G.menu.big.see(n, d.on && Array.isArray(d.m) && d.m.length === 4 && d.m.every(q => Number.isFinite(q) && Math.abs(q) < 2e5) && d.m[2] > 20 && d.m[3] > 20 ? d.m : null); break;
      case 'list': if (m) G.menu.big.read(d); break;
      case 'swift': if (m) this.swift(d, n); break;
      case 'there': if (m?.hop && Number.isFinite(d.x + d.z)) m.hop.at = [d.x, d.z]; break;
      case 'left': if (m) { m.want = 1; m.all = 1; } else if (this.got?.pid === pid) this.got.off = 1; break;
      case 'out': if (m) { m.want = 1; G.toast(`${n} lets you out here`, 'car'); } break;
      case 'thrown': if (m) { const b = G.player.body, v = clamp(+d.v || 0, 0, 60), a = m.c.yaw, at = G.world.solids.push(b.x, b.z, .28, .3), P = this.clear(); P.place(at[0], at[1], a); P.body.play('idle1', { fade: .1 }); G.cam.soft = .5; G.combat.hurtMe((v - 5) * 2.6, { kind: 'car', floor: true, dx: Math.sin(a), dz: Math.cos(a), force: Math.min(v, 14) }); } break;
      // to the driver
      case 'yes': { const a = this.asked.get(pid), i = a && a.c === c ? this.left(c)[0] : undefined; if (i === undefined) { this.asked.delete(pid); this.tell(pid, { k: a ? 'full' : 'off' }); return; } this.asked.delete(pid); (c.pass ??= new Map()).set(pid, { i, st: 'wait', t: 0 }); this.pump(c); if (c.pass.get(pid).st === 'wait') this.tell(pid, { k: 'wait' }); G.toast(`${n} is coming along`, 'car'); break; }
      case 'no': this.asked.delete(pid); this.said.set(pid, G.time + 15); G.toast(`${n} would rather walk`); break;
      case 'board': if (q) { q.st = q.st === 'in' ? 'out' : 'board'; q.t = 0; } break;
      case 'in': if (q) { q.st = 'in'; q.t = 0; this.pump(c); if (G.route.cur) this.way(pid); G.menu.big.sent = null; } else this.tell(pid, { k: 'out' }); break;
      case 'stop': if (q) G.toast(`${n} wants to get out`, 'car'); break;
      case 'gone': if (q) { c.pass.delete(pid); this.said.set(pid, G.time + 3); if (d.w === 'cant' || d.w === 'far') G.toast(`${n} can’t get in here`); else if (d.w === 'jump') G.toast(`${n} jumped ${c.bike ? 'off' : 'out'}`); this.pump(c); } break;
    } }
  // somebody has left the game
  gone(pid) { this.asked.delete(pid); this.said.delete(pid); this.G.car?.pass?.delete(pid); if (this.got?.pid === pid) { if (this.G.driving.taking?.q && !this.G.driving.taking.bd) this.G.driving.cancel(); this.got = null; } if (this.me?.pid === pid) this.me.want = this.me.all = 1; }
  update(dt) {
    const G = this.G, P = G.player, o = this.got; this.keep(dt); if (G.car) this.wheel(G.car, dt); if (this.me) { this.ride(dt); G.menu.big.again(); } else { if (this.shown) this.alone(); if (G.menu.big.seen) G.menu.big.see('', null); } if (o) { o.t += dt; const c = this.copy(o.n), T = G.driving.taking; if (!T?.q && (!c || o.t > (o.yes ? 60 : OFFER) || Math.hypot(c.x - P.x, c.z - P.z) > 45 || P.car)) { this.got = null; if (o.yes) this.tell(o.pid, { k: 'gone', w: 'far' }); } } }
}
