// The voices of Seoul. `node tools/voices/lines.mjs seoul out.json`. Who records what: abroad.mjs and cast.mjs; the lines: content/places/seoul/talk.js and lines.js, content/menus.js, the underground's metro.js.
// Invented people; never name or describe a real one.
import { city, metro, files } from './abroad.mjs';
const K = 'native Korean speaker from Seoul, conversational';
const VOICES = {
  sw1: { f0: [215, 260], g: 'f', temper: 'mild', look: `A woman in her early twenties, bright clear voice, quick and friendly, ${K}` }, sw2: { f0: [180, 215], g: 'f', temper: 'mid', look: `A woman in her late thirties, warm low voice, calm and kind, ${K}` },
  sw3: { f0: [195, 235], g: 'f', temper: 'hot', look: `A woman of about thirty, crisp lively voice, direct, ${K}` }, sw4: { f0: [170, 205], g: 'f', temper: 'mid', look: `A woman of about fifty, slightly husky strong voice, like the owner of a small restaurant, ${K}` },
  sm1: { f0: [125, 160], g: 'm', temper: 'mild', look: `A man in his mid twenties, soft polite tenor voice, ${K}` }, sm2: { f0: [90, 120], g: 'm', temper: 'mid', look: `A man of about forty, deep steady voice, a little tired, office worker, ${K}` },
  sm3: { f0: [115, 150], g: 'm', temper: 'hot', look: `A man of about thirty, energetic fast voice, ${K}` }, sm4: { f0: [95, 130], g: 'm', temper: 'mid', look: `A man in his fifties, rough friendly voice, like a market seller, ${K}` },
  so1: { f0: [165, 215], g: 'f', old: 1, temper: 'mild', look: `A woman of about seventy, thin warm voice, slow and kind grandmother, ${K}` }, so2: { f0: [95, 140], g: 'm', old: 1, temper: 'hot', look: `A man of about seventy, dry raspy voice, slow, a bit grumpy, ${K}` },
  metro: { f0: [190, 235], g: 'f', says: 'metro', look: 'A woman of about thirty-five, clear neutral announcer voice, even and polite, standard Korean, station announcement' },
};
const stops = await metro('seoul'), REMARKS = (await import('../../content/places/seoul/talk.js')).METRO || [];
const P = await city('seoul', { VOICES, menus: ['kbbq', 'kstew', 'chicken', 'coffee', 'kconv'], code: ['content/activities/dine.js', ...await files('content/activities/seoul/')], extra: (v, V, i, add) => { if (V.says === 'metro') add('metro', stops, 'clear announcement in an underground train, even and polite'); else if (!V.you) add('metro', REMARKS.filter((_, k) => (k + i) % 3 === 0), 'to somebody on the platform'); } });
export const { pack, kbps, ROLES, L, data, own, said, missing, open, packs, lines } = P; export { VOICES };
