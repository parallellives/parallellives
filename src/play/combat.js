// Weapons, getting hurt, and what everybody else does about it. Blows, guard, dodges and how people fight are in fight.js, blood in src/life/blood.js.
// The weapons themselves are in content/weapons.js. Other code calls hurt(person), hurtMe(), blast(), burst(), panic() and cast().
import { own } from '../life/side.js';
import { facing } from '../world/solids.js';
import { WEAPONS, SLOTS, GROUPS } from '../../content/weapons.js';
import { clamp, damp, angDiff, lerp } from '../engine/util.js';
import { Fx } from '../life/fx.js';
import { Blood } from '../life/blood.js';
import { aimQ } from '../life/anim.js';
import { KINDS } from '../life/traffic.js';
import { local } from './driving.js';
import { Fight, FALL } from './fight.js';
const R = Math.random, pick = l => l[Math.floor(R() * l.length)], norm = v => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
const CALM = new Set(['walk', 'pair', 'wait', 'stand', 'chat', 'sit', 'pass', 'watch', 'fixed', 'dance', 'dodge']);
export const CRINGE = { head: 'hithead', chest: 'hitchest', belly: 'hurt' }; // what a blow does to the upper body
export class Combat {
  constructor(game) {
    const G = this.game = game, sv = G.save.get('arms', {}) || {}; this.fx = new Fx(G.gfx); this.fight = new Fight(G, this); this.blood = new Blood(G, this.fx); this.hp = 100; this.armor = 0; this.since = 99; this.t = 0; this.cur = WEAPONS[sv.on] ? sv.on : 'fists'; this.last = 'bat'; this.ammo = {};
    for (const k of SLOTS) { const W = WEAPONS[k]; if (W.start) this.ammo[k] = sv[k] ? { in: sv[k][0], all: sv[k][1] } : { in: W.mag, all: W.start - W.mag }; }
    this.cool = this.re = this.trig = this.hip = this.raise = this.kick = this.tense = this.flinch = this.guardT = this.zoomI = 0; this.act = null; this.wheel = null; this.pend = null; this.strip = 0; this.at = {}; this.view = { k: 0, scope: 0 }; this.dir = [0, 0, 1]; this.T = [0, 0, 0]; this.nades = []; this.fires = []; this.drops = []; this.shotAt = -99; this.loud = this.screamT = this.scareT = 0; this.dead = false;
    for (const k of SLOTS) if (WEAPONS[k].model) G.held.model(k, `assets/props/${WEAPONS[k].model}.glb`, { grip: [0, 0, 0] }); G.held.model('rocket', 'assets/props/rocket.glb', { grip: [0, 0, 0] });
    G.on('crash', (c, v) => { if (c === G.car && v > 12) this.hurtMe((v - 11) * 1.6, { kind: 'crash' }); }); G.on('step', () => this.blood.step());
    G.on('bought', () => this.heal(20)); G.on('wear', () => this.blood.clean(G.player.body)); G.on('enter', B => { if (B?.door?.kind === 'home') { this.restock(); this.blood.clean(G.player.body); } });
  }
  get W() { return WEAPONS[this.cur]; }
  get endless() { return this.game.settings.ammo === 'endless'; }
  // may the player use weapons right now?
  get free() { const G = this.game, P = G.player; return !!P.body && G.begun !== false && !G.modal && !G.frozen && !G.paused && !this.dead && !P.ride && (!P.mode || P.mode === this.act) && !G.interiors.ride; }
  heal(n) { this.hp = Math.min(100, this.hp + n); }
  restock() { let n = 0; for (const k in this.ammo) { const W = WEAPONS[k], A = this.ammo[k]; if (A.in + A.all < W.start) { A.in = W.mag; A.all = W.start - W.mag; n = 1; } } if (n) { this.keep(); this.game.toast('Ammunition restocked'); } }
  keep() { const o = { on: this.cur }; for (const k in this.ammo) o[k] = [this.ammo[k].in, this.ammo[k].all]; this.game.save.set('arms', o); }

  // ---- before the player moves: buttons, aiming, firing ------------------------------------------
  early(dt, o) {
    const G = this.game, P = G.player, I = G.input; this.t += dt; this.since += dt; this.cool = Math.max(0, this.cool - dt); this.tense = Math.max(0, this.tense - dt); this.flinch = Math.max(0, this.flinch - dt); this.hip = Math.max(0, this.hip - dt); this.loud -= dt; this.screamT -= dt; this.kick = damp(this.kick, 0, 13, dt);
    if (!this.dead && this.since > 7 && this.hp < 60) this.hp = Math.min(60, this.hp + dt * 4);
    const free = this.free, jump = !!o.jump, hop = jump && !this.jumpWas; this.jumpWas = jump; if (free) this.choose(dt, o); else { if (this.wheel) this.shut(false); this.pend = null; this.strip = 0; }
    const tap = free && !this.wheel && I.tap('Mouse0'); if (tap && this.pend) this.settle(); const W = this.W, open = free && !this.wheel, fire = open && (!!o.fire || tap), aim = open && !!o.aim, gun = W.type === 'gun', hand = W.type === 'melee' && !P.car; let aiming = false; const was = this.blocking; this.blocking = false;
    if (this.re > 0 && (this.re -= dt) <= 0) this.filled();
    if (P.car) { if (gun && W.car && (fire || aim)) this.hip = 1.3; aiming = open && gun && !!W.car && this.hip > 0; }
    else if (gun) { if (fire) this.hip = 1; aiming = open && !this.act && (aim || this.hip > 0); }
    else if (W.type === 'throw') { if (tap && !this.act && this.cool <= 0) this.toss(); }
    else if (hand) { if (tap) { if (this.act) this.act.queue = aim ? 'heavy' : 'light'; else if (!P.air) this.fight.strike(aim); } this.blocking = aim && !this.act; }
    this.guardT = this.blocking ? was ? this.guardT + dt : 0 : 9; const A = this.act, close = hand && open && (this.blocking || this.tense > 0 && this.fight.near(3.4)); // the jump key gets you out of the way while somebody is fighting you
    if (hop && close && !P.air && (!A || A.id === 'fight' && (A.done || A.t < A.M.hit * .5))) { this.fight.dodge(o); this.held = true; } if (this.held || close) o.jump = false; if (!jump) this.held = false;
    this.raise = damp(this.raise, aiming ? 1 : 0, aiming ? 17 : 9, dt); this.aiming = aiming; const zoomed = aim && gun && !P.car && !this.act; this.view.k = damp(this.view.k, zoomed ? 1 : 0, 12, dt); if (this.view.k < .004) this.view.k = 0; this.view.scope = zoomed && W.scope && this.raise > .8 && !(this.re > 0) ? W.scope[Math.min(this.zoomI, W.scope.length - 1)] : 0;
    if (aim && gun && !this.was && G.input.dev !== 'key') this.assist(); this.was = aim && gun; if (aiming) { this.sight(); if (!P.car) { P.face = Math.atan2(this.T[0] - P.x, this.T[2] - P.z); if (P.hold) P.take(null); P.stopGesture(); } } else P.face = this.blocking ? this.facing() : null;
    const st = P.car ? null : this.blocking ? 'cover' : W.kind === 'fist' && this.tense > 0 ? 'guard' : null; if (st !== P.stance) { P.stance = st; if (P.moving === 'idle') P.moving = ''; }
    if (gun && open) { this.trig = tap ? .4 : Math.max(0, this.trig - dt); if ((W.auto ? fire : this.trig > 0) && aiming && this.raise > .72 && this.cool <= 0 && !(this.re > 0)) { this.trig = 0; this.shoot(); } if (!P.car && I.tap('KeyR')) this.reload(); }
    this.dress();
  }
  // behind a guard you look at whoever is closest in front of you
  facing() { const G = this.game, P = G.player, a = G.cam.yaw + Math.PI; let b = a, bd = 3.6; for (const p of G.people.close || []) if (p.state === 'fight' && !p.foe && p.far < bd && Math.abs(angDiff(a, Math.atan2(p.x - P.x, p.z - P.z))) < 1.1) { bd = p.far; b = Math.atan2(p.x - P.x, p.z - P.z); } return b; }

