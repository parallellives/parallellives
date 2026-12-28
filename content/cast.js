// The people of the other cities. Each is loaded only where they live (travel.js loads what a place lists under people); how they were made: tools/people/cities, from what: SOURCES.md.
//  id: <place>/<sex and age>; files assets/people/<id>.bin, _c.webp, _n.webp, _h.webp
//  sex, age, place, job (the job group), jobs (which jobs of content/places/<place>/talk.js fit them), look (what they wear, in words), s: how tall they are beside the source figure (1.82 m, 1.75 m)
//  share: how often they are seen; hours [from, to]: when mostly; at: only near spots of this kind (palace); till: which counters they may stand behind: shop, cafe (cooks and waiters too), market, desk (reception, tickets, bank), young (records, sport, tattoos), style (hair, clothes, jewels); wheel: may drive a taxi or a bus; helm: wears a helmet, so rides and does not drive; pack: something on their back, so not in a car or on a chair with a back; likes: seen more in this part of the city (ZONES, LIKES); dye: their cloth comes in several colours; hat: a cap or helmet that stays on
// They are not listed when somebody goes through PEOPLE with for...in, so nothing in the first city meets or loads them.
import { PEOPLE } from './people.js';
import { RESIDENTS } from './residents.js';
import { unpack } from '../src/core/look.js';
// cloth in other colours. from: what it has in the picture (the middle of it, measured), to: the others, as they should look; borders, prints and skin of another hue stay. near: how close a hue counts as the same;
// all: the clothes of the figure itself (without it only what was added to it: a sari, a skirt); light: only what is not much darker than from (a pale shirt over grey trousers). Who wears what goes by the person (people.js)
const rgb = h => [0, 2, 4].map(k => parseInt(h.slice(k, k + 2), 16) / 255), dye = (from, to, o = {}) => ({ from: rgb(from), near: .13, ...o, to: [[0, 0, 0], ...to.split(' ').map(h => rgb(h).map(v => -v))] });
const P = (place, sex, age, job, jobs, tall, share, label, o = {}) => ({ g: sex, sex, age, place, job, jobs: jobs.split(' '), s: Math.round(tall / (sex === 'm' ? 1.82 : 1.75) * 1000) / 1000, share, label, look: label, hair: 1, tint: 0, tags: [job === 'office' ? 'office' : job === 'night' ? 'night' : 'casual', 'casual', age > 57 ? 'old' : age < 24 ? 'young' : 'grown', job === 'guard' ? 'guard' : 0, job === 'shop' ? 'vendor' : 0, job === 'office' && sex === 'f' ? 'reception' : 0].filter((t, i, a) => t && a.indexOf(t) === i), ...o });
export const CAST = {
  'seoul/f17': P('seoul', 'f', 17, 'student', 'student exam', 1.60, .8, 'School uniform: navy blazer, tartan skirt, backpack', { pack: 1, hours: [7, 23] }),
  'seoul/m18': P('seoul', 'm', 18, 'student', 'student exam', 1.75, .9, 'Long black padded coat, white trainers', { hours: [7, 24] }),
  'seoul/f21': P('seoul', 'f', 21, 'student', 'student', 1.62, 1, 'University jacket and jeans', { till: 'shop cafe young', dye: dye('172139', '3a1c22 1f3a2e 2c2c30', { all: 1, near: .09 }) }),
  'seoul/f22': P('seoul', 'f', 22, 'young', 'student musician clothes photographer', 1.63, 1, 'Lilac hoodie, shorts over black tights, ash brown hair', { likes: 'hongdae', till: 'shop cafe young style', dye: dye('8c80a0', '8a8a8c 7f9a98 a88f8f 5f6f8f 9f9a80', { all: 1, near: .06, light: 1 }) }),
  'seoul/m23': P('seoul', 'm', 23, 'young', 'student musician photographer', 1.76, 1, 'Dark jacket with a hood, cargo trousers', { likes: 'hongdae', till: 'shop young' }),
  'seoul/f26': P('seoul', 'f', 26, 'night', 'hair clothes realtor', 1.64, .7, 'Dressed for the evening: black knitted dress, high boots', { hours: [17, 5], likes: 'hongdae', till: 'style' }),
  'seoul/m27': P('seoul', 'm', 27, 'shop', 'barista baker cook', 1.75, .3, 'Café apron over a white shirt, round glasses', { till: 'shop cafe market' }),
  'seoul/m28': P('seoul', 'm', 28, 'driver', 'courier', 1.74, .7, 'Delivery rider: green jacket of Hwirik, helmet', { hair: 0, hat: 1, helm: 1 }),
  'seoul/f29': P('seoul', 'f', 29, 'office', 'office coder interpreter realtor', 1.63, 1.1, 'Camel wool coat, black trousers', { till: 'desk style' }),
  'seoul/m33': P('seoul', 'm', 33, 'office', 'office coder', 1.75, 1.1, 'Charcoal wool coat, red scarf', { till: 'desk style' }),
  'seoul/m46': P('seoul', 'm', 46, 'office', 'office realtor teacher', 1.72, 1, 'Navy suit and tie, glasses', { hair: 0, till: 'shop desk', wheel: 1 }),
  'seoul/f61': P('seoul', 'f', 61, 'hiker', 'retired gardener market', 1.57, .7, 'On the way to the hills: red outdoor jacket, sun visor, small backpack', { pack: 1, hat: 1, hours: [6, 19], dye: dye('792740', '2f5f86 5a4a86 3f6f5a 8a4a2a', { all: 1, near: .13 }) }),
  'seoul/m66': P('seoul', 'm', 66, 'hiker', 'retired gardener', 1.69, .7, 'On the way to the hills: orange outdoor jacket, cap, backpack', { hair: 0, pack: 1, hat: 1, hours: [6, 19], dye: dye('914728', '2f5a70 4a5a34 3a3f4a 7a2f30', { all: 1, near: .11 }) }),
  'seoul/f72': P('seoul', 'f', 72, 'retired', 'retired market', 1.53, .7, 'Long plum cardigan, scarf, short permed hair', { hours: [6, 20], till: 'market cafe', dye: dye('4e273a', '3a4a5a 5a4a3a 3f5045 5a3a3a', { all: 1, near: .085 }) }),
  'seoul/m74': P('seoul', 'm', 74, 'retired', 'retired', 1.66, .7, 'Waistcoat with pockets, flat cap, glasses', { hair: 0, hat: 1, hours: [6, 20], till: 'market shop', wheel: 1 }),
  'seoul/f24': P('seoul', 'f', 24, 'palace', 'student interpreter photographer', 1.62, 1, 'Hanbok for a visit to the palace: cream jacket, rose skirt', { at: 'palace', hours: [9, 18], dye: dye('9b4d5e', '4f6a8f 7a5a8f 5f7f6a a06a50', { near: .08 }) }),
  'seoul/m25': P('seoul', 'm', 25, 'palace', 'student photographer', 1.75, .8, 'Hanbok for a visit to the palace: long blue coat', { at: 'palace', hours: [9, 18], dye: dye('3a546d', '5a4a6a 4a6450 6a5a4a', { all: 1, near: .09 }) }),
  'blr/m20': P('bengaluru', 'm', 20, 'student', 'student', 1.72, 1, 'Pale tee, jeans, green backpack', { pack: 1, hair: 0, dye: dye('a9a8a2', '4f6a86 7a3f3a 5a6b52 3a3d44 8a8f96 b09a5a', { all: 1, near: .05, light: 1 }) }),
  'blr/f21': P('bengaluru', 'f', 21, 'student', 'student', 1.58, 1, 'Teal top, jeans, red backpack', { pack: 1, dye: dye('2c6166', '8a4a52 5a6a3c 7a5a80 3f5a86 9a7a4a', { all: 1, near: .08 }) }),
  'blr/m24': P('bengaluru', 'm', 24, 'driver', 'courier', 1.69, .6, 'Delivery rider of Bisi Dabba: orange tee, cap, big box on the back', { pack: 1, hat: 1, hair: 0 }),
  'blr/m25': P('bengaluru', 'm', 25, 'shop', 'cook brewer baker', 1.73, .6, 'Café staff: black tee, brown apron, beard', { till: 'cafe shop market young' }),
  'blr/f26': P('bengaluru', 'f', 26, 'office', 'backend tester product data designer hr', 1.59, 1, 'Mustard kurti, jeans, office lanyard', { till: 'desk style', likes: 'offices', dye: dye('8f692b', '4a6a5a 8a4a3f 5f5a8a 3f6f78 7a7f5a', { all: 1, near: .09 }) }),
  'blr/m27': P('bengaluru', 'm', 27, 'office', 'backend tester oncall data support games', 1.72, 1.1, 'Checked shirt, jeans, lanyard, laptop backpack, glasses', { hair: 0, pack: 1, likes: 'offices' }),
  'blr/f32': P('bengaluru', 'f', 32, 'home', 'teacher banker accountant homemaker lawyer', 1.60, .7, 'Blue salwar kameez, cream dupatta', { till: 'desk shop', dye: dye('273c5d', '5a2f45 2f5a50 6a4a2a 4a4a5a', { all: 1, near: .12 }) }),
  'blr/m35': P('bengaluru', 'm', 35, 'office', 'product manager founder data', 1.74, 1, 'Navy polo shirt, chinos, lanyard, trimmed beard', { hair: 0, till: 'desk shop', likes: 'offices', dye: dye('1b3042', '3a2a30 2f4030 4a4f55 5a2f2c 5b6a76', { all: 1, near: .1 }) }),
  'blr/f36': P('bengaluru', 'f', 36, 'shop', 'saree florist tailor support', 1.56, .6, 'Shop staff: cream kurta, plum waistcoat', { till: 'shop cafe market desk' }),
  'blr/f41': P('bengaluru', 'f', 41, 'office', 'manager banker teacher accountant lawyer', 1.57, .2, 'Handloom cotton sari in beige and blue, glasses', { till: 'desk shop', dye: dye('897a60', '906844 6b7c6b 7e5045 5f6e82 887144 755f74 536b69') }),
  'blr/m42': P('bengaluru', 'm', 42, 'office', 'manager banker lawyer broker', 1.71, .95, 'Light blue shirt, grey trousers, lanyard, moustache', { till: 'desk shop', likes: 'offices', wheel: 1, dye: dye('8b97a5', 'a9a9a6 a58f95 8f9f92 9a9280', { all: 1, near: .05, light: 1 }) }),
  'blr/f47': P('bengaluru', 'f', 47, 'home', 'homemaker florist cook', 1.54, .2, 'Red printed sari, green blouse, jasmine in the hair', { till: 'shop market cafe', likes: 'market', dye: dye('5a2030', '18463b 1c3257 532d5b 6c3a16 22535e 5f4617 3a4621 783a46') }),
  'blr/m49': P('bengaluru', 'm', 49, 'driver', 'driver', 1.68, .5, 'Auto driver: khaki shirt, sandals, moustache', { hair: 0, till: 'market', wheel: 1 }),
  'blr/m54': P('bengaluru', 'm', 54, 'guard', 'metro works', 1.69, .25, 'Security guard: grey-blue shirt, dark tie, peaked cap', { hat: 1, hair: 0 }),
  'blr/m64': P('bengaluru', 'm', 64, 'retired', 'retired rocket lakes', 1.68, .6, 'Sleeveless argyle jumper, grey trousers, gold-rimmed glasses', { hours: [5, 21], till: 'shop market', hair: 0, wheel: 1 }),
  'blr/f66': P('bengaluru', 'f', 66, 'retired', 'retired homemaker', 1.52, .4, 'Cream sari with a green border, grey hair in a knot, glasses', { hours: [5, 21], till: 'shop', likes: 'market', dye: dye('a29c89', '8b969c 978a7d 8a937b 9e8a84 8e8797 968d68') }),
  'blr/m71': P('bengaluru', 'm', 71, 'retired', 'retired', 1.66, .2, 'White shirt and white panche with a thin red border, sandals', { hours: [5, 20], likes: 'market', hair: 0 }),
};
// parts of the map where some are seen more (likes) or only (at): [x, z, radius] in metres
export const ZONES = { palace: [[-82, -1260, 560], [506, -1634, 330], [1130, -1520, 330]], hongdae: [[-4885, 1314, 800], [-4644, 674, 400], [-3559, 766, 500], [1430, 3480, 600]],
  // Bengaluru: the tech parks and the centre round MG Road; the old markets and the quarters with the large temples
  offices: [[10727, -1262, 800], [2721, -7845, 900], [9363, 4760, 800], [7282, 13415, 1300], [16905, 125, 1300], [1250, -300, 520], [5046, -46, 500]], market: [[-1919, 949, 650], [-2584, 2854, 450], [-1838, 2233, 350], [-2524, -3600, 500], [-1118, 4601, 420]] };
