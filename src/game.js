// The game object: everything hangs off it. Activities, rooms and missions only ever talk to this.
import * as THREE from 'three';
import { Gfx, U, TIERS } from './engine/gfx.js';
import { World } from './world/world.js';
import { Clock } from './world/sky.js';
import { Bodies } from './life/bodies.js';
import { Held } from './life/held.js';
import { People } from './life/people.js';
import { Residents } from './life/residents.js';
import { Traffic } from './life/traffic.js';
import { Input } from './play/input.js';
import { Camera } from './play/camera.js';
import { Player } from './play/player.js';
import { Interiors } from './world/interiors.js';
import { Bus } from './core/bus.js';
import { install } from './core/api.js';
import { Save } from './core/save.js';
import { Route } from './core/route.js';
import { Missions } from './core/missions.js';
import { Actions } from './play/actions.js';
import { Driving } from './play/driving.js';
import { Water } from './play/water.js';
import { Boats } from './play/boats.js';
import { Ferry } from './play/ferry.js';
import { Lane } from './play/lane.js';
import { Company } from './play/company.js';
import { Combat } from './play/combat.js';
import { Inside } from './world/inside.js';
import { Windows } from './world/windows.js';
import { Doors } from './world/doors.js';
import { PLACES, HOME } from '../content/places/index.js';
import { Hop } from './play/hop.js';
import { Flight } from './play/flight.js';
import { Travel } from './world/travel.js';
import { Metro } from './play/metro.js';
import { Shuttle } from './life/shuttle.js';
import { Night } from './life/night.js';
import { Talk } from './life/talk.js';
import { UI } from './ui/ui.js';
import { Phone, Photo } from './ui/phone.js';
import { Menu } from './ui/menu.js';
import { Sound } from './sound.js';
import { Rain } from './world/rain.js';
import { Lawn } from './world/lawn.js';
import { ACTIVITIES } from '../content/activities/index.js';
import { MISSIONS } from '../content/missions/index.js';
import { LANES, NODES } from './world/plan.js';
import { groundY, place, blockAt, streetAt, onPier, ISLE, BEACH, WATER_Y, EDGE, ROOMS } from './world/plan.js';
import { LETTERING } from '../content/shops.js';
import { PEOPLE } from '../content/people.js';
import { own, known } from './life/own.js';
import { pack } from './core/look.js';
export class Game {
  // the airport's door, where taxis let you out, and the rank where they wait
  airportSpots(A, i = 0) { i ||= ''; /* further airports get a number */ const p = A.k.P(-15, -3), q = A.k.P(-15, -7), r = A.k.P(-30, -7.6), a = A.yaw + Math.PI; const s = this.addSpot('airport' + i, p[0], p[1], a, { label: A.site.name[0], icon: 'plane', col: '#17324a', pin: 1, drop: [q[0], q[1], a] }); this.addSpot('taxis' + i, r[0], r[1], a, { label: 'Taxis', rank: 1 }); if (this.places && !this.places.includes(s)) this.places.push(s); }
  constructor(canvas, o = {}) { this.canvas = canvas; this.bus = new Bus(); this.time = 0; this.paused = false; this.frozen = false; this.slow = 1; this.THREE = THREE; this.U = U; this.edge = { x0: ISLE.x0, x1: ISLE.x1, z0: ISLE.z0, z1: BEACH.z1 - 14 }; this.systems = []; this.fadeV = 1; this.log = []; this.timers = []; this.markers = []; this.spots = {}; this.activities = {}; this.modal = null; this.save = o.save || new Save(); this.settings = { tier: undefined, master: .8, music: .7, sens: 1, invert: false, dayMin: 24, missions: false, ammo: 'normal', blood: true, ...this.save.get('settings', {}) }; this.menu = new Menu(this); }
  on(...a) { return this.bus.on(...a); } emit(...a) { this.bus.emit(...a); }
  groundAt(x, z, y) { const g = (y > -.5 ? this.flight?.deck(x, z, y) : undefined) ?? groundY(x, z, y); return this.boats ? this.boats.floor(x, z, y, g) : g; }
  async load(prog = () => { }) {
    this.fill(); /* the wallet */
    const t0 = performance.now(), mark = n => this.log.push([n, Math.round(performance.now() - t0)]); await Promise.all([...LETTERING, '700 1px Figtree', '500 1px Figtree'].map(f => document.fonts.load(f.replace('1px', '40px')).catch(() => 0)));
    const gfx = this.gfx = new Gfx(this.canvas); gfx.setTier(this.settings.tier ??= this.guessTier()); this.input = new Input(this.canvas); this.world = new World(gfx); this.clock = new Clock(gfx); await this.world.build(prog); mark('built');
    this.clock.apply(); gfx.sky.step(gfx.r, true); this.clock.apply(); this.cam = new Camera(this); this.bodies = new Bodies(gfx); this.held = this.bodies.held = new Held(gfx); this.player = new Player(this); this.player.bag = this.save.get('bag');
    prog('Waking everybody up', .76); const furnish = this.world.furnish(f => prog('Planting the trees', .84 + f * .1)); await this.bodies.init(); mark('clips'); this.traffic = new Traffic(this); this.residents = new Residents(this); this.people = new People(this); this.interiors = new Interiors(this); if (!this.save.get('cast2')) { this.save.set('cast2', 1); this.save.set('av', 'm11'); this.save.set('tint', null); } const sv = this.save.get('av'), first = known(sv) || (/^(\w+\/)?f\d/.test(sv) ? 'f01' : 'm11'); /* what they wore may be gone */ const ids = Object.keys(PEOPLE).filter(k => k !== first && !PEOPLE[k].base).sort(() => Math.random() - .5), n = gfx.tier === 0 ? 9 : 14; await Promise.all([first, ...ids.slice(0, n)].map(k => this.bodies.load(k))); mark('people'); this.rest = ids.slice(n, gfx.tier === 0 ? 16 : 99);
    await Promise.all([furnish, this.traffic.load().then(() => this.traffic.signals())]); mark('furnished'); prog('Opening up', .97); await this.player.wear(first, this.save.get('tint')); this.wire(); mark('ready');
  }
  // everything that sits on top of the living city
  wire() {
    this.places = []; const C = this.world.city, P = (k, s) => ({ cafe: ['cafe', '#8a5a34'], grocer: ['bag', '#2f7d4d'], clothes: ['shirt', '#33475c'], arcade: ['game', '#8a3fa8'], home: ['home', '#0b6f7a'], club: ['music', '#c2344e'], deck: ['view', '#2d5f9e'] })[k] || ['pin', '#5a6468']; for (const d of C.doors) if (d.room && !this.spots[d.kind]) { const [icon, col] = P(d.kind); this.addSpot(d.kind, d.p[0], d.p[2], Math.atan2(d.n[0], d.n[1]), { label: d.room.name, icon, col, pin: 1 }); }
    const pk = C.park; if (pk) { this.addSpot('park', pk.cx, pk.cz + 6, 0, { label: 'Calder Park', icon: 'tree', col: '#4d8a3a', pin: 1 }); this.addSpot('stage', pk.stage[0], pk.stage[1], 0, { label: 'The bandstand' }); this.addSpot('pond', pk.pond[0] - 22, pk.pond[1], 0, { label: 'The pond' }); } const L = LANES.find(l => l.n === 'Lamplighter’s Lane') || LANES[0]; if (L) { const z = (L.z0 + L.z1) / 2; this.addSpot('lane', (L.x0 + L.x1) / 2 + 12, z, 0, { label: L.n, bx: (L.x0 + L.x1) / 2 + 12, bz: L.z0 + 1.3, ba: 0 }); } this.addSpot('beach', -60, 178, 0, { label: 'Town Beach', icon: 'flag', col: '#c79a35', pin: 1 }); const st = this.people.nav.near(200, -47); if (st) this.addSpot('station', st.e.a.x + (st.e.b.x - st.e.a.x) * st.t, st.e.a.z + (st.e.b.z - st.e.a.z) * st.t, Math.PI, { label: 'Police station' });
    this.travel = new Travel(this); this.route = new Route(this); this.ui = new UI(this); this.actions = new Actions(this); this.shuttle = new Shuttle(this); this.flight = new Flight(this); this.metro = new Metro(this); this.night = new Night(this); this.hop = new Hop(this); this.sound = new Sound(this); this.rain = new Rain(this.gfx); this.driving = new Driving(this); this.water = new Water(this); this.boats = new Boats(this); this.ferry = new Ferry(this); this.lane = new Lane(this); this.company = new Company(this); this.windows = new Windows(this); this.doors = new Doors(this); this.inside = new Inside(this); this.combat = new Combat(this); this.talk = new Talk(this); this.missions = new Missions(this); this.actions.offer((p, add) => this.missions.offer(p, add)); this.phone = new Phone(this); this.photo = new Photo(this);
    this.systems.push(this.travel, this.interiors, this.flight, this.metro, this.shuttle, this.night, this.hop, this.windows, this.doors, this.inside, this.combat, this.driving, this.water, this.boats, this.lane, this.ferry, this.company, this.actions, this.route, this.missions, this.phone, { early: () => this.photo.early(), late: dt => { this.rain.update(this.gfx.tier); this.ui.update(dt); this.sound.update(dt); } }); for (const A of ACTIVITIES) this.use(A); for (const M of MISSIONS) this.missions.add(M); this.airportSpots(this.world.airport); for (const k in this.spots) if (this.spots[k].pin) { if (!this.places.includes(this.spots[k])) this.places.push(this.spots[k]); } this.missions.enable(this.settings.missions && MISSIONS.length > 0); this.applySettings();
    this.input.onlock = (on, own) => { if (on) { if (this.dlg?.n) this.input.free(); return; } if (this.dlg?.n) { if (!own && document.hasFocus()) this.leave(); return; } /* Esc in a conversation only ends that */ if (!this.modal && !this.paused && this.begun && !this.frozen && document.hasFocus() && !this.noAutoPause) this.menu.pause(); }; document.addEventListener('visibilitychange', () => { if (document.hidden) this.store(); }); addEventListener('pagehide', () => this.store());
  }
  applySettings(key) { const S = this.settings, I = this.input; if (key === 'tier') S.picked = true; if (this.gfx.tier !== S.tier) { this.gfx.scale = 1; this.gfx.setTier(S.tier); this.gfx.size(true); if (this.mt) this.mt.hold = 4; } I.sens = S.sens; I.invert = S.invert; this.clock.rate = S.dayMin ? 24 / (S.dayMin * 60) : 0; this.audio.setVolumes({ master: S.master, music: S.music }); if (this.missions.on !== S.missions) this.missions.enable(S.missions); this.save.set('settings', S); this.save.write(); }
  // another look (src/core/look.js) for you, from now on. Says why not, or '' when it is done. Playing together the server has to agree: no two may look the same
  async dress(look) { const code = pack(look), why = this.net ? await this.net.dress(code) : ''; if (why) return why; const id = own(code); await this.player.wear(id); this.save.set('av', id); this.save.set('tint', null); this.save.write(); return ''; }
  store() { if (!this.begun || this.wiped) return; const P = this.player; const at = [Math.round(P.x * 10) / 10, Math.round(P.z * 10) / 10, Math.round(P.yaw * 100) / 100], out = !P.riding && !P.room && !this.travel.busy && !this.flight.trip; if (out && !this.travel.away && P.y < 1) this.save.set('pos', at); if (out) this.save.set('place', this.travel.away ? [this.travel.id, ...at] : null); this.save.set('hour', this.clock.hour); this.save.set('day', this.clock.day); this.save.write(); }
  get placeName() { const P = this.player, R = P.room; if (P.ride?.tram) return 'On the tram'; if (P.ride?.plane) return 'On board'; if (R?.isBuilding) return R.name; if (R) return R.name; return place(P.x, P.z); } get streetName() { return streetAt(this.player.x, this.player.z); }
  keys() { const I = this.input; if (this.modal === 'phone') { if (I.tap('Tab', 'Escape', 'ArrowPadUp', 'ArrowUp', 'ArrowDown')) this.phone.shut(); return; } if (this.modal === 'map' || this.modal === 'lift' || this.modal === 'clothes') { if (I.tap('Escape', 'KeyM')) this.ui.closePanel(); else if (this.modal === 'map') { if (I.tap('KeyT')) this.menu.big.fast(); else if (I.tap('Slash', 'Enter', 'NumpadEnter')) this.menu.big.inp?.focus(); } return; } if (this.modal || !this.begun || this.frozen) return; if (I.tap('ArrowUp', 'ArrowPadUp')) this.phone.up(); else if (I.tap('Tab')) this.phone.toggle(true); else if (I.tap('KeyM')) this.menu.big.shut() || this.menu.map(); else if (I.tap('Escape', 'KeyP')) this.menu.pause(); else if (I.tap('KeyC', 'KeyV')) this.cam.cycle(); if (!this.player.mode) { const z = I.k.zoom ? 2.6 : 1; this.cam.zoom += (z - this.cam.zoom) * .16; } }
  guessTier() { const g = this.gfx?.r.getContext(), x = g?.getExtension('WEBGL_debug_renderer_info'), n = x ? String(g.getParameter(x.UNMASKED_RENDERER_WEBGL)) : ''; return /RTX|GTX|Quadro|Radeon (RX|Pro)|Arc\(?(TM)?\)? ?[AB]\d|Apple M\d+ (Pro|Max|Ultra)/i.test(n) ? 2 : 1; }
  start(x, z, yaw) { const s = this.save.get('pos'), h = this.spots.home; if (this.save.get('hour') !== undefined) { this.clock.hour = this.save.get('hour'); this.clock.day = this.save.get('day', 0); this.clock.update(0); this.gfx.sky.step(this.gfx.r, true); } if (x === undefined) [x, z, yaw] = s || [h.x + Math.sin(h.a) * 1.2, h.z + Math.cos(h.a) * 1.2, h.a]; this.player.place(x, z, yaw); this.traffic.addTrams(3); for (let i = 0; i < this.traffic.target; i++) this.traffic.spawn(true); const n = this.people.target; let k = 0; const fill = () => { for (let i = 0; i < 6 && k < n; i++, k++) this.people.spawn(true); if (k < n) setTimeout(fill, 30); }; fill(); (async () => { for (const id of this.rest) { do await new Promise(r => setTimeout(r, 900)); while (this.travel.away); /* they live here; abroad they would only take up room */ await this.bodies.load(id); } })(); this.running = true; }
  // everything until you can walk: loads the first city, puts you there, and goes on to the city the last visit ended in. between: something to do in the middle
  async arrive(say, between) { const p = this.save.get('place'), away = Array.isArray(p) && Object.hasOwn(PLACES, p[0]) && p[0] !== HOME, k = away ? .7 : 1; await this.load((s, f) => say(s, f * k)); if (!away) await this.residents.arrive(HOME); this.start(); between?.(); if (away) say('On the way to ' + PLACES[p[0]].name, k); await this.resume(f => say('On the way to ' + PLACES[p[0]].name, k + f * (1 - k))); say('', 1); }
  // the last visit may have ended in another city: back to it, before anybody looks
  async resume(prog) { const p = this.save.get('place'); if (!Array.isArray(p) || !p.slice(1, 4).every(Number.isFinite) || p.length < 4 || !Object.hasOwn(PLACES, p[0]) || p[0] === HOME) return; try { const own = !this.net; /* alone, the clock was saved with the time of that city */ if (own) this.travel.shift = PLACES[p[0]].hours || 0; if (!await this.travel.go(p[0], { x: p[1], z: p[2], yaw: p[3], keepHour: own, prog }) && own) this.travel.shift = 0; } catch (e) { console.error('back to ' + p[0], e); } }
  // one step of the whole world
  tick(dt, draw = true) {
    const real = dt, at = this.cam.cam.position; this.gfx.origin(at.x, at.z); dt *= this.slow; this.time += dt; this.runTimers(dt); this.runFade(dt); const I = this.input; I.on = !this.modal && this.begun !== false && !this.paused || this.modal === 'camera'; I.car = !!this.player.car; const o = I.poll(real), P = this.player; this.keys(); if ((this.stT = (this.stT || 20) - dt) < 0) { this.stT = 20; this.store(); } this.where = blockAt(P.x, P.z) || this.where; for (const s of this.systems) this.go(s, 'early', dt, o); this.go(P, 'update', dt, o); this.go(this.car, 'drive', dt, o); this.go(this.clock, 'update', dt); this.go(this.traffic, 'update', dt); this.held.begin(); this.go(this.residents, 'update', dt); this.go(this.people, 'update', dt); for (const s of this.systems) this.go(s, 'update', dt, o); this.go(this.cam, 'update', dt, o); this.input.end();
    this.go(this.world, 'settle', dt); this.go(this.world, 'update', this.cam.cam); this.go(this.bodies, 'update', dt, this.cam.cam); if (P.hold && P.body.show && !P.car) this.held.put(P.hold, P.body.hand.R, P.yaw, P.holdTint); for (const s of this.systems) this.go(s, 'late', dt); this.held.end(); if (draw) { this.draw(dt); this.photo.drawn(); }
  }
  // one part of the game: if it stumbles, that is reported (three times at most), and all the others still get their turn, instead of a picture that stands still
  go(s, f, a, b) { if (!s?.[f]) return; try { s[f](a, b); } catch (e) { const k = `${s.constructor?.name || ''}.${f}: ${e?.message}`, F = this.faults ??= new Map(), n = (F.get(k) || 0) + 1; F.set(k, n); if (n < 4) console.error(k, e); } }
  draw(dt) { const P = this.player, R = P.room, c = this.cam.cam.position; const L = this.travel?.live, sea = L ? !!L.sea?.(c) : c.z > EDGE.z1 - 60 || c.y > 20 || c.x < EDGE.x0 + 40 || c.x > EDGE.x1 - 40 || c.z < EDGE.z0 + 40, inside = R && !R.open && !R.isBuilding; this.go(this.lawn ??= new Lawn(this.gfx), 'update', dt, !inside && c.y - this.groundAt(c.x, c.z, c.y) < 45 && !(U.uDeep.value.x > .5 && c.y < -.4)); this.gfx.render(dt, FOC.set(P.car?.x ?? P.x, P.y + 1, P.car?.z ?? P.z), { key: inside ? 1.16 : 1, waterY: inside ? null : this.where?.D.layout === 'park' && !sea ? .09 : sea ? WATER_Y : null, fade: this.fadeV, cut: this.cutLight, noEnv: inside && this.envHold, envPos: inside ? null : ENV.set(c.x, Math.min(c.y + 1.5, 40), c.z) }); this.cutLight = false; }
  loop() { let last = performance.now(), slow = 0, n = 0, acc = 0; const f = now => { requestAnimationFrame(f); const raw = (now - last) / 1000; last = now; const dt = Math.min(raw, .05); if (!this.running || this.paused && !this.menuLive && !this.net) { return; } const seen = !this.menu.big.covers; /* the city goes on behind the big map, but nobody sees it: no picture of it is drawn */ if (seen && (innerWidth !== this.vw || innerHeight !== this.vh || devicePixelRatio !== this.vd)) { this.vw = innerWidth; this.vh = innerHeight; this.vd = devicePixelRatio; this.gfx.size(); } /* another window size */ if (seen) this.meter(raw); /* before the picture is drawn: another size wipes the canvas, and that would be seen as a black flash */ this.tick(this.paused && !this.net ? 0 : dt, seen); }; requestAnimationFrame(f); }
  meter(raw) { // keep it smooth: lower or raise the resolution a little when needed
    const M = this.mt ??= { t: 0, l: [], hold: 3 }; if (document.hidden || raw > .5) return; M.t += raw; M.l.push(raw); if (M.t < 1.5) return; this.fps = M.l.length / M.t; const l = M.l.sort((a, b) => a - b), n = Math.max(1, Math.floor(l.length * .88)); let s = 0; for (let i = 0; i < n; i++) s += l[i]; const fps = n / s; /* without the slowest pictures: those are something being loaded, and a smaller picture does not help against that, it only blurs what is far away */ M.t = 0; M.l = []; if ((M.hold -= 1.5) > 0 || this.fixedScale) return; const g = this.gfx, was = M.was; M.was = null;
    if (was && fps < was.fps * 1.03 && g.scale < was.s) { g.scale = was.s; g.size(); M.hold = 12; M.up = 6; return; } /* made smaller for nothing: it is not the drawing that takes the time */ if (fps < 30 && g.scale <= .6 && g.tier > 0 && !this.settings.picked) { this.settings.tier = g.tier - 1; this.applySettings(); g.scale = .75; g.size(); M.hold = 5; M.up = 30; } else if (fps < 43 && g.scale > .56) { M.was = { fps, s: g.scale }; g.scale = Math.max(.56, g.scale * (fps < 28 ? .8 : .9)); g.size(); M.hold = 3; M.up = 12; } else if (fps > 57 && g.scale < 1 && (M.up = (M.up || 0) - 1.5) < 0) { g.scale = Math.min(1, g.scale * 1.08); g.size(); M.hold = 4; M.up = 6; } }
}
const FOC = new THREE.Vector3(), ENV = new THREE.Vector3();
export { TIERS, place, streetAt, onPier };
install(Game);