  // ---- which weapon ----------------------------------------------------------------------------------
  // the mouse wheel goes through all of them one by one, a number key through its group; where it stops is what you hold. Q: tap for the one before, hold for all of them
  usable(k) { const W = WEAPONS[k]; return !this.game.player.car || k === 'fists' || !!W.car; }
  empty(k) { const A = this.ammo[k]; return !!A && !this.endless && A.in + A.all <= 0; }
  get shownKey() { return this.pend || this.cur; }
  choose(dt, o) {
    const G = this.game, I = G.input, P = G.player, real = dt / (G.slow || 1); this.strip = Math.max(0, this.strip - real);
    for (const g of GROUPS) if (I.tap('Digit' + g.key, 'Numpad' + g.key)) { const l = g.list.filter(k => this.usable(k)); if (!l.length) continue; const i = l.indexOf(this.shownKey); this.point(i >= 0 ? l[(i + 1) % l.length] : l.includes(this.at[g.key]) ? this.at[g.key] : l[0]); }
    if (I.tap('NextWeapon')) this.next(1); if (this.wheel && P.car) this.shut(false); const n = clamp(Math.trunc(I.wheel), -6, 6); I.wheel = 0;
    if (n && this.wheel) { const w = this.wheel, l = GROUPS.find(g => g.list.includes(w.sel)).list; w.sel = l[(l.indexOf(w.sel) + n % l.length + l.length) % l.length]; w.at[WEAPONS[w.sel].key] = w.sel; G.emit('sfx', 'blip'); } else if (n && this.view.scope) { const L = this.W.scope, z = clamp(this.zoomI - n, 0, L.length - 1); if (z !== this.zoomI) { this.zoomI = z; G.emit('sfx', 'blip'); } } else for (let i = 0; i < Math.abs(n); i++) this.next(Math.sign(n));
    if (this.pend && (this.pendT -= real) <= 0) this.settle(); if (P.car) { this.qT = 0; return; }
    if (I.k.arms) { this.qT = (this.qT || 0) + real; if (this.qT > .17 && !this.wheel && !this.act) { this.wheel = { x: 0, y: 0, sel: this.shownKey, at: { ...this.at, [this.W.key]: this.cur } }; this.pend = null; this.strip = 0; G.slow = .22; G.emit('sfx', 'ui'); } } else if (this.qT) { const quick = this.qT <= .17; this.qT = 0; if (this.wheel) this.shut(true); else if (quick) this.point(this.last, 0); }
    if (this.wheel) { const w = this.wheel; w.x = clamp(w.x + o.lx * 420, -100, 100); w.y = clamp(w.y + o.ly * 420, -100, 100); o.lx = o.ly = 0; if (Math.hypot(w.x, w.y) > 26) { const n = GROUPS.length, g = GROUPS[Math.floor((Math.atan2(w.x, -w.y) / 6.28319 + 1 + .5 / n) % 1 * n)]; if (!g.list.includes(w.sel)) w.sel = w.at[g.key] && g.list.includes(w.at[g.key]) ? w.at[g.key] : g.list[0]; } }
  }
  shut(use) { const w = this.wheel; this.wheel = null; this.game.slow = 1; if (use && w) this.take(w.sel); }
  next(d) { const l = SLOTS.filter(k => this.usable(k)), i = l.indexOf(this.shownKey); this.point(l[i < 0 ? (d > 0 ? 0 : l.length - 1) : (i + d + l.length) % l.length]); }
  // show it at once, take it in the hand a moment later, when the wheel has come to rest
  point(k, wait = .13) { if (!WEAPONS[k] || !this.usable(k)) return; this.strip = 1.7; this.pend = k === this.cur ? null : k; this.pendT = wait; this.game.emit('sfx', 'blip'); }
  settle() { const k = this.pend; if (!k) return; if (this.act) { this.pendT = 0; return; } this.pend = null; this.take(k); }
  take(k) { if (!WEAPONS[k] || k === this.cur || this.act) return; const G = this.game, P = G.player, W = WEAPONS[k]; this.last = this.cur; this.cur = k; this.at[W.key] = k; this.pend = null; this.re = this.trig = this.hip = this.raise = 0; this.zoomI = W.scope ? 1 : 0; this.cool = .18; if (W.model && P.hold) P.take(null); if (P.stance) P.moving = P.moving === 'idle' ? '' : P.moving; G.emit('sfx', W.kind === 'blade' ? 'draw' : W.type === 'gun' ? 'cock' : 'blip'); G.emit('weapon', k); this.keep(); }

  // ---- how the weapon sits in the player's hands ----------------------------------------------------
  dress() {
    const G = this.game, P = G.player, b = P.body, W = this.W; if (!b) return; const busy = P.mode && P.mode !== this.act, show = !!W.model && !P.car && !P.ride && !busy && !this.dead && !(W.type === 'throw' && this.act?.gone) && !(this.ammo[this.cur] && W.type === 'throw' && this.ammo[this.cur].in + this.ammo[this.cur].all <= 0 && !this.endless);
    this.shown = show; if (!show) b.gun = null; if (!show && !this.flinch && !this.blocking) { if (this.ovl) { this.ovl = false; if (!(P.ovT > 0)) b.overlay(P.carry(), 'arm'); } return; } this.ovl = true;
    if (show) { const g = b.gun ??= {}; g.dir = this.dir; g.w = this.raise; g.two = W.hands === 2; g.left = W.left; g.lw = this.re > 0 || this.act ? 0 : 1; g.kick = this.kick; } if (P.ovT > 0) return;
    let name = null, part = 'upper', rate = 1; if (this.act) name = null; else if (this.blocking) name = 'cover'; else if (this.flinch > 0 && !this.aiming) { name = this.flinchC || 'hithead'; rate = 1.3; } else if (!show) name = P.carry(), part = 'arm'; else if (this.re > 0) { name = W.hands === 2 ? 'reload2' : 'reload1'; rate = b.k.set.clips[name].dur / W.reload; } else if (this.aiming || this.raise > .4) name = W.hands === 2 ? 'aim2' : 'aim1'; else if (W.hands === 2) name = 'gun2'; else if (W.type === 'melee') name = 'bat', part = 'arm';
    const c = name ? b.k.set.clips[name] : null; if ((b.on ? b.over : null) !== c || b.on && b.orate !== rate) b.overlay(name, part, rate, name === 'reload1' || name === 'reload2' || name === 'hithead');
  }
  // thumbs are less exact than a mouse: raising a gun turns the view to somebody who is nearly in the middle already
  assist() { const G = this.game, c = G.cam, p = c.cam.position; let b = null, bs = .3; for (const q of G.people.list) { if (!q.b || q.shut || q.state === 'out' || q.far > 40 || Math.abs(q.y - G.player.y) > 6) continue; const dx = q.x - p.x, dz = q.z - p.z, a = Math.abs(angDiff(c.yaw + Math.PI, Math.atan2(dx, dz))) + (q.state === 'fight' ? 0 : .08); if (a < bs) { bs = a; b = q; } } if (!b) return; const dx = b.x - p.x, dz = b.z - p.z; c.yaw = Math.atan2(dx, dz) + Math.PI; c.pitch = clamp(Math.atan2(b.y + 1.25 - p.y, Math.hypot(dx, dz)), -1.2, 1); }
  // what the middle of the screen points at
  sight() {
    const G = this.game, P = G.player, c = G.cam.cam, e = c.matrixWorld.elements, d = norm([-e[8], -e[9], -e[10]]), p = c.position, eye = [P.x, P.y + 1.45, P.z], k = Math.max(.2, (eye[0] - p.x) * d[0] + (eye[1] - p.y) * d[1] + (eye[2] - p.z) * d[2]), s = [p.x + d[0] * k, p.y + d[1] * k, p.z + d[2] * k], h = this.over = this.cast(s, d, this.W.range || 60, 'me'), t = Math.max(h.t, 3.2);
    this.T = [s[0] + d[0] * t, s[1] + d[1] * t, s[2] + d[2] * t]; this.dir = norm([this.T[0] - eye[0], this.T[1] - eye[1], this.T[2] - eye[2]]);
  }

