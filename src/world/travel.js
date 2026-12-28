// Going to another place while the game runs. G.travel.go('seoul', { x, z, yaw }) puts the first city away and builds the other one around you;
// G.travel.go('miami') brings it back as you left it. Who takes you there (plane, ship, boat) and what you see on the way: src/play/flight.js and the boats.
import { setPlace } from './plan.js';
import { Live } from './live.js';
import { loadFonts } from './signs.js';
import { plates } from './plates.js';
import { side } from '../life/side.js';
import { loadCrowd } from '../engine/mats.js';
import { PEOPLE } from '../../content/people.js';
import { PLACES, HOME } from '../../content/places/index.js';
const meshesOf = (o, out = new Set(), depth = 0) => { if (!o || typeof o !== 'object' || depth > 5) return out; if (o.isMesh) return out.add(o); if (o.isObject3D || ArrayBuffer.isView(o) || o.isBufferGeometry || o.isMaterial) return out; if (o instanceof Map || Array.isArray(o)) { for (const v of o.values()) meshesOf(v, out, depth + 1); return out; } for (const k in o) if (!['G', 'game', 'g', 'bk', 'gfx', 'people'].includes(k)) meshesOf(o[k], out, depth + 1); return out; };
export class Travel {
  constructor(game) { this.game = game; this.id = HOME; this.live = null; this.data = {}; this.busy = false; this.shift = 0; }
  get away() { return this.id !== HOME; }
  get at() { return this.data[this.id] || PLACES[this.id]; } // the current place's data; for the first city just its name and hours
  name(id = this.id) { return PLACES[id].name; }
  // everything about a place, loaded the first time it is needed
  async info(id) { return this.data[id] ??= PLACES[id].load ? { ...PLACES[id], ...(await PLACES[id].load()).default, ...(PLACES[id].lines ? { lines: await PLACES[id].lines() } : {}), id } : PLACES[id]; }
  // change place. o: x, z, yaw (else where the place's data says), prog(0..1). Whoever calls this makes sure that nobody sees the city vanish
  async go(id, o = {}) {
    const G = this.game, P = G.player; if (this.busy || id === this.id) return false; this.busy = true; this.focus = o.hold ? { x: o.x, z: o.z } : null; /* you are still in the air: build the airport, not what is below you */ const was = this.id;
    try {
      const D = await this.info(id), old = this.live?.data?.people || []; let next = null; if (id !== HOME) { await loadFonts(D.lang || []); next = new Live(G, D); await next.open(); const rush = G.gfx.ready; if (!o.hold) rush?.rush(20); /* nobody is looking at a smooth picture now, except on board */ const folk = (D.people || []).filter(([k]) => !PEOPLE[k].res).map(([k]) => G.bodies.load(k).catch(e => console.warn('people', k, e))); if (!o.hold) await Promise.all([...folk.slice(0, 8), G.residents.arrive(id)]); /* enough to begin with, the others follow; on board all of them do while you come down */ if (!o.hold && rush) rush.till = 0; }
      G.net?.leaving(); this.clear(); if (this.live) { this.live.leave(); this.live = null; } if (was === HOME) this.keep(); this.id = id; G.voices?.move(D); plates(G.traffic, D); side(G.traffic, !!D.left); loadCrowd(D.crowd || 'assets/people/crowd.webp'); if (next) this.enter(next); else this.back(); if (!o.keepHour) { this.shiftTo(D.hours || 0); G.clock.update(0); G.clock.apply(); G.gfx.sky.step(G.gfx.r, true); }
      const [x, z, yaw] = o.x !== undefined ? [o.x, o.z, o.yaw ?? 0] : D.arrive || this.homeAt || [0, 0, 0]; if (!o.still) P.place(x, z, yaw, undefined, null); this.spot = [x, z, yaw]; if (next) await next.arrive(x, z, o.prog); else o.prog?.(1); G.where = null; G.net?.arrived(id); G.emit('place', id, was); G.bodies.drop(old.map(q => q[0])); if (!o.hold) this.fill(); return true;
    } finally { this.busy = false; }
  }
  // how many hours the clocks here are ahead of the first city's
  shiftTo(h) { const C = this.game.clock, d = h - this.shift; this.shift = h; C.hour = ((C.hour + d) % 24 + 24) % 24; }
  // nobody and nothing on wheels comes along (the players do, and whoever travels with you is made again on the other side)
  clear() { const G = this.game, T = G.traffic, P = G.people; G.route?.clear(); G.company?.g && G.company.part(); for (const w of [...(G.windows?.list || [])]) G.windows.close(w); for (const p of [...P.list]) if (!p.aboard) P.remove(p); P.taken.clear(); if (G.inside) G.inside.people = {}; for (const c of [...T.list, ...(G.driving?.loose || [])]) if (c.driver) { G.bodies.free(c.driver); c.driver = null; } T.list.length = 0; if (G.driving?.loose) G.driving.loose.length = 0; for (const s of [...(G.doors?.list || [])]) G.doors.close(s); G.combat?.fx?.clear?.(); }
  // put the first city away
  keep() {
    const G = this.game, T = G.traffic, W = G.world; this.home = { rooms: W.rooms, solids: W.solids, city: W.city, nav: G.people.nav, lanes: T.lanes, byId: T.byId, sigItems: T.sigItems, parked: T.parked, trams: T.trams, stops: T.stops, gates: T.gates, spots: G.spots, places: G.places, edge: G.edge }; W.away(true); this.hidden = []; for (const k in G.activities) if (G.activities[k].home) for (const m of meshesOf(G.activities[k])) if (m.visible || G.gfx.casters.includes(m)) this.hidden.push([m, m.visible, G.gfx.casters.includes(m)]); for (const [m, , c] of this.hidden) { m.visible = false; if (c) G.gfx.uncast(m); }
  }
  enter(L) { const G = this.game, T = G.traffic, W = G.world, D = L.data; this.live = L; setPlace(L); W.solids = L.solids; W.city = L.city; W.rooms = L.rooms; G.people.nav = L.nav; T.lanes = L.roads.lanes; T.byId = L.roads.byId || new Map(); T.sigItems = []; T.lq = null; T.parked = L.parked; T.trams = []; T.stops = []; T.gates = []; T.wide = D.traffic || 1.5; T.honks = D.honk || 0; T.left = !!D.left; T.mix = D.cars || null; T.tones = D.tones || null; T.pick = (x, z) => L.pick(x, z); G.edge = L.edge; G.spots = {}; G.places = []; for (const s of D.spots || []) { const q = G.spots[s.name] = { a: 0, col: '#33565f', ...s }; if (s.pin) G.places.push(q); } L.airports.forEach((A, i) => this.game.airportSpots(A, i)); }
  back() { const G = this.game, T = G.traffic, W = G.world, h = this.home; setPlace(null); W.solids = h.solids; W.city = h.city; W.rooms = h.rooms; G.people.nav = h.nav; for (const k of ['lanes', 'byId', 'sigItems', 'parked', 'trams', 'stops', 'gates']) T[k] = h[k]; T.wide = 0; T.honks = 0; T.left = false; T.mix = T.tones = null; T.pick = null; T.lq = null; G.spots = h.spots; G.places = h.places; G.edge = h.edge; W.away(false); for (const [m, v, c] of this.hidden) { m.visible = v; if (c) G.gfx.casters.push(m); } this.hidden = []; }
  // people and cars for the streets around you, all at once, before you look
  fill() { const G = this.game; if (this.hold) return; for (let i = 0; i < G.traffic.target; i++) G.traffic.spawn(true); const n = Math.min(G.people.target, 60); for (let i = 0; i < n; i++) G.people.spawn(true); }
  // after a jump within a city: whoever is still where you were goes, others come where you are now
  // a piece of pavement about r metres from here, for whoever has to turn up somewhere: { x, z, a }
  near(r = 100) { const G = this.game, P = G.player, A = this.at?.arrive, N = G.people.nav; let best = null, bd = 1e9; for (const e of N?.edges || []) { if (!e.a || !e.b) continue; const x = (e.a.x + e.b.x) / 2, z = (e.a.z + e.b.z) / 2, d = Math.abs(Math.hypot(x - P.x, z - P.z) - r); if (d < bd) { bd = d; best = { x, z, a: Math.atan2(e.b.x - e.a.x, e.b.z - e.a.z) }; } } if (best && bd < 200) return best; return A ? { x: A[0], z: A[1], a: A[2] || 0 } : { x: P.x, z: P.z, a: P.yaw }; }
  sweep() { const G = this.game, P = G.player, T = G.traffic; for (const p of [...G.people.list]) if (!p.net && !p.fixed && !p.keep && Math.hypot(p.x - P.x, p.z - P.z) > 160) G.people.remove(p); for (const c of [...T.list]) if (!c.net && Math.hypot(c.x - P.x, c.z - P.z) > 320) { if (c.driver) { G.bodies.free(c.driver); c.driver = null; } T.list.splice(T.list.indexOf(c), 1); } this.fill(); }
  // the plane stands at the gate: people and cars again
  landed() { this.focus = null; this.fill(); }
  update(dt) { this.live?.update(dt); }
  late() { this.live?.late(this.game.cam.cam); }
}
