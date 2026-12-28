// Bengaluru: what belongs to the city apart from its map. Fields: docs/places.md. The larger lists are next to it in content/places/bengaluru/
import { krmarket } from '../../src/world/blr/market.js';
import { shops } from './bengaluru/shops.js';
import { talk } from './bengaluru/talk.js';
import { spots, finds } from './bengaluru/spots.js';
import { menu, menus } from './bengaluru/menus.js';
import { night } from './bengaluru/night.js';
import { from } from '../cast.js';
import { build, campus, front, trim, ground, yard } from '../../src/world/blr/houses.js';
import { open } from '../../src/world/blr/metro.js';
import { SIGHTS } from '../../src/world/blr/sights.js';
import { STREET } from '../../src/world/blr/street.js';
import { BAGMANE } from '../../src/world/blr/bagmane.js';
import { PARKS } from '../../src/world/blr/gates.js';
import { insides, firm } from './bengaluru/towers.js';
const rgb = h => [h >> 16 & 255, h >> 8 & 255, h & 255].map(v => v / 255);
// cars are mostly white, silver and grey here; autos have a green body; the buses of the city are blue
const TONES = { car: [0xf1f1ee, 0xf1f1ee, 0xf1f1ee, 0xf1f1ee, 0xc9ccd0, 0xc9ccd0, 0x8b9095, 0x5c6166, 0x1d1f22, 0x7c1d1d, 0x24405f, 0x8a5a34].map(rgb), auto: [0x1c6b3a, 0x1c6b3a, 0x237a45].map(rgb), bus: [0x2a63ad, 0x2a63ad, 0x3f86c9].map(rgb), gearless: [0xeceae4, 0x2b2e33, 0x8f1f24, 0x2d5f9a, 0x7e858b, 0xc65a1e, 0x3a6f63, 0x6f5a8c].map(rgb), van: [0xf1f1ee, 0xf1f1ee, 0xd9d4c4].map(rgb) };
// number plates of Karnataka: I and O are never used in the letters of a real one, so none of these is anybody's (auto and scooter bring theirs in the model)
const NR = { hatch: 'KA 03 IO 4172', sedan: 'KA 05 OI 2836', suv: 'KA 53 IO 9047', van: 'KA 51 OI 6318', taxi: 'KA 01 OI 7594', bus: 'KA 57 IO 1206', motorbike: 'KA 04 IO 8351', cruiser: 'KA 02 OI 5069' };
const plates = k => NR[k] && { text: NR[k], bg: ['taxi', 'bus', 'van'].includes(k) ? '#f2c22c' : '#f1f3f1', ink: '#15171a', band: ['#1d4f9c', 'IND'], font: '"Nimbus Sans Narrow", "Arial Narrow", Oswald, sans-serif' };
const boards = k => k === 'bus' && { board: 1, text: '335E  ಕಾಡುಗೋಡಿ', font: '"Noto Sans Kannada Sign", "Nirmala UI", sans-serif' };
export default {
  plates, boards, insides, firm, /* who has the towers of Bagmane, and what is on their floors */
  left: true, arrive: [10727, -1262, 2.2], lang: ['kn', 'en'], money: { sign: '₹', rate: 85 }, metro: () => import('./bengaluru/metro.js'), traffic: 3.4, rush: 4, honk: 7, /* traffic: how many are on the road; rush: how much more on main roads; honk: about how often in ten seconds */
  // what drives here, as shares; two: what stands about on two wheels; tones: their colours
  cars: { auto: 15, gearless: 22, motorbike: 13, cruiser: 6, hatch: 15, sedan: 8, suv: 9, taxi: 0, van: 4, bus: 4 }, two: ['gearless', 'gearless', 'motorbike', 'gearless', 'cruiser'], tones: TONES,
  shops, menu, menus, night, talk, spots, finds, people: from('bengaluru'), crowd: 'assets/people/blr/crowd.webp', open, sites: [...BAGMANE, ...PARKS, ...SIGHTS, ...STREET, { id: 'krmarket', x: -2012, z: 702, *build(S) { yield* krmarket(S, { O: [-2053, 677], along: [-1965, 718], door: 48.5, gaps: [58.6] }); } }], names: [[10850, -1470, 260, 'Bagmane World Technology Center'], [1110, -375, 95, 'Church Street'], [1000, -365, 95, 'Church Street'], [1230, -345, 60, 'Church Street'], [1300, -420, 130, 'MG Road'], [1090, -480, 90, 'MG Road'], [1500, -380, 110, 'MG Road'], [1360, -120, 170, 'Brigade Road'], [-420, -890, 190, 'Vidhana Soudha'], [-196, -640, 110, 'High Court'], [-60, -300, 330, 'Cubbon Park'], [-400, -300, 230, 'Cubbon Park'], [-900, 2350, 420, 'Lalbagh'], [-1000, 2700, 300, 'Lalbagh'], [2800, -8180, 470, 'Manyata Tech Park']], // names: round a point, where the map has a wrong one or none
  look: { oneway: 1, feet: 1, narrow: 1, lines: 5, coat: 'plaster', lane: .06, walls: { home: { col: [16, 16, 17, 17, 18, 20, 21, 23, 24, 25, 27, 28, 30, 30, 33, 35, 16, 19], bay: 3 }, flats: { col: [16, 17, 20, 26, 28, 30, 33, 35, 29] }, office: { col: [28, 29, 30, 32, 16, 17, 25, 35, 30] } }, roofs: [0xb9b3a8, 0xc6bfb2, 0xa9a398, 0xa8604a, 0xcfcac0], build, campus, front, trim, ground, yard,
    trees: ['tree_plane_b', 'tree_plane_a', 'tree_plane_c'], parkTrees: ['tree_big', 'tree_plane_b', 'tree_blossom'], gap: 26, street: .55, parked: .24, bikes: .55, cars: ['hatch', 'hatch', 'sedan', 'suv', 'hatch'] },
};