  // ---- what a line through the city meets first ----------------------------------------------------
  cars() { const G = this.game, l = [...G.traffic.list, ...G.traffic.trams]; if (G.car) l.push(G.car); return l; }
  // o: start, d: direction (length 1), from: who is shooting. Returns { t, k: 'person'|'car'|'wall'|'ground'|null, ob, head, n, p }
  cast(o, d, max, from) {
    const G = this.game, P = G.player, room = P.room, [a, s] = P.solids().ray3(o[0], o[1], o[2], d[0], d[1], d[2], max); let t = a, k = null, ob = null, head = false, n = [0, 1, 0];
    if (s) { const parked = !room && G.traffic.parked.find(q => q.solid === s); k = parked ? 'car' : 'wall'; ob = parked || s; const x = o[0] + d[0] * t, z = o[2] + d[2] * t; n = facing(s, x, z) || n; }
    if (d[1] < -1e-4) { let g = room ? P.y : .07; for (let q = 0; q < 2; q++) { const u = (o[1] - g) / -d[1]; if (!room && u > 0 && u < t + 5) g = G.groundAt(o[0] + d[0] * u, o[2] + d[2] * u); } const u = (o[1] - g) / -d[1]; if (u > 0 && u < t) { t = u; k = 'ground'; ob = null; n = [0, 1, 0]; } }
    const hh = d[0] * d[0] + d[2] * d[2]; if (hh > 1e-6) for (const p of G.people.list) { if (p === from || !p.b || p.fade < .5) continue; const x = p.x - o[0], z = p.z - o[2], u = (x * d[0] + z * d[2]) / hh; if (u < 0 || u > t) continue; const ex = x - d[0] * u, ez = z - d[2] * u, r2 = ex * ex + ez * ez, low = p.state === 'out' || p.state === 'floored' || p.state === 'down', r = low ? .7 : .30; if (r2 > r * r) continue; const y = o[1] + d[1] * u - p.y, top = low ? .45 : p.seat ? 1.42 : p.state === 'cower' ? 1.2 : 1.80; if (y < -.05 || y > top) continue; const hd = !low && y > top - .28; if (hd && r2 > .0324) continue; t = Math.max(0, u - (p.player ? .42 : .1)); k = 'person'; /* in front of another player, not in them */ ob = p; head = hd; n = [-d[0], -d[1], -d[2]]; }
    if (!room || room.open) for (const c of this.cars()) { if (c === from || from === 'me' && c === G.car) continue; const dx = o[0] - c.x, dz = o[2] - c.z; if (dx * dx + dz * dz > (max + 14) ** 2) continue; const K = c.K || KINDS[c.kind], sn = Math.sin(c.yaw), cs = Math.cos(c.yaw), O = [dx * cs - dz * sn, o[1], dx * sn + dz * cs], D = [d[0] * cs - d[2] * sn, d[1], d[0] * sn + d[2] * cs], lo = [-K.W, .15, -K.L / 2], hi = [K.W, K.H, K.L / 2]; let u = 0, v = t, ax = -1; for (let i = 0; i < 3 && u <= v; i++) { if (Math.abs(D[i]) < 1e-7) { if (O[i] < lo[i] || O[i] > hi[i]) v = -1; continue; } let p = (lo[i] - O[i]) / D[i], q = (hi[i] - O[i]) / D[i]; if (p > q) [p, q] = [q, p]; if (p > u) { u = p; ax = i; } v = Math.min(v, q); } if (u > v || u >= t || ax < 0) continue; t = u; k = 'car'; ob = c; head = false; const g = -Math.sign(D[ax]); n = ax === 1 ? [0, g, 0] : ax === 0 ? [cs * g, 0, -sn * g] : [sn * g, 0, cs * g]; }
    return { t, k, ob, head, n, p: [o[0] + d[0] * t, o[1] + d[1] * t, o[2] + d[2] * t] };
  }

  // ---- shooting --------------------------------------------------------------------------------------
  muzzle() { const G = this.game, P = G.player, W = this.W; if (P.car && this.carGun) { const g = this.carGun, d = this.dir; return [g.p[0] + d[0] * W.muzzle[2], g.p[1] + d[1] * W.muzzle[2] + W.muzzle[1], g.p[2] + d[2] * W.muzzle[2]]; } if (this.fp) { const f = this.fp, d = f.d; return [f.p[0] + d[0] * W.muzzle[2], f.p[1] + d[1] * W.muzzle[2] + W.muzzle[1], f.p[2] + d[2] * W.muzzle[2]]; } return P.body.onGun(W.muzzle); }
  shoot() {
    const G = this.game, P = G.player, W = this.W, A = this.ammo[this.cur], C = G.cam; if (A.in <= 0) { if (A.all > 0 || this.endless) this.reload(); else { G.emit('sfx', 'dry'); this.cool = .3; if (this.t - (this.toldDry || -9) > 6) { this.toldDry = this.t; G.toast(`No ammunition left for the ${W.name.toLowerCase()}`); } } return; }
    A.in--; this.cool = W.rate; this.shotAt = G.time; const m = this.muzzle(), o = P.car ? m : [P.x, P.y + 1.45, P.z], wild = W.spread * (this.view.k > .5 ? .7 : 1.7) * (1 + P.v * .22) * (P.car ? 1.8 : 1), base = norm([this.T[0] - o[0], this.T[1] - o[1], this.T[2] - o[2]]), many = W.pellets || 1, got = new Map(), seen = [];
    if (W.shell === 'rocket') { const d = norm([this.T[0] - m[0], this.T[1] - m[1], this.T[2] - m[2]]); this.nades.push({ W, k: 'rocket', x: m[0], y: m[1], z: m[2], vx: d[0] * 26, vy: d[1] * 26, vz: d[2] * 26, d, t: 5, r: 0 }); G.net?.thrown(this.nades.at(-1)); for (let i = 0; i < 5; i++) this.fx.smoke(m[0] - d[0] * (.9 + i * .25), m[1] - d[1] * .9, m[2] - d[2] * (.9 + i * .25), .9, [.5, .5, .5], .4); }
    else for (let i = 0; i < many; i++) { const a = R() * 6.283, r = Math.sqrt(R()) * wild, l = [base[2], 0, -base[0]], ll = Math.hypot(l[0], l[2]) || 1, u = Math.cos(a) * r / ll, v = Math.sin(a) * r, d = norm([base[0] + l[0] * u, base[1] + v, base[2] + l[2] * u]), h = this.cast(o, d, W.range, 'me'), n = W.dmg * (h.t > W.range * .6 ? .7 : 1); this.fx.tracer(m, h.p); seen.push(h); if (h.k !== 'person' || h.ob.player) { this.struck(h, d, n, { kind: 'gun', by: 'me', quiet: i > 1 }); continue; } const g = got.get(h.ob) || { h, d, n: 0, c: 0 }; g.n += n * (h.head ? 3 : 1); if (h.head) g.h = h; if (g.c++ < 4) this.bleed(h, d, many > 1 ? .45 : clamp(n / 45, .5, 1.6), g.c > 1); got.set(h.ob, g); } // all pellets that hit somebody are one blow
    for (const [p, g] of got) if (p.state !== 'out') { const near = many > 1 ? clamp(1.4 - g.h.t / 14) : 0; this.hurt(p, g.n, { dx: g.d[0], dz: g.d[2], p: g.h.p, at: g.h.head ? 'head' : g.h.p[1] - p.y < 1.12 ? 'belly' : 'chest', head: g.h.head, kind: 'gun', blood: 0, force: (W.force || 0) * (many > 1 ? near : 1), push: .7 + g.n * .012 + near * 1.6, floor: near > .5 && g.n > 60 || W.force > .5 && many === 1 && R() < .6, by: 'me' }); G.ui.hitMark(); }
    if (seen.length) G.net?.shot(this.cur, m, seen); this.fx.flash(m, base, W.hands === 2 ? 1.25 : 1); if (!W.bolt && !W.pump && W.brass !== 0) this.fx.shell(m, [Math.cos(P.yaw), 0, -Math.sin(P.yaw)]); G.emit('sfx', W.sound, m[0], m[1], m[2], { rate: (W.pitch || 1) * (.97 + R() * .06) }); this.kick = W.hands === 2 ? .045 : .03 + W.kick * .4; C.shake = Math.min(1.2, C.shake + W.kick * 9); C.pitch += W.kick * (.7 + R() * .5); C.yaw += W.kick * (R() - .5) * .8;
    if (W.pump || W.bolt) { const k = this.cur; G.wait(.4).then(() => this.cur === k ? G.emit('sfx', 'pump', P.x, P.y + 1.3, P.z) : 0); } if (this.loud <= 0) { this.loud = .45; this.panic(P.x, P.z, 46); } if (A.in <= 0 && (A.all > 0 || this.endless)) { this.trig = 0; this.after = .3; }
  }
  bleed(h, d, k, small) { const p = h.ob; if (this.blood.on) this.blood.hit(p, p.b, h.p, [d[0], d[1] * .5, d[2]], k * (h.head ? 1.3 : 1), { small, back: !small, r: .035 }); else this.fx.dust(...h.p, [-d[0], .2, -d[2]], [.46, .44, .42], .4); }
  // a bullet arrives; returns true when it hit somebody
  struck(h, d, dmg, o) {
    const G = this.game, [x, y, z] = h.p; if (h.k === 'person' && h.ob.player) { if (h.ob.state !== 'out') { this.fx.dust(x, y, z, h.n, [.66, .62, .56], .5); G.net?.pal(); } return false; } if (h.k === 'person') { this.bleed(h, d, clamp(dmg / 45, .5, 1.6)); if (h.ob.state === 'out') return false; this.hurt(h.ob, dmg * (h.head ? 3 : 1), { ...o, dx: d[0], dz: d[2], p: h.p, at: h.head ? 'head' : 'chest', blood: 0, head: h.head }); return true; }
    if (h.k === 'car') { this.fx.sparks(x, y, z, h.n); if (!o.quiet) G.emit('sfx', 'impact', x, y, z); this.hitCar(h.ob, dmg, o); } else if (h.k) { const sand = z > 156 && !G.player.room; this.fx.dust(x, y, z, h.n, sand ? [.78, .68, .5] : h.k === 'ground' ? [.42, .41, .39] : [.66, .62, .56], o.quiet ? .7 : 1); if (!o.quiet) { G.emit('sfx', 'impact', x, y, z); if (R() < .12) G.emit('sfx', 'zing', x, y, z); } } return false;
  }
  reload() { const W = this.W, A = this.ammo[this.cur]; if (W.type !== 'gun' || this.re > 0 || A.in >= W.mag || A.all <= 0 && !this.endless) return; this.re = W.reload; const P = this.game.player; this.game.emit('sfx', 'reload', P.x, P.y + 1.2, P.z); }
  filled() { this.re = 0; const W = this.W, A = this.ammo[this.cur]; if (!A) return; const n = this.endless ? W.mag - A.in : Math.min(W.mag - A.in, A.all); A.in += n; if (!this.endless) A.all -= n; this.keep(); }

