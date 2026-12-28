// Where are the others? Everybody in the city is on both maps, with their initial in their own colour. The list on the big map, the phone (arrow up,
// "Find a person") and the chat show the way to one of them, and the way goes along with them when they move.
import { h } from '../ui/ui.js';
import { place } from '../world/plan.js';
import { PLACES } from '../../content/places/index.js';
const ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M9 4a4 4 0 1 0 .01 0ZM2 19c0-4 3-6.500 7-6.500 1.200 0 2.300.2 3.200.6A6 6 0 0 0 11 17c0 .7.1 1.400.4 2Zm15-6a4 4 0 0 1 3.300 6.200l2 2-1.300 1.300-2-2A4 4 0 1 1 17 13Zm0 1.800a2.200 2.200 0 1 0 .01 0Z"/></svg>';
export class Find {
  constructor(net) {
    const G = this.G = net.G; this.net = net; this.app = { id: 'find', name: 'Find people', col: '#7a3fb0', icon: ICON, open: () => this.screen() }; G.phone.apps.splice(1, 0, this.app);
    G.menu.folk = see => h('div', { className: 'folk' }, h('h3', {}, 'Players'), this.rows(q => { if (this.go(q)) see(q.pin); }, q => q.x === undefined ? 'in ' + this.town(q) : `${Math.round(this.far(q))} m`, 'Nobody else is in the city right now.')); }
  // everybody whose place is known, the nearest first
  get list() { return [...this.net.players.values()].filter(q => q.x !== undefined || q.pl && q.pl !== this.G.travel.id).sort((a, b) => this.far(a) - this.far(b)); }
  // the city they are in, when it is another one
  town(q) { return PLACES[q.pl]?.name || 'another city'; }
  far(q) { const P = this.G.player; return Math.hypot(q.pin.x - P.x, q.pin.z - P.z); }
  go(q) { this.G.emit('sfx', 'ui'); if (q.x === undefined) { this.G.toast(`${q.name} is in ${this.town(q)}`, 'pin'); return false; } this.G.route.follow(q.pin); return true; }
  // the phone goes away, and the big map shows them and the way there
  show(q) { if (q.x === undefined) return this.go(q); const G = this.G, p = G.phone; const mouse = p.open && p.mouse; p.toggle(false); if (mouse) G.input.want = true; this.go(q); G.menu.map(q.pin); }
  named(name) { return this.list.find(q => q.name === name); }
  // a list that keeps itself up to date while it is on the screen. It is only put in a new order when somebody comes or goes, so nothing moves away under the mouse
  rows(pick, note, none) {
    const box = h('div', { className: 'who' }), ems = []; let key; const draw = () => {
      const L = this.list, cur = this.G.route.cur?.who, k = L.map(q => q.pid + (q.x === undefined ? .5 : 0)).sort((a, b) => a - b).join() + '/' + (cur ? cur.name : ''); if (k !== key) { key = k; ems.length = 0; box.replaceChildren(...(L.length ? L.map(q => { const em = h('em'); ems.push([q, em]); return h('button', { type: 'button', className: q.pin === cur ? 'sel' : '', on: { click: () => { pick(q); draw(); } } }, h('i', { className: 'face', style: 'background:' + q.pin.col, ariaHidden: 'true' }, [...q.name][0].toUpperCase()), h('span', {}, q.name), em); }) : [h('p', { className: 'small' }, none)])); }
      for (const [q, em] of ems) { const t = note(q); if (em.textContent !== t) em.textContent = t; } }; draw(); const t = setInterval(() => box.isConnected ? draw() : clearInterval(t), 500); return box; }
  // on the phone; back: where "Back" leads
  screen(back) { const p = this.G.phone; p.cur = this.app; p.scr.replaceChildren(h('header', {}, h('button', { type: 'button', on: { click: () => back ? back() : p.home() } }, 'Back'), h('b', {}, 'Find a person')), h('div', { className: 'pbody found' }, this.rows(q => this.show(q), q => q.x === undefined ? 'in ' + this.town(q) : `${place(q.pin.x, q.pin.z)} · ${Math.round(this.far(q))} m`, 'Nobody else is in the city right now.'))); }
  // for the chat: the button that leads here
  button(text, run, cls = 'seek') { return h('button', { type: 'button', className: cls, on: { click: () => { this.G.emit('sfx', 'ui'); run(); } } }, h('i', { html: ICON }), h('span', {}, text)); }
}