/** how much more they are seen there */
export const LIKES = { hongdae: 2.4, offices: 1.35, market: 4 };
// the two chefs of Sushi Suiren (content/places/seoul/suiren.js): two of the figures above in white, painted by tools/people/chefs.py. They are met nowhere else, so no place lists them
for (const [id, base] of [['seoul/chef1', 'seoul/m27'], ['seoul/chef2', 'seoul/m46']]) Object.defineProperty(PEOPLE, id, { value: { ...CAST[base], base, place: undefined, dye: undefined, tint: 0, till: undefined, job: 'shop', tags: ['staff'], label: 'Sushi chef in white', look: 'Sushi chef in white', hairOf: CAST[base].hair ? base : undefined }, enumerable: false });
for (const id in CAST) Object.defineProperty(PEOPLE, id, { value: CAST[id], enumerable: false });
// The residents: about 200 more for every city, the first one too, put together from the parts of the character menu (content/residents.js). Their number is their name: seoul/r17. Only some of them are about at a time: src/life/residents.js.
// which work goes with which job group: from the given age on, by place (the first city's people take theirs from content/dialogue.js)
const WORKS = {
  seoul: { office: [[19, 'office coder interpreter'], [30, 'office coder realtor vet nurse'], [42, 'office realtor teacher']], student: [[19, 'student exam'], [22, 'student musician']], shop: [[19, 'barista baker clothes hair'], [40, 'baker cook market clothes']], young: [[19, 'musician photographer clothes hair']], home: [[19, 'teacher nurse photographer'], [45, 'teacher gardener market']], night: [[19, 'hair clothes realtor']], retired: [[58, 'retired gardener market']], palace: [[19, 'student photographer interpreter']] },
  bengaluru: { office: [[19, 'backend tester support data designer'], [28, 'backend product data designer hr sales'], [38, 'manager founder banker accountant lawyer']], student: [[19, 'student'], [23, 'student phd']], shop: [[19, 'baker cook florist support'], [36, 'saree florist tailor cook']], young: [[19, 'musician photographer actor games designer']], home: [[19, 'teacher nurse homemaker vet'], [40, 'homemaker teacher doctor gardener']], night: [[19, 'musician actor designer']], retired: [[58, 'retired lakes rocket']] } };