  // ---- things that are thrown, rockets, explosions, fire ----------------------------------------------
  toss() {
    const G = this.game, P = G.player, A = this.ammo[this.cur], W = this.W, k = this.cur; if (this.empty(k)) return void G.emit('sfx', 'dry'); if (P.hold) P.take(null); P.stopGesture(); const act = this.act = { id: 'throw', t: 0, gone: false, update: dt => { act.t += dt; const a = G.cam.yaw + Math.PI; P.yaw += clamp(angDiff(P.yaw, a), -14 * dt, 14 * dt);
      if (!act.gone && act.t > .36) { act.gone = true; if (!this.endless) { if (A.all > 0) A.all--; else A.in--; this.keep(); } const e = G.cam.cam.matrixWorld.elements, h = P.body.hand.R, d = [-e[8], -e[9], -e[10]]; this.nades.push({ W, k, x: h[0], y: h[1], z: h[2], vx: d[0] * 15, vy: d[1] * 15 + 3.6, vz: d[2] * 15, t: W.fuse ?? 8, r: 0, floor: P.room ? P.y : null, S: P.solids() }); G.net?.thrown(this.nades.at(-1)); G.emit('sfx', 'whoosh', P.x, P.y + 1.5, P.z); }
      if (act.t > .85) { this.cool = .15; this.fight.finish(act); } } }; P.mode = act; P.moving = 'fight'; P.v = 0; P.body.play('throw', { fade: .12, t: .42, rate: 1.5 });
  }
  flying(dt) {
    const G = this.game; for (let i = this.nades.length - 1; i >= 0; i--) {
      const n = this.nades[i], W = n.W, end = () => this.nades.splice(i, 1), blast = (...a) => n.copy || this.blast(...a); n.t -= dt; // a copy of what another player threw goes off when they say so
      if (n.k === 'rocket') { const v = Math.min(62, Math.hypot(n.vx, n.vy, n.vz) + 70 * dt), l = v * dt, d = n.d, h = this.cast([n.x, n.y, n.z], d, l + .15, n.copy ? n.by : 'me'); n.vx = d[0] * v; n.vy = d[1] * v; n.vz = d[2] * v; if (h.k || n.t <= 0) { end(); const q = h.k ? h.p : [n.x, n.y, n.z]; blast(q[0] - d[0] * .3, q[1] - d[1] * .3, q[2] - d[2] * .3, W.radius, W.dmg, 'me'); continue; } n.x += d[0] * l; n.y += d[1] * l; n.z += d[2] * l; if (n.y > 90) { end(); continue; } this.fx.smoke(n.x - d[0] * .5, n.y - d[1] * .5, n.z - d[2] * .5, .7, [.6, .6, .6], .25); this.fx.fire(n.x - d[0] * .4, n.y - d[1] * .4 - .1, n.z - d[2] * .4, .3); continue; }
      if (n.stuck) { if ((n.beep = (n.beep || 0) - dt) <= 0) { n.beep = clamp(n.t * .22, .08, .6); G.emit('sfx', 'tick', n.x, n.y, n.z); this.fx.add({ x: n.x, y: n.y + .06, z: n.z, s: .07, k: 1, c: [7, .5, .3], life: .09, in: 0 }); } if (n.t <= 0) { end(); blast(n.x, n.y, n.z, W.radius, W.dmg, 'me'); } continue; }
      n.vy -= 10.5 * dt; const m = Math.max(1, Math.ceil(Math.hypot(n.vx, n.vz) * dt / .1)); let hit = null, down = false; for (let q = 0; q < m && !hit; q++) { n.x += n.vx * dt / m; n.z += n.vz * dt / m; const [x, z, s] = n.S.push(n.x, n.z, .06, n.y); if (s) { hit = s; if (Math.abs(x - n.x) > Math.abs(z - n.z)) n.vx *= -.45; else n.vz *= -.45; n.x = x; n.z = z; } } n.y += n.vy * dt; n.r += dt * 9;
      const g = (n.floor ?? G.groundAt(n.x, n.z)) + .04; if (n.y < g) { n.y = g; down = true; if (Math.abs(n.vy) > 1.2 && !W.fire) G.emit('sfx', 'impact', n.x, n.y, n.z); n.vy *= -.35; n.vx *= .62; n.vz *= .62; }
      if (W.fire) { if (R() < dt * 30) this.fx.add({ x: n.x, y: n.y + .12, z: n.z, s: .05, k: 2, c: [6, 3.2, 1.1], a: .8, life: .2, in: .01 }); if (hit || down || n.t <= 0 || G.people.list.some(p => p.b && p.state !== 'out' && Math.abs(p.y + 1 - n.y) < 1 && Math.hypot(p.x - n.x, p.z - n.z) < .42)) { end(); if (!n.copy) this.burst(n.x, n.floor ?? G.groundAt(n.x, n.z), n.z, W, n.floor); } continue; }
      if (W.stick && (hit || down)) { n.stuck = 1; n.vx = n.vy = n.vz = 0; continue; } if (n.t <= 0) { end(); blast(n.x, n.y, n.z, W.radius, W.dmg, 'me'); }
    }
  }
  // a pool of burning petrol
  burst(x, y, z, W = WEAPONS.molotov, room = null) { const G = this.game; G.net?.fire(x, y, z, Object.keys(WEAPONS).find(k => WEAPONS[k] === W), room); G.emit('sfx', 'glass', x, y + .3, z); G.emit('sfx', 'fire', x, y + .3, z); for (let i = 0; i < 22; i++) { const a = R() * 6.283, r = Math.sqrt(R()) * W.radius; this.fx.fire(x + Math.cos(a) * r, y + .1, z + Math.sin(a) * r, 1.1); } this.fires.push({ x, y, z, r: W.radius, n: W.dmg, t: W.fire, T: W.fire, tick: 0, puff: 0, snd: 2 }); if (this.fires.length > 5) this.fires.shift(); this.fx.scorch(x, z, W.radius * 1.05, room != null ? () => y : (a, b) => G.groundAt(a, b), .8); this.panic(x, z, 26); }
  flames(dt) {
    const G = this.game, P = G.player; for (let i = this.fires.length - 1; i >= 0; i--) {
      const f = this.fires[i]; if ((f.t -= dt * (1 + G.clock.s.rain)) <= 0) { this.fires.splice(i, 1); continue; } const k = clamp(f.t / 2.5) * f.r; if ((f.snd -= dt) < 0) { f.snd = 2; G.emit('sfx', 'fire', f.x, f.y + .3, f.z, { vol: clamp(f.t / 3, .3, 1) }); }
      f.puff -= dt; while (f.puff < 0) { f.puff += .035; const a = R() * 6.283, r = Math.sqrt(R()) * k; this.fx.fire(f.x + Math.cos(a) * r, f.y + .05, f.z + Math.sin(a) * r, .75 + .35 * (1 - r / f.r)); }
      if ((f.tick -= dt) < 0) { f.tick = .35; for (const p of [...G.people.list]) if (p.b && !p.net && !p.shut && p.state !== 'out' && !(p.burnT > 1) && Math.abs(p.y - f.y) < 1.2 && Math.hypot(p.x - f.x, p.z - f.z) < k + .15) { p.burnT = 3.4; this.hurt(p, f.n * .5, { kind: 'fire', dx: p.x - f.x, dz: p.z - f.z, by: f.copy ? undefined : 'me' }); } if (!P.car && !f.copy && Math.abs(P.y - f.y) < 1 && Math.hypot(P.x - f.x, P.z - f.z) < k) this.hurtMe(6, { kind: 'fire' }); if (!P.room || P.room.open) for (const c of [...this.cars(), ...f.copy ? [] : G.traffic.parked]) if (!c.wreck && !c.net && !(f.copy && c === G.car) && Math.hypot(c.x - f.x, c.z - f.z) < k + 1.4) { if (f.copy) c.byPal = 1; this.hitCar(c, 32, { by: f.copy ? undefined : 'me' }); } }
    }
    for (const p of G.people.list) if (p.burnT > 0 && !p.net) { p.burnT -= dt; if (p.state !== 'out') { p.hp -= dt * 11; if (p.hp <= 0) this.hurt(p, 1, { kind: 'fire', by: 'me' }); } if ((p.puffT = (p.puffT || 0) - dt) < 0 && p.b) { p.puffT = .07; const B = p.b.bone(pick(['Spine1', 'Spine', 'L Thigh', 'R UpperArm'])); this.fx.fire(B[0], B[1] - .1, B[2], .42); } }
  }
  // pal: another player is behind it, so it does nothing to you or to the car you drive
  blast(x, y, z, r, dmg, by, pal) {
    this.game.net?.boom(x, y, z, r, dmg, by === 'me' || pal); const G = this.game, far_ = by === 'net'; if (far_) by = undefined; const P = G.player, g = P.room && !P.room.open ? P.y : G.groundAt(x, z); this.fx.boom(x, y, z, r / 7); if (y - g < 1.6) this.fx.scorch(x, z, r * .36, P.room && !P.room.open ? () => g : (a, b) => G.groundAt(a, b)); G.emit('sfx', 'boom', x, y + .5, z); const far = Math.hypot(P.x - x, P.z - z), same = p => Math.abs(p.y - y) < 4; G.cam.shake = Math.max(G.cam.shake, clamp(2.6 - far * .06, 0, 2.4));
    for (const p of [...G.people.list]) { const d = Math.hypot(p.x - x, p.z - z); if (d < r && p.b && !p.net && !p.shut && same(p) && p.state !== 'out') this.hurt(p, dmg * (1 - d / r * .85), { dx: (p.x - x) / (d || 1), dz: (p.z - z) / (d || 1), kind: 'blast', force: 1.4, floor: true, by }); }
    if (by === 'me' && G.people.list.some(p => p.player && !p.gone && same(p) && Math.hypot(p.x - x, p.z - z) < r)) G.net?.pal(); if (far < r && same(P) && !pal) this.hurtMe(dmg * .8 * (1 - far / r), { kind: 'blast', dx: (P.x - x) / (far || 1), dz: (P.z - z) / (far || 1), floor: true });
    if (!P.room || P.room.open) for (const c of [...this.cars(), ...far_ ? [] : G.traffic.parked]) { const d = Math.hypot(c.x - x, c.z - z) - 1.5; if (d < r && !c.wreck && !c.net && !(pal && c === G.car)) { if (pal) c.byPal = 1; this.hitCar(c, 900 * clamp(1.15 - d / r), { by }); } } this.panic(x, z, 62); if (by === 'me') { this.shotAt = G.time; }
  }

