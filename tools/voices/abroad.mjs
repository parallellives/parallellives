// The list for a place that is not the first city, from the place's own files: talk.js (conversations), lines.js (short remarks, shops, airport), its menus and the lines that stand in the code of its activities.
// city('seoul', { VOICES, ... }) gives what lines.mjs, check.mjs and make.py need. A line that is not there yet is left out and named, so run it again when the files have changed.
import { readFile, readdir } from 'node:fs/promises';
import { KINDS2 } from '../../content/foreign.js';
import { menuOf } from '../../content/menus.js';
import { PLACES } from '../../content/places/index.js';
import { SELF } from '../../content/reactions.js';
import { linesOf, isPair } from '../../src/life/lines.js';
import { cast, deal, airport, sentences, inCode, kindOf } from './cast.mjs';
import { PEOPLE } from '../../content/people.js';
import * as BASE from './miami.mjs';
const ANY = ['f01', 'm03']; // who looks after a shop that has nobody of its own (ANY in content/stock.js): also old men
const ROOT = new URL('../../', import.meta.url);
/** o: { VOICES (moods and work are dealt out here), same: they are voices of the first city, which have its shops already, menus: kinds of content/menus.js that are eaten there, code: files with lines in them, roles: { role: lines }, more: lines anybody who works there may have to say, extra(v, V, i, add, L) } */
export async function city(id, o) {
  const D = (await PLACES[id].load()).default, own = PLACES[id].lines ? await PLACES[id].lines() : {}, L = linesOf(own, D.talk), has = k => D.talk?.[k] || own[k], missing = ['JOBS', 'MOODS', 'TIPS', 'WEATHER_TALK', 'REPLY', 'REACT', 'NAMES'].filter(k => !has(k)), code = await inCode(o.code || []), said = own.SPOKEN || {}, VOICES = deal(o.VOICES, L), ROLES = {}, n = { f: 0, m: 0 };
  // everybody who works in a shop knows the greetings of the place; what belongs to one trade goes to one woman and one man
  const any = Object.keys(VOICES).filter(v => !VOICES[v].you && !VOICES[v].says && !VOICES[v].old), set = (role, lines, av = []) => { const R = ROLES[role] ??= { lines: [], voices: new Set(o.same ? [...BASE.ROLES[role]?.voices || []].filter(v => VOICES[v]) : []) }; R.lines.push(...lines); /* who is a cook in the first city is one here too */ if (av.some(k => PEOPLE[k] && kindOf(k) === 'o')) for (const v in VOICES) if (VOICES[v].old && VOICES[v].g === 'm') R.voices.add(v); if (!R.voices.size || [...R.voices].every(v => VOICES[v].old)) for (const g of ['f', 'm']) { const l = any.filter(v => VOICES[v].g === g); if (l.length) R.voices.add(l[n[g]++ % l.length]); } };
  const A = airport(L, id); if (o.airport !== false) { set('ticket', A.ticket); set('gate', A.gate); } for (const r in o.roles || {}) set(r, o.roles[r]); const S = own.SHOP || D.talk?.SHOP, mine = new Set([...Object.keys(D.talk?.KINDS || {}), ...Object.keys(own.KINDS || {}), ...(S?.keep || []), ...(o.menus || [])]), kinds = o.kinds || Object.keys(L.KINDS).filter(k => mine.has(k) || !(k in KINDS2));
  for (const r in L.STAFF) if (D.talk?.STAFF?.[r] || !S && !o.same) set(r, [...L.STAFF[r].hi, ...L.STAFF[r].thanks, ...L.STAFF[r].bye], ANY);
  for (const k of kinds) { const Q = L.KINDS[k], M = o.menus?.includes(k) && menuOf(k, D); if (S && !mine.has(k)) continue; set(Q.role, [...Q.hi, ...Q.thanks, ...Q.bye, ...(Q.services || []).flatMap(s => s.lines || []), ...(M ? [...M.hi, ...(!M.order ? [] : Array.isArray(M.order) && !isPair(M.order) ? M.order : [M.order]), ...M.here, ...M.thanks] : [])], Q.av || ANY); } const P = L.PASS; if (kinds.includes('bank')) set(L.KINDS.bank.role, [...P.paidIn, ...P.paidOut], ANY); if (kinds.includes('post')) set(L.KINDS.post.role, [...P.noPost, ...P.post], ANY);
  const rest = [...(S ? [...S.hi, ...S.thanks, ...S.bye, ...(S.done || [])] : []), ...code.lines, ...(o.more ? o.more(D.talk, own) : [])]; ROLES['*'] = { lines: rest, voices: new Set(Object.keys(VOICES).filter(v => !VOICES[v].says && !VOICES[v].shop)) }; for (const v in VOICES) VOICES[v].roles = Object.keys(ROLES).filter(r => ROLES[r].voices.has(v)); /* a voice of the first city keeps its shops there */
  // the player's own voices and the television are those of the first city; here they only record what is said nowhere else. packs: what is there already
  for (const v in BASE.VOICES) if (BASE.VOICES[v].you || BASE.VOICES[v].says === 'tv') VOICES[v] ??= { ...BASE.VOICES[v] }; const done = {}; for (const l of BASE.lines()) (done[l.v] ??= new Set()).add(l.t);
  const spots = (D.spots || []).filter(s => L.DROP.includes(s.name) && s.label).map(s => { const [en, own] = s.label.split(' · '); return own ? [own, en] : en; });
  const list = cast({ VOICES, L, ROLES, SELF, SPOKEN: { ...BASE.SPOKEN, ...o.SPOKEN }, said, spots, LIFT: [], few: 1, jobs: o.jobs, on: o.on, lifts: o.lifts, elders: 1, extra: (v, V, i, add) => { if (V.says === 'tv') add('tv', L.PASS.tv, 'reading a television announcement'); o.extra?.(v, V, i, add, L); } }).filter(l => !(VOICES[l.v] && BASE.VOICES[l.v] && done[l.v]?.has(l.t)));
  // what stands in lists the place has not filled yet belongs to the first city and is not recorded
  const skip = new Set(); if (missing.includes('JOBS')) skip.add('job'); if (missing.includes('MOODS')) skip.add('mood'); if (missing.includes('TIPS')) skip.add('tip'); if (missing.includes('WEATHER_TALK')) skip.add('sky'); const out = list.filter(l => !skip.has(l.set));
  return { pack: id, kbps: 16, VOICES, ROLES, L, data: D, own, said, missing, open: code.open, packs: o.packs || [id], kinds, lines: () => out };
}
/** the announcements of an underground: M: assets/places/<id>/metro.json, W: content/places/<id>/metro.js. Every sentence once, in every language it is spoken in */
export async function metro(id, langs = 1) {
  const M = JSON.parse(await readFile(new URL(`assets/places/${id}/metro.json`, ROOT), 'utf8')), W = Object.values(await import(`../../content/places/${id}/metro.js`)).find(q => q?.say?.next) , S = W.say, out = new Set(), add = l => { if (typeof l === 'string') return out.add(l); for (const x of l.slice(0, langs)) for (const s of sentences(x)) out.add(s); }, at = M.st.map(() => []); M.lines.forEach(L => L.st.forEach(i => { if (!at[i].includes(L)) at[i].push(L); }));
  M.lines.forEach(L => { for (const i of new Set(L.st)) add(S.next(M.st[i], at[i].filter(q => q !== L))); for (const i of [L.st[0], L.st.at(-1)]) { add(S.end(M.st[i])); add(S.come(M.st[i].n)); } }); add(S.doors); return [...out];
}
export const files = async dir => (await readdir(new URL(dir, ROOT)).catch(() => [])).filter(f => f.endsWith('.js')).map(f => dir + f);