const TILL = { office: 'desk', shop: 'shop cafe market', young: 'young style shop', student: 'shop cafe young', night: 'style', home: 'shop desk', retired: 'shop' }, HOURS = { student: [7, 24], retired: [5, 21], night: [17, 5], palace: [9, 18] }, DRIVES = new Set(['shirt', 'polo', 'tee', 'henley', 'jumper', 'cardigan', 'office', 'chinos', 'argyle']);
/** the names of the residents of every city */
export const RESIDENT = {}; for (const place in RESIDENTS) RESIDENT[place] = RESIDENTS[place].map((t, i) => {
  const [look, a, job, tall, cloth] = t.split(' '), mix = unpack(look), age = +a, far = WORKS[place], id = `${{ bengaluru: 'blr' }[place] || place}/r${i}`, tag = job === 'office' ? 'office' : job === 'night' ? 'night' : 0; if (cloth) mix.cloth = '#' + cloth;
  const p = { g: mix.sex, sex: mix.sex, age, job, res: 1, mix, s: Math.round(tall / (mix.sex === 'm' ? 1.82 : 1.75) * 1000) / 1000, share: job === 'palace' ? .5 : .8, till: TILL[job], label: 'Resident', hair: 1, tint: 0, tags: [tag, 'casual', age > 57 ? 'old' : age < 24 ? 'young' : 'grown', job === 'shop' ? 'vendor' : 0, job === 'office' && mix.sex === 'f' ? 'reception' : 0].filter(Boolean) };
  if (far) { p.place = place; p.jobs = far[job].filter(([n]) => age >= n).at(-1)[1].split(' '); } if (HOURS[job]) p.hours = HOURS[job]; if (job === 'palace') p.at = 'palace'; if (age > 29 && age < 66 && i % 3 && mix.sex === 'm' && DRIVES.has(mix.wear)) p.wheel = 1;
  Object.defineProperty(PEOPLE, id, { value: p, enumerable: false }); return id;
});
/** everybody there is, also those who do not show in for...in */
export const everybody = () => Object.getOwnPropertyNames(PEOPLE);
/** what a place writes under people: [[id, share], ...]; first those you meet anywhere at any time: travel.js waits for the first eight, the others follow; the residents come last and are loaded when it is their turn */
const often = C => C.share * (C.at || C.hours ? .1 : 1);
export const from = place => Object.keys(CAST).filter(id => CAST[id].place === place).sort((a, b) => often(CAST[b]) - often(CAST[a])).map(id => [id, CAST[id].share]).concat(RESIDENT[place].map(id => [id, PEOPLE[id].share]));
