// Missions. The game ships with none switched on; see docs/EXTENDING.md to add yours.
// A mission is { id, title, start: { at, who, line }, after: [ids], async run(m, game) { ... } }. Inside run, m has the helpers below.
export class Missions {
  constructor(game) { this.game = game; this.all = {}; this.cur = null; this.on = false; }
  add(M) { this.all[M.id] = M; } get done() { return this.game.save.get('missions', {}); }
  open(M) { return !this.done[M.id] && (M.after || []).every(k => this.done[k]) && (!M.when || M.when(this.game)); }
  enable(on = true) { this.on = on; this.game.emit('missions', on); }
  at(s) { return typeof s === 'string' ? this.game.spot(s) : Array.isArray(s) ? { x: s[0], z: s[1] } : s; }
  update() { const G = this.game; if (!this.on || this.cur) { for (const k in this.pins || {}) this.pins[k].remove(); this.pins = {}; return; } this.pins ??= {}; for (const k in this.all) { const M = this.all[k], o = this.open(M); if (o && !this.pins[k]) { const p = this.at(M.start.at); this.pins[k] = G.marker({ x: p.x, z: p.z, label: M.title, icon: 'star', arrow: true }); } else if (!o && this.pins[k]) { this.pins[k].remove(); delete this.pins[k]; } } }
  offer(P, add) { if (!this.on || this.cur) return; for (const k in this.pins || {}) { const m = this.pins[k]; if (!P.room) add({ label: 'Start: ' + this.all[k].title, at: [m.x, m.z], r: 2.4, prio: 1, run: () => this.start(k) }); } }
  async start(id) {
    const G = this.game, M = this.all[id]; if (!M || this.cur) return; const run = this.cur = { id, M, dead: false, clean: [] }, dead = new Promise((_, no) => run.fail = why => { if (!run.dead) { run.dead = true; no(new Fail(why)); } }); dead.catch(() => { }); const or = p => Promise.race([p, dead]), at = s => this.at(s); G.emit('mission', 'start', M); G.big(M.title, M.blurb || '', 'go');
    const m = {
      game: G, player: G.player, fail: why => { run.fail(why); return or(new Promise(() => { })); },
      say: (who, text, s) => or(G.say(who, text, s)), choose: (o, q = {}) => or(G.choose(o, { must: true, ...q })), wait: s => or(G.wait(s)), until: (f, txt) => { if (txt) m.objective(txt); return or(G.until(f)); }, objective: t => G.ui?.objective(t),
      // walk, drive or ride there. o: { r, text, car: must arrive in a car }
      goTo: async (s, o = {}) => { const p = at(s), r = o.r || 4; m.objective(o.text || 'Go to ' + (p.label || 'the marker')); G.route.set(p.x, p.z, p.label, true); const pin = G.marker({ x: p.x, z: p.z, icon: 'pin', arrow: true }); run.clean.push(() => pin.remove()); await or(G.until(() => Math.hypot(G.player.x - p.x, G.player.z - p.z) < (G.player.car ? Math.max(r, 9) : r) && (!o.car || G.player.car) && (!o.foot || !G.player.car))); pin.remove(); G.route.clear(); },
      // be somewhere in a building: m.enter('home') waits until the player is inside
      enter: async (kind, text) => { const p = at(kind); m.objective(text || 'Go into ' + p.label); G.route.set(p.x, p.z, p.label, true); await or(G.until(() => G.roomKind === kind)); G.route.clear(); },
      // put a person in the world for this mission. o: { at, a, av, clip, name }
      person: async (o) => { const p = at(o.at), q = await G.people.make(o.av || G.people.avatar(), { x: p.x + (o.dx || 0), z: p.z + (o.dz || 0), y: p.y ?? G.groundAt(p.x, p.z), yaw: o.a ?? p.a ?? 0, state: 'fixed', fixed: 1, keep: 1, clip: o.clip || 'idle1', name: o.name || 'Somebody', mission: 1, room: p.room }); run.clean.push(() => { if (!q.gone) { q.keep = 0; q.fixed = 0; q.mission = 0; if (o.stay) G.people.remove(q); else { q.goto('walk', G.people.lane(q)); q.moving = undefined; } } }); return q; },
      talkTo: async (p, text) => { m.objective(text || 'Talk to ' + p.name); const pin = G.marker({ get x() { return p.x; }, get z() { return p.z; }, get y() { return p.y; }, icon: 'pin', arrow: true }); run.clean.push(() => pin.remove()); await or(new Promise(ok => { const off = G.actions.offer((P, add) => add({ label: 'Talk to ' + p.name, at: [p.x, p.z], r: 2.2, prio: 1, run: () => { off(); ok(); } })); run.clean.push(off); })); pin.remove(); },
      // a thing to collect. item: a name from src/life/held.js
      pickUp: async (s, item, text) => { const p = at(s); m.objective(text || 'Pick it up'); const pin = G.marker({ x: p.x, z: p.z, arrow: true, icon: 'pin' }), sys = { update: () => G.held.place(item, p.x, (p.y ?? G.groundAt(p.x, p.z)) + .3, p.z, G.time) }; G.systems.push(sys); const end = () => { pin.remove(); const i = G.systems.indexOf(sys); if (i >= 0) G.systems.splice(i, 1); }; run.clean.push(end); await or(G.until(() => !G.player.car && Math.hypot(G.player.x - p.x, G.player.z - p.z) < 1.4)); end(); G.player.take(item); G.emit('sfx', 'ui'); },
      // a countdown; fails the mission when it runs out. returns a function that stops it
      timer: (secs, why = 'Out of time') => { const t0 = G.time + secs; let on = true; const sys = { update: () => { if (!on) return; const l = t0 - G.time; G.ui?.timer(l); if (l <= 0) { stop(); run.fail(why); } } }, stop = () => { on = false; G.ui?.timer(null); const i = G.systems.indexOf(sys); if (i >= 0) G.systems.splice(i, 1); }; G.systems.push(sys); run.clean.push(stop); return stop; },
      reward: (n, what) => G.earn(n, what),
    };
    let ok = false; try { await M.run(m, G); ok = true; } catch (e) { if (!(e instanceof Fail)) { console.error('mission', id, e); } run.why = e.message; }
    for (const f of run.clean.reverse()) { try { f(); } catch { } } G.route.clear(); G.ui?.objective(null); this.cur = null; if (ok) { this.done[id] = 1; G.save.set('missions', { ...this.done, [id]: 1 }); G.save.write(); G.big('Done', M.title, 'good'); } else G.big('Not this time', run.why || '', 'bad'); G.emit('mission', ok ? 'done' : 'failed', M); return ok;
  }
}
class Fail extends Error { }
