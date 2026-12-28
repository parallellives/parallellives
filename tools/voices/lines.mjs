// node tools/voices/lines.mjs miami|seoul|bengaluru|island [out.json]: the list of everything there is to record, for make.py. Without a file it prints how much there is.
import { writeFile } from 'node:fs/promises';
import { keyOf } from '../../src/voice.js';
const [name, out] = process.argv.slice(2), P = await import(`./${name}.mjs`), L = [], by = {}, sets = {};
const plain = t => t.replace(/[’‘]/g, "'").replace(/[“”]/g, '').replace(/…/g, '...').replace(/\s+\.\.\./g, '...').replace(/\bSt\. /g, 'Saint ').replace(/ & /g, ' and ').replace(/\$(\d+)/g, (_, n) => `${n} dollars`);
// numbers as they are read in Korean and Kannada: line 3 is 삼호선
const KO = '영일이삼사오육칠팔구', local = { ko: t => t.replace(/(\d)\.(\d)(\d)/g, (_, a, b, c) => KO[a] + (b === '1' ? '일' : KO[b]) + KO[c]).replace(/\d(?=호선|가|번|동|단지)/g, d => KO[d]), kn: t => t.replace('4ನೇ', 'ನಾಲ್ಕನೇ') };
const words = t => t.toLowerCase().replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ').trim();
for (const l of P.lines()) { l.key = keyOf(l.t); l.say = (local[l.lang] || (t => t))(plain(l.say)); const s = l.say.length / ({ ko: 6.5 }[l.lang] || 14.5) + .25, k = l.v + l.key; if (by[k]) { if (words(by[k]) !== words(l.say)) throw Error(`two lines with one key: ${by[k]} / ${l.say}`); continue; } by[k] = l.say; L.push(l); /* the same words with another full stop are one recording */ const S = sets[l.set.split(':')[0]] ??= [0, 0]; S[0]++; S[1] += s; }
const total = Object.values(sets).reduce((a, s) => a + s[1], 0); console.error(Object.entries(sets).map(([k, s]) => `${k.padEnd(9)}${String(s[0]).padStart(5)}  ${s[1].toFixed(0)} s`).join('\n')); console.error(`${L.length} clips, ${Object.keys(P.VOICES).length} voices, about ${(total / 60).toFixed(0)} minutes, about ${(total * P.kbps / 8000 + L.length * .00025).toFixed(1)} MB`);
const langs = {}; for (const l of L) langs[l.lang] = (langs[l.lang] || 0) + 1; console.error('languages: ' + Object.entries(langs).map(q => q.join(' ')).join(', ')); if (P.missing?.length) console.error('NOT WRITTEN YET, so not in the list: ' + P.missing.join(', ')); if (P.open?.length) console.error('put together while playing, so nobody can record them: ' + P.open.join(' | '));
const gap = L.filter(l => /[{}$₩₹]/.test(l.say)); if (gap.length) throw Error('would be read out with a gap or a sign in it: ' + [...new Set(gap.map(l => l.say))].slice(0, 5).join(' | '));
const num = L.filter(l => l.lang !== 'en' && /\d/.test(l.say)); if (num.length) console.error('numbers to be written out in words: ' + num.slice(0, 5).map(l => l.say).join(' | '));
if (out) await writeFile(out, JSON.stringify({ pack: P.pack, kbps: P.kbps, voices: P.VOICES, lines: L }, null, 1));
