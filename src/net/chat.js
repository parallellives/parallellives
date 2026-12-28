// Chat on the phone, only when playing together: one group for everybody and one chat with every other player who has been in the city.
// The server passes the messages on and keeps them (online/chat.mjs).
import { h } from '../ui/ui.js';
export const GROUP = 'Group Chat (all members)';
const LONG = 300, ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M5 3h14a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3h-7l-5.300 4.300A.8.8 0 0 1 5.400 20.700V17H5a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3Zm2 5v2h10V8Zm0 4v2h7v-2Z"/></svg>', COLS = ['#7a3fb0', '#b8425a', '#2d5f9e', '#8a5a34', '#2f7d4d', '#5f6b10', '#b4490f', '#33475c', '#b0208a', '#4b4fd0'];
// a player's colour: here, on the maps and in what is said nearby
export const colour = id => COLS[id % COLS.length];
const clock = t => new Date(t).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }), day = t => { const d = new Date(t), n = new Date(), y = new Date(n.getFullYear(), n.getMonth(), n.getDate() - 1); return d.toDateString() === n.toDateString() ? 'Today' : d.toDateString() === y.toDateString() ? 'Yesterday' : d.toLocaleDateString([], { day: 'numeric', month: 'long' }); };
const WHY = { slow: 'Too many messages at once. Wait a moment.', gone: 'That character no longer exists.', down: 'Not sent: there is no connection.' };
export class Chat {
  constructor(net) {
    const G = net.G; this.net = net; this.G = G; this.me = 0; this.people = new Map(); this.lists = new Map([['all', []]]); this.read = {}; this.at = null; this.draft = {}; this.wait = []; this.n = 0; this.notes = new Map(); // at: the chat on the screen
    this.app = { id: 'chat', name: 'Chat', col: '#0b6f7a', icon: ICON, badge: () => this.unread(), open: () => this.list() }; G.phone.apps.unshift(this.app); G.phone.direct = () => this.latest(); document.addEventListener('visibilitychange', () => { if (!document.hidden && this.me) this.draw(); });
    G.ui.$.top.append(this.pill = h('div', { className: 'mail', hidden: true }, h('i', { html: ICON }), this.count = h('b'), h('kbd', {}, '↑')));
  }
  name(c) { return c === 'all' ? GROUP : this.people.get(c)?.name || ''; }
  list_(c) { let l = this.lists.get(c); if (!l) this.lists.set(c, l = []); return l; }
  news(c) { const r = this.read[c] || 0; return (this.lists.get(c) || []).filter(m => m.i > r && m.u !== this.me).length; }
  unread() { let n = 0; for (const c of this.lists.keys()) n += this.news(c); return n; }
  get showing() { const p = this.G.phone; return p.open && p.cur === this.app; }

