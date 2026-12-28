// The voices of this city: who there is, what they sound like, and which shops they look after. `node lines.mjs miami` turns this into the list for make.py; who records what: cast.mjs.
// A line is found again by its text (keyOf in src/voice.js), so what is heard is always what is on the screen.
import { PEOPLE } from '../../content/people.js';
import { KINDS2 } from '../../content/foreign.js';
import { SELF } from '../../content/reactions.js';
import { jobsFor } from '../../src/life/who.js';
import { linesOf } from '../../src/life/lines.js';
import { spots } from './places.mjs';
import { cast, kindOf, airport, captain, inCode } from './cast.mjs';
export const L = linesOf(), { STAFF, KINDS, PASS } = L;
export const pack = 'miami', kbps = 16;
// f0: the pitch it should have, in Hz; look: the description the voice is designed from (invented people; never name or describe a real one). temper: mild never swears, mid now and then, hot often.
const A = ['cheerful', 'calm', 'chatty'], B = ['tired', 'dry', 'busy'], ALL = [...A, ...B], young = jobsFor(false).map(j => j.id), aged = jobsFor(true).map(j => j.id);
const part = (l, i, n) => l.filter((_, k) => k % n === i);
export const VOICES = {
  w1: { f0: [205, 245], g: 'f', temper: 'mild', moods: A, jobs: part(young, 0, 3), look: 'A woman in her early twenties, bright and friendly voice, light and clear, natural American accent, conversational' },
  w2: { f0: [170, 200], g: 'f', temper: 'mid', moods: A, jobs: part(young, 1, 3), look: 'A woman in her late thirties, warm alto voice, relaxed and kind, natural American accent, conversational' },
  w3: { f0: [180, 215], g: 'f', temper: 'hot', moods: A, jobs: part(young, 2, 3), look: 'A woman of about thirty, husky lively voice, talkative and cheeky, natural American accent, conversational' },
  w4: { f0: [145, 175], g: 'f', temper: 'hot', moods: B, jobs: part(young, 0, 3), look: 'A woman in her forties, low dry voice, a little tired and sarcastic, natural American accent, conversational' },
  w5: { f0: [190, 220], g: 'f', temper: 'mid', moods: B, jobs: part(young, 1, 3), look: 'A woman of about thirty-five, crisp clear voice, brisk and professional, natural American accent, conversational' },
  w6: { f0: [165, 200], g: 'f', temper: 'mild', moods: B, jobs: part(young, 2, 3), look: 'A woman of about fifty, soft slightly raspy voice, patient, light British accent, conversational' },
  m1: { f0: [130, 165], g: 'm', temper: 'mild', moods: A, jobs: part(young, 0, 3), look: 'A man in his mid twenties, friendly light tenor voice, open and polite, natural American accent, conversational' },
  m2: { f0: [80, 105], g: 'm', temper: 'mid', moods: A, jobs: part(young, 1, 3), look: 'A man of about forty, deep warm baritone voice, easygoing, natural American accent, conversational' },
  m3: { f0: [120, 150], g: 'm', temper: 'hot', moods: A, jobs: part(young, 2, 3), look: 'A man of about thirty, medium low baritone voice, playful and quick, natural American accent, conversational' },
  m4: { f0: [85, 115], g: 'm', temper: 'hot', moods: B, jobs: part(young, 0, 3), look: 'A man of about fifty, gravelly rough voice, blunt and tired, natural American accent, conversational' },
  m5: { f0: [100, 130], g: 'm', temper: 'mild', moods: B, jobs: part(young, 1, 3), look: 'A man in his late thirties, calm clear voice, dry and precise, light British accent, conversational' },
  m6: { f0: [110, 140], g: 'm', temper: 'mid', moods: B, jobs: part(young, 2, 3), look: 'A man in his late twenties, laid-back slightly nasal voice, a bit bored, natural American accent, conversational' },
  o1: { f0: [115, 165], g: 'm', old: 1, temper: 'mild', moods: ALL, jobs: part(aged, 0, 2), look: 'An elderly man of about seventy, gentle thin voice, slow and kind, natural American accent, conversational' },
  o2: { f0: [80, 115], g: 'm', old: 1, temper: 'hot', moods: ALL, jobs: part(aged, 1, 2), look: 'An elderly man in his late sixties, gruff deep raspy voice, grumpy but funny, natural American accent, conversational' },
  // you: the player's character, and the other players
  y1: { f0: [185, 215], g: 'f', you: 1, look: 'A woman of about twenty-eight, confident natural voice, medium pitch, American accent, conversational' },
  y2: { f0: [155, 185], g: 'f', you: 1, look: 'A woman in her early thirties, lower smooth voice, cool and calm, American accent, conversational' },
  y3: { f0: [105, 130], g: 'm', you: 1, look: 'A man of about thirty, confident natural voice, medium pitch, American accent, conversational' },
  y4: { f0: [85, 110], g: 'm', you: 1, look: 'A man in his mid thirties, low slightly rough voice, cool and calm, American accent, conversational' },
  tv: { f0: [90, 130], g: 'm', says: 'tv', look: 'A middle-aged man, polished television announcer voice, dry and serious, American accent' },
  captain: { f0: [85, 120], g: 'm', says: 'captain', look: 'A man of about fifty, airline captain, calm low voice, unhurried and reassuring, neutral accent' },
};
// which shops and counters a voice looks after is dealt out here, so that every job in a shop can be done by each kind of body that may stand there
const ANY = ['f01', 'm01', 'm03'], staffAv = { barista: ['fc1'], shopkeeper: ['f13'], 'shop assistant': ['f14'], 'arcade attendant': ['m17'], bartender: ['m18'], vendor: ['md1'], DJ: ['m17'] };
const OWNER = { pizza: 'm12', takeaway: 'm11', tacos: 'f07', butcher: 'md1', salon: 'f03', jeweller: 'fb1', tailor: 'm13', hardware: 'm03', barber: 'm09', noodles: 'f13' };
export const ROLES = {}; // role: { lines, voices }
{ const n = { f: 0, m: 0, o: 0 }, set = (role, lines, avs) => { const R = ROLES[role] ??= { lines: [], voices: new Set(), kinds: new Set() }; R.lines.push(...lines); for (const k of new Set(avs.map(kindOf))) if (!R.kinds.has(k)) { R.kinds.add(k); const l = Object.keys(VOICES).filter(v => !VOICES[v].you && !VOICES[v].says && (k === 'o' ? VOICES[v].old : !VOICES[v].old && VOICES[v].g === k)); R.voices.add(l[n[k]++ % l.length]); } };
  for (const r in staffAv) set(r, [...STAFF[r].hi, ...STAFF[r].thanks, ...STAFF[r].bye], staffAv[r]);
  { const A = airport(L, 'miami'); set('ticket', A.ticket, ['fb1']); set('gate', A.gate, ['fb2']); }
  for (const k in KINDS) { if (k in KINDS2) continue; /* only abroad */ const Q = KINDS[k], own = OWNER[k] ? [OWNER[k]] : [], extra = k === 'bank' ? [...PASS.paidIn, ...PASS.paidOut] : k === 'post' ? [...PASS.noPost, ...PASS.post] : []; set(Q.role, [...Q.hi, ...Q.thanks, ...Q.bye, ...(Q.services || []).flatMap(s => s.lines || []), ...extra], [...(Q.av || ANY), ...own].filter(a => PEOPLE[a])); } }
