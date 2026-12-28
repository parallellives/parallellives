// What you carry with you: the things from the shops (content/stock.js). Key I, or "Pockets" on the phone, shows them.
// For other code: game.pockets.add(id, n), count(id), remove(id, n), hold(id), use(id), drop(id). Events: 'used' (id), 'gift' (person, id).
import { itemOf } from '../stock.js';
import { WEAPONS } from '../weapons.js';
import { PASS } from '../reactions.js';
import { h } from '../../src/ui/ui.js';
const pick = l => l[Math.floor(Math.random() * l.length)], MAX = 60, BUSY = ['down', 'flee', 'hurt', 'floored', 'out', 'fight', 'cower', 'handsup', 'limp', 'talk', 'door'], low = s => s[0].toLowerCase() + s.slice(1);
const SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M8 7V6a4 4 0 0 1 8 0v1h4l1 14H3L4 7Zm2 0h4V6a2 2 0 0 0-4 0Z"/></svg>';
export default {
  id: 'pockets', hand: null, lying: [], wait: 0,
  init(G) { this.G = G; G.pockets = this; this.lying = []; this.hand = null; G.on('exit', B => { this.lying = this.lying.filter(q => q.room !== B); }); G.phone?.app?.({ id: 'pockets', name: 'Pockets', col: '#8a6a3f', icon: SVG, view: () => this.rows(() => G.phone.show(G.phone.cur), () => G.phone.toggle(false)) }); },
  get list() { return this.G.save.get('pockets', []); }, set list(v) { this.G.save.set('pockets', v); },
  // what is always in there: your ID card
  own: [{ id: 'idcard', n: 1 }],
  find(id) { return this.own.find(q => q.id === id) || this.list.find(q => q.id === id); }, count(id) { return this.find(id)?.n || 0; }, get total() { return this.list.reduce((a, q) => a + q.n, 0); }, room(n = 1) { return this.total + n <= MAX; },
  add(id, n = 1) { const it = itemOf(id); if (!it) return false; if (it.now) { for (let i = 0; i < n; i++) this.arm(it); return true; } if (!this.room(n)) { this.G.toast('Your pockets are full. Key I to sort them out.'); return false; } const l = this.list, s = l.find(q => q.id === id); if (s) s.n += n; else l.push({ id, n }); this.list = l; return true; },
  remove(id, n = 1) { const l = this.list, s = l.find(q => q.id === id); if (!s) return false; s.n -= n; delete s.left; this.list = l.filter(q => q.n > 0); if (!this.count(id) && this.hand === id) this.away(); return true; },
  // ammunition and weapons go straight to where they belong
  arm(it) { const C = this.G.combat, k = it.ammo || it.arm, W = WEAPONS[k]; if (!C || !W) return; if (C.give) C.give(k, it.ammo ? 'ammo' : 'arm'); else { const A = C.ammo?.[k]; if (A) A.all += W.box || (W.type === 'throw' ? 1 : (W.mag || 1) * 2); C.keep?.(); if (it.arm) C.take?.(k); } this.G.emit('sfx', W.type === 'gun' ? 'reload' : 'draw'); },
  // ---- in the hand ----
  hold(id) { const G = this.G, P = G.player, it = itemOf(id); if (!it?.m || !this.count(id)) return false; if (P.riding || P.mode) { G.toast('Not right now'); return false; } if (P.hold === 'basket') { G.toast('Your hands are full'); return false; } if (G.combat?.W?.model) G.combat.take('fists'); P.take(it.m, it.t || undefined); this.hand = id; return true; },
  away() { const P = this.G.player, it = itemOf(this.hand); if (it && P.hold === it.m) P.take(null); this.hand = null; },
  verb(id) { const it = itemOf(id); return it.keep ? 'Look at it' : it.armor ? 'Put it on' : it.heal ? it.drink ? 'Take a spoonful' : 'Use it' : it.eat ? 'Take a bite' : it.drink ? 'Take a sip' : it.luck ? 'Scratch it' : it.clock ? 'Look at the time' : it.read ? 'Read a bit' : it.say ? 'Try it out' : null; },
  use(id = this.hand) {
    const G = this.G, P = G.player, it = itemOf(id), s = this.find(id); if (!s || this.wait > 0) return false; const C = G.combat, line = t => G.ui.hint?.(t, Math.max(4, t.length * .07)); if (id === 'keycard') { this.show(id); line(G.activities.hotel.look()); return true; } if (it.keep) { this.show(id); line(G.net?.me?.name ? `Your ID card. ${G.net.me.name}, and a picture that looks a little like you.` : 'Your ID card. The picture looks a little like you.'); this.wait = .5; return true; }
    if (it.armor) { if (C) { if (C.armor >= 100) { G.toast('You already have one on'); return false; } C.armor = Math.min(100, (C.armor || 0) + it.armor); } this.remove(id); G.emit('sfx', 'whoosh'); G.toast('Vest on'); }
    else if (it.heal) { if (C && C.hp >= 100) { G.toast('There’s nothing wrong with you'); return false; } C?.heal(it.heal); if (!P.riding && !P.mode) P.gesture('interact', { part: 'arm', secs: 1.2 }); this.wait = 1.2; this.remove(id); G.emit('sfx', 'sip', P.x, P.y + 1.4, P.z); G.toast(it.n + ': you feel better'); }
    else if (it.luck) { const [p, a, b] = it.luck; this.remove(id); this.wait = .6; G.emit('sfx', 'tick'); if (Math.random() < p) { const n = a + Math.floor(Math.random() ** 3 * (b - a)); G.emit('sfx', 'win'); G.earn(n, 'scratch card'); } else line(pick(['Two cherries and a boot. Nothing.', 'Nothing. So close, though. They’re always so close.'])); }
    else if (it.eat || it.drink) { if (this.hand !== id && !this.hold(id)) return false; const n = it.bites || 3, l = this.list, q = l.find(e => e.id === id); q.left = (q.left ?? n) - 1; this.list = l; this.wait = 2.2; P.gesture('sip', { part: 'arm', secs: 2.1 }); G.wait(.9).then(() => { G.emit('sfx', it.drink ? 'sip' : 'crunch', P.x, P.y + 1.5, P.z); C?.heal((it.eat || it.drink) / n); }); if (q.left <= 0) G.wait(2.15).then(() => this.remove(id)); }
    else if (it.clock) { this.show(id); line(G.clock.text ? G.clock.text() + ', and it’s even right.' : 'It’s even right.'); }
    else if (it.read) { this.show(id); const l = this.list, q = l.find(e => e.id === id), i = q.page || 0; q.page = (i + 1) % it.read.length; this.list = l; line(it.read[i % it.read.length]); this.wait = .5; }
    else if (it.say) { this.show(id); line(pick(it.say)); this.wait = .5; if (it.snd) G.emit('sfx', it.snd, P.x, P.y + 1.5, P.z); if (!P.riding && !P.mode) P.gesture('interact', { part: 'arm', secs: 1 }); } else return this.hand === id ? (this.away(), true) : this.hold(id);
    G.emit('used', id); return true;
  },
  show(id) { const P = this.G.player; if (this.hand !== id && !P.riding && !P.mode && P.hold !== 'basket') this.hold(id); },
  give(p, id = this.hand) { const G = this.G, P = G.player, it = itemOf(id); if (!it || !this.count(id)) return; this.remove(id); this.away(); P.gesture('interact', { part: 'arm', secs: 1.2 }); p.b.smile = 1; p.glance = 8; G.speak(p, PASS.gift[it.gift > 3 ? 2 : it.gift > 1 ? 1 : 0], 3.2); G.emit('gift', p, id); },
  drop(id) { const G = this.G, P = G.player, it = itemOf(id); if (it?.keep || !it?.m || !this.count(id)) return false; if (P.riding || P.mode) { G.toast('Not right now'); return false; } this.remove(id); const s = P.solids(), [x, z] = s.push(P.x + Math.sin(P.yaw) * .5, P.z + Math.cos(P.yaw) * .5, .16, P.y + .12); this.lying.push({ id, x, z, y: P.floor(x, z, P.y), a: P.yaw, room: P.room }); if (this.lying.length > 24) this.lying.shift(); G.emit('sfx', 'thud', x, P.y, z, { vol: .3 }); return true; },
  // ---- every frame ----
  offer(P, add, G) {
    if (P.riding || P.mode) return; for (const q of this.lying) if (q.room === P.room && Math.abs(q.y - P.y) < 1) add({ label: 'Pick up the ' + low(itemOf(q.id).n), at: [q.x, q.z], r: 1.3, prio: .15, run: () => { if (this.add(q.id)) { this.lying.splice(this.lying.indexOf(q), 1); P.gesture('pickup', { secs: 1 }); G.emit('sfx', 'blip'); } } });
    const id = this.hand; if (!id) return; const it = itemOf(id); if (it.gift) { const p = G.people.nearest(P.x, P.z, 1.9, p => !BUSY.includes(p.state) && (p.room || null) === (P.room || null)); if (p) add({ label: `Give ${p.name} the ${low(it.n)}`, at: [p.x, p.z], r: 2, prio: .5, run: () => this.give(p) }); }
    if (!(this.wait > 0)) add({ label: !it.keep && this.verb(id) || 'Put it away', d: 1.7, run: () => !it.keep && this.verb(id) ? this.use(id) : this.away() });
  },
  update(dt, o, G) {
    const P = G.player, I = G.input; this.wait = Math.max(0, this.wait - dt); if (this.hand && P.hold !== itemOf(this.hand)?.m) this.hand = null;
    for (const q of this.lying) if ((q.room || null) === (P.room || null) && Math.hypot(q.x - P.x, q.z - P.z) < 45) { const it = itemOf(q.id); G.held.place(it.m, q.x, q.y - (G.held.low?.(it.m) ?? -.04), q.z, q.a, 0, 0, it.t || undefined); }
    if (G.modal === 'bag') { if (I.tap('KeyI', 'Escape')) G.ui.closePanel(); else { const d = I.tap('ArrowDown', 'KeyS') ? 1 : I.tap('ArrowUp', 'KeyW') ? -1 : 0; if (d) { const l = [...this.box.querySelectorAll('button')], i = l.indexOf(document.activeElement); l[(i + d + l.length) % l.length]?.focus(); } } } else if (!G.modal && !G.frozen && !G.paused && G.begun !== false && !G.combat?.dead && I.tap('KeyI')) this.open();
  },
  // ---- the list ----
  open() { const G = this.G; this.sel = null; const box = this.box = h('div', { className: 'card' }), draw = () => { box.replaceChildren(h('h2', {}, 'In your pockets'), h('div', { className: 'pockets' }, this.rows(draw, () => G.ui.closePanel())), h('div', { className: 'row' }, h('button', { type: 'button', className: 'btn', on: { click: () => G.ui.closePanel() } }, 'Close'))); }; draw(); G.ui.panel('bag', box).classList.add('side'); box.querySelector('button')?.focus({ preventScroll: true }); G.emit('sfx', 'ui'); },
  note(q) { const it = itemOf(q.id), hp = it.heal || it.eat || it.drink; return [q.n > 1 ? '× ' + q.n : '', hp ? '+' + hp + ' health' : it.armor ? 'armour' : it.gift ? 'a nice present' : '', this.hand === q.id ? 'in your hand' : ''].filter(Boolean).join(' · '); },
  rows(draw, close) {
    const l = [...this.own, ...this.list.filter(q => itemOf(q.id))], btn = (t, f, shut) => h('button', { type: 'button', className: 'btn alt', on: { click: () => { this.G.emit('sfx', 'ui'); if (shut) close(); f(); if (!shut) draw(); } } }, t);
    return [...l.flatMap(q => { const it = itemOf(q.id), on = this.sel === q.id, row = h('button', { type: 'button', className: 'prow' + (on ? ' sel' : ''), on: { click: () => { this.sel = on ? null : q.id; draw(); } } }, h('span', {}, it.n), h('em', {}, this.note(q))); if (!on) return [row]; const v = this.verb(q.id); return [row, h('div', { className: 'row' }, v ? btn(v, () => this.use(q.id), true) : null, btn(this.hand === q.id ? 'Put it away' : 'Take it in your hand', () => this.hand === q.id ? this.away() : this.hold(q.id), true), it.keep ? null : btn('Put it down', () => this.drop(q.id), true))]; }), l.length > this.own.length ? null : h('p', {}, 'Otherwise a receipt, some fluff and your keys. The shops are open.')].filter(Boolean);
  },
};