  // ---- cars take damage, smoke, burn and blow up ---------------------------------------------------------
  hitCar(c, dmg, o = {}) {
    if (c.net && !c.net.mine(c)) { if (o.by === 'me') c.net.pal(); return; } /* another player at the wheel */ const G = this.game; if (c.wreck || c.kind === 'tram') return; if (o.by === 'me') c.byMe = 1; c.hp = (c.hp ?? 1) - dmg / 900; c.panicked = 9;
    if (c.hp <= 0 && !(c.fuse > 0)) { c.hp = 0; c.fuse = dmg > 300 ? .25 + R() * .7 : 2.6; } if (c.hp < .55) (this.hot ??= new Set()).add(c); if (c.lane && !c.K.big && !c.fare && c.v < 4 && dmg < 300 && R() < .3) G.driving.bail(c);
  }
  burning(dt) {
    const G = this.game; if (!this.hot) return; for (const c of [...this.hot]) { if (c.gone && !c.wreck) { this.hot.delete(c); continue; } if (c.wreck) { c.burn -= dt; if (c.burn < 0) { this.hot.delete(c); continue; } } if (Math.hypot(c.x - G.player.x, c.z - G.player.z) > 120) continue; const K = KINDS[c.kind], nose = local(c, 0, c.kind === 'scooter' ? .5 : .95, c.wreck ? .2 : K.L * .33); c.puff = (c.puff || 0) - dt;
      if (c.puff < 0) { if (c.wreck) { c.puff = .07; if (c.burn > 9) this.fx.fire(nose[0], .55, nose[2], 1.5); else this.fx.smoke(nose[0], .8, nose[2], 1.7, [.12, .12, .12], 1.4); } else if (c.fuse > 0) { c.puff = .045; this.fx.fire(nose[0], nose[1], nose[2], .8); } else { c.puff = c.hp < .25 ? .1 : .22; const g = c.hp < .25 ? .12 : .5; this.fx.smoke(nose[0], nose[1], nose[2], .9, [g, g, g]); } }
      if (c.fuse > 0 && !c.net && (c.fuse -= dt) <= 0) this.wreck(c); }
  }
  wreck(c) {
    const G = this.game, D = G.driving, mine = c === G.car, x = c.x, z = c.z; let p = c; if (mine) p = D.exit(true); else if (!G.traffic.parked.includes(c)) p = D.leave(c); if (!p) return; Object.assign(p, { wreck: true, mine: false, share: false, c: [.018, .018, .02], hp: 0, fuse: 0, burn: 24 }); this.hot.delete(c); this.hot.add(p); if (mine) this.hurtMe(160, { kind: 'blast', dx: Math.cos(p.a), dz: -Math.sin(p.a), floor: true }); this.blast(x, (p.y || 0) + .5, z, 7.5, 190, c.byMe ? 'me' : 'car', !c.byMe && c.byPal);
    const all = G.traffic.parked.filter(q => q.wreck); if (all.length > 6) { const old = all.find(q => Math.hypot(q.x - G.player.x, q.z - G.player.z) > 45); if (old) { old.solid.off = true; old.gone = true; this.hot.delete(old); G.traffic.parked.splice(G.traffic.parked.indexOf(old), 1); } }
  }

