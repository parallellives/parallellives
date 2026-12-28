// Where the grounds of the Ramada Plaza and of Samsung lie; what they are made of: src/world/seoul/suwon.js. bays: the shuttle buses pull in here, see src/world/bays.js (the numbers follow from shuttles.js and ways.js: tools/map/bays.mjs)
import { loc } from '../../../src/world/blr/things.js';
import { stop, forecourt, square, park, gate } from '../../../src/world/seoul/suwon.js';
import { LINES } from './shuttles.js';
export const BAYS = { dsr: [[4836.6, 32013.7, .974, .227], [8132.8, 37748.7, .811, -.585]], city: [[4805.7, 32007.2, .989, .147], [6987.4, 34181.2, -.506, .863]] }, bays = Object.values(BAYS).flat();
const at = (S, line, i) => { const o = LINES[line], s = o.stops[i], t = o.stops[(i + 1) % o.stops.length]; stop(S, BAYS[line][i], { no: o.no, col: o.col, name: s.name, ko: s.ko, to: t.name }); };
const PARK = [6632, 34430, 6724, 34484, 6751, 34491, 6781, 34482, 6878, 34311, 6866, 34302, 6754, 34245];
export const sites = [
  // the main gate of Digital City, over the lanes that lead in and out
  { id: 'citygate', x: 6747, z: 34510, *build(S) { gate(S, 6747.5, 34510.5, 1.024, 27.5, { text: 'SAMSUNG', sub: 'DIGITAL CITY · 삼성 디지털시티' }); } },
  { id: 'ramada', x: 4826, z: 32021, *build(S) { yield* forecourt(S, loc(S, 4816, 32013, Math.atan2(-.255, .967)), 17, 35); at(S, 'dsr', 0); yield; at(S, 'city', 0); } },
  { id: 'dsr', x: 8110, z: 37790, *build(S) { yield* square(S, loc(S, 8023, 37833, Math.atan2(157, 218)), { u0: 4, u1: 266, v0: -5.2, front: 13.6, doors: [44.3, 133.8, 223.3], name: 78, watch: 20 }); at(S, 'dsr', 1); } },
  { id: 'digital', x: 6985, z: 34185, *build(S) { at(S, 'city', 1); yield; } },
  { id: 'centralpark', x: 6758, z: 34370, *build(S) { yield* park(S, PARK, [6758, 34370]); } },
];