for (const v in VOICES) VOICES[v].roles = Object.keys(ROLES).filter(r => ROLES[r].voices.has(v));
const LIFT = ['Need a ride? There’s room on the back.', 'All aboard! Plenty of seats.', 'Need a lift? Hop in, all of you.', 'Need a lift? Hop in.']; // from src/net/lift.js
// what has to be said differently from how it is written
export const SPOKEN = { 'You’ve got a nerve. You owe me ${n}.': 'You’ve got a nerve. You owe me money.', 'Oh, it’s you. ${n}, please. Then we can talk.': 'Oh, it’s you. Money first, please. Then we can talk.', 'I remember you. That’ll be ${n} from last time.': 'I remember you. You still owe me from last time.', 'Weather: “some”.': 'Weather. Some.', '{me}, isn’t it? Hello again.': 'Hello again!' };
const EN = [...'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ')], TENS = ['', '', 'twenty', 'thirty', 'forty'], word = n => n < 20 ? EN[n] : TENS[n / 10 | 0] + (n % 10 ? '-' + EN[n % 10] : '');
const mine = (await inCode(['content/activities/dine.js', 'content/activities/around.js', 'content/activities/food.js'])).you;
const extra = (v, V, i, add) => { if (V.you) add('you', mine); if (V.says === 'tv') add('tv', PASS.tv, 'reading a television announcement'); if (V.says === 'captain') add('captain', captain(), 'calm announcement over the loudspeaker of a plane'); };
export const lines = () => cast({ VOICES, L, ROLES, SPOKEN, spots, SELF, LIFT, extra }).map(l => ({ ...l, say: l.say.replace(/\b(\d+)(?= (degrees?|tickets)\b)/g, (_, n) => word(+n)).replace('Gate 1,', 'Gate one,') }));
