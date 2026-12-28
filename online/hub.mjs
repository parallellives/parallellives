// The city everybody shares. It does not play the game itself: each person and each car in the streets is run by one player's browser (its owner),
// and this passes on where they are to everybody close enough to see them. When an owner leaves, whoever is nearest takes over.
// performance.now(), not Date.now(): the clock of the computer may be put right by seconds at any time (under WSL it often is)
export const MAX = 10, TICK = 66;
const HOME = 'miami', town = v => typeof v === 'string' && /^[a-z]{2,16}$/.test(v) ? v : HOME;
const NEAR = { p: 115, c: 230, u: 260 }, KEEP = 25, EVENT = 170; // metres; p people, c cars, u players
const WEATHER = { clear: ['fair', 'fair', 'clear', 'cloudy'], fair: ['clear', 'cloudy', 'fair', 'drizzle'], cloudy: ['rain', 'fair', 'drizzle', 'fair', 'fog'], rain: ['drizzle', 'cloudy'], drizzle: ['cloudy', 'rain', 'fair'], fog: ['fair', 'cloudy'] };
const num = v => typeof v === 'number' && Number.isFinite(v), small = (o, n) => { try { return JSON.stringify(o).length <= n; } catch { return false; } }, far = (a, b) => (a[2] || HOME) === (b[2] || HOME) ? Math.hypot(a[0] - b[0], a[1] - b[1]) : Infinity; // a, b: [x, z, which city]
export class Hub {
  constructor({ day = 24, log = () => { } } = {}) { this.players = new Map(); this.ents = new Map(); this.towns = new Map(); this.t0 = performance.now(); this.day = day; this.sky = 'fair'; this.skyT = performance.now() + 4e5; this.log = log; this.host = 0; this.n = 0; }
  // the cars that stand about in a city: which of its own are gone, and which were left there
  cars(place) { let c = this.towns.get(place); if (!c) this.towns.set(place, c = { gone: new Set(), left: new Map() }); return c; }
  get now() { return performance.now() - this.t0; }
  hour() { const h = 9.4 + this.now / 60000 * 24 / this.day; return { hour: h % 24, day: Math.floor(h / 24), rate: 24 / (this.day * 60), kind: this.sky }; }
  get full() { return this.players.size >= MAX; }
  who(p) { return { pid: p.pid, name: p.user.name, look: p.user.look }; }
  // a player looks different from now on (p.user.look)
  dress(p) { const e = this.ents.get(p.body); if (e) e.b.u = this.who(p); this.all({ t: 'dress', pid: p.pid, look: p.user.look }, p); }
  // a player has shown their key; send(o) passes something on to their browser
  enter(user, send) { let pid = 1; while (this.players.has(pid)) pid++; const p = { pid, user, send, at: null, known: new Set(), sent: new Map(), away: false }; this.players.set(pid, p); return p; }
  hello(p) { return { pid: p.pid, base: (++this.n) * 1e5, now: this.now, sky: this.hour(), players: [...this.players.values()].filter(q => q !== p && q.at).map(q => this.who(q)) }; }
  // they are in the city now
  go(p, at) { p.at = at; this.log(`${p.user.name} entered the city`); this.all({ t: 'join', p: this.who(p) }, p); this.stands(p); for (const q of this.players.values()) if (q !== p && q.at) p.send({ t: 'here', p: this.who(q) }); this.pickHost(); this.onenter?.(p); }
  stands(p) { const c = this.cars(p.at[2]); p.send({ t: 'pk', all: 1, in: p.at[2], add: [...c.left], del: [...c.gone] }); }
  // to another city: whoever they looked after stays behind, with somebody who is there or not at all
  move(p, at) { if (!p.at) { p.at = at; return; } for (const e of [...this.ents.values()]) if (e.owner === p.pid && e.k !== 'u') { if (e.b.pl || e.b.tied) this.drop(e); else this.pass(e, 0, p); if (this.ents.get(e.id)?.owner === p.pid) this.drop(e); } p.at = at; const b = this.ents.get(p.body); if (b) b.at = at; const d = [...p.known].filter(id => id !== p.body); for (const id of d) { p.known.delete(id); p.sent.delete(id); } if (d.length) p.send({ t: 'w', T: this.now, b: [], s: [], d }); /* they are told afresh about everybody, also about those who came along */ this.stands(p); this.pickHost(); this.where(); }
  // where everybody is, for the maps
  where() { this.mapAt = this.now; this.all({ t: 'map', l: [...this.players.values()].filter(q => q.at).map(q => [q.pid, Math.round(q.at[0]), Math.round(q.at[1]), q.at[2]]) }); }
  leave(p) { if (this.players.get(p.pid) !== p) return; this.players.delete(p.pid); for (const e of [...this.ents.values()]) if (e.owner === p.pid) this.pass(e); if (p.at) this.all({ t: 'left', pid: p.pid, name: p.user.name }); this.pickHost(); if (!this.players.size) { this.ents.clear(); this.towns.clear(); } this.onleave?.(p); }
  pickHost() { const q = [...this.players.values()].find(p => p.at && !p.away && p.at[2] === HOME); /* the trams run in the first city */ const h = q?.pid || 0; if (h !== this.host) { this.host = h; this.all({ t: 'host', pid: h }); } else if (q) q.send({ t: 'host', pid: h }); }
  all(o, but, place) { for (const q of this.players.values()) if (q !== but && q.at && (!place || q.at[2] === place)) q.send(o); }
  // somebody else takes this person or car over, or it goes
  pass(e, to, still) { // still: the owner until now is still here, only not looking after anything
    let best = to ? this.players.get(to) : null; if (!best && e.k !== 'u') { let bd = e.k === 'c' ? 200 : 100; for (const q of this.players.values()) { if (!q.at || q.away || q.pid === e.owner) continue; const d = far(q.at, e.at); if (d < bd) { bd = d; best = q; } } }
    if (!best || !best.at) { if (!still) this.drop(e); return; } e.owner = best.pid; if (still) { still.known.add(e.id); still.send({ t: 'lost', id: e.id, to: best.pid }); } best.send({ t: 'yours', id: e.id, b: e.b, s: e.s }); best.known.add(e.id);
  }
  drop(e) { this.ents.delete(e.id); }
  // ---- what players send -------------------------------------------------------------------------------
  take(p, m) {
    if (m.t === 's') { p.heard = this.now; if (p.away) this.away(p, false); }
    switch (m.t) {
      case 'go': if (!p.at) this.go(p, [+m.x || 0, +m.z || 0, town(m.pl)]); break;
      case 'place': if (num(m.x) && num(m.z)) this.move(p, [m.x, m.z, town(m.pl)]); break;
      case 's': this.states(p, m); break;
      case 'own': { const e = this.ents.get(m.id); if (!e || e.k === 'u' || e.owner === p.pid || e.b.tied || e.b.pl && this.players.has(e.owner)) break; const old = this.players.get(e.owner); e.owner = p.pid; p.known.add(e.id); old?.known.add(e.id); old?.send({ t: 'lost', id: e.id, to: p.pid }); break; }
      case 'give': { const e = this.ents.get(m.id); if (e && e.k !== 'u' && e.owner === p.pid) { p.known.add(e.id); this.pass(e, num(m.to) && m.to !== p.pid ? m.to : 0); } break; }
      case 'e': this.event(p, m); break;
      case 'pk': this.parked(p, m); break;
      case 'tr': if (p.pid === this.host && Array.isArray(m.l) && small(m.l, 600)) this.all({ t: 'tr', now: this.now, l: m.l }, p, HOME); break;
      case 'ping': p.send({ t: 'pong', c: m.c, now: this.now }); break;
    }
  }
  // nothing has come from a player for a while (their browser has put the page to sleep): others look after the people and cars around them until they are back
  away(p, on) { p.away = on; if (on) for (const e of [...this.ents.values()]) if (e.owner === p.pid && e.k !== 'u' && !e.b.pl && !e.b.tied) this.pass(e, 0, p); this.pickHost(); }
  states(p, m) {
    if (!p.at) return; const now = this.now, base = p.base; if (Array.isArray(m.n)) for (const q of m.n.slice(0, 200)) { if (!Array.isArray(q) || !num(q[0]) || !q[1] || !'pcu'.includes(q[1].k) || !small(q[1], 400)) continue; const [id, b] = q; if (this.ents.has(id) || Math.floor(id / 1e5) !== Math.floor(p.base / 1e5)) continue; if (b.k === 'u' && p.body && p.body !== id) continue; if (b.k === 'u') { p.body = id; b.u = this.who(p); } this.ents.set(id, { id, owner: p.pid, k: b.k, b, s: null, at: p.at, n: 0, now }); }
    if (Array.isArray(m.s)) for (const s of m.s.slice(0, 300)) { if (!Array.isArray(s) || !num(s[0]) || !num(s[1]) || !num(s[3])) continue; const e = this.ents.get(s[0]); if (!e || e.owner !== p.pid) continue; e.s = s; e.n++; e.now = now; e.at = [s[1] / 100, s[3] / 100, p.at[2]]; if (e.k === 'u') p.at = e.at; }
    if (Array.isArray(m.d)) for (const id of m.d) { const e = this.ents.get(id); if (e && e.owner === p.pid) { this.drop(e); if (p.body === id) p.body = 0; } }
  }
  event(p, m) { if (!p.at || typeof m.e !== 'string' || !small(m, 4000)) return; const o = { t: 'e', e: m.e, from: p.pid, d: m.d }; if (m.to) { this.players.get(m.to)?.send(o); return; } const at = Array.isArray(m.at) && num(m.at[0]) && num(m.at[1]) ? [m.at[0], m.at[1], p.at[2]] : null; for (const q of this.players.values()) if (q !== p && q.at && (!at || far(q.at, at) < EVENT)) q.send(o); }
  // cars that were driven off, left somewhere else or blown up: the same for everybody, also for those who come later
  parked(p, m) { if (!p.at || town(m.in) !== p.at[2]) return; const { left, gone } = this.cars(p.at[2]), add = [], del = []; for (const a of Array.isArray(m.add) ? m.add.slice(0, 50) : []) if (Array.isArray(a) && num(a[0]) && a[1] && num(a[1].x) && num(a[1].z) && small(a[1], 500)) { left.set(a[0], a[1]); add.push(a); } for (const id of Array.isArray(m.del) ? m.del.slice(0, 50) : []) if (num(id)) { left.delete(id); if (id < 1e5) gone.add(id); del.push(id); } const old = []; while (left.size > 90) { const id = left.keys().next().value; left.delete(id); old.push(id); } const pl = p.at[2]; if (old.length) this.all({ t: 'pk', in: pl, add: [], del: old }, null, pl); if (add.length || del.length) this.all({ t: 'pk', in: pl, add, del }, p, pl); }
  // ---- what players are told, 15 times a second --------------------------------------------------------
  tick() {
    const now = this.now; if (performance.now() > this.skyT) { this.skyT = performance.now() + 3e5 + Math.random() * 42e4; const n = WEATHER[this.sky]; this.sky = n[Math.floor(Math.random() * n.length)]; this.skyNew = 1; } if (this.skyNew || now - (this.skyAt || 0) > 5000) { this.skyNew = 0; this.skyAt = now; this.all({ t: 'sky', now, ...this.hour() }); } if (now - (this.mapAt || 0) > 1000 && this.players.size > 1) this.where();
    for (const p of this.players.values()) {
      if (p.at && !p.away && now - (p.heard ?? now) > 6500) this.away(p, true); if (!p.at || p.away) continue; const b = [], by = new Map(), d = []; for (const e of this.ents.values()) { if (e.owner === p.pid || !e.s) continue; const l = far(p.at, e.at), had = p.known.has(e.id); if (l > NEAR[e.k] + (had ? KEEP : 0)) continue; if (!had) { p.known.add(e.id); b.push([e.id, e.owner, e.b]); p.sent.delete(e.id); } if (p.sent.get(e.id) === e.n + ':' + e.owner) continue; p.sent.set(e.id, e.n + ':' + e.owner); const k = e.owner + ':' + e.now; (by.get(k) || by.set(k, [e.owner, now - e.now, []]).get(k))[2].push(e.s); }
      for (const id of p.known) { const e = this.ents.get(id); if (e && (e.owner === p.pid || far(p.at, e.at) <= NEAR[e.k] + KEEP)) continue; p.known.delete(id); p.sent.delete(id); d.push(id); } if (b.length || by.size || d.length) p.send({ t: 'w', T: now, b, s: [...by.values()], d });
    }
  }
}
