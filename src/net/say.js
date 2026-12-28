// Talking to the players close by: ~ opens a line to type in, and what is said stands on the left of the screen for a while, just the words, without a background.
// It goes only to those near enough to hear it, and it is kept nowhere. For everything else there is the chat on the phone (chat.js).
import { h } from '../ui/ui.js';
export const FAR = 30; // metres
const LONG = 200, KEEP = 60, STAY = 16000, TOO = 8, SPAN = 8000; // letters; lines kept; how long a line stands there (ms); so many in so long (ms)
const clean = s => typeof s !== 'string' ? '' : [...s.slice(0, 1000).replace(/[\p{Cc}\u2028\u2029\s]+/gu, ' ').replace(/[\u202a-\u202e\u2066-\u2069]/g, '').trim()].slice(0, LONG).join(''), some = l => l.length < 2 ? l[0] : l.length < 4 ? `${l.slice(0, -1).join(', ')} and ${l.at(-1)}` : `${l.slice(0, 2).join(', ')} and ${l.length - 2} others`;
export class Say {
  constructor(net) {
    const G = this.G = net.G; this.net = net; this.open = false; this.sent = []; this.t = 0; this.age = 0; const me = net.me.name;
    this.inp = h('input', { type: 'text', maxLength: LONG, placeholder: 'Say something', ariaLabel: 'Say something to the players close to you', autocomplete: 'off', enterKeyHint: 'send', on: { keydown: e => this.key(e), blur: () => { if (this.open && document.hasFocus()) this.shut(); } } });
    G.ui.root.append(this.el = h('div', { className: 'near' }, this.log = h('div', { className: 'said', role: 'log' }), h('form', { on: { submit: e => e.preventDefault() } }, h('b', {}, `[${me}]`), this.inp), this.who = h('small')));
    this.el.addEventListener('mousedown', e => { if (e.target !== this.inp) e.preventDefault(); }); /* scrolling or clicking the words does not end the typing */ G.on('wasted', () => this.shut()); }
  // the others who are close enough, the nearest first
  get near() { return [...this.net.players.values()].map(q => [this.far(q), q]).filter(a => a[0] < FAR).sort((a, b) => a[0] - b[0]).map(a => a[1]); }
  far(q) { const P = this.G.player; return q.x === undefined ? 1e9 : Math.hypot(q.pin.x - P.x, (q.pin.y ?? P.y) - P.y, q.pin.z - P.z); }
  show() { const G = this.G; this.open = true; this.mouse = G.input.lock || G.input.want; G.modal = 'say'; G.input.free(); G.input.k = {}; this.inp.value = ''; this.hears(); this.el.classList.add('open'); this.inp.focus({ preventScroll: true }); this.log.scrollTop = 1e6; }
  // the keys are for walking again at once, and the mouse looks around
  shut() { if (!this.open) return; const G = this.G; this.open = false; this.el.classList.remove('open'); this.inp.blur(); this.log.scrollTop = 1e6; if (G.modal !== 'say') return; G.modal = null; if (this.mouse && G.input.dev === 'key') G.input.grab(); }
  key(e) { if (e.isComposing) return; if ((e.code === 'Backquote' || e.key === '~') && (e.repeat || !this.inp.value)) { e.preventDefault(); if (!e.repeat) this.shut(); } else if (e.key === 'Enter') { e.preventDefault(); if (!e.repeat) this.send(); } else if (e.code === 'Escape' || e.code === 'Tab') { e.preventDefault(); this.shut(); } }
  hears() { const l = this.near, t = l.length ? `${some(l.map(q => q.name))} can hear you` : 'Nobody is close enough to hear you'; if (this.who.textContent !== t) this.who.textContent = t; }
  send() {
    const G = this.G, x = clean(this.inp.value), now = performance.now(); if (!x) return this.shut(); if (!this.net.link.up || !this.net.here) return G.toast('Not sent: there is no connection.'); this.sent = this.sent.filter(t => now - t < SPAN); if (this.sent.length >= TOO) return G.toast('Too many messages at once. Wait a moment.'); this.sent.push(now);
    this.line(this.net.me.name, x); if (this.near.length) this.net.tell('talk', { x }, G.player); else this.line('', 'Nobody is close enough to hear you.'); this.shut(); }
  // somebody else has said something
  hear(q, d) { const x = clean(d.x), now = performance.now(); if (!x || this.far(q) > FAR + 8) return; q.said = (q.said || []).filter(t => now - t < SPAN); if (q.said.length > TOO + 4) return; q.said.push(now); this.line(q.name, x, q.pin.col); this.G.emit('sfx', 'blip', undefined, undefined, undefined, { vol: .6 }); }
  line(name, x, col) { const L = this.log, end = !this.open || L.scrollHeight - L.scrollTop - L.clientHeight < 40, e = h('p', { className: name ? col ? '' : 'me' : 'note', style: col ? '--c:' + col : '' }, name ? h('b', {}, `[${name}]`) : null, (name ? ' ' : '') + x); L.append(e); while (L.children.length > KEEP) L.firstChild.remove(); if (end) L.scrollTop = 1e6; setTimeout(() => e.classList.add('old'), STAY + x.length * 40); }
  update(dt) {
    const G = this.G; this.age += dt; if (this.open) { if (G.modal !== 'say') return this.shut(); if ((this.t -= dt) < 0) { this.t = .4; this.hears(); } return; }
    if (!G.modal && G.begun === true && !G.frozen && !G.paused && G.input.tap('Backquote')) return this.show();
    if (this.age > 20 && (this.t -= dt) < 0) { this.t = 1; if (!this.told && !G.modal && !G.save.get('toldSay') && this.near.length) { this.told = 1; G.save.set('toldSay', 1); G.ui.hint(`Press ~ (left of 1) to talk to ${this.near[0].name}`, 8); } } }
}