  // ---- from the server ------------------------------------------------------------------------------------
  take(m) {
    const id = v => v === 'all' ? v : Number.isSafeInteger(v) ? v : 0, msg = q => ({ i: +q.i || 0, u: +q.u || 0, n: String(q.n ?? '').slice(0, 20), x: String(q.x ?? '').slice(0, 2 * LONG), t: +q.t || 0 }); switch (m.k) {
      case 'all': for (const w of this.wait) this.draft[w.c] ||= w.x; this.wait = []; this.me = +m.me; this.read = { ...m.read }; this.people.clear(); for (const [u, name, on] of m.people || []) this.people.set(u, { id: u, name: String(name).slice(0, 20), on: !!on }); this.lists = new Map([['all', (m.all || []).map(msg)]]); for (const c in m.two || {}) this.lists.set(+c, m.two[c].map(msg)); if (this.at && this.at !== 'all' && !this.people.has(this.at)) this.at = null; break;
      case 'who': if (m.u === this.me || !m.name) return; this.people.set(m.u, { id: m.u, name: String(m.name).slice(0, 20), on: !!m.on }); break;
      case 'gone': this.people.delete(m.u); this.lists.delete(m.u); this.notes.get(m.u)?.remove(); if (this.at === m.u) { this.at = null; if (this.showing) return this.list(); } break;
      case 'msg': { const c = id(m.c), q = msg(m.m || {}); if (!c || !q.i) return; const l = this.list_(c); if (l.some(o => o.i === q.i)) return; l.push(q); if (l.length > 200) l.shift(); if (m.n) this.wait = this.wait.filter(w => w.n !== m.n); if (q.u === this.me) this.read[c] = q.i; else if (!(this.showing && this.at === c && !document.hidden)) this.notify(c, q); break; }
      case 'no': { const w = this.wait.find(w => w.n === m.n); if (!w) return; this.wait = this.wait.filter(o => o !== w); this.back(w, WHY[m.why]); break; }
      default: return;
    } this.draw();
  }
  // a message that could not be sent goes back to where it was written
  back(w, why) { if (this.showing && this.at === w.c && this.inp) this.inp.value ||= w.x; else this.draft[w.c] ||= w.x; if (why) this.G.toast(why); }
  notify(c, q) {
    const G = this.G; this.notes.get(c)?.remove(); const t = h('button', { type: 'button', className: 'toast note', on: { click: () => { t.remove(); if (G.phone.open || !G.modal) { G.phone.toggle(true); if (G.phone.open) this.show(c); } } } }, this.face(c === 'all' ? 'all' : q.u), h('span', {}, h('b', {}, c === 'all' ? `${q.n} in ${GROUP}` : q.n), h('span', {}, q.x)), h('kbd', {}, '↑')); this.notes.set(c, t); G.ui.pop(t, 6500 + q.x.length * 25); G.emit('sfx', 'blip');
  }