  // ---- people get hurt ----------------------------------------------------------------------------------
  // o: dx, dz which way the blow goes; kind: fist, club, blade, gun, blast, fire, car, body; at: 'head', 'chest', 'belly'; p: the exact place; blood: how much of it;
  // floor: off their feet; push: how fast they go back; force: thrown; twist: turned round; by: 'me' or a person
  hurt(p, n, o = {}) { if (!Number.isFinite((o.dx ?? 0) + (o.dz ?? 0))) o = { ...o, dx: undefined, dz: undefined }; 
    if (p.net && !p.net.mine(p)) return p.net.hit(p, n, o); const G = this.game, P = G.player, F = this.fight, lying = p.state === 'floored' && p.ph === 0; if (p.gone || p.state === 'out' || !p.b || p.mission || p.ally) return; const kin = [p.mate, ...(p.group || [])].filter(q => q && q !== p), b = p.b; p.max ??= 74 + p.seed % 38; p.hp = (p.hp ?? p.max) - n; if (p.room && p.fy === undefined) p.fy = p.y; if (p.act) F.endAct(p);
    G.people.leaveSeat(p); p.fixed = 0; p.carry = null; p.act = null; p.into = 0; p.gt = 0; p.jog = 0; p.speaking = false; p.glance = 6; p.fade = 1; p.evade = p.block = 0; b.tip = 0; b.ik = null; b.overlay(null); p.ov = null; if (!lying) b.rate = 1; if (o.by && o.by !== 'me') p.foe = o.by; else if (o.by) p.foe = null;
    const l = Math.hypot(o.dx || 0, o.dz || 0), a = l < 1e-4 ? Math.atan2(p.x - P.x, p.z - P.z) : Math.atan2(o.dx, o.dz), front = Math.cos(angDiff(p.yaw, a)) < .25, red = o.blood ?? { car: .9, blast: 1.2, crash: .6, bat: .7 }[o.kind] ?? 0; if (R() < (p.g === 'f' ? .5 : .75)) G.emit('cry', p, p.hp <= 0); G.emit('hurt', p, n, o);
    if (red > 0 && (o.kind !== 'fist' && !o.kick || o.at === 'head' && (n > 9 || p.hp < p.max * .5))) this.blood.hit(p, b, o.p || F.spot(p, o.at || 'chest'), [Math.sin(a), .12, Math.cos(a)], red * clamp(n / 26, .45, 1.5)); if (['blade', 'gun', 'blast', 'car'].includes(o.kind) || p.hp < p.max * .3) p.bleed = Math.min(16, (p.bleed || 0) + 2 + n * .09); if (p.arm && b.gun && p.hp <= 0) this.letGo(p); else if (!(p.arm && WEAPONS[p.arm]?.type === 'melee')) b.gun = null;
    if (p.hp <= 0) this.fell(p, a, front, o, lying); else if (lying) { p.time = Math.min(p.time, p.up - .7); p.kx = Math.sin(a) * .8; p.kz = Math.cos(a) * .8; b.jolt(Math.sin(a), Math.cos(a), .4, .8); return; } else if (o.kind === 'fire') this.away(p, p.x - Math.sin(a), p.z - Math.cos(a), 6); else if (o.floor || p.state === 'floored') F.floor(p, a, Math.max(o.push || 0, 1.6 + (o.force || 0) * 2.6), o); else F.react(p, a, n, o);
    p.moving = undefined; const loud = o.kind === 'gun' || o.kind === 'blast', from = o.by && o.by !== 'me' ? o.by : P; if (!loud) for (const q of G.people.list) { if (q === p || q === o.by || q.far > 13 || !CALM.has(q.state) || q.room !== p.room) continue; if (o.by === 'me' && kin.includes(q) && this.brave(q) && R() < .6) { G.wait(.4 + R() * .5).then(() => { if (!q.gone && CALM.has(q.state) && !this.dead) this.rise(q); }); continue; } if (R() < .5) G.wait(.3 + R() * .9).then(() => G.react(q, p.hp <= 0 ? 'panic' : 'witness')); if (p.hp <= 0 || R() < .45) this.scare(q, from.x, from.z); else q.glance = 5; }
  }
  letGo(p) { if (!p.arm) return; this.drops.push({ kind: p.arm, x: p.x + Math.cos(p.yaw) * .55, y: p.y, z: p.z - Math.sin(p.yaw) * .55, t: 60, lie: 1 }); p.arm = null; p.b.gun = null; }
  // would they stand and fight you?
  brave(p) { const armed = this.W.type === 'melee' ? this.W.kind !== 'fist' : false; return !p.mission && !p.ally && this.W.type === 'melee' && !this.game.player.car && !p.quit && (p.seed >>> 3) % 100 < (armed ? 32 : 48) + (p.grudge ? 22 : 0); }
  rise(p) { if (p.net) return; const G = this.game; G.people.leaveSeat(p); p.fixed = 0; p.carry = null; p.ov = null; if (p.room && p.fy === undefined) p.fy = p.y; p.max ??= 74 + p.seed % 38; p.hp ??= p.max; p.moving = undefined; p.act = null; p.b.overlay(null); if (!p.said) { p.said = 1; G.react(p, 'brave', { force: 1 }); } if (!p.armT) { p.armT = 1; if ((p.seed >>> 11) % 9 === 0) { p.arm = pick(['knife', 'bat', 'crowbar']); p.b.gun = { dir: [0, 0, 1], w: 0, two: false, lw: 0 }; } } p.goto('fight', { cool: .3 + R() * .5, into: 0, gt: 0 }); }
  floor(p, a, push, o = {}) { this.fight.floor(p, a, push, o); }
  // two people set on each other
  quarrel(p, q) { this.fight.quarrel(p, q); }
  fell(p, a, front, o, lying) {
    const G = this.game, F = this.fight, b = p.b, hard = o.force > .4 || o.kind === 'car' || o.kind === 'blast', back = Math.abs(angDiff(p.yaw, a)) < 1.05, clip = hard ? back ? 'fallB' : pick(['fallC', 'fallC', 'fallB']) : back ? 'fallA' : (o.push || 0) > 2.9 ? 'stagger' : 'fallD', [from, rate] = { fallC: [.10, 1.15], fallB: [.10, 1.15], stagger: [.04, .95], fallD: [.74, 1.2], fallA: [1.7, 1.6] }[clip], k = hard ? 2.2 + (o.force || 1) * 1.6 : Math.max(.7, (o.push || 0) * .8);
    p.goto('out', { kx: Math.sin(a) * k, kz: Math.cos(a) * k, turn: lying ? null : clip === 'fallA' ? a : a + Math.PI, keep: 0, foe: null, pooled: 0, rest: clip === 'stagger' && !lying ? .60 : 0, gore: { fist: .26, club: .42, blade: .72, gun: .66, blast: .62, car: .6, crash: .5 }[o.kind] ?? .3 }); b.talk = 0; b.look = null; if (lying) b.rate = 0; else { F.start(b, clip, { fade: .09, t: from, rate }); b.jolt(Math.sin(a), Math.cos(a), .8, 1.2, (o.twist || 0) * .5); G.wait(.55).then(() => p.gone || G.emit('sfx', 'fall', p.x, p.y + .2, p.z)); }
    if (o.by === 'me' && !p.room) this.drops.push(p.seed % 5 === 0 ? { kind: 'rounds', x: p.x + .5, y: p.y, z: p.z + .4, t: 60 } : { kind: 'cash', x: p.x + (R() - .5), y: p.y, z: p.z + (R() - .5), n: 5 + p.seed % 46, t: 60 }); G.emit('out', p, o); const all = G.people.list.filter(q => q.state === 'out'); if (all.length > 9) { const q = all.find(q => !q.b.vis && !q.net); if (q) G.people.remove(q); }
  }
  // the person whose turn it is in one of the states above; called by People for states it does not know
  mind(p, dt, d) {
    const G = this.game, P = G.player, b = p.b, S = p.state, F = this.fight; if (!b) return;
    if (S === 'hurt') { F.stagger(p, dt); if (p.time > (p.stay ?? .42)) this.decide(p); }
    else if (S === 'out') { F.slide(p, dt); if (p.rest && b.t > p.rest) { b.t = p.rest; b.rate = 0; } if (!p.pooled && p.time > 1.5) { p.pooled = 1; if (d < 70) this.blood.pool(p, p.gore * (.85 + R() * .3)); } if (p.time > 60 && !b.vis && d > 20) G.people.remove(p); }
    else if (S === 'floored') { if (F.lying(p, dt, () => { G.react(p, 'up', { k: .6 }); })) this.decide(p); }
    else if (S === 'cower') { p.v = 0; if (p.time > p.until) this.calm(p); }
    else if (S === 'handsup') { p.v = 0; p.yaw += clamp(angDiff(p.yaw, Math.atan2(P.x - p.x, P.z - p.z)), -5 * dt, 5 * dt); if (b.cur?.name === 'plead' && b.t > 1.15) { b.t = 1.15; b.rate = 0; } if (p.time > p.until) { b.rate = 1; if (p.room) this.calm(p); else this.away(p, P.x, P.z); } }
    else if (S === 'fight') F.brawl(p, dt); else if (S === 'limp') { F.limping(p, dt, d); if (d < 14 && R() < dt * .25) G.react(p, 'badly'); }
  }
  go(p, dt, d) { if (!p.room) return this.game.people.step(p, dt, d); const [x, z] = this.game.people.solids(p).push(p.x + Math.sin(p.yaw) * p.v * dt, p.z + Math.cos(p.yaw) * p.v * dt, .24, p.y + .1); p.x = x; p.z = z; }
  // hurt, and still standing: fight back, give up, freeze or run
  decide(p) {
    const G = this.game, P = G.player; p.act = null; p.b.rate = 1; p.moving = undefined; p.v = 0; p.diz = false; p.b.overlay(null); const gun = this.W.type !== 'melee', foe = p.foe && !p.foe.gone && p.foe.state !== 'out' ? p.foe : null, weak = p.hp < p.max * .3; p.foe = foe; if (weak && R() < .65 && this.fight.quit(p)) return;
    if (foe) { if (weak && R() < .5) return this.away(p, foe.x, foe.z); p.goto('fight', { cool: .3 + R() * .5, into: 0, gt: 0 }); return; }
    if (!this.dead && !weak && p.far < 15 && this.brave(p)) return this.rise(p); if (p.arm) this.letGo(p);
    if (p.room || gun && R() < .35) return this.cower(p); G.react(p, gun ? 'gun' : 'hit', { k: .6 }); this.away(p, P.x, P.z);
  }
  cower(p, secs = 4) { G_leave(this.game, p); p.fixed = p.room ? 1 : 0; p.goto('cower', { until: secs + R() * 5 }); p.moving = undefined; p.v = 0; p.b.play('crouch', { fade: .25 }); }
  away(p, x, z, secs = 8) { if (p.room) return this.cower(p); G_leave(this.game, p); p.b.overlay(null); p.b.rate = 1; p.state = 'hurt'; p.fixed = 0; this.game.people.flee(p, x, z, secs); }
  calm(p) { p.act = null; p.foe = null; p.b.ik = null; p.b.overlay(null); if (p.arm) { p.arm = null; p.b.gun = null; } p.b.rate = 1; p.moving = undefined; p.said = 0; if (p.room) { p.goto('fixed', { fixed: 1, clip: 'idle1', clips: null }); p.b.play('idle1', { fade: .4 }); return; } p.goto('walk', this.game.people.lane(p)); }
  // frightened by something at x, z
  scare(p, x, z) { if (p.net || p.mission || p.ally || !p.b) return; if (p.room) { if (p.fy === undefined) p.fy = p.y; this.cower(p, 5); } else this.away(p, x, z, 6); }
  panic(x, z, r) { const G = this.game; for (const p of G.people.list) { if (p.gone || p.ally || !(CALM.has(p.state) || p.state === 'flee') || p.fade < .5) continue; const d = Math.hypot(p.x - x, p.z - z); if (d > r || (p.room || null) !== (G.player.room && !G.player.room.open ? G.player.room : null) && d > 12) continue; if (d < 34 && R() < .35) G.wait(R() * 2).then(() => G.react(p, 'panic')); if (p.state === 'flee') { p.until = p.time + 5; continue; } if (R() < .92) this.scare(p, x, z); if (this.screamT <= 0 && p.g === 'f' && d < 34) { this.screamT = 1.3 + R() * 2; G.emit('sfx', 'scream', p.x, p.y + 1.5, p.z); } } for (const c of G.traffic.list) if (Math.hypot(c.x - x, c.z - z) < r) c.panicked = 7; }
  // pointing a gun at somebody close by
  threaten() { const G = this.game, P = G.player; if (!this.aiming || P.car || this.raise < .6) return; for (const p of G.people.close || []) { if (p.ally || p.shut || p.player) continue; const d = Math.hypot(p.x - P.x, p.z - P.z); if (d > 11 || Math.abs(p.y - P.y) > 1 || Math.abs(angDiff(Math.atan2(this.dir[0], this.dir[2]), Math.atan2(p.x - P.x, p.z - P.z))) > .32) continue; if (p.state === 'handsup') p.until = p.time + 1.4; else if ((CALM.has(p.state) || p.state === 'fight') && !p.mission && !(p.room && p.seat)) { if (p.room && p.fy === undefined) p.fy = p.y; G.people.leaveSeat(p); p.fixed = 0; p.moving = undefined; p.goto('handsup', { until: 2.2 + R() }); p.b.talk = 0; p.b.overlay(null); if (p.arm) this.letGo(p); p.foe = null; p.b.play('plead', { fade: .2, t: .2, rate: 1.4 }); G.react(p, 'gun', { k: .8 }); } } }

