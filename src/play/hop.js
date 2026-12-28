// Fast travel, and long rides by taxi.
// Fast travel: from wherever you are to the place chosen on the map, as you are, on foot or at the wheel, and everybody who sits in your car comes along: G.hop.swift().
// Taxi: from the rank in front of an airport to anywhere in the city, and to places too far away to drive there in sight (Seoul and Bengaluru have
// their full size). The picture goes dark, the city is built at the other end, and you stand on the pavement there. Friends close by can come along.
// G.hop.go({ x, z, label, a }) does it, G.hop.menu() asks where to first. A spot with rank: 1 is a place where taxis wait.
import { on } from '../world/roads.js';
import { rest } from './car.js';
const FAR = 650; // metres: beyond this the taxi is not driven through the streets
export class Hop {
  constructor(game) { this.game = game; const G = game; G.hop = this; G.actions.offer((P, add) => { if (P.riding || P.mode || P.room || this.busy) return; const s = this.rank; if (s && Math.hypot(P.x - s.x, P.z - s.z) < 5) add({ label: 'Take a taxi', at: [s.x, s.z], r: 5, run: () => this.menu() }); if (this.inv) { const I = this.inv; add({ label: `Share the taxi to ${I.d.label} with ${I.name}`, d: 0, prio: 3, run: () => { this.inv = null; this.go(I.d, 0); } }); add({ key: 'X', label: 'No, thanks', d: 0, prio: 3, run: () => { this.inv = null; } }); } }); }
  get rank() { const P = this.game.player; let b = null, bd = 1e9; for (const k in this.game.spots) { const s = this.game.spots[k]; if (!s.rank) continue; const d = Math.hypot(s.x - P.x, s.z - P.z); if (d < bd) { bd = d; b = s; } } return b; }
  // too far for a drive through the streets, or no street leads there?
  // a house the place names itself (finds): then x, z is right in front of its door
  door(q) { return this.game.travel.live?.data.finds?.find(s => s.x === q.x && s.z === q.z); }
  far(q) { const G = this.game; return !!q.drop || G.travel.away && G.distTo(q) > FAR; }
  price(q) { return 4 + Math.round(this.game.distTo(q) / (this.game.travel.away ? 700 : 60)); }
  mates() { const G = this.game, N = G.net, P = G.player; return N ? [...N.players.values()].filter(q => q.ob && !q.ob.car && q.x !== undefined && Math.hypot(q.ob.x - P.x, q.ob.z - P.z) < 15) : []; }
  async menu() {
    const G = this.game, o = [], W = G.route.cur, money = n => G.price(n); if (W && !W.who) o.push({ t: W.label || 'The marker on my map', value: W }); for (const s of G.places) if (o.length < 9 && !s.rank && s !== W && G.distTo(s) > 150) o.push({ t: s.label, value: s }); if (!o.length) return G.toast('Set a marker on the map first (M)', 'pin');
    const q = await G.choose([...o.map(x => ({ ...x, note: money(this.price(x.value)) })), { t: 'Never mind', value: 0 }], { title: 'Where to?' }); if (!q) return; const L = this.mates(), d = { x: q.drop?.[0] ?? q.x, z: q.drop?.[1] ?? q.z, a: q.drop?.[2] ?? q.a, label: q.label || 'the marker' }; let all = 0; if (L.length) { all = await G.choose([{ t: 'Just me', value: 1 }, { t: L.length > 1 ? 'Everybody here' : 'With ' + L[0].name, value: 2 }], { title: 'Who is coming?' }); if (!all) return; }
    if (all === 2) for (const m of L) G.net.link.send({ t: 'e', e: 'trip', to: m.pid, d: { k: 'cab', to: G.travel.id, x: Math.round(d.x), z: Math.round(d.z), a: d.a, label: String(d.label).slice(0, 40) } }); await this.go(d, this.price(q)); }
  asked(name, d) { this.inv = { name, d }; this.invT = 30; this.game.toast(`${name} is taking a taxi to ${d.label}`, 'car'); this.game.emit('ding'); }
  async go(d, cost = 0) {
    const G = this.game, P = G.player; if (this.busy || P.riding || cost && !G.pay(cost, 'the fare')) return false; this.busy = true; const m = Math.hypot(d.x - P.x, d.z - P.z); try {
      G.emit('sfx', 'car_door', P.x, 1, P.z); await G.cut(async () => { const T = G.travel; P.take(null); if (T.live) { await this.build(d.x, d.z); const h = this.door(d), n = d.exact || h ? null : G.people.nav.near(d.x, d.z, 60), e = n?.e; P.place(e ? e.a.x + (e.b.x - e.a.x) * n.t : d.x, e ? e.a.z + (e.b.z - e.a.z) * n.t : d.z, d.a ?? h?.a ?? 0, undefined, null); T.sweep(); } else P.place(d.x, d.z, d.a ?? 0, undefined, null); if (!G.net) G.clock.hour = (G.clock.hour + Math.min(1.5, m / 24000)) % 24; }, .5); if (G.route.cur && !G.route.cur.who && Math.hypot(G.route.cur.x - d.x, G.route.cur.z - d.z) < 90) G.route.clear(); G.toast('You’re here: ' + d.label, 'pin'); return true;
    } finally { this.busy = false; } }
  // ---- fast travel -------------------------------------------------------------------------------------------
  // why it can't be done just now, in words for the player; '' when it can
  get why() {
    const G = this.game, P = G.player, L = G.net?.lift, c = G.car, m = P.mode; if (!G.route.cur) return 'Choose a place on the map first'; if (this.busy || G.travel.busy || G.frozen || G.combat.dead || G.driving.taking || G.driving.leaving) return 'Not right now'; if (G.flight.trip) return 'Not on board a plane'; if (L?.me) return `${L.name(L.me.pid)} is driving and can take you there`; if (c?.boat || P.room?.ship) return 'Go ashore first'; if (P.room?.own) return 'Go up to the street first'; if (P.ride) return 'Get off first';
    if (m === G.combat.act && m) return 'Not in the middle of a fight'; if (m && m.id !== 'swim') return 'Finish what you are doing first'; if ([...(c?.pass?.values() || [])].some(q => q.st !== 'in') || c?.stay) return 'Somebody is still getting in'; return ''; }
  // the city is built there, not here any more
  async build(x, z) { const T = this.game.travel, L = T.live; if (!L) return; L.last = L.lastA = null; T.focus = { x, z }; await L.arrive(x, z).finally(() => { T.focus = null; }); }
  // a piece of pavement by that place: [x, z, yaw]; exact: right there, if nothing is in the way
  foot(d, exact) { const G = this.game, [x, z] = G.world.solids.push(d.x, d.z, .35, .3); if (exact && G.groundAt(x, z, 1) > -.8) return [x, z, d.a]; const n = G.people.nav.near(d.x, d.z, 60) || G.people.nav.near(d.x, d.z, 900), e = n?.e; return e ? [e.a.x + (e.b.x - e.a.x) * n.t, e.a.z + (e.b.z - e.a.z) * n.t, d.a] : [x, z, d.a]; }
  // where a car can stand by that place: on the nearest street, at the side, else on open ground: [x, z, yaw]. Traffic makes room
  bay(c, d) {
    const G = this.game, T = G.traffic, S = G.world.solids, K = c.K, near = (x, z, r) => T.list.filter(q => q !== c && !q.gone && Math.hypot(q.x - x, q.z - z) < (K.L + q.K.L) / 2 + r), free = (x, z, a) => { const s = Math.sin(a), k = Math.cos(a); for (const o of [-K.L / 2, -K.L / 4, 0, K.L / 4, K.L / 2]) { const X = x + s * o, Z = z + k * o, [p, q] = S.push(X, Z, K.W + .1, .3); if (Math.hypot(p - X, q - Z) > .04 || G.groundAt(X, Z, 1) < -.6) return false; } return !near(x, z, .5).some(q => q.net || q.player || q.fare?.pass); };
    const q = T.laneNear(d.x, d.z), way = q ? Math.hypot(q.x - d.x, q.z - d.z) : 1e9; let b = null; if (q && way < 70) for (const o of [0, -8, 8, -16, 16, -24, 24, -36, 36, -50, 50]) { const s = q.s + o; if (s < 3 || s > q.lane.len - 3) continue; const [x, z, ux, uz] = on(q.lane, s), a = Math.atan2(ux, uz); if (free(x, z, a)) { b = [x, z, a]; break; } }
    for (let i = 0; !b && i < 60; i++) { const r = i ? 3 + Math.floor((i - 1) / 10) * 5 : 0, w = i * .628, x = d.x + Math.sin(w) * r, z = d.z + Math.cos(w) * r, a = d.a ?? c.yaw; if (free(x, z, a)) b = [x, z, a]; else if (free(x, z, a + Math.PI / 2)) b = [x, z, a + Math.PI / 2]; } if (!b && q) { const [x, z, ux, uz] = on(q.lane, q.s); b = [x, z, Math.atan2(ux, uz)]; } if (!b) return [d.x, d.z, c.yaw];
    for (const o of near(b[0], b[1], 7)) if (!o.net && !o.player && !o.fare) { if (o.driver) { G.bodies.free(o.driver); o.driver = null; } const i = T.list.indexOf(o); if (i >= 0) T.list.splice(i, 1); o.gone = true; } return b; }
  // your car, standing there as if it had just been parked; you are at the wheel
  set(c, [x, z, yaw]) { const G = this.game, P = G.player; Object.assign(c, { x, z, yaw, v: 0, l: 0, w: 0, kx: 0, kz: 0, vr: 0, vp: 0, steer: 0, slide: 0, lift: 0, mark: null, ok: undefined }); rest(G, c); P.x = x; P.z = z; P.y = c.y; P.yaw = yaw; G.driving.sit(P.body, c); G.cam.snap(yaw + Math.PI); G.cam.lookT = -1; }
  async swift() {
    const G = this.game, P = G.player, R = G.route, cur = R.cur; if (this.why) return false; const c = G.car, spot = G.places.find(s => s.x === cur.x && s.z === cur.z) || this.door(cur), p = spot?.drop, l = R.line, e = l?.whole && l.pts.at(-1), d = p ? { x: p[0], z: p[1], a: p[2] } : { x: cur.x, z: cur.z, a: spot?.a }, label = cur.label || 'your marker', m = Math.hypot(d.x - P.x, d.z - P.z); if (e && !spot && Math.hypot(e[0] - d.x, e[1] - d.z) > 150) { d.x = e[0]; d.z = e[1]; } /* no street leads all the way: to where it ends */
    const with_ = c?.pass ? [...c.pass].filter(q => q[1].st === 'in').map(q => q[0]) : [], N = G.net?.lift, g = G.company?.g; this.busy = true; if (G.modal === 'map') G.ui.closePanel(); if (g && !(c && g.c === c && ['in', 'along'].includes(g.st))) G.company.part(); for (const pid of with_) N.tell(pid, { k: 'swift', x: d.x, z: d.z, l: String(label).slice(0, 40) });
    try {
      await G.cut(async () => { if (G.interiors.b) G.interiors.leave(); if (P.mode?.id === 'swim') { P.mode = G.water.m = null; P.moving = ''; P.body.play('idle1', { fade: .01 }); G.emit('swim', false); } if (c) c.v = c.l = c.w = 0; else P.take(null); await this.build(d.x, d.z); const near = (x, z) => { if (R.cur === cur && Math.hypot(cur.x - x, cur.z - z) < 120) R.clear(); }; if (c && G.car === c) { const b = this.bay(c, d); near(b[0], b[1]); this.set(c, b); } else { let [x, z, a] = this.foot(cur.who ? { x: cur.x, z: cur.z } : d, !!spot); if (cur.who && Math.hypot(cur.x - x, cur.z - z) < 1.3) [x, z] = G.world.solids.push(cur.x + 1.2, cur.z + .7, .35, .3); /* beside them, not in their shoes */ P.room = null; near(x, z); P.place(x, z, a ?? Math.atan2(cur.x - x, cur.z - z), undefined, null); } for (const pid of with_) N.tell(pid, { k: 'there', x: P.x, z: P.z }); G.travel.sweep(); if (!G.net) G.clock.hour = (G.clock.hour + Math.min(3, m / (c ? 40000 : 9000))) % 24; await G.wait(.25); }, .45);
      if (R.cur) R.fresh(); G.toast(R.cur === cur ? `This is as close to ${label} as it gets` : 'You’re here: ' + label, 'pin'); G.emit('swift'); return true;
    } finally { this.busy = false; } }
  update(dt) { if (this.inv && (this.invT -= dt) < 0) this.inv = null; }
}