  // ---- on the phone -----------------------------------------------------------------------------------------
  // brought up with the arrow key: straight to the newest message that has not been read
  latest() { let best = null, i = 0; for (const [c, l] of this.lists) if (this.news(c) && l.at(-1).i > i) { best = c; i = l.at(-1).i; } best ? this.show(best) : this.list(); }
  face(c) { return h('i', { className: 'face', style: 'background:' + (c === 'all' ? '#0b6f7a' : colour(c)), ariaHidden: 'true', ...(c === 'all' ? { html: ICON } : {}) }, c === 'all' ? null : [...(this.name(c) || '?')][0].toUpperCase()); }
  draw() { const n = this.unread(); this.pill.hidden = !n; this.count.textContent = n; if (!this.showing) return; this.at ? this.fill() : this.list(); }
  list() {
    const P = this.G.phone; this.keep(); this.at = null; this.inp = null; P.cur = this.app; const last = c => this.lists.get(c)?.at(-1), L = [...this.people.values()].sort((a, b) => b.on - a.on || (last(b.id)?.i || 0) - (last(a.id)?.i || 0) || a.name.localeCompare(b.name)), y = P.scr.querySelector('.chats')?.scrollTop || 0;
    const row = (c, on) => { const m = last(c), n = this.news(c); return h('button', { type: 'button', className: 'chat' + (n ? ' new' : '') + (c === 'all' ? ' group' : ''), on: { click: () => { this.G.emit('sfx', 'ui'); this.show(c); } } }, this.face(c), h('b', {}, this.name(c)), c === 'all' && n ? null : h('em', { className: on ? 'on' : '' }, c === 'all' ? `${on} online` : on ? 'Online' : 'Offline'), h('span', {}, m ? (m.u === this.me ? 'You: ' : c === 'all' ? m.n + ': ' : '') + m.x : 'No messages yet'), n ? h('u', { ariaLabel: `${n} new` }, String(n)) : null); };
    P.scr.replaceChildren(h('header', {}, h('button', { type: 'button', on: { click: () => P.home() } }, 'Back'), h('b', {}, 'Chat')), h('div', { className: 'pbody chats' }, this.net.find && L.some(p => p.on) ? this.net.find.button('Find a person', () => this.net.find.screen(() => this.list())) : null, this.me ? [row('all', L.filter(p => p.on).length + 1), ...L.map(p => row(p.id, p.on)), L.length ? null : h('p', {}, 'Everybody who enters the city shows up here.')] : h('p', {}, 'The chat is not running yet. If this stays, the server has to be started again.'))); P.scr.querySelector('.chats').scrollTop = y;
  }
  show(c) {
    const P = this.G.phone; if (c !== 'all' && !this.people.has(c)) return this.list(); this.keep(); this.at = c; P.cur = this.app; this.notes.get(c)?.remove();
    this.inp = h('input', { type: 'text', maxLength: LONG, placeholder: 'Message', ariaLabel: 'Message to ' + this.name(c), autocomplete: 'off', enterKeyHint: 'send', value: this.draft[c] || '', on: { keydown: e => { if (e.isComposing) return; if (['Escape', 'Tab', 'ArrowUp', 'ArrowDown'].includes(e.code)) { e.preventDefault(); P.shut(); } else if (e.key === 'Enter') { e.preventDefault(); if (!e.repeat) this.send(); } } } }); delete this.draft[c];
    P.scr.replaceChildren(h('header', {}, h('button', { type: 'button', on: { click: () => this.list() } }, 'Back'), h('div', { className: 'whom' }, h('b', {}, this.name(c)), this.state = h('span')), this.seek = this.net.find?.button('Find', () => { const f = this.net.find, q = c !== 'all' && f.named(this.name(c)); q ? f.show(q) : f.screen(() => this.show(c)); })), this.box = h('div', { className: 'pbody msgs', role: 'log' }), h('form', { className: 'write', on: { submit: e => { e.preventDefault(); this.send(); } } }, this.inp, h('button', { type: 'submit' }, 'Send')));
    this.fill(true); if (this.G.input.dev !== 'touch') this.ready(this.inp);
  }
  // ready to type; while the phone is still sliding up the browser refuses, so ask again
  ready(i, n = 0) { if (this.inp !== i || !this.showing) return; i.focus({ preventScroll: true }); if (document.activeElement !== i && n < 20) setTimeout(() => this.ready(i, n + 1), 25); }
  keep() { if (this.at && this.inp) { const v = this.inp.value; if (v.trim()) this.draft[this.at] = v; else delete this.draft[this.at]; } }
  fill(all) {
    const c = this.at, l = this.list_(c), B = this.box, end = all || B.scrollHeight - B.scrollTop - B.clientHeight < 60, n = [...this.people.values()].filter(p => p.on).length + 1, on = c === 'all' ? n : this.people.get(c)?.on; this.state.textContent = c === 'all' ? `${n} online` : on ? 'Online' : 'Offline'; this.state.className = on ? 'on' : ''; if (this.seek) this.seek.hidden = c === 'all' ? n < 2 : !on; let was = null; const out = [];
    for (const m of l) { if (!was || day(was.t) !== day(m.t)) { out.push(h('p', { className: 'day' }, day(m.t))); was = null; } const me = m.u === this.me; out.push(h('div', { className: 'msg' + (me ? ' me' : '') }, c === 'all' && !me && was?.u !== m.u ? h('b', { style: 'color:' + colour(m.u) }, m.n) : null, h('span', {}, m.x), h('time', {}, clock(m.t)))); was = m; }
    for (const w of this.wait) if (w.c === c) out.push(h('div', { className: 'msg me wait' }, h('span', {}, w.x), h('time', {}, 'Sending'))); if (!out.length) out.push(h('p', { className: 'day' }, c === 'all' ? 'Everybody can read what is written here.' : on ? 'Only the two of you can read this.' : 'Only the two of you can read this. They get your message when they are back.')); B.replaceChildren(...out); if (end) B.scrollTop = B.scrollHeight;
    const last = l.at(-1)?.i || 0; if (last > (this.read[c] || 0) && !document.hidden) { this.read[c] = last; this.net.link.send({ t: 'chat', read: c, i: last }); this.pill.hidden = !this.unread(); this.count.textContent = this.unread(); }
  }
  send() { const x = this.inp.value.trim(), c = this.at, L = this.net.link; if (!x) return; if (!L.up || !this.net.here || !this.me) { this.G.toast(WHY.down); return; } const w = { c, x, n: ++this.n }; this.wait.push(w); L.send({ t: 'chat', to: c, x, n: w.n }); this.inp.value = ''; this.fill(true); this.inp.focus({ preventScroll: true }); }
}
