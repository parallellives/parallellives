// Making a character: everything that can be chosen about it (content/looks.js) in tabs, and the character itself beside them, which changes at once.
// Used by the page for a new life (creator.js) and by the clothes shop and the wardrobe (content/activities/clothes.js).
import { FROM, SEX, FACES, SHAPE, BEARD, TONES, HAIRCOL, HAIR, WEAR, DYE } from '../../content/looks.js';
import { DIR, pieces, join, paint, hold, stock } from '../life/mix.js';
import { tidy, usual } from '../core/look.js';
import { Studio } from './studio.js';
import { h } from './ui.js';
export const row = (name, ...box) => h('div', { className: 'mkrow' }, h('h3', {}, name), ...box);
export class Maker {
  /** look: to begin with. canvas: where the character stands; without one only the choices are here, and somebody else shows them */
  constructor(look, canvas) { this.look = tidy(look); this.hear = []; this.dyes = [1, 1]; this.no = 0; hold(1); if (canvas) { this.canvas = canvas; canvas.classList.add('mkbody'); this.S = new Studio(canvas); } }
  /** f is called now and after every change */
  on(f) { this.hear.push(f); f(); }
  set(k, v) {
    const l = { ...this.look, [k]: v }; if (k === 'face') l.shape = {}; if (k === 'from') Object.assign(l, usual(v)); if (k === 'wear') { l.top = l.low = 0; this.S?.front(); } if (k === 'sex') { l.hair = HAIR[v].some(q => q[0] === l.hair) ? l.hair : HAIR[v][0][0]; const w = WEAR[this.look.sex].find(q => q[0] === l.wear)?.[1]; l.wear = (WEAR[v].find(q => q[1] === w) || WEAR[v].find(q => q[0] === l.wear) || WEAR[v][0])[0]; } this.look = tidy(l); this.show();
  }
  // the newest choice wins; when only colours have changed, the same figure is painted over
  async show() {
    for (const f of this.hear) f(); if (!this.S) { const W = (await stock()).clothes[this.look.sex + '_' + this.look.wear]; this.dyes = W?.dyes || [0, 0]; for (const f of this.hear) f(); return; } const L = this.look, no = ++this.no, q = await pieces(L).catch(e => { console.error(e); return null; }); if (no !== this.no || this.gone) return; if (!q) { this.canvas.classList.add('lost'); return; } this.canvas.classList.remove('lost');
    this.dyes = q.W.dyes || [0, 0]; this.M = paint(this.S.r, q, L, this.M); for (const f of this.hear) f(); const shape = [L.sex, L.from, L.face, JSON.stringify(L.shape), L.hair, L.wear].join(); if (shape === this.now && this.M === this.on1) return;
    if (await this.S.wear({ g: L.sex, s: 1, fig: join(q), maps: { c: this.M.c, n: this.M.n, h: this.M.h } })) { this.now = shape; this.on1 = this.M; this.canvas.classList.add('there'); }
  }
  // choices for one thing. list: [value, name, colour, style]
  pick(k, list, label, kind = 'words', o = {}) {
    const box = h('div', { className: 'mkpick ' + kind, role: 'group', ariaLabel: label }), now = o.now || (() => this.look[k]), take = o.take || (v => this.set(k, v)); let was;
    this.on(() => { const l = typeof list === 'function' ? list() : list, v0 = now(), key = JSON.stringify([l, v0]); if (key === was) return; was = key; const had = box.contains(document.activeElement); box.replaceChildren(...l.map(([v, name, col, css]) => h('button', { type: 'button', className: v0 === v ? 'on' : '', ariaPressed: String(v0 === v), ariaLabel: name, title: name, ...(css || col ? { style: css || `background:${col}` } : {}), on: { click: () => take(v) } }, col || css ? '' : name))); if (had) box.querySelector('.on')?.focus({ preventScroll: true }); }); return box;
  }
  colours(k, l, label) { return this.pick(k, l.map((c, i) => [i, `${label} ${i + 1} of ${l.length}`, c]), label, 'dots'); }
  // the colour of the top or of what is below it; some clothes only come as they are
  dye(k, i, label) { const b = row(label, this.pick(k, DYE.map((c, j) => [j, j ? `${label} ${j}` : 'As it is', c || 'conic-gradient(#c44,#cc4,#4a6,#48c,#a4c,#c44)']), label, 'dots')); this.on(() => b.hidden = !this.dyes[i]); return b; }
  slides() { return h('div', { className: 'mkslide' }, SHAPE.map(([k, name]) => { const i = h('input', { type: 'range', min: -1, max: 1, step: .1, ariaLabel: name, on: { input: () => this.set('shape', { ...this.look.shape, [k]: +i.value }) } }); this.on(() => { const v = this.look.shape[k] || 0; if (+i.value !== v) i.value = v; }); return h('label', {}, h('span', {}, name), i); })); }
  beard() { const r = row('Facial hair', this.pick('beard', BEARD, 'Facial hair')); this.on(() => r.hidden = this.look.sex !== 'm'); return r; }
  faces() { return this.pick('face', () => FACES.map((f, i) => [i, f.name, '', `background:url(${DIR}${this.look.sex}_${this.look.from}_t.webp) ${i * 100 / (FACES.length - 1)}% 0/${FACES.length * 100}% 100%`]), 'Face', 'faces'); }
  from() { return row('From', this.pick('from', FROM, 'From')); }
  parts() { return { Body: () => [row('Woman or man', this.pick('sex', SEX, 'Woman or man')), row('Skin', this.colours('tone', TONES, 'Skin'))], Face: () => [row('Face', this.faces()), this.beard(), row('By hand', this.slides())], Hair: () => [row('Style', this.pick('hair', () => HAIR[this.look.sex], 'Hair')), row('Colour', this.colours('haircol', HAIRCOL, 'Hair colour'))], Clothes: () => [this.pick('wear', () => WEAR[this.look.sex], 'Clothes'), this.dye('top', 0, 'Colour of the top'), this.dye('low', 1, 'Colour below')] }; }
  /** the tabs: names of parts(), or of more: { name: [elements] }. Under Face and Hair the character comes close */
  tabs(names, more = {}) {
    const P = this.parts(), panes = names.map(n => h('div', { className: 'mkpane' }, more[n] || P[n]())), bs = names.map((n, i) => h('button', { type: 'button', on: { click: () => open(i) } }, n)), open = this.open = i => { bs.forEach((b, j) => { b.classList.toggle('on', i === j); b.ariaPressed = String(i === j); panes[j].hidden = i !== j; }); if (this.S) { this.S.close = /^(Face|Hair)$/.test(names[i]) ? 1 : 0; this.S.front(); } }; open(0);
    return [h('div', { className: 'mktabs' }, bs), ...panes];
  }
  dispose() { this.gone = true; this.M?.free(); this.S?.dispose(); hold(-1); }
}
