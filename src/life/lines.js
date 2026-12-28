// What people say depends on where you are. The lists in content/dialogue.js, content/reactions.js, content/company.js and content/stock.js belong to the first city; when you go somewhere else,
// setLines() puts that place's own lines into the same lists (and the first city's back when you return), so everything that reads them needs to know nothing about places.
// A place brings them as `talk` in content/places/<id>.js (conversations) and in content/places/<id>/lines.js (short remarks, shops, airport), under the same names: JOBS, MOODS, TIPS, WEATHER_TALK, ASK, REPLY, STAFF, NAMES, REACT, PASS, SAY, FEEL, OUT, DROP, CROSS, KINDS, FLIGHT; and STREET (what is said in passing), SPELT (names in the letters of the place, for sentences spoken in its language), SHOP (hi, thanks, bye, done: what every shopkeeper says whose shop has no lines of its own; keep: kinds that keep theirs).
// What it leaves out stays as it is. SPOKEN: { 'English text': 'the same in the language of the place' }, for lines that are written in English elsewhere, such as menus.
// A line is 'English text', or a pair ['안녕하세요!', 'Hello!']: the first is spoken, the second is on the screen. Which language it is follows from the letters.
import * as D from '../../content/dialogue.js';
import * as R from '../../content/reactions.js';
import { SAY, FEEL, OUT, DROP } from '../../content/company.js';
import { KINDS, CROSS } from '../../content/stock.js';
import { NAMES } from '../../content/people.js';
import { FLIGHT } from '../../content/flight.js';
const OTHER = /[\u0900-\u097f\u0b80-\u0bff\u0c80-\u0cff\u1100-\u11ff\uac00-\ud7af]/;
export const isPair = l => Array.isArray(l) && l.length === 2 && typeof l[0] === 'string' && typeof l[1] === 'string' && OTHER.test(l[0]);
export const spoken = l => isPair(l) ? l[0] : l, shown = l => isPair(l) ? l[1] : l, isList = l => Array.isArray(l) && !isPair(l);
/** put values into {marks}; a value may be a pair itself */
export const put = (l, v) => isList(l) ? l.map(q => put(q, v)) : change(l, (x, i) => x.replace(/\{(\w+)\}/g, (m, k) => v[k] === undefined ? m : isPair(v[k]) ? v[k][i] : v[k]));
/** the same change to both halves of a line; f(text, 0 for what is spoken or 1 for what is shown) */
export const change = (l, f) => isPair(l) ? [f(l[0], 0), f(l[1], 1)] : f(l, 1);
/** a text cut into its sentences, each of which may have a recording of its own; initials (J.P. Nagar) do not end one */
export const cut = t => String(t).split(/(?<=[.!?…।])(?<!(?:^|[\s.])\p{L}\p{M}*\.)\s+/u);
/** the language of a line, from its letters */
export const langOf = l => { const t = spoken(l); return /[\u1100-\u11ff\uac00-\ud7af]/.test(t) ? 'ko' : /[\u0c80-\u0cff]/.test(t) ? 'kn' : /[\u0900-\u097f]/.test(t) ? 'hi' : /[\u0b80-\u0bff]/.test(t) ? 'ta' : 'en'; };
export const TABLES = { JOBS: D.JOBS, MOODS: D.MOODS, TIPS: D.TIPS, WEATHER_TALK: D.WEATHER_TALK, ASK: D.ASK, REPLY: D.REPLY, STAFF: D.STAFF, DAYS: D.DAYS, REACT: R.REACT, PASS: R.PASS, SAY, FEEL, OUT, DROP, CROSS, KINDS, NAMES, FLIGHT };
const DEEP = new Set(['REACT', 'KINDS', 'STAFF']), copy = t => Array.isArray(t) ? [...t] : { ...t }, HOME = Object.fromEntries(Object.entries(TABLES).map(([k, t]) => [k, copy(t)]));
/** the lists of a place: the first city's with what the place says differently. Changes nothing */
export function linesOf(...own) {
  const L = {}; for (const k in HOME) { let t = copy(HOME[k]); for (const o of own) { const n = o?.[k]; if (!n) continue; if (Array.isArray(t)) t = [...n]; else for (const q in n) t[q] = DEEP.has(k) && t[q] ? { ...t[q], ...n[q] } : n[q]; } L[k] = t; }
  for (const o of own) if (o?.SPELT) for (const g of ['f', 'm']) L.NAMES[g] = L.NAMES[g].map(n => o.SPELT[n] ? [o.SPELT[n], n] : n);
  // every shop that has nothing of its own to say uses the greetings of the place
  for (const o of own) if (o?.SHOP) { const own_ = new Set([...own.flatMap(q => Object.keys(q?.KINDS || {})), ...(o.SHOP.keep || [])]), { keep, done, ...shop } = o.SHOP; for (const k in L.KINDS) if (!own_.has(k)) L.KINDS[k] = { ...L.KINDS[k], ...shop, services: (L.KINDS[k].services || []).map(s => s.lines ? { ...s, lines: done || s.lines } : s) }; for (const k in L.STAFF) if (!own.some(q => q?.STAFF?.[k])) L.STAFF[k] = { ...L.STAFF[k], ...shop }; }
  for (const o of own) { if (o?.STREET) L.REACT.chatter = { ...L.REACT.chatter, any: o.STREET, mild: [], hot: [] }; for (const k of ['bump', 'brake']) if (o?.REPLY?.[k] && !own.some(q => q?.REACT?.[k])) L.REACT[k] = { ...L.REACT[k], any: o.REPLY[k], mild: [] }; }
  const said = Object.assign({}, ...own.map(o => o?.SPOKEN || {})), tr = x => typeof x === 'string' ? said[x] ? [said[x], x] : x : isPair(x) || !x || typeof x !== 'object' ? x : Array.isArray(x) ? x.map(tr) : Object.fromEntries(Object.entries(x).map(([k, v]) => [k, tr(v)])); if (Object.keys(said).length) for (const k in L) L[k] = tr(L[k]);
  if (own.some(o => o?.MOODS)) L.DAYS = L.MOODS.flatMap(m => m.day); return L;
}
export function setLines(...own) { const L = linesOf(...own); for (const k in TABLES) { const t = TABLES[k], n = L[k]; if (Array.isArray(t)) t.splice(0, t.length, ...n); else { for (const q in t) if (!(q in n)) delete t[q]; Object.assign(t, n); } } }