  // ---- the player gets hurt -------------------------------------------------------------------------------
  // returns 'dodge', 'parry' or 'block' when it did not get through
  hurtMe(n, o = {}) { if (!Number.isFinite((o.dx ?? 0) + (o.dz ?? 0))) o = { ...o, dx: undefined, dz: undefined }; 
    const G = this.game, P = G.player, F = this.fight, b = P.body; if (this.dead || n <= 0 || !b || P.ride && !P.ride.lift) return; if (G.modal === 'choose') { if (!o.net) return; G.leave?.(); } /* nobody is out of reach of another player because they are talking to somebody */ const how = F.guard(o), a = o.dx === undefined ? P.yaw + Math.PI : Math.atan2(o.dx, o.dz), dx = Math.sin(a), dz = Math.cos(a); if (how === 'dodge') return how; if (how === 'parry') { G.cam.punch?.(dx, dz, .5); this.tense = 6; return how; }
    if (how) { n *= .15; o = { ...o, floor: false, push: (o.push || 0) * .5, blood: 0 }; F.blocked(null, P, dx, dz, o.p || [P.x, P.y + 1.3, P.z]); } if (P.car && o.kind === 'gun') n *= .7; if (this.armor > 0) { const q = Math.min(this.armor, n * .7); this.armor -= q; n -= q; }
    G.net?.ouch(n, how ? { ...o, blood: 0 } : o); this.hp -= n; this.since = 0; this.tense = 6; G.ui.ouch(n); G.cam.shake = Math.min(1.8, G.cam.shake + .15 + n * .03); G.cam.punch?.(dx, dz, clamp(.3 + n * .05, .3, 1.5)); if (n > 4 && R() < .6) G.emit('cry', { ...P, x: P.x, y: P.y, z: P.z, g: b.av.P.g, seed: 7, me: 1 });
    const red = o.blood ?? { gun: 1, car: .7, blast: .9, crash: 0, bat: .7 }[o.kind] ?? 0; if (red > 0 && !P.car && (o.kind !== 'fist' || o.at === 'head')) this.blood.hit(P, b, o.p || F.spot(P, o.at || 'chest'), [dx, .12, dz], red * clamp(n / 18, .4, 1.4)); if (!P.car && !how) b.jolt(dx, dz, clamp(.25 + n * .035, .3, 1.1), o.at === 'head' ? 1.6 : .6, (o.twist || 0) * .4, o.at === 'belly' ? .8 : 0);
    if (this.hp <= 0) { this.hp = 0; this.wasted(o); return how; } if (P.riding || P.mode && P.mode !== this.act) return how; if (o.floor) { this.tumble(o); return how; } if (how || o.kind === 'fire') return how; F.shove(dx * Math.min(o.push || .8, 2.6), dz * Math.min(o.push || .8, 2.6)); const A = this.act; if (A?.id === 'fight' && !A.done && (o.heavy || n > 8)) F.finish(A); if (!this.act) { this.flinch = o.net ? .46 : .34; this.flinchC = CRINGE[o.at] || 'hithead'; if (o.net) b.overlay(this.flinchC, 'upper', 1.3, true); } return how;
  }
  // knocked down
  tumble(o) {
    const G = this.game, P = G.player, b = P.body, F = this.fight, a = Math.atan2(o.dx ?? -Math.sin(P.yaw), o.dz ?? -Math.cos(P.yaw)), k = o.kind === 'blast' ? 5 : o.kind === 'car' ? clamp((o.force || 4) * .6, 2.4, 7) : Math.max(2, o.push || 0), back = Math.abs(angDiff(P.yaw, a)) < 1.05, clip = back ? 'fallA' : k > 2.9 ? 'stagger' : 'fallD', [from, rate, rest] = FALL[clip], v = [Math.sin(a) * k, Math.cos(a) * k]; b.ik = null; b.overlay(null);
    const act = { id: 'down', t: 0, ph: 0, update: dt => {
      F.settle(); act.t += dt; F.walk(v[0] * dt, v[1] * dt, dt); const s = Math.hypot(...v), n = Math.max(0, s - (act.t < .3 ? 2.5 : 8.5) * dt); if (s) { v[0] *= n / s; v[1] *= n / s; } P.yaw += angDiff(P.yaw, back ? a : a + Math.PI) * Math.min(1, dt * 14);
      if (act.ph === 0) { if (b.t > rest) { b.t = rest; b.rate = 0; } if (act.t > 1.15) { act.ph = 1; act.t = 0; if (back) { b.t = 3.7; b.rate = -1.9; } else F.start(b, 'getup', { fade: .25, t: 0, rate: 1.3 }); } } else if (back ? b.t <= 1.62 : b.done || act.t > 1.6) { b.rate = 1; F.finish(act); } } };
    this.act = P.mode = act; P.moving = 'fight'; P.v = 0; P.face = null; if (!this.dead) G.wait(1.1).then(() => this.dead || G.react('me', 'down')); F.start(b, clip, { fade: .07, t: from, rate }); G.wait(clip === 'stagger' ? .2 : .45).then(() => G.emit('sfx', 'fall', P.x, P.y + .2, P.z));
  }
  async wasted(o) {
    const G = this.game, P = G.player; if (this.dead) return; this.dead = true; this.act = null; this.wheel = null; this.pend = null; this.strip = 0; this.re = this.raise = 0; this.view.k = this.view.scope = 0; P.face = null; G.frozen = true; G.driving.cancel(); if (P.car) G.driving.exit(true); else P.ride?.out?.(); P.stopGesture(); P.hold = null; P.v = 0; const b = P.body, stop = P.mode = { id: 'dead', update: () => { } }; b.gun = null; b.ik = null; b.overlay(null); P.moving = 'fight'; b.play(o.kind === 'blast' ? 'fallC' : 'fallD', { fade: .1, t: o.kind === 'blast' ? .1 : .74, rate: 1.1 }); G.slow = .4; G.big('Wasted', '', 'bad'); G.emit('wasted'); await G.wait(.75); if (!P.car) this.blood.pool(P, .6); await G.wait(.75); await G.fade(1, .35); G.slow = 1;
    if (G.interiors.b) G.interiors.leave(); for (const p of [...G.people.list]) if (p.state === 'fight' && !p.net) this.calm(p); this.nades.length = this.fires.length = 0; this.bleedT = 0; this.blood.clean(b); const bill = Math.min(G.money, 40 + Math.round(Math.min(G.money, 2000) * .08)) /* 200 dollars at most */; G.money -= bill; const h = G.spot('home'), s = h || G.travel.near(120); if (P.mode === stop) P.mode = null; P.moving = ''; P.room = null; P.place(s.x + Math.sin(s.a) * 1.6, s.z + Math.cos(s.a) * 1.6, s.a); b.play('idle1', { fade: .01 }); this.hp = 100; this.cur = 'fists'; this.tense = this.flinch = 0; this.restock(); G.clock.hour = (G.clock.hour + 3) % 24; await G.wait(.5); this.dead = false; G.frozen = false; await G.fade(0, .9); this.keep(); const say = h ? 'Patched up and sent home.' : 'Patched up at a clinic nearby.'; G.toast(bill ? say + ' That cost ' + G.price(bill) + '.' : say);
  }

