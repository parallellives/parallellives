// The way to somewhere: along pavements on foot, along roads in a car, and the floating arrow at the end of it.
import { NODES, node, EDGE, elsewhere } from '../world/plan.js';
import { AIRPORTS } from '../../content/airports.js';
import { Wayfinding } from '../world/wayfinding.js';
import { propMat } from '../engine/mats.js';
// the streets of the first city: from crossing to crossing, and the road over to the airport
const own = () => { const o = [], id = n => n.i * 100 + n.j, S = Wayfinding.street; for (const n of NODES) for (const [k, i, j] of [['e', 1, 0], ['s', 0, 1]]) { const m = n.arms[k] && node(n.i + i, n.j + j); if (m) o.push(S(id(n), id(m), 0, 4, 2 * (i ? n.hh : n.hv), [n.x, n.z, m.x, m.z])); } const A = AIRPORTS.miami, w = NODES.filter(n => n.z === A.road.z).sort((a, b) => a.x - b.x)[0]; if (w) o.push(S(id(w), 9999, 0, 5, 2 * A.road.half, [w.x, w.z, EDGE.x0, A.road.z, A.x + 9, A.road.z])); return o; };
let home = null; export const ways = () => { const L = elsewhere(); return L ? L.ways ??= new Wayfinding(L) : home ??= new Wayfinding(null, own()); };
const OFF = 32, BACK = 45; // so far (m) beside the line, or back along it, and another way is looked for
export class Route {
  // cur: where to, { x, z, label, keep, who }; pts: the way from you to the last street; dots: [[from, to], ...] what lies beside the streets, in a straight line; dist: metres to go
  constructor(game) { this.game = game; this.cur = null; this.t = 0; this.fresh(); game.on?.('place', () => this.fresh()); }
  fresh() { this.line = null; this.pts = []; this.dots = []; this.dist = 0; this.job = null; this.wait = 0; this.t = 0; }
  // by: another player who has chosen it, at whose side you ride (src/net/lift.js)
  // while it is there your own can wait, and yours comes back afterwards: led()
  set(x, z, label, keep, by) { if (!by && this.led({ x, z, label, keep })) return; this.fresh(); this.cur = { x, z, label, keep, by }; this.plan(); this.game.emit('route', this.cur); }
  // the way to somebody who walks about, and it goes along with them; who: a marker, { name, x, z, y }
  follow(who, by) { if (!by && this.led({ who })) return; this.fresh(); this.cur = { who, by, label: who.name, get x() { return who.x; }, get z() { return who.z; }, get y() { return who.y; } }; this.plan(); this.game.emit('route', this.cur); }
  led(own) { const L = this.game.net?.lift; return !!(this.cur?.by && L?.me && L.later(own)); }
  clear(by) { if (!this.cur || !by && this.led()) return; this.cur = null; this.fresh(); this.game.emit('route', null); }
  get road() { const G = this.game; return !!(G.player.car || G.net?.lift?.me || G.player.ride?.c); } // at the wheel, or in the seat beside it
  get me() { const P = this.game.player, c = P.car || P.ride?.c; return c && !c.boat ? { x: c.x, z: c.z, yaw: c.v < -1 ? undefined : c.yaw } : { x: P.x, z: P.z }; }
  // look for a way; until it is found the old one stays
  plan() {
    const G = this.game, c = this.cur, car = this.road, m = this.me; if (!c || this.job) return; const near = Math.hypot(m.x - c.x, m.z - c.z), W = ways(), job = this.job = { x: c.x, z: c.z }, take = l => { if (this.job !== job) return; this.job = null; this.wait = l?.whole ? .8 : 4; if (!l || l.pts.length < 2) { this.line = null; this.none = 1; this.show(); return; } this.none = 0; this.line = { ...l, car, x: job.x, z: job.z, s: 0, top: 0 }; this.show(); };
    if (!car && near < 700) { const l = this.walk(m.x, m.z, c.x, c.z); if (l) return take(W.line(l, true)); } W.find({ x0: m.x, z0: m.z, x1: c.x, z1: c.z, car, yaw: car ? m.yaw : undefined, stop: () => this.job !== job }).then(take, e => { console.error('way', e); take(null); });
  }
  // on pavements, where those are known from here to there
  walk(x0, z0, x1, z1) { const N = this.game.people.nav, s = N.near(x0, z0), g = N.near(x1, z1), far = elsewhere() ? 60 : 1e9; if (!s || !g || s.d > far || g.d > far) return null; const at = q => [q.e.a.x + (q.e.b.x - q.e.a.x) * q.t, q.e.a.z + (q.e.b.z - q.e.a.z) * q.t]; if (s.e === g.e) return [at(s), at(g)]; const p = N.path(x0, z0, x1, z1), e = p.at(-1); return p.length && (e === g.e.a || e === g.e.b) ? [at(s), ...p.map(n => [n.x, n.z]), at(g)] : null; }
  // where you are on the line; what lies behind you is taken off
  show() {
    const c = this.cur, m = this.me, l = this.line; if (!c) return; const D = Math.hypot(m.x - c.x, m.z - c.z); this.dots = []; if (c.who && D < 25 || !l) { this.pts = c.who && D < 25 ? [[m.x, m.z], [c.x, c.z]] : []; if (!l && this.none && D >= 25) this.dots = [[[m.x, m.z], [c.x, c.z]]]; this.dist = D; return; }
    const P = l.pts, d = l.d; let bd = 1e9, bs = l.s, bi = 1; for (const [lo, hi] of [[l.s - 90, l.s + 260], [0, l.len]]) { for (let i = 1; i < P.length; i++) { if (d[i] < lo) continue; if (d[i - 1] > hi) break; const dx = P[i][0] - P[i - 1][0], dz = P[i][1] - P[i - 1][1], w = d[i] - d[i - 1] || 1, t = Math.max(0, Math.min(1, ((m.x - P[i - 1][0]) * dx + (m.z - P[i - 1][1]) * dz) / (w * w))), k = Math.hypot(P[i - 1][0] + dx * t - m.x, P[i - 1][1] + dz * t - m.z); if (k < bd - .01) { bd = k; bs = d[i - 1] + t * w; bi = i; } } if (bd < OFF) break; }
    l.s = bs; l.off = bd; l.top = Math.max(l.top, bs); const from = Math.min(l.len, bs + Math.min(14, bd * 1.6)); while (bi < P.length - 1 && d[bi] < from) bi++; const w = d[bi] - d[bi - 1] || 1, t = Math.max(0, Math.min(1, (from - d[bi - 1]) / w)), a = [P[bi - 1][0] + (P[bi][0] - P[bi - 1][0]) * t, P[bi - 1][1] + (P[bi][1] - P[bi - 1][1]) * t], side = bd > OFF * .7; this.pts = [...(side ? [] : [[m.x, m.z]]), a, ...P.slice(bi)]; if (side) this.dots.push([[m.x, m.z], a]); const e = P.at(-1), rest = Math.hypot(e[0] - c.x, e[1] - c.z); if (rest > 3) this.dots.push([e, [c.x, c.z]]); this.dist = l.len - bs + bd + rest;
  }
  // is it still the right one?
  stale() { const l = this.line, c = this.cur; if (!l) return true; return l.car !== this.road || Math.hypot(l.x - c.x, l.z - c.z) > (c.who ? 18 : .5) || l.off > (l.car ? OFF : 20) || l.top - l.s > BACK || !l.whole; }
  update(dt) {
    const G = this.game, P = G.player; if (this.cur) { this.wait -= dt; if ((this.t -= dt) < 0) { this.t = .1; this.show(); if (this.wait < 0 && this.stale()) this.plan(); } if (!this.cur.keep && !this.cur.by /* whoever drives has arrived when their own line ends */ && Math.hypot(P.x - this.cur.x, P.z - this.cur.z) < (this.road ? 14 : 5) && !(Math.abs((this.cur.y ?? P.y) - P.y) > 3)) { const { label: l, who } = this.cur; this.clear(); if (l) G.toast(who ? l + ' is right here' : 'You’re here: ' + l, 'pin'); } } this.arrows(dt); }
  arrows() { const G = this.game, T = G.THREE; this.pool ??= []; const L = G.markers.filter(m => m.arrow).concat(this.cur && !this.cur.keep ? [{ x: this.cur.x, z: this.cur.z, y: this.cur.who ? (this.cur.y ?? G.groundAt(this.cur.x, this.cur.z)) + .5 : G.groundAt(this.cur.x, this.cur.z) }] : []); L.forEach((m, i) => { const a = this.pool[i] ??= (() => { const q = new T.Mesh(new T.ConeGeometry(.34, .62, 4, 1).rotateX(Math.PI), propMat({ color: [1, .3, .22], emi: [1.5, .34, .22], rough: .5 })); q.matrixAutoUpdate = false; q.frustumCulled = false; G.gfx.scene.add(q); return q; })(); a.matrix.makeRotationY(G.time * 1.6); a.matrix.setPosition(m.x, (m.y ?? G.groundAt(m.x, m.z)) + 2.55 + Math.sin(G.time * 2.4) * .12, m.z); a.matrixWorld.copy(a.matrix); a.visible = true; }); for (let i = L.length; i < this.pool.length; i++) this.pool[i].visible = false; }
}
