// The way across the sea. In the middle of it one place becomes the other: thick mist lies there, so that nobody sees the change, and what is left behind goes on as a hazy outline.
// Whoever is on a ferry or in a boat crosses with it: only the numbers of the place change, by exactly the same amount for you, the boat, the camera and the waves.
import * as THREE from 'three';
import { clamp, damp } from '../engine/util.js';
import { U } from '../engine/gfx.js';
import { mats } from '../engine/mats.js';
import { island, city } from '../world/afar.js';
import { KINDS } from '../life/traffic.js';
import { ISLE, PIER } from '../world/plan.js';
import { shore } from './water.js';
import { FROM_CITY as O, LINE } from '../../content/places/sealane.js';
const sm = (a, b, t) => { t = clamp((t - a) / (b - a)); return t * t * (3 - 2 * t); }, HYS = 14, WIDE = 330, DEEP = 95; // the mist begins this far from the line, and is thickest this near to it
export class Lane {
  constructor(game) { const G = this.game = game; this.mist = 0; this.far = {}; this.was = G.travel.id; this.ready = null; G.on('place', () => this.sight()); this.sight(); const q = this.light = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mats.beaconFactory()); q.frustumCulled = false; q.matrixAutoUpdate = false; q.visible = false; q.renderOrder = 7; q.userData.noRefl = 1; G.gfx.scene.add(q); }
  get end() { const id = this.game.travel.id; return id === 'miami' ? 'a' : id === 'island' ? 'b' : null; }
  // where you are between the two, counted in the city's numbers
  z(p) { return this.end === 'b' ? p.z + O.z : p.z; }
  // the outline of the other side
  async sight() { const G = this.game, e = this.end; for (const k in this.far) if (this.far[k].visible !== undefined) this.far[k].visible = k === e; U.uSeaO.value.set(e === 'b' ? O.x : 0, e === 'b' ? O.z : 0); if (!e || this.far[e]) return; this.far[e] = {}; try { const m = e === 'a' ? await island(O.x, O.z) : city(-O.x, -O.z); this.far[e] = m; m.visible = this.end === e; G.gfx.scene.add(m); } catch (q) { delete this.far[e]; console.warn('the other side', q); } }
  // who is crossing, and with what
  get mine() { const G = this.game, P = G.player; if (P.room?.ship) return P.room.ship.at ? null : P.room.ship; return G.car?.boat ? G.car : null; }
  update(dt) {
    const G = this.game, e = this.end; if (!e) { this.mist = 0; return; } const c = G.cam.cam.position, z = this.z(c), d = Math.abs(z - LINE), k0 = z > 330 && z < 1180 ? 1 - sm(DEEP, WIDE, d) : 0, k = this.mist = this.hold ? damp(this.mist, 1, 2, dt) : this.mist > k0 + .02 ? damp(this.mist, k0, .8, dt) : k0; if (k > 0) { const F = U.uFog.value; F.x = Math.max(F.x, F.x + (.0115 - F.x) * k ** 1.6); F.y += (.008 - F.y) * k; F.z = Math.max(F.z, .9 + .1 * k); } U.uMist.value = sm(0, .75, k);
    const m = this.mine, r = P => P?.K?.boat && this.soon(Math.abs(this.z(P) - LINE) < 460); if (!m) return r(G.player.ride?.c); const s = this.z(m); this.soon(Math.abs(s - LINE) < 460); if (e === 'a' ? s > LINE + (m.ship || m.room ? 0 : HYS) : s < LINE - (m.room ? 0 : HYS)) this.cross(m); }
  // the other side, its people too, loaded while there is still a way to go
  soon(near) { if (!near || this.ready) return; const G = this.game; this.ready = G.travel.info(this.end === 'a' ? 'island' : 'miami').then(async D => { fetch('assets/places/island/index.json').catch(() => { }); for (const [k] of D.people || []) await G.bodies.load(k); }).catch(e => console.warn('ahead', e)); }
  async cross(m) {
    const G = this.game, to = this.end === 'a' ? 'island' : 'miami', q = to === 'island' ? -1 : 1; if (G.travel.busy || this.t > G.time) return; if (m.room && (to === 'island' ? m.p.to !== 'b' : m.p.to !== 'a')) return; this.t = G.time + 3; if (m.pass) for (const [pid, s] of m.pass) if (s.st === 'in') G.net?.lift.tell(pid, { k: 'cross', to }); this.hold = 1; try { await G.travel.go(to, { x: m.x + q * O.x, z: m.z + q * O.z, yaw: m.yaw, still: true, keepHour: true, with: m.room ? 'ship' : 'boat' }); } catch (e) { console.warn('crossing', e); } this.hold = 0; this.ready = null; }
  // You sit in somebody else's boat, and they have just crossed: you too. For a moment there is no such boat, here or there; yours goes on alone in the mist until theirs is back
  async along(me, to) { const G = this.game, c = me.c, q = to === 'island' ? -1 : 1; if (!this.end || G.travel.id === to || me.cross) return; me.cross = { to, t: 0 }; this.hold = 1; try { for (let i = 0; i < 40 && G.travel.busy; i++) await G.wait(.1); await G.travel.go(to, { x: c.x + q * O.x, z: c.z + q * O.z, yaw: c.yaw, still: true, keepHour: true, with: 'boat' }); } catch (e) { console.warn('crossing', e); } this.hold = 0; this.ready = null; }
  // true as long as the boat has to be moved from here
  alone(me, dt) { const G = this.game, N = G.net, T = G.traffic, X = me.cross; let c = me.c; X.t += dt; const e = G.travel.id === X.to && !G.travel.busy && [...N.ents.values()].find(e => e.k === 'c' && e.owner === me.pid && e.ob?.player === me.pid && KINDS[e.ob.kind].boat && e.buf.length > 1); if (e || X.t > 45) { if (c.solo) { const i = T.list.indexOf(c); if (i >= 0) T.list.splice(i, 1); c.gone = true; c.net = undefined; } me.cross = null; if (e) { const n = e.ob; me.c = n; n.two = c.two; n.open = true; G.player.ride.c = n; G.cam.soft = .8; } return false; }
    if (c.gone && !c.solo) { c.solo = 1; c.gone = false; c.net = N; c.nid = undefined; c.player = 0; c.empty = true; } if (c.solo) { if (!T.list.includes(c)) T.list.push(c); c.x += Math.sin(c.yaw) * c.v * dt; c.z += Math.cos(c.yaw) * c.v * dt; } return true; }
  // far out in the water, and no boat: somebody always comes by
  offers(P, add) { const G = this.game, b = this.end === 'b' ? shore()?.box : { x0: ISLE.x0, x1: ISLE.x1, z0: ISLE.z0, z1: PIER.z1 }; if (!b || !this.end || this.saved || Math.hypot(Math.max(b.x0 - P.x, P.x - b.x1, 0), Math.max(b.z0 - P.z, P.z - b.z1, 0)) < 60) return; add({ label: 'Wave for help', d: 1.4, prio: -.2, run: () => this.rescue(P) }); }
  async rescue(P) { const G = this.game, m = P.mode; this.saved = true; try { P.body.play('tread', { fade: .3 }); G.toast('A fishing boat has seen you'); await G.wait(1.6); if (P.mode !== m) return; await G.cut(async () => { if (P.mode !== m) return; P.mode = G.water.m = null; P.moving = ''; const [x, z, a] = this.end === 'b' ? [92, -92, 0] : [47, 246, Math.PI]; P.place(x, z, a, undefined, null); P.body.play('idle1', { fade: .1 }); G.emit('swim', false); G.cam.snap?.(a + Math.PI); }, .8); G.toast(this.end === 'b' ? 'They put you ashore on the mole' : 'They put you ashore at the pier'); } finally { this.saved = false; } }
  // the numbers have just changed: your own boat, you and the camera go along. The ferries do it by themselves (src/play/ferry.js)
  early() { const G = this.game, id = G.travel.id; if (id === this.was) return; const was = this.was; this.was = id; this.sight(); const q = was === 'miami' && id === 'island' ? -1 : was === 'island' && id === 'miami' ? 1 : 0, c = G.car?.boat ? G.car : G.player.ride?.c?.K?.boat ? G.player.ride.c : null; if (!q || !c || G.player.room) return; this.move(c, q * O.x, q * O.z); }
  move(c, dx, dz) { const G = this.game, P = G.player, T = G.cam.t; c.x += dx; c.z += dz; P.x += dx; P.z += dz; T.x += dx; T.z += dz; G.cam.cam.position.x += dx; G.cam.cam.position.z += dz; if (P.body?.at) { P.body.at[0] += dx; P.body.at[2] += dz; } c.berth = undefined; G.boats.shift(dx, dz); }
  // the light on Tansy Head: two flashes, then dark for a while
  late(dt) { const G = this.game, q = this.light, on = this.end && G.clock.lampOn; q.visible = !!on; if (!on) return; const t = G.time % 9, k = Math.max(0, 1 - Math.abs(t - .5) / .35) + Math.max(0, 1 - Math.abs(t - 1.7) / .35), x = -930 + (this.end === 'a' ? O.x : 0), z = 128 + (this.end === 'a' ? O.z : 0), c = G.cam.cam, d = Math.hypot(c.position.x - x, c.position.z - z), s = Math.min(26, 2.2 + d * .012); q.material.uniforms.k.value = k * (1 - U.uMist.value) * (this.end === 'a' ? .8 : 1); if (k <= 0) { q.visible = false; return; } q.matrix.compose(V.set(x, 27, z), c.quaternion, W.set(s, s, s)); q.matrixWorld.copy(q.matrix); }
}
const V = new THREE.Vector3(), W = new THREE.Vector3();