  // ---- everything that goes on by itself -----------------------------------------------------------------------
  update(dt) {
    const G = this.game, P = G.player; if (this.after > 0 && (this.after -= dt) <= 0) { this.after = 0; if (this.W.type === 'gun' && this.ammo[this.cur].in <= 0) this.reload(); } if ((this.scareT -= dt) < 0) { this.scareT = .15; this.threaten(); } this.burning(dt); this.fight.update(dt); this.blood.update(dt); this.flying(dt); this.flames(dt); this.drips(dt); this.carGun = null;
    if (P.car && this.aiming && P.car.M?.at) { // leaning out of the driver's window
      const c = P.car, s = c.M.at.seat_driver, g = c.open ? local(c, .42, 1.25, .5) : local(c, (c.K.W + .10) * own(c.M), (s?.y ?? .6) + .47, (s?.z ?? 0) + .42); this.dir = norm([this.T[0] - g[0], this.T[1] - g[1], this.T[2] - g[2]]); this.carGun = { p: g, q: aimQ(this.dir, new Float32Array(4)) }; if (P.body.ik) P.body.ik[c.open || own(c.M) < 0 ? 'R' : 'L'] = [g[0] - this.dir[0] * .08, g[1] - .02, g[2] - this.dir[2] * .08]; }
    for (let i = this.drops.length - 1; i >= 0; i--) { const q = this.drops[i]; if ((q.t -= dt) <= 0) { this.drops.splice(i, 1); continue; } if (q.lie || P.car || this.dead || q.t > 58.8 || Math.hypot(q.x - P.x, q.z - P.z) > 1.2 || Math.abs(q.y - P.y) > 1) continue; this.drops.splice(i, 1); if (q.kind === 'cash') G.earn(q.n); else { for (const k of new Set(['pistol', 'smg', ...(this.W.type === 'gun' ? [this.cur] : [])])) this.ammo[k].all += WEAPONS[k].box; this.keep(); G.emit('sfx', 'reload'); G.toast('Picked up ammunition'); } }
  }
  // whoever is badly hurt leaves a trail
  drips(dt) {
    const G = this.game, P = G.player; for (const p of G.people.list) { if (!(p.bleed > 0) || p.state === 'out') continue; p.bleed -= dt; if (p.far > 32 || (p.dripT = (p.dripT || .3) - dt) > 0) continue; const low = p.hp < p.max * .4; p.dripT = (.35 + R() * .8) / (low ? 1.5 : 1); this.blood.drip(p, low ? 1 : .6); }
    if (this.hp < 32 && !this.dead && !P.car && !P.ride && P.mode?.id !== 'swim' && (this.bleedT = (this.bleedT ?? .5) - dt) <= 0) { this.bleedT = .7 + R() * 1.2; this.blood.drip(P, .8); } if (P.body?.wet && (P.mode?.id === 'swim' || this.hp > 55 && this.since > 60)) this.blood.clean(P.body);
  }
  // after all bodies have their pose: draw what they hold
  late(dt) {
    const G = this.game, P = G.player, H = G.held, b = P.body, W = this.W, C = G.cam; this.fp = null; if (this.carGun && P.car) H.set(this.cur, this.carGun.p, this.carGun.q);
    else if (this.shown && b?.gun) { if (b.show) H.set(this.cur, b.wp, b.wq); else if (C.first && !C.view && !this.view.scope && W.type !== 'melee') { const e = C.cam.matrixWorld.elements, d = [-e[8], -e[9], -e[10]], k = this.view.k, r = lerp(.17, .0, k), u = lerp(-.19, -W.muzzle?.[1] - .045 || -.15, k), f = (W.hands === 2 ? .30 : .44) - this.kick * 1.4, c = C.cam.position, p = [c.x + e[0] * r + e[4] * u + d[0] * f, c.y + e[1] * r + e[5] * u + d[1] * f, c.z + e[2] * r + e[6] * u + d[2] * f]; this.fp = { p, d }; H.set(this.cur, p, aimQ(d, FQ)); } }
    for (const p of G.people.list) if (p.b?.gun && p.arm && p.far < 70 && p.b.vis) H.set(p.arm, p.b.wp, p.b.wq); for (const n of this.nades) if (n.d) H.set('rocket', [n.x, n.y, n.z], aimQ(n.d, FQ)); else H.place(n.k, n.x, n.y, n.z, n.r * .4, n.stuck ? 1.57 : n.r); for (const q of this.drops) H.place(q.kind, q.x, q.y + .03, q.z, q.x * 9, 0, q.lie ? 1.57 : 0); this.fx.update(dt); G.ui.arms(this, dt);
  }
}
const FQ = new Float32Array(4), G_leave = (G, p) => { if (p.seat || p.mate || p.group || p.hold) G.people.leaveSeat(p); };
