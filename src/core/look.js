// The look of a character players made themselves (content/looks.js) as one short word, such as f.in.0.6.long.0.kurti.0.0.-.kkkkkkkkk: that is what is saved and what goes to the others.
// The server uses this file too: whatever comes in is brought back to things that exist.
import { FROM, SEX, FACES, SHAPE, BEARD, TONES, HAIRCOL, HAIR, WEAR, DYE } from '../../content/looks.js';
const of = (l, v, d) => l.some(q => q[0] === v) ? v : d ?? l[0][0], nr = (v, n) => Number.isInteger(+v) && +v >= 0 && +v < n ? +v : 0;
/** the same look with everything in it that exists; what does not becomes the first of its kind */
export function tidy(o = {}) {
  const sex = of(SEX, o.sex), shape = {}; for (const [k] of SHAPE) { const v = Math.round(Math.max(-1, Math.min(1, +o.shape?.[k] || 0)) * 10) / 10; if (v) shape[k] = v; }
  return { sex, from: of(FROM, o.from), face: nr(o.face, FACES.length), tone: nr(o.tone, TONES.length), hair: of(HAIR[sex], o.hair), haircol: nr(o.haircol, HAIRCOL.length), wear: of(WEAR[sex], o.wear), top: nr(o.top, DYE.length), low: nr(o.low, DYE.length), beard: sex === 'm' ? of(BEARD, o.beard, '') : '', shape };
}
export const pack = o => { const l = tidy(o); return [l.sex, l.from, l.face, l.tone, l.hair, l.haircol, l.wear, l.top, l.low, l.beard || '-', SHAPE.map(([k]) => String.fromCharCode(107 + Math.round((l.shape[k] || 0) * 10))).join('')].join('.'); };
export const unpack = s => { const [sex, from, face, tone, hair, haircol, wear, top, low, beard, sh = ''] = String(s).slice(0, 120).split('.'); return tidy({ sex, from, face, tone, hair, haircol, wear, top, low, beard, shape: Object.fromEntries(SHAPE.map(([k], i) => [k, ((sh.charCodeAt(i) || 107) - 107) / 10])) }); };
export const isLook = s => typeof s === 'string' && pack(unpack(s)) === s;
/** do two of them look the same from a few steps away? The small things about the face do not count */
export const alike = (a, b) => { const k = s => s.split('.').filter((_, i) => i !== 2 && i !== 10).join('.'); return k(a) === k(b); };
// what is usual: shades of skin and colours of hair to begin with, by where somebody comes from
const USUAL = { us: [[1, 2, 3, 4, 9, 11], [0, 1, 2, 3, 4, 5, 6, 7]], in: [[4, 5, 6, 7, 8, 9], [0, 1]], kr: [[0, 1, 2, 3], [0, 1, 2]] }, one = l => l[Math.floor(Math.random() * l.length)];
/** somebody, never the same: for a player whose look is not in the game any more (online/accounts.mjs). A new character begins as START */
export const anybody = () => { const sex = one(SEX)[0], from = one(FROM)[0], [t, c] = USUAL[from], wear = one(WEAR[sex].slice(0, 13))[0]; return tidy({ sex, from, face: Math.floor(Math.random() * 5), tone: one(t), haircol: one(c), hair: one(HAIR[sex].slice(0, 10))[0], wear, top: Math.floor(Math.random() * DYE.length), low: one([0, 0, 0, 2, 3, 4]) }); };
export const usual = from => ({ tone: { us: 2, in: 6, kr: 1 }[from] ?? 2, haircol: { us: 2 }[from] ?? 0 });
