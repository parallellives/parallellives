// Who records what. cast() takes the voices of a place and the lists of what is said there (linesOf in src/life/lines.js) and gives every line to the voices that may have to say it.
// A file per place (miami.mjs, seoul.mjs, bengaluru.mjs, island.mjs) says which voices there are; the lines come from the game's own files, so the list can be made again whenever they change.
import { readFile } from 'node:fs/promises';
import { ASKED } from '../../content/reactions.js';
import { MENU } from '../../content/company.js';
import { PEOPLE } from '../../content/people.js';
import { PLACES } from '../../content/places/index.js';
import { AIRPORTS, fare } from '../../content/airports.js';
import { CAPTAIN } from '../../content/flight.js';
import { jobsFor } from '../../src/life/who.js';
import { isList, isPair, spoken, shown, put, change, langOf, cut } from '../../src/life/lines.js';
import { keyOf } from '../../src/voice.js';
export const take = (l, n, i) => l.length <= n ? l : Array.from({ length: n }, (_, k) => l[(i + k * Math.max(1, Math.floor(l.length / n))) % l.length]).filter((x, k, a) => a.indexOf(x) === k), part = (l, i, n) => l.filter((_, k) => k % n === i);
/** deals the moods and the work of a place out to its voices: V: { id: { g, old, ... } } */
export function deal(V, L) { const mood = L.MOODS.map(m => m.id), half = Math.ceil(mood.length / 2), by = {}; for (const v in V) if (!V[v].you && !V[v].says && !V[v].shop) (by[V[v].g + (V[v].old ? 'o' : '')] ??= []).push(V[v]); for (const k in by) { const l = by[k], jobs = jobsFor(k.length > 1, L.JOBS).map(j => j.id), n = l.length > 1 ? Math.ceil(l.length / 2) : 1; l.forEach((q, i) => { const s = i < n ? 0 : 1, m = s ? l.length - n : n; q.moods ??= l.length > 1 ? s ? mood.slice(half) : mood.slice(0, half) : mood; q.jobs ??= part(jobs, s ? i - n : i, m); }); } return V; }
export const kindOf = av => PEOPLE[av].tags.includes('old') ? 'o' : PEOPLE[av].g;
const ROOT = new URL('../../', import.meta.url);
/** what is said in code: every sentence that stands between quotes inside say(...), speak(...), they(...); you: what the player says. Sentences with ${...} cannot be recorded and are reported */
export async function inCode(files) {
  const out = [], open = [], you = []; for (const f of files) { const s = await readFile(new URL(f, ROOT), 'utf8').catch(() => ''); for (const m of s.matchAll(/\b(?:say|speak|they)\(/g)) { let i = m.index + m[0].length, d = 1, q = null, a = i; for (; i < s.length && d; i++) { const c = s[i]; if (q) { if (c === '\\') i++; else if (c === q) q = null; } else if (c === "'" || c === '`' || c === '"') q = c; else if ('([{'.includes(c)) d++; else if (')]}'.includes(c)) d--; }
    const me = /'You'/.test(s.slice(a, i - 1)); for (const t of s.slice(a, i - 1).matchAll(/'((?:[^'\\\n]|\\.)*)'|`((?:[^`\\]|\\.)*)`/g)) { const x = (t[1] ?? t[2]).replace(/\\(.)/g, '$1'); if (!/^[\p{Lu}\p{Lo}].*[.!?…]$/u.test(x)) continue; (x.includes('${') ? open : me ? you : out).push(x); } } }
  return { lines: [...new Set(out)], you: [...new Set(you)], open: [...new Set(open)] };
}
/** a line cut into its sentences; src/voice.js puts them together again */
export const sentences = l => { const a = cut(spoken(l)), b = cut(shown(l)); return a.map((x, i) => isPair(l) ? [x, a.length === b.length ? b[i] : shown(l)] : x); };
/** the ticket counter and the gate of a place */
export function airport(L, here) { const F = L.FLIGHT, to = Object.keys(AIRPORTS).filter(k => k !== here), T = (k, id, n, long) => put(F[k], { to: F.names[id] || PLACES[id].name, n: F.count[n], long: F.long[long] || long }); return { ticket: [...F.hello, ...F.bye, ...F.none, F.card, ...to.map(k => T('again', k)), ...to.flatMap(k => F.count.flatMap((_, n) => sentences(T('sold', k, n, fare(here, k)[1]))))], gate: [...to.map(k => T('gate', k)), F.need] }; }
/** everything the captain can say, sentence by sentence */
export const captain = () => [...CAPTAIN.up, ...new Set([...[9, 14, 20].flatMap(h => Object.keys(AIRPORTS).flatMap(k => sentences(CAPTAIN.welcome(h, PLACES[k].name)))), ...Array.from({ length: 48 }, (_, i) => sentences(CAPTAIN.down(PLACES.seoul.name, i / 2, 20))).flat(), ...Object.keys(AIRPORTS).flatMap(k => sentences(CAPTAIN.down(PLACES[k].name, 12, 20))), ...Array.from({ length: 44 }, (_, i) => sentences(CAPTAIN.down('', 12, i))[2])])];
const HOW = { cheerful: 'cheerful and friendly', calm: 'calm and relaxed', tired: 'tired, slow', dry: 'dry, deadpan', busy: 'hurried, a bit distracted', chatty: 'chatty, delighted' };
/** o: { VOICES, L: the lists, ROLES: { role: { lines, voices } }, SPOKEN: what is said differently from how it is written, said: ditto by text in another language (data.lines.SPOKEN),
    jobs: how many answers to 'What do you do?' a voice has for each job, if not all; on: how many lines about their work they go on with (2 with few), few: fewer lines for each voice (a place with a lot of jobs), and names cut from what follows them; spots: how passengers name the places, extra(v, V, i, add): more lines for a voice, has(v, key): recorded already in another pack, lifts: false if nobody rides along there, elders: old women do too } */
/** whoever has only lines in a second language of the place gets the shortest one in the first language too: the second model is less reliable, and nobody should fall silent */
const also = (l, got) => { const rest = l.filter(t => !isPair(t)); return got.some(t => !isPair(t)) || !rest.length ? got : [...got, rest.reduce((a, b) => b.length < a.length ? b : a)]; };
export function cast(o) {
  const { VOICES, L, ROLES, SPOKEN = {}, said = {}, spots = [], has } = o, { JOBS, MOODS, TIPS, WEATHER_TALK, ASK, REPLY, SAY, FEEL, CROSS, REACT, PASS, NAMES, OUT } = L, out = [], ids = Object.keys(VOICES), names = [...NAMES.f, ...NAMES.m], SELF = o.SELF;
  ids.forEach((v, i) => {
    const V = VOICES[v], mood = V.moods?.length < MOODS.length ? V.moods : null, tone = V.temper === 'hot' ? 'natural, lively' : 'natural', own = !V.you && !V.says, add = (set, l, how = tone, loud = 1) => { for (const t of isList(l) ? l.flatMap(q => isList(q) ? q : [q]) : [l]) { if (t === undefined) continue; const x = own && said[t] || spoken(t); out.push({ v, set, t: x, en: shown(t), say: SPOKEN[x] ?? x, how, loud, lang: langOf(x) }); } };
    const react = (L, part) => { for (const k in L) { const r = L[k]; add('react:' + k, part(r, i), r.how, r.loud); } }; o.extra?.(v, V, i, add); if (V.says) return; if (V.shop) { for (const r of V.roles || []) add('role', ROLES[r].lines); return add('mood', take(L.DAYS, 2, i)); } /* stands in a shop, that is all */
    if (V.you) {
      add('ask', [...ASK.day, ...ASK.work, ...ASK.more, ...ASK.tip, ...ASK.sky, ...ASK.like, ...ASK.bye, ASKED.going, ASKED.business], 'friendly, curious'); add('nice', names.map(n => put(ASK.nice[0], { name: shown(n) })), 'friendly');
      add('company', [...SAY.invite, ...OUT.map(o => o.t), MENU.where, MENU.drive, MENU.out, MENU.bye, MENU.chat], 'friendly'); add('offer', [...SAY.offer, ...SAY.offerBike, ...SAY.cancel, ...(o.LIFT || [])], 'calling out of a car window, friendly', 2); return react(SELF, r => r.any); }
    for (const m of V.moods) { const M = MOODS.find(q => q.id === m); add('mood', mood ? [...M.hi, ...M.day, ...M.bye] : [...take(M.hi, 2, i), ...take(M.day, 1, i), ...take(M.bye, 1, i)], M.how || HOW[m] || tone); }
    for (const j of V.jobs) { const J = JOBS.find(q => q.id === j); add('job', [...(o.jobs ? [...take(J.work, o.jobs, i), ...J.work.filter(isPair)] : J.work), ...(o.few ? take(J.more, o.on || 2, i) : J.more)]); }
    add('name', also(REPLY.name, [REPLY.name[i % REPLY.name.length]]).flatMap(t => NAMES[V.g].flatMap(n => { const l = put(t, { name: n }); return o.few ? sentences(l) : [l]; })), 'friendly, introducing themselves');
    { const l = TIPS.filter((t, k) => (k + i) % 2 === 0 || t.at === 'tram' || t.at === 'club'); for (let h = 0; h < 24; h++) { const at = t => h >= t.when[0] && h < t.when[1] || h + 24 < t.when[1]; if (!l.some(at)) { const t = TIPS.find(at); if (t) l.push(t); } } /* something for every hour */ add('tip', l.map(t => t.t), 'recommending a favourite place'); } for (const k in WEATHER_TALK) add('sky', also(WEATHER_TALK[k], take(WEATHER_TALK[k], 1, i))); add('like', take(REPLY.like, 2, i), 'flattered, laughing a little'); add('again', take(REPLY.again.filter(t => !spoken(t).includes('{me}')).concat(REPLY.again.some(t => t === '{me}, isn’t it? Hello again.') ? 'Hello again!' : []), 2, i), 'pleased to see somebody again'); add('night', take(REPLY.night, 1, i)); add('rain', REPLY.rain);
    add('hello', take(PASS.hello, 2, i), 'greeting somebody across the street', 2); add('door', take(PASS.door, 2, i), 'opening the front door'); add('flowers', take(PASS.flowers, 1, i), 'surprised and happy'); for (const g of PASS.gift) add('gift', take(g, 1, i), 'surprised and happy'); if (V.g === 'm' && !V.old) add('busker', take(PASS.busker, 1, i));
    add('helper', take(PASS.helper, 1, i)); add('past', take(PASS.past, 2, i)); add('out', also(PASS.out, take(PASS.out, 1, i)), 'cheerful');
    if (V.roles.length) { for (const r of V.roles) add('role', ROLES[r].lines); add('price', take(PASS.price, 6, i)); add('leaving', take(CROSS.leaving, 1, i), 'calling after somebody, alarmed', 3); add('thief', take(CROSS.thief, 2, i), 'shouting, furious', 3); add('owes', take(CROSS.owes, 1, i), 'annoyed'); add('settled', take(CROSS.settled, 1, i)); add('till', take(CROSS.till, 1, i), 'terrified, voice trembling', 2); add('back', take(CROSS.back, 1, i), 'dry'); }
    if (V.g === 'f' && (!V.old || o.elders) && o.lifts !== false) { const C = { fast: ['alarmed', 2], crash: ['shocked, annoyed', 2], enough: ['angry, firm', 2], angry: ['furious', 3], thrown: ['screaming, outraged', 3], horror: ['horrified, screaming', 3], chatBike: ['shouting over the wind, thrilled', 3] }, mine = new Set(['offer', 'offerBike', 'invite', 'cancel']); for (const k in SAY) if (!mine.has(k)) { const [h, l] = C[k] || ['friendly, in a car']; if (k === 'dest') add('dest', spots.map(s => change(put(SAY.dest[i % 2], { to: s }), x => x.replace(/^the /, 'The '))), 'friendly, in a car'); else add('company', take(SAY[k], k === 'chat' ? 5 : 2, i), h, l); }
      for (const q of OUT) add('company', [...take(q.yes, 1, i), ...take(q.there, 1, i), ...q.end], 'happy'); for (const k in FEEL) add('company', take(FEEL[k], 1, i)); }
    react(REACT, (r, i) => { const mild = V.temper === 'mild', hot = V.temper === 'hot', big = r.any.length > 9; return [...take(r.any, big ? 5 : hot ? 2 : 3, i), ...(mild ? take(r.mild, 2, i) : []), ...(hot ? take(r.hot, big ? 2 : 3, i) : V.temper === 'mid' ? take(r.hot, 1, i) : [])]; });
  });
  const seen = new Set(); return out.filter(l => { const k = l.v + '|' + l.t; if (seen.has(k) || has?.(l.v, keyOf(l.t))) return false; seen.add(k); return true; });
}
