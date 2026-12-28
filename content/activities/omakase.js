// Eating at the counter of Sushi Suiren in Suwon (content/places/seoul/suiren.js): you sit down, choose lunch or dinner, and one of the two chefs makes one thing after the other, says what it is and puts it in front of you.
// What there is, what it costs and what the chefs say: content/omakase.js. What it looks like: src/world/sushi.js.
// With other players: everybody counts their own course and tells the others only [seat, sitting, course, how many eaten, what lies there, drink, how much of it, bill] (su in the state that is sent anyway), so all see the same dishes and the same chefs at work.
// Whoever has the same course is served together: the next piece comes when everybody has eaten, or after a while. One can join in where a friend is, ask others to come, raise a glass and pay for all.
// For other code: game.activities.omakase.me (your meal, or null). Events: 'ordered', 'ate' and 'purchase' as in dine.js.
import { mats } from '../../src/engine/mats.js';
import { Mesher } from '../../src/engine/mesher.js';
import { clamp, angDiff } from '../../src/engine/util.js';
import { SUSHI, desk } from '../../src/world/sushi.js';
import { COURSES, SETS, DRINKS, SAY, MMM, ASK, PLACE } from '../omakase.js';
const pick = l => l[Math.floor(Math.random() * l.length)], PI = Math.PI, MAKE = 101 /* it is being made */, KW = 1.4 /* a dollar in thousands of won */, PATIENCE = 25 /* seconds you wait for your friends */;
const CHEFS = ['seoul/chef1', 'seoul/chef2'], whole = (v, a, b) => Number.isInteger(v) && v >= a && v <= b, low = s => s[0].toLowerCase() + s.slice(1), list = l => l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' and ' + l.at(-1);
export default {
  id: 'omakase', me: null, B: null, chefs: [], mesh: null, key: '', glass: null, visits: 0,
  init(G) { this.G = G; this.me = this.B = this.mesh = null; this.chefs = []; this.key = ''; this.t = 0; G.on('sat', s => { if (s.T?.suiren) this.sat(s); }); G.on('stood', s => { if (this.me?.s === s) this.stood(); }); G.on('gone', B => { if (B === this.B) this.close(); }); G.on('place', () => { if (this.got && G.travel.id !== PLACE.city) { this.got = 0; this.close(); G.people.bodies.drop(CHEFS); } }); },
  // ---- what the others are told and what they tell us ----
  hook() {
    const N = this.G.net; if (!N || this.on === N) return; this.on = N; const me = N.meState, person = N.person; N.meState = () => { const s = me.call(N), m = this.me; if (m) s[8] = { ...(s[8] || {}), su: [m.i, m.s ? 1 : 0, m.set + 1, m.n, m.ph === 'make' ? MAKE : Math.ceil(m.left * 100), m.drink + 1, Math.ceil(m.sip * 100), Math.min(9999, Math.round(m.bill * KW))] }; return s; };
    N.person = (p, dt) => { person.call(N, p, dt); if (!p.player) return; const e = N.ents.get(p.nid), v = e?.buf.length ? N.at(e)[1]?.[8]?.su : null; p.su = Array.isArray(v) && v.length === 8 && [13, 1, SETS.length, 40, MAKE, DRINKS.length, 100, 9999].every((q, i) => whole(v[i], 0, q)) && v[3] <= (SETS[v[2] - 1]?.l.length || 0) ? v : null; };
  },
  // the chefs are fetched when you come near, so that they stand there when you open the door; they go when you leave the country
  fetch() { const G = this.G, P = G.player, D = G.people.bodies; if (this.got || G.travel.id !== PLACE.city || Math.hypot(P.x - PLACE.x, P.z - PLACE.z) > 260) return; this.got = 1; for (const id of CHEFS) D.load(id).catch(() => { this.got = 0; }); },
  // everybody who has a place here, you included
  guests() {
    const G = this.G, m = this.me, l = []; if (m) l.push({ me: 1, i: m.i, sat: !!m.s, set: m.set, n: m.n, q: m.ph === 'make' ? MAKE : Math.ceil(m.left * 100), drink: m.drink, sip: Math.ceil(m.sip * 20) / 20, bill: m.bill, name: 'You' });
    for (const p of G.people.list) if (p.player && p.su && !p.gone && p.room === this.B) { const [i, sat, set, n, q, d, sip, bill] = p.su; l.push({ p, pid: p.player, i, sat: !!sat, set: set - 1, n, q, drink: d - 1, sip: sip / 100, bill: bill / KW, name: G.net?.players.get(p.player)?.name || 'Somebody' }); } return l;
  },
  friends() { return this.guests().filter(g => !g.me); }, dish(g) { return COURSES[SETS[g.set]?.l[g.n]]; }, send(pid, d) { this.G.net?.link.send({ t: 'e', e: 'suiren', to: pid, d }); },
  hear(who, d) {
    const G = this.G, m = this.me; if (!d || typeof d !== 'object') return;
    if (d.k === 'treat' && m?.bill > 0) { m.bill = 0; m.treated = 1; G.toast(`${who.name} has paid for your meal`, 'food'); G.emit('sfx', 'coin'); }
    else if (d.k === 'cheers' && m?.s) { this.glass = { pid: who.pid, name: who.name, t: 9 }; G.toast(`${who.name} raises a glass: 건배! Cheers!`, 'food'); this.clink(); }
    else if (d.k === 'come' && !this.B) { if (G.travel.id !== PLACE.city) { G.toast(`${who.name} invites you to ${PLACE.label} in Suwon, South Korea. Fly to Incheon, then search for “Suiren” on the map`, 'food'); return; } G.hop.inv = { name: who.name, d: { x: PLACE.x, z: PLACE.z, a: PLACE.a, label: PLACE.label } }; G.hop.invT = 90; G.toast(`${who.name} invites you to ${PLACE.label}${G.player.room ? '. Outside, you can take a taxi there' : ''}`, 'food'); G.emit('ding'); }
  },
  // ---- the room, the chefs ----
  get S() { return this.B?.floors[0]?.R.suiren || null; }, chef(i = this.me?.i ?? 0) { const c = this.chefs[this.S?.mind(i) ?? 0]; return c?.p && !c.p.gone ? c.p : null; },
  async open(B) {
    const G = this.G; this.B = B; const S = this.S, mine = this.chefs = S.chefs.map((at, i) => ({ i, at, p: null, go: null, job: null, was: null, up: 0 })); for (const c of mine) { const p = await G.people.make(CHEFS[c.i], { x: c.at.x, y: S.y, z: c.at.z, yaw: S.yaw, state: 'fixed', fixed: 1, keep: 1, resident: 1, clip: 'work', name: 'Chef', room: B, script: (G, p) => this.chat(p) }); if (!p) continue; if (this.chefs !== mine) { G.people.remove(p); continue; } p.b.pack = 'cap'; c.p = p; }
    if (this.chefs === mine && G.player.room === B) this.welcome();
  },
  welcome() { const p = this.chefs[0]?.p; if (p && !this.hailed) { this.hailed = 1; this.G.speak(p, pick(SAY.door), 2.4); } },
  close() { const G = this.G; for (const c of this.chefs) if (c.p && !c.p.gone) G.people.remove(c.p); this.chefs = []; if (this.mesh) G.interiors.drop(this.mesh); this.mesh = null; this.key = ''; this.B = null; this.hailed = 0; },
  // one chef: goes to whoever's turn it is, makes it, hands it over
  work(c, L, dt) {
    const G = this.G, p = c.p, S = this.S; if (!p || p.gone || p.state === 'talk') return; const l = L.filter(g => S.mind(g.i) === c.i && g.set >= 0), making = l.filter(g => g.q === MAKE); let g = making.find(g => g.me) || making.find(g => c.job && g.pid === c.job.pid) || making[0];
    if (c.job && (!g || g.pid !== c.job.pid)) { const w = l.find(q => q.pid === c.job.pid); if (w && w.q > 0 && w.q < MAKE) { p.b.overlay('grab', 'arm'); c.up = 1.1; g = null; if (!w.me && !(this.me?.s && this.me.set >= 0)) G.speak(p, this.dish(w)?.say || SAY.drink[0], 4); } c.job = null; } if (c.up > 0) { if ((c.up -= dt) <= 0) p.b.overlay(null); else g = null; } if (g) c.job = { pid: g.pid, i: g.i };
    const at = g ? S.stand(g.i) : c.up > 0 ? null : l.length ? S.stand((l.find(q => q.me) || l[0]).i) : c.at, dx = at ? at.x - p.x : 0, dz = at ? at.z - p.z : 0, r = Math.hypot(dx, dz), turn = (a, v) => { p.yaw += clamp(angDiff(p.yaw, a), -v * dt, v * dt); };
    c.off = r; if (r > (c.goes ? .04 : .25)) { c.goes = 1; const v = Math.min(1.1, r * 2.5 + .1); p.v = v; const q = Math.min(1, v * dt / r); p.x += dx * q; p.z += dz * q; turn(r > .3 ? Math.atan2(dx, dz) : S.yaw, 7); G.people.gait(p); c.clip = ''; } else { c.goes = 0; p.v = 0; turn(S.yaw, 5); const n = g || !(l.length && G.time % 14 < 5) ? 'work' : 'idle1'; if (c.clip !== n) { c.clip = n; p.moving = undefined; p.b.play(n, { fade: .3 }); } }
  },
  draw(L) {
    const S = this.S, G = this.G, on = new Set(), l = L.filter(g => (g.q > 0 && g.q < MAKE || g.sip > 0) && S.seats[g.i]).sort((a, b) => b.sat - a.sat).filter(g => !on.has(g.i) && on.add(g.i)), key = l.map(g => [g.i, g.set, g.n, g.q === MAKE ? 0 : g.q, g.drink, Math.round(g.sip * 20)].join()).join(';'); if (key === this.key) return; this.key = key; if (this.mesh) G.interiors.drop(this.mesh); this.mesh = null; if (!l.length) return;
    const M = new Mesher(); for (const g of l) { const p = S.seats[g.i], c = this.dish(g), w = desk(S.k, M, p.u, p.v, p.a); if (c && g.q > 0 && g.q < MAKE && !(c.hold === 'handroll' && g.q < 100)) c.at === 'plate' ? SUSHI[c.look](w, 0, p.y, -.025, g.q / 100) : SUSHI[c.look](p.tu === undefined ? desk(S.k, M, p.u, p.tile, PI) : desk(S.k, M, p.tu, p.v, p.a), 0, p.ty, 0, g.q / 100); if (g.sip > 0 && DRINKS[g.drink]) SUSHI[DRINKS[g.drink].look](w, -.2, p.y, -.14, g.sip); }
    if (M.v) this.mesh = G.interiors.add(M.geo(), mats.hall || mats.wall2, { env: 1, lodOnly: [0, 1] });
  },
  // ---- your own meal ----
  sat(s) {
    const G = this.G, B = G.player.room; s.T.by = this; if (this.B !== B) { this.close(); this.open(B); } const m = this.me ??= { B, set: -1, n: 0, left: 0, ph: '', t: 0, fin: 0, drink: -1, sip: 0, bill: 0, paid: 0 }; m.i = s.T.i; m.s = s; m.at = G.time; this.look = 1.5; const k = this.chef(); if (k && m.set < 0) { G.speak(k, pick(this.visits ? SAY.again : SAY.hello), 3.4); if (!G.save.get('suiren')) { G.save.set('suiren', 1); G.ui.hint('Order, and the chefs do the rest. Move to stand up; your place stays yours.', 6); } } if (m.ph === 'make') m.t = Math.max(m.t, G.time + 2);
  },
  stood() { const m = this.me, k = this.chef(); m.s = null; this.shot(0); if (m.set >= 0 && m.n < SETS[m.set].l.length && k) this.G.speak(k, pick(SAY.away), 2.2); else if (m.set < 0 && !m.bill) this.me = null; },
  offerAt(add, s) {
    const G = this.G, m = this.me; if (!m || m.s !== s || m.busy || G.time - m.at < .8) return; const set = SETS[m.set], c = set && COURSES[set.l[m.n]], E = (label, run) => add({ label, d: 0, prio: 1, run }), d = DRINKS[m.drink];
    if (!set) E('Order the omakase', () => this.order()); else if (m.left > 0) E(`${c.verb || (c.bites > 1 && m.left < 1 ? 'Eat more of the' : 'Eat the')} ${c.name}`, () => this.bite()); else if (!c && m.bill > 0) E(`Pay ${G.price(m.bill)}`, () => this.pay()); else E('Talk to the chef', () => this.ask());
    if (this.glass && m.sip > 0) add({ label: 'Cheers, ' + this.glass.name + '!', key: 'F', d: 0, run: () => this.cheers(this.glass) }); else if (m.sip > 0) add({ label: 'Drink the ' + low(d.name), key: 'F', d: 0, run: () => this.drink() }); else if (set && !m.pour) add({ label: 'Order a drink', key: 'F', d: 0, run: () => this.bar() }); add({ label: 'Get up', key: 'X', d: 0, run: () => { s.up = true; } });
  },
  async talk(fn) { const m = this.me; if (!m || m.busy) return; m.busy = 1; try { return await this.G.dialog(fn); } catch (e) { console.error('omakase', e); } finally { m.busy = 0; } },
  async order() {
    const G = this.G, m = this.me, L = this.friends().filter(g => g.set >= 0 && g.n < SETS[g.set].l.length - 1); let got = null; await this.talk(async () => {
      const day = G.clock.hour >= 10 && G.clock.hour < 16, sets = day ? SETS : [...SETS].reverse(), q = await G.choose([...L.slice(0, 3).map(g => ({ t: `Join in with ${g.name}: ${low(SETS[g.set].name)}, from no. ${g.n + 1} of ${SETS[g.set].l.length}`, note: G.price(SETS[g.set].price), value: { set: g.set, n: g.n } })), ...sets.map(s => ({ t: `${s.name} · ${s.ko}, ${s.l.length} dishes`, note: G.price(s.price), value: { set: SETS.indexOf(s), n: 0 } })), { t: 'Not yet', value: null }], { title: 'Sushi Suiren · the chefs choose' }); if (!q) return; if (G.money < SETS[q.set].price) { G.toast(`That is ${G.price(SETS[q.set].price)}. You have ${G.price(G.money)}.`, 'coin'); return; } got = q; await this.pour(true); });
    if (!got || this.me !== m) return; Object.assign(m, { set: got.set, n: got.n, left: 0, ph: 'make', t: G.time + 5.5, fin: 0, treated: 0 }); m.bill += SETS[got.set].price; const k = this.chef(); if (k) G.speak(k, pick(got.n || this.friends().some(g => g.set === got.set) ? SAY.together : SAY.begin), 3.6); G.emit('ordered', { shop: PLACE.label, kind: 'sushi', id: SETS[got.set].id, price: SETS[got.set].price });
  },
  async pour(first) { const G = this.G, m = this.me, v = await G.choose([...DRINKS.map((d, i) => ({ t: `${d.name} · ${d.ko}`, note: d.price ? G.price(d.price) : 'free', value: i, off: m.bill + d.price > G.money })), { t: first ? 'Nothing to drink' : 'Never mind', value: -1 }], { title: 'Something to drink?' }); if (v === null || v < 0 || this.me !== m) return; m.pour = 1; m.bill += DRINKS[v].price; G.wait(first ? 3 : 2).then(() => { m.pour = 0; if (this.me !== m) return; m.drink = v; m.sip = 1; G.emit('sfx', 'tick', G.player.x, .9, G.player.z); }); },
  async bar() { await this.talk(() => this.pour(false)); const k = this.chef(); if (this.me?.pour && k) this.G.speak(k, pick(SAY.drink), 1.8); },
  async bite() {
    const G = this.G, P = G.player, m = this.me, c = COURSES[SETS[m.set].l[m.n]]; m.busy = 1; this.shot(0); try { const cup = c.hold === 'spoon'; P.hold = c.hold; P.holdTint = undefined; P.gesture('eat', { part: 'arm', secs: 1.4 }); if (c.hold === 'handroll') m.left = Math.min(m.left, .99); await G.wait(.7); if (this.me !== m) return; m.left = Math.max(0, m.left - 1 / c.bites); if (m.left < .02) m.left = 0; G.combat?.heal?.(6 / c.bites); G.emit('sfx', cup ? 'sip' : 'crunch', P.x, P.y + 1.2, P.z, { vol: cup ? 1 : .35 }); await G.wait(.65); if (this.me !== m || m.left > 0) return;
      m.n++; m.fin = G.time; m.ph = 'wait'; G.emit('ate', { kind: 'sushi', id: c.id }); const end = m.n >= SETS[m.set].l.length; if (end) { m.ph = 'end'; const k = this.chef(); if (k) G.speak(k, pick(SAY.end), 3.4); G.emit('omakase', { set: SETS[m.set].id, with: this.friends().filter(g => g.sat).length }); } else if (m.n % 4 === 2) G.speak({ ...P, speaking: false, name: 'You', far: 0 }, pick(MMM), 1.6); } finally { if (['spoon', 'chopsticks', 'handroll'].includes(P.hold)) { P.hold = null; P.body?.overlay(null); } m.busy = 0; }
  },
  async drink() { const G = this.G, P = G.player, m = this.me, d = DRINKS[m.drink]; m.busy = 1; this.shot(0); try { P.hold = d.hold; P.holdTint = undefined; P.gesture('sip', { part: 'arm', secs: 1.4 }); await G.wait(.75); if (this.me !== m) return; m.sip = Math.max(0, m.sip - .25); G.combat?.heal?.(2); G.emit('sfx', 'sip', P.x, P.y + 1.2, P.z); await G.wait(.6); } finally { if (P.hold === d.hold) { P.hold = null; P.body?.overlay(null); } m.busy = 0; } },
  clink() { const G = this.G, P = G.player; for (const s of [0, .07]) G.wait(s).then(() => G.emit('sfx', 'tick', P.x, P.y + 1.1, P.z, { vol: 1, rate: 2.1 })); },
  async cheers(back) { const m = this.me; this.glass = null; for (const g of this.friends()) if (g.sat && (!back || g.pid !== back.pid)) this.send(g.pid, { k: 'cheers' }); this.G.speak({ ...this.G.player, speaking: false, name: 'You', far: 0 }, ['건배!', 'Cheers!'], 1.6); this.clink(); if (m.sip > 0) await this.drink(); },
  // ---- a word with the chef ----
  async ask() {
    const G = this.G, m = this.me, L = this.friends().filter(g => g.sat), N = G.net, out = N ? [...N.players.values()].filter(q => !L.some(g => g.pid === q.pid) && !G.people.list.some(p => p.player === q.pid && p.room === this.B)) : []; let q = 0; await this.talk(async () => {
      q = await G.choose([{ t: 'Something to drink, please', value: 'bar', off: !!m.pour }, L.length && m.sip > 0 ? { t: `Raise your glass to ${list(L.map(g => g.name))}`, value: 'cheers' } : 0, out.length ? { t: 'Ask somebody to come here', value: 'come' } : 0, m.bill > 0 ? { t: 'The bill, please', note: G.price(m.bill), value: 'pay' } : 0, m.ph === 'end' ? { t: 'Start again from the beginning', value: 'again' } : 0, { t: 'Ask the chef something', value: 'ask' }, { t: 'Nothing, thank you', value: 0 }].filter(Boolean), { title: 'Sushi Suiren' });
      if (q === 'bar') { await this.pour(false); const k = this.chef(); if (m.pour && k) G.speak(k, pick(SAY.drink), 1.8); } if (q === 'ask') await this.facts(this.chef()); if (q === 'come') { const w = await G.choose([...out.map(q => ({ t: q.name, note: q.pl && q.pl !== G.travel.id ? 'in another city' : '', value: q.pid })), out.length > 1 ? { t: 'Everybody', value: -1 } : 0, { t: 'Never mind', value: 0 }].filter(Boolean), { title: 'Who should come?' }); if (!w) return; for (const q of out) if (w === -1 || q.pid === w) this.send(q.pid, { k: 'come' }); G.toast(w === -1 ? 'Everybody has been asked to come' : `${out.find(q => q.pid === w).name} has been asked to come`, 'food'); } });
    if (this.me !== m) return; if (q === 'pay') await this.pay(); else if (q === 'cheers') await this.cheers(); else if (q === 'again') { m.set = -1; m.n = 0; m.left = 0; m.ph = ''; await this.order(); }
  },
  async facts(p) { const G = this.G, q = await G.choose([...ASK.map((a, i) => ({ t: a[0], value: i })), { t: 'Never mind', value: -1 }], { title: 'Ask the chef' }); if (q === null || q < 0) return; await (p ? G.talk.they(p, ASK[q][1]) : G.say('Chef', ASK[q][1][1])); },
  // somebody who is only standing there talks to a chef
  async chat(p) { const G = this.G; await G.talk.they(p, SAY.stand); await this.facts(p); },
  async pay() {
    const G = this.G, m = this.me, L = this.friends().filter(g => g.bill > 0), all = L.reduce((a, g) => a + g.bill, 0), done = await this.talk(async () => { const v = L.length ? await G.choose([{ t: 'Only for me', note: G.price(m.bill), value: 1 }, { t: `For ${list(['me', ...L.map(g => g.name)])}`, note: G.price(m.bill + all), value: 2, off: m.bill + all > G.money }, { t: 'Not yet', value: 0 }], { title: 'The bill' }) : 1; if (!v || !G.pay(m.bill + (v === 2 ? all : 0), 'the meal')) return 0; if (v === 2) { for (const g of L) this.send(g.pid, { k: 'treat' }); G.toast(`You paid for ${list(L.map(g => g.name))} as well`, 'food'); } return v; }); if (!done || this.me !== m) return;
    G.emit('purchase', { shop: PLACE.label, kind: 'sushi', id: 'meal', price: m.bill }); m.bill = 0; m.paid = 1; const k = this.chef(); if (k) G.speak(k, pick(m.ph === 'end' ? SAY.bye : SAY.paid), 3);
  },
  // you have left the house: what is still open goes onto your card
  leave() { const G = this.G, m = this.me; this.me = null; this.shot(0); this.glass = null; if (m.set >= 0) this.visits++; if (!(m.bill > 0)) return; const n = Math.min(m.bill, G.money); G.money -= n; G.emit('sfx', 'coin'); G.toast(`Sushi Suiren put ${G.price(n)} on your card. Thank you!`, 'coin'); G.emit('purchase', { shop: PLACE.label, kind: 'sushi', id: 'meal', price: n }); },
  // a look at what has just been put down; ends by itself, when you eat, or when you look around
  shot(secs) {
    const G = this.G, m = this.me; if (!secs) { if (this.close_) { this.close_ = 0; if (G.cam.view === this.view_) G.cam.set(null); } return; } if (G.cam.first || G.cam.view || !m?.s) return; const S = this.S, p = S.seats[m.i], c = COURSES[SETS[m.set].l[m.n]], pl = c.at === 'plate', u = pl ? p.u : p.tu ?? p.u, v = pl || p.tu !== undefined ? p.v : p.tile, y = S.k.y + (pl ? p.y : p.ty), a = p.a /* from the table to the guest; what stands lower is seen from the side of the chef, or the guest's own hands are in the way */, side = p.i % 2 ? .17 : -.17, at = (o, b) => S.k.P(u + Math.sin(a) * o + Math.cos(a) * b, v + Math.cos(a) * o - Math.sin(a) * b), e = at(pl ? -.28 : .34, side), t = at(pl ? -.03 : 0, 0); this.view_ = { p: [e[0], y + (pl ? .4 : .3), e[1]], t: [t[0], y + .02, t[1]], fov: 34, dof: .25 }; this.close_ = secs; G.cam.set(this.view_);
  },
  serve() { const G = this.G, m = this.me, L = SETS[m.set].l, c = COURSES[L[m.n]], k = this.chef(); m.left = 1; m.ph = 'here'; if (k) G.speak(k, c.say, 4.2); G.emit('sfx', 'tick', G.player.x, .9, G.player.z); G.ui.hint(`${m.n + 1} of ${L.length} · ${c.name[0].toUpperCase() + c.name.slice(1)} · ${c.ko}`, 5); this.shot(3); },
  offer() { },
  update(dt, o, G) {
    this.hook(); const P = G.player, m = this.me; if (m && P.room !== m.B) this.leave(); if ((this.t -= dt) <= 0) { this.t = .4; this.fetch(); const I = G.interiors, B = [P.room, I?.b, I?.by].find(b => b?.floors?.[0]?.R?.suiren) || null; if (B !== this.B) { this.close(); if (B) this.open(B); } else if (B && P.room === B) this.welcome(); } if (!this.B || !this.S) return;
    if (this.glass && (this.glass.t -= dt) < 0) this.glass = null; if (this.close_ > 0) { this.close_ -= dt; if (this.close_ <= 0 || Math.abs(o?.lx || 0) + Math.abs(o?.ly || 0) > .02 || !m?.s) { this.close_ = 1; this.shot(0); } }
    if (m?.s && this.look > 0) { this.look -= dt; const q = 1 - Math.exp(-dt * 3.2); G.cam.pitch += (-.34 - G.cam.pitch) * q; G.cam.yaw += angDiff(G.cam.yaw, m.s.a + PI + (m.side ??= G.dine?.view(m.s) ?? .55)) * q; }
    const L = this.guests(); for (const c of this.chefs) this.work(c, L, dt);
    if (m && m.set >= 0) { if (m.ph === 'wait' && m.s) { const slow = G.time - m.fin < PATIENCE && L.some(g => !g.me && g.sat && g.set === m.set && g.n < m.n && m.n - g.n < 3); m.slow = slow; if (!slow && G.time - m.fin > .9) { m.ph = 'make'; m.t = G.time + 3.2; } } else if (m.ph === 'make' && m.s && G.time > m.t) { const c = this.chefs[this.S.mind(m.i)]; if (!c?.p || c.off < .4 || G.time > m.t + 4) this.serve(); } } this.draw(this.guests());
  },
};
