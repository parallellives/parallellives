// Shopping: looking along the shelves, the basket, the counter and what is done for you there, walking out without paying,
// and everybody you meet in a shop. What is on sale, for how much, and what the owners say: content/stock.js. What you own: pockets.js.
// For other code: game.stores.here (the shop you are in: key, name, kind, goods …), game.stores.owe(key). Events: 'purchase' ({ shop, kind, id, price }), 'service' ({ shop, kind, what }), 'stole' ({ shop, kind, worth }), 'till' ({ shop, kind, n }).
import { KINDS, CROSS, itemOf, listOf } from '../stock.js';
import { STAFF, DAYS } from '../dialogue.js';
import { PASS, ASKED } from '../reactions.js';
import { WEAPONS } from '../weapons.js';
import { PEOPLE } from '../people.js';
import { everybody } from '../cast.js';
// nobody behind a counter looks like you: somebody else of the same sort, always the same one in that shop
const notYou = (id, you, n) => { if (id !== you) return id; const l = Object.keys(PEOPLE).filter(k => k !== you && PEOPLE[k].g === PEOPLE[id].g && PEOPLE[k].tags.includes('casual')); return l[(n || 0) % l.length] || id; };
import { Grid } from '../../src/world/grid.js';
import { CHAT, seated } from '../../src/world/about.js';
import { change } from '../../src/life/lines.js';
import { clamp, damp, angDiff } from '../../src/engine/util.js';
const R = Math.random, pick = l => l[Math.floor(R() * l.length)], between = (a, b) => a + R() * (b - a), low = s => s[0].toLowerCase() + s.slice(1);
// an amount in dollars that is a round number (1, 2 or 5 and zeros) in the money of the place
const round = (n, G) => { const r = G.travel?.at?.money?.rate || 1; if (r === 1) return n; const v = n * r, p = 10 ** Math.floor(Math.log10(v)), k = v / p; return (k < 1.5 ? 1 : k < 3.5 ? 2 : k < 7.5 ? 5 : 10) * p / r; };
// where alcohol is what you come for (adult in KINDS) nobody is under age
const MINORS = new Set(everybody().filter(k => PEOPLE[k].age < 21)), minors = c => c.Q?.adult ? [...MINORS] : [];
const ABLE = ['fixed', 'talk'], AT_EASE = ['fixed', 'talk', 'sit', 'dance', 'pass'];
const LOOKS = ['look', 'think', 'idle3', 'look2', 'breathe'];
export default {
  id: 'stores', basket: [], folk: [], ctx: null, busy: false,
  init(G) { this.G = G; G.stores = this; this.basket = []; this.folk = []; this.ctx = null; this.busy = false; this.able = false; G.on('store', (B, F, put) => this.open(this.of(B, F), put)); G.on('enter', B => { if (B.isStore) this.hello(this.of(B)); }); G.on('staffed', (k, r, put) => { const c = KINDS[k] || k === 'arcade' ? this.of(r) : null; if (c) this.people(c, put); }); },
  // the shop as the rest of this file sees it
  of(r, F = r.isStore ? r.floor(0) : null) {
    if (F) return F.ctx ??= { R: r, key: r.key, name: r.name, kind: r.kind, Q: r.sort, col: r.colour, goods: F.goods, counter: F.spots.counter, chairs: F.R.chairs || [], stops: F.stops, queue: F.queue, grid: F.grid, inn: F.inn, out: null, S: F.solids, y: r.y, W: r.W, seats: F.seats };
    if (r.ctx) return r.ctx; if (!r.goods && r.kind !== 'arcade' || r.isBuilding) return null; const d = r.doorAt, S = this.G.world.solids, inn = [d.p[0] - d.n[0] * 2.2, d.p[2] - d.n[1] * 2.2], g = new Grid(S, r.box, r.y, inn), q = r.spots.counter;
    return r.ctx = { R: r, key: 'r:' + r.kind, name: r.name, kind: r.kind, Q: KINDS[r.kind] || { people: [2, 3] }, goods: r.goods || [], counter: q, chairs: [], stops: (r.stops || r.cabs || []).map(s => g.free(s)).filter(s => s && !(r.staff || []).some(q => Math.hypot(q.x - s.x, q.z - s.z) < .75)), queue: q && g.free({ x: q.x, z: q.z, a: q.a }), grid: g, inn, out: [d.p[0], d.p[2]], S, y: r.y, W: 9, seats: r.seats };
  },
  get here() { const r = this.G.player.room; return !r ? null : r.isStore || !r.isBuilding && (r.goods || r.ctx) ? this.of(r) : null; },
  keeper(c) { if (c?.tent) return c.cook && !c.cook.gone ? c.cook : null; return c && this.G.people.list.find(p => p.serve && p.room === c.R && !p.gone); },
  get sum() { return this.basket.reduce((a, id) => a + itemOf(id).p, 0); }, get unpaid() { return this.basket.length > 0 && this.able; },
  owe(key) { return this.G.save.get('debts', {})[key] || 0; }, setOwe(key, n) { const d = this.G.save.get('debts', {}); if (n > 0) d[key] = n; else delete d[key]; this.G.save.set('debts', d); },

  // ---- who is in the shop -------------------------------------------------------------------------
  open(c, put) { // the shop can be seen into from the street, or you have just come in: see src/world/windows.js
    this.owner(c, put); this.sight(c); this.people(c, put);
  },
  owner(c, put = c.put) { const G = this.G, B = c.R; for (const s of B.floor(0).staff) put(() => G.people.make(notYou(s.id, G.player.av, Math.floor(Math.abs(B.seed || 0))), { x: s.x, y: s.y, z: s.z, yaw: s.a, state: 'fixed', fixed: 1, clip: s.clip, clips: s.clips, role: s.role, name: B.keeper.name, room: B, serve: 1, home: s })); },
  hello(c) { c.greet = 1.1; c.warned = false; const o = c.outside; if (o && !o.gone && o.state !== 'out') { this.G.people.remove(o); c.outside = null; this.owner(c); } },
  // how well each place to stand can be seen through the window and the door: some of the customers should be where you notice them
  sight(c) { const B = c.R, w = [...(B.wins || []), B.door.bay.door || [-.5, .5]], y = c.y + 1.35; for (const s of c.stops) { let n = 0; for (const q of w) for (const t of [.2, .5, .8]) { const [x, z] = B.P(q[0] + (q[1] - q[0]) * t, .9), dx = s.x - x, dz = s.z - z, l = Math.hypot(dx, dz) || 1, a = B.uv(s.x, s.z), b = B.uv(x, z); if (Math.abs(a[0] - b[0]) < (a[1] - b[1]) * 1.4 && c.S.ray(x, z, dx / l, dz / l, l, y) > l - .1) n++; } s.seen = n; } },
  // how many customers there are now: by what is sold, by the size of the shop, and by the hour
  many(c) { const G = this.G, h = G.clock.hour, [a, b] = c.Q.people || [1, 3], X = c.R.box, area = c.R.isStore ? c.R.W * c.R.D : X ? Math.abs((X[2] - X[0]) * (X[3] - X[1])) : 60, rush = c.Q.seat ? h > 12 && h < 14.5 || h > 18.5 && h < 22.5 ? 1.35 : h > 8 && h < 23 ? 1 : .6 : h > 10 && h < 20 ? 1.1 : .7; return clamp(Math.round((a + R() * (b - a + .99)) * 1.8 * clamp(area / 48, .8, 1.7) * rush), b > 1 ? 2 : 1, [4, 8, 11, 14][G.gfx.tier] ?? 8); },
  async people(c, put) {
    const G = this.G, Q = c.Q; c.put = put; c.next = between(10, 28); c.used = new Set(); const n = this.many(c), chairs = Q.seat ? c.seats.filter(s => !G.people.taken.has(s)) : [], sit = Math.min(Math.ceil(chairs.length * .85), Math.ceil(n * .7)), seats = seated(chairs, sit); c.n = Math.min(Math.max(1, n - sit), Math.max(1, Math.ceil(c.stops.length * .7))); /* on their feet */ let left = c.n;
    for (let i = 1; left > 1; i++) { const two = c.stops.filter(s => s.pal === i); if (!two.length) break; if (two.length < 2 || R() < .35) continue; const t = between(25, 70); for (const s of two) this.come(c, false, false, s, t); left -= 2; }
    for (let i = 0; i < sit + left; i++) { if (i < sit) put(() => G.people.sitDown(seats[i], true, G.inside.about.who(c.R, 'casual', minors(c), 1, seats[i]), { fixed: 1, room: c.R, y: seats[i].y, ...(c.Q?.adult ? { seed: Math.floor(R() * 1e9) } : {}) })); else this.come(c, false); } if (c.W > 6.5 && c.goods.length > 3 && R() < .35) this.come(c, false, true);
  },
  // one more person: already looking at something, or just coming in by the door
  // s0, t0: at just this place and for so long, for two who talk
  come(c, door, helper, s0, t0) {
    const G = this.G, D = door && c.R.isStore && G.doors ? c.R.door : null; if (D) { const q = G.people.list.find(p => p.state === 'walk' && !p.mate && !p.jog && !p.fixed && !p.pass && Math.hypot(p.x - D.p[0], p.z - D.p[2]) < 11); if (q && this.join(c.R, q)) return; } const s = s0 || this.free(c), sd = R() < .5 ? 1.9 : -1.9, at = D ? [D.p[0] + D.n[1] * sd + D.n[0] * .3, D.p[2] - D.n[0] * sd + D.n[1] * .3] : door ? c.out || c.inn : s && [s.x, s.z]; if (!s) return; const f = { c, s, goal: s, then: 'go', mode: D ? 'pass' : door ? 'go' : 'look', t: t0 || between(3, 12), wait: 0, helper }; s.by = f;
    c.put(async () => { const p = await G.people.make(G.inside.about.who(c.R, c.R.kind === 'nursery' ? 'casual' : undefined, minors(c), 0, s) || 'm01', { x: at[0], z: at[1], y: D ? D.front.p[1] : c.y, yaw: D ? Math.atan2(D.p[0] - at[0], D.p[2] - at[1]) : door ? Math.atan2(c.inn[0] - at[0], c.inn[1] - at[1]) : s.a ?? R() * 6, state: 'fixed', fixed: 1, clip: s.clip || pick(LOOKS), room: D ? null : c.R, fade: door ? 0 : 1, hold: !helper && !s.pal && c.Q.stock?.length > 4 && R() < .4 ? 'basket' : null, ...(s.pal ? { clips: s.clip === 'talk1' ? CHAT : [...CHAT.slice(1), CHAT[0]], until: between(4, 9) } : {}) }); if (!p) { s.by = null; return null; } f.p = p; if (D) { p.fixed = 0; G.doors.send(p, D, true, { cross: () => { p.room = c.R; p.fixed = 1; }, fail: () => this.off(f), then: () => { p.goto('fixed'); f.path = this.way(c, p, s) || [[s.x, s.z]]; f.i = 0; f.mode = 'go'; p.moving = undefined; } }); } else if (door) { f.path = this.way(c, p, s) || [[s.x, s.z]]; f.i = 0; if (G.player.room === c.R) G.emit('sfx', 'bell_shop', at[0], 1.8, at[1], { vol: .5 }); } this.folk.push(f); return p; });
  },
  // somebody from the street comes in as one more customer
  join(B, p) {
    const c = this.of(B, B.floors[0]), n = this.folk.filter(f => f.c === c).length; if (!c.put || n > (c.n || 1) || c.Q?.adult && MINORS.has(p.av)) return false; const s = this.free(c); if (!s) return false; const f = { c, s, goal: s, then: 'go', mode: 'pass', t: between(3, 12), wait: 0, p }; s.by = f; this.folk.push(f); c.put(async () => p);
    this.G.doors.send(p, B.door, true, { cross: () => { p.room = B; p.fixed = 1; }, fail: () => this.off(f), then: () => { p.goto('fixed'); f.path = this.way(c, p, s) || [[s.x, s.z]]; f.i = 0; f.mode = 'go'; p.moving = undefined; } }); return true;
  },
  // back in the street, nobody's customer any more
  off(f) { const p = f.p, G = this.G; this.drop(f); G.windows?.forget(p); p.room = null; p.fixed = 0; p.hold = null; p.goto('walk', G.people.lane(p)); G.people.anim(p); },
  free(c) { const P = this.G.player, F = this.folk.filter(f => f.c === c && f.p), l = c.stops.filter(s => !s.by && !s.pal && !c.stops.some(q => q !== s && q.by && Math.hypot(q.x - s.x, q.z - s.z) < .62) && !F.some(f => !f.s && Math.hypot(f.p.x - s.x, f.p.z - s.z) < .62) && !(P.room === c.R && Math.hypot(s.x - P.x, s.z - P.z) < 1)); if (c.R.isStore && P.room !== c.R && c.stops.filter(s => s.by && s.seen > 2).length < 2) { const v = l.filter(s => s.seen > 2); if (v.length) return pick(v); } return l.length ? pick(l) : null; },
  way(c, p, s) { return c.grid.path(p.x, p.z, s.x, s.z); },

  // ---- every frame ----------------------------------------------------------------------------------
  update(dt, o, G) {
    const P = G.player, was = this.ctx, c = this.here; if (was && was.R !== c?.R) this.left(was); this.ctx = c; const k = this.keeper(c); this.able = !!k && ABLE.includes(k.state); if (c) this.inside(c, k, dt);
    for (const f of [...this.folk]) { if (f.p.gone) { this.drop(f); continue; } if (f.p.far < 45) this.live(f, dt); }
  },
  drop(f) { if (f.s?.by === f) f.s.by = null; if (f.queued) f.c.line = null; const i = this.folk.indexOf(f); if (i >= 0) this.folk.splice(i, 1); },
  inside(c, k, dt) {
    const G = this.G, P = G.player, C = G.combat; if (this.basket.length && !P.hold && !P.mode && !C?.aiming && !C?.W?.model && !C?.dead) P.take('basket', this.tint(c)); if (!this.basket.length && P.hold === 'basket') P.take(null);
    if (k && this.able) { const d = Math.hypot(P.x - k.x, P.z - k.z), Q = c.Q; if (c.greet > 0 && (c.greet -= dt) <= 0 && k.state === 'fixed') { const n = this.owe(c.key); G.speak(k, n ? CROSS.owes.map(t => change(t, x => x.replace('${n}', G.price(n)))) : Q.hi || STAFF[k.role]?.hi || ['Hello!'], 3.4); k.glance = 4; }
      const e = Math.hypot(P.x - c.inn[0], P.z - c.inn[1]); if (this.basket.length && e < 1.7 && !c.warned) { c.warned = true; k.glance = 5; G.speak(k, CROSS.leaving, 2.6, { p: 4, loud: 3 }); } else if (e > 3.2) c.warned = false; if (k.state === 'fixed') this.mindShop(c, k, d, dt); }
    if (c.put && c.next !== undefined && (c.next -= dt) < 0) { c.next = between(10, 28); if (this.folk.filter(f => f.c === c).length < c.n) this.come(c, true); }
  },
  // the owner turns to you when you are close, and otherwise gets on with it
  mindShop(c, k, d, dt) {
    const h = k.home, P = this.G.player, off = h ? Math.hypot(k.x - h.x, k.z - h.z) : 0, turn = a => { k.yaw += clamp(angDiff(k.yaw, a), -3 * dt, 3 * dt); }; if (k.errand) return k.errand(dt); /* on the way to a table */ if (this.busy && this.busy !== true) return; const near = d < 2.9 && !k.seat;
    if (off > .12) { const a = Math.atan2(h.x - k.x, h.z - k.z); turn(a); k.v = damp(k.v, Math.min(1.1, off * 2 + .2), 6, dt); const q = c.S.push(k.x + Math.sin(a) * k.v * dt, k.z + Math.cos(a) * k.v * dt, .2, c.y + .12); if (Math.hypot(q[0] - k.x, q[1] - k.z) < k.v * dt * .2) k.lost = (k.lost || 0) + dt; if (k.lost > 1.5) { q[0] = h.x; q[1] = h.z; k.lost = 0; } k.x = q[0]; k.z = q[1]; this.G.people.gait(k); if (Math.hypot(k.x - h.x, k.z - h.z) <= .12) { k.v = 0; this.settle(k, h.clip); } return; }
    if (near && !k.near) { k.near = 1; k.clips = null; this.settle(k, 'idle1'); } else if (!near && k.near && d > 3.4) { k.near = 0; k.clips = h?.clips || k.clips0 || null; k.until = 2; this.settle(k, h?.clip || 'idle1'); } if (k.near) turn(Math.atan2(P.x - k.x, P.z - k.z)); else if (h && !k.seat) turn(h.a);
  },
  settle(p, clip) { p.v = 0; p.clip = clip; p.time = 0; p.moving = undefined; p.b.rate = 1; this.G.people.anim(p); },
  // a customer: looks at something, walks on, now and then pays and goes
  live(f, dt) {
    const G = this.G, p = f.p, c = f.c, P = G.player; if (p.fade < 1 && f.mode !== 'gone') p.fade = Math.min(1, p.fade + dt * 1.6); if (!AT_EASE.includes(p.state)) { f.scared = true; p.hold = null; return; } if (p.state !== 'fixed') return;
    const away = c.R.isStore && P.room !== c.R && !(G.doors && this.folk.filter(q => q.c === c).length > (c.n || 1)); // while you only look in from the street, as many leave as come in
    if (f.scared) { f.scared = false; f.helper = false; if (f.s) f.s.by = null; f.s = null; if (away) this.next(f); else { f.fast = true; this.leave(f); } }
    if (f.goal && (f.mode === 'look' || f.mode === 'queue')) { const bx = f.goal.x - p.x, bz = f.goal.z - p.z, r = Math.hypot(bx, bz); if (r > .05 && r < 1.2) { const m = Math.min(r, .7 * dt), x = p.x + bx / r * m, z = p.z + bz / r * m; if (!this.crowd(c).some(q => q !== p && !q.seat && Math.hypot(q.x - x, q.z - z) < Math.min(.5, Math.hypot(q.x - p.x, q.z - p.z)))) { p.x = x; p.z = z; } } } // back to their place after letting somebody by
    if (f.mode === 'look') { f.t -= dt; const s = f.s; if (s?.a !== undefined) p.yaw += clamp(angDiff(p.yaw, s.a), -2.6 * dt, 2.6 * dt); if (f.reach > 0 && (f.reach -= dt) <= 0) p.b.overlay(null); else if (s?.gx !== undefined && !s.clip && !f.done && f.t < f.half) { f.done = 1; p.b.overlay('grab', 'arm'); f.reach = 1; } if (f.helper && !f.told && p.far < 2.2 && P.room === c.R) { f.told = 1; p.glance = 3; G.speak(p, PASS.helper, 2.6); } if (f.t > 0) return; p.b.overlay(null); if (!f.helper && f.n > 1 && R() < .45) { if (c.queue && !c.line && c.counter && this.keeper(c)) { c.line = f; f.queued = 1; this.send(f, c.queue, 'queue'); } else if (away) this.next(f); else this.leave(f); return; } this.next(f); }
    else if (f.mode === 'queue') { const k = this.keeper(c); f.t -= dt; if (k) p.yaw += clamp(angDiff(p.yaw, Math.atan2(k.x - p.x, k.z - p.z)), -2.6 * dt, 2.6 * dt); if (!f.said && f.t < 5) { f.said = 1; if (k && ABLE.includes(k.state) && !this.busy && P.room === c.R) G.speak(k, PASS.price, 2.2); } if (f.t > 0) return; if (P.room === c.R) { G.emit('sfx', 'coin', p.x, 1.2, p.z, { vol: .4 }); if (R() < .6) G.speak(p, PASS.out, 1.8); } c.line = null; f.queued = 0; if (away) { f.n = 0; return this.next(f); } p.hold = null; this.leave(f); }
    else if (f.mode === 'gone') { p.fade -= dt * 2; if (p.fade <= 0) { G.people.remove(p); this.drop(f); } }
    else this.walk(f, dt);
  },
  send(f, s, mode) { const c = f.c; f.p.clips = null; if (f.s) f.s.by = null; f.s = mode === 'go' ? s : null; if (f.s) s.by = f; f.goal = s; f.then = mode; f.path = this.way(c, f.p, s); f.i = 0; f.wait = 0; f.mode = f.path ? 'go' : 'look'; if (!f.path) f.t = 4; f.p.moving = undefined; },
  next(f) { const s = this.free(f.c); f.n = (f.n || 0) + 1; if (!s) { f.t = between(4, 9); return; } this.send(f, s, 'go'); },
  leave(f) { this.send(f, { x: f.c.inn[0], z: f.c.inn[1] }, 'out'); if (!f.path) { f.mode = 'gone'; } },
  walk(f, dt) {
    const G = this.G, p = f.p, c = f.c, P = G.player, t = f.path?.[f.i]; if (!t) return this.arrive(f); const dx = t[0] - p.x, dz = t[1] - p.z, r = Math.hypot(dx, dz), last = f.i === f.path.length - 1; if (r < (last ? .12 : .2)) { f.i++; if (f.i >= f.path.length) return this.arrive(f); return; }
    const a = Math.atan2(dx, dz), sn = Math.sin(a), cs = Math.cos(a), way = (x, z, w) => { const ex = x - p.x, ez = z - p.z, q = ex * sn + ez * cs; return q > 0 && q < w + .3 && Math.abs(ex * cs - ez * sn) < .42; }; let stop = P.room === c.R && way(P.x, P.z, .55); if (!stop) for (const q of this.crowd(c)) if (q !== p && !q.seat && way(q.x, q.z, .35)) { stop = true; break; }
    p.yaw += clamp(angDiff(p.yaw, a), -5 * dt, 5 * dt); const full = f.fast ? 2.5 : 1.02 * (p.pace || 1); p.v = damp(p.v, stop ? 0 : Math.min(full, r * 2.5 + .25) * (Math.abs(angDiff(p.yaw, a)) > 1 ? .3 : 1), 7, dt); if (stop) { f.wait += dt; if (f.wait > 1.6) { f.wait = 0; f.held = (f.held || 0) + 1; if (f.then === 'go' && f.held < 2 && !f.fast) this.next(f); else { f.held = 0; f.ghost = 1.6; if (!f.fast && P.room === c.R && p.far < 1.6) G.speak(p, PASS.past, 1.6); } } } if (f.ghost > 0) { f.ghost -= dt; p.v = damp(p.v, full * .7, 9, dt); }
    const step = Math.min(p.v * dt, r), q = c.S.push(p.x + sn * step, p.z + cs * step, .2, c.y + .12); f.stuck = Math.hypot(q[0] - p.x, q[1] - p.z) < step * .3 && !stop ? (f.stuck || 0) + dt : 0; p.x = q[0]; p.z = q[1]; if (f.stuck > 1.2) { f.stuck = 0; const w = this.way(c, p, f.goal); if (w) { f.path = w; f.i = 0; p.x = w[0][0] * .5 + p.x * .5; p.z = w[0][1] * .5 + p.z * .5; } else f.mode = 'gone'; } if (f.ghost > 0) this.aside(c, p, sn, cs, dt); G.people.gait(p);
  },
  // everybody in this shop, wherever you are yourself
  crowd(c) { if (c.crowdT !== this.G.time) { c.crowdT = this.G.time; c.crowd = this.G.people.list.filter(p => p.room === c.R && !p.gone); } return c.crowd; },
  // squeezing past somebody: both step to the side as far as there is room, so that nobody walks through anybody
  aside(c, p, sn, cs, dt) {
    for (const q of this.crowd(c)) { if (q === p || q.seat || Math.abs(q.y - p.y) > 1) continue; const ex = p.x - q.x, ez = p.z - q.z, r = Math.hypot(ex, ez); if (r > .75) continue; const side = ex * cs - ez * sn, sd = side < 0 ? -1 : 1, need = .5 - Math.abs(side); if (need <= 0) continue; const m = Math.min(need, 1.1 * dt); for (const [o, d] of [[p, sd], [q, -sd]]) { if (o === q && !AT_EASE.includes(q.state)) continue; const [x, z] = c.S.push(o.x + cs * d * m, o.z - sn * d * m, .2, c.y + .12); o.x = x; o.z = z; } }
  },
  arrive(f) {
    const G = this.G, p = f.p, c = f.c; p.v = 0; if (f.then === 'out') { if (c.out) { p.room = null; p.fixed = 0; p.x = c.out[0]; p.z = c.out[1]; this.drop(f); p.goto('walk', G.people.lane(p)); G.people.anim(p); return; } if (c.R.isStore && G.doors) { f.mode = 'pass'; G.doors.send(p, c.R.door, false, { cross: () => { p.room = null; p.fixed = 0; }, then: () => this.off(f) }); return; } if (G.player.room === c.R) G.emit('sfx', 'door', p.x, 1.2, p.z, { vol: .5 }); f.mode = 'gone'; return; }
    if (f.then === 'queue') { f.mode = 'queue'; f.t = 7; f.said = 0; this.settle(p, 'wait1'); return; } f.mode = 'look'; f.t = between(4, 12); f.half = f.t * between(.35, .7); f.done = 0; this.settle(p, f.helper ? pick(['look', 'work', 'idle2']) : f.s?.clip || pick(LOOKS)); p.hold = p.hold === 'basket' ? 'basket' : ['phone', 'text'].includes(p.clip) ? 'phone' : null;
  },

  // ---- what you can do ----------------------------------------------------------------------------------
  offer(P, add, G) {
    const c = this.here; if (!c || P.riding || P.mode || this.busy) return; const k = this.keeper(c), n = c.counter;
    const near = []; for (const g of c.goods) { const ex = P.x - g.x, ez = P.z - g.z, u = clamp(ex * g.ax + ez * g.az, -g.w, g.w), v = g.all ? clamp(ex * g.nx + ez * g.nz, -2 * g.all, 0) : 0, x = g.x + g.ax * u + g.nx * v, z = g.z + g.az * u + g.nz * v; const far = Math.hypot(x - P.x, z - P.z); if (far < 1.05) near.push([g, far]), add({ label: 'Look at the ' + (g.what || 'shelves'), at: [x, z], r: 1.05, prio: .25, run: () => this.browse(c, g, near.filter(q => q[0] !== g && q[1] < far + .35).flatMap(q => q[0].ids)) }); }
    if (n && c.Q.label) { if (this.able && k) add({ label: this.owe(c.key) ? 'Settle up with ' + k.name : this.basket.length ? `Pay · ${this.G.price(this.sum)}` : listOf(c.Q.order).length ? 'Order from ' + k.name : c.Q.services?.length ? 'Ask ' + k.name : 'Talk to ' + k.name, at: [n.x, n.z], r: 1.5, prio: .75, run: () => this.serve(c) }); else if (G.save.get('tills', {})[c.key] !== G.clock.day) add({ label: 'Empty the till', at: [n.x, n.z], r: 1.5, prio: .8, run: () => this.till(c) }); }
  },
  tint(c) { return c.col ? c.col.map(v => v / 255) : [.72, .2, .16]; },
  // a list to choose from; long ones come in pages. Gives back the value, or null for "nothing"
  async list(o, title, none = 'Nothing, thanks') { for (let i = 0; ;) { const many = o.length > 8, q = await this.G.choose([...(many ? o.slice(i, i + 7) : o), ...(many ? [{ t: 'More …', value: '__more' }] : []), { t: none, value: null }], { title }); if (q !== '__more') return q ?? null; i = i + 7 >= o.length ? 0 : i + 7; } },
  price(id) { const it = itemOf(id), G = this.G, W = it.ammo && WEAPONS[it.ammo]; return { t: it.n, note: it.one && G.pockets.count(id) ? 'you have one' : this.G.price(it.p), value: id, off: !!(it.one && (G.pockets.count(id) || this.basket.includes(id))) }; },
  // also: what is on the shelf right beside it, for where two are too close together to tell apart
  async browse(c, g, also = []) {
    if (this.busy) return; this.busy = true; const G = this.G, P = G.player, a = Math.atan2(g.x - P.x, g.z - P.z), F = Math.atan2(-g.nx, -g.nz), end = G.hold(dt => { P.yaw += clamp(angDiff(P.yaw, g.all ? a : F), -8 * dt, 8 * dt); P.v = 0; P.gait(dt); });
    try { const id = await G.dialog(() => this.list([...new Set([...g.ids, ...also])].filter(itemOf).map(q => this.price(q)), 'The ' + (g.what || 'shelves'), 'Leave it')); end(); if (id && P.room === c.R) { if (!G.pockets.room(this.basket.length + 1)) return G.toast('You couldn’t carry any more'); P.gesture('grab', { part: 'arm', secs: .9 }); G.emit('sfx', 'blip'); this.basket.push(id); if (G.combat?.W?.model) G.combat.take('fists'); G.pockets.away(); G.wait(.95).then(() => { if (this.basket.length && P.room === c.R && !P.mode) P.take('basket', this.tint(c)); }); G.toast(`${itemOf(id).n} · ${this.G.price(this.sum)} in the basket`); } } finally { end(); this.busy = false; }
  },
  // ---- at the counter ----
  async serve(c) { const G = this.G, k = this.keeper(c); if (!this.busy && k) return G.dialog(() => this.with(c, k), { left: () => { if (!k.gone && ABLE.includes(k.state)) G.speak(k, (c.Q.hi ? c.Q : STAFF[k.role]).bye, 2.2); } }); },
  async with(c, k) {
    const G = this.G, P = G.player; this.busy = 'serve'; const turn = (o, a, q) => { o.yaw += Math.atan2(Math.sin(a - o.yaw), Math.cos(a - o.yaw)) * Math.min(1, q); }, V = this.view = { still: false }, end = G.hold(dt => { if (V.still) return; const a = Math.atan2(k.x - P.x, k.z - P.z); turn(P, a, dt * 7); turn(G.cam, a + Math.PI - .55, dt * 3); if (!k.seat) turn(k, a + Math.PI, dt * 5); P.gait(dt); });
    const lines = c.Q.hi ? c.Q : STAFF[k.role], say = t => G.say(k, t), ok = () => !k.gone && ABLE.includes(k.state) && P.room === c.R; k.near = 1; k.clips = null; if (!k.seat) this.settle(k, 'idle1');
    try {
      const owe = this.owe(c.key); if (owe) { await say(CROSS.owes.map(t => change(t, x => x.replace('${n}', G.price(owe))))); const q = await G.choose([{ t: 'Pay what you owe', note: G.price(owe), value: 1 }, { t: 'Not today', value: 0 }], { title: c.name }); if (q === 1 && G.pay(owe, 'what you owe')) { this.setOwe(c.key, 0); await say(CROSS.settled); } return; }
      if (this.basket.length) { await this.checkout(c, k, lines, say); return; }
      await say(lines.hi); let said = false; for (let i = 0; i < 12 && ok(); i++) { const q = await this.menu(c, k, i); if (q === null || !ok()) break; said = true; if (q === '__talk') { G.player.body.talk = 1; await G.say('You', ASKED.business); G.player.body.talk = 0; await say(G.voices.choose(k, k.mood?.day || lines.bye, DAYS)); } else if (typeof q === 'object') await this.service(c, k, q, say); else await this.order(c, k, q, lines, say); } if (ok()) await say(lines.bye);
    } catch (e) { console.error('shop', e); } finally { end(); this.view = null; this.busy = false; P.moving = ''; P.body.talk = 0; }
  },
  async menu(c, k, i) {
    const by = c.goods.filter(g => g.what === 'things by the till').flatMap(g => g.ids), o = [...new Set([...listOf(c.Q.order), ...by.filter(itemOf)])], sv = (c.Q.services || []).map(s => ({ t: s.n, note: s.run ? '' : s.p ? this.G.price(s.p) : 'free', value: s })), talk = { t: 'How’s business?', value: '__talk' }, title = i ? 'Anything else?' : c.name;
    if (o.length < 9) return this.list([...sv, ...o.map(q => this.price(q)), ...(i ? [] : [talk])], title, i ? 'That’s all' : 'Nothing, thanks');
    const G = { Ammunition: q => itemOf(q).ammo, Firearms: q => itemOf(q).arm && WEAPONS[itemOf(q).arm].type === 'gun', 'Blades and tools': q => itemOf(q).arm && WEAPONS[itemOf(q).arm].type !== 'gun', 'Everything else': q => !itemOf(q).ammo && !itemOf(q).arm }, L = Object.entries(G).map(([t, f]) => [t, o.filter(f)]).filter(q => q[1].length);
    for (; ;) { const q = await this.list([...L.map(([t, l]) => ({ t, note: String(l.length), value: l })), ...sv, ...(i ? [] : [talk])], title, i ? 'That’s all' : 'Nothing, thanks'); if (!Array.isArray(q)) return q; const id = await this.list(q.map(e => this.price(e)), title, 'Back'); if (id) return id; }
  },
  async order(c, k, id, lines, say) {
    const G = this.G, it = itemOf(id); if (!it.now && !G.pockets.room()) return G.toast('Your pockets are full'); if (!G.pay(it.p, low(it.n))) return; if (!k.seat) this.settle(k, 'work'); if (it.eat || it.drink) G.emit('sfx', it.drink && !['bottle', 'can'].includes(it.m) ? 'coffee' : 'tick', k.x, 1.2, k.z); await G.wait(it.now ? .5 : 1.1); if (!k.gone && !k.seat && k.state === 'fixed') this.settle(k, 'idle1');
    G.pockets.add(id); this.got = !it.now && it.m && !G.pockets.hand && (it.eat || it.drink) ? id : null; if (this.got) { G.player.take(it.m, it.t || undefined); G.pockets.hand = id; } else if (!it.now) G.toast(it.n + ' · in your pocket'); G.emit('purchase', { shop: c.name, kind: c.kind, id, price: it.p }); await say(lines.thanks);
  },
  async checkout(c, k, lines, say) {
    const G = this.G, P = G.player; for (; ;) {
      const n = this.basket.length, q = await G.choose([{ t: n > 1 ? `Pay for all ${n} things` : 'Pay for the ' + low(itemOf(this.basket[0]).n), note: this.G.price(this.sum), value: 1 }, ...(n > 1 ? [{ t: 'Put one thing back', value: 3 }] : []), { t: n > 1 ? 'Put it all back' : 'Put it back', value: 2 }, { t: 'Not yet', value: 0 }], { title: c.name });
      if (q === 3) { const id = await this.list([...new Set(this.basket)].map(b => ({ t: itemOf(b).n, note: this.G.price(itemOf(b).p), value: b })), 'Put back', 'Keep them all'); if (id) this.basket.splice(this.basket.indexOf(id), 1); continue; }
      if (q === 2) { this.basket = []; P.take(null); return say(CROSS.back); } if (q !== 1) return; const sum = this.sum; if (!G.pay(sum, 'all that')) continue;
      if (!k.seat) this.settle(k, 'work'); await G.wait(.8); if (!k.gone && !k.seat && k.state === 'fixed') this.settle(k, 'idle1'); const l = this.basket; this.basket = []; P.take(null); for (const id of l) { G.pockets.add(id); G.emit('purchase', { shop: c.name, kind: c.kind, id, price: itemOf(id).p }); } if (!G.save.get('seenPockets')) { G.save.set('seenPockets', 1); G.ui.hint?.('What you buy is in your pockets: key I, or Pockets on your phone.'); } return say(lines.thanks);
    }
  },
  // ---- things done for you: a haircut, a check-up, a day out ----
  later(hours) { const C = this.G.clock; let t = C.hour + hours; if (t >= 24) { t -= 24; C.day++; } C.hour = t; C.update?.(0); this.G.gfx.sky?.step?.(this.G.gfx.r, true); },
  async service(c, k, s, say) {
    const G = this.G, P = G.player, C = G.combat; if (s.run) return this[s.run](c, k, say); if (s.p && !G.pay(s.p, low(s.n))) return; const line = pick(s.lines), done = () => { if (s.heal) C?.heal(s.heal); if (s.wash) C?.blood?.clean?.(P.body); }, ch = s.chair && c.chairs.find(q => !c.seats.some(t => G.people.taken.has(t) && Math.hypot(t.x - q.x, t.z - q.z) < .3));
    if (ch && !k.seat) { const V = this.view, was = [P.x, P.z, P.yaw, P.y], kw = [k.x, k.z, k.yaw], fx = Math.sin(ch.a), fz = Math.cos(ch.a), seat = c.seats.find(t => Math.hypot(t.x - ch.x, t.z - ch.z) < .3); if (seat) G.people.taken.add(seat);
      await G.cut(() => { V.still = true; P.x = ch.x; P.z = ch.z; P.y = c.y + ((seat?.h || .5) - .46); P.yaw = ch.a; P.eyeH = 1.18; P.v = 0; P.body.play('sit1', { fade: .01 }); P.moving = 'x'; k.x = ch.x - fx * .64; k.z = ch.z - fz * .64; k.yaw = ch.a; this.settle(k, 'work'); G.cam.snap?.(ch.a + 2.5); this.later(s.hours / 2); }); if (s.snd) G.emit('sfx', s.snd, P.x, 1.4, P.z); await Promise.all([say(line), G.wait(s.secs + 1)]);
      await G.cut(() => { [P.x, P.z, P.yaw, P.y] = was; P.eyeH = 1.56; P.moving = ''; [k.x, k.z, k.yaw] = kw; this.settle(k, 'idle1'); if (seat) G.people.taken.delete(seat); G.cam.snap?.(P.yaw + Math.PI); V.still = false; this.later(s.hours / 2); done(); });
    } else { await G.cut(async () => { this.later(s.hours); done(); if (s.snd) G.emit('sfx', s.snd); await G.wait(s.secs); }); await say(line); }
    G.emit('service', { shop: c.name, kind: c.kind, what: s.n });
  },
  // a bed in a bunkhouse: you lie down, it gets dark, you wake up rested. With others in the same city the clock belongs to everybody, so only you are better afterwards
  async bed(c, k, say) {
    const G = this.G, P = G.player, C = G.clock, h = C.hour, p = 18, BED = KINDS.hostel.services[0].lines, q = await this.list([{ t: 'A bunk until morning', note: G.price(p), value: 7.5, off: G.money < p }, ...(h > 7.5 && h < 19 ? [{ t: 'Just forty winks', note: G.price(6), value: h + 1, off: G.money < 6 }] : [])], 'A bed', 'Not now'); if (!q) return; if (!G.pay(q === 7.5 ? p : 6, 'the bed')) return; await say(BED.slice(0, 2)); /* the first two when you go to bed, the others when you get up */ const s = c.R?.floors[0]?.spots?.bed;
    await G.cut(async () => { if (s) { P.x = s.x; P.z = s.z; P.yaw = s.a + Math.PI; P.sync?.(); G.cam.snap?.(P.yaw + Math.PI); } if (!G.net) { if (q === 7.5 && q <= C.hour) C.day++; C.hour = q; if (q === 7.5) { C.wet = 0; if (R() < .6) C.set(pick(['clear', 'fair', 'fair', 'cloudy']), true); } C.update(0); G.gfx.sky.step(G.gfx.r, true); } G.combat?.heal(100); G.combat?.blood?.clean?.(P.body); G.save.write?.(); await G.wait(1.4); }, .9);
    P.gesture('stretch'); G.toast(G.net ? 'You slept like a stone' : `${C.days}, ${C.text()}`); G.emit('service', { shop: c.name, kind: c.kind, what: 'bed' }); if (!k.gone && Math.hypot(k.x - P.x, k.z - P.z) < 7) G.speak(k, pick(BED.slice(2)), 3.5);
  },
  async bank(c, k, say) {
    const G = this.G; for (; ;) { const has = G.save.get('bank', 0), m = G.money, q = await this.list([...[50, 200].map(n => round(n, this.G)).filter(n => m >= n).map(n => ({ t: `Pay in ${this.G.price(n)}`, value: n })), ...(m > 0 ? [{ t: 'Pay in all of it', note: this.G.price(m), value: m }] : []), ...[50, 200].map(n => round(n, this.G)).filter(n => has >= n).map(n => ({ t: `Take out ${this.G.price(n)}`, value: -n })), ...(has > 0 ? [{ t: 'Take out all of it', note: this.G.price(has), value: -has }] : [])], `Your account: ${this.G.price(has)}`, 'That’s all'); if (!q) return; G.save.set('bank', has + q); G.money = m - q; G.emit('sfx', 'coin'); await say(q > 0 ? PASS.paidIn : PASS.paidOut); }
  },
  async post(c, k, say) {
    const G = this.G, day = G.clock.day, L = G.save.get('post', []), came = L.find(q => q.day < day), q = await this.list([{ t: 'Send a postcard', note: '$3', value: 1 }, { t: 'Is there anything for me?', value: 2 }], 'Letters', 'Never mind'); if (q === 2) { if (!came) return say(PASS.noPost); G.save.set('post', L.filter(e => e !== came)); await say(PASS.post); return G.say('The card', pick({ mum: ['“Lovely to hear from you. Are you eating? Your father has bought a drill.”', '“Got your card. It’s on the fridge. Wear a scarf.”'], friend: ['“You’re alive! Come and visit. Bring the good biscuits.”', '“I still owe you that forty. This is not that.”'], me: ['It’s from you. It says: “Told you it would arrive.”'] }[came.to])); }
    if (q !== 1) return; const to = await G.choose([{ t: 'To your mum', value: 'mum' }, { t: 'To an old friend', value: 'friend' }, { t: 'To yourself', value: 'me' }], { title: 'Who to?' }); if (!to || !G.pay(3, 'a card and a stamp')) return; L.push({ to, day }); G.save.set('post', L); G.emit('sfx', 'thud'); G.emit('service', { shop: c.name, kind: c.kind, what: 'Send a postcard' }); return say(c.Q.thanks);
  },
  // ---- the other way ----
  async till(c) {
    if (this.busy) return; this.busy = true; const G = this.G, P = G.player, k = this.keeper(c), n = c.counter, end = G.hold(dt => { P.yaw += clamp(angDiff(P.yaw, k ? Math.atan2(k.x - P.x, k.z - P.z) : P.yaw), -7 * dt, 7 * dt); P.gait(dt); }); try { P.gesture('grab', { part: 'arm', secs: 1.3 }); if (k && k.state !== 'out' && !k.gone) G.speak(k, CROSS.till, 2.4, { p: 6, loud: 2 }); await G.wait(1.3); if (P.room !== c.R || G.combat?.dead) return; const t = G.save.get('tills', {}), m = Math.round(between(18, 140) * (c.kind === 'bank' ? 5 : c.kind === 'jeweller' ? 2.5 : 1)); t[c.key] = G.clock.day; G.save.set('tills', t); G.earn(m, 'from the till'); if (k && k.state !== 'out') this.setOwe(c.key, this.owe(c.key) + m); G.emit('till', { shop: c.name, kind: c.kind, n: m }); } finally { end(); this.busy = false; }
  },
  // you have gone out of the door: with a basket nobody was paid for?
  left(c) {
    const G = this.G, l = this.basket, P = G.player; this.basket = []; if (P.hold === 'basket') P.take(null); for (const f of [...this.folk]) if (f.p.gone) this.drop(f); if (!l.length || G.combat?.dead) return; const worth = l.reduce((a, id) => a + itemOf(id).p, 0), saw = this.able; for (const id of l) G.pockets.add(id); if (saw) this.setOwe(c.key, this.owe(c.key) + worth); G.emit('stole', { shop: c.name, kind: c.kind, worth });
    G.toast(l.length > 1 ? `You walked out with ${l.length} things` : `You walked out with the ${low(itemOf(l[0]).n)}`); if (saw) this.shout(c);
  },
  // the owner comes out onto the step
  async shout(c) {
    const G = this.G, P = G.player; if (!c.R.isStore) { const k = this.keeper(c); if (k) G.speak(k, CROSS.thief, 3, { p: 5, loud: 3 }); return; } const d = c.R.door, X = G.doors, [x, z] = X.at(d.front, .3, -1), w = c.R.keeper, k = this.keeper(c); if (k) G.people.remove(k); const p = c.outside = await G.people.make(notYou(w.av, G.player.av, Math.floor(Math.abs(c.R.seed || 0))), { x, z, y: c.y, yaw: Math.atan2(d.n[0], d.n[1]), state: 'fixed', fixed: 1, room: c.R, clip: 'angry', name: w.name, fade: 1, glance: 6 }); if (!p) return; let fine = true; (async () => { while (!p.gone) { fine = p.state !== 'out'; await G.wait(.5); } if (c.outside !== p) return; c.outside = null; if (fine && G.windows?.of(c.R) && !this.keeper(c)) this.owner(c); })(); X.send(p, d, false, { cross: () => { p.room = null; }, then: () => { p.goto('fixed'); G.people.anim(p); } }); while (!p.gone && p.state === 'pass') await G.wait(.1); await G.wait(.2); if (!p.gone) G.speak(p, CROSS.thief, 3, { p: 5, loud: 3 }); for (let t = 0; t < 5 && !p.gone && p.state === 'fixed'; t += .5) { await G.wait(.5); p.yaw += clamp(angDiff(p.yaw, Math.atan2(P.x - p.x, P.z - p.z)), -.6, .6); } if (p.gone) return; p.fixed = 0; if (p.state === 'fixed') { X.send(p, d, true, { fade: 1, then: () => G.people.remove(p) }); }
  },
};
